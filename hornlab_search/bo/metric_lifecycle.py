"""Operational experimental metric-composite optimizer lifecycle (work order C9).

Explicit opt-in experimental policy ``metric_composite_v1_size5_exp`` (versioned semantics).
It reuses the repository proposal journal (``BenchmarkJournal``) and is compatible with the
existing Rev6 follow/arm/loop split: this module proposes and ingests; ``rev6_bo_arm.py`` can
decode and solve the same journal proposals.  It adds no study service, scheduler, GPU lock or
solver.  Dispatch requires ``authorized=True``; without it the engine refuses before calling an
evaluator.  Legacy ``metric_composite_v1``, Pareto and unsupported-policy guards are untouched;
only this explicit successor policy receives conditional admission in
``search/campaign_size_policy.py`` (when it carries the required size5 soft-penalty block).

Lifecycle: load compatible measured cohort rows -> fit composite surrogate -> propose a novel
candidate from a caller-supplied pool -> optional dispatch -> ingest measured components/score ->
refit every four accepted unique screen observations (starting policy) -> resume safely.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import numpy as np

from .metric_benchmark import (
    _multi_artifact,
    sort_chronologically,
)
from .metric_contracts import V11_COMPONENT_NAMES
from .metric_model import fit_metric_model
from .metric_size_acquisition import (
    build_size_aware_acquisition,
    evaluate_size_aware_candidates,
    predict_size_aware_total,
)
from .metric_size_authority import (
    AUTHORITY_PREDICTED_SIZE,
    AUTHORITY_SAMPLED_PROXY,
    AUTHORITY_SOLVED_MESH,
    build_cost_table,
    record_from_measured_size,
    vector_digest,
)
from .metric_size_parity import POLICY_LABEL as SIZE5_LABEL
from .metric_size_prediction import record_from_predicted_size

EXPERIMENTAL_POLICY_ID = "metric_composite_v1_size5_exp"
EXPERIMENTAL_POLICY_VERSION = "metric-composite-size5-exp-v1"
EXPERIMENTAL_POLICY_LABEL = "metric-size5-v1"
STATE_SCHEMA = "metric-composite-exp-state-v1"
REPORT_SCHEMA = "metric-composite-exp-report-v1"
REFIT_EVERY = 4
DISPATCH_ALGORITHM = "metric_composite_exp"


class LifecycleRefusal(RuntimeError):
    def __init__(self, reason: str, detail: str | None = None):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason
        self.detail = detail


def experimental_policy_semantics() -> dict:
    return {
        "policy_id": EXPERIMENTAL_POLICY_ID, "version": EXPERIMENTAL_POLICY_VERSION,
        "label": EXPERIMENTAL_POLICY_LABEL, "status": "experimental_opt_in",
        "objective": ("U(samples,X) = -(sum(v11 acoustic component samples) + canonical "
                      "nonlinear size5 penalty from an immutable candidate cost table)"),
        "component_schema": "v11-metric-components-v1",
        "size_authority_required": [AUTHORITY_SOLVED_MESH, AUTHORITY_PREDICTED_SIZE],
        "refit_every_accepted_unique_screen_observations": REFIT_EVERY,
        "production_default": False, "pareto_allowed": False,
        "legacy_policy_unchanged": "metric_composite_v1",
    }


def experimental_policy_admitted(cfg, optimizer: str | None = None) -> dict:
    """Conditional admission for the explicit experimental policy only."""
    from ..objective.size_penalty import soft_penalty_block
    if optimizer is not None and str(optimizer) != EXPERIMENTAL_POLICY_ID:
        raise LifecycleRefusal("policy_not_experimental",
                               f"optimizer {optimizer!r} is not {EXPERIMENTAL_POLICY_ID!r}")
    if int(getattr(cfg, "objective_version", 0) or 0) != 11:
        raise LifecycleRefusal("objective_version_unsupported",
                               "experimental metric-size5 route requires objective_version 11")
    soft = soft_penalty_block(getattr(cfg, "brief", None))
    if soft is None:
        raise LifecycleRefusal("size5_soft_penalty_required",
                               "experimental policy requires a resolved soft_penalty block")
    return {"admitted": True, "policy_id": EXPERIMENTAL_POLICY_ID,
            "version": EXPERIMENTAL_POLICY_VERSION, "soft_penalty": soft,
            "semantics": experimental_policy_semantics()}


def _canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False)


def _sha(obj) -> str:
    return hashlib.sha256(_canon(obj).encode()).hexdigest()


def _atomic_write(path: Path, payload: Mapping) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(payload, indent=1, sort_keys=True, default=str) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


@dataclass
class MetricCompositeOptimizer:
    identity: Mapping
    soft_penalty: Mapping | None
    journal_path: Path
    state_path: Path
    out_dir: Path | None = None
    policy: str = EXPERIMENTAL_POLICY_ID
    refit_every: int = REFIT_EVERY
    seed: int = 0
    sample_shape: int = 128
    chunk_size: int = 64
    max_attempts: int = 8
    state: dict = field(default_factory=dict, repr=False)
    _model: Any = field(default=None, repr=False, compare=False)
    _model_digest: str | None = field(default=None, repr=False, compare=False)
    _journal: Any = field(default=None, repr=False, compare=False)
    _train_rows: list = field(default_factory=list, repr=False, compare=False)

    def __post_init__(self):
        self.journal_path = Path(self.journal_path)
        self.state_path = Path(self.state_path)
        self.identity = copy.deepcopy(dict(self.identity))
        if self.policy != EXPERIMENTAL_POLICY_ID:
            raise LifecycleRefusal("policy_unsupported", f"{self.policy!r}")
        from ..objective.size_penalty import validate_soft_penalty
        self.soft_penalty = (None if self.soft_penalty is None
                             else validate_soft_penalty(dict(self.soft_penalty), "resolved brief",
                                                        enforce=False))
        self.identity_hash = _sha({
            "policy": self.policy, "version": EXPERIMENTAL_POLICY_VERSION,
            "identity": self.identity, "soft_penalty": self.soft_penalty})
        # journal metadata
        self.ordered_keys = list(self.identity.get("ordered_keys") or
                                 [f"x{i}" for i in range(len(
                                     self.identity.get("active_keys") or []) or
                                     self.identity.get("encoding_dim", 0) or 1)])
        self.bounds = dict(self.identity.get("bounds") or {})
        self.bounds_identity = str(self.identity.get("bounds_identity") or self.identity_hash[:16])
        self.transform_identity = str(self.identity.get("encoding_transform") or "transform")
        self.journal = None

    # ------------------------------------------------------------------ state
    def _new_state(self) -> dict:
        return {
            "schema": STATE_SCHEMA, "policy": self.policy,
            "policy_version": EXPERIMENTAL_POLICY_VERSION,
            "identity_hash": self.identity_hash,
            "identity": copy.deepcopy(self.identity),
            "soft_penalty": self.soft_penalty,
            "journal": str(self.journal_path),
            "proposal_index": 0, "issued": [], "accepted": [],
            "refused_observations": [], "accepted_since_refit": 0, "refit_index": 0,
            "refit_required": False, "last_fit": None, "notes": [],
        }

    def _from_journal_module(self):
        import sys
        root = Path(__file__).resolve().parents[2]
        tool_dir = root / "tools" / "analysis"
        if str(tool_dir) not in sys.path:
            sys.path.insert(0, str(tool_dir))
        from optimizer_benchmark import (BenchmarkJournal, BenchmarkJournalConflict,
                                          BenchmarkJournalError)
        return BenchmarkJournal, BenchmarkJournalConflict, BenchmarkJournalError

    def load_state(self) -> dict:
        BenchmarkJournal, Conflict, Error = self._from_journal_module()
        self._journal = BenchmarkJournal(self.journal_path)
        self._journal.repair_incomplete_tail()
        if self.state_path.exists():
            try:
                st = json.loads(self.state_path.read_text(encoding="utf-8"))
            except ValueError as exc:
                raise LifecycleRefusal("state_corrupt", str(exc)) from exc
            if st.get("schema") != STATE_SCHEMA:
                raise LifecycleRefusal("state_schema_mismatch")
            if st.get("policy") != self.policy \
                    or st.get("policy_version") != EXPERIMENTAL_POLICY_VERSION:
                raise LifecycleRefusal("stale_policy_state",
                                       f"{st.get('policy')!r} != {self.policy!r}")
            if st.get("soft_penalty") != self.soft_penalty:
                raise LifecycleRefusal("stale_size_policy",
                                       "state soft_penalty differs from current resolved brief")
            if st.get("identity_hash") != self.identity_hash:
                raise LifecycleRefusal("stale_identity",
                                       "state identity differs from current cohort/policy")
            if str(st.get("journal")) != str(self.journal_path):
                raise LifecycleRefusal("journal_path_mismatch")
            self.state = st
        else:
            self.state = self._new_state()
        self._reconcile_journal()
        return self.state

    def _reconcile_journal(self) -> None:
        recovery = self._journal.recover()
        proposals = [r for r in recovery.proposed
                     if r.get("policy") == self.policy]
        for rec in recovery.proposed:
            if rec.get("policy") != self.policy:
                raise LifecycleRefusal("journal_policy_mismatch",
                                       f"journal contains policy {rec.get('policy')!r}")
        by_index = {int(e.get("proposal_index")): e for e in self.state["issued"]}
        for rec in proposals:
            idx = int(rec.get("proposal_index"))
            if idx in by_index:
                continue
            # interrupted after journal append but before state write: recover the proposal
            entry = {
                "proposal_index": idx, "x": list(rec.get("x") or ()),
                "design_hash": rec.get("design_hash"),
                "params": rec.get("params"), "candidate_id": rec.get("candidate_id"),
                "policy": self.policy, "model_identity": rec.get("model_identity"),
                "predicted": rec.get("predicted"), "acquisition": rec.get("acquisition"),
                "size_authority": rec.get("size_authority"),
                "record_id": rec.get("record_id"), "resolution": "pending",
                "applied": False, "recovered_from_journal": True,
            }
            self.state["issued"].append(entry)
            by_index[idx] = entry
            self.state["proposal_index"] = max(int(self.state["proposal_index"]), idx + 1)
        self.state["issued"].sort(key=lambda e: int(e["proposal_index"]))
        self.state["proposal_index"] = max(
            int(self.state["proposal_index"]),
            max((int(e["proposal_index"]) for e in self.state["issued"]), default=-1) + 1)

    def _write_state(self) -> None:
        _atomic_write(self.state_path, self.state)

    # ------------------------------------------------------------------ rows
    def _validate_soft(self, rows: Sequence[Mapping]) -> None:
        for row in rows:
            sp = row.get("soft_penalty")
            if sp is not None:
                from ..objective.size_penalty import validate_soft_penalty
                norm = validate_soft_penalty(dict(sp), "row", enforce=False)
                if norm != self.soft_penalty:
                    raise LifecycleRefusal("stale_size_policy",
                                           "row soft_penalty differs from engine policy")

    def _prepare_rows(self, rows: Sequence[Mapping]) -> list[dict]:
        if not rows:
            raise LifecycleRefusal("empty_cohort")
        out = []
        seen = set()
        for row in rows:
            if not isinstance(row, Mapping):
                raise LifecycleRefusal("invalid_row")
            pid = str(row.get("physical_id") or "")
            if not pid or pid in seen:
                continue
            seen.add(pid)
            vec = np.asarray(row.get("vector"), dtype=float)
            comps = np.asarray(row.get("acoustic_components"), dtype=float)
            if vec.ndim != 1 or comps.shape != (6,) or not (
                    np.all(np.isfinite(vec)) and np.all(np.isfinite(comps))
                    and np.isfinite(float(row.get("total")))):
                raise LifecycleRefusal("invalid_row_numbers", pid)
            out.append(dict(row))
        try:
            out = sort_chronologically(out)
        except ValueError as exc:
            raise LifecycleRefusal("chronology_invalid", str(exc)) from exc
        self._validate_soft(out)
        return out

    def rows_digest(self, rows: Sequence[Mapping]) -> str:
        payload = [{
            "physical_id": r.get("physical_id"), "design_hash": r.get("design_hash"),
            "vector": [float(v) for v in np.asarray(r["vector"], dtype=float)],
            "acoustic_components": [float(v) for v in r["acoustic_components"]],
            "total": float(r["total"]),
        } for r in sorted(rows, key=lambda r: str(r.get("physical_id")))]
        return _sha(payload)

    # ------------------------------------------------------------------ fit
    def fit(self, rows: Sequence[Mapping], *, force: bool = False) -> dict:
        started = time.perf_counter()
        prepared = self._prepare_rows(rows)
        digest = self.rows_digest(prepared)
        if not force and self._model is not None and self._model_digest == digest:
            return {"status": "ok", "reused": True, "rows_digest": digest,
                    "model_hash": self.state.get("last_fit", {}).get("model_hash"),
                    "timing_s": 0.0}
        X = np.asarray([r["vector"] for r in prepared], dtype=float)
        Y = np.asarray([r["acoustic_components"] for r in prepared], dtype=float)
        artifact = _multi_artifact(X, Y, Y.sum(axis=1), V11_COMPONENT_NAMES)
        fit = fit_metric_model(artifact, seed=int(self.seed))
        if getattr(fit, "status", None) != "ok":
            raise LifecycleRefusal("fit_failed", f"{fit.reason}: {fit.detail}")
        self._model = fit
        self._model_digest = digest
        block = {
            "model_hash": fit.model_hash, "rows_digest": digest, "n": len(prepared),
            "d": int(X.shape[1]), "seed": int(self.seed),
            "fit_status": fit.status, "timing_s": time.perf_counter() - started,
            "artifact_checksum": getattr(fit, "artifact_checksum", ""),
        }
        self.state["last_fit"] = block
        self._write_state()
        return {"status": "ok", "reused": False, **block}

    # ------------------------------------------------------------------ cost table + propose
    def _size_record_from_row(self, row: Mapping) -> dict:
        return {"status": "mesh_measured", "source": AUTHORITY_SOLVED_MESH,
                "accuracy": "mesh_bounds", "max_utilization": row.get("size_utilization"),
                "width_mm": row.get("width_mm"), "height_mm": row.get("height_mm"),
                "depth_mm": row.get("depth_mm")}

    def build_cost_table(self, train_rows: Sequence[Mapping], pool: Sequence[Mapping]):
        records = []
        for row in train_rows:
            records.append(record_from_measured_size(
                vector=row["vector"], size_record=self._size_record_from_row(row),
                soft_penalty=self.soft_penalty,
                design_hash=str(row.get("design_hash") or ""),
                mesh_hash=str(row.get("mesh_hash") or ""),
                observation_id=str(row.get("physical_id") or ""),
                authority=AUTHORITY_SOLVED_MESH))
        for cand in pool:
            authority = str(cand.get("size_authority") or "")
            vec = cand["vector"]
            if authority == AUTHORITY_SOLVED_MESH:
                records.append(record_from_measured_size(
                    vector=vec, size_record=self._size_record_from_row(cand),
                    soft_penalty=self.soft_penalty,
                    design_hash=str(cand.get("design_hash") or ""),
                    observation_id=str(cand.get("candidate_id") or ""),
                    authority=AUTHORITY_SOLVED_MESH))
            elif authority == AUTHORITY_SAMPLED_PROXY:
                records.append(record_from_measured_size(
                    vector=vec, size_record=self._size_record_from_row(cand),
                    soft_penalty=self.soft_penalty,
                    design_hash=str(cand.get("design_hash") or ""),
                    observation_id=str(cand.get("candidate_id") or ""),
                    authority=AUTHORITY_SAMPLED_PROXY))
            elif authority == AUTHORITY_PREDICTED_SIZE:
                records.append(record_from_predicted_size(
                    vector=vec, utilization=float(cand["predicted_utilization"]),
                    soft_penalty=self.soft_penalty,
                    use_sd=cand.get("predicted_utilization_sd"),
                    design_hash=str(cand.get("design_hash") or ""),
                    observation_id=str(cand.get("candidate_id") or "")))
            else:
                raise LifecycleRefusal("size_authority_unsupported",
                                       f"candidate {cand.get('candidate_id')!r}: {authority!r}")
        try:
            return build_cost_table(records, soft_penalty=self.soft_penalty)
        except ValueError as exc:
            raise LifecycleRefusal("cost_table_invalid", str(exc)) from exc

    def _excluded_vectors(self, train_rows, state):
        vecs = [np.asarray(r["vector"], dtype=float) for r in train_rows]
        vecs += [np.asarray(a["vector"], dtype=float) for a in state["accepted"]
                 if a.get("vector") is not None]
        vecs += [np.asarray(e["x"], dtype=float) for e in state["issued"]
                 if e.get("x")]
        return vecs

    def propose(self, pool: Sequence[Mapping], *, train_rows: Sequence[Mapping] | None = None,
                proposal_attempt: int = 0) -> dict:
        """Score a broad pool, select one novel candidate, journal it and update state."""
        started = time.perf_counter()
        if self._model is None:
            raise LifecycleRefusal("model_not_fitted", "call fit(rows) before propose")
        rows = self._prepare_rows(self._train_rows if train_rows is None
                                  else train_rows)
        state = self.state
        from .data import NEAR_DUPLICATE_TOL, is_near_duplicate
        excluded_hash = {str(r.get("design_hash")) for r in rows if r.get("design_hash")}
        excluded_hash |= {str(a.get("design_hash")) for a in state["accepted"]
                          if a.get("design_hash")}
        excluded_hash |= {str(e.get("design_hash")) for e in state["issued"]
                          if e.get("design_hash")}
        excluded_vecs = self._excluded_vectors(rows, state)
        legal = []
        for cand in pool:
            cid = str(cand.get("candidate_id") or "")
            try:
                x = np.asarray(cand.get("vector"), dtype=float).reshape(-1)
            except (TypeError, ValueError):
                continue
            if x.size != len(self.ordered_keys) or not np.all(np.isfinite(x)) \
                    or np.any((x < 0.0) | (x > 1.0)):
                continue
            dh = str(cand.get("design_hash") or "")
            if not cid or not dh:
                continue
            if is_near_duplicate(x, excluded_vecs, tol=NEAR_DUPLICATE_TOL):
                continue
            if dh in excluded_hash:
                continue
            legal.append((cand, x))
            excluded_vecs.append(x)
        if not legal:
            raise LifecycleRefusal("pool_exhausted", "no novel legal candidate in pool")
        table = self.build_cost_table(rows, [c for c, _ in legal])
        acq = build_size_aware_acquisition(
            self._model, table, acq_seed=int(self.seed), sample_shape=int(self.sample_shape),
            X_baseline=np.asarray([r["vector"] for r in rows], dtype=float),
            n_components=6, fitness_id=str(self.identity.get("fitness_id") or ""),
            provenance={"policy": self.policy, "version": EXPERIMENTAL_POLICY_VERSION})
        if not acq.ok:
            raise LifecycleRefusal("acquisition_unavailable", acq.reason)
        X = np.asarray([x for _, x in legal], dtype=float)
        scores = evaluate_size_aware_candidates(acq, X, chunk_size=int(self.chunk_size))
        if not scores.ok or scores.values is None or not np.all(np.isfinite(scores.values)):
            raise LifecycleRefusal("acquisition_failed",
                                   scores.reason or "nonfinite acquisition scores")
        from .acquisition import stable_argmax
        ids = [str(c.get("candidate_id")) for c, _ in legal]
        chosen = stable_argmax(scores.values, ids)
        if chosen is None:
            raise LifecycleRefusal("no_finite_candidate")
        cand, x = legal[chosen]
        pred = predict_size_aware_total(self._model, table, x.reshape(1, -1))
        if pred.get("status") != "ok":
            raise LifecycleRefusal("prediction_unavailable", pred.get("reason"))
        hit = table.lookup(x)
        index = int(state["proposal_index"])
        entry = {
            "proposal_index": index, "candidate_id": str(cand.get("candidate_id")),
            "x": [float(v) for v in x], "design_hash": str(cand.get("design_hash")),
            "params": cand.get("params"), "resolution": "pending", "applied": False,
            "policy": self.policy, "policy_version": EXPERIMENTAL_POLICY_VERSION,
            "model_identity": {
                "model_hash": getattr(self._model, "model_hash", ""),
                "rows_digest": self._model_digest,
                "identity_hash": self.identity_hash,
                "policy": self.policy, "version": EXPERIMENTAL_POLICY_VERSION,
            },
            "predicted": {
                "acoustic_mean": float(np.asarray(pred["acoustic_mean"]).reshape(-1)[0]),
                "component_mean": [float(v) for v in
                                   np.asarray(pred["component_mean"]).reshape(-1)],
                "size_cost": float(np.asarray(pred["size_cost"]).reshape(-1)[0]),
                "predicted_total_mean": float(
                    np.asarray(pred["predicted_total_mean"]).reshape(-1)[0]),
                "predicted_total_sd": float(np.asarray(pred["predicted_total_sd"]).reshape(-1)[0]),
                "size_authority": hit.record.authority,
                "note": "model prediction, not a solved acoustic result",
            },
            "size_authority": hit.record.authority,
            "acquisition": {
                "value": float(scores.values[chosen]),
                "units": scores.units, "acq_seed": int(self.seed),
                "n_candidates": int(len(legal)), "chunk_size": int(self.chunk_size),
                "note": "qLogNEI ranking diagnostic; not predicted J_total",
            },
            "propose_seconds": time.perf_counter() - started,
        }
        BenchmarkJournal, Conflict, Error = self._from_journal_module()
        try:
            record_id = self._journal.propose(
                x=entry["x"], ordered_keys=self.ordered_keys, bounds=self.bounds,
                bounds_identity=self.bounds_identity,
                transform_identity=self.transform_identity,
                algorithm=DISPATCH_ALGORITHM, policy=self.policy,
                objective_id=(f"objective-v{int(self.identity.get('objective_version', 11))}"
                              f":{self.identity.get('fitness_id') or 'native'}"),
                fitness_id=str(self.identity.get("fitness_id") or ""),
                source=str(self.identity.get("source") or ""),
                fidelity=str(self.identity.get("fidelity") or "screen"),
                seed=int(self.seed), proposal_index=index, coordinate_status="exact",
                valid_count=int(len(rows)), arm=str(self.identity.get("mode") or "screen"),
                design_hash=entry["design_hash"], params=entry["params"])
        except (Conflict, Error) as exc:
            raise LifecycleRefusal("journal_refused", str(exc)) from exc
        entry["record_id"] = record_id
        state["issued"].append(entry)
        state["proposal_index"] = index + 1
        self._write_state()
        return entry

    def set_train_rows(self, rows: Sequence[Mapping]) -> None:
        self._train_rows = self._prepare_rows(rows)

    # ------------------------------------------------------------------ dispatch / ingest / refit
    def dispatch(self, proposal: Mapping, evaluator: Callable[[Mapping], Mapping], *,
                 authorized: bool = False) -> dict:
        """Call the evaluator only when explicitly authorized; never solves otherwise."""
        if not authorized:
            raise LifecycleRefusal("dispatch_not_authorized",
                                   "GPU/solver dispatch requires separate authorization")
        if not callable(evaluator):
            raise LifecycleRefusal("invalid_evaluator")
        if proposal.get("policy") != self.policy:
            raise LifecycleRefusal("proposal_policy_mismatch")
        return dict(evaluator(dict(proposal)))

    def ingest(self, observation: Mapping) -> dict:
        """Ingest one measured/excluded observation, updating accepted state and journal."""
        if not isinstance(observation, Mapping):
            raise LifecycleRefusal("invalid_observation")
        state = self.state
        # stale identity checks carried on the observation
        if observation.get("fitness_id") not in (None, self.identity.get("fitness_id")):
            raise LifecycleRefusal("stale_identity:fitness")
        if observation.get("objective_version") not in (None, self.identity.get("objective_version")):
            raise LifecycleRefusal("stale_identity:objective_version")
        if observation.get("policy") not in (None, self.policy):
            raise LifecycleRefusal("stale_policy")
        pid = str(observation.get("physical_id") or "")
        if not pid:
            raise LifecycleRefusal("missing_physical_id")
        mode = str(observation.get("mode") or "screen").lower()
        cached = bool(observation.get("cached"))
        ok = observation.get("ok", True)
        error = observation.get("error")
        dh = str(observation.get("design_hash") or "")
        issued = next((e for e in state["issued"]
                       if e.get("design_hash") == dh and e.get("resolution") == "pending"),
                      None)
        if cached or mode == "verify" or not ok or error:
            reason = ("cached_row" if cached else "verify_row" if mode == "verify"
                      else "failed_row")
            state["refused_observations"].append({"physical_id": pid, "design_hash": dh,
                                                  "reason": reason})
            if issued is not None:
                issued["resolution"] = reason
                issued["applied"] = True
            self._write_state()
            return {"status": "excluded", "reason": reason,
                    "accepted_since_refit": int(state["accepted_since_refit"])}
        existing = next((a for a in state["accepted"] if a.get("physical_id") == pid), None)
        vec = observation.get("vector")
        if vec is None and issued is not None:
            vec = issued.get("x")
        digest = None
        if vec is not None:
            try:
                digest = vector_digest(np.asarray(vec, dtype=float))
            except ValueError as exc:
                raise LifecycleRefusal("invalid_vector", str(exc)) from exc
        total = float(observation["total"])
        comps = [float(v) for v in observation["acoustic_components"]]
        if not (np.isfinite(total) and np.all(np.isfinite(comps))):
            raise LifecycleRefusal("invalid_observation_numbers")
        if existing is not None:
            same = (existing.get("total") == total
                    and existing.get("acoustic_components") == comps)
            if not same:
                raise LifecycleRefusal("conflicting_duplicate_physical_id", pid)
            return {"status": "duplicate", "reason": "already_accepted_once",
                    "accepted_since_refit": int(state["accepted_since_refit"])}
        # size support: unknown size is excluded from training eligibility
        size_util = observation.get("size_utilization")
        size_ok = size_util is not None or observation.get("size_cost") is not None
        if not size_ok:
            state["refused_observations"].append({"physical_id": pid, "design_hash": dh,
                                                  "reason": "size_unknown"})
            if issued is not None:
                issued["resolution"] = "size_unknown"
                issued["applied"] = True
            self._write_state()
            return {"status": "excluded", "reason": "size_unknown",
                    "accepted_since_refit": int(state["accepted_since_refit"])}
        record = {
            "physical_id": pid, "design_hash": dh, "vector": (
                None if vec is None else [float(v) for v in np.asarray(vec, dtype=float)]),
            "vector_digest": digest, "acoustic_components": comps, "total": total,
            "size_cost": float(observation.get("size_cost") or 0.0),
            "size_utilization": (None if size_util is None else float(size_util)),
            "width_mm": observation.get("width_mm"),
            "height_mm": observation.get("height_mm"),
            "depth_mm": observation.get("depth_mm"),
            "created_utc": observation.get("created_utc"),
            "soft_penalty": self.soft_penalty,
        }
        state["accepted"].append(record)
        if issued is not None:
            issued["resolution"] = "measured"
            issued["applied"] = True
            issued["record_id"] = issued.get("record_id")
            if issued.get("record_id"):
                try:
                    self._journal.resolve(issued["record_id"], outcome="measured", J=total,
                                          design_hash=dh, params=issued.get("params"))
                except Exception:  # noqa: BLE001 - journal append failure is explicit
                    pass
        elif dh:
            # resolve a recovered journal record with no state entry
            for rec in self._journal.recover().proposed:
                if rec.get("design_hash") == dh and rec.get("policy") == self.policy:
                    try:
                        self._journal.resolve(rec["record_id"], outcome="measured", J=total,
                                              design_hash=dh, params=rec.get("params"))
                    except Exception:  # noqa: BLE001
                        pass
                    break
        state["accepted_since_refit"] = int(state["accepted_since_refit"]) + 1
        if state["accepted_since_refit"] >= int(self.refit_every):
            state["refit_required"] = True
        self._write_state()
        return {"status": "accepted", "accepted_since_refit": state["accepted_since_refit"],
                "refit_required": bool(state["refit_required"]),
                "accepted_count": len(state["accepted"])}

    def accepted_rows(self, base_rows: Sequence[Mapping]) -> list[dict]:
        """Combine base training rows with accepted observations as model rows."""
        rows = [dict(r) for r in base_rows]
        have = {str(r.get("physical_id")) for r in rows}
        for a in self.state.get("accepted") or ():
            if a["physical_id"] in have or a.get("vector") is None:
                continue
            rows.append({**a, "vector": np.asarray(a["vector"], dtype=float)})
        return rows

    def refit(self, rows: Sequence[Mapping], *, force: bool = False) -> dict:
        if not force and not self.state.get("refit_required") \
                and int(self.state.get("accepted_since_refit", 0)) < int(self.refit_every):
            raise LifecycleRefusal("refit_before_policy_threshold",
                                   f"needs {self.refit_every} accepted unique screen rows")
        report = self.fit(rows, force=True)
        self.state["accepted_since_refit"] = 0
        self.state["refit_index"] = int(self.state.get("refit_index", 0)) + 1
        self.state["refit_required"] = False
        self._write_state()
        return {"status": "ok", "refit_index": self.state["refit_index"],
                "rows_digest": self.state["last_fit"]["rows_digest"],
                "model_hash": self.state["last_fit"]["model_hash"],
                "timing_s": self.state["last_fit"]["timing_s"]}

    def resume(self, base_rows: Sequence[Mapping] | None = None) -> dict:
        """Validate state/identity and return deterministic next action (no duplicate)."""
        self.load_state()
        if base_rows is not None:
            self.set_train_rows(base_rows)
        pending = [e for e in self.state["issued"] if e.get("resolution") == "pending"]
        if self.state.get("refit_required"):
            action = "refit_required"
        elif pending:
            action = "resolve_pending"
        else:
            action = "propose"
        return {"schema": REPORT_SCHEMA, "status": "ok", "action": action,
                "policy": self.policy, "policy_version": EXPERIMENTAL_POLICY_VERSION,
                "identity_hash": self.identity_hash,
                "proposal_index": int(self.state["proposal_index"]),
                "pending": [{"proposal_index": e["proposal_index"],
                             "design_hash": e.get("design_hash"),
                             "candidate_id": e.get("candidate_id")} for e in pending],
                "accepted_count": len(self.state["accepted"]),
                "accepted_since_refit": int(self.state["accepted_since_refit"]),
                "refit_index": int(self.state["refit_index"]),
                "last_fit": copy.deepcopy(self.state.get("last_fit")),
                "state_path": str(self.state_path)}


__all__ = [
    "EXPERIMENTAL_POLICY_ID", "EXPERIMENTAL_POLICY_VERSION", "EXPERIMENTAL_POLICY_LABEL",
    "STATE_SCHEMA", "REPORT_SCHEMA", "REFIT_EVERY", "DISPATCH_ALGORITHM", "LifecycleRefusal",
    "experimental_policy_semantics", "experimental_policy_admitted",
    "MetricCompositeOptimizer",
]
