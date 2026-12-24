"""Time series forecasting."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def forecast_arima(
    series: pd.Series,
    horizon: int = 12,
    order: tuple[int, int, int] = (1, 1, 1),
) -> dict[str, Any]:
    """ARIMA forecast with prediction intervals."""
    from statsmodels.tsa.arima.model import ARIMA

    y = series.dropna().astype(float)
    if len(y) < order[0] + order[2] + 5:
        raise ValueError("Not enough data points for ARIMA")

    model = ARIMA(y, order=order)
    fit = model.fit()
    fc = fit.get_forecast(steps=horizon)
    pred = fc.predicted_mean
    ci = fc.conf_int()

    return {
        "method": "ARIMA",
        "order": order,
        "forecast": pred.tolist(),
        "lower": ci.iloc[:, 0].tolist(),
        "upper": ci.iloc[:, 1].tolist(),
        "index": list(range(len(y), len(y) + horizon)),
        "aic": float(fit.aic),
        "history": y.tolist(),
    }


def forecast_exponential_smoothing(
    series: pd.Series,
    horizon: int = 12,
    seasonal_periods: int | None = None,
) -> dict[str, Any]:
    """Holt-Winters / exponential smoothing forecast."""
    from statsmodels.tsa.holtwinters import ExponentialSmoothing

    y = series.dropna().astype(float)
    if len(y) < 10:
        raise ValueError("Need at least 10 observations")

    seasonal = "add" if seasonal_periods and len(y) >= seasonal_periods * 2 else None
    model = ExponentialSmoothing(
        y,
        trend="add",
        seasonal=seasonal,
        seasonal_periods=seasonal_periods or 12,
    )
    fit = model.fit(optimized=True)
    pred = np.asarray(fit.forecast(horizon), dtype=float)
    resid = np.asarray(fit.resid, dtype=float)
    resid = resid[np.isfinite(resid)]
    scale = float(np.std(resid, ddof=1)) if len(resid) > 1 else 0.0
    half_width = 1.96 * scale

    return {
        "method": "ExponentialSmoothing",
        "forecast": pred.tolist(),
        "lower": (pred - half_width).tolist(),
        "upper": (pred + half_width).tolist(),
        "index": list(range(len(y), len(y) + horizon)),
        "history": y.tolist(),
        "seasonal_periods": seasonal_periods,
    }


def backtest_forecast(
    series: pd.Series,
    horizon: int = 5,
    method: str = "arima",
    order: tuple[int, int, int] = (1, 1, 1),
    seasonal_periods: int | None = None,
) -> dict[str, Any]:
    """Simple holdout backtest on last `horizon` points."""
    y = series.dropna().astype(float)
    if len(y) <= horizon + 10:
        raise ValueError("Series too short for backtest")

    train, actual = y.iloc[:-horizon], y.iloc[-horizon:]
    if method == "arima":
        result = forecast_arima(train, horizon=horizon, order=order)
    else:
        result = forecast_exponential_smoothing(train, horizon=horizon, seasonal_periods=seasonal_periods)

    predicted = np.array(result["forecast"][:horizon])
    mae = float(np.mean(np.abs(actual.values - predicted)))
    rmse = float(np.sqrt(np.mean((actual.values - predicted) ** 2)))
    lower = np.array(result.get("lower", predicted), dtype=float)[:horizon]
    upper = np.array(result.get("upper", predicted), dtype=float)[:horizon]
    from modules.danalytica_methods import forecast_interval_coverage

    coverage = forecast_interval_coverage(actual.values, lower, upper)

    return {
        "method": method,
        "order": order if method == "arima" else None,
        "mae": mae,
        "rmse": rmse,
        "actual": actual.tolist(),
        "predicted": predicted.tolist(),
        "lower": lower.tolist(),
        "upper": upper.tolist(),
        "coverage": coverage["coverage"],
        "n_inside": coverage["n_inside"],
        "mean_interval_width": coverage["mean_width"],
    }
