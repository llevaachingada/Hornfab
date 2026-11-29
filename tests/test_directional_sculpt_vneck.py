"""Regress the isolated V neck and the actual frozen E6 test cases."""
from pathlib import Path

import numpy as np
import pytest
import yaml
from scipy.interpolate import CubicSpline

from tools.geometry import directional_sculpt_vneck as trial

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def e6():
    bank = ROOT / "examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml"
    cases = yaml.safe_load(bank.read_text(encoding="utf-8"))["cases"]
    _, inner, outer, psi, info, join, _ = trial.preview.build(
        next(case for case in cases if case["id"] == "E6_replay"))
    return inner, outer, psi, info, join


@pytest.mark.parametrize("neck,end", trial.CASES.values())
def test_v_neck_preserves_source_diagonals_and_downstream(e6, neck, end):
    base, rear, psi, info, join = e6
    inner, forward, _ = trial.neck_rows(base, psi, info, join, 18, 2, neck, end)
    outer = trial.preview.prior.grid.grid_outer_points(inner, 3, check=False)
    np.testing.assert_array_equal(inner[:, 0], base[:, 0])
    unchanged = psi <= np.radians(trial.ONSET_DEG)
    np.testing.assert_array_equal(inner[unchanged], base[unchanged])
    np.testing.assert_array_equal(outer[unchanged], rear[unchanged])
    unchanged = base[..., 2] >= end
    np.testing.assert_array_equal(inner[unchanged], base[unchanged])
    np.testing.assert_array_equal(outer[:, join:], rear[:, join:])
    z, r = forward[-1]
    cone = z <= neck
    np.testing.assert_allclose(r[cone], 18 + z[cone] * np.tan(np.radians(2)), atol=1e-13, rtol=0)
    assert np.min(np.diff(r[z <= end])) > 0
    assert np.max(np.linalg.norm(inner - base, axis=-1)) > 1.0


def test_v_shoulder_matches_both_ends_through_second_derivative(e6):
    _, _, _, info, _ = e6
    z, r = info[-1]["dense_forward"]
    base = CubicSpline(z, r)
    neck, end = trial.CASES["V21"]
    slope = np.tan(np.radians(2))
    segment = trial.neck_curve(base, 18, slope, neck, end)
    np.testing.assert_allclose([segment(neck, nu=j) for j in range(3)],
                               [18 + neck * slope, slope, 0], atol=1e-13, rtol=0)
    np.testing.assert_allclose([segment(end, nu=j) for j in range(3)],
                               [base(end, nu=j) for j in range(3)], atol=1e-13, rtol=0)
