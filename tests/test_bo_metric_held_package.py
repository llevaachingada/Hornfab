"""C6 held release package: dry-run/refusal, integrity, resume and refit policy (CPU)."""
from __future__ import annotations

import copy

import numpy as np
import pytest

from hornlab_search.bo import metric_held_package as hp
from hornlab_search.bo.metric_size_authority import (
    AUTHORITY_SOLVED_MESH,
    build_cost_table,
    record_from_measured_size,
)

SOFT = {"weight": 1.0, "tolerance": 0.05}
VECTORS = [np.array([0.1 + 0.05 * i, 0.2 + 0.03 * i]) for i in range(6)]


def _table(vectors):
    recs = []
    for i, v in enumerate(vectors):
        u = 1.0 + 0.2 * i / 10.0
        rec = {"status": "mesh_measured", "source": "solved_mesh_bbox",
               "accuracy": "mesh_bounds", "width_mm": 500.0 * u, "height_mm": 400.0,
               "depth_mm": 300.0, "max_utilization": u}
        recs.append(record_from_measured_size(
            vector=v, size_record=rec, soft_penalty=SOFT, design_hash=f"d{i}",
            mesh_hash=f"m{i}", observation_id=f"p{i}", authority=AUTHORITY_SOLVED_MESH))
    return build_cost_table(recs, soft_penalty=SOFT)


def _package(**over):
    table = over.pop("table", None) or _table(VECTORS)
    candidates = [{"candidate_id": f"c{i}", "vector": v, "predicted_total": 2.0 + 0.1 * i}
                  for i, v in enumerate(VECTORS)]
    kwargs = dict(
        cohort_identity={"brief_content_hash": "b" * 12, "run_id": "r1"},
        cost_table=table, fitness_id="objective-v11",
        objective_identity={"policy": "metric-size5-v1", "soft_penalty": SOFT},
        candidates=candidates, config_hash="cfg", code_hash="code-v1",
        provenance={"source": "test"})
    kwargs.update(over)
    return hp.build_held_package(**kwargs)


def test_build_package_is_held_never_canary_and_deterministic_order():
    pkg = _package()
    assert pkg["status"] == hp.HELD_STATUS == "HELD_FOR_SENIOR_REVIEW"
    assert pkg["execution_authorized"] is False
    assert pkg["backend_calls_allowed"] == 0
    assert pkg["policy_label"] == "metric-size5-v1"
    assert pkg["refit_policy"] == {"every_accepted_unique_screen_observations": 4}
    ids = [c["candidate_id"] for c in pkg["candidates"]]
    totals = [c["predicted_total"] for c in pkg["candidates"]]
    assert totals == sorted(totals)
    assert ids == [f"c{i}" for i in range(6)]
    assert "APPROVED_FOR_CANARY" not in pkg["status"]
    # candidate without a measured cost refuses
    with pytest.raises(ValueError):
        _package(candidates=[{"candidate_id": "bad", "vector": np.array([9.0, 9.0])}])
    with pytest.raises(ValueError):
        _package(policy_label="metric_composite_v1")


def test_dry_run_zero_backend_calls_and_execute_always_refuses():
    pkg = _package()
    dry = hp.dry_run(pkg)
    assert dry["status"] == "dry_run_ok"
    assert dry["backend_calls"] == 0 and dry["would_execute"] is False and dry["held"] is True
    assert "not APPROVED_FOR_CANARY" in dry["approval_label"]
    ex = hp.execute_held(pkg)
    assert ex["status"] == "refused"
    assert ex["backend_calls"] == 0 and ex["solver_called"] is False
    assert "held_release_requires_owner_authorization" in ex["reason"]
    # tampered package id refuses before anything
    bad = copy.deepcopy(pkg)
    bad["cohort_identity"]["run_id"] = "other"
    assert hp.dry_run(bad)["reason"] == "package_checksum_mismatch"
    assert hp.execute_held(bad)["status"] == "refused"
    # tampered table refuses
    bad2 = copy.deepcopy(pkg)
    bad2["cost_table"]["records"][0]["cost"] = 999.0
    # recompute package checksum so only the table checksum check catches it
    import hashlib
    body = {k: v for k, v in bad2.items() if k != "package_id"}
    bad2["package_id"] = hashlib.sha256(hp.canonical_json(body).encode()).hexdigest()
    assert hp.verify_package(bad2)["reason"] == "table_checksum_mismatch"
    # stale code identity refuses
    assert hp.dry_run(pkg, current_code_hash="other-code")["reason"] == "stale_code_or_package"
    assert hp.dry_run(pkg, current_code_hash="code-v1")["status"] == "dry_run_ok"
    # execution_authorized tampering refuses
    bad3 = copy.deepcopy(pkg)
    bad3["execution_authorized"] = True
    body = {k: v for k, v in bad3.items() if k != "package_id"}
    bad3["package_id"] = hashlib.sha256(hp.canonical_json(body).encode()).hexdigest()
    assert hp.verify_package(bad3)["reason"] == "execution_authorization_must_be_absent"
    # table_from_dict reconstructs identical checksum
    t = hp.table_from_dict(pkg["cost_table"])
    assert t.table_id == pkg["table_checksum"]


def test_resume_unique_physical_id_and_exclusions():
    pkg = _package()
    state = hp.new_state(pkg)
    v0 = VECTORS[0]
    obs = {"physical_id": "phys-1", "mode": "screen", "vector": v0, "total": 2.0}
    assert hp.record_observation(state, obs)["status"] == "accepted"
    # exact accepted physical ID once: duplicate does not double count
    r2 = hp.record_observation(state, obs)
    assert r2["status"] == "duplicate"
    assert len(state["accepted"]) == 1 and state["accepted_since_refit"] == 1
    # conflicting duplicate quarantines
    conflict = dict(obs, vector=VECTORS[1])
    r3 = hp.record_observation(state, conflict)
    assert r3["status"] == "refused" and r3["reason"] == "conflicting_duplicate_physical_id"
    assert state["accepted"] == []
    # cached / failed / verify excluded from accepted count
    for mode, extra in (("screen", {"cached": True}), ("verify", {}), ("screen", {"ok": False})):
        o = {"physical_id": f"p-{mode}-{extra}", "mode": mode, "vector": VECTORS[2], **extra}
        res = hp.record_observation(state, o)
        assert res["status"] == "excluded"
    assert state["accepted_since_refit"] == 0 and not state["accepted"]


def test_resume_interruption_before_and_after_pointer_and_refit_policy():
    pkg = _package()
    state = hp.new_state(pkg)
    # first deterministic proposal
    r = hp.resume_state(pkg, state)
    assert r["status"] == "ok" and r["action"] == "propose"
    cand = r["candidate_id"]
    state = hp.mark_proposed(state, candidate_id=cand, vector_digest=r["vector_digest"])
    # interrupted before pointer publication
    before = hp.resume_state(pkg, state)
    assert before["action"] == "resolve_pending_before_pointer"
    # deterministic next proposal after pointer published (pending stays excluded)
    state = copy.deepcopy(state)
    hp.mark_pointer_published(state)
    after = hp.resume_state(pkg, state)
    assert after["action"] == "propose" and after["candidate_id"] != cand
    # candidate vector mismatch is refused
    vecs = {f"c{i}": VECTORS[i] for i in range(6)}
    vecs[cand] = np.array([0.99, 0.99])  # wrong snapshot vector
    # cand not selected next; test fresh state selecting cand with corrupted mapping
    fresh = hp.new_state(pkg)
    badvecs = {"c0": np.array([0.99, 0.99])}
    bad = hp.resume_state(pkg, fresh, candidate_vectors=badvecs)
    assert bad["status"] == "refused" and bad["reason"] == "candidate_vector_snapshot_mismatch"
    # state cost-table mismatch / changed identity refused
    s2 = copy.deepcopy(state)
    s2["table_checksum"] = "other"
    assert hp.resume_state(pkg, s2)["reason"] == "candidate_cost_table_mismatch"
    s3 = copy.deepcopy(state)
    s3["objective_identity"] = {"policy": "changed"}
    assert hp.resume_state(pkg, s3)["reason"] == "identity_changed:objective_or_size"
    s4 = copy.deepcopy(state)
    s4["fitness_id"] = "other"
    assert hp.resume_state(pkg, s4)["reason"] == "identity_changed:fitness"
    # stale package/code refused through resume
    assert hp.resume_state(pkg, state, current_code_hash="other")["reason"] == "stale_code_or_package"


def test_refit_every_four_accepted_unique_screen_observations():
    pkg = _package()
    state = hp.new_state(pkg)
    for i in range(3):
        hp.record_observation(state, {"physical_id": f"u{i}", "mode": "screen",
                                      "vector": VECTORS[i], "total": 2.0 + i})
    assert state["accepted_since_refit"] == 3
    assert hp.resume_state(pkg, state)["action"] == "propose"
    assert hp.mark_refit(state)["status"] == "refused"
    hp.record_observation(state, {"physical_id": "u3", "mode": "screen",
                                  "vector": VECTORS[3], "total": 5.0})
    # cached/verify do not count
    hp.record_observation(state, {"physical_id": "cached", "mode": "screen", "cached": True,
                                  "vector": VECTORS[4]})
    hp.record_observation(state, {"physical_id": "verify", "mode": "verify",
                                  "vector": VECTORS[4]})
    assert state["accepted_since_refit"] == 4
    r = hp.resume_state(pkg, state)
    assert r["action"] == "refit_required"
    mr = hp.mark_refit(state)
    assert mr["status"] == "ok"
    state = mr["state"]
    assert state["accepted_since_refit"] == 0 and state["refit_index"] == 1
    # next proposal deterministic and skips accepted vectors
    r1 = hp.resume_state(pkg, state)
    r2 = hp.resume_state(pkg, state)
    assert r1["action"] == "propose" and r1["candidate_id"] == r2["candidate_id"]
    assert r1["candidate_id"] == "c4"
