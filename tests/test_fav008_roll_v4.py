"""`fav008_roll_v4`: neutral parity with v2 and the explicit 500 mm width admission.

CPU construction only: no mesher, no solver. The primary regression guard is bit equality of
the sampled inner and outer surfaces against `fav008_roll_v2` at the v2 best knobs with every
new control at its neutral value.
"""
from pathlib import Path

import numpy as np
import pytest
import yaml

from hornlab_search.design.generators import family_registry as reg
from hornlab_search.design.generators import grid as grid_mod
from hornlab_search.design.generators import fav008_roll_family as FAV1
from hornlab_search.design.generators import fav008_roll_v2_family as FAV2
from hornlab_search.design.generators import fav008_roll_v3_family as FAV3
from hornlab_search.design.generators import fav008_roll_v4_family as FAV4
from hornlab_search.design.generators.registry import GeneratorError
from hornlab_search.design.space import Bound

ROOT = Path(__file__).resolve().parents[1]
BRIEF = yaml.safe_load((ROOT / "examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml").read_text())
SEED_CFG = ROOT / "examples/typologies/rolled_family_2026-12-12/fav008_roll_v4_neutral.yaml"

# The eight v2 knobs at the stored 500 x 390 roll-study best (roll_v2_500x390_80x60.yaml).
V2_BEST_KNOBS = {
    "g_rho_v_mm": 17.9027966981, "g_join_h_mm": 174.0236923534,
    "g_join_v_mm": 273.4308379914, "g_join_d_mm": 266.3041920265,
    "g_h_entry_frac": 0.4789744031, "g_h_exit_frac": 0.5062656132,
    "g_v_angle_deg": 48.4256087806, "g_v_entry_frac": 0.5316505187,
}
# The v2 frozen constants that v4 exposes as controls.
V2_FROZEN_DEFAULTS = {
    "g_rho_h_mm": 50.0, "g_rect_exponent": 4.5,
    "g_wrap_h_deg": 200.0, "g_wrap_v_deg": 200.0,
    "g_h_angle_deg": 60.0, "g_v_exit_frac": 0.30,
    "g_mouth_w_mm": 500.0, "g_mouth_h_mm": 390.0,
}
FAV008_V1_DIGEST = "9094e3db6404bfa33713273f4ed88a512ed123f047fce262a98a67402b04a668"
FAV008_V2_DIGEST = "3afbe434b30b2cc9b3616fd432c4fd0896bb79b6289b9811cdbb028685f40e5b"
FAV008_V3_DIGEST = "63e62cdc2d1dd8b90495c4cfc1bdb4b4fa5a248c944c84c0898adad99a15a68a"


def _block(family, knobs):
    return {"rows": {"type": family.KIND, "schema": family.SCHEMA,
                     "implementation_sha256": family.implementation_digest()},
            "span": "quarter", "wall_thickness_mm": 3.0, "n_phi": 73, "n_s": 257,
            "size_policy": "report_only", "knobs": dict(knobs)}


def _spec(family):
    return {"name": "grid", "seed_policy": "explicit", "rows": {"type": family.KIND},
            "span": "quarter", "wall_thickness_mm": 3.0, "n_phi": 73, "n_s": 257,
            "size_policy": "report_only"}


def _envelope_width(result):
    c = np.concatenate((result["inner_points"].reshape(-1, 3),
                        result["outer_points"].reshape(-1, 3)))
    return 2.0 * float(c[:, 0].max())


def test_v4_is_registered_and_declares_the_sixteen_bounded_knobs():
    for site in (reg.grid_families(), reg.mesh_build_families(),
                 reg.generated_space_families(), reg.generated_knobs_families()):
        assert "fav008_roll_v4_family" in [m.__name__.rsplit(".", 1)[-1] for m in site]
    assert "fav008_roll_v4_family" not in [m.__name__.rsplit(".", 1)[-1]
                                           for m in reg.bo_surface_families()]
    assert FAV4.KIND != FAV2.KIND and FAV4.SCHEMA != FAV2.SCHEMA
    assert FAV4.is_family_spec({"rows": {"type": FAV4.KIND}})
    assert not FAV4.is_family_spec({"rows": {"type": FAV2.KIND}})
    assert set(FAV4.KNOBS) == set(FAV4.DEFAULTS) == set(V2_BEST_KNOBS) | set(V2_FROZEN_DEFAULTS)
    for knob, (lo, hi) in FAV4.KNOBS.items():
        assert np.isfinite(lo) and np.isfinite(hi) and lo < hi, knob
        assert lo <= FAV4.DEFAULTS[knob] <= hi, knob
    assert FAV4.DEFAULTS == {**V2_BEST_KNOBS, **V2_FROZEN_DEFAULTS}
    # The eight shared knobs keep the v2 box; only the new controls are opened.
    for knob in FAV2.KNOBS:
        assert FAV4.KNOBS[knob] == FAV2.KNOBS[knob], knob
    assert FAV4.WIDTH_MAX_MM == 500.0


def test_v4_digests_leave_v1_v2_v3_unchanged():
    assert FAV1.implementation_digest() == FAV008_V1_DIGEST
    assert FAV2.implementation_digest() == FAV008_V2_DIGEST
    assert FAV3.implementation_digest() == FAV008_V3_DIGEST
    assert len(FAV4.implementation_digest()) == 64
    assert FAV4.implementation_digest() not in (FAV008_V1_DIGEST, FAV008_V2_DIGEST, FAV008_V3_DIGEST)


def test_v4_neutral_geometry_is_bit_identical_to_v2():
    """Primary regression guard: defaults + the eight v2 knobs reproduce v2 exactly."""
    r2 = FAV2.resolve_grid(_block(FAV2, V2_BEST_KNOBS), BRIEF)
    r4 = FAV4.resolve_grid(_block(FAV4, FAV4.DEFAULTS), BRIEF)
    np.testing.assert_array_equal(r4["inner_points"], r2["inner_points"])
    np.testing.assert_array_equal(r4["outer_points"], r2["outer_points"])
    assert r4["meta"]["record_digest"] == r2["meta"]["record_digest"]
    for key in ("throat_radius_mm", "mouth_w_mm", "mouth_h_mm", "x_span_mm",
                "sampled_clearance_mm", "size_policy"):
        assert r4["meta"][key] == r2["meta"][key], key
    # The persisted-recipe (mesh-route) dispatch must agree too.
    block = grid_mod.design_params(_spec(FAV4), FAV4.DEFAULTS, BRIEF)["grid"]
    inner, meta = grid_mod.rows_grid_points(block, block["knobs"], BRIEF)
    np.testing.assert_array_equal(inner, r2["inner_points"])
    assert meta["record_digest"] == r2["meta"]["record_digest"]


def test_v4_width_admission_measures_and_refuses_above_500_mm():
    legal = FAV4.resolve_grid(_block(FAV4, FAV4.DEFAULTS), BRIEF)
    width = _envelope_width(legal)
    assert width == legal["meta"]["mouth_w_mm"]
    assert width <= FAV4.WIDTH_MAX_MM
    assert 495.0 < width <= 500.0
    # 510 mm is inside the declared knob box, so the refusal is geometric, not a box refusal.
    wide = {**FAV4.DEFAULTS, "g_mouth_w_mm": 510.0}
    FAV4.validate_grid_params(_block(FAV4, wide))
    with pytest.raises(GeneratorError, match="width admission"):
        FAV4.resolve_grid(_block(FAV4, wide), BRIEF)
    with pytest.raises(GeneratorError, match="width admission"):
        FAV4.resolve_grid(_block(FAV4, {**FAV4.DEFAULTS, "g_mouth_w_mm": 501.0}), BRIEF)


def test_v4_opened_controls_are_live_and_legal_at_non_neutral_values():
    base = FAV4.resolve_grid(_block(FAV4, FAV4.DEFAULTS), BRIEF)["inner_points"]
    for knob, value in (("g_rho_h_mm", 55.0), ("g_rect_exponent", 5.0),
                        ("g_wrap_h_deg", 190.0), ("g_wrap_v_deg", 190.0),
                        ("g_h_angle_deg", 65.0), ("g_v_exit_frac", 0.25),
                        ("g_mouth_w_mm", 495.0), ("g_mouth_h_mm", 380.0)):
        result = FAV4.resolve_grid(_block(FAV4, {**FAV4.DEFAULTS, knob: value}), BRIEF)
        assert float(np.max(np.abs(result["inner_points"] - base))) > 1e-3, knob
        assert _envelope_width(result) <= FAV4.WIDTH_MAX_MM, knob


def test_v4_refuses_out_of_box_knobs_and_foreign_recipes():
    for knob, value in (("g_rect_exponent", 1.9), ("g_rho_h_mm", 24.9),
                        ("g_mouth_w_mm", 510.1)):
        with pytest.raises(GeneratorError, match="invalid fav008 roll knobs"):
            FAV4.validate_grid_params(_block(FAV4, {**FAV4.DEFAULTS, knob: value}))
    with pytest.raises(GeneratorError, match="invalid fav008 roll recipe"):
        FAV4.validate_grid_params(_block(FAV2, V2_BEST_KNOBS))
    stale = _block(FAV4, FAV4.DEFAULTS)
    stale["rows"]["implementation_sha256"] = FAV008_V2_DIGEST
    with pytest.raises(GeneratorError, match="fav008 roll recipe digest mismatch"):
        FAV4.validate_grid_params(stale)
    bounds = {k: Bound(lo=v, hi=v, search=False) for k, v in FAV4.DEFAULTS.items()}
    assert set(bounds) == set(FAV4.DEFAULTS)
    FAV4.validate_search_config(_spec(FAV4), FAV4.DEFAULTS, bounds, BRIEF)


def test_the_neutral_seed_file_pins_the_declared_defaults():
    cfg = yaml.safe_load(SEED_CFG.read_text(encoding="utf-8"))
    assert cfg["generator"]["rows"]["type"] == FAV4.KIND
    assert cfg["seed_params"] == FAV4.DEFAULTS
    assert set(cfg["bounds"]) == set(FAV4.KNOBS)
    for knob, bound in cfg["bounds"].items():
        assert bound["lo"] == bound["hi"] == FAV4.DEFAULTS[knob], knob
        assert bound["search"] is False, knob
