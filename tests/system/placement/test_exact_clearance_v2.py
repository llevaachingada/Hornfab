"""WP7a 4.1/4.2: exact triangle-vs-box clearance, v1 replay vs additive v2.

R-14 mandates six adversarial families and a dense sampled reference:

1. a box vertex closest to / piercing a triangle face (v1 misses it: only the
   triangle's own edges are tested);
2. a box edge crossing a triangle interior with every triangle vertex outside the box;
3. a coplanar triangle and box face at distance 0 and at ``c_req - 1e-6``;
4. a sliver (nearly degenerate) triangle;
5. a tiny box inside a large triangle's slab;
6. a sampled reference: ``sampled >= exact - 1e-9`` everywhere.

v1 (``triangle_surface_box_distance`` / ``test_horn_box_clearance``) is frozen for
replay and must keep its recorded answers; v2 is additive in the same module.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.system.boundarylab import collision as K

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "placement" / "dedea434" / "mesh.msh"
C_REQ_M = 3.0e-3


def _tri(points) -> K.Surface:
    return K.surface_from_arrays(points, [[0, 1, 2]], label="adversarial")


def _box(lo=(-0.1, -0.1, -0.1), hi=(0.1, 0.1, 0.1)) -> K.Box:
    return K.Box(lo=lo, hi=hi)


def _sampled_triangle_distance(points, box: K.Box, *, samples: int = 40) -> float:
    """Dense barycentric sample of the triangle face; distance from each sample to the box.

    Every sample lies on the triangle, so the minimum is an *upper bound* on the exact
    triangle-vs-box distance (R-14: sampled >= exact - 1e-9).
    """
    pts = np.asarray(points, dtype=float)
    lo = np.asarray(box.lo)
    hi = np.asarray(box.hi)
    best = math.inf
    for i in range(samples + 1):
        for j in range(samples + 1 - i):
            u = i / samples
            v = j / samples
            p = (1.0 - u - v) * pts[0] + u * pts[1] + v * pts[2]
            sep = np.maximum.reduce([lo - p, p - hi, np.zeros(3)])
            best = min(best, float(np.linalg.norm(sep)))
    return best


# --------------------------------------------------------------- case 1: box vertex / face

def test_v1_false_pass_box_vertex_closest_to_triangle_face() -> None:
    """Box top corner (0.1, 0.1, 0.1) is 50 mm below a large triangle at z=0.15.

    All three triangle edges are far from the box, so v1 reports their distance and
    falsely proves a large gap; the true feature pair is box-vertex vs triangle face.
    """
    box = _box()
    tri = _tri([(-0.5, -0.5, 0.15), (0.5, -0.5, 0.15), (0.0, 0.5, 0.15)])

    v1 = K.triangle_surface_box_distance(tri, box, cutoff_m=0.05)
    v2 = K.triangle_surface_box_distance_v2(tri, box, cutoff_m=0.05)

    assert v1["min_distance_m"] > 0.10            # v1 misses the face: a false PASS at c_req
    assert v2["min_distance_m"] == pytest.approx(0.05, abs=1e-12)
    assert v2["intersecting"] is False
    assert v2["witness_box_m"] is not None and v2["witness_horn_m"] is not None
    assert v2["witness_box_m"][2] == pytest.approx(0.1, abs=1e-12)
    assert v2["witness_horn_m"][2] == pytest.approx(0.15, abs=1e-12)
    sampled = _sampled_triangle_distance(tri.points[tri.triangles[0]], box)
    assert sampled + 1e-9 >= v2["min_distance_m"]


def test_v2_detects_a_box_corner_cut_through_the_triangle() -> None:
    """The plane x+y+z=0.28 cuts the box corner; all triangle vertices are outside.

    The triangle is large enough to cover the cut, so the exact distance is 0.  v1
    reports the far triangle edges; v2 finds the box edge crossing the triangle.
    """
    box = _box()
    tri = _tri([(0.28, 0.0, 0.0), (0.0, 0.28, 0.0), (0.0, 0.0, 0.28)])

    v1 = K.triangle_surface_box_distance(tri, box, cutoff_m=0.05)
    v2 = K.triangle_surface_box_distance_v2(tri, box, cutoff_m=0.05)

    assert v1["min_distance_m"] > 0.05
    assert v2["min_distance_m"] == 0.0
    assert v2["intersecting"] is True
    sampled = _sampled_triangle_distance(tri.points[tri.triangles[0]], box)
    assert sampled == pytest.approx(0.0, abs=1e-9)


# --------------------------------------------------------------- case 2: box edge / interior

def test_v1_false_pass_box_edge_crossing_triangle_interior() -> None:
    """The box's top-rear edge crosses a triangle interior; every triangle vertex is outside.

    Triangle plane y=0.1 contains the box edge x in [-0.1, 0.1], y=0.1, z=0.1; the
    triangle's edges stay outside the box.  v1 misses the crossing (it tests only the
    triangle's edges), v2 tests the box edge and returns distance 0.
    """
    box = _box()
    tri = _tri([(0.4, 0.1, 0.6), (0.0, 0.1, -0.4), (-0.4, 0.1, 0.6)])

    v1 = K.triangle_surface_box_distance(tri, box, cutoff_m=0.05)
    v2 = K.triangle_surface_box_distance_v2(tri, box, cutoff_m=0.05)

    assert v1["min_distance_m"] > 0.05            # false PASS
    assert v1["intersecting"] is False
    assert v2["min_distance_m"] == 0.0
    assert v2["intersecting"] is True


# --------------------------------------------------------------- case 3: parallel faces

@pytest.mark.parametrize("gap_m", [0.0, C_REQ_M - 1e-6])
def test_parallel_face_face_agrees_at_zero_and_below_c_req(gap_m: float) -> None:
    """A triangle parallel to the box top face at 0 and at ``c_req - 1e-6``."""
    box = _box()
    z = box.hi[2] + gap_m
    tri = _tri([(-0.05, -0.05, z), (0.05, -0.05, z), (0.0, 0.05, z)])

    v1 = K.triangle_surface_box_distance(tri, box, cutoff_m=0.05)
    v2 = K.triangle_surface_box_distance_v2(tri, box, cutoff_m=0.05)

    assert v1["min_distance_m"] == pytest.approx(gap_m, abs=1e-12)
    assert v2["min_distance_m"] == pytest.approx(gap_m, abs=1e-12)
    assert v2["intersecting"] is (gap_m == 0.0)


def test_parallel_gap_below_c_req_is_a_violation_status() -> None:
    """The status boundary: 2.999 mm fails c_req = 3.0 mm; 3.0 mm passes with the 1e-9 eps."""
    box = _box()
    for gap_m, expected in ((C_REQ_M - 1e-6, K.CLEARANCE_VIOLATION),
                            (C_REQ_M, K.CLEARANCE_PASS)):
        z = box.hi[2] + gap_m
        tri = _tri([(-0.05, -0.05, z), (0.05, -0.05, z), (0.0, 0.05, z)])
        surface = K.Surface(points=tri.points, triangles=tri.triangles, label="adversarial")
        report = K.exact_triangle_box_v2(surface, box, min_gap_m=C_REQ_M)
        assert report.status == expected, (gap_m, report.status, report.detail)


# --------------------------------------------------------------- cases 4-5: degenerate shapes

def test_sliver_triangle_distance_is_finite_and_exact() -> None:
    """A 1e-9-thick sliver above the box must not divide by a vanishing normal."""
    box = _box()
    tri = _tri([(-0.05, 0.0, 0.13), (0.05, 0.0, 0.13), (0.0, 1e-9, 0.14)])
    v2 = K.triangle_surface_box_distance_v2(tri, box, cutoff_m=0.05)
    assert math.isfinite(v2["min_distance_m"])
    assert 0.02 < v2["min_distance_m"] <= 0.04 + 1e-12
    # The closest point is the top face below the triangle's lowest vertex.
    assert v2["min_distance_m"] == pytest.approx(0.03, abs=1.0e-9)


def test_tiny_box_inside_a_large_triangle_slab() -> None:
    """A tiny box sits below a huge triangle's plane; v1's edge scan misses the face."""
    box = K.Box(lo=(-0.001, -0.001, 0.10), hi=(0.001, 0.001, 0.12))
    tri = _tri([(-1.0, -1.0, 0.20), (1.0, -1.0, 0.20), (0.0, 1.0, 0.20)])

    # cutoff must exceed the 80 mm gap, otherwise v1 correctly reports a lower bound at
    # the cutoff and neither method is allowed to claim an exact value.
    v1 = K.triangle_surface_box_distance(tri, box, cutoff_m=0.5)
    v2 = K.triangle_surface_box_distance_v2(tri, box, cutoff_m=0.5)

    assert v1["min_distance_m"] > 0.4             # edges are far from the tiny box
    assert v2["min_distance_m"] == pytest.approx(0.08, abs=1e-9)


# --------------------------------------------------------------- case 6: sampled reference

@pytest.mark.parametrize("points, box", [
    ([(-0.5, -0.5, 0.15), (0.5, -0.5, 0.15), (0.0, 0.5, 0.15)], _box()),
    ([(0.4, 0.1, 0.6), (0.0, 0.1, -0.4), (-0.4, 0.1, 0.6)], _box()),
    ([(-0.12, 0.02, 0.05), (0.13, -0.01, 0.04), (0.02, 0.11, 0.18)], _box()),
    ([(-0.001, -0.001, 0.10), (0.001, -0.001, 0.10), (0.0, 0.001, 0.12)],
     K.Box(lo=(-0.05, -0.05, -0.05), hi=(0.05, 0.05, 0.05))),
])
def test_sampled_reference_never_below_exact(points, box) -> None:
    """R-14(6): ``sampled >= exact - 1e-9`` on every adversarial family."""
    tri = _tri(points)
    exact = K.triangle_surface_box_distance_v2(tri, box, cutoff_m=0.5)["min_distance_m"]
    sampled = _sampled_triangle_distance(points, box, samples=50)
    assert sampled + 1e-9 >= exact, (sampled, exact)


# --------------------------------------------------------------- v1 replay / regression

def test_v1_api_is_unchanged_and_v2_agrees_without_face_interaction() -> None:
    """An edge-to-edge-only case: v2 may not change a recorded v1 answer."""
    box = _box(lo=(-0.1, 0.0, 0.0), hi=(0.1, 0.25, 0.2))
    tri = _tri([(0.0, 0.27, 0.08), (0.02, 0.27, 0.10), (-0.02, 0.27, 0.10)])
    v1 = K.triangle_surface_box_distance(tri, box, cutoff_m=0.05)
    v2 = K.triangle_surface_box_distance_v2(tri, box, cutoff_m=0.05)
    assert v1["min_distance_m"] == pytest.approx(0.02, abs=1e-12)
    assert v2["min_distance_m"] == pytest.approx(0.02, abs=1e-12)


def test_exact_triangle_box_v2_report_matches_v1_schema_and_method() -> None:
    box = _box()
    tri = _tri([(0.0, 0.0, 0.14), (0.3, 0.0, 0.14), (0.0, 0.3, 0.14)])
    rep = K.exact_triangle_box_v2(tri, box, min_gap_m=C_REQ_M, cutoff_m=0.2)
    assert rep.method == "exact_triangle_box_v2"
    assert rep.status == K.CLEARANCE_PASS
    assert rep.min_distance_m == pytest.approx(0.04, abs=1e-12)
    assert rep.to_dict()["method"] == "exact_triangle_box_v2"


# --------------------------------------------------------------- real mesh (P15)

def test_dedea434_dz0_true_gap_below_3mm() -> None:
    """P15: at the recorded dz=0 pose v1 reports exactly 3.000 mm; v2 finds a smaller gap.

    Cabinet 320 x 500 x 360 mm and dy = 268.674 mm are the values pinned by
    ``tests/system/test_assembly_pose.py``.  The triangle interior is closer than any
    triangle edge (WP7a root-cause row 6), so v2 must shrink the recorded clearance.
    The mesh is vendored (D-06): a missing fixture is a hard failure, never a skip.
    """
    assert FIXTURE.is_file(), f"vendored dedea434 fixture missing: {FIXTURE}"
    horn = K.transform_surface(K.read_surface(FIXTURE, label="dedea434"),
                               translation_mm=(0.0, 268.674, 0.0))
    box = K.box_from_cabinet_mm(width_mm=320.0, height_mm=500.0, depth_mm=360.0)

    v1 = K.triangle_surface_box_distance(horn, box, cutoff_m=0.05)
    v2 = K.triangle_surface_box_distance_v2(horn, box, cutoff_m=0.05)

    assert v1["min_distance_m"] == pytest.approx(C_REQ_M, abs=1e-6)
    assert v2["min_distance_m"] < v1["min_distance_m"]
    assert v2["min_distance_m"] < 2.75e-3
    assert v2["intersecting"] is False
    assert v2["min_distance_m"] > 0.0
