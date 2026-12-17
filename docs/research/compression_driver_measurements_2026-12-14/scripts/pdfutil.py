"""PDF rendering / text-bbox helpers for manufacturer curve digitization (Poppler)."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

BIN = Path(r"C:\Users\hunte\AppData\Local\Microsoft\WinGet\Packages\oschwartz10612.Poppler_Microsoft.Winget.Source_8wekyb3d8bbwe\poppler-25.07.0\Library\bin")
PDFTOTEXT = BIN / "pdftotext.exe"
PDFTOPPM = BIN / "pdftoppm.exe"


def render_png(pdf: Path, out_prefix: Path, dpi: int = 300, first_page: int = 1, last_page: int = 1) -> list[Path]:
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [str(PDFTOPPM), "-png", "-r", str(dpi), "-f", str(first_page), "-l", str(last_page),
         str(pdf), str(out_prefix)],
        check=True, capture_output=True,
    )
    return sorted(out_prefix.parent.glob(out_prefix.name + "*.png"))


def text_boxes(pdf: Path, tmp_html: Path) -> list[tuple[float, float, float, float, str]]:
    """Return (xMin, yMin, xMax, yMax, text) words from pdftotext -bbox-layout (PDF points)."""
    import html as _html

    subprocess.run([str(PDFTOTEXT), "-bbox-layout", str(pdf), str(tmp_html)], check=True,
                   capture_output=True)
    t = tmp_html.read_text(encoding="utf-8", errors="replace")
    out = []
    for m in re.finditer(
        r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>', t
    ):
        x0, y0, x1, y1, w = m.groups()
        out.append((float(x0), float(y0), float(x1), float(y1), _html.unescape(w)))
    return out


def tick_anchors(boxes, labels: list[tuple[str, float]], axis: str, tol: float = 3.0):
    """Match text labels to tick coordinates. ``axis`` is 'x' (text centre x) or 'y' (text centre y).

    Returns list of (value, coordinate) pairs. Labels are matched to the printed word text.
    """
    out = []
    for text, value in labels:
        hits = [
            (x0, y0, x1, y1) for (x0, y0, x1, y1, w) in boxes
            if w.strip().lower().replace(" ", "") == text.lower().replace(" ", "")
        ]
        for x0, y0, x1, y1 in hits:
            coord = (x0 + x1) / 2 if axis == "x" else (y0 + y1) / 2
            out.append((value, coord))
    return out
