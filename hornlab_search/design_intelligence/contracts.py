"""HornLab Design Intelligence: frozen DI contracts (di-rules-v1).

Purpose: typed vocabularies, canonical JSON, digests and validated DTO builders for the
`hornlab_search.design_intelligence` package. Contracts are frozen in DI0 (2026-12-02) from
`docs/plan/design_intelligence_2026-12-02/01_ARCHITECTURE_AND_CONTRACTS.md` section 3-4; after
the freeze a change needs a schema version bump (e.g. `di-diagnosis-v1` -> `-v2`) and a note in
the controlling spec's section 12 status table.

Read-only guarantees: everything in this package is pure. No solver, mesher, gmsh, BEM, GPU,
job or git import; HTTP GETs never write. "Not enough data" is never an error: it is a typed
status inside a 200 response (`unknown`, `missing`, `incomplete`, `unsupported`); a missing
value is never zero and never "healthy".
"""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any

RULEBOOK_VERSION = "di-rules-v1"

SCHEMAS = {
    "observation_ref": "di-observation-ref-v1",
    "goal_ref": "di-goal-ref-v1",
    "diagnosis": "di-diagnosis-v1",
    "investigations": "di-investigations-v1",
    "precedents": "di-precedents-v1",
    "history": "di-history-v1",
    "plan": "di-plan-v1",
    "preview": "di-preview-v1",
    "outcome": "di-outcome-v1",
    "capabilities": "di-capabilities-v1",
    "index_manifest": "di-index-manifest-v1",
    "census": "di-census-v1",
}

FINDING_STATUS = ("observed", "not_observed", "incomplete", "unsupported", "conflict", "not_applicable")
REPORT_STATUS = ("findings_present", "no_supported_findings", "insufficient_evidence", "refused")
APPLICABILITY = ("applies", "unknown", "does_not_apply")
STANCE = ("supports", "contradicts", "context")
REVIEW_STATUS = ("reviewed", "unreviewed", "superseded", "unknown")
EVIDENCE_KIND = ("claim", "source", "passage", "experiment", "family_card", "family_law", "code_anchor")
RELATIONSHIP = (
    "same_physical_response", "response_variant", "fidelity_pair", "search_descendant",
    "warm_start_descendant", "study_member", "controlled_arm", "hybrid_child",
    "quasi_controlled_pair", "observational_neighbor", "cross_family_analogy",
)
PRECEDENT_GRADE = ("P1", "P2", "P3", "P4")
INVESTIGATION_TYPE = (
    "verify_first", "collect_data", "registered_knob", "record_edit_preview",
    "cross_family_seed", "two_parent_hybrid", "no_supported_action",
)
ROUTE = ("exact_parent_refine", "changed_child_run", "changed_child_preview_only",
         "s8_hybrid_card", "not_supported")
AUTHORITY = ("active", "conditional", "weak", "inactive", "not_computed", "refused")
OUTCOME_DIRECTION = ("toward_target", "away_from_target", "mixed", "inconclusive", "not_measured")
GOAL_KIND = ("historical_brief", "selection", "explicit")
GOAL_STATUS = ("resolved", "unresolved")
MAPPING_STATUS = ("historical_exact", "selection_only_not_an_objective",
                  "pending_universal_scoring_R4", "unsupported")
COVERAGE_DERIVATION = ("profile_corridor", "target_plus_tolerance", "unknown")
BIN_STATE = ("pass", "fail_narrow", "fail_wide", "indeterminate", "missing")
KNOB_ROLES_VOCAB = "di-knob-roles-v1"
KNOB_ROLES = (
    "throat_entry_angle", "throat_radius", "wall_angle_h", "wall_angle_v", "wall_angle_diag",
    "depth", "mouth_width", "mouth_height", "flare_shape", "termination_rollback", "lip_radius",
    "waist_position", "waist_depth_h", "waist_depth_v", "v_timing", "beak_projection",
    "section_shape", "source_cap", "scale", "unknown",
)
DI_ERROR_CODES = (
    "unknown_field", "bad_value", "nonfinite", "too_large", "unknown_key", "unknown_goal",
    "unknown_investigation", "unknown_operator", "stale_plan", "path_outside_root",
    "unsupported_route",
)


class DIError(ValueError):
    """Typed DI error; server.py maps ValueError to HTTP 400 with ``{"error": ...}``."""

    def __init__(self, code: str, message: str = ""):
        self.code = code
        self.message = message or code
        super().__init__(f"{code}: {self.message}")


# --------------------------------------------------------------------------- canon/digest

def _round9(obj: Any) -> Any:
    if isinstance(obj, float):
        if not math.isfinite(obj):
            raise DIError("nonfinite", "NaN/inf cannot enter a DI payload")
        return round(obj, 9)
    if isinstance(obj, dict):
        return {k: _round9(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_round9(v) for v in obj]
    return obj


def canon(obj: Any) -> bytes:
    """Canonical JSON bytes: sorted keys, compact, non-ASCII kept, NaN/inf refused.

    Floats are rounded to 9 decimal places first so that digests are stable across
    otherwise identical computations.
    """
    return json.dumps(_round9(obj), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


_DIGEST_EXEMPT = ("digest", "created_utc", "id")


def digest(obj: Any, *, _extra_exempt: tuple[str, ...] = ()) -> str:
    """sha256 of the canonical form minus ``digest``, ``created_utc`` and ``id`` keys."""
    stripped = {k: v for k, v in obj.items() if k not in _DIGEST_EXEMPT + _extra_exempt}
    return hashlib.sha256(canon(stripped)).hexdigest()


def short(d: str) -> str:
    return d[:16]


def _id(prefix: str, obj: dict) -> str:
    return f"{prefix}-{short(digest(obj, _extra_exempt=('plan_digest',)))}"


# --------------------------------------------------------------------------- validation

def _check_nonfinite(obj: Any, schema: str, where: str = "") -> None:
    if isinstance(obj, float):
        if not math.isfinite(obj):
            raise DIError("nonfinite", f"{schema}{where}: NaN/inf cannot enter a DI payload")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _check_nonfinite(v, schema, f"{where}.{k}")
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            _check_nonfinite(v, schema, f"{where}[{i}]")


def _builder(fn):
    """Every builder refuses NaN/inf anywhere in the payload before anything else."""
    def wrapper(obj, *a, **kw):
        _check_nonfinite(obj, fn.__name__)
        return fn(obj, *a, **kw)
    wrapper.__name__ = fn.__name__
    wrapper.__doc__ = fn.__doc__
    return wrapper


def _check_keys(obj: dict, schema: str, required: tuple[str, ...], allowed: tuple[str, ...]) -> None:
    if not isinstance(obj, dict):
        raise DIError("bad_value", f"{schema}: payload must be an object")
    missing = [k for k in required if k not in obj]
    if missing:
        raise DIError("bad_value", f"{schema}: missing required key(s) {missing}")
    unknown = [k for k in obj if k not in allowed and k not in _DIGEST_EXEMPT
               and k != "plan_digest"]
    if unknown:
        raise DIError("unknown_field", f"{schema}: unknown key(s) {sorted(unknown)}")


def _check_vocab(obj: dict, schema: str, vocab: dict[str, tuple[str, ...]], where: str = "") -> None:
    for key, values in vocab.items():
        if key in obj and obj[key] is not None and obj[key] not in values:
            raise DIError("bad_value", f"{schema}{where}: {key}={obj[key]!r} outside {values}")


def _check_vocab_in_items(obj: dict, schema: str, list_key: str,
                          vocab: dict[str, tuple[str, ...]]) -> None:
    for i, item in enumerate(obj.get(list_key) or []):
        if isinstance(item, dict):
            _check_vocab(item, schema, vocab, where=f".{list_key}[{i}]")


# --------------------------------------------------------------------------- builders

_OBS_KEYS = ("schema", "generation", "snapshot_content_identity", "key", "run", "tier", "family",
             "method", "design_hash", "physical_id", "metrics_sha256", "response_sha256",
             "dup_of", "resolved_from", "physical_id_conflict", "conventions", "feature_status")
_OBS_REQ = ("schema", "generation", "snapshot_content_identity", "key", "run", "tier", "family",
            "method", "design_hash")


@_builder
def make_observation_ref(obj: dict) -> dict:
    _check_keys(obj, SCHEMAS["observation_ref"], _OBS_REQ, _OBS_KEYS)
    if obj.get("schema") != SCHEMAS["observation_ref"]:
        raise DIError("bad_value", f"schema must be {SCHEMAS['observation_ref']}")
    out = dict(obj)
    out.pop("digest", None)
    out["digest"] = digest(out)
    return out


_GOAL_KEYS = ("schema", "kind", "status", "source", "band_hz", "coverage", "di", "loading",
              "observation", "mapping", "notes")
_GOAL_REQ = ("schema", "kind", "status", "band_hz", "coverage", "di", "observation", "mapping")


@_builder
def make_goal_ref(obj: dict) -> dict:
    _check_keys(obj, SCHEMAS["goal_ref"], _GOAL_REQ, _GOAL_KEYS)
    if obj.get("schema") != SCHEMAS["goal_ref"]:
        raise DIError("bad_value", f"schema must be {SCHEMAS['goal_ref']}")
    _check_vocab(obj, SCHEMAS["goal_ref"], {"kind": GOAL_KIND, "status": GOAL_STATUS})
    cov = obj.get("coverage") or {}
    _check_vocab(cov, SCHEMAS["goal_ref"], {"derivation": COVERAGE_DERIVATION}, where=".coverage")
    mapping = obj.get("mapping") or {}
    _check_vocab(mapping, SCHEMAS["goal_ref"], {"status": MAPPING_STATUS}, where=".mapping")
    out = dict(obj)
    out.pop("digest", None)
    out["digest"] = digest(out)
    return out


_FINDING_KEYS = ("id", "code", "rule", "plane", "position", "band_hz", "bins", "measure",
                 "support", "method", "status", "hypotheses", "missing")
_FINDING_REQ = ("id", "code", "rule", "band_hz", "bins", "measure", "status", "hypotheses")


@_builder
def make_finding(obj: dict) -> dict:
    _check_keys(obj, SCHEMAS["diagnosis"], _FINDING_REQ, _FINDING_KEYS)
    _check_vocab(obj, SCHEMAS["diagnosis"], {"status": FINDING_STATUS})
    for i, b in enumerate(obj.get("bins") or []):
        if isinstance(b, dict):
            _check_vocab(b, SCHEMAS["diagnosis"], {"state": BIN_STATE}, where=f".bins[{i}]")
    _check_vocab_in_items(obj, SCHEMAS["diagnosis"], "hypotheses",
                          {"applicability": APPLICABILITY, "kind": ("proposed_mechanism",)})
    for i, h in enumerate(obj.get("hypotheses") or []):
        for j, e in enumerate((h or {}).get("evidence") or []):
            _check_vocab(e, SCHEMAS["diagnosis"],
                         {"stance": STANCE, "review": REVIEW_STATUS, "kind": EVIDENCE_KIND},
                         where=f".hypotheses[{i}].evidence[{j}]")
    out = dict(obj)
    out.pop("id", None)
    out["id"] = _id("F", out)
    return out


_DIAG_KEYS = ("schema", "rulebook", "id", "observation", "goal", "inputs", "status", "checks",
              "findings", "caveats", "summary")
_DIAG_REQ = ("schema", "rulebook", "id", "observation", "goal", "inputs", "status", "checks",
             "findings", "caveats", "summary")


@_builder
def make_diagnosis(obj: dict) -> dict:
    _check_keys(obj, SCHEMAS["diagnosis"], _DIAG_REQ, _DIAG_KEYS)
    if obj.get("schema") != SCHEMAS["diagnosis"]:
        raise DIError("bad_value", f"schema must be {SCHEMAS['diagnosis']}")
    if obj.get("rulebook") != RULEBOOK_VERSION:
        raise DIError("bad_value", f"rulebook must be {RULEBOOK_VERSION}")
    _check_vocab(obj, SCHEMAS["diagnosis"], {"status": REPORT_STATUS})
    for i, f in enumerate(obj.get("findings") or []):
        if isinstance(f, dict):
            _check_vocab(f, SCHEMAS["diagnosis"], {"status": FINDING_STATUS},
                         where=f".findings[{i}]")
    out = dict(obj)
    out.pop("id", None)
    out["id"] = _id("diag", out)
    return out


_INV_ITEM_KEYS = ("id", "type", "addresses", "mechanism_ids", "operator", "authority",
                  "feasibility", "precedents", "expected", "contrary_count", "cost_class",
                  "rank_key", "why", "actions")
_INV_ITEM_REQ = ("id", "type", "addresses", "mechanism_ids", "operator", "authority",
                 "feasibility", "expected", "contrary_count", "cost_class", "rank_key",
                 "why", "actions")


@_builder
def make_investigation_item(obj: dict) -> dict:
    _check_keys(obj, SCHEMAS["investigations"], _INV_ITEM_REQ, _INV_ITEM_KEYS)
    _check_vocab(obj, SCHEMAS["investigations"], {"type": INVESTIGATION_TYPE})
    _check_vocab(obj.get("authority") or {}, SCHEMAS["investigations"],
                 {"status": AUTHORITY}, where=".authority")
    _check_vocab(obj.get("feasibility") or {}, SCHEMAS["investigations"],
                 {"route": ROUTE}, where=".feasibility")
    op = obj.get("operator") or {}
    _check_vocab(op, SCHEMAS["investigations"], {"role": KNOB_ROLES}, where=".operator")
    out = dict(obj)
    out.pop("id", None)
    out["id"] = _id("INV", out)
    return out


_INV_KEYS = ("schema", "diagnosis", "items", "omitted")
_INV_REQ = ("schema", "diagnosis", "items")


@_builder
def make_investigations(obj: dict) -> dict:
    _check_keys(obj, SCHEMAS["investigations"], _INV_REQ, _INV_KEYS)
    if obj.get("schema") != SCHEMAS["investigations"]:
        raise DIError("bad_value", f"schema must be {SCHEMAS['investigations']}")
    out = dict(obj)
    out["items"] = [make_investigation_item(i) if isinstance(i, dict) else i
                    for i in out.get("items") or []]
    return out


_PR_KEYS = ("schema", "for", "index", "items", "excluded", "counts")
_PR_REQ = ("schema", "for", "index", "items", "counts")


@_builder
def make_precedent_item(obj: dict) -> dict:
    _check_keys(obj, SCHEMAS["precedents"], ("id", "relationship", "grade", "parent", "child"),
                ("id", "relationship", "grade", "parent", "child", "edit", "compatibility",
                 "outcome", "source", "similarity", "conflicts"))
    _check_vocab(obj, SCHEMAS["precedents"],
                 {"relationship": RELATIONSHIP, "grade": PRECEDENT_GRADE})
    outcome = obj.get("outcome") or {}
    _check_vocab(outcome, SCHEMAS["precedents"], {"direction": OUTCOME_DIRECTION},
                 where=".outcome")
    out = dict(obj)
    out.pop("id", None)
    out["id"] = _id("PR", out)
    return out


@_builder
def make_precedents(obj: dict) -> dict:
    _check_keys(obj, SCHEMAS["precedents"], _PR_REQ, _PR_KEYS)
    if obj.get("schema") != SCHEMAS["precedents"]:
        raise DIError("bad_value", f"schema must be {SCHEMAS['precedents']}")
    out = dict(obj)
    out["items"] = [make_precedent_item(i) if isinstance(i, dict) else i
                    for i in out.get("items") or []]
    return out


_HIST_KEYS = ("schema", "key", "index", "came_from", "descendants", "same_geometry", "experiments")
_HIST_REQ = ("schema", "key", "index", "came_from", "descendants", "same_geometry")


@_builder
def make_history(obj: dict) -> dict:
    _check_keys(obj, SCHEMAS["history"], _HIST_REQ, _HIST_KEYS)
    if obj.get("schema") != SCHEMAS["history"]:
        raise DIError("bad_value", f"schema must be {SCHEMAS['history']}")
    return dict(obj)


_PLAN_KEYS = ("schema", "id", "plan_digest", "status", "created_utc", "rulebook", "parent", "goal",
              "investigation", "hypothesis", "operator", "arms", "held_constant", "measurement",
              "acceptance", "fidelity", "budget", "route", "evidence", "unknowns", "provenance",
              "approval", "launch")
_PLAN_REQ = ("schema", "id", "plan_digest", "status", "rulebook", "parent", "investigation",
             "hypothesis", "operator", "arms", "held_constant", "measurement", "acceptance",
             "fidelity", "budget", "route", "evidence", "unknowns", "provenance", "approval",
             "launch")


@_builder
def make_plan(obj: dict) -> dict:
    _check_keys(obj, SCHEMAS["plan"], _PLAN_REQ, _PLAN_KEYS)
    if obj.get("schema") != SCHEMAS["plan"]:
        raise DIError("bad_value", f"schema must be {SCHEMAS['plan']}")
    if obj.get("rulebook") != RULEBOOK_VERSION:
        raise DIError("bad_value", f"rulebook must be {RULEBOOK_VERSION}")
    if obj.get("status") != "draft_unapproved":
        raise DIError("bad_value", "plan status must be 'draft_unapproved' until owner approval")
    approval = obj.get("approval") or {}
    if approval.get("granted") is not False:
        raise DIError("bad_value", "plan approval.granted must be false; plans never launch")
    if obj.get("launch") != "never_from_this_object":
        raise DIError("bad_value", "plan launch must be the fixed string 'never_from_this_object'")
    out = dict(obj)
    out.pop("id", None)
    out.pop("plan_digest", None)
    out["id"] = _id("plan", out)
    out["plan_digest"] = digest(out, _extra_exempt=("plan_digest",))
    return out


_CAP_KEYS = ("schema", "rulebook", "goals", "rules", "routes", "index", "research_index",
             "plan_post", "preview_post", "draft_from_plan")
_CAP_REQ = _CAP_KEYS


@_builder
def make_capabilities(obj: dict) -> dict:
    _check_keys(obj, SCHEMAS["capabilities"], _CAP_REQ, _CAP_KEYS)
    if obj.get("schema") != SCHEMAS["capabilities"]:
        raise DIError("bad_value", f"schema must be {SCHEMAS['capabilities']}")
    if obj.get("rulebook") != RULEBOOK_VERSION:
        raise DIError("bad_value", f"rulebook must be {RULEBOOK_VERSION}")
    return dict(obj)


_IM_KEYS = ("schema", "generation", "snapshot_content_identity", "inputs", "code", "counts",
            "built_utc", "builder_argv", "rulebook")
_IM_REQ = ("schema", "generation", "snapshot_content_identity", "inputs", "code", "counts",
           "built_utc", "builder_argv")


@_builder
def make_index_manifest(obj: dict) -> dict:
    _check_keys(obj, SCHEMAS["index_manifest"], _IM_REQ, _IM_KEYS)
    if obj.get("schema") != SCHEMAS["index_manifest"]:
        raise DIError("bad_value", f"schema must be {SCHEMAS['index_manifest']}")
    return dict(obj)


_CEN_KEYS = ("schema", "generation", "funnel", "breakdowns", "exclusions", "thresholds", "notes")
_CEN_REQ = ("schema", "generation", "funnel", "breakdowns", "exclusions", "thresholds")


@_builder
def make_census(obj: dict) -> dict:
    _check_keys(obj, SCHEMAS["census"], _CEN_REQ, _CEN_KEYS)
    if obj.get("schema") != SCHEMAS["census"]:
        raise DIError("bad_value", f"schema must be {SCHEMAS['census']}")
    return dict(obj)


_OUT_KEYS = ("schema", "plan_digest", "arm_role", "arm_index", "identity", "fidelity",
             "measurement", "adverse", "category", "changed_plan", "review")
_OUT_REQ = ("schema", "plan_digest", "arm_role", "identity", "measurement", "category",
            "changed_plan", "review")


@_builder
def make_outcome(obj: dict) -> dict:
    _check_keys(obj, SCHEMAS["outcome"], _OUT_REQ, _OUT_KEYS)
    if obj.get("schema") != SCHEMAS["outcome"]:
        raise DIError("bad_value", f"schema must be {SCHEMAS['outcome']}")
    return dict(obj)


_PV_KEYS = ("schema", "parent", "operator", "dose", "child", "validity", "geometry", "warnings",
            "route", "not_claimed")
_PV_REQ = ("schema", "parent", "operator", "dose", "child", "validity", "geometry", "warnings",
           "route", "not_claimed")


@_builder
def make_preview(obj: dict) -> dict:
    _check_keys(obj, SCHEMAS["preview"], _PV_REQ, _PV_KEYS)
    if obj.get("schema") != SCHEMAS["preview"]:
        raise DIError("bad_value", f"schema must be {SCHEMAS['preview']}")
    _check_vocab(obj.get("route") or {}, SCHEMAS["preview"], {"mode": ROUTE}, where=".route")
    return dict(obj)
