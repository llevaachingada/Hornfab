"""Constrained throat-to-body transition law (new; not yet dispatched).

This module is deliberately standalone: it is *not* imported by ``registry.py``,
``profiles.py`` or any default path in this pass.  ``profiles.throat_blend`` and every
existing generator default stay byte-for-byte unchanged.  The function here exists so
the fix for the 2026-12-11 biradial entrance overshoot can be developed and regressed
independently before any wiring decision.

Why a new law
-------------
The classical 2026-12-11 body is very nearly a straight cone through the throat: at
the 25 mm blend station its chord slope is 0.7534 (H) while its own wall slope is
0.7542 (H).  A C1 transition from the 2 deg driver exit must therefore hold a slope
close to the body slope almost everywhere, and any *smooth* (bounded-curvature) ramp
has to overshoot the body angle to recover the radius it loses while ramping.  The
observed H/V peaks (46.57/35.62 deg against 37.91/28.28 deg at 25 mm) are that
overshoot.  Swapping the blend polynomial cannot fix it; the endpoints themselves
have to be relaxed.

Law
---
Let ``z`` be the axial coordinate from the physical driver exit, ``r`` the wall
radius, ``m = dr/dz`` and ``kappa = r'' / (1 + m^2)^(3/2)`` the graph curvature.  The
transition spans ``[0, L_total]`` with ``L_total = L_b_mm + virtual_throat_mm`` and is
the unique quintic Hermite in ``r(z)`` that matches six endpoint conditions::

    r(0)   = r0                      r(L_total)   = r_body(L_b)
    m(0)   = tan(a0)                m(L_total)   = m_body(L_b)
    kappa(0) = 0                    kappa(L_total) = kappa_body(L_b)

The upstream curvature is zero because the source side is a straight cone at the
driver exit angle.  The downstream state is evaluated from the classical meridian at
its own station ``L_b_mm``; the body tail beyond ``L_b_mm`` is then carried downstream
by ``virtual_throat_mm`` unchanged (same shape, same mouth radius, horn longer by the
shift).  In other words the join where the entrance law becomes tangent to the body
moves downstream from ``L_b_mm`` to ``L_b_mm + virtual_throat_mm`` -- the virtual
throat / intercept relaxation.  ``virtual_throat_mm = 0`` is the legacy fixed-endpoint
problem; on the stopped biradial bodies it violates both the zero-overshoot and the
curvature ceiling, so it raises here instead of returning the defective profile.

The law never clamps.  It checks, and raises :class:`ThroatTransitionInfeasible` when
the monotone-radius, zero-overshoot or explicit curvature-ceiling constraints cannot
be met.  C2 is claimed only where the classical joining curvature is itself inside
the ceiling; ``allow_c1_downstream=True`` selects an explicit C1 variant (end
curvature zero) and reports ``c2_downstream=False``.

Units: lengths mm, angles degrees at the public boundary (radians internally), as in
``profiles.py``.  Pure numpy; no scipy and no solver/mesher calls.

Diagnostics returned with every profile
---------------------------------------
``peak_wall_deg``, ``peak_at_mm``, ``end_wall_deg``, ``overshoot_deg``,
``max_abs_curvature_per_mm`` (with its station), ``curvature_ceiling_per_mm``,
``mean_slope``, ``start_slope`` / ``end_slope``, the join state, the shift and the
feasibility / C1-C2 flags listed in :func:`throat_transition`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

#: Number of internal samples used to estimate the continuous maximum |curvature|.
#: The returned profile uses ``n_samples``; this denser grid only feeds the guard.
_CHECK_SAMPLES = 8193

#: Relative/absolute slack for the endpoint identities (they are exact polynomials).
_ENDPOINT_RTOL = 1e-9
_ENDPOINT_ATOL = 1e-12

#: Slope slack for the "no wall-angle overshoot" and monotone-radius guards.  This is
#: far below the 1e-6 deg acceptance tolerance used by the regression test.
_SLOPE_TOL = 1e-10


class ThroatTransitionError(ValueError):
    """Invalid inputs or an internal construction failure (never a silent clamp)."""


class ThroatTransitionInfeasible(ThroatTransitionError):
    """The requested endpoints/ceiling cannot be met by this law; nothing is clamped."""


@dataclass(frozen=True)
class ThroatTransition:
    """Radius/slope/curvature samples of a built transition.

    Attributes
    ----------
    z_mm : ndarray, shape (n,)
        Axial stations from the physical driver exit, strictly increasing, starting at 0.
    r_mm : ndarray, shape (n,)
        Wall radius in mm (non-decreasing).
    slope : ndarray, shape (n,)
        ``dr/dz`` (dimensionless), the analytic derivative of the quintic.
    curvature_per_mm : ndarray, shape (n,)
        Signed graph curvature ``r'' / (1 + r'^2)^(3/2)`` in 1/mm.
    diagnostics : dict
        The reported law quantities listed in the module docstring.
    """

    z_mm: np.ndarray
    r_mm: np.ndarray
    slope: np.ndarray
    curvature_per_mm: np.ndarray
    diagnostics: dict[str, Any] = field(default_factory=dict)

    @property
    def length_mm(self) -> float:
        """Axial length of the transition (mm)."""
        return float(self.z_mm[-1])

    @property
    def wall_angle_deg(self) -> np.ndarray:
        """Wall angle ``degrees(atan(dr/dz))`` at every sample."""
        return np.degrees(np.arctan(self.slope))


# ---------------------------------------------------------------------------
# Classical-meridian local state
# ---------------------------------------------------------------------------

def _classical_arrays(classical: Any):
    """Read and validate ``z_mm`` / ``r_mm`` / ``theta_deg`` from a Meridian-like object."""
    try:
        z = np.asarray(getattr(classical, "z_mm"), dtype=float)
        r = np.asarray(getattr(classical, "r_mm"), dtype=float)
        th = np.asarray(getattr(classical, "theta_deg"), dtype=float)
    except AttributeError as exc:  # pragma: no cover - explicit contract message
        raise ThroatTransitionError(
            "classical must expose z_mm, r_mm and theta_deg (a profiles.Meridian)") from exc
    if z.ndim != 1 or r.ndim != 1 or th.ndim != 1 or not (z.size == r.size == th.size):
        raise ThroatTransitionError(
            "classical z_mm, r_mm and theta_deg must be 1-D arrays of equal length")
    if z.size < 2:
        raise ThroatTransitionError("classical must provide at least two stations")
    if not (np.all(np.isfinite(z)) and np.all(np.isfinite(r)) and np.all(np.isfinite(th))):
        raise ThroatTransitionError("classical arrays must be finite")
    if not np.all(np.diff(z) > 0.0):
        raise ThroatTransitionError("classical z_mm must be strictly increasing")
    if not np.all(r > 0.0):
        raise ThroatTransitionError("classical r_mm must be positive")
    if not np.all(np.abs(th) < 90.0):
        raise ThroatTransitionError("classical theta_deg must satisfy |theta| < 90 deg")
    return z, r, th


def _classical_state_at(z, r, th, station_mm: float):
    """Local cubic-Hermite state ``(r, dr/dz, kappa)`` of the classical meridian.

    The meridian is supplied as samples plus exact wall angles, so a cubic Hermite on
    the bracketing interval reproduces its value and slope at the knots exactly and is
    a deterministic local estimate of the second derivative between them.  The
    curvature is the graph curvature, not the raw second derivative.
    """
    n = z.size
    if station_mm < z[0] - 1e-12 or station_mm > z[-1] + 1e-12:
        raise ThroatTransitionError(
            f"body station {station_mm:.6g} mm is outside the classical meridian "
            f"[{z[0]:.6g}, {z[-1]:.6g}] mm")
    station = float(min(max(station_mm, z[0]), z[-1]))
    i = int(np.searchsorted(z, station, side="right") - 1)
    i = min(max(i, 0), n - 2)
    h = float(z[i + 1] - z[i])
    t = (station - z[i]) / h
    m_i = float(np.tan(np.radians(th[i])))
    m_ip1 = float(np.tan(np.radians(th[i + 1])))
    # Cubic Hermite value / first / second derivative in z.
    h00 = 2.0 * t**3 - 3.0 * t**2 + 1.0
    h10 = t**3 - 2.0 * t**2 + t
    h01 = -2.0 * t**3 + 3.0 * t**2
    h11 = t**3 - t**2
    d00 = 6.0 * t**2 - 6.0 * t
    d10 = 3.0 * t**2 - 4.0 * t + 1.0
    d01 = -6.0 * t**2 + 6.0 * t
    d11 = 3.0 * t**2 - 2.0 * t
    dd00 = 12.0 * t - 6.0
    dd10 = 6.0 * t - 4.0
    dd01 = -12.0 * t + 6.0
    dd11 = 6.0 * t - 2.0
    r_s = h00 * r[i] + h10 * h * m_i + h01 * r[i + 1] + h11 * h * m_ip1
    m_s = (d00 * r[i] + d01 * r[i + 1]) / h + d10 * m_i + d11 * m_ip1
    r2_s = (dd00 * r[i] + dd01 * r[i + 1]) / h**2 + (dd10 * m_i + dd11 * m_ip1) / h
    kappa_s = r2_s / (1.0 + m_s * m_s) ** 1.5
    return float(r_s), float(m_s), float(kappa_s)


# ---------------------------------------------------------------------------
# Quintic Hermite
# ---------------------------------------------------------------------------

def _quintic_coefficients(L: float, r0: float, m0: float, kappa0: float,
                          r1: float, m1: float, kappa1: float) -> np.ndarray:
    """Coefficients ``c[0..5]`` of ``r(u)`` on ``u = z / L`` with the six endpoint states."""
    a0 = kappa0 * (1.0 + m0 * m0) ** 1.5        # r''(0)
    a1 = kappa1 * (1.0 + m1 * m1) ** 1.5        # r''(L)
    c0 = r0
    c1 = L * m0
    c2 = 0.5 * L * L * a0
    # c3 u^3 + c4 u^4 + c5 u^5 must meet the remaining value/slope/second-derivative
    # residuals at u = 1.
    A = r1 - c0 - c1 - c2
    B = L * m1 - c1 - 2.0 * c2
    C = L * L * a1 - 2.0 * c2
    M = np.array([[1.0, 1.0, 1.0],
                  [3.0, 4.0, 5.0],
                  [6.0, 12.0, 20.0]], dtype=float)
    c345 = np.linalg.solve(M, np.array([A, B, C], dtype=float))
    return np.array([c0, c1, c2, c345[0], c345[1], c345[2]], dtype=float)


def _eval_quintic(c: np.ndarray, L: float, u):
    """Return ``r``, ``m = dr/dz`` and ``kappa`` at normalized stations ``u``."""
    u = np.asarray(u, dtype=float)
    r = c[0] + u * (c[1] + u * (c[2] + u * (c[3] + u * (c[4] + u * c[5]))))
    d1 = c[1] + u * (2.0 * c[2] + u * (3.0 * c[3] + u * (4.0 * c[4] + u * 5.0 * c[5])))
    d2 = 2.0 * c[2] + u * (6.0 * c[3] + u * (12.0 * c[4] + u * 20.0 * c[5]))
    m = d1 / L
    kappa = (d2 / (L * L)) / (1.0 + m * m) ** 1.5
    return r, m, kappa


def _slope_extrema(c: np.ndarray, L: float):
    """Continuous min/max of the quartic slope polynomial on ``u in [0, 1]``.

    Returns ``(min_slope, max_slope, u_at_max)``.  The interior critical points are the
    real roots of the cubic ``dm/du``; the endpoints are always included.
    """
    # m(u) * L = c1 + 2 c2 u + 3 c3 u^2 + 4 c4 u^3 + 5 c5 u^4
    mcoef = np.array([5.0 * c[5], 4.0 * c[4], 3.0 * c[3], 2.0 * c[2], c[1]], dtype=float) / L
    dcoef = np.array([20.0 * c[5], 12.0 * c[4], 6.0 * c[3], 2.0 * c[2]], dtype=float) / L
    cand = [0.0, 1.0]
    # Trim numerically zero leading terms so np.roots stays well posed.
    while dcoef.size > 1 and abs(dcoef[0]) <= 1e-300:
        dcoef = dcoef[1:]
    if dcoef.size > 1 and np.any(dcoef != 0.0):
        for root in np.roots(dcoef):
            if abs(root.imag) <= 1e-9 and -1e-12 <= root.real <= 1.0 + 1e-12:
                cand.append(float(min(max(root.real, 0.0), 1.0)))
    u = np.asarray(cand, dtype=float)
    slopes = np.polyval(mcoef, u)
    i_max = int(np.argmax(slopes))
    return float(np.min(slopes)), float(slopes[i_max]), float(u[i_max])


# ---------------------------------------------------------------------------
# Public law
# ---------------------------------------------------------------------------

def throat_transition(
    classical: Any,
    r0_mm: float,
    a0_deg: float,
    L_b_mm: float,
    *,
    virtual_throat_mm: float = 0.0,
    curvature_ceiling_per_mm: float,
    match_downstream_curvature: bool = True,
    allow_c1_downstream: bool = False,
    n_samples: int = 801,
) -> ThroatTransition:
    """Build a constrained C2 transition from the driver exit to a classical body.

    Parameters
    ----------
    classical : Meridian-like
        The downstream body.  Must expose ``z_mm``, ``r_mm`` and ``theta_deg`` arrays
        (``profiles.Meridian``); only the state at station ``L_b_mm`` is consumed.
    r0_mm, a0_deg : float
        Physical source radius (mm) and source wall angle (deg): the driver exit state.
        The source side is a straight cone, so its curvature is zero.
    L_b_mm : float
        The classical body's own station at which the transition joins (mm), measured
        from the body throat.  Must lie inside the classical meridian.
    virtual_throat_mm : float, default 0.0
        Coupled-entrance stretch / virtual-throat relaxation (mm).  The transition spans
        ``[0, L_b_mm + virtual_throat_mm]`` and joins the body's station ``L_b_mm`` at
        that downstream axial position; the body tail is carried downstream by the same
        amount (same shape and mouth radius, horn longer by the shift).  0.0 keeps the
        legacy fixed-endpoint problem.
    curvature_ceiling_per_mm : float
        Explicit maximum allowed ``|kappa|`` for the transition (1/mm).  Required: no
        physical ceiling is invented here.  A value below the built profile's maximum
        raises.
    match_downstream_curvature : bool, default True
        If True, match the classical body's curvature at the join (C2).  If that
        curvature exceeds the ceiling, raise unless ``allow_c1_downstream`` is True.
    allow_c1_downstream : bool, default False
        Explicitly permit the C1 variant: end curvature zero, ``c2_downstream=False``.
        Never a silent fallback.
    n_samples : int, default 801
        Number of returned stations on ``[0, L_b_mm + virtual_throat_mm]``.

    Returns
    -------
    ThroatTransition
        ``z_mm``, ``r_mm``, ``slope``, ``curvature_per_mm`` and a diagnostics dict with
        ``peak_wall_deg``, ``peak_at_mm``, ``end_wall_deg``, ``overshoot_deg``,
        ``max_abs_curvature_per_mm`` (and its station), ``curvature_ceiling_per_mm``,
        ``mean_slope``, ``start_slope`` / ``end_slope``, the join state, the shift and
        ``feasible`` / ``c1_*`` / ``c2_*`` / ``monotone_radius`` flags.

    Raises
    ------
    ThroatTransitionError
        Invalid inputs or an internal construction failure.
    ThroatTransitionInfeasible
        The monotone-radius, zero-overshoot or curvature-ceiling constraint cannot be
        met for the requested endpoints.  The message reports the measured values and
        names ``virtual_throat_mm`` / the ceiling as the levers; nothing is clamped.
    """
    z_cls, r_cls, th_cls = _classical_arrays(classical)
    r0 = float(r0_mm)
    a0 = float(a0_deg)
    L_b = float(L_b_mm)
    shift = float(virtual_throat_mm)
    ceiling = float(curvature_ceiling_per_mm)
    n = int(n_samples)

    for name, value in (("r0_mm", r0), ("a0_deg", a0), ("L_b_mm", L_b),
                        ("virtual_throat_mm", shift), ("curvature_ceiling_per_mm", ceiling)):
        if not np.isfinite(value):
            raise ThroatTransitionError(f"{name} must be finite, got {value!r}")
    if r0 <= 0.0:
        raise ThroatTransitionError(f"r0_mm must be > 0, got {r0}")
    if not (-90.0 < a0 < 90.0):
        raise ThroatTransitionError(f"a0_deg must satisfy |a0| < 90 deg, got {a0}")
    if L_b <= 0.0:
        raise ThroatTransitionError(f"L_b_mm must be > 0, got {L_b}")
    if L_b > z_cls[-1] + 1e-9:
        raise ThroatTransitionError(
            f"L_b_mm={L_b:.6g} exceeds the classical meridian length {z_cls[-1]:.6g} mm")
    if shift < 0.0:
        raise ThroatTransitionError(f"virtual_throat_mm must be >= 0, got {shift}")
    if ceiling <= 0.0:
        raise ThroatTransitionError(
            f"curvature_ceiling_per_mm must be > 0, got {ceiling}")
    if n < 2:
        raise ThroatTransitionError(f"n_samples must be >= 2, got {n}")

    m0 = float(np.tan(np.radians(a0)))
    r_join, m_join, k_join = _classical_state_at(z_cls, r_cls, th_cls, L_b)

    violations: list[str] = []
    c2_upstream = True                      # source side is a straight cone, kappa = 0
    if match_downstream_curvature:
        c2_downstream = True
        if abs(k_join) > ceiling and allow_c1_downstream:
            k_end = 0.0
            c2_downstream = False
        else:
            # If this is above the ceiling the curvature guard below reports it; the
            # explicit C1 variant is the only non-clamping alternative.
            k_end = k_join
    else:
        k_end = 0.0
        c2_downstream = False

    L_total = L_b + shift
    if not (L_total > 0.0 and np.isfinite(L_total)):
        raise ThroatTransitionError(
            f"transition length L_b_mm + virtual_throat_mm = {L_total!r} is invalid")
    c = _quintic_coefficients(L_total, r0, m0, 0.0, r_join, m_join, k_end)

    # ---- continuous guards -------------------------------------------------
    min_slope, max_slope, u_peak = _slope_extrema(c, L_total)
    peak_wall = float(np.degrees(np.arctan(max_slope)))
    end_wall = float(np.degrees(np.arctan(m_join)))
    overshoot = peak_wall - end_wall
    if max_slope > m_join + _SLOPE_TOL * max(1.0, abs(m_join)):
        violations.append(
            f"wall angle overshoots the downstream end by {overshoot:.6g} deg "
            f"(peak {peak_wall:.6g} deg at {u_peak * L_total:.6g} mm, end {end_wall:.6g} deg)")
    if min_slope < -_SLOPE_TOL:
        violations.append(
            f"radius is not monotone (minimum slope {min_slope:.6g})")

    u_check = np.linspace(0.0, 1.0, _CHECK_SAMPLES)
    _, _, kap_check = _eval_quintic(c, L_total, u_check)
    i_k = int(np.argmax(np.abs(kap_check)))
    max_abs_kappa = float(abs(kap_check[i_k]))
    if max_abs_kappa > ceiling * (1.0 + _ENDPOINT_RTOL):
        violations.append(
            f"max |curvature|={max_abs_kappa:.6g} /mm at "
            f"{u_check[i_k] * L_total:.6g} mm exceeds the ceiling {ceiling:.6g} /mm")

    if violations:
        hint = ("  Increase virtual_throat_mm to stretch the coupled entrance, relax the "
                "ceiling, or pass allow_c1_downstream=True for the explicit C1 variant.")
        if shift == 0.0:
            hint = ("  virtual_throat_mm=0 is the fixed-endpoint problem; increase it to "
                    "stretch the coupled entrance." + hint)
        raise ThroatTransitionInfeasible(
            "throat transition infeasible: " + "; ".join(violations) + "." + hint)

    # ---- returned samples and endpoint identity checks --------------------
    u = np.linspace(0.0, 1.0, n)
    r, m, kap = _eval_quintic(c, L_total, u)
    z = u * L_total

    def _check(name, got, want, rtol=_ENDPOINT_RTOL, atol=_ENDPOINT_ATOL):
        scale = max(abs(want), 1.0)
        if abs(got - want) > atol + rtol * scale:
            raise ThroatTransitionError(  # pragma: no cover - construction is exact
                f"throat transition internal error: {name} endpoint residual "
                f"{got!r} != {want!r}")

    _check("r(0)", float(r[0]), r0)
    _check("m(0)", float(m[0]), m0)
    _check("kappa(0)", float(kap[0]), 0.0, atol=1e-9)
    _check("r(L)", float(r[-1]), r_join)
    _check("m(L)", float(m[-1]), m_join)
    _check("kappa(L)", float(kap[-1]), k_end, atol=1e-9)

    diagnostics = {
        "feasible": True,
        "classical_name": str(getattr(classical, "name", type(classical).__name__)),
        "source_radius_mm": r0,
        "source_wall_deg": a0,
        "body_station_mm": L_b,
        "virtual_throat_mm": shift,
        "transition_length_mm": float(L_total),
        "body_join_axial_mm": float(L_total),
        "join_r_mm": r_join,
        "join_slope": m_join,
        "join_curvature_per_mm": k_join,
        "start_r_mm": float(r[0]),
        "end_r_mm": float(r[-1]),
        "start_slope": float(m[0]),
        "end_slope": float(m[-1]),
        "start_wall_deg": float(np.degrees(np.arctan(m[0]))),
        "end_wall_deg": end_wall,
        "mean_slope": float((r_join - r0) / L_total),
        "peak_wall_deg": peak_wall,
        "peak_at_mm": float(u_peak * L_total),
        "overshoot_deg": float(overshoot),
        "max_abs_curvature_per_mm": max_abs_kappa,
        "max_abs_curvature_at_mm": float(u_check[i_k] * L_total),
        "curvature_ceiling_per_mm": ceiling,
        "curvature_ceiling_ok": bool(max_abs_kappa <= ceiling),
        "monotone_radius": bool(min_slope >= -_SLOPE_TOL),
        "c1_upstream": True,
        "c1_downstream": True,
        "c2_upstream": bool(c2_upstream),
        "c2_downstream": bool(c2_downstream),
    }
    return ThroatTransition(
        z_mm=np.asarray(z, dtype=float),
        r_mm=np.asarray(r, dtype=float),
        slope=np.asarray(m, dtype=float),
        curvature_per_mm=np.asarray(kap, dtype=float),
        diagnostics=diagnostics,
    )
