"""Campaign adapter for existing scalar TuRBO and paired finer-grid checks."""
import argparse
import json
import os
import shutil
from pathlib import Path

from readout import NIGHT, ROOT, base, eligible, order

CONFIGS = ROOT / "examples/typologies/home_next_2026-12-09"
OUT = NIGHT / "refine"


def task(arm, summary):
    row = summary.get("cma_"+arm, {})
    if not row.get("run_dir"):
        return None
    run = Path(row["run_dir"])
    path = CONFIGS / (arm+".yaml")
    cfg, space = base.resolve_config(path)
    meta = json.loads((run/"run.json").read_text())
    if meta["config_sha"] != base.rundir.config_sha(cfg.raw) or meta["mode"] != "screen":
        raise ValueError(f"{arm} identity mismatch")
    return dict(arm=arm, runs=[run], config=path, cfg=cfg, space=space)


def warm(t):
    saved, rows = base.cohort(t["runs"][0], t["cfg"], t["space"])
    seed = next((m for _,m in saved if m["n"] == 0), None)
    valid = [m for m in rows.values() if eligible(m)]
    if not seed or len(rows) < 100 or not valid:
        return None
    best = min(valid, key=order)
    gain = seed["worst_rms_deg"]-best["worst_rms_deg"]
    print(t["arm"],len(rows),"unique, gain",gain,flush=True)
    if gain < 0.2:
        return None
    t.update(rows=rows,qualifying=[best])
    return t


def verify(t):
    folder = OUT / t["arm"]
    extra = OUT / "bo" / ("turbo_"+t["arm"])
    if (extra / "search.ndjson").exists():
        t["runs"].append(extra)
    picks = {}
    for run in t["runs"]:
        for raw, m in base.measured_rows(run):
            if eligible(m):
                picks[m["design"]] = (raw,m)
    results = []
    for raw,m in sorted(picks.values(),key=lambda pair:order(pair[1]))[:2]:
        design = base.Design(raw["family"],raw["params"])
        x = t["space"].normalize(design)
        if t["space"].denormalize(x).hash() != m["design"]:
            raise ValueError("verify design changed")
        dest = folder / "verify" / m["design"]
        if not (dest / "search.ndjson").exists():
            problem = base.problem(t,dest,"verify",1)
            problem.solve(x,"verify")
        rows = base.measured_rows(dest)
        if len(rows) != 1 or rows[0][1]["design"] != m["design"]:
            raise ValueError("unverified design")
        results.append(dict(screen=m,verify=rows[0][1]))
        base.result(folder/"pairs.json",results)
    if not results:
        print("No product-fit screen with both means in range")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["bo","a","b","finish"])
    action = parser.parse_args().action
    summary = {j["id"]:j for j in base.ndjson(NIGHT/"summary.jsonl")}
    base.bench.OUT = OUT
    if shutil.disk_usage(ROOT).free < 4*1024**3:
        raise RuntimeError("less than 4 GiB free")
    if action == "bo":
        if (OUT/"bo/turbo.json").exists():
            return
        tasks = [t for arm in ("a","b") if (t:=task(arm,summary)) and warm(t)]
        if not tasks:
            base.result(OUT/"bo/turbo.json",dict(status="held",reason="100 unique and 0.2 degree gain required"))
            return
    else:
        current = task(action,summary)
        if not current:
            raise RuntimeError("missing screen run")
    os.environ["HORNLAB_GPU_LOCK"]="refuse"
    from hornlab_search.solve import worker
    with base.gpu_lock("home_next "+action,runs_root=ROOT/"runs",policy="refuse"):
        worker.install_handlers()
        try:
            if action=="bo":
                base.turbo(tasks,OUT/"bo")
            else:
                verify(current)
        finally:
            worker.detach()


if __name__ == "__main__":
    main()
