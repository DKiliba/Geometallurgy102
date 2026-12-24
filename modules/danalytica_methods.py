"""Compute helpers for the 22 analysis methods wired into DANALYTICA."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import IsolationForest
from sklearn.feature_selection import RFECV, mutual_info_classif, mutual_info_regression
from sklearn.impute import KNNImputer
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    mean_absolute_error,
    r2_score,
    recall_score,
)
from sklearn.model_selection import GroupKFold, KFold
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import PowerTransformer, QuantileTransformer, RobustScaler

from modules.model_validation import time_series_cv_splits


def _numeric_frame(df: pd.DataFrame, columns: list[str] | None = None) -> pd.DataFrame:
    cols = list(columns) if columns else df.select_dtypes(include=np.number).columns.tolist()
    present = [c for c in cols if c in df.columns]
    return df[present].apply(pd.to_numeric, errors="coerce")


def _score_predictions(y_true, y_pred, task: str) -> float:
    if task == "classification":
        return float(balanced_accuracy_score(y_true, y_pred))
    return float(r2_score(y_true, y_pred))


def expanding_window_cv(
    estimator,
    X: pd.DataFrame,
    y: pd.Series,
    n_splits: int = 5,
    task: str = "regression",
    time_order: pd.Series | None = None,
) -> dict[str, Any]:
    """Score later time blocks after training only on earlier rows."""
    frame = X.copy()
    target = y.copy()
    if time_order is not None:
        order = pd.Series(time_order, index=frame.index).sort_values(kind="mergesort").index
        frame = frame.loc[order]
        target = target.loc[order]
    n_splits = int(min(max(2, n_splits), max(2, len(frame) - 1)))
    splits = time_series_cv_splits(len(frame), n_splits=n_splits)
    fold_rows = []
    scores = []
    for fold, (train_pos, test_pos) in enumerate(splits, start=1):
        model = clone(estimator)
        X_train = frame.iloc[train_pos]
        X_test = frame.iloc[test_pos]
        y_train = target.iloc[train_pos]
        y_test = target.iloc[test_pos]
        model.fit(X_train, y_train)
        pred = model.predict(X_test)
        score = _score_predictions(y_test, pred, task)
        scores.append(score)
        fold_rows.append({
            "fold": fold,
            "train_rows": int(len(train_pos)),
            "test_rows": int(len(test_pos)),
            "train_end": int(train_pos[-1]) if len(train_pos) else None,
            "test_start": int(test_pos[0]) if len(test_pos) else None,
            "score": score,
        })
    return {
        "n_splits": len(fold_rows),
        "task": task,
        "metric": "balanced_accuracy" if task == "classification" else "r2",
        "mean": float(np.mean(scores)) if scores else None,
        "std": float(np.std(scores)) if scores else None,
        "folds": fold_rows,
        "helper": "time_series_cv_splits",
    }


def group_kfold_cv(
    estimator,
    X: pd.DataFrame,
    y: pd.Series,
    groups: pd.Series,
    n_splits: int = 5,
    task: str = "regression",
) -> dict[str, Any]:
    """Keep every row of a group inside one fold and repeat across folds."""
    groups = pd.Series(groups, index=X.index)
    n_groups = int(groups.nunique(dropna=True))
    n_splits = int(min(max(2, n_splits), n_groups))
    if n_splits < 2:
        raise ValueError("Group k-fold needs at least two groups.")
    splitter = GroupKFold(n_splits=n_splits)
    fold_rows = []
    scores = []
    for fold, (train_pos, test_pos) in enumerate(splitter.split(X, y, groups), start=1):
        train_groups = set(groups.iloc[train_pos])
        test_groups = set(groups.iloc[test_pos])
        overlap = train_groups & test_groups
        if overlap:
            raise RuntimeError(f"Group leak in fold {fold}: {sorted(overlap)[:5]}")
        model = clone(estimator)
        model.fit(X.iloc[train_pos], y.iloc[train_pos])
        pred = model.predict(X.iloc[test_pos])
        score = _score_predictions(y.iloc[test_pos], pred, task)
        scores.append(score)
        fold_rows.append({
            "fold": fold,
            "train_rows": int(len(train_pos)),
            "test_rows": int(len(test_pos)),
            "train_groups": int(len(train_groups)),
            "test_groups": int(len(test_groups)),
            "group_overlap": 0,
            "score": score,
        })
    return {
        "n_splits": n_splits,
        "n_groups": n_groups,
        "task": task,
        "metric": "balanced_accuracy" if task == "classification" else "r2",
        "mean": float(np.mean(scores)),
        "std": float(np.std(scores)),
        "folds": fold_rows,
    }


def group_kfold_holdout_indices(
    df: pd.DataFrame,
    group_col: str,
    n_splits: int = 5,
) -> tuple[pd.Index, pd.Index]:
    """Use the last GroupKFold fold as a group-safe holdout."""
    groups = df[group_col]
    n_groups = int(groups.nunique(dropna=True))
    n_splits = int(min(max(2, n_splits), n_groups))
    splitter = GroupKFold(n_splits=n_splits)
    last = None
    dummy = np.zeros(len(df))
    for train_pos, test_pos in splitter.split(dummy, groups=groups):
        last = (train_pos, test_pos)
    if last is None:
        raise ValueError("Group k-fold could not split this table.")
    train_pos, test_pos = last
    return df.index[train_pos], df.index[test_pos]


def modified_zscore_outliers(series: pd.Series, threshold: float = 3.5) -> dict[str, Any]:
    """Flag values whose modified z-score, from the median and MAD, exceeds the cutoff."""
    from statsmodels.robust.scale import mad as statsmodels_mad

    values = pd.to_numeric(series, errors="coerce")
    observed = values.dropna()
    median = float(observed.median()) if len(observed) else np.nan
    mad_value = float(statsmodels_mad(observed.to_numpy(), c=1.0)) if len(observed) else np.nan
    warning = None
    if not np.isfinite(mad_value) or mad_value == 0:
        warning = "The median absolute deviation is zero. The modified z-score is not usable on this column."
        flags = pd.Series(False, index=series.index)
        scores = pd.Series(np.nan, index=series.index)
    else:
        scores = 0.6745 * (values - median) / mad_value
        flags = scores.abs() > float(threshold)
        flags = flags.fillna(False)
    return {
        "median": median,
        "mad": mad_value,
        "threshold": float(threshold),
        "scores": scores,
        "flags": flags,
        "n_flagged": int(flags.sum()),
        "warning": warning,
    }


def consensus_outlier_review(
    df: pd.DataFrame,
    columns: list[str],
    contamination: float = 0.05,
    min_methods: int = 2,
    min_extreme_columns: int = 2,
) -> dict[str, Any]:
    """Flag rows with IQR, modified z-score, Isolation Forest, and LOF, then count agreement."""
    numeric = _numeric_frame(df, columns)
    if numeric.shape[1] == 0:
        raise ValueError("Consensus outlier review needs numeric columns.")
    filled = numeric.fillna(numeric.median())
    n_rows = len(filled)
    iqr_flags = pd.DataFrame(False, index=df.index, columns=numeric.columns)
    for col in numeric.columns:
        q1 = numeric[col].quantile(0.25)
        q3 = numeric[col].quantile(0.75)
        iqr = q3 - q1
        iqr_flags[col] = (numeric[col] < q1 - 1.5 * iqr) | (numeric[col] > q3 + 1.5 * iqr)
    iqr_any = iqr_flags.any(axis=1)
    iqr_two = iqr_flags.sum(axis=1) >= int(min_extreme_columns)

    z_flags = pd.Series(False, index=df.index)
    z_detail = {}
    for col in numeric.columns:
        report = modified_zscore_outliers(numeric[col])
        z_detail[col] = {"mad": report["mad"], "n_flagged": report["n_flagged"], "warning": report["warning"]}
        z_flags = z_flags | report["flags"].reindex(df.index).fillna(False)

    contamination = float(min(max(contamination, 0.01), 0.4))
    iso = IsolationForest(contamination=contamination, random_state=42)
    iso_flags = pd.Series(iso.fit_predict(filled) == -1, index=df.index)
    n_neighbors = int(min(20, max(5, n_rows - 1)))
    lof = LocalOutlierFactor(n_neighbors=n_neighbors, contamination=contamination)
    lof_flags = pd.Series(lof.fit_predict(filled) == -1, index=df.index)

    table = pd.DataFrame({
        "iqr_any_column": iqr_any.astype(int),
        "iqr_two_columns": iqr_two.astype(int),
        "modified_z": z_flags.astype(int),
        "isolation_forest": iso_flags.astype(int),
        "local_outlier_factor": lof_flags.astype(int),
    }, index=df.index)
    table["methods_agreeing"] = table[["iqr_any_column", "modified_z", "isolation_forest", "local_outlier_factor"]].sum(axis=1)
    table["consensus"] = table["methods_agreeing"] >= int(min_methods)
    expected_any_iqr = 1.0 - (1.0 - 0.007) ** max(numeric.shape[1], 1)
    return {
        "table": table,
        "n_iqr_any": int(iqr_any.sum()),
        "n_iqr_two_columns": int(iqr_two.sum()),
        "n_modified_z": int(z_flags.sum()),
        "n_isolation_forest": int(iso_flags.sum()),
        "n_lof": int(lof_flags.sum()),
        "n_consensus": int(table["consensus"].sum()),
        "contamination": contamination,
        "contamination_note": (
            "Isolation Forest and local outlier factor use contamination as a quota: "
            "about that share of rows is marked, even when few rows are truly unusual."
        ),
        "iqr_multiple_column_note": (
            f"A per-column IQR rule flags a row when any of {numeric.shape[1]} columns is extreme. "
            f"If each column flags about 0.7% of rows by chance, about {expected_any_iqr:.1%} of rows "
            "can be flagged once many columns are tested. The two-column rule keeps a row only when "
            f"at least {min_extreme_columns} columns are extreme."
        ),
        "z_detail": z_detail,
    }


def validation_decision_threshold(
    y_true,
    proba,
    metric: str = "f1",
    thresholds: np.ndarray | None = None,
) -> dict[str, Any]:
    """Sweep the cutoff on validation probabilities. The test set is not used here."""
    y_true = np.asarray(y_true).astype(int)
    proba = np.asarray(proba, dtype=float).reshape(-1)
    if thresholds is None:
        thresholds = np.linspace(0.05, 0.95, 19)
    rows = []
    best = None
    for threshold in thresholds:
        pred = (proba >= float(threshold)).astype(int)
        f1 = float(f1_score(y_true, pred, zero_division=0))
        recall = float(recall_score(y_true, pred, zero_division=0))
        score = f1 if metric == "f1" else recall
        row = {"threshold": float(threshold), "f1": f1, "recall": recall, "score": score}
        rows.append(row)
        if best is None or score > best["score"] or (score == best["score"] and abs(threshold - 0.5) < abs(best["threshold"] - 0.5)):
            best = row
    return {
        "metric": metric,
        "best_threshold": best["threshold"],
        "best_f1": best["f1"],
        "best_recall": best["recall"],
        "default_threshold": 0.5,
        "curve": rows,
        "note": "The cutoff is chosen on the validation rows. The test rows stay unused.",
    }


def knn_impute_columns(df: pd.DataFrame, columns: list[str], n_neighbors: int = 5) -> pd.DataFrame:
    """Fill missing numeric values from similar rows."""
    numeric = _numeric_frame(df, columns)
    if numeric.shape[1] == 0:
        raise ValueError("KNN imputation needs numeric columns.")
    n_neighbors = int(min(max(1, n_neighbors), max(1, len(numeric) - 1)))
    imputer = KNNImputer(n_neighbors=n_neighbors)
    filled = imputer.fit_transform(numeric)
    out = df.copy()
    out[numeric.columns] = filled
    return out


def iterative_impute_columns(
    df: pd.DataFrame,
    columns: list[str],
    sample_rows: int = 800,
    max_iter: int = 8,
    random_state: int = 42,
) -> pd.DataFrame:
    """Model each incomplete column from the other columns. Fit on a row sample."""
    from sklearn.experimental import enable_iterative_imputer  # noqa: F401
    from sklearn.impute import IterativeImputer

    numeric = _numeric_frame(df, columns)
    if numeric.shape[1] == 0:
        raise ValueError("Iterative imputation needs numeric columns.")
    sample_rows = int(min(max(10, sample_rows), len(numeric)))
    sample = numeric.sample(n=sample_rows, random_state=random_state) if len(numeric) > sample_rows else numeric
    imputer = IterativeImputer(max_iter=max_iter, random_state=random_state, sample_posterior=False)
    imputer.fit(sample)
    filled = imputer.transform(numeric)
    out = df.copy()
    out[numeric.columns] = filled
    return out


def add_missing_indicators(df: pd.DataFrame, columns: list[str] | None = None) -> tuple[pd.DataFrame, list[str]]:
    """Add a 0/1 column that records which values were missing."""
    cols = list(columns) if columns else [c for c in df.columns if df[c].isna().any()]
    out = df.copy()
    added = []
    for col in cols:
        if col not in out.columns:
            continue
        name = f"{col}_missing"
        out[name] = out[col].isna().astype(int)
        added.append(name)
    return out, added


def mutual_info_ranking(X: pd.DataFrame, y: pd.Series, task: str = "regression") -> pd.DataFrame:
    """Rank features by mutual information with the target, including curved relations."""
    numeric = X.apply(pd.to_numeric, errors="coerce")
    numeric = numeric.fillna(numeric.median())
    if task == "classification":
        target = pd.Series(y).astype(str)
        codes, _ = pd.factorize(target)
        scores = mutual_info_classif(numeric, codes, random_state=42)
    else:
        target = pd.to_numeric(y, errors="coerce")
        mask = target.notna()
        scores = mutual_info_regression(numeric.loc[mask], target.loc[mask], random_state=42)
    table = pd.DataFrame({"feature": numeric.columns, "mutual_information": scores})
    return table.sort_values("mutual_information", ascending=False).reset_index(drop=True)


def rfecv_score_curve(
    X: pd.DataFrame,
    y: pd.Series,
    task: str = "regression",
    max_rows: int = 600,
    step: int = 1,
) -> dict[str, Any]:
    """Drop weak features inside training folds and record holdout score by feature count."""
    from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
    from sklearn.linear_model import LogisticRegression, Ridge

    numeric = X.apply(pd.to_numeric, errors="coerce")
    numeric = numeric.fillna(numeric.median())
    target = y.copy()
    if len(numeric) > max_rows:
        numeric = numeric.sample(n=max_rows, random_state=42)
        target = target.loc[numeric.index]
    if task == "classification":
        estimator = RandomForestClassifier(n_estimators=40, random_state=42)
        scoring = "balanced_accuracy"
        target = target.astype(str)
        cv = 3
    else:
        estimator = Ridge()
        scoring = "r2"
        target = pd.to_numeric(target, errors="coerce")
        cv = KFold(n_splits=3, shuffle=True, random_state=42)
    step = int(max(1, step))
    selector = RFECV(estimator, step=step, cv=cv, scoring=scoring, min_features_to_select=1)
    selector.fit(numeric, target)
    if hasattr(selector, "cv_results_") and "mean_test_score" in selector.cv_results_:
        mean_scores = np.asarray(selector.cv_results_["mean_test_score"], dtype=float)
        n_features = np.asarray(selector.cv_results_.get("n_features", np.arange(1, len(mean_scores) + 1)))
    else:
        mean_scores = np.asarray(selector.grid_scores_, dtype=float)
        n_features = np.arange(1, len(mean_scores) + 1)
    curve = pd.DataFrame({"n_features": n_features, "holdout_score": mean_scores})
    kept = [name for name, keep in zip(numeric.columns, selector.support_) if keep]
    ranking = pd.DataFrame({"feature": numeric.columns, "rank": selector.ranking_}).sort_values("rank")
    return {
        "curve": curve,
        "kept": kept,
        "n_features_selected": int(selector.n_features_),
        "ranking": ranking,
        "scoring": scoring,
        "rows_used": int(len(numeric)),
    }


def tukey_after_anova(values: pd.Series, groups: pd.Series) -> dict[str, Any]:
    """Pairwise Tukey comparisons with adjusted p-values and simultaneous intervals."""
    from statsmodels.stats.multicomp import pairwise_tukeyhsd

    frame = pd.DataFrame({"value": pd.to_numeric(values, errors="coerce"), "group": groups.astype(str)}).dropna()
    if frame["group"].nunique() < 2:
        raise ValueError("Tukey comparisons need at least two groups.")
    result = pairwise_tukeyhsd(frame["value"], frame["group"], alpha=0.05)
    table = pd.DataFrame(result._results_table.data[1:], columns=result._results_table.data[0])
    return {
        "table": table,
        "reject_any": bool(np.any(result.reject)),
        "summary": str(result.summary()),
    }


def levene_spread_check(*groups, center: str = "median") -> dict[str, Any]:
    """Check whether groups have similar spread. Median center suits skewed assays."""
    from scipy.stats import levene

    cleaned = [pd.to_numeric(pd.Series(g), errors="coerce").dropna().to_numpy() for g in groups]
    cleaned = [g for g in cleaned if len(g) >= 2]
    if len(cleaned) < 2:
        raise ValueError("Levene's test needs at least two groups with two values each.")
    stat, pvalue = levene(*cleaned, center=center)
    equal = bool(pvalue >= 0.05)
    advice = (
        "Spreads look similar. An equal-variance t-test or ANOVA is reasonable."
        if equal
        else "Spreads differ. Prefer Welch's test or a rank test such as Mann-Whitney or Kruskal-Wallis."
    )
    return {
        "statistic": float(stat),
        "p_value": float(pvalue),
        "center": center,
        "equal_spread": equal,
        "advice": advice,
    }


def cohens_d(sample_a, sample_b) -> dict[str, Any]:
    """Cohen's d for a two-group mean difference, using the pooled standard deviation."""
    a = pd.to_numeric(pd.Series(sample_a), errors="coerce").dropna().to_numpy(dtype=float)
    b = pd.to_numeric(pd.Series(sample_b), errors="coerce").dropna().to_numpy(dtype=float)
    if len(a) < 2 or len(b) < 2:
        raise ValueError("Cohen's d needs at least two values in each group.")
    mean_diff = float(a.mean() - b.mean())
    var_a = float(a.var(ddof=1))
    var_b = float(b.var(ddof=1))
    pooled = np.sqrt(((len(a) - 1) * var_a + (len(b) - 1) * var_b) / (len(a) + len(b) - 2))
    d = float(mean_diff / pooled) if pooled > 0 else 0.0
    magnitude = "negligible"
    abs_d = abs(d)
    if abs_d >= 0.8:
        magnitude = "large"
    elif abs_d >= 0.5:
        magnitude = "medium"
    elif abs_d >= 0.2:
        magnitude = "small"
    return {"cohens_d": d, "mean_difference": mean_diff, "pooled_sd": float(pooled), "magnitude": magnitude}


def cramers_v(chi2: float, n: int, n_rows: int, n_cols: int) -> dict[str, Any]:
    """Cramér's V from a chi-square statistic and the contingency-table size."""
    denom = n * max(min(n_rows - 1, n_cols - 1), 1)
    v = float(np.sqrt(max(chi2, 0.0) / denom)) if n > 0 else 0.0
    magnitude = "negligible"
    if v >= 0.5:
        magnitude = "large"
    elif v >= 0.3:
        magnitude = "medium"
    elif v >= 0.1:
        magnitude = "small"
    return {"cramers_v": v, "magnitude": magnitude, "n": int(n), "rows": int(n_rows), "cols": int(n_cols)}


def acf_pacf_values(series: pd.Series, nlags: int = 20) -> dict[str, Any]:
    """Autocorrelation and partial autocorrelation for choosing an ARIMA order."""
    from statsmodels.tsa.stattools import acf, pacf

    values = pd.to_numeric(series, errors="coerce").dropna().to_numpy(dtype=float)
    if len(values) < 8:
        raise ValueError("ACF and PACF need at least 8 values.")
    nlags = int(min(max(1, nlags), len(values) // 2 - 1))
    acf_vals, acf_conf = acf(values, nlags=nlags, alpha=0.05, fft=True)
    pacf_vals, pacf_conf = pacf(values, nlags=nlags, alpha=0.05, method="ywm")
    return {
        "nlags": nlags,
        "acf": acf_vals.tolist(),
        "pacf": pacf_vals.tolist(),
        "acf_conf": acf_conf.tolist(),
        "pacf_conf": pacf_conf.tolist(),
        "lags": list(range(nlags + 1)),
    }


def cooks_distance_ols(model) -> dict[str, Any]:
    """Cook's distance for a fitted OLS model, with the usual 4/n guide."""
    from statsmodels.stats.outliers_influence import OLSInfluence

    influence = OLSInfluence(model)
    cooks, pvalues = influence.cooks_distance
    cooks = np.asarray(cooks, dtype=float)
    n = int(len(cooks))
    guide = 4.0 / max(n, 1)
    table = pd.DataFrame({
        "row": list(model.resid.index) if hasattr(model.resid, "index") else list(range(n)),
        "cooks_distance": cooks,
        "above_4_over_n": cooks > guide,
    })
    return {
        "guide": guide,
        "n": n,
        "n_above_guide": int((cooks > guide).sum()),
        "max": float(np.nanmax(cooks)) if n else None,
        "table": table.sort_values("cooks_distance", ascending=False),
        "pvalues": np.asarray(pvalues, dtype=float).tolist(),
        "note": "Rows above 4/n move the fit more than usual. Dropping a row is left to the user.",
    }


def breusch_pagan_ols(model) -> dict[str, Any]:
    """Breusch-Pagan test of constant residual variance on a fitted OLS model."""
    from statsmodels.stats.diagnostic import het_breuschpagan

    lm_stat, lm_pvalue, f_stat, f_pvalue = het_breuschpagan(model.resid, model.model.exog)
    constant = bool(lm_pvalue >= 0.05)
    return {
        "lm_statistic": float(lm_stat),
        "lm_pvalue": float(lm_pvalue),
        "f_statistic": float(f_stat),
        "f_pvalue": float(f_pvalue),
        "constant_variance": constant,
        "note": (
            "Residual variance looks roughly constant. The OLS coefficient p-values can be read as usual."
            if constant
            else "Residual variance changes with the fitted values. The OLS p-values assume constant variance, so treat them with caution."
        ),
    }


def robust_scale_columns(
    df: pd.DataFrame,
    columns: list[str],
    group_col: str | None = None,
    train_index: pd.Index | None = None,
) -> tuple[pd.DataFrame, list[str]]:
    """Scale with the median and IQR. Optionally fit the scale inside each group."""
    out = df.copy()
    added = []
    numeric_cols = [c for c in columns if c in out.columns]
    fit_index = train_index if train_index is not None else out.index
    if group_col and group_col in out.columns:
        for col in numeric_cols:
            name = f"{col}_robust_by_{group_col}"
            scaled = pd.Series(np.nan, index=out.index, dtype=float)
            for _, idx in out.groupby(group_col).groups.items():
                train_idx = [i for i in idx if i in set(fit_index)]
                if len(train_idx) < 2:
                    train_idx = list(idx)
                scaler = RobustScaler()
                train_values = pd.to_numeric(out.loc[train_idx, col], errors="coerce").to_numpy().reshape(-1, 1)
                scaler.fit(train_values)
                values = pd.to_numeric(out.loc[idx, col], errors="coerce").to_numpy().reshape(-1, 1)
                scaled.loc[idx] = scaler.transform(values).ravel()
            out[name] = scaled
            added.append(name)
    else:
        scaler = RobustScaler()
        train = out.loc[fit_index, numeric_cols].apply(pd.to_numeric, errors="coerce")
        scaler.fit(train)
        transformed = scaler.transform(out[numeric_cols].apply(pd.to_numeric, errors="coerce"))
        for i, col in enumerate(numeric_cols):
            name = f"{col}_robust"
            out[name] = transformed[:, i]
            added.append(name)
    return out, added


def transform_column(series: pd.Series, method: str, n_quantiles: int = 100, output: str = "normal") -> dict[str, Any]:
    """Yeo-Johnson power transform or a quantile map onto a normal or uniform shape."""
    values = pd.to_numeric(series, errors="coerce")
    observed = values.dropna()
    method = method.lower().replace(" ", "-")
    if method in ("yeo-johnson", "yeojohnson", "yeo_johnson"):
        transformer = PowerTransformer(method="yeo-johnson", standardize=False)
        transformed = transformer.fit_transform(observed.to_numpy().reshape(-1, 1)).ravel()
        result = pd.Series(np.nan, index=series.index, dtype=float)
        result.loc[observed.index] = transformed
        return {
            "method": "yeo-johnson",
            "values": result,
            "lambda": float(transformer.lambdas_[0]),
            "reversible": True,
            "note": "Yeo-Johnson accepts zeros and negative values, which Box-Cox does not.",
        }
    if method in ("quantile-normal", "quantile_normal", "quantile-uniform", "quantile_uniform", "quantile"):
        output_dist = "uniform" if "uniform" in method else "normal"
        n_q = int(min(max(10, n_quantiles), len(observed)))
        transformer = QuantileTransformer(n_quantiles=n_q, output_distribution=output_dist, random_state=42)
        transformed = transformer.fit_transform(observed.to_numpy().reshape(-1, 1)).ravel()
        result = pd.Series(np.nan, index=series.index, dtype=float)
        result.loc[observed.index] = transformed
        return {
            "method": f"quantile-{output_dist}",
            "values": result,
            "n_quantiles": n_q,
            "reversible": False,
            "note": "A quantile map is hard to reverse. Use it for shape, not when original units must be recovered.",
        }
    raise ValueError(f"Unknown transform: {method}")


def permutation_group_test(
    sample_a,
    sample_b,
    statistic: str = "mean",
    n_perm: int = 2000,
    random_state: int = 42,
) -> dict[str, Any]:
    """Shuffle group labels and count how often the shuffled difference is at least as large."""
    a = pd.to_numeric(pd.Series(sample_a), errors="coerce").dropna().to_numpy(dtype=float)
    b = pd.to_numeric(pd.Series(sample_b), errors="coerce").dropna().to_numpy(dtype=float)
    if len(a) < 2 or len(b) < 2:
        raise ValueError("A permutation test needs at least two values in each group.")
    n_perm = int(min(max(100, n_perm), 10000))
    pooled = np.concatenate([a, b])
    n_a = len(a)

    def _stat(left, right) -> float:
        if statistic == "median":
            return float(np.median(left) - np.median(right))
        return float(np.mean(left) - np.mean(right))

    observed = _stat(a, b)
    rng = np.random.default_rng(random_state)
    extreme = 0
    null_stats = []
    for _ in range(n_perm):
        shuffled = rng.permutation(pooled)
        diff = _stat(shuffled[:n_a], shuffled[n_a:])
        null_stats.append(diff)
        if abs(diff) >= abs(observed):
            extreme += 1
    pvalue = (extreme + 1) / (n_perm + 1)
    return {
        "statistic": statistic,
        "observed_difference": observed,
        "p_value": float(pvalue),
        "n_perm": n_perm,
        "n_a": int(n_a),
        "n_b": int(len(b)),
        "null_mean": float(np.mean(null_stats)),
        "exchangeability_note": (
            "The p-value assumes the rows can be reshuffled. Repeated samples from the same hole "
            "or the same plant campaign are not exchangeable; keep those rows together."
        ),
    }


def fisher_exact_table(table) -> dict[str, Any]:
    """Fisher's exact test on a 2×2 contingency table."""
    from scipy.stats import fisher_exact

    array = np.asarray(table, dtype=float)
    if array.shape != (2, 2):
        raise ValueError("Fisher's exact test is offered for a 2×2 table.")
    oddsratio, pvalue = fisher_exact(array)
    return {
        "odds_ratio": float(oddsratio),
        "p_value": float(pvalue),
        "table": array.tolist(),
    }


def balanced_shap_background(
    X: pd.DataFrame,
    y: pd.Series,
    per_class: int = 8,
    random_state: int = 42,
) -> pd.DataFrame:
    """Sample an equal number of rows from each class for a SHAP background."""
    frame = X.copy()
    labels = pd.Series(y, index=frame.index)
    parts = []
    rng = np.random.default_rng(random_state)
    for _, group in frame.groupby(labels.astype(str)):
        take = min(int(per_class), len(group))
        chosen = rng.choice(group.index.to_numpy(), size=take, replace=False)
        parts.append(group.loc[chosen])
    if not parts:
        raise ValueError("No rows available for a balanced SHAP background.")
    return pd.concat(parts, axis=0)


def classification_balanced_accuracy(y_true, y_pred) -> float:
    """Average recall across classes."""
    return float(balanced_accuracy_score(y_true, y_pred))


def forecast_interval_coverage(actual, lower, upper) -> dict[str, Any]:
    """Share of held-out points inside the stated interval, and the average width."""
    actual = np.asarray(actual, dtype=float)
    lower = np.asarray(lower, dtype=float)
    upper = np.asarray(upper, dtype=float)
    if not (len(actual) == len(lower) == len(upper)):
        raise ValueError("Actual values and interval bounds must have the same length.")
    inside = (actual >= lower) & (actual <= upper)
    width = upper - lower
    return {
        "n": int(len(actual)),
        "coverage": float(inside.mean()) if len(actual) else None,
        "n_inside": int(inside.sum()),
        "mean_width": float(np.mean(width)) if len(width) else None,
        "inside": inside.tolist(),
    }
