"""Read-only GUI surface for one installed two-way session.

Three calls, each one the session module already provides, and nothing else:

* ``installed_selection`` - resolve one exact assembly and pose and return the selection record
  (design, cabinet, pose, policy, honest clearance reading, support, mesh/cabinet hashes).  **No
  build, no solve, no file write.**
* ``installed_case`` - validate a stored case as a physical field for its own recorded manifest
  and return its identity/grid/hashes.  A case whose bytes do not verify is a refusal, never a hit.
* ``installed_compare`` - the baseline-vs-variant crossover comparison on two validated stored
  cases, with the session's plain-language notes.

Dispatch and dispatch refusal text are the session's own (``SessionRefusal``); this module only
turns them into JSON-ready dicts.  Nothing here dispatches a job, starts a worker, or touches the
GPU, and no view here is a product, hardware-delay or acoustic-merit claim.
"""
from __future__ import annotations

from pathlib import Path

from hornlab_search.system import installed_session as S
from hornlab_search.search import speaker_fitness as SF

__all__ = ["installed_selection", "installed_case", "installed_compare", "ArgError"]


class ArgError(ValueError):
    """A malformed GUI request (not a scientific refusal)."""


def _one(q, name: str, default: str = "") -> str:
    return str((q.get(name) or [default])[0])


def _float(q, name: str, default=None):
    raw = _one(q, name)
    if raw == "":
        return default
    try:
        return float(raw)
    except ValueError:
        raise ArgError(f"{name} must be a number, got {raw!r}") from None


def _refusal(exc: S.SessionRefusal) -> dict:
    return {"ok": False, "refusal": exc.as_dict()}


def installed_selection(root, q) -> dict:
    """Resolve one exact assembly + optional pose.  Read-only; never builds or solves."""
    case = _one(q, "case")
    run = _one(q, "run")
    design = _one(q, "design")
    if case:
        source = Path(case)
        if not source.is_absolute():
            source = Path(root) / source
    elif run and design:
        source = (Path(root) / "runs" / run, design)
    else:
        raise ArgError("give the saved case path (case=) or run= and design=")
    box = _one(q, "box", "12in")
    model = _one(q, "model", "full")
    pose = None
    dz = _float(q, "dz")
    dy = _float(q, "dy")
    dx = _float(q, "dx", 0.0)
    if dz is not None or dy is not None:
        pose = {"dz_mm": 0.0 if dz is None else dz,
                "dy_mm": dy, "dx_mm": 0.0 if dx is None else dx}
    try:
        sel = S.select_assembly(source, box=box, model=model, pose_request=pose,
                               horn_mesh=_one(q, "horn_mesh") or None)
    except S.SessionRefusal as exc:
        return _refusal(exc)
    except (FileNotFoundError, OSError) as exc:
        return {"ok": False, "refusal": {
            "code": S.REFUSED_DESIGN, "message": str(exc),
            "remedy": "pick a horn whose saved run and design still exist on disk"}}
    return {"ok": True, "selection": sel.to_dict(),
            "claim": S.CLAIM,
            "next": "one installed solve is required before any acoustic result exists"}


def installed_case(root, q) -> dict:
    """Validate a stored case as a physical field for its own manifest.  Read-only."""
    raw = _one(q, "dir") or _one(q, "case")
    if not raw:
        raise ArgError("dir is required (a stored installed case directory)")
    case_dir = Path(raw)
    if not case_dir.is_absolute():
        case_dir = Path(root) / case_dir
    case_path = case_dir / "case.json"
    if not case_path.is_file():
        raise ArgError(f"{case_dir} has no case.json")
    import json

    record = json.loads(case_path.read_text(encoding="utf-8"))
    manifest = record.get("physical_inputs")
    identity = record.get("physical_identity")
    if not isinstance(manifest, dict) or not isinstance(identity, str):
        return {"ok": False, "refusal": {
            "code": "REFUSED_STORAGE",
            "message": "this is a pre-manifest case; it is a historical import, not a session cache hit",
            "remedy": "use the historical import route in the report, or re-solve on the requested grid"}}
    rec = SF.fields_case_record(case_dir, record.get("design_hash"), record.get("box"),
                                record.get("model") or ("half" if record.get("half") else "full"),
                                pose_offset_mm=record.get("pose_offset_mm"),
                                expected_physical=manifest, expected_physical_identity=identity)
    if rec is None:
        return {"ok": False, "refusal": {
            "code": "REFUSED_STORAGE",
            "message": "the stored case does not verify for its own recorded physical identity",
            "remedy": "do not use it; re-solve on the requested grid"}}
    return {"ok": True, "case": {k: rec.get(k) for k in
                                 ("case_dir", "design_hash", "box", "model", "pose_offset_mm",
                                  "physical_identity", "grid_id", "n_frequencies", "n_angles",
                                  "mesh_sha256", "fields_sha256", "seconds", "dofs",
                                  "score_present")}}


def installed_compare(root, q) -> dict:
    """Baseline vs variant crossover comparison on two stored cases.  Read-only."""
    a, b = _one(q, "a"), _one(q, "b")
    if not a or not b:
        raise ArgError("a and b are required (two stored installed case directories)")
    dirs = []
    for raw in (a, b):
        p = Path(raw)
        dirs.append(p if p.is_absolute() else Path(root) / p)
    try:
        result = S.compare_alignment(dirs[0], dirs[1])
    except S.SessionRefusal as exc:
        return _refusal(exc)
    return {"ok": True, **result}
