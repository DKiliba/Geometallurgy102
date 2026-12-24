"""Write a plain-text study report as a real PDF."""

from __future__ import annotations

import io


def _wrap_line(line: str, width: int = 92) -> list[str]:
    if not line:
        return [""]
    words = line.split(" ")
    rows: list[str] = []
    current = ""
    for word in words:
        candidate = word if not current else current + " " + word
        if len(candidate) <= width:
            current = candidate
            continue
        if current:
            rows.append(current)
        while len(word) > width:
            rows.append(word[:width])
            word = word[width:]
        current = word
    if current:
        rows.append(current)
    return rows or [""]


def text_to_pdf_bytes(text: str, title: str = "DANALYTICA report") -> bytes:
    """Return PDF bytes whose visible text keeps the report's Unicode characters."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages

    lines: list[str] = [title, ""]
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        lines.extend(_wrap_line(raw.rstrip()))

    lines_per_page = 48
    pages = [lines[i : i + lines_per_page] for i in range(0, max(len(lines), 1), lines_per_page)]
    buffer = io.BytesIO()
    with PdfPages(buffer) as pdf:
        for page_lines in pages:
            fig = plt.figure(figsize=(8.5, 11))
            fig.text(
                0.08,
                0.94,
                "\n".join(page_lines),
                va="top",
                ha="left",
                family=["DejaVu Sans", "WenQuanYi Micro Hei", "Droid Sans Fallback"],
                fontsize=9,
            )
            pdf.savefig(fig)
            plt.close(fig)
    payload = buffer.getvalue()
    if not payload.startswith(b"%PDF"):
        raise RuntimeError("PDF writer did not produce a PDF")
    return payload
