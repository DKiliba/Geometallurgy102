"""Plotly charts and downloadable reports for the general dashboard."""

from __future__ import annotations

import html
import io

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.offline import get_plotlyjs
from plotly.subplots import make_subplots

from ui.general_dashboard_data import (
    PERIOD_NOUNS, Dataset, aggregate_groups, aggregate_value, find_target, finite, fmt, label,
    period_label, period_values, reporting_scope, target_series, time_series,
)

BG = "#0B1626"
CARD = "#101F33"
TEXT = "#E6EDF5"
MUTED = "#A9B9CC"
GRID = "#24364D"
PALETTE = ["#3B9EFF", "#2DD4A7", "#F5B942", "#A78BFA", "#F472B6", "#38D5E8",
           "#FB923C", "#A3E635", "#818CF8", "#F87171", "#C4B5A0", "#94A3B8"]
TARGET_COLOR = "#F5C451"


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def chart_title(ch: dict, ds: Dataset, config: dict | None = None) -> str:
    groups = ch.get("combined_groups") or []
    if len(groups) > 1:
        name = " / ".join(label(g) for g in groups)
        ch = dict(ch, group=name)
        if ch.get("count_category"):
            ch["parameters"] = [name]
    params = ch["parameters"]
    names = ", ".join(label(p) for p in params[:3])
    if len(params) > 3:
        names += f" +{len(params) - 3}"
    kind = ch["type"]
    custom = ch.get("title", "").strip()
    if custom:
        base = custom
    elif ch.get("count_category"):
        base = f"Records by {label(ch['group'])}"
    elif not names:
        return "New chart"
    elif kind in ("Histogram", "Box"):
        base = f"{names} distribution"
    elif kind == "Scatter":
        base = f"{names} vs {label(ch['x'])}" if ch.get("x") else names
    elif kind == "Heatmap":
        base = f"{names} heatmap"
    elif ch["axis"] == "Category" or ds.time is None:
        base = f"{names} by {label(ch['group'])}" if ch.get("group") else names
    else:
        base = names
    if ds.time is None:
        return base
    frequency = ds.frequency.lower()
    if kind in ("Histogram", "Box", "Scatter"):
        return f"{base} — {frequency} values"
    if ch["axis"] == "Time":
        return f"{base} — {frequency}"
    if config is not None:
        _, _, _, chosen = reporting_scope(ds, config)
        scope = period_label(chosen, ds.frequency) if chosen is not None else "entire filtered range"
        return f"{base} — {scope}"
    return f"{base} — {frequency}"


def style(fig: go.Figure, height: int = 350) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor=CARD,
        plot_bgcolor=CARD,
        font=dict(family="Segoe UI, Arial, sans-serif", color=TEXT, size=12),
        margin=dict(l=52, r=24, t=24, b=48),
        legend=dict(orientation="h", yanchor="top", y=-0.18, xanchor="left", x=0,
                    bgcolor="rgba(0,0,0,0)", font=dict(color=TEXT, size=11)),
        hoverlabel=dict(bgcolor="#07101D", bordercolor=GRID, font=dict(color=TEXT)),
        colorway=PALETTE,
        bargap=0.25,
    )
    fig.update_xaxes(gridcolor=GRID, linecolor=GRID, zerolinecolor=GRID,
                     tickfont=dict(color=MUTED), title_font=dict(color=MUTED), automargin=True)
    fig.update_yaxes(gridcolor=GRID, linecolor=GRID, zerolinecolor=GRID,
                     tickfont=dict(color=MUTED), title_font=dict(color=MUTED), automargin=True)
    return fig


def _top_groups(ds: Dataset, group: str, limit: int = 12) -> tuple[list[str], int]:
    counts = ds.cat(group).value_counts()
    return list(counts.index[:limit]), max(0, len(counts) - limit)


def _linear(x_values, y_values):
    x = np.asarray(x_values, dtype=float)
    y = np.asarray(y_values, dtype=float)
    valid = np.isfinite(x) & np.isfinite(y)
    if valid.sum() < 2:
        return None
    xv, yv = x[valid], y[valid]
    if np.ptp(xv) == 0:
        return None
    origin = xv.min()
    coef = np.polyfit(xv - origin, yv, 1)
    return coef[0] * (x - origin) + coef[1]


def _add_trend(fig, ch, x, y, name, color, secondary=False):
    trend = ch.get("trend", "None")
    if trend == "None":
        return
    y = pd.Series(np.asarray(y, dtype=float))
    if trend == "Linear trend":
        xv = pd.to_datetime(pd.Series(x)).astype("int64").to_numpy(dtype=float)
        fitted = _linear(xv, y)
        if fitted is None:
            return
        trace_y = fitted
        suffix = "linear trend"
    elif trend == "Moving average":
        trace_y = y.rolling(int(ch.get("window", 7)), min_periods=1).mean()
        trace_y[y.isna()] = np.nan
        suffix = f"{ch.get('window', 7)}-period moving average"
    elif trend == "Cumulative sum":
        # Cumulative values are plotted as the chart's main series by build_chart.
        return
    else:
        return
    trace = go.Scatter(x=x, y=trace_y, mode="lines", name=f"{name} · {suffix}",
                       line=dict(color=color, width=1.8, dash="dot"), connectgaps=False)
    if secondary:
        fig.add_trace(trace, secondary_y=True)
    else:
        fig.add_trace(trace)


def _combined_chart(ds: Dataset, ch: dict) -> tuple[Dataset, dict]:
    """Group a chart by the combination of all categorical columns selected for it."""
    groups = ch.get("combined_groups") or []
    if len(groups) < 2:
        return ds, ch
    name = " / ".join(label(g) for g in groups)
    while name in ds.raw.columns:
        name += " "
    series = [ds.cat(g) for g in groups]
    combined = series[0].copy()
    for g, values in zip(groups[1:], series[1:]):
        combined = combined + " / " + values
    combined = combined.astype(object)
    # Share the original records; only this chart reads the derived category.
    derived = Dataset(raw=ds.raw, time=ds.time, frequency=ds.frequency, cache=dict(ds.cache))
    derived.cache[("cat", name)] = combined
    chart = dict(ch, group=name)
    if chart.get("count_category"):
        chart["parameters"] = [name]
    return derived, chart


def build_chart(ds: Dataset, config: dict, ch: dict, start=None, end=None):
    """Return (figure, notes). Figure is None when the chart cannot be drawn."""
    ds, ch = _combined_chart(ds, ch)
    kind = ch["type"]
    category_chart = (
        kind in ("Donut", "Pie")
        or (ch["axis"] == "Category" and kind not in ("Histogram", "Box", "Scatter"))
    )
    if ds.time is not None and len(ds) and category_chart:
        scope, scope_start, scope_end, chosen = reporting_scope(ds, config, start, end)
        return _build_chart(scope, config, ch, scope_start, scope_end)
    fig, notes = _build_chart(ds, config, ch, start, end)
    if ds.time is not None and fig is not None and kind in ("Histogram", "Box", "Scatter"):
        notes = [f"Each value represents one {PERIOD_NOUNS[ds.frequency]} in the filtered date range."] + notes
    return fig, notes


def _build_chart(ds: Dataset, config: dict, ch: dict, start=None, end=None):
    notes = []
    params = list(ch["parameters"])
    kind = ch["type"]
    if len(ds) == 0:
        return None, ["No records match the current filters."]
    if not params:
        return None, ["Select at least one parameter for this chart."]
    agg, weight = ch["aggregation"], ch.get("weight")
    group = ch.get("group")
    if ch.get("count_category"):
        counts = ds.cat(group).value_counts()
        if len(counts) > 20 and kind not in ("Donut", "Pie"):
            notes.append(f"Showing 20 of {len(counts):,} categories.")
            counts = counts.iloc[:20]
        if kind in ("Donut", "Pie"):
            if len(counts) > 12:
                counts = pd.concat([counts.iloc[:11], pd.Series({"Other": int(counts.iloc[11:].sum())})])
            fig = go.Figure(go.Pie(labels=counts.index.tolist(), values=counts.to_numpy(),
                                   hole=0.62 if kind == "Donut" else 0))
        elif kind == "Horizontal bar":
            fig = go.Figure(go.Bar(y=counts.index.tolist(), x=counts.to_numpy(), orientation="h",
                                   marker_color=PALETTE[0], name="Records"))
            fig.update_yaxes(autorange="reversed", type="category", title_text=label(group))
            fig.update_xaxes(title_text="Records")
        else:
            fig = go.Figure(go.Bar(x=counts.index.tolist(), y=counts.to_numpy(),
                                   marker_color=PALETTE[0], name="Records"))
            fig.update_xaxes(type="category", title_text=label(group))
            fig.update_yaxes(title_text="Records")
        return style(fig), notes
    if agg == "Weighted mean" and weight is None and (ds.time is not None or kind not in ("Scatter", "Histogram", "Box")):
        return None, ["Select a weight column for the weighted mean."]

    if kind == "Histogram":
        fig = go.Figure()
        if group:
            p = params[0]
            groups, omitted = _top_groups(ds, group)
            if len(params) > 1:
                notes.append(f"Grouped histogram shows {label(p)}.")
            if omitted:
                notes.append(f"Showing the 12 groups with the most records; {omitted} other groups are omitted.")
            cats = ds.cat(group)
            for i, g in enumerate(groups):
                vals = period_values(ds, p, agg, weight, group, g)
                fig.add_trace(go.Histogram(x=vals, name=g, opacity=0.65, marker_color=PALETTE[i % len(PALETTE)]))
            fig.update_layout(barmode="overlay")
        else:
            for i, p in enumerate(params):
                fig.add_trace(go.Histogram(x=period_values(ds, p, agg, weight), name=label(p), opacity=0.7,
                                           marker_color=PALETTE[i % len(PALETTE)]))
            fig.update_layout(barmode="overlay")
        if not any(len(t.x) for t in fig.data):
            return None, ["The selected parameters have no numeric values."]
        fig.update_xaxes(title_text=label(params[0]) if len(params) == 1 or group else "Value")
        fig.update_yaxes(title_text=f"{PERIOD_NOUNS[ds.frequency].capitalize()}s" if ds.time is not None else "Records")
        return style(fig), notes

    if kind == "Box":
        fig = go.Figure()
        if group:
            p = params[0]
            groups, omitted = _top_groups(ds, group)
            cats = ds.cat(group)
            if len(params) > 1:
                notes.append(f"Grouped box plot shows {label(p)}.")
            if omitted:
                notes.append(f"Showing the 12 groups with the most records; {omitted} other groups are omitted.")
            for i, g in enumerate(groups):
                vals = period_values(ds, p, agg, weight, group, g)
                fig.add_trace(_box(vals, g, i))
        else:
            for i, p in enumerate(params):
                fig.add_trace(_box(period_values(ds, p, agg, weight), label(p), i))
        if not fig.data or all(t.y is None or len(t.y) == 0 for t in fig.data):
            return None, ["The selected parameters have no numeric values."]
        if len(ds) > 5000:
            notes.append("Outlier markers are hidden for large selections; quartiles use all filtered values.")
        return style(fig), notes

    if kind == "Scatter":
        xcol = ch.get("x")
        if xcol is None:
            return None, ["Select a numeric X-axis parameter for the scatter chart."]
        fig = go.Figure()
        series = []
        if group:
            groups, omitted = _top_groups(ds, group)
            cats = ds.cat(group)
            if len(params) > 1:
                notes.append(f"Grouped scatter chart shows {label(params[0])}.")
            if omitted:
                notes.append(f"Showing the 12 groups with the most records; {omitted} other groups are omitted.")
            for g in groups:
                series.append((params[0], g, (cats == g).to_numpy()))
        else:
            for p in params:
                series.append((p, label(p), np.ones(len(ds), dtype=bool)))
        sampled = False
        for i, (p, name, mask) in enumerate(series):
            if ds.time is not None:
                sub = ds if bool(mask.all()) else ds.subset(mask)
                periods = sub.periods()
                xs = aggregate_groups(sub, [periods], xcol, _secondary_agg(config, xcol), _secondary_weight(config, xcol))
                ys = aggregate_groups(sub, [periods], p, agg, weight)
                xs, ys = xs.align(ys, join="inner")
                x, y = xs.to_numpy(dtype=float), ys.to_numpy(dtype=float)
                valid = np.isfinite(x) & np.isfinite(y)
            else:
                x, y = ds.num(xcol).to_numpy(), ds.num(p).to_numpy()
                valid = mask & np.isfinite(x) & np.isfinite(y)
            xv, yv = x[valid], y[valid]
            color = PALETTE[i % len(PALETTE)]
            px, py = xv, yv
            if len(xv) > 5000:
                take = np.linspace(0, len(xv) - 1, 5000).astype(int)
                px, py = xv[take], yv[take]
                sampled = True
            fig.add_trace(go.Scattergl(x=px, y=py, mode="markers", name=name,
                                       marker=dict(color=color, size=6, opacity=0.72)))
            if ch.get("trend") == "Linear trend" and len(xv) >= 2:
                order = np.argsort(xv)
                fitted = _linear(xv[order], yv[order])
                if fitted is not None:
                    fig.add_trace(go.Scatter(x=[xv[order][0], xv[order][-1]], y=[fitted[0], fitted[-1]],
                                             mode="lines", name=f"{name} · linear trend",
                                             line=dict(color=color, dash="dot")))
        if not any(len(t.x) for t in fig.data):
            return None, ["There are no records with values for both scatter axes."]
        if sampled:
            notes.append("Displaying up to 5,000 evenly spaced points per series; trend lines use all filtered values.")
        fig.update_xaxes(title_text=label(xcol))
        fig.update_yaxes(title_text=label(params[0]) if len(params) == 1 or group else "Value")
        return style(fig), notes

    if kind == "Heatmap":
        p = params[0]
        if len(params) > 1:
            notes.append(f"Heatmap shows {label(p)}.")
        if ds.time is not None and ch["axis"] == "Time":
            if group:
                groups, omitted = _top_groups(ds, group)
                values = time_series(ds, p, agg, weight, group=group)
                if values.empty:
                    return None, ["No dated values are available for this heatmap."]
                table = values.unstack(level=1)
                table = table.reindex(columns=[g for g in groups if g in table.columns])
                full = pd.date_range(table.index.min(), table.index.max(),
                                     freq={"Daily": "D", "Weekly": "W-MON", "Monthly": "MS"}[ds.frequency])
                table = table.reindex(full)
                z = table.T
                if omitted:
                    notes.append(f"Showing the 12 groups with the most records; {omitted} other groups are omitted.")
                fig = go.Figure(go.Heatmap(x=z.columns, y=z.index.tolist(), z=z.to_numpy(),
                                           colorscale=[[0, "#132A44"], [0.5, "#1677B8"], [1, "#2DD4A7"]],
                                           colorbar=dict(title=dict(text=agg, font=dict(color=MUTED)),
                                                         tickfont=dict(color=MUTED)),
                                           hoverongaps=False))
            else:
                # Calendar heatmap: rows are weekdays or months, columns are weeks or years.
                values = time_series(ds, p, agg, weight)
                if values.empty:
                    return None, ["No dated values are available for this heatmap."]
                idx = pd.DatetimeIndex(values.index)
                if ds.frequency == "Daily":
                    cols = idx - pd.to_timedelta(idx.weekday, unit="D")
                    rows = idx.weekday
                    row_order = list(range(7))
                    row_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
                else:
                    cols = idx.year
                    rows = idx.isocalendar().week.to_numpy() if ds.frequency == "Weekly" else idx.month
                    if ds.frequency == "Weekly":
                        # ISO week-year keeps the first and last days of a year consistent.
                        cols = idx.isocalendar().year.to_numpy()
                    row_order = list(range(1, 54)) if ds.frequency == "Weekly" else list(range(1, 13))
                    row_names = [str(i) for i in row_order] if ds.frequency == "Weekly" else [
                        "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
                frame = pd.DataFrame({"col": cols, "row": rows, "value": values.to_numpy()})
                table = frame.pivot_table(index="row", columns="col", values="value", aggfunc="first", dropna=False)
                table = table.reindex(index=row_order)
                x = table.columns.tolist()
                if ds.frequency != "Daily":
                    x = [str(int(v)) for v in x]
                fig = go.Figure(go.Heatmap(x=x, y=row_names, z=table.to_numpy(),
                                           colorscale=[[0, "#132A44"], [0.5, "#1677B8"], [1, "#2DD4A7"]],
                                           colorbar=dict(title=dict(text=agg, font=dict(color=MUTED)),
                                                         tickfont=dict(color=MUTED)),
                                           hoverongaps=False))
                fig.update_yaxes(autorange="reversed")
                if ds.frequency != "Daily":
                    fig.update_xaxes(type="category")
            return style(fig), notes

        if group is None:
            return None, ["Select a grouping column or map a date column to create a heatmap."]
        groups, omitted = _top_groups(ds, group, 20)
        # Standardize each parameter so different units can share one heatmap.
        rows, raw_rows = [], []
        for p in params:
            vals = aggregate_groups(ds, [ds.cat(group)], p, agg, weight).reindex(groups)
            raw_rows.append(vals.to_numpy(dtype=float))
            arr = vals.to_numpy(dtype=float)
            finite_arr = arr[np.isfinite(arr)]
            if len(finite_arr) and np.ptp(finite_arr) > 0:
                rows.append((arr - finite_arr.min()) / np.ptp(finite_arr))
            else:
                rows.append(np.where(np.isfinite(arr), 0.5, np.nan))
        custom = np.array(raw_rows, dtype=float)
        fig = go.Figure(go.Heatmap(
            x=groups, y=[label(p) for p in params], z=np.array(rows), customdata=custom,
            colorscale=[[0, "#132A44"], [0.5, "#1677B8"], [1, "#2DD4A7"]],
            showscale=False, hoverongaps=False,
            hovertemplate="%{y}<br>%{x}: %{customdata:,.2f}<extra></extra>",
        ))
        notes.append("Colours are scaled separately for each parameter; hover to see actual values.")
        if omitted:
            notes.append(f"Showing the 20 groups with the most records; {omitted} other groups are omitted.")
        return style(fig), notes

    categorical = ch["axis"] == "Category" or ds.time is None
    if kind in ("Donut", "Pie"):
        if group:
            values = aggregate_groups(ds, [ds.cat(group)], params[0], agg, weight)
            if len(params) > 1:
                notes.append(f"Composition chart shows {label(params[0])}.")
        else:
            values = pd.Series({label(p): aggregate_value(ds, p, agg, weight) for p in params}, dtype=float)
        values = values.dropna()
        if values.empty:
            return None, ["The selected parameters have no numeric values."]
        if (values < 0).any():
            return None, ["Donut and pie charts require non-negative values. Choose a bar or line chart for negative values."]
        if values.sum() <= 0:
            return None, ["Donut and pie charts require values greater than zero."]
        values = values.sort_values(ascending=False)
        if len(values) > 12:
            if agg in ("Sum", "Count"):
                other = values.iloc[11:].sum()
                values = pd.concat([values.iloc[:11], pd.Series({"Other": other})])
            else:
                omitted = len(values) - 12
                values = values.iloc[:12]
                notes.append(f"Showing the 12 largest groups; {omitted} other groups are omitted.")
        fig = go.Figure(go.Pie(
            labels=[str(v) for v in values.index], values=values.to_numpy(),
            hole=0.62 if kind == "Donut" else 0,
            marker=dict(colors=PALETTE, line=dict(color=CARD, width=2)),
            textinfo="percent", textfont=dict(color="#FFFFFF"),
            hovertemplate="%{label}<br>%{value:,.2f}<br>%{percent}<extra></extra>",
        ))
        return style(fig), notes

    if categorical and group is None:
        # Compare several selected parameters as separate categories.
        values = pd.Series({label(p): aggregate_value(ds, p, agg, weight) for p in params}, dtype=float).dropna()
        if values.empty:
            return None, ["The selected parameters have no numeric values."]
        if kind == "Horizontal bar":
            fig = go.Figure(go.Bar(y=values.index.tolist(), x=values.to_numpy(), orientation="h",
                                   marker_color=PALETTE[0], name=agg))
            fig.update_yaxes(autorange="reversed", type="category")
            fig.update_xaxes(title_text=agg)
        else:
            fig = go.Figure(go.Bar(x=values.index.tolist(), y=values.to_numpy(),
                                   marker_color=[PALETTE[i % len(PALETTE)] for i in range(len(values))], name=agg))
            fig.update_xaxes(type="category")
            fig.update_yaxes(title_text=agg)
        fig.update_layout(showlegend=False)
        return style(fig), notes

    if categorical:
        p = params[0]
        cats = ds.cat(group)
        all_values = {p: aggregate_groups(ds, [cats], p, agg, weight) for p in params}
        order = all_values[p].dropna().sort_values(ascending=False).index.tolist()
        for p2 in params[1:]:
            for g in all_values[p2].dropna().index:
                if g not in order:
                    order.append(g)
        if not order:
            return None, ["The selected parameters have no numeric values."]
        if len(order) > 30:
            notes.append(f"Showing 30 of {len(order)} groups, ranked by {label(p)}.")
            order = order[:30]
        combo = kind == "Combination"
        fig = make_subplots(specs=[[{"secondary_y": True}]]) if combo else go.Figure()

        def add_cat(trace, secondary=False):
            if combo:
                fig.add_trace(trace, secondary_y=secondary)
            else:
                fig.add_trace(trace)

        for i, p in enumerate(params):
            vals = all_values[p].reindex(order).to_numpy(dtype=float)
            color = PALETTE[i % len(PALETTE)]
            if kind == "Horizontal bar":
                trace = go.Bar(y=order, x=vals, orientation="h", name=label(p), marker_color=color)
            elif kind in ("Line", "Area", "Stacked area"):
                trace = go.Scatter(x=order, y=vals, mode="lines+markers", name=label(p),
                                   line=dict(color=color, width=2),
                                   stackgroup="one" if kind == "Stacked area" else None,
                                   fill="tozeroy" if kind == "Area" else None)
            else:
                trace = go.Bar(x=order, y=vals, name=label(p), marker_color=color)
            add_cat(trace)
        if combo:
            for j, p in enumerate(ch.get("secondary", [])):
                vals = aggregate_groups(ds, [cats], p, _secondary_agg(config, p), _secondary_weight(config, p))
                add_cat(go.Scatter(x=order, y=vals.reindex(order).to_numpy(dtype=float), mode="lines+markers",
                                   name=label(p), line=dict(color=PALETTE[(len(params) + j) % len(PALETTE)], width=2.5)), True)
        if ch.get("show_target", True):
            for i, p in enumerate(params):
                target = find_target(config, p)
                if target is None:
                    continue
                if target["source"] == "Fixed value" and target["basis"] == "Constant level":
                    tv = [float(target["value"])] * len(order)
                elif target["source"] == "Data column":
                    tv = aggregate_groups(ds, [cats], target["column"], agg, weight).reindex(order).to_numpy(dtype=float)
                else:
                    notes.append(f"The quantity target for {label(p)} is shown on time charts.")
                    continue
                if kind == "Horizontal bar":
                    add_cat(go.Scatter(y=order, x=tv, mode="markers", name=f"{label(p)} target",
                                       marker=dict(symbol="line-ns", size=16, color=TARGET_COLOR,
                                                   line=dict(color=TARGET_COLOR, width=2))))
                else:
                    add_cat(go.Scatter(x=order, y=tv, mode="lines+markers", name=f"{label(p)} target",
                                       line=dict(color=TARGET_COLOR, dash="dash", width=2)))
        if kind == "Horizontal bar":
            fig.update_yaxes(autorange="reversed", type="category", title_text=label(group))
            fig.update_xaxes(title_text=agg)
        else:
            fig.update_xaxes(type="category", title_text=label(group))
            fig.update_yaxes(title_text=agg, **({"secondary_y": False} if combo else {}))
        fig.update_layout(barmode="stack" if kind == "Stacked bar" else "group")
        return style(fig), notes

    # Time-based charts.
    combo = kind == "Combination"
    fig = make_subplots(specs=[[{"secondary_y": True}]]) if combo else go.Figure()

    def add(trace, secondary=False):
        if combo:
            fig.add_trace(trace, secondary_y=secondary)
        else:
            fig.add_trace(trace)

    series = []
    if group:
        p = params[0]
        if len(params) > 1:
            notes.append(f"Grouped time chart shows {label(p)} on the primary axis.")
        groups, omitted = _top_groups(ds, group)
        if omitted:
            notes.append(f"Showing the 12 groups with the most records; {omitted} other groups are omitted.")
        values = time_series(ds, p, agg, weight, group=group)
        if not values.empty:
            table = values.unstack(level=1)
            full = pd.date_range(table.index.min(), table.index.max(),
                                 freq={"Daily": "D", "Weekly": "W-MON", "Monthly": "MS"}[ds.frequency])
            table = table.reindex(full)
            for g in groups:
                if g in table.columns:
                    series.append((p, str(g), table[g]))
    else:
        for p in params:
            series.append((p, label(p), time_series(ds, p, agg, weight)))

    cumulative = ch.get("trend") == "Cumulative sum"
    plotted = False
    for i, (p, name, values) in enumerate(series):
        if values.empty or values.dropna().empty:
            continue
        plotted = True
        y = values.copy()
        if cumulative:
            y = y.fillna(0).cumsum().where(y.notna().cummax())
        color = PALETTE[i % len(PALETTE)]
        display = f"{name} · cumulative" if cumulative else name
        x = values.index
        if kind == "Horizontal bar":
            trace = go.Bar(y=x, x=y, orientation="h", name=display, marker_color=color)
        elif kind in ("Bar", "Stacked bar", "Combination"):
            trace = go.Bar(x=x, y=y, name=display, marker_color=color)
        else:
            trace = go.Scatter(
                x=x, y=y, mode="lines+markers" if len(y) <= 60 else "lines", name=display,
                line=dict(color=color, width=2.2), marker=dict(size=4),
                stackgroup="one" if kind == "Stacked area" else None,
                fill="tozeroy" if kind == "Area" else None, connectgaps=False,
            )
        add(trace)
        if ch.get("trend") in ("Linear trend", "Moving average") and kind != "Horizontal bar":
            before = len(fig.data)
            _add_trend(fig, ch, x, y, name, color)
            if combo and len(fig.data) > before:
                fig.data[-1].update(yaxis="y")

    if combo:
        for j, p in enumerate(ch.get("secondary", [])):
            values = time_series(ds, p, _secondary_agg(config, p), _secondary_weight(config, p))
            if values.empty or values.dropna().empty:
                continue
            plotted = True
            add(go.Scatter(x=values.index, y=values, mode="lines+markers" if len(values) <= 60 else "lines",
                           name=f"{label(p)} ({_secondary_agg(config, p).lower()})",
                           line=dict(color=PALETTE[(len(series) + j) % len(PALETTE)], width=2.5),
                           connectgaps=False), True)
            fig.update_yaxes(title_text=label(p) if len(ch.get("secondary", [])) == 1 else "Secondary parameters",
                             secondary_y=True, showgrid=False)

    if not plotted:
        return None, ["The selected parameters have no numeric values for the current filters."]

    if ch.get("show_target", True):
        target_params = params[:1] if group else params
        for i, p in enumerate(target_params):
            target = find_target(config, p)
            if target is None:
                continue
            if group and not (target["source"] == "Fixed value" and target["basis"] == "Constant level"):
                notes.append(f"The overall target for {label(p)} is not applied to individual groups.")
                continue
            ts = target_series(ds, target, agg, weight, start, end)
            if ts is None:
                if target["basis"] != "Constant level" and agg != "Sum":
                    notes.append(f"Use Sum aggregation to compare {label(p)} with its quantity target.")
                continue
            if cumulative:
                ts = ts.fillna(0).cumsum()
            tname = f"{label(p)} target" + (" · cumulative" if cumulative else "")
            if kind == "Horizontal bar":
                add(go.Scatter(y=ts.index, x=ts, mode="lines", name=tname,
                               line=dict(color=TARGET_COLOR, dash="dash", width=2)))
            else:
                add(go.Scatter(x=ts.index, y=ts, mode="lines", name=tname,
                               line=dict(color=TARGET_COLOR if i == 0 else PALETTE[(i + 2) % len(PALETTE)],
                                         dash="dash", width=2), connectgaps=False))

    tick = "%b %Y" if ds.frequency == "Monthly" else "%d %b %Y"
    hover = {"Daily": "%d %b %Y", "Weekly": "Week of %d %b %Y", "Monthly": "%b %Y"}[ds.frequency]
    if kind == "Horizontal bar":
        fig.update_yaxes(type="date", tickformat=tick, hoverformat=hover, autorange="reversed")
        fig.update_xaxes(title_text="Cumulative sum" if cumulative else agg)
    else:
        fig.update_xaxes(type="date", tickformat=tick, hoverformat=hover)
        fig.update_yaxes(title_text="Cumulative sum" if cumulative else agg,
                         **({"secondary_y": False} if combo else {}))
        fig.update_layout(hovermode="x unified")
    fig.update_layout(barmode="stack" if kind == "Stacked bar" else "group")
    return style(fig), notes


def _box(vals, name, i):
    return go.Box(y=vals, name=name, marker_color=PALETTE[i % len(PALETTE)],
                  boxpoints="outliers" if len(vals) <= 5000 else False)


def _secondary_agg(config, p):
    from ui.general_dashboard_data import _parameter_aggregation
    return _parameter_aggregation(config, p)


def _secondary_weight(config, p):
    from ui.general_dashboard_data import _parameter_weight
    return _parameter_weight(config, p)


def kpi_table(kpis: list[dict]) -> pd.DataFrame:
    rows = []
    for k in kpis:
        rows.append({
            "KPI": k["label"],
            "Parameter": label(k["parameter"]),
            "Aggregation": k["aggregation"],
            "Time interval": k.get("interval", ""),
            "Reporting period": k.get("scope", ""),
            "Unit": k["unit"],
            "Value": k["value"],
            "Target": k["target"],
            "Variance": k["variance"],
            "Attainment (%)": k["attainment"],
            "Status": k["status"],
            "Latest period": k["latest"],
            "Previous period": k["previous"],
            "Change (%)": k["change"],
            "Comparison": k["comparison"],
        })
    return pd.DataFrame(rows)


def _safe_cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def safe_export(df: pd.DataFrame) -> pd.DataFrame:
    """Prevent spreadsheet applications from interpreting exported text as formulas."""
    out = df.copy()
    out.columns = [_safe_cell(str(c)) for c in out.columns]
    for i in range(out.shape[1]):
        s = out.iloc[:, i]
        if s.dtype == object or pd.api.types.is_string_dtype(s):
            out.isetitem(i, s.map(_safe_cell))
    return out


def csv_bytes(df: pd.DataFrame) -> bytes:
    return safe_export(df).to_csv(index=False).encode("utf-8-sig")


def excel_bytes(sheets: dict[str, pd.DataFrame]) -> bytes:
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        for name, frame in sheets.items():
            out = safe_export(frame)
            for c in out.columns:
                if isinstance(out[c].dtype, pd.DatetimeTZDtype):
                    out[c] = out[c].dt.tz_localize(None)
            out.to_excel(writer, sheet_name=name[:31], index=False)
            ws = writer.sheets[name[:31]]
            ws.freeze_panes = "A2"
            if ws.max_row >= 1 and ws.max_column >= 1:
                ws.auto_filter.ref = ws.dimensions
            for cell in ws[1]:
                cell.fill = PatternFill("solid", fgColor="10243D")
                cell.font = Font(color="FFFFFF", bold=True)
                cell.alignment = Alignment(vertical="center", wrap_text=True)
            for i, c in enumerate(out.columns, start=1):
                lengths = [len(str(c))] + [len(str(v)) for v in out[c].head(100).tolist()]
                ws.column_dimensions[get_column_letter(i)].width = min(48, max(12, max(lengths) + 2))
    return buffer.getvalue()


def _kpi_context(k: dict) -> str:
    interval = k.get("interval")
    if not interval:
        return k["aggregation"]
    if interval == "No date column":
        return f'{k["aggregation"]} · all filtered records'
    if k.get("scope") == "Entire filtered range":
        return f'{k["aggregation"]} · entire filtered range'
    return f'{interval} · {k["aggregation"].lower()}'


def kpi_html(k: dict) -> str:
    if k.get("categorical"):
        partial = '<span class="gd-partial">Partial period</span>' if k.get("partial") else ""
        return (
            f'<div class="gd-kpi"><div class="gd-kpi-label" title="{esc(k["label"])}">{esc(k["label"])}</div>'
            f'<div class="gd-kpi-value" style="font-size:24px;overflow-wrap:anywhere" title="{esc(k["value"])}">{esc(k["value"])}</div>'
            f'<div class="gd-kpi-agg">Most frequent category</div>'
            f'<div class="gd-change neutral"><span>{esc(k["category_detail"])}</span></div>'
            f'<div class="gd-change-period"><span>{esc(k["scope"])}</span>{partial}</div></div>'
        )
    unit = f'<span class="gd-unit">{" " if k["unit"] != "%" else ""}{esc(k["unit"])}</span>' if k["unit"] else ""
    change = ""
    if finite(k["change"]):
        direction = k["direction"]
        tone = "neutral"
        if abs(k["change"]) > 1e-12:
            if direction == "Higher is better":
                tone = "good" if k["change"] > 0 else "bad"
            elif direction == "Lower is better":
                tone = "good" if k["change"] < 0 else "bad"
        arrow = "▲" if k["change"] > 0 else ("▼" if k["change"] < 0 else "■")
        previous = k.get("comparison_previous")
        current = k.get("comparison_period")
        if previous and current:
            partial = '<span class="gd-partial">Partial period</span>' if k.get("comparison_partial") else ""
            change = (
                f'<div class="gd-change {tone}" title="{esc(k["comparison"])}">'
                f'<div class="gd-change-main"><strong>{arrow} {abs(k["change"]):,.1f}%</strong>'
                f'<span>vs {esc(previous)}</span></div>'
                f'<div class="gd-change-period"><span>{esc(current)}</span>{partial}</div></div>'
            )
        else:
            change = f'<div class="gd-change {tone}">{arrow} {abs(k["change"]):,.1f}% <span>{esc(k["comparison"])}</span></div>'
    elif k["comparison"]:
        current = k.get("comparison_period")
        detail = f'<div class="gd-change-period"><span>{esc(current)}</span></div>' if current else ""
        change = f'<div class="gd-change neutral"><span>No previous-period comparison</span>{detail}</div>'

    if k.get("range_detail"):
        average = k.get("period_average")
        detail = ""
        if finite(average):
            noun = PERIOD_NOUNS.get(k.get("interval"), "period")
            detail = f'<div class="gd-change-period"><span>Average per {noun}: {esc(fmt(average, True))}</span></div>'
        change = f'<div class="gd-change neutral"><span>{esc(k["range_detail"])}</span>{detail}</div>'

    target = ""
    if finite(k["target"]):
        status = k["status"]
        tone = "good" if status == "On target" else ("bad" if status in ("Below target", "Above target") else "neutral")
        attainment = f' · {k["attainment"]:,.1f}%' if finite(k["attainment"]) else ""
        if finite(k["attainment"]) and k["attainment"] != 100 and f'{k["attainment"]:.1f}' == "100.0":
            attainment = " · >99.9%" if k["attainment"] < 100 else " · <100.1%"
        target = (
            f'<div class="gd-target {tone}"><div>Target {esc(fmt(k["target"], True))}{esc(attainment)}</div>'
            f'<div class="gd-target-status">{esc(status)}</div></div>'
        )
        if finite(k["attainment"]):
            width = max(0.0, min(100.0, float(k["attainment"])))
            target += f'<div class="gd-progress"><div class="{tone}" style="width:{width:.1f}%"></div></div>'
    return (
        f'<div class="gd-kpi"><div class="gd-kpi-label" title="{esc(k["label"])}">{esc(k["label"])}</div>'
        f'<div class="gd-kpi-value" title="{esc(fmt(k["value"]))}">{esc(fmt(k["value"], True))}{unit}</div>'
        f'<div class="gd-kpi-agg">{esc(_kpi_context(k))}</div>{change}{target}</div>'
    )


CARD_CSS = """
.gd-kpis {display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:4px 0 18px;}
.gd-kpi {background:linear-gradient(145deg,#132740,#0e1c2e);border:1px solid #29405b;border-top:3px solid #3b9eff;
border-radius:12px;padding:16px 17px;min-width:0;box-shadow:0 6px 18px rgba(0,0,0,.16);}
.gd-kpi-label {font-size:12px;text-transform:uppercase;letter-spacing:.07em;color:#b7c6d8;font-weight:650;
overflow-wrap:anywhere;line-height:1.35;}
.gd-kpi-value {font-size:32px;line-height:1.2;font-weight:700;color:#fff;margin:9px 0 2px;
font-variant-numeric:tabular-nums;overflow-wrap:anywhere;}
.gd-unit {font-size:14px;color:#b7c6d8;font-weight:500;margin-left:6px;}
.gd-kpi-agg {font-size:13px;color:#c0cede;margin-bottom:12px;}
.gd-change {font-size:14px;line-height:1.45;color:#e6edf5;}
.gd-change span {color:#c8d5e4;}
.gd-change-main {display:flex;align-items:baseline;flex-wrap:wrap;gap:2px 7px;}
.gd-change-main strong {font-size:15px;font-weight:700;white-space:nowrap;color:inherit;}
.gd-change-period {display:flex;align-items:center;flex-wrap:wrap;gap:4px 8px;margin-top:4px;font-size:13px;}
.gd-change .gd-partial {display:inline-block;padding:1px 7px;border:1px solid #6b5830;border-radius:999px;
background:#382e1b;color:#fcd784;font-size:12px;line-height:1.5;white-space:nowrap;}
.gd-target {font-size:14px;margin-top:12px;padding-top:10px;border-top:1px solid #29405b;color:#e6edf5;line-height:1.45;}
.gd-target-status {font-size:13px;font-weight:600;margin-top:2px;}
.gd-kpi .good {color:#4ade80;}
.gd-kpi .bad {color:#fb8585;}
.gd-progress {height:5px;background:#263a52;border-radius:5px;margin-top:6px;overflow:hidden;}
.gd-progress div {height:100%;background:#3b9eff;}
.gd-progress div.good {background:#4ade80;}
.gd-progress div.bad {background:#fb8585;}
@media(max-width:768px){
.gd-kpis {grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;}
.gd-kpi {padding:11px 10px;}
.gd-kpi-value {font-size:23px;}
.gd-kpi-label {font-size:12px;letter-spacing:.03em;}
.gd-kpi-agg {font-size:12px;margin-bottom:9px;}
.gd-change,.gd-target {font-size:13px;}
.gd-change-main {display:block;}
.gd-change-main strong,.gd-change-main span {display:block;}
.gd-change-period {font-size:12px;}
}
@media(max-width:350px){
.gd-kpis {grid-template-columns:minmax(0,1fr);}
}
"""


def html_table(df: pd.DataFrame, limit: int = 100) -> str:
    if df.empty:
        return '<p class="muted">No records.</p>'
    view = df.head(limit)
    head = "".join(f"<th>{esc(c)}</th>" for c in view.columns)
    rows = []
    for row in view.itertuples(index=False, name=None):
        cells = []
        for v in row:
            if v is None or (not isinstance(v, (list, dict)) and pd.isna(v)):
                text = "—"
            elif isinstance(v, (float, np.floating)):
                text = fmt(v)
            elif isinstance(v, (int, np.integer)) and not isinstance(v, (bool, np.bool_)):
                text = f"{v:,}"
            else:
                text = str(v)
            cells.append(f"<td>{esc(text)}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    suffix = f'<p class="muted">Showing {limit:,} of {len(df):,} rows. Download the Excel or CSV export for all rows.</p>' if len(df) > limit else ""
    return f'<div class="table"><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>{suffix}'


def html_report(title: str, metadata: list[tuple[str, str]], kpis: list[dict],
                charts: list[tuple[str, object, list[str]]], alerts: pd.DataFrame,
                summary: pd.DataFrame, extra_tables: dict[str, pd.DataFrame] | None = None) -> bytes:
    meta = "".join(f"<div><span>{esc(k)}</span><strong>{esc(v)}</strong></div>" for k, v in metadata)
    cards = "".join(kpi_html(k) for k in kpis)
    panels = []
    for i, (name, fig, notes) in enumerate(charts):
        note = "".join(f'<p class="muted">{esc(n)}</p>' for n in notes)
        body = "" if fig is None else fig.to_html(
            full_html=False, include_plotlyjs=False, div_id=f"chart-{i}",
            config={"displaylogo": False, "responsive": True},
        )
        panels.append(f'<section class="panel"><h2>{esc(name)}</h2>{body}{note}</section>')
    targets = [k for k in kpis if finite(k["target"])]
    target_html = ""
    if targets:
        target_html = "<section class='panel'><h2>Target performance</h2>" + html_table(
            kpi_table(targets)[["KPI", "Unit", "Value", "Target", "Variance", "Attainment (%)", "Status"]]
        ) + "</section>"
    extra_html = "".join(
        f"<section class='panel'><h2>{esc(name)}</h2>{html_table(table, 100)}</section>"
        for name, table in (extra_tables or {}).items()
    )
    interval = dict(metadata).get("Time interval", "")
    summary_title = f"{interval} aggregated data" if interval in PERIOD_NOUNS else "Aggregated data"
    document = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<script>{get_plotlyjs()}</script>
<style>
* {{box-sizing:border-box}}
body {{margin:0;background:{BG};color:{TEXT};font-family:Segoe UI,Arial,sans-serif;padding:24px;}}
main {{max-width:1500px;margin:auto}}
h1 {{font-size:28px;margin:0 0 8px}} h2 {{font-size:16px;margin:0 0 12px}}
.brand {{color:#6cb8ff;font-size:12px;letter-spacing:.14em;font-weight:700;margin-bottom:8px}}
.meta {{display:flex;flex-wrap:wrap;gap:12px 28px;margin:16px 0 22px}}
.meta span {{display:block;color:{MUTED};font-size:11px;text-transform:uppercase;letter-spacing:.06em}}
.meta strong {{font-size:13px;font-weight:500}}
.grid {{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-bottom:14px}}
.panel {{background:{CARD};border:1px solid #29405b;border-radius:12px;padding:16px;min-width:0;margin-bottom:0}}
.stack {{display:grid;gap:14px;margin-top:14px}}
.table {{overflow:auto}} table {{border-collapse:collapse;width:100%;font-size:12px}}
th,td {{padding:8px 10px;text-align:left;border-bottom:1px solid {GRID};white-space:nowrap}}
th {{color:{MUTED};font-weight:600}} .muted {{color:{MUTED};font-size:12px}}
{CARD_CSS}
@media(max-width:850px){{body{{padding:10px}}.grid{{grid-template-columns:1fr}}}}
@media print{{body{{background:white;color:#111;padding:0}}.panel,.gd-kpi{{break-inside:avoid}}}}
</style></head>
<body><main>
<div class="brand">DANALYTICA · GENERAL DASHBOARD</div>
<h1>{esc(title)}</h1>
<div class="meta">{meta}</div>
<div class="gd-kpis">{cards}</div>
<div class="grid">{''.join(panels)}</div>
<div class="stack">
{target_html}
{extra_html}
<section class="panel"><h2>Threshold alerts ({len(alerts):,})</h2>{html_table(alerts, 100)}</section>
<section class="panel"><h2>{esc(summary_title)}</h2>{html_table(summary, 100)}</section>
</div>
</main></body></html>"""
    return document.encode("utf-8")
