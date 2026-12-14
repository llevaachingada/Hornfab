"""CPU contracts for the versioned rolled-rect v2 kernel and family.

Focused offline checks (no mesher, no solver, no GPU, no git).  Run with the project
thread caps::

    $env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; `
    $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
    .venv\\Scripts\\python.exe -m pytest tests/test_rolled_rect_v2.py -q -p no:cacheprovider

The same module is a standalone CPU audit of every owned seed config::

    .venv\\Scripts\\python.exe tests/test_rolled_rect_v2.py

It prints realized extents, a sizing-chain DOF estimate (not a mesh), the minimum wall
gap, the source tangent error and any generator refusal.
"""
from __future__ import annotations

import copy
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.config import load_config
from hornlab_search.design.space import Bound
from hornlab_search.design.generators import _rolled_rect_v1 as v1
from hornlab_search.design.generators import _rolled_rect_v2 as v2
from hornlab_search.design.generators import grid
from hornlab_search.design.generators import rolled_family as v1_family
from hornlab_search.design.generators import rolled_family_rect_v2 as rf
from hornlab_search.design.generators.registry import GeneratorError

REPO = Path(__file__).resolve().parents[1]
CONFIG_DIR = REPO/"examples/typologies/rolled_family_2026-12-12"


def config_paths():
    paths = sorted(CONFIG_DIR.glob("rect_*.yaml"))
    assert len(paths) == 11, [p.name for p in paths]
    return paths


def bounds_of(cfg):
    return {str(k): Bound(lo=float(b["lo"]), hi=float(b["hi"]),
                          search=bool(b.get("search", True)),
                          log=bool(b.get("log", False)))
            for k, b in cfg.bounds_raw.items()}


@lru_cache(maxsize=None)
def built(path_str):
    cfg = load_config(path_str)
    rf.validate_search_config(cfg.generator, cfg.seed_params, bounds_of(cfg), cfg.brief)
    block = rf.design_params(cfg.generator, cfg.seed_params, cfg.brief)["grid"]
    result = rf.resolve_grid(block, cfg.brief)
    return cfg, block, result


def by_name(name):
    return built(str(CONFIG_DIR/f"{name}.yaml"))


def neutral_shape(name="rect_v2_420x240_smooth"):
    cfg = load_config(CONFIG_DIR/f"{name}.yaml")
    shape, _, parent = rf._shape(cfg.generator, cfg.seed_params, brief=cfg.brief)
    return shape, parent, cfg


def test_every_owned_seed_builds_and_fits_the_brief():
    for path in config_paths():
        cfg, block, result = built(str(path))
        meta = result["meta"]
        assert meta["mouth_w_mm"] <= 500.0, (path.name, meta["mouth_w_mm"])
        assert meta["mouth_h_mm"] <= 390.0, (path.name, meta["mouth_h_mm"])
        assert meta["x_span_mm"] <= 300.0, (path.name, meta["x_span_mm"])
        assert meta["min_self_approach_mm"] >= 2*3.0 + 2.0
        rf.validate_grid_params(json.loads(json.dumps(block)))
        # Every free key is an explicit linear box with the seed inside; every fixed
        # bound is the seed.
        free = sorted(k for k, b in bounds_of(cfg).items() if b.search)
        assert free == ["g_decay", "g_depth_mm", "g_rect_exponent"]
        for key, bound in bounds_of(cfg).items():
            assert not bound.log
            if bound.search:
                assert bound.lo < bound.hi and bound.lo <= cfg.seed_params[key] <= bound.hi
            else:
                assert bound.lo == bound.hi == cfg.seed_params[key], key


def test_flat_modes_are_true_zero_relief_controls():
    cfg, _, _ = by_name("rect_v2_420x240_smooth")
    shape, parent, _ = neutral_shape()
    assert shape["inward_h_mm"] == shape["inward_v_mm"] == 0.0
    assert shape["axial_h_mm"] == shape["axial_v_mm"] == 0.0
    assert shape["pucker_h_mm"] == shape["pucker_v_mm"] == 0.0
    assert parent["terminal_h_deg"] == parent["terminal_v_deg"] == 270.0
    assert parent["depth_v_ratio"] == 1.0
    assert cfg.generator["rows"]["mode"] == "smooth"


def test_v2_reproduces_v1_smooth_geometry_to_1e_12():
    _, block, result = by_name("rect_v2_420x240_smooth")
    family_shape, parent, cfg = neutral_shape()
    shape_v1 = {k: parent[k] for k in v1.SHAPE_KEYS if k in parent}
    shape_v1["terminal_deg"] = parent["terminal_h_deg"]
    inner_v1, meta_v1 = v1.make_grid(shape_v1, {"driver": cfg.brief["driver"]})
    outer_v1 = grid.grid_outer_points(inner_v1, shape_v1["wall_thickness_mm"])
    for actual, expected, label in (
            (result["inner_points"], inner_v1, "inner"),
            (result["outer_points"], outer_v1, "outer")):
        np.testing.assert_array_equal(actual, expected)
        assert float(np.max(np.abs(actual-expected))) <= 1e-12, label
    # End-to-end against the frozen v1 FAMILY smooth path (its source check, relief
    # neutrality, envelope and outer shell), not only the bare v1 kernel.
    gen_v1 = {"name": "grid", "span": "quarter", "n_phi": 65, "n_s": 128,
              "wall_thickness_mm": 3.0,
              "rows": {"type": "rolled_family_rect_v1", "mode": "smooth"}}
    knobs_v1 = {"g_" + k: (parent["terminal_h_deg"] if k == "terminal_deg"
                            else family_shape[k])
                for k in v1_filtered_keys()}
    resolved_v1 = v1_family.resolve_grid(
        v1_family.design_params(gen_v1, knobs_v1, cfg.brief)["grid"], cfg.brief)
    np.testing.assert_array_equal(result["inner_points"], resolved_v1["inner_points"])
    np.testing.assert_array_equal(result["outer_points"], resolved_v1["outer_points"])
    # The documented v1 aliases (terminal_deg, absent depth_v_ratio) canonicalise to the
    # same surface; this path does not go through the family relief layer.
    alias = {k: parent[k] for k in v1.SHAPE_KEYS if k in parent}
    alias["terminal_deg"] = parent["terminal_h_deg"]
    alias_points, _ = v2.make_grid(alias, {"driver": cfg.brief["driver"]})
    np.testing.assert_array_equal(alias_points, inner_v1)
    assert meta_v1["turns_deg"] == result["meta"]["turns_deg"]


def v1_filtered_keys():
    return v1_family.shape_keys("rolled_family_rect_v1") - rf.GRID_KEYS


def test_independent_terminal_returns_and_rim_single_valued():
    r220, r240, r270 = (by_name(f"rect_v2_470x270_return{deg}")[2]
                         for deg in (220, 240, 270))
    for name, (h_deg, v_deg) in (("rect_v2_470x270_return220", (220.0, 270.0)),
                                 ("rect_v2_470x270_return240", (240.0, 270.0)),
                                 ("rect_v2_470x270_return270", (270.0, 270.0))):
        cfg = load_config(CONFIG_DIR/f"{name}.yaml")
        shape, _, parent = rf._shape(cfg.generator, cfg.seed_params, brief=cfg.brief)
        meta = by_name(name)[2]["meta"]
        turns = np.radians(meta["turns_deg"])
        stations = np.asarray(meta["stations"])
        t = v2.blend_turns(parent, turns, stations, [0.0, 0.5*math.pi])
        np.testing.assert_allclose(np.degrees(t[:, -1]), [h_deg, v_deg], atol=1e-9)
    # The V terminal did not move: the complete V rim point is identical; the H lip
    # moves forward as the H return angle shrinks.
    np.testing.assert_array_equal(r220["inner_points"][-1, -1], r270["inner_points"][-1, -1])
    hz = [r["inner_points"][0, -1, 2] for r in (r220, r240, r270)]
    assert hz[0] > hz[1] > hz[2], hz
    for r in (r220, r240, r270):
        v2.validate_rim(r["inner_points"])
        rim = r["inner_points"][:, -1, :]
        phi = np.arctan2(rim[:, 1], rim[:, 0])
        assert np.all(np.diff(phi) > 0.0)
        assert np.all(rim[:, 2] > 0.0)


def test_terminal_blend_is_c2_at_both_ends():
    assert v2.smoothstep(0.0) == 0.0 and v2.smoothstep(1.0) == 1.0
    h = 1e-6
    first = (v2.smoothstep(h) - v2.smoothstep(0.0))/h
    second = (v2.smoothstep(h) - 2*v2.smoothstep(0.0) + v2.smoothstep(-h))/h**2
    assert abs(float(first)) < 1e-9
    assert abs(float(second)) < 1e-4
    stations = np.linspace(0.0, 1.0, 4001)
    np.testing.assert_allclose(v2.smoothstep(stations), v2.smoothstep(np.clip(stations, 0, 1)))


def test_independent_depth_v_is_c2_after_the_throat():
    cfg, _, base = by_name("rect_v2_420x240_smooth")
    seed = dict(cfg.seed_params)
    seed["g_depth_v_ratio"] = 1.1
    block = rf.design_params(cfg.generator, seed, cfg.brief)["grid"]
    treated = rf.resolve_grid(block, cfg.brief)
    inner0, inner1 = base["inner_points"], treated["inner_points"]
    # H meridian: sin(psi) = 0, so the new term is exactly zero and the H row is
    # untouched even though V depth grew.
    np.testing.assert_array_equal(inner0[0], inner1[0])
    # V meridian at the terminal: the depth blend is exactly 1, so z scales by 1.1.
    np.testing.assert_allclose(inner1[-1, -1, 2], 1.1*inner0[-1, -1, 2], rtol=0, atol=1e-12)
    # The source station is identical (the C2 window is zero at the throat).
    np.testing.assert_array_equal(inner0[:, 0], inner1[:, 0])
    ratio = inner1[-1, 1:-1, 2]/inner0[-1, 1:-1, 2]
    assert np.all(ratio >= 1.0) and np.all(ratio <= 1.1 + 1e-12)


def test_signed_relief_h_and_v_are_independent_and_capped():
    _, _, base = by_name("rect_v2_420x240_smooth")
    _, _, signed = by_name("rect_v2_420x240_signed")
    _, _, reverse = by_name("rect_v2_420x240_signed_rev")
    stations = np.asarray(signed["meta"]["stations"])
    window = rf.relief_window(signed["meta"]["shape"], stations)
    peak = int(np.argmax(window))
    base_rho = np.hypot(base["inner_points"][..., 0], base["inner_points"][..., 1])
    signed_rho = np.hypot(signed["inner_points"][..., 0], signed["inner_points"][..., 1])
    rev_rho = np.hypot(reverse["inner_points"][..., 0], reverse["inner_points"][..., 1])
    d_signed = base_rho[:, peak] - signed_rho[:, peak]
    d_rev = base_rho[:, peak] - rev_rho[:, peak]
    w = float(window[peak])
    assert w > .99
    np.testing.assert_allclose(d_signed[[0, -1]], [3.0*w, -4.0*w], atol=1e-9)
    np.testing.assert_allclose(d_rev[[0, -1]], [-4.0*w, 3.0*w], atol=1e-9)
    assert float(np.min(np.abs(d_signed))) < .1      # diagonal localization
    assert float(np.min(np.abs(d_rev))) < .1
    # z is not touched by signed radial relief.
    np.testing.assert_array_equal(signed["inner_points"][..., 2], base["inner_points"][..., 2])
    # A relief strength above 15 % of height is refused in either sign.
    cfg = load_config(CONFIG_DIR/"rect_v2_420x240_signed.yaml")
    for key, value in (("g_inward_h_mm", .15*240.0 + .1),
                       ("g_inward_v_mm", -.15*240.0 - .1)):
        bad = dict(cfg.seed_params)
        bad[key] = value
        with pytest.raises(GeneratorError):
            rf.design_params(cfg.generator, bad, cfg.brief)


def test_mode_activity_and_pucker_keep_independent_signed_slots():
    cfg = load_config(CONFIG_DIR/"rect_v2_470x270_signed.yaml")
    base = dict(cfg.seed_params)
    for key, value in (("g_pucker_h_mm", 1.0), ("g_pucker_v_mm", -1.0),
                       ("g_axial_h_mm", 1.0)):
        bad = dict(base)
        bad[key] = value
        with pytest.raises(GeneratorError):
            rf.design_params(cfg.generator, bad, cfg.brief)
    smooth = load_config(CONFIG_DIR/"rect_v2_420x240_smooth.yaml")
    for key, value in (("g_inward_h_mm", 1.0), ("g_axial_h_mm", 1.0),
                       ("g_pucker_h_mm", 1.0)):
        bad = dict(smooth.seed_params)
        bad[key] = value
        with pytest.raises(GeneratorError):
            rf.design_params(smooth.generator, bad, smooth.brief)
    # Pucker is live in axial mode, signed, only axial (z), and linear in the two slots.
    gen = {  # pylint: disable=dict-literal
        **copy.deepcopy(cfg.generator), "rows": {"type": rf.KIND, "mode": "axial"}}
    seed = dict(base)
    seed.update(g_inward_h_mm=0.0, g_inward_v_mm=0.0, g_axial_h_mm=0.0, g_axial_v_mm=0.0,
                g_pucker_h_mm=2.0, g_pucker_v_mm=-1.0)
    both = rf.resolve_grid(rf.design_params(gen, seed, cfg.brief)["grid"], cfg.brief)
    only_h = rf.resolve_grid(rf.design_params(
        gen, {**seed, "g_pucker_v_mm": 0.0}, cfg.brief)["grid"], cfg.brief)
    only_v = rf.resolve_grid(rf.design_params(
        gen, {**seed, "g_pucker_h_mm": 0.0}, cfg.brief)["grid"], cfg.brief)
    zero = rf.resolve_grid(rf.design_params(
        gen, {**seed, "g_pucker_h_mm": 0.0, "g_pucker_v_mm": 0.0}, cfg.brief)["grid"],
        cfg.brief)
    np.testing.assert_array_equal(both["inner_points"][..., :2], zero["inner_points"][..., :2])
    z0 = zero["inner_points"][..., 2]
    delta = both["inner_points"][..., 2] - z0
    np.testing.assert_allclose(delta, (only_h["inner_points"][..., 2] - z0)
                               + (only_v["inner_points"][..., 2] - z0), atol=1e-12)
    assert abs(float(delta[0, 0])) < 1e-12       # pucker window starts after the throat
    mid = int(np.argmax(np.abs(delta[0])))
    assert float(delta[0, mid]) > 1e-3           # H pucker is positive (signed)
    assert float(delta[-1, mid]) < 0.0           # V pucker is negative (independent)


def test_search_contract_refusals():
    cfg = load_config(CONFIG_DIR/"rect_v2_470x270_signed.yaml")
    seed = dict(cfg.seed_params)
    good = bounds_of(cfg)

    def refused(edit):
        b = {k: v for k, v in good.items()}
        s = dict(seed)
        edit(s, b)
        with pytest.raises(GeneratorError):
            rf.validate_search_config(cfg.generator, s, b, cfg.brief)

    refused(lambda s, b: b.pop("g_depth_mm"))
    refused(lambda s, b: s.__setitem__("g_depth_mm", 300.0))
    refused(lambda s, b: b.__setitem__("g_width_mm", Bound(469.0, 469.0, search=False)))
    refused(lambda s, b: b.__setitem__("g_depth_mm", Bound(236.0, 244.0, log=True)))
    refused(lambda s, b: b.__setitem__("g_axial_h_mm", Bound(0.0, 1.0)))
    refused(lambda s, b: b.__setitem__("g_width_mm", Bound(230.0, 480.0)))
    refused(lambda s, b: b.__setitem__("g_height_mm", Bound(30.0, 270.0)))
    refused(lambda s, b: b.__setitem__("g_throat_turn_deg", Bound(25.0, 65.0)))
    refused(lambda s, b: b.__setitem__("g_terminal_h_deg", Bound(190.0, 270.0)))
    refused(lambda s, b: b.__setitem__("g_depth_v_ratio", Bound(0.9, 1.25)))
    # A searched relief position with all strengths pinned at exactly zero is dormant.
    smooth = load_config(CONFIG_DIR/"rect_v2_420x240_smooth.yaml")
    b = bounds_of(smooth)
    b["g_relief_peak_s"] = Bound(.79, .81)
    with pytest.raises(GeneratorError):
        rf.validate_search_config(smooth.generator, dict(smooth.seed_params), b,
                                  smooth.brief)
    # A searched pucker onset with both pucker amplitudes pinned at zero is dormant.
    b = bounds_of(cfg)
    b["g_pucker_start_deg"] = Bound(160.0, 175.0)
    with pytest.raises(GeneratorError):
        rf.validate_search_config(cfg.generator, seed, b, cfg.brief)
    # Overlapping independent position boxes.
    b = bounds_of(cfg)
    b["g_relief_peak_s"] = Bound(.49, .81)
    with pytest.raises(GeneratorError):
        rf.validate_search_config(cfg.generator, seed, b, cfg.brief)
    # A signed strength box that straddles zero keeps a searched position live.
    b = bounds_of(cfg)
    b["g_inward_h_mm"] = Bound(-5.0, 7.0)
    b["g_relief_peak_s"] = Bound(.78, .82)
    rf.validate_search_config(cfg.generator, seed, b, cfg.brief)


def test_depth_split_seed_varies_h_and_v_independently():
    cfg, block, result = by_name("rect_v2_470x270_depth_h085_v095")
    shape = result["meta"]["shape"]
    assert shape["depth_h_ratio"] == 0.85 and shape["depth_v_ratio"] == 0.95
    assert cfg.generator["rows"]["mode"] == "smooth"
    assert block["knobs"]["g_inward_h_mm"] == block["knobs"]["g_inward_v_mm"] == 0.0
    # Same 470 x 270 body and terminal as the equal-terminal control, so the only
    # difference is the depth split 0.85/0.95 vs the approved-parent 0.68/1.0.
    base = by_name("rect_v2_470x270_return270")[2]["inner_points"]
    inner = result["inner_points"]
    assert float(inner[0, -1, 2]) > float(base[0, -1, 2])      # H 0.85 > 0.68
    assert float(inner[-1, -1, 2]) < float(base[-1, -1, 2])    # V 0.95 < 1.00
    assert float(inner[-1, -1, 2]) > float(inner[0, -1, 2])    # independent split


def test_slow_expansion_seed_is_a_transition_change_not_a_waist():
    cfg, block, result = by_name("rect_v2_470x270_slow_expansion")
    assert block["knobs"]["g_throat_turn_deg"] == 40.0
    assert block["knobs"]["g_rect_turn_deg"] == 65.0
    assert cfg.generator["rows"]["mode"] == "smooth"
    for key in ("g_inward_h_mm", "g_inward_v_mm", "g_axial_h_mm", "g_axial_v_mm",
                "g_pucker_h_mm", "g_pucker_v_mm"):
        assert block["knobs"][key] == 0.0
    ref = by_name("rect_v2_470x270_return270")[2]["inner_points"]
    assert float(np.max(np.abs(result["inner_points"] - ref))) > 0.1
    # "NOT a constriction": the radius is monotone up to the forward station on every
    # meridian (the family guard already refuses otherwise; re-assert the seed).
    for points in result["inner_points"]:
        rho = np.hypot(points[:, 0], points[:, 1])
        forward = int(np.argmax(points[:, 2]))
        assert np.all(np.diff(rho[:forward+1]) >= -1e-6)


def test_saved_recipe_replay_and_digest_guard():
    cfg, block, result = by_name("rect_v2_470x270_signed")
    replay = rf.resolve_grid(json.loads(json.dumps(block)), cfg.brief)
    for key in ("inner_points", "outer_points"):
        np.testing.assert_array_equal(result[key], replay[key])
    for key in ("schema", "implementation_sha256"):
        bad = copy.deepcopy(block)
        bad["rows"][key] = "invalid"
        with pytest.raises(GeneratorError):
            rf.resolve_grid(bad, cfg.brief)
    bad = copy.deepcopy(block)
    bad["rows"]["driver"]["exit_radius_mm"] += 1.0
    with pytest.raises(GeneratorError):
        rf.resolve_grid(bad, cfg.brief)
    assert len(rf.implementation_digest()) == 64
    assert rf.KINDS == ("rolled_family_rect_v2",)


def test_kernel_range_rim_and_alias_refusals():
    cfg = load_config(CONFIG_DIR/"rect_v2_420x240_smooth.yaml")
    _, parent, _ = neutral_shape()
    for key, value in (("terminal_h_deg", 199.0), ("terminal_h_deg", 281.0),
                       ("terminal_v_deg", 199.0), ("terminal_v_deg", 281.0),
                       ("depth_v_ratio", .49), ("depth_v_ratio", 1.21),
                       ("depth_h_ratio", .49), ("rect_exponent", 1.9),
                       ("pucker_h_mm", .16*parent["depth_mm"] + .1)):
        bad = dict(parent)
        bad[key] = value
        with pytest.raises(ValueError):
            v2.validate_shape(bad)
    conflict = dict(parent)
    conflict["terminal_deg"] = 240.0
    with pytest.raises(ValueError):
        v2.validate_shape(conflict)
    # A legal extreme split still yields a simple rim.
    split = dict(parent)
    split.update(terminal_h_deg=200.0, terminal_v_deg=280.0)
    points, meta = v2.make_grid(split, {"driver": cfg.brief["driver"]})
    assert meta["terminal_h_deg"] == 200.0 and meta["terminal_v_deg"] == 280.0
    v2.validate_rim(points)
    # Synthetic folds and duplicates are refused by the rim guard.
    dup = points.copy()
    dup[-1] = dup[0]
    with pytest.raises(ValueError):
        v2.validate_rim(dup)
    behind = points.copy()
    behind[:, -1, 2] = -1.0
    with pytest.raises(ValueError):
        v2.validate_rim(behind)


def test_shape_keys_and_digest_files_are_v2_only():
    assert rf.KIND == "rolled_family_rect_v2"
    assert rf.SCHEMA == "rolled-family-rect-v2"
    assert v2.SCHEMA == "rolled-rect-experiment-v2"
    keys = rf.shape_keys(rf.KIND)
    assert {"terminal_h_deg", "terminal_v_deg", "depth_v_ratio", "pucker_h_mm",
            "pucker_v_mm", "inward_h_mm", "inward_v_mm"} <= set(keys)
    assert "terminal_deg" not in keys
    assert rf.shape_keys() == keys


# --------------------------------------------------------------------- standalone audit


def _quad_area(pts):
    a, b = pts[:-1, :-1], pts[1:, :-1]
    c, d = pts[1:, 1:], pts[:-1, 1:]
    t1 = 0.5*np.linalg.norm(np.cross(b-a, d-a), axis=-1)
    t2 = 0.5*np.linalg.norm(np.cross(c-a, d-a), axis=-1)
    return float(np.sum(t1 + t2))


def _audit():
    from hornlab_search.mesh import sizing
    print("| config | ok | W x H x D mm | dofs_est / cap | min_gap_mm | "
          "src_tan_err | note |")
    print("|---|---|---|---|---|---|---|")
    bad = 0
    for path in config_paths():
        cfg = load_config(path)
        try:
            rf.validate_search_config(cfg.generator, cfg.seed_params, bounds_of(cfg),
                                      cfg.brief)
            block = rf.design_params(cfg.generator, cfg.seed_params, cfg.brief)["grid"]
            result = rf.resolve_grid(block, cfg.brief)
        except Exception as exc:  # noqa: BLE001 - one bad seed must not stop the table
            bad += 1
            print(f"| {path.stem} | NO | - | - | - | - | REFUSED: "
                  f"{type(exc).__name__}: {str(exc)[:180]} |")
            continue
        meta = result["meta"]
        shape, _, parent = rf._shape(cfg.generator, cfg.seed_params, brief=cfg.brief)
        eps = 1e-7
        src = v2.surface_turn(parent, cfg.brief["driver"], [0.0, eps],
                              np.linspace(0.0, 0.5*math.pi, 9))
        radii = np.hypot(src[..., 0], src[..., 1])
        slope = (radii[:, 1]-radii[:, 0])/(src[:, 1, 2]-src[:, 0, 2])
        tan_err = float(np.max(np.abs(
            slope-math.tan(math.radians(cfg.brief["driver"]["exit_angle_deg"])))))
        area_m2 = 4.0*(_quad_area(result["inner_points"])
                       + _quad_area(result["outer_points"]))*1e-6
        tri = sizing.triangles_for(area_m2, float(cfg.mesh.epw),
                                   float(cfg.brief["target"]["band_hi_hz"]),
                                   str(cfg.mesh.quadrants))
        dofs = sizing.estimate_dofs(int(round(tri)), str(cfg.mesh.quadrants),
                                    float(cfg.mesh.dof_per_triangle))
        cap = int(cfg.mesh.dof_cap("screen"))
        ok = dofs <= cap
        bad += 0 if ok else 1
        print(f"| {path.stem} | {'yes' if ok else 'NO'} | "
              f"{meta['mouth_w_mm']:.2f} x {meta['mouth_h_mm']:.2f} x "
              f"{meta['x_span_mm']:.2f} | {dofs} / {cap} | "
              f"{meta['min_self_approach_mm']:.3f} | {tan_err:.3e} | "
              f"terminal H/V {meta['terminal']['h_deg']:.0f}/{meta['terminal']['v_deg']:.0f}, "
              f"relief H/V {shape['inward_h_mm']:.1f}/{shape['inward_v_mm']:.1f} mm, "
              f"throat {shape['throat_turn_deg']:.0f} deg, mode {meta['relief_mode']} |")
    print(f"\nrefusals or over-cap seeds: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(_audit())
