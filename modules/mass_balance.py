"""Mass balance and metallurgical accounting checks."""

from __future__ import annotations

import pandas as pd
import numpy as np


def two_product_balance(feed_grade, concentrate_grade, tail_grade) -> pd.DataFrame:
    """Two-product formulae.

    Mass pull is the concentrate weight percent: (f - t) / (c - t).
    Metal recovery is c/f times that pull: c(f - t) / [f(c - t)].
    A row is impossible when the concentrate is not richer than the feed,
    the tail is richer than the feed, or the two products are not distinct.
    """
    feed = pd.to_numeric(feed_grade, errors="coerce")
    concentrate = pd.to_numeric(concentrate_grade, errors="coerce")
    tail = pd.to_numeric(tail_grade, errors="coerce")
    product_gap = (concentrate - tail).replace(0, np.nan)
    feed_safe = feed.replace(0, np.nan)
    mass_pull = (feed - tail) / product_gap * 100
    recovery = concentrate * (feed - tail) / (feed_safe * product_gap) * 100
    impossible = (concentrate < feed) | (tail > feed) | (concentrate <= tail) | (feed <= 0)
    return pd.DataFrame({
        "mass_pull_pct": mass_pull,
        "recovery_pct": recovery,
        "impossible_grade": impossible.fillna(True),
    })


def calculate_recovery(feed_grade: pd.Series, concentrate_grade: pd.Series, tail_grade: pd.Series) -> pd.Series:
    """Two-product metal recovery in percent. Impossible grade sets are left blank."""
    balance = two_product_balance(feed_grade, concentrate_grade, tail_grade)
    recovery = balance["recovery_pct"].copy()
    recovery[balance["impossible_grade"]] = np.nan
    return recovery


def mass_balance_check(
    df: pd.DataFrame,
    feed_col: str,
    concentrate_col: str,
    tail_col: str,
    tolerance_pct: float = 2.0,
) -> dict:
    """Verify feed ≈ concentrate + tail within tolerance."""
    required = [feed_col, concentrate_col, tail_col]
    missing = [c for c in required if c not in df.columns]
    if missing:
        return {"error": f"Missing columns: {missing}"}

    data = df[required].apply(pd.to_numeric, errors="coerce").dropna()
    if data.empty:
        return {"error": "Feed, concentrate, and tail mass need numeric columns."}
    total = data[feed_col]
    outflow = data[concentrate_col] + data[tail_col]
    imbalance = ((outflow - total) / total.replace(0, np.nan) * 100).abs()
    violations = imbalance > tolerance_pct

    return {
        "rows_checked": len(data),
        "violations": int(violations.sum()),
        "violation_pct": round(float(violations.mean() * 100), 2),
        "max_imbalance_pct": round(float(imbalance.max()), 2),
        "mean_imbalance_pct": round(float(imbalance.mean()), 2),
        "tolerance_pct": tolerance_pct,
        "imbalance_series": imbalance,
    }


def accounting_summary(
    df: pd.DataFrame,
    date_col: str | None,
    feed_grade_col: str,
    recovery_col: str | None = None,
) -> pd.DataFrame:
    """Daily/shift metallurgical accounting summary."""
    data = df.copy()
    if date_col and date_col in data.columns:
        data[date_col] = pd.to_datetime(data[date_col], errors="coerce")
        data["period"] = data[date_col].dt.to_period("D").astype(str)
        group_col = "period"
    else:
        group_col = None

    cols = [feed_grade_col]
    if recovery_col and recovery_col in data.columns:
        cols.append(recovery_col)

    if group_col:
        summary = data.groupby(group_col)[cols].agg(["mean", "std", "count"])
        summary.columns = ["_".join(c).strip() for c in summary.columns]
        return summary.reset_index()

    return data[cols].describe().T
