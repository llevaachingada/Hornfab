"""CPU-only component-assembly preview HTTP handlers (2026-12-16 amendment / closeout).

Additive seam beside the installed replay/fit routes: resolve a server-issued case ref or an
exact draft occurrence/placement, then call :mod:`hornlab_search.system.component_assembly`.
Nothing here starts a solver, mesher, worker or GPU job.  The preview is labelled
``SCREEN_COMPLEX_APPROX`` and never carries an installed pass badge; a missing independent
complex cabinet/woofer field or a stale identity is a typed refusal.  Saved preview scenes and
DSP points live under ``runs/gui_installed/previews`` as separate, revisioned records.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from hornlab_search.system import component_assembly as CA
from hornlab_search.system import installed_replay as R

from . import data_installed as INS
from .data_installed_library import LibraryArgError, decode_ref

__all__ = [
    "assembly_fit", "assembly_preview", "component_inventory",
    "installed_preview_get", "installed_preview_save", "installed_previews",
]

_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
_PREVIEW_SCHEMA = "hornlab-installed-preview-v1"


def _one(q, name: str, default: str = "") -> str:
    return str((q.get(name) or [default])[0])


def _finite(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _finite(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_finite(v) for v in value]
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    try:
        if hasattr(value, "item") and not isinstance(value, (int, float)):
            value = value.item()
    except Exception:  # noqa: BLE001 - defensive JSON shaping only
        pass
    if isinstance(value, complex):
        return None
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, int):
        return value
    return value


def _sha(payload: Any) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _case_from_ref(root: Path, ref: str, runs_root) -> tuple[Path, dict | None]:
    case_dir = decode_ref(root, ref, runs_root)
    verified = INS.installed_case(root, {"dir": [str(case_dir)]})
    if not verified.get("ok"):
        return case_dir, verified
    return case_dir, None


def _shape_preview(result: dict) -> dict:
    """Keep the core result, expose a flat scalar metrics block for the compact panel."""
    if not isinstance(result, dict):
        return {"ok": False, "refusal": {
            "code": "REFUSED_PREVIEW", "message": "preview returned no mapping",
            "remedy": "retry with a verified case and a supported DSP point"}}
    out = dict(result)
    metrics = out.get("metrics")
    if isinstance(metrics, dict):
        flat: dict[str, Any] = {"seated_loss_db": None, "ripple_db": None,
                                "vertical_drop_db": None}
        detail = metrics
        for name, rec in metrics.items():
            if isinstance(rec, dict):
                if "value_db" in rec:
                    key = {"seated_loss": "seated_loss_db",
                           "on_axis_ripple": "ripple_db",
                           "vertical_drop": "vertical_drop_db"}.get(name, f"{name}_db")
                    flat[key] = rec.get("value_db")
                elif "value" in rec:
                    flat[f"{name}"] = rec.get("value")
            elif rec is not None:
                flat[str(name)] = rec
        if out.get("nominal_margin_db") is not None:
            flat["worst_margin_db"] = out.get("nominal_margin_db")
        out["metrics_detail"] = detail
        out["metrics"] = flat
    return _finite(out)


# --------------------------------------------------------------------------- inventory


def component_inventory(root, q, runs_root=None) -> dict:
    """GET component-inventory: metadata/byte eligibility for a selected occurrence/draft."""
    q = q or {}
    ref = _one(q, "ref")
    design_hash = _one(q, "design_hash")
    box = _one(q, "box")
    case_dir = None
    if ref:
        case_dir, failed = _case_from_ref(Path(root), ref, runs_root)
        if failed is not None:
            return _finite(failed)
        verified = INS.installed_case(root, {"dir": [str(case_dir)]})
        case = verified.get("case") if verified.get("ok") else None
        if isinstance(case, dict):
            got_design = str(case.get("design_hash") or "")
            got_box = str(case.get("box") or "")
            if design_hash and design_hash != got_design:
                return {"ok": False, "refusal": {
                    "code": "REFUSED_CONFLICTING_IDENTITY",
                    "message": f"ref design {got_design!r} conflicts with design_hash={design_hash!r}",
                    "remedy": "omit the conflicting design_hash or reopen the intended case"}}
            if box and box != got_box:
                return {"ok": False, "refusal": {
                    "code": "REFUSED_CONFLICTING_IDENTITY",
                    "message": f"ref box {got_box!r} conflicts with box={box!r}",
                    "remedy": "omit the conflicting box or reopen the intended case"}}
            design_hash = design_hash or got_design
            box = box or got_box
    if not ref and not design_hash:
        raise LibraryArgError("ref or design_hash is required (open a speaker or draft first)")
    try:
        inv = CA.inventory_components(
            root=root, design_hash=design_hash or None, case_dir=case_dir,
            box=box or None, runs_root=runs_root, include_prototypes=False)
    except CA.AssemblyRefusal as exc:
        return {"ok": False, "refusal": exc.as_dict(), "solver_called": False}
    inv = dict(inv)
    if inv.get("ok") is False and not inv.get("refusal"):
        cab = inv.get("cabinet") if isinstance(inv.get("cabinet"), dict) else {}
        horn = inv.get("horn") if isinstance(inv.get("horn"), dict) else {}
        inv["refusal"] = (cab.get("refusal") or horn.get("refusal") or {
            "code": "REFUSED_COMPONENT_INCOMPLETE",
            "message": "the component inventory is incomplete for this occurrence",
            "remedy": "load a validated horn and independent cabinet component artifact"})
    if ref:
        inv["ref"] = ref
    if design_hash:
        inv["design_hash"] = design_hash
    if box:
        inv["box"] = box
    inv.setdefault("solver_called", False)
    return _finite(inv)


# --------------------------------------------------------------------------- case preview


def _preview_case(root, body, runs_root) -> dict:
    ref = str(body.get("ref") or "")
    case_dir, failed = _case_from_ref(Path(root), ref, runs_root)
    if failed is not None:
        return _finite(failed)
    verified = INS.installed_case(root, {"dir": [str(case_dir)]})
    if not verified.get("ok"):
        return _finite(verified)
    case = verified.get("case")
    expected = body.get("expected") if isinstance(body.get("expected"), dict) else {}
    if isinstance(case, dict):
        for key in ("physical_identity", "fields_sha256"):
            want = expected.get(key)
            if want and case.get(key) != want:
                return {"ok": False, "refusal": {
                    "code": "REFUSED_STALE",
                    "message": f"{key} no longer matches the opened case",
                    "remedy": "reopen the case; settings must be rebound explicitly"}}
    try:
        kwargs = {"horn_translation_m": body.get("horn_translation_m")}
        if body.get("cabinet_translation_m") is not None:
            kwargs["cabinet_translation_m"] = body.get("cabinet_translation_m")
        result = CA.preview_for_case(
            case_dir, point=body.get("point") or {}, detail=str(body.get("detail") or "preview"),
            root=root, runs_root=runs_root, **kwargs)
    except CA.AssemblyRefusal as exc:
        return {"ok": False, "refusal": exc.as_dict(), "solver_called": False}
    result = dict(result)
    result.setdefault("ref", ref)
    result.setdefault("revision", body.get("revision"))
    if isinstance(case, dict):
        result.setdefault("expected", {"physical_identity": case.get("physical_identity"),
                                       "fields_sha256": case.get("fields_sha256")})
    result.setdefault("solver_called", False)
    return _shape_preview(result)


# --------------------------------------------------------------------------- draft preview


def _resolve_draft(root: Path, draft: dict, runs_root) -> dict:
    from hornlab_search.system import installed_session as S
    from hornlab_search.system import speaker_solve as ss

    from . import data_installed_plan as PLAN

    if not isinstance(draft, dict) or not draft:
        raise LibraryArgError("draft must be a non-empty object")
    runs_path = Path(runs_root).resolve() if runs_root else (root / "runs").resolve()
    try:
        _src, source_record = PLAN._source_from_draft(root, draft, runs_path)
        selection, resolved, record, grid, _offset = PLAN._resolve_and_select(
            root, draft, source_record, runs_path)
    except S.SessionRefusal as exc:
        return {"ok": False, "refusal": exc.as_dict()}
    except ss.DesignResolutionError as exc:
        return {"ok": False, "refusal": {
            "code": S.REFUSED_DESIGN, "message": str(exc),
            "remedy": "pick an exact saved horn occurrence and a supported cabinet"}}
    record = record if isinstance(record, dict) else {}
    horn_mesh = PLAN._recorded_horn_mesh(root, record) if record else None
    if horn_mesh is None:
        stored = getattr(resolved, "stored_mesh", None)
        horn_mesh = Path(stored) if stored is not None and Path(stored).is_file() else None
    if horn_mesh is None or not Path(horn_mesh).is_file():
        return {"ok": False, "refusal": {
            "code": S.REFUSED_SOURCE_DATA,
            "message": "no horn mesh is available to resolve the placement axis",
            "remedy": "prepare geometry (CPU) first, then preview the draft"}}
    points = ss.read_mesh(horn_mesh)[0]
    nominal_m = [float(v) for v in ss.nominal_translation_m(points, selection.box)]
    pose = selection.pose if isinstance(selection.pose, Mapping) else None
    if pose and isinstance(pose.get("translation_mm"), (list, tuple)) \
            and len(pose.get("translation_mm")) == 3:
        horn_translation = [float(v) * 1e-3 for v in pose["translation_mm"]]
        frame_origin = [0.0, float(nominal_m[1]), 0.0]
        pose_record = dict(pose)
    else:
        offset_m = [float(v) * 1e-3 for v in selection.pose_offset_mm]
        horn_translation = [nominal_m[i] + offset_m[i] for i in range(3)]
        recorded_origin = record.get("frame_origin_m") if record else None
        frame_origin = ([float(v) for v in recorded_origin]
                        if isinstance(recorded_origin, (list, tuple)) and len(recorded_origin) == 3
                        else [0.0, float(nominal_m[1]), 0.0])
        pose_record = {"translation_mm": [v * 1e3 for v in horn_translation],
                       "pose_source": selection.pose_source,
                       "pose_offset_mm": list(selection.pose_offset_mm)}
    distance = float(record.get("distance_m") or 10.0) if record else 10.0
    clone_case = None
    if source_record.get("kind") == "case_dir":
        candidate = Path(str(source_record.get("case_dir") or ""))
        if candidate.is_file() or candidate.name == "case.json":
            candidate = candidate.parent
        if candidate.is_dir():
            clone_case = candidate
    draft_core = {
        "design_hash": selection.design_hash, "box": selection.box, "model": selection.model,
        "grid": grid,
        "placement": dict(draft.get("placement") or {"kind": "flush"}),
        "pose_offset_mm": [float(v) for v in selection.pose_offset_mm],
        "horn_translation_m": horn_translation, "frame_origin_m": frame_origin,
        "distance_m": distance,
        "source": source_record,
    }
    draft_digest = CA.contracts.domain_sha16("system.component_draft_v1", draft_core)
    return {"ok": True, "selection": selection, "resolved": resolved, "record": record,
            "grid": grid, "source_record": source_record, "clone_case": clone_case,
            "horn_mesh": Path(horn_mesh), "nominal_translation_m": nominal_m,
            "horn_translation_m": horn_translation, "frame_origin_m": frame_origin,
            "distance_m": distance, "pose": pose_record, "draft_core": draft_core,
            "draft_digest": draft_digest, "selection_dict": selection.to_dict()}


def _prepare_draft_bundle(root, body, runs_root) -> dict:
    """Resolve the draft, exact horn component and matching cabinet component (CPU only)."""
    root_p = Path(root).resolve()
    runs_path = Path(runs_root).resolve() if runs_root else (root_p / "runs").resolve()
    draft = body.get("draft")
    resolved = _resolve_draft(root_p, draft, runs_path)
    if not resolved.get("ok"):
        return resolved
    selection = resolved["selection"]
    case_dir = resolved["clone_case"]
    # Only pass a clone case's identity when the draft keeps its box; a box edit uses the box contract.
    case_for_identity = case_dir if (
        case_dir is not None and resolved["record"].get("box") == selection.box) else None
    inv = CA.inventory_components(
        root=root_p, design_hash=selection.design_hash, case_dir=case_for_identity,
        box=selection.box, runs_root=runs_path, include_prototypes=False)
    inv = dict(inv)
    if inv.get("ok") is False and not inv.get("refusal"):
        cab = inv.get("cabinet") if isinstance(inv.get("cabinet"), dict) else {}
        horn_inv = inv.get("horn") if isinstance(inv.get("horn"), dict) else {}
        inv["refusal"] = (cab.get("refusal") or horn_inv.get("refusal") or {
            "code": "REFUSED_COMPONENT_INCOMPLETE",
            "message": "the draft component inventory is incomplete",
            "remedy": "load a validated horn response and matching cabinet artifact"})
    if not inv.get("horn", {}).get("available"):
        return {"ok": False, "refusal": inv.get("refusal") or {
            "code": "REFUSED_NO_STANDALONE_HORN_FIELD",
            "message": "no eligible standalone horn response exists for this occurrence",
            "remedy": "solve the horn or choose a saved design with a standalone response"},
            "inventory": inv, "draft": resolved["draft_core"],
            "draft_digest": resolved["draft_digest"], "solver_called": False}
    cabinet = inv.get("cabinet") if isinstance(inv.get("cabinet"), dict) else {}
    if not cabinet.get("usable_for_coherent_sum") or not cabinet.get("matched"):
        return {"ok": False, "refusal": cabinet.get("refusal") or inv.get("refusal") or {
            "code": "REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD",
            "message": "no matching independent complex cabinet field is registered",
            "remedy": "prepare a cabinet-only reference artifact for this exact box"},
            "inventory": inv, "horn": inv.get("horn"), "cabinet": cabinet,
            "piston_fallback": inv.get("piston_fallback"),
            "draft": resolved["draft_core"], "draft_digest": resolved["draft_digest"],
            "installed_replay_available": True, "solver_called": False}
    try:
        horn = CA.prepare_horn_component(
            case_dir=case_dir, design_hash=selection.design_hash, root=root_p,
            runs_root=runs_path)
        matched = cabinet.get("matched") or {}
        manifest_path = matched.get("manifest_path")
        if not manifest_path:
            raise CA.AssemblyRefusal("REFUSED_MISSING_SOURCE", "matched cabinet has no manifest path",
                                     "re-scan the component artifact registry")
        woofer = CA.load_component_artifact(manifest_path, root=root_p, runs_root=runs_path)
    except CA.AssemblyRefusal as exc:
        return {"ok": False, "refusal": exc.as_dict(), "draft": resolved["draft_core"],
                "draft_digest": resolved["draft_digest"], "solver_called": False}
    observation = {
        "source": "cabinet_component_grid",
        "dirs_xyz": woofer["dirs_xyz"],
        "h_angles_deg": woofer.get("h_angles_deg"),
        "v_angles_deg": woofer.get("v_angles_deg"),
        "balloon_dirs": woofer.get("balloon_dirs"),
        "balloon_layout": woofer.get("balloon_layout"),
        "h_n": woofer.get("h_n"), "v_n": woofer.get("v_n"),
        "balloon_n": woofer.get("balloon_n"),
        "freqs_hz": None,
    }
    identity = {
        "draft_digest": resolved["draft_digest"],
        "design_hash": selection.design_hash, "box": selection.box, "model": selection.model,
        "grid": resolved["grid"], "pose_offset_mm": [float(v) for v in selection.pose_offset_mm],
        "horn_translation_m": resolved["horn_translation_m"],
        "frame_origin_m": resolved["frame_origin_m"],
        "distance_m": resolved["distance_m"],
        "horn_component_id": horn["component_id"],
        "horn_file_sha256": horn.get("file_sha256"),
        "cabinet_component_id": woofer["component_id"],
        "cabinet_file_sha256": woofer.get("file_sha256") or
                               (woofer.get("artifact", {}).get("field") or {}).get("sha256"),
        "cabinet_geometry_digest": woofer.get("artifact", {}).get("geometry_digest"),
        "policy_id": CA.ASSEMBLY_PREVIEW_POLICY_ID,
    }
    identity["scene_digest"] = CA.contracts.domain_sha16("system.component_scene_v1", identity)
    expected = body.get("expected") if isinstance(body.get("expected"), dict) else {}
    for key in ("draft_digest", "horn_file_sha256", "cabinet_file_sha256", "scene_digest"):
        want = expected.get(key)
        have = identity.get(key)
        if want and have is not None and want != have:
            return {"ok": False, "refusal": {
                "code": "REFUSED_STALE",
                "message": f"{key} no longer matches the current draft/components",
                "remedy": "reopen or re-review the draft; do not apply saved settings silently"},
                "identity": identity, "draft": resolved["draft_core"],
                "solver_called": False}
    return {"ok": True, "resolved": resolved, "inventory": inv, "horn": horn,
            "woofer": woofer, "observation": observation, "identity": identity}


def _evaluate_bundle(bundle: dict, body: dict) -> dict:
    resolved = bundle["resolved"]
    identity = bundle["identity"]
    try:
        result = CA.evaluate_components(
            {"horn": bundle["horn"], "woofer": bundle["woofer"]},
            {"horn": {"translation_m": resolved["horn_translation_m"]},
             "woofer": {"translation_m": [0.0, 0.0, 0.0]}},
            frame_origin_m=resolved["frame_origin_m"],
            observation_distance_m=resolved["distance_m"],
            point=body.get("point") or {}, detail=str(body.get("detail") or "preview"),
            observation=bundle["observation"])
    except CA.AssemblyRefusal as exc:
        return {"ok": False, "refusal": exc.as_dict(), "identity": identity,
                "draft": resolved["draft_core"], "solver_called": False}
    out = dict(result)
    out["draft"] = resolved["draft_core"]
    out["selection"] = resolved["selection_dict"]
    out["pose"] = resolved["pose"]
    out["identity"] = identity
    out["draft_digest"] = identity["draft_digest"]
    out["scene_digest"] = identity["scene_digest"]
    out["revision"] = body.get("revision")
    out["solver_called"] = False
    out["installed_replay_available"] = True
    return _shape_preview(out)


def _preview_draft(root, body, runs_root) -> dict:
    bundle = _prepare_draft_bundle(root, body, runs_root)
    if not bundle.get("ok"):
        return bundle
    return _evaluate_bundle(bundle, body)


# --------------------------------------------------------------------------- save/list previews


def _previews_dir(root: Path, runs_root) -> Path:
    runs = Path(runs_root).resolve() if runs_root else (Path(root) / "runs").resolve()
    return runs / "gui_installed" / "previews"


def _load_preview(path: Path) -> dict:
    record = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(record, dict) or record.get("kind") != _PREVIEW_SCHEMA:
        raise LibraryArgError("not a saved preview record")
    return record


def installed_previews(root, q=None, runs_root=None) -> dict:
    folder = _previews_dir(Path(root), runs_root)
    rows = []
    if folder.is_dir():
        for path in sorted(folder.glob("*.json")):
            try:
                rec = _load_preview(path)
            except (OSError, ValueError, LibraryArgError):
                continue
            rows.append({
                "id": rec.get("id"), "title": rec.get("title"),
                "revision": rec.get("revision"), "updated_at": rec.get("updated_at"),
                "label": rec.get("label"), "fidelity": rec.get("fidelity"),
                "verified": bool(rec.get("verified")),
                "draft_digest": (rec.get("identity") or {}).get("draft_digest"),
                "scene_digest": (rec.get("identity") or {}).get("scene_digest"),
                "design_hash": rec.get("draft", {}).get("design_hash"),
                "box": rec.get("draft", {}).get("box"),
            })
    rows.sort(key=lambda r: (r.get("updated_at") or ""), reverse=True)
    return {"ok": True, "previews": rows, "folder_present": folder.is_dir()}


def installed_preview_get(root, q, runs_root=None) -> dict:
    preview_id = _one(q, "id")
    if not preview_id or not _ID_RE.fullmatch(preview_id):
        raise LibraryArgError("id is required and must be a saved-preview id")
    path = _previews_dir(Path(root), runs_root) / f"{preview_id}.json"
    if not path.is_file():
        return {"ok": False, "refusal": {
            "code": "REFUSED_DESIGN", "message": f"no saved preview {preview_id!r}",
            "remedy": "save the current draft preview first"}}
    rec = _load_preview(path)
    status = "available"
    reason = None
    try:
        resolved = _resolve_draft(Path(root).resolve(), rec.get("draft") or {}, runs_root)
        if not resolved.get("ok"):
            status = "stale"
            reason = (resolved.get("refusal") or {}).get("message") or "draft no longer resolves"
        else:
            saved_identity = rec.get("identity") or {}
            for key in ("design_hash", "box", "model", "pose_offset_mm"):
                have = saved_identity.get(key)
                want = resolved["draft_core"].get(key)
                if key in ("design_hash", "box", "model") and have != want:
                    status, reason = "stale", f"{key} changed"
                if key == "pose_offset_mm" and have is not None:
                    if any(abs(float(a) - float(b)) > 1e-6 for a, b in zip(have, want)):
                        status, reason = "stale", "placement changed"
            if resolved["draft_digest"] != saved_identity.get("draft_digest"):
                status, reason = "stale", "draft identity digest changed"
    except (LibraryArgError, OSError, ValueError) as exc:
        status, reason = "stale", str(exc)
    return {"ok": True, "preview": {**rec, "status": status, "reason": reason}}


def installed_preview_save(root, body, runs_root=None) -> dict:
    if not isinstance(body, dict):
        raise LibraryArgError("a JSON object body is required")
    draft = body.get("draft")
    if not isinstance(draft, dict) or not draft:
        raise LibraryArgError("draft is required to save an approximate preview")
    bundle = _prepare_draft_bundle(Path(root).resolve(), body, runs_root)
    if not bundle.get("ok"):
        return _finite(bundle)
    identity = bundle["identity"]
    point = body.get("point") or {}
    _finite(point)
    folder = _previews_dir(Path(root), runs_root)
    preview_id = body.get("id") or uuid.uuid4().hex[:16]
    if not isinstance(preview_id, str) or not _ID_RE.fullmatch(preview_id):
        raise LibraryArgError("id must match ^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
    target = folder / f"{preview_id}.json"
    revision = 1
    if target.is_file():
        existing = _load_preview(target)
        if body.get("revision") != existing.get("revision"):
            return {"ok": False, "refusal": {
                "code": "REFUSED_STALE",
                "message": "this preview draft was saved again elsewhere (revision moved)",
                "remedy": "reload it, then save as a new revision"}}
        revision = int(existing.get("revision") or 0) + 1
    now = _now()
    record = {
        "kind": _PREVIEW_SCHEMA, "id": preview_id,
        "title": str(body.get("title") or "Untitled approximate preview")[:200],
        "revision": revision, "created_at": now, "updated_at": now,
        "label": "approximate_preview", "verified": False,
        "fidelity": CA.ASSEMBLY_PREVIEW_FIDELITY,
        "policy_id": CA.ASSEMBLY_PREVIEW_POLICY_ID,
        "draft": bundle["resolved"]["draft_core"],
        "selection": bundle["resolved"]["selection_dict"],
        "pose": bundle["resolved"]["pose"],
        "identity": identity,
        "point": _finite(point),
        "source": bundle["resolved"]["source_record"],
        "warnings": [
            "approximate isolated-component preview; not an installed solve",
            "promotion requires the existing reviewed installed BEM solve; no pass badge",
        ],
    }
    folder.mkdir(parents=True, exist_ok=True)
    tmp = folder / f".{preview_id}.{uuid.uuid4().hex}.tmp"
    tmp.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, target)
    return {"ok": True, "preview": {
        "id": preview_id, "revision": revision, "title": record["title"],
        "label": record["label"], "verified": False, "identity": identity}}


# --------------------------------------------------------------------------- fit


def assembly_fit(root, body, runs_root=None) -> dict:
    """POST assembly-fit: bounded CPU candidate search on the current preview (never applied)."""
    if not isinstance(body, dict):
        raise LibraryArgError("a JSON object body is required")
    if body.get("draft"):
        bundle = _prepare_draft_bundle(Path(root).resolve(), body, runs_root)
        if not bundle.get("ok"):
            return _finite(bundle)
        resolved = bundle["resolved"]
        try:
            result = CA.evaluate_components(
                {"horn": bundle["horn"], "woofer": bundle["woofer"]},
                {"horn": {"translation_m": resolved["horn_translation_m"]},
                 "woofer": {"translation_m": [0.0, 0.0, 0.0]}},
                frame_origin_m=resolved["frame_origin_m"],
                observation_distance_m=resolved["distance_m"],
                point=body.get("point") or {}, detail="preview",
                observation=bundle["observation"], include_fields=True)
            ctx = result.get("replay_context")
            if ctx is None:
                raise CA.AssemblyRefusal("REFUSED_METRIC_GRID",
                                         "no replay context for this preview grid",
                                         "use native supported frequencies")
            point = R.point_from_dict(body.get("point") or {})
            budget = max(10, min(int(body.get("budget") or 120), 500))
            fit = R.fit_search(ctx, point, budget=budget)
            out = {"ok": True, "provider": "component_preview_fit",
                   "policy_id": CA.ASSEMBLY_PREVIEW_POLICY_ID,
                   "fidelity": CA.ASSEMBLY_PREVIEW_FIDELITY, "verified": False,
                   "solver_called": False, "draft_digest": bundle["identity"]["draft_digest"],
                   "scene_digest": bundle["identity"]["scene_digest"],
                   "identity": bundle["identity"], "fit": fit,
                   "warnings": ["approximate preview fit candidate; not applied; research only"]}
            return _finite(out)
        except (CA.AssemblyRefusal, R.ReplayRefusal, ValueError, TypeError) as exc:
            refusal = exc.as_dict() if hasattr(exc, "as_dict") else {
                "code": "REFUSED_FIT", "message": str(exc), "remedy": "check the point and grid"}
            return {"ok": False, "refusal": refusal, "solver_called": False}
    ref = str(body.get("ref") or "")
    if ref:
        case_dir, failed = _case_from_ref(Path(root), ref, runs_root)
        if failed is not None:
            return _finite(failed)
        try:
            point = R.point_from_dict(body.get("point") or {})
            budget = max(10, min(int(body.get("budget") or 120), 500))
            result = CA.fit_preview_for_case(case_dir, point=point, budget=budget,
                                             root=root, runs_root=runs_root)
            result = dict(result)
            result.setdefault("solver_called", False)
            return _finite(result)
        except (CA.AssemblyRefusal, R.ReplayRefusal, ValueError, TypeError) as exc:
            refusal = exc.as_dict() if hasattr(exc, "as_dict") else {
                "code": "REFUSED_FIT", "message": str(exc), "remedy": "check the point and grid"}
            return {"ok": False, "refusal": refusal, "solver_called": False}
    raise LibraryArgError("ref or draft is required for a preview fit")


# --------------------------------------------------------------------------- entry


def assembly_preview(root, body, runs_root=None) -> dict:
    """POST assembly-preview: CPU-only coherent preview of a bound occurrence or draft."""
    if not isinstance(body, dict):
        raise LibraryArgError("a JSON object body is required")
    ref = str(body.get("ref") or "")
    if body.get("draft") and ref:
        return {"ok": False, "refusal": {
            "code": "REFUSED_CONFLICTING_IDENTITY",
            "message": "send either ref (solved occurrence) or draft (new/edited assembly), not both",
            "remedy": "clear the verified-case ref or the draft source"}}
    if body.get("draft") is not None:
        return _preview_draft(Path(root).resolve(), body, runs_root)
    if ref:
        return _preview_case(root, body, runs_root)
    raise LibraryArgError("ref or draft is required for a component preview")
