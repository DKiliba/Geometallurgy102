"""Universal operating-review calculations. No machine-learning training."""

from __future__ import annotations

import base64
import gzip
import hashlib
import io
import json
import math
from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd

from modules.mass_balance import two_product_balance
from modules.review_schema import infer_schema, schema_dates
from ui.general_dashboard_data import default_aggregation, numeric, parse_dates, tokens


PROJECT_KIND = "danalytica_project"
PACK_KIND = "danalytica_review_pack"
FORMAT_VERSION = 1
MAX_EMBED_BYTES = 20 * 1024 * 1024


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _finite(value) -> bool:
    try:
        return value is not None and math.isfinite(float(value))
    except (TypeError, ValueError, OverflowError):
        return False


def _round(value, digits=4):
    if not _finite(value):
        return None
    return round(float(value), digits)


def _agg_name(column: str) -> str:
    return default_aggregation(column)


def _series(df: pd.DataFrame, column: str | None) -> pd.Series | None:
    if not column or column not in df.columns:
        return None
    return numeric(df[column])


def _period_index(dates: pd.Series, frequency: str) -> pd.Series:
    stamps = pd.to_datetime(dates, errors="coerce")
    if frequency == "Weekly":
        return stamps.dt.to_period("W-SUN").dt.start_time
    if frequency == "Monthly":
        return stamps.dt.to_period("M").dt.start_time
    return stamps.dt.normalize()


def _frequency_for(dates: pd.Series | None, requested: str | None = None) -> str:
    if requested in {"Daily", "Weekly", "Monthly"}:
        return requested
    if dates is None or dates.dropna().empty:
        return "Daily"
    parsed = pd.to_datetime(dates, errors="coerce").dropna()
    unique = int(parsed.nunique())
    span = (parsed.max() - parsed.min()).days if not parsed.empty else 0
    year_like = unique <= 40 and span >= 365 and parsed.dt.month.nunique() == 1 and parsed.dt.day.nunique() == 1
    if year_like or span > 730:
        return "Monthly"
    if unique < 90:
        return "Daily"
    if span > 120:
        return "Weekly"
    return "Daily"


def prepare_review_frame(df: pd.DataFrame, schema: dict | None = None, filename: str | None = None):
    schema = schema or infer_schema(df, filename)
    work = df.copy()
    dates = schema_dates(work, schema)
    if dates is not None:
        work["_review_date"] = dates
    return work, schema


def aggregate_periods(df: pd.DataFrame, schema: dict, frequency: str | None = None) -> pd.DataFrame:
    work, schema = prepare_review_frame(df, schema)
    numbers = [c for c in schema.get("numeric") or [] if c in work.columns]
    if "_review_date" not in work.columns or work["_review_date"].dropna().empty:
        row = {}
        for col in numbers:
            series = numeric(work[col]).dropna()
            if series.empty:
                row[col] = np.nan
            elif _agg_name(col) == "Sum":
                row[col] = float(series.sum())
            else:
                row[col] = float(series.mean())
        row["records"] = int(len(work))
        return pd.DataFrame([row])

    freq = _frequency_for(work["_review_date"], frequency)
    work = work.dropna(subset=["_review_date"]).copy()
    work["_period"] = _period_index(work["_review_date"], freq)
    rows = []
    for period, group in work.groupby("_period", sort=True):
        item = {"period": pd.Timestamp(period), "records": int(len(group))}
        for col in numbers:
            series = numeric(group[col]).dropna()
            if series.empty:
                item[col] = np.nan
            elif _agg_name(col) == "Sum":
                item[col] = float(series.sum())
            else:
                item[col] = float(series.mean())
        rows.append(item)
    return pd.DataFrame(rows)


def _change(current, previous):
    if not _finite(current) or not _finite(previous):
        return None, None
    delta = float(current) - float(previous)
    pct = None if float(previous) == 0 else delta / abs(float(previous)) * 100
    return _round(delta), _round(pct, 2)


def _pattern(period_values: pd.Series, current_value, previous_value) -> str:
    values = pd.to_numeric(period_values, errors="coerce").dropna()
    if values.empty:
        return "insufficient records"
    median = float(values.median())
    std = float(values.std(ddof=1)) if len(values) > 1 else 0.0
    outliers = int(((values - median).abs() > 2 * std).sum()) if std > 0 else 0
    if outliers and outliers <= max(1, int(0.15 * len(values))) and _finite(current_value) and abs(float(current_value) - median) > std:
        return "a few unusual records"
    if _finite(current_value) and _finite(previous_value) and std > 0:
        if abs(float(current_value) - float(previous_value)) > 1.25 * std:
            return "a level shift"
    return "a broad period change"


def _missing_calendar(dates: pd.Series, frequency: str) -> dict:
    valid = pd.to_datetime(dates, errors="coerce").dropna()
    if valid.empty:
        return {"missing_periods": 0, "expected_periods": 0, "coverage_pct": None}
    start, end = valid.min().normalize(), valid.max().normalize()
    if frequency == "Monthly":
        expected = pd.period_range(start, end, freq="M")
        present = valid.dt.to_period("M").unique()
    elif frequency == "Weekly":
        expected = pd.period_range(start, end, freq="W-SUN")
        present = valid.dt.to_period("W-SUN").unique()
    else:
        expected = pd.date_range(start, end, freq="D")
        present = valid.dt.normalize().unique()
    missing = int(len(expected) - len(present))
    coverage = 100.0 * len(present) / len(expected) if len(expected) else None
    return {
        "missing_periods": max(missing, 0),
        "expected_periods": int(len(expected)),
        "coverage_pct": _round(coverage, 1),
    }


def interpret_period(
    df: pd.DataFrame,
    schema: dict | None = None,
    filename: str | None = None,
    frequency: str | None = None,
    selected_period=None,
    outcome: str | None = None,
) -> dict[str, Any]:
    """Compare the closed period with the previous period and the same period last year."""
    if df is None or df.empty:
        return {"error": "Upload a dataset before interpreting performance."}
    work, schema = prepare_review_frame(df, schema, filename)
    roles = schema["roles"]
    outcome = outcome or roles.get("outcome")
    if not outcome or outcome not in work.columns:
        return {
            "error": "No numeric measure is available to interpret.",
            "schema": schema,
        }

    dates = work["_review_date"] if "_review_date" in work.columns else None
    freq = _frequency_for(dates, frequency)
    periods = aggregate_periods(work, schema, freq)
    vocab = schema["vocab"]
    findings = []
    comparison = {
        "outcome": outcome,
        "frequency": freq,
        "domain": schema["domain"],
        "domain_label": schema["domain_label"],
    }

    if "period" not in periods.columns or periods.empty:
        current_value = periods.iloc[0][outcome] if outcome in periods.columns else None
        comparison.update({
            "period_label": "Entire uploaded table",
            "current": _round(current_value),
            "previous": None,
            "year_ago": None,
            "pattern": "no date column; the whole table is one period",
        })
        text = (
            f"{schema['domain_label']} review of {outcome}: the uploaded table has no usable date, "
            f"so the finding covers all {len(work):,} records. "
            f"The {vocab['outcome']} value is {_fmt(current_value)}."
        )
        return {
            "schema": schema,
            "comparison": comparison,
            "drivers": [],
            "limits": ["No date column was found, so previous-period and year-ago comparisons are unavailable."],
            "finding": text,
            "missing": {"missing_periods": 0, "expected_periods": 0, "coverage_pct": None},
        }

    periods = periods.sort_values("period").reset_index(drop=True)
    if selected_period is not None:
        chosen = pd.Timestamp(selected_period)
        match = periods.index[periods["period"] == chosen]
        idx = int(match[0]) if len(match) else len(periods) - 1
    else:
        idx = len(periods) - 1
        # Prefer the latest complete-looking period when the last period is thin.
        if idx > 0 and periods.loc[idx, "records"] < 0.5 * periods["records"].median():
            idx -= 1
    current = periods.loc[idx]
    previous = periods.loc[idx - 1] if idx > 0 else None
    year_ago = None
    if freq == "Monthly":
        target = current["period"] - pd.DateOffset(years=1)
        hits = periods[periods["period"] == pd.Timestamp(target)]
        year_ago = hits.iloc[0] if not hits.empty else None
    elif freq == "Weekly":
        target = current["period"] - pd.Timedelta(weeks=52)
        hits = periods[(periods["period"] - target).abs() <= pd.Timedelta(days=3)]
        year_ago = hits.iloc[0] if not hits.empty else None
    else:
        target = current["period"] - pd.DateOffset(years=1)
        hits = periods[periods["period"] == pd.Timestamp(target)]
        year_ago = hits.iloc[0] if not hits.empty else None

    current_value = current.get(outcome)
    prev_value = None if previous is None else previous.get(outcome)
    yoy_value = None if year_ago is None else year_ago.get(outcome)
    delta, pct = _change(current_value, prev_value)
    yoy_delta, yoy_pct = _change(current_value, yoy_value)

    period_mask = work["_review_date"].notna()
    period_rows = work[_period_index(work["_review_date"], freq) == current["period"]] if "_review_date" in work.columns else work
    pattern = _pattern(numeric(period_rows[outcome]) if outcome in period_rows.columns else pd.Series(dtype=float), current_value, prev_value)
    missing = _missing_calendar(work["_review_date"], freq)

    direction = "fell" if _finite(delta) and delta < 0 else "rose" if _finite(delta) and delta > 0 else "was unchanged"
    if roles.get("adverse") and _finite(delta):
        direction = "worsened" if delta > 0 else "improved" if delta < 0 else "was unchanged"

    driver_rows = []
    driver_cols = [c for c in (roles.get("drivers") or []) if c in periods.columns and c != outcome]
    history = work[[outcome] + [c for c in driver_cols if c in work.columns]].apply(numeric)
    for col in driver_cols:
        cur = current.get(col)
        prev = None if previous is None else previous.get(col)
        dlt, dpct = _change(cur, prev)
        corr = None
        if col in history.columns:
            pair = history[[outcome, col]].dropna()
            if len(pair) >= 8:
                corr = _round(pair[outcome].corr(pair[col]), 3)
        driver_rows.append({
            "driver": col,
            "current": _round(cur),
            "previous": _round(prev),
            "change": dlt,
            "change_pct": dpct,
            "correlation_with_outcome": corr,
        })
    driver_rows.sort(key=lambda r: abs(r["change_pct"] or 0), reverse=True)

    moved = [r for r in driver_rows if r["change_pct"] is not None and abs(r["change_pct"]) >= 2][:4]
    limits = []
    if missing["missing_periods"]:
        limits.append(
            f"{missing['missing_periods']:,} {freq.lower()} periods have no record "
            f"({missing['coverage_pct']}% calendar coverage)."
        )
    if previous is None:
        limits.append("There is no previous closed period to compare.")
    if year_ago is None:
        limits.append("The same period last year is not in the uploaded dates.")

    period_label = pd.Timestamp(current["period"]).strftime("%Y-%m-%d")
    finding = (
        f"{schema['domain_label']} {vocab['period']} {period_label}: {outcome} {direction} "
        f"from {_fmt(prev_value)} to {_fmt(current_value)}"
        + (f" ({_fmt(pct)}%)" if pct is not None else "")
        + f" versus the previous {freq.lower()} period. "
    )
    if yoy_delta is not None:
        finding += (
            f"Versus the same period last year it changed by {_fmt(yoy_delta)} "
            f"({_fmt(yoy_pct)}%). "
        )
    if moved:
        bits = [
            f"{row['driver']} {'rose' if (row['change'] or 0) > 0 else 'fell'} by {_fmt(abs(row['change_pct'] or 0))}%"
            for row in moved
        ]
        finding += "Drivers that moved with it: " + "; ".join(bits) + ". "
    finding += f"The change looks like {pattern}. "
    if limits:
        finding += "Data limits: " + " ".join(limits)

    comparison.update({
        "period_label": period_label,
        "records": int(current["records"]),
        "current": _round(current_value),
        "previous": _round(prev_value),
        "previous_period": None if previous is None else pd.Timestamp(previous["period"]).strftime("%Y-%m-%d"),
        "change": delta,
        "change_pct": pct,
        "year_ago": _round(yoy_value),
        "year_ago_change": yoy_delta,
        "year_ago_change_pct": yoy_pct,
        "pattern": pattern,
        "direction": direction,
    })
    return {
        "schema": schema,
        "comparison": comparison,
        "drivers": driver_rows,
        "limits": limits,
        "finding": finding.strip(),
        "missing": missing,
        "period_table": periods.assign(period=periods["period"].dt.strftime("%Y-%m-%d")).to_dict(orient="records"),
    }


def _fmt(value) -> str:
    if not _finite(value):
        return "—"
    v = float(value)
    if abs(v) >= 100:
        return f"{v:,.1f}"
    if abs(v) >= 1:
        return f"{v:,.2f}"
    return f"{v:.4g}"


def _filter_dates(df: pd.DataFrame, schema: dict, start=None, end=None) -> pd.DataFrame:
    work, schema = prepare_review_frame(df, schema)
    if "_review_date" not in work.columns:
        return work
    mask = work["_review_date"].notna()
    if start is not None:
        mask &= work["_review_date"] >= pd.Timestamp(start)
    if end is not None:
        mask &= work["_review_date"] <= pd.Timestamp(end)
    return work.loc[mask].copy()


def reconcile_streams(
    df: pd.DataFrame,
    schema: dict | None = None,
    filename: str | None = None,
    start=None,
    end=None,
    tolerance_pct: float = 5.0,
) -> dict[str, Any]:
    """Close the streams the uploaded table actually has."""
    if df is None or df.empty:
        return {"error": "Upload a dataset before reconciling streams."}
    schema = schema or infer_schema(df, filename)
    work = _filter_dates(df, schema, start, end)
    roles = schema["roles"]
    vocab = schema["vocab"]
    checks = []
    limits = []

    streams = [c for c in (roles.get("streams") or []) if c in work.columns]
    sequential_ok = schema.get("domain") in {"mining", "general"} or (
        schema.get("domain") == "agriculture" and False
    )
    if sequential_ok and len(streams) >= 2:
        rows = []
        unexplained = []
        for left, right in zip(streams, streams[1:]):
            a = numeric(work[left])
            b = numeric(work[right])
            scale_note = None
            if "000" in str(right) and "000" not in str(left):
                b = b * 1000
                scale_note = f"{right} was multiplied by 1,000 because the column name stores thousands."
            elif "000" in str(left) and "000" not in str(right):
                a = a * 1000
                scale_note = f"{left} was multiplied by 1,000 because the column name stores thousands."
            valid = a.notna() & b.notna() & (a != 0)
            if not valid.any():
                continue
            ratio = (b[valid] / a[valid]) * 100
            gap = a[valid] - b[valid]
            gap_pct = (gap / a[valid].replace(0, np.nan)) * 100
            bad = gap_pct.abs() > tolerance_pct
            row = {
                "from_stream": left,
                "to_stream": right,
                "rows_checked": int(valid.sum()),
                "median_retained_pct": _round(ratio.median(), 2),
                "median_gap": _round(gap.median()),
                "median_gap_pct": _round(gap_pct.median(), 2),
                "rows_outside_tolerance": int(bad.sum()),
            }
            if scale_note:
                row["unit_note"] = scale_note
            rows.append(row)
            if bad.any():
                sample = work.loc[valid].loc[bad].head(8)
                for idx, rec in sample.iterrows():
                    unexplained.append({
                        "row": int(idx) if isinstance(idx, (int, np.integer)) else str(idx),
                        "from_stream": left,
                        "to_stream": right,
                        "from_value": _round(rec[left]),
                        "to_value": _round(rec[right]),
                    })
        if rows:
            checks.append({
                "kind": "sequential_streams",
                "title": f"Close consecutive {vocab['volume']} streams",
                "rows": rows,
                "exceptions": unexplained[:20],
            })
    else:
        limits.append("Fewer than two stream columns were found, so a sequential close is not available.")

    mix = [c for c in (roles.get("mix") or []) if c in work.columns]
    if len(mix) >= 2:
        total = sum(numeric(work[c]).fillna(0) for c in mix)
        valid = total.replace(0, np.nan).dropna()
        if not valid.empty:
            gap = (valid - 100).abs()
            # Shares may be 0-1 instead of 0-100.
            scale = 100 if valid.median() > 2 else 1
            target = 100 if scale == 100 else 1
            gap = (valid - target).abs()
            checks.append({
                "kind": "mix_shares",
                "title": f"Check that {vocab['mix']} shares close",
                "columns": mix,
                "median_sum": _round(valid.median(), 2),
                "target_sum": target,
                "rows_outside_tolerance": int((gap > tolerance_pct * (1 if target == 100 else 0.01)).sum()),
                "rows_checked": int(len(valid)),
            })
    else:
        limits.append("No mix or share columns were found to close.")

    grades = roles.get("grades") or {}
    if schema.get("mining_supported") and {"feed", "concentrate", "tail"} <= set(grades):
        balance = two_product_balance(work[grades["feed"]], work[grades["concentrate"]], work[grades["tail"]])
        valid = balance["recovery_pct"].dropna()
        checks.append({
            "kind": "two_product",
            "title": "Two-product metal recovery from feed, concentrate, and tail grades",
            "rows_checked": int(len(balance)),
            "median_recovery_pct": _round(valid.median(), 2) if not valid.empty else None,
            "impossible_rows": int(balance["impossible_grade"].sum()),
        })
    elif schema.get("mining_supported"):
        limits.append("Feed, concentrate, and tail grades are not all present, so two-product recovery is not calculated.")

    # Agriculture identity: production ≈ area × yield when those columns exist.
    cols_lower = {str(c).lower(): c for c in work.columns}
    area = next((cols_lower[k] for k in cols_lower if k in {"area", "farm_area_hectares", "planted_acres"} or "area" in k), None)
    production = next((cols_lower[k] for k in cols_lower if k == "production" or k.startswith("production")), None)
    yield_col = roles.get("outcome") if schema["domain"] == "agriculture" else next((c for c in work.columns if "yield" in str(c).lower()), None)
    if area and production and yield_col and area in work.columns and production in work.columns and yield_col in work.columns:
        implied = numeric(work[area]) * numeric(work[yield_col])
        actual = numeric(work[production])
        valid = implied.notna() & actual.notna() & (actual != 0)
        if valid.any():
            gap_pct = ((implied[valid] - actual[valid]) / actual[valid] * 100).abs()
            checks.append({
                "kind": "area_yield_production",
                "title": "Close area, yield, and production",
                "rows_checked": int(valid.sum()),
                "median_gap_pct": _round(gap_pct.median(), 2),
                "rows_outside_tolerance": int((gap_pct > tolerance_pct).sum()),
            })

    dl = next((c for c in work.columns if "volume" in str(c).lower() and "dl" in str(c).lower()), None)
    ul = next((c for c in work.columns if "volume" in str(c).lower() and "ul" in str(c).lower()), None)
    if dl and ul:
        down, up = numeric(work[dl]), numeric(work[ul])
        valid = down.notna() & up.notna()
        if valid.any():
            total = down[valid] + up[valid]
            checks.append({
                "kind": "telecom_traffic_parts",
                "title": f"Close {dl} and {ul} into total traffic",
                "rows_checked": int(valid.sum()),
                "median_dl": _round(down[valid].median()),
                "median_ul": _round(up[valid].median()),
                "median_total": _round(total.median()),
                "negative_rows": int(((down[valid] < 0) | (up[valid] < 0)).sum()),
                "rows_outside_tolerance": int(((down[valid] < 0) | (up[valid] < 0)).sum()),
            })

    inbound, outbound = roles.get("inbound"), roles.get("outbound")
    skip_tokens = {"density", "power", "grade", "pressure"}
    if (
        inbound and outbound and inbound in work.columns and outbound in work.columns and inbound != outbound
        and not (set(str(inbound).lower().replace("_", " ").split()) & skip_tokens)
        and not (set(str(outbound).lower().replace("_", " ").split()) & skip_tokens)
    ):
        a, b = numeric(work[inbound]), numeric(work[outbound])
        valid = a.notna() & b.notna() & (a != 0)
        if valid.any() and not any(inbound in (c.get("from_stream"), c.get("to_stream")) for check in checks if check["kind"] == "sequential_streams" for c in check.get("rows", [])):
            gap_pct = ((a[valid] - b[valid]) / a[valid] * 100)
            checks.append({
                "kind": "in_out",
                "title": f"Close {inbound} against {outbound}",
                "rows_checked": int(valid.sum()),
                "median_gap_pct": _round(gap_pct.median(), 2),
                "rows_outside_tolerance": int((gap_pct.abs() > tolerance_pct).sum()),
            })

    if not checks:
        return {
            "schema": schema,
            "checks": [],
            "limits": limits or ["The uploaded columns do not support a stream close."],
            "summary": "No reconciliation identity could be formed from the uploaded columns.",
            "tolerance_pct": tolerance_pct,
        }

    broken = sum(int(row.get("rows_outside_tolerance") or 0) for check in checks for row in (check.get("rows") or [check]))
    summary = (
        f"{schema['domain_label']} reconciliation used {len(checks)} check"
        f"{'' if len(checks) == 1 else 's'} on the columns present in this file. "
        f"{broken:,} row-level results sit outside the {tolerance_pct:g}% tolerance."
    )
    return {
        "schema": schema,
        "checks": checks,
        "limits": limits,
        "summary": summary,
        "tolerance_pct": tolerance_pct,
        "rows_used": int(len(work)),
    }


def _normal_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def dated_forecast(
    df: pd.DataFrame,
    schema: dict | None = None,
    filename: str | None = None,
    column: str | None = None,
    horizon: int = 6,
    frequency: str | None = None,
    target: float | None = None,
    planned_driver: str | None = None,
    planned_value: float | None = None,
    method: str = "exponential",
) -> dict[str, Any]:
    """Forecast a dated series with a backtested band and target probability."""
    if df is None or df.empty:
        return {"error": "Upload a dataset before forecasting."}
    work, schema = prepare_review_frame(df, schema, filename)
    if "_review_date" not in work.columns or work["_review_date"].dropna().empty:
        return {"error": "A dated forecast needs a date or year column in the uploaded data.", "schema": schema}

    column = column or schema["roles"].get("outcome")
    if not column or column not in work.columns:
        return {"error": "Choose a numeric column to forecast.", "schema": schema}

    freq = _frequency_for(work["_review_date"], frequency)
    periods = aggregate_periods(work, schema, freq)
    series = periods.set_index("period")[column].astype(float).dropna()
    if len(series) < 8:
        return {"error": "Need at least 8 dated periods to forecast with a backtest.", "schema": schema}

    horizon = max(1, min(int(horizon), 24))
    holdout = min(horizon, max(3, len(series) // 5))
    try:
        from modules.time_series_forecasting import backtest_forecast, forecast_arima, forecast_exponential_smoothing
        method_key = "arima" if method == "arima" else "exponential"
        seasonal = 12 if freq == "Monthly" else 7 if freq == "Daily" else None
        backtest = backtest_forecast(
            series,
            horizon=holdout,
            method="arima" if method_key == "arima" else "exp",
            seasonal_periods=seasonal,
        )
        if method_key == "arima":
            fitted = forecast_arima(series, horizon=horizon)
        else:
            fitted = forecast_exponential_smoothing(series, horizon=horizon, seasonal_periods=seasonal)
    except Exception:
        # Fall back to a naive last-value forecast with residual spread.
        train, actual = series.iloc[:-holdout], series.iloc[-holdout:]
        last = float(train.iloc[-1])
        resid = train.diff().dropna()
        sigma = float(resid.std(ddof=1)) if len(resid) > 1 else float(train.std(ddof=1) or 0)
        pred = np.repeat(last, holdout)
        backtest = {
            "method": "naive",
            "mae": float(np.mean(np.abs(actual.values - pred))),
            "rmse": float(np.sqrt(np.mean((actual.values - pred) ** 2))),
            "coverage": float(np.mean((actual.values >= pred - 1.96 * sigma) & (actual.values <= pred + 1.96 * sigma))),
            "actual": actual.tolist(),
            "predicted": pred.tolist(),
        }
        future = np.repeat(float(series.iloc[-1]), horizon)
        fitted = {
            "method": "naive",
            "forecast": future.tolist(),
            "lower": (future - 1.96 * sigma).tolist(),
            "upper": (future + 1.96 * sigma).tolist(),
            "history": series.tolist(),
        }

    last_date = pd.Timestamp(series.index.max())
    if freq == "Monthly":
        future_index = pd.date_range(last_date + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
    elif freq == "Weekly":
        future_index = pd.date_range(last_date + pd.Timedelta(days=7), periods=horizon, freq="7D")
    else:
        future_index = pd.date_range(last_date + pd.Timedelta(days=1), periods=horizon, freq="D")

    forecast_vals = np.asarray(fitted["forecast"][:horizon], dtype=float)
    lower = np.asarray(fitted.get("lower", forecast_vals)[:horizon], dtype=float)
    upper = np.asarray(fitted.get("upper", forecast_vals)[:horizon], dtype=float)
    name = str(column).lower()
    if any(token in name for token in ("yield", "recovery", "utilization", "utilisation", "%", "pct", "availability")):
        forecast_vals = np.maximum(forecast_vals, 0)
        lower = np.maximum(lower, 0)
        upper = np.maximum(upper, 0)

    driver_note = None
    if planned_driver and planned_driver in work.columns and _finite(planned_value):
        hist = work[[column, planned_driver]].apply(numeric).dropna()
        if len(hist) >= 12:
            x = hist[planned_driver].to_numpy()
            y = hist[column].to_numpy()
            slope = float(np.polyfit(x, y, 1)[0])
            baseline = float(hist[planned_driver].median())
            adjust = slope * (float(planned_value) - baseline)
            forecast_vals = forecast_vals + adjust
            lower = lower + adjust
            upper = upper + adjust
            driver_note = (
                f"Forecast shifted by {_fmt(adjust)} because {planned_driver} is planned at "
                f"{_fmt(planned_value)} versus a historical median of {_fmt(baseline)}."
            )

    if target is None:
        target = float(series.median())
    target = float(target)
    sigma = float(backtest.get("rmse") or np.nanstd(series.diff().dropna()) or 0)
    point = float(forecast_vals[0]) if len(forecast_vals) else float(series.iloc[-1])
    adverse = bool(schema["roles"].get("adverse"))
    if sigma > 0:
        z = (target - point) / sigma
        miss = _normal_cdf(z) if not adverse else 1 - _normal_cdf(z)
        # Higher-is-better misses when the outcome finishes below the target.
        if not adverse:
            miss = _normal_cdf((target - point) / sigma)
        else:
            miss = 1 - _normal_cdf((target - point) / sigma)
    else:
        if not adverse:
            miss = 1.0 if point < target else 0.0
        else:
            miss = 1.0 if point > target else 0.0

    history_rows = []
    previous = None
    expected_delta = {"Daily": pd.Timedelta(days=1), "Weekly": pd.Timedelta(days=7)}.get(freq)
    for idx, val in series.items():
        stamp = pd.Timestamp(idx)
        if previous is not None:
            gap = stamp - previous
            missing = False
            monthly_limit = pd.Timedelta(days=400) if series.index.to_series().dt.month.nunique() == 1 else pd.Timedelta(days=40)
            if freq == "Monthly" and gap > monthly_limit:
                missing = True
            elif expected_delta is not None and gap > expected_delta * 1.5:
                missing = True
            if missing:
                history_rows.append({
                    "date": (previous + (expected_delta or pd.Timedelta(days=32))).strftime("%Y-%m-%d"),
                    "value": None,
                    "kind": "history",
                })
        history_rows.append({"date": stamp.strftime("%Y-%m-%d"), "value": _round(val), "kind": "history"})
        previous = stamp
    forecast_rows = []
    for i, stamp in enumerate(future_index):
        forecast_rows.append({
            "date": pd.Timestamp(stamp).strftime("%Y-%m-%d"),
            "expected": _round(forecast_vals[i]),
            "low": _round(min(lower[i], upper[i])),
            "high": _round(max(lower[i], upper[i])),
            "kind": "forecast",
        })

    miss_pct = _round(100 * miss, 1)
    summary = (
        f"Dated {freq.lower()} forecast of {column}: expected {_fmt(point)} "
        f"(low {_fmt(forecast_rows[0]['low'])}, high {_fmt(forecast_rows[0]['high'])}). "
        f"Backtest MAE {_fmt(backtest.get('mae'))}, RMSE {_fmt(backtest.get('rmse'))}, "
        f"interval coverage {_fmt(100 * float(backtest.get('coverage') or 0))}%. "
        f"Chance of missing the target {_fmt(target)} is {miss_pct}%."
    )
    if driver_note:
        summary += " " + driver_note

    return {
        "schema": schema,
        "column": column,
        "frequency": freq,
        "horizon": horizon,
        "method": fitted.get("method"),
        "target": _round(target),
        "miss_probability_pct": miss_pct,
        "expected": _round(point),
        "low": forecast_rows[0]["low"] if forecast_rows else None,
        "high": forecast_rows[0]["high"] if forecast_rows else None,
        "backtest": {
            "mae": _round(backtest.get("mae")),
            "rmse": _round(backtest.get("rmse")),
            "coverage": _round(backtest.get("coverage"), 3),
            "holdout": holdout,
        },
        "history": history_rows[-60:],
        "forecast": forecast_rows,
        "driver_note": driver_note,
        "summary": summary,
        "adverse": adverse,
    }


def _ols(y: np.ndarray, X: np.ndarray):
    Xd = np.column_stack([np.ones(len(X)), X])
    coef, *_ = np.linalg.lstsq(Xd, y, rcond=None)
    fitted = Xd @ coef
    resid = y - fitted
    return coef, resid


def recommend_actions(
    df: pd.DataFrame,
    schema: dict | None = None,
    filename: str | None = None,
    hold_column: str | None = None,
    change_column: str | None = None,
) -> dict[str, Any]:
    """Search operating changes that stay inside the historical envelope."""
    if df is None or df.empty:
        return {"error": "Upload a dataset before requesting recommendations."}
    work, schema = prepare_review_frame(df, schema, filename)
    roles = schema["roles"]
    outcome = roles.get("outcome")
    if not outcome or outcome not in work.columns:
        return {"error": "No outcome column is available for a recommendation.", "schema": schema}

    hold_column = hold_column or roles.get("volume") or roles.get("rate")
    blocked = {outcome, hold_column}
    if schema.get("domain") == "agriculture" and outcome and "yield" in str(outcome).lower():
        blocked.update(c for c in work.columns if str(c).lower() in {"production", "yield"})
    drivers = [c for c in (roles.get("drivers") or []) if c in work.columns and c not in blocked]
    change_column = change_column or next((c for c in drivers if c != hold_column), None)
    if not change_column:
        return {
            "error": "Need a driver column that can change inside the historical operating range.",
            "schema": schema,
        }

    cols = [outcome, change_column] + ([hold_column] if hold_column and hold_column in work.columns else [])
    data = work[cols].apply(numeric).dropna()
    if len(data) < 20:
        return {"error": "Need at least 20 complete records to recommend a constrained change.", "schema": schema}

    envelope = {}
    for col in cols:
        series = data[col]
        envelope[col] = {
            "p05": _round(series.quantile(0.05)),
            "p50": _round(series.quantile(0.50)),
            "p95": _round(series.quantile(0.95)),
            "min": _round(series.min()),
            "max": _round(series.max()),
        }

    y = data[outcome].to_numpy(dtype=float)
    feature_cols = [change_column] + ([hold_column] if hold_column and hold_column in data.columns else [])
    X = data[feature_cols].to_numpy(dtype=float)
    coef, resid = _ols(y, X)
    sigma = float(np.std(resid, ddof=1)) if len(resid) > 2 else 0.0

    baseline_change = float(data[change_column].median())
    baseline_hold = float(data[hold_column].median()) if hold_column and hold_column in data.columns else None
    low, high = float(data[change_column].quantile(0.10)), float(data[change_column].quantile(0.90))
    envelope_low, envelope_high = float(data[change_column].quantile(0.05)), float(data[change_column].quantile(0.95))
    grid = np.linspace(low, high, 9)
    adverse = bool(roles.get("adverse"))
    scored = []
    for value in grid:
        feats = [value] + ([baseline_hold] if baseline_hold is not None else [])
        pred = float(coef[0] + np.dot(coef[1:], feats))
        scored.append((pred, float(value)))
    scored.sort(reverse=not adverse)
    best_pred, best_value = scored[0]
    current_pred = float(coef[0] + np.dot(coef[1:], [baseline_change] + ([baseline_hold] if baseline_hold is not None else [])))
    delta = best_pred - current_pred

    vocab = schema["vocab"]
    hold_text = (
        f"Hold {hold_column} near its historical median {_fmt(baseline_hold)}. "
        if hold_column and baseline_hold is not None else ""
    )
    action = (
        f"{hold_text}Move {change_column} from {_fmt(baseline_change)} toward {_fmt(best_value)}, "
        f"staying inside the historical operating range "
        f"{_fmt(envelope_low)} to {_fmt(envelope_high)}."
    )
    expected = (
        f"Expected {outcome} change is {_fmt(delta)} "
        f"(from {_fmt(current_pred)} to {_fmt(best_pred)}), "
        f"with residual uncertainty ±{_fmt(1.96 * sigma)}."
    )
    falsify = (
        f"This recommendation is falsified if {change_column} is moved inside that range "
        f"and {outcome} does not move in the expected direction over the next closed period, "
        f"or if {hold_column or 'the held measure'} cannot be kept near its current level."
    )
    questions = [
        f"Hold {vocab['volume']} and change {vocab['mix']}" if roles.get("mix") else f"Hold {vocab['volume']} and change a mapped driver",
        f"Adjust {vocab['quality']} inside the historical range",
        f"Recover lost {vocab['outcome']} without leaving the observed operating envelope",
    ]
    return {
        "schema": schema,
        "outcome": outcome,
        "hold_column": hold_column,
        "change_column": change_column,
        "envelope": envelope,
        "baseline": {"change": _round(baseline_change), "hold": _round(baseline_hold), "predicted_outcome": _round(current_pred)},
        "recommendation": {
            "change_to": _round(best_value),
            "predicted_outcome": _round(best_pred),
            "expected_change": _round(delta),
            "uncertainty": _round(1.96 * sigma),
        },
        "action": action,
        "expected": expected,
        "falsify": falsify,
        "questions": questions,
        "summary": action + " " + expected,
        "inside_historical_range": True,
    }


def _jsonable(value):
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, (np.floating,)):
        return None if not np.isfinite(value) else float(value)
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def _embed_table(df: pd.DataFrame | None) -> dict | None:
    if df is None or df.empty:
        return None
    csv = df.to_csv(index=False).encode("utf-8")
    if len(csv) > MAX_EMBED_BYTES:
        return {"omitted": True, "reason": "Table is larger than the project embed limit. Re-upload the source file after opening the project.", "rows": int(len(df)), "columns": list(map(str, df.columns))}
    packed = gzip.compress(csv, compresslevel=6)
    return {
        "omitted": False,
        "encoding": "gzip+base64",
        "rows": int(len(df)),
        "columns": list(map(str, df.columns)),
        "payload": base64.b64encode(packed).decode("ascii"),
    }


def decode_embedded_table(blob: dict | None) -> pd.DataFrame | None:
    if not blob or blob.get("omitted") or not blob.get("payload"):
        return None
    raw = gzip.decompress(base64.b64decode(blob["payload"]))
    return pd.read_csv(io.BytesIO(raw))


def build_project(
    df: pd.DataFrame | None,
    *,
    filename: str | None = None,
    schema: dict | None = None,
    dashboard_config: dict | None = None,
    finding: str | None = None,
    interpretation: dict | None = None,
    reconciliation: dict | None = None,
    forecast: dict | None = None,
    recommendations: dict | None = None,
    review_notes: list | None = None,
    name: str | None = None,
) -> dict[str, Any]:
    schema = schema or (infer_schema(df, filename) if df is not None else infer_schema(pd.DataFrame(), filename))
    project = {
        "kind": PROJECT_KIND,
        "version": FORMAT_VERSION,
        "saved_at": _now(),
        "name": name or (filename or "Uploaded review"),
        "filename": filename,
        "schema": schema,
        "dashboard_config": dashboard_config,
        "finding": finding,
        "interpretation": interpretation,
        "reconciliation": reconciliation,
        "forecast": forecast,
        "recommendations": recommendations,
        "review_notes": review_notes or [],
        "dataset": _embed_table(df),
        "requires_trained_model": False,
    }
    return _jsonable(project)


def load_project(payload: dict | str | bytes) -> dict[str, Any]:
    if isinstance(payload, (bytes, bytearray)):
        payload = payload.decode("utf-8")
    if isinstance(payload, str):
        payload = json.loads(payload)
    if not isinstance(payload, dict) or payload.get("kind") != PROJECT_KIND:
        raise ValueError("This file is not a DANALYTICA project.")
    if int(payload.get("version") or 0) > FORMAT_VERSION:
        raise ValueError("This project was saved by a newer version of DANALYTICA.")
    table = decode_embedded_table(payload.get("dataset"))
    payload = dict(payload)
    payload["_table"] = table
    return payload


def append_new_rows(existing: pd.DataFrame, incoming: pd.DataFrame, schema: dict | None = None) -> pd.DataFrame:
    schema = schema or infer_schema(existing)
    date = schema.get("date")
    combined = pd.concat([existing, incoming], ignore_index=True)
    if date and date in combined.columns:
        combined = combined.drop_duplicates(subset=[date] + [c for c in combined.columns if c != date][:3], keep="last")
        dates = schema_dates(combined, schema)
        if dates is not None:
            combined = combined.assign(_sort=dates).sort_values("_sort").drop(columns="_sort")
    else:
        combined = combined.drop_duplicates(keep="last")
    return combined.reset_index(drop=True)


def management_pack_text(project: dict) -> str:
    schema = project.get("schema") or {}
    vocab = schema.get("vocab") or {}
    lines = [
        "DANALYTICA management review pack",
        f"Project: {project.get('name')}",
        f"Saved: {project.get('saved_at')}",
        f"Domain inferred from uploaded columns: {schema.get('domain_label', 'Uploaded operations')}",
        "This pack does not require a trained machine-learning model.",
        "",
        "Period finding",
        project.get("finding") or "No finding has been written yet.",
        "",
        "Data limits",
    ]
    interpretation = project.get("interpretation") or {}
    for item in interpretation.get("limits") or ["No extra data limits were recorded."]:
        lines.append(f"- {item}")
    recon = project.get("reconciliation") or {}
    lines += ["", "Reconciliation", recon.get("summary") or "Reconciliation has not been run."]
    forecast = project.get("forecast") or {}
    lines += ["", "Dated forecast", forecast.get("summary") or "Forecast has not been run."]
    recs = project.get("recommendations") or {}
    lines += ["", "Constrained recommendation", recs.get("summary") or "No recommendation has been generated."]
    if recs.get("falsify"):
        lines.append(recs["falsify"])
    lines += ["", "Decisions requested"]
    outcome = (schema.get("roles") or {}).get("outcome") or vocab.get("outcome", "the primary measure")
    lines.append(f"- Confirm whether the latest {outcome} movement is accepted or needs action.")
    if recs.get("action"):
        lines.append(f"- Decide whether to run the constrained change: {recs['action']}")
    notes = project.get("review_notes") or []
    lines += ["", "Reviewer notes"]
    if not notes:
        lines.append("No reviewer has recorded a note yet.")
    for note in notes:
        lines.append(
            f"- {note.get('reviewer', 'Reviewer')} ({note.get('decision', 'note')}, {note.get('at', '')}): {note.get('text', '')}"
        )
    return "\n".join(lines)


def management_pack_html(project: dict) -> str:
    text = management_pack_text(project)
    escaped = (
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>\n")
    )
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'><title>Management review pack</title>"
        "<style>body{font-family:sans-serif;max-width:860px;margin:32px auto;line-height:1.5;color:#102033}"
        "h1{font-size:22px}</style></head><body>"
        f"<h1>Management review pack</h1><p>{escaped}</p></body></html>"
    )


def freeze_pack(project: dict, previous_pack: dict | None = None) -> dict[str, Any]:
    version = 1
    history = []
    if previous_pack and previous_pack.get("kind") == PACK_KIND:
        version = int(previous_pack.get("pack_version") or 1) + 1
        history = list(previous_pack.get("history") or [])
        history.append({
            "pack_version": previous_pack.get("pack_version"),
            "frozen_at": previous_pack.get("frozen_at"),
            "hash": previous_pack.get("hash"),
        })
    pack = {
        "kind": PACK_KIND,
        "version": FORMAT_VERSION,
        "pack_version": version,
        "frozen_at": _now(),
        "project": {k: v for k, v in project.items() if k != "_table"},
        "review_notes": list(project.get("review_notes") or []),
        "history": history,
        "requires_trained_model": False,
    }
    payload = json.dumps(_jsonable({k: pack[k] for k in pack if k != "hash"}), sort_keys=True, default=str)
    pack["hash"] = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return pack


def load_pack(payload: dict | str | bytes) -> dict[str, Any]:
    if isinstance(payload, (bytes, bytearray)):
        payload = payload.decode("utf-8")
    if isinstance(payload, str):
        payload = json.loads(payload)
    if not isinstance(payload, dict) or payload.get("kind") != PACK_KIND:
        raise ValueError("This file is not a frozen DANALYTICA review pack.")
    return payload


def add_review_note(pack: dict, reviewer: str, decision: str, text: str) -> dict[str, Any]:
    pack = dict(pack)
    notes = list(pack.get("review_notes") or [])
    notes.append({
        "reviewer": reviewer.strip() or "Reviewer",
        "decision": decision,
        "text": text.strip(),
        "at": _now(),
        "pack_version": pack.get("pack_version"),
    })
    pack["review_notes"] = notes
    project = dict(pack.get("project") or {})
    project["review_notes"] = notes
    pack["project"] = project
    return freeze_pack(project, previous_pack=pack)


def run_full_review(df: pd.DataFrame, filename: str | None = None, finding: str | None = None) -> dict[str, Any]:
    schema = infer_schema(df, filename)
    interpretation = interpret_period(df, schema, filename)
    reconciliation = reconcile_streams(df, schema, filename)
    forecast = dated_forecast(df, schema, filename)
    recommendations = recommend_actions(df, schema, filename)
    project = build_project(
        df,
        filename=filename,
        schema=schema,
        finding=finding or interpretation.get("finding"),
        interpretation=interpretation,
        reconciliation=reconciliation,
        forecast=forecast,
        recommendations=recommendations,
    )
    return project
