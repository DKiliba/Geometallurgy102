"""SHAP values for a fitted scikit-learn estimator on an already transformed matrix."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go


def _predict(estimator, rows: np.ndarray) -> np.ndarray:
    """Model output used for SHAP. Classifiers use the positive-class probability."""
    if hasattr(estimator, "predict_proba"):
        proba = np.asarray(estimator.predict_proba(rows), dtype=float)
        if proba.ndim == 2 and proba.shape[1] >= 2:
            return proba[:, 1]
    return np.asarray(estimator.predict(rows), dtype=float).reshape(-1)


def _coalitions(feature_count: int, limit: int = 1024) -> np.ndarray:
    """Binary masks for Kernel SHAP, excluding the empty and full coalitions."""
    if feature_count > 16:
        rng = np.random.default_rng(0)
        bits = rng.integers(0, 2, size=(limit, feature_count)).astype(float)
        weight = bits.sum(axis=1)
        bits = bits[(weight > 0) & (weight < feature_count)]
        return bits
    full = (1 << feature_count) - 2
    if full <= limit:
        masks = np.arange(1, (1 << feature_count) - 1)
    else:
        rng = np.random.default_rng(0)
        masks = rng.choice(np.arange(1, (1 << feature_count) - 1), size=limit, replace=False)
    return ((masks[:, None] >> np.arange(feature_count)) & 1).astype(float)


def _kernel_shap(estimator, matrix: np.ndarray) -> np.ndarray:
    """Kernel SHAP with the column mean as the background. No external library."""
    background = np.nanmean(matrix, axis=0)
    filled = np.where(np.isfinite(matrix), matrix, background)
    feature_count = filled.shape[1]
    baseline = float(_predict(estimator, background.reshape(1, -1))[0])
    if feature_count == 1:
        return (_predict(estimator, filled) - baseline).reshape(-1, 1)
    bits = _coalitions(feature_count)
    if len(bits) < 4:
        raise ValueError("Not enough feature coalitions to calculate SHAP.")
    coalition_size = bits.sum(axis=1)
    weights = np.array([
        (feature_count - 1) / (_binom(feature_count, int(size)) * size * (feature_count - size))
        for size in coalition_size
    ], dtype=float)
    predictions = np.vstack([
        _predict(estimator, np.where(bit == 1, filled, background))
        for bit in bits
    ])
    weighted = bits * weights[:, None]
    normal = bits.T @ weighted
    normal = normal + np.eye(feature_count) * 1e-8
    solved = np.linalg.solve(normal, weighted.T @ (predictions - baseline)).T
    full_prediction = _predict(estimator, filled)
    solved += ((full_prediction - baseline) - solved.sum(axis=1))[:, None] / feature_count
    return solved


def _binom(n: int, k: int) -> int:
    k = min(k, n - k)
    if k <= 0:
        return 1
    result = 1
    for i in range(k):
        result = result * (n - i) // (i + 1)
    return result


def _linear_shap(estimator, matrix: np.ndarray) -> np.ndarray:
    coef = np.asarray(estimator.coef_, dtype=float)
    if coef.ndim == 2:
        coef = coef[1] if coef.shape[0] > 1 else coef[0]
    coef = coef.reshape(-1)
    if coef.size != matrix.shape[1]:
        raise ValueError("Coefficient length does not match the transformed features.")
    center = np.nanmean(matrix, axis=0)
    return coef * (matrix - center)


def compute_shap(estimator, matrix: np.ndarray, feature_names: list[str]) -> dict:
    """Return SHAP values for each row of ``matrix``.

    Linear models use the exact coefficient formula. Every other model uses
    Kernel SHAP. Neither path needs the shap library.
    """
    matrix = np.asarray(matrix, dtype=float)
    if matrix.ndim != 2 or matrix.shape[0] < 2 or matrix.shape[1] < 1:
        raise ValueError("SHAP needs at least two rows and one feature.")
    names = [str(name).split("__", 1)[-1] for name in feature_names]
    if len(names) != matrix.shape[1]:
        names = [f"Feature {i + 1}" for i in range(matrix.shape[1])]

    method = None
    values = None
    if hasattr(estimator, "coef_"):
        values = _linear_shap(estimator, matrix)
        method = "Exact linear SHAP"
    else:
        values = _kernel_shap(estimator, matrix)
        method = "Kernel SHAP"

    if values.shape != matrix.shape:
        raise ValueError("SHAP values do not match the explained rows.")
    mean_signed = np.nanmean(values, axis=0)
    mean_abs = np.nanmean(np.abs(values), axis=0)
    table = pd.DataFrame({
        "Feature": names,
        "Mean absolute SHAP": mean_abs,
        "Mean SHAP": mean_signed,
    }).sort_values("Mean absolute SHAP", ascending=False)
    return {
        "values": values,
        "matrix": matrix,
        "feature_names": names,
        "method": method,
        "table": table,
        "rows": int(matrix.shape[0]),
    }


def _stack_offset(x, row_height: float = 0.28) -> np.ndarray:
    """Spread nearby points vertically so a beeswarm can be hovered point by point."""
    x = np.asarray(x, dtype=float)
    offsets = np.zeros(len(x))
    if len(x) == 0:
        return offsets
    span = float(np.nanmax(x) - np.nanmin(x))
    tolerance = span * 0.025 if span > 0 else 1e-9
    placed_x: list[float] = []
    placed_y: list[float] = []
    for idx in np.argsort(x, kind="mergesort"):
        y = 0.0
        direction = 1
        for step in range(16):
            clash = any(abs(x[idx] - px) < tolerance and abs(y - py) < row_height * 0.8 for px, py in zip(placed_x, placed_y))
            if not clash:
                break
            y = direction * ((step + 1) // 2) * (row_height / 3)
            direction *= -1
        placed_x.append(float(x[idx]))
        placed_y.append(y)
        offsets[idx] = y
    peak = float(np.max(np.abs(offsets))) if len(offsets) else 0.0
    if peak > 0.4:
        offsets *= 0.4 / peak
    return offsets


def shap_summary_figure(values: np.ndarray, matrix: np.ndarray, feature_names: list[str], max_display: int = 15) -> go.Figure:
    """Interactive beeswarm. Colour is low-to-high within each feature. Hover shows the raw value."""
    values = np.asarray(values, dtype=float)
    matrix = np.asarray(matrix, dtype=float)
    order = np.argsort(np.nanmean(np.abs(values), axis=0))[-max_display:]
    fig = go.Figure()
    for rank, idx in enumerate(order):
        shap_col = values[:, idx]
        raw = matrix[:, idx]
        low = float(np.nanmin(raw))
        high = float(np.nanmax(raw))
        colour = (raw - low) / (high - low) if high > low else np.full(raw.shape, 0.5)
        fig.add_trace(go.Scatter(
            x=shap_col,
            y=rank + _stack_offset(shap_col),
            mode="markers",
            marker=dict(
                color=colour,
                colorscale="RdBu_r",
                cmin=0,
                cmax=1,
                size=8,
                showscale=rank == len(order) - 1,
                colorbar=dict(title="Feature value", tickvals=[0, 1], ticktext=["Low", "High"]),
                line=dict(width=0),
            ),
            customdata=np.column_stack([raw, colour]),
            hovertemplate=(
                f"{feature_names[idx]}<br>SHAP: %{{x:.4g}}<br>Feature value: %{{customdata[0]:.4g}}<extra></extra>"
            ),
            showlegend=False,
        ))
    fig.add_vline(x=0, line_width=1, line_dash="dot", line_color="#94A3B8")
    fig.update_yaxes(
        tickmode="array",
        tickvals=list(range(len(order))),
        ticktext=[feature_names[i] for i in order],
        title="",
    )
    fig.update_layout(
        title="SHAP summary",
        xaxis_title="SHAP value",
        height=max(420, 42 * len(order)),
        hovermode="closest",
    )
    return fig
