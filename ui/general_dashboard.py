"""Configurable executive dashboard for uploaded operational data."""

from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json

import numpy as np
import pandas as pd
import streamlit as _streamlit

from ui.general_dashboard_selection import (
    category_summary, column_types, display_config, ensure_selection, get_selection,
    initial_columns, update_categories,
)
from ui.general_dashboard_charts import (
    CARD_CSS, build_chart, chart_title, csv_bytes, esc, excel_bytes, html_report,
    kpi_html, kpi_table,
)
from ui.general_dashboard_data import (
    AGGREGATIONS, ALERT_BASES, CHART_TYPES, DATE_FORMATS, DIRECTIONS, FREQUENCIES,
    MAX_CHARTS, MAX_KPIS, MAX_RULES, OPERATORS, RANGE_OPTIONS, SEVERITIES,
    TARGET_BASES, TARGET_SOURCES, TRENDS, Dataset, aggregate_groups, apply_filters,
    default_aggregation, default_config, evaluate_alerts, finite, fmt, inspect_columns,
    kpi_result, label, make_chart, make_kpi, next_id, normalize, reconcile_config, referenced_columns,
    summary_table, validate_config, add_record_count, alert_rule_summary, automatic_title,
    aggregated_alert_values, available_periods, breakdown_table, is_partial, period_label, period_start, reporting_scope,
    source_records, statistics_table, PERIOD_NOUNS, period_values,
    _parameter_aggregation, _parameter_weight,
)

class _StableWidgets:
    """Keep widget defaults stable because Streamlit includes defaults in widget IDs."""

    defaults = {
        "selectbox": "index", "radio": "index", "multiselect": "default",
        "text_input": "value", "checkbox": "value", "number_input": "value",
        "date_input": "value",
    }

    def __getattr__(self, name):
        attr = getattr(_streamlit, name)
        field = self.defaults.get(name)
        if field is None:
            return attr

        def call(*args, **kwargs):
            key = kwargs.get("key")
            if not key or field not in kwargs:
                return attr(*args, **kwargs)
            saved = _streamlit.session_state.setdefault("gd_widget_defaults", {})
            options = args[1] if len(args) > 1 else kwargs.get("options")
            signature = repr(list(options)) if options is not None else None
            exists = key in _streamlit.session_state
            previous = saved.get(key)
            if exists and previous is not None and previous[0] == signature:
                kwargs[field] = copy.deepcopy(previous[1])
            else:
                saved[key] = (signature, copy.deepcopy(kwargs[field]))
            return attr(*args, **kwargs)

        return call


st = _StableWidgets()

STATE = "gd_config"
VIEWS = ["Overview", "Breakdown & data", "Alerts", "Configure", "Export"]


def _key(name: str) -> str:
    return f"gd_{st.session_state.get('gd_revision', 0)}_{name}"


def _bump():
    st.session_state["gd_revision"] = st.session_state.get("gd_revision", 0) + 1
    st.session_state.pop("gd_widget_defaults", None)


def _replace(config: dict):
    st.session_state[STATE] = config
    _bump()


def _select(title, options, obj, field, key, optional=False, none_label="None", help=None, format_func=None):
    options = list(options)
    if optional:
        options = [None] + [o for o in options if o is not None]
    current = obj.get(field)
    if current not in options:
        if optional and current is not None:
            # Preserve an existing mapping even if it is no longer in the preferred list.
            options.append(current)
        else:
            current = options[0] if options else None
    if not options:
        return None

    def display(v):
        if v is None:
            return none_label
        return format_func(v) if format_func else label(v)

    value = st.selectbox(title, options, index=options.index(current), key=_key(key),
                         format_func=display, help=help)
    obj[field] = value
    return value


def _multi(title, options, obj, field, key, max_selections=None, help=None):
    options = list(options)
    current = [v for v in (obj.get(field) or [])]
    for v in current:
        if v not in options:
            options.append(v)
    value = st.multiselect(title, options, default=current, key=_key(key),
                           format_func=label, max_selections=max_selections, help=help)
    obj[field] = list(value)
    return list(value)


def _text(title, obj, field, key, max_chars=120, placeholder=None):
    value = st.text_input(title, value=obj.get(field) or "", key=_key(key),
                          max_chars=max_chars, placeholder=placeholder)
    obj[field] = value
    return value


def _check(title, obj, field, key, help=None):
    value = st.checkbox(title, value=bool(obj.get(field, False)), key=_key(key), help=help)
    obj[field] = bool(value)
    return value


def _number(title, obj, field, key, help=None):
    current = obj.get(field)
    value = st.number_input(title, value=float(current) if finite(current) else 0.0,
                            key=_key(key), format="%.4f", help=help)
    obj[field] = float(value)
    return value


def _css():
    st.markdown(
        """
<style>
.stApp:has(.gd-root), [data-testid="stAppViewContainer"]:has(.gd-root),
.main:has(.gd-root), .main .block-container:has(.gd-root) {
 background: #081321 !important; color: #e6edf5 !important;
}
.main .block-container:has(.gd-root) {max-width: 1560px !important; padding-top: 1.4rem !important;}
.main:has(.gd-root) .da-app-header {display:none;}
.main:has(.gd-root) h1, .main:has(.gd-root) h2, .main:has(.gd-root) h3,
.main:has(.gd-root) h4, .main:has(.gd-root) label, .main:has(.gd-root) p,
.main:has(.gd-root) [data-testid="stMarkdownContainer"],
.main:has(.gd-root) [data-testid="stMarkdownContainer"] p,
.main:has(.gd-root) [data-testid="stMarkdownContainer"] li,
.main:has(.gd-root) [data-testid="stWidgetLabel"],
.main:has(.gd-root) [data-testid="stWidgetLabel"] *,
.main:has(.gd-root) [data-testid="stCaptionContainer"],
.main:has(.gd-root) [data-testid="stCaptionContainer"] p {color:#e6edf5 !important;}
.main:has(.gd-root) [data-testid="stCaptionContainer"] p {color:#a9b9cc !important;}
.gd-header {display:flex;justify-content:space-between;align-items:flex-start;gap:20px;
 background:linear-gradient(115deg,#112b47 0%,#0d1e33 62%,#0b192b 100%);
 border:1px solid #29435f;border-radius:14px;padding:22px 24px;margin-bottom:16px;}
.gd-brand {font-size:11px;letter-spacing:.16em;font-weight:700;color:#6cb8ff;margin-bottom:7px;}
.gd-title {font-size:29px;line-height:1.15;font-weight:700;color:#fff;letter-spacing:-.02em;overflow-wrap:anywhere;}
.gd-subtitle {font-size:13px;color:#b7c6d8;margin-top:8px;overflow-wrap:anywhere;}
.gd-badge {flex:0 0 auto;border:1px solid #365675;background:#10243a;border-radius:999px;
 padding:7px 12px;color:#cfe4f7;font-size:12px;white-space:nowrap;}
.gd-section {display:flex;justify-content:space-between;align-items:baseline;gap:12px;
 margin:18px 0 10px;border-bottom:1px solid #22364d;padding-bottom:8px;}
.gd-section-title {font-size:17px;font-weight:650;color:#f1f5f9;}
.gd-section-note {font-size:12px;color:#a9b9cc;text-align:right;}
.gd-chart-title {background:#101f33;border:1px solid #29405b;border-bottom:0;
 border-radius:12px 12px 0 0;padding:13px 16px 10px;color:#f1f5f9;font-size:14px;
 font-weight:650;line-height:1.35;min-height:46px;overflow-wrap:anywhere;margin-bottom:-16px;}
.gd-empty {background:#101f33;border:1px dashed #36516e;border-radius:12px;padding:28px;
 color:#c4d2e2;text-align:center;line-height:1.6;margin:10px 0;}
.gd-empty strong {display:block;color:#fff;font-size:18px;margin-bottom:6px;}
.gd-table-wrap {overflow:auto;background:#101f33;border:1px solid #29405b;border-radius:12px;margin-bottom:12px;}
.gd-table {width:100%;border-collapse:collapse;font-size:12px;color:#e6edf5;}
.gd-table th {text-align:left;background:#142840;color:#b7c6d8;font-weight:600;padding:10px 12px;
 white-space:nowrap;border-bottom:1px solid #29405b;}
.gd-table td {padding:10px 12px;border-bottom:1px solid #22364d;color:#e6edf5;white-space:nowrap;}
.gd-table tr:last-child td {border-bottom:0;}
.gd-sev {display:inline-block;border-radius:999px;padding:2px 8px;font-size:11px;font-weight:650;}
.gd-sev-Critical {background:#4b2029;color:#ffb4b4;}
.gd-sev-Warning {background:#49391b;color:#fcd784;}
.gd-sev-Information {background:#173c5c;color:#a9d8ff;}
.gd-filter-note {font-size:12px;color:#a9b9cc;margin:2px 0 12px;overflow-wrap:anywhere;}
.gd-column-order {display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 12px;}
.main:has(.gd-root) [data-testid="stMarkdownContainer"] .gd-column-chip {
 display:inline-block;background:#173450;border:1px solid #365675;border-radius:999px;
 padding:4px 10px;color:#e6edf5;font-size:12px;overflow-wrap:anywhere;}
.main:has(.gd-root) [data-baseweb="tab-list"] {background:#101f33 !important;gap:6px;padding:4px;border-radius:8px;}
.main:has(.gd-root) [data-baseweb="tab"] {background:#101f33 !important;color:#e6edf5 !important;}
.main:has(.gd-root) [data-baseweb="tab"] * {color:#e6edf5 !important;}
.main:has(.gd-root) [data-baseweb="tab"][aria-selected="true"] {background:#155da3 !important;}
.main:has(.gd-root) [data-baseweb="tab"][aria-selected="true"] * {color:#fff !important;}
@media(max-width:768px){
 .main:has(.gd-root) [data-baseweb="tab-list"] {gap:2px;padding:3px;}
 .main:has(.gd-root) [data-baseweb="tab"] {flex:1 1 0;min-width:0;height:auto;padding:6px 3px;white-space:normal;}
 .main:has(.gd-root) [data-baseweb="tab"] p {font-size:12px;line-height:1.25;white-space:normal;text-align:center;}
}
.main:has(.gd-root) [data-testid="stMarkdownContainer"] .gd-column-order .gd-column-chip {color:#e6edf5 !important;}
.main:has(.gd-root) [data-testid="stMarkdownContainer"] .gd-unit,
.main:has(.gd-root) [data-testid="stMarkdownContainer"] .gd-change span {color:#b7c6d8 !important;}
.main:has(.gd-root) .stPlotlyChart {box-sizing:border-box !important;width:100% !important;max-width:100% !important;
 background:#101f33 !important;border:1px solid #29405b !important;
 border-top:0 !important;border-radius:0 0 12px 12px !important;padding:4px 0 8px !important;
 box-shadow:none !important;margin-bottom:8px;}
.main:has(.gd-root) [data-testid="stSelectbox"] [data-baseweb="select"],
.main:has(.gd-root) [data-testid="stMultiSelect"] [data-baseweb="select"],
.main:has(.gd-root) [data-testid="stSelectbox"] [data-baseweb="select"] > div,
.main:has(.gd-root) [data-testid="stMultiSelect"] [data-baseweb="select"] > div {
 background:#101f33 !important;background-color:#101f33 !important;color:#e6edf5 !important;
 border-color:#36516e !important;}
.main:has(.gd-root) [data-testid="stSelectbox"] [data-baseweb="select"] div,
.main:has(.gd-root) [data-testid="stMultiSelect"] [data-baseweb="select"] div {
 background:transparent !important;background-color:transparent !important;color:#e6edf5 !important;
 -webkit-text-fill-color:#e6edf5 !important;}
.main:has(.gd-root) [data-testid="stSelectbox"] [data-baseweb="select"] > div,
.main:has(.gd-root) [data-testid="stMultiSelect"] [data-baseweb="select"] > div {
 background:#101f33 !important;background-color:#101f33 !important;}
.main:has(.gd-root) [data-testid="stSelectbox"] span,
.main:has(.gd-root) [data-testid="stMultiSelect"] span,
.main:has(.gd-root) [data-testid="stSelectbox"] input,
.main:has(.gd-root) [data-testid="stMultiSelect"] input {
 color:#e6edf5 !important;-webkit-text-fill-color:#e6edf5 !important;}
.main:has(.gd-root) [data-testid="stSelectbox"] svg,
.main:has(.gd-root) [data-testid="stMultiSelect"] svg {fill:#b7c6d8 !important;color:#b7c6d8 !important;}
.main:has(.gd-root) [data-testid="stMultiSelect"] [data-baseweb="tag"] {
 background:#1d3c5d !important;border-color:#365c80 !important;}
.main:has(.gd-root) input, .main:has(.gd-root) textarea {
 background:#101f33 !important;color:#e6edf5 !important;border-color:#36516e !important;
 -webkit-text-fill-color:#e6edf5 !important;}
.main:has(.gd-root) [data-baseweb="input"], .main:has(.gd-root) [data-baseweb="base-input"],
.main:has(.gd-root) [data-testid="stNumberInput"] button {
 background:#101f33 !important;color:#e6edf5 !important;border-color:#36516e !important;}
.main:has(.gd-root) .stButton > button,
.main:has(.gd-root) button[data-testid="baseButton-secondary"] {
 background:#142840 !important;color:#e6edf5 !important;border:1px solid #36516e !important;}
.main:has(.gd-root) button[data-testid="baseButton-primary"],
.main:has(.gd-root) button[kind="primary"] {
 background:#1769b0 !important;color:#fff !important;border:1px solid #3b9eff !important;}
.main:has(.gd-root) .stButton > button p,
.main:has(.gd-root) .stButton > button span {color:#fff !important;}
.main:has(.gd-root) div[data-testid="stExpander"] {
 background:#0d1b2d !important;border:1px solid #29405b !important;}
.main:has(.gd-root) .streamlit-expanderHeader,
.main:has(.gd-root) div[data-testid="stExpander"] summary {
 background:#101f33 !important;color:#e6edf5 !important;border-color:#29405b !important;}
.main:has(.gd-root) div[data-testid="stExpander"] summary * {color:#e6edf5 !important;}
.main:has(.gd-root) [data-testid="stFileUploader"] {
 background:#101f33 !important;border-color:#36516e !important;}
.main:has(.gd-root) [data-testid="stFileUploader"] section {background:#101f33 !important;}
.main:has(.gd-root) [data-testid="stFileUploader"] span,
.main:has(.gd-root) [data-testid="stFileUploader"] small {color:#c4d2e2 !important;}
.main:has(.gd-root) [data-testid="stForm"] {border-color:#29405b !important;background:#0d1b2d !important;}
.main:has(.gd-root) hr {background:#22364d !important;margin:1rem 0 !important;}
.main:has(.gd-root) [data-testid="stRadio"] [role="radiogroup"] {gap:6px;flex-wrap:wrap;}
.main:has(.gd-root) [data-testid="stRadio"] label[data-baseweb="radio"] {
 background:#101f33 !important;border:1px solid #405a76 !important;border-radius:8px !important;
 padding:7px 13px !important;margin:0 !important;cursor:pointer;min-height:38px;
 align-items:center;transition:background .12s,border-color .12s;}
.main:has(.gd-root) [data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child {
 box-sizing:border-box !important;width:16px !important;height:16px !important;min-width:16px !important;
 border:2px solid #a9bdd2 !important;border-radius:50% !important;background:transparent !important;
 display:flex !important;align-items:center;justify-content:center;margin-right:8px !important;}
.main:has(.gd-root) [data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child > div {
 background:transparent !important;width:6px !important;height:6px !important;border-radius:50% !important;}
.main:has(.gd-root) [data-testid="stRadio"] label[data-baseweb="radio"]:hover {
 background:#19324e !important;border-color:#79bfff !important;}
.main:has(.gd-root) [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {
 background:#155da3 !important;border-color:#8dccff !important;box-shadow:0 0 0 1px #8dccff inset;}
.main:has(.gd-root) [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) > div:first-child {
 background:#fff !important;border-color:#fff !important;}
.main:has(.gd-root) [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) > div:first-child > div {
 background:#155da3 !important;}
.main:has(.gd-root) [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) p {
 color:#fff !important;font-weight:700 !important;}
.main:has(.gd-root) [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:focus-visible),
.main:has(.gd-root) [data-testid="stCheckbox"] label:has(input:focus-visible) {
 outline:3px solid #f5c451 !important;outline-offset:2px;}

.main:has(.gd-root) [data-testid="stCheckbox"] label[data-baseweb="checkbox"] > span:first-child {
 box-sizing:border-box !important;width:18px !important;height:18px !important;min-width:18px !important;
 border:2px solid #a9bdd2 !important;border-radius:4px !important;background:#101f33 !important;
 color:#fff !important;position:relative;}
.main:has(.gd-root) [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:has(input:checked) > span:first-child {
 background:#1970bd !important;border-color:#8dccff !important;}
.main:has(.gd-root) [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:has(input:checked) > span:first-child::after {
 content:"";position:absolute;left:4px;top:0px;width:4px;height:9px;
 border:solid #fff;border-width:0 2px 2px 0;transform:rotate(45deg);}

.main:has(.gd-root) .stButton > button:disabled,
.main:has(.gd-root) [data-testid="stDownloadButton"] > button:disabled {
 background:#101b2a !important;border-color:#2b3d52 !important;opacity:1 !important;cursor:not-allowed;}
.main:has(.gd-root) .stButton > button:disabled p,
.main:has(.gd-root) [data-testid="stDownloadButton"] > button:disabled p {color:#91a3b8 !important;}
.main:has(.gd-root) .stButton > button:not(:disabled):hover {
 border-color:#8dccff !important;background:#1c4269 !important;}
.main:has(.gd-root) button:focus-visible {outline:3px solid #f5c451 !important;outline-offset:2px;}
.main:has(.gd-root) input::placeholder {
 color:#a9b9cc !important;-webkit-text-fill-color:#a9b9cc !important;opacity:1 !important;}
.main:has(.gd-root) [data-testid="stTooltipIcon"] svg,
.main:has(.gd-root) [data-testid="tooltipHoverTarget"] svg {color:#c0cede !important;fill:none !important;stroke:#c0cede !important;}
.main:has(.gd-root) input, .main:has(.gd-root) select {color-scheme:dark;}
body:has(.gd-root):has(.main [data-testid="stSelectbox"] input[aria-expanded="true"]) [data-baseweb="popover"] [role="option"][aria-selected="true"] {
 background:#b5ddf2 !important;font-weight:700 !important;box-shadow:inset 4px 0 0 #155da3;}
body:has(.gd-root):has(.main [data-testid="stSelectbox"] input[aria-expanded="true"]) [data-baseweb="popover"] [role="option"][aria-selected="true"]::after {
 content:"✓";margin-left:auto;padding-left:12px;color:#000 !important;-webkit-text-fill-color:#000 !important;}
body:has(.gd-root) [data-baseweb="calendar"] [role="gridcell"][aria-label^="Selected"] {
 background:#155da3 !important;border-radius:50%;font-weight:700 !important;}
body:has(.gd-root) [data-baseweb="calendar"] [role="gridcell"][aria-label^="Selected"],
body:has(.gd-root) [data-baseweb="calendar"] [role="gridcell"][aria-label^="Selected"] * {
 color:#fff !important;-webkit-text-fill-color:#fff !important;}
body:has(.gd-root) [data-baseweb="calendar"] [role="gridcell"][aria-label^="Selected"]::after {
 background:#155da3 !important;border-color:#155da3 !important;}
body:has(.gd-root) [data-baseweb="popover"] [data-baseweb="menu"] li:not([role="option"]),
body:has(.gd-root) [data-baseweb="popover"] [role="listbox"] li:not([role="option"]) {
 color:#243b53 !important;-webkit-text-fill-color:#243b53 !important;}
.main:has(.gd-root) [data-testid="stMultiSelect"] svg[aria-label="Clear all"] path,
.main:has(.gd-root) [data-testid="stSelectbox"] svg[aria-label="Clear value"] path {
 fill:#c0cede !important;color:#c0cede !important;}
body:has(.gd-root) [data-baseweb="calendar"] [role="presentation"] [alt] {
 color:#243b53 !important;-webkit-text-fill-color:#243b53 !important;}
.main:has(.gd-root) [data-testid="InputInstructions"],
.main:has(.gd-root) [data-testid="InputInstructions"] * {
 color:#b7c6d8 !important;-webkit-text-fill-color:#b7c6d8 !important;}
.main:has(.gd-root) [data-testid="stMultiSelect"] [data-baseweb="tag"] {
 background:#1d446d !important;border:1px solid #527fa9 !important;max-width:100% !important;}
.main:has(.gd-root) [data-testid="stMultiSelect"] [data-baseweb="tag"] span {
 max-width:none !important;}
.main:has(.gd-root) [data-testid="stMultiSelect"] [data-baseweb="tag"] svg,
.main:has(.gd-root) [data-testid="stMultiSelect"] [data-baseweb="tag"] svg path {
 fill:#e6edf5 !important;color:#e6edf5 !important;}
.main:has(.gd-root) [data-testid="stMarkdownContainer"] .gd-change .gd-partial {
 color:#fcd784 !important;-webkit-text-fill-color:#fcd784 !important;}
.main:has(.gd-root) [data-testid="stMarkdownContainer"] .gd-sev {font-size:12px;}
.main:has(.gd-root) [data-testid="stMarkdownContainer"] .gd-sev-Critical {
 color:#ffb4b4 !important;-webkit-text-fill-color:#ffb4b4 !important;}
.main:has(.gd-root) [data-testid="stMarkdownContainer"] .gd-sev-Warning {
 color:#fcd784 !important;-webkit-text-fill-color:#fcd784 !important;}
.main:has(.gd-root) [data-testid="stMarkdownContainer"] .gd-sev-Information {
 color:#a9d8ff !important;-webkit-text-fill-color:#a9d8ff !important;}
.main:has(.gd-root) [data-testid="stAlert"] [data-baseweb="notification"] {
 background:#102a40 !important;border:1px solid #3b9eff !important;color:#e6edf5 !important;}
.main:has(.gd-root) [data-testid="stAlert"] [data-baseweb="notification"]:has([data-testid="stNotificationContentSuccess"]) {
 background:#102f2b !important;border-color:#3f9d78 !important;}
.main:has(.gd-root) [data-testid="stAlert"] [data-baseweb="notification"]:has([data-testid="stNotificationContentWarning"]) {
 background:#382e1b !important;border-color:#b89542 !important;}
.main:has(.gd-root) [data-testid="stAlert"] [data-baseweb="notification"]:has([data-testid="stNotificationContentError"]) {
 background:#3d2029 !important;border-color:#d76b75 !important;}
.main:has(.gd-root) [data-testid="stAlert"] [data-testid="stMarkdownContainer"] p {
 color:#f1f5f9 !important;-webkit-text-fill-color:#f1f5f9 !important;}
@media(max-width:768px){
 .gd-header {padding:16px;flex-direction:column;gap:10px;}
 .gd-title {font-size:23px;}
 .gd-section {align-items:flex-start;flex-direction:column;gap:3px;}
 .gd-section-note {text-align:left;}
 .gd-chart-title {min-height:0;}
}
"""
        + CARD_CSS
        + "</style>",
        unsafe_allow_html=True,
    )


def _section(title, note=""):
    st.markdown(
        f'<div class="gd-section"><div class="gd-section-title">{esc(title)}</div>'
        f'<div class="gd-section-note">{esc(note)}</div></div>',
        unsafe_allow_html=True,
    )


def _empty(title, message):
    st.markdown(f'<div class="gd-empty"><strong>{esc(title)}</strong>{esc(message)}</div>',
                unsafe_allow_html=True)


def _header(title, subtitle, badge="Uploaded data"):
    st.markdown(
        f'<div class="gd-root gd-header"><div><div class="gd-brand">DANALYTICA · GENERAL DASHBOARD</div>'
        f'<div class="gd-title">{esc(title)}</div><div class="gd-subtitle">{esc(subtitle)}</div></div>'
        f'<div class="gd-badge">{esc(badge)}</div></div>',
        unsafe_allow_html=True,
    )


def _table(df: pd.DataFrame, limit=100):
    view = df.head(limit)
    head = "".join(f"<th>{esc(c)}</th>" for c in view.columns)
    rows = []
    for row in view.itertuples(index=False, name=None):
        cells = []
        for c, v in zip(view.columns, row):
            if v is None or pd.isna(v):
                text = "—"
            elif isinstance(v, (float, np.floating)):
                text = fmt(v)
            elif isinstance(v, (int, np.integer)) and not isinstance(v, (bool, np.bool_)):
                text = f"{v:,}"
            else:
                text = str(v)
            content = esc(text)
            if c == "Severity" and text in SEVERITIES:
                content = f'<span class="gd-sev gd-sev-{text}">{content}</span>'
            cells.append(f"<td>{content}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    st.markdown(
        f'<div class="gd-table-wrap"><table class="gd-table"><thead><tr>{head}</tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>',
        unsafe_allow_html=True,
    )
    if len(df) > limit:
        st.caption(f"Showing {limit:,} of {len(df):,} rows. Export the dashboard data to download every row.")


def _upload_panel():
    from modules.prep_recipe import content_token, excel_sheet_names, read_uploaded_table

    uploaded = st.file_uploader(
        "Upload a CSV or Excel file", type=["csv", "xlsx", "xls"], key="gd_upload",
        help="The file becomes the active dataset for all DANALYTICA pages.",
    )
    if uploaded is None:
        return
    loaded = False
    try:
        sheets = excel_sheet_names(uploaded)
        sheet = st.selectbox("Excel sheet", sheets, key="gd_upload_sheet") if sheets else 0
        if st.button("Load dataset", type="primary", key="gd_load_upload"):
            frame = read_uploaded_table(uploaded, sheet_name=sheet)
            if frame.empty:
                raise ValueError("The uploaded file contains no data rows.")
            token = content_token(uploaded, extra=sheet) if sheets else content_token(uploaded)
            st.session_state.df = frame.copy()
            st.session_state.processed_df = frame.copy()
            st.session_state.aggregated_df = None
            st.session_state.uploaded_filename = uploaded.name
            st.session_state.uploaded_file_token = token
            st.session_state.prep_recipe_steps = []
            st.session_state.recipe_join_tables = {}
            st.session_state.pop("data_profile", None)
            st.session_state.pop(STATE, None)
            _bump()
            loaded = True
    except Exception as exc:
        st.error(f"Could not load the file: {exc}")
    if loaded:
        st.rerun()


def _source():
    processed = st.session_state.get("processed_df")
    if isinstance(processed, pd.DataFrame):
        return processed
    original = st.session_state.get("df")
    return original if isinstance(original, pd.DataFrame) else None


def _prepare(source: pd.DataFrame):
    """Reuse preparation while the cleaned dataset is unchanged."""
    try:
        hashed = pd.util.hash_pandas_object(source, index=True, categorize=True).to_numpy()
        digest = hashlib.blake2b(hashed.tobytes(), digest_size=16)
        digest.update(repr(list(map(str, source.columns))).encode())
        digest.update(repr(list(map(str, source.dtypes))).encode())
        fingerprint = digest.hexdigest()
    except (TypeError, ValueError):
        fingerprint = None
    cached = st.session_state.get("gd_prepared")
    if fingerprint is not None and cached is not None and cached[0] == fingerprint:
        return cached[1], cached[2]
    df = normalize(source)
    info = inspect_columns(df)
    df, info = add_record_count(df, info)
    st.session_state["gd_prepared"] = (fingerprint, df, info)
    st.session_state.pop("gd_dataset", None)
    return df, info


def _dataset(df, config):
    key = (config["date"], config["frequency"], config["date_format"])
    cached = st.session_state.get("gd_dataset")
    if cached is not None and cached[0] == key and cached[1].raw is df:
        return cached[1]
    ds = Dataset.create(df, config["date"], config["frequency"], config["date_format"])
    st.session_state["gd_dataset"] = (key, ds)
    return ds


def _parse_optional(text, title):
    text = text.strip()
    if not text:
        return None
    try:
        value = float(text.replace(",", ""))
    except ValueError as exc:
        raise ValueError(f"{title} must be a number.") from exc
    if not np.isfinite(value):
        raise ValueError(f"{title} must be a finite number.")
    return value


def _filters(ds: Dataset, config: dict):
    f = config["filters"]
    errors = []
    if ds.time is not None:
        a, b, period_column = st.columns([1.7, 1, 1.25])
        period_slot = period_column.empty()
        with a:
            frequency = st.radio("Time interval", FREQUENCIES, index=FREQUENCIES.index(config["frequency"]),
                                 horizontal=True, key=_key("frequency"))
            config["frequency"] = frequency
        with b:
            choice = st.selectbox(
                "Date range", RANGE_OPTIONS, index=RANGE_OPTIONS.index(f["range"]), key=_key("range"),
                help="Relative ranges end on the latest date in the uploaded data.",
            )
            f["range"] = choice
        if f["range"] == "Custom range":
            valid = ds.time.dropna()
            if valid.empty:
                errors.append("The selected date column contains no valid dates.")
            else:
                low, high = valid.min().date(), valid.max().date()
                start = dt.date.fromisoformat(f["start"]) if f.get("start") else low
                end = dt.date.fromisoformat(f["end"]) if f.get("end") else high
                c1, c2 = st.columns(2)
                with c1:
                    start_value = st.date_input("Start date", value=start, min_value=min(low, start),
                                                max_value=max(high, start), key=_key("start"), format="YYYY-MM-DD")
                with c2:
                    end_value = st.date_input("End date", value=end, min_value=min(low, end),
                                              max_value=max(high, end), key=_key("end"), format="YYYY-MM-DD")
                f["start"] = start_value.isoformat()
                f["end"] = end_value.isoformat()

    active = sum(bool(v) for v in f["groups"].values()) + len(f["numeric"])
    shown_selection = display_config(config)
    independent_groups, independent_params = [], []
    selection = get_selection(config)
    if shown_selection is not config:
        categories = set(selection.get("categories", []))
        independent = list(selection.get("kpis") or [])
        for ch in shown_selection["charts"]:
            key = ch.get("selection_key")
            if key in selection.get("charts", {}):
                independent.extend(ch["parameters"])
                independent.extend(ch.get("secondary", []))
                independent.extend(ch.get("combined_groups", []))
                independent.extend(c for c in (ch.get("x"), ch.get("group")) if c is not None)
                independent.extend(selection["charts"][key].get("columns") or [])
        for c in dict.fromkeys(independent):
            if c not in ds.raw.columns or c == config.get("date"):
                continue
            if c in categories:
                independent_groups.append(c)
            else:
                independent_params.append(c)
    filter_groups = list(dict.fromkeys(
        (shown_selection["groups"] if "_custom_selection" in shown_selection else [])
        + independent_groups + config["groups"]
    ))
    filter_params = list(dict.fromkeys(
        (shown_selection["parameters"] if "_custom_selection" in shown_selection else [])
        + independent_params + config["parameters"]
    ))
    if shown_selection is not config:
        filter_groups = list(dict.fromkeys(filter_groups + [g for g, v in f["groups"].items() if v]))
        filter_params = list(dict.fromkeys(filter_params + [r["parameter"] for r in f["numeric"]]))
    with st.expander(f"Group and parameter filters ({active} active)" if active else "Group and parameter filters",
                     expanded=bool(active)):
        if filter_groups:
            groups = filter_groups
            if shown_selection is not config and len(filter_groups) > 12:
                picker = _key("additional_filter_groups")
                additional = [g for g in st.session_state.get(picker, []) if g in filter_groups]
                if picker in st.session_state and list(st.session_state[picker]) != additional:
                    st.session_state[picker] = additional
                additional = st.multiselect(
                    "Additional category filters", filter_groups, key=picker, format_func=label,
                    max_selections=12, placeholder="Search for a category to filter",
                    help="The first 12 categories and all active filters are shown. Choose other categories here.",
                )
                visible = set(filter_groups[:12]) | set(additional) | {
                    g for g, v in f["groups"].items() if v
                }
                groups = [g for g in filter_groups if g in visible]
            # Render in rows to keep filters compact.
            for i in range(0, len(groups), 3):
                cols = st.columns(min(3, len(groups) - i))
                for col_ui, g in zip(cols, groups[i:i + 3]):
                    with col_ui:
                        counts = ds.cat(g).value_counts()
                        options = list(counts.index[:1000])
                        selected = list(f["groups"].get(g, []))
                        for v in selected:
                            if v not in options:
                                options.append(v)
                        values = st.multiselect(
                            label(g), options, default=selected, key=_key(f"filter_group_{g}"),
                            placeholder="All values", help="Leave empty to include all values.",
                        )
                        if values:
                            f["groups"][g] = list(values)
                        else:
                            f["groups"].pop(g, None)
                        if len(counts) > 1000:
                            st.caption(f"{label(g)}: the 1,000 most frequent values are available.")
        else:
            st.caption("Map grouping columns under Configure → Columns and layout to filter by region, department, product, or another category.")

        remove = None
        for r in f["numeric"]:
            rid = r["id"]
            c1, c2, c3, c4 = st.columns([2, 1, 1, 0.8])
            with c1:
                _select("Filter parameter", filter_params, r, "parameter", f"nf_p_{rid}")
            with c2:
                minimum = st.text_input("Minimum", value="" if r.get("min") is None else str(r["min"]),
                                        key=_key(f"nf_min_{rid}"), placeholder="No minimum")
            with c3:
                maximum = st.text_input("Maximum", value="" if r.get("max") is None else str(r["max"]),
                                        key=_key(f"nf_max_{rid}"), placeholder="No maximum")
            with c4:
                st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
                if st.button("Remove", key=_key(f"nf_remove_{rid}")):
                    remove = rid
            try:
                r["min"] = _parse_optional(minimum, f"Minimum for {label(r['parameter'])}")
                r["max"] = _parse_optional(maximum, f"Maximum for {label(r['parameter'])}")
                if r["min"] is not None and r["max"] is not None and r["min"] > r["max"]:
                    errors.append(f"The minimum for {label(r['parameter'])} is greater than its maximum.")
            except ValueError as exc:
                errors.append(str(exc))
        if remove is not None:
            f["numeric"] = [r for r in f["numeric"] if r["id"] != remove]
            _bump()
            st.rerun()

        b1, b2, _ = st.columns([1, 1, 2])
        with b1:
            if st.button("Add parameter filter", key=_key("add_nf"),
                         disabled=not filter_params or len(f["numeric"]) >= 10):
                f["numeric"].append({"id": next_id(config), "parameter": filter_params[0],
                                     "min": None, "max": None})
                st.rerun()
        with b2:
            if st.button("Reset filters", key=_key("reset_filters")):
                config["filters"] = {"range": "All data", "start": None, "end": None, "groups": {}, "numeric": []}
                _bump()
                st.rerun()
    if ds.time is not None:
        current_ds = ds
        if ds.frequency != config["frequency"]:
            current_ds = Dataset(raw=ds.raw, time=ds.time, frequency=config["frequency"], cache=dict(ds.cache))
        with period_slot.container():
            _reporting_control(current_ds, config)
    else:
        _reporting_control(ds, config)
    return errors


def _reporting_control(ds: Dataset, config: dict):
    if ds.time is None:
        st.caption("This dataset has no date column, so the dashboard summarizes all filtered records. Map a date column under Configure → Columns and layout to use daily, weekly, or monthly intervals.")
        return
    try:
        filtered, _, _ = apply_filters(ds, config["filters"])
    except (ValueError, TypeError):
        filtered = ds
    periods = available_periods(filtered)
    mode = config.get("period_mode", "Latest period")
    latest = "__latest__"
    entire = "__entire__"
    dates = [p.strftime("%Y-%m-%d") for p in periods]
    options = [latest, entire] + dates[1:]

    current = latest
    if mode == "Entire filtered range":
        current = entire
    elif mode == "Selected period" and periods:
        _, _, _, chosen = reporting_scope(filtered, config)
        current = chosen.strftime("%Y-%m-%d")
        if current == dates[0]:
            current = latest

    noun = PERIOD_NOUNS[ds.frequency]

    fallback = mode == "Selected period" and bool(periods) and current == latest and (
        period_start(pd.Series([pd.Timestamp(config["selected_period"])]), ds.frequency).iloc[0] not in periods
    )

    def display(v):
        if v == latest:
            if fallback:
                return f"Latest {noun} — {period_label(periods[0], ds.frequency)} (selected {noun} unavailable)"
            return f"Latest {noun}" + (f" — {period_label(periods[0], ds.frequency)}" if periods else "")
        if v == entire:
            return "Entire filtered range"
        return period_label(pd.Timestamp(v), ds.frequency)

    # The options change with the interval; keep the selected meaning in the dashboard configuration.
    key = _key(f"reporting_{ds.frequency}")

    def changed():
        selected = _streamlit.session_state.get(key)
        c = _streamlit.session_state[STATE]
        if selected == latest:
            c["period_mode"], c["selected_period"] = "Latest period", None
        elif selected == entire:
            c["period_mode"], c["selected_period"] = "Entire filtered range", None
        elif selected is not None:
            c["period_mode"], c["selected_period"] = "Selected period", selected

    if key in st.session_state and st.session_state[key] != current:
        st.session_state[key] = current
    st.selectbox(
        "Reporting period", options, index=options.index(current), format_func=display, key=key,
        on_change=changed,
        help="KPI cards, targets, category comparisons, and alerts use this period. Trend charts, distributions, and period statistics show the filtered date range grouped by the selected time interval.",
    )


def _title_editor(df, config):
    auto = automatic_title(df, config, st.session_state.get("uploaded_filename"))
    with st.expander("Edit dashboard title", expanded=False):
        current = auto if config.get("title_mode", "Custom") == "Automatic" else config["title"]
        key = _key("dashboard_title")

        def changed():
            value = _streamlit.session_state.get(key, "").strip()
            c = _streamlit.session_state[STATE]
            if not value:
                c["title_mode"] = "Automatic"
            else:
                c["title_mode"] = "Custom"
                c["title"] = value[:120]

        if key in st.session_state and st.session_state[key] != current:
            st.session_state[key] = current
        st.text_input(
            "Dashboard title", value=current, key=key, max_chars=120, on_change=changed,
            help="Enter a custom title and press Enter. Clear the field to use the automatic title.",
        )
        if config.get("title_mode") == "Automatic":
            st.caption("The title is generated automatically from your data.")
        else:
            st.caption(f"Custom title. Automatic title: {auto}")
        if st.button("Restore automatic title", key=_key("restore_title"),
                     disabled=config.get("title_mode") == "Automatic"):
            config["title_mode"] = "Automatic"
            config["title"] = auto
            _bump()
            st.rerun()


def _filter_description(config, start, end):
    f = config["filters"]
    parts = []
    if start is not None and end is not None:
        parts.append(f"{pd.Timestamp(start):%d %b %Y} – {pd.Timestamp(end):%d %b %Y}")
    for g, values in f["groups"].items():
        if values:
            shown = ", ".join(values[:5]) + (f" +{len(values)-5}" if len(values) > 5 else "")
            parts.append(f"{label(g)}: {shown}")
    for r in f["numeric"]:
        bounds = []
        if r.get("min") is not None:
            bounds.append(f"≥ {fmt(r['min'])}")
        if r.get("max") is not None:
            bounds.append(f"≤ {fmt(r['max'])}")
        if bounds:
            parts.append(f"{label(r['parameter'])} {' and '.join(bounds)}")
    return "; ".join(parts) if parts else "All records"


def _compute_kpis(full, filtered, config, start, end):
    # Compare with the preceding period using the same non-date filters.
    comparison = filtered
    if full.time is not None:
        other = dict(config["filters"])
        other["range"] = "All data"
        comparison, _, _ = apply_filters(full, other)
    return [kpi_result(filtered, config, k, start, end, comparison=comparison) for k in config["kpis"]]


def _render_chart(ds, config, ch, start, end):
    title = chart_title(ch, ds, config)
    st.markdown(f'<div class="gd-chart-title">{esc(title)}</div>', unsafe_allow_html=True)
    try:
        fig, notes = build_chart(ds, config, ch, start, end)
    except (ValueError, TypeError, KeyError, IndexError) as exc:
        fig, notes = None, [f"Could not draw this chart: {exc}"]
    if fig is not None:
        st.plotly_chart(fig, use_container_width=True, theme=None, key=_key(f"chart_plot_{ch['id']}"),
                        config={"displaylogo": False, "responsive": True,
                                "toImageButtonOptions": {"format": "png", "filename": "danalytica-chart"}})
    else:
        st.markdown(
            f'<div class="gd-empty" style="margin-top:0;border-radius:0 0 12px 12px;">{esc(" ".join(notes))}</div>',
            unsafe_allow_html=True,
        )
        return
    for note in notes:
        st.caption(note)


def _chart_grid(ds, config, start, end):
    charts = config["charts"]
    if not charts:
        _empty("No charts configured", "Open Configure → Charts to add a chart.")
        return
    n = int(config["columns"])
    pending = []

    def flush():
        if not pending:
            return
        if len(pending) == 1:
            _render_chart(ds, config, pending[0], start, end)
        else:
            cols = st.columns(len(pending))
            for ui, ch in zip(cols, pending):
                with ui:
                    _render_chart(ds, config, ch, start, end)
        pending.clear()

    for ch in charts:
        if ch.get("wide"):
            flush()
            _render_chart(ds, config, ch, start, end)
        else:
            pending.append(ch)
            if len(pending) == n:
                flush()
    flush()


def _selection_widget(title, options, current, key, callback, types, max_selections=None, help=None):
    current = [c for c in current if c in options]
    if key in st.session_state and list(st.session_state[key]) != current:
        st.session_state[key] = list(current)

    def display(c):
        kind = "Numeric" if types.get(c) == "numeric" else "Category"
        return f"{label(c)} · {kind}"

    kwargs = {}
    if max_selections is not None:
        kwargs["max_selections"] = max_selections
    st.multiselect(title, options, default=current, format_func=display, key=key,
                   on_change=callback, args=(key,), help=help,
                   placeholder="Search and select columns", **kwargs)


def _order_controls(config, field, columns, types):
    if not columns:
        st.caption("No columns selected.")
        return
    chips = "".join(
        f'<span class="gd-column-chip">{i + 1}. {esc(label(c))}</span>'
        for i, c in enumerate(columns[:40])
    )
    if len(columns) > 40:
        chips += f'<span class="gd-column-chip">+{len(columns) - 40} more</span>'
    st.markdown(f'<div class="gd-column-order">{chips}</div>', unsafe_allow_html=True)

    state_key = _key(f"arrange_{field}")
    if state_key in st.session_state and st.session_state[state_key] not in columns:
        st.session_state[state_key] = columns[0]
    c = st.selectbox("Column to arrange", columns, format_func=label, key=state_key)
    index = columns.index(c)

    def move(action):
        cfg = _streamlit.session_state[STATE]
        s = ensure_selection(cfg)
        if field == "columns" and s["mode"] != "Custom":
            s["mode"] = "Custom"
            s["columns"] = list(columns)
        values = list(s[field] or [])
        if c not in values:
            return
        i = values.index(c)
        if action == "remove":
            values.pop(i)
        else:
            j = {"top": 0, "up": max(0, i - 1), "down": min(len(values) - 1, i + 1),
                 "bottom": len(values) - 1}[action]
            values.insert(j, values.pop(i))
        s[field] = values
        update_categories(cfg, types)
        st_key = state_key
        if action == "remove" and values:
            _streamlit.session_state[st_key] = values[min(i, len(values) - 1)]

    buttons = [
        ("Move to top", "top", index == 0),
        ("Move up", "up", index == 0),
        ("Move down", "down", index == len(columns) - 1),
        ("Move to bottom", "bottom", index == len(columns) - 1),
        ("Remove column", "remove", False),
    ]
    cols = st.columns(len(buttons))
    for slot, (text, action, disabled) in zip(cols, buttons):
        with slot:
            st.button(text, key=_key(f"arrange_{field}_{action}"), disabled=disabled,
                      on_click=move, args=(action,), use_container_width=True)


def _parameter_selector(df, info, config):
    types = column_types(df, info, config)
    options = list(types)
    s = get_selection(config)
    custom = s["mode"] == "Custom"
    current = [c for c in (s["columns"] if custom else initial_columns(config)) if c in types]

    def changed(key):
        cfg = _streamlit.session_state[STATE]
        sel = ensure_selection(cfg)
        previous = list(sel["columns"] if sel["mode"] == "Custom" else current)
        chosen = list(_streamlit.session_state[key])
        sel["columns"] = [c for c in previous if c in chosen] + [c for c in chosen if c not in previous]
        sel["mode"] = "Custom"
        update_categories(cfg, types)

    def set_all(values):
        cfg = _streamlit.session_state[STATE]
        sel = ensure_selection(cfg)
        previous = list(sel["columns"] if sel["mode"] == "Custom" else current)
        sel["columns"] = ([c for c in previous if c in values] + [c for c in values if c not in previous])[:400]
        sel["mode"] = "Custom"
        update_categories(cfg, types)

    def restore():
        cfg = _streamlit.session_state[STATE]
        cfg.pop("selection", None)

    with st.container():
        _selection_widget(
            "Dashboard columns and parameters", options, current, _key("selection_main"), changed, types,
            max_selections=400,
            help="Search for numeric or categorical columns. Adding or removing a column updates the whole dashboard. "
                 "The date column remains the time axis.",
        )
        mode = "Custom selection" if custom else "Automatic selection"
        independent = []
        if s.get("kpis") is not None:
            independent.append("KPI cards")
        if s.get("charts"):
            independent.append(f"{len(s['charts'])} chart{'s' if len(s['charts']) != 1 else ''}")
        note = f"{mode} · {len(current):,} of {len(options):,} columns selected"
        if independent:
            note += " · Separate choices for " + " and ".join(independent)
        st.markdown(f'<div class="gd-filter-note">{esc(note)}</div>', unsafe_allow_html=True)

        with st.expander("Reorder columns and customize KPI cards and charts", expanded=False):
            tab_order, tab_kpi, tab_chart = st.tabs(["Dashboard columns", "KPI cards", "Individual charts"])
            with tab_order:
                st.caption("The dashboard displays columns in this order. Numeric columns are aggregated; categorical columns show their most frequent values and record counts.")
                b1, b2, b3 = st.columns(3)
                with b1:
                    st.button("Select all numeric columns", key=_key("select_numeric"),
                              on_click=set_all, args=([c for c in options if types[c] == "numeric"],),
                              use_container_width=True)
                with b2:
                    st.button("Select all columns", key=_key("select_all"), on_click=set_all,
                              args=(options,), use_container_width=True)
                with b3:
                    st.button("Clear selection", key=_key("select_none"), on_click=set_all,
                              args=([],), use_container_width=True)
                _order_controls(config, "columns", current, types)
                if custom and len(current) > MAX_KPIS:
                    st.caption(f"The overview shows up to {MAX_KPIS} KPI cards and {MAX_CHARTS} charts, giving priority to the first columns while reserving space for categories. Move a column up to include it. Statistics and exports include every selected column.")

            with tab_kpi:
                separate = s.get("kpis") is not None

                def toggle_kpis():
                    cfg = _streamlit.session_state[STATE]
                    sel = ensure_selection(cfg)
                    if _streamlit.session_state[_key("selection_kpi_separate")]:
                        shown = display_config(cfg)["kpis"]
                        sel["kpis"] = list(dict.fromkeys(k["parameter"] for k in shown if k["parameter"] in types))[:MAX_KPIS]
                    else:
                        sel["kpis"] = None
                    update_categories(cfg, types)

                toggle_key = _key("selection_kpi_separate")
                if toggle_key in st.session_state and st.session_state[toggle_key] != separate:
                    st.session_state[toggle_key] = separate
                st.checkbox("Choose separate columns for KPI cards", value=separate, key=toggle_key,
                            on_change=toggle_kpis)
                if separate:
                    def kpi_changed(key):
                        cfg = _streamlit.session_state[STATE]
                        sel = ensure_selection(cfg)
                        previous = list(sel.get("kpis") or [])
                        chosen = list(_streamlit.session_state[key])
                        sel["kpis"] = [c for c in previous if c in chosen] + [c for c in chosen if c not in previous]
                        update_categories(cfg, types)

                    _selection_widget("KPI card columns", options, s["kpis"], _key("selection_kpis"),
                                      kpi_changed, types, max_selections=MAX_KPIS)
                    _order_controls(config, "kpis", list(s["kpis"]), types)
                else:
                    st.caption("KPI cards follow the dashboard selection. Enable this option to show different columns or a different order in the KPI cards.")

            with tab_chart:
                _chart_selection_controls(config, types)

        active = custom or s.get("kpis") is not None or bool(s.get("charts"))
        if active:
            st.button("Restore automatic selection", key=_key("restore_selection"), on_click=restore,
                      help="Restore the automatic columns, KPI cards, and charts. Your time interval, filters, alert rules, and title are kept.")


def _chart_selection_controls(config, types):
    shown = display_config(config)
    charts = shown["charts"]
    if shown is config:
        charts = [dict(ch, selection_key=f"chart:{ch['id']}") for ch in charts]
    s = get_selection(config)

    def add_chart():
        cfg = _streamlit.session_state[STATE]
        sel = ensure_selection(cfg)
        extras = [k for k in sel["charts"] if k.startswith("extra:")]
        if len(extras) >= 4:
            return
        n = 1
        while f"extra:{n}" in sel["charts"]:
            n += 1
        key = f"extra:{n}"
        first = [c for c in (sel["columns"] if sel["mode"] == "Custom" else initial_columns(cfg)) if c in types][:1]
        if not first and types:
            first = list(types)[:1]
        sel["charts"][key] = {"columns": first}
        update_categories(cfg, types)
        _streamlit.session_state[_key("selection_chart")] = key

    extra_count = sum(1 for k in s.get("charts", {}) if k.startswith("extra:"))
    st.button("Add a chart with separate columns", key=_key("selection_add_chart"),
              on_click=add_chart, disabled=extra_count >= 4 or not types)

    if not charts:
        st.caption("Select dashboard columns or add a chart.")
        return

    lookup = {ch["selection_key"]: ch for ch in charts}
    keys = list(lookup)

    def describe(key):
        ch = lookup[key]
        if ch.get("count_category"):
            name = f"Records by {label(ch['group'])}"
        else:
            name = ", ".join(label(p) for p in ch["parameters"][:3]) or "No columns"
        suffix = " · separate columns" if key in s.get("charts", {}) and s["charts"][key].get("columns") is not None else ""
        return f"{keys.index(key) + 1}. {name} ({ch['type']}){suffix}"

    picker = _key("selection_chart")
    if picker in st.session_state and st.session_state[picker] not in keys:
        st.session_state[picker] = keys[0]
    key = st.selectbox("Chart to customize", keys, format_func=describe, key=picker)
    ch = lookup[key]
    override = s.get("charts", {}).get(key, {})
    extra = key.startswith("extra:")
    separate = override.get("columns") is not None
    token = hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]

    def chart_override(cfg):
        return ensure_selection(cfg)["charts"].setdefault(key, {})

    def toggle():
        cfg = _streamlit.session_state[STATE]
        sel = ensure_selection(cfg)
        if _streamlit.session_state[_key(f"selection_chart_separate_{token}")]:
            cols = list(ch["parameters"])
            if ch.get("type") == "Scatter" and ch.get("x"):
                cols = [ch["x"]] + cols
            if ch.get("group") and ch["group"] in types and types[ch["group"]] == "category" and not ch.get("count_category"):
                cols.append(ch["group"])
            o = chart_override(cfg)
            o["columns"] = [c for c in dict.fromkeys(cols) if c in types][:12]
        else:
            sel["charts"].pop(key, None)
        update_categories(cfg, types)

    if not extra:
        tk = _key(f"selection_chart_separate_{token}")
        if tk in st.session_state and st.session_state[tk] != separate:
            st.session_state[tk] = separate
        st.checkbox("Choose separate columns for this chart", value=separate, key=tk, on_change=toggle)

    if separate:
        def columns_changed(widget):
            cfg = _streamlit.session_state[STATE]
            o = chart_override(cfg)
            previous = list(o.get("columns") or [])
            chosen = list(_streamlit.session_state[widget])
            o["columns"] = chosen
            previous_categories = [c for c in previous if types.get(c) == "category"]
            chosen_categories = [c for c in chosen if types.get(c) == "category"]
            if previous_categories != chosen_categories:
                for field in ("group", "clear_group", "axis"):
                    o.pop(field, None)
                if previous_categories and not chosen_categories:
                    o["clear_group"] = True
                    o["axis"] = "Time" if cfg.get("date") else "Category"
            update_categories(cfg, types)

        _selection_widget("Columns for this chart", list(types), override["columns"],
                          _key(f"selection_chart_cols_{token}"), columns_changed, types, max_selections=12)

        category_only = bool(override["columns"]) and all(types.get(c) == "category" for c in override["columns"])
        kind_options = ["Horizontal bar", "Bar", "Donut", "Pie"] if category_only else list(CHART_TYPES)

        def set_type():
            cfg = _streamlit.session_state[STATE]
            chart_override(cfg)["type"] = _streamlit.session_state[_key(f"selection_chart_type_{token}")]

        c1, c2 = st.columns(2)
        with c1:
            current_type = ch["type"] if ch["type"] in kind_options else kind_options[0]
            type_key = _key(f"selection_chart_type_{token}")
            if type_key in st.session_state and st.session_state[type_key] != current_type:
                st.session_state[type_key] = current_type
            st.selectbox("Chart type for this chart", kind_options, index=kind_options.index(current_type),
                         key=type_key, on_change=set_type)
        with c2:
            group_options = ([] if category_only else [None]) + [
                c for c in types if types[c] == "category"
            ]
            group_key = _key(f"selection_chart_group_{token}")
            current_group = ch.get("group") if ch.get("group") in types else None
            # Keep an existing grouping inherited from the automatic layout.
            if current_group is not None and current_group not in group_options:
                group_options.append(current_group)
            if group_key in st.session_state and st.session_state[group_key] != current_group:
                st.session_state[group_key] = current_group

            def set_group():
                cfg = _streamlit.session_state[STATE]
                o = chart_override(cfg)
                g = _streamlit.session_state[group_key]
                if g is None:
                    o.pop("group", None)
                    o["clear_group"] = True
                    o["axis"] = "Time" if cfg.get("date") else "Category"
                else:
                    o["group"] = g
                    o.pop("clear_group", None)
                    o["axis"] = "Category"
                update_categories(cfg, types)

            st.selectbox("Compare by category", group_options, index=group_options.index(current_group),
                         format_func=lambda c: "No grouping" if c is None else label(c),
                         key=group_key, on_change=set_group)
        st.caption("Select categorical columns together with numeric columns to compare those measurements across categories. Multiple categorical columns are combined into groups. A chart containing only categorical columns counts records.")

        if extra:
            def remove():
                cfg = _streamlit.session_state[STATE]
                ensure_selection(cfg)["charts"].pop(key, None)
                update_categories(cfg, types)
            st.button("Remove this additional chart", key=_key(f"selection_remove_chart_{token}"), on_click=remove)
    else:
        st.caption("This chart follows the dashboard selection. Enable this option to choose different columns for this chart only.")


def _scope_label(ds, config):
    if ds.time is None:
        return "All filtered records"
    _, _, _, chosen = reporting_scope(ds, config)
    if chosen is None:
        return "Entire filtered range"
    return f"{ds.frequency} · {period_label(chosen, ds.frequency)}"


def _overview(ds, config, kpis, alerts, start, end):
    scope, _, _, chosen = reporting_scope(ds, config, start, end)
    label_scope = _scope_label(ds, config)
    _section("Key performance indicators", label_scope)
    if chosen is not None and is_partial(ds, chosen, start, end):
        st.caption(f"{period_label(chosen, ds.frequency)} is a partial period. Its values and quantity targets cover only the dates included in the filtered data. Choose another reporting period above to view a complete period.")
    if kpis:
        st.markdown('<div class="gd-kpis">' + "".join(kpi_html(k) for k in kpis) + "</div>",
                    unsafe_allow_html=True)
    else:
        _empty("No KPI cards configured", "Open Configure → KPI cards to add performance indicators.")

    targets = [k for k in kpis if finite(k["target"])]
    if targets:
        _section("Target performance", label_scope)
        _table(kpi_table(targets)[["KPI", "Unit", "Value", "Target", "Variance", "Attainment (%)", "Status"]])

    _section("Performance trends and comparisons",
             f"{ds.frequency} intervals across the filtered date range · weeks start on Monday"
             if ds.time is not None else "Grouped by the selected categories")
    _chart_grid(ds, config, start, end)

    _section("Threshold alerts", f"{label_scope} · {len(alerts):,} triggered" if config["alerts"] else "No rules defined")
    _hidden_alert_note(config)
    if not config["alerts"]:
        if config.get("_hidden_alerts"):
            _empty("No alert rules for the selected columns", "Select a column with an alert rule, or add a rule under Configure → Alert rules.")
        else:
            _empty("No alert rules defined", "Add upper or lower limits under Configure → Alert rules.")
    elif not any(a.get("enabled", True) for a in config["alerts"]):
        _empty("All alert rules are disabled", "Enable a rule under Configure → Alert rules to check for threshold breaches.")
    elif alerts.empty:
        _empty("No alerts triggered", "No enabled alert rule was triggered for the reporting period.")
    else:
        _table(alerts[["Severity", "Date", "Parameter", "Group", "Value", "Condition", "Basis", "Message"]], limit=5)
        if len(alerts) > 5:
            st.caption("Open Alerts to review all triggered alerts.")


def _breakdown_state(config):
    state = st.session_state.setdefault("gd_breakdown", {})
    signature = json.dumps(config.get("_custom_selection")) if "_custom_selection" in config else None
    if state.get("_selection") != signature:
        state.clear()
        state["_selection"] = signature
    if config["groups"] and state.get("group") not in config["groups"]:
        state["group"] = config["groups"][0]
    state["parameters"] = [p for p in state.get("parameters", []) if p in config["parameters"]]
    if not state["parameters"]:
        if "_custom_selection" in config:
            state["parameters"] = config["parameters"][:12]
        else:
            state["parameters"] = [k["parameter"] for k in config["kpis"][:4]] or config["parameters"][:4]
    state.setdefault("aggregation", "Automatic")
    return state


def _breakdown(ds, config, start, end):
    scope, _, _, _ = reporting_scope(ds, config, start, end)
    label_scope = _scope_label(ds, config)
    custom = "_custom_selection" in config
    if config["groups"] and (config["parameters"] or custom):
        _section("Group comparison", label_scope)
        c1, c2, c3 = st.columns([1, 2, 1])
        state = _breakdown_state(config)
        suffix = "_" + hashlib.sha1(json.dumps(config["_custom_selection"]).encode()).hexdigest()[:10] if custom else ""
        with c1:
            group = _select("Group by", config["groups"], state, "group", "bd_group" + suffix)
        with c2:
            params = _multi("Parameters", config["parameters"], state, "parameters", "bd_params" + suffix, max_selections=12)
        with c3:
            agg_choice = _select("Aggregation", ["Automatic"] + [a for a in AGGREGATIONS if a != "Weighted mean"],
                                 state, "aggregation", "bd_agg")
        _table(breakdown_table(scope, config, group, params, agg_choice), limit=100)
    elif custom:
        _empty("No categorical columns selected",
               "Add a categorical column to Dashboard columns and parameters to compare groups.")
    else:
        _empty("No grouping columns mapped",
               "Map grouping columns under Configure → Columns and layout to compare categories such as regions, departments, or products.")

    if not custom or config["parameters"]:
        if ds.time is not None:
            _section(f"{ds.frequency} statistics", "Statistics of the aggregated periods across the filtered date range")
        else:
            _section("Statistics", "Statistics of all filtered records")
        _table(statistics_table(ds, config), limit=100)
    if custom and config["groups"]:
        _section("Category summary", label_scope)
        _table(category_summary(ds, config), limit=100)

    _section("Aggregated data", f"{ds.frequency} summary across the filtered date range"
             if ds.time is not None else "Summary of filtered records")
    _table(summary_table(ds, config, start, end), limit=100)
    records = source_records(scope, config)
    _section("Filtered records", f"{label_scope} · {len(records):,} records")
    _table(records.head(100), limit=100)
    if len(records) > 100:
        st.caption(f"Showing the first 100 of {len(records):,} filtered records.")


def _hidden_alert_note(config):
    hidden = config.get("_hidden_alerts", 0)
    if hidden:
        st.caption(f"{hidden} alert rule{'s are' if hidden != 1 else ' is'} hidden because {'their parameters are' if hidden != 1 else 'its parameter is'} not selected. "
                   "The rules are saved and will reappear when those parameters are selected again.")


def _alerts_view(config, alerts, ds=None):
    label_scope = _scope_label(ds, config) if ds is not None else "Filtered uploaded data"
    _section("Threshold alerts", label_scope)
    _hidden_alert_note(config)
    if not config["alerts"]:
        _empty("No alert rules defined", "Add upper or lower limits under Configure → Alert rules.")
        if st.button("Define alert rules", key=_key("define_alerts")):
            st.session_state["gd_view"] = "Configure"
            st.session_state["gd_config_view"] = "Alert rules"
            _bump()
            st.rerun()
        return
    counts = alerts["Severity"].value_counts() if not alerts.empty else {}
    cards = []
    for severity in SEVERITIES:
        count = int(counts.get(severity, 0)) if not alerts.empty else 0
        cards.append(
            f'<div class="gd-kpi"><div class="gd-kpi-label">{severity}</div>'
            f'<div class="gd-kpi-value">{count:,}</div></div>'
        )
    st.markdown('<div class="gd-kpis">' + "".join(cards) + "</div>", unsafe_allow_html=True)
    if ds is not None:
        scope, _, _, _ = reporting_scope(ds, config)
        _section("Alert rule results", label_scope)
        _table(alert_rule_summary(scope, config))
        if any(a.get("enabled", True) and a["basis"] == "Individual records" for a in config["alerts"]):
            st.caption("Rules that evaluate individual records check each uploaded row. Change a rule to Aggregated periods under Configure → Alert rules to evaluate daily, weekly, or monthly values.")
    severity = st.multiselect("Show severity", SEVERITIES, default=SEVERITIES, key=_key("alert_severity"))
    shown = alerts[alerts["Severity"].isin(severity)] if not alerts.empty else alerts
    if shown.empty:
        _empty("No alerts to display", "No alerts match the current reporting period, filters, and severity selection.")
    else:
        _table(shown, limit=200)
    suffix = f"-{ds.frequency.lower()}" if ds is not None and ds.time is not None else ""
    st.download_button("Download alerts (CSV)", data=csv_bytes(shown), file_name=f"danalytica-alerts{suffix}.csv",
                       mime="text/csv", key=_key("download_alerts"), disabled=shown.empty)



def _weight(obj, config, key):
    if obj.get("aggregation") == "Weighted mean":
        _select("Weight column", config["parameters"], obj, "weight", key, optional=True,
                none_label="Select a weight column",
                help="For example, weight prices by units sold or grades by processed quantity. Only positive weights are used.")
        if obj.get("weight") is None:
            st.warning("Select a weight column to calculate the weighted mean.")


def _item_controls(config, collection, index, prefix):
    items = config[collection]
    c1, c2, c3, _ = st.columns([1, 1, 1, 3])
    rid = items[index]["id"]
    with c1:
        if st.button("Move up", key=_key(f"{prefix}_up_{rid}"), disabled=index == 0):
            items[index - 1], items[index] = items[index], items[index - 1]
            _bump()
            st.rerun()
    with c2:
        if st.button("Move down", key=_key(f"{prefix}_down_{rid}"), disabled=index == len(items) - 1):
            items[index + 1], items[index] = items[index], items[index + 1]
            _bump()
            st.rerun()
    with c3:
        if st.button("Remove", key=_key(f"{prefix}_remove_{rid}")):
            items.pop(index)
            _bump()
            st.rerun()


def _edit_selection(config, collection, title, describe):
    items = config[collection]
    if not items:
        return None, None
    ids = [item["id"] for item in items]
    lookup = {item["id"]: item for item in items}
    state_key = f"gd_edit_{collection}"
    current = st.session_state.get(state_key)
    if current not in ids:
        current = ids[0]
    selected = st.selectbox(title, ids, index=ids.index(current), key=_key(f"edit_{collection}"),
                            format_func=lambda i: f"{ids.index(i) + 1}. {describe(lookup[i])}")
    st.session_state[state_key] = selected
    return ids.index(selected), lookup[selected]


def _added(config, collection, item):
    config[collection].append(item)
    st.session_state[f"gd_edit_{collection}"] = item["id"]
    _bump()
    st.rerun()


def _configure_mapping(df, info, config):
    c1, c2 = st.columns(2)
    with c1:
        date_options = list(dict.fromkeys(info["dates"] + [
            c for c in df.columns
            if c not in info["numbers"] and c not in info["dates"]
        ]))
        new_date = st.selectbox(
            "Date or time column", [None] + date_options,
            index=([None] + date_options).index(config["date"]) if config["date"] in date_options else 0,
            format_func=lambda v: "No date column" if v is None else label(v),
            key=_key("map_date"),
            help="Choose a column containing dates or timestamps. Numeric dates should first be converted to dates in Data upload.",
        )
    with c2:
        new_format = st.selectbox("Date format", DATE_FORMATS, index=DATE_FORMATS.index(config["date_format"]),
                                  key=_key("map_date_format"))

    numeric_options = [c for c in info["numbers"] if c != new_date]
    # Allow users to map additional text columns that contain mostly numeric data.
    extra = [c for c in df.columns if c not in numeric_options and c not in info["dates"] and c != new_date]
    params_default = [p for p in config["parameters"] if p != new_date]
    new_params = st.multiselect(
        "Numeric parameters", numeric_options + extra, default=params_default,
        format_func=label, key=_key("map_parameters"),
        help="Parameters available for KPI cards, charts, targets, and alerts.",
    )
    group_options = [c for c in df.columns if c != new_date]
    groups_default = [g for g in config["groups"] if g != new_date]
    new_groups = st.multiselect(
        "Grouping columns", group_options, default=groups_default, format_func=label,
        key=_key("map_groups"),
        help="For example: region, department, product, site, or category.",
    )
    _select("Charts per row", [1, 2, 3], config, "columns", "layout_columns", format_func=str)

    changed = (
        new_date != config["date"] or new_format != config["date_format"]
        or list(new_params) != config["parameters"] or list(new_groups) != config["groups"]
    )
    if changed:
        st.info("Apply the mapping to update the dashboard. Items that use removed parameters or groups will be removed or adjusted.")
    if st.button("Apply column mapping", type="primary", key=_key("apply_mapping"), disabled=not changed):
        c = copy.deepcopy(config)
        params, groups = set(new_params), set(new_groups)
        if c["date"] != new_date or c["date_format"] != new_format:
            c["filters"].update({"range": "All data", "start": None, "end": None})
            if c.get("period_mode") == "Selected period":
                c["period_mode"], c["selected_period"] = "Latest period", None
        c["date"], c["date_format"] = new_date, new_format
        c["parameters"], c["groups"] = list(new_params), list(new_groups)
        c["kpis"] = [k for k in c["kpis"] if k["parameter"] in params]
        for k in c["kpis"]:
            if k.get("weight") not in params:
                k["weight"] = None
        for ch in c["charts"]:
            ch["parameters"] = [p for p in ch["parameters"] if p in params]
            ch["secondary"] = [p for p in ch["secondary"] if p in params]
            for field in ("x", "weight"):
                if ch.get(field) not in params:
                    ch[field] = None
            if ch.get("group") not in groups:
                ch["group"] = None
        c["targets"] = [
            t for t in c["targets"]
            if t["parameter"] in params and (t["source"] != "Data column" or t.get("column") in params)
        ]
        c["alerts"] = [a for a in c["alerts"] if a["parameter"] in params]
        for a in c["alerts"]:
            if a.get("group") not in groups:
                a["group"] = None
            if a.get("weight") not in params:
                a["weight"] = None
        c["filters"]["groups"] = {g: v for g, v in c["filters"]["groups"].items() if g in groups}
        c["filters"]["numeric"] = [r for r in c["filters"]["numeric"] if r["parameter"] in params]
        _replace(c)
        st.rerun()

    st.caption("The dashboard uses the cleaned, row-level dataset. The sidebar Time Aggregation setting applies to other pages.")


def _configure_kpis(config):
    params = config["parameters"]
    if st.button("Add KPI card", key=_key("add_kpi"), disabled=not params or len(config["kpis"]) >= MAX_KPIS):
        used = {k["parameter"] for k in config["kpis"]}
        p = next((p for p in params if p not in used), params[0])
        _added(config, "kpis", make_kpi(config, p))
    index, k = _edit_selection(config, "kpis", "KPI card to edit", lambda k: k["label"] or label(k["parameter"]))
    if k is None:
        _empty("No KPI cards", "Add a KPI card to summarize a parameter.")
        return
    rid = k["id"]
    c1, c2 = st.columns(2)
    with c1:
        old = k["parameter"]
        p = _select("Parameter", params, k, "parameter", f"k_p_{rid}")
        if p != old:
            if k["label"] == label(old):
                k["label"] = label(p)
            from ui.general_dashboard_data import infer_unit
            k["unit"] = infer_unit(p)
            k["aggregation"] = default_aggregation(p)
            _bump()
            st.rerun()
        _text("Card label", k, "label", f"k_label_{rid}")
    with c2:
        _select("Aggregation", AGGREGATIONS, k, "aggregation", f"k_agg_{rid}")
        _text("Unit", k, "unit", f"k_unit_{rid}", max_chars=30)
    _weight(k, config, f"k_weight_{rid}")
    c3, c4 = st.columns(2)
    with c3:
        _select("Performance direction", DIRECTIONS, k, "direction", f"k_dir_{rid}",
                help="Controls whether an increase is shown as favourable or unfavourable.")
    with c4:
        _check("Show target for this KPI", k, "show_target", f"k_target_{rid}")
    st.caption("Define targets under Configure → Targets. A target applies to every KPI and chart for that parameter.")
    _item_controls(config, "kpis", index, "kpi")


def _configure_charts(config):
    params = config["parameters"]
    if st.button("Add chart", key=_key("add_chart"), disabled=not params or len(config["charts"]) >= MAX_CHARTS):
        ch = make_chart(config, params[:1], axis="Time" if config["date"] else "Category",
                        group=None if config["date"] else (config["groups"][0] if config["groups"] else None))
        _added(config, "charts", ch)

    def describe(ch):
        return ch["title"] or (", ".join(label(p) for p in ch["parameters"][:3]) or "New chart") + f" · {ch['type']}"

    index, ch = _edit_selection(config, "charts", "Chart to edit", describe)
    if ch is None:
        _empty("No charts", "Add a chart to display your parameters.")
        return
    rid = ch["id"]
    c1, c2 = st.columns(2)
    with c1:
        _text("Chart title", ch, "title", f"c_title_{rid}", placeholder="Automatic title")
        _select("Chart type", CHART_TYPES, ch, "type", f"c_type_{rid}")
    with c2:
        _multi("Chart parameters", params, ch, "parameters", f"c_params_{rid}", max_selections=12)
        if ch["type"] not in ("Histogram", "Box", "Scatter"):
            _select("Chart aggregation", AGGREGATIONS, ch, "aggregation", f"c_agg_{rid}")
    kind = ch["type"]
    _weight(ch, config, f"c_weight_{rid}") if kind not in ("Histogram", "Box", "Scatter") else None

    c3, c4 = st.columns(2)
    with c3:
        if kind == "Scatter":
            if ch.get("x") is None and params:
                ch["x"] = next((p for p in params if p not in ch["parameters"]), params[0])
            _select("X-axis parameter", params, ch, "x", f"c_x_{rid}")
        elif kind not in ("Histogram", "Box", "Donut", "Pie"):
            axes = ["Time", "Category"] if config["date"] else ["Category"]
            if ch["axis"] not in axes:
                ch["axis"] = axes[0]
            _select("Horizontal axis", axes, ch, "axis", f"c_axis_{rid}")
    with c4:
        group_label = "Group / category"
        _select(group_label, config["groups"], ch, "group", f"c_group_{rid}", optional=True,
                none_label="No grouping",
                help="Split a time chart into groups, or compare categories. Add grouping columns under Columns and layout.")

    if kind == "Combination":
        _multi("Secondary axis parameters", [p for p in params if p not in ch["parameters"]],
               ch, "secondary", f"c_secondary_{rid}", max_selections=6,
               help="Secondary parameters use their KPI aggregation, or an aggregation inferred from the column name.")

    c5, c6 = st.columns(2)
    with c5:
        if kind == "Scatter":
            trends = ["None", "Linear trend"]
        elif kind in ("Line", "Bar", "Stacked bar", "Area", "Stacked area", "Combination") and ch["axis"] == "Time" and config["date"]:
            trends = TRENDS
        else:
            trends = ["None"]
        if ch["trend"] not in trends:
            ch["trend"] = "None"
        _select("Trend", trends, ch, "trend", f"c_trend_{rid}")
        if ch["trend"] == "Moving average":
            ch["window"] = int(st.number_input("Moving average window (periods)", min_value=2, max_value=365,
                                               value=int(ch["window"]), step=1, key=_key(f"c_window_{rid}")))
    with c6:
        if kind not in ("Histogram", "Box", "Scatter", "Donut", "Pie", "Heatmap"):
            _check("Show targets", ch, "show_target", f"c_target_{rid}")
        _check("Full-width chart", ch, "wide", f"c_wide_{rid}")
    _item_controls(config, "charts", index, "chart")


def _configure_targets(ds, config):
    params = config["parameters"]
    shown = display_config(config)
    if "_custom_selection" in shown:
        params = list(dict.fromkeys(shown["parameters"] + config["parameters"]))
    st.caption("Targets are defined by you or read from your uploaded data. Each parameter can have one target, shared by its KPI cards and charts.")
    available = [p for p in params if p not in {t["parameter"] for t in config["targets"]}]
    if st.button("Add target", key=_key("add_target"), disabled=not available or len(config["targets"]) >= MAX_RULES):
        p = next((k["parameter"] for k in config["kpis"] if k["parameter"] in available), available[0])
        median = ds.num(p).median()
        basis = "Daily total" if default_aggregation(p) == "Sum" and config["date"] else "Constant level"
        _added(config, "targets", {
            "id": next_id(config), "parameter": p, "source": "Fixed value",
            "value": float(round(median, 4)) if finite(median) else 0.0,
            "column": None, "basis": basis,
        })
    index, t = _edit_selection(config, "targets", "Target to edit", lambda t: label(t["parameter"]))
    if t is None:
        _empty("No targets defined", "Add a target to compare actual performance with a planned value.")
        return
    rid = t["id"]
    used = {x["parameter"] for x in config["targets"] if x["id"] != rid}
    c1, c2 = st.columns(2)
    with c1:
        old_parameter = t["parameter"]
        _select("Target parameter", [p for p in params if p not in used], t, "parameter", f"t_p_{rid}")
        if t["parameter"] != old_parameter:
            p = t["parameter"]
            median = ds.num(p).median()
            t["value"] = float(round(median, 4)) if finite(median) else 0.0
            t["basis"] = "Daily total" if default_aggregation(p) == "Sum" and config["date"] else "Constant level"
            _bump()
            st.rerun()
    with c2:
        _select("Target source", TARGET_SOURCES, t, "source", f"t_source_{rid}")
    if t["source"] == "Data column":
        _select("Target column", [p for p in params if p != t["parameter"]], t, "column", f"t_col_{rid}",
                optional=True, none_label="Select a target column")
        if t["column"] is None:
            st.warning("Select the column containing target values.")
        else:
            st.caption("The target column is aggregated in the same way as the actual parameter.")
    else:
        c3, c4 = st.columns(2)
        with c3:
            _number("Target value", t, "value", f"t_value_{rid}")
        with c4:
            _select("Target basis", TARGET_BASES, t, "basis", f"t_basis_{rid}")
        if t["basis"] == "Constant level":
            st.caption("Use a constant level for percentages, prices, scores, or other rates and averages.")
        else:
            st.caption("Quantity targets apply to summed values. They cover every calendar day in the selected range, including days without uploaded records. Weekly and monthly targets are distributed evenly across calendar days.")
    if st.button("Remove target", key=_key(f"t_remove_{rid}")):
        config["targets"].pop(index)
        _bump()
        st.rerun()


def _configure_alerts(ds, config):
    shown = display_config(config)
    if "_custom_selection" not in shown:
        _configure_alert_rules(ds, config)
        return

    _hidden_alert_note(shown)
    original_alerts = list(config["alerts"])
    visible = list(shown["alerts"])
    hidden = [a for a in original_alerts if not any(a is v for v in visible)]
    original_params, original_groups, original_kpis = config["parameters"], config["groups"], config["kpis"]
    config["alerts"] = visible
    config["parameters"] = list(shown["parameters"])
    config["groups"] = list(dict.fromkeys(shown["groups"] + original_groups))
    config["kpis"] = [k for k in shown["kpis"] if not k.get("categorical")]
    try:
        _configure_alert_rules(ds, config, hidden_count=len(hidden))
    finally:
        remaining = list(config["alerts"]) + hidden
        ordered = [a for a in original_alerts if any(a is r for r in remaining)]
        ordered.extend(a for a in remaining if not any(a is o for o in ordered))
        config["alerts"] = ordered
        config["parameters"], config["groups"], config["kpis"] = original_params, original_groups, original_kpis


def _configure_alert_rules(ds, config, hidden_count=0):
    params = config["parameters"]
    st.caption("Alerts flag uploaded records or aggregated periods that cross limits you define. They do not send external notifications.")
    if st.button("Add alert rule", key=_key("add_alert"), disabled=not params or len(config["alerts"]) + hidden_count >= MAX_RULES):
        p = config["kpis"][0]["parameter"] if config["kpis"] else params[0]
        agg = _parameter_aggregation(config, p)
        weight = _parameter_weight(config, p)
        if agg == "Weighted mean" and weight is None:
            agg = default_aggregation(p)
        values = period_values(ds, p, agg, weight) if ds.time is not None else ds.num(p)
        upper = values.quantile(0.95) if len(values) else np.nan
        _added(config, "alerts", {
            "id": next_id(config), "parameter": p, "operator": "Above",
            "threshold": float(round(upper, 4)) if finite(upper) else 0.0,
            "severity": "Warning", "basis": "Aggregated periods" if ds.time is not None else "Individual records",
            "aggregation": agg, "weight": weight if agg == "Weighted mean" else None, "group": None,
            "message": "", "enabled": True,
        })
    index, a = _edit_selection(config, "alerts", "Alert rule to edit",
                               lambda a: f"{label(a['parameter'])} {a['operator'].lower()} {fmt(a['threshold'])}")
    if a is None:
        _empty("No alert rules", "Add a rule to flag values above or below an operating limit.")
        return
    rid = a["id"]
    c1, c2, c3 = st.columns(3)
    with c1:
        old_parameter = a["parameter"]
        p = _select("Alert parameter", params, a, "parameter", f"a_p_{rid}")
        if p != old_parameter:
            agg = default_aggregation(p)
            values = (aggregated_alert_values(ds, p, agg, group=a.get("group")).dropna()
                      if a["basis"] == "Aggregated periods" else ds.num(p))
            q = 0.05 if a["operator"] in ("Below", "At or below") else 0.95
            initial = values.quantile(q) if len(values) else np.nan
            a.update(aggregation=agg, weight=None,
                     threshold=float(round(initial, 4)) if finite(initial) else 0.0)
            _bump()
            st.rerun()
    with c2:
        _select("Condition", OPERATORS, a, "operator", f"a_op_{rid}")
    with c3:
        _number("Threshold", a, "threshold", f"a_threshold_{rid}")
    c4, c5, c6 = st.columns(3)
    with c4:
        _select("Severity", SEVERITIES, a, "severity", f"a_sev_{rid}")
    with c5:
        _select("Evaluate", ALERT_BASES, a, "basis", f"a_basis_{rid}",
                format_func=lambda v: "Aggregated selection" if v == "Aggregated periods" and not config["date"] else v)
    with c6:
        _select("Alert grouping", config["groups"], a, "group", f"a_group_{rid}", optional=True,
                none_label="No grouping")
    if a["basis"] == "Aggregated periods":
        _select("Alert aggregation", AGGREGATIONS, a, "aggregation", f"a_agg_{rid}")
        _weight(a, config, f"a_weight_{rid}")
        if ds.time is not None:
            st.caption(f"This rule currently checks {ds.frequency.lower()} values. The same threshold applies when you switch between daily, weekly, and monthly intervals.")
        else:
            st.caption("This rule checks the aggregated value of the filtered records, separately for each group if grouping is selected.")
    else:
        st.caption("This rule checks each uploaded record. Choose Aggregated periods to compare daily, weekly, or monthly values.")
    _text("Alert message", a, "message", f"a_message_{rid}", max_chars=200,
          placeholder="Automatic message")
    _check("Enable this alert rule", a, "enabled", f"a_enabled_{rid}")
    if st.button("Remove alert rule", key=_key(f"a_remove_{rid}")):
        config["alerts"].pop(index)
        _bump()
        st.rerun()


def _configure_save(df, info, config):
    st.caption("Save the dashboard configuration to reuse its column mapping, KPI cards, charts, targets, alerts, and filters. The configuration file contains no dataset rows.")
    st.download_button(
        "Download dashboard configuration", data=json.dumps(config, indent=2, ensure_ascii=False).encode("utf-8"),
        file_name="danalytica-dashboard-config.json", mime="application/json", key=_key("save_config"),
    )
    uploaded = st.file_uploader("Restore a dashboard configuration", type=["json"], key=_key("restore_config"))
    if uploaded is not None and st.button("Apply saved configuration", type="primary", key=_key("apply_config")):
        try:
            restored = validate_config(uploaded.getvalue(), df, reconcile_missing=True)
            original = json.loads(uploaded.getvalue())
            missing = sorted(referenced_columns(original) - set(df.columns))
            if info.get("record_count"):
                restored["_record_count"] = info["record_count"]
            else:
                restored.pop("_record_count", None)
            incomplete = [t for t in restored["targets"] if t["source"] == "Data column" and not t.get("column")]
            if incomplete:
                raise ValueError("A saved target is missing its target column.")
        except ValueError as exc:
            st.error(f"Could not restore the configuration: {exc}")
        else:
            _replace(restored)
            if missing:
                st.session_state["gd_restore_notice"] = (
                    "The saved configuration was restored without columns that are unavailable in this dataset: "
                    + ", ".join(label(c) for c in missing) + "."
                )
            st.rerun()
    st.markdown("---")
    if st.button("Reset dashboard to automatic layout", key=_key("reset_dashboard")):
        _replace(_new_config(df, info))
        st.rerun()
    st.markdown("---")
    st.markdown("**Replace dataset**")
    _upload_panel()


def _configure(df, info, ds, config):
    sections = ["Columns and layout", "KPI cards", "Charts", "Targets", "Alert rules", "Save and restore"]
    current = st.session_state.get("gd_config_view", sections[0])
    if current not in sections:
        current = sections[0]
    section = st.radio("Configuration section", sections, index=sections.index(current),
                       horizontal=True, key=_key("config_view"))
    st.session_state["gd_config_view"] = section
    if section in ("KPI cards", "Charts") and display_config(config) is not config:
        st.info("Your dashboard column selection controls the displayed KPI cards and charts. "
                "Use Dashboard columns and parameters above to change what is displayed. "
                "The settings below are kept for the automatic layout; existing KPI labels, aggregations, and units also apply to selected columns.")
    if section == "Columns and layout":
        _configure_mapping(df, info, config)
    elif section == "KPI cards":
        _configure_kpis(config)
    elif section == "Charts":
        _configure_charts(config)
    elif section == "Targets":
        _configure_targets(ds, config)
    elif section == "Alert rules":
        _configure_alerts(ds, config)
    elif section == "Save and restore":
        _configure_save(df, info, config)


def _metadata(config, ds, full, start, end):
    scope, scope_start, scope_end, chosen = reporting_scope(ds, config, start, end)
    selected = []
    if "_custom_selection" in config:
        selected = [("Selected columns", ", ".join(label(c) for c in config["_custom_selection"]) or "None")]
    return [
        ("Dashboard title", config["title"]),
        ("Dataset", str(st.session_state.get("uploaded_filename") or "Uploaded dataset")),
        ("Filters", _filter_description(config, start, end)),
        ("Records", f"{len(ds):,} of {len(full):,}"),
        ("Time interval", config["frequency"] if ds.time is not None else "No date column"),
        ("Reporting period", _scope_label(ds, config)),
        ("Reporting period records", f"{len(scope):,}"),
        ("Trends, distributions, and statistics",
         f"{ds.frequency} periods across the filtered date range" if ds.time is not None else "Filtered records"),
        ("Source", "Uploaded data; not a live feed"),
    ] + selected


def _export_breakdown(ds, config, start, end):
    if not config["groups"]:
        return None
    state = _breakdown_state(config)
    scope, _, _, _ = reporting_scope(ds, config, start, end)
    return breakdown_table(scope, config, state["group"], state["parameters"], state["aggregation"])


def _export(ds, full, config, kpis, alerts, start, end):
    _section("Export dashboard", "Exports reflect the current time interval, reporting period, and filters")
    st.caption("The HTML report is self-contained and opens offline. The Excel workbook contains KPI results, group comparisons, statistics, aggregated data, alerts, and filtered records.")
    metadata = _metadata(config, ds, full, start, end)
    scope, _, _, _ = reporting_scope(ds, config, start, end)
    breakdown = _export_breakdown(ds, config, start, end)
    signature = hashlib.sha256(
        json.dumps(config, sort_keys=True, default=str).encode()
        + repr((len(ds), len(full), st.session_state.get("gd_prepared", (None,))[0],
                st.session_state.get("gd_breakdown"))).encode()
    ).hexdigest()

    kind = st.radio("Export format", ["HTML report", "Excel workbook", "Filtered data (CSV)",
                                      "Aggregated data (CSV)", "Statistics (CSV)", "Alerts (CSV)"],
                    horizontal=True, key=_key("export_kind"))
    descriptions = {
        "Filtered data (CSV)": f"Individual uploaded records for {_scope_label(ds, config)}.",
        "Aggregated data (CSV)": (f"One row per {PERIOD_NOUNS[ds.frequency]} across the filtered date range."
                                  if ds.time is not None else "Summary of all filtered records."),
        "Statistics (CSV)": (f"Statistics of {ds.frequency.lower()} values across the filtered date range."
                             if ds.time is not None else "Statistics of all filtered records."),
        "Alerts (CSV)": f"Triggered alerts for {_scope_label(ds, config)}.",
    }
    if kind in descriptions:
        st.caption(descriptions[kind])
    saved = st.session_state.get("gd_export")
    if saved and (saved["signature"] != signature or saved["kind"] != kind):
        st.session_state.pop("gd_export", None)
        saved = None

    if st.button("Prepare export", type="primary", key=_key("prepare_export")):
        try:
            with st.spinner("Preparing export…"):
                suffix = f"-{ds.frequency.lower()}" if ds.time is not None else ""
                if kind == "HTML report":
                    charts = []
                    for ch in config["charts"]:
                        fig, notes = build_chart(ds, config, ch, start, end)
                        charts.append((chart_title(ch, ds, config), fig, notes))
                    extra = {}
                    if breakdown is not None:
                        extra[f"Group comparison — {_scope_label(ds, config)}"] = breakdown
                    extra["Statistics"] = statistics_table(ds, config)
                    if "_custom_selection" in config and config["groups"]:
                        extra["Category summary"] = category_summary(ds, config)
                    extra["Alert rule results"] = alert_rule_summary(scope, config)
                    data = html_report(config["title"], metadata, kpis, charts, alerts,
                                       summary_table(ds, config, start, end), extra_tables=extra)
                    name, mime = f"danalytica-dashboard{suffix}.html", "text/html"
                elif kind == "Excel workbook":
                    sheets = {
                        "Overview": pd.DataFrame(metadata, columns=["Item", "Value"]),
                        "KPIs": kpi_table(kpis),
                    }
                    if breakdown is not None:
                        sheets["Group comparison"] = breakdown
                    sheets.update({
                        "Statistics": statistics_table(ds, config),
                        "Aggregated data": summary_table(ds, config, start, end),
                        "Alerts": alerts,
                        "Alert rules": alert_rule_summary(scope, config),
                        "Filtered data": source_records(scope, config),
                    })
                    if "_custom_selection" in config and config["groups"]:
                        sheets["Category summary"] = category_summary(ds, config)
                        scope_records, _, _, _ = reporting_scope(ds, config, start, end)
                        for i, g in enumerate(config["groups"][1:4], start=2):
                            sheets[f"Group comparison {i}"] = breakdown_table(
                                scope_records, config, g, config["parameters"][:12])
                    data = excel_bytes(sheets)
                    name = f"danalytica-dashboard{suffix}.xlsx"
                    mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                elif kind == "Filtered data (CSV)":
                    data, name, mime = csv_bytes(source_records(scope, config)), f"danalytica-filtered-data{suffix}.csv", "text/csv"
                elif kind == "Aggregated data (CSV)":
                    data, name, mime = csv_bytes(summary_table(ds, config, start, end)), f"danalytica-aggregated-data{suffix}.csv", "text/csv"
                elif kind == "Statistics (CSV)":
                    stats = statistics_table(ds, config)
                    if "_custom_selection" in config and not config["parameters"] and config["groups"]:
                        stats = category_summary(ds, config)
                    data, name, mime = csv_bytes(stats), f"danalytica-statistics{suffix}.csv", "text/csv"
                else:
                    data, name, mime = csv_bytes(alerts), f"danalytica-alerts{suffix}.csv", "text/csv"
            saved = {"signature": signature, "kind": kind, "data": data, "name": name, "mime": mime}
            st.session_state["gd_export"] = saved
        except Exception as exc:
            st.error(f"Could not prepare the export: {exc}")
    if saved:
        st.success("Export is ready.")
        st.download_button("Download export", data=saved["data"], file_name=saved["name"],
                           mime=saved["mime"], key=_key("download_export"))


def _new_config(df, info):
    config = default_config(df, info, st.session_state.get("uploaded_filename"))
    if info.get("record_count"):
        config["_record_count"] = info["record_count"]
        config["title"] = automatic_title(df, config, st.session_state.get("uploaded_filename"))
    return config


def render_general_dashboard():
    _css()
    source = _source()
    if source is None or source.empty:
        _header("Data dashboard",
                "Build a dashboard from any uploaded CSV or Excel dataset.", "No dataset")
        _empty("Upload data to create your dashboard",
               "Upload a CSV or Excel file below, or use Data → Data upload. No machine learning training is required.")
        _upload_panel()
        return

    try:
        df, info = _prepare(source)
    except Exception as exc:
        _header("Data dashboard", "The uploaded dataset could not be prepared.", "Data error")
        st.error(f"Could not prepare the dataset: {exc}")
        _upload_panel()
        return

    identity = (st.session_state.get("uploaded_file_token"), st.session_state.get("uploaded_filename"))
    if STATE not in st.session_state or st.session_state.get("gd_identity") != identity:
        _replace(_new_config(df, info))
        st.session_state["gd_identity"] = identity
        st.session_state.pop("gd_breakdown", None)
        st.session_state.pop("gd_export", None)

    config, changed = reconcile_config(st.session_state[STATE], df)
    if changed:
        _replace(config)
        st.warning("Some columns were removed from the dataset. The dashboard configuration was updated to match the remaining columns.")

    filename = str(st.session_state.get("uploaded_filename") or "Uploaded dataset")
    if info.get("record_count"):
        config["_record_count"] = info["record_count"]
    else:
        config.pop("_record_count", None)
    if "title_mode" not in config:
        config["title_mode"] = "Custom" if config.get("title", "").strip() not in ("", "Operations performance dashboard") else "Automatic"
    if config["title_mode"] == "Automatic" or not config.get("title", "").strip():
        config["title_mode"] = "Automatic"
        config["title"] = automatic_title(df, config, st.session_state.get("uploaded_filename"))
    column_count = df.shape[1] - (1 if info.get("record_count") else 0)
    _header(config["title"],
            f"{filename}  ·  {len(df):,} records  ·  {column_count:,} columns", "Uploaded data")
    _title_editor(df, config)
    notice = st.session_state.pop("gd_restore_notice", None)
    if notice:
        st.warning(notice)
    if config.get("selection"):
        update_categories(config, column_types(df, info, config))
    _parameter_selector(df, info, config)

    if not info["numbers"]:
        _empty("No columns found", "Upload a dataset containing at least one column.")
        _upload_panel()
        return
    if info.get("record_count"):
        st.caption(f"This dataset has no numeric measurements. {info['record_count']} counts the uploaded records.")

    ds = _dataset(df, config)
    errors = _filters(ds, config)
    if ds.frequency != config["frequency"]:
        ds = _dataset(df, config)

    view_current = st.session_state.get("gd_view", "Overview")
    if view_current not in VIEWS:
        view_current = "Overview"
    view = st.radio("Dashboard view", VIEWS, index=VIEWS.index(view_current), horizontal=True,
                    key=_key("view"), label_visibility="collapsed")
    st.session_state["gd_view"] = view

    if view == "Configure":
        _configure(df, info, ds, config)
        return

    if ds.time is not None:
        invalid = int(ds.time.isna().sum())
        if invalid == len(ds):
            st.error(f"No valid dates were found in {label(config['date'])}. Choose another date column or change the date format under Configure → Columns and layout.")
            return
        if invalid:
            st.warning(f"{invalid:,} records have missing or invalid dates and are excluded from the dashboard.")

    if errors:
        for error in errors:
            st.error(error)
        return

    # Incomplete targets can exist while the user is editing a new target.
    effective = display_config(config)
    if any(t["source"] == "Data column" and not t.get("column") for t in effective["targets"]):
        effective = dict(effective)
        effective["targets"] = [t for t in effective["targets"] if not (t["source"] == "Data column" and not t.get("column"))]
        st.warning("A target has no target column selected. Complete it under Configure → Targets.")

    try:
        filtered, start, end = apply_filters(ds, config["filters"])
    except ValueError as exc:
        st.error(str(exc))
        return

    scope, _, _, chosen = reporting_scope(filtered, config, start, end)
    if ds.time is not None:
        period_text = period_label(chosen, ds.frequency) if chosen is not None else "Entire filtered range"
        context = (f"{ds.frequency} view · {period_text} · "
                   f"{len(filtered):,} records in the filtered date range · {_filter_description(config, start, end)}")
    else:
        context = f"{len(filtered):,} of {len(ds):,} records · {_filter_description(config, start, end)}"
    st.markdown(
        f'<div class="gd-filter-note">{esc(context)}</div>',
        unsafe_allow_html=True,
    )
    if len(filtered) == 0:
        _empty("No records match these filters", "Change the date range or reset the filters to display the dashboard.")
        if st.button("Reset all filters", key=_key("reset_empty")):
            config["filters"] = {"range": "All data", "start": None, "end": None, "groups": {}, "numeric": []}
            _bump()
            st.rerun()
        return

    if "_custom_selection" in effective:
        if not effective["_custom_selection"] and not effective["kpis"] and not effective["charts"]:
            _empty("No columns selected", "Select columns and parameters above, or restore the automatic selection.")
            return
    elif not config["parameters"] and effective is config:
        _empty("No parameters mapped", "Select numeric parameters under Configure → Columns and layout.")
        return

    kpis = _compute_kpis(ds, filtered, effective, start, end)
    alerts = evaluate_alerts(scope, effective)
    if view == "Overview":
        _overview(filtered, effective, kpis, alerts, start, end)
    elif view == "Breakdown & data":
        _breakdown(filtered, effective, start, end)
    elif view == "Alerts":
        _alerts_view(effective, alerts, filtered)
    elif view == "Export":
        _export(filtered, ds, effective, kpis, alerts, start, end)
