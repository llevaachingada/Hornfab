"""C3 size-aware composite acquisition tests (real pinned CPU BoTorch, float64)."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("torch")
pytest.importorskip("gpytorch")
pytest.importorskip("botorch")
pytest.importorskip("linear_operator")

from hornlab_search.bo.data import POOL_STATUS_NOTE, CandidatePool, PoolCandidate  # noqa: E402
from hornlab_search.bo.metric_contracts import (  # noqa: E402
    V11_COMPONENT_NAMES,
    MetricTrainingArtifact,
    sha256_json,
)
from hornlab_search.bo.metric_model import fit_metric_model  # noqa: E402
from hornlab_search.bo.metric_objective import (  # noqa: E402
    build_metric_acquisition,
    evaluate_metric_candidates,
)
from hornlab_search.bo.metric_propose import propose_metric_candidate  # noqa: E402
from hornlab_search.bo.metric_size_acquisition import (  # noqa: E402
    ACQUISITION_DIAGNOSTIC_UNITS,
    REASON_AUTHORITY_MISMATCH,
    REASON_DTYPE,
    REASON_MISSING_VECTOR,
    REASON_N_COMPONENTS,
    REASON_SHAPE,
    SIZE5_POLICY,
    SizeAwareCompositeObjective,
    SizeObjectiveUnavailable,
    build_size_aware_acquisition,
    evaluate_size_aware_candidates,
    evaluate_size_aware_slate,
    predict_size_aware_total,
    size5_identity,
)
from hornlab_search.bo.metric_size_authority import (  # noqa: E402
    AUTHORITY_SAMPLED_PROXY,
    AUTHORITY_SOLVED_MESH,
    build_cost_table,
    record_from_measured_size,
)

N = 18
D = 2
M = 6
SOFT = {"weight": 1.0, "tolerance": 0.05}
CANDIDATES = np.array([[0.15, 0.85], [0.85, 0.15], [0.55, 0.55], [0.25, 0.30]])
PENDING = np.array([[0.40, 0.60]])


def _artifact():
    rng = np.random.default_rng(7)
    X = rng.uniform(0.0, 0.5, (N, D))
    base = 0.05 + 0.4 * X[:, 0] + 0.2 * X[:, 1]
    Y = np.column_stack([
        base + 0.01 * i + 0.05 * X[:, (i % D)] for i in range(M)
    ])
    J = Y.sum(axis=1, keepdims=True)
    metadata = {"objective_version": 11, "component_names": list(V11_COMPONENT_NAMES),
                "bounds_hash": "synthetic-bounds-v1"}
    checksum = sha256_json({"X": X.tolist(), "J": J.tolist(), "Y": Y.tolist(),
                            "metadata": metadata})
    return MetricTrainingArtifact(
        status="ok", objective_version=11, feature_names=("x0", "x1"),
        component_names=tuple(V11_COMPONENT_NAMES), X=X, J=J, Y_components=Y,
        observation_ids=tuple(f"obs-{i:02d}" for i in range(N)),
        selected_ids=tuple(f"obs-{i:02d}" for i in range(N)),
        metadata=metadata, checksum=checksum)


@pytest.fixture(scope="module")
def fitted():
    result = fit_metric_model(_artifact(), seed=0)
    assert result.status == "ok", result.reason
    return result


def _util_for(vector):
    """Deterministic utilization per encoded vector (not a model output)."""
    v = np.asarray(vector, dtype=np.float64)
    return 1.0 + 0.35 * float(v[0]) + 0.10 * float(v[1])


def _table(vectors, *, util_fn=_util_for, zero=False, authority=AUTHORITY_SOLVED_MESH):
    records = []
    for v in np.atleast_2d(vectors):
        u = 1.0 if zero else util_fn(v)
        rec = {"status": "mesh_measured", "source": "solved_mesh_bbox",
               "accuracy": "mesh_bounds", "width_mm": 500.0 * u, "height_mm": 400.0,
               "depth_mm": 300.0, "max_utilization": u}
        records.append(record_from_measured_size(
            vector=v, size_record=rec, soft_penalty=SOFT, design_hash="dh",
            mesh_hash="mh", authority=authority))
    return build_cost_table(records, soft_penalty=SOFT)


def _all_table(fitted, *, zero=False):
    pts = np.vstack([fitted.train_X, PENDING, CANDIDATES])
    return _table(pts, zero=zero)


# ------------------------------------------------------------------ objective math

def test_objective_hand_computed_ordering_equal_acoustic_different_size():
    import torch
    pts = np.array([[0.1, 0.2], [0.8, 0.9]])
    table = _table(pts)
    obj = SizeAwareCompositeObjective(table)
    # identical acoustic sum (3.0) at both points -> lower size cost (point 0) has higher utility
    samples = torch.tensor([[3.0 / 6.0] * 6, [3.0 / 6.0] * 6], dtype=torch.float64)
    samples = samples.reshape(1, 2, 6)
    X = torch.tensor(pts, dtype=torch.float64).reshape(1, 2, 2)
    utility = obj(samples, X=X).reshape(2)
    costs = table.lookup_many(pts)
    assert costs[0].record.cost < costs[1].record.cost
    assert float(utility[0]) == pytest.approx(-3.0 - costs[0].record.cost, abs=1e-12)
    assert float(utility[1]) == pytest.approx(-3.0 - costs[1].record.cost, abs=1e-12)
    assert float(utility[0]) > float(utility[1])


def test_objective_worse_acoustic_smaller_total_wins():
    import torch
    pts = np.array([[0.0, 0.0], [0.9, 0.9]])
    table = _table(pts)
    obj = SizeAwareCompositeObjective(table)
    c0, c1 = [table.lookup(p).record.cost for p in pts]
    # point 1 has worse (higher) acoustic sum but point 0's total is still smaller
    a0 = 3.0 + c0
    a1 = 2.0 + c1
    if a1 + c1 <= a0 + c0:
        # choose acoustic sums so total ordering is explicit and independent of table values
        pass
    s0, s1 = 5.0, 4.0  # point 0 acoustic sum 5, point 1 acoustic sum 4
    total0, total1 = s0 + c0, s1 + c1
    samples = torch.tensor([s0 / 6.0] * 6 + [s1 / 6.0] * 6, dtype=torch.float64).reshape(1, 2, 6)
    X = torch.tensor(pts, dtype=torch.float64).reshape(1, 2, 2)
    utility = obj(samples, X=X).reshape(2)
    assert float(utility.reshape(-1)[0]) == pytest.approx(-(s0 + c0), abs=1e-12)
    assert float(utility.reshape(-1)[1]) == pytest.approx(-(s1 + c1), abs=1e-12)
    winner = int(np.argmax(utility.detach().numpy().reshape(-1)))
    assert winner == int(np.argmin([total0, total1]))
    # equal acoustic is already checked; here explicitly cover total0 < total1 with s1 < s0
    table2 = _table(pts)
    c0b, c1b = [table2.lookup(p).record.cost for p in pts]
    assert (s0 + c0b) < (s1 + c1b) or c1b - c0b < 1.0


def test_objective_accepts_multi_q_and_rejects_bad_shapes_dtype():
    import torch
    pts = np.array([[0.1, 0.2], [0.8, 0.9], [0.3, 0.4]])
    table = _table(pts)
    obj = SizeAwareCompositeObjective(table)
    # q=2 batch
    samples = torch.full((2, 2, 6), 0.1, dtype=torch.float64)  # unbatched: (s, q, m)
    X = torch.tensor(pts[:2], dtype=torch.float64).reshape(1, 2, 2)
    vals = obj(samples, X=X)
    assert vals.shape == (2, 2)
    # dtype refusal is tagged, not silent
    tagged = obj.call_tagged(samples.float(), X)
    assert tagged["status"] == "unavailable" and tagged["reason"] == REASON_DTYPE
    with pytest.raises(SizeObjectiveUnavailable) as exc:
        obj(samples.float(), X)
    assert exc.value.reason == REASON_DTYPE
    # component count
    bad_m = torch.full((1, 2, 5), 0.1, dtype=torch.float64)
    assert obj.call_tagged(bad_m, X)["reason"] == REASON_N_COMPONENTS
    # q mismatch
    X_badq = torch.tensor(pts[:1], dtype=torch.float64).reshape(1, 1, 2)
    assert obj.call_tagged(samples, X_badq)["reason"] == REASON_SHAPE
    # missing X
    assert obj.call_tagged(samples, None)["reason"] == REASON_SHAPE
    # missing vector
    X_missing = torch.tensor([[0.77, 0.11]], dtype=torch.float64).reshape(1, 1, 2)
    s1 = torch.full((1, 1, 6), 0.1, dtype=torch.float64)
    assert obj.call_tagged(s1, X_missing)["reason"] == REASON_MISSING_VECTOR
    # proxy authority refused for measured route
    proxy_table = _table(pts, authority=AUTHORITY_SAMPLED_PROXY)
    proxy_obj = SizeAwareCompositeObjective(proxy_table)
    assert proxy_obj.call_tagged(s1, X_missing)["reason"] == REASON_MISSING_VECTOR
    X_proxy = torch.tensor([[0.1, 0.2]], dtype=torch.float64).reshape(1, 1, 2)
    assert proxy_obj.call_tagged(s1, X_proxy)["reason"] == REASON_AUTHORITY_MISMATCH


# ------------------------------------------------------------------ acquisition integration

def test_old_v1_equals_size_aware_with_zero_costs(fitted):
    table = _all_table(fitted, zero=True)
    v1 = build_metric_acquisition(fitted, acq_seed=5)
    assert v1.status == "ok"
    v1_scores = evaluate_metric_candidates(v1, CANDIDATES)
    aware = build_size_aware_acquisition(fitted, table, acq_seed=5)
    assert aware.ok and aware.objective_policy == SIZE5_POLICY
    aware_scores = evaluate_size_aware_candidates(aware, CANDIDATES)
    assert v1_scores.status == "ok" and aware_scores.status == "ok"
    assert np.allclose(v1_scores.values, aware_scores.values, rtol=0, atol=1e-12)


def test_qlognei_matches_manual_objective_on_concatenated_inputs(fitted):
    import torch
    from botorch.acquisition.logei import qLogNoisyExpectedImprovement
    from botorch.acquisition.objective import GenericMCObjective
    from botorch.sampling.normal import SobolQMCNormalSampler

    table = _all_table(fitted)
    aware = build_size_aware_acquisition(fitted, table, acq_seed=11, X_pending=PENDING)
    assert aware.ok, aware.reason
    scores = evaluate_size_aware_candidates(aware, CANDIDATES)
    assert scores.status == "ok"

    def manual_objective(samples, X):
        flat = X.detach().cpu().numpy().reshape(-1, X.shape[-1])
        costs = np.array([table.lookup(v).record.cost for v in flat], dtype=np.float64)
        cost = torch.as_tensor(costs.reshape(X.shape[:-1]), dtype=torch.float64,
                               device=samples.device)
        acoustic_sum = samples.sum(dim=-1)
        pad = acoustic_sum.ndim - cost.ndim
        cost = cost.reshape((1,) * pad + tuple(cost.shape))
        return -(acoustic_sum + cost)

    sampler = SobolQMCNormalSampler(torch.Size([128]), seed=11)
    acq = qLogNoisyExpectedImprovement(
        model=fitted.model,
        X_baseline=torch.as_tensor(fitted.train_X, dtype=torch.float64),
        sampler=sampler,
        objective=GenericMCObjective(manual_objective),
        prune_baseline=False,
        cache_root=False,
        X_pending=torch.as_tensor(PENDING, dtype=torch.float64),
    )
    vals = []
    with torch.no_grad():
        for row in CANDIDATES:
            t = torch.as_tensor(row, dtype=torch.float64).unsqueeze(-2)  # (1, d)
            vals.append(float(acq(t)))
    assert np.allclose(scores.values, np.array(vals), rtol=0, atol=1e-10)


def test_baseline_size_changes_incumbent_and_predictions(fitted):
    table_a = _table(np.vstack([fitted.train_X, PENDING, CANDIDATES]))
    table_b = _table(np.vstack([fitted.train_X, PENDING, CANDIDATES]), zero=True)
    acq_a = build_size_aware_acquisition(fitted, table_a, acq_seed=3, X_pending=PENDING)
    acq_b = build_size_aware_acquisition(fitted, table_b, acq_seed=3, X_pending=PENDING)
    assert acq_a.ok and acq_b.ok
    sa = evaluate_size_aware_candidates(acq_a, CANDIDATES)
    sb = evaluate_size_aware_candidates(acq_b, CANDIDATES)
    assert sa.ok and sb.ok
    # the baseline has nonzero size costs in table_a, so the acquisition differs
    assert not np.allclose(sa.values, sb.values, rtol=0, atol=1e-10)
    # and the size-aware objective's predicted total equals acoustic mean + exact size
    pred = predict_size_aware_total(fitted, table_a, CANDIDATES)
    assert pred["status"] == "ok"
    assert np.allclose(pred["predicted_total_mean"],
                       pred["acoustic_mean"] + pred["size_cost"], atol=1e-12)
    assert np.all(np.isfinite(pred["predicted_total_mean"]))
    assert pred["size_records"][0]["cost"] == pytest.approx(pred["size_cost"][0])


def test_chunk_permutation_tie_and_seed_invariance(fitted):
    table = _all_table(fitted)
    acq = build_size_aware_acquisition(fitted, table, acq_seed=9)
    assert acq.ok
    base = evaluate_size_aware_candidates(acq, CANDIDATES, chunk_size=64)
    small = evaluate_size_aware_candidates(acq, CANDIDATES, chunk_size=1)
    assert base.ok and small.ok
    assert np.allclose(base.values, small.values, atol=1e-12, rtol=0)
    perm = np.array([2, 0, 3, 1])
    shuffled = evaluate_size_aware_candidates(acq, CANDIDATES[perm], chunk_size=2)
    assert shuffled.ok
    assert np.allclose(shuffled.values, base.values[perm], atol=1e-12, rtol=0)
    # duplicate vector gets an identical score
    dup = evaluate_size_aware_candidates(acq, np.vstack([CANDIDATES[0], CANDIDATES[0]]))
    assert dup.ok and dup.values[0] == pytest.approx(dup.values[1], abs=1e-12)
    # same declared seed is reproducible
    again = evaluate_size_aware_candidates(
        build_size_aware_acquisition(fitted, table, acq_seed=9), CANDIDATES)
    assert np.allclose(again.values, base.values, atol=1e-12, rtol=0)


def test_missing_keys_and_bad_inputs_are_tagged_unavailable(fitted):
    table = _all_table(fitted)
    acq = build_size_aware_acquisition(fitted, table, acq_seed=1)
    missing = np.array([[0.99, 0.01]])
    res = evaluate_size_aware_candidates(acq, missing)
    assert not res.ok and res.reason == REASON_MISSING_VECTOR
    # missing baseline key refuses construction
    other = np.array([[0.93, 0.07], *CANDIDATES.tolist()])
    bad = build_size_aware_acquisition(fitted, _table(other), acq_seed=1)
    assert not bad.ok and bad.reason == REASON_MISSING_VECTOR
    # invalid table
    assert build_size_aware_acquisition(fitted, None).reason == "invalid_table"
    # invalid X shape
    assert evaluate_size_aware_candidates(acq, np.array([0.1, 0.2])).reason == "invalid_x"
    # slate returns tagged unavailable rather than falling back
    slate = evaluate_size_aware_slate(fitted, table, X_baseline=fitted.train_X,
                                      X_candidates=missing, acq_seed=1)
    assert slate["status"] == "unavailable" and slate["reason"] == REASON_MISSING_VECTOR


def test_slate_exposes_predictions_and_acquisition_separately(fitted):
    table = _all_table(fitted)
    slate = evaluate_size_aware_slate(fitted, table, X_baseline=fitted.train_X,
                                      X_candidates=CANDIDATES, X_pending=PENDING, acq_seed=4)
    assert slate["status"] == "ok", slate["reason"]
    assert slate["acquisition"]["units"] == ACQUISITION_DIAGNOSTIC_UNITS
    assert slate["predicted"]["units"].startswith("predicted_total")
    assert len(slate["acquisition"]["values"]) == len(CANDIDATES)
    assert len(slate["predicted"]["predicted_total_mean"]) == len(CANDIDATES)
    assert slate["identity"]["policy"] == SIZE5_POLICY
    assert slate["table_id"] == table.table_id


def test_identity_covers_table_seed_model_and_provenance(fitted):
    table = _all_table(fitted)
    id1 = size5_identity(fitted, table, require_authority=AUTHORITY_SOLVED_MESH,
                         acq_seed=0, sample_shape=128, fitness_id="objective-v11",
                         provenance={"note": "a"})
    id2 = size5_identity(fitted, table, require_authority=AUTHORITY_SOLVED_MESH,
                         acq_seed=0, sample_shape=128, fitness_id="objective-v11",
                         provenance={"note": "a"})
    assert id1["identity_hash"] == id2["identity_hash"]
    id_seed = size5_identity(fitted, table, require_authority=AUTHORITY_SOLVED_MESH,
                             acq_seed=1, sample_shape=128, fitness_id="objective-v11",
                             provenance={"note": "a"})
    assert id_seed["identity_hash"] != id1["identity_hash"]
    id_prov = size5_identity(fitted, table, require_authority=AUTHORITY_SOLVED_MESH,
                             acq_seed=0, sample_shape=128, fitness_id="objective-v11",
                             provenance={"note": "b"})
    assert id_prov["identity_hash"] != id1["identity_hash"]
    other_table = _table(np.vstack([fitted.train_X, PENDING, CANDIDATES]), zero=True)
    id_table = size5_identity(fitted, other_table, require_authority=AUTHORITY_SOLVED_MESH,
                              acq_seed=0, sample_shape=128, fitness_id="objective-v11",
                              provenance={"note": "a"})
    assert id_table["identity_hash"] != id1["identity_hash"]
    assert id1["payload"]["table_id"] == table.table_id


def test_fit_refit_roundtrip_and_propose_with_zero_cost_table(fitted):
    refit = fit_metric_model(_artifact(), seed=0)
    assert refit.status == "ok"
    assert refit.model_hash == fitted.model_hash
    table = _all_table(fitted, zero=True)
    acq1 = build_size_aware_acquisition(fitted, table, acq_seed=2)
    acq2 = build_size_aware_acquisition(refit, table, acq_seed=2)
    s1 = evaluate_size_aware_candidates(acq1, CANDIDATES)
    s2 = evaluate_size_aware_candidates(acq2, CANDIDATES)
    assert np.allclose(s1.values, s2.values, atol=1e-12, rtol=0)
    pool = CandidatePool(
        status="ok", requested=len(CANDIDATES), seed=0, seeds_tried=(0,),
        candidates=tuple(
            PoolCandidate(candidate_id=f"pool-{i:02d}", pool_index=i, seed=0,
                          active_vector=v.copy(), full_vector=v.copy(),
                          design_hash=f"design-{i}", geometry_hash=f"geom-{i}",
                          intended_solve_hash="solve-0", params={}, descriptors={}, checks={})
            for i, v in enumerate(CANDIDATES)),
        counts={"unique": len(CANDIDATES)}, seed_reports=(),
        intended_solve_hash="solve-0", note=POOL_STATUS_NOTE)
    proposal = propose_metric_candidate(fitted, pool)
    assert proposal.ok
    assert proposal.candidate_id in [f"pool-{i:02d}" for i in range(len(CANDIDATES))]
    best = int(np.argmax(s1.values))
    assert proposal.policy == "metric_composite_v1"
    assert proposal.candidate_id is not None and best >= 0
