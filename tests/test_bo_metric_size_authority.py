"""C2 candidate size authority: immutable exact-vector table, proxy diagnostics, budget."""
from __future__ import annotations

import math

import numpy as np
import pytest

from hornlab_search.bo.metric_size_authority import (
    AUTHORITY_SAMPLED_PROXY,
    AUTHORITY_SOLVED_MESH,
    BudgetTracker,
    build_cost_table,
    classify_boundary,
    paired_error_diagnostics,
    record_from_measured_size,
    sampled_descriptor_record,
    shortlist_cpu_budget_s,
    vector_digest,
)
from hornlab_search.design.size import sampled_surface_extents_mm

SOFT = {"weight": 1.0, "tolerance": 0.05}


def _size(u, *, width=500.0, height=400.0, depth=300.0, source="solved_mesh_bbox",
          status="mesh_measured"):
    return {"status": status, "source": source, "accuracy": "mesh_bounds",
            "width_mm": width, "height_mm": height, "depth_mm": depth,
            "max_utilization": u, "descriptor_id": "d1", "policy_id": "p1"}


def _rec(v, u, **over):
    return record_from_measured_size(vector=v, size_record=_size(u, **over),
                                     soft_penalty=SOFT, design_hash="design-a",
                                     mesh_hash="mesh-a")


def test_vector_keying_is_exact_not_row_index():
    a, b = np.array([0.1, 0.2, 0.3]), np.array([0.1, 0.2, 0.3000001])
    assert vector_digest(a) == vector_digest(a.copy())
    assert vector_digest(a) != vector_digest(b)
    table = build_cost_table([_rec(a, 1.0), _rec(b, 1.2)], soft_penalty=SOFT)
    assert len(table) == 2
    hit_a = table.lookup(a)
    hit_b = table.lookup(b)
    assert hit_a.ok and hit_b.ok
    assert hit_a.record.utilization == pytest.approx(1.0)
    assert hit_b.record.utilization == pytest.approx(1.2)
    assert hit_a.record.cost == 0.0
    assert hit_b.record.cost == pytest.approx(16.0)
    # order independence / deterministic checksum
    table2 = build_cost_table([_rec(b, 1.2), _rec(a, 1.0)], soft_penalty=SOFT)
    assert table.table_id == table2.table_id


def test_missing_vector_is_unavailable_never_nearest_neighbour():
    a = np.array([0.1, 0.2, 0.3])
    table = build_cost_table([_rec(a, 1.0)], soft_penalty=SOFT)
    near = table.lookup(a + 1e-9)
    assert not near.ok and near.reason == "missing_vector"
    assert near.record is None
    nan = table.lookup(np.array([0.1, float("nan"), 0.3]))
    assert not nan.ok and nan.reason == "invalid_vector"
    zero = table.lookup(np.zeros((0,)))
    assert not zero.ok


def test_conflicting_duplicate_rejected_and_identical_deduped():
    a = np.array([0.1, 0.2, 0.3])
    rec1 = _rec(a, 1.0)
    rec2 = _rec(a, 1.2)
    with pytest.raises(ValueError):
        build_cost_table([rec1, rec2], soft_penalty=SOFT)
    table = build_cost_table([rec1, rec1], soft_penalty=SOFT)
    assert len(table) == 1


def test_unknown_size_is_missing_cost_not_zero():
    a = np.array([0.1, 0.2, 0.3])
    rec = record_from_measured_size(
        vector=a, size_record={"status": "geometry_unmeasured", "policy_id": "p1"},
        soft_penalty=SOFT)
    assert rec.cost is None and rec.utilization is None
    table = build_cost_table([rec], soft_penalty=SOFT)
    hit = table.lookup(a)
    assert not hit.ok and hit.reason == "missing_cost"
    assert hit.record is not None and hit.record.cost is None


def test_proxy_authority_is_labelled_and_not_accepted_as_measured():
    a = np.array([0.1, 0.2, 0.3])
    b = np.array([0.4, 0.5, 0.6])
    proxy = record_from_measured_size(vector=a, size_record=_size(1.1), soft_penalty=SOFT,
                                      authority=AUTHORITY_SAMPLED_PROXY)
    measured = _rec(b, 1.05)
    table = build_cost_table([proxy], soft_penalty=SOFT)
    assert table.lookup(a).ok
    assert table.lookup(a, require_authority=AUTHORITY_SOLVED_MESH).reason == "authority_mismatch"
    assert table.lookup(a, require_authority=AUTHORITY_SAMPLED_PROXY).ok
    table2 = build_cost_table([measured], soft_penalty=SOFT)
    assert table2.lookup(b, require_authority=AUTHORITY_SOLVED_MESH).ok
    # same vector with conflicting authority/cost is refused, never silently merged
    with pytest.raises(ValueError):
        build_cost_table([proxy, _rec(a, 1.05)], soft_penalty=SOFT)


def test_sampled_descriptor_uses_sampled_surface_extents():
    points = np.array([[[-250.0, -200.0, 0.0], [250.0, 200.0, 400.0]]])
    # points shape (1, 2, 3): bbox x +-250, y +-200, z 0..400
    dims = sampled_surface_extents_mm(points, "yz+xz")
    assert dims == pytest.approx((500.0, 400.0, 400.0))
    rec = sampled_descriptor_record(
        vector=np.array([0.5, 0.5]), points=points, symmetry_plane="yz+xz",
        soft_penalty=SOFT, product_limits_mm=(500.0, 400.0, 300.0), design_hash="dh")
    assert rec.authority == AUTHORITY_SAMPLED_PROXY
    assert rec.utilization == pytest.approx(400.0 / 300.0)
    assert rec.cost == pytest.approx(((400.0 / 300.0 - 1.0) / 0.05) ** 2)
    assert rec.boundary_class == "near_ceiling"


def test_boundary_classification():
    assert classify_boundary(None) == "unknown"
    assert classify_boundary(0.8) == "inside"
    assert classify_boundary(1.0) == "near_product_edge"
    assert classify_boundary(1.2) == "oversize"
    assert classify_boundary(1.3) == "near_ceiling"


def test_paired_error_diagnostics_groups_runs_and_quantiles():
    solved = [{"width_mm": 500.0, "height_mm": 400.0, "depth_mm": 300.0,
               "utilization": 1.0, "cost": 0.0} for _ in range(4)]
    for i, s in enumerate(solved):
        s["utilization"] = 1.0 + 0.08 * i
        s["cost"] = ((0.08 * i) / 0.05) ** 2
    proxy = [dict(s) for s in solved]
    proxy[0]["width_mm"] = 510.0
    proxy[1]["utilization"] += 0.1
    proxy[2]["utilization"] += 0.2
    proxy[3]["utilization"] += 0.3
    pairs = [
        {"proxy": proxy[i], "solved": solved[i], "family": "OSSE", "mount": "free",
         "run_id": "r1" if i < 2 else "r2"} for i in range(4)
    ]
    rep = paired_error_diagnostics(pairs)
    assert rep["n_pairs"] == 4
    assert rep["n_holdout_runs"] == 2
    overall = rep["overall"]
    assert overall["width_mm"]["abs_max"] == pytest.approx(10.0)
    assert overall["width_mm"]["abs_p50"] == pytest.approx(0.0)
    assert overall["utilization"]["mean_signed"] == pytest.approx(0.15)
    assert overall["utilization"]["abs_max"] == pytest.approx(0.30)
    assert overall["boundary"]["n_classified"] == 4
    assert overall["boundary"]["classification_mismatch"] >= 1
    assert "OSSE|free" in rep["groups"]
    # pairs missing either side are dropped, not filled
    assert paired_error_diagnostics([{"proxy": None, "solved": solved[0]}])["n_pairs"] == 0


def test_budget_rule_and_tracker():
    assert shortlist_cpu_budget_s(None) == 60.0
    assert shortlist_cpu_budget_s(100.0) == 60.0
    assert shortlist_cpu_budget_s(1000.0) == 100.0
    tracker = BudgetTracker(1000.0)
    rep = tracker.report()
    assert rep["allowed_cpu_s"] == 100.0
    assert rep["elapsed_cpu_s"] >= 0.0
    assert rep["within_budget"] is True
    assert rep["budget_rule"].startswith("max(60 s")
