"""Keele/JBL Bi-Radial sweep construction, v1 (US4308932A).

This is a NEW construction, not a variant of ``typology: biradial``.  The
existing typology is a per-plane power-series *profile loft*; it has no
rotational sweep, no intersection/trim, no connector and no gap (see
``docs/knowledge/typologies/BIRADIAL_IDENTITY_2026-12-12.md`` and
``docs/handoffs/BIRADIAL_SENIOR_HANDOFF_2026-12-12/README.md`` 1.A/4).

The construction implemented here, all CPU geometry, mm and degrees:

* Pair A (swept): the V-plane power-series meridian ``y = a + b z + c z**n``
  (the exemplar law ``a=24.4``, ``b=tan(18 deg)``, ``n=4``, ``L=815.1``,
  ``rm=390``; ``c`` from the mouth, ``profiles.biradial_contour``) is swept
  about the vertical axis through ``z = -sweep_vertex_mm``::

      X = (z + P) sin(phi),  Y = y(z),  Z = (z + P) cos(phi) - P,   P = sweep_vertex_mm

  This is the elementary surface of revolution of the handoff.  The top and
  bottom walls are the two halves; the quarter model keeps ``phi`` in
  ``[0, phi_trim]``.

* Pair B (intersected): the H-plane power-series meridian is generated in its
  **own local frame**, whose origin is the gap (``a = gap_width/2``, local
  length ``L - gap_station``, mouth half-width ``mouth_w/2``).  That is the
  frame the patent's H pair actually lives in; the naive axial-frame H march
  at ``a = driver radius`` cannot close (``c < 0``) and is REFUSED by the same
  ``profiles.biradial_contour`` guard (``h_axial_meridian`` below).  The pair B
  vertical side wall is intersected with pair A station by station and the
  outer branch is trimmed; the two surfaces share the intersection curve
  exactly (``trim_residual_mm``).

* Connector: a round-to-slot patch from the driver exit circle (radius
  ``driver.exit_radius_mm``) at ``z = 0`` to the gap rectangle
  (``gap_width`` x ``2*y_v(gap_station)``) at ``z = gap_station``.  Its area is
  the patent's exponential progression, ``A(z) = A0 exp(m z)``; the module
  reports the ratio and the measured monotonicity.  It is not a wall pair and
  is not claimed as one.

* Gap: at ``z = gap_station`` the side walls are only ``gap_width`` apart while
  the swept walls are ``2*y_v(gap_station)`` apart.  The axial distance from
  the gap to the mouth is ``L - gap_station`` (299.1 mm at the exemplar).

* Mouth: the V meridian is extended constant beyond ``z = L`` (``np.interp``
  clamps), so the swept pair's mouth-plane edge is the straight line
  ``Y = mouth_h/2`` for ``X in [0, mouth_w/2]``.  Pair B's mouth edge is
  ``X = mouth_w/2`` for ``Y in [0, mouth_h/2]``.  They meet at the corner; the
  quarter mouth is an exact square.  The constant extension is a declared C0
  join at ``z = L`` (a flat mouth lip); it is never used as a physical surface
  elsewhere.

No acoustic claim is made anywhere in this module.  The patent's published
numbers are a geometric replay target, not a BEM validation.
"""
from __future__ import annotations

import hashlib
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from . import profiles
from .registry import GeneratorError

SCHEMA = "keele-sweep-v1"
ROWS_TYPE = "keele_sweep_v1"
#: Human-facing construction identity suggested by the identity register
#: (docs/knowledge/typologies/BIRADIAL_IDENTITY_2026-12-12.md).  The schema is
#: the versioned implementation; the alias is the construction.
CONSTRUCTION_ALIAS = "KEELE_SWEEP_GAP"

#: Physical shape keys.  ``throat_radius`` is NOT duplicated here: the driver
#: exit radius is the brief's ``driver.exit_radius_mm`` (the existing key).
SHAPE_KEYS = frozenset({
    "h_angle_deg",       # H-plane power-series throat included angle (deg)
    "v_angle_deg",       # V-plane power-series throat included angle (deg)
    "h_exp",             # H-plane flare exponent n (claim 14: 2..8)
    "v_exp",             # V-plane flare exponent n
    "L_mm",              # throat-to-mouth axial length (mm)
    "gap_station_mm",    # axial station of the gap / side-wall back end (mm)
    "gap_width_mm",      # gap slot width, X direction (mm)
    "mouth_w_mm",        # full inner mouth width (mm)
    "mouth_h_mm",        # full inner mouth height (mm)
    "sweep_vertex_mm",   # rotation centre distance behind the throat (mm), P
})
GRID_KEYS = frozenset({"n_phi", "n_s", "wall_thickness_mm"})

#: Exponent of the connector's corner-radius collapse.  This is a construction
#: constant (the corner must vanish at the gap), not a search knob.
_CONNECTOR_CORNER_POWER = 16
#: Declared C0 joins, used by the finite-Jacobian test and the handoff.
JOINS = ("side_wall_trim_curve", "connector_to_horn_at_gap", "mouth_lip_at_z_L")

_SHAPE_ORDER = tuple(sorted(SHAPE_KEYS))


# ------------------------------------------------------------------ reference
def default_shape() -> dict:
    """The patent's published exemplar (US4308932A), full 3-D construction."""
    return {
        "h_angle_deg": 80.0,
        "v_angle_deg": 36.0,
        "h_exp": 5.5,
        "v_exp": 4.0,
        "L_mm": 815.1,
        "gap_station_mm": 516.0,
        "gap_width_mm": 18.0,
        "mouth_w_mm": 780.0,
        "mouth_h_mm": 780.0,
        "sweep_vertex_mm": 125.0,
    }


def default_driver() -> dict:
    """Exemplar driver stub.

    The patent prints the throat diameter (48.8 mm) but no driver exit angle.
    The value here is the connector's initial meridian wall angle
    (``v_angle_deg/2``); it is a declared source-cap convention, NOT a claim
    about the original driver.
    """
    return {"exit_radius_mm": 24.4, "exit_angle_deg": 18.0}


# ------------------------------------------------------------------ validation
def _finite(value, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise GeneratorError(f"keele-sweep: {name} must be a finite number, got {value!r}")
    return float(value)


def driver_spec(driver) -> dict:
    if not isinstance(driver, dict):
        raise GeneratorError("keele-sweep: the brief must carry an explicit driver")
    try:
        out = {k: float(driver[k]) for k in ("exit_radius_mm", "exit_angle_deg")}
    except (KeyError, TypeError, ValueError) as exc:
        raise GeneratorError("keele-sweep: driver exit radius and exit angle are required") from exc
    if (not all(math.isfinite(v) for v in out.values()) or out["exit_radius_mm"] <= 0
            or not 0.0 < out["exit_angle_deg"] < 45.0):
        raise GeneratorError("keele-sweep: need a positive driver radius and exit angle in (0,45)")
    return out


def _checked(shape: dict, driver: dict) -> tuple[dict, dict]:
    """Number/range checks only; never builds a meridian (no recursion)."""
    if not isinstance(shape, dict):
        raise GeneratorError("keele-sweep: shape must be a mapping")
    unknown = sorted(set(shape) - SHAPE_KEYS)
    missing = sorted(SHAPE_KEYS - set(shape))
    if unknown or missing:
        raise GeneratorError(f"keele-sweep shape keys: missing={missing}, unknown={unknown}")
    out = {k: _finite(shape[k], k) for k in SHAPE_KEYS}
    drv = driver_spec(driver)
    if not 0.0 < out["gap_width_mm"] < out["mouth_w_mm"]:
        raise GeneratorError("keele-sweep: need 0 < gap_width_mm < mouth_w_mm")
    if not 0.0 < out["gap_station_mm"] < out["L_mm"]:
        raise GeneratorError("keele-sweep: need 0 < gap_station_mm < L_mm")
    if out["sweep_vertex_mm"] <= 0.0:
        raise GeneratorError("keele-sweep: sweep_vertex_mm must be positive (axis behind the throat)")
    if out["mouth_h_mm"] <= 2.0 * drv["exit_radius_mm"]:
        raise GeneratorError("keele-sweep: mouth_h_mm must exceed the driver exit diameter")
    if not 0.0 < out["v_angle_deg"] < 89.0 or not 0.0 < out["h_angle_deg"] < 89.0:
        raise GeneratorError("keele-sweep: throat included angles must be in (0,89) deg")
    lo, hi = profiles._BIRADIAL_N_RANGE
    if not (lo <= out["h_exp"] <= hi and lo <= out["v_exp"] <= hi):
        raise GeneratorError("keele-sweep: flare exponents must be in [2,8] (US4308932A claim 14)")
    return out, drv


def _key(shape: dict, driver: dict) -> tuple:
    s, d = _checked(shape, driver)
    return tuple(s[k] for k in _SHAPE_ORDER) + (d["exit_radius_mm"], d["exit_angle_deg"])


@lru_cache(maxsize=16)
def _context(key: tuple) -> profiles.Meridian:
    """Cached V-plane meridian for one validated shape/driver."""
    s = dict(zip(_SHAPE_ORDER, key[:len(_SHAPE_ORDER)]))
    driver = {"exit_radius_mm": key[-2], "exit_angle_deg": key[-1]}
    try:
        return profiles.biradial_contour(driver["exit_radius_mm"], s["mouth_h_mm"] / 2.0,
                                        s["L_mm"], s["v_angle_deg"] / 2.0, s["v_exp"])
    except (ValueError, GeneratorError) as exc:
        raise GeneratorError(f"keele-sweep: V-plane meridian refused: {exc}") from exc


def validate_shape(shape: dict, driver: dict) -> dict:
    """Full physical validation (including the meridian laws and the gap)."""
    s, drv = _checked(shape, driver)
    mv = _context(_key(s, drv))
    h_gap = float(np.interp(s["gap_station_mm"], mv.z_mm, mv.r_mm))
    # The gap is the side-wall back end: it must be a tall slot, not a slit in
    # the other direction (the patent's exemplar is ~416 x 18 mm).
    if not h_gap > 0.5 * s["gap_width_mm"]:
        raise GeneratorError("keele-sweep: the gap must be taller than it is wide")
    return s


# ------------------------------------------------------------------ meridians
def v_meridian(shape: dict, driver: dict) -> profiles.Meridian:
    """Pair A's swept generatrix: the published V-plane power series.

    ``a = driver radius``, ``rm = mouth_h/2``, ``L = L_mm``,
    ``a_deg = v_angle_deg/2``, ``n = v_exp``.  This is the exemplar law; its
    ``c``, ``y(516)`` and end wall angle are pinned by the reference test.
    """
    s, drv = _checked(shape, driver)
    return _context(_key(s, drv))


def h_meridian(shape: dict) -> profiles.Meridian:
    """Pair B's local-frame generatrix: H-plane power series from the gap.

    The local origin is the gap (``a = gap_width/2``), the local length is
    ``L - gap_station`` and the mouth half-width is ``mouth_w/2``.  This is the
    "correct local frame" the handoff requires; it is monotonic with ``c > 0``
    at the exemplar.
    """
    return _h_context(_h_context_key(shape))


def h_axial_meridian(shape: dict, driver: dict) -> profiles.Meridian:
    """The REFUSED variant: the H law in the axial frame (``a = driver radius``).

    Kept as an explicit diagnostic.  At the patent exemplar this is exactly the
    documented ``c < 0`` / inward-turning case; ``profiles.biradial_contour``
    refuses it.  Do not "fix" it by removing the ``c >= 0`` guard: the H pair
    lives in the swept/local frame (``h_meridian``).
    """
    s, drv = _checked(shape, driver)
    return profiles.biradial_contour(drv["exit_radius_mm"], s["mouth_w_mm"] / 2.0,
                                     s["L_mm"], s["h_angle_deg"] / 2.0, s["h_exp"])


def _h_context_key(shape: dict) -> tuple:
    """The H local meridian depends on shape only; key it explicitly."""
    if not isinstance(shape, dict):
        raise GeneratorError("keele-sweep: shape must be a mapping")
    missing = sorted(SHAPE_KEYS - set(shape))
    if missing:
        raise GeneratorError(f"keele-sweep: shape is missing {missing}")
    s = {k: _finite(shape[k], k) for k in SHAPE_KEYS}
    return tuple(s[k] for k in _SHAPE_ORDER)


@lru_cache(maxsize=16)
def _h_context(key: tuple) -> profiles.Meridian:
    s = dict(zip(_SHAPE_ORDER, key))
    local_l = s["L_mm"] - s["gap_station_mm"]
    if local_l <= 0.0:
        raise GeneratorError("keele-sweep: H-plane local length must be positive")
    try:
        return profiles.biradial_contour(s["gap_width_mm"] / 2.0, s["mouth_w_mm"] / 2.0,
                                         local_l, s["h_angle_deg"] / 2.0, s["h_exp"])
    except (ValueError, GeneratorError) as exc:
        raise GeneratorError(
            "keele-sweep: H-plane LOCAL-frame meridian refused: "
            f"{exc} (the axial-frame H variant is refused separately; do not "
            "drop the c>=0 guard)") from exc


def _interp(meridian: profiles.Meridian, z) -> np.ndarray:
    return np.interp(z, meridian.z_mm, meridian.r_mm)


# ------------------------------------------------------------------ sweep + trim
def sweep_point(shape: dict, driver: dict, z, phi):
    """The elementary surface of revolution (mm), vectorised over z, phi.

    ``X = (z+P) sin(phi)``, ``Y = y(z)``, ``Z = (z+P) cos(phi) - P`` with
    ``P = sweep_vertex_mm``.  ``Y`` is the V meridian, clamped constant beyond
    ``z = L`` (the declared mouth-lip extension).
    """
    s = validate_shape(shape, driver)
    mv = _context(_key(s, driver))
    z = np.asarray(z, float)
    phi = np.asarray(phi, float)
    radius = z + s["sweep_vertex_mm"]
    x = radius * np.sin(phi)
    zz = radius * np.cos(phi) - s["sweep_vertex_mm"]
    y = np.broadcast_to(_interp(mv, z), np.broadcast_shapes(x.shape, zz.shape))
    return np.stack((x, y, zz), axis=-1)


def top_height(shape: dict, driver: dict, Z, x):
    """Pair A's height at axial station ``Z`` and half-width ``x`` (mm).

    On a surface of revolution, the meridian coordinate of the point at
    ``(Z, x)`` is ``sqrt((Z+P)**2 + x**2) - P``; the height is the V meridian
    there.  For ``Z = L`` and any ``x > 0`` the argument exceeds ``L`` and the
    declared constant extension makes the mouth edge flat.
    """
    s = validate_shape(shape, driver)
    mv = _context(_key(s, driver))
    Z = np.asarray(Z, float)
    x = np.asarray(x, float)
    p = s["sweep_vertex_mm"]
    z_mer = np.sqrt((Z + p) ** 2 + x * x) - p
    return _interp(mv, z_mer)


def connector_section(shape: dict, driver: dict, Z):
    """Connector cross-section at ``Z`` (mm): rounded rectangle + area.

    ``half_height`` is the swept V meridian (so the connector top/bottom
    surfaces are the same family as pair A's centreline), ``corner_radius``
    collapses to zero at the gap, and ``half_width`` is solved so that the
    rounded-rectangle area is exactly the patent's exponential progression.
    """
    s = validate_shape(shape, driver)
    mv = _context(_key(s, driver))
    Z = np.asarray(Z, float)
    if np.any(Z < -1e-12) or np.any(Z > s["gap_station_mm"] + 1e-9):
        raise GeneratorError("keele-sweep: connector stations must lie in [0, gap_station]")
    r0 = driver_spec(driver)["exit_radius_mm"]
    zg = s["gap_station_mm"]
    h_g = float(_interp(mv, zg))
    a0 = math.pi * r0 * r0
    a_g = 4.0 * (s["gap_width_mm"] / 2.0) * h_g
    if not a_g > a0:
        raise GeneratorError("keele-sweep: gap area does not exceed the throat area")
    rate = math.log(a_g / a0) / zg
    h = _interp(mv, Z)
    q = r0 * np.clip(1.0 - Z / zg, 0.0, 1.0) ** _CONNECTOR_CORNER_POWER
    area = a0 * np.exp(rate * Z)
    with np.errstate(divide="ignore", invalid="ignore"):
        w = (area + (4.0 - math.pi) * q * q) / (4.0 * h)
    if np.any(~np.isfinite(w)) or np.any(w <= 0.0):
        raise GeneratorError("keele-sweep: connector half-width is not positive")
    if np.any(q > w * (1.0 + 1e-12)):
        raise GeneratorError("keele-sweep: connector corner radius exceeds the half-width")
    return {"half_width_mm": w, "half_height_mm": h, "corner_radius_mm": q,
            "area_mm2": area, "area_rate_per_mm": rate, "area_start_mm2": a0,
            "area_gap_mm2": a_g}


def connector_area(shape: dict, driver: dict, Z):
    """The connector's own area progression (mm^2); exponential and increasing."""
    return connector_section(shape, driver, Z)["area_mm2"]


def side_half_width(shape: dict, driver: dict, Z):
    """Pair B's plan half-width at axial station ``Z`` (mm).

    For ``Z >= gap_station`` this is the local-frame H meridian.  For
    ``Z < gap_station`` it is the connector's half-width (the connector is the
    round-to-slot patch, not a wall pair).
    """
    s = validate_shape(shape, driver)
    h = _h_context(_h_context_key(s))
    Z = np.asarray(Z, float)
    out = np.empty_like(Z, dtype=float)
    above = Z >= s["gap_station_mm"]
    if np.any(above):
        out[above] = _interp(h, Z[above] - s["gap_station_mm"])
    if np.any(~above):
        out[~above] = connector_section(s, driver, Z[~above])["half_width_mm"]
    return out


def intersect_phi(shape: dict, driver: dict, Z):
    """Numerical intersection of pair A with pair B's vertical wall at ``Z``.

    Solves ``(z(phi)+P) sin(phi) = x_side(Z)`` with
    ``z(phi) = (Z+P)/cos(phi) - P`` by Brent's method.  The root is bracketed
    by the gap-side wall (inside) and the mouth corner.
    """
    s = validate_shape(shape, driver)
    x_side = float(np.atleast_1d(side_half_width(s, driver, np.asarray([Z], float)))[0])
    p = s["sweep_vertex_mm"]
    radius = float(Z) + p
    if radius <= 0.0 or x_side <= 0.0:
        raise GeneratorError("keele-sweep: intersection needs positive sweep radius and width")
    hi = min(math.atan(x_side / radius) * (1.0 + 1e-12) + 1e-15, math.radians(89.999))

    def residual(phi):
        z = radius / math.cos(phi) - p
        return (z + p) * math.sin(phi) - x_side

    if residual(0.0) > 0.0 or residual(hi) < 0.0:
        raise GeneratorError("keele-sweep: intersection is not bracketed")
    return brentq(residual, 0.0, hi, xtol=1e-14, rtol=1e-14, maxiter=200)


def trim_residual(shape: dict, driver: dict, stations) -> dict:
    """Max residuals of the pair A / pair B intersection and the shared height."""
    s = validate_shape(shape, driver)
    mv = _context(_key(s, driver))
    xs_bad = 0.0
    ys_bad = 0.0
    z_bad = 0.0
    for z in np.asarray(stations, float):
        phi = intersect_phi(s, driver, z)
        p = s["sweep_vertex_mm"]
        radius = z + p
        z_mer = radius / math.cos(phi) - p
        x_swept = radius * math.tan(phi)
        x_side = float(np.atleast_1d(side_half_width(s, driver, np.asarray([z], float)))[0])
        y_swept = float(_interp(mv, z_mer))
        y_wall = float(top_height(s, driver, z, x_side))
        xs_bad = max(xs_bad, abs(x_swept - x_side))
        ys_bad = max(ys_bad, abs(y_swept - y_wall))
        z_bad = max(z_bad, abs((z_mer + p) * math.cos(phi) - p - z))
    return {"trim_x_residual_mm": xs_bad, "trim_y_residual_mm": ys_bad,
            "trim_z_residual_mm": z_bad}


# ------------------------------------------------------------------ grid rows
def _resample(poly: np.ndarray, n: int) -> np.ndarray:
    """Resample a dense polyline to ``n`` points by arc length (endpoints kept)."""
    poly = np.asarray(poly, float)
    if len(poly) == 1:
        return np.repeat(poly, int(n), axis=0)
    seg = np.linalg.norm(np.diff(poly, axis=0), axis=1)
    cum = np.r_[0.0, np.cumsum(seg)]
    if cum[-1] <= 0.0:
        return np.repeat(poly[:1], int(n), axis=0)
    target = np.linspace(0.0, cum[-1], int(n))
    return np.column_stack([np.interp(target, cum, poly[:, k]) for k in range(3)])


def _connector_perimeter(shape, driver, Z, n_phi, i_corner):
    sec = connector_section(shape, driver, np.asarray([Z], float))
    w = float(sec["half_width_mm"][0])
    h = float(sec["half_height_mm"][0])
    q = float(sec["corner_radius_mm"][0])
    # Top piece: flat top + first half of the quarter arc, ending at the arc
    # midpoint (the fixed corner index).  At z=0 (a circle) w=h=q, the flat
    # length is zero and the top piece is a 45 deg arc.
    top = []
    if w - q > 1e-12:
        top.append(np.column_stack((np.linspace(0.0, w - q, 33),
                                    np.full(33, h), np.full(33, Z))))
    cx, cy = w - q, h - q
    ang = np.linspace(0.5 * math.pi, 0.25 * math.pi, 33)
    arc_top = np.column_stack((cx + q * np.cos(ang), cy + q * np.sin(ang), np.full(33, Z)))
    top.append(arc_top if not top else arc_top[1:])
    top = np.concatenate(top)
    # Side piece: second half of the arc + the vertical side.
    ang = np.linspace(0.25 * math.pi, 0.0, 33)
    side = [np.column_stack((cx + q * np.cos(ang), cy + q * np.sin(ang), np.full(33, Z)))]
    if h - q > 1e-12:
        side.append(np.column_stack((np.full(33, w),
                                     np.linspace(h - q, 0.0, 33), np.full(33, Z)))[1:])
    side = np.concatenate(side)
    n_top = i_corner
    n_side = n_phi - 1 - i_corner
    pt = _resample(top, n_top + 1)
    ps = _resample(side, n_side + 1)
    pt[-1] = ps[0]
    return np.concatenate((pt, ps[1:]), axis=0)


def _horn_perimeter(shape, driver, Z, n_phi, i_corner):
    w = float(np.atleast_1d(side_half_width(shape, driver, np.asarray([Z], float)))[0])
    hc = float(np.atleast_1d(top_height(shape, driver, np.asarray([Z], float),
                                        np.asarray([w], float)))[0])
    xs = np.linspace(0.0, w, 257)
    ys = np.atleast_1d(top_height(shape, driver, np.asarray([Z], float), xs))
    top = _resample(np.column_stack((xs, ys, np.full(257, Z))), i_corner + 1)
    side_dense = np.column_stack((np.full(129, w), np.linspace(hc, 0.0, 129),
                                  np.full(129, Z)))
    side = _resample(side_dense, n_phi - i_corner)
    top[-1] = side[0]
    return np.concatenate((top, side[1:]), axis=0)


def quarter_perimeter(shape: dict, driver: dict, Z: float, n_phi: int):
    """One quarter cross-section from the top centre to the side centre.

    Returns ``(points (n_phi,3) mm, i_corner)``.  ``i_corner`` is the fixed row
    index of the top/side join: the arc midpoint of the connector's rounded
    corner, which collapses to the sharp corner at the gap and stays the sharp
    pair A / pair B intersection on the horn.
    """
    s = validate_shape(shape, driver)
    n_phi = int(n_phi)
    if n_phi < 9:
        raise GeneratorError("keele-sweep: n_phi must be >= 9")
    i_corner = (n_phi - 1) // 2
    if Z < s["gap_station_mm"] - 1e-12:
        pts = _connector_perimeter(s, driver, float(Z), n_phi, i_corner)
    else:
        pts = _horn_perimeter(s, driver, float(Z), n_phi, i_corner)
    if not np.isfinite(pts).all():
        raise GeneratorError("keele-sweep: nonfinite cross-section")
    # The mesher's open quarter grid convention is row 0 on y=0 (the H plane,
    # +x side centre) and the last row on x=0 (the V plane, +y top centre).
    # Build top->side internally, then reverse.
    return pts[::-1].copy(), n_phi - 1 - i_corner


def _outer_points(inner: np.ndarray, t: float, i_corner: int,
                  sharp_corner: np.ndarray) -> np.ndarray:
    """Mitered outward offset of the quarter grid by the wall thickness.

    Smooth points offset along the local 3-D normal.  At the sharp pair A /
    pair B trim corner the offset is the intersection of the two wall offsets,
    ``m = (n1+n2)/(1+n1.n2)``, so the perpendicular thickness to EACH wall is
    exactly ``t`` (the Euclidean corner distance is ``t/cos(delta/2)``).
    """
    inner = np.asarray(inner, float)
    n_phi, n_s1, _ = inner.shape
    t_row = np.gradient(inner, axis=0)
    t_st = np.gradient(inner, axis=1)
    normal = np.cross(t_row, t_st)
    norm = np.linalg.norm(normal, axis=-1)
    if np.any(norm <= 1e-12):
        raise GeneratorError("keele-sweep: degenerate inner grid normal")
    normal = normal / norm[..., None]
    radial = inner.copy()
    radial[..., 2] = 0.0
    flip = np.einsum("ijk,ijk->ij", normal, radial) < 0.0
    normal[flip] *= -1.0
    outer = inner + t * normal
    # Sharp top/side corner: use the wall's own one-sided normal on the two
    # samples next to the corner (the central difference there would blend the
    # two walls), and the exact miter AT the corner.
    for j in range(n_s1):
        if not sharp_corner[j]:
            continue
        ts = t_st[i_corner, j]
        before = inner[i_corner, j] - inner[i_corner - 1, j]
        after = inner[i_corner + 1, j] - inner[i_corner, j]
        n1 = np.cross(before, ts)
        n2 = np.cross(after, ts)
        if np.linalg.norm(n1) <= 1e-12 or np.linalg.norm(n2) <= 1e-12:
            continue
        n1 = n1 / np.linalg.norm(n1)
        n2 = n2 / np.linalg.norm(n2)
        if np.dot(n1, radial[i_corner, j]) < 0.0:
            n1 = -n1
        if np.dot(n2, radial[i_corner, j]) < 0.0:
            n2 = -n2
        # Adjacent samples use the corresponding wall normal (exact thickness).
        outer[i_corner - 1, j] = inner[i_corner - 1, j] + t * n1
        outer[i_corner + 1, j] = inner[i_corner + 1, j] + t * n2
        denom = 1.0 + float(np.dot(n1, n2))
        if denom <= 1e-6:
            continue
        outer[i_corner, j] = inner[i_corner, j] + t * (n1 + n2) / denom
    # Symmetry planes must stay exact (row 0 y=0, last row x=0).
    outer[0, :, 1] = 0.0
    outer[-1, :, 0] = 0.0
    return outer


def station_list(shape: dict, n_s: int) -> np.ndarray:
    """Axial stations in [0, L], with the gap station included exactly."""
    s = {k: _finite(shape[k], k) for k in SHAPE_KEYS}
    n_s = int(n_s)
    if n_s < 8:
        raise GeneratorError("keele-sweep: n_s must be >= 8")
    zg = s["gap_station_mm"]
    n1 = min(max(1, int(round(n_s * zg / s["L_mm"]))), n_s - 1)
    z = np.concatenate((np.linspace(0.0, zg, n1 + 1),
                        np.linspace(zg, s["L_mm"], n_s - n1 + 1)[1:]))
    z[n1] = zg
    return z


def build_grid(shape: dict, driver: dict, n_phi: int, n_s: int, wall_thickness_mm: float):
    """Materialize the exact inner and mitered outer quarter grids (mm)."""
    s = validate_shape(shape, driver)
    t = _finite(wall_thickness_mm, "wall_thickness_mm")
    if t <= 0.0:
        raise GeneratorError("keele-sweep: wall_thickness_mm must be positive")
    n_phi = int(n_phi)
    z = station_list(s, n_s)
    inner = np.empty((n_phi, len(z), 3), dtype=float)
    sharp = z >= s["gap_station_mm"] - 1e-12
    i_corner = (n_phi - 1) // 2
    for j, Z in enumerate(z):
        pts, i_corner = quarter_perimeter(s, driver, float(Z), n_phi)
        inner[:, j, :] = pts
    outer = _outer_points(inner, t, i_corner, sharp)
    # Self-approach (dossier 2.4 P4): the threshold lives in grid.py.
    from . import grid as grid_mod
    min_gap = grid_mod.check_self_approach(inner, outer, t)
    mv = _context(_key(s, driver))
    h_gap = float(_interp(mv, s["gap_station_mm"]))
    zc = np.linspace(0.0, s["gap_station_mm"], 257)
    sec = connector_section(s, driver, zc)
    widths = sec["half_width_mm"]
    areas = sec["area_mm2"]
    hm = _h_context(_h_context_key(s))
    # Mouth congruence: pair A's mouth edge is Y = H/2 for X in [0,W/2] and
    # pair B's is X = W/2 for Y in [0,H/2]; they meet at the corner.  Measure
    # the residual on the last station row (side centre -> corner -> top centre
    # after the mesher-order reversal).
    row = inner[:, -1, :]
    top_edge = row[i_corner:]
    side_edge = row[:i_corner + 1]
    mouth_res = max(float(np.max(np.abs(top_edge[:, 1] - s["mouth_h_mm"] / 2.0))),
                    float(np.max(np.abs(side_edge[:, 0] - s["mouth_w_mm"] / 2.0))),
                    abs(float(row[i_corner, 0]) - s["mouth_w_mm"] / 2.0),
                    abs(float(row[i_corner, 1]) - s["mouth_h_mm"] / 2.0))
    horn_stations = z[z >= s["gap_station_mm"] - 1e-12]
    trim = trim_residual(s, driver, horn_stations)
    horn_sec = connector_section(s, driver, np.asarray([s["gap_station_mm"]], float))
    horn_w = float(np.atleast_1d(side_half_width(s, driver,
                                                  np.asarray([s["gap_station_mm"]], float)))[0])
    horn_h = float(np.atleast_1d(top_height(s, driver,
                                            np.asarray([s["gap_station_mm"]], float),
                                            np.asarray([horn_w], float)))[0])
    horn_step = max(abs(float(horn_sec["half_height_mm"][0]) - horn_h),
                    abs(float(horn_sec["half_width_mm"][0]) - horn_w))
    meta = {
        "quarter": True,
        "row_span": "quarter",
        "symmetry_plane": "yz+xz",
        "construction_label": SCHEMA,
        "construction_alias": CONSTRUCTION_ALIAS,
        "shape": dict(s),
        "driver": driver_spec(driver),
        "sweep_axis": "vertical (y) axis through z = -sweep_vertex_mm",
        "sweep_vertex_mm": s["sweep_vertex_mm"],
        "stations_mm": z.tolist(),
        "source_auto_angle_deg": float(driver_spec(driver)["exit_angle_deg"]),
        "connector_throat_wall_deg": s["v_angle_deg"] / 2.0,
        "gap_station_mm": s["gap_station_mm"],
        "gap_width_mm": s["gap_width_mm"],
        "gap_height_mm": 2.0 * h_gap,
        "gap_to_mouth_mm": s["L_mm"] - s["gap_station_mm"],
        "mouth_w_mm": float(2.0 * inner[:, -1, 0].max()),
        "mouth_h_mm": float(2.0 * inner[:, -1, 1].max()),
        "mouth_plane_z_mm": s["L_mm"],
        "mouth_congruence_residual_mm": float(mouth_res),
        "trim_residual_mm": {k: float(v) for k, v in trim.items()},
        "h_local_profile": {
            "a_mm": s["gap_width_mm"] / 2.0,
            "local_length_mm": s["L_mm"] - s["gap_station_mm"],
            "c_mm_per_mm_n": float(hm.info["c_mm_per_mm_n"]),
            "end_wall_deg": float(hm.theta_deg[-1]),
        },
        "v_profile": {
            "a_mm": driver_spec(driver)["exit_radius_mm"],
            "c_mm_per_mm_n": float(mv.info["c_mm_per_mm_n"]),
            "end_wall_deg": float(mv.theta_deg[-1]),
        },
        "connector": {
            "area_law": "exponential",
            "area_start_mm2": float(areas[0]),
            "area_gap_mm2": float(areas[-1]),
            "area_ratio": float(areas[-1] / areas[0]),
            "area_monotonic": bool(np.all(np.diff(areas) > 0.0)),
            "min_half_width_mm": float(widths.min()),
            "min_half_width_station_mm": float(zc[int(np.argmin(widths))]),
            "corner_power": _CONNECTOR_CORNER_POWER,
            "connector_horn_step_mm": float(horn_step),
        },
        "source_radius_mm": driver_spec(driver)["exit_radius_mm"],
        "source_exit_angle_deg": driver_spec(driver)["exit_angle_deg"],
        "declared_joins": list(JOINS),
        "min_self_approach_mm": float(min_gap),
        "notes": [
            "new construction: swept pair A + intersected/trimmed pair B + "
            "round-to-slot connector + gap; NOT typology: biradial",
            "no acoustic claim; geometry only",
            "the V meridian is extended constant beyond z=L (declared flat mouth lip)",
        ],
    }
    return inner, outer, meta


# ------------------------------------------------------------------ identity
def implementation_digest() -> str:
    digest = hashlib.sha256()
    for path in (Path(__file__), Path(profiles.__file__)):
        data = path.read_bytes().replace(b"\r\n", b"\n")
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()
