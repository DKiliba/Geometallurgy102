"""
DANALYTICA professional design system — enterprise analytics UI.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Palette (inspired by modern BI / data platforms: restrained, high contrast)
# ---------------------------------------------------------------------------
COLORS = {
    "bg": "#E8F6FC",
    "surface": "#FFFFFF",
    "surface_alt": "#E8F6FC",
    "strip": "#D7EEF8",
    "strip_strong": "#C5E6F6",
    "sidebar": "#D7EEF8",
    "sidebar_hover": "#C5E6F6",
    "sidebar_border": "#B7DCEC",
    "sidebar_text": "#000000",
    "sidebar_muted": "#000000",
    "primary": "#C5E6F6",
    "primary_hover": "#B5DDF2",
    "primary_soft": "#E8F6FC",
    "accent": "#8FC4DE",
    "text": "#000000",
    "text_secondary": "#000000",
    "text_muted": "#000000",
    "border": "#C5DFF0",
    "border_strong": "#8FC4DE",
    "success": "#047857",
    "success_soft": "#ECFDF5",
    "warning": "#B45309",
    "warning_soft": "#FFFBEB",
    "danger": "#B91C1C",
    "danger_soft": "#FEF2F2",
    "info_soft": "#E8F6FC",
}

CHART_COLORS = [
    "#0369A1",
    "#0F766E",
    "#047857",
    "#6D28D9",
    "#BE185D",
    "#C2410C",
    "#A16207",
    "#1E3A5F",
]

AXIS_COLOR = "#000000"
GRID_COLOR = "#E2E8F0"
AXIS_LINE = "#334155"

PLOTLY_LAYOUT = {
    "font": {"family": "Segoe UI, sans-serif", "color": AXIS_COLOR, "size": 13},
    "paper_bgcolor": "#FFFFFF",
    "plot_bgcolor": "#F8FAFC",
    "colorway": CHART_COLORS,
    "margin": {"l": 48, "r": 24, "t": 48, "b": 48},
    "title": {"font": {"size": 16, "color": AXIS_COLOR}, "x": 0},
    "xaxis": {
        "gridcolor": GRID_COLOR,
        "linecolor": AXIS_LINE,
        "tickcolor": AXIS_COLOR,
        "tickfont": {"color": AXIS_COLOR, "size": 12},
        "title": {"font": {"color": AXIS_COLOR, "size": 13}},
    },
    "yaxis": {
        "gridcolor": GRID_COLOR,
        "linecolor": AXIS_LINE,
        "tickcolor": AXIS_COLOR,
        "tickfont": {"color": AXIS_COLOR, "size": 12},
        "title": {"font": {"color": AXIS_COLOR, "size": 13}},
    },
    "legend": {
        "bgcolor": "rgba(255, 255, 255, 0.96)",
        "bordercolor": COLORS["border"],
        "borderwidth": 1,
        "font": {"color": AXIS_COLOR, "size": 12},
    },
}


DEFAULT_CHART_HEIGHT = 480


def ensure_chart_height(fig, height: int = DEFAULT_CHART_HEIGHT):
    """Give a Plotly figure an explicit height when it does not have one.

    Streamlit 1.28 renders st.plotly_chart in an inline-block box. With
    use_container_width it copies the container width onto the figure and
    leaves height unset. Plotly then sizes the figure to that box. The box
    has already collapsed to its padding, so the chart is drawn about 26 px
    tall and the axes and points are not visible. A figure height makes
    Plotly set a real pixel size on the chart.
    """
    layout = getattr(fig, "layout", None)
    if layout is None:
        return fig
    if not getattr(layout, "height", None):
        fig.update_layout(height=int(height))
    return fig


def apply_plotly_theme(fig):
    """Apply the DANALYTICA chart theme to a Plotly figure."""
    ensure_chart_height(fig)
    fig.update_layout(**PLOTLY_LAYOUT)
    fig.update_xaxes(
        tickfont=dict(color=AXIS_COLOR, size=12),
        title_font=dict(color=AXIS_COLOR, size=13),
        tickcolor=AXIS_COLOR,
        linecolor=AXIS_LINE,
        gridcolor=GRID_COLOR,
    )
    fig.update_yaxes(
        tickfont=dict(color=AXIS_COLOR, size=12),
        title_font=dict(color=AXIS_COLOR, size=13),
        tickcolor=AXIS_COLOR,
        linecolor=AXIS_LINE,
        gridcolor=GRID_COLOR,
    )
    fig.update_annotations(font=dict(color=AXIS_COLOR))
    has_coloraxis = bool(fig.layout.coloraxis) or any(getattr(trace, "coloraxis", None) for trace in fig.data)
    if has_coloraxis:
        fig.update_coloraxes(
            colorbar=dict(
                tickfont=dict(color=AXIS_COLOR, size=12),
                title=dict(font=dict(color=AXIS_COLOR, size=13)),
            )
        )
    return fig


def install_plotly_defaults() -> None:
    """Make every new Plotly figure use dark axis text, including charts that never call apply_plotly_theme."""
    import plotly.graph_objects as go
    import plotly.io as pio

    axis = dict(
        gridcolor=GRID_COLOR,
        linecolor=AXIS_LINE,
        tickcolor=AXIS_COLOR,
        tickfont=dict(color=AXIS_COLOR, size=12, family="Segoe UI, sans-serif"),
        title=dict(font=dict(color=AXIS_COLOR, size=13)),
        zerolinecolor="#CBD5E1",
    )
    layout = go.Layout(
        height=480,
        font=dict(family="Segoe UI, sans-serif", color=AXIS_COLOR, size=13),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F8FAFC",
        colorway=CHART_COLORS,
        title=dict(font=dict(color=AXIS_COLOR, size=16)),
        legend=dict(
            font=dict(color=AXIS_COLOR, size=12),
            bgcolor="rgba(255,255,255,0.96)",
        ),
        hoverlabel=dict(font=dict(color=AXIS_COLOR, size=13), bgcolor="#FFFFFF"),
        xaxis=axis,
        yaxis=axis,
        coloraxis=dict(
            colorbar=dict(
                tickfont=dict(color=AXIS_COLOR, size=12),
                title=dict(font=dict(color=AXIS_COLOR, size=13)),
            )
        ),
        scene=dict(
            xaxis=dict(tickfont=dict(color=AXIS_COLOR, size=12), title=dict(font=dict(color=AXIS_COLOR, size=13))),
            yaxis=dict(tickfont=dict(color=AXIS_COLOR, size=12), title=dict(font=dict(color=AXIS_COLOR, size=13))),
            zaxis=dict(tickfont=dict(color=AXIS_COLOR, size=12), title=dict(font=dict(color=AXIS_COLOR, size=13))),
        ),
    )
    pio.templates["danalytica"] = go.layout.Template(layout=layout)
    pio.templates.default = "plotly_white+danalytica"


def get_streamlit_css() -> str:
    c = COLORS
    return f"""
<style>
:root {{
    --da-bg: {c['bg']};
    --da-surface: {c['surface']};
    --da-sidebar: {c['sidebar']};
    --da-primary: {c['primary']};
    --da-accent: {c['accent']};
    --da-text: {c['text']};
    --da-text-secondary: {c['text_secondary']};
    --da-border: {c['border']};
}}

html, body, [class*="css"] {{
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif !important;
}}

.stApp,
[data-testid="stAppViewContainer"],
.main,
.main .block-container {{
    background: {c['bg']} !important;
    color: {c['text']} !important;
}}

.main .block-container {{
    padding-top: 2rem !important;
    padding-bottom: 3rem !important;
    max-width: 1280px !important;
}}

/* Hide default Streamlit chrome for a product feel */
#MainMenu {{visibility: hidden;}}
footer {{visibility: hidden;}}
header[data-testid="stHeader"] {{
    background: transparent !important;
    border-bottom: none !important;
    z-index: 1000001 !important;
}}

/* Keep the sidebar close and reopen controls visible and tappable,
   including on a phone in portrait. Streamlit 1.28 draws the reopen
   chevron in the header after the sidebar is closed. The open sidebar
   stays above the header so its close control is not covered. */
section[data-testid="stSidebar"] {{
    z-index: 1000002 !important;
}}
section[data-testid="stSidebar"] [data-testid="baseButton-header"],
section[data-testid="stSidebar"] button[kind="header"] {{
    color: #000000 !important;
    min-width: 44px !important;
    min-height: 44px !important;
    pointer-events: auto !important;
}}
section[data-testid="stSidebar"] [data-testid="baseButton-header"] svg,
section[data-testid="stSidebar"] button[kind="header"] svg,
section[data-testid="stSidebar"] [data-testid="baseButton-header"] svg path,
section[data-testid="stSidebar"] button[kind="header"] svg path {{
    color: #000000 !important;
}}
[data-testid="collapsedControl"] {{
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    visibility: visible !important;
    opacity: 1 !important;
    pointer-events: auto !important;
    z-index: 1000003 !important;
    min-width: 44px !important;
    min-height: 44px !important;
    width: 44px !important;
    height: 44px !important;
    margin: 2px 0 0 2px !important;
    background: {c['sidebar']} !important;
    border: 1px solid {c['sidebar_border']} !important;
    border-radius: 8px !important;
    color: #000000 !important;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.18) !important;
}}
[data-testid="collapsedControl"] button,
[data-testid="collapsedControl"] svg,
[data-testid="collapsedControl"] svg path {{
    color: #000000 !important;
    pointer-events: auto !important;
}}
[data-testid="collapsedControl"] button {{
    min-width: 44px !important;
    min-height: 44px !important;
    width: 44px !important;
    height: 44px !important;
}}

/* Branded app header */
.da-app-header {{
    background: {c['strip']};
    border: 1px solid {c['sidebar_border']};
    border-left: 6px solid {c['accent']};
    border-radius: 10px;
    padding: 0.85rem 1.1rem;
    margin-bottom: 1rem;
}}
.da-app-header-inner {{
    display: flex;
    align-items: center;
    gap: 1rem;
}}
.da-logo-mark {{
    width: 44px;
    height: 44px;
    border-radius: 10px;
    background: {c['strip_strong']};
    color: {c['text']};
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    font-size: 1.1rem;
    letter-spacing: -0.02em;
    flex-shrink: 0;
}}
.da-app-title {{
    margin: 0;
    font-size: 1.05rem;
    font-weight: 700;
    color: {c['text']};
    letter-spacing: 0.08em;
    line-height: 1.2;
}}
.da-side-brand {{
    margin: 0;
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.16em;
    color: {c['sidebar_text']};
}}
.da-side-meta {{
    margin: 0.25rem 0 0.9rem 0;
    font-size: 0.8rem;
    line-height: 1.35;
    color: {c['sidebar_muted']};
}}
.da-page-intro {{
    margin: 0 0 1.1rem 0;
    padding: 0.75rem 0.9rem;
    background: {c['strip']};
    border: 1px solid {c['sidebar_border']};
    border-left: 4px solid {c['accent']};
    border-radius: 8px;
}}
.da-page-intro h1 {{
    margin: 0;
    font-size: 1.45rem !important;
    font-weight: 600 !important;
    color: {c['text']} !important;
}}
.da-page-intro p {{
    margin: 0.3rem 0 0 0;
    font-size: 0.92rem;
    color: {c['text_secondary']};
}}
.da-app-subtitle {{
    margin: 0.15rem 0 0 0;
    font-size: 0.875rem;
    color: {c['text']};
    font-weight: 400;
}}

/* Typography — strong black on the light blue page */
h1, h2, h3, h4, h5, h6,
.stMarkdown, .stMarkdown p, .stMarkdown li, .stMarkdown span,
[data-testid="stMarkdownContainer"],
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,
[data-testid="stMarkdownContainer"] span,
[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p,
[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label,
[data-testid="stWidgetLabel"] span,
label, p {{
    color: #000000 !important;
}}
h1, h2, h3, h4 {{
    color: #000000 !important;
    font-weight: 600 !important;
    letter-spacing: -0.02em !important;
}}
h1 {{ font-size: 1.75rem !important; }}
h2 {{ font-size: 1.35rem !important; }}
h3 {{ font-size: 1.05rem !important; }}

/* Sidebar — light blue panel, strong black lettering */
section[data-testid="stSidebar"] {{
    background: {c['sidebar']} !important;
    border-right: 1px solid {c['sidebar_border']} !important;
}}
section[data-testid="stSidebar"] > div:first-child {{
    padding: 1.25rem 1rem !important;
}}
section[data-testid="stSidebar"] .stMarkdown,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span {{
    color: {c['sidebar_text']} !important;
}}
section[data-testid="stSidebar"] h3 {{
    color: {c['sidebar_muted']} !important;
    font-size: 0.7rem !important;
    font-weight: 700 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.12em !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 0 0.75rem 0 !important;
    margin: 0 0 0.5rem 0 !important;
    border-bottom: 1px solid {c['sidebar_border']} !important;
}}
section[data-testid="stSidebar"] [data-testid="stRadio"] {{
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
}}
section[data-testid="stSidebar"] label[data-baseweb="radio"],
section[data-testid="stSidebar"] label[data-baseweb="radio"] span,
section[data-testid="stSidebar"] label[data-baseweb="radio"] p {{
    color: {c['sidebar_text']} !important;
    font-weight: 500 !important;
    font-size: 0.875rem !important;
}}
section[data-testid="stSidebar"] label[data-baseweb="radio"] {{
    padding: 0.55rem 0.75rem !important;
    border-radius: 8px !important;
    border: 1px solid transparent !important;
}}
section[data-testid="stSidebar"] label[data-baseweb="radio"]:hover,
section[data-testid="stSidebar"] label[data-baseweb="radio"]:hover span,
section[data-testid="stSidebar"] label[data-baseweb="radio"]:hover p {{
    background: {c['sidebar_hover']} !important;
    color: {c['sidebar_text']} !important;
}}
section[data-testid="stSidebar"] label[data-baseweb="radio"][data-checked="true"],
section[data-testid="stSidebar"] label[data-baseweb="radio"][data-checked="true"] span,
section[data-testid="stSidebar"] label[data-baseweb="radio"][data-checked="true"] p {{
    background: {c['strip_strong']} !important;
    color: {c['text']} !important;
    font-weight: 600 !important;
    border-left: 3px solid {c['accent']} !important;
}}
/* Sidebar select ribbons are lightened with the main-page ribbon rules below. */
section[data-testid="stSidebar"] [data-testid="stAlert"],
section[data-testid="stSidebar"] .stInfo {{
    background: {c['info_soft']} !important;
    border: 1px solid {c['border_strong']} !important;
    color: {c['text']} !important;
    border-radius: 8px !important;
}}
section[data-testid="stSidebar"] [data-testid="stAlert"] p,
section[data-testid="stSidebar"] [data-testid="stAlert"] span,
section[data-testid="stSidebar"] .stInfo p,
section[data-testid="stSidebar"] .stInfo span {{
    color: {c['text']} !important;
}}

/* Metrics */
[data-testid="stMetric"] {{
    background: {c['strip']} !important;
    border: 1px solid {c['sidebar_border']} !important;
    border-radius: 12px !important;
    padding: 1.1rem 1.25rem !important;
    border-top: 4px solid {c['accent']} !important;
}}
[data-testid="stMetricValue"] {{
    font-size: 1.75rem !important;
    font-weight: 700 !important;
    color: {c['text']} !important;
}}
[data-testid="stMetricLabel"] {{
    font-size: 0.8rem !important;
    font-weight: 600 !important;
    color: {c['text_secondary']} !important;
    text-transform: uppercase !important;
    letter-spacing: 0.06em !important;
}}

/* Buttons */
.stButton > button {{
    border-radius: 8px !important;
    padding: 0.5rem 1rem !important;
    font-weight: 600 !important;
    font-size: 0.875rem !important;
    text-transform: none !important;
    letter-spacing: normal !important;
}}
button[data-testid="baseButton-primary"],
button[data-testid="stBaseButton-primary"] {{
    background: {c['primary']} !important;
    color: {c['text']} !important;
    border: 1px solid {c['accent']} !important;
}}
button[data-testid="baseButton-primary"] p,
button[data-testid="baseButton-primary"] span,
button[data-testid="stBaseButton-primary"] p,
button[data-testid="stBaseButton-primary"] span {{
    color: {c['text']} !important;
}}
button[data-testid="baseButton-primary"]:hover,
button[data-testid="stBaseButton-primary"]:hover {{
    background: {c['primary_hover']} !important;
    border-color: {c['accent']} !important;
    color: {c['text']} !important;
}}
button[data-testid="baseButton-secondary"],
button[data-testid="stBaseButton-secondary"] {{
    background: {c['strip']} !important;
    color: {c['text']} !important;
    border: 1px solid {c['border_strong']} !important;
    box-shadow: none !important;
}}
[data-testid="stDownloadButton"] > button {{
    background: {c['success']} !important;
    border-color: {c['success']} !important;
}}
[data-testid="stDownloadButton"] > button,
[data-testid="stDownloadButton"] > button p,
[data-testid="stDownloadButton"] > button span {{
    color: #FFFFFF !important;
}}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {{
    gap: 0.25rem !important;
    background: {c['strip']} !important;
    border: 1px solid {c['sidebar_border']} !important;
    border-radius: 10px !important;
    padding: 0.35rem !important;
}}
.stTabs [data-baseweb="tab"] {{
    border-radius: 7px !important;
    padding: 0.5rem 1rem !important;
    font-weight: 500 !important;
    font-size: 0.875rem !important;
    color: {c['text']} !important;
    border: none !important;
}}
.stTabs [data-baseweb="tab"][aria-selected="true"] {{
    background: {c['strip_strong']} !important;
    color: {c['text']} !important;
    font-weight: 600 !important;
}}
.stTabs [data-baseweb="tab-panel"] {{
    border: none !important;
    padding: 1.5rem 0 !important;
    background: transparent !important;
}}

/* Data tables */
.stDataFrame {{
    border: 1px solid {c['border']} !important;
    border-radius: 10px !important;
    overflow: hidden !important;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05) !important;
    background: {c['surface']} !important;
}}
.stDataFrame thead tr th {{
    background: {c['strip']} !important;
    color: {c['text']} !important;
    font-weight: 600 !important;
    font-size: 0.75rem !important;
    text-transform: uppercase !important;
    letter-spacing: 0.05em !important;
    padding: 0.75rem 1rem !important;
    border-bottom: 1px solid {c['border']} !important;
    border-right: 1px solid {c['border']} !important;
}}
.stDataFrame tbody tr td {{
    padding: 0.65rem 1rem !important;
    font-size: 0.875rem !important;
    color: {c['text']} !important;
    border-bottom: 1px solid {c['border']} !important;
    border-right: 1px solid {c['border']} !important;
}}
.stDataFrame tbody tr:hover {{
    background: {c['primary_soft']} !important;
}}

/* Expanders */
.streamlit-expanderHeader {{
    background: {c['strip']} !important;
    border: 1px solid {c['sidebar_border']} !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    color: {c['text']} !important;
    font-size: 0.9rem !important;
}}
div[data-testid="stExpander"] {{
    border: 1px solid {c['border']} !important;
    border-radius: 10px !important;
    background: {c['surface']} !important;
    margin-bottom: 0.75rem !important;
}}

/* Inputs */
.stTextInput input, .stNumberInput input, .stDateInput input,
input, textarea, select {{
    background: {c['surface_alt']} !important;
    color: {c['text']} !important;
    border: 1px solid {c['border_strong']} !important;
    border-radius: 8px !important;
    font-size: 0.875rem !important;
}}
.stTextInput input:focus, .stNumberInput input:focus, input:focus {{
    border-color: {c['accent']} !important;
    box-shadow: 0 0 0 3px rgba(143, 196, 222, 0.45) !important;
}}
/* Alerts */
.stAlert, .stInfo {{
    border-radius: 8px !important;
    border: 1px solid {c['sidebar_border']} !important;
    background: {c['strip']} !important;
    color: {c['text']} !important;
    font-size: 0.875rem !important;
}}
.stAlert p, .stAlert span, .stInfo p, .stInfo span {{
    color: {c['text']} !important;
}}
.stSuccess {{
    border: 1px solid rgba(52, 211, 153, 0.35) !important;
    background: {c['success_soft']} !important;
    color: {c['text']} !important;
    border-radius: 8px !important;
}}
.stWarning {{
    border: 1px solid rgba(251, 191, 36, 0.35) !important;
    background: {c['warning_soft']} !important;
    color: {c['text']} !important;
    border-radius: 8px !important;
}}
.stError {{
    border: 1px solid rgba(248, 113, 113, 0.35) !important;
    background: {c['danger_soft']} !important;
    color: {c['text']} !important;
    border-radius: 8px !important;
}}

/* Charts */
.stPlotlyChart {{
    border: 1px solid {c['border']} !important;
    border-radius: 10px !important;
    padding: 0.75rem !important;
    background: {c['surface']} !important;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05) !important;
}}

/* File uploader */
[data-testid="stFileUploader"] {{
    border: 1px dashed {c['border_strong']} !important;
    border-radius: 10px !important;
    background: {c['surface']} !important;
    padding: 1.5rem !important;
}}
[data-testid="stFileUploader"]:hover {{
    border-color: {c['accent']} !important;
    background: {c['primary_soft']} !important;
}}

/* Progress & slider */
.stProgress > div > div {{
    background: {c['accent']} !important;
    border-radius: 4px !important;
}}
.stSlider [data-baseweb="slider"] > div > div {{
    background: {c['accent']} !important;
}}

.main [data-testid="stCaptionContainer"] p,
.main [data-testid="stWidgetLabel"] p,
.main [data-testid="stWidgetLabel"] label {{
    color: {c['text']} !important;
}}
[data-testid="stFileUploader"] label,
[data-testid="stFileUploader"] span,
[data-testid="stFileUploader"] small {{
    color: {c['text']} !important;
}}

/* Links */
a {{
    color: {c['text']} !important;
    font-weight: 500 !important;
    text-decoration: none !important;
}}
a:hover {{
    color: {c['text']} !important;
    text-decoration: underline !important;
}}

hr {{
    border: none !important;
    height: 1px !important;
    background: {c['border']} !important;
    margin: 1.5rem 0 !important;
}}

/* Select / multiselect ribbons.
   Streamlit paints these from secondaryBackgroundColor via BaseWeb inputFill.
   Sidebar and ribbons are both light blue ({c['sidebar']}), with black
   text ({c['text']}) on the closed control, the placeholder, and the values.
   Page background stays {c['bg']}. */
.stSelectbox [data-baseweb="select"],
.stMultiSelect [data-baseweb="select"],
[data-testid="stSelectbox"] [data-baseweb="select"],
[data-testid="stMultiSelect"] [data-baseweb="select"],
section[data-testid="stSidebar"] [data-baseweb="select"] {{
    background: {c['strip']} !important;
    background-color: {c['strip']} !important;
    color: {c['text']} !important;
    border: none !important;
    box-shadow: none !important;
}}
.stSelectbox [data-baseweb="select"] div,
.stMultiSelect [data-baseweb="select"] div,
[data-testid="stSelectbox"] [data-baseweb="select"] div,
[data-testid="stMultiSelect"] [data-baseweb="select"] div,
section[data-testid="stSidebar"] [data-baseweb="select"] div {{
    background: transparent !important;
    background-color: transparent !important;
}}
.stSelectbox [data-baseweb="select"] > div,
.stMultiSelect [data-baseweb="select"] > div,
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div,
section[data-testid="stSidebar"] [data-baseweb="select"] > div {{
    background: {c['strip']} !important;
    background-color: {c['strip']} !important;
    color: {c['text']} !important;
    border: 1px solid {c['border_strong']} !important;
    border-radius: 8px !important;
    box-shadow: none !important;
}}
.stSelectbox [data-baseweb="select"] > div:hover,
.stMultiSelect [data-baseweb="select"] > div:hover,
[data-testid="stSelectbox"] [data-baseweb="select"] > div:hover,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div:hover,
section[data-testid="stSidebar"] [data-baseweb="select"] > div:hover,
.stSelectbox [data-baseweb="select"] > div:focus-within,
.stMultiSelect [data-baseweb="select"] > div:focus-within,
[data-testid="stSelectbox"] [data-baseweb="select"] > div:focus-within,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div:focus-within {{
    background: {c['strip']} !important;
    background-color: {c['strip']} !important;
    color: {c['text']} !important;
    border-color: {c['accent']} !important;
}}
.stSelectbox [data-baseweb="select"] div,
.stMultiSelect [data-baseweb="select"] div,
.stSelectbox [data-baseweb="select"] span,
.stMultiSelect [data-baseweb="select"] span,
[data-testid="stSelectbox"] [data-baseweb="select"] div,
[data-testid="stSelectbox"] [data-baseweb="select"] span,
[data-testid="stMultiSelect"] [data-baseweb="select"] div,
[data-testid="stMultiSelect"] [data-baseweb="select"] span,
section[data-testid="stSidebar"] [data-baseweb="select"] div,
section[data-testid="stSidebar"] [data-baseweb="select"] span,
section[data-testid="stSidebar"] [data-baseweb="select"] p {{
    color: {c['text']} !important;
    -webkit-text-fill-color: {c['text']} !important;
}}
.stSelectbox [data-baseweb="select"] input,
.stMultiSelect [data-baseweb="select"] input,
[data-testid="stSelectbox"] [data-baseweb="select"] input,
[data-testid="stMultiSelect"] [data-baseweb="select"] input,
section[data-testid="stSidebar"] [data-baseweb="select"] input {{
    background: transparent !important;
    background-color: transparent !important;
    color: {c['text']} !important;
    -webkit-text-fill-color: {c['text']} !important;
    border: none !important;
    box-shadow: none !important;
    caret-color: {c['text']} !important;
}}
.stSelectbox [data-baseweb="select"] input::placeholder,
.stMultiSelect [data-baseweb="select"] input::placeholder,
[data-testid="stSelectbox"] [data-baseweb="select"] input::placeholder,
[data-testid="stMultiSelect"] [data-baseweb="select"] input::placeholder,
section[data-testid="stSidebar"] [data-baseweb="select"] input::placeholder {{
    color: {c['text']} !important;
    -webkit-text-fill-color: {c['text']} !important;
}}
.stSelectbox [data-baseweb="select"] svg,
.stMultiSelect [data-baseweb="select"] svg,
[data-testid="stSelectbox"] [data-baseweb="select"] svg,
[data-testid="stMultiSelect"] [data-baseweb="select"] svg,
section[data-testid="stSidebar"] [data-baseweb="select"] svg,
.stSelectbox [data-baseweb="select"] svg path,
.stMultiSelect [data-baseweb="select"] svg path,
[data-testid="stSelectbox"] [data-baseweb="select"] svg path,
[data-testid="stMultiSelect"] [data-baseweb="select"] svg path,
section[data-testid="stSidebar"] [data-baseweb="select"] svg path {{
    color: {c['text']} !important;
    fill: {c['text']} !important;
}}
.stMultiSelect [data-baseweb="tag"],
[data-testid="stMultiSelect"] [data-baseweb="tag"],
[data-baseweb="select"] [data-baseweb="tag"] {{
    background: {c['strip_strong']} !important;
    background-color: {c['strip_strong']} !important;
    color: {c['text']} !important;
    -webkit-text-fill-color: {c['text']} !important;
    border: 1px solid {c['border_strong']} !important;
    border-radius: 6px !important;
    font-weight: 600 !important;
}}
.stMultiSelect [data-baseweb="tag"] span,
[data-testid="stMultiSelect"] [data-baseweb="tag"] span,
[data-baseweb="select"] [data-baseweb="tag"] span,
section[data-testid="stSidebar"] [data-baseweb="select"] [data-baseweb="tag"] span {{
    color: {c['text']} !important;
    -webkit-text-fill-color: {c['text']} !important;
    background: transparent !important;
    background-color: transparent !important;
}}
[data-baseweb="popover"]:has([data-baseweb="menu"]) > div,
[data-baseweb="menu"],
[data-testid="stSelectboxVirtualDropdown"] {{
    background: {c['strip']} !important;
    background-color: {c['strip']} !important;
    color: {c['text']} !important;
}}
[data-baseweb="menu"] [role="option"],
[role="listbox"] [role="option"] {{
    background: {c['strip']} !important;
    background-color: {c['strip']} !important;
    color: {c['text']} !important;
    -webkit-text-fill-color: {c['text']} !important;
}}
[data-baseweb="menu"] [role="option"] div,
[data-baseweb="menu"] [role="option"] span,
[data-testid="stSelectboxVirtualDropdown"] div,
[role="listbox"] [role="option"] div,
[role="listbox"] [role="option"] span {{
    color: {c['text']} !important;
    -webkit-text-fill-color: {c['text']} !important;
    background: transparent !important;
    background-color: transparent !important;
}}
[data-baseweb="menu"] [role="option"]:hover,
[data-baseweb="menu"] [role="option"][aria-selected="true"],
[role="listbox"] [role="option"]:hover,
[role="listbox"] [role="option"][aria-selected="true"] {{
    background: {c['strip_strong']} !important;
    background-color: {c['strip_strong']} !important;
    color: {c['text']} !important;
    -webkit-text-fill-color: {c['text']} !important;
}}

/* Touch / mobile */
@media (max-width: 768px) {{
    .main .block-container {{ padding: 1rem 0.75rem !important; padding-top: 3.1rem !important; }}
    .da-app-title {{ font-size: 1.15rem !important; }}
    .stButton > button {{ width: 100% !important; }}
    [data-testid="collapsedControl"] {{
        min-width: 48px !important;
        min-height: 48px !important;
        width: 48px !important;
        height: 48px !important;
    }}
}}
</style>
"""


def render_page_intro(title: str, summary: str = "") -> None:
    """Quiet page title used in place of coloured banner headers."""
    import streamlit as st

    summary_html = f"<p>{summary}</p>" if summary else ""
    st.markdown(
        f'<div class="da-page-intro"><h1>{title}</h1>{summary_html}</div>',
        unsafe_allow_html=True,
    )


def render_app_header(subtitle: str = "Professional data analytics platform") -> None:
    """Render branded page header. Requires streamlit as st in caller scope or import."""
    import streamlit as st

    st.markdown(
        f"""
        <div class="da-app-header">
            <div class="da-app-header-inner">
                <div class="da-logo-mark">DA</div>
                <div>
                    <p class="da-app-title">DANALYTICA</p>
                    <p class="da-app-subtitle">{subtitle}</p>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def inject_streamlit_theme() -> None:
    """Inject professional CSS into the active Streamlit app."""
    import streamlit as st

    st.markdown(get_streamlit_css(), unsafe_allow_html=True)
