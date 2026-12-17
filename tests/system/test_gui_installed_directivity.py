"""Installed-speaker directivity: widths, sphere grid, solved crossover files. CPU only, synthetic."""
import json

import numpy as np

from hornlab_search.gui import data_installed_directivity as D


def test_width_interpolates_and_reports_open_side_as_missing():
    a = np.arange(-90.0, 91.0, 10.0)
    assert D._width(-abs(a) * 0.15, a) == 80.0
    assert D._width(np.where(a > 0, 0.0, -abs(a)), a) is None


def test_sphere_grid_accepts_only_the_stored_layout():
    nt, nphi = 8, 16
    th, ph = np.linspace(0, np.pi, nt)[:, None], np.arange(nphi)[None] * 2 * np.pi / nphi
    d = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.broadcast_to(np.cos(th), (nt, nphi))], -1).reshape(-1, 3)
    assert D._sphere_grid(d) == (nt, nphi)
    assert D._sphere_grid(d[::-1]) is None and D._sphere_grid(d[:5]) is None


def _setting(**k):
    return dict(dict(name="900 Hz", ref_hz=900, crossing_hz=900, horn_hz=950, woofer_hz=1100, horn_slope="LR2", woofer_slope="LR8",
                     delay_ms=0.1, horn_gain_db=3, polarity=-1), **k)


def test_crossover_file_is_validated(tmp_path):
    case = tmp_path / "case"
    case.mkdir()
    assert D.crossover_settings(case) == {}
    (tmp_path / D.CROSSOVERS).write_text(json.dumps(dict(schema=D.SCHEMA, settings=[
        _setting(), _setting(name="bad slope", horn_slope="LR3"), _setting(name="bad hz", woofer_hz=0), {"name": "short"}])))
    assert list(D.crossover_settings(case)) == ["900 Hz"]


def test_solved_branches_meet_at_the_reference_and_delay_the_woofer():
    f = np.array([100.0, 900.0, 5000.0])
    ctx = dict(freqs=f, on_col=0, H0=np.full((3, 1), 2 + 0j), W0=np.full((3, 1), 5 + 0j))
    h, w = D._solved_branches(ctx, _setting(horn_hz=900, woofer_hz=900, horn_slope="LR4", woofer_slope="LR4", horn_gain_db=0, polarity=1, delay_ms=0))
    assert np.isclose(abs(h[1, 0]), .5, atol=1e-6) and np.isclose(abs(h[1, 0] + w[1, 0]), 1.0, atol=1e-6)
    _, late = D._solved_branches(ctx, _setting(horn_hz=900, woofer_hz=900, horn_slope="LR4", woofer_slope="LR4", horn_gain_db=0, polarity=1, delay_ms=0.1))
    assert np.isclose(np.angle(late[1, 0] / w[1, 0]), -2 * np.pi * 900 * 1e-4)
