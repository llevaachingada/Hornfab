"""Throat mismatch experiment (load_match.py): formula, scale and missing-data behaviour. CPU only."""
import importlib.util
from pathlib import Path
import numpy as np
import pytest
p = Path(__file__).resolve().parents[1]/"docs/evidence/reference_speaker_2026-12-14/scripts/load_match.py"
s = importlib.util.spec_from_file_location("load_match", p); M = importlib.util.module_from_spec(s); s.loader.exec_module(M)
F = np.geomspace(250, 12699, 21)


@pytest.mark.parametrize("z,m", [(1, 0), (0, 1), (.5, 1/9), (.5+1j, 5/13), (.5-1j, 5/13), (2, 1/9)])
def test_formula_and_constant_load_is_grid_and_emphasis_independent(z, m):
    for f in (F, np.geomspace(600, 6000, 7)):
        for g in (0., 2.):
            assert M.cost(f, np.full(len(f), z, complex), gain=g) == (pytest.approx(m), "ok")


def test_missing_invalid_and_uncovered_get_the_worst_cost():
    z = np.ones(21, complex); bad = z.copy(); bad[3] = np.nan
    assert M.cost(F, None) == (1., "missing") and M.cost(F, bad) == (1., "invalid")
    assert M.cost(F[F > 700], z[F > 700]) == (1., "uncovered")


def test_better_load_above_half_still_pays_and_x18_frequencies_are_mapped():
    a, b = (M.cost(F, np.full(21, r, complex))[0] for r in (.5, .8))
    assert b < a
    assert M.physical([1000*12.7/18], "home_handoff_16k_r4v50_x18")[0] == pytest.approx(1000)
    assert M.physical([1000], "home_nest_load_12699_w10_v60_v1")[0] == 1000


def test_emphasis_weights_the_crossover():
    z = np.where(F < 1600, .2, 1).astype(complex)
    assert M.cost(F, z, gain=2.)[0] > M.cost(F, z)[0]
