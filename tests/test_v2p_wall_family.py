"""`sculpted_rosse_dir_v2p_wall_v1`: joint v2p body + distributed H/V wall corrections (G4).

Fixture: the tracked Home leader config `hyb_ab_fit.yaml` + Home steady brief (no gitignored
runs). Checks: zero-correction bitwise parity with the v2p parent, source/lip/mouth protection,
H and V station authority, the smooth azimuth weights, knob-set/tamper/amplitude refusals, and the
seed/bounds contract for the joint search.
"""
import copy
import math
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.config import load_brief, load_config
from hornlab_search.design.generators import sculpted_rosse_dir_v2p_family as V
from hornlab_search.design.generators import sculpted_rosse_dir_v2p_wall_family as W
from hornlab_search.design.generators.registry import GeneratorError

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "examples/typologies/campaign_home_2026-12-11/hyb_ab_fit.yaml"
BRIEF = ROOT / "examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml"


@pytest.fixture(scope="module")
def parent():
    cfg, brief = load_config(CFG), load_brief(BRIEF)
    v2p = V.design_params(copy.deepcopy(cfg.generator), dict(cfg.seed_params), brief)["grid"]
    return v2p, brief, V.resolve_grid(copy.deepcopy(v2p), brief), dict(cfg.seed_params)


def _block(v2p, wall=None):
    rows = copy.deepcopy(v2p["rows"])
    rows.update(type=W.KIND, schema=W.SCHEMA, implementation_sha256=W.implementation_digest())
    knobs = {**{k: float(v) for k, v in v2p["knobs"].items()}, **{k: 0.0 for k in W.KNOBS}}
    if wall:
        knobs.update(wall)
    return {"rows": rows, "knobs": knobs, "span": "quarter", "wall_thickness_mm": 3.0,
            "n_phi": 49, "n_s": 96, "size_policy": "report_only"}


def test_basis_is_c2_compact_and_unit_at_stations():
    u = np.array([0.0, 1.0, -0.1, 1.1])
    assert np.all(W._basis(u) == 0.0)
    for k, centre in enumerate(W.STATIONS):
        b = W._basis(np.array([centre]))[:, 0]
        assert b[k] == pytest.approx(1.0)
        assert np.count_nonzero(np.abs(b) > 1e-12) == 1
    h = 1e-4
    for centre in W.STATIONS:
        for t0 in (centre - W.WIDTH, centre + W.WIDTH):
            lo, hi = W._basis(np.array([t0 - h])), W._basis(np.array([t0 + h]))
            assert np.max(np.abs(hi - lo)) < 1e-5


def test_zero_correction_is_bitwise_parent(parent):
    v2p, brief, g0, _ = parent
    g = W.resolve_grid(_block(v2p), brief)
    assert np.array_equal(g["inner_points"], g0["inner_points"])
    assert np.array_equal(g["outer_points"], g0["outer_points"])


def test_planes_move_and_endpoints_are_protected(parent):
    v2p, brief, g0, _ = parent
    g = W.resolve_grid(_block(v2p, {"g_wall_h2": 3.0, "g_wall_v3": -2.0}), brief)
    I, I0 = g["inner_points"], g0["inner_points"]
    assert np.array_equal(I[:, 0], I0[:, 0])                       # source ring
    for axis in (0, 1):
        assert math.isclose(I[..., axis].max(), I0[..., axis].max(), abs_tol=1e-9)  # mouth
    peaks = np.argmax(I0[..., 2], axis=1)
    for i, pk in enumerate(peaks):                                  # lip / return untouched
        assert np.array_equal(I[i, pk:], I0[i, pk:])
    d = np.linalg.norm(I - I0, axis=-1)
    assert d[0].max() == pytest.approx(3.0, rel=0.05)               # H plane, station 0.4
    assert d[-1].max() == pytest.approx(2.0, rel=0.05)              # V plane, station 0.6
    half = I.shape[0] // 2                                         # diagonal gets the mean weight
    assert d[half].max() > 0.0


@pytest.mark.parametrize("field,value", [("schema", "x"), ("implementation_sha256", "0" * 64)])
def test_tamper_refused(parent, field, value):
    v2p, brief, _, _ = parent
    b = _block(v2p, {"g_wall_h1": 1.0})
    b["rows"][field] = value
    with pytest.raises(GeneratorError):
        W.resolve_grid(b, brief)


def test_knob_set_and_amplitude_guards(parent):
    v2p, brief, _, _ = parent
    b = _block(v2p, {"g_wall_h1": 1.0})
    b["knobs"].pop("g_wall_v4")
    with pytest.raises(GeneratorError, match="exact finite knob set"):
        W.resolve_grid(b, brief)
    b = _block(v2p, {"g_wall_h1": 9.0})
    with pytest.raises(GeneratorError, match="outside"):
        W.resolve_grid(b, brief)


def test_search_contract_needs_all_21_knobs(parent):
    v2p, brief, _, seed = parent
    spec = {"name": "grid", "seed_policy": "explicit", "span": "quarter", "wall_thickness_mm": 3.0,
            "n_phi": 49, "n_s": 96, "size_policy": "report_only", "rows": copy.deepcopy(v2p["rows"])}
    spec["rows"].update(type=W.KIND)
    full = {**seed, **{k: 0.0 for k in W.KNOBS}}
    bounds = {k: type("B", (), {"lo": -1e6, "hi": 1e6, "log": False, "search": True})() for k in full}
    W.validate_search_config(spec, full, bounds, brief)             # accepted
    with pytest.raises(GeneratorError, match="body \\+ wall knob set"):
        W.validate_search_config(spec, seed, {k: bounds[k] for k in seed}, brief)
