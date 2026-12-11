"""Campaign-only adapter for fresh CMA data, the benchmark TuRBO arm and verify meshes."""

import argparse
import json
import math
import os
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # docs/evidence/<campaign>/turbo_follow.py
sys.path.insert(0, str(ROOT))
from hornlab_search.config import load_config
from hornlab_search.design.space import DesignSpace
from hornlab_search.explorer.query import HOME_PLANES, HOME_TOP_HZ
from hornlab_search.search import rundir
from hornlab_search.search.campaign_size_policy import require_constant_angle, require_new_campaign
from hornlab_search.search.gpulock import GpuBusyError, gpu_lock
from hornlab_search.types import Design
from tools.analysis import optimizer_benchmark as bench

BUDGET = 100
MIN_GAIN = 0.5
ROUNDING_EPSILON = 1e-9


def ndjson(path):
    with path.open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def measure(row):
    """Explorer's bands and log-frequency weights, with a separate angle miss."""
    m = row.get("metrics") or {}
    f = np.asarray(m.get("freqs_hz", []), dtype=float)
    if f.size == 0 or f.min() > 900.0 or f.max() < 7500.0:
        return None
    size = row.get("size_feasibility") or {}
    dims = [size.get(k) for k in ("width_mm", "height_mm", "depth_mm")]
    if any(v is None or not math.isfinite(v) for v in dims):
        return None
    out = {
        "design": row["design_hash"],
        "n": row["n"],
        "size_mm": dims,
        "J": row.get("objective"),
        "angle_miss": 0.0,
    }
    for plane, start, low, high in HOME_PLANES:
        use = (f >= start) & (f <= HOME_TOP_HZ)
        y = np.asarray(m.get(f"bw_{plane}_deg", []), dtype=float)
        if use.sum() < 5 or y.shape != f.shape or not np.isfinite(y[use]).all():
            return None
        dx = np.diff(np.log2(f[use]))
        w = np.pad(dx, (0, 1)) + np.pad(dx, (1, 0))
        w /= w.sum()
        angle = float(w @ y[use])
        out[f"{plane}_deg"] = angle
        out[f"{plane}_rms_deg"] = float(np.sqrt(w @ (y[use] - angle) ** 2))
        miss = max(0.0, low - angle, angle - high)
        if miss > ROUNDING_EPSILON:
            out["angle_miss"] += miss
    out["worst_rms_deg"] = max(out["h_rms_deg"], out["v_rms_deg"])
    out["target_met"] = (
        dims[0] <= 500 + ROUNDING_EPSILON and out["angle_miss"] == 0 and out["worst_rms_deg"] <= 3
    )
    return out


def rank(row):
    return (
        row["size_mm"][0] > 500 + ROUNDING_EPSILON,
        row["angle_miss"] > 0,
        row["worst_rms_deg"] + row["angle_miss"],
        row["worst_rms_deg"],
        row["design"],
    )


def resolve_config(path):
    cfg = load_config(path)
    require_constant_angle(cfg)
    require_new_campaign(cfg)
    return cfg, DesignSpace.from_config(cfg)


def measured_rows(run):
    return [
        (r, m) for r in ndjson(run / "search.ndjson") if r.get("ok") and (m := measure(r)) is not None
    ]


def cohort(run, cfg, space):
    meta = json.loads((run / "run.json").read_text(encoding="utf-8"))
    if meta.get("config_sha") != rundir.config_sha(cfg.raw) or meta.get("mode") != "screen":
        raise ValueError(f"CMA run has a different resolved config/fidelity: {run}")
    saved = measured_rows(run)
    rows = {}
    for r, m in saved:
        d = Design(r["family"], r["params"])
        x = space.normalize(d)
        if space.denormalize(x).hash() != r["design_hash"]:
            continue
        if r.get("objective_version") != cfg.objective_version or not math.isfinite(r["objective"]):
            continue
        rows.setdefault(m["design"], dict(m, x=x.tolist(), source="cma"))
    return saved, rows


def best_three(tasks):
    candidates = {}
    for task in tasks:
        for run in task["runs"]:
            for raw, m in measured_rows(run):
                key = m["design"]
                if key not in candidates or rank(m) < rank(candidates[key][0]):
                    candidates[key] = (m, raw, task)
    return sorted(candidates.values(), key=lambda item: rank(item[0]))[:3]


class UniqueProblem(bench.Problem):
    """Budget counts new physical candidates, including when archive caches are present."""

    def solve(self, x, source):
        if len(self.rows) >= self.budget or self.draws >= bench.MAX_DRAWS:
            raise bench.Stop
        d = self.space.denormalize(x)
        if d.hash() in self.seen:
            self.draws += 1
            return None
        val = super().solve(x, source)
        if val is not None:
            self.seen.add(d.hash())
        return val


def problem(task, folder, mode, budget):
    path = task["config"]
    name = path.stem
    bench.PROBLEMS = {name: str(path)}
    bench.BRIEF = (path.parent / task["cfg"].raw["brief_file"]).resolve()
    p = UniqueProblem(name, folder, mode=mode, budget=budget, cache=mode)
    if rundir.config_sha(p.cfg.raw) != rundir.config_sha(task["cfg"].raw):
        raise ValueError("benchmark and stock CMA resolve different configs")
    p.seen = set()
    return p


def load_tasks(args, summary):
    jobs = {row["id"]: row for row in summary}
    for arm in args.cma:
        # campaign_home_2026-12-11 copy: configs live in examples/typologies/campaign_home_2026-12-11 and the
        # run is the newest screen run of that config name (CMA chunks resume one run dir).
        path = ROOT / "examples/typologies/campaign_home_2026-12-11" / f"{arm}.yaml"
        cfg, space = resolve_config(path)
        sys.path.insert(0, str(ROOT / "docs/evidence/refill_home_2026-12-11"))
        from promote_latest import newest_run
        found = newest_run(arm)
        if found is None:
            print(f"{arm}: no CMA run for this config")
            continue
        run = found.resolve()
        saved, rows = cohort(run, cfg, space)
        seed = next((m for _, m in saved if m["n"] == 0), None)
        qualifying = [
            m
            for m in rows.values()
            if seed
            and m["size_mm"][0] <= 500 + ROUNDING_EPSILON
            and m["angle_miss"] <= seed["angle_miss"] + ROUNDING_EPSILON
            and seed["worst_rms_deg"] - m["worst_rms_deg"] >= MIN_GAIN
        ]
        print(
            f"{arm}: {len(saved)} measurable; {len(rows)} unique round trips; "
            f"{len(qualifying)} with at least {MIN_GAIN} deg gain"
        )
        yield {
            "arm": arm,
            "config": path,
            "cfg": cfg,
            "space": space,
            "runs": [run],
            "rows": rows,
            "qualifying": qualifying,
        }


def result(path, payload):
    bench.write(path, payload)
    print(json.dumps(payload, indent=2), flush=True)


def turbo(tasks, folder):
    eligible = [t for t in tasks if len(t["rows"]) >= BUDGET and t["qualifying"]]
    if not eligible:
        result(folder / "turbo.json", {"status": "held", "reason": "CMA row floor or wobble gate"})
        return
    task = min(eligible, key=lambda t: rank(min(t["qualifying"], key=rank)))
    warm = [
        {"n": i, "J": m["J"], "design": d, "x": m["x"], "source": "cma"}
        for i, (d, m) in enumerate(task["rows"].items())
    ]
    if shutil.disk_usage(ROOT).free < 4 * 1024**3:
        raise RuntimeError("less than 4 GiB of disk space before BO")
    p = problem(task, folder / f"turbo_{task['arm']}", "screen", len(warm) + BUDGET)
    p.rows = warm.copy()
    p.seen = set(task["rows"])
    try:
        bench.run_turbo(p, task["cfg"].search.seed)
    except bench.Stop:
        pass
    result(
        folder / "turbo.json",
        {
            "status": "complete" if len(p.rows) == p.budget else "early_stop",
            "cma_rows": len(warm),
            "new_rows": len(p.rows) - len(warm),
            "draws": p.draws,
            "arm": task["arm"],
            "run": str(p.run_dir),
        },
    )


def verify(tasks, folder):
    for task in tasks:
        run = folder / f"turbo_{task['arm']}"
        if (run / "search.ndjson").is_file():
            task["runs"].append(run)
    picks = best_three(tasks)
    out = []
    for screen, raw, task in picks:
        d = Design(raw["family"], raw["params"])
        x = task["space"].normalize(d)
        if task["space"].denormalize(x).hash() != screen["design"]:
            out.append({"screen": screen, "verify_status": "design_round_trip_failed"})
            continue
        p = problem(task, folder / "verify" / screen["design"], "verify", 1)
        J = p.solve(x, "verify")
        rows = measured_rows(p.run_dir)
        out.append(
            {
                "screen": screen,
                "verify_status": "ok" if J is not None and rows else "unmeasured",
                "verify": rows[0][1] if rows else None,
            }
        )
        result(folder / "verify_progress.json", {"picks": out})
    result(
        folder / "verify.json",
        {"picks": out, "status": "complete" if out else "no_measurable_screen_rows"},
    )


def readout(folders, out):
    lines = [
        "# Home reseed verification",
        "",
        "H and V are angle ± RMS wobble in degrees. Target is 75–85° H and 45–55° V,"
        " at most 3° RMS in each plane and at most 500 mm wide.",
        "",
        "| Family | Best verified design | W × H × D (mm) | H | V | Target |",
        "|---|---|---|---|---|---|",
    ]
    for family in folders:
        folder = out / family
        done = folder / "verify.json"
        path = done if done.is_file() else folder / "verify_progress.json"
        if not path.is_file():
            lines.append(f"| {family} | — | — | — | — | Verify pending or failed |")
            continue
        picks = json.loads(path.read_text(encoding="utf-8"))["picks"]
        candidates = [pick["verify"] for pick in picks if pick["verify_status"] == "ok"]
        if not candidates:
            lines.append(f"| {family} | — | — | — | — | No measurable verify result |")
            continue
        best = min(candidates, key=rank)
        dims = " × ".join(f"{v:.1f}" for v in best["size_mm"])
        h = f"{best['h_deg']:.1f} ± {best['h_rms_deg']:.1f}"
        v = f"{best['v_deg']:.1f} ± {best['v_rms_deg']:.1f}"
        outcome = "Met" if best["target_met"] else "Missed"
        if path != done:
            outcome += " (partial verification)"
        lines.append(f"| {family} | `{best['design']}` | {dims} | {h} | {v} | {outcome} |")
    out.mkdir(parents=True, exist_ok=True)
    (out / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("turbo", "verify", "report"))
    parser.add_argument("--night", required=True)
    parser.add_argument("--family", nargs="+", required=True)
    parser.add_argument("--cma", nargs="+")
    args = parser.parse_args()
    night = ROOT / "runs" / "nights" / args.night
    bench.OUT = night / "reseed_results"
    if args.action == "report":
        readout(args.family, bench.OUT)
        return 0
    if not args.cma or len(args.family) != 1:
        parser.error("turbo and verify require one family and at least one CMA job")
    family = args.family[0]
    folder = bench.OUT / family
    done = folder / f"{args.action}.json"
    if done.exists():
        print(f"Existing result: {done}")
        return 0
    tasks = list(load_tasks(args, ndjson(night / "summary.jsonl")))
    os.environ["HORNLAB_GPU_LOCK"] = "refuse"
    from hornlab_search.solve import worker

    try:
        with gpu_lock(f"reseed {args.action} {family}", runs_root=ROOT / "runs", policy="refuse"):
            worker.install_handlers()
            try:
                {"turbo": turbo, "verify": verify}[args.action](tasks, folder)
            finally:
                worker.detach()
    except GpuBusyError as exc:
        print(exc, file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
