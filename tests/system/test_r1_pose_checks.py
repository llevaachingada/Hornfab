"""Focused checks for the R1 request's continuous-surface cone-zone helper.

The R1 runner must not pass a sliver between mesh vertices as a point-only pass.  These tests pin
the exact minimum-height computation on synthetic triangles: a vertex inside the disc, an edge
that crosses the disc with both endpoints outside, and an empty set.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[2]
SPEC = REPO / "tools" / "analysis" / "r1_pose_solve.py"


def _module():
    spec = importlib.util.spec_from_file_location("r1_pose_solve_checks", SPEC)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_vertex_inside_the_disc_sets_the_minimum():
    M = _module()
    pts = np.array([[0.0, 140.0, 25.0], [200.0, 140.0, 30.0], [0.0, 400.0, 40.0]])
    tris = np.array([[0, 1, 2]])
    z, extra = M._surface_min_z_in_disc(pts, tris, radius_mm=167.6, centre_y_mm=140.0)
    assert z == pytest.approx(25.0)
    assert extra["vertices_inside_disc"] == 1


def test_edge_crossing_with_both_endpoints_outside_is_not_missed():
    M = _module()
    # The edge from (-200,140,0) to (200,140,100) passes through the disc; its lower circle
    # intersection is at z ~ 8.1 mm, even though no triangle vertex is inside the disc.
    pts = np.array([[-200.0, 140.0, 0.0], [200.0, 140.0, 100.0], [0.0, 600.0, 500.0]])
    tris = np.array([[0, 1, 2]])
    z, extra = M._surface_min_z_in_disc(pts, tris, radius_mm=167.6, centre_y_mm=140.0)
    assert extra["vertices_inside_disc"] == 0
    assert z == pytest.approx(8.1, abs=0.01)
    assert z < 30.0


def test_no_triangle_near_the_disc_returns_none():
    M = _module()
    pts = np.array([[0.0, 1000.0, 0.0], [100.0, 1000.0, 0.0], [0.0, 1100.0, 10.0]])
    tris = np.array([[0, 1, 2]])
    z, extra = M._surface_min_z_in_disc(pts, tris, radius_mm=167.6, centre_y_mm=140.0)
    assert z is None
    assert extra["vertices_inside_disc"] == 0
