"""Assembly planning, review records and job argv for installed solves (handoff §§6–7, slice E).

A plan is pure: it resolves one exact occurrence, a supported box and a placement (spacing-first
through the Engineering helpers in ``search/speaker_fitness`` — reused read-only, never edited
here), recomputes the physical identity, and matches exact reuse candidates from the library.
It writes one immutable server-side review record.  Dispatch is a separate, deliberate step:
the argv builders re-validate the review (drift = "Assembly changed. Review again."), require
the standing GUI launch authorization for the GPU kind, and refuse a second approval of the
same review.  The worker (``tools/system/gui_installed_job.py``) re-validates again inside the
child and writes the only success receipt that counts.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from hornlab_search.search import speaker_fitness as SF
from hornlab_search.system import installed_session as S
from hornlab_search.system import speaker_solve as ss

from .data_installed_library import LibraryArgError, decode_ref, scan_case_rows

__all__ = [
    "REVIEW_SCHEMA", "case_out_dir", "installed_bem_argv", "installed_build_argv",
    "installed_plan", "load_review", "reviews_dir", "stamp_approval", "validate_review",
]

REVIEW_SCHEMA = "hornlab-installed-review-v1"
_GRID_NAMES = ("search", "full")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _runs(runs_root) -> Path:
    return Path(runs_root).resolve()


def reviews_dir(runs_root) -> Path:
    return _runs(runs_root) / "gui_installed" / "reviews"


def case_out_dir(runs_root, physical_identity: str, design_hash: str) -> Path:
    """Stable contained build location: parent of ``case/`` for one physical identity."""
    return _runs(runs_root) / "gui_installed" / "cases" / physical_identity / design_hash


def _digest(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def _finite(value, name: str) -> float:
    try:
        out = float(value)
    except (TypeError, ValueError):
        raise LibraryArgError(f"{name} must be a number, got {value!r}") from None
    if not math.isfinite(out):
        raise LibraryArgError(f"{name} must be finite")
    return out


# --------------------------------------------------------------------------- resolution


def _source_from_draft(root: Path, draft: dict, runs_root):
    """(source, persisted source record) for select/resolve.  Persisted form stays server-side."""
    if draft.get("clone_ref"):
        case_dir = decode_ref(root, str(draft["clone_ref"]), runs_root)
        record = {"kind": "case_dir", "case_dir": str(case_dir)}
        return case_dir, record
    if draft.get("run") and draft.get("design"):
        record = {"kind": "run_design", "run": str(draft["run"]), "design": str(draft["design"])}
        return (str(_runs(runs_root) / "runs" / str(draft["run"])), str(draft["design"])), record
    if draft.get("design_hash"):
        record = {"kind": "design_hash", "design_hash": str(draft["design_hash"])}
        return str(draft["design_hash"]), record
    raise LibraryArgError("a source is required: clone a solved speaker, or give run + design")


def _source_from_record(record: dict, runs_root):
    kind = record.get("kind")
    if kind == "case_dir":
        return Path(str(record["case_dir"]))
    if kind == "run_design":
        return (str(_runs(runs_root) / "runs" / str(record["run"])), str(record["design"]))
    if kind == "design_hash":
        return str(record["design_hash"])
    raise LibraryArgError("review record has an unknown source kind")


def _quadrants_for(resolved, record: dict | None) -> str | None:
    if isinstance(record, dict) and record.get("quadrants"):
        return str(record["quadrants"])
    mesh = getattr(getattr(resolved, "cfg", None), "mesh", None)
    value = getattr(mesh, "quadrants", None)
    return str(value) if value else None


def _recorded_horn_mesh(root: Path, record: dict | None) -> Path | None:
    """A stored case's own recorded horn mesh path (handoff §6: reuse it, never substitute)."""
    if not isinstance(record, dict):
        return None
    pose = record.get("pose") if isinstance(record.get("pose"), dict) else {}
    raw = pose.get("horn_mesh_path") if isinstance(pose, dict) else None
    if not isinstance(raw, str) or not raw:
        return None
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = root / candidate
    return candidate if candidate.is_file() else None


def _offset_for(draft: dict, resolved, box: str, record: dict | None,
                mesh_override: Path | None = None):
    """Placement → additive solver offset (mm), or None for the stored/nominal flush pose."""
    placement = draft.get("placement") or {"kind": "flush"}
    kind = placement.get("kind", "flush")
    if kind == "flush":
        return None
    if kind == "offset":
        raw = placement.get("pose_offset_mm")
        if not (isinstance(raw, (list, tuple)) and len(raw) == 3):
            raise LibraryArgError("placement.pose_offset_mm must be [dx, dy, dz] in mm")
        try:
            return tuple(ss.normalise_pose_offset(tuple(_finite(v, "pose_offset_mm") for v in raw)))
        except ss.DesignResolutionError as exc:
            raise LibraryArgError(str(exc)) from None
    if kind == "spacing":
        spacing = _finite(placement.get("spacing_mm", 220.0), "spacing_mm")
        projection = _finite(placement.get("projection_mm", 80.0), "projection_mm")
        mesh_path = mesh_override or (Path(resolved.stored_mesh) if resolved.stored_mesh else None)
        if mesh_path is None or not Path(mesh_path).is_file():
            raise LibraryArgError(
                "spacing placement needs the horn mesh to locate the throat axis; "
                "prepare geometry (CPU) first, then review again")
        # A recorded full horn mesh needs no quadrant expansion; a run-design fundamental
        # domain mesh takes the quadrants its own cfg declares.
        quadrants = None if mesh_override is not None else _quadrants_for(resolved, None)
        return tuple(SF.spacing_pose_offset_from_mesh(
            mesh_path, box, spacing_mm=spacing, projection_mm=projection,
            quadrants=quadrants))
    raise LibraryArgError(f"unknown placement kind {kind!r} (spacing | flush | offset)")


def _design_runs_root(root: Path, runs_root) -> Path:
    """Where saved design occurrences live: the canonical ``<root>/runs`` (the GUI runs dir
    only holds reviews/receipts/cases and only when it actually contains the run)."""
    canonical = (root / "runs").resolve()
    if canonical.is_dir():
        return canonical
    return _runs(runs_root)


def _resolve_and_select(root: Path, draft: dict, source_record: dict, runs_root):
    runs_root = _design_runs_root(Path(root), runs_root)
    box = str(draft.get("box") or "")
    if box not in ss.BOXES:
        raise LibraryArgError(f"box {box!r} is not supported; choose one of {sorted(ss.BOXES)}")
    model = str(draft.get("model") or "full")
    if model not in ("full", "half"):
        raise LibraryArgError("model must be 'full' or 'half'")
    grid = str(draft.get("grid") or "search")
    if grid not in _GRID_NAMES:
        raise LibraryArgError(f"grid must be one of {list(_GRID_NAMES)}")
    source = _source_from_record(source_record, runs_root) if source_record.get("kind") else \
        _source_from_draft(root, draft, runs_root)[0]
    resolved = ss.resolve_case(source, box, runs_root=_runs(runs_root))
    record = None
    if resolved.case_json is not None:
        try:
            record = json.loads(Path(resolved.case_json).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            record = None
    horn_mesh = _recorded_horn_mesh(root, record)
    offset = _offset_for(draft, resolved, box, record, mesh_override=horn_mesh)
    selection = S.select_assembly(source, box=box, model=model, pose_offset_mm=offset,
                                  horn_mesh=horn_mesh, runs_root=_runs(runs_root))
    return selection, resolved, record, grid, offset


def _identity_at(source, selection, resolved, record, grid: str):
    horn_epw = f_max_hz = None
    if isinstance(record, dict):
        if record.get("horn_epw") is not None:
            horn_epw = float(record["horn_epw"])
        if record.get("f_max_hz") is not None:
            f_max_hz = float(record["f_max_hz"])
    if horn_epw is None:
        horn_epw = float(getattr(resolved.cfg.mesh, "epw", ss.EPW))
    if f_max_hz is None:
        f_max_hz = float(ss.F_MAX_HZ)
    offset = tuple(float(v) for v in ss.normalise_pose_offset(selection.pose_offset_mm))
    physical = SF.resolved_physical_inputs(
        resolved.design, resolved.cfg, box=selection.box, model=selection.model,
        design_hash=selection.design_hash, pose_offset_mm=offset, grid=grid,
        horn_epw=horn_epw, f_max_hz=f_max_hz,
        placement=dict(selection.pose) if selection.pose is not None else None)
    return SF.physical_identity_digest(physical), physical, offset


def _adopt_stored_identity(draft: dict, record: dict | None, selection,
                           grid_id: str | None, physical_identity: str | None):
    """Adopt a clone's stored identity when the draft reproduces that case exactly.

    The recomputation differs from the original producer only by last-bit pose arithmetic;
    adopting the stored identity (whose manifest verifies the bytes) prevents a duplicate
    dispatch of an identical assembly.  Returns (identity, source)."""
    if physical_identity is None or not draft.get("clone_ref") \
            or not isinstance(record, dict) or not record.get("physical_identity"):
        return physical_identity, "recomputed"
    stored_offset = record.get("pose_offset_mm")
    offset_match = isinstance(stored_offset, (list, tuple)) and len(stored_offset) == 3 and all(
        abs(float(a) - float(b)) < 1e-6 for a, b in zip(stored_offset, selection.pose_offset_mm))
    manifest = record.get("physical_inputs") if isinstance(record.get("physical_inputs"), dict) else {}
    stored_grid = (manifest.get("numerical") or {}).get("grid_id") if isinstance(manifest, dict) else None
    if offset_match and grid_id == stored_grid and record.get("box") == selection.box:
        return str(record["physical_identity"]), "stored_case"
    return physical_identity, "recomputed"


def _reuse_candidates(root: Path, runs_root, selection, grid_id: str | None, physical_identity: str | None):
    rows, _ = scan_case_rows(root, runs_root)
    offset = tuple(float(v) for v in selection.pose_offset_mm)
    out = []
    for row in rows:
        if row["horn_design"] != selection.design_hash or row["box"] != selection.box:
            continue
        row_offset = row.get("pose_offset_mm")
        offset_match = isinstance(row_offset, list) and len(row_offset) == 3 \
            and all(abs(float(a) - b) < 1e-3 for a, b in zip(row_offset, offset))
        identity_match = bool(physical_identity and row["physical_identity"] == physical_identity)
        if not (offset_match or identity_match):
            continue
        entry = {"ref": row["ref"], "label": row["label"], "result_state": row["result_state"],
                 "grid_id": row["grid_id"], "exact_identity": identity_match,
                 "seconds": None}
        case_dir = decode_ref(root, row["ref"], runs_root)
        try:
            rec = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
            if isinstance(rec, dict) and rec.get("seconds") is not None:
                entry["seconds"] = float(rec["seconds"])
        except (OSError, ValueError, TypeError):
            pass
        out.append(entry)
    out.sort(key=lambda e: (not e["exact_identity"], e["result_state"] != "solved"))
    return out


def _atomic_write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f".{path.name}.{uuid.uuid4().hex}.tmp"
    tmp.write_text(json.dumps(payload, indent=1, default=str) + "\n", encoding="utf-8")
    os.replace(tmp, path)


# --------------------------------------------------------------------------- plan


def installed_plan(root, body, runs_root=None) -> dict:
    """POST installed-plan: pure review.  No build, no solve, no dispatch."""
    if not isinstance(body, dict):
        raise LibraryArgError("a JSON object body is required")
    root_path = Path(root).resolve()
    runs_path = _runs(runs_root) if runs_root else (root_path / "runs").resolve()
    draft = dict(body.get("draft") or {})
    try:
        _src, source_record = _source_from_draft(root_path, draft, runs_path)
        selection, resolved, record, grid, _offset = _resolve_and_select(
            root_path, draft, source_record, runs_path)
    except S.SessionRefusal as exc:
        return {"ok": False, "refusal": exc.as_dict()}
    except ss.DesignResolutionError as exc:
        return {"ok": False, "refusal": {"code": S.REFUSED_DESIGN, "message": str(exc),
                                         "remedy": "pick an exact saved horn occurrence"}}
    except LibraryArgError:
        raise
    warnings: list[str] = []
    physical_identity = None
    grid_id = None
    try:
        physical_identity, physical, _ = _identity_at(_src, selection, resolved, record, grid)
        grid_id = physical["numerical"]["grid_id"]
    except Exception as exc:  # noqa: BLE001 - identity inputs incomplete = planning blocker, stated plainly
        warnings.append(f"physical identity could not be resolved yet: {exc}")
    physical_identity, identity_source = _adopt_stored_identity(
        draft, record, selection, grid_id, physical_identity)
    reuse = _reuse_candidates(root_path, runs_path, selection, grid_id, physical_identity)
    exact = [r for r in reuse if r["result_state"] == "solved"]
    built = [r for r in reuse if r["result_state"] == "build_only"]
    gui_case = None
    if physical_identity:
        candidate_dir = case_out_dir(runs_path, physical_identity, selection.design_hash) / "case"
        if (candidate_dir / "case.json").is_file():
            gui_case = candidate_dir
    needs_build = not exact and not built and gui_case is None
    cost = None
    cost_source = None
    for entry in reuse:
        if entry.get("seconds"):
            cost = float(entry["seconds"])
            cost_source = f"stored case {entry['label']}"
            break
    digest = _digest({"draft": draft, "source": source_record,
                      "pose_offset_mm": list(selection.pose_offset_mm),
                      "physical_identity": physical_identity, "box": selection.box,
                      "model": selection.model, "grid": grid})
    review_id = uuid.uuid4().hex[:16]
    review = {
        "kind": REVIEW_SCHEMA, "review_id": review_id, "digest": digest, "created_at": _now(),
        "draft": draft, "source": source_record,
        "selection": selection.to_dict(),
        "physical_identity": physical_identity, "identity_source": identity_source,
        "grid_id": grid_id, "grid": grid,
        "job_id": None, "approved_job_id": None,
    }
    _atomic_write(reviews_dir(runs_path) / f"{review_id}.json", review)
    placement = draft.get("placement") or {"kind": "flush"}
    return {
        "ok": True, "review_id": review_id, "digest": digest,
        "summary": {
            "design_hash": selection.design_hash, "box": selection.box, "model": selection.model,
            "grid": grid, "grid_id": grid_id,
            "pose_offset_mm": list(selection.pose_offset_mm),
            "placement": placement,
            "clearance_status": selection.clearance_status,
            "clearance": dict(selection.clearance) if selection.clearance else None,
            "support": selection.support,
            "physical_identity": physical_identity, "identity_source": identity_source,
            "reuse": reuse, "exact_hit": bool(exact),
            "needs_build": needs_build,
            "cost_seconds_estimate": cost, "cost_source": cost_source,
            "warnings": warnings,
            "next": ("open the exact existing result" if exact else
                     "prepare geometry (CPU), then review again" if needs_build else
                     "review the single solve below"),
        },
    }


# --------------------------------------------------------------------------- dispatch


def load_review(runs_root, review_id: str) -> dict:
    if not isinstance(review_id, str) or not review_id.replace("-", "").isalnum() or len(review_id) > 64:
        raise LibraryArgError("review_id is invalid")
    path = reviews_dir(runs_root) / f"{review_id}.json"
    if not path.is_file():
        raise LibraryArgError(f"no review record {review_id!r}; review the assembly first")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(record, dict) or record.get("kind") != REVIEW_SCHEMA:
        raise LibraryArgError("review record is malformed")
    return record


def approval_path(runs_root, review_id: str) -> Path:
    return _runs(runs_root) / "gui_installed" / "approvals" / f"{review_id}.json"


def validate_review(root, runs_root, review_id: str, *, solve: bool = False) -> dict:
    """Re-resolve + drift-check a review.  Returns {review, selection, source, identity...}."""
    root_path = Path(root).resolve()
    runs_path = _runs(runs_root)
    review = load_review(runs_path, review_id)
    draft = review.get("draft") or {}
    source_record = review.get("source") or {}
    try:
        selection, resolved, record, grid, _ = _resolve_and_select(
            root_path, draft, source_record, runs_path)
    except S.SessionRefusal as exc:
        raise LibraryArgError(f"assembly changed since review: {exc.message}") from None
    physical_identity = None
    grid_id = None
    try:
        physical_identity, _physical, _ = _identity_at(None, selection, resolved, record, grid)
        grid_id = _physical["numerical"]["grid_id"]
    except Exception as exc:  # noqa: BLE001
        raise LibraryArgError(f"assembly identity no longer resolves ({exc}); review again") from None
    physical_identity, _identity_source = _adopt_stored_identity(
        draft, record, selection, grid_id, physical_identity)
    digest = _digest({"draft": draft, "source": source_record,
                      "pose_offset_mm": list(selection.pose_offset_mm),
                      "physical_identity": physical_identity, "box": selection.box,
                      "model": selection.model, "grid": grid})
    if digest != review.get("digest"):
        raise LibraryArgError("Assembly changed. Review again.")
    if solve:
        from . import data_hw_stage as HWS

        auth = HWS.authorization_state(root_path)
        if not auth.get("allowed"):
            raise LibraryArgError(
                f"installed BEM launch is not authorized ({auth.get('reason', 'see authorization state')})")
        if approval_path(runs_path, review_id).is_file():
            raise LibraryArgError(
                "this review was already approved for one job; open its result or review a fresh assembly")
    source = _source_from_record(source_record, runs_path)
    return {"review": review, "selection": selection, "source": source,
            "physical_identity": physical_identity, "grid": grid, "resolved": resolved}


def stamp_job(runs_root, review_id: str, job_id: str) -> dict:
    """Record which JobManager job a review maps to (receipts still decide the outcome)."""
    review = load_review(runs_root, review_id)
    review["job_id"] = job_id
    _atomic_write(reviews_dir(runs_root) / f"{review_id}.json", review)
    return review


def stamp_approval(runs_root, review_id: str, job_id: str) -> dict:
    """Persist the approval the worker's authorized_by binds to (called after a real launch)."""
    review = load_review(runs_root, review_id)
    approval = {"review_id": review_id, "digest": review.get("digest"),
                "job_id": job_id, "stamped_at": _now(),
                "authorized_by": f"gui-review:{review_id}"}
    _atomic_write(approval_path(runs_root, review_id), approval)
    path = reviews_dir(runs_root) / f"{review_id}.json"
    review["approved_job_id"] = job_id
    _atomic_write(path, review)
    return approval


def installed_receipt(root, runs_root, review_id: str) -> dict:
    """GET installed-receipt: the worker's receipt for a review (None until it finishes)."""
    runs_path = _runs(runs_root)
    try:
        review = load_review(runs_path, review_id)
    except (LibraryArgError, ValueError, OSError) as exc:
        return {"ok": False, "refusal": {"code": "REFUSED_DESIGN", "message": str(exc),
                                         "remedy": "review the assembly first"}}
    receipt_path = runs_path / "gui_installed" / "receipts" / f"{review_id}.json"
    receipt = None
    if receipt_path.is_file():
        try:
            receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            receipt = {"status": "unreadable"}
    return {"ok": True, "review_id": review_id, "job_id": review.get("job_id"),
            "approved_job_id": review.get("approved_job_id"), "receipt": receipt}


def _argv(runs_root, verb: str, review_id) -> list[str]:
    return ["--runs-root", str(_runs(runs_root)), verb, str(review_id)]


def installed_build_argv(root, runs_root, args: dict) -> tuple[list[str], bool]:
    """CPU geometry preparation for one reviewed draft.  Raises ValueError on any drift."""
    validate_review(Path(root), runs_root, str((args or {}).get("review_id") or ""), solve=False)
    return _argv(runs_root, "build", args["review_id"]), False


def installed_bem_argv(root, runs_root, args: dict) -> tuple[list[str], bool]:
    """The single deliberate GPU solve.  Authorization + approval-once are checked here so
    preview and launch cannot diverge; the server jobs route re-checks before spawning."""
    validate_review(Path(root), runs_root, str((args or {}).get("review_id") or ""), solve=True)
    return _argv(runs_root, "solve", args["review_id"]), True
