"""Versioned section family v3: frozen v2 swept panels + junction + diagonal throat overlay.

New kind ``rolled_family_section_v3`` over :mod:`_crowe_section_v3`.  The
frozen v2 family (``rolled_family.py`` / ``_crowe_section_v2.py``) and every
saved v2 recipe are untouched.

Construction identity
----------------------
The base surface is the genuine v2 swept-panel mechanism: the top wall is the
real intersection ``z = sqrt((z_v + P)**2 - x**2) - P`` of independently swept
H and V surfaces, with the inferred crown and rounded junction.  The INPUT
meridians are sparse raster readings of the published ES-600 drawing
1148-01-001, not original CAD and not Crowe's proprietary ES equation.  This
is an "ES600-drawing section reconstruction with a genuine swept-panel
mechanism"; it is not a genuine Crowe ES450 reconstruction (the public ES450
page gives external geometry, a 39 mm TAD-specific throat and paid IGES/STL
halves, not the section law) and not Crowe's original ES equation.

v3 control
----------
``diagonal_expansion_mm`` (mm, ``0 <= A <= 0.15*height_mm``) adds
``A * bump(t) * sin(2*phi)**2`` to the inner-wall radius inside the
round-to-panel throat blend, where ``t`` is the v2 blend coordinate and
``bump`` is the C1 window peaking at 40 % of the blend.  It is exactly zero
at the source, at the end of the blend (crown and returned edges untouched)
and on the H/V axes.  It is an overlay on the v2 surface, not a new
panel-intersection law.  ``junction_power`` remains the v2 continuous
16-48 exponent and is the only other mechanism surfaced by the v3 configs.
At the directed depth-235 diag seed the 4 mm overlay has a converged local
transverse-area ripple of 1.3e-4 relative while the minimum wall radius stays
strictly monotone; the kernel guard allows 2e-4, far below the mesh's own
section error and below any acoustic significance.

Diagnosis (z = 15 mm, 417x203 seed)
----------------------------------
H 20.20, V 18.93, diagonal 26.46 mm.  ``junction_power`` 16/24/32/48 moves
the diagonal only 26.04/26.34/26.46/26.54 mm; crown 0/10/20/40 leaves it
unchanged; ``throat_blend_mm`` 10/15/20/30 gives 26.89/26.89/26.46/22.67 mm.
The diagonal is the swept-panel corner exposed through the throat blend, so
the one new control is placed on that window.  A changed panel-intersection
law is a new construction and is staged after a research packet.

Staged deliberately absent
---------------------------
ATH CORE is a published OS-SE per-azimuth recipe already implemented by the
native OSSE family; it is not bolted onto this section kernel.  The documented
BLD near-throat H restriction (``a0(psi) = 8 - 35*cos(psi)**4``; CAD H waist
``r/r0 = 0.378`` at ``z = 25.5 mm``, V open at 22.25 mm, total area/source
1.868, ``min A/A_hull = 0.876``) needs a BLD-inspired label and a total-area
guard in a later pass.  AudioHorn's public claim is only a "slight, smooth
constriction" with no plane, radius or area law; its H-specific attribution
is unverified.
"""
from __future__ import annotations

import copy
import hashlib
import math
from pathlib import Path

import numpy as np

from . import _crowe_section_v3 as kernel
from .registry import GeneratorError

KIND = "rolled_family_section_v3"
KINDS = (KIND,)
SCHEMA = "rolled-family-section-v3"
GRID_KEYS = frozenset({"n_phi", "n_s", "wall_thickness_mm"})
SPEC_KEYS = frozenset({"name", "rows", "n_phi", "n_s", "wall_thickness_mm", "span",
                       "knobs"})


def is_family_spec(spec):
    return (isinstance(spec, dict) and isinstance(spec.get("rows"), dict)
            and spec["rows"].get("type") in KINDS)


def implementation_digest():
    """Hash the v3 wrapper, v3 kernel, frozen v2 kernel and the reference YAML."""
    digest = hashlib.sha256()
    for path in (Path(__file__), Path(kernel.__file__),
                 Path(kernel._v2.__file__), kernel.REFERENCE):
        data = path.read_bytes().replace(b"\r\n", b"\n")
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()


def shape_keys(kind=None):
    if kind is not None and kind not in KINDS:
        raise GeneratorError(f"unknown rolled-section-v3 type: {kind!r}")
    return frozenset(kernel.SHAPE_KEYS)


def _driver(driver):
    if not isinstance(driver, dict):
        raise GeneratorError("rolled section family requires an explicit driver")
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
        raise GeneratorError("invalid rolled-section-v3 specification")
    rows = spec["rows"]
    if set(rows) - {"type", "mode", "schema", "implementation_sha256", "driver"}:
        raise GeneratorError("unknown rolled-section-v3 rows metadata")
    if spec.get("span", "quarter") != "quarter":
        raise GeneratorError("rolled section v3 requires quarter symmetry")
    if rows.get("mode", "smooth") != "smooth":
        raise GeneratorError("rolled section v3 has no relief mode; mode must be smooth")
    if require_digest or "implementation_sha256" in rows:
        if (rows.get("schema") != SCHEMA
                or rows.get("implementation_sha256") != implementation_digest()):
            raise GeneratorError("rolled-section-v3 schema or implementation differs from saved recipe")
        saved_driver = _driver(rows.get("driver"))
        if brief is not None and saved_driver != _driver(brief.get("driver")):
            raise GeneratorError("rolled-section-v3 driver differs from saved recipe")
    base = shape_keys(KIND) - GRID_KEYS
    expected = {"g_" + key for key in base}
    if not isinstance(knobs, dict) or set(knobs) != expected:
        raise GeneratorError(f"rolled-section-v3 knob mismatch: expected {sorted(expected)}")
    try:
        shape = {key: knobs["g_" + key] for key in base}
        shape.update({key: spec[key] for key in GRID_KEYS})
        if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x)
               for x in shape.values()):
            raise ValueError("all shape values must be finite numbers")
        kernel.validate_shape(shape)
    except (KeyError, TypeError, ValueError) as exc:
        raise GeneratorError(f"rolled-section-v3 shape: {exc}") from exc
    return shape, kernel, shape


def _source_check(parent, driver):
    if abs(driver["exit_angle_deg"]) < 1e-12:
        raise GeneratorError("source tangent needs a nonzero driver exit angle")
    epsilon = 1e-7
    source = kernel.surface_at(parent, driver, [0., epsilon],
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
        raise GeneratorError("rolled section v3 explicit body cannot be combined with a mounting enclosure")
    _source_check(parent, driver)
    inner, meta = kernel_mod.make_grid(parent, {"driver": driver})
    inner = np.asarray(inner, dtype=float).copy()
    outer = kernel_mod.outer_points(inner, parent)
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
    meta.update(construction_label=kernel_mod.SCHEMA,
                shape=dict(shape), mouth_w_mm=float(extents[0]),
                mouth_h_mm=float(extents[1]), x_span_mm=float(extents[2]),
                source_auto_angle_deg=driver["exit_angle_deg"], driver=driver,
                implementation_sha256=implementation_digest(),
                stations=np.asarray(meta["stations"], dtype=float).tolist(),
                diagonal_expansion_mm=float(shape["diagonal_expansion_mm"]),
                junction_power=float(shape["junction_power"]),
                crown_mm=float(shape["crown_mm"]),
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
    """Reject dormant/clipped dimensions and non-landscape or sub-driver boxes."""
    shape, _, _ = _shape(spec, seed, brief=brief)
    expected = {"g_" + key for key in shape_keys(KIND) - GRID_KEYS}
    if not isinstance(bounds, dict) or set(bounds) != expected:
        raise GeneratorError("every rolled-section-v3 knob needs an explicit matching bound")
    intervals = {}
    for key in expected:
        b, value = bounds[key], seed[key]
        if not b.lo <= value <= b.hi:
            raise GeneratorError(f"{key}: seed outside its declared bounds")
        if not b.search and not b.lo == b.hi == value:
            raise GeneratorError(f"{key}: fixed bound must equal its seed")
        if b.log:
            raise GeneratorError("rolled-section-v3 knobs use explicit linear physical bounds")
        intervals[key[2:]] = (b.lo, b.hi)
        for endpoint in (b.lo, b.hi):
            _shape(spec, {**seed, key: endpoint}, brief=brief)
    if intervals["width_mm"][0] <= intervals["height_mm"][1]:
        raise GeneratorError("width/height bounds permit a non-landscape shape")
    if intervals["height_mm"][0] <= 2*_driver(brief.get("driver"))["exit_radius_mm"]:
        raise GeneratorError("height bound intersects the driver exit")
    if intervals["diagonal_expansion_mm"][0] < 0:
        raise GeneratorError("diagonal_expansion_mm must be nonnegative")
