"""Solved-speaker library, verified detail and named comparison saves (handoff §3, slice A).

Read-only page load: the library scan reads ``case.json`` metadata only — no NPZ is opened and
nothing is meshed.  A row is a *candidate*; only :func:`installed_detail` (via the existing
``data_installed.installed_case`` validator) may call a case verified.  References are opaque,
server-resolved (``ir1.<base64url of the repo-relative case path>``) and every resolution is
checked against the resolved allowed roots, so a junction at the root itself is honoured while
nested escapes, drive/UNC paths and traversal are refused.

Named comparisons live outside the solver artifacts, under ``<runs>/gui_installed/pairs/`` as
versioned JSON with atomic replace and revision checks.  A save binds each slot to the verified
physical identity + field hash it was checked against; a later load re-verifies and marks the
slot stale instead of silently rebinding it.
"""
from __future__ import annotations

import base64
import json
import math
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from . import data_installed as INS

__all__ = [
    "PAIR_SCHEMA", "REF_PREFIX", "LibraryArgError", "decode_ref", "encode_ref",
    "installed_detail", "installed_library", "installed_pair_get", "installed_pair_save",
    "installed_pairs", "resolve_ref", "scan_case_rows",
]

PAIR_SCHEMA = "hornlab-installed-comparison-v1"
REF_PREFIX = "ir1."
_MAX_SCAN = 5000
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


class LibraryArgError(ValueError):
    """Malformed library request (maps to HTTP 400, like ``data_installed.ArgError``)."""


def _finite(value):
    """JSON-safe finite float or ``None`` — never NaN/Inf into a payload."""
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _num_list(values, scale=1.0):
    if not isinstance(values, (list, tuple)):
        return None
    out = []
    for value in values:
        number = _finite(value)
        out.append(None if number is None else number * scale)
    return out


# --------------------------------------------------------------------------- roots / refs


def _allowed_bases(root: Path, runs_root: Path | None) -> list[Path]:
    """Resolved scan roots.  The root itself is resolved first (canonical Windows junction)."""
    candidates = [root / "system_runs", root / "speaker_cases"]
    if runs_root is not None:
        candidates.append(Path(runs_root) / "speaker_cases")
        candidates.append(Path(runs_root) / "gui_installed" / "cases")
    bases = []
    for candidate in candidates:
        resolved = candidate.resolve()
        if resolved not in bases:
            bases.append(resolved)
    return bases


def encode_ref(root: Path, case_dir: Path) -> str:
    rel = Path(case_dir).resolve().relative_to(Path(root).resolve()).as_posix()
    token = base64.urlsafe_b64encode(rel.encode("utf-8")).decode("ascii").rstrip("=")
    return f"{REF_PREFIX}{token}"


def decode_ref(root: Path, ref: str, runs_root: Path | None = None) -> Path:
    """Resolve an opaque ref to a case directory inside an allowed root, or raise."""
    if not isinstance(ref, str) or not ref.startswith(REF_PREFIX):
        raise LibraryArgError("ref must be a server-issued installed-speaker reference")
    token = ref[len(REF_PREFIX):]
    try:
        rel = base64.urlsafe_b64decode(token + "=" * (-len(token) % 4)).decode("utf-8")
    except (ValueError, UnicodeDecodeError) as exc:
        raise LibraryArgError("ref does not decode") from exc
    rel_path = Path(rel)
    if rel_path.is_absolute() or rel.startswith(("\\\\", "//")) or ":" in rel.split("/")[0]:
        raise LibraryArgError("ref escapes the library roots")
    if any(part in ("..", "") for part in rel_path.parts):
        raise LibraryArgError("ref escapes the library roots")
    root_resolved = Path(root).resolve()
    candidate = (root_resolved / rel_path).resolve()
    if candidate == root_resolved or root_resolved not in candidate.parents:
        raise LibraryArgError("ref escapes the library roots")
    if not any(candidate == base or base in candidate.parents
               for base in _allowed_bases(root_resolved, runs_root)):
        raise LibraryArgError("ref is outside the known installed-case roots")
    return candidate


def resolve_ref(root, ref: str, runs_root: Path | None = None) -> Path:
    return decode_ref(Path(root), ref, runs_root)


# --------------------------------------------------------------------------- scan


def _case_dirs_in(entry: Path) -> Path | None:
    nested = entry / "case"
    if (nested / "case.json").is_file():
        return nested
    if (entry / "case.json").is_file():
        return entry
    return None


def _iter_case_dirs(root: Path, runs_root: Path | None):
    """Yield (case_dir, root_label) over the bounded known layouts only.  No recursion."""
    seen: set[Path] = set()
    coverage = []
    system_runs = (root / "system_runs").resolve()
    campaigns = sorted(p for p in system_runs.iterdir() if p.is_dir()) if system_runs.is_dir() else []
    found = 0
    for campaign in campaigns:
        cases_dir = campaign / "cases"
        if not cases_dir.is_dir():
            continue
        for entry in sorted(cases_dir.iterdir()):
            if not entry.is_dir():
                continue
            case_dir = _case_dirs_in(entry)
            if case_dir is None:
                continue
            resolved = case_dir.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            found += 1
            if found > _MAX_SCAN:
                coverage.append({"root": "system_runs", "status": "truncated", "entries": found})
                return
            yield resolved, "system_runs"
    coverage.append({"root": "system_runs", "status": "ok" if system_runs.is_dir() else "missing",
                     "entries": found})
    for base, label in ((root / "speaker_cases", "speaker_cases"),
                        ((Path(runs_root) / "speaker_cases") if runs_root else None, "runs speaker_cases"),
                        ((Path(runs_root) / "gui_installed" / "cases") if runs_root else None,
                         "gui_installed cases")):
        if base is None:
            continue
        base_resolved = base.resolve()
        count = 0
        if base_resolved.is_dir():
            for identity in sorted(base_resolved.iterdir()):
                if not identity.is_dir():
                    continue
                for entry in sorted(identity.iterdir()):
                    if not entry.is_dir():
                        continue
                    case_dir = _case_dirs_in(entry)
                    if case_dir is None or case_dir.resolve() in seen:
                        continue
                    seen.add(case_dir.resolve())
                    count += 1
                    yield case_dir.resolve(), label
        coverage.append({"root": label, "status": "ok" if base_resolved.is_dir() else "missing",
                         "entries": count})


def _spacing_projection(record: dict) -> tuple[float | None, float | None]:
    """Axis spacing / forward projection in mm from stored witnesses only (never invented)."""
    spacing = projection = None
    cone = record.get("cone_center_m")
    pose = record.get("pose") if isinstance(record.get("pose"), dict) else {}
    translation = pose.get("translation_mm") if isinstance(pose, dict) else None
    if isinstance(translation, (list, tuple)) and len(translation) >= 2:
        axis_y = _finite(translation[1])
    else:
        # Legacy flush producer: no pose dict; horn_translation_m carries the placed axis.
        placed = record.get("horn_translation_m")
        axis_y = _finite(placed[1]) * 1e3 if isinstance(placed, (list, tuple)) and len(placed) >= 2 else None
    if isinstance(cone, (list, tuple)) and len(cone) >= 2:
        cone_y = _finite(cone[1])
        if cone_y is not None and axis_y is not None:
            spacing = axis_y - cone_y * 1e3
    manifest = record.get("physical_inputs") if isinstance(record.get("physical_inputs"), dict) else {}
    placement = manifest.get("placement") if isinstance(manifest, dict) else None
    verified = placement.get("verified_pose") if isinstance(placement, dict) else None
    if isinstance(verified, dict):
        horn_bbox = verified.get("horn_bbox_m")
        cabinet_bbox = verified.get("cabinet_bbox_mm")
        if isinstance(horn_bbox, (list, tuple)) and len(horn_bbox) == 2 \
                and isinstance(cabinet_bbox, (list, tuple)) and len(cabinet_bbox) >= 6:
            horn_max_z = _finite(horn_bbox[1][2] if isinstance(horn_bbox[1], (list, tuple)) else None)
            baffle_z = _finite(cabinet_bbox[5])
            if horn_max_z is not None and baffle_z is not None:
                projection = horn_max_z * 1e3 - baffle_z
    if projection is None:
        offset = record.get("pose_offset_mm")
        if isinstance(offset, (list, tuple)) and len(offset) >= 3:
            projection = _finite(offset[2])
    return spacing, projection


def _row_for(root: Path, case_dir: Path, source_root: str) -> dict:
    ref = encode_ref(root, case_dir)
    row = {
        "ref": ref, "label": case_dir.parent.name if case_dir.name == "case" else case_dir.name,
        "horn_design": None, "horn_family": None, "driver_label": None,
        "driver_diameter_mm": None, "box": None,
        "cabinet_mm": None, "model": None, "grid_id": None,
        "spacing_mm": None, "projection_mm": None, "pose_offset_mm": None,
        "date": None, "result_state": "needs_attention", "discovery_status": "metadata",
        "physical_identity": None, "fields_sha256": None, "n_frequencies": None,
        "score_present": False, "quadrants": None, "source_kind": source_root,
        "attention_reason": None,
    }
    case_json = case_dir / "case.json"
    try:
        mtime = case_json.stat().st_mtime
        row["date"] = datetime.fromtimestamp(mtime, tz=timezone.utc).isoformat()
    except OSError:
        pass
    try:
        record = json.loads(case_json.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        row["attention_reason"] = f"case.json unreadable: {exc}"
        return row
    if not isinstance(record, dict):
        row["attention_reason"] = "case.json is not an object"
        return row
    row["horn_design"] = record.get("design_hash")
    # Search runs name the folder, not the record: show "wrap051 · speaker_v1 <hash>" so the name is searchable.
    title = record.get("title")
    if title and str(title).startswith("speaker_v1"):
        row["label"] = f"{row['label'].removeprefix('sloop_')} · {title}"
    else:
        row["label"] = title or row["label"]
    row["box"] = record.get("box")
    row["model"] = record.get("model") or ("half" if record.get("half") else "full")
    row["grid_id"] = record.get("grid_id")
    row["physical_identity"] = record.get("physical_identity") \
        if isinstance(record.get("physical_identity"), str) else None
    row["fields_sha256"] = record.get("fields_sha256") \
        if isinstance(record.get("fields_sha256"), str) else None
    row["n_frequencies"] = record.get("n_frequencies")
    row["quadrants"] = record.get("quadrants")
    row["score_present"] = bool((case_dir / "score.json").is_file())
    params = record.get("box_parameters") if isinstance(record.get("box_parameters"), dict) else {}
    if params:
        dims = [_finite(params.get(k)) for k in ("width_m", "height_m", "depth_m")]
        if all(v is not None for v in dims):
            row["cabinet_mm"] = [round(v * 1e3, 3) for v in dims]
        diameter = _finite(params.get("driver_diameter_m"))
        row["driver_diameter_mm"] = round(diameter * 1e3, 3) if diameter is not None else None
    box = row["box"] or ""
    row["driver_label"] = f"{box.split('_')[0]} woofer" if box else None
    spacing, projection = _spacing_projection(record)
    row["spacing_mm"], row["projection_mm"] = spacing, projection
    offset = record.get("pose_offset_mm")
    row["pose_offset_mm"] = _num_list(offset) if isinstance(offset, (list, tuple)) else None
    manifest = record.get("physical_inputs")
    design = manifest.get("design") if isinstance(manifest, dict) else None
    if isinstance(design, dict):
        row["horn_family"] = design.get("family")
    if not isinstance(manifest, dict) or not row["physical_identity"]:
        row["attention_reason"] = "pre-manifest / historical record — not a verified session case"
    elif record.get("status") == "solved" and (case_dir / "fields.npz").is_file():
        row["result_state"] = "solved"
    elif (case_dir / "mesh.msh").is_file():
        row["result_state"] = "build_only"
        row["attention_reason"] = "mesh present but no solved fields in this record"
    else:
        row["attention_reason"] = "no mesh or fields found beside case.json"
    return row


def scan_case_rows(root, runs_root=None) -> tuple[list[dict], list[dict]]:
    root_path = Path(root).resolve()
    runs_path = Path(runs_root).resolve() if runs_root else None
    rows, coverage = [], []
    # _iter_case_dirs records its own coverage through a side list on the generator frame; here we
    # simply report the roots we scanned (missing roots are visible, never silently complete).
    for case_dir, label in _iter_case_dirs(root_path, runs_path):
        rows.append(_row_for(root_path, case_dir, label))
    for base, label in ((root_path / "system_runs", "system_runs"),
                        (root_path / "speaker_cases", "speaker_cases"),
                        ((runs_path / "speaker_cases") if runs_path else None, "runs speaker_cases"),
                        ((runs_path / "gui_installed" / "cases") if runs_path else None, "gui_installed cases")):
        if base is None:
            continue
        coverage.append({"root": label, "present": base.is_dir(),
                         "entries": sum(1 for r in rows if r["source_kind"] == label)})
    # Ranking for the picker: verified-looking first (solved, then build-only, then anything
    # needing attention), newest first inside each group — a flat date sort interleaved
    # build-only duplicates among solved results and read as noise.
    _rank = {"solved": 0, "build_only": 1, "needs_attention": 2}
    rows.sort(key=lambda r: (r["date"] or "", r["ref"]), reverse=True)
    rows.sort(key=lambda r: _rank.get(r["result_state"], 3))
    return rows, coverage


def _one(q, name: str, default: str = "") -> str:
    values = q.get(name) or [default]
    return str(values[0])


def installed_library(root, q, runs_root=None) -> dict:
    """GET installed-library: metadata rows + filters + cursor.  No NPZ open, no mesh, no solve."""
    rows, coverage = scan_case_rows(root, runs_root)
    query = _one(q, "q").lower()
    state = _one(q, "state", "all")
    box_filter = _one(q, "box")
    grid_filter = _one(q, "grid")
    horn_filter = _one(q, "horn").lower()
    driver_filter = _one(q, "driver").lower()
    spacing_raw = _one(q, "spacing")

    def keep(row: dict) -> bool:
        if state != "all" and row["result_state"] != state:
            return False
        if box_filter and row["box"] != box_filter:
            return False
        if grid_filter and row["grid_id"] != grid_filter:
            return False
        if horn_filter and horn_filter not in str(row["horn_design"] or "").lower() \
                and horn_filter not in str(row["label"] or "").lower():
            return False
        if driver_filter and driver_filter not in str(row["driver_label"] or "").lower():
            return False
        if spacing_raw:
            try:
                spacing = float(spacing_raw)
            except ValueError:
                raise LibraryArgError(f"spacing must be a number, got {spacing_raw!r}") from None
            if row["spacing_mm"] is None or abs(row["spacing_mm"] - spacing) > 0.51:
                return False
        if query:
            haystack = " ".join(str(row[k] or "") for k in
                                ("label", "horn_design", "box", "grid_id", "physical_identity"))
            if query not in haystack.lower():
                return False
        return True

    filtered = [r for r in rows if keep(r)]
    try:
        limit = max(1, min(200, int(_one(q, "limit", "25") or "25")))
    except ValueError:
        raise LibraryArgError("limit must be an integer") from None
    cursor_raw = _one(q, "cursor")
    try:
        offset = int(cursor_raw) if cursor_raw else 0
    except ValueError:
        raise LibraryArgError("cursor must be an integer offset") from None
    if offset < 0 or offset > len(filtered):
        raise LibraryArgError("cursor is out of range")
    page = filtered[offset:offset + limit]
    next_offset = offset + limit
    return {
        "ok": True, "rows": page, "count": len(filtered),
        "next_cursor": str(next_offset) if next_offset < len(filtered) else None,
        "scan": {"coverage": coverage, "complete": all(c["present"] for c in coverage),
                 "note": "metadata only — open a row to verify its field bytes before any acoustic use"},
    }


# --------------------------------------------------------------------------- detail


def _verified_detail(root: Path, case_dir: Path) -> dict:
    """Delegate to the existing validator; returns its payload (typed refusal preserved)."""
    return INS.installed_case(root, {"dir": [str(case_dir)]})


def installed_detail(root, q, runs_root=None) -> dict:
    """GET installed-detail: server validation + witnesses/assumptions/capabilities.  Read-only."""
    ref = _one(q, "ref")
    if not ref:
        # Compatibility: old links may still carry a repo-relative case=/dir= path.
        legacy = _one(q, "case") or _one(q, "dir")
        if not legacy:
            raise LibraryArgError("ref is required (open a row from Open solved speakers)")
        base = INS.installed_case(root, {"dir": [legacy]})
        if not base.get("ok"):
            return base
        case_dir = Path(base["case"]["case_dir"])
    else:
        case_dir = decode_ref(Path(root), ref, runs_root)
        base = _verified_detail(Path(root), case_dir)
        if not base.get("ok"):
            return base
    record = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    manifest = record.get("physical_inputs") or {}
    numerical = manifest.get("numerical") if isinstance(manifest, dict) else {}
    source = manifest.get("source") if isinstance(manifest, dict) else {}
    placement = manifest.get("placement") if isinstance(manifest, dict) else {}
    verified_pose = placement.get("verified_pose") if isinstance(placement, dict) else {}
    spacing, projection = _spacing_projection(record)
    cabinet_reading = None
    if isinstance(verified_pose, dict) and verified_pose.get("clearance") is not None:
        from hornlab_search.system import installed_session as S

        cabinet_reading = S.clearance_reading(
            {"achieved_clearance_mm": verified_pose.get("achieved_clearance_mm"),
             "clearance": verified_pose.get("clearance")})
    try:
        from hornlab_search.system import installed_replay as R

        dsp = {"available": True, "ranges": R.dsp_ranges(), "default_point": R.default_point()}
    except Exception as exc:  # B lands after A; never fabricate ranges.
        dsp = {"available": False, "reason": f"DSP replay ranges unavailable: {exc}"}
    case = base["case"]
    return {
        "ok": True,
        "ref": encode_ref(Path(root), case_dir),
        "case": case,
        "label": record.get("title") or case_dir.name,
        "basis": {
            "grid_id": record.get("grid_id"),
            "n_frequencies": record.get("n_frequencies"),
            "frequencies_hz": numerical.get("frequencies_hz") if isinstance(numerical, dict) else None,
            "n_angles": case.get("n_angles"),
            "distance_m": _finite(record.get("distance_m")),
        },
        "axes": {
            "convention": "right = +x, up = +y, forward toward listener = +z (mm)",
            "cone_center_mm": _num_list(record.get("cone_center_m"), 1e3),
            "frame_origin_mm": _num_list(record.get("frame_origin_m"), 1e3),
            "horn_translation_mm": _num_list((record.get("pose") or {}).get("translation_mm")
                                             if isinstance(record.get("pose"), dict) else None),
            "spacing_mm": spacing, "projection_mm": projection,
        },
        "placement": {
            "pose_offset_mm": _num_list(record.get("pose_offset_mm")),
            "pose_source": record.get("pose_source"),
            "profile": placement.get("profile") if isinstance(placement, dict) else None,
            "clearance_status": record.get("pose_clearance_status"),
            "verified_clearance_mm": _finite(verified_pose.get("achieved_clearance_mm"))
            if isinstance(verified_pose, dict) else None,
            "clearance_reading": cabinet_reading,
            "cabinet_bbox_mm": verified_pose.get("cabinet_bbox_mm") if isinstance(verified_pose, dict) else None,
        },
        "model_assumptions": {
            "source_drive": source.get("drive") if isinstance(source, dict) else None,
            "source_motion": source.get("source_motion") if isinstance(source, dict) else None,
            "quadrants": record.get("quadrants"),
            "symmetry_plane": record.get("symmetry_plane"),
            "model": case.get("model"),
        },
        "capabilities": {
            "replay": True, "geometry": (case_dir / "mesh.msh").is_file(),
            "score_present": bool(case.get("score_present")),
            "claim": "CONDITIONAL_INSTALLED_COMPARISON: prescribed ideal drive, stored BEM fields, "
                     "report-only crossover alignment. No hardware delay or product claim.",
        },
        "dsp": dsp,
        "provenance": {
            "leader_run": record.get("leader_run"),
            "design_hash": record.get("design_hash"),
            "box": record.get("box"),
            "case_dir_label": case_dir.resolve().relative_to(Path(root).resolve()).as_posix()
            if case_dir.resolve().is_relative_to(Path(root).resolve()) else None,
        },
    }


# --------------------------------------------------------------------------- named pairs


def _pairs_dir(root: Path, runs_root) -> Path:
    runs = Path(runs_root).resolve() if runs_root else (Path(root) / "runs").resolve()
    return runs / "gui_installed" / "pairs"


def _check_finite(value, path: str = "point") -> None:
    if isinstance(value, float):
        if not math.isfinite(value):
            raise LibraryArgError(f"{path} must be finite")
    elif isinstance(value, dict):
        for key, item in value.items():
            _check_finite(item, f"{path}.{key}")
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            _check_finite(item, f"{path}[{index}]")


def _slot_status(root: Path, runs_root, slot: dict) -> dict:
    """Re-verify one saved slot; stale/missing is reported, never silently rebound."""
    ref = slot.get("ref")
    if not isinstance(ref, str) or not ref:
        return {"status": "missing", "reason": "slot has no case reference"}
    try:
        case_dir = decode_ref(root, ref, runs_root)
    except LibraryArgError as exc:
        return {"status": "missing", "reason": str(exc)}
    base = _verified_detail(root, case_dir)
    if not base.get("ok"):
        refusal = base.get("refusal") or {}
        return {"status": "missing", "reason": refusal.get("message") or "case no longer verifies"}
    case = base["case"]
    expected = slot.get("expected") if isinstance(slot.get("expected"), dict) else {}
    for key in ("physical_identity", "fields_sha256"):
        want = expected.get(key)
        if want and case.get(key) != want:
            return {"status": "stale",
                    "reason": f"{key} changed ({str(want)[:12]}… → {str(case.get(key))[:12]}…); "
                              "explicitly rebind to save this pairing again"}
    return {"status": "available", "case": case}


def _load_record(path: Path) -> dict:
    record = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(record, dict) or record.get("kind") != PAIR_SCHEMA:
        raise LibraryArgError("not an installed-comparison record")
    return record


def installed_pairs(root, q, runs_root=None) -> dict:
    """GET installed-pairs: list saved comparisons (A-only allowed).  Read-only."""
    folder = _pairs_dir(Path(root), runs_root)
    rows = []
    if folder.is_dir():
        for path in sorted(folder.glob("*.json")):
            try:
                record = _load_record(path)
            except (OSError, ValueError, LibraryArgError):
                continue
            rows.append({
                "id": record.get("id"), "title": record.get("title"),
                "revision": record.get("revision"), "updated_at": record.get("updated_at"),
                "relationship": record.get("relationship"),
                "slots": {name: {"ref": slot.get("ref")} for name, slot in
                          (record.get("slots") or {}).items() if isinstance(slot, dict)},
            })
    rows.sort(key=lambda r: (r.get("updated_at") or ""), reverse=True)
    return {"ok": True, "pairs": rows, "folder_present": folder.is_dir()}


def installed_pair_get(root, q, runs_root=None) -> dict:
    """GET installed-pair?id=: one saved comparison with per-slot verification status."""
    pair_id = _one(q, "id")
    if not pair_id or not _ID_RE.fullmatch(pair_id):
        raise LibraryArgError("id is required and must be a saved-comparison id")
    path = _pairs_dir(Path(root), runs_root) / f"{pair_id}.json"
    if not path.is_file():
        return {"ok": False, "refusal": {"code": "REFUSED_DESIGN",
                                         "message": f"no saved comparison {pair_id!r}",
                                         "remedy": "save the current comparison first"}}
    record = _load_record(path)
    root_path = Path(root).resolve()
    slots = {}
    for name, slot in (record.get("slots") or {}).items():
        if not isinstance(slot, dict):
            continue
        status = _slot_status(root_path, runs_root, slot)
        slots[name] = {**slot, "status": status["status"], "reason": status.get("reason")}
    return {"ok": True, "pair": {**record, "slots": slots}}


def installed_pair_save(root, body, runs_root=None) -> dict:
    """POST installed-pairs/save: explicit named save with identity + revision checks."""
    if not isinstance(body, dict):
        raise LibraryArgError("a JSON object body is required")
    root_path = Path(root).resolve()
    slots_in = body.get("slots")
    if not isinstance(slots_in, dict) or "A" not in slots_in:
        raise LibraryArgError("slots.A is required (an A-only comparison is allowed)")
    slots: dict = {}
    for name in ("A", "B"):
        slot = slots_in.get(name)
        if slot is None:
            continue
        if not isinstance(slot, dict) or not isinstance(slot.get("ref"), str):
            raise LibraryArgError(f"slots.{name}.ref (a server-issued reference) is required")
        point = slot.get("point") or {}
        _check_finite(point, f"slots.{name}.point")
        case_dir = resolve_ref(root_path, slot["ref"], runs_root)
        status = _slot_status(root_path, runs_root, slot)
        if status["status"] != "available":
            return {"ok": False, "refusal": {"code": "REFUSED_STALE",
                                             "message": f"slot {name}: {status.get('reason')}",
                                             "remedy": "reopen the case and save its current identity"}}
        case = status["case"]
        slots[name] = {
            "ref": slot["ref"],
            "expected": {"physical_identity": case.get("physical_identity"),
                         "fields_sha256": case.get("fields_sha256")},
            "point": point,
        }
    folder = _pairs_dir(root_path, runs_root)
    pair_id = body.get("id") or uuid.uuid4().hex[:16]
    if not isinstance(pair_id, str) or not _ID_RE.fullmatch(pair_id):
        raise LibraryArgError("id must match ^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
    target = folder / f"{pair_id}.json"
    revision = 1
    if target.is_file():
        existing = _load_record(target)
        if body.get("revision") != existing.get("revision"):
            return {"ok": False, "refusal": {
                "code": "REFUSED_STALE",
                "message": "this comparison was saved again elsewhere (revision moved)",
                "remedy": "reload it, then save as a new revision"}}
        revision = int(existing.get("revision") or 0) + 1
    now = datetime.now(timezone.utc).isoformat()
    record = {
        "kind": PAIR_SCHEMA, "id": pair_id,
        "title": str(body.get("title") or "Untitled comparison")[:200],
        "revision": revision, "created_at": now, "updated_at": now,
        "slots": slots,
        "relationship": str(body.get("relationship") or "side_by_side")[:80],
        "view": body.get("view") if isinstance(body.get("view"), dict) else {},
    }
    folder.mkdir(parents=True, exist_ok=True)
    tmp = folder / f".{pair_id}.{uuid.uuid4().hex}.tmp"
    tmp.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, target)
    return {"ok": True, "pair": {"id": pair_id, "revision": revision, "title": record["title"],
                                  "slots": {k: {"ref": v["ref"]} for k, v in slots.items()}}}
