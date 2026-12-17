"""Synthetic-oracle tests for the additive V12-A research diagnostics.

No solver, mesher, run directory or real response is read here.  Every numeric
expectation is either a closed-form acoustic value (omni DI 0, cardioid/dipole
4.771 dB), an independently recomputed weighted statistic, or an exact topology
expectation (seam wrap, polar cap, detached island count).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from hornlab_search.metrics import v12_diagnostics as v12
from hornlab_search.metrics.acoustic_v2 import sphere_weights

REPO = Path(__file__).resolve().parents[2]
_SPEC = importlib.util.spec_from_file_location(
    "v12_diagnostic_replay_for_tests",
    REPO / "tools" / "analysis" / "v12_diagnostic_replay.py",
)
replay = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(replay)

LAYOUT = v12.CANONICAL_BALLOON_LAYOUT


# --------------------------------------------------------------------------- helpers


def make_grid(n_t: int, n_p: int):
    """Canonical theta-major unit directions, theta 0..180, phi 0..360 exclusive."""
    theta = np.linspace(0.0, np.pi, n_t)
    phi = np.linspace(0.0, 2.0 * np.pi, n_p, endpoint=False)
    tt, pp = np.meshgrid(theta, phi, indexing="ij")
    dirs = np.stack(
        [np.sin(tt) * np.cos(pp), np.sin(tt) * np.sin(pp), np.cos(tt)], axis=-1
    ).reshape(-1, 3)
    theta_deg = np.degrees(tt).ravel()
    phi_deg = np.degrees(pp).ravel() % 360.0
    return dirs, theta_deg, phi_deg


def make_balloon(pattern, n_t=45, n_p=91, freqs=None):
    """``pattern(f, dirs) -> dB`` evaluated on the canonical grid."""
    dirs, _theta, _phi = make_grid(n_t, n_p)
    if freqs is None:
        freqs = np.array([1600.0, 1800.0, 2000.0, 2250.0, 2500.0, 2800.0,
                          3150.0, 3550.0, 4000.0, 4500.0, 5000.0, 5600.0,
                          6300.0, 7100.0, 8000.0])
    freqs = np.asarray(freqs, dtype=float)
    spl = np.array([pattern(float(f), dirs) for f in freqs], dtype=float)
    meta = {"balloon_grid": [n_t, n_p], "balloon_layout": LAYOUT}
    return v12.balloon_grid_from_arrays(spl, dirs, freqs, meta), freqs, dirs


def make_response(freqs, angles, spl_h, spl_v=None, balloon=None, z=None):
    if spl_v is None:
        spl_v = np.array(spl_h, copy=True)
    return SimpleNamespace(
        freqs_hz=np.asarray(freqs, dtype=float),
        h_angles_deg=np.asarray(angles, dtype=float),
        v_angles_deg=np.asarray(angles, dtype=float),
        spl_h_db=np.asarray(spl_h, dtype=float),
        spl_v_db=np.asarray(spl_v, dtype=float),
        spl_balloon_db=None if balloon is None else balloon.spl_balloon_db,
        balloon_dirs=None if balloon is None else balloon.dirs,
        meta={} if balloon is None else dict(balloon.meta),
        z_throat=z,
    )


def trapezoid_log_weights(freqs):
    f = np.asarray(freqs, dtype=float)
    d = np.diff(np.log2(f))
    w = np.zeros_like(f)
    w[:-1] += d / 2.0
    w[1:] += d / 2.0
    w /= d.sum()
    return w


def equal_weight_quantile(values, q):
    v = np.sort(np.asarray(values, dtype=float))
    cdf = np.arange(1, v.size + 1, dtype=float) / v.size
    return float(np.interp(q, cdf, v))


def di_from_adapter_arrays(adapter):
    """Independent power-mean DI from the adapter's arrays and weights."""
    n_p = adapter.grid[1]
    rel = adapter.spl_balloon_db - adapter.spl_balloon_db[:, :n_p].mean(
        axis=1, keepdims=True)
    q = 10.0 ** (rel / 10.0)
    return -10.0 * np.log10(np.sum(adapter.weights[None, :] * q, axis=1))


FREQS_WIDE = np.array([900.0, 1000.0, 1120.0, 1250.0, 1400.0, 1600.0, 1800.0,
                       2000.0, 2250.0, 2500.0, 2800.0, 3150.0, 3550.0, 4000.0,
                       4500.0, 5000.0, 5600.0, 6300.0, 7100.0, 8000.0])
ANGLES_73 = np.arange(-36, 37, dtype=float) * 2.5


def on_axis_constant(freqs, angles, level):
    return np.tile(np.full(angles.size, float(level)), (len(freqs), 1))


# --------------------------------------------------------------------------- adapter


def test_adapter_weights_ordering_and_poles():
    adapter, _f, _d = make_balloon(lambda f, d: 50.0 + 0.0 * d[:, 2])
    assert adapter.grid == (45, 91)
    assert adapter.n_dirs == 45 * 91
    assert abs(float(adapter.weights.sum()) - 1.0) < 1e-12
    assert np.allclose(adapter.weights, sphere_weights((45, 91)), atol=1e-14)
    assert math.isclose(adapter.theta_step_deg, 180.0 / 44.0, abs_tol=1e-9)
    assert math.isclose(adapter.phi_step_deg, 360.0 / 91.0, abs_tol=1e-9)
    assert adapter.row_status == (v12.STATUS_VALID,) * 15
    assert np.allclose(adapter.dirs[:91], [0.0, 0.0, 1.0], atol=1e-12)
    assert np.allclose(adapter.dirs[-91:], [0.0, 0.0, -1.0], atol=1e-12)


def test_adapter_refuses_duplicate_frequencies():
    freqs = np.array([1000.0, 1200.0, 1200.0, 1600.0])
    with pytest.raises(v12.DuplicateFrequencyError):
        v12.balloon_grid_from_arrays(
            np.zeros((4, 45 * 91)), make_grid(45, 91)[0], freqs,
            {"balloon_grid": [45, 91], "balloon_layout": LAYOUT})


def test_adapter_refuses_nonfinite_or_nonunit_directions():
    dirs, _t, _p = make_grid(45, 91)
    bad = dirs.copy()
    bad[100, 0] = np.nan
    with pytest.raises(v12.BalloonGridError):
        v12.balloon_grid_from_arrays(
            np.zeros((2, 45 * 91)), bad, [1000.0, 2000.0],
            {"balloon_grid": [45, 91], "balloon_layout": LAYOUT})
    scaled = dirs.copy()
    scaled[100] *= 1.1
    with pytest.raises(v12.BalloonGridError):
        v12.balloon_grid_from_arrays(
            np.zeros((2, 45 * 91)), scaled, [1000.0, 2000.0],
            {"balloon_grid": [45, 91], "balloon_layout": LAYOUT})


def test_adapter_refuses_transposed_layout_and_unsupported_strings():
    dirs, _t, _p = make_grid(45, 91)
    transposed = dirs.reshape(45, 91, 3).transpose(1, 0, 2).reshape(-1, 3)
    with pytest.raises(v12.BalloonGridError):
        v12.balloon_grid_from_arrays(
            np.zeros((2, 45 * 91)), transposed, [1000.0, 2000.0],
            {"balloon_grid": [45, 91], "balloon_layout": LAYOUT})
    with pytest.raises(v12.UnsupportedBalloonLayout):
        v12.parse_balloon_layout("equal-area fibonacci sphere")
    with pytest.raises(v12.UnsupportedBalloonLayout):
        v12.parse_balloon_layout(None)


def test_adapter_dict_weighting_accepts_sin_refuses_cos():
    dirs, _t, _p = make_grid(23, 45)
    base = {
        "balloon_grid": [23, 45],
        "balloon_layout": {"order": "theta_major", "theta_range": [0, 180],
                           "phi_range": [0, 360], "weighting": "sin(theta)"},
    }
    adapter = v12.balloon_grid_from_arrays(
        np.zeros((2, 23 * 45)), dirs, [1600.0, 2000.0], base)
    assert adapter.grid == (23, 45)
    for weighting in ("cos_theta", "cos(theta)", "equal_area", "fibonacci"):
        bad = dict(base)
        bad["balloon_layout"] = dict(base["balloon_layout"], weighting=weighting)
        with pytest.raises(v12.UnsupportedBalloonLayout):
            v12.balloon_grid_from_arrays(
                np.zeros((2, 23 * 45)), dirs, [1600.0, 2000.0], bad)


def test_response_content_digest_stable_and_content_sensitive():
    adapter, freqs, _dirs = make_balloon(_cardioid_db, n_t=23, n_p=45)
    resp = make_response(freqs, ANGLES_73,
                         on_axis_constant(freqs, ANGLES_73, 50.0), balloon=adapter)
    resp.backend = "fake"
    resp.n_dof = 123
    d0 = v12.response_content_digest(resp)
    assert d0 == v12.response_content_digest(resp)
    resp.spl_h_db[0, 0] += 0.1
    assert v12.response_content_digest(resp) != d0
    resp.spl_h_db[0, 0] -= 0.1
    assert v12.response_content_digest(resp) == d0
    resp.meta["distance_m"] = 5.0
    assert v12.response_content_digest(resp) != d0


def test_nonfinite_balloon_row_is_typed_not_zero():
    freqs = np.array([1600.0, 2000.0, 2500.0, 3150.0, 4000.0, 5000.0, 6300.0, 8000.0])
    adapter, _f, _d = make_balloon(lambda f, d: 50.0 + 0.0 * d[:, 2],
                                   n_t=23, n_p=45, freqs=freqs)
    spl = adapter.spl_balloon_db.copy()
    spl[3, 10] = np.nan
    adapter = v12.balloon_grid_from_arrays(
        spl, adapter.dirs, adapter.freqs_hz, adapter.meta)
    assert adapter.row_status[3] == v12.STATUS_FAILED
    det = v12.detached_lobe_power(adapter)
    assert det["status"][3] == v12.STATUS_FAILED
    assert np.isnan(det["detached_fraction"][3])
    for term in (v12.seat_term(adapter), v12.beam_integrity_term(adapter),
                 v12.di_term(adapter)):
        assert term.status == v12.STATUS_UNSUPPORTED
        assert term.value is None  # never a silent zero


# --------------------------------------------------------------------------- DI oracles


def test_omni_di_is_zero():
    from hornlab_search.metrics.acoustic_v2 import balloon_di

    adapter, _f, _d = make_balloon(lambda f, d: 50.0 + 0.0 * d[:, 2])
    out = balloon_di(adapter.spl_balloon_db, adapter.grid)
    assert np.allclose(out["di_db"], 0.0, atol=1e-10)
    term = v12.di_term(adapter)
    assert term.status == v12.STATUS_VALID
    assert abs(term.value) < 1e-10


def _cardioid_db(_f, dirs):
    p = (1.0 + dirs[:, 2]) / 2.0
    return 20.0 * np.log10(np.maximum(p, 1e-6))


def _dipole_db(_f, dirs):
    p = np.abs(dirs[:, 2])
    return 20.0 * np.log10(np.maximum(p, 1e-6))


@pytest.mark.parametrize("pattern", [_cardioid_db, _dipole_db],
                         ids=["cardioid", "dipole"])
def test_cardioid_and_dipole_di_are_4p771(pattern):
    adapter, _f, _d = make_balloon(pattern)
    di = di_from_adapter_arrays(adapter)
    assert np.allclose(di, 4.771212547, atol=0.01)


def test_a7_di_sigma_matches_independent_weighted_sigma():
    freqs = np.array([1600.0, 1800.0, 2000.0, 2250.0, 2500.0, 2800.0,
                      3150.0, 3550.0, 4000.0, 4500.0, 5000.0, 5600.0,
                      6300.0, 7100.0, 8000.0])

    def pattern(f, dirs):
        # Frequency-dependent cardioid/omni blend: DI moves smoothly with f.
        w = 0.15 + 0.6 * (math.log2(f / 1600.0) / math.log2(5.0))
        p = (1.0 - w) + w * (1.0 + dirs[:, 2]) / 2.0
        return 20.0 * np.log10(np.maximum(p, 1e-6))

    adapter, _f, _d = make_balloon(pattern, freqs=freqs)
    term = v12.di_term(adapter)
    di = di_from_adapter_arrays(adapter)
    w = trapezoid_log_weights(freqs)
    mu = float(np.sum(w * di))
    sigma = math.sqrt(float(np.sum(w * (di - mu) ** 2)))
    assert term.status == v12.STATUS_VALID
    assert math.isclose(term.value, sigma, abs_tol=1e-12)
    assert math.isclose(term.detail["di_mean_db"], mu, abs_tol=1e-12)


# --------------------------------------------------------------------------- detached


def _flat_with_lobes(lobe_center_theta=60.0, lobe_center_phi=90.0):
    core = np.array([math.sin(math.radians(lobe_center_theta))
                     * math.cos(math.radians(lobe_center_phi)),
                     math.sin(math.radians(lobe_center_theta))
                     * math.sin(math.radians(lobe_center_phi)),
                     math.cos(math.radians(lobe_center_theta))])

    def pattern(f, dirs):
        th = np.degrees(np.arccos(np.clip(dirs[:, 2], -1.0, 1.0)))
        ang = np.degrees(np.arccos(np.clip(dirs @ core, -1.0, 1.0)))
        out = np.full(dirs.shape[0], -60.0)
        out[th <= 30.0 + 1e-9] = 0.0
        out[ang <= 5.0 + 1e-9] = -3.0
        # A second, -7.5 dB lobe is invisible at -6 dB but visible at -9/-12.
        far = np.array([0.0, 0.0, -1.0])
        ang2 = np.degrees(np.arccos(np.clip(dirs @ far, -1.0, 1.0)))
        out[ang2 <= 4.0 + 1e-9] = -7.5
        out[th <= 30.0 + 1e-9] = 0.0  # main cap wins on overlap
        return 50.0 + out

    return pattern


def test_detached_lobe_known_solid_angle_and_r03_separation():
    # A finer grid keeps the 5 deg cap's discrete solid angle close to the analytic
    # scale; a 45x91 grid under-resolves it by ~14 %.
    adapter, _f, _d = make_balloon(_flat_with_lobes(), n_t=91, n_p=181)
    det = v12.detached_lobe_power(adapter)
    i = int(np.flatnonzero(np.isclose(adapter.freqs_hz, 4000.0))[0])
    assert det["status"][i] == v12.STATUS_VALID
    assert det["island_count"][i] == 1
    assert math.isclose(det["max_detached_db"][i], -3.0, abs_tol=1e-9)
    # The plateau is flat, so argmax may be any cell in the 5 deg cap; assert the
    # reported direction is inside that cap rather than exactly at its centre.
    th = math.radians(det["max_detached_theta_deg"][i])
    ph = math.radians(det["max_detached_phi_deg"][i])
    reported = np.array([math.sin(th) * math.cos(ph),
                         math.sin(th) * math.sin(ph), math.cos(th)])
    centre = np.array([math.sin(math.radians(60.0)) * math.cos(math.radians(90.0)),
                       math.sin(math.radians(60.0)) * math.sin(math.radians(90.0)),
                       math.cos(math.radians(60.0))])
    assert math.degrees(math.acos(float(np.clip(reported @ centre, -1.0, 1.0)))) < 5.1
    # -9/-12 see the second, -7.5 dB lobe; the -6 dB count does not.
    assert det["island_count_9db"][i] == 2
    assert det["island_count_12db"][i] == 2
    # R03: all-outside power is a different, larger diagnostic.
    assert det["outside_all_fraction"][i] > det["detached_fraction"][i] > 0.0
    # Analytic scale: main cap 0 dB, one -3 dB cap of 5 deg radius.
    omega_main = 2.0 * math.pi * (1.0 - math.cos(math.radians(30.0)))
    omega_lobe = 2.0 * math.pi * (1.0 - math.cos(math.radians(5.0)))
    expected = (0.5 * omega_lobe) / (omega_main + 0.5 * omega_lobe)
    assert math.isclose(det["detached_fraction"][i], expected, rel_tol=0.08)
    numerator = det["detached_power_numerator"][i]
    denominator = det["detached_power_denominator"][i]
    assert denominator > 0.0
    assert math.isclose(numerator / denominator, det["detached_fraction"][i],
                        abs_tol=1e-15)
    assert math.isclose(det["outside_all_power_numerator"][i]
                        / det["outside_all_power_denominator"][i],
                        det["outside_all_fraction"][i], abs_tol=1e-15)


def test_tapered_beam_has_no_detached_lobes():
    adapter, _f, _d = make_balloon(_cardioid_db)
    det = v12.detached_lobe_power(adapter)
    for i in range(len(adapter.freqs_hz)):
        assert det["island_count"][i] == 0
        assert det["detached_fraction"][i] == 0.0
        assert det["outside_all_fraction"][i] > 0.0
    term = v12.beam_integrity_term(adapter)
    assert term.status == v12.STATUS_VALID
    assert abs(term.value) < 1e-12


def test_seam_wrap_detached_lobe_is_one_island():
    def pattern(f, dirs):
        th = np.degrees(np.arccos(np.clip(dirs[:, 2], -1.0, 1.0)))
        ph = np.degrees(np.arctan2(dirs[:, 1], dirs[:, 0])) % 360.0
        out = np.full(dirs.shape[0], -60.0)
        out[th <= 20.0 + 1e-9] = 0.0
        seam = np.minimum(ph, 360.0 - ph) <= 8.0
        out[(th >= 55.0) & (th <= 65.0) & seam] = -3.0
        return 50.0 + out

    adapter, _f, _d = make_balloon(pattern)
    det = v12.detached_lobe_power(adapter)
    i = int(np.flatnonzero(np.isclose(adapter.freqs_hz, 4000.0))[0])
    assert det["island_count"][i] == 1
    assert det["detached_fraction"][i] > 0.0


def test_polar_cap_connects_through_south_pole():
    n_t, n_p = 45, 91

    def pattern(f, dirs):
        th = np.degrees(np.arccos(np.clip(dirs[:, 2], -1.0, 1.0)))
        ph = np.degrees(np.arctan2(dirs[:, 1], dirs[:, 0])) % 360.0
        out = np.full(dirs.shape[0], -60.0)
        out[th <= 10.0 + 1e-9] = 0.0
        tube = (np.minimum(ph, 360.0 - ph) <= 5.0) | (ph >= 355.0)
        out[tube] = 0.0
        patch = (th >= 175.0) & (np.abs(ph - 180.0) <= 5.0)
        out[patch] = 0.0
        # The south pole is ONE direction; force its duplicated samples consistent.
        out[-n_p:] = 0.0
        return 50.0 + out

    adapter, _f, _d = make_balloon(pattern, n_t=n_t, n_p=n_p)
    det = v12.detached_lobe_power(adapter)
    i = int(np.flatnonzero(np.isclose(adapter.freqs_hz, 4000.0))[0])
    # The patch touches the south pole, which is connected to the main tube; a
    # per-phi pole row would wrongly call this a detached island.
    assert det["status"][i] == v12.STATUS_VALID
    assert det["island_count"][i] == 0

    def detached_cap(f, dirs):
        th = np.degrees(np.arccos(np.clip(dirs[:, 2], -1.0, 1.0)))
        out = np.full(dirs.shape[0], -60.0)
        out[th <= 10.0 + 1e-9] = 0.0
        out[th >= 170.0] = -3.0
        return 50.0 + out

    cap, _f2, _d2 = make_balloon(detached_cap, n_t=n_t, n_p=n_p)
    det2 = v12.detached_lobe_power(cap)
    assert det2["island_count"][i] == 1


def test_partial_south_pole_row_is_welded_not_split():
    n_t, n_p = 45, 91

    def pattern(f, dirs):
        th = np.degrees(np.arccos(np.clip(dirs[:, 2], -1.0, 1.0)))
        ph = np.degrees(np.arctan2(dirs[:, 1], dirs[:, 0])) % 360.0
        out = np.full(dirs.shape[0], -60.0)
        out[th <= 10.0 + 1e-9] = 0.0
        tube = np.minimum(ph, 360.0 - ph) <= 5.0
        out[tube] = 0.0
        patch = (th >= 175.0) & (np.abs(ph - 180.0) <= 5.0)
        out[patch] = 0.0
        # Partial south-pole row: two above-threshold blocks separated by a below
        # block, all within the 0.01 dB pole-consistency tolerance.  The row mean is
        # above threshold, so welding must make the pole one connected direction.
        j = np.arange(n_p)
        above = ((j <= 20) | ((j >= 35) & (j <= 65)))
        out[-n_p:] = np.where(
            above, v12.THRESHOLD_6DB + 0.003, v12.THRESHOLD_6DB - 0.003)
        return 50.0 + out

    adapter, _f, _d = make_balloon(pattern, n_t=n_t, n_p=n_p)
    assert all(s == v12.STATUS_VALID for s in adapter.row_status)
    det = v12.detached_lobe_power(adapter)
    i = int(np.flatnonzero(np.isclose(adapter.freqs_hz, 4000.0))[0])
    assert det["status"][i] == v12.STATUS_VALID
    # Without pole welding the two above-threshold pole blocks are disconnected;
    # with welding the patch at phi=180 connects through the one pole direction.
    assert det["island_count"][i] == 0


# --------------------------------------------------------------------------- A2 / A3


def test_a2_constant_is_zero_and_orthogonal_variation_is_one():
    freqs = np.array([1600.0, 1800.0, 2000.0, 2250.0, 2500.0, 2800.0,
                      3150.0, 3550.0, 4000.0, 4500.0, 5000.0, 5600.0,
                      6300.0, 7100.0, 8000.0])
    const, _f, _d = make_balloon(lambda f, d: 50.0 + 0.0 * d[:, 2], freqs=freqs)
    assert abs(v12.seat_term(const).value) < 1e-12

    w = trapezoid_log_weights(freqs)
    raw = np.resize(np.array([1.0, -1.0], dtype=float), len(freqs))
    raw = raw - float(np.sum(w * raw))
    raw = raw / math.sqrt(float(np.sum(w * raw * raw)))
    s = dict(zip(freqs.tolist(), raw.tolist()))

    def pattern(f, dirs):
        # Axis stays at 50 dB; every other direction moves by s(f).  D=s(f), and
        # <s>_f=0, so E=s(f) inside the seat ellipse.
        out = np.full(dirs.shape[0], 50.0 + s[float(f)])
        out[:91] = 50.0  # theta=0 pole row is the on-axis reference (zero weight)
        return out

    adapter, _f2, _d2 = make_balloon(pattern, freqs=freqs)
    term = v12.seat_term(adapter)
    assert term.status == v12.STATUS_VALID
    assert math.isclose(term.value, 1.0, abs_tol=1e-12)


def test_a2_a4_preregistered_support_rules():
    fine, _f, _d = make_balloon(lambda f, d: 50.0 + 0.0 * d[:, 2])
    fine_a2 = v12.seat_term(fine)
    fine_a4 = v12.beam_integrity_term(fine)
    assert fine_a2.support["grid_support"] == v12.GRID_SUPPORT_SUPPORTED
    assert fine_a4.support["grid_support"] == v12.GRID_SUPPORT_SUPPORTED
    assert fine_a2.support["decision_usable"] is True
    assert fine_a4.support["decision_usable"] is True

    coarse, _f2, _d2 = make_balloon(lambda f, d: 50.0 + 0.0 * d[:, 2],
                                    n_t=23, n_p=45)
    coarse_a2 = v12.seat_term(coarse)
    coarse_a4 = v12.beam_integrity_term(coarse)
    assert coarse_a2.support["grid_support"] == v12.GRID_SUPPORT_COARSE
    assert coarse_a4.support["grid_support"] == v12.GRID_SUPPORT_COARSE
    assert coarse_a2.support["decision_usable"] is False
    assert coarse_a4.support["decision_usable"] is False
    assert coarse_a2.value == 0.0  # value is still reported
    assert coarse_a4.value == 0.0

    # 19x6: A2 mask has 10 actual directions (<12); both grids also have step > 5 deg.
    sparse, _f3, _d3 = make_balloon(lambda f, d: 50.0 + 0.0 * d[:, 2],
                                    n_t=19, n_p=6)
    sparse_a2 = v12.seat_term(sparse)
    sparse_a4 = v12.beam_integrity_term(sparse)
    assert sparse_a2.status == v12.STATUS_VALID
    assert sparse_a2.support["n_dirs"] == 10
    assert sparse_a2.support["grid_support"] == v12.GRID_SUPPORT_COARSE
    assert sparse_a2.value == 0.0
    assert sparse_a4.status == v12.STATUS_VALID
    assert sparse_a4.support["grid_support"] == v12.GRID_SUPPORT_COARSE
    assert sparse_a4.value == 0.0

    # 5x8 has no usable positive-solid-angle cell in the mask: a typed refusal,
    # not a zero and not a COARSE_GRID value.
    unusable, _f4, _d4 = make_balloon(lambda f, d: 50.0 + 0.0 * d[:, 2],
                                      n_t=5, n_p=8)
    a2 = v12.seat_term(unusable)
    a4 = v12.beam_integrity_term(unusable)
    assert a2.status == v12.STATUS_UNSUPPORTED and a2.value is None
    assert a4.status == v12.STATUS_UNSUPPORTED and a4.value is None


def test_a3_edge_known_numeric_and_constant_zero():
    # On-axis 50; edge directions move by s(f)*amp(angle).  Per-direction frequency
    # mean removal leaves E=(s-<s>)*amp, so r_Omega=|amp|*rms(s) in that plane.
    raw = np.linspace(0.5, 1.5, len(FREQS_WIDE))
    s = dict(zip(FREQS_WIDE.tolist(), raw.tolist()))

    h_amp = {30.0: 1.0, 32.5: 2.0, 35.0: 3.0, 37.5: 4.0, 40.0: 5.0}
    v_amp = {a: float(i + 1) for i, a in enumerate(
        np.arange(10.0, 25.0 + 1e-9, 2.5))}
    spl_h = np.tile(np.full(ANGLES_73.size, 50.0), (len(FREQS_WIDE), 1))
    spl_v = spl_h.copy()
    for j, a in enumerate(ANGLES_73):
        if abs(a) in h_amp:
            spl_h[:, j] = 50.0 + raw * h_amp[abs(a)]
        if abs(a) in v_amp:
            spl_v[:, j] = 50.0 + raw * v_amp[abs(a)]
    resp = make_response(FREQS_WIDE, ANGLES_73, spl_h, spl_v)

    def expected_plane(spl, amp, band_lo, band_hi):
        sel = (FREQS_WIDE >= band_lo) & (FREQS_WIDE <= band_hi)
        w = trapezoid_log_weights(FREQS_WIDE[sel])
        ss = raw[sel]
        e = ss - float(np.sum(w * ss))
        rms = math.sqrt(float(np.sum(w * e * e)))
        rms_raw = math.sqrt(float(np.sum(w * ss * ss)))
        r = [abs(amp[abs(a)]) * rms for a in ANGLES_73 if abs(a) in amp]
        r_raw = [abs(amp[abs(a)]) * rms_raw for a in ANGLES_73 if abs(a) in amp]
        return (float(np.mean(r)), equal_weight_quantile(r, 0.90),
                float(np.mean(r_raw)), equal_weight_quantile(r_raw, 0.90))

    mh, qh, mh_raw, qh_raw = expected_plane(spl_h, h_amp, 900.0, 8000.0)
    mv, qv, mv_raw, qv_raw = expected_plane(spl_v, v_amp, 1600.0, 8000.0)
    expected = 0.5 * (0.5 * (mh + mv)) + 0.5 * (0.5 * (qh + qv))
    expected_raw = (0.5 * (0.5 * (mh_raw + mv_raw))
                    + 0.5 * (0.5 * (qh_raw + qv_raw)))
    term = v12.edge_term(resp)
    assert term.status == v12.STATUS_VALID
    assert math.isclose(term.value, expected, abs_tol=1e-10)
    assert math.isclose(term.detail["a3_raw"], expected_raw, abs_tol=1e-10)
    assert not math.isclose(term.detail["a3_raw"], term.value, abs_tol=1e-6)
    assert term.detail["a3_dossier_exact"] is False
    assert term.detail["a3_research_only"] is True
    assert term.support["grid_support"] == "dense"

    const = make_response(FREQS_WIDE, ANGLES_73,
                          on_axis_constant(FREQS_WIDE, ANGLES_73, 50.0))
    assert abs(v12.edge_term(const).value) < 1e-12


def test_a3_two_directions_per_side_is_refused():
    # H 30-40 and V 10-25 each have exactly two samples per side.
    angles = np.array([-40.0, -30.0, -25.0, -10.0, 0.0,
                       10.0, 25.0, 30.0, 40.0])
    resp = make_response(FREQS_WIDE, angles,
                         on_axis_constant(FREQS_WIDE, angles, 50.0))
    term = v12.edge_term(resp)
    assert term.status == v12.STATUS_UNSUPPORTED
    assert term.value is None
    assert "per side" in term.reason


# --------------------------------------------------------------------------- A5 / A6


@pytest.mark.parametrize("level", [45.0, 50.0, 55.0])
def test_a5_constant_spl_45_50_55_has_zero_residual(level):
    spl = on_axis_constant(FREQS_WIDE, ANGLES_73, level)
    resp = make_response(FREQS_WIDE, ANGLES_73, spl)
    term = v12.axial_term(resp)
    assert term.status == v12.STATUS_VALID
    assert abs(term.value) < 1e-12
    assert abs(term.detail["slope_db_per_oct"]) < 1e-12


def test_a5_known_residual_matches_independent_statistics():
    w = trapezoid_log_weights(FREQS_WIDE)
    x = np.log2(FREQS_WIDE)
    xc = x - float(np.sum(w * x))
    r0 = np.array([1.0, -1.0] * (len(FREQS_WIDE) // 2))
    design = np.column_stack([np.ones_like(x), xc])
    coef = np.linalg.lstsq(design * np.sqrt(w)[:, None],
                           r0 * np.sqrt(w), rcond=None)[0]
    residual = r0 - design @ coef
    spl = 50.0 + 6.0 * xc + residual
    resp = make_response(FREQS_WIDE, ANGLES_73,
                         np.tile(spl, (ANGLES_73.size, 1)).T)
    term = v12.axial_term(resp)
    assert term.status == v12.STATUS_VALID
    assert math.isclose(term.detail["slope_db_per_oct"], 6.0, abs_tol=1e-9)

    sel_low = (FREQS_WIDE >= 900.0) & (FREQS_WIDE <= 3000.0)
    w_low = trapezoid_log_weights(FREQS_WIDE[sel_low])
    r_low = residual[sel_low]
    R_all = math.sqrt(float(np.sum(w * residual ** 2)))
    R_low = math.sqrt(float(np.sum(w_low * r_low ** 2)))
    order = np.argsort(np.abs(residual), kind="stable")
    p95 = float(np.interp(0.95, np.cumsum(w[order]), np.abs(residual)[order]))
    expected = 0.45 * R_all / 1.5 + 0.35 * R_low / 1.5 + 0.20 * p95 / 3.0
    assert math.isclose(term.value, expected, abs_tol=1e-9)


def test_a6_load_known_numeric_and_missing_is_not_zero():
    freqs = np.array([900.0, 1100.0, 1400.0, 1800.0, 2300.0, 3000.0,
                      3800.0, 4800.0, 5600.0])
    z = np.full(freqs.size, 0.35 + 0.0j)
    resp = make_response(freqs, ANGLES_73,
                         on_axis_constant(freqs, ANGLES_73, 50.0), z=z)
    term = v12.load_term(resp)
    assert term.status == v12.STATUS_VALID
    assert math.isclose(term.value, 1.0, abs_tol=1e-12)

    missing = make_response(freqs, ANGLES_73,
                            on_axis_constant(freqs, ANGLES_73, 50.0), z=None)
    mt = v12.load_term(missing)
    assert mt.status == v12.STATUS_MISSING and mt.value is None

    bad = z.copy()
    bad[4] = np.nan + 0.0j
    bad_resp = make_response(freqs, ANGLES_73,
                             on_axis_constant(freqs, ANGLES_73, 50.0), z=bad)
    bt = v12.load_term(bad_resp)
    assert bt.status == v12.STATUS_UNSUPPORTED
    assert bt.value is None


# --------------------------------------------------------------------------- A1 / composite


def test_a1_reuses_home_w1_v1_a1_term_for_constant_width():
    angles = ANGLES_73
    spl = np.full((len(FREQS_WIDE), angles.size), -30.0)
    inside = np.abs(angles) < 25.0 - 1e-9
    edge = np.isclose(np.abs(angles), 25.0)
    spl[:, inside] = 0.0
    spl[:, edge] = v12.THRESHOLD_6DB
    z = np.full(FREQS_WIDE.size, 1.0 + 0.0j)
    resp = make_response(FREQS_WIDE, angles, spl, z=z)
    term = v12.a1_term(resp)
    assert term.status == v12.STATUS_VALID
    assert abs(term.value) < 1e-12
    assert term.detail["w1_h_rms_deg"] == 0.0
    assert term.detail["w1_v_rms_deg"] == 0.0


def _valid_term(key, value=1.0):
    return v12.TermResult(key, v12.TERM_LABELS[key], float(value), "normalized",
                          v12.STATUS_VALID, "", {}, {})


def test_composite_requires_all_terms_and_uses_fixed_weights():
    terms = {k: _valid_term(k) for k in v12.TERM_ORDER}
    comp = v12.composite_from_terms(terms)
    assert comp["status"] == v12.STATUS_VALID
    assert math.isclose(comp["value"], 10.0, abs_tol=1e-12)
    assert math.isclose(comp["coefficient_sum"], 10.0, abs_tol=1e-12)
    terms["A4"] = v12.TermResult("A4", v12.TERM_LABELS["A4"], None, "normalized",
                                 v12.STATUS_UNSUPPORTED, "detached unsupported", {}, {})
    comp = v12.composite_from_terms(terms)
    assert comp["status"] == v12.STATUS_UNSUPPORTED
    assert comp["value"] is None
    assert comp["missing_terms"] == ["A4"]
    assert comp["partial_sum_ignored"] is True


# --------------------------------------------------------------------------- grid sensitivity


def _omni(f, d):
    return 50.0 + 0.0 * d[:, 2]


def test_grid_sensitivity_dense_subset_and_analytic_coarse_di():
    adapter, _f, _d = make_balloon(_cardioid_db)
    gs = v12.grid_sensitivity(adapter)
    assert gs["applicable"] is True
    assert gs["full_grid"] == [45, 91] and gs["coarse_grid"] == [23, 45]
    assert gs["decimated_grid"] == [23, 45]
    assert math.isclose(gs["coarse_phi_step_deg_actual"], 7.9120879, abs_tol=1e-6)
    assert math.isclose(gs["coarse_phi_step_deg_nominal"], 8.0, abs_tol=1e-12)
    assert math.isclose(gs["coarse_phi_seam_deg"], 11.8681319, abs_tol=1e-6)
    assert math.isclose(gs["coarse_phi_last_deg"], 348.1318681, abs_tol=1e-6)
    assert "every-other-sample" in gs["subset"]
    assert "not an exact 23x45" in gs["subset"]
    coarse = v12.subset_dense_balloon(adapter)
    assert coarse.grid == (23, 45)
    assert np.allclose(coarse.weights, sphere_weights((23, 45)), atol=1e-14)
    theta_idx = np.arange(0, 45, 2)
    phi_idx = np.arange(0, 91, 2)[:45]
    sel = (theta_idx[:, None] * 91 + phi_idx[None, :]).ravel()
    assert np.array_equal(coarse.spl_balloon_db, adapter.spl_balloon_db[:, sel])
    assert np.array_equal(coarse.theta_deg, adapter.theta_deg[sel])
    # Independent coarse DI and A2 recomputation.
    di = di_from_adapter_arrays(coarse)
    dt = v12.di_term(coarse)
    assert np.allclose(dt.detail["di_db"], di, atol=1e-12)
    assert math.isclose(gs["terms"]["A7"]["coarse"], dt.value, abs_tol=1e-12)
    assert math.isclose(gs["terms"]["A7"]["delta"],
                        dt.value - v12.di_term(adapter).value, abs_tol=1e-12)
    a2 = v12.seat_term(coarse)
    # Independent coarse A2: direction mask, solid-angle weights, log-frequency RMS.
    x, y, z = coarse.dirs[:, 0], coarse.dirs[:, 1], coarse.dirs[:, 2]
    h = np.degrees(np.arctan2(x, z))
    v = np.degrees(np.arctan2(y, z))
    mask = ((h / 30.0) ** 2 + (v / 10.0) ** 2) <= 1.0 + 1e-9
    wm = coarse.weights[mask]
    wm = wm / wm.sum()
    rel = coarse.spl_balloon_db - coarse.spl_balloon_db[:, :45].mean(
        axis=1, keepdims=True)
    d = rel[:, mask]
    wf = trapezoid_log_weights(coarse.freqs_hz)
    e = d - np.sum(d * wf[:, None], axis=0)[None, :]
    e2_f = np.sum(wm[None, :] * e * e, axis=1)
    expected_a2 = math.sqrt(float(np.sum(wf * e2_f)))
    assert math.isclose(a2.value, expected_a2, abs_tol=1e-12)
    assert math.isclose(gs["terms"]["A2"]["coarse"], a2.value, abs_tol=1e-12)
    assert math.isclose(gs["terms"]["A2"]["delta"],
                        a2.value - v12.seat_term(adapter).value, abs_tol=1e-12)
    assert gs["terms"]["A4"]["delta"] == 0.0
    assert gs["coarse_support"] == {"A2": v12.GRID_SUPPORT_COARSE,
                                    "A4": v12.GRID_SUPPORT_COARSE,
                                    "A7": v12.GRID_SUPPORT_SUPPORTED}
    assert gs["full_support"] == {"A2": v12.GRID_SUPPORT_SUPPORTED,
                                  "A4": v12.GRID_SUPPORT_SUPPORTED,
                                  "A7": v12.GRID_SUPPORT_SUPPORTED}


def test_grid_sensitivity_omni_has_zero_deltas():
    adapter, _f, _d = make_balloon(_omni)
    gs = v12.grid_sensitivity(adapter)
    assert gs["applicable"] is True
    for key in ("A2", "A4", "A7"):
        assert gs["terms"][key]["status"] == v12.STATUS_VALID
        assert abs(gs["terms"][key]["delta"]) < 1e-12


def test_grid_sensitivity_detects_dense_only_hot_spot():
    center = np.array([
        math.sin(math.radians(12.0)) * math.cos(math.radians(45.0)),
        math.sin(math.radians(12.0)) * math.sin(math.radians(45.0)),
        math.cos(math.radians(12.0)),
    ])
    freqs = np.array([1600.0, 1800.0, 2000.0, 2250.0, 2500.0, 2800.0,
                      3150.0, 3550.0, 4000.0, 4500.0, 5000.0, 5600.0,
                      6300.0, 7100.0, 8000.0])
    raw = np.array([6.0, -6.0] * 7 + [6.0])

    def pattern(f, dirs):
        ang = np.degrees(np.arccos(np.clip(dirs @ center, -1.0, 1.0)))
        amp = raw[int(np.flatnonzero(np.isclose(freqs, float(f)))[0])]
        out = np.full(dirs.shape[0], 50.0)
        out[ang <= 3.0 + 1e-9] = 50.0 + amp
        return out

    adapter, _f, _d = make_balloon(pattern, freqs=freqs)
    gs = v12.grid_sensitivity(adapter)
    assert gs["applicable"] is True
    # A2 and A4 see the dense-only hot spot; the exact 23x45 subset misses it.
    assert gs["terms"]["A2"]["full"] > 0.1
    assert gs["terms"]["A2"]["coarse"] < 1e-12
    assert gs["terms"]["A2"]["delta"] < -0.1
    assert gs["terms"]["A4"]["full"] > 0.005
    assert gs["terms"]["A4"]["coarse"] < 1e-12
    assert gs["terms"]["A4"]["delta"] < -0.005


def test_grid_sensitivity_not_applicable_to_coarse_input():
    adapter, _f, _d = make_balloon(_omni, n_t=23, n_p=45)
    gs = v12.grid_sensitivity(adapter)
    assert gs["applicable"] is False
    assert gs["label"] == "resolution_sensitivity_not_a_ranking"


# --------------------------------------------------------------------------- cohort identity


def _identity_row(row_id, design, digest, n_freq, run_label, mode, value):
    return {
        "row_id": row_id,
        "design_hash": design,
        "response_content_sha256": digest,
        "response_sha256": "f" * 64,
        "n_freq": n_freq,
        "run_label": run_label,
        "response_path": f"/tmp/{run_label}/{design}/response.npz",
        "mode": mode,
        "is_verify": mode == "verify",
        "comparables": {"V12": value, "V11": None, "F": None, "W1": None},
    }


def test_cli_collapse_identical_copies_and_verify_representative():
    # Identical response copies: one identity row with both labels.
    rows = [
        _identity_row("a", "d22", "a" * 64, 24, "screen_copy1", "screen", 3.0),
        _identity_row("b", "d22", "a" * 64, 24, "screen_copy2", "screen", 3.0),
        # Same design, different response identity: verify is representative.
        _identity_row("c", "d22", "b" * 64, 24, "screen_24", "screen", 4.0),
        _identity_row("d", "d22", "c" * 64, 29, "verify_29", "verify", 3.0),
    ]
    reps, alts, identities, copies = replay.collapse_and_select(rows)
    assert len(identities) == 3
    assert len(reps) == 1
    assert reps[0]["is_verify"] is True
    assert reps[0]["response_content_sha256"] == "c" * 64
    assert len(copies) == 1
    assert copies[0]["n_copies"] == 2
    assert set(copies[0]["labels"]) == {"screen_copy1", "screen_copy2"}
    assert len(alts) == 2
    assert all(a["same_design_different_response"] is True for a in alts)
    assert all(a["representative"] is False for a in alts)


def _write_run_response(root: Path, design: str, payload: bytes) -> Path:
    path = root / "designs" / design / "response.npz"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return path


def test_frozen_manifest_verifies_count_and_hash(tmp_path):
    run = tmp_path / "run"
    resp = _write_run_response(run, "abc", b"response-one")
    manifest = tmp_path / "run_manifest.json"
    manifest.write_text(json.dumps({"runs": [str(run)]}), encoding="utf-8")
    frozen = replay.freeze_run_manifest(manifest)
    assert frozen["expected_count"] == 1
    assert frozen["responses"][0]["sha256"] == hashlib.sha256(b"response-one").hexdigest()
    frozen_path = tmp_path / "frozen.json"
    frozen_path.write_text(json.dumps(frozen), encoding="utf-8")
    verified = replay.verify_frozen_manifest(frozen_path)
    assert verified["expected_count"] == 1
    assert verified["responses"][0]["path"] == str(resp.resolve())


def test_frozen_manifest_refuses_changed_missing_added_and_count(tmp_path):
    run = tmp_path / "run"
    resp = _write_run_response(run, "abc", b"one")
    manifest = tmp_path / "run_manifest.json"
    manifest.write_text(json.dumps({"runs": [str(run)]}), encoding="utf-8")
    frozen = replay.freeze_run_manifest(manifest)
    frozen_path = tmp_path / "frozen.json"
    frozen_path.write_text(json.dumps(frozen), encoding="utf-8")

    bad_count = dict(frozen)
    bad_count["expected_count"] = 2
    count_path = tmp_path / "bad_count.json"
    count_path.write_text(json.dumps(bad_count), encoding="utf-8")
    with pytest.raises(replay.ManifestRefusal):
        replay.verify_frozen_manifest(count_path)

    resp.write_bytes(b"changed")
    with pytest.raises(replay.ManifestRefusal):
        replay.verify_frozen_manifest(frozen_path)
    resp.write_bytes(b"one")

    _write_run_response(run, "added", b"extra")
    with pytest.raises(replay.ManifestRefusal):
        replay.verify_frozen_manifest(frozen_path)
    # remove the added response so the missing case is isolated
    (run / "designs" / "added" / "response.npz").unlink()
    resp.unlink()
    with pytest.raises(replay.ManifestRefusal):
        replay.verify_frozen_manifest(frozen_path)


def test_read_json_accepts_utf8_bom(tmp_path):
    path = tmp_path / "bom.json"
    path.write_text("\ufeff" + json.dumps({"runs": []}), encoding="utf-8")
    assert replay._read_json(path) == {"runs": []}
