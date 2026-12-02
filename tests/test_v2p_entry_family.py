"""`sculpted_rosse_dir_v2p_entry_v1` (per-plane entry wall-angle transformation on a frozen v2p / v2p-throat parent).

Fixture: the tracked v04 throat config (z22/e50/r17.5) built in-test. Checks: neutral bitwise parity,
C2 compact support, realised V wall-angle change ~ knob, protected geometry, guards, tamper refusal,
unchanged parent digests.
"""
import copy
import math
from pathlib import Path

import numpy as np
import pytest
from scipy.interpolate import CubicSpline

from hornlab_search.config import load_brief, load_config
from hornlab_search.design.generators import family_registry
from hornlab_search.design.generators import sculpted_rosse_dir_v2p_family as V
from hornlab_search.design.generators import sculpted_rosse_dir_v2p_entry_family as E
from hornlab_search.design.generators import sculpted_rosse_dir_v2p_throat_family as T
from hornlab_search.design.generators.registry import GeneratorError

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "examples/typologies/v04_hthroat_2026-12-01/v04_hthroat__g_z22_e50_r17p5__hf16_e8.yaml"
BRIEF = ROOT / "examples/briefs/cd_v11_2026-11-20/room_landscape_80x60_700_hf1440_v11cd_home400B_2026-11-30.yaml"
DIGEST_PINS = {"v2p": "880554ca5e61415e", "throat": "de668e4d515ccb2a"}  # pinned 2026-12-01


@pytest.fixture(scope="module")
def parent():
    """Resolve the throat parent spec from config once; return pspec, brief, resolved grid."""
    cfg, brief = load_config(CFG), load_brief(BRIEF)
    # Build the throat spec matching the structure that entry expects
    # Extract v2p parent spec from the config's throat generator
    v2p_parent_spec = copy.deepcopy(cfg.generator["rows"]["parent_spec"])
    # Build the full throat spec
    pspec = {
        "rows": {
            "type": T.KIND,
            "parent_spec": v2p_parent_spec,
            "schema": T.SCHEMA,
            "implementation_sha256": T.implementation_digest(),
            "terms": copy.deepcopy(cfg.generator["rows"]["terms"]),
        },
        "knobs": {"g_dst_h_radius_mm": 17.5},
        "span": "quarter",
        "wall_thickness_mm": 3.0,
        "n_phi": 49,
        "n_s": 96,
        "size_policy": "report_only",
    }
    # Resolve the throat grid
    grid = T.resolve_grid(copy.deepcopy(pspec), brief)
    return pspec, brief, grid


def _block(pspec, h_dangle, v_dangle, z_a=14.0, z_b=180.0, gamma=0.8, apex_margin=20.0):
    """Build an entry block spec."""
    return {
        "rows": {
            "type": E.KIND,
            "parent_spec": copy.deepcopy(pspec),
            "schema": E.SCHEMA,
            "implementation_sha256": E.implementation_digest(),
            "z_a_mm": z_a,
            "z_b_mm": z_b,
            "gamma": gamma,
            "apex_margin_mm": apex_margin,
        },
        "knobs": {"g_qe_dangle_h_deg": h_dangle, "g_qe_dangle_v_deg": v_dangle},
        "span": "quarter",
        "wall_thickness_mm": 3.0,
        "n_phi": 49,
        "n_s": 96,
        "size_policy": "report_only",
    }


def _v_meridian(inner):
    """Extract V meridian (last row) up to lip apex."""
    pk = int(np.argmax(inner[-1, :, 2]))
    row = inner[-1, :pk + 1]
    z = row[:, 2]
    r = np.linalg.norm(row[:, :2], axis=1)
    return z, r


def _v_wall_slope(z, r):
    """Wall angle (degrees) of V meridian from z, r using np.gradient."""
    return np.degrees(np.arctan(np.gradient(r, z)))


def test_parent_digests_unchanged_and_registered():
    """Verify parent digests and check family is registered."""
    assert V.implementation_digest().startswith(DIGEST_PINS["v2p"])
    assert T.implementation_digest().startswith(DIGEST_PINS["throat"])
    assert E in family_registry._added()


def test_neutral_parity_bitwise(parent):
    """Knobs h=0, v=0 -> bitwise equal to parent grid."""
    pspec, brief, g0 = parent
    g = E.resolve_grid(_block(pspec, 0.0, 0.0), brief)
    assert np.array_equal(g["inner_points"], g0["inner_points"]) and np.array_equal(
        g["outer_points"], g0["outer_points"]
    )


def test_v_only_rows_unchanged(parent):
    """V-only (+8 deg): rows with phi<=45 deg unchanged; 45 deg diagonal unchanged."""
    pspec, brief, g0 = parent
    g = E.resolve_grid(_block(pspec, 0.0, 8.0), brief)
    I, I0 = g["inner_points"], g0["inner_points"]
    n_phi = I.shape[0]
    half = n_phi // 2  # 45 deg diagonal
    # Rows with phi < 45 deg unchanged
    for i in range(half):
        assert np.array_equal(I[i], I0[i]), f"Row {i} changed with V-only knob"
    # 45 deg diagonal unchanged
    assert np.array_equal(I[half], I0[half]), "45 deg diagonal changed"


def test_v_only_source_and_mouth(parent):
    """V-only: source ring unchanged, mouth W/H equal to parent within 1e-9."""
    pspec, brief, g0 = parent
    g = E.resolve_grid(_block(pspec, 0.0, 8.0), brief)
    I, I0 = g["inner_points"], g0["inner_points"]
    # Source ring (first column in forward branch)
    assert np.array_equal(I[:, 0], I0[:, 0]), "Source ring changed"
    # Mouth width and height
    for axis in (0, 1):
        assert math.isclose(
            float(I[..., axis].max()), float(I0[..., axis].max()), abs_tol=1e-9
        ), f"Mouth axis {axis} changed"


def test_realised_v_wall_angle_increase(parent):
    """V wall-angle max increase ~8 deg +- 0.3 deg on V meridian in [14, 180] mm."""
    pspec, brief, g0 = parent
    g = E.resolve_grid(_block(pspec, 0.0, 8.0), brief)
    I, I0 = g["inner_points"], g0["inner_points"]

    z0, r0 = _v_meridian(I0)
    z, r = _v_meridian(I)

    # Dense sampling for slope computation
    zz = np.linspace(14.0, 180.0, 2001)
    rr0 = CubicSpline(z0, r0)(zz)
    rr = CubicSpline(z, r)(zz)

    ang0 = np.degrees(np.arctan(np.gradient(rr0, zz)))
    ang = np.degrees(np.arctan(np.gradient(rr, zz)))

    # Angle change over support
    da = ang - ang0
    peak = da.max()

    # Tolerance accounts for sampling discretization
    assert peak == pytest.approx(8.0, abs=0.3), f"Peak V wall-angle increase {peak} not 8 +- 0.3 deg"


def test_v_sign_effect(parent):
    """V knob sign: -6 deg gives smaller V radius at z=60; +6 deg gives larger."""
    pspec, brief, g0 = parent

    g_neg = E.resolve_grid(_block(pspec, 0.0, -6.0), brief)
    g_pos = E.resolve_grid(_block(pspec, 0.0, 6.0), brief)

    z_test = 60.0

    # Extract V radii at z=60
    z0, r0 = _v_meridian(g0["inner_points"])
    z_neg, r_neg = _v_meridian(g_neg["inner_points"])
    z_pos, r_pos = _v_meridian(g_pos["inner_points"])

    r0_60 = float(np.interp(z_test, z0, r0))
    r_neg_60 = float(np.interp(z_test, z_neg, r_neg))
    r_pos_60 = float(np.interp(z_test, z_pos, r_pos))

    assert r_neg_60 < r0_60, f"-6 deg V: r={r_neg_60} not < parent r={r0_60}"
    assert r_pos_60 > r0_60, f"+6 deg V: r={r_pos_60} not > parent r={r0_60}"


def test_c2_smooth_support(parent):
    """C2 compact support: profile ~ 0 within 0.5 mm of z_a and z_b."""
    pspec, brief, g0 = parent

    za, zb, gamma = 14.0, 180.0, 0.8

    # Test profile function at support boundaries
    profile_za_lo = E.profile(za - 0.5, za, zb, gamma)
    profile_za_hi = E.profile(za + 0.5, za, zb, gamma)
    profile_zb_lo = E.profile(zb - 0.5, za, zb, gamma)
    profile_zb_hi = E.profile(zb + 0.5, za, zb, gamma)

    # Outside support
    assert np.all(profile_za_lo < 1e-6), "Profile not ~0 below z_a - 0.5"
    assert np.all(profile_zb_hi < 1e-6), "Profile not ~0 above z_b + 0.5"

    # Near boundaries but inside support
    assert np.all(profile_za_hi > 0), "Profile should be nonzero 0.5 mm above z_a"
    assert np.all(profile_zb_lo > 0), "Profile should be nonzero 0.5 mm below z_b"


def test_guards_raise_errors(parent):
    """Guard conditions raise GeneratorError."""
    pspec, brief, g0 = parent

    # gamma out of range
    with pytest.raises(GeneratorError, match="invalid entry support"):
        E.resolve_grid(_block(pspec, 0.0, 4.0, gamma=0.6), brief)

    # z_a too small
    with pytest.raises(GeneratorError, match="invalid entry support"):
        E.resolve_grid(_block(pspec, 0.0, 4.0, z_a=10.0), brief)

    # z_b beyond V lip apex minus margin
    with pytest.raises(GeneratorError, match="rolled termination"):
        E.resolve_grid(_block(pspec, 0.0, 4.0, z_b=215.0, apex_margin=20.0), brief)

    # H knob with z_a overlapping throat waist (z_a < waist_end + 5)
    with pytest.raises(GeneratorError, match="overlaps the parent"):
        E.resolve_grid(_block(pspec, 4.0, 0.0, z_a=50.0), brief)

    # dangle out of range
    with pytest.raises(GeneratorError, match="dangle out of range"):
        E.resolve_grid(_block(pspec, 25.0, 0.0), brief)

    # missing knob
    b = _block(pspec, 4.0, 4.0)
    del b["knobs"]["g_qe_dangle_h_deg"]
    with pytest.raises(GeneratorError, match="entry requires the exact finite knob set"):
        E.resolve_grid(b, brief)


def test_tamper_refused(parent):
    """Changing schema or implementation_sha256 raises GeneratorError."""
    pspec, brief, g0 = parent

    # Tamper schema
    b = _block(pspec, 4.0, 0.0)
    b["rows"]["schema"] = "x"
    with pytest.raises(GeneratorError, match="digest mismatch"):
        E.resolve_grid(b, brief)

    # Tamper implementation_sha256
    b = _block(pspec, 4.0, 0.0)
    b["rows"]["implementation_sha256"] = "0" * 64
    with pytest.raises(GeneratorError, match="digest mismatch"):
        E.resolve_grid(b, brief)


def test_registry(parent):
    """Entry family appears in family_registry."""
    assert E in family_registry._added()
