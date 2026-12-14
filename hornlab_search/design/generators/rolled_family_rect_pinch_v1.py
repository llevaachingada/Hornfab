"""Versioned V5d true-waist pinch adapter over the rolled-rect v2 parent.

New kind ``rolled_family_rect_pinch_v1``.  It does NOT write a new pinch law: it reuses
the existing :class:`_directional_throat_v5d.TrueWaist` kernel (H meridian C2
descent/hold/recovery, V outward only, source/return frozen) exactly as
``directional_throat_v5gd_family`` does for generic rows-grid parents.  The parent here is
a registered :mod:`rolled_family_rect_v2` block carried under ``rows.parent_grid`` and
resolved through ``rolled_family_rect_v2.resolve_grid`` (inner, outer, meta).

Construction
------------
* Extract each parent meridian's forward ``(z, r)`` samples as
  ``directional_throat_v5gd_family._meridians`` does; the H row is ``phi = 0``.  Call
  ``TrueWaist(phi, info, knobs, source_end_mm)``.
* Apply only inside the forward core and at ``z >= source_end_mm``: the source station,
  the first two stations (below the 5-8 mm source end), and the rollback/return stations
  are bit-for-bit the parent.  The returned lip and the outer body are untouched.
* Rebuild the outer shell from the modified inner with ``grid.grid_outer_points``; then
  run the existing shell self-approach guard, finite/nondegenerate-sheet checks, the
  brief envelope, the v2 continuous source tangent check, and the V5 kernel's own
  reverse-V-flare guard (V outward only).
* Empty knobs return the parent inner AND outer grids bit-for-bit, with the parent's
  stations/turns.  A pure station control (a tiny searched ``g_dt5_waist_u`` box) is
  allowed, but the shipped pilots are seed-only.

Knobs
-----
The exact V5d key set is reused; no new keys:
``g_dt5_depth_frac``, ``g_dt5_waist_u``, ``g_dt5_onset_frac``, ``g_dt5_hold_u``,
``g_dt5_recovery_frac``, ``g_dt5_crest_radius_mm``, ``g_dt5_shoulder_deg``,
``g_dt5_diagonal_mm``, ``g_dt5_v_relief_mm``, ``g_dt5_crest_growth``.

Owner 2026-12-12 context (latest formula check): the target is the ATH/AudioHorn-style
gentle throat constriction / pinch / ridge, smooth and understated with a long C2
transition, NOT the JBL/Keele bi-radial gap slot and NOT a deep BLD-depth copy.  BLD's
measured H wall contracts from 12.70 at z=0 to 4.80 at 25.5 mm and then recovers
smoothly and convexly (5.10 at 30, 7.31 at 40, 11.98 at 50, 19.29 at 60); there is NO
straight hold after the pinch.  ATH CORE is an extended throat (s1=1.14, s2=0.025),
not a pinch; the only published "straight" feature is ATH ``Slot.Length`` /
``Throat.Ext.Length``, a prepended extension.  AudioHorn publishes prose only.  The
v5d ``hold_u`` is optional and short here; the "straight" look must come from the short
hold plus the wide C2 merge, not from a JBL gap.  Do NOT claim a loading win.  The
pilots are provisional and are refused automatically if the total area is not monotone
or the H recovery wall angle is not monotone (dimple/kink).
"""
from __future__ import annotations

import copy
import hashlib
import math
from pathlib import Path

import numpy as np

from . import _directional_throat_v5d as K
from . import _rolled_rect_v2 as V2
from . import rolled_family_rect_v2 as R
from .registry import GeneratorError

KIND = "rolled_family_rect_pinch_v1"
KINDS = (KIND,)
SCHEMA = "rolled-family-rect-pinch-v1"
KNOBS = K.KEYS
_ROW_KEYS = {"type", "parent_grid", "parent_knobs", "parent_id", "source_end_mm",
             "schema", "implementation_sha256"}


def is_family_spec(spec):
    return (isinstance(spec, dict) and isinstance(spec.get("rows"), dict)
            and spec["rows"].get("type") in KINDS)


def implementation_digest():
    from . import grid as G
    digest = hashlib.sha256(SCHEMA.encode())
    for path in (Path(__file__), Path(K.__file__), Path(R.__file__),
                 Path(V2.__file__), Path(G.__file__)):
        data = path.read_bytes().replace(b"\r\n", b"\n")
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()


def _rows(spec):
    if not is_family_spec(spec) or spec.get("span", "quarter") != "quarter":
        raise GeneratorError("pinch requires a quarter-symmetric recipe")
    rows = spec["rows"]
    if set(rows) - _ROW_KEYS or not isinstance(rows.get("parent_grid"), dict):
        raise GeneratorError("invalid pinch row recipe")
    if (rows["parent_grid"].get("rows") or {}).get("type") != R.KIND:
        raise GeneratorError("pinch parent must be a rolled_family_rect_v2 block")
    return rows


def _parent(block, brief):
    rows = _rows(block)
    try:
        pblock = R.design_params(copy.deepcopy(rows["parent_grid"]),
                                 copy.deepcopy(rows.get("parent_knobs") or {}), brief)["grid"]
        resolved = R.resolve_grid(pblock, brief)
    except GeneratorError:
        raise
    inner = np.array(resolved["inner_points"], dtype=float, copy=True)
    outer = np.array(resolved["outer_points"], dtype=float, copy=True)
    meta = dict(resolved["meta"])
    if inner.ndim != 3 or inner.shape[-1] != 3:
        raise GeneratorError("pinch parent did not resolve to a point grid")
    if not (np.allclose(inner[0, :, 1], 0.0, atol=1e-8)
            and np.allclose(inner[-1, :, 0], 0.0, atol=1e-8)):
        raise GeneratorError("pinch parent is not a quarter grid with row 0 on the H plane")
    return inner, outer, meta


def _meridians(inner):
    """Row azimuths and forward ``(z, r)`` samples, exactly as the V5gd adapter."""
    phi = np.empty(inner.shape[0])
    info, fwd_n = [], []
    for i in range(inner.shape[0]):
        x, y, z = inner[i, :, 0], inner[i, :, 1], inner[i, :, 2]
        r = np.hypot(x, y)
        j = int(np.argmax(r))
        phi[i] = float(np.arctan2(y[j], x[j]))
        inc = np.concatenate([[True], np.diff(z) > 1e-9])
        n = int(np.argmin(inc)) if not inc.all() else z.size
        fwd_n.append(n)
        info.append({"dense_forward": (z[:n].copy(), r[:n].copy())})
    phi[0] = 0.0
    phi[-1] = np.pi / 2
    if np.any(np.diff(phi) <= 0):
        raise GeneratorError("pinch parent meridian angles are not increasing")
    return phi, info, fwd_n


def modified_inner(inner0, knobs, source_end_mm):
    """Apply the reused V5d true-waist kernel; return (inner, descriptors).

    Raises ``ValueError`` on a nonpositive radius, a reverse V-side flare, a changed
    source station, or a changed rollback/return station.  The caller wraps these as
    ``GeneratorError``.
    """
    phi, info, fwd_n = _meridians(inner0)
    src = float(source_end_mm)
    model = K.TrueWaist(phi, info, knobs, src)
    inner = inner0.copy()
    for i, p in enumerate(phi):
        n = fwd_n[i]
        row = inner[i, :n]
        rr = np.hypot(row[:, 0], row[:, 1])
        act = (row[:, 2] >= src) & (row[:, 2] <= model.core_end)
        nr = rr.copy()
        nr[act] = model.modify(row[act, 2], rr[act], p)
        if not np.isfinite(nr).all() or np.min(nr) <= 0:
            raise ValueError("nonpositive forward radius")
        if (p >= np.pi / 4
                and np.min(np.diff(nr)) < np.min(np.minimum(np.diff(rr), 0.0)) - 1e-8):
            raise ValueError("reverse V-side flare")
        scale = np.where(rr > 0, nr / np.where(rr > 0, rr, 1.0), 1.0)
        row[:, :2] *= scale[:, None]
    if not np.array_equal(inner[:, :2], inner0[:, :2]):
        raise ValueError("source matching region changed")
    for i, n in enumerate(fwd_n):
        if not np.array_equal(inner[i, n:], inner0[i, n:]):
            raise ValueError("frozen rollback/return changed")
    return inner, model.descriptors()


def _source_check(meta, driver):
    """Re-run the v2 continuous source tangent law on the parent shape."""
    shape = {key: meta["shape"][key] for key in V2.SHAPE_KEYS}
    epsilon = 1e-7
    source = V2.surface_turn(shape, driver, [0.0, epsilon],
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


def _forward_end(inner):
    """First z station where a row stops advancing, i.e. the shortest forward end."""
    ends = []
    for row in inner:
        z = row[:, 2]
        inc = np.concatenate([[True], np.diff(z) > 1e-9])
        n = int(np.argmin(inc)) if not inc.all() else z.size
        ends.append(float(z[n-1]))
    return float(min(ends))


def area_at_z(inner, z):
    """Full-section air area (mm^2) at one axial station from the quarter grid.

    Each row is interpolated on its forward branch; the quarter sector polygon (origin
    plus the sampled wall) is mirrored four times.  This is the same section definition
    used by ``tools/geometry/throat_sections.py``; at z = 0 it returns the source polygon
    area, which is the area-reference used by the monotone guard.
    """
    z = float(z)
    rq = np.empty(inner.shape[0])
    for i, row in enumerate(inner):
        zr = row[:, 2]
        rr = np.hypot(row[:, 0], row[:, 1])
        if z <= zr[0]:
            rq[i] = rr[0]
            continue
        j = int(np.argmax(zr >= z)) if np.any(zr >= z) else zr.size-1
        if j == 0:
            rq[i] = rr[0]
        else:
            t = (z-zr[j-1])/(zr[j]-zr[j-1])
            rq[i] = rr[j-1] + t*(rr[j]-rr[j-1])
    phi = np.arctan2(inner[:, 0, 1], inner[:, 0, 0])
    x, y = rq*np.cos(phi), rq*np.sin(phi)
    xx, yy = np.r_[0.0, x], np.r_[0.0, y]
    quarter = 0.5*abs(np.sum(xx*np.roll(yy, -1)-yy*np.roll(xx, -1)))
    return float(4.0*quarter)


def area_profile(inner, z_end, n=129):
    """Uniform source-to-forward-end area profile (z mm, area mm^2)."""
    zs = np.linspace(0.0, float(z_end), int(n))
    return zs, np.array([area_at_z(inner, z) for z in zs])


def check_total_area(inner, z_end, *, tol_rel=1e-6):
    """Owner 2026-12-12: total area/source >= 1 and monotone along the forward core.

    ``A0`` is the SAME polygon section at z = 0 (a discretisation-consistent source
    reference, so the source is exactly 1.0).  Report A/A0 against pi*r0^2 separately.
    """
    zs, area = area_profile(inner, z_end)
    a0 = float(area[0])
    tol = float(tol_rel)*a0
    if np.min(area) < a0 - tol:
        i = int(np.argmin(area))
        raise GeneratorError(
            f"total section area falls below the source area at z={zs[i]:.2f} mm "
            f"({np.min(area)/a0:.6f} A0)")
    drops = np.diff(area)
    if np.any(drops < -tol):
        i = int(np.argmin(drops))
        raise GeneratorError(
            f"total section area is not monotone along the forward core near "
            f"z={zs[i+1]:.2f} mm (drop {drops[i]:.3f} mm^2)")
    return float(np.min(area)/a0), True, float(zs[-1])


def h_wall_angle(inner):
    """Forward H-meridian ``(z, r, angle_deg)``; the H row is ``phi = 0``."""
    row = inner[0]
    z, r = row[:, 2], row[:, 0]
    inc = np.concatenate([[True], np.diff(z) > 1e-9])
    n = int(np.argmin(inc)) if not inc.all() else z.size
    zf, rf = z[:n], r[:n]
    return zf, rf, np.degrees(np.arctan2(np.gradient(rf, zf), 1.0))


def check_h_wall_angle(inner, hold_end_mm, recovery_end_mm, *, tol_deg=1.0):
    """Refuse a recovery whose H wall angle is not monotone (dimple/step/kink).

    Sourced criterion: the measured ATH/BLD H wall angle rises monotonically through
    the smooth convex recovery (0 deg at the waist, +19.0 at 40 mm, +30.9 at 50,
    +36.2 at 60).  A local maximum followed by a drop is the small dimple/mountain the
    owner forbids.  The 1 deg tolerance is numerical, not a styling choice.
    """
    zf, _rf, angle = h_wall_angle(inner)
    mask = (zf >= float(hold_end_mm)-1e-9) & (zf <= float(recovery_end_mm)+1e-9)
    if np.count_nonzero(mask) < 3:
        raise GeneratorError("recovery has too few forward stations to check the H wall angle")
    rec = angle[mask]
    drops = np.diff(rec)
    if np.any(drops < -float(tol_deg)):
        i = int(np.argmin(drops))
        raise GeneratorError(
            "H wall angle is not monotone through the recovery near "
            f"z={zf[mask][i+1]:.2f} mm (drop {drops[i]:.2f} deg); dimple/kink arm refused")
    return float(np.min(rec)), float(np.max(rec))


def build(block, brief):
    from . import grid
    rows = _rows(block)
    knobs = block.get("knobs") or {}
    inner0, outer0, pmeta = _parent(block, brief)
    wall = float(block.get("wall_thickness_mm", 3.0))
    _source_check(pmeta, brief["driver"])
    angle_min = angle_max = None
    if not knobs:
        inner, outer = inner0, outer0
        descriptors = {"deformation": "none (parent control)"}
        gap = pmeta.get("min_self_approach_mm")
        if gap is None:
            gap = grid.check_self_approach(inner0, outer0, wall)
        src = rows.get("source_end_mm")
        area_min, area_mono, area_zend = check_total_area(inner, _forward_end(inner0))
    else:
        src = float(rows.get("source_end_mm", float(inner0[0, 1, 2])))
        try:
            inner, descriptors = modified_inner(inner0, knobs, src)
        except (ValueError, ArithmeticError) as exc:
            raise GeneratorError(str(exc)) from exc
        area_min, area_mono, area_zend = check_total_area(inner, _forward_end(inner0))
        angle_min, angle_max = check_h_wall_angle(
            inner, descriptors["hold_end_z_mm"], descriptors["recovery_end_z_mm"])
        try:
            # check=False only moves the refusal to the explicit guard below, which is
            # kept with the same 2t + 2 mm threshold and returns the measured gap.
            outer = grid.grid_outer_points(inner, wall, check=False)
            gap = grid.check_self_approach(inner, outer, wall)
        except (ValueError, ArithmeticError) as exc:
            raise GeneratorError(str(exc)) from exc
        for name, sheet in (("inner", inner), ("outer", outer)):
            if not np.isfinite(sheet).all():
                raise GeneratorError(f"nonfinite {name} surface")
            normal = np.cross(np.gradient(sheet, axis=0), np.gradient(sheet, axis=1))
            if np.min(np.linalg.norm(normal, axis=-1)) <= 1e-9:
                raise GeneratorError(f"degenerate {name} surface")
        both = np.concatenate((inner.reshape(-1, 3), outer.reshape(-1, 3)))
        extents = [2*np.max(abs(both[:, 0])), 2*np.max(abs(both[:, 1])),
                   np.ptp(both[:, 2])]
        for actual, key in zip(extents, ("max_mouth_w_mm", "max_mouth_h_mm",
                                         "max_depth_mm")):
            limit = (brief.get("envelope") or {}).get(key)
            if limit is not None and actual > float(limit):
                raise GeneratorError(f"invalid_envelope: {key} {actual:.3f} exceeds {limit}")
    both = np.concatenate((inner.reshape(-1, 3), outer.reshape(-1, 3)))
    extents = [2*np.max(abs(both[:, 0])), 2*np.max(abs(both[:, 1])), np.ptp(both[:, 2])]
    meta = dict(pmeta)
    meta.update(family="grid", rows_type=SCHEMA, schema=SCHEMA,
                construction_label=SCHEMA + ": ATH/AudioHorn-style gentle H pinch (BLD-inspired); not ATH CORE, not a JBL gap slot",
                implementation_sha256=implementation_digest(),
                parent_rows_type=pmeta.get("rows_type"),
                parent_construction=pmeta.get("construction_label"),
                parent_implementation_sha256=pmeta.get("implementation_sha256"),
                parent_id=rows.get("parent_id"), wall_thickness_mm=wall,
                mouth_w_mm=float(extents[0]), mouth_h_mm=float(extents[1]),
                x_span_mm=float(extents[2]),
                min_self_approach_mm=float(gap), source_end_mm=src,
                true_waist=descriptors,
                area_source_min=float(area_min), area_monotone_over_z=bool(area_mono),
                area_profile_z_end_mm=float(area_zend),
                h_wall_angle_recovery_min_deg=angle_min,
                h_wall_angle_recovery_max_deg=angle_max,
                notes=["LABELED experimental pinch pilot: reused V5d true-waist kernel over "
                       "the rolled-rect v2 parent; source/return frozen; no loading claim."])
    return inner, outer, meta


def validate_grid_params(block):
    rows = _rows(block)
    if rows.get("schema") != SCHEMA or rows.get("implementation_sha256") != implementation_digest():
        raise GeneratorError("pinch saved recipe implementation/schema mismatch")
    knobs = block.get("knobs")
    if knobs is None:
        knobs = {}
    if not isinstance(knobs, dict) or (knobs and set(knobs) != set(KNOBS)):
        raise GeneratorError("pinch requires the exact V5d knob set (or none for the parent control)")
    for key, value in knobs.items():
        if isinstance(value, bool) or not isinstance(value, (float, int)) or not np.isfinite(value):
            raise GeneratorError(f"pinch knob {key} must be a finite number")
    if rows["parent_grid"].get("span", "quarter") != "quarter":
        raise GeneratorError("pinch parent requires quarter symmetry")


def resolve_grid(block, brief):
    validate_grid_params(block)
    inner, outer, meta = build(block, brief)
    return {"inner_points": inner, "outer_points": outer, "meta": meta}


def design_params(spec, knobs, brief):
    rows = _rows(spec)
    block = {key: copy.deepcopy(value) for key, value in spec.items()
             if key not in ("rows", "knobs")}
    block["rows"] = {**copy.deepcopy(rows), "schema": SCHEMA,
                     "implementation_sha256": implementation_digest()}
    block["knobs"] = {key: float(value) for key, value in sorted(knobs.items())}
    resolve_grid(block, brief)
    return {"grid": block}


def validate_search_config(spec, seed, bounds, brief):
    if not is_family_spec(spec):
        raise GeneratorError("not a pinch specification")
    seed = {} if seed is None else dict(seed)
    bounds = {} if bounds is None else dict(bounds)
    if seed or bounds:
        if set(seed) != set(KNOBS) or set(bounds) != set(KNOBS):
            raise GeneratorError("pinch seed/bounds require the exact V5d knob set")
        for key, bound in bounds.items():
            value = float(seed[key])
            if not bound.lo <= value <= bound.hi:
                raise GeneratorError(f"{key}: seed outside its declared bounds")
            if not bound.search and not bound.lo == bound.hi == value:
                raise GeneratorError(f"{key}: fixed bound must equal its seed")
            if bound.log:
                raise GeneratorError("pinch knobs use explicit linear physical bounds")
    build({**spec, "knobs": seed}, brief)
