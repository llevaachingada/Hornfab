"""Stage the Home campaign 2026-12-11 (pausable multi-day queue). Writes configs + night YAMLs; launches NOTHING.

    .venv\\Scripts\\python.exe docs/evidence/campaign_home_2026-12-11/stage.py

Nights (run in this order by one queue controller; each later night starts with a gate):
  P1 campaign_home_2026-12-11_p1  priority (~12-14 h): scorer gates, sub-420 verification, matched v11-vs-fitness
                                   pilot on the best sub-420 parent, sub-400 / sub-420 fitness CMA, native neck pilot
  P2 campaign_home_2026-12-11_p2  (~10-12 h, gated): chunk-2 continuations of improving narrow arms, 500-class
                                   hybrids on the fitness, installed 10/12-inch fixed-pose controls
  Later nights (other lineages, HF/source brackets, adaptive refinement) are added by stage_ext.py once the
  geometry / optimizer reviews are verified.

Long searches are split into resumable chunks (cumulative budget caps, search/cma.py strict resume), so a PAUSE
file in runs/nights/<night>/ takes effect within ~2 h. Everything here is frozen before any result exists.
"""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "examples/typologies/campaign_home_2026-12-11"
NIGHTS = ROOT / "runs/nights"
PY = ".venv/Scripts/python.exe"
CLI = ".venv/Scripts/hornlab-search.exe"
GATE = "docs/evidence/campaign_home_2026-12-11/gate.py"
ENV = {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
       "NUMEXPR_NUM_THREADS": "1", "VECLIB_MAXIMUM_THREADS": "1", "HORNLAB_GPU_LOCK": "refuse"}
BRIEF_ABS = ROOT / "examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml"

RUN_NARROW = "runs/20261209T204746Z-screen-fad467"   # reseed_rosse_dir_b (v2p): d5f665f17c37, 748aceaacb7c ...
RUN_B = "runs/20261210T110453Z-screen-4b1fea"        # next_b (v2p): 296434a0914f, b8d8b35a4016
RUN_A = "runs/20261210T081511Z-screen-cb8e6f"        # next_a (v2p): 04d3561b8b20
NECK = ROOT / "scratch/compact_ath_rx_2026-12-10/crowe_neck_pilot_later/configs"

# Knob-union ranges, all previously used legally in this family (a.yaml / b.yaml / reseed_rosse_dir_b).
UNION = {"g_k": (3.1, 4.05), "g_q": (1.9, 2.85), "g_apex_radius": (0.29, 0.46), "g_apex_radius_v": (0.28, 0.39)}


def load(p: Path) -> dict:
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def knobs(run: str, design: str) -> dict:
    return dict(json.loads((ROOT / run / "designs" / design / "design.json").read_text(encoding="utf-8"))
                ["generator"]["knobs"])


def write(cfg: dict, name: str, sub: str = "") -> str:
    d = OUT / sub if sub else OUT
    d.mkdir(parents=True, exist_ok=True)
    cfg = copy.deepcopy(cfg)
    cfg["name"] = name
    if "brief" not in cfg:   # neck configs embed the handoff's W400 study brief; keep it unchanged
        cfg["brief_file"] = os.path.relpath(BRIEF_ABS, d).replace("\\", "/")
    p = d / f"{name}.yaml"
    p.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8", newline="\n")
    return p.relative_to(ROOT).as_posix()


def v2p_arm(run: str, design: str, name: str, *, width: tuple[float, float], height=(295.0, 375.0),
            fitness: bool, seed: int, sigma0: float, desc: str) -> str:
    cfg = load(ROOT / run / "config.yaml")
    k = knobs(run, design)
    for key, v in k.items():
        cfg["seed_params"][key] = float(v)
    bounds = cfg["bounds"]
    for key, (lo, hi) in UNION.items():
        bounds[key] = {"lo": lo, "hi": hi, "search": True}
    bounds["g_width_mm"] = {"lo": width[0], "hi": width[1], "search": True}
    bounds["g_height_mm"] = {"lo": height[0], "hi": height[1], "search": True}
    for key, b in bounds.items():
        v = float(cfg["seed_params"][key])
        if b.get("search"):
            assert b["lo"] <= v <= b["hi"], (name, key, v, b)
        else:
            bounds[key] = {"lo": v, "hi": v, "search": False}
    s = cfg["search"]
    s.update({"seed": seed, "sigma0": sigma0, "budget_counts": "valid", "infeasible_penalty": "resample_strict"})
    s.pop("warm_start", None)
    if fitness:
        s["fitness"] = "home_w1_v1"
    else:
        s.pop("fitness", None)
    cfg["description"] = desc
    return write(cfg, name)


def job_search(jid, config, budget, timeout):
    return {"id": jid, "kind": "search", "config": config, "budget": budget, "mode": "screen",
            "timeout_s": timeout, "env": ENV}


def job_cmd(jid, argv, timeout):
    return {"id": jid, "kind": "command", "argv": list(argv), "timeout_s": timeout, "env": ENV}


def gate(jid, *args, timeout=900):
    return job_cmd(jid, [PY, GATE, *args], timeout)


def night(name: str, jobs: list) -> Path:
    body = {"night": name, "lane": "gpu",
            "watchdog": {"no_gain_valid": 0, "stall_valid": 0, "min_attempts": 50, "refusal_max": 0.5},
            "jobs": jobs}
    text = yaml.safe_dump(body, sort_keys=False)
    p = NIGHTS / f"{name}.yaml"
    p.write_text(text, encoding="utf-8", newline="\n")
    (HERE / f"{name}.yaml").write_text(text, encoding="utf-8", newline="\n")
    return p


def main() -> None:
    p1 = "campaign_home_2026-12-11_p1"
    # --- configs ---------------------------------------------------------------------------------------
    probe = v2p_arm(RUN_A, "04d3561b8b20", "s4_probe_04d3", width=(410, 510), fitness=True, seed=912201,
                    sigma0=0.07, desc="G-S4 end-to-end probe: seed-only solve of the W1 leader with search.fitness.")
    n420_fit = v2p_arm(RUN_NARROW, "d5f665f17c37", "n420_d5f6_fit", width=(360, 420), fitness=True, seed=912211,
                       sigma0=0.10, desc="Sub-420 CMA on the upgraded scorer (home_w1_v1) from the best sub-420 "
                                         "screen design d5f665f17c37 (W1 2.75); 11 free knobs.")
    n420_v11 = v2p_arm(RUN_NARROW, "d5f665f17c37", "n420_d5f6_v11", width=(360, 420), fitness=False, seed=912211,
                       sigma0=0.10, desc="G-S5 matched control: identical to n420_d5f6_fit but optimising v11 J.")
    n400_fit = v2p_arm(RUN_NARROW, "748aceaacb7c", "n400_748a_fit", width=(350, 400), fitness=True, seed=912212,
                       sigma0=0.10, desc="Sub-400 CMA on the upgraded scorer from 748aceaacb7c (W1 3.15, 400 mm).")
    n420b_fit = v2p_arm(RUN_B, "296434a0914f", "n420_2964_fit", width=(360, 420), fitness=True, seed=912213,
                        sigma0=0.10, desc="Sub-420 CMA on the upgraded scorer from the next_b basin 296434a0914f "
                                          "(W1 2.88, 419 mm); second independent narrow basin.")
    # Native neck pilot (handoff addendum): copy the dry-run-checked configs into the repo, unchanged.
    neck_jobs = []
    order = ["b395_neck_z30_r18", "b395_neck_z30_r16", "b395_neck_z35_r17", "b395_neck_z40_r16", "b395_neck_z45_r18",
             "a395_neck_z30_r18", "a395_neck_z30_r16", "a395_neck_z35_r17", "a395_neck_z40_r16", "a395_neck_z45_r18",
             "b395_neck_z30_r14", "a395_neck_z30_r14"]
    for n in order:
        src = NECK / f"{n}.yaml"
        cfg = load(src)
        path = write(cfg, n, "neck")
        neck_jobs.append(job_cmd(f"neck_{n}", [CLI, "run", "--config", path, "--mode", "screen"], 900))
    # --- P1 jobs -------------------------------------------------------------------------------------------
    sub420 = "d5f665f17c37,6c4a4467526a,9afacca84b7f,a46ad85a9331,748aceaacb7c,b6fdb43a81ee,e0b5502dfdd8"
    jobs = [
        gate("g_disk", "disk", p1, "25"),
        job_search("s4_probe", probe, 1, 1800),
        gate("g_s4", "fitness_e2e", p1, "s4_probe"),
        job_cmd("verify_sub420_rosse_b", [CLI, "verify", "--run", RUN_NARROW, "--designs", sub420], 5400),
        job_cmd("verify_sub420_next_b", [CLI, "verify", "--run", RUN_B, "--designs", "296434a0914f,b8d8b35a4016,c020cc62e878"], 3000),
        job_search("n420_d5f6_fit_c1", n420_fit, 80, 7800),
        job_search("n420_d5f6_v11_c1", n420_v11, 80, 7800),
        *neck_jobs,
        job_search("n400_748a_fit_c1", n400_fit, 80, 7800),
        job_search("n420_2964_fit_c1", n420b_fit, 80, 7800),
        job_cmd("w1_readout_p1", [PY, "docs/evidence/campaign_home_2026-12-11/readout.py", p1], 1800),
    ]
    night(p1, jobs)
    print("P1 staged:", len(jobs), "jobs")
    stage_later(p1)
    for p in (probe, n420_fit, n420_v11, n400_fit, n420b_fit):
        print("config", p)
    print("neck configs", len(neck_jobs))


def generic_arm(src_cfg: Path, name: str, *, seed: int, desc: str, algorithm: str = "cma", qd: dict | None = None,
                drop_brief_file: bool = False) -> str:
    """Copy an existing, previously-run config; switch on the upgraded scorer; optional CMA-ME block."""
    cfg = load(src_cfg)
    s = cfg["search"]
    s.update({"seed": seed, "fitness": "home_w1_v1"})
    s.pop("warm_start", None)
    if algorithm == "cma_me":
        s["algorithm"] = "cma_me"
        s["qd"] = qd
        s["infeasible_penalty"] = "flat"          # resample_strict is cma-only (config.py)
    cfg["description"] = desc
    if "brief" in cfg:                            # run snapshots embed the resolved brief; keep it
        cfg.pop("brief_file", None)
    return write(cfg, name)


def stage_later(p1: str) -> None:
    p2, p3, p4 = (p1.replace("_p1", s) for s in ("_p2", "_p3", "_p4"))
    RL = "docs/evidence/campaign_home_2026-12-11/resume_latest.py"
    PROMOTE = "docs/evidence/refill_home_2026-12-11/promote_latest.py"
    TURBO = "docs/evidence/campaign_home_2026-12-11/turbo_follow.py"
    BAYES = "C:/Users/hunte/Hrns/oc-wt/bo-study/bayes-venv/Scripts/python.exe"
    QD = {"descriptor_h": "mean_bw_h_deg", "descriptor_v": "mean_bw_v_deg", "bins_h": 8, "bins_v": 8}
    qd_cfg = generic_arm(OUT / "n420_d5f6_fit.yaml", "qd_n420_d5f6", seed=912221, algorithm="cma_me", qd=QD,
                         desc="CMA-ME (8x8 H/V beamwidth map) on the sub-420 v2p space, upgraded scorer as cell quality.")
    hyb_ab = generic_arm(ROOT / "examples/typologies/home_refill_2026-12-11/hyb_ab.yaml", "hyb_ab_fit", seed=912231,
                         desc="500-class hybrid (04d3 + apex radii) on the upgraded scorer.")
    hyb_ba = generic_arm(ROOT / "examples/typologies/home_refill_2026-12-11/hyb_ba.yaml", "hyb_ba_fit", seed=912232,
                         desc="500-class hybrid (cd7f + k/q) on the upgraded scorer.")
    crowe = generic_arm(ROOT / "scratch/closeout_queue_2026-12-10/geometry/configs/crowe_x_compact_w400_cma.yaml", "crowe_x_fit", seed=912241,
                        desc="Compact Crowe-X (osse_rollback) sub-400 lineage from the geometry review; upgraded scorer.")
    birad = generic_arm(ROOT / "scratch/closeout_queue_2026-12-10/geometry/configs/biradial_compact_portrait_w400_cma.yaml", "biradial_fit", seed=912251,
                        desc="Compact patent biradial (c>=0 coupled bounds) sub-400 lineage; upgraded scorer.")
    v2a = generic_arm(ROOT / "scratch/closeout_queue_2026-12-10/geometry/configs/crowe_v2a_compact_w400_cma.yaml", "v2a_fit", seed=912261,
                      desc="Compact Crowe V2A area/aspect (4 keys) sub-400 research lineage; upgraded scorer.")
    jobs2 = [
        gate("g_p2_disk", "disk", p2, "20"),
        gate("g_p2_req", "requires", p2, p1, "n420_d5f6_fit_c1", "n420_d5f6_v11_c1"),
        job_cmd("n420_d5f6_fit_c2", [PY, RL, "n420_d5f6_fit", "160"], 7800),
        job_cmd("n420_d5f6_v11_c2", [PY, RL, "n420_d5f6_v11", "160"], 7800),
        job_cmd("n400_748a_fit_c2", [PY, RL, "n400_748a_fit", "160"], 7800),
        job_cmd("n420_2964_fit_c2", [PY, RL, "n420_2964_fit", "160"], 7800),
        job_cmd("verify_n420_d5f6_fit", [PY, PROMOTE, "--config-name", "n420_d5f6_fit", "--top", "3"], 2400),
        job_cmd("verify_n420_d5f6_v11", [PY, PROMOTE, "--config-name", "n420_d5f6_v11", "--top", "3"], 2400),
        job_cmd("verify_n400_748a_fit", [PY, PROMOTE, "--config-name", "n400_748a_fit", "--top", "3"], 2400),
        job_cmd("verify_n420_2964_fit", [PY, PROMOTE, "--config-name", "n420_2964_fit", "--top", "3"], 2400),
        job_cmd("turbo_narrow", [BAYES, TURBO, "turbo", "--night", p2, "--family", "narrow",
                                 "--cma", "n420_d5f6_fit", "n400_748a_fit", "n420_2964_fit"], 9000),
        job_search("qd_n420_d5f6", qd_cfg, 150, 10800),
        job_cmd("readout_p2", [PY, "docs/evidence/campaign_home_2026-12-11/readout.py", p2], 1800),
    ]
    night(p2, jobs2)
    INST = "docs/evidence/campaign_home_2026-12-11/installed_campaign.py"
    inst_jobs = []
    for horn in ("LEAD-500", "LEAD-420"):
        inst_jobs.append(job_cmd(f"stage_{horn}", [PY, INST, "stage", horn, "12in"], 1800))
        inst_jobs.append(job_cmd(f"inst_{horn}_12in", [PY, INST, "solve", horn, "12in"], 1500))
        inst_jobs.append(job_cmd(f"stage_{horn}_10", [PY, INST, "stage", horn, "10in"], 1800))
        inst_jobs.append(job_cmd(f"inst_{horn}_10in", [PY, INST, "solve", horn, "10in"], 1500))
    jobs3 = [
        gate("g_p3_disk", "disk", p3, "20"),
        job_search("hyb_ab_fit", hyb_ab, 150, 10800),
        job_cmd("verify_hyb_ab_fit", [PY, PROMOTE, "--config-name", "hyb_ab_fit", "--top", "3"], 2400),
        job_search("crowe_x_fit", crowe, 120, 9000),
        job_cmd("verify_crowe_x_fit", [PY, PROMOTE, "--config-name", "crowe_x_fit", "--top", "2"], 2400),
        job_search("biradial_fit", birad, 120, 9000),
        job_cmd("verify_biradial_fit", [PY, PROMOTE, "--config-name", "biradial_fit", "--top", "2"], 2400),
        job_search("v2a_fit", v2a, 80, 6000),
        job_cmd("verify_v2a_fit", [PY, PROMOTE, "--config-name", "v2a_fit", "--top", "2"], 2400),
        job_search("hyb_ba_fit", hyb_ba, 150, 10800),
        job_cmd("verify_hyb_ba_fit", [PY, PROMOTE, "--config-name", "hyb_ba_fit", "--top", "3"], 2400),
        *inst_jobs,
        job_cmd("readout_p3", [PY, "docs/evidence/campaign_home_2026-12-11/readout.py", p3], 1800),
    ]
    night(p3, jobs3)
    jobs4 = [
        gate("g_p4_disk", "disk", p4, "20"),
        gate("g_p4_gain", "any_improved", p4, p2, "0.10", "n420_d5f6_fit_c2:2.75", "n400_748a_fit_c2:3.15",
             "n420_2964_fit_c2:2.88"),
        job_cmd("n420_d5f6_fit_c3", [PY, RL, "n420_d5f6_fit", "260"], 9000),
        job_cmd("n400_748a_fit_c3", [PY, RL, "n400_748a_fit", "260"], 9000),
        job_cmd("n420_2964_fit_c3", [PY, RL, "n420_2964_fit", "260"], 9000),
        job_cmd("turbo_narrow_r2", [BAYES, TURBO, "turbo", "--night", p4, "--family", "narrow_r2",
                                    "--cma", "n420_d5f6_fit", "n400_748a_fit", "n420_2964_fit"], 9000),
        job_cmd("verify_final_d5f6", [PY, PROMOTE, "--config-name", "n420_d5f6_fit", "--top", "3"], 2400),
        job_cmd("verify_final_748a", [PY, PROMOTE, "--config-name", "n400_748a_fit", "--top", "3"], 2400),
        job_cmd("verify_final_2964", [PY, PROMOTE, "--config-name", "n420_2964_fit", "--top", "3"], 2400),
        job_cmd("readout_p4", [PY, "docs/evidence/campaign_home_2026-12-11/readout.py", p4], 1800),
    ]
    night(p4, jobs4)
    for n, j in ((p2, jobs2), (p3, jobs3), (p4, jobs4)):
        print(n, "staged:", len(j), "jobs; caps h:", round(sum(x["timeout_s"] for x in j) / 3600, 1))


if __name__ == "__main__":
    main()
