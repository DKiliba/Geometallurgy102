"""Data preparation and calculations for the general dashboard. No model training."""

from __future__ import annotations

import copy
import datetime as dt
import json
import math
import re
import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd

FREQUENCIES = ["Daily", "Weekly", "Monthly"]
AGGREGATIONS = ["Sum", "Mean", "Weighted mean", "Median", "Min", "Max", "Count", "Latest"]
CHART_TYPES = [
    "Line", "Bar", "Horizontal bar", "Stacked bar", "Area", "Stacked area",
    "Combination", "Scatter", "Histogram", "Box", "Donut", "Pie", "Heatmap",
]
TRENDS = ["None", "Linear trend", "Moving average", "Cumulative sum"]
DATE_FORMATS = ["Auto", "Month first (MM/DD/YYYY)", "Day first (DD/MM/YYYY)"]
TARGET_SOURCES = ["Fixed value", "Data column"]
TARGET_BASES = ["Constant level", "Daily total", "Weekly total", "Monthly total"]
DIRECTIONS = ["Higher is better", "Lower is better", "Neutral"]
OPERATORS = ["Below", "Above", "At or below", "At or above"]
SEVERITIES = ["Critical", "Warning", "Information"]
ALERT_BASES = ["Individual records", "Aggregated periods"]
RANGE_OPTIONS = ["All data", "Last 7 days", "Last 30 days", "Last 90 days", "Last 12 months", "Custom range"]
MAX_KPIS = 12
MAX_CHARTS = 12
MAX_RULES = 20
MISSING = "(Missing)"


def label(name) -> str:
    return str(name).strip()


def finite(value) -> bool:
    try:
        return value is not None and not isinstance(value, (bool, np.bool_)) and math.isfinite(float(value))
    except (TypeError, ValueError, OverflowError):
        return False


def fmt(value, compact: bool = False) -> str:
    if not finite(value):
        return "—"
    v = float(value)
    a = abs(v)
    if compact:
        for size, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
            if a >= size:
                return f"{v / size:,.2f}{suffix}"
    if a == 0:
        return "0"
    if a < 0.01:
        return f"{v:.4g}"
    if abs(v - round(v)) < 1e-9 and a < 1e15:
        return f"{v:,.0f}"
    return f"{v:,.2f}"


def normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Return a dashboard-local table with unique string column names."""
    out = df.copy(deep=False)
    if isinstance(out.index, pd.DatetimeIndex):
        name = str(out.index.name or "Date")
        existing = {str(c) for c in out.columns}
        base = name
        i = 2
        while name in existing:
            name = f"{base} ({i})"
            i += 1
        out = out.copy()
        out[name] = out.index
    names, seen = [], set()
    for c in out.columns:
        base = str(c)
        name = base
        i = 2
        while name in seen:
            name = f"{base} ({i})"
            i += 1
        seen.add(name)
        names.append(name)
    out = out.copy(deep=False)
    out.columns = names
    out.index = pd.RangeIndex(len(out))
    return out


def numeric(series: pd.Series) -> pd.Series:
    if pd.api.types.is_bool_dtype(series):
        result = series.astype("float64")
    elif pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_complex_dtype(series):
        result = pd.to_numeric(series, errors="coerce").astype("float64")
    elif pd.api.types.is_datetime64_any_dtype(series) or pd.api.types.is_timedelta64_dtype(series):
        result = pd.Series(np.nan, index=series.index, dtype="float64")
    else:
        text = series.astype("string").str.strip()
        # Accept currency symbols or codes, thousands separators, and trailing percent signs.
        text = text.str.replace(
            r"^(?P<sign>[+-]?)\s*(?:[$€£¥₹]|USD|EUR|GBP|TZS|TSh|KES|ZAR|INR|CAD|AUD)\s*(?P<amount>\d[\d,]*(?:\.\d+)?)$",
            lambda m: m.group("sign") + m.group("amount"), regex=True,
        )
        text = text.str.replace(r"^([+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?)$", lambda m: m.group(1).replace(",", ""), regex=True)
        text = text.str.replace(r"^([+-]?(?:\d+(?:\.\d*)?|\.\d+))\s*%$", r"\1", regex=True)
        result = pd.to_numeric(text, errors="coerce").astype("float64")
    return result.replace([np.inf, -np.inf], np.nan)


def parse_dates(series: pd.Series, date_format: str = "Auto") -> pd.Series:
    if pd.api.types.is_datetime64_any_dtype(series):
        result = series.copy()
    elif pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
        return pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    else:
        dayfirst = date_format.startswith("Day first")
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", FutureWarning)
                result = pd.to_datetime(series, format="mixed", errors="coerce", dayfirst=dayfirst)
        except (ValueError, TypeError, OverflowError):
            result = pd.Series(index=series.index, dtype=object)
            try:
                result = pd.to_datetime(series, format="mixed", errors="coerce", dayfirst=dayfirst, utc=True)
            except (ValueError, TypeError, OverflowError):
                return pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    if not pd.api.types.is_datetime64_any_dtype(result):
        try:
            result = pd.to_datetime(result, errors="coerce", utc=True)
        except (ValueError, TypeError, OverflowError):
            return pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    if getattr(result.dt, "tz", None) is not None:
        result = result.dt.tz_convert("UTC").dt.tz_localize(None)
    return result.astype("datetime64[ns]")


def _date_like(value) -> bool:
    if isinstance(value, (dt.datetime, dt.date, pd.Timestamp, np.datetime64)):
        return True
    if not isinstance(value, str):
        return False
    v = value.strip()
    return bool(re.match(
        r"^(\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}|"
        r"\d{1,2}[ -][A-Za-z]{3,9}[ -,]+\d{2,4}|[A-Za-z]{3,9}[ -]\d{1,2},?[ -]\d{4}|\d{4}[-/]\d{2}$|"
        r"^(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*[ -]\d{4}$)",
        v,
    ))


def tokens(name: str) -> list[str]:
    spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", str(name))
    return [t for t in re.split(r"[^a-z0-9%]+", spaced.lower()) if t]


def inspect_columns(df: pd.DataFrame) -> dict:
    dates, numbers, categories = [], [], []
    for c in df.columns:
        s = df[c]
        sample = s.dropna().head(100)
        if pd.api.types.is_datetime64_any_dtype(s):
            dates.append(c)
            continue
        if pd.api.types.is_bool_dtype(s):
            categories.append(c)
            continue
        if pd.api.types.is_numeric_dtype(s):
            if not pd.api.types.is_complex_dtype(s):
                numbers.append(c)
            continue
        if sample.empty:
            continue
        date_ratio = sum(_date_like(v) for v in sample) / len(sample)
        named_date = bool(set(tokens(c)) & {"date", "datetime", "timestamp"})
        threshold = 0.5 if named_date else 0.8
        if date_ratio >= threshold:
            parsed = parse_dates(sample)
            if parsed.notna().mean() >= threshold:
                dates.append(c)
                continue
        try:
            parsed_num = numeric(sample)
            ratio = parsed_num.notna().mean()
        except (ValueError, TypeError):
            ratio = 0
        if ratio >= 0.8:
            numbers.append(c)
        else:
            categories.append(c)
    preferred = [c for c in dates if any(t in ("date", "datetime", "timestamp", "time", "day", "period", "month", "week") for t in tokens(c))]
    return {
        "dates": dates,
        "numbers": numbers,
        "categories": categories,
        "default_date": (preferred or dates or [None])[0],
    }


def default_aggregation(name: str) -> str:
    n = str(name).lower()
    t = set(tokens(name))
    rate_words = {
        "rate", "tph", "tpd", "percent", "percentage", "pct", "recovery", "grade",
        "density", "power", "kw", "mw", "pressure", "temperature", "temp", "ph",
        "ratio", "average", "avg", "mean", "price", "efficiency", "availability",
        "utilization", "utilisation", "speed", "rpm", "level", "fines", "gt", "g",
        "ppm", "load", "per", "yield", "moisture", "size", "p80", "hardness",
    }
    if "%" in n or t & rate_words or re.match(r"^ore[\s_]*\d+$", n.strip()):
        return "Mean"
    sum_words = {
        "tonnes", "tons", "tone", "tones", "tonne", "ton", "tonnage", "production",
        "output", "volume", "quantity", "qty", "cost", "costs", "revenue", "sales",
        "kwh", "mwh", "energy", "downtime", "incidents", "count", "units", "crushed",
        "waste", "mined", "moved", "ball", "balls", "consumption", "consumed",
        "hours", "hrs", "amount", "total", "expenses", "fuel", "water", "metres",
        "meters", "drilled", "defects", "rework", "passed", "failed",
        "orders", "visits", "visitors", "clicks", "views", "profit", "income",
        "spend", "spending", "transactions", "purchases", "customers", "patients",
        "admissions", "students", "employees", "hires", "shipments", "deliveries",
        "tickets", "cases", "deaths", "records", "record", "impressions", "conversions",
    }
    if t & sum_words:
        return "Sum"
    return "Mean"


def infer_unit(name: str) -> str:
    n = str(name).lower()
    t = set(tokens(name))
    if "%" in n or t & {"percent", "percentage", "pct", "recovery"}:
        return "%"
    if "tph" in t:
        return "t/h"
    if "000" in t and t & {"tons", "tonnes", "tones"}:
        return "kt"
    if t & {"tonnes", "tons", "tone", "tones", "tonne", "ton", "crushed"}:
        return "t"
    for code, unit in (("usd", "USD"), ("eur", "EUR"), ("gbp", "GBP"), ("tzs", "TZS"),
                       ("kes", "KES"), ("zar", "ZAR"), ("inr", "INR")):
        if code in t:
            return unit
    if "kwh" in t:
        return "kWh"
    if "mwh" in t:
        return "MWh"
    return ""


def period_start(times: pd.Series, frequency: str) -> pd.Series:
    days = times.dt.normalize()
    if frequency == "Weekly":
        return days - pd.to_timedelta(days.dt.weekday, unit="D")
    if frequency == "Monthly":
        return days.dt.to_period("M").dt.to_timestamp()
    return days


def period_end(start: pd.Timestamp, frequency: str) -> pd.Timestamp:
    start = pd.Timestamp(start)
    if frequency == "Weekly":
        return start + pd.Timedelta(days=6)
    if frequency == "Monthly":
        return start + pd.offsets.MonthEnd(0)
    return start


def previous_period(start: pd.Timestamp, frequency: str) -> pd.Timestamp:
    start = pd.Timestamp(start)
    if frequency == "Weekly":
        return start - pd.Timedelta(days=7)
    if frequency == "Monthly":
        return start - pd.offsets.MonthBegin(1)
    return start - pd.Timedelta(days=1)


def period_label(value, frequency: str) -> str:
    if pd.isna(value):
        return "—"
    v = pd.Timestamp(value)
    if frequency == "Monthly":
        return v.strftime("%b %Y")
    if frequency == "Weekly":
        return "Week of " + v.strftime("%d %b %Y")
    return v.strftime("%d %b %Y")


def category_values(series: pd.Series) -> pd.Series:
    result = series.astype(object).where(series.notna(), MISSING)
    return result.map(lambda v: v if isinstance(v, str) else str(v)).astype(object)


@dataclass
class Dataset:
    raw: pd.DataFrame
    time: pd.Series | None
    frequency: str
    cache: dict

    @classmethod
    def create(cls, raw: pd.DataFrame, date_col: str | None, frequency: str, date_format: str = "Auto"):
        time = parse_dates(raw[date_col], date_format) if date_col is not None else None
        return cls(raw=raw, time=time, frequency=frequency, cache={})

    def subset(self, mask) -> "Dataset":
        mask = np.asarray(mask, dtype=bool)
        cache = {k: v.loc[mask].reset_index(drop=True) for k, v in self.cache.items() if isinstance(v, pd.Series)}
        return Dataset(
            raw=self.raw.loc[mask].reset_index(drop=True),
            time=None if self.time is None else self.time.loc[mask].reset_index(drop=True),
            frequency=self.frequency,
            cache=cache,
        )

    def num(self, col: str) -> pd.Series:
        key = ("num", col)
        if key not in self.cache:
            self.cache[key] = numeric(self.raw[col])
        return self.cache[key]

    def cat(self, col: str) -> pd.Series:
        key = ("cat", col)
        if key not in self.cache:
            self.cache[key] = category_values(self.raw[col])
        return self.cache[key]

    def periods(self) -> pd.Series | None:
        if self.time is None:
            return None
        key = ("period", self.frequency)
        if key not in self.cache:
            self.cache[key] = period_start(self.time, self.frequency)
        return self.cache[key]

    def __len__(self):
        return len(self.raw)


def _weighted(values: pd.Series, weights: pd.Series) -> float:
    valid = values.notna() & weights.notna() & (weights > 0)
    if not valid.any():
        return np.nan
    return float((values[valid] * weights[valid]).sum() / weights[valid].sum())


def aggregate_value(ds: Dataset, col: str, agg: str, weight: str | None = None) -> float:
    s = ds.num(col)
    valid = s.dropna()
    if agg == "Count":
        return float(len(valid))
    if valid.empty:
        return np.nan
    if agg == "Sum":
        return float(valid.sum())
    if agg == "Mean":
        return float(valid.mean())
    if agg == "Weighted mean":
        if weight is None:
            return np.nan
        return _weighted(s, ds.num(weight))
    if agg == "Median":
        return float(valid.median())
    if agg == "Min":
        return float(valid.min())
    if agg == "Max":
        return float(valid.max())
    if agg == "Latest":
        if ds.time is not None:
            times = ds.time.loc[valid.index]
            if times.notna().any():
                latest = times.max()
                return float(valid.loc[times[times == latest].index[-1]])
        return float(valid.iloc[-1])
    raise ValueError(f"Unknown aggregation: {agg}")


def aggregate_groups(ds: Dataset, keys: list[pd.Series], col: str, agg: str, weight: str | None = None) -> pd.Series:
    """Aggregate a parameter by one or more aligned key series."""
    frame = pd.DataFrame({"value": ds.num(col).to_numpy()}, index=ds.raw.index)
    names = []
    for i, k in enumerate(keys):
        name = f"k{i}"
        frame[name] = k.to_numpy() if not isinstance(k.dtype, pd.CategoricalDtype) else k.astype(object).to_numpy()
        names.append(name)
    frame = frame.dropna(subset=names)
    if frame.empty:
        idx = pd.Index([], name=names[0]) if len(names) == 1 else pd.MultiIndex.from_arrays([[] for _ in names], names=names)
        return pd.Series([], index=idx, dtype="float64")

    if agg == "Weighted mean":
        if weight is None:
            return pd.Series(np.nan, index=frame.groupby(names, sort=True).size().index if len(names) > 1 else frame.groupby(names[0]).size().index, dtype="float64")
        w = ds.num(weight).loc[frame.index]
        valid = frame["value"].notna() & w.notna() & (w > 0)
        frame["product"] = np.where(valid, frame["value"] * w, 0.0)
        frame["weight"] = np.where(valid, w, 0.0)
        g = frame.groupby(names if len(names) > 1 else names[0], sort=True)
        denom = g["weight"].sum()
        return g["product"].sum() / denom.where(denom > 0)

    if agg == "Latest":
        if ds.time is not None:
            frame["time"] = ds.time.loc[frame.index].to_numpy()
            frame = frame.sort_values("time", kind="stable", na_position="first")
        g = frame.groupby(names if len(names) > 1 else names[0], sort=True)["value"]
        return g.last()

    g = frame.groupby(names if len(names) > 1 else names[0], sort=True)["value"]
    if agg == "Sum":
        return g.sum(min_count=1)
    if agg == "Mean":
        return g.mean()
    if agg == "Median":
        return g.median()
    if agg == "Min":
        return g.min()
    if agg == "Max":
        return g.max()
    if agg == "Count":
        return g.count().astype("float64")
    raise ValueError(f"Unknown aggregation: {agg}")


def time_series(ds: Dataset, col: str, agg: str, weight: str | None = None, group: str | None = None) -> pd.Series:
    periods = ds.periods()
    if periods is None:
        return pd.Series(dtype="float64")
    keys = [periods] if group is None else [periods, ds.cat(group)]
    result = aggregate_groups(ds, keys, col, agg, weight)
    if group is None and not result.empty:
        start, end = result.index.min(), result.index.max()
        freq = {"Daily": "D", "Weekly": "W-MON", "Monthly": "MS"}[ds.frequency]
        full = pd.date_range(start=start, end=end, freq=freq)
        result = result.reindex(full)
    return result


def find_target(config: dict, col: str) -> dict | None:
    for target in config.get("targets", []):
        if target["parameter"] == col:
            return target
    return None


def _daily_target(days: pd.DatetimeIndex, target: dict) -> pd.Series:
    value = float(target["value"])
    basis = target["basis"]
    if basis == "Weekly total":
        values = np.full(len(days), value / 7.0)
    elif basis == "Monthly total":
        values = value / np.asarray(days.days_in_month, dtype=float)
    else:
        values = np.full(len(days), value, dtype=float)
    return pd.Series(values, index=days, dtype="float64")


def target_series(ds: Dataset, target: dict | None, agg: str, weight: str | None = None,
                  start=None, end=None) -> pd.Series | None:
    """Target for each displayed time period."""
    if target is None or ds.time is None:
        return None
    periods = ds.periods()
    valid_periods = periods.dropna()
    if valid_periods.empty:
        return None
    freq = {"Daily": "D", "Weekly": "W-MON", "Monthly": "MS"}[ds.frequency]
    index = pd.date_range(valid_periods.min(), valid_periods.max(), freq=freq)

    if target["source"] == "Data column":
        return time_series(ds, target["column"], agg, weight).reindex(index)
    if target["basis"] == "Constant level":
        return pd.Series(float(target["value"]), index=index, dtype="float64")
    if agg != "Sum":
        return None

    first = pd.Timestamp(start) if start is not None else ds.time.min().normalize()
    last = pd.Timestamp(end) if end is not None else ds.time.max().normalize()
    first = max(first, index.min())
    last = min(last, period_end(index.max(), ds.frequency))
    if last < first:
        return None
    days = pd.date_range(first, last, freq="D")
    daily = _daily_target(days, target)
    grouped = daily.groupby(period_start(pd.Series(days, index=days), ds.frequency)).sum()
    return grouped.reindex(index)


def target_total(ds: Dataset, target: dict | None, agg: str, weight: str | None = None,
                 start=None, end=None) -> float:
    if target is None or len(ds) == 0:
        return np.nan
    if target["source"] == "Data column":
        return aggregate_value(ds, target["column"], agg, weight)
    if target["basis"] == "Constant level":
        return float(target["value"])
    if agg != "Sum" or ds.time is None or ds.time.dropna().empty:
        return np.nan
    first = pd.Timestamp(start) if start is not None else ds.time.min().normalize()
    last = pd.Timestamp(end) if end is not None else ds.time.max().normalize()
    if last < first:
        return np.nan
    return float(_daily_target(pd.date_range(first, last, freq="D"), target).sum())


def resolve_range(ds: Dataset, filters: dict):
    if ds.time is None or ds.time.dropna().empty:
        return None, None
    low, high = ds.time.min().normalize(), ds.time.max().normalize()
    choice = filters.get("range", "All data")
    days = {"Last 7 days": 7, "Last 30 days": 30, "Last 90 days": 90, "Last 12 months": 365}
    if choice in days:
        return max(low, high - pd.Timedelta(days=days[choice] - 1)), high
    if choice == "Custom range":
        start, end = filters.get("start"), filters.get("end")
        if not start or not end:
            raise ValueError("Select both a start date and an end date.")
        start, end = pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize()
        if start > end:
            raise ValueError("The start date must be on or before the end date.")
        return start, end
    return low, high


def apply_filters(ds: Dataset, filters: dict) -> tuple[Dataset, object, object]:
    start, end = resolve_range(ds, filters)
    mask = pd.Series(True, index=ds.raw.index)
    if ds.time is not None and start is not None:
        mask &= ds.time.notna() & (ds.time >= start) & (ds.time < end + pd.Timedelta(days=1))
    for col, values in filters.get("groups", {}).items():
        if col in ds.raw.columns and values:
            mask &= ds.cat(col).isin(values)
    for rule in filters.get("numeric", []):
        col = rule.get("parameter")
        if col not in ds.raw.columns:
            continue
        s = ds.num(col)
        if rule.get("min") is not None:
            mask &= s >= float(rule["min"])
        if rule.get("max") is not None:
            mask &= s <= float(rule["max"])
    if mask.all():
        return ds, start, end
    return ds.subset(mask), start, end


PERIOD_MODES = ["Latest period", "Selected period", "Entire filtered range"]
PERIOD_NOUNS = {"Daily": "day", "Weekly": "week", "Monthly": "month"}


def available_periods(ds: Dataset) -> list:
    if ds.time is None:
        return []
    return list(pd.DatetimeIndex(ds.periods().dropna().unique()).sort_values(ascending=False))


def reporting_scope(ds: Dataset, config: dict, start=None, end=None):
    """Return the data and date bounds used for period-focused summaries."""
    periods = available_periods(ds)
    mode = config.get("period_mode", "Latest period")
    if not periods or mode == "Entire filtered range":
        return ds, start, end, None
    chosen = periods[0]
    if mode == "Selected period" and config.get("selected_period"):
        anchor = pd.Timestamp(config["selected_period"])
        mapped = period_start(pd.Series([anchor]), ds.frequency).iloc[0]
        if mapped in periods:
            chosen = mapped
    scope_start = chosen if start is None else max(chosen, pd.Timestamp(start))
    if start is None:
        scope_start = max(scope_start, ds.time.min().normalize())
    last = period_end(chosen, ds.frequency)
    limit = ds.time.max().normalize() if end is None else pd.Timestamp(end)
    scope_end = min(last, limit)
    return ds.subset(ds.periods() == chosen), scope_start, scope_end, chosen


def is_partial(ds: Dataset, period, start=None, end=None) -> bool:
    if start is not None and pd.Timestamp(start) > period:
        return True
    if end is not None and pd.Timestamp(end) < period_end(period, ds.frequency):
        return True
    if ds.time is not None and ds.time.notna().any():
        if start is None and ds.time.min().normalize() > period:
            return True
        return bool(ds.time.max().normalize() < period_end(period, ds.frequency))
    return False


def kpi_result(ds: Dataset, config: dict, kpi: dict, start=None, end=None,
               comparison: Dataset | None = None) -> dict:
    col, agg, weight = kpi["parameter"], kpi["aggregation"], kpi.get("weight")
    target = find_target(config, col)
    scope, scope_start, scope_end, chosen = reporting_scope(ds, config, start, end)
    value = aggregate_value(scope, col, agg, weight)
    target_value = (target_total(scope, target, agg, weight, scope_start, scope_end)
                    if kpi.get("show_target", True) else np.nan)
    result = {
        "label": kpi.get("label") or label(col),
        "parameter": col,
        "aggregation": agg,
        "unit": kpi.get("unit", ""),
        "value": value,
        "target": target_value,
        "variance": np.nan,
        "attainment": np.nan,
        "change": np.nan,
        "latest": np.nan,
        "previous": np.nan,
        "comparison": "",
        "direction": kpi.get("direction", "Neutral"),
        "status": "",
    }
    if finite(value) and finite(target_value):
        result["variance"] = value - target_value
        if target_value != 0:
            result["attainment"] = value / target_value * 100.0
        direction = kpi.get("direction", "Neutral")
        if direction == "Higher is better":
            result["status"] = "On target" if value >= target_value else "Below target"
        elif direction == "Lower is better":
            result["status"] = "On target" if value <= target_value else "Above target"
        else:
            result["status"] = "Target set"

    base = comparison if comparison is not None else ds
    result["interval"] = ds.frequency if ds.time is not None else "No date column"
    result["scope"] = "All filtered records"
    if ds.time is not None and len(ds) and ds.time.notna().any():
        if chosen is None:
            series = time_series(ds, col, agg, weight).dropna()
            count = int(ds.periods().nunique())
            result["scope"] = "Entire filtered range"
            result["range_detail"] = f"{count:,} {PERIOD_NOUNS[ds.frequency]}{'s' if count != 1 else ''} with data"
            if len(series):
                result["period_average"] = float(series.mean())
            return result
        latest_period = chosen
        prev = previous_period(latest_period, ds.frequency)
        base_periods = base.periods()
        previous_ds = base.subset(base_periods == prev)
        latest = value
        previous = aggregate_value(previous_ds, col, agg, weight)
        result["latest"], result["previous"] = latest, previous
        partial = is_partial(ds, latest_period, start, end)
        text = f"{period_label(latest_period, ds.frequency)} vs previous {PERIOD_NOUNS[ds.frequency]}"
        if partial:
            text += " (partial period)"
        result["comparison"] = text
        result["scope"] = period_label(latest_period, ds.frequency)
        if ds.frequency == "Monthly":
            result["comparison_period"] = latest_period.strftime("%b %Y")
            result["comparison_previous"] = prev.strftime("%b %Y")
        elif ds.frequency == "Weekly":
            result["comparison_period"] = "Week of " + latest_period.strftime("%d %b %Y")
            result["comparison_previous"] = "week of " + prev.strftime("%d %b")
        else:
            result["comparison_period"] = latest_period.strftime("%d %b %Y")
            result["comparison_previous"] = prev.strftime("%d %b %Y")
        result["comparison_partial"] = partial
        if finite(latest) and finite(previous) and previous != 0:
            result["change"] = (latest - previous) / abs(previous) * 100.0
    return result


ALERT_COLUMNS = ["Severity", "Date", "Parameter", "Group", "Value", "Condition", "Limit", "Basis", "Message"]


def aggregated_alert_values(ds: Dataset, col: str, agg: str, weight: str | None = None,
                            group: str | None = None) -> pd.Series:
    periods = ds.periods()
    if periods is None:
        periods = pd.Series(pd.Timestamp("1970-01-01"), index=ds.raw.index, dtype="datetime64[ns]")
    keys = [periods] + ([ds.cat(group)] if group else [])
    return aggregate_groups(ds, keys, col, agg, weight)


def evaluate_alerts(ds: Dataset, config: dict) -> pd.DataFrame:
    frames = []
    for rule in config.get("alerts", []):
        if not rule.get("enabled", True):
            continue
        col = rule["parameter"]
        group = rule.get("group")
        if rule["basis"] == "Individual records":
            values = ds.num(col)
            dates = ds.time if ds.time is not None else pd.Series(pd.NaT, index=ds.raw.index, dtype="datetime64[ns]")
            groups = ds.cat(group) if group else pd.Series("", index=ds.raw.index)
            basis = "Individual record"
        else:
            agg = aggregated_alert_values(ds, col, rule["aggregation"], rule.get("weight"), group)
            if agg.empty:
                continue
            values = pd.Series(agg.to_numpy(), dtype="float64")
            if group:
                dates = pd.Series(agg.index.get_level_values(0))
                groups = pd.Series(agg.index.get_level_values(1)).astype(str)
            else:
                dates = pd.Series(agg.index)
                groups = pd.Series("", index=values.index)
            basis = f"{ds.frequency if ds.time is not None else 'Filtered'} {rule['aggregation'].lower()}"
        threshold = float(rule["threshold"])
        op = rule["operator"]
        if op == "Below":
            hit = values < threshold
        elif op == "Above":
            hit = values > threshold
        elif op == "At or below":
            hit = values <= threshold
        else:
            hit = values >= threshold
        hit = hit.fillna(False).astype(bool)
        if not hit.any():
            continue
        idx = hit[hit].index
        n = len(idx)
        date_values = pd.Series(dates).loc[idx]
        if ds.time is None:
            date_text = [""] * n
        elif rule["basis"] == "Individual records":
            has_clock = bool((ds.time.dropna() != ds.time.dropna().dt.normalize()).any())
            date_text = date_values.dt.strftime("%Y-%m-%d %H:%M" if has_clock else "%Y-%m-%d").fillna("").tolist()
        else:
            date_text = date_values.dt.strftime("%Y-%m-%d").fillna("").tolist()
        group_values = pd.Series(groups).loc[idx].astype(str).tolist()
        if group:
            group_values = [f"{label(group)}: {g}" for g in group_values]
        symbols = {"Below": "<", "Above": ">", "At or below": "≤", "At or above": "≥"}
        frames.append(pd.DataFrame({
            "Severity": [rule["severity"]] * n,
            "Date": date_text,
            "Parameter": [label(col)] * n,
            "Group": group_values,
            "Value": values.loc[idx].astype(float).tolist(),
            "Condition": [f"{symbols[op]} {fmt(threshold)}"] * n,
            "Limit": [threshold] * n,
            "Basis": [basis] * n,
            "Message": [rule.get("message") or f"{label(col)} {op.lower()} {fmt(threshold)}"] * n,
        }))
    if not frames:
        return pd.DataFrame(columns=ALERT_COLUMNS)
    out = pd.concat(frames, ignore_index=True)
    out["_rank"] = out["Severity"].map({s: i for i, s in enumerate(SEVERITIES)})
    out = out.sort_values(["_rank", "Date"], ascending=[True, False], kind="stable").drop(columns="_rank")
    return out.reset_index(drop=True)


def alert_rule_summary(ds: Dataset, config: dict) -> pd.DataFrame:
    """Show the evaluation result of every rule, including rules that did not trigger."""
    rows = []
    symbols = {"Below": "<", "Above": ">", "At or below": "≤", "At or above": "≥"}
    for rule in config.get("alerts", []):
        col = rule["parameter"]
        basis = rule["basis"]
        if basis == "Aggregated periods":
            values = aggregated_alert_values(ds, col, rule["aggregation"], rule.get("weight"), rule.get("group"))
            checked = int(values.notna().sum())
            basis_text = f"{ds.frequency if ds.time is not None else 'Filtered'} {rule['aggregation'].lower()}"
        else:
            checked = int(ds.num(col).notna().sum())
            basis_text = "Individual records"
        if not rule.get("enabled", True):
            triggered, status, checked = 0, "Disabled", 0
        else:
            triggered = len(evaluate_alerts(ds, {"alerts": [rule]}))
            status = "Triggered" if triggered else ("Not triggered" if checked else "No values to check")
        rows.append({
            "Parameter": label(col),
            "Condition": f"{symbols[rule['operator']]} {fmt(rule['threshold'])}",
            "Severity": rule["severity"],
            "Basis": basis_text,
            "Checked": checked,
            "Triggered": triggered,
            "Status": status,
        })
    return pd.DataFrame(rows, columns=["Parameter", "Condition", "Basis", "Severity", "Checked", "Triggered", "Status"])


def make_kpi(config: dict, col: str) -> dict:
    agg = default_aggregation(col)
    return {
        "id": next_id(config),
        "parameter": col,
        "label": label(col),
        "aggregation": agg,
        "weight": None,
        "unit": infer_unit(col),
        "direction": "Neutral",
        "show_target": True,
    }


def make_chart(config: dict, params: list[str], kind: str = "Line", axis: str = "Time",
               group: str | None = None, title: str = "") -> dict:
    agg = default_aggregation(params[0]) if params else "Mean"
    return {
        "id": next_id(config),
        "title": title,
        "type": kind,
        "parameters": list(params),
        "axis": axis,
        "group": group,
        "x": None,
        "aggregation": agg,
        "weight": None,
        "trend": "None",
        "window": 7,
        "show_target": True,
        "secondary": [],
        "wide": False,
    }


def set_chart_columns(config: dict, ch: dict, field: str, value, available=None) -> None:
    """Change the columns of one chart while preserving its type and layout."""
    if field in ("x", "group"):
        if ch.get(field) == value:
            return
        if field == "x" and value in ch["parameters"]:
            previous = ch.get("x")
            if previous is not None and previous not in ch["parameters"]:
                ch["parameters"] = [previous if p == value else p for p in ch["parameters"]]
                _update_chart_aggregation(config, ch)
            else:
                ch["parameters"] = [p for p in ch["parameters"] if p != value]
                if ch["parameters"]:
                    _update_chart_aggregation(config, ch)
        ch[field] = value
        return

    values = list(dict.fromkeys(value))
    previous = list(ch.get(field, []))
    if values == previous:
        return
    previous_primary = ch["parameters"][0] if ch["parameters"] else None
    ch[field] = values

    if ch["type"] == "Combination":
        other_field = "secondary" if field == "parameters" else "parameters"
        other = list(ch.get(other_field, []))
        removed = [p for p in previous if p not in values and p not in other]
        updated = []
        for p in other:
            if p in values:
                if removed:
                    updated.append(removed.pop(0))
            else:
                updated.append(p)
        ch[other_field] = list(dict.fromkeys(updated))
    elif ch["type"] == "Scatter" and field == "parameters" and ch.get("x") in values:
        removed = [p for p in previous if p not in values]
        if removed:
            ch["x"] = removed[0]
        else:
            candidates = list(config["parameters"]) + list(available or [])
            alternative = next((p for p in candidates if p not in values and p != config.get("date")), None)
            if alternative is not None:
                ch["x"] = alternative
            else:
                old_x = ch["x"]
                alternative = next((p for p in previous if p in values and p != old_x), None)
                if alternative is None:
                    alternative = next((p for p in values if p != old_x), None)
                ch["x"] = alternative
                if alternative is not None:
                    ch["parameters"] = [p for p in values if p != alternative]

    if ch["parameters"] and ch["parameters"][0] != previous_primary:
        _update_chart_aggregation(config, ch)

    if ch.get("title") == "Ore blend composition" and ch["type"] == "Stacked area":
        if not all(re.match(r"^ore[\s_]*\d+$", p.strip().lower()) for p in ch["parameters"]):
            ch["title"] = ""


def _update_chart_aggregation(config: dict, ch: dict) -> None:
    p = ch["parameters"][0]
    for k in config["kpis"]:
        if k["parameter"] == p:
            ch["aggregation"], ch["weight"] = k["aggregation"], k.get("weight")
            return
    for other in config["charts"]:
        if other.get("id") != ch.get("id") and p in other["parameters"]:
            ch["aggregation"], ch["weight"] = other["aggregation"], other.get("weight")
            return
    ch["aggregation"], ch["weight"] = default_aggregation(p), None


def next_id(config: dict) -> int:
    config["next_id"] = int(config.get("next_id", 0)) + 1
    return config["next_id"]


RECORD_COUNT = "Record count"

TITLE_DOMAINS = [
    ("Mining and processing", {"ore", "ore1", "ore2", "ore3", "ore4", "mining", "mine", "mined", "gold",
                               "copper", "crushed", "milled", "tonnes", "tons", "tph", "sag", "drilled",
                               "mineral", "geomet", "tailings", "throughput"}),
    ("Healthcare", {"patient", "patients", "diagnosis", "hospital", "clinical", "treatment",
                    "admission", "admissions", "disease", "medical", "doctor"}),
    ("Education", {"student", "students", "gradebook", "school", "course", "courses", "exam",
                   "teacher", "attendance", "gpa", "classroom"}),
    ("Workforce", {"employee", "employees", "salary", "salaries", "hiring", "hires", "headcount",
                   "turnover", "recruitment", "workforce", "payroll"}),
    ("Sales and revenue", {"sales", "revenue", "orders", "order", "purchase", "purchases",
                           "customer", "customers", "retail", "store", "stores", "ecommerce"}),
    ("Financial", {"profit", "expense", "expenses", "income", "invoice", "invoices", "balance",
                   "budget", "cash", "payment", "payments", "assets", "liabilities", "finance", "financial"}),
    ("Marketing", {"clicks", "impressions", "campaign", "campaigns", "leads", "conversions",
                   "visitors", "traffic", "ctr", "subscribers"}),
    ("Inventory and logistics", {"inventory", "stock", "warehouse", "shipment", "shipments",
                                 "delivery", "deliveries", "supplier", "suppliers", "sku", "logistics"}),
    ("Manufacturing", {"manufacturing", "defects", "machine", "machines", "assembly", "factory",
                       "production", "downtime", "rework", "equipment"}),
    ("Agriculture and environment", {"crop", "crops", "rainfall", "harvest", "farm", "soil",
                                     "emissions", "weather", "humidity", "precipitation"}),
    ("Energy", {"electricity", "kwh", "mwh", "solar", "wind", "fuel", "energy", "consumption"}),
]


def _pretty(name) -> str:
    text = re.sub(r"[_\-]+", " ", str(name)).strip()
    text = re.sub(r"\s+", " ", text)
    if text.islower() or text.isupper():
        text = text.lower().capitalize()
    return text


def add_record_count(df: pd.DataFrame, info: dict) -> tuple[pd.DataFrame, dict]:
    """Give categorical or date-only datasets a measurable value by counting records."""
    if info["numbers"] or len(df.columns) == 0:
        return df, info
    name = RECORD_COUNT
    i = 2
    while name in df.columns:
        name = f"{RECORD_COUNT} ({i})"
        i += 1
    out = df.copy(deep=False)
    out[name] = 1.0
    updated = dict(info)
    updated["numbers"] = [name]
    updated["record_count"] = name
    return out, updated


def automatic_title(df: pd.DataFrame, config: dict | None = None, filename: str | None = None) -> str:
    """Infer a descriptive title from the dataset columns, measurements, and file name."""
    config = config or {}
    columns = [c for c in df.columns if c != config.get("_record_count")]
    if config.get("parameters"):
        relevant = list(dict.fromkeys(list(config.get("parameters", [])) + list(config.get("groups", []))))
        relevant = [c for c in relevant if c in df.columns and c != config.get("_record_count")]
    else:
        relevant = columns
    # Include category names because they often identify the subject of the data.
    relevant = list(dict.fromkeys(relevant + [c for c in columns if c not in relevant]))

    stem = ""
    if filename:
        stem = re.split(r"[/\\]", str(filename))[-1]
        stem = re.sub(r"\.(csv|xlsx|xls)$", "", stem, flags=re.I)
        stem = re.sub(r"[_\-]+", " ", stem)
        stem = re.sub(r"\b(19|20)\d{6}\b|\b(19|20)\d{2}[ ]?\d{2}[ ]?\d{2}\b", " ", stem)
        stem = re.sub(r"\s+", " ", stem).strip()

    def scores(names):
        result = []
        for order, (domain, words) in enumerate(TITLE_DOMAINS):
            score = sum(1 for n in names if set(tokens(n)) & words)
            result.append((score, -order, domain))
        return max(result)

    score, _, domain = scores(relevant)
    file_score, _, file_domain = scores([stem]) if stem else (0, 0, "")
    generic = {"", "data", "dataset", "upload", "uploaded", "file", "export", "book", "sheet",
               "sheet1", "untitled", "test", "sample", "download", "output", "final", "new"}
    meaningful_file = stem.lower() not in generic and not stem.replace(" ", "").isdigit()

    if score:
        title = f"{domain} dashboard"
    elif file_score:
        title = f"{_pretty(stem)} dashboard"
    else:
        primary = [c for c in (config.get("parameters") or []) if c != config.get("_record_count")]
        primary = [k["parameter"] for k in config.get("kpis", []) if k["parameter"] != config.get("_record_count")] or primary
        if not primary:
            primary = list(config.get("groups") or []) or [c for c in columns if c != config.get("date")]
        if primary:
            names = [_pretty(c) for c in primary[:2]]
            title = " and ".join(names) + " dashboard"
        elif meaningful_file:
            title = f"{_pretty(stem)} dashboard"
        else:
            title = "Data dashboard"
    title = re.sub(r"\bdashboard dashboard$", "dashboard", title, flags=re.I)
    return title[:120]


def default_config(df: pd.DataFrame, info: dict | None = None, filename: str | None = None) -> dict:
    info = info or inspect_columns(df)
    date = info["default_date"]
    numbers = [c for c in info["numbers"] if c != date]
    # Exclude obvious identifier columns from automatic selections.
    candidates = [c for c in numbers if not (set(tokens(c)) & {"id", "uuid", "index", "year"})] or numbers
    # Keep explicitly named target columns available, but prioritize actual measurements.
    candidates = sorted(candidates, key=lambda c: bool(set(tokens(c)) & {"target", "budget", "planned"}))
    selected = candidates[: min(len(candidates), 400)]
    groups = [c for c in info["categories"] if c != date and 1 < df[c].nunique(dropna=True) <= 100][:6]

    sums = [c for c in candidates if default_aggregation(c) == "Sum"]
    means = [c for c in candidates if default_aggregation(c) != "Sum"]

    def priority(c):
        n = c.lower()
        t = set(tokens(c))
        if t & {"recovery", "grade"}:
            return 0
        if t & {"tph", "throughput", "rate"}:
            return 1
        if t & {"power", "energy", "kwh"}:
            return 2
        return 3

    means_sorted = sorted(means, key=priority)
    kpi_cols = []
    for c in sums[:2] + means_sorted[:2] + sums[2:] + means_sorted[2:]:
        if c not in kpi_cols:
            kpi_cols.append(c)
        if len(kpi_cols) == 4:
            break

    frequency = "Daily"
    if date is not None:
        parsed = parse_dates(df[date]).dropna()
        if not parsed.empty:
            span = (parsed.max() - parsed.min()).days
            if span > 730:
                frequency = "Monthly"
            elif span > 120:
                frequency = "Weekly"

    config = {
        "version": 1,
        "next_id": 0,
        "title": "Data dashboard",
        "title_mode": "Automatic",
        "period_mode": "Latest period",
        "selected_period": None,
        "date": date,
        "date_format": "Auto",
        "frequency": frequency,
        "parameters": selected,
        "groups": groups,
        "columns": 2,
        "kpis": [],
        "charts": [],
        "targets": [],
        "alerts": [],
        "filters": {"range": "All data", "start": None, "end": None, "groups": {}, "numeric": []},
    }
    for c in kpi_cols:
        k = make_kpi(config, c)
        if set(tokens(c)) & {"recovery", "production", "output", "tonnes", "tons", "tones", "throughput", "tph", "availability"}:
            k["direction"] = "Higher is better"
        elif set(tokens(c)) & {"downtime", "incidents", "defects", "cost", "costs"}:
            k["direction"] = "Lower is better"
        config["kpis"].append(k)

    config["title"] = automatic_title(df, config, filename)
    if not candidates:
        return config

    def add(params, kind, **kwargs):
        if not params:
            return
        ch = make_chart(config, params, kind=kind, axis=kwargs.pop("axis", "Time" if date else "Category"))
        ch.update(kwargs)
        config["charts"].append(ch)

    primary = sums[:1] or candidates[:1]
    if date:
        same_unit = [c for c in sums if infer_unit(c) == infer_unit(primary[0])][:2] if sums else primary
        secondary = [c for c in means_sorted if set(tokens(c)) & {"recovery", "grade", "tph", "throughput"}][:1]
        if secondary and len(same_unit) == 1:
            add(same_unit, "Combination", wide=True, secondary=secondary)
        elif secondary:
            add(same_unit[:1], "Combination", wide=True, secondary=secondary)
        else:
            add(same_unit, "Bar" if sums else "Line", wide=True, title="")
        if groups:
            add(primary, "Horizontal bar", axis="Category", group=groups[0])
        ores = [c for c in candidates if re.match(r"^ore[\s_]*\d+$", c.strip().lower())]
        if len(ores) >= 2:
            add(ores[:8], "Stacked area", title="Ore blend composition", aggregation="Mean")
        used = set(config["charts"][-1]["parameters"] + config["charts"][-1]["secondary"] + ores)
        power = [c for c in candidates if set(tokens(c)) & {"power", "energy", "kwh", "mwh"}]
        if power and len({default_aggregation(c) for c in power}) == 1:
            add(power[:3], "Line", title="")
            used.update(power[:3])
        for c in means_sorted + sums:
            if len(config["charts"]) >= 5:
                break
            if c not in used:
                add([c], "Line", trend="Moving average", window=3 if frequency != "Daily" else 7)
                used.add(c)
        if len(config["charts"]) < 6:
            remaining = [c for c in candidates if c not in used]
            add((remaining or candidates)[:1], "Histogram")
    else:
        if groups:
            add(primary, "Bar", axis="Category", group=groups[0], wide=True)
            if len(groups) > 1:
                add(primary, "Donut", axis="Category", group=groups[1])
        else:
            # Compare several parameters only when they share a unit is still ambiguous;
            # distributions are valid for any numeric parameter.
            pass
        for c in candidates[:3]:
            add([c], "Histogram")
        if len(candidates) >= 2:
            add([candidates[1]], "Scatter", x=candidates[0])
    config["title"] = automatic_title(df, config, filename)
    return config


def referenced_columns(config: dict) -> set[str]:
    refs = set()
    if config.get("date"):
        refs.add(config["date"])
    refs.update(config.get("parameters", []))
    refs.update(config.get("groups", []))
    for k in config.get("kpis", []):
        refs.update(x for x in (k.get("parameter"), k.get("weight")) if x is not None)
    for c in config.get("charts", []):
        refs.update(c.get("parameters", []))
        refs.update(c.get("secondary", []))
        refs.update(x for x in (c.get("group"), c.get("x"), c.get("weight")) if x is not None)
    for t in config.get("targets", []):
        refs.update(x for x in (t.get("parameter"), t.get("column") if t.get("source") == "Data column" else None) if x is not None)
    for a in config.get("alerts", []):
        refs.update(x for x in (a.get("parameter"), a.get("group"), a.get("weight")) if x is not None)
    refs.update(config.get("filters", {}).get("groups", {}).keys())
    refs.update(r.get("parameter") for r in config.get("filters", {}).get("numeric", []))
    refs.discard(None)
    return refs


def validate_config(payload, df: pd.DataFrame) -> dict:
    """Validate an imported dashboard configuration against the current dataset."""
    if isinstance(payload, (bytes, str)):
        if len(payload) > 1_000_000:
            raise ValueError("The configuration file is too large.")
        try:
            payload = json.loads(payload)
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValueError("The configuration file is not valid JSON.") from exc
    if not isinstance(payload, dict) or payload.get("version") != 1:
        raise ValueError("This file is not a supported DANALYTICA dashboard configuration.")
    c = copy.deepcopy(payload)
    columns = set(df.columns)
    adapt = isinstance(c.get("selection"), dict)

    def require(condition, message):
        if not condition:
            raise ValueError(message)

    def col(value, optional=False):
        if value is None and optional:
            return
        require(isinstance(value, str) and (adapt or value in columns), f"Column {value!r} is not available in the current dataset.")

    def choice(value, options, field):
        require(value in options, f"Invalid value for {field}.")

    def text(value, field, limit=200):
        require(isinstance(value, str) and len(value) <= limit, f"Invalid value for {field}.")

    def number(value, field, optional=False):
        if optional and value is None:
            return
        require(isinstance(value, (int, float)) and finite(value), f"Invalid number for {field}.")

    def items(field, limit):
        value = c.get(field)
        require(isinstance(value, list) and len(value) <= limit, f"Invalid or oversized list: {field}.")
        return value

    def collist(value, field, limit=400):
        require(isinstance(value, list) and len(value) <= limit, f"Invalid list: {field}.")
        for v in value:
            col(v)
        require(len(set(value)) == len(value), f"Duplicate columns in {field}.")

    text(c.get("title"), "title", 120)
    if "title_mode" not in c:
        legacy = c["title"].strip()
        c["title_mode"] = "Automatic" if legacy in ("", "Operations performance dashboard") else "Custom"
    choice(c["title_mode"], ["Automatic", "Custom"], "title mode")
    if c["title_mode"] == "Custom" and not c["title"].strip():
        c["title_mode"] = "Automatic"

    c.setdefault("period_mode", "Latest period")
    c.setdefault("selected_period", None)
    choice(c["period_mode"], PERIOD_MODES, "reporting period")
    if c["selected_period"] is not None:
        try:
            dt.date.fromisoformat(c["selected_period"])
        except (TypeError, ValueError) as exc:
            raise ValueError("Invalid selected reporting period.") from exc
    if c["period_mode"] == "Selected period" and c["selected_period"] is None:
        raise ValueError("Select a reporting period.")
    col(c.get("date"), optional=True)
    choice(c.get("date_format"), DATE_FORMATS, "date format")
    choice(c.get("frequency"), FREQUENCIES, "frequency")
    choice(c.get("columns"), [1, 2, 3], "chart columns")
    collist(c.get("parameters"), "parameters")
    collist(c.get("groups"), "groups")

    ids = set()

    def item_id(item):
        require(isinstance(item, dict), "Invalid dashboard item.")
        i = item.get("id")
        require(isinstance(i, int) and not isinstance(i, bool) and i > 0 and i not in ids, "Invalid or duplicate item identifier.")
        ids.add(i)

    def metric(item):
        choice(item.get("aggregation"), AGGREGATIONS, "aggregation")
        col(item.get("weight"), optional=True)

    for k in items("kpis", MAX_KPIS):
        item_id(k)
        col(k.get("parameter"))
        metric(k)
        text(k.get("label"), "KPI label", 120)
        text(k.get("unit"), "KPI unit", 30)
        choice(k.get("direction"), DIRECTIONS, "KPI direction")
        require(isinstance(k.get("show_target"), bool), "Invalid KPI target setting.")
    for ch in items("charts", MAX_CHARTS):
        item_id(ch)
        text(ch.get("title"), "chart title", 120)
        choice(ch.get("type"), CHART_TYPES, "chart type")
        collist(ch.get("parameters"), "chart parameters", 12)
        collist(ch.get("secondary"), "secondary parameters", 6)
        choice(ch.get("axis"), ["Time", "Category"], "chart axis")
        col(ch.get("group"), optional=True)
        col(ch.get("x"), optional=True)
        metric(ch)
        choice(ch.get("trend"), TRENDS, "trend")
        require(isinstance(ch.get("window"), int) and 2 <= ch["window"] <= 365, "Invalid moving average window.")
        require(isinstance(ch.get("show_target"), bool) and isinstance(ch.get("wide"), bool), "Invalid chart display setting.")
    target_params = set()
    for t in items("targets", MAX_RULES):
        item_id(t)
        col(t.get("parameter"))
        require(t["parameter"] not in target_params, "Only one target can be defined per parameter.")
        target_params.add(t["parameter"])
        choice(t.get("source"), TARGET_SOURCES, "target source")
        choice(t.get("basis"), TARGET_BASES, "target basis")
        number(t.get("value"), "target value")
        col(t.get("column"), optional=t["source"] != "Data column")
    for a in items("alerts", MAX_RULES):
        item_id(a)
        col(a.get("parameter"))
        choice(a.get("operator"), OPERATORS, "alert condition")
        number(a.get("threshold"), "alert threshold")
        choice(a.get("severity"), SEVERITIES, "alert severity")
        choice(a.get("basis"), ALERT_BASES, "alert basis")
        metric(a)
        col(a.get("group"), optional=True)
        text(a.get("message"), "alert message", 200)
        require(isinstance(a.get("enabled"), bool), "Invalid alert enabled setting.")

    f = c.get("filters")
    require(isinstance(f, dict), "Invalid filters.")
    choice(f.get("range"), RANGE_OPTIONS, "date range")
    for key in ("start", "end"):
        if f.get(key) is not None:
            try:
                dt.date.fromisoformat(f[key])
            except (TypeError, ValueError) as exc:
                raise ValueError("Invalid filter date.") from exc
    require(isinstance(f.get("groups"), dict), "Invalid group filters.")
    for g, values in f["groups"].items():
        col(g)
        require(isinstance(values, list) and all(isinstance(v, str) for v in values), "Invalid group filter values.")
    require(isinstance(f.get("numeric"), list) and len(f["numeric"]) <= 10, "Invalid numeric filters.")
    for r in f["numeric"]:
        item_id(r)
        col(r.get("parameter"))
        number(r.get("min"), "minimum filter", optional=True)
        number(r.get("max"), "maximum filter", optional=True)

    # Earlier configurations may contain a dashboard-wide selection.
    # Restore their underlying chart layout; each chart now has its own dropdown.
    c.pop("selection", None)

    c["next_id"] = max(ids or {0})
    if adapt:
        c, _ = reconcile_config(c, df)
    return c


def reconcile_config(config: dict, df: pd.DataFrame) -> tuple[dict, bool]:
    """Remove references to columns deleted during data cleaning."""
    missing = referenced_columns(config) - set(df.columns)
    if not missing:
        return config, False
    c = copy.deepcopy(config)
    available = set(df.columns)
    if c["date"] not in available:
        c["date"] = None
    c["parameters"] = [p for p in c["parameters"] if p in available]
    c["groups"] = [g for g in c["groups"] if g in available]
    c["kpis"] = [k for k in c["kpis"] if k["parameter"] in available]
    for k in c["kpis"]:
        if k.get("weight") not in available:
            k["weight"] = None
    for ch in c["charts"]:
        ch["parameters"] = [p for p in ch["parameters"] if p in available]
        ch["secondary"] = [p for p in ch["secondary"] if p in available]
        for field in ("group", "x", "weight"):
            if ch.get(field) not in available:
                ch[field] = None
    c["targets"] = [
        t for t in c["targets"]
        if t["parameter"] in available and (t["source"] != "Data column" or t.get("column") in available)
    ]
    c["alerts"] = [a for a in c["alerts"] if a["parameter"] in available]
    for a in c["alerts"]:
        for field in ("group", "weight"):
            if a.get(field) not in available:
                a[field] = None
    c["filters"]["groups"] = {g: v for g, v in c["filters"]["groups"].items() if g in available}
    c["filters"]["numeric"] = [r for r in c["filters"]["numeric"] if r["parameter"] in available]
    return c, True


def summary_table(ds: Dataset, config: dict, start=None, end=None) -> pd.DataFrame:
    """One row per period, with each mapped parameter aggregated appropriately."""
    params = config["parameters"]
    if ds.time is None:
        rows = []
        for p in params:
            agg = _parameter_aggregation(config, p)
            weight = _parameter_weight(config, p)
            rows.append({"Parameter": label(p), "Aggregation": agg, "Value": aggregate_value(ds, p, agg, weight)})
        return pd.DataFrame(rows, columns=["Parameter", "Aggregation", "Value"])
    periods = ds.periods()
    valid = periods.dropna()
    if valid.empty:
        return pd.DataFrame(columns=["Period", "Records"])
    freq = {"Daily": "D", "Weekly": "W-MON", "Monthly": "MS"}[ds.frequency]
    index = pd.date_range(valid.min(), valid.max(), freq=freq)
    out = pd.DataFrame(index=index)
    out.index.name = "Period"
    out["Records"] = periods.value_counts().reindex(index, fill_value=0).astype(int)
    for p in params:
        agg = _parameter_aggregation(config, p)
        weight = _parameter_weight(config, p)
        name = f"{label(p)} ({agg})"
        while name in out.columns:
            name += " "
        out[name] = aggregate_groups(ds, [periods], p, agg, weight).reindex(index)
        target = find_target(config, p)
        if target is not None:
            ts = target_series(ds, target, agg, weight, start, end)
            if ts is not None:
                tname = f"{label(p)} target"
                while tname in out.columns:
                    tname += " "
                out[tname] = ts.reindex(index)
    out = out.reset_index()
    out["Period"] = out["Period"].dt.strftime("%Y-%m-%d")
    return out


def _parameter_aggregation(config: dict, p: str) -> str:
    for k in config["kpis"]:
        if k["parameter"] == p:
            return k["aggregation"]
    for ch in config["charts"]:
        if p in ch["parameters"]:
            return ch["aggregation"]
    return default_aggregation(p)


def _parameter_weight(config: dict, p: str):
    for k in config["kpis"]:
        if k["parameter"] == p:
            return k.get("weight")
    for ch in config["charts"]:
        if p in ch["parameters"]:
            return ch.get("weight")
    return None


def period_values(ds: Dataset, col: str, agg: str, weight: str | None = None,
                  group: str | None = None, category: str | None = None) -> pd.Series:
    """Values used by distributions: one per observed period, or one per undated record."""
    if ds.time is None:
        values = ds.num(col)
        if group is not None and category is not None:
            values = values[ds.cat(group) == category]
        return values.dropna()
    periods = ds.periods()
    mask = periods.notna()
    if group is not None and category is not None:
        mask &= ds.cat(group) == category
    sub = ds if bool(mask.all()) else ds.subset(mask)
    return aggregate_groups(sub, [sub.periods()], col, agg, weight).dropna()


def statistics_table(ds: Dataset, config: dict) -> pd.DataFrame:
    rows = []
    for p in config["parameters"]:
        agg = _parameter_aggregation(config, p)
        weight = _parameter_weight(config, p)
        values = period_values(ds, p, agg, weight)
        rows.append({
            "Parameter": label(p),
            "Aggregation": agg if ds.time is not None else "Individual records",
            "Periods" if ds.time is not None else "Values": int(len(values)),
            "Mean": float(values.mean()) if len(values) else np.nan,
            "Median": float(values.median()) if len(values) else np.nan,
            "Std. deviation": float(values.std()) if len(values) > 1 else np.nan,
            "Min": float(values.min()) if len(values) else np.nan,
            "Max": float(values.max()) if len(values) else np.nan,
        })
    return pd.DataFrame(rows, columns=[
        "Parameter", "Aggregation", "Periods" if ds.time is not None else "Values",
        "Mean", "Median", "Std. deviation", "Min", "Max",
    ])


def breakdown_table(ds: Dataset, config: dict, group: str, params: list[str],
                    agg_choice: str = "Automatic") -> pd.DataFrame:
    cats = ds.cat(group)
    table = pd.DataFrame({"Records": cats.value_counts()})
    for p in params:
        agg = _parameter_aggregation(config, p) if agg_choice == "Automatic" else agg_choice
        weight = _parameter_weight(config, p) if agg_choice == "Automatic" else None
        name = f"{label(p)} ({agg})"
        while name in table.columns:
            name += " "
        table[name] = aggregate_groups(ds, [cats], p, agg, weight)
    table = table.reset_index()
    table.columns = [label(group)] + list(table.columns[1:])
    return table


def source_records(ds: Dataset, config: dict) -> pd.DataFrame:
    derived = config.get("_record_count")
    if derived and derived in ds.raw.columns:
        return ds.raw.drop(columns=[derived])
    return ds.raw
