"""Rigorous model validation: CV, learning curves, block/time splits."""

from __future__ import annotations

from typing import Any, Callable

import numpy as np
import pandas as pd
from sklearn.model_selection import (
    KFold,
    StratifiedKFold,
    TimeSeriesSplit,
    cross_validate,
    learning_curve,
)


def block_holdout_split(
    df: pd.DataFrame,
    block_col: str,
    test_fraction: float = 0.2,
) -> tuple[pd.Index, pd.Index]:
    """Hold out entire spatial/geological blocks for validation."""
    blocks = df[block_col].dropna().unique()
    rng = np.random.default_rng(42)
    rng.shuffle(blocks)
    n_test = max(1, int(len(blocks) * test_fraction))
    test_blocks = set(blocks[:n_test])
    test_mask = df[block_col].isin(test_blocks)
    train_idx = df.index[~test_mask]
    test_idx = df.index[test_mask]
    return train_idx, test_idx


def time_holdout_split(
    df: pd.DataFrame,
    time_col: str,
    test_fraction: float = 0.2,
) -> tuple[pd.Index, pd.Index]:
    """Chronological holdout — train on past, test on future."""
    ordered = df.sort_values(time_col)
    n_test = max(1, int(len(ordered) * test_fraction))
    split = len(ordered) - n_test
    train_idx = ordered.index[:split]
    test_idx = ordered.index[split:]
    return train_idx, test_idx


def cross_validate_model(
    estimator,
    X: pd.DataFrame,
    y: pd.Series,
    task: str = "regression",
    n_splits: int = 5,
    scoring: list[str] | None = None,
) -> dict[str, Any]:
    """K-fold CV with metric summaries and confidence intervals."""
    if task == "classification":
        cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
        default_scoring = ["accuracy", "f1_macro", "precision_macro", "recall_macro"]
    else:
        cv = KFold(n_splits=n_splits, shuffle=True, random_state=42)
        default_scoring = ["r2", "neg_mean_absolute_error", "neg_root_mean_squared_error"]

    scoring = scoring or default_scoring
    results = cross_validate(estimator, X, y, cv=cv, scoring=scoring, return_train_score=True)

    summary = {}
    for key, values in results.items():
        if not key.startswith("test_"):
            continue
        metric = key.replace("test_", "")
        arr = np.array(values)
        if metric.startswith("neg_"):
            arr = -arr
            metric = metric.replace("neg_", "")
        summary[metric] = {
            "mean": float(np.mean(arr)),
            "std": float(np.std(arr)),
            "ci95_low": float(np.mean(arr) - 1.96 * np.std(arr) / np.sqrt(len(arr))),
            "ci95_high": float(np.mean(arr) + 1.96 * np.std(arr) / np.sqrt(len(arr))),
            "fold_scores": [float(v) for v in arr],
        }

    return {"n_splits": n_splits, "task": task, "metrics": summary, "raw": results}


def learning_curve_data(
    estimator,
    X: pd.DataFrame,
    y: pd.Series,
    task: str = "regression",
    train_sizes: np.ndarray | None = None,
) -> dict[str, Any]:
    """Generate learning curve arrays for plotting."""
    if train_sizes is None:
        train_sizes = np.linspace(0.1, 1.0, 8)

    scoring = "r2" if task == "regression" else "accuracy"
    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42) if task == "classification" else 3

    sizes, train_scores, val_scores = learning_curve(
        estimator, X, y, train_sizes=train_sizes, cv=cv, scoring=scoring, n_jobs=None
    )
    return {
        "train_sizes": sizes.tolist(),
        "train_scores_mean": train_scores.mean(axis=1).tolist(),
        "train_scores_std": train_scores.std(axis=1).tolist(),
        "val_scores_mean": val_scores.mean(axis=1).tolist(),
        "val_scores_std": val_scores.std(axis=1).tolist(),
        "scoring": scoring,
    }


def train_validation_test_indices(n_rows: int, val_fraction: float = 0.2, test_fraction: float = 0.2, random_state: int = 42):
    """Return index positions for a train / validation / one-use test split."""
    rng = np.random.default_rng(random_state)
    order = rng.permutation(n_rows)
    n_test = max(1, int(n_rows * test_fraction))
    n_val = max(1, int(n_rows * val_fraction))
    test_idx = order[:n_test]
    val_idx = order[n_test : n_test + n_val]
    train_idx = order[n_test + n_val :]
    return train_idx, val_idx, test_idx


def time_series_cv_splits(n_samples: int, n_splits: int = 5) -> list[tuple[np.ndarray, np.ndarray]]:
    """Return index pairs for expanding-window time series CV."""
    tscv = TimeSeriesSplit(n_splits=n_splits)
    dummy = np.arange(n_samples)
    return [(tr, te) for tr, te in tscv.split(dummy)]
