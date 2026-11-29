import numpy as np
import pytest

from tools.geometry.directional_sculpt_v3_fidelity import (
    classify, distance, plane_segments, radial_samples, section_clearance, topology,
)


def test_meridian_keeps_symmetry_edges_and_interior_crossings():
    triangles = np.array([[[2, 0, 0], [2, 0, 2], [2, 1, 1]],
                          [[4, -1, 0], [4, 1, 0], [4, 0, 2]]], dtype=float)
    np.testing.assert_allclose(plane_segments(triangles, 0.), [[[2, 0], [2, 2]], [[4, 2], [4, 0]]])
    off = plane_segments(triangles, 0., .5)
    assert off.shape == (2, 2, 2)
    np.testing.assert_allclose(np.sort(off[0, :, 1]), [.5, 1.5])


def test_radial_intersections_censor_multihits_without_dropping_minimum_mode():
    segments = np.array([[[2, 0], [4, 2]], [[4, 2], [6, 0]]])
    radii, count = radial_samples(segments, np.array([-1., 1.]))
    assert np.isnan(radii).all()
    assert count.tolist() == [0, 2]
    radii, count = radial_samples(segments, np.array([-1., 1.]), min_hit=True)
    assert radii[1] == 3


def test_topology_separates_expected_symmetry_edges_from_open_edges():
    xyz = np.array([[0., 0., 0.], [0., 3., 0.], [2., 0., 1.]])
    result = topology(xyz, np.array([[0, 1, 2]]), (0, 1))
    assert result["boundary_edges"] == 3
    assert result["boundary_edges_off_symmetry"] == 1
    assert result["orientation_conflicts"] == 0


def test_geometry_classifier_reports_near_ties_and_detects_section_crossings():
    names = ["inner", "outer"]
    assert classify(np.array([[0.2, 0.3], [0.3, 0.2], [0.2, 0.22]]), names).tolist() == [
        "inner", "outer", "ambiguous"]
    a = np.array([[[0., 0.], [0., 2.]]])
    b = np.array([[[2., 0.], [2., 2.]]])
    c = np.array([[[-1., 1.], [1., 1.]]])
    assert distance(np.array([[1., 1.], [0., 3.]]), a).tolist() == pytest.approx([1., 1.])
    assert section_clearance(a, b) == {"min_section_gap_mm": 2., "proper_crossings": 0}
    assert section_clearance(a, c) == {"min_section_gap_mm": 0., "proper_crossings": 1}
