"""`sculpted_rosse_dir_v2p_midbody_v1` (H mid-body wall-angle mode on a frozen v2p / v2p-throat parent).

Fixture: the tracked v04 example config + the frozen z22/e50/r17.5 H throat waist (the 2026-12-01 finalist recipe), built
in-test (no gitignored runs/). Checks: neutral bitwise parity, C2 compact support, realised H wall-angle change ~ knob,
protected throat / diagonal / V / return / mouth, guards, tamper refusal, unchanged parent digests.
"""
import copy
import math
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.config import load_brief, load_config
from hornlab_search.design.generators import family_registry
from hornlab_search.design.generators import sculpted_rosse_dir_v2p_family as V
from hornlab_search.design.generators import sculpted_rosse_dir_v2p_midbody_family as M
from hornlab_search.design.generators import sculpted_rosse_dir_v2p_throat_family as T
from hornlab_search.design.generators.registry import GeneratorError

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "examples/typologies/directivity_rosse_v2_2026-11-30/home400B_w08/rd2c_B_v04.yaml"
BRIEF = ROOT / "examples/briefs/cd_v11_2026-11-20/room_landscape_80x60_700_hf1440_v11cd_home400B_2026-11-30.yaml"
WAIST = {"h_waist": {"knots_mm": [14.0, 22.0, 50.0], "radius_mm": 17.5, "curvature_per_mm": 0.008, "end_offset_mm": 0.0}}
DIGEST_PINS = {"v2p": "880554ca5e61415e", "throat": "de668e4d515ccb2a"}  # pinned 2026-12-01


@pytest.fixture(scope="module")
def parent():
    cfg, brief = load_config(CFG), load_brief(BRIEF)
    v2p = V.design_params(copy.deepcopy(cfg.generator), dict(cfg.seed_params), brief)["grid"]
    spec = {"name": "grid", "seed_policy": "explicit", "n_phi": 49, "n_s": 96, "span": "quarter",
            "size_policy": "report_only", "wall_thickness_mm": 3.0,
            "rows": {"type": T.KIND, "parent_spec": v2p, "terms": copy.deepcopy(WAIST)}}
    pspec = T.design_params(spec, {"g_dst_h_radius_mm": 17.5}, brief)["grid"]
    return pspec, brief, T.resolve_grid(copy.deepcopy(pspec), brief), v2p


def _block(pspec, d, c=90.0, s=60.0):
    return {"rows": {"type": M.KIND, "parent_spec": copy.deepcopy(pspec), "schema": M.SCHEMA,
                     "implementation_sha256": M.implementation_digest()},
            "knobs": {"g_mb_dangle_deg": d, "g_mb_center_mm": c, "g_mb_span_mm": s},
            "span": "quarter", "wall_thickness_mm": 3.0, "n_phi": 49, "n_s": 96, "size_policy": "report_only"}


def _h_wall(inner):
    pk = int(np.argmax(inner[0, :, 2]))
    z, r = inner[0, :pk, 2], np.linalg.norm(inner[0, :pk, :2], axis=1)
    return z, np.degrees(np.arctan2(np.gradient(r), np.gradient(z)))


def test_parent_digests_unchanged_and_registered():
    assert V.implementation_digest().startswith(DIGEST_PINS["v2p"])
    assert T.implementation_digest().startswith(DIGEST_PINS["throat"])
    assert M in family_registry._added()


def test_bump_is_c2_compact():
    t = np.array([-1.0, 1.0, -1.2, 1.2])
    assert np.all(M.bump(t) == 0.0)
    h = 1e-4
    for t0 in (-1.0, 1.0):
        d1 = (M.bump(np.array([t0 + h]))[0] - M.bump(np.array([t0 - h]))[0]) / (2 * h)
        assert abs(d1) < 1e-6
    assert M.azimuth_weight(np.array([np.pi / 4, np.pi / 3, np.pi / 2])).tolist() == [0.0, 0.0, 0.0]
    assert M.azimuth_weight(np.array([0.0]))[0] == 1.0


def test_neutral_parity_bitwise(parent):
    pspec, brief, g0, _ = parent
    g = M.resolve_grid(_block(pspec, 0.0), brief)
    assert np.array_equal(g["inner_points"], g0["inner_points"]) and np.array_equal(g["outer_points"], g0["outer_points"])


@pytest.mark.parametrize("d", [4.0, -4.0, 8.0, -8.0])
def test_realised_wall_angle_and_protection(parent, d):
    pspec, brief, g0, _ = parent
    g = M.resolve_grid(_block(pspec, d), brief)
    I, I0 = g["inner_points"], g0["inner_points"]
    half = I.shape[0] // 2
    assert np.array_equal(I[half:], I0[half:])                 # diagonal..V bit-exact
    assert np.array_equal(I[:, 0], I0[:, 0])                   # source ring
    for axis in (0, 1):                                        # mouth width / height
        assert math.isclose(I[..., axis].max(), I0[..., axis].max(), abs_tol=1e-9)
    z0, a0 = _h_wall(I0)
    z, a = _h_wall(I)
    da = np.interp(z0, z, a) - a0
    peak = da.max() if d > 0 else -da.min()
    assert peak == pytest.approx(abs(d), rel=0.35)             # realised peak ~ knob (discrete sampling)
    outside = (z0 < 55.0) | (z0 > 125.0)
    assert np.allclose(da[outside], 0.0, atol=1e-9)            # throat waist and lip untouched


def test_guards(parent):
    pspec, brief, _, _ = parent
    with pytest.raises(GeneratorError, match="throat overlay"):
        M.resolve_grid(_block(pspec, 4.0, c=80.0, s=60.0), brief)
    with pytest.raises(GeneratorError, match="rolled termination"):
        M.resolve_grid(_block(pspec, 4.0, c=110.0, s=60.0), brief)
    with pytest.raises(GeneratorError):
        M.resolve_grid(_block(pspec, 20.0), brief)


@pytest.mark.parametrize("field,value", [("schema", "x"), ("implementation_sha256", "0" * 64)])
def test_tamper_refused(parent, field, value):
    pspec, brief, _, _ = parent
    b = _block(pspec, 4.0)
    b["rows"][field] = value
    with pytest.raises(GeneratorError):
        M.resolve_grid(b, brief)


def test_plain_v2p_parent_also_accepted(parent):
    _, brief, _, v2p = parent
    g0 = V.resolve_grid(copy.deepcopy(v2p), brief)
    g = M.resolve_grid(_block(v2p, 0.0), brief)
    assert np.array_equal(g["inner_points"], g0["inner_points"])


def test_apex_margin_field(parent):
    pspec, brief, g0, _ = parent
    b = _block(pspec, -8.0, c=105.0, s=50.0)
    with pytest.raises(GeneratorError, match="rolled termination"):      # default 20 mm refuses the late window
        M.resolve_grid(b, brief)
    b["rows"]["apex_margin_mm"] = 15.0                                   # recorded owner-approved B window
    g = M.resolve_grid(b, brief)
    I, I0 = g["inner_points"], g0["inner_points"]
    pk = int(np.argmax(I0[0, :, 2]))
    assert np.array_equal(I[:, pk - 1:], I0[:, pk - 1:]) or np.array_equal(I[0, pk - 1:], I0[0, pk - 1:])
    assert I[0, pk, 2] == I0[0, pk, 2]                                    # lip apex unchanged
    for bad in (5.0, 50.0, True):
        b["rows"]["apex_margin_mm"] = bad
        with pytest.raises(GeneratorError, match="apex_margin_mm"):
            M.resolve_grid(b, brief)
