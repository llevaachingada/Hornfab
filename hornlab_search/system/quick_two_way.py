"""Quick two-way check: one solved horn + one woofer + one box, CPU only, in well under a second.

It answers "is this pairing worth a closer look, and roughly where would it cross over?" by joining
models that already exist. Nothing here is a new acoustic model:

* bass, excursion and port limits: ``tools/bassbox.py`` through :mod:`.bass_reference` (half space, 1 m);
* horn beam width and throat loading: the stored solve, read from the Explorer snapshot;
* woofer beam width: the ideal rigid piston of :mod:`.piston` (its own warning applies: no cone
  breakup, no finite baffle);
* compression-driver limits: the published values in ``drivers/catalog``;
* independent woofer measurements: ``examples/systems/driver_measurements`` when a record exists.

It never claims a summed response, absolute horn SPL, driver phase or a delay. Those need measured
complex driver data, or an installed Boundary Lab solve for the geometry part.
"""
from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import yaml

from hornlab_search.constants import C_AIR
from hornlab_search.meh.drivers import ConeDriver
from hornlab_search.system import bass_reference as BR
from hornlab_search.system.piston import first_minus6db_angle, ka, piston_directivity

SCHEMA = "hornlab-quick-two-way-v1"
MEASUREMENT_SCHEMA = "hornlab-woofer-measurements-v1"
MEASUREMENTS_DIR = Path("examples/systems/driver_measurements")
#: Crossover frequencies considered, and the widest gap between solved frequencies that is bridged.
XO_BAND_HZ = (400.0, 2500.0)
MAX_GAP_OCT = 0.5
#: Display bands for the horizontal edge difference at the crossover. Judgement labels, not evidence.
CLOSE_DB, FAIR_DB = 2.0, 4.0
#: Explorer's default loading threshold (Re z, normalised to rho c).
LOAD_THRESHOLD = 0.7

#: 12-inch cones narrow earlier than an ideal piston. Frequency of the 30-degree, -3 dB point, lab / piston:
#: B&C 12NDL88 900 Hz, REDCATT 121XR-X8 900 Hz, B&C 12CXN88 1000 Hz (audioXpress Test Bench) against about
#: 1360 Hz for Sd 522 cm2. Three 10-inch tests averaged within 10% and keep the ideal piston.
TWELVE_INCH_SD_CM2 = (460.0, 620.0)
TWELVE_INCH_FACTOR = (900.0 + 900.0 + 1000.0) / 3.0 / 1364.0
LIMITS = (
    "The woofer beam is an estimate. 10-inch: an ideal piston, within 10% of three lab tests. 12-inch: the same piston "
    "shifted about 30% lower in frequency to match three lab tests. Neither shows cone breakup.",
    "Bass is a half-space box model with published T/S values. Room gain and baffle step are not included.",
    "No summed response, horn SPL, phase or delay is predicted. Set delay by measurement.",
)


def _number(name: str, value: Any, lo: float, hi: float) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a number")
    try:
        x = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a number, got {value!r}") from None
    if not (math.isfinite(x) and lo <= x <= hi):
        raise ValueError(f"{name} must be between {lo:g} and {hi:g}, got {value!r}")
    return x


def _clean(values: Any, digits: int = 3) -> list[float | None]:
    return [round(float(v), digits) if math.isfinite(float(v)) else None for v in np.atleast_1d(values)]


# --------------------------------------------------------------------------- bass

def bass(cone: ConeDriver, *, kind: str, volume_l: Any, tuning_hz: Any = None,
         port_area_cm2: Any = None) -> dict:
    """Response, limits and a buildable cabinet estimate for one box, all from ``bassbox``."""
    bb = BR.bassbox
    vb = _number("volume_l", volume_l, 2.0, 500.0)
    problems: list[str] = []
    neck = None
    if kind == "sealed":
        box = bb.Box("sealed", vb)
    elif kind == "vented":
        fb = _number("tuning_hz", tuning_hz, 15.0, 120.0)
        area = _number("port_area_cm2", port_area_cm2, 5.0, 800.0)
        s_port = area * 1e-4
        l_eff = bb.port_effective_length(vb * 1e-3, fb, s_port)
        neck = (l_eff - bb.N_END * 0.85 * math.sqrt(s_port / math.pi)) * 1e3
        if neck < BR._MIN_PORT_NECK_MM:
            raise ValueError(f"the port would be {max(neck, 0):.0f} mm long, too short to build: "
                             "use a larger port area, a lower tuning or a smaller box")
        box = bb.Box("vented", vb, fb, area, neck)
    else:
        raise ValueError("box kind must be 'sealed' or 'vented'")
    cabinet = bb.box_dimensions_mm(cone, box)
    if neck is not None and neck > cabinet.max_port_length_mm:
        problems.append(f"the {neck:.0f} mm port needs a bend or a deeper box "
                        f"(straight room in the estimated cabinet: {cabinet.max_port_length_mm:.0f} mm)")
    if cabinet.d_int_mm < float(cone.depth_mm) + BR._REAR_CLEARANCE_MM:
        problems.append("the estimated cabinet is too shallow for this driver; make it wider and deeper")
    f = BR.LF_FREQS_HZ
    state = bb.evaluate(f, cone, box, volts=1.0)
    limit = bb.max_spl(f, cone, box)
    at = lambda curve, hz: float(bb._spl_at(f, curve, hz))  # noqa: E731
    f3 = float(bb._f3_hz(f, state.spl_db))
    keep = slice(None, None, 4)
    return {
        "kind": kind, "volume_l": vb, "tuning_hz": None if neck is None else round(float(box.tuning_hz), 2),
        "port_area_cm2": None if neck is None else area,
        "port_length_mm": None if neck is None else round(neck, 1),
        "port_diameter_mm": None if neck is None else round(20.0 * math.sqrt(area / math.pi), 1),
        "cabinet_ext_mm": [round(v) for v in cabinet.ext_mm],
        "f3_hz": round(f3, 1) if math.isfinite(f3) else None,
        "max_spl_db": {str(hz): round(at(limit["spl_max_db"], hz), 1) for hz in (40, 63, 100)},
        "limited_by": {str(hz): str(limit["limiting"][int(np.argmin(np.abs(f - hz)))]) for hz in (40, 63, 100)},
        "curve": {"freqs_hz": _clean(f[keep], 2), "spl_2v83_db": _clean(state.spl_at_2v83_db[keep], 2),
                  "spl_max_db": _clean(limit["spl_max_db"][keep], 2)},
        "problems": problems, "reference": "1 m, half space",
    }


# --------------------------------------------------------------------------- beam match

def _interp(freqs: Sequence[float], values: Sequence[Any] | None, censored: Sequence[Any] | None,
            at: np.ndarray) -> np.ndarray:
    """Linear in log frequency between neighbouring solved points. No extrapolation, no long bridges."""
    out = np.full(at.shape, np.nan)
    if not values:
        return out
    f = np.asarray(freqs, float)
    v = np.array([np.nan if x is None else float(x) for x in values])
    if censored:
        v[np.array([bool(c) for c in censored])] = np.nan        # only a lower bound, not a width
    for i in range(len(f) - 1):
        if not (math.isfinite(v[i]) and math.isfinite(v[i + 1])) or math.log2(f[i + 1] / f[i]) > MAX_GAP_OCT:
            continue
        m = (at >= f[i]) & (at <= f[i + 1])
        t = np.log(at[m] / f[i]) / math.log(f[i + 1] / f[i])
        out[m] = v[i] + t * (v[i + 1] - v[i])
    return out


def _runs(grid: np.ndarray, mask: np.ndarray) -> list[list[int]]:
    """Contiguous ``[lo, hi]`` frequency ranges where ``mask`` holds."""
    out, start = [], None
    for i, good in enumerate([*mask, False]):
        if good and start is None:
            start = i
        elif not good and start is not None:
            out.append([round(float(grid[start])), round(float(grid[i - 1]))])
            start = None
    return out


def beam_model(cone: ConeDriver, measured: Mapping[str, Any] | None) -> dict:
    """Effective piston radius for the woofer's beam, and where it comes from.

    ``factor`` is measured / ideal frequency of the 30-degree, -3 dB point. Scaling the whole pattern by
    one lab point is an approximation; it is far closer than the ideal piston for 12-inch cones.
    """
    radius = math.sqrt(cone.sd_m2 / math.pi)
    # |2 J1(x)/x| = -3 dB at x = k a sin(30 deg) = 1.612
    ideal = 1.612 * C_AIR / (math.pi * radius)
    hz = ((measured or {}).get("beam_check") or {}).get("minus3db_30deg_hz")
    if hz:
        factor, basis = float(hz) / ideal, "this woofer's lab test"
    elif TWELVE_INCH_SD_CM2[0] <= cone.sd_cm2 <= TWELVE_INCH_SD_CM2[1]:
        factor, basis = TWELVE_INCH_FACTOR, "average of three 12-inch lab tests"
    else:
        factor, basis = 1.0, "ideal piston"
    return {"radius_m": radius / factor, "factor": round(factor, 3), "basis": basis}


def match(curve: Mapping[str, Any], cone: ConeDriver, *, mouth_height_mm: float | None,
          cd_min_hz: float | None = None, woofer_max_hz: float | None = None, xo_hz: Any = None,
          load_threshold: Any = LOAD_THRESHOLD, beam: Mapping[str, Any] | None = None) -> dict:
    """Compare the two beams where the horn is 6 dB down, and suggest a crossover.

    ``edge_difference_db`` is the woofer's level at the horn's own -6 dB angle, plus 6 dB: 0 means
    both beams fall off together, positive means the woofer radiates wider. Unlike a width-to-width
    comparison it also works where an ideal piston never falls 6 dB (below about ka 2.2).

    The suggestion is the LOWEST frequency that meets the driver limit, the loading threshold and
    the "fair" band, because a lower crossover widens the vertical window between the two sources.
    """
    threshold = _number("load_threshold", load_threshold, 0.05, 2.0)
    grid = np.geomspace(*XO_BAND_HZ, 133)                       # 1/50 octave
    if xo_hz is not None:
        grid = np.unique(np.append(grid, _number("xo_hz", xo_hz, *XO_BAND_HZ)))
    f = curve["freqs_hz"]
    main = bool(curve.get("main_lobe_h_deg"))
    def width(plane: str) -> np.ndarray:
        if main:
            return _interp(f, curve.get(f"main_lobe_{plane}_deg"), curve.get(f"main_lobe_{plane}_censored"), grid)
        # legacy widths store 180 where the pattern never falls 6 dB
        raw = curve.get(f"bw_{plane}_deg") or []
        return _interp(f, raw, [x is None or x >= 180.0 for x in raw], grid)
    h, v, load = width("h"), width("v"), _interp(f, curve.get("re_z_throat"), None, grid)
    beam = beam or beam_model(cone, None)
    radius = float(beam["radius_m"])
    woofer = np.array([2.0 * first_minus6db_angle(x, radius) for x in grid])
    def edge(full_width: np.ndarray) -> np.ndarray:
        out = np.full(grid.shape, np.nan)
        for n, w in enumerate(full_width):
            if math.isfinite(w) and 0.0 < w <= 180.0:
                level = abs(float(piston_directivity(grid[n], radius, w / 2.0)))
                out[n] = 20.0 * math.log10(max(level, 1e-6)) + 6.0
        return out
    diff, diff_v = edge(h), edge(v)
    lo, hi = cd_min_hz or XO_BAND_HZ[0], woofer_max_hz or XO_BAND_HZ[1]
    allowed = np.isfinite(diff) & (grid >= lo) & (grid <= hi)
    good = allowed & (np.abs(diff) <= FAIR_DB) & np.isfinite(load) & (load >= threshold)
    best = int(np.argmax(good)) if good.any() else None
    closest = int(np.argmin(np.where(allowed, np.abs(diff), np.inf))) if allowed.any() else None
    if xo_hz is not None:
        pick = int(np.argmin(np.abs(grid - float(xo_hz))))
    else:
        pick = closest if best is None else best
    spacing = None
    if mouth_height_mm and cone.frame_od_mm:
        spacing = (float(mouth_height_mm) + float(cone.frame_od_mm)) / 2.0

    def point(i: int | None) -> dict | None:
        if i is None:
            return None
        x = float(grid[i])
        num = lambda a, d=1: round(float(a[i]), d) if math.isfinite(a[i]) else None  # noqa: E731
        d = num(diff)
        out = {"hz": round(x), "horn_h_deg": num(h), "horn_v_deg": num(v), "woofer_deg": num(woofer),
               "edge_difference_h_db": d, "edge_difference_v_db": num(diff_v),
               "match": None if d is None else "close" if abs(d) <= CLOSE_DB else "fair" if abs(d) <= FAIR_DB else "poor",
               "woofer_ka": round(float(ka(x, radius)), 2), "horn_load": num(load, 2),
               "load_ok": None if not math.isfinite(load[i]) else bool(load[i] >= threshold),
               "cautions": []}
        if cd_min_hz and x < cd_min_hz - 0.5:
            out["cautions"].append(f"below the compression driver's published minimum of {cd_min_hz:g} Hz")
        if woofer_max_hz and x > woofer_max_hz + 0.5:
            out["cautions"].append(f"above the woofer's measured useful limit of {woofer_max_hz:g} Hz")
        if out["load_ok"] is False:
            out["cautions"].append(f"throat loading {load[i]:.2f} is below {threshold:g}; the driver works harder here")
        if out["load_ok"] is None:
            out["cautions"].append("no stored throat loading at this frequency")
        if d is None:
            out["cautions"].append("no beam width to compare at this frequency")
        if spacing:
            s = C_AIR * 1e3 / (2.0 * x * spacing)
            out["vertical_null_deg"] = round(math.degrees(math.asin(s)), 1) if s <= 1.0 else None
        return out

    return {"woofer_beam": {k: beam[k] for k in ("factor", "basis")},
            "basis": "main_lobe" if main else "legacy_minus6db", "load_threshold": threshold,
            "limits_hz": {"compression_driver_min": cd_min_hz, "woofer_max": woofer_max_hz},
            "center_spacing_mm": None if spacing is None else round(spacing),
            "suggested": point(best), "closest_match": point(closest), "selected": point(pick),
            "good_hz": _runs(grid, good),
            "curve": {"freqs_hz": _clean(grid, 1), "horn_h_deg": _clean(h, 1), "horn_v_deg": _clean(v, 1),
                      "woofer_deg": _clean(woofer, 1), "horn_load": _clean(load)}}


# --------------------------------------------------------------------------- levels and evidence

def level_start(cone: ConeDriver, cd_sensitivity_db: float | None, cd_ohm: float | None) -> dict | None:
    """Nominal horn attenuation from published sensitivities. A starting point, not a calibration."""
    if cone.sens_db_2v83 is None or cd_sensitivity_db is None or not cd_ohm:
        return None
    cd = cd_sensitivity_db + 10.0 * math.log10(8.0 / cd_ohm)
    return {"woofer_db_2v83": cone.sens_db_2v83, "driver_db_2v83": round(cd, 1),
            "horn_gain_db": round(cone.sens_db_2v83 - cd, 1),
            "note": "Published numbers; the driver was rated on its maker's horn, not this one. Expect several dB of error."}


def load_measurements(root: str | Path, driver_id: str) -> dict | None:
    """The sourced independent record for a woofer, or None. A malformed record is an error."""
    path = Path(root) / MEASUREMENTS_DIR / f"{driver_id}.yaml"
    if not path.is_file():
        return None
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != MEASUREMENT_SCHEMA or data.get("driver_id") != driver_id:
        raise ValueError(f"{path.name}: not a {MEASUREMENT_SCHEMA} record for {driver_id}")
    for fact in data.get("facts") or []:
        if not str(fact.get("source_url") or "").startswith(("http://", "https://")) or not fact.get("text"):
            raise ValueError(f"{path.name}: every fact needs text and a source_url")
    limit = data.get("upper_crossover")
    if limit is not None:
        _number("upper_crossover.hz", limit.get("hz"), 200.0, 10000.0)
        if not str(limit.get("source_url") or "").startswith(("http://", "https://")) or not limit.get("reason"):
            raise ValueError(f"{path.name}: upper_crossover needs a reason and a source_url")
    x = data.get("excursion_10pct_mm")
    if x is not None:
        _number("excursion_10pct_mm.value", x.get("value"), 0.5, 60.0)
    return data


def with_measured_excursion(cone: ConeDriver, measured: Mapping[str, Any] | None) -> tuple[ConeDriver, dict]:
    """Use a measured 10%-distortion travel limit when it is LOWER than the published Xmax."""
    x = ((measured or {}).get("excursion_10pct_mm") or {}).get("value")
    used = cone.xmax_mm if x is None else min(float(x), cone.xmax_mm)
    info = {"published_mm": round(cone.xmax_mm, 2), "used_mm": round(used, 2),
            "basis": "measured 10% distortion limit" if used < cone.xmax_mm else "published Xmax"}
    return replace(cone, xmax_m=used * 1e-3), info
