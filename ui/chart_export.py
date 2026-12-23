"""Chart export helpers for DANALYTICA Streamlit plots."""

from __future__ import annotations

import plotly.graph_objects as go


def figure_to_png_bytes(fig) -> bytes | None:
    """Export a Plotly figure to PNG bytes. Requires kaleido."""
    try:
        return fig.to_image(format="png", width=1280, height=720, scale=2)
    except Exception:
        return None


def figure_to_html_bytes(fig, title: str = "DANALYTICA Chart") -> bytes:
    """Export interactive Plotly figure as standalone HTML."""
    html = fig.to_html(
        include_plotlyjs="cdn",
        full_html=True,
        config={"displayModeBar": True, "toImageButtonOptions": {"format": "png"}},
    )
    if "<title>" not in html:
        html = html.replace("<head>", f"<head><title>{title}</title>", 1)
    return html.encode("utf-8")


def render_plot_downloads(fig, filename: str, key_prefix: str) -> None:
    """
    Render PNG + HTML download buttons below a chart.
    PNG uses kaleido when available; HTML always works.
    """
    import streamlit as st

    col_png, col_html = st.columns(2)
    png_bytes = figure_to_png_bytes(fig)

    with col_png:
        if png_bytes:
            st.download_button(
                label="Download PNG",
                data=png_bytes,
                file_name=f"{filename}.png",
                mime="image/png",
                key=f"{key_prefix}_png",
            )
        else:
            st.caption(
                "PNG export needs the Plotly toolbar (camera icon, top-right of chart) "
                "or install kaleido: pip install kaleido"
            )

    with col_html:
        st.download_button(
            label="Download HTML",
            data=figure_to_html_bytes(fig, title=filename),
            file_name=f"{filename}.html",
            mime="text/html",
            key=f"{key_prefix}_html",
        )


def plotly_chart_with_download(
    fig,
    filename: str,
    key_prefix: str,
    use_container_width: bool = True,
) -> None:
    """Display a Plotly chart with explicit download buttons underneath."""
    import streamlit as st

    st.plotly_chart(fig, use_container_width=use_container_width)
    render_plot_downloads(fig, filename=filename, key_prefix=key_prefix)
