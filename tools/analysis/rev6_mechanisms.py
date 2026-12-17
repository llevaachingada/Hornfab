"""Emit the Rev 6.2 B4 mechanism configs (M-A per-plane roll timing, M-B H-only throat waist).

Design is in App. A.7; this script only writes single-design configs for `hornlab-search run`
(one verify solve each). It never solves, queues or edits the parent configs.

    .venv\\Scripts\\python.exe tools/analysis/rev6_mechanisms.py
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "examples" / "typologies" / "campaign_rev6_2026-12-12" / "mechanisms"
CFG = REPO / "examples" / "typologies" / "campaign_rev6_2026-12-12"

PARENTS = {
    "7b8c": ("hl2_child_7b8c.yaml", "7b8c0a55d1f3"),
    "ffef": ("cl1_ffef.yaml", "ffef21b39989"),
}
#: A.7 M-A: 2x2 + centre at seed +- 0.04, inside the 0.70-0.89 mechanism range.
#: CL-1's apex_shift_v low corner would be 0.6879; clamped to 0.70 and flagged.
SHIFT_LO, SHIFT_HI = 0.70, 0.89
STEP = 0.04
M_B_TERMS = {
    "h_waist": {"knots_mm": [8.0, 32.0, 68.0], "radius_mm": 10.5,
                "curvature_per_mm": 0.008, "end_offset_mm": 0.0},
    "h_extension": None,
}


def load(name):
    return yaml.safe_load((CFG / name).read_text(encoding="utf-8"))


def fixed_bounds(knobs):
    return {k: {"lo": float(v), "hi": float(v), "search": False} for k, v in knobs.items()}


def emit_ma(key, src, design_hash, shift, shift_v, tag):
    cfg = load(src)
    knobs = dict(cfg["seed_params"])
    knobs["g_apex_shift"] = float(shift)
    knobs["g_apex_shift_v"] = float(shift_v)
    out = {
        "name": f"ma_{key}_{tag}",
        "family": cfg["family"],
        "brief_file": "../" + cfg["brief_file"],
        "description": (f"M-A per-plane roll timing on {design_hash}: g_apex_shift {shift:.4f}, "
                        f"g_apex_shift_v {shift_v:.4f} (seed +-0.04, matched aperture: width and "
                        f"height fixed). Single-design verify run; App. A.7 M-A."),
        "generator": copy.deepcopy(cfg["generator"]),
        "seed_params": knobs,
        "bounds": fixed_bounds(knobs),
        "mesh": copy.deepcopy(cfg["mesh"]),
        "solve": copy.deepcopy(cfg["solve"]),
        "search": {"algorithm": "cma", "popsize": None, "budget": 1, "budget_counts": "valid",
                   "max_attempts": 1, "sigma0": 0.05, "seed": 121301, "tolfun": 0.0,
                   "infeasible_penalty": "resample_strict",
                   "error_policy": "retry_same_then_stop", "fitness": "home_w1_v1"},
    }
    return out


def emit_mb(name, src, design_hash, tag, dose):
    cfg = load(src)
    spec = copy.deepcopy(cfg["generator"])
    # v2p parent_spec, as the throat family expects it.
    parent_spec = {
        "knobs": dict(cfg["seed_params"]),
        "n_phi": spec["n_phi"], "n_s": spec["n_s"], "rows": copy.deepcopy(spec["rows"]),
        "size_policy": spec["size_policy"], "span": spec["span"],
        "wall_thickness_mm": spec["wall_thickness_mm"],
    }
    from hornlab_search.design.generators import sculpted_rosse_dir_v2p_family as v2p
    parent_spec["rows"].update(
        schema="sculpted-rosse-dir-v2p",
        implementation_sha256=v2p.implementation_digest(),
        driver={"radius_mm": 18.0, "angle_deg": 2.0, "cap": "auto"},
    )
    terms = copy.deepcopy(M_B_TERMS) if dose else {"h_waist": None, "h_extension": None}
    knobs = {"g_dst_h_radius_mm": 10.5} if dose else {}
    rows = {"type": "sculpted_rosse_dir_v2p_throat_v1", "parent_spec": parent_spec, "terms": terms}
    out = {
        "name": f"mb_{name}_{tag}",
        "family": "FREEFORM",
        "brief_file": "../" + cfg["brief_file"],
        "description": (f"M-B H-only throat waist on {design_hash}: "
                        f"{'waist r 10.5 mm, knots 8/32/68, curvature 0.008, no extension (wave1 H_only_r10p5 values)' if dose else 'waist off (neutral; generator returns the parent unchanged)'}. "
                        "Single-design verify run; App. A.7 M-B."),
        "generator": {
            "name": "grid", "seed_policy": "explicit", "n_phi": spec["n_phi"], "n_s": spec["n_s"],
            "span": spec["span"], "size_policy": spec["size_policy"],
            "wall_thickness_mm": spec["wall_thickness_mm"],
            "rows": rows,
        },
        "seed_params": knobs,
        "bounds": ({k: {"lo": v, "hi": v, "search": False} for k, v in knobs.items()}),
        "mesh": copy.deepcopy(cfg["mesh"]),
        "solve": copy.deepcopy(cfg["solve"]),
        "search": {"algorithm": "cma", "popsize": None, "budget": 1, "budget_counts": "valid",
                   "max_attempts": 1, "sigma0": 0.05, "seed": 121301, "tolfun": 0.0,
                   "infeasible_penalty": "resample_strict",
                   "error_policy": "retry_same_then_stop", "fitness": "home_w1_v1"},
    }
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    written = []
    for key, (src, dh) in PARENTS.items():
        base = load(src)["seed_params"]
        s, sv = base["g_apex_shift"], base["g_apex_shift_v"]
        lo_s, hi_s = max(SHIFT_LO, s - STEP), min(SHIFT_HI, s + STEP)
        lo_v, hi_v = max(SHIFT_LO, sv - STEP), min(SHIFT_HI, sv + STEP)
        arms = {
            "centre": (s, sv),
            "pp": (hi_s, hi_v), "pm": (hi_s, lo_v), "mp": (lo_s, hi_v), "mm": (lo_s, lo_v),
        }
        for tag, (a, b) in arms.items():
            cfg = emit_ma(key, src, dh, a, b, tag)
            p = OUT / f"{cfg['name']}.yaml"
            p.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
            written.append(p.name)
            print(f"{p.name}: shift={a:.4f} shift_v={b:.4f}")
    for key, src, dh in (("ffef", "cl1_ffef.yaml", "ffef21b39989"),
                         ("05fe", "cl2_05fe.yaml", "05fe12484ab9")):
        # Neutral is the parent v2p config itself (run --mode verify): the throat family returns
        # the parent unchanged when the waist is off, so this is the same-parent neutral control.
        cfg = emit_mb(key, src, dh, "dose_r10p5", True)
        p = OUT / f"{cfg['name']}.yaml"
        p.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
        written.append(p.name)
        print(f"{p.name}")
    print(f"{len(written)} configs in {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())



