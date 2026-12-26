"""Regression pin for the evolution front view: mouth outline + inner-wall depth lines.

THE BUG: the front view drew a convex hull of the mesh nodes within 1.5 % of z-max. A horn whose
mouth rim is not planar (a beak that leads at the top, a rolled lip whose widest point sits behind
the front edge) has no rim nodes in that slab at the sides, so the outline collapsed to a narrow
capsule of the top edge only. It also showed no depth information.

THE FIX: the backend (gui/data.py) now returns the true front silhouette over ALL depths plus
14 inner-wall z-slices from throat to mouth (``geo.slices``); evolution.js draws the slices with
the ordered --ramp-0..6 colour tokens (strong at the mouth, faint at the throat) and a legend.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVO = ROOT / "hornlab_search" / "gui" / "static" / "evolution.js"
CHARTS = ROOT / "hornlab_search" / "gui" / "static" / "charts.js"
CSS = ROOT / "hornlab_search" / "gui" / "static" / "app.css"
DATA = ROOT / "hornlab_search" / "gui" / "data.py"


def _src(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_front_view_draws_depth_lines_with_the_ordered_ramp_and_a_legend():
    src = _src(EVO)
    assert 'id="evo-front-key"' in src
    assert "rampColor" in src and "--ramp-" in src
    assert "geo.slices" in src
    assert "mouthPath(s.ring" in src                     # depth rings use the symmetry-completing path
    assert "rampColor(Fr.ramp, 1 - i / Math.max(1, n - 1))" in src   # throat faint -> mouth strong
    assert "depth lines of the inner wall" in src
    assert "Outer rim of the mouth" not in src           # the old z-max capsule wording is gone
    assert 'class="bar"' in src                          # gradient legend swatch
    assert "throat → mouth" in src
    # the mouth silhouette is still the --best / --bad outline drawn over the fill
    assert "mouth outline" in src


def test_charts_exports_the_ramp_helper_and_css_has_the_gradient_swatch():
    assert "export function rampColor(" in _src(CHARTS)
    assert ".legend i.bar" in _src(CSS)


def test_backend_front_geometry_is_silhouette_plus_depth_slices():
    src = _src(DATA)
    assert "def _silhouette_ring(" in src
    assert "def _depth_lines(" in src
    assert '"slices": _depth_lines(' in src
    assert "EVO_DEPTH_N = 14" in src
    # the old z-max slab is gone
    assert "z1 - 0.015" not in src
