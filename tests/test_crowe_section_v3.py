"""CPU contracts for the section v3 family (frozen v2 + junction + diagonal overlay).

No mesher, GPU, solver or git operation is used.  The v3 kernel re-exports the
frozen v2 swept-panel base; these tests pin exact neutral replay, the two v3
mechanisms, the source/return guards, the digest and the search contract, and
the owner 500 mm overall-width limit.
"""
from __future__ import annotations

import copy
import math
from pathlib import Path

import numpy as np
import pytest

from conftest import REPO
from hornlab_search.config import load_config
from hornlab_search.design.space import Bound
from hornlab_search.design.generators import _crowe_section_v2 as k2
from hornlab_search.design.generators import _crowe_section_v3 as k3
from hornlab_search.design.generators import rolled_family as rf
from hornlab_search.design.generators import rolled_family_section_v3 as rf3
from hornlab_search.design.generators.registry import GeneratorError
from hornlab_search.objective.replay import brief_content_hash

DIR = REPO / "examples/typologies/rolled_family_2026-12-12"
V2_CONTROL = REPO / "examples/typologies/rolled_family_2026-11-15/rf__section_control_v7.yaml"
BRIEF_CONTENT_ID = "b0545be15d35766f3158dcfc6b5fbdd4028b25cdf954c79428e6e785ac22b067"
CONFIGS = ("section_v3_417x203_neutral", "section_v3_420x240_j16",
           "section_v3_420x240_j24", "section_v3_420x240_j32",
           "section_v3_470x270_diag", "section_v3_495x310_crown")


def load(name):
    return load_config(DIR / f"{name}.yaml")


def bounds(cfg):
    return {str(k): Bound(lo=float(b["lo"]), hi=float(b["hi"]),
                          search=bool(b.get("search", True)), log=bool(b.get("log", False)))
            for k, b in cfg.bounds_raw.items()}


def shape_of(cfg, overrides=None):
    shape = {k[2:]: float(v) for k, v in cfg.seed_params.items() if k.startswith("g_")}
    shape.update({k: float(cfg.generator[k]) for k in ("n_phi", "n_s", "wall_thickness_mm")})
    if overrides:
        shape.update({k: float(v) for k, v in overrides.items()})
    return shape


def block_of(cfg, overrides=None):
    knobs = dict(cfg.seed_params)
    if overrides:
        knobs.update({f"g_{k}": v for k, v in overrides.items()})
    return rf3.design_params(cfg.generator, knobs, cfg.brief)["grid"]


def resolve(cfg, overrides=None):
    return rf3.resolve_grid(block_of(cfg, overrides), cfg.brief)


def rho(pts):
    return np.hypot(pts[..., 0], pts[..., 1])


def surface(shape, brief, stations, phis):
    return k3._evaluate(shape, brief["driver"], stations, phis, k3._sweep(shape, brief["driver"]))


def test_neutral_is_bit_identical_to_frozen_v2():
    cfg3 = load("section_v3_417x203_neutral")
    cfg2 = load_config(V2_CONTROL)
    g3 = resolve(cfg3)
    g2 = rf.resolve_grid(rf.design_params(cfg2.generator, cfg2.seed_params, cfg2.brief)["grid"],
                         cfg2.brief)
    for key in ("inner_points", "outer_points"):
        np.testing.assert_array_equal(g3[key], g2[key])
    # The continuous law, not only the stored grid, must replay exactly.
    s3, s2 = shape_of(cfg3), shape_of(cfg2)
    s2 = {k: s2[k] for k in k2.SHAPE_KEYS}
    stations = np.linspace(0.0, 1.0, 97)
    phis = np.array([0.0, 0.2, math.pi/4, 1.1, math.pi/2])
    p3 = surface(s3, cfg3.brief, stations, phis)
    p2 = k2._evaluate(s2, cfg2.brief["driver"], stations, phis,
                      k2._sweep(s2, cfg2.brief["driver"]))
    assert float(np.max(np.abs(p3-p2))) <= 1e-12


def test_junction_power_changes_the_junction_not_the_axes():
    rows = {}
    for name in ("section_v3_420x240_j16", "section_v3_420x240_j24",
                 "section_v3_420x240_j32"):
        cfg = load(name)
        shape = shape_of(cfg)
        rows[shape["junction_power"]] = surface(shape, cfg.brief,
                                                np.linspace(0.0, 1.0, 513),
                                                np.array([0.0, math.pi/4, math.pi/2]))
    p16, p24, p32 = rows[16.0], rows[24.0], rows[32.0]
    # V axis is invariant to the p-norm; the H wall changes only at the 2e-5 mm
    # level because the rounded-join term never reaches exactly zero there.
    np.testing.assert_array_equal(p16[2], p32[2])
    assert float(np.max(np.abs(p16[0]-p32[0]))) < 3e-5
    # The diagonal junction is live and ordered.
    assert float(np.max(np.abs(p16[1]-p32[1]))) > 0.2
    vals = {}
    cfg = load("section_v3_420x240_j32")
    s = np.linspace(0.0, 1.0, 40001)
    for p in (16.0, 24.0, 32.0):
        shape = shape_of(cfg, {"junction_power": p})
        curve = surface(shape, cfg.brief, s, np.array([math.pi/4]))[0]
        z, r = curve[:, 2], np.hypot(curve[:, 0], curve[:, 1])
        j = int(np.argmax(z >= 15.0))
        t = (15.0-z[j-1])/(z[j]-z[j-1])
        vals[p] = float(r[j-1]+t*(r[j]-r[j-1]))
    assert vals[16.0] < vals[24.0] < vals[32.0]
    assert vals[16.0] == pytest.approx(26.2704, abs=2e-3)
    assert vals[24.0] == pytest.approx(26.5929, abs=2e-3)
    assert vals[32.0] == pytest.approx(26.7326, abs=2e-3)


def test_diagonal_is_zero_on_axes_and_max_on_the_diagonal():
    cfg = load("section_v3_470x270_diag")
    sh = shape_of(cfg)
    sh0 = {**sh, "diagonal_expansion_mm": 0.0}
    stations = np.linspace(0.0, 1.0, 8193)
    phis = np.linspace(0.0, math.pi/2, 65)
    p = surface(sh, cfg.brief, stations, phis)
    p0 = surface(sh0, cfg.brief, stations, phis)
    d = rho(p)-rho(p0)
    np.testing.assert_array_equal(d[0], 0.0)       # H axis
    np.testing.assert_array_equal(d[-1], 0.0)      # V axis
    assert float(d[32].max()) == pytest.approx(4.0, abs=1e-6)
    assert float(d[16].max()) > 0.0                # 22.5 deg is expanded
    assert float(d[32].max()) > float(d[16].max())
    # The maximum over azimuth at the peak station is exactly the diagonal.
    k = int(np.argmax(d[32]))
    assert int(np.argmax(d[:, k])) == 32
    # Zero at the end of the throat blend and on every returned station.
    ds, v, joint, pivot, crown, real_start = k3._sweep(sh, cfg.brief["driver"])
    zv = k3.PchipInterpolator(ds, v, axis=0)(stations)[:, 1]
    beyond = zv >= sh["throat_blend_mm"]
    assert np.all(d[:, beyond] == 0.0)
    # The returned edges are identical to neutral, not merely close.
    np.testing.assert_array_equal(p[:, beyond], p0[:, beyond])


def test_no_passage_constriction_and_source_round():
    for name in CONFIGS:
        cfg = load(name)
        g = resolve(cfg)
        pts = g["inner_points"]
        sh = g["meta"]["shape"]
        stations = np.asarray(g["meta"]["stations"], float)
        # exact round source and 2 deg tangent
        src = k3.surface_at(sh, cfg.brief["driver"], [0.0, 1e-7],
                            np.linspace(0.0, math.pi/2, 9))
        np.testing.assert_allclose(np.hypot(src[:, 0, 0], src[:, 0, 1]),
                                   cfg.brief["driver"]["exit_radius_mm"], atol=1e-9)
        slope = (np.hypot(src[:, 1, 0], src[:, 1, 1]) -
                 np.hypot(src[:, 0, 0], src[:, 0, 1]))/(src[:, 1, 2]-src[:, 0, 2])
        np.testing.assert_allclose(slope, math.tan(math.radians(
            cfg.brief["driver"]["exit_angle_deg"])), atol=1e-7)
        rf3._source_check(sh, cfg.brief["driver"])
        # passage minimum and transverse-area proxy are monotone on the forward branch
        fwd = int(np.argmax(pts[pts.shape[0]//2, :, 2]))+1
        rr = rho(pts)[:, :fwd]
        minr = rr.min(axis=0)
        assert np.min(np.diff(minr)) >= -1e-6
        dphi = (math.pi/2)/max(rr.shape[0]-1, 1)
        w = np.ones(rr.shape[0]); w[0] = w[-1] = 0.5
        area = 0.5*dphi*(w[:, None]*rr**2).sum(axis=0)
        # The minimum wall radius is the strict passage criterion.  The area
        # proxy allows a 2e-4 relative ripple (the directed depth-235 diag seed
        # measures a converged 1.3e-4 ripple; a 1e-9 bound would call numerical
        # shape redistribution a constriction).
        assert np.min(np.diff(area)) >= -2e-4*max(float(area[-1]), 1.0)


def test_crown_is_preserved_and_returned_edges_are_untouched():
    cfg = load("section_v3_495x310_crown")
    stations = np.linspace(0.0, 1.0, 257)
    phis = np.array([0.0, math.pi/4, math.pi/2])
    sh40, sh0 = shape_of(cfg), shape_of(cfg, {"crown_mm": 0.0})
    p40 = surface(sh40, cfg.brief, stations, phis)
    p0 = surface(sh0, cfg.brief, stations, phis)
    # The crown is a cheek mechanism: both axes are unchanged, the diagonal is not.
    assert float(np.max(np.abs(p40[0]-p0[0]))) < 1e-7       # H: only the 2e-8 p-norm term
    np.testing.assert_array_equal(p40[2], p0[2])           # V exact
    assert float(np.max(np.abs(p40[1]-p0[1]))) > 5.0
    # A diagonal overlay at fixed crown does not touch the returned attachment.
    cfgd = load("section_v3_470x270_diag")
    gd = resolve(cfgd)
    gn = resolve(cfgd, {"diagonal_expansion_mm": 0.0})
    sh = gd["meta"]["shape"]
    st = np.asarray(gd["meta"]["stations"], float)
    ds, v, joint, pivot, crown, real_start = k3._sweep(sh, cfgd.brief["driver"])
    zv = k3.PchipInterpolator(ds, v, axis=0)(st)[:, 1]
    beyond = zv >= sh["throat_blend_mm"]
    np.testing.assert_array_equal(gd["inner_points"][:, beyond], gn["inner_points"][:, beyond])
    np.testing.assert_array_equal(gd["outer_points"][:, beyond], gn["outer_points"][:, beyond])


def test_digest_and_saved_recipe_replay_are_guarded():
    cfg = load("section_v3_417x203_neutral")
    block = block_of(cfg)
    assert block["rows"]["schema"] == rf3.SCHEMA
    assert len(block["rows"]["implementation_sha256"]) == 64
    rf3.validate_grid_params(block)
    assert rf3.is_family_spec(cfg.generator)
    assert not rf.is_family_spec(cfg.generator)          # v2 does not dispatch v3
    first = rf3.resolve_grid(block, cfg.brief)
    replay = rf3.resolve_grid(copy.deepcopy(block), cfg.brief)
    np.testing.assert_array_equal(first["inner_points"], replay["inner_points"])
    for key, value in (("schema", "wrong"), ("implementation_sha256", "0"*64)):
        bad = copy.deepcopy(block)
        bad["rows"][key] = value
        with pytest.raises(GeneratorError):
            rf3.resolve_grid(bad, cfg.brief)
    bad = copy.deepcopy(block)
    bad["rows"]["driver"]["exit_radius_mm"] += 1.0
    with pytest.raises(GeneratorError):
        rf3.resolve_grid(bad, cfg.brief)
    # v2 is untouched and still replays its own saved recipe.
    cfg2 = load_config(V2_CONTROL)
    rf.resolve_grid(rf.design_params(cfg2.generator, cfg2.seed_params, cfg2.brief)["grid"],
                    cfg2.brief)


def test_search_contract_accepts_every_config_and_rejects_dormant_or_clipped_boxes():
    from hornlab_search.design.space import DesignSpace
    for name in CONFIGS:
        cfg = load(name)
        b = bounds(cfg)
        rf3.validate_search_config(cfg.generator, cfg.seed_params, b, cfg.brief)
        assert any(x.search for x in b.values()), "the search runner refuses zero free dimensions"
        assert brief_content_hash(cfg.brief) == BRIEF_CONTENT_ID
        # The shared family registry must dispatch this kind to the v3 wrapper, and
        # the seed must materialize through the ordinary search space path.
        space = DesignSpace.from_config(cfg)
        assert "grid" in space.seed.params
        assert set(space.keys()) in ({"g_depth_mm", "g_h_depth_scale", "g_crown_mm"},
                                     {"g_depth_mm", "g_h_depth_scale"})
    cfg = load("section_v3_470x270_diag")
    seed, b = dict(cfg.seed_params), bounds(cfg)
    missing = {k: v for k, v in b.items() if k != "g_diagonal_expansion_mm"}
    with pytest.raises(GeneratorError):
        rf3.validate_search_config(cfg.generator, seed, missing, cfg.brief)
    out = {**b, "g_diagonal_expansion_mm": Bound(0.0, 2.0)}
    with pytest.raises(GeneratorError):
        rf3.validate_search_config(cfg.generator, {**seed, "g_diagonal_expansion_mm": 3.0},
                                   out, cfg.brief)
    fixed = {**b, "g_width_mm": Bound(469.0, 469.0, search=False)}
    with pytest.raises(GeneratorError):
        rf3.validate_search_config(cfg.generator, seed, fixed, cfg.brief)
    logb = {**b, "g_depth_mm": Bound(225.0, 245.0, log=True)}
    with pytest.raises(GeneratorError):
        rf3.validate_search_config(cfg.generator, seed, logb, cfg.brief)
    neg = {**b, "g_diagonal_expansion_mm": Bound(-1.0, -1.0, search=False)}
    with pytest.raises(GeneratorError):
        rf3.validate_search_config(cfg.generator, {**seed, "g_diagonal_expansion_mm": -1.0},
                                   neg, cfg.brief)


def test_overall_width_never_exceeds_the_owner_500_mm_limit():
    widths = {}
    for name in CONFIGS:
        cfg = load(name)
        g = resolve(cfg)
        both = np.vstack([g["inner_points"].reshape(-1, 3), g["outer_points"].reshape(-1, 3)])
        w = 2.0*float(np.max(np.abs(both[:, 0])))
        widths[name] = w
        assert w <= 500.0, (name, w)
    # The 495 mm inner mouth fits with a 5 mm margin to the 500 mm hard limit;
    # report the exact measured extents so the margin is pinned, not assumed.
    assert widths["section_v3_495x310_crown"] == pytest.approx(494.9992, abs=5e-3)
    assert widths["section_v3_470x270_diag"] == pytest.approx(469.9979, abs=5e-3)
    # The search-box corner with the longest outer body must still fit.
    cfg = load("section_v3_495x310_crown")
    worst = resolve(cfg, {"depth_mm": 270.0, "h_depth_scale": 1.01})
    both = np.vstack([worst["inner_points"].reshape(-1, 3), worst["outer_points"].reshape(-1, 3)])
    assert 2.0*float(np.max(np.abs(both[:, 0]))) <= 500.0


def test_diagnostic_core_on_a_known_analytic_surface():
    """The diagnostic's plane-section, area and distance helpers answer a known case."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "section_v3_diag", REPO/"tools/geometry/section_v3_diagnostics.py")
    diag = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(diag)
    cfg = load("section_v3_417x203_neutral")
    g = resolve(cfg)
    inner = g["inner_points"]
    tri = diag.triangulate_grid(inner)
    segs = diag.section_segments(tri, 15.0)
    phis = np.linspace(0.0, math.pi/2, 361)
    r, hits = diag.ray_radii(segs, phis)
    assert np.isfinite(r).all()
    m = diag.section_metrics(r, phis)
    assert m["r_h_mm"] == pytest.approx(20.2035, abs=2e-3)
    assert m["r_v_mm"] == pytest.approx(18.9264, abs=2e-3)
    assert m["r_d_mm"] == pytest.approx(26.4564, abs=0.05)  # 129-station grid chord
    # exact point-to-plane distance
    pts = np.array([[0.25, 0.25, 1.5], [0.75, 0.75, -2.0]])
    plane = np.array([[[0., 0., 0.], [1., 0., 0.], [1., 1., 0.]],
                      [[0., 0., 0.], [1., 1., 0.], [0., 1., 0.]]])
    out = diag.point_to_surface(pts, plane, k=2)
    np.testing.assert_allclose(out["distance_mm"], [1.5, 2.0], atol=1e-12)
    q = diag.quality(np.array([[[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]]]))
    assert q["min_angle_deg"][0] == pytest.approx(45.0)
    assert q["aspect"][0] == pytest.approx(math.sqrt(2.0))
