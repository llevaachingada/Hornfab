"""Solver-free loading / source-port measurement contract over a stored ``Response``.

WP1 of ``docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md``.  This module is additive: it
does not import ``objective/`` and it does not change any objective, gate or score.  It reads
the already-stored response and computes physical descriptors with explicit basis, support,
coverage and missing-value semantics.

Physical conventions (plan section 4):

* stored native field is ``H_a^-`` (Pa per unit normal acceleration, ``exp(-i omega t)``);
* canonical field is ``H_v^+ = +j omega conj(H_a^-)`` (Pa per m/s, ``exp(+j omega t)``) and
  is obtained with :func:`compare.hornfab_side.accel_to_canonical`;
* peak phasors use the ``1/2`` power factor, RMS phasors do not;
* ``z`` is the normalized specific impedance stored by the solver, ``R = Re(z)`` and the
  engineering reactance is ``X = Im(z)`` as stored (no sign rewrite here);
* nothing is clipped: negative ``Re(z)`` and outside-``[0, 1]`` reflectance proxies are
  reported and flagged, never coerced.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Literal

import numpy as np

from ..compare.hornfab_side import accel_to_canonical
from ..constants import C_AIR, REF_P, RHO_AIR
from ..system.contracts import SourceBasis
from .evidence import EvidenceGrade, artifact_id
from .loudness import SOURCE_TAG, throat_area_m2

__all__ = [
    "SourcePortSpec",
    "LoadingMeasurementSpec",
    "CrossingResult",
    "SustainedOnsetResult",
    "LoadingResult",
    "validate_frequency_grid",
    "first_crossing",
    "sustained_onset_bounded",
    "first_contiguous_interval",
    "integrated_deficit",
    "duration_below",
    "deficit_quantiles",
    "ripple_flags",
    "power_uniform_normal",
    "power_generalized",
    "passivity_margin",
    "plane_wave_mismatch",
    "accepted_power_proxy",
    "spherical_wave_impedance",
    "balloon_quadrature",
    "energy_closure",
    "measurement_id",
    "build_loading_result",
]

_FOUR_PI = 4.0 * math.pi
#: Mirror of ``mesh.sizing.QUADRANT_FACTOR`` used only for provenance.  The module is not
#: imported here (WP constraints forbid mesher imports in this file).
_QUADRANT_MULTIPLIER = {"1234": 1, "12": 2, "14": 2, "1": 4}


# --------------------------------------------------------------------------- helpers


def _plain(value):
    """JSON-safe rendering: numpy -> Python, non-finite -> ``None``, complex -> real/imag."""
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, np.ndarray):
        return [_plain(v) for v in value.tolist()]
    if isinstance(value, np.generic):
        return _plain(value.item())
    if isinstance(value, complex):
        real = float(value.real)
        imag = float(value.imag)
        return {
            "real": real if math.isfinite(real) else None,
            "imag": imag if math.isfinite(imag) else None,
        }
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, bool) or isinstance(value, int) or value is None:
        return value
    if isinstance(value, str):
        return value
    return str(value)


def _finite_float(value) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _response_meta(resp) -> dict:
    return dict(getattr(resp, "meta", None) or {})


def _response_distance_m(resp) -> float | None:
    """Declared observation distance, or ``None`` (never fabricated)."""
    meta = _response_meta(resp)
    candidates = [
        meta.get("distance_m"),
        ((meta.get("solve") or {}).get("observation") or {}).get("distance_m"),
    ]
    for candidate in candidates:
        value = _finite_float(candidate)
        if value is not None and value > 0.0:
            return value
    return None


def _band_bounds(freqs: np.ndarray, lo_hz, hi_hz):
    """Clip a requested band to sampled support; returns (lo, hi, has_span)."""
    lo = _finite_float(lo_hz)
    hi = _finite_float(hi_hz)
    if lo is None or hi is None:
        raise ValueError("band limits must be finite")
    if hi < lo:
        raise ValueError(f"band ({lo!r}, {hi!r}) is not increasing")
    lo_eff = max(lo, float(freqs[0]))
    hi_eff = min(hi, float(freqs[-1]))
    return lo_eff, hi_eff, hi_eff >= lo_eff


def _power_factor(phasor_basis: str) -> float:
    if phasor_basis == "peak":
        return 0.5
    if phasor_basis == "rms":
        return 1.0
    raise ValueError(f"phasor_basis must be 'peak' or 'rms', got {phasor_basis!r}")


# --------------------------------------------------------------------------- data model


@dataclass(frozen=True)
class SourcePortSpec:
    source_tags: tuple[str, ...]
    reference_plane: str | None
    normal_convention: str
    source_basis: Literal[
        "uniform_normal_velocity", "uniform_axial_motion",
        "modal_coefficients", "measured_field", "unknown",
    ]
    native_excitation: str | None
    native_time_convention: str
    canonical_basis: SourceBasis | None
    phasor_basis: Literal["peak", "rms"]
    rho_kg_m3: float
    c_m_s: float
    medium_source: Literal["response_meta", "repo_default_unverified"]
    driven_area_m2: float | None
    projected_interface_area_m2: float | None
    shape: str | None
    diameter_mm: float | None
    cap_radius_mm: float | None
    cap_angle_deg: float | None
    adapter: str | None
    symmetry_multiplier: int
    validity_band_hz: tuple[float, float] | None
    provenance: dict
    missing: tuple[str, ...]
    source_port_id: str

    @classmethod
    def from_response(cls, resp, **overrides) -> "SourcePortSpec":
        """Build the source declaration from a stored ``Response``.

        Only facts present in ``resp.meta`` (or explicitly overridden) are claimed.  Every
        unknown lands in ``missing``; in particular ``source_motion`` is never inferred as
        "normal" and an absent medium is labelled ``repo_default_unverified``.
        """
        meta = _response_meta(resp)
        missing: list[str] = []

        def note(name: str) -> None:
            if name not in missing:
                missing.append(name)

        channel_tags = getattr(resp, "channel_tags", None)
        if channel_tags:
            source_tags = tuple(str(int(tag)) for tag in channel_tags)
        else:
            source_tags = (str(SOURCE_TAG),)

        source_motion = meta.get("source_motion")
        if source_motion is None:
            note("source_motion")
            source_basis_literal = "unknown"
        elif str(source_motion).lower() in ("normal", "normal_velocity", "normal_acceleration"):
            source_basis_literal = "uniform_normal_velocity"
        elif str(source_motion).lower() in ("axial", "axis", "axial_motion"):
            source_basis_literal = "uniform_axial_motion"
        else:
            source_basis_literal = "unknown"

        native_excitation = meta.get("native_excitation")
        if native_excitation is None and source_motion == "normal":
            # Plan section 2.5: solve meta describes unit normal acceleration.  This is the
            # documented repo convention, not a guess about an absent field.
            native_excitation = "unit_normal_acceleration"
        if native_excitation is None:
            note("native_excitation")

        normal_convention = meta.get("normal_convention")
        if normal_convention is None:
            normal_convention = "unknown"
            note("normal_convention")
        normal_convention = str(normal_convention)

        reference_plane = meta.get("reference_plane")
        if reference_plane is None:
            note("reference_plane")
        else:
            reference_plane = str(reference_plane)

        shape = meta.get("shape")
        if shape is None:
            note("shape")
        else:
            shape = str(shape)

        def mm_field(name: str):
            value = meta.get(name)
            if value is None:
                note(name)
                return None
            number = _finite_float(value)
            if number is None:
                note(name)
                return None
            return number

        diameter_mm = mm_field("diameter_mm")
        cap_radius_mm = mm_field("cap_radius_mm")
        cap_angle_deg = mm_field("cap_angle_deg")
        adapter = meta.get("adapter")
        if adapter is None:
            note("adapter")
        else:
            adapter = str(adapter)

        medium = meta.get("medium")
        rho: float | None = None
        c: float | None = None
        if isinstance(medium, dict):
            rho = _finite_float(medium.get("rho_kg_m3", medium.get("rho")))
            c = _finite_float(medium.get("c_m_s", medium.get("c")))
        if rho is not None and c is not None and rho > 0.0 and c > 0.0:
            medium_source = "response_meta"
        else:
            rho = float(RHO_AIR)
            c = float(C_AIR)
            medium_source = "repo_default_unverified"
            note("medium")

        distance_m = _response_distance_m(resp)
        source_geometry_hash = (
            meta.get("source_geometry_hash")
            or meta.get("mesh_sha256")
            or meta.get("design_hash")
        )
        if source_geometry_hash is None:
            note("source_geometry_hash")
        canonical_basis = SourceBasis(
            per_input="normal_velocity_mps",
            distance_m=distance_m,
            angular_frame="hornfab_cuts_hv",
            source_geometry_hash=source_geometry_hash,
        )

        driven_area: float | None = None
        try:
            area = float(throat_area_m2(resp))
        except Exception:  # noqa: BLE001 - report-only helper
            area = float("nan")
        if math.isfinite(area) and area > 0.0:
            driven_area = area
        else:
            note("driven_area_m2")

        projected_area = _finite_float(meta.get("projected_interface_area_m2"))
        if projected_area is None or projected_area <= 0.0:
            projected_area = None
            note("projected_interface_area_m2")

        symmetry_multiplier = meta.get("symmetry_multiplier")
        if symmetry_multiplier is None:
            quadrants = meta.get("quadrants")
            symmetry_multiplier = _QUADRANT_MULTIPLIER.get(str(quadrants))
        if symmetry_multiplier is None:
            symmetry_multiplier = 1
            note("symmetry_multiplier")

        validity_band = meta.get("validity_band_hz")
        validity_band_hz: tuple[float, float] | None = None
        try:
            if validity_band is not None and len(validity_band) == 2:
                lo = _finite_float(validity_band[0])
                hi = _finite_float(validity_band[1])
                if lo is not None and hi is not None and hi > lo:
                    validity_band_hz = (lo, hi)
        except TypeError:
            pass
        if validity_band_hz is None:
            note("validity_band_hz")

        provenance = {
            "source_tag_rule": "response.channel_tags else loudness.SOURCE_TAG",
            "solver_z_convention": meta.get("z_throat_convention"),
            "response_source_motion": source_motion,
            "response_quadrants": meta.get("quadrants"),
            "response_symmetry_plane": meta.get("symmetry_plane"),
            "response_spl_reference": meta.get("spl_reference"),
            "medium_source": medium_source,
            "symmetry_multiplier_rule": (
                "meta.symmetry_multiplier else mesh.sizing QUADRANT_FACTOR convention"
            ),
        }

        base = {
            "source_tags": source_tags,
            "reference_plane": reference_plane,
            "normal_convention": normal_convention,
            "source_basis": source_basis_literal,
            "native_excitation": native_excitation,
            "native_time_convention": str(meta.get("time_convention") or "exp(-i omega t)"),
            "canonical_basis": canonical_basis,
            "phasor_basis": "peak",
            "rho_kg_m3": float(rho),
            "c_m_s": float(c),
            "medium_source": medium_source,
            "driven_area_m2": driven_area,
            "projected_interface_area_m2": projected_area,
            "shape": shape,
            "diameter_mm": diameter_mm,
            "cap_radius_mm": cap_radius_mm,
            "cap_angle_deg": cap_angle_deg,
            "adapter": adapter,
            "symmetry_multiplier": int(symmetry_multiplier),
            "validity_band_hz": validity_band_hz,
            "provenance": provenance,
            "missing": tuple(missing),
            "source_port_id": "",
        }

        valid_fields = set(base)
        for key, value in overrides.items():
            if key not in valid_fields:
                raise TypeError(f"SourcePortSpec.from_response got unknown override {key!r}")
            base[key] = value
            if key in missing:
                missing.remove(key)
        if "rho_kg_m3" in overrides or "c_m_s" in overrides:
            if "medium" in missing:
                missing.remove("medium")
        if "canonical_basis" in overrides and base["canonical_basis"] is not None:
            if "source_geometry_hash" in missing:
                missing.remove("source_geometry_hash")

        base["missing"] = tuple(missing)

        if "source_port_id" not in overrides:
            basis = base["canonical_basis"]
            payload = {
                "source_tags": list(base["source_tags"]),
                "source_basis": base["source_basis"],
                "normal_convention": base["normal_convention"],
                "native_excitation": base["native_excitation"],
                "native_time_convention": base["native_time_convention"],
                "phasor_basis": base["phasor_basis"],
                "rho_kg_m3": base["rho_kg_m3"],
                "c_m_s": base["c_m_s"],
                "medium_source": base["medium_source"],
                "driven_area_m2": base["driven_area_m2"],
                "projected_interface_area_m2": base["projected_interface_area_m2"],
                "shape": base["shape"],
                "diameter_mm": base["diameter_mm"],
                "cap_radius_mm": base["cap_radius_mm"],
                "cap_angle_deg": base["cap_angle_deg"],
                "adapter": base["adapter"],
                "symmetry_multiplier": base["symmetry_multiplier"],
                "validity_band_hz": None if base["validity_band_hz"] is None
                else list(base["validity_band_hz"]),
                "per_input": None if basis is None else basis.per_input,
                "distance_m": None if basis is None else basis.distance_m,
                "angular_frame": None if basis is None else basis.angular_frame,
                "source_geometry_hash": None if basis is None else basis.source_geometry_hash,
            }
            base["source_port_id"] = artifact_id("source_port", payload)

        return cls(**base)

    def to_system_basis(self) -> SourceBasis:
        """The canonical (``exp(+j omega t)``, Pa per m/s) basis declaration."""
        if self.canonical_basis is not None:
            return self.canonical_basis
        return SourceBasis(
            per_input="normal_velocity_mps",
            distance_m=None,
            angular_frame="unknown",
            source_geometry_hash=None,
        )


@dataclass(frozen=True)
class LoadingMeasurementSpec:
    algorithm_version: str = "loading-v1"
    lfp_thresholds: tuple[float, ...] = (0.2, 0.5, 0.7)
    r_min: float = 0.5
    evaluation_band_hz: tuple[float, float] | None = None
    weighting: Literal["equal_log", "custom"] = "equal_log"
    weights: np.ndarray | None = None
    sustained_onset: dict = field(default_factory=dict)
    smoothing: dict = field(default_factory=dict)
    phasor_basis: Literal["peak", "rms"] = "peak"
    power_floor_w: float = 1e-12
    reflection_mode: Literal["proxy", "port"] = "proxy"
    port_mode_verified: bool = False
    evidence_grade: EvidenceGrade = "sampled"
    provenance: dict = field(default_factory=dict)


@dataclass(frozen=True)
class CrossingResult:
    threshold: float
    hz: float | None
    bracket_hz: tuple[float, float] | None
    support: Literal[
        "measured", "interpolated", "censored_low", "unresolved_above", "missing",
    ]
    note: str

    def to_dict(self) -> dict:
        return {
            "threshold": _plain(self.threshold),
            "hz": _plain(self.hz),
            "bracket_hz": _plain(self.bracket_hz),
            "support": self.support,
            "note": self.note,
        }


@dataclass(frozen=True)
class SustainedOnsetResult:
    onset_hz: float | None
    bracket_hz: tuple[float, float] | None
    status: Literal[
        "valid", "censored_low", "not_reached", "unresolved_gap", "missing",
    ]
    hi_hz: float | None
    min_dwell_octaves: float
    max_gap_octaves: float
    first_pass_hz: float | None
    largest_gap_octaves: float | None

    def to_dict(self) -> dict:
        return {
            "onset_hz": _plain(self.onset_hz),
            "bracket_hz": _plain(self.bracket_hz),
            "status": self.status,
            "hi_hz": _plain(self.hi_hz),
            "min_dwell_octaves": _plain(self.min_dwell_octaves),
            "max_gap_octaves": _plain(self.max_gap_octaves),
            "first_pass_hz": _plain(self.first_pass_hz),
            "largest_gap_octaves": _plain(self.largest_gap_octaves),
        }


@dataclass(frozen=True)
class LoadingResult:
    freqs_hz: np.ndarray
    z: np.ndarray
    r: np.ndarray
    x_eng: np.ndarray
    crossings: dict[float, CrossingResult]
    min_r: dict
    sustained_onset: SustainedOnsetResult
    first_contiguous_interval: dict
    duration_below_octaves: float | None
    integrated_deficit: float | None
    worst_deficit: float | None
    quantile_deficit: dict
    reflection_mismatch: np.ndarray | None
    accepted_power_proxy: np.ndarray | None
    power: dict
    quality: dict
    source_port_id: str
    measurement_id: str
    algorithm_version: str
    evidence_grade: EvidenceGrade
    missing: tuple[str, ...]
    warnings: tuple[str, ...]

    def to_dict(self) -> dict:
        """JSON-safe view; non-finite numbers become ``None`` and the reason is in ``missing``."""
        return {
            "freqs_hz": _plain(self.freqs_hz),
            "z": _plain(self.z),
            "r": _plain(self.r),
            "x_eng": _plain(self.x_eng),
            "crossings": {f"{float(k):g}": v.to_dict() for k, v in self.crossings.items()},
            "min_r": _plain(self.min_r),
            "sustained_onset": self.sustained_onset.to_dict(),
            "first_contiguous_interval": _plain(self.first_contiguous_interval),
            "duration_below_octaves": _plain(self.duration_below_octaves),
            "integrated_deficit": _plain(self.integrated_deficit),
            "worst_deficit": _plain(self.worst_deficit),
            "quantile_deficit": _plain(self.quantile_deficit),
            "reflection_mismatch": _plain(self.reflection_mismatch),
            "accepted_power_proxy": _plain(self.accepted_power_proxy),
            "power": _plain(self.power),
            "quality": _plain(self.quality),
            "source_port_id": self.source_port_id,
            "measurement_id": self.measurement_id,
            "algorithm_version": self.algorithm_version,
            "evidence_grade": self.evidence_grade,
            "missing": list(self.missing),
            "warnings": list(self.warnings),
        }


# --------------------------------------------------------------------------- frequency grid


def validate_frequency_grid(freqs_hz) -> np.ndarray:
    """Strict ascending finite positive 1-D grid with at least two samples.

    Duplicates are rejected rather than averaged; a single point cannot support a crossing
    or a deficit integral and is rejected too.
    """
    f = np.asarray(freqs_hz, dtype=float)
    if f.ndim != 1:
        raise ValueError(f"frequency grid must be 1-D, got shape {f.shape}")
    if f.size < 2:
        raise ValueError("frequency grid needs at least two samples")
    if not np.all(np.isfinite(f)):
        raise ValueError("frequency grid contains NaN or infinite values")
    if np.any(f <= 0.0):
        raise ValueError("frequency grid contains non-positive values")
    steps = np.diff(f)
    if np.any(steps == 0.0):
        raise ValueError("frequency grid contains duplicate frequencies")
    if np.any(steps < 0.0):
        raise ValueError("frequency grid is not sorted ascending")
    return f


def first_crossing(freqs_hz, values, threshold) -> CrossingResult:
    """First upward crossing of ``values`` through ``threshold`` on a strict grid.

    Interpolation is linear in the value over ``log2(f)`` inside a bracket of two consecutive
    finite samples.  A non-finite sample between the last below-threshold sample and the first
    above-threshold sample makes the crossing unresolved: it is never bridged.  When the lowest
    usable sample is already above threshold the crossing is censored at the grid start.
    """
    f = validate_frequency_grid(freqs_hz)
    v = np.asarray(values, dtype=float)
    if v.ndim != 1 or v.shape != f.shape:
        raise ValueError(
            f"values shape {v.shape} does not match frequency grid {f.shape}"
        )
    thr = _finite_float(threshold)
    if thr is None:
        raise ValueError("crossing threshold must be finite")

    finite = np.isfinite(v)
    if not finite.any():
        return CrossingResult(thr, None, None, "missing", "no finite values on the grid")

    first = int(np.flatnonzero(finite)[0])
    if v[first] >= thr:
        return CrossingResult(
            thr, float(f[first]), None, "censored_low",
            f"lowest usable sample ({float(f[first]):g} Hz) is already at/above threshold; "
            "the crossing is at or below this grid point",
        )

    last_below = first
    gap_since_below = False
    for i in range(first + 1, f.size):
        if not finite[i]:
            gap_since_below = True
            continue
        if v[i] >= thr:
            if gap_since_below:
                return CrossingResult(
                    thr, None, None, "unresolved_above",
                    "a non-finite sample lies between the last below-threshold sample and "
                    "the first above-threshold sample; interpolation would bridge a gap",
                )
            j = last_below
            z0 = float(v[j])
            z1 = float(v[i])
            if z1 == thr:
                return CrossingResult(
                    thr, float(f[i]), (float(f[j]), float(f[i])), "measured",
                    "sampled value equals the threshold",
                )
            t = (thr - z0) / (z1 - z0)
            log_f = math.log2(float(f[j])) + t * (
                math.log2(float(f[i])) - math.log2(float(f[j]))
            )
            return CrossingResult(
                thr, float(2.0 ** log_f), (float(f[j]), float(f[i])), "interpolated",
                "linear in value over log2(f) inside a finite bracket",
            )
        last_below = i
        gap_since_below = False

    if gap_since_below:
        return CrossingResult(
            thr, None, None, "unresolved_above",
            "no upward crossing in finite support; a non-finite sample could hide it",
        )
    return CrossingResult(
        thr, None, None, "unresolved_above",
        "no upward crossing inside the sampled support (threshold is above the top sample)",
    )


def sustained_onset_bounded(
    freqs_hz, mask, hi_hz, min_dwell_octaves, max_gap_octaves
) -> SustainedOnsetResult:
    """Lowest onset such that every sample in ``[onset, hi]`` passes, with bounded gaps.

    This differs from the historical ``metrics.acoustic_v2._sustained_onset`` (which callers
    must keep): the run here must reach ``hi``, the octave span must be at least the declared
    dwell, every consecutive frequency gap in the run must be no larger than the declared
    maximum, and a pass that exists only at the final sample never qualifies.
    """
    f = validate_frequency_grid(freqs_hz)
    m = np.asarray(mask, dtype=bool)
    if m.ndim != 1 or m.shape != f.shape:
        raise ValueError(f"mask shape {m.shape} does not match frequency grid {f.shape}")
    dwell = _finite_float(min_dwell_octaves)
    max_gap = _finite_float(max_gap_octaves)
    if dwell is None or dwell < 0.0:
        raise ValueError("min_dwell_octaves must be finite and >= 0")
    if max_gap is None or max_gap < 0.0:
        raise ValueError("max_gap_octaves must be finite and >= 0")

    hi = float(f[-1]) if hi_hz is None else _finite_float(hi_hz)
    if hi is None:
        raise ValueError("hi_hz must be finite or None")
    hi_eff = min(hi, float(f[-1]))
    if hi_eff < float(f[0]):
        return SustainedOnsetResult(None, None, "missing", None, dwell, max_gap, None, None)

    in_band = f <= hi_eff
    band_idx = np.flatnonzero(in_band)
    if band_idx.size == 0:
        return SustainedOnsetResult(None, None, "missing", None, dwell, max_gap, None, None)

    passing = m[band_idx]
    first_pass = float(f[band_idx[np.flatnonzero(passing)[0]]]) if passing.any() else None
    k = int(band_idx[-1])
    if not m[k]:
        return SustainedOnsetResult(
            None, None, "not_reached", hi_eff, dwell, max_gap, first_pass, None
        )

    i = k
    while i > int(band_idx[0]) and m[i - 1]:
        i -= 1
    run = f[i:k + 1]
    if run.size < 2:
        # End-of-band-only pass: cannot qualify even when dwell is zero.
        return SustainedOnsetResult(
            None, None, "not_reached", hi_eff, dwell, max_gap, first_pass, None
        )

    span = math.log2(float(run[-1]) / float(run[0]))
    gaps = np.diff(np.log2(run))
    largest = float(gaps.max()) if gaps.size else None
    if span + 1e-12 < dwell:
        return SustainedOnsetResult(
            None, None, "not_reached", hi_eff, dwell, max_gap, first_pass, largest
        )
    if largest is not None and largest > max_gap + 1e-12:
        return SustainedOnsetResult(
            None, None, "unresolved_gap", hi_eff, dwell, max_gap, first_pass, largest
        )

    if i == int(band_idx[0]):
        return SustainedOnsetResult(
            float(f[i]), None, "censored_low", hi_eff, dwell, max_gap, first_pass, largest
        )
    return SustainedOnsetResult(
        float(f[i]), (float(f[i - 1]), float(f[i])), "valid", hi_eff, dwell,
        max_gap, first_pass, largest,
    )


def first_contiguous_interval(freqs_hz, mask, min_dwell_octaves=0.0) -> dict:
    """First contiguous passing run whose octave span reaches ``min_dwell_octaves``."""
    f = validate_frequency_grid(freqs_hz)
    m = np.asarray(mask, dtype=bool)
    if m.ndim != 1 or m.shape != f.shape:
        raise ValueError(f"mask shape {m.shape} does not match frequency grid {f.shape}")
    dwell = _finite_float(min_dwell_octaves)
    if dwell is None or dwell < 0.0:
        raise ValueError("min_dwell_octaves must be finite and >= 0")

    i = 0
    while i < f.size:
        if not m[i]:
            i += 1
            continue
        j = i
        while j + 1 < f.size and m[j + 1]:
            j += 1
        span = math.log2(float(f[j]) / float(f[i]))
        if span + 1e-12 >= dwell:
            return {
                "onset_hz": float(f[i]),
                "end_hz": float(f[j]),
                "bracket_hz": (float(f[i - 1]), float(f[i])) if i > 0 else None,
                "span_octaves": float(span),
                "n_samples": int(j - i + 1),
                "status": "censored_low" if i == 0 else "valid",
                "reason": None,
            }
        i = j + 1

    return {
        "onset_hz": None,
        "end_hz": None,
        "bracket_hz": None,
        "span_octaves": None,
        "n_samples": 0,
        "status": "not_reached",
        "reason": "no contiguous passing interval met min_dwell_octaves",
    }


# --------------------------------------------------------------------------- deficits


def integrated_deficit(freqs_hz, r, lo_hz, hi_hz, r_min, weights=None) -> dict:
    """Trapezoid of ``max(0, r_min - r)`` in ``ln f`` over consecutive finite samples.

    Only intervals whose two endpoints are finite and inside the clipped band contribute;
    NaNs are never interpolated across.  ``coverage_fraction`` is the covered ``ln f`` span
    over the requested (clipped) span.  The integral is not renormalised by coverage; the
    mean over covered support is returned separately.
    """
    f = validate_frequency_grid(freqs_hz)
    values = np.asarray(r, dtype=float)
    if values.ndim != 1 or values.shape != f.shape:
        raise ValueError(f"r shape {values.shape} does not match frequency grid {f.shape}")
    floor = _finite_float(r_min)
    if floor is None:
        raise ValueError("r_min must be finite")
    weight = None
    if weights is not None:
        weight = np.asarray(weights, dtype=float)
        if weight.ndim != 1 or weight.shape != f.shape:
            raise ValueError(f"weights shape {weight.shape} does not match grid {f.shape}")

    lo_eff, hi_eff, has_span = _band_bounds(f, lo_hz, hi_hz)
    if not has_span:
        return {
            "integrated_deficit": None,
            "mean_deficit": None,
            "worst_deficit": None,
            "coverage_fraction": 0.0,
            "covered_ln_span": 0.0,
            "requested_ln_span": 0.0,
            "n_samples": 0,
            "reason": "evaluation_band_outside_sampled_support",
        }

    requested = math.log(hi_eff / lo_eff)
    usable = (f >= lo_eff) & (f <= hi_eff) & np.isfinite(values)
    integral = 0.0
    covered = 0.0
    for i in range(f.size - 1):
        if not (usable[i] and usable[i + 1]):
            continue
        ln_width = math.log(float(f[i + 1]) / float(f[i]))
        d0 = max(0.0, floor - float(values[i]))
        d1 = max(0.0, floor - float(values[i + 1]))
        if weight is not None:
            d0 *= float(weight[i])
            d1 *= float(weight[i + 1])
        integral += 0.5 * (d0 + d1) * ln_width
        covered += ln_width

    n_samples = int(usable.sum())
    worst = None
    if n_samples:
        worst = float(np.max(np.maximum(0.0, floor - values[usable])))

    if covered <= 0.0:
        return {
            "integrated_deficit": None,
            "mean_deficit": None,
            "worst_deficit": worst,
            "coverage_fraction": 0.0,
            "covered_ln_span": 0.0,
            "requested_ln_span": requested,
            "n_samples": n_samples,
            "reason": "no consecutive finite samples inside the evaluation band",
        }

    return {
        "integrated_deficit": float(integral),
        "mean_deficit": float(integral / covered),
        "worst_deficit": worst,
        "coverage_fraction": float(covered / requested),
        "covered_ln_span": float(covered),
        "requested_ln_span": float(requested),
        "n_samples": n_samples,
        "reason": None,
    }


def duration_below(freqs_hz, r, threshold, lo_hz, hi_hz) -> dict:
    """Octaves inside the clipped band where ``r < threshold`` (finite pairs only)."""
    f = validate_frequency_grid(freqs_hz)
    values = np.asarray(r, dtype=float)
    if values.ndim != 1 or values.shape != f.shape:
        raise ValueError(f"r shape {values.shape} does not match frequency grid {f.shape}")
    thr = _finite_float(threshold)
    if thr is None:
        raise ValueError("threshold must be finite")

    lo_eff, hi_eff, has_span = _band_bounds(f, lo_hz, hi_hz)
    if not has_span:
        return {
            "duration_octaves": None,
            "fraction_of_requested": None,
            "fraction_of_covered": None,
            "coverage_fraction": 0.0,
            "covered_ln_span": 0.0,
            "requested_ln_span": 0.0,
            "reason": "evaluation_band_outside_sampled_support",
        }

    requested = math.log(hi_eff / lo_eff)
    usable = (f >= lo_eff) & (f <= hi_eff) & np.isfinite(values)
    duration = 0.0
    covered = 0.0
    for i in range(f.size - 1):
        if not (usable[i] and usable[i + 1]):
            continue
        ln_width = math.log(float(f[i + 1]) / float(f[i]))
        r0 = float(values[i])
        r1 = float(values[i + 1])
        if r0 < thr and r1 < thr:
            fraction = 1.0
        elif r0 >= thr and r1 >= thr:
            fraction = 0.0
        else:
            t = (thr - r0) / (r1 - r0)
            fraction = t if r0 < thr else (1.0 - t)
        duration += fraction * ln_width
        covered += ln_width

    if covered <= 0.0:
        return {
            "duration_octaves": None,
            "fraction_of_requested": None,
            "fraction_of_covered": None,
            "coverage_fraction": 0.0,
            "covered_ln_span": 0.0,
            "requested_ln_span": requested,
            "reason": "no consecutive finite samples inside the evaluation band",
        }

    return {
        "duration_octaves": float(duration / math.log(2.0)),
        "fraction_of_requested": float(duration / requested),
        "fraction_of_covered": float(duration / covered),
        "coverage_fraction": float(covered / requested),
        "covered_ln_span": float(covered),
        "requested_ln_span": float(requested),
        "reason": None,
    }


def deficit_quantiles(
    freqs_hz, r, lo_hz, hi_hz, r_min, quantiles=(0.5, 0.9, 0.95)
) -> dict:
    """Ln-frequency-weighted quantiles of ``max(0, r_min - r)`` over finite in-band samples."""
    f = validate_frequency_grid(freqs_hz)
    values = np.asarray(r, dtype=float)
    if values.ndim != 1 or values.shape != f.shape:
        raise ValueError(f"r shape {values.shape} does not match frequency grid {f.shape}")
    floor = _finite_float(r_min)
    if floor is None:
        raise ValueError("r_min must be finite")
    qs = tuple(float(q) for q in quantiles)
    if any(not (0.0 <= q <= 1.0) for q in qs):
        raise ValueError("quantiles must lie in [0, 1]")

    lo_eff, hi_eff, has_span = _band_bounds(f, lo_hz, hi_hz)
    keys = [f"q{q:g}" for q in qs]
    if not has_span:
        out: dict = {key: None for key in keys}
        out.update({"n_samples": 0, "reason": "evaluation_band_outside_sampled_support"})
        return out

    usable = (f >= lo_eff) & (f <= hi_eff) & np.isfinite(values)
    indices = np.flatnonzero(usable)
    if indices.size == 0:
        out = {key: None for key in keys}
        out.update({"n_samples": 0, "reason": "no finite samples inside the evaluation band"})
        return out

    deficits = np.maximum(0.0, floor - values[indices])
    widths = np.empty(indices.size)
    for pos, index in enumerate(indices):
        left = math.log(float(f[index]) / float(f[index - 1])) if (
            index > 0 and usable[index - 1]
        ) else 0.0
        right = math.log(float(f[index + 1]) / float(f[index])) if (
            index + 1 < f.size and usable[index + 1]
        ) else 0.0
        widths[pos] = max(0.5 * (left + right), 1e-15)

    order = np.argsort(deficits, kind="stable")
    ordered = deficits[order]
    cum = np.cumsum(widths[order])
    cum = cum / cum[-1]
    out = {"n_samples": int(indices.size), "reason": None}
    for key, q in zip(keys, qs):
        pos = int(np.searchsorted(cum, q, side="left"))
        pos = min(pos, ordered.size - 1)
        out[key] = float(ordered[pos])
    return out


def ripple_flags(freqs_hz, r, smooth_fraction=0.1, max_width_octaves=0.1) -> dict:
    """Flag narrow local residual ripples against a moving ln-frequency baseline.

    This is a descriptive screen, not a gate: it never changes a value and missing samples
    only make the baseline unknown (NaN residual) rather than zero.

    ``testable_hz`` lists the samples a ripple could have been flagged at: a finite neighbour on each
    side, the nearer one within ``max_width_octaves``. No flags means "no ripple" there and nowhere else.
    """
    f = validate_frequency_grid(freqs_hz)
    values = np.asarray(r, dtype=float)
    if values.ndim != 1 or values.shape != f.shape:
        raise ValueError(f"r shape {values.shape} does not match frequency grid {f.shape}")
    smooth = _finite_float(smooth_fraction)
    max_width = _finite_float(max_width_octaves)
    if smooth is None or smooth <= 0.0:
        raise ValueError("smooth_fraction must be finite and > 0")
    if max_width is None or max_width < 0.0:
        raise ValueError("max_width_octaves must be finite and >= 0")

    finite = np.isfinite(values)
    if int(finite.sum()) < 3:
        return {
            "flags": [],
            "n_flags": 0,
            "residual": np.full(f.shape, np.nan),
            "baseline": np.full(f.shape, np.nan),
            "status": "missing",
            "reason": "fewer than three finite samples",
            "max_width_octaves": float(max_width),
            "testable_hz": [],
        }

    log_f = np.log2(f)
    half_width = max(0.5 * smooth * float(log_f[-1] - log_f[0]), 1e-12)
    baseline = np.full(f.shape, np.nan)
    residual = np.full(f.shape, np.nan)
    for i in np.flatnonzero(finite):
        window = finite & (np.abs(log_f - log_f[i]) <= half_width)
        baseline[i] = float(np.mean(values[window]))
        residual[i] = float(values[i] - baseline[i])

    flags, testable = [], []
    finite_idx = np.flatnonzero(finite)
    for pos in range(1, finite_idx.size - 1):
        i = int(finite_idx[pos])
        left = int(finite_idx[pos - 1])
        right = int(finite_idx[pos + 1])
        width = min(
            float(log_f[i] - log_f[left]), float(log_f[right] - log_f[i])
        )
        if width > max_width + 1e-12:
            continue
        testable.append(float(f[i]))
        left_slope = values[i] - values[left]
        right_slope = values[right] - values[i]
        if left_slope == 0.0 or right_slope == 0.0:
            continue
        if left_slope * right_slope >= 0.0:
            continue
        flags.append({
            "hz": float(f[i]),
            "residual": float(residual[i]),
            "kind": "dip" if left_slope < 0.0 else "peak",
            "width_octaves": width,
        })

    return {
        "flags": flags,
        "n_flags": len(flags),
        "residual": residual,
        "baseline": baseline,
        "status": "valid",
        "reason": None,
        "max_width_octaves": float(max_width),
        "testable_hz": testable,
    }


# --------------------------------------------------------------------------- power / passivity


def power_uniform_normal(area_m2, z, velocity, phasor_basis) -> np.ndarray:
    """Power of a uniform-normal source: ``P = factor rho c S Re(z) |v|^2``.

    ``factor`` is ``0.5`` for peak phasors and ``1`` for RMS phasors.  A missing/invalid area
    or impedance returns NaN (never a nominal area, never a zero); negative ``Re(z)`` is kept.
    """
    factor = _power_factor(phasor_basis)
    velocity_array = np.asarray(velocity, dtype=complex)
    if z is None:
        return np.full(velocity_array.shape, np.nan, dtype=float)
    z_array = np.asarray(z, dtype=complex)
    try:
        area = float(area_m2) if area_m2 is not None else float("nan")
    except (TypeError, ValueError):
        area = float("nan")
    if not math.isfinite(area) or area <= 0.0:
        shape = np.broadcast_shapes(z_array.shape, velocity_array.shape)
        return np.full(shape, np.nan, dtype=float)

    rho = float(RHO_AIR)
    c = float(C_AIR)
    out = factor * rho * c * area * np.real(z_array) * np.abs(velocity_array) ** 2
    return np.asarray(out, dtype=float)


def power_generalized(q, e, phasor_basis) -> np.ndarray:
    """General-modal power ``Re(q^H e)`` with the peak/RMS factor."""
    factor = _power_factor(phasor_basis)
    q_array = np.asarray(q, dtype=complex)
    e_array = np.asarray(e, dtype=complex)
    if q_array.shape != e_array.shape:
        raise ValueError(f"q shape {q_array.shape} != e shape {e_array.shape}")
    return np.asarray(factor * np.real(np.sum(np.conj(q_array) * e_array, axis=-1)),
                      dtype=float)


def passivity_margin(z_matrix, tolerance=1e-9) -> dict:
    """Smallest eigenvalue of ``(Z + Z^H)/2``; negative beyond tolerance is invalid.

    No clipping: the returned eigenvalue is the raw one.  Accepts one square matrix or a
    stack ``(n_freq, n, n)``.
    """
    tol = _finite_float(tolerance)
    if tol is None or tol < 0.0:
        raise ValueError("tolerance must be finite and >= 0")
    z = np.asarray(z_matrix, dtype=complex)
    if z.ndim == 2:
        mats = z[None, :, :]
        squeeze = True
    elif z.ndim == 3:
        mats = z
        squeeze = False
    else:
        raise ValueError(f"z_matrix must be (n, n) or (n_freq, n, n), got {z.shape}")
    if mats.shape[1] != mats.shape[2]:
        raise ValueError(f"z_matrix must be square, got {mats.shape[1:]}")

    minima = np.empty(mats.shape[0], dtype=float)
    for i in range(mats.shape[0]):
        hermitian = 0.5 * (mats[i] + mats[i].conj().T)
        minima[i] = float(np.linalg.eigvalsh(hermitian).min())
    valid = minima >= -tol

    return {
        "min_eigenvalue": float(minima[0]) if squeeze else minima,
        "valid": bool(valid[0]) if squeeze else valid,
        "all_valid": bool(np.all(valid)),
        "tolerance": float(tol),
        "n_frequencies": int(mats.shape[0]),
        "reason": None if bool(np.all(valid))
        else "Hermitian part has a negative eigenvalue beyond tolerance",
    }


def plane_wave_mismatch(z) -> np.ndarray:
    """``|Gamma|`` with ``Gamma = (z - 1)/(z + 1)`` (a plane-wave reference mismatch)."""
    z_array = np.asarray(z, dtype=complex)
    with np.errstate(divide="ignore", invalid="ignore"):
        gamma = (z_array - 1.0) / (z_array + 1.0)
    return np.asarray(np.abs(gamma), dtype=float)


def accepted_power_proxy(z) -> np.ndarray:
    """``1 - |Gamma|^2``; deliberately not clipped (an inconsistent proxy stays visible)."""
    mismatch = plane_wave_mismatch(z)
    return np.asarray(1.0 - mismatch ** 2, dtype=float)


def spherical_wave_impedance(kr) -> np.ndarray:
    """Engineering outgoing-spherical normalized impedance at ``kr``.

    ``z = (kr)^2/(1 + (kr)^2) + j kr/(1 + (kr)^2)``.  At ``kr = 0.5`` this is
    ``0.2 + 0.4j``; its plane-wave ``|Gamma|^2`` is ``0.5`` despite there being no incoming
    spherical mode.
    """
    kr_array = np.asarray(kr, dtype=float)
    denom = 1.0 + kr_array ** 2
    return np.asarray(kr_array ** 2 / denom + 1j * kr_array / denom, dtype=complex)


# --------------------------------------------------------------------------- balloon


def balloon_quadrature(resp) -> dict:
    """Validate a regular theta/phi balloon grid and return ``sin(theta)`` weights at ``4 pi``.

    Accepts only a declared ``meta.balloon_grid = [n_theta, n_phi]`` with theta-major,
    regular theta/phi sampling.  An arbitrary point cloud (directions without that grid) is
    ``unsupported``.  A missing balloon field is ``missing``; a field with a zero or
    non-finite mean power is ``invalid`` (never a silent 0 dB directivity).
    """
    meta = _response_meta(resp)
    grid = meta.get("balloon_grid")
    layout = meta.get("balloon_layout")
    directions = getattr(resp, "balloon_dirs", None)
    spl = getattr(resp, "spl_balloon_db", None)

    if grid is None:
        if directions is not None:
            return {
                "status": "unsupported",
                "grid": None,
                "weights": None,
                "sum_sr": None,
                "layout": layout,
                "reason": "arbitrary point grid: meta.balloon_grid is absent",
                "mean_power": None,
                "directivity_db": None,
            }
        return {
            "status": "missing",
            "grid": None,
            "weights": None,
            "sum_sr": None,
            "layout": layout,
            "reason": "no balloon grid, directions or field stored",
            "mean_power": None,
            "directivity_db": None,
        }

    try:
        n_theta, n_phi = int(grid[0]), int(grid[1])
    except (TypeError, ValueError, IndexError):
        return {
            "status": "unsupported",
            "grid": None,
            "weights": None,
            "sum_sr": None,
            "layout": layout,
            "reason": f"meta.balloon_grid is not a [n_theta, n_phi] pair: {grid!r}",
            "mean_power": None,
            "directivity_db": None,
        }
    if n_theta < 2 or n_phi < 1:
        return {
            "status": "unsupported",
            "grid": (n_theta, n_phi),
            "weights": None,
            "sum_sr": None,
            "layout": layout,
            "reason": "balloon grid too small for a regular quadrature",
            "mean_power": None,
            "directivity_db": None,
        }

    theta = np.linspace(0.0, math.pi, n_theta)
    d_theta = math.pi / (n_theta - 1)
    theta_weights = np.full(n_theta, d_theta)
    theta_weights[0] *= 0.5
    theta_weights[-1] *= 0.5
    d_phi = _FOUR_PI / (2.0 * n_phi)
    raw = np.repeat(theta_weights * np.sin(theta), n_phi) * d_phi
    raw_sum = float(raw.sum())
    if not math.isfinite(raw_sum) or raw_sum <= 0.0:
        return {
            "status": "unsupported",
            "grid": (n_theta, n_phi),
            "weights": None,
            "sum_sr": None,
            "layout": layout,
            "reason": "quadrature has a non-positive raw weight sum",
            "mean_power": None,
            "directivity_db": None,
        }
    weights = raw * (_FOUR_PI / raw_sum)
    weights_sum = float(weights.sum())

    if directions is not None:
        dirs = np.asarray(directions, dtype=float)
        expected = n_theta * n_phi
        if dirs.shape != (expected, 3):
            return {
                "status": "unsupported",
                "grid": (n_theta, n_phi),
                "weights": None,
                "sum_sr": None,
                "layout": layout,
                "reason": f"balloon_dirs shape {dirs.shape} != ({expected}, 3)",
                "mean_power": None,
                "directivity_db": None,
            }
        theta_dirs = np.arccos(np.clip(dirs[:, 2], -1.0, 1.0)).reshape(n_theta, n_phi)
        if float(np.max(np.ptp(theta_dirs, axis=1))) > 1e-6 or (
            float(np.max(np.abs(theta_dirs[:, 0] - theta))) > 1e-6
        ):
            return {
                "status": "unsupported",
                "grid": (n_theta, n_phi),
                "weights": None,
                "sum_sr": None,
                "layout": layout,
                "reason": "balloon directions do not form a regular theta-major grid",
                "mean_power": None,
                "directivity_db": None,
            }

    result = {
        "status": "valid",
        "grid": (n_theta, n_phi),
        "weights": weights,
        "sum_sr": weights_sum,
        "layout": layout,
        "reason": None,
        "mean_power": None,
        "directivity_db": None,
    }
    if spl is None:
        result["status"] = "missing"
        result["reason"] = "spl_balloon_db is not stored"
        return result

    field = np.asarray(spl, dtype=float)
    if field.ndim != 2 or field.shape[1] != n_theta * n_phi:
        result["status"] = "unsupported"
        result["reason"] = (
            f"spl_balloon_db shape {field.shape} does not match grid "
            f"({n_theta}, {n_phi})"
        )
        return result

    with np.errstate(over="ignore", under="ignore", invalid="ignore"):
        linear = 10.0 ** (field / 10.0)
    integral = linear @ weights
    mean_power = integral / _FOUR_PI
    peak = np.max(linear, axis=1) if linear.size else np.zeros(field.shape[0])
    valid = np.isfinite(mean_power) & (mean_power > 0.0)
    directivity = np.full(field.shape[0], np.nan, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        directivity[valid] = 10.0 * np.log10(peak[valid] / mean_power[valid])

    result["mean_power"] = mean_power
    result["directivity_db"] = directivity
    result["valid_mask"] = valid
    if not bool(np.all(valid)):
        result["status"] = "invalid" if not bool(np.any(valid)) else "partial"
        result["reason"] = (
            "one or more frequencies have a non-finite/zero mean power; directivity is null "
            "there rather than 0 dB"
        )
    return result


# --------------------------------------------------------------------------- energy closure


def energy_closure(resp, source_spec, spec) -> dict:
    """Compare throat-injected power with far-field balloon power per unit source velocity.

    Peak phasors use ``1/2`` on both sides; RMS phasors use no ``1/2``.  Denominators below
    ``spec.power_floor_w`` leave the relative error undefined (``None``), never zero.  A
    missing/partial balloon or missing area is reported, never imputed.
    """
    freqs = validate_frequency_grid(resp.freqs_hz)
    missing: list[str] = []

    area = source_spec.driven_area_m2
    if area is None or not math.isfinite(float(area)) or float(area) <= 0.0:
        missing.append("driven_area_m2")
    z = getattr(resp, "z_throat", None)
    if z is None:
        missing.append("z_throat")
    distance = _response_distance_m(resp)
    if distance is None:
        missing.append("distance_m")
    quad = balloon_quadrature(resp)
    if quad.get("status") not in ("valid", "partial"):
        missing.append("balloon_quadrature")
    if getattr(resp, "p_balloon", None) is None and getattr(resp, "spl_balloon_db", None) is None:
        missing.append("balloon_pressure")

    if missing:
        return {
            "status": "missing",
            "injected_power_w": None,
            "radiated_power_w": None,
            "error_w": None,
            "relative_error": None,
            "masked_denominator_count": 0,
            "n_finite": 0,
            "phasor_basis": spec.phasor_basis,
            "distance_m": distance,
            "driven_area_m2": area,
            "balloon_quadrature": quad.get("status"),
            "missing": tuple(dict.fromkeys(missing)),
            "reason": "required closure input is missing",
        }

    weights = quad["weights"]
    n_dirs = weights.size
    if getattr(resp, "p_balloon", None) is not None:
        pressure_velocity = accel_to_canonical(resp.p_balloon, freqs)
        if pressure_velocity.ndim != 2 or pressure_velocity.shape[1] != n_dirs:
            return {
                "status": "invalid",
                "reason": (
                    f"p_balloon shape {pressure_velocity.shape} does not match balloon "
                    f"quadrature ({n_dirs} directions)"
                ),
                "missing": tuple(),
                "injected_power_w": None,
                "radiated_power_w": None,
                "error_w": None,
                "relative_error": None,
                "masked_denominator_count": 0,
                "n_finite": 0,
                "phasor_basis": spec.phasor_basis,
                "distance_m": distance,
                "driven_area_m2": area,
                "balloon_quadrature": quad.get("status"),
            }
        power_density = np.abs(pressure_velocity) ** 2
    else:
        field = np.asarray(resp.spl_balloon_db, dtype=float)
        if field.ndim != 2 or field.shape[1] != n_dirs:
            return {
                "status": "invalid",
                "reason": (
                    f"spl_balloon_db shape {field.shape} does not match balloon "
                    f"quadrature ({n_dirs} directions)"
                ),
                "missing": tuple(),
                "injected_power_w": None,
                "radiated_power_w": None,
                "error_w": None,
                "relative_error": None,
                "masked_denominator_count": 0,
                "n_finite": 0,
                "phasor_basis": spec.phasor_basis,
                "distance_m": distance,
                "driven_area_m2": area,
                "balloon_quadrature": quad.get("status"),
            }
        # dB re 20 uPa per unit acceleration -> pressure per unit velocity magnitude.
        pressure_accel = REF_P * 10.0 ** (field / 20.0)
        pressure_velocity_mag = pressure_accel * (2.0 * math.pi * freqs)[:, None]
        power_density = pressure_velocity_mag ** 2

    factor = _power_factor(spec.phasor_basis)
    rho = float(source_spec.rho_kg_m3)
    c = float(source_spec.c_m_s)
    if distance is None or area is None:
        raise AssertionError("closure inputs were not narrowed")  # pragma: no cover
    distance_value = float(distance)
    area_value = float(area)
    finite_rows = np.all(np.isfinite(power_density), axis=1)
    radiated = np.full(freqs.size, np.nan, dtype=float)
    if finite_rows.any():
        radiated[finite_rows] = (
            factor * distance_value ** 2 / (rho * c)
            * (power_density[finite_rows] @ weights)
        )

    injected = power_uniform_normal(area, z, 1.0, spec.phasor_basis)
    injected = np.asarray(injected, dtype=float)
    if injected.shape != freqs.shape:
        return {
            "status": "invalid",
            "reason": f"injected power shape {injected.shape} != grid {freqs.shape}",
            "missing": tuple(),
            "injected_power_w": injected,
            "radiated_power_w": radiated,
            "error_w": None,
            "relative_error": None,
            "masked_denominator_count": 0,
            "n_finite": 0,
            "phasor_basis": spec.phasor_basis,
            "distance_m": distance,
            "driven_area_m2": area,
            "balloon_quadrature": quad.get("status"),
        }

    usable = finite_rows & np.isfinite(injected)
    error = np.full(freqs.size, np.nan, dtype=float)
    error[usable] = radiated[usable] - injected[usable]
    floor = float(spec.power_floor_w)
    masked = np.abs(injected) < floor
    relative = np.full(freqs.size, np.nan, dtype=float)
    defined = usable & ~masked
    relative[defined] = error[defined] / injected[defined]

    status = "valid" if bool(np.all(usable)) else (
        "partial" if bool(np.any(usable)) else "invalid"
    )
    return {
        "status": status,
        "injected_power_w": injected,
        "radiated_power_w": radiated,
        "error_w": error,
        "relative_error": relative,
        "masked_denominator_count": int(masked.sum()),
        "n_finite": int(usable.sum()),
        "phasor_basis": spec.phasor_basis,
        "distance_m": distance_value,
        "driven_area_m2": area_value,
        "balloon_quadrature": quad.get("status"),
        "missing": tuple(),
        "reason": None if status == "valid"
        else "some frequencies are non-finite or unmeasurable",
    }


# --------------------------------------------------------------------------- ids / build


def _id_safe(value):
    """Deterministic id payload conversion (non-finite -> None, complex -> real/imag)."""
    return _plain(value)


def measurement_id(source_port_id, spec, freq_mask) -> str:
    """Deterministic measurement id from the source, algorithm spec and frequency mask."""
    mask = np.asarray(freq_mask)
    if mask.dtype == bool:
        mask_payload = {
            "kind": "index_mask",
            "indices": [int(i) for i in np.flatnonzero(mask.ravel())],
        }
    else:
        mask_payload = {"kind": "values", "values": _plain(mask.ravel())}

    weights = None
    if spec.weights is not None:
        weights = _plain(np.asarray(spec.weights, dtype=float).ravel())
    payload = {
        "source_port_id": str(source_port_id),
        "algorithm_version": spec.algorithm_version,
        "lfp_thresholds": [float(t) for t in spec.lfp_thresholds],
        "r_min": float(spec.r_min),
        "evaluation_band_hz": None if spec.evaluation_band_hz is None
        else [float(v) for v in spec.evaluation_band_hz],
        "weighting": spec.weighting,
        "weights": weights,
        "sustained_onset": _id_safe(spec.sustained_onset),
        "smoothing": _id_safe(spec.smoothing),
        "phasor_basis": spec.phasor_basis,
        "power_floor_w": float(spec.power_floor_w),
        "reflection_mode": spec.reflection_mode,
        "port_mode_verified": bool(spec.port_mode_verified),
        "evidence_grade": spec.evidence_grade,
        "provenance": _id_safe(spec.provenance),
        "freq_mask": mask_payload,
    }
    return artifact_id("loading_measurement", payload)


def build_loading_result(resp, source_spec, spec) -> LoadingResult:
    """Build the full additive loading result from a stored ``Response``.

    All physical quantities are derived from stored fields only.  Missing inputs are ``None``
    (scalars) or NaN arrays with an entry in ``missing`` and a reason; no fallback area,
    impedance or balloon is invented.
    """
    freqs = validate_frequency_grid(getattr(resp, "freqs_hz", None))
    missing: list[str] = list(source_spec.missing)
    warnings: list[str] = []

    def add_missing(name: str) -> None:
        if name not in missing:
            missing.append(name)

    def warn(text: str) -> None:
        if text not in warnings:
            warnings.append(text)

    z_raw = getattr(resp, "z_throat", None)
    if z_raw is None:
        z = np.full(freqs.shape, np.nan + 1j * np.nan, dtype=complex)
        r = np.full(freqs.shape, np.nan, dtype=float)
        x_eng = np.full(freqs.shape, np.nan, dtype=float)
        add_missing("z_throat")
        warn("z_throat_missing")
    else:
        z = np.asarray(z_raw, dtype=complex)
        if z.ndim != 1 or z.shape != freqs.shape:
            raise ValueError(
                f"z_throat shape {z.shape} does not match frequency grid {freqs.shape}"
            )
        r = np.asarray(np.real(z), dtype=float)
        x_eng = np.asarray(np.imag(z), dtype=float)

    if spec.evaluation_band_hz is None:
        lo_requested, hi_requested = float(freqs[0]), float(freqs[-1])
    else:
        lo_requested, hi_requested = (
            float(spec.evaluation_band_hz[0]), float(spec.evaluation_band_hz[1])
        )
    lo_eff, hi_eff, has_span = _band_bounds(freqs, lo_requested, hi_requested)
    if not has_span:
        add_missing("evaluation_band")
    in_band = (freqs >= lo_eff) & (freqs <= hi_eff)
    finite_r = np.isfinite(r)
    usable = in_band & finite_r

    crossings: dict[float, CrossingResult] = {}
    for threshold in spec.lfp_thresholds:
        if z_raw is None:
            crossings[float(threshold)] = CrossingResult(
                float(threshold), None, None, "missing", "z_throat is not stored"
            )
        else:
            crossings[float(threshold)] = first_crossing(freqs, r, threshold)

    if usable.any():
        usable_idx = np.flatnonzero(usable)
        worst_idx = int(usable_idx[int(np.argmin(r[usable_idx]))])
        coverage = float(usable.sum() / max(int(in_band.sum()), 1))
        min_r = {
            "min_re_z": float(r[worst_idx]),
            "hz": float(freqs[worst_idx]),
            "band_hz": (float(lo_eff), float(hi_eff)),
            "coverage_fraction": coverage,
            "reason": None,
        }
    else:
        min_r = {
            "min_re_z": None,
            "hz": None,
            "band_hz": (float(lo_eff), float(hi_eff)) if has_span else None,
            "coverage_fraction": 0.0,
            "reason": "no finite Re(z) inside the evaluation band",
        }

    onset_cfg = dict(spec.sustained_onset or {})
    min_dwell = float(onset_cfg.get("min_dwell_octaves", 0.5))
    max_gap = float(onset_cfg.get("max_gap_octaves", 0.5))
    threshold_mask = finite_r & (r >= float(spec.r_min))
    if z_raw is None:
        sustained = SustainedOnsetResult(
            None, None, "missing", float(hi_eff) if has_span else None, min_dwell, max_gap,
            None, None,
        )
    else:
        sustained = sustained_onset_bounded(
            freqs, threshold_mask, hi_eff, min_dwell, max_gap
        )

    contiguous = first_contiguous_interval(
        freqs, threshold_mask,
        min_dwell_octaves=float(onset_cfg.get("first_contiguous_min_dwell_octaves", 0.0)),
    )

    deficit = integrated_deficit(
        freqs, r, lo_eff, hi_eff, spec.r_min, weights=spec.weights
    )
    below = duration_below(freqs, r, spec.r_min, lo_eff, hi_eff)
    quantiles = deficit_quantiles(freqs, r, lo_eff, hi_eff, spec.r_min)

    if z_raw is None:
        reflection_mismatch = None
        accepted_proxy = None
        accepted_bad = np.zeros(freqs.shape, dtype=bool)
    else:
        reflection_mismatch = plane_wave_mismatch(z)
        accepted_proxy = accepted_power_proxy(z)
        with np.errstate(invalid="ignore"):
            accepted_bad = (
                ~np.isfinite(accepted_proxy) | (accepted_proxy < 0.0) | (accepted_proxy > 1.0)
            )

    area = source_spec.driven_area_m2
    projected_area = source_spec.projected_interface_area_m2
    if area is None or not math.isfinite(float(area)) or float(area) <= 0.0:
        power = {
            "phasor_basis": spec.phasor_basis,
            "driven_area_m2": None,
            "projected_interface_area_m2": projected_area,
            "power_w": None,
            "power_projected_area_w": None,
            "unit_source_velocity": True,
            "reason": "driven_area_m2 is missing/invalid; no nominal area substituted",
        }
        warn("driven_area_m2_missing_power_unresolved")
    else:
        power_w = power_uniform_normal(area, z, 1.0, spec.phasor_basis)
        projected_power = (
            power_uniform_normal(projected_area, z, 1.0, spec.phasor_basis)
            if projected_area is not None else None
        )
        power = {
            "phasor_basis": spec.phasor_basis,
            "driven_area_m2": float(area),
            "projected_interface_area_m2": projected_area,
            "power_w": power_w,
            "power_projected_area_w": projected_power,
            "unit_source_velocity": True,
            "reason": None if z_raw is not None else "z_throat is missing",
        }
        if projected_power is not None:
            power["projected_area_note"] = (
                "diagnostic only; projected interface area is never substituted for the "
                "driven cap area"
            )
    if spec.phasor_basis != source_spec.phasor_basis:
        warn("phasor_basis_mismatch_between_source_and_measurement_spec")
    if spec.reflection_mode == "port" and not spec.port_mode_verified:
        warn("port_mode_requested_without_verified_port_geometry_using_plane_wave_proxy")

    quad = balloon_quadrature(resp)
    if quad.get("status") == "unsupported":
        warn("balloon_grid_unsupported")
    elif quad.get("status") == "missing":
        add_missing("balloon_quadrature")
    closure = energy_closure(resp, source_spec, spec)

    negative_count = int(np.count_nonzero(r < 0.0)) if z_raw is not None else 0
    if negative_count:
        warn("negative_re_z_present_not_clipped")
    if bool(np.any(accepted_bad)):
        warn("accepted_power_proxy_outside_[0,1]_inconsistent_not_clipped")

    quality = {
        "n_frequencies": int(freqs.size),
        "n_finite_re_z": int(np.count_nonzero(finite_r)),
        "negative_re_z_count": negative_count,
        "negative_re_z_present": bool(negative_count),
        "accepted_proxy_outside_unit_count": int(np.count_nonzero(accepted_bad)),
        "accepted_proxy_inconsistent": bool(np.any(accepted_bad)),
        "reflection_mode": spec.reflection_mode,
        "port_mode_verified": bool(spec.port_mode_verified),
        "evaluation_band_hz": (float(lo_eff), float(hi_eff)) if has_span else None,
        "in_band_coverage_fraction": (
            float(usable.sum() / int(in_band.sum())) if int(in_band.sum()) else 0.0
        ),
        "balloon_quadrature": quad.get("status"),
        "energy_closure_status": closure.get("status"),
    }

    missing_sorted = tuple(sorted(dict.fromkeys(missing)))
    mid = measurement_id(source_spec.source_port_id, spec, usable)

    return LoadingResult(
        freqs_hz=freqs,
        z=z,
        r=r,
        x_eng=x_eng,
        crossings=crossings,
        min_r=min_r,
        sustained_onset=sustained,
        first_contiguous_interval=contiguous,
        duration_below_octaves=below["duration_octaves"],
        integrated_deficit=deficit["integrated_deficit"],
        worst_deficit=deficit["worst_deficit"],
        quantile_deficit=quantiles,
        reflection_mismatch=reflection_mismatch,
        accepted_power_proxy=accepted_proxy,
        power=power,
        quality=quality,
        source_port_id=source_spec.source_port_id,
        measurement_id=mid,
        algorithm_version=spec.algorithm_version,
        evidence_grade=spec.evidence_grade,
        missing=missing_sorted,
        warnings=tuple(warnings),
    )
