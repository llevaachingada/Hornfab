"""Measured size-aware composite parity adapter (work order C1, 2026-12-16).

Research-only adapter for ordinary objective-v11 evaluation rows that carry the opt-in soft
size cost (``envelope.soft_penalty``).  It does not change the frozen v11 component schema: the
six weighted acoustic contributions are reconstructed exactly as
:mod:`hornlab_search.bo.metric_training` does, their sum is reconciled against the canonical
acoustic total, and the size cost is recomputed from the recorded **solved-mesh**
``size_feasibility`` record under the requested resolved brief.

    J_total = J_acoustic + weight * (max(0, u - 1) / tolerance) ** 2

with ``u = size_feasibility.max_utilization`` measured on the solved mesh (``design/size.py``).
An unmeasured size pays the canonical sentinel (``weight * NAN_TERM_FILL``) and is always
ineligible for new composite training: unknown is never free, and is never assumed zero.

Evidence-only label: ``metric-size5-v1``.  No objective version is registered and no production
policy is changed.  The row adapter never mutates the input and never repairs a mismatch.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping

import numpy as np

from .metric_contracts import (
    PARITY_ABS_TOL,
    PARITY_REL_TOL,
    V11_COMPONENT_SCHEMA_ID,
    component_schema_hash,
    parity_tolerance,
)
from .metric_training import extract_contributions

POLICY_LABEL = "metric-size5-v1"
SIZE_PARITY_SCHEMA = "metric-size5-parity-v1"
STATUS_OK = "ok"
STATUS_REFUSED = "refused"

REASON_INVALID_ROW = "invalid_row"
REASON_OBJECTIVE_VERSION = "unsupported_objective_version"
REASON_UNSUPPORTED_SCORE = "unsupported_score"
REASON_MISSING_TOTAL = "missing_stored_total"
REASON_NONFINITE_TOTAL = "nonfinite_stored_total"
REASON_VISUAL_FAILURE_ROW = "penalty_row"
REASON_ACOUSTIC_PARITY = "acoustic_parity_mismatch"
REASON_TOTAL_PARITY = "total_parity_mismatch"
REASON_SIZE_TERM_MISMATCH = "size_term_mismatch"
REASON_SIZE_UTILIZATION_MISMATCH = "size_utilization_mismatch"
REASON_SIZE_AUTHORITY = "size_authority_unsupported"
REASON_SIZE_POLICY = "size_policy_mismatch"
REASON_SIZE_FIELDS = "size_fields_invalid"
REASON_SIZE_UNEXPECTED = "unexpected_size_term"
REASON_REPLAY_PARITY = "replay_parity_mismatch"
REASON_COMPONENT = "component_extraction_refused"
REASON_PROXY = "size_measurement_invalid"

#: Terms/keys that mark a row as Home F, speaker_v1 or a failure score rather than plain v11 J.
_FITNESS_SENTINELS = ("fitness_id", "fit_raw", "fit_A1", "fit_load", "fit_angle_miss",
                      "speaker_value", "speaker_score_id", "speaker_l_spk")
_ALLOWED_MEASUREMENT_SOURCES = ("solved_mesh_bbox",)
_ALLOWED_MEASUREMENT_ACCURACY = ("mesh_bounds",)


def _finite(value) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _close(a: float, b: float, *, tol: float | None = None) -> tuple[bool, float]:
    delta = abs(float(a) - float(b))
    limit = parity_tolerance(float(b)) if tol is None else float(tol)
    return delta <= limit, delta


def recompute_size_cost(utilization: float | None, block: Mapping[str, float] | None) -> float:
    """Canonical soft size cost for one measured utilization (``None`` -> sentinel when active)."""
    if block is None:
        return 0.0
    if utilization is None or not math.isfinite(float(utilization)):
        from ..objective.terms import NAN_TERM_FILL
        return float(block["weight"]) * float(NAN_TERM_FILL)
    over = max(0.0, float(utilization) - 1.0) / float(block["tolerance"])
    return float(block["weight"]) * over * over


def normalize_soft_penalty(block, *, where: str = "resolved brief") -> dict | None:
    """Normalize a resolved brief ``soft_penalty`` block or ``None`` (no size term)."""
    if block is None:
        return None
    from ..objective.size_penalty import validate_soft_penalty
    return validate_soft_penalty(dict(block), where, enforce=False)


def _extract_utilization(size_record) -> tuple[float | None, str, str | None]:
    """Return ``(utilization, authority, reason)`` from a recorded size_feasibility mapping."""
    if not isinstance(size_record, Mapping) or not size_record:
        return None, "unknown", "missing size_feasibility record"
    status = size_record.get("status")
    if status == "geometry_unmeasured":
        return None, "unknown", "size record status is geometry_unmeasured"
    if status != "mesh_measured":
        return None, "unknown", f"size record status {status!r} is not mesh_measured"
    source = size_record.get("source")
    accuracy = size_record.get("accuracy")
    if source not in _ALLOWED_MEASUREMENT_SOURCES or accuracy not in _ALLOWED_MEASUREMENT_ACCURACY:
        return (None, "unsupported",
                f"size record source/accuracy {source!r}/{accuracy!r} is not solved_mesh_bbox")
    u = _finite(size_record.get("max_utilization"))
    if u is None or u <= 0.0:
        return None, "invalid", "max_utilization is missing or non-positive"
    for key in ("width_mm", "height_mm", "depth_mm"):
        value = _finite(size_record.get(key))
        if value is None or value <= 0.0:
            return None, "invalid", f"{key} is missing or non-positive"
    return float(u), "solved_mesh_bbox", None


@dataclass(frozen=True)
class SizeParityRow:
    """Tagged result of one measured size-aware parity check."""

    status: str
    reason: str = ""
    detail: str | None = None
    schema: str = SIZE_PARITY_SCHEMA
    policy_label: str = POLICY_LABEL
    observation_id: str = ""
    objective_version: int = 0
    component_schema_id: str = V11_COMPONENT_SCHEMA_ID
    component_schema_hash: str = ""
    component_names: tuple[str, ...] = ()
    acoustic_components: tuple[float, ...] | None = None
    acoustic_reconstructed: float | None = None
    acoustic_parity_abs: float | None = None
    acoustic_parity_tol: float | None = None
    acoustic_j: float | None = None
    j_acoustic_term: float | None = None
    size_authority: str = "none"
    size_measurement_status: str = ""
    width_mm: float | None = None
    height_mm: float | None = None
    depth_mm: float | None = None
    size_utilization: float | None = None
    soft_penalty: dict | None = None
    size_cost: float | None = None
    size_cost_authority: str = ""
    stored_size_penalty: float | None = None
    stored_size_utilization: float | None = None
    j_total_expected: float | None = None
    j_total_stored: float | None = None
    total_parity_abs: float | None = None
    total_parity_tol: float | None = None
    replay_j: float | None = None
    replay_parity_abs: float | None = None
    design_hash: str = ""
    mesh_hash: str = ""
    solve_id: str = ""
    physical_id: str = ""
    brief_hash: str = ""
    size_policy_id: str = ""
    training_eligible: bool = False
    exclusion_reasons: tuple[str, ...] = ()
    uncertainty_scope: str = ("solved mesh bbox is exact for this mesh only; it is not a "
                              "printed-assembly or sampling uncertainty")
    cd_status: str | None = None
    quality_flags: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return self.status == STATUS_OK

    def to_dict(self) -> dict:
        out = {
            "status": self.status, "reason": self.reason, "detail": self.detail,
            "schema": self.schema, "policy_label": self.policy_label,
            "observation_id": self.observation_id,
            "objective_version": int(self.objective_version),
            "component_schema_id": self.component_schema_id,
            "component_schema_hash": self.component_schema_hash,
            "component_names": list(self.component_names),
            "acoustic_components": (None if self.acoustic_components is None
                                    else list(self.acoustic_components)),
            "acoustic_reconstructed": self.acoustic_reconstructed,
            "acoustic_parity_abs": self.acoustic_parity_abs,
            "acoustic_parity_tol": self.acoustic_parity_tol,
            "acoustic_j": self.acoustic_j, "j_acoustic_term": self.j_acoustic_term,
            "size_authority": self.size_authority,
            "size_measurement_status": self.size_measurement_status,
            "width_mm": self.width_mm, "height_mm": self.height_mm, "depth_mm": self.depth_mm,
            "size_utilization": self.size_utilization,
            "soft_penalty": (None if self.soft_penalty is None else dict(self.soft_penalty)),
            "size_cost": self.size_cost, "size_cost_authority": self.size_cost_authority,
            "stored_size_penalty": self.stored_size_penalty,
            "stored_size_utilization": self.stored_size_utilization,
            "j_total_expected": self.j_total_expected,
            "j_total_stored": self.j_total_stored,
            "total_parity_abs": self.total_parity_abs,
            "total_parity_tol": self.total_parity_tol,
            "replay_j": self.replay_j, "replay_parity_abs": self.replay_parity_abs,
            "design_hash": self.design_hash, "mesh_hash": self.mesh_hash,
            "solve_id": self.solve_id, "physical_id": self.physical_id,
            "brief_hash": self.brief_hash, "size_policy_id": self.size_policy_id,
            "training_eligible": bool(self.training_eligible),
            "exclusion_reasons": list(self.exclusion_reasons),
            "uncertainty_scope": self.uncertainty_scope,
            "cd_status": self.cd_status, "quality_flags": list(self.quality_flags),
        }
        return out


def _refuse(reason: str, detail: str | None = None, **field_overrides) -> SizeParityRow:
    fields = dict(status=STATUS_REFUSED, reason=reason, detail=detail,
                  component_schema_hash=component_schema_hash(11))
    fields.update(field_overrides)
    return SizeParityRow(**fields)


def build_size_parity_row(row, *, soft_penalty, weights, params, product_limits_mm=None,
                          boundary_policy_id: str | None = None,
                          brief_hash: str = "", observation_id: str | None = None,
                          size_policy_id: str = "") -> SizeParityRow:
    """Recompute and reconcile one measured v11 (optionally size-penalised) training row.

    ``row`` is a mapping shaped like a stored evaluation record: ``terms``, ``objective`` (the
    stored J total), ``objective_version``, optional ``size_feasibility``, ``replay_j``, identity
    fields (``design_hash``/``mesh_hash``/``solve_hash``/``physical_id``) and status flags
    (``cached``/``mode``).  ``weights`` and ``params`` are the resolved v11 brief inputs used by
    :func:`hornlab_search.bo.metric_training.extract_contributions`.
    """
    schema_hash = component_schema_hash(11)
    if not isinstance(row, Mapping):
        return _refuse(REASON_INVALID_ROW, f"row is {type(row).__name__}, not a mapping")
    oid = str(observation_id if observation_id is not None
              else row.get("physical_id") or row.get("observation_id") or row.get("key") or "")
    terms = row.get("terms")
    if not isinstance(terms, Mapping):
        return _refuse(REASON_INVALID_ROW, "row has no terms mapping", observation_id=oid)

    try:
        block = normalize_soft_penalty(soft_penalty)
    except ValueError as exc:
        return _refuse(REASON_INVALID_ROW, f"invalid soft_penalty block: {exc}", observation_id=oid)

    version_raw = row.get("objective_version")
    if version_raw is None:
        return _refuse(REASON_OBJECTIVE_VERSION, "row has no objective_version",
                       observation_id=oid)
    try:
        version = int(version_raw)
    except (TypeError, ValueError):
        return _refuse(REASON_OBJECTIVE_VERSION, f"objective_version={version_raw!r}",
                       observation_id=oid)
    if version != 11:
        return _refuse(REASON_OBJECTIVE_VERSION,
                       f"size5 parity adapter supports objective_version 11 only, got {version}",
                       observation_id=oid, objective_version=version)

    if row.get("fitness_id") or any(key in terms for key in _FITNESS_SENTINELS):
        return _refuse(REASON_UNSUPPORTED_SCORE,
                       "row carries a Home F / speaker fitness score; this adapter is for "
                       "ordinary v11 J only", observation_id=oid, objective_version=11)

    stored_total = _finite(row.get("objective", row.get("J_total", row.get("total"))))
    if row.get("objective") is None and row.get("J_total") is None and row.get("total") is None:
        return _refuse(REASON_MISSING_TOTAL, "row has no stored objective/J_total",
                       observation_id=oid, objective_version=11,
                       component_schema_hash=schema_hash)
    if stored_total is None:
        return _refuse(REASON_NONFINITE_TOTAL,
                       f"stored objective is not finite: {row.get('objective')!r}",
                       observation_id=oid, objective_version=11,
                       component_schema_hash=schema_hash)

    extraction = extract_contributions(terms, objective_version=11, weights=weights, params=params,
                                       observation_id=oid)
    common = dict(observation_id=oid, objective_version=11,
                  component_schema_hash=schema_hash,
                  component_names=tuple(extraction.component_names or ()),
                  acoustic_components=(None if extraction.components is None
                                       else tuple(float(v) for v in extraction.components)),
                  acoustic_reconstructed=extraction.j_reconstructed,
                  acoustic_parity_abs=extraction.parity_abs,
                  acoustic_parity_tol=extraction.parity_tol,
                  cd_status=extraction.cd_status,
                  quality_flags=tuple(extraction.quality_flags),
                  design_hash=str(row.get("design_hash") or ""),
                  mesh_hash=str(row.get("mesh_hash") or ""),
                  solve_id=str(row.get("solve_hash") or row.get("solve_id") or ""),
                  physical_id=str(row.get("physical_id") or row.get("observation_id") or oid),
                  brief_hash=str(brief_hash or row.get("brief_hash") or ""),
                  size_policy_id=str(size_policy_id or row.get("size_policy_id") or ""))
    if not extraction.ok:
        return _refuse(REASON_COMPONENT, f"{extraction.reason}: {extraction.detail or ''}".strip(),
                       **common)
    acoustic = float(extraction.j)
    j_acoustic_term = _finite(terms.get("J_acoustic"))
    if "J_acoustic" in terms and j_acoustic_term is None:
        return _refuse(REASON_ACOUSTIC_PARITY, "terms.J_acoustic is not finite", **common)
    if j_acoustic_term is not None:
        ok, delta = _close(j_acoustic_term, acoustic)
        if not ok:
            return _refuse(REASON_ACOUSTIC_PARITY,
                           f"terms.J_acoustic={j_acoustic_term!r} differs from reconstructed "
                           f"acoustic total {acoustic!r} by {delta!r}",
                           **{**common, "j_acoustic_term": j_acoustic_term})

    size_record = row.get("size_feasibility")
    if size_record is None:
        size_record = row.get("size_record")
    stored_sp_raw = terms.get("size_penalty")
    stored_su_raw = terms.get("size_utilization")
    stored_sp = _finite(stored_sp_raw) if stored_sp_raw is not None else None
    stored_su = _finite(stored_su_raw) if stored_su_raw is not None else None

    if block is None:
        if stored_sp_raw is not None or stored_su_raw is not None:
            return _refuse(REASON_SIZE_UNEXPECTED,
                           "row stores size_penalty/size_utilization but the resolved brief has "
                           "no soft_penalty block", **common,
                           stored_size_penalty=stored_sp, stored_size_utilization=stored_su)
        size_cost = 0.0
        expected_total = acoustic
        ok, delta = _close(expected_total, stored_total)
        if not ok:
            return _refuse(REASON_TOTAL_PARITY,
                           f"no-size total {expected_total!r} differs from stored objective "
                           f"{stored_total!r} by {delta!r}", **common,
                           j_total_expected=expected_total, j_total_stored=stored_total,
                           total_parity_abs=delta, total_parity_tol=parity_tolerance(stored_total))
        replay_j = _finite(row.get("replay_j")) if row.get("replay_j") is not None else None
        if row.get("replay_j") is not None:
            if replay_j is None:
                return _refuse(REASON_REPLAY_PARITY, "replay_j is not finite", **common)
            ok, rdelta = _close(expected_total, replay_j)
            if not ok:
                return _refuse(REASON_REPLAY_PARITY,
                               f"replay_j={replay_j!r} differs by {rdelta!r}", **common)
        exclusion = _eligibility_exclusions(row, size_unknown=False)
        return SizeParityRow(
            status=STATUS_OK, reason="ok", **common,
            acoustic_j=acoustic, j_acoustic_term=j_acoustic_term,
            size_authority="none", size_measurement_status="not_applicable",
            soft_penalty=None, size_cost=size_cost, size_cost_authority="no_soft_penalty",
            stored_size_penalty=None, stored_size_utilization=None,
            j_total_expected=expected_total, j_total_stored=stored_total,
            total_parity_abs=delta, total_parity_tol=parity_tolerance(stored_total),
            replay_j=replay_j, replay_parity_abs=(None if replay_j is None else rdelta),
            training_eligible=not exclusion, exclusion_reasons=tuple(exclusion))

    # ---- soft penalty active -------------------------------------------------------------
    u, authority, size_reason = _extract_utilization(size_record)
    if authority == "unsupported" or authority == "invalid":
        return _refuse(REASON_SIZE_AUTHORITY if authority == "unsupported" else REASON_SIZE_FIELDS,
                       size_reason, **common, soft_penalty=dict(block),
                       size_authority=authority, size_measurement_status=str(authority))
    if isinstance(size_record, Mapping):
        policy_id = size_record.get("policy_id")
        if boundary_policy_id and policy_id and str(policy_id) != str(boundary_policy_id):
            return _refuse(REASON_SIZE_POLICY,
                           f"size record policy_id {policy_id!r} differs from resolved "
                           f"envelope policy {boundary_policy_id!r}",
                           **common, soft_penalty=dict(block), size_authority=authority)
        if u is not None and product_limits_mm is not None:
            limits = tuple(float(v) for v in product_limits_mm)
            if len(limits) != 3 or not all(math.isfinite(v) and v > 0 for v in limits):
                return _refuse(REASON_INVALID_ROW, "product_limits_mm must be three positive numbers",
                               **common)
            dims = (float(size_record["width_mm"]), float(size_record["height_mm"]),
                    float(size_record["depth_mm"]))
            expected_u = max(d / lim for d, lim in zip(dims, limits))
            if abs(expected_u - u) > 1e-9 * max(1.0, abs(expected_u)):
                return _refuse(REASON_SIZE_UTILIZATION_MISMATCH,
                               f"stored max_utilization {u!r} differs from recomputed "
                               f"{expected_u!r} under the resolved product box {limits!r}",
                               **common, soft_penalty=dict(block), size_authority=authority,
                               size_utilization=u)
    if authority == "unknown":
        size_cost = recompute_size_cost(None, block)
        cost_authority = "unknown_canonical_sentinel"
        size_measurement_status = "unknown"
    else:
        size_cost = recompute_size_cost(u, block)
        cost_authority = "solved_mesh_bbox_recomputed"
        size_measurement_status = "mesh_measured"
    expected_utilization = u if u is not None else -1.0
    if stored_sp_raw is not None:
        if stored_sp is None:
            return _refuse(REASON_SIZE_TERM_MISMATCH, "stored terms.size_penalty is not finite",
                           **common, soft_penalty=dict(block), size_authority=authority)
        ok, delta = _close(stored_sp, size_cost)
        if not ok:
            return _refuse(REASON_SIZE_TERM_MISMATCH,
                           f"stored size_penalty {stored_sp!r} differs from recomputed "
                           f"{size_cost!r} by {delta!r}",
                           **common, soft_penalty=dict(block), size_authority=authority,
                           size_utilization=u, size_cost=size_cost,
                           size_cost_authority=cost_authority)
    if stored_su_raw is not None:
        if stored_su is None:
            return _refuse(REASON_SIZE_UTILIZATION_MISMATCH,
                           "stored terms.size_utilization is not finite",
                           **common, soft_penalty=dict(block), size_authority=authority)
        ok, delta = _close(stored_su, expected_utilization)
        if not ok:
            return _refuse(REASON_SIZE_UTILIZATION_MISMATCH,
                           f"stored size_utilization {stored_su!r} differs from recomputed "
                           f"{expected_utilization!r} by {delta!r}",
                           **common, soft_penalty=dict(block), size_authority=authority,
                           size_utilization=u)

    expected_total = float(acoustic + size_cost)
    ok, delta = _close(expected_total, stored_total)
    if not ok:
        return _refuse(REASON_TOTAL_PARITY,
                       f"expected J_total {expected_total!r} (acoustic {acoustic!r} + size "
                       f"{size_cost!r}) differs from stored objective {stored_total!r} by "
                       f"{delta!r} (tolerance {parity_tolerance(stored_total)!r})",
                       **common, soft_penalty=dict(block), size_authority=authority,
                       size_utilization=u, size_cost=size_cost,
                       size_cost_authority=cost_authority,
                       j_total_expected=expected_total, j_total_stored=stored_total,
                       total_parity_abs=delta, total_parity_tol=parity_tolerance(stored_total))
    replay_j = _finite(row.get("replay_j")) if row.get("replay_j") is not None else None
    replay_abs = None
    if row.get("replay_j") is not None:
        if replay_j is None:
            return _refuse(REASON_REPLAY_PARITY, "replay_j is not finite", **common,
                           soft_penalty=dict(block), size_authority=authority)
        ok, replay_abs = _close(expected_total, replay_j)
        if not ok:
            return _refuse(REASON_REPLAY_PARITY,
                           f"replay_j={replay_j!r} differs from expected J_total "
                           f"{expected_total!r} by {replay_abs!r}",
                           **common, soft_penalty=dict(block), size_authority=authority,
                           size_utilization=u, size_cost=size_cost,
                           j_total_expected=expected_total, j_total_stored=stored_total)

    dims = (None, None, None)
    if isinstance(size_record, Mapping) and authority == "solved_mesh_bbox":
        dims = (_finite(size_record.get("width_mm")), _finite(size_record.get("height_mm")),
                _finite(size_record.get("depth_mm")))
    exclusion = _eligibility_exclusions(row, size_unknown=(authority == "unknown"))
    return SizeParityRow(
        status=STATUS_OK, reason="ok", **common,
        acoustic_j=acoustic, j_acoustic_term=j_acoustic_term,
        size_authority=authority, size_measurement_status=size_measurement_status,
        width_mm=dims[0], height_mm=dims[1], depth_mm=dims[2],
        size_utilization=u, soft_penalty=dict(block), size_cost=size_cost,
        size_cost_authority=cost_authority,
        stored_size_penalty=stored_sp, stored_size_utilization=stored_su,
        j_total_expected=expected_total, j_total_stored=stored_total,
        total_parity_abs=delta, total_parity_tol=parity_tolerance(stored_total),
        replay_j=replay_j, replay_parity_abs=replay_abs,
        training_eligible=not exclusion, exclusion_reasons=tuple(exclusion))


def _eligibility_exclusions(row: Mapping[str, Any], *, size_unknown: bool) -> list[str]:
    reasons: list[str] = []
    if size_unknown:
        reasons.append("size_unknown")
    if row.get("cached") is True:
        reasons.append("cached_row")
    mode = row.get("mode")
    if isinstance(mode, str) and mode.lower() == "verify":
        reasons.append("verify_row")
    if row.get("ok") is False:
        reasons.append("failed_row")
    if row.get("error"):
        reasons.append("error_row")
    return reasons


@dataclass(frozen=True)
class TrainingCountResult:
    checked: int
    eligible: int
    excluded: dict[str, int]
    duplicate_observations: tuple[str, ...]
    conflicting_observations: tuple[str, ...]
    unique_eligible_ids: tuple[str, ...]

    def to_dict(self) -> dict:
        return {
            "checked": self.checked, "eligible": self.eligible,
            "excluded": dict(self.excluded),
            "duplicate_observations": list(self.duplicate_observations),
            "conflicting_observations": list(self.conflicting_observations),
            "unique_eligible_ids": list(self.unique_eligible_ids),
        }


def count_new_training_rows(rows: list[dict]) -> TrainingCountResult:
    """Count new composite-training rows: verify/cache excluded, duplicates deduped, conflicts out.

    Each item is a plain dict produced by :meth:`SizeParityRow.to_dict` plus optional
    ``cached``/``mode`` flags already folded into ``training_eligible``/``exclusion_reasons``.
    """
    excluded: dict[str, int] = {}
    seen: dict[str, str] = {}
    duplicates: list[str] = []
    conflicts: list[str] = []
    eligible_ids: list[str] = []
    unique_cache: dict[str, bool] = {}
    for item in rows:
        reasons = list(item.get("exclusion_reasons") or ())
        for reason in reasons:
            excluded[reason] = excluded.get(reason, 0) + 1
        if not item.get("training_eligible"):
            continue
        oid = str(item.get("observation_id") or item.get("physical_id") or "")
        signature = (
            tuple(round(float(v), 12) for v in (item.get("acoustic_components") or ())),
            None if item.get("size_cost") is None else round(float(item["size_cost"]), 12),
            None if item.get("j_total_expected") is None else round(float(item["j_total_expected"]), 12),
        )
        if not oid:
            continue
        if oid in seen:
            if seen[oid] != repr(signature):
                conflicts.append(oid)
                # a conflicting duplicate removes the id from eligibility entirely
                seen[oid] = None
                unique_cache.pop(oid, None)
            else:
                duplicates.append(oid)
            continue
        seen[oid] = repr(signature)
        unique_cache[oid] = True
    for conflict_id in conflicts:
        seen[conflict_id] = None
    eligible_ids = [oid for oid, sig in seen.items()
                    if sig is not None and oid in unique_cache]
    return TrainingCountResult(
        checked=len(rows), eligible=len(eligible_ids), excluded=excluded,
        duplicate_observations=tuple(dict.fromkeys(duplicates)),
        conflicting_observations=tuple(dict.fromkeys(conflicts)),
        unique_eligible_ids=tuple(eligible_ids))


__all__ = [
    "POLICY_LABEL", "SIZE_PARITY_SCHEMA", "STATUS_OK", "STATUS_REFUSED",
    "REASON_INVALID_ROW", "REASON_OBJECTIVE_VERSION", "REASON_UNSUPPORTED_SCORE",
    "REASON_MISSING_TOTAL", "REASON_NONFINITE_TOTAL", "REASON_ACOUSTIC_PARITY",
    "REASON_TOTAL_PARITY", "REASON_SIZE_TERM_MISMATCH", "REASON_SIZE_UTILIZATION_MISMATCH",
    "REASON_SIZE_AUTHORITY", "REASON_SIZE_POLICY", "REASON_SIZE_FIELDS",
    "REASON_SIZE_UNEXPECTED", "REASON_REPLAY_PARITY", "REASON_COMPONENT",
    "recompute_size_cost", "normalize_soft_penalty", "SizeParityRow", "TrainingCountResult",
    "build_size_parity_row", "count_new_training_rows",
    "PARITY_ABS_TOL", "PARITY_REL_TOL",
]
