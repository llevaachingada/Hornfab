"""Stage 2 fixed-horn CPU pilot: box feasibility + LF headroom + polar handoff screen.

Scope (master handoff §6/§7, mode A):
* LF: real driver T/S + the fixed ``tools/bassbox.py`` lumped vented model through
  :mod:`hornlab_search.system.bass_reference` — feasibility, F3, headroom, limiting factors.
* Polar: saved horn balloon magnitude vs the ideal-piston woofer benchmark
  (:mod:`hornlab_search.system.piston`) — noncoherent level screens ONLY. The horn side may be
  ``SCREEN_COMPLEX_APPROX`` (converted stored accelerate basis) but the woofer side here is the
  ideal piston, so NOTHING in this stage claims a coherent system response, and relative
  DSP delay is fixed at 0 with the claim explicitly refused.
* Reports: report-only per-axis rows (lane D's :mod:`hornlab_search.system.score` conventions);
  deterministic; ids stamped with the system domains; hard gates are booleans, never a scalar J.
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from hornlab_search.meh.drivers import load_cone
from hornlab_search.metrics import polar
from hornlab_search.solve import cache as solve_cache
from hornlab_search.system import bass_reference, contracts as C, score, drivers as sys_drivers
from hornlab_search.system import horn_import, compatibility
from hornlab_search.system import piston
from hornlab_search.system import provenance
from hornlab_search.system.geometry import rules as fit_rules

__all__ = ["PilotResult", "run_pilot", "horn_balloon_beamwidth_curve"]

_DEFAULT_TS_DIR = Path(__file__).resolve().parents[2] / "examples" / "systems" / "driver_ts"

#: A robust polar mismatch flag threshold at the crossover band (degrees). Screening rejects
#: only large, robust mismatches (master doc §6 tier 2); it does NOT rank small differences.
BW_MISMATCH_FLAG_DEG = 30.0

# Report policy only: do not change production objective J or historical manifests.
POLAR_SCREEN_POLICY = "xo_local_radius_and_hv_shape_v1"


@dataclass
class PilotResult:
    """All deterministic pilot outputs (rows already in lane D's report convention)."""

    spec_hash: str
    asset: C.HornAsset | None
    converted: horn_import.ConvertedHorn | None
    driver: C.WooferDriver
    boxes: tuple[C.BoxPoint, ...]
    report: Mapping[str, str]           # score.render_report output (markdown + json)
    rows: tuple[dict, ...]
    meta: dict[str, Any] = field(default_factory=dict)

    def to_manifest_payload(self) -> dict[str, Any]:
        return {
            "kind": "system_pilot_v0",
            "study_id": self.spec_hash,
            "asset": None if self.asset is None else self.asset.asset_id,
            "converted": None if self.converted is None else self.converted.to_dict(),
            "driver": {
                "driver_id": self.driver.driver_id,
                "cone_name": self.driver.cone.name,
                "source": self.driver.cone.source,
                "data_quality": dict(self.driver.data_quality),
                "provenance": dict(self.driver.provenance),
            },
            "n_boxes": len(self.boxes),
            "meta": dict(self.meta),
            "rows": list(self.rows),
        }


def horn_balloon_beamwidth_screen(converted: Any,
                                  ) -> tuple[np.ndarray, np.ndarray, str]:
    """First -6 dB angular radius per frequency from the converted balloon (screening only).

    Reference level per frequency is the balloon maximum (approximate main lobe); the returned
    angle is the smallest 3-D angle from the peak direction where the level falls 6 dB below it.
    Returned as ``(freqs_hz, beamwidth_deg, label)``; ``label`` documents the approximation.
    """
    response = converted.response
    if response.p_by_excitation is None:
        raise C.DataQualityError("no complex balloon field; magnitude screen only")
    p = response.p_by_excitation["horn"]
    dirs = response.observation_directions
    if dirs is None or p.shape[1] != dirs.shape[0]:
        raise C.DataQualityError("balloon field and directions disagree")
    db = 20.0 * np.log10(np.maximum(np.abs(p), 1e-30))
    f = response.frequencies_hz
    bw = np.full(f.shape, np.nan)
    label = ("6 dB angular radius below the strongest direction at each frequency; "
             "balloon grid; screen-only diagnostic, not total H/V beamwidth")
    for i in range(f.size):
        if not np.all(np.isfinite(p[i])) or not np.any(np.abs(p[i]) > 0):
            continue
        # The lobe can move with frequency. Never reuse the first row's peak.
        peak = int(np.argmax(db[i]))
        ang = np.degrees(np.arccos(np.clip(dirs @ dirs[peak], -1.0, 1.0)))
        order = np.argsort(ang, kind="stable")
        ang_sorted = ang[order]
        curve = db[i][order]
        ref = float(curve[0])
        below = np.nonzero(curve <= ref - 6.0)[0]
        if below.size:
            j = int(below[0])
            if j == 0:
                bw[i] = 0.0
            else:  # linear interpolation between the last above-6dB and first below-6dB samples
                a0, a1 = float(ang_sorted[j - 1]), float(ang_sorted[j])
                c0, c1 = float(curve[j - 1]), float(curve[j])
                bw[i] = a0 + (a1 - a0) * ((ref - 6.0) - c0) / (c1 - c0) if c1 != c0 else a1
    return f, bw, label


def _bounded_radius_at(frequencies, radii, xo_hz: float) -> float | None:
    """Log-frequency interpolation of a finite bracket only; never extrapolate or bridge a gap."""
    f = np.asarray(frequencies, dtype=float)
    r = np.asarray(radii, dtype=float)
    if (f.ndim != 1 or r.shape != f.shape or f.size == 0
            or not np.all(np.isfinite(f)) or np.any(f <= 0)
            or np.any(np.diff(f) <= 0) or not np.isfinite(xo_hz)
            or xo_hz < f[0] or xo_hz > f[-1]):
        return None
    j = int(np.searchsorted(f, xo_hz))
    if j < f.size and f[j] == xo_hz:
        return float(r[j]) if np.isfinite(r[j]) else None
    if j == 0 or j == f.size or not np.all(np.isfinite(r[j-1:j+1])):
        return None
    return float(np.interp(np.log(xo_hz), np.log(f[j-1:j+1]), r[j-1:j+1]))


def horn_cut_widths_by_xo(asset: C.HornAsset, xo_points) -> dict[str, dict[float, float | None]]:
    """Total included H/V widths from actual signed cut angles, not a balloon radius.

    Use the existing frozen polar metric. At a censored edge or invalid/missing
    pattern return unavailable, not an exact 180-degree measurement. Interpolate
    only finite in-band brackets. Stored magnitudes are sufficient for this screen.
    """
    resp = solve_cache.load_response(Path(asset.response_path))
    f = np.asarray(resp.freqs_hz, dtype=float)
    out = {}
    for plane in ("H", "V"):
        angles = np.asarray(getattr(resp, f"{plane.lower()}_angles_deg", []), dtype=float)
        levels = np.asarray(getattr(resp, f"spl_{plane.lower()}_db", []), dtype=float)
        widths = np.full(f.shape, np.nan)
        if (angles.ndim == 1 and angles.size >= 3 and np.all(np.isfinite(angles))
                and np.all(np.diff(angles) > 0) and levels.shape == (f.size, angles.size)):
            i0 = int(np.argmin(np.abs(angles)))
            if abs(angles[i0]) <= 1e-9 and 0 < i0 < angles.size - 1:
                for i, row in enumerate(levels):
                    if not np.all(np.isfinite(row)):
                        continue
                    threshold = row[i0] + 20.0 * math.log10(.5)
                    if row[0] > threshold or row[-1] > threshold:
                        continue
                    width, crossings = polar.beamwidth_deg(angles, row)
                    if crossings >= 2:
                        widths[i] = width
        out[plane] = {float(xo): _bounded_radius_at(f, widths, float(xo)) for xo in xo_points}
    return out


def _radius_handoff(horn_radius: float | None, piston_radius: float) -> str:
    """A per-XO heuristic, NOT a system admission or rejection."""
    if horn_radius is None or not np.isfinite(horn_radius):
        return "HORN_RADIUS_UNAVAILABLE"
    if not np.isfinite(piston_radius):
        return "PISTON_CROSSING_OUTSIDE_FRONT_HEMISPHERE"
    return ("RADIUS_MISMATCH_WARNING" if abs(horn_radius - piston_radius) > BW_MISMATCH_FLAG_DEG
            else "RADIUS_MATCH_HYPOTHESIS")


def _feasibility_row(point: C.BoxPoint, driver_geometry: C.DriverGeometry | None) -> dict[str, Any]:
    """Fabrication rules return status strings (PASS:/FAIL:/skip:); skips are recorded, FAILs gate."""
    statuses = {
        "port": fit_rules.check_port_fits(point),
        "clearance": fit_rules.check_driver_and_brace_clearance(point, driver_geometry),
        "wall": fit_rules.check_wall_thickness(point),
        "horn_clearance": fit_rules.check_woofer_horn_clearance(point, driver_geometry),
    }
    reasons = [f"{name}: {text}" for name, text in statuses.items() if text.startswith("FAIL")]
    skips = [f"{name}: {text}" for name, text in statuses.items() if text.startswith("skip")]
    return {
        "passed": not reasons,          # a skip is not a gate, but it is always disclosed
        "reasons": reasons,
        "skips": skips,
        "statuses": statuses,
    }


def _xo_grid(dsp: C.DspRanges) -> list[float]:
    lo, hi = dsp.xo_hz_range
    return [lo, 0.5 * (lo + hi), hi]


def run_pilot(
    spec: C.SystemSpecV1,
    *,
    driver_stem: str | None = None,
    driver_ts_dir: str | os.PathLike[str] | None = None,
    geometry_path: str | os.PathLike[str] | None = None,
    runs_root: str | os.PathLike[str] | None = None,
    asset_id: str | None = None,
    asset: C.HornAsset | None = None,
    scan_limit: int = 300,
    limit_boxes: int = 8,
    out_dir: str | os.PathLike[str] | None = None,
) -> PilotResult:
    """One fixed-horn pilot: deterministic, CPU-only, no solver, no GPU, no file writes
    except the optional case manifest under the isolated system store."""
    stem = driver_stem or spec.woofer.driver_id
    ts_dir = Path(driver_ts_dir) if driver_ts_dir is not None else _DEFAULT_TS_DIR
    directory = ts_dir if ts_dir.is_dir() else None
    cone = load_cone(stem, directory=directory)
    geometry = sys_drivers.load_driver_geometry(Path(geometry_path)) if geometry_path is not None else None
    driver = C.WooferDriver(
        driver_id=stem, cone=cone,
        geometry_mm=None if geometry is None else geometry.geometry,
        provenance={"driver_ts_dir": str(ts_dir if ts_dir.is_dir() else "examples/drivers"),
                    "source": cone.source,
                    "geometry": None if geometry is None else {
                        "driver_id": geometry.driver_id,
                        "measured_by": geometry.measured_by,
                        "sourced_from": list(geometry.sourced_from),
                        "present_fields": list(geometry.present_fields)}},
        data_quality={"ts_source_present": bool(cone.source),
                      "has_full_geometry": geometry is not None
                      and bool(geometry.completeness["INSTALLED_EXTERIOR_BEM"]),
                      "supports_lf_ts_screening": True})
    # Geometry is optional on the LF/T/S pilot. There is no separate driver-data fidelity
    # tier: the pilot's authority is SCREEN_MAGNITUDE, and installed tiers are only claimed
    # when a caller asks for them. ``data_quality.has_full_geometry`` records completeness.
    # (The old "LF_TS_SCREENING" label was never in the fidelity contract.)

    # 1. horn asset (optional for the LF-only path but required for the polar screen)
    if asset is not None and asset_id is None:
        asset_id = asset.asset_id
    elif asset_id:
        asset = horn_import.find_asset(asset_id, runs_root, scan_limit=scan_limit)
    converted = horn_import.convert_asset(asset) if asset is not None else None

    # 2. feasible boxes (deterministic grids inside bass_reference). Selection keeps a
    # VOLUME SPREAD of the feasible set (smallest half + largest half of the kept count):
    # keeping only the smallest boxes would bias the screen against LF-extension solutions
    # and hide exactly the candidates the master doc cares about ("include exploration
    # diversity"). The feasibility screen still rejects, it does not rank.
    all_boxes = bass_reference.feasible_boxes(cone, spec.cabinet)
    all_boxes.sort(key=lambda b: (b.net_volume_l, b.requested_tuning_hz))
    n = max(1, int(limit_boxes))
    if len(all_boxes) > n:
        half = n // 2
        head = all_boxes[:half]
        tail = all_boxes[-(n - half):]
        boxes = tuple(head + tail)
    else:
        boxes = tuple(all_boxes)

    # 3. Noncoherent diagnostics. Keep the legacy radius columns for consumers,
    # but compare only a single crossover at a time; prefer signed H/V shape evidence.
    f3_target = spec.target.low_freq_f3_hz_max
    xo_points = _xo_grid(spec.dsp)
    a_piston = math.sqrt(cone.sd_m2 / math.pi)
    horn_bw_by_xo: dict[float, float | None] = {}
    piston_bw_by_xo: dict[float, float] = {}
    radius_status: dict[float, str] = {}
    polar_note = ("polar: balloon angular radius vs ideal piston half-angle; "
                  "heuristic only, not total H/V beamwidth or coherent handoff")
    balloon = None
    if converted is not None and converted.response.observation_directions is not None:
        balloon = horn_balloon_beamwidth_screen(converted)
    for xo in xo_points:
        piston_bw_by_xo[xo] = piston.first_minus6db_angle(xo, a_piston)
        horn_bw_by_xo[xo] = (None if balloon is None else
                             _bounded_radius_at(balloon[0], balloon[1], xo))
        radius_status[xo] = _radius_handoff(horn_bw_by_xo[xo], piston_bw_by_xo[xo])
    missing_piston = [xo for xo in xo_points if not np.isfinite(piston_bw_by_xo[xo])]
    mismatch_flag = bool(missing_piston or any(
        status == "RADIUS_MISMATCH_WARNING" for status in radius_status.values()))
    if missing_piston:
        polar_note += ("; ideal piston has no -6 dB crossing in the front half-space at xo="
                       + ", ".join(f"{xo:g} Hz" for xo in missing_piston)
                       + "; censored width, not evidence of system failure")
    # Use the existing magnitude fingerprint engine, with both planes required.
    # Its E_shape threshold has not been calibrated against installed systems.
    shape_screen = None
    cut_widths = None
    shape_reasons: dict[str, list[str]] = {}
    if asset is not None:
        cut_widths = horn_cut_widths_by_xo(asset, xo_points)
        fps = compatibility.extract_horn_fingerprints(
            asset, listening_h_deg=max(abs(x) for x in spec.target.listening_angle_h_deg),
            listening_v_deg=max(abs(x) for x in spec.target.listening_angle_v_deg))
        shape_reasons = {plane: list(fp.reasons) for plane, fp in fps.items() if not fp.accepted}
        if set(fps) == {"H", "V"} and all(fp.accepted for fp in fps.values()):
            shape_screen = compatibility.screen_xo_bands(
                fps, a_piston, candidate_centers_hz=xo_points).to_dict()
        polar_note += ("; H/V shape comparisons are advisory, require both planes, and use "
                       "the symmetric envelope of the requested listening angles")

    rows: list[dict] = []
    for idx, point in enumerate(boxes):
        lf = bass_reference.lf_report_row(point, cone)
        fit = _feasibility_row(point, driver.geometry_mm)
        f3_ok = (f3_target is None) or (np.isfinite(lf["f3_hz"]) and lf["f3_hz"] <= f3_target)
        # LF gate: the spec's own F3 target. The bassbox margin columns (112 dB @ 40 Hz /
        # 118 dB 63-120 Hz) are the MEH mini-bass conventions carried for context only --
        # they are NOT gates for this home hi-fi pilot and never drive the axis status.
        lf_axis = "PASS" if f3_ok else "FAIL"
        feasibility = {
            "bassbox_feasible": bool(point.fits.get("feasible", True)),
            "rules_pass": bool(fit["passed"]),
            "f3_gate": bool(f3_ok),
            "horn_asset_declared": asset is not None,
        }
        xp = "PASS" if all([feasibility["bassbox_feasible"], feasibility["rules_pass"]]) else "FAIL"
        # Retain the historical LF-only warning label for callers without a horn.
        # An actual horn/woofer pair is never rejected by this uncalibrated heuristic.
        xo_axis = "FAIL" if asset is None and mismatch_flag else "SCREEN"
        rows.append({
            "row_id": f"box{idx:02d}",
            "candidate": {
                "driver": cone.name, "kind": point.kind,
                "net_volume_l": point.net_volume_l,
                "external_mm": (point.external_width_mm, point.external_height_mm,
                                point.external_depth_mm),
                "derived_tuning_hz": point.derived_tuning_hz,
                "port_area_cm2": point.port_throat_area_cm2,
                "xo_points_hz": xo_points,
            },
            "sort_key": [0 if xp == "PASS" else 1, 0 if lf_axis == "PASS" else 1,
                         point.net_volume_l],
            # Canonical score-row contract (same shape as woofer_seed): scalar numeric axes,
            # a separate direction map, boolean feasibility columns. A lower F3 is better.
            "numeric_axes": {
                "net_volume_l": float(point.net_volume_l),
                "f3_hz": float(lf["f3_hz"]),
                "margin_40hz_db": float(lf["margin_40hz_db"]),
                "margin_63_120hz_db": float(lf["margin_63_120hz_db"]),
                "spl_max_40hz_db": float(lf["spl_max_40hz_db"]),
            },
            "axis_directions": {
                "net_volume_l": "-",
                "f3_hz": "-",
                "margin_40hz_db": "+",
                "margin_63_120hz_db": "+",
                "spl_max_40hz_db": "+",
            },
            "feasibility": feasibility,
            "feasibility_reasons": fit["reasons"],
            "rules_skips": fit["skips"],
            "lf_row": lf,
            "crossover_screen": {
                "horn_bw_deg": horn_bw_by_xo,
                "piston_bw_deg": piston_bw_by_xo,
                "mismatch_flag": mismatch_flag,
                "policy": POLAR_SCREEN_POLICY,
                "radius_status_by_xo": radius_status,
                "radius_match_centers_hz": [xo for xo, status in radius_status.items()
                                            if status == "RADIUS_MATCH_HYPOTHESIS"],
                "horn_full_width_deg_by_plane_xo": cut_widths,
                "piston_full_width_deg_by_xo": {xo: (2.0 * v if np.isfinite(v) else None)
                                                  for xo, v in piston_bw_by_xo.items()},
                "shape_screen": shape_screen,
                "shape_unavailable_reasons": shape_reasons,
                "note": polar_note,
                "bw_mismatch_flag_deg": BW_MISMATCH_FLAG_DEG,
            },
            "dsp": {"crossover_types": list(spec.dsp.crossover_types),
                    "gain_db": {"horn": 0.0, "woofer": 0.0}, "relative_delay_ms": 0.0},
            "axes": {
                "feasible_construction": xp,
                "lf_headroom": lf_axis,
                "crossover_physics": xo_axis,
                "angular_field": "SCREEN",
            },
            "feasible_construction": xp,      # renderer-facing aliases (score.render_report)
            "lf_headroom": lf_axis,
            "crossover_physics": xo_axis,
            "angular_field": "SCREEN",
            "data_quality": {"lf": "SCREEN_MAGNITUDE", "polar": "SCREEN_MAGNITUDE/SCREEN_COMPLEX_APPROX"},
            "data_support": {
                "lf": "SCREEN_MAGNITUDE (lumped small-signal, free half-space)",
                "polar": ("SCREEN_COMPLEX_APPROX horn balloon (converted stored accel, "
                          "approximate) + ideal piston woofer"),
                "coherent": None,
            },
            "claims": {
                "allowed": ["lf_screening", "noncoherent_polar_screen", "box_feasibility"],
                "refused": ["coherent_sum", "delay_optimization", "absolute_pa_per_volt",
                            "installed_directivity", "system_score"],
            },
            "ids": {
                "system_score_id": C.system_score_id({
                    "candidate": point.net_volume_l, "driver": stem,
                    "objective_version": C.SYSTEM_OBJECTIVE_VERSION,
                    "screen_policy": POLAR_SCREEN_POLICY}),
            },
        })

    report = score.render_report(rows)
    study_hash = C.system_study_id({
        "experiment_id": spec.experiment_id, "mode": spec.mode,
        "asset_id": None if asset is None else asset.asset_id, "driver": stem,
        "n_boxes": len(boxes), "limit_boxes": limit_boxes,
        "pools": {"feasible_boxes": "bass_reference grids"},
        "seed": "deterministic-no-rng",
        "screen_policy": POLAR_SCREEN_POLICY,
    })
    meta = {
        "spec_hash": C.system_study_id(asdict_safe(spec)),
        "study_id": study_hash,
        "system_objective_version": C.SYSTEM_OBJECTIVE_VERSION,
        "fidelity_cap": "screen_only",
        "screen_policy": POLAR_SCREEN_POLICY,
        "gpu_or_solves_used": False,
    }

    result = PilotResult(spec_hash=study_hash, asset=asset, converted=converted,
                         driver=driver, boxes=boxes, report=report, rows=tuple(rows),
                         meta=meta)
    if out_dir is not None:
        case = provenance.new_case_dir(spec.experiment_id, store_root=out_dir, tag="pilot")
        provenance.write_manifest(case, result.to_manifest_payload())
        result.meta["case_dir"] = str(case)
    return result


def asdict_safe(spec: C.SystemSpecV1) -> dict[str, Any]:
    import dataclasses

    return dataclasses.asdict(spec)
