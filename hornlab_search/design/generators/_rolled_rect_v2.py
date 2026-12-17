"""Versioned v2 rolled-rectangle analytic kernel (new schema; v1 stays frozen).

The v1 module :mod:`_rolled_rect_v1` is frozen: saved recipes hash it and must keep
replaying byte-for-byte.  v2 copies the v1 mathematics instead of importing it and adds
three independent H/V mechanisms:

* ``terminal_h_deg`` / ``terminal_v_deg`` -- independent terminal (returned-lip) turn
  angles, 200 <= T <= 280 deg.  The per-azimuth return angle is the smooth blend
  ``T(phi) = terminal_v_deg + (terminal_h_deg - terminal_v_deg) * cos(phi)**2`` on the
  shared normalized station grid.  A C2 station window
  (``smoothstep(s)``) fades the per-azimuth difference in, so the throat stays round
  and C2: at station ``s`` the reference (diagonal) turn is ``turns[s]`` and the
  meridian turn is ``turns[s] + (T(phi) - T_ref) * smoothstep(s)`` with
  ``T_ref = (terminal_h_deg + terminal_v_deg) / 2`` (the diagonal value).  The rim is
  checked for single-valuedness: one point per physical azimuth, no duplicated 3D rim
  points, strict monotone azimuth, returned lip behind the forward maximum and inside
  the row's maximum radius, and no lip at or behind the source plane.  A meridian that
  returns onto a non-adjacent station of its own meridian (a real fold; z may turn
  forward again after the 270 deg minimum), or whose radius grows again after its
  maximum, is refused.

* ``depth_v_ratio`` -- independent V axial development next to the v1
  ``depth_h_ratio``.  Both enter through the same C2 post-throat window
  ``smoothstep(t / rect_turn_deg)``.  ``depth_v_ratio = 1`` is the v1-neutral value for
  the new term (the term is skipped entirely, so the arithmetic is the v1 arithmetic);
  ``depth_h_ratio`` keeps its v1 meaning, and both at 1.0 give the unsplit v1 base.

* ``pucker_h_mm`` / ``pucker_v_mm`` / ``pucker_start_deg`` stay live, signed and
  independent.  The v1 kernel applies them to the wall-centre z as
  ``(pucker_h*cos(psi)**2 + pucker_v*sin(psi)**2) * window * cos(4*psi)``; v2 copies
  that law unchanged.  The v1 family adapter neutralised these slots; v2 does not.

v1-neutral reproduction: ``terminal_h_deg == terminal_v_deg``, ``depth_v_ratio == 1``
and both pucker amplitudes zero reproduce the v1 smooth grid exactly (same station
turns, same arithmetic).  The public test pins the difference at <= 1e-12 mm.

Staged deliberately absent (do not fake these)
---------------------------------------------
* **ATH CORE** is a published OS-SE recipe, not a universal throat law:
  ``a(p) = 5 + 35*SF(4,12,15,16;1,0.618,p) - 15*cos(p)**10``,
  ``n(p) = 6 + 1.5*cos(p)**2``, ``s(p) = 0.6 + 0.23*cos(p)**2``,
  ``Morph.FixedPart = 0``, ``Morph.Rate = 3``.  The native OSSE family already implements
  the per-azimuth az-law (``design/families.py:99-131`` and the mesher conversion); the
  rolled kernel does not.  CORE needs the native OSSE/R-OSSE route or a new versioned
  kernel -- never a rolled-v2 pucker or relief relabel.  The existing ``throat_hv``
  rho/onset/ramp block is a LABELED HYBRID, not CORE.
* **BLD-style H restriction.**  AudioHorn's public claim is only "a slight, smooth
  constriction in the throat adapter"; the horizontal-specific attribution is
  unverified.  The documented genuine H-restriction is ATH/Batik BLD:
  ``a0(psi) = 8 - 35*cos(psi)**4`` in the H frame (the CAD is published rotated 90 deg,
  so the atlas writes ``8 - 35*sin(p)**4``), with measured CAD H waist ``r/r0 = 0.378``
  at ``z = 25.5 mm``, V open at ``22.25 mm``, total area/source ``1.868`` and
  ``min A/A_hull = 0.876`` (``docs/evidence/throat_sculpting_2026-11-25/
  GEOMETRY_ATLAS.md:36-54``).  If a later pass adds a restriction it must be labelled
  BLD-inspired, keep a total-area guard, and not be described as a slower expansion or
  as late body relief.
* **Throat pinch / loading constriction: separate versioned mode, pending white-paper
  review; not a slower expansion and not late relief.**  The owner amendment
  2026-12-12 asks for an AudioHorn/ATH "A-style" immediate post-driver pinch to raise
  loading.  The current v2 no-constriction guard is NOT relaxed for the signed-relief
  modes.  A pinch needs its own kind/module and keys (for example a v3 kernel) so this
  v2 module and its implementation digest stay untouched; adding a mode inside v2
  would orphan every saved v2 recipe.
* **Lateral-wall frontal-plane tilt and upper/lower asymmetry** need the research
  packet and a half-symmetry (``span: half``) sampling model; the quarter kernel cannot
  express them without breaking the two mirror planes.
* **Crowe ES / ES450 / AudioHorn section laws** are not this family.  Crowe's ES450
  public CAD does not publish the section law; the existing section family is an ES600
  drawing reconstruction.  This rect family is an ORIGINAL HornFab construction and
  keeps the "not Crowe ES or ATH" label.
"""
from __future__ import annotations

import math

import numpy as np

SCHEMA = "rolled-rect-experiment-v2"

#: v1 keys unchanged by v2 (``terminal_deg`` is the v1-compatible terminal alias).
_V1_KEYS = frozenset({
    "width_mm", "height_mm", "depth_mm", "depth_h_ratio", "decay", "rect_exponent",
    "rect_turn_deg", "throat_turn_deg", "terminal_deg", "pucker_h_mm",
    "pucker_v_mm", "pucker_start_deg", "wall_thickness_mm", "n_phi", "n_s",
})
#: Canonical v2 key set.  ``terminal_deg`` and an absent ``depth_v_ratio`` are accepted
#: as legacy aliases/defaults by :func:`canonical_shape`, never stored in this set.
SHAPE_KEYS = (_V1_KEYS - {"terminal_deg"}) | {
    "terminal_h_deg", "terminal_v_deg", "depth_v_ratio",
}
TERMINAL_RANGE = (200.0, 280.0)
DEPTH_RATIO_RANGE = (0.5, 1.2)


def smoothstep(x):
    """Clamped C2 window; does not introduce a tangent/curvature jump at its ends."""
    v = np.clip(np.asarray(x, dtype=float), 0.0, 1.0)
    return v ** 3 * (10.0 - 15.0 * v + 6.0 * v ** 2)


def spiral_reference(turn, decay):
    """Analytical integrals of exp(-b*t)*(cos(t),sin(t)), unit reference scale."""
    t = np.asarray(turn, dtype=float)
    b = float(decay)
    e = np.exp(-b * t)
    return ((e * (-b * np.cos(t) + np.sin(t)) + b) / (1.0 + b * b),
            (e * (-b * np.sin(t) - np.cos(t)) + 1.0) / (1.0 + b * b))


def canonical_shape(shape):
    """Expand the documented v1 aliases/defaults into the canonical v2 key set.

    ``terminal_deg`` (v1) means ``terminal_h_deg == terminal_v_deg == terminal_deg``;
    it cannot be combined with a *different* explicit H/V value.  An absent
    ``depth_v_ratio`` means the v1-neutral 1.0.  The input mapping is not mutated.
    """
    if not isinstance(shape, dict):
        raise ValueError("shape must be a mapping")
    out = dict(shape)
    if "terminal_deg" in out:
        legacy = out.pop("terminal_deg")
        for key in ("terminal_h_deg", "terminal_v_deg"):
            if key in out and out[key] != legacy:
                raise ValueError(
                    f"terminal_deg={legacy!r} conflicts with explicit {key}={out[key]!r}")
            out[key] = legacy
    out.setdefault("depth_v_ratio", 1.0)
    return out


def validate_shape(shape):
    """Validate the canonical v2 shape (v1 aliases allowed via :func:`canonical_shape`)."""
    shape = canonical_shape(shape)
    if set(shape) != SHAPE_KEYS:
        raise ValueError(f"shape keys: missing={sorted(SHAPE_KEYS-set(shape))}, "
                         f"unknown={sorted(set(shape)-SHAPE_KEYS)}")
    for key, value in shape.items():
        if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
            raise ValueError(f"{key} must be a finite number")
    for key in ("width_mm", "height_mm", "depth_mm", "decay", "wall_thickness_mm"):
        if shape[key] <= 0:
            raise ValueError(f"{key} must be positive")
    if shape["width_mm"] <= shape["height_mm"]:
        raise ValueError("this landscape family requires width > height")
    for key in ("depth_h_ratio", "depth_v_ratio"):
        lo, hi = DEPTH_RATIO_RANGE
        if not lo <= shape[key] <= hi:
            raise ValueError(f"{key} must be in [{lo:g},{hi:g}]")
    if not 2 <= shape["rect_exponent"] <= 16:
        raise ValueError("rect_exponent must be in [2,16]")
    if not 0 < shape["throat_turn_deg"] < shape["rect_turn_deg"] < 90:
        raise ValueError("need 0 < throat_turn_deg < rect_turn_deg < 90")
    lo, hi = TERMINAL_RANGE
    for key in ("terminal_h_deg", "terminal_v_deg"):
        if not lo <= shape[key] <= hi:
            raise ValueError(f"{key} must be in [{lo:g},{hi:g}]")
    if not shape["throat_turn_deg"] < shape["pucker_start_deg"] < 180:
        raise ValueError("pucker_start_deg must follow the throat blend and precede 180")
    if max(abs(shape["pucker_h_mm"]), abs(shape["pucker_v_mm"])) > 0.15*shape["depth_mm"]:
        raise ValueError("pucker exceeds 15 percent of depth")
    for key, minimum in (("n_phi", 25), ("n_s", 32)):
        if int(shape[key]) != shape[key] or shape[key] < minimum:
            raise ValueError(f"{key} must be an integer >= {minimum}")


def terminal_turn_deg(shape, phis):
    """Per-meridian terminal return angle: T(phi) = V + (H-V)*cos(phi)**2 (degrees)."""
    shape = canonical_shape(shape)
    validate_shape(shape)
    phi = np.asarray(phis, dtype=float)
    return (shape["terminal_v_deg"]
            + (shape["terminal_h_deg"] - shape["terminal_v_deg"])*np.cos(phi)**2)


def _driver_state(shape, driver):
    r0 = float(driver["exit_radius_mm"])
    a0 = math.radians(float(driver["exit_angle_deg"]))
    if r0 <= 0 or not 0 < a0 < math.pi/4:
        raise ValueError("need positive round throat radius and exit angle in (0,45) degrees")
    if shape["height_mm"]/2 <= r0:
        raise ValueError("mouth must exceed the driver exit")
    return r0, a0


def _surface(shape, driver, turn, phi):
    """Evaluate the continuous v2 surface at physical turn and azimuth (radians, mm).

    ``turn`` and ``phi`` broadcast to one array; ``phi`` must be a column vector when a
    quarter grid is built (the mirror-plane rows are zeroed on their own plane).
    """
    r0, a0 = _driver_state(shape, driver)
    t = np.asarray(turn, dtype=float)
    ph = np.asarray(phi, dtype=float)
    t, ph = np.broadcast_arrays(t, ph)
    zref, uref = spiral_reference(t, shape["decay"])
    z90, _ = spiral_reference(math.pi/2, shape["decay"])
    _, u180 = spiral_reference(math.pi, shape["decay"])
    z = shape["depth_mm"] * zref / z90
    f = uref/u180
    common = math.tan(a0)*z*(1-smoothstep(t/math.radians(shape["throat_turn_deg"])))
    h = r0 + f*(shape["width_mm"]/2-r0) + common
    v = r0 + f*(shape["height_mm"]/2-r0) + common
    p = 2+(shape["rect_exponent"]-2)*smoothstep(t/math.radians(shape["rect_turn_deg"]))
    rho = ((np.abs(np.cos(ph))/h)**p + (np.abs(np.sin(ph))/v)**p)**(-1/p)
    x, y = rho*np.cos(ph), rho*np.sin(ph)
    psi = np.arctan2(y/v, x/h)
    # Cos(4 psi) supplies four smooth wall-centre ridges, with separate H/V strength.
    amp = shape["pucker_h_mm"]*np.cos(psi)**2 + shape["pucker_v_mm"]*np.sin(psi)**2
    start = math.radians(shape["pucker_start_deg"])
    window = smoothstep((t-start)/(math.pi-start))
    # Independent H/V axial development: the broad upper/lower panels can reach
    # further forward than the narrow side panels. Keep the throat's first
    # derivative isotropic; each depth split opens through a C2 window.
    depth_blend = smoothstep(t/math.radians(shape["rect_turn_deg"]))
    zz = z*(1+(shape["depth_h_ratio"]-1)*np.cos(psi)**2*depth_blend)
    if shape["depth_v_ratio"] != 1.0:
        zz = zz + z*(shape["depth_v_ratio"]-1)*np.sin(psi)**2*depth_blend
    if shape["pucker_h_mm"] != 0 or shape["pucker_v_mm"] != 0:
        zz = zz + amp*window*np.cos(4*psi)
    points = np.stack((x, y, zz), axis=-1)
    points[np.isclose(ph[:, 0], 0, atol=1e-14), :, 1] = 0.0
    points[np.isclose(ph[:, 0], math.pi/2, atol=1e-14), :, 0] = 0.0
    return points


def surface_turn(shape, driver, turn, phis):
    """Evaluate the v2 surface on the physical-turn domain (v1-compatible orientation).

    Returns ``(n_phi, n_turn, 3)`` millimetres, exactly like ``_rolled_rect_v1.surface_at``.
    """
    shape = canonical_shape(shape)
    validate_shape(shape)
    return _surface(shape, driver, np.asarray(turn, dtype=float).reshape(1, -1),
                    np.asarray(phis, dtype=float).reshape(-1, 1))


def blend_turns(shape, turns, stations, phis):
    """Per-meridian turn from the reference (diagonal) turns and shared stations.

    ``turns`` are the physical reference turns ``(n_s,)`` (diagonal meridian, whose
    terminal is ``T_ref``); ``stations`` are the shared normalized station coordinates
    ``(n_s,)`` in ``[0, 1]``.  The C2 difference window is exactly zero at ``s = 0`` and
    exactly one at ``s = 1``, so every meridian reaches its commanded terminal and the
    throat region is unchanged to second order.
    """
    shape = canonical_shape(shape)
    validate_shape(shape)
    turns = np.asarray(turns, dtype=float).reshape(1, -1)
    stations = np.asarray(stations, dtype=float).reshape(1, -1)
    phi = np.asarray(phis, dtype=float).reshape(-1, 1)
    t_ref = math.radians(0.5*(shape["terminal_h_deg"] + shape["terminal_v_deg"]))
    t_phi = np.radians(terminal_turn_deg(shape, phi[:, 0])).reshape(-1, 1)
    return turns + (t_phi - t_ref)*smoothstep(stations)


def surface_at(shape, driver, turns, stations, phis):
    """Evaluate on the shared normalized stations; returns ``(n_phi, n_s, 3)`` mm.

    ``turns`` is the reference (diagonal) physical turn of each station; use the
    ``turns_deg``/``stations`` pair returned by :func:`make_grid`.
    """
    shape = canonical_shape(shape)
    validate_shape(shape)
    turns = np.asarray(turns, dtype=float).reshape(-1)
    stations = np.asarray(stations, dtype=float).reshape(-1)
    if turns.shape != stations.shape:
        raise ValueError("turns and stations must have the same length")
    if not np.all((stations >= 0.0) & (stations <= 1.0)):
        raise ValueError("stations must lie in [0,1]")
    t = blend_turns(shape, turns, stations, phis)
    return _surface(shape, driver, t, np.asarray(phis, dtype=float).reshape(-1, 1))


def validate_rim(points):
    """Refuse a rim that is not single-valued or a meridian that folds at the return.

    The quarter rim has one point per physical azimuth.  Checks: finite, positive
    radius, strict monotone azimuth, no duplicated 3D rim point, the returned lip stays
    behind the forward maximum and inside the row's maximum radius, the lip never
    reaches the source plane, and the terminal strip of every meridian is simple
    (radius non-increasing after its maximum; the meridian never returns onto a
    non-adjacent station of itself).  ``points`` is ``(n_phi, n_s + 1, 3)``.
    """
    pts = np.asarray(points, dtype=float)
    if pts.ndim != 3 or pts.shape[2] != 3 or pts.shape[1] < 2:
        raise ValueError("rim validation needs an (n_phi, n_s+1, 3) grid")
    if not np.isfinite(pts).all():
        raise ValueError("nonfinite geometry")
    rho = np.hypot(pts[..., 0], pts[..., 1])
    z = pts[..., 2]
    if np.any(rho <= 0.0):
        raise ValueError("rim reaches the horn centreline")
    rim = pts[:, -1, :]
    phi = np.arctan2(rim[:, 1], rim[:, 0])
    if not np.all(np.diff(phi) > 0.0):
        raise ValueError("rim is not single-valued in physical azimuth")
    delta = rim[:, None, :] - rim[None, :, :]
    gap = np.linalg.norm(delta, axis=-1)
    rows = np.arange(len(rim))
    far = np.abs(rows[:, None] - rows[None, :]) > 1
    if np.any(far) and float(np.min(gap[far])) <= 1e-6:
        raise ValueError("rim self-intersects: duplicated 3D rim point")
    if np.any(rim[:, 2] <= 0.0):
        raise ValueError("returned lip reaches or crosses the source plane")
    for row in range(pts.shape[0]):
        forward = int(np.argmax(z[row]))
        peak = int(np.argmax(rho[row]))
        if peak < pts.shape[1]-1 and np.any(np.diff(rho[row, peak:]) > 1e-9):
            raise ValueError("returned lip grows radially")
        if rim[row, 2] > z[row, forward] + 1e-9:
            raise ValueError("rim passes the forward maximum")
        if rho[row, -1]**2 > float(np.max(rho[row]))**2 + 1e-9:
            raise ValueError("rim exceeds the row's maximum radius")
        # The meridian may turn slightly forward again after the 270 deg z minimum, so
        # z itself need not be monotone; the actual fold test is that the curve never
        # returns onto a non-adjacent station of its own meridian.
        curve = np.stack((rho[row], z[row]), axis=-1)
        step = np.linalg.norm(curve[:, None, :] - curve[None, :, :], axis=-1)
        far_station = np.abs(np.arange(len(curve))[:, None]
                             - np.arange(len(curve))[None, :]) > 1
        if np.any(far_station) and float(np.min(step[far_station])) <= 1e-6:
            raise ValueError("meridian self-intersects in the terminal strip")


def make_grid(shape, brief):
    """Quarter model on shared normalized stations with denser throat sampling."""
    shape = canonical_shape(shape)
    validate_shape(shape)
    # Equal arc steps of the reference diagonal row, not uniform angle: resolves both
    # the throat and the tight return while every meridian shares the same stations.
    phis = np.linspace(0, math.pi/2, int(shape["n_phi"]))
    t_ref = math.radians(0.5*(shape["terminal_h_deg"] + shape["terminal_v_deg"]))
    dense_t = np.linspace(0, t_ref, 4097)
    # The shared station arc is defined by the smooth reference surface (depth_v = 1,
    # zero wall-centre pucker), so the new V-depth and pucker mechanisms do not re-time
    # the stations.  It still uses depth_h_ratio, exactly as the v1 reference row did;
    # at depth_v = 1 and pucker = 0 this is the v1 station grid bit-for-bit.
    ref = dict(shape)
    ref.update(depth_v_ratio=1.0, pucker_h_mm=0.0, pucker_v_mm=0.0)
    centre = _surface(ref, brief["driver"], dense_t.reshape(1, -1),
                      np.array([[math.pi/4]]))[0]
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(centre, axis=0), axis=1))]
    turns = np.interp(np.linspace(0, arc[-1], int(shape["n_s"])+1), arc, dense_t)
    stations = np.linspace(0.0, 1.0, int(shape["n_s"])+1)
    if shape["terminal_h_deg"] == shape["terminal_v_deg"]:
        points = _surface(shape, brief["driver"], turns.reshape(1, -1),
                          phis.reshape(-1, 1))
    else:
        points = surface_at(shape, brief["driver"], turns, stations, phis)
    if not np.isfinite(points).all():
        raise ValueError("nonfinite geometry")
    validate_rim(points)
    # Sampled surface bounds include every station and azimuth, not axis-only radii.
    meta = {"quarter": True, "row_span": "quarter", "symmetry_plane": "yz+xz",
            "source_auto_angle_deg": float(brief["driver"]["exit_angle_deg"]),
            "construction_label": SCHEMA + ": v2 independent H/V terminal, depth and signed pucker",
            "turns_deg": np.rad2deg(turns).tolist(),
            "stations": stations.tolist(),
            "terminal_h_deg": float(shape["terminal_h_deg"]),
            "terminal_v_deg": float(shape["terminal_v_deg"]),
            "terminal_ref_deg": float(np.rad2deg(t_ref)),
            "shape": dict(shape)}
    return points, meta
