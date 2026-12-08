"""Agent B (DI session 2): census funnel L0-L6 and DI6 threshold reporting (02 section 7)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from hornlab_search.design_intelligence import census as CN
from hornlab_search.design_intelligence import contracts as CT

FREQS = [1000.0, 2000.0, 4000.0, 8000.0]
A = "runs/r1/designs/aaaaaaaaaaaa"
A2 = "runs/r1/designs/eeeeeeeeeeee"
B = "runs/r1/designs/bbbbbbbbbbbb"
C = "runs/r2/designs/cccccccccccc"
D = "runs/r2/designs/dddddddddddd"
E = "runs/r3/designs/ffffffffffff"


class FakeSnap:
    def __init__(self, rows, curves, generation="20260101T000000Z-deadbeef00"):
        self.obs = rows
        self.by_key = {r["key"]: i for i, r in enumerate(rows)}
        self.generation = generation
        self._curves = curves

    def curve(self, i):
        return self._curves.get(int(i))


def _row(key, *, run, family="OSSE", tier="screen", grid="g1", conv="c1", status="ok",
         exclusion=None, dup_of=None, motion="normal", distance=10.0):
    return {"key": key, "run": run, "tier": tier, "family": family, "grid": grid,
            "design_hash": key.rsplit("/", 1)[-1][:12],
            "features": {"status": status, "conv_key": conv if status == "ok" else None,
                         "source_motion": motion, "distance_m": distance},
            "exclusion": exclusion, "dup_of": dup_of, "physical_id_conflict": False,
            "native_j": 1.0, "solver_sha": "test", "study_links": []}


def _curve():
    return {"grid": "g1", "freqs_hz": FREQS, "bw_h_deg": [80.0] * 4,
            "bw_v_deg": [50.0] * 4, "di_db": [6.0] * 4}


def _fixture():
    rows = [
        _row(A, run="runs/r1"),
        _row(A2, run="runs/r1", dup_of=A),
        _row(B, run="runs/r1"),
        _row(C, run="runs/r2", status="missing"),
        _row(D, run="runs/r2", family="FREEFORM", exclusion="no_metrics_json",
             status="missing"),
        _row(E, run="runs/r3", family="FREEFORM", tier="verify"),
    ]
    curves = {0: _curve(), 1: _curve(), 2: _curve(), 5: _curve()}
    snap = FakeSnap(rows, curves)
    p1 = [{"relationship": "controlled_arm", "grade": "P1", "reference": A, "changed": B,
           "operator": "knob:k", "family": "OSSE",
           "role": "treatment", "setup": {"kind": "hf16k_wp3", "manifest": "m.json", "review_status": "reviewed"},
           "compatibility": {"family": True, "conv_key": True, "grid": True, "tier": True,
                             "brief_sha": True}, "negative": False}]
    p2 = [
        {"relationship": "quasi_controlled_pair", "grade": "P2", "reference": A,
         "changed": B, "run": "runs/r1", "family": "OSSE", "operator": "knob:k",
         "compatibility": {"family": True, "conv_key": True, "grid": True, "tier": True,
                           "brief_sha": True}},
        {"relationship": "quasi_controlled_pair", "grade": "P2", "reference": A,
         "changed": C, "run": "runs/r1", "family": "OSSE", "operator": "knob:k",
         "compatibility": {"family": True, "conv_key": True, "grid": True, "tier": True,
                           "brief_sha": True}},
    ]
    edges = [{"src": A, "dst": "runs/r1/verify/designs/aaaaaaaaaaaa",
              "relationship": "fidelity_pair", "src_kind": "key", "dst_kind": "key",
              "evidence": {}, "compat": {}}]
    index = SimpleNamespace(
        generation=snap.generation, edges=edges, p1=p1, p2=p2,
        p3={A: {E: 0.2}}, descriptors={A: {"status": "ok"}, B: {"status": "ok"}},
        cohorts={},
        manifest={"counts": {"descriptors": {"ok": 3, "refused": 1},
                             "p1_excluded": {"P1 control unresolved: no identity": 1},
                             "p2_excluded": {"second knob above 0.1 x dominant": 2}}})
    return snap, index


def test_census_funnel_levels_are_counted_by_hand(tmp_path):
    snap, index = _fixture()
    out = CN.census(snap, tmp_path, index)
    f = out["funnel"]
    assert out["schema"] == "di-census-v1"
    assert f["L0"]["n"] == 6 and f["L0"]["by_family"] == {"FREEFORM": 2, "OSSE": 4}
    assert f["L1"]["n"] == 5 and f["L1"]["by_family"] == {"FREEFORM": 2, "OSSE": 3}
    assert f["L1"]["physical_id_conflict_rows"] == 0
    assert f["L2"]["n"] == 3 and f["L2"]["by_family"] == {"FREEFORM": 1, "OSSE": 2}
    assert f["L3"]["n"] == 3 and f["L3"]["n_cohorts"] == 1
    assert f["L4"]["n"] == 5
    assert f["L4"]["by_relationship"] == {"P1": 1, "P2": 2, "P3": 1, "fidelity_pair": 1}
    assert f["L5"]["n"] == 3
    assert f["L5"]["by_relationship"] == {"P1": 1, "P2": 2, "P3": 0, "fidelity_pair": 0}
    assert f["L6"]["n"] == 1          # A and B share run r1 -> one independent parent group
    assert "scope" not in out["breakdowns"]      # the default path is unchanged
    assert "pairs_outside_scope" not in out["exclusions"]


def test_census_breakdowns_and_exclusions(tmp_path):
    snap, index = _fixture()
    out = CN.census(snap, tmp_path, index)
    b = out["breakdowns"]
    assert b["l2_by_family"] == {"FREEFORM": 1, "OSSE": 2}
    assert b["l2_by_tier"] == {"screen": 2, "verify": 1}
    assert b["l2_by_source_motion"] == {"normal": 3}
    assert b["l2_by_distance_m"] == {"10.0": 3}
    assert b["pairs_by_family_role"] == {"OSSE": {"flare_shape": 2}}
    assert b["p1_by_manifest_kind"] == {"hf16k_wp3": 1}
    assert b["pilot_coverage"]["n_pilots"] == 0
    assert b["pilot_coverage"]["advisor_abstention"]["status"] == "not_computed"
    ex = out["exclusions"]
    assert ex["no_metrics_json"] == 1
    assert ex["metrics_unreadable"] == 0
    assert ex["solve_failed_or_refused"] == 0
    assert ex["tier_collision_not_replayed"] == 0
    assert ex["descriptors"] == {"ok": 3, "refused": 1}
    assert ex["p2_rejected"] == {"second knob above 0.1 x dominant": 2}


def test_census_thresholds_are_predeclared_and_zero_is_reported(tmp_path):
    snap, index = _fixture()
    out = CN.census(snap, tmp_path, index)
    t = out["thresholds"]
    assert t["forward_model"]["predeclared"] == {"min_l2": 300, "min_runs": 10,
                                                 "min_campaigns": 2}
    assert t["forward_model"]["any_cohort_met"] is False
    assert t["delta_model"]["predeclared"] == {"min_groups": 20}
    assert t["delta_model"]["any_operator_met"] is False
    assert t["decision"] == "publish_census_keep_case_based_advisor"
    role = t["delta_model"]["operators"][0]
    assert role["operator"] == "knob:k" and role["role"] == "flare_shape"
    assert role["n_pairs"] == 3 and role["n_independent_parent_groups"] == 1
    assert role["threshold_met"] is False
    # zero is reported as zero, never omitted
    assert "metrics_unreadable" in out["exclusions"] and out["exclusions"]["metrics_unreadable"] == 0


def test_bounded_scope_census_uses_scoped_rows_and_names_the_scope(tmp_path):
    snap, index = _fixture()
    index.manifest = {
        "inputs": {"scope": {"mode": "bounded", "runs": ["runs/r1"], "keys": []}},
        "counts": index.manifest["counts"],
    }
    out = CN.census(snap, tmp_path, index)
    f = out["funnel"]
    assert f["L0"]["n"] == 3 and f["L0"]["by_family"] == {"OSSE": 3}
    assert "bounded scope" in f["L0"]["definition"]
    assert f["L1"]["n"] == 2
    assert f["L2"]["n"] == 2
    assert f["L3"]["n"] == 2 and f["L3"]["n_cohorts"] == 1
    assert f["L4"]["n"] == 2
    assert f["L4"]["by_relationship"] == {"P1": 1, "P2": 1, "P3": 0, "fidelity_pair": 0}
    assert f["L5"]["n"] == 2
    assert f["L6"]["n"] == 1
    # the p2 A->C pair, the P3 A->E neighbour and the fidelity edge leave the scope
    assert out["exclusions"]["pairs_outside_scope"] == 3
    assert out["breakdowns"]["scope"]["full_generation_raw_occurrences"] == 6
    assert any("bounded" in n and "runs/r1" in n and "6" in n for n in out["notes"])


def test_census_refuses_without_the_index(tmp_path):
    snap, _index = _fixture()
    with pytest.raises(CT.DIError) as err:
        CN.census(snap, tmp_path, None)
    assert err.value.code == "unsupported_route"


def test_census_serialises_canonically(tmp_path):
    snap, index = _fixture()
    out = CN.census(snap, tmp_path, index)
    assert CT.canon(out) == CT.canon(out)
    assert "healthy" not in __import__("json").dumps(out)


def test_p3_l5_requires_known_matching_compatibility(tmp_path):
    rows = [_row(A, run="runs/r1"), _row(B, run="runs/r2"),
            _row(C, run="runs/r3", tier="verify"), _row(E, run="runs/r4")]
    for row in rows:
        row["brief_sha"] = "brief-1"
    rows[3]["brief_sha"] = None
    snap = FakeSnap(rows, {i: _curve() for i in range(len(rows))})
    index = SimpleNamespace(generation=snap.generation, edges=[], p1=[], p2=[],
                            p3={A: {B: 0.1, C: 0.2, E: 0.3}}, descriptors={},
                            cohorts={}, manifest={})
    out = CN.census(snap, tmp_path, index)
    assert out["funnel"]["L4"]["by_relationship"]["P3"] == 3
    assert out["funnel"]["L5"]["by_relationship"]["P3"] == 1
    assert out["exclusions"]["p3_l5_unverified_or_mismatch"] == {"brief_sha": 1, "tier": 1}


def test_l6_excludes_incompatible_and_unproven_causal_pairs(tmp_path):
    rows = [_row(A, run="runs/r1"), _row(B, run="runs/r2"),
            _row(C, run="runs/r3"), _row(E, run="runs/r4")]
    snap = FakeSnap(rows, {i: _curve() for i in range(len(rows))})
    all_true = {k: True for k in ("family", "conv_key", "grid", "tier", "brief_sha")}
    reviewed = {"reference": A, "changed": B, "role": "treatment",
                "operator": "knob:k", "setup": {"manifest": "reviewed.json", "review_status": "reviewed"},
                "compatibility": dict(all_true)}
    bad_p1 = {**reviewed, "reference": C, "changed": E,
              "compatibility": {**all_true, "grid": False}}
    unproven = {**reviewed, "reference": E, "changed": A,
                "compatibility": {k: None for k in all_true}}
    bad_p2 = {"reference": B, "changed": C, "operator": "knob:k",
              "compatibility": {**all_true, "tier": False}}
    index = SimpleNamespace(generation=snap.generation, edges=[], p1=[reviewed, bad_p1, unproven],
                            p2=[bad_p2], p3={}, descriptors={}, cohorts={}, manifest={})
    out = CN.census(snap, tmp_path, index)
    assert out["funnel"]["L4"]["n"] == 4
    assert out["funnel"]["L5"]["by_relationship"]["P1"] == 1
    assert out["funnel"]["L5"]["by_relationship"]["P2"] == 0
    assert out["funnel"]["L6"]["n"] == 1
    operators = out["thresholds"]["delta_model"]["operators"]
    assert operators[0]["n_pairs"] == 1 and operators[0]["n_independent_parent_groups"] == 1
