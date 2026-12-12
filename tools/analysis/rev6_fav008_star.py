"""Build the six missing Arm D fav008_roll_v2 screens (2026-12-12, Lane B).

The four existing rev55 c1x configs cover h_exit {0.30, 0.49} at v_entry 0.395 for
parents A and B.  This adds, per parent, the centre cell (0.395/0.395) and the
v_entry bracket at fixed h_exit 0.395 -> a 5-point star per parent, ten screens
total.  Budget-1 configs: one screen solve at the seed, not a search.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "examples/typologies/rev55_append_2026-12-11"
OUT = ROOT / "examples/typologies/campaign_rev6_2026-12-12/fav008_star"
BRIEF = "../../../briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml"

CELLS = [
    ("centre", 0.395, 0.395),
    ("ve030", 0.395, 0.300),
    ("ve049", 0.395, 0.490),
]

rows = []
for parent in ("A", "B"):
    base = yaml.safe_load((SRC / f"c1x_{parent}_hx0.300_ve0.395.yaml").read_text(encoding="utf-8"))
    for tag, hx, ve in CELLS:
        cfg = copy.deepcopy(base)
        name = f"fav008_{parent}_{tag}_hx{hx:.3f}_ve{ve:.3f}"
        cfg["name"] = name
        cfg["description"] = (
            f"Rev 6.2 G1 Arm D screen, parent {parent}, {tag}: g_h_exit_frac={hx:.3f}, "
            f"g_v_entry_frac={ve:.3f}; all other knobs at the parent centre. One screen "
            "solve under the current Home steady brief; not a search."
        )
        cfg["brief_file"] = BRIEF
        cfg.pop("brief", None)
        cfg["seed_params"]["g_h_exit_frac"] = hx
        cfg["seed_params"]["g_v_entry_frac"] = ve
        cfg["search"] = {
            "algorithm": "cma",
            "popsize": None,
            "budget": 1,
            "budget_counts": "valid",
            "max_attempts": 1,
            "sigma0": 0.05,
            "seed": 620121,
            "tolfun": 0.0,
            "infeasible_penalty": "resample_strict",
            "error_policy": "retry_same_then_stop",
            "fitness": "home_w1_v1",
        }
        # The embedded-brief copy is replaced by brief_file; drop the duplicated
        # objective/target/weights blocks so the brief is the single source.
        for key in ("brief", "objective", "target", "weights"):
            cfg.pop(key, None)
        out = OUT / f"{name}.yaml"
        OUT.mkdir(parents=True, exist_ok=True)
        out.write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True), encoding="utf-8")
        rows.append({"name": name, "parent": parent, "h_exit": hx, "v_entry": ve,
                     "path": str(out.relative_to(ROOT)).replace("\\", "/")})

(OUT / "MANIFEST.json").write_text(json.dumps({"brief": BRIEF, "candidates": rows}, indent=1),
                                  encoding="utf-8")
for r in rows:
    print(r["name"])
