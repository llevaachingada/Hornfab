"""Constrained throat-transition law: quality fixture, guards and determinism. Offline.

Fixture provenance
------------------
The stopped 2026-12-11 biradial arm
``runs/20261211T162622Z-screen-d7304f/designs/08ab973b5fff/design.json`` (untracked, so the
16 saved [z_mm, r_mm, angle_deg] anchors per plane are embedded verbatim below).  The
numpy cubic-Hermite diagnostic reproduces the handoff's overshoot:

    H peak 46.572 deg at 16.525 mm, end 37.909 deg (overshoot 8.663 deg)
    V peak 35.624 deg at 16.792 mm, end 28.277 deg (overshoot 7.347 deg)

This is the failing-quality control that motivates ``throat_transition``.  Geometry quality
only: no acoustic claim, no mesher, no solver.

Conventions: mm and degrees at the API (as in ``profiles.py``), radians internal.  The
law's own end state is the classical meridian's local state at station ``L_b_mm``, so the
C1/C2 join checks compare against the analytic biradial formula from the design's knobs.
"""
from __future__ import annotations

import numpy as np
import pytest

from hornlab_search.design.generators.profiles import Meridian, biradial_contour
from hornlab_search.design.generators.throat_transition import (
    ThroatTransitionInfeasible,
    throat_transition,
)

# ------------------------------------------------------------------ saved fixture
# design.json params.profileH.points (verbatim, 16 anchors)
_PROFILE_H = [
    [0.0, 18.0, 2.0],
    [2.2757, 18.240667, 10.711822],
    [4.096261, 18.728817, 19.298598],
    [5.461681, 19.293615, 25.508185],
    [7.737382, 20.612975, 34.158003],
    [10.468222, 22.748428, 41.190664],
    [19.115884, 31.489405, 45.661401],
    [24.577565, 36.511108, 37.985387],
    [44.603729, 51.672684, 37.274012],
    [66.905593, 68.880667, 38.177027],
    [88.752317, 86.60544, 40.13202],
    [109.688761, 105.210903, 43.324727],
    [128.804645, 124.535242, 47.425107],
    [147.010249, 146.068422, 52.179158],
    [164.305572, 170.473341, 57.103968],
    [181.600896, 199.999774, 62.023494],
]
# design.json params.profileV.points (verbatim, 16 anchors)
_PROFILE_V = [
    [0.0, 18.0, 2.0],
    [2.730841, 18.23718, 8.55363],
    [5.006541, 18.726079, 15.74285],
    [6.827101, 19.33917, 21.362609],
    [9.557942, 20.615755, 28.319766],
    [13.654203, 23.158438, 34.39255],
    [22.757004, 29.418109, 31.010171],
    [31.404666, 33.925488, 27.018504],
    [53.706531, 45.440679, 27.719357],
    [75.098115, 57.006014, 29.235806],
    [96.034559, 69.297514, 31.775459],
    [115.150443, 81.889178, 35.112068],
    [132.900906, 95.28118, 39.043952],
    [149.741089, 110.019546, 43.372887],
    [165.670992, 126.286675, 47.804844],
    [181.600896, 145.344893, 52.340847],
]

_R0_MM = 18.0
_A0_DEG = 2.0
_L_B_MM = 25.0
_BLEND_MM = 25.0
_CEILING_PER_MM = 0.05          # explicit numerical guard used by this test file
_VIRTUAL_THROAT_MM = 15.0        # smallest 5 mm multiple that clears both planes here

# design.json generator.knobs (biradial body per plane)
_BODY = {
    "H": {"a_deg": 36.9867121622, "rm_mm": 199.9997736167, "n": 4.5356258243,
          "L_mm": 181.6008955456},
    "V": {"a_deg": 26.8475492619, "rm_mm": 145.3448934975, "n": 4.047947494,
          "L_mm": 181.6008955456},
}


def _hermite_diagnostic(points, blend_mm: float = _BLEND_MM, n: int = 3001) -> dict:
    """The handoff's saved-anchor diagnostic in pure numpy (cubic Hermite per interval)."""
    a = np.asarray(points, dtype=float)
    z, r, angle = a.T
    m = np.tan(np.deg2rad(angle))
    x = np.linspace(z[0], min(z[-1], blend_mm), n)
    idx = np.clip(np.searchsorted(z, x, side="right") - 1, 0, z.size - 2)
    h = z[idx + 1] - z[idx]
    t = (x - z[idx]) / h
    h00 = 2.0 * t**3 - 3.0 * t**2 + 1.0
    h10 = t**3 - 2.0 * t**2 + t
    h01 = -2.0 * t**3 + 3.0 * t**2
    h11 = t**3 - t**2
    d00 = 6.0 * t**2 - 6.0 * t
    d10 = 3.0 * t**2 - 4.0 * t + 1.0
    d01 = -6.0 * t**2 + 6.0 * t
    d11 = 3.0 * t**2 - 2.0 * t
    rr = h00 * r[idx] + h10 * h * m[idx] + h01 * r[idx + 1] + h11 * h * m[idx + 1]
    slope = (d00 * r[idx] + d01 * r[idx + 1]) / h + d10 * m[idx] + d11 * m[idx + 1]
    wall = np.degrees(np.arctan(slope))
    i = int(np.argmax(wall))
    return {
        "peak_wall_deg": float(wall[i]),
        "peak_at_mm": float(x[i]),
        "end_wall_deg": float(wall[-1]),
        "overshoot_deg": float(wall[i] - wall[-1]),
        "mean_slope": float((rr[-1] - r[0]) / (x[-1] - x[0])),
        "endpoint_slopes": (float(slope[0]), float(slope[-1])),
    }


def _body(plane: str):
    """The saved design's classical biradial body for one plane (default 400-station meridian)."""
    k = _BODY[plane]
    return biradial_contour(_R0_MM, k["rm_mm"], k["L_mm"], k["a_deg"], k["n"])


def _analytic_body_state(plane: str, station_mm: float):
    """Analytic biradial value/slope/graph curvature at ``station_mm``."""
    k = _BODY[plane]
    a = np.radians(k["a_deg"])
    tan_a = np.tan(a)
    c = (k["rm_mm"] - _R0_MM - tan_a * k["L_mm"]) / k["L_mm"] ** k["n"]
    r = _R0_MM + tan_a * station_mm + c * station_mm**k["n"]
    m = tan_a + k["n"] * c * station_mm ** (k["n"] - 1.0)
    r2 = k["n"] * (k["n"] - 1.0) * c * station_mm ** (k["n"] - 2.0)
    return float(r), float(m), float(r2 / (1.0 + m * m) ** 1.5)


# ------------------------------------------------------------------ 1. failing fixture
def test_stopped_body_overshoot_fixture_2026_12_11():
    """The saved anchors really carry the defect the new law has to remove."""
    h = _hermite_diagnostic(_PROFILE_H)
    v = _hermite_diagnostic(_PROFILE_V)

    assert h["peak_wall_deg"] == pytest.approx(46.572, abs=0.2)
    assert v["peak_wall_deg"] == pytest.approx(35.624, abs=0.2)
    assert h["peak_at_mm"] == pytest.approx(16.525, abs=0.2)
    assert v["peak_at_mm"] == pytest.approx(16.792, abs=0.2)
    assert h["end_wall_deg"] == pytest.approx(37.909, abs=0.2)
    assert v["end_wall_deg"] == pytest.approx(28.277, abs=0.2)
    assert h["overshoot_deg"] > 8.0
    assert v["overshoot_deg"] > 7.0

    # Why a blend-polynomial swap cannot work: the chord slope is nearly the end slope,
    # so a bounded-curvature ramp from the 2 deg source tangent cannot stay below it.
    assert h["mean_slope"] > 0.93 * h["endpoint_slopes"][1]
    assert v["mean_slope"] > 0.93 * v["endpoint_slopes"][1]


# ------------------------------------------------------------------ 2. new law
@pytest.mark.parametrize("plane", ["H", "V"])
def test_transition_removes_overshoot_and_bounds_curvature(plane):
    body = _body(plane)
    tr = throat_transition(
        body, _R0_MM, _A0_DEG, _L_B_MM,
        virtual_throat_mm=_VIRTUAL_THROAT_MM,
        curvature_ceiling_per_mm=_CEILING_PER_MM,
    )
    d = tr.diagnostics

    # Feasibility and its explicit diagnostics.
    assert d["feasible"] is True
    assert d["monotone_radius"] is True
    assert d["curvature_ceiling_ok"] is True
    assert d["c2_upstream"] is True
    assert d["c2_downstream"] is True

    # Zero overshoot against the law's own downstream end (the saved fixture's defect).
    assert not np.any(np.diff(tr.r_mm) < 0.0)
    assert np.max(tr.wall_angle_deg) <= tr.wall_angle_deg[-1] + 1e-6
    assert d["peak_wall_deg"] <= d["end_wall_deg"] + 1e-6
    assert d["overshoot_deg"] <= 1e-6
    assert d["peak_at_mm"] == pytest.approx(tr.length_mm, abs=1e-9)

    # Bounded curvature below the requested (reported) ceiling.
    assert d["max_abs_curvature_per_mm"] <= _CEILING_PER_MM
    assert np.max(np.abs(tr.curvature_per_mm)) <= _CEILING_PER_MM

    # Upstream C1/C2 join: the straight source cone (r0, tan(a0), zero curvature).
    assert tr.r_mm[0] == pytest.approx(_R0_MM, abs=1e-12)
    assert tr.slope[0] == pytest.approx(np.tan(np.radians(_A0_DEG)), rel=1e-12)
    assert tr.curvature_per_mm[0] == pytest.approx(0.0, abs=1e-12)

    # Downstream C1/C2 join: the analytic classical body state at station L_b.  The
    # law consumes the sampled meridian's local cubic-Hermite state; the 400-station
    # sampling leaves <1e-4 relative error in the curvature cross-check.
    r_j, m_j, k_j = _analytic_body_state(plane, _L_B_MM)
    assert tr.r_mm[-1] == pytest.approx(r_j, rel=1e-9)
    assert tr.slope[-1] == pytest.approx(m_j, rel=1e-9)
    assert tr.curvature_per_mm[-1] == pytest.approx(k_j, rel=1e-3)
    assert d["join_r_mm"] == pytest.approx(r_j, rel=1e-9)
    assert d["join_slope"] == pytest.approx(m_j, rel=1e-9)
    assert d["join_curvature_per_mm"] == pytest.approx(k_j, rel=1e-3)

    # Virtual-throat semantics: the body station L_b is carried downstream by the shift.
    assert tr.length_mm == pytest.approx(_L_B_MM + _VIRTUAL_THROAT_MM, abs=1e-12)
    assert d["body_station_mm"] == pytest.approx(_L_B_MM, abs=1e-12)
    assert d["body_join_axial_mm"] == pytest.approx(tr.length_mm, abs=1e-12)


# ------------------------------------------------------------------ 3. failure mode
def test_fixed_endpoints_raise_instead_of_clamping():
    """virtual_throat_mm=0 is the infeasible saved problem: raise, never clamp."""
    body = _body("H")
    with pytest.raises(ThroatTransitionInfeasible) as excinfo:
        throat_transition(
            body, _R0_MM, _A0_DEG, _L_B_MM,
            virtual_throat_mm=0.0,
            curvature_ceiling_per_mm=_CEILING_PER_MM,
        )
    msg = str(excinfo.value)
    assert "infeasible" in msg
    assert "overshoots" in msg
    assert "curvature" in msg
    assert "fixed-endpoint problem" in msg
    assert "virtual_throat_mm" in msg


def test_curvature_ceiling_is_enforced_not_clamped():
    """A ceiling below the built profile's maximum raises; the profile is not returned."""
    body = _body("H")
    with pytest.raises(ThroatTransitionInfeasible, match="exceeds the ceiling"):
        throat_transition(
            body, _R0_MM, _A0_DEG, _L_B_MM,
            virtual_throat_mm=_VIRTUAL_THROAT_MM,
            curvature_ceiling_per_mm=1e-4,
        )


def test_feasible_endpoints_work_without_a_virtual_throat():
    """The shift is a relaxation, not a requirement: a genuinely curved body passes at 0."""
    z = np.linspace(0.0, 100.0, 801)
    r = 18.0 + 0.02 * z + 0.001 * z**2
    theta = np.degrees(np.arctan(0.02 + 0.002 * z))
    body = Meridian("synthetic_quadratic", z, r, theta, {})
    tr = throat_transition(
        body, 18.0, _A0_DEG, 100.0,
        virtual_throat_mm=0.0,
        curvature_ceiling_per_mm=0.01,
    )
    d = tr.diagnostics
    assert d["virtual_throat_mm"] == 0.0
    assert tr.length_mm == pytest.approx(100.0)
    assert d["c2_upstream"] is True
    assert d["c2_downstream"] is True
    assert d["monotone_radius"] is True
    assert d["peak_wall_deg"] <= d["end_wall_deg"] + 1e-6
    assert d["max_abs_curvature_per_mm"] <= 0.01
    assert not np.any(np.diff(tr.r_mm) < 0.0)


# ------------------------------------------------------------------ 4. determinism
def test_same_inputs_give_identical_arrays_and_no_shared_state():
    h = _body("H")
    v = _body("V")
    kwargs = dict(virtual_throat_mm=_VIRTUAL_THROAT_MM,
                  curvature_ceiling_per_mm=_CEILING_PER_MM)

    first = throat_transition(h, _R0_MM, _A0_DEG, _L_B_MM, **kwargs)
    throat_transition(v, _R0_MM, _A0_DEG, _L_B_MM, **kwargs)  # unrelated call in between
    again = throat_transition(h, _R0_MM, _A0_DEG, _L_B_MM, **kwargs)

    for name in ("z_mm", "r_mm", "slope", "curvature_per_mm"):
        assert np.array_equal(getattr(first, name), getattr(again, name))
    assert first.diagnostics == again.diagnostics
