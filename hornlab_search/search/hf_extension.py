"""HF band solver: one frequency-specific mesh per HF band, solved as an ordinary solve.

WP-2 of the HF18K plan (``docs/plan/HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md`` §4.2,
§4.5, §5.2).  The module is additive: nothing in ``evaluate``/``config``/``cli`` changes, and
no new cache schema is introduced.  Each HF band is an ordinary solve with its own
``MeshSpec`` (``epw``, ``f_max_hz``) and ``SolveSpec`` (frequency list), so the existing
``design_hash-mesh_hash-solve_hash`` keys and the A1 physics namespace separate it from every
legacy entry.

Design rules taken from the plan, not invented here:

* band specs are ``dataclasses.replace(config.mesh_spec(mode, cfg), epw=…, f_max_hz=…)`` and
  ``dataclasses.replace(config.solve_spec(mode, cfg), freqs_hz=…)``;
* mesh and solve go through the same ``build_mesh`` / ``solve_cache.lookup`` / ``solve_cache.store``
  calls ``search/evaluate.py::_compute_band_split`` uses (that routine is read, never edited);
* the per-band DOF guard refuses BEFORE any solve with the typed status
  ``hf_band_refused_dof`` (``HF_BAND_DOF_MAX`` below the measured 23,850 fit);
* the seam probe is the LOWER band's last frequency solved on the UPPER band's mesh, compared
  with the existing ``SEAM_MAX_AXIS_DB`` / ``SEAM_MAX_BW_DEG`` constants — exactly the
  ``_seam_check`` rule, so the B@12699.21 probe runs on the band-B mesh;
* a missing value is never zero: every band carries one of the typed ``hf_*`` statuses of
  plan §4.3.

No solver, mesher or Green's function is written here; the installed packages do the physics.
"""
from __future__ import annotations

import dataclasses
import json
import logging
import math
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from .. import config as config_mod
from ..design import families
from ..design.generators.registry import GeneratorError
from ..mesh import sizing
from ..mesh.build import (MeshConsistencyError, build_mesh, mounting_of, read_msh_summary)
from ..metrics.polar import beamwidth_deg
from ..solve import cache as solve_cache
from ..types import Design, GeometryInvalidError, MeshResult, MeshTooLargeError, Response
from .evaluate import SEAM_MAX_AXIS_DB, SEAM_MAX_BW_DEG

log = logging.getLogger("hornlab_search.search.hf_extension")

#: Plan §4.2: per-band P1 DOF ceiling.  Below the measured fused-CUDA fit (23,850 DOF) with a
#: ≈3.5 % margin.  ``hf_profiles.HF_BAND_DOF_MAX`` is the owning definition (WP-1) and every real
#: ``HFProfile`` carries ``dof_max``; this copy is the documented fallback for duck-typed profile
#: objects and is asserted equal to the profile module's value in ``test_hf_extension.py``.
HF_BAND_DOF_MAX = 23000

#: Plan §4.3 status vocabulary.  A missing value is never zero: every band/design carries one
#: of these strings.
HF_STATUS_OK = "hf_ok"
HF_STATUS_REFUSED_DOF = "hf_band_refused_dof"
HF_STATUS_REFUSED_MESH = "hf_band_refused_mesh"
HF_STATUS_MESH_FAILED = "hf_mesh_failed"
HF_STATUS_SOLVE_FAILED = "hf_solve_failed"
HF_STATUS_SEAM_FAIL = "hf_seam_fail"
HF_STATUS_PLANE_UNMEASURED = "hf_plane_unmeasured"
HF_STATUS_NOT_EVALUATED = "hf_not_evaluated"

HF_STATUSES = (
    HF_STATUS_OK,
    HF_STATUS_REFUSED_DOF,
    HF_STATUS_REFUSED_MESH,
    HF_STATUS_MESH_FAILED,
    HF_STATUS_SOLVE_FAILED,
    HF_STATUS_SEAM_FAIL,
    HF_STATUS_PLANE_UNMEASURED,
    HF_STATUS_NOT_EVALUATED,
)

#: Overall-status precedence: a refusal/failure outranks a seam/plane status; ``hf_ok`` last.
_STATUS_PRECEDENCE = (
    HF_STATUS_REFUSED_DOF,
    HF_STATUS_REFUSED_MESH,
    HF_STATUS_MESH_FAILED,
    HF_STATUS_SOLVE_FAILED,
    HF_STATUS_NOT_EVALUATED,
    HF_STATUS_SEAM_FAIL,
    HF_STATUS_PLANE_UNMEASURED,
    HF_STATUS_OK,
)

#: Seam verdicts.  ``pass``/``fail`` are assessable; the other two say why no number exists.
SEAM_PASS = "pass"
SEAM_FAIL = "fail"
SEAM_NOT_APPLICABLE = "not_applicable"
SEAM_NOT_ASSESSABLE = "not_assessable"

#: ``band_meta.json`` schema written next to every band's mesh/response.  The quadrature bench
#: (``tools/bench/beat_quadrature_bench.py``) consumes it to rebuild the exact SolveSpec.
BAND_META_SCHEMA = "hf_band_meta_v1"


class HfProfileUnavailable(RuntimeError):
    """The WP-1 profile module (``hornlab_search.search.hf_profiles``) is not importable.

    ``hf_extension`` deliberately does not define the profile frequencies itself: HF18K §4.2
    makes ``hf_profiles.py`` their single source.  Until that module lands, tools can call
    :func:`solve_hf_bands` with any duck-typed profile; only the CLI's ``--profile``/``--fidelity``
    drafts need the module.
    """


class HfBandError(ValueError):
    """Invalid band/profile selection or observation override (a usage error, not a solver row)."""


# ------------------------------------------------------------------ profile loading


def _import_hf_profiles():
    """Import the WP-1 profile module lazily (kept as a seam so tests can fake it)."""
    import importlib

    try:
        return importlib.import_module("hornlab_search.search.hf_profiles")
    except ImportError as exc:  # pragma: no cover - exercised through the fake in tests
        raise HfProfileUnavailable(
            "hornlab_search.search.hf_profiles is not importable; WP-1 must land "
            "hf_profiles.py before hf_band_audit.py --profile/--fidelity can build a draft "
            f"profile ({exc})") from exc


def load_profile(kind: str, *, epw_a: float | None = None, epw_b: float | None = None,
                 epw_ref: float | None = None, epw_low: float | None = None):
    """Build a draft profile through the WP-1 interface.

    ``kind`` is ``ext`` / ``audit`` / ``rough_full``.  The function names are the WP-1 contract
    (HF18K §4.2, §5.1): ``hf18k_ext_draft(epw_a, epw_b)``, ``hf18k_audit_draft(epw_ref)`` and
    ``rough_full_draft(epw_low, epw_a, epw_b)``.  No profile constant is duplicated here.
    """
    mod = _import_hf_profiles()
    kind = str(kind).strip().lower()
    if kind == "ext":
        if epw_a is None or epw_b is None:
            raise HfBandError("--profile ext needs --epw-a and --epw-b")
        return mod.hf18k_ext_draft(float(epw_a), float(epw_b))
    if kind == "audit":
        if epw_ref is None:
            raise HfBandError("--profile audit needs --epw-ref")
        return mod.hf18k_audit_draft(float(epw_ref))
    if kind == "rough_full":
        if epw_low is None or epw_a is None or epw_b is None:
            raise HfBandError(
                "--fidelity rough_full needs --epw-low, --epw-a and --epw-b")
        return mod.rough_full_draft(float(epw_low), float(epw_a), float(epw_b))
    raise HfBandError(f"unknown profile kind {kind!r}; expected ext, audit or rough_full")


# ------------------------------------------------------------------ band selection


def _band_name(band) -> str:
    name = getattr(band, "name", None)
    if name is None or str(name).strip() == "":
        raise HfBandError(f"band {band!r} has no name")
    return str(name)


def _band_freqs(band, *, cfg=None, mode: str | None = None) -> tuple[float, ...]:
    """A band's solved frequencies; the rough profile's legacy band takes the RUN's grid.

    ``hf_profiles`` marks that one band ``freqs_hz=None, freqs_source="run_legacy_le_8khz"``
    (a profile cannot know a run's screen grid).  The consumer fills it from
    ``config.mode_freqs(mode, cfg)`` clipped to the band's 8000 Hz top — the documented
    WP-1/WP-2 split.
    """
    raw = getattr(band, "freqs_hz", None)
    if raw is None:
        source = str(getattr(band, "freqs_source", "literal"))
        if source != "run_legacy_le_8khz":
            raise HfBandError(f"band {_band_name(band)!r} has no freqs_hz")
        if cfg is None or mode is None:
            raise HfBandError(
                f"band {_band_name(band)!r} takes the run's legacy <= 8 kHz grid; the caller "
                "must pass cfg and mode")
        f_max = float(getattr(band, "f_max_hz", 0.0) or 0.0)
        raw = tuple(float(f) for f in config_mod.mode_freqs(mode, cfg)
                    if float(f) <= f_max * (1.0 + 1e-9))
        if not raw:
            raise HfBandError(
                f"band {_band_name(band)!r}: the run's {mode} grid has no frequency at or "
                f"below {f_max:g} Hz")
    freqs = tuple(float(f) for f in raw)
    if not freqs:
        raise HfBandError(f"band {_band_name(band)!r} has an empty frequency list")
    if any(not math.isfinite(f) or f <= 0.0 for f in freqs):
        raise HfBandError(f"band {_band_name(band)!r} has non-positive/non-finite frequencies")
    if any(b <= a for a, b in zip(freqs, freqs[1:])):
        raise HfBandError(f"band {_band_name(band)!r} frequencies must be strictly increasing")
    return freqs


def _replace_band_freqs(band, freqs: tuple[float, ...]):
    kwargs = {"freqs_hz": tuple(float(f) for f in freqs)}
    if str(getattr(band, "freqs_source", "literal")) != "literal":
        # ``HFBand`` requires the source tag to agree with a literal frequency list.
        kwargs["freqs_source"] = "literal"
    return dataclasses.replace(band, **kwargs)


def select_bands(profile, *, bands: list[str] | None = None,
                 freqs_hz: list[float] | None = None, cfg=None,
                 mode: str | None = None) -> list:
    """Filter ``profile.bands`` by name and/or an explicit frequency subset (validation subsets).

    ``--bands`` and ``--freqs`` exist for the WP-6M ladder only; the returned bands still carry
    the profile's ``epw``/``f_max_hz``.  A frequency that matches no selected band is an error:
    a typo must never silently drop a sample.
    """
    all_bands = list(getattr(profile, "bands", ()) or ())
    if not all_bands:
        raise HfBandError("profile has no bands")
    selected = all_bands
    if bands:
        wanted = [str(b).strip().lower() for b in bands if str(b).strip()]
        by_name = {_band_name(b).strip().lower(): b for b in all_bands}
        unknown = [w for w in wanted if w not in by_name]
        if unknown:
            raise HfBandError(
                f"--bands {unknown} not in the profile {list(by_name)}")
        keep = set(wanted)
        selected = [b for b in all_bands if _band_name(b).strip().lower() in keep]
        if not selected:
            raise HfBandError("--bands selected no profile band")
    wanted_f = [float(f) for f in (freqs_hz or ())]
    if wanted_f:
        if any(not math.isfinite(f) or f <= 0.0 for f in wanted_f):
            raise HfBandError("--freqs must be positive finite frequencies")
        matched: set[float] = set()
        filtered = []
        for band in selected:
            keep = []
            for f in _band_freqs(band, cfg=cfg, mode=mode):
                if any(math.isclose(f, w, rel_tol=0.0, abs_tol=1e-6) for w in wanted_f):
                    keep.append(f)
                    matched.add(round(f, 6))
            if keep:
                filtered.append(_replace_band_freqs(band, tuple(keep)))
        missing = [w for w in wanted_f if round(w, 6) not in matched]
        if missing:
            raise HfBandError(
                f"--freqs {missing} do not appear in the selected profile bands")
        selected = filtered
    if not selected:
        raise HfBandError("no profile band left after --bands/--freqs filtering")
    return selected


# ------------------------------------------------------------------ observation overrides


def _observation_overrides(profile, cli_overrides: dict | None) -> dict:
    """Profile constants first, explicit CLI values last (CLI wins)."""
    out: dict = {}
    block = getattr(profile, "observation_overrides", None) or {}
    if isinstance(block, dict):
        for key in ("distance_m", "angle_count", "balloon_points"):
            if block.get(key) is not None:
                out[key] = block[key]
    for key, value in (cli_overrides or {}).items():
        if value is not None:
            if key not in ("distance_m", "angle_count", "balloon_points"):
                raise HfBandError(f"unsupported observation override {key!r}")
            out[key] = value
    return out


def _apply_observation(observation, overrides: dict):
    """Return an ObservationSpec with validated overrides; never silently changes semantics."""
    if not overrides:
        return observation
    raw_angle_count = overrides.get("angle_count", observation.angle_count)
    angle_count = int(raw_angle_count)
    if float(raw_angle_count) != float(angle_count):
        raise HfBandError("--angle-count must be an integer")
    if angle_count < 3 or angle_count % 2 == 0:
        raise HfBandError(
            f"--angle-count must be an odd integer >= 3 (needs an exact 0 deg sample), "
            f"got {angle_count}")
    distance_m = float(overrides.get("distance_m", observation.distance_m))
    if not (math.isfinite(distance_m) and distance_m > 0.0):
        raise HfBandError(f"--distance-m must be positive finite, got {distance_m!r}")
    balloon = bool(observation.balloon)
    points = int(observation.balloon_points)
    if "balloon_points" in overrides:
        points = int(overrides["balloon_points"])
        if points < 0:
            raise HfBandError(f"--balloon-points must be >= 0, got {points}")
        # An explicit point count is an explicit balloon request: 0 turns the balloon off,
        # N > 0 turns it on.  It is a CLI observation override, not a new config key.
        balloon = points > 0
    if balloon and points < 6:
        raise HfBandError(
            f"balloon_points must be >= 6 when the balloon is on, got {points}")
    return dataclasses.replace(observation, distance_m=distance_m, angle_count=angle_count,
                               balloon=balloon, balloon_points=points)


# ------------------------------------------------------------------ specs / planning


def band_specs(mode: str, cfg, band, observation_overrides: dict | None = None, *,
               dof_max: int | None = None):
    """``(MeshSpec, SolveSpec)`` for one HF band, exactly per HF18K §4.2/§5.2.

    The band's mesh triangle ceiling is raised to the ceiling derived from the PROFILE's
    ``dof_max`` (HF18K §4.2: ``HF_BAND_DOF_MAX = 23000``).  The run's own screen/verify cap (for
    example 8,900 on some archived configs) is a legacy-band resource guard, not the HF band
    guard; leaving it in ``MeshSpec.max_triangles`` made ``build_mesh`` refuse a 10,053-DOF HF
    band that is well under the measured 23,850 fit.  ``max()`` keeps a larger run cap intact,
    so configs already sized for HF keep their exact ``MeshSpec`` hash.  The profile's
    ``n_dof > dof_max`` check remains the sole HF-band DOF refusal.

    Callers must also pass ``mode=None`` to ``build_mesh``: a concrete mode makes
    ``sizing.dof_cap_for`` return that mode's config cap (8,900 here) regardless of
    ``max_triangles``.  With ``mode=None`` the cap is inferred from the raised
    ``max_triangles`` (exactly ``dof_max`` when the run cap is smaller).
    """
    name = _band_name(band)
    freqs = _band_freqs(band, cfg=cfg, mode=mode)
    f_max = float(getattr(band, "f_max_hz", 0.0) or 0.0)
    epw = float(getattr(band, "epw", 0.0) or 0.0)
    if not (math.isfinite(f_max) and f_max > 0.0):
        raise HfBandError(f"band {name!r} has an invalid f_max_hz {f_max!r}")
    if not (math.isfinite(epw) and epw > 0.0):
        raise HfBandError(f"band {name!r} has an invalid epw {epw!r}")
    if freqs[-1] > f_max * (1.0 + 1e-9):
        raise HfBandError(
            f"band {name!r}: top frequency {freqs[-1]:g} Hz exceeds f_max_hz {f_max:g} Hz")
    mspec = dataclasses.replace(config_mod.mesh_spec(mode, cfg), epw=epw, f_max_hz=f_max)
    cap = int(HF_BAND_DOF_MAX if dof_max is None else dof_max)
    hf_tri = sizing.max_triangles_for(
        cap, mspec.quadrants, cfg.mesh.dof_per_triangle,
        float(getattr(cfg.mesh, "max_triangle_slack", 1.15)))
    mspec = dataclasses.replace(mspec,
                                max_triangles=max(int(mspec.max_triangles), int(hf_tri)))
    sspec = dataclasses.replace(config_mod.solve_spec(mode, cfg), freqs_hz=freqs)
    if observation_overrides:
        sspec = dataclasses.replace(
            sspec, observation=_apply_observation(sspec.observation, observation_overrides))
    return mspec, sspec


def _safe_name(name: str) -> str:
    out = "".join(c if (c.isalnum() or c in "-_.") else "_" for c in str(name))
    return out or "band"


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=1, sort_keys=True, default=str) + "\n",
                    encoding="utf-8")


def _dof_from_mesh(mesh: MeshResult) -> tuple[int | None, int | None, str]:
    """(P1 DOF, triangles, source) read from the mesh file without solving.

    ``beat`` reports ``p1_dof_count == mesh_info.n_vertices`` (``solve/beat.py`` module notes);
    ``read_msh_summary`` returns that node count as ``n_nodes_used``.  Reading the .msh works for
    both the formula route (which also writes ``mesh_meta.json``) and the point-grid route (which
    does not), so the DOF guard never depends on a sidecar file.
    """
    summary = read_msh_summary(Path(mesh.path))
    n_dof = summary.get("n_nodes_used")
    n_tri = summary.get("n_triangles", mesh.n_triangles)
    return (None if n_dof is None else int(n_dof),
            None if n_tri is None else int(n_tri), "mesh_nodes_used")


def _band_key(design: Design, mspec, sspec, cfg) -> str:
    """The solve-cache key: the band-split key plus ``evaluate``'s mounting suffix.

    ``_compute_band_split`` uses the bare three-hash key; ``evaluate`` adds
    ``families.mounting_key(mounting_of(cfg))`` because ``MeshSpec.hash`` does not know the rear
    enclosure (evaluate.py:990-991).  The suffix is included here so an HF band can never return
    a response solved for a different enclosure; it is empty for freestanding designs, so the
    common Home key is byte-identical to the band-split pattern.
    """
    key = solve_cache.key(design.hash(), mspec.hash(), sspec.hash())
    mkey = families.mounting_key(mounting_of(cfg))
    return f"{key}-{mkey}" if mkey else key


@dataclass
class BandPlan:
    """One band after mesh/DOF planning (no solver)."""
    name: str
    freqs_hz: tuple[float, ...]
    f_max_hz: float
    epw: float
    bdir: Path
    mesh_spec: Any
    solve_spec: Any
    mesh: MeshResult | None = None
    status: str = HF_STATUS_OK
    error: str = ""
    guard: str | None = None          # "hf_band_dof_max" | "mesh_triangle_cap"
    n_dof: int | None = None
    n_triangles: int | None = None
    n_dof_source: str | None = None
    mesh_seconds: float = 0.0
    res_mm: dict = field(default_factory=dict)
    bbox_m: tuple | None = None
    quadrants: str | None = None
    symmetry_plane: str | None = None


def plan_hf_bands(design: Design, cfg, mode: str, design_dir: Path, profile, *, ctx=None,
                  bands: list[str] | None = None,
                  freqs_hz: list[float] | None = None,
                  observation_overrides: dict | None = None) -> dict:
    """Build every selected band mesh and apply the DOF guard.  Never calls a solver.

    Returns ``{"schema", "profile_id", "dof_max", "bands": [BandPlan...],
    "observation_overrides": {...}, "status": overall}``.  Mesh refusals become typed band
    statuses; the silent-killer classes (``MeshConsistencyError``/``SymmetryMismatchError``)
    propagate because they are bugs, not bad candidates.
    """
    if mode not in config_mod.MODES:
        raise HfBandError(f"mode {mode!r} is not one of {list(config_mod.MODES)}")
    selected = select_bands(profile, bands=bands, freqs_hz=freqs_hz, cfg=cfg, mode=mode)
    dof_max = int(getattr(profile, "dof_max", HF_BAND_DOF_MAX) or HF_BAND_DOF_MAX)
    if dof_max <= 0:
        raise HfBandError(f"profile dof_max must be positive, got {dof_max}")
    obs_over = _observation_overrides(profile, observation_overrides)
    design_dir = Path(design_dir)
    mesh_cache_root = getattr(ctx, "mesh_cache_root", None) if ctx is not None else None
    plans: list[BandPlan] = []
    for band in selected:
        name = _band_name(band)
        mspec, sspec = band_specs(mode, cfg, band, obs_over, dof_max=dof_max)
        bdir = design_dir / "bands" / _safe_name(name)
        plan = BandPlan(name=name, freqs_hz=tuple(float(f) for f in sspec.freqs_hz),
                        f_max_hz=float(mspec.f_max_hz), epw=float(mspec.epw), bdir=bdir,
                        mesh_spec=mspec, solve_spec=sspec)
        try:
            # mode=None is REQUIRED: a concrete mode makes build_mesh use that mode's config cap
            # (the run's legacy 8,900 here), ignoring the band spec's raised max_triangles.  The
            # band spec's cap (from the profile's dof_max) is the resource guard.
            mesh = build_mesh(design, mspec, cfg, bdir, mode=None, cache_dir=mesh_cache_root)
        except MeshTooLargeError as exc:
            plan.status, plan.guard = HF_STATUS_REFUSED_DOF, "mesh_triangle_cap"
            plan.error = f"mesh triangle/DOF cap: {exc}"
        except (GeometryInvalidError, GeneratorError) as exc:
            plan.status = HF_STATUS_REFUSED_MESH
            plan.error = f"{type(exc).__name__}: {exc}"
        except MeshConsistencyError:
            # Units / symmetry-flag bugs stop the run (01_CONTRACTS §15); never a status row.
            raise
        except Exception as exc:  # noqa: BLE001 - any other mesher failure is a typed row
            plan.status = HF_STATUS_MESH_FAILED
            plan.error = f"{type(exc).__name__}: {exc}"
        else:
            plan.mesh = mesh
            plan.mesh_seconds = float(mesh.seconds)
            plan.res_mm = dict(mesh.res_mm or {})
            plan.bbox_m = tuple(mesh.bbox_m or ())
            plan.quadrants = mesh.quadrants
            plan.symmetry_plane = mesh.symmetry_plane
            try:
                n_dof, n_tri, source = _dof_from_mesh(mesh)
            except Exception as exc:  # noqa: BLE001 - unreadable mesh is a mesh failure
                plan.status = HF_STATUS_MESH_FAILED
                plan.error = f"read_msh_summary: {type(exc).__name__}: {exc}"
            else:
                plan.n_dof, plan.n_triangles, plan.n_dof_source = n_dof, n_tri, source
                if n_dof is not None and n_dof > dof_max:
                    plan.status, plan.guard = HF_STATUS_REFUSED_DOF, "hf_band_dof_max"
                    plan.error = (
                        f"band {name!r}: {n_dof} P1 DOF > HF_BAND_DOF_MAX {dof_max}; "
                        "no solve")
        _write_json(bdir / "band_meta.json", _band_meta(design, cfg, mode, plan, obs_over,
                                                        dof_max))
        plans.append(plan)
    return {
        "schema": BAND_META_SCHEMA,
        "profile_id": str(getattr(profile, "profile_id", "") or ""),
        "dof_max": dof_max,
        "observation_overrides": dict(obs_over),
        "bands": plans,
        "status": _overall_status([p.status for p in plans]),
    }


def _band_meta(design: Design, cfg, mode: str, plan: BandPlan, obs_over: dict,
               dof_max: int) -> dict:
    """The per-band sidecar (spec, mesh identity, status) consumed by the bench and evidence."""
    sspec = plan.solve_spec
    obs = sspec.observation
    return {
        "schema": BAND_META_SCHEMA,
        "band": plan.name,
        "design_hash": design.hash(),
        "mode": mode,
        "freqs_hz": [float(f) for f in plan.freqs_hz],
        "f_max_hz": float(plan.f_max_hz),
        "epw": float(plan.epw),
        "dof_max": int(dof_max),
        "max_triangles": int(plan.mesh_spec.max_triangles),
        "hf_max_triangles": int(sizing.max_triangles_for(
            int(dof_max), plan.mesh_spec.quadrants, cfg.mesh.dof_per_triangle,
            float(getattr(cfg.mesh, "max_triangle_slack", 1.15)))),
        "mesh_spec_hash": plan.mesh_spec.hash(),
        "solve_spec_hash": sspec.hash(),
        "solve_spec": {
            "mode": sspec.mode,
            "freqs_hz": [float(f) for f in sspec.freqs_hz],
            "backend": sspec.backend,
            "gmres_tol": float(sspec.gmres_tol),
            "extra": dict(sspec.extra or {}),
            "observation": {
                "distance_m": float(obs.distance_m),
                "angle_count": int(obs.angle_count),
                "balloon": bool(obs.balloon),
                "balloon_points": int(obs.balloon_points),
            },
        },
        "observation_overrides": dict(obs_over),
        "status": plan.status,
        "error": plan.error,
        "guard": plan.guard,
        "mesh_path": None if plan.mesh is None else str(Path(plan.mesh.path).resolve()),
        "n_dof": plan.n_dof,
        "n_triangles": plan.n_triangles,
        "n_dof_source": plan.n_dof_source,
        "mesh_seconds": float(plan.mesh_seconds),
        "res_mm": dict(plan.res_mm),
        "bbox_m": None if plan.bbox_m is None else [float(v) for v in plan.bbox_m],
        "quadrants": plan.quadrants,
        "symmetry_plane": plan.symmetry_plane,
        "backend": getattr(sspec, "backend", None),
        "rear_res_factor": float(getattr(cfg.mesh, "rear_res_factor", 1.0) or 1.0),
    }


def _overall_status(statuses: list[str]) -> str:
    wanted = set(statuses)
    for status in _STATUS_PRECEDENCE:
        if status in wanted:
            return status
    return HF_STATUS_OK


# ------------------------------------------------------------------ seam comparisons


def seam_delta(lower: Response, lower_index: int, upper: Response, upper_index: int) -> dict:
    """The ``_seam_check`` comparison: lower-mesh value minus upper-mesh value at one frequency.

    ``lower_index`` / ``upper_index`` address the same physical frequency in the two responses
    (the lower band's value and the probe solved on the upper mesh).  Pass/fail uses the frozen
    ``SEAM_MAX_AXIS_DB`` / ``SEAM_MAX_BW_DEG`` constants; no new threshold.
    """
    # Each response may have its own angle count (the legacy seam can compare a 73-angle legacy
    # cut with a profile-181 HF cut); use each grid's own on-axis index.
    lower_ax = float(np.asarray(lower.spl_h_db, dtype=float)[lower_index, lower.axis_index])
    upper_ax = float(np.asarray(upper.spl_h_db, dtype=float)[upper_index, upper.axis_index])
    bw_lh, _ = beamwidth_deg(lower.h_angles_deg,
                             np.asarray(lower.spl_h_db, dtype=float)[lower_index])
    bw_uh, _ = beamwidth_deg(upper.h_angles_deg,
                             np.asarray(upper.spl_h_db, dtype=float)[upper_index])
    bw_lv, _ = beamwidth_deg(lower.v_angles_deg,
                             np.asarray(lower.spl_v_db, dtype=float)[lower_index])
    bw_uv, _ = beamwidth_deg(upper.v_angles_deg,
                             np.asarray(upper.spl_v_db, dtype=float)[upper_index])
    d_ax = lower_ax - upper_ax
    d_h = float(bw_lh - bw_uh)
    d_v = float(bw_lv - bw_uv)
    return {
        "freq_hz": float(np.asarray(upper.freqs_hz, dtype=float)[upper_index]),
        "on_axis_delta_db": d_ax,
        "bw_h_delta_deg": d_h,
        "bw_v_delta_deg": d_v,
        "status": SEAM_PASS if (
            abs(d_ax) <= SEAM_MAX_AXIS_DB and abs(d_h) <= SEAM_MAX_BW_DEG
            and abs(d_v) <= SEAM_MAX_BW_DEG) else SEAM_FAIL,
        "pass": bool(abs(d_ax) <= SEAM_MAX_AXIS_DB and abs(d_h) <= SEAM_MAX_BW_DEG
                     and abs(d_v) <= SEAM_MAX_BW_DEG),
    }


def index_of(resp: Response, freq_hz: float) -> int | None:
    freqs = np.asarray(resp.freqs_hz, dtype=float)
    hit = np.flatnonzero(np.isclose(freqs, float(freq_hz), rtol=0.0, atol=1e-6))
    return int(hit[0]) if hit.size else None


def _seam_checks(plans: list[BandPlan], responses: dict[str, Response], backend, ctx,
                 design: Design, cfg, mode: str, observation_overrides: dict) -> dict:
    """Internal band-to-band seams: the lower band's last frequency on the UPPER band's mesh."""
    out: dict = {}
    root = getattr(ctx, "solve_cache_root", None) if ctx is not None else None
    for lo, hi in zip(plans, plans[1:]):
        f_seam = float(max(lo.freqs_hz))
        label = f"{lo.name}->{hi.name}@{f_seam:.2f}"
        low_resp = responses.get(lo.name)
        if low_resp is None:
            out[label] = {"status": SEAM_NOT_ASSESSABLE, "freq_hz": f_seam,
                          "reason": f"lower band {lo.name!r} has no usable response"}
            continue
        # Is the boundary frequency defined in the lower band's own response?  (The ext profile
        # repeats 12699.21 in band B; a partition like split_freq_bands does not.)
        if index_of(low_resp, f_seam) is None:
            out[label] = {"status": SEAM_NOT_ASSESSABLE, "freq_hz": f_seam,
                          "reason": "lower band response lacks its own top frequency"}
            continue
        if hi.mesh is None or hi.status != HF_STATUS_OK or hi.name not in responses:
            out[label] = {"status": SEAM_NOT_ASSESSABLE, "freq_hz": f_seam,
                          "reason": f"upper band {hi.name!r} has no usable response "
                                    f"({hi.status}: {hi.error})"}
            continue
        seam_spec = dataclasses.replace(hi.solve_spec, freqs_hz=(f_seam,))
        key = _band_key(design, hi.mesh_spec, seam_spec, cfg)
        probe = solve_cache.lookup(key, root) if root is not None else None
        from_disk = probe is not None
        if probe is None:
            outcome = backend.solve(hi.mesh, seam_spec)
            if not outcome.ok or outcome.response is None:
                out[label] = {
                    "status": SEAM_NOT_ASSESSABLE, "freq_hz": f_seam,
                    "reason": (outcome.message or "seam solve failed")[:1000],
                    "probe_cache_key": key, "from_disk": False,
                }
                continue
            probe = outcome.response
            if root is not None:
                try:
                    solve_cache.store(key, root, probe, {
                        "ok": True, "objective": None, "n_dof": probe.n_dof, "mode": mode})
                except Exception as exc:  # noqa: BLE001 - seam bookkeeping only
                    log.warning("HF seam solve cache write failed for %s: %s", key, exc)
        probe_index = index_of(probe, f_seam)
        if probe_index is None:
            out[label] = {"status": SEAM_NOT_ASSESSABLE, "freq_hz": f_seam,
                          "reason": "seam probe response does not carry the probe frequency"}
            continue
        seam = seam_delta(low_resp, index_of(low_resp, f_seam), probe, probe_index)
        seam["probe_freq_hz"] = f_seam
        seam["probe_band"] = hi.name
        seam["probe_mesh_path"] = None if hi.mesh is None else str(Path(hi.mesh.path).resolve())
        seam["probe_mesh_hash"] = hi.mesh_spec.hash()
        seam["probe_solve_hash"] = seam_spec.hash()
        seam["probe_cache_key"] = key
        seam["from_disk"] = bool(from_disk)
        out[label] = seam
    return out


# ------------------------------------------------------------------ stacking


def _stamp_band_meta(plan: BandPlan, row: dict, design: Design) -> None:
    """After a solve, record the final status/solve evidence in ``band_meta.json``.

    The bench filters on ``final_status`` (falling back to the planning ``status``), so a band
    whose audit solve failed is never silently presented as a measured ``hf_ok`` mesh.  The
    assembly/solve/field split goes to its own ``band_solve.json`` sidecar (6T evidence).
    """
    meta_path = Path(plan.bdir) / "band_meta.json"
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        meta = {"schema": BAND_META_SCHEMA, "band": plan.name}
    meta["final_status"] = row.get("status")
    meta["solve"] = {
        "cache_key": row.get("cache_key"), "from_disk": bool(row.get("from_disk")),
        "solve_seconds": row.get("solve_seconds"), "wall_seconds": row.get("wall_seconds"),
        "peak_vram_mb": row.get("peak_vram_mb"), "timings": row.get("timings"),
        "response_n_dof": row.get("response_n_dof"),
        "response_backend": row.get("response_backend"),
    }
    _write_json(meta_path, meta)
    try:
        _write_json(Path(plan.bdir) / "band_solve.json", {
            "schema": "hf_band_solve_v1", "band": plan.name,
            "design_hash": design.hash(), "status": row.get("status"),
            "cache_key": row.get("cache_key"), "from_disk": bool(row.get("from_disk")),
            "solve_seconds": row.get("solve_seconds"),
            "wall_seconds": row.get("wall_seconds"),
            "peak_vram_mb": row.get("peak_vram_mb"), "timings": row.get("timings"),
            "native_diagnostics": row.get("native_diagnostics"),
            "response_n_dof": row.get("response_n_dof"),
            "response_backend": row.get("response_backend"),
        })
    except Exception as exc:  # noqa: BLE001 - sidecar bookkeeping only
        log.warning("HF band solve sidecar write failed for %s: %s", plan.name, exc)


def stack_responses(responses: list[Response], *, keep: str = "first") -> Response | None:
    """Concatenate band responses, keeping ONE value per duplicated seam frequency.

    HF18K §4.2 defines band B to repeat band A's top frequency (12699.21 Hz), so a plain
    ``solve.base.stack_responses`` would refuse the duplicate.  The merged response keeps the
    LOWER band's value (``keep="first"``), matching the band-split semantics where the seam's
    merged value comes from the lower mesh and the probe only checks the upper one.
    """
    responses = [r for r in responses if r is not None]
    if not responses:
        return None
    first = responses[0]
    h_ang = np.asarray(first.h_angles_deg, dtype=float)
    v_ang = np.asarray(first.v_angles_deg, dtype=float)
    freqs: list[float] = []
    rows: list[int] = []
    owners: list[int] = []
    dropped: list[float] = []
    seen: dict[float, int] = {}
    for ri, resp in enumerate(responses):
        if not np.allclose(np.asarray(resp.h_angles_deg, dtype=float), h_ang, rtol=0, atol=1e-9) \
                or not np.allclose(np.asarray(resp.v_angles_deg, dtype=float), v_ang,
                                   rtol=0, atol=1e-9):
            raise ValueError("stack_responses: observation angle grids differ between bands")
        for i, f in enumerate(np.asarray(resp.freqs_hz, dtype=float)):
            key = round(float(f), 6)
            if key in seen:
                if keep == "first":
                    dropped.append(float(f))
                    continue
                raise ValueError(f"stack_responses: duplicate frequency {f:g} Hz")
            seen[key] = len(freqs)
            freqs.append(float(f))
            rows.append(i)
            owners.append(ri)
    owners_arr = np.asarray(owners, dtype=int)
    rows_arr = np.asarray(rows, dtype=int)

    def cat(name: str, required: bool = True):
        arrays = [getattr(r, name) for r in responses]
        if any(a is None for a in arrays):
            if required:
                raise ValueError(f"stack_responses: field {name} is missing on some bands")
            return None
        first_arr = np.asarray(arrays[0])
        out = np.empty((len(freqs),) + first_arr.shape[1:], dtype=first_arr.dtype)
        for o, ri in enumerate(owners):
            out[o] = np.asarray(arrays[ri])[rows_arr[o]]
        return out

    spl_h = cat("spl_h_db")
    spl_v = cat("spl_v_db")
    p_h = cat("p_h", required=False)
    p_v = cat("p_v", required=False)
    z = cat("z_throat", required=False)
    dirs = None
    spl_balloon = None
    p_balloon = None
    if first.balloon_dirs is not None:
        dirs = np.asarray(first.balloon_dirs, dtype=float)
        spl_balloon = cat("spl_balloon_db", required=False)
        p_balloon = cat("p_balloon", required=False)
    meta = dict(first.meta or {})
    meta["hf_band_names"] = [str(getattr(r, "meta", {}).get("band_name", "")) or f"band{i}"
                             for i, r in enumerate(responses)]
    meta["hf_seam_duplicates_dropped_hz"] = sorted(set(dropped))
    return Response(
        freqs_hz=np.asarray(freqs, dtype=float),
        h_angles_deg=h_ang.copy(), v_angles_deg=v_ang.copy(),
        spl_h_db=np.asarray(spl_h), spl_v_db=np.asarray(spl_v),
        balloon_dirs=dirs, spl_balloon_db=None if spl_balloon is None else np.asarray(spl_balloon),
        z_throat=None if z is None else np.asarray(z),
        p_h=None if p_h is None else np.asarray(p_h),
        p_v=None if p_v is None else np.asarray(p_v),
        p_balloon=None if p_balloon is None else np.asarray(p_balloon),
        # A merged multi-band response has no single DOF; do not copy band A's onto the stack.
        backend=first.backend, n_dof=first.n_dof if len(responses) == 1 else None, meta=meta)


# ------------------------------------------------------------------ solving


def solve_hf_bands(design: Design, cfg, mode: str, design_dir: Path, backend, ctx, profile, *,
                   bands: list[str] | None = None,
                   freqs_hz: list[float] | None = None,
                   observation_overrides: dict | None = None) -> dict:
    """Solve every selected HF band (plan §5.2).  Returns per-band responses, statuses and seams.

    Cache behaviour mirrors ``search/evaluate.py::_compute_band_split``: the key is
    ``design_hash-mesh_hash-solve_hash`` (plus the mounting suffix, see :func:`_band_key`), a hit
    skips the solver, and a solved response is stored under ``ctx.solve_cache_root``.  The legacy
    band is NOT touched here: the caller reads it from the source run, never re-solves it.
    """
    plan = plan_hf_bands(design, cfg, mode, design_dir, profile, ctx=ctx, bands=bands,
                         freqs_hz=freqs_hz, observation_overrides=observation_overrides)
    root = getattr(ctx, "solve_cache_root", None) if ctx is not None else None
    responses: dict[str, Response] = {}
    band_rows: dict[str, dict] = {}
    total_solve_seconds = 0.0
    peak_vram = None
    for bp in plan["bands"]:
        row = {
            "band": bp.name, "status": bp.status, "guard": bp.guard, "error": bp.error,
            "freqs_hz": [float(f) for f in bp.freqs_hz], "f_max_hz": bp.f_max_hz,
            "epw": bp.epw, "n_dof": bp.n_dof, "n_triangles": bp.n_triangles,
            "max_triangles": int(bp.mesh_spec.max_triangles),
            "mesh_seconds": bp.mesh_seconds, "from_disk": False, "solve_seconds": 0.0,
            "peak_vram_mb": None, "cache_key": None, "native_diagnostics": None,
            "timings": None, "mesh_path": None if bp.mesh is None else str(Path(bp.mesh.path)),
        }
        if bp.status != HF_STATUS_OK or bp.mesh is None:
            band_rows[bp.name] = row
            continue
        key = _band_key(design, bp.mesh_spec, bp.solve_spec, cfg)
        row["cache_key"] = key
        resp = solve_cache.lookup(key, root) if root is not None else None
        from_disk = resp is not None
        if resp is None:
            t0 = time.perf_counter()
            outcome = backend.solve(bp.mesh, bp.solve_spec)
            wall = time.perf_counter() - t0
            if not outcome.ok or outcome.response is None:
                row["status"] = HF_STATUS_SOLVE_FAILED
                row["error"] = (outcome.message or "solve failed")[:4000]
                row["solve_seconds"] = float(outcome.seconds)
                band_rows[bp.name] = row
                _stamp_band_meta(bp, row, design)
                continue
            resp = outcome.response
            row["solve_seconds"] = float(outcome.seconds)
            if outcome.peak_vram_mb is not None:
                row["peak_vram_mb"] = float(outcome.peak_vram_mb)
                peak_vram = max(peak_vram or 0.0, float(outcome.peak_vram_mb))
            total_solve_seconds += float(outcome.seconds)
            if root is not None:
                try:
                    solve_cache.store(key, root, resp, {
                        "ok": True, "objective": None, "n_dof": resp.n_dof, "mode": mode})
                except Exception as exc:  # noqa: BLE001 - cache write failure is not a solve failure
                    log.warning("HF band solve cache write failed for %s: %s", key, exc)
            row["wall_seconds"] = wall
        else:
            row["solve_seconds"] = 0.0
        response_path = bp.bdir / "response.npz"
        try:
            solve_cache.save_response(response_path, resp)
        except Exception as exc:  # noqa: BLE001 - bookkeeping only
            log.warning("HF band response write failed for %s: %s", response_path, exc)
        responses[bp.name] = resp
        if isinstance(resp.meta, dict):
            resp.meta.setdefault("band_name", bp.name)
        row["from_disk"] = bool(from_disk)
        row["status"] = HF_STATUS_OK
        row["response_path"] = str(response_path)
        row["response_backend"] = resp.backend
        row["response_n_dof"] = resp.n_dof
        row["native_diagnostics"] = (resp.meta or {}).get("native_diagnostics")
        row["timings"] = (resp.meta or {}).get("timings")
        band_rows[bp.name] = row
        _stamp_band_meta(bp, row, design)

    seams = _seam_checks(plan["bands"], responses, backend, ctx, design, cfg, mode,
                         plan["observation_overrides"])
    seam_statuses = [s.get("status") for s in seams.values()]
    overall = _overall_status([r["status"] for r in band_rows.values()])
    if overall == HF_STATUS_OK and SEAM_FAIL in seam_statuses:
        overall = HF_STATUS_SEAM_FAIL
    stacked = stack_responses([responses[bp.name] for bp in plan["bands"]
                               if bp.name in responses]) if responses else None
    return {
        "schema": "hf_bands_v1",
        "profile_id": plan["profile_id"],
        "dof_max": plan["dof_max"],
        "mode": mode,
        "observation_overrides": plan["observation_overrides"],
        "status": overall,
        "bands": band_rows,
        "band_order": [bp.name for bp in plan["bands"]],
        "plans": plan["bands"],
        "responses": responses,
        "stacked": stacked,
        "seams": seams,
        "solve_seconds": total_solve_seconds,
        "peak_vram_mb": peak_vram,
    }


__all__ = [
    "HF_BAND_DOF_MAX",
    "HF_STATUSES", "HF_STATUS_OK", "HF_STATUS_REFUSED_DOF", "HF_STATUS_REFUSED_MESH",
    "HF_STATUS_MESH_FAILED", "HF_STATUS_SOLVE_FAILED", "HF_STATUS_SEAM_FAIL",
    "HF_STATUS_PLANE_UNMEASURED", "HF_STATUS_NOT_EVALUATED",
    "SEAM_PASS", "SEAM_FAIL", "SEAM_NOT_APPLICABLE", "SEAM_NOT_ASSESSABLE",
    "BAND_META_SCHEMA", "BandPlan", "HfBandError", "HfProfileUnavailable",
    "band_specs", "index_of", "load_profile", "plan_hf_bands", "seam_delta", "select_bands",
    "solve_hf_bands", "stack_responses",
]
