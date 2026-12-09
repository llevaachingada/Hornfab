"""The owner's home goal: a constant angle inside the window beats one that wanders inside it."""
from types import SimpleNamespace

import numpy as np
import pytest

from hornlab_search.explorer import query as Q

F = np.geomspace(700, 8000, 24)
FLAT = np.ones(len(F))
WANDER = np.where(np.arange(len(F)) % 2, 5.0, -5.0)


def snapshot(beams, freqs=F, sizes=None):
    n = len(beams)
    grid = {"freqs": freqs, "rows": np.arange(n), "bw_h": np.array([h for h, _ in beams]), "bw_v": np.array([v for _, v in beams])}
    s = SimpleNamespace(obs=[{"key": str(i), "family": "X"} for i in range(n)], grids={"g": grid},
                        _cols={k: np.full(n, np.nan) for k in Q.SORT_KEYS})
    for j, k in enumerate(("width_mm", "height_mm", "depth_mm")):
        s._cols[k] = np.array([(sizes or [(500, 390, 280)] * n)[i][j] for i in range(n)], float)
    s.home = Q.Snapshot._home_goal(s)
    return s


def test_any_constant_angle_in_the_window_ties_and_wandering_loses():
    fit = snapshot([(80 * FLAT, 50 * FLAT), (76 * FLAT, 46 * FLAT), (80 * FLAT, 50 + WANDER), (80 + WANDER, 50 * FLAT)])._cols["home_fit_deg"]
    assert fit[0] == pytest.approx(0, abs=1e-9) and fit[1] == pytest.approx(0, abs=1e-9)
    assert fit[2] == pytest.approx(5, abs=0.1)
    assert fit[3] == pytest.approx(fit[2], abs=0.1)                       # H and V count the same


def test_a_constant_angle_outside_the_window_pays_the_distance():
    fit = snapshot([(70 * FLAT, 50 * FLAT), (80 * FLAT, 60 * FLAT)])._cols["home_fit_deg"]
    assert fit == pytest.approx([5, 5])


def test_vertical_may_widen_below_the_knee():
    v = np.where(F < 1500, 95.0, 50.0)
    s = snapshot([(80 * FLAT, v)])
    assert s._cols["home_fit_deg"][0] == pytest.approx(0, abs=1e-9) and s.home["v_900"][0] == 95


def test_a_grid_that_misses_the_band_is_unranked():
    f = np.geomspace(1000, 8000, 20)
    assert np.isnan(snapshot([(80 * np.ones(20), 50 * np.ones(20))], f)._cols["home_fit_deg"]).all()


def test_near_copies_fold_into_the_better_ranked_one():
    s = snapshot([(80 * FLAT, 50 * FLAT), (81 * FLAT, 51 * FLAT), (80 * FLAT, 50 * FLAT)],
                 sizes=[(500, 390, 280), (505, 392, 284), (400, 330, 250)])
    assert Q._one_per_kind(s, np.array([1, 0, 2])).tolist() == [1, 2]
