"""Bounded CPU comparison of compact NET volumes for 80 Hz-supported active mains (2026-12-14).

Scope and honesty envelope
--------------------------
This is the production lumped LF model (:mod:`tools.bassbox` via
:mod:`hornlab_search.system.bass_reference`) run inside an explicit, bounded, exploratory band for
a **compact active two-way main speaker with an external subwoofer crossing near 80 Hz**. It is
*not* the existing subwoofer design search: ``tools/bassbox.py``'s own defaults
(``HP_HZ = 15 Hz``, 112 dB @ 40 Hz and 118 dB over 63-120 Hz, ``design_vented`` with 24-40 Hz
tuning and slot ports) describe a subwoofer and are deliberately **not** reused here. The defaults
live where they live; this module passes its own explicit ranges to the same functions.

What a row establishes: the small-signal lumped response, cone excursion and port air velocity of
one (driver, net volume, tuning, port area) point in half space at 1 m, plus the derived external
box dimensions of the production ``box_dimensions_mm`` model.

What a row does **not** establish, and the report says so on every study: installed/baffle/room
loading, directivity, distortion, compression, thermal drift, port noise spectrum, driver or
bracing displacement beyond the model's own ``0.25 Sd depth`` estimate, or any guarantee of real
output. A cone or port limit is a small-signal ceiling, not a measurement.

Passive radiators are refused: there is no defensible production PR model in this repository, and
this module will not invent one.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from ..meh import dsp as _dsp
from ..meh.drivers import ConeDriver
from ..system import bass_reference as _bass
from ..system.contracts import BoxPoint, VentedBoxRanges

__all__ = [
    "SIZE_BANDS_NET_L",
    "CompactEnclosureSpec",
    "CompactAlignmentMetrics",
    "CompactStudy",
    "spec_for_size",
    "vented_alternatives",
    "sealed_alternatives",
    "analyze_vented",
    "analyze_sealed",
    "alignment_from_metrics",
    "compare_compact",
    "MAIN_SPEAKER_ASSUMPTIONS",
]

#: Exploratory NET internal volume bands per nominal driver size (owner brief, 2026-12-14).
SIZE_BANDS_NET_L: dict[str, tuple[float, float]] = {
    "8in": (7.0, 16.0),
    "10in": (12.0, 25.0),
    "12in": (18.0, 35.0),
}

MAIN_SPEAKER_ASSUMPTIONS = (
    "external subwoofer carries the band below the ~80 Hz crossover",
    "reported SPL is the bassbox convention: 2.83 V rms, 1 m, half space, before room gain",
    "no DSP provision is modelled: a flat programme assumes an active crossover and EQ with "
    "headroom; the natural-response ripple and boost need are reported, not applied",
    "driver displacement uses the production model's own 0.25 Sd depth estimate, not a "
    "manufacturer-published occupied volume",
    "installed directivity, distortion, compression, thermal drift and port noise are not modelled",
    "passive radiators are refused: no defensible production PR model exists",
)


@dataclass(frozen=True)
class CompactEnclosureSpec:
    """One bounded exploratory comparison. Every range is explicit; nothing is a hidden default."""

    net_volume_l_range: tuple[float, float]
    #: Exploratory tuning band. The upper bound stays below the ~80 Hz system crossover on
    #: purpose: port output above the crossover is not a compact-main alignment this study claims.
    tuning_hz_range: tuple[float, float] = (35.0, 80.0)
    port_throat_area_cm2_range: tuple[float, float] = (30.0, 90.0)
    wall_mm: float = 18.0
    port_type: str = "round_flared"
    port_end_variant: str = _bass.DEFAULT_PORT_END_VARIANT
    integration_hz: float = 80.0
    analysis_band_hz: tuple[float, float] = (60.0, 150.0)
    flat_band_hz: tuple[float, float] = (80.0, 150.0)
    drive_volts_rms: float = 2.83
    sealed_volume_points: int = 7
    #: Declared reporting high-pass (the main's own high-pass in the intended system). Report only:
    #: no crossover to the horn, no EQ and no subwoofer sum are modelled here.
    report_highpass_hz: float = 80.0
    report_highpass_order: int = 4
    #: Declared exploration envelope for a compact main speaker, not a product law. A candidate
    #: whose modelled external box exceeds it is refused and counted, never silently kept.
    max_external_width_mm: float = 400.0
    max_external_height_mm: float = 450.0
    max_external_depth_mm: float = 500.0

    def validate(self) -> None:
        for name in (
            "net_volume_l_range",
            "tuning_hz_range",
            "port_throat_area_cm2_range",
            "analysis_band_hz",
            "flat_band_hz",
        ):
            value = getattr(self, name)
            if not isinstance(value, tuple) or len(value) != 2:
                raise ValueError(f"CompactEnclosureSpec.{name} must be a two-element tuple")
            lo, hi = value
            for label, item in (("low", lo), ("high", hi)):
                if not isinstance(item, (int, float)) or isinstance(item, bool) or not math.isfinite(
                    float(item)
                ):
                    raise ValueError(f"{name} {label} bound must be a finite number")
            if float(lo) <= 0.0 or float(lo) >= float(hi):
                raise ValueError(f"{name} must be ascending positive, got {value!r}")
        for name in ("wall_mm", "integration_hz", "drive_volts_rms"):
            value = getattr(self, name)
            if not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                raise ValueError(f"CompactEnclosureSpec.{name} must be finite")
            if float(value) <= 0.0:
                raise ValueError(f"CompactEnclosureSpec.{name} must be > 0")
        for name in (
            "max_external_width_mm",
            "max_external_height_mm",
            "max_external_depth_mm",
        ):
            value = getattr(self, name)
            if not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                raise ValueError(f"CompactEnclosureSpec.{name} must be finite")
            if float(value) <= 0.0:
                raise ValueError(f"CompactEnclosureSpec.{name} must be > 0")
        if not (self.analysis_band_hz[0] <= self.integration_hz <= self.analysis_band_hz[1]):
            raise ValueError("integration_hz must lie inside analysis_band_hz")
        if not (self.analysis_band_hz[0] <= self.flat_band_hz[0] < self.flat_band_hz[1]
                <= self.analysis_band_hz[1]):
            raise ValueError("flat_band_hz must lie inside analysis_band_hz")
        if self.port_type not in ("round_flared", "round_straight"):
            raise ValueError(
                f"port_type {self.port_type!r} is not modelled at this tier "
                "(round_flared/round_straight only; slot ports are refused)"
            )
        if self.port_end_variant not in _bass.END_CONDITION_VARIANTS:
            raise ValueError(
                f"port_end_variant {self.port_end_variant!r} is not one of "
                f"{sorted(_bass.END_CONDITION_VARIANTS)}"
            )
        if int(self.sealed_volume_points) < 2:
            raise ValueError("sealed_volume_points must be >= 2")
        order = self.report_highpass_order
        if isinstance(order, bool) or int(order) != order or int(order) < 2 or int(order) % 2:
            raise ValueError("report_highpass_order must be an even integer >= 2")
        if not (isinstance(self.report_highpass_hz, (int, float))
                and math.isfinite(float(self.report_highpass_hz))
                and float(self.report_highpass_hz) > 0.0):
            raise ValueError("report_highpass_hz must be finite and > 0")


def spec_for_size(size_class: str, **overrides: Any) -> CompactEnclosureSpec:
    """Compact spec whose NET volume range is the declared band for ``size_class``."""
    if size_class not in SIZE_BANDS_NET_L:
        raise ValueError(f"size_class must be one of {sorted(SIZE_BANDS_NET_L)}")
    spec = CompactEnclosureSpec(net_volume_l_range=SIZE_BANDS_NET_L[size_class])
    if overrides:
        spec = replace(spec, **overrides)
    spec.validate()
    return spec


# ------------------------------------------------------------------------------------- metrics
@dataclass(frozen=True)
class CompactAlignmentMetrics:
    """One analysed point. ``None`` means "not defined for this point", never zero."""

    kind: str
    net_volume_l: float
    tuning_hz: float | None
    external_width_mm: float
    external_height_mm: float
    external_depth_mm: float
    gross_volume_l: float
    internal_depth_mm: float
    wall_mm: float
    port_type: str | None
    port_throat_area_cm2: float | None
    port_neck_mm: float | None
    port_effective_length_m: float | None
    port_displacement_l: float | None
    port_end_variant: str
    tuning_uncertainty_hz: float | None
    driver_displacement_estimate_l: float
    spl_2v83_min_band_db: float | None
    spl_2v83_at_integration_db: float | None
    flatness_band_db: float | None
    low_band_offset_db: float | None
    f_corner_vs_flat_mean_hz: float | None
    boost_need_db: float | None
    xmax_use_pct_at_integration: float | None
    xmax_use_pct_band_max: float | None
    port_velocity_mps_at_integration: float | None
    port_velocity_mps_band_max: float | None
    spl_max_min_band_db: float | None
    limiting_factor_at_band_min: str | None
    voltage_ceiling_v_rms_band_min: float | None
    group_delay_ms_at_integration: float | None
    group_delay_spread_ms_band: float | None
    #: Reporting-only high-pass view (declared LR order at `report_highpass_hz`). The filter is
    #: applied to the linear per-volt state; it is not a designed crossover and not a DSP claim.
    hp_spl_min_flat_db: float | None = None
    hp_spl_at_integration_db: float | None = None
    hp_level_at_integration_db: float | None = None
    hp_flatness_flat_db: float | None = None
    hp_level_at_60hz_db: float | None = None
    hp_xmax_use_pct_flat_max: float | None = None
    hp_port_velocity_mps_flat_max: float | None = None
    hp_group_delay_ms_at_integration: float | None = None
    notes: tuple[str, ...] = ()

    def as_row(self) -> dict[str, Any]:
        data = {}
        for name, value in self.__dict__.items():
            if isinstance(value, float) and not math.isfinite(value):
                data[name] = None
            elif isinstance(value, tuple):
                data[name] = list(value)
            else:
                data[name] = value
        return data


@dataclass(frozen=True)
class CompactStudy:
    """One driver's bounded comparison: vented rows first, then the sealed alternative."""

    driver_id: str
    spec: CompactEnclosureSpec
    vented: tuple[CompactAlignmentMetrics, ...] = ()
    sealed: tuple[CompactAlignmentMetrics, ...] = ()
    refusals: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = MAIN_SPEAKER_ASSUMPTIONS

    def best_by_volume(self) -> dict[str, list[dict[str, Any]]]:
        """Per net volume, the highest-headroom (then lowest tuning) feasible point."""
        groups: dict[float, list[CompactAlignmentMetrics]] = {}
        for row in self.vented:
            groups.setdefault(round(row.net_volume_l, 6), []).append(row)

        def rank(row: CompactAlignmentMetrics) -> tuple:
            headroom = row.spl_max_min_band_db
            return (
                -(headroom if headroom is not None else float("-inf")),
                row.tuning_hz if row.tuning_hz is not None else float("inf"),
                row.port_throat_area_cm2 if row.port_throat_area_cm2 is not None else float("inf"),
            )

        return {
            f"{volume:g}": [min(rows, key=rank).as_row()]
            for volume, rows in sorted(groups.items())
        }

    def overall(self) -> dict[str, Any]:
        """Deterministic single picks; ties break on smaller NET volume, then lower tuning."""
        if not self.vented:
            return {"vented": None, "sealed": None}

        def key_headroom(row: CompactAlignmentMetrics) -> tuple:
            headroom = row.spl_max_min_band_db
            return (
                -(headroom if headroom is not None else float("-inf")),
                row.net_volume_l,
                row.tuning_hz or float("inf"),
            )

        def key_flat(row: CompactAlignmentMetrics) -> tuple:
            flat = row.flatness_band_db
            return (
                flat if flat is not None else float("inf"),
                row.net_volume_l,
                row.tuning_hz or float("inf"),
            )

        best_headroom = min(self.vented, key=key_headroom)
        best_flat = min(self.vented, key=key_flat)
        sealed_best = None
        if self.sealed:
            sealed_best = min(
                self.sealed,
                key=lambda r: (
                    -(r.spl_max_min_band_db if r.spl_max_min_band_db is not None else float("-inf")),
                    r.net_volume_l,
                ),
            )
        return {
            "vented": {
                "max_headroom": best_headroom.as_row(),
                "flattest_80_150": best_flat.as_row(),
            },
            "sealed": None if sealed_best is None else sealed_best.as_row(),
        }


# ---------------------------------------------------------------------------------- internals
def _finite(value: float | None) -> float | None:
    if value is None:
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _band_mean(f: np.ndarray, y: np.ndarray, lo: float, hi: float) -> float | None:
    mask = (f >= lo) & (f <= hi)
    if not np.any(mask):
        return None
    return float(np.mean(y[mask]))


def _corner_hz(
    f: np.ndarray, spl_db: np.ndarray, ref_band: tuple[float, float], drop_db: float = 3.0
) -> float | None:
    """Lowest upward crossing of ``mean(ref_band) - drop_db`` on a dense log grid.

    Reporting convention of this module (not bassbox's own ``_f3_hz``, which uses 63-120 Hz).
    """
    ref = _band_mean(f, spl_db, *ref_band)
    if ref is None:
        return None
    grid = np.geomspace(float(f.min()), float(min(f.max(), 200.0)), 2000)
    curve = np.interp(grid, f, spl_db)
    threshold = ref - float(drop_db)
    below = curve <= threshold
    for index in range(len(grid) - 1):
        if below[index] and not below[index + 1]:
            x0, x1 = math.log(grid[index]), math.log(grid[index + 1])
            y0, y1 = curve[index] - threshold, curve[index + 1] - threshold
            return float(math.exp(x0 + (x1 - x0) * y0 / (y0 - y1)))
    return None


def _pressure_complex(state: Any) -> np.ndarray:
    """Complex pressure from the stored complex volume velocities.

    This is ``tools/bassbox.py``'s own monopole expression (its line building ``p_tot``), applied
    to the returned ``u_d_m3s``/``u_p_m3s``. It adds no new physics; a test asserts that its
    magnitude reproduces the stored ``p_rms_pa``.
    """
    bassbox = _bass.bassbox
    w = 2.0 * np.pi * np.asarray(state.f, dtype=float)
    u = np.asarray(state.u_d_m3s) + np.asarray(state.u_p_m3s)
    return 1j * w * bassbox.RHO_AIR * u / (bassbox.HALF_SPACE * bassbox.MIC_DISTANCE_M)


def _group_delay_ms(f: np.ndarray, pressure: np.ndarray) -> np.ndarray:
    phase = np.unwrap(np.angle(pressure))
    # light smoothing keeps the derivative from amplifying grid noise at near-zero crossings
    kernel = np.ones(5) / 5.0
    smooth = np.convolve(phase, kernel, mode="same")
    omega = 2.0 * np.pi * np.asarray(f, dtype=float)
    return -np.gradient(smooth, omega) * 1e3


def _interp_at(f: np.ndarray, y: np.ndarray, target: float) -> float | None:
    if not (float(f.min()) <= target <= float(f.max())):
        return None
    return float(np.interp(target, f, y))


def _analyse(
    cone: ConeDriver,
    box: Any,
    *,
    kind: str,
    point: BoxPoint | None,
    spec: CompactEnclosureSpec,
) -> CompactAlignmentMetrics:
    bassbox = _bass.bassbox
    f = _bass.LF_FREQS_HZ
    band = spec.analysis_band_hz
    flat = spec.flat_band_hz
    mask_band = (f >= band[0]) & (f <= band[1])
    mask_flat = (f >= flat[0]) & (f <= flat[1])

    state = bassbox.evaluate(f, cone, box, volts=spec.drive_volts_rms)
    limits = bassbox.max_spl(f, cone, box)
    # ``state`` is already at the declared drive voltage; no second voltage factor may be added.
    spl = np.asarray(state.spl_db, dtype=float)
    spl_max = np.asarray(limits["spl_max_db"], dtype=float)
    limiting = np.asarray(limits["limiting"])

    cabinet = bassbox.box_dimensions_mm(cone, box, wall_mm=spec.wall_mm)
    ext_w, ext_h, ext_d = cabinet.ext_mm
    pressure = _pressure_complex(state)
    gd = _group_delay_ms(f, pressure)

    # Declared reporting high-pass: applied to the linear per-volt state, so magnitude, excursion,
    # port velocity and phase all stay consistent with the same filter.
    hp = _dsp.lr(f, spec.report_highpass_hz, int(spec.report_highpass_order), "hp")
    hp_scale = np.abs(hp) * spec.drive_volts_rms
    per_volt = bassbox.evaluate(f, cone, box, volts=1.0)
    spl_hp = np.asarray(per_volt.spl_db, dtype=float) + 20.0 * np.log10(
        np.maximum(hp_scale, 1e-30)
    )
    xmax_pct_hp = 100.0 * np.asarray(per_volt.x_peak_mm, dtype=float) * hp_scale / float(
        cone.xmax_mm
    )
    v_hp = np.asarray(per_volt.port_v_peak_mps, dtype=float) * hp_scale
    gd_hp = _group_delay_ms(f, _pressure_complex(per_volt) * hp * spec.drive_volts_rms)

    def _hp_delta_db(freq: float) -> float | None:
        high = _interp_at(f, spl_hp, freq)
        plain = _interp_at(f, spl, freq)
        if high is None or plain is None:
            return None
        return high - plain

    flat_mean = _band_mean(f, spl, *flat)
    boost = None if flat_mean is None else max(0.0, float(flat_mean - np.min(spl[mask_flat])))
    low_offset = None
    low_mean = _band_mean(f, spl, band[0], spec.integration_hz)
    if low_mean is not None and flat_mean is not None:
        low_offset = low_mean - flat_mean

    band_index = int(np.argmin(spl_max[mask_band]))
    band_f = f[mask_band]
    band_spl_max = spl_max[mask_band]
    worst_f = float(band_f[band_index])
    xmax_pct = 100.0 * np.asarray(state.x_peak_mm, dtype=float) / float(cone.xmax_mm)

    notes: list[str] = []
    if point is None:
        notes.append("sealed point: no port, no port velocity")
    else:
        notes.append(f"port end-condition model {point.fits.get('port_end_variant', spec.port_end_variant)}")
    notes.append("compression and thermal drift are not modelled")
    notes.append(
        f"high-pass view applies a declared LR{int(spec.report_highpass_order)} at "
        f"{spec.report_highpass_hz:g} Hz to the per-volt state; it is not a designed crossover"
    )

    neck_mm = None if point is None else _bass.port_neck_length_mm(point)
    l_eff = None if point is None else point.derived_effective_port_length_m
    port_disp = None
    tuning_uncertainty = None
    if point is not None:
        port_disp = float(point.fits.get("port_physical_displacement_l", float("nan")))
        tuning_uncertainty = float(point.fits.get("tuning_uncertainty_hz", float("nan")))

    return CompactAlignmentMetrics(
        kind=kind,
        net_volume_l=float(box.vb_l),
        tuning_hz=None if box.tuning_hz is None else float(box.tuning_hz),
        external_width_mm=float(ext_w),
        external_height_mm=float(ext_h),
        external_depth_mm=float(ext_d),
        gross_volume_l=float(cabinet.gross_l),
        internal_depth_mm=float(cabinet.d_int_mm),
        wall_mm=float(spec.wall_mm),
        port_type=None if kind == "sealed" else spec.port_type,
        port_throat_area_cm2=None if point is None else float(point.port_throat_area_cm2),
        port_neck_mm=neck_mm,
        port_effective_length_m=None if l_eff is None else float(l_eff),
        port_displacement_l=port_disp,
        port_end_variant=spec.port_end_variant,
        tuning_uncertainty_hz=_finite(tuning_uncertainty),
        driver_displacement_estimate_l=float(cabinet.driver_volume_l),
        spl_2v83_min_band_db=_finite(float(np.min(spl[mask_band]))),
        spl_2v83_at_integration_db=_finite(_interp_at(f, spl, spec.integration_hz)),
        flatness_band_db=_finite(
            float(np.max(spl[mask_flat]) - np.min(spl[mask_flat]))
        ),
        low_band_offset_db=_finite(low_offset),
        f_corner_vs_flat_mean_hz=_finite(_corner_hz(f, spl, flat, drop_db=3.0)),
        boost_need_db=_finite(boost),
        xmax_use_pct_at_integration=_finite(
            _interp_at(f, xmax_pct, spec.integration_hz)
        ),
        xmax_use_pct_band_max=_finite(float(np.max(xmax_pct[mask_band]))),
        port_velocity_mps_at_integration=(
            None if kind == "sealed"
            else _finite(_interp_at(f, np.asarray(state.port_v_peak_mps, dtype=float),
                                    spec.integration_hz))
        ),
        port_velocity_mps_band_max=(
            None if kind == "sealed"
            else _finite(float(np.max(np.asarray(state.port_v_peak_mps, dtype=float)[mask_band])))
        ),
        spl_max_min_band_db=_finite(float(band_spl_max[band_index])),
        limiting_factor_at_band_min=str(limiting[mask_band][band_index]),
        voltage_ceiling_v_rms_band_min=_finite(
            float(np.min(np.asarray(limits["e_lim_v"], dtype=float)[mask_band]))
        ),
        group_delay_ms_at_integration=_finite(_interp_at(f, gd, spec.integration_hz)),
        group_delay_spread_ms_band=_finite(
            float(np.max(gd[mask_band]) - np.min(gd[mask_band]))
        ),
        hp_spl_min_flat_db=_finite(float(np.min(spl_hp[mask_flat]))),
        hp_spl_at_integration_db=_finite(_interp_at(f, spl_hp, spec.integration_hz)),
        hp_level_at_integration_db=_finite(_hp_delta_db(spec.integration_hz)),
        hp_flatness_flat_db=_finite(float(np.max(spl_hp[mask_flat]) - np.min(spl_hp[mask_flat]))),
        hp_level_at_60hz_db=_finite(_hp_delta_db(60.0)),
        hp_xmax_use_pct_flat_max=_finite(float(np.max(xmax_pct_hp[mask_flat]))),
        hp_port_velocity_mps_flat_max=(
            None if kind == "sealed" else _finite(float(np.max(v_hp[mask_flat])))
        ),
        hp_group_delay_ms_at_integration=_finite(_interp_at(f, gd_hp, spec.integration_hz)),
        notes=tuple(notes),
    )


# --------------------------------------------------------------------------------- public API
def vented_alternatives(
    cone: ConeDriver, spec: CompactEnclosureSpec
) -> tuple[list[BoxPoint], list[str]]:
    """Production ``feasible_boxes`` restricted to the spec's band; refusals are explained."""
    spec.validate()
    refusals: list[str] = []
    if cone.depth_mm is None:
        return [], [
            "mounting depth is unpublished, so external dimensions, rear clearance and port fit "
            "cannot be screened; installed-tier claims stay refused"
        ]
    ranges = VentedBoxRanges(
        kind="vented",
        net_volume_l_range=spec.net_volume_l_range,
        tuning_hz_range=spec.tuning_hz_range,
        wall_mm=spec.wall_mm,
        port_type="round_flared" if spec.port_type == "round_flared" else "round_straight",
        port_throat_area_cm2_range=spec.port_throat_area_cm2_range,
    )
    ranges.validate()
    points = _bass.feasible_boxes(cone, ranges, port_end_variant=spec.port_end_variant)
    kept: list[BoxPoint] = []
    over = 0
    for point in points:
        box = _bass.box_point_to_bassbox(point, port_end_variant=spec.port_end_variant)
        if _within_envelope(cone, box, spec):
            kept.append(point)
        else:
            over += 1
    if over:
        refusals.append(
            f"{over} feasible vented candidate(s) removed by the declared external enclosure "
            f"envelope ({spec.max_external_width_mm:g} x {spec.max_external_height_mm:g} x "
            f"{spec.max_external_depth_mm:g} mm); this is an exploration envelope, not a product law"
        )
    points = kept
    if not points and over == 0:
        refusals.append(
            "no feasible vented point: every (volume, tuning, port area) candidate was removed by "
            "the port-neck, cabinet-depth or rear-clearance rules in this band"
        )
    return points, refusals


def _within_envelope(cone: ConeDriver, box: Any, spec: CompactEnclosureSpec) -> bool:
    cabinet = box_dimensions_mm(cone, box, wall_mm=spec.wall_mm)
    width, height, depth = cabinet.ext_mm
    return (
        width <= spec.max_external_width_mm
        and height <= spec.max_external_height_mm
        and depth <= spec.max_external_depth_mm
    )


def box_dimensions_mm(cone: ConeDriver, box: Any, *, wall_mm: float) -> Any:
    """Thin named passthrough so the envelope screen and the rows share one geometry model."""
    return _bass.bassbox.box_dimensions_mm(cone, box, wall_mm=wall_mm)


def sealed_alternatives(
    cone: ConeDriver, spec: CompactEnclosureSpec
) -> tuple[list[Any], list[str]]:
    """Deterministic sealed volumes over the same NET band, for a comparable alternative."""
    spec.validate()
    if cone.depth_mm is None:
        return [], ["mounting depth is unpublished; sealed external dimensions cannot be screened"]
    lo, hi = spec.net_volume_l_range
    volumes = np.geomspace(float(lo), float(hi), int(spec.sealed_volume_points))
    boxes = []
    refusals: list[str] = []
    over = 0
    for volume in volumes:
        box = _bass.bassbox.Box("sealed", float(volume))
        if _within_envelope(cone, box, spec):
            boxes.append(box)
        else:
            over += 1
    if over:
        refusals.append(
            f"{over} sealed volume point(s) removed by the declared external enclosure envelope; "
            "the sealed alternative is therefore incomplete at those volumes"
        )
    return boxes, refusals


def analyze_vented(
    cone: ConeDriver, point: BoxPoint, spec: CompactEnclosureSpec
) -> CompactAlignmentMetrics:
    spec.validate()
    box = _bass.box_point_to_bassbox(point, port_end_variant=spec.port_end_variant)
    return _analyse(cone, box, kind="vented", point=point, spec=spec)


def analyze_sealed(
    cone: ConeDriver, box: Any, spec: CompactEnclosureSpec
) -> CompactAlignmentMetrics:
    spec.validate()
    if getattr(box, "kind", None) != "sealed":
        raise ValueError("analyze_sealed expects a bassbox.Box of kind 'sealed'")
    return _analyse(cone, box, kind="sealed", point=None, spec=spec)


def compare_compact(
    cone: ConeDriver, spec: CompactEnclosureSpec, *, driver_id: str | None = None
) -> CompactStudy:
    """Bounded CPU comparison: vented alternatives first, then the sealed alternative."""
    spec.validate()
    points, refusals = vented_alternatives(cone, spec)
    rows = tuple(analyze_vented(cone, point, spec) for point in points)
    sealed_boxes, sealed_refusals = sealed_alternatives(cone, spec)
    sealed_rows = tuple(analyze_sealed(cone, box, spec) for box in sealed_boxes)
    return CompactStudy(
        driver_id=driver_id or cone.name,
        spec=spec,
        vented=rows,
        sealed=sealed_rows,
        refusals=tuple(refusals + sealed_refusals),
    )


def alignment_from_metrics(
    row: CompactAlignmentMetrics, *, source: str = "components.enclosure"
) -> "LowFrequencyAlignment":
    """Turn one analysed point into the record's ``LowFrequencyAlignment`` block.

    Only design facts are copied (kind, NET volume, tuning, external envelope, wall, port). The
    response metrics stay in the study row; an alignment never becomes an acoustic claim.
    """
    from .library import LowFrequencyAlignment

    return LowFrequencyAlignment(
        kind=row.kind,
        net_volume_l=float(row.net_volume_l),
        tuning_hz=None if row.tuning_hz is None else float(row.tuning_hz),
        external_width_mm=float(row.external_width_mm),
        external_height_mm=float(row.external_height_mm),
        external_depth_mm=float(row.external_depth_mm),
        wall_mm=float(row.wall_mm),
        port_type=str(row.port_type or "none"),
        port_throat_area_cm2=(
            None if row.port_throat_area_cm2 is None else float(row.port_throat_area_cm2)
        ),
        port_neck_mm=None if row.port_neck_mm is None else float(row.port_neck_mm),
        source=source,
    )
