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
from hornlab_search.design.generators.registry import GeneratorError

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
                                                                   "directional_throat_v2_family", "fav008_roll_family", "directional_throat_v3_family", "directional_throat_v4_family", "directional_throat_v5_family", "directional_parent_family", "directional_throat_v5g_family", "sculpted_rosse_dir_v2_family", "sculpted_rosse_dir_v2f_family", "sculpted_rosse_dir_v2p_family", "sculpted_rosse_dir_v2p_throat_family", "sculpted_rosse_dir_v2p_midbody_family", "sculpted_rosse_dir_v2p_entry_family", "directional_throat_v5gd_family", "directional_parent_v4_family"]
    assert _names(reg.mesh_build_families()) == PRE + ["record_body", "directional_throat_family",
                                                       "sculpted_rosse_throat_family", "directional_throat_v2_family", "fav008_roll_family", "directional_throat_v3_family", "directional_throat_v4_family", "directional_throat_v5_family", "directional_parent_family", "directional_throat_v5g_family", "sculpted_rosse_dir_v2_family", "sculpted_rosse_dir_v2f_family", "sculpted_rosse_dir_v2p_family", "sculpted_rosse_dir_v2p_throat_family", "sculpted_rosse_dir_v2p_midbody_family", "sculpted_rosse_dir_v2p_entry_family", "directional_throat_v5gd_family", "directional_parent_v4_family"]
    assert _names(reg.generated_space_families()) == PRE + ["crowe_hv_area_aspect_v1", "record_body",
                                                             "directional_throat_family", "sculpted_rosse_throat_family",
                                                             "directional_throat_v2_family", "fav008_roll_family", "directional_throat_v3_family", "directional_throat_v4_family", "directional_throat_v5_family", "directional_parent_family", "directional_throat_v5g_family", "sculpted_rosse_dir_v2_family", "sculpted_rosse_dir_v2f_family", "sculpted_rosse_dir_v2p_family", "sculpted_rosse_dir_v2p_throat_family", "sculpted_rosse_dir_v2p_midbody_family", "sculpted_rosse_dir_v2p_entry_family", "directional_throat_v5gd_family", "directional_parent_v4_family"]
    assert _names(reg.generated_knobs_families()) == PRE + ["directional_throat_family", "sculpted_rosse_throat_family",
                                                            "directional_throat_v2_family", "fav008_roll_family", "directional_throat_v3_family", "directional_throat_v4_family", "directional_throat_v5_family", "directional_parent_family", "directional_throat_v5g_family", "sculpted_rosse_dir_v2_family", "sculpted_rosse_dir_v2f_family", "sculpted_rosse_dir_v2p_family", "sculpted_rosse_dir_v2p_throat_family", "sculpted_rosse_dir_v2p_midbody_family", "sculpted_rosse_dir_v2p_entry_family", "directional_throat_v5gd_family", "directional_parent_v4_family"]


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
