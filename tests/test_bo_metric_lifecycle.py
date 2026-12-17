"""C9 end-to-end CPU orchestration test for the experimental composite policy."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("torch")
pytest.importorskip("gpytorch")
pytest.importorskip("botorch")
pytest.importorskip("linear_operator")

from hornlab_search.bo import metric_lifecycle as ml  # noqa: E402
from hornlab_search.bo.metric_size_prediction import canonical_size_penalty_per_sample  # noqa: E402

SOFT = {"weight": 1.0, "tolerance": 0.05}


def _identity(fitness="", brief="bh", source="beat_cpu"):
    return {
        "brief_content_hash": brief, "objective_version": 11, "fitness_id": fitness,
        "source": source, "fidelity": "screen", "mode": "screen",
        "family": "synthetic", "family_implementation": "impl",
        "active_keys": ["x0", "x1"],
        "encoding_transform": "transform",
        "bounds_identity": "bounds", "bounds": {
            "x0": {"lo": 0.0, "hi": 1.0, "log": False, "search": True},
            "x1": {"lo": 0.0, "hi": 1.0, "log": False, "search": True}},
        "soft_penalty": SOFT, "mesh_spec_hash": "m", "solve_spec_hash": "s",
        "grid_signature": "g", "library_pins": "p",
    }


def _make_row(i, x, *, prefix="t", ts=0):
    x = np.asarray(x, dtype=float)
    u = float(0.85 + 0.5 * x[0] + 0.2 * x[1])
    comps = [0.2 + 0.3 * x[0] + 0.1 * x[1] + 0.02 * j for j in range(6)]
    cost = float(canonical_size_penalty_per_sample(np.array([u]), SOFT)[0])
    return {
        "physical_id": f"{prefix}-{i}", "design_hash": f"{prefix}d{i}",
        "vector": x, "acoustic_components": comps, "total": float(sum(comps) + cost),
        "size_cost": cost, "size_utilization": u,
        "width_mm": 500.0 * u, "height_mm": 400.0, "depth_mm": 300.0,
        "soft_penalty": SOFT, "mesh_hash": f"m{i}", "solve_hash": f"s{i}",
        "created_utc": f"2026-12-10T00:00:{ts + i:02d}Z", "mode": "screen", "ok": True,
        "objective_version": 11, "fitness_id": "",
    }


def _train_rows(n=12, seed=1):
    rng = np.random.default_rng(seed)
    X = rng.uniform(0.05, 0.55, (n, 2))
    return [_make_row(i, X[i]) for i in range(n)]


def _pool(n=10, seed=7):
    rng = np.random.default_rng(seed)
    pool = []
    for i in range(n):
        x = rng.uniform(0.65, 0.98, 2)
        u = float(0.9 + 0.5 * x[0] + 0.2 * x[1])
        pool.append({"candidate_id": f"c{i}", "design_hash": f"pd{i}",
                     "vector": x, "params": {"x": x.tolist()},
                     "size_authority": "solved_mesh_bbox",
                     "size_utilization": u, "width_mm": 500.0 * u,
                     "height_mm": 400.0, "depth_mm": 300.0})
    return pool


def _fake_evaluator(proposal):
    x = np.asarray(proposal["x"], dtype=float)
    obs = _make_row(0, x, prefix="e", ts=30)
    obs["physical_id"] = f"phys-{proposal['design_hash']}"
    obs["design_hash"] = proposal["design_hash"]
    obs["fitness_id"] = ""
    obs["objective_version"] = 11
    obs["policy"] = ml.EXPERIMENTAL_POLICY_ID
    return obs


def _engine(tmp_path, identity=None, **kw):
    return ml.MetricCompositeOptimizer(
        identity=identity or _identity(), soft_penalty=SOFT,
        journal_path=tmp_path / "proposal_journal.jsonl",
        state_path=tmp_path / "state.json", out_dir=tmp_path, **kw)


def test_end_to_end_propose_dispatch_ingest_refit_resume_and_stale(tmp_path):
    train = _train_rows()
    eng = _engine(tmp_path)
    eng.load_state()
    fit = eng.fit(train)
    assert fit["status"] == "ok" and fit["n"] == 12
    eng.set_train_rows(train)
    pool = _pool()
    entry = eng.propose(pool)
    assert entry["policy"] == ml.EXPERIMENTAL_POLICY_ID
    assert entry["size_authority"] == "solved_mesh_bbox"
    assert entry["predicted"]["predicted_total_mean"] > 0.0
    assert "qLogNEI" in entry["acquisition"]["units"]
    assert entry["acquisition"]["n_candidates"] == len(pool)
    assert entry["design_hash"].startswith("pd")
    # unauthorized dispatch refuses before any evaluator call
    called = []
    with pytest.raises(ml.LifecycleRefusal) as exc:
        eng.dispatch(entry, lambda p: called.append(p) or _fake_evaluator(p))
    assert exc.value.reason == "dispatch_not_authorized" and called == []
    # authorized dispatch through the deterministic fake evaluator
    obs = eng.dispatch(entry, _fake_evaluator, authorized=True)
    res = eng.ingest(obs)
    assert res["status"] == "accepted" and res["accepted_since_refit"] == 1
    assert res["refit_required"] is False
    with pytest.raises(ml.LifecycleRefusal) as eref:
        eng.refit(train)
    assert eref.value.reason == "refit_before_policy_threshold"
    # duplicate physical observation is rejected once accepted
    dup = eng.ingest(obs)
    assert dup["status"] == "duplicate" and dup["accepted_since_refit"] == 1
    # cached / failed / verify rows excluded from accepted count
    for extra, status in (({"cached": True}, "cached_row"), ({"ok": False}, "failed_row"),
                          ({"mode": "verify"}, "verify_row")):
        o = _fake_evaluator({"x": [0.71, 0.72], "design_hash": "ignored"})
        o.update(extra)
        o["physical_id"] = f"excl-{status}"
        r = eng.ingest(o)
        assert r["status"] == "excluded" and r["reason"] == status
    assert eng.state["accepted_since_refit"] == 1
    # propose next; then simulate interruption after journal append but before state write
    entry2 = eng.propose(pool, train_rows=train)
    assert entry2["design_hash"] != entry["design_hash"]
    st_before = eng.state_path.read_text(encoding="utf-8")
    eng.state["issued"] = [e for e in eng.state["issued"]
                           if e["proposal_index"] != entry2["proposal_index"]]
    eng.state["proposal_index"] = entry2["proposal_index"]
    eng.state_path.write_text(__import__("json").dumps(eng.state), encoding="utf-8")
    # resumed engine recovers the journal proposal and reports resolve_pending
    eng2 = _engine(tmp_path)
    resumed = eng2.resume(train)
    assert resumed["action"] == "resolve_pending"
    assert resumed["proposal_index"] == 2
    recovered = [e for e in eng2.state["issued"] if e.get("recovered_from_journal")]
    assert len(recovered) == 1 and recovered[0]["design_hash"] == entry2["design_hash"]
    # ingest the pending observation after resume, then 3 more to reach refit threshold
    eng2.fit(train)
    o2 = _fake_evaluator(entry2)
    assert eng2.ingest(o2)["status"] == "accepted"
    # refit threshold policy: 4 accepted unique screen rows (currently 2 -> add 2)
    for k in range(2):
        x = np.array([0.60 + 0.05 * k, 0.70 + 0.02 * k])
        o = _make_row(k, x, prefix="n", ts=40)
        o["physical_id"] = f"new-{k}"
        o["fitness_id"] = ""
        o["objective_version"] = 11
        r = eng2.ingest(o)
    assert eng2.state["accepted_since_refit"] == 4
    assert eng2.state["refit_required"] is True
    assert eng2.resume(train)["action"] == "refit_required"
    combined = eng2.accepted_rows(train)
    rr = eng2.refit(combined)
    assert rr["status"] == "ok" and rr["refit_index"] == 1
    assert eng2.state["accepted_since_refit"] == 0 and eng2.state["refit_required"] is False
    # stale identity / policy / size changed after state exists -> refused
    with pytest.raises(ml.LifecycleRefusal) as eid:
        _engine(tmp_path, identity=_identity(fitness="home_w1_v1")).load_state()
    assert eid.value.reason == "stale_identity"
    with pytest.raises(ml.LifecycleRefusal) as esp:
        ml.MetricCompositeOptimizer(
            identity=_identity(), soft_penalty={"weight": 2.0, "tolerance": 0.05},
            journal_path=tmp_path / "proposal_journal.jsonl",
            state_path=tmp_path / "state.json").load_state()
    assert esp.value.reason == "stale_size_policy"
    # journal with a foreign policy is refused on resume
    jpath = tmp_path / "proposal_journal.jsonl"
    with jpath.open("a", encoding="utf-8") as fh:
        fh.write('{"schema":"optimizer-benchmark-journal-v1","event":"proposed",'
                 '"record_id":"x","policy":"scalar","algorithm":"x","proposal_index":99,'
                 '"seed":0}\n')
    with pytest.raises(ml.LifecycleRefusal) as ej:
        _engine(tmp_path).load_state()
    assert ej.value.reason == "journal_policy_mismatch"


def test_experimental_policy_conditional_admission_keeps_legacy_guards():
    from hornlab_search.search.campaign_size_policy import require_new_campaign
    cfg = SimpleNamespace(objective_version=11, brief={
        "envelope": {"enforce": False, "max_utilization": 1.30, "sanity_max_mm": 1200.0,
                     "soft_penalty": {"weight": 1.0, "tolerance": 0.05}}})
    info = require_new_campaign(cfg, optimizer=ml.EXPERIMENTAL_POLICY_ID)
    assert info["soft_penalty"] == SOFT
    # legacy metric_composite_v1 and pareto remain refused with soft penalty
    from hornlab_search.config import ConfigError
    for old in ("metric_composite_v1", "pareto"):
        with pytest.raises(ConfigError):
            require_new_campaign(cfg, optimizer=old)
    # experimental route requires the resolved soft penalty
    cfg_nosoft = SimpleNamespace(objective_version=11, brief={"envelope": {
        "enforce": False, "max_utilization": 1.30, "sanity_max_mm": 1200.0}})
    with pytest.raises(ConfigError):
        require_new_campaign(cfg_nosoft, optimizer=ml.EXPERIMENTAL_POLICY_ID)
    assert ml.experimental_policy_admitted(cfg)["admitted"] is True
