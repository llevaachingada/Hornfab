"""Offline tests for tools/analysis/hf16k_compare.py (metric_version 2).

Synthetic ``response.npz`` fixtures in ``tmp_path`` only: no runs/ data, no solver, no GPU.
They cover (a) a full 4-16 kHz grid with outside-lobe metrics present, (b) a dense 300-8000 Hz
grid whose rows carry no outside-lobe metric at all, (c) a grid with only two rows in a band,
(d) two runs with different grids for the delta intersection, plus the Re(Z) raw-vs-detrended
split on a linear-in-log-f trend.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
ANALYSIS = REPO / "tools" / "analysis"
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))

N_THETA, N_PHI = 13, 16                                   # balloon grid (theta-major)
ANGLES = np.arange(-36, 37, dtype=float) * 2.5            # -90..+90 step 2.5, exact 0 at index 36
ON_AXIS_DB = 94.0
GRID_4_16_KHZ = 4000.0 * 2.0 ** (np.arange(25) / 12.0)    # 25 rows, 4-16 kHz (the real HF16K grid)


def _tool():
    path = ANALYSIS / "hf16k_compare.py"
    spec = importlib.util.spec_from_file_location("analysis_hf16k_compare", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


hc = _tool()


# ------------------------------------------------------------------ synthetic response.npz

def _balloon():
    """(nb, 3) dirs (theta-major) and the matching theta in degrees."""
    th = np.linspace(0.0, np.pi, N_THETA)
    ph = np.arange(N_PHI) * (2.0 * np.pi / N_PHI)
    t, p = np.meshgrid(th, ph, indexing="ij")
    t, p = t.ravel(), p.ravel()
    r = np.sin(t)
    dirs = np.column_stack([r * np.cos(p), r * np.sin(p), np.cos(t)])
    return dirs, np.degrees(t)


def _narrow(drop_at_deg):
    """Pattern reaching -6 dB at ``drop_at_deg``: a valid -6 dB crossing sits inside +/-90 deg."""
    return lambda ang: -6.0 * (np.asarray(ang, dtype=float) / drop_at_deg) ** 2


def _flat():
    """Never reaches -6 dB inside +/-90 deg: main_lobe censors both sides and outside_peak_db is None."""
    return lambda ang: -3.0 * (np.asarray(ang, dtype=float) / 90.0) ** 2


def _p(db_values):
    return (2e-5 * 10.0 ** (np.asarray(db_values, dtype=float) / 20.0)).astype(complex)


def write_run(tmp_path, name, freqs, *, h_shape=None, v_shape=None, bal_shape=None, re_z=None):
    """Write runs-shaped ``<name>/designs/<hash>/response.npz`` with only the keys the tool reads."""
    freqs = np.asarray(freqs, dtype=float)
    nf = freqs.size
    h_shape = _narrow(40.0) if h_shape is None else h_shape
    v_shape = _narrow(25.0) if v_shape is None else v_shape
    bal_shape = _narrow(55.0) if bal_shape is None else bal_shape
    dirs, theta_deg = _balloon()
    h_db = np.tile(ON_AXIS_DB + h_shape(ANGLES), (nf, 1))
    v_db = np.tile(ON_AXIS_DB + v_shape(ANGLES), (nf, 1))
    bal_db = np.tile(ON_AXIS_DB + bal_shape(theta_deg), (nf, 1))
    if callable(re_z):
        rez = np.broadcast_to(np.asarray(re_z(freqs), dtype=float), (nf,)).copy()
    else:
        rez = np.full(nf, 0.6 if re_z is None else float(re_z))
    d = Path(tmp_path) / name / "designs" / "dh0001"
    d.mkdir(parents=True, exist_ok=True)
    np.savez(d / "response.npz",
             freqs_hz=freqs, h_angles_deg=ANGLES.copy(), v_angles_deg=ANGLES.copy(),
             p_h=_p(h_db), p_v=_p(v_db), p_balloon=_p(bal_db),
             balloon_dirs=dirs, z_throat=(rez + 0j).astype(complex),
             meta=np.array(json.dumps({"balloon_grid": [N_THETA, N_PHI],
                                       "angle_count": int(ANGLES.size),
                                       "source": "synthetic-hf16k-compare-test"})))
    return str(d.parents[1])


def invoke(*runs, control=None, tmp_path=None):
    """Run main() in-process against a JSON file; return (stdout, parsed payload, raw text)."""
    out = Path(tmp_path) / "hf16k_compare.json"
    argv = [f"{lab}={path}" for lab, path in runs] + ["--json", str(out)]
    if control is not None:
        argv += ["--control", control]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        hc.main(argv)
    text = out.read_text(encoding="utf-8")
    return buf.getvalue(), json.loads(text), text


# ------------------------------------------------------------------ (a) full 4-16 kHz grid

def test_full_grid_emits_metric_version_and_band_completeness(tmp_path):
    a = write_run(tmp_path, "full", GRID_4_16_KHZ)
    stdout, payload, text = invoke(("a", a), tmp_path=tmp_path)
    assert payload["metric_version"] == 2
    assert stdout.splitlines()[0].startswith("metric_version=2")
    bands = payload["runs"]["a"]["summary"]
    full = bands["4-16"]
    assert full["n_freqs"] == 25
    assert full["covered"] is True          # 3990..16010 vs a 4000..16000 grid: inside the 1/24-oct slop
    assert full["n_censored"] == 0          # narrow pattern: valid crossing both sides, outside lobe present
    assert full["miss_h"] is not None and full["axdip_n"] > 0 and full["axdip_f_khz"] is not None
    # an unsolved band is still printed, with 0 rows and null aggregates (never an average of nothing)
    low = bands["0.3-1"]
    assert low["n_freqs"] == 0 and low["covered"] is False
    assert low["miss_h"] is None and low["axis_dip_db"] is None and low["d45_mean"] is None


def test_censored_rows_and_outside_lobe_are_explicit(tmp_path):
    a = write_run(tmp_path, "full", GRID_4_16_KHZ)
    _, payload, _ = invoke(("a", a), tmp_path=tmp_path)
    rows = payload["runs"]["a"]["rows"]
    assert all(row["out_h"] is not None for row in rows)
    assert all(row["cens"] is False for row in rows)


def test_axdip_window_fallback_keeps_top_band_measurable(tmp_path):
    """A 25-row 4-16 kHz grid spans exactly 2 octaves: only the middle octave is interior at a
    +/-0.5-oct half-window, so the 12.7-16 kHz band must fall back down the ladder, not go null."""
    a = write_run(tmp_path, "full", GRID_4_16_KHZ)
    _, payload, _ = invoke(("a", a), tmp_path=tmp_path)
    bands = payload["runs"]["a"]["summary"]
    assert bands["4-16"]["axdip_window_oct"] == 0.5
    assert bands["8-12.7"]["axdip_window_oct"] == 0.5
    top = bands["12.7-16"]
    assert top["axis_dip_db"] is not None
    assert top["axdip_window_oct"] in (0.35, 0.25)
    assert top["axdip_n"] > 0 and top["axdip_f_khz"] is not None


# ------------------------------------------------------------------ (b) dense grid, no outside-lobe metric

def test_dense_grid_none_serialises_as_null(tmp_path):
    freqs = np.geomspace(300.0, 8000.0, 58)
    b = write_run(tmp_path, "dense", freqs, h_shape=_flat(), v_shape=_flat(), bal_shape=_flat())
    stdout, payload, text = invoke(("b", b), tmp_path=tmp_path)
    rows = payload["runs"]["b"]["rows"]
    assert all(row["out_h"] is None and row["out_v"] is None for row in rows)
    assert all(row["cens"] is True for row in rows)     # missing outside-lobe metric censors the row
    assert payload["runs"]["b"]["summary"]["all"]["out_h_max_db"] is None
    band = payload["runs"]["b"]["summary"]["4-16"]
    assert band["covered"] is False and band["n_freqs"] == 13 and band["n_censored"] == 13
    assert "n/a" in stdout
    assert "NaN" not in text and "Infinity" not in text
    assert '"out_h_max_db": null' in text
    assert payload["runs"]["b"]["summary"]["4-8"]["axis_dip_db"] == 0.0   # clamped dip, never -0.0


# ------------------------------------------------------------------ (c) two rows in a band

def test_short_band_is_marked_not_covered(tmp_path):
    c = write_run(tmp_path, "short", [12000.0, 12600.0])
    stdout, payload, _ = invoke(("c", c), tmp_path=tmp_path)
    band = payload["runs"]["c"]["summary"]["8-12.7"]
    assert band["n_freqs"] == 2
    assert band["covered"] is False
    # a 2-row grid has no row with a full +/-0.5-octave window inside the solved grid
    for name, s in payload["runs"]["c"]["summary"].items():
        if name == "all":
            continue
        assert s["axdip_n"] == 0
        assert s["axis_dip_db"] is None
        assert s["axdip_f_khz"] is None
        assert s["axdip_window_oct"] is None
    line = [ln for ln in stdout.splitlines() if "| 8-12.7" in ln][0]
    assert line.rsplit("|", 1)[1].split() == ["2", "no", "0"]   # n, cov, cens columns
    assert "n/a" in line


# ------------------------------------------------------------------ (d) delta table intersection

def test_delta_table_uses_grid_intersection(tmp_path):
    a = write_run(tmp_path, "a", [4000.0, 5000.0, 6000.0, 8000.0])
    b = write_run(tmp_path, "b", [5000.0, 6000.0, 7000.0])
    stdout, payload, _ = invoke(("a", a), ("b", b), control="b", tmp_path=tmp_path)
    assert "shared 2 freqs" in stdout
    delta_block = stdout.split("(delta vs b)")[1].splitlines()
    data_rows = [ln for ln in delta_block if ln.startswith("  ") and ln.strip()[:4].replace(".", "").isdigit()]
    assert len(data_rows) == 2                       # 5000 and 6000 Hz only
    assert payload["metric_version"] == 2


def test_disjoint_grids_print_one_line_not_a_crash(tmp_path):
    a = write_run(tmp_path, "a", [4000.0, 5000.0])
    b = write_run(tmp_path, "b", [11000.0, 12000.0])
    stdout, _, _ = invoke(("a", a), ("b", b), control="b", tmp_path=tmp_path)
    assert "shared 0 freqs" in stdout
    assert "no shared frequencies" in stdout


# ------------------------------------------------------------------ (e) Re(Z) raw vs detrended

def test_re_z_raw_std_differs_from_detrended_on_log_linear_trend(tmp_path):
    e = write_run(tmp_path, "trend", GRID_4_16_KHZ,
                  re_z=lambda f: 0.5 + 0.1 * np.log2(np.asarray(f) / 1000.0))
    _, payload, _ = invoke(("e", e), tmp_path=tmp_path)
    allb = payload["runs"]["e"]["summary"]["all"]
    raw, det = allb["re_z_raw_std"], allb["re_z_detrended_std"]
    assert raw is not None and det is not None
    assert raw != det
    assert det < raw / 5.0                           # the 1-octave smooth removes the trend
    assert allb["re_z_ripple"] == det                # legacy alias is the detrended value
