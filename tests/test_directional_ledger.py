"""Directional-sculpt ledger (tools/analysis/directional_ledger.py): deterministic rebuild, production CMA rows,
neutral encoding. CPU only; builds a synthetic artifact tree so nothing here depends on the local (git-ignored)
runs/ directory or on a live night.
"""
import json
from pathlib import Path

import pytest
import yaml

from hornlab_search.design.generators import _directional_throat_v1 as K
from hornlab_search.design.generators import directional_throat_family as F
from tools.analysis import directional_ledger as L

ROOT = Path(__file__).resolve().parents[1]
E6_SHA = "483d32688c2f9f55d4e28b9ef9074a593be4b1fda23aff0b61c0029faad0be4a"
RUN = "20261129T000000Z-screen-abc123"
CASE = f"cma_abc123_e0"
PARENT_SPEC = {"r0": 18.0, "wall_thickness_mm": 3.0, "n_core": 140, "front_plane": 204.0,
               "entry": {"length_mm": 8.0, "angle_deg": 2.0},
               "return": {"rho_mm": 32.0, "end_deg": 205.0, "blend_mm": 12.0}}
TERMS = {"v_channel": None,
         "h_waist": {"knots_mm": [8.0, 39.87, 75.87], "radius_mm": 10.72, "curvature_per_mm": 0.0097,
                     "end_offset_mm": 0.0},
         "h_soften": {"amp": 0.48, "on_mm": 8.0, "rise_mm": 21.0, "off_mm": 43.0, "fall_mm": 25.0},
         "h_tail": None, "h_extension": None, "diagonal": None}
KNOBS = {"g_dst_h_radius_mm": 10.72, "g_dst_h_waist_z_mm": 39.87, "g_dst_h_curv_per_mm": 0.0097}
V11 = {k: 1.0 for k in L.V11_TERMS}


def _dump(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1), encoding="utf-8")


def _variant_sha():
    return K.variant_sha(TERMS)


def _spec():
    return {"name": "grid", "span": "quarter", "wall_thickness_mm": 3.0,
            "rows": {"type": "directional_throat_v1", "parent_spec": PARENT_SPEC, "terms": TERMS,
                     "parent_id": "E6_replay"}}


@pytest.fixture()
def tree(tmp_path):
    """A minimal but complete artifact tree: E6 baseline, one lane wave (meshed + refused) with screen and sweep
    gates, one production CMA run whose best eval is exactly the exported lane case, one parent bank and one BLD
    landscape report (meshed step + refused step)."""
    root = tmp_path / "repo"
    runs = root / "runs"
    # E6 control baseline (P1)
    _dump(runs / "directional_sculpt_relief_screen_2026-11-28/E6_replay/result.json",
          {"status": "ok", "J_v11": 8.12, "terms": V11, "solve_hash": "ca3243f60c10",
           "input_mesh_sha256": E6_SHA, "objective_version": 11})
    # one lane wave: meshed case + refused arm
    bank = runs / "directional_sculpt_throat_bank_TEST_wave9"
    _dump(bank / "manifest.json", {CASE: {"id": CASE, "status": "meshed"}, "W_lift0": {"id": "W_lift0",
                                                                                        "status": "refused"}})
    _dump(bank / CASE / "case.json", {"id": CASE, "status": "meshed", "control": "E6_replay",
                                      "resolved_spec": PARENT_SPEC, "terms": TERMS,
                                      "variant_sha256": _variant_sha(), "mesh_sha256": "a" * 64,
                                      "descriptors": {"min_r_over_r0": 0.58, "waist_z_mm": 39.9,
                                                      "waist_z_over_d": 1.108, "area_min_over_source": 1.0,
                                                      "area_monotone": True, "hull_ratio_min": 0.9,
                                                      "outer_W_mm": 412.0, "outer_H_mm": 292.0,
                                                      "outer_D_mm": 208.0},
                                      "neck": {"aspect_max": 2.47, "aspect_max_z_mm": 39.1,
                                               "r_h_min_over_r0": 0.583}})
    _dump(bank / "W_lift0" / "case.json", {"id": "W_lift0", "status": "refused",
                                           "error": "ValueError: the V channel moved inward",
                                           "resolved_spec": PARENT_SPEC, "terms": dict(TERMS, h_waist=None)})
    _dump(runs / f"{bank.name}_screen" / "gate.json", {"cases": {CASE: {"verdict": "PROMOTE_TO_LADDER"}}})
    _dump(runs / f"{bank.name}_screen" / CASE / "result.json",
          {"status": "ok", "J_v11": 7.66, "terms": V11, "solve_hash": "s1", "input_mesh_sha256": "a" * 64})
    _dump(runs / f"{bank.name}_ladder_hf_sweep" / "gate.json",
          {"cases": {f"{CASE}__epw10_ts0.75": {"verdict": "CANDIDATE", "gates": {"G1": True},
                                               "values": {"gain_deg": 3.0, "first_node_hz": None,
                                                          "di_max_8_10k": 16.5,
                                                          "axis_max_abs_delta_db": 0.4}}}})
    _dump(runs / f"{bank.name}_ladder_hf_sweep" / f"{CASE}__epw10_ts0.75" / "result.json",
          {"status": "ok", "solve_hash": "s2", "input_mesh_sha256": "b" * 64})
    # production CMA run: eval 0 is the same geometry (variant_sha256) and the exported id
    _dump(runs / RUN / "config.yaml", {"name": "dt_A_honly_s1", "generator": _spec(),
                                       "brief": {"name": "room_landscape_80x50_700_hf1440_v11cd"},
                                       "search": {"budget": 2, "seed": 1}})
    good = {"n": 0, "mode": "screen", "objective": 7.66, "ok": True, "error": "", "kind": "",
            "design_hash": "deadbeef0001", "mesh_hash": "33915b7b4afc", "solve_hash": "s1",
            "generator": {"knobs": KNOBS}, "terms": V11, "cached": False, "n_dof": 5448}
    bad = {"n": 1, "mode": "screen", "objective": None, "ok": False, "kind": "",
           "error": "ValueError: h_waist: non-positive radius", "design_hash": "deadbeef0002",
           "generator": {"knobs": dict(KNOBS, g_dst_h_radius_mm=-1.0)}}
    (runs / RUN / "search.ndjson").write_text(json.dumps(good) + "\n" + json.dumps(bad) + "\n", encoding="utf-8")
    # parent bank: one meshed parent (all-null overlay -> neutral x) and the E6 duplicate that must be deduped
    pbank = runs / "directional_parents_2026-11-29"
    _dump(pbank / "manifest.json", {"RX10c": {"id": "RX10c", "status": "meshed"},
                                    "E6_replay": {"id": "E6_replay", "status": "meshed"}})
    _dump(pbank / "RX10c" / "case.json", {"id": "RX10c", "status": "meshed", "resolved_spec": PARENT_SPEC,
                                          "terms": {k: None for k in K.KINDS}, "mesh_sha256": "c" * 64,
                                          "descriptors": {"min_r_over_r0": 1.0, "waist_z_mm": 0.0,
                                                          "outer_D_mm": 208.0}})
    _dump(pbank / "E6_replay" / "case.json", {"id": "E6_replay", "status": "meshed", "resolved_spec": PARENT_SPEC,
                                              "terms": {k: None for k in K.KINDS}, "mesh_sha256": E6_SHA,
                                              "descriptors": {"outer_D_mm": 208.0}})
    # WP3 BLD-landscape report: one step that is the R4_entry reference (deduped) plus one real step and a refusal
    _dump(runs / "directional_sculpt_bld_landscape_2026-11-29/report.json",
          {"reference_cases": ["R4_entry"],
           "cases": {"R4_entry": {"id": "R4_entry", "status": "meshed", "mesh_sha256": "d" * 64, "r0_mm": 18.0,
                                  "outer_D_mm": 157.0},
                     "L0": {"id": "L0", "status": "meshed", "mesh_sha256": "d" * 64, "r0_mm": 18.0,
                            "outer_D_mm": 157.0, "outer_W_mm": 369.0, "outer_H_mm": 369.0,
                            "min_r_over_r0": 0.359, "waist_z_mm": 36.9, "waist_z_over_d": 1.024,
                            "area_monotone": False, "area_min_over_source": 0.968, "hull_ratio_min": 0.875,
                            "neck": {"aspect_max": 5.27, "r_h_min_over_r0": 0.359}},
                     "L1": {"id": "L1", "status": "meshed", "mesh_sha256": "e" * 64, "r0_mm": 18.0,
                            "outer_D_mm": 158.0, "purpose": "landscape proportion"}},
           "refusals": [{"id": "L2", "status": "refused",
                         "error": "ValueError: native return cannot be combined with front_plane"}]})
    return root


# --------------------------------------------------------------------------------------- encode

def test_encode_neutral_values():
    """No terms: the neutral overlay point, clipped into the COORDS bounds (the BO feature vector)."""
    x, xu = L.encode(None)
    assert x == [11.7, 32.0, 0.008, 0.0, 0.0, 0.0]
    assert xu == [1.0, pytest.approx((32.0 - 18.0) / 30.0), pytest.approx((0.008 - 0.003) / 0.017),
                  0.0, 0.5, 0.0]
    # an all-null term dict is the same point as no dict at all
    assert L.encode({k: None for k in K.KINDS}) == (x, xu)


def test_encode_reads_waist_knot_and_clips():
    terms = {"h_waist": {"knots_mm": [8.0, 39.87, 75.87], "radius_mm": 10.72, "curvature_per_mm": 0.0097},
             "v_channel": {"lift_mm": 0.8}, "diagonal": {"amp_mm": -1.0}, "h_extension": {"amp_mm": 1.5}}
    x, xu = L.encode(terms)
    assert x == [10.72, 39.87, 0.0097, 0.8, -1.0, 1.5]                    # waist z comes from knots_mm[1]
    assert all(0.0 <= v <= 1.0 for v in xu)
    assert L.encode({"h_waist": {"radius_mm": 99.0, "knots_mm": [8.0, 32.0, 68.0]}})[1][0] == 1.0   # clipped
    # a partially specified term falls back to that term's neutral value
    assert L.encode({"h_waist": {"knots_mm": [8.0, 32.0, 68.0]}})[0][0] == 11.7


# --------------------------------------------------------------------------------------- build

def test_build_is_byte_identical_twice(tmp_path, tree):
    out1, out2 = tmp_path / "o1", tmp_path / "o2"
    L.build(root=tree, out=out1)
    first = (out1 / "ledger.jsonl").read_bytes()
    L.build(root=tree, out=out2)
    assert first == (out2 / "ledger.jsonl").read_bytes()
    assert (out1 / "ledger.csv").read_bytes() == (out2 / "ledger.csv").read_bytes()
    # and a rebuild into the same directory is stable too
    L.build(root=tree, out=out1)
    assert (out1 / "ledger.jsonl").read_bytes() == first


def test_build_rows_by_source_and_refusals(tmp_path, tree):
    rows = L.build(root=tree, out=tmp_path / "o")
    by_id = {r["row_id"]: r for r in rows}
    assert set(r["source"] for r in rows) == {"parent", "lane", "cma"}
    # refused builds stay as rows
    assert by_id["directional_sculpt_throat_bank_TEST_wave9/W_lift0"]["geometry_status"] == "refused"
    assert "ValueError" in by_id["parent/bld_L2"]["geometry_error"]
    assert by_id["parent/bld_L2"]["geometry_status"] == "refused"
    # the E6 duplicate parent case is not emitted twice; the R4_entry reference dedupes into L0
    assert "parent/E6_replay" not in by_id and "baseline/E6_replay" in by_id
    assert "parent/bld_R4_entry" not in by_id and "parent/bld_L0" in by_id
    # parents carry the artifact-normalized descriptors (brief §7)
    rx = by_id["parent/RX10c"]
    assert rx["x"] == L.encode(None)[0] and rx["x_unit"] == L.encode(None)[1]
    assert rx["realized"]["depth_over_2r0"] == pytest.approx(208.0 / 36.0)
    l0 = by_id["parent/bld_L0"]["realized"]
    assert l0["outer_W_over_2r0"] == pytest.approx(369.0 / 36.0)
    assert l0["waist_z_over_horn_depth"] == pytest.approx(36.9 / 157.0)
    assert by_id["parent/bld_L0"]["x"] is None                       # no overlay vector for a native parent
    # the lane row of the CANDIDATE case carries the sweep verdict; the baseline row keeps the control pin
    assert by_id[f"directional_sculpt_throat_bank_TEST_wave9/{CASE}"]["sweep"]["verdict"] == "CANDIDATE"
    assert by_id["baseline/E6_replay"]["parent"]["mesh_sha256"] == E6_SHA


def test_cma_row_parsed_from_search_ndjson(tmp_path, tree):
    rows = L.build(root=tree, out=tmp_path / "o")
    by_id = {r["row_id"]: r for r in rows}
    row = by_id[f"cma/{RUN}/n0"]
    assert row["source"] == "cma" and row["campaign"] == "dt_A_honly"      # campaign from the config name
    cma = row["cma"]
    assert cma["objective"] == 7.66 and cma["ok"] is True and cma["error"] == ""
    assert cma["knobs"] == KNOBS and cma["n"] == 0 and cma["design_hash"] == "deadbeef0001"
    assert cma["config"] == f"runs/{RUN}/config.yaml"
    # x comes from the knobs through the family's terms_for -> the ledger's encode
    assert row["terms"] == F.terms_for(_spec(), KNOBS)
    assert row["x"] == L.encode(F.terms_for(_spec(), KNOBS))[0]
    # ... and it joins the lane gate result by variant_sha256 / the directional_cma_to_wave export id
    assert row["variant_id"] == CASE
    assert row["lane"]["row_id"] == f"directional_sculpt_throat_bank_TEST_wave9/{CASE}"
    assert row["lane"]["gate1"] == "PROMOTE_TO_LADDER" and row["lane"]["sweep_verdict"] == "CANDIDATE"
    assert row["uncertainty"]["gate2_checked"] is True
    # a refused evaluation is still a row, with its error, its attempted point and no lane join
    bad = by_id[f"cma/{RUN}/n1"]
    assert bad["geometry_status"] == "refused"
    assert "non-positive radius" in bad["geometry_error"] and bad["lane"] is None
    assert bad["x"][0] == -1.0 and bad["x_unit"][0] == 0.0               # the attempted point, clipped
    assert bad["cma"]["ok"] is False and bad["realized"] == {}
