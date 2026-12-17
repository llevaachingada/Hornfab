"""tools/horn_sections.py: owner shape rules on synthetic horns. CPU only."""
import numpy as np

from tools.horn_sections import check


def horn(pinch=0.0, corner=0.0, lead=0.0):
    """Elliptical half horn, 200 x 120 mm, 100 mm deep. pinch < 0 bulges the top and bottom centreline out."""
    phi = np.linspace(-np.pi / 2, np.pi / 2, 97)
    u = np.linspace(0, 1, 60)
    c, s = np.cos(phi)[:, None], np.sin(phi)[:, None]
    grow = 12.7 + (u[None] ** 1.2) * np.where(abs(s) < 2, 1, 1)
    x = c * (grow + 87.3 * u[None])
    y = s * (grow + 47.3 * u[None]) * (1 - pinch * s**40 * np.sin(np.pi * u[None]))
    z = u[None] * (100 + lead * s**4 + corner * 4 * (c * s) ** 2)
    return np.stack([x, y, np.broadcast_to(z, x.shape)], -1)


def test_plain_and_pinched_horns_pass():
    assert check(horn())["warnings"] == []
    r = check(horn(pinch=0.15, lead=10))
    assert r["warnings"] == [] and r["bulge_pct"]["top"][3] < -8


def test_trench_is_reported_top_and_bottom():
    text = " ".join(check(horn(pinch=-0.3))["warnings"])
    assert "top centreline bulges out" in text and "bottom centreline bulges out" in text


def test_corners_ahead_and_short_top_are_reported():
    assert any("corners are" in w for w in check(horn(corner=40))["warnings"])
    assert any("top edge is" in w for w in check(horn(lead=-15))["warnings"])


def test_quarter_matches_half():
    h = horn(pinch=0.1)
    assert check(h[48:])["edge_mm"] == check(h)["edge_mm"]
