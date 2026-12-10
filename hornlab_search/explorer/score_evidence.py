"""Immutable score-evidence identity for the Explorer (SCORING_REVIEW B + C).

The Explorer needs to say, for ONE stored observation, which scoring profile and which
physical artifact produced a number, and it must never blur those identities. This module
is the pure identity/refusal layer:

* :func:`build_profile` -- the profile digest: one full SHA-256 over the canonical resolved
  scoring inputs (objective version and block, the resolved active weights **including the
  nested CD terms**, target, brief, envelope policy, measurement/support policy revisions
  and the scorer's dependency code digests). Paths, comments, prose and display aliases are
  NOT acoustic identity; aliases are retained beside the digest, never inside it.
* :func:`artifact_identity` -- the artifact digest: a canonical response-content digest, an
  immutable-bytes digest, and a solve-context digest (tier, source, frequency/angle grids,
  solved-mesh dimensions and their provenance). Two identical responses in different tiers
  or with different measured boxes cannot share a compatibility key, so they can never
  share a derived total.
* :func:`select_artifact` -- explicit tier selection over ``objective/replay.py``. There is
  no default: the legacy selector silently prefers ``designs/`` and would mix tiers, so a
  caller that cannot name a tier is refused.
* :func:`term_supports` / :func:`admission` -- one support record per term (active, inactive
  and diagnostic-only) and a refusal whenever an ACTIVE term's evidence is absent,
  fallback-filled, non-finite, or missing a required band/angle/window/reference.
* :func:`target_box_utilization` / :func:`derived_total` -- the target-box correction from
  the solved-mesh dimensions against ``envelope_policy(...).product_limits_mm``, applied
  EXACTLY once to an explicit acoustic J. A row whose terms already carry a size
  contribution is refused instead of added to or adjusted by subtraction.
* :func:`validate_release` / :func:`pin_release` -- immutable release manifests: every
  expected member complete or explained, integrity asserted, one active pointer per view,
  and a pinned token that resolves an older sealed release by id. Unknown profiles and
  expired tokens are explicit errors; native J is never a substitute.

Nothing here reads the live index, writes a database, consults the GUI or scores a design.
See ``docs/evidence/archive_rescore_audit_2026-12-08/SCORING_REVIEW.md`` sections B and C.
"""
from __future__ import annotations

import dataclasses
import hashlib
import importlib
import inspect
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

import numpy as np

from ..config import envelope_policy
from ..objective.replay import (ArtifactRef, ArtifactSelectionError, Brief, artifact_ref,
                               resolve_design_artifact)
from ..objective.scalar_v9 import (V9_OPTIONAL_WEIGHTED_KEYS, V9_UNWEIGHTED_KEYS,
                                  V9_WEIGHTED_KEYS)
from ..objective.scalar_v11 import (V11_CD_KEYS, V11_CD_TERM_KEYS, V11Params,
                                   resolve_v11_weights)
from ..objective.size_penalty import size_penalty_terms, soft_penalty_block

__all__ = [
    "PROFILE_SCHEMA", "ARTIFACT_SCHEMA", "RESULT_SCHEMA", "RELEASE_SCHEMA",
    "SUPPORT_POLICY_REVISION", "MEASUREMENT_POLICY_REVISION", "SCORING_DEPENDENCY_MODULES",
    "TIER_SCREEN", "TIER_VERIFY", "TIER_NESTED_VERIFY", "TIERS",
    "TERM_STATUSES", "WEIGHTED_TERM_KEYS", "DIAGNOSTIC_TERM_KEYS", "TERM_KEYS",
    "TERM_EVIDENCE",
    "EvidenceRefusal",
    "canonical_bytes", "canonical_digest", "scorer_code_manifest",
    "ScoreProfile", "build_profile",
    "ArtifactIdentity", "artifact_identity", "response_content_digest",
    "response_bytes_sha256", "select_artifact",
    "TermSupport", "term_supports", "admission",
    "target_box_utilization", "SizeCorrection", "derived_total",
    "build_result", "resolve_result",
    "ReleaseToken", "validate_release", "pin_release", "ensure_fresh",
]

PROFILE_SCHEMA = "hornlab-score-profile-v1"
ARTIFACT_SCHEMA = "hornlab-score-artifact-v1"
RESULT_SCHEMA = "hornlab-score-evidence-result-v1"
RELEASE_SCHEMA = "hornlab-score-release-v1"

#: Revision of the screening support policy (band support, minimum bins, gap cap). The A
#: measurement kernel owns its own revision; a caller that has it passes it explicitly.
SUPPORT_POLICY_REVISION = "explorer-support-v1"
MEASUREMENT_POLICY_REVISION = "explorer-home-measurement-v1"

#: Source modules whose bytes are part of the scoring identity. A change to any of them
#: invalidates reuse of a stored result for a profile (C: "A source-code change affecting any
#: transitive scoring dependency invalidates reuse").
SCORING_DEPENDENCY_MODULES = (
    "hornlab_search.config",
    "hornlab_search.types",
    "hornlab_search.objective.terms",
    "hornlab_search.objective.scalar_v9",
    "hornlab_search.objective.scalar_v10",
    "hornlab_search.objective.scalar_v11",
    "hornlab_search.objective.size_penalty",
)

TIER_SCREEN = "screen"
TIER_VERIFY = "verify"
TIER_NESTED_VERIFY = "nested_verify"
TIERS = (TIER_SCREEN, TIER_VERIFY, TIER_NESTED_VERIFY)

TERM_STATUS_OK = "ok"
TERM_STATUS_INACTIVE = "inactive"
TERM_STATUS_DIAGNOSTIC = "diagnostic"
TERM_STATUSES = (TERM_STATUS_OK, TERM_STATUS_INACTIVE, TERM_STATUS_DIAGNOSTIC,
                 "unsupported", "censored", "missing", "failed")

#: The v11 term row's weighted keys (v9 base + optional + the four CD terms).
WEIGHTED_TERM_KEYS = (tuple(V9_WEIGHTED_KEYS) + tuple(V9_OPTIONAL_WEIGHTED_KEYS)
                      + tuple(V11_CD_TERM_KEYS))
#: Report-only terms: never weighted, retained for diagnosis.
DIAGNOSTIC_TERM_KEYS = (tuple(V9_UNWEIGHTED_KEYS)
                        + tuple(k for k in V11_CD_KEYS if k not in V11_CD_TERM_KEYS))
TERM_KEYS = WEIGHTED_TERM_KEYS + DIAGNOSTIC_TERM_KEYS

#: Which evidence each term needs before it can be admitted. Units follow the review table
#: (coverage/constancy in degrees, ripple/flatness/off-axis in dB, load a ratio, DI slope
#: dB/decade). A weighted term with a missing need is refused even when replay says
#: ``exact_complete``.
TERM_EVIDENCE: dict[str, dict[str, Any]] = {
    "cov_profile": {"unit": "deg", "needs": ("cuts", "band", "angles")},
    "rip": {"unit": "db", "needs": ("cuts", "band")},
    "flat": {"unit": "db", "needs": ("cuts", "band", "reference")},
    "load": {"unit": "ratio", "needs": ("impedance", "loaded_band", "lfp")},
    "dislope": {"unit": "db_per_dec", "needs": ("balloon", "di_reference", "band")},
    "di_roughness": {"unit": "db", "needs": ("balloon", "di_reference", "band")},
    "flat_cv": {"unit": "db", "needs": ("cuts", "band")},
    "hf_floor": {"unit": "db", "needs": ("cuts", "band")},
    "constancy": {"unit": "deg", "needs": ("cuts", "band")},
    "cd_lw": {"unit": "db", "needs": ("balloon", "window", "band")},
    "cd_di_std": {"unit": "db", "needs": ("balloon", "di_reference", "band")},
    "cd_nacc": {"unit": "ratio", "needs": ("balloon", "window", "band")},
    "offaxis_smooth": {"unit": "db", "needs": ("cuts", "angles", "reference", "band")},
    "diag": {"unit": "db", "needs": ()},
    "distd": {"unit": "db", "needs": ()},
    "cd_omega_2pi": {"unit": "none", "needs": ()},
    "cd_status_code": {"unit": "code", "needs": ()},
}

#: Keys that are labels, paths or prose. They are dropped at every mapping level so a
#: comment, path or alias edit cannot change an acoustic identity. Aliases are retained on
#: the :class:`ScoreProfile` (and on results) as explicit display data.
_NON_IDENTITY_KEYS = frozenset({
    "alias", "aliases", "comment", "comments", "config", "config_path", "description",
    "display_name", "doc", "docs", "file", "name", "note", "notes", "path", "prose",
    "source_path",
})

#: Release-manifest fields are pointer/derived data, not part of the sealed release id.
_RELEASE_POINTER_KEYS = frozenset({"active", "release_id", "pointer"})


class EvidenceRefusal(ValueError):
    """Typed refusal from the evidence layer. ``reason`` is a stable code.

    Reasons: ``profile_not_canonical``, ``profile_not_finite``, ``code_manifest_unavailable``,
    ``tier_required``, ``tier_unknown``, ``artifact_missing``, ``artifact_ambiguous``,
    ``artifact_design_mismatch``, ``artifact_not_in_run``, ``artifact_metadata_conflict``,
    ``artifact_mode_mismatch``, ``dimensions_invalid``, ``dimensions_missing``,
    ``grid_missing``, ``response_bytes_missing``, ``source_missing``, ``envelope_invalid``,
    ``acoustic_j_invalid``, ``acoustic_decomposition_missing``, ``size_already_applied``,
    ``evidence_missing``, ``result_missing``, ``profile_unknown``, ``result_conflict``,
    ``release_invalid``, ``publication_incomplete``, ``publication_integrity_failed``,
    ``publication_conflict``, ``release_unpublished``, ``release_ambiguous``,
    ``release_unknown``, ``release_token_mismatch``, ``stale_input``.
    """

    def __init__(self, reason: str, detail: str = ""):
        super().__init__(f"{reason}: {detail}" if detail else str(reason))
        self.reason = str(reason)
        self.detail = str(detail)


# ------------------------------------------------------------------ canonical serialization

def _canonical(value: Any, where: str = "value") -> Any:
    """Canonical JSON-shaped value: sorted mappings, finite numbers, prose excluded.

    Rejects NaN/Inf, non-string mapping keys and unsupported types (never silently coerces
    an identity input). Preserves meaningful array order. Mapping keys in
    :data:`_NON_IDENTITY_KEYS` are dropped at every level.
    """
    if value is None or isinstance(value, str) or isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        number = float(value)
        if not math.isfinite(number):
            raise EvidenceRefusal(
                "profile_not_finite", f"{where} is {value!r}; a canonical identity rejects NaN/Inf")
        return 0.0 if number == 0.0 else number          # -0.0 and 0.0 are one value
    if isinstance(value, (list, tuple)):
        return [_canonical(item, f"{where}[{index}]") for index, item in enumerate(value)]
    if isinstance(value, Mapping):
        out: dict[str, Any] = {}
        for key in sorted(value, key=str):
            if not isinstance(key, str):
                raise EvidenceRefusal(
                    "profile_not_canonical", f"{where} has a non-string key {key!r}")
            if key in _NON_IDENTITY_KEYS:
                continue
            out[key] = _canonical(value[key], f"{where}.{key}")
        return out
    raise EvidenceRefusal(
        "profile_not_canonical",
        f"{where} holds unsupported type {type(value).__name__}; pass plain JSON-shaped data")


def canonical_bytes(payload: Any) -> bytes:
    """Canonical UTF-8 JSON bytes (sorted keys, no whitespace, no NaN)."""
    return json.dumps(_canonical(payload), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode("utf-8")


def canonical_digest(payload: Any, *, prefix: str) -> str:
    """``"<prefix>-<full sha256 hex>"``. Full-length hashes only: no truncation."""
    return f"{prefix}-{hashlib.sha256(canonical_bytes(payload)).hexdigest()}"


def _module_source_sha(module_name: str) -> str:
    try:
        module = importlib.import_module(module_name)
        source = inspect.getsource(module)
    except Exception as exc:  # noqa: BLE001 - a missing dependency is a refusal, not a skip
        raise EvidenceRefusal("code_manifest_unavailable",
                              f"{module_name}: {type(exc).__name__}: {exc}") from exc
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def scorer_code_manifest(modules: Iterable[str] = SCORING_DEPENDENCY_MODULES) -> dict[str, str]:
    """``{module: sha256(source)}`` for the transitive scoring dependencies.

    Source text (not file paths) is hashed, so an install path cannot change the identity
    while a code edit can.
    """
    return {name: _module_source_sha(name) for name in modules}


def _resolved_brief_dict(brief: Brief | Mapping | None) -> dict:
    """The brief mapping itself (``brief_from_config`` wraps it under ``"brief"``)."""
    if isinstance(brief, Brief):
        raw = brief.raw or {}
        inner = raw.get("brief")
        return dict(inner) if isinstance(inner, Mapping) else dict(raw)
    if isinstance(brief, Mapping):
        inner = brief.get("brief")
        return dict(inner) if isinstance(inner, Mapping) else dict(brief)
    return {}


# ------------------------------------------------------------------ profile identity

@dataclass(frozen=True)
class ScoreProfile:
    """One immutable scoring profile: digest, canonical content, resolved weights, aliases."""

    digest: str
    canonical: dict
    objective_version: int
    weights: dict
    aliases: tuple[str, ...]
    support_policy: str
    measurement_policy: str

    def to_dict(self) -> dict:
        return {
            "schema": PROFILE_SCHEMA,
            "digest": self.digest,
            "objective_version": int(self.objective_version),
            "weights": dict(self.weights),
            "aliases": list(self.aliases),
            "support_policy": self.support_policy,
            "measurement_policy": self.measurement_policy,
        }


def _objective_block(brief: Brief) -> Any:
    params = brief.objective_params
    if isinstance(params, V11Params):
        return params.to_block()
    to_block = getattr(params, "to_block", None)
    if callable(to_block):
        return to_block()
    return brief.objective_block


def _resolved_weights(brief: Brief) -> dict[str, float]:
    params = brief.objective_params if isinstance(brief.objective_params, V11Params) else None
    if brief.objective_version == 11:
        return dict(resolve_v11_weights(brief.weights, params))
    return {str(k): float(v) for k, v in dict(brief.weights or {}).items()}


def build_profile(brief: Brief, *, support_policy: str = SUPPORT_POLICY_REVISION,
                  measurement_policy: str = MEASUREMENT_POLICY_REVISION,
                  code_manifest: Mapping[str, str] | None = None,
                  aliases: Iterable[str] = ()) -> ScoreProfile:
    """The profile digest over canonical resolved scoring content.

    ``code_manifest`` defaults to :func:`scorer_code_manifest` (the real dependencies).
    Two loads of the same brief from different paths, with different comments/prose or a
    different display alias, produce ONE digest; a tolerance, weight, target, envelope,
    policy revision or code change produces a different one.
    """
    raw_brief = _resolved_brief_dict(brief)
    policy = envelope_policy(raw_brief)
    envelope = {key: value for key, value in policy.as_dict().items() if key != "policy_id"}
    weights = _resolved_weights(brief)
    content = {
        "schema": PROFILE_SCHEMA,
        "objective_version": int(brief.objective_version),
        "objective": _objective_block(brief),
        "weights": weights,
        "target": dataclasses.asdict(brief.target),
        "brief": raw_brief,
        "envelope": envelope,
        "policy": {"support": str(support_policy), "measurement": str(measurement_policy)},
        "code": dict(code_manifest) if code_manifest is not None else scorer_code_manifest(),
    }
    canonical = _canonical(content)
    names = [brief.name, raw_brief.get("name"), *(aliases or ())]
    alias_tuple = tuple(sorted({n for n in names if isinstance(n, str) and n}))
    return ScoreProfile(
        digest=canonical_digest(content, prefix="score-profile-v1"),
        canonical=canonical,
        objective_version=int(brief.objective_version),
        weights=weights,
        aliases=alias_tuple,
        support_policy=str(support_policy),
        measurement_policy=str(measurement_policy),
    )


# ------------------------------------------------------------------ artifact identity

def _array_sha(array: Any) -> str:
    """Value-canonical array digest: dtype-independent for floats, NaN-payload-insensitive."""
    a = np.asarray(array)
    sha = hashlib.sha256()
    sha.update(f"{a.dtype.kind}{a.dtype.itemsize}:{a.shape}:".encode("ascii"))
    if a.dtype.kind == "f":
        values = a.astype(np.float64, copy=False)
        nan_mask = np.isnan(values)
        sha.update(b"nan:")
        sha.update(nan_mask.tobytes())
        sha.update(b"val:")
        sha.update(np.where(nan_mask, 0.0, values).tobytes())
    elif a.dtype.kind == "c":
        values = a.astype(np.complex128, copy=False)
        sha.update(_array_sha(values.real).encode("ascii"))
        sha.update(_array_sha(values.imag).encode("ascii"))
    else:
        sha.update(np.ascontiguousarray(a).tobytes())
    return sha.hexdigest()


#: Response fields that are part of the artifact's measurable content (never provenance).
RESPONSE_CONTENT_FIELDS = ("freqs_hz", "h_angles_deg", "v_angles_deg", "spl_h_db", "spl_v_db",
                           "balloon_dirs", "spl_balloon_db", "z_throat", "p_h", "p_v",
                           "p_balloon")
GRID_FIELDS = ("freqs_hz", "h_angles_deg", "v_angles_deg")


def response_content_digest(arrays: Mapping[str, Any]) -> str:
    """Digest over the response's canonical array content (names, shapes, values)."""
    seen = {name: _array_sha(arrays[name]) for name in RESPONSE_CONTENT_FIELDS if name in arrays}
    if not seen:
        raise EvidenceRefusal("grid_missing",
                              "no response arrays were supplied; an artifact identity needs the "
                              f"stored response (any of {list(RESPONSE_CONTENT_FIELDS)})")
    if not any(name in arrays for name in GRID_FIELDS):
        raise EvidenceRefusal("grid_missing",
                              "the response carries no stored frequency or angle grid")
    return canonical_digest({"schema": ARTIFACT_SCHEMA, "arrays": seen},
                            prefix="response-content-v1")


def response_bytes_sha256(path) -> str:
    """SHA-256 of the immutable stored response bytes (staleness / provenance)."""
    path = Path(path)
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise EvidenceRefusal("artifact_missing", f"{path}: {exc}") from exc
    return hashlib.sha256(data).hexdigest()


def _valid_dims(dims: Any) -> tuple[float, float, float]:
    if not isinstance(dims, (list, tuple)) or len(dims) != 3:
        raise EvidenceRefusal("dimensions_invalid",
                              f"dimensions must be three (W, H, D) millimetres, got {dims!r}")
    out: list[float] = []
    for value in dims:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise EvidenceRefusal("dimensions_invalid", f"{value!r} is not a number")
        number = float(value)
        if not math.isfinite(number) or number <= 0.0:
            raise EvidenceRefusal("dimensions_invalid",
                                  f"{number!r} is not a finite positive extent in millimetres")
        out.append(number)
    return (out[0], out[1], out[2])


@dataclass(frozen=True)
class ArtifactIdentity:
    """One stored artifact: content digest, context digest and compatibility key."""

    response_sha256: str
    content_digest: str
    context_digest: str
    compatibility_key: str
    tier: str
    source: str
    design_hash: str
    dims_mm: tuple[float, float, float]
    dims_provenance: dict
    grids: dict

    def to_dict(self) -> dict:
        return {
            "schema": ARTIFACT_SCHEMA,
            "response_sha256": self.response_sha256,
            "content_digest": self.content_digest,
            "context_digest": self.context_digest,
            "compatibility_key": self.compatibility_key,
            "tier": self.tier,
            "source": self.source,
            "design_hash": self.design_hash,
            "dims_mm": list(self.dims_mm),
            "dims_provenance": dict(self.dims_provenance),
            "grids": dict(self.grids),
        }


def artifact_identity(*, arrays: Mapping[str, Any], response_sha256: str, tier: str,
                      source: str, design_hash: str, dims_mm: Any,
                      dims_provenance: Mapping | None = None) -> ArtifactIdentity:
    """Identity of ONE artifact from its stored response arrays and solved-mesh dimensions.

    ``response_sha256`` is the immutable stored-bytes digest (:func:`response_bytes_sha256`);
    it is required because provenance must be readable. ``dims_mm`` come from the artifact's
    own solved mesh (``explorer/size_backfill.py::recover_observation_size``), never from a
    ledger row of another tier.
    """
    if tier not in TIERS:
        raise EvidenceRefusal("tier_unknown", f"{tier!r} is not one of {list(TIERS)}")
    if not isinstance(source, str) or not source.strip():
        raise EvidenceRefusal("source_missing", "the solve source/backend must be named")
    if not isinstance(response_sha256, str) or not response_sha256.strip():
        raise EvidenceRefusal("response_bytes_missing",
                              "hash the immutable stored response bytes and pass response_sha256")
    dims = _valid_dims(dims_mm)
    content_digest = response_content_digest(arrays)
    grids = {name: (_array_sha(arrays[name]) if name in arrays else None) for name in GRID_FIELDS}
    provenance = dict(dims_provenance or {})
    context = {
        "schema": ARTIFACT_SCHEMA,
        "tier": tier,
        "source": source,
        "design_hash": design_hash,
        "grids": grids,
        "dims_mm": list(dims),
        "dims_provenance": provenance,
    }
    context_digest = canonical_digest(context, prefix="artifact-context-v1")
    compatibility_key = canonical_digest(
        {"schema": ARTIFACT_SCHEMA, "content": content_digest, "context": context_digest,
         "response_sha256": response_sha256},
        prefix="artifact-v1")
    return ArtifactIdentity(
        response_sha256=response_sha256,
        content_digest=content_digest,
        context_digest=context_digest,
        compatibility_key=compatibility_key,
        tier=tier,
        source=source,
        design_hash=design_hash,
        dims_mm=dims,
        dims_provenance=provenance,
        grids=grids,
    )


def select_artifact(run_dir, design_hash: str, *, artifact_dir=None, mode: str | None = None,
                    require_config: bool = True) -> ArtifactRef:
    """Select ONE tier of a design explicitly, or refuse. There is no default tier.

    The legacy ``replay_run_dir`` selector prefers ``designs/`` when the hash is ambiguous,
    which is exactly the tier mixing section B forbids, so a caller must pass either the
    artifact directory or a named mode. Recorded mode/design metadata is validated by
    ``objective/replay.py`` (``artifact_mode_mismatch`` / ``artifact_metadata_conflict``).
    """
    if artifact_dir is None and mode is None:
        raise EvidenceRefusal(
            "tier_required",
            "pass artifact_dir= or mode= (screen | verify | nested_verify); the legacy default "
            "selector prefers designs/ and cannot prove which tier was scored")
    if mode is not None and mode not in TIERS:
        raise EvidenceRefusal("tier_unknown", f"{mode!r} is not one of {list(TIERS)}")
    try:
        if artifact_dir is not None:
            ref = artifact_ref(run_dir, design_hash, artifact_dir)
            if mode is not None and ref.mode != mode:
                raise EvidenceRefusal(
                    "artifact_mode_mismatch",
                    f"requested {mode!r} but {ref.dir} is the {ref.mode!r} artifact")
            return ref
        return resolve_design_artifact(run_dir, design_hash, mode=mode,
                                       require_config=require_config)
    except ArtifactSelectionError as exc:
        raise EvidenceRefusal(exc.reason, str(exc)) from exc


# ------------------------------------------------------------------ per-term support

@dataclass(frozen=True)
class TermSupport:
    """One support record for one term (active, inactive or diagnostic-only)."""

    term: str
    weight: float
    active: bool
    status: str
    unit: str
    reasons: tuple[str, ...]
    evidence: dict

    def to_dict(self) -> dict:
        return {
            "term": self.term,
            "weight": float(self.weight),
            "active": bool(self.active),
            "status": self.status,
            "unit": self.unit,
            "reasons": list(self.reasons),
            "evidence": dict(self.evidence),
        }


def _term_support(term: str, weight: float, record: Mapping | None,
                  diagnostic_only: bool) -> TermSupport:
    spec = TERM_EVIDENCE[term]
    needs = tuple(spec["needs"])
    record = dict(record or {})
    active = (not diagnostic_only) and weight > 0.0
    if not record:
        if active:
            return TermSupport(term, weight, True, "missing", spec["unit"],
                               ("no evidence record was supplied for an active term",), {})
        status = TERM_STATUS_DIAGNOSTIC if diagnostic_only else TERM_STATUS_INACTIVE
        return TermSupport(term, weight, False, status, spec["unit"],
                           ("weight 0: reported, never admitted" if not diagnostic_only
                            else "diagnostic-only: reported, never weighted"), {})

    reasons: list[str] = []
    status = str(record.get("status") or TERM_STATUS_OK).lower()
    if status not in TERM_STATUSES:
        reasons.append(f"unknown evidence status {status!r}")
        status = "failed"
    fallback = record.get("fallback")
    if fallback:
        reasons.append(f"fallback {fallback!r} is not measured evidence")
        status = "unsupported"
    if active:
        provided = {str(x) for x in (record.get("provided") or ())}
        absent = [need for need in needs if need not in provided]
        if absent:
            reasons.append("missing evidence: " + ", ".join(absent))
            if status == TERM_STATUS_OK:
                status = "missing"
    if record.get("finite") is False:
        reasons.append("non-finite input")
        status = "failed"
    for flag, label in (("band_ok", "band"), ("grid_ok", "grid"), ("reference_ok", "reference"),
                        ("window_ok", "window")):
        if flag in record and record[flag] is False:
            reasons.append(f"{label} requirement not met")
            if status == TERM_STATUS_OK:
                status = "unsupported"
    samples, minimum = record.get("n_samples"), record.get("min_samples")
    if samples is not None and minimum is not None and int(samples) < int(minimum):
        reasons.append(f"{int(samples)} samples in band (minimum {int(minimum)})")
        if status == TERM_STATUS_OK:
            status = "unsupported"
    if not active and status == TERM_STATUS_OK:
        # A clean record on a weight-0 term is reported as inactive/diagnostic; an explicit
        # failure on that term is preserved instead of being hidden behind the label.
        status = TERM_STATUS_DIAGNOSTIC if diagnostic_only else TERM_STATUS_INACTIVE
    return TermSupport(term, weight, active, status, spec["unit"], tuple(reasons), record)


def term_supports(weights: Mapping[str, float] | None,
                  evidence: Mapping[str, Mapping] | None = None) -> dict[str, TermSupport]:
    """One :class:`TermSupport` per term, including inactive and diagnostic-only terms.

    ``weights`` is the resolved weight set (``scalar_v11.resolve_v11_weights``), so the four
    nested CD weights are read from ``objective.cd`` and not from the brief's ``weights:``.
    """
    resolved = dict(weights or {})
    supplied = dict(evidence or {})
    out: dict[str, TermSupport] = {}
    for term in TERM_KEYS:
        raw_weight = resolved.get(term, 0.0)
        try:
            weight = float(raw_weight)
        except (TypeError, ValueError):
            weight = 0.0
        out[term] = _term_support(term, weight if math.isfinite(weight) else 0.0,
                                  supplied.get(term), term in DIAGNOSTIC_TERM_KEYS)
    return out


def admission(supports: Mapping[str, TermSupport]) -> dict:
    """Admit the weighted evidence or list every refusal. Native J is never an argument."""
    refusals = []
    active = 0
    ok = 0
    for term in TERM_KEYS:
        support = supports.get(term)
        if support is None or not support.active:
            continue
        active += 1
        if support.status == TERM_STATUS_OK:
            ok += 1
        else:
            refusals.append({"term": term, "status": support.status,
                             "reasons": list(support.reasons)})
    return {"admitted": not refusals, "refusals": refusals,
            "counts": {"active": active, "ok": ok, "refused": len(refusals)}}


# ------------------------------------------------------------------ target-box correction

def target_box_utilization(dims_mm: Any, brief: Brief | Mapping | None) -> float:
    """``u = max(W/Wlimit, H/Hlimit, D/Dlimit)`` in the envelope's declared W/H/D order."""
    dims = _valid_dims(dims_mm)
    policy = envelope_policy(_resolved_brief_dict(brief))
    limits = tuple(float(v) for v in policy.product_limits_mm)
    if len(limits) != 3 or any((not math.isfinite(v)) or v <= 0.0 for v in limits):
        raise EvidenceRefusal("envelope_invalid",
                              f"product_limits_mm {limits!r} is not three positive extents")
    return max(actual / limit for actual, limit in zip(dims, limits))


@dataclass(frozen=True)
class SizeCorrection:
    """The ONE target-box correction and the three values B requires to stay separate."""

    acoustic_j: float
    utilization: float | None
    penalty: float
    total: float
    penalized: bool
    block: dict | None

    def to_dict(self) -> dict:
        return {
            "acoustic_j": float(self.acoustic_j),
            "utilization": None if self.utilization is None else float(self.utilization),
            "penalty": float(self.penalty),
            "total": float(self.total),
            "penalized": bool(self.penalized),
            "block": dict(self.block) if self.block is not None else None,
        }


def derived_total(acoustic_j: float, *, brief: Brief | Mapping | None, dims_mm: Any = None,
                  terms: Mapping | None = None) -> SizeCorrection:
    """``acoustic J + exactly one target-box penalty``, or a refusal.

    ``terms`` is the replay row: if it already carries ``size_penalty``/``size_utilization``
    the input is size-inclusive (the historical bug applied the new penalty to the saved
    utilization), so the caller must pass the explicit acoustic J instead. No subtraction of
    an "assumed" cost and no addition to a total that already contains size.
    """
    if terms and ("size_penalty" in terms or "size_utilization" in terms):
        raise EvidenceRefusal(
            "size_already_applied",
            "the supplied terms already carry a target-size contribution; pass the explicit "
            "acoustic J (or terms['J_acoustic']) and let this function apply the box once")
    if isinstance(acoustic_j, bool) or not isinstance(acoustic_j, (int, float)):
        raise EvidenceRefusal("acoustic_j_invalid", f"{acoustic_j!r} is not a number")
    j = float(acoustic_j)
    if not math.isfinite(j):
        raise EvidenceRefusal("acoustic_j_invalid", f"{j!r} is not finite")
    block = soft_penalty_block(_resolved_brief_dict(brief))
    if block is None:
        utilization = target_box_utilization(dims_mm, brief) if dims_mm is not None else None
        return SizeCorrection(j, utilization, 0.0, j, False, None)
    if dims_mm is None:
        raise EvidenceRefusal(
            "dimensions_missing",
            "the profile declares envelope.soft_penalty but no solved-mesh dimensions were "
            "supplied; a target-box total cannot be derived")
    utilization = target_box_utilization(dims_mm, brief)
    penalty_terms = size_penalty_terms({"max_utilization": utilization}, block)
    penalty = float(penalty_terms["size_penalty"])
    return SizeCorrection(j, float(penalty_terms["size_utilization"]), penalty, j + penalty,
                          True, dict(block))


# ------------------------------------------------------------------ assembled result

def _replay_field(replay: Any, name: str, default=None):
    if isinstance(replay, Mapping):
        return replay.get(name, default)
    return getattr(replay, name, default)


def build_result(*, profile: ScoreProfile, artifact: ArtifactIdentity, replay: Any,
                 brief: Brief | Mapping | None, acoustic_j: float | None = None,
                 evidence: Mapping[str, Mapping] | None = None,
                 strict: bool = True) -> dict:
    """One immutable result record for (artifact, profile), or a refusal.

    Native ids and native J are retained verbatim under ``"native"``; the derived total never
    replaces them. Active terms without support are refused by default. With
    ``strict=False`` the record is still built for diagnosis, but ``admission`` stays false
    with every reason preserved.
    """
    supports = term_supports(profile.weights, evidence)
    decision = admission(supports)
    if strict and not decision["admitted"]:
        detail = "; ".join(f"{refusal['term']} ({refusal['status']}): "
                           + ", ".join(refusal["reasons"]) for refusal in decision["refusals"])
        raise EvidenceRefusal("evidence_missing", detail)

    terms = dict(_replay_field(replay, "terms", None) or {})
    historical = {
        "J": _replay_field(replay, "j", None),
        "J_acoustic": terms.get("J_acoustic"),
        "size_utilization": terms.get("size_utilization"),
        "size_penalty": terms.get("size_penalty"),
    }
    # The replay row may already carry a size term computed from a SAVED utilization. That
    # value is historical evidence, never the target-box correction: drop it here and apply
    # the box once from the artifact's own dimensions below.
    size_terms = {key: value for key, value in terms.items()
                  if key not in ("size_penalty", "size_utilization")}
    if acoustic_j is None:
        if "J_acoustic" in terms:
            acoustic_j = float(terms["J_acoustic"])
        elif "size_penalty" in terms:
            raise EvidenceRefusal(
                "acoustic_decomposition_missing",
                "the replay row is a size-inclusive total without J_acoustic; the acoustic J "
                "cannot be recovered by subtracting an assumed cost")
        else:
            stored = _replay_field(replay, "j", None)
            if stored is None:
                raise EvidenceRefusal("acoustic_j_invalid",
                                      "the replay row has no J and no acoustic J was supplied")
            acoustic_j = float(stored)
    size = derived_total(acoustic_j, brief=brief, dims_mm=artifact.dims_mm, terms=size_terms)

    v11_complete = bool(_replay_field(replay, "complete", False))
    product_ok = size.utilization is not None and size.utilization <= 1.0
    return {
        "schema": RESULT_SCHEMA,
        "profile": profile.digest,
        "profile_aliases": list(profile.aliases),
        "artifact": artifact.compatibility_key,
        "artifact_identity": artifact.to_dict(),
        "native": {
            "J": _replay_field(replay, "stored_j", None),
            "score_id": _replay_field(replay, "score_id", None),
            "metric_id": _replay_field(replay, "metric_id", None),
            "physical_id": _replay_field(replay, "physical_id", None),
            "status": _replay_field(replay, "status", None),
            "objective_version": _replay_field(replay, "objective_version", None),
        },
        "replay": {
            "status": _replay_field(replay, "status", None),
            "complete": v11_complete,
            "J": _replay_field(replay, "j", None),
            "score_id": _replay_field(replay, "score_id", None),
            "metric_source": _replay_field(replay, "metric_source", None),
            "reasons": list(_replay_field(replay, "reasons", ()) or ()),
        },
        "size": size.to_dict(),
        "historical": historical,
        "terms": [supports[term].to_dict() for term in TERM_KEYS],
        "admission": {
            "measurement_ok": bool(decision["admitted"]),
            "v11_complete": v11_complete,
            "product_ok": bool(product_ok),
            "default_home_shortlist": bool(decision["admitted"] and v11_complete and product_ok),
            "refusals": decision["refusals"],
            "counts": decision["counts"],
        },
    }


def _result_payload_digest(record: Mapping) -> str:
    return canonical_digest({key: value for key, value in record.items()
                             if key not in ("aliases", "display_name")},
                            prefix="result-payload-v1")


def resolve_result(records: Iterable[Mapping], *, artifact_key: str,
                   profile_digest: str) -> dict:
    """The published result for exactly (artifact, profile). Never falls back.

    * no record for the artifact at all -> ``result_missing``;
    * the artifact is published under other profiles only -> ``profile_unknown`` (an unknown
      profile is an explicit error; the native J is not returned as a substitute);
    * more than one record whose payloads differ -> ``result_conflict``.
    """
    candidates = [dict(record) for record in records]
    matches = [record for record in candidates
               if record.get("artifact") == artifact_key
               and record.get("profile") == profile_digest]
    if not matches:
        if any(record.get("artifact") == artifact_key for record in candidates):
            published = sorted({str(record.get("profile")) for record in candidates
                                if record.get("artifact") == artifact_key})
            raise EvidenceRefusal(
                "profile_unknown",
                f"profile {profile_digest!r} is not published for artifact {artifact_key!r} "
                f"(published: {published}); profiles stay separate and native J is not a score")
        raise EvidenceRefusal("result_missing",
                              f"no published result for artifact {artifact_key!r}")
    payloads = {_result_payload_digest(record) for record in matches}
    if len(payloads) > 1:
        raise EvidenceRefusal("result_conflict",
                              f"{len(payloads)} different payloads for one artifact/profile key")
    return matches[0]


# ------------------------------------------------------------------ release / publication

_MEMBER_STATES = ("complete", "refused")


@dataclass(frozen=True)
class ReleaseToken:
    """A pinned release: every read pins the release and its source revision."""

    view: str
    release_id: str
    source_revision: str
    policy_digest: str
    goals: dict
    expected: int
    unique_artifacts: int
    alias_count: int

    def to_dict(self) -> dict:
        return {
            "view": self.view,
            "release_id": self.release_id,
            "source_revision": self.source_revision,
            "policy_digest": self.policy_digest,
            "goals": dict(self.goals),
            "expected": int(self.expected),
            "unique_artifacts": int(self.unique_artifacts),
            "alias_count": int(self.alias_count),
        }


def _release_id(manifest: Mapping) -> str:
    sealed = {key: value for key, value in manifest.items()
              if key not in _RELEASE_POINTER_KEYS}
    return canonical_digest(sealed, prefix="release-v1")


def _require(condition: bool, reason: str, detail: str) -> None:
    if not condition:
        raise EvidenceRefusal(reason, detail)


def validate_release(manifest: Any, *, expected_count: int | None = None) -> ReleaseToken:
    """Validate one frozen release manifest, or refuse. Publication is all-or-nothing."""
    _require(isinstance(manifest, Mapping), "release_invalid", f"{type(manifest).__name__}")
    manifest = dict(manifest)
    _require(manifest.get("schema") == RELEASE_SCHEMA, "release_invalid",
             f"schema must be {RELEASE_SCHEMA!r}, got {manifest.get('schema')!r}")
    view = manifest.get("view")
    _require(isinstance(view, str) and bool(view), "release_invalid", "view is required")
    revision = manifest.get("source_revision")
    _require(isinstance(revision, str) and bool(revision), "release_invalid",
             "source_revision is required")
    policy = manifest.get("policy_digest")
    _require(isinstance(policy, str) and bool(policy), "release_invalid",
             "policy_digest is required")
    goals = manifest.get("goals")
    _require(isinstance(goals, Mapping), "release_invalid", "goals must be a mapping")
    _require(manifest.get("integrity_ok") is True, "publication_integrity_failed",
             "the release has not passed its SQLite integrity/foreign-key checks")

    expected = manifest.get("expected")
    _require(isinstance(expected, int) and not isinstance(expected, bool) and expected >= 0,
             "release_invalid", f"expected must be a non-negative integer, got {expected!r}")
    members = manifest.get("members")
    _require(isinstance(members, (list, tuple)), "release_invalid", "members must be a list")
    if expected_count is not None:
        _require(int(expected_count) == int(expected), "publication_incomplete",
                 f"expected {int(expected_count)} occurrences, manifest declares {expected}")
    _require(len(members) == expected, "publication_incomplete",
             f"expected {expected} members, manifest holds {len(members)}")

    keys: set[str] = set()
    payloads: dict[tuple[str, str], str] = {}
    alias_count = 0
    for index, member in enumerate(members):
        _require(isinstance(member, Mapping), "publication_incomplete",
                 f"member[{index}] is not a mapping")
        key = member.get("key")
        _require(isinstance(key, str) and bool(key), "publication_incomplete",
                 f"member[{index}] has no stable key")
        _require(key not in keys, "publication_conflict", f"duplicate member key {key!r}")
        keys.add(key)
        state = member.get("state")
        _require(state in _MEMBER_STATES, "publication_incomplete",
                 f"member {key!r} is {state!r}; every expected occurrence must be complete "
                 f"or an explained terminal refusal")
        alias_count += 1
        if state == "complete":
            result = member.get("result")
            _require(isinstance(result, Mapping), "publication_incomplete",
                     f"member {key!r} is complete without a result payload")
            profile, artifact_key = result.get("profile"), result.get("artifact")
            _require(isinstance(profile, str) and bool(profile)
                     and isinstance(artifact_key, str) and bool(artifact_key),
                     "publication_incomplete",
                     f"member {key!r} has no profile/artifact identity")
            identity = (artifact_key, profile)
            payload = _result_payload_digest(result)
            if identity in payloads:
                _require(payloads[identity] == payload, "publication_conflict",
                         f"a different payload was already published for {identity}")
            payloads[identity] = payload
        else:
            reason = member.get("reason")
            _require(isinstance(reason, str) and bool(reason.strip()), "publication_incomplete",
                     f"member {key!r} is refused without a reason")

    unique = len(payloads)
    declared_unique = manifest.get("unique_artifacts")
    if declared_unique is not None:
        _require(int(declared_unique) == unique, "publication_incomplete",
                 f"declared {declared_unique} unique scored artifacts, found {unique}")
    declared_aliases = manifest.get("alias_count")
    if declared_aliases is not None:
        _require(int(declared_aliases) == alias_count, "publication_incomplete",
                 f"declared {declared_aliases} aliases, found {alias_count}")

    return ReleaseToken(
        view=view,
        release_id=_release_id(manifest),
        source_revision=revision,
        policy_digest=policy,
        goals={str(k): v for k, v in goals.items()},
        expected=int(expected),
        unique_artifacts=int(unique),
        alias_count=int(alias_count),
    )


def pin_release(releases: Iterable[Mapping], view: str, *, release_id: str | None = None,
                token: ReleaseToken | None = None) -> ReleaseToken:
    """Pin one validated release for a read (active pointer or an explicit sealed id).

    An unknown/expired token or release id is an explicit ``release_unknown``; it never falls
    back to the active pointer. More than one active pointer for a view is ambiguous.
    """
    _require(isinstance(view, str) and bool(view), "release_invalid", "view is required")
    if token is not None:
        _require(token.view == view, "release_token_mismatch",
                 f"token belongs to view {token.view!r}, not {view!r}")
        release_id = token.release_id
    candidates = [manifest for manifest in releases
                  if isinstance(manifest, Mapping) and manifest.get("view") == view]
    if release_id is not None:
        sealed = [manifest for manifest in candidates if _release_id(manifest) == release_id]
        _require(bool(sealed), "release_unknown",
                 f"release {release_id!r} is not retained for view {view!r}; an unknown or "
                 "expired token is an error, never a fallback")
        _require(len(sealed) == 1, "release_ambiguous",
                 f"{len(sealed)} manifests share release id {release_id!r}")
        return validate_release(sealed[0])
    active = [manifest for manifest in candidates if manifest.get("active") is True]
    _require(bool(active), "release_unpublished", f"view {view!r} has no active release")
    _require(len(active) == 1, "release_ambiguous",
             f"view {view!r} has {len(active)} active releases; one active pointer per view")
    return validate_release(active[0])


def ensure_fresh(before: Mapping[str, str], after: Mapping[str, str]) -> None:
    """Refuse a staged row whose input digests changed while it was being computed."""
    keys = set(before) | set(after)
    changed = sorted(key for key in keys if before.get(key) != after.get(key))
    if changed:
        raise EvidenceRefusal("stale_input",
                              f"input digests changed before the staged row was accepted: {changed}")
