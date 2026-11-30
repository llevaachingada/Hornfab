"""Directional shape regressions on the frozen E6 recipe."""
from pathlib import Path

import numpy as np
import pytest
import yaml

from tools.geometry import directional_sculpt_photo_throat as photo


@pytest.fixture(scope="module")
def information():
    root = Path(__file__).resolve().parents[1]
    path = root / "examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml"
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    e6 = next(case for case in doc["cases"] if case["id"] == "E6_replay")
    return photo.preview.build(e6)[4]


def test_v_channel_is_outward_and_almost_cylindrical(information):
    h0, v0, _, channel, modify = photo.axes_and_modifier(information, "none")
    z = np.linspace(0., 68., 1001)
    correction = modify(z, v0(z), np.pi / 2)
    assert correction.min() >= -1e-8 and correction.max() > 3
    np.testing.assert_allclose(channel(np.linspace(18, 28, 31), nu=1), 0.035, atol=1e-13, rtol=0)
    np.testing.assert_array_equal(modify(z, h0(z), 0.0), 0)
    for depth in (4.0, 36.0):
        np.testing.assert_allclose(photo.endpoint(channel, depth), photo.endpoint(v0, depth),
                                   rtol=0, atol=1e-12)


def test_matching_rounded_waists_have_independent_axial_reach(information):
    z = np.array([0.0, 32.0, 100.0, 140.0, 168.0, 200.0])
    h0, v0, short, _, change_short = photo.axes_and_modifier(information, "short")
    _, _, long, _, change_long = photo.axes_and_modifier(information, "long")
    for profile in (short, long):
        np.testing.assert_allclose(photo.endpoint(profile, 32.0), [10.5, 0.0, 0.008], atol=1e-12, rtol=0)
        assert profile(32.0, nu=2) < h0(32.0, nu=2)
    delta_short, delta_long = change_short(z, h0(z), 0.0), change_long(z, h0(z), 0.0)
    assert delta_short[1] == delta_long[1]
    assert delta_short[2] == 0 and delta_long[2] == -2.2 and delta_long[3] < 0
    assert delta_long[4] == delta_long[5] == 0
    np.testing.assert_array_equal(change_short(z, v0(z), np.pi / 2), change_long(z, v0(z), np.pi / 2))
    np.testing.assert_array_equal(change_long(z, h0(z), np.pi / 4), 0)
