"""Versioned rolled-rect family v2: independent H/V terminal, depth and signed relief.

New kind ``rolled_family_rect_v2`` over the new kernel
:mod:`_rolled_rect_v2` (schema ``rolled-rect-experiment-v2``).  The frozen v1 family
(``rolled_family.py``) and its kernel are untouched; saved v1 recipes keep replaying.

Shape law (all mechanisms are independent in H and V)
-----------------------------------------------------
* Terminal returned-lip angles ``terminal_h_deg`` / ``terminal_v_deg`` (200-280 deg)
  with the smooth per-azimuth blend ``T(phi) = V + (H-V)*cos(phi)**2`` on the shared
  normalized stations (see the kernel docstring for the C2 window and the rim checks).
* Independent axial development ``depth_h_ratio`` and ``depth_v_ratio`` (both
  [0.5, 1.2], both C2 after the throat; ``depth_v_ratio = 1`` is v1-neutral).
* Live, signed, independent pucker ``pucker_h_mm`` / ``pucker_v_mm`` with
  ``pucker_start_deg``.  The v1 family adapter pinned these slots to zero; v2 exposes
  them as wall-centre curvature.  Pucker is an axial wall-centre mechanism: it is live
  in ``axial`` and ``hybrid``, pinned to zero in ``smooth`` and ``radial``.
* Signed radial relief ``inward_h_mm`` / ``inward_v_mm`` (mm).  Positive pulls the wall
  inward, negative pushes it outward; mixed signs are legal.  The v1 H/V blend and
  ``cos(2*psi)**2`` diagonal localization and the quintic relief window are unchanged.
  ``smooth`` is a genuine zero-relief control: every relief amplitude (signed radial,
  axial and pucker) is exactly zero there.
* The v1 axial relief ``axial_h_mm`` / ``axial_v_mm`` (|.| <= 10 % of depth) and the v1
  relief window (``.15 <= start < peak < end <= .96``) are kept.

Refusals (same spirit as v1, no tolerance loosened)
---------------------------------------------------
Non-finite or degenerate sheets, shell self-approach below ``2*wall + 2 mm``, the brief
envelope, relief onset inside the source matching region, relief nonzero at the
exterior-body attachment normal, radial relief reaching the horn centreline, a
constriction before the mouth roll, a mode amplitude that is inactive, a saved recipe
whose schema/implementation/driver differs, and the search-contract checks (explicit
linear bounds, seed in box, fixed bound equal to seed, endpoint re-validation, inactive
amplitudes pinned, ordered and non-dormant relief windows, no non-landscape box).

Staged deliberately absent
---------------------------
ATH CORE is a published OS-SE per-azimuth recipe
(``a(p) = 5 + 35*SF(4,12,15,16;1,0.618,p) - 15*cos(p)**10``,
``n(p) = 6 + 1.5*cos(p)**2``, ``s(p) = 0.6 + 0.23*cos(p)**2``, Morph.FixedPart 0,
Morph.Rate 3); the native OSSE family already implements it
(``design/families.py:99-131``).  It belongs to the native OSSE/R-OSSE route or a new
versioned kernel, not to a rolled relief relabel.  The shared ``throat_hv`` block is a
LABELED HYBRID, not CORE.

The documented BLD near-throat H restriction (ATH/Batik: ``a0(psi) = 8 - 35*cos(psi)**4``
in the H frame, CAD H waist ``r/r0 = 0.378`` at ``z = 25.5 mm``, V open at 22.25 mm,
total area/source 1.868, ``min A/A_hull = 0.876``;
``docs/evidence/throat_sculpting_2026-11-25/GEOMETRY_ATLAS.md:36-54``) needs a
BLD-inspired label and a total-area guard in a later pass.  AudioHorn's public claim is
only a "slight, smooth constriction"; its H-specific attribution is unverified.

**Throat pinch / loading constriction: separate versioned mode, pending white-paper
review; not a slower expansion and not late relief.**  The owner amendment 2026-12-12
asks for an AudioHorn/ATH "A-style" immediate post-driver pinch to raise loading.  The
v2 no-constriction guard is NOT relaxed for the signed-relief modes.  A pinch needs its
own kind/module and keys (for example a v3 kernel) so this module and its
implementation digest stay untouched; adding a mode inside v2 would orphan every saved
v2 recipe.

Lateral-wall frontal-plane tilt and upper/lower asymmetry need the research packet and
a half-symmetry model (``span: half``).  This is an ORIGINAL HornFab rect construction,
not Crowe ES (Crowe's ES450 public CAD does not publish the section law) and not ATH.
"""
from __future__ import annotations

import copy
import hashlib
import math
from pathlib import Path

import numpy as np

from . import _rolled_rect_v2 as kernel
from .registry import GeneratorError

KIND = "rolled_family_rect_v2"
KINDS = (KIND,)
MODES = ("smooth", "radial", "axial", "hybrid")
SCHEMA = "rolled-family-rect-v2"
RELIEF_KEYS = frozenset({"inward_h_mm", "inward_v_mm", "axial_h_mm", "axial_v_mm",
                         "relief_start_s", "relief_peak_s", "relief_end_s"})
GRID_KEYS = frozenset({"n_phi", "n_s", "wall_thickness_mm"})
SPEC_KEYS = frozenset({"name", "rows", "n_phi", "n_s", "wall_thickness_mm", "span",
                       "knobs"})


def is_family_spec(spec):
    return (isinstance(spec, dict) and isinstance(spec.get("rows"), dict)
            and spec["rows"].get("type") in KINDS)


def implementation_digest():
    """Hash the two v2 modules (CRLF-normalised, length-prefixed)."""
    digest = hashlib.sha256()
    for path in (Path(__file__), Path(kernel.__file__)):
        data = path.read_bytes().replace(b"\r\n", b"\n")
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()


def shape_keys(kind=None):
    if kind is not None and kind not in KINDS:
        raise GeneratorError(f"unknown rolled-rect-v2 type: {kind!r}")
    return frozenset(kernel.SHAPE_KEYS) | RELIEF_KEYS


def _driver(driver):
    if not isinstance(driver, dict):
        raise GeneratorError("rolled family requires an explicit driver")
    try:
        result = {k: float(driver[k]) for k in ("exit_radius_mm", "exit_angle_deg")}
    except (KeyError, TypeError, ValueError) as exc:
        raise GeneratorError("driver radius and exit angle are required") from exc
    if (not all(math.isfinite(x) for x in result.values()) or result["exit_radius_mm"] <= 0
            or not 0 < result["exit_angle_deg"] < 45):
        raise GeneratorError("need positive radius and exit angle in (0,45)")
    return result


def _shape(spec, knobs, *, require_digest=False, brief=None):
    if not is_family_spec(spec) or set(spec) - SPEC_KEYS:
        raise GeneratorError("invalid rolled-rect-v2 specification")
    rows = spec["rows"]
    if set(rows) - {"type", "mode", "schema", "implementation_sha256", "driver"}:
        raise GeneratorError("unknown rolled-rect-v2 rows metadata")
    if spec.get("span", "quarter") != "quarter":
        raise GeneratorError("rolled-rect-v2 requires quarter symmetry")
    mode = rows.get("mode")
    if mode not in MODES:
        raise GeneratorError(f"explicit relief mode required, one of {MODES}")
    if require_digest or "implementation_sha256" in rows:
        if rows.get("schema") != SCHEMA or rows.get("implementation_sha256") != implementation_digest():
            raise GeneratorError("rolled-rect-v2 schema or implementation differs from saved recipe")
        saved_driver = _driver(rows.get("driver"))
        if brief is not None and saved_driver != _driver(brief.get("driver")):
            raise GeneratorError("rolled-rect-v2 driver differs from saved recipe")
    base = shape_keys(KIND) - GRID_KEYS
    expected = {"g_" + key for key in base}
    if not isinstance(knobs, dict) or set(knobs) != expected:
        raise GeneratorError(f"rolled-rect-v2 knob mismatch: expected {sorted(expected)}")
    try:
        shape = {key: knobs["g_" + key] for key in base}
        shape.update({key: spec[key] for key in GRID_KEYS})
        if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x)
               for x in shape.values()):
            raise ValueError("all shape values must be finite numbers")
        parent = {key: shape[key] for key in kernel.SHAPE_KEYS}
        kernel.validate_shape(parent)
        start, peak, end = (shape[k] for k in ("relief_start_s", "relief_peak_s",
                                              "relief_end_s"))
        if not .15 <= start < peak < end <= .96:
            raise ValueError("need .15 <= relief start < peak < end <= .96")
        # v2 signed radial relief: positive inward, negative outward; each axis capped
        # independently.  Mixed signs are legal; the v1 nonnegative rule is v1's.
        for key in ("inward_h_mm", "inward_v_mm"):
            if abs(shape[key]) > .15*shape["height_mm"]:
                raise ValueError("radial relief exceeds 15 percent of height")
        for key in ("axial_h_mm", "axial_v_mm"):
            if abs(shape[key]) > .1*shape["depth_mm"]:
                raise ValueError("axial relief exceeds ten percent of depth")
        radial = shape["inward_h_mm"] != 0 or shape["inward_v_mm"] != 0
        axial = shape["axial_h_mm"] != 0 or shape["axial_v_mm"] != 0
        pucker = shape["pucker_h_mm"] != 0 or shape["pucker_v_mm"] != 0
        if mode == "smooth" and (radial or axial or pucker):
            raise ValueError("smooth is the zero-relief control: every amplitude must be zero")
        if mode == "radial" and (axial or pucker):
            raise ValueError("axial relief and pucker are inactive in mode radial")
        if mode == "axial" and radial:
            raise ValueError("signed radial relief is inactive in mode axial")
    except (KeyError, TypeError, ValueError) as exc:
        raise GeneratorError(f"rolled-rect-v2 shape: {exc}") from exc
    return shape, kernel, parent


def relief_window(shape, stations):
    s = np.asarray(stations, dtype=float)
    start, peak, end = (shape[k] for k in ("relief_start_s", "relief_peak_s",
                                          "relief_end_s"))
    return kernel.smoothstep((s-start)/(peak-start))*kernel.smoothstep((end-s)/(end-peak))


def _source_check(kernel_mod, parent, driver):
    # Check the actual continuous base, not just its driver metadata.  The pucker and
    # depth windows are identically zero throughout this source neighbourhood.
    epsilon = 1e-7
    source = kernel_mod.surface_turn(parent, driver, [0., epsilon],
                                     np.linspace(0, math.pi/2, 9))
    radii = np.hypot(source[..., 0], source[..., 1])
    if np.max(abs(radii[:, 0]-driver["exit_radius_mm"])) > 1e-8:
        raise GeneratorError("source contour does not match the round driver")
    dz = source[:, 1, 2]-source[:, 0, 2]
    if np.any(dz <= 0):
        raise GeneratorError("source section does not advance from its coupling plane")
    slope = (radii[:, 1]-radii[:, 0])/dz
    if np.max(abs(slope-math.tan(math.radians(driver["exit_angle_deg"])))) > 1e-6:
        raise GeneratorError("source tangent does not match the driver")


def resolve_grid(block, brief):
    """Materialize the exact acoustic inner AND exterior surfaces, CPU only."""
    from . import grid
    driver = _driver((brief or {}).get("driver"))
    shape, kernel_mod, parent = _shape(block, block.get("knobs"), require_digest=True,
                                       brief=brief)
    if brief.get("mounting"):
        raise GeneratorError("rolled-rect-v2 explicit body cannot be combined with a mounting enclosure")
    _source_check(kernel_mod, parent, driver)
    original, meta = kernel_mod.make_grid(parent, {"driver": driver})
    stations = np.asarray(meta["stations"], dtype=float)
    turns_deg = np.asarray(meta["turns_deg"], dtype=float)
    source_end = float(np.interp(parent["throat_turn_deg"], turns_deg, stations))
    if shape["relief_start_s"] <= source_end:
        raise GeneratorError("relief onset intersects the source matching region")
    w = relief_window(shape, stations)
    if np.any(w[-2:] != 0):
        raise GeneratorError("relief reaches the exterior-body attachment normal")
    inner = original.copy()
    h, v = original[0, :, 0], original[-1, :, 1]
    psi = np.arctan2(original[..., 1]/v, original[..., 0]/h)
    rho = np.hypot(original[..., 0], original[..., 1])
    inward = (shape["inward_h_mm"]*np.cos(psi)**2
              + shape["inward_v_mm"]*np.sin(psi)**2)
    inward = inward*np.cos(2*psi)**2*w
    if np.any(inward >= rho):
        raise GeneratorError("radial relief closes or crosses the horn centreline")
    if np.any(inward):
        factor = (rho-inward)/rho
        inner[..., 0] *= factor
        inner[..., 1] *= factor
    axial = (shape["axial_h_mm"]*np.cos(psi)**2
             + shape["axial_v_mm"]*np.sin(psi)**2)
    if np.any(axial):
        inner[..., 2] += axial*np.cos(4*psi)*w
    # A local constriction before the parent's forward roll is not a usable flare.
    radial = np.hypot(inner[..., 0], inner[..., 1])
    for row in range(len(inner)):
        forward = int(np.argmax(original[row, :, 2]))
        if np.any(np.diff(radial[row, :forward+1]) < -1e-6):
            raise GeneratorError("relief creates a constriction before the mouth roll")
    outer = grid.grid_outer_points(inner, shape["wall_thickness_mm"])
    for name, sheet in [("inner", inner), ("outer", outer)]:
        if not np.isfinite(sheet).all():
            raise GeneratorError(f"nonfinite {name} surface")
        normal = np.cross(np.gradient(sheet, axis=0), np.gradient(sheet, axis=1))
        if np.min(np.linalg.norm(normal, axis=-1)) <= 1e-9:
            raise GeneratorError(f"degenerate {name} surface")
    gap = grid.check_self_approach(inner, outer, shape["wall_thickness_mm"])
    both = np.concatenate((inner.reshape(-1, 3), outer.reshape(-1, 3)))
    extents = [2*np.max(abs(both[:, 0])), 2*np.max(abs(both[:, 1])), np.ptp(both[:, 2])]
    for actual, key in zip(extents, ("max_mouth_w_mm", "max_mouth_h_mm", "max_depth_mm")):
        limit = (brief.get("envelope") or {}).get(key)
        if limit is not None and actual > float(limit):
            raise GeneratorError(f"invalid_envelope: {key} {actual:.3f} exceeds {limit}")
    meta.update(construction_label=SCHEMA + ": original HornFab rect v2; not Crowe ES or ATH",
                shape=dict(shape), relief_mode=block["rows"]["mode"],
                mouth_w_mm=float(extents[0]), mouth_h_mm=float(extents[1]),
                x_span_mm=float(extents[2]),
                source_auto_angle_deg=driver["exit_angle_deg"], driver=driver,
                implementation_sha256=implementation_digest(),
                stations=stations.tolist(),
                relief={key: float(shape[key]) for key in sorted(RELIEF_KEYS)},
                terminal={"h_deg": float(shape["terminal_h_deg"]),
                          "v_deg": float(shape["terminal_v_deg"]),
                          "ref_deg": float(meta.get("terminal_ref_deg", 0.0))},
                min_self_approach_mm=float(gap))
    return {"inner_points": inner, "outer_points": outer, "meta": meta}


def design_params(spec, knobs, brief):
    _shape(spec, knobs, brief=brief)
    rows = {**copy.deepcopy(spec["rows"]), "schema": SCHEMA,
            "implementation_sha256": implementation_digest(),
            "driver": _driver(brief.get("driver"))}
    block = {"rows": rows, **{k: spec[k] for k in GRID_KEYS}, "knobs": dict(knobs),
             "span": "quarter"}
    resolve_grid(block, brief)
    return {"grid": block}


def validate_grid_params(block):
    _shape(block, block.get("knobs"), require_digest=True)


def validate_search_config(spec, seed, bounds, brief):
    """Reject dormant dimensions, clipping and independently overlapping windows."""
    shape, _, _ = _shape(spec, seed, brief=brief)
    expected = {"g_" + key for key in shape_keys(KIND) - GRID_KEYS}
    if not isinstance(bounds, dict) or set(bounds) != expected:
        raise GeneratorError("every rolled-rect-v2 knob needs an explicit matching bound")
    intervals = {}
    for key in expected:
        b, value = bounds[key], seed[key]
        if not b.lo <= value <= b.hi:
            raise GeneratorError(f"{key}: seed outside its declared bounds")
        if not b.search and not b.lo == b.hi == value:
            raise GeneratorError(f"{key}: fixed bound must equal its seed")
        if b.log:
            raise GeneratorError("rolled-rect-v2 knobs use explicit linear physical bounds")
        intervals[key[2:]] = (b.lo, b.hi)
        for endpoint in (b.lo, b.hi):
            _shape(spec, {**seed, key: endpoint}, brief=brief)
    mode = spec["rows"]["mode"]
    inactive = {"smooth": ("inward", "axial", "pucker"),
                "radial": ("axial", "pucker"),
                "axial": ("inward",)}.get(mode, ())
    for prefix in inactive:
        for axis in ("h", "v"):
            key = f"{prefix}_{axis}_mm"
            if intervals[key] != (0., 0.):
                raise GeneratorError(f"{prefix} relief is inactive in mode {mode}")
    start, peak, end = (intervals[k] for k in ("relief_start_s", "relief_peak_s",
                                              "relief_end_s"))
    if not start[1] < peak[0] or not peak[1] < end[0]:
        raise GeneratorError("independent relief position bounds overlap")
    position_search = any(bounds["g_"+k].search for k in ("relief_start_s",
                                                         "relief_peak_s", "relief_end_s"))
    strength_live = any(interval != (0., 0.) for key, interval in intervals.items()
                        if key in ("inward_h_mm", "inward_v_mm", "axial_h_mm",
                                   "axial_v_mm", "pucker_h_mm", "pucker_v_mm"))
    if position_search and not strength_live:
        raise GeneratorError("relief position is dormant when all strengths are zero; pin position")
    pucker_live = any(intervals[k] != (0., 0.) for k in ("pucker_h_mm", "pucker_v_mm"))
    if bounds["g_pucker_start_deg"].search and not pucker_live:
        raise GeneratorError("pucker_start_deg is dormant when both pucker amplitudes are zero; pin it")
    if intervals["width_mm"][0] <= intervals["height_mm"][1]:
        raise GeneratorError("width/height bounds permit a non-landscape shape")
    if intervals["height_mm"][0] <= 2*_driver(brief.get("driver"))["exit_radius_mm"]:
        raise GeneratorError("height bound intersects the driver exit")
    if intervals["throat_turn_deg"][1] >= intervals["rect_turn_deg"][0]:
        raise GeneratorError("throat and rectangle transition bounds overlap")
