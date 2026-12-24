"""Data-quality checks: fuzzy duplicates, issue audit, Mahalanobis, leakage."""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import chi2
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler


_LEAKY_NAME = re.compile(
    r"(target|label|outcome|result|after|post_|future|lead_|next_|_lead|forward)",
    re.IGNORECASE,
)


def _text_key(row: pd.Series, columns: list[str]) -> str:
    parts = []
    for col in columns:
        value = row[col]
        parts.append("" if pd.isna(value) else str(value).strip().lower())
    return " | ".join(parts)


def fuzzy_duplicate_pairs(
    df: pd.DataFrame,
    columns: list[str] | None = None,
    threshold: float = 0.88,
    max_pairs: int = 200,
) -> pd.DataFrame:
    """Find near-duplicate records inside buckets so every pair is not compared."""
    if df.empty:
        return pd.DataFrame(columns=["row_a", "row_b", "similarity", "bucket"])

    use_cols = columns or [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
    if not use_cols:
        use_cols = list(df.columns[: min(4, df.shape[1])])

    keys = df.apply(lambda row: _text_key(row, use_cols), axis=1)
    buckets: dict[str, list[Any]] = {}
    for idx, key in keys.items():
        token = re.sub(r"[^a-z0-9]", "", key)
        bucket = token[:2] or "_"
        buckets.setdefault(bucket, []).append(idx)

    rows = []
    for bucket, members in buckets.items():
        if len(members) < 2:
            continue
        # Cap bucket size so one crowded bucket cannot explode.
        members = members[:80]
        for i, left in enumerate(members):
            left_key = keys.loc[left]
            for right in members[i + 1 :]:
                score = SequenceMatcher(None, left_key, keys.loc[right]).ratio()
                if score >= threshold and left_key != keys.loc[right]:
                    rows.append(
                        {
                            "row_a": left,
                            "row_b": right,
                            "similarity": round(float(score), 4),
                            "bucket": bucket,
                        }
                    )
                    if len(rows) >= max_pairs:
                        return pd.DataFrame(rows)
    return pd.DataFrame(rows)


def mahalanobis_scores(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Mahalanobis distance using the inverse covariance of the selected columns."""
    numeric = df[columns].apply(pd.to_numeric, errors="coerce")
    complete = numeric.dropna()
    if complete.shape[0] < len(columns) + 2 or complete.shape[1] < 2:
        raise ValueError("Mahalanobis scoring needs at least two numeric columns and enough complete rows.")

    values = complete.to_numpy(dtype=float)
    mean = values.mean(axis=0)
    cov = np.cov(values, rowvar=False)
    if cov.ndim == 0:
        cov = np.array([[float(cov)]])
    # Ridge the covariance so a near-singular matrix still inverts.
    cov = cov + np.eye(cov.shape[0]) * 1e-6
    inv = np.linalg.pinv(cov)
    delta = values - mean
    dist = np.sqrt(np.einsum("ij,jk,ik->i", delta, inv, delta))
    cutoff = float(np.sqrt(chi2.ppf(0.975, df=values.shape[1])))
    out = pd.DataFrame(
        {
            "row": complete.index,
            "mahalanobis": np.round(dist, 4),
            "outlier": dist > cutoff,
        }
    )
    out.attrs["cutoff"] = cutoff
    return out


def label_and_issue_audit(
    df: pd.DataFrame,
    target: str | None = None,
    max_rows: int = 300,
) -> dict[str, Any]:
    """Flag likely label errors, outliers, out-of-distribution rows, and near-duplicates."""
    work = df.head(max_rows).copy()
    numeric_cols = work.select_dtypes(include=np.number).columns.tolist()
    flags = []

    fuzzy = fuzzy_duplicate_pairs(work, threshold=0.9, max_pairs=50)
    near_rows = set()
    if not fuzzy.empty:
        near_rows.update(fuzzy["row_a"].tolist())
        near_rows.update(fuzzy["row_b"].tolist())

    outlier_rows = set()
    ood_rows = set()
    if len(numeric_cols) >= 2 and len(work) >= 8:
        filled = SimpleImputer(strategy="median").fit_transform(work[numeric_cols])
        scaled = StandardScaler().fit_transform(filled)
        iso = IsolationForest(random_state=42, contamination=0.08)
        pred = iso.fit_predict(scaled)
        ood_rows = set(work.index[pred == -1].tolist())
        try:
            maha = mahalanobis_scores(work, numeric_cols[: min(8, len(numeric_cols))])
            outlier_rows = set(maha.loc[maha["outlier"], "row"].tolist())
        except ValueError:
            outlier_rows = set()

    label_rows = set()
    if target and target in work.columns and len(numeric_cols) >= 1:
        feature_cols = [c for c in numeric_cols if c != target]
        if feature_cols:
            filled = SimpleImputer(strategy="median").fit_transform(work[feature_cols])
            scaled = StandardScaler().fit_transform(filled)
            k = min(5, len(work) - 1)
            if k >= 1:
                nn = NearestNeighbors(n_neighbors=k + 1)
                nn.fit(scaled)
                _, indices = nn.kneighbors(scaled)
                labels = work[target].astype(str).to_numpy()
                for i, neigh in enumerate(indices):
                    neighbor_labels = labels[neigh[1:]]
                    if len(neighbor_labels) and (neighbor_labels != labels[i]).mean() >= 0.8:
                        label_rows.add(work.index[i])

    for idx in work.index:
        reasons = []
        if idx in label_rows:
            reasons.append("likely mislabeled")
        if idx in outlier_rows:
            reasons.append("outlier")
        if idx in ood_rows:
            reasons.append("out-of-distribution")
        if idx in near_rows:
            reasons.append("near-duplicate")
        if reasons:
            flags.append({"row": idx, "issues": ", ".join(reasons)})

    return {
        "flagged": pd.DataFrame(flags),
        "near_duplicates": fuzzy,
        "n_flagged": len(flags),
        "rows_reviewed": len(work),
    }


def leaky_variable_flags(df: pd.DataFrame, target: str | None = None) -> pd.DataFrame:
    """Flag columns that would not be known at prediction time."""
    rows = []
    target_l = (target or "").lower()
    for col in df.columns:
        reasons = []
        name = str(col)
        if _LEAKY_NAME.search(name):
            reasons.append("name looks like a result, future value, or forward lead")
        if target and col != target and target_l and target_l in name.lower():
            reasons.append("name contains the target")
        if re.search(r"lag_-\d|lead_\d", name, re.IGNORECASE):
            reasons.append("forward lag")
        if target and col != target and pd.api.types.is_numeric_dtype(df[col]) and pd.api.types.is_numeric_dtype(df[target]):
            pair = df[[col, target]].dropna()
            if len(pair) >= 8:
                corr = pair[col].corr(pair[target])
                if pd.notna(corr) and abs(float(corr)) >= 0.98:
                    reasons.append(f"almost identical to the target (r={corr:.3f})")
        if reasons:
            rows.append({"column": col, "reasons": "; ".join(reasons)})
    return pd.DataFrame(rows)


def leakage_audit(
    df: pd.DataFrame,
    target: str | None = None,
    features: list[str] | None = None,
    split_kind: str = "random",
    time_col: str | None = None,
    group_col: str | None = None,
    preprocessing_fit_on_full_table: bool = False,
) -> list[dict[str, str]]:
    """Warn about common leakage paths before modeling."""
    warnings: list[dict[str, str]] = []
    if preprocessing_fit_on_full_table:
        warnings.append(
            {
                "check": "preprocessing",
                "detail": "A scaler or imputer fit on the full table leaks test rows into training.",
            }
        )

    feature_list = features or [c for c in df.columns if c != target]
    leaky = leaky_variable_flags(df[feature_list + ([target] if target and target in df.columns else [])], target=target)
    if not leaky.empty:
        for _, row in leaky.iterrows():
            if target and row["column"] == target:
                continue
            warnings.append({"check": "leaky variable", "detail": f"{row['column']}: {row['reasons']}"})

    if time_col and time_col in df.columns and split_kind == "random":
        warnings.append(
            {
                "check": "time split",
                "detail": f"A random split on time column '{time_col}' lets future rows train a model scored on the past.",
            }
        )
    if group_col and group_col in df.columns and split_kind == "random":
        warnings.append(
            {
                "check": "group split",
                "detail": f"A random split can put the same '{group_col}' group in both train and test.",
            }
        )
    if target and target in feature_list:
        warnings.append({"check": "target in features", "detail": "The target column is included in the feature list."})
    return warnings
