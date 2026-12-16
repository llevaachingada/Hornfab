"""Size-aware composite acquisition (work order C3, 2026-12-16).

Extends the existing independent-output ``ModelListGP`` + finite-pool ``qLogNEI`` engine with
an exact-size utility on posterior samples:

    U(samples, X) = -(sum(acoustic component samples) + size_cost(X))

``size_cost(X)`` is a deterministic lookup in an immutable
:class:`~hornlab_search.bo.metric_size_authority.CandidateCostTable` keyed by the exact
normalised encoding vector.  The callable is handed the **concatenated** baseline + pending +
candidate inputs by BoTorch (``X_full``), so the incumbent and the improvement stay consistent;
there is no nearest-neighbour lookup, no silent zero for a missing key and no discrete
gradient optimisation.  The acquisition score itself is still the qLogNEI value: the size cost is
never subtracted from a log-acquisition number.

The v1 composite path (``metric_composite_v1``) is unchanged; ``metric-size5-v1`` is an
evidence-only research label with its own identity covering the table checksum, objective,
model hash and provenance.
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from typing import Any, Mapping

import numpy as np

from .metric_contracts import MetricAcquisitionResult
from .metric_model import REASON_CAPABILITY_MISSING, REASON_MODEL_UNAVAILABLE, STATUS_OK, \
    STATUS_UNAVAILABLE, library_versions
from .metric_objective import (
    ACQUISITION_UNITS as V1_ACQUISITION_UNITS,
    POOL_CHUNK_SIZE,
    SAMPLER_SAMPLE_SHAPE,
    MetricAcquisitionScores,
    build_metric_acquisition,
    evaluate_metric_candidates,
)
from .metric_size_authority import (
    AUTHORITY_SOLVED_MESH,
    CandidateCostTable,
    CostRecord,
)

SIZE5_POLICY = "metric-size5-v1"
IDENTITY_SCHEMA = "metric-size5-acquisition-identity-v1"
ACQUISITION_DIAGNOSTIC_UNITS = (
    "size-aware composite qLogNEI acquisition score (ranking diagnostic only; not predicted "
    "J_total, not a probability of success)")
REASON_MISSING_VECTOR = "missing_vector"
REASON_INVALID_VECTOR = "invalid_vector"
REASON_MISSING_COST = "missing_cost"
REASON_AUTHORITY_MISMATCH = "authority_mismatch"
REASON_INVALID_TABLE = "invalid_table"
REASON_INVALID_X = "invalid_x"
REASON_INVALID_SAMPLES = "invalid_samples"
REASON_DTYPE = "unsupported_dtype"
REASON_SHAPE = "unsupported_shape"
REASON_N_COMPONENTS = "component_mismatch"
REASON_INVALID_OBJECTIVE = "size_lookup_unavailable"


class SizeObjectiveUnavailable(ValueError):
    """Typed refusal raised by the callable objective; never a silent fallback."""

    def __init__(self, reason: str, detail: str = ""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason
        self.detail = detail


def lookup_vector_costs(table: CandidateCostTable, vectors, *,
                        require_authority: str | None = AUTHORITY_SOLVED_MESH
                        ) -> tuple[np.ndarray | None, str | None, str | None]:
    """Return ``(costs, reason, detail)`` for a 2-D array of exact encoding vectors."""
    try:
        arr = np.asarray(vectors, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        return None, REASON_INVALID_VECTOR, str(exc)
    if arr.ndim != 2 or arr.shape[0] < 1 or not np.all(np.isfinite(arr)):
        return None, REASON_INVALID_VECTOR, "vectors must be a finite non-empty 2-D array"
    costs = np.empty((arr.shape[0],), dtype=np.float64)
    for i in range(arr.shape[0]):
        hit = table.lookup(arr[i], require_authority=require_authority)
        if not hit.ok:
            return None, hit.reason, hit.detail
        costs[i] = float(hit.record.cost)
    return costs, None, None


def _torch():
    try:
        import torch  # noqa: F401
    except Exception as exc:  # noqa: BLE001
        raise SizeObjectiveUnavailable(REASON_CAPABILITY_MISSING,
                                       f"torch unavailable: {exc}") from exc
    return torch


class SizeAwareCompositeObjective:
    """Callable MC objective ``-(sum(acoustic samples) + lookup(size, X))``.

    ``table`` must be an immutable :class:`CandidateCostTable`; every point in ``X`` must have an
    exact vector lookup with the required authority.
    """

    def __init__(self, table: CandidateCostTable, *, n_components: int = 6,
                 require_authority: str | None = AUTHORITY_SOLVED_MESH,
                 policy: str = SIZE5_POLICY):
        if not isinstance(table, CandidateCostTable):
            raise SizeObjectiveUnavailable(REASON_INVALID_TABLE,
                                           f"table is {type(table).__name__}")
        self.table = table
        self.n_components = int(n_components)
        self.require_authority = require_authority
        self.policy = policy
        self.table_id = table.table_id

    def __call__(self, samples, X=None):
        torch = _torch()
        if not isinstance(samples, torch.Tensor):
            raise SizeObjectiveUnavailable(REASON_INVALID_SAMPLES,
                                           f"samples is {type(samples).__name__}")
        if samples.dtype != torch.float64:
            raise SizeObjectiveUnavailable(REASON_DTYPE,
                                           f"samples dtype {samples.dtype} is not float64")
        if samples.ndim < 3 or X is None:
            raise SizeObjectiveUnavailable(
                REASON_SHAPE, "samples must be (..., q, m) and X must be supplied")
        if int(samples.shape[-1]) != self.n_components:
            raise SizeObjectiveUnavailable(
                REASON_N_COMPONENTS,
                f"samples has {int(samples.shape[-1])} outputs, expected {self.n_components}")
        if not isinstance(X, torch.Tensor):
            raise SizeObjectiveUnavailable(REASON_INVALID_X,
                                           f"X is {type(X).__name__}, not a tensor")
        if X.dtype != torch.float64:
            raise SizeObjectiveUnavailable(REASON_DTYPE, f"X dtype {X.dtype} is not float64")
        if X.ndim < 2 or X.shape[-1] < 1:
            raise SizeObjectiveUnavailable(REASON_INVALID_X,
                                           f"X has invalid shape {tuple(X.shape)}")
        if int(X.shape[-2]) != int(samples.shape[-2]):
            raise SizeObjectiveUnavailable(
                REASON_SHAPE,
                f"X q={int(X.shape[-2])} does not match samples q={int(samples.shape[-2])}")
        X_np = X.detach().cpu().numpy().astype(np.float64, copy=False)
        flat = X_np.reshape(-1, X_np.shape[-1])
        costs, reason, detail = lookup_vector_costs(
            self.table, flat, require_authority=self.require_authority)
        if reason is not None:
            raise SizeObjectiveUnavailable(reason, detail or "")
        cost = torch.as_tensor(costs.reshape(X_np.shape[:-1]), dtype=torch.float64,
                               device=samples.device)
        # Broadcast the (batch..., q) cost across any leading sample dimensions.
        acoustic_sum = samples[..., :self.n_components].sum(dim=-1)
        pad = acoustic_sum.ndim - cost.ndim
        if pad < 0:
            raise SizeObjectiveUnavailable(REASON_SHAPE,
                                           "cost shape exceeds samples shape")
        cost = cost.reshape((1,) * pad + tuple(cost.shape))
        return -(acoustic_sum + cost)

    def call_tagged(self, samples, X=None) -> dict:
        """Return a tagged result instead of raising (for callers that aggregate outcomes)."""
        try:
            value = self(samples, X=X)
        except SizeObjectiveUnavailable as exc:
            return {"status": STATUS_UNAVAILABLE, "reason": exc.reason,
                    "detail": exc.detail, "values": None}
        except Exception as exc:  # noqa: BLE001
            return {"status": STATUS_UNAVAILABLE, "reason": REASON_INVALID_OBJECTIVE,
                    "detail": f"{type(exc).__name__}: {exc}", "values": None}
        return {"status": STATUS_OK, "reason": "ok", "detail": None,
                "values": value.detach().cpu().numpy()}


@dataclass(frozen=True)
class SizeAwareAcquisitionResult:
    """Wrapper around the v1 acquisition carrying the size-table identity."""

    base: MetricAcquisitionResult
    table_id: str = ""
    objective_policy: str = SIZE5_POLICY
    n_components: int = 6
    require_authority: str | None = AUTHORITY_SOLVED_MESH
    table_checksum: str = ""
    identity: dict = field(default_factory=dict)
    table: CandidateCostTable | None = field(default=None, repr=False, compare=False)

    @property
    def status(self) -> str:
        return self.base.status

    @property
    def reason(self) -> str:
        return self.base.reason

    @property
    def detail(self) -> str | None:
        return self.base.detail

    @property
    def ok(self) -> bool:
        return self.base.status == STATUS_OK

    @property
    def acq(self):
        return self.base.acq

    @property
    def acq_seed(self) -> int:
        return self.base.acq_seed

    @property
    def sample_shape(self) -> int:
        return self.base.sample_shape

    @property
    def X_baseline(self):
        return self.base.X_baseline

    @property
    def X_pending(self):
        return self.base.X_pending

    @property
    def timing_s(self) -> float | None:
        return self.base.timing_s

    @property
    def policy(self) -> str:
        return self.objective_policy

    @property
    def library_versions(self) -> dict:
        return self.base.library_versions

    def to_dict(self) -> dict:
        return {
            "status": self.status, "reason": self.reason, "detail": self.detail,
            "policy": self.objective_policy, "table_id": self.table_id,
            "table_checksum": self.table_checksum,
            "n_components": int(self.n_components),
            "require_authority": self.require_authority,
            "acq_seed": self.acq_seed, "sample_shape": self.sample_shape,
            "prune_baseline": self.base.prune_baseline,
            "library_versions": dict(self.library_versions or {}),
            "timing_s": self.timing_s, "identity": dict(self.identity),
        }


def size5_identity(model_result, table: CandidateCostTable, *, require_authority: str | None,
                   acq_seed: int, sample_shape: int, n_components: int = 6,
                   fitness_id: str = "", provenance: Mapping | None = None) -> dict:
    """Identity covering policy, table checksum, objective/fitness, model and provenance."""
    payload = {
        "schema": IDENTITY_SCHEMA, "policy": SIZE5_POLICY,
        "table_id": table.table_id, "table_n": len(table),
        "require_authority": require_authority, "n_components": int(n_components),
        "objective": "U=-(sum(acoustic_samples)+size_cost(X))",
        "acq_seed": int(acq_seed), "sample_shape": int(sample_shape),
        "fitness_id": str(fitness_id or ""),
        "model_hash": str(getattr(model_result, "model_hash", "") or ""),
        "artifact_checksum": str(getattr(model_result, "artifact_checksum", "") or ""),
        "library_versions": {k: str(v) for k, v in (library_versions() or {}).items()},
        "provenance": dict(provenance or {}),
    }
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return {"schema": IDENTITY_SCHEMA, "policy": SIZE5_POLICY,
            "table_id": table.table_id,
            "identity_hash": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "payload": payload}


def _unavailable_size_acq(reason: str, detail: str, *, table_id: str = "",
                          require_authority: str | None = AUTHORITY_SOLVED_MESH,
                          acq_seed: int = 0, sample_shape: int = SAMPLER_SAMPLE_SHAPE,
                          n_components: int = 6) -> SizeAwareAcquisitionResult:
    base = MetricAcquisitionResult(
        status=STATUS_UNAVAILABLE, reason=reason, detail=detail, acq_seed=int(acq_seed),
        sample_shape=int(sample_shape), policy=SIZE5_POLICY, library_versions=library_versions())
    return SizeAwareAcquisitionResult(
        base=base, table_id=table_id, objective_policy=SIZE5_POLICY,
        n_components=int(n_components), require_authority=require_authority,
        table_checksum=table_id)


def build_size_aware_acquisition(model_result, table, *, acq_seed: int = 0,
                                 sample_shape: int = SAMPLER_SAMPLE_SHAPE,
                                 X_baseline=None, X_pending=None,
                                 require_authority: str | None = AUTHORITY_SOLVED_MESH,
                                 n_components: int = 6, fitness_id: str = "",
                                 provenance: Mapping | None = None
                                 ) -> SizeAwareAcquisitionResult:
    """Build ``qLogNEI`` with the size-aware objective over joint baseline+pending+candidate X."""
    if not isinstance(table, CandidateCostTable):
        return _unavailable_size_acq(REASON_INVALID_TABLE,
                                     f"table is {type(table).__name__}", acq_seed=acq_seed,
                                     sample_shape=sample_shape)
    baseline = X_baseline if X_baseline is not None else getattr(model_result, "train_X", None)
    if baseline is None:
        return _unavailable_size_acq(REASON_MODEL_UNAVAILABLE,
                                     "no observed X_baseline is available",
                                     table_id=table.table_id, acq_seed=acq_seed,
                                     sample_shape=sample_shape, n_components=n_components,
                                     require_authority=require_authority)
    costs, reason, detail = lookup_vector_costs(
        table, baseline, require_authority=require_authority)
    if reason is not None:
        return _unavailable_size_acq(
            reason, f"X_baseline lookup failed: {detail or ''}".strip(),
            table_id=table.table_id, acq_seed=acq_seed, sample_shape=sample_shape,
            n_components=n_components, require_authority=require_authority)
    if X_pending is not None:
        costs_p, reason_p, detail_p = lookup_vector_costs(
            table, X_pending, require_authority=require_authority)
        if reason_p is not None:
            return _unavailable_size_acq(
                reason_p, f"X_pending lookup failed: {detail_p or ''}".strip(),
                table_id=table.table_id, acq_seed=acq_seed, sample_shape=sample_shape,
                n_components=n_components, require_authority=require_authority)
    objective = SizeAwareCompositeObjective(
        table, n_components=n_components, require_authority=require_authority)
    try:
        base = build_metric_acquisition(
            model_result, acq_seed=acq_seed, sample_shape=sample_shape,
            X_baseline=baseline, X_pending=X_pending, objective_fn=objective,
            policy_override=SIZE5_POLICY)
    except Exception as exc:  # noqa: BLE001 - construction failure is tagged, never silent
        return _unavailable_size_acq(
            REASON_MODEL_UNAVAILABLE,
            f"size-aware acquisition construction failed: {type(exc).__name__}: {exc}",
            table_id=table.table_id, acq_seed=acq_seed, sample_shape=sample_shape,
            n_components=n_components, require_authority=require_authority)
    if base.status != STATUS_OK:
        return _unavailable_size_acq(
            base.reason or REASON_MODEL_UNAVAILABLE,
            base.detail or "size-aware acquisition unavailable", table_id=table.table_id,
            acq_seed=acq_seed, sample_shape=sample_shape, n_components=n_components,
            require_authority=require_authority)
    identity = size5_identity(
        model_result, table, require_authority=require_authority, acq_seed=acq_seed,
        sample_shape=sample_shape, n_components=n_components, fitness_id=fitness_id,
        provenance=provenance)
    return SizeAwareAcquisitionResult(
        base=base, table_id=table.table_id, objective_policy=SIZE5_POLICY,
        n_components=n_components, require_authority=require_authority,
        table_checksum=table.table_id, identity=identity, table=table)


def evaluate_size_aware_candidates(acq_result: SizeAwareAcquisitionResult, X, *,
                                   chunk_size: int = POOL_CHUNK_SIZE,
                                   require_authority: str | None = None
                                   ) -> MetricAcquisitionScores:
    """Evaluate q=1 candidates in chunks, pre-validating every exact-vector lookup."""
    started = time.perf_counter()
    if not isinstance(acq_result, SizeAwareAcquisitionResult):
        return MetricAcquisitionScores(
            status=STATUS_UNAVAILABLE, reason=REASON_INVALID_TABLE,
            detail="expected SizeAwareAcquisitionResult", chunk_size=int(chunk_size),
            timing_s=time.perf_counter() - started)
    if not acq_result.ok:
        return MetricAcquisitionScores(
            status=STATUS_UNAVAILABLE, reason=acq_result.reason, detail=acq_result.detail,
            chunk_size=int(chunk_size), acq_seed=int(acq_result.acq_seed),
            timing_s=time.perf_counter() - started)
    try:
        arr = np.asarray(X, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        return MetricAcquisitionScores(
            status=STATUS_UNAVAILABLE, reason=REASON_INVALID_X, detail=str(exc),
            chunk_size=int(chunk_size), acq_seed=int(acq_result.acq_seed),
            timing_s=time.perf_counter() - started)
    if arr.ndim != 2 or not np.all(np.isfinite(arr)):
        return MetricAcquisitionScores(
            status=STATUS_UNAVAILABLE, reason=REASON_INVALID_X,
            detail=f"candidate X must be finite 2-D, got shape {arr.shape}",
            chunk_size=int(chunk_size), acq_seed=int(acq_result.acq_seed),
            timing_s=time.perf_counter() - started)
    authority = (acq_result.require_authority if require_authority is None
                 else require_authority)
    if acq_result.table is None:
        return MetricAcquisitionScores(
            status=STATUS_UNAVAILABLE, reason=REASON_INVALID_TABLE,
            detail="size-aware acquisition has no bound cost table; the table object is "
                   "required for exact lookup (never reconstruct from a label)",
            chunk_size=int(chunk_size), acq_seed=int(acq_result.acq_seed),
            timing_s=time.perf_counter() - started)
    costs, reason, detail = lookup_vector_costs(acq_result.table, arr,
                                                require_authority=authority)
    if reason is not None:
        return MetricAcquisitionScores(
            status=STATUS_UNAVAILABLE, reason=reason,
            detail=f"candidate lookup failed: {detail or ''}".strip(),
            chunk_size=int(chunk_size), acq_seed=int(acq_result.acq_seed),
            timing_s=time.perf_counter() - started)
    return evaluate_metric_candidates(acq_result, arr, chunk_size=chunk_size)


def evaluate_size_aware_slate(model_result, table, *, X_baseline, X_candidates,
                              X_pending=None, acq_seed: int = 0,
                              sample_shape: int = SAMPLER_SAMPLE_SHAPE,
                              chunk_size: int = POOL_CHUNK_SIZE,
                              require_authority: str | None = AUTHORITY_SOLVED_MESH,
                              n_components: int = 6) -> dict:
    """Fixed-slate evaluation: predicted posterior-mean total and qLogNEI, kept separate."""
    started = time.perf_counter()
    acq = build_size_aware_acquisition(
        model_result, table, acq_seed=acq_seed, sample_shape=sample_shape,
        X_baseline=X_baseline, X_pending=X_pending, require_authority=require_authority,
        n_components=n_components)
    if not acq.ok:
        return {"status": STATUS_UNAVAILABLE, "reason": acq.reason, "detail": acq.detail,
                "predicted": None, "acquisition": None, "identity": {}, "timing_s": None}
    try:
        arr = np.asarray(X_candidates, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        return {"status": STATUS_UNAVAILABLE, "reason": REASON_INVALID_X,
                "detail": str(exc), "predicted": None, "acquisition": None,
                "identity": acq.identity, "timing_s": time.perf_counter() - started}
    costs, reason, detail = lookup_vector_costs(table, arr, require_authority=require_authority)
    if reason is not None:
        return {"status": STATUS_UNAVAILABLE, "reason": reason,
                "detail": f"candidate lookup failed: {detail or ''}".strip(),
                "predicted": None, "acquisition": None, "identity": acq.identity,
                "timing_s": time.perf_counter() - started}
    scores = evaluate_metric_candidates(acq, arr, chunk_size=chunk_size)
    if not scores.ok:
        return {"status": STATUS_UNAVAILABLE, "reason": scores.reason,
                "detail": scores.detail, "predicted": None,
                "acquisition": scores.to_dict(), "identity": acq.identity,
                "timing_s": time.perf_counter() - started}
    predicted = predict_size_aware_total(
        model_result, table, arr, require_authority=require_authority,
        n_components=n_components)
    if predicted["status"] != STATUS_OK:
        return {"status": STATUS_UNAVAILABLE, "reason": predicted["reason"],
                "detail": predicted.get("detail"), "predicted": None,
                "acquisition": scores.to_dict(), "identity": acq.identity,
                "timing_s": time.perf_counter() - started}
    return {
        "status": STATUS_OK, "reason": "ok", "detail": None,
        "predicted": predicted,
        "acquisition": {
            "status": scores.status, "reason": scores.reason,
            "values": None if scores.values is None else scores.values.tolist(),
            "finite_mask": None if scores.finite_mask is None else scores.finite_mask.tolist(),
            "units": ACQUISITION_DIAGNOSTIC_UNITS,
            "acq_seed": scores.acq_seed, "chunk_size": scores.chunk_size,
            "chunks": scores.chunks, "n": scores.n,
        },
        "identity": acq.identity, "table_id": table.table_id,
        "objective_policy": SIZE5_POLICY,
        "timing_s": time.perf_counter() - started,
    }


def predict_size_aware_total(model_result, table, X, *,
                             require_authority: str | None = AUTHORITY_SOLVED_MESH,
                             n_components: int = 6) -> dict:
    """Posterior-mean acoustic sum plus exact table size cost (no acquisition involved)."""
    if not isinstance(table, CandidateCostTable):
        return {"status": STATUS_UNAVAILABLE, "reason": REASON_INVALID_TABLE,
                "detail": f"table is {type(table).__name__}"}
    if model_result is None or getattr(model_result, "status", None) != STATUS_OK \
            or getattr(model_result, "model", None) is None:
        return {"status": STATUS_UNAVAILABLE, "reason": REASON_MODEL_UNAVAILABLE,
                "detail": "no fitted metric model"}
    try:
        arr = np.asarray(X, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        return {"status": STATUS_UNAVAILABLE, "reason": REASON_INVALID_X, "detail": str(exc)}
    if arr.ndim != 2 or not np.all(np.isfinite(arr)):
        return {"status": STATUS_UNAVAILABLE, "reason": REASON_INVALID_X,
                "detail": f"X must be finite 2-D, got shape {arr.shape}"}
    costs, reason, detail = lookup_vector_costs(table, arr, require_authority=require_authority)
    if reason is not None:
        return {"status": STATUS_UNAVAILABLE, "reason": reason,
                "detail": f"size lookup failed: {detail or ''}".strip()}
    torch = _torch()
    try:
        model = model_result.model
        model.eval()
        with torch.no_grad():
            posterior = model.posterior(torch.as_tensor(arr, dtype=torch.float64))
            mean = posterior.mean.detach().cpu().numpy().astype(np.float64)
            variance = posterior.variance.detach().cpu().numpy().astype(np.float64)
    except Exception as exc:  # noqa: BLE001
        return {"status": STATUS_UNAVAILABLE, "reason": REASON_MODEL_UNAVAILABLE,
                "detail": f"{type(exc).__name__}: {exc}"}
    if mean.ndim != 2 or mean.shape[1] != int(n_components) or mean.shape[0] != arr.shape[0]:
        return {"status": STATUS_UNAVAILABLE, "reason": REASON_N_COMPONENTS,
                "detail": f"posterior mean shape {mean.shape} does not match "
                          f"({arr.shape[0]}, {int(n_components)})"}
    acoustic_mean = mean.sum(axis=1)
    size_cost = np.asarray(costs, dtype=np.float64)
    predicted_total = acoustic_mean + size_cost
    total_sd = np.sqrt(np.maximum(variance, 0.0).sum(axis=1))
    records = []
    for i in range(arr.shape[0]):
        hit = table.lookup(arr[i], require_authority=require_authority)
        rec: CostRecord = hit.record
        records.append({"vector_digest": rec.vector_digest, "cost": rec.cost,
                        "utilization": rec.utilization, "authority": rec.authority,
                        "boundary_class": rec.boundary_class})
    return {
        "status": STATUS_OK, "reason": "ok", "detail": None,
        "acoustic_mean": acoustic_mean, "size_cost": size_cost,
        "predicted_total_mean": predicted_total, "predicted_total_sd": total_sd,
        "component_mean": mean,
        "size_records": records, "table_id": table.table_id,
        "objective_policy": SIZE5_POLICY, "units": (
            "predicted_total = posterior mean acoustic component sum + table size cost; "
            "model prediction, not a solved result"),
        "require_authority": require_authority,
    }


__all__ = [
    "SIZE5_POLICY", "IDENTITY_SCHEMA", "ACQUISITION_DIAGNOSTIC_UNITS",
    "REASON_MISSING_VECTOR", "REASON_INVALID_VECTOR", "REASON_MISSING_COST",
    "REASON_AUTHORITY_MISMATCH", "REASON_INVALID_TABLE", "REASON_INVALID_X",
    "REASON_INVALID_SAMPLES", "REASON_DTYPE", "REASON_SHAPE", "REASON_N_COMPONENTS",
    "SizeObjectiveUnavailable", "SizeAwareCompositeObjective",
    "SizeAwareAcquisitionResult", "lookup_vector_costs",
    "build_size_aware_acquisition", "evaluate_size_aware_candidates",
    "evaluate_size_aware_slate", "predict_size_aware_total", "size5_identity",
    "V1_ACQUISITION_UNITS",
]
