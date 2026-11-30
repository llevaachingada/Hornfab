"""Positive relief, independent H lift and frozen source/return checks."""
import numpy as np

from tools.geometry.directional_sculpt_relief import offset_inner, outward_patches


def test_patches_open_the_target_wall_and_keep_the_other_meridians_independent():
    depths = np.array([0.0, 17.5, 32.0, 65.0])
    phi = np.radians([0.0, 45.0, 90.0])[:, None]
    v, h = outward_patches(depths, phi, 1.6, 2.0)
    np.testing.assert_array_equal(v[0:2], 0.0)
    np.testing.assert_array_equal(h[1:], 0.0)
    assert v[2, 1] == 1.6
    assert h[0, 2] == 2.0
    np.testing.assert_array_equal((v + h)[:, [0, -1]], 0.0)


def test_sampled_relief_cannot_move_a_radius_inward_or_change_return_stations():
    ang = np.radians([0.0, 45.0, 90.0])
    z = np.array([0.0, 17.5, 32.0, 65.0, 80.0, 17.5])
    radius = np.full((3, len(z)), 18.0)
    base = np.stack([radius * np.cos(ang[:, None]), radius * np.sin(ang[:, None]),
                     np.broadcast_to(z, radius.shape)], axis=-1)
    actual = offset_inner(base, ang, 4, 1.6, 2.0)
    np.testing.assert_array_equal(actual[:, [0, 4, 5]], base[:, [0, 4, 5]])
    np.testing.assert_array_equal(actual[1], base[1])
    np.testing.assert_array_equal(actual[..., 2], base[..., 2])
    assert np.all(np.linalg.norm(actual[..., :2], axis=-1) >= np.linalg.norm(base[..., :2], axis=-1))
