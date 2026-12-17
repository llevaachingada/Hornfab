"""Bounded adapter: W1 leader / design-hash -> two_way_library case (CPU identity + GPU stage/solve).

This file lives in the evidence directory, not in ``hornlab_search/``. It edits no production
module. It reuses the production library's own mesh merge / solve functions
(``tools/system/two_way_library.py``) and the existing run/design discoverer
(``hornlab_search.system.horn_full_domain.discover_asset``); it does not re-implement a mesher,
solver or generator.

Purpose (PLAN 2026-12-11, J2/J5/J6):

* map ``(run dir, design hash)`` -> one library case entry;
* stage/solve the four W1 leader fixed-pose cases at horn EPW=8
  (LEAD-500 / LEAD-420 x 10in / 12in);
* skip a case already solved with the same identity;
* verify case/mesh/EPW/pose identity and refuse ambiguity;
* support the frozen J6 pose offsets as **declared research offsets**, never a product pose.

Frozen identity and pose rules are in ``PREREGISTRATION.md`` next to this file. The J5
``additional`` path names its exact run with ``--run-name`` (not ``--run``), so a night preflight
does not mistake the run basename for a run-directory path. No GPU solve is started by importing or
by the ``verify``/``map``/``list`` actions; only ``solve`` (and ``pose-sweep --solve``) call the
solver, and they require ``HORNLAB_GPU_LOCK=refuse``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
RUNS_ROOT = ROOT / "runs"
BASE_LIBRARY = ROOT / "system_runs" / "two_way_library"
LEADER_LIBRARY = ROOT / "system_runs" / "campaign_home_2026-12-11_epw8"

#: Horn mesh refinement for the leader cases (PLAN J2/J3) and the library cabinet density.
HORN_EPW = 8.0
CABINET_EPW = 6.0
F_MAX_HZ = 4000.0
GAP_M = 0.020
DISTANCE_M = 10.0

#: Frozen J6 pose offsets (mm, x right / y up, cabinet frame). Not a product pose.
POSE_OFFSETS_MM: tuple[tuple[float, float], ...] = (
    (0.0, 0.0), (25.0, 0.0), (50.0, 0.0), (100.0, 0.0), (0.0, 50.0), (50.0, 50.0),
)

#: Frozen J2 leader identity. Exact run basename + exact 12-hex design hash.
LEADERS: dict[str, dict[str, str]] = {
    "LEAD-500": {"run_name": "20261210T081511Z-screen-cb8e6f", "design_hash": "04d3561b8b20"},
    "LEAD-420": {"run_name": "20261209T204746Z-screen-fad467", "design_hash": "d5f665f17c37"},
}
#: J5 extra W1 designs. Hash-only resolution is ambiguous today (PREREGISTRATION section 2.3); a run
#: hint is mandatory before these can be staged.
W1_ADDITIONAL: dict[str, str] = {"W1-2": "d22f9a6d46cd", "W1-3": "cd7f1fa3199c"}

BOXES: tuple[str, ...] = ("10in", "12in")
DESIGN_HASH_RE = re.compile(r"^[0-9a-f]{12}$")

CASE_SCHEMA = "hornlab-two-way-library-v1"


class DesignResolutionError(RuntimeError):
    """A run/design could not be resolved exactly, or the recipe disagrees with its hash."""


class AmbiguousDesignError(DesignResolutionError):
    """A design hash matched more than one run and no unambiguous hint was supplied."""


class CaseIdentityError(RuntimeError):
    """A staged/solved case does not carry the identity that was requested."""


# --------------------------------------------------------------------------- small helpers


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_json(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise CaseIdentityError(f"{path} is not a JSON object")
    return payload


def _write_json(path: str | Path, payload: Mapping[str, Any]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def _utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def validate_design_hash(design_hash: str) -> str:
    value = str(design_hash)
    if not DESIGN_HASH_RE.match(value):
        raise DesignResolutionError(f"design_hash must be 12 lowercase hex characters, got {value!r}")
    return value


def pose_tuple(pose_offset_mm: Sequence[float]) -> tuple[float, float]:
    values = tuple(float(v) for v in pose_offset_mm)
    if len(values) != 2:
        raise ValueError(f"pose offset needs (dx, dy) mm, got {pose_offset_mm!r}")
    if not all(np.isfinite(v) for v in values):
        raise ValueError(f"pose offset must be finite, got {pose_offset_mm!r}")
    return values  # type: ignore[return-value]


def require_frozen_pose(pose_offset_mm: Sequence[float]) -> tuple[float, float]:
    pose = pose_tuple(pose_offset_mm)
    if pose not in POSE_OFFSETS_MM:
        raise ValueError(
            f"pose {pose!r} is not one of the frozen J6 offsets {POSE_OFFSETS_MM}; "
            "an unlisted pose needs a new dated owner declaration before it can be staged")
    return pose


def case_dir_name(entry_id: str, box: str, pose_offset_mm: Sequence[float] = (0.0, 0.0)) -> str:
    if box not in BOXES:
        raise ValueError(f"box must be one of {BOXES}, got {box!r}")
    dx, dy = pose_tuple(pose_offset_mm)
    base = f"{entry_id}__{box}"
    if (dx, dy) == (0.0, 0.0):
        return base
    return f"{base}__pose_x{dx:g}_y{dy:g}"


# --------------------------------------------------------------------------- run/design identity


@dataclass(frozen=True)
class ResolvedDesign:
    """One saved design resolved from an exact run directory + design hash."""

    run_name: str
    run_dir: Path
    design_hash: str
    design_dir: Path
    design_json: Path
    family: str | None
    params_sha256: str | None
    mesh_path: Path | None
    config_path: Path | None

    def as_dict(self) -> dict[str, Any]:
        return {
            "run_name": self.run_name,
            "run_dir": str(self.run_dir),
            "design_hash": self.design_hash,
            "design_dir": str(self.design_dir),
            "design_json": str(self.design_json),
            "family": self.family,
            "params_sha256": self.params_sha256,
            "mesh_path": None if self.mesh_path is None else str(self.mesh_path),
            "config_path": None if self.config_path is None else str(self.config_path),
        }


def resolve_run_design(runs_root: str | Path, run_name: str, design_hash: str,
                       *, verify_recipe: bool = True, allow_nested: bool = False) -> ResolvedDesign:
    """Resolve ``runs/<run_name>/designs/<design_hash>`` and verify the recorded identity.

    ``run_name`` is an exact basename: a path separator, glob or ``..`` is refused. The saved
    ``design.json`` must record the requested hash; when it also carries a family/params recipe the
    reconstructed ``Design.hash()`` must agree (the same recipe gate ``discover_asset`` applies).
    """
    run = str(run_name)
    if allow_nested:
        # Explicit opt-in (2026-12-14): smoke and benchmark runs live one or more levels below
        # ``runs/``. Only a plain relative POSIX path whose every part is a literal name passes.
        parts = run.split("/")
        if any(not p or p in (".", "..") or any(c in p for c in "\\:*?[]") for p in parts):
            raise DesignResolutionError(
                f"run_name must be a literal path relative to the runs root, got {run_name!r}")
    elif not run or run in (".", "..") or "/" in run or "\\" in run:
        raise DesignResolutionError(f"run_name must be one exact run-directory basename, got {run_name!r}")
    design_hash = validate_design_hash(design_hash)
    run_dir = Path(runs_root) / run
    design_dir = run_dir / "designs" / design_hash
    design_json = design_dir / "design.json"
    if not design_json.is_file():
        raise DesignResolutionError(
            f"no saved design {design_json}; the run/hash pair does not exist in this checkout")
    meta = _read_json(design_json)
    recorded = meta.get("design_hash")
    if recorded != design_hash:
        raise DesignResolutionError(
            f"{design_json} records design_hash {recorded!r}, requested {design_hash!r}")
    family = meta.get("family")
    params = meta.get("params")
    params_sha = None
    if isinstance(params, Mapping):
        blob = json.dumps(params, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        params_sha = hashlib.sha256(blob.encode("utf-8")).hexdigest()
    if verify_recipe and isinstance(family, str) and isinstance(params, Mapping):
        from hornlab_search.types import Design  # read-only import; no mesher needed
        rebuilt = Design(family=family, params=dict(params)).hash()
        if rebuilt != design_hash:
            raise DesignResolutionError(
                f"{design_json} recipe hashes to {rebuilt}, not the recorded {design_hash}; "
                "refusing instead of using a different design")
    return ResolvedDesign(
        run_name=run,
        run_dir=run_dir,
        design_hash=design_hash,
        design_dir=design_dir,
        design_json=design_json,
        family=None if not isinstance(family, str) else family,
        params_sha256=params_sha,
        mesh_path=(design_dir / "mesh.msh") if (design_dir / "mesh.msh").is_file() else None,
        config_path=(run_dir / "config.yaml") if (run_dir / "config.yaml").is_file() else None,
    )


def scan_design_hash(runs_root: str | Path, design_hash: str) -> tuple[ResolvedDesign, ...]:
    """All direct ``runs/<run>/designs/<hash>`` candidates, sorted by run name.

    Only direct run directories are scanned. Nested night/archive trees are provenance and are not
    treated as candidate runs; that is deliberate, so a hash-only lookup cannot silently select a
    copy from a different campaign root.
    """
    design_hash = validate_design_hash(design_hash)
    root = Path(runs_root)
    found: list[ResolvedDesign] = []
    if not root.is_dir():
        return ()
    for child in sorted(root.iterdir(), key=lambda p: p.name):
        if not child.is_dir():
            continue
        design_json = child / "designs" / design_hash / "design.json"
        if not design_json.is_file():
            continue
        try:
            found.append(resolve_run_design(root, child.name, design_hash, verify_recipe=False))
        except DesignResolutionError:
            continue
    return tuple(found)


def resolve_design_hash(runs_root: str | Path, design_hash: str,
                        run_hint: str | None = None) -> ResolvedDesign:
    """Resolve a design hash; refuse ambiguity instead of picking a plausible run.

    PREREGISTRATION section 2.3 records that both J5 hashes currently match more than one run, so a bare
    hash request must fail until the parent supplies an exact ``run_hint``.
    """
    candidates = scan_design_hash(runs_root, design_hash)
    if run_hint:
        hint = str(run_hint).rstrip("/\\")
        exact = [c for c in candidates if c.run_name == hint]
        if len(exact) == 1:
            return exact[0]
        suffix = [c for c in candidates if c.run_dir.as_posix().endswith("/" + hint)]
        if len(suffix) == 1:
            return suffix[0]
        raise AmbiguousDesignError(
            f"design hash {design_hash} has {len(candidates)} candidate run(s) "
            f"{[c.run_name for c in candidates]} and run hint {run_hint!r} does not select "
            "exactly one of them")
    if not candidates:
        raise DesignResolutionError(
            f"design hash {design_hash} matches no direct run under {runs_root}")
    if len(candidates) > 1:
        raise AmbiguousDesignError(
            f"design hash {design_hash} is ambiguous: {[c.run_name for c in candidates]}; "
            "supply an exact --run hint (PREREGISTRATION section 2.3) instead of guessing")
    return candidates[0]


# --------------------------------------------------------------------------- library entry


@dataclass(frozen=True)
class LibraryEntry:
    """One (entry id, run, design hash, box) -> library case mapping."""

    entry_id: str
    run_name: str
    design_hash: str
    box: str
    library_root: Path
    base_library_root: Path

    @property
    def case_dir(self) -> Path:
        return Path(self.library_root) / "cases" / case_dir_name(self.entry_id, self.box)

    def case_dir_for(self, pose_offset_mm: Sequence[float]) -> Path:
        return (Path(self.library_root) / "cases"
                / case_dir_name(self.entry_id, self.box, pose_offset_mm))

    def as_dict(self) -> dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "run_name": self.run_name,
            "design_hash": self.design_hash,
            "box": self.box,
            "library_root": str(self.library_root),
            "base_library_root": str(self.base_library_root),
            "case_dir": str(self.case_dir),
        }


def library_entry(entry_id: str, run_name: str, design_hash: str, box: str,
                  *, library_root: str | Path = LEADER_LIBRARY,
                  base_library_root: str | Path = BASE_LIBRARY) -> LibraryEntry:
    if box not in BOXES:
        raise ValueError(f"box must be one of {BOXES}, got {box!r}")
    validate_design_hash(design_hash)
    return LibraryEntry(
        entry_id=str(entry_id),
        run_name=str(run_name),
        design_hash=str(design_hash),
        box=str(box),
        library_root=Path(library_root),
        base_library_root=Path(base_library_root),
    )


def leader_entry(leader_id: str, box: str, *,
                 library_root: str | Path = LEADER_LIBRARY,
                 base_library_root: str | Path = BASE_LIBRARY) -> LibraryEntry:
    if leader_id not in LEADERS:
        raise ValueError(f"leader must be one of {sorted(LEADERS)}, got {leader_id!r}")
    spec = LEADERS[leader_id]
    return library_entry(leader_id, spec["run_name"], spec["design_hash"], box,
                         library_root=library_root, base_library_root=base_library_root)


def additional_entry(entry_id: str, box: str, *, run_name: str,
                     library_root: str | Path = LEADER_LIBRARY,
                     base_library_root: str | Path = BASE_LIBRARY) -> LibraryEntry:
    """J5 W1 #2/#3: hash is frozen, the exact run must be supplied (ambiguity is real)."""
    if entry_id not in W1_ADDITIONAL:
        raise ValueError(f"entry_id must be one of {sorted(W1_ADDITIONAL)}, got {entry_id!r}")
    return library_entry(entry_id, run_name, W1_ADDITIONAL[entry_id], box,
                         library_root=library_root, base_library_root=base_library_root)


# --------------------------------------------------------------------------- case identity


@dataclass(frozen=True)
class CaseIdentity:
    """Read-only identity verdict for one staged/solved library case."""

    ok: bool
    tokens: tuple[str, ...]
    case_dir: Path
    record: Mapping[str, Any] | None
    mesh_sha256: str | None
    fields_sha256: str | None
    pose_offset_mm: tuple[float, float]
    horn_epw: float | None
    cabinet_epw: float | None
    mixed_epw: bool
    solved: bool
    details: Mapping[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "tokens": list(self.tokens),
            "case_dir": str(self.case_dir),
            "record": None if self.record is None else dict(self.record),
            "mesh_sha256": self.mesh_sha256,
            "fields_sha256": self.fields_sha256,
            "pose_offset_mm": [float(v) for v in self.pose_offset_mm],
            "horn_epw": self.horn_epw,
            "cabinet_epw": self.cabinet_epw,
            "mixed_epw": self.mixed_epw,
            "solved": self.solved,
            "details": dict(self.details),
        }


def _cabinet_sha_proven(base_library_root: Path, library_root: Path, box: str) -> tuple[bool, str]:
    base = Path(base_library_root) / "cabinets" / box / "exterior.msh"
    copied = Path(library_root) / "cabinets" / box / "exterior.msh"
    if not base.is_file():
        return False, f"base cabinet missing: {base}"
    if not copied.is_file():
        return False, f"staged cabinet missing: {copied}"
    base_sha, copied_sha = sha256_file(base), sha256_file(copied)
    if base_sha != copied_sha:
        return False, f"staged cabinet sha {copied_sha} != base {base_sha}"
    return True, f"cabinet copied byte-identically from {base}"


def verify_case_identity(case_dir: str | Path, entry: LibraryEntry,
                         pose_offset_mm: Sequence[float] = (0.0, 0.0),
                         *, require_solved: bool = False,
                         expected_box_parameters: Mapping[str, Any] | None = None) -> CaseIdentity:
    """Verify the complete case identity without a solver or mesher.

    Checks: schema, entry/design/box, box parameters, pose record, merged mesh sha (record and
    sidecar), mesh metadata, EPW declaration (horn 8 / cabinet 6, old-style cases proven by the
    copied cabinet sha), and optionally the solved fields' shapes/axes.
    """
    case_dir = Path(case_dir)
    pose = pose_tuple(pose_offset_mm)
    tokens: list[str] = []
    details: dict[str, Any] = {}
    record: dict[str, Any] | None = None
    case_json = case_dir / "case.json"
    mesh_path = case_dir / "mesh.msh"
    fields_path = case_dir / "fields.npz"
    mesh_sha = sha256_file(mesh_path) if mesh_path.is_file() else None
    fields_sha = sha256_file(fields_path) if fields_path.is_file() else None
    pose_recorded: tuple[float, float] = (0.0, 0.0)
    horn_epw = cabinet_epw = None
    mixed = False
    solved = False

    if not case_json.is_file():
        tokens.append("CASE_RECORD_MISSING")
    else:
        record = _read_json(case_json)
        if record.get("schema") != CASE_SCHEMA:
            tokens.append("CASE_SCHEMA")
        if str(record.get("horn") or "") != entry.entry_id:
            tokens.append("ENTRY_ID_MISMATCH")
        if str(record.get("design_hash") or "") != entry.design_hash:
            tokens.append("DESIGN_HASH_MISMATCH")
        if str(record.get("box") or "") != entry.box:
            tokens.append("BOX_MISMATCH")
        declared_distance = record.get("distance_m")
        if declared_distance is None:
            # lib.build() (the older installed_campaign.py stage path) does not write the
            # observation distance; the solve uses the library constant and writes it afterwards.
            if record.get("status") == "built":
                details["distance_source"] = "library_constant_10m"
            else:
                tokens.append("DISTANCE_MISMATCH")
        elif float(declared_distance) != DISTANCE_M:
            tokens.append("DISTANCE_MISMATCH")

        declared_pose = record.get("pose_offset_mm")
        if declared_pose is None:
            if pose != (0.0, 0.0):
                tokens.append("POSE_UNRECORDED")
            else:
                details["pose_source"] = "absent_default_base"
        else:
            try:
                pose_recorded = pose_tuple(declared_pose)
            except (TypeError, ValueError):
                tokens.append("POSE_MALFORMED")
            else:
                if pose_recorded != pose:
                    tokens.append("POSE_MISMATCH")
                details["pose_source"] = "recorded"

        horn_epw = record.get("horn_epw")
        cabinet_epw = record.get("cabinet_epw")
        scalar_epw = record.get("elements_per_wavelength")
        if horn_epw is not None and float(horn_epw) != HORN_EPW:
            tokens.append("HORN_EPW_MISMATCH")
        if cabinet_epw is not None and float(cabinet_epw) != CABINET_EPW:
            tokens.append("EPW_IDENTITY_FALSE")
        if horn_epw is not None and cabinet_epw is not None:
            mixed = float(horn_epw) != float(cabinet_epw)
        elif horn_epw is not None and float(horn_epw) == HORN_EPW:
            # Older installed_campaign.py case: the copied cabinet sha proves the cabinet surface.
            proven, detail = _cabinet_sha_proven(entry.base_library_root, entry.library_root,
                                                 entry.box)
            details["cabinet_epw_proof"] = detail
            if proven:
                cabinet_epw = CABINET_EPW
                mixed = True
            else:
                tokens.append("EPW_IDENTITY_UNRECORDED")
        else:
            tokens.append("EPW_IDENTITY_UNRECORDED")
        if scalar_epw is not None and not np.isclose(float(scalar_epw), HORN_EPW) \
                and not np.isclose(float(scalar_epw), CABINET_EPW):
            tokens.append("ELEMENTS_PER_WAVELENGTH_UNRECOGNIZED")

        mesh = record.get("mesh") if isinstance(record.get("mesh"), Mapping) else {}
        recorded_mesh_sha = mesh.get("sha256") if isinstance(mesh, Mapping) else None
        if mesh_sha is None:
            tokens.append("MESH_MISSING")
        elif recorded_mesh_sha != mesh_sha:
            tokens.append("MESH_SHA_MISMATCH")
        sidecar = case_dir / "mesh.sha256"
        if sidecar.is_file():
            try:
                sidecar_value = sidecar.read_text(encoding="utf-8").strip()
            except OSError:
                tokens.append("MESH_SIDECAR_UNREADABLE")
            else:
                if sidecar_value != mesh_sha:
                    tokens.append("MESH_SIDECAR_MISMATCH")
        meta_path = case_dir / "mesh_meta.json"
        if meta_path.is_file() and isinstance(mesh, Mapping):
            meta = _read_json(meta_path)
            meta_tags = (meta.get("summary") or {}).get("tags")
            declared_tags = mesh.get("tags")
            if isinstance(meta_tags, Mapping) and isinstance(declared_tags, Mapping):
                if {str(k): int(v) for k, v in meta_tags.items()} != \
                        {str(k): int(v) for k, v in declared_tags.items()}:
                    tokens.append("MESH_TAG_MISMATCH")
        box_parameters = record.get("box_parameters")
        details["box_parameters_present"] = isinstance(box_parameters, Mapping)
        if expected_box_parameters is not None:
            if not isinstance(box_parameters, Mapping):
                tokens.append("BOX_PARAMETERS_MISSING")
            elif {str(k): float(v) for k, v in box_parameters.items()} != \
                    {str(k): float(v) for k, v in expected_box_parameters.items()}:
                tokens.append("BOX_PARAMETERS_MISMATCH")

        solved = record.get("status") == "solved"
        if require_solved and not solved:
            tokens.append("CASE_NOT_SOLVED")
        if require_solved and not fields_path.is_file():
            tokens.append("FIELDS_MISSING")
        if fields_path.is_file():
            try:
                arrays = np.load(fields_path)
                pressure = np.asarray(arrays["pressure"])
                freqs = np.asarray(arrays["freqs_hz"], dtype=float)
                angles = np.asarray(arrays["angles_deg"], dtype=float)
                tags = tuple(int(t) for t in arrays["channel_tags"])
                details["fields"] = {
                    "pressure_shape": list(pressure.shape),
                    "pressure_dtype": str(pressure.dtype),
                    "n_freqs": int(freqs.size),
                    "n_angles": int(angles.size),
                    "channel_tags": list(tags),
                }
                if pressure.shape != (51, 3, 2, 73):
                    tokens.append("FIELD_SHAPE")
                if tags != (2, 3, 4):
                    tokens.append("CHANNEL_TAGS")
                if freqs.size != int(record.get("frequencies") or 0):
                    tokens.append("FREQUENCY_COUNT_MISMATCH")
                if angles.size != 73 or not np.any(np.abs(angles) < 1e-12):
                    tokens.append("ANGLE_GRID")
                if not np.iscomplexobj(pressure):
                    tokens.append("PHASE_UNAVAILABLE")
                if not np.all(np.isfinite(freqs)) or np.any(np.diff(freqs) <= 0.0):
                    tokens.append("FREQUENCY_GRID")
            except (OSError, KeyError, ValueError) as exc:
                tokens.append("FIELDS_UNREADABLE")
                details["fields_error"] = str(exc)
        elif solved:
            tokens.append("FIELDS_MISSING")
        details["solution_seconds"] = record.get("seconds")
        details["dofs"] = record.get("dofs")

    if mesh_path.is_file() and record is not None:
        mesh = record.get("mesh") if isinstance(record.get("mesh"), Mapping) else {}
        details["mesh"] = {
            "sha256": mesh_sha,
            "declared_sha256": mesh.get("sha256") if isinstance(mesh, Mapping) else None,
            "triangles": mesh.get("triangles") if isinstance(mesh, Mapping) else None,
        }

    return CaseIdentity(
        ok=not tokens,
        tokens=tuple(tokens),
        case_dir=case_dir,
        record=record,
        mesh_sha256=mesh_sha,
        fields_sha256=fields_sha,
        pose_offset_mm=pose,
        horn_epw=None if horn_epw is None else float(horn_epw),
        cabinet_epw=None if cabinet_epw is None else float(cabinet_epw),
        mixed_epw=bool(mixed),
        solved=bool(solved),
        details=details,
    )


def solve_decision(case_dir: str | Path, entry: LibraryEntry,
                   pose_offset_mm: Sequence[float] = (0.0, 0.0),
                   *, expected_box_parameters: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Return the skip/stage/solve decision for one case, with the identity verdict."""
    identity = verify_case_identity(case_dir, entry, pose_offset_mm, require_solved=False,
                                    expected_box_parameters=expected_box_parameters)
    has_fields = (Path(case_dir) / "fields.npz").is_file()
    if has_fields and not identity.solved:
        return {"action": "refuse",
                "reason": "fields.npz exists but the case record is not solved; "
                          "refusing to overwrite a partial solve",
                "identity": identity.as_dict()}
    if identity.ok and identity.solved and has_fields:
        return {"action": "skip", "reason": "already solved with the same identity",
                "identity": identity.as_dict()}
    if identity.ok:
        return {"action": "solve", "reason": "staged identity verified; no solved fields",
                "identity": identity.as_dict()}
    if not Path(case_dir).exists():
        return {"action": "stage", "reason": "case absent", "identity": identity.as_dict()}
    return {"action": "refuse", "reason": "existing case identity mismatch",
            "identity": identity.as_dict()}


# --------------------------------------------------------------------------- stage (native)

def _library_module():
    from tools.system import two_way_library as lib  # read-only reuse
    return lib


def _ensure_cabinet(lib, box: str, library_root: Path, base_library_root: Path) -> tuple[Path, str]:
    base = Path(base_library_root) / "cabinets" / box / "exterior.msh"
    if not base.is_file():
        raise CaseIdentityError(f"base library cabinet missing: {base}")
    target = Path(library_root) / "cabinets" / box / "exterior.msh"
    base_sha = sha256_file(base)
    if target.is_file():
        if sha256_file(target) != base_sha:
            raise CaseIdentityError(f"staged cabinet {target} differs from the base library {base}")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(base, target)
    if sha256_file(target) != base_sha:
        raise CaseIdentityError(f"cabinet copy failed identity: {target}")
    return target, base_sha


def _build_horn_mesh(lib, entry: LibraryEntry) -> tuple[Path, dict[str, Any]]:
    """Build (or reuse) the mirrored full horn mesh at HORN_EPW. Native mesher only."""
    from dataclasses import replace

    from hornlab_search.config import load_config, mesh_spec
    from hornlab_search.mesh.build import build_mesh
    from hornlab_search.system.horn_full_domain import discover_asset

    folder = Path(entry.library_root) / "horns" / f"{entry.entry_id}_{entry.design_hash}"
    mesh_path = folder / "mesh.msh"
    meta_path = folder / "horn_meta.json"
    if mesh_path.is_file() and meta_path.is_file():
        meta = _read_json(meta_path)
        if (meta.get("entry_id") == entry.entry_id
                and meta.get("design_hash") == entry.design_hash
                and meta.get("run_name") == entry.run_name
                and np.isclose(float(meta.get("horn_epw", -1.0)), HORN_EPW)
                and meta.get("mesh_sha256") == sha256_file(mesh_path)):
            return mesh_path, meta

    asset = discover_asset(RUNS_ROOT, entry.run_name, entry.design_hash)
    cfg = load_config(asset.config_path)
    spec = replace(mesh_spec("screen", cfg), epw=HORN_EPW, f_max_hz=F_MAX_HZ, quadrants="1")
    built = build_mesh(asset.design, spec, cfg, folder / "quarter", mode="screen")
    points, tris, tags = lib.read_mesh(Path(built.path))
    stored = lib.read_mesh(asset.mesh_path)[0]
    for limit in (np.min, np.max):
        delta = float(np.max(np.abs(limit(points, axis=0) - limit(stored, axis=0))))
        if delta > 0.002:
            raise CaseIdentityError(
                f"{entry.entry_id}: rebuilt horn bounds differ from the stored mesh by "
                f"{delta * 1e3:.2f} mm (> 2 mm); refusing a different macroscopic horn")
    lib.write_mesh(mesh_path, *lib.mirror_quarter(points, tris, tags))
    meta = {
        "schema": "sys_block.library_leaders.horn_mesh.v1",
        "entry_id": entry.entry_id,
        "run_name": entry.run_name,
        "design_hash": entry.design_hash,
        "horn_epw": HORN_EPW,
        "f_max_hz": F_MAX_HZ,
        "mesh_sha256": sha256_file(mesh_path),
        "stored_quarter_mesh_sha256": sha256_file(asset.mesh_path),
        "n_triangles": int(len(tris)),
        "created_utc": _utc_now(),
    }
    _write_json(meta_path, meta)
    return mesh_path, meta


def _merge_and_record(lib, entry: LibraryEntry, box: str, pose: tuple[float, float],
                      horn_mesh: Path, horn_meta: Mapping[str, Any],
                      cabinet_mesh: Path, cabinet_sha: str) -> Path:
    """Merge the horn and cabinet at the declared pose and write the case record."""
    case_dir = entry.case_dir_for(pose)
    if case_dir.exists() and (case_dir / "fields.npz").exists():
        raise CaseIdentityError(
            f"{case_dir} already holds a solved field; refusing to overwrite a solve")
    case_dir.mkdir(parents=True, exist_ok=True)
    points = lib.read_mesh(horn_mesh)[0]
    box_parameters = dict(lib.BOXES[box])
    top = float(box_parameters["height_m"]) / 2.0
    nominal_y = top + GAP_M - float(points[:, 1].min())
    nominal_shift = np.array([0.0, nominal_y, -float(points[:, 2].max())], dtype=float)
    shift = nominal_shift + np.array([pose[0] / 1e3, pose[1] / 1e3, 0.0])
    info = lib.merge(horn_mesh, cabinet_mesh, shift, case_dir / "mesh.msh")
    record = {
        "schema": CASE_SCHEMA,
        "horn": entry.entry_id,
        "design_hash": entry.design_hash,
        "leader_run": entry.run_name,
        "title": f"{entry.entry_id} ({entry.run_name}/{entry.design_hash})",
        "box": box,
        "box_parameters": box_parameters,
        "horn_translation_m": [float(v) for v in shift],
        "horn_translation_nominal_m": [float(v) for v in nominal_shift],
        "frame_origin_m": [0.0, float(nominal_y), 0.0],
        "cone_center_m": [0.0, float(box_parameters["driver_y_m"]), 0.0],
        "port_center_m": [0.0, float(box_parameters["port_y_m"]), 0.0],
        "mesh": info,
        "f_max_hz": F_MAX_HZ,
        "elements_per_wavelength": HORN_EPW,
        "horn_epw": HORN_EPW,
        "cabinet_epw": CABINET_EPW,
        "mixed_epw": True,
        "epw_note": ("horn mesh at EPW=8; the cabinet surface is the library's EPW=6 mesh, "
                     "reused byte-identically; elements_per_wavelength names the horn mesh"),
        "horn_mesh_path": str(horn_mesh),
        "horn_mesh_sha256": str(horn_meta["mesh_sha256"]),
        "cabinet_mesh_path": str(cabinet_mesh),
        "cabinet_mesh_sha256": cabinet_sha,
        "pose_offset_mm": [float(pose[0]), float(pose[1])],
        "pose_label": "fixed_pose_control",
        "pose_research_only": True,
        "not_a_product_pose": True,
        "pose_declaration": "declared research offset; not a product pose",
        "staged_by": "docs/evidence/sys_block_2026-12-11/library_leaders.py",
        "staged_utc": _utc_now(),
        "status": "built",
    }
    _write_json(case_dir / "case.json", record)
    (case_dir / "mesh.sha256").write_text(str(info["sha256"]) + "\n", encoding="utf-8")
    return case_dir


def stage_case(entry: LibraryEntry, pose_offset_mm: Sequence[float] = (0.0, 0.0)
               ) -> dict[str, Any]:
    """Stage one case (no GPU). Reuses the library merge; builds the horn at EPW=8."""
    pose = require_frozen_pose(pose_offset_mm)
    lib = _library_module()
    case_dir = entry.case_dir_for(pose)
    if case_dir.exists():
        identity = verify_case_identity(case_dir, entry, pose,
                                        expected_box_parameters=lib.BOXES[entry.box])
        if identity.ok:
            return {"action": "stage", "skipped": True, "case_dir": str(case_dir),
                    "identity": identity.as_dict()}
        # An existing partial mesh may be rebuilt only when it carries no solved field.
        if (case_dir / "fields.npz").exists():
            raise CaseIdentityError(
                f"{case_dir} already holds fields and its identity is invalid: "
                f"{list(identity.tokens)}; refusing")
        case_dir = _merge_and_record(
            lib, entry, entry.box, pose,
            *_rebuild_existing(entry, pose))
    else:
        cabinet_mesh, cabinet_sha = _ensure_cabinet(
            lib, entry.box, entry.library_root, entry.base_library_root)
        horn_mesh, horn_meta = _build_horn_mesh(lib, entry)
        case_dir = _merge_and_record(lib, entry, entry.box, pose,
                                     horn_mesh, horn_meta, cabinet_mesh, cabinet_sha)
    identity = verify_case_identity(case_dir, entry, pose,
                                    expected_box_parameters=lib.BOXES[entry.box])
    if not identity.ok:
        raise CaseIdentityError(
            f"{case_dir} failed identity after staging: {list(identity.tokens)}")
    return {"action": "stage", "skipped": False, "case_dir": str(case_dir),
            "identity": identity.as_dict()}


def _rebuild_existing(entry: LibraryEntry, pose: tuple[float, float]):
    lib = _library_module()
    cabinet_mesh, cabinet_sha = _ensure_cabinet(
        lib, entry.box, entry.library_root, entry.base_library_root)
    horn_mesh, horn_meta = _build_horn_mesh(lib, entry)
    return horn_mesh, horn_meta, cabinet_mesh, cabinet_sha


def _solve_case_dir(lib, case_dir: Path) -> dict[str, Any]:
    """Run the library's own solve_mesh for one (possibly posed) case directory."""
    record = _read_json(case_dir / "case.json")
    response, seconds = lib.solve_mesh(
        case_dir / "mesh.msh", record["mesh"], lib.frequencies(),
        record["frame_origin_m"], DISTANCE_M)
    tmp = case_dir / "fields.partial.npz"
    np.savez_compressed(
        tmp,
        freqs_hz=response.freqs_hz,
        angles_deg=response.h_angles_deg,
        channel_tags=np.array(response.channel_tags),
        pressure=response.channel_pressure.astype(np.complex64),
        balloon_dirs=response.balloon_dirs,
        balloon_pressure=response.channel_sphere_pressure.astype(np.complex64),
        impedance=response.impedance_matrix,
    )
    tmp.replace(case_dir / "fields.npz")
    record.update(
        status="solved",
        seconds=round(seconds, 1),
        distance_m=DISTANCE_M,
        dofs=response.n_dof,
        tag_areas_m2={str(k): v for k, v in response.tag_areas_m2.items()},
        frequencies=len(response.freqs_hz),
        drive=("one surface at a time, unit axial ACCELERATION (solver basis); "
               "multiply by -i*omega for unit velocity"),
        solver_meta={k: response.meta.get(k) for k in
                     ("cuda_fused", "source_motion", "spl_reference", "angle_convention",
                      "balloon_layout")},
        solved_utc=_utc_now(),
    )
    _write_json(case_dir / "case.json", record)
    return record


def solve_case(entry: LibraryEntry, pose_offset_mm: Sequence[float] = (0.0, 0.0)
               ) -> dict[str, Any]:
    """Stage if needed, then solve one case. Requires HORNLAB_GPU_LOCK=refuse."""
    if os.environ.get("HORNLAB_GPU_LOCK") != "refuse":
        raise RuntimeError(
            "refusing to start a GPU solve without HORNLAB_GPU_LOCK=refuse "
            "(PLAN abort/GPU hygiene rule)")
    pose = require_frozen_pose(pose_offset_mm)
    lib = _library_module()
    decision = solve_decision(entry.case_dir_for(pose), entry, pose,
                              expected_box_parameters=lib.BOXES[entry.box])
    if decision["action"] == "refuse":
        raise CaseIdentityError(
            f"{entry.case_dir_for(pose)} identity mismatch: "
            f"{decision['identity']['tokens']}; refusing")
    if decision["action"] == "skip":
        return {"action": "solve", "skipped": True, "case_dir": str(entry.case_dir_for(pose)),
                "identity": decision["identity"]}
    staged = stage_case(entry, pose)
    case_dir = Path(staged["case_dir"])
    previous = lib.LIBRARY
    try:
        lib.LIBRARY = Path(entry.library_root)
        record = _solve_case_dir(lib, case_dir)
    finally:
        lib.LIBRARY = previous
    identity = verify_case_identity(case_dir, entry, pose, require_solved=True,
                                    expected_box_parameters=lib.BOXES[entry.box])
    if not identity.ok:
        raise CaseIdentityError(
            f"{case_dir} failed identity after solve: {list(identity.tokens)}")
    return {"action": "solve", "skipped": False, "case_dir": str(case_dir),
            "seconds": record.get("seconds"), "identity": identity.as_dict()}


# --------------------------------------------------------------------------- CLI


def _all_entries(library_root: Path, base_library_root: Path) -> list[LibraryEntry]:
    return [leader_entry(leader, box, library_root=library_root,
                         base_library_root=base_library_root)
            for leader in sorted(LEADERS) for box in BOXES]


def _parse_pose(args) -> tuple[float, float]:
    return pose_tuple((float(args.pose_x_mm), float(args.pose_y_mm)))


def _cmd_list(args) -> int:
    lib = _library_module()
    entries = _all_entries(Path(args.library_root), Path(args.base_library_root))
    rows = []
    for entry in entries:
        identity = verify_case_identity(entry.case_dir, entry, (0.0, 0.0),
                                        expected_box_parameters=lib.BOXES[entry.box])
        rows.append({"entry": entry.as_dict(), "identity": identity.as_dict()})
    print(json.dumps({"cases": rows}, indent=2, sort_keys=True))
    return 0


def _cmd_verify(args) -> int:
    entry = leader_entry(args.leader, args.box, library_root=args.library_root,
                         base_library_root=args.base_library_root)
    pose = _parse_pose(args)
    lib = _library_module()
    identity = verify_case_identity(entry.case_dir_for(pose), entry, pose,
                                    require_solved=bool(args.require_solved),
                                    expected_box_parameters=lib.BOXES[args.box])
    print(json.dumps(identity.as_dict(), indent=2, sort_keys=True))
    return 0 if identity.ok else 1


def _cmd_map(args) -> int:
    if args.design_hash:
        resolved = resolve_design_hash(RUNS_ROOT, args.design_hash, args.run)
        print(json.dumps(resolved.as_dict(), indent=2, sort_keys=True))
        return 0
    entry = leader_entry(args.leader, args.box, library_root=args.library_root,
                         base_library_root=args.base_library_root)
    resolved = resolve_run_design(RUNS_ROOT, entry.run_name, entry.design_hash)
    print(json.dumps({"entry": entry.as_dict(), "resolved": resolved.as_dict()},
                     indent=2, sort_keys=True))
    return 0


def _cmd_stage(args) -> int:
    entry = leader_entry(args.leader, args.box, library_root=args.library_root,
                         base_library_root=args.base_library_root)
    result = stage_case(entry, _parse_pose(args))
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


def _cmd_solve(args) -> int:
    entry = leader_entry(args.leader, args.box, library_root=args.library_root,
                         base_library_root=args.base_library_root)
    result = solve_case(entry, _parse_pose(args))
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


def _cmd_pose_sweep(args) -> int:
    entry = leader_entry(args.leader, args.box, library_root=args.library_root,
                         base_library_root=args.base_library_root)
    results = []
    for pose in POSE_OFFSETS_MM:
        if args.solve:
            results.append(solve_case(entry, pose))
        else:
            results.append(stage_case(entry, pose))
    print(json.dumps({"poses": [list(p) for p in POSE_OFFSETS_MM], "results": results},
                     indent=2, sort_keys=True))
    return 0


def _cmd_additional(args) -> int:
    entry = additional_entry(args.entry, args.box, run_name=args.run_name,
                             library_root=args.library_root,
                             base_library_root=args.base_library_root)
    resolved = resolve_run_design(RUNS_ROOT, entry.run_name, entry.design_hash)
    result = solve_case(entry, _parse_pose(args)) if args.solve else stage_case(entry, _parse_pose(args))
    print(json.dumps({"entry": entry.as_dict(), "resolved": resolved.as_dict(),
                      "result": result}, indent=2, sort_keys=True))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--library-root", default=str(LEADER_LIBRARY))
    parser.add_argument("--base-library-root", default=str(BASE_LIBRARY))
    sub = parser.add_subparsers(dest="action", required=True)

    p_list = sub.add_parser("list", help="list the four frozen leader cases and their identity")
    p_list.set_defaults(func=_cmd_list)

    p_verify = sub.add_parser("verify", help="verify one case identity (no solver)")
    p_verify.add_argument("--leader", required=True, choices=sorted(LEADERS))
    p_verify.add_argument("--box", required=True, choices=BOXES)
    p_verify.add_argument("--pose-x-mm", type=float, default=0.0)
    p_verify.add_argument("--pose-y-mm", type=float, default=0.0)
    p_verify.add_argument("--require-solved", action="store_true")
    p_verify.set_defaults(func=_cmd_verify)

    p_map = sub.add_parser("map", help="map (run, design hash) or a hash to a saved design")
    p_map.add_argument("--leader", choices=sorted(LEADERS))
    p_map.add_argument("--box", choices=BOXES, default="12in")
    p_map.add_argument("--design-hash")
    p_map.add_argument("--run", help="exact run hint; mandatory when a hash is ambiguous")
    p_map.set_defaults(func=_cmd_map)

    p_stage = sub.add_parser("stage", help="stage one case (native mesh, no GPU solve)")
    p_stage.add_argument("--leader", required=True, choices=sorted(LEADERS))
    p_stage.add_argument("--box", required=True, choices=BOXES)
    p_stage.add_argument("--pose-x-mm", type=float, default=0.0)
    p_stage.add_argument("--pose-y-mm", type=float, default=0.0)
    p_stage.set_defaults(func=_cmd_stage)

    p_solve = sub.add_parser("solve", help="stage if needed and solve one case (GPU)")
    p_solve.add_argument("--leader", required=True, choices=sorted(LEADERS))
    p_solve.add_argument("--box", required=True, choices=BOXES)
    p_solve.add_argument("--pose-x-mm", type=float, default=0.0)
    p_solve.add_argument("--pose-y-mm", type=float, default=0.0)
    p_solve.set_defaults(func=_cmd_solve)

    p_sweep = sub.add_parser("pose-sweep", help="frozen J6 pose list; stage by default")
    p_sweep.add_argument("--leader", default="LEAD-500", choices=sorted(LEADERS))
    p_sweep.add_argument("--box", default="12in", choices=BOXES)
    p_sweep.add_argument("--solve", action="store_true",
                         help="solve each pose (GPU; requires HORNLAB_GPU_LOCK=refuse)")
    p_sweep.set_defaults(func=_cmd_pose_sweep)

    p_add = sub.add_parser("additional", help="J5 W1 #2/#3 by frozen hash + exact run",
                           allow_abbrev=False)
    p_add.add_argument("--entry", required=True, choices=sorted(W1_ADDITIONAL))
    p_add.add_argument("--box", default="12in", choices=BOXES)
    p_add.add_argument("--run-name", required=True,
                       help="exact run directory basename; hash-only is ambiguous")
    p_add.add_argument("--pose-x-mm", type=float, default=0.0)
    p_add.add_argument("--pose-y-mm", type=float, default=0.0)
    p_add.add_argument("--solve", action="store_true")
    p_add.set_defaults(func=_cmd_additional)

    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (DesignResolutionError, CaseIdentityError, ValueError) as exc:
        print(json.dumps({"error": type(exc).__name__, "detail": str(exc)}),
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
