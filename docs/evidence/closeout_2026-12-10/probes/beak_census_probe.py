"""D-03 beak_v1 census-path probe (Phase 1.4).

Re-materialises 10 rows per parent-digest group through the strict-intake recipe path
(`design_from_recipe`, the path bo.data and the census use) and tabulates:
  shard:row, x = sha256(grid.knobs), recorded design_hash, re-materialised hash or refusal.

Also summarises the whole run: recorded hashes, distinct knob vectors, rebuilt hashes and whether
any two distinct knob vectors collapse to one rebuilt hash (the D-03 collapse test).

Usage:
  python scratch/closeout_code_2026-12-10/beak_census_probe.py --run-id ... --config ...
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from hornlab_search.config import load_config
from hornlab_search.design.generated import (GeneratorRecipeError, design_from_recipe,
                                             materialize)
from hornlab_search.design.space import DesignSpace
from hornlab_search.types import Design

def _repo_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / "hornlab_search" / "__init__.py").is_file() and (candidate / "dataset").is_dir():
            return candidate
    raise SystemExit("repo root (with hornlab_search/ and dataset/) not found from " + str(start))


ROOT = _repo_root(Path(__file__).resolve())
DATASET = ROOT / "dataset"


def _x_digest(params: dict) -> str:
    knobs = (params.get("grid") or {}).get("knobs")
    return hashlib.sha256(json.dumps(knobs, sort_keys=True).encode()).hexdigest()[:12]


def _parent(params: dict) -> str | None:
    rows = (params.get("grid") or {}).get("rows") or {}
    parent = rows.get("parent_rows") or {}
    return parent.get("implementation_sha256")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--per-group", type=int, default=10)
    args = ap.parse_args(argv)

    recs = []
    for shard_path in sorted(DATASET.glob("shard-*.jsonl")):
        shard_dir = shard_path.stem.split("-")[1]
        with shard_path.open("r", encoding="utf-8") as handle:
            for row, line in enumerate(handle):
                if args.run_id not in line:
                    continue
                rec = json.loads(line)
                if rec.get("run_id") != args.run_id:
                    continue
                recs.append((shard_dir, row, rec))
    print(f"rows for run {args.run_id}: {len(recs)}")

    space = DesignSpace.from_config(load_config(args.config))
    groups: dict[str, list] = defaultdict(list)
    for shard_dir, row, rec in recs:
        groups[_parent(rec.get("params") or {})].append((shard_dir, row, rec))

    for parent, items in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        print(f"\n== parent {(parent or '-')[:16]}  rows {len(items)}")
        print(f"{'shard:row':>12} {'x':>13} {'recorded':>13}  re-materialised")
        for shard_dir, row, rec in items[: args.per_group]:
            params = rec.get("params") or {}
            recipe = (rec.get("provenance") or {}).get("generator") or {}
            recorded = str(rec.get("design_hash"))
            try:
                design_from_recipe(space, recipe, expected_design_hash=recorded)
                outcome = "accepted"
            except GeneratorRecipeError as exc:
                outcome = f"REFUSED GeneratorRecipeError: {exc}"
            print(f"{shard_dir:>6}:{row:<5} {_x_digest(params):>13} {recorded:>13}  {outcome}")

    # Collapse test over the whole run: distinct knob vectors -> rebuilt hash.
    by_rebuilt: dict[str, set[str]] = {}
    rebuilt_of_x: dict[str, str] = {}
    errors = defaultdict(int)
    for shard_dir, row, rec in recs:
        params = rec.get("params") or {}
        recipe = (rec.get("provenance") or {}).get("generator") or {}
        x = _x_digest(params)
        if x not in rebuilt_of_x:
            try:
                rebuilt_params = materialize(space.gen, recipe.get("knobs") or {},
                                             dict(space.brief))
                h = Design("FREEFORM", rebuilt_params).hash()
            except Exception as exc:  # noqa: BLE001
                errors[type(exc).__name__] += 1
                continue
            rebuilt_of_x[x] = h
        if x in rebuilt_of_x:
            by_rebuilt.setdefault(rebuilt_of_x[x], set()).add(x)
    collapsed = {h: sorted(xs) for h, xs in by_rebuilt.items() if len(xs) > 1}
    print("\n== collapse test (whole run)")
    print(f"rows {len(recs)}  distinct x {len({_x_digest(r.get('params') or {}) for _, _, r in recs})}"
          f"  distinct rebuilt hashes {len(by_rebuilt)}  materialize errors {dict(errors)}")
    print(f"rebuilt hashes reached by >1 distinct x: {len(collapsed)}")
    for h, xs in list(collapsed.items())[:10]:
        print("  ", h, xs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
