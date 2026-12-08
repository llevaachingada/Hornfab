"""Design Intelligence facade: improve / precedents / history / plan / capabilities.

HTTP-facing code calls only this module; each method delegates to the owning agent module
(imported lazily so the GET path never pulls a heavy module). Diagnosis responses are not cached:
their live research inputs do not yet have a verified revision key. No disk cache or HTTP writes.
"""

from __future__ import annotations

import hashlib
import threading
from pathlib import Path

from . import contracts as C
from . import refs as R

RULES = ("R-SUPPORT", "R-COV", "R-LOBE", "R-BASIS", "R-DI", "R-LOAD", "R-RIPPLE", "R-SIZE")

_CACHE: dict[tuple, dict] = {}
_CACHE_LOCK = threading.Lock()
_CACHE_MAX = 256
# None is a legitimate missing index. Distinguish it from a caller that has not loaded one.
_INDEX_UNSET = object()


# --------------------------------------------------------------------------- companion index

def load_index(root, generation: str):
    """The published companion index for one generation, or None (typed missing upstream)."""
    from . import index_build

    try:
        return index_build.load(Path(root), generation)
    except FileNotFoundError:
        return None
    except NotImplementedError:
        # Stub window before Agent B lands index_build.load: a missing index is a typed state.
        return None


def index_state(root, generation: str) -> dict:
    index = load_index(root, generation)
    if index is None:
        return {"status": "missing", "generation": generation,
                "build_command": (f".venv\\Scripts\\python.exe -m hornlab_search.design_intelligence "
                                  f"build-index --gen {generation}")}
    manifest = getattr(index, "manifest", None) or {}
    return {"status": "ok", "generation": generation,
            "manifest_digest": manifest.get("manifest_digest") or manifest.get("digest"),
            "built_utc": manifest.get("built_utc")}


def _index_digest(index) -> str | None:
    if index is None:
        return None
    manifest = getattr(index, "manifest", None) or {}
    data = manifest.get("manifest_digest") or manifest.get("digest")
    if data:
        return str(data)
    return hashlib.sha256(C.canon({k: v for k, v in manifest.items()
                                   if k not in ("built_utc", "generated_utc")})).hexdigest()


# --------------------------------------------------------------------------- cache

def _get_cached(key: tuple):
    with _CACHE_LOCK:
        return _CACHE.get(key)


def _put_cached(key: tuple, value: dict) -> dict:
    with _CACHE_LOCK:
        if len(_CACHE) >= _CACHE_MAX:
            _CACHE.pop(next(iter(_CACHE)))
        _CACHE[key] = value
    return value


def clear_cache() -> None:
    with _CACHE_LOCK:
        _CACHE.clear()


# --------------------------------------------------------------------------- capabilities

#: Blind retrieval floor and the 2026-12-03 measured result (rulebook 02 section 3). The set is
#: burned as a regression set; a change to this flag requires a new, independently written set.
RETRIEVAL = {"status": "not_validated", "recall_at_5": 0.1714, "forbidden_leaks": 1,
             "floor": 0.80, "measured_utc": "2026-12-03",
             "label": "advisory: retrieval not validated"}


def research_status(root) -> dict:
    """Research index state for the capabilities payload (never rebuilds anything)."""
    try:
        from ..research import literature as LIT

        packet = LIT.query("design intelligence capabilities probe", root=Path(root), limit=1)
        blocking = ((packet.get("readiness") or {}).get("blocking")) or []
        kinds = {b.get("kind") for b in blocking if isinstance(b, dict)}
        index = packet.get("index") if isinstance(packet.get("index"), dict) else {}
        if "stale_index" in kinds:
            status = "stale"
        elif packet.get("index"):
            status = "ok"
        else:
            status = "missing"
        return {"status": status, "built_utc": index.get("built_utc")}
    except Exception:  # noqa: BLE001 - capabilities must never fail on a research index
        return {"status": "missing", "built_utc": None}


def capabilities(root, snap) -> dict:
    """The frozen ``di-capabilities-v1`` payload: what this build actually supports."""
    index = index_state(root, snap.generation)
    return C.make_capabilities({
        "schema": C.SCHEMAS["capabilities"],
        "rulebook": C.RULEBOOK_VERSION,
        "goals": ["historical", "selection", "explicit"],
        "rules": list(RULES),
        "routes": {"exact_parent_refine": True, "changed_child_run": True,
                   "changed_child_preview_only": True, "s8_hybrid_card": False},
        "index": index,
        "research_index": {**research_status(root), "retrieval": dict(RETRIEVAL)},
        "plan_post": True,
        "preview_post": True,
        "draft_from_plan": False,
    })


# --------------------------------------------------------------------------- improve

def improve(snap, root, obs_ref: dict, goal: dict, *, options: dict | None = None,
            _index=_INDEX_UNSET) -> dict:
    """Diagnosis + ranked investigations for one pinned observation and one goal.

    ``_index`` is internal request-local reuse for precedents, never a HTTP field.
    A missing index (None) is also pinned for the duration of that request.
    """
    from .diagnose import diagnose, _check_options
    from . import operators
    from .recommend import investigations

    # Validate before any index I/O; share only a request-local companion object.
    normalized_options = _check_options({**R.goal_options(goal), **_check_options(options)})
    index = load_index(root, snap.generation) if _index is _INDEX_UNSET else _index

    rankings = {}

    def summary(snap_, root_, obs_ref_, *, finding, operator_id):
        """Bind the index the frozen ``investigations`` signature does not carry."""
        from . import precedents as P

        key = obs_ref_.get("key")
        ranked = None
        if P._index_ok(index) and key in snap_.by_key:
            if key not in rankings:
                rankings[key] = P._rank_p4_candidates(snap_, index, key)
            ranked = rankings[key]
        return P.summary_for(snap_, root_, obs_ref_, finding=finding,
                             operator_id=operator_id, index=index, _p4_candidates=ranked)

    # The result includes live claims and advisory research. Until their complete revision
    # is part of a verified cache key, returning a cached diagnosis could hide source edits.
    diag = diagnose(snap, root, obs_ref, goal, options=normalized_options)
    inv = investigations(snap, root, diag, operators_fn=operators.operators_for,
                         precedents_fn=summary)
    payload = {"goal": goal, "diagnosis": diag, "investigations": inv,
               "geometry_capability": _geometry_capability(index, snap, obs_ref),
               "authority": _authority(snap, root, obs_ref, inv),
               "experiment_setup_check": True}
    return payload


def _authority(snap, root, obs_ref: dict, inv: dict) -> dict:
    """Knob-dose state for the GUI. ``needed``: computing could turn an omitted knob into a plan."""
    from . import operators

    state = operators.authority_state(snap, root, obs_ref)
    return {**state, "needed": state["status"] == "not_computed" and any(
        str(o.get("operator")).startswith("knob:") for o in inv.get("omitted") or [])}


def _geometry_capability(index, snap, obs_ref: dict) -> dict:
    """Expose the pinned descriptor refusal, without computing geometry on a GET.

    An absent entry is not proof that geometry is supported or refused. The entry
    belongs to the selected observation and its archived design, not the run seed.
    """
    unavailable = {"status": "not_computed", "scope": "geometry_record"}
    key = obs_ref.get("key")
    if index is None or getattr(index, "generation", None) != snap.generation:
        return unavailable
    entry = (getattr(index, "descriptors", None) or {}).get(key)
    if not isinstance(entry, dict) or entry.get("design_hash") != obs_ref.get("design_hash"):
        return unavailable
    if entry.get("status") == "ok":
        return {"status": "ok", "scope": "geometry_record", "source": "companion_index_descriptor"}
    if entry.get("status") != "refused" or not entry.get("code"):
        return unavailable
    return {"status": "refused", "scope": "geometry_record", "code": entry["code"],
            "message": entry.get("message"), "source": "companion_index_descriptor"}


def _finding_by_id(diagnosis: dict, finding_id: str) -> dict:
    for f in diagnosis.get("findings") or []:
        if f.get("id") == finding_id:
            return f
    raise C.DIError("unknown_investigation", f"no finding {finding_id!r} in this diagnosis")


def _investigation_by_id(investigations: dict, inv_id: str) -> dict:
    for item in investigations.get("items") or []:
        if item.get("id") == inv_id:
            return item
    raise C.DIError("unknown_investigation", f"no investigation {inv_id!r} in this response")


def precedents(snap, root, obs_ref: dict, goal: dict, *, inv: str | None = None,
               finding: str | None = None, operator_id: str | None = None,
               options: dict | None = None) -> dict:
    """``di-precedents-v1`` for one investigation (or one finding + operator)."""
    from . import precedents as P
    from .diagnose import _check_options

    _check_options(options)
    if not inv and not finding:
        raise C.DIError("unknown_investigation", "precedents need an investigation or a finding")
    index = load_index(root, snap.generation)
    if inv:
        # Resolve both from one fresh report: repeated evidence retrieval is expensive
        # and could mix two different live research revisions within a single request.
        payload = improve(snap, root, obs_ref, goal, options=options, _index=index)
        diagnosis = payload["diagnosis"]
        item = _investigation_by_id(payload["investigations"], inv)
        finding_id = (item.get("addresses") or [None])[0]
        operator_id = (item.get("operator") or {}).get("id")
        if finding_id is None:
            raise C.DIError("unknown_investigation", f"investigation {inv!r} addresses no finding")
        f = _finding_by_id(diagnosis, finding_id)
    else:
        diagnosis = improve(snap, root, obs_ref, goal, options=options, _index=index)["diagnosis"]
        f = _finding_by_id(diagnosis, finding)
    return P.precedents_for(snap, root, obs_ref, finding=f, operator_id=operator_id, index=index)


# --------------------------------------------------------------------------- history

def history(snap, root, obs_ref: dict) -> dict:
    """``di-history-v1``: reverse and forward lineage for one pinned observation."""
    from .lineage import history as _history

    return _history(snap, root, obs_ref, load_index(root, snap.generation))


# --------------------------------------------------------------------------- plan

def plan(snap, root, obs_ref: dict, goal: dict, inv: str, *, doses=None,
         include_remesh_arm=None, options: dict | None = None) -> dict:
    """``di-plan-v1`` for one investigation. Pure: writes nothing, never launches."""
    from .plan import build_plan

    payload = improve(snap, root, obs_ref, goal, options=options)
    try:
        item = _investigation_by_id(payload["investigations"], inv)
    except C.DIError:
        # Knob investigations exist only while this process holds the horn's table.
        if (payload.get("authority") or {}).get("needed"):
            raise C.DIError("authority_not_computed",
                            "knob doses are not computed for this horn in this GUI session; "
                            "compute them, then make the plan again") from None
        raise
    return build_plan(snap, root, payload["diagnosis"], item, doses=doses,
                      include_remesh_arm=include_remesh_arm)


# --------------------------------------------------------------------------- knob authority

def compute_authority(snap, root, obs_ref: dict) -> dict:
    """Compute one horn's knob doses in memory (explicit POST only; writes nothing)."""
    from . import operators

    return operators.ensure_authority(snap, root, obs_ref)


# --------------------------------------------------------------------------- DI4 preview

def preview(snap, root, obs_ref: dict, operator_id: str, dose) -> dict:
    from .geometry_preview import preview as build_preview
    return build_preview(snap, root, obs_ref, operator_id, dose)


def model_readiness(root, snap):
    """Display the published scoped census, without training or promoting a model."""
    index = load_index(root, snap.generation)
    census = getattr(index, "census", None) if index is not None else None
    if not isinstance(census, dict) or census.get("generation") != snap.generation:
        return {"status": "unavailable", "generation": snap.generation,
                "model_enabled": False, "note": "No published matching census."}
    return {"status": "historical_census", "generation": snap.generation,
            "model_enabled": False, "index_manifest_digest": _index_digest(index),
            "funnel": census.get("funnel"), "thresholds": census.get("thresholds"),
            "notes": census.get("notes"), "scope": (index.manifest.get("inputs") or {}).get("scope"),
            "note": "Published census only; no new training or current model validation."}
