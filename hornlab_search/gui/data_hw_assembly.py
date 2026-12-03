"""Store-scoped assembly walk: poses, stage-plan packets and per-case workflow steps (read-only).

Three questions the GUI may not answer by guessing:

* **Which resolved placements exist?**  ``hw_poses`` lists the ``AssemblyPose`` JSON that
  ``tools/system/pose.py`` and the stage-plan builder already wrote inside the store, together with
  each allow-listed mesh's sha256, so the stage dialog can offer only a pose that was resolved
  against the mesh actually being staged.  A pose resolved on another mesh is reported as unusable
  instead of being silently re-used.
* **Which candidate is this?**  ``hw_stage_plans`` reads ``system.stage_plan_v1`` packets and reports
  the candidate/screen/driver/mesh/pose identity they carry, whether their mesh is inside the GUI
  allow-list, and which staged case (if any) the packet actually produced.  The join is exact
  (pose geometry id + driver diameter + port area + horn mesh sha256); no newest-mesh fallback.
* **How far did this case get?**  ``hw_case_steps`` derives the workflow ladder
  (saved → screened → plan resolved → staged → validated → solved → calibrated → crossover study)
  from the case's own manifest, run manifest, calibration catalog and study reports.  A step that
  has no evidence is ``not_recorded`` with the reason, never a green badge.

Nothing here stages, solves or writes.  ``data_hw_stage`` remains the only stage-argv authority and
``data_hw_calibration`` the only calibration authority.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from . import data_hw as HW

#: Bounded folders, relative to the **store root** (``system_runs``), that may hold pose JSON.
#: ``data_hw_stage._resolve_pose_file`` accepts any JSON inside the store; this list is the GUI's
#: narrower menu so a user is not handed a file list of the whole tree.
POSE_GLOBS: tuple[str, ...] = (
    "stage_poses/*.json",
    "poses_*/*.json",
    "stage_plans_*/poses/*.json",
    "stage_plans_*/*.json",
)

#: Bounded folders (store root) that may hold ``system.stage_plan_v1`` packets.
PLAN_GLOBS: tuple[str, ...] = (
    "stage_plans_*/*.json",
    "plans_*/*.json",
    "system/plans_*/*.json",
)

#: Bounded folders (store root) that may hold a ``system.crossover_study_v1`` report.
STUDY_GLOBS: tuple[str, ...] = (
    "system/crossover_study_*/crossover_study_*.json",
    "studies_*/*.json",
)

MAX_JSON_BYTES = 1 << 20
#: A stored crossover-study report is 3-4 MB (465 DSP points plus the markdown body), so the study
#: folders get their own ceiling.  Parsed reports are cached by (mtime, size) below: a case page and
#: the study browser must not re-parse the same 4 MB five times.
STUDY_MAX_BYTES = 64 << 20
STUDY_CACHE_LIMIT = 2
_STUDY_CACHE: dict[str, tuple[tuple[int, int], dict[str, Any]]] = {}
# Derived summary rows are tiny, so they get their own cache. Keeping the full report cache at 2
# protected memory but made every page re-parse all eight 3-4 MB reports (the cache thrashed inside
# one loop); the derived row is what callers actually need.
_STUDY_ROW_CACHE: dict[str, tuple[tuple[int, int], dict[str, Any] | None]] = {}
_STUDY_ROW_LIMIT = 256
POSE_KIND = "horn_cabinet_pose_v1"
PLAN_KIND = "system.stage_plan_v1"

NOTES: tuple[str, ...] = (
    "poses and plans are read only from the bounded folders below; every path stays inside the "
    "system store",
    "a pose is offered for a mesh only when its recorded horn_mesh_sha256 equals that mesh's "
    "sha256 — a pose resolved on another mesh is reported, not re-used",
    "a packet is 'stageable' only when its mesh is inside the GUI allow-list and its source group "
    "is one of that mesh's own groups; the stage dialog still re-validates every value",
)


class AssemblyError(ValueError):
    """An assembly request that cannot be answered from the store."""


# --------------------------------------------------------------------------- file helpers


def _store_root(store: str | Path) -> Path:
    return Path(store).resolve()


def _iter_json(store: str | Path, globs: tuple[str, ...],
               max_bytes: int = MAX_JSON_BYTES) -> list[Path]:
    root = _store_root(store)
    seen: set[Path] = set()
    out: list[Path] = []
    for pattern in globs:
        rel = Path(pattern)
        if rel.is_absolute() or ".." in rel.parts:
            continue
        for path in sorted(root.glob(pattern)):
            try:
                resolved = path.resolve()
            except OSError:
                continue
            if resolved in seen or not resolved.is_file() or root not in resolved.parents:
                continue
            try:
                if resolved.stat().st_size > max_bytes:
                    continue
            except OSError:
                continue
            seen.add(resolved)
            out.append(resolved)
    return out


def cached_study_json(path: Path) -> dict[str, Any] | None:
    """A parsed ``system.crossover_study_v1`` report, cached by ``(mtime_ns, size)``.

    Study reports are 3-4 MB and several pages need them; re-parsing one per request would make a
    case page take seconds.  The cache is bounded to :data:`STUDY_CACHE_LIMIT` reports and keyed by
    the file stamp, so an edited or regenerated report is picked up immediately.
    """
    try:
        stat = path.stat()
    except OSError:
        return None
    key = str(path)
    stamp = (stat.st_mtime_ns, stat.st_size)
    hit = _STUDY_CACHE.get(key)
    if hit is not None and hit[0] == stamp:
        return hit[1]
    data = _read_json(path)
    if not isinstance(data, Mapping):
        return None
    parsed = dict(data)
    if len(_STUDY_CACHE) >= STUDY_CACHE_LIMIT:
        _STUDY_CACHE.pop(next(iter(_STUDY_CACHE)))
    _STUDY_CACHE[key] = (stamp, parsed)
    return parsed


def _rel(store: str | Path, path: Path) -> str:
    try:
        return path.relative_to(_store_root(store)).as_posix()
    except ValueError:  # pragma: no cover - _iter_json guarantees containment
        return path.name


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _sha256(path: Path) -> str | None:
    try:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(1 << 20), b""):
                digest.update(block)
        return digest.hexdigest()
    except OSError:
        return None


# --------------------------------------------------------------------------- poses


def _pose_entry(store: str | Path, path: Path, data: Mapping[str, Any]) -> dict[str, Any]:
    from . import data_hw_stage as HWS

    detail = data.get("detail") if isinstance(data.get("detail"), Mapping) else {}
    frame = detail.get("driver_frame") if isinstance(detail, Mapping) else None
    clearance = data.get("clearance") if isinstance(data.get("clearance"), Mapping) else {}
    geometry_id = data.get("geometry_id")
    mesh_sha = data.get("horn_mesh_sha256")
    status = clearance.get("status") if isinstance(clearance, Mapping) else None
    # `clearance_mm` in a stored pose is the REQUIRED minimum gap (the R16 3 mm floor), not the gap
    # the pose achieved. The achieved value is `clearance.min_distance_m` — a Lane C audit trap.
    floor_mm = data.get("clearance_mm")
    try:
        achieved_mm = (float(clearance["min_distance_m"]) * 1000.0
                       if isinstance(clearance, Mapping) and clearance.get("min_distance_m") is not None
                       else None)
    except (TypeError, ValueError):
        achieved_mm = None
    # Mirror `data_hw_stage._validate_pose_payload` exactly, so a pose is offered only when the
    # stage would accept it.  A file's own `legal` flag is a record of the computation at the time
    # it was written; the stage re-checks it, and so does this list.
    problems: list[str] = []
    if data.get("kind") != POSE_KIND:
        problems.append(f"kind is {data.get('kind')!r}, not {POSE_KIND!r}")
    if not isinstance(geometry_id, str) or not HWS._POSE_HEX16.fullmatch(geometry_id):
        problems.append("geometry_id is not a 16-hex AssemblyPose identity (a hand-written pose)")
    if data.get("legal") is not True:
        problems.append("the pose is recorded as illegal")
    if status != "PASS":
        problems.append(f"recorded clearance status is {status!r}, not 'PASS'")
    if not isinstance(mesh_sha, str) or not HWS._POSE_HEX64.fullmatch(mesh_sha):
        problems.append("horn_mesh_sha256 is not a 64-hex SHA-256")
    return {
        "rel": _rel(store, path),
        "geometry_id": geometry_id,
        "layout": data.get("layout"),
        "legal": bool(data.get("legal")),
        "ok": bool(data.get("ok")),
        "support": data.get("support"),
        "translation_mm": data.get("translation_mm"),
        "clearance_mm": achieved_mm if achieved_mm is not None else floor_mm,
        "clearance_floor_mm": floor_mm,
        "clearance_achieved_mm": achieved_mm,
        "clearance_status": status,
        "aabb_gap_m": clearance.get("aabb_gap_m") if isinstance(clearance, Mapping) else None,
        "cabinet_dims_mm": data.get("cabinet_dims_mm"),
        "cabinet_sha256": data.get("cabinet_sha256"),
        "horn_mesh_sha256": mesh_sha,
        "horn_design_hash": data.get("horn_design_hash"),
        "driver_frame": dict(frame) if isinstance(frame, Mapping) else None,
        "recorded_mesh_path": data.get("horn_mesh_path"),
        "rejected_reasons": problems,
    }


def hw_poses(root: str | Path, store: str | Path) -> dict[str, Any]:
    """Resolved placements on disk plus the allow-listed meshes they can legally be used with."""
    from . import data_hw_stage as HWS

    root_path = Path(root)
    meshes: list[dict[str, Any]] = []
    notes: list[str] = list(NOTES)
    try:
        options = HWS.stage_options(root_path, store)
    except Exception as exc:  # noqa: BLE001 - an unreadable allow-list is reported, not hidden
        options = {}
        notes.append(f"stage options unavailable: {type(exc).__name__}: {exc}")
    for mesh in options.get("horn_meshes") or []:
        rel = str(mesh.get("rel") or "")
        path = (Path(store) / rel).resolve()
        meshes.append({
            "rel": rel,
            "dir": mesh.get("dir"),
            "groups": list(mesh.get("groups") or []),
            "triangles": mesh.get("triangles"),
            "sha256": _sha256(path) if path.is_file() else None,
        })

    poses: list[dict[str, Any]] = []
    skipped: list[str] = []
    seen: set[str] = set()
    for path in _iter_json(store, POSE_GLOBS):
        data = _read_json(path)
        if not isinstance(data, Mapping) or data.get("kind") != POSE_KIND:
            continue
        entry = _pose_entry(store, path, data)
        key = f"{entry.get('geometry_id')}|{entry.get('horn_mesh_sha256')}|{entry.get('layout')}"
        if key in seen:
            continue
        seen.add(key)
        usable = []
        for mesh in meshes:
            if mesh["sha256"] and entry["horn_mesh_sha256"] == mesh["sha256"]:
                usable.append(mesh["rel"])
        entry["usable_for_meshes"] = usable
        entry["usable"] = bool(usable) and not entry["rejected_reasons"]
        if entry["rejected_reasons"]:
            skipped.append(f"{entry['rel']}: " + "; ".join(entry["rejected_reasons"]))
        elif not usable:
            skipped.append(
                f"{entry['rel']}: resolved against mesh "
                f"{str(entry['horn_mesh_sha256'])[:12]}…, which is not an allow-listed stage mesh")
        poses.append(entry)

    poses.sort(key=lambda p: (not p["usable"], str(p.get("geometry_id") or "")))
    return {
        "store": _store_root(store).name,
        "meshes": meshes,
        "poses": poses,
        "usable_count": sum(1 for p in poses if p["usable"]),
        "skipped": skipped,
        "searched_globs": list(POSE_GLOBS),
        "notes": notes + [f"poses are read from {', '.join(POSE_GLOBS)}"],
    }


# --------------------------------------------------------------------------- stage plans


def _spec_from_manifest(manifest: Mapping[str, Any]) -> dict[str, Any]:
    payload = manifest.get("payload") if isinstance(manifest.get("payload"), Mapping) else {}
    spec = payload.get("spec")
    if isinstance(spec, str):
        try:
            spec = json.loads(spec)
        except ValueError:
            spec = None
    return dict(spec) if isinstance(spec, Mapping) else {}


def _case_index(store: str | Path) -> dict[str, dict[str, Any]]:
    """Case key -> the identity facts a packet can be joined on, from each case's own manifest."""
    base = HW.store_dir(Path(store))
    out: dict[str, dict[str, Any]] = {}
    if not base.is_dir():
        return out
    for exp in sorted(p for p in base.iterdir() if p.is_dir()):
        for case in sorted(p for p in exp.iterdir() if p.is_dir()):
            # The *stage* manifest (case/manifest.json) carries payload.spec; the run manifest under
            # case/run/ is the solve record and has no spec.  Reading the wrong one silently loses
            # the pose and driver identity, so the stage manifest wins and the run one is only a
            # fallback for a case that has no stage manifest.
            path = case / "manifest.json"
            manifest = _read_json(path) if path.is_file() else None
            if not isinstance(manifest, Mapping):
                manifest = HW._run_manifest(case)
            if not isinstance(manifest, Mapping):
                continue
            spec = _spec_from_manifest(manifest)
            pose = spec.get("pose") if isinstance(spec.get("pose"), Mapping) else {}
            horn = spec.get("horn") if isinstance(spec.get("horn"), Mapping) else {}
            overrides = spec.get("overrides") if isinstance(spec.get("overrides"), Mapping) else {}
            out[f"{exp.name}/{case.name}"] = {
                "key": f"{exp.name}/{case.name}",
                "pose_geometry_id": pose.get("geometry_id"),
                "pose_legal": pose.get("legal"),
                "translation_mm": pose.get("translation_mm") or horn.get("translation_mm"),
                "layout": pose.get("layout"),
                "support": pose.get("support"),
                "driver_diameter_m": overrides.get("driver_diameter_m"),
                "port_area_m2": overrides.get("port_area_m2"),
                "source_group": horn.get("source_group"),
                "mesh_path": horn.get("mesh_path"),
            }
    return out


def _plan_entry(root: str | Path, store: str | Path, path: Path, data: Mapping[str, Any],
                cases: Mapping[str, Mapping[str, Any]],
                mesh_shas: Mapping[str, str], mesh_groups: Mapping[str, list[str]]) -> dict[str, Any]:
    pose = data.get("pose") if isinstance(data.get("pose"), Mapping) else {}
    driver = data.get("driver") if isinstance(data.get("driver"), Mapping) else {}
    cabinet = data.get("cabinet") if isinstance(data.get("cabinet"), Mapping) else {}
    overrides = data.get("cabinet_overrides") if isinstance(data.get("cabinet_overrides"), Mapping) else {}
    validation = data.get("bl_validation") if isinstance(data.get("bl_validation"), Mapping) else {}
    mesh_sha = str(data.get("horn_mesh_sha256") or "")

    mesh_rel = next((rel for rel, sha in mesh_shas.items() if sha and sha == mesh_sha), None)
    groups = list(mesh_groups.get(mesh_rel) or []) if mesh_rel else []
    group = data.get("source_group")
    stageable = bool(mesh_rel) and bool(group) and group in groups

    plan_case = None
    for entry in cases.values():
        if (entry.get("pose_geometry_id") and entry.get("pose_geometry_id") == pose.get("geometry_id")
                and _same(entry.get("driver_diameter_m"), overrides.get("driver_diameter_m"))
                and _same(entry.get("port_area_m2"), overrides.get("port_area_m2"))):
            plan_case = entry["key"]
            break

    blockers: list[str] = []
    if not mesh_rel:
        blockers.append(
            "the packet's horn mesh is not inside the GUI allow-list "
            "(<store>/system/ref_case/horn_full/*/mesh.msh); it can be staged from the CLI only")
    elif not groups:
        blockers.append("the allow-listed mesh's physical groups could not be read")
    elif group not in groups:
        blockers.append(f"source group {group!r} is not one of the mesh's groups {groups}")
    if data.get("pose_geometry_id") and pose.get("geometry_id") \
            and data["pose_geometry_id"] != pose["geometry_id"]:
        blockers.append(
            "pose_geometry_id disagrees with pose.geometry_id; the stage would refuse it")

    return {
        "file": _rel(store, path),
        "kind": data.get("kind"),
        "plan_id": data.get("plan_id"),
        "candidate_id": data.get("candidate_id"),
        "asset_id": data.get("asset_id"),
        "spec_id": data.get("spec_id"),
        "horn_design_hash": data.get("horn_design_hash"),
        "horn_physical_solve_id": data.get("horn_physical_solve_id"),
        "horn_mesh_sha256": data.get("horn_mesh_sha256"),
        "horn_mesh_path": data.get("horn_mesh_path"),
        "full_domain_mesh_path": data.get("full_domain_mesh_path"),
        "full_domain_group": data.get("full_domain_group"),
        "source_group": group,
        "mesh_rel": mesh_rel,
        "mesh_groups": groups,
        "stageable": stageable,
        "blockers": blockers,
        "cabinet": dict(cabinet),
        "cabinet_overrides": dict(overrides),
        "pose": dict(pose),
        "pose_geometry_id": data.get("pose_geometry_id"),
        "pose_usable": bool(pose.get("legal")) and mesh_rel is not None,
        "driver": dict(driver),
        "bl_validation": dict(validation),
        "case_dir": data.get("case_dir"),
        "planned_case_key": _planned_case_key(store, data.get("case_dir")),
        "staged_case_key": plan_case,
    }


def _same(a: Any, b: Any) -> bool:
    try:
        return a is not None and b is not None and abs(float(a) - float(b)) <= 1e-9
    except (TypeError, ValueError):
        return False


def _planned_case_key(store: str | Path, value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.replace("\\", "/").strip("/")
    parts = [p for p in text.split("/") if p]
    if len(parts) < 2:
        return None
    key = "/".join(parts[-2:])
    base = HW.store_dir(Path(store))
    return key if (base / parts[-2] / parts[-1]).is_dir() else key + " (not on disk)"


def hw_stage_plans(root: str | Path, store: str | Path) -> dict[str, Any]:
    """Candidate packets on disk, with their exact identity and their real staging capability."""
    from . import data_hw_stage as HWS

    notes: list[str] = list(NOTES)
    mesh_shas: dict[str, str] = {}
    mesh_groups: dict[str, list[str]] = {}
    try:
        options = HWS.stage_options(Path(root), store)
    except Exception as exc:  # noqa: BLE001
        options = {}
        notes.append(f"stage options unavailable: {type(exc).__name__}: {exc}")
    for mesh in options.get("horn_meshes") or []:
        rel = str(mesh.get("rel") or "")
        path = (Path(store) / rel).resolve()
        if path.is_file():
            sha = _sha256(path)
            if sha:
                mesh_shas[rel] = sha
                mesh_groups[rel] = list(mesh.get("groups") or [])

    cases = _case_index(store)
    plans: list[dict[str, Any]] = []
    skipped: list[str] = []
    for path in _iter_json(store, PLAN_GLOBS):
        data = _read_json(path)
        if not isinstance(data, Mapping) or data.get("kind") != PLAN_KIND:
            continue
        try:
            entry = _plan_entry(Path(root), store, path, data, cases, mesh_shas, mesh_groups)
        except Exception as exc:  # noqa: BLE001 - one bad packet must not hide the rest
            skipped.append(f"{_rel(store, path)}: {type(exc).__name__}: {exc}")
            continue
        plans.append(entry)

    plans.sort(key=lambda p: (not p["stageable"], not p["staged_case_key"], str(p["file"])))
    return {
        "plans": plans,
        "stageable_count": sum(1 for p in plans if p["stageable"]),
        "joined_count": sum(1 for p in plans if p["staged_case_key"]),
        "cases": sorted(cases.values(), key=lambda c: c["key"]),
        "allow_listed_meshes": [{"rel": rel, "sha256": sha, "groups": mesh_groups.get(rel) or []}
                                for rel, sha in sorted(mesh_shas.items())],
        "skipped": skipped,
        "searched_globs": list(PLAN_GLOBS),
        "notes": notes,
    }


# --------------------------------------------------------------------------- workflow steps

STEP_ORDER = ("saved", "screened", "plan_resolved", "staged", "validated", "solved",
              "calibrated", "crossover_study")


def _step(step_id: str, label: str, state: str, detail: str, *, blockers: list[str] | None = None,
          evidence: Mapping[str, Any] | None = None) -> dict[str, Any]:
    return {"id": step_id, "label": label, "state": state, "detail": detail,
            "blockers": list(blockers or []), "evidence": dict(evidence or {})}


#: Values a JSON writer may leave where an id is expected.  ``provenance.canonical_json`` stringifies
#: ``None``, so a null id arrives as the literal ``"None"``; treating that as a recorded id would put
#: a green tick on a step with no evidence.
_ABSENT_IDS = frozenset({"", "none", "null", "nan", "-", "—"})


def _clean_id(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return None if text.lower() in _ABSENT_IDS else text


def _manifest_parts(case: Path) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    path = case / "manifest.json"
    data = _read_json(path) if path.is_file() else None
    if not isinstance(data, Mapping):
        return {}, {}, {}
    payload = data.get("payload") if isinstance(data.get("payload"), Mapping) else {}
    spec = payload.get("spec")
    if isinstance(spec, str):
        try:
            spec = json.loads(spec)
        except ValueError:
            spec = None
    validate = payload.get("validate")
    if isinstance(validate, str):
        try:
            validate = json.loads(validate)
        except ValueError:
            validate = None
    result = payload.get("result")
    if isinstance(result, str):
        try:
            result = json.loads(result)
        except ValueError:
            result = None
    out_spec = dict(spec) if isinstance(spec, Mapping) else {}
    out_validate = dict(validate) if isinstance(validate, Mapping) else {}
    out_result = dict(result) if isinstance(result, Mapping) else {}
    out_result.setdefault("kind", payload.get("kind"))
    return out_spec, out_validate, out_result


def _study_row(store: str | Path, path: Path) -> dict[str, Any] | None:
    """The small summary row for one report, cached by file stamp.

    Parsing a 3-4 MB report costs ~0.1 s and the case page asks for the same rows on every
    request; the derived row is a few hundred bytes, so it is cached separately from the full
    document (``STUDY_CACHE_LIMIT`` stays small on purpose). Each call returns a fresh copy so a
    caller's ``superseded`` merge never mutates the cache.
    """
    try:
        stat = path.stat()
    except OSError:
        return None
    key = str(path)
    stamp = (stat.st_mtime_ns, stat.st_size)
    hit = _STUDY_ROW_CACHE.get(key)
    if hit is not None and hit[0] == stamp:
        row = hit[1]
        return None if row is None else dict(row, superseded=[])
    data = cached_study_json(path)
    row: dict[str, Any] | None = None
    if isinstance(data, Mapping) and "ranking" in data and "validity" in data:
        validity = data.get("validity") if isinstance(data.get("validity"), Mapping) else {}
        ranking = data.get("ranking") if isinstance(data.get("ranking"), Mapping) else {}
        schema = str(data.get("metrics_schema") or validity.get("metrics_schema") or "v1")
        row = {
            "file": _rel(store, path),
            "case_key": str(validity.get("case_key") or ""),
            "candidate_id": validity.get("candidate_id") or data.get("candidate_id"),
            "plan_id": validity.get("plan_id") or data.get("plan_id"),
            "calibration_id": validity.get("calibration_id") or data.get("calibration_id"),
            "band_hz": validity.get("band_hz"),
            "best_point": ranking.get("best_point"),
            "winner": ranking.get("winner"),
            "admissible_rows": len(ranking.get("admissible_rows") or ()),
            "calibration_quality": validity.get("calibration_quality"),
            "metrics_schema": schema,
            "is_v2": schema == "crossover_metrics_v2",
            "points": len(data.get("points") or ()),
            "superseded": [],
        }
    if len(_STUDY_ROW_CACHE) >= _STUDY_ROW_LIMIT:
        _STUDY_ROW_CACHE.pop(next(iter(_STUDY_ROW_CACHE)))
    _STUDY_ROW_CACHE[key] = (stamp, row)
    return None if row is None else dict(row, superseded=[])


def _study_reports(store: str | Path) -> list[dict[str, Any]]:
    """One authoritative study row per case, preferring a ``crossover_metrics_v2`` revision.

    A v1 and a v2 report can both sit on disk for the same case. Listing both would let a caller
    quote the v1 ``best_point`` (which v2 sets to null) as if it were current, so the superseded file
    is reported as ``superseded`` and never supplies the headline fields.
    """
    rows: dict[str, dict[str, Any]] = {}
    for path in _iter_json(store, STUDY_GLOBS, STUDY_MAX_BYTES):
        entry = _study_row(store, path)
        if entry is None:
            continue
        case = entry["case_key"]
        current = rows.get(case)
        if current is None:
            rows[case] = entry
        elif entry["is_v2"] and not current["is_v2"]:
            entry["superseded"] = [current["file"]] + list(current.get("superseded") or [])
            rows[case] = entry
        else:
            current["superseded"] = list(current.get("superseded") or []) + [entry["file"]]
    return list(rows.values())


def hw_case_steps(root: str | Path, store: str | Path, key: str) -> dict[str, Any]:
    """The workflow ladder for one case, each rung either evidenced or explicitly missing."""
    from . import data_hw_calibration as CALCAT

    case = HW._resolve_case(Path(store), str(key))
    spec, validate, result = _manifest_parts(case)
    run = HW._run_manifest(case)
    pose = spec.get("pose") if isinstance(spec.get("pose"), Mapping) else {}
    horn = spec.get("horn") if isinstance(spec.get("horn"), Mapping) else {}
    overrides = spec.get("overrides") if isinstance(spec.get("overrides"), Mapping) else {}

    steps: list[dict[str, Any]] = []

    has_manifest = bool(spec) or bool(validate) or bool(result)
    steps.append(_step(
        "saved", "Saved case", "done" if case.is_dir() else "blocked",
        f"case directory {key} with a manifest" if has_manifest
        else f"case directory {key} has no readable manifest",
        evidence={"case_dir": key}))

    screen_id = spec.get("screen_id") or overrides.get("screen_id")
    if not screen_id and isinstance(spec.get("source"), Mapping):
        screen_id = spec["source"].get("screen_id")
    candidate_id = spec.get("candidate_id")
    if not candidate_id and isinstance(spec.get("source"), Mapping):
        candidate_id = spec["source"].get("candidate_id")
    # A writer that emits `null` reaches us as the STRING "None" through canonical_json, so an
    # absent id must be cleaned, not treated as a recorded one.
    screen_id = _clean_id(screen_id)
    candidate_id = _clean_id(candidate_id)
    if screen_id or candidate_id:
        steps.append(_step(
            "screened", "Screened candidate", "done",
            "the case manifest records the pairing it came from",
            evidence={"screen_id": screen_id, "candidate_id": candidate_id}))
    else:
        steps.append(_step(
            "screened", "Screened candidate", "not_recorded",
            "this case's manifest records no screen/candidate id, so it is a directly staged "
            "assembly, not the promotion of a shortlisted pairing",
            blockers=["no screen_id / candidate_id in the case manifest"]))

    if pose.get("geometry_id"):
        steps.append(_step(
            "plan_resolved", "Placement resolved", "done",
            f"{pose.get('layout') or 'layout not named'} at "
            f"{_mm(pose.get('translation_mm'))} mm, geometry {pose.get('geometry_id')}",
            evidence={
                "geometry_id": pose.get("geometry_id"),
                "legal": pose.get("legal"),
                "translation_mm": pose.get("translation_mm"),
                "support": pose.get("support"),
                "clearance_mm": pose.get("clearance_mm"),
                "source_group": horn.get("source_group"),
                "driver_diameter_m": overrides.get("driver_diameter_m"),
            }))
    else:
        steps.append(_step(
            "plan_resolved", "Placement resolved", "not_recorded",
            "the manifest records no resolved AssemblyPose; a legacy translation-only stage has no "
            "pose geometry id to compare a preview against",
            blockers=["no pose recorded in the case manifest"]))

    staged = str(result.get("kind") or "") == "bl_stage_horn_project" and bool(result.get("ok"))
    steps.append(_step(
        "staged", "Staged in Boundary Lab", "done" if staged else "blocked",
        "the Boundary Lab project was prepared" if staged
        else "the manifest records no successful Boundary Lab stage",
        blockers=[] if staged else ["no successful stage result in the manifest"]))

    valid = bool(validate.get("valid")) and validate.get("returncode") in (0, 0.0)
    if valid:
        parsed = validate.get("parsed") if isinstance(validate.get("parsed"), Mapping) else {}
        steps.append(_step(
            "validated", "Validated by Boundary Lab", "done",
            f"project valid; solve kind {parsed.get('solve_kind') or '?'}, backend "
            f"{parsed.get('backend_requested') or '?'}",
            evidence={"returncode": validate.get("returncode"),
                      "solve_kind": parsed.get("solve_kind"),
                      "backend_requested": parsed.get("backend_requested")}))
    elif validate:
        steps.append(_step(
            "validated", "Validated by Boundary Lab", "blocked",
            f"Boundary Lab validate returned rc {validate.get('returncode')} and valid "
            f"{validate.get('valid')}",
            blockers=[f"validate rc {validate.get('returncode')}"]))
    else:
        steps.append(_step(
            "validated", "Validated by Boundary Lab", "not_recorded",
            "no validate result is recorded for this case",
            blockers=["no recorded validate result"]))

    solved = run is not None and str(run.get("status")) == "complete"
    steps.append(_step(
        "solved", "Curves solved", "done" if solved else "blocked",
        (f"run complete; {_run_counts(run)}") if solved
        else ("a run directory exists but no complete solve was recorded" if run
              else "no run directory"),
        blockers=[] if solved else ["no complete solved run"],
        evidence={"run": run.get("status") if isinstance(run, Mapping) else None}))

    calibration_state = "not_recorded"
    calibration_detail = "the case is not solved, so no record can apply"
    calibration_blockers = ["no solved run"]
    if solved:
        try:
            catalogue = CALCAT.hw_calibrations(Path(root), store, str(key))
        except Exception as exc:  # noqa: BLE001 - a catalogue failure is shown, never assumed
            catalogue = None
            calibration_detail = f"the calibration catalogue could not be read: {exc}"
        if catalogue is not None:
            admitted = [r for r in catalogue["records"] if r["admitted"]]
            if admitted:
                calibration_state = "done"
                calibration_detail = (
                    f"{len(admitted)} admitted record for domain {catalogue['domain']} "
                    f"(quality {admitted[0].get('quality')})")
                calibration_blockers = []
            else:
                calibration_state = "blocked"
                calibration_detail = (
                    f"no stored record applies to {catalogue['domain']}; "
                    f"{catalogue['refused_count']} record(s) were refused by the contract")
                calibration_blockers = ["no admitted CalibrationRecord for this case"]
    steps.append(_step("calibrated", "Calibrated channels", calibration_state,
                       calibration_detail, blockers=calibration_blockers))
    # Display-only scenario label for the page header. It is a *label* derived from an admitted
    # record's declared quality; the backend owns the real enumeration.
    scenario: dict[str, Any] | None = None
    if solved:
        try:
            from . import data_hw_design as DES

            admitted_rows = ([r for r in catalogue["records"] if r["admitted"]]
                             if catalogue is not None else [])
            if admitted_rows:
                scenario = DES._scenario_for(
                    {str(catalogue["domain"]): admitted_rows[0]}, str(catalogue["domain"]))
            else:
                scenario = DES._scenario_for({}, "observation:probe:on_axis_2m")
        except Exception:  # noqa: BLE001 - a missing label must not break the page
            scenario = None

    studies = [s for s in _study_reports(store) if s.get("case_key") == str(key)]
    if studies:
        steps.append(_step(
            "crossover_study", "Crossover study", "done",
            f"{len(studies)} report(s); best point {studies[0].get('best_point') or 'none'} "
            f"with {studies[0].get('points')} DSP points",
            evidence={"reports": studies}))
    else:
        steps.append(_step(
            "crossover_study", "Crossover study", "blocked" if solved else "not_recorded",
            "no crossover study report names this case" if solved
            else "not solved, so no study can exist",
            blockers=[] if not solved else ["no crossover study report for this case"]))

    blockers = [f"{s['label']}: {b}" for s in steps for b in s["blockers"]]
    # Two-way traceability (WP GUI-1): the packet this case actually came from, joined on the exact
    # pose geometry id + driver diameter + port area the packet recorded.  A packet that merely
    # mentions a similar case is not joined.
    packet = None
    try:
        for plan in hw_stage_plans(Path(root), store)["plans"]:
            if plan.get("staged_case_key") == str(key):
                packet = {k: plan.get(k) for k in (
                    "file", "plan_id", "candidate_id", "asset_id", "spec_id", "horn_design_hash",
                    "horn_physical_solve_id", "horn_mesh_sha256", "source_group", "mesh_rel",
                    "stageable", "blockers", "pose_geometry_id")}
                packet["driver"] = plan.get("driver")
                packet["cabinet"] = plan.get("cabinet")
                break
    except Exception as exc:  # noqa: BLE001 - a packet read failure must not hide the steps
        packet = {"error": f"{type(exc).__name__}: {exc}"}

    # A plain design title for the page header: derived from the recorded horn mesh and (only when a
    # packet or registry declared it) the driver. No packet -> the recorded cone diameter, and the
    # area-equivalent match is offered as a suggestion only.
    design: dict[str, Any] | None = None
    try:
        from . import data_hw_design as DES

        horn_info = DES.horn_name(
            horn.get("mesh")
            or (Path(str(horn.get("mesh_path") or "")).parent.name if horn.get("mesh_path") else None))
        driver_raw = (packet or {}).get("driver") if isinstance(packet, Mapping) else None
        declared = driver_raw if isinstance(driver_raw, Mapping) else {}
        woofer = DES.driver_name(declared.get("driver_yaml"),
                                 fidelity=declared.get("model_fidelity"),
                                 sd_cm2=declared.get("sd_cm2"),
                                 frame_od_mm=declared.get("frame_od_mm"))
        if woofer["name"] == "Unknown driver":
            dia = overrides.get("driver_diameter_mm")
            woofer["display"] = (f"Ø {float(dia):g} mm driver (model not recorded)"
                                 if isinstance(dia, (int, float)) else "Unknown driver")
            woofer["possible_models"] = DES.possible_models(dia, [])
        else:
            woofer["display"] = woofer["name"]
        layout = (pose or {}).get("layout") if pose else None
        design = {
            "title": f"{horn_info['name']} + {woofer['display']}",
            "horn": horn_info,
            "woofer": woofer,
            "variant": DES._variant_from_layout(layout, str(key).split("/")[0]),
        }
    except Exception:  # noqa: BLE001 - naming must never break the case page
        design = None
    return {
        "case": str(key),
        "steps": steps,
        "order": list(STEP_ORDER),
        "design": design,
        "scenario": scenario,
        "furthest": next((s["id"] for s in reversed(steps) if s["state"] == "done"), None),
        "blocked_now": next((s["id"] for s in steps if s["state"] != "done"), None),
        "blockers": blockers,
        "packet": packet,
        "pose": {k: pose.get(k) for k in ("geometry_id", "layout", "legal", "support",
                                          "translation_mm", "clearance_mm", "cabinet_dims_mm")}
        if pose else None,
        "driver": {k: overrides.get(k) for k in ("driver_diameter_m", "driver_y_m",
                                                 "port_area_m2", "port_length_m", "length_m",
                                                 "width_m", "height_m", "depth_m", "wall_m")},
        "source_group": horn.get("source_group"),
        "mesh_path": horn.get("mesh_path"),
    }


def _run_counts(run: Mapping[str, Any] | None) -> str:
    if not isinstance(run, Mapping):
        return "no run"
    freqs = run.get("frequencies_hz")
    total = len(freqs) if isinstance(freqs, (list, tuple)) else None
    mask = run.get("completion_mask")
    solved = None
    if isinstance(mask, (list, tuple)):
        solved = sum(1 for flag in mask if flag)
    kind = run.get("solve_kind")
    bits = []
    if solved is not None and total is not None:
        bits.append(f"{solved}/{total} frequencies")
    elif total is not None:
        bits.append(f"{total} frequencies")
    if kind:
        bits.append(str(kind))
    backend = run.get("backend_id")
    if backend:
        bits.append(str(backend))
    return ", ".join(bits) or "counts not recorded"


def _mm(value: Any) -> str:
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        return "?"
    try:
        return ", ".join(f"{float(v):g}" for v in value)
    except (TypeError, ValueError):
        return "?"
