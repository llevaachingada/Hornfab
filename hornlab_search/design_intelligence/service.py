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
        "routes": {"exact_parent_refine": True, "changed_child_run": False,
                   "changed_child_preview_only": False, "s8_hybrid_card": False},
        "index": index,
        "research_index": {**research_status(root), "retrieval": dict(RETRIEVAL)},
        "plan_post": True,
        "preview_post": False,
        "draft_from_plan": False,
    })


# --------------------------------------------------------------------------- improve

def improve(snap, root, obs_ref: dict, goal: dict, *, options: dict | None = None) -> dict:
    """Diagnosis + ranked investigations for one pinned observation and one goal."""
    from .diagnose import diagnose, _check_options
    from . import operators
    from .recommend import investigations

    index = load_index(root, snap.generation)

    def summary(snap_, root_, obs_ref_, *, finding, operator_id):
        """Bind the index the frozen ``investigations`` signature does not carry."""
        from . import precedents as P

        return P.summary_for(snap_, root_, obs_ref_, finding=finding,
                             operator_id=operator_id, index=index)

    # Validate diagnosis options for every request before using them.
    normalized_options = _check_options(options)
    # The result includes live claims and advisory research. Until their complete revision
    # is part of a verified cache key, returning a cached diagnosis could hide source edits.
    diag = diagnose(snap, root, obs_ref, goal, options=normalized_options)
    inv = investigations(snap, root, diag, operators_fn=operators.operators_for,
                         precedents_fn=summary)
    payload = {"goal": goal, "diagnosis": diag, "investigations": inv}
    return payload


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

    index = load_index(root, snap.generation)
    diagnosis = None
    if inv:
        # Resolve both from one fresh report: repeated evidence retrieval is expensive
        # and could mix two different live research revisions within a single request.
        payload = improve(snap, root, obs_ref, goal, options=options)
        diagnosis = payload["diagnosis"]
        item = _investigation_by_id(payload["investigations"], inv)
        finding_id = (item.get("addresses") or [None])[0]
        operator_id = (item.get("operator") or {}).get("id")
        if finding_id is None:
            raise C.DIError("unknown_investigation", f"investigation {inv!r} addresses no finding")
        f = _finding_by_id(diagnosis, finding_id)
    elif finding:
        if diagnosis is None:
            diagnosis = improve(snap, root, obs_ref, goal, options=options)["diagnosis"]
        f = _finding_by_id(diagnosis, finding)
    else:
        raise C.DIError("unknown_investigation", "precedents need an investigation or a finding")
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
    item = _investigation_by_id(payload["investigations"], inv)
    return build_plan(snap, root, payload["diagnosis"], item, doses=doses,
                      include_remesh_arm=include_remesh_arm)


# --------------------------------------------------------------------------- DI4 preview

def preview(snap, root, obs_ref: dict, operator_id: str, dose) -> dict:
    """DI4 changed-child preview is not part of this build (typed refusal, never a guess)."""
    raise C.DIError("unsupported_route",
                    "DI4 geometry preview is not implemented in this build; the plan stays plan-only")
