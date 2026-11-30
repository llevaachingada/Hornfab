"""Report-only diagnostics for stored HornLab responses.

The RX research packet's ``03_FIELD_DIAGNOSTICS_AND_EXPERIMENT_MATRIX.md``
defines this analysis. Angles are theta from +Z and phi from +X toward +Y.
Results describe the sampled observation sphere at its stored radius.
"""
from __future__ import annotations

import numpy as np

from hornlab_search.compare.hornfab_side import spl_accel_to_velocity_db
from hornlab_search.solve.base import balloon_dirs_from_angles

from .acoustic_v2 import (balloon_di, balloon_lobes, loading_onset, main_lobe,
                          pattern_control_onset, sphere_weights)
from .loading import LoadingMeasurementSpec, SourcePortSpec, energy_closure, validate_frequency_grid
from .polar import _threshold_db
from .reflection import ReflectionMeasurementSpec, reflection_result
from .spinorama import listening_window_db, spdi_db


METHOD = "directional_report_v1"
MERIDIANS_DEG = (0.0, 22.5, 45.0, 67.5, 90.0)
HARMONIC_ORDERS = (2, 4, 6)
POLE_SPREAD_TOL_DB = 1e-5


def _serializable(value):
    """Represent undefined numeric samples as JSON null."""
    if isinstance(value, np.ndarray):
        return _serializable(value.tolist())
    if isinstance(value, (list, tuple)):
        return [_serializable(item) for item in value]
    if isinstance(value, dict):
        return {key: _serializable(item) for key, item in value.items()}
    if isinstance(value, (float, np.floating)):
        return float(value) if np.isfinite(value) else None
    if isinstance(value, np.generic):
        return value.item()
    return value


def _balloon(resp, nf):
    """Validate both coordinates, including ordering and the two duplicated pole rows."""
    spl = resp.spl_balloon_db
    if spl is None or resp.balloon_dirs is None:
        return "missing", "stored balloon SPL and direction coordinates are required", None
    grid = resp.meta.get("balloon_grid")
    if (not isinstance(grid, (list, tuple)) or len(grid) != 2
            or any(type(count) is not int or count < 3 for count in grid)):
        return "unsupported", "a declared regular full-sphere [n_theta, n_phi] grid is required", None
    nt, nphi = grid
    theta = np.linspace(0.0, 180.0, nt)
    phi = np.linspace(0.0, 360.0, nphi, endpoint=False)
    expected = balloon_dirs_from_angles(np.repeat(theta, nphi), np.tile(phi, nt))
    dirs = np.asarray(resp.balloon_dirs, float)
    if dirs.shape != expected.shape or not np.allclose(dirs, expected, rtol=0, atol=1e-7):
        return "unsupported", "directions disagree with theta-major +Z / +X to +Y full-sphere coordinates", None
    values = np.asarray(spl, float)
    if values.shape != (nf, nt * nphi):
        raise ValueError("balloon SPL shape disagrees with stored frequencies and grid")
    return "valid", None, (theta, phi, values.reshape(nf, nt, nphi))


def _meridian(field, phi_deg):
    """Periodic linear-in-dB interpolation between stored azimuths."""
    step = 360.0 / field.shape[-1]
    index = (phi_deg % 360.0) / step
    nearest = round(index)
    if np.isclose(index, nearest, rtol=0, atol=1e-12):
        return field[..., nearest % field.shape[-1]], 0.0
    low = int(np.floor(index))
    frac = index - low
    return (1.0 - frac) * field[..., low] + frac * field[..., (low + 1) % field.shape[-1]], step


def _polar_ring(theta, field, angle_deg):
    hi = int(np.searchsorted(theta, angle_deg))
    if theta[hi] == angle_deg:
        return field[hi], 0.0
    step = theta[hi] - theta[hi - 1]
    frac = (angle_deg - theta[hi - 1]) / step
    return (1.0 - frac) * field[hi - 1] + frac * field[hi], float(step)


def _coverage(theta, field, drop_db):
    angles = np.r_[-theta[:0:-1], theta]
    cuts = {}
    for phi in MERIDIANS_DEG:
        plus, plus_gap = _meridian(field, phi)
        minus, minus_gap = _meridian(field, phi + 180.0)
        cuts[str(phi)] = {
            **main_lobe(angles, np.r_[minus[:0:-1], plus], drop_db),
            "phi_interpolation_bracket_deg": [minus_gap, plus_gap],
        }
    return cuts


def _ellipse_contour(theta, phi, field, drop_db, target_ellipse):
    """Fit a centered, possibly rotated ellipse to the connected front contour.

    The least-squares variable is inverse squared tangent-plane radius. A
    positive-definite fit is required. Angular residuals remain in degrees.
    """
    front = theta <= 90.0
    angle = theta[front]
    samples = field[front]
    if angle[-1] < 90.0:
        horizon, _ = _polar_ring(theta, field, 90.0)
        angle = np.r_[angle, 90.0]
        samples = np.vstack((samples, horizon))
    threshold = _threshold_db(drop_db)
    below = samples <= threshold
    crossed = below.any(axis=0)
    # A front threshold re-entry makes the sampled contour non-star-shaped.
    reentry = ((samples > threshold) & np.logical_or.accumulate(below, axis=0)).any(axis=0)
    crossings = np.full(phi.size, np.nan)
    col = np.flatnonzero(crossed)
    hi = np.argmax(below[:, col], axis=0)
    lo = hi - 1
    frac = (threshold - samples[lo, col]) / (samples[hi, col] - samples[lo, col])
    crossings[col] = angle[lo] + frac * (angle[hi] - angle[lo])
    result = {"theta_crossing_deg": crossings, "reentry": reentry,
              "censored": ~crossed, "fit": None, "target": None}
    az = np.deg2rad(phi)
    if target_ellipse is not None:
        major, minor, rotation = target_ellipse
        ref = az - np.deg2rad(rotation)
        a, b = np.tan(np.deg2rad([major, minor]))
        shape = np.rad2deg(np.arctan((np.cos(ref)**2 / a**2 + np.sin(ref)**2 / b**2)**-0.5))
        result["target"] = {"theta_deg": shape, "residual_deg": np.where(reentry, np.nan, crossings - shape)}
    if reentry.any():
        return {**result, "status": "non_star_shaped_in_samples"}
    if not crossed.all() or np.any(crossings >= 89.0):
        return {**result, "status": "censored_or_near_tangent_plane_limit"}

    x, y = np.cos(az), np.sin(az)
    design = np.column_stack((x*x, 2*x*y, y*y))
    coeff, _, rank, _ = np.linalg.lstsq(design, np.tan(np.deg2rad(crossings))**-2, rcond=None)
    a, b, c = coeff
    eigenvalues, vectors = np.linalg.eigh([[a, b], [b, c]])
    if rank < 3 or eigenvalues[0] <= 0:
        return {**result, "status": "ellipse_fit_undefined"}
    fitted = np.rad2deg(np.arctan((design @ coeff)**-0.5))
    residual = crossings - fitted
    orient = None if np.isclose(*eigenvalues, rtol=1e-5, atol=0) else np.rad2deg(
        np.arctan2(vectors[1, 0], vectors[0, 0])) % 180.0
    return {**result, "status": "valid", "fit": {
        "semi_axes_deg": np.rad2deg(np.arctan(eigenvalues**-0.5)),
        "major_azimuth_deg": orient, "theta_deg": fitted, "residual_deg": residual,
        "rms_residual_deg": np.sqrt(np.mean(residual**2)),
    }}


def _harmonics(theta, field, rings_deg, null_floor_db):
    result = {}
    for ring in rings_deg:
        level, bracket = _polar_ring(theta, field, ring)
        null = level < null_floor_db
        row = {"status": "valid", "masked_phi": null, "theta_interpolation_bracket_deg": bracket,
               "level_db_re_axis": level, "coefficients_db": None}
        if level.size <= 2 * max(HARMONIC_ORDERS):
            row["status"] = "azimuth_grid_too_coarse"
        elif null.any():
            row["status"] = "null_censored"
        else:
            # f(phi) = f0 + sum(a_m cos(m phi) + b_m sin(m phi)).
            coeff = 2.0 * np.fft.rfft(level, norm="forward")[list(HARMONIC_ORDERS)]
            row["coefficients_db"] = {str(order): {"cos": z.real, "sin": -z.imag, "amplitude": abs(z)}
                                       for order, z in zip(HARMONIC_ORDERS, coeff)}
        result[str(ring)] = row
    return result


def _notch(log_freq, residual, threshold_db):
    index = int(np.argmin(residual))
    if residual[index] > -threshold_db:
        return None
    lo = hi = index
    while lo > 0 and residual[lo - 1] <= -threshold_db:
        lo -= 1
    while hi < len(log_freq) - 1 and residual[hi + 1] <= -threshold_db:
        hi += 1
    left, right = log_freq[lo], log_freq[hi]
    if lo > 0:
        left = np.interp(-threshold_db, residual[[lo, lo - 1]], log_freq[[lo, lo - 1]])
    if hi < len(log_freq) - 1:
        right = np.interp(-threshold_db, residual[[hi, hi + 1]], log_freq[[hi, hi + 1]])
    return {"frequency_hz": 2**log_freq[index], "depth_db": -residual[index],
            "bracket_hz": [2**left, 2**right], "width_octaves": right - left,
            "low_censored": lo == 0, "high_censored": hi == len(log_freq) - 1}


def _spectral(freqs, theta, phi, relative, band, null_floor_db, notch_drop_db):
    selected = (freqs >= band[0]) & (freqs <= band[1])
    if selected.sum() < 2:
        return {"status": "missing", "reason": "need at least two stored frequencies in the requested band"}
    log_freq = np.log2(freqs[selected])
    data = relative[selected]
    # No integration over missing data or interpolation of an entirely missed notch.
    valid = np.all(np.isfinite(data) & (data >= null_floor_db), axis=0)
    step = np.diff(log_freq)
    weights = np.r_[step, 0.0] + np.r_[0.0, step]
    weights /= weights.sum()
    mean = np.sum(data[:, valid] * weights[:, None], axis=0)
    residual = data[:, valid] - mean
    rms = np.full(valid.shape, np.nan)
    rms[valid] = np.sqrt(np.sum(residual**2 * weights[:, None], axis=0))

    # Front-sector summaries are equal-angle samples of the specified meridians,
    # separate from the solid-angle weighted full-sphere pattern correlation.
    sector = {}
    front = (theta > 0.0) & (theta <= 90.0)
    near_axis = theta <= 30.0
    for meridian in MERIDIANS_DEG:
        positive, _ = _meridian(data, meridian)
        negative, _ = _meridian(data, meridian + 180.0)
        cuts = np.column_stack((negative, positive))
        angles = np.r_[-theta, theta]
        for name, mask in (("0_to_30_deg", front & near_axis), ("30_to_90_deg", front & ~near_axis)):
            inside = np.r_[mask, mask]
            usable = inside & np.all(np.isfinite(cuts) & (cuts >= null_floor_db), axis=0)
            entry = {"p90_directional_rms_db": None, "worst": None, "n_used": int(usable.sum()),
                     "n_total": int(inside.sum())}
            if usable.any():
                traces = cuts[:, usable]
                curves = traces - np.sum(traces * weights[:, None], axis=0)
                point_rms = np.sqrt(np.sum(curves**2 * weights[:, None], axis=0))
                worst = int(np.argmax(point_rms))
                deepest = np.unravel_index(np.argmin(curves), curves.shape)[1]
                entry["p90_directional_rms_db"] = float(np.quantile(point_rms, 0.9))
                entry["worst"] = {"signed_theta_deg": angles[usable][worst], "rms_db": point_rms[worst]}
                entry["deepest_notch"] = _notch(log_freq, curves[:, deepest], notch_drop_db)
                if entry["deepest_notch"] is not None:
                    entry["deepest_notch"]["signed_theta_deg"] = angles[usable][deepest]
            sector[f"{meridian}/{name}"] = entry

    angular_weights = sphere_weights(valid.shape)
    adjacent = []
    for pair in zip(data[:-1], data[1:]):
        first, second = [row.ravel() for row in pair]
        good = np.isfinite(first) & np.isfinite(second) & (first >= null_floor_db) & (second >= null_floor_db)
        w = angular_weights[good]
        count = float(w.sum())
        corr = None
        if count > 0:
            a, b = first[good], second[good]
            a, b = a - np.average(a, weights=w), b - np.average(b, weights=w)
            norm = np.sqrt(np.sum(w*a*a) * np.sum(w*b*b))
            if norm > 1e-20:
                corr = float(np.clip(np.sum(w*a*b) / norm, -1.0, 1.0))
        adjacent.append({"correlation": corr, "solid_angle_fraction_used": count})
    return {"status": "valid" if valid.any() else "null_censored", "requested_band_hz": band,
            "frequency_samples_hz": freqs[selected], "max_frequency_step_octaves": step.max(),
            "weighting": "trapezoidal over stored log2 frequency samples",
            "theta_deg": theta, "phi_deg": phi, "directional_rms_db": rms,
            "masked_directions": ~valid, "meridian_front_sectors": sector,
            "notch_threshold_below_band_mean_db": notch_drop_db,
            "adjacent_levels_weighted_pearson": adjacent}


def directional_report(resp, *, bands_hz=None, rings_deg=(15.0, 30.0, 45.0, 60.0),
                       null_floor_db=-60.0, notch_drop_db=6.0, target_ellipse=None,
                       contour_drop_db=6.0, coverage_targets_deg=None, pattern_dwell=3):
    """Evaluate a stored response without solving or changing its objective.

    ``target_ellipse`` is optional ``(major_theta, minor_theta, phi_rotation)``
    in degrees at ``contour_drop_db``. ``bands_hz`` is a mapping of named bands.
    The null floor applies to normalized off-axis spectral and harmonic analysis,
    and to the axis when it falls this far below the brightest direction.
    ``coverage_targets_deg`` maps ``H``, ``V`` or a balloon meridian azimuth
    string (e.g. ``"22.5"``) to a declared width and tolerance in degrees.
    """
    freqs = validate_frequency_grid(resp.freqs_hz)
    if not np.isfinite(null_floor_db) or null_floor_db >= -10.0:
        raise ValueError("null_floor_db must be finite and below -10 dB")
    if not np.isfinite(notch_drop_db) or notch_drop_db <= 0.0:
        raise ValueError("notch_drop_db must be positive and finite")
    if not np.isfinite(contour_drop_db) or not 0.0 < contour_drop_db < -null_floor_db:
        raise ValueError("contour_drop_db must be positive and above the analysis floor in level")
    if not all(np.isfinite(ring) and 0.0 < ring < 90.0 for ring in rings_deg):
        raise ValueError("harmonic rings must be strictly inside the forward hemisphere")
    if target_ellipse is not None:
        major, minor, rotation = target_ellipse
        if not (np.isfinite(rotation) and 0.0 < minor <= major < 89.0):
            raise ValueError("target ellipse needs finite 0 < minor <= major < 89 degree semi-angles")
    targets = {} if coverage_targets_deg is None else dict(coverage_targets_deg)
    for meridian, (width, tolerance) in targets.items():
        if meridian not in {"H", "V", *map(str, MERIDIANS_DEG)}:
            raise ValueError(f"unsupported coverage target meridian: {meridian}")
        if not np.isfinite([width, tolerance]).all() or not 0.0 < width <= 360.0 or tolerance <= 0.0:
            raise ValueError("coverage targets require finite positive widths and tolerances")
    if type(pattern_dwell) is not int or pattern_dwell < 1:
        raise ValueError("pattern_dwell must be a positive integer")
    bands = {"stored": (float(freqs[0]), float(freqs[-1]))} if bands_hz is None else dict(bands_hz)
    for lo, hi in bands.values():
        if not np.isfinite([lo, hi]).all() or not 0.0 < lo <= hi:
            raise ValueError("spectral bands must be finite ordered positive limits")

    source = SourcePortSpec.from_response(resp)
    reflection = reflection_result(resp, source, ReflectionMeasurementSpec(phasor_basis=source.phasor_basis))
    if source.source_basis != "uniform_normal_velocity":
        reflection["power_w"] = None
        reflection["power_reason"] = "accepted-power formula requires a declared uniform normal source"
    distance = resp.meta.get("distance_m")
    listening = listening_window_db(resp.h_angles_deg, resp.spl_h_db, resp.v_angles_deg, resp.spl_v_db)
    drop_levels = tuple(sorted({3.0, 6.0, 10.0, float(contour_drop_db)}))
    stored_plane_coverage = {}
    for name, angles, spl in (("H", resp.h_angles_deg, resp.spl_h_db),
                              ("V", resp.v_angles_deg, resp.spl_v_db)):
        angles, spl = np.asarray(angles, float), np.asarray(spl, float)
        if angles.ndim != 1 or spl.shape != (freqs.size, angles.size):
            raise ValueError(f"stored {name} plane shape disagrees with its angles or frequencies")
        axis_indices = np.flatnonzero(np.abs(angles) < 1e-9)
        if axis_indices.size != 1:
            raise ValueError(f"stored {name} plane needs exactly one on-axis sample")
        stored_plane_coverage[name] = {
            str(drop): [main_lobe(angles, row, drop) if np.isfinite(row).all()
                        and row[axis_indices[0]] - row.max() >= null_floor_db
                        else {"status": "invalid_field_or_axis_reference_null"} for row in spl]
            for drop in drop_levels
        }
    result = {"method": METHOD, "freqs_hz": freqs, "observation": {
        "kind": "stored_finite_radius", "distance_m": distance, "backend": resp.backend,
        "source_motion": resp.meta.get("source_motion"), "spl_reference": resp.meta.get("spl_reference"),
        "quadrants": resp.meta.get("quadrants"), "symmetry_plane": resp.meta.get("symmetry_plane"),
        "convergence": {"status": "unavailable", "reason": "one stored observation radius and grid"},
        "complex_balloon_available": resp.p_balloon is not None,
    }, "loading": {"onset": loading_onset(freqs, resp.z_throat), "port_reference": reflection,
                    "crossover": {"status": "unavailable", "reason": "no coherent horn/woofer system response"}},
       "pattern_control_onset": {"status": "unavailable", "reason": "no coverage and dwell criterion declared"},
       "listening_window_db_as_stored": listening, "stored_plane_coverage": stored_plane_coverage,
       "drop_threshold_db_re_axis": {str(drop): _threshold_db(drop) for drop in drop_levels}}
    status, reason, axes = _balloon(resp, freqs.size)
    result["balloon"] = {"status": status, "reason": reason}
    onset = {}
    for plane in ("H", "V"):
        if plane in targets:
            widths = [row["width_deg"] if row["status"] == "valid" else np.nan
                      for row in stored_plane_coverage[plane]["6.0"]]
            onset[plane] = pattern_control_onset(freqs, widths, *targets[plane], dwell=pattern_dwell)
    if targets:
        result["pattern_control_onset"] = {"target_drop_db_label": 6.0, "meridians": onset,
                                           "coverage_targets_deg": targets}
    if axes is None:
        for meridian in targets.keys() - onset.keys():
            onset[meridian] = {"status": "unavailable", "reason": reason}
        return _serializable(result)

    theta, phi, field = axes
    field = field.copy()
    with np.errstate(invalid="ignore"):
        pole_spread = np.ptp(field[:, [0, -1]], axis=2)
        valid = np.isfinite(field).all(axis=(1, 2)) & (pole_spread[:, 0] <= POLE_SPREAD_TOL_DB)
        # The rear pole is a single direction and contributes zero solid angle.
        # Collapse the duplicate samples for angular descriptors, preserving their
        # discrepancy as a separate flag. A suspect *front* pole masks normalization.
        rear_peak = field[:, -1].max(axis=1, keepdims=True)
        field[:, -1] = rear_peak + 10.0 * np.log10(np.mean(10.0 ** ((field[:, -1] - rear_peak) / 10.0),
                                                         axis=1, keepdims=True))
    axis = np.where(valid, field[:, 0].mean(axis=1), np.nan)
    reference_ok = valid & (axis - field.max(axis=(1, 2)) >= null_floor_db)
    flat = np.where(reference_ok[:, None], field.reshape(freqs.size, -1), np.nan)
    relative = (flat - axis[:, None]).reshape(field.shape)
    directivity = balloon_di(flat, (theta.size, phi.size))
    lobes = {str(drop): balloon_lobes(flat, (theta.size, phi.size), drop) for drop in drop_levels}
    for diagnostic in lobes.values():
        for i, angle in enumerate(diagnostic["outside_peak_theta_deg"]):
            if angle in (0.0, 180.0):
                diagnostic["outside_peak_phi_deg"][i] = None
    rows = []
    for i, relative_map in enumerate(relative):
        if not valid[i]:
            rows.append({"status": "invalid_nonfinite_field_or_inconsistent_poles"})
        elif not reference_ok[i]:
            rows.append({"status": "axis_reference_null"})
        else:
            rows.append({"status": "valid", "coverage": {str(drop): _coverage(theta, relative_map, drop)
                         for drop in drop_levels}, "harmonics": _harmonics(theta, relative_map, rings_deg, null_floor_db),
                         "ellipse": _ellipse_contour(theta, phi, relative_map, contour_drop_db, target_ellipse)})
    for meridian in targets.keys() - onset.keys():
        widths = np.full(freqs.shape, np.nan)
        for i, row in enumerate(rows):
            if row["status"] == "valid":
                crossing = row["coverage"]["6.0"][meridian]
                if crossing["status"] == "valid":
                    widths[i] = crossing["width_deg"]
        onset[meridian] = pattern_control_onset(freqs, widths, *targets[meridian], dwell=pattern_dwell)

    weights = sphere_weights((theta.size, phi.size))
    # Sound-power response retains the archive dB/drive reference. Absolute acoustic
    # power in watts needs a verified medium, range/field assumption and source basis.
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        mean_db = 10.0 * np.log10(10.0 ** (field.reshape(freqs.size, -1) / 10.0) @ weights)
    mean_db[~valid] = np.nan
    power = {"status": "unavailable", "reason": "declared unit normal acceleration and port/medium metadata required"}
    axis_velocity = None
    if source.native_excitation == "unit_normal_acceleration" and source.source_basis == "uniform_normal_velocity":
        axis_velocity = spl_accel_to_velocity_db(axis, freqs)
        if valid.all():
            closure = energy_closure(resp, source, LoadingMeasurementSpec(phasor_basis=source.phasor_basis))
            power = {"status": closure["status"], "reason": closure.get("reason"),
                     "radiated_w_at_unit_velocity": closure.get("radiated_power_w"),
                     "distance_m": closure.get("distance_m"), "medium_source": source.medium_source,
                     "basis": "outgoing-wave pressure-only estimate at finite radius"}
    result["balloon"].update(
        status="valid" if reference_ok.all() else "partial" if reference_ok.any() else "invalid",
        reason=None if reference_ok.all() else "one or more frequencies have invalid fields or axis references",
        theta_deg=theta, phi_deg=phi, theta_step_deg=theta[1], phi_step_deg=phi[1],
        quadrature_sr=weights.reshape(theta.size, phi.size) * (4.0 * np.pi),
        pole_spread_tolerance_db=POLE_SPREAD_TOL_DB,
        pole_spread_db={"front": pole_spread[:, 0], "rear": pole_spread[:, 1]},
        rear_pole_inconsistency=pole_spread[:, 1] > POLE_SPREAD_TOL_DB,
        null_floor_db=null_floor_db, contour_drop_db=contour_drop_db, target_ellipse=target_ellipse,
        axis_db_as_stored=axis, axis_db_at_unit_velocity=axis_velocity,
        mean_sphere_db_as_stored=mean_db, pressure_based_power_estimate=power,
        di=directivity, spdi_db=spdi_db(listening, axis, directivity["di_db"]),
        lobes=lobes, rows=rows,
        spectra={name: _spectral(freqs, theta, phi, relative, band, null_floor_db, notch_drop_db)
                 for name, band in bands.items()},
    )
    return _serializable(result)


def compare_observation_radii(reference, comparison, *, origin_m, sound_speed_m_s, null_floor_db=-60.0):
    """Compare two finite radii for one declared common source, geometry and origin.

    Both Responses must use the HornLab exp(-iωt) convention. For an outward
    wave, ``r exp(-ikr) p`` converges as r grows. Differences between two radii
    quantify sensitivity to radius without establishing the asymptotic limit.
    The caller must verify case identity and common origin from solve provenance.
    """
    origin = np.asarray(origin_m, float)
    if origin.shape != (3,) or not np.isfinite(origin).all():
        raise ValueError("declare a finite common 3D observation origin in metres")
    if not np.isfinite(sound_speed_m_s) or sound_speed_m_s <= 0.0:
        raise ValueError("sound speed must be finite and positive")
    if not np.isfinite(null_floor_db) or null_floor_db >= 0.0:
        raise ValueError("null floor must be finite and negative")
    freqs = validate_frequency_grid(reference.freqs_hz)
    if not np.array_equal(freqs, validate_frequency_grid(comparison.freqs_hz)):
        raise ValueError("finite-radius comparison needs identical stored frequencies")
    for key in ("source_motion", "spl_reference", "symmetry_plane", "quadrants"):
        if reference.meta.get(key) != comparison.meta.get(key):
            raise ValueError(f"finite-radius comparison needs matching {key}")
    radii = [item.meta.get("distance_m") for item in (reference, comparison)]
    if any(r is None or not np.isfinite(r) or r <= 0.0 for r in radii) or radii[0] == radii[1]:
        raise ValueError("finite-radius comparison needs two distinct positive stored radii")

    a_status, a_reason, a_axes = _balloon(reference, freqs.size)
    b_status, b_reason, b_axes = _balloon(comparison, freqs.size)
    if a_status != "valid" or b_status != "valid":
        return {"status": "unavailable", "reason": a_reason or b_reason}
    if not np.array_equal(reference.balloon_dirs, comparison.balloon_dirs):
        raise ValueError("finite-radius comparison needs matching directions")
    if reference.p_balloon is None or comparison.p_balloon is None:
        return {"status": "unavailable", "reason": "both archives must carry complex balloon pressure"}

    theta, phi, _ = a_axes
    shape = (freqs.size, theta.size * phi.size)
    pressure = [np.asarray(item.p_balloon, complex) for item in (reference, comparison)]
    if any(item.shape != shape for item in pressure) or a_axes[2].shape != b_axes[2].shape:
        raise ValueError("complex balloon dimensions disagree with the common grid")
    k = 2.0 * np.pi * freqs / sound_speed_m_s
    aligned = [radius * p * np.exp(-1j * k[:, None] * radius) for radius, p in zip(radii, pressure)]
    wa = sphere_weights((theta.size, phi.size))
    bands = []
    for a, b in zip(*aligned):
        value = {"max_abs_db": None, "rms_db": None, "max_abs_phase_deg": None, "rms_phase_deg": None,
                 "solid_angle_fraction_used": 0.0}
        if np.isfinite(a).all() and np.isfinite(b).all():
            a_abs, b_abs = np.abs(a), np.abs(b)
            floor_ratio = 10**(null_floor_db / 20.0)
            good = (a_abs > a_abs.max() * floor_ratio) & (b_abs > b_abs.max() * floor_ratio)
            weights = wa[good]
            if weights.sum() > 0:
                ratio = b[good] / a[good]
                levels = 20.0 * np.log10(np.abs(ratio))
                phase = np.angle(ratio, deg=True)
                value.update(max_abs_db=np.max(np.abs(levels)), rms_db=np.sqrt(np.average(levels**2, weights=weights)),
                             max_abs_phase_deg=np.max(np.abs(phase)), rms_phase_deg=np.sqrt(np.average(phase**2, weights=weights)),
                             solid_angle_fraction_used=weights.sum())
        bands.append(value)
    used = sum(row["solid_angle_fraction_used"] > 0 for row in bands)
    return _serializable({"status": "valid" if used == len(bands) else "partial" if used else "invalid",
                          "method": "finite-radius outgoing-wave range and phase correction",
                          "radii_m": radii, "origin_m_declared": origin, "sound_speed_m_s": sound_speed_m_s,
                          "freqs_hz": freqs, "null_floor_db_below_each_sphere_peak": null_floor_db,
                          "rows": bands})
