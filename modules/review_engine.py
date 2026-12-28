"""Universal operating-review calculations. No machine-learning training."""

from __future__ import annotations

import base64
import gzip
import hashlib
import io
import json
import math
import zlib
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
    base = default_aggregation(column)
    if base == "Sum":
        return "Sum"
    names = set(tokens(column))
    if names & {"area", "fertilizer", "fertiliser", "pesticide", "hectare", "hectares", "acre", "acres"}:
        return "Sum"
    return base


def _series(df: pd.DataFrame, column: str | None) -> pd.Series | None:
    if not column or column not in df.columns:
        return None
    return numeric(df[column])


GRAIN_ORDER = {"Daily": 0, "Weekly": 1, "Monthly": 2, "Yearly": 3}


def _period_index(dates: pd.Series, frequency: str) -> pd.Series:
    stamps = pd.to_datetime(dates, errors="coerce")
    if frequency == "Weekly":
        return stamps.dt.to_period("W-SUN").dt.start_time
    if frequency == "Monthly":
        return stamps.dt.to_period("M").dt.start_time
    if frequency == "Yearly":
        return stamps.dt.to_period("Y").dt.start_time
    return stamps.dt.normalize()


def detect_time_grain(dates: pd.Series | None) -> str:
    """Return the grain the uploaded dates actually support."""
    if dates is None:
        return "Daily"
    parsed = pd.to_datetime(dates, errors="coerce").dropna()
    if parsed.empty:
        return "Daily"
    unique_dates = parsed.dt.normalize().drop_duplicates().sort_values()
    unique = int(len(unique_dates))
    span = int((parsed.max() - parsed.min()).days)
    year_like = (
        unique <= 80
        and span >= 300
        and int(parsed.dt.month.nunique()) == 1
        and int(parsed.dt.day.nunique()) == 1
    )
    if year_like:
        return "Yearly"
    if unique < 2:
        return "Daily"
    gaps = unique_dates.diff().dt.days.dropna()
    median_gap = float(gaps.median()) if not gaps.empty else 1.0
    if median_gap <= 1.5:
        return "Daily"
    if median_gap <= 10:
        return "Weekly"
    if median_gap <= 45:
        return "Monthly"
    return "Yearly"


def _frequency_for(dates: pd.Series | None, requested: str | None = None) -> str:
    """Use a requested grain only when the dates can support it."""
    native = detect_time_grain(dates)
    if requested in GRAIN_ORDER and GRAIN_ORDER[requested] >= GRAIN_ORDER[native]:
        return requested
    return native


def period_end_for(start, frequency: str) -> pd.Timestamp:
    start = pd.Timestamp(start)
    if frequency == "Weekly":
        return start + pd.Timedelta(days=6)
    if frequency == "Monthly":
        return start + pd.offsets.MonthEnd(0)
    if frequency == "Yearly":
        return start + pd.offsets.YearEnd(0)
    return start


def previous_period_start(start, frequency: str) -> pd.Timestamp:
    start = pd.Timestamp(start)
    if frequency == "Weekly":
        return start - pd.Timedelta(days=7)
    if frequency == "Monthly":
        return (start - pd.offsets.MonthBegin(1)).normalize()
    if frequency == "Yearly":
        return (start - pd.DateOffset(years=1)).normalize()
    return start - pd.Timedelta(days=1)


def readable_period_label(value, frequency: str) -> str:
    if value is None or pd.isna(value):
        return "—"
    stamp = pd.Timestamp(value)
    if frequency == "Yearly":
        return stamp.strftime("%Y")
    if frequency == "Monthly":
        return stamp.strftime("%b %Y")
    if frequency == "Weekly":
        return "Week of " + stamp.strftime("%d %b %Y")
    return stamp.strftime("%d %b %Y")


def period_is_partial(dates: pd.Series, period, frequency: str, records: int, typical_records: float) -> bool:
    """A period is partial when the calendar stops early or the record count collapses."""
    stamps = pd.to_datetime(dates, errors="coerce").dropna()
    if stamps.empty:
        return False
    start = pd.Timestamp(period)
    end = period_end_for(start, frequency)
    inside = stamps[(stamps >= start) & (stamps < end + pd.Timedelta(days=1))]
    if inside.empty:
        return True
    varies = int(inside.dt.normalize().nunique()) > 1
    if varies and inside.max().normalize() < end.normalize():
        return True
    if typical_records and records < 0.6 * float(typical_records):
        return True
    return False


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


def _period_rows(work: pd.DataFrame, frequency: str, period, elapsed_days: int | None = None) -> pd.DataFrame:
    if "_review_date" not in work.columns:
        return work
    start = pd.Timestamp(period)
    rows = work[_period_index(work["_review_date"], frequency) == start]
    if elapsed_days is not None:
        end = start + pd.Timedelta(days=int(elapsed_days))
        rows = rows[rows["_review_date"] < end + pd.Timedelta(days=1)]
    return rows


def _mean_columns(rows: pd.DataFrame, columns: list[str]) -> dict:
    values = {}
    for col in columns:
        series = numeric(rows[col]).dropna() if col in rows.columns else pd.Series(dtype=float)
        values[col] = float(series.mean()) if not series.empty else np.nan
    return values


def _average_uneven_totals(work, frequency, current, previous, year_ago, same_days, outcome):
    """Replace summed period totals with averages when the compared windows differ in size."""
    columns = [c for c in current.index if c not in {"period", "records"} and _agg_name(c) == "Sum"]
    if outcome in columns:
        columns = [c for c in columns if c != outcome or _agg_name(outcome) == "Sum"]
    if not columns:
        return current, previous, year_ago
    elapsed = None
    if same_days and "_review_date" in work.columns:
        current_rows = work[_period_index(work["_review_date"], frequency) == current["period"]]
        if not current_rows.empty:
            observed_end = current_rows["_review_date"].max()
            elapsed = max(int((pd.Timestamp(observed_end).normalize() - pd.Timestamp(current["period"]).normalize()).days), 0)
    current = current.copy()
    previous = previous.copy()
    current_rows = _period_rows(work, frequency, current["period"], elapsed if same_days else None)
    prev_start = previous_period_start(current["period"], frequency)
    previous_rows = _period_rows(work, frequency, prev_start, elapsed if same_days else None)
    for col, value in _mean_columns(current_rows, columns).items():
        current[col] = value
    for col, value in _mean_columns(previous_rows, columns).items():
        previous[col] = value
    if year_ago is not None:
        year_ago = year_ago.copy()
        year_rows = _period_rows(work, frequency, year_ago["period"], None)
        for col, value in _mean_columns(year_rows, columns).items():
            year_ago[col] = value
    return current, previous, year_ago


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
    if frequency == "Yearly":
        expected = pd.period_range(start, end, freq="Y")
        present = valid.dt.to_period("Y").unique()
    elif frequency == "Monthly":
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
    typical = float(periods["records"].median()) if not periods.empty else 0.0
    partial_flags = [
        period_is_partial(work["_review_date"], row["period"], freq, int(row["records"]), typical)
        for _, row in periods.iterrows()
    ]
    latest_partial = bool(partial_flags[-1]) if partial_flags else False
    complete_idx = [i for i, flag in enumerate(partial_flags) if not flag]
    default_idx = complete_idx[-1] if complete_idx else len(periods) - 1

    selected_is_latest = False
    if selected_period is not None:
        chosen = pd.Timestamp(selected_period)
        # Dashboard monthly starts can differ from weekly starts; match the period bucket.
        chosen_bucket = _period_index(pd.Series([chosen]), freq).iloc[0]
        match = periods.index[periods["period"] == pd.Timestamp(chosen_bucket)]
        if not len(match):
            match = periods.index[periods["period"] == chosen]
        idx = int(match[0]) if len(match) else default_idx
        selected_is_latest = idx == len(periods) - 1
        # The dashboard opens on the latest period. If that period is partial, compare the last complete one.
        if selected_is_latest and partial_flags[idx] and complete_idx:
            idx = default_idx
    else:
        idx = default_idx

    current = periods.loc[idx]
    current_partial = bool(partial_flags[idx])
    previous = None
    prev_start = previous_period_start(current["period"], freq)
    prev_hits = periods[periods["period"] == pd.Timestamp(prev_start)]
    if not prev_hits.empty:
        previous = prev_hits.iloc[0]
    year_ago = None
    same_days = False
    if current_partial and previous is not None:
        # Compare the same elapsed days, not a short stub against a full prior period.
        current_rows = work[_period_index(work["_review_date"], freq) == current["period"]]
        observed_end = current_rows["_review_date"].max()
        elapsed = max(int((pd.Timestamp(observed_end).normalize() - pd.Timestamp(current["period"]).normalize()).days), 0)
        prev_start = pd.Timestamp(previous["period"])
        prev_end = prev_start + pd.Timedelta(days=elapsed)
        prev_rows = work[
            (work["_review_date"] >= prev_start)
            & (work["_review_date"] < prev_end + pd.Timedelta(days=1))
        ]
        if not prev_rows.empty:
            same_days = True
            previous = previous.copy()
            for col in [c for c in periods.columns if c not in {"period", "records"}]:
                series = numeric(prev_rows[col]).dropna() if col in prev_rows.columns else pd.Series(dtype=float)
                if series.empty:
                    previous[col] = np.nan
                elif _agg_name(col) == "Sum":
                    previous[col] = float(series.sum())
                else:
                    previous[col] = float(series.mean())
            previous["records"] = int(len(prev_rows))
            current = current.copy()
            for col in [c for c in periods.columns if c not in {"period", "records"}]:
                series = numeric(current_rows[col]).dropna() if col in current_rows.columns else pd.Series(dtype=float)
                if series.empty:
                    current[col] = np.nan
                elif _agg_name(col) == "Sum":
                    current[col] = float(series.sum())
                else:
                    current[col] = float(series.mean())

    if freq != "Yearly":
        if freq == "Weekly":
            target = pd.Timestamp(current["period"]) - pd.Timedelta(weeks=52)
            hits = periods[(periods["period"] - target).abs() <= pd.Timedelta(days=3)]
        else:
            target = pd.Timestamp(current["period"]) - pd.DateOffset(years=1)
            hits = periods[periods["period"] == pd.Timestamp(target)]
        year_ago = hits.iloc[0] if not hits.empty else None
        if year_ago is not None and previous is not None and pd.Timestamp(year_ago["period"]) == pd.Timestamp(previous["period"]):
            year_ago = None

    current_value = current.get(outcome)
    prev_value = None if previous is None else previous.get(outcome)
    yoy_value = None if year_ago is None else year_ago.get(outcome)
    delta, pct = _change(current_value, prev_value)
    yoy_delta, yoy_pct = _change(current_value, yoy_value)

    coverage_mismatch = False
    if previous is not None:
        cur_n = int(current.get("records") or 0)
        prev_n = int(previous.get("records") or 0)
        if max(cur_n, prev_n) and min(cur_n, prev_n) / max(cur_n, prev_n) < 0.75:
            coverage_mismatch = True
            # Summed totals follow sample count. Compare averages when coverage differs.
            current, previous, year_ago = _average_uneven_totals(
                work, freq, current, previous, year_ago, same_days, outcome
            )
            current_value = current.get(outcome)
            prev_value = previous.get(outcome)
            yoy_value = None if year_ago is None else year_ago.get(outcome)
            delta, pct = _change(current_value, prev_value)
            yoy_delta, yoy_pct = _change(current_value, yoy_value)

    pattern = _pattern(periods[outcome] if outcome in periods.columns else pd.Series(dtype=float), current_value, prev_value)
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
    if missing["missing_periods"] and freq != "Yearly":
        limits.append(
            f"{missing['missing_periods']:,} {freq.lower()} periods have no record "
            f"({missing['coverage_pct']}% calendar coverage)."
        )
    if latest_partial:
        latest_label = readable_period_label(periods.loc[len(periods) - 1, "period"], freq)
        limits.append(f"{latest_label} is a partial period and is not used as the default comparison.")
    if current_partial:
        limits.append(
            f"{readable_period_label(current['period'], freq)} is partial. "
            + ("The comparison uses the same days of the previous period." if same_days else "Label this period as partial before acting on the change.")
        )
    if previous is None:
        limits.append("There is no previous closed period to compare.")
    if coverage_mismatch:
        limits.append(
            "The compared periods have different record counts, so summed totals are compared as averages."
        )
    if freq == "Yearly":
        limits.append("These records are yearly, so the previous period is the previous year.")
    elif year_ago is None and previous is not None:
        limits.append("A separate last-year comparison is not available for this period.")

    period_label = readable_period_label(current["period"], freq)
    basis = "the same days of the previous period" if same_days else f"the previous {freq.lower()} period"
    finding = (
        f"{schema['domain_label']} {vocab['period']} {period_label}: {outcome} {direction} "
        f"from {_fmt(prev_value)} to {_fmt(current_value)}"
        + (f" ({_fmt(pct)}%)" if pct is not None else "")
        + f" versus {basis}. "
    )
    if current_partial:
        finding = f"Partial period. " + finding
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
        "previous_period": None if previous is None else readable_period_label(previous["period"], freq),
        "partial": current_partial,
        "latest_partial": latest_partial,
        "same_days": same_days,
        "frequency": freq,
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
    if "_review_date" not in work.columns or (start is None and end is None):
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


def _has_calendar_gap(series: pd.Series, frequency: str) -> bool:
    stamps = pd.to_datetime(pd.Index(series.index))
    if len(stamps) < 2:
        return False
    if frequency == "Yearly":
        expected = pd.period_range(stamps.min(), stamps.max(), freq="Y")
        present = stamps.to_period("Y")
    elif frequency == "Monthly":
        expected = pd.period_range(stamps.min(), stamps.max(), freq="M")
        present = stamps.to_period("M")
    elif frequency == "Weekly":
        expected = pd.period_range(stamps.min(), stamps.max(), freq="W-SUN")
        present = stamps.to_period("W-SUN")
    else:
        expected = pd.date_range(stamps.min(), stamps.max(), freq="D")
        present = stamps.normalize()
    return len(expected) != len(pd.Index(present).unique())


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

    native = detect_time_grain(work["_review_date"])
    freq = _frequency_for(work["_review_date"], frequency)
    grain_note = None
    if frequency in GRAIN_ORDER and frequency != freq:
        grain_note = (
            f"The uploaded dates are {native.lower()}, so the forecast uses {freq.lower()} periods "
            f"instead of {frequency.lower()}."
        )
    periods = aggregate_periods(work, schema, freq)
    if periods.empty or "period" not in periods.columns:
        return {"error": "Need dated periods to forecast.", "schema": schema}
    typical = float(periods["records"].median()) if "records" in periods.columns else 0.0
    if len(periods) > 1 and period_is_partial(
        work["_review_date"], periods.iloc[-1]["period"], freq, int(periods.iloc[-1]["records"]), typical
    ):
        periods = periods.iloc[:-1].copy()
        grain_note = ((grain_note + " ") if grain_note else "") + "The latest partial period is left out of the forecast."
    series = periods.set_index("period")[column].astype(float).dropna()
    if _has_calendar_gap(series, freq):
        requested = freq
        candidate = {"Daily": "Weekly", "Weekly": "Monthly", "Monthly": "Yearly"}.get(freq)
        stepped = None
        while candidate:
            stepped = dated_forecast(
                df, schema, filename, column=column, horizon=horizon, frequency=candidate,
                target=target, planned_driver=planned_driver, planned_value=planned_value, method=method,
            )
            if "error" not in stepped:
                note = (
                    f"The {requested.lower()} history skips calendar periods, so the forecast uses {stepped.get('frequency', candidate).lower()} periods."
                )
                stepped["warnings"] = [note] + [w for w in (stepped.get("warnings") or []) if "skips calendar periods" not in w]
                kept = [
                    part.strip()
                    for part in str(stepped.get("summary") or "").split(". ")
                    if part.strip() and "skips calendar periods" not in part
                ]
                rest = ". ".join(kept)
                if rest and not rest.endswith("."):
                    rest += "."
                stepped["summary"] = (note + " " + rest).strip()
                return stepped
            candidate = {"Daily": "Weekly", "Weekly": "Monthly", "Monthly": "Yearly"}.get(candidate)
        return {
            "error": (
                f"The {requested.lower()} dates skip calendar periods, and no coarser grain has enough consecutive periods for a backtest. "
                "A forecast is not shown, because separated records would be treated as consecutive."
            ),
            "schema": schema,
        }
    if len(series) < 8:
        return {"error": "Need at least 8 dated periods to forecast with a backtest.", "schema": schema}

    horizon = max(1, min(int(horizon), 24))
    holdout = min(horizon, max(3, len(series) // 5))
    try:
        from modules.time_series_forecasting import backtest_forecast, forecast_arima, forecast_exponential_smoothing
        method_key = "arima" if method == "arima" else "exponential"
        seasonal = 12 if freq == "Monthly" else 7 if freq == "Daily" else None
        if len(series) <= holdout + 10:
            holdout = max(3, len(series) // 5)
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
    if freq == "Yearly":
        future_index = pd.date_range(last_date + pd.DateOffset(years=1), periods=horizon, freq="AS-JAN")
    elif freq == "Monthly":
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
            if freq == "Yearly" and gap > pd.Timedelta(days=400):
                missing = True
            elif freq == "Monthly" and gap > pd.Timedelta(days=40):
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
    coverage = float(backtest.get("coverage") or 0)
    recent = series.dropna().iloc[-min(6, len(series)):]
    below_history = bool(len(recent) and forecast_rows and forecast_rows[0]["high"] is not None and float(forecast_rows[0]["high"]) < float(recent.min()))
    weak = coverage < 0.8 or below_history
    warnings = []
    if grain_note:
        warnings.append(grain_note)
    if coverage < 0.8:
        warnings.append(
            f"Backtest coverage is {coverage * 100:.0f}%. The uncertainty band is too weak to trust for a decision."
        )
    if below_history:
        warnings.append("The forecast band sits entirely below the recent history, so treat the projection as unreliable.")
    summary = (
        f"Dated {freq.lower()} forecast of {column}: expected {_fmt(point)} "
        f"(low {_fmt(forecast_rows[0]['low'])}, high {_fmt(forecast_rows[0]['high'])}). "
        f"Backtest MAE {_fmt(backtest.get('mae'))}, RMSE {_fmt(backtest.get('rmse'))}, "
        f"interval coverage {_fmt(100 * coverage)}%. "
        f"Chance of missing the target {_fmt(target)} is {miss_pct}%."
    )
    if warnings:
        summary += " " + " ".join(warnings)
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
        "warnings": warnings,
        "weak_backtest": weak,
        "native_grain": native,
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
    if hold_column == outcome:
        hold_column = None
    if change_column and change_column in {outcome, hold_column}:
        return {"error": "The changed driver must be different from the outcome and the held measure.", "schema": schema}
    blocked = {outcome, hold_column}
    if schema.get("domain") == "agriculture" and outcome and "yield" in str(outcome).lower():
        blocked.update(c for c in work.columns if str(c).lower() in {"production", "yield"})
    drivers = [c for c in (roles.get("drivers") or []) if c in work.columns and c not in blocked]
    candidates = [change_column] if change_column else [c for c in drivers if c != hold_column]
    if not candidates:
        return {
            "error": "Need a driver column that can change inside the historical operating range.",
            "schema": schema,
        }

    rejected = []
    chosen = None
    data = None
    invalid_note = None
    for candidate in candidates:
        cols = [outcome, candidate] + ([hold_column] if hold_column and hold_column in work.columns else [])
        trial = work[cols].apply(numeric).dropna()
        note = None
        if _looks_like_percent(candidate, trial[candidate] if candidate in trial.columns else pd.Series(dtype=float)):
            valid = trial[candidate].between(0, 100)
            invalid = int((~valid).sum())
            if invalid:
                note = f"{invalid:,} records of {candidate} sit outside 0 to 100 and were rejected."
                trial = trial.loc[valid]
            if trial.empty or float(valid.mean() if len(valid) else 0) < 0.8:
                rejected.append(f"{candidate} is not a usable percentage: too many values fall outside 0 to 100.")
                continue
        if len(trial) < 20:
            rejected.append(f"{candidate} does not have 20 complete records inside the valid range.")
            continue
        chosen = candidate
        data = trial
        invalid_note = note
        change_column = candidate
        break
    if chosen is None or data is None:
        return {
            "error": " ".join(rejected) or "No driver stayed inside a valid operating range.",
            "schema": schema,
        }
    cols = [outcome, change_column] + ([hold_column] if hold_column and hold_column in work.columns else [])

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
    uncertainty = 1.96 * sigma
    if abs(delta) < uncertainty:
        # A user-selected driver that cannot beat its own uncertainty is not a recommendation.
        if len(candidates) == 1:
            detail = (
                f"No recommendation for {change_column}: the expected {outcome} change is {_fmt(delta)}, "
                f"smaller than the residual uncertainty ±{_fmt(uncertainty)}."
            )
            if invalid_note:
                detail += " " + invalid_note
            return {
                "error": detail,
                "schema": schema,
                "rejected_driver": change_column,
            }
        rejected.append(
            f"{change_column} was skipped because its expected change {_fmt(delta)} is smaller than uncertainty ±{_fmt(uncertainty)}."
        )
        for candidate in candidates:
            if candidate == change_column:
                continue
            retry = recommend_actions(df, schema, filename, hold_column=hold_column, change_column=candidate)
            if "error" not in retry:
                retry["limits"] = list(retry.get("limits") or []) + rejected
                return retry
            rejected.append(retry["error"])
        return {
            "error": "No constrained change has an expected effect larger than its uncertainty. " + " ".join(rejected),
            "schema": schema,
        }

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
        f"with residual uncertainty ±{_fmt(uncertainty)}."
    )
    if invalid_note:
        expected += " " + invalid_note
    falsify = (
        f"This is an association in the uploaded history, not proof that moving {change_column} will cause the change. "
        f"It is falsified if {change_column} is moved inside that range "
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
            "uncertainty": _round(uncertainty),
        },
        "action": action,
        "expected": expected,
        "falsify": falsify,
        "questions": questions,
        "summary": action + " " + expected,
        "inside_historical_range": True,
        "limits": [invalid_note] if invalid_note else [],
    }


def _looks_like_percent(name: str, series: pd.Series) -> bool:
    text = str(name).lower()
    if any(token in text for token in ("percent", "percentage", "pct", "%")):
        return True
    values = pd.to_numeric(series, errors="coerce").dropna()
    if values.empty:
        return False
    return bool(values.between(0, 100).mean() > 0.95 and values.max() <= 100 and "share" in text)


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
    estimated = int(df.memory_usage(deep=True).sum())
    if estimated > MAX_EMBED_BYTES:
        return {"omitted": True, "reason": "Table is larger than the project embed limit. Re-upload the source file after opening the project.", "rows": int(len(df)), "columns": list(map(str, df.columns))}
    csv = df.to_csv(index=False).encode("utf-8")
    if len(csv) > MAX_EMBED_BYTES:
        return {"omitted": True, "reason": "Table is larger than the project embed limit. Re-upload the source file after opening the project.", "rows": int(len(df)), "columns": list(map(str, df.columns))}
    packed = gzip.compress(csv, compresslevel=6)
    return {
        "omitted": False,
        "encoding": "gzip+base64",
        "rows": int(len(df)),
        "columns": list(map(str, df.columns)),
        "dtypes": {str(col): str(dtype) for col, dtype in df.dtypes.items()},
        "payload": base64.b64encode(packed).decode("ascii"),
    }


def decode_embedded_table(blob: dict | None) -> pd.DataFrame | None:
    if not blob or blob.get("omitted") or not blob.get("payload"):
        return None
    packed = base64.b64decode(blob["payload"])
    decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
    raw = decoder.decompress(packed, MAX_EMBED_BYTES + 1)
    if decoder.unconsumed_tail or len(raw) > MAX_EMBED_BYTES:
        raise ValueError("The embedded table expands beyond the project size limit.")
    raw += decoder.flush()
    if len(raw) > MAX_EMBED_BYTES:
        raise ValueError("The embedded table expands beyond the project size limit.")
    frame = pd.read_csv(io.BytesIO(raw), dtype=str, keep_default_na=False)
    for col, dtype in (blob.get("dtypes") or {}).items():
        if col not in frame.columns:
            continue
        if dtype.startswith("datetime"):
            frame[col] = pd.to_datetime(frame[col], errors="coerce")
        elif dtype.startswith(("int", "float", "Int", "Float")):
            frame[col] = pd.to_numeric(frame[col], errors="coerce")
    return frame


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
    combined = combined.drop_duplicates(keep="last")
    if date and date in combined.columns:
        dates = schema_dates(combined, schema)
        if dates is not None:
            combined = combined.assign(_sort=dates).sort_values("_sort").drop(columns="_sort")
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
    if int(payload.get("version") or 0) > FORMAT_VERSION:
        raise ValueError("This pack was saved by a newer version of DANALYTICA.")
    stored = payload.get("hash")
    check = dict(payload)
    check.pop("hash", None)
    expected = hashlib.sha256(json.dumps(_jsonable(check), sort_keys=True, default=str).encode("utf-8")).hexdigest()
    if not stored or stored != expected:
        raise ValueError("This frozen pack does not match its stored hash.")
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
