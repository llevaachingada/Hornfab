"""Held release package for size-aware metric proposals (work order C6).

This is a research-only sidecar package: it is never an approved canary and contains no path
that can call a solver or BEM backend.  ``dry_run`` reports zero backend calls; ``execute_held``
always refuses before any backend because production release requires a senior/owner decision.

The package freezes: policy label, cohort/identity fields, exact candidate cost table snapshot
(checksum), candidate order (with predicted totals), fitness/objective identity, code identity
and the original refit policy (every four accepted unique screen observations).  Resume logic
handles accepted-ID uniqueness, cached/failed/verify exclusion, interruption before/after
pointer publication, stale code/package, changed fitness/size and snapshot-bound costs.
"""
from __future__ import annotations

import copy
import hashlib
import json
import time
from typing import Any, Mapping, Sequence

import numpy as np

from .metric_size_authority import (
    AUTHORITY_SOLVED_MESH,
    CandidateCostTable,
    CostRecord,
    build_cost_table,
    vector_digest,
)

SCHEMA = "metric-size5-held-package-v1"
HELD_STATUS = "HELD_FOR_SENIOR_REVIEW"
POLICY_LABEL = "metric-size5-v1"
REFIT_EVERY_ACCEPTED = 4
STATE_SCHEMA = "metric-size5-held-state-v1"
DEFAULT_CODE_FILES = (
    "hornlab_search/bo/metric_size_parity.py",
    "hornlab_search/bo/metric_size_authority.py",
    "hornlab_search/bo/metric_size_acquisition.py",
    "hornlab_search/bo/metric_objective.py",
    "hornlab_search/bo/metric_held_package.py",
)


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False, default=float)


def code_identity(*, files: Sequence[str] = DEFAULT_CODE_FILES, root=None) -> str:
    """Hash of the canonical source files implementing the research route."""
    from pathlib import Path
    base = Path(root) if root is not None else Path(__file__).resolve().parents[2]
    h = hashlib.sha256()
    for rel in files:
        p = base / rel
        data = p.read_bytes().replace(b"\r\n", b"\n") if p.exists() else b"<missing>"
        h.update(len(rel).to_bytes(4, "big"))
        h.update(rel.encode())
        h.update(len(data).to_bytes(8, "big"))
        h.update(data)
    return h.hexdigest()


def table_from_dict(payload: Mapping) -> CandidateCostTable:
    """Rebuild an immutable table from its snapshot (validates checksum deterministically)."""
    records = []
    for item in payload.get("records") or ():
        records.append(CostRecord(
            vector_digest=str(item["vector_digest"]),
            design_hash=str(item.get("design_hash") or ""),
            mesh_hash=str(item.get("mesh_hash") or ""),
            authority=str(item["authority"]),
            width_mm=item.get("width_mm"), height_mm=item.get("height_mm"),
            depth_mm=item.get("depth_mm"), utilization=item.get("utilization"),
            cost=item.get("cost"), soft_penalty=item.get("soft_penalty"),
            size_policy_id=str(item.get("size_policy_id") or ""),
            size_descriptor_id=str(item.get("size_descriptor_id") or ""),
            observation_id=str(item.get("observation_id") or ""),
            notes=str(item.get("notes") or "")))
    block = payload.get("soft_penalty")
    try:
        return build_cost_table(records, soft_penalty=block)
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"invalid held cost table snapshot: {exc}") from exc


def build_held_package(*, cohort_identity: Mapping, cost_table: CandidateCostTable,
                       fitness_id: str, objective_identity: Mapping,
                       candidates: Sequence[Mapping] = (),
                       config_hash: str = "", code_hash: str | None = None,
                       provenance: Mapping | None = None,
                       policy_label: str = POLICY_LABEL) -> dict:
    """Build the versioned held package.  Status is always HELD_FOR_SENIOR_REVIEW."""
    if policy_label != POLICY_LABEL:
        raise ValueError(f"held package supports only {POLICY_LABEL!r}, got {policy_label!r}")
    if not isinstance(cost_table, CandidateCostTable):
        raise TypeError("cost_table must be a CandidateCostTable")
    candidate_list = []
    for i, cand in enumerate(candidates):
        if cand.get("vector") is None:
            raise ValueError(f"candidate {i} must carry its normalised vector for reproduction")
        vec = np.asarray(cand["vector"], dtype=np.float64).reshape(-1)
        hit = cost_table.lookup(vec)
        if not hit.ok:
            raise ValueError(f"candidate {cand.get('candidate_id', i)!r} has no exact cost: "
                             f"{hit.reason}")
        if cand.get("predicted_total") is None:
            raise ValueError(f"candidate {cand.get('candidate_id', i)!r} requires a "
                             "predicted_total (None is not a reproducible proposal)")
        candidate_list.append({
            "candidate_id": str(cand.get("candidate_id", f"cand-{i:03d}")),
            "vector": [float(v) for v in vec],
            "vector_digest": hit.record.vector_digest,
            "params": copy.deepcopy(cand.get("params")),
            "predicted_total": float(cand["predicted_total"]),
            "predicted_acoustic_mean": (None if cand.get("predicted_acoustic_mean") is None
                                        else float(cand["predicted_acoustic_mean"])),
            "size_cost": float(hit.record.cost),
            "size_authority": hit.record.authority,
            "acquisition": copy.deepcopy(cand.get("acquisition")),
        })
    # frozen deterministic order: predicted_total then candidate_id
    candidate_list.sort(key=lambda c: (c["predicted_total"] is None,
                                       c["predicted_total"] if c["predicted_total"] is not None
                                       else 0.0, c["candidate_id"]))
    payload = {
        "schema": SCHEMA,
        "status": HELD_STATUS,
        "policy_label": POLICY_LABEL,
        "execution_authorized": False,
        "backend_calls_allowed": 0,
        "note": ("HELD release for senior review; not APPROVED_FOR_CANARY; no production "
                 "adoption, no solver execution and no environment bypass"),
        "cohort_identity": dict(cohort_identity),
        "fitness_id": str(fitness_id),
        "objective_identity": dict(objective_identity),
        "config_hash": str(config_hash),
        "code_hash": str(code_hash if code_hash is not None else code_identity()),
        "cost_table": dict(cost_table.to_dict()),
        "table_checksum": cost_table.table_id,
        "candidates": candidate_list,
        "refit_policy": {"every_accepted_unique_screen_observations": REFIT_EVERY_ACCEPTED},
        "provenance": dict(provenance or {}),
        "created_unix": float(time.time()),
    }
    package = dict(payload)
    package["package_id"] = hashlib.sha256(canonical_json(payload).encode()).hexdigest()
    return package


def verify_package(package: Mapping, *, current_code_hash: str | None = None) -> dict:
    """Integrity and hold checks; returns ``(ok, reason, detail)`` in a dict."""
    if not isinstance(package, Mapping) or package.get("schema") != SCHEMA:
        return {"ok": False, "reason": "invalid_schema"}
    body = {k: v for k, v in package.items() if k != "package_id"}
    expected = hashlib.sha256(canonical_json(body).encode()).hexdigest()
    if package.get("package_id") != expected:
        return {"ok": False, "reason": "package_checksum_mismatch"}
    if package.get("status") != HELD_STATUS:
        return {"ok": False, "reason": "not_a_held_package"}
    if package.get("execution_authorized") is not False \
            or int(package.get("backend_calls_allowed") or 0) != 0:
        return {"ok": False, "reason": "execution_authorization_must_be_absent"}
    try:
        table = table_from_dict(package.get("cost_table") or {})
    except ValueError as exc:
        # Tampered/inconsistent table content never matches the frozen checksum.
        return {"ok": False, "reason": "table_checksum_mismatch", "detail": str(exc)}
    if table.table_id != package.get("table_checksum"):
        return {"ok": False, "reason": "table_checksum_mismatch"}
    by_digest = {r.vector_digest: r for r in table.records}
    ids = [str(c.get("candidate_id")) for c in package.get("candidates") or ()]
    if len(ids) != len(set(ids)):
        return {"ok": False, "reason": "duplicate_candidate_id"}
    for cand in package.get("candidates") or ():
        digest = str(cand.get("vector_digest") or "")
        if cand.get("vector") is None or cand.get("predicted_total") is None:
            return {"ok": False, "reason": "candidate_not_reproducible",
                    "detail": f"candidate {cand.get('candidate_id')!r} lacks vector or "
                              f"predicted_total"}
        try:
            actual_digest = vector_digest(np.asarray(cand["vector"], dtype=np.float64))
        except (TypeError, ValueError):
            actual_digest = ""
        if actual_digest != digest:
            return {"ok": False, "reason": "candidate_vector_digest_mismatch"}
        rec = by_digest.get(digest)
        if rec is None or rec.cost is None:
            return {"ok": False, "reason": "candidate_cost_table_mismatch",
                    "detail": f"candidate {cand.get('candidate_id')!r} not bound to table"}
        if cand.get("size_cost") is not None and abs(
                float(cand["size_cost"]) - float(rec.cost)) > 1e-9 * max(1.0, abs(rec.cost)):
            return {"ok": False, "reason": "candidate_cost_table_mismatch",
                    "detail": f"candidate {cand.get('candidate_id')!r} cost differs from table"}
    if current_code_hash is not None and str(current_code_hash) != str(package.get("code_hash")):
        return {"ok": False, "reason": "stale_code_or_package"}
    return {"ok": True, "reason": "ok", "table_checksum": table.table_id}


def dry_run(package: Mapping, *, current_code_hash: str | None = None) -> dict:
    """Validate the held package and report the dry-run plan with zero backend calls."""
    check = verify_package(package, current_code_hash=current_code_hash)
    if not check["ok"]:
        return {"status": "refused", "reason": check["reason"], "backend_calls": 0,
                "would_execute": False,
                "detail": check.get("detail")}
    return {
        "status": "dry_run_ok", "reason": "held_release_requires_owner_authorization",
        "backend_calls": 0, "would_execute": False, "held": True,
        "package_id": package.get("package_id"),
        "policy_label": package.get("policy_label"),
        "table_checksum": check["table_checksum"],
        "n_candidates": len(package.get("candidates") or ()),
        "refit_policy": dict(package.get("refit_policy") or {}),
        "approval_label": "HELD_FOR_SENIOR_REVIEW (not APPROVED_FOR_CANARY)",
    }


def execute_held(package: Mapping, *, current_code_hash: str | None = None) -> dict:
    """Always refuse before any solver/backend call (held release, not approved)."""
    check = verify_package(package, current_code_hash=current_code_hash)
    return {"status": "refused", "reason": "held_release_requires_owner_authorization",
            "backend_calls": 0, "solver_called": False,
            "package_id": package.get("package_id") if isinstance(package, Mapping) else None,
            "integrity_ok": bool(check["ok"]),
            "integrity_reason": check["reason"]}


# ------------------------------------------------------------------ resume / proposal state


def new_state(package: Mapping) -> dict:
    return {
        "schema": STATE_SCHEMA,
        "package_id": package.get("package_id"),
        "table_checksum": package.get("table_checksum"),
        "fitness_id": package.get("fitness_id"),
        "objective_identity": copy.deepcopy(package.get("objective_identity") or {}),
        "accepted": [],                 # unique physical_id records
        "pending": [],                 # dispatched but unresolved
        "refused_observations": [],    # cached/failed/verify/other
        "proposal_index": 0,
        "accepted_since_refit": 0,
        "refit_index": 0,
        "proposal_log": [],
        "pointer": None,
        "resume_action": None,
    }


def _find_accepted(state, physical_id):
    return next((a for a in state["accepted"] if a.get("physical_id") == physical_id), None)


def record_observation(state: dict, observation: Mapping) -> dict:
    """Record one physical observation with unique-ID, cache/failed/verify exclusion."""
    pid = str(observation.get("physical_id") or "")
    if not pid:
        return {"status": "refused", "reason": "missing_physical_id"}
    mode = str(observation.get("mode") or "screen").lower()
    cached = bool(observation.get("cached"))
    ok = observation.get("ok", True)
    error = observation.get("error")
    vec = observation.get("vector")
    digest = None
    if vec is not None:
        try:
            digest = vector_digest(np.asarray(vec, dtype=np.float64))
        except ValueError:
            return {"status": "refused", "reason": "invalid_vector"}
    if cached or mode == "verify" or not ok or error:
        reason = ("cached_row" if cached else "verify_row" if mode == "verify"
                  else "failed_row")
        state["refused_observations"].append({"physical_id": pid, "reason": reason})
        if digest is not None:
            state["pending"] = [p for p in state.get("pending") or ()
                                if p.get("vector_digest") != digest]
        return {"status": "excluded", "reason": reason}
    existing = _find_accepted(state, pid)
    if existing is not None:
        if digest is not None and existing.get("vector_digest") not in (None, digest):
            state["accepted"] = [a for a in state["accepted"] if a["physical_id"] != pid]
            state["accepted_since_refit"] = max(0, int(state.get("accepted_since_refit", 0)) - 1)
            state["refused_observations"].append({"physical_id": pid,
                                                  "reason": "conflicting_duplicate_physical_id"})
            return {"status": "refused", "reason": "conflicting_duplicate_physical_id"}
        return {"status": "duplicate", "reason": "already_accepted_once"}
    total = observation.get("total")
    state["accepted"].append({
        "physical_id": pid, "mode": mode,
        "design_hash": observation.get("design_hash"),
        "vector_digest": digest,
        "total": None if total is None else float(total),
    })
    if digest is not None:
        state["pending"] = [p for p in state.get("pending") or ()
                            if p.get("vector_digest") != digest]
    state["accepted_since_refit"] += 1
    return {"status": "accepted", "accepted_since_refit": state["accepted_since_refit"]}


def mark_pointer_published(state: dict, *, proposal_index: int | None = None) -> dict:
    """Publish the artifact pointer after a proposal is resolved (interruptible boundary)."""
    idx = state["proposal_index"] if proposal_index is None else int(proposal_index)
    state["pointer"] = {"proposal_index": idx,
                        "published_unix": float(time.time())}
    return {"status": "published", "proposal_index": idx}


def resume_state(package: Mapping, state: Mapping, *, candidate_vectors: Mapping[str, Any] | None = None,
                 current_code_hash: str | None = None) -> dict:
    """Validate package/state identity and return the deterministic next action."""
    check = verify_package(package, current_code_hash=current_code_hash)
    if not check["ok"]:
        return {"status": "refused", "reason": check["reason"],
                "detail": check.get("detail")}
    st = copy.deepcopy(dict(state))
    if st.get("schema") != STATE_SCHEMA or st.get("package_id") != package.get("package_id"):
        return {"status": "refused", "reason": "state_package_mismatch"}
    if st.get("table_checksum") != package.get("table_checksum"):
        return {"status": "refused", "reason": "candidate_cost_table_mismatch"}
    if st.get("fitness_id") != package.get("fitness_id"):
        return {"status": "refused", "reason": "identity_changed:fitness"}
    if st.get("objective_identity") != package.get("objective_identity"):
        return {"status": "refused", "reason": "identity_changed:objective_or_size"}
    table = table_from_dict(package.get("cost_table") or {})
    # interruption before pointer publication: an accepted/pending observation without pointer
    if st.get("pending") and st.get("pointer") is None:
        return {"status": "ok", "action": "resolve_pending_before_pointer",
                "pending": list(st.get("pending") or ()), "state": st}
    if st["accepted_since_refit"] >= REFIT_EVERY_ACCEPTED:
        return {"status": "ok", "action": "refit_required",
                "accepted_since_refit": st["accepted_since_refit"],
                "refit_index": st["refit_index"], "state": st}
    accepted_vectors = {a.get("vector_digest") for a in st["accepted"]}
    pending_vectors = {p.get("vector_digest") for p in st.get("pending") or ()}
    excluded = {p.get("vector_digest") for p in st.get("pending") or ()
                if p.get("status") == "pending"}
    for cand in package.get("candidates") or ():
        cid = cand.get("candidate_id")
        digest = cand.get("vector_digest")
        if digest in accepted_vectors or digest in pending_vectors:
            continue
        if candidate_vectors is not None and cid in candidate_vectors:
            try:
                actual = vector_digest(np.asarray(candidate_vectors[cid], dtype=np.float64))
            except ValueError:
                continue
            if actual != digest:
                return {"status": "refused", "reason": "candidate_vector_snapshot_mismatch",
                        "candidate_id": cid}
        # cost must be bound to the frozen table snapshot
        if digest not in {r.vector_digest for r in table.records}:
            return {"status": "refused", "reason": "candidate_cost_table_mismatch",
                    "candidate_id": cid}
        return {"status": "ok", "action": "propose", "candidate_id": cid,
                "vector_digest": digest, "proposal_index": st["proposal_index"],
                "state": st}
    return {"status": "ok", "action": "exhausted", "state": st}


def mark_refit(state: dict) -> dict:
    st = copy.deepcopy(dict(state))
    if st.get("accepted_since_refit", 0) < REFIT_EVERY_ACCEPTED:
        return {"status": "refused", "reason": "refit_before_four_accepted_unique_screen_rows"}
    st["accepted_since_refit"] = 0
    st["refit_index"] = int(st.get("refit_index", 0)) + 1
    return {"status": "ok", "state": st}


def mark_proposed(state: dict, *, candidate_id: str, vector_digest: str) -> dict:
    st = copy.deepcopy(dict(state))
    idx = int(st["proposal_index"])
    st["proposal_index"] = idx + 1
    st["pending"].append({"candidate_id": candidate_id, "vector_digest": vector_digest,
                          "proposal_index": idx, "status": "pending"})
    st["proposal_log"].append({"proposal_index": idx, "candidate_id": candidate_id,
                               "vector_digest": vector_digest})
    return st


__all__ = [
    "SCHEMA", "HELD_STATUS", "POLICY_LABEL", "REFIT_EVERY_ACCEPTED", "STATE_SCHEMA",
    "DEFAULT_CODE_FILES", "canonical_json", "code_identity", "table_from_dict",
    "build_held_package", "verify_package", "dry_run", "execute_held", "new_state",
    "record_observation", "mark_pointer_published", "resume_state", "mark_refit",
    "mark_proposed",
]
