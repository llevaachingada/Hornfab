"""C8 predicted-size research utilities: nonlinear expectation, prediction, shortlist (CPU)."""
from __future__ import annotations

import numpy as np
import pytest

from hornlab_search.bo import metric_size_prediction as sp
from hornlab_search.bo.metric_size_authority import (
    AUTHORITY_PREDICTED_SIZE,
    AUTHORITY_SOLVED_MESH,
    CostRecord,
    vector_digest,
)

SOFT = {"weight": 1.0, "tolerance": 0.05}


def _rows(n=40, seed=1, offset=0):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        v = rng.uniform(0.0, 1.0, 2)
        u = 0.85 + 0.45 * v[0] + 0.1 * rng.normal()
        u = max(0.5, u)
        comps = [0.2 + 0.3 * v[0] + 0.1 * v[1] + 0.02 * j for j in range(6)]
        cost = float(sp.canonical_size_penalty_per_sample(np.array([u]), SOFT)[0])
        rows.append({
            "physical_id": f"o{offset}-{i}", "vector": v,
            "vector_digest": f"v{offset}-{i}", "acoustic_components": comps,
            "size_utilization": float(u), "width_mm": 500.0 * u,
            "height_mm": 400.0 * (0.9 + 0.2 * v[1]), "depth_mm": 300.0 * u,
            "size_cost": cost, "total": float(sum(comps) + cost),
            "soft_penalty": SOFT, "created_utc": f"2026-12-10T00:{i // 60:02d}:{i % 60:02d}Z",
        })
    return rows


def test_nonlinear_penalty_per_sample_and_gaussian_expectation():
    u = np.array([0.8, 1.0, 1.1, 1.2])
    pen = sp.canonical_size_penalty_per_sample(u, SOFT)
    assert pen == pytest.approx([0.0, 0.0, 4.0, 16.0], abs=1e-12)
    assert np.all(sp.canonical_size_penalty_per_sample(u, None) == 0.0)
    # expected nonlinear penalty exceeds penalty at the posterior mean when sd crosses 1.0
    mean = np.array([0.97])
    sd = np.array([0.12])
    exp_pen = sp.expected_size_penalty_gaussian(mean, sd, SOFT)
    at_mean = sp.canonical_size_penalty_per_sample(mean, SOFT)
    assert at_mean[0] == 0.0
    assert exp_pen[0] > 0.05
    # compare against Monte Carlo
    rng = np.random.default_rng(0)
    samples = rng.normal(mean[0], sd[0], 400000)
    mc = float(np.mean(sp.canonical_size_penalty_per_sample(samples, SOFT)))
    assert exp_pen[0] == pytest.approx(mc, rel=0.02, abs=0.01)


def test_predicted_cost_record_authority_and_validation():
    v = np.array([0.2, 0.3])
    rec = sp.record_from_predicted_size(vector=v, utilization=1.1, soft_penalty=SOFT,
                                        use_sd=0.05, design_hash="d")
    assert rec.authority == AUTHORITY_PREDICTED_SIZE
    assert rec.cost == pytest.approx(4.0)
    assert "predicted" in rec.notes
    assert rec.to_dict()["authority"] == "predicted_size_gp"
    # measured authority still requires full W/H/D
    with pytest.raises(ValueError):
        CostRecord(vector_digest=vector_digest(v), design_hash="d", mesh_hash="m",
                   authority=AUTHORITY_SOLVED_MESH, width_mm=None, height_mm=None,
                   depth_mm=None, utilization=1.1, cost=4.0, soft_penalty=SOFT)


def test_descriptor_residual_correction():
    rng = np.random.default_rng(4)
    desc = rng.uniform(0.8, 1.4, 25)
    truth = 1.0 + 0.9 * (desc - 1.0) + 0.02 * rng.normal(size=25)
    model = sp.fit_descriptor_residual(desc[:20], truth[:20])
    assert model["status"] == "ok"
    pred = sp.predict_with_descriptor_residual(model, desc[20:])
    assert np.mean(np.abs(pred - truth[20:])) < 0.05
    assert sp.fit_descriptor_residual([1.0], [1.0])["status"] == "unavailable"


def test_shortlist_reconciliation_recall_regret_and_no_leakage():
    n = 40
    ids = [f"c{i:02d}" for i in range(n)]
    rng = np.random.default_rng(7)
    acoustic = 2.0 + 0.1 * rng.normal(size=n)
    u_pred = 0.9 + 0.4 * rng.uniform(size=n)
    # exact utilization differs from predicted, especially near the boundary
    u_exact = u_pred + 0.15 * rng.normal(size=n)
    res = sp.shortlist_reconcile(
        candidate_ids=ids, acoustic_mean=acoustic, predicted_utilization=u_pred,
        predicted_utilization_sd=np.full(n, 0.05), soft_penalty=SOFT,
        exact_utilization=u_exact, shortlist_n=12)
    assert res["status"] == "ok"
    assert res["shortlist_n"] == 12 and len(res["shortlist_ids"]) == 12
    rec = res["reconciliation"]
    assert rec["status"] == "ok" and rec["size_authority"] == AUTHORITY_SOLVED_MESH
    assert 0.0 <= rec["shortlist_recall"] <= 1.0
    assert rec["selected_regret"] >= -1e-12
    assert rec["selected_actual_total"] <= rec["shortlist_best_actual_total"] + 1e-12
    # without measured utilization, no measured authority is fabricated
    no_meas = sp.shortlist_reconcile(
        candidate_ids=ids, acoustic_mean=acoustic, predicted_utilization=u_pred,
        soft_penalty=SOFT, shortlist_n=8)
    assert no_meas["reconciliation"]["status"] == "not_measured"
    assert no_meas["reconciliation"]["authority"] is None
    # changing exact utilization cannot alter the predicted-stage shortlist (no leakage)
    u_exact2 = u_exact + 1.0
    res2 = sp.shortlist_reconcile(
        candidate_ids=ids, acoustic_mean=acoustic, predicted_utilization=u_pred,
        predicted_utilization_sd=np.full(n, 0.05), soft_penalty=SOFT,
        exact_utilization=u_exact2, shortlist_n=12)
    assert res2["shortlist_ids"] == res["shortlist_ids"]
    # nonfinite acquisition scores refused
    bad = sp.shortlist_reconcile(
        candidate_ids=ids, acoustic_mean=acoustic, predicted_utilization=u_pred,
        soft_penalty=SOFT, acquisition_scores=np.full(n, np.nan), shortlist_n=8)
    assert bad["status"] == "unavailable"
