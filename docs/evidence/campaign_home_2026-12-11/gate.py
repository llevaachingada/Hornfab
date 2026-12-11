"""Gate jobs for the Home campaign 2026-12-11 (CPU only; never touches a lock, config or run).

Each gate prints one JSON receipt, appends it to gate_receipts.jsonl beside this file, and on a
failed condition writes ``runs/nights/<night>/STOP`` so the runner stops that night before its
next job (later nights in the same queue still run and start with their own gate).

    gate.py fitness_e2e  <night> <job_id>                  # G-S4: the job's best row carries the fitness terms
    gate.py disk         <night> <min_free_gib>
    gate.py requires     <night> <src_night> <job_id> [...] # prerequisite jobs exited 0, 75 (watchdog) or 124 (timeout) with valid rows
    gate.py improved     <night> <src_night> <job_id> <ref_worst_deg> <min_gain_deg>
                         # continue only if the job's best eligible W1 worst-plane RMS beat ref by min_gain
    gate.py any_improved <night> <src_night> <min_gain_deg> <job_id>:<ref> [...]

All conditions are frozen here before any result exists (D-19 / R-10).
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NIGHTS = ROOT / "runs" / "nights"
GIB = 1024 ** 3


def summary(night: str) -> dict:
    p = NIGHTS / night / "summary.jsonl"
    if not p.is_file():
        return {}
    rows = (json.loads(s) for s in p.read_text(encoding="utf-8-sig").splitlines() if s.strip())
    return {r["id"]: r for r in rows}


def rows_of(run_dir: Path) -> list[dict]:
    f = run_dir / "search.ndjson"
    if not f.is_file():
        return []
    return [json.loads(s) for s in f.read_text(encoding="utf-8").splitlines() if s.strip()]


def best_eligible_worst(run_dir: Path) -> float | None:
    """Best W1 worst-plane RMS among rows whose H/V means sit in the Home windows."""
    from hornlab_search.metrics import home_measurement as hm

    best = None
    for r in rows_of(run_dir):
        h = r.get("design_hash")
        f = run_dir / "designs" / str(h) / "response.npz"
        if not h or not f.is_file():
            continue
        z = np.load(f)
        m = hm.measure_home(h_freqs_hz=z["freqs_hz"], h_angles_deg=z["h_angles_deg"], h_spl_db=z["spl_h_db"],
                            v_freqs_hz=z["freqs_hz"], v_angles_deg=z["v_angles_deg"], v_spl_db=z["spl_v_db"],
                            policy=hm.HOME_POLICY_V1)
        k = hm.measurement_order_key(m)
        if k.worst_plane_rms_deg is None:
            continue
        if not (75.0 <= m.h.mean.value <= 85.0 and 45.0 <= m.v.mean.value <= 55.0):
            continue
        best = k.worst_plane_rms_deg if best is None else min(best, k.worst_plane_rms_deg)
    return best


def receipt(night: str, check: str, reason: str | None, **extra) -> int:
    rec = {"night": night, "check": check, "status": "held" if reason else "admitted", "reason": reason, **extra}
    with (HERE / "gate_receipts.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, default=str) + "\n")
    print(json.dumps(rec, default=str), flush=True)
    if reason:
        stop = NIGHTS / night / "STOP"
        stop.parent.mkdir(parents=True, exist_ok=True)
        stop.write_text(f"campaign_home_2026-12-11 gate {check} held: {reason}\n", encoding="utf-8")
        return 2
    return 0


def job_run_dir(src_night: str, job: str) -> Path | None:
    row = summary(src_night).get(job)
    if not row or not row.get("run_dir"):
        return None
    return Path(row["run_dir"])


def main(argv: list[str]) -> int:
    check, night, *rest = argv
    if check == "disk":
        free = shutil.disk_usage(ROOT).free
        need = float(rest[0]) * GIB
        return receipt(night, check, None if free >= need else f"free {free / GIB:.1f} GiB < {rest[0]}",
                       free_gib=round(free / GIB, 2))
    if check == "fitness_e2e":
        job = rest[0]
        rd = job_run_dir(night, job)
        rows = rows_of(rd) if rd else []
        ok = [r for r in rows if not r.get("error")]
        if not ok:
            return receipt(night, check, f"no valid row for {job}", run_dir=rd)
        t = ok[0].get("terms") or {}
        need = ("J_v11", "fit_raw", "fit_A1", "w1_worst_rms_deg", "fitness_id")
        missing = [k for k in need if k not in t]
        obj = float(ok[0].get("objective"))
        expect = min(float(t.get("fit_raw", np.nan)), 500.0)
        bad = missing or not np.isclose(obj, expect, rtol=0, atol=1e-9) or t.get("fitness_id") != "home_w1_v1"
        return receipt(night, check, f"fitness terms wrong: missing={missing} objective={obj} expect={expect}"
                       if bad else None, run_dir=rd, objective=obj, J_v11=t.get("J_v11"))
    if check == "requires":
        src, *jobs = rest
        s = summary(src)
        for j in jobs:
            r = s.get(j)
            if r is None or r.get("exit_code") not in (0, 75, 124) or not r.get("evals_ndjson"):
                return receipt(night, check, f"prerequisite {j} not usable: {None if r is None else r.get('exit_code')}")
        return receipt(night, check, None, jobs=jobs)
    if check == "improved":
        src, job, ref, gain = rest[0], rest[1], float(rest[2]), float(rest[3])
        rd = job_run_dir(src, job)
        best = best_eligible_worst(rd) if rd else None
        ok = best is not None and best <= ref - gain
        return receipt(night, check, None if ok else f"{job} best eligible worst {best} not <= {ref} - {gain}",
                       job=job, best=best, ref=ref, gain=gain)
    if check == "any_improved":
        src, gain, *pairs = rest
        results = {}
        for p in pairs:
            job, ref = p.split(":")
            rd = job_run_dir(src, job)
            best = best_eligible_worst(rd) if rd else None
            results[job] = {"best": best, "ref": float(ref),
                            "ok": best is not None and best <= float(ref) - float(gain)}
        ok = any(v["ok"] for v in results.values())
        return receipt(night, check, None if ok else "no arm improved by the frozen margin", results=results)
    raise SystemExit(f"unknown check {check}")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
