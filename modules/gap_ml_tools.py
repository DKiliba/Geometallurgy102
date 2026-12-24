"""Validation, extra models, calibration, and conformal helpers."""

from __future__ import annotations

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
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.neural_network import MLPClassifier, MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor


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
    from skopt import BayesSearchCV
    from skopt.space import Integer, Real

    estimator = (
        RandomForestClassifier(random_state=42) if task == "classification" else RandomForestRegressor(random_state=42)
    )
    pipe = _simple_pipe(estimator, X)
    space = {
        "model__n_estimators": Integer(50, 250),
        "model__max_depth": Integer(2, 16),
        "model__min_samples_leaf": Integer(1, 8),
    }
    if task == "regression":
        space["model__max_features"] = Real(0.3, 1.0)
    cv = 3 if len(X) >= 15 else 2
    search = BayesSearchCV(pipe, space, n_iter=n_iter, cv=cv, random_state=42, n_jobs=1)
    search.fit(X, y)
    return {"best_params": dict(search.best_params_), "best_score": float(search.best_score_), "pipeline": search.best_estimator_}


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


class NGBoostLikeRegressor(BaseEstimator, RegressorMixin):
    """Boosted mean model plus residual scale, returning a predictive distribution."""

    def fit(self, X, y):
        from sklearn.ensemble import GradientBoostingRegressor

        self.mean_model_ = GradientBoostingRegressor(random_state=42)
        self.mean_model_.fit(X, y)
        resid = np.asarray(y) - self.mean_model_.predict(X)
        self.scale_model_ = GradientBoostingRegressor(random_state=42)
        self.scale_model_.fit(X, np.log(np.abs(resid) + 1e-3))
        return self

    def predict(self, X):
        return self.mean_model_.predict(X)

    def predict_dist(self, X):
        mean = self.mean_model_.predict(X)
        scale = np.exp(self.scale_model_.predict(X))
        return mean, scale


class TabMEnsemble(BaseEstimator, RegressorMixin):
    """Parameter-efficient MLP ensemble: several small networks, averaged."""

    def __init__(self, n_members: int = 5, hidden: int = 32):
        self.n_members = n_members
        self.hidden = hidden

    def fit(self, X, y):
        self.members_ = []
        for seed in range(self.n_members):
            model = MLPRegressor(hidden_layer_sizes=(self.hidden,), max_iter=400, random_state=seed)
            model.fit(X, y)
            self.members_.append(model)
        return self

    def predict(self, X):
        preds = np.column_stack([m.predict(X) for m in self.members_])
        return preds.mean(axis=1)


class OrdinalClassifier(BaseEstimator, ClassifierMixin):
    """Cumulative binary classifiers so ordered classes stay ordered."""

    def fit(self, X, y):
        y = np.asarray(y)
        self.classes_ = np.unique(y)
        self.models_ = []
        for threshold in self.classes_[:-1]:
            model = LogisticRegression(max_iter=500)
            model.fit(X, (y > threshold).astype(int))
            self.models_.append(model)
        return self

    def predict(self, X):
        scores = np.column_stack([m.predict_proba(X)[:, 1] for m in self.models_])
        idx = (scores > 0.5).sum(axis=1)
        return self.classes_[idx]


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
            if len(neigh) and pd.Series(neigh).value_counts(normalize=True).iloc[0] < 0.6:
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
    return result


def _estimator_for(name: str, task: str, y: pd.Series, params: dict):
    if name == "Quantile regression":
        return QuantileRegressor(quantile=float(params.get("quantile", 0.5)), alpha=0.0, solver="highs")
    if name == "GLM":
        return GLMWrapper(family=params.get("family", "poisson"))
    if name == "Zero-inflated regression":
        return ZeroInflatedRegressor()
    if name == "NGBoost":
        return NGBoostLikeRegressor()
    if name == "Naive Bayes":
        return GaussianNB()
    if name == "Distance-weighted KNN":
        return AdaptiveKNNClassifier(n_neighbors=int(params.get("k", 7)))
    if name == "Cost-complexity pruning":
        return DecisionTreeClassifier(ccp_alpha=float(params.get("ccp_alpha", 0.01)), random_state=42) if task == "classification" else DecisionTreeRegressor(ccp_alpha=float(params.get("ccp_alpha", 0.01)), random_state=42)
    if name == "TabM":
        return TabMEnsemble()
    if name == "Out-of-core random patches":
        base = RandomForestRegressor(n_estimators=20, max_samples=0.6, max_features=0.6, random_state=42, bootstrap=True)
        return base
    if name == "Ordinal classification":
        return OrdinalClassifier()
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
    def __init__(self, gamma: float = 2.0):
        self.gamma = gamma

    def fit(self, X, y):
        self.base_ = RandomForestClassifier(n_estimators=80, random_state=42)
        self.base_.fit(X, y)
        proba = self.base_.predict_proba(X)
        classes = list(self.base_.classes_)
        y_idx = np.array([classes.index(v) for v in y])
        pt = proba[np.arange(len(y)), y_idx]
        weights = (1.0 - pt) ** self.gamma
        self.model_ = RandomForestClassifier(n_estimators=80, random_state=42)
        self.model_.fit(X, y, sample_weight=weights)
        self.classes_ = self.model_.classes_
        return self

    def predict(self, X):
        return self.model_.predict(X)

    def predict_proba(self, X):
        return self.model_.predict_proba(X)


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
            # trees predict class codes; majority via rounded mean is only a curve, report mean tree accuracy trend
            score = float(np.mean([accuracy_score(y_val, forest.estimators_[i].predict(X_val_t)) for i in chosen]))
        else:
            score = float(r2_score(y_val, preds))
        cumulative.append({"trees": n, "score": score})
        kept = chosen
    best = max(cumulative, key=lambda row: row["score"])
    return {"curve": cumulative, "keep": best["trees"], "order": order}


def calibration_and_platt(model, X_cal, y_cal, X_eval, y_eval) -> dict[str, Any]:
    if hasattr(model, "named_steps"):
        base = model
        proba = base.predict_proba(X_eval)[:, 1]
    else:
        proba = model.predict_proba(X_eval)[:, 1]
    frac_pos, mean_pred = calibration_curve(y_eval, proba, n_bins=8, strategy="quantile")
    calibrated = CalibratedClassifierCV(estimator=clone(model) if not hasattr(model, "named_steps") else model, method="sigmoid", cv="prefit")
    # prefit needs an already fitted estimator; clone would be unfitted. Fit a fresh calibrated model on the calibration set via cv.
    fresh = clone(model)
    calibrated = CalibratedClassifierCV(estimator=fresh, method="sigmoid", cv=3)
    calibrated.fit(X_cal, y_cal)
    cal_proba = calibrated.predict_proba(X_eval)[:, 1]
    frac_c, mean_c = calibration_curve(y_eval, cal_proba, n_bins=8, strategy="quantile")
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
