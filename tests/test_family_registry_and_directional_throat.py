"""Family registry move, rows_bb_v1 replay allow-list, and the directional_throat_v1 family (owner decision
2026-11-29 "registry + replay allow-list"). CPU only; tests that need local runs/ artifacts skip without them."""
import json
from pathlib import Path

import numpy as np
import pytest
import yaml

from hornlab_search.design.generators import family_registry as reg
from hornlab_search.design.generators import cd_backbone_rows_family as R
from hornlab_search.design.generators import directional_throat_family as F
from hornlab_search.design.generators import _directional_throat_v1 as K
from hornlab_search.design.generators import fav008_roll_family as FAV1
from hornlab_search.design.generators import fav008_roll_v2_family as FAV2
from hornlab_search.design.generators import fav008_roll_v3_family as FAV3
from hornlab_search.design.generators import grid as grid_mod
from hornlab_search.design.generators.registry import GeneratorError
from hornlab_search.design.space import Bound

ROOT = Path(__file__).resolve().parents[1]
E6 = ROOT / "runs/directional_sculpt_v3_2026-11-28_r2/E6_replay"
HR = ROOT / "runs/directional_sculpt_photo_throat_2026-11-28/V_channel_H_round"
BRIEF = yaml.safe_load((ROOT / "examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml").read_text())
PRE = ["rolled_family", "rolled_cd_family", "cd_backbone_family", "cd_backbone_rows_family", "rim_beak_family",
       "rolled_terminal_family", "klangfilm_lame_family", "klangfilm_lame_hv_family", "klangfilm_lame_hv_core_family",
       "lecleach_swept_hv", "sculpted_rosse_family"]


def _names(t):
    return [m.__name__.rsplit(".", 1)[-1] for m in t]


def test_registry_preserves_each_sites_historical_list_and_appends_new_families():
    g = _names(reg.grid_families())
    assert g == PRE[:6] + ["rolled_terminal_family"] + PRE[6:] + ["record_body", "directional_throat_family",
                                                                   "sculpted_rosse_throat_family",
                                                                   "directional_throat_v2_family", "fav008_roll_family", "directional_throat_v3_family", "directional_throat_v4_family", "directional_throat_v5_family", "directional_parent_family", "directional_throat_v5g_family", "sculpted_rosse_dir_v2_family", "sculpted_rosse_dir_v2f_family", "sculpted_rosse_dir_v2p_family", "sculpted_rosse_dir_v2p_throat_family", "sculpted_rosse_dir_v2p_midbody_family", "sculpted_rosse_dir_v2p_entry_family", "directional_throat_v5gd_family", "directional_parent_v4_family", "fav008_roll_v2_family", "fav008_roll_v3_family", "sculpted_rosse_dir_v2p_wall_family", "keele_sweep_family", "rolled_family_rect_v2", "rolled_family_section_v3", "rolled_family_rect_pinch_v1", "fav008_roll_v4_family", "record_handles_family", "record_handles_lip_family", "record_handles_corner_family"]
    assert _names(reg.mesh_build_families()) == PRE + ["record_body", "directional_throat_family",
                                                       "sculpted_rosse_throat_family", "directional_throat_v2_family", "fav008_roll_family", "directional_throat_v3_family", "directional_throat_v4_family", "directional_throat_v5_family", "directional_parent_family", "directional_throat_v5g_family", "sculpted_rosse_dir_v2_family", "sculpted_rosse_dir_v2f_family", "sculpted_rosse_dir_v2p_family", "sculpted_rosse_dir_v2p_throat_family", "sculpted_rosse_dir_v2p_midbody_family", "sculpted_rosse_dir_v2p_entry_family", "directional_throat_v5gd_family", "directional_parent_v4_family", "fav008_roll_v2_family", "fav008_roll_v3_family", "sculpted_rosse_dir_v2p_wall_family", "keele_sweep_family", "rolled_family_rect_v2", "rolled_family_section_v3", "rolled_family_rect_pinch_v1", "fav008_roll_v4_family", "record_handles_family", "record_handles_lip_family", "record_handles_corner_family"]
    assert _names(reg.generated_space_families()) == PRE + ["crowe_hv_area_aspect_v1", "record_body",
                                                             "directional_throat_family", "sculpted_rosse_throat_family",
                                                             "directional_throat_v2_family", "fav008_roll_family", "directional_throat_v3_family", "directional_throat_v4_family", "directional_throat_v5_family", "directional_parent_family", "directional_throat_v5g_family", "sculpted_rosse_dir_v2_family", "sculpted_rosse_dir_v2f_family", "sculpted_rosse_dir_v2p_family", "sculpted_rosse_dir_v2p_throat_family", "sculpted_rosse_dir_v2p_midbody_family", "sculpted_rosse_dir_v2p_entry_family", "directional_throat_v5gd_family", "directional_parent_v4_family", "fav008_roll_v2_family", "fav008_roll_v3_family", "sculpted_rosse_dir_v2p_wall_family", "keele_sweep_family", "rolled_family_rect_v2", "rolled_family_section_v3", "rolled_family_rect_pinch_v1", "fav008_roll_v4_family", "record_handles_family", "record_handles_lip_family", "record_handles_corner_family"]
    assert _names(reg.generated_knobs_families()) == PRE + ["directional_throat_family", "sculpted_rosse_throat_family",
                                                            "directional_throat_v2_family", "fav008_roll_family", "directional_throat_v3_family", "directional_throat_v4_family", "directional_throat_v5_family", "directional_parent_family", "directional_throat_v5g_family", "sculpted_rosse_dir_v2_family", "sculpted_rosse_dir_v2f_family", "sculpted_rosse_dir_v2p_family", "sculpted_rosse_dir_v2p_throat_family", "sculpted_rosse_dir_v2p_midbody_family", "sculpted_rosse_dir_v2p_entry_family", "directional_throat_v5gd_family", "directional_parent_v4_family", "fav008_roll_v2_family", "fav008_roll_v3_family", "sculpted_rosse_dir_v2p_wall_family", "keele_sweep_family", "rolled_family_rect_v2", "rolled_family_section_v3", "rolled_family_rect_pinch_v1", "fav008_roll_v4_family", "record_handles_family", "record_handles_lip_family", "record_handles_corner_family"]


def test_no_inline_family_tuple_left_at_dispatch_sites():
    for rel in ("hornlab_search/design/generators/grid.py", "hornlab_search/mesh/build.py",
                "hornlab_search/design/generated.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "rolled_terminal_family, klangfilm_lame_family" not in text, rel


def test_rows_bb_allowlist_entries_are_parity_backed():
    data = json.loads(R._REPLAY_ALLOWLIST.read_text())
    acc = R.accepted_digests()
    assert R.implementation_digest() in acc
    for digest, entry in data["accepted"].items():
        assert entry["parity"] == "all_meshes_identical" and entry["n_identical"] >= 1
        assert (ROOT / entry["evidence"]).exists()
        assert digest in acc


def test_rows_bb_refuses_unlisted_digest():
    assert "0" * 64 not in R.accepted_digests()


def _spec(terms):
    e6 = json.loads((E6 / "case.json").read_text())
    return {"span": "quarter", "wall_thickness_mm": 3.0,
            "rows": {"type": F.KIND, "parent_spec": e6["resolved_spec"], "terms": terms, "parent_id": "E6_replay"}}


@pytest.mark.skipif(not (HR / "rows.npz").exists(), reason="local E6 / photo banks absent")
def test_family_reproduces_e6_and_photo_rows_bit_for_bit():
    null = {k: None for k in K.KINDS}
    inner, outer, _ = F.build({**_spec(null), "knobs": {}}, BRIEF)
    with np.load(E6 / "rows.npz") as s:
        np.testing.assert_array_equal(inner, s["inner"])
        np.testing.assert_array_equal(outer, s["outer"])
    inner, outer, _ = F.build({**_spec(K.merge_terms(None, {})), "knobs": {}}, BRIEF)
    with np.load(HR / "rows.npz") as s:
        np.testing.assert_array_equal(inner, s["inner"])


@pytest.mark.skipif(not (E6 / "case.json").exists(), reason="local E6 bank absent")
def test_knobs_map_refuse_dormant_and_dispatch_through_grid():
    from hornlab_search.design.generators import grid
    terms = K.merge_terms(None, {"v_channel": None})
    spec = _spec(terms)
    t = F.terms_for(spec, {"g_dst_h_radius_mm": 11.0, "g_dst_h_waist_z_mm": 36.0})
    assert t["h_waist"]["radius_mm"] == 11.0 and t["h_waist"]["knots_mm"] == [8.0, 36.0, 72.0]
    with pytest.raises(GeneratorError, match="dormant"):
        F.terms_for(spec, {"g_dst_v_lift_mm": 0.8})
    with pytest.raises(GeneratorError, match="unknown"):
        F.terms_for(spec, {"g_dst_nope": 1.0})
    gen = {"name": "grid", **spec}
    block = grid.design_params(gen, {"g_dst_h_radius_mm": 11.0}, BRIEF)["grid"]
    assert block["rows"]["implementation_sha256"] == F.implementation_digest()
    inner, meta = grid.rows_grid_points(block, block["knobs"], BRIEF)
    assert meta["schema"] == F.SCHEMA and abs(meta["neck"]["r_h_min_mm"] - 11.0) < 1e-4  # dense-sampled minimum


@pytest.mark.skipif(not (E6 / "case.json").exists(), reason="local E6 bank absent")
def test_driver_mismatch_is_refused():
    bad = {**BRIEF, "driver": {"exit_radius_mm": 12.7, "exit_angle_deg": 2.0}}
    with pytest.raises(GeneratorError, match="driver"):
        F.build({**_spec({k: None for k in K.KINDS}), "knobs": {}}, bad)


# --- fav008 roll v2: versioned extension of the experimental v1 adapter (2026-12-02) ----------
# v2 reuses the unchanged _fav008_roll_v1 kernel and mirrors v1's recipe/bound validation; only
# the three entry/exit fraction caps are widened (0.62 / 0.62 / 0.55). No mesh, no solver.
FAV008_BEST_KNOBS = {
    "g_rho_v_mm": 19.7619529455, "g_join_h_mm": 178.6145095724,
    "g_join_v_mm": 268.2395920532, "g_join_d_mm": 249.0934778597,
    "g_h_entry_frac": 0.3933941811, "g_h_exit_frac": 0.4073132532,
    "g_v_angle_deg": 49.0858925875, "g_v_entry_frac": 0.3738810111,
}
FAV008_V1_DIGEST = "9094e3db6404bfa33713273f4ed88a512ed123f047fce262a98a67402b04a668"
FAV008_V2_DIGEST = "3afbe434b30b2cc9b3616fd432c4fd0896bb79b6289b9811cdbb028685f40e5b"


def _fav008_spec(family):
    return {"name": "grid", "seed_policy": "explicit", "rows": {"type": family.KIND},
            "span": "quarter", "wall_thickness_mm": 3.0, "n_phi": 73, "n_s": 257,
            "size_policy": "report_only"}


def _fav008_block(family, knobs):
    return {"rows": {"type": family.KIND, "schema": family.SCHEMA,
                     "implementation_sha256": family.implementation_digest()},
            "span": "quarter", "wall_thickness_mm": 3.0, "n_phi": 73, "n_s": 257,
            "size_policy": "report_only", "knobs": dict(knobs)}


def test_fav008_roll_v2_is_registered_and_widens_only_the_three_entry_exit_caps():
    for site in (reg.grid_families(), reg.mesh_build_families(),
                 reg.generated_space_families(), reg.generated_knobs_families()):
        assert "fav008_roll_v2_family" in _names(site)
    # BO closed-surface capability is a separate opt-in: the roll adapters have no BO claim.
    assert "fav008_roll_v2_family" not in _names(reg.bo_surface_families())
    assert FAV2.KIND != FAV1.KIND and FAV2.SCHEMA != FAV1.SCHEMA
    assert FAV2.is_family_spec({"rows": {"type": FAV2.KIND}})
    assert not FAV2.is_family_spec({"rows": {"type": FAV1.KIND}})
    assert not FAV1.is_family_spec({"rows": {"type": FAV2.KIND}})
    widened = {"g_h_entry_frac": 0.62, "g_h_exit_frac": 0.62, "g_v_entry_frac": 0.55}
    assert set(FAV2.KNOBS) == set(FAV1.KNOBS) == set(FAV008_BEST_KNOBS)
    for knob, (lo, hi) in FAV2.KNOBS.items():
        assert lo == FAV1.KNOBS[knob][0], knob
        assert hi == widened.get(knob, FAV1.KNOBS[knob][1]), knob


def test_fav008_roll_v2_geometry_is_bit_identical_to_v1_at_shared_knobs():
    """Parity proof through the v1 construction path (grid dispatch -> family.resolve_grid)."""
    blocks = {family: grid_mod.design_params(_fav008_spec(family), FAV008_BEST_KNOBS, BRIEF)["grid"]
              for family in (FAV1, FAV2)}
    assert blocks[FAV1]["knobs"] == blocks[FAV2]["knobs"]
    assert blocks[FAV1]["rows"]["implementation_sha256"] == FAV1.implementation_digest()
    assert blocks[FAV2]["rows"]["implementation_sha256"] == FAV2.implementation_digest()
    assert blocks[FAV1]["rows"]["implementation_sha256"] != blocks[FAV2]["rows"]["implementation_sha256"]
    r1 = FAV1.resolve_grid(blocks[FAV1], BRIEF)
    r2 = FAV2.resolve_grid(blocks[FAV2], BRIEF)
    assert r1["meta"]["record_digest"] == r2["meta"]["record_digest"]
    np.testing.assert_array_equal(r1["inner_points"], r2["inner_points"])
    np.testing.assert_array_equal(r1["outer_points"], r2["outer_points"])
    for key in ("throat_radius_mm", "mouth_w_mm", "mouth_h_mm", "x_span_mm",
                "sampled_clearance_mm", "size_policy"):
        assert r1["meta"][key] == r2["meta"][key], key
    # Same record digest through the persisted-recipe (mesh-route) dispatch the mesher uses.
    _, meta = grid_mod.rows_grid_points(blocks[FAV2], blocks[FAV2]["knobs"], BRIEF)
    assert meta["record_digest"] == r1["meta"]["record_digest"]


def test_fav008_roll_v2_refuses_above_the_widened_cap_and_v1_keeps_its_own():
    with pytest.raises(GeneratorError, match="invalid fav008 roll knobs"):
        FAV2.validate_grid_params(_fav008_block(FAV2, {**FAV008_BEST_KNOBS, "g_h_entry_frac": 0.63}))
    with pytest.raises(GeneratorError, match="invalid fav008 roll knobs"):
        FAV1.validate_grid_params(_fav008_block(FAV1, {**FAV008_BEST_KNOBS, "g_h_entry_frac": 0.45}))
    wide = {k: Bound(lo=lo, hi=hi) for k, (lo, hi) in FAV2.KNOBS.items()}
    wide["g_h_entry_frac"] = Bound(lo=0.15, hi=0.63)
    with pytest.raises(GeneratorError, match="invalid bound g_h_entry_frac"):
        FAV2.validate_search_config(_fav008_spec(FAV2), FAV008_BEST_KNOBS, wide, BRIEF)
    v1 = {k: Bound(lo=lo, hi=hi) for k, (lo, hi) in FAV1.KNOBS.items()}
    v1["g_h_entry_frac"] = Bound(lo=0.15, hi=0.45)
    with pytest.raises(GeneratorError, match="invalid bound g_h_entry_frac"):
        FAV1.validate_search_config(_fav008_spec(FAV1), FAV008_BEST_KNOBS, v1, BRIEF)
    # version isolation: v2 never accepts a v1 recipe or a v2 recipe carrying v1's identity.
    with pytest.raises(GeneratorError, match="invalid fav008 roll recipe"):
        FAV2.validate_grid_params(_fav008_block(FAV1, FAV008_BEST_KNOBS))
    stale = _fav008_block(FAV2, FAV008_BEST_KNOBS)
    stale["rows"]["implementation_sha256"] = FAV008_V1_DIGEST
    with pytest.raises(GeneratorError, match="fav008 roll recipe digest mismatch"):
        FAV2.validate_grid_params(stale)


def test_fav008_roll_v1_implementation_digest_pin_unchanged():
    assert FAV1.implementation_digest() == FAV008_V1_DIGEST
    assert FAV2.implementation_digest() == FAV008_V2_DIGEST
    assert len(FAV3.implementation_digest()) == 64
    assert FAV3.implementation_digest() not in (FAV008_V1_DIGEST, FAV008_V2_DIGEST)


# --- fav008 roll v3: low-side extension of the v2 box (2026-12-03) -----------------------------
# Same unchanged kernel and the same digest input set as v2; exactly two floors move
# (g_rho_v_mm 12 -> 6, g_join_h_mm 165 -> 150). CPU construction only: no mesh, no solver.
def test_fav008_roll_v3_is_registered_and_lowers_only_two_box_floors():
    for site in (reg.grid_families(), reg.mesh_build_families(),
                 reg.generated_space_families(), reg.generated_knobs_families()):
        assert "fav008_roll_v3_family" in _names(site)
    assert "fav008_roll_v3_family" not in _names(reg.bo_surface_families())
    assert len({FAV1.KIND, FAV2.KIND, FAV3.KIND}) == 3
    assert len({FAV1.SCHEMA, FAV2.SCHEMA, FAV3.SCHEMA}) == 3
    assert FAV3.is_family_spec({"rows": {"type": FAV3.KIND}})
    assert not FAV3.is_family_spec({"rows": {"type": FAV2.KIND}})
    assert not FAV2.is_family_spec({"rows": {"type": FAV3.KIND}})
    lowered = {"g_rho_v_mm": 6.0, "g_join_h_mm": 150.0}
    assert set(FAV3.KNOBS) == set(FAV2.KNOBS) == set(FAV008_BEST_KNOBS)
    for knob, (lo, hi) in FAV3.KNOBS.items():
        assert hi == FAV2.KNOBS[knob][1], knob
        assert lo == lowered.get(knob, FAV2.KNOBS[knob][0]), knob
        assert lo <= FAV2.KNOBS[knob][0], knob
    assert {k for k in FAV3.KNOBS if FAV3.KNOBS[k][0] != FAV2.KNOBS[k][0]} == set(lowered)


def test_fav008_roll_v3_geometry_is_bit_identical_to_v2_at_shared_knobs():
    blocks = {family: grid_mod.design_params(_fav008_spec(family), FAV008_BEST_KNOBS, BRIEF)["grid"]
              for family in (FAV2, FAV3)}
    assert blocks[FAV2]["rows"]["implementation_sha256"] != blocks[FAV3]["rows"]["implementation_sha256"]
    r2 = FAV2.resolve_grid(blocks[FAV2], BRIEF)
    r3 = FAV3.resolve_grid(blocks[FAV3], BRIEF)
    assert r2["meta"]["record_digest"] == r3["meta"]["record_digest"]
    np.testing.assert_array_equal(r2["inner_points"], r3["inner_points"])
    np.testing.assert_array_equal(r2["outer_points"], r3["outer_points"])
    for key in ("throat_radius_mm", "mouth_w_mm", "mouth_h_mm", "x_span_mm",
                "sampled_clearance_mm", "size_policy"):
        assert r2["meta"][key] == r3["meta"][key], key
    _, meta = grid_mod.rows_grid_points(blocks[FAV3], blocks[FAV3]["knobs"], BRIEF)
    assert meta["record_digest"] == r2["meta"]["record_digest"]


def test_fav008_roll_v3_admits_the_low_corner_it_declares():
    """The declared corner (rho_v 6, join_h 150, joins at their own lows) must construct."""
    low = {**FAV008_BEST_KNOBS, "g_rho_v_mm": 6.0, "g_join_h_mm": 150.0,
           "g_join_v_mm": 245.0, "g_join_d_mm": 230.0}
    r = FAV3.resolve_grid(_fav008_block(FAV3, low), BRIEF)
    meta = r["meta"]
    limit = 2.0 * 3.0 + grid_mod.SELF_APPROACH_MARGIN_MM
    assert meta["sampled_clearance_mm"] >= limit
    assert 8.0 <= meta["sampled_clearance_mm"] < 9.0  # measured 8.760: the tightest legal corner
    assert abs(meta["mouth_w_mm"] - 500.0) < 0.1 and abs(meta["mouth_h_mm"] - 390.0) < 0.1
    assert 250.0 < meta["x_span_mm"] < 260.0  # measured 255.0 mm, inside the 300 mm brief depth


def test_fav008_roll_v3_refuses_below_the_new_floors_and_v2_keeps_its_own():
    for knobs in ({**FAV008_BEST_KNOBS, "g_rho_v_mm": 5.9}, {**FAV008_BEST_KNOBS, "g_join_h_mm": 149.9}):
        with pytest.raises(GeneratorError, match="invalid fav008 roll knobs"):
            FAV3.validate_grid_params(_fav008_block(FAV3, knobs))
    with pytest.raises(GeneratorError, match="invalid fav008 roll knobs"):
        FAV2.validate_grid_params(_fav008_block(FAV2, {**FAV008_BEST_KNOBS, "g_rho_v_mm": 11.9}))
    # ... and the same values are accepted by the family that declares them.
    FAV3.validate_grid_params(_fav008_block(FAV3, {**FAV008_BEST_KNOBS, "g_rho_v_mm": 6.0,
                                                  "g_join_h_mm": 150.0}))
    FAV2.validate_grid_params(_fav008_block(FAV2, {**FAV008_BEST_KNOBS, "g_rho_v_mm": 12.0,
                                                   "g_join_h_mm": 165.0}))
    for knob, lo in (("g_rho_v_mm", 5.9), ("g_join_h_mm", 149.9)):
        bad = {k: Bound(lo=lv, hi=hv) for k, (lv, hv) in FAV3.KNOBS.items()}
        bad[knob] = Bound(lo=lo, hi=FAV3.KNOBS[knob][1])
        with pytest.raises(GeneratorError, match=f"invalid bound {knob}"):
            FAV3.validate_search_config(_fav008_spec(FAV3), FAV008_BEST_KNOBS, bad, BRIEF)


def test_fav008_roll_v3_refuses_a_v2_recipe_and_a_v3_recipe_carrying_v2s_digest():
    with pytest.raises(GeneratorError, match="invalid fav008 roll recipe"):
        FAV3.validate_grid_params(_fav008_block(FAV2, FAV008_BEST_KNOBS))
    stale = _fav008_block(FAV3, FAV008_BEST_KNOBS)
    stale["rows"]["implementation_sha256"] = FAV008_V2_DIGEST
    with pytest.raises(GeneratorError, match="fav008 roll recipe digest mismatch"):
        FAV3.validate_grid_params(stale)
