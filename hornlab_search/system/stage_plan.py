"""One validated, replayable assembly stage plan (horn + cabinet + pose + driver).

Why this module exists
----------------------
The November system work already has every *part* of an installed assembly, but
they were handed around as loose values: a screen row's box, a pose JSON, a driver
catalog entry, a clearance report, a case directory.  Any consumer that recombined them
could silently mix a pose resolved for one cabinet with a box from another, or lose the
horn's physical-solve identity that makes a case reproducible.

:class:`StagePlanV1` is the single frozen packet the system layer passes on: the original
horn asset/solve/mesh identity, the concrete cabinet and its BL overrides, the driver
model state, the resolved 3-D pose (verbatim ``AssemblyPose.to_dict()``) and the
case-level validation/clearance verdict.  It adds no solver, no schema and no second
pose type.

Contract (interface freeze 2026-11-30, section B)
--------------------------------------------------
* ``pose`` is copied from :meth:`hornlab_search.system.assembly_pose.AssemblyPose.to_dict`;
  ``pose_geometry_id`` must equal ``pose["geometry_id"]`` (refused otherwise).
* Every declared field is required.  Extra keys are refused by :meth:`from_dict`; an
  optional ``plan_id`` written by :meth:`write` is the only accepted extra.
* ``plan_id`` = ``domain_sha16(STAGE_PLAN_DOMAIN, to_dict() minus kind)``.  It is a
  function of the plan only: no timestamp, absolute checkout path or iteration order
  enters it.  Paths are stored repo-relative because the canonical store is a junction
  and an absolute Windows path would make the identity machine-dependent.
* An illegal pose, a non-PASS clearance verdict, a pose resolved against another mesh or
  another cabinet, and a missing declared field are all refused at construction — a plan
  is only ever constructed from a validated placement.

Nothing here runs a solver, touches a GPU, generates a mesh or stages Boundary Lab.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from hornlab_search.system import contracts as C

__all__ = [
    "STAGE_PLAN_DOMAIN",
    "STAGE_PLAN_KIND",
    "CABINET_KEYS",
    "DRIVER_KEYS",
    "StagePlanV1",
    "stage_spec_id",
]

#: Domain-separated identity namespace (the frozen name from the interface freeze).
STAGE_PLAN_DOMAIN = "system.stage_plan_v1"
#: On-disk ``kind`` marker (the only key excluded from ``plan_id``).
STAGE_PLAN_KIND = "system.stage_plan_v1"

#: Required ``cabinet`` keys, all millimetres except ``net_volume_l`` (litres) and
#: ``port_area_m2`` (square metres).  ``port_length_mm`` is the *total* port length
#: including both end lips, exactly BL's ``port_length_m`` source parameter; the acoustic
#: neck is ``port_length_mm - 2 * port_roundover_mm``.
CABINET_KEYS: tuple[str, ...] = (
    "external_width_mm",
    "external_height_mm",
    "external_depth_mm",
    "wall_mm",
    "net_volume_l",
    "port_length_mm",
    "port_area_m2",
)

#: Required ``driver`` keys.  ``area_equivalent`` is True only for the labelled
#: Sd-equivalent installed proxy (never manufacturer cone CAD).
DRIVER_KEYS: tuple[str, ...] = (
    "driver_yaml",
    "model_fidelity",
    "sd_cm2",
    "frame_od_mm",
    "area_equivalent",
    "throat_driver",
)

_HEX16 = re.compile(r"^[0-9a-f]{16}$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")

#: The declared top-level field order (to_dict / from_dict / validation share it).
_FIELDS: tuple[str, ...] = (
    "candidate_id",
    "asset_id",
    "horn_physical_solve_id",
    "horn_mesh_sha256",
    "horn_design_hash",
    "horn_mesh_path",
    "source_group",
    "full_domain_mesh_path",
    "full_domain_group",
    "cabinet",
    "cabinet_overrides",
    "pose",
    "pose_geometry_id",
    "driver",
    "bl_validation",
    "case_dir",
    "spec_id",
)


def _require_text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise C.DataQualityError(f"stage plan: {name} must be a non-empty string")
    return value.strip()


def _finite(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise C.DataQualityError(f"stage plan: {name} must be a finite number, got {value!r}")
    number = float(value)
    if not math.isfinite(number):
        raise C.DataQualityError(f"stage plan: {name} must be finite, got {value!r}")
    return number


def _copy(value: Any) -> Any:
    """Deep JSON-style copy so a caller cannot mutate a frozen plan through a shared dict."""
    if isinstance(value, Mapping):
        return {str(k): _copy(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_copy(v) for v in value]
    return value


def _normalise_path(value: Any) -> str:
    """Repo-relative POSIX when the path is under the checkout, else POSIX absolute."""
    if not isinstance(value, str) or not value.strip():
        raise C.DataQualityError(
            "stage plan: a mesh/case path must be a non-empty string, got "
            f"{value!r}")
    text = value.strip()
    path = Path(text)
    if not path.is_absolute():
        return path.as_posix()
    repo = Path(__file__).resolve().parents[2]
    try:
        return path.resolve().relative_to(repo).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def _validate_pose(pose: Mapping[str, Any], *, pose_geometry_id: str,
                   horn_mesh_sha256: str, cabinet: Mapping[str, float]) -> None:
    """Refuse a pose that is not a legal, complete ``AssemblyPose`` for this assembly."""
    if not isinstance(pose, Mapping):
        raise C.DataQualityError("stage plan: pose must be a mapping (AssemblyPose.to_dict)")
    if pose.get("kind") != "horn_cabinet_pose_v1":
        raise C.DataQualityError(
            f"stage plan: pose kind must be 'horn_cabinet_pose_v1', got {pose.get('kind')!r}")
    gid = _require_text(pose.get("geometry_id"), "pose.geometry_id")
    if not _HEX16.fullmatch(gid):
        raise C.DataQualityError(
            f"stage plan: pose.geometry_id {gid!r} is not a 16-hex AssemblyPose identity")
    if pose_geometry_id != gid:
        raise C.DataQualityError(
            "stage plan: pose_geometry_id must equal pose['geometry_id'] "
            f"({pose_geometry_id!r} != {gid!r})")
    translation = pose.get("translation_mm")
    if not isinstance(translation, (list, tuple)) or len(translation) != 3:
        raise C.DataQualityError(
            "stage plan: pose.translation_mm must carry three numbers")
    t = tuple(_finite(v, "pose.translation_mm") for v in translation)
    for key, expected in zip(("dx_mm", "dy_mm", "dz_mm"), t):
        if key not in pose:
            raise C.DataQualityError(f"stage plan: pose is missing {key}")
        if abs(_finite(pose[key], f"pose.{key}") - expected) > 1e-6:
            raise C.DataQualityError(
                f"stage plan: pose.{key} disagrees with pose.translation_mm")
    if pose.get("legal") is not True:
        raise C.DataQualityError(
            "stage plan: pose is not legal; only a PASS pose may be planned")
    clearance = pose.get("clearance")
    if not isinstance(clearance, Mapping) or clearance.get("status") != "PASS":
        raise C.DataQualityError(
            "stage plan: pose.clearance.status must be PASS, got "
            f"{None if not isinstance(clearance, Mapping) else clearance.get('status')!r}")
    pose_sha = _require_text(pose.get("horn_mesh_sha256"), "pose.horn_mesh_sha256")
    if not _HEX64.fullmatch(pose_sha):
        raise C.DataQualityError(
            "stage plan: pose.horn_mesh_sha256 must be a 64-hex SHA-256")
    if pose_sha != horn_mesh_sha256:
        raise C.DataQualityError(
            "stage plan: the pose was resolved against another horn mesh "
            f"({pose_sha[:12]}... != {horn_mesh_sha256[:12]}...)")
    # Optional placement-policy identity (freestanding poses carry it in
    # detail; historical poses without it remain valid replay controls).
    detail = pose.get("detail")
    if isinstance(detail, Mapping) and detail.get("placement_policy") is not None:
        policy = detail["placement_policy"]
        if not isinstance(policy, Mapping):
            raise C.DataQualityError(
                "stage plan: pose.detail.placement_policy must be a mapping")
        _require_text(policy.get("id"), "pose.detail.placement_policy.id")
        digest = _require_text(policy.get("digest"),
                               "pose.detail.placement_policy.digest")
        if not _HEX16.fullmatch(digest):
            raise C.DataQualityError(
                "stage plan: pose.detail.placement_policy.digest must be a "
                "16-hex PlacementPolicy digest")
        # Independently reconstruct from the declared values: an altered
        # value with a stale (or forged) digest is refused here, even if an
        # outer packet seal was recomputed.
        from hornlab_search.system.placement.contract import (
            PlacementPolicyError, policy_from_record)
        try:
            policy_from_record(policy)
        except PlacementPolicyError as exc:
            raise C.DataQualityError(f"stage plan: {exc}") from exc
    dims = pose.get("cabinet_dims_mm")
    if not isinstance(dims, (list, tuple)) or len(dims) != 3:
        raise C.DataQualityError("stage plan: pose.cabinet_dims_mm must carry three numbers")
    for value, key in zip(dims, ("external_width_mm", "external_height_mm",
                                 "external_depth_mm")):
        if abs(_finite(value, "pose.cabinet_dims_mm") - cabinet[key]) > 1e-6:
            raise C.DataQualityError(
                f"stage plan: the pose was resolved against another cabinet "
                f"(pose {key}={float(value):g} != plan {cabinet[key]:g})")


@dataclass(frozen=True)
class StagePlanV1:
    """One validated assembly the system layer can stage, replay and compare."""

    candidate_id: str
    asset_id: str
    horn_physical_solve_id: str
    horn_mesh_sha256: str
    horn_design_hash: str
    horn_mesh_path: str
    source_group: str
    full_domain_mesh_path: str | None
    full_domain_group: str | None
    cabinet: Mapping[str, float]
    cabinet_overrides: Mapping[str, float]
    pose: Mapping[str, Any]
    pose_geometry_id: str
    driver: Mapping[str, Any]
    bl_validation: Mapping[str, Any]
    case_dir: str
    spec_id: str

    # ------------------------------------------------------------------ validation
    def __post_init__(self) -> None:
        # Paths are stored repo-relative POSIX when inside the checkout so ``plan_id`` is not
        # tied to one machine's absolute checkout path (a frozen dataclass field is rebound).
        object.__setattr__(self, "horn_mesh_path", _normalise_path(self.horn_mesh_path))
        object.__setattr__(self, "case_dir", _normalise_path(self.case_dir))
        if self.full_domain_mesh_path is not None:
            object.__setattr__(self, "full_domain_mesh_path",
                               _normalise_path(self.full_domain_mesh_path))
        for name in ("candidate_id", "asset_id", "horn_physical_solve_id",
                     "horn_design_hash", "source_group", "pose_geometry_id", "spec_id"):
            _require_text(getattr(self, name), name)
        sha = _require_text(self.horn_mesh_sha256, "horn_mesh_sha256")
        if not _HEX64.fullmatch(sha):
            raise C.DataQualityError(
                f"stage plan: horn_mesh_sha256 must be a 64-hex SHA-256, got {sha!r}")
        _require_text(self.horn_mesh_path, "horn_mesh_path")
        _require_text(self.case_dir, "case_dir")

        if (self.full_domain_mesh_path is None) != (self.full_domain_group is None):
            raise C.DataQualityError(
                "stage plan: full_domain_mesh_path and full_domain_group must be both set "
                "or both None")
        if self.full_domain_mesh_path is not None:
            _require_text(self.full_domain_mesh_path, "full_domain_mesh_path")
            _require_text(self.full_domain_group, "full_domain_group")

        if not isinstance(self.cabinet, Mapping):
            raise C.DataQualityError("stage plan: cabinet must be a mapping")
        missing = [k for k in CABINET_KEYS if k not in self.cabinet]
        if missing:
            raise C.DataQualityError(
                f"stage plan: cabinet is missing required key(s) {missing}")
        extra = sorted(set(self.cabinet) - set(CABINET_KEYS))
        if extra:
            raise C.DataQualityError(
                f"stage plan: cabinet has unrecognised key(s) {extra}; declared keys are "
                f"{list(CABINET_KEYS)}")
        cabinet = {k: _finite(self.cabinet[k], f"cabinet.{k}") for k in CABINET_KEYS}
        for key in ("external_width_mm", "external_height_mm", "external_depth_mm",
                    "net_volume_l", "port_length_mm", "port_area_m2"):
            if cabinet[key] <= 0.0:
                raise C.DataQualityError(f"stage plan: cabinet.{key} must be > 0")
        if cabinet["wall_mm"] < 0.0:
            raise C.DataQualityError("stage plan: cabinet.wall_mm must be >= 0")
        internal_w = cabinet["external_width_mm"] - 2.0 * cabinet["wall_mm"]
        internal_h = cabinet["external_height_mm"] - 2.0 * cabinet["wall_mm"]
        internal_d = cabinet["external_depth_mm"] - 2.0 * cabinet["wall_mm"]
        if min(internal_w, internal_h, internal_d) <= 0.0:
            raise C.DataQualityError(
                "stage plan: cabinet walls leave no internal volume")

        if not isinstance(self.cabinet_overrides, Mapping):
            raise C.DataQualityError("stage plan: cabinet_overrides must be a mapping")
        for key, value in self.cabinet_overrides.items():
            if not isinstance(key, str) or not key:
                raise C.DataQualityError("stage plan: cabinet_overrides keys must be strings")
            _finite(value, f"cabinet_overrides.{key}")

        if not isinstance(self.driver, Mapping):
            raise C.DataQualityError("stage plan: driver must be a mapping")
        missing = [k for k in DRIVER_KEYS if k not in self.driver]
        if missing:
            raise C.DataQualityError(
                f"stage plan: driver is missing required key(s) {missing}")
        for key in ("driver_yaml", "model_fidelity", "throat_driver"):
            _require_text(self.driver[key], f"driver.{key}")
        if _finite(self.driver["sd_cm2"], "driver.sd_cm2") <= 0.0:
            raise C.DataQualityError("stage plan: driver.sd_cm2 must be > 0")
        if _finite(self.driver["frame_od_mm"], "driver.frame_od_mm") <= 0.0:
            raise C.DataQualityError("stage plan: driver.frame_od_mm must be > 0")
        if not isinstance(self.driver["area_equivalent"], bool):
            raise C.DataQualityError("stage plan: driver.area_equivalent must be a bool")

        if not isinstance(self.bl_validation, Mapping):
            raise C.DataQualityError("stage plan: bl_validation must be a mapping")
        if self.bl_validation.get("status") != "PASS":
            raise C.DataQualityError(
                "stage plan: only a PASS case validation may be planned, got "
                f"{self.bl_validation.get('status')!r}")
        clearance = self.bl_validation.get("clearance")
        if not isinstance(clearance, Mapping) or clearance.get("status") != "PASS":
            raise C.DataQualityError(
                "stage plan: bl_validation.clearance.status must be PASS, got "
                f"{None if not isinstance(clearance, Mapping) else clearance.get('status')!r}")
        if "min_clearance_mm" not in self.bl_validation:
            raise C.DataQualityError(
                "stage plan: bl_validation is missing min_clearance_mm")
        if _finite(self.bl_validation["min_clearance_mm"],
                   "bl_validation.min_clearance_mm") <= 0.0:
            raise C.DataQualityError(
                "stage plan: bl_validation.min_clearance_mm must be > 0")

        _validate_pose(self.pose, pose_geometry_id=str(self.pose_geometry_id),
                       horn_mesh_sha256=sha, cabinet=cabinet)

    # ---------------------------------------------------------------- serialisation
    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": STAGE_PLAN_KIND,
            "candidate_id": self.candidate_id,
            "asset_id": self.asset_id,
            "horn_physical_solve_id": self.horn_physical_solve_id,
            "horn_mesh_sha256": self.horn_mesh_sha256,
            "horn_design_hash": self.horn_design_hash,
            "horn_mesh_path": self.horn_mesh_path,
            "source_group": self.source_group,
            "full_domain_mesh_path": self.full_domain_mesh_path,
            "full_domain_group": self.full_domain_group,
            "cabinet": _copy(self.cabinet),
            "cabinet_overrides": _copy(self.cabinet_overrides),
            "pose": _copy(self.pose),
            "pose_geometry_id": self.pose_geometry_id,
            "driver": _copy(self.driver),
            "bl_validation": _copy(self.bl_validation),
            "case_dir": self.case_dir,
            "spec_id": self.spec_id,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "StagePlanV1":
        if not isinstance(data, Mapping):
            raise C.DataQualityError(
                f"stage plan: payload must be a mapping, got {type(data).__name__}")
        payload = dict(data)
        if payload.get("kind") != STAGE_PLAN_KIND:
            raise C.DataQualityError(
                f"stage plan: kind must be {STAGE_PLAN_KIND!r}, got {payload.get('kind')!r}")
        allowed = set(_FIELDS) | {"kind", "plan_id"}
        unknown = sorted(set(payload) - allowed)
        if unknown:
            raise C.DataQualityError(
                f"stage plan: unrecognised key(s) {unknown}; declared keys are {list(_FIELDS)}")
        missing = [k for k in _FIELDS if k not in payload]
        if missing:
            raise C.DataQualityError(f"stage plan: missing required key(s) {missing}")
        plan = cls(**{key: _copy(payload[key]) for key in _FIELDS})
        declared = payload.get("plan_id")
        if declared is not None and str(declared) != plan.plan_id():
            raise C.DataQualityError(
                f"stage plan: declared plan_id {declared!r} does not match the payload "
                f"({plan.plan_id()!r}); the file was edited or mismatched")
        return plan

    def plan_id(self) -> str:
        payload = {k: v for k, v in self.to_dict().items() if k != "kind"}
        return C.domain_sha16(STAGE_PLAN_DOMAIN, payload)

    def write(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = self.to_dict()
        payload["plan_id"] = self.plan_id()
        target.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n",
                          encoding="utf-8", newline="\n")
        return target

    @classmethod
    def load(cls, path: str | Path) -> "StagePlanV1":
        source = Path(path)
        try:
            data = json.loads(source.read_text(encoding="utf-8"))
        except OSError as exc:
            raise C.DataQualityError(f"stage plan: cannot read {source}: {exc}") from None
        except ValueError as exc:
            raise C.DataQualityError(f"stage plan: {source} is not valid JSON: {exc}") from None
        return cls.from_dict(data)


def stage_spec_id(*, source_group: str, horn_mesh_sha256: str,
                  cabinet: Mapping[str, float], cabinet_overrides: Mapping[str, float],
                  driver: Mapping[str, Any],
                  full_domain_group: str | None = None) -> str:
    """Deterministic identity of the stage *spec* (cabinet + overrides + driver + source).

    Mirrors the freeze's ``spec_id`` field: the same concrete BL spec must always hash to
    the same value, and a driver/box/override edit must move it.  Prose-only driver keys
    (``notes``, ``t_s``) are included deliberately: they are part of what was declared.
    """
    if not isinstance(source_group, str) or not source_group.strip():
        raise C.DataQualityError("stage spec: source_group must be a non-empty string")
    sha = str(horn_mesh_sha256)
    if not _HEX64.fullmatch(sha):
        raise C.DataQualityError("stage spec: horn_mesh_sha256 must be 64 hex characters")
    payload = {
        "source_group": source_group.strip(),
        "horn_mesh_sha256": sha,
        "cabinet": {k: _finite(cabinet.get(k), f"cabinet.{k}") for k in CABINET_KEYS},
        "cabinet_overrides": {str(k): _finite(v, f"cabinet_overrides.{k}")
                              for k, v in dict(cabinet_overrides).items()},
        "driver": _copy(dict(driver)),
        "full_domain_group": None if full_domain_group is None else str(full_domain_group),
    }
    return C.domain_sha16("system.stage_spec_v1", payload)
