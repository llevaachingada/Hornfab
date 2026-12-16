"""C7 integrity corrections: identity, chronology, leakage, ties, nonfinite, cost records."""
from __future__ import annotations

import copy

import numpy as np
import pytest

from hornlab_search.bo import metric_benchmark as mb
from hornlab_search.bo import metric_held_package as hp
from hornlab_search.bo.metric_size_authority import (
    AUTHORITY_SOLVED_MESH,
    CostRecord,
    build_cost_table,
    record_from_measured_size,
    vector_digest,
)

SOFT = {"weight": 1.0, "tolerance": 0.05}


def _size(u):
    return {"status": "mesh_measured", "source": "solved_mesh_bbox",
            "accuracy": "mesh_bounds", "width_mm": 500.0, "height_mm": 400.0,
            "depth_mm": 300.0, "max_utilization": u}


def _record(v, u=1.1, **over):
    return record_from_measured_size(vector=v, size_record=_size(u), soft_penalty=SOFT,
                                     design_hash="d", mesh_hash="m",
                                     authority=over.pop("authority", AUTHORITY_SOLVED_MESH),
                                     **over)


def test_identity_requires_active_order_transform_bounds_family_brief_fidelity():
    base = {
        "brief_content_hash": "b", "objective_version": 11, "fitness_id": "home_w1_v1",
        "source": "beat_cuda", "mounting": "{}", "family": "FREEFORM",
        "family_implementation": "impl", "active_keys": ["a", "b"],
        "encoding_transform": "tr", "bounds_identity": "bd1",
        "soft_penalty": SOFT, "mesh_spec_hash": "ms", "solve_spec_hash": "ss",
        "grid_signature": "g", "fidelity": "screen", "mode": "screen",
        "library_pins": "pins",
    }
    assert mb.check_identity_group([base, dict(base)])["compatible"] is True
    for field, value in (("active_keys", ["b", "a"]), ("encoding_transform", "tr2"),
                         ("family_implementation", "impl2"), ("brief_content_hash", "b2"),
                         ("fitness_id", "home_w1_12k7_v1"), ("fidelity", "verify"),
                         ("source", "beat_cpu"), ("mesh_spec_hash", "ms2"),
                         ("library_pins", "pins2")):
        res = mb.check_identity_group([base, {**base, field: value}])
        assert res["compatible"] is False, field
        assert field in str(res["mismatches"]), field
    # bounds-only difference: refused unless explicit re-encode against a common space
    diff_bounds = {**base, "bounds_identity": "bd2"}
    no_re = mb.check_identity_group([base, diff_bounds])
    assert no_re["compatible"] is False and "bounds" in no_re["reason"]
    re = mb.check_identity_group([base, diff_bounds], allow_reencode_bounds=True)
    assert re["compatible"] is True and re["reencode_required"] is True
    # bounds difference plus changed active order cannot be repaired by re-encoding
    bad = {**diff_bounds, "active_keys": ["b", "a"]}
    assert mb.check_identity_group([base, bad], allow_reencode_bounds=True)["compatible"] is False


def test_chronology_sort_and_near_duplicate_leakage_removed():
    rows = []
    for i in range(12):
        rows.append({"physical_id": f"p{i}", "vector_digest": f"d{i}",
                     "vector": np.array([0.1 * i, 0.05 * i]),
                     "acoustic_components": [float(i)] * 6, "size_cost": 0.0,
                     "total": float(6 * i),
                     "created_utc": f"2026-12-10T00:00:{i:02d}Z"})
    with pytest.raises(ValueError):
        mb.sort_chronologically([{"physical_id": "x", "created_utc": "not-a-date"}])
    ordered = mb.sort_chronologically(list(reversed(rows)))
    assert [r["physical_id"] for r in ordered] == [f"p{i}" for i in range(12)]
    # leak the first test row vector into the training set
    leaked = copy.deepcopy(rows)
    leaked[6] = dict(leaked[6], vector=leaked[2]["vector"].copy())
    slates = mb.make_slates(leaked, slate_size=3, min_train=6, n_slates=1)
    assert len(slates) == 1
    assert len(slates[0]["leakage_removed"]) == 1
    assert slates[0]["n_test"] == 2
    kept, removed = mb.filter_near_duplicates(
        [{"vector": np.array([0.5, 0.5])}],
        [{"physical_id": "near", "vector": np.array([0.5 + 5e-7, 0.5])},
         {"physical_id": "far", "vector": np.array([0.6, 0.6])}])
    assert [r["physical_id"] for r in kept] == ["far"]
    assert removed[0]["candidate_id"] == "near"


def test_dedupe_conflicting_encoded_vector_and_physical_id():
    base = {"physical_id": "p1", "vector_digest": "v1", "acoustic_components": [1.0] * 6,
            "size_cost": 0.0, "total": 6.0}
    other_vec = {"physical_id": "p2", "vector_digest": "v1",
                 "acoustic_components": [2.0] * 6, "size_cost": 0.0, "total": 12.0}
    other_pid = {"physical_id": "p1", "vector_digest": "v2",
                 "acoustic_components": [2.0] * 6, "size_cost": 0.0, "total": 12.0}
    out, info = mb.dedupe_rows([base, other_vec, {"physical_id": "p3",
                                                   "vector_digest": "v3",
                                                   "acoustic_components": [3.0] * 6,
                                                   "size_cost": 0.0, "total": 18.0}])
    assert info["conflicts"] == ["v1"]
    assert [r["physical_id"] for r in out] == ["p3"]
    out2, info2 = mb.dedupe_rows([base, other_pid])
    assert info2["conflicts"] == ["p1"] and out2 == []


def test_spearman_ties_correct_and_nonfinite_scores_refused():
    from scipy.stats import spearmanr
    x = [1.0, 1.0, 2.0, 3.0, 3.0]
    y = [5.0, 4.0, 3.0, 2.0, 1.0]
    assert mb.spearman(x, y) == pytest.approx(float(spearmanr(x, y).statistic), abs=1e-12)
    res = mb.slate_metrics(actual=[1.0, 2.0, 3.0], scores=[0.5, float("nan"), 0.2])
    assert res["valid"] is False and res["reason"] == "nonfinite_scores"
    assert "best_at_1" not in res and "spearman_scores_vs_neg_actual" not in res
    res2 = mb.slate_metrics(actual=[1.0, float("inf"), 3.0], scores=[0.5, 0.2, 0.1])
    assert res2["valid"] is False and res2["reason"] == "nonfinite_actual"


def test_cost_record_validation_policy_dimensions_formula_and_snapshot():
    v = np.array([0.1, 0.2])
    rec = _record(v, 1.1)
    assert rec.cost == pytest.approx(4.0)
    # snapshot mutation of a record dict cannot mutate the table
    table = build_cost_table([rec], soft_penalty=SOFT)
    d = rec.to_dict()
    d["cost"] = 999.0
    assert table.lookup(v).record.cost == pytest.approx(4.0)
    # invalid dimensions/utilization/cost formula
    with pytest.raises(ValueError):
        CostRecord(vector_digest=vector_digest(v), design_hash="d", mesh_hash="m",
                   authority=AUTHORITY_SOLVED_MESH, width_mm=-1.0, height_mm=1.0,
                   depth_mm=1.0, utilization=1.1, cost=4.0, soft_penalty=SOFT)
    with pytest.raises(ValueError):
        CostRecord(vector_digest=vector_digest(v), design_hash="d", mesh_hash="m",
                   authority=AUTHORITY_SOLVED_MESH, width_mm=1.0, height_mm=1.0,
                   depth_mm=1.0, utilization=1.1, cost=9.0, soft_penalty=SOFT)
    with pytest.raises(ValueError):
        CostRecord(vector_digest=vector_digest(v), design_hash="d", mesh_hash="m",
                   authority=AUTHORITY_SOLVED_MESH, width_mm=None, height_mm=None,
                   depth_mm=None, utilization=None, cost=4.0, soft_penalty=SOFT)
    # policy/soft-penalty mismatch between record and table
    other_policy = record_from_measured_size(
        vector=v, size_record=_size(1.1), soft_penalty={"weight": 2.0, "tolerance": 0.05},
        authority=AUTHORITY_SOLVED_MESH)
    with pytest.raises(ValueError):
        build_cost_table([other_policy], soft_penalty=SOFT)
    # table_id tamper refused
    with pytest.raises(ValueError):
        type(table)(records=table.records, soft_penalty=SOFT, table_id="0" * 64)


def test_held_package_snapshot_mutation_and_candidate_binding():
    v = np.array([0.1, 0.2])
    table = build_cost_table([_record(v)], soft_penalty=SOFT)
    pkg = hp.build_held_package(
        cohort_identity={"b": 1}, cost_table=table, fitness_id="objective-v11",
        objective_identity={"policy": "metric-size5-v1"}, config_hash="c",
        code_hash="code", candidates=[{"candidate_id": "c0", "vector": v,
                                       "predicted_total": 1.0}])
    assert hp.dry_run(pkg)["status"] == "dry_run_ok"
    # mutating the source vector/table after package build does not affect the snapshot
    v[0] = 0.99
    assert hp.dry_run(pkg)["status"] == "dry_run_ok"
    # tampering a candidate cost is refused
    bad = copy.deepcopy(pkg)
    bad["candidates"][0]["size_cost"] = 123.0
    import hashlib
    body = {k: val for k, val in bad.items() if k != "package_id"}
    bad["package_id"] = hashlib.sha256(hp.canonical_json(body).encode()).hexdigest()
    assert hp.verify_package(bad)["reason"] == "candidate_cost_table_mismatch"
    # duplicate candidate id refused
    dup = copy.deepcopy(pkg)
    dup["candidates"].append(dict(dup["candidates"][0]))
    body = {k: val for k, val in dup.items() if k != "package_id"}
    dup["package_id"] = hashlib.sha256(hp.canonical_json(body).encode()).hexdigest()
    assert hp.verify_package(dup)["reason"] == "duplicate_candidate_id"
