"""Insight dashboard: statistics first, then one chart per ML feature."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy import stats

CHART_TYPES = [
    "Line",
    "Scatter",
    "Bar",
    "Area",
    "Combo Plot",
    "Histogram",
    "Box",
    "Violin",
    "Cumulative Frequency",
    "Cumulative Distribution",
    "Cumulative Line Chart",
    "2D Polynomial Regression",
    "Density Heatmap",
    "Q-Q Plot",
]

TARGET_COLOR = "#0F766E"
VARIABLE_COLOR = "#C2410C"
CARD_BG = "#FFFFFF"
GRID = "#E5E7EB"


def _numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def _chart_series(series: pd.Series) -> tuple[pd.Series, list[str] | None]:
    """Numeric values for plotting. Text columns become category codes."""
    numeric = pd.to_numeric(series, errors="coerce")
    observed = int(series.notna().sum())
    if observed == 0 or int(numeric.notna().sum()) >= max(1, (observed + 1) // 2):
        return numeric, None
    text = series.astype("string")
    codes, uniques = pd.factorize(text, sort=True)
    values = pd.Series(codes.astype(float), index=series.index)
    values[text.isna() | (codes < 0)] = np.nan
    return values, [str(item) for item in uniques]


def _category_ticks(labels: list[str]) -> dict:
    return {
        "tickmode": "array",
        "tickvals": list(range(len(labels))),
        "ticktext": labels,
    }


def _label_category_axes(
    fig: go.Figure,
    chart_type: str,
    target_labels: list[str] | None,
    variable_labels: list[str] | None,
) -> go.Figure:
    if not target_labels and not variable_labels:
        return fig
    special = {
        "2D Polynomial Regression",
        "Cumulative Distribution",
        "Cumulative Frequency",
        "Density Heatmap",
        "Q-Q Plot",
    }
    if chart_type not in special:
        if chart_type == "Histogram":
            if target_labels:
                fig.update_xaxes(**_category_ticks(target_labels))
        else:
            if target_labels:
                fig.update_yaxes(secondary_y=False, **_category_ticks(target_labels))
            if variable_labels:
                fig.update_yaxes(secondary_y=True, **_category_ticks(variable_labels))
        return fig
    if chart_type in {"2D Polynomial Regression", "Density Heatmap", "Q-Q Plot"}:
        if variable_labels:
            fig.update_xaxes(**_category_ticks(variable_labels))
        if target_labels:
            fig.update_yaxes(**_category_ticks(target_labels))
        return fig
    if target_labels:
        fig.update_layout(xaxis=_category_ticks(target_labels))
    if variable_labels:
        fig.update_layout(xaxis2=_category_ticks(variable_labels))
    return fig


def parameter_statistics(df: pd.DataFrame, target: str, features: list[str]) -> pd.DataFrame:
    """One row per parameter: the target, then every ML feature."""
    rows = []
    target_values = _numeric(df[target]) if target in df.columns else pd.Series(dtype=float)

    ordered = [target] + [f for f in features if f != target and f in df.columns]
    for name in ordered:
        values = _numeric(df[name])
        clean = values.dropna()
        role = "Target" if name == target else "Variable"
        pearson = np.nan
        pearson_p = np.nan
        spearman = np.nan
        spearman_p = np.nan
        if name != target and len(clean) >= 3:
            paired = pd.concat([values, target_values], axis=1).dropna()
            if len(paired) >= 3 and paired.iloc[:, 1].nunique() > 1 and paired.iloc[:, 0].nunique() > 1:
                pearson, pearson_p = stats.pearsonr(paired.iloc[:, 0], paired.iloc[:, 1])
                spearman, spearman_p = stats.spearmanr(paired.iloc[:, 0], paired.iloc[:, 1])
        elif name == target:
            pearson = 1.0
            spearman = 1.0
            pearson_p = 0.0
            spearman_p = 0.0

        rows.append({
            "Parameter": name,
            "Role": role,
            "N": int(clean.shape[0]),
            "Missing %": round(float(values.isna().mean() * 100), 2) if len(values) else np.nan,
            "Mean": round(float(clean.mean()), 4) if len(clean) else np.nan,
            "Std": round(float(clean.std(ddof=1)), 4) if len(clean) > 1 else np.nan,
            "Min": round(float(clean.min()), 4) if len(clean) else np.nan,
            "Q1": round(float(clean.quantile(0.25)), 4) if len(clean) else np.nan,
            "Median": round(float(clean.median()), 4) if len(clean) else np.nan,
            "Q3": round(float(clean.quantile(0.75)), 4) if len(clean) else np.nan,
            "Max": round(float(clean.max()), 4) if len(clean) else np.nan,
            "Skew": round(float(clean.skew()), 3) if len(clean) > 2 else np.nan,
            "Kurtosis": round(float(clean.kurt()), 3) if len(clean) > 3 else np.nan,
            "Pearson r vs target": None if pd.isna(pearson) else round(float(pearson), 4),
            "Pearson p": None if pd.isna(pearson_p) else round(float(pearson_p), 4),
            "Spearman r vs target": None if pd.isna(spearman) else round(float(spearman), 4),
            "Spearman p": None if pd.isna(spearman_p) else round(float(spearman_p), 4),
        })
    return pd.DataFrame(rows)


def _style_figure(fig, title: str, compact: bool = False) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, font=dict(size=14 if compact else 16, color="#000000")),
        paper_bgcolor=CARD_BG,
        plot_bgcolor="#F8FAFC",
        font=dict(family="Inter, Segoe UI, sans-serif", color="#000000", size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=12, color="#000000")),
        margin=dict(l=46, r=46, t=64, b=36) if compact else dict(l=56, r=56, t=72, b=48),
        height=390 if compact else 460,
        hovermode="x unified",
    )
    fig.update_xaxes(
        showgrid=True, gridcolor=GRID, zeroline=False,
        tickfont=dict(color="#000000", size=12),
        title_font=dict(color="#000000", size=13),
        tickcolor="#000000",
    )
    fig.update_yaxes(
        showgrid=True, gridcolor=GRID, zeroline=False,
        tickfont=dict(color="#000000", size=12),
        title_font=dict(color="#000000", size=13),
        tickcolor="#000000",
    )
    return fig


def _dual_axes(fig, target_name: str, variable_name: str, compact: bool = False) -> None:
    fig.update_yaxes(
        title_text=target_name,
        title_font=dict(color="#000000", size=13),
        tickfont=dict(color="#000000", size=12),
        secondary_y=False,
    )
    fig.update_yaxes(
        title_text=variable_name,
        title_font=dict(color="#000000", size=13),
        tickfont=dict(color="#000000", size=12),
        secondary_y=True,
    )


def _paired_frame(index, target_values: pd.Series, variable_values: pd.Series) -> pd.DataFrame:
    target, _ = _chart_series(pd.Series(target_values))
    variable, _ = _chart_series(pd.Series(variable_values))
    target.index = pd.Index(index)
    variable.index = pd.Index(index)
    return pd.DataFrame({
        "x": index,
        "target": target.to_numpy(),
        "variable": variable.to_numpy(),
    }).dropna()


def _display_frame(frame: pd.DataFrame, limit: int = 1500) -> pd.DataFrame:
    if len(frame) <= limit:
        return frame
    return frame.iloc[np.linspace(0, len(frame) - 1, limit).astype(int)]


def _polynomial_equation(coeffs: np.ndarray) -> tuple[str, str]:
    """Return a one-line equation and a Plotly annotation with one term per line."""
    terms_line = []
    terms_html = []
    degree = len(coeffs) - 1
    for i, coef in enumerate(coeffs):
        power = degree - i
        if abs(float(coef)) < 1e-12:
            continue
        number = f"{abs(float(coef)):.4g}"
        if power == 0:
            body = number
        elif power == 1:
            body = f"{number}x"
        else:
            body = f"{number}x<sup>{power}</sup>"
        sign = "−" if float(coef) < 0 else "+"
        if not terms_line:
            terms_line.append(("−" if float(coef) < 0 else "") + body.replace("<sup>", "^").replace("</sup>", ""))
            terms_html.append(("−" if float(coef) < 0 else "") + body)
        else:
            plain = body.replace("<sup>", "^").replace("</sup>", "")
            terms_line.append(f" {sign} {plain}")
            terms_html.append(f" {sign} {body}")
    if not terms_line:
        return "y = 0", "y = 0"
    return "y = " + "".join(terms_line), "y = " + "<br>".join(terms_html)


def _fit_polynomial(x_values: np.ndarray, y_values: np.ndarray, degree: int):
    degree = int(max(1, min(degree, len(x_values) - 1, 5)))
    if np.unique(x_values).size < degree + 1:
        degree = max(1, int(np.unique(x_values).size - 1))
    coeffs = np.polyfit(x_values, y_values, degree)
    poly = np.poly1d(coeffs)
    fitted = poly(x_values)
    residual = y_values - fitted
    ss_res = float(np.sum(residual ** 2))
    ss_tot = float(np.sum((y_values - np.mean(y_values)) ** 2))
    r2 = float("nan") if ss_tot <= 0 else float(1.0 - ss_res / ss_tot)
    rmse = float(np.sqrt(ss_res / len(y_values)))
    dof = max(len(y_values) - degree - 1, 1)
    band = 1.96 * float(np.sqrt(np.sum(residual ** 2) / dof))
    return coeffs, poly, r2, rmse, band, degree


def _special_figure(fig, title: str, compact: bool, hovermode: str = "closest") -> go.Figure:
    styled = _style_figure(fig, title, compact=compact)
    styled.update_layout(hovermode=hovermode, margin=dict(l=52, r=36, t=78, b=52))
    return styled


def _polynomial_chart(frame: pd.DataFrame, target_name: str, variable_name: str, degree: int, compact: bool) -> tuple[go.Figure, str | None]:
    title = f"2D Polynomial Regression: {target_name} vs {variable_name}"
    x_values = frame["variable"].to_numpy(dtype=float)
    y_values = frame["target"].to_numpy(dtype=float)
    if len(x_values) < 3 or np.unique(x_values).size < 2:
        fig = _special_figure(go.Figure(), title, compact)
        fig.add_annotation(text="Need at least three paired observations with variation in the variable.", showarrow=False)
        return fig, None
    try:
        coeffs, poly, r2, rmse, band, degree = _fit_polynomial(x_values, y_values, degree)
    except Exception:
        fig = _special_figure(go.Figure(), title, compact)
        fig.add_annotation(text="The polynomial could not be fitted to these values.", showarrow=False)
        return fig, None

    order = np.argsort(x_values)
    shown = _display_frame(frame.iloc[order])
    x_line = np.linspace(float(x_values.min()), float(x_values.max()), 200)
    y_line = poly(x_line)
    equation, equation_html = _polynomial_equation(coeffs)
    r2_text = "n/a" if not np.isfinite(r2) else f"{r2:.4f}"

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=np.concatenate([x_line, x_line[::-1]]),
        y=np.concatenate([y_line + band, (y_line - band)[::-1]]),
        fill="toself",
        fillcolor="rgba(15,118,110,0.5)",
        line=dict(color="#0F766E", width=1.5),
        name="Residual envelope",
        hoverinfo="skip",
    ))
    fig.add_trace(go.Scatter(
        x=shown["variable"],
        y=shown["target"],
        mode="markers",
        name="Observations",
        marker=dict(color=VARIABLE_COLOR, size=7, opacity=0.7),
    ))
    fig.add_trace(go.Scatter(
        x=x_line,
        y=y_line,
        mode="lines",
        name=f"Degree {degree} fit",
        line=dict(color=TARGET_COLOR, width=3),
    ))
    fig.add_annotation(
        xref="paper",
        yref="paper",
        x=0.02,
        y=0.98,
        xanchor="left",
        yanchor="top",
        align="left",
        text=f"<b>R² = {r2_text}</b><br>{equation_html}",
        showarrow=False,
        bgcolor="rgba(255,255,255,0.92)",
        bordercolor=TARGET_COLOR,
        borderwidth=1,
        font=dict(size=12, color="#000000"),
    )
    fig.update_xaxes(title_text=f"{variable_name} (x)")
    fig.update_yaxes(title_text=f"{target_name} (y)")
    note = (
        f"In-sample R² = {r2_text} · RMSE = {rmse:.4g} · {equation} · "
        f"x = {variable_name}, y = {target_name}. "
        "The shaded band is the residual envelope (±1.96 residual SD), not a confidence interval."
    )
    return _special_figure(fig, f"{title} · R² = {r2_text}", compact), note


def _curve_sample(values: np.ndarray, scores: np.ndarray, limit: int = 800) -> tuple[np.ndarray, np.ndarray]:
    if len(values) <= limit:
        return values, scores
    idx = np.linspace(0, len(values) - 1, limit).astype(int)
    return values[idx], scores[idx]


def _distribution_chart(
    frame: pd.DataFrame,
    target_name: str,
    variable_name: str,
    compact: bool,
    as_probability: bool,
) -> tuple[go.Figure, str | None]:
    """Empirical cumulative distribution. Bottom X is the target, top X is the variable."""
    label = "Cumulative Distribution" if as_probability else "Cumulative Frequency"
    scale = 1.0 if as_probability else 100.0
    y_title = "Cumulative probability" if as_probability else "Cumulative percentage (%)"
    target = np.sort(frame["target"].to_numpy(dtype=float))
    variable = np.sort(frame["variable"].to_numpy(dtype=float))
    target_y = np.arange(1, len(target) + 1) / len(target) * scale
    variable_y = np.arange(1, len(variable) + 1) / len(variable) * scale
    target_x, target_y = _curve_sample(target, target_y)
    variable_x, variable_y = _curve_sample(variable, variable_y)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=target_x,
        y=target_y,
        mode="lines",
        name=target_name,
        line=dict(color=TARGET_COLOR, width=3, shape="hv"),
    ))
    fig.add_trace(go.Scatter(
        x=variable_x,
        y=variable_y,
        mode="lines",
        name=variable_name,
        line=dict(color=VARIABLE_COLOR, width=3, shape="hv"),
        xaxis="x2",
    ))
    if not compact:
        for series, color, axis_name in (
            (target, TARGET_COLOR, "x"),
            (variable, VARIABLE_COLOR, "x2"),
        ):
            median = float(np.median(series))
            fig.add_vline(x=median, line_dash="dot", line_color=color, opacity=0.9, xref=axis_name)

    y_range = [0, 1.02] if as_probability else [0, 102]
    fig.update_layout(
        yaxis=dict(title=y_title, range=y_range),
        xaxis=dict(
            title=target_name,
            title_font=dict(color="#000000", size=13),
            tickfont=dict(color="#000000", size=12),
        ),
        xaxis2=dict(
            title=variable_name,
            overlaying="x",
            side="top",
            showgrid=False,
            title_font=dict(color="#000000", size=13),
            tickfont=dict(color="#000000", size=12),
        ),
    )
    note = (
        f"{label}: F(value) for {target_name} (bottom axis) and {variable_name} (top axis). "
        f"Medians {np.median(target):.4g} and {np.median(variable):.4g}."
    )
    return _special_figure(fig, f"{label}: {target_name} and {variable_name}", compact), note


def _density_chart(frame: pd.DataFrame, target_name: str, variable_name: str, compact: bool) -> tuple[go.Figure, str | None]:
    shown = frame if len(frame) <= 8000 else frame.sample(8000, random_state=7)
    fig = go.Figure(go.Histogram2d(
        x=shown["variable"],
        y=shown["target"],
        nbinsx=28,
        nbinsy=28,
        colorscale=[[0.0, "#99F6E4"], [0.28, "#0F766E"], [0.62, "#115E59"], [1.0, "#9A3412"]],
        colorbar=dict(title="Count", len=0.7),
    ))
    fig.update_xaxes(title_text=variable_name)
    fig.update_yaxes(title_text=target_name)
    return _special_figure(fig, f"Density Heatmap: {target_name} vs {variable_name}", compact), None


def _qq_chart(frame: pd.DataFrame, target_name: str, variable_name: str, compact: bool) -> tuple[go.Figure, str | None]:
    count = min(len(frame), 400)
    probs = (np.arange(1, count + 1) - 0.5) / count
    qx = np.quantile(frame["variable"].to_numpy(dtype=float), probs)
    qy = np.quantile(frame["target"].to_numpy(dtype=float), probs)
    slope, intercept, r_value, p_value, _stderr = stats.linregress(qx, qy)
    x_line = np.array([qx.min(), qx.max()])
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=qx,
        y=qy,
        mode="markers",
        name="Quantiles",
        marker=dict(color=TARGET_COLOR, size=7),
    ))
    fig.add_trace(go.Scatter(
        x=x_line,
        y=intercept + slope * x_line,
        mode="lines",
        name="Reference fit",
        line=dict(color=VARIABLE_COLOR, width=2, dash="dash"),
    ))
    fig.update_xaxes(title_text=f"{variable_name} quantiles")
    fig.update_yaxes(title_text=f"{target_name} quantiles")
    note = f"Q-Q fit: {target_name} = {intercept:.4g} + {slope:.4g} × {variable_name} quantiles · r = {r_value:.4f} · p = {p_value:.3g}"
    fig.add_annotation(
        xref="paper",
        yref="paper",
        x=0.02,
        y=0.98,
        xanchor="left",
        yanchor="top",
        text=f"r = {r_value:.4f}",
        showarrow=False,
        bgcolor="rgba(255,255,255,0.9)",
        bordercolor=TARGET_COLOR,
        font=dict(size=12, color="#000000"),
    )
    return _special_figure(fig, f"Q-Q Plot: {target_name} vs {variable_name}", compact), note


def build_pair_chart(
    index,
    target_values: pd.Series,
    variable_values: pd.Series,
    chart_type: str,
    target_name: str,
    variable_name: str,
    compact: bool = False,
    poly_degree: int = 2,
) -> tuple[go.Figure, str | None]:
    """Chart of the target and one variable. Returns the figure and an optional fit note."""
    _, target_labels = _chart_series(pd.Series(target_values))
    _, variable_labels = _chart_series(pd.Series(variable_values))
    frame = _paired_frame(index, target_values, variable_values)
    title = f"{target_name} and {variable_name}"
    if frame.empty:
        fig = _style_figure(go.Figure(), f"{chart_type}: {title}", compact=compact)
        fig.add_annotation(text="No paired observations.", showarrow=False)
        return fig, None

    if chart_type == "2D Polynomial Regression":
        fig, note = _polynomial_chart(frame, target_name, variable_name, poly_degree, compact)
        return _label_category_axes(fig, chart_type, target_labels, variable_labels), note
    if chart_type == "Cumulative Distribution":
        fig, note = _distribution_chart(frame, target_name, variable_name, compact, as_probability=True)
        return _label_category_axes(fig, chart_type, target_labels, variable_labels), note
    if chart_type == "Cumulative Frequency":
        fig, note = _distribution_chart(frame, target_name, variable_name, compact, as_probability=False)
        return _label_category_axes(fig, chart_type, target_labels, variable_labels), note
    if chart_type == "Density Heatmap":
        fig, note = _density_chart(frame, target_name, variable_name, compact)
        return _label_category_axes(fig, chart_type, target_labels, variable_labels), note
    if chart_type == "Q-Q Plot":
        fig, note = _qq_chart(frame, target_name, variable_name, compact)
        return _label_category_axes(fig, chart_type, target_labels, variable_labels), note

    shown = _display_frame(frame)
    x = shown["x"]
    y_t = shown["target"]
    y_v = shown["variable"]

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    if chart_type == "Scatter":
        fig.add_trace(go.Scatter(x=x, y=y_t, mode="markers", name=target_name, marker=dict(color=TARGET_COLOR, size=8)), secondary_y=False)
        fig.add_trace(go.Scatter(x=x, y=y_v, mode="markers", name=variable_name, marker=dict(color=VARIABLE_COLOR, size=8, symbol="diamond")), secondary_y=True)
    elif chart_type == "Bar":
        fig.add_trace(go.Bar(x=x, y=y_t, name=target_name, marker_color=TARGET_COLOR, opacity=0.85), secondary_y=False)
        fig.add_trace(go.Bar(x=x, y=y_v, name=variable_name, marker_color=VARIABLE_COLOR, opacity=0.7), secondary_y=True)
        fig.update_layout(barmode="group")
    elif chart_type == "Area":
        fig.add_trace(go.Scatter(x=x, y=y_t, name=target_name, mode="lines", line=dict(color=TARGET_COLOR, width=2.5), fill="tozeroy", fillcolor="rgba(15,118,110,0.5)"), secondary_y=False)
        fig.add_trace(go.Scatter(x=x, y=y_v, name=variable_name, mode="lines", line=dict(color=VARIABLE_COLOR, width=2.5), fill="tozeroy", fillcolor="rgba(194,65,12,0.5)"), secondary_y=True)
    elif chart_type == "Combo Plot":
        fig.add_trace(go.Bar(x=x, y=y_v, name=variable_name, marker_color=VARIABLE_COLOR, opacity=0.55), secondary_y=True)
        fig.add_trace(go.Scatter(x=x, y=y_t, name=target_name, mode="lines+markers", line=dict(color=TARGET_COLOR, width=3), marker=dict(size=6)), secondary_y=False)
    elif chart_type == "Histogram":
        fig.add_trace(go.Histogram(x=y_t, name=target_name, marker_color=TARGET_COLOR, opacity=0.75, nbinsx=30), secondary_y=False)
        fig.add_trace(go.Histogram(x=y_v, name=variable_name, marker_color=VARIABLE_COLOR, opacity=0.55, nbinsx=30), secondary_y=True)
        fig.update_layout(barmode="overlay")
    elif chart_type == "Box":
        fig.add_trace(go.Box(y=y_t, name=target_name, marker_color=TARGET_COLOR, boxmean=True), secondary_y=False)
        fig.add_trace(go.Box(y=y_v, name=variable_name, marker_color=VARIABLE_COLOR, boxmean=True), secondary_y=True)
    elif chart_type == "Violin":
        fig.add_trace(go.Violin(y=y_t, name=target_name, line_color=TARGET_COLOR, fillcolor="rgba(15,118,110,0.55)", meanline_visible=True, box_visible=True), secondary_y=False)
        fig.add_trace(go.Violin(y=y_v, name=variable_name, line_color=VARIABLE_COLOR, fillcolor="rgba(194,65,12,0.55)", meanline_visible=True, box_visible=True), secondary_y=True)
    elif chart_type == "Cumulative Line Chart":
        fig.add_trace(go.Scatter(x=x, y=y_t.cumsum(), name=target_name, mode="lines", line=dict(color=TARGET_COLOR, width=3)), secondary_y=False)
        fig.add_trace(go.Scatter(x=x, y=y_v.cumsum(), name=variable_name, mode="lines", line=dict(color=VARIABLE_COLOR, width=3, dash="dot")), secondary_y=True)
    else:
        fig.add_trace(go.Scatter(x=x, y=y_t, name=target_name, mode="lines", line=dict(color=TARGET_COLOR, width=3)), secondary_y=False)
        fig.add_trace(go.Scatter(x=x, y=y_v, name=variable_name, mode="lines", line=dict(color=VARIABLE_COLOR, width=2.5, dash="dot")), secondary_y=True)

    _dual_axes(fig, target_name, variable_name, compact=compact)
    fig = _style_figure(fig, f"{chart_type}: {title}", compact=compact)
    return _label_category_axes(fig, chart_type, target_labels, variable_labels), None


def render_insight_dashboard(df: pd.DataFrame | None) -> None:
    import streamlit as st

    st.header("Insight Dashboard")
    st.caption("Statistics for every ML parameter, then one dual-axis chart per variable against the target.")

    if df is None or df.empty:
        st.warning("Upload data and train a model on the Machine Learning page first.")
        return

    target = st.session_state.get("ml_target_name")
    features = list(st.session_state.get("ml_feature_names") or [])
    features = [f for f in features if f in df.columns and f != target]

    if not target or target not in df.columns or not features:
        numeric = df.select_dtypes(include=np.number).columns.tolist()
        if len(numeric) < 2:
            st.info("Run Machine Learning and keep the target and feature columns, or load a dataset with at least two numeric columns.")
            return
        target = st.selectbox("Target parameter", numeric, key="dash_target_fallback")
        features = st.multiselect(
            "Variable parameters",
            [c for c in numeric if c != target],
            default=[c for c in numeric if c != target][: min(5, len(numeric) - 1)],
            key="dash_features_fallback",
        )
        if not features:
            st.info("Select at least one variable parameter.")
            return
    else:
        st.success(f"Using the Machine Learning target **{target}** and {len(features)} variable parameter(s).")

    from ui.study_metrics import correlation_matrix, declustered_mean, guess_coordinates, variance_inflation

    stats_df = parameter_statistics(df, target, features)
    east_col, north_col = guess_coordinates(df.columns)
    if east_col and north_col:
        decluster_values = {
            name: declustered_mean(df[east_col], df[north_col], df[name])
            for name in stats_df["Parameter"]
        }
        stats_df["Declustered mean"] = [
            None if pd.isna(decluster_values[name]) else round(float(decluster_values[name]), 4)
            for name in stats_df["Parameter"]
        ]

    st.subheader("1. Statistics — target and every variable")
    st.caption("This summary covers the target and each parameter used in the machine-learning model.")
    if east_col and north_col:
        st.caption(f"Declustered mean weights each sample by the inverse of the count in its {east_col} / {north_col} cell.")
    st.dataframe(stats_df, use_container_width=True, hide_index=True)

    variable_rows = stats_df[stats_df["Role"] == "Variable"].copy()
    if not variable_rows.empty and variable_rows["Pearson r vs target"].notna().any():
        rank = variable_rows.dropna(subset=["Pearson r vs target"]).copy()
        rank["Absolute r"] = rank["Pearson r vs target"].abs()
        rank = rank.sort_values("Absolute r", ascending=False)
        bar = go.Figure(go.Bar(
            x=rank["Parameter"],
            y=rank["Pearson r vs target"],
            marker_color=[TARGET_COLOR if v >= 0 else VARIABLE_COLOR for v in rank["Pearson r vs target"]],
            text=rank["Pearson r vs target"].map(lambda v: f"{v:.2f}"),
            textposition="outside",
        ))
        bar.update_layout(
            title="Pearson correlation of each variable with the target",
            yaxis_title="Pearson r",
            paper_bgcolor=CARD_BG,
            plot_bgcolor="#F8FAFC",
            height=380,
            margin=dict(t=60, b=40),
        )
        st.plotly_chart(bar, use_container_width=True)

    relationship = df[[target] + features].apply(pd.to_numeric, errors="coerce")
    corr, pvals = correlation_matrix(relationship)
    annotations = corr.shape[0] <= 8
    heat = go.Figure(go.Heatmap(
        z=corr.to_numpy(),
        x=list(corr.columns),
        y=list(corr.index),
        zmin=-1,
        zmax=1,
        colorscale="RdBu",
        reversescale=True,
        colorbar=dict(title="Pearson r"),
        text=[[f"{corr.iloc[i, j]:.2f}<br>p={pvals.iloc[i, j]:.3f}" for j in range(corr.shape[1])] for i in range(corr.shape[0])],
        texttemplate="%{text}" if annotations else None,
        hovertemplate="%{y} vs %{x}<br>r=%{z:.3f}<extra></extra>",
    ))
    heat.update_layout(
        title="Correlation matrix with pairwise p-values",
        paper_bgcolor=CARD_BG,
        plot_bgcolor="#F8FAFC",
        height=420,
    )
    st.plotly_chart(heat, use_container_width=True)
    st.caption("p is the Pearson significance for that pair. A small p means the correlation is unlikely if the true correlation is zero.")

    numeric_features = [name for name in features if pd.api.types.is_numeric_dtype(df[name])]
    vif = variance_inflation(df[numeric_features]) if len(numeric_features) >= 2 else variance_inflation(df.iloc[:, 0:0])
    if not vif.empty:
        st.subheader("Variance inflation of the model variables")
        st.dataframe(vif, use_container_width=True, hide_index=True)
        st.caption("VIF above 5 means a variable repeats information already in the others. VIF above 10 makes its coefficient unstable.")

    geo = st.session_state.get("geo_study") or {}
    if geo.get("variable"):
        st.subheader("Spatial estimate")
        g1, g2, g3 = st.columns(3)
        g1.metric("Variable", geo["variable"])
        g2.metric("Kriging RMSE", "n/a" if geo.get("cv_rmse") is None else f"{geo['cv_rmse']:.4g}")
        g3.metric(
            "Search",
            f"{geo.get('major_direction')} / {geo.get('minor_direction')}" if geo.get("anisotropic") else "Circular",
        )
        tonnage_rows = (st.session_state.get("geo_result") or {}).get("tonnage")
        if tonnage_rows:
            st.dataframe(pd.DataFrame(tonnage_rows), use_container_width=True, hide_index=True)
            st.caption("Grade-tonnage from the latest geostatistical estimate. Refit Geostatistics after changing the cutoff, thickness, or density.")
        if geo.get("rk_rmse") is not None and geo.get("ml_rmse") is not None:
            st.caption(
                f"Regression kriging RMSE {geo['rk_rmse']:.4g} compared with the machine-learning RMSE {geo['ml_rmse']:.4g}."
            )

    holdout = st.session_state.get("ml_holdout") or {}
    evidence_ready = holdout.get("task") == "regression" and holdout.get("y_true") and holdout.get("y_pred")
    trend_number = 3 if evidence_ready else 2
    if evidence_ready:
        st.subheader("2. Model evidence — holdout")
        actual = np.asarray(holdout["y_true"], dtype=float)
        predicted = np.asarray(holdout["y_pred"], dtype=float)
        residual = predicted - actual
        c1, c2, c3 = st.columns(3)
        c1.metric("Validation", holdout.get("strategy", "Holdout"))
        c2.metric("Holdout R²", f"{holdout.get('r2', float('nan')):.3f}")
        c3.metric("Holdout MAE", f"{holdout.get('mae', float('nan')):.4g}")
        show = np.arange(len(actual))
        if len(show) > 1500:
            show = np.linspace(0, len(show) - 1, 1500).astype(int)
        evidence_left, evidence_right = st.columns(2)
        with evidence_left:
            fit_fig = go.Figure()
            fit_fig.add_trace(go.Scatter(x=actual[show], y=predicted[show], mode="markers", name="Holdout", marker=dict(color=TARGET_COLOR, size=7)))
            span = [float(np.nanmin(actual)), float(np.nanmax(actual))]
            fit_fig.add_trace(go.Scatter(x=span, y=span, mode="lines", name="1:1", line=dict(color=VARIABLE_COLOR, dash="dash")))
            fit_fig.update_layout(title="Holdout predicted vs actual", xaxis_title=f"Actual {target}", yaxis_title="Predicted", height=380, paper_bgcolor=CARD_BG, plot_bgcolor="#F8FAFC")
            st.plotly_chart(fit_fig, use_container_width=True)
        with evidence_right:
            resid_fig = go.Figure(go.Scatter(x=predicted[show], y=residual[show], mode="markers", marker=dict(color=VARIABLE_COLOR, size=7), name="Residual"))
            resid_fig.add_hline(y=0, line_dash="dash", line_color="#0F172A")
            resid_fig.update_layout(title="Holdout residual vs predicted", xaxis_title="Predicted", yaxis_title="Predicted − actual", height=380, paper_bgcolor=CARD_BG, plot_bgcolor="#F8FAFC")
            st.plotly_chart(resid_fig, use_container_width=True)
        if holdout.get("easting") and holdout.get("northing") and len(holdout["easting"]) == len(actual):
            map_fig = go.Figure(go.Scatter(
                x=np.asarray(holdout["easting"], dtype=float)[show],
                y=np.asarray(holdout["northing"], dtype=float)[show],
                mode="markers",
                marker=dict(color=residual[show], colorscale="RdBu", reversescale=True, colorbar=dict(title="Residual"), size=8),
                name="Residual",
            ))
            map_fig.update_layout(
                title="Holdout residuals in space",
                xaxis_title=holdout.get("east_name", "Easting"),
                yaxis_title=holdout.get("north_name", "Northing"),
                height=420,
                paper_bgcolor=CARD_BG,
            )
            st.plotly_chart(map_fig, use_container_width=True)
        st.caption("These plots use the samples that were kept out of training. They are the evidence that the model works on data it did not fit.")

    st.subheader(f"{trend_number}. Trends — one chart per variable")
    per_row = st.radio(
        "Charts per row",
        [2, 3],
        index=1,
        horizontal=True,
        key="dash_charts_per_row",
        help="Two or three charts across. Three is the widest arrangement.",
    )
    n_cols = min(int(per_row), max(len(features), 1))
    st.caption(
        f"{len(features)} chart(s) in rows of {n_cols}. "
        "Trend charts use the target on the primary Y axis and the variable on the secondary Y axis. "
        "2D Polynomial Regression plots the variable on X and the target on Y, with the fitted equation and R². "
        "Cumulative Distribution draws both empirical curves."
    )
    plotted = [target, *features]
    if any(_chart_series(df[name])[1] for name in plotted if name in df.columns):
        st.caption("Text columns are plotted as category codes, and the axis shows the category names.")

    x_index = df.index
    for start in range(0, len(features), n_cols):
        row_features = features[start:start + n_cols]
        columns = st.columns(n_cols)
        for column, variable in zip(columns, row_features):
            row = stats_df.loc[stats_df["Parameter"] == variable]
            r_txt = ""
            if not row.empty and pd.notna(row.iloc[0]["Pearson r vs target"]):
                r_txt = f" · r = {row.iloc[0]['Pearson r vs target']:.3f}"
            with column:
                st.markdown(f"**{target}** vs **{variable}**{r_txt}")
                chart_type = st.selectbox(
                    "Chart type",
                    CHART_TYPES,
                    index=4,
                    key=f"dash_chart_{variable}",
                )
                poly_degree = 2
                if chart_type == "2D Polynomial Regression":
                    poly_degree = st.slider(
                        "Polynomial degree",
                        min_value=1,
                        max_value=5,
                        value=2,
                        key=f"dash_poly_{variable}",
                    )
                figure, note = build_pair_chart(
                    x_index,
                    df[target],
                    df[variable],
                    chart_type,
                    target,
                    variable,
                    compact=n_cols > 1,
                    poly_degree=poly_degree,
                )
                st.plotly_chart(figure, use_container_width=True)
                if note:
                    st.caption(note)
