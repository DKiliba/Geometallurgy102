"""Non-destructive selection of the columns displayed on the general dashboard."""

from __future__ import annotations

import copy

import numpy as np
import pandas as pd

from ui.general_dashboard_data import (
    CHART_TYPES, MAX_CHARTS, MAX_KPIS, Dataset, _parameter_aggregation, _parameter_weight,
    infer_unit, label, reporting_scope,
)


def column_types(df: pd.DataFrame, info: dict, config: dict) -> dict[str, str]:
    result = {}
    numbers = set(info["numbers"]) | set(config.get("parameters", []))
    for c in df.columns:
        if c == config.get("date"):
            continue
        result[c] = "numeric" if c in numbers else "category"
    return result


def initial_columns(config: dict) -> list[str]:
    """Columns currently represented on the overview, in display order."""
    cols = [k["parameter"] for k in config["kpis"]]
    for ch in config["charts"]:
        cols.extend(ch["parameters"])
        cols.extend(ch.get("secondary", []))
        if ch.get("type") == "Scatter" and ch.get("x"):
            cols.append(ch["x"])
    return [c for c in dict.fromkeys(cols) if c != config.get("date")]


def get_selection(config: dict) -> dict:
    s = config.get("selection")
    if not s:
        return {"mode": "Automatic", "columns": [], "categories": [], "kpis": None, "charts": {}}
    return s


def ensure_selection(config: dict) -> dict:
    if not config.get("selection"):
        config["selection"] = {
            "mode": "Automatic", "columns": [], "categories": [], "kpis": None, "charts": {},
        }
    return config["selection"]


def selection_columns(s: dict) -> list[str]:
    cols = list(s.get("columns", [])) if s.get("mode") == "Custom" else []
    cols.extend(s.get("kpis") or [])
    for ch in s.get("charts", {}).values():
        cols.extend(ch.get("columns") or [])
        if ch.get("group") is not None:
            cols.append(ch["group"])
    return list(dict.fromkeys(cols))


def update_categories(config: dict, types: dict[str, str]) -> None:
    s = config.get("selection")
    if s:
        s["categories"] = [c for c in selection_columns(s) if types.get(c) == "category"]


def _limited(columns: list[str], categories: set[str], limit: int) -> list[str]:
    """Keep the selected order while reserving room for selected categories."""
    if limit <= 0:
        return []
    if len(columns) <= limit:
        return list(columns)
    cats = [c for c in columns if c in categories]
    nums = [c for c in columns if c not in categories]
    n_cats = min(len(cats), max(limit - len(nums), min(len(cats), limit // 3)))
    chosen = set(cats[:n_cats]) | set(nums[:limit - n_cats])
    return [c for c in columns if c in chosen]


def _kpi(config: dict, c: str, categories: set[str], i: int) -> dict:
    if c in categories:
        return {
            "id": i, "parameter": c, "label": label(c), "aggregation": "Most frequent",
            "weight": None, "unit": "", "direction": "Neutral", "show_target": False,
            "categorical": True,
        }
    existing = next((k for k in config["kpis"] if k["parameter"] == c), None)
    if existing is not None:
        k = copy.deepcopy(existing)
        k["id"] = i
        return k
    return {
        "id": i, "parameter": c, "label": label(c),
        "aggregation": _parameter_aggregation(config, c),
        "weight": _parameter_weight(config, c), "unit": infer_unit(c),
        "direction": "Neutral", "show_target": True,
    }


def _chart(config: dict, params: list[str], kind: str, axis: str = "Time",
           group: str | None = None) -> dict:
    p = params[0] if params else None
    return {
        "id": 0, "title": "", "type": kind, "parameters": list(params), "axis": axis,
        "group": group, "x": None,
        "aggregation": _parameter_aggregation(config, p) if p is not None else "Mean",
        "weight": _parameter_weight(config, p) if p is not None else None,
        "trend": "None", "window": 3, "show_target": True, "secondary": [], "wide": False,
    }


def _count_chart(config: dict, group: str, kind: str = "Horizontal bar") -> dict:
    ch = _chart(config, [group], kind, axis="Category", group=group)
    ch.update(count_category=True, aggregation="Count", weight=None, show_target=False)
    return ch


def _apply_chart_override(config: dict, ch: dict, override: dict, categories: set[str]) -> dict:
    ch = copy.deepcopy(ch)
    cols = override.get("columns")
    if cols is not None:
        nums = [c for c in cols if c not in categories]
        cats = [c for c in cols if c in categories]
        key = ch.get("selection_key")
        if not nums and cats:
            kind = override.get("type") or "Horizontal bar"
            ch = _count_chart(config, cats[0], kind if kind in ("Horizontal bar", "Bar", "Donut", "Pie") else "Horizontal bar")
        else:
            previous = ch
            kind = override.get("type") or (previous["type"] if not previous.get("count_category") else
                                            ("Line" if config.get("date") else "Bar"))
            axis = previous.get("axis", "Time") if not previous.get("count_category") else (
                "Time" if config.get("date") else "Category")
            group = previous.get("group") if not previous.get("count_category") else None
            if cats:
                group = cats[0]
                axis = "Category"
            if not config.get("date"):
                axis = "Category"
            ch = _chart(config, nums, kind, axis=axis, group=group)
            ch["wide"] = previous.get("wide", False)
            if kind == "Scatter" and nums:
                ch["x"] = nums[0] if len(nums) > 1 else next(
                    (p for p in config["parameters"] if p != nums[0]), nums[0])
                if len(nums) > 1:
                    ch["parameters"] = nums[1:]
                    ch["aggregation"] = _parameter_aggregation(config, nums[1])
                    ch["weight"] = _parameter_weight(config, nums[1])
        ch["selection_key"] = key
    elif override.get("type"):
        ch["type"] = override["type"]
        if ch["type"] == "Scatter" and not ch.get("x") and ch["parameters"]:
            ch["x"] = next((p for p in config["parameters"] if p not in ch["parameters"]), ch["parameters"][0])
    if "group" in override and override["group"] is not None:
        ch["group"] = override["group"]
        if override.get("axis"):
            ch["axis"] = override["axis"]
    elif override.get("clear_group"):
        ch["group"] = None
    if override.get("axis") and not ch.get("count_category"):
        ch["axis"] = override["axis"]
    if ch.get("count_category"):
        if not ch.get("group"):
            original = [c for c in (cols or []) if c in categories]
            ch["group"] = original[0] if original else (ch["parameters"][0] if ch["parameters"] else None)
        ch["parameters"] = [ch["group"]] if ch.get("group") is not None else []
    if cols is not None:
        cats = [c for c in cols if c in categories]
        if len(cats) > 1 and not override.get("clear_group"):
            explicit = override.get("group")
            if explicit is None or explicit in cats:
                combined = list(cats)
                if explicit is not None:
                    combined = [explicit] + [c for c in cats if c != explicit]
                ch["group"] = combined[0]
                ch["combined_groups"] = combined
                if ch.get("count_category"):
                    ch["parameters"] = [combined[0]]
    return ch


def display_config(config: dict) -> dict:
    """Return the configuration used for rendering and exporting the dashboard."""
    s = config.get("selection")
    if not s:
        return config
    custom = s.get("mode") == "Custom"
    if not custom and s.get("kpis") is None and not s.get("charts"):
        return config

    out = dict(config)
    categories = set(s.get("categories", []))
    overrides = s.get("charts", {})
    charts = []

    if custom:
        selected = [c for c in s["columns"] if c != config.get("date")]
        nums = [c for c in selected if c not in categories]
        cats = [c for c in selected if c in categories]
        out["parameters"] = nums
        out["groups"] = cats
        out["_custom_selection"] = selected

        kpis = []
        for c in selected:
            existing = [k for k in config["kpis"] if k["parameter"] == c] if c not in categories else []
            if existing:
                kpis.extend(copy.deepcopy(existing))
            else:
                kpis.append(_kpi(config, c, categories, len(kpis) + 1))
        if len(kpis) > MAX_KPIS:
            limited = _limited(selected, categories, MAX_KPIS)
            kpis = [k for k in kpis if k["parameter"] in limited][:MAX_KPIS]
        out["kpis"] = kpis

        extras = [key for key in overrides if key.startswith("extra:")]
        limit = max(0, MAX_CHARTS - len(extras))
        for c in _limited(selected, categories, limit):
            if c in categories:
                if nums:
                    ch = _chart(config, [nums[0]], "Horizontal bar", axis="Category", group=c)
                else:
                    ch = _count_chart(config, c)
            elif config.get("date"):
                kind = "Bar" if _parameter_aggregation(config, c) == "Sum" else "Line"
                ch = _chart(config, [c], kind, axis="Time")
            elif cats:
                ch = _chart(config, [c], "Bar", axis="Category", group=cats[0])
            else:
                ch = _chart(config, [c], "Histogram", axis="Category")
            ch["selection_key"] = "column:" + c
            charts.append(ch)

        order = {c: i for i, c in enumerate(selected)}
        out["alerts"] = sorted(
            [a for a in config["alerts"] if a["parameter"] in order and a["parameter"] not in categories],
            key=lambda a: order[a["parameter"]],
        )
        out["_hidden_alerts"] = len(config["alerts"]) - len(out["alerts"])
    else:
        charts = copy.deepcopy(config["charts"])
        for ch in charts:
            ch["selection_key"] = f"chart:{ch['id']}"

    for key, override in overrides.items():
        if key.startswith("extra:"):
            ch = _chart(config, [], "Line" if config.get("date") else "Bar",
                        axis="Time" if config.get("date") else "Category")
            ch["selection_key"] = key
            charts.append(ch)

    result_charts = []
    for i, ch in enumerate(charts):
        key = ch["selection_key"]
        if key in overrides:
            ch = _apply_chart_override(config, ch, overrides[key], categories)
        ch["id"] = i + 1 if custom or key.startswith("extra:") else ch["id"]
        result_charts.append(ch)

    # Keep rendering identifiers unique when an automatic dashboard has additional charts.
    used = set()
    next_value = max([ch["id"] for ch in result_charts] or [0]) + 1
    for ch in result_charts:
        if ch["id"] in used:
            ch["id"] = next_value
            next_value += 1
        used.add(ch["id"])
    out["charts"] = result_charts

    if s.get("kpis") is not None:
        out["kpis"] = [_kpi(config, c, categories, i + 1) for i, c in enumerate(s["kpis"][:MAX_KPIS])]

    if custom:
        visible = list(out["_custom_selection"])
        visible.extend(k["parameter"] for k in out["kpis"])
        for ch in out["charts"]:
            if ch.get("selection_key") in overrides:
                visible.extend(ch["parameters"])
                visible.extend(ch.get("secondary", []))
                visible.extend(c for c in (ch.get("x"), ch.get("group")) if c is not None)
                visible.extend(overrides[ch["selection_key"]].get("columns") or [])
        out["_record_columns"] = list(dict.fromkeys(visible))
        numeric_visible = {c for c in visible if c not in categories}
        out["targets"] = [t for t in config["targets"] if t["parameter"] in numeric_visible]
    return out


def most_frequent(series: pd.Series):
    values = series.dropna()
    if values.empty:
        return None, 0
    counts = values.astype(str).value_counts(sort=False)
    counts = counts.sort_values(ascending=False, kind="stable")
    return str(counts.index[0]), int(counts.iloc[0])


def categorical_kpi(ds: Dataset, config: dict, kpi: dict, start=None, end=None) -> dict:
    from ui.general_dashboard_data import is_partial, period_label

    scope, _, _, chosen = reporting_scope(ds, config, start, end)
    series = scope.raw[kpi["parameter"]]
    value, count = most_frequent(series)
    distinct = int(series.dropna().astype(str).nunique())
    if ds.time is None:
        scope_text = "All filtered records"
    elif chosen is None:
        scope_text = "Entire filtered range"
    else:
        scope_text = period_label(chosen, ds.frequency)
    return {
        "label": kpi.get("label") or label(kpi["parameter"]),
        "parameter": kpi["parameter"], "aggregation": "Most frequent", "unit": "",
        "value": value if value is not None else "—", "target": np.nan, "variance": np.nan,
        "attainment": np.nan, "change": np.nan, "latest": np.nan, "previous": np.nan,
        "comparison": "", "direction": "Neutral", "status": "", "categorical": True,
        "interval": ds.frequency if ds.time is not None else "No date column",
        "scope": scope_text,
        "category_detail": f"{count:,} of {len(scope):,} records · {distinct:,} distinct values",
        "partial": bool(chosen is not None and is_partial(ds, chosen, start, end)),
    }


def category_summary(ds: Dataset, config: dict) -> pd.DataFrame:
    scope, _, _, _ = reporting_scope(ds, config)
    rows = []
    for c in config.get("groups", []):
        series = scope.raw[c]
        value, count = most_frequent(series)
        rows.append({
            "Column": label(c),
            "Distinct values": int(series.dropna().astype(str).nunique()),
            "Most frequent": value if value is not None else "—",
            "Frequency": count,
            "Missing": int(series.isna().sum()),
        })
    return pd.DataFrame(rows, columns=["Column", "Distinct values", "Most frequent", "Frequency", "Missing"])


def category_periods(ds: Dataset, c: str) -> pd.Series:
    frame = pd.DataFrame({"period": ds.periods().to_numpy(), "value": ds.raw[c].to_numpy()})
    frame = frame.dropna(subset=["period", "value"])
    if frame.empty:
        return pd.Series(dtype=object)
    frame["value"] = frame["value"].astype(str)
    counts = frame.groupby(["period", "value"], sort=False).size().reset_index(name="count")
    counts = counts.sort_values("count", ascending=False, kind="stable")
    return counts.drop_duplicates("period").set_index("period")["value"]


def validate_selection(c: dict, col) -> None:
    if "selection" not in c or c["selection"] is None:
        return
    s = c["selection"]
    if not isinstance(s, dict):
        raise ValueError("Invalid dashboard column selection.")
    if s.get("mode") not in ("Automatic", "Custom"):
        raise ValueError("Invalid dashboard column selection mode.")

    def columns(value, name, limit=400):
        if not isinstance(value, list) or len(value) > limit:
            raise ValueError(f"Invalid list for {name}.")
        for v in value:
            col(v)
        if len(set(value)) != len(value):
            raise ValueError(f"Duplicate columns in {name}.")

    columns(s.get("columns"), "selected columns")
    columns(s.get("categories"), "selected categories", 10000)
    if s.get("kpis") is not None:
        columns(s["kpis"], "KPI columns", MAX_KPIS)
    charts = s.get("charts")
    if not isinstance(charts, dict) or len(charts) > 400:
        raise ValueError("Invalid chart column selections.")
    extras = 0
    for key, ch in charts.items():
        if not isinstance(key, str) or not isinstance(ch, dict):
            raise ValueError("Invalid chart column selection.")
        if key.startswith("extra:"):
            extras += 1
        if ch.get("columns") is not None:
            columns(ch["columns"], "chart columns", 12)
        if ch.get("type") is not None and ch["type"] not in CHART_TYPES:
            raise ValueError("Invalid chart type in column selection.")
        col(ch.get("group"), optional=True)
        if ch.get("axis") is not None and ch["axis"] not in ("Time", "Category"):
            raise ValueError("Invalid chart axis in column selection.")
        if "clear_group" in ch and not isinstance(ch["clear_group"], bool):
            raise ValueError("Invalid chart grouping in column selection.")
    if extras > 4:
        raise ValueError("Too many additional charts.")


def reconcile_selection(c: dict, available: set) -> None:
    s = c.get("selection")
    if not s:
        return
    for field in ("columns", "categories"):
        s[field] = [v for v in s.get(field, []) if v in available]
    if s.get("kpis") is not None:
        s["kpis"] = [v for v in s["kpis"] if v in available]
    for key in list(s.get("charts", {})):
        if key.startswith("column:") and key[len("column:"):] not in available:
            del s["charts"][key]
            continue
        ch = s["charts"][key]
        if ch.get("columns") is not None:
            ch["columns"] = [v for v in ch["columns"] if v in available]
        if ch.get("group") is not None and ch["group"] not in available:
            ch.pop("group", None)
