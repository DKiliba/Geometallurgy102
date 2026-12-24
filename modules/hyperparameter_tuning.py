"""Hyperparameter tuning and AutoML-lite."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import RandomizedSearchCV, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.metrics import accuracy_score, f1_score, r2_score, mean_absolute_error


def _build_preprocessor(X: pd.DataFrame) -> ColumnTransformer:
    num_feats = X.select_dtypes(include=np.number).columns.tolist()
    cat_feats = [c for c in X.columns if c not in num_feats]
    return ColumnTransformer(
        transformers=[
            (
                "num",
                Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]),
                num_feats,
            ),
            (
                "cat",
                Pipeline([
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    ("onehot", OneHotEncoder(handle_unknown="ignore")),
                ]),
                cat_feats,
            ),
        ]
    )


def _model_search_space(task: str) -> list[tuple[str, Any, dict]]:
    from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier, GradientBoostingRegressor, GradientBoostingClassifier
    from sklearn.linear_model import Ridge, LogisticRegression

    spaces = []
    if task == "regression":
        spaces = [
            (
                "RandomForest",
                RandomForestRegressor(random_state=42),
                {"model__n_estimators": [100, 200, 400], "model__max_depth": [None, 5, 10, 20], "model__min_samples_leaf": [1, 2, 5]},
            ),
            (
                "GradientBoosting",
                GradientBoostingRegressor(random_state=42),
                {"model__n_estimators": [100, 200], "model__learning_rate": [0.01, 0.05, 0.1], "model__max_depth": [3, 5, 7]},
            ),
            (
                "Ridge",
                Ridge(),
                {"model__alpha": [0.01, 0.1, 1.0, 10.0, 100.0]},
            ),
        ]
        try:
            import xgboost as xgb
            spaces.append((
                "XGBoost",
                xgb.XGBRegressor(random_state=42, verbosity=0),
                {"model__n_estimators": [100, 300], "model__max_depth": [3, 6, 9], "model__learning_rate": [0.01, 0.1]},
            ))
        except ImportError:
            pass
    else:
        spaces = [
            (
                "RandomForest",
                RandomForestClassifier(random_state=42),
                {"model__n_estimators": [100, 200], "model__max_depth": [None, 5, 10], "model__min_samples_leaf": [1, 2, 5]},
            ),
            (
                "GradientBoosting",
                GradientBoostingClassifier(random_state=42),
                {"model__n_estimators": [100, 200], "model__learning_rate": [0.05, 0.1], "model__max_depth": [3, 5]},
            ),
            (
                "LogisticRegression",
                LogisticRegression(max_iter=2000),
                {"model__C": [0.01, 0.1, 1.0, 10.0]},
            ),
        ]
    return spaces


def tune_model(
    X: pd.DataFrame,
    y: pd.Series,
    task: str = "regression",
    n_iter: int = 20,
    test_size: float = 0.2,
) -> dict[str, Any]:
    """Randomized search on top model families."""
    preprocessor = _build_preprocessor(X)
    spaces = _model_search_space(task)
    scoring = "r2" if task == "regression" else "f1_macro"

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=42,
        stratify=y if task == "classification" else None,
    )

    best_result = None
    all_results = []

    for name, estimator, param_grid in spaces:
        pipe = Pipeline([("preprocess", preprocessor), ("model", estimator)])
        search = RandomizedSearchCV(
            pipe, param_grid, n_iter=min(n_iter, max(5, len(param_grid) * 3)),
            cv=3, scoring=scoring, random_state=42, n_jobs=-1,
        )
        try:
            search.fit(X_train, y_train)
            y_pred = search.predict(X_test)
            if task == "regression":
                metrics = {"r2": float(r2_score(y_test, y_pred)), "mae": float(mean_absolute_error(y_test, y_pred))}
            else:
                metrics = {"accuracy": float(accuracy_score(y_test, y_pred)), "f1": float(f1_score(y_test, y_pred, average="macro", zero_division=0))}
            row = {"model": name, "best_params": search.best_params_, "cv_score": float(search.best_score_), **metrics}
            all_results.append(row)
            if best_result is None or row["cv_score"] > best_result["cv_score"]:
                best_result = {**row, "pipeline": search.best_estimator_}
        except Exception as exc:
            all_results.append({"model": name, "error": str(exc)})

    return {"task": task, "results": all_results, "best": best_result}


def bayesian_tune_model(X: pd.DataFrame, y: pd.Series, task: str = "regression", n_iter: int = 12) -> dict[str, Any]:
    """Bayesian search over continuous forest hyperparameters."""
    from modules.gap_ml_tools import bayesian_tune

    return bayesian_tune(X, y, task=task, n_iter=n_iter)


def automl_lite(
    df: pd.DataFrame,
    target: str,
    features: list[str] | None = None,
    max_features: int = 15,
) -> dict[str, Any]:
    """Auto feature selection + tuning pipeline."""
    y = df[target]
    task = "classification" if y.dtype.name in ("object", "category") or y.nunique() <= 15 else "regression"

    if features is None:
        numeric = df.select_dtypes(include=np.number).columns.tolist()
        candidates = [c for c in numeric if c != target]
        if len(candidates) > max_features:
            corrs = df[candidates].corrwith(y).abs().sort_values(ascending=False)
            features = corrs.head(max_features).index.tolist()
        else:
            features = candidates

    X = df[features].copy()
    tune_out = tune_model(X, y, task=task, n_iter=15)
    return {"task": task, "features": features, "target": target, **tune_out}
