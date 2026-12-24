"""Validation, extra models, calibration, and conformal helpers."""

from __future__ import annotations

import copy
from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin, RegressorMixin, clone
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import BaggingRegressor, RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, QuantileRegressor, Ridge
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    r2_score,
    top_k_accuracy_score,
)
from sklearn.model_selection import KFold, StratifiedKFold, cross_val_score, train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.neural_network import MLPClassifier, MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor


def infer_supervised_task(y: pd.Series) -> str:
    """Treat text and low-cardinality integer labels as classes. Continuous numbers are regression."""
    values = pd.Series(y).dropna()
    if values.empty:
        return "regression"
    if pd.api.types.is_bool_dtype(values) or values.dtype.name in ("object", "category", "string"):
        return "classification"
    if pd.api.types.is_numeric_dtype(values):
        numeric = pd.to_numeric(values, errors="coerce").dropna()
        if numeric.empty:
            return "regression"
        integer_like = bool(np.allclose(numeric, np.round(numeric)))
        if integer_like and 1 < int(numeric.nunique()) <= 15:
            return "classification"
        return "regression"
    return "classification"


def labeled_xy(X: pd.DataFrame, y: pd.Series, task: str) -> tuple[pd.DataFrame, pd.Series]:
    """Drop rows with a missing target and keep classification labels in their original form."""
    y = pd.Series(y)
    X = X.loc[y.index]
    keep = y.notna()
    if task == "regression":
        numeric = pd.to_numeric(y, errors="coerce")
        keep = keep & numeric.notna()
        y = numeric
    X = X.loc[keep]
    y = y.loc[keep]
    if y.empty:
        raise ValueError("No labeled rows remain after dropping missing target values.")
    if task == "classification":
        y = preserve_class_labels(y)
    return X, y


def preserve_class_labels(y: pd.Series) -> pd.Series:
    """Keep discrete labels numeric when they started numeric. Do not invent a 'nan' class."""
    if pd.api.types.is_bool_dtype(y) or pd.api.types.is_integer_dtype(y):
        return y
    if y.dtype.name in ("object", "category", "string"):
        return y.astype(str)
    if pd.api.types.is_numeric_dtype(y):
        numeric = pd.to_numeric(y, errors="coerce")
        if numeric.notna().all() and bool(np.allclose(numeric, np.round(numeric))):
            return numeric.round().astype(int)
    return y.astype(str)


def train_val_test_split(X, y, val_size=0.2, test_size=0.2, random_state=42, stratify=None):
    X_temp, X_test, y_temp, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=stratify
    )
    strat_temp = y_temp if stratify is not None else None
    relative_val = val_size / max(1.0 - test_size, 1e-6)
    X_train, X_val, y_train, y_val = train_test_split(
        X_temp, y_temp, test_size=relative_val, random_state=random_state, stratify=strat_temp
    )
    return X_train, X_val, X_test, y_train, y_val, y_test


def group_holdout_split(df: pd.DataFrame, group_col: str, test_fraction: float = 0.2):
    groups = df[group_col].dropna().unique()
    rng = np.random.default_rng(42)
    rng.shuffle(groups)
    n_test = max(1, int(len(groups) * test_fraction))
    test_groups = set(groups[:n_test])
    test_mask = df[group_col].isin(test_groups)
    return df.index[~test_mask], df.index[test_mask]


def null_model_leakage_test(X: pd.DataFrame, y: pd.Series, task: str) -> dict[str, Any]:
    """Shuffle the target. A strong score on nonsense labels suggests leakage."""
    X, y = labeled_xy(X, y, task)
    rng = np.random.default_rng(42)
    y_null = pd.Series(rng.permutation(y.to_numpy()), index=y.index)
    X_train, X_test, y_train, y_test = train_test_split(X, y_null, test_size=0.25, random_state=42)
    pipe = _simple_pipe(
        RandomForestClassifier(n_estimators=50, random_state=42)
        if task == "classification"
        else RandomForestRegressor(n_estimators=50, random_state=42),
        X,
    )
    pipe.fit(X_train, y_train)
    pred = pipe.predict(X_test)
    if task == "classification":
        score = float(accuracy_score(y_test, pred))
        baseline = float(pd.Series(y_test).value_counts(normalize=True).iloc[0])
        leak = score > baseline + 0.15
    else:
        score = float(r2_score(y_test, pred))
        leak = score > 0.2
    return {"null_score": score, "leakage_suspected": leak}


def bayesian_tune(X: pd.DataFrame, y: pd.Series, task: str, n_iter: int = 12) -> dict[str, Any]:
    """Bayesian forest search with a Gaussian-process surrogate and expected improvement.

    The search uses scikit-learn only. scikit-optimize 0.9.0 fails on current NumPy
    (`numpy.int`) and on scikit-learn 1.10 (`GaussianProcessRegressor` has no `n_jobs`).
    """
    import warnings

    from scipy.stats import norm
    from sklearn.exceptions import ConvergenceWarning
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel

    estimator = (
        RandomForestClassifier(random_state=42) if task == "classification" else RandomForestRegressor(random_state=42)
    )
    X, y_fit = labeled_xy(X, y, task)
    pipe = _simple_pipe(estimator, X)
    cv_splits = 3 if len(X) >= 15 else 2
    scoring = "accuracy" if task == "classification" else "r2"
    if task == "classification":
        class_counts = pd.Series(y_fit).value_counts()
        if not class_counts.empty and int(class_counts.min()) >= cv_splits:
            cv = StratifiedKFold(n_splits=cv_splits, shuffle=True, random_state=42)
        else:
            cv = KFold(n_splits=cv_splits, shuffle=True, random_state=42)
    else:
        cv = KFold(n_splits=cv_splits, shuffle=True, random_state=42)

    bounds = {
        "n_estimators": (50.0, 250.0, True),
        "max_depth": (2.0, 16.0, True),
        "min_samples_leaf": (1.0, 8.0, True),
    }
    if task == "regression":
        bounds["max_features"] = (0.3, 1.0, False)
    names = list(bounds)
    lo = np.array([bounds[name][0] for name in names], dtype=float)
    hi = np.array([bounds[name][1] for name in names], dtype=float)
    span = np.maximum(hi - lo, 1e-9)
    rng = np.random.default_rng(42)

    def decode(vector: np.ndarray) -> dict[str, Any]:
        params: dict[str, Any] = {}
        for i, name in enumerate(names):
            low, high, as_int = bounds[name]
            value = float(np.clip(vector[i], low, high))
            params[name] = int(np.clip(round(value), int(low), int(high))) if as_int else value
        return params

    def param_key(params: dict[str, Any]) -> tuple:
        return tuple((name, params[name]) for name in names)

    def as_vector(params: dict[str, Any]) -> np.ndarray:
        return np.array([float(params[name]) for name in names], dtype=float)

    def score_params(params: dict[str, Any]) -> float:
        model = clone(pipe)
        model.set_params(**{f"model__{name}": params[name] for name in names})
        scores = cross_val_score(model, X, y_fit, cv=cv, scoring=scoring, n_jobs=1)
        return float(np.mean(scores))

    n_iter = max(1, int(n_iter))
    n_init = min(n_iter, max(4, n_iter // 3))
    observed: list[dict[str, Any]] = []
    scores: list[float] = []
    seen: set[tuple] = set()

    def draw_candidate(exclude: set[tuple]) -> dict[str, Any] | None:
        for _ in range(40):
            vector = lo + rng.random(len(names)) * (hi - lo)
            params = decode(vector)
            key = param_key(params)
            if key not in exclude:
                return params
        return None

    for _ in range(n_init):
        params = draw_candidate(seen)
        if params is None:
            break
        seen.add(param_key(params))
        observed.append(params)
        scores.append(score_params(params))

    kernel = ConstantKernel(1.0, (1e-2, 1e2)) * Matern(
        length_scale=np.ones(len(names)), length_scale_bounds=(1e-2, 10.0), nu=2.5
    ) + WhiteKernel(noise_level=1e-3, noise_level_bounds=(1e-5, 1e-1))
    while len(scores) < n_iter:
        x_obs = np.vstack([as_vector(params) for params in observed])
        y_obs = np.asarray(scores, dtype=float)
        x_norm = (x_obs - lo) / span
        y_std = float(y_obs.std())
        y_norm = (y_obs - float(y_obs.mean())) / (y_std if y_std > 1e-12 else 1.0)
        gp = GaussianProcessRegressor(kernel=kernel, normalize_y=False, random_state=42, n_restarts_optimizer=1)
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=ConvergenceWarning)
            gp.fit(x_norm, y_norm)

        pool: list[dict[str, Any]] = []
        pool_keys: set[tuple] = set()
        for _ in range(256):
            candidate = draw_candidate(seen | pool_keys)
            if candidate is None:
                break
            pool.append(candidate)
            pool_keys.add(param_key(candidate))
        if not pool:
            break
        cand_norm = (np.vstack([as_vector(params) for params in pool]) - lo) / span
        mu, sigma = gp.predict(cand_norm, return_std=True)
        sigma = np.maximum(sigma, 1e-9)
        best = float(y_norm.max())
        z = (mu - best) / sigma
        expected_improvement = (mu - best) * norm.cdf(z) + sigma * norm.pdf(z)
        chosen = pool[int(np.argmax(expected_improvement))]
        seen.add(param_key(chosen))
        observed.append(chosen)
        scores.append(score_params(chosen))

    if not scores:
        raise RuntimeError("Bayesian search did not evaluate any hyperparameter setting.")

    best_index = int(np.argmax(scores))
    best_raw = observed[best_index]
    best_params = {f"model__{name}": best_raw[name] for name in names}
    best_pipe = clone(pipe)
    best_pipe.set_params(**best_params)
    best_pipe.fit(X, y_fit)
    return {"best_params": best_params, "best_score": float(scores[best_index]), "pipeline": best_pipe}


def _simple_pipe(estimator, X: pd.DataFrame) -> Pipeline:
    num = X.select_dtypes(include=np.number).columns.tolist()
    cat = [c for c in X.columns if c not in num]
    pre = ColumnTransformer(
        [
            ("num", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), num),
            (
                "cat",
                Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))]),
                cat,
            ),
        ]
    )
    return Pipeline([("preprocess", pre), ("model", estimator)])


class ZeroInflatedRegressor(BaseEstimator, RegressorMixin):
    def fit(self, X, y):
        y = np.asarray(y, dtype=float)
        self.zero_model_ = LogisticRegression(max_iter=500)
        nonzero = y != 0
        labels = nonzero.astype(int)
        if len(np.unique(labels)) < 2:
            self.zero_model_ = None
            self.always_zero_ = bool(labels[0] == 0) if len(labels) else True
        else:
            self.zero_model_.fit(X, labels)
            self.always_zero_ = False
        self.reg_ = Ridge()
        if nonzero.sum() >= 2:
            self.reg_.fit(np.asarray(X)[nonzero], y[nonzero])
        else:
            self.reg_.fit(X, y)
        return self

    def predict(self, X):
        X = np.asarray(X)
        if self.zero_model_ is None:
            nonzero = np.zeros(len(X), dtype=bool) if self.always_zero_ else np.ones(len(X), dtype=bool)
        else:
            nonzero = self.zero_model_.predict(X).astype(bool)
        pred = np.zeros(len(X))
        if nonzero.any():
            pred[nonzero] = self.reg_.predict(X[nonzero])
        return pred


class NGBoostRegressorModel(BaseEstimator, RegressorMixin):
    """NGBoost: a boosted model that returns a predictive distribution."""

    def fit(self, X, y):
        from ngboost import NGBRegressor

        self.model_ = NGBRegressor(
            n_estimators=150,
            learning_rate=0.05,
            verbose=False,
            random_state=42,
        )
        self.model_.fit(np.asarray(X, dtype=float), np.asarray(y, dtype=float))
        return self

    def predict(self, X):
        return self.model_.predict(np.asarray(X, dtype=float))

    def predict_dist(self, X):
        dist = self.model_.pred_dist(np.asarray(X, dtype=float))
        return np.asarray(dist.loc, dtype=float), np.asarray(dist.scale, dtype=float)


class TabMRegressor(BaseEstimator, RegressorMixin):
    """TabM: one shared MLP backbone with batch-ensemble members."""

    def __init__(self, epochs: int = 80, lr: float = 0.01):
        self.epochs = epochs
        self.lr = lr

    def fit(self, X, y):
        import torch
        from tabm import TabM

        Xn = np.asarray(X, dtype=np.float32)
        yn = np.asarray(y, dtype=np.float32)
        self.y_mean_ = float(np.mean(yn))
        self.y_std_ = float(np.std(yn) or 1.0)
        target = (yn - self.y_mean_) / self.y_std_
        torch.manual_seed(42)
        self.model_ = TabM.make(n_num_features=Xn.shape[1], d_out=1)
        opt = torch.optim.AdamW(self.model_.parameters(), lr=self.lr, weight_decay=1e-4)
        xt = torch.tensor(Xn)
        yt = torch.tensor(target)
        self.model_.train()
        for _ in range(int(self.epochs)):
            opt.zero_grad()
            pred = self.model_(x_num=xt).squeeze(-1)
            loss = ((pred - yt[:, None]) ** 2).mean()
            loss.backward()
            opt.step()
        self.model_.eval()
        self.n_members_ = int(getattr(self.model_, "k", pred.shape[1]))
        return self

    def predict(self, X):
        import torch

        xt = torch.tensor(np.asarray(X, dtype=np.float32))
        with torch.no_grad():
            pred = self.model_(x_num=xt).squeeze(-1).mean(dim=1).cpu().numpy()
        return pred * self.y_std_ + self.y_mean_


class OutOfCoreRandomPatches(BaseEstimator, RegressorMixin):
    """Fit each tree on a row patch and a column patch from one chunk at a time."""

    def __init__(self, n_estimators: int = 24, chunk_size: int = 40, row_fraction: float = 0.7, col_fraction: float = 0.7):
        self.n_estimators = n_estimators
        self.chunk_size = chunk_size
        self.row_fraction = row_fraction
        self.col_fraction = col_fraction

    def fit(self, X, y):
        frame = X if isinstance(X, pd.DataFrame) else pd.DataFrame(np.asarray(X))
        target = pd.Series(np.asarray(y), index=frame.index)
        columns = list(frame.columns)
        rng = np.random.default_rng(42)
        self.trees_ = []
        self.columns_ = columns
        starts = list(range(0, len(frame), max(8, int(self.chunk_size))))
        if not starts:
            raise ValueError("Out-of-core training needs rows.")
        for tree_i in range(int(self.n_estimators)):
            start = starts[tree_i % len(starts)]
            chunk = frame.iloc[start : start + max(8, int(self.chunk_size))]
            chunk_y = target.loc[chunk.index]
            n_rows = max(4, int(len(chunk) * self.row_fraction))
            n_cols = max(1, int(len(columns) * self.col_fraction))
            row_idx = rng.choice(len(chunk), size=min(n_rows, len(chunk)), replace=False)
            col_idx = rng.choice(len(columns), size=min(n_cols, len(columns)), replace=False)
            chosen_cols = [columns[i] for i in col_idx]
            patch = chunk.iloc[row_idx][chosen_cols].apply(pd.to_numeric, errors="coerce")
            patch = patch.fillna(patch.median(numeric_only=True)).fillna(0.0)
            tree = DecisionTreeRegressor(random_state=42 + tree_i, max_depth=8)
            tree.fit(patch.to_numpy(), chunk_y.iloc[row_idx].to_numpy())
            self.trees_.append((tree, chosen_cols))
        return self

    def predict(self, X):
        frame = X if isinstance(X, pd.DataFrame) else pd.DataFrame(np.asarray(X), columns=self.columns_)
        preds = []
        for tree, chosen_cols in self.trees_:
            patch = frame[chosen_cols].apply(pd.to_numeric, errors="coerce")
            patch = patch.fillna(patch.median(numeric_only=True)).fillna(0.0)
            preds.append(tree.predict(patch.to_numpy()))
        return np.mean(preds, axis=0)


def _ordered_classes(y, class_order=None):
    labels = pd.Series(y).astype(str)
    if class_order:
        ordered = [str(v) for v in class_order if str(v) in set(labels)]
        missing = [v for v in labels.unique() if v not in ordered]
        return np.array(ordered + sorted(missing))
    numeric = pd.to_numeric(labels, errors="coerce")
    if numeric.notna().all():
        return np.array([str(v) for v in sorted(labels.unique(), key=lambda v: float(v))])
    known = ["low", "medium", "med", "high"]
    lowered = {v.lower(): v for v in labels.unique()}
    if set(lowered).issubset(set(known)):
        return np.array([lowered[name] for name in known if name in lowered])
    return np.array(sorted(labels.unique()))


class OrdinalClassifier(BaseEstimator, ClassifierMixin):
    """Cumulative binary classifiers so ordered classes stay ordered."""

    def __init__(self, class_order=None):
        self.class_order = class_order

    def fit(self, X, y):
        labels = pd.Series(y).astype(str).to_numpy()
        self.classes_ = _ordered_classes(labels, self.class_order)
        rank = {label: i for i, label in enumerate(self.classes_)}
        ranks = np.array([rank[v] for v in labels])
        self.models_ = []
        for threshold in range(len(self.classes_) - 1):
            model = LogisticRegression(max_iter=500)
            model.fit(X, (ranks > threshold).astype(int))
            self.models_.append(model)
        return self

    def predict(self, X):
        if not self.models_:
            return np.repeat(self.classes_[0], len(X))
        scores = np.column_stack([m.predict_proba(X)[:, 1] for m in self.models_])
        idx = (scores > 0.5).sum(axis=1)
        return self.classes_[idx]

    def predict_proba(self, X):
        pred = self.predict(X)
        proba = np.zeros((len(pred), len(self.classes_)))
        for i, label in enumerate(pred):
            proba[i, list(self.classes_).index(label)] = 1.0
        return proba


class AdaptiveKNNClassifier(BaseEstimator, ClassifierMixin):
    """Distance-weighted neighbors; shrink k when neighbors are dominated by a rare class."""

    def __init__(self, n_neighbors: int = 7):
        self.n_neighbors = n_neighbors

    def fit(self, X, y):
        self.X_ = np.asarray(X, dtype=float)
        self.y_ = np.asarray(y)
        self.classes_ = np.unique(self.y_)
        counts = pd.Series(self.y_).value_counts()
        self.rare_ = set(counts[counts <= counts.median()].index.tolist())
        return self

    def predict(self, X):
        X = np.asarray(X, dtype=float)
        preds = []
        for row in X:
            dist = np.linalg.norm(self.X_ - row, axis=1)
            order = np.argsort(dist)
            k = min(self.n_neighbors, len(order))
            neigh = self.y_[order[:k]]
            counts = pd.Series(neigh).value_counts()
            dominated_by_rare = (
                len(counts) > 0
                and counts.index[0] in self.rare_
                and float(counts.iloc[0]) / max(len(neigh), 1) >= 0.5
            )
            if dominated_by_rare:
                k = max(1, k // 2)
                neigh = self.y_[order[:k]]
                dist_k = dist[order[:k]]
            else:
                dist_k = dist[order[:k]]
            weights = 1.0 / (dist_k + 1e-6)
            votes = {}
            for label, weight in zip(neigh, weights):
                votes[label] = votes.get(label, 0.0) + weight
            preds.append(max(votes, key=votes.get))
        return np.array(preds)

    def predict_proba(self, X):
        pred = self.predict(X)
        proba = np.zeros((len(pred), len(self.classes_)))
        for i, label in enumerate(pred):
            proba[i, list(self.classes_).index(label)] = 1.0
        return proba


def fit_extra_model(name: str, X: pd.DataFrame, y: pd.Series, task: str, **params) -> dict[str, Any]:
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
    estimator = _estimator_for(name, task, y, params)
    pipe = _simple_pipe(estimator, X)
    # Some custom estimators need numeric matrices.
    if name in {"Zero-inflated regression", "NGBoost", "TabM", "Ordinal classification", "Distance-weighted KNN", "Quantile regression", "GLM", "Focal loss", "Out-of-core random patches", "Cost-complexity pruning"}:
        numeric = X.select_dtypes(include=np.number)
        if numeric.shape[1] == 0:
            raise ValueError(f"{name} needs at least one numeric feature.")
        X_train_n, X_test_n = numeric.loc[X_train.index].fillna(numeric.median()), numeric.loc[X_test.index].fillna(numeric.median())
        if name == "Out-of-core random patches":
            estimator.fit(X_train_n, y_train)
            pred = estimator.predict(X_test_n)
            model = estimator
            Xe = X_test_n
        else:
            scaler = StandardScaler()
            Xt = scaler.fit_transform(X_train_n)
            Xe = scaler.transform(X_test_n)
            estimator.fit(Xt, y_train)
            pred = estimator.predict(Xe)
            model = estimator
    else:
        pipe.fit(X_train, y_train)
        pred = pipe.predict(X_test)
        model = pipe
    result = {"model": model, "name": name}
    if task == "regression" or name in {"Quantile regression", "GLM", "Zero-inflated regression", "NGBoost", "TabM", "Out-of-core random patches"}:
        result["r2"] = float(r2_score(y_test, pred))
        result["mae"] = float(mean_absolute_error(y_test, pred))
        if name == "NGBoost" and hasattr(estimator, "predict_dist"):
            mean, scale = estimator.predict_dist(Xe)
            result["mean_uncertainty"] = float(np.mean(scale))
            result["distribution"] = "ngboost"
        if name == "TabM":
            result["members"] = int(getattr(estimator, "n_members_", 0))
            result["architecture"] = "TabM batch ensemble"
        if name == "Out-of-core random patches":
            result["trees"] = len(getattr(estimator, "trees_", []))
            result["training"] = "chunked row and column patches"
        if name == "Quantile regression":
            result["quantile"] = params.get("quantile", 0.5)
    else:
        result["accuracy"] = float(accuracy_score(y_test, pred))
        result["f1"] = float(f1_score(y_test, pred, average="macro", zero_division=0))
        if hasattr(estimator, "predict_proba") or hasattr(model, "predict_proba"):
            try:
                proba_model = model if hasattr(model, "predict_proba") else estimator
                proba = proba_model.predict_proba(Xe if name in {"Distance-weighted KNN", "Ordinal classification", "Focal loss"} else X_test)
                labels = np.unique(y_test)
                if proba.shape[1] == len(labels) and len(labels) > 2:
                    result["top_2_accuracy"] = float(top_k_accuracy_score(y_test, proba, k=2, labels=labels))
            except Exception:
                pass
        if name == "Focal loss" and hasattr(estimator, "weight_summary_"):
            result.update(estimator.weight_summary_)
        if name == "Ordinal classification":
            result["class_order"] = [str(v) for v in getattr(estimator, "classes_", [])]
    return result


def _estimator_for(name: str, task: str, y: pd.Series, params: dict):
    if name == "Quantile regression":
        return QuantileRegressor(quantile=float(params.get("quantile", 0.5)), alpha=0.0, solver="highs")
    if name == "GLM":
        return GLMWrapper(family=params.get("family", "poisson"))
    if name == "Zero-inflated regression":
        return ZeroInflatedRegressor()
    if name == "NGBoost":
        return NGBoostRegressorModel()
    if name == "Naive Bayes":
        return GaussianNB()
    if name == "Distance-weighted KNN":
        return AdaptiveKNNClassifier(n_neighbors=int(params.get("k", 7)))
    if name == "Cost-complexity pruning":
        return DecisionTreeClassifier(ccp_alpha=float(params.get("ccp_alpha", 0.01)), random_state=42) if task == "classification" else DecisionTreeRegressor(ccp_alpha=float(params.get("ccp_alpha", 0.01)), random_state=42)
    if name == "TabM":
        return TabMRegressor()
    if name == "Out-of-core random patches":
        return OutOfCoreRandomPatches()
    if name == "Ordinal classification":
        return OrdinalClassifier(class_order=params.get("class_order"))
    if name == "Focal loss":
        return FocalLossClassifier(gamma=float(params.get("gamma", 2.0)))
    raise ValueError(name)


class GLMWrapper(BaseEstimator, RegressorMixin):
    def __init__(self, family: str = "poisson"):
        self.family = family

    def fit(self, X, y):
        import statsmodels.api as sm

        Xc = sm.add_constant(np.asarray(X, dtype=float), has_constant="add")
        families = {
            "poisson": sm.families.Poisson(),
            "gamma": sm.families.Gamma(),
            "gaussian": sm.families.Gaussian(),
        }
        self.result_ = sm.GLM(np.asarray(y, dtype=float), Xc, family=families.get(self.family, sm.families.Poisson())).fit()
        return self

    def predict(self, X):
        import statsmodels.api as sm

        Xc = sm.add_constant(np.asarray(X, dtype=float), has_constant="add")
        return self.result_.predict(Xc)


class FocalLossClassifier(BaseEstimator, ClassifierMixin):
    """Train a classifier with focal loss so easy majority rows get less weight."""

    def __init__(self, gamma: float = 2.0, epochs: int = 120, lr: float = 0.05):
        self.gamma = gamma
        self.epochs = epochs
        self.lr = lr

    def fit(self, X, y):
        import torch
        from torch import nn

        Xn = np.asarray(X, dtype=np.float32)
        labels = pd.Series(y).astype(str)
        self.classes_ = np.array(sorted(labels.unique()))
        index = {label: i for i, label in enumerate(self.classes_)}
        yi = np.array([index[v] for v in labels], dtype=np.int64)
        torch.manual_seed(42)
        hidden = min(32, max(8, Xn.shape[1] * 4))
        self.net_ = nn.Sequential(
            nn.Linear(Xn.shape[1], hidden),
            nn.ReLU(),
            nn.Linear(hidden, len(self.classes_)),
        )
        opt = torch.optim.Adam(self.net_.parameters(), lr=self.lr)
        xt = torch.tensor(Xn)
        yt = torch.tensor(yi)
        self.net_.train()
        for _ in range(int(self.epochs)):
            opt.zero_grad()
            logits = self.net_(xt)
            log_prob = torch.log_softmax(logits, dim=1)
            prob = torch.softmax(logits, dim=1)
            pt = prob[torch.arange(len(yt)), yt].clamp(1e-6, 1 - 1e-6)
            focal = -((1.0 - pt) ** float(self.gamma)) * log_prob[torch.arange(len(yt)), yt]
            focal.mean().backward()
            opt.step()
        self.net_.eval()
        with torch.no_grad():
            fitted = torch.softmax(self.net_(xt), dim=1).cpu().numpy()
        pt = fitted[np.arange(len(yi)), yi]
        weights = (1.0 - pt) ** float(self.gamma)
        counts = pd.Series(labels).value_counts()
        majority = counts.index[0]
        easy = (labels.to_numpy() == majority) & (pt >= 0.8)
        hard = pt < 0.5
        self.weight_summary_ = {
            "focal_gamma": float(self.gamma),
            "mean_weight_easy_majority": float(weights[easy].mean()) if easy.any() else None,
            "mean_weight_hard": float(weights[hard].mean()) if hard.any() else None,
            "objective": "focal loss",
        }
        return self

    def predict_proba(self, X):
        import torch

        self.net_.eval()
        with torch.no_grad():
            logits = self.net_(torch.tensor(np.asarray(X, dtype=np.float32)))
            return torch.softmax(logits, dim=1).cpu().numpy()

    def predict(self, X):
        idx = np.argmax(self.predict_proba(X), axis=1)
        return self.classes_[idx]


def prune_random_forest(model, X_val, y_val, task: str) -> dict[str, Any]:
    """Keep the top validation trees and drop the rest."""
    forest = model
    if hasattr(model, "named_steps"):
        forest = model.named_steps["model"]
        X_val_t = model.named_steps["preprocess"].transform(X_val)
    else:
        X_val_t = X_val
    if not hasattr(forest, "estimators_"):
        raise ValueError("A fitted random forest is required.")
    tree_scores = []
    for i, tree in enumerate(forest.estimators_):
        pred = tree.predict(X_val_t)
        score = float(accuracy_score(y_val, pred) if task == "classification" else r2_score(y_val, pred))
        tree_scores.append((score, i))
    tree_scores.sort(reverse=True)
    order = [i for _, i in tree_scores]
    cumulative = []
    kept = []
    for n in range(1, len(order) + 1):
        chosen = order[:n]
        preds = np.mean([forest.estimators_[i].predict(X_val_t) for i in chosen], axis=0)
        if task == "classification":
            score = float(np.mean([accuracy_score(y_val, forest.estimators_[i].predict(X_val_t)) for i in chosen]))
        else:
            score = float(r2_score(y_val, preds))
        cumulative.append({"trees": n, "score": score})
        kept = chosen
        if task == "classification":
            votes = [forest.estimators_[i].predict(X_val_t) for i in chosen]
            stacked = np.vstack(votes)
            pred = []
            for col in stacked.T:
                values, counts = np.unique(col, return_counts=True)
                pred.append(values[int(np.argmax(counts))])
            score = float(accuracy_score(y_val, pred))
            cumulative[-1]["score"] = score
    best = max(cumulative, key=lambda row: row["score"])
    keep_idx = order[: best["trees"]]
    pruned_model = copy.deepcopy(model)
    forest_copy = pruned_model.named_steps["model"] if hasattr(pruned_model, "named_steps") else pruned_model
    forest_copy.estimators_ = [forest.estimators_[i] for i in keep_idx]
    forest_copy.n_estimators = len(forest_copy.estimators_)
    return {"curve": cumulative, "keep": best["trees"], "order": order, "model": pruned_model}


def _binary_labels(y):
    series = pd.Series(y)
    classes = list(pd.unique(series))
    if len(classes) != 2:
        raise ValueError("Platt scaling needs a binary target.")
    if set(pd.to_numeric(series, errors="coerce").dropna().unique()).issubset({0, 1}) and series.nunique() == 2:
        encoded = pd.to_numeric(series).astype(int)
        return encoded, 1
    positive = sorted(classes, key=lambda v: str(v))[-1]
    return (series == positive).astype(int), 1


def calibration_and_platt(model, X_cal, y_cal, X_eval, y_eval) -> dict[str, Any]:
    y_eval_bin, pos_label = _binary_labels(y_eval)
    y_cal_bin, _ = _binary_labels(y_cal)
    if hasattr(model, "named_steps"):
        base = model
        proba = base.predict_proba(X_eval)[:, 1]
    else:
        proba = model.predict_proba(X_eval)[:, 1]
    frac_pos, mean_pred = calibration_curve(y_eval_bin, proba, n_bins=8, strategy="quantile", pos_label=pos_label)
    calibrated = CalibratedClassifierCV(estimator=clone(model) if not hasattr(model, "named_steps") else model, method="sigmoid", cv="prefit")
    # prefit needs an already fitted estimator; clone would be unfitted. Fit a fresh calibrated model on the calibration set via cv.
    fresh = clone(model)
    calibrated = CalibratedClassifierCV(estimator=fresh, method="sigmoid", cv=3)
    calibrated.fit(X_cal, y_cal)
    cal_proba = calibrated.predict_proba(X_eval)[:, 1]
    frac_c, mean_c = calibration_curve(y_eval_bin, cal_proba, n_bins=8, strategy="quantile", pos_label=pos_label)
    return {
        "raw_fraction": frac_pos.tolist(),
        "raw_mean": mean_pred.tolist(),
        "platt_fraction": frac_c.tolist(),
        "platt_mean": mean_c.tolist(),
        "calibrated_model": calibrated,
    }


def conformal_interval(model, X_cal, y_cal, X_new, alpha: float = 0.1) -> dict[str, Any]:
    pred_cal = np.asarray(model.predict(X_cal), dtype=float)
    resid = np.abs(np.asarray(y_cal, dtype=float) - pred_cal)
    q = float(np.quantile(resid, min(1.0, (1 - alpha) * (1 + 1 / max(len(resid), 1)))))
    pred = np.asarray(model.predict(X_new), dtype=float)
    return {"prediction": pred.tolist(), "lower": (pred - q).tolist(), "upper": (pred + q).tolist(), "radius": q, "alpha": alpha}


def conformal_prediction_set(model, X_cal, y_cal, X_new, alpha: float = 0.1) -> dict[str, Any]:
    """Split-conformal prediction sets from 1 - probability of the true class."""
    proba_cal = np.asarray(model.predict_proba(X_cal), dtype=float)
    classes = list(getattr(model, "classes_", np.arange(proba_cal.shape[1])))
    y_values = pd.Series(y_cal).to_numpy()
    class_index = {label: i for i, label in enumerate(classes)}
    scores = []
    for i, label in enumerate(y_values):
        key = label if label in class_index else str(label)
        if key not in class_index:
            # Encoded integer labels against string class names, or the reverse.
            try:
                key = classes[int(label)]
            except Exception:
                key = classes[0]
        idx = class_index.get(key, class_index.get(label, 0))
        scores.append(1.0 - float(proba_cal[i, idx]))
    scores = np.asarray(scores, dtype=float)
    q = float(np.quantile(scores, min(1.0, (1 - alpha) * (1 + 1 / max(len(scores), 1)))))
    proba_new = np.asarray(model.predict_proba(X_new), dtype=float)
    sets = []
    for row in proba_new:
        chosen = [classes[i] for i, p in enumerate(row) if (1.0 - float(p)) <= q]
        if not chosen:
            chosen = [classes[int(np.argmax(row))]]
        sets.append([str(v) for v in chosen])
    return {"sets": sets, "radius": q, "alpha": alpha, "set_sizes": [len(s) for s in sets]}


def top_k_accuracy(y, proba, k: int, classes=None) -> float:
    """Share of rows whose true class is among the top k probabilities."""
    y_values = np.asarray(y)
    scores = np.asarray(proba, dtype=float)
    k = max(1, min(int(k), scores.shape[1]))
    top = np.argsort(scores, axis=1)[:, -k:]
    class_list = list(classes) if classes is not None else list(range(scores.shape[1]))
    hits = []
    for i, label in enumerate(y_values):
        if label in class_list:
            idx = class_list.index(label)
        else:
            idx = int(label)
        hits.append(idx in set(top[i].tolist()))
    return float(np.mean(hits))


def _prepare_categorical_imputers(model):
    """skl2onnx converts string imputers only when missing values are strings."""
    prepared = copy.deepcopy(model)

    def walk(estimator):
        if isinstance(estimator, Pipeline):
            for _, step in estimator.steps:
                walk(step)
        elif isinstance(estimator, ColumnTransformer):
            for _, transformer, _ in estimator.transformers_:
                walk(transformer)
        elif isinstance(estimator, SimpleImputer):
            stats = getattr(estimator, "statistics_", None)
            if stats is not None and getattr(stats, "dtype", None) is not None and stats.dtype.kind in {"U", "S", "O"}:
                estimator.missing_values = "__missing__"
                estimator.statistics_ = np.asarray([str(v) for v in stats], dtype=object)

    walk(prepared)
    return prepared


def export_pipeline_onnx(model, feature_frame: pd.DataFrame) -> bytes:
    """Convert a fitted sklearn pipeline, including categorical columns, to ONNX."""
    from skl2onnx import convert_sklearn
    from skl2onnx.common.data_types import FloatTensorType, StringTensorType

    model = _prepare_categorical_imputers(model)
    initial = []
    for col in feature_frame.columns:
        if pd.api.types.is_numeric_dtype(feature_frame[col]):
            initial.append((str(col), FloatTensorType([None, 1])))
        else:
            initial.append((str(col), StringTensorType([None, 1])))
    onx = convert_sklearn(model, initial_types=initial)
    return onx.SerializeToString()


def score_onnx(onnx_bytes: bytes, feature_frame: pd.DataFrame) -> np.ndarray:
    import onnxruntime as ort

    session = ort.InferenceSession(onnx_bytes, providers=["CPUExecutionProvider"])
    feeds = {}
    inputs = {item.name: item for item in session.get_inputs()}
    for col in feature_frame.columns:
        name = str(col)
        if name not in inputs:
            continue
        series = feature_frame[col]
        if pd.api.types.is_numeric_dtype(series):
            feeds[name] = series.to_numpy(dtype=np.float32).reshape(-1, 1)
        else:
            values = series.astype(object).where(series.notna(), "__missing__").astype(str)
            feeds[name] = values.to_numpy().reshape(-1, 1)
    if not feeds and len(session.get_inputs()) == 1:
        only = session.get_inputs()[0].name
        feeds[only] = feature_frame.to_numpy(dtype=np.float32)
    outputs = session.run(None, feeds)
    return np.asarray(outputs[0])
