"""WP6 R0 retrospective plane-wave reflection diagnostics (CPU only).

This module is the additive R0 surface of ``docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md``
section "WP5 + WP6 R0".  It is a *reference* diagnostic, not a measurement:

* the stored ``z_throat`` is a normalized specific impedance at a surface cap, so
  ``Gamma = (z - 1)/(z + 1)`` is a **plane-wave reference mismatch**, never a measured
  reflectance;
* no IFFT, no group delay, no causal localization, no "first bounce", no impulse/ETC/CSD and
  no time-domain claim exists anywhere in this module;
* an output carries ``proxy_only=True``, ``port_mode_verified=False``, ``sparse_grid=True``
  and ``impulse_available=False``;
* missing data is ``None``/NaN plus a reason, never a fabricated zero, and nothing is clipped.

The three reference metrics are re-exported from :mod:`hornlab_search.metrics.loading` so
there is exactly one implementation:

``plane_wave_mismatch``, ``accepted_power_proxy``, ``spherical_wave_impedance``.

Time convention: the canonical analysis convention is ``exp(+j omega t)`` (plan section 4.1),
so a round trip over a distance ``d`` multiplies a reflection coefficient by
``exp(-2 j k d)`` with ``k = 2*pi*f/c``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Literal, cast

import numpy as np

from .evidence import EvidenceGrade, artifact_id
from .loading import (
    SourcePortSpec,
    accepted_power_proxy,
    plane_wave_mismatch,
    power_uniform_normal,
    ripple_flags,
    spherical_wave_impedance,
    validate_frequency_grid,
)

__all__ = [
    "REFLECTION_ALGORITHM_VERSION",
    "ReflectionMeasurementSpec",
    "plane_wave_mismatch",
    "accepted_power_proxy",
    "spherical_wave_impedance",
    "port_reflection",
    "port_reflection_diagnostic",
    "translate_reflection_phase",
    "reflection_result",
]

REFLECTION_ALGORITHM_VERSION = "reflection-r0-v1"

#: Documented floor for ``z + 1`` (and for the ``p/q`` denominator).  Below it the quotient is
#: numerically meaningless, so the result is NaN + reason rather than a huge or zero value.
DENOM_FLOOR = 1e-12

_FOUR_PI = 4.0 * math.pi


def _finite_float(value) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _plain(value):
    """JSON-safe rendering: numpy -> Python, non-finite -> ``None``, never a complex leak."""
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


def _band(freqs: np.ndarray, lo_hz, hi_hz) -> dict:
    """Clip a requested band to sampled support, reporting coverage (never extrapolating)."""
    lo = _finite_float(lo_hz)
    hi = _finite_float(hi_hz)
    if lo is None or hi is None:
        raise ValueError("band limits must be finite")
    if hi < lo:
        raise ValueError(f"band ({lo!r}, {hi!r}) is not increasing")
    lo_eff = max(lo, float(freqs[0]))
    hi_eff = min(hi, float(freqs[-1]))
    inside = (freqs >= lo_eff) & (freqs <= hi_eff)
    span = math.log(hi_eff / lo_eff) if hi_eff >= lo_eff else 0.0
    requested = math.log(hi / lo)
    return {
        "requested_hz": [float(lo), float(hi)],
        "clipped_hz": [float(lo_eff), float(hi_eff)] if hi_eff >= lo_eff else None,
        "n_samples": int(np.count_nonzero(inside)),
        "covered_ln_span": float(span),
        "coverage_fraction": float(span / requested) if requested > 0.0 else 0.0,
        "reason": None if hi_eff >= lo_eff else "requested band lies outside the sampled grid",
    }


# --------------------------------------------------------------------------- port reflection


def port_reflection_diagnostic(p_total, q_total, area_m2, rho, c) -> dict:
    """Academic port reflection from a total pressure and a total volume velocity.

    ``Z = p_total / q_total``, ``Z0 = rho*c/area_m2``, ``z = Z/Z0`` and
    ``gamma = (z - 1)/(z + 1)``.  The ``z + 1`` denominator and the ``q`` denominator use
    :data:`DENOM_FLOOR`; a non-finite or sub-floor quotient, a missing/invalid area, density
    or sound speed yields ``NaN`` for ``gamma``/``z``/``Z`` **and a reason**, never a zero.

    Returns a dict with ``gamma`` (complex array, NaN where invalid), ``z``, ``Z``,
    ``invalid_mask`` (bool array) and ``reason`` (``None`` or a semicolon-joined string).
    """
    p = np.atleast_1d(np.asarray(p_total, dtype=complex))
    q = np.atleast_1d(np.asarray(q_total, dtype=complex))
    if p.shape != q.shape:
        raise ValueError(f"p_total shape {p.shape} != q_total shape {q.shape}")

    area = _finite_float(area_m2)
    rho_value = _finite_float(rho)
    c_value = _finite_float(c)
    invalid_scalar_reasons: list[str] = []
    if area is None or area <= 0.0:
        invalid_scalar_reasons.append("area_m2 is missing/non-finite/non-positive")
    if rho_value is None or rho_value <= 0.0:
        invalid_scalar_reasons.append("rho is missing/non-finite/non-positive")
    if c_value is None or c_value <= 0.0:
        invalid_scalar_reasons.append("c is missing/non-finite/non-positive")
    if invalid_scalar_reasons:
        nan = np.full(p.shape, np.nan + 1j * np.nan, dtype=complex)
        return {
            "gamma": nan,
            "z": nan.copy(),
            "Z": nan.copy(),
            "invalid_mask": np.ones(p.shape, dtype=bool),
            "reason": "; ".join(invalid_scalar_reasons),
        }

    z0 = cast(float, rho_value) * cast(float, c_value) / cast(float, area)
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        Z = p / q
        z = Z / z0
        denominator = z + 1.0
        gamma = (z - 1.0) / denominator

    bad_q = ~np.isfinite(q) | (np.abs(q) <= DENOM_FLOOR)
    bad_z = ~np.isfinite(z)
    bad_denominator = ~np.isfinite(denominator) | (np.abs(denominator) <= DENOM_FLOOR)
    invalid = bad_q | bad_z | bad_denominator | ~np.isfinite(gamma)

    Z = np.where(invalid, np.nan + 1j * np.nan, Z)
    z = np.where(invalid, np.nan + 1j * np.nan, z)
    gamma = np.where(invalid, np.nan + 1j * np.nan, gamma)

    reasons: list[str] = []
    if bool(np.any(bad_q)):
        reasons.append(f"q_total is zero/non-finite/near the {DENOM_FLOOR:g} floor")
    if bool(np.any(bad_denominator)) and not bool(np.all(bad_q)):
        reasons.append(f"z + 1 is zero/non-finite/near the {DENOM_FLOOR:g} floor")
    if bool(np.any(bad_z)) and not bool(np.all(bad_q)):
        reasons.append("Z or z is non-finite")
    return {
        "gamma": gamma,
        "z": z,
        "Z": Z,
        "invalid_mask": invalid,
        "reason": "; ".join(dict.fromkeys(reasons)) if reasons else None,
    }


def port_reflection(p_total, q_total, area_m2, rho, c) -> np.ndarray:
    """Return only the complex reflection coefficient ``gamma``.

    This is the frozen R0 API surface.  It delegates to
    :func:`port_reflection_diagnostic` so the physics (``Z = p/q``, ``z = Z/(rho c/area)``,
    ``gamma = (z - 1)/(z + 1)``, the denominator floor and NaN-where-invalid behavior) cannot
    drift.  Use the diagnostic form when the per-sample reason is also required.
    """
    return port_reflection_diagnostic(p_total, q_total, area_m2, rho, c)["gamma"]


# --------------------------------------------------------------------------- phase translation


def translate_reflection_phase(
    gamma, freqs_hz, distance_m, c, *, plane_mode_verified: bool
) -> np.ndarray:
    """Shift a reflection coefficient by a round trip over ``distance_m``.

    ``gamma_out = gamma * exp(-2 j k distance)`` with ``k = 2*pi*f/c`` in the
    ``exp(+j omega t)`` convention.  The magnitude is unchanged for every finite sample; a
    NaN sample stays NaN.

    A flaring / non-planar port has no verified plane mode, so translation is *refused*
    explicitly (``ValueError``) unless ``plane_mode_verified`` is ``True``.  This is the R0
    guard against presenting a plane-wave phase shift as a physical port reflection.
    """
    if plane_mode_verified is not True:
        raise ValueError(
            "reflection phase translation refused: plane_mode_verified is False. A flaring "
            "or non-planar port has no verified plane mode, so a plane-wave phase shift is "
            "not a physical reflection."
        )
    g = np.asarray(gamma, dtype=complex)
    f = np.asarray(freqs_hz, dtype=float)
    if g.shape != f.shape:
        raise ValueError(f"gamma shape {g.shape} != freqs_hz shape {f.shape}")
    if not np.all(np.isfinite(f)) or np.any(f <= 0.0):
        raise ValueError("freqs_hz must be finite and positive")
    d = _finite_float(distance_m)
    if d is None or d < 0.0:
        raise ValueError("distance_m must be finite and >= 0")
    c_value = _finite_float(c)
    if c_value is None or c_value <= 0.0:
        raise ValueError("c must be finite and > 0")
    k = 2.0 * math.pi * f / c_value
    return np.asarray(g * np.exp(-2j * k * d), dtype=complex)


# --------------------------------------------------------------------------- result model


@dataclass(frozen=True)
class ReflectionMeasurementSpec:
    """Settings for one R0 retrospective reflection diagnostic.

    The R0 labels are fixed by the contract regardless of this spec: the output is always
    ``proxy_only``, never port-mode verified, sparse-grid bound and impulse-free.
    """

    algorithm_version: str = REFLECTION_ALGORITHM_VERSION
    evaluation_band_hz: tuple[float, float] | None = None
    comparison_bands_hz: tuple[tuple[str, float, float], ...] = (
        ("lf_450_1800", 450.0, 1800.0),
        ("lf_250_2500", 250.0, 2500.0),
        ("broadband_250_12000", 250.0, 12000.0),
    )
    ripple_smooth_fraction: float = 0.1
    ripple_max_width_octaves: float = 0.1
    phasor_basis: Literal["peak", "rms"] = "peak"
    plane_mode_verified: bool = False
    evidence_grade: EvidenceGrade = "sampled"
    provenance: dict = field(default_factory=dict)


def _band_statistics(
    freqs: np.ndarray, values: np.ndarray, lo_hz: float, hi_hz: float
) -> dict:
    """Sampled statistics over a clipped band; no interpolation and no extrapolation."""
    band = _band(freqs, lo_hz, hi_hz)
    if band["clipped_hz"] is None:
        return {**band, "min": None, "min_hz": None, "mean": None, "n_finite": 0}
    lo, hi = band["clipped_hz"]
    inside = (freqs >= lo) & (freqs <= hi) & np.isfinite(values)
    if not bool(np.any(inside)):
        return {**band, "min": None, "min_hz": None, "mean": None, "n_finite": 0}
    idx = np.flatnonzero(inside)
    local = int(idx[int(np.argmin(values[idx]))])
    return {
        **band,
        "min": float(values[local]),
        "min_hz": float(freqs[local]),
        "mean": float(np.mean(values[idx])),
        "n_finite": int(idx.size),
    }


def reflection_result(resp, source: SourcePortSpec, spec: ReflectionMeasurementSpec) -> dict:
    """Build the R0 retrospective reflection diagnostic from a stored ``Response``.

    The stored ``z_throat`` is treated as a surface-cap specific impedance.  The result is a
    plane-wave *reference mismatch* proxy, not a measured reflectance.  Every missing input is
    ``None`` plus a reason; no value is interpolated, extrapolated or clipped.
    """
    freqs = validate_frequency_grid(getattr(resp, "freqs_hz", None))
    missing: list[str] = []
    reasons: dict[str, str] = {}

    def add_missing(name: str, reason: str) -> None:
        if name not in missing:
            missing.append(name)
        reasons[name] = reason

    # Carry the source declaration's own unresolved fields so the diagnostic never presents a
    # partial source model as complete.
    for name in getattr(source, "missing", ()):
        add_missing(f"source.{name}", "source declaration field is missing")

    z_raw = getattr(resp, "z_throat", None)
    if z_raw is None:
        z = np.full(freqs.shape, np.nan + 1j * np.nan, dtype=complex)
        add_missing("z_throat", "the response carries no z_throat")
    else:
        z = np.asarray(z_raw, dtype=complex)
        if z.ndim != 1 or z.shape != freqs.shape:
            raise ValueError(
                f"z_throat shape {z.shape} does not match frequency grid {freqs.shape}"
            )

    r = np.asarray(np.real(z), dtype=float)
    x = np.asarray(np.imag(z), dtype=float)
    mismatch = plane_wave_mismatch(z)
    accepted = accepted_power_proxy(z)

    if spec.evaluation_band_hz is None:
        lo_requested, hi_requested = float(freqs[0]), float(freqs[-1])
    else:
        lo_requested, hi_requested = (
            float(spec.evaluation_band_hz[0]),
            float(spec.evaluation_band_hz[1]),
        )
    evaluation = _band(freqs, lo_requested, hi_requested)
    if evaluation["clipped_hz"] is None:
        add_missing("evaluation_band", evaluation["reason"] or "band outside support")
    band_inside = (
        (freqs >= evaluation["clipped_hz"][0]) & (freqs <= evaluation["clipped_hz"][1])
        if evaluation["clipped_hz"] is not None
        else np.zeros(freqs.shape, dtype=bool)
    )
    finite_r = np.isfinite(r)
    in_band_finite = int(np.count_nonzero(band_inside & finite_r))
    in_band_total = int(np.count_nonzero(band_inside))

    comparison = {}
    for name, lo, hi in spec.comparison_bands_hz:
        comparison[name] = _band_statistics(freqs, r, lo, hi)

    # Power uses the loading module's uniform-normal formula with a unit source velocity.  A
    # missing/invalid driven area leaves the spectrum NaN + reason, never zero.
    area = getattr(source, "driven_area_m2", None)
    power = power_uniform_normal(area, z, 1.0, spec.phasor_basis)
    power_reason = None
    if area is None or not math.isfinite(float(area)) or float(area) <= 0.0:
        add_missing("driven_area_m2", "driven_area_m2 is missing/invalid; no nominal area substituted")
        power_reason = reasons["driven_area_m2"]

    ripple = ripple_flags(
        freqs,
        r,
        smooth_fraction=spec.ripple_smooth_fraction,
        max_width_octaves=spec.ripple_max_width_octaves,
    )
    if ripple.get("status") == "missing":
        add_missing("ripple_candidates", ripple.get("reason") or "too few finite samples")

    with np.errstate(invalid="ignore"):
        accepted_bad = (
            ~np.isfinite(accepted) | (accepted < 0.0) | (accepted > 1.0)
        )
    negative_r = int(np.count_nonzero(r < 0.0))

    if spec.plane_mode_verified:
        # R0 never upgrades a stored surface cap to a verified plane-wave port.
        add_missing(
            "plane_mode_verified",
            "R0 refuses a verified port mode: stored cap impedance has no verified plane mode",
        )

    labels = {
        "proxy_only": True,
        "port_mode_verified": False,
        "sparse_grid": True,
        "impulse_available": False,
    }

    measurement_payload = {
        "algorithm_version": spec.algorithm_version,
        "source_port_id": source.source_port_id,
        "n_frequencies": int(freqs.size),
        "evaluation_band_hz": evaluation["clipped_hz"],
        "phasor_basis": spec.phasor_basis,
        "labels": labels,
    }
    measurement_id = artifact_id("reflection_measurement", measurement_payload)

    def _values(array):
        return _plain(array)

    return {
        "schema": "reflection_r0.v1",
        "algorithm_version": spec.algorithm_version,
        "freqs_hz": _values(freqs),
        "z_real": _values(r),
        "z_imag": _values(x),
        "R": _values(r),
        "X": _values(x),
        "reflection_mismatch": _values(mismatch),
        "accepted_power_proxy": _values(accepted),
        "velocity_mps": _values(np.ones(freqs.shape, dtype=float)),
        "velocity_basis": "unit source velocity (1 m/s), uniform normal; per-input amplitude",
        "power_w": _values(power),
        "power_reason": power_reason,
        "power_assumptions": {
            "formula": "peak: 0.5 rho c S Re(z) |v|^2; rms: rho c S Re(z) |v|^2",
            "medium": "repo default rho/c (unverified unless the source spec says otherwise)",
            "phasor_basis": spec.phasor_basis,
            "unit_source_velocity": True,
        },
        "ripple_candidates": ripple.get("flags", []),
        "ripple_status": ripple.get("status"),
        "ripple_reason": ripple.get("reason"),
        "evaluation_band": evaluation,
        "comparison_bands": comparison,
        "coverage": {
            "n_frequencies": int(freqs.size),
            "n_finite_re_z": int(np.count_nonzero(finite_r)),
            "in_band_samples": in_band_total,
            "in_band_finite_samples": in_band_finite,
            "in_band_finite_fraction": (
                float(in_band_finite / in_band_total) if in_band_total else 0.0
            ),
            "negative_re_z_count": negative_r,
            "negative_re_z_present": bool(negative_r),
            "accepted_proxy_outside_unit_count": int(np.count_nonzero(accepted_bad)),
            "accepted_proxy_inconsistent": bool(np.any(accepted_bad)),
            "max_log2_step": (
                float(np.max(np.diff(np.log2(freqs)))) if freqs.size > 1 else None
            ),
            "sparse_grid": True,
            "reason": None,
        },
        "labels": labels,
        "source_port_id": source.source_port_id,
        "measurement_id": measurement_id,
        "evidence_grade": spec.evidence_grade,
        "missing": list(missing),
        "reasons": reasons,
        "provenance": {
            "module": __name__,
            "algorithm_version": spec.algorithm_version,
            "mismatch_definition": "|(z - 1)/(z + 1)|, plane-wave reference only",
            "surface_cap_caveat": (
                "a surface cap area is not automatically a planar port area; the result is a "
                "plane-wave reference mismatch, not measured reflectance"
            ),
            "no_time_domain": "no IFFT, group delay, impulse, ETC, CSD or localization",
            "requested_plane_mode_verified": bool(spec.plane_mode_verified),
            **dict(spec.provenance),
        },
    }
