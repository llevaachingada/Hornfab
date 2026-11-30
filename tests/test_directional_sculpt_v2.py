"""directional-sculpt-v2 kernel: corrected slot, angular laws, BLD parity, driver match, independence (CPU)."""
import math

import numpy as np
import pytest

from hornlab_search.design.generators import _directional_sculpt_v2 as K

BLD = {"R": 130.0, "a": 39.5, "a0": {"value": 8.0, "pinch": {"amp": 35.0, "pow": 4.0, "axis": "v"}},
       "k": 3.0, "q": 4.5, "r": 0.25, "m": 0.82, "b": 0.29}
RX = {"R": {"superellipse": {"a": 186.9, "b": 125.8, "n": 3.0}}, "a": {"anchors": [30.0, 28.5, 26.0, 22.0, 20.0]},
      "a0": {"value": 8.0}, "k": 1.5, "q": 3.0, "r": 0.25, "m": 0.9, "b": 0.2}


def _spec(**kw):
    s = {"laws": RX, "n_phi": 9, "n_core": 60, "n_ret": 16, "join_deg": 72.0,
         "entry": {"length_mm": 8.0, "angle_deg": 2.0}, "front_plane": 204.0,
         "return": {"rho_mm": 30.0, "end_deg": 200.0, "blend_mm": 12.0}}
    s.update(kw)
    return s


# ----------------------------------------------------------------------------- corrected slot (the v1 defect)
def test_slot_map_v2_is_identity_at_zero_and_converges_as_depth_vanishes():
    z = np.linspace(0.0, 80.0, 4001)
    assert np.array_equal(K.slot_map_v2(z, 0.0, 60.0), z)
    errs = [float(np.max(np.abs(K.slot_map_v2(z, d, 60.0) - z))) for d in (0.1, 1e-3, 1e-6, 1e-9, 1e-12)]
    assert errs[0] < 0.25                                   # 0.1 mm hold moves the wall coordinate < 0.25 mm
    assert all(b <= a + 1e-15 for a, b in zip(errs, errs[1:]))
    assert errs[-2] < 2e-9                                  # 1e-9 mm (the snap boundary) still converges in value
    assert errs[-1] == 0.0                                  # below 1e-9 mm the depth snaps to exactly 0


@pytest.mark.parametrize("D", [0.1, 2.0, 10.0, 25.0])
def test_slot_map_v2_monotone_held_recovered_and_c1(D):
    R = 60.0
    z = np.linspace(0.0, 90.0, 90001)
    m = K.slot_map_v2(z, D, R)
    assert np.all(np.diff(m) >= -1e-12)
    assert np.all(m[z <= D] == 0.0)
    assert np.allclose(m[z >= R], z[z >= R])
    dm = np.gradient(m, z)
    a = min(D, 0.5 * (R - D))                               # onset ramp length (k = 1)
    dz = z[1] - z[0]
    # C1: the slope only changes at the ramp's finite rate (max S' = 1.875 / a), never by a jump
    assert np.max(np.abs(np.diff(dm))) < 2.0 * 1.875 * dz / a + 1e-3
    assert np.all(dm > -1e-9)


def test_canonical_depth_snaps_float_noise_from_cos_half_pi():
    noise = 10.0 * abs(math.cos(math.pi / 2)) ** 4         # 1.4e-64: the v1 defect's V-row depth
    assert K.canonical_depth(noise) == 0.0


def test_h_only_slot_leaves_the_v_row_bit_identical():
    base, _, _, _ = K.build_rows(_spec(), 18.0)
    slot, _, _, _ = K.build_rows(_spec(slot={"depth_h_mm": 15.0, "recover_mm": 60.0, "pow": 2.0}), 18.0)
    assert np.array_equal(base[-1][0], slot[-1][0]) and np.array_equal(base[-1][1], slot[-1][1])
    assert not np.array_equal(base[0][1], slot[0][1])


# ----------------------------------------------------------------------------- angular laws
def test_anchor_law_interpolates_exactly_and_is_mirror_symmetric():
    spec = {"anchors": [30.0, 29.0, 31.0, 22.0, 20.0]}
    psi = np.radians(K.ANCHORS_DEG)
    assert np.allclose(K.angular_law(spec, psi), spec["anchors"])
    h = 1e-5
    for p0 in (0.0, math.pi / 2):
        d = (K.angular_law(spec, np.array([p0 + h])) - K.angular_law(spec, np.array([p0 - h])))[0] / (2 * h)
        assert abs(d) < 1e-6


def test_mirrored_lobe_has_zero_slope_on_both_symmetry_planes():
    spec = {"value": 30.0, "lobes": [{"psi_deg": 20.0, "amp": -2.5, "width_deg": 5.0}]}
    h = 1e-5
    for p0 in (0.0, math.pi / 2):
        d = (K.angular_law(spec, np.array([p0 + h])) - K.angular_law(spec, np.array([p0 - h])))[0] / (2 * h)
        assert abs(d) < 1e-6


def test_changing_the_diagonal_anchor_leaves_h_and_v_rows_untouched():
    a, _, _, _ = K.build_rows(_spec(), 18.0)
    laws = dict(RX, a={"anchors": [30.0, 28.5, 29.0, 22.0, 20.0]})
    b, _, _, _ = K.build_rows(_spec(laws=laws), 18.0)
    assert np.allclose(a[0][1], b[0][1]) and np.allclose(a[-1][1], b[-1][1])
    mid = len(a[4][1]) // 2
    assert abs(b[4][1][mid] - a[4][1][mid]) > 1.0          # the 45 deg row moves > 1 mm at mid-core


# ----------------------------------------------------------------------------- BLD reference parity
def test_native_bld_recipe_matches_the_local_cad_table():
    """CAD sections (ST260-BLD STEP/STL audit, docs/evidence/throat_sculpting_2026-11-25): rV 4.80 mm at z 25.5,
    rH 22.25 mm at z 25.5, rV 11.98 / rH 40.23 at z 50 (V constricted in native orientation)."""
    out = {}
    for psi in (0.0, 90.0):
        p = K.row_params(BLD, math.radians(psi), 12.7)
        t, z, r = K._rosse_dense(p)
        f = int(np.argmax(z))
        out[psi] = (z[: f + 1], r[: f + 1])
    rv = lambda zz: float(np.interp(zz, *out[90.0]))
    rh = lambda zz: float(np.interp(zz, *out[0.0]))
    assert abs(rv(25.5) - 4.80) < 0.5 and abs(rh(25.5) - 22.25) < 0.5
    assert abs(rv(50.0) - 11.98) < 0.5 and abs(rh(50.0) - 40.23) < 0.5
    zv, rvv = out[90.0]
    assert 22.0 < zv[int(np.argmin(rvv))] < 30.0 and float(rvv.min()) / 12.7 < 0.40


# ----------------------------------------------------------------------------- driver match / pinch / return
def test_driver_match_keeps_the_source_circle_and_tangent_and_the_downstream_waist():
    laws = dict(RX, a0={"value": 8.0, "pinch": {"amp": 25.0, "pow": 4.0, "axis": "h"}})
    rows, psis, info, _ = K.build_rows(_spec(laws=laws), 18.0)
    for x, y in rows:
        assert y[0] == pytest.approx(18.0, abs=1e-9) and x[0] == 0.0
    z, r = info[0]["dense_forward"]
    ang = math.degrees(math.atan2(r[1] - r[0], z[1] - z[0]))
    assert ang == pytest.approx(2.0, abs=0.2)
    assert float(np.min(r)) < 0.85 * 18.0                   # the true H contraction survives the match


def test_pinch_amplitude_changes_the_actual_minimum_radius():
    mins = []
    for amp in (0.0, 12.0, 20.0):
        laws = dict(RX, a0={"value": 8.0, "pinch": {"amp": amp, "pow": 4.0, "axis": "h"}})
        _, _, info, _ = K.build_rows(_spec(laws=laws), 18.0)
        mins.append(min(float(np.min(i["dense_forward"][1])) for i in info))
    assert mins[0] > mins[1] > mins[2]


def test_return_change_leaves_the_forward_core_identical():
    a, _, ia, _ = K.build_rows(_spec(), 18.0)
    b, _, ib, _ = K.build_rows(_spec(**{"return": {"rho_mm": 42.0, "end_deg": 215.0, "blend_mm": 14.0}}), 18.0)
    n_core = 60
    for (xa, ya), (xb, yb) in zip(a, b):
        assert np.array_equal(xa[: n_core + 1], xb[: n_core + 1]) and np.array_equal(ya[: n_core + 1], yb[: n_core + 1])
    assert not np.allclose(a[0][1][-1], b[0][1][-1])


def test_build_is_deterministic():
    a, _, _, _ = K.build_rows(_spec(), 18.0)
    b, _, _, _ = K.build_rows(_spec(), 18.0)
    assert all(np.array_equal(xa, xb) and np.array_equal(ya, yb) for (xa, ya), (xb, yb) in zip(a, b))
