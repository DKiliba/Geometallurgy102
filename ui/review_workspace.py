"""Streamlit pages for the universal operating review."""

from __future__ import annotations

import html
import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modules.review_engine import (
    add_review_note,
    append_new_rows,
    build_project,
    dated_forecast,
    freeze_pack,
    interpret_period,
    load_pack,
    load_project,
    management_pack_html,
    management_pack_text,
    recommend_actions,
    reconcile_streams,
)
from modules.review_schema import infer_schema
from modules.report_pdf import text_to_pdf_bytes
from ui.theme import render_page_intro


REVIEW_STATE = "review_workspace"

DISPLAY_LABELS = {
    "driver": "Driver",
    "current": "Current",
    "previous": "Previous",
    "change": "Change",
    "change_pct": "Change (%)",
    "correlation_with_outcome": "Correlation with outcome",
    "from_stream": "From stream",
    "to_stream": "To stream",
    "rows_checked": "Rows checked",
    "median_retained_pct": "Median retained (%)",
    "median_gap": "Median gap",
    "median_gap_pct": "Median gap (%)",
    "rows_outside_tolerance": "Rows outside tolerance",
    "unit_note": "Unit note",
    "median_sum": "Median sum",
    "target_sum": "Target sum",
    "median_recovery_pct": "Median recovery (%)",
    "impossible_rows": "Impossible rows",
    "median_dl": "Median downlink",
    "median_ul": "Median uplink",
    "median_total": "Median total",
    "negative_rows": "Negative rows",
    "from_value": "From value",
    "to_value": "To value",
    "row": "Row",
    "p05": "5th percentile",
    "p50": "Median",
    "p95": "95th percentile",
    "min": "Minimum",
    "max": "Maximum",
    "reviewer": "Reviewer",
    "decision": "Decision",
    "text": "Note",
    "at": "Recorded",
    "pack_version": "Pack version",
}


def _review_theme():
    st.markdown('<div class="rv-root"></div>', unsafe_allow_html=True)
    st.markdown(
        """
<style>
.stApp:has(.rv-root), [data-testid="stAppViewContainer"]:has(.rv-root),
.main:has(.rv-root), .main .block-container:has(.rv-root) {
 background:#081321 !important; color:#e6edf5 !important;
}
.main:has(.rv-root) h1, .main:has(.rv-root) h2, .main:has(.rv-root) h3,
.main:has(.rv-root) h4, .main:has(.rv-root) label, .main:has(.rv-root) p,
.main:has(.rv-root) [data-testid="stMarkdownContainer"],
.main:has(.rv-root) [data-testid="stMarkdownContainer"] p,
.main:has(.rv-root) [data-testid="stMarkdownContainer"] li,
.main:has(.rv-root) [data-testid="stWidgetLabel"],
.main:has(.rv-root) [data-testid="stWidgetLabel"] *,
.main:has(.rv-root) [data-testid="stCaptionContainer"],
.main:has(.rv-root) [data-testid="stCaptionContainer"] p {color:#e6edf5 !important;}
.main:has(.rv-root) [data-testid="stCaptionContainer"] p {color:#a9b9cc !important;}
.main:has(.rv-root) .da-page-intro, .main:has(.rv-root) .da-app-header {
 background:#101f33 !important; border-color:#29405b !important;
}
html body .stApp:has(.rv-root) .main h1,
html body .stApp:has(.rv-root) .main h2,
html body .stApp:has(.rv-root) .main h3,
html body .stApp:has(.rv-root) .main .da-page-intro h1,
html body .stApp:has(.rv-root) .main [data-testid="stHeading"] h1,
html body .stApp:has(.rv-root) .main [data-testid="stHeading"] h2,
html body .stApp:has(.rv-root) .main [data-testid="stHeading"] h3 {
 color:#e6edf5 !important; -webkit-text-fill-color:#e6edf5 !important;
}
.main:has(.rv-root) .da-page-intro h1, .main:has(.rv-root) .da-page-intro p,
.main:has(.rv-root) .da-app-title, .main:has(.rv-root) .da-app-subtitle {
 color:#e6edf5 !important; -webkit-text-fill-color:#e6edf5 !important;
}
.main:has(.rv-root) .stSlider,
.main:has(.rv-root) .stSlider div,
.main:has(.rv-root) .stSlider span,
.main:has(.rv-root) [data-testid="stSlider"] div,
.main:has(.rv-root) [data-testid="stSlider"] span,
.main:has(.rv-root) [data-testid="stThumbValue"],
.main:has(.rv-root) [data-testid="stTickBarMin"],
.main:has(.rv-root) [data-testid="stTickBarMax"] {
 color:#e6edf5 !important; -webkit-text-fill-color:#e6edf5 !important;
}
.main:has(.rv-root) [data-testid="stTickBarMin"],
.main:has(.rv-root) [data-testid="stTickBarMax"],
.main:has(.rv-root) [data-testid="stThumbValue"] {
 background:#142840 !important; background-color:#142840 !important;
}
.main:has(.rv-root) .stPlotlyChart, .main:has(.rv-root) .js-plotly-plot,
.main:has(.rv-root) .plot-container {max-width:100% !important;}
.main:has(.rv-root) [data-testid="stMetric"] {
 background:#101f33 !important; border:1px solid #29405b !important;
}
.main:has(.rv-root) [data-testid="stMetricValue"],
.main:has(.rv-root) [data-testid="stMetricLabel"] {color:#e6edf5 !important;}
.main:has(.rv-root) [data-testid="stMetricLabel"] {
 white-space:normal !important; overflow:visible !important; text-overflow:clip !important;
}
.main:has(.rv-root) input, .main:has(.rv-root) textarea,
.main:has(.rv-root) [data-baseweb="input"], .main:has(.rv-root) [data-baseweb="base-input"] {
 background:#101f33 !important; color:#e6edf5 !important; border-color:#36516e !important;
 -webkit-text-fill-color:#e6edf5 !important;
}
.main:has(.rv-root) [data-testid="stSelectbox"] [data-baseweb="select"] > div,
.main:has(.rv-root) [data-testid="stMultiSelect"] [data-baseweb="select"] > div {
 background:#101f33 !important; color:#e6edf5 !important; border-color:#36516e !important;
}
.main:has(.rv-root) [data-testid="stSelectbox"] span,
.main:has(.rv-root) [data-testid="stSelectbox"] div {color:#e6edf5 !important; -webkit-text-fill-color:#e6edf5 !important;}
.main:has(.rv-root) .stButton > button {
 background:#142840 !important; color:#fff !important; border:1px solid #36516e !important;
}
.main:has(.rv-root) button[kind="primary"],
.main:has(.rv-root) button[data-testid="baseButton-primary"] {
 background:#1769b0 !important; color:#fff !important; border:1px solid #3b9eff !important;
}
.main:has(.rv-root) .stButton > button p, .main:has(.rv-root) .stButton > button span {color:#fff !important;}
.main:has(.rv-root) [data-testid="stAlert"] {background:#102a40 !important; color:#e6edf5 !important;}
.main:has(.rv-root) .stPlotlyChart {
 background:#101f33 !important; border:1px solid #29405b !important;
}
.main:has(.rv-root) [data-testid="stFileUploader"] {background:#101f33 !important; border-color:#36516e !important;}
.rv-table-wrap {overflow:auto; background:#101f33; border:1px solid #29405b; border-radius:12px; margin:8px 0 12px;}
.rv-table {width:100%; border-collapse:collapse; font-size:13px; color:#e6edf5;}
.rv-table th {text-align:left; background:#142840; color:#b7c6d8; font-weight:600; padding:10px 12px; white-space:nowrap;}
.rv-table td {padding:9px 12px; border-bottom:1px solid #22364d; color:#e6edf5; white-space:nowrap;}
</style>
        """,
        unsafe_allow_html=True,
    )


def _label(name) -> str:
    text = str(name)
    if text in DISPLAY_LABELS:
        return DISPLAY_LABELS[text]
    return text.replace("_", " ")


def _cell(value, column=None) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "—"
    if isinstance(value, (int,)) and not isinstance(value, bool):
        return f"{value:,}"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return html.escape(str(value))
    if column == "correlation_with_outcome":
        return f"{number:,.3f}"
    if abs(number) >= 100:
        return f"{number:,.1f}"
    return f"{number:,.2f}"


def _html_table(rows, columns=None):
    frame = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
    if frame.empty:
        return
    cols = list(columns or frame.columns)
    head = "".join(f"<th>{html.escape(_label(c))}</th>" for c in cols)
    body = []
    for rec in frame[cols].itertuples(index=False, name=None):
        body.append("<tr>" + "".join(f"<td>{_cell(v, col)}</td>" for col, v in zip(cols, rec)) + "</tr>")
    st.markdown(
        '<div class="rv-table-wrap"><table class="rv-table"><thead><tr>'
        + head + "</tr></thead><tbody>" + "".join(body) + "</tbody></table></div>",
        unsafe_allow_html=True,
    )


def _dark_chart(fig):
    fig.update_layout(
        paper_bgcolor="#101f33",
        plot_bgcolor="#101f33",
        font=dict(color="#e6edf5"),
        legend=dict(bgcolor="rgba(16,31,51,0.9)", font=dict(color="#e6edf5")),
        xaxis=dict(gridcolor="#29405b", color="#e6edf5", tickfont=dict(color="#e6edf5")),
        yaxis=dict(gridcolor="#29405b", color="#e6edf5", tickfont=dict(color="#e6edf5")),
    )
    return fig


def _active_df():
    processed = st.session_state.get("processed_df")
    if isinstance(processed, pd.DataFrame) and not processed.empty:
        return processed
    original = st.session_state.get("df")
    return original if isinstance(original, pd.DataFrame) else None


def _filename():
    return st.session_state.get("uploaded_filename")


def _state():
    return st.session_state.setdefault(REVIEW_STATE, {})


def _schema(df):
    state = _state()
    token = (st.session_state.get("uploaded_file_token"), _filename(), tuple(map(str, df.columns)), len(df))
    if state.get("schema_token") != token:
        for key in ("interpretation", "finding", "finding_edited", "finding_identity", "reconciliation", "forecast", "recommendations"):
            state.pop(key, None)
        state["schema"] = infer_schema(df, _filename())
        state["schema_token"] = token
    return state["schema"]


def _need_data(page_title, intro):
    _review_theme()
    render_page_intro(page_title, intro)
    df = _active_df()
    if df is None or df.empty:
        st.warning("Upload a CSV or Excel file on Data upload first. This review uses only the uploaded table.")
        return None
    return df


def _schema_banner(schema):
    roles = schema.get("roles") or {}
    vocab = schema.get("vocab") or {}
    bits = [
        f"Inferred domain: **{html.escape(str(schema.get('domain_label', 'Uploaded operations')))}**",
        f"Primary measure: **{html.escape(str(roles.get('outcome') or vocab.get('outcome', 'none')))}**",
    ]
    if roles.get("volume"):
        bits.append(f"Volume: **{html.escape(str(roles['volume']))}**")
    if roles.get("date") or schema.get("date"):
        bits.append(f"Date: **{html.escape(str(schema.get('date')))}**")
    st.caption(" · ".join(bits) + ". Column roles come from the uploaded file, not from a fixed industry template.")
    st.caption("Labels follow the uploaded columns. Domain-specific terms appear only when those columns support them.")


def render_period_findings(df, config=None, frequency=None, selected_period=None):
    """Show an editable period finding under the existing dashboard charts."""
    if df is None or getattr(df, "empty", True):
        return
    try:
        schema = infer_schema(df, _filename())
        if config and config.get("date") and config.get("date") in df.columns:
            schema["date"] = config.get("date")
        freq = None
        if config and config.get("date"):
            freq = frequency or config.get("frequency")
        outcome = schema.get("roles", {}).get("outcome")
        result = interpret_period(
            df, schema, _filename(), frequency=freq, selected_period=selected_period, outcome=outcome,
        )
    except Exception as exc:
        st.error(f"Could not interpret the current period: {exc}")
        return

    state = _state()
    st.markdown(
        """
<style>
.rv-table-wrap {overflow:auto; background:#101f33; border:1px solid #29405b; border-radius:12px; margin:8px 0 12px;}
.rv-table {width:100%; border-collapse:collapse; font-size:13px; color:#e6edf5;}
.rv-table th {text-align:left; background:#142840; color:#b7c6d8; font-weight:600; padding:10px 12px; white-space:nowrap;}
.rv-table td {padding:9px 12px; border-bottom:1px solid #22364d; color:#e6edf5; white-space:nowrap;}
</style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="gd-section"><div class="gd-section-title">Period findings</div>'
        '<div class="gd-section-note">Compared with the previous closed period and the same period last year</div></div>',
        unsafe_allow_html=True,
    )
    if result.get("error"):
        st.markdown(
            f'<div class="gd-empty"><strong>No period finding yet</strong>{result["error"]}</div>',
            unsafe_allow_html=True,
        )
        return

    comparison = result["comparison"]
    if comparison.get("latest_partial") and not comparison.get("partial"):
        st.caption(
            "The latest period is partial, so these findings use the last complete period. "
            "A partial period is labeled when it is the one being compared."
        )
    if comparison.get("partial"):
        st.caption(
            f"{comparison.get('period_label')} is a partial period. "
            + ("The change compares the same days of the previous period." if comparison.get("same_days") else "")
        )
    previous_label = "Change vs previous year" if comparison.get("frequency") == "Yearly" else "Change vs previous"
    cards = [
        (comparison.get("outcome") or "Primary measure", _show(comparison.get("current"))),
        (previous_label, _show(comparison.get("change_pct"), suffix="%")),
        ("Pattern", comparison.get("pattern") or "—"),
    ]
    if comparison.get("frequency") != "Yearly":
        cards.insert(2, ("Change vs last year", _show(comparison.get("year_ago_change_pct"), suffix="%")))
    cards_html = ['<div class="gd-kpis">']
    for label_text, value in cards:
        cards_html.append(
            f'<div class="gd-kpi"><div class="gd-kpi-label">{html.escape(str(label_text))}</div>'
            f'<div class="gd-kpi-value" style="font-size:22px;white-space:normal">{html.escape(str(value))}</div></div>'
        )
    cards_html.append("</div>")
    st.markdown("".join(cards_html), unsafe_allow_html=True)

    drivers = result.get("drivers") or []
    if drivers:
        _html_table(drivers)
    for limit in result.get("limits") or []:
        st.caption(limit)

    generated = result.get("finding") or ""
    identity = f"{st.session_state.get('uploaded_file_token')}::{_filename()}::{comparison.get('period_label')}::{comparison.get('outcome')}"
    if state.get("finding_identity") != identity:
        state["finding_identity"] = identity
        state["finding_edited"] = False
        state["finding"] = generated
        state["finding_source"] = generated
    if state.get("finding_edited") and state.get("finding"):
        current = state["finding"]
    else:
        current = generated
        state["finding"] = generated
        state["finding_source"] = generated
    text = st.text_area(
        "Editable finding for the management pack",
        value=current,
        height=140,
        key=f"review_finding_editor_{identity}",
    )
    if text != generated:
        state["finding_edited"] = True
    state["finding"] = text
    state["interpretation"] = result
    state["schema"] = schema


def _show(value, suffix=""):
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "—"
    try:
        return f"{float(value):,.2f}{suffix}"
    except (TypeError, ValueError):
        return str(value)


def page_reconciliation():
    df = _need_data(
        "Reconciliation",
        "Close the streams, shares, and identities that this uploaded table actually contains.",
    )
    if df is None:
        return
    schema = _schema(df)
    _schema_banner(schema)
    tolerance = st.slider("Tolerance (%)", 0.5, 15.0, 5.0, key="review_recon_tol")
    if st.button("Run reconciliation", type="primary", key="review_recon_run"):
        try:
            result = reconcile_streams(df, schema, _filename(), tolerance_pct=tolerance)
        except Exception as exc:
            st.error(f"Reconciliation could not run: {exc}")
            return
        _state()["reconciliation"] = result
    result = _state().get("reconciliation")
    if not result:
        st.info("Run reconciliation to close the streams present in this file.")
        return
    if result.get("error"):
        st.error(result["error"])
        return
    st.write(result.get("summary"))
    for limit in result.get("limits") or []:
        st.caption(limit)
    if not result.get("checks"):
        st.warning("No reconciliation identity could be formed from the uploaded columns.")
        return
    for check in result["checks"]:
        st.subheader(check.get("title") or check.get("kind"))
        rows = check.get("rows")
        if rows:
            _html_table(rows)
        else:
            show = {k: v for k, v in check.items() if k not in {"kind", "title", "exceptions", "columns"}}
            _html_table([show])
        if check.get("exceptions"):
            st.caption("Rows that break the close")
            _html_table(check["exceptions"])


def page_dated_forecast():
    df = _need_data(
        "Dated forecast",
        "Forecast a mapped measure on the calendar, with a backtested uncertainty band and the chance of missing a target.",
    )
    if df is None:
        return
    schema = _schema(df)
    _schema_banner(schema)
    numbers = schema.get("numeric") or []
    if not numbers:
        st.error("This dataset has no numeric columns to forecast.")
        return
    default = schema["roles"].get("outcome")
    column = st.selectbox("Measure", numbers, index=numbers.index(default) if default in numbers else 0)
    c1, c2, c3 = st.columns(3)
    horizon = c1.slider("Horizon (periods)", 1, 18, 6)
    inferred = "Monthly"
    try:
        from modules.review_engine import detect_time_grain
        from modules.review_schema import schema_dates
        dates = schema_dates(df, schema)
        inferred = detect_time_grain(dates)
    except Exception:
        inferred = "Monthly"
    freq_options = ["Daily", "Weekly", "Monthly", "Yearly"]
    frequency = c2.selectbox("Period", freq_options, index=freq_options.index(inferred) if inferred in freq_options else 2)
    method = c3.selectbox("Method", ["exponential", "arima"])
    target = st.number_input("Target", value=0.0, format="%.4f")
    use_target = st.checkbox("Use this target", value=False)
    drivers = [None] + [c for c in numbers if c != column]
    planned_driver = st.selectbox("Condition on a planned driver (optional)", drivers, format_func=lambda v: "None" if v is None else v)
    planned_value = None
    if planned_driver:
        planned_value = st.number_input(f"Planned {planned_driver}", value=0.0, format="%.4f")
    if st.button("Run dated forecast", type="primary"):
        try:
            result = dated_forecast(
                df, schema, _filename(), column=column, horizon=horizon, frequency=frequency,
                target=target if use_target else None, planned_driver=planned_driver,
                planned_value=planned_value, method=method,
            )
        except Exception as exc:
            st.error(f"The forecast could not be calculated: {exc}")
            return
        _state()["forecast"] = result
    result = _state().get("forecast")
    if not result:
        st.info("Run the forecast to see expected, low, and high cases on the date axis.")
        return
    if result.get("error"):
        st.error(result["error"])
        return
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Expected", _show(result.get("expected")))
    m2.metric("Low", _show(result.get("low")))
    m3.metric("High", _show(result.get("high")))
    m4.metric("Miss chance", _show(result.get("miss_probability_pct"), suffix="%"))
    st.caption("Miss chance is the chance of missing the target.")
    for warning in result.get("warnings") or []:
        st.warning(warning)
    st.write(result.get("summary"))
    hist = pd.DataFrame(result.get("history") or [])
    fut = pd.DataFrame(result.get("forecast") or [])
    fig = go.Figure()
    if not hist.empty:
        fig.add_trace(go.Scatter(x=hist["date"], y=hist["value"], name="History", mode="lines", connectgaps=False))
    if not fut.empty:
        fig.add_trace(go.Scatter(x=fut["date"], y=fut["expected"], name="Forecast", mode="lines+markers"))
        fig.add_trace(go.Scatter(x=fut["date"], y=fut["high"], line=dict(width=0), showlegend=False))
        fig.add_trace(go.Scatter(x=fut["date"], y=fut["low"], fill="tonexty", name="Backtested band"))
        if result.get("target") is not None:
            fig.add_hline(
                y=result["target"],
                line_dash="dash",
                annotation_text="Target",
                annotation_position="top left",
            )
    fig.update_layout(
        title=f"{result.get('column')} dated forecast",
        xaxis_title="Date",
        yaxis_title=result.get("column"),
        height=420,
    )
    _dark_chart(fig)
    fig.update_layout(
        title=dict(text=f"{result.get('column')} dated forecast", font=dict(color="#e6edf5")),
        legend=dict(orientation="h", yanchor="top", y=-0.28, x=0, font=dict(color="#e6edf5")),
        margin=dict(l=36, r=28, t=48, b=96),
    )
    st.plotly_chart(fig, use_container_width=True)
    st.markdown(
        "<style>div[data-testid='stMetric']{overflow-wrap:anywhere} "
        "@media(max-width:768px){[data-testid='stPlotlyChart'], .js-plotly-plot, .plot-container{max-width:100% !important; overflow:hidden !important;}}</style>",
        unsafe_allow_html=True,
    )
    backtest = result.get("backtest") or {}
    st.caption(
        f"Backtest holdout {backtest.get('holdout')} periods · MAE {_show(backtest.get('mae'))} · "
        f"RMSE {_show(backtest.get('rmse'))} · coverage {_show(backtest.get('coverage'))}"
    )


def page_recommendations():
    df = _need_data(
        "Recommendations",
        "Search constrained operating changes that stay inside the historical range of the uploaded data.",
    )
    if df is None:
        return
    schema = _schema(df)
    _schema_banner(schema)
    numbers = schema.get("numeric") or []
    if len(numbers) < 2:
        st.error("Recommendations need an outcome and at least one driver column.")
        return
    outcome = schema["roles"].get("outcome")
    hold_default = schema["roles"].get("volume") or schema["roles"].get("rate")
    change_default = next((c for c in (schema["roles"].get("drivers") or []) if c != hold_default), numbers[0])
    hold_choices = [None] + [c for c in numbers if c != outcome]
    hold = st.selectbox("Hold this measure", hold_choices, index=hold_choices.index(hold_default) if hold_default in hold_choices else 0,
                        format_func=lambda v: "None" if v is None else v)
    change_choices = [c for c in numbers if c != outcome and c != hold]
    change = st.selectbox(
        "Change this driver",
        change_choices,
        index=change_choices.index(change_default) if change_default in change_choices else 0,
    )
    if st.button("Generate constrained recommendation", type="primary"):
        try:
            result = recommend_actions(df, schema, _filename(), hold_column=hold, change_column=change)
        except Exception as exc:
            st.error(f"A recommendation could not be generated: {exc}")
            return
        _state()["recommendations"] = result
    result = _state().get("recommendations")
    if not result:
        st.info("Generate a recommendation to see a change that stays inside the historical operating range.")
        return
    if result.get("error"):
        st.error(result["error"])
        return
    st.write(result.get("action"))
    st.write(result.get("expected"))
    st.info(result.get("falsify"))
    env = result.get("envelope") or {}
    if env:
        env_frame = pd.DataFrame(env).T.reset_index().rename(columns={"index": "Measure"})
        _html_table(env_frame)
    st.caption("Questions this file can support:")
    for question in result.get("questions") or []:
        st.markdown(f"- {question}")


def _current_project(df):
    state = _state()
    schema = state.get("schema") or (infer_schema(df, _filename()) if df is not None else None)
    if df is not None and not df.empty and not state.get("finding"):
        config = st.session_state.get("gd_config") or {}
        interpretation = state.get("interpretation") or interpret_period(
            df, schema, _filename(), frequency=config.get("frequency"),
        )
        state["interpretation"] = interpretation
        state["finding"] = interpretation.get("finding")
        state["schema"] = schema
    return build_project(
        df,
        filename=_filename(),
        schema=schema,
        dashboard_config=st.session_state.get("gd_config"),
        finding=state.get("finding") or (state.get("interpretation") or {}).get("finding"),
        interpretation=state.get("interpretation"),
        reconciliation=state.get("reconciliation"),
        forecast=state.get("forecast"),
        recommendations=state.get("recommendations"),
        review_notes=state.get("review_notes") or [],
        name=state.get("project_name") or _filename(),
    )


def page_project_pack():
    _review_theme()
    render_page_intro(
        "Project and pack",
        "Save the review, reopen it later, append new rows, and export a management pack without training a model.",
    )
    df = _active_df()
    if df is None or df.empty:
        st.warning("Upload data, or restore a saved project below.")
    else:
        schema = _schema(df)
        _schema_banner(schema)
        if st.button("Refresh review from the uploaded table"):
            _state()["interpretation"] = interpret_period(df, schema, _filename())
            _state()["finding"] = _state()["interpretation"].get("finding")
            _state()["reconciliation"] = reconcile_streams(df, schema, _filename())
            _state()["forecast"] = dated_forecast(df, schema, _filename())
            _state()["recommendations"] = recommend_actions(df, schema, _filename())
            st.success("Review refreshed from the uploaded data.")

        project = _current_project(df)
        payload = json.dumps(project, indent=2, default=str)
        st.download_button("Download saved project", payload, file_name="danalytica-project.json", mime="application/json")
        pack_html = management_pack_html(project)
        pack_text = management_pack_text(project)
        st.download_button("Download management pack (HTML)", pack_html, file_name="danalytica-management-pack.html", mime="text/html")
        try:
            pdf = text_to_pdf_bytes(pack_text, title="DANALYTICA management review pack")
            st.download_button("Download management pack (PDF)", pdf, file_name="danalytica-management-pack.pdf", mime="application/pdf")
        except Exception as exc:
            st.error(f"The PDF pack could not be written: {exc}")
        st.caption("The management pack uses the uploaded data, findings, reconciliation, forecast, and recommendations. A trained model is not required.")

        extra = st.file_uploader("Append newly uploaded rows", type=["csv", "xlsx", "xls"], key="review_append_file")
        if extra is not None and st.button("Append to the current project"):
            try:
                incoming = pd.read_csv(extra) if extra.name.lower().endswith(".csv") else pd.read_excel(extra)
                combined = append_new_rows(df, incoming, schema)
                st.session_state.processed_df = combined
                st.session_state.df = combined
                st.session_state.uploaded_file_token = None
                st.success(f"Project now has {len(combined):,} rows.")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not append the new file: {exc}")

    st.markdown("---")
    restored = st.file_uploader("Restore a saved project", type=["json"], key="review_restore_project")
    restore_token = None if restored is None else (restored.name, restored.size)
    if restored is not None and _state().get("restored_token") != restore_token:
        try:
            project = load_project(restored.getvalue())
        except Exception as exc:
            st.error(str(exc))
            return
        table = project.get("_table")
        if table is None:
            st.warning("This project did not embed the source table. Upload the source file, then restore again if needed.")
            return
        st.session_state.df = table
        st.session_state.processed_df = table
        st.session_state.uploaded_filename = project.get("filename") or "restored-project.csv"
        st.session_state.uploaded_file_token = None
        state = _state()
        state["restored_token"] = restore_token
        state["schema"] = project.get("schema")
        state["finding"] = project.get("finding")
        state["interpretation"] = project.get("interpretation")
        state["reconciliation"] = project.get("reconciliation")
        state["forecast"] = project.get("forecast")
        state["recommendations"] = project.get("recommendations")
        state["review_notes"] = project.get("review_notes") or []
        if project.get("dashboard_config"):
            st.session_state["gd_config"] = project["dashboard_config"]
        st.success("Project restored.")


def page_shared_review():
    _review_theme()
    render_page_intro(
        "Shared review",
        "Freeze a versioned pack so a second person can read the same findings and record agreement or a challenge.",
    )
    df = _active_df()
    state = _state()
    if df is not None and not df.empty:
        project = _current_project(df)
        if st.button("Freeze current pack", type="primary"):
            pack = freeze_pack(project, previous_pack=state.get("frozen_pack"))
            state["frozen_pack"] = pack
            st.success(f"Frozen pack version {pack['pack_version']}.")
        pack = state.get("frozen_pack")
        if pack:
            st.download_button(
                "Download frozen pack",
                json.dumps(pack, indent=2, default=str),
                file_name=f"danalytica-review-pack-v{pack['pack_version']}.json",
                mime="application/json",
            )
            st.caption(f"Pack hash {pack.get('hash', '')[:16]}… · version {pack.get('pack_version')}")
    else:
        st.info("Upload data or open a frozen pack to start a shared review.")

    uploaded = st.file_uploader("Open a frozen pack", type=["json"], key="review_open_pack")
    pack = state.get("frozen_pack")
    pack_token = None if uploaded is None else (uploaded.name, uploaded.size)
    if uploaded is not None and state.get("pack_token") != pack_token:
        try:
            pack = load_pack(uploaded.getvalue())
            state["frozen_pack"] = pack
            state["pack_token"] = pack_token
        except Exception as exc:
            st.error(str(exc))
            return
    if not pack:
        st.warning("No frozen pack is open.")
        return

    project = pack.get("project") or {}
    st.subheader(f"Pack version {pack.get('pack_version')}")
    st.write(project.get("finding") or "This pack has no written finding.")
    recon = project.get("reconciliation") or {}
    forecast = project.get("forecast") or {}
    recs = project.get("recommendations") or {}
    st.caption(recon.get("summary") or "No reconciliation in this pack.")
    st.caption(forecast.get("summary") or "No forecast in this pack.")
    st.caption(recs.get("summary") or "No recommendation in this pack.")

    notes = pack.get("review_notes") or []
    if notes:
        _html_table(notes)
    else:
        st.info("No reviewer notes yet.")

    reviewer = st.text_input("Reviewer name", key="reviewer_name")
    decision = st.radio("Decision", ["Agree", "Challenge"], horizontal=True, key="reviewer_decision")
    text = st.text_area("Reviewer note", key="reviewer_note")
    if st.button("Record reviewer note"):
        if not text.strip():
            st.error("Write a note before recording the review.")
            return
        updated = add_review_note(pack, reviewer, decision, text)
        state["frozen_pack"] = updated
        state["review_notes"] = updated.get("review_notes")
        st.success(f"Recorded. Pack is now version {updated['pack_version']}.")
        st.rerun()


def render_report_pack_section():
    """Allow the Report page to issue a management pack without a trained model."""
    df = _active_df()
    st.subheader("Management review pack")
    if df is None or df.empty:
        st.info("Upload data to export a management pack. A trained model is not required.")
        return
    project = _current_project(df)
    if not project.get("finding"):
        interpretation = interpret_period(df, project.get("schema"), _filename())
        project["finding"] = interpretation.get("finding")
        project["interpretation"] = interpretation
    st.download_button(
        "Download management pack (HTML)",
        management_pack_html(project),
        file_name="danalytica-management-pack.html",
        mime="text/html",
        key="report_management_pack_html",
    )
    st.caption("This pack is built from the uploaded table and the review findings. It does not require a trained machine-learning model.")
