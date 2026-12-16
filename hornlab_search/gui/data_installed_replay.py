"""Installed DSP replay/fit HTTP handlers (handoff §5, slice B/C seam).

POST-only, pure CPU: resolve a server-issued ref, re-verify the stored field against the
caller's expected identity (a stale slot is refused, never silently rebound), then evaluate the
editable point with :mod:`hornlab_search.system.installed_replay`.  No solver, mesher or job is
reachable from here.  ``revision`` is the caller's per-slot monotonic counter, echoed so the
browser can discard out-of-order responses.
"""
from __future__ import annotations

from pathlib import Path

from hornlab_search.system import installed_replay as R

from . import data_installed as INS
from .data_installed_library import LibraryArgError, decode_ref

__all__ = ["installed_fit", "installed_replay"]


def _bind(root: Path, body: dict, runs_root) -> dict:
    if not isinstance(body, dict):
        raise LibraryArgError("a JSON object body is required")
    ref = str(body.get("ref") or "")
    if not ref:
        raise LibraryArgError("ref is required (open a case from the library first)")
    case_dir = decode_ref(Path(root), ref, runs_root)
    verified = INS.installed_case(root, {"dir": [str(case_dir)]})
    if not verified.get("ok"):
        return verified
    case = verified["case"]
    expected = body.get("expected") if isinstance(body.get("expected"), dict) else {}
    for key in ("physical_identity", "fields_sha256"):
        want = expected.get(key)
        if want and case.get(key) != want:
            return {"ok": False, "refusal": {
                "code": "REFUSED_STALE",
                "message": f"{key} no longer matches the opened case ({str(want)[:12]}… → {str(case.get(key))[:12]}…)",
                "remedy": "reopen the case; its settings must be rebound explicitly"}}
    ctx = R.prepare_case(case_dir)
    return {"ok": True, "ctx": ctx, "case": case, "ref": ref}


def _echo(bound: dict, body: dict) -> dict:
    case = bound["case"]
    return {
        "ref": bound["ref"],
        "revision": body.get("revision"),
        "expected": {"physical_identity": case.get("physical_identity"),
                     "fields_sha256": case.get("fields_sha256")},
        "policy_id": R.REPLAY_ID,
    }


def installed_replay(root, body, runs_root=None) -> dict:
    """POST installed-replay: verified ref + point + detail=preview|check.  Pure CPU."""
    bound = _bind(Path(root), body, runs_root)
    if not bound.get("ok"):
        return bound
    try:
        point = R.point_from_dict(body.get("point") or {})
        if body.get("action") == "align_phase":
            aligned = R.align_phase_point(bound["ctx"], point)
            R.validate_point(aligned)
            return {"ok": True, **_echo(bound, body), "action": "align_phase",
                    "point": R.point_to_dict(aligned),
                    "note": "nearest on-axis phase-aligned delay for this slope/crossover; not applied by the server"}
        result = R.evaluate_point(bound["ctx"], point, detail=str(body.get("detail") or "preview"))
    except R.ReplayRefusal as exc:
        return {"ok": False, "refusal": exc.as_dict()}
    return {"ok": True, **_echo(bound, body), **result}


def installed_fit(root, body, runs_root=None) -> dict:
    """POST installed-fit: bounded CPU search; returns a candidate, never applies it."""
    bound = _bind(Path(root), body, runs_root)
    if not bound.get("ok"):
        return bound
    try:
        point = R.point_from_dict(body.get("point") or {})
        budget = int(body.get("budget") or 240)
        slopes = body.get("slopes") or ("LR2", "LR4", "LR8")
        if not isinstance(slopes, (list, tuple)) or not slopes \
                or any(s not in ("LR2", "LR4", "LR8") for s in slopes):
            raise R.ReplayRefusal("REFUSED_RANGE", "slopes must be a non-empty subset of LR2/LR4/LR8",
                                  "choose supported slopes")
        xo = body.get("xo_candidates_hz")
        if xo is not None and (not isinstance(xo, list) or not xo):
            raise R.ReplayRefusal("REFUSED_RANGE", "xo_candidates_hz must be a non-empty list",
                                  "send the crossover candidates to try")
        result = R.fit_search(bound["ctx"], point, budget=budget,
                              slopes=tuple(slopes), xo_candidates=xo)
    except R.ReplayRefusal as exc:
        return {"ok": False, "refusal": exc.as_dict()}
    except (TypeError, ValueError):
        return {"ok": False, "refusal": {"code": "REFUSED_RANGE",
                                         "message": "budget must be an integer",
                                         "remedy": "send a numeric evaluation budget"}}
    return {"ok": True, **_echo(bound, body), **result}
