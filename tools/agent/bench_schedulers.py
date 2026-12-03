"""Compare pytest-xdist schedulers (``loadscope`` vs ``worksteal``) on a SMALL, bounded workload.

Why this exists
---------------
``.github/workflows/ci.yml`` runs ``-n 2 --dist loadscope`` on a 2-core runner: module-scoped
ordering keeps each module's fixtures shared in one worker (the repo's module fixtures build
guides/rows once). ``worksteal`` can shorten the tail by taking modules apart mid-flight, but it
may duplicate those module fixtures and it re-imports nothing -- the trade is measurable, not
arguable. This script runs the SAME small module set under both schedulers with the SAME thread
caps, one after the other, and prints a table so the choice is made on numbers.

Deliberately small: never run this against the whole suite, and never on a machine that is
already running a full pytest run (the comparison must be same-conditions, not "quiet").

Thread caps are forced into the child env (``OMP``/``OPENBLAS``/``MKL``/``NUMEXPR``/``VECLIB`` = 1).
AGENTS.md: without them the BLAS pools oversubscribe the runner and inflate native tests ~1.8x.

Usage (repo root)::

    .venv\\Scripts\\python.exe tools/agent/bench_schedulers.py
    .venv\\Scripts\\python.exe tools/agent/bench_schedulers.py --repeat 2 --workers 2
    .venv\\Scripts\\python.exe tools/agent/bench_schedulers.py --modules tests/test_gui_discovery.py

Output: a markdown table (also written to ``--json`` when given), exit 0 even when the tests fail
-- the point is the schedule, and a failing set is reported, not hidden.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

#: Offline modules that actually cost real time (~93 s single-process for 211 tests on the dev
#: box, 2026-12-01) and never touch the real repo's ``list_configs`` (whose seed gate materializes
#: every config in examples/ -- minutes, not seconds) nor the GPU/mesher/solver. The spread across
#: modules is what makes a scheduler comparison meaningful.
DEFAULT_MODULES = (
    "tests/test_dataset_store.py",
    "tests/test_search_campaign.py",
    "tests/test_objective_v7.py",
    "tests/test_scoring_view.py",
    "tests/test_param_catalog.py",
)

THREAD_ENV = {
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
    "VECLIB_MAXIMUM_THREADS": "1",
}

_COUNT_RE = re.compile(r"(\d+) (passed|failed|errors?|skipped|xfailed|xpassed)")


def _parse_counts(text: str) -> dict:
    counts: dict = {}
    for line in text.splitlines():
        if "passed" in line or "failed" in line or "error" in line:
            for n, kind in _COUNT_RE.findall(line):
                counts[kind] = int(n)
    return counts


def _junit(path: Path) -> dict:
    """Exact counters and the per-module time split from pytest's own junitxml.

    The text summary is not reliable here: pyproject's ``addopts`` already carries ``-q``, and a
    second ``-q`` (``-qq``) suppresses the count line entirely -- which is how an earlier version
    of this script reported an empty dict. junitxml is a pytest builtin, so no new dependency.
    """
    if not path.is_file():
        return {"counts": {}, "modules": {}}
    root = ET.parse(path).getroot()
    suites = root.findall("testsuite") or [root]
    cases = [c for s in suites for c in s.iter("testcase")]
    counts = {"passed": 0, "failed": 0, "skipped": 0}
    per_module: dict = {}
    for c in cases:
        t = float(c.get("time") or 0.0)
        module = _module_of(c.get("classname") or "")
        per_module[module] = round(per_module.get(module, 0.0) + t, 3)
        if c.find("failure") is not None or c.find("error") is not None:
            counts["failed"] += 1
        elif c.find("skipped") is not None:
            counts["skipped"] += 1
        else:
            counts["passed"] += 1
    return {"counts": counts, "modules": per_module}


def _module_of(classname: str) -> str:
    """junit ``classname`` ("tests.test_mod" / "tests.test_mod.TestClass") -> module path."""
    parts = classname.split(".")
    for i in range(len(parts), 0, -1):
        cand = ROOT.joinpath(*parts[:i]).with_suffix(".py")
        if cand.is_file():
            return "/".join(parts[:i]) + ".py"
    return classname


def run_once(dist: str, workers: int, modules, timeout_s: float) -> dict:
    cmd = [sys.executable, "-m", "pytest", *modules,
           "-n", str(workers), "--dist", dist, "-p", "no:cacheprovider", "-ra"]
    env = {**os.environ, **THREAD_ENV}
    env.pop("PYTEST_ADDOPTS", None)
    with tempfile.TemporaryDirectory(prefix="bench-sched-") as tmp:
        report = Path(tmp) / f"{dist}.xml"
        cmd.append(f"--junitxml={report}")
        t0 = time.perf_counter()
        try:
            proc = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True,
                                  timeout=timeout_s)
            wall = time.perf_counter() - t0
            out, rc = (proc.stdout or "") + (proc.stderr or ""), proc.returncode
        except subprocess.TimeoutExpired:
            return {"dist": dist, "workers": workers, "wall_s": None, "exit": None,
                    "counts": {}, "modules": {}, "note": f"timed out after {timeout_s:.0f}s"}
        measured = _junit(report)
    counts = measured["counts"] or _parse_counts(out)
    tail = "\n".join(out.strip().splitlines()[-4:])
    return {"dist": dist, "workers": workers, "wall_s": round(wall, 2), "exit": rc,
            "counts": counts, "modules": measured["modules"], "tail": tail}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--modules", nargs="+", default=list(DEFAULT_MODULES))
    ap.add_argument("--workers", type=int, default=2,
                    help="xdist workers (CI runs 2 on a 2-core runner)")
    ap.add_argument("--dist", nargs="+", default=["loadscope", "worksteal"],
                    choices=["loadscope", "worksteal", "loadfile"])
    ap.add_argument("--repeat", type=int, default=1, help="runs per scheduler; the table shows the best")
    ap.add_argument("--timeout", type=float, default=600.0, help="per-run wall clock guard (s)")
    ap.add_argument("--json", default=None, help="write the raw results here")
    args = ap.parse_args(argv)

    missing = [m for m in args.modules if not (ROOT / m).is_file()]
    if missing:
        print(f"missing test module(s): {', '.join(missing)}", file=sys.stderr)
        return 2

    print(f"workload: {len(args.modules)} modules, {args.workers} workers, thread caps forced")
    for m in args.modules:
        print(f"  - {m}")
    results = []
    for dist in args.dist:
        for i in range(max(1, args.repeat)):
            r = run_once(dist, args.workers, args.modules, args.timeout)
            r["repeat"] = i + 1
            results.append(r)
            wall = "timeout" if r["wall_s"] is None else f"{r['wall_s']:.2f}s"
            print(f"\n[{dist} #{i + 1}] wall {wall} exit {r['exit']} counts {r['counts']}")
            if r.get("tail"):
                print("  " + r["tail"].replace("\n", "\n  "))

    best: dict = {}
    for r in results:
        if r["wall_s"] is None:
            continue
        if r["dist"] not in best or r["wall_s"] < best[r["dist"]]["wall_s"]:
            best[r["dist"]] = r
    print("\n| scheduler | best wall | exit | passed | failed | vs fastest |")
    print("|---|---|---|---|---|---|")
    fastest = min((r["wall_s"] for r in best.values()), default=None)
    for dist in args.dist:
        r = best.get(dist)
        if r is None:
            print(f"| {dist} | — | — | — | — | — |")
            continue
        c = r["counts"]
        delta = "—" if not fastest else f"{r['wall_s'] - fastest:+.2f}s"
        print(f"| {dist} | {r['wall_s']:.2f}s | {r['exit']} | {c.get('passed', 0)} | "
              f"{c.get('failed', 0)} | {delta} |")

    # The workload's own shape, so a flat table is interpretable: a scheduler that balances can
    # only beat loadscope when one module dominates the summed test time.
    shape = next(iter(best.values()), None)
    if shape and shape.get("modules"):
        per = dict(sorted(shape["modules"].items(), key=lambda kv: kv[1], reverse=True))
        total = sum(per.values()) or 1.0
        print("\nworkload shape (summed test time per module, loadscope run):")
        for name, secs in per.items():
            print(f"  {name:<45} {secs:6.2f}s  {100 * secs / total:4.1f}%")

    exits = {r["exit"] for r in results}
    if args.json:
        Path(args.json).write_text(json.dumps(results, indent=2), encoding="utf-8")
    return 0 if exits == {0} else 1


if __name__ == "__main__":
    raise SystemExit(main())
