"""One installed two-way session: assembly -> verified solver input -> result -> comparison.

This module is a **connection layer**, not a new solver, scheduler or scoring system.  It calls
exactly the existing components, in the order the readiness plan §2 fixes:

    SystemSpecV1 / exact asset  -> system/speaker_solve.resolve_case
    assembly pose              -> system/assembly_pose.resolve_pose (+ placement policy record)
    stage/pose verification    -> system/preview_identity.verified_installed_key
    installed build            -> system/speaker_solve.build_installed(pose=...)
    installed solve            -> system/speaker_solve.solve_installed
    case score                 -> system/speaker_score.score_case
    crossover alignment        -> system/alignment_study.compare_modes

Three things this module adds, and nothing else:

1. **A refusal vocabulary instead of a traceback.**  Every unsupported input is a
   :class:`SessionRefusal` carrying a stable ``code``, a plain-language ``message``, and the
   ``remedy`` a semi-technical user can act on.  A caller never has to read a raw solver failure.
2. **A pose that is actually consumed.**  The selected placement is converted by
   :func:`speaker_solve.pose_offset_from_assembly` and passed to ``build_installed``; the resulting
   ``case.json`` records the offset, the nominal translation it was offset from, the placement
   policy id/digest and the clearance status.  A pose is never silently replaced by the flush build.
3. **Reuse that is keyed by the placement.**  The stored case lives under
   ``speaker_fitness.speaker_case_dir(..., pose_offset_mm=...)`` and is served only when
   ``speaker_fitness._cache_is_current`` agrees on design, box, model, grid and pose.

Claims are deliberately narrow.  The drive is the solver's prescribed ideal unit acceleration and
the acoustic fields are research quantities; a session result is a *conditional installed
comparison* (readiness plan §2 gate 2), never a product, delay-to-hardware or preference claim.
Nothing here writes a score id, changes a frozen number, or authorises dispatch.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

__all__ = [
    "SESSION_SCHEMA",
    "STALE_EVIDENCE_CODES",
    "SessionRefusal",
    "InstalledSelection",
    "select_assembly",
    "clearance_reading",
    "CLEARANCE_CUTOFF_MM",
    "run_installed_session",
    "historical_field_record",
    "compare_alignment",
    "save_session",
    "open_session",
]

#: Session record schema.  Bumped only when a reader could misread an older file.
SESSION_SCHEMA = "hornlab-installed-session-v1"

#: Refusal codes a UI may branch on.  Stable strings, not free text.
REFUSED_DESIGN = "REFUSED_DESIGN"
REFUSED_CABINET = "REFUSED_CABINET"
REFUSED_POSE_POLICY = "REFUSED_POSE_POLICY"
REFUSED_POSE_ILLEGAL = "REFUSED_POSE_ILLEGAL"
REFUSED_POSE_UNPROVEN = "REFUSED_POSE_UNPROVEN"
REFUSED_ASYMMETRY = "REFUSED_ASYMMETRY"
REFUSED_STALE = "REFUSED_STALE"
REFUSED_SOURCE_DATA = "REFUSED_SOURCE_DATA"
REFUSED_SOLVER = "REFUSED_SOLVER"
REFUSED_GRID = "REFUSED_GRID"
REFUSED_STORAGE = "REFUSED_STORAGE"
REFUSED_UNAUTHORIZED = "REFUSED_UNAUTHORIZED"
REFUSED_INCOMPARABLE = "REFUSED_INCOMPARABLE"

#: Codes that mean "the stored bytes no longer describe this request" -- a caller may retry with
#: ``mode="solve"``; every other code means the input itself is unsupported.
STALE_EVIDENCE_CODES = (REFUSED_STALE,)

#: The claim a session result may support, stated once so no consumer has to infer it.
CLAIM = ("CONDITIONAL_INSTALLED_COMPARISON: prescribed ideal drive, stored or fresh BEM fields, "
         "report-only crossover alignment. No hardware delay, output, preference or product claim.")


class SessionRefusal(RuntimeError):
    """A supported-path refusal with a stable code, a user sentence and a remedy."""

    def __init__(self, code: str, message: str, remedy: str = "") -> None:
        super().__init__(message)
        self.code = str(code)
        self.message = str(message)
        self.remedy = str(remedy)

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message, "remedy": self.remedy}


# --------------------------------------------------------------------------- selection


@dataclass(frozen=True)
class InstalledSelection:
    """One exact installed assembly: design, cabinet, placement and the evidence behind each."""

    design_hash: str
    box: str
    model: str
    pose_offset_mm: tuple[float, float, float]
    pose_source: str
    pose: Mapping[str, Any] | None
    geometry_id: str | None
    placement_policy_id: str | None
    placement_policy_digest: str | None
    clearance_status: str | None
    support: str | None
    horn_mesh_sha256: str | None
    cabinet_sha256: str | None
    design_source: str
    run_name: str
    clearance: Mapping[str, Any] | None = None
    driver_frame_checked: bool = False
    #: The horn's stored point-grid arrays (inner_points/metadata/sha256...), when this assembly is
    #: built from explicit geometry rather than from the design recipe.  Kept off ``to_dict`` as
    #: arrays: the record carries the hash-only binding instead.
    explicit_geometry: Mapping[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "kind": SESSION_SCHEMA, "design_hash": self.design_hash, "box": self.box,
            "model": self.model, "pose_offset_mm": list(self.pose_offset_mm),
            "pose_source": self.pose_source, "geometry_id": self.geometry_id,
            "placement_policy_id": self.placement_policy_id,
            "placement_policy_digest": self.placement_policy_digest,
            "clearance_status": self.clearance_status, "support": self.support,
            "clearance": dict(self.clearance) if self.clearance else None,
            "driver_frame_checked": bool(self.driver_frame_checked),
            "horn_mesh_sha256": self.horn_mesh_sha256, "cabinet_sha256": self.cabinet_sha256,
            "design_source": self.design_source, "run_name": self.run_name,
        }
        if self.explicit_geometry is not None:
            from . import speaker_solve as ss

            binding = ss.explicit_geometry_binding(
                ss.normalise_explicit_geometry(self.explicit_geometry))
            payload["explicit_geometry"] = binding
        return payload


#: The distance-search ceiling used by ``assembly_pose.resolve_pose(cutoff_m=...)``.  It matters:
#: a reported ``min_distance`` at or above this value is a lower bound ("at least"), not a
#: measurement, and must never be printed as an exact clearance.
CLEARANCE_CUTOFF_MM = 50.0


def clearance_reading(pose_record: Mapping[str, Any], *, cutoff_mm: float = CLEARANCE_CUTOFF_MM) -> dict:
    """Read a pose's clearance without turning the search cutoff into a measurement.

    ``AssemblyPose.achieved_clearance_mm`` is ``min_distance`` from a bounded search; when the true
    gap is larger than the cutoff it saturates at exactly the cutoff.  This reader distinguishes
    the two cases and says which one it saw.
    """
    clearance = pose_record.get("clearance")
    value = pose_record.get("achieved_clearance_mm")
    if value is None and isinstance(clearance, Mapping) and clearance.get("min_distance_m") is not None:
        value = float(clearance["min_distance_m"]) * 1e3
    if value is None:
        return {"status": "unmeasured", "at_least_mm": None, "cutoff_mm": float(cutoff_mm),
                "saturated": False}
    value = float(value)
    saturated = value >= float(cutoff_mm) - 1e-6
    return {"status": "at_least" if saturated else "measured",
            "at_least_mm": value, "cutoff_mm": float(cutoff_mm), "saturated": bool(saturated)}


def _cabinet_dims(box: str) -> dict[str, float]:
    from . import speaker_solve as ss

    if box not in ss.BOXES:
        raise SessionRefusal(REFUSED_CABINET,
                             f"cabinet {box!r} is not a supported library cabinet",
                             f"choose one of {sorted(ss.BOXES)}")
    params = ss.BOXES[box]
    return {"external_width_mm": params["width_m"] * 1e3,
            "external_height_mm": params["height_m"] * 1e3,
            "external_depth_mm": params["depth_m"] * 1e3}


def _policy_for(box: str, ranges=None):
    """The freestanding policy from the spec's own declared bounds, never an invented one."""
    from . import contracts as C
    from .placement.preview import freestanding_policy_for

    dims = _cabinet_dims(box)
    return freestanding_policy_for(ranges or C.AssemblyRanges(),
                                   box_height_mm=dims["external_height_mm"])


def select_assembly(source, *, box: str, model: str = "full", pose_request: Mapping[str, Any] | None = None,
                    pose_offset_mm=None, horn_mesh: str | Path | None = None, ranges=None,
                    runs_root: str | Path | None = None,
                    allow_nested: bool = True,
                    driver_frame: Mapping[str, Any] | None = None,
                    explicit_geometry: Mapping[str, Any] | None = None) -> InstalledSelection:
    """Resolve one exact assembly to a pose this module can hand to the solver.

    ``source`` is any form :func:`speaker_solve.resolve_case` accepts.  Two ways to move the
    horn off the nominal flush placement, and only one may be given:

    * ``pose_offset_mm`` -- ``(dx, dy, dz)`` in millimetres **relative to the nominal solver
      placement** (the convention of ``build_installed``/the stored ``pose_offset_mm``); the
      nominal translation is derived from the horn mesh by ``speaker_solve``.  This is the
      user-facing "lower by / forward by" control.
    * ``pose_request`` -- ``{"dz_mm": float, "dy_mm": float | None, "dx_mm": float,
      "layout": str, "driver_frame": mapping}`` in the absolute :mod:`assembly_pose` frame;
      ``dy_mm=None`` derives the lowest legal height.  Omitted with ``pose_offset_mm`` means the
      stored or nominal placement.

    ``driver_frame`` (or ``pose_request["driver_frame"]``) adds the verified woofer frame solid
    to the clearance test and marks ``driver_frame_checked``.  Refusals, each with its own code,
    are raised before any mesh or solver work.

    ``explicit_geometry`` names the horn's stored point-grid arrays instead of the design recipe
    (the mapping ``build_installed`` takes).  It is validated here (content digest recomputed,
    arrays' span declared) and carried on the selection; the physical identity then binds that
    digest, the arrays' ``row_span`` and the recipe's ``declared_span``.  The arrays' span -- not
    the recipe declaration -- decides the quadrants and symmetry.  A pose for such an assembly
    must be resolved against **that** surface, so ``horn_mesh`` (the exported full surface of the
    same arrays) is required whenever a pose is requested: the design's stored neutral mesh is
    not the same horn.
    """
    from . import assembly_pose as AP
    from . import speaker_solve as ss

    if model not in ("half", "full"):
        raise SessionRefusal(REFUSED_ASYMMETRY, f"model {model!r} is not 'half' or 'full'",
                             "use 'full' for a lateral placement and 'half' otherwise")
    explicit = None
    if explicit_geometry is not None:
        try:
            explicit = ss.normalise_explicit_geometry(explicit_geometry)
        except ss.DesignResolutionError as exc:
            raise SessionRefusal(REFUSED_DESIGN, f"explicit geometry refused: {exc}",
                                 "pass the stored arrays with their matching sha256 and meta") from None
    try:
        resolved = ss.resolve_case(source, box, runs_root=runs_root, allow_nested=allow_nested)
    except ss.DesignResolutionError as exc:
        raise SessionRefusal(REFUSED_DESIGN, str(exc),
                             "select an exact saved design; a hash alone must match one run") from None
    if resolved.box and resolved.box != box:
        raise SessionRefusal(REFUSED_CABINET,
                             f"the stored case is a {resolved.box} case, not {box}",
                             f"re-select with --box {resolved.box}")
    if explicit is not None:
        # Bind the RECIPE's declaration beside the arrays' own span (which decides the mesh).
        try:
            explicit = ss.normalise_explicit_geometry(
                explicit, declared_span=ss.declared_row_span(resolved.cfg))
        except ss.DesignResolutionError as exc:
            raise SessionRefusal(REFUSED_DESIGN, f"explicit geometry refused: {exc}",
                                 "check the config's generator row span") from None

    if pose_request and pose_offset_mm is not None:
        raise SessionRefusal(REFUSED_POSE_POLICY,
                             "pass either pose_request (assembly frame) or pose_offset_mm (solver offset), not both",
                             "use pose_offset_mm=(dx, dy, dz) relative to the nominal placement")
    if not pose_request and pose_offset_mm is None:
        return InstalledSelection(
            design_hash=resolved.design_hash, box=box, model=model,
            pose_offset_mm=tuple(resolved.pose_offset_mm), pose_source=resolved.pose_source,
            pose=None, geometry_id=None, placement_policy_id=None, placement_policy_digest=None,
            clearance_status=None, support=None, horn_mesh_sha256=None, cabinet_sha256=None,
            design_source=f"runs/{resolved.run_name}/designs/{resolved.design_hash}",
            run_name=resolved.run_name, explicit_geometry=explicit)

    if explicit is not None and horn_mesh is None:
        raise SessionRefusal(
            REFUSED_SOURCE_DATA,
            "an explicit geometry must resolve its pose against that exact surface; the design's "
            "stored mesh is the neutral recipe surface, not these arrays",
            "pass horn_mesh with the full surface exported from the explicit arrays")
    pose_path = Path(horn_mesh) if horn_mesh is not None else resolved.stored_mesh
    if not pose_path.is_file():
        raise SessionRefusal(REFUSED_SOURCE_DATA,
                             f"no horn mesh to resolve a pose against: {pose_path}",
                             "pass --horn-mesh with the exported full horn mesh")
    horn_points = ss.read_whole_horn(pose_path)[0]
    requested_offset = None
    request: dict[str, Any] = dict(pose_request or {})
    if pose_offset_mm is not None:
        try:
            requested_offset = tuple(float(v) for v in ss.normalise_pose_offset(pose_offset_mm))
        except ss.DesignResolutionError as exc:
            raise SessionRefusal(REFUSED_POSE_POLICY, f"pose offset rejected: {exc}",
                                 "give (dx, dy, dz) in millimetres relative to the nominal placement") from None
        nominal_mm = [float(v) * 1e3 for v in ss.nominal_translation_m(horn_points, box)]
        absolute = [nominal_mm[i] + requested_offset[i] for i in range(3)]
        request.setdefault("dx_mm", absolute[0])
        request.setdefault("dy_mm", absolute[1])
        request.setdefault("dz_mm", absolute[2])
        request.setdefault("layout", AP.LAYOUT_FREESTANDING)
    if driver_frame is not None and "driver_frame" not in request:
        request["driver_frame"] = dict(driver_frame)
    policy = _policy_for(box, ranges)
    try:
        pose = AP.resolve_pose(
            pose_path, cabinet=_cabinet_dims(box),
            dz_mm=float(request.get("dz_mm", 0.0)),
            dy_mm=(None if request.get("dy_mm") is None else float(request["dy_mm"])),
            dx_mm=float(request.get("dx_mm", 0.0)),
            layout=str(request.get("layout", AP.LAYOUT_FREESTANDING)),
            clearance_mm=float(policy.c_req_mm), horn_design_hash=resolved.design_hash,
            driver_frame=request.get("driver_frame"),
            placement_policy=policy.to_dict())
    except AP.PlacementIllegal as exc:
        raise SessionRefusal(REFUSED_POSE_ILLEGAL, str(exc),
                             "reduce the forward offset or raise the horn") from None
    except (ValueError, TypeError) as exc:
        raise SessionRefusal(REFUSED_POSE_POLICY, f"pose request rejected: {exc}",
                             "check dz_mm/dy_mm units (millimetres) and the declared spec range") from None
    record = pose.to_dict()
    if model == "half" and record["dx_mm"] != 0.0:
        raise SessionRefusal(REFUSED_ASYMMETRY,
                             f"lateral offset {record['dx_mm']:g} mm breaks the x = 0 mirror",
                             "re-select with model='full'")
    if record.get("legal") is not True:
        raise SessionRefusal(REFUSED_POSE_UNPROVEN,
                             f"the resolved pose is not legal (clearance {record.get('clearance', {}).get('status')})",
                             "choose a placement the preview marks PASS")
    offset = ss.pose_offset_from_assembly(record, horn_points, box)
    if requested_offset is not None and any(abs(offset[i] - requested_offset[i]) > 1e-6 for i in range(3)):
        raise SessionRefusal(REFUSED_POSE_POLICY,
                             f"resolved pose offset {offset} disagrees with the requested {requested_offset}",
                             "re-check the horn mesh and offset units")
    return InstalledSelection(
        design_hash=resolved.design_hash, box=box, model=model, pose_offset_mm=offset,
        pose_source="verified_pose", pose=record, geometry_id=record.get("geometry_id"),
        placement_policy_id=(record.get("detail") or {}).get("placement_policy", {}).get("id"),
        placement_policy_digest=(record.get("detail") or {}).get("placement_policy", {}).get("digest"),
        clearance_status=(record.get("clearance") or {}).get("status"),
        support=record.get("support"),
        horn_mesh_sha256=record.get("horn_mesh_sha256"),
        cabinet_sha256=record.get("cabinet_sha256"),
        design_source=f"runs/{resolved.run_name}/designs/{resolved.design_hash}",
        run_name=resolved.run_name,
        clearance=clearance_reading(record),
        driver_frame_checked=bool(request.get("driver_frame")),
        explicit_geometry=explicit)


# --------------------------------------------------------------------------- run


def _case_root(out_dir: str | Path) -> Path:
    return Path(out_dir)


def _runs_root_for(resolved, runs_root) -> Path:
    if runs_root is not None:
        return Path(runs_root)
    run_dir = Path(resolved.run_dir).resolve()
    for parent in (run_dir,) + tuple(run_dir.parents):
        if parent.name == "runs":
            return parent
    return run_dir.parent


def _case_artifacts_present(case_dir: Path) -> bool:
    return any((case_dir / name).exists() for name in ("case.json", "fields.npz", "mesh.msh"))


def _built_only_matches(case_dir: Path, physical_identity: str, offset) -> bool:
    """True when the directory holds only this request's own CPU build (never a solved case)."""
    if (case_dir / "fields.npz").exists():
        return False
    try:
        rec = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not isinstance(rec, dict) or rec.get("status") != "built":
        return False
    if rec.get("physical_identity") != physical_identity:
        return False
    try:
        stored = tuple(float(v) for v in (rec.get("pose_offset_mm") or (0.0, 0.0, 0.0)))
    except (TypeError, ValueError):
        return False
    return stored == tuple(float(v) for v in offset)


def run_installed_session(selection: InstalledSelection, *, out_dir: str | Path,
                          source=None, backend=None, mode: str = "auto",
                          grid: str = "search",
                          f_max_hz: float | None = None, horn_epw: float | None = None,
                          authorized_by: str | None = None,
                          runs_root: str | Path | None = None,
                          allow_nested: bool = True) -> dict:
    """Build, reuse or solve one installed case for this exact assembly and named grid.

    ``mode`` is ``"auto"`` (reuse validated fields, otherwise solve once **with**
    ``authorized_by``), ``"reuse"`` (never solve and never build; a miss is refused as stale) or
    ``"build"`` (CPU only: build and verify the solver input, never solve).

    ``grid`` is an explicit named grid: ``"search"`` (28-point default, preserved) or ``"full"``
    (51-point reference grid, e.g. the stored 7432 control ``g51_a7aba877``).  The selected grid
    enters the physical identity, the solve call and the cache address.

    Reuse is **physical field** reuse: ``case.json`` + ``mesh.msh`` + ``fields.npz`` with the v3
    producer manifest verified by ``speaker_fitness.fields_case_record``; a derived ``score.json``
    is not required and nothing is rewritten on a hit.  A directory that already holds artifacts
    that do not verify for this exact request is refused, never overwritten.  A miss that would
    dispatch a GPU solve requires a non-empty ``authorized_by``.

    A selection carrying ``explicit_geometry`` builds the horn from those arrays and binds their
    content digest into the physical inputs, so the explicit case and the neutral recipe case of
    the same design never share a directory or an identity; a selection without it is unchanged.
    """
    from ..search import speaker_fitness as sf
    from . import speaker_solve as ss

    if mode not in ("auto", "reuse", "build"):
        raise SessionRefusal(REFUSED_SOLVER, f"unknown mode {mode!r}",
                             "use 'auto', 'reuse' or 'build'")
    if source is None:
        raise SessionRefusal(REFUSED_DESIGN,
                             "a session run needs the resolved design source, not only its record",
                             "pass the (run_dir, design_hash) pair or a stored case path as source")
    try:
        freqs = ss.installed_grid_frequencies(grid)
    except ValueError as exc:
        raise SessionRefusal(REFUSED_GRID, str(exc),
                             f"choose one of {list(ss.INSTALLED_GRID_NAMES)}") from None
    try:
        resolved = ss.resolve_case(source, selection.box, runs_root=runs_root,
                                   allow_nested=allow_nested)
    except ss.DesignResolutionError as exc:
        raise SessionRefusal(REFUSED_DESIGN, str(exc)) from None
    if resolved.design_hash != selection.design_hash:
        raise SessionRefusal(REFUSED_DESIGN,
                             f"source resolves {resolved.design_hash}, selection names "
                             f"{selection.design_hash}")

    record_source: dict | None = None
    if resolved.case_json is not None:
        try:
            record_source = json.loads(Path(resolved.case_json).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            record_source = None
    if horn_epw is None and isinstance(record_source, dict) and record_source.get("horn_epw") is not None:
        horn_epw = float(record_source["horn_epw"])
    if horn_epw is None:
        horn_epw = float(getattr(resolved.cfg.mesh, "epw", ss.EPW))
    if f_max_hz is None and isinstance(record_source, dict) and record_source.get("f_max_hz") is not None:
        f_max_hz = float(record_source["f_max_hz"])
    if f_max_hz is None:
        f_max_hz = float(ss.F_MAX_HZ)

    try:
        offset = tuple(float(v) for v in ss.normalise_pose_offset(selection.pose_offset_mm))
    except ss.DesignResolutionError as exc:
        raise SessionRefusal(REFUSED_POSE_POLICY, f"pose offset rejected: {exc}") from None
    placement = dict(selection.pose) if selection.pose is not None else None
    explicit = selection.explicit_geometry
    try:
        physical_inputs = sf.resolved_physical_inputs(
            resolved.design, resolved.cfg, box=selection.box, model=selection.model,
            design_hash=selection.design_hash, pose_offset_mm=offset, grid=grid,
            horn_epw=horn_epw, f_max_hz=f_max_hz, placement=placement,
            explicit_geometry=explicit)
        physical_identity = sf.physical_identity_digest(physical_inputs)
    except Exception as exc:  # noqa: BLE001 - missing/malformed physical data is a refusal
        raise SessionRefusal(REFUSED_SOURCE_DATA,
                             f"cannot resolve the physical identity of this assembly: {exc}",
                             "check the saved design brief (driver exit, source, mesh policy)") from None

    out = _case_root(out_dir)
    case_dir = out / "case"
    existing = _case_artifacts_present(case_dir)
    stored = None
    reused = False
    if mode != "build" or existing:
        stored = sf.fields_case_record(
            case_dir, selection.design_hash, selection.box, selection.model,
            pose_offset_mm=offset, expected_physical=physical_inputs,
            expected_physical_identity=physical_identity)
        reused = stored is not None
    replaceable_build = (existing and not reused and
                         _built_only_matches(case_dir, physical_identity, offset))
    if existing and not reused and not replaceable_build:
        raise SessionRefusal(REFUSED_STORAGE,
                             f"{case_dir} already holds artifacts that do not verify for this "
                             "exact assembly/grid/pose; refusing to overwrite them",
                             "choose a fresh out_dir; historical artifacts are never overwritten")
    if not reused and mode == "reuse":
        raise SessionRefusal(REFUSED_STALE,
                             f"no verified solved case for this exact assembly at {case_dir}",
                             "run with mode='auto' and an authorization to solve it once")
    if not reused and mode == "auto" and not (isinstance(authorized_by, str) and authorized_by.strip()):
        raise SessionRefusal(REFUSED_UNAUTHORIZED,
                             "a GPU solve for this assembly, grid and pose is not authorized",
                             "supply authorized_by from the approved request, or use "
                             "mode='build'/'reuse'")

    built_here = False
    if not reused and mode == "build":
        build_kwargs: dict[str, Any] = {}
        if explicit is not None:
            build_kwargs["explicit_geometry"] = explicit
        if placement is not None:
            build_kwargs["pose"] = placement
        elif offset != (0.0, 0.0, 0.0):
            build_kwargs["pose_offset_mm"] = offset
        try:
            ss.build_installed(
                resolved.design, resolved.cfg, selection.box, case_dir,
                half=(selection.model == "half"), horn_epw=horn_epw, f_max_hz=f_max_hz,
                cabinet_path=resolved.cabinet_mesh, expected_hash=resolved.design_hash,
                label=resolved.label, **build_kwargs)
        except ss.DesignResolutionError as exc:
            raise SessionRefusal(REFUSED_POSE_UNPROVEN, str(exc),
                                 "the placement is not supported for this model") from None
        except (ValueError, KeyError) as exc:
            raise SessionRefusal(REFUSED_CABINET, f"installed build refused: {exc}") from None
        built_here = True
        try:
            rec = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
            rec.update({"physical_identity": physical_identity, "physical_inputs": physical_inputs,
                        "leader_run": resolved.run_name,
                        "grid_id": physical_inputs["numerical"]["grid_id"],
                        "n_frequencies": int(len(freqs))})
            (case_dir / "case.json").write_text(json.dumps(rec, indent=1, default=str),
                                                encoding="utf-8")
        except (OSError, ValueError) as exc:
            raise SessionRefusal(REFUSED_STORAGE,
                                 f"could not record the verified solver input: {exc}") from None
    elif not reused and mode == "auto":
        try:
            sf._solve_and_store(
                resolved.design, resolved.cfg, case_dir=case_dir, box=selection.box,
                backend=backend, design_hash=selection.design_hash,
                half=(selection.model == "half"), pose_offset_mm=offset,
                physical_inputs=physical_inputs, physical_identity=physical_identity,
                pose=placement, horn_epw=horn_epw, f_max_hz=f_max_hz,
                provenance={"leader_run": resolved.run_name},
                runs_root=_runs_root_for(resolved, runs_root),
                explicit_geometry=explicit)
        except Exception as exc:  # noqa: BLE001 - a solver failure is a typed refusal
            raise SessionRefusal(REFUSED_SOLVER, f"installed solve failed: {exc}",
                                 "check the GPU lane, then retry with mode='auto'") from None
        built_here = True

    try:
        record = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SessionRefusal(REFUSED_STORAGE, f"{case_dir}/case.json is unreadable: {exc}",
                             "use a fresh out_dir") from None
    used_offset = tuple(float(v) for v in (record.get("pose_offset_mm") or (0.0, 0.0, 0.0)))
    if used_offset != offset:
        raise SessionRefusal(REFUSED_POSE_UNPROVEN,
                             f"the case records pose {used_offset}, not the selected {offset}",
                             "this is a build that silently replaced the pose; do not use it")

    result: dict[str, Any] = {
        "kind": SESSION_SCHEMA, "claim": CLAIM,
        "selection": selection.to_dict(), "case_dir": str(case_dir),
        "status": "built" if built_here else "reused", "reused": reused,
        "grid": str(grid), "grid_id": physical_inputs["numerical"]["grid_id"],
        "n_frequencies": int(len(freqs)),
        "physical_identity": physical_identity,
        "pose_offset_mm": list(used_offset),
        "horn_translation_m": record.get("horn_translation_m"),
        "horn_translation_nominal_m": record.get("horn_translation_nominal_m"),
        "frame_origin_m": record.get("frame_origin_m"),
        "frame_origin_policy": record.get("frame_origin_policy"),
        "mesh_sha256": (record.get("mesh") or {}).get("sha256"),
        "mesh_points": (record.get("mesh") or {}).get("points"),
        "mesh_triangles": (record.get("mesh") or {}).get("triangles"),
        "quadrants": record.get("quadrants"), "symmetry_plane": record.get("symmetry_plane"),
        "tag_areas_m2": record.get("tag_areas_m2"),
        "placement_policy_id": record.get("placement_policy_id"),
        "placement_policy_digest": record.get("placement_policy_digest"),
        "pose_clearance_status": record.get("pose_clearance_status"),
        "geometry_id": record.get("pose_geometry_id"),
        "leader_run": record.get("leader_run"),
    }
    if record.get("explicit_geometry") is not None:
        result["explicit_geometry"] = record["explicit_geometry"]
    if mode == "build":
        result["status"] = "verified_solver_input"
        result["next"] = "one installed solve is required before any acoustic result exists"
        return result

    if reused:
        result.update({"status": "reused", "reused": True,
                       "mesh_sha256": stored["mesh_sha256"],
                       "fields_sha256": stored["fields_sha256"],
                       "seconds": stored.get("seconds"), "dofs": stored.get("dofs"),
                       "solver_meta": stored.get("solver_meta"),
                       "score_present": stored.get("score_present")})
        return result

    verified = sf.fields_case_record(
        case_dir, selection.design_hash, selection.box, selection.model,
        pose_offset_mm=offset, expected_physical=physical_inputs,
        expected_physical_identity=physical_identity)
    if verified is None:
        raise SessionRefusal(REFUSED_STORAGE,
                             "the freshly solved case does not verify as a physical field case "
                             "(case.json / mesh.msh / fields.npz / producer manifest)",
                             "do not use this case; inspect the solve output")
    result.update({"status": "solved", "reused": False,
                   "mesh_sha256": verified["mesh_sha256"],
                   "fields_sha256": verified["fields_sha256"],
                   "seconds": verified.get("seconds"), "dofs": verified.get("dofs"),
                   "solver_meta": verified.get("solver_meta"),
                   "score_present": verified.get("score_present")})
    return result

# --------------------------------------------------------------------------- comparison


def historical_field_record(case_dir, *, source, box: str, model: str = "full",
                            grid: str = "full", horn_epw: float | None = None,
                            f_max_hz: float | None = None,
                            rebuilt_mesh_sha256: str | None = None,
                            runs_root: str | Path | None = None,
                            allow_nested: bool = True) -> dict:
    """Validate a pre-manifest (historical) solved case as a read-only baseline import.

    The stored campaign cases predate the v3 producer manifest.  This reader checks them against
    the same canonical physical inputs the session computes (frequency grid, angular sampling,
    frozen frame, distance, source basis, solver meta, cabinet and mesh policy) and returns a
    record a comparison/UI can cite as a trusted historical import.  When ``rebuilt_mesh_sha256``
    (the sha of an independent nominal CPU rebuild through ``run_installed_session(mode='build')``)
    is supplied it must equal the stored mesh bytes, proving the historical record is this
    design's full nominal build.  Nothing is written; the historical directory is never modified.
    """
    import hashlib
    import math

    import numpy as np

    from ..search import speaker_fitness as sf
    from . import speaker_solve as ss

    case_dir = Path(case_dir)
    problems: list[str] = []
    try:
        resolved = ss.resolve_case(source, box, runs_root=runs_root, allow_nested=allow_nested)
    except ss.DesignResolutionError as exc:
        raise SessionRefusal(REFUSED_DESIGN, str(exc)) from None
    try:
        freqs_expected = np.asarray(ss.installed_grid_frequencies(grid), dtype=float)
    except ValueError as exc:
        raise SessionRefusal(REFUSED_GRID, str(exc)) from None
    if not all((case_dir / name).is_file() for name in ("case.json", "fields.npz", "mesh.msh")):
        raise SessionRefusal(REFUSED_SOURCE_DATA,
                             f"{case_dir} needs case.json, fields.npz and mesh.msh",
                             "choose a solved stored case directory")
    try:
        case = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
        with np.load(case_dir / "fields.npz") as z:
            freqs = np.asarray(z["freqs_hz"], dtype=float)
            angles = np.asarray(z["angles_deg"], dtype=float)
            tags = [int(t) for t in np.asarray(z["channel_tags"]).ravel()]
            pressure = np.asarray(z["pressure"])
            balloon = np.asarray(z["balloon_pressure"])
            dirs = np.asarray(z["balloon_dirs"], dtype=float)
    except Exception as exc:  # noqa: BLE001
        raise SessionRefusal(REFUSED_SOURCE_DATA,
                             f"cannot read the historical case: {exc}") from None
    epw = float(horn_epw) if horn_epw is not None else float(
        case.get("horn_epw") or case.get("elements_per_wavelength")
        or getattr(resolved.cfg.mesh, "epw", ss.EPW))
    fmax = float(f_max_hz) if f_max_hz is not None else float(case.get("f_max_hz") or ss.F_MAX_HZ)
    try:
        expected = sf.resolved_physical_inputs(
            resolved.design, resolved.cfg, box=box, model=model,
            design_hash=resolved.design_hash, pose_offset_mm=(0.0, 0.0, 0.0),
            grid=grid, horn_epw=epw, f_max_hz=fmax)
    except Exception as exc:  # noqa: BLE001
        raise SessionRefusal(REFUSED_SOURCE_DATA,
                             f"cannot resolve expected physical inputs: {exc}") from None
    if case.get("status") != "solved":
        problems.append(f"status is {case.get('status')!r}, not 'solved'")
    if str(case.get("design_hash") or "") != resolved.design_hash:
        problems.append(f"design_hash {case.get('design_hash')!r} != {resolved.design_hash!r}")
    if str(case.get("box") or "") != str(box):
        problems.append(f"box {case.get('box')!r} != {box!r}")
    try:
        pose_norm = tuple(float(v) for v in ss.normalise_pose_offset(case.get("pose_offset_mm")))
    except Exception:  # noqa: BLE001
        pose_norm = None
    if pose_norm != (0.0, 0.0, 0.0):
        problems.append(f"pose_offset_mm {case.get('pose_offset_mm')!r} is not the nominal placement")
    if bool(case.get("half")):
        problems.append("historical case declares a half model; expected full")
    if case.get("quadrants") not in (None, "1234"):
        problems.append(f"quadrants {case.get('quadrants')!r} is not a full-model declaration")
    if case.get("symmetry_plane") not in (None,):
        problems.append(f"symmetry_plane {case.get('symmetry_plane')!r} is not a full-model declaration")
    if freqs.ndim != 1 or freqs.shape != freqs_expected.shape or \
            not np.allclose(freqs, freqs_expected, rtol=0.0, atol=1e-6):
        problems.append("stored frequency vector differs from the requested grid")
    if angles.ndim != 1 or angles.size < 3 or np.any(np.diff(angles) <= 0.0) \
            or not np.any(np.abs(angles) <= 1e-9):
        problems.append("stored angle grid is malformed")
    expected_tags = [int(t) for t in expected["source"]["excitation_tags"]]
    if tags != expected_tags:
        problems.append(f"channel_tags {tags} != expected {expected_tags}")
    if pressure.ndim != 4 or pressure.shape != (freqs.size, len(tags), 2, angles.size) \
            or not np.all(np.isfinite(pressure)):
        problems.append(f"pressure array malformed {pressure.shape}")
    if balloon.ndim != 3 or balloon.shape[0] != freqs.size or balloon.shape[1] != len(tags) \
            or not np.all(np.isfinite(balloon)):
        problems.append(f"balloon array malformed {balloon.shape}")
    if dirs.ndim != 2 or dirs.shape[1] != 3 or dirs.shape[0] < 1:
        problems.append(f"balloon_dirs malformed {dirs.shape}")
    frame = case.get("frame_origin_m")
    translation = case.get("horn_translation_m")
    if not (isinstance(frame, (list, tuple)) and len(frame) == 3):
        problems.append("frame_origin_m missing")
    elif not (isinstance(translation, (list, tuple)) and len(translation) == 3
              and abs(float(frame[0])) <= 1e-12 and abs(float(frame[2])) <= 1e-12
              and abs(float(frame[1]) - float(translation[1])) <= 1e-9):
        problems.append("frame_origin_m is not the frozen nominal frame (0, nominal_y, 0)")
    if case.get("horn_translation_nominal_m") is not None and isinstance(translation, (list, tuple)):
        if any(abs(float(a) - float(b)) > 1e-9
               for a, b in zip(translation, case["horn_translation_nominal_m"])):
            problems.append("horn_translation_m differs from horn_translation_nominal_m at the nominal pose")
    if case.get("distance_m") is None or abs(float(case["distance_m"]) -
                                              float(expected["numerical"]["solver"]["distance_m"])) > 1e-12:
        problems.append(f"distance_m {case.get('distance_m')!r} != {expected['numerical']['solver']['distance_m']}")
    if case.get("elements_per_wavelength") is None or abs(
            float(case["elements_per_wavelength"]) - float(expected["geometry"]["mesh_spec"]["epw"])) > 1e-9:
        problems.append(f"elements_per_wavelength {case.get('elements_per_wavelength')!r} != "
                        f"{expected['geometry']['mesh_spec']['epw']}")
    if case.get("f_max_hz") is None or abs(float(case["f_max_hz"]) -
                                            float(expected["geometry"]["mesh_spec"]["f_max_hz"])) > 1e-9:
        problems.append(f"f_max_hz {case.get('f_max_hz')!r} != {expected['geometry']['mesh_spec']['f_max_hz']}")
    if str(case.get("cabinet_mesh_sha256") or "") != expected["cabinet"]["cabinet_mesh_sha256"]:
        problems.append("cabinet_mesh_sha256 differs from the library cabinet")
    try:
        case_box_params = sf._plain_json(case.get("box_parameters"), where="case.box_parameters")
    except Exception:  # noqa: BLE001
        case_box_params = None
    if case_box_params != expected["cabinet"]["box_parameters"]:
        problems.append("box_parameters differ from the library box")
    meta = case.get("solver_meta") if isinstance(case.get("solver_meta"), dict) else {}
    if meta.get("source_motion") != "axial":
        problems.append(f"solver_meta.source_motion is {meta.get('source_motion')!r}, not 'axial'")
    if meta.get("cuda_fused") is not True:
        problems.append("solver_meta.cuda_fused is not true")
    convention = str(meta.get("angle_convention", ""))
    if "horizontal" not in convention or "vertical" not in convention:
        problems.append("solver_meta.angle_convention does not declare both planes")
    if not meta.get("balloon_layout"):
        problems.append("solver_meta.balloon_layout missing")
    drive = str(case.get("drive") or "")
    if not drive.startswith("one surface at a time, unit axial ACCELERATION"):
        problems.append("drive declaration is not the unit axial acceleration basis")
    tag_areas = {str(k): float(v) for k, v in (case.get("tag_areas_m2") or {}).items()}
    if not tag_areas or any((not math.isfinite(v)) or v <= 0.0 for v in tag_areas.values()):
        problems.append("tag_areas_m2 missing or non-positive")
    mesh_sha = hashlib.sha256((case_dir / "mesh.msh").read_bytes()).hexdigest()
    mesh = case.get("mesh") if isinstance(case.get("mesh"), dict) else {}
    if str(mesh.get("sha256") or "") != mesh_sha:
        problems.append("mesh.msh sha256 differs from case.json mesh.sha256")
    if rebuilt_mesh_sha256 is not None and str(rebuilt_mesh_sha256) != mesh_sha:
        problems.append(f"stored mesh {mesh_sha[:16]} is not the rebuilt nominal control "
                        f"{str(rebuilt_mesh_sha256)[:16]}")
    fields_sha = hashlib.sha256((case_dir / "fields.npz").read_bytes()).hexdigest()
    if problems:
        raise SessionRefusal(REFUSED_SOURCE_DATA,
                             "historical case failed the compatibility check: " + "; ".join(problems),
                             "do not use it as a matched baseline; re-solve on the requested grid")
    return {
        "kind": "hornlab-historical-field-import-v1", "historical": True,
        "case_dir": str(case_dir), "design_hash": resolved.design_hash, "box": str(box),
        "model": model, "grid_id": expected["numerical"]["grid_id"],
        "n_frequencies": int(freqs.size), "n_angles": int(angles.size),
        "mesh_sha256": mesh_sha, "fields_sha256": fields_sha,
        "mesh_points": mesh.get("points"), "mesh_triangles": mesh.get("triangles"),
        "frame_origin_m": [float(v) for v in frame], "distance_m": float(case["distance_m"]),
        "solver_meta": dict(meta), "channel_tags": tags, "tag_areas_m2": tag_areas,
        "horn_epw": epw, "f_max_hz": fmax,
        "rebuilt_mesh_sha256": rebuilt_mesh_sha256,
        "mesh_rebuild_verified": rebuilt_mesh_sha256 is not None,
        "historical_manifest": {k: case.get(k) for k in
                                ("pose_label", "pose_declaration", "staged_by", "seconds", "dofs")},
    }


def compare_alignment(control_case, variant_case, *, fcs: Sequence[float] | None = None) -> dict:
    """Baseline vs optimised crossover on two stored cases, from one shared contract.

    Both cases are read through :func:`alignment_study.compare_modes`, which already separates the
    frozen in-phase rule, a constrained search and a free bound, refuses an undefined phase, and
    reports both-plane coverage plus protection.  Before any matched delta is reported the two
    field cases are validated for the same frequency grid, angular sampling, observation frame,
    model/numerical identity and source basis; an incompatible pair is a typed refusal.
    """
    from . import alignment_study as al

    try:
        compatibility = al.validate_comparable(control_case, variant_case)
    except al.IncompatibleFields as exc:
        raise SessionRefusal(REFUSED_INCOMPARABLE, str(exc),
                             "compare two cases built on the same frequency grid, frame, model "
                             "and source basis") from None
    out = _compare(control_case, variant_case, al) if fcs is None \
        else _compare(control_case, variant_case, al, fcs=fcs)
    out["compatibility"] = compatibility
    if compatibility.get("legacy_missing_declarations"):
        out["notes"].append(
            "historical record omits " + ", ".join(compatibility["legacy_missing_declarations"]) +
            "; accepted as full only after identical grid/angles/frame/mesh/dof checks")
    return out


def _compare(control_case, variant_case, al, *, fcs=None) -> dict:
    kwargs = {} if fcs is None else {"fcs": fcs}
    base = al.compare_modes(control_case, **kwargs)
    var = al.compare_modes(variant_case, **kwargs)

    def pick(row):
        if row is None:
            return None
        out = {"fc_hz": row["fc_hz"], "slope": row["slope"],
               "woofer_delay_ms": row["woofer_delay_ms"],
               "horn_gain_db": row.get("horn_gain_db", 0.0), "l_spk": row["l_spk"],
               "cancellation_floor_db": row["cancellation_floor_db"],
               "on_axis_ripple_db": row["on_axis_ripple_db"]}
        if row.get("support_gate") is not None:
            out["support_gate"] = row["support_gate"]
        if row.get("sys18_20") is not None:
            out["sys18_20"] = row["sys18_20"]
            out["sys18_40"] = row.get("sys18_40")
        return out

    def side(doc):
        return {"case": doc["case"], "design_hash": doc.get("design_hash"),
                "phase_check": doc["phase_check"], "n_admissible": doc["n_admissible"],
                "fixed": pick(doc["fixed"]), "fixed_at_900": pick(doc.get("fixed_at_900")),
                "constrained": pick(doc["constrained"]), "free": pick(doc["free"])}

    b, v = side(base), side(var)
    out: dict[str, Any] = {
        "kind": "hornlab-installed-alignment-compare-v1", "claim": CLAIM,
        "study_id": base["study_id"], "control": b, "variant": v,
        "delta": {}, "notes": [],
    }
    for key in ("fixed", "constrained"):
        if b[key] and v[key]:
            out["delta"][key] = {
                "l_spk": round(v[key]["l_spk"] - b[key]["l_spk"], 6),
                "on_axis_ripple_db": round(v[key]["on_axis_ripple_db"] - b[key]["on_axis_ripple_db"], 6),
                "seated_cancellation_db": round(
                    v[key]["cancellation_floor_db"]["seated"]
                    - b[key]["cancellation_floor_db"]["seated"], 6),
                "fc_hz": v[key]["fc_hz"], "slope": v[key]["slope"],
                "woofer_delay_ms": v[key]["woofer_delay_ms"],
            }
    if b["phase_check"]["err_deg_exp_minus_iwt"] > b["phase_check"]["err_deg_exp_plus_iwt"]:
        out["notes"].append(
            "phase: the stored fields fit exp(+iwt) rather than the producer's declared "
            "exp(-iwt) (solve/phasor.py); do not export or apply a delay without re-checking "
            "the producer convention")
    out["notes"].append(
        "a lower l_spk is better in this research convention; it is not a preference rating")
    out["notes"].append(
        "delays are relative research values with the historical sign; "
        "woofer_delay_ms is the physical delay and is never a DSP setting")
    return out

# --------------------------------------------------------------------------- persistence


def save_session(document: Mapping[str, Any], path: str | Path) -> Path:
    """Write a session document atomically so a crash never leaves a half file."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(dict(document), indent=1, sort_keys=True, default=str)
    tmp = target.with_name(target.name + ".partial")
    tmp.write_text(payload, encoding="utf-8")
    tmp.replace(target)
    return target


def open_session(path: str | Path) -> dict:
    """Read a saved session and refuse anything this reader does not understand."""
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    kind = doc.get("kind")
    if kind != SESSION_SCHEMA:
        raise SessionRefusal(REFUSED_STALE,
                             f"{path} is {kind!r}, not {SESSION_SCHEMA!r}",
                             "re-run the session with this version; do not hand-edit the file")
    return doc
