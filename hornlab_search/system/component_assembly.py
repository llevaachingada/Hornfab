"""Reusable acoustic components and phase-coherent assembly preview (CPU only).

What this module is
-------------------
The P0 CPU core of the 2026-12-16 reusable-component amendment
(``docs/handoffs/REUSABLE_ACOUSTIC_COMPONENTS_BOUNDARY_LAB_GUI_IMPLEMENTATION_2026-12-16.md``):
one immutable **component radiation artifact** (a solved horn, or a future real cabinet/woofer
field), rigid **poses** in one declared frame, and a **preview evaluation** that uses the existing
crossover engine (:mod:`hornlab_search.system.dsp`, :mod:`hornlab_search.system.combine`) and the
existing installed-replay metric definitions (:mod:`hornlab_search.system.installed_replay`).

Nothing here is a solver, mesher, job, archive scan or a second crossover engine.  No GPU, no
mesh build, no network and no file writes happen on an evaluation path.  The only writer is the
explicit ``write_component_artifact`` test/tool helper.

Fidelity
--------
Every result is labelled ``SCREEN_COMPLEX_APPROX`` / ``component_assembly_preview_v1``.  A preview
is a coherent sum of **isolated** component fields at declared poses.  It does **not** include
installation scattering, shared baffles, the other object's boundary condition or a measured
driver transfer.  It never carries an installed pass badge.  Promotion of a finalist requires the
existing installed exterior BEM case of that exact assembly.

Conventions (inherited, not re-invented)
----------------------------------------
* Internal time convention ``exp(+j omega t)`` and pressure in Pa RMS per the declared
  ``SourceBasis.per_input`` (:mod:`hornlab_search.system.contracts`).
* Stored HornFab standalone fields are pressure per unit normal **acceleration** in
  ``exp(-i omega t)`` (``solve/phasor.py``, ``solve/beat.py``).  They are converted **once** at
  this import boundary with the existing tested seam
  ``hornlab_search.compare.hornfab_side.accel_to_canonical`` (``np.conj(p * (-1j * w))``), exactly
  as :func:`hornlab_search.system.horn_import.convert_asset` does.  The proof of the stored basis
  is read with the existing parser conventions
  (:func:`hornlab_search.system.horn_assets._parse_time_convention` /
  ``_parse_per_input``); unknown provenance is refused, never guessed.
* Medium speed of sound is the repository constant
  :data:`hornlab_search.constants.C_AIR` (343.0 m/s).
* The coordinate frame is right-handed: ``+Z`` forward (toward the listener), ``+Y`` up, ``+X``
  right.

Formula provenance (independent implementation, no upstream code copied)
------------------------------------------------------------------------
The far-field translation and the delay-compensated frequency interpolation are the two formulas
named in the amendment and reviewed against Boundary Lab (GPL-3.0), commits
``blab 9213da7d886718f9d395ca1396bb4981ea728aac`` and
``boundary_lab_deploy 9640d89d32eeba2bdbf7ee9f0ba8baa1f93f18d9``:

* ``boundary_lab_deploy/desktop/src/model/field.ts::propagatePattern`` — for stored reference
  radius ``r``, distance ``d`` and wavenumber ``k``: ``p_obs = p_ref * (r/d) * exp(-j k (d - r))``
  in the canonical ``exp(+j omega t)`` convention (amplitude ``r/d``, phase ``-k(d-r)``).
* ``boundary-lab/src/blab/adaptive_pattern.py::interpolate_pressure`` /
  ``boundary_lab_deploy/desktop/src/model/field.ts::interpolatePressure`` — strip the known
  outgoing reference propagation, interpolate the complex residual linearly in frequency, restore
  the propagation:
  ``p(f) = (1-m) p_lo exp(2j*pi*(r/c)*(f_lo-f)) + m p_hi exp(2j*pi*(r/c)*(f_hi-f))``,
  ``m = (f-f_lo)/(f_hi-f_lo)``, exact at the knots.  The evaluator id they use
  (``delay_compensated_linear_v1``) is reused verbatim so a report is auditable.
* ``field.ts::patternRay`` / ``lookupPattern`` — the local ray is ``R^T (x - r_i)`` and the stored
  pattern sample is the **nearest** stored direction.

These are physics formulas; the code below is an independent NumPy implementation written for
this repository.  Boundary Lab's own tests/fixtures are not copied and no upstream file is
vendored.

Assembly formula (this module, one phase application, exact per receiver)
------------------------------------------------------------------------
A component declares a **local origin** ``o_local`` (``artifact.basis.origin_xyz_m``), a reference
radius ``r_ref`` (scalar ``distance_m`` or per-direction ``radii_m``) and a pose ``(r_i, R_i)``.
Its origin in the shared frame is ``O_i = r_i + R_i o_local``.  For one observation receiver point
``x`` (the sphere point ``frame_origin_m + R n`` by default, or explicit ``points_xyz``)::

    v            = x - O_i
    d            = |v|                       (exact receiver distance, never replaced by R)
    l            = R_i^T v / d               (local direction)
    stored sample  p_r = p_i(f, nearest_stored_direction(l))     (first index wins ties)
    p_global(x, f) = p_r * (r_ref/d) * exp(-j k (d - r_ref))

with ``r_ref`` the stored reference radius of that direction.  The propagation phase is applied
**once**, here, at the assembly boundary; :func:`hornlab_search.system.combine.combine` (when used)
is not allowed to add a spatial factor.  At the stored reference sphere (``|d - r_ref| <= 1e-9 r_ref``,
the same relative tolerance as the frequency knots) the stored sample is returned unchanged, so a
matching grid gives bitwise-identical samples on unambiguous columns.

What the model does and does not claim
--------------------------------------
* The **direction** of each stored sample is used exactly (``l = R^T v / d``, nearest stored
  direction).  There is no angular interpolation of wrapped phase and no 3-D synthesis from cuts.
* The **propagation** is ``PROPAGATION_MODEL_ID = radial_from_reference_radius``: the stored
  pattern is a reference-radius pattern, and amplitude ``r0/d`` with phase ``-k(d - r0)`` is a
  *radial approximation for an extended radiator* at the exact geometric distance ``d``.  It is
  not an exact finite-distance field.  Receivers closer than ``NEAR_FIELD_RATIO`` (0.5) times the
  stored reference radius are refused with ``REFUSED_NEAR_FIELD``, and the validated distance
  domain is recorded in ``frame.propagation``.
* ``far_field_angular_pattern_approx`` labels the *angular* assumption only (the pattern is
  sampled at a finite angular density and is not re-interpolated); it is not a statement that the
  propagation shortcut above is exact.
* The angular nearest-neighbour error is reported per grid topology (H cut, V cut, balloon,
  oblique) as a **coverage heuristic, not an accuracy bound**.
* Frequency interpolation is delay-compensated, bounded by ``MAX_INTERPOLATION_GAP_OCT`` (0.5 oct,
  ``REFUSED_FREQUENCY_GAP`` beyond it) and never *qualifies* native support: whenever any
  requested sample is interpolated, ``native_support_qualified`` is false, the installed
  metrics/gate/tolerance are reported unavailable, and ``fit_preview_for_case`` refuses.

Angular support (hard gate)
---------------------------
A component supplies one stored sample per direction.  Requesting a direction farther than
``angular_limit_deg = clip(1.5 * native_resolution_deg, 2.5, 15.0)`` from every stored sample is
refused with ``REFUSED_ANGULAR_SUPPORT`` instead of holding a neighbouring sample silently.  A
balloon (3-D) observation can never be filled from a cuts-only component (``balloon_n == 0``): the
same refusal names the missing balloon.  ``ANGULAR_SAMPLING_ID`` is recorded with the native
resolution and the worst requested-direction error per role.

Cuts-only observations
----------------------
An H/V cut grid without a balloon is a supported observation: the installed H/V metric definitions
(seated loss, on-axis ripple, vertical drop / SYS-18 gate) work on it, while every 3-D claim
(balloon, DI, sound power) is reported unavailable (``observation.balloon_available = false``),
never synthesized.

Per-input basis and level modes
-------------------------------
Every component keeps its **declared** ``SourceBasis.per_input`` (``"V_rms"`` or
``"normal_velocity_mps"``) with its medium/distance/origin.  ``evaluate_components`` exposes two
explicit level modes:

``relative_at_fc`` (default preview)
    each branch is normalised at the on-axis native sample nearest the crossover, exactly like
    :mod:`installed_replay` (``relative_at_nearest_xo_sample``).  Allowed across differing
    per-input bases, reported as ``calibrated=false``; the sum then cannot use
    ``combine.combine`` (its frozen ``SourceBasis`` guard refuses a physical sum across different
    per-input normalisations) and the result records ``combine_used=false`` with the reason.
``calibrated``
    requires equal per-input bases *and* an equal declared sensitivity reference; levels stay 1.0,
    ``combine.combine`` performs the sum, and only then may an absolute claim be labelled.

Refusals (typed, never silent)
------------------------------
:class:`AssemblyRefusal` carries ``code``/``message``/``remedy``.  Magnitude-only data, unknown
phase/basis provenance, non-finite arrays, a missing reference distance, an incompatible medium,
an out-of-band frequency request, an unsupported/ambiguous angular request, a path outside the
approved roots and a malformed artifact are all refused rather than imputed.

Caching
-------
Three bounded, lock-protected in-process LRU caches (bytes-limited):

``component``  loaded + converted component payload, keyed by the response file's SHA-256;
``scene``      the common-frame fields for (component ids, poses, observation grid, frequency
               policy, frame origin, observation distance, medium);
``variant``    the final result for (scene digest, DSP point digest, detail).

:func:`cache_stats` and :func:`clear_cache` expose them.  DSP-slider changes therefore re-use the
scene; a pose or grid change re-uses only the component payload.

Component sources
-----------------
* :func:`prepare_horn_component` — one standalone HornFab solve (native acceleration field,
  converted once to Pa per m/s).
* :func:`load_component_artifact` — one internal ``hornfab-component-artifact-v1`` manifest + NPZ.
* :func:`component_from_bl_headless` — one **isolated** Boundary Lab headless result (no horn
  excitation), read through the existing
  :mod:`hornlab_search.system.boundarylab.bl_results` reader (never re-implemented).  A BL result
  with a horn source is refused as a cabinet field.
"""
from __future__ import annotations

import hashlib
import json
import math
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from hornlab_search.compare.hornfab_side import accel_to_canonical
from hornlab_search.constants import C_AIR
from hornlab_search.system import combine as sys_combine
from hornlab_search.system import contracts
from hornlab_search.system import dsp as sys_dsp
from hornlab_search.system import horn_assets as HA
from hornlab_search.system import installed_replay as replay
from hornlab_search.system import speaker_score as ss

__all__ = [
    "ANGULAR_SAMPLING_ID",
    "ANGULAR_LIMIT_MAX_DEG",
    "ANGULAR_LIMIT_MIN_DEG",
    "ARTIFACT_SCHEMA",
    "ASSEMBLY_PREVIEW_FIDELITY",
    "ASSEMBLY_PREVIEW_POLICY_ID",
    "FREQUENCY_INTERPOLATION_ID",
    "LEVEL_MODES",
    "ORIGIN_KIND_BAFFLE",
    "ORIGIN_KIND_DRIVER_CENTRE",
    "ORIGIN_KIND_PROJECT",
    "ORIGIN_KIND_SOLO",
    "ORIGIN_POLICY_META",
    "ORIGIN_POLICY_SOLO",
    "REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD",
    "SPEED_OF_SOUND_MPS",
    "AssemblyRefusal",
    "box_definition",
    "cache_stats",
    "clear_cache",
    "component_from_bl_headless",
    "component_from_cabinet_fields",
    "component_from_fields",
    "evaluate_components",
    "fit_preview_for_case",
    "inventory_components",
    "load_component_artifact",
    "prepare_horn_component",
    "preview_for_case",
    "preview_for_draft",
    "registry_manifests",
    "write_component_artifact",
]

# --------------------------------------------------------------------------- frozen identifiers

ASSEMBLY_PREVIEW_POLICY_ID = "component_assembly_preview_v1"
ASSEMBLY_PREVIEW_FIDELITY = "SCREEN_COMPLEX_APPROX"
FREQUENCY_INTERPOLATION_ID = "delay_compensated_linear_v1"
ANGULAR_SAMPLING_ID = "nearest_stored_direction_v1"

#: Hard angular-support gate: ``clip(1.5 * native resolution, MIN, MAX)`` degrees.
ANGULAR_LIMIT_MIN_DEG = 2.5
ANGULAR_LIMIT_MAX_DEG = 15.0

#: Explicit level modes of :func:`evaluate_components`.
LEVEL_MODES = ("relative_at_fc", "calibrated")

#: Declared component-origin kinds.  The pose places the *origin*, so the kind decides which
#: shared-frame point a component's origin coincides with.
ORIGIN_KIND_SOLO = "solo_solve_mesh_origin"        # horn mesh origin (0,0,0), +Z forward
ORIGIN_KIND_PROJECT = "project_global_frame"       # Boundary Lab project frame (0,0,0)
ORIGIN_KIND_BAFFLE = "cabinet_baffle_origin"       # cabinet baffle frame origin (= case frame)
ORIGIN_KIND_DRIVER_CENTRE = "driver_centre"        # driver cone centre on the baffle
#: ``origin_xyz_m`` is already the absolute position in the assembly/case frame (for example the
#: installed observation frame origin ``[0, 0.4159185, 0]`` a cabinet-only field was solved
#: around).  The pose translation is then ``[0,0,0]``: nothing (cone centre, baffle) is added.
ORIGIN_KIND_ASSEMBLY = "assembly_frame_origin"
_ORIGIN_KINDS = (ORIGIN_KIND_SOLO, ORIGIN_KIND_PROJECT, ORIGIN_KIND_BAFFLE,
                 ORIGIN_KIND_DRIVER_CENTRE, ORIGIN_KIND_ASSEMBLY)

#: The internal component-artifact manifest schema (additive, this module only).
ARTIFACT_SCHEMA = "hornfab-component-artifact-v1"

#: The repository air speed; the solver writes its fields for this medium.
SPEED_OF_SOUND_MPS = float(C_AIR)

ORIGIN_POLICY_SOLO = "solo_solve_mesh_origin"
ORIGIN_POLICY_META = "meta_origin_xyz_m"

#: The refusal code the frozen API requires for a missing independent cabinet field.
REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD = "REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD"

#: Safety caps (typed refusal, never an unbounded allocation or scan).
MAX_OBSERVATION_DIRECTIONS = 20_000
MAX_EVALUATION_FREQUENCIES = 2_048
MAX_FIT_BUDGET = 2_000

#: Frequency-interpolation bracket limit (octaves).  A wider bracket is refused, never bridged.
MAX_INTERPOLATION_GAP_OCT = 0.5

#: The validated distance domain of the radial propagation model: receivers closer than this
#: fraction of the stored reference radius are refused as near-field.
NEAR_FIELD_RATIO = 0.5

#: Propagation model identity recorded in every result (radial from the stored reference radius).
PROPAGATION_MODEL_ID = "radial_from_reference_radius"

#: Cabinet identity constants (installed-reference source contract).
CONE_CHANNEL_TAG = 3
PORT_CHANNEL_TAG = 4
THROAT_CHANNEL_TAG = 2
CABINET_TERMINATION_PRESCRIBED = "prescribed_unit_axial_acceleration"
CABINET_SOURCE_MOTION = "axial"
CABINET_IDENTITY_DOMAIN = "system.cabinet_identity_v1"

#: Bounded file-size guards (fail closed instead of allocating an arbitrary file).
_MAX_MANIFEST_BYTES = 256 * 1024
_MAX_CASE_JSON_BYTES = 2 * 1024 * 1024
_MAX_FIELD_NPZ_BYTES = 512 * 1024 * 1024
_MAX_FIELD_ELEMENTS = 40_000_000

_COMPONENT_ROLES = ("horn", "woofer")
_REQUIRED_RESPONSE_MEMBERS = ("freqs_hz", "h_angles_deg", "v_angles_deg", "p_h", "p_v",
                              "p_balloon", "balloon_dirs")
_ARTIFACT_NPZ_MEMBERS = frozenset({"freqs_hz", "dirs_xyz", "pressure_pa", "h_angles_deg",
                                   "v_angles_deg", "radii_m"})
_ARTIFACT_REQUIRED_NPZ_MEMBERS = frozenset({"freqs_hz", "dirs_xyz", "pressure_pa",
                                            "h_angles_deg", "v_angles_deg"})
_ARTIFACT_MANIFEST_KEYS = frozenset({
    "schema", "role", "component_id", "box", "driver_id", "design_hash", "geometry_digest",
    "medium", "basis", "distance_m", "origin_xyz_m", "angular", "band_hz", "n_freqs", "field",
    "provenance", "claims", "warnings", "notes", "symmetry", "origin_kind",
    "independent_cabinet_field", "prototype", "cabinet_identity",
})
_PER_INPUTS = ("V_rms", "normal_velocity_mps")

#: Keys of the additive ``cabinet_identity`` artifact/manifest block.
_CABINET_IDENTITY_KEYS = frozenset({
    "identity_id", "box", "box_parameters", "driver_id", "cabinet_mesh_sha256",
    "cabinet_geometry_recipe", "source_tags", "component_channel_tag", "port_channel_tag",
    "throat_channel_tag", "source_motion", "termination", "grid_id", "n_frequencies",
    "frequency_grid_sha256", "observation", "frame_origin_policy", "verified_by",
})
_BOX_PARAMETER_TOL = 1e-9


class AssemblyRefusal(ValueError):
    """Typed assembly refusal: a stable code, one operator sentence and one remedy."""

    def __init__(self, code: str, message: str, remedy: str = "") -> None:
        super().__init__(message)
        self.code = str(code)
        self.message = str(message)
        self.remedy = str(remedy)

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message, "remedy": self.remedy}


# --------------------------------------------------------------------------- bounded LRU caches


class _LruBytes:
    """Thread-safe, byte-bounded LRU with hit/miss counters (in-process only)."""

    def __init__(self, name: str, *, max_bytes: int, max_entries: int) -> None:
        self.name = name
        self.max_bytes = int(max_bytes)
        self.max_entries = int(max_entries)
        self._lock = threading.RLock()
        self._data: "OrderedDict[Any, tuple[int, Any]]" = OrderedDict()
        self._bytes = 0
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def get(self, key: Any) -> Any:
        with self._lock:
            entry = self._data.get(key)
            if entry is None:
                self.misses += 1
                return None
            self._data.move_to_end(key)
            self.hits += 1
            return entry[1]

    def put(self, key: Any, value: Any, size: int) -> None:
        size = max(0, int(size))
        with self._lock:
            if key in self._data:
                self._bytes -= self._data.pop(key)[0]
            if size > self.max_bytes:
                return                     # a single entry larger than the budget is not cached
            self._data[key] = (size, value)
            self._bytes += size
            while self._data and (self._bytes > self.max_bytes
                                  or len(self._data) > self.max_entries):
                _, (old_size, _) = self._data.popitem(last=False)
                self._bytes -= old_size
                self.evictions += 1

    def clear(self) -> None:
        with self._lock:
            self._data.clear()
            self._bytes = 0

    def stats(self) -> dict[str, int]:
        with self._lock:
            return {"entries": len(self._data), "bytes": int(self._bytes),
                    "max_bytes": self.max_bytes, "hits": self.hits, "misses": self.misses,
                    "evictions": self.evictions}


_COMPONENT_CACHE = _LruBytes("component", max_bytes=64 * 1024 * 1024, max_entries=32)
_SCENE_CACHE = _LruBytes("scene", max_bytes=96 * 1024 * 1024, max_entries=16)
_VARIANT_CACHE = _LruBytes("variant", max_bytes=64 * 1024 * 1024, max_entries=128)


def cache_stats() -> dict[str, dict[str, int]]:
    """Byte/entry/hit statistics for the three in-process caches (no payload access)."""
    return {"component": _COMPONENT_CACHE.stats(), "scene": _SCENE_CACHE.stats(),
            "variant": _VARIANT_CACHE.stats()}


def clear_cache() -> dict[str, dict[str, int]]:
    """Drop every cached payload, scene and DSP variant; returns the reset statistics."""
    _COMPONENT_CACHE.clear()
    _SCENE_CACHE.clear()
    _VARIANT_CACHE.clear()
    return cache_stats()


def _nbytes_of(value: Any) -> int:
    """Conservative byte size of a nested dict/list/ndarray payload."""
    if isinstance(value, np.ndarray):
        return int(value.nbytes)
    if isinstance(value, Mapping):
        return sum(_nbytes_of(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return sum(_nbytes_of(v) for v in value)
    if isinstance(value, (bytes, bytearray)):
        return len(value)
    if isinstance(value, str):
        return len(value)
    return 8


# --------------------------------------------------------------------------- small helpers


def _refuse(code: str, message: str, remedy: str = "") -> AssemblyRefusal:
    return AssemblyRefusal(code, message, remedy)


def _finite_float(value: Any, name: str, code: str = "REFUSED_RANGE") -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise _refuse(code, f"{name} must be a number, got {value!r}", "pass a finite number") from None
    if not math.isfinite(number):
        raise _refuse(code, f"{name} must be finite", "pass a finite number")
    return number


def _read_json_bounded(path: Path, *, limit: int, what: str) -> dict:
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise _refuse("REFUSED_MISSING_SOURCE", f"{what} {path.name} is unreadable: {exc}",
                      "select an existing file inside the approved roots") from None
    if size > limit:
        raise _refuse("REFUSED_ARTIFACT_SIZE", f"{what} {path.name} is {size} bytes > limit {limit}",
                      "use a smaller manifest/case file or correct the path")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise _refuse("REFUSED_MALFORMED_FIELD", f"{what} {path.name} is not readable JSON: {exc}",
                      "regenerate the file") from None
    if not isinstance(value, dict):
        raise _refuse("REFUSED_MALFORMED_FIELD", f"{what} {path.name} is not a JSON object",
                      "regenerate the file")
    return value


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha_array(array: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(np.asarray(array)).tobytes()).hexdigest()


def _jsonable(value: Any) -> Any:
    """Strictly JSON-safe view.

    NumPy scalars become Python scalars, arrays become nested lists, complex values become
    ``{"real": r, "imag": i}`` (never silently dropped) and non-finite floats become ``None`` so
    ``json.dumps(..., allow_nan=False)`` can never fail on a finite-or-None contract.
    """
    if isinstance(value, Mapping):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, np.ndarray):
        if value.dtype.kind == "c":
            return _jsonable([complex(v) for v in value.reshape(-1)]) if value.ndim == 1 else \
                [_jsonable(row) for row in value]
        return _jsonable(value.tolist())
    if isinstance(value, (complex, np.complexfloating)):
        real, imag = float(value.real), float(value.imag)
        return {"real": real if math.isfinite(real) else None,
                "imag": imag if math.isfinite(imag) else None}
    if isinstance(value, (np.floating, float)):
        out = float(value)
        return out if math.isfinite(out) else None
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", "replace")
    if isinstance(value, (str, bool, int)) or value is None:
        return value
    return str(value)


def _check_radii(radii: Any, n_dirs: int) -> np.ndarray:
    """Per-direction stored reference radii: finite, > 0, one per stored direction."""
    array = np.asarray(radii, dtype=float).reshape(-1)
    if array.size != n_dirs:
        raise _refuse("REFUSED_MALFORMED_FIELD",
                      f"radii_m has {array.size} values for {n_dirs} directions",
                      "store one radius per direction")
    if not np.all(np.isfinite(array)) or np.any(array <= 0.0):
        raise _refuse("REFUSED_NON_FINITE", "radii_m must be finite and > 0",
                      "regenerate the component field")
    return array


def _freeze(array: np.ndarray) -> np.ndarray:
    """Read-only view so a cached payload can never be mutated by a caller."""
    out = np.ascontiguousarray(array)
    out.setflags(write=False)
    return out


def _approved_roots(root: Path, runs_root: Path) -> tuple[Path, ...]:
    roots: list[Path] = []
    for candidate in (root, runs_root):
        resolved = Path(candidate).resolve()
        if resolved not in roots:
            roots.append(resolved)
    return tuple(roots)


def _resolve_under(roots: Sequence[Path], path: Path, what: str) -> Path:
    """Resolve ``path`` and require it to live inside one approved root (no traversal)."""
    try:
        resolved = Path(path).resolve(strict=True)
    except OSError:
        raise _refuse("REFUSED_MISSING_SOURCE", f"{what} does not exist: {path}",
                      "select an existing file inside the approved roots") from None
    if not any(resolved.is_relative_to(root) for root in roots):
        raise _refuse("REFUSED_OUTSIDE_ROOT",
                      f"{what} {resolved} is outside the approved roots "
                      f"{[str(r) for r in roots]}",
                      "use a path inside the project root or the declared runs root")
    return resolved


def _relative(path: Path, roots: Sequence[Path]) -> str:
    """Human/JSON path: relative to the first root that contains it, else absolute."""
    for root in roots:
        try:
            return path.relative_to(root).as_posix()
        except ValueError:
            continue
    return str(path)


# --------------------------------------------------------------------------- array validation


def _check_freqs(freqs: Any, name: str = "freqs_hz") -> np.ndarray:
    f = np.asarray(freqs, dtype=float).reshape(-1)
    if f.size < 1:
        raise _refuse("REFUSED_FREQUENCY_GRID", f"{name} is empty",
                      "save a response with a usable frequency axis")
    if not np.all(np.isfinite(f)) or np.any(f <= 0.0):
        raise _refuse("REFUSED_NON_FINITE", f"{name} must be finite and > 0",
                      "regenerate the response")
    if np.any(np.diff(f) <= 0.0):
        raise _refuse("REFUSED_FREQUENCY_GRID", f"{name} must be strictly ascending",
                      "regenerate the response")
    return f


def _check_angles(angles: Any, name: str) -> np.ndarray:
    a = np.asarray(angles, dtype=float).reshape(-1)
    if a.size < 3:
        raise _refuse("REFUSED_MALFORMED_FIELD", f"{name} needs at least 3 samples, got {a.size}",
                      "regenerate the response")
    if not np.all(np.isfinite(a)):
        raise _refuse("REFUSED_NON_FINITE", f"{name} contains non-finite values",
                      "regenerate the response")
    if np.any(np.diff(a) <= 0.0):
        raise _refuse("REFUSED_MALFORMED_FIELD", f"{name} must be strictly ascending",
                      "regenerate the response")
    return a


def _unit(dirs: Any, name: str) -> np.ndarray:
    d = np.asarray(dirs, dtype=float)
    if d.ndim != 2 or d.shape[1] != 3 or d.shape[0] == 0:
        raise _refuse("REFUSED_MALFORMED_FIELD", f"{name} must be (n, 3), got {d.shape}",
                      "regenerate the response/artifact")
    if not np.all(np.isfinite(d)):
        raise _refuse("REFUSED_NON_FINITE", f"{name} contains non-finite values",
                      "regenerate the response/artifact")
    norm = np.linalg.norm(d, axis=1)
    if np.any(norm <= 0.0) or float(np.max(np.abs(norm - 1.0))) > 1.0e-6:
        raise _refuse("REFUSED_MALFORMED_FIELD",
                      f"{name} are not unit vectors (max |n|-1 = {float(np.max(np.abs(norm - 1.0))):.3e})",
                      "regenerate the response/artifact")
    return np.ascontiguousarray(d / norm[:, None])


def _check_complex(array: Any, shape: tuple[int, int], name: str) -> np.ndarray:
    if not np.iscomplexobj(array):
        raise _refuse("REFUSED_MAGNITUDE_ONLY",
                      f"{name} is not complex (dtype {np.asarray(array).dtype}); no phase to sum",
                      "supply a complex response; magnitude-only data cannot take part in a "
                      "coherent sum")
    value = np.asarray(array, dtype=np.complex128)
    if value.shape != shape:
        raise _refuse("REFUSED_MALFORMED_FIELD",
                      f"{name} has shape {value.shape}, expected {shape}",
                      "regenerate the response/artifact")
    if not np.all(np.isfinite(value)):
        raise _refuse("REFUSED_NON_FINITE", f"{name} contains non-finite samples",
                      "regenerate the response/artifact")
    return value


# --------------------------------------------------------------------------- component payload


def _component_id(*, role: str, source: Mapping[str, Any], basis: Mapping[str, Any],
                  distance_m: float, origin_xyz: Sequence[float], origin_policy: str,
                  freqs: np.ndarray, dirs: np.ndarray, pressure: np.ndarray) -> str:
    return contracts.domain_sha16("system.component_field_v1", {
        "role": str(role),
        "source": dict(source),
        "per_input": basis.get("per_input"),
        "time_convention": basis.get("time_convention"),
        "distance_m": float(distance_m),
        "origin_xyz_m": [float(v) for v in origin_xyz],
        "origin_policy": str(origin_policy),
        "freqs_sha256": _sha_array(freqs),
        "dirs_sha256": _sha_array(dirs),
        "pressure_sha256": _sha_array(pressure),
        "n_freqs": int(freqs.size),
        "n_dirs": int(dirs.shape[0]),
        "policy_id": ASSEMBLY_PREVIEW_POLICY_ID,
    })


_CLAIMS_ALLOWED = (
    "isolated_component_field",
    "relative_angular_complex",
    "screen_complex_approx_assembly",
)
_CLAIMS_REFUSED = (
    "installed_directivity",
    "installed_system_score",
    "calibrated_sensitivity",
    "absolute_spl",
    "optimizer_authorization",
    "measured_driver_transfer",
)


def _make_component(*, role: str, freqs_hz: np.ndarray, dirs_xyz: np.ndarray,
                    pressure_pa: np.ndarray, distance_m: float,
                    origin_xyz: Sequence[float], origin_policy: str,
                    h_n: int, v_n: int, balloon_n: int,
                    h_angles_deg: np.ndarray | None, v_angles_deg: np.ndarray | None,
                    balloon_dirs: np.ndarray | None, balloon_layout: str | None,
                    source: Mapping[str, Any], conversion: Mapping[str, Any],
                    geometry_digest: str, design_hash: str | None,
                    box: str | None = None, driver_id: str | None = None,
                    producer: Mapping[str, Any] | None = None,
                    warnings: Sequence[str] = (), notes: Sequence[str] = (),
                    file_sha256: str | None = None,
                    per_input: str = "normal_velocity_mps",
                    reference: Mapping[str, Any] | None = None,
                    radii_m: Any = None,
                    origin_kind: str | None = None,
                    independent_cabinet_field: bool | None = None,
                    prototype: bool | None = None,
                    claims_allowed: Sequence[str] | None = None,
                    cabinet_identity: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Assemble a validated prepared-component dict (the shared constructor).

    All heavy validation happens here so every loader (standalone response, internal artifact,
    BL headless result, diagnostic test/tool fields) produces one shape.  Returned arrays are
    read-only.
    """
    f = _check_freqs(freqs_hz)
    dirs = _unit(dirs_xyz, "dirs_xyz")
    nf, nd = int(f.size), int(dirs.shape[0])
    pressure = _check_complex(pressure_pa, (nf, nd), "pressure_pa")
    h_n, v_n, balloon_n = int(h_n), int(v_n), int(balloon_n)
    if min(h_n, v_n) < 0 or balloon_n < 0 or h_n + v_n + balloon_n != nd:
        raise _refuse("REFUSED_MALFORMED_FIELD",
                      f"h_n+v_n+balloon_n ({h_n}+{v_n}+{balloon_n}) != {nd} directions",
                      "regenerate the component field")
    if distance_m <= 0.0 or not math.isfinite(distance_m):
        raise _refuse("REFUSED_UNKNOWN_DISTANCE",
                      f"distance_m must be finite and > 0, got {distance_m!r}",
                      "declare the stored reference radius of the component field")
    origin = tuple(_finite_float(v, "origin_xyz_m") for v in origin_xyz)
    if len(origin) != 3:
        raise _refuse("REFUSED_MALFORMED_FIELD", "origin_xyz_m needs 3 values",
                      "declare a finite origin")
    if per_input not in _PER_INPUTS:
        raise _refuse("REFUSED_INCOMPATIBLE_BASIS",
                      f"per_input {per_input!r} is not one of {list(_PER_INPUTS)}",
                      "declare the physical input the field is normalised to")
    radii = None if radii_m is None else _check_radii(radii_m, nd)
    kind = str(origin_kind or (ORIGIN_KIND_SOLO if origin_policy == ORIGIN_POLICY_SOLO
                               else ORIGIN_KIND_SOLO))
    if kind not in _ORIGIN_KINDS:
        raise _refuse("REFUSED_MALFORMED_FIELD", f"origin_kind {kind!r} is not one of "
                                                 f"{list(_ORIGIN_KINDS)}",
                      "declare how the component origin is defined")
    reference_record = dict(reference or {"per_input": per_input, "value": None, "unit": None,
                                          "declaration": None})
    if reference_record.get("per_input") not in (None, per_input):
        raise _refuse("REFUSED_INCOMPATIBLE_BASIS",
                      f"declared reference per_input {reference_record.get('per_input')!r} != "
                      f"field per_input {per_input!r}",
                      "correct the reference declaration")
    # A declared sensitivity reference must be finite/positive and in the right unit for the
    # basis: 2.83 V is not 1 V and a prescribed-motion field is not a voltage sensitivity.
    unit = str(reference_record.get("unit") or "").strip()
    value = reference_record.get("value")
    if value is not None:
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise _refuse("REFUSED_INCOMPATIBLE_PER_INPUT",
                          f"reference value {value!r} is not a number",
                          "declare a finite positive reference value") from None
        if not math.isfinite(number) or number <= 0.0:
            raise _refuse("REFUSED_INCOMPATIBLE_PER_INPUT",
                          f"reference value must be finite and > 0, got {value!r}",
                          "declare a finite positive reference value")
        reference_record["value"] = number
    if per_input == "V_rms":
        if value is None or unit.upper().replace("_", "").replace(" ", "") not in ("V", "VRMS"):
            raise _refuse("REFUSED_INCOMPATIBLE_PER_INPUT",
                          "a V_rms field must declare a finite positive voltage reference "
                          f"(value in V), got value={value!r} unit={unit!r}",
                          "declare reference={'per_input':'V_rms','value':<V>,'unit':'V'}")
    else:
        if value is not None and abs(float(value) - 1.0) > 1e-12:
            raise _refuse("REFUSED_INCOMPATIBLE_PER_INPUT",
                          "a normal_velocity_mps field is per 1 m/s by contract, got "
                          f"value={value!r}",
                          "use value 1.0 with unit 'm/s' or omit the value")
        if unit and unit.lower().replace(" ", "") not in ("m/s", "mps", "ms-1"):
            raise _refuse("REFUSED_INCOMPATIBLE_PER_INPUT",
                          f"normal-velocity reference unit {unit!r} is not 'm/s'",
                          "use unit 'm/s'")
    cabinet_block = _cabinet_identity_block(cabinet_identity)
    if cabinet_block is not None:
        if cabinet_block.get("identity_id") is None:
            cabinet_block["identity_id"] = cabinet_geometry_id(
                box=cabinet_block.get("box"), box_parameters=cabinet_block.get("box_parameters"),
                cabinet_mesh_sha256=cabinet_block.get("cabinet_mesh_sha256"),
                recipe=cabinet_block.get("cabinet_geometry_recipe"))
        if cabinet_block.get("box_parameters") and cabinet_block.get("box") is None:
            raise _refuse("REFUSED_CABINET_IDENTITY",
                          "a cabinet identity with box_parameters must name its box",
                          "declare the box identity")

    basis = {
        "per_input": per_input,
        "time_convention": contracts.TIME_CONVENTION,
        "quantity": "pressure_pa",
        "distance_m": float(distance_m),
        "origin_xyz_m": [float(v) for v in origin],
        "angular_frame": "cartesian_dirs",
        "source_geometry_hash": str(geometry_digest),
        "reference": reference_record,
        "radius_kind": "per_direction" if radii is not None else "scalar",
    }
    # The frozen contract also validates the basis it will be asked to sum.
    try:
        contracts.SourceBasis(per_input=per_input, distance_m=float(distance_m),
                              origin_xyz_m=origin, angular_frame="cartesian_dirs",
                              source_geometry_hash=str(geometry_digest))
    except contracts.IncompatibleBasis as exc:
        raise _refuse("REFUSED_MALFORMED_FIELD", str(exc),
                      "declare a finite distance and origin") from None

    component_sha = _component_id(role=role, source=source, basis=basis,
                                  distance_m=float(distance_m), origin_xyz=origin,
                                  origin_policy=kind, freqs=f, dirs=dirs,
                                  pressure=pressure)
    allowed = list(_CLAIMS_ALLOWED) if claims_allowed is None else [str(c) for c in claims_allowed]
    artifact = {
        "schema": ARTIFACT_SCHEMA,
        "component_id": component_sha,
        "role": str(role),
        "design_hash": design_hash,
        "geometry_digest": str(geometry_digest),
        "box": box,
        "driver_id": driver_id,
        "source": dict(source),
        "producer": dict(producer or {}),
        "basis": basis,
        "conversion": dict(conversion),
        "origin_policy": str(origin_policy),
        "origin_kind": kind,
        "origin_policy_note": (
            "standalone response meta carries no frame_origin/origin declaration and the "
            "standalone solver contract passes no frame override; local origin (0,0,0), "
            "+Z forward, +Y up, +X right"
            if kind == ORIGIN_KIND_SOLO else
            ("Boundary Lab project global frame (0,0,0) as written in the result's own "
             "coordinates" if kind == ORIGIN_KIND_PROJECT else
             ("origin_xyz_m is already the absolute assembly/case-frame position of this "
              "component's origin; a pose translation is added, not a baffle/cone offset"
              if kind == ORIGIN_KIND_ASSEMBLY else
              "origin taken from the artifact/meta declaration"))),
        "distance_m": float(distance_m),
        "medium": {"sound_speed_m_per_s": SPEED_OF_SOUND_MPS,
                   "source": "hornlab_search.constants.C_AIR"},
        "angular": {
            "h_n": h_n, "v_n": v_n, "balloon_n": balloon_n, "n_dirs": nd,
            "balloon_layout": balloon_layout,
            "h_angles_sha256": None if h_angles_deg is None else _sha_array(h_angles_deg),
            "v_angles_sha256": None if v_angles_deg is None else _sha_array(v_angles_deg),
            "radii": "per_direction" if radii is not None else "scalar",
        },
        "band_hz": [float(f[0]), float(f[-1])],
        "n_freqs": nf,
        "n_dirs": nd,
        "freqs_sha256": _sha_array(f),
        "file_sha256": file_sha256,
        "independent_cabinet_field": None if independent_cabinet_field is None
        else bool(independent_cabinet_field),
        "prototype": None if prototype is None else bool(prototype),
        "cabinet_identity": cabinet_block,
        "claims": {"allowed": allowed, "refused": list(_CLAIMS_REFUSED)},
        "warnings": [str(w) for w in warnings],
        "notes": [str(n) for n in notes],
    }
    return {
        "artifact": artifact,
        "role": str(role),
        "component_id": component_sha,
        "freqs_hz": _freeze(f),
        "dirs_xyz": _freeze(dirs),
        "pressure_pa": _freeze(pressure),
        "radii_m": None if radii is None else _freeze(radii),
        "h_n": h_n, "v_n": v_n, "balloon_n": balloon_n, "n_dirs": int(nd),
        "h_angles_deg": None if h_angles_deg is None else _freeze(np.asarray(h_angles_deg, float)),
        "v_angles_deg": None if v_angles_deg is None else _freeze(np.asarray(v_angles_deg, float)),
        "balloon_dirs": None if balloon_dirs is None else _freeze(np.asarray(balloon_dirs, float)),
        "balloon_layout": balloon_layout,
        "distance_m": float(distance_m),
        "origin_xyz_m": origin,
        "origin_kind": kind,
        "per_input": per_input,
        "cabinet_identity": cabinet_block,
        "speed_of_sound_mps": SPEED_OF_SOUND_MPS,
        "file_sha256": file_sha256,
    }


def component_from_fields(*, role: str, freqs_hz: Any, dirs_xyz: Any, pressure_pa: Any,
                          distance_m: float, origin_xyz_m: Sequence[float] = (0.0, 0.0, 0.0),
                          h_angles_deg: Any = None, v_angles_deg: Any = None,
                          balloon_dirs: Any = None, balloon_layout: str | None = None,
                          h_n: int | None = None, v_n: int | None = None,
                          balloon_n: int | None = None, source: Mapping[str, Any] | None = None,
                          geometry_digest: str | None = None, design_hash: str | None = None,
                          box: str | None = None, driver_id: str | None = None,
                          warnings: Sequence[str] = (),
                          notes: Sequence[str] = (),
                          per_input: str = "normal_velocity_mps",
                          reference: Mapping[str, Any] | None = None,
                          radii_m: Any = None,
                          origin_kind: str | None = None,
                          independent_cabinet_field: bool | None = None,
                          prototype: bool | None = None,
                          cabinet_identity: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Build one prepared component from **already canonical** arrays.

    Used by :func:`load_component_artifact`, by tests and by the diagnostic validation tool.  It
    performs no conversion and applies no propagation: the arrays must already be one declared
    isolated field, in the canonical ``exp(+j omega t)`` convention and normalised to
    ``per_input`` (``"normal_velocity_mps"`` by default, ``"V_rms"`` for an electrodynamic
    field).  ``radii_m`` supplies one stored reference radius per direction when the field was
    sampled at a non-constant radius.
    """
    dirs = _unit(dirs_xyz, "dirs_xyz")
    nd = int(dirs.shape[0])
    if h_angles_deg is not None or v_angles_deg is not None:
        if h_angles_deg is None or v_angles_deg is None:
            raise _refuse("REFUSED_MALFORMED_FIELD",
                          "h_angles_deg and v_angles_deg must be supplied together",
                          "supply both cut angle grids or neither")
        h_ang = _check_angles(h_angles_deg, "h_angles_deg")
        v_ang = _check_angles(v_angles_deg, "v_angles_deg")
        h_n = int(h_ang.size) if h_n is None else int(h_n)
        v_n = int(v_ang.size) if v_n is None else int(v_n)
        if h_n != h_ang.size or v_n != v_ang.size:
            raise _refuse("REFUSED_MALFORMED_FIELD",
                          "declared h_n/v_n do not match the cut angle grids",
                          "regenerate the component field")
        cut = np.vstack([np.column_stack([np.sin(np.radians(h_ang)), np.zeros_like(h_ang),
                                         np.cos(np.radians(h_ang))]),
                         np.column_stack([np.zeros_like(v_ang), np.sin(np.radians(v_ang)),
                                          np.cos(np.radians(v_ang))])])
        if float(np.max(np.abs(cut - dirs[: h_n + v_n]))) > 1.0e-9:
            raise _refuse("REFUSED_MALFORMED_FIELD",
                          "the declared cut angles do not reproduce dirs_xyz",
                          "regenerate the component field")
        balloon = dirs[h_n + v_n:]
        if balloon_dirs is not None:
            given = _unit(balloon_dirs, "balloon_dirs")
            if given.shape != balloon.shape or float(np.max(np.abs(given - balloon))) > 1.0e-12:
                raise _refuse("REFUSED_MALFORMED_FIELD",
                              "balloon_dirs disagree with the dirs_xyz tail",
                              "regenerate the component field")
        balloon_n = int(balloon.shape[0]) if balloon_n is None else int(balloon_n)
        if balloon_n != balloon.shape[0]:
            raise _refuse("REFUSED_MALFORMED_FIELD",
                          "declared balloon_n does not match the balloon directions",
                          "regenerate the component field")
    else:
        if h_n or v_n or balloon_n:
            raise _refuse("REFUSED_MALFORMED_FIELD",
                          "direction counts without cut angle grids cannot be replayed",
                          "supply h_angles_deg/v_angles_deg with the counts")
        h_ang = v_ang = None
        balloon = None
        h_n = v_n = 0
        balloon_n = nd

    source_record = dict(source or {"kind": "canonical_fields"})
    geometry = str(geometry_digest or contracts.domain_sha16(
        "system.component_geometry_v1",
        {"role": str(role), "design_hash": design_hash, "box": box, "driver_id": driver_id,
         "dirs_sha256": _sha_array(dirs), "n_freqs": int(np.asarray(freqs_hz).size)}))
    conversion = {
        "kind": "already_canonical",
        "from_drive": per_input,
        "from_time": contracts.TIME_CONVENTION,
        "to_drive": per_input,
        "to_time": contracts.TIME_CONVENTION,
        "via": "none (declared canonical input)",
        "applied_once": False,
    }
    return _make_component(
        role=role, freqs_hz=freqs_hz, dirs_xyz=dirs, pressure_pa=pressure_pa,
        distance_m=float(distance_m), origin_xyz=origin_xyz_m,
        origin_policy=ORIGIN_POLICY_META if tuple(origin_xyz_m) != (0.0, 0.0, 0.0)
        else ORIGIN_POLICY_SOLO,
        h_n=h_n, v_n=v_n, balloon_n=balloon_n, h_angles_deg=h_ang, v_angles_deg=v_ang,
        balloon_dirs=balloon, balloon_layout=balloon_layout, source=source_record,
        conversion=conversion, geometry_digest=geometry, design_hash=design_hash,
        box=box, driver_id=driver_id, warnings=warnings, notes=notes,
        file_sha256=source_record.get("file_sha256"), per_input=per_input,
        reference=reference, radii_m=radii_m, origin_kind=origin_kind,
        independent_cabinet_field=independent_cabinet_field, prototype=prototype,
        cabinet_identity=cabinet_identity)


# --------------------------------------------------------------------------- path resolution


def _resolve_horn_design_dir(*, case_dir: Path | None, design_hash: str | None,
                             runs_root: Path, root: Path,
                             roots: Sequence[Path]) -> tuple[Path, str, dict]:
    """Find the standalone response design dir (bounded; never opens an NPZ).

    Order: the case's own run record, then a bounded scan of
    ``<runs_root>/*/(verify/)designs/<hash>``.  Returns ``(design_dir, resolution, case)``.
    """
    case: dict = {}
    digest = str(design_hash or "")
    if case_dir is not None:
        case_path = _resolve_under(roots, Path(case_dir) / "case.json", "case.json")
        case = _read_json_bounded(case_path, limit=_MAX_CASE_JSON_BYTES, what="case.json")
        case_digest = str(case.get("design_hash") or "")
        if not case_digest:
            raise _refuse("REFUSED_MALFORMED_FIELD", "case.json has no design_hash",
                          "select a solved installed case")
        if digest and digest != case_digest:
            raise _refuse("REFUSED_GEOMETRY_MISMATCH",
                          f"design_hash {digest!r} does not match the case's {case_digest!r}",
                          "pass one identity or drop the explicit design_hash")
        digest = case_digest
        run_names = [case.get(key) for key in ("leader_run", "run", "run_dir")]
        run_names = [str(name).strip() for name in run_names
                     if isinstance(name, str) and str(name).strip()]
        for name in run_names:
            run_dir = (root / "runs" / name).resolve()
            if not any(run_dir.is_relative_to(r) for r in roots):
                continue
            for sub in ("verify/designs", "designs"):
                candidate = run_dir / sub / digest
                if (candidate / "response.npz").is_file():
                    _resolve_under(roots, candidate / "response.npz", "response.npz")
                    return candidate, "case_run_record", case
    if not digest:
        raise _refuse("REFUSED_MISSING_SOURCE",
                      "a standalone horn response needs a design_hash or a case_dir",
                      "pass design_hash=<12 hex> or case_dir=<installed case>")
    candidates: list[tuple[tuple[str, int], Path]] = []
    if runs_root.is_dir():
        # One pass over the run directories, then two cheap existence checks each: no repeated
        # full-tree glob and no NPZ open.
        try:
            run_dirs = sorted(p for p in runs_root.iterdir() if p.is_dir())
        except OSError:
            run_dirs = []
        for run_dir in run_dirs:
            for sub, verify in (("designs", 0), ("verify/designs", 1)):
                candidate = run_dir / sub / digest
                if (candidate / "response.npz").is_file():
                    candidates.append(((run_dir.name, verify), candidate))
        if not candidates and (runs_root / digest / "response.npz").is_file():
            candidates.append((("", 0), runs_root / digest))
        for sub, verify in (("designs", 0), ("verify/designs", 1)):
            if not candidates and (runs_root / sub / digest / "response.npz").is_file():
                candidates.append((("", verify), runs_root / sub / digest))
    if not candidates:
        raise _refuse("REFUSED_MISSING_SOURCE",
                      f"no standalone response (response.npz) for design {digest} under {runs_root}",
                      "solve the design, or pass response_path for an existing standalone response")
    candidates.sort(key=lambda item: (item[0], str(item[1])))
    best = candidates[-1][1]
    _resolve_under(roots, best / "response.npz", "response.npz")
    return best, "bounded_scan", case


def _design_identity(design_dir: Path) -> tuple[str | None, str | None, dict]:
    """(design_hash, mesh/geometry digest, status) from small JSON metadata only."""
    status = _read_json_optional(design_dir / "status.json")
    design_meta = _read_json_optional(design_dir / "design.json")
    design_hash, mesh_hash, _ = HA._hash_parts(status, design_meta, design_dir.name)
    return design_hash, mesh_hash, status


def _read_json_optional(path: Path) -> dict | None:
    try:
        if path.stat().st_size > _MAX_CASE_JSON_BYTES:
            return None
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


# --------------------------------------------------------------------------- standalone horn


def prepare_horn_component(*, case_dir: Any = None, design_hash: str | None = None,
                           runs_root: Any = None, root: Any = ".",
                           response_path: Any = None) -> dict[str, Any]:
    """Load one standalone HornFab solve as a canonical-basis component artifact.

    The stored field is proven to be unit normal acceleration in ``exp(-i omega t)`` from the
    response metadata using the existing parsers, then converted **once** with
    ``accel_to_canonical``.  Unknown provenance, a missing reference distance, malformed arrays
    and a path outside the approved roots are refused.

    ``root`` and ``runs_root`` (default :func:`horn_assets.default_runs_root`) are the approved
    roots: no other path is readable here.
    """
    root_p = Path(root).resolve()
    runs_p = Path(runs_root).resolve() if runs_root is not None else HA.default_runs_root().resolve()
    roots = _approved_roots(root_p, runs_p)

    case: dict = {}
    if response_path is not None:
        path = _resolve_under(roots, Path(response_path), "response.npz")
        design_dir = path.parent
        resolution = "explicit_response_path"
    else:
        design_dir, resolution, case = _resolve_horn_design_dir(
            case_dir=(Path(case_dir) if case_dir is not None else None), design_hash=design_hash,
            runs_root=runs_p, root=root_p, roots=roots)
        path = _resolve_under(roots, design_dir / "response.npz", "response.npz")

    file_sha = _sha256_file(path)
    cache_key = ("prepared_horn_v1", file_sha)
    cached = _COMPONENT_CACHE.get(cache_key)
    if cached is not None:
        return cached

    with np.load(path, allow_pickle=False) as archive:
        missing = [name for name in _REQUIRED_RESPONSE_MEMBERS if name not in archive.files]
        if missing:
            raise _refuse("REFUSED_MISSING_FIELD",
                          f"{path.name} lacks {missing}",
                          "use a standalone solve that stored H/V cuts, the balloon and meta")
        if "meta" not in archive.files:
            raise _refuse("REFUSED_UNKNOWN_BASIS",
                          f"{path.name} carries no meta block: the stored drive/time convention "
                          "cannot be proven",
                          "regenerate the response with the standard solver metadata")
        try:
            meta = json.loads(str(archive["meta"]))
        except (TypeError, ValueError):
            raise _refuse("REFUSED_MALFORMED_FIELD", f"{path.name} meta is not JSON",
                          "regenerate the response") from None
        if not isinstance(meta, dict):
            raise _refuse("REFUSED_MALFORMED_FIELD", f"{path.name} meta is not an object",
                          "regenerate the response")
        freqs = _check_freqs(archive["freqs_hz"])
        h_ang = _check_angles(archive["h_angles_deg"], "h_angles_deg")
        v_ang = _check_angles(archive["v_angles_deg"], "v_angles_deg")
        bdirs = _unit(archive["balloon_dirs"], "balloon_dirs")
        shape = (freqs.size, h_ang.size)
        p_h = _check_complex(archive["p_h"], shape, "p_h")
        p_v = _check_complex(archive["p_v"], (freqs.size, v_ang.size), "p_v")
        p_b = _check_complex(archive["p_balloon"], (freqs.size, bdirs.shape[0]), "p_balloon")
        producer_backend = str(archive["backend"]) if "backend" in archive.files else None
        n_dof = int(archive["n_dof"]) if "n_dof" in archive.files else None

    # --- provenance: stored basis proven with the existing parser conventions ----------------
    stored_time = HA._parse_time_convention(meta.get("z_throat_convention"))
    per_input, per_input_reason = HA._parse_per_input(meta)
    problems: list[str] = []
    if stored_time is None:
        problems.append("time convention not proven (meta['z_throat_convention'] absent/"
                        "unrecognised)")
    elif stored_time == contracts.TIME_CONVENTION:
        problems.append("the stored field already declares exp(+j omega t); this import path "
                        "converts the native exp(-i omega t) field once and would double-convert")
    if per_input is not None:
        problems.append(f"stored drive already declares per_input={per_input!r}; expected the "
                        "native unit normal acceleration field")
    elif "acceleration" not in str(meta.get("spl_reference", "")).lower():
        problems.append(per_input_reason)
    if problems:
        raise _refuse("REFUSED_UNKNOWN_BASIS",
                      f"{path.name}: " + "; ".join(problems),
                      "use a standalone solve whose meta proves exp(-i omega t) and unit normal "
                      "acceleration, or a canonical component artifact")

    distance = HA._distance_m(meta)
    if distance is None:
        raise _refuse("REFUSED_UNKNOWN_DISTANCE",
                      f"{path.name}: meta has no usable distance_m; the far-field reference radius "
                      "is not declared",
                      "re-solve with the observation distance recorded, or supply an artifact")
    origin = HA._origin_xyz(meta)
    origin_policy = ORIGIN_POLICY_SOLO
    if origin is None and isinstance(meta.get("frame_origin_m"), (list, tuple)) \
            and len(meta["frame_origin_m"]) == 3:
        try:
            candidate = tuple(float(v) for v in meta["frame_origin_m"])
        except (TypeError, ValueError):
            candidate = ()
        if len(candidate) == 3 and all(math.isfinite(v) for v in candidate):
            origin = candidate
    if origin is not None:
        origin_policy = ORIGIN_POLICY_META
    else:
        origin = (0.0, 0.0, 0.0)

    design_hash_found, mesh_hash, status = _design_identity(design_dir)
    producer = {
        "kind": "standalone_solve",
        "backend": producer_backend,
        "n_dof": n_dof,
        "design_dir": _relative(design_dir, roots),
        "status_ok": None if status is None else bool(status.get("ok")),
        "status_key": None if status is None else status.get("key"),
        "stored_time_convention": stored_time,
        "stored_spl_reference": meta.get("spl_reference"),
        "source_motion": meta.get("source_motion"),
        "quadrants": meta.get("quadrants"),
        "symmetry_plane": meta.get("symmetry_plane"),
        "balloon_layout": meta.get("balloon_layout"),
        "angle_convention": meta.get("angle_convention"),
        "mesh_scale": meta.get("mesh_scale"),
        "meta_medium_declared": False,
    }
    warnings = [
        "isolated horn solve: directivity and phase for the horn alone, no cabinet, baffle or "
        "installation physics",
        "the standalone meta does not declare an air speed; the repository constant 343.0 m/s is "
        "assumed for the stored phase",
    ]
    notes = [
        "stored exp(-i omega t) unit-normal-acceleration field converted once with "
        "compare.hornfab_side.accel_to_canonical",
        "origin policy: " + origin_policy,
    ]
    if design_hash and design_hash_found and design_hash != design_hash_found:
        warnings.append(f"requested design_hash {design_hash} resolved to {design_hash_found}")

    p_h_c = _converted(p_h, freqs)
    p_v_c = _converted(p_v, freqs)
    p_b_c = _converted(p_b, freqs)
    h_dirs = np.column_stack([np.sin(np.radians(h_ang)), np.zeros_like(h_ang),
                              np.cos(np.radians(h_ang))])
    v_dirs = np.column_stack([np.zeros_like(v_ang), np.sin(np.radians(v_ang)),
                              np.cos(np.radians(v_ang))])
    dirs = np.vstack([h_dirs, v_dirs, bdirs])
    pressure = np.concatenate([p_h_c, p_v_c, p_b_c], axis=1)

    prepared = _make_component(
        role="horn", freqs_hz=freqs, dirs_xyz=dirs, pressure_pa=pressure,
        distance_m=float(distance), origin_xyz=origin, origin_policy=origin_policy,
        h_n=int(h_ang.size), v_n=int(v_ang.size), balloon_n=int(bdirs.shape[0]),
        h_angles_deg=h_ang, v_angles_deg=v_ang, balloon_dirs=bdirs,
        balloon_layout=meta.get("balloon_layout"),
        source={"kind": "standalone_solve",
                "path": _relative(path, roots), "file_sha256": file_sha,
                "bytes": int(path.stat().st_size), "resolution": resolution,
                "design_hash": design_hash_found},
        conversion={
            "kind": "native_acceleration_to_canonical_velocity",
            "from_drive": "unit_normal_acceleration",
            "from_time": "exp(-i omega t)",
            "to_drive": "normal_velocity_mps",
            "to_time": contracts.TIME_CONVENTION,
            "via": "hornlab_search.compare.hornfab_side.accel_to_canonical",
            "magnitude_shift_db": "exact +20*log10(2*pi*f) built into the conversion",
            "applied_once": True,
        },
        geometry_digest=str(mesh_hash or design_hash_found or file_sha),
        design_hash=design_hash_found, producer=producer, warnings=warnings, notes=notes,
        file_sha256=file_sha, per_input="normal_velocity_mps",
        reference={"per_input": "normal_velocity_mps", "value": 1.0, "unit": "m/s",
                   "declaration": "1 m/s normal-velocity reference (converted standalone field)"},
        origin_kind=ORIGIN_KIND_SOLO,
        claims_allowed=("isolated_component_field", "relative_angular_complex",
                        "screen_complex_approx_assembly"))
    prepared["case"] = dict(case) if case else None
    prepared["artifact"]["origin_declared"] = origin_policy == ORIGIN_POLICY_META
    prepared["artifact"]["symmetry"] = {
        "quadrants": meta.get("quadrants"),
        "symmetry_plane": meta.get("symmetry_plane"),
        "source": "response meta" if (meta.get("quadrants") or meta.get("symmetry_plane"))
        else None,
    }
    prepared["artifact"]["angular_sampling"] = ANGULAR_SAMPLING_ID
    _COMPONENT_CACHE.put(cache_key, prepared, _nbytes_of(prepared))
    return prepared


def _converted(pressure: np.ndarray, freqs: np.ndarray) -> np.ndarray:
    """One conversion seam, exactly ``horn_import.convert_asset``'s call."""
    out = accel_to_canonical(pressure, freqs)
    return np.asarray(out, dtype=np.complex128)


# --------------------------------------------------------------------------- internal artifact


def load_component_artifact(manifest_path: Any, *, root: Any = ".",
                            runs_root: Any = None) -> dict[str, Any]:
    """Load an internal ``hornfab-component-artifact-v1`` manifest + NPZ, fail-closed.

    Checks: bounded manifest size, path inside the approved roots, the NPZ in the manifest's own
    directory, exact byte size and SHA-256, an allow-list of NPZ members (``allow_pickle=False``),
    element caps, finite complex samples, unit directions, ascending frequencies/cut angles, the
    canonical basis declaration, and the assembly medium.  Returns the same prepared shape as
    :func:`prepare_horn_component`.

    ``component_id`` is always **recomputed** from the field bytes and the declared basis; a
    ``component_id`` written in a manifest is ignored rather than trusted.
    """
    root_p = Path(root).resolve()
    runs_p = Path(runs_root).resolve() if runs_root is not None else HA.default_runs_root().resolve()
    roots = _approved_roots(root_p, runs_p)
    manifest_file = _resolve_under(roots, Path(manifest_path), "component manifest")
    manifest = _read_json_bounded(manifest_file, limit=_MAX_MANIFEST_BYTES,
                                  what="component manifest")
    if manifest.get("schema") != ARTIFACT_SCHEMA:
        raise _refuse("REFUSED_ARTIFACT_SCHEMA",
                      f"manifest schema {manifest.get('schema')!r} is not {ARTIFACT_SCHEMA!r}",
                      "select a component artifact of this schema")
    unknown = set(manifest) - _ARTIFACT_MANIFEST_KEYS
    if unknown:
        raise _refuse("REFUSED_ARTIFACT_SCHEMA", f"manifest has unknown keys {sorted(unknown)}",
                      "regenerate the manifest with the documented schema")
    missing = _ARTIFACT_MANIFEST_KEYS - {"component_id", "box", "driver_id", "design_hash",
                                         "provenance", "claims", "warnings", "notes"} - set(manifest)
    if missing:
        raise _refuse("REFUSED_ARTIFACT_SCHEMA", f"manifest lacks {sorted(missing)}",
                      "regenerate the manifest with the documented schema")

    field = manifest.get("field")
    if not isinstance(field, Mapping) or not isinstance(field.get("file"), str):
        raise _refuse("REFUSED_ARTIFACT_SCHEMA", "manifest.field.file is required",
                      "regenerate the manifest")
    declared_bytes = int(field.get("bytes", -1))
    declared_sha = str(field.get("sha256", ""))
    if len(declared_sha) != 64 or any(c not in "0123456789abcdef" for c in declared_sha):
        raise _refuse("REFUSED_ARTIFACT_SCHEMA", "manifest.field.sha256 must be 64 lowercase hex",
                      "regenerate the manifest")
    rel = str(field["file"])
    if "\\" in rel or rel.startswith("/") or any(part in ("", ".", "..") for part in rel.split("/")):
        raise _refuse("REFUSED_ARTIFACT_PATH", f"field.file {rel!r} is not a safe relative path",
                      "store the NPZ beside the manifest with a plain name")
    npz_path = _resolve_under(roots, manifest_file.parent / rel, "component field NPZ")
    if npz_path.parent != manifest_file.parent.resolve():
        raise _refuse("REFUSED_ARTIFACT_PATH",
                      f"field NPZ {npz_path} is not in the manifest's directory",
                      "keep the NPZ beside its manifest")
    size = int(npz_path.stat().st_size)
    if size > _MAX_FIELD_NPZ_BYTES:
        raise _refuse("REFUSED_ARTIFACT_SIZE",
                      f"field NPZ is {size} bytes > {_MAX_FIELD_NPZ_BYTES}",
                      "reduce the field or split the artifact")
    if declared_bytes != size:
        raise _refuse("REFUSED_ARTIFACT_SIZE",
                      f"declared {declared_bytes} bytes but the NPZ is {size}",
                      "regenerate the manifest")
    sha = _sha256_file(npz_path)
    if sha != declared_sha:
        raise _refuse("REFUSED_ARTIFACT_CHECKSUM",
                      "field NPZ SHA-256 does not match the manifest",
                      "regenerate the manifest from the exact NPZ")

    with np.load(npz_path, allow_pickle=False) as archive:
        extra = set(archive.files) - _ARTIFACT_NPZ_MEMBERS
        if extra:
            raise _refuse("REFUSED_ARTIFACT_MEMBER",
                          f"field NPZ has unexpected members {sorted(extra)}",
                          "store only freqs_hz, dirs_xyz, pressure_pa, h_angles_deg, "
                          "v_angles_deg and the optional radii_m")
        lack = _ARTIFACT_REQUIRED_NPZ_MEMBERS - set(archive.files)
        if lack:
            raise _refuse("REFUSED_ARTIFACT_MEMBER", f"field NPZ lacks {sorted(lack)}",
                          "regenerate the field NPZ")
        freqs = _check_freqs(archive["freqs_hz"])
        h_ang = _check_angles(archive["h_angles_deg"], "h_angles_deg")
        v_ang = _check_angles(archive["v_angles_deg"], "v_angles_deg")
        dirs = _unit(archive["dirs_xyz"], "dirs_xyz")
        raw_radii = np.asarray(archive["radii_m"]) if "radii_m" in archive.files else None
        raw_pressure = np.asarray(archive["pressure_pa"])
        if raw_pressure.dtype.kind != "c" or raw_pressure.dtype.itemsize != 16:
            raise _refuse("REFUSED_MAGNITUDE_ONLY",
                          f"pressure_pa dtype {raw_pressure.dtype} is not complex128",
                          "store little-endian complex128 pressure")
        if raw_pressure.dtype.byteorder not in ("<", "=", "|"):
            raise _refuse("REFUSED_ARTIFACT_MEMBER",
                          f"pressure_pa byte order {raw_pressure.dtype.byteorder!r} is not "
                          "little-endian", "store a little-endian array")
        if raw_pressure.size > _MAX_FIELD_ELEMENTS:
            raise _refuse("REFUSED_ARTIFACT_SIZE",
                          f"pressure_pa has {raw_pressure.size} elements > {_MAX_FIELD_ELEMENTS}",
                          "reduce the field")
        pressure = _check_complex(raw_pressure, (freqs.size, dirs.shape[0]), "pressure_pa")
    radii = None if raw_radii is None else _check_radii(raw_radii, dirs.shape[0])

    angular = manifest.get("angular")
    if not isinstance(angular, Mapping):
        raise _refuse("REFUSED_ARTIFACT_SCHEMA", "manifest.angular is required",
                      "regenerate the manifest")
    try:
        h_n = int(angular["h_n"])
        v_n = int(angular["v_n"])
        balloon_n = int(angular["balloon_n"])
    except (KeyError, TypeError, ValueError):
        raise _refuse("REFUSED_ARTIFACT_SCHEMA", "manifest.angular needs h_n/v_n/balloon_n",
                      "regenerate the manifest") from None
    if h_n != h_ang.size or v_n != v_ang.size or h_n + v_n + balloon_n != dirs.shape[0]:
        raise _refuse("REFUSED_MALFORMED_FIELD",
                      "declared angular counts disagree with the stored arrays",
                      "regenerate the manifest and field together")
    if int(manifest.get("n_freqs", -1)) != freqs.size:
        raise _refuse("REFUSED_MALFORMED_FIELD", "declared n_freqs disagrees with freqs_hz",
                      "regenerate the manifest")
    band = manifest.get("band_hz")
    if not (isinstance(band, (list, tuple)) and len(band) == 2
            and abs(float(band[0]) - float(freqs[0])) <= 1e-9 * max(1.0, abs(float(freqs[0])))
            and abs(float(band[1]) - float(freqs[-1])) <= 1e-9 * max(1.0, abs(float(freqs[-1])))):
        raise _refuse("REFUSED_MALFORMED_FIELD", "declared band_hz disagrees with freqs_hz",
                      "regenerate the manifest")

    medium = manifest.get("medium")
    if not isinstance(medium, Mapping):
        raise _refuse("REFUSED_ARTIFACT_SCHEMA", "manifest.medium is required",
                      "declare sound_speed_m_per_s")
    speed = _finite_float(medium.get("sound_speed_m_per_s"), "medium.sound_speed_m_per_s")
    if abs(speed - SPEED_OF_SOUND_MPS) > 1e-9 * SPEED_OF_SOUND_MPS:
        raise _refuse("REFUSED_INCOMPATIBLE_MEDIUM",
                      f"artifact medium {speed} m/s != assembly medium {SPEED_OF_SOUND_MPS} m/s",
                      "re-solve/declare the field for the same air speed")
    basis = manifest.get("basis")
    if not isinstance(basis, Mapping):
        raise _refuse("REFUSED_ARTIFACT_SCHEMA", "manifest.basis is required",
                      "declare the canonical basis")
    if (basis.get("per_input") not in _PER_INPUTS
            or basis.get("time_convention") != contracts.TIME_CONVENTION
            or basis.get("quantity") != "pressure_pa"
            or basis.get("angular_frame") != "cartesian_dirs"):
        raise _refuse("REFUSED_ARTIFACT_BASIS",
                      "artifact basis must declare one of "
                      f"{list(_PER_INPUTS)} in the canonical exp(+j omega t) / pressure_pa / "
                      "cartesian_dirs frame",
                      "convert the field at its own import boundary and declare the result")
    per_input = str(basis["per_input"])
    reference = basis.get("reference") if isinstance(basis.get("reference"), Mapping) else None
    distance = _finite_float(manifest.get("distance_m"), "distance_m")
    origin_raw = manifest.get("origin_xyz_m")
    if not (isinstance(origin_raw, (list, tuple)) and len(origin_raw) == 3):
        raise _refuse("REFUSED_ARTIFACT_SCHEMA", "manifest.origin_xyz_m must be 3 numbers",
                      "declare the field origin")
    origin = tuple(_finite_float(v, "origin_xyz_m") for v in origin_raw)
    role = str(manifest.get("role") or "")
    if not role:
        raise _refuse("REFUSED_ARTIFACT_SCHEMA", "manifest.role is required",
                      "declare 'horn', 'woofer' or 'cabinet_woofer'")
    box = None if manifest.get("box") is None else str(manifest["box"])
    driver_id = None if manifest.get("driver_id") is None else str(manifest["driver_id"])
    if role in ("woofer", "cabinet_woofer") and not box:
        raise _refuse("REFUSED_ARTIFACT_SCHEMA", "a woofer/cabinet artifact must declare its box",
                      "declare the box identity the field was solved for")
    origin_kind = manifest.get("origin_kind")
    if origin_kind is None:
        origin_kind = ORIGIN_KIND_SOLO if tuple(origin) == (0.0, 0.0, 0.0) else None
    if origin_kind not in _ORIGIN_KINDS:
        raise _refuse("REFUSED_ARTIFACT_SCHEMA",
                      f"manifest.origin_kind {origin_kind!r} is not one of {list(_ORIGIN_KINDS)}",
                      "declare how the artifact origin is defined (a pose depends on it)")

    source_path = _relative(manifest_file, roots)
    prepared = _make_component(
        role=role, freqs_hz=freqs, dirs_xyz=dirs, pressure_pa=pressure,
        distance_m=distance, origin_xyz=origin, origin_policy=ORIGIN_POLICY_META,
        h_n=h_n, v_n=v_n, balloon_n=balloon_n, h_angles_deg=h_ang, v_angles_deg=v_ang,
        balloon_dirs=dirs[h_n + v_n:], balloon_layout=angular.get("balloon_layout"),
        source={"kind": "component_artifact", "path": source_path, "file_sha256": sha,
                "bytes": size, "manifest_sha256": _sha256_file(manifest_file)},
        conversion={
            "kind": "already_canonical",
            "from_drive": per_input,
            "from_time": contracts.TIME_CONVENTION,
            "to_drive": per_input,
            "to_time": contracts.TIME_CONVENTION,
            "via": "none (artifact declares the canonical basis)",
            "applied_once": False,
        },
        geometry_digest=str(manifest.get("geometry_digest")),
        design_hash=None if manifest.get("design_hash") is None else str(manifest["design_hash"]),
        box=box, driver_id=driver_id,
        producer=dict(manifest.get("provenance") or {}),
        warnings=[str(w) for w in (manifest.get("warnings") or [])],
        notes=[str(n) for n in (manifest.get("notes") or [])],
        file_sha256=sha, per_input=per_input,
        reference=None if reference is None else dict(reference),
        radii_m=radii, origin_kind=origin_kind,
        independent_cabinet_field=manifest.get("independent_cabinet_field"),
        prototype=manifest.get("prototype"),
        cabinet_identity=manifest.get("cabinet_identity"))
    prepared["artifact"]["claims"] = _jsonable(manifest.get("claims") or
                                               {"allowed": list(_CLAIMS_ALLOWED),
                                                "refused": list(_CLAIMS_REFUSED)})
    prepared["artifact"]["symmetry"] = _jsonable(manifest.get("symmetry"))
    prepared["artifact"]["angular_sampling"] = ANGULAR_SAMPLING_ID
    prepared["manifest_path"] = source_path
    _COMPONENT_CACHE.put(("artifact_v1", sha), prepared, _nbytes_of(prepared))
    return prepared


def write_component_artifact(directory: Any, *, component: Mapping[str, Any],
                             name: str = "field",
                             manifest_extra: Mapping[str, Any] | None = None) -> Path:
    """Write one artifact manifest + NPZ from a prepared component (test/tool helper only).

    This is **not** a production writer: it exists so tests and the census/validation tool can
    create a real on-disk artifact without inventing a second format.  It writes exactly two files
    inside a caller-supplied directory.
    """
    if not isinstance(component, Mapping) or "artifact" not in component:
        raise _refuse("REFUSED_MALFORMED_FIELD", "component must be a prepared component dict",
                      "call component_from_fields/prepare_horn_component first")
    directory_p = Path(directory)
    directory_p.mkdir(parents=True, exist_ok=True)
    if any(ch in name for ch in ("\\", "/", ":", "..")):
        raise _refuse("REFUSED_ARTIFACT_PATH", f"name {name!r} is not a plain file stem",
                      "use a plain name")
    art = component["artifact"]
    if component.get("h_angles_deg") is None or component.get("v_angles_deg") is None:
        raise _refuse("REFUSED_ARTIFACT_SCHEMA",
                      "a reusable component artifact must declare its H/V cut angle grids",
                      "build the component from a field that carries its native angle arrays")
    npz_path = directory_p / f"{name}.npz"
    radii = component.get("radii_m")
    payload = {
        "freqs_hz": np.asarray(component["freqs_hz"], dtype=np.float64),
        "dirs_xyz": np.asarray(component["dirs_xyz"], dtype=np.float64),
        "pressure_pa": np.asarray(component["pressure_pa"], dtype=np.complex128),
        "h_angles_deg": np.asarray(component["h_angles_deg"], dtype=np.float64),
        "v_angles_deg": np.asarray(component["v_angles_deg"], dtype=np.float64),
    }
    if radii is not None:
        payload["radii_m"] = np.asarray(radii, dtype=np.float64)
    np.savez(npz_path, **payload)
    manifest = {
        "schema": ARTIFACT_SCHEMA,
        "component_id": art.get("component_id") or component.get("component_id"),
        "role": str(art["role"]),
        "box": art.get("box"),
        "driver_id": art.get("driver_id"),
        "design_hash": art.get("design_hash"),
        "geometry_digest": str(art["geometry_digest"]),
        "origin_kind": art.get("origin_kind"),
        "independent_cabinet_field": art.get("independent_cabinet_field"),
        "prototype": art.get("prototype"),
        "cabinet_identity": _jsonable(art.get("cabinet_identity")),
        "medium": {"sound_speed_m_per_s": SPEED_OF_SOUND_MPS},
        "basis": {"per_input": str(art["basis"]["per_input"]),
                  "time_convention": contracts.TIME_CONVENTION,
                  "quantity": "pressure_pa", "angular_frame": "cartesian_dirs",
                  "reference": _jsonable(art["basis"].get("reference") or {})},
        "distance_m": float(art["distance_m"]),
        "origin_xyz_m": list(art["basis"]["origin_xyz_m"]),
        "angular": {"h_n": int(component["h_n"]), "v_n": int(component["v_n"]),
                    "balloon_n": int(component["balloon_n"]),
                    "balloon_layout": component.get("balloon_layout")},
        "band_hz": [float(np.asarray(component["freqs_hz"])[0]),
                    float(np.asarray(component["freqs_hz"])[-1])],
        "n_freqs": int(np.asarray(component["freqs_hz"]).size),
        "field": {"file": npz_path.name, "sha256": _sha256_file(npz_path),
                  "bytes": int(npz_path.stat().st_size)},
        "provenance": _jsonable(dict(art.get("producer") or {})),
        "claims": _jsonable(art.get("claims") or {}),
        "symmetry": _jsonable(art.get("symmetry")),
        "warnings": list(art.get("warnings") or []),
        "notes": list(art.get("notes") or []),
    }
    if manifest_extra:
        manifest.update({str(k): _jsonable(v) for k, v in manifest_extra.items()})
    unknown = set(manifest) - _ARTIFACT_MANIFEST_KEYS
    if unknown:
        raise _refuse("REFUSED_ARTIFACT_SCHEMA", f"manifest_extra added unknown keys {sorted(unknown)}",
                      "use documented manifest keys only")
    manifest_path = directory_p / f"{name}.json"
    manifest_path.write_text(json.dumps(manifest, indent=1, sort_keys=True, allow_nan=False),
                             encoding="utf-8")
    return manifest_path


#: Bounded field-verification cache: (path, size, mtime_ns) -> (sha256, ok) so repeated
#: inventories/previews do not rehash an unchanged field NPZ.
_FIELD_VERIFY_CACHE: dict[tuple[str, int, int], tuple[str, bool]] = {}
_FIELD_VERIFY_LOCK = threading.RLock()
_FIELD_VERIFY_MAX_ENTRIES = 64


def _verify_field_bytes(path: Path, declared_sha: str | None, declared_bytes: Any) -> dict:
    """Verify a field NPZ's size/sha256 (manifest-only availability is not eligibility)."""
    try:
        stat = path.stat()
    except OSError:
        return {"verified": False, "reason": "field file missing", "sha256": None,
                "bytes": None}
    key = (str(path), int(stat.st_size), int(stat.st_mtime_ns))
    with _FIELD_VERIFY_LOCK:
        cached = _FIELD_VERIFY_CACHE.get(key)
    if cached is not None:
        sha, in_bounds = cached
    else:
        try:
            size_ok = (declared_bytes in (None, "") or int(declared_bytes) == int(stat.st_size))
            if size_ok and int(stat.st_size) <= _MAX_FIELD_NPZ_BYTES:
                sha = _sha256_file(path)
                in_bounds = True
            else:
                sha, in_bounds = "", False
        except (OSError, TypeError, ValueError):
            sha, in_bounds = "", False
        with _FIELD_VERIFY_LOCK:
            if len(_FIELD_VERIFY_CACHE) >= _FIELD_VERIFY_MAX_ENTRIES:
                _FIELD_VERIFY_CACHE.pop(next(iter(_FIELD_VERIFY_CACHE)))
            _FIELD_VERIFY_CACHE[key] = (sha, in_bounds)
    if not in_bounds:
        return {"verified": False,
                "reason": "declared size mismatch or field larger than the hard cap",
                "sha256": None, "bytes": int(stat.st_size)}
    verified = bool(declared_sha and sha == declared_sha)
    return {"verified": verified,
            "reason": None if verified else "field sha256 does not match the manifest",
            "sha256": sha, "bytes": int(stat.st_size)}


def registry_manifests(root: Any = ".", *, runs_root: Any = None, limit: int = 64,
                       verify_fields: bool = False) -> dict:
    """Bounded scan of the approved component-artifact registry (JSON manifests only).

    Registry locations (documented, additive): ``<root>/component_artifacts/*.json`` and
    ``<root>/system_runs/component_artifacts/*.json`` plus the same two under an explicit
    ``runs_root`` when it differs from ``<root>/runs``.

    ``limit`` bounds the number of manifests read.  The result always reports
    ``truncated``/``total``/``returned`` so a caller can refuse to resolve when a matching
    manifest could have been hidden.  ``verify_fields=True`` hashes each field NPZ (bounded,
    cached by size/mtime) so ``usable_for_coherent_sum`` is not a manifest-only claim.
    """
    root_p = Path(root).resolve()
    runs_p = Path(runs_root).resolve() if isinstance(runs_root, (str, Path)) \
        else HA.default_runs_root().resolve()
    roots = _approved_roots(root_p, runs_p)
    directories = [root_p / "component_artifacts", root_p / "system_runs" / "component_artifacts",
                   runs_p / "component_artifacts"]
    seen_dirs: list[str] = []
    all_paths: list[Path] = []
    for directory in directories:
        key = str(directory)
        if key in seen_dirs or not directory.is_dir():
            continue
        seen_dirs.append(key)
        try:
            all_paths.extend(sorted(p for p in directory.glob("*.json") if p.is_file()))
        except OSError:
            continue
    total = len(all_paths)
    rows: list[dict] = []
    for path in all_paths[: max(0, int(limit))]:
        try:
            resolved = _resolve_under(roots, path, "component manifest")
            manifest = _read_json_bounded(resolved, limit=_MAX_MANIFEST_BYTES,
                                          what="component manifest")
        except AssemblyRefusal as exc:
            rows.append({"path": str(path), "ok": False, "refusal": exc.as_dict()})
            continue
        if manifest.get("schema") != ARTIFACT_SCHEMA:
            rows.append({"path": str(path), "ok": False,
                         "refusal": {"code": "REFUSED_ARTIFACT_SCHEMA",
                                     "message": f"schema {manifest.get('schema')!r}",
                                     "remedy": "select a component artifact"}})
            continue
        rows.append(_manifest_summary(resolved, manifest, roots, verify_field=verify_fields))
    return {"registry_dirs": seen_dirs, "scanned": len(rows), "manifests": rows,
            "total": total, "returned": len(rows), "truncated": total > len(rows),
            "limit": int(limit)}


def _manifest_summary(path: Path, manifest: Mapping[str, Any], roots: Sequence[Path],
                      *, verify_field: bool = False) -> dict:
    """Metadata-only summary (never opens the field NPZ)."""
    angular = manifest.get("angular") if isinstance(manifest.get("angular"), Mapping) else {}
    basis = manifest.get("basis") if isinstance(manifest.get("basis"), Mapping) else {}
    medium = manifest.get("medium") if isinstance(manifest.get("medium"), Mapping) else {}
    field = manifest.get("field") if isinstance(manifest.get("field"), Mapping) else {}
    structural: list[str] = []
    if manifest.get("schema") != ARTIFACT_SCHEMA:
        structural.append("schema")
    if basis.get("per_input") not in _PER_INPUTS:
        structural.append("basis.per_input")
    if basis.get("time_convention") != contracts.TIME_CONVENTION:
        structural.append("basis.time_convention")
    if basis.get("angular_frame") != "cartesian_dirs":
        structural.append("basis.angular_frame")
    if manifest.get("origin_kind") not in _ORIGIN_KINDS:
        structural.append("origin_kind")
    try:
        if abs(float(medium.get("sound_speed_m_per_s")) - SPEED_OF_SOUND_MPS) > \
                1e-9 * SPEED_OF_SOUND_MPS:
            structural.append("medium.sound_speed_m_per_s")
    except (TypeError, ValueError):
        structural.append("medium.sound_speed_m_per_s")
    if not isinstance(field.get("file"), str) or field.get("sha256") is None:
        structural.append("field")
    identity = None
    try:
        identity = _cabinet_identity_block(manifest.get("cabinet_identity"))
    except AssemblyRefusal as exc:
        structural.append(f"cabinet_identity: {exc.message}")
    field_check = None
    if verify_field:
        rel = field.get("file")
        candidate = path.parent / str(rel) if isinstance(rel, str) else None
        if candidate is None:
            field_check = {"verified": False, "reason": "no field file declared"}
        else:
            try:
                field_check = _verify_field_bytes(candidate, field.get("sha256"),
                                                  field.get("bytes"))
            except AssemblyRefusal as exc:
                field_check = {"verified": False, "reason": exc.message}
    usable = (not structural) and bool(field_check and field_check.get("verified"))
    return {
        "path": _relative(path, roots),
        "manifest_path": str(path),
        "ok": not structural,
        "structural_problems": structural,
        "verification": ("field_verified" if field_check and field_check.get("verified")
                         else ("field_unverified" if field_check else "manifest_only")),
        "manifest_present": True,
        "field_check": field_check,
        "usable_for_coherent_sum": bool(usable),
        "schema": manifest.get("schema"),
        "role": manifest.get("role"),
        "box": manifest.get("box"),
        "driver_id": manifest.get("driver_id"),
        "design_hash": manifest.get("design_hash"),
        "geometry_digest": manifest.get("geometry_digest"),
        "origin_kind": manifest.get("origin_kind"),
        "origin_xyz_m": manifest.get("origin_xyz_m"),
        "independent_cabinet_field": manifest.get("independent_cabinet_field"),
        "prototype": manifest.get("prototype"),
        "cabinet_identity": identity,
        "per_input": basis.get("per_input"),
        "band_hz": manifest.get("band_hz"),
        "n_freqs": manifest.get("n_freqs"),
        "h_n": angular.get("h_n"), "v_n": angular.get("v_n"),
        "balloon_n": angular.get("balloon_n"),
        "distance_m": manifest.get("distance_m"),
        "field": {"file": field.get("file"), "sha256": field.get("sha256"),
                  "bytes": field.get("bytes")},
    }


# --------------------------------------------------------------------------- Boundary Lab import

#: Bounded locations scanned for BL headless result directories (``.../<experiment>/<stamp>/run``).
_BL_RESULT_ROOTS = ("system_runs/system",)


def _is_horn_excitation(name: str) -> bool:
    return "horn" in str(name).lower()


def _bl_project_snapshot(result_dir: Path) -> dict:
    """The BL project snapshot beside/inside a result dir (small JSON; empty when absent)."""
    for candidate in (result_dir.parent / "case.blab.json",
                      result_dir / "project.snapshot.blab.json",
                      result_dir.parent / "run" / "project.snapshot.blab.json"):
        if candidate.is_file():
            payload = _read_json_optional(candidate)
            if payload:
                return payload
    return {}


def _bl_box_identity(snapshot: Mapping[str, Any]) -> tuple[str | None, dict]:
    """(box id derived from the declared enclosure dimensions, the declared source params)."""
    for document in snapshot.get("generator_documents") or []:
        if not isinstance(document, Mapping):
            continue
        name = str(document.get("id") or document.get("name") or "").lower()
        artifact = document.get("artifact") if isinstance(document.get("artifact"), Mapping) else {}
        meta = artifact.get("provider_metadata") if isinstance(artifact.get("provider_metadata"),
                                                               Mapping) else {}
        source = meta.get("source") if isinstance(meta.get("source"), Mapping) else {}
        if "vented" not in name and not source:
            continue
        try:
            width = float(source["width_m"])
            height = float(source["height_m"])
            depth = float(source["depth_m"])
        except (KeyError, TypeError, ValueError):
            continue
        box = (f"bl_vented_{round(width * 1e3)}x{round(height * 1e3)}x"
               f"{round(depth * 1e3)}mm")
        return box, dict(source)
    return None, {}


def _bl_horn_source_translation(snapshot: Mapping[str, Any],
                               design_hash: str | None = None) -> dict | None:
    """The declared imported-horn transform in the BL project frame, when unambiguous.

    Boundary Lab records each imported mesh with ``translation_mm`` and ``scale_factor``.  This is
    the only declared pose mapping between the HornFab standalone horn mesh frame and the BL
    project frame; it is read, never guessed.
    """
    entries = [entry for entry in (snapshot.get("imported_meshes") or [])
               if isinstance(entry, Mapping)]
    horns = [entry for entry in entries if "horn" in str(entry.get("name") or "").lower()
             or str(entry.get("source_file") or "").lower().find("horn") >= 0]
    if design_hash:
        matching = [entry for entry in horns if design_hash in str(entry.get("source_file") or "")]
        if matching:
            horns = matching
    if len(horns) != 1:
        return None
    entry = horns[0]
    try:
        translation = [float(v) for v in entry.get("translation_mm") or (0.0, 0.0, 0.0)]
        scale = float(entry.get("scale_factor", 1.0))
    except (TypeError, ValueError):
        return None
    if len(translation) != 3 or not all(math.isfinite(v) for v in translation):
        return None
    if abs(scale - 1.0) > 1e-9:
        return None
    return {"translation_m": [v * 1e-3 for v in translation],
            "source_file": entry.get("source_file"), "scale_factor": scale}


def component_from_bl_headless(result_dir: Any, *, root: Any = ".", role: str = "woofer",
                               excitation: str | None = None,
                               runs_root: Any = None) -> dict[str, Any]:
    """Import one **isolated** Boundary Lab headless result as a reusable component.

    Uses the existing reader (:func:`hornlab_search.system.boundarylab.bl_results.read_bl_headless_result`)
    and never re-reads the BL arrays by hand.  Fail-closed guarantees:

    * the result must be a complete headless read;
    * every excitation must be a non-horn, isolated cabinet/woofer drive — a result carrying an
      ``excitation:horn`` (or any horn component) is refused as a cabinet field;
    * more than one independent excitation needs an explicit ``excitation`` selection (a single
      cabinet drive is the only default);
    * horizontal **and** vertical polar observation domains are required, with one shared
      source-geometry hash.

    The imported field is cuts-only (no balloon): 3-D claims stay unavailable.  Its origin is the
    BL project global frame, so a pose in another frame must be declared explicitly.
    """
    from hornlab_search.system.boundarylab import bl_results as bl

    root_p = Path(root).resolve()
    runs_p = Path(runs_root).resolve() if runs_root is not None else HA.default_runs_root().resolve()
    roots = _approved_roots(root_p, runs_p)
    result_path = _resolve_under(roots, Path(result_dir), "BL result directory")
    if not bl.is_bl_headless_result_dir(result_path):
        raise _refuse("REFUSED_MISSING_SOURCE",
                      f"{result_path} is not a Boundary Lab headless result directory",
                      "pass the directory holding manifest.json/domains.json/frequencies/")
    try:
        result = bl.read_bl_headless_result(result_path)
    except contracts.DataQualityError as exc:
        raise _refuse("REFUSED_INCOMPLETE_BL_RESULT", str(exc),
                      "import a complete BL headless result only") from None

    compiled = _read_json_optional(result_path / "compiled-system.json") or {}
    components = [c for c in (compiled.get("components") or []) if isinstance(c, Mapping)]
    horn_components = [c for c in components if _is_horn_excitation(str(c.get("id") or ""))
                       or "horn" in str(c.get("kind") or "").lower()]
    horn_excitations = [name for name in result.excitation_ids if _is_horn_excitation(name)]
    if horn_components or horn_excitations:
        raise _refuse("REFUSED_NOT_INDEPENDENT_CABINET",
                      f"{result_path.name} is an assembled result: horn component(s) "
                      f"{[c.get('id') for c in horn_components]}, horn excitation(s) "
                      f"{horn_excitations}; it is not an isolated cabinet/woofer field",
                      "import a cabinet-only BL result (no horn source)")
    if excitation is None:
        if len(result.excitation_ids) != 1:
            raise _refuse("REFUSED_NOT_INDEPENDENT_CABINET",
                          f"{result_path.name} declares {list(result.excitation_ids)}; an "
                          "isolated cabinet field must be one cabinet drive",
                          "pass excitation=<id> to select one explicitly")
        excitation = result.excitation_ids[0]
    if excitation not in result.excitation_ids:
        raise _refuse("REFUSED_MISSING_COMPONENT",
                      f"excitation {excitation!r} is not in {list(result.excitation_ids)}",
                      "select a declared excitation id")

    horizontal: dict | None = None
    vertical: dict | None = None
    geometry_hashes: set[str] = set()
    for domain in result.domain_ids():
        fields = result.fields_for(domain)
        observation = fields[0].observation
        if observation.kind != "polar_observation" or observation.angles_deg is None:
            continue
        plane = str((observation.metadata or {}).get("plane") or "").lower()
        selected = next((f for f in fields if f.excitation_id == excitation), None)
        if selected is None:
            continue
        entry = {"domain": domain, "angles": np.asarray(observation.angles_deg, dtype=float),
                 "pressure": np.asarray(selected.p_pa, dtype=np.complex128),
                 "radii": np.asarray(np.linalg.norm(observation.points_m, axis=1), dtype=float),
                 "basis": selected.basis, "per_input": selected.basis.per_input,
                 "declaration": selected.per_input_declaration}
        geometry_hashes.add(str(selected.basis.source_geometry_hash))
        if plane == "horizontal" and horizontal is None:
            horizontal = entry
        elif plane == "vertical" and vertical is None:
            vertical = entry
    if horizontal is None or vertical is None:
        raise _refuse("REFUSED_MALFORMED_FIELD",
                      "an isolated cabinet field needs horizontal AND vertical polar domains; "
                      f"found {sorted(result.domain_ids())}",
                      "re-export the BL result with both polar observation planes")
    if len(geometry_hashes) != 1 or not next(iter(geometry_hashes)):
        raise _refuse("REFUSED_GEOMETRY_MISMATCH",
                      f"the polar domains do not share one source-geometry hash: "
                      f"{sorted(geometry_hashes)}",
                      "re-export from one source geometry")
    geometry = next(iter(geometry_hashes))
    h_freqs = np.asarray(result.frequencies_hz, dtype=float)
    for entry in (horizontal, vertical):
        if entry["pressure"].shape[0] != h_freqs.size:
            raise _refuse("REFUSED_MALFORMED_FIELD", "pressure frequency axis mismatch",
                          "re-export the BL result")
    h_ang = _check_angles(horizontal["angles"], "BL horizontal angles_deg")
    v_ang = _check_angles(vertical["angles"], "BL vertical angles_deg")
    h_dirs = np.column_stack([np.sin(np.radians(h_ang)), np.zeros_like(h_ang),
                              np.cos(np.radians(h_ang))])
    v_dirs = np.column_stack([np.zeros_like(v_ang), np.sin(np.radians(v_ang)),
                              np.cos(np.radians(v_ang))])
    dirs = np.vstack([h_dirs, v_dirs])
    pressure = np.concatenate([horizontal["pressure"], vertical["pressure"]], axis=1)
    radii = np.concatenate([horizontal["radii"], vertical["radii"]])
    distance_h, distance_v = float(np.mean(horizontal["radii"])), float(np.mean(vertical["radii"]))
    distance = float(np.mean(np.concatenate([horizontal["radii"], vertical["radii"]])))
    per_input = str(horizontal["per_input"])
    if vertical["per_input"] != per_input:
        raise _refuse("REFUSED_INCOMPATIBLE_BASIS",
                      f"H/V domains differ in per_input ({per_input!r} vs "
                      f"{vertical['per_input']!r})", "re-export with one drive basis")
    voltage = result.data_quality.get("transducer_reference_voltage_v")
    reference = {"per_input": per_input,
                 "value": None if voltage is None else float(voltage),
                 "unit": None if voltage is None else "V",
                 "declaration": horizontal["declaration"]}
    snapshot = _bl_project_snapshot(result_path)
    box, box_source = _bl_box_identity(snapshot)
    horn_pose = _bl_horn_source_translation(snapshot)
    warnings = [
        "Boundary Lab prototype: an isolated cabinet/woofer result, not an installed-system "
        "solve and not a speaker_solve box",
        "cuts-only import: no 3-D balloon, so DI / sound-power / balloon claims stay unavailable",
        "the field origin is the BL project global frame; any placement in another frame must be "
        "declared explicitly",
    ]
    if per_input == "V_rms":
        warnings.append(f"field is normalised to the declared {reference['value']} V RMS voltage "
                        "reference; a level match against a normal-velocity field is relative only")
    notes = [
        f"excitation {excitation!r} selected from {list(result.excitation_ids)}",
        f"H polar {h_ang.size} angles / V polar {v_ang.size} angles at "
        f"{distance_h:.6g} m and {distance_v:.6g} m",
    ]
    manifest_payload = _read_json_optional(result_path / "manifest.json") or {}
    producer = {
        "kind": "boundary_lab_headless_result",
        "bl_result": result.provenance.as_dict(),
        "data_quality": _jsonable(dict(result.data_quality)),
        "unit_conversion": [record.as_dict() for record in result.conversion
                            if record.excitation_id == excitation],
        "excitation_id": excitation,
        "excitation_ids": list(result.excitation_ids),
        "compiled_components": [{"id": c.get("id"), "kind": c.get("kind")} for c in components],
        "meshes": [{"id": m.get("id"), "name": m.get("name"), "purpose": m.get("purpose"),
                    "sha256": m.get("sha256"), "size_bytes": m.get("size_bytes")}
                   for m in (manifest_payload.get("meshes") or []) if isinstance(m, Mapping)],
        "reference_voltage_v": None if voltage is None else float(voltage),
        "reference_source": ("artifact-declared data_quality.transducer_reference_voltage_v "
                             "(system/calibration.py semantics: never guess 1 V vs 2.83 V)"),
        "box_source_parameters": box_source,
        "driver_parameters": [{"id": c.get("id"), "kind": c.get("kind"),
                               "parameters": dict(c.get("parameters") or {})}
                              for c in components if isinstance(c.get("parameters"), Mapping)],
        "mesh_dimensions_note": ("the headless manifest records mesh id/name/purpose/sha256/"
                                 "size_bytes; node/triangle counts are in the mesh files, not "
                                 "read here"),
        "bl_horn_source_placement": horn_pose,
    }
    prepared = _make_component(
        role=role, freqs_hz=h_freqs, dirs_xyz=dirs, pressure_pa=pressure,
        distance_m=distance, origin_xyz=(0.0, 0.0, 0.0),
        origin_policy=ORIGIN_POLICY_META,
        h_n=int(h_ang.size), v_n=int(v_ang.size), balloon_n=0,
        h_angles_deg=h_ang, v_angles_deg=v_ang, balloon_dirs=None, balloon_layout=None,
        source={"kind": "boundary_lab_headless_result", "path": _relative(result_path, roots),
                "domains": [horizontal["domain"], vertical["domain"]],
                "excitation": excitation, "file_sha256": None},
        conversion={
            "kind": "bl_canonical",
            "from_drive": per_input,
            "from_time": contracts.TIME_CONVENTION,
            "to_drive": per_input,
            "to_time": contracts.TIME_CONVENTION,
            "via": "boundarylab.bl_results.read_bl_headless_result (no re-implementation)",
            "applied_once": True,
        },
        geometry_digest=geometry, design_hash=None, box=box, driver_id=None,
        producer=producer, warnings=warnings, notes=notes, per_input=per_input,
        reference=reference, radii_m=radii, origin_kind=ORIGIN_KIND_PROJECT,
        independent_cabinet_field=True, prototype=True,
        claims_allowed=("isolated_component_field", "relative_angular_complex",
                        "screen_complex_approx_assembly", "absolute_pa_per_declared_input"))
    prepared["artifact"]["symmetry"] = None
    prepared["artifact"]["angular_sampling"] = ANGULAR_SAMPLING_ID
    prepared["bl_result_dir"] = _relative(result_path, roots)
    prepared["bl_horn_source_placement"] = horn_pose
    _COMPONENT_CACHE.put(("bl_v1", str(result.provenance.manifest_sha256), excitation),
                         prepared, _nbytes_of(prepared))
    return prepared


def _bl_result_summary(result_dir: Path, *, roots: Sequence[Path] = ()) -> dict:
    """Classify one BL headless result dir from small JSON only (manifest + compiled system)."""
    manifest = _read_json_optional(result_dir / "manifest.json") or {}
    row: dict[str, Any] = {"path": _relative(result_dir, roots) if roots else str(result_dir)}
    schema = manifest.get("schema")
    if schema is None:
        row.update({"ok": False, "reason": "no headless manifest"})
        return row
    row["schema"] = schema
    row["schema_version"] = manifest.get("schema_version")
    row["status"] = manifest.get("status")
    row["solve_kind"] = manifest.get("solve_kind")
    row["backend_id"] = manifest.get("backend_id")
    excitations = [str(x) for x in manifest.get("excitation_port_ids") or []]
    row["excitations"] = excitations
    freqs = np.asarray(manifest.get("frequencies_hz") or (), dtype=float)
    row["n_freqs"] = int(freqs.size)
    row["band_hz"] = [float(freqs[0]), float(freqs[-1])] if freqs.size else None
    compiled = _read_json_optional(result_dir / "compiled-system.json") or {}
    components = [c for c in (compiled.get("components") or []) if isinstance(c, Mapping)]
    horn_components = [str(c.get("id")) for c in components
                       if _is_horn_excitation(str(c.get("id") or ""))
                       or "horn" in str(c.get("kind") or "").lower()]
    horn_excitations = [name for name in excitations if _is_horn_excitation(name)]
    complete = row["status"] == "complete"
    row["independent_cabinet_field"] = bool(
        complete and not horn_components and not horn_excitations and len(excitations) == 1)
    row["assembled"] = bool(horn_components or horn_excitations)
    row["horn_components"] = horn_components
    row["horn_excitations"] = horn_excitations
    snapshot = _bl_project_snapshot(result_dir)
    box, params = _bl_box_identity(snapshot)
    row["box"] = box
    row["box_parameters_source"] = params or None
    row["driver_id"] = None
    row["bl_horn_source_placement"] = _bl_horn_source_translation(snapshot)
    return row


def discover_bl_results(root: Any = ".", *, limit: int = 40) -> dict:
    """Bounded discovery of BL headless result dirs under ``system_runs/system/*/*/run``."""
    root_p = Path(root).resolve()
    rows: list[dict] = []
    scanned = 0
    for relative in _BL_RESULT_ROOTS:
        base = root_p / relative
        if not base.is_dir():
            continue
        try:
            experiments = sorted(p for p in base.iterdir() if p.is_dir())
        except OSError:
            continue
        for experiment in experiments:
            try:
                stamps = sorted((p for p in experiment.iterdir() if p.is_dir()), reverse=True)
            except OSError:
                continue
            for stamp in stamps:
                run_dir = stamp / "run"
                if not (run_dir / "manifest.json").is_file():
                    continue
                scanned += 1
                if len(rows) >= limit:
                    break
                try:
                    rows.append(_bl_result_summary(run_dir, roots=(root_p,)))
                except Exception as exc:            # noqa: BLE001 - a bad dir is a report row
                    rows.append({"path": _relative(run_dir, (root_p,)), "ok": False,
                                 "error": f"{type(exc).__name__}: {exc}"})
    independent = [r for r in rows if r.get("independent_cabinet_field")]
    assembled = [r for r in rows if r.get("assembled")]
    other = [r for r in rows if not r.get("independent_cabinet_field") and not r.get("assembled")]
    return {"scanned": scanned, "rows": rows, "independent": independent,
            "assembled": assembled, "other": other}


# --------------------------------------------------------------------------- cabinet identity

#: Float box-parameter keys the installed reference defines an enclosure by.
_BOX_PARAMETER_KEYS = (
    "cap_diameter_m", "cone_depth_m", "depth_m", "driver_diameter_m", "driver_y_m", "height_m",
    "port_area_m2", "port_length_m", "port_nfr", "port_roundover_m", "port_wall_m", "port_y_m",
    "surround_width_m", "wall_m", "width_m",
)


def _box_parameters(raw: Any) -> dict[str, float]:
    """The authoritative float box parameters (all declared float keys), or ``{}``."""
    if not isinstance(raw, Mapping):
        return {}
    out: dict[str, float] = {}
    for key, value in raw.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue
        number = float(value)
        if math.isfinite(number):
            out[str(key)] = number
    return out


def _box_parameters_equal(a: Mapping[str, float], b: Mapping[str, float]) -> bool:
    if set(a) != set(b):
        return False
    return all(abs(a[k] - b[k]) <= _BOX_PARAMETER_TOL * max(1.0, abs(a[k]), abs(b[k]))
               for k in a)


def cabinet_geometry_id(*, box: str | None, box_parameters: Mapping[str, Any],
                        cabinet_mesh_sha256: str | None = None,
                        recipe: Mapping[str, Any] | None = None) -> str:
    """Canonical **cabinet/box geometry** identity used to bind an independent field.

    Derived from the physical box parameters (and the declared cabinet source mesh sha256 or a
    canonical builder recipe id), never from the merged installed mesh or from a label.
    """
    payload = {
        "box": box,
        "box_parameters": {k: round(float(v), 12)
                           for k, v in sorted(_box_parameters(box_parameters).items())},
    }
    if cabinet_mesh_sha256:
        payload["cabinet_mesh_sha256"] = str(cabinet_mesh_sha256)
    if recipe:
        payload["recipe"] = {"recipe_id": str(recipe.get("recipe_id") or ""),
                             "mesh_spec_hash": recipe.get("mesh_spec_hash")}
    return contracts.domain_sha16(CABINET_IDENTITY_DOMAIN, payload)


def _cabinet_identity_block(raw: Any) -> dict[str, Any] | None:
    """Normalise/validate an artifact ``cabinet_identity`` block (additive, fail-closed).

    Raises :class:`AssemblyRefusal` for an unknown key or a malformed declared field; the block
    itself is optional (a horn artifact has none).
    """
    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        raise _refuse("REFUSED_ARTIFACT_SCHEMA", "cabinet_identity must be an object",
                      "regenerate the manifest")
    unknown = set(raw) - _CABINET_IDENTITY_KEYS
    if unknown:
        raise _refuse("REFUSED_ARTIFACT_SCHEMA",
                      f"cabinet_identity has unknown keys {sorted(unknown)}",
                      "use the documented identity keys")
    identity: dict[str, Any] = {}
    for key in ("identity_id", "box", "driver_id", "cabinet_mesh_sha256", "grid_id",
                "frequency_grid_sha256", "source_motion", "termination",
                "frame_origin_policy", "verified_by"):
        value = raw.get(key)
        identity[key] = None if value is None else str(value)
    identity["box_parameters"] = _box_parameters(raw.get("box_parameters"))
    recipe = raw.get("cabinet_geometry_recipe")
    identity["cabinet_geometry_recipe"] = (dict(recipe) if isinstance(recipe, Mapping)
                                           else None)
    try:
        identity["source_tags"] = ([int(t) for t in raw.get("source_tags") or []])
        identity["component_channel_tag"] = (None if raw.get("component_channel_tag") is None
                                             else int(raw["component_channel_tag"]))
        identity["port_channel_tag"] = (None if raw.get("port_channel_tag") is None
                                        else int(raw["port_channel_tag"]))
        identity["throat_channel_tag"] = (None if raw.get("throat_channel_tag") is None
                                          else int(raw["throat_channel_tag"]))
        identity["n_frequencies"] = (None if raw.get("n_frequencies") is None
                                     else int(raw["n_frequencies"]))
    except (TypeError, ValueError):
        raise _refuse("REFUSED_ARTIFACT_SCHEMA",
                      "cabinet_identity channel tags/counts must be integers",
                      "regenerate the manifest") from None
    observation = raw.get("observation")
    identity["observation"] = (dict(observation) if isinstance(observation, Mapping) else None)
    return identity


def _case_cabinet_identity(case: Mapping[str, Any]) -> dict[str, Any]:
    """The **required** cabinet identity implied by one solved installed case.

    Uses only what the case (and its ``physical_inputs``/``producer_manifest``) declares.  A
    missing ``driver_id`` stays ``None`` and is *not* a wildcard.
    """
    physical = case.get("physical_inputs") if isinstance(case.get("physical_inputs"),
                                                         Mapping) else {}
    cabinet = physical.get("cabinet") if isinstance(physical.get("cabinet"), Mapping) else {}
    placement = physical.get("placement") if isinstance(physical.get("placement"),
                                                        Mapping) else {}
    source = physical.get("source") if isinstance(physical.get("source"), Mapping) else {}
    numerical = physical.get("numerical") if isinstance(physical.get("numerical"),
                                                        Mapping) else {}
    box_parameters = (_box_parameters(case.get("box_parameters"))
                      or _box_parameters(cabinet.get("box_parameters")))
    mesh_sha = (case.get("cabinet_mesh_sha256") or cabinet.get("cabinet_mesh_sha256"))
    frequencies = [float(f) for f in ((case.get("physical_inputs") or {}).get("numerical", {})
                                      or {}).get("frequencies_hz") or []]
    frequency_sha = None
    if numerical.get("frequencies_sha256"):
        frequency_sha = str(numerical["frequencies_sha256"])
    elif frequencies:
        frequency_sha = _sha_array(np.asarray(frequencies, dtype=float))
    tags = source.get("excitation_tags") or [THROAT_CHANNEL_TAG, CONE_CHANNEL_TAG,
                                            PORT_CHANNEL_TAG]
    identity = {
        "identity_id": None,
        "box": None if case.get("box") is None else str(case.get("box")),
        "box_parameters": box_parameters,
        "driver_id": (None if case.get("driver_id") is None
                      else str(case.get("driver_id") or None)),
        "cabinet_mesh_sha256": None if mesh_sha is None else str(mesh_sha),
        "cabinet_geometry_recipe": None,
        "source_tags": sorted(int(t) for t in tags),
        "component_channel_tag": CONE_CHANNEL_TAG,
        "port_channel_tag": PORT_CHANNEL_TAG,
        "throat_channel_tag": THROAT_CHANNEL_TAG,
        "source_motion": str(source.get("source_motion")
                             or (case.get("solver_meta") or {}).get("source_motion")
                             or CABINET_SOURCE_MOTION),
        "termination": CABINET_TERMINATION_PRESCRIBED,
        "grid_id": None if case.get("grid_id") is None else str(case.get("grid_id")),
        "n_frequencies": (int(case["n_frequencies"]) if case.get("n_frequencies") is not None
                          else (len(frequencies) or None)),
        "frequency_grid_sha256": frequency_sha,
        "observation": {"distance_m": case.get("distance_m"),
                        "n_angles": (case.get("solver_meta", {}) or {}).get("angle_count"),
                        "balloon_n": ((case.get("solver_meta", {}) or {}).get("balloon_points")
                                      if isinstance(case.get("solver_meta"), Mapping) else None)},
        "frame_origin_policy": str(case.get("frame_origin_policy")
                                   or placement.get("frame_origin_policy")
                                   or "unknown"),
        "verified_by": "installed_case",
        "drive": case.get("drive"),
        "physical_driver_parameters": None,
        "geometry_recipe_hint": {"box": case.get("box"),
                                 "box_parameters": box_parameters,
                                 "cabinet_mesh_sha256": None if mesh_sha is None
                                 else str(mesh_sha)},
    }
    return identity


def _identity_differences(required: Mapping[str, Any],
                          declared: Mapping[str, Any] | None) -> tuple[list[str], dict]:
    """Hard-identity differences between the installed case and an artifact (empty == match).

    Hard identity: box, exact box parameters, driver identity (``None`` is never a wildcard),
    cabinet geometry lineage (exact mesh sha256 or canonical recipe with equal box parameters and
    a completed closure/area audit), source tags/channel, source motion, termination.  Support
    (grid/frequency/observation) is compared separately: it gates *native* claims, not identity.
    """
    if not declared:
        return ["the artifact declares no cabinet identity block (box_parameters/cabinet mesh/"
                "source tags); a field cannot be bound to this case"], {}
    problems: list[str] = []
    if str(declared.get("box") or "") != str(required.get("box") or ""):
        problems.append(f"box {declared.get('box')!r} != installed case box "
                        f"{required.get('box')!r}")
    required_params = required.get("box_parameters") or {}
    declared_params = declared.get("box_parameters") or {}
    if not required_params:
        problems.append("the installed case declares no box_parameters; identity cannot be proven")
    elif not _box_parameters_equal(required_params, declared_params):
        if set(required_params) != set(declared_params):
            problems.append(
                "box_parameters keys differ: required "
                f"{sorted(required_params)} vs declared {sorted(declared_params)}")
        else:
            differing = {k: (required_params[k], declared_params[k]) for k in required_params
                         if abs(required_params[k] - declared_params[k]) >
                         _BOX_PARAMETER_TOL * max(1.0, abs(required_params[k]),
                                                  abs(declared_params[k]))}
            problems.append(f"box_parameters differ from the installed case: "
                            f"{ {k: v for k, v in list(differing.items())[:4]} }")
    required_driver = required.get("driver_id")
    declared_driver = declared.get("driver_id")
    if required_driver is None and declared_driver is not None:
        problems.append(
            f"the artifact declares driver_id {declared_driver!r} but the installed case has no "
            "authoritative driver_id; an undeclared case driver is not a wildcard")
    elif required_driver is not None and declared_driver != required_driver:
        problems.append(f"driver_id {declared_driver!r} != installed case {required_driver!r}")
    required_mesh = required.get("cabinet_mesh_sha256")
    declared_mesh = declared.get("cabinet_mesh_sha256")
    recipe = declared.get("cabinet_geometry_recipe") or {}
    same_mesh = bool(required_mesh and declared_mesh and required_mesh == declared_mesh)
    recipe_ok = False
    if not same_mesh:
        if not recipe:
            problems.append(
                "cabinet geometry lineage is not proven: the artifact declares neither the "
                f"installed cabinet mesh sha256 {required_mesh!r} nor a canonical "
                "cabinet_geometry_recipe")
        else:
            recipe_params = _box_parameters(recipe.get("box_parameters"))
            audit = recipe.get("closure_audit") if isinstance(recipe.get("closure_audit"),
                                                               Mapping) else {}
            audit_ok = (str(audit.get("status") or "").upper() == "PASS"
                        and audit.get("closed") is True
                        and audit.get("outward_orientation") is True)
            recipe_ok = bool(recipe_params and _box_parameters_equal(required_params,
                                                                    recipe_params) and audit_ok)
            if not recipe_ok:
                problems.append(
                    "the declared cabinet_geometry_recipe is not equivalent to the installed "
                    "cabinet (box_parameters must match and the closure/orientation audit must "
                    "be PASS/closed/outward)")
    required_tags = set(required.get("source_tags") or [])
    declared_tags = set(declared.get("source_tags") or [])
    # A cabinet-only component cannot carry the horn throat source (tag 2; tag 2 is the outer
    # wall on the cabinet-only mesh).  Its hard source identity is the cabinet drive subset
    # (cone tag 3, optional port tag 4); the throat belongs to the horn component.
    throat_tag = int(required.get("throat_channel_tag") or THROAT_CHANNEL_TAG)
    cabinet_required_tags = required_tags - {throat_tag}
    if cabinet_required_tags and not cabinet_required_tags <= declared_tags:
        problems.append(f"source_tags {sorted(declared_tags)} lack the installed case cabinet "
                        f"drive tags {sorted(cabinet_required_tags)}")
    if int(declared.get("component_channel_tag") or 0) != CONE_CHANNEL_TAG:
        problems.append(f"component_channel_tag {declared.get('component_channel_tag')!r} is not "
                        f"the cone channel tag {CONE_CHANNEL_TAG}")
    if CONE_CHANNEL_TAG not in declared_tags:
        problems.append(f"source_tags {sorted(declared_tags)} do not include the driven cone "
                        f"tag {CONE_CHANNEL_TAG}")
    if int(declared.get("port_channel_tag") or 0) != PORT_CHANNEL_TAG:
        problems.append(f"port_channel_tag {declared.get('port_channel_tag')!r} is not "
                        f"{PORT_CHANNEL_TAG} (the port must be recorded separately)")
    if str(declared.get("source_motion") or "") != str(required.get("source_motion") or ""):
        problems.append(f"source_motion {declared.get('source_motion')!r} != installed case "
                        f"{required.get('source_motion')!r}")
    if str(declared.get("termination") or "") != CABINET_TERMINATION_PRESCRIBED:
        problems.append(
            f"termination {declared.get('termination')!r} != "
            f"{CABINET_TERMINATION_PRESCRIBED!r}; the installed reference drives prescribed unit "
            "axial acceleration, a voltage-driven coupled field is a different source")
    support = {
        "grid_id": {"required": required.get("grid_id"), "declared": declared.get("grid_id")},
        "n_frequencies": {"required": required.get("n_frequencies"),
                          "declared": declared.get("n_frequencies")},
        "frequency_grid_sha256": {"required": required.get("frequency_grid_sha256"),
                                  "declared": declared.get("frequency_grid_sha256")},
        "observation": {"required": required.get("observation"),
                        "declared": declared.get("observation")},
        "frame_origin_policy": {"required": required.get("frame_origin_policy"),
                                "declared": declared.get("frame_origin_policy")},
    }
    support_identical = bool(
        support["grid_id"]["declared"] == support["grid_id"]["required"]
        and support["n_frequencies"]["declared"] == support["n_frequencies"]["required"]
        and support["frequency_grid_sha256"]["declared"]
        == support["frequency_grid_sha256"]["required"])
    findings = {"geometry_bound_by": ("cabinet_mesh_sha256" if same_mesh
                                      else ("cabinet_geometry_recipe" if recipe_ok else None)),
                "support_identical": support_identical,
                "support": support}
    return problems, findings


def _verify_loaded_cabinet_identity(component: Mapping[str, Any],
                                    required: Mapping[str, Any]) -> dict:
    """Re-check the loaded artifact's identity/bytes after selection (never trust the registry).

    Returns the finding dict; raises :class:`AssemblyRefusal` on a hard-identity or field-basis
    mismatch so a stale/edited/tampered artifact cannot be silently used.
    """
    artifact = component.get("artifact") or {}
    if artifact.get("independent_cabinet_field") is not True:
        raise _refuse("REFUSED_CABINET_IDENTITY",
                      "the selected artifact does not declare independent_cabinet_field=true",
                      "use a cabinet-only component artifact")
    if str(artifact.get("role") or "") not in ("woofer", "cabinet_woofer"):
        raise _refuse("REFUSED_CABINET_IDENTITY",
                      f"artifact role {artifact.get('role')!r} is not a cabinet/woofer role",
                      "select a cabinet/woofer artifact")
    problems, findings = _identity_differences(required,
                                               artifact.get("cabinet_identity"))
    if problems:
        raise _refuse("REFUSED_CABINET_IDENTITY",
                      "the loaded cabinet artifact does not match the installed case: "
                      + "; ".join(problems),
                      "rebuild the artifact from the exact case identity, or pass the correct "
                      "artifact reference")
    if component.get("per_input") not in ("normal_velocity_mps", "V_rms"):
        raise _refuse("REFUSED_CABINET_IDENTITY",
                      f"loaded field per_input {component.get('per_input')!r} is unknown",
                      "reload the artifact")
    declared_medium = (artifact.get("medium") or {}).get("sound_speed_m_per_s")
    if declared_medium is not None and abs(float(declared_medium) - SPEED_OF_SOUND_MPS) > \
            1e-9 * SPEED_OF_SOUND_MPS:
        raise _refuse("REFUSED_INCOMPATIBLE_MEDIUM",
                      f"loaded cabinet medium {declared_medium} m/s != {SPEED_OF_SOUND_MPS}",
                      "use a field solved for the same air speed")
    return findings


# --------------------------------------------------------------------------- inventory


def _probe_response_meta(path: Path) -> dict:
    """Read ONLY the small ``meta`` member of a response NPZ (never the pressure arrays)."""
    if path.stat().st_size > _MAX_FIELD_NPZ_BYTES:
        raise _refuse("REFUSED_ARTIFACT_SIZE", f"{path.name} is implausibly large",
                      "check the file")
    with np.load(path, allow_pickle=False) as archive:
        if "meta" not in archive.files:
            return {"meta_present": False}
        try:
            meta = json.loads(str(archive["meta"]))
        except (TypeError, ValueError):
            return {"meta_present": False, "error": "meta is not JSON"}
        freqs = np.asarray(archive["freqs_hz"], dtype=float).reshape(-1) \
            if "freqs_hz" in archive.files else np.array([])
        members = set(archive.files)
    return {"meta_present": True, "meta": meta if isinstance(meta, dict) else {},
            "n_freqs": int(freqs.size),
            "band_hz": [float(freqs[0]), float(freqs[-1])] if freqs.size else None,
            "members": sorted(members)}


def _horn_inventory(root_p: Path, runs_p: Path, roots: Sequence[Path], *,
                    case_dir: Any, design_hash: str | None) -> dict:
    """Horn eligibility from metadata only (one small NPZ member, never a pressure array)."""
    try:
        design_dir, resolution, case = _resolve_horn_design_dir(
            case_dir=(Path(case_dir) if case_dir is not None else None), design_hash=design_hash,
            runs_root=runs_p, root=root_p, roots=roots)
        path = _resolve_under(roots, design_dir / "response.npz", "response.npz")
    except AssemblyRefusal as exc:
        return {"role": "horn", "available": False, "usable_for_coherent_sum": False,
                "refusal": exc.as_dict(), "resolution": None, "verification": "metadata_only"}
    row: dict[str, Any] = {
        "role": "horn", "available": True, "resolution": resolution,
        "verification": "metadata_only",
        "path": _relative(path, roots), "size_bytes": int(path.stat().st_size),
        "design_hash": design_dir.name, "case_status": (case or {}).get("status"),
    }
    design_hash_found, mesh_hash, status = _design_identity(design_dir)
    row["design_hash"] = design_hash_found or design_dir.name
    row["geometry_digest"] = mesh_hash or row["design_hash"]
    row["status_ok"] = None if status is None else bool(status.get("ok"))
    try:
        probe = _probe_response_meta(path)
    except AssemblyRefusal as exc:
        row.update({"usable_for_coherent_sum": False, "refusal": exc.as_dict()})
        return row
    row["n_freqs"] = probe.get("n_freqs")
    row["band_hz"] = probe.get("band_hz")
    if not probe.get("meta_present"):
        row.update({"usable_for_coherent_sum": False,
                    "refusal": {"code": "REFUSED_UNKNOWN_BASIS",
                                "message": "response meta is absent/unreadable",
                                "remedy": "regenerate the response with solver metadata"}})
        return row
    meta = probe["meta"]
    stored_time = HA._parse_time_convention(meta.get("z_throat_convention"))
    per_input, reason = HA._parse_per_input(meta)
    problems = []
    if stored_time != "exp(-i omega t)":
        problems.append("stored time convention not proven")
    if per_input is not None or "acceleration" not in str(meta.get("spl_reference", "")).lower():
        problems.append(reason or "stored drive is not unit normal acceleration")
    if HA._distance_m(meta) is None:
        problems.append("distance_m absent")
    has_complex = {"p_h", "p_v", "p_balloon"} <= set(probe.get("members") or [])
    if not has_complex:
        problems.append("no complex p_h/p_v/p_balloon")
    row["baseline"] = {"stored_time_convention": stored_time,
                       "stored_spl_reference": meta.get("spl_reference"),
                       "distance_m": HA._distance_m(meta),
                       "balloon_layout": meta.get("balloon_layout")}
    if problems:
        row.update({"usable_for_coherent_sum": False,
                    "refusal": {"code": "REFUSED_UNKNOWN_BASIS",
                                "message": "; ".join(problems),
                                "remedy": "use a solve whose meta proves the native basis, or "
                                          "supply a canonical component artifact"}})
        return row
    row["usable_for_coherent_sum"] = True
    row["fidelity"] = ASSEMBLY_PREVIEW_FIDELITY
    row["basis"] = {"per_input": "normal_velocity_mps",
                    "time_convention": contracts.TIME_CONVENTION,
                    "angular_frame": "cartesian_dirs",
                    "conversion": "accel_to_canonical (applied at prepare time)",
                    "reference": "1 m/s normal-velocity reference (converted)"}
    row["origin_kind"] = ORIGIN_KIND_SOLO
    row["refusal"] = None
    row["note"] = ("eligibility is metadata-only; prepare_horn_component performs the full "
                   "array/basis validation")
    return row


def _horn_binding(root_p: Path, runs_p: Path, roots: Sequence[Path], *,
                  case_dir: Any, design_hash: str | None) -> dict:
    """Exact occurrence binding + ambiguity check for the standalone horn response.

    A case's own run record pins one response; without it, differing standalone responses for the
    same design hash are an ambiguity and are refused rather than silently substituted.
    """
    digest = str(design_hash or "")
    case: dict = {}
    if case_dir is not None:
        case_path = _resolve_under(roots, Path(case_dir) / "case.json", "case.json")
        case = _read_json_bounded(case_path, limit=_MAX_CASE_JSON_BYTES, what="case.json")
        digest = str(case.get("design_hash") or digest)
    if not digest:
        return {"ok": False, "reason": "no design_hash"}
    candidates: list[dict] = []
    if runs_p.is_dir():
        for name in (case.get("leader_run"), case.get("run"), case.get("run_dir")):
            if not isinstance(name, str) or not name.strip():
                continue
            run_dir = (root_p / "runs" / name.strip()).resolve()
            if not any(run_dir.is_relative_to(r) for r in roots):
                continue
            for sub in ("verify/designs", "designs"):
                candidate = run_dir / sub / digest
                if (candidate / "response.npz").is_file():
                    candidates.append({"dir": candidate, "resolution": "case_run_record",
                                       "run": name.strip()})
    if not candidates:
        for run_dir in sorted(p for p in runs_p.iterdir() if p.is_dir()):
            for sub in ("designs", "verify/designs"):
                candidate = run_dir / sub / digest
                if (candidate / "response.npz").is_file():
                    candidates.append({"dir": candidate, "resolution": "bounded_scan",
                                       "run": run_dir.name})
    unique: dict[str, dict] = {}
    for entry in candidates:
        try:
            sha = _sha256_file(entry["dir"] / "response.npz")
        except OSError:
            continue
        unique.setdefault(sha, entry)
    if not unique:
        return {"ok": False, "reason": f"no standalone response for design {digest}",
                "design_hash": digest}
    pinned = [e for e in unique.values() if e["resolution"] == "case_run_record"]
    if len(unique) > 1 and not pinned:
        return {"ok": False, "reason": "ambiguous_component", "design_hash": digest,
                "candidates": [{"dir": _relative(e["dir"], roots), "run": e["run"],
                                "sha256": sha} for sha, e in unique.items()]}
    chosen = pinned[0] if pinned else next(iter(unique.values()))
    sha = _sha256_file(chosen["dir"] / "response.npz")
    design_hash_found, mesh_hash, status = _design_identity(chosen["dir"])
    return {"ok": True, "design_hash": design_hash_found or digest,
            "response_path": _relative(chosen["dir"] / "response.npz", roots),
            "file_sha256": sha, "resolution": chosen["resolution"], "run": chosen["run"],
            "mesh_digest": mesh_hash, "case_horn_mesh_sha256":
                (case.get("pose") or {}).get("horn_mesh_sha256") if case else None,
            "case_leader_run": case.get("leader_run"),
            "n_candidates": len(unique)}


def _horn_mesh_lineage(binding: Mapping[str, Any], horn: Mapping[str, Any],
                       case: Mapping[str, Any]) -> dict:
    """Disclose whether the preview horn mesh is the installed reference's mesh.

    The occurrence binding pins the **response file**, not the mesh that the installed solve
    used.  A standalone solve may come from a quarter/symmetry-reduced mesh at a different
    resolution than the full mesh embedded in the installed case, and the two mesh identities are
    recorded in different namespaces (a solver cache key digest vs a full-mesh sha256).  This
    helper states the finding; it does not claim installed mesh identity.
    """
    symmetry = horn.get("artifact", {}).get("symmetry") or {}
    standalone_quadrants = symmetry.get("quadrants")
    standalone_mesh = binding.get("mesh_digest")
    case_mesh = binding.get("case_horn_mesh_sha256")
    case_quadrants = case.get("quadrants")
    case_half = case.get("half")
    differences: list[str] = []
    comparable = bool(isinstance(standalone_mesh, str) and isinstance(case_mesh, str)
                      and len(standalone_mesh) == len(case_mesh)
                      and len(standalone_mesh) in (12, 64))
    if not comparable:
        differences.append(
            "mesh identities are recorded in different namespaces (standalone solver cache "
            f"digest {standalone_mesh!r} vs installed case mesh sha256 {case_mesh!r}); equality "
            "cannot be asserted")
    elif standalone_mesh != case_mesh:
        differences.append(
            f"standalone mesh digest {standalone_mesh!r} differs from the installed case mesh "
            f"sha256 {case_mesh!r}")
    if standalone_quadrants and case_quadrants and str(standalone_quadrants) != str(case_quadrants):
        differences.append(f"symmetry span differs: standalone quadrants {standalone_quadrants!r} "
                           f"vs installed case quadrants {case_quadrants!r}")
    if case_half is True and standalone_quadrants and str(standalone_quadrants) == "1234":
        differences.append("installed case is a half model while the standalone response is full")
    if standalone_quadrants in ("1", "12", "13", "14", "23", "24", "34"):
        differences.append(f"the standalone response is a symmetry-reduced (quadrants "
                           f"{standalone_quadrants!r}) mesh; the installed reference solves the "
                           "reduced mesh expanded to its full exterior")
    same_identity = bool(comparable and standalone_mesh == case_mesh)
    return {
        "standalone_mesh_digest": standalone_mesh,
        "standalone_quadrants": standalone_quadrants,
        "case_horn_mesh_sha256": case_mesh,
        "case_quadrants": case_quadrants,
        "case_half": case_half,
        "identity_comparable": comparable,
        "same_mesh_identity": same_identity,
        "disclosed_difference": differences,
        "claim": ("the preview horn is NOT the installed reference's mesh; directivity/phase "
                  "differences include a mesh-lineage/resolution difference"),
    }


def box_definition(box: str) -> dict[str, Any] | None:
    """The authoritative ``speaker_solve`` box definition plus its canonical cabinet mesh sha256.

    Read-only: the canonical cabinet mesh is looked up in the two-way library (never built here,
    so no mesher is involved).  This is the identity a *draft* (box without an installed case)
    must match: ``box_parameters`` from :data:`speaker_solve.BOXES` and the exact
    ``cabinet_mesh_sha256`` of ``<library>/cabinets/<box>/exterior.msh`` when present.
    """
    try:
        from hornlab_search.system import speaker_solve  # local import: heavy, solver-adjacent
    except Exception:                       # noqa: BLE001 - optional dependency surface
        return None
    params = speaker_solve.BOXES.get(box)
    if not isinstance(params, Mapping):
        return None
    mesh_path = Path(speaker_solve.LIBRARY) / "cabinets" / box / "exterior.msh"
    mesh_sha = _sha256_file(mesh_path) if mesh_path.is_file() else None
    return {"box": str(box),
            "box_parameters": _box_parameters(params),
            "cabinet_mesh_sha256": mesh_sha,
            "cabinet_mesh_path": str(mesh_path) if mesh_path.is_file() else None,
            "source": "system/speaker_solve.BOXES + two_way_library cabinet mesh"}


def _box_cabinet_identity(box: str, driver_id: str | None) -> tuple[dict | None, list[str]]:
    """Required cabinet identity for a draft (box without an installed case)."""
    definition = box_definition(box)
    if definition is None:
        return None, [f"box {box!r} is not in speaker_solve.BOXES; no authoritative definition"]
    params = definition["box_parameters"]
    identity = {
        "identity_id": None,
        "box": definition["box"],
        "box_parameters": params,
        "driver_id": None if driver_id is None else str(driver_id),
        "cabinet_mesh_sha256": definition["cabinet_mesh_sha256"],
        "cabinet_geometry_recipe": None,
        "source_tags": [THROAT_CHANNEL_TAG, CONE_CHANNEL_TAG, PORT_CHANNEL_TAG],
        "component_channel_tag": CONE_CHANNEL_TAG,
        "port_channel_tag": PORT_CHANNEL_TAG,
        "throat_channel_tag": THROAT_CHANNEL_TAG,
        "source_motion": CABINET_SOURCE_MOTION,
        "termination": CABINET_TERMINATION_PRESCRIBED,
        "grid_id": None, "n_frequencies": None, "frequency_grid_sha256": None,
        "observation": None, "frame_origin_policy": "unknown",
        "verified_by": "speaker_solve.BOXES+library_mesh",
        "drive": None,
        "physical_driver_parameters": None,
        "geometry_recipe_hint": {"box": definition["box"], "box_parameters": params,
                                 "cabinet_mesh_sha256": definition["cabinet_mesh_sha256"]},
    }
    return identity, []


def _required_cabinet_identity(*, case: Mapping[str, Any] | None, box: str | None,
                               driver_id: str | None) -> tuple[dict | None, str, list[str]]:
    """(required identity, source, problems) from a case and/or an explicit box/driver."""
    if case:
        identity = _case_cabinet_identity(case)
        problems: list[str] = []
        if box is not None and str(box) != str(identity.get("box") or ""):
            problems.append(f"explicit box {box!r} conflicts with the installed case box "
                            f"{identity.get('box')!r}")
        if driver_id is not None:
            case_driver = identity.get("driver_id")
            if case_driver is None:
                problems.append(
                    f"explicit driver_id {driver_id!r} conflicts with the installed case, which "
                    "declares no authoritative driver_id")
            elif str(driver_id) != str(case_driver):
                problems.append(f"explicit driver_id {driver_id!r} != installed case "
                                f"{case_driver!r}")
        return identity, "installed_case", problems
    if box is not None:
        identity, problems = _box_cabinet_identity(str(box), driver_id)
        return identity, "speaker_solve_box_definition", problems
    return None, "none", ["no case_dir/box given: the required cabinet identity is unknown"]
def _resolve_artifact_ref(roots: Sequence[Path], registry_dirs: Sequence[str], ref: str) -> Path:
    """Resolve an exact artifact reference: a manifest path under the roots or a component id."""
    candidate = Path(ref)
    if candidate.suffix.lower() == ".json" or candidate.is_file():
        path = _resolve_under(roots, candidate, "component manifest")
        if path.suffix.lower() != ".json":
            raise _refuse("REFUSED_MISSING_SOURCE",
                          f"artifact reference {ref!r} is not a manifest JSON file",
                          "pass the manifest path or the component id")
        return path
    matches: list[Path] = []
    for directory in registry_dirs:
        try:
            for path in sorted(Path(directory).glob("*.json")):
                manifest = _read_json_optional(path) or {}
                if manifest.get("component_id") == ref:
                    matches.append(path)
        except OSError:
            continue
    if not matches:
        raise _refuse("REFUSED_MISSING_SOURCE",
                      f"no component artifact declares component_id {ref!r}",
                      "pass the manifest path instead")
    if len(matches) > 1:
        raise _refuse("REFUSED_AMBIGUOUS_CABINET",
                      f"component_id {ref!r} is declared by {len(matches)} manifests",
                      "pass the exact manifest path")
    return matches[0]


def _cabinet_inventory(root_p: Path, runs_p: Path, *, case: Mapping[str, Any] | None,
                       include_prototypes: bool, box: str | None = None,
                       driver_id: str | None = None,
                       artifact_ref: str | None = None,
                       registry_limit: int = 64) -> tuple[dict, dict]:
    """Exact cabinet identity resolution against the verified artifact registry.

    The required identity comes from the installed case when one is given, otherwise from the
    authoritative ``speaker_solve`` box definition.  A candidate matches only when the hard
    identity agrees (box, exact ``box_parameters``, driver identity where authoritative, cabinet
    geometry lineage, source tags/channel, source motion, termination) **and** its field bytes
    verify.  Manifest-only availability is never field eligibility, a ``None`` driver is never a
    wildcard, and ambiguity/truncation refuses instead of picking the first row.
    """
    required, required_source, identity_problems = _required_cabinet_identity(
        case=case, box=box, driver_id=driver_id)
    registry = registry_manifests(root_p, runs_root=runs_p, limit=registry_limit,
                                  verify_fields=True)
    bl = discover_bl_results(root_p)
    cabinet: dict[str, Any] = {
        "role": "cabinet_woofer",
        "identity": {"required": _jsonable(required), "required_source": required_source,
                     "problems": identity_problems},
        "available": False,
        "usable_for_coherent_sum": False,
        "verification": None,
        "matched": None,
        "identity_findings": None,
        "candidates": [],
        "refused_candidates": [],
        "registry": registry,
        "box": None if required is None else required.get("box"),
        "driver_id": driver_id,
        "bl_results": {"scanned": bl["scanned"],
                       "independent_cabinet_fields": bl["independent"],
                       "assembled_not_independent": bl["assembled"]},
        "note": None,
    }

    matches: list[dict] = []
    refused: list[dict] = []

    def finish(problems: list[str], code: str = REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD,
               message: str | None = None) -> tuple[dict, dict]:
        if message is None:
            message = ("no verified independent complex cabinet/woofer field matches this case's "
                       "identity")
            if required is not None:
                message += (f" (box {required.get('box')!r}; the installed case drives "
                            "prescribed unit axial acceleration on tags "
                            f"{required.get('source_tags')})")
        refusal = {
            "code": code,
            "message": message + (("; " + "; ".join(problems)) if problems else ""),
            "remedy": ("build the matching cabinet-only component with "
                       "component_from_cabinet_fields/component_from_bl_headless from the same "
                       "box parameters and mesh/recipe, or keep the labelled ideal-piston "
                       "magnitude screen (no phase, no coherent sum)"),
        }
        identity_mismatches = [row for row in refused if row.get("reason") == "identity mismatch"]
        if identity_mismatches:
            # The frozen top-level code stays stable; the identity finding is explicit beside it.
            refusal["identity_code"] = "REFUSED_CABINET_IDENTITY"
            refusal["identity_mismatches"] = identity_mismatches[:10]
        cabinet["refusal"] = refusal
        bl_box = [r.get("box") for r in bl["independent"] if r.get("box")]
        if bl_box:
            cabinet["available_elsewhere"] = {
                "boxes": sorted(set(bl_box)),
                "note": ("cabinet-only Boundary Lab results exist, but for a different box "
                         "identity; they are listed as prototypes and are never substituted"),
            }
        return cabinet, _inventory_extra(root_p, bl, include_prototypes)

    if required is None or identity_problems:
        return finish(identity_problems)

    # ---- candidate rows: registry manifests (plus an exact reference when given)
    rows = list(registry["manifests"])
    if artifact_ref:
        try:
            ref_path = _resolve_artifact_ref(_approved_roots(root_p, runs_p),
                                             registry["registry_dirs"], artifact_ref)
        except AssemblyRefusal as exc:
            return finish([exc.message], exc.code)
        manifest = _read_json_bounded(ref_path, limit=_MAX_MANIFEST_BYTES,
                                      what="component manifest")
        rows = [_manifest_summary(ref_path, manifest, (root_p,), verify_field=True)]

    for row in rows:
        if not row.get("ok"):
            refused.append({"path": row.get("path"), "reason": "structural manifest problems",
                            "problems": row.get("structural_problems")})
            continue
        if str(row.get("role") or "") not in ("woofer", "cabinet_woofer"):
            refused.append({"path": row.get("path"), "reason": f"role {row.get('role')!r}"})
            continue
        if row.get("independent_cabinet_field") is not True:
            refused.append({"path": row.get("path"),
                            "reason": "independent_cabinet_field is not true"})
            continue
        problems, findings = _identity_differences(required, row.get("cabinet_identity"))
        if problems:
            refused.append({"path": row.get("path"), "reason": "identity mismatch",
                            "problems": problems})
            continue
        if not row.get("usable_for_coherent_sum", row.get("field_check") is None):
            check = row.get("field_check") or {}
            refused.append({"path": row.get("path"), "reason": "field bytes not verified",
                            "problems": [str(check.get("reason") or "field check failed")]})
            continue
        matches.append({**row, "identity_findings": findings})

    cabinet["refused_candidates"] = refused[:20]
    cabinet["candidates"] = matches
    if not matches:
        if registry.get("truncated"):
            return finish(
                [f"the registry scan is truncated ({registry.get('returned')} of "
                 f"{registry.get('total')} manifests); a matching artifact may be hidden"],
                code="REFUSED_REGISTRY_TRUNCATED",
                message="the artifact registry scan is incomplete, so cabinet identity cannot be "
                        "resolved")
        return finish([])
    if len(matches) > 1:
        cabinet["refusal"] = {
            "code": "REFUSED_AMBIGUOUS_CABINET",
            "message": (f"{len(matches)} verified cabinet artifacts match this case's identity; "
                        "an exact artifact reference is required"),
            "remedy": "pass artifact_ref=<manifest path or component_id>",
        }
        cabinet["ambiguous_candidates"] = [
            {"path": row.get("path"), "component_id": row.get("component_id"),
             "field_sha256": (row.get("field") or {}).get("sha256")} for row in matches]
        return cabinet, _inventory_extra(root_p, bl, include_prototypes)
    matched = matches[0]
    cabinet.update({
        "available": True,
        "usable_for_coherent_sum": bool(matched.get("usable_for_coherent_sum", True)),
        "verification": matched.get("verification"),
        "matched": matched,
        "identity_findings": matched.get("identity_findings"),
        "note": ("identity and field bytes verified; load_component_artifact re-verifies the "
                 "loaded field"),
    })
    return cabinet, _inventory_extra(root_p, bl, include_prototypes)


def _inventory_extra(root_p: Path, bl: Mapping[str, Any], include_prototypes: bool) -> dict:
    """Piston fallback and prototype listing shared by every cabinet-inventory exit."""
    piston = {
        "id": "ideal_piston_magnitude_screen_v1",
        "available": True,
        "fidelity": "SCREEN_MAGNITUDE",
        "phase": "unavailable",
        "usable_for_coherent_sum": False,
        "provider_module": "hornlab_search.system.piston",
        "existing_summary_module": "hornlab_search.system.quick_two_way",
        "note": ("ideal rigid piston in an infinite baffle: a labelled low-fidelity magnitude "
                 "screen; no phase, no coherent sum, no cone breakup, no cabinet"),
    }
    prototypes: list[dict] = []
    for row in bl["independent"]:
        prototypes.append({
            "path": row.get("path"), "kind": "boundary_lab_isolated_cabinet",
            "box": row.get("box"), "excitations": row.get("excitations"),
            "band_hz": row.get("band_hz"), "n_freqs": row.get("n_freqs"),
            "independent_cabinet_field": True,
            "prototype": True,
            "usable_as_independent_cabinet_field": True,
            "import": "component_from_bl_headless(<path>)",
            "reason": ("cabinet-only Boundary Lab result: usable as a prototype component for "
                       "its own box, not a drop-in for another box identity"),
        })
    if include_prototypes:
        for directory in (root_p / "third_party", root_p / "reference",
                          root_p / "system_runs"):
            if not directory.is_dir():
                continue
            try:
                paths = sorted(p for p in directory.glob("*")
                               if p.is_file() and p.suffix.lower() in
                               (".blabsp", ".blabdeploy", ".blab"))
            except OSError:
                continue
            for path in paths[:16]:
                prototypes.append({
                    "path": _relative(path, (root_p,)), "bytes": int(path.stat().st_size),
                    "kind": path.suffix.lower(),
                    "usable_as_independent_cabinet_field": False,
                    "reason": ("a Boundary Lab speaker package is a whole-speaker export "
                               "(all excitations of one solved assembly); it is not an isolated "
                               "cabinet/woofer field, is not the 10in_28L cabinet, and this "
                               "module does not import it"),
                })
    return {"piston_fallback": piston, "prototypes": prototypes}


def inventory_components(*, root: Any = ".", design_hash: str | None = None,
                         case_dir: Any = None, runs_root: Any = None,
                         include_prototypes: bool = False, box: str | None = None,
                         driver_id: str | None = None, artifact_ref: str | None = None,
                         registry_limit: int = 64) -> dict[str, Any]:
    """Metadata-only inventory of usable components (bounded; no pressure array is read).

    Bounded reads only: the selected design's small ``meta`` member, the small JSON manifests, and
    (for the cabinet registry) a bounded field-NPZ size/sha256 verification.  ``solver_called`` is
    always ``False``.

    Cabinet identity: with ``case_dir`` the required identity comes from the installed case; with
    only ``box`` it comes from the authoritative ``speaker_solve.BOXES`` definition plus the
    canonical library cabinet mesh (so a draft can be resolved before an installed case exists).
    ``driver_id``/``box`` are applied explicitly and must not conflict with a case.  ``artifact_ref``
    selects one exact manifest (path or ``component_id``); without it, ambiguity or a truncated
    registry scan is refused rather than resolved by taking the first row.
    """
    started = time.perf_counter()
    root_p = Path(root).resolve()
    runs_p = Path(runs_root).resolve() if runs_root is not None else HA.default_runs_root().resolve()
    roots = _approved_roots(root_p, runs_p)
    case: dict = {}
    notes: list[str] = []
    if case_dir is not None:
        case_path = _resolve_under(roots, Path(case_dir) / "case.json", "case.json")
        case = _read_json_bounded(case_path, limit=_MAX_CASE_JSON_BYTES, what="case.json")
        fields_present = (Path(case_dir) / "fields.npz").is_file()
        notes.append(
            "the installed case's woofer channel is a horn-present excitation, not an "
            "independent cabinet field" if fields_present else
            "the installed case has no fields.npz")
        if design_hash and case.get("design_hash") and design_hash != case.get("design_hash"):
            notes.append(f"explicit design_hash {design_hash} differs from the case's "
                         f"{case.get('design_hash')}")
    else:
        if design_hash is None:
            notes.append("no case_dir/box given: cabinet identity cannot be resolved")
        elif box is None:
            notes.append("no box given with a design-only inventory: cabinet identity cannot be "
                         "resolved (an unbound registry row is never reported as available)")
    horn = _horn_inventory(root_p, runs_p, roots, case_dir=case_dir, design_hash=design_hash)
    binding = _horn_binding(root_p, runs_p, roots, case_dir=case_dir, design_hash=design_hash)
    horn["binding"] = binding
    if binding.get("ok") and binding.get("design_hash") != horn.get("design_hash"):
        horn["usable_for_coherent_sum"] = False
        horn["refusal"] = {
            "code": "REFUSED_AMBIGUOUS_COMPONENT",
            "message": (f"the bound response is for design {binding.get('design_hash')}, not "
                        f"{horn.get('design_hash')}"),
            "remedy": "pass the case_dir so the case's own run record pins the response",
        }
    if binding.get("reason") == "ambiguous_component":
        horn["usable_for_coherent_sum"] = False
        horn["ambiguous_candidates"] = binding.get("candidates")
    cabinet, extra = _cabinet_inventory(root_p, runs_p, case=case or None,
                                        include_prototypes=include_prototypes,
                                        box=box, driver_id=driver_id,
                                        artifact_ref=artifact_ref,
                                        registry_limit=registry_limit)
    components = [horn, cabinet]
    ok = bool(horn.get("available")) and bool(cabinet.get("available"))
    if not horn.get("available"):
        notes.append("no standalone horn response resolved; supply design_hash/case_dir")
    if binding.get("reason") == "ambiguous_component":
        notes.append("several differing standalone responses exist for this design hash and no "
                     "case run record pins one: a preview is refused rather than substituted")
    if not cabinet.get("available"):
        notes.append("no verified independent complex cabinet field matches this identity: a "
                     "coherent two-component preview is refused until one exists (the piston "
                     "screen stays available)")
        if cabinet.get("available_elsewhere"):
            notes.append("cabinet-only Boundary Lab results exist for other box identities "
                         f"{cabinet['available_elsewhere']['boxes']}; they are prototypes, not "
                         "substitutes")
        if cabinet.get("registry", {}).get("truncated"):
            notes.append(f"the artifact registry scan was truncated "
                         f"({cabinet['registry'].get('returned')} of "
                         f"{cabinet['registry'].get('total')} manifests)")
    notes.append("inventory verifies field bytes for cabinet candidates; load_component_artifact "
                 "re-verifies the selected field")
    return {
        "ok": ok,
        "schema": "hornfab-component-inventory-v1",
        "policy_id": ASSEMBLY_PREVIEW_POLICY_ID,
        "root": str(root_p), "runs_root": str(runs_p),
        "components": components,
        "cabinet": cabinet,
        "horn": horn,
        "piston_fallback": extra["piston_fallback"],
        "prototypes": extra["prototypes"],
        "notes": notes,
        "solver_called": False,
        "timing_ms": {"total": round((time.perf_counter() - started) * 1e3, 3)},
    }


# --------------------------------------------------------------------------- poses


def _rodrigues(vector: np.ndarray) -> np.ndarray:
    theta = float(np.linalg.norm(vector))
    if theta <= 1e-15:
        return np.eye(3)
    axis = vector / theta
    kx = np.array([[0.0, -axis[2], axis[1]], [axis[2], 0.0, -axis[0]],
                   [-axis[1], axis[0], 0.0]])
    return np.eye(3) + math.sin(theta) * kx + (1.0 - math.cos(theta)) * (kx @ kx)


def _normalise_pose(raw: Any, role: str) -> tuple[np.ndarray, np.ndarray, dict, str]:
    """(translation_m, rotation_matrix, record, digest) with a proper right-handed check."""
    if raw is None:
        raw = {}
    if not isinstance(raw, Mapping):
        raise _refuse("REFUSED_POSE", f"pose for role {role!r} must be an object",
                      "pass {translation_m, rotation_matrix|rotation_vector}")
    unknown = set(raw) - {"translation_m", "rotation_matrix", "rotation_vector"}
    if unknown:
        raise _refuse("REFUSED_POSE", f"pose for {role!r} has unknown keys {sorted(unknown)}",
                      "use translation_m and rotation_matrix (or rotation_vector)")
    try:
        translation = np.asarray(raw.get("translation_m", (0.0, 0.0, 0.0)), dtype=float)
    except (TypeError, ValueError):
        raise _refuse("REFUSED_POSE", f"translation_m for {role!r} is not numeric",
                      "pass [x, y, z] in metres") from None
    if translation.shape != (3,):
        raise _refuse("REFUSED_POSE", f"translation_m for {role!r} must be 3 numbers",
                      "pass [x, y, z] in metres")
    if not np.all(np.isfinite(translation)):
        raise _refuse("REFUSED_POSE", f"translation_m for {role!r} is not finite",
                      "pass finite metres")
    has_matrix = raw.get("rotation_matrix") is not None
    has_vector = raw.get("rotation_vector") is not None
    if has_matrix and has_vector:
        raise _refuse("REFUSED_POSE", f"pose for {role!r} declares two rotations",
                      "pass rotation_matrix OR rotation_vector")
    if has_matrix:
        try:
            rotation = np.asarray(raw["rotation_matrix"], dtype=float)
        except (TypeError, ValueError):
            raise _refuse("REFUSED_POSE", f"rotation_matrix for {role!r} is not numeric",
                          "pass a proper rotation matrix") from None
        if rotation.shape != (3, 3):
            raise _refuse("REFUSED_POSE", f"rotation_matrix for {role!r} must be 3x3",
                          "pass a proper rotation matrix")
        if not np.all(np.isfinite(rotation)):
            raise _refuse("REFUSED_POSE", f"rotation_matrix for {role!r} is not finite",
                          "pass a finite rotation matrix")
    elif has_vector:
        try:
            vector = np.asarray(raw["rotation_vector"], dtype=float)
        except (TypeError, ValueError):
            raise _refuse("REFUSED_POSE", f"rotation_vector for {role!r} is not numeric",
                          "pass an axis-angle vector in radians") from None
        if vector.shape != (3,) or not np.all(np.isfinite(vector)):
            raise _refuse("REFUSED_POSE", f"rotation_vector for {role!r} must be 3 finite numbers",
                          "pass an axis-angle vector in radians")
        rotation = _rodrigues(vector)
    else:
        rotation = np.eye(3)
    identity = np.eye(3)
    ortho = float(np.max(np.abs(rotation.T @ rotation - identity)))
    det = float(np.linalg.det(rotation))
    if ortho > 1e-9 or abs(det - 1.0) > 1e-9:
        raise _refuse("REFUSED_POSE",
                      f"rotation_matrix for {role!r} is not a proper right-handed rotation "
                      f"(orthonormality {ortho:.3e}, det {det:.9f})",
                      "pass an orthonormal matrix with det +1 (a reflection or scale is refused)")
    record = {"translation_m": [float(v) for v in translation],
              "rotation_matrix": [[float(v) for v in row] for row in rotation]}
    digest = contracts.domain_sha16("system.component_pose_v1", {"role": role, **record})
    return translation, rotation, record, digest


# --------------------------------------------------------------------------- observation grid


def _normalise_observation(observation: Any, components: Mapping[str, Mapping[str, Any]]) -> dict:
    """Return the common observation grid (directions, optional H/V parts, optional points).

    Accepted forms: ``None`` (the horn component's own grid), a mapping with ``dirs_xyz`` plus the
    optional ``h_angles_deg``/``v_angles_deg``/``balloon_dirs``/``balloon_layout``/``points_xyz``/
    ``radii_m``/``freqs_hz``, or a bare ``(n, 3)`` direction array.  H/V cut angles outside
    ``-90..90`` (for example a Boundary Lab ``-180..180`` polar plane) are accepted.
    """
    if observation is None:
        source_role = "horn" if "horn" in components else next(iter(components))
        component = components[source_role]
        parts = {
            "source": f"{source_role}_component",
            "dirs_xyz": np.asarray(component["dirs_xyz"], dtype=float),
            "h_angles_deg": (None if component.get("h_angles_deg") is None
                             else np.asarray(component["h_angles_deg"], dtype=float)),
            "v_angles_deg": (None if component.get("v_angles_deg") is None
                             else np.asarray(component["v_angles_deg"], dtype=float)),
            "balloon_dirs": (None if component.get("balloon_dirs") is None
                             else np.asarray(component["balloon_dirs"], dtype=float)),
            "balloon_layout": component.get("balloon_layout"),
            "h_n": int(component["h_n"]), "v_n": int(component["v_n"]),
            "balloon_n": int(component["balloon_n"]),
            "points_xyz": None, "radii_m": None, "freqs_hz": None,
        }
    elif isinstance(observation, Mapping):
        unknown = set(observation) - {"dirs_xyz", "h_angles_deg", "v_angles_deg", "balloon_dirs",
                                      "balloon_layout", "h_n", "v_n", "balloon_n", "freqs_hz",
                                      "source", "points_xyz", "radii_m"}
        if unknown:
            raise _refuse("REFUSED_MALFORMED_FIELD",
                          f"observation has unknown keys {sorted(unknown)}",
                          "use dirs_xyz plus the optional H/V/balloon parts, points_xyz, "
                          "radii_m and freqs_hz")
        if "dirs_xyz" not in observation:
            raise _refuse("REFUSED_MALFORMED_FIELD", "observation needs dirs_xyz",
                          "pass the common observation directions")
        parts = {
            "source": str(observation.get("source") or "caller"),
            "dirs_xyz": np.asarray(observation["dirs_xyz"], dtype=float),
            "h_angles_deg": (None if observation.get("h_angles_deg") is None
                             else np.asarray(observation["h_angles_deg"], dtype=float)),
            "v_angles_deg": (None if observation.get("v_angles_deg") is None
                             else np.asarray(observation["v_angles_deg"], dtype=float)),
            "balloon_dirs": (None if observation.get("balloon_dirs") is None
                             else np.asarray(observation["balloon_dirs"], dtype=float)),
            "balloon_layout": observation.get("balloon_layout"),
            "h_n": observation.get("h_n"), "v_n": observation.get("v_n"),
            "balloon_n": observation.get("balloon_n"),
            "points_xyz": observation.get("points_xyz"),
            "radii_m": observation.get("radii_m"),
            "freqs_hz": observation.get("freqs_hz"),
        }
    else:
        parts = {"source": "caller_dirs", "dirs_xyz": np.asarray(observation, dtype=float),
                 "h_angles_deg": None, "v_angles_deg": None, "balloon_dirs": None,
                 "balloon_layout": None, "h_n": None, "v_n": None, "balloon_n": None,
                 "points_xyz": None, "radii_m": None, "freqs_hz": None}

    dirs = _unit(parts["dirs_xyz"], "observation dirs_xyz")
    if dirs.shape[0] > MAX_OBSERVATION_DIRECTIONS:
        raise _refuse("REFUSED_RANGE",
                      f"{dirs.shape[0]} observation directions exceed the supported maximum "
                      f"{MAX_OBSERVATION_DIRECTIONS}",
                      "request a coarser angular grid")
    if parts["h_angles_deg"] is not None or parts["v_angles_deg"] is not None:
        if parts["h_angles_deg"] is None or parts["v_angles_deg"] is None:
            raise _refuse("REFUSED_MALFORMED_FIELD",
                          "observation needs both h_angles_deg and v_angles_deg",
                          "pass both cut grids or neither")
        h_ang = _check_angles(parts["h_angles_deg"], "observation h_angles_deg")
        v_ang = _check_angles(parts["v_angles_deg"], "observation v_angles_deg")
        h_n, v_n = int(h_ang.size), int(v_ang.size)
        cut = np.vstack([np.column_stack([np.sin(np.radians(h_ang)), np.zeros_like(h_ang),
                                         np.cos(np.radians(h_ang))]),
                         np.column_stack([np.zeros_like(v_ang), np.sin(np.radians(v_ang)),
                                          np.cos(np.radians(v_ang))])])
        if dirs.shape[0] < h_n + v_n or float(np.max(np.abs(cut - dirs[: h_n + v_n]))) > 1e-9:
            raise _refuse("REFUSED_MALFORMED_FIELD",
                          "observation cut angles do not reproduce dirs_xyz",
                          "pass matching directions and angles")
        balloon = dirs[h_n + v_n:]
        if parts["balloon_dirs"] is not None:
            given = _unit(parts["balloon_dirs"], "observation balloon_dirs")
            if given.shape != balloon.shape or float(np.max(np.abs(given - balloon))) > 1e-12:
                raise _refuse("REFUSED_MALFORMED_FIELD",
                              "observation balloon_dirs disagree with dirs_xyz",
                              "pass matching directions")
        balloon_n = int(balloon.shape[0])
    else:
        h_ang = v_ang = None
        balloon = None
        h_n = v_n = 0
        balloon_n = int(dirs.shape[0])

    points = None
    if parts["points_xyz"] is not None:
        points = np.asarray(parts["points_xyz"], dtype=float)
        if points.shape != (dirs.shape[0], 3) or not np.all(np.isfinite(points)):
            raise _refuse("REFUSED_MALFORMED_FIELD",
                          "observation points_xyz must be (n, 3) finite metres",
                          "pass one receiver point per direction")
    radii = None
    if parts["radii_m"] is not None:
        radii = np.asarray(parts["radii_m"], dtype=float).reshape(-1)
        if radii.size != dirs.shape[0] or not np.all(np.isfinite(radii)) \
                or np.any(radii <= 0.0):
            raise _refuse("REFUSED_MALFORMED_FIELD",
                          "observation radii_m must be one finite radius > 0 per direction",
                          "pass one radius per direction or omit it")
    digest = contracts.domain_sha16("system.component_observation_v1", {
        "dirs_sha256": _sha_array(dirs), "n_dirs": int(dirs.shape[0]),
        "h_n": int(h_n), "v_n": int(v_n), "balloon_n": int(balloon_n),
        "h_angles_sha256": None if h_ang is None else _sha_array(h_ang),
        "v_angles_sha256": None if v_ang is None else _sha_array(v_ang),
        "balloon_layout": parts["balloon_layout"],
        "points_sha256": None if points is None else _sha_array(points),
        "radii_sha256": None if radii is None else _sha_array(radii),
    })
    return {
        "source": parts["source"], "dirs_xyz": dirs, "h_angles_deg": h_ang,
        "v_angles_deg": v_ang, "balloon_dirs": balloon,
        "balloon_layout": parts["balloon_layout"],
        "h_n": int(h_n), "v_n": int(v_n), "balloon_n": int(balloon_n),
        "n_dirs": int(dirs.shape[0]), "digest": digest,
        "freqs_hz": parts["freqs_hz"], "points_xyz": points, "radii_m": radii,
    }


# --------------------------------------------------------------------------- frequency plan


def _frequency_plan(components: Mapping[str, Mapping[str, Any]], requested: Any,
                    allow_interpolation: bool,
                    max_gap_oct: float = MAX_INTERPOLATION_GAP_OCT) -> dict:
    """Native intersection, or delay-compensated interpolation at bounded exact brackets.

    Interpolation never *qualifies* native support: ``all_native`` stays false for any
    interpolated frequency, and a bracket wider than ``max_gap_oct`` is refused rather than
    bridged.  Per-role native masks and bracket data are preserved in the plan.
    """
    grids = {role: np.asarray(comp["freqs_hz"], dtype=float) for role, comp in components.items()}
    roles = sorted(grids)
    common = grids[roles[0]]
    for role in roles[1:]:
        common = np.intersect1d(common, grids[role], assume_unique=True)
    lo = max(float(grids[role][0]) for role in roles)
    hi = min(float(grids[role][-1]) for role in roles)
    if lo > hi:
        raise _refuse("REFUSED_FREQUENCY_BAND",
                      f"the components share no frequency band (common [{lo:g}, {hi:g}] Hz)",
                      "combine components solved over an overlapping band")
    if not (math.isfinite(float(max_gap_oct)) and float(max_gap_oct) > 0.0):
        raise _refuse("REFUSED_RANGE", "max_interpolation_gap_oct must be finite and > 0",
                      "pass a positive bracket limit in octaves")
    if requested is not None:
        freqs = np.asarray(requested, dtype=float).reshape(-1)
        if freqs.size < 1 or not np.all(np.isfinite(freqs)) or np.any(freqs <= 0.0):
            raise _refuse("REFUSED_FREQUENCY_GRID", "requested frequencies must be finite and > 0",
                          "pass a sorted positive frequency list")
        if np.any(np.diff(freqs) <= 0.0):
            raise _refuse("REFUSED_FREQUENCY_GRID", "requested frequencies must be ascending",
                          "sort the requested frequencies")
        mode_requested = True
    elif common.size >= 2:
        freqs = common
        mode_requested = False
    else:
        if not allow_interpolation:
            raise _refuse("REFUSED_FREQUENCY_GRID",
                          f"only {common.size} common native frequency sample(s); a coherent "
                          "native comparison needs at least 2",
                          "enable frequency interpolation or use components with a shared grid")
        finest = max(roles, key=lambda role: (grids[role].size, role))
        freqs = grids[finest][(grids[finest] >= lo) & (grids[finest] <= hi)]
        mode_requested = True
    if freqs.size < 1:
        raise _refuse("REFUSED_FREQUENCY_GRID", "need at least one evaluation frequency",
                      "pass a wider band request")
    if freqs.size > MAX_EVALUATION_FREQUENCIES:
        raise _refuse("REFUSED_RANGE",
                      f"{freqs.size} evaluation frequencies exceed the supported maximum "
                      f"{MAX_EVALUATION_FREQUENCIES}",
                      "request a coarser frequency list")
    out_lo, out_hi = float(freqs[0]), float(freqs[-1])
    if out_lo < lo - 1e-9 * max(1.0, abs(lo)) or out_hi > hi + 1e-9 * max(1.0, abs(hi)):
        raise _refuse("REFUSED_FREQUENCY_BAND",
                      f"requested band [{out_lo:g}, {out_hi:g}] Hz is outside the common support "
                      f"[{lo:g}, {hi:g}] Hz",
                      "narrow the request or provide components with the needed band")
    per_role: dict[str, dict] = {}
    all_native = True
    max_bracket_oct = 0.0
    for role in roles:
        grid = grids[role]
        indices = np.searchsorted(grid, freqs, side="left")
        native = np.zeros(freqs.size, dtype=bool)
        lo_idx = np.zeros(freqs.size, dtype=int)
        hi_idx = np.zeros(freqs.size, dtype=int)
        widths = np.zeros(freqs.size, dtype=float)
        for j, f in enumerate(freqs):
            pos = int(indices[j])
            if pos < grid.size and abs(grid[pos] - f) <= 1e-9 * max(1.0, abs(f)):
                native[j] = True
                lo_idx[j] = hi_idx[j] = pos
                continue
            left = pos - 1
            right = pos
            if left < 0 or right >= grid.size:
                raise _refuse("REFUSED_FREQUENCY_BAND",
                              f"{role}: {f:g} Hz is outside its native band "
                              f"[{grid[0]:g}, {grid[-1]:g}] Hz",
                              "narrow the request to the intersection of the native bands")
            lo_idx[j] = left
            hi_idx[j] = right
            widths[j] = math.log2(float(grid[right]) / float(grid[left]))
        if not np.all(native):
            role_max = float(np.max(widths[~native]))
            max_bracket_oct = max(max_bracket_oct, role_max)
            if not allow_interpolation:
                raise _refuse("REFUSED_FREQUENCY_GRID",
                              f"{role}: {int(np.count_nonzero(~native))} requested frequencies "
                              "are not native samples and interpolation is disabled",
                              "request native frequencies or enable interpolation")
            if role_max > float(max_gap_oct) + 1e-12:
                raise _refuse("REFUSED_FREQUENCY_GAP",
                              f"{role}: interpolation bracket {role_max:.3f} oct is wider than "
                              f"the allowed {float(max_gap_oct):.3f} oct; the native samples are "
                              "too sparse to bridge",
                              "request native frequencies, a denser component grid, or raise "
                              "max_interpolation_gap_oct explicitly")
        all_native = all_native and bool(np.all(native))
        per_role[role] = {"native": native, "lo_index": lo_idx, "hi_index": hi_idx,
                          "bracket_oct": widths,
                          "max_bracket_oct": float(np.max(widths)) if widths.size else 0.0,
                          "n_interpolated": int(np.count_nonzero(~native))}
    mode = "native_intersection" if (all_native and not mode_requested) else \
        (FREQUENCY_INTERPOLATION_ID if not all_native else "native_intersection")
    return {
        "freqs_hz": freqs, "mode": mode,
        "interpolation_id": None if mode == "native_intersection" else FREQUENCY_INTERPOLATION_ID,
        "continuous_certified": False,
        "requested": bool(mode_requested),
        "native_intersection_count": int(common.size),
        "common_band_hz": [lo, hi],
        "evaluated_band_hz": [out_lo, out_hi],
        "per_role": per_role,
        "all_native": bool(all_native),
        "native_support_qualified": bool(all_native),
        "max_interpolation_gap_oct": float(max_gap_oct),
        "max_bracket_oct": float(max_bracket_oct),
        "allow_frequency_interpolation": bool(allow_interpolation),
    }


def _summary_frequency_plan(plan: Mapping[str, Any]) -> dict:
    return {"mode": plan["mode"], "interpolation_id": plan["interpolation_id"],
            "continuous_certified": plan["continuous_certified"],
            "requested": plan["requested"],
            "n_frequencies": int(np.asarray(plan["freqs_hz"]).size),
            "native_intersection_count": plan["native_intersection_count"],
            "all_native": plan["all_native"],
            "native_support_qualified": plan.get("native_support_qualified",
                                                 plan["all_native"]),
            "max_bracket_oct": plan.get("max_bracket_oct"),
            "max_interpolation_gap_oct": plan.get("max_interpolation_gap_oct"),
            "per_role_native": {role: [bool(v) for v in data["native"]]
                                for role, data in plan["per_role"].items()},
            "per_role_bracket_oct": {role: [round(float(v), 6) for v in data["bracket_oct"]]
                                     for role, data in plan["per_role"].items()},
            "per_role_n_interpolated": {role: int(data["n_interpolated"])
                                        for role, data in plan["per_role"].items()},
            "common_band_hz": [float(v) for v in plan["common_band_hz"]],
            "evaluated_band_hz": [float(v) for v in plan["evaluated_band_hz"]],
            "allow_frequency_interpolation": plan["allow_frequency_interpolation"],
            "per_role_non_native": {role: int(np.count_nonzero(~data["native"]))
                                    for role, data in plan["per_role"].items()}}


# --------------------------------------------------------------------------- nearest direction


def _nearest_direction(stored: np.ndarray, local: np.ndarray,
                       chunk: int = 256) -> tuple[np.ndarray, np.ndarray]:
    """Nearest stored direction by dot product (first index wins ties) + angular error [deg]."""
    n = int(local.shape[0])
    index = np.empty(n, dtype=np.int64)
    error = np.empty(n, dtype=float)
    for start in range(0, n, chunk):
        stop = min(start + chunk, n)
        dots = local[start:stop] @ stored.T
        best = np.argmax(dots, axis=1)
        index[start:stop] = best
        cos = np.clip(dots[np.arange(stop - start), best], -1.0, 1.0)
        error[start:stop] = np.degrees(np.arccos(cos))
    return index, error


# --------------------------------------------------------------------------- scene fields


def _native_resolution_deg(component: Mapping[str, Any]) -> float:
    """Worst declared nearest-sample spacing of a component's stored directions [deg].

    Uses the declared H/V cut steps and the theta-major balloon grid (theta step and the equator
    phi step).  When neither is available it estimates from a sample of the stored directions.
    """
    steps: list[float] = []
    for key in ("h_angles_deg", "v_angles_deg"):
        angles = component.get(key)
        if angles is not None and len(angles) > 1:
            steps.append(float(np.max(np.diff(np.asarray(angles, dtype=float)))))
    balloon = component.get("balloon_dirs")
    if balloon is not None and len(balloon) > 3:
        directions = np.asarray(balloon, dtype=float)
        theta = np.unique(np.round(np.arccos(np.clip(directions[:, 2], -1.0, 1.0)), 9))
        if theta.size > 1:
            steps.append(float(np.degrees(np.max(np.diff(theta)))))
            n_phi = int(round(directions.shape[0] / theta.size))
            if n_phi > 1:
                steps.append(360.0 / n_phi)
    if not steps:
        stored = np.asarray(component["dirs_xyz"], dtype=float)
        sample = stored[: min(64, stored.shape[0])]
        if sample.shape[0] > 1:
            dots = sample @ stored.T
            for row in range(dots.shape[0]):
                dots[row, row] = -1.0
            best = np.max(dots, axis=1)
            spacing = np.degrees(np.arccos(np.clip(best, -1.0, 1.0)))
            spacing = spacing[np.isfinite(spacing) & (spacing > 0.0)]
            if spacing.size:
                steps.append(float(np.max(spacing)))
    return float(max(steps)) if steps else 180.0


def _angular_limit_deg(native_resolution_deg: float) -> float:
    return float(min(ANGULAR_LIMIT_MAX_DEG,
                     max(ANGULAR_LIMIT_MIN_DEG, 1.5 * float(native_resolution_deg))))


def _angular_error_by_topology(errors: np.ndarray, observation: Mapping[str, Any]) -> dict:
    """Nearest-direction error split by grid topology (coverage heuristic, not an accuracy bound)."""
    h_n = int(observation.get("h_n") or 0)
    v_n = int(observation.get("v_n") or 0)
    dirs = np.asarray(observation.get("dirs_xyz"), dtype=float)
    groups: dict[str, np.ndarray] = {}
    if h_n:
        groups["h_cut"] = errors[:h_n]
    if v_n:
        groups["v_cut"] = errors[h_n:h_n + v_n]
    if not h_n and not v_n:
        groups["directions"] = errors
    if errors.size > h_n + v_n:
        groups["balloon"] = errors[h_n + v_n:]
        oblique = dirs[h_n + v_n:]
        if oblique.size:
            mask = (np.abs(oblique[:, 0]) > 1e-9) & (np.abs(oblique[:, 1]) > 1e-9)
            if mask.any():
                groups["oblique"] = groups["balloon"][mask]
    out: dict[str, Any] = {}
    for name, values in groups.items():
        if not values.size:
            continue
        out[name] = {"n": int(values.size), "max_deg": float(np.max(values)),
                     "mean_deg": float(np.mean(values)),
                     "p90_deg": float(np.percentile(values, 90))}
    out["note"] = ("angular nearest-neighbour error is a sampling-coverage heuristic, not an "
                   "accuracy bound")
    return out


def _role_field(component: Mapping[str, Any], *, role: str, plan: Mapping[str, Any],
                observation: Mapping[str, Any], pose: Mapping[str, Any],
                frame_origin: np.ndarray, radius: float) -> tuple[np.ndarray, dict]:
    """One component's common-frame field (nf, n_dirs) and its sampling/support record.

    Exact per-receiver propagation from the component origin
    ``O_i = translation + R origin_xyz``, see the module docstring.
    """
    translation, rotation = pose["translation"], pose["rotation"]
    origin_local = np.asarray(component.get("origin_xyz_m") or (0.0, 0.0, 0.0), dtype=float)
    global_origin = translation + rotation @ origin_local
    dirs = np.asarray(observation["dirs_xyz"], dtype=float)
    if observation.get("points_xyz") is not None:
        points = np.asarray(observation["points_xyz"], dtype=float)
    else:
        points = np.asarray(frame_origin, dtype=float)[None, :] + float(radius) * dirs
    offset = points - global_origin[None, :]
    distance = np.linalg.norm(offset, axis=1)
    if np.any(distance <= 0.0) or not np.all(np.isfinite(distance)):
        raise _refuse("REFUSED_POSE",
                      f"{role}: an observation receiver coincides with (or is invalid for) the "
                      "component origin",
                      "move the component origin away from the observation sphere")
    local = (offset / distance[:, None]) @ rotation      # rows are R^T u
    stored = np.asarray(component["dirs_xyz"], dtype=float)
    index, angular_error = _nearest_direction(stored, local)
    pressure = np.asarray(component["pressure_pa"], dtype=np.complex128)
    radii = component.get("radii_m")
    stored_radius = (np.asarray(radii, dtype=float)[index] if radii is not None
                     else np.full(distance.shape, float(component["distance_m"])))
    # Validated distance domain: the stored angular pattern is a reference-radius pattern; a
    # receiver much closer than that radius is a near-field request this model does not support.
    nearest_radius = float(np.min(stored_radius)) if stored_radius.size else \
        float(component["distance_m"])
    if nearest_radius > 0.0 and float(np.min(distance)) < NEAR_FIELD_RATIO * nearest_radius:
        raise _refuse(
            "REFUSED_NEAR_FIELD",
            f"{role}: a receiver is {float(np.min(distance)):.4g} m from the component origin, "
            f"below {NEAR_FIELD_RATIO:g} x the stored reference radius {nearest_radius:.4g} m; the "
            f"{PROPAGATION_MODEL_ID} propagation is not validated there",
            "request receivers at or beyond the validated distance domain, or solve a field at "
            "that radius")
    exact = np.abs(distance - stored_radius) <= 1e-9 * np.maximum(1.0, stored_radius)
    scale = np.where(exact, 1.0, stored_radius / distance)
    freqs = np.asarray(plan["freqs_hz"], dtype=float)
    k = 2.0 * math.pi * freqs / SPEED_OF_SOUND_MPS
    r_ref = float(component["distance_m"])
    role_plan = plan["per_role"][role]
    out = np.empty((freqs.size, dirs.shape[0]), dtype=np.complex128)
    interp = None
    if plan["interpolation_id"] is not None and not bool(np.all(role_plan["native"])):
        interp = {"delay_s": r_ref / SPEED_OF_SOUND_MPS,
                  "speed_of_sound_mps": SPEED_OF_SOUND_MPS,
                  "delay_radius": "scalar distance_m",
                  "propagation_radius": ("per_direction" if radii is not None else "scalar")}
    for j, f in enumerate(freqs):
        if plan["interpolation_id"] is None or bool(role_plan["native"][j]):
            reference = pressure[int(role_plan["lo_index"][j])][index]
        else:
            lo_i = int(role_plan["lo_index"][j])
            hi_i = int(role_plan["hi_index"][j])
            grid = np.asarray(component["freqs_hz"], dtype=float)
            f_lo, f_hi = float(grid[lo_i]), float(grid[hi_i])
            mix = (f - f_lo) / (f_hi - f_lo)
            # Delay-compensate with the *selected* stored radius of each direction (never a
            # scalar stand-in when the field has per-direction radii).
            a = 2j * math.pi * (stored_radius / SPEED_OF_SOUND_MPS) * (f_lo - f)
            b = 2j * math.pi * (stored_radius / SPEED_OF_SOUND_MPS) * (f_hi - f)
            reference = ((1.0 - mix) * pressure[lo_i][index] * np.exp(a)
                         + mix * pressure[hi_i][index] * np.exp(b))
        phase = np.where(exact, 0.0, -float(k[j]) * (distance - stored_radius))
        out[j] = reference * scale * np.exp(1j * phase)

    native = _native_resolution_deg(component)
    limit = _angular_limit_deg(native)
    max_error = float(np.max(angular_error)) if angular_error.size else 0.0
    record = {
        "role": role,
        "component_id": component["component_id"],
        "distance_m": r_ref,
        "radius_kind": "per_direction" if radii is not None else "scalar",
        "receiver_distance_m": {"min": float(np.min(distance)), "max": float(np.max(distance))},
        "n_dirs_stored": int(stored.shape[0]),
        "native_resolution_deg": native,
        "angular_limit_deg": limit,
        "max_error_deg": max_error,
        "mean_error_deg": float(np.mean(angular_error)) if angular_error.size else 0.0,
        "angular_support_ok": bool(max_error <= limit),
        "exact_sample_columns": int(np.count_nonzero(exact)),
        "global_origin_m": [float(v) for v in global_origin],
        "origin_local_m": [float(v) for v in origin_local],
        "error_by_topology": _angular_error_by_topology(angular_error, observation),
        "propagation": {
            "model": PROPAGATION_MODEL_ID,
            "note": ("stored angular pattern at the reference radius; amplitude r0/d and phase "
                     "-k(d-r0) from the exact geometric distance d between this component's "
                     "origin and the receiver (a radial approximation for an extended radiator, "
                     "not an exact finite-distance field)"),
            "reference_radius_m": nearest_radius,
            "validated_domain_m": {"min_receiver_distance_m":
                                   NEAR_FIELD_RATIO * nearest_radius},
        },
        "interpolation": interp,
    }
    if max_error > limit:
        raise AssemblyRefusal(
            "REFUSED_ANGULAR_SUPPORT",
            f"{role}: the requested observation exceeds the component's angular support by "
            f"{max_error:.3f} deg (limit {limit:.3f} deg, native resolution {native:.3f} deg); "
            "a neighbouring stored sample is not a substitute for an unmeasured direction",
            "request the component's own directions/a coarser common grid, supply a denser "
            "component field, or use a cuts-only observation for a cuts-only component")
    return out, record


def _check_balloon_request(components: Mapping[str, Mapping[str, Any]],
                           observation: Mapping[str, Any]) -> None:
    """A balloon observation can never be filled from a cuts-only component."""
    if int(observation.get("balloon_n") or 0) <= 0:
        return
    missing = [role for role, comp in components.items() if int(comp.get("balloon_n") or 0) == 0]
    if missing:
        raise _refuse("REFUSED_ANGULAR_SUPPORT",
                      f"a 3-D balloon observation is requested but component(s) {missing} carry "
                      "no balloon directions (cuts only); a balloon is never synthesized from cuts",
                      "request a cuts-only observation, or supply a component with a balloon")


def _scene_key(*, components: Mapping[str, Mapping[str, Any]], poses: Mapping[str, Mapping[str, Any]],
               observation: Mapping[str, Any], plan: Mapping[str, Any], frame_origin: np.ndarray,
               radius: float) -> tuple:
    return (
        tuple(sorted((role, comp["component_id"], comp.get("file_sha256"))
                     for role, comp in components.items())),
        tuple(sorted((role, pose["digest"]) for role, pose in poses.items())),
        observation["digest"],
        _summary_frequency_plan(plan)["mode"],
        _sha_array(np.asarray(plan["freqs_hz"], dtype=float)),
        tuple(float(v) for v in frame_origin),
        float(radius),
        SPEED_OF_SOUND_MPS,
    )


# --------------------------------------------------------------------------- evaluation


@dataclass(frozen=True)
class _CutObservation:
    """A cuts-only observation object with the attribute surface ``installed_replay`` reads.

    ``installed_replay``/``alignment_study`` only touch ``dirs``, ``horizontal``, ``vertical`` and
    (for the full-grid path) ``balloon``/``balloon_weights``/``balloon_grid``.  An empty balloon
    here means every 3-D metric is unavailable, never synthesized.
    """

    dirs: np.ndarray
    horizontal: np.ndarray
    vertical: np.ndarray
    balloon: np.ndarray
    balloon_weights: np.ndarray
    balloon_grid: None = None
    balloon_available: bool = False


def _replay_observation(observation: Mapping[str, Any]) -> tuple[Any, str | None, bool]:
    """Build the installed-replay observation object, or explain why the grid cannot carry it.

    Returns ``(observation_object, reason, balloon_available)``.  An H/V cut grid without a
    balloon yields a :class:`_CutObservation` (H/V metrics only); a full theta-major balloon yields
    the real :class:`speaker_score.ObservationSet`.
    """
    if observation["h_angles_deg"] is None:
        return None, ("the observation grid declares no H/V cut angles; the installed metric "
                      "definitions need H/V cut angles"), False
    h_ang = np.asarray(observation["h_angles_deg"], dtype=float)
    v_ang = np.asarray(observation["v_angles_deg"], dtype=float)
    if h_ang.shape != v_ang.shape or float(np.max(np.abs(h_ang - v_ang))) > 1e-12:
        return None, ("the H and V cut angle grids differ; the installed metrics share one "
                      "angle vector"), False
    if not np.any(np.abs(h_ang) <= 1e-9):
        return None, "the observation cut grid has no exact 0 deg sample", False
    h_n, v_n = int(h_ang.size), int(v_ang.size)
    horizontal = np.arange(h_n)
    vertical = np.arange(h_n, h_n + v_n)
    if observation["balloon_dirs"] is None or observation["balloon_n"] == 0:
        return (_CutObservation(
            dirs=np.asarray(observation["dirs_xyz"], dtype=float),
            horizontal=horizontal, vertical=vertical,
            balloon=np.array([], dtype=int), balloon_weights=np.array([], dtype=float)),
            "cuts-only observation: no 3-D balloon, so DI / sound-power / balloon claims are "
            "unavailable", False)
    h_dirs = np.column_stack([np.sin(np.radians(h_ang)), np.zeros_like(h_ang),
                              np.cos(np.radians(h_ang))])
    v_dirs = np.column_stack([np.zeros_like(v_ang), np.sin(np.radians(v_ang)),
                              np.cos(np.radians(v_ang))])
    try:
        obs = ss.ObservationSet.from_parts(h_dirs, v_dirs, observation["balloon_dirs"],
                                           balloon_layout=observation["balloon_layout"])
    except ss.UnsupportedCurve as exc:
        return None, f"the observation balloon is not the declared theta-major grid: {exc}", False
    return obs, None, True


def _replay_context(*, obs: Any, freqs: np.ndarray, fields: Mapping[str, np.ndarray],
                    observation: Mapping[str, Any], frame_origin: np.ndarray,
                    case_note: Mapping[str, Any] | None) -> dict:
    """The exact ``installed_replay`` context shape (so metric definitions are identical)."""
    angles = np.asarray(observation["h_angles_deg"], dtype=float)
    i0 = int(np.argmin(np.abs(angles)))
    on_col = int(np.asarray(obs.horizontal)[i0])
    vert_mask = np.abs(angles) <= 20.0 + 1e-9
    return {
        "case": {"cone_center_m": None, "frame_origin_m": [float(v) for v in frame_origin],
                 **(dict(case_note or {}))},
        "inst": {"freqs": freqs, "angles": angles, "obs": obs, "i0": i0,
                 "p_horn": fields["horn"], "p_woofer": fields["woofer"]},
        "freqs": freqs, "angles": angles, "on_col": on_col,
        "H0": fields["horn"], "W0": fields["woofer"],
        "vert_angles": angles[vert_mask],
        "vert_cols": [int(np.asarray(obs.vertical)[j]) for j in np.nonzero(vert_mask)[0]],
    }


def _dsp_branches(ctx: Mapping[str, Any], point: Any,
                  response: contracts.SystemResponse | None,
                  levels: Mapping[str, float] | None = None
                  ) -> tuple[np.ndarray, np.ndarray, np.ndarray, float, float, float]:
    """Branch filtering (dsp.filter_bank) plus the coherent sum.

    ``response`` is present only when the two bases may be summed as stored (equal per-input); then
    ``combine.combine`` is the summer and ``result["level"]["combine_used"]`` is true.  In a mixed
    per-input *relative* level match the frozen :class:`contracts.SourceBasis` guard correctly
    refuses that physical sum, so the normalised branches are added here and the caller records
    that ``combine.combine`` was not used.
    """
    f = np.asarray(ctx["freqs"], dtype=float)
    if levels is None:
        on_col = int(ctx["on_col"])
        level_horn, sample_hz = ss._level_at_fc(ctx["H0"], f, point.xo_hz, on_col)
        level_woofer, _ = ss._level_at_fc(ctx["W0"], f, point.xo_hz, on_col)
    else:
        level_horn = float(levels["horn"])
        level_woofer = float(levels["woofer"])
        sample_hz = float(np.asarray(f)[int(np.argmin(np.abs(f - point.xo_hz)))])
    bank = sys_dsp.filter_bank(replay._dsp_point(point), f)
    horn = np.asarray(ctx["H0"], dtype=np.complex128) * level_horn * bank["horn"][:, None]
    woofer = np.asarray(ctx["W0"], dtype=np.complex128) * level_woofer * bank["woofer"][:, None]
    if response is not None:
        total = sys_combine.combine(
            response, bank, {"horn": float(level_horn), "woofer": float(level_woofer)}).p_total
        assert total is not None
    else:
        total = horn + woofer
    return horn, woofer, total, level_horn, level_woofer, float(sample_hz)


def _result_claims() -> dict[str, list[str]]:
    return {"allowed": list(_CLAIMS_ALLOWED), "refused": list(_CLAIMS_REFUSED)}


def _evaluate_replay_point(ctx: Mapping[str, Any], point: Any, *, detail: str,
                           levels: Mapping[str, float] | None) -> dict:
    """The installed metric evaluation, reused verbatim in relative level mode.

    ``installed_replay.evaluate_point`` *is* the metric definition: it normalises each branch at
    the on-axis crossover sample.  That is exactly the ``relative_at_fc`` mode.  A calibrated
    absolute sum is a different level policy, and the installed metric definitions are not
    re-implemented here to fake it, so calibrated mode reports the complex sum only.
    """
    if levels is not None:
        raise AssemblyRefusal(
            "REFUSED_METRIC_GRID",
            "calibrated level mode reports the physical complex sum only: the installed metric "
            "definitions normalise each branch at the crossover sample and are not re-implemented "
            "for a different level policy",
            "use level_mode='relative_at_fc' for the installed seated/ripple/drop metrics, or "
            "read the calibrated complex sum from fields.p_total")
    return replay.evaluate_point(ctx, point, detail=detail)


def evaluate_components(components: Mapping[str, Mapping[str, Any]],
                        poses: Mapping[str, Mapping[str, Any]], *,
                        frame_origin_m: Sequence[float],
                        observation_distance_m: float = 10.0,
                        point: Any = None, detail: str = "preview",
                        observation: Any = None,
                        allow_frequency_interpolation: bool = True,
                        freqs_hz: Any = None,
                        level_mode: str = "relative_at_fc",
                        include_fields: bool = True,
                        max_interpolation_gap_oct: float = MAX_INTERPOLATION_GAP_OCT
                        ) -> dict[str, Any]:
    """Coherent isolated-component assembly preview on a common observation grid.

    ``components`` maps role -> prepared component (``prepare_horn_component``,
    ``load_component_artifact``, ``component_from_bl_headless`` or ``component_from_fields``);
    ``poses`` maps role -> ``{"translation_m": [x,y,z], "rotation_matrix"|"rotation_vector": ...}``
    (a missing role means the zero pose).  Roles ``horn`` and ``woofer`` are both required.

    ``observation`` selects the common grid: ``None`` uses the horn component's own grid; a
    mapping may carry ``dirs_xyz`` plus the optional ``h_angles_deg``/``v_angles_deg``/
    ``balloon_dirs``/``balloon_layout``/``points_xyz``/``radii_m``/``freqs_hz``; a bare
    ``(n, 3)`` array is a direction-only grid (complex result, no installed metrics).  An H/V cut
    grid without a balloon is supported (H/V metrics only; no DI/power/balloon claim).  Angles
    outside ``-90..90`` are accepted.  ``freqs_hz`` overrides the request channel.

    ``level_mode`` is ``"relative_at_fc"`` (default: branch normalisation at the on-axis sample
    nearest the crossover, allowed across different per-input bases, ``calibrated=false``) or
    ``"calibrated"`` (equal per-input basis **and** equal declared reference required; levels stay
    1.0 and ``combine.combine`` performs the sum).

    Propagation is exact per receiver (see the module docstring); the angular request is gated by
    the component's native resolution (``REFUSED_ANGULAR_SUPPORT``).  ``include_fields=True`` adds
    the non-JSON ``fields``/``replay_context`` handles for tests and tools; the GUI/CLI entry point
    (:func:`preview_for_case`) uses ``include_fields=False`` and returns JSON-safe data only.
    """
    started = time.perf_counter()
    if detail not in ("preview", "check"):
        raise _refuse("REFUSED_RANGE", f"detail {detail!r} is not supported",
                      "use detail=preview or detail=check")
    if level_mode not in LEVEL_MODES:
        raise _refuse("REFUSED_RANGE", f"level_mode {level_mode!r} is not one of {list(LEVEL_MODES)}",
                      "use level_mode='relative_at_fc' or 'calibrated'")
    if not isinstance(components, Mapping) or not components:
        raise _refuse("REFUSED_MISSING_COMPONENT", "components must be a non-empty mapping",
                      "pass the horn and woofer components")
    unknown_roles = sorted(set(components) - set(_COMPONENT_ROLES))
    if unknown_roles:
        raise _refuse("REFUSED_UNKNOWN_ROLE",
                      f"unsupported component roles {unknown_roles}; the DSP engine defines "
                      f"{list(_COMPONENT_ROLES)}",
                      "pass only 'horn' and 'woofer'")
    missing_roles = [role for role in _COMPONENT_ROLES if role not in components]
    if missing_roles:
        raise _refuse("REFUSED_MISSING_COMPONENT",
                      f"missing component role(s) {missing_roles}",
                      "a coherent two-way preview needs both isolated fields")
    if not isinstance(poses, Mapping):
        raise _refuse("REFUSED_POSE", "poses must be a mapping role -> pose",
                      "pass one pose per component")
    unknown_pose_roles = sorted(set(poses) - set(components))
    if unknown_pose_roles:
        raise _refuse("REFUSED_POSE", f"poses for unknown roles {unknown_pose_roles}",
                      "pass one pose per component")

    frame_origin = np.asarray(frame_origin_m, dtype=float)
    if frame_origin.shape != (3,) or not np.all(np.isfinite(frame_origin)):
        raise _refuse("REFUSED_RANGE", "frame_origin_m must be 3 finite metres",
                      "declare the common frame origin")
    radius = _finite_float(observation_distance_m, "observation_distance_m")
    if radius <= 0.0:
        raise _refuse("REFUSED_RANGE", "observation_distance_m must be > 0",
                      "declare the observation sphere radius in metres")

    # --- basis declarations (per_input / time / quantity / medium) ---------------------------
    component_bases: dict[str, dict] = {}
    for role in _COMPONENT_ROLES:
        component = components[role]
        try:
            basis = component["artifact"]["basis"]
            per_input = basis["per_input"]
            time_convention = basis["time_convention"]
        except (KeyError, TypeError):
            raise _refuse("REFUSED_UNKNOWN_BASIS",
                          f"component {role!r} carries no basis declaration",
                          "load it through a validated loader") from None
        if per_input not in _PER_INPUTS or time_convention != contracts.TIME_CONVENTION:
            raise _refuse("REFUSED_INCOMPATIBLE_BASIS",
                          f"component {role!r} basis is {per_input!r}/{time_convention!r}; the "
                          "preview needs a canonical exp(+jomega t) basis with one of "
                          f"{list(_PER_INPUTS)}",
                          "convert the component at its own import boundary")
        declared_medium = component["artifact"].get("medium") or {}
        speed = declared_medium.get("sound_speed_m_per_s")
        if speed is not None and abs(float(speed) - SPEED_OF_SOUND_MPS) > 1e-9 * SPEED_OF_SOUND_MPS:
            raise _refuse("REFUSED_INCOMPATIBLE_MEDIUM",
                          f"component {role!r} declares {speed} m/s, assembly medium is "
                          f"{SPEED_OF_SOUND_MPS} m/s",
                          "use components solved for the same air speed")
        component_bases[role] = dict(basis)
    per_input_by_role = {role: str(component_bases[role]["per_input"])
                         for role in _COMPONENT_ROLES}
    same_per_input = len(set(per_input_by_role.values())) == 1
    if level_mode == "calibrated":
        if not same_per_input:
            raise _refuse("REFUSED_INCOMPATIBLE_PER_INPUT",
                          f"calibrated summation needs one per-input basis, got "
                          f"{per_input_by_role}",
                          "apply the electrodynamic/driver model to one field, or use "
                          "level_mode='relative_at_fc'")
        # Calibration semantics (system/calibration.py): a V_rms field's reference must be
        # *declared* (1 V and 2.83 V are never guessed between); a normal-velocity field is
        # definitionally per 1 m/s in this contract.
        effective: dict[str, tuple[float, str]] = {}
        for role in _COMPONENT_ROLES:
            reference = component_bases[role].get("reference") or {}
            per_input = per_input_by_role[role]
            if reference.get("per_input") not in (None, per_input):
                raise _refuse("REFUSED_INCOMPATIBLE_PER_INPUT",
                              f"{role}: reference per_input {reference.get('per_input')!r} != "
                              f"field per_input {per_input!r}",
                              "correct the declared reference")
            if per_input == "V_rms":
                if reference.get("value") is None:
                    raise _refuse("REFUSED_INCOMPATIBLE_PER_INPUT",
                                  f"{role}: a V_rms field must declare its voltage reference; "
                                  "1 V and 2.83 V are not interchangeable",
                                  "declare reference={'per_input':'V_rms','value':<V>,"
                                  "'unit':'V'}")
                effective[role] = (float(reference["value"]), str(reference.get("unit") or "V"))
            else:
                effective[role] = (float(reference.get("value") or 1.0),
                                   str(reference.get("unit") or "m/s"))
        if len(set(effective.values())) > 1:
            raise _refuse("REFUSED_INCOMPATIBLE_PER_INPUT",
                          "calibrated summation needs one declared sensitivity reference, got "
                          f"{ {role: effective[role] for role in _COMPONENT_ROLES} }",
                          "declare the same reference on both fields, or use "
                          "level_mode='relative_at_fc'")

    pose_records: dict[str, dict] = {}
    pose_digests: dict[str, str] = {}
    for role in _COMPONENT_ROLES:
        translation, rotation, record, digest = _normalise_pose(poses.get(role), role)
        pose_records[role] = {"translation": translation, "rotation": rotation, "record": record,
                              "digest": digest}
        pose_digests[role] = digest

    obs = _normalise_observation(observation, components)
    _check_balloon_request(components, obs)
    obs_replay, replay_reason, balloon_available = _replay_observation(obs)
    requested = freqs_hz if freqs_hz is not None else obs.get("freqs_hz")
    plan = _frequency_plan(components, requested, allow_frequency_interpolation,
                           max_gap_oct=max_interpolation_gap_oct)
    if obs_replay is not None and np.asarray(plan["freqs_hz"]).size < 2:
        # Metrics need >= 2 frequencies; the complex preview is still well defined.
        obs_replay = None
        replay_reason = ("the installed metric definitions need at least 2 evaluation "
                         "frequencies")
    native_support_unqualified = bool(obs_replay is not None
                                      and not bool(plan["native_support_qualified"]))
    if native_support_unqualified:
        # Interpolation must never satisfy the native support gate (no metrics, no fit, no
        # pass).  The preview series/curves are still shown for the research draft, but the
        # installed metrics, gate and tolerance are explicitly unavailable.
        replay_reason = (
            "native frequency support is not qualified: "
            + ", ".join(f"{role} {data['n_interpolated']} interpolated"
                        for role, data in plan["per_role"].items())
            + f" (max bracket {plan['max_bracket_oct']:.3f} oct, limit "
              f"{plan['max_interpolation_gap_oct']:.3f}); installed metrics/tolerance are not "
              "evaluated")
        if detail == "check":
            raise _refuse("REFUSED_NATIVE_SUPPORT", replay_reason,
                          "request native common frequencies or use detail='preview' for "
                          "approximate curves without gated metrics")

    frame_geometry_id = contracts.assembly_geometry_id({
        "policy_id": ASSEMBLY_PREVIEW_POLICY_ID,
        "frame_origin_m": [float(v) for v in frame_origin],
        "observation_distance_m": float(radius),
        "observation_grid": obs["digest"],
        "frequency_mode": plan["mode"],
        "level_mode": level_mode,
        "medium": {"sound_speed_m_per_s": SPEED_OF_SOUND_MPS},
        "components": {role: {"component_id": components[role]["component_id"],
                              "geometry_digest": components[role]["artifact"].get(
                                  "geometry_digest"),
                              "pose_digest": pose_digests[role]}
                       for role in _COMPONENT_ROLES},
    })

    scene_key = _scene_key(components=components, poses=pose_records, observation=obs, plan=plan,
                           frame_origin=frame_origin, radius=radius)
    scene = _SCENE_CACHE.get(scene_key)
    scene_hit = scene is not None
    scene_ms = 0.0
    if scene is None:
        scene_started = time.perf_counter()
        fields: dict[str, np.ndarray] = {}
        sampling: dict[str, dict] = {}
        for role in _COMPONENT_ROLES:
            field, record = _role_field(components[role], role=role, plan=plan, observation=obs,
                                        pose=pose_records[role], frame_origin=frame_origin,
                                        radius=radius)
            fields[role] = field
            sampling[role] = record
        scene = {
            "freqs_hz": _freeze(np.asarray(plan["freqs_hz"], dtype=float)),
            "fields": {role: _freeze(array) for role, array in fields.items()},
            "sampling": sampling,
            "frame_geometry_id": frame_geometry_id,
            "scene_digest": contracts.domain_sha16("system.component_scene_v1", {
                "frame_geometry_id": frame_geometry_id,
                "frame_origin_m": [float(v) for v in frame_origin],
                "observation_distance_m": float(radius),
                "observation_digest": obs["digest"],
                "frequency": _summary_frequency_plan(plan),
                "components": {role: components[role]["component_id"]
                               for role in _COMPONENT_ROLES},
                "poses": pose_digests,
                "medium": {"sound_speed_m_per_s": SPEED_OF_SOUND_MPS},
            }),
        }
        scene_ms = (time.perf_counter() - scene_started) * 1e3
        _SCENE_CACHE.put(scene_key, scene, _nbytes_of(scene))
    freqs = np.asarray(scene["freqs_hz"], dtype=float)
    fields = scene["fields"]
    sampling = scene["sampling"]

    # --- the shared-frame SystemResponse (only when one per-input basis may be summed) --------
    # ``source_geometry_hash`` here is the *assembly-frame carrier* identity
    # (contracts.assembly_geometry_id over the frame origin, observation grid, poses and component
    # ids), NOT a component geometry: it exists so the frozen SourceBasis guard accepts two
    # independent components prepared into one common frame.  Each component's own
    # geometry_digest/component_id stays in provenance["components"][role]; neither is replaced.
    frame_basis_per_input = next(iter(per_input_by_role.values())) if same_per_input else None
    assembly_frame_carrier = {
        "role": "assembly_frame_carrier",
        "geometry_id": scene["frame_geometry_id"],
        "note": ("SourceBasis.source_geometry_hash is the shared assembly-frame carrier identity; "
                 "component geometry digests are preserved in provenance.components[role]"),
    }
    response: contracts.SystemResponse | None = None
    if same_per_input:
        frame_basis = contracts.SourceBasis(
            per_input=frame_basis_per_input, distance_m=float(radius),  # type: ignore[arg-type]
            origin_xyz_m=tuple(float(v) for v in frame_origin), angular_frame="cartesian_dirs",
            source_geometry_hash=scene["frame_geometry_id"])
        response = contracts.SystemResponse(
            frequencies_hz=freqs,
            excitation_names=tuple(_COMPONENT_ROLES),
            p_by_excitation={role: np.asarray(fields[role], dtype=np.complex128)
                             for role in _COMPONENT_ROLES},
            excitation_bases={role: frame_basis for role in _COMPONENT_ROLES},
            p_total=None,
            magnitude_screen=None,
            observation_directions=np.asarray(obs["dirs_xyz"], dtype=float),
            observation_angles_deg=None,
            fidelity=ASSEMBLY_PREVIEW_FIDELITY,
            physics_provenance={
                "policy_id": ASSEMBLY_PREVIEW_POLICY_ID,
                "frame_geometry_id": scene["frame_geometry_id"],
                "frame_origin_m": [float(v) for v in frame_origin],
                "observation_distance_m": float(radius),
                "level_mode": level_mode,
                "assembly_frame_carrier": dict(assembly_frame_carrier),
                "components": {role: components[role]["component_id"]
                               for role in _COMPONENT_ROLES},
            },
            data_quality={"quality": "COMPLEX", "phase": "complex_per_channel_converted",
                          "installed": False},
        )

    point_obj = replay.point_from_dict(point) if isinstance(point, Mapping) else point
    if point_obj is None:
        point_obj = replay.point_from_dict(replay.default_point())
    if not isinstance(point_obj, replay.ReplayPoint):
        raise _refuse("REFUSED_RANGE", "point must be a ReplayPoint or its dict form",
                      "pass the DSP point fields from the workspace controls")
    point_obj = replay.validate_point(point_obj)

    combine_used = same_per_input
    combine_reason = None if combine_used else (
        "relative_level_match_mixed_per_input: the frozen SourceBasis guard refuses a physical "
        "sum across different per-input normalisations, so the normalised branches are added "
        "directly and combine.combine was not used")
    levels = None
    if level_mode == "calibrated":
        levels = {"horn": 1.0, "woofer": 1.0}

    warnings: list[str] = []
    for role in _COMPONENT_ROLES:
        warnings.extend(str(w) for w in components[role]["artifact"].get("warnings") or [])
    warnings.append("approximate isolated component fields; this is not an installed solve")
    warnings.append("promotion requires the existing installed exterior BEM case of this exact "
                    "assembly; no pass badge is implied")
    warnings.append(f"angular sampling is {ANGULAR_SAMPLING_ID}: nearest stored direction, no "
                    "angular interpolation")
    warnings.append("propagation is exact per receiver from each component origin; the stored "
                    "angular pattern itself is not re-interpolated")
    if not same_per_input:
        warnings.append(
            "mixed per-input bases "
            f"({per_input_by_role['horn']} vs {per_input_by_role['woofer']}): this is a relative "
            "level match, not a calibrated SPL sum")
    elif level_mode == "relative_at_fc":
        warnings.append(f"both fields are Pa per {frame_basis_per_input}; the branch levels are "
                        "still normalised at the crossover sample (relative, calibrated=false)")
    if not balloon_available:
        warnings.append("cuts-only observation: DI / sound-power / balloon claims are unavailable")
    if plan["interpolation_id"] is not None:
        warnings.append(
            f"{plan['interpolation_id']} frequency interpolation is used and is NOT continuous-"
            "certified; native samples remain authoritative")
    worst = max(float(record["max_error_deg"]) for record in sampling.values())
    if worst > 0.0:
        warnings.append(f"worst nearest-stored-direction error is {worst:.3f} deg (gated at the "
                        "per-component native resolution)")

    dsp_started = time.perf_counter()
    ctx = None
    if obs_replay is not None:
        ctx = _replay_context(obs=obs_replay, freqs=freqs, fields=fields, observation=obs,
                              frame_origin=frame_origin,
                              case_note={"frame_origin_m": [float(v) for v in frame_origin]})
    claims = _result_claims()
    if level_mode == "calibrated":
        per_input = per_input_by_role.get("horn")
        if per_input == "V_rms":
            claims["allowed"] = list(claims["allowed"]) + ["calibrated_absolute_sum"]
            # No contradiction: a calibrated absolute sum is allowed, so "absolute_spl" is no
            # longer listed as refused (the relative preview still refuses it).
            claims["refused"] = [c for c in claims["refused"]
                                 if c not in ("calibrated_sensitivity", "absolute_spl")]
        else:
            # Prescribed-motion pressure is a model quantity, not an electrical sensitivity: an
            # absolute pressure at 1 m/s is allowed, an SPL/sensitivity claim is not.
            claims["allowed"] = list(claims["allowed"]) + ["prescribed_motion_absolute_pressure"]
    claims["allowed"] = sorted(set(claims["allowed"]))
    claims["refused"] = sorted(set(claims["refused"]) - set(claims["allowed"]))
    result: dict[str, Any] = {
        "ok": True,
        "provider": "component_preview",
        "policy_id": ASSEMBLY_PREVIEW_POLICY_ID,
        "fidelity": ASSEMBLY_PREVIEW_FIDELITY,
        "installed_pass_badge": False,
        "solver_called": False,
        "point": replay.point_to_dict(point_obj),
        "point_digest": replay.point_digest(point_obj),
        "level": {
            "mode": level_mode,
            "calibrated": level_mode == "calibrated",
            "per_input_by_role": per_input_by_role,
            "same_per_input": same_per_input,
            "reference_by_role": {role: component_bases[role].get("reference")
                                  for role in _COMPONENT_ROLES},
            "normalization": ("calibrated_input_level" if level_mode == "calibrated"
                              else "relative_at_nearest_xo_sample"),
            "combine_used": combine_used,
            "combine_reason": combine_reason,
        },
        "claims": claims,
        "warnings": warnings,
        "frequency": _summary_frequency_plan(plan),
        "angular_sampling": {
            "id": ANGULAR_SAMPLING_ID,
            "native_resolution_deg": {role: sampling[role]["native_resolution_deg"]
                                      for role in _COMPONENT_ROLES},
            "limit_deg": {role: sampling[role]["angular_limit_deg"]
                          for role in _COMPONENT_ROLES},
            "max_error_deg": {role: sampling[role]["max_error_deg"]
                              for role in _COMPONENT_ROLES},
            "support_ok": {role: sampling[role]["angular_support_ok"]
                           for role in _COMPONENT_ROLES},
            "refused": False,
            "error_by_topology": {role: sampling[role]["error_by_topology"]
                                  for role in _COMPONENT_ROLES},
            "note": ("far_field_angular_pattern_approx: the stored pattern is evaluated by exact "
                     "receiver direction (nearest stored direction); only the pattern's own "
                     "angular sampling is approximate, and the error above is a coverage "
                     "heuristic, not an accuracy bound"),
        },
        "observation": {
            "source": obs["source"], "n_directions": obs["n_dirs"],
            "h_n": obs["h_n"], "v_n": obs["v_n"], "balloon_n": obs["balloon_n"],
            "balloon_available": bool(balloon_available),
            "digest": obs["digest"], "replay_grid": obs_replay is not None,
            "replay_grid_reason": replay_reason,
        },
        "frame": {
            "origin_m": [float(v) for v in frame_origin],
            "observation_distance_m": float(radius),
            "receiver_radius_kind": ("explicit_points" if obs.get("points_xyz") is not None
                                     else "sphere"),
            "geometry_id": scene["frame_geometry_id"],
            "speed_of_sound_m_per_s": SPEED_OF_SOUND_MPS,
            "time_convention": contracts.TIME_CONVENTION,
            "per_input": frame_basis_per_input,
            "far_field_angular_pattern_approx": True,
            "assembly_frame_carrier": dict(assembly_frame_carrier),
            "propagation": {
                "model": PROPAGATION_MODEL_ID,
                "note": ("stored angular pattern at each component's reference radius; amplitude "
                         "r0/d and phase -k(d-r0) from the exact geometric distance d between "
                         "the component origin and the receiver. This is a radial approximation "
                         "for an extended radiator, not an exact finite-distance field, and it "
                         "is refused below the validated distance domain."),
                "reference_radius_m": {role: sampling[role]["propagation"]["reference_radius_m"]
                                       for role in _COMPONENT_ROLES},
                "validated_domain_m": {role: sampling[role]["propagation"]["validated_domain_m"]
                                       for role in _COMPONENT_ROLES},
                "receiver_distance_m": {role: sampling[role]["receiver_distance_m"]
                                        for role in _COMPONENT_ROLES},
            },
        },
        "scene_digest": scene["scene_digest"],
        "provenance": {
            "policy_id": ASSEMBLY_PREVIEW_POLICY_ID,
            "fidelity": ASSEMBLY_PREVIEW_FIDELITY,
            "frame_geometry_id": scene["frame_geometry_id"],
            "assembly_frame_carrier": dict(assembly_frame_carrier),
            "scene_digest": scene["scene_digest"],
            "components": {
                role: {
                    "component_id": components[role]["component_id"],
                    "role": components[role].get("role"),
                    "geometry_digest": components[role]["artifact"].get("geometry_digest"),
                    "file_sha256": components[role].get("file_sha256"),
                    "source": components[role]["artifact"].get("source"),
                    "basis": components[role]["artifact"].get("basis"),
                    "conversion": components[role]["artifact"].get("conversion"),
                    "origin_policy": components[role]["artifact"].get("origin_policy"),
                    "origin_kind": components[role]["artifact"].get("origin_kind"),
                    "distance_m": components[role]["artifact"].get("distance_m"),
                    "pose_digest": pose_digests[role],
                    "pose": pose_records[role]["record"],
                    "box": components[role]["artifact"].get("box"),
                    "driver_id": components[role]["artifact"].get("driver_id"),
                    "independent_cabinet_field":
                        components[role]["artifact"].get("independent_cabinet_field"),
                    "prototype": components[role]["artifact"].get("prototype"),
                }
                for role in _COMPONENT_ROLES
            },
            "observation": {"source": obs["source"], "digest": obs["digest"],
                            "h_n": obs["h_n"], "v_n": obs["v_n"],
                            "balloon_n": obs["balloon_n"],
                            "balloon_available": bool(balloon_available),
                            "balloon_layout": obs["balloon_layout"]},
            "frequency": _summary_frequency_plan(plan),
            "angular_sampling_id": ANGULAR_SAMPLING_ID,
            "receivers": {role: sampling[role]["receiver_distance_m"]
                          for role in _COMPONENT_ROLES},
            "medium": {"sound_speed_m_per_s": SPEED_OF_SOUND_MPS},
            "reused": {
                "dsp_module": "hornlab_search.system.dsp",
                "metrics_module": "hornlab_search.system.installed_replay",
                "replay_policy_id": replay.REPLAY_ID,
                "combine_module": ("hornlab_search.system.combine" if combine_used else None),
                "combine_used": combine_used,
            },
        },
        "cache": {
            "scene": "hit" if scene_hit else "miss",
            "variant": None,
            "global_component_cache": cache_stats()["component"],
        },
    }

    dsp_result: dict | None = None
    if obs_replay is not None:
        variant_key = (scene["scene_digest"], replay.point_digest(point_obj), str(detail),
                       level_mode)
        cached = _VARIANT_CACHE.get(variant_key)
        if cached is not None:
            result["cache"]["variant"] = "hit"
            dsp_result = cached
        else:
            result["cache"]["variant"] = "miss"
            try:
                if native_support_unqualified:
                    # Curves/phase are research preview data on interpolated frequencies; the
                    # installed metric/gate/tolerance definitions stay unavailable.
                    full = replay.evaluate_point(ctx, point_obj, detail="preview")
                    dsp_result = {
                        "point": full.get("point"), "point_digest": full.get("point_digest"),
                        "normalization_sample_hz": full.get("normalization_sample_hz"),
                        "metrics": None, "nominal_margin_db": None,
                        "gate": {"verdict": "NOT_APPLICABLE", "support": None,
                                 "reason": replay_reason},
                        "series": full.get("series"), "vertical": full.get("vertical"),
                        "tolerance": {"status": "not_evaluated", "note": replay_reason},
                        "warnings": list(full.get("warnings") or []) + [
                            "approximate interpolated-frequency curves only: installed metrics, "
                            "gate and tolerance are not evaluated (native support unqualified)"],
                    }
                    if isinstance(dsp_result["series"], dict):
                        dsp_result["series"]["approximate_frequency_support"] = True
                else:
                    dsp_result = _evaluate_replay_point(ctx, point_obj, detail=detail,
                                                        levels=levels)
            except ss.UnsupportedCurve as exc:
                dsp_result = None
                replay_reason = ("the observation grid cannot carry the installed metric "
                                 f"definitions: {exc}")
            except AssemblyRefusal:
                raise
            if dsp_result is not None:
                _VARIANT_CACHE.put(variant_key, dsp_result, _nbytes_of(dsp_result))
    if dsp_result is not None:
        result["point"] = dsp_result["point"]
        result["point_digest"] = dsp_result["point_digest"]
        result["normalization_sample_hz"] = dsp_result.get("normalization_sample_hz")
        result["metrics"] = dsp_result.get("metrics")
        result["nominal_margin_db"] = dsp_result.get("nominal_margin_db")
        result["gate"] = dsp_result.get("gate")
        result["series"] = dsp_result.get("series")
        result["vertical"] = dsp_result.get("vertical")
        result["tolerance"] = dsp_result.get("tolerance")
        if dsp_result.get("metrics") is None:
            result["metrics_unavailable_reason"] = replay_reason
        result["warnings"] = warnings + list(dsp_result.get("warnings") or [])
    else:
        if detail == "check":
            raise _refuse("REFUSED_METRIC_GRID",
                          f"detail='check' needs an H/V observation grid: {replay_reason}",
                          "use an H/V cut grid (with the required angle samples) or "
                          "detail='preview'")
        on_col = int(np.argmax(np.asarray(obs["dirs_xyz"], dtype=float) @ np.array([0.0, 0.0, 1.0])))
        if levels is None:
            _level, sample_hz = ss._level_at_fc(fields["horn"], freqs, point_obj.xo_hz, on_col)
        else:
            sample_hz = float(freqs[int(np.argmin(np.abs(freqs - point_obj.xo_hz)))])
        result["normalization_sample_hz"] = float(sample_hz)
        result["metrics"] = None
        result["metrics_unavailable_reason"] = replay_reason
        result["series"] = None
        result["vertical"] = None
        result["tolerance"] = {"status": "not_evaluated",
                               "note": "no replay-compatible grid; tolerance corners not run"}
        result["gate"] = {"verdict": "NOT_APPLICABLE", "support": None,
                          "reason": replay_reason}
        result["observation"]["replay_grid_reason"] = replay_reason
        warnings.append("metrics unavailable: " + str(replay_reason))

    horn_dsp, woofer_dsp, total, level_horn, level_woofer, sample_hz = _dsp_branches(
        ctx if ctx is not None else _dsp_context_for_bundle(obs, freqs, fields, frame_origin),
        point_obj, response if combine_used else None, levels)
    if include_fields:
        result["fields"] = {
            "frequencies_hz": freqs,
            "dirs_xyz": np.asarray(obs["dirs_xyz"], dtype=float),
            "points_xyz": (None if obs.get("points_xyz") is None
                           else np.asarray(obs["points_xyz"], dtype=float)),
            "p_by_excitation": {role: np.asarray(fields[role]) for role in _COMPONENT_ROLES},
            "p_horn_dsp": horn_dsp,
            "p_woofer_dsp": woofer_dsp,
            "p_total": total,
            "levels": {"horn": float(level_horn), "woofer": float(level_woofer)},
            "normalization_sample_hz": float(sample_hz),
            "note": ("ndarray bundle for tests/tools (not JSON; arrays are read-only views of the "
                     "cached scene); metrics/series above are the serialisable result"),
        }
    result["timing_ms"] = {
        "scene": round(scene_ms, 3),
        "dsp_metrics": round((time.perf_counter() - dsp_started) * 1e3, 3),
        "total": round((time.perf_counter() - started) * 1e3, 3),
    }
    if ctx is not None and include_fields:
        # Non-serialisable reuse handle: the installed_replay context over the same fields, so a
        # caller can run installed_replay.fit_search(ctx, point) without rebuilding anything.
        result["replay_context"] = ctx
    return result


def _dsp_context_for_bundle(observation: Mapping[str, Any], freqs: np.ndarray,
                            fields: Mapping[str, np.ndarray],
                            frame_origin: np.ndarray) -> dict:
    """Minimal context for the DSP bundle when the grid cannot carry the installed metrics."""
    dirs = np.asarray(observation["dirs_xyz"], dtype=float)
    on_col = int(np.argmax(dirs @ np.array([0.0, 0.0, 1.0])))
    return {"freqs": freqs, "H0": fields["horn"], "W0": fields["woofer"], "on_col": on_col,
            "frame_origin_m": [float(v) for v in frame_origin]}


# --------------------------------------------------------------------------- case preview


def _component_from_case_channels(case_dir: Path) -> dict[str, dict]:
    """Diagnostic-only components from an installed case's stored channel fields.

    Used by tools/tests to validate the assembly arithmetic against a real solved case.  The
    installed channels are **horn-present** fields: they are not independent components and this
    constructor is never used by the production preview path.  Their own frame is the case frame
    with the observation sphere centred at ``frame_origin_m``: the declared local origin is
    ``(0,0,0)`` (the case frame origin) and the pose places that origin at the sphere centre.
    """
    ctx = replay.prepare_case(case_dir)
    inst = ctx["inst"]
    obs = inst["obs"]
    angles = np.asarray(inst["angles"], dtype=float)
    balloon_dirs = np.asarray(obs.dirs)[np.asarray(obs.balloon)]
    distance = float(ctx["case"]["distance_m"])
    common = {
        "freqs_hz": np.asarray(ctx["freqs"], dtype=float),
        "dirs_xyz": np.asarray(obs.dirs, dtype=float),
        "distance_m": distance,
        "origin_xyz_m": (0.0, 0.0, 0.0),
        "h_angles_deg": angles, "v_angles_deg": angles,
        "balloon_dirs": balloon_dirs,
        "balloon_layout": inst.get("layout"),
        "h_n": int(np.asarray(obs.horizontal).size), "v_n": int(np.asarray(obs.vertical).size),
        "balloon_n": int(np.asarray(obs.balloon).size),
        "notes": ["diagnostic installed-channel base (horn-present); not an independent component"],
    }
    components = {
        "horn": component_from_fields(
            role="horn", pressure_pa=np.asarray(ctx["H0"], dtype=np.complex128),
            geometry_digest=str(ctx["case"].get("mesh", {}).get("sha256") or
                                ctx["case"].get("design_hash")),
            design_hash=ctx["case"].get("design_hash"), box=ctx["case"].get("box"),
            source={"kind": "installed_case_channel", "role": "horn",
                    "case": Path(case_dir).name, "diagnostic_only": True},
            **common),
        "woofer": component_from_fields(
            role="woofer", pressure_pa=np.asarray(ctx["W0"], dtype=np.complex128),
            geometry_digest=str(ctx["case"].get("cabinet_mesh_sha256") or
                                ctx["case"].get("box") or "cabinet"),
            design_hash=ctx["case"].get("design_hash"), box=ctx["case"].get("box"),
            source={"kind": "installed_case_channel", "role": "woofer",
                    "case": Path(case_dir).name, "diagnostic_only": True},
            **common),
    }
    return components


def _installed_case_observation(case_dir: Path, *, balloon: bool,
                               case: Mapping[str, Any] | None = None) -> dict | None:
    """The installed case's own observation grid (angles + optional balloon), metadata only.

    ``None`` means the case carries **no** ``fields.npz``.  A present-but-unusable grid is never
    silently replaced by the horn grid: an unreadable grid raises ``REFUSED_MALFORMED_FIELD`` and
    a ``fields_sha256`` mismatch raises ``REFUSED_FIELDS_HASH_MISMATCH``.
    """
    case_dir = Path(case_dir)
    fields_path = case_dir / "fields.npz"
    if case is None:
        case = _read_json_bounded(case_dir / "case.json", limit=_MAX_CASE_JSON_BYTES,
                                  what="case.json")
    if not fields_path.is_file():
        return None
    expected_sha = case.get("fields_sha256")
    if isinstance(expected_sha, str) and len(expected_sha) == 64:
        actual = _sha256_file(fields_path)
        if actual != expected_sha:
            raise _refuse("REFUSED_FIELDS_HASH_MISMATCH",
                          f"{fields_path.name} sha256 {actual} does not match the case's recorded "
                          f"fields_sha256 {expected_sha}; the stored grid is not the solved one",
                          "re-export the case or pass the intact fields.npz; the horn grid is "
                          "never substituted for an installed case")
    try:
        with np.load(fields_path, allow_pickle=False) as archive:
            if "angles_deg" not in archive.files:
                raise _refuse("REFUSED_MALFORMED_FIELD",
                              f"{fields_path.name} has no angles_deg; the installed observation "
                              "grid is not declared",
                              "re-export the case with its observation metadata; the horn grid "
                              "is never substituted")
            angles = _check_angles(archive["angles_deg"], "installed angles_deg")
            balloon_dirs = (np.asarray(archive["balloon_dirs"], dtype=float)
                            if (balloon and "balloon_dirs" in archive.files) else None)
    except AssemblyRefusal:
        raise
    except (OSError, ValueError) as exc:
        raise _refuse("REFUSED_MALFORMED_FIELD",
                      f"the installed observation grid in {fields_path.name} is unreadable: {exc}",
                      "re-export the case; the horn grid is never substituted") from None
    if balloon_dirs is not None and balloon_dirs.size:
        balloon_dirs = _unit(balloon_dirs, "installed balloon_dirs")
    h_dirs = np.column_stack([np.sin(np.radians(angles)), np.zeros_like(angles),
                              np.cos(np.radians(angles))])
    v_dirs = np.column_stack([np.zeros_like(angles), np.sin(np.radians(angles)),
                              np.cos(np.radians(angles))])
    layout = (case.get("solver_meta") or {}).get("balloon_layout")
    if balloon_dirs is None or balloon_dirs.size == 0:
        return {"source": "installed_case_cuts", "dirs_xyz": np.vstack([h_dirs, v_dirs]),
                "h_angles_deg": angles, "v_angles_deg": angles,
                "balloon_dirs": None, "balloon_layout": None,
                "h_n": int(angles.size), "v_n": int(angles.size), "balloon_n": 0}
    return {"source": "installed_case_grid",
            "dirs_xyz": np.vstack([h_dirs, v_dirs, balloon_dirs]),
            "h_angles_deg": angles, "v_angles_deg": angles,
            "balloon_dirs": balloon_dirs, "balloon_layout": layout,
            "h_n": int(angles.size), "v_n": int(angles.size),
            "balloon_n": int(balloon_dirs.shape[0])}


def _cabinet_pose(case: Mapping[str, Any], woofer: Mapping[str, Any], *,
                  cabinet_translation_m: Any) -> tuple[list[float], str]:
    """Shared-frame translation of the cabinet component origin from its declared origin kind."""
    if cabinet_translation_m is not None:
        values = [float(v) for v in cabinet_translation_m]
        if len(values) != 3 or not all(math.isfinite(v) for v in values):
            raise _refuse("REFUSED_POSE", "cabinet_translation_m must be 3 finite metres",
                          "pass [x, y, z] in the installed-case frame")
        return values, "explicit_cabinet_translation_m"
    kind = str(woofer["artifact"].get("origin_kind") or "")
    if kind == ORIGIN_KIND_BAFFLE:
        return [0.0, 0.0, 0.0], "cabinet_baffle_origin_at_case_frame_origin"
    if kind == ORIGIN_KIND_DRIVER_CENTRE:
        cone = case.get("cone_center_m")
        if not (isinstance(cone, (list, tuple)) and len(cone) == 3):
            raise _refuse("REFUSED_POSE",
                          "the cabinet artifact's origin is the driver centre but the case "
                          "declares no cone_center_m",
                          "pass cabinet_translation_m explicitly")
        return [float(v) for v in cone], "driver_centre_at_case_cone_center_m"
    if kind == ORIGIN_KIND_ASSEMBLY:
        # The artifact's own origin_xyz_m is already absolute in the assembly/case frame (e.g. the
        # observation frame origin a cabinet-only field was solved around): place it at zero.
        return [0.0, 0.0, 0.0], "assembly_frame_origin_already_in_artifact"
    raise _refuse("REFUSED_POSE",
                  f"the cabinet artifact origin kind {kind!r} cannot be placed in the installed "
                  "case frame without an explicit mapping",
                  "pass cabinet_translation_m, or use an artifact declaring "
                  f"{ORIGIN_KIND_BAFFLE!r} / {ORIGIN_KIND_DRIVER_CENTRE!r} / "
                  f"{ORIGIN_KIND_ASSEMBLY!r}")


def component_from_cabinet_fields(*, fields: Mapping[str, Any], box: str,
                                 box_parameters: Any = None,
                                 cone_channel_tag: int = CONE_CHANNEL_TAG,
                                 port_channel_tag: int = PORT_CHANNEL_TAG,
                                 throat_channel_tag: int = THROAT_CHANNEL_TAG,
                                 source_tags: Sequence[int] | None = None,
                                 source_motion: str = CABINET_SOURCE_MOTION,
                                 termination: str = CABINET_TERMINATION_PRESCRIBED,
                                 cabinet_mesh_sha256: str | None = None,
                                 cabinet_geometry_recipe: Mapping[str, Any] | None = None,
                                 stored_native: bool = True,
                                 grid_id: str | None = None,
                                 n_frequencies: int | None = None,
                                 frequency_grid_sha256: str | None = None,
                                 observation: Mapping[str, Any] | None = None,
                                 frame_origin_policy: str = "unknown",
                                 origin_xyz_m: Sequence[float] = (0.0, 0.0, 0.0),
                                 origin_kind: str = ORIGIN_KIND_ASSEMBLY,
                                 design_hash: str | None = None,
                                 driver_id: str | None = None,
                                 geometry_digest: str | None = None,
                                 role: str = "woofer",
                                 distance_m: float | None = None,
                                 warnings: Sequence[str] = ()) -> dict[str, Any]:
    """Build one cabinet/woofer component artifact from a solved raw cabinet-only field.

    ``fields`` is the installed-case field layout (``fields.npz``-like): ``freqs_hz``,
    ``angles_deg``, ``channel_tags``, ``pressure`` ``(nf, ntags, 2, nangles)`` and optionally
    ``balloon_dirs``/``balloon_pressure``.  The **cone** channel (tag 3) is selected as the woofer
    pressure; the **port** channel (tag 4) is preserved in provenance only (never added into the
    cone trace).  ``stored_native=True`` means the pressure is the solver-native Pa per unit
    normal acceleration in ``exp(-i omega t)`` (the same seam as the horn import); otherwise the
    field is taken as already canonical Pa per ``per_input``.

    Identity fields (``box``, ``box_parameters``, cabinet mesh sha256 or canonical recipe, source
    tags/channel, source motion, termination, grid) are attached as ``artifact["cabinet_identity"]``
    so the parent's matching-source solve can be resolved exactly by inventory/preview.  A
    cabinet-only solve is normally observed around the case frame origin: pass
    ``origin_xyz_m=<frame_origin_m>`` with ``origin_kind="assembly_frame_origin"``.
    """
    freqs = _check_freqs(fields.get("freqs_hz"), "fields.freqs_hz")
    angles = _check_angles(fields.get("angles_deg"), "fields.angles_deg")
    pressure = fields.get("pressure")
    if pressure is None:
        raise _refuse("REFUSED_MISSING_FIELD", "fields.pressure is required",
                      "pass the solved cabinet-only field")
    pressure = np.asarray(pressure)
    if pressure.ndim != 4 or pressure.shape[2] != 2:
        raise _refuse("REFUSED_MALFORMED_FIELD",
                      f"fields.pressure must be (nf, ntags, 2, nangles), got {pressure.shape}",
                      "pass the installed-case field layout")
    tags = [int(t) for t in np.asarray(fields.get("channel_tags")).ravel()]
    if cone_channel_tag not in tags:
        raise _refuse("REFUSED_MISSING_FIELD",
                      f"channel_tags {tags} lack the cone tag {cone_channel_tag}",
                      "pass a solved field with the cone channel")
    cone_index = tags.index(cone_channel_tag)
    port_index = tags.index(port_channel_tag) if port_channel_tag in tags else None
    if pressure.shape[1] != len(tags) or pressure.shape[0] != freqs.size \
            or pressure.shape[3] != angles.size:
        raise _refuse("REFUSED_MALFORMED_FIELD",
                      "fields.pressure shape does not match tags/freqs/angles",
                      "pass the installed-case field layout")
    cone = _check_complex(pressure[:, cone_index, 0, :], (freqs.size, angles.size),
                          "cone pressure H")
    cone_v = _check_complex(pressure[:, cone_index, 1, :], (freqs.size, angles.size),
                            "cone pressure V")
    if stored_native:
        cone = _converted(cone, freqs)
        cone_v = _converted(cone_v, freqs)
        conversion = {
            "kind": "native_acceleration_to_canonical_velocity",
            "from_drive": "unit_normal_acceleration",
            "from_time": "exp(-i omega t)",
            "to_drive": "normal_velocity_mps",
            "to_time": contracts.TIME_CONVENTION,
            "via": "hornlab_search.compare.hornfab_side.accel_to_canonical",
            "applied_once": True,
        }
        per_input = "normal_velocity_mps"
        reference = {"per_input": "normal_velocity_mps", "value": 1.0, "unit": "m/s",
                     "declaration": "1 m/s normal-velocity reference (converted cone channel)"}
    else:
        conversion = {"kind": "already_canonical", "from_drive": "normal_velocity_mps",
                      "from_time": contracts.TIME_CONVENTION, "to_drive": "normal_velocity_mps",
                      "to_time": contracts.TIME_CONVENTION,
                      "via": "none (declared canonical input)", "applied_once": False}
        per_input = "normal_velocity_mps"
        reference = {"per_input": "normal_velocity_mps", "value": 1.0, "unit": "m/s",
                     "declaration": "1 m/s normal-velocity reference (canonical cone channel)"}
    h_dirs = np.column_stack([np.sin(np.radians(angles)), np.zeros_like(angles),
                              np.cos(np.radians(angles))])
    v_dirs = np.column_stack([np.zeros_like(angles), np.sin(np.radians(angles)),
                              np.cos(np.radians(angles))])
    dirs = [h_dirs, v_dirs]
    pressure_parts = [cone, cone_v]
    balloon_dirs = fields.get("balloon_dirs")
    balloon_pressure = fields.get("balloon_pressure")
    balloon_n = 0
    if balloon_dirs is not None and balloon_pressure is not None:
        balloon_dirs = _unit(balloon_dirs, "fields.balloon_dirs")
        balloon_pressure = np.asarray(balloon_pressure)
        if balloon_pressure.ndim == 3:
            balloon_pressure = balloon_pressure[:, cone_index, :]
        balloon_pressure = _check_complex(balloon_pressure,
                                          (freqs.size, balloon_dirs.shape[0]),
                                          "cone balloon pressure")
        if stored_native:
            balloon_pressure = _converted(balloon_pressure, freqs)
        dirs.append(balloon_dirs)
        pressure_parts.append(balloon_pressure)
        balloon_n = int(balloon_dirs.shape[0])
    layout = None
    if balloon_n:
        layout = ((observation or {}).get("balloon_layout")
                  or str((fields.get("meta") or {}).get("balloon_layout") or "") or None)
    tags_declared = sorted({int(t) for t in (source_tags or tags)})
    identity = {
        "identity_id": None,
        "box": str(box),
        "box_parameters": _box_parameters(box_parameters),
        "driver_id": driver_id,
        "cabinet_mesh_sha256": cabinet_mesh_sha256,
        "cabinet_geometry_recipe": (dict(cabinet_geometry_recipe)
                                    if cabinet_geometry_recipe else None),
        "source_tags": tags_declared,
        "component_channel_tag": int(cone_channel_tag),
        "port_channel_tag": int(port_channel_tag),
        "throat_channel_tag": int(throat_channel_tag),
        "source_motion": str(source_motion),
        "termination": str(termination),
        "grid_id": grid_id,
        "n_frequencies": int(freqs.size) if n_frequencies is None else int(n_frequencies),
        "frequency_grid_sha256": (frequency_grid_sha256
                                  if frequency_grid_sha256 else _sha_array(freqs)),
        "observation": dict(observation or {"distance_m": distance_m,
                                            "n_angles": int(angles.size),
                                            "balloon_n": balloon_n}),
        "frame_origin_policy": str(frame_origin_policy),
        "verified_by": "cabinet_only_solve",
    }
    producer = {
        "kind": "cabinet_only_solve",
        "channel_tags": tags,
        "cone_channel_tag": int(cone_channel_tag),
        "port_channel_tag": int(port_channel_tag),
        "throat_channel_tag": int(throat_channel_tag),
        "port_present": port_index is not None,
        "port_note": ("the port channel (tag 4) is preserved in provenance only; it is not added "
                      "into the cone trace, so no port radiation is claimed"),
        "stored_native": bool(stored_native),
        "impedance_present": fields.get("impedance") is not None,
    }
    prepared = _make_component(
        role=role, freqs_hz=freqs, dirs_xyz=np.vstack(dirs),
        pressure_pa=np.concatenate(pressure_parts, axis=1),
        distance_m=float(distance_m if distance_m is not None else 10.0),
        origin_xyz=origin_xyz_m, origin_policy=ORIGIN_POLICY_META,
        h_n=int(angles.size), v_n=int(angles.size), balloon_n=balloon_n,
        h_angles_deg=angles, v_angles_deg=angles, balloon_dirs=balloon_dirs,
        balloon_layout=layout,
        source={"kind": "cabinet_only_solve", "box": str(box),
                "excitation": f"channel_tag_{cone_channel_tag}"},
        conversion=conversion,
        geometry_digest=str(geometry_digest or cabinet_mesh_sha256
                            or cabinet_geometry_id(box=str(box),
                                                   box_parameters=_box_parameters(box_parameters),
                                                   cabinet_mesh_sha256=cabinet_mesh_sha256,
                                                   recipe=cabinet_geometry_recipe)),
        design_hash=design_hash, box=str(box), driver_id=driver_id, producer=producer,
        warnings=list(warnings), per_input=per_input, reference=reference,
        origin_kind=origin_kind, independent_cabinet_field=True, prototype=True,
        cabinet_identity=identity)
    prepared["artifact"]["angular_sampling"] = ANGULAR_SAMPLING_ID
    return prepared


def preview_for_case(case_dir: Any, *, point: Any = None, detail: str = "preview",
                     horn_translation_m: Any = None, root: Any = ".",
                     runs_root: Any = None, cabinet_translation_m: Any = None,
                     include_fields: bool = False, artifact_ref: str | None = None,
                     inventory: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """High-level preview for an existing installed case (GUI/CLI entry point).

    Resolves the case, its **exactly bound** standalone horn response and a registered cabinet
    field for the case's box.  A missing/ambiguous horn field or a missing cabinet field is a
    structured refusal; no substitution is ever silent.

    The cabinet pose follows the artifact's declared ``origin_kind`` (baffle frame → case frame
    origin, driver centre → ``case["cone_center_m"]``); any other kind needs an explicit
    ``cabinet_translation_m``.  The observation grid is the installed case's own grid when
    ``fields.npz`` exists (cuts only when the cabinet component has no balloon).

    Returns a **strictly JSON-serialisable** dict: no ndarray, complex or NaN/Inf.  The raw array
    handle stays behind ``include_fields=True`` (Python-only, for tools/tests, never for the GUI).

    ``inventory`` may be a previous :func:`inventory_components` result (the parent wrapper already
    calls it once); ``artifact_ref`` selects one exact cabinet artifact when the registry holds
    several identity-matching candidates.
    """
    started = time.perf_counter()
    root_p = Path(root).resolve()
    runs_p = Path(runs_root).resolve() if runs_root is not None \
        else HA.default_runs_root().resolve()
    roots = _approved_roots(root_p, runs_p)
    case_path = _resolve_under(roots, Path(case_dir) / "case.json", "case.json")
    case = _read_json_bounded(case_path, limit=_MAX_CASE_JSON_BYTES, what="case.json")
    case_root = Path(case_dir).resolve()
    fields_present = (case_root / "fields.npz").is_file()
    design_hash = str(case.get("design_hash") or "")
    base = {
        "provider": "component_preview",
        "policy_id": ASSEMBLY_PREVIEW_POLICY_ID,
        "fidelity": ASSEMBLY_PREVIEW_FIDELITY,
        "solver_called": False,
        "case": {"path": _relative(case_root, roots), "design_hash": design_hash,
                 "box": case.get("box"), "status": case.get("status"),
                 "frame_origin_m": case.get("frame_origin_m"),
                 "distance_m": case.get("distance_m"),
                 "cone_center_m": case.get("cone_center_m"),
                 "horn_translation_m": case.get("horn_translation_m"),
                 "fields_present": fields_present},
        "installed_replay_available": bool(fields_present and
                                           str(case.get("status")) == "solved"),
    }

    def finish(payload: dict) -> dict:
        ready = _jsonable({**payload,
                           "timing_ms": {"total": round((time.perf_counter() - started) * 1e3, 3)}})
        try:
            json.dumps(ready, allow_nan=False)
        except (TypeError, ValueError) as exc:      # pragma: no cover - contract guard
            raise _refuse("REFUSED_MALFORMED_FIELD",
                          f"preview result is not JSON-serialisable: {exc}",
                          "report this as a defect; the preview contract is JSON-safe") from None
        return ready

    if not design_hash:
        return finish({**base, "ok": False,
                       "refusal": {"code": "REFUSED_MALFORMED_FIELD",
                                   "message": "case.json has no design_hash",
                                   "remedy": "select a solved installed case"}})

    binding = _horn_binding(root_p, runs_p, roots, case_dir=case_root, design_hash=design_hash)
    if binding.get("reason") == "ambiguous_component":
        return finish({**base, "ok": False,
                       "refusal": {"code": "REFUSED_AMBIGUOUS_COMPONENT",
                                   "message": ("several differing standalone responses exist for "
                                               f"design {design_hash} and the case's run record "
                                               "does not pin one"),
                                   "remedy": "re-solve/repin the case, or pass an exact "
                                             "response_path"},
                       "candidates": binding.get("candidates")})
    if not binding.get("ok"):
        return finish({**base, "ok": False,
                       "refusal": {"code": "REFUSED_MISSING_SOURCE",
                                   "message": str(binding.get("reason") or "no standalone horn "
                                                  "response"),
                                   "remedy": "solve the design or pass an existing standalone "
                                             "response"}})
    try:
        horn = prepare_horn_component(case_dir=case_root, design_hash=design_hash,
                                      runs_root=runs_p, root=root_p)
    except AssemblyRefusal as exc:
        return finish({**base, "ok": False, "refusal": exc.as_dict()})
    if horn.get("file_sha256") != binding.get("file_sha256"):
        return finish({**base, "ok": False,
                       "refusal": {"code": "REFUSED_AMBIGUOUS_COMPONENT",
                                   "message": ("the bound response changed while being read "
                                               f"({binding.get('file_sha256')} -> "
                                               f"{horn.get('file_sha256')})"),
                                   "remedy": "retry; a concurrent writer is replacing the response"}})
    # The occurrence binding pins the response file, not the installed solve's mesh.  Disclose the
    # mesh-lineage relation explicitly; never call it installed mesh identity.
    binding = dict(binding)
    binding["mesh_lineage"] = _horn_mesh_lineage(binding, horn, case)

    inventory = inventory or inventory_components(
        root=root_p, design_hash=design_hash, case_dir=case_root, runs_root=runs_p,
        artifact_ref=artifact_ref)
    cabinet_row = inventory["cabinet"]
    if not cabinet_row.get("available"):
        return finish({**base, "ok": False,
                       "refusal": cabinet_row["refusal"],
                       "horn": inventory["horn"],
                       "inventory": inventory,
                       "piston_fallback": inventory["piston_fallback"],
                       "component_binding": binding,
                       "warnings": ["no independent complex cabinet field for this box: a "
                                    "coherent preview is refused rather than imputing cabinet "
                                    "phase"]})

    manifest = cabinet_row["matched"]
    match_path = Path(str(manifest.get("manifest_path") or "")) if manifest.get("manifest_path") \
        else None
    if match_path is None or not match_path.is_file():
        return finish({**base, "ok": False,
                       "refusal": {"code": "REFUSED_MISSING_SOURCE",
                                   "message": f"matched manifest {manifest.get('path')!r} is not "
                                              "readable",
                                   "remedy": "re-scan the component artifact registry"}})
    try:
        woofer = load_component_artifact(match_path, root=root_p, runs_root=runs_p)
    except AssemblyRefusal as exc:
        return finish({**base, "ok": False, "refusal": exc.as_dict(),
                       "inventory": inventory})
    # Re-verify the *loaded* identity/bytes (the registry row is not trusted after selection).
    try:
        loaded_findings = _verify_loaded_cabinet_identity(woofer, cabinet_row["identity"]["required"])
    except AssemblyRefusal as exc:
        return finish({**base, "ok": False, "refusal": exc.as_dict(),
                       "inventory": inventory, "component_binding": binding})
    binding = dict(binding)
    binding["cabinet_identity_findings"] = loaded_findings
    binding["cabinet_file_sha256"] = woofer.get("file_sha256")

    translation = horn_translation_m if horn_translation_m is not None \
        else case.get("horn_translation_m")
    if translation is None:
        return finish({**base, "ok": False,
                       "refusal": {"code": "REFUSED_POSE",
                                   "message": "the case declares no horn_translation_m and none "
                                              "was given",
                                   "remedy": "pass horn_translation_m explicitly"}})
    try:
        translation = [float(v) for v in translation]
        woofer_translation, pose_policy = _cabinet_pose(
            case, woofer, cabinet_translation_m=cabinet_translation_m)
    except AssemblyRefusal as exc:
        return finish({**base, "ok": False, "refusal": exc.as_dict(),
                       "component_binding": binding})

    try:
        observation = _installed_case_observation(case_root,
                                                  balloon=bool(woofer.get("balloon_n")),
                                                  case=case)
    except AssemblyRefusal as exc:
        # A case that HAS stored fields never silently falls back to the horn grid.
        return finish({**base, "ok": False, "refusal": exc.as_dict(),
                       "component_binding": binding})
    if observation is None:
        observation_source = "horn_component"          # the case carries no stored fields
    else:
        observation_source = observation["source"]
    try:
        base_point = replay.point_from_dict(point) if isinstance(point, Mapping) else point
        result = evaluate_components(
            {"horn": horn, "woofer": woofer},
            {"horn": {"translation_m": translation},
             "woofer": {"translation_m": woofer_translation}},
            frame_origin_m=[float(v) for v in (case.get("frame_origin_m") or (0.0, 0.0, 0.0))],
            observation_distance_m=float(case.get("distance_m") or 10.0),
            point=base_point if base_point is not None else replay.default_point(),
            detail=detail, observation=observation, include_fields=include_fields)
    except AssemblyRefusal as exc:
        return finish({**base, "ok": False, "refusal": exc.as_dict(),
                       "component_binding": binding})
    result["case"] = base["case"]
    result["installed_replay_available"] = base["installed_replay_available"]
    result["pose_policy"] = pose_policy
    result["component_binding"] = binding
    result["observation_source"] = observation_source
    result["warnings"].append(
        "no installed-cabinet placement has been validated: the cabinet pose follows the "
        "artifact's declared origin kind and the horn uses the case's declared translation")
    lineage = binding["mesh_lineage"]
    if lineage["disclosed_difference"]:
        result["warnings"].append(
            "mesh lineage: the preview horn is NOT the installed reference's mesh: "
            + "; ".join(lineage["disclosed_difference"])
            + ". Directivity/phase differences therefore include a mesh-lineage/resolution "
              "difference, not only installation physics")
    result["summary"] = _preview_summary(result)
    if include_fields:
        # Python-only handle: raw arrays and the installed_replay context (never JSON).
        result["json_safe"] = False
        return result
    result["json_safe"] = True
    return finish(result)


def fit_preview_for_case(case_dir: Any, *, point: Any = None, budget: int = 240,
                         root: Any = ".", runs_root: Any = None,
                         cabinet_translation_m: Any = None,
                         horn_translation_m: Any = None,
                         slopes: Sequence[str] = ("LR2", "LR4", "LR8"),
                         xo_candidates: Sequence[float] | None = None) -> dict[str, Any]:
    """Bounded CPU "find better settings" on the preview context (Python API; JSON-safe).

    Reuses :func:`preview_for_case` (so the component binding, poses, observation grid and policy
    are identical) and then :func:`hornlab_search.system.installed_replay.fit_search` on the
    returned ``replay_context``.  Nothing is applied and no solver/job is called: the caller
    decides.  The returned dict is JSON-safe; the raw arrays stay behind
    ``preview_for_case(..., include_fields=True)``.
    """
    started = time.perf_counter()
    if not (isinstance(budget, (int, float)) and math.isfinite(float(budget))
            and 1 <= int(budget) <= MAX_FIT_BUDGET):
        raise _refuse("REFUSED_RANGE",
                      f"fit budget {budget!r} must be an integer in [1, {MAX_FIT_BUDGET}]",
                      "pass a bounded budget")
    budget = int(budget)
    raw = preview_for_case(case_dir, point=point, detail="preview", root=root,
                           runs_root=runs_root, horn_translation_m=horn_translation_m,
                           cabinet_translation_m=cabinet_translation_m, include_fields=True)
    if not raw.get("ok") or "replay_context" not in raw:
        return _jsonable({k: raw.get(k) for k in
                          ("ok", "provider", "policy_id", "fidelity", "refusal", "case",
                           "component_binding", "warnings", "observation", "level")}
                         | {"fit": None,
                            "reason": ("no preview to fit: the preview was refused or carries no "
                                       "replay-compatible H/V observation grid")})
    frequency = raw.get("frequency") or {}
    if not frequency.get("native_support_qualified", frequency.get("all_native")):
        # Interpolation must not satisfy the native support gate: the fit would rank
        # interpolated fields.  Refuse explicitly rather than return a diagnostic-only ranking.
        return _jsonable({
            "ok": False,
            "provider": "component_preview_fit",
            "policy_id": ASSEMBLY_PREVIEW_POLICY_ID,
            "fidelity": ASSEMBLY_PREVIEW_FIDELITY,
            "installed_pass_badge": False,
            "solver_called": False,
            "fit": None,
            "frequency": frequency,
            "refusal": {
                "code": "REFUSED_NATIVE_SUPPORT",
                "message": ("native frequency support is not qualified: "
                            f"{frequency.get('per_role_non_native')} interpolated sample(s) "
                            f"(max bracket {frequency.get('max_bracket_oct')} oct); a fit must not "
                            "rank interpolated fields"),
                "remedy": ("request a native frequency grid shared by both components, or import "
                           "a cabinet field on the horn's native frequencies"),
            },
            "component_binding": raw.get("component_binding"),
            "warnings": list(raw.get("warnings") or []),
            "timing_ms": {"total": round((time.perf_counter() - started) * 1e3, 3)},
        })
    point_obj = (replay.point_from_dict(point) if isinstance(point, Mapping) else point)
    if point_obj is None:
        point_obj = replay.point_from_dict(replay.default_point())
    try:
        fit = replay.fit_search(raw["replay_context"], point_obj, budget=budget, slopes=slopes,
                                xo_candidates=xo_candidates)
    except replay.ReplayRefusal as exc:
        return _jsonable({"ok": False, "refusal": exc.as_dict(), "fit": None})
    except Exception as exc:                     # noqa: BLE001 - typed report, not a crash
        return _jsonable({"ok": False,
                          "refusal": {"code": "REFUSED_FIT_FAILED",
                                      "message": f"{type(exc).__name__}: {exc}",
                                      "remedy": "run the preview separately and report this"},
                          "fit": None})
    return _jsonable({
        "ok": True,
        "provider": "component_preview_fit",
        "policy_id": ASSEMBLY_PREVIEW_POLICY_ID,
        "fidelity": ASSEMBLY_PREVIEW_FIDELITY,
        "installed_pass_badge": False,
        "solver_called": False,
        "fit": fit,
        "point_digest": raw.get("point_digest"),
        "level": raw.get("level"),
        "observation": raw.get("observation"),
        "component_binding": raw.get("component_binding"),
        "mesh_lineage": raw["component_binding"]["mesh_lineage"]
        if raw.get("component_binding") else None,
        "warnings": list(raw.get("warnings") or [])
        + ["fit_search searched the preview context and verified the winner on its 25 tolerance "
           "corners; nothing was applied and this is not an installed result"],
        "timing_ms": {"total": round((time.perf_counter() - started) * 1e3, 3)},
    })


def preview_for_draft(root: Any = ".", draft: Any = None, *, point: Any = None,
                      detail: str = "preview", expected: Mapping[str, Any] | None = None,
                      runs_root: Any = None, artifact_ref: str | None = None,
                      cabinet_translation_m: Any = None,
                      include_fields: bool = False) -> dict[str, Any]:
    """CPU draft preview with the same semantics as the GUI ``_preview_draft`` (no GUI import).

    ``draft`` = ``{clone_ref | run + design | design_hash, box, model?, grid?, placement?}`` with
    ``placement`` = ``{"kind": "flush"}``, ``{"kind": "offset", "pose_offset_mm": [dx,dy,dz]}`` or
    ``{"kind": "spacing", "spacing_mm": .., "projection_mm": ..}``.  Resolution uses the existing
    production helpers only (:func:`speaker_solve.resolve_case`,
    :func:`installed_session.select_assembly`, :func:`speaker_solve.read_mesh`/
    ``nominal_translation_m``, :func:`speaker_fitness.spacing_pose_offset_from_mesh`).  The horn
    component is bound exactly, the cabinet identity is resolved from the case (clone) or the
    authoritative box definition, and the cabinet artifact is re-verified after loading.

    Returns a strictly JSON-serialisable dict with ``draft``/``selection``/``pose``/
    ``identity`` (``draft_digest``, ``scene_digest``, ``horn_file_sha256``,
    ``cabinet_file_sha256``)/``warnings``/``solver_called=False``.  ``expected`` is checked
    against the current identity and refuses ``REFUSED_STALE``.
    """
    from hornlab_search.search import speaker_fitness as SF
    from hornlab_search.system import installed_session as S
    from hornlab_search.system import speaker_solve as ss

    started = time.perf_counter()
    root_p = Path(root).resolve()
    runs_p = Path(runs_root).resolve() if runs_root is not None else (root_p / "runs").resolve()
    roots = _approved_roots(root_p, runs_p)
    base: dict[str, Any] = {
        "provider": "component_preview_draft",
        "policy_id": ASSEMBLY_PREVIEW_POLICY_ID,
        "fidelity": ASSEMBLY_PREVIEW_FIDELITY,
        "solver_called": False,
    }

    def finish(payload: dict) -> dict:
        ready = _jsonable({**payload,
                           "timing_ms": {"total": round((time.perf_counter() - started) * 1e3, 3)}})
        json.dumps(ready, allow_nan=False)
        return ready

    def refuse(code: str, message: str, remedy: str, **extra) -> dict:
        return finish({**base, "ok": False,
                       "refusal": {"code": code, "message": message, "remedy": remedy},
                       **extra})

    if not isinstance(draft, Mapping) or not draft:
        return refuse("REFUSED_RANGE", "draft must be a non-empty object",
                      "send the draft fields from the workspace controls")
    draft = dict(draft)
    box = str(draft.get("box") or "")
    if box not in ss.BOXES:
        return refuse("REFUSED_DESIGN", f"box {box!r} is not supported",
                      f"choose one of {sorted(ss.BOXES)}")
    model = str(draft.get("model") or "full")
    if model not in ("full", "half"):
        return refuse("REFUSED_DESIGN", "model must be 'full' or 'half'",
                      "use model='full' or 'half'")
    grid = str(draft.get("grid") or "search")
    if grid not in ss.INSTALLED_GRID_NAMES:
        return refuse("REFUSED_DESIGN", f"grid must be one of {list(ss.INSTALLED_GRID_NAMES)}",
                      "choose a declared installed frequency grid")
    placement = draft.get("placement") or {"kind": "flush"}
    if not isinstance(placement, Mapping) or str(placement.get("kind") or "flush") not in (
            "flush", "offset", "spacing"):
        return refuse("REFUSED_POSE",
                      "placement must be {kind: flush|offset|spacing, ...}",
                      "send the placement controls from the workspace")

    # ---- source (clone case / run+design / bare design hash) -------------------------------
    clone_case: Path | None = None
    if draft.get("clone_ref"):
        raw = str(draft["clone_ref"])
        candidate = Path(raw)
        if candidate.suffix == ".json" and candidate.name == "case.json":
            candidate = candidate.parent
        try:
            clone_case = _resolve_under(roots, candidate, "clone_ref")
        except AssemblyRefusal as exc:
            return refuse(exc.code, exc.message,
                          "pass a case directory under the project root, or run + design")
        if not (clone_case / "case.json").is_file():
            return refuse("REFUSED_MISSING_SOURCE",
                          f"clone_ref {raw!r} is not an installed case directory",
                          "pass run + design, or a case directory containing case.json")
        source: Any = clone_case
    elif draft.get("run") and draft.get("design"):
        source = (str(runs_p / str(draft["run"])), str(draft["design"]))
    elif draft.get("design_hash"):
        source = str(draft["design_hash"])
    else:
        return refuse("REFUSED_MISSING_SOURCE",
                      "a draft source is required: clone_ref, run + design, or design_hash",
                      "pick an exact saved horn occurrence")
    try:
        resolved = ss.resolve_case(source, box, runs_root=runs_p)
    except ss.DesignResolutionError as exc:
        return refuse("REFUSED_DESIGN", str(exc),
                      "pick an exact saved horn occurrence and a supported cabinet")
    except (OSError, ValueError) as exc:
        return refuse("REFUSED_DESIGN", f"{type(exc).__name__}: {exc}",
                      "pick an exact saved horn occurrence")
    record: dict = {}
    if resolved.case_json is not None:
        record = _read_json_optional(Path(resolved.case_json)) or {}

    # ---- horn mesh for the placement axis --------------------------------------------------
    horn_mesh: Path | None = None
    pose_record = record.get("pose") if isinstance(record.get("pose"), Mapping) else {}
    raw_mesh = pose_record.get("horn_mesh_path") if isinstance(pose_record, Mapping) else None
    if isinstance(raw_mesh, str) and raw_mesh:
        candidate = Path(raw_mesh)
        if not candidate.is_absolute():
            candidate = root_p / candidate
        if not candidate.is_file():
            # Never substitute the run's stored mesh: it is a fundamental-domain search mesh, and
            # read as a whole horn it moves the placement silently (156 mm on 40a696512195).
            return refuse("REFUSED_SOURCE_DATA",
                          f"the horn mesh this case was placed with is missing: {candidate}",
                          "restore that mesh, or prepare geometry (CPU) again")
        horn_mesh = candidate
    if horn_mesh is None and resolved.stored_mesh is not None:
        candidate = Path(resolved.stored_mesh)
        if candidate.is_file():
            horn_mesh = candidate
    if horn_mesh is None:
        return refuse("REFUSED_SOURCE_DATA",
                      "no horn mesh is available to resolve the placement axis",
                      "prepare geometry (CPU) first, then preview the draft")

    # ---- placement -> additive solver offset -----------------------------------------------
    kind = str(placement.get("kind") or "flush")
    offset = None
    try:
        if kind == "offset":
            raw = placement.get("pose_offset_mm")
            if not (isinstance(raw, (list, tuple)) and len(raw) == 3):
                raise ss.DesignResolutionError("placement.pose_offset_mm must be [dx, dy, dz] mm")
            offset = tuple(ss.normalise_pose_offset(tuple(float(v) for v in raw)))
        elif kind == "spacing":
            spacing = _finite_float(placement.get("spacing_mm", 220.0), "spacing_mm")
            projection = _finite_float(placement.get("projection_mm", 80.0), "projection_mm")
            quadrants = None
            stored_mesh = Path(resolved.stored_mesh) if resolved.stored_mesh else None
            if stored_mesh is None or horn_mesh != stored_mesh:
                mesh_cfg = getattr(getattr(resolved, "cfg", None), "mesh", None)
                declared = getattr(mesh_cfg, "quadrants", None)
                quadrants = str(declared) if declared else None
            offset = tuple(SF.spacing_pose_offset_from_mesh(
                horn_mesh, box, spacing_mm=spacing, projection_mm=projection,
                quadrants=quadrants))
    except (ss.DesignResolutionError, AssemblyRefusal) as exc:
        return refuse("REFUSED_POSE", str(exc), "fix the placement controls")
    try:
        selection = S.select_assembly(source, box=box, model=model, pose_offset_mm=offset,
                                      horn_mesh=horn_mesh, runs_root=runs_p)
    except S.SessionRefusal as exc:
        refusal = exc.as_dict()
        return finish({**base, "ok": False, "refusal": refusal})
    except (ss.DesignResolutionError, OSError, ValueError) as exc:
        return refuse("REFUSED_DESIGN", f"{type(exc).__name__}: {exc}",
                      "pick an exact saved horn occurrence and a supported cabinet")

    points = ss.read_mesh(horn_mesh)[0]
    nominal_m = [float(v) for v in ss.nominal_translation_m(points, selection.box)]
    pose = selection.pose if isinstance(selection.pose, Mapping) else None
    if pose and isinstance(pose.get("translation_mm"), (list, tuple)) \
            and len(pose.get("translation_mm")) == 3:
        horn_translation = [float(v) * 1e-3 for v in pose["translation_mm"]]
        frame_origin = [0.0, float(nominal_m[1]), 0.0]
        pose_out = dict(pose)
    else:
        offset_m = [float(v) * 1e-3 for v in selection.pose_offset_mm]
        horn_translation = [nominal_m[i] + offset_m[i] for i in range(3)]
        recorded_origin = record.get("frame_origin_m")
        frame_origin = ([float(v) for v in recorded_origin]
                        if isinstance(recorded_origin, (list, tuple)) and len(recorded_origin) == 3
                        else [0.0, float(nominal_m[1]), 0.0])
        pose_out = {"translation_mm": [v * 1e3 for v in horn_translation],
                    "pose_source": selection.pose_source,
                    "pose_offset_mm": [float(v) for v in selection.pose_offset_mm]}
    distance = float(record.get("distance_m") or 10.0) if record else 10.0

    # ---- components (exact horn binding, exact cabinet identity) ---------------------------
    case_for_identity = (clone_case if (clone_case is not None
                                        and str(record.get("box") or "") == selection.box)
                         else None)
    inventory = inventory_components(root=root_p, design_hash=selection.design_hash,
                                     case_dir=case_for_identity, box=selection.box,
                                     runs_root=runs_p, artifact_ref=artifact_ref)
    cabinet_row = inventory.get("cabinet") or {}
    if not inventory.get("horn", {}).get("available"):
        return finish({**base, "ok": False,
                       "refusal": inventory.get("horn", {}).get("refusal") or {
                           "code": "REFUSED_NO_STANDALONE_HORN_FIELD",
                           "message": "no eligible standalone horn response exists for this "
                                      "occurrence",
                           "remedy": "solve the horn or choose a saved design with a standalone "
                                     "response"},
                       "inventory": inventory, "draft": draft})
    if not cabinet_row.get("usable_for_coherent_sum") or not cabinet_row.get("matched"):
        return finish({**base, "ok": False,
                       "refusal": cabinet_row.get("refusal") or {
                           "code": REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD,
                           "message": "no matching independent complex cabinet field is "
                                      "registered",
                           "remedy": "prepare a cabinet-only reference artifact for this exact "
                                     "box"},
                       "inventory": inventory, "draft": draft})
    matched = cabinet_row["matched"]
    manifest_path = Path(str(matched.get("manifest_path") or ""))
    try:
        horn = prepare_horn_component(case_dir=clone_case, design_hash=selection.design_hash,
                                      root=root_p, runs_root=runs_p)
        woofer = load_component_artifact(manifest_path, root=root_p, runs_root=runs_p)
        required, _required_source, identity_problems = _required_cabinet_identity(
            case=(_read_json_bounded(case_for_identity / "case.json",
                                     limit=_MAX_CASE_JSON_BYTES, what="case.json")
                  if case_for_identity is not None else None),
            box=selection.box, driver_id=None)
        if identity_problems or required is None:
            raise _refuse("REFUSED_CABINET_IDENTITY",
                          "; ".join(identity_problems) or "cabinet identity unresolved",
                          "fix the draft box/identity")
        identity_findings = _verify_loaded_cabinet_identity(woofer, required)
    except AssemblyRefusal as exc:
        return finish({**base, "ok": False, "refusal": exc.as_dict(), "draft": draft,
                       "inventory": inventory})

    # ---- placement of the cabinet component per its declared origin kind -------------------
    try:
        woofer_translation, cabinet_pose_policy = _cabinet_pose(
            {"cone_center_m": [0.0, float(ss.BOXES[selection.box]["driver_y_m"]), 0.0]},
            woofer, cabinet_translation_m=cabinet_translation_m)
    except AssemblyRefusal as exc:
        return finish({**base, "ok": False, "refusal": exc.as_dict(), "draft": draft})

    observation = {
        "source": "cabinet_component_grid",
        "dirs_xyz": woofer["dirs_xyz"],
        "h_angles_deg": woofer.get("h_angles_deg"),
        "v_angles_deg": woofer.get("v_angles_deg"),
        "balloon_dirs": woofer.get("balloon_dirs"),
        "balloon_layout": woofer.get("balloon_layout"),
        "h_n": woofer.get("h_n"), "v_n": woofer.get("v_n"),
        "balloon_n": woofer.get("balloon_n"), "freqs_hz": None,
    }
    identity = {
        "draft_digest": contracts.domain_sha16("system.component_draft_v1", {
            "design_hash": selection.design_hash, "box": selection.box, "model": selection.model,
            "grid": grid, "placement": _jsonable(placement),
            "pose_offset_mm": [float(v) for v in selection.pose_offset_mm],
            "horn_translation_m": horn_translation, "frame_origin_m": frame_origin,
            "distance_m": distance,
            "source": (str(source) if not isinstance(source, (tuple, list))
                       else [str(v) for v in source]),
        }),
        "design_hash": selection.design_hash, "box": selection.box, "model": selection.model,
        "grid": grid, "pose_offset_mm": [float(v) for v in selection.pose_offset_mm],
        "cabinet_pose_policy": cabinet_pose_policy,
        "horn_translation_m": horn_translation, "frame_origin_m": frame_origin,
        "distance_m": distance,
        "horn_component_id": horn["component_id"],
        "horn_file_sha256": horn.get("file_sha256"),
        "cabinet_component_id": woofer["component_id"],
        "cabinet_file_sha256": woofer.get("file_sha256"),
        "cabinet_geometry_digest": woofer.get("artifact", {}).get("geometry_digest"),
        "cabinet_identity_findings": identity_findings,
        "policy_id": ASSEMBLY_PREVIEW_POLICY_ID,
    }
    identity["scene_digest"] = contracts.domain_sha16("system.component_scene_v1", identity)
    if isinstance(expected, Mapping):
        for key in ("draft_digest", "horn_file_sha256", "cabinet_file_sha256", "scene_digest"):
            want = expected.get(key)
            have = identity.get(key)
            if want and have is not None and want != have:
                return finish({**base, "ok": False,
                               "refusal": {"code": "REFUSED_STALE",
                                           "message": f"{key} no longer matches the current "
                                                      "draft/components",
                                           "remedy": "reopen or re-review the draft; do not apply "
                                                     "saved settings silently"},
                               "identity": identity, "draft": draft})

    try:
        base_point = replay.point_from_dict(point) if isinstance(point, Mapping) else point
        result = evaluate_components(
            {"horn": horn, "woofer": woofer},
            {"horn": {"translation_m": horn_translation},
             "woofer": {"translation_m": woofer_translation}},
            frame_origin_m=frame_origin, observation_distance_m=distance,
            point=base_point if base_point is not None else replay.default_point(),
            detail=detail, observation=observation, include_fields=include_fields)
    except AssemblyRefusal as exc:
        return finish({**base, "ok": False, "refusal": exc.as_dict(), "draft": draft,
                       "identity": identity})
    result["draft"] = _jsonable(draft)
    result["draft_provider"] = "component_preview_draft"
    try:
        result["selection"] = selection.to_dict()
    except (AttributeError, TypeError):
        result["selection"] = _jsonable(getattr(selection, "__dict__", {}))
    if not isinstance(result.get("selection"), dict):
        result["selection"] = {}
    result["pose"] = _jsonable(pose_out)
    result["horn_translation_m"] = [float(v) for v in horn_translation]
    result["frame_origin_m"] = [float(v) for v in frame_origin]
    result["identity"] = identity
    result["draft_digest"] = identity["draft_digest"]
    result["scene_digest"] = identity["scene_digest"]
    result["installed_replay_available"] = True
    result["warnings"] = list(result.get("warnings") or []) + [
        "draft preview: an approximate isolated-field assembly, not an installed solve; no pass "
        "badge is implied"]
    if include_fields:
        result["json_safe"] = False
        return result
    result["json_safe"] = True
    return finish(result)


def _preview_summary(result: Mapping[str, Any]) -> dict[str, Any]:
    """Flat scalar view of the same metrics (additive; the structured block is unchanged)."""
    metrics = result.get("metrics") or {}

    def value(name: str):
        row = metrics.get(name)
        return None if not isinstance(row, Mapping) else row.get("value_db")

    return {
        "seated_loss_db": value("seated_loss"),
        "on_axis_ripple_db": value("on_axis_ripple"),
        "vertical_drop_db": value("vertical_drop"),
        "gate_verdict": (result.get("gate") or {}).get("verdict"),
        "tolerance_status": (result.get("tolerance") or {}).get("status"),
        "balloon_available": (result.get("observation") or {}).get("balloon_available"),
        "calibrated": (result.get("level") or {}).get("calibrated"),
        "combine_used": (result.get("level") or {}).get("combine_used"),
    }
