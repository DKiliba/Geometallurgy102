"""Class imbalance handling and evaluation."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)
from sklearn.utils.class_weight import compute_class_weight


def analyze_imbalance(y: pd.Series) -> dict[str, Any]:
    counts = y.value_counts()
    total = len(y)
    minority = counts.min()
    majority = counts.max()
    ratio = majority / minority if minority > 0 else np.inf
    return {
        "class_counts": counts.to_dict(),
        "imbalance_ratio": round(float(ratio), 2),
        "is_imbalanced": ratio > 3,
        "minority_class": counts.idxmin(),
        "minority_pct": round(float(minority / total * 100), 2),
    }


def get_class_weights(y: pd.Series) -> dict:
    classes = np.unique(y)
    weights = compute_class_weight("balanced", classes=classes, y=y)
    return dict(zip(classes, weights))


def apply_smote(X: pd.DataFrame, y: pd.Series, random_state: int = 42):
    """SMOTE oversampling for numeric features only."""
    try:
        from imblearn.over_sampling import SMOTE
    except ImportError as exc:
        raise ImportError("imbalanced-learn required for SMOTE") from exc

    numeric = X.select_dtypes(include=np.number)
    if numeric.shape[1] == 0:
        raise ValueError("SMOTE requires numeric features")

    smote = SMOTE(random_state=random_state)
    X_res, y_res = smote.fit_resample(numeric, y)
    return pd.DataFrame(X_res, columns=numeric.columns), pd.Series(y_res)


def evaluate_classification(y_true, y_pred, y_proba=None) -> dict[str, Any]:
    result = {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "f1_macro": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
        "report": classification_report(y_true, y_pred, zero_division=0),
    }
    if y_proba is not None and len(np.unique(y_true)) == 2:
        result["roc_auc"] = float(roc_auc_score(y_true, y_proba))
        fpr, tpr, _ = roc_curve(y_true, y_proba)
        result["roc_curve"] = {"fpr": fpr.tolist(), "tpr": tpr.tolist()}
        prec, rec, _ = precision_recall_curve(y_true, y_proba)
        result["pr_curve"] = {"precision": prec.tolist(), "recall": rec.tolist()}
    return result
