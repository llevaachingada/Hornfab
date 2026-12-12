"""Emit the Queue-1 item 6 compact seed-check configs (one verify/screen solve per seed).

Seeds: the S1 compact list of App. A.2 WO-A1.4 item 7.  Each config is a single design under
the compact c12_v1 brief (one `hornlab-search run --mode screen`), not a search.  Recipe and
mesh/solve blocks come from the run that stored the design; knobs are the *evaluated* values.

6397 (`63975bdb0e55`) is **not** emitted: its archived recipe is stored only as resolved
typology profiles (points arrays), so it cannot be rebuilt under a new brief.  It remains a
replay-only seed.

    .venv\\Scripts\\python.exe tools/analysis/rev6_seed_check.py
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "examples" / "typologies" / "campaign_rev6_2026-12-12" / "seedcheck"
BRIEF = "../../../briefs/compact355_2026-12-12/compact355_80x50_xo900_c12_v1.yaml"
SEEDS = (
    ("ffef21b39989", "20261209T204746Z-screen-fad467", "CL-1"),
    ("05fe12484ab9", "20261201T060740Z-screen-8cf3c4", "CL-2"),
    ("a6b3a35c9367", "20261130T224602Z-screen-e9a52b", "CL-3 native v2"),
    ("3670f43bb8b7", "20261130T230033Z-screen-f3f406", "S1 seed, 80x60"),
    ("1cf0c85ed4ce", "20261130T230033Z-screen-f3f406", "S1 seed, 90x60"),
    ("608eef092639", "20261027T051600Z-screen-ed1da9", "S1 seed, 90x70, OSSE native"),
)
SEARCH = {"algorithm": "cma", "popsize": None, "budget": 1, "budget_counts": "valid",
          "max_attempts": 1, "sigma0": 0.05, "seed": 121401, "tolfun": 0.0,
          "infeasible_penalty": "resample_strict", "error_policy": "retry_same_then_stop",
          "fitness": "home_w1_v1"}


def run_cfg(run: str) -> dict:
    return json.loads((REPO / "runs" / run / "run.json").read_text(encoding="utf-8"))["config"]


def design(run: str, dh: str) -> dict:
    return json.loads((REPO / "runs" / run / "designs" / dh / "design.json").read_text(encoding="utf-8"))


def emit(dh: str, run: str, note: str) -> dict:
    cfg = run_cfg(run)
    des = design(run, dh)
    params = des.get("params") or {}
    out = {
        "name": f"seedcheck_{dh[:8]}",
        "family": des.get("family") or cfg.get("family"),
        "brief_file": BRIEF,
        "description": (f"Queue-1 item 6 compact seed check: {dh} ({note}) from {run}. "
                        "One screen solve under compact355_80x50_xo900_c12_v1; evaluated knobs, "
                        "all bounds fixed. Not a search."),
        "mesh": copy.deepcopy(cfg.get("mesh")),
        "solve": copy.deepcopy(cfg.get("solve")),
        "search": copy.deepcopy(SEARCH),
    }
    if "grid" in params:  # v2 / v2p rows recipe
        gen = copy.deepcopy(cfg["generator"])
        knobs = params["grid"]["knobs"]
        out["generator"] = gen
        out["seed_params"] = knobs
        out["bounds"] = {k: {"lo": float(v), "hi": float(v), "search": False} for k, v in knobs.items()}
    elif cfg.get("generator"):  # typology / other generator with resolved knobs
        out["generator"] = copy.deepcopy(cfg["generator"])
        out["seed_params"] = params
        out["bounds"] = {k: {"lo": float(v), "hi": float(v), "search": False}
                         for k, v in params.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    else:  # native family (OSSE): the family block is implicit
        out["seed_params"] = params
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for dh, run, note in SEEDS:
        cfg = emit(dh, run, note)
        p = OUT / f"seedcheck_{dh[:8]}_{dh}.yaml"
        p.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
        print(p.name, cfg["family"], "generator" if "generator" in cfg else "native")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
