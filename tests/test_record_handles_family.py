"""``record_handles_v1``: spline handles on a frozen host. Tracked fixtures only, CPU only."""
import copy
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.config import load_brief, load_config
from hornlab_search.design.generators import grid, record_handles_family as R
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
    spec = R.spec_from_points(g["inner_points"], host_id="fixture", wall_thickness_mm=3.0,
                              source_auto_angle_deg=g["meta"]["source_auto_angle_deg"], outer_offset="normal")
    return spec, brief, g


def _block(host, **knobs):
    return R.design_params(host[0], {**ZERO, **knobs}, host[1])["grid"]


def test_zero_is_the_host_bit_for_bit(host):
    g = R.resolve_grid(_block(host), host[1])
    assert np.array_equal(g["inner_points"], host[2]["inner_points"])
    assert np.array_equal(g["outer_points"], host[2]["outer_points"])


def test_basis_is_smooth_and_pinned_and_azimuth_sums_to_one():
    for end, side in ((R.KNOTS[0], 1), (R.KNOTS[-1], -1)):
        assert np.all(R.basis(np.array([end])) == 0)
        assert np.abs(R.basis(np.array([end + side * 1e-3]))).max() < 1e-3        # cubic contact: C2
    assert R.basis(np.linspace(0, 1, 501)).max() < 1.0
    w = R.azimuth(np.linspace(0, np.pi / 2, 5))
    assert np.allclose(w.sum(-1), 1) and np.allclose(w[[0, 2, 4]], np.eye(3), atol=1e-12)


@pytest.mark.parametrize("key,row", [("g_h2", 0), ("g_d3", 24), ("g_v1", -1)])
def test_a_handle_moves_its_own_wall_outward_and_leaves_driver_and_lip(host, key, row):
    p = host[2]["inner_points"]
    q = R.resolve_grid(_block(host, **{key: 3.0}), host[1])["inner_points"]
    move = np.linalg.norm(q - p, axis=-1)
    assert 1.0 < move[row].max() <= 3.0 + 1e-9
    i = int(move[row].argmax())
    assert np.linalg.norm(q[row, i, :2]) > np.linalg.norm(p[row, i, :2])
    assert np.array_equal(q[:, :3], p[:, :3]) and np.array_equal(q[:, -3:], p[:, -3:])
    assert np.all(q[0, :, 1] == 0) and np.all(q[-1, :, 0] == 0)


def test_random_settings_to_the_search_limit_are_valid(host):
    rng = np.random.default_rng(0)
    for _ in range(12):
        R.design_params(host[0], dict(zip(R.KNOBS, rng.uniform(-6, 6, 12).tolist())), host[1])


def test_production_dispatch_reaches_the_family(host):
    b = _block(host, g_h1=-1.0)
    grid.validate_grid_params(copy.deepcopy(b))
    assert R.implementation_digest() == b["rows"]["implementation_sha256"]


@pytest.mark.parametrize("field", ["implementation_sha256", "host_sha256", "schema"])
def test_tampered_recipe_is_refused(host, field):
    b = _block(host)
    b["rows"][field] = "0" * 64
    with pytest.raises(GeneratorError):
        R.resolve_grid(b, host[1])


def test_moved_points_wrong_knobs_and_oversize_handles_are_refused(host):
    b = _block(host)
    b["rows"]["points"][5][5][0] += 1e-6
    with pytest.raises(GeneratorError, match="digest"):
        R.resolve_grid(b, host[1])
    for bad in ({**ZERO, "g_h1": 8.1}, {k: 0.0 for k in R.KNOBS[1:]}, {**ZERO, "g_x": 0.0}):
        with pytest.raises(GeneratorError):
            R.design_params(host[0], bad, host[1])


def test_size_is_reported_and_never_refused(host):
    big = copy.deepcopy(host[0])
    p = np.asarray(big["rows"]["points"]) * 1.4
    spec = R.spec_from_points(p, host_id="oversize", wall_thickness_mm=3.0, source_auto_angle_deg=2.0, outer_offset="normal")
    out = R.resolve_grid(R.design_params(spec, ZERO, host[1])["grid"], host[1])
    assert out["meta"]["mouth_w_mm"] > host[1]["envelope"]["max_mouth_w_mm"]
