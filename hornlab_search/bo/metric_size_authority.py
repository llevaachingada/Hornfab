"""Candidate size-cost authority for size-aware metric BO (work order C2, 2026-12-16).

Proposal time never calls BEM.  The cheap candidate pool derives size from sampled surface
descriptors (:mod:`hornlab_search.bo.data`), which can differ from the **solved-mesh** bbox that
the evaluator uses for the size5 penalty.  This module:

* defines an immutable, checksummed :class:`CandidateCostTable` keyed by the exact normalised
  encoding vector digest **and** the design/mesh identity, never by pool row index;
* makes a missing key, NaN vector or unknown size an explicit ``unavailable`` lookup (never a
  silent nearest neighbour and never zero);
* provides paired error diagnostics (signed W/H/D/u/cost errors, P50/P90/max, boundary class)
  for proxy-vs-solved comparisons, grouped so callers can hold out entire runs;
* declares the CPU cost budget for a shortlist (``max(60 s, 10 % of expected BEM seconds)``).

This is research tooling.  A cheap proxy is never accepted as measured parity, and no safety
ceiling, admission guard or production default is changed.
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping, Sequence

import numpy as np

from .metric_size_parity import recompute_size_cost

TABLE_SCHEMA = "metric-size5-candidate-cost-table-v1"
AUTHORITY_SOLVED_MESH = "solved_mesh_bbox"
AUTHORITY_SAMPLED_PROXY = "sampled_surface_descriptor"
AUTHORITY_PREDICTED_SIZE = "predicted_size_gp"
AUTHORITIES = (AUTHORITY_SOLVED_MESH, AUTHORITY_SAMPLED_PROXY, AUTHORITY_PREDICTED_SIZE)
COST_BUDGET_BASE_S = 60.0
COST_BUDGET_BEM_FRACTION = 0.10
BOUNDARY_CLASSES = ("inside", "near_product_edge", "oversize", "near_ceiling", "unknown")
_NEAR_EDGE_LO = 0.95
_OVERSIZE_LO = 1.05
_NEAR_CEILING_LO = 1.30


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False, default=float)


def vector_digest(vector) -> str:
    """Exact digest of one normalised encoding vector (float64 little-endian bytes)."""
    arr = np.asarray(vector, dtype=np.float64)
    if arr.ndim != 1 or arr.size == 0 or not bool(np.all(np.isfinite(arr))):
        raise ValueError("encoding vector must be a non-empty finite 1-D float64 array")
    return hashlib.sha256(np.ascontiguousarray(arr, dtype="<f8").tobytes()).hexdigest()


def classify_boundary(utilization: float | None) -> str:
    """Research classification of one measured utilization (no admission meaning)."""
    if utilization is None or isinstance(utilization, bool):
        return "unknown"
    try:
        u = float(utilization)
    except (TypeError, ValueError):
        return "unknown"
    if not math.isfinite(u) or u <= 0.0:
        return "unknown"
    if u < _NEAR_EDGE_LO:
        return "inside"
    if u <= _OVERSIZE_LO:
        return "near_product_edge"
    if u < _NEAR_CEILING_LO:
        return "oversize"
    return "near_ceiling"


@dataclass(frozen=True)
class CostRecord:
    """One candidate size-cost authority record, bound to vector + design/mesh identity."""

    vector_digest: str
    design_hash: str
    mesh_hash: str
    authority: str
    width_mm: float | None
    height_mm: float | None
    depth_mm: float | None
    utilization: float | None
    cost: float | None
    soft_penalty: dict | None
    size_policy_id: str = ""
    size_descriptor_id: str = ""
    observation_id: str = ""
    notes: str = ""

    def __post_init__(self):
        if self.authority not in AUTHORITIES:
            raise ValueError(f"unknown size authority {self.authority!r}")
        if not self.vector_digest or not isinstance(self.vector_digest, str):
            raise ValueError("cost record requires a vector digest")
        for key in ("width_mm", "height_mm", "depth_mm", "utilization"):
            value = getattr(self, key)
            if value is not None:
                if (isinstance(value, bool) or not isinstance(value, (int, float))
                        or not math.isfinite(float(value)) or float(value) <= 0.0):
                    raise ValueError(f"cost record {key} must be a finite positive number, "
                                     f"got {value!r}")
        if self.cost is not None:
            if (isinstance(self.cost, bool) or not isinstance(self.cost, (int, float))
                    or not math.isfinite(float(self.cost)) or float(self.cost) < 0.0):
                raise ValueError(f"cost record cost must be finite and >= 0, got {self.cost!r}")
        if self.soft_penalty is not None:
            if not isinstance(self.soft_penalty, Mapping):
                raise ValueError("soft_penalty must be a mapping")
            try:
                w = float(self.soft_penalty["weight"])
                t = float(self.soft_penalty["tolerance"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"soft_penalty needs weight/tolerance: {exc}") from exc
            if not (math.isfinite(w) and w > 0 and math.isfinite(t) and t > 0):
                raise ValueError("soft_penalty weight/tolerance must be positive finite")
        # Internal consistency: measured/predicted records with a cost must carry dimensions
        # and utilization, and the cost must equal the canonical formula.
        if self.cost is not None and self.authority == AUTHORITY_SOLVED_MESH:
            if None in (self.width_mm, self.height_mm, self.depth_mm, self.utilization):
                raise ValueError("solved-mesh size cost requires W/H/D and utilization")
        if self.cost is not None and self.authority == AUTHORITY_PREDICTED_SIZE:
            if self.utilization is None:
                raise ValueError("predicted size cost requires predicted utilization")
        if self.cost is not None:
            if self.soft_penalty is None:
                if float(self.cost) != 0.0:
                    raise ValueError("non-zero cost requires a soft_penalty block")
            elif self.utilization is not None:
                over = max(0.0, float(self.utilization) - 1.0) / float(
                    self.soft_penalty["tolerance"])
                expected = float(self.soft_penalty["weight"]) * over * over
                if abs(expected - float(self.cost)) > 1e-9 * max(1.0, abs(expected)):
                    raise ValueError(f"cost {self.cost!r} disagrees with canonical formula "
                                     f"{expected!r} for utilization {self.utilization!r}")

    @property
    def boundary_class(self) -> str:
        return classify_boundary(self.utilization)

    def to_dict(self) -> dict:
        return {
            "vector_digest": self.vector_digest,
            "design_hash": self.design_hash,
            "mesh_hash": self.mesh_hash,
            "authority": self.authority,
            "width_mm": self.width_mm, "height_mm": self.height_mm, "depth_mm": self.depth_mm,
            "utilization": self.utilization, "cost": self.cost,
            "soft_penalty": None if self.soft_penalty is None else dict(self.soft_penalty),
            "size_policy_id": self.size_policy_id,
            "size_descriptor_id": self.size_descriptor_id,
            "observation_id": self.observation_id,
            "boundary_class": self.boundary_class,
            "notes": self.notes,
        }


def record_from_measured_size(*, vector, size_record: Mapping | None, soft_penalty,
                              design_hash: str = "", mesh_hash: str = "",
                              size_policy_id: str = "", observation_id: str = "",
                              authority: str = AUTHORITY_SOLVED_MESH,
                              notes: str = "") -> CostRecord:
    """Build a record from a solved-mesh ``size_feasibility`` record or a proxy descriptor."""
    digest = vector_digest(vector)
    block = None if soft_penalty is None else {"weight": float(soft_penalty["weight"]),
                                               "tolerance": float(soft_penalty["tolerance"])}
    widths = [None, None, None]
    utilization = None
    descriptor_id = ""
    if isinstance(size_record, Mapping):
        descriptor_id = str(size_record.get("descriptor_id") or "")
        status = size_record.get("status")
        source = size_record.get("source")
        if authority == AUTHORITY_SOLVED_MESH:
            valid = (status == "mesh_measured" and source == "solved_mesh_bbox"
                     and size_record.get("accuracy") == "mesh_bounds")
        else:
            valid = status in ("sampled_surface_descriptor", "mesh_measured")
        if valid:
            vals = []
            for key in ("width_mm", "height_mm", "depth_mm"):
                try:
                    v = float(size_record.get(key))
                except (TypeError, ValueError):
                    v = float("nan")
                vals.append(v if math.isfinite(v) and v > 0 else None)
            try:
                u = float(size_record.get("max_utilization"))
            except (TypeError, ValueError):
                u = float("nan")
            utilization = u if math.isfinite(u) and u > 0 else None
            if all(v is not None for v in vals) and utilization is not None:
                widths = vals
            else:
                utilization = None
    cost = None
    if block is None:
        cost = 0.0
    elif utilization is not None:
        cost = recompute_size_cost(utilization, block)
    elif authority == AUTHORITY_SOLVED_MESH and block is not None:
        # Unknown solved size pays the canonical sentinel in the evaluator, but the cost table
        # must never expose a guessed/zero cost for a candidate lacking a measurement.
        cost = None
    return CostRecord(
        vector_digest=digest, design_hash=str(design_hash), mesh_hash=str(mesh_hash),
        authority=authority, width_mm=widths[0], height_mm=widths[1], depth_mm=widths[2],
        utilization=utilization, cost=cost,
        soft_penalty=block, size_policy_id=str(size_policy_id),
        size_descriptor_id=descriptor_id, observation_id=str(observation_id), notes=notes)


@dataclass(frozen=True)
class CostLookup:
    status: str
    reason: str
    record: CostRecord | None = None
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.status == "ok"

    def to_dict(self) -> dict:
        return {"status": self.status, "reason": self.reason, "detail": self.detail,
                "record": None if self.record is None else self.record.to_dict(),
                "cost": None if self.record is None else self.record.cost}


@dataclass(frozen=True)
class CandidateCostTable:
    """Immutable candidate cost table with deterministic digest and strict lookup."""

    records: tuple[CostRecord, ...]
    soft_penalty: dict | None
    table_id: str = ""
    schema: str = TABLE_SCHEMA
    _by_vector: dict = field(default_factory=dict, repr=False, compare=False)

    def __post_init__(self):
        by_vector: dict[str, CostRecord] = {}
        table_block = None if self.soft_penalty is None else {
            "weight": float(self.soft_penalty["weight"]),
            "tolerance": float(self.soft_penalty["tolerance"])}
        for rec in self.records:
            if rec.soft_penalty != table_block:
                raise ValueError(
                    f"record policy/soft_penalty {rec.soft_penalty!r} disagrees with table "
                    f"soft_penalty {table_block!r}")
            if rec.vector_digest in by_vector:
                other = by_vector[rec.vector_digest]
                if (other.cost, other.utilization, other.design_hash, other.mesh_hash,
                        other.authority) != (rec.cost, rec.utilization, rec.design_hash,
                                             rec.mesh_hash, rec.authority):
                    raise ValueError(
                        f"conflicting candidate cost for vector {rec.vector_digest[:16]}: "
                        f"{by_vector[rec.vector_digest]} vs {rec}")
            else:
                by_vector[rec.vector_digest] = rec
        object.__setattr__(self, "_by_vector", by_vector)
        payload = {
            "schema": self.schema, "soft_penalty": self.soft_penalty,
            "records": [r.to_dict() for r in sorted(
                by_vector.values(), key=lambda r: r.vector_digest)],
        }
        digest = hashlib.sha256(_canonical_json(payload).encode()).hexdigest()
        if self.table_id and str(self.table_id) != digest:
            raise ValueError("cost table_id does not match table content")
        if not self.table_id:
            object.__setattr__(self, "table_id", digest)

    def __len__(self) -> int:
        return len(self._by_vector)

    def lookup(self, vector, *, require_authority: str | None = None,
               require_cost: bool = True) -> CostLookup:
        """Exact-vector lookup.  Missing/NaN/unknown/ wrong-authority never guesses."""
        try:
            digest = vector_digest(vector)
        except ValueError as exc:
            return CostLookup("unavailable", "invalid_vector", detail=str(exc))
        rec = self._by_vector.get(digest)
        if rec is None:
            return CostLookup("unavailable", "missing_vector",
                              detail="no exact vector in the immutable cost table")
        if require_authority is not None and rec.authority != require_authority:
            return CostLookup("unavailable", "authority_mismatch", record=rec,
                              detail=f"table authority {rec.authority!r} != required "
                                     f"{require_authority!r}")
        if rec.cost is None:
            return CostLookup("unavailable", "missing_cost", record=rec,
                              detail="record has no measured cost; unknown is never zero")
        if require_cost and (rec.cost is None or not math.isfinite(float(rec.cost))):
            return CostLookup("unavailable", "nonfinite_cost", record=rec)
        return CostLookup("ok", "ok", record=rec,
                          detail=f"vector digest {digest[:16]}")

    def lookup_many(self, vectors, *, require_authority: str | None = None) -> list[CostLookup]:
        arr = np.asarray(vectors, dtype=np.float64)
        if arr.ndim != 2:
            raise ValueError("vectors must be a 2-D array")
        return [self.lookup(arr[i], require_authority=require_authority)
                for i in range(arr.shape[0])]

    def to_dict(self) -> dict:
        return {
            "schema": self.schema, "table_id": self.table_id,
            "soft_penalty": self.soft_penalty, "n": len(self),
            "records": [r.to_dict() for r in sorted(
                self._by_vector.values(), key=lambda r: r.vector_digest)],
        }


def build_cost_table(records: Iterable[CostRecord], *, soft_penalty=None) -> CandidateCostTable:
    """Build an immutable table; conflicting duplicates raise, exact duplicates collapse."""
    block = None if soft_penalty is None else {"weight": float(soft_penalty["weight"]),
                                               "tolerance": float(soft_penalty["tolerance"])}
    seen: dict[str, CostRecord] = {}
    for rec in records:
        if not isinstance(rec, CostRecord):
            raise TypeError(f"record must be CostRecord, got {type(rec)!r}")
        prev = seen.get(rec.vector_digest)
        if prev is not None:
            a = (prev.cost, prev.utilization, prev.design_hash, prev.mesh_hash, prev.authority)
            b = (rec.cost, rec.utilization, rec.design_hash, rec.mesh_hash, rec.authority)
            if a != b:
                raise ValueError(f"conflicting duplicate candidate cost for "
                                 f"{rec.vector_digest[:16]}")
            continue
        seen[rec.vector_digest] = rec
    return CandidateCostTable(records=tuple(seen[k] for k in sorted(seen)), soft_penalty=block)


# ------------------------------------------------------------------ paired error diagnostics


def _quantile(values: Sequence[float], q: float) -> float | None:
    vals = [float(v) for v in values if math.isfinite(float(v))]
    if not vals:
        return None
    return float(np.quantile(np.asarray(vals, dtype=float), q))


def _stats(signed: Sequence[float]) -> dict:
    vals = [abs(float(v)) for v in signed if math.isfinite(float(v))]
    return {
        "n": len(vals),
        "median_signed": _quantile(signed, 0.5),
        "mean_signed": (float(np.mean([float(v) for v in signed
                                       if math.isfinite(float(v))])) if vals else None),
        "abs_p50": _quantile(vals, 0.5),
        "abs_p90": _quantile(vals, 0.9),
        "abs_max": (max(vals) if vals else None),
    }


def paired_error_diagnostics(pairs: Iterable[Mapping[str, Any]]) -> dict:
    """Summarise proxy-vs-solved paired errors, grouped by family/mount and run holdout.

    Each pair mapping needs ``proxy`` and ``solved`` records (or dicts with
    ``width_mm/height_mm/depth_mm/utilization/cost/boundary_class``) plus optional ``family``,
    ``mount``, ``run_id``.  Signed errors are ``proxy - solved``.
    """
    groups: dict[tuple[str, str], list[dict]] = {}
    runs: set[str] = set()
    for item in pairs:
        proxy = _as_dict(item.get("proxy"))
        solved = _as_dict(item.get("solved"))
        if proxy is None or solved is None:
            continue
        family = str(item.get("family") or "")
        mount = str(item.get("mount") or "unspecified")
        if item.get("run_id"):
            runs.add(str(item["run_id"]))
        errs = {}
        for key in ("width_mm", "height_mm", "depth_mm", "utilization", "cost"):
            pv, sv = proxy.get(key), solved.get(key)
            if (isinstance(pv, (int, float)) and not isinstance(pv, bool)
                    and isinstance(sv, (int, float)) and not isinstance(sv, bool)
                    and math.isfinite(float(pv)) and math.isfinite(float(sv))):
                errs[key] = float(pv) - float(sv)
            else:
                errs[key] = None
        groups.setdefault((family, mount), []).append({
            "errors": errs,
            "proxy_boundary": proxy.get("boundary_class")
            or classify_boundary(proxy.get("utilization")),
            "solved_boundary": solved.get("boundary_class")
            or classify_boundary(solved.get("utilization")),
            "run_id": item.get("run_id"),
        })

    def _summarise(items):
        out = {"n": len(items)}
        for key in ("width_mm", "height_mm", "depth_mm", "utilization", "cost"):
            signed = [it["errors"][key] for it in items if it["errors"][key] is not None]
            out[key] = _stats(signed)
        mismatch = sum(1 for it in items if it["proxy_boundary"] != it["solved_boundary"])
        out["boundary"] = {
            "n_classified": len(items),
            "classification_mismatch": mismatch,
            "proxy_classes": _counts(it["proxy_boundary"] for it in items),
            "solved_classes": _counts(it["solved_boundary"] for it in items),
            "near_edge_or_above": sum(1 for it in items
                                      if (it["solved_boundary"] in (
                                          "near_product_edge", "oversize", "near_ceiling"))),
        }
        return out

    all_items = [it for items in groups.values() for it in items]
    report = {
        "schema": "metric-size5-paired-error-v1",
        "n_pairs": len(all_items),
        "holdout_runs": sorted(runs),
        "n_holdout_runs": len(runs),
        "groups": {f"{fam or 'unknown'}|{mount}": _summarise(items)
                   for (fam, mount), items in sorted(groups.items())},
        "overall": _summarise(all_items),
    }
    return report


def _counts(values) -> dict:
    out: dict[str, int] = {}
    for v in values:
        out[str(v)] = out.get(str(v), 0) + 1
    return out


def _as_dict(rec) -> dict | None:
    if rec is None:
        return None
    if isinstance(rec, CostRecord):
        return rec.to_dict()
    if isinstance(rec, Mapping):
        return dict(rec)
    return None


# ------------------------------------------------------------------ descriptor + budget


def sampled_descriptor_record(*, vector, points, symmetry_plane, soft_penalty,
                              product_limits_mm, design_hash: str = "") -> CostRecord:
    """Cheap sampled-surface descriptor as a labelled proxy record (never exact)."""
    from ..design.size import sampled_surface_extents_mm
    dims = sampled_surface_extents_mm(points, symmetry_plane)
    limits = tuple(float(v) for v in product_limits_mm)
    if len(limits) != 3 or not all(math.isfinite(v) and v > 0 for v in limits):
        raise ValueError("product_limits_mm must be three positive numbers")
    util = max(d / lim for d, lim in zip(dims, limits))
    block = None if soft_penalty is None else {
        "weight": float(soft_penalty["weight"]), "tolerance": float(soft_penalty["tolerance"])}
    rec_payload = {
        "status": "sampled_surface_descriptor", "source": "sampled_surface_descriptor",
        "width_mm": float(dims[0]), "height_mm": float(dims[1]), "depth_mm": float(dims[2]),
        "max_utilization": float(util),
    }
    return record_from_measured_size(
        vector=vector, size_record=rec_payload, soft_penalty=block,
        design_hash=design_hash, authority=AUTHORITY_SAMPLED_PROXY,
        notes="sampled surface proxy; not a solved-mesh measurement")


def shortlist_cpu_budget_s(expected_bem_seconds: float | None = None) -> float:
    """Permissive shortlist CPU budget: max(60 s, 10 % of expected BEM seconds)."""
    if expected_bem_seconds is None or not math.isfinite(float(expected_bem_seconds)):
        return COST_BUDGET_BASE_S
    return max(COST_BUDGET_BASE_S, COST_BUDGET_BEM_FRACTION * float(expected_bem_seconds))


class BudgetTracker:
    """Measure actual wall time against :func:`shortlist_cpu_budget_s`."""

    def __init__(self, expected_bem_seconds: float | None = None):
        self.expected_bem_seconds = expected_bem_seconds
        self.allowed_s = shortlist_cpu_budget_s(expected_bem_seconds)
        self._start = time.perf_counter()

    @property
    def elapsed_s(self) -> float:
        return time.perf_counter() - self._start

    def report(self) -> dict:
        elapsed = self.elapsed_s
        return {
            "elapsed_cpu_s": elapsed, "allowed_cpu_s": self.allowed_s,
            "expected_bem_seconds": self.expected_bem_seconds,
            "within_budget": elapsed <= self.allowed_s,
            "budget_rule": "max(60 s, 0.10 * expected BEM seconds)",
        }


__all__ = [
    "TABLE_SCHEMA", "AUTHORITY_SOLVED_MESH", "AUTHORITY_SAMPLED_PROXY", "AUTHORITIES",
    "COST_BUDGET_BASE_S", "COST_BUDGET_BEM_FRACTION", "BOUNDARY_CLASSES",
    "vector_digest", "classify_boundary", "CostRecord", "record_from_measured_size",
    "CostLookup", "CandidateCostTable", "build_cost_table", "paired_error_diagnostics",
    "sampled_descriptor_record", "shortlist_cpu_budget_s", "BudgetTracker",
]
