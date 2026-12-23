"""Metallurgical response modelling and scenario analysis."""

from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
from sklearn.pipeline import Pipeline
from sklearn.metrics import r2_score, mean_absolute_error


# Shown when a percentage response is reported on the bounded scale.
PERCENTAGE_BOUND_NOTE = (
    "The fitted surface is a polynomial and can leave 0–100; "
    "the reported value is held inside that range because a recovery cannot."
)

# A grade in g/t, or a P80, is not a percentage even when its numbers sit inside 0–100.
_NON_PERCENTAGE_NAME = re.compile(
    r"g\s*/\s*t|gpt|grade|(?:^|[^a-z0-9])(?:p80|p50|p20|gt)(?:[^a-z0-9]|$)|micron|µm|μm",
    re.IGNORECASE,
)


def response_is_percentage(column_name: str, observed) -> bool:
    """True when displayed predictions should be held inside 0–100.

    The response looks like a percentage when its name contains "recovery",
    or when every observed value lies between 0 and 100 inclusive. A grade
    in g/t or a P80 is not a percentage, so those predictions stay as fitted.
    """
    name = str(column_name)
    if "recovery" in name.lower():
        return True
    if _NON_PERCENTAGE_NAME.search(name):
        return False
    values = pd.to_numeric(pd.Series(observed), errors="coerce").to_numpy(dtype=float)
    values = values[np.isfinite(values)]
    if values.size == 0:
        return False
    return bool(np.all((values >= 0.0) & (values <= 100.0)))


def fit_recovery_response(
    df: pd.DataFrame,
    recovery_col: str,
    predictors: list[str],
    poly_degree: int = 2,
) -> dict[str, Any]:
    """Polynomial surface of one response column on the chosen predictors.

    The fit is empirical. It is not a plant mass-balance recovery. R² and the
    stored equation use the unclipped polynomial.
    """
    is_percentage = response_is_percentage(recovery_col, df[recovery_col])
    data = df[[recovery_col] + predictors].dropna()
    X = data[predictors]
    y = data[recovery_col]

    pipe = Pipeline([
        ("poly", PolynomialFeatures(degree=poly_degree, include_bias=False)),
        ("model", LinearRegression()),
    ])
    holdout_r2 = None
    outside = 0
    if len(data) >= 20:
        from sklearn.model_selection import train_test_split
        x_train, x_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        pipe.fit(x_train, y_train)
        holdout_pred = pipe.predict(x_test)
        holdout_r2 = float(r2_score(y_test, holdout_pred))
        if is_percentage:
            outside = int(((holdout_pred < 0) | (holdout_pred > 100)).sum())
    pipe.fit(X, y)
    y_pred = pipe.predict(X)

    return {
        "model": pipe,
        "r2": float(r2_score(y, y_pred)),
        "mae": float(mean_absolute_error(y, y_pred)),
        "holdout_r2": holdout_r2,
        "holdout_outside_0_100": outside,
        "is_percentage": is_percentage,
        "recovery_col": recovery_col,
        "predictors": predictors,
        "poly_degree": poly_degree,
        "coefficients": dict(zip(
            pipe.named_steps["poly"].get_feature_names_out(predictors),
            pipe.named_steps["model"].coef_,
        )),
        "intercept": float(pipe.named_steps["model"].intercept_),
    }


def default_scenarios(
    df: pd.DataFrame,
    predictors: list[str],
) -> tuple[dict[str, float], list[dict[str, Any]]]:
    """Baseline at the median, and a high case at the 75th percentile."""
    baseline = {p: float(df[p].median()) for p in predictors}
    scenarios: list[dict[str, Any]] = []
    for predictor in predictors[:2]:
        scenario = dict(baseline)
        scenario[predictor] = float(df[predictor].quantile(0.75))
        scenario["name"] = f"High {predictor}"
        scenarios.append(scenario)
    return baseline, scenarios


def scenario_compare(
    model_pipeline: Pipeline,
    predictors: list[str],
    baseline: dict[str, float],
    scenarios: list[dict[str, Any]],
    bound_0_100: bool = False,
) -> pd.DataFrame:
    """Compare the predicted response under the baseline and each scenario.

    The model prediction is unclipped. When ``bound_0_100`` is true, the
    ``predicted`` column is held inside 0–100. Scenarios whose unclipped
    value left that range are listed on ``attrs["outside_0_100"]``.
    """
    rows = []
    outside: list[dict[str, Any]] = []

    def predict(values: dict[str, float]) -> float:
        pred_df = pd.DataFrame([[values[p] for p in predictors]], columns=predictors)
        return float(model_pipeline.predict(pred_df)[0])

    def report(raw: float, scenario_name: str) -> float:
        if not bound_0_100:
            return raw
        left_range = raw < -1e-8 or raw > 100.0 + 1e-8
        shown = float(np.clip(raw, 0.0, 100.0))
        if left_range:
            outside.append({
                "scenario": scenario_name,
                "unclipped": raw,
                "reported": shown,
            })
        return shown

    base_values = {p: baseline[p] for p in predictors}
    base_row = {**base_values, "scenario": "Baseline"}
    base_row["predicted"] = report(predict(base_values), "Baseline")
    rows.append(base_row)

    for i, sc in enumerate(scenarios):
        vals = {p: sc.get(p, baseline[p]) for p in predictors}
        name = sc.get("name", f"Scenario {i + 1}")
        row = {**vals, "scenario": name}
        row["predicted"] = report(predict(vals), name)
        row["delta_vs_baseline"] = row["predicted"] - base_row["predicted"]
        rows.append(row)

    frame = pd.DataFrame(rows)
    frame.attrs["outside_0_100"] = outside
    return frame


def outside_bound_warning(comparison: pd.DataFrame) -> str | None:
    """Describe scenarios whose unclipped prediction left 0–100."""
    outside = list(comparison.attrs.get("outside_0_100") or [])
    if not outside:
        return None
    bits = [f"{item['scenario']} was {item['unclipped']:.4g}" for item in outside]
    return "Unclipped prediction was outside 0–100: " + "; ".join(bits) + "."


def mass_pull_estimate(feed_grade: float, concentrate_grade: float, recovery: float) -> float:
    """Estimate mass pull from grades and recovery."""
    if concentrate_grade <= 0:
        return np.nan
    return (feed_grade * recovery / 100) / concentrate_grade * 100
