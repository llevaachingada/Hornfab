"""D-03 beak_v1 identity probe (Phase 1.4).

Reads the dataset shard sidecars (metadata only), selects the rows of one run, and compares
the recorded ``design_hash`` with today's ``Design(family, params).hash()``. Groups rows by the
rows_bb_v1 parent implementation digest and prints 10 per group.

Usage:
  python scratch/closeout_code_2026-12-10/beak_probe.py --run-id 20261126T023830Z-screen-8991b8
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from hornlab_search.types import Design

def _repo_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / "hornlab_search" / "__init__.py").is_file() and (candidate / "dataset").is_dir():
            return candidate
    raise SystemExit("repo root (with hornlab_search/ and dataset/) not found from " + str(start))


ROOT = _repo_root(Path(__file__).resolve())
DATASET = ROOT / "dataset"


def _short(value: str | None, n: int = 12) -> str:
    return (value or "-")[:n]


def _parent_digest(params: dict) -> str | None:
    grid = params.get("grid") or {}
    rows = grid.get("rows") or {}
    parent = rows.get("parent_rows") or {}
    return parent.get("implementation_sha256")


def _knob_digest(params: dict) -> str:
    grid = params.get("grid") or {}
    rows = grid.get("rows") or {}
    knobs = rows.get("knobs") or {}
    return hashlib.sha256(json.dumps(knobs, sort_keys=True).encode()).hexdigest()[:12]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--per-group", type=int, default=10)
    ap.add_argument("--dataset", default=str(DATASET))
    args = ap.parse_args(argv)

    dataset = Path(args.dataset)
    rows = []
    for shard_path in sorted(dataset.glob("shard-*.jsonl")):
        shard = int(shard_path.stem.split("-")[1])
        with shard_path.open("r", encoding="utf-8") as handle:
            for line_no, line in enumerate(handle):
                if args.run_id not in line:
                    continue
                rec = json.loads(line)
                if rec.get("run_id") != args.run_id:
                    continue
                rows.append((shard, line_no, rec))

    print(f"rows for run {args.run_id}: {len(rows)}")
    groups: dict[str, list] = defaultdict(list)
    for shard, line_no, rec in rows:
        groups[_parent_digest(rec.get("params") or {})].append((shard, line_no, rec))

    summary = []
    for parent, items in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        print(f"\n== parent {_short(parent, 16)}  rows {len(items)}")
        print(f"{'shard:row':>12} {'x(knob)':>12} {'recorded':>12} {'recomputed':>12} {'eq':>3}")
        mismatches = 0
        hashes = defaultdict(set)
        for shard, line_no, rec in items:
            params = rec.get("params") or {}
            family = rec.get("family")
            recorded = rec.get("design_hash")
            try:
                recomputed = Design(str(family), dict(params)).hash()
            except Exception as exc:  # noqa: BLE001
                recomputed = f"ERR:{type(exc).__name__}"
            hashes[recomputed].add(_knob_digest(params))
            eq = "Y" if recomputed == recorded else "N"
            if eq == "N":
                mismatches += 1
        picked = items[: args.per_group]
        for shard, line_no, rec in picked:
            params = rec.get("params") or {}
            family = rec.get("family")
            recorded = rec.get("design_hash")
            try:
                recomputed = Design(str(family), dict(params)).hash()
            except Exception as exc:  # noqa: BLE001
                recomputed = f"ERR:{type(exc).__name__}"
            print(f"{shard:>6}:{line_no:<5} {_knob_digest(params):>12} "
                  f"{_short(recorded):>12} {_short(recomputed):>12} "
                  f"{'Y' if recomputed == recorded else 'N':>3}")
        collapse = {h: vs for h, vs in hashes.items() if len(vs) > 1}
        summary.append({
            "parent": parent, "rows": len(items), "mismatches": mismatches,
            "distinct_recomputed": len(hashes),
            "collapsed_hashes": {h: sorted(vs) for h, vs in collapse.items()},
        })
    print("\n== summary")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
