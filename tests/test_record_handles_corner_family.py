"""``record_handles_corner_v1``: diagonal on the corner, five places, mouth edge in / out. Tracked fixtures only, CPU only."""
import copy
from pathlib import Path
from types import SimpleNamespace as N

import numpy as np
import pytest

from hornlab_search.config import load_brief, load_config
from hornlab_search.design.generators import (grid, record_handles_corner_family as R, record_handles_family as W,
                                              record_handles_lip_family as L, sculpted_rosse_dir_v2p_family as V)
from hornlab_search.design.generators.registry import GeneratorError
from tools import handle_lines as HL
from tools.horn_sections import check

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "examples/typologies/campaign_home_2026-12-11/hyb_ab_fit.yaml"
BRIEF = ROOT / "examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml"
ZERO = {k: 0.0 for k in R.KNOBS}


@pytest.fixture(scope="module")
def host():
    cfg, brief = load_config(CFG), load_brief(BRIEF)
    g = V.resolve_grid(V.design_params(copy.deepcopy(cfg.generator), dict(cfg.seed_params), brief)["grid"], brief)
    spec = R.spec_from_points(g["inner_points"], host_id="fixture", wall_thickness_mm=3.0, outer_offset="grid",
                              source_auto_angle_deg=g["meta"]["source_auto_angle_deg"])
    return spec, brief, g["inner_points"]


def _inner(host, **knobs):
    b = R.design_params(host[0], {**ZERO, **knobs}, host[1])["grid"]
    return R.resolve_grid(b, host[1])["inner_points"]


def test_zero_is_the_host_bit_for_bit(host):
    b = R.design_params(host[0], ZERO, host[1])["grid"]
    g = R.resolve_grid(b, host[1])
    assert np.array_equal(g["inner_points"], host[2])
    assert np.array_equal(g["outer_points"], grid.grid_outer_points(host[2], 3.0))


def test_blend_matches_the_calculator_and_the_old_law_at_45():
    phi = np.linspace(0, np.pi / 2, 91)
    assert R.azimuth(phi, 34.0) == pytest.approx(HL.weights(phi, 3, 34.0))
    assert R.azimuth(phi, 45.0) == pytest.approx(W.azimuth(phi))
    assert R.corner_along([0, .2, .5, 1], 34.0) == pytest.approx(HL.corner_along([0, .2, .5, 1], 34.0))


def test_one_unit_is_one_millimetre_at_the_handle(host):
    assert R.basis(np.linspace(0, 1, 20001)).max(0) == pytest.approx(np.ones(5))
    for key, row in (("g_h3", 0), ("g_v5", -1)):
        moved = np.linalg.norm(_inner(host, **{key: 4.0}) - host[2], axis=-1)
        assert moved[row].max() == pytest.approx(4.0, abs=0.05) and moved.argmax() // moved.shape[1] == row % len(moved)


def test_the_diagonal_handle_peaks_on_the_corner_not_at_45(host):
    corner = host[0]["rows"]["corner_deg"]
    assert corner == pytest.approx(R.mouth_corner(host[2])) and corner < 40
    d = R.displacement(host[2], {**ZERO, "g_d5": 1.0}, R.KNOTS, corner)
    k = np.unravel_index(d.argmax(), d.shape)[0]
    assert np.linspace(0, 90, len(host[2]))[k] == pytest.approx(corner, abs=2.0)


@pytest.mark.parametrize("key,row,axis", [("g_oh", 0, 0), ("g_ov", -1, 1), ("g_lh", 0, 2), ("g_lv", -1, 2)])
@pytest.mark.parametrize("mm", [-15.0, 15.0])
def test_edge_handles_move_the_lip_as_one_piece_along_one_axis(host, key, row, axis, mm):
    p, q = host[2], _inner(host, **{key: mm})
    j = int(p[row, :, 2].argmax())
    want = np.zeros(3)
    want[axis] = mm
    assert np.allclose((q - p)[row, j:], want, atol=1e-9)
    assert np.array_equal(q[:, 0], p[:, 0]) and np.abs((q - p)[-1 if row == 0 else 0]).max() < 1e-9


def test_front_edge_alone_equals_the_lip_family_when_the_corner_is_45(host):
    k = {"g_lh": 6.0, "g_ld": -9.0, "g_lv": 4.0}
    old = L.move_front_edge(host[2], k)
    assert np.allclose(R.move_edge(host[2], {**ZERO, **k}, 45.0), old, atol=1e-12)


def test_wall_stays_on_its_mirror_planes_and_random_shapes_build(host):
    rng = np.random.default_rng(3)
    lim = {k: 3.0 + 3.0 * int(k[3]) if k[3].isdigit() else 20.0 for k in R.KNOBS}
    built = 0
    for _ in range(12):
        try:
            q = _inner(host, **{k: float(rng.uniform(-v, v)) for k, v in lim.items()})
        except GeneratorError:
            continue
        built += 1
        assert np.all(q[0, :, 1] == 0) and np.all(q[-1, :, 0] == 0) and np.isfinite(q).all()
        check(q)
    assert built >= 9


def test_production_dispatch_and_search_validation(host):
    b = R.design_params(host[0], {**ZERO, "g_od": 5.0}, host[1])["grid"]
    grid.validate_grid_params(copy.deepcopy(b))
    assert R.is_family_spec(b) and not W.is_family_spec(b) and not L.is_family_spec(b)
    R.validate_search_config(host[0], ZERO, {k: N(log=False, lo=-3.0, hi=3.0) for k in R.KNOBS}, host[1])
    with pytest.raises(GeneratorError):
        R.validate_search_config(host[0], ZERO, {k: N(log=False, lo=1.0, hi=3.0) for k in R.KNOBS}, host[1])


@pytest.mark.parametrize("field", ["implementation_sha256", "host_sha256", "schema"])
def test_tampered_recipe_is_refused(host, field):
    b = R.design_params(host[0], ZERO, host[1])["grid"]
    b["rows"][field] = "0" * 64
    with pytest.raises(GeneratorError):
        R.resolve_grid(b, host[1])


def test_wrong_knobs_corner_and_limits_are_refused(host):
    for bad in ({**ZERO, "g_h1": 40.1}, {**ZERO, "g_ld": 120.5}, {**ZERO, "g_oh": 60.5}, {k: 0.0 for k in L.KNOBS}):
        with pytest.raises(GeneratorError):
            R.design_params(host[0], bad, host[1])
    spec = copy.deepcopy(host[0])
    spec["rows"]["corner_deg"] = 85.0
    with pytest.raises(GeneratorError, match="corner_deg"):
        R.design_params(spec, ZERO, host[1])


def test_adding_this_family_left_the_two_older_digests_alone():
    """Saved recipes of ledger L4 to L26 are bound to these bytes."""
    assert W.implementation_digest().startswith("ecc781db80131534")
    assert L.implementation_digest().startswith("0867750c760bd912")
