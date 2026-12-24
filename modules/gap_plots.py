"""Association scores and diagnostic curves for exploration pages."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.inspection import partial_dependence
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor


def predictive_power_score(df: pd.DataFrame, predictor: str, target: str) -> float:
    """Asymmetric score: how well predictor predicts target, including categories."""
    pair = df[[predictor, target]].dropna()
    if len(pair) < 12:
        return 0.0
    x = pair[predictor]
    y = pair[target]
    if pd.api.types.is_numeric_dtype(y):
        y_num = pd.to_numeric(y, errors="coerce")
        baseline = np.mean(np.abs(y_num - y_num.median()))
        if baseline == 0:
            return 1.0 if x.nunique() <= 1 else 0.0
        model = DecisionTreeRegressor(max_depth=4, random_state=42)
        if pd.api.types.is_numeric_dtype(x):
            X = pd.to_numeric(x, errors="coerce").to_numpy().reshape(-1, 1)
        else:
            X = pd.get_dummies(x.astype(str), dummy_na=True).to_numpy()
        model.fit(X, y_num)
        mae = np.mean(np.abs(y_num - model.predict(X)))
        return float(max(0.0, 1.0 - mae / baseline))
    model = DecisionTreeClassifier(max_depth=4, random_state=42)
    if pd.api.types.is_numeric_dtype(x):
        X = pd.to_numeric(x, errors="coerce").to_numpy().reshape(-1, 1)
    else:
        X = pd.get_dummies(x.astype(str), dummy_na=True).to_numpy()
    y_lab = y.astype(str)
    model.fit(X, y_lab)
    acc = float((model.predict(X) == y_lab).mean())
    baseline = float(y_lab.value_counts(normalize=True).iloc[0])
    if baseline >= 1:
        return 1.0
    return float(max(0.0, (acc - baseline) / (1.0 - baseline)))


def pps_matrix(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    scores = pd.DataFrame(index=columns, columns=columns, dtype=float)
    for target in columns:
        for predictor in columns:
            scores.loc[predictor, target] = 1.0 if predictor == target else predictive_power_score(df, predictor, target)
    return scores


def ks_plot_data(a: pd.Series, b: pd.Series) -> dict[str, Any]:
    left = np.sort(pd.to_numeric(a, errors="coerce").dropna().to_numpy())
    right = np.sort(pd.to_numeric(b, errors="coerce").dropna().to_numpy())
    grid = np.unique(np.concatenate([left, right]))
    cdf_a = np.searchsorted(left, grid, side="right") / max(len(left), 1)
    cdf_b = np.searchsorted(right, grid, side="right") / max(len(right), 1)
    gap = np.abs(cdf_a - cdf_b)
    idx = int(np.argmax(gap)) if len(gap) else 0
    stat, pvalue = stats.ks_2samp(left, right) if len(left) and len(right) else (np.nan, np.nan)
    return {
        "x": grid.tolist(),
        "cdf_a": cdf_a.tolist(),
        "cdf_b": cdf_b.tolist(),
        "gap_x": float(grid[idx]) if len(grid) else None,
        "gap": float(gap[idx]) if len(gap) else None,
        "ks_statistic": float(stat) if pd.notna(stat) else None,
        "p_value": float(pvalue) if pd.notna(pvalue) else None,
    }


def cluster_selection_curves(df: pd.DataFrame, columns: list[str], k_max: int = 8) -> pd.DataFrame:
    X = StandardScaler().fit_transform(df[columns].dropna())
    rows = []
    for k in range(2, min(k_max, len(X) - 1) + 1):
        model = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = model.fit_predict(X)
        sil = float(silhouette_score(X, labels)) if len(set(labels)) > 1 else np.nan
        rows.append({"k": k, "inertia": float(model.inertia_), "silhouette": sil})
    return pd.DataFrame(rows)


def pca_cumulative_variance(df: pd.DataFrame, columns: list[str]) -> dict[str, Any]:
    X = StandardScaler().fit_transform(df[columns].dropna())
    n = min(X.shape)
    pca = PCA(n_components=n)
    pca.fit(X)
    ratio = pca.explained_variance_ratio_
    cumulative = np.cumsum(ratio)
    first_two = float(cumulative[1]) if len(cumulative) > 1 else float(cumulative[0])
    return {
        "explained_variance_ratio": ratio.tolist(),
        "cumulative": cumulative.tolist(),
        "first_two": first_two,
        "warn_2d": first_two < 0.6,
    }


def partial_dependence_table(model, X: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    result = partial_dependence(model, X, features=features, kind="average")
    if len(features) == 1:
        return pd.DataFrame({features[0]: result["grid_values"][0], "partial_dependence": result["average"][0]})
    grid_x, grid_y = np.meshgrid(result["grid_values"][0], result["grid_values"][1], indexing="ij")
    return pd.DataFrame(
        {
            features[0]: grid_x.ravel(),
            features[1]: grid_y.ravel(),
            "partial_dependence": result["average"][0].ravel(),
        }
    )


def _impurity(y: np.ndarray, criterion: str) -> float:
    if len(y) == 0:
        return 0.0
    _, counts = np.unique(y, return_counts=True)
    p = counts / counts.sum()
    if criterion == "entropy":
        p = p[p > 0]
        return float(-np.sum(p * np.log2(p)))
    return float(1.0 - np.sum(p ** 2))


def split_impurity_curve(x: pd.Series, y: pd.Series, criterion: str = "gini") -> pd.DataFrame:
    frame = pd.DataFrame({"x": pd.to_numeric(x, errors="coerce"), "y": y}).dropna()
    values = np.sort(frame["x"].unique())
    rows = []
    parent = frame["y"].to_numpy()
    for threshold in values[:-1]:
        left = frame.loc[frame["x"] <= threshold, "y"].to_numpy()
        right = frame.loc[frame["x"] > threshold, "y"].to_numpy()
        weighted = (len(left) * _impurity(left, criterion) + len(right) * _impurity(right, criterion)) / max(len(frame), 1)
        rows.append({"threshold": float(threshold), "impurity": weighted, "criterion": criterion})
    return pd.DataFrame(rows)


def double_descent_curve(X: pd.DataFrame, y: pd.Series, widths: list[int] | None = None) -> pd.DataFrame:
    """Train and validation error against random-feature width, including the interpolation region."""
    from sklearn.linear_model import Ridge
    from sklearn.model_selection import train_test_split

    numeric = X.select_dtypes(include=np.number).dropna()
    target = pd.to_numeric(y.loc[numeric.index], errors="coerce")
    mask = target.notna()
    numeric, target = numeric.loc[mask], target.loc[mask]
    if len(numeric) < 20:
        raise ValueError("Need at least 20 complete rows for the complexity curve.")
    X_train, X_val, y_train, y_val = train_test_split(numeric, target, test_size=0.3, random_state=42)
    scaler = StandardScaler()
    Xt = scaler.fit_transform(X_train)
    Xv = scaler.transform(X_val)
    rng = np.random.default_rng(42)
    widths = widths or [2, 4, 8, 16, max(len(X_train) - 1, 17), len(X_train) + 8, len(X_train) * 2]
    rows = []
    for width in widths:
        weights = rng.normal(size=(Xt.shape[1], width))
        train_feat = np.maximum(Xt @ weights, 0)
        val_feat = np.maximum(Xv @ weights, 0)
        model = Ridge(alpha=1e-6)
        model.fit(train_feat, y_train)
        train_err = float(np.mean((y_train - model.predict(train_feat)) ** 2))
        val_err = float(np.mean((y_val - model.predict(val_feat)) ** 2))
        rows.append({"complexity": int(width), "train_mse": train_err, "validation_mse": val_err})
    return pd.DataFrame(rows)
