"""Model monitoring and drift detection."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats


def population_stability_index(expected: pd.Series, actual: pd.Series, n_bins: int = 10) -> float:
    """PSI for drift detection."""
    exp = pd.to_numeric(expected, errors="coerce").astype(float).dropna()
    act = pd.to_numeric(actual, errors="coerce").astype(float).dropna()
    sample_size = min(len(exp), len(act))
    if sample_size < 2:
        return np.nan

    # Ten equal-width bins need a longer sample. A short table still gets a
    # PSI value, and a chart, by using fewer bins.
    bins_used = min(max(int(n_bins), 2), max(2, sample_size // 2))
    low = min(float(exp.min()), float(act.min()))
    high = max(float(exp.max()), float(act.max()))
    if not np.isfinite(low) or not np.isfinite(high):
        return np.nan
    if low == high:
        return 0.0

    bins = np.linspace(low, high, bins_used + 1)
    exp_hist, _ = np.histogram(exp, bins=bins)
    act_hist, _ = np.histogram(act, bins=bins)

    exp_pct = exp_hist / max(exp_hist.sum(), 1)
    act_pct = act_hist / max(act_hist.sum(), 1)
    exp_pct = np.clip(exp_pct, 0.0001, None)
    act_pct = np.clip(act_pct, 0.0001, None)
    psi = np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct))
    return round(float(psi), 4)


def ks_drift_test(reference: pd.Series, current: pd.Series) -> dict[str, Any]:
    stat, p_value = stats.ks_2samp(reference.dropna(), current.dropna())
    return {
        "ks_statistic": round(float(stat), 4),
        "p_value": round(float(p_value), 6),
        "drift_detected": p_value < 0.05,
    }


def feature_drift_report(
    reference_df: pd.DataFrame,
    current_df: pd.DataFrame,
    columns: list[str] | None = None,
) -> pd.DataFrame:
    """PSI + KS drift report per feature."""
    cols = columns or [c for c in reference_df.columns if c in current_df.columns]
    rows = []
    for col in cols:
        if not pd.api.types.is_numeric_dtype(reference_df[col]):
            continue
        ref = reference_df[col]
        cur = current_df[col]
        psi = population_stability_index(ref, cur)
        ks = ks_drift_test(ref, cur)
        severity = "stable"
        if psi and psi > 0.25:
            severity = "high"
        elif psi and psi > 0.1:
            severity = "moderate"
        rows.append({
            "feature": col,
            "psi": psi,
            "ks_statistic": ks["ks_statistic"],
            "ks_p_value": ks["p_value"],
            "drift_detected": ks["drift_detected"] or (psi and psi > 0.1),
            "severity": severity,
            "ref_mean": round(float(ref.mean()), 4),
            "cur_mean": round(float(cur.mean()), 4),
        })
    return pd.DataFrame(rows)


def bhattacharyya_distance(reference: pd.Series, current: pd.Series, n_bins: int = 10) -> float:
    ref = pd.to_numeric(reference, errors="coerce").dropna()
    cur = pd.to_numeric(current, errors="coerce").dropna()
    if len(ref) < n_bins or len(cur) < n_bins:
        return float("nan")
    bins = np.linspace(min(ref.min(), cur.min()), max(ref.max(), cur.max()), n_bins + 1)
    p, _ = np.histogram(ref, bins=bins, density=False)
    q, _ = np.histogram(cur, bins=bins, density=False)
    p = p / max(p.sum(), 1)
    q = q / max(q.sum(), 1)
    coeff = float(np.sum(np.sqrt(p * q)))
    coeff = min(max(coeff, 1e-12), 1.0)
    return round(float(-np.log(coeff)), 4)


def multivariate_covariate_shift(reference_df: pd.DataFrame, current_df: pd.DataFrame, columns: list[str]) -> dict[str, Any]:
    """Compare reconstruction error of current rows with the training reconstruction loss."""
    from sklearn.preprocessing import StandardScaler
    from modules.gap_cluster import fit_autoencoder, reconstruction_errors

    ref = reference_df[columns].apply(pd.to_numeric, errors="coerce").dropna()
    cur = current_df[columns].apply(pd.to_numeric, errors="coerce").dropna()
    scaler = StandardScaler()
    ref_scaled = scaler.fit_transform(ref)
    cur_scaled = scaler.transform(cur)
    model = fit_autoencoder(ref_scaled)
    ref_mean = float(reconstruction_errors(model, ref_scaled).mean())
    cur_mean = float(reconstruction_errors(model, cur_scaled).mean())
    return {
        "reference_reconstruction": ref_mean,
        "current_reconstruction": cur_mean,
        "shift_ratio": None if ref_mean == 0 else cur_mean / ref_mean,
        "shift_detected": cur_mean > ref_mean * 1.5,
    }


def model_performance_decay(
    reference_metrics: dict[str, float],
    current_metrics: dict[str, float],
    threshold_pct: float = 10.0,
) -> dict[str, Any]:
    """Compare reference vs current model metrics."""
    alerts = []
    for key in reference_metrics:
        if key not in current_metrics:
            continue
        ref = reference_metrics[key]
        cur = current_metrics[key]
        if ref == 0:
            continue
        change_pct = (cur - ref) / abs(ref) * 100
        if change_pct < -threshold_pct:
            alerts.append({"metric": key, "reference": ref, "current": cur, "change_pct": round(change_pct, 2)})
    return {"alerts": alerts, "retrain_recommended": len(alerts) > 0}
