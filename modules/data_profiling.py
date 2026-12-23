"""Automated data profiling for upload-time quality assessment."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def _infer_column_role(series: pd.Series) -> str:
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"
    if pd.api.types.is_numeric_dtype(series):
        return "numeric"
    if series.nunique(dropna=True) <= max(15, len(series) * 0.05):
        return "categorical"
    return "text"


def generate_data_profile(df: pd.DataFrame) -> dict[str, Any]:
    """Build a comprehensive profile for a dataframe."""
    rows, cols = df.shape
    missing_pct = (df.isna().sum() / max(rows, 1) * 100).round(2)
    dtypes = df.dtypes.astype(str)

    column_profiles = []
    numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
    high_corr_pairs = []

    if len(numeric_cols) >= 2:
        corr = df[numeric_cols].corr(numeric_only=True)
        for i, a in enumerate(numeric_cols):
            for b in numeric_cols[i + 1 :]:
                val = corr.loc[a, b]
                if abs(val) >= 0.85:
                    high_corr_pairs.append({"col_a": a, "col_b": b, "correlation": round(float(val), 4)})

    outlier_counts = {}
    for col in numeric_cols:
        s = df[col].dropna()
        if len(s) < 10:
            continue
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            continue
        mask = (s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)
        outlier_counts[col] = int(mask.sum())

    for col in df.columns:
        s = df[col]
        prof: dict[str, Any] = {
            "column": col,
            "dtype": str(dtypes[col]),
            "role": _infer_column_role(s),
            "missing_pct": float(missing_pct[col]),
            "unique": int(s.nunique(dropna=True)),
        }
        if prof["role"] == "numeric":
            desc = s.describe()
            prof.update(
                {
                    "mean": round(float(desc.get("mean", np.nan)), 4) if pd.notna(desc.get("mean")) else None,
                    "std": round(float(desc.get("std", np.nan)), 4) if pd.notna(desc.get("std")) else None,
                    "min": round(float(desc.get("min", np.nan)), 4) if pd.notna(desc.get("min")) else None,
                    "max": round(float(desc.get("max", np.nan)), 4) if pd.notna(desc.get("max")) else None,
                    "outliers_iqr": outlier_counts.get(col, 0),
                }
            )
        column_profiles.append(prof)

    suggested_targets = []
    for col in numeric_cols:
        name = col.lower()
        if any(k in name for k in ("recovery", "grade", "yield", "throughput", "target", "response")):
            suggested_targets.append(col)
    if not suggested_targets and numeric_cols:
        suggested_targets = numeric_cols[:3]

    suggested_features = [c for c in numeric_cols if c not in suggested_targets][:10]

    duplicate_rows = int(df.duplicated().sum())

    return {
        "shape": {"rows": rows, "columns": cols},
        "missing_summary": missing_pct.to_dict(),
        "duplicate_rows": duplicate_rows,
        "column_profiles": column_profiles,
        "high_correlation_pairs": high_corr_pairs[:20],
        "outlier_counts": outlier_counts,
        "suggested_targets": suggested_targets,
        "suggested_features": suggested_features,
        "quality_score": profile_quality_score(df),
    }


def profile_quality_score(df: pd.DataFrame) -> float:
    """0-100 data quality score."""
    if df.empty:
        return 0.0
    rows = len(df)
    missing_penalty = df.isna().sum().sum() / max(df.size, 1) * 40
    dup_penalty = df.duplicated().sum() / max(rows, 1) * 20
    const_cols = sum(1 for c in df.columns if df[c].nunique(dropna=True) <= 1)
    const_penalty = const_cols / max(len(df.columns), 1) * 15
    score = 100 - missing_penalty - dup_penalty - const_penalty
    return round(max(0.0, min(100.0, score)), 1)
