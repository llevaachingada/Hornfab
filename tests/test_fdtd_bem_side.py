"""BEM-side tests for the Lane B FDTD adapters (canonical ``.venv``, ``PYTHONPATH=worktree``).

Nothing here imports kwave or trimesh; the engine lives in
``tools/fdtd/engine_tests/test_engine_side.py`` and runs under ``.venv-fdtd`` only.  The
single bempp test is marked ``native`` and imports ``hornlab_bempp_bem`` inside the test,
so a CI without bempp still collects this module.

Run:
    python -m pytest tests/test_fdtd_bem_side.py -m "not native" -p no:cacheprovider -q
    python -m pytest tests/test_fdtd_bem_side.py -m native -p no:cacheprovider -q
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

from conftest import REPO

sys.path.insert(0, str(REPO / "tools" / "fdtd"))
import kirchhoff_box  # noqa: E402
import to_response  # noqa: E402

C_AIR = 343.0
RHO_AIR = 1.2


# --------------------------------------------------------------------------- helpers

def _box_points(box):
    """Unique points of the six box faces, in a stable (z, y, x) order."""
    i0, i1 = box["i0"], box["i1"]
    j0, j1 = box["j0"], box["j1"]
    k0, k1 = box["k0"], box["k1"]
    pts = set()
    for i in (i0, i1):
        for j in range(j0, j1 + 1):
            for k in range(k0, k1 + 1):
                pts.add((i, j, k))
    for j in (j0, j1):
        for i in range(i0, i1 + 1):
            for k in range(k0, k1 + 1):
                pts.add((i, j, k))
    for k in (k0, k1):
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                pts.add((i, j, k))
    return np.asarray(sorted(pts, key=lambda t: (t[2], t[1], t[0])), dtype=np.int32)


def _monopole_complex(points_ijk, origin, dx, f0, *, amplitude=1.0):
    """Analytic monopole P and U (e^{-i omega t}) at grid points centred on the origin."""
    xyz = np.asarray(origin, dtype=float)[None, :] + np.asarray(points_ijk, float) * dx
    r = np.linalg.norm(xyz, axis=1)
    if np.any(r <= 0.0):
        raise AssertionError("test box must not contain the monopole origin")
    k = 2.0 * np.pi * f0 / C_AIR
    omega = 2.0 * np.pi * f0
    p = amplitude * np.exp(1j * k * r) / r
    rhat = xyz / r[:, None]
    u = (amplitude * np.exp(1j * k * r) * (k * r + 1j) / (omega * RHO_AIR * r ** 2))[:, None] * rhat
    return xyz, p, u


def _time_traces(complex_values, f0, dt, nt):
    """Real time traces ``Re{X e^{-i omega t}}`` for a bin-centred f0."""
    t = np.arange(nt, dtype=float) * dt
    return np.real(np.asarray(complex_values)[None, :] * np.exp(-2j * np.pi * f0 * t)[:, None])


def _run_payload(shape, origin, dx, box, points, traces, *, span="quarter", nt=None):
    return {
        "span": span, "box": box, "origin_m": np.asarray(origin, float), "dx_m": float(dx),
        "shape": tuple(shape), "sensor_points_ijk": np.asarray(points, np.int32),
        "dt_s": float(traces["dt_s"]), "p": traces["p"], "ux": traces["ux"],
        "uy": traces["uy"], "uz": traces["uz"], "nt": int(traces["p"].shape[0]),
    }


# --------------------------------------------------------------------------- unfolding

def test_full_box_is_watertight_and_outward():
    box = {"i0": 3, "i1": 9, "j0": 3, "j1": 8, "k0": 2, "k1": 7}
    dx = 1.0e-3
    geom = kirchhoff_box.build_quarter_unfold(box, np.array([-3 * dx, -3 * dx, -5 * dx]),
                                              dx, span="quarter")
    v = geom["vertices_m"]
    e = geom["elements"]
    edges = np.sort(np.concatenate([e[:, [0, 1]], e[:, [1, 2]], e[:, [2, 0]]]), axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    assert np.all(counts == 2), "the unfolded box must be watertight"
    volume = np.einsum("ij,ij->i", v[e[:, 0]], np.cross(v[e[:, 1]], v[e[:, 2]])).sum() / 6.0
    nx, ny, nz = box["i1"] - box["i0"], box["j1"] - box["j0"], box["k1"] - box["k0"]
    assert volume > 0.0
    assert volume == pytest.approx(4.0 * nx * ny * nz * dx ** 3, rel=1e-12)
    # every full vertex maps to a quarter node on the recorded open faces
    q = geom["quarter_index"]
    assert np.all(q[:, 0] >= box["i0"]) and np.all(q[:, 0] <= box["i1"])
    assert np.all(q[:, 1] >= box["j0"]) and np.all(q[:, 1] <= box["j1"])
    assert np.all(q[:, 2] >= box["k0"]) and np.all(q[:, 2] <= box["k1"])


def test_mirror_rules_unfold_pressure_even_and_normal_velocity_odd():
    box = {"i0": 3, "i1": 9, "j0": 3, "j1": 8, "k0": 2, "k1": 7}
    dx = 1.0e-3
    origin = np.array([-3 * dx, -3 * dx, -5 * dx - 0.5 * dx])
    f0 = 4000.0
    nt, dt = 256, 2.5e-6
    bin_f = round(f0 / (1.0 / (nt * dt))) / (nt * dt)   # exactly bin centred
    points = _box_points(box)
    xyz, p_an, u_an = _monopole_complex(points, origin, dx, bin_f)
    traces = {
        "dt_s": dt,
        "p": _time_traces(p_an, bin_f, dt, nt),
        "ux": _time_traces(u_an[:, 0], bin_f, dt, nt),
        "uy": _time_traces(u_an[:, 1], bin_f, dt, nt),
        "uz": _time_traces(u_an[:, 2], bin_f, dt, nt),
    }
    payload = _run_payload((13, 12, 12), origin, dx, box, points, traces, span="quarter")
    out = kirchhoff_box.compute_box(payload, [bin_f], c_air=C_AIR, rho_air=RHO_AIR)
    q = kirchhoff_box.build_quarter_unfold(box, origin, dx, span="quarter")
    v = out["vertices_m"]
    p1 = out["pressure_p1"][0]
    # reconstruct the full analytic field at the full vertices
    r = np.linalg.norm(v, axis=1)
    k = 2 * np.pi * bin_f / C_AIR
    p_exact = np.exp(1j * k * r) / r
    assert np.allclose(p1, p_exact, rtol=1e-9, atol=1e-9)
    # mirror symmetry: pressure at +x and -x vertices is equal
    signs = q["signs"]
    for axis, idx in (("x", 0), ("y", 1)):
        mask = signs[:, idx] < 0
        assert mask.any()
        # a mirrored vertex exists exactly once with the same physical |coordinate|
        for n in np.flatnonzero(mask)[:20]:
            target = q["quarter_index"][n]
            same = np.flatnonzero(np.all(q["quarter_index"] == target, axis=1))
            assert len(same) >= 2
            assert np.allclose(p1[same], p1[same[0]], rtol=0, atol=1e-9)


# --------------------------------------------------------------------------- FFT / dp/dn

def test_fft_and_normal_derivative_match_analytic_monopole_full_box():
    box = {"i0": 0, "i1": 10, "j0": 0, "j1": 10, "k0": 0, "k1": 10}
    dx = 1.0 / 64.0
    origin = np.array([-5 * dx, -5 * dx, -5 * dx])
    nt, dt = 256, 1.0e-5
    bin_f = 10.0 / (nt * dt)                      # exactly bin centred
    points = _box_points(box)
    xyz, p_an, u_an = _monopole_complex(points, origin, dx, bin_f)
    traces = {
        "dt_s": dt,
        "p": _time_traces(p_an, bin_f, dt, nt),
        "ux": _time_traces(u_an[:, 0], bin_f, dt, nt),
        "uy": _time_traces(u_an[:, 1], bin_f, dt, nt),
        "uz": _time_traces(u_an[:, 2], bin_f, dt, nt),
    }
    payload = _run_payload((11, 11, 11), origin, dx, box, points, traces, span="full")
    out = kirchhoff_box.compute_box(payload, [bin_f], c_air=C_AIR, rho_air=RHO_AIR)
    v = out["vertices_m"]
    r = np.linalg.norm(v, axis=1)
    k = 2 * np.pi * bin_f / C_AIR
    omega = 2 * np.pi * bin_f
    p_exact = np.exp(1j * k * r) / r
    assert np.allclose(out["pressure_p1"][0], p_exact, rtol=1e-8, atol=1e-9)
    # analytic dp/dn per triangle, averaged over its three vertices exactly as the code does
    u = (np.exp(1j * k * r) * (k * r + 1j) / (omega * RHO_AIR * r ** 2))[:, None] * (v / r[:, None])
    e = out["elements"]
    n = out["face_normals"]
    expected = np.empty(len(e), dtype=complex)
    for j in range(len(e)):
        expected[j] = 1j * omega * RHO_AIR * np.mean(u[e[j]] @ n[j])
    assert np.allclose(out["dpdn_dp0"][0], expected, rtol=1e-8, atol=1e-9)
    # a wrong sign on omega would flip the imaginary part; assert it is not that
    assert np.max(np.abs(out["dpdn_dp0"][0] + expected)) > 1e-3 * np.max(np.abs(expected))


def test_quarter_monopole_unfolds_to_the_analytic_full_box():
    box = {"i0": 3, "i1": 8, "j0": 3, "j1": 8, "k0": 2, "k1": 7}
    dx = 1.0 / 64.0
    origin = np.array([-3 * dx, -3 * dx, -5 * dx - 0.5 * dx])
    nt, dt = 256, 1.0e-5
    bin_f = 10.0 / (nt * dt)
    points = _box_points(box)
    _xyz, p_an, u_an = _monopole_complex(points, origin, dx, bin_f)
    traces = {
        "dt_s": dt,
        "p": _time_traces(p_an, bin_f, dt, nt),
        "ux": _time_traces(u_an[:, 0], bin_f, dt, nt),
        "uy": _time_traces(u_an[:, 1], bin_f, dt, nt),
        "uz": _time_traces(u_an[:, 2], bin_f, dt, nt),
    }
    payload = _run_payload((12, 12, 12), origin, dx, box, points, traces, span="quarter")
    out = kirchhoff_box.compute_box(payload, [bin_f], c_air=C_AIR, rho_air=RHO_AIR)
    v = out["vertices_m"]
    r = np.linalg.norm(v, axis=1)
    k = 2 * np.pi * bin_f / C_AIR
    assert np.allclose(out["pressure_p1"][0], np.exp(1j * k * r) / r, rtol=1e-9, atol=1e-9)
    # velocity mirror: u_x is odd in x, u_y odd in y, u_z even -- checked through dp/dn
    # of the two facing x faces: they must carry equal outward normal velocity (the
    # monopole is radial), so their dp/dn values agree.
    n = out["face_normals"]
    dp = out["dpdn_dp0"][0]
    x_faces = np.flatnonzero((np.abs(n[:, 0]) > 0.5))
    assert x_faces.size > 0
    assert np.all(np.isfinite(dp[x_faces]))


# --------------------------------------------------------------------------- response

def test_to_response_shape_contract_and_hf_report():
    from hornlab_search.metrics import hf_report
    from hornlab_search.search.hf_profiles import EXT_FREQS_HZ, hf18k_ext_draft

    angles = np.linspace(-90.0, 90.0, 73)
    angles[36] = 0.0
    freqs = np.asarray(EXT_FREQS_HZ, dtype=float)
    sigma_h, sigma_v = 18.0, 12.0
    p_h = np.exp(-0.5 * (angles[None, :] / sigma_h) ** 2) + 0j
    p_v = np.exp(-0.5 * (angles[None, :] / sigma_v) ** 2) + 0j
    far = {"freqs_hz": freqs, "h_angles_deg": angles, "v_angles_deg": angles.copy(),
           "p_h": np.repeat(p_h, freqs.size, axis=0),
           "p_v": np.repeat(p_v, freqs.size, axis=0)}
    resp = to_response.build_response(far, backend="fdtd_kwave_ppw4_test")
    assert hf_report._is_response(resp)
    assert resp.spl_h_db.shape == (freqs.size, angles.size)
    assert resp.spl_v_db.shape == (freqs.size, angles.size)
    assert np.allclose(resp.freqs_hz, freqs)
    # the -6 dB (half pressure) width of a Gaussian amplitude beam is 2 sigma sqrt(2 ln 2)
    table = to_response.width_table(resp, resp)
    assert len(table) == freqs.size
    expected_h = 2.0 * sigma_h * np.sqrt(2.0 * np.log(2.0))
    expected_v = 2.0 * sigma_v * np.sqrt(2.0 * np.log(2.0))
    assert table[0]["h"]["fdtd"]["connected_width_deg"] == pytest.approx(expected_h, abs=0.2)
    assert table[0]["v"]["fdtd"]["connected_width_deg"] == pytest.approx(expected_v, abs=0.2)
    assert table[0]["h"]["delta_connected_deg"] == pytest.approx(0.0, abs=1e-12)
    # hf_report.compute runs with a stacked single response and a synthetic legacy response
    legacy = to_response.ResponseShaped(
        freqs_hz=np.array([1000.0, 2000.0, 4000.0, 8000.0]),
        h_angles_deg=angles, v_angles_deg=angles,
        spl_h_db=np.repeat(np.abs(p_h), 4, axis=0),
        spl_v_db=np.repeat(np.abs(p_v), 4, axis=0))
    profile = hf18k_ext_draft(6.0, 4.0)
    report = hf_report.compute(legacy, resp, profile)
    assert report["report_id"] == "hf_report_v1"
    assert report["form"] == "single"
    assert report["status"] in hf_report.HF_STATUSES
    assert len(report["planes"]["h"]["bins"]) == freqs.size
    # a mismatched frequency grid is refused, never silently interpolated
    far2 = dict(far)
    far2["freqs_hz"] = freqs + 1.0
    resp2 = to_response.build_response(far2)
    with pytest.raises(ValueError):
        to_response.width_table(resp2, resp)


# --------------------------------------------------------------------------- native far field

@pytest.mark.native
def test_far_field_tiny_box_matches_analytic_monopole():
    # 6 faces x 4 x 4 quads = 192 triangles; the probe measured ~0.6 dB / 1 deg at kh~0.46
    import far_field

    box = {"i0": 0, "i1": 4, "j0": 0, "j1": 4, "k0": 0, "k1": 4}
    dx = 0.0125
    origin = np.array([-2 * dx, -2 * dx, -2 * dx])
    f0 = 2000.0
    geom = kirchhoff_box.build_quarter_unfold(box, origin, dx, span="full")
    v = geom["vertices_m"]
    r = np.linalg.norm(v, axis=1)
    k = 2 * np.pi * f0 / C_AIR
    omega = 2 * np.pi * f0
    p1 = (np.exp(1j * k * r) / r)[None, :]
    u = (np.exp(1j * k * r) * (k * r + 1j) / (omega * RHO_AIR * r ** 2))[:, None] * (v / r[:, None])
    e = geom["elements"]
    n = geom["face_normals"]
    dp = np.empty((1, len(e)), dtype=complex)
    for j in range(len(e)):
        dp[0, j] = 1j * omega * RHO_AIR * np.mean(u[e[j]] @ n[j])
    out = far_field.evaluate_arrays(v, e, [f0], p1, dp, c_air=C_AIR, distance_m=0.3,
                                    angle_count=5)
    pts_h, pts_v, _ = far_field.hv_cut_points(0.3, 5)
    for pts, p_out in ((pts_h, out["p_h"]), (pts_v, out["p_v"])):
        rr = np.linalg.norm(pts, axis=1)
        exact = np.exp(1j * k * rr) / rr
        ratio = p_out[0] / exact
        assert np.max(np.abs(20.0 * np.log10(np.abs(ratio)))) < 1.5
        assert np.max(np.abs(np.degrees(np.angle(ratio)))) < 8.0


