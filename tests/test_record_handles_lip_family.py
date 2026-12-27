"""``record_handles_lip_v1``: wall handles plus front-edge handles. Tracked fixtures only, CPU only."""
import copy
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.config import load_brief, load_config
from hornlab_search.design.generators import grid, record_handles_family as W, record_handles_lip_family as R
from hornlab_search.design.generators import sculpted_rosse_dir_v2p_family as V
from hornlab_search.design.generators.registry import GeneratorError

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "examples/typologies/campaign_home_2026-12-11/hyb_ab_fit.yaml"
BRIEF = ROOT / "examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml"
ZERO = {k: 0.0 for k in R.KNOBS}


@pytest.fixture(scope="module")
def host():
    cfg, brief = load_config(CFG), load_brief(BRIEF)
    g = V.resolve_grid(V.design_params(copy.deepcopy(cfg.generator), dict(cfg.seed_params), brief)["grid"], brief)
    kw = dict(host_id="fixture", wall_thickness_mm=3.0, source_auto_angle_deg=g["meta"]["source_auto_angle_deg"],
              outer_offset="normal")
    return R.spec_from_points(g["inner_points"], **kw), brief, g, W.spec_from_points(g["inner_points"], **kw)


def _block(host, **knobs):
    return R.design_params(host[0], {**ZERO, **knobs}, host[1])["grid"]


def test_zero_is_the_host_bit_for_bit(host):
    g = R.resolve_grid(_block(host), host[1])
    assert np.array_equal(g["inner_points"], host[2]["inner_points"])
    assert np.array_equal(g["outer_points"], host[2]["outer_points"])


def test_without_front_edge_movement_it_equals_the_wall_handle_family(host):
    k = {"g_h1": -1.5, "g_d3": 2.0, "g_v4": 1.0}
    old = W.resolve_grid(W.design_params(host[3], {**{n: 0.0 for n in W.KNOBS}, **k}, host[1])["grid"], host[1])
    assert np.array_equal(R.resolve_grid(_block(host, **k), host[1])["inner_points"], old["inner_points"])


def test_shift_law_is_flat_at_both_ends_and_its_rate_is_its_derivative():
    x = np.linspace(0, 1, 2001)
    s, rate = R.shift_law(x)
    assert np.all(s[x <= R.RAMP[0]] == 0) and s[-1] == pytest.approx(1.0) and rate[0] == rate[-1] == 0
    assert np.allclose(np.gradient(s, x)[1:-1], rate[1:-1], atol=1e-4) and np.all(np.diff(s) >= 0)


@pytest.mark.parametrize("key,row", [("g_lh", 0), ("g_ld", 24), ("g_lv", -1)])
@pytest.mark.parametrize("mm", [-20.0, 20.0])
def test_a_front_edge_handle_moves_its_own_edge_and_keeps_width_driver_and_roll(host, key, row, mm):
    p = host[2]["inner_points"]
    q = R.resolve_grid(_block(host, **{key: mm}), host[1])["inner_points"]
    assert np.array_equal(q[..., :2], p[..., :2]) and np.array_equal(q[:, 0], p[:, 0])
    moved = q[:, :, 2] - p[:, :, 2]
    j = int(p[row, :, 2].argmax())
    assert np.allclose(moved[row, j:], mm) and int(q[row, :, 2].argmax()) == j
    others = {0: (24, -1), 24: (0, -1), -1: (0, 24)}[row]
    assert np.abs(moved[list(others)]).max() < 1e-9


def test_too_much_movement_is_refused(host):
    with pytest.raises(GeneratorError, match="too far"):
        R.design_params(host[0], {**ZERO, "g_lh": -115.0}, host[1])


def test_production_dispatch_and_search_seed_away_from_zero(host):
    from types import SimpleNamespace as N
    b = _block(host, g_ld=-10.0)
    grid.validate_grid_params(copy.deepcopy(b))
    assert R.is_family_spec(b) and not W.is_family_spec(b)
    seed = {**ZERO, "g_ld": -20.0}
    R.validate_search_config(host[0], seed, {k: N(log=False, lo=v - 5, hi=v + 5) for k, v in seed.items()}, host[1])


@pytest.mark.parametrize("field", ["implementation_sha256", "host_sha256", "schema"])
def test_tampered_recipe_is_refused(host, field):
    b = _block(host)
    b["rows"][field] = "0" * 64
    with pytest.raises(GeneratorError):
        R.resolve_grid(b, host[1])


def test_wrong_knobs_and_limits_are_refused(host):
    for bad in ({**ZERO, "g_h1": 12.1}, {**ZERO, "g_ld": 120.5}, {k: 0.0 for k in W.KNOBS}, {**ZERO, "g_x": 0.0}):
        with pytest.raises(GeneratorError):
            R.design_params(host[0], bad, host[1])
