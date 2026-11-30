from types import SimpleNamespace

import numpy as np
import pytest

from tools.analysis.field_observation_validation import (
    classify_offset_pairs,
    cut_inputs,
    exact_indices,
    observation_distance,
    parity_rows,
    require_closed_oriented_faces,
    winding_number,
)


def test_observation_distance_rejects_wrong_radius():
    assert observation_distance({"distance_m": 2.0}) == (2.0, "response.meta.distance_m")
    assert observation_distance({"distance_m": 2.0}, 2.0)[0] == 2.0
    with pytest.raises(ValueError, match="10 m disagrees with archived 2 m"):
        observation_distance({"distance_m": 2.0}, 10.0)
    with pytest.raises(ValueError, match="supply --distance-m"):
        observation_distance({})
    assert observation_distance({}, 10.0) == (10.0, "explicit CLI value")
    with pytest.raises(ValueError, match="positive and finite"):
        observation_distance({}, float("inf"))


def test_cut_inputs_are_exact_and_ordered():
    f = np.array([1025.99, 4091.79])
    angles = np.array([0.0, 90.0])
    h = np.array([[1 + 2j, 3 + 4j], [5 + 6j, 7 + 8j]])
    v = -h
    response = SimpleNamespace(freqs_hz=f, h_angles_deg=angles, v_angles_deg=angles,
                               p_h=h, p_v=v)
    pts, p = cut_inputs({"freqs_hz": f}, response, f[::-1], 2.0)
    np.testing.assert_allclose(pts, [[0, 0, 2], [2, 0, 0], [0, 0, 2], [0, 2, 0]], atol=1e-12)
    np.testing.assert_array_equal(p, np.hstack((h[::-1], v[::-1])))

    with pytest.raises(ValueError, match="exact frequencies missing from response"):
        cut_inputs({"freqs_hz": [1025.98]}, response, [1025.98], 2.0)
    with pytest.raises(ValueError, match="exact frequencies missing from trace"):
        cut_inputs({"freqs_hz": [1025.98]}, response, [1025.99], 2.0)
    with pytest.raises(ValueError, match="invalid or duplicate"):
        exact_indices(f, [1025.99, 1025.99], "trace")


def test_parity_uses_complex_phase_without_dividing_by_nulls():
    expected = np.array([[1 + 0j, 0 + 0j]])
    actual = expected * np.exp(1j * np.deg2rad(2.0))
    row, = parity_rows([1000.0], actual, expected)
    assert row["phase_samples"] == 1
    assert row["max_ddb"] == pytest.approx(0)
    assert row["max_dphase_deg_away_from_nulls"] == pytest.approx(2)
    assert not row["pass"]


def test_closed_surface_classifies_offsets_before_field_evaluation():
    vertices = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]])
    faces = np.array([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]])
    triangles = vertices[faces]
    require_closed_oriented_faces(faces)
    assert winding_number([0.1, 0.1, 0.1], triangles) == pytest.approx(1)
    assert winding_number([1.0, 1.0, 1.0], triangles) == pytest.approx(0)
    centres = triangles[:1].mean(axis=1)
    normals = np.array([[0, 0, -1]])
    within, past_opposite_wall = classify_offset_pairs(
        centres, normals, [0.1, 0.4], triangles, np.array([0]))
    np.testing.assert_array_equal(within[0], [0])
    assert past_opposite_wall[0].size == 0
    with pytest.raises(ValueError, match="disagrees with outward mesh normals"):
        classify_offset_pairs(centres, -normals, [0.1], triangles, np.array([0]))
    with pytest.raises(ValueError, match="closed, consistently oriented"):
        require_closed_oriented_faces(faces[:-1])
    faces[0] = faces[0, [0, 2, 1]]
    with pytest.raises(ValueError, match="closed, consistently oriented"):
        require_closed_oriented_faces(faces)
