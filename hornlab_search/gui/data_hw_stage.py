"""Horn + woofer GUI - P6 Boundary Lab action backend (stage / validate / solve).

This module is the single validation point for the three ``hw-*`` Boundary Lab job kinds.
``jobs.build_argv`` calls :func:`stage_argv`, :func:`validate_argv` and :func:`solve_argv`, so the
ranges, enums and allow-lists live here only (never duplicated in JS or in ``jobs.py``).

What comes from where (never invented):

* **Horn meshes** - only the newest closed full-domain cases recorded under
  ``<store>/system/ref_case/horn_full/*/mesh.msh``.  A caller's path is resolved and then checked
  against that allow-list; a path anywhere else is refused before any read.  Physical groups are
  read from the mesh file itself (read-only, ``meshio``), never from a user-supplied string.
* **Stage defaults** - the committed example spec ``examples/systems/two_way_80x50_700_research.yaml``
  parsed by the frozen :func:`hornlab_search.system.contracts.parse_system_spec_dict`.  The example
  carries search *ranges*, so ``--overrides`` stays empty until a concrete shortlisted box is chosen;
  Boundary Lab's provider ``default_source`` is the fallback, exactly as the CLI's ``prepare`` uses it.
* **Pose** - the single resolved 3-D placement is forwarded as ``reference prepare --pose`` (the CLI
  records it verbatim and lets its ``translation_mm`` override ``--translation-mm``).  A pose posted
  as a mapping is written to a store-owned, content-addressed file under ``<store>/stage_poses``
  first; a pose file must resolve inside the store.  The legacy ``translation_z_mm`` path still emits
  ``--translation-mm 0 0 z`` and is reported as legacy.
* **Solve presets** - frequency grids and CPU-time estimates are read from the recorded run
  manifests under ``<store>/system/*/*/run/manifest.json``.  A preset with no recorded run says
  ``estimate unavailable``; no time is fabricated.  The low-band preset (R3) names its documented
  band and log spacing but still reports an unavailable estimate until an LF run exists.
* **Solve authorization** - owner decision 6 is read from the readiness registry.  The environment
  flag ``HORNLAB_GUI_ALLOW_BL_SOLVE=1`` alone is never enough: without a recorded decision the
  launch is refused by name (gate D is unanswered).

No solver, no Boundary Lab import, no GPU.  Everything here is CPU-only argv assembly and
read-only file inspection.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import math
import os
import re
from pathlib import Path
from typing import Any, Mapping

import yaml

from hornlab_search.system import contracts as C
from hornlab_search.system.boundarylab.clearance import DEFAULT_MIN_GAP_M

__all__ = [
    "DECISION_ID",
    "DECISION_REASON",
    "DEFAULT_SPEC_REL",
    "ENV_ALLOW_SOLVE",
    "HORN_SUBDIR",
    "POSE_SUBDIR",
    "SOLVE_PRESETS",
    "TRANSLATION_MM_LIMIT",
    "REQUEST_MODES",
    "StageArgError",
    "authorization_state",
    "build_request",
    "solve_argv",
    "solve_presets",
    "solve_request",
    "stage_argv",
    "stage_options",
    "stage_preview",
    "validate_argv",
    "write_solve_request",
]

#: Same one-component shape every GUI path/key uses.
_KEY_PART = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,120}$")
#: A Boundary Lab vented-source override key (BL itself validates the keyset and ranges).
_OVERRIDE_KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

#: The only folder the GUI may stage a horn from (store-relative).
HORN_SUBDIR = Path("system") / "ref_case" / "horn_full"
#: Store-owned folder where a pose supplied as a *mapping* is materialised before it is
#: forwarded as ``--pose``.  Never a dated evidence directory and never outside the store.
POSE_SUBDIR = Path("stage_poses")
#: Committed example spec that supplies the stage-dialog defaults.
DEFAULT_SPEC_REL = Path("examples/systems/two_way_80x50_700_research.yaml")
#: Readiness registry that records the owner decisions (decision 6 gates GUI solves).
READINESS_REL = Path("docs/research/system_woofer_2026-11-18/readiness.yaml")

#: Exposed translation range for the legacy horn z offset (x/y stay fixed at 0).
TRANSLATION_Z_MIN = -100.0
TRANSLATION_Z_MAX = 200.0
#: Sane cabinet-scale envelope for an explicit dx/dy/dz or a resolved pose translation.
#: A metres-as-millimetres value (369000 mm) is refused instead of being staged.
TRANSLATION_MM_LIMIT = 2000.0
#: A clearance value is not a stage choice: the CLI stage path enforces the R16 1 mm minimum.
#: Kept in stage_options as a note only (senior review 2026-11-20 F5).
#: Allowed solve presets (the GUI shows exactly these; no free-form grid).
SOLVE_PRESETS = ("smoke3", "wide25", "lowband12")

#: Gate D: the flag is only half the requirement.
ENV_ALLOW_SOLVE = "HORNLAB_GUI_ALLOW_BL_SOLVE"
DECISION_ID = 6
DECISION_REASON = "needs owner approval for GUI-started Boundary Lab solves (decision 6)"

#: Preset metadata; the frequency lists themselves are read from the recorded runs.
_PRESET_META: dict[str, dict[str, Any]] = {
    "smoke3": {"label": "Smoke 3 freqs", "band_hz": [250.0, 1100.0],
               "recorded_count": 3},
    "wide25": {"label": "Wide 25 freqs 200-2500 Hz", "band_hz": [200.0, 2500.0],
               "recorded_count": 25},
    "lowband12": {"label": "Low band 12 freqs 20-200 Hz (R3)", "band_hz": [20.0, 200.0],
                  "recorded_count": 12},
}

#: The two independent excitations the reference case records (see reference.py).
_REFERENCE_PORTS = ("vented/voltage", "excitation:horn")


class StageArgError(ValueError):
    """A Boundary Lab action request that must be refused; jobs.py re-raises it as JobError."""


# --------------------------------------------------------------------------- small helpers


def _root(root: str | Path) -> Path:
    return Path(root)


def _store(root: str | Path, store: str | Path | None) -> Path:
    """The literal store path (not resolved): the canonical ``system_runs`` may be a junction."""
    if store is not None:
        return Path(store)
    return _root(root) / "system_runs"


def _store_label(root: str | Path, store: str | Path) -> str:
    """Repo-relative store path when literal-contained, else the absolute store path."""
    st = Path(store)
    try:
        return st.relative_to(Path(root)).as_posix()
    except ValueError:
        return st.as_posix()


def _path_label(root: str | Path, store: str | Path, parts: tuple[str, ...]) -> str:
    """The argv path for a store-relative item, kept readable when the store is in the repo."""
    full = Path(store).joinpath(*parts)
    try:
        return full.relative_to(Path(root)).as_posix()
    except ValueError:
        return full.as_posix()


def _default_experiment_id() -> str:
    return "bl_gui_" + _dt.date.today().strftime("%Y%m%d")


def _float_arg(value: Any, lo: float, hi: float, field: str, default: float | None = 0.0) -> float:
    if value in (None, ""):
        if default is None:
            raise StageArgError(f"{field}: a value is required")
        return float(default)
    if isinstance(value, bool):
        raise StageArgError(f"{field} must be a number")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise StageArgError(f"{field} must be a number") from None
    if not math.isfinite(number) or not lo <= number <= hi:
        raise StageArgError(f"{field} must be in [{lo}, {hi}]")
    return number


def _key_arg(value: Any, field: str, default: str) -> str:
    text = str(default) if value in (None, "") else str(value).strip()
    if not _KEY_PART.fullmatch(text) or ".." in text:
        raise StageArgError(
            f"{field}: must match ^[A-Za-z0-9][A-Za-z0-9_.-]{{0,120}}$ and contain no '..'")
    return text


# --------------------------------------------------------------------------- horn meshes


def _mesh_summary(path: Path) -> tuple[list[str], int]:
    """(sorted 2D physical-group names, triangle count) read from the mesh file itself."""
    import meshio

    mesh = meshio.read(path)
    # gmsh field_data entries are (tag, dimension); the stage runner assigns boundaries only
    # from 2D physical groups, so list exactly those (never a 1D/3D label).
    groups: list[str] = []
    for key, value in (mesh.field_data or {}).items():
        try:
            dimension = int(value[1])
        except (TypeError, IndexError, ValueError):
            dimension = 2
        if dimension == 2:
            groups.append(str(key))
    triangles = sum(int(len(cell.data)) for cell in mesh.cells if cell.type == "triangle")
    return sorted(groups), triangles


def _allowed_base(store: str | Path) -> Path:
    return (Path(store) / HORN_SUBDIR).resolve()


def _resolve_horn_mesh(root: str | Path, store: str | Path, value: Any) -> tuple[Path, Path]:
    """Resolve an allow-listed horn mesh; return (absolute path, store-relative path)."""
    if not isinstance(value, str) or not value.strip():
        raise StageArgError("horn_mesh: an allow-listed full-domain horn mesh is required")
    raw = Path(value.strip())
    candidates = [raw] if raw.is_absolute() else [Path(store) / raw, Path(root) / raw]
    base = _allowed_base(store)
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if not resolved.is_file() or resolved.name != "mesh.msh":
            continue
        if base not in resolved.parents or resolved.parent.parent != base:
            continue
        rel = resolved.relative_to(base)
        return resolved, HORN_SUBDIR / rel
    raise StageArgError(
        f"horn_mesh: not an allow-listed mesh under "
        f"{_store_label(root, Path(store) / HORN_SUBDIR)}/*/mesh.msh: {value!r}")


def _resolve_case(root: str | Path, store: str | Path, value: Any) -> tuple[Path, Path]:
    """Resolve an existing ``<experiment>/<case>`` inside the system store."""
    parts = str(value).strip("/").split("/") if value is not None else []
    if (len(parts) != 2 or not all(_KEY_PART.fullmatch(p) and ".." not in p for p in parts)):
        raise StageArgError("case: expected <experiment>/<case> with safe name components")
    base = (Path(store) / "system").resolve()
    case = (base / parts[0] / parts[1]).resolve()
    if base not in case.parents or not case.is_dir():
        raise StageArgError(f"case: no such case inside the system store: {value!r}")
    return case, Path("system") / parts[0] / parts[1]


# --------------------------------------------------------------------------- poses


_POSE_HEX16 = re.compile(r"^[0-9a-f]{16}$")
_POSE_HEX64 = re.compile(r"^[0-9a-f]{64}$")

#: Payload keys that actually carry a placement.  Anything else translation-shaped is a
#: mistyped input the backend cannot recover, so it is refused instead of ignored.
_ACCEPTED_TRANSLATION_KEYS = ("pose", "dx_mm", "dy_mm", "dz_mm", "translation_z_mm")
_TRANSLATION_TOKEN = re.compile(r"(^|_)(dx|dy|dz|xyz|x|y|z)(_|$)", re.I)


def _refuse_unread_translation_keys(payload: Mapping[str, Any]) -> None:
    """Refuse translation-shaped payload keys this builder does not read.

    A caller that posts the pose-dict key ``translation_mm`` (or another x/y/z offset name)
    would otherwise get a successful preview in which the placement was silently discarded —
    the same class of error as applying a translation twice.  The refusal names the accepted
    alternatives.
    """
    for key in payload:
        name = str(key)
        if name in _ACCEPTED_TRANSLATION_KEYS:
            continue
        low = name.lower()
        if ("translation" in low
                or low in {"x", "y", "z", "dx", "dy", "dz", "offset"}
                or (low.endswith("_mm") and _TRANSLATION_TOKEN.search(low))):
            raise StageArgError(
                f"{name}: unsupported translation input; use pose, dx_mm/dy_mm/dz_mm or "
                "the legacy translation_z_mm (translation_mm is a pose-dict key, not a "
                "stage argument)")



def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _pose_number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise StageArgError(f"pose: {field} must be a finite number")
    number = float(value)
    if not math.isfinite(number) or abs(number) > TRANSLATION_MM_LIMIT:
        raise StageArgError(
            f"pose: {field} must be finite and within +/-{TRANSLATION_MM_LIMIT:g} mm "
            "(a metres-as-mm value is refused)")
    return number


def _mm_text(value: float) -> str:
    """Shortest round-trip decimal text for a millimetre coordinate.

    ``format(x, "g")`` loses precision at six significant figures, which is enough to turn
    a proven 3.000 mm seat clearance into 2.99984 mm (recorded 2026-11-22).  ``repr`` of a
    float is the shortest representation that round-trips, so a pose translation reaches
    the backend unchanged.
    """
    number = float(value)
    if not math.isfinite(number):
        raise StageArgError("translation: a coordinate must be finite")
    if number == int(number) and abs(number) < 1e9:
        return str(int(number))
    return repr(number)


def _pose_translation(data: Mapping[str, Any], label: str) -> tuple[float, float, float]:
    """The pose's three-component translation, checked against its own dx/dy/dz fields."""
    translation = data.get("translation_mm")
    if not isinstance(translation, (list, tuple)) or len(translation) != 3:
        raise StageArgError(
            f"{label}: translation_mm must carry three numbers, got {translation!r}")
    t = tuple(_pose_number(v, "translation_mm") for v in translation)
    for key, expected in zip(("dx_mm", "dy_mm", "dz_mm"), t):
        if key not in data:
            raise StageArgError(f"{label}: missing {key}")
        value = _pose_number(data[key], key)
        if abs(value - expected) > 1e-6:
            raise StageArgError(
                f"{label}: {key}={value:g} disagrees with translation_mm {expected:g}")
    return t


def _validate_pose_payload(data: Any, *, label: str) -> dict[str, Any]:
    """Reject anything that is not a complete, legal ``AssemblyPose.to_dict()`` payload."""
    if not isinstance(data, Mapping):
        raise StageArgError(
            f"{label}: a resolved AssemblyPose JSON object is required, got "
            f"{type(data).__name__}")
    payload = dict(data)
    if payload.get("kind") != "horn_cabinet_pose_v1":
        raise StageArgError(
            f"{label}: kind must be 'horn_cabinet_pose_v1', got {payload.get('kind')!r}")
    gid = payload.get("geometry_id")
    if not isinstance(gid, str) or not _POSE_HEX16.fullmatch(gid):
        raise StageArgError(
            f"{label}: geometry_id {gid!r} is not a 16-hex AssemblyPose identity; a "
            "hand-written pose is refused (resolve it with tools/system/pose.py)")
    _pose_translation(payload, label)
    if payload.get("legal") is not True:
        raise StageArgError(f"{label}: the pose is not legal; an illegal pose is never staged")
    clearance = payload.get("clearance")
    status = clearance.get("status") if isinstance(clearance, Mapping) else None
    if status != "PASS":
        raise StageArgError(
            f"{label}: pose clearance status is {status!r}, not 'PASS'; the exact "
            "horn-vs-cabinet clearance must be proven before staging")
    sha = payload.get("horn_mesh_sha256")
    if not isinstance(sha, str) or not _POSE_HEX64.fullmatch(sha):
        raise StageArgError(f"{label}: horn_mesh_sha256 must be a 64-hex SHA-256")
    return payload


def _materialise_pose(store: str | Path, data: Mapping[str, Any]) -> tuple[str, ...]:
    """Write a mapping pose to a store-owned, content-addressed file; return its parts.

    ``reference prepare --pose <path>`` records the pose verbatim, so the pose must be a
    real file rather than an inline dict.  The name carries the pose geometry id and a
    content digest, so two poses that differ only in a check input (the driver-frame
    solid) can never overwrite each other.  Nothing is written outside the store.
    """
    base = (Path(store) / POSE_SUBDIR).resolve()
    store_root = Path(store).resolve()
    if base != store_root and store_root not in base.parents:
        raise StageArgError(f"pose: {POSE_SUBDIR.as_posix()} escapes the system store")
    base.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, sort_keys=True) + "\n"
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]
    name = f"pose_{data['geometry_id']}_{digest}.json"
    target = base / name
    if target.is_file():
        if target.read_text(encoding="utf-8") != text:
            raise StageArgError(
                f"pose: {name} already exists with different content; refusing to overwrite")
    else:
        target.write_text(text, encoding="utf-8", newline="\n")
    return POSE_SUBDIR.parts + (name,)


def _resolve_pose_file(root: str | Path, store: str | Path,
                       value: Any) -> tuple[Path, tuple[str, ...]]:
    """Resolve a pose JSON inside the system store (no traversal, no arbitrary path)."""
    if not isinstance(value, str) or not value.strip():
        raise StageArgError(
            "pose: a JSON object or a store-relative pose JSON path is required")
    raw = Path(value.strip())
    candidates = [raw] if raw.is_absolute() else [Path(store) / raw, Path(root) / raw]
    store_root = Path(store).resolve()
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if not resolved.is_file() or resolved.suffix.lower() != ".json":
            continue
        if store_root not in resolved.parents:
            continue
        return resolved, resolved.relative_to(store_root).parts
    raise StageArgError(
        f"pose: not a JSON pose file inside the system store "
        f"({_store_label(root, Path(store))}): {value!r}")



# --------------------------------------------------------------------------- stage options


def _jsonable(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    return value


def _spec_defaults(root: str | Path) -> dict[str, Any]:
    """Stage defaults from the committed example spec, parsed by the frozen contract parser."""
    repo = _root(root)
    path = repo / DEFAULT_SPEC_REL
    if not path.is_file():
        return {
            "source": DEFAULT_SPEC_REL.as_posix(),
            "box": None,
            "assembly": None,
            "box_overrides": {},
            "note": f"committed example spec absent: {DEFAULT_SPEC_REL.as_posix()}",
        }
    try:
        spec = C.parse_system_spec_dict(yaml.safe_load(path.read_text(encoding="utf-8")) or {})
    except Exception as exc:  # noqa: BLE001 - the workbook shows the parser's own message
        return {
            "source": DEFAULT_SPEC_REL.as_posix(),
            "box": None,
            "assembly": None,
            "box_overrides": {},
            "note": f"committed example spec rejected: {type(exc).__name__}: {exc}",
        }
    box = _jsonable(dict(spec.cabinet.__dict__)) if hasattr(spec.cabinet, "__dict__") else {}
    assembly = (_jsonable(dict(spec.assembly.__dict__))
                if hasattr(spec.assembly, "__dict__") else {})
    # A search-range spec fixes only the wall thickness concretely; no single W/H/D box exists.
    overrides = {"wall_m": float(spec.cabinet.wall_mm) / 1000.0}
    return {
        "source": DEFAULT_SPEC_REL.as_posix(),
        "experiment_id": spec.experiment_id,
        "box": box,
        "assembly": assembly,
        "box_overrides": overrides,
        "note": ("The committed example spec gives search ranges, not one box; --overrides takes a "
                 "concrete shortlisted box (Boundary Lab's provider default when omitted)."),
    }


def stage_options(root: str | Path, store: str | Path) -> dict[str, Any]:
    """Allow-listed horn meshes + physical groups + stage defaults (read-only, never a user path).

    Only ``<store>/system/ref_case/horn_full/*/mesh.msh`` is inspected.  Every returned ``rel`` is
    store-relative and re-verifies inside that folder before its groups are read.
    """
    repo = _root(root)
    st = Path(store)
    base = _allowed_base(st)
    notes: list[str] = []
    meshes: list[dict[str, Any]] = []
    if base.is_dir():
        for candidate in sorted((Path(st) / HORN_SUBDIR).glob("*/mesh.msh")):
            try:
                resolved = candidate.resolve()
            except OSError:
                continue
            if not resolved.is_file() or base not in resolved.parents:
                notes.append(f"ignored mesh outside the allow-list: {candidate.as_posix()}")
                continue
            if resolved.name != "mesh.msh" or resolved.parent.parent != base:
                continue
            rel = resolved.relative_to(base)
            try:
                groups, triangles = _mesh_summary(resolved)
            except Exception as exc:  # noqa: BLE001 - a broken mesh is visible, never hidden
                groups, triangles = [], None
                notes.append(f"{rel.as_posix()}: unreadable mesh ({type(exc).__name__}: {exc})")
            meshes.append({
                "rel": (HORN_SUBDIR / rel).as_posix(),
                "dir": resolved.parent.name,
                "groups": groups,
                "triangles": triangles,
            })
        if not meshes:
            notes.append(
                "no full-domain horn mesh under "
                f"{_store_label(repo, Path(st) / HORN_SUBDIR)}/*/mesh.msh")
    else:
        notes.append(
            "no full-domain horn mesh folder at "
            f"{_store_label(repo, Path(st) / HORN_SUBDIR)}; stage is unavailable")
    notes.append("meshes are read only from the allow-listed ref_case/horn_full folder; "
                 "groups come from the file, never a user path")
    pose_dir = _store_label(repo, Path(st) / POSE_SUBDIR)
    notes.append(
        "a resolved pose is supplied as the AssemblyPose JSON written by "
        "tools/system/pose.py; a pose posted as a JSON object is materialised under "
        f"{pose_dir} and forwarded as --pose")
    return {
        "horn_meshes": meshes,
        "default_experiment_id": _default_experiment_id(),
        "defaults": _spec_defaults(repo),
        "pose_dir": pose_dir,
        "clearance_note": (
            f"Horn/box clearance is fixed at the R16 {DEFAULT_MIN_GAP_M * 1000:g} mm minimum; "
            "it is not a stage choice."),
        "notes": notes,
    }


# --------------------------------------------------------------------------- argv builders


def _overrides_arg(value: Any) -> dict[str, float] | None:
    if value in (None, "", {}):
        return None
    if not isinstance(value, Mapping):
        raise StageArgError("overrides: must be a JSON object of vented-source values")
    out: dict[str, float] = {}
    for key, entry in value.items():
        if not isinstance(key, str) or not _OVERRIDE_KEY.fullmatch(key):
            raise StageArgError(f"overrides: invalid vented-source key {key!r}")
        if isinstance(entry, bool) or not isinstance(entry, (int, float)):
            raise StageArgError(f"overrides: {key} must be a finite number")
        number = float(entry)
        if not math.isfinite(number):
            raise StageArgError(f"overrides: {key} must be a finite number")
        out[key] = number
    return out


def _spec_arg(root: str | Path, value: Any) -> None:
    """Validate an optional saved spec (it supplies ranges, never one concrete box)."""
    if value in (None, ""):
        return
    if not isinstance(value, str) or not value.strip():
        raise StageArgError("spec: a repo-relative YAML path is required")
    repo = _root(root)
    path = (repo / value.strip()).resolve()
    if (repo.resolve() not in path.parents or path.suffix.lower() not in (".yaml", ".yml")
            or not path.is_file()):
        raise StageArgError(f"spec: not a YAML file inside the repository: {value!r}")
    try:
        C.parse_system_spec_dict(yaml.safe_load(path.read_text(encoding="utf-8")) or {})
    except Exception as exc:  # noqa: BLE001 - surface the parser's own message
        raise StageArgError(f"spec: {exc}") from None


def _pose_matches_overrides(pose: Mapping[str, Any],
                            overrides: Mapping[str, float] | None) -> None:
    """Refuse a pose whose resolved cabinet/frame disagrees with the BL overrides being sent.

    ``reference prepare`` applies the pose translation to whatever box the overrides define,
    so mixing a pose resolved on one cabinet with another cabinet's overrides would stage an
    unproven placement.  Only keys that are actually present are compared; an omitted key
    means BL's provider default, which the pose cannot vouch for.
    """
    if not overrides:
        return
    dims = pose.get("cabinet_dims_mm")
    if isinstance(dims, (list, tuple)) and len(dims) == 3:
        for key, index in (("width_m", 0), ("height_m", 1), ("depth_m", 2)):
            if key not in overrides:
                continue
            value_mm = float(overrides[key]) * 1e3
            if abs(value_mm - float(dims[index])) > 1e-6:
                raise StageArgError(
                    f"pose: cabinet {key}={value_mm:g} mm disagrees with the pose's "
                    f"{float(dims[index]):g} mm; send the overrides the pose was resolved "
                    "for (or omit them for the provider default)")
    detail = pose.get("detail")
    frame = detail.get("driver_frame") if isinstance(detail, Mapping) else None
    if isinstance(frame, Mapping) and "driver_y_m" in overrides:
        value_mm = float(overrides["driver_y_m"]) * 1e3
        center = float(frame.get("center_y_mm", 0.0))
        if abs(value_mm - center) > 1e-6:
            raise StageArgError(
                f"pose: driver_y_m={value_mm:g} mm disagrees with the pose's frame centre "
                f"{center:g} mm; the pose was resolved with a different mount height")


def _stage_resolution(root: str | Path, store: str | Path,
                      payload: Mapping[str, Any]) -> tuple[list[str], dict[str, Any]]:
    """The one validated stage resolution: argv plus how the translation was decided.

    ``stage_argv`` and ``stage_preview`` both call this, so a preview cannot drift from a
    launch.  See :func:`stage_argv` for the frozen rules.
    """
    if not isinstance(payload, Mapping):
        raise StageArgError(f"payload must be a mapping, got {type(payload).__name__}")
    _refuse_unread_translation_keys(payload)

    backend = payload.get("backend")
    if backend not in (None, "") and str(backend) != "beat_cpu":
        raise StageArgError("backend: only beat_cpu is allowed for GUI system jobs")

    _spec_arg(root, payload.get("spec"))
    overrides = _overrides_arg(payload.get("overrides"))

    mesh_path, mesh_rel = _resolve_horn_mesh(root, store, payload.get("horn_mesh"))
    try:
        groups, _ = _mesh_summary(mesh_path)
    except Exception as exc:  # noqa: BLE001
        raise StageArgError(
            f"horn_mesh: cannot read physical groups ({type(exc).__name__}: {exc})") from None

    group = payload.get("source_group")
    if not isinstance(group, str) or not group.strip():
        raise StageArgError("source_group: a 2D physical group of the horn mesh is required")
    group = group.strip()
    if group not in groups:
        raise StageArgError(
            f"source_group: {group!r} is not a 2D physical group of the horn mesh; "
            f"available: {', '.join(groups) or '(none)'}")

    # ---- one pose resolution path ------------------------------------------------
    pose_data: dict[str, Any] | None = None
    pose_rel: tuple[str, ...] | None = None
    raw_pose = payload.get("pose")
    if raw_pose not in (None, ""):
        if isinstance(raw_pose, Mapping):
            pose_data = _validate_pose_payload(raw_pose, label="pose")
            pose_rel = _materialise_pose(store, pose_data)
        elif isinstance(raw_pose, str):
            pose_path, pose_rel = _resolve_pose_file(root, store, raw_pose)
            try:
                loaded = json.loads(pose_path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise StageArgError(f"pose: cannot read {pose_path.name}: {exc}") from None
            pose_data = _validate_pose_payload(loaded, label=f"pose {pose_path.name}")
        else:
            raise StageArgError(
                "pose: must be a resolved AssemblyPose JSON object or a store-relative "
                "JSON path")

    if pose_data is not None:
        mesh_sha = _file_sha256(mesh_path)
        if pose_data["horn_mesh_sha256"] != mesh_sha:
            raise StageArgError(
                "pose: the pose was resolved against a different horn mesh "
                f"({pose_data['horn_mesh_sha256'][:12]}... != {mesh_sha[:12]}...); "
                "resolve it against the staged mesh")
        _pose_matches_overrides(pose_data, overrides)

    # ---- translation: pose wins; explicit and legacy are mutually exclusive ---------
    explicit_keys = ("dx_mm", "dy_mm", "dz_mm")
    has_explicit = any(payload.get(key) not in (None, "") for key in explicit_keys)
    has_legacy = payload.get("translation_z_mm") not in (None, "")
    if has_explicit and has_legacy:
        raise StageArgError(
            "translation: supply either dx_mm/dy_mm/dz_mm or the legacy translation_z_mm, "
            "not both")
    if has_explicit and not all(payload.get(key) not in (None, "") for key in explicit_keys):
        raise StageArgError(
            "translation: dx_mm, dy_mm and dz_mm must be supplied together (use "
            "translation_z_mm for the legacy x=y=0 path)")
    legacy_z: float | None = None
    if has_legacy:
        legacy_z = _float_arg(payload.get("translation_z_mm"), TRANSLATION_Z_MIN,
                              TRANSLATION_Z_MAX, "translation_z_mm", 0.0)

    if pose_data is not None:
        t = _pose_translation(pose_data, "pose")
        if has_explicit:
            requested = tuple(_pose_number(payload.get(key), key) for key in explicit_keys)
            if any(abs(a - b) > 1e-6 for a, b in zip(requested, t)):
                raise StageArgError(
                    "pose: conflicts with the explicit translation "
                    f"{list(requested)} (pose translation is {list(t)}); drop the "
                    "translation or drop the pose")
        # A legacy z-only field cannot express x/y, so it is ignored beside a pose rather
        # than allowed to override or silently rewrite it.  The preview reports that.
        detail = {
            "translation_source": "pose",
            "translation_mm": list(t),
            "pose_path": None if pose_rel is None else _path_label(root, store, pose_rel),
            "legacy_translation_ignored": bool(has_legacy),
            "submitted_translation_z_mm": legacy_z,
        }
    elif has_explicit:
        requested = tuple(_pose_number(payload.get(key), key) for key in explicit_keys)
        detail = {"translation_source": "explicit", "translation_mm": list(requested),
                  "pose_path": None, "legacy_translation_ignored": False}
    else:
        # Legacy byte-for-byte: x=y=0 and the historical "g" formatting.
        z = 0.0 if legacy_z is None else float(legacy_z)
        requested = (0.0, 0.0, z)
        detail = {"translation_source": "legacy", "translation_mm": list(requested),
                  "pose_path": None, "legacy_translation_ignored": False,
                  "legacy_default": legacy_z is None}

    experiment = _key_arg(payload.get("experiment_id"), "experiment_id", _default_experiment_id())

    # Optional traceability labels (screen/candidate).  They are forwarded to
    # `reference prepare`, which records them in the case manifest only: BL's own spec and
    # argv stay untouched.  Blank means "not recorded" so an empty form field is not an error.
    trace: dict[str, str] = {}
    for key in ("candidate_id", "screen_id"):
        raw = payload.get(key)
        if raw in (None, ""):
            continue
        if not isinstance(raw, str):
            raise StageArgError(f"{key}: expected a string label, got {type(raw).__name__}")
        text = raw.strip()
        if not text:
            continue
        if any(ord(char) < 32 for char in text):
            raise StageArgError(f"{key}: must be a single-line label without control characters")
        trace[key] = text
    if trace:
        detail["trace"] = trace

    if payload.get("clearance_m") not in (None, ""):
        raise StageArgError(
            "clearance: fixed at the R16 1 mm minimum; not a stage argument")

    argv = ["stage"]
    if overrides:
        argv += ["--overrides", json.dumps(overrides, sort_keys=True, separators=(",", ":"))]
    argv += [
        "--horn-mesh", _path_label(root, store, mesh_rel.parts),
        "--source-group", group,
    ]
    if pose_data is not None:
        assert pose_rel is not None
        argv += ["--pose", _path_label(root, store, pose_rel)]
    else:
        assert requested is not None
        if detail["translation_source"] == "legacy":
            argv += ["--translation-mm", "0", "0", format(requested[2], "g")]
        else:
            argv += ["--translation-mm",
                     _mm_text(requested[0]), _mm_text(requested[1]), _mm_text(requested[2])]
    for key, flag in (("candidate_id", "--candidate-id"), ("screen_id", "--screen-id")):
        if key in trace:
            argv += [flag, trace[key]]
    argv += [
        "--experiment-id", experiment,
        "--out", _store_label(root, store),
    ]
    return argv, detail


def stage_argv(root: str | Path, store: str | Path, payload: Mapping[str, Any]) -> list[str]:
    """The ``stage ...`` argv for one validated Boundary Lab staging request.

    The stage verb forwards to ``hornlab_search.system.cli reference prepare``, which
    already carries ``--pose``: its ``translation_mm`` overrides ``--translation-mm`` and
    the pose is recorded verbatim in the case manifest.  This builder therefore has one
    resolution order:

    * ``pose`` (a mapping or a store-relative JSON path) -> ``--pose <path>``; the pose is
      validated (legal, PASS clearance, complete translation, this exact mesh) and, when it
      arrives as a mapping, written to a store-owned content-addressed file first.  No
      ``--translation-mm`` is emitted beside a pose.
    * explicit ``dx_mm``/``dy_mm``/``dz_mm`` (all three) -> ``--translation-mm x y z``.
    * legacy ``translation_z_mm`` -> ``--translation-mm 0 0 z`` (reported as legacy; x/y
      stay 0 exactly as before this change).

    An explicit translation that disagrees with the pose is REFUSED, never silently
    resolved; the legacy z-only field is ignored beside a pose (it cannot express x/y) and
    the preview reports it.  ``horn_mesh`` must be allow-listed and ``source_group`` must be
    one of that mesh's own 2D physical groups.  ``experiment_id`` is a safe label defaulting
    to ``bl_gui_<YYYYMMDD>``.  ``backend`` is accepted only as ``beat_cpu`` (and is not
    forwarded: staging is CPU work).  A ``clearance_m`` field is REFUSED: the R16 minimum is
    a fixed 1 mm gate, not a stage argument (senior review 2026-11-20 F5).
    """
    return _stage_resolution(root, store, payload)[0]


def stage_preview(root: str | Path, store: str | Path, payload: Mapping[str, Any]) -> dict[str, Any]:
    """The validated argv a ``hw-stage`` launch would use (same single validation path).

    ``translation_source`` says whether the placement came from a resolved ``pose``, an
    explicit ``dx_mm``/``dy_mm``/``dz_mm`` triple, or the legacy ``translation_z_mm`` path.
    """
    argv, detail = _stage_resolution(root, store, payload)
    return {"argv": argv, "gpu": False, **detail}


def validate_argv(root: str | Path, store: str | Path, payload: Mapping[str, Any]) -> list[str]:
    """The ``validate <exp>/<case>`` argv for an existing staged case inside the store."""
    if not isinstance(payload, Mapping):
        raise StageArgError(f"payload must be a mapping, got {type(payload).__name__}")
    _, rel = _resolve_case(root, store, payload.get("case"))
    return ["validate", _path_label(root, store, rel.parts)]


def solve_argv(root: str | Path, store: str | Path, payload: Mapping[str, Any]) -> list[str]:
    """The ``solve ...`` argv, or a refusal naming owner decision 6.

    Gate D is unanswered, so this refuses unless BOTH ``HORNLAB_GUI_ALLOW_BL_SOLVE=1`` and a
    *recorded* owner decision 6 are present.  The refusal path is kept even when the flag is set.
    """
    if not isinstance(payload, Mapping):
        raise StageArgError(f"payload must be a mapping, got {type(payload).__name__}")

    preset = payload.get("preset")
    if preset not in SOLVE_PRESETS:
        raise StageArgError(f"preset: must be one of {list(SOLVE_PRESETS)}")

    _, rel = _resolve_case(root, store, payload.get("case"))

    state = authorization_state(root)
    if not state["allowed"]:
        raise StageArgError(
            "hw-solve refused: " + state["reason"] +
            f"; set {ENV_ALLOW_SOLVE}=1 and record the owner's decision-6 authorization first")

    authorized_by = str(payload.get("authorized_by") or "").strip()
    if not authorized_by:
        raise StageArgError("authorized_by: a recorded decision-6 authorization record is required")
    return ["solve", _path_label(root, store, rel.parts),
            "--preset", str(preset), "--authorized-by", authorized_by]


# --------------------------------------------------------------------------- authorization


def _decision_record(root: str | Path) -> dict[str, Any] | None:
    """The recorded owner decision 6, or ``None`` while it is still open/absent."""
    path = _root(root) / READINESS_REL
    if not path.is_file():
        return None
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return None
    for decision in data.get("decisions") or []:
        if not isinstance(decision, Mapping):
            continue
        raw_id = decision.get("id")
        if raw_id is None:
            continue
        try:
            if int(raw_id) != DECISION_ID:
                continue
        except (TypeError, ValueError):
            continue
        status = str(decision.get("status") or "").strip().lower()
        recorded = (status not in {"", "open", "unanswered", "pending"}
                    and any(decision.get(k) for k in ("answer", "decision", "authorization",
                                                      "authorized_by", "approved_by")))
        return dict(decision) if recorded else None
    return None


def authorization_state(root: str | Path = ".") -> dict[str, Any]:
    """Whether a GUI-started Boundary Lab solve is authorized (always False until gate D).

    Reads ``HORNLAB_GUI_ALLOW_BL_SOLVE`` *and* the recorded owner decision; the flag alone is not
    enough, so gate D is unanswered -> ``allowed`` is False with a reason that names decision 6.
    """
    env_set = os.environ.get(ENV_ALLOW_SOLVE, "").strip() == "1"
    record = _decision_record(root)
    allowed = bool(env_set and record is not None)
    return {
        "allowed": allowed,
        "reason": DECISION_REASON,
        "env_var": ENV_ALLOW_SOLVE,
        "env_set": env_set,
        "decision_recorded": record is not None,
        "decision_status": None if record is None else record.get("status"),
    }


# --------------------------------------------------------------------------- solve presets


def _recorded_runs(store: str | Path) -> list[dict[str, Any]]:
    base = Path(store) / "system"
    if not base.is_dir():
        return []
    rows: list[dict[str, Any]] = []
    for path in sorted(base.glob("*/*/run/manifest.json")):
        try:
            manifest = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        freqs = [float(f) for f in (manifest.get("frequencies_hz") or [])]
        elapsed: float | None = None
        try:
            started = _dt.datetime.fromisoformat(str(manifest.get("started_at_utc")))
            finished = _dt.datetime.fromisoformat(str(manifest.get("finished_at_utc")))
            elapsed = (finished - started).total_seconds()
        except (TypeError, ValueError):
            elapsed = None
        rows.append({
            "key": f"{path.parents[2].name}/{path.parents[1].name}",
            "frequencies_hz": freqs,
            "excitation_port_ids": [str(v) for v in (manifest.get("excitation_port_ids") or [])],
            "elapsed_s": elapsed,
            "status": manifest.get("status"),
        })
    return rows


def _log_grid(lo: float, hi: float, count: int) -> list[float]:
    if count <= 1:
        return [float(lo)]
    ratio = (float(hi) / float(lo)) ** (1.0 / (count - 1))
    return [round(float(lo) * ratio ** i, 3) for i in range(count)]


def _match_runs(preset: str, runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    meta = _PRESET_META[preset]
    band = meta["band_hz"]
    count = meta["recorded_count"]
    out = []
    for run in runs:
        freqs = run["frequencies_hz"]
        if len(freqs) != count or not freqs:
            continue
        if abs(freqs[0] - band[0]) > 0.5 or abs(freqs[-1] - band[1]) > 0.5:
            continue
        out.append(run)
    return out


def _estimate_text(preset: str, runs: list[dict[str, Any]],
                   recorded: list[dict[str, Any]]) -> str:
    times = [r["elapsed_s"] for r in recorded if r["elapsed_s"] is not None]
    if not times:
        return "estimate unavailable (no recorded run for this preset)"
    lo, hi = min(times), max(times)
    keys = ", ".join(r["key"] for r in recorded)
    if hi - lo < 1.0:
        return f"about {lo:.0f} s (recorded run: {keys})"
    return f"about {lo:.0f}-{hi:.0f} s across {len(times)} recorded runs ({keys})"


def solve_presets(root: str | Path = ".", store: str | Path | None = None) -> dict[str, Any]:
    """The three solve presets: frequency lists and CPU estimates from recorded run manifests.

    A preset with no matching recorded run reports ``estimate unavailable`` and a ``None``
    frequency list; no grid or time is invented.  ``lowband12`` names the documented R3 band and
    log spacing but its estimate stays unavailable until an LF run is recorded.
    """
    st = _store(root, store)
    runs = _recorded_runs(st)
    notes = [
        "estimates are computed from recorded run manifest started/finished timestamps; "
        "a preset with no recorded run says 'estimate unavailable' and no number is fabricated",
    ]
    presets: list[dict[str, Any]] = []
    for preset in SOLVE_PRESETS:
        meta = _PRESET_META[preset]
        recorded = _match_runs(preset, runs)
        if recorded:
            freqs = list(recorded[0]["frequencies_hz"])
            source = f"recorded run {recorded[0]['key']}"
        elif preset == "lowband12":
            freqs = _log_grid(meta["band_hz"][0], meta["band_hz"][1], meta["recorded_count"])
            source = "R3 documented band (20-200 Hz, 12 log-spaced); no recorded run"
        else:
            freqs = None
            source = "no recorded run"
        presets.append({
            "id": preset,
            "label": meta["label"],
            "frequencies_hz": freqs,
            "frequency_count": None if freqs is None else len(freqs),
            "band_hz": list(meta["band_hz"]),
            "frequencies_source": source,
            "estimate_text": _estimate_text(preset, runs, recorded),
            "recorded_runs": [r["key"] for r in recorded],
        })
    return {"presets": presets, "notes": notes}


def solve_request(root: str | Path, store: str | Path, preset: str,
                  case_dir: str | Path | None = None) -> dict[str, Any]:
    """A BL headless request overlay for ``preset`` (frequencies from the recorded grid)."""
    preset_row = next((p for p in solve_presets(root, store)["presets"]
                       if p["id"] == preset), None)
    if preset_row is None:
        raise StageArgError(f"preset: must be one of {list(SOLVE_PRESETS)}")
    freqs = preset_row["frequencies_hz"]
    if not freqs:
        raise StageArgError(
            f"preset {preset}: no recorded frequency grid; refusing to invent one")
    payload: dict[str, Any] = {
        "schema_version": 1,
        "frequencies_hz": freqs,
        "excitation_port_ids": list(_REFERENCE_PORTS),
        "include_project_observations": True,
    }
    probes = _recorded_probes(store)
    if probes:
        payload["probes"] = probes
    return payload


def _recorded_probes(store: str | Path) -> list[dict[str, Any]]:
    """Reuse the probes recorded by the reference smoke request, when one is on disk."""
    base = Path(store) / "system"
    if not base.is_dir():
        return []
    for path in sorted(base.glob("*/**/smoke_request.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        probes = data.get("probes")
        if isinstance(probes, list) and probes:
            return [dict(p) for p in probes if isinstance(p, Mapping)]
    return []


# --------------------------------------------------------------------------- request builder
#
# The GUI simulation dialog names a MODE, not a free-form frequency list.  Each mode reuses a
# grid that some recorded run in this store already solved (``solve_presets`` reads those
# manifests) and the probes a recorded ``smoke_request.json`` already declared.  When neither
# exists the builder returns ``frequencies_hz: None`` and says why: it never synthesises a grid,
# never claims support it cannot show, and never touches the solve authorization.

#: The four GUI simulation modes ``build_request`` accepts.
REQUEST_MODES = ("diagnostic_smoke", "crossover_development", "bass_alignment",
                 "wideband_verification")

#: mode -> the solve presets whose RECORDED grid that mode reuses, in order.
_REQUEST_MODE_PRESETS: dict[str, tuple[str, ...]] = {
    "diagnostic_smoke": ("smoke3",),
    "crossover_development": ("wide25",),
    "bass_alignment": ("lowband12",),
    "wideband_verification": ("lowband12", "wide25"),
}

#: A requested frequency counts as recorded-supported within this absolute/relative tolerance.
_FREQ_MATCH_HZ = 0.5
_FREQ_MATCH_REL = 0.005


def _hz_arg(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise StageArgError(f"{field}: a frequency in Hz is required")
    number = float(value)
    if not math.isfinite(number) or number <= 0.0:
        raise StageArgError(f"{field}: must be finite and > 0 Hz")
    return number


def _frequency_list(value: Any, field: str) -> list[float]:
    """A caller's explicit grid: finite, > 0, unique, returned in ascending order."""
    if not isinstance(value, (list, tuple)) or not value:
        raise StageArgError(f"{field}: a non-empty list of frequencies in Hz is required")
    numbers = [_hz_arg(item, field) for item in value]
    ordered = sorted(numbers)
    if any(abs(b - a) <= 1e-9 for a, b in zip(ordered, ordered[1:])):
        raise StageArgError(f"{field}: frequencies must be unique")
    return ordered


def _band_arg(value: Any) -> list[float] | None:
    if value in (None, ""):
        return None
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise StageArgError("band_hz: two frequencies [lo, hi] in Hz are required")
    lo = _hz_arg(value[0], "band_hz")
    hi = _hz_arg(value[1], "band_hz")
    if hi <= lo:
        raise StageArgError(f"band_hz: hi {hi:g} Hz must be above lo {lo:g} Hz")
    return [lo, hi]


def _oct_step_arg(value: Any) -> float | None:
    if value in (None, ""):
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise StageArgError("sample_step_oct: a positive fraction of an octave is required")
    number = float(value)
    if not math.isfinite(number) or number <= 0.0 or number > 12.0:
        raise StageArgError("sample_step_oct: must be > 0 and <= 12 (octaves per step)")
    return number


def _budget_arg(value: Any) -> float | None:
    if value in (None, ""):
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise StageArgError("time_budget_s: a positive number of seconds is required")
    number = float(value)
    if not math.isfinite(number) or number <= 0.0:
        raise StageArgError("time_budget_s: must be finite and > 0 s")
    return number


def _source_ids_arg(value: Any, allowed: list[str] | None = None) -> list[str]:
    """The excitation ports to drive: the reference ports, or one a recorded run names."""
    ports = list(_REFERENCE_PORTS) if allowed is None else list(allowed)
    if value in (None, "", ()):
        return list(_REFERENCE_PORTS)
    if not isinstance(value, (list, tuple)) or not value:
        raise StageArgError("source_ids: a non-empty list of recorded excitation ports is required")
    out: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise StageArgError("source_ids: every entry must be a non-empty string")
        name = item.strip()
        if name not in ports:
            raise StageArgError(
                f"source_ids: {name!r} is not a recorded excitation port; available: {ports}")
        if name in out:
            raise StageArgError(f"source_ids: {name!r} is listed twice")
        out.append(name)
    return out


def _str_list_arg(value: Any, field: str) -> list[str]:
    if not isinstance(value, (list, tuple)) or not value:
        raise StageArgError(f"{field}: a non-empty list of strings is required")
    out: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise StageArgError(f"{field}: every entry must be a non-empty string")
        out.append(item.strip())
    return out


def _median(values: list[float]) -> float:
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return 0.5 * (ordered[middle - 1] + ordered[middle])


def _same_grid(recorded: Any, grid: list[float]) -> bool:
    if not isinstance(recorded, (list, tuple)) or len(recorded) != len(grid) or not grid:
        return False
    return all(abs(float(a) - float(b)) <= max(_FREQ_MATCH_HZ, _FREQ_MATCH_REL * float(b))
               for a, b in zip(recorded, grid))


def _grid_estimate(grid: list[float] | None,
                   runs: list[dict[str, Any]]) -> tuple[str, list[float]]:
    """(estimate text, recorded elapsed seconds) for the EXACT grid in the request."""
    if not grid:
        return "estimate unavailable (no frequency grid)", []
    matched = [r for r in runs if _same_grid(r.get("frequencies_hz"), grid)]
    times = [float(r["elapsed_s"]) for r in matched if r.get("elapsed_s") is not None]
    if not times:
        return (f"estimate unavailable (no recorded run on this exact {len(grid)}-frequency "
                "grid)"), []
    keys = ", ".join(str(r["key"]) for r in matched)
    if max(times) - min(times) < 1.0:
        return f"about {min(times):.0f} s (recorded run: {keys})", times
    return (f"about {min(times):.0f}-{max(times):.0f} s across {len(times)} recorded runs "
            f"({keys})"), times


def _coverage(grid: list[float] | None,
              runs: list[dict[str, Any]]) -> tuple[list[float], list[float]]:
    """(recorded-supported frequencies, requested frequencies with no recorded companion)."""
    recorded = {float(f) for run in runs for f in (run.get("frequencies_hz") or [])}
    supported: list[float] = []
    missing: list[float] = []
    for freq in grid or []:
        tolerance = max(_FREQ_MATCH_HZ, _FREQ_MATCH_REL * freq)
        if any(abs(other - freq) <= tolerance for other in recorded):
            supported.append(freq)
        else:
            missing.append(freq)
    return supported, missing


def build_request(root: str | Path, store: str | Path, *, mode: str,
                  frequencies_hz: Any = None, band_hz: Any = None,
                  sample_step_oct: Any = None, exact_xo_hz: Any = None,
                  observation_ids: Any = None, reference: Any = None,
                  mesh_level: Any = None, source_ids: Any = None,
                  backend: Any = None, time_budget_s: Any = None) -> dict[str, Any]:
    """An explicit Boundary Lab request for one GUI simulation mode, plus its coverage.

    ``mode`` is one of :data:`REQUEST_MODES`.  The request body uses the recorded request
    overlay keys (``schema_version`` / ``frequencies_hz`` / ``excitation_port_ids`` /
    ``include_project_observations`` / ``probes``) plus the backend/budget annotations the GUI
    renders; the grid comes from a RECORDED run manifest through :func:`solve_presets` or from
    the caller's explicit ``frequencies_hz``.  When no
    recorded grid exists the request carries ``frequencies_hz: None`` and the warning says so:
    the builder never synthesises a frequency grid, never inserts ``exact_xo_hz`` as a new
    point, and never resamples to ``sample_step_oct``.

    ``coverage`` separates what was requested from what a recorded run in this store already
    contains; ``supported_frequencies`` is a coverage count, not a solvability or accuracy
    claim.  ``authorization`` is a read-only snapshot of :func:`authorization_state` — this
    function never records an authorization, launches anything or unlocks the GUI submit.

    ``backend`` is accepted only as ``beat_cpu`` and is carried on the request as
    ``request["backend"]`` (with ``request["time_budget_s"]``) because the GUI renders both
    there.  ``observation_ids`` filters the probes a recorded ``smoke_request.json`` declared
    (unknown ids are reported, never invented); ``source_ids`` must name a recorded excitation
    port (the reference pair, or one a recorded run manifest declares).  ``reference`` and
    ``mesh_level`` are recorded as notes because they are report/staging choices, not BL
    request keys.  ``time_budget_s`` is compared with recorded run times, never enforced.
    """
    if mode not in REQUEST_MODES:
        raise StageArgError(f"mode: must be one of {list(REQUEST_MODES)}")
    if backend not in (None, "") and str(backend) != "beat_cpu":
        raise StageArgError("backend: only beat_cpu is allowed for GUI system jobs")
    st = _store(root, store)
    runs = _recorded_runs(st)
    caller_grid = (None if frequencies_hz in (None, "")
                   else _frequency_list(frequencies_hz, "frequencies_hz"))
    band = _band_arg(band_hz)
    step = _oct_step_arg(sample_step_oct)
    xo = None if exact_xo_hz in (None, "") else _hz_arg(exact_xo_hz, "exact_xo_hz")
    budget = _budget_arg(time_budget_s)
    recorded_ports = {port for run in runs for port in run.get("excitation_port_ids") or []}
    ports = _source_ids_arg(source_ids, sorted(set(_REFERENCE_PORTS) | recorded_ports))
    reference_label = None
    if reference not in (None, ""):
        if not isinstance(reference, str) or not reference.strip():
            raise StageArgError("reference: a non-empty label is required")
        reference_label = reference.strip()
    mesh_label = None
    if mesh_level not in (None, ""):
        if not isinstance(mesh_level, str) or not mesh_level.strip():
            raise StageArgError("mesh_level: a non-empty label is required")
        mesh_label = mesh_level.strip()

    notes: list[str] = ["backend beat_cpu (CPU solve only; never a GPU backend)"]
    warnings: list[str] = []

    # ---- the frequency grid: recorded run manifest, or the caller's own list --------------
    presets = {p["id"]: p for p in solve_presets(root, st)["presets"]}
    preset_ids = _REQUEST_MODE_PRESETS[mode]
    recorded_ids = [pid for pid in preset_ids
                    if (presets.get(pid) or {}).get("recorded_runs")]
    for pid in preset_ids:
        row = presets.get(pid) or {}
        if row and not row.get("recorded_runs"):
            notes.append(f"{pid}: frequencies_hz is {row.get('frequencies_source')!r} — a "
                         "documented grid, not a recorded run; it is not used as a request grid")
    grid: list[float] | None
    source: str | None
    if caller_grid is not None:
        grid, source = list(caller_grid), "caller-supplied frequencies_hz"
    elif recorded_ids:
        grid = sorted({round(float(f), 6) for pid in recorded_ids
                       for f in presets[pid]["frequencies_hz"] or []})
        source = "recorded run grid (" + "; ".join(
            f"{pid}: {', '.join(presets[pid]['recorded_runs'])}" for pid in recorded_ids) + ")"
    else:
        grid, source = None, None
        warnings.append(
            f"no recorded frequency grid for mode {mode!r}; the request carries no "
            "frequencies_hz (no grid is synthesised)")

    if grid is None and band is not None:
        warnings.append(f"band_hz {band[0]:g}-{band[1]:g} Hz cannot be applied: the request has "
                        "no recorded grid to filter")
    if grid is not None and band is not None:
        inside = [f for f in grid if band[0] <= f <= band[1]]
        if not inside:
            warnings.append(f"requested band {band[0]:g}-{band[1]:g} Hz contains none of the "
                            f"{len(grid)} grid frequencies; no grid is invented")
            grid = None
        else:
            if len(inside) != len(grid):
                notes.append(f"grid restricted to the requested band {band[0]:g}-{band[1]:g} Hz "
                             f"({len(inside)} of {len(grid)} points)")
            grid = inside
    if grid is not None and source is not None:
        notes.append(f"frequency grid source: {source}")

    if grid is not None and len(grid) > 1 and step is not None:
        spacing = _median([math.log2(b / a) for a, b in zip(grid, grid[1:])])
        if abs(spacing - step) > 0.30 * step:
            warnings.append(
                f"sample_step_oct {step:g} does not match the recorded grid's median spacing "
                f"({spacing:.4f} oct); the recorded grid is used unchanged")
        else:
            notes.append(f"sample_step_oct {step:g} matches the recorded grid's spacing")

    # ---- mode-specific checks, all against the documented preset bands --------------------
    if xo is not None and grid:
        # The crossover is a verification target, never a new grid point.
        nearest = min(grid, key=lambda f: abs(f - xo))
        if abs(nearest - xo) > max(_FREQ_MATCH_HZ, _FREQ_MATCH_REL * xo):
            warnings.append(f"exact_xo_hz {xo:g} is not a requested frequency; the nearest "
                            f"grid point is {nearest:g} Hz (no point is inserted)")
        else:
            notes.append(f"exact_xo_hz {xo:g} is on the requested grid ({nearest:g} Hz)")
    if mode == "crossover_development" and xo is None:
        warnings.append("crossover_development without exact_xo_hz: the request has no "
                        "crossover target to verify")
    elif mode == "bass_alignment":
        low_lo, low_hi = _PRESET_META["lowband12"]["band_hz"]
        if grid:
            if max(grid) > low_hi + _FREQ_MATCH_HZ:
                warnings.append(f"bass_alignment grid extends above the R3 band top "
                                f"{low_hi:g} Hz")
            if min(grid) > low_lo + _FREQ_MATCH_HZ:
                warnings.append(f"bass_alignment grid starts above the R3 band bottom "
                                f"{low_lo:g} Hz")
        if xo is not None and xo > low_hi + _FREQ_MATCH_HZ:
            warnings.append(f"exact_xo_hz {xo:g} is above the R3 band top {low_hi:g} Hz")
        elif xo is None:
            notes.append("bass_alignment without exact_xo_hz: the LF alignment is reported "
                         "without a crossover target")
    elif mode == "wideband_verification":
        wide_lo = min(_PRESET_META[pid]["band_hz"][0] for pid in ("lowband12", "wide25"))
        wide_hi = max(_PRESET_META[pid]["band_hz"][1] for pid in ("lowband12", "wide25"))
        if grid:
            if min(grid) > wide_lo + _FREQ_MATCH_HZ:
                warnings.append(f"wideband grid starts at {min(grid):g} Hz, above the recorded "
                                f"low-band bottom {wide_lo:g} Hz")
            if max(grid) < wide_hi - _FREQ_MATCH_HZ:
                warnings.append(f"wideband grid stops at {max(grid):g} Hz, below the recorded "
                                f"wide-band top {wide_hi:g} Hz")
    elif mode == "diagnostic_smoke" and grid and len(grid) > 8:
        warnings.append(f"diagnostic_smoke with {len(grid)} frequencies is not a smoke request; "
                        "the recorded smoke preset has 3")

    # ---- probes: only what a recorded smoke request already declared ----------------------
    recorded_probes = _recorded_probes(st)
    probes: list[dict[str, Any]] = []
    if observation_ids not in (None, ""):
        wanted = _str_list_arg(observation_ids, "observation_ids")
        by_id = {str(p["id"]): p for p in recorded_probes if p.get("id") is not None}
        probes = [dict(by_id[name]) for name in wanted if name in by_id]
        unknown = [name for name in wanted if name not in by_id]
        if unknown:
            warnings.append(f"observation_ids with no recorded probe: {unknown}; nothing is "
                            "invented for them")
        if not probes:
            warnings.append("no requested observation is a recorded probe; probes omitted")
        else:
            notes.append(f"{len(probes)} probes selected from a recorded smoke_request.json")
    elif recorded_probes:
        probes = [dict(p) for p in recorded_probes]
        notes.append(f"{len(probes)} probes reused from a recorded smoke_request.json")
    else:
        warnings.append("no recorded probe set in this store; the request carries no probes "
                        "and BL project observations are the only angular data")

    if reference_label is not None:
        notes.append(f"reference label {reference_label!r} is recorded for the report; the BL "
                     "request keys are unchanged")
    if mesh_label is not None:
        notes.append(f"mesh_level {mesh_label!r} does not change this request; mesh density is "
                     "a staging choice (stage_options/stage_preview)")

    # ---- coverage and estimate ------------------------------------------------------------
    supported, missing = _coverage(grid, runs)
    if grid is not None and mode == "wideband_verification" and missing:
        notes.append(f"{len(missing)} of {len(grid)} requested frequencies have no recorded "
                     "support in this store")
    coverage = {
        "requested_frequencies": None if grid is None else len(grid),
        "supported_frequencies": len(supported),
        "missing_frequencies": missing,
        "notes": [
            "support means a recorded run in this store already contains that frequency "
            f"(within {_FREQ_MATCH_HZ:g} Hz or {_FREQ_MATCH_REL * 100:g}%); it is not a "
            "solvability or accuracy claim",
            *notes,
        ],
    }
    estimate, times = _grid_estimate(grid, runs)
    if budget is not None:
        if times and budget < min(times):
            warnings.append(f"time_budget_s {budget:g} is below the recorded run time "
                            f"{min(times):.0f} s")
        elif not times:
            warnings.append(f"time_budget_s {budget:g} cannot be checked against a recorded run "
                            "time for this grid")
        estimate += f"; requested budget {budget:g} s"

    request: dict[str, Any] = {
        "schema_version": 1,
        "frequencies_hz": None if grid is None else [float(f) for f in grid],
        "excitation_port_ids": ports,
        "include_project_observations": True,
        # Request-level annotations the GUI renders (``hw.js`` builderHtml reads them here);
        # they are not solver physics and the solve path never reads this dict back.
        "backend": "beat_cpu",
        "time_budget_s": budget,
    }
    if probes:
        request["probes"] = probes

    state = authorization_state(root)
    return {
        "mode": mode,
        "request": request,
        "coverage": coverage,
        "estimate_text": estimate,
        "warnings": warnings,
        "authorization": {
            "state": state,
            "allowed": bool(state["allowed"]),
            "submit_locked": not bool(state["allowed"]),
            "note": ("build_request assembles a request only; it never records an "
                     "authorization, launches a solve or unlocks the GUI submit (owner "
                     "decision 6 stays the gate)"),
        },
    }


def write_solve_request(case_dir: str | Path, preset: str, *, root: str | Path = ".",
                        store: str | Path | None = None) -> Path:
    """Write ``<case>/<preset>_request.json`` with LF endings; never overwrite.

    Called by the job script (never by the server), exactly as the handoff requires.  The target
    case directory must already exist inside the system store.
    """
    case = Path(case_dir)
    if not case.is_dir():
        raise StageArgError(f"case: directory not found: {case}")
    if store is None:
        # case = <store>/system/<experiment>/<case>
        try:
            store = case.resolve().parents[2]
        except IndexError:
            raise StageArgError("case: cannot locate the system store from the case directory") from None
    target = case / f"{preset}_request.json"
    if target.exists():
        raise StageArgError(f"request already exists: {target}")
    payload = solve_request(root, store, preset, case_dir=case)
    target.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n",
                      encoding="utf-8", newline="\n")
    return target
