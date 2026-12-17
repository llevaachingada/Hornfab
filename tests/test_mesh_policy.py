"""Owner mesh policy 2026-12-16: 5 mm wall (4, then existing, whichever does not fold), rear factor 3, new freestanding configs only."""
import copy

import pytest

from hornlab_search.config import MeshSettings
from hornlab_search.mesh import policy

GRID = {"family": "FREEFORM", "generator": {"name": "grid", "wall_thickness_mm": 3.0},
        "mesh": {"epw": 6.0, "rear_res_factor": 1.5}, "seed_params": {"g_x": 1.0}}
FORMULA = {"family": "R-OSSE", "mesh": {"epw": 6.0}, "seed_params": {"R": 100.0}}


def test_apply_writes_wall_and_rear_and_leaves_the_input_and_bore_alone():
    before = copy.deepcopy(GRID)
    out = policy.apply(GRID)
    assert GRID == before
    assert out["generator"]["wall_thickness_mm"] == 5.0
    assert out["mesh"] == {"epw": 6.0, "rear_res_factor": 3.0}
    assert out["seed_params"] == GRID["seed_params"]
    assert policy.deviations(out) == []
    formula = policy.apply(FORMULA)
    assert formula["seed_params"] == {"R": 100.0, "wall_thickness_mm": 5.0}
    assert policy.deviations(formula) == []


def test_old_values_are_named_in_a_warning():
    note = policy.warning(GRID)
    assert "rear_res_factor 1.5" in note and "wall" not in note      # a thinner wall is allowed
    assert "wall_thickness_mm 8" in policy.warning(policy.apply(GRID, 8.0))
    assert policy.warning(FORMULA) is not None


def test_wall_fallback_order():
    assert policy.wall_candidates(3.0) == (5.0, 4.0, 3.0)
    assert policy.wall_candidates(4.5) == (5.0, 4.5)
    assert policy.wall_candidates(8.0) == (8.0, 5.0, 4.0)


def test_fold_behind_a_tight_lip_is_counted():
    import numpy as np

    from hornlab_search.design.generators.grid import grid_outer_points
    from hornlab_search.mesh.grid_build import folded_cells

    turn = np.linspace(0.0, np.pi, 60)                      # a 4 mm radius lip on a cylinder of 50 mm radius
    rho = np.r_[np.full(40, 50.0), 54.0 - 4.0 * np.cos(turn)]
    z = np.r_[np.linspace(0.0, 60.0, 40, endpoint=False), 60.0 + 4.0 * np.sin(turn)]
    phi = np.linspace(0.0, np.pi / 2, 5)[:, None]
    inner = np.stack([rho * np.cos(phi), rho * np.sin(phi), np.broadcast_to(z, (5, z.size))], axis=-1)
    assert folded_cells(inner, grid_outer_points(inner, 3.0, check=False)) == 0
    assert folded_cells(inner, grid_outer_points(inner, 8.0, check=False)) > 0


@pytest.mark.parametrize("extra", [{"brief": {"mounting": {"plan_type": 1}}}, {"family": "MEH"}, {"family": "STEP"}])
def test_other_routes_are_untouched(extra):
    raw = {**copy.deepcopy(GRID), **extra}
    assert policy.apply(raw) == raw and policy.warning(raw) is None


def test_historical_absent_key_default_is_unchanged():
    assert MeshSettings.__dataclass_fields__["rear_res_factor"].default == 1.0


def test_routine_frequency_ceiling_only_flags_higher_screens():
    ok = policy.apply(GRID)
    ok["solve"] = {"screen_grid": {"freqs_hz": [250.0, 12699.0]}}
    assert policy.deviations(ok) == []
    ok["solve"]["screen_grid"]["freqs_hz"].append(18000.0)
    assert "18000" in policy.deviations(ok)[0]
