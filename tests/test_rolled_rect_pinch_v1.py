"""CPU contracts for the ATH/AudioHorn-style gentle H-pinch adapter (V5d kernel).

Offline only: no mesher, no BEM, no GPU, no git.  Focused run with the project thread
caps::

    $env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; `
    $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
    .venv\\Scripts\\python.exe -m pytest tests/test_rolled_rect_pinch_v1.py -q -p no:cacheprovider

Standalone audit + proof writer::

    .venv\\Scripts\\python.exe tests/test_rolled_rect_pinch_v1.py

It prints the realized H/V radius, wall angle, area, A/A_hull and occlusion, and writes
the required proof under
``examples/typologies/rolled_family_2026-12-12/pinch_proof/`` (H top view, diagonal
section, wall-angle plot, H/V radius+angle+area CSV per pilot).  No loading claim.
"""
from __future__ import annotations

import copy
import json
import math
import sys
import types
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.config import load_config
from hornlab_search.design.space import Bound
from hornlab_search.design.generators import grid as G
from hornlab_search.design.generators import rolled_family_rect_pinch_v1 as P
from hornlab_search.design.generators import rolled_family_rect_v2 as R
from hornlab_search.design.generators.registry import GeneratorError

REPO = Path(__file__).resolve().parents[1]
CONFIG_DIR = REPO/"examples/typologies/rolled_family_2026-12-12"
PROOF_DIR = CONFIG_DIR/"pinch_proof"
_TOOLS = types.ModuleType("tools")
_TOOLS.__path__ = [str(REPO/"tools")]
sys.modules.setdefault("tools", _TOOLS)
from tools.geometry import throat_sections as TS  # noqa: E402

R0 = 18.0
A0 = math.pi*R0*R0
ZSCAN = np.linspace(0.0, 160.0, 321)


def config_paths():
    paths = sorted(CONFIG_DIR.glob("pinch_*.yaml"))
    assert len(paths) == 3, [p.name for p in paths]
    return paths


def bounds_of(cfg):
    return {str(k): Bound(lo=float(b["lo"]), hi=float(b["hi"]),
                          search=bool(b.get("search", True)),
                          log=bool(b.get("log", False)))
            for k, b in cfg.bounds_raw.items()}


@lru_cache(maxsize=None)
def parent_of(path_str):
    cfg = load_config(path_str)
    rows = cfg.generator["rows"]
    block = R.design_params(rows["parent_grid"], rows["parent_knobs"], cfg.brief)["grid"]
    return cfg, R.resolve_grid(block, cfg.brief)


def build(cfg):
    return P.resolve_grid(
        P.design_params(cfg.generator, cfg.seed_params, cfg.brief)["grid"], cfg.brief)


def model(cfg):
    _, parent = parent_of(str(CONFIG_DIR/f"{cfg.name}.yaml"))
    inner, descriptors = P.modified_inner(
        parent["inner_points"], cfg.seed_params,
        float(cfg.generator["rows"]["source_end_mm"]))
    return parent, inner, descriptors


def stack(inner):
    phis, r = TS.grid_r_of_z(inner, ZSCAN)
    j0 = int(np.argmin(np.abs(phis)))
    j90 = int(np.argmin(np.abs(phis-0.5*math.pi)))
    h, v = r[:, j0], r[:, j90]
    imin = int(np.argmin(h))
    return {"phis": phis, "r": r, "H": h, "V": v,
            "Hmin": float(h[imin]), "zHmin": float(ZSCAN[imin]),
            "VatHmin": float(v[imin]),
            "occlusion": float(TS.occlusion_fraction(r, phis, R0))}


def section(inner, z):
    phis, r = TS.grid_r_of_z(inner, [float(z)])
    return TS.section_metrics(r[0], phis, R0)


def test_all_pinch_configs_have_the_exact_owned_knob_contract():
    for path in config_paths():
        cfg = load_config(path)
        assert cfg.brief["target"]["f0_v_hz"] == 1600.0
        assert cfg.brief["objective"]["constancy"] == {"mode": "strict", "weight": 1.0,
                                                       "tolerance": 0.165}
        assert P.is_family_spec(cfg.generator)
        assert cfg.generator["rows"]["type"] == P.KIND
        assert cfg.generator["rows"]["parent_grid"]["rows"]["type"] == R.KIND
        assert 5.0 <= float(cfg.generator["rows"]["source_end_mm"]) <= 8.0
        seed, bounds = dict(cfg.seed_params), bounds_of(cfg)
        if cfg.name == "pinch_neutral":
            assert not seed and not bounds
            P.validate_search_config(cfg.generator, seed, bounds, cfg.brief)
            continue
        assert set(seed) == set(P.KNOBS) and set(bounds) == set(P.KNOBS)
        for key, bound in bounds.items():
            assert not bound.log
            assert bound.lo == bound.hi == seed[key]
            assert not bound.search
        assert cfg.name in ("pinch_mild", "pinch_medium")
        P.validate_search_config(cfg.generator, seed, bounds, cfg.brief)


def test_empty_knobs_return_the_parent_grid_bit_for_bit():
    cfg, parent = parent_of(str(CONFIG_DIR/"pinch_neutral.yaml"))
    block = P.design_params(cfg.generator, {}, cfg.brief)["grid"]
    result = P.resolve_grid(block, cfg.brief)
    for key in ("inner_points", "outer_points"):
        np.testing.assert_array_equal(result[key], parent[key])
    for key in ("stations", "turns_deg"):
        assert result["meta"][key] == parent["meta"][key]
    assert result["meta"]["min_self_approach_mm"] == pytest.approx(
        parent["meta"]["min_self_approach_mm"], abs=1e-12)
    assert result["meta"]["true_waist"]["deformation"].startswith("none")
    assert result["meta"]["area_monotone_over_z"] is True
    assert result["meta"]["area_source_min"] == pytest.approx(1.0, abs=1e-6)
    P.validate_grid_params(json.loads(json.dumps(block)))


def test_gentle_mild_and_medium_are_clean_sub_source_pinches():
    expected = {"pinch_mild": (0.10, 17.157, 20.010, 1.153, 0.942, 0.007),
                "pinch_medium": (0.20, 15.251, 21.010, 1.113, 0.949, 0.042)}
    for name, (depth, hmin, v_hmin, a_over, a_hull, occ) in expected.items():
        cfg = load_config(CONFIG_DIR/f"{name}.yaml")
        result = build(cfg)
        desc = result["meta"]["true_waist"]
        assert desc["waist_u"] == pytest.approx(0.12)      # axial station, early
        assert desc["depth_frac"] == pytest.approx(depth)  # radius reduction
        assert (desc["onset_z_mm"] < desc["waist_z_mm"] < desc["hold_end_z_mm"]
                < desc["recovery_end_z_mm"])
        assert 12.0 <= desc["waist_z_mm"] <= 20.0           # z ~ 18.6 mm waist start
        assert desc["recovery_end_z_mm"] - desc["hold_end_z_mm"] > 60.0
        inner = result["inner_points"]
        stats = stack(inner)
        assert stats["Hmin"] < R0 - 0.5                     # genuinely sub-source
        assert stats["Hmin"] == pytest.approx(hmin, abs=0.02)
        assert 20.0 <= stats["zHmin"] <= 22.0
        assert stats["VatHmin"] == pytest.approx(v_hmin, abs=0.05)
        sec = section(inner, desc["waist_z_mm"])
        assert sec["area_ratio_src"] == pytest.approx(a_over, abs=0.01)
        assert sec["convexity"] == pytest.approx(a_hull, abs=0.01)
        assert stats["occlusion"] == pytest.approx(occ, abs=0.005)
        assert result["meta"]["min_self_approach_mm"] >= 8.0
        assert result["meta"]["area_monotone_over_z"] is True
        assert result["meta"]["area_source_min"] >= 1.0
        zf, _rf, angle = P.h_wall_angle(inner)
        mask = ((zf >= desc["hold_end_z_mm"]-1e-9)
                & (zf <= desc["recovery_end_z_mm"]+1e-9))
        assert np.min(np.diff(angle[mask])) >= -1.0         # no sourced kink
        assert result["meta"]["mouth_w_mm"] <= 500.0
        assert result["meta"]["mouth_h_mm"] <= 390.0
        assert result["meta"]["x_span_mm"] <= 300.0


def test_late_waist_arms_are_refused_not_tuned():
    for name, waist, hold, recovery in (("pinch_mild", .88, .05, .50),
                                         ("pinch_medium", .80, .05, .55)):
        cfg = load_config(CONFIG_DIR/f"{name}.yaml")
        late = {**cfg.seed_params, "g_dt5_waist_u": waist,
                "g_dt5_hold_u": hold, "g_dt5_recovery_frac": recovery}
        with pytest.raises(GeneratorError) as excinfo:
            P.design_params(cfg.generator, late, cfg.brief)
        assert "wall angle" in str(excinfo.value)
        assert "dimple/kink" in str(excinfo.value)


def test_existing_throat_turn_is_a_widening_not_an_axial_extension():
    # The only existing "extra throat" control is the v2 throat_turn_deg.  It makes the
    # H wall reach a fixed radius EARLIER (a wider early throat), i.e. it is a radial
    # blend, not the prepended ATH Slot/EXT axial extension.  A true extension would
    # need a new versioned law; no such config is shipped.
    cfg25 = load_config(CONFIG_DIR/"rect_v2_470x270_return270.yaml")
    cfg40 = load_config(CONFIG_DIR/"rect_v2_470x270_slow_expansion.yaml")
    res25 = R.resolve_grid(
        R.design_params(cfg25.generator, cfg25.seed_params, cfg25.brief)["grid"], cfg25.brief)
    res40 = R.resolve_grid(
        R.design_params(cfg40.generator, cfg40.seed_params, cfg40.brief)["grid"], cfg40.brief)
    z25, r25 = _h_curve(res25["inner_points"])
    z40, r40 = _h_curve(res40["inner_points"])
    for radius in (22.0, 25.0):
        dz = _z_at(z40, r40, radius)-_z_at(z25, r25, radius)
        assert dz < 0.0, (radius, dz)      # reaches the radius earlier: widening


def _h_curve(inner):
    phis, r = TS.grid_r_of_z(inner, ZSCAN)
    j0 = int(np.argmin(np.abs(phis)))
    return ZSCAN, r[:, j0]


def _z_at(z, r, value):
    i = int(np.argmax(r >= value))
    if i == 0:
        return float(z[0])
    t = (value-r[i-1])/(r[i]-r[i-1])
    return float(z[i-1]+t*(z[i]-z[i-1]))


def test_total_area_guard_refuses_below_source_and_nonmonotone():
    cfg = load_config(CONFIG_DIR/"pinch_medium.yaml")
    _, parent = parent_of(str(CONFIG_DIR/"pinch_medium.yaml"))
    # The same early pinch without the V-outward relief is non-monotone in area; the
    # shipped medium carries +2 mm V relief.  This is the area guard, not a new law.
    seed = {**cfg.seed_params, "g_dt5_v_relief_mm": 0.0}
    inner, _ = P.modified_inner(parent["inner_points"], seed, 6.0)
    with pytest.raises(GeneratorError) as excinfo:
        P.check_total_area(inner, P._forward_end(parent["inner_points"]))
    assert "total section area" in str(excinfo.value)
    # The shipped medium passes.
    amin, mono, _ = P.check_total_area(
        P.modified_inner(parent["inner_points"], cfg.seed_params, 6.0)[0],
        P._forward_end(parent["inner_points"]))
    assert mono is True and amin >= 1.0
    # The neutral parent is monotone and >= source.
    amin, mono, _ = P.check_total_area(parent["inner_points"],
                                       P._forward_end(parent["inner_points"]))
    assert mono is True and amin == pytest.approx(1.0, abs=1e-6)


def test_source_and_return_stations_are_frozen():
    for name in ("pinch_mild", "pinch_medium"):
        cfg = load_config(CONFIG_DIR/f"{name}.yaml")
        parent, inner, _ = model(cfg)
        base = parent["inner_points"]
        np.testing.assert_array_equal(inner[:, :2], base[:, :2])
        for row_i in range(inner.shape[0]):
            z = base[row_i, :, 2]
            inc = np.concatenate([[True], np.diff(z) > 1e-9])
            n = int(np.argmin(inc)) if not inc.all() else z.size
            np.testing.assert_array_equal(inner[row_i, n:], base[row_i, n:])


def test_saved_recipe_replay_and_digest_guard():
    cfg = load_config(CONFIG_DIR/"pinch_neutral.yaml")
    block = P.design_params(cfg.generator, {}, cfg.brief)["grid"]
    first = P.resolve_grid(block, cfg.brief)
    replay = P.resolve_grid(json.loads(json.dumps(block)), cfg.brief)
    for key in ("inner_points", "outer_points"):
        np.testing.assert_array_equal(first[key], replay[key])
    for key in ("schema", "implementation_sha256"):
        bad = copy.deepcopy(block)
        bad["rows"][key] = "invalid"
        with pytest.raises(GeneratorError):
            P.resolve_grid(bad, cfg.brief)
    bad = copy.deepcopy(block)
    bad["rows"]["parent_grid"]["rows"]["type"] = "rolled_family_rect_v1"
    with pytest.raises(GeneratorError):
        P.resolve_grid(bad, cfg.brief)
    assert len(P.implementation_digest()) == 64
    assert P.KINDS == ("rolled_family_rect_pinch_v1",)


def test_search_contract_and_unknown_key_refusals():
    cfg = load_config(CONFIG_DIR/"pinch_mild.yaml")
    seed, bounds = dict(cfg.seed_params), bounds_of(cfg)
    P.validate_search_config(cfg.generator, seed, bounds, cfg.brief)
    b = {k: v for k, v in bounds.items()}
    b["g_dt5_waist_u"] = Bound(.10, .11)
    with pytest.raises(GeneratorError):
        P.validate_search_config(cfg.generator, seed, b, cfg.brief)
    b = {k: v for k, v in bounds.items()}
    b["g_dt5_waist_u"] = Bound(.11, .11, search=False)
    with pytest.raises(GeneratorError):
        P.validate_search_config(cfg.generator, seed, b, cfg.brief)
    b = {k: v for k, v in bounds.items()}
    b["g_dt5_waist_u"] = Bound(.10, .14, log=True)
    with pytest.raises(GeneratorError):
        P.validate_search_config(cfg.generator, seed, b, cfg.brief)
    bad = dict(seed)
    bad["g_dt5_new_pinch_key"] = 1.0
    with pytest.raises(GeneratorError):
        P.design_params(cfg.generator, bad, cfg.brief)


def test_ownership_labels_are_not_ath_core_or_jbl_slot():
    assert P.KIND == "rolled_family_rect_pinch_v1"
    assert P.SCHEMA == "rolled-family-rect-pinch-v1"
    assert set(P.KNOBS) == set(P.K.KEYS)
    assert "ATH CORE" in P.__doc__ and "JBL" in P.__doc__


# --------------------------------------------------------------------- standalone audit


def _proof(cfg, inner, outer, descriptors, parent_inner):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    PROOF_DIR.mkdir(parents=True, exist_ok=True)
    zf, _rf, hangle = P.h_wall_angle(inner)
    row_v = inner[-1]
    zv, rv = row_v[:, 2], np.hypot(row_v[:, 0], row_v[:, 1])
    inc = np.concatenate([[True], np.diff(zv) > 1e-9])
    nv = int(np.argmin(inc)) if not inc.all() else zv.size
    vangle = np.degrees(np.arctan2(np.gradient(rv[:nv], zv[:nv]), 1.0))
    phis, r = TS.grid_r_of_z(inner, ZSCAN)
    j0 = int(np.argmin(np.abs(phis)))
    j90 = int(np.argmin(np.abs(phis-0.5*math.pi)))
    zw = descriptors.get("waist_z_mm") if descriptors else None
    zh = descriptors.get("hold_end_z_mm") if descriptors else None
    zr = descriptors.get("recovery_end_z_mm") if descriptors else None
    with open(PROOF_DIR/f"{cfg.name}_h_v_vs_z.csv", "w", encoding="utf-8") as fh:
        fh.write("z_mm,phase,h_radius_mm,v_radius_mm,h_width_mm,v_height_mm,"
                 "h_wall_angle_deg,v_wall_angle_deg,area_mm2,area_over_source\n")
        for i, z in enumerate(ZSCAN):
            if zw is None:
                phase = "parent"
            elif z < 6.0:
                phase = "source"
            elif z < zw:
                phase = "approach"
            elif z <= zh:
                phase = "hold"
            elif z <= zr:
                phase = "recovery"
            else:
                phase = "post"
            area = P.area_at_z(inner, z)
            fh.write(f"{z:.3f},{phase},{r[i, j0]:.6f},{r[i, j90]:.6f},"
                     f"{2*r[i, j0]:.6f},{2*r[i, j90]:.6f},"
                     f"{np.interp(z, zf, hangle):.6f},{np.interp(z, zv[:nv], vangle):.6f},"
                     f"{area:.6f},{area/A0:.6f}\n")
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(inner[0, :, 2], inner[0, :, 0], "C0-", label="H inner")
    ax.plot(outer[0, :, 2], outer[0, :, 0], "C0--", lw=.8, label="H outer")
    for z in (zw, zh, zr):
        if z is not None:
            ax.axvline(z, color="0.6", lw=.7)
    ax.set_xlabel("z mm"); ax.set_ylabel("x mm")
    ax.set_title(f"{cfg.name}: H-plane top view"); ax.legend(); ax.grid(alpha=.25)
    fig.tight_layout(); fig.savefig(PROOF_DIR/f"{cfg.name}_top.png", dpi=120); plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(inner[32, :, 2], np.hypot(inner[32, :, 0], inner[32, :, 1]),
            "C1-", label="45 deg inner")
    ax.plot(outer[32, :, 2], np.hypot(outer[32, :, 0], outer[32, :, 1]),
            "C1--", lw=.8, label="45 deg outer")
    ax.set_xlabel("z mm"); ax.set_ylabel("r mm")
    ax.set_title(f"{cfg.name}: diagonal section"); ax.legend(); ax.grid(alpha=.25)
    fig.tight_layout(); fig.savefig(PROOF_DIR/f"{cfg.name}_diag.png", dpi=120); plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(zf, hangle, label="H wall angle")
    ax.plot(zv[:nv], vangle, label="V wall angle")
    ax.axhline(0.0, color="k", lw=.5)
    for z in (zw, zh, zr):
        if z is not None:
            ax.axvline(z, color="0.6", lw=.7)
    ax.set_xlabel("z mm"); ax.set_ylabel("angle deg")
    ax.set_title(f"{cfg.name}: wall angles"); ax.legend(); ax.grid(alpha=.25)
    fig.tight_layout(); fig.savefig(PROOF_DIR/f"{cfg.name}_angles.png", dpi=120); plt.close(fig)


def _audit():
    print("| config | build | Hmin mm (z) | H/r0 | V@zHmin | waist z | H/parent | "
          "A/A0 | A/A_hull | occlusion | gap mm | H angle rec min/max | note |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for path in config_paths():
        cfg = load_config(path)
        _, parent = parent_of(str(path))
        base = parent["inner_points"]
        if cfg.seed_params:
            inner, desc = P.modified_inner(
                base, cfg.seed_params, float(cfg.generator["rows"]["source_end_mm"]))
            zw = desc["waist_z_mm"]
            outer = G.grid_outer_points(inner, 3.0, check=False)
            gap = G.min_self_approach_mm(inner, outer, limit_mm=8.0)
            try:
                result = build(cfg)
                built = "yes"
                meta = result["meta"]
                gap = float(meta["min_self_approach_mm"])
                note = "OK"
            except GeneratorError as exc:
                built = "NO"
                meta = None
                note = f"REFUSED: {str(exc)[:120]}"
        else:
            inner = base
            desc = meta = None
            zw = None
            outer = G.grid_outer_points(inner, 3.0, check=False)
            gap = G.min_self_approach_mm(inner, outer, limit_mm=8.0)
            result = build(cfg)
            meta = result["meta"]
            built = "yes"
            note = "neutral/extension control"
        stats = stack(inner)
        if zw is None:
            zsec = 0.0
            local = "-"
        else:
            zsec = zw
            local = f"{desc['waist_radius_mm']/desc['parent_h_radius_at_waist_mm']:.2f}"
        sec = section(inner, zsec)
        par = section(parent["inner_points"], zsec)
        ratio = sec["area_mm2"]/par["area_mm2"]
        zf, _rf, hangle = P.h_wall_angle(inner)
        if zw is None:
            amin = amax = None
        else:
            mask = ((zf >= desc["hold_end_z_mm"]-1e-9)
                    & (zf <= desc["recovery_end_z_mm"]+1e-9))
            amin = float(np.min(hangle[mask]))
            amax = float(np.max(hangle[mask]))
        _proof(cfg, inner, outer, desc, base)
        print(f"| {cfg.name} | {built} | {stats['Hmin']:.3f} ({stats['zHmin']:.1f}) | "
              f"{stats['Hmin']/R0:.3f} | {stats['VatHmin']:.2f} | "
              f"{'-' if zw is None else f'{zw:.2f}'} | {local} | "
              f"{sec['area_ratio_src']:.3f} | {sec['convexity']:.3f} | "
              f"{stats['occlusion']:.4f} | {gap:.3f} | "
              f"{'-' if amin is None else f'{amin:.1f}/{amax:.1f}'} | {note} |")
    print(f"\nproof written under {PROOF_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_audit())
