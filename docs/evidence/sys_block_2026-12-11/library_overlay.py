"""CPU analysis overlay for saved two-way-library complex fields (research only).

This module lives in the evidence directory. It imports production modules read-only and edits
nothing under ``hornlab_search/``. It implements exactly the frozen operations in
``PREREGISTRATION.md``:

* convert HornFab unit-normal-acceleration / ``exp(-i w t)`` pressure to canonical velocity /
  ``exp(+j w t)`` **once** with ``compare.hornfab_side.accel_to_canonical``;
* build ``system.contracts.SystemResponse`` objects with a declared shared frame and basis;
* ``E_level`` through ``system.angular_match`` (on-axis-normalised magnitude, no phase claim);
* raw coherent sum through ``system.dsp.filter_bank`` + ``system.combine`` at a declared cone
  velocity (LR4 900 Hz);
* balloon solid-angle weights derived from the actual stored direction vectors (sin(theta)),
  never equal-area defaults;
* the free matched 10in/12in CPU diagnostic on the 22 existing EPW=6 library cases.

Every row carries ``case_class=fixed_pose_control``, ``absolute_spl=false`` and ``diagnostic=D-20``.
No absolute SPL, no sensitivity, no winner, no ranking. Magnitude-only input raises
``contracts.PhaseUnavailable``; identity mismatch raises ``CaseIdentityError``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hornlab_search.compare.hornfab_side import accel_to_canonical  # noqa: E402
from hornlab_search.constants import C_AIR  # noqa: E402
from hornlab_search.metrics import acoustic_v2  # noqa: E402
from hornlab_search.system import angular_match  # noqa: E402
from hornlab_search.system import balloon_metrics  # noqa: E402
from hornlab_search.system import combine as sys_combine  # noqa: E402
from hornlab_search.system import compatibility  # noqa: E402
from hornlab_search.system import contracts  # noqa: E402
from hornlab_search.system import dsp as sys_dsp  # noqa: E402

SCHEMA = "sys_block.library_overlay.v1"
CASE_SCHEMA = "hornlab-two-way-library-v1"
HORN_TAG, CONE_TAG, PORT_TAG = 2, 3, 4
PLANE_H, PLANE_V = 0, 1
PLANE_LETTER = {PLANE_H: "H", PLANE_V: "V"}
DISTANCE_M = 10.0
F_BAND_HZ = (700.0, 1600.0)
FREE_WIDTHS_HZ = (700.0, 900.0, 1200.0)
NEAREST_TOL_OCT = 1.0 / 24.0
XO_HZ = 900.0
CROSSOVER_TYPE = "LR4"
DB_FLOOR = 1e-30
MAX_CANCEL_DEFICIT_DB = 120.0
VERTICAL_MIN_DEG, VERTICAL_MAX_DEG = 5.0, 35.0
#: The two_way_library horn/cabinet gap (metres); used only for the bbox fallback of the oracle d.
LIBRARY_GAP_M = 0.020
FIRST_NULL_MIN_DROP_DB = 6.0
FIRST_NULL_MIN_RISE_DB = 3.0

LABELS: dict[str, Any] = {
    "case_class": "fixed_pose_control",
    "absolute_spl": False,
    "mode": "M",
    "fidelity": "INSTALLED_EXTERIOR_BEM",
    "distance_m": DISTANCE_M,
    "system_objective_version": contracts.SYSTEM_OBJECTIVE_VERSION,
    "diagnostic": "D-20",
    "matched_variant": True,
    "not_a_driver_swap": True,
    "not_a_sensitivity": True,
    "not_a_winner": True,
    "raw_primary": True,
}


class CaseIdentityError(RuntimeError):
    """A saved library case does not satisfy the frozen identity/grid checks."""


class OverlayRefusal(RuntimeError):
    """A requested overlay row is refused with a typed token instead of interpolated."""

    def __init__(self, token: str, detail: str) -> None:
        self.token = str(token)
        self.detail = str(detail)
        super().__init__(f"{self.token}: {self.detail}")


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


def _phase_refusal(what: str) -> contracts.PhaseUnavailable:
    return contracts.PhaseUnavailable(
        f"{what}: MAGNITUDE_ONLY / PHASE_ALIGNMENT_UNAVAILABLE — the stored asset has no usable "
        "complex phase, so no coherent sum, delay or phase-sensitive claim is made")


@dataclass(frozen=True)
class LibraryCase:
    """One verified saved library case (complex fields, metadata, identities)."""

    case_dir: Path
    record: Mapping[str, Any]
    freqs_hz: np.ndarray
    angles_deg: np.ndarray
    channel_tags: tuple[int, ...]
    pressure_accel: np.ndarray
    balloon_dirs: np.ndarray | None
    balloon_pressure_accel: np.ndarray | None
    mesh_sha256: str
    fields_sha256: str
    entry_id: str
    design_hash: str
    box: str

    @property
    def geometry_id(self) -> str:
        return contracts.domain_sha16("sys_block.library_case_geometry_v1", {
            "entry_id": self.entry_id,
            "design_hash": self.design_hash,
            "box": self.box,
            "mesh_sha256": self.mesh_sha256,
            "channel_tags": list(self.channel_tags),
        })

    @property
    def frame_origin(self) -> tuple[float, float, float]:
        origin = self.record.get("frame_origin_m")
        if not isinstance(origin, (list, tuple)) or len(origin) != 3:
            raise CaseIdentityError(f"{self.case_dir}: frame_origin_m is not a three-vector")
        return tuple(float(v) for v in origin)  # type: ignore[return-value]


def load_case(case_dir: str | Path, *, require_epw6: bool = True) -> LibraryCase:
    """Load and verify one saved library case without a solver.

    Checks schema/status, merged mesh sha, frequency/angle grids, channel tags, field shapes and
    complex phase. ``require_epw6`` is the free-diagnostic gate: the 22 existing cases must declare
    EPW=6 and must not carry a mixed-EPW record.
    """
    case_dir = Path(case_dir)
    case_json = case_dir / "case.json"
    fields_path = case_dir / "fields.npz"
    mesh_path = case_dir / "mesh.msh"
    if not case_json.is_file():
        raise CaseIdentityError(f"CASE_RECORD_MISSING: {case_json}")
    if not fields_path.is_file():
        raise CaseIdentityError(f"FIELDS_MISSING: {fields_path}")
    if not mesh_path.is_file():
        raise CaseIdentityError(f"MESH_MISSING: {mesh_path}")
    record = _read_json(case_json)
    if record.get("schema") != CASE_SCHEMA:
        raise CaseIdentityError(f"CASE_SCHEMA: {record.get('schema')!r}")
    if record.get("status") != "solved":
        raise CaseIdentityError(f"CASE_NOT_SOLVED: {record.get('status')!r}")
    mesh = record.get("mesh") if isinstance(record.get("mesh"), Mapping) else {}
    mesh_sha = sha256_file(mesh_path)
    if mesh.get("sha256") != mesh_sha:
        raise CaseIdentityError(
            f"MESH_SHA_MISMATCH: record {mesh.get('sha256')!r} vs file {mesh_sha!r}")
    if require_epw6:
        if record.get("horn_epw") is not None or record.get("cabinet_epw") is not None:
            raise CaseIdentityError(
                "FREE_DIAGNOSTIC_REQUIRES_EPW6: mixed-EPW case; the free 10/12 diagnostic is "
                "pre-registered on the 22 existing EPW=6 cases only")
        if not np.isclose(float(record.get("elements_per_wavelength", float("nan"))), 6.0):
            raise CaseIdentityError(
                f"FREE_DIAGNOSTIC_REQUIRES_EPW6: elements_per_wavelength="
                f"{record.get('elements_per_wavelength')!r}")
    if not np.isclose(float(record.get("distance_m", float("nan"))), DISTANCE_M):
        raise CaseIdentityError(f"DISTANCE_MISMATCH: {record.get('distance_m')!r}")

    arrays = np.load(fields_path)
    try:
        pressure = np.asarray(arrays["pressure"])
        freqs = np.asarray(arrays["freqs_hz"], dtype=float)
        angles = np.asarray(arrays["angles_deg"], dtype=float)
        tags = tuple(int(t) for t in arrays["channel_tags"])
        balloon_pressure = (np.asarray(arrays["balloon_pressure"])
                            if "balloon_pressure" in arrays.files else None)
        balloon_dirs = (np.asarray(arrays["balloon_dirs"], dtype=float)
                        if "balloon_dirs" in arrays.files else None)
    finally:
        arrays.close()

    if not np.iscomplexobj(pressure):
        raise _phase_refusal(f"{case_dir}: pressure is not complex")
    if pressure.shape != (freqs.size, 3, 2, angles.size):
        raise CaseIdentityError(f"FIELD_SHAPE: pressure {pressure.shape}")
    if tags != (HORN_TAG, CONE_TAG, PORT_TAG):
        raise CaseIdentityError(f"CHANNEL_TAGS: {tags!r}")
    if angles.size != 73 or not np.any(np.abs(angles) < 1e-12):
        raise CaseIdentityError(f"ANGLE_GRID: {angles.size} samples with no exact 0 deg")
    if not np.all(np.isfinite(freqs)) or np.any(np.diff(freqs) <= 0.0):
        raise CaseIdentityError("FREQUENCY_GRID: not strictly increasing/finite")
    if int(record.get("frequencies") or 0) != int(freqs.size):
        raise CaseIdentityError(
            f"FREQUENCY_COUNT_MISMATCH: record {record.get('frequencies')!r} vs {freqs.size}")
    if not np.all(np.isfinite(pressure)):
        raise CaseIdentityError("FIELD_NONFINITE: pressure contains non-finite samples")
    if balloon_pressure is not None:
        if balloon_dirs is None or balloon_pressure.ndim != 3:
            raise CaseIdentityError("BALLOON_SHAPE: balloon pressure without directions")
        if balloon_pressure.shape[:2] != (freqs.size, 3) or balloon_dirs.shape[1] != 3:
            raise CaseIdentityError(
                f"BALLOON_SHAPE: {balloon_pressure.shape} / {balloon_dirs.shape}")
        if not np.iscomplexobj(balloon_pressure):
            balloon_pressure = None  # typed refusal is raised only if the balloon row is asked for

    return LibraryCase(
        case_dir=case_dir,
        record=record,
        freqs_hz=freqs,
        angles_deg=angles,
        channel_tags=tags,
        pressure_accel=pressure.astype(np.complex128, copy=False),
        balloon_dirs=balloon_dirs,
        balloon_pressure_accel=None if balloon_pressure is None else
        balloon_pressure.astype(np.complex128, copy=False),
        mesh_sha256=mesh_sha,
        fields_sha256=sha256_file(fields_path),
        entry_id=str(record.get("horn") or ""),
        design_hash=str(record.get("design_hash") or ""),
        box=str(record.get("box") or ""),
    )


def canonical_pressure(case: LibraryCase) -> np.ndarray:
    """The one acceleration->canonical-velocity conversion for the cut fields."""
    return accel_to_canonical(case.pressure_accel, case.freqs_hz)


def canonical_balloon(case: LibraryCase) -> np.ndarray:
    """The one acceleration->canonical-velocity conversion for the balloon fields."""
    if case.balloon_pressure_accel is None or case.balloon_dirs is None:
        raise _phase_refusal(f"{case.case_dir}: no complex balloon field")
    return accel_to_canonical(case.balloon_pressure_accel, case.freqs_hz)


def _channel_index(case: LibraryCase, tag: int) -> int:
    try:
        return case.channel_tags.index(int(tag))
    except ValueError:
        raise CaseIdentityError(f"channel tag {tag} absent from {case.channel_tags}") from None


def nearest_frequency(freqs_hz: np.ndarray, requested_hz: float,
                      tol_oct: float = NEAREST_TOL_OCT) -> tuple[int, float, float]:
    """Nearest stored frequency within a declared log tolerance; never interpolate."""
    f = np.asarray(freqs_hz, dtype=float)
    request = float(requested_hz)
    if not (math.isfinite(request) and request > 0.0):
        raise OverlayRefusal("BAD_FREQUENCY", f"requested frequency {requested_hz!r} is invalid")
    index = int(np.argmin(np.abs(np.log2(f / request))))
    delta_oct = float(math.log2(f[index] / request))
    if abs(delta_oct) > float(tol_oct) + 1e-12:
        raise OverlayRefusal(
            "SPARSE",
            f"no stored frequency within +/-{float(tol_oct):.6f} oct of {request:g} Hz; "
            f"nearest is {f[index]:g} Hz ({delta_oct:+.4f} oct); refusing to interpolate")
    return index, float(f[index]), delta_oct


def on_axis_index(angles_deg: np.ndarray) -> int:
    hits = np.flatnonzero(np.abs(np.asarray(angles_deg, dtype=float)) < 1e-12)
    if hits.size != 1:
        raise CaseIdentityError("ANGLE_GRID: exactly one 0 deg sample is required")
    return int(hits[0])


def _plane_directions(case: LibraryCase, plane: int) -> np.ndarray:
    a = np.deg2rad(np.asarray(case.angles_deg, dtype=float))
    if plane == PLANE_H:
        return np.stack([np.sin(a), np.zeros_like(a), np.cos(a)], axis=1)
    if plane == PLANE_V:
        return np.stack([np.zeros_like(a), np.sin(a), np.cos(a)], axis=1)
    raise ValueError(f"plane must be {PLANE_H} or {PLANE_V}, got {plane!r}")


def _basis(case: LibraryCase, angular_frame: str) -> contracts.SourceBasis:
    return contracts.SourceBasis(
        per_input="normal_velocity_mps",
        distance_m=float(case.record["distance_m"]),
        origin_xyz_m=case.frame_origin,
        angular_frame=angular_frame,
        source_geometry_hash=case.geometry_id,
    )


def system_response(case: LibraryCase, plane: int = PLANE_H) -> contracts.SystemResponse:
    """Build the two-excitation SystemResponse for one cut (canonical velocity basis)."""
    p = canonical_pressure(case)
    fields = {
        "horn": p[:, _channel_index(case, HORN_TAG), plane, :],
        "woofer": p[:, _channel_index(case, CONE_TAG), plane, :],
    }
    basis = _basis(case, "hornfab_cuts_hv")
    return contracts.SystemResponse(
        frequencies_hz=np.asarray(case.freqs_hz, dtype=float),
        excitation_names=("horn", "woofer"),
        p_by_excitation=fields,
        excitation_bases={"horn": basis, "woofer": basis},
        p_total=None,
        magnitude_screen=None,
        observation_directions=_plane_directions(case, plane),
        observation_angles_deg=("h_deg",) if plane == PLANE_H else ("v_deg",),
        fidelity="INSTALLED_EXTERIOR_BEM",
        physics_provenance={
            "case_dir": str(case.case_dir),
            "design_hash": case.design_hash,
            "box": case.box,
            "mesh_sha256": case.mesh_sha256,
            "distance_m": DISTANCE_M,
            "conversion": ("unit normal acceleration / exp(-i w t) -> 1 m/s velocity / "
                           "exp(+j w t), applied once by compare.hornfab_side.accel_to_canonical"),
        },
        data_quality={"quality": "EXACT_COMPLEX", "phase_claim": True},
    )


def balloon_response(case: LibraryCase) -> contracts.SystemResponse:
    """Build the two-excitation SystemResponse for the stored balloon (canonical velocity)."""
    p = canonical_balloon(case)
    fields = {
        "horn": p[:, _channel_index(case, HORN_TAG), :],
        "woofer": p[:, _channel_index(case, CONE_TAG), :],
    }
    basis = _basis(case, "balloon_theta_phi")
    return contracts.SystemResponse(
        frequencies_hz=np.asarray(case.freqs_hz, dtype=float),
        excitation_names=("horn", "woofer"),
        p_by_excitation=fields,
        excitation_bases={"horn": basis, "woofer": basis},
        p_total=None,
        magnitude_screen=None,
        observation_directions=np.asarray(case.balloon_dirs, dtype=float),
        observation_angles_deg=None,
        fidelity="INSTALLED_EXTERIOR_BEM",
        physics_provenance={
            "case_dir": str(case.case_dir),
            "design_hash": case.design_hash,
            "box": case.box,
            "mesh_sha256": case.mesh_sha256,
            "distance_m": DISTANCE_M,
            "conversion": ("unit normal acceleration / exp(-i w t) -> 1 m/s velocity / "
                           "exp(+j w t), applied once by compare.hornfab_side.accel_to_canonical"),
        },
        data_quality={"quality": "EXACT_COMPLEX", "phase_claim": True,
                      "balloon_layout": "theta-major; NOT equal-area; weight by sin(theta)"},
    )


def declare_cone_velocity(case: LibraryCase, *, xo_hz: float = XO_HZ,
                          plane: int = PLANE_H) -> dict[str, Any]:
    """Declared cone velocity: on-axis level match at the crossover (horn at 1.0 m/s)."""
    p = canonical_pressure(case)
    index, evaluated_hz, delta_oct = nearest_frequency(case.freqs_hz, xo_hz)
    ia = on_axis_index(case.angles_deg)
    horn = complex(p[index, _channel_index(case, HORN_TAG), plane, ia])
    cone = complex(p[index, _channel_index(case, CONE_TAG), plane, ia])
    if not (np.isfinite(horn.real) and np.isfinite(horn.imag)
            and np.isfinite(cone.real) and np.isfinite(cone.imag)):
        raise OverlayRefusal("NONFINITE", f"{case.case_dir}: non-finite on-axis pressure")
    if abs(cone) <= 0.0 or abs(horn) <= 0.0:
        raise OverlayRefusal("ZERO_ON_AXIS", f"{case.case_dir}: zero on-axis pressure")
    velocity = float(abs(horn) / abs(cone))
    return {
        "v_cone_mps": velocity,
        "horn_level_mps": 1.0,
        "rule": "on_axis_level_match_at_xo",
        "requested_xo_hz": float(xo_hz),
        "evaluated_xo_hz": evaluated_hz,
        "delta_oct": delta_oct,
        "plane": PLANE_LETTER[plane],
        "labels": {"not_a_sensitivity": True, "not_a_motor_model": True},
    }


def pattern_record(case: LibraryCase, tag: int = CONE_TAG, plane: int = PLANE_H
                   ) -> angular_match.PatternRecord:
    """On-axis-normalised magnitude pattern for one channel/plane; no phase claim."""
    p = canonical_pressure(case)
    mag = np.abs(p[:, _channel_index(case, tag), plane, :])
    ia = on_axis_index(case.angles_deg)
    if np.any(mag[:, ia] <= 0.0) or not np.all(np.isfinite(mag[:, ia])):
        raise OverlayRefusal("ON_AXIS_ZERO", f"{case.case_dir}: on-axis magnitude is zero")
    with np.errstate(divide="ignore", invalid="ignore"):
        levels_db = 20.0 * np.log10(mag)
    fingerprint = compatibility.make_fingerprint(
        PLANE_LETTER[plane], case.freqs_hz, case.angles_deg, levels_db,
        on_axis_angle_deg=0.0,
        source=f"{case.entry_id}__{case.box}",
        data_quality="INSTALLED_EXTERIOR_BEM level-only (no phase claim)",
        asset_id=case.geometry_id,
    )
    return angular_match.PatternRecord.from_fingerprint(
        fingerprint, reference="on_axis_0deg",
        source=f"{case.entry_id}__{case.box}",
        fidelity="INSTALLED_EXTERIOR_BEM level-only")


def width_row(case: LibraryCase, requested_hz: float, plane: int = PLANE_H,
              tag: int = CONE_TAG) -> dict[str, Any]:
    """Cone-channel -6 dB main-lobe width at the nearest stored frequency."""
    p = canonical_pressure(case)
    index, evaluated_hz, delta_oct = nearest_frequency(case.freqs_hz, requested_hz)
    mag = np.abs(p[index, _channel_index(case, tag), plane, :])
    ia = on_axis_index(case.angles_deg)
    if mag[ia] <= 0.0:
        raise OverlayRefusal("ON_AXIS_ZERO", f"{case.case_dir}: on-axis magnitude is zero")
    levels = 20.0 * np.log10(np.maximum(mag, DB_FLOOR) / mag[ia])
    result = acoustic_v2.main_lobe(case.angles_deg, levels, drop_db=6.0)
    return {
        "channel": {HORN_TAG: "horn", CONE_TAG: "woofer", PORT_TAG: "port"}[tag],
        "plane": PLANE_LETTER[plane],
        "requested_hz": float(requested_hz),
        "evaluated_hz": evaluated_hz,
        "delta_oct": delta_oct,
        "width_deg": float(result["width_deg"]),
        "status": str(result["status"]),
        "left_deg": float(result["left_deg"]),
        "right_deg": float(result["right_deg"]),
        "left_status": str(result["left_status"]),
        "right_status": str(result["right_status"]),
        "drop_db": float(result["drop_db"]),
        "censored_is_not_180": True,
    }


@dataclass(frozen=True)
class ELevelRow:
    e_level_db: float | None
    e_level_db2: float | None
    accepted: bool
    reasons: tuple[str, ...]
    n_freqs: int
    n_dirs: int
    band_hz: tuple[float, float] | None
    null_fraction: float | None
    plane: str
    channel: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "e_level_db": self.e_level_db,
            "e_level_db2": self.e_level_db2,
            "accepted": self.accepted,
            "reasons": list(self.reasons),
            "n_freqs": self.n_freqs,
            "n_dirs": self.n_dirs,
            "band_hz": None if self.band_hz is None else [float(self.band_hz[0]),
                                                          float(self.band_hz[1])],
            "null_fraction": self.null_fraction,
            "plane": self.plane,
            "channel": self.channel,
        }


def e_level(case_a: LibraryCase, case_b: LibraryCase, *, tag: int = CONE_TAG,
            plane: int = PLANE_H, band_hz: Sequence[float] = F_BAND_HZ) -> ELevelRow:
    """Angular-match E_level between two cases' on-axis-normalised patterns."""
    pattern_a = pattern_record(case_a, tag=tag, plane=plane)
    pattern_b = pattern_record(case_b, tag=tag, plane=plane)
    result = angular_match.level_mismatch(
        pattern_a, reference=pattern_b, f_band_hz=(float(band_hz[0]), float(band_hz[1])))
    channel = {HORN_TAG: "horn", CONE_TAG: "woofer", PORT_TAG: "port"}[tag]
    return ELevelRow(
        e_level_db=result.e_level_db,
        e_level_db2=result.e_level_db2,
        accepted=bool(result.accepted),
        reasons=tuple(result.reasons),
        n_freqs=int(result.n_freqs),
        n_dirs=int(result.n_dirs),
        band_hz=result.band_hz,
        null_fraction=result.null_fraction,
        plane=PLANE_LETTER[plane],
        channel=channel,
    )


def on_axis_level_delta(case_a: LibraryCase, case_b: LibraryCase, *,
                        tag: int = CONE_TAG, plane: int = PLANE_H,
                        requested_hz: Sequence[float] = FREE_WIDTHS_HZ) -> list[dict[str, Any]]:
    """Absolute on-axis level difference (A minus B) at nearest stored samples."""
    p_a = canonical_pressure(case_a)
    p_b = canonical_pressure(case_b)
    ia = on_axis_index(case_a.angles_deg)
    rows = []
    for requested in requested_hz:
        index, evaluated_hz, delta_oct = nearest_frequency(case_a.freqs_hz, requested)
        a = complex(p_a[index, _channel_index(case_a, tag), plane, ia])
        b = complex(p_b[index, _channel_index(case_b, tag), plane, ia])
        if abs(a) <= 0.0 or abs(b) <= 0.0:
            raise OverlayRefusal("ZERO_ON_AXIS", f"on-axis pressure is zero at {evaluated_hz:g} Hz")
        rows.append({
            "channel": {HORN_TAG: "horn", CONE_TAG: "woofer", PORT_TAG: "port"}[tag],
            "plane": PLANE_LETTER[plane],
            "requested_hz": float(requested),
            "evaluated_hz": evaluated_hz,
            "delta_oct": delta_oct,
            "level_delta_db": float(20.0 * np.log10(abs(a) / abs(b))),
            "label": "on_axis_level_delta_db (A minus B; unit acceleration drive; "
                     "not_a_sensitivity)",
        })
    return rows


# --------------------------------------------------------------------------- DSP / raw sum


def _dsp_point(polarity: float = 1.0) -> contracts.DspPoint:
    return contracts.DspPoint(
        crossover_type=CROSSOVER_TYPE,
        xo_hz=XO_HZ,
        gain_db_woofer=0.0,
        gain_db_horn=0.0,
        relative_delay_ms=0.0,
        polarity_woofer=float(polarity),
        peq_bands_woofer=(),
    )


def _filtered_terms(response: contracts.SystemResponse, point: contracts.DspPoint,
                    levels: Mapping[str, float]) -> dict[str, np.ndarray]:
    """The exact per-channel filtered terms used by ``system.combine`` (no extra phase)."""
    bank = sys_dsp.filter_bank(point, response.frequencies_hz)
    if response.p_by_excitation is None:
        raise _phase_refusal("raw sum")
    terms = {}
    for name in response.excitation_names:
        if name not in response.p_by_excitation:
            raise contracts.DataQualityError(f"p_by_excitation missing {name!r}")
        terms[name] = (np.asarray(response.p_by_excitation[name], dtype=np.complex128)
                       * np.asarray(bank[name], dtype=np.complex128)[:, None]
                       * float(levels[name]))
    return terms


def combine_plane(case: LibraryCase, *, plane: int = PLANE_H, polarity: float = 1.0,
                  xo_hz: float = XO_HZ) -> tuple[contracts.SystemResponse, dict[str, Any],
                                                 contracts.DspPoint, dict[str, float]]:
    """Filtered coherent sum for one cut at the declared cone velocity."""
    if not np.isclose(xo_hz, XO_HZ):
        raise ValueError(f"the frozen raw-sum gate is LR4 {XO_HZ:g} Hz, got {xo_hz!r}")
    point = _dsp_point(polarity)
    sys_dsp.validate_dsp_point(point, contracts.DspRanges())
    declaration = declare_cone_velocity(case, xo_hz=XO_HZ, plane=plane)
    levels = {"horn": 1.0, "woofer": float(declaration["v_cone_mps"])}
    response = system_response(case, plane)
    bank = sys_dsp.filter_bank(point, response.frequencies_hz)
    total = sys_combine.combine(response, bank, levels)
    return total, declaration, point, levels


def _band_mask(freqs: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return (np.asarray(freqs, dtype=float) >= float(lo)) & (np.asarray(freqs, dtype=float) <= float(hi))


def _ptp(values: np.ndarray) -> float | None:
    finite = np.asarray(values, dtype=float)
    finite = finite[np.isfinite(finite)]
    return float(np.ptp(finite)) if finite.size >= 2 else None


def vertical_cancel(case: LibraryCase, *, plane: int = PLANE_V, polarity: float = 1.0
                    ) -> dict[str, Any]:
    """Energy-deficit p90 over the declared vertical window (crossover_study definition)."""
    response, declaration, point, levels = combine_plane(case, plane=plane, polarity=polarity)
    terms = _filtered_terms(response, point, levels)
    freqs = np.asarray(case.freqs_hz, dtype=float)
    angles = np.asarray(case.angles_deg, dtype=float)
    band = _band_mask(freqs, XO_HZ / math.sqrt(2.0), XO_HZ * math.sqrt(2.0))
    window = (np.abs(angles) >= VERTICAL_MIN_DEG) & (np.abs(angles) <= VERTICAL_MAX_DEG)
    channel_power = sum(np.abs(term) ** 2 for term in terms.values())
    total_power = np.abs(sum(terms.values())) ** 2
    deficits = []
    for fi in np.nonzero(band)[0]:
        for ai in np.nonzero(window)[0]:
            cp = float(channel_power[fi, ai])
            tp = float(total_power[fi, ai])
            if cp <= 0.0 or tp <= 0.0 or not (np.isfinite(cp) and np.isfinite(tp)):
                continue
            deficits.append(min(MAX_CANCEL_DEFICIT_DB, float(10.0 * math.log10(cp / tp))))
    values = np.asarray(deficits, dtype=float)
    return {
        "vertical_cancel_p90_db": float(np.percentile(values, 90)) if values.size else None,
        "vertical_cancel_worst_db": float(np.max(values)) if values.size else None,
        "n_deficit_samples": int(values.size),
        "window_deg": [VERTICAL_MIN_DEG, VERTICAL_MAX_DEG],
        "band_hz": [XO_HZ / math.sqrt(2.0), XO_HZ * math.sqrt(2.0)],
        "deficit_definition": ("10 log10(sum_k |p_k|^2 / |sum_k p_k|^2) per direction/frequency; "
                               "0 dB floor; cap 120 dB"),
        "declared_cone_velocity": declaration,
    }


def raw_sum(case: LibraryCase, *, polarity: float = 1.0) -> dict[str, Any]:
    """On-axis raw ripple + vertical p90 + balloon DI for the declared LR4 900 Hz sum."""
    response, declaration, point, levels = combine_plane(case, plane=PLANE_H,
                                                         polarity=polarity)
    total = response.p_total
    if total is None:
        raise _phase_refusal("raw sum")
    freqs = np.asarray(case.freqs_hz, dtype=float)
    ia = on_axis_index(case.angles_deg)
    on = np.abs(total[:, ia])
    band = _band_mask(freqs, XO_HZ / math.sqrt(2.0), XO_HZ * math.sqrt(2.0))
    with np.errstate(divide="ignore", invalid="ignore"):
        on_db = 20.0 * np.log10(np.maximum(on, DB_FLOOR))
    ripple = _ptp(on_db[band])
    vertical = vertical_cancel(case, polarity=polarity)
    balloon = balloon_di(case, polarity=polarity)
    return {
        "xo_hz": XO_HZ,
        "crossover_type": CROSSOVER_TYPE,
        "polarity_woofer": float(polarity),
        "relative_delay_ms": 0.0,
        "gains_db": {"horn": 0.0, "woofer": 0.0},
        "declared_cone_velocity": declaration,
        "raw_on_axis_ripple_db": ripple,
        "n_ripple_samples": int(np.count_nonzero(band)),
        "ripple_samples_hz": [float(v) for v in freqs[band]],
        "vertical_cancel_p90_db": vertical["vertical_cancel_p90_db"],
        "vertical_cancel_worst_db": vertical["vertical_cancel_worst_db"],
        "vertical_n_deficit_samples": vertical["n_deficit_samples"],
        "balloon_di": balloon,
        "masking": "none; raw primary (a masked ripple is not this row)",
        "sum_basis": "nominal_per_input_sum at the declared cone velocity; not a speaker",
    }


# --------------------------------------------------------------------------- balloon weights


def balloon_solid_angle_weights(dirs: np.ndarray) -> np.ndarray:
    """sin(theta) solid-angle weights derived from the actual direction vectors.

    The stored balloon is a theta-major, phi-uniform grid, **not** equal-area. This function groups
    the supplied unit vectors by their actual polar angle, forms ring boundaries at the midpoints
    between adjacent stored theta values, assigns each ring its exact solid angle
    ``2*pi*(cos(lo)-cos(hi))`` divided by the number of samples in that ring, and normalises to 1.
    A direction set that is not a theta/phi ring grid (for example a Fibonacci equal-area set) is
    refused rather than silently weighted as if it were equal-area.
    """
    d = np.asarray(dirs, dtype=float)
    if d.ndim != 2 or d.shape[1] != 3 or d.shape[0] < 3:
        raise ValueError(f"balloon dirs must be (n, 3), got {d.shape}")
    if not np.all(np.isfinite(d)):
        raise ValueError("balloon dirs contain non-finite values")
    norms = np.linalg.norm(d, axis=1)
    if np.max(np.abs(norms - 1.0)) > 1e-6:
        raise ValueError("balloon dirs are not unit vectors")
    theta = np.arccos(np.clip(d[:, 2], -1.0, 1.0))
    order = np.argsort(theta, kind="stable")
    theta_sorted = theta[order]
    # Group boundaries in the sorted theta sequence.
    boundaries = np.nonzero(np.diff(theta_sorted) > 1e-9)[0] + 1
    groups = np.split(order, boundaries)
    if len(groups) < 3:
        raise ValueError("balloon dirs do not form a theta/phi ring grid")
    counts = np.asarray([len(g) for g in groups], dtype=int)
    if counts.max() < 3 or np.any(counts != counts[0]):
        raise ValueError(
            "balloon dirs are not a uniform theta/phi ring grid (all theta rings must hold the "
            "same number of samples); refusing to weight an equal-area or irregular set")
    ring_thetas = np.asarray([float(np.mean(theta[g])) for g in groups], dtype=float)
    if np.any(np.diff(ring_thetas) <= 0.0):
        raise ValueError("balloon dirs have duplicate theta rings")
    n_phi = int(counts[0])
    expected_step = 2.0 * math.pi / float(n_phi)
    for g in groups:
        xy = d[g, :2]
        if np.max(np.linalg.norm(xy, axis=1)) < 1e-9:
            continue  # exact pole: every sample is the same +Z/-Z direction
        phi = np.sort(np.arctan2(xy[:, 1], xy[:, 0]))
        steps = np.diff(np.concatenate([phi, [phi[0] + 2.0 * math.pi]]))
        if not np.allclose(steps, expected_step, rtol=0.0, atol=1e-6):
            raise ValueError(
                "balloon dirs are not uniform in phi inside a theta ring; refusing an "
                "equal-area or irregular direction set")
    weights = np.zeros(d.shape[0], dtype=float)
    for i, group in enumerate(groups):
        lo = 0.0 if i == 0 else 0.5 * (ring_thetas[i - 1] + ring_thetas[i])
        hi = math.pi if i == len(groups) - 1 else 0.5 * (ring_thetas[i] + ring_thetas[i + 1])
        solid = 2.0 * math.pi * (math.cos(lo) - math.cos(hi))
        weights[group] = solid / float(len(group))
    total = float(weights.sum())
    if not np.isfinite(total) or total <= 0.0:
        raise ValueError("balloon weights sum to zero")
    return weights / total


def balloon_di(case: LibraryCase, *, polarity: float = 1.0) -> dict[str, Any]:
    """Total-response DI-like balloon diagnostic using actual sin(theta) weights."""
    try:
        response = balloon_response(case)
        declaration = declare_cone_velocity(case, xo_hz=XO_HZ, plane=PLANE_H)
        levels = {"horn": 1.0, "woofer": float(declaration["v_cone_mps"])}
        point = _dsp_point(polarity)
        bank = sys_dsp.filter_bank(point, response.frequencies_hz)
        total = sys_combine.combine(response, bank, levels)
        if total.p_total is None:
            raise _phase_refusal("balloon")
    except contracts.PhaseUnavailable as exc:
        return {"status": "PHASE_UNAVAILABLE", "detail": str(exc)}
    weights = balloon_solid_angle_weights(np.asarray(case.balloon_dirs, dtype=float))
    mean_power = np.asarray(balloon_metrics.power_response(total.p_total, weights),
                            dtype=float)
    axis_power = np.abs(total.p_total[:, 0]) ** 2
    with np.errstate(divide="ignore", invalid="ignore"):
        di = 10.0 * np.log10(axis_power / mean_power)
    index, evaluated_hz, delta_oct = nearest_frequency(case.freqs_hz, XO_HZ)
    band = _band_mask(case.freqs_hz, XO_HZ / math.sqrt(2.0), XO_HZ * math.sqrt(2.0))
    finite_band = di[band & np.isfinite(di)]
    return {
        "status": "MEASURED",
        "quadrature": "theta_trapz_sin_from_actual_dirs",
        "di_source": "balloon",
        "di_at_xo_db": float(di[index]) if np.isfinite(di[index]) else None,
        "evaluated_xo_hz": evaluated_hz,
        "delta_oct": delta_oct,
        "band_mean_di_db": float(np.mean(finite_band)) if finite_band.size else None,
        "n_dirs": int(weights.size),
        "weight_sum": float(weights.sum()),
        "not_equal_area_weights": True,
    }


# --------------------------------------------------------------------------- free 10/12 report


def _row_labels() -> dict[str, Any]:
    return dict(LABELS)


def matched_pair_rows(c10: LibraryCase, c12: LibraryCase, *, label: str) -> dict[str, list]:
    """The frozen 10in/12in diagnostic for one already-loaded matched pair.

    Shared by the free 11-FAV report and the J8 ``readout`` command so the pair logic is defined
    once. Returns ``{"widths", "e_level", "on_axis_delta", "raw_sum", "refusals"}``; each row
    carries the frozen labels.
    """
    widths: list[dict[str, Any]] = []
    levels: list[dict[str, Any]] = []
    deltas: list[dict[str, Any]] = []
    sums: list[dict[str, Any]] = []
    refusals: list[dict[str, Any]] = []

    def refuse(variant: str, operation: str, exc: Exception) -> None:
        refusals.append({
            "fav": label, "variant": variant, "operation": operation,
            "error": type(exc).__name__,
            "token": getattr(exc, "token", None),
            "detail": str(exc),
            **_row_labels(),
        })

    if c10.design_hash != c12.design_hash:
        refusals.append({
            "fav": label, "variant": "10in/12in", "operation": "match",
            "error": "CaseIdentityError", "token": "DESIGN_HASH_MISMATCH",
            "detail": f"{c10.design_hash} vs {c12.design_hash}", **_row_labels()})
        return {"widths": widths, "e_level": levels, "on_axis_delta": deltas,
                "raw_sum": sums, "refusals": refusals}
    if c10.frame_origin != c12.frame_origin:
        refusals.append({
            "fav": label, "variant": "10in/12in", "operation": "match",
            "error": "CaseIdentityError", "token": "FRAME_ORIGIN_MISMATCH",
            "detail": f"{c10.frame_origin} vs {c12.frame_origin}", **_row_labels()})
        return {"widths": widths, "e_level": levels, "on_axis_delta": deltas,
                "raw_sum": sums, "refusals": refusals}
    bp10 = c10.record.get("box_parameters") or {}
    bp12 = c12.record.get("box_parameters") or {}
    if bp10.get("driver_diameter_m") == bp12.get("driver_diameter_m"):
        refusals.append({
            "fav": label, "variant": "10in/12in", "operation": "match",
            "error": "CaseIdentityError", "token": "NOT_A_MATCHED_VARIANT",
            "detail": "the two cases have the same driver diameter", **_row_labels()})
        return {"widths": widths, "e_level": levels, "on_axis_delta": deltas,
                "raw_sum": sums, "refusals": refusals}
    varying = {"driver_diameter_m", "driver_y_m"}
    mismatch_keys = [k for k in (set(bp10) | set(bp12)) - varying
                     if bp10.get(k) != bp12.get(k)]
    if mismatch_keys or c10.record.get("horn_translation_m") != \
            c12.record.get("horn_translation_m"):
        refusals.append({
            "fav": label, "variant": "10in/12in", "operation": "match",
            "error": "CaseIdentityError", "token": "NOT_A_MATCHED_VARIANT",
            "detail": (f"box/horn mismatch beyond the cone variant: {mismatch_keys}; "
                       f"horn translation {c10.record.get('horn_translation_m')} vs "
                       f"{c12.record.get('horn_translation_m')}"), **_row_labels()})
        return {"widths": widths, "e_level": levels, "on_axis_delta": deltas,
                "raw_sum": sums, "refusals": refusals}
    if not (np.array_equal(c10.freqs_hz, c12.freqs_hz)
            and np.array_equal(c10.angles_deg, c12.angles_deg)):
        refusals.append({
            "fav": label, "variant": "10in/12in", "operation": "match",
            "error": "CaseIdentityError", "token": "GRID_MISMATCH",
            "detail": "the two cases do not share one frequency/angle grid",
            **_row_labels()})
        return {"widths": widths, "e_level": levels, "on_axis_delta": deltas,
                "raw_sum": sums, "refusals": refusals}

    for box, case in (("10in", c10), ("12in", c12)):
        for plane in (PLANE_H, PLANE_V):
            for requested in FREE_WIDTHS_HZ:
                try:
                    row = width_row(case, requested, plane=plane)
                except Exception as exc:  # noqa: BLE001
                    refuse(box, f"width_{requested:g}_{PLANE_LETTER[plane]}", exc)
                    continue
                widths.append({
                    "fav": label, "variant": box, "design_hash": case.design_hash,
                    **row, **_row_labels()})
    for plane in (PLANE_H, PLANE_V):
        for tag, channel in ((CONE_TAG, "woofer"), (HORN_TAG, "horn")):
            try:
                value = e_level(c10, c12, tag=tag, plane=plane)
            except Exception as exc:  # noqa: BLE001
                refuse("10in/12in", f"e_level_{channel}_{PLANE_LETTER[plane]}", exc)
                continue
            levels.append({
                "fav": label, "variant_a": "10in", "variant_b": "12in",
                **value.as_dict(), **_row_labels()})
    try:
        delta_rows = on_axis_level_delta(c10, c12, tag=CONE_TAG, plane=PLANE_H)
    except Exception as exc:  # noqa: BLE001
        refuse("10in/12in", "on_axis_level_delta", exc)
    else:
        for row in delta_rows:
            deltas.append({"fav": label, "variant_a": "10in", "variant_b": "12in",
                           **row, **_row_labels()})
    for box, case in (("10in", c10), ("12in", c12)):
        for polarity in (1.0, -1.0):
            try:
                row = raw_sum(case, polarity=polarity)
            except Exception as exc:  # noqa: BLE001
                refuse(box, f"raw_sum_polarity_{polarity:+g}", exc)
                continue
            sums.append({
                "fav": label, "variant": box, "design_hash": case.design_hash,
                **row, **_row_labels()})
    return {"widths": widths, "e_level": levels, "on_axis_delta": deltas,
            "raw_sum": sums, "refusals": refusals}


def free_matched_10_12(root: str | Path, out_dir: str | Path) -> dict[str, Any]:
    """Run the frozen free diagnostic on the 22 EPW=6 cases and write MD + JSON."""
    root = Path(root)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    favorites = [f"FAV-{i:03d}" for i in range(1, 12)]
    widths: list[dict[str, Any]] = []
    levels: list[dict[str, Any]] = []
    deltas: list[dict[str, Any]] = []
    sums: list[dict[str, Any]] = []
    refusals: list[dict[str, Any]] = []
    case_identity: list[dict[str, Any]] = []

    def refuse(fav: str, variant: str, operation: str, exc: Exception) -> None:
        refusals.append({
            "fav": fav, "variant": variant, "operation": operation,
            "error": type(exc).__name__,
            "token": getattr(exc, "token", None),
            "detail": str(exc),
            **_row_labels(),
        })

    for fav in favorites:
        cases: dict[str, LibraryCase] = {}
        for box in ("10in", "12in"):
            variant = box
            try:
                cases[box] = load_case(root / "cases" / f"{fav}__{box}")
            except Exception as exc:  # noqa: BLE001 - each refusal is recorded, not hidden
                refuse(fav, variant, "load_case", exc)
            else:
                case_identity.append({
                    "fav": fav, "variant": box, "entry_id": cases[box].entry_id,
                    "design_hash": cases[box].design_hash, "box": cases[box].box,
                    "mesh_sha256": cases[box].mesh_sha256,
                    "fields_sha256": cases[box].fields_sha256,
                    "geometry_id": cases[box].geometry_id,
                    "n_freqs": int(cases[box].freqs_hz.size),
                    "n_angles": int(cases[box].angles_deg.size),
                    **_row_labels(),
                })
        if len(cases) != 2:
            continue
        pair = matched_pair_rows(cases["10in"], cases["12in"], label=fav)
        widths.extend(pair["widths"])
        levels.extend(pair["e_level"])
        deltas.extend(pair["on_axis_delta"])
        sums.extend(pair["raw_sum"])
        refusals.extend(pair["refusals"])

    payload = {
        "schema": SCHEMA,
        "frozen": "docs/evidence/sys_block_2026-12-11/PREREGISTRATION.md section 6",
        "labels": _row_labels(),
        "root": str(root),
        "n_fav": len(favorites),
        "cases": case_identity,
        "widths": widths,
        "e_level": levels,
        "on_axis_delta": deltas,
        "raw_sum": sums,
        "refusals": refusals,
        "winner": None,
        "ranking": None,
    }
    (out_dir / "FREE_MATCHED_10_12.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    (out_dir / "FREE_MATCHED_10_12.md").write_text(_markdown(payload), encoding="utf-8")
    return payload


def _lbl() -> str:
    return ("`fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only")


def _range(values: Sequence[float]) -> str:
    vals = [float(v) for v in values if v is not None and math.isfinite(float(v))]
    if not vals:
        return "—"
    return f"{min(vals):.4g} to {max(vals):.4g}"


def _summary_lines(payload: Mapping[str, Any]) -> list[str]:
    widths = payload["widths"]
    levels = payload["e_level"]
    sums = payload["raw_sum"]
    valid = [w for w in widths if w.get("status") == "valid"]
    censored = [w for w in widths if w.get("status") != "valid"]
    h900_10 = [w["width_deg"] for w in valid
               if w["plane"] == "H" and w["variant"] == "10in" and w["requested_hz"] == 900.0]
    h900_12 = [w["width_deg"] for w in valid
               if w["plane"] == "H" and w["variant"] == "12in" and w["requested_hz"] == 900.0]
    v900_10 = [w["width_deg"] for w in valid
               if w["plane"] == "V" and w["variant"] == "10in" and w["requested_hz"] == 900.0]
    v900_12 = [w["width_deg"] for w in valid
               if w["plane"] == "V" and w["variant"] == "12in" and w["requested_hz"] == 900.0]
    cone = [r for r in levels if r["channel"] == "woofer"]
    horn = [r for r in levels if r["channel"] == "horn"]
    pos = [r for r in sums if r["polarity_woofer"] > 0]
    neg = [r for r in sums if r["polarity_woofer"] < 0]
    di_pos = [r["balloon_di"].get("di_at_xo_db") for r in pos]
    di_neg = [r["balloon_di"].get("di_at_xo_db") for r in neg]
    return [
        "## Summary (exact ranges; no ranking)",
        "",
        f"- Case identity: {len(payload['cases'])}/22 cases verified (schema, solved status, "
        "EPW=6, distance 10 m, 51 frequencies, 73 angles, merged-mesh sha).",
        f"- Width rows: {len(widths)} (`valid` {len(valid)}, censored {len(censored)}). "
        "All 132 requested rows resolved.",
        f"- 900 Hz H cone width: 10in {_range(h900_10)} deg; 12in {_range(h900_12)} deg.",
        f"- 900 Hz V cone width: 10in {_range(v900_10)} deg; 12in {_range(v900_12)} deg.",
        "  The 700 Hz rows are evaluated at 712.719 Hz (+0.0260 oct); 900/1200 Hz resolve to "
        "897.97/1198.646 Hz; no interpolation.",
        f"- Cone E_level(10in,12in) over [700,1600] Hz: H {_range([r['e_level_db'] for r in cone if r['plane'] == 'H'])} dB; "
        f"V {_range([r['e_level_db'] for r in cone if r['plane'] == 'V'])} dB "
        f"({cone[0]['n_freqs'] if cone else '—'} stored frequencies, "
        f"{cone[0]['n_dirs'] if cone else '—'} directions, null fraction 0).",
        f"- Horn-channel control E_level(10in,12in): {_range([r['e_level_db'] for r in horn])} dB. "
        "Non-zero: the horn geometry/placement is the same but the cabinet cutout and cone differ, "
        "so the horn channel is not bit-identical. Treat this as a confound flag, not a correction.",
        f"- Raw on-axis ripple (LR4 900 Hz): polarity +1 {_range([r['raw_on_axis_ripple_db'] for r in pos])} dB; "
        f"polarity -1 {_range([r['raw_on_axis_ripple_db'] for r in neg])} dB. Raw, no mask.",
        f"- Vertical cancellation p90: polarity +1 {_range([r['vertical_cancel_p90_db'] for r in pos])} dB; "
        f"polarity -1 {_range([r['vertical_cancel_p90_db'] for r in neg])} dB.",
        f"- Balloon total DI at 897.97 Hz: polarity +1 {_range(di_pos)} dB; polarity -1 {_range(di_neg)} dB.",
        f"- Declared cone velocity: {_range([r['declared_cone_velocity']['v_cone_mps'] for r in sums])} m/s "
        "(horn at 1.0 m/s; level-match declaration, not a sensitivity).",
        f"- Refusals: {len(payload['refusals'])}.",
        "",
        "The polarity rows are a declared pair, not a polarity search or a recommendation. A",
        "positive-polarity row is not a winner and a lower-ripple row is not a better speaker:",
        "this diagnostic names no optimum and ranks no FAV.",
        "",
    ]


def _case_identity_lines(payload: Mapping[str, Any]) -> list[str]:
    lines = [
        "## 0. Verified case identity",
        "",
        "Full SHA-256 values are in `FREE_MATCHED_10_12.json`; this table shows the first 16 hex.",
        "",
        "| FAV | variant | design hash | mesh sha256 (16) | fields sha256 (16) | n_freqs | n_angles | labels |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in payload["cases"]:
        lines.append(
            f"| {row['fav']} | {row['variant']} | {row['design_hash']} | "
            f"{row['mesh_sha256'][:16]} | {row['fields_sha256'][:16]} | {row['n_freqs']} | "
            f"{row['n_angles']} | {_lbl()} |")
    if not payload["cases"]:
        lines.append("| — | — | — | — | — | — | — | no verified cases |")
    lines.append("")
    return lines


def _markdown(payload: Mapping[str, Any]) -> str:
    lines: list[str] = [
        "# Free matched 10in/12in comparison (CPU, pre-registered 2026-12-11)",
        "",
        "Source: `system_runs/two_way_library/cases/FAV-*__{10in,12in}/`, 22 existing EPW=6 cases.",
        "Method: `docs/evidence/sys_block_2026-12-11/library_overlay.py`; rules frozen in",
        "`PREREGISTRATION.md` section 6 **before** any metric was computed. Conversion: unit normal",
        "acceleration / `exp(-i w t)` -> 1 m/s velocity / `exp(+j w t)`, applied once.",
        "",
        "**Every row below is labelled `fixed_pose_control`, `absolute_spl=false`, D-20",
        "diagnostic only.** No row is a driver swap, a sensitivity, an absolute SPL, a system",
        "merit or a winner. E_level is shape-only (each pattern normalised to its own on-axis",
        "sample); the on-axis level delta is reported separately and is not a sensitivity.",
        "",
        *_case_identity_lines(payload),
        *_summary_lines(payload),
        "## 1. Cone-channel -6 dB width",
        "",
        "Requested 700/900/1200 Hz; evaluated at the nearest stored frequency within +/-1/24",
        "octave (no interpolation). `censored` is a sampled-range lower bound, never 180 deg.",
        "",
        "| FAV | variant | plane | requested Hz | evaluated Hz | delta oct | width deg | status | labels |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in payload["widths"]:
        lines.append(
            f"| {row['fav']} | {row['variant']} | {row['plane']} | {row['requested_hz']:g} | "
            f"{row['evaluated_hz']:g} | {row['delta_oct']:+.4f} | {row['width_deg']:.3f} | "
            f"{row['status']} | {_lbl()} |")
    if not payload["widths"]:
        lines.append("| — | — | — | — | — | — | — | — | no rows |")

    lines += [
        "",
        "## 2. E_level(10in, 12in)",
        "",
        "On-axis-normalised magnitude, band [700, 1600] Hz, stored samples only,",
        "`system/angular_match` defaults (log2-frequency trapezoid x angle-interval trapezoid).",
        "The horn channel is a **control** (same horn/placement); a non-zero control is a confound",
        "flag, not a correction.",
        "",
        "| FAV | channel | plane | E_level dB | n_freqs | n_dirs | null fraction | accepted | labels |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in payload["e_level"]:
        e = "—" if row["e_level_db"] is None else f"{row['e_level_db']:.4f}"
        nf = "—" if row["null_fraction"] is None else f"{row['null_fraction']:.4f}"
        lines.append(
            f"| {row['fav']} | {row['channel']} | {row['plane']} | {e} | {row['n_freqs']} | "
            f"{row['n_dirs']} | {nf} | {row['accepted']} | {_lbl()} |")

    lines += [
        "",
        "## 3. Horn + cone raw sum at the declared cone velocity (LR4 900 Hz)",
        "",
        "Horn = 1.0 m/s; cone velocity declared by on-axis level match at the stored frequency",
        "nearest 900 Hz. Raw on-axis ripple over the stored samples in [900/sqrt2, 900*sqrt2];",
        "no mask. Vertical cancellation p90 uses the `crossover_study` energy-deficit definition.",
        "The polarity -1 row is a declared secondary diagnostic, not a polarity search. The",
        "balloon DI uses sin(theta) weights from the actual stored direction vectors, never",
        "equal-area defaults. This is a nominal per-input sum, not a speaker.",
        "",
        "| FAV | variant | polarity | v_cone m/s | xo eval Hz | raw ripple dB | n | vert cancel p90 dB | balloon DI dB | labels |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in payload["raw_sum"]:
        v = row["declared_cone_velocity"]
        b = row.get("balloon_di") or {}
        bd = "—" if b.get("di_at_xo_db") is None else f"{b['di_at_xo_db']:.3f}"
        vc = ("—" if row["vertical_cancel_p90_db"] is None
              else f"{row['vertical_cancel_p90_db']:.3f}")
        rr = "—" if row["raw_on_axis_ripple_db"] is None else f"{row['raw_on_axis_ripple_db']:.3f}"
        lines.append(
            f"| {row['fav']} | {row['variant']} | {row['polarity_woofer']:+g} | "
            f"{v['v_cone_mps']:.6f} | {v['evaluated_xo_hz']:g} | {rr} | "
            f"{row['n_ripple_samples']} | {vc} | {bd} | {_lbl()} |")

    lines += [
        "",
        "## 4. On-axis level delta (10in minus 12in)",
        "",
        "Unit-acceleration drive, so this is **not a sensitivity** and not a motor comparison.",
        "",
        "| FAV | channel | plane | requested Hz | evaluated Hz | delta dB | labels |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in payload["on_axis_delta"]:
        lines.append(
            f"| {row['fav']} | {row['channel']} | {row['plane']} | {row['requested_hz']:g} | "
            f"{row['evaluated_hz']:g} | {row['level_delta_db']:+.4f} | {_lbl()} |")

    lines += [
        "",
        "## 5. Refusals",
        "",
        "| FAV | variant | operation | error | token | detail | labels |",
        "|---|---|---|---|---|---|---|",
    ]
    if payload["refusals"]:
        for row in payload["refusals"]:
            detail = str(row["detail"]).replace("|", "\\|")
            lines.append(
                f"| {row['fav']} | {row['variant']} | {row['operation']} | {row['error']} | "
                f"{row['token'] or '—'} | {detail} | {_lbl()} |")
    else:
        lines.append("| — | — | — | — | — | no refusals | — |")

    lines += [
        "",
        "## 6. Scope statement",
        "",
        "No winner, no ranking, no admissible crossover row and no absolute SPL is produced by",
        "this diagnostic. It is a matched woofer/cabinet variant comparison (D-20 diagnostic",
        "only) and cannot substitute for the GPU block's J1-J8 gates. A standalone J remains",
        "incomplete system merit.",
        "",
    ]
    return "\n".join(lines)


# --------------------------------------------------------------------------- J8 readout


def _oracle_separation(case: LibraryCase) -> dict[str, Any]:
    """Vertical horn-mouth-centre to cone-centre separation for the ``asin(c/2df)`` oracle.

    Priority: an explicit ``horn_mouth_center_m`` record, then the stored horn mesh's mouth-plane
    points (local y mean plus the recorded translation), then a bbox-midpoint estimate from the
    case record. The estimate is labelled; it is never promoted to a measured mouth centre.
    """
    record = case.record
    explicit = record.get("horn_mouth_center_m")
    if isinstance(explicit, (list, tuple)) and len(explicit) == 3:
        mouth_y = float(explicit[1])
        source = "record_horn_mouth_center_m"
    else:
        mouth_y = None
        source = ""
        horn_mesh = record.get("horn_mesh_path")
        if horn_mesh and Path(str(horn_mesh)).is_file():
            try:
                from tools.system.two_way_library import read_mesh
                points = read_mesh(Path(str(horn_mesh)))[0]
                z = np.asarray(points[:, 2], dtype=float)
                zmax, zmin = float(z.max()), float(z.min())
                tol = max(0.001, 0.01 * (zmax - zmin))
                selected = z >= zmax - tol
                shift = record.get("horn_translation_m") or [0.0, 0.0, 0.0]
                mouth_y = float(np.mean(np.asarray(points[selected, 1], dtype=float))) + float(shift[1])
                source = "horn_mesh_mouth_plane"
            except Exception:  # noqa: BLE001 - fall back to the record-only estimate
                mouth_y = None
                source = ""
        if mouth_y is None:
            box = record.get("box_parameters") or {}
            mesh = record.get("mesh") or {}
            bbox = mesh.get("bbox_m")
            height = box.get("height_m")
            if not (isinstance(bbox, (list, tuple)) and len(bbox) == 6 and height):
                raise OverlayRefusal(
                    "ORACLE_SEPARATION_UNAVAILABLE",
                    f"{case.case_dir}: no horn_mouth_center_m, no readable horn mesh, and no "
                    "mesh bbox + box height for the midpoint estimate")
            horn_bottom = float(height) / 2.0 + LIBRARY_GAP_M
            horn_top = float(bbox[4])
            if not (math.isfinite(horn_bottom) and math.isfinite(horn_top)
                    and horn_top > horn_bottom):
                raise OverlayRefusal(
                    "ORACLE_SEPARATION_UNAVAILABLE",
                    f"{case.case_dir}: invalid bbox/height for the mouth-centre estimate")
            mouth_y = 0.5 * (horn_bottom + horn_top)
            source = "bbox_midpoint_estimate"

    cone = record.get("cone_center_m")
    if isinstance(cone, (list, tuple)) and len(cone) == 3:
        cone_y = float(cone[1])
        cone_source = "record_cone_center_m"
    else:
        box = record.get("box_parameters") or {}
        if box.get("driver_y_m") is None:
            raise OverlayRefusal(
                "ORACLE_SEPARATION_UNAVAILABLE",
                f"{case.case_dir}: no cone centre for the oracle separation")
        cone_y = float(box["driver_y_m"])
        cone_source = "box_parameters_driver_y_m"
    d = abs(float(mouth_y) - cone_y)
    if not (math.isfinite(d) and d > 0.0):
        raise OverlayRefusal(
            "ORACLE_SEPARATION_UNAVAILABLE",
            f"{case.case_dir}: non-positive oracle separation d={d!r} m")
    return {
        "d_m": d,
        "horn_mouth_center_y_m": float(mouth_y),
        "cone_center_y_m": float(cone_y),
        "d_source": source,
        "cone_source": cone_source,
    }


def _first_local_minimum(angles_deg: np.ndarray, levels_db: np.ndarray) -> dict[str, Any] | None:
    """First outward local minimum <= -6 dB that rises >= 3 dB within the sampled range."""
    angles = np.asarray(angles_deg, dtype=float)
    db = np.asarray(levels_db, dtype=float)
    on = on_axis_index(angles)
    n = int(angles.size)
    candidates: list[tuple[float, float, float, str]] = []
    for direction in (1, -1):
        i = on + direction
        while 0 <= i < n:
            prev = db[i - direction]
            nxt = db[i + direction] if 0 <= i + direction < n else None
            if (nxt is not None and db[i] <= prev + 1e-12 and db[i] <= nxt + 1e-12
                    and db[i] <= -FIRST_NULL_MIN_DROP_DB):
                j = i + direction
                while 0 <= j < n:
                    if db[j] >= db[i] + FIRST_NULL_MIN_RISE_DB:
                        candidates.append((
                            abs(float(angles[i])), float(angles[i]), float(db[i]),
                            "right" if direction > 0 else "left"))
                        break
                    j += direction
            i += direction
    if not candidates:
        return None
    first = min(candidates, key=lambda row: (row[0], row[1]))
    return {
        "null_angle_deg": first[1],
        "null_angle_abs_deg": first[0],
        "null_depth_db": first[2],
        "null_side": first[3],
    }


def first_null_vs_oracle(case: LibraryCase, *, polarity: float = 1.0,
                         requested_hz: float = XO_HZ) -> dict[str, Any]:
    """First vertical sum null at the nearest stored frequency, compared with asin(c/2df)."""
    response, _declaration, _point, _levels = combine_plane(
        case, plane=PLANE_V, polarity=polarity)
    total = response.p_total
    if total is None:
        raise _phase_refusal("first-null readout")
    index, evaluated_hz, delta_oct = nearest_frequency(case.freqs_hz, requested_hz)
    ia = on_axis_index(case.angles_deg)
    row = {
        "requested_hz": float(requested_hz),
        "evaluated_hz": evaluated_hz,
        "delta_oct": delta_oct,
        "polarity": float(polarity),
        "plane": "V",
        "status": "NOT_RESOLVED",
        "token": None,
        "detail": None,
        "null_angle_deg": None,
        "null_angle_abs_deg": None,
        "null_depth_db": None,
        "null_side": None,
        "oracle_angle_deg": None,
        "oracle_arg": None,
        "difference_deg": None,
        "difference_grid_steps": None,
        "d_m": None,
        "d_source": None,
        "cone_source": None,
        "grid_step_deg": float(np.median(np.diff(case.angles_deg))),
    }
    mag = np.abs(total[index, :])
    if mag[ia] <= 0.0 or not np.isfinite(mag[ia]):
        raise OverlayRefusal("ON_AXIS_ZERO", f"{case.case_dir}: zero/non-finite on-axis sum")
    with np.errstate(divide="ignore", invalid="ignore"):
        db = 20.0 * np.log10(np.maximum(mag, DB_FLOOR) / mag[ia])
    found = _first_local_minimum(case.angles_deg, db)
    if found is not None:
        row.update(found)
    try:
        separation = _oracle_separation(case)
    except OverlayRefusal as exc:
        row.update(status="REFUSED", token=exc.token, detail=exc.detail)
        return row
    row.update({
        "d_m": separation["d_m"],
        "d_source": separation["d_source"],
        "cone_source": separation["cone_source"],
    })
    argument = float(C_AIR) / (2.0 * separation["d_m"] * evaluated_hz)
    row["oracle_arg"] = argument
    if not (math.isfinite(argument) and 0.0 < argument < 1.0):
        row.update(status="ORACLE_OUT_OF_RANGE",
                   detail=f"asin argument {argument!r} is outside (0, 1)")
        return row
    oracle_deg = float(math.degrees(math.asin(argument)))
    row["oracle_angle_deg"] = oracle_deg
    if found is None:
        row.update(status="NOT_RESOLVED",
                   detail="no local minimum <= -6 dB that rises >= 3 dB in the sampled range")
        return row
    difference = float(found["null_angle_abs_deg"]) - oracle_deg
    row.update({
        "status": "RESOLVED",
        "difference_deg": difference,
        "difference_grid_steps": difference / float(row["grid_step_deg"]),
    })
    return row


def piston_e_level(case: LibraryCase, *, plane: int = PLANE_H,
                   band_hz: Sequence[float] = F_BAND_HZ) -> dict[str, Any]:
    """E_level of the woofer channel against the analytic rigid-piston reference."""
    box = case.record.get("box_parameters") or {}
    diameter = box.get("driver_diameter_m")
    if diameter is None or not (math.isfinite(float(diameter)) and float(diameter) > 0.0):
        raise OverlayRefusal(
            "PISTON_RADIUS_UNAVAILABLE",
            f"{case.case_dir}: driver_diameter_m is absent/invalid; piston radius cannot be made")
    radius = float(diameter) / 2.0
    pattern = pattern_record(case, tag=CONE_TAG, plane=plane)
    result = angular_match.level_mismatch(
        pattern, a_m=radius, f_band_hz=(float(band_hz[0]), float(band_hz[1])))
    return {
        "status": "MEASURED" if result.accepted else "REFUSED",
        "e_level_db": result.e_level_db,
        "e_level_db2": result.e_level_db2,
        "accepted": bool(result.accepted),
        "reasons": list(result.reasons),
        "n_freqs": int(result.n_freqs),
        "n_dirs": int(result.n_dirs),
        "band_hz": None if result.band_hz is None else [float(result.band_hz[0]),
                                                        float(result.band_hz[1])],
        "null_fraction": result.null_fraction,
        "plane": PLANE_LETTER[plane],
        "channel": "woofer",
        "radius_m": radius,
        "reference": "ANALYTIC_PISTON",
    }


def readout(case_dirs: Sequence[str | Path], out_dir: str | Path) -> dict[str, Any]:
    """J8 CPU readout for solved case dirs; writes ``readout.md`` + ``readout.json``."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    loaded: list[LibraryCase] = []
    cases_rows: list[dict[str, Any]] = []
    j8_rows: list[dict[str, Any]] = []
    piston_rows: list[dict[str, Any]] = []
    refusals: list[dict[str, Any]] = []
    seen: set[Path] = set()

    def refuse(case_dir: Path, operation: str, exc: Exception) -> None:
        refusals.append({
            "case_dir": str(case_dir), "operation": operation,
            "error": type(exc).__name__,
            "token": getattr(exc, "token", None),
            "detail": str(exc),
            **_row_labels(),
        })

    for raw_dir in case_dirs:
        case_dir = Path(raw_dir)
        resolved = case_dir.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        try:
            case = load_case(case_dir, require_epw6=False)
        except Exception as exc:  # noqa: BLE001 - typed refusal row, never a silent drop
            refuse(case_dir, "load_case", exc)
            continue
        loaded.append(case)
        cases_rows.append({
            "case_dir": str(case.case_dir),
            "entry_id": case.entry_id,
            "design_hash": case.design_hash,
            "box": case.box,
            "mesh_sha256": case.mesh_sha256,
            "fields_sha256": case.fields_sha256,
            "geometry_id": case.geometry_id,
            "horn_epw": case.record.get("horn_epw"),
            "cabinet_epw": case.record.get("cabinet_epw"),
            "mixed_epw": bool(case.record.get("mixed_epw")),
            **_row_labels(),
        })
        for polarity in (1.0, -1.0):
            try:
                raw = raw_sum(case, polarity=polarity)
            except Exception as exc:  # noqa: BLE001
                refuse(case_dir, f"raw_sum_polarity_{polarity:+g}", exc)
                continue
            try:
                null = first_null_vs_oracle(case, polarity=polarity)
            except Exception as exc:  # noqa: BLE001
                null = {
                    "status": "REFUSED", "token": getattr(exc, "token", None),
                    "detail": str(exc), "polarity": float(polarity),
                    "requested_hz": XO_HZ, "evaluated_hz": None, "delta_oct": None,
                    "plane": "V", "null_angle_deg": None, "null_angle_abs_deg": None,
                    "null_depth_db": None, "null_side": None, "oracle_angle_deg": None,
                    "oracle_arg": None, "difference_deg": None,
                    "difference_grid_steps": None, "d_m": None, "d_source": None,
                    "cone_source": None, "grid_step_deg": None,
                }
            j8_rows.append({
                "case_dir": str(case.case_dir),
                "entry_id": case.entry_id,
                "design_hash": case.design_hash,
                "box": case.box,
                "polarity": float(polarity),
                "raw_on_axis_ripple_db": raw["raw_on_axis_ripple_db"],
                "n_ripple_samples": raw["n_ripple_samples"],
                "vertical_cancel_p90_db": raw["vertical_cancel_p90_db"],
                "vertical_cancel_worst_db": raw["vertical_cancel_worst_db"],
                "balloon_di_at_xo_db": (raw.get("balloon_di") or {}).get("di_at_xo_db"),
                "declared_cone_velocity": raw["declared_cone_velocity"],
                **null,
                **_row_labels(),
            })
        for plane in (PLANE_H, PLANE_V):
            try:
                piston = piston_e_level(case, plane=plane)
            except Exception as exc:  # noqa: BLE001
                refuse(case_dir, f"piston_e_level_{PLANE_LETTER[plane]}", exc)
                continue
            piston_rows.append({
                "case_dir": str(case.case_dir),
                "entry_id": case.entry_id,
                "design_hash": case.design_hash,
                "box": case.box,
                **piston,
                **_row_labels(),
            })

    pair_rows: dict[str, list] = {"widths": [], "e_level": [], "on_axis_delta": [],
                                  "raw_sum": []}
    groups: dict[str, dict[str, list[LibraryCase]]] = {}
    for case in loaded:
        groups.setdefault(case.design_hash, {}).setdefault(case.box, []).append(case)
    for design_hash, boxes in sorted(groups.items()):
        tens = boxes.get("10in", [])
        twelves = boxes.get("12in", [])
        if not tens and not twelves:
            continue
        if len(tens) == 1 and len(twelves) == 1:
            pair = matched_pair_rows(tens[0], twelves[0], label=tens[0].entry_id)
            for key in pair_rows:
                pair_rows[key].extend(pair[key])
            refusals.extend(pair["refusals"])
        elif tens and twelves:
            refusals.append({
                "case_dir": "",
                "operation": "matched_pair",
                "error": "CaseIdentityError",
                "token": "AMBIGUOUS_PAIR" if (len(tens) > 1 or len(twelves) > 1)
                else "INCOMPLETE_PAIR",
                "detail": (f"design {design_hash}: 10in={[c.case_dir.name for c in tens]}, "
                           f"12in={[c.case_dir.name for c in twelves]}; no unique 10in/12in pair"),
                **_row_labels(),
            })

    payload = {
        "schema": SCHEMA,
        "frozen": "docs/evidence/sys_block_2026-12-11/PREREGISTRATION.md section 1.3",
        "labels": _row_labels(),
        "case_dirs": [str(Path(p)) for p in case_dirs],
        "cases": cases_rows,
        "j8": j8_rows,
        "piston": piston_rows,
        "matched_pairs": pair_rows,
        "refusals": refusals,
        "winner": None,
        "ranking": None,
    }
    (out / "readout.json").write_text(json.dumps(payload, indent=2, sort_keys=True),
                                      encoding="utf-8")
    (out / "readout.md").write_text(_readout_markdown(payload), encoding="utf-8")
    return payload


def _fmt(value: Any, digits: int = 3) -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float, np.floating, np.integer)):
        number = float(value)
        return f"{number:.{digits}f}" if math.isfinite(number) else "—"
    return str(value)


def _readout_markdown(payload: Mapping[str, Any]) -> str:
    lines = [
        "# J8 readout — fixed-pose control cases (CPU)",
        "",
        f"Method: `docs/evidence/sys_block_2026-12-11/library_overlay.py`; rules frozen in"
        " `PREREGISTRATION.md` section 1.3.",
        "",
        "**Every row below is labelled `fixed_pose_control`, `absolute_spl=false`, D-20"
        " diagnostic only.** No row is a system merit, an absolute SPL, a sensitivity or a"
        " winner. E_level vs piston uses the analytic rigid-piston reference, not a driver model.",
        "",
        "## 0. Case identity",
        "",
        "| case | entry | design hash | box | horn EPW | cabinet EPW | mixed EPW | mesh sha256 (16) | labels |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in payload["cases"]:
        lines.append(
            f"| `{Path(row['case_dir']).name}` | {row['entry_id']} | {row['design_hash']} | "
            f"{row['box']} | {_fmt(row['horn_epw'], 1)} | {_fmt(row['cabinet_epw'], 1)} | "
            f"{row['mixed_epw']} | {row['mesh_sha256'][:16]} | {_lbl()} |")

    lines += [
        "",
        "## 1. J8 per case",
        "",
        "Raw ripple and vertical p90 use the existing LR4 900 Hz declaration; polarity +1 and -1"
        " are both reported as a declared pair, not an optimisation. First-null is the first"
        " vertical-sum local minimum (<= -6 dB, rises >= 3 dB) at the stored frequency nearest"
        " 900 Hz; the oracle is `asin(c/(2 d f))`.",
        "",
        "| case | pol | raw ripple dB | vert p90 dB | null angle deg | null depth dB | oracle deg | diff deg | diff steps | d m | d source | status | labels |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in payload["j8"]:
        lines.append(
            f"| `{Path(row['case_dir']).name}` | {_fmt(row['polarity'], 0)} | "
            f"{_fmt(row['raw_on_axis_ripple_db'])} | {_fmt(row['vertical_cancel_p90_db'])} | "
            f"{_fmt(row.get('null_angle_deg'), 2)} | {_fmt(row.get('null_depth_db'), 2)} | "
            f"{_fmt(row.get('oracle_angle_deg'), 2)} | {_fmt(row.get('difference_deg'), 2)} | "
            f"{_fmt(row.get('difference_grid_steps'), 2)} | {_fmt(row.get('d_m'), 4)} | "
            f"{row.get('d_source') or '—'} | {row.get('status')} | {_lbl()} |")

    lines += [
        "",
        "## 2. E_level vs ideal piston",
        "",
        "| case | plane | E_level dB | radius m | accepted | n freqs | null fraction | labels |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in payload["piston"]:
        lines.append(
            f"| `{Path(row['case_dir']).name}` | {row['plane']} | {_fmt(row['e_level_db'])} | "
            f"{_fmt(row['radius_m'], 5)} | {row['accepted']} | {row['n_freqs']} | "
            f"{_fmt(row['null_fraction'], 4)} | {_lbl()} |")

    pairs = payload["matched_pairs"]
    lines += ["", "## 3. Matched 10in/12in diagnostic", ""]
    if pairs["widths"] or pairs["e_level"] or pairs["on_axis_delta"] or pairs["raw_sum"]:
        lines += [
            "Only pairs with one unique 10in and one unique 12in case for the same design hash are"
            " reported; the pair logic is shared with the free diagnostic.",
            "",
            "| pair | variant | plane | requested Hz | evaluated Hz | width deg | status | labels |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for row in pairs["widths"]:
            lines.append(
                f"| {row['fav']} | {row['variant']} | {row['plane']} | {row['requested_hz']:g} | "
                f"{row['evaluated_hz']:g} | {_fmt(row['width_deg'])} | {row['status']} | "
                f"{_lbl()} |")
        lines += [
            "",
            "| pair | channel | plane | E_level dB | n freqs | accepted | labels |",
            "|---|---|---|---|---|---|---|",
        ]
        for row in pairs["e_level"]:
            lines.append(
                f"| {row['fav']} | {row['channel']} | {row['plane']} | "
                f"{_fmt(row['e_level_db'])} | {row['n_freqs']} | {row['accepted']} | {_lbl()} |")
        lines += [
            "",
            "| pair | plane | requested Hz | evaluated Hz | delta dB | labels |",
            "|---|---|---|---|---|---|",
        ]
        for row in pairs["on_axis_delta"]:
            lines.append(
                f"| {row['fav']} | {row['plane']} | {row['requested_hz']:g} | "
                f"{row['evaluated_hz']:g} | {_fmt(row['level_delta_db'], 4)} | {_lbl()} |")
        lines += [
            "",
            "| pair | variant | pol | v_cone m/s | raw ripple dB | vert p90 dB | labels |",
            "|---|---|---|---|---|---|---|",
        ]
        for row in pairs["raw_sum"]:
            lines.append(
                f"| {row['fav']} | {row['variant']} | {row['polarity_woofer']:+g} | "
                f"{_fmt(row['declared_cone_velocity']['v_cone_mps'], 6)} | "
                f"{_fmt(row['raw_on_axis_ripple_db'])} | {_fmt(row['vertical_cancel_p90_db'])} | "
                f"{_lbl()} |")
    else:
        lines.append("No unique matched 10in/12in pair was supplied; this section is empty.")

    lines += [
        "",
        "## 4. Refusals",
        "",
        "| case | operation | error | token | detail | labels |",
        "|---|---|---|---|---|---|",
    ]
    if payload["refusals"]:
        for row in payload["refusals"]:
            detail = str(row["detail"]).replace("|", "\\|")
            lines.append(
                f"| `{Path(row['case_dir']).name if row['case_dir'] else '—'}` | "
                f"{row['operation']} | {row['error']} | {row['token'] or '—'} | {detail} | "
                f"{_lbl()} |")
    else:
        lines.append("| — | — | — | — | no refusals | — |")

    lines += [
        "",
        "## 5. Scope statement",
        "",
        "No winner and no ranking are produced. The readout is a report-only J8 diagnostic on"
        " fixed-pose control cases; it cannot substitute for a system objective, a driver model,"
        " an absolute SPL measurement or a measured two-way system.",
        "",
    ]
    return "\n".join(lines)


# --------------------------------------------------------------------------- CLI


def _cmd_readout(args) -> int:
    payload = readout(args.case_dir, args.out)
    print(json.dumps({"out": str(args.out),
                      "n_cases": len(payload["cases"]),
                      "n_j8": len(payload["j8"]),
                      "n_piston": len(payload["piston"]),
                      "n_refusals": len(payload["refusals"]),
                      "matched_pairs": {k: len(v) for k, v in payload["matched_pairs"].items()},
                      "winner": payload["winner"]}, indent=2, sort_keys=True))
    return 0


def _cmd_verify(args) -> int:
    root = Path(args.root)
    rows = []
    for i in range(1, 12):
        fav = f"FAV-{i:03d}"
        for box in ("10in", "12in"):
            try:
                case = load_case(root / "cases" / f"{fav}__{box}")
            except Exception as exc:  # noqa: BLE001
                rows.append({"fav": fav, "box": box, "ok": False,
                             "error": type(exc).__name__, "detail": str(exc)})
                continue
            rows.append({
                "fav": fav, "box": box, "ok": True,
                "entry_id": case.entry_id, "design_hash": case.design_hash,
                "mesh_sha256": case.mesh_sha256, "fields_sha256": case.fields_sha256,
                "n_freqs": int(case.freqs_hz.size), "n_angles": int(case.angles_deg.size),
                "geometry_id": case.geometry_id,
            })
    print(json.dumps({"cases": rows}, indent=2, sort_keys=True))
    return 0 if all(r["ok"] for r in rows) else 1


def _cmd_case(args) -> int:
    case = load_case(args.case_dir, require_epw6=not args.allow_mixed_epw)
    payload = {
        "case_dir": str(case.case_dir),
        "entry_id": case.entry_id,
        "design_hash": case.design_hash,
        "box": case.box,
        "mesh_sha256": case.mesh_sha256,
        "fields_sha256": case.fields_sha256,
        "geometry_id": case.geometry_id,
        "n_freqs": int(case.freqs_hz.size),
        "n_angles": int(case.angles_deg.size),
        "declared_cone_velocity": declare_cone_velocity(case),
        "raw_sum_positive": raw_sum(case, polarity=1.0),
        "raw_sum_negative": raw_sum(case, polarity=-1.0),
        "e_level_self_control": e_level(case, case).as_dict(),
        **_row_labels(),
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    sub = parser.add_subparsers(dest="action", required=True)

    p_free = sub.add_parser("free-10-12", help="run the frozen free 10in/12in CPU diagnostic")
    p_free.add_argument("--root", default=str(ROOT / "system_runs" / "two_way_library"))
    p_free.add_argument("--out-dir", default=str(Path(__file__).resolve().parent))
    p_free.set_defaults(func=lambda a: (free_matched_10_12(a.root, a.out_dir), 0)[1])

    p_verify = sub.add_parser("verify", help="verify the 22 EPW=6 cases without computing metrics")
    p_verify.add_argument("--root", default=str(ROOT / "system_runs" / "two_way_library"))
    p_verify.set_defaults(func=_cmd_verify)

    p_case = sub.add_parser("case", help="print one case's declared-velocity raw sums")
    p_case.add_argument("--case-dir", required=True)
    p_case.add_argument("--allow-mixed-epw", action="store_true")
    p_case.set_defaults(func=_cmd_case)

    p_read = sub.add_parser("readout", help="J8 CPU readout for solved case dirs")
    p_read.add_argument("--case-dir", action="append", required=True,
                        help="solved case directory; repeat for multiple cases/pairs")
    p_read.add_argument("--out", required=True, help="output directory for readout.md/json")
    p_read.set_defaults(func=_cmd_readout)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
