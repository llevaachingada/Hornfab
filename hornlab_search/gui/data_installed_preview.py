"""CPU-only component-assembly preview HTTP handlers (2026-12-16 amendment / closeout).

Thin GUI adapter over the shared :mod:`hornlab_search.system.component_assembly` service:
resolve server-issued refs/drafts, call the same Python/CLI preview and fit functions, and store
approximate preview scenes/DSP separately from verified comparisons under
``runs/gui_installed/previews``.  No solver, mesher, worker or GPU job is reachable here.
"""
from __future__ import annotations

import json
import math
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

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


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _case_from_ref(root: Path, ref: str, runs_root) -> tuple[Path, dict | None]:
    case_dir = decode_ref(root, ref, runs_root)
    verified = INS.installed_case(root, {"dir": [str(case_dir)]})
    if not verified.get("ok"):
        return case_dir, verified
    return case_dir, None


def _normalize_draft(draft: Any, root: Path, runs_root) -> dict:
    """Decode a GUI clone ref to its contained case path for the shared service."""
    if not isinstance(draft, dict) or not draft:
        raise LibraryArgError("draft must be a non-empty object")
    out = dict(draft)
    clone = out.get("clone_ref")
    if isinstance(clone, str) and clone.startswith("ir1."):
        case_dir = decode_ref(root, clone, runs_root)
        out["clone_ref"] = str(case_dir.resolve())
    return out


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
            return _finite({**failed, "solver_called": False})
        verified = INS.installed_case(root, {"dir": [str(case_dir)]})
        case = verified.get("case") if verified.get("ok") else None
        if isinstance(case, dict):
            got_design = str(case.get("design_hash") or "")
            got_box = str(case.get("box") or "")
            if design_hash and design_hash != got_design:
                return {"ok": False, "solver_called": False, "refusal": {
                    "code": "REFUSED_CONFLICTING_IDENTITY",
                    "message": f"ref design {got_design!r} conflicts with design_hash={design_hash!r}",
                    "remedy": "omit the conflicting design_hash or reopen the intended case"}}
            if box and box != got_box:
                return {"ok": False, "solver_called": False, "refusal": {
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


# --------------------------------------------------------------------------- preview


def _preview_case(root, body, runs_root) -> dict:
    ref = str(body.get("ref") or "")
    case_dir, failed = _case_from_ref(Path(root), ref, runs_root)
    if failed is not None:
        return _finite({**failed, "solver_called": False})
    verified = INS.installed_case(root, {"dir": [str(case_dir)]})
    if not verified.get("ok"):
        return _finite({**verified, "solver_called": False})
    case = verified.get("case")
    expected = body.get("expected") if isinstance(body.get("expected"), dict) else {}
    if isinstance(case, dict):
        for key in ("physical_identity", "fields_sha256"):
            want = expected.get(key)
            if want and case.get(key) != want:
                return {"ok": False, "solver_called": False, "refusal": {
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


def _preview_draft(root, body, runs_root) -> dict:
    root_p = Path(root).resolve()
    try:
        draft = _normalize_draft(body.get("draft"), root_p, runs_root)
    except LibraryArgError as exc:
        raise exc
    except Exception as exc:  # noqa: BLE001 - ref decode refusal
        return {"ok": False, "solver_called": False, "refusal": {
            "code": "REFUSED_MISSING_SOURCE", "message": str(exc),
            "remedy": "reopen a saved speaker or use run + design"}}
    try:
        result = CA.preview_for_draft(
            root=root_p, draft=draft, point=body.get("point") or {},
            detail=str(body.get("detail") or "preview"), expected=body.get("expected"),
            runs_root=runs_root)
    except CA.AssemblyRefusal as exc:
        return {"ok": False, "refusal": exc.as_dict(), "solver_called": False}
    result = dict(result)
    result["revision"] = body.get("revision")
    result.setdefault("solver_called", False)
    result.setdefault("installed_pass_badge", False)
    if isinstance(result.get("draft"), dict):
        # Echo the caller's opaque clone ref in the display payload; server resolution uses
        # the contained path and never trusts a raw browser path.
        result["draft"] = dict(result["draft"], clone_ref=body.get("draft", {}).get("clone_ref"))
    return _shape_preview(result)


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
                "design_hash": rec.get("draft", {}).get("design_hash")
                or (rec.get("identity") or {}).get("design_hash"),
                "box": rec.get("draft", {}).get("box") or (rec.get("identity") or {}).get("box"),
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
    status, reason = "available", None
    try:
        root_p = Path(root).resolve()
        draft = _normalize_draft(rec.get("draft") or {}, root_p, runs_root)
        check = CA.preview_for_draft(
            root=root_p, draft=draft, point=rec.get("point") or {}, detail="preview",
            runs_root=runs_root)
        if not check.get("ok"):
            status = "stale"
            reason = (check.get("refusal") or {}).get("message") or "draft no longer resolves"
        else:
            current = check.get("identity") or {}
            saved = rec.get("identity") or {}
            for key in ("draft_digest", "scene_digest", "horn_file_sha256",
                        "cabinet_file_sha256"):
                if saved.get(key) and current.get(key) and saved.get(key) != current.get(key):
                    status, reason = "stale", f"{key} changed"
                    break
    except (LibraryArgError, OSError, ValueError, CA.AssemblyRefusal) as exc:
        status, reason = "stale", str(exc)
    return {"ok": True, "preview": {**rec, "status": status, "reason": reason}}


def installed_preview_save(root, body, runs_root=None) -> dict:
    if not isinstance(body, dict):
        raise LibraryArgError("a JSON object body is required")
    if not isinstance(body.get("draft"), dict) or not body.get("draft"):
        raise LibraryArgError("draft is required to save an approximate preview")
    root_p = Path(root).resolve()
    draft = _normalize_draft(body["draft"], root_p, runs_root)
    result = CA.preview_for_draft(
        root=root_p, draft=draft, point=body.get("point") or {}, detail="preview",
        expected=body.get("expected"), runs_root=runs_root)
    if not result.get("ok"):
        return _finite({**result, "solver_called": False})
    identity = result.get("identity") or {}
    point = body.get("point") or {}
    _finite(point)
    folder = _previews_dir(root_p, runs_root)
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
        "draft": dict(body["draft"]),             # opaque clone ref preserved
        "selection": result.get("selection"),
        "pose": result.get("pose"),
        "identity": identity,
        "point": _finite(point),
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
        root_p = Path(root).resolve()
        draft = _normalize_draft(body["draft"], root_p, runs_root)
        try:
            bundle = CA.preview_for_draft(
                root=root_p, draft=draft, point=body.get("point") or {}, detail="preview",
                runs_root=runs_root, include_fields=True)
            if not bundle.get("ok"):
                return _finite({**bundle, "solver_called": False})
            freq = bundle.get("frequency") if isinstance(bundle.get("frequency"), dict) else {}
            if not bool(freq.get("native_support_qualified", freq.get("all_native", False))):
                return {"ok": False, "solver_called": False, "refusal": {
                    "code": "REFUSED_NATIVE_SUPPORT",
                    "message": "approximate fit ranking is refused: preview frequency support is "
                               "interpolated/unqualified",
                    "remedy": "use native common frequencies; keep preview diagnostic-only"}}
            ctx = bundle.get("replay_context")
            if ctx is None:
                raise CA.AssemblyRefusal("REFUSED_METRIC_GRID",
                                         "no replay context for this preview grid",
                                         "use native supported frequencies")
            point = R.point_from_dict(body.get("point") or {})
            budget = max(10, min(int(body.get("budget") or 120), 500))
            fit = R.fit_search(ctx, point, budget=budget)
            identity = bundle.get("identity") or {}
            return _finite({
                "ok": True, "provider": "component_preview_fit",
                "policy_id": CA.ASSEMBLY_PREVIEW_POLICY_ID,
                "fidelity": CA.ASSEMBLY_PREVIEW_FIDELITY, "verified": False,
                "solver_called": False, "draft_digest": identity.get("draft_digest"),
                "scene_digest": identity.get("scene_digest"), "identity": identity,
                "fit": fit,
                "warnings": ["approximate preview fit candidate; not applied; research only"]})
        except (CA.AssemblyRefusal, R.ReplayRefusal, ValueError, TypeError) as exc:
            refusal = exc.as_dict() if hasattr(exc, "as_dict") else {
                "code": "REFUSED_FIT", "message": str(exc), "remedy": "check the point and grid"}
            return {"ok": False, "refusal": refusal, "solver_called": False}
    ref = str(body.get("ref") or "")
    if ref:
        case_dir, failed = _case_from_ref(Path(root), ref, runs_root)
        if failed is not None:
            return _finite({**failed, "solver_called": False})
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
        return {"ok": False, "solver_called": False, "refusal": {
            "code": "REFUSED_CONFLICTING_IDENTITY",
            "message": "send either ref (solved occurrence) or draft (new/edited assembly), not both",
            "remedy": "clear the verified-case ref or the draft source"}}
    if body.get("draft") is not None:
        return _preview_draft(Path(root).resolve(), body, runs_root)
    if ref:
        return _preview_case(root, body, runs_root)
    raise LibraryArgError("ref or draft is required for a component preview")
