"""Stage the Home campaign successor (r2/r3/r4). Writes night YAMLs; launches NOTHING.

Owner clarification 2026-12-11 (docs/plan/closeout_2026-12-10/11_QUEUE_RESUME_HANDOFF.md,
12_..._2026-12-11.md ACTIVE section). This is a continuation of the original P1-P4 campaign:

* r2 - narrow continuation to the authorized 160 physical valid, exact strict resume on the
  pinned run ids, with the compensated internal caps (authorized cap minus the proven uncharged
  tail): 153/153/151/151 in NARROW order (tails 7/7/9/9). The four configs are protected for this
  campaign only, so a width-pin verdict advises instead of stopping; refusal/timeout/resource
  guards still stop.
* r3 - the original compact/hybrid P3 arms and the fixed-pose installed controls (V2A held).
* r4 - the original P4 continuation, conditional on the frozen 0.10 deg any_improved gate.

W400-J is NOT in this successor (D-23): no duplicate physical question, no mixed score identity.
The old p1..p4 YAMLs, PAUSE files, receipts and run dirs are untouched. Re-run this script only
after reviewing the manifest; it refuses to overwrite an existing r2/r3/r4 night.

    .venv\\Scripts\\python.exe docs/evidence/campaign_home_2026-12-11/stage_successor_2026-12-11.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
NIGHTS = ROOT / "runs" / "nights"
PY = ".venv/Scripts/python.exe"
GATE = "docs/evidence/campaign_home_2026-12-11/gate.py"
READOUT = "docs/evidence/campaign_home_2026-12-11/readout.py"
PROMOTE = "docs/evidence/refill_home_2026-12-11/promote_latest.py"
TURBO = "docs/evidence/campaign_home_2026-12-11/turbo_follow.py"
INSTALLED = "docs/evidence/campaign_home_2026-12-11/installed_campaign.py"
PROTECTED = "docs/evidence/campaign_home_2026-12-11/protected_lanes_successor_2026-12-11.yaml"
BAYES = "C:/Users/hunte/Hrns/oc-wt/bo-study/bayes-venv/Scripts/python.exe"
CFG = "examples/typologies/campaign_home_2026-12-11"

ENV = {
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
    "VECLIB_MAXIMUM_THREADS": "1",
    "HORNLAB_GPU_LOCK": "refuse",
}

WATCHDOG = {"no_gain_valid": 0, "stall_valid": 0, "min_attempts": 50, "refusal_max": 0.5}

#: The four narrow arms: config stem, pinned run id, authorized physical cap 160, uncharged tail.
#: Tail order per B1 replay: b5551e 7, 24eb2d 7, 0b19f9 9, c0ec91 9 (evaluated-but-untold rows).
NARROW = (
    ("n420_d5f6_fit", "20261211T003653Z-screen-b5551e", 160, 7),
    ("n420_d5f6_v11", "20261211T011003Z-screen-24eb2d", 160, 7),
    ("n400_748a_fit", "20261211T015220Z-screen-0b19f9", 160, 9),
    ("n420_2964_fit", "20261211T022459Z-screen-c0ec91", 160, 9),
)


def cmd(job_id: str, argv: list[str], timeout: int, env: dict | None = None) -> dict:
    return {"id": job_id, "kind": "command", "argv": argv, "timeout_s": timeout,
            "env": dict(env or ENV)}


def gate(job_id: str, *args: str, timeout: int = 900) -> dict:
    return cmd(job_id, [PY, GATE, *args], timeout)


def search(job_id: str, config: str, budget: int, timeout: int, *, resume: str | None = None) -> dict:
    spec = {"id": job_id, "kind": "search", "config": f"{CFG}/{config}.yaml", "budget": budget,
            "mode": "screen", "timeout_s": timeout}
    if resume:
        spec["resume"] = f"runs/{resume}"
    spec["env"] = dict(ENV)
    return spec


def verify(job_id: str, night: str, source_job: str, top: int, timeout: int = 2400) -> dict:
    return cmd(job_id, [PY, PROMOTE, "--summary", night, "--job", source_job, "--top", str(top)],
               timeout)


def night(name: str, jobs: list[dict], *, protected: bool = False) -> Path:
    body: dict = {"night": name, "lane": "gpu"}
    if protected:
        body["protected_lanes"] = PROTECTED
    body["watchdog"] = dict(WATCHDOG)
    body["jobs"] = jobs
    text = yaml.safe_dump(body, sort_keys=False)
    target = NIGHTS / f"{name}.yaml"
    if target.exists():
        raise SystemExit(f"refusing to overwrite existing night {target}")
    NIGHTS.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")
    (HERE / f"{name}.yaml").write_text(text, encoding="utf-8", newline="\n")
    return target


def r2() -> None:
    jobs = [
        gate("g_r2_disk", "disk", "campaign_home_2026-12-11_r2", "25"),
        gate("g_r2_req", "requires", "campaign_home_2026-12-11_r2", "campaign_home_2026-12-11_p1",
             "n420_d5f6_fit_c1", "n420_d5f6_v11_c1", "n400_748a_fit_c1", "--min-valid", "30",
             "--expect-run-id", "n420_d5f6_fit_c1=20261211T003653Z-screen-b5551e",
             "--expect-run-id", "n420_d5f6_v11_c1=20261211T011003Z-screen-24eb2d",
             "--expect-run-id", "n400_748a_fit_c1=20261211T015220Z-screen-0b19f9"),
    ]
    for config, run_id, cap, tail in NARROW:
        internal = cap - tail
        jobs.append(search(f"{config}_c2", config, internal, 7800, resume=run_id))
    for config, run_id, _cap, _tail in NARROW:
        jobs.append(verify(f"verify_{config}_c2", "campaign_home_2026-12-11_r2",
                           f"{config}_c2", 3))
    jobs += [
        cmd("turbo_narrow", [BAYES, TURBO, "turbo", "--night", "campaign_home_2026-12-11_r2",
                             "--family", "narrow_r2",
                             "--run-dir", "runs/20261211T003653Z-screen-b5551e",
                             "--run-dir", "runs/20261211T015220Z-screen-0b19f9",
                             "--run-dir", "runs/20261211T022459Z-screen-c0ec91"], 9000),
        search("qd_n420_d5f6_w1", "qd_n420_d5f6_w1", 150, 10800),
        cmd("readout_r2", [PY, READOUT, "campaign_home_2026-12-11_r2"], 1800),
    ]
    night("campaign_home_2026-12-11_r2", jobs, protected=True)


def r3() -> None:
    jobs = [gate("g_r3_disk", "disk", "campaign_home_2026-12-11_r3", "20")]
    arms = (("hyb_ab_fit", 150, 10800, 3), ("crowe_x_fit", 120, 9000, 2),
            ("biradial_fit", 120, 9000, 2), ("hyb_ba_fit", 150, 10800, 3))
    for config, cap, timeout, top in arms:
        jobs.append(search(config, config, cap, timeout))
        jobs.append(verify(f"verify_{config}", "campaign_home_2026-12-11_r3", config, top))
    for leader, prefix in (("LEAD-500", "LEAD-500"), ("LEAD-420", "LEAD-420")):
        for size in ("12in", "10in"):
            jobs.append(cmd(f"stage_{prefix}_{size}",
                            [PY, INSTALLED, "stage", leader, size], 1800))
            jobs.append(cmd(f"inst_{prefix}_{size}", [PY, INSTALLED, "solve", leader, size], 1500))
    jobs.append(cmd("readout_r3", [PY, READOUT, "campaign_home_2026-12-11_r3"], 1800))
    night("campaign_home_2026-12-11_r3", jobs)


def r4() -> None:
    jobs = [
        gate("g_r4_disk", "disk", "campaign_home_2026-12-11_r4", "20"),
        gate("g_r4_gain", "any_improved", "campaign_home_2026-12-11_r4",
             "campaign_home_2026-12-11_r2", "0.10",
             "n420_d5f6_fit_c2:2.75", "n400_748a_fit_c2:3.15", "n420_2964_fit_c2:2.88"),
    ]
    # P4 caps: authorized physical 260. The internal counter cap is reduced by a conservative
    # one-population tail allowance (11) so the r2-stop tail cannot inflate the physical total:
    # 260 - 11 = 249. If the r2 tail is measured before r4 starts (it is known two nights earlier),
    # the parent may raise the cap to 260 - tail (<= 253) by editing this YAML; the conservative 249
    # never overspends. Strict resume refuses a shrink, so never go below the r2 internal cap.
    p4_internal = 260 - 11
    for config, run_id, _cap, _tail in NARROW:
        if config == "n420_d5f6_v11":
            continue  # the matched control is a P2 comparison, not a P4 continuation
        jobs.append(search(f"{config}_c3", config, p4_internal, 9000, resume=run_id))
    jobs.append(cmd("turbo_narrow_r2", [BAYES, TURBO, "turbo", "--night",
                                        "campaign_home_2026-12-11_r4", "--family", "narrow_r2",
                                        "--run-dir", "runs/20261211T003653Z-screen-b5551e",
                                        "--run-dir", "runs/20261211T015220Z-screen-0b19f9",
                                        "--run-dir", "runs/20261211T022459Z-screen-c0ec91"], 9000))
    for config, _run_id, _cap, _tail in NARROW:
        if config == "n420_d5f6_v11":
            continue
        jobs.append(verify(f"verify_final_{config}", "campaign_home_2026-12-11_r4",
                           f"{config}_c3", 3))
    jobs.append(cmd("readout_r4", [PY, READOUT, "campaign_home_2026-12-11_r4"], 1800))
    night("campaign_home_2026-12-11_r4", jobs, protected=True)


def main() -> int:
    r2()
    r3()
    r4()
    print("staged campaign_home_2026-12-11_r2/r3/r4 (no launch)")
    for name in ("r2", "r3", "r4"):
        p = NIGHTS / f"campaign_home_2026-12-11_{name}.yaml"
        print(f"  {p.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
