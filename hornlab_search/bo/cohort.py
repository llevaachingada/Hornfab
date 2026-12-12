"""Strict evidence gate between S0/R0 and the B2 training selector.

A caller supplies joined S0 catalog and R0 replay rows and independently evidenced,
namespace-qualified *policy* identities. R0 physical/metric/score IDs are per-row
provenance and are deliberately never used as cross-row policy identifiers. In
particular S0's short stored-brief fingerprint is not an R0 resolved-brief hash.
This module does not reconstruct missing evidence or read the dataset.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import math
from typing import Any, Mapping

import numpy as np

from .data import TrainingObservation, build_training_set, is_near_duplicate

POLICY_FIELDS = ("task", "resolved_brief", "target", "score_policy", "metric_policy",
                 "frequency_masks", "backend", "fidelity", "mesh_policy", "frequency_grid",
                 "dependencies", "excitation", "encoding")


@dataclass(frozen=True)
class CohortResult:
    status: str
    reasons: tuple[str, ...]
    observations: tuple[TrainingObservation, ...] = ()
    policy_identity: tuple[tuple[str, str, str], ...] = ()

    @property
    def ok(self):
        return self.status == "ok"


def _known(value):
    if value is None or isinstance(value, bool):
        return False
    if isinstance(value, str):
        return bool(value.strip()) and value.strip().lower() not in {"unknown", "none", "null", "missing"}
    if isinstance(value, (list, tuple, dict)):
        return bool(value)
    if isinstance(value, (int, float)):
        return math.isfinite(float(value))
    return False


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def validate_cohort(rows, *, d: int, objective_version=None) -> CohortResult:
    """Validate the whole requested cohort, returning no observations on any refusal.

    Each row contains ``catalog`` (S0 full record), ``replay`` (R0 result with
    shard/row), ``replay_root`` (the root used by the R0 run), ``x`` (encoded
    vector), and ``policy``. Every policy field is a mapping with nonempty
    ``namespace``, ``value``, and ``evidence`` (a source locator). Its value must
    identify the *shared policy*, not a row-specific R0 identity. Evidence is an
    explicit caller attestation, not a claim this gate independently verified its
    underlying file. S0 root/shard/row and R0 root/shard/row must match.

    ``backend``, ``fidelity``, ``frequency_grid`` and ``dependencies`` identities
    must use namespaces ``s0.backend``, ``s0.fidelity``, ``s0.grid_hash`` and
    ``s0.dependency_hash`` respectively, with values equal to the S0 record.
    Any missing source is ``capability_missing``; a conflict is ``incompatible``.

    Objective identity (WP 0.3): rows pool only when their R0 ``objective_version`` agrees
    with the cohort's declared version. The cohort declares it with ``objective_version``;
    when omitted the first row declares it. A missing or mixed version is ``incompatible``
    (the former hard-coded ``!= 4`` refusal; a uniform v4 cohort is accepted exactly as
    before and a uniform v7 cohort is no longer refused). The score identity itself
    (target, weights, ``metric_source`` and the ``score_policy``/``metric_policy`` claims)
    is already compared across rows below, so version plus those fields is the identity.
    """
    if not isinstance(d, int) or isinstance(d, bool) or d < 1:
        return CohortResult("capability_missing", ("invalid encoding dimension",))
    rows = list(rows)
    if not rows:
        return CohortResult("capability_missing", ("empty cohort",))
    expected = None
    cohort_version = None if objective_version is None else str(objective_version)
    observations = []
    seen_ids = set()
    physical = {}
    for i, row in enumerate(rows):
        prefix = f"row {i}"
        if not isinstance(row, Mapping):
            return CohortResult("capability_missing", (f"{prefix}: row missing",))
        c, r, policy = row.get("catalog"), row.get("replay"), row.get("policy")
        if not all(isinstance(x, Mapping) for x in (c, r, policy)):
            return CohortResult("capability_missing", (f"{prefix}: S0, R0 or policy evidence missing",))
        source = c.get("source")
        if not isinstance(source, Mapping) or not _known(source.get("root")) or not _known(row.get("replay_root")):
            return CohortResult("capability_missing", (f"{prefix}: source root missing",))
        if any(k not in source or k not in r or source[k] is None or r[k] is None
               for k in ("row",)) or source.get("shard_index") is None or r.get("shard") is None:
            return CohortResult("capability_missing", (f"{prefix}: source join key missing",))
        if (str(source["root"]) != str(row["replay_root"]) or
                str(source["shard_index"]) != str(r["shard"]) or str(source["row"]) != str(r["row"])):
            return CohortResult("incompatible", (f"{prefix}: S0/R0 source join mismatch",))
        if r.get("status") != "exact_complete" or r.get("complete") is not True or c.get("ok") is not True:
            return CohortResult("incompatible", (f"{prefix}: replay or source is not complete",))
        row_version = r.get("objective_version")
        if isinstance(row_version, bool) or not _known(row_version):
            return CohortResult("incompatible", (f"{prefix}: objective version missing",))
        if cohort_version is None:
            cohort_version = str(row_version)
        if str(row_version) != cohort_version:
            return CohortResult("incompatible", (
                f"{prefix}: objective version {row_version!r} != cohort v{cohort_version}",))
        cat_version = c.get("objective_version")
        if _known(cat_version) and str(cat_version) != cohort_version:
            return CohortResult("incompatible", (
                f"{prefix}: S0 objective version {cat_version!r} != cohort v{cohort_version}",))
        for key in ("physical_id", "metric_id", "score_id", "design_hash", "metric_source"):
            if not _known(r.get(key)):
                return CohortResult("capability_missing", (f"{prefix}: R0 {key} missing",))
        if not _known(c.get("design_hash")) or not _known(c.get("record_sha256")):
            return CohortResult("capability_missing", (f"{prefix}: S0 record/design provenance missing",))
        if r["design_hash"] != c["design_hash"]:
            return CohortResult("incompatible", (f"{prefix}: S0/R0 design mismatch",))
        diag = r.get("diagnostics")
        if not isinstance(diag, Mapping) or diag.get("ripple_used_response") is not True:
            return CohortResult("capability_missing", (f"{prefix}: response-detrended ripple not evidenced",))
        if not isinstance(r.get("target"), Mapping) or not r["target"] or not isinstance(r.get("weights"), Mapping) or not r["weights"]:
            return CohortResult("capability_missing", (f"{prefix}: resolved target/weights missing",))
        parts = []
        for key in POLICY_FIELDS:
            claim = policy.get(key)
            if not isinstance(claim, Mapping) or not all(_known(claim.get(k)) for k in ("namespace", "value", "evidence")):
                return CohortResult("capability_missing", (f"{prefix}: {key} policy evidence missing",))
            try:
                parts.append((key, str(claim["namespace"]), _canonical(claim["value"])))
            except (ValueError, TypeError):
                return CohortResult("capability_missing", (f"{prefix}: invalid {key} identity",))
        for key, catalog_key in (("backend", "backend"), ("fidelity", "fidelity"),
                                 ("frequency_grid", "grid_hash"), ("dependencies", "dependency_hash")):
            claim = policy[key]
            if not _known(c.get(catalog_key)):
                return CohortResult("capability_missing", (f"{prefix}: S0 {catalog_key} missing",))
            if claim["namespace"] != f"s0.{catalog_key}" or claim["value"] != c[catalog_key]:
                return CohortResult("incompatible", (f"{prefix}: {key} disagrees with S0",))
        for key, namespace, actual in (("task", "s0.config_name", c.get("config_name")),
                                       ("target", "r0.target", r.get("target")),
                                       ("excitation", "s0.excitation", c.get("excitation"))):
            if actual is None or actual == {} or actual == "":
                return CohortResult("capability_missing", (f"{prefix}: {key} source missing",))
            if policy[key]["namespace"] != namespace or policy[key]["value"] != actual:
                return CohortResult("incompatible", (f"{prefix}: {key} disagrees with source",))
        if policy["resolved_brief"]["namespace"] != "r0.resolved_brief_hash":
            return CohortResult("incompatible", (f"{prefix}: resolved brief namespace must be R0",))
        if any(x in set(c.get("unknowns") or ()) for x in ("lib_shas_missing", "dependency_sha_unknown", "solve_freq_grid_missing")):
            return CohortResult("capability_missing", (f"{prefix}: S0 dependency or grid evidence incomplete",))
        current = tuple(parts)
        if expected is None:
            expected = current
            target = _canonical(r["target"])
            weights = _canonical(r["weights"])
            metric_source = r["metric_source"]
        elif current != expected or _canonical(r["target"]) != target or _canonical(r["weights"]) != weights or r["metric_source"] != metric_source:
            return CohortResult("incompatible", (f"{prefix}: cross-row policy or replay mismatch",))
        try:
            x = np.asarray(row.get("x"), dtype=float)
            j = float(r["j"])
            if x.shape != (d,) or not np.all(np.isfinite(x)) or np.any(x < 0) or np.any(x > 1) or not math.isfinite(j):
                raise ValueError("invalid vector or score")
        except (ValueError, TypeError, KeyError):
            return CohortResult("capability_missing", (f"{prefix}: encoded vector or score missing/invalid",))
        oid = f'{source["root"]}:{source["shard_index"]}:{source["row"]}'
        if oid in seen_ids:
            return CohortResult("incompatible", (f"{prefix}: duplicate source row",))
        seen_ids.add(oid)
        signature = (r["metric_id"], r["score_id"], r["design_hash"], x.tobytes(), j)
        old = physical.setdefault(r["physical_id"], signature)
        if old != signature:
            return CohortResult("incompatible", (f"{prefix}: conflicting provenance for same physical solve",))
        observations.append(TrainingObservation(oid, x.copy(), j, geometry_hash=r["design_hash"],
                                                solve_hash=r["physical_id"]))
    return CohortResult("ok", (), tuple(observations), expected or ())


# --------------------------------------------------------------------------- admission contract
#: Retained Q-B floor: no TuRBO warm start/queue admission below this many usable unique
#: compatible observations.  This is the existing gate value, not a new threshold.
MIN_COHORT_ROWS = 100

STATUS_OK = "ok"
STATUS_INCOMPATIBLE = "incompatible"
STATUS_CAPABILITY_MISSING = "capability_missing"
STATUS_INSUFFICIENT = "insufficient_data"
STATUS_CONSTANT_TARGET = "constant_target"
STATUS_MODEL_UNAVAILABLE = "model_unavailable"
STATUS_UNAVAILABLE = "unavailable"

COORDINATE_EXACT = "exact"
COORDINATE_RECONSTRUCTED = "reconstructed"
COORDINATE_UNVERIFIED = "unverified"

IDENTITY_FIELDS = ("design_hash", "mesh_hash", "solve_hash", "source", "fidelity",
                   "brief_content_hash", "fitness")


@dataclass(frozen=True)
class CohortRowRefusal:
    """One rejected row with a typed reason; never a fabricated observation."""

    index: int
    observation_id: str | None
    reason: str
    detail: str | None = None

    def to_dict(self) -> dict:
        return {"index": int(self.index), "observation_id": self.observation_id,
                "reason": self.reason, "detail": self.detail}


@dataclass(frozen=True)
class CohortAdmission:
    """Strict cohort admission plus optional locked-model fit (D-17/Q-B contract).

    ``observations`` are the only rows a caller may train on.  A row whose coordinates
    were reconstructed from saved geometry is labelled :data:`COORDINATE_RECONSTRUCTED`
    and approximate; exactness is never claimed without a round-trip check.  The
    locked model still receives raw ``J`` (and derives ``Y=-J``); its ``Standardize(m=1)``
    outcome transform is the output standardization, reported separately in
    ``y_standardization`` for diagnostics.
    """

    status: str
    reasons: tuple[str, ...] = ()
    observations: tuple[TrainingObservation, ...] = ()
    identity: dict = field(default_factory=dict)
    counts: dict = field(default_factory=dict)
    coordinate_status_by_id: dict = field(default_factory=dict)
    refusals: tuple[CohortRowRefusal, ...] = ()
    training: Any = field(default=None, repr=False, compare=False)
    fit: Any = field(default=None, repr=False, compare=False)
    fit_diagnostics: dict = field(default_factory=dict)
    y_standardization: dict = field(default_factory=dict)
    retry: dict | None = None
    detail: str | None = None

    @property
    def ok(self) -> bool:
        return self.status == STATUS_OK

    def to_dict(self) -> dict:
        eligible = []
        for obs in self.observations:
            coordinate_status = self.coordinate_status_by_id.get(
                obs.observation_id, COORDINATE_UNVERIFIED)
            eligible.append({
                "observation_id": obs.observation_id,
                "design_hash": (obs.geometry_hash or ""),
                "observation_identity_hash": (obs.solve_hash or ""),
                "J": float(obs.J),
                "x": [float(v) for v in np.asarray(obs.x, dtype=float).reshape(-1)],
                "coordinate_status": coordinate_status,
                "approximate": bool(coordinate_status != COORDINATE_EXACT),
            })
        fit_payload = None
        if self.fit is not None:
            fit_payload = (self.fit.to_dict() if hasattr(self.fit, "to_dict")
                           else dict(self.fit) if isinstance(self.fit, Mapping) else None)
        training = None
        if self.training is not None:
            training = {
                "status": getattr(self.training, "status", None),
                "n": getattr(self.training, "n", None),
                "d": getattr(self.training, "d", None),
                "ids": list(getattr(self.training, "ids", ()) or ()),
                "selected_ids": list(getattr(self.training, "selected_ids", ()) or ()),
                "excluded_ids": list(getattr(self.training, "excluded_ids", ()) or ()),
                "n_unique": getattr(self.training, "n_unique", None),
                "active_keys": list(getattr(self.training, "active_keys", ()) or ()),
            }
        return {
            "status": self.status,
            "ok": self.ok,
            "reasons": list(self.reasons),
            "detail": self.detail,
            "identity": dict(self.identity),
            "counts": dict(self.counts),
            "refusals": [row.to_dict() for row in self.refusals],
            "eligible": eligible,
            "training": training,
            "fit": fit_payload,
            "fit_diagnostics": dict(self.fit_diagnostics),
            "y_standardization": dict(self.y_standardization),
            "retry": self.retry,
        }


def _first(mapping, *names, default=None):
    for name in names:
        value = mapping.get(name) if isinstance(mapping, Mapping) else None
        if value is not None and value != "":
            return value
    return default


def _identity_text(value):
    if value is None:
        return None
    if isinstance(value, str):
        return value.strip() or None
    if isinstance(value, bool):
        return None
    if isinstance(value, (Mapping, list, tuple)):
        try:
            return _canonical(value)
        except (TypeError, ValueError):
            return None
    if isinstance(value, (int, float)):
        return None if isinstance(value, float) and not math.isfinite(value) else str(value)
    return str(value)


def _row_design(row):
    block = row.get("design")
    if isinstance(block, Mapping):
        family = block.get("family", row.get("family"))
        params = block.get("params", row.get("params"))
    else:
        family = row.get("family")
        params = row.get("params")
    if family is None or not isinstance(params, Mapping) or not params:
        return None
    return str(family), dict(params)


def _row_observation_id(row, index):
    value = _first(row, "observation_id", "id")
    if value is not None and str(value).strip():
        return str(value)
    return f"row-{index}"


def _row_coordinates(row, *, space, design, design_hash, index, d):
    """Return ``(x, coordinate_status, reason, detail)`` without fabricating a vector."""
    raw_x = _first(row, "x", "active_vector", "unit_vector")
    x_exact = bool(row.get("x_exact", row.get("exact_x", False)))
    if raw_x is not None:
        try:
            x = np.asarray(raw_x, dtype=float).reshape(-1)
        except (TypeError, ValueError) as exc:
            return None, None, "invalid_coordinate", f"vector is not numeric: {exc}"
        if x.size != int(d) or not np.all(np.isfinite(x)):
            return None, None, "invalid_coordinate", (
                f"vector shape {x.shape} does not match d={int(d)} or is nonfinite")
        if np.any(x < 0.0) or np.any(x > 1.0):
            return None, None, "invalid_coordinate", "vector is outside [0,1]"
        if design_hash and space is not None:
            try:
                rebuilt = space.denormalize(x)
                rebuilt_hash = rebuilt.hash()
            except (TypeError, ValueError, AttributeError) as exc:
                return None, None, "round_trip_mismatch", f"denormalize refused: {exc}"
            if str(rebuilt_hash) != str(design_hash):
                reason = ("exact_coordinate_mismatch" if x_exact else "round_trip_mismatch")
                return None, None, reason, (
                    f"vector rebuilds {rebuilt_hash!r}, not the recorded design "
                    f"{design_hash!r}")
        status = COORDINATE_EXACT if x_exact else COORDINATE_UNVERIFIED
        return x, status, None, None
    if x_exact:
        return None, None, "coordinates_unavailable", "x_exact was declared but no vector was supplied"
    if space is None or design is None:
        return None, None, "coordinates_unavailable", (
            "no exact vector and no design/space available for reconstruction")
    family, params = design
    try:
        from hornlab_search.types import Design
        built = Design(str(family), dict(params))
        x = np.asarray(space.normalize(built), dtype=float).reshape(-1)
    except ValueError as exc:
        return None, None, "normalize_refused", (
            f"GeneratedSpace.normalize refused the saved design: {exc}")
    except (TypeError, AttributeError, KeyError) as exc:
        return None, None, "normalize_refused", (
            f"saved design cannot be normalized: {type(exc).__name__}: {exc}")
    if x.size != int(d) or not np.all(np.isfinite(x)):
        return None, None, "invalid_coordinate", (
            f"reconstructed vector shape {x.shape} does not match d={int(d)} or is nonfinite")
    if np.any(x < 0.0) or np.any(x > 1.0):
        return None, None, "normalize_out_of_bounds", "reconstructed vector is outside [0,1]"
    if design_hash:
        try:
            rebuilt_hash = space.denormalize(x).hash()
        except (TypeError, ValueError, AttributeError) as exc:
            return None, None, "round_trip_mismatch", f"denormalize refused: {exc}"
        if str(rebuilt_hash) != str(design_hash):
            return None, None, "round_trip_mismatch", (
                f"reconstructed vector rebuilds {rebuilt_hash!r}, not {design_hash!r}")
    return x, COORDINATE_RECONSTRUCTED, None, None


def _fit_cohort(training, *, fit_fn, seed):
    """Call the locked fit once through the D-17 bounded retry helper."""
    from .model import fit_with_retry
    return fit_with_retry(training, seed=int(seed), _fit=fit_fn)


def admit_observations(rows, *, d: int, space=None, objective_version=None,
                       min_rows: int = MIN_COHORT_ROWS, n_max: int = 256, seed: int = 0,
                       fit: bool = True, _fit=None) -> CohortAdmission:
    """Strict, row-census admission for a warm-start / TuRBO training cohort.

    Unlike :func:`validate_cohort` (joined S0/R0 evidence), this adapter accepts saved
    run/benchmark rows.  Every row must carry the exact compatible observation identity
    ``design_hash + mesh_hash + solve_hash + source + fidelity + brief_content_hash +
    fitness``; all admitted rows must share one mesh/solve/source/fidelity/brief/fitness
    pin.  ``GeneratedSpace.normalize`` refusals are caught as a typed row refusal, never
    turned into a coordinate or a measurement.  Coordinates reconstructed from saved
    geometry are labelled :data:`COORDINATE_RECONSTRUCTED` (approximate); only an
    explicit ``x_exact=True`` vector that round-trips to the recorded design is
    :data:`COORDINATE_EXACT`.

    Duplicate identities with exactly equal output and coordinates are deduplicated;
    a different output (or coordinate) for one identity refuses the cohort as
    ``incompatible``.  Nonfinite outputs and constant targets are typed refusals.  The
    locked model's output standardization is reported by :func:`fit_model`; the
    optional fit uses :func:`~.model.fit_with_retry`, which retries exactly once only
    after ``model_unavailable`` and otherwise returns a typed refusal.  No row is
    invented and no failure penalty is added to the GP target.
    """
    if not isinstance(d, int) or isinstance(d, bool) or d < 1:
        return CohortAdmission(STATUS_CAPABILITY_MISSING, ("invalid encoding dimension",))
    if not isinstance(min_rows, int) or isinstance(min_rows, bool) or min_rows < 1:
        return CohortAdmission(STATUS_CAPABILITY_MISSING, ("invalid minimum row floor",))
    rows = list(rows)
    if not rows:
        return CohortAdmission(STATUS_CAPABILITY_MISSING, ("empty cohort",))
    counts = {
        "input": len(rows), "admitted": 0, "duplicates": 0, "refused": 0,
        "normalize_refused": 0, "round_trip_mismatch": 0, "nonfinite_output": 0,
        "identity_missing": 0, "conflicting_output": 0, "conflicting_coordinates": 0,
        "identity_conflict": 0, "invalid_coordinate": 0, "coordinates_unavailable": 0,
    }
    refusals: list[CohortRowRefusal] = []
    observations: list[TrainingObservation] = []
    coordinate_by_id: dict[str, str] = {}
    by_identity: dict[tuple, tuple[TrainingObservation, np.ndarray, float, str]] = {}
    design_identities: dict[str, tuple] = {}
    pins: dict[str, str] = {}
    incompatible_reasons: list[str] = []
    cohort_version = None if objective_version is None else str(objective_version)

    def refuse(index, oid, reason, detail=None, *, incompatible=False):
        counts["refused"] += 1
        counts[reason] = counts.get(reason, 0) + 1
        refusals.append(CohortRowRefusal(index, oid, reason, detail))
        if incompatible:
            incompatible_reasons.append(f"row {index}: {reason}")

    for index, row in enumerate(rows):
        if not isinstance(row, Mapping):
            refuse(index, f"row-{index}", "row_missing", "row is not an object")
            continue
        oid = _row_observation_id(row, index)
        design = _row_design(row)
        design_hash = _identity_text(_first(row, "design_hash", "design_id"))
        mesh_hash = _identity_text(_first(row, "mesh_hash", "mesh_spec_hash"))
        solve_hash = _identity_text(_first(row, "solve_hash", "solve_spec_hash"))
        source = _identity_text(_first(row, "source", "source_identity", "backend"))
        fidelity = _identity_text(_first(row, "fidelity", "mode", "tier"))
        brief_value = _first(row, "brief_content_hash", "brief_hash")
        if brief_value is None:
            generator = row.get("generator")
            if isinstance(generator, Mapping):
                brief_value = generator.get("brief_hash")
        brief = _identity_text(brief_value)
        fitness = _identity_text(_first(row, "fitness", "objective_version"))
        row_version = _first(row, "objective_version")
        if row_version is not None and cohort_version is not None \
                and str(row_version) != cohort_version:
            refuse(index, oid, "identity_conflict",
                   f"objective version {row_version!r} != cohort v{cohort_version}",
                   incompatible=True)
            continue
        if cohort_version is None and row_version is not None:
            cohort_version = str(row_version)
        if not all((design_hash, mesh_hash, solve_hash, source, fidelity, brief, fitness)):
            missing = [name for name, value in zip(IDENTITY_FIELDS,
                                                   (design_hash, mesh_hash, solve_hash,
                                                    source, fidelity, brief, fitness))
                       if not value]
            refuse(index, oid, "identity_missing",
                   "missing exact identity field(s): " + ", ".join(missing))
            continue
        identity = (design_hash, mesh_hash, solve_hash, source, fidelity, brief, fitness)
        # One cohort cannot mix mesh/solve specs or policy identities, even when each row
        # is individually complete.  A conflict is a cohort incompatibility, not a silent
        # per-row exclusion.
        if not pins:
            pins = {"mesh_hash": mesh_hash, "solve_hash": solve_hash, "source": source,
                    "fidelity": fidelity, "brief_content_hash": brief, "fitness": fitness}
        else:
            conflict = [name for name, value in (
                ("mesh_hash", mesh_hash), ("solve_hash", solve_hash), ("source", source),
                ("fidelity", fidelity), ("brief_content_hash", brief), ("fitness", fitness))
                if pins[name] != value]
            if conflict:
                refuse(index, oid, "identity_conflict",
                       "cohort pin conflict: " + ", ".join(conflict), incompatible=True)
                continue
        prior_design = design_identities.get(design_hash)
        if prior_design is not None and prior_design != identity:
            refuse(index, oid, "identity_conflict",
                   "the same design hash carries a different observation identity",
                   incompatible=True)
            continue
        output = _first(row, "J", "objective", "j")
        try:
            J = float(output)
        except (TypeError, ValueError):
            refuse(index, oid, "nonfinite_output", "J/objective is missing or not numeric")
            continue
        if not math.isfinite(J):
            refuse(index, oid, "nonfinite_output", "J/objective is NaN or Inf")
            continue
        x, coordinate_status, reason, detail = _row_coordinates(
            row, space=space, design=design, design_hash=design_hash, index=index, d=d)
        if reason is not None:
            refuse(index, oid, reason, detail)
            continue
        prior = by_identity.get(identity)
        if prior is not None:
            prior_obs, prior_x, prior_j, prior_status = prior
            if float(J) != float(prior_j):
                refuse(index, oid, "conflicting_output",
                       f"same identity has J={J!r} and {float(prior_j)!r}",
                       incompatible=True)
                continue
            same_x = np.array_equal(np.asarray(x, dtype=float),
                                    np.asarray(prior_x, dtype=float))
            exact = str(coordinate_status) == COORDINATE_EXACT
            prior_exact = prior_status == COORDINATE_EXACT
            if same_x:
                if exact and not prior_exact:
                    # Prefer the exact coordinate representation for the same observation.
                    coordinate_by_id.pop(prior_obs.observation_id, None)
                    identity_hash = hashlib.sha256(
                        _canonical(list(identity)).encode("utf-8")).hexdigest()
                    upgraded = TrainingObservation(
                        observation_id=oid, x=np.asarray(x, dtype=float), J=float(J),
                        status="ok", eligible=True, geometry_hash=design_hash,
                        solve_hash=identity_hash)
                    coordinate_by_id[oid] = str(coordinate_status)
                    by_identity[identity] = (upgraded, np.asarray(x, dtype=float), float(J),
                                             str(coordinate_status))
                    counts["coordinate_upgrades"] = counts.get("coordinate_upgrades", 0) + 1
                counts["duplicates"] += 1
                design_identities[design_hash] = identity
                continue
            if exact != prior_exact:
                # One exact and one reconstructed vector for the same observation: keep exact.
                keep_new = exact
                if keep_new:
                    coordinate_by_id.pop(prior_obs.observation_id, None)
                    identity_hash = hashlib.sha256(
                        _canonical(list(identity)).encode("utf-8")).hexdigest()
                    upgraded = TrainingObservation(
                        observation_id=oid, x=np.asarray(x, dtype=float), J=float(J),
                        status="ok", eligible=True, geometry_hash=design_hash,
                        solve_hash=identity_hash)
                    coordinate_by_id[oid] = str(coordinate_status)
                    by_identity[identity] = (upgraded, np.asarray(x, dtype=float), float(J),
                                             str(coordinate_status))
                counts["coordinate_upgrades"] = counts.get("coordinate_upgrades", 0) + 1
                counts["duplicates"] += 1
                design_identities[design_hash] = identity
                continue
            refuse(index, oid, "conflicting_coordinates",
                   "same identity has different coordinate vectors with the same status",
                   incompatible=True)
            continue
        design_identities[design_hash] = identity
        identity_hash = hashlib.sha256(
            _canonical(list(identity)).encode("utf-8")).hexdigest()
        obs = TrainingObservation(
            observation_id=oid, x=np.asarray(x, dtype=float), J=float(J),
            status="ok", eligible=True, geometry_hash=design_hash,
            solve_hash=identity_hash)
        coordinate_by_id[oid] = str(coordinate_status)
        by_identity[identity] = (obs, np.asarray(x, dtype=float), float(J),
                                 str(coordinate_status))

    if incompatible_reasons:
        return CohortAdmission(
            STATUS_INCOMPATIBLE, tuple(incompatible_reasons),
            identity={"pins": dict(pins), "objective_version": cohort_version},
            counts=counts, refusals=tuple(refusals),
            detail="cohort identity/output conflict; no observation is trainable")
    observations = [item[0] for item in by_identity.values()]
    counts["admitted"] = len(observations)
    counts["unique_identities"] = len(by_identity)
    if not observations:
        reason = ("normalize_refused" if counts["normalize_refused"]
                  else "no_usable_rows")
        return CohortAdmission(
            STATUS_CAPABILITY_MISSING, (reason,),
            identity={"pins": dict(pins), "objective_version": cohort_version},
            counts=counts, refusals=tuple(refusals),
            detail="no row survived exact identity, output and coordinate checks")
    if len(observations) < int(min_rows):
        return CohortAdmission(
            STATUS_INSUFFICIENT, ("below_min_rows",),
            observations=tuple(observations),
            identity={"pins": dict(pins), "objective_version": cohort_version,
                      "min_rows": int(min_rows), "usable_unique": len(observations)},
            counts=counts, refusals=tuple(refusals),
            coordinate_status_by_id=dict(coordinate_by_id),
            detail=f"{len(observations)} usable unique compatible rows < {int(min_rows)}")
    j_values = np.asarray([obs.J for obs in observations], dtype=float)
    y_mean = float(np.mean(j_values))
    y_std = float(np.std(j_values, ddof=1)) if j_values.size > 1 else 0.0
    y_var = float(np.var(j_values, ddof=1)) if j_values.size > 1 else 0.0
    from .model import FLAT_VARIANCE_TOL
    if y_var <= FLAT_VARIANCE_TOL:
        return CohortAdmission(
            STATUS_CONSTANT_TARGET, ("constant_target",),
            observations=tuple(observations),
            identity={"pins": dict(pins), "objective_version": cohort_version,
                      "min_rows": int(min_rows), "usable_unique": len(observations)},
            counts=counts, refusals=tuple(refusals),
            coordinate_status_by_id=dict(coordinate_by_id),
            y_standardization={"method": "Standardize(m=1)", "y_mean": y_mean,
                               "y_std": y_std, "y_var": y_var,
                               "note": "constant J leaves no GP signal; no measurement is fabricated"},
            detail=f"sample variance {y_var!r} <= {FLAT_VARIANCE_TOL!r}")
    try:
        training = build_training_set(observations, d=int(d), n_max=int(n_max))
    except (TypeError, ValueError) as exc:
        return CohortAdmission(
            STATUS_CAPABILITY_MISSING, (str(exc),),
            observations=tuple(observations),
            identity={"pins": dict(pins), "objective_version": cohort_version},
            counts=counts, refusals=tuple(refusals),
            coordinate_status_by_id=dict(coordinate_by_id),
            detail="training-set construction refused the admitted rows")
    if getattr(training, "status", None) != "ok":
        return CohortAdmission(
            STATUS_INSUFFICIENT, ("insufficient_eligible_rows",),
            observations=tuple(observations),
            identity={"pins": dict(pins), "objective_version": cohort_version},
            counts=counts, refusals=tuple(refusals), training=training,
            coordinate_status_by_id=dict(coordinate_by_id),
            detail=f"training set status is {getattr(training, 'status', None)!r}")
    x_array = np.asarray(training.X, dtype=float)
    duplicates = int(counts["duplicates"])
    near_duplicates = 0
    if x_array.shape[0] <= 2048:
        seen: list[np.ndarray] = []
        for vector in x_array:
            if seen and is_near_duplicate(vector, seen, 1e-6):
                near_duplicates += 1
            seen.append(vector)
    try:
        condition = float(np.linalg.cond(x_array))
    except (TypeError, ValueError, np.linalg.LinAlgError):
        condition = None
    diagnostics = {
        "n": int(x_array.shape[0]), "d": int(x_array.shape[1]),
        "duplicates": duplicates, "near_duplicates": int(near_duplicates),
        "y_mean": y_mean, "y_std": y_std, "y_var": y_var,
        "x_condition_number": condition,
        "x_min": float(x_array.min()), "x_max": float(x_array.max()),
        "coordinate_statuses": sorted(set(coordinate_by_id.values())),
    }
    standardization = {
        "method": "Standardize(m=1)", "y_mean": y_mean, "y_std": y_std, "y_var": y_var,
        "note": ("the locked model standardizes Y=-J internally; this block is a diagnostic "
                 "summary, not a second transform or a new objective"),
    }
    fit_result = None
    retry = None
    if not fit:
        status = STATUS_OK
        detail = "census only: the caller did not request a model fit"
    else:
        fitter = None
        if _fit is not None:
            fitter = _fit
        else:
            from .model import fit_model as fitter  # noqa: F811 - explicit locked fitter
        try:
            fit_result = _fit_cohort(training, fit_fn=fitter, seed=seed)
        except Exception as exc:  # noqa: BLE001 - fit failure is a typed refusal, never a zero model
            return CohortAdmission(
                STATUS_MODEL_UNAVAILABLE, (f"fit raised {type(exc).__name__}: {exc}",),
                observations=tuple(observations),
                identity={"pins": dict(pins), "objective_version": cohort_version},
                counts=counts, refusals=tuple(refusals), training=training,
                coordinate_status_by_id=dict(coordinate_by_id),
                fit_diagnostics=diagnostics, y_standardization=standardization,
                detail="fit raised; no prediction is fabricated")
        retry = (fit_result.fit or {}).get("retry") if isinstance(
            getattr(fit_result, "fit", None), Mapping) else None
        fit_status = getattr(fit_result, "status", None)
        fit_reason = getattr(fit_result, "reason", None)
        if fit_status == "ok":
            status = STATUS_OK
            detail = None
        elif fit_reason == "capability_missing":
            status = STATUS_CAPABILITY_MISSING
            detail = "optional BoTorch engine is unavailable; no model is fabricated"
        elif fit_reason == "model_unavailable":
            status = STATUS_MODEL_UNAVAILABLE
            detail = "the bounded deterministic retry was exhausted; no prediction is fabricated"
        else:
            status = STATUS_UNAVAILABLE
            detail = f"fit refused: {fit_reason}"
    return CohortAdmission(
        status, (() if status == STATUS_OK else (str(detail or status),)),
        observations=tuple(observations),
        identity={"pins": dict(pins), "objective_version": cohort_version,
                  "min_rows": int(min_rows), "usable_unique": len(observations),
                  "coordinate_statuses": sorted(set(coordinate_by_id.values()))},
        counts=counts, refusals=tuple(refusals), training=training, fit=fit_result,
        coordinate_status_by_id=dict(coordinate_by_id),
        fit_diagnostics=diagnostics, y_standardization=standardization, retry=retry,
        detail=detail)


__all__ = [
    "POLICY_FIELDS", "CohortResult", "CohortRowRefusal", "CohortAdmission",
    "IDENTITY_FIELDS", "MIN_COHORT_ROWS", "COORDINATE_EXACT",
    "COORDINATE_RECONSTRUCTED", "COORDINATE_UNVERIFIED", "validate_cohort",
    "admit_observations",
]
