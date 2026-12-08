"""HTTP dispatcher for ``/api/explorer/di/`` (DI 01 section 5).

The server calls :func:`get` for GET routes (the pinned snapshot is already loaded) and
:func:`post` for POST routes (this module loads the pinned generation itself). Every failure is a
typed :class:`contracts.DIError` (mapped to HTTP 400 by ``gui/server.py``) or ``FileNotFoundError``
(404). "Not enough data" is never an error: it is a typed status inside a 200 payload.

Nothing here solves or launches. Only ``experiment-save`` meshes (CPU dry-run) and writes (configs
under ``examples/explorer``), after the caller repeats the approval digest. Bodies are size-checked and every number must be
finite before any service call.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from . import contracts as C
from . import refs, service

#: Explorer query fields a selection/explicit goal may carry (normalised by query.normalize).
_GOAL_FIELDS = (
    "band_lo", "band_hi", "h_lo", "h_hi", "v_lo", "v_hi", "max_gap_oct", "width_basis",
    "load_threshold", "distance", "family", "method", "tier", "conv", "source_motion",
    "no_multilobe", "max_outside_db", "max_balloon_outside_db", "require_endpoints",
    "corridor_min_frac", "corridor_min_wfrac", "load_dwell", "load_onset_max",
)
_DI_FIELDS = ("di_slope", "di_slope_tol")
_ROUTE_FIELDS = ("gen", "key", "goal", "inv", "op", "finding")
_MAX_BODY = 64 * 1024
_MAX_STRING = 512
_MAX_LIST = 64


def _one(q, name: str, default=None):
    """One scalar from a query mapping whose values may be lists (server parse_qs shape)."""
    if not isinstance(q, dict) or name not in q:
        return default
    value = q[name]
    if isinstance(value, (list, tuple)):
        value = value[0] if value else default
    return value


def _text(q, name: str, default=None) -> str | None:
    value = _one(q, name, default)
    if value is None:
        return default
    value = str(value)
    if len(value) > _MAX_STRING:
        raise C.DIError("bad_value", f"{name}: longer than {_MAX_STRING} characters")
    return value


def _num(value, name: str) -> float:
    try:
        out = float(value)
    except (TypeError, ValueError):
        raise C.DIError("bad_value", f"{name}: a finite number is required") from None
    if not math.isfinite(out):
        raise C.DIError("nonfinite", f"{name}: a finite number is required")
    return out


def _goal_params(q) -> dict:
    """Strip the UI ``g_`` prefix and validate the fields a goal may carry."""
    flat = {}
    for raw_key, raw_value in (q or {}).items():
        key = raw_key[2:] if str(raw_key).startswith("g_") else str(raw_key)
        value = raw_value[0] if isinstance(raw_value, (list, tuple)) and raw_value else raw_value
        if isinstance(value, (list, tuple)):
            value = list(value)
        flat[key] = value
    allowed = set(_GOAL_FIELDS) | set(_DI_FIELDS) | set(_ROUTE_FIELDS)
    unknown = sorted(set(flat) - allowed)
    if unknown:
        raise C.DIError("unknown_field", f"unknown DI query field(s): {', '.join(unknown)}")
    out = {k: flat[k] for k in flat if k in _GOAL_FIELDS or k in _DI_FIELDS or k in _ROUTE_FIELDS}
    for key in _DI_FIELDS:
        if out.get(key) is not None:
            out[key] = _num(out[key], key)
    return out


def _options(params: dict) -> dict:
    options = {}
    if params.get("max_gap_oct") is not None:
        options["max_gap_oct"] = _num(params["max_gap_oct"], "max_gap_oct")
    if params.get("width_basis") is not None:
        options["width_basis"] = str(params["width_basis"])
    return options


def _key(params: dict) -> str:
    key = params.get("key")
    if not key:
        raise C.DIError("bad_value", "key is required")
    return str(key)


def _goal(root, snap, obs_ref: dict, params: dict) -> dict:
    kind = str(params.get("goal") or "historical")
    if kind not in refs.GOAL_KINDS:
        raise C.DIError("unknown_goal", f"goal must be one of {refs.GOAL_KINDS}")
    goal_params = {k: v for k, v in params.items()
                   if k in _GOAL_FIELDS or k in _DI_FIELDS}
    return refs.goal_ref(root, snap, obs_ref, kind=kind, params=goal_params)


# --------------------------------------------------------------------------- GET

def get(root, snap, parts: list[str], q) -> dict:
    """Dispatch one GET under ``/api/explorer/di/`` (snapshot already pinned by the server)."""
    if not parts:
        raise FileNotFoundError("/api/explorer/di/")
    route = parts[0]
    if route in ("atlas", "atlas-members") and len(parts) == 1:
        from .atlas import atlas
        return atlas(snap, q, members=route == "atlas-members")
    if route in ("neighborhoods","neighborhood-members") and len(parts) == 1:
        from .neighborhoods import neighborhoods
        return neighborhoods(root,snap,q,members=route=="neighborhood-members")
    if route == "model-readiness" and len(parts) == 1:
        if set(q or {}) != {"gen"} or _text(q,"gen") != snap.generation:
            raise C.DIError("bad_value","exact pinned generation required")
        return service.model_readiness(root,snap)
    params = _goal_params(q)
    if route == "capabilities" and len(parts) == 1:
        return service.capabilities(root, snap)
    if route == "improve" and len(parts) == 1:
        obs = refs.observation_ref(snap, _key(params))
        goal = _goal(root, snap, obs, params)
        return service.improve(snap, root, obs, goal, options=_options(params))
    if route == "precedents" and len(parts) == 1:
        obs = refs.observation_ref(snap, _key(params))
        goal = _goal(root, snap, obs, params)
        inv = params.get("inv")
        finding = params.get("finding")
        op = params.get("op")
        if not inv and not (finding and op):
            raise C.DIError("unknown_investigation",
                            "precedents need inv, or finding together with op")
        return service.precedents(snap, root, obs, goal, inv=inv and str(inv),
                                  finding=finding and str(finding),
                                  operator_id=op and str(op), options=_options(params))
    if route == "history" and len(parts) == 1:
        obs = refs.observation_ref(snap, _key(params))
        return service.history(snap, root, obs)
    raise FileNotFoundError(f"/api/explorer/di/{'/'.join(parts)}")


# --------------------------------------------------------------------------- POST

def _check_body(body) -> dict:
    if not isinstance(body, dict):
        raise C.DIError("bad_value", "body must be a JSON object")
    try:
        raw = C.canon(body)
    except C.DIError:
        raise
    if len(raw) > _MAX_BODY:
        raise C.DIError("too_large", f"body exceeds {_MAX_BODY} bytes")
    _walk(body)
    return body


def _walk(value, depth: int = 0) -> None:
    if depth > 12:
        raise C.DIError("bad_value", "body nesting is too deep")
    if isinstance(value, str):
        if len(value) > _MAX_STRING:
            raise C.DIError("bad_value", f"string exceeds {_MAX_STRING} characters")
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise C.DIError("nonfinite", "body contains NaN or inf")
        return
    if isinstance(value, list):
        if len(value) > _MAX_LIST:
            raise C.DIError("too_large", f"list exceeds {_MAX_LIST} entries")
        for item in value:
            _walk(item, depth + 1)
        return
    if isinstance(value, dict):
        for item in value.values():
            _walk(item, depth + 1)


def _snapshot(root, body: dict):
    from ..explorer import query as EX

    gen = str(body.get("gen") or "") or None
    return EX.load_snapshot(Path(root), generation=gen)


def _body_goal(root, snap, obs: dict, body: dict) -> dict:
    raw = body.get("goal")
    if raw is None:
        kind = "historical"
        params = {}
    elif isinstance(raw, str):
        kind, params = raw, {}
    elif isinstance(raw, dict):
        kind = str(raw.get("kind") or "historical")
        params = {k: v for k, v in raw.items() if k not in ("kind", "schema", "digest")}
    else:
        raise C.DIError("bad_value", "goal must be a kind string or an object")
    if kind not in refs.GOAL_KINDS:
        raise C.DIError("unknown_goal", f"goal must be one of {refs.GOAL_KINDS}")
    return refs.goal_ref(root, snap, obs, kind=kind, params=params)


def post(root, parts: list[str], body) -> dict:
    """Dispatch one POST under ``/api/explorer/di/``."""
    if not parts:
        raise FileNotFoundError("/api/explorer/di/")
    route = parts[0]
    payload = _check_body(body)
    if route == "plan" and len(parts) == 1:
        key = str(payload.get("key") or "")
        if not key:
            raise C.DIError("bad_value", "key is required")
        inv = str(payload.get("inv") or "")
        if not inv:
            raise C.DIError("unknown_investigation", "inv is required")
        doses = payload.get("doses")
        if doses is not None:
            if not isinstance(doses, list) or len(doses) > 8:
                raise C.DIError("too_large", "doses must be a list of at most 8 numbers")
            doses = [_num(d, "dose") for d in doses]
        include_remesh = payload.get("include_remesh_arm")
        if include_remesh is not None and not isinstance(include_remesh, bool):
            raise C.DIError("bad_value", "include_remesh_arm must be a boolean")
        snap = _snapshot(root, payload)
        obs = refs.observation_ref(snap, key)
        goal = _body_goal(root, snap, obs, payload)
        raw_goal = payload.get("goal")
        options = _options(raw_goal) if isinstance(raw_goal, dict) else {}
        return service.plan(snap, root, obs, goal, inv, doses=doses,
                            include_remesh_arm=include_remesh, options=options)
    if route == "authority" and len(parts) == 1:
        if set(payload) != {"gen", "key"} or not all(
                isinstance(payload[k], str) and payload[k] for k in ("gen", "key")):
            raise C.DIError("bad_value", "pinned generation and key required")
        snap = _snapshot(root, payload)
        return service.compute_authority(snap, root, refs.observation_ref(snap, payload["key"]))
    if route == "experiment-check" and len(parts) == 1:
        if set(payload) != {"gen","key","plan"} or not isinstance(payload["plan"],dict):
            raise C.DIError("bad_value","pinned generation, key and complete plan required")
        if not isinstance(payload["gen"],str) or not payload["gen"] or not isinstance(payload["key"],str):
            raise C.DIError("bad_value","pinned generation and key required")
        snap = _snapshot(root,payload)
        from ..explorer import launchpad
        result = launchpad.build_experiment(root,snap,payload["key"],payload["plan"])
        # These are CPU-checked scratch drafts, not permission to publish or run.
        return result
    if route == "experiment-save" and len(parts) == 1:
        if set(payload) != {"gen", "key", "plan", "approve_digest"} or not isinstance(payload["plan"], dict):
            raise C.DIError("bad_value", "pinned generation, key, complete plan and approval digest required")
        if not all(isinstance(payload[k], str) and payload[k] for k in ("gen", "key", "approve_digest")):
            raise C.DIError("bad_value", "pinned generation, key and approval digest required")
        snap = _snapshot(root, payload)
        from ..explorer import launchpad
        # Writes config files under examples/explorer only. Nothing is queued or launched.
        return launchpad.save_experiment(root, snap, payload["key"], payload["plan"],
                                         payload["approve_digest"])
    if route in ("preview", "preview-options") and len(parts) == 1:
        allowed = {"gen", "key"} | ({"op", "dose"} if route == "preview" else set())
        if set(payload) - allowed:
            raise C.DIError("unknown_field", "unexpected preview field")
        if not isinstance(payload.get("gen"), str) or not payload["gen"].strip():
            raise C.DIError("bad_value", "pinned generation is required")
        if not isinstance(payload.get("key"), str) or not payload["key"]:
            raise C.DIError("bad_value", "key is required")
        snap = _snapshot(root, payload)
        obs = refs.observation_ref(snap, payload["key"])
        if route == "preview-options":
            from .geometry_preview import options
            return options(snap, root, obs)
        if not isinstance(payload.get("op"), str) or not payload["op"]:
            raise C.DIError("unknown_operator", "op is required")
        if isinstance(payload.get("dose"), bool):
            raise C.DIError("bad_value", "dose must be a number")
        return service.preview(snap, root, obs, payload["op"], _num(payload.get("dose"), "dose"))
    raise FileNotFoundError(f"/api/explorer/di/{'/'.join(parts)}")
