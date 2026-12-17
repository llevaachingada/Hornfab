"""Exact source and installed-case identities for CPU preview (no solver or writes).

These digests bind bytes and declared settings; they do not establish physical accuracy,
convergence, calibration, or equality with a differently encoded solve. Historic IDs are
unchanged. Caller-supplied installed discriminants remain declarations, not verified facts.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path, PurePosixPath
from typing import Any

import numpy as np

from hornlab_search.system import contracts as C
from hornlab_search.system import horn_assets as H

_REQUIRED_PHYSICS = frozenset({"geometry", "mesh", "boundary_conditions", "sources",
    "solver", "precision", "symmetry", "frequencies", "observations", "basis"})


def _json_value(value: Any) -> None:
    if value is None or isinstance(value, (str, bool, int)):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("non-finite JSON number")
        return
    if isinstance(value, list):
        for item in value:
            _json_value(item)
        return
    if isinstance(value, dict):
        if not all(isinstance(k, str) for k in value):
            raise ValueError("JSON object keys must be strings")
        for item in value.values():
            _json_value(item)
        return
    raise ValueError(f"not a lossless JSON value: {type(value).__name__}")


def digest(payload: Any) -> str:
    """SHA-256 of sorted-key, finite, lossless JSON; no float rounding."""
    _json_value(payload)
    data = json.dumps(payload, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _inside(root: Path, path: Path) -> Path:
    resolved = path.resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"path escapes root: {path}")
    return resolved


def _run_component(value: str, *, nested: bool) -> tuple[str, ...]:
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        raise ValueError("invalid relative identifier")
    p = PurePosixPath(value)
    parts = value.split("/")
    if p.is_absolute() or any(x in ("", ".", "..") for x in parts):
        raise ValueError("invalid relative identifier")
    if not nested and len(parts) != 1:
        raise ValueError("design hash must be one path component")
    return tuple(parts)


def exact_asset(runs_root: str | Path, run_id: str, design_hash: str,
                asset_id: str | None = None) -> C.HornAsset:
    """Load exactly one run/design; reject stale or unusable source, with no scan."""
    root = Path(runs_root).resolve(strict=True)
    run = _inside(root, root.joinpath(*_run_component(run_id, nested=True)))
    design = _inside(root, run / "designs" / _run_component(design_hash, nested=False)[0])
    if not run.is_dir() or not design.is_dir() or not design.is_relative_to(run):
        raise ValueError("exact run/design does not exist inside runs root")
    for path in (design / "response.npz", design / "status.json", design / "design.json",
                 design / "mesh.msh", run / "run.json"):
        _inside(root, path)
    asset = H._build_asset(design, run, H._run_metadata(H._read_json(run / "run.json")))
    if asset is None or asset.design_hash != design_hash:
        raise ValueError("missing source or design identity mismatch")
    if asset.quality not in ("MAGNITUDE_ONLY", "EXACT_COMPLEX"):
        raise ValueError(f"unusable or stale asset: {asset.quality}")
    if asset_id is not None and asset.asset_id != asset_id:
        raise ValueError("asset identity mismatch")
    return asset


def _files_digest(root: Path, names: list[Path]) -> list[dict[str, Any]]:
    output = []
    for path in names:
        path = _inside(root, path)
        if path.exists() and not path.is_file():
            raise ValueError(f"not a file: {path}")
        output.append({"path": str(path.relative_to(root)), "sha256":
                       hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None})
    return output


def observation_digest(asset: C.HornAsset) -> str:
    """Hash current response/status/mesh/design and run metadata/config, with exact identity."""
    run = Path(asset.geometry.run_dir or "").resolve(strict=True)
    design = Path(asset.response_path).parent.resolve(strict=True)
    if not design.is_relative_to(run) or design.parent.name != "designs":
        raise ValueError("asset does not identify an exact run/design")
    fresh = exact_asset(run.parent, run.name, design.name, asset.asset_id)
    if fresh.design_hash != asset.design_hash or fresh.quality != asset.quality:
        raise ValueError("asset identity or usability changed")
    names = [design / name for name in ("response.npz", "status.json", "mesh.msh", "design.json")]
    names += [run / name for name in ("run.json", "config.yaml", "config.yml", "resolved_config.yaml")]
    return digest({"domain": "preview.observation.v1", "run": str(run),
                   "design": design.name, "asset_id": asset.asset_id,
                   "physical_solve_id": fresh.geometry.physical_solve_id,
                   "files": _files_digest(run, names)})


def verified_installed_key(case_dir: str | Path, physical_inputs: dict[str, Any]) -> str:
    """Bind a complete solved installed case and explicit physical declarations to bytes.

    Only the current speaker-library case format is admitted. This does not prove the
    supplied declarations match the historical run; callers must independently establish
    that provenance before reuse. Missing basis, source or field evidence is a refusal.
    """
    root = Path(case_dir).resolve(strict=True)
    if not isinstance(physical_inputs, dict) or not _REQUIRED_PHYSICS.issubset(physical_inputs):
        raise ValueError("missing required physical discriminants")
    for name in _REQUIRED_PHYSICS:
        value = physical_inputs[name]
        if value is None or value == "" or value == [] or value == {}:
            raise ValueError(f"empty physical discriminant: {name}")
    _json_value(physical_inputs)
    expected_fields = physical_inputs.get("fields_sha256")
    if (not isinstance(expected_fields, str) or len(expected_fields) != 64
            or any(ch not in "0123456789abcdef" for ch in expected_fields)):
        raise ValueError("independent fields_sha256 required")
    paths = [root / "case.json", root / "fields.npz", root / "mesh.msh"]
    files = _files_digest(root, paths)
    if any(item["sha256"] is None for item in files) or not all(p.stat().st_size for p in paths):
        raise ValueError("case, fields and mesh bytes are required")
    try:
        case = json.loads(paths[0].read_text(encoding="utf-8"))
        if not isinstance(case, dict) or case.get("status") != "solved":
            raise ValueError("installed case is not solved")
        if not isinstance(case.get("mesh"), dict) or case["mesh"].get("sha256") != files[2]["sha256"]:
            raise ValueError("mesh sha256 missing or mismatched")
        if expected_fields != files[1]["sha256"]:
            raise ValueError("fields sha256 mismatch")
        for key in ("mesh", "solver_meta", "drive", "frame_origin_m", "distance_m", "frequencies"):
            if case.get(key) in (None, "", {}, []):
                raise ValueError(f"installed case lacks {key}")
        with np.load(paths[1], allow_pickle=False) as z:
            arrays = {k: z[k] for k in z.files}
        tags = arrays["channel_tags"]
        if tags.ndim != 1 or tags.dtype.kind not in "iu" or not len(tags) or len(np.unique(tags)) != len(tags):
            raise ValueError("invalid channel tags")
        from hornlab_search.system.speaker_score import _validate_installed
        checked = _validate_installed(arrays, case)
        for value in arrays.values():
            if value.dtype.kind in "biufc" and not np.all(np.isfinite(value)):
                raise ValueError("non-finite installed field")
        if any(not np.iscomplexobj(arrays[k]) for k in ("pressure", "balloon_pressure", "impedance")):
            raise ValueError("installed fields and impedance must be complex")
        n_freq, n_tags = len(checked["freqs"]), len(tags)
        if (arrays["pressure"].shape[:2] != (n_freq, n_tags)
                or arrays["balloon_pressure"].shape[:2] != (n_freq, n_tags)
                or arrays["impedance"].shape != (n_freq, n_tags, n_tags)):
            raise ValueError("channel or impedance shape mismatch")
        if type(case["frequencies"]) is not int or case["frequencies"] != len(checked["freqs"]):
            raise ValueError("case frequency count mismatch")
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"invalid installed evidence: {exc}") from exc
    if _files_digest(root, paths) != files:
        raise ValueError("installed evidence changed while being read")
    return digest({"domain": "preview.installed_case.v1", "files": files,
                   "physical_inputs": physical_inputs})


def inspect_stage_plan(root: str | Path, payload: dict, *, expected_sha256=None) -> dict:
    """Dry evidence check only. No resolver, adapter, worker or permission side effect."""
    import yaml
    from . import assembly_pose, drivers, stage_plan

    root = Path(root).resolve(strict=True)
    plan = stage_plan.StagePlanV1.from_dict(payload)
    if payload.get("plan_id") != plan.plan_id():
        raise ValueError("require declared plan_id")
    data = plan.to_dict()
    spec = stage_plan.stage_spec_id(**{k: data[k] for k in (
        "source_group", "horn_mesh_sha256", "cabinet", "cabinet_overrides", "driver",
        "full_domain_group")})
    if spec != plan.spec_id:
        raise ValueError("stale stage spec")
    if not plan.full_domain_mesh_path or not plan.driver.get("geometry_yaml"):
        raise ValueError("full mesh and driver geometry evidence required")
    paths = [_inside(root, root / path) for path in (plan.horn_mesh_path, plan.full_domain_mesh_path,
             plan.driver["driver_yaml"], plan.driver["geometry_yaml"])]
    files = _files_digest(root, paths)
    missing_mesh = [f["path"] for f in files[:2] if f["sha256"] is None]
    if missing_mesh:
        raise ValueError("mesh evidence missing or mesh mismatch: " + ", ".join(missing_mesh))
    missing_driver = [f["path"] for f in files[2:] if f["sha256"] is None]
    if missing_driver:
        raise ValueError("driver evidence missing: " + ", ".join(missing_driver))
    if any(f["sha256"] != plan.horn_mesh_sha256 for f in files[:2]):
        raise ValueError("mesh mismatch or distinct full-domain join unsupported")
    ts = yaml.safe_load(paths[2].read_text(encoding="utf8"))
    doc = drivers.load_driver_geometry(paths[3])
    if (paths[2].stem != doc.driver_id or paths[3].stem != doc.driver_id or
            plan.driver.get("t_s") != ts or plan.driver["sd_cm2"] != ts["sd_cm2"] or
            plan.driver["frame_od_mm"] != doc.geometry.frame_od_mm):
        raise ValueError("driver evidence mismatch")
    pose = plan.pose
    # --- placement policy: reconstruct + verify digest from declared values ---
    stored_policy = (pose.get("detail") or {}).get("placement_policy")
    policy_record = None
    if stored_policy is not None:
        from .placement.contract import PlacementPolicyError, policy_from_record
        try:
            policy_record = policy_from_record(stored_policy).to_dict()
        except PlacementPolicyError as exc:
            raise ValueError(f"stage pose placement policy invalid: {exc}") from exc
    # --- woofer frame: independently verified geometry + declared mounting ---
    # The frame solid is rebuilt from the verified driver geometry file, NOT
    # from caller-asserted pose values alone: the stored driver_frame must
    # agree with the verified frame OD/depth, and its mounting position
    # (center_y_mm) must be declared.  A pose resolved without driver_frame
    # is refused here rather than silently inspected frame-free.
    detail = pose.get("detail") or {}
    stored_frame = detail.get("driver_frame")
    if not isinstance(stored_frame, dict) or stored_frame.get("center_y_mm") is None \
            or stored_frame.get("frame_od_mm") is None \
            or stored_frame.get("depth_behind_baffle_mm") is None:
        raise ValueError(
            "stage pose lacks declared driver frame/mounting position "
            "(pose.detail.driver_frame with frame_od_mm, "
            "depth_behind_baffle_mm, center_y_mm); refusing frame-free "
            "inspection")
    verified_depth = (doc.geometry.mounting_depth_behind_baffle_mm
                      or doc.geometry.depth_mm)
    if verified_depth is None or not doc.geometry.frame_od_mm:
        raise ValueError("verified driver geometry lacks frame OD/depth")
    if abs(float(stored_frame["frame_od_mm"]) - float(doc.geometry.frame_od_mm)) > 1e-6 \
            or abs(float(stored_frame["depth_behind_baffle_mm"])
                   - float(verified_depth)) > 1e-6:
        raise ValueError(
            "stage pose driver frame does not match verified driver geometry "
            f"(stored frame_od={stored_frame['frame_od_mm']}, "
            f"depth={stored_frame['depth_behind_baffle_mm']}; verified "
            f"frame_od={doc.geometry.frame_od_mm}, depth={verified_depth})")
    driver_frame = {
        "frame_od_mm": float(doc.geometry.frame_od_mm),
        "depth_behind_baffle_mm": float(verified_depth),
        "center_y_mm": float(stored_frame["center_y_mm"]),
        "center_x_mm": float(stored_frame.get("center_x_mm", 0.0)),
    }
    # PlacementIllegal propagates: an intersecting frame/cabinet pose is a
    # placement refusal, not a generic evidence mismatch.
    fresh = assembly_pose.resolve_pose(paths[0], cabinet=plan.cabinet, layout=pose["layout"],
        dx_mm=pose["dx_mm"], dy_mm=pose["dy_mm"], dz_mm=pose["dz_mm"],
        horn_design_hash=plan.horn_design_hash, clearance_mm=pose["clearance_mm"],
        placement_policy=policy_record, driver_frame=driver_frame)
    fresh_policy = (fresh.detail or {}).get("placement_policy")
    if (fresh.geometry_id != plan.pose_geometry_id or pose["horn_design_hash"] != plan.horn_design_hash
            or fresh.to_dict()["transform_m"] != pose["transform_m"]
            or list(fresh.translation_mm) != pose["translation_mm"]
            or fresh_policy != policy_record):
        raise ValueError("stage pose no longer matches exact geometry")
    if files != _files_digest(root, paths):
        raise ValueError("stage evidence changed during inspection")
    key = digest(["preview.stage_evidence.v1", data, files])
    if expected_sha256 is not None and key != expected_sha256:
        raise ValueError("stage evidence differs from frozen request")
    return dict(plan_id=plan.plan_id(), evidence_sha256=key, files=files,
                area_equivalent=plan.driver["area_equivalent"], dispatch_allowed=False,
                status="DRY_EVIDENCE_ONLY", backend_validated=False,
                placement_policy=policy_record, driver_frame_verified=driver_frame,
                frame_prism=fresh.detail.get("frame_prism_exact"))
