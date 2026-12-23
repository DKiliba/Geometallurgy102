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
    pred = fit.forecast(horizon)

    return {
        "method": "ExponentialSmoothing",
        "forecast": pred.tolist(),
        "index": list(range(len(y), len(y) + horizon)),
        "history": y.tolist(),
        "seasonal_periods": seasonal_periods,
    }


def backtest_forecast(
    series: pd.Series,
    horizon: int = 5,
    method: str = "arima",
) -> dict[str, Any]:
    """Simple holdout backtest on last `horizon` points."""
    y = series.dropna().astype(float)
    if len(y) <= horizon + 10:
        raise ValueError("Series too short for backtest")

    train, actual = y.iloc[:-horizon], y.iloc[-horizon:]
    if method == "arima":
        result = forecast_arima(train, horizon=horizon)
    else:
        result = forecast_exponential_smoothing(train, horizon=horizon)

    predicted = np.array(result["forecast"][:horizon])
    mae = float(np.mean(np.abs(actual.values - predicted)))
    rmse = float(np.sqrt(np.mean((actual.values - predicted) ** 2)))

    return {
        "method": method,
        "mae": mae,
        "rmse": rmse,
        "actual": actual.tolist(),
        "predicted": predicted.tolist(),
    }
