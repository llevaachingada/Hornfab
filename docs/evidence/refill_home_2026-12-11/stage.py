"""Stage the Home refill night (2026-12-11) as a PROPOSAL. Writes configs and the night YAML; launches nothing.

Usage (repo root):  .venv\\Scripts\\python.exe docs/evidence/refill_home_2026-12-11/stage.py

Evidence behind the arm list (README.md beside this file):
  * W1 (HOME_POLICY_V1) on the verify tier ranks 04d3561b8b20 first (worst-plane RMS 2.18 deg) but the A
    baseline d22f9a6d46cd it started from is 2.21: cma_a improved J, not the W1 contract.
  * Spearman(J, W1 worst RMS) over every row: reseed brief 0.47 (cma_a) / 0.58 (cma_b); home-goal brief
    re-score 0.57 / 0.70. D-14b predicate prefers the home-goal brief, BUT the mandatory size-policy admission
    refuses it for search (an all-unmeasurable valid design scores J 1225 > half the refusal penalty 1000).
    A search-safe Home brief is an owner/V12-A decision, so these arms use the admissible reseed brief.
  * cma_a's best W1 per third of the run: 2.04 -> 2.13 -> 2.10. Resuming the same fitness is not staged.

Arms:
  G1 hyb_ab        seed 04d3561b8b20 (a, W1 #1) + b's H/V apex radii opened (11 free), reseed brief
  G2 hyb_ba        seed cd7f1fa3199c (b, W1 best of run b) + a's k/q opened (11 free), reseed brief
  (G4 roundover probe dropped: every roundover > 0 is refused by the v2 meridian guard on d029476d576b)
  P* verify        top 3 of each search arm at the verify tier; CPU W1 readout last
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
SRC = ROOT / "examples/typologies/home_next_2026-12-09"
OUT = ROOT / "examples/typologies/home_refill_2026-12-11"
NIGHT = ROOT / "runs/nights/refill_home_2026-12-11.yaml"
RUN_A = "runs/20261210T081511Z-screen-cb8e6f"     # cma_a
RUN_B = "runs/20261210T110453Z-screen-4b1fea"     # cma_b
BRIEF_GOAL = "../../briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml"
BRIEF_RESEED = "../../briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml"

ENV = {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
       "NUMEXPR_NUM_THREADS": "1", "VECLIB_MAXIMUM_THREADS": "1", "HORNLAB_GPU_LOCK": "refuse"}
PY = ".venv/Scripts/python.exe"


def load(p: Path) -> dict:
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def knobs(run: str, design: str) -> dict:
    d = json.loads((ROOT / run / "designs" / design / "design.json").read_text(encoding="utf-8"))
    return dict(d["generator"]["knobs"])


def dump(cfg: dict, name: str, brief: str) -> str:
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = copy.deepcopy(cfg)
    cfg["name"] = name
    cfg["brief_file"] = brief
    path = OUT / f"{name}.yaml"
    path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8", newline="\n")
    return path.relative_to(ROOT).as_posix()


def union(base_cfg: Path, seed: dict, open_bounds: dict, name: str, desc: str, cma_seed: int, brief: str) -> str:
    cfg = load(base_cfg)
    for k, v in seed.items():
        if k in cfg["seed_params"]:
            cfg["seed_params"][k] = float(v)
    for k, (lo, hi) in open_bounds.items():
        v = float(cfg["seed_params"][k])
        assert lo <= v <= hi, (name, k, v, lo, hi)
        cfg["bounds"][k] = {"lo": lo, "hi": hi, "search": True}
    for k, bd in cfg["bounds"].items():          # frozen knobs follow the new seed
        if not bd.get("search"):
            v = float(cfg["seed_params"][k])
            cfg["bounds"][k] = {"lo": v, "hi": v, "search": False}
    cfg["description"] = desc
    cfg["search"]["seed"] = cma_seed
    return dump(cfg, name, brief)


def main() -> None:
    a_seed = knobs(RUN_A, "04d3561b8b20")
    b_seed = knobs(RUN_B, "cd7f1fa3199c")
    ab_open = {"g_apex_radius": (0.29, 0.46), "g_apex_radius_v": (0.28, 0.39)}
    ab_desc = ("Refill 2026-12-11 hybrid: cma_a W1 leader 04d3561b8b20 with cma_b's H/V apex-radius knobs opened "
               "(11 free). Brief: {}. New task identity; J not comparable with cma_a.")
    ab = union(SRC / "a.yaml", a_seed, ab_open, "hyb_ab", ab_desc.format("reseed"), 912111, BRIEF_RESEED)
    ba = union(SRC / "b.yaml", b_seed, {"g_k": (3.1, 4.05), "g_q": (1.9, 2.85)}, "hyb_ba",
               "Refill 2026-12-11 hybrid: cma_b W1 best cd7f1fa3199c with cma_a's k/q knobs opened (11 free). "
               "Brief: reseed. New task identity.", 912112, BRIEF_RESEED)

    def search(jid, config, budget, timeout):
        return {"id": jid, "kind": "search", "config": config, "budget": budget, "mode": "screen",
                "timeout_s": timeout, "env": ENV}

    def command(jid, argv, timeout):
        return {"id": jid, "kind": "command", "argv": [PY, *argv], "timeout_s": timeout, "env": ENV}

    promote = "docs/evidence/refill_home_2026-12-11/promote_latest.py"
    jobs = [
        search("hyb_ab", ab, 150, 10800),
        command("verify_hyb_ab", [promote, "--config-name", "hyb_ab", "--top", "3"], 2400),
        search("hyb_ba", ba, 150, 10800),
        command("verify_hyb_ba", [promote, "--config-name", "hyb_ba", "--top", "3"], 2400),
        command("w1_readout", ["docs/evidence/refill_home_2026-12-11/w1_readout.py"], 900),
    ]
    night = {"night": "refill_home_2026-12-11", "lane": "gpu",
             "watchdog": {"no_gain_valid": 0, "stall_valid": 0, "min_attempts": 50, "refusal_max": 0.5},
             "jobs": jobs}
    text = yaml.safe_dump(night, sort_keys=False)
    NIGHT.write_text(text, encoding="utf-8", newline="\n")
    (HERE / "night.yaml").write_text(text, encoding="utf-8", newline="\n")
    print(f"staged {len(jobs)} jobs -> {NIGHT.relative_to(ROOT).as_posix()} (NOT launched)")
    for p in (ab, ba):
        print("config", p)


if __name__ == "__main__":
    main()
