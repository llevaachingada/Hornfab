"""D-03 beak_v1 identity diff probe (Phase 1.4, predicate 3).

For one recorded row per parent-digest group: rebuild the design through the strict-intake
recipe path (materialize from provenance.generator) and diff the hash-input params against the
recorded params. Prints the differing paths only.

Usage:
  python scratch/closeout_code_2026-12-10/beak_diff.py --run-id ... --config ...
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from hornlab_search.config import load_config
from hornlab_search.design.generated import materialize
from hornlab_search.design.space import DesignSpace
from hornlab_search.types import Design

def _repo_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / "hornlab_search" / "__init__.py").is_file() and (candidate / "dataset").is_dir():
            return candidate
    raise SystemExit("repo root (with hornlab_search/ and dataset/) not found from " + str(start))


ROOT = _repo_root(Path(__file__).resolve())
DATASET = ROOT / "dataset"


def _load_row(shard_dir: str, row: int) -> dict:
    path = DATASET / f"shard-{shard_dir}.jsonl"
    with path.open("r", encoding="utf-8") as handle:
        for index, line in enumerate(handle):
            if index == row:
                return json.loads(line)
    raise SystemExit(f"row {row} not found in {path}")


def _diff(a, b, path="$"):
    """Yield (path, a_value, b_value) for every leaf difference."""
    if type(a) is not type(b):
        yield path, a, b
        return
    if isinstance(a, dict):
        for key in sorted(set(a) | set(b)):
            if key not in a:
                yield f"{path}.{key}", "<missing>", b[key]
            elif key not in b:
                yield f"{path}.{key}", a[key], "<missing>"
            else:
                yield from _diff(a[key], b[key], f"{path}.{key}")
        return
    if isinstance(a, list):
        if len(a) != len(b):
            yield f"{path}.len", len(a), len(b)
            return
        for i, (x, y) in enumerate(zip(a, b)):
            yield from _diff(x, y, f"{path}[{i}]")
        return
    if a != b:
        yield path, a, b


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--row", action="append", required=True,
                    help="sharddir:row, e.g. 0106:317")
    args = ap.parse_args(argv)

    cfg = load_config(args.config)
    space = DesignSpace.from_config(cfg)
    brief = dict(space.brief)

    for spec_row in args.row:
        shard_dir, row = spec_row.split(":")
        rec = _load_row(shard_dir, int(row))
        recorded_params = rec["params"]
        recipe = (rec.get("provenance") or {}).get("generator") or {}
        print(f"\n=== {shard_dir}:{row} recorded={rec.get('design_hash')} "
              f"family={rec.get('family')}")
        print("recipe keys:", sorted(recipe))
        spec = recipe.get("spec")
        print("spec == space.gen:", spec == space.gen)
        if spec != space.gen:
            for item in list(_diff(spec, space.gen, "spec"))[:20]:
                print("  spec diff:", item)
        knobs = recipe.get("knobs") or {}
        print("knob keys == seed_knobs:", set(knobs) == set(space.seed_knobs),
              f"({len(knobs)} vs {len(space.seed_knobs)})")
        try:
            rebuilt_params = materialize(space.gen, knobs, brief)
        except Exception as exc:  # noqa: BLE001
            print(f"materialize refused: {type(exc).__name__}: {exc}")
            continue
        rebuilt = Design("FREEFORM", rebuilt_params)
        print("rebuilt hash:", rebuilt.hash())
        print("rebuilt == recorded params:", rebuilt_params == recorded_params)
        diffs = list(_diff(recorded_params, rebuilt_params, "params"))
        print(f"param leaf differences: {len(diffs)}")
        for item in diffs[:30]:
            print("  diff:", item)
        if len(diffs) > 30:
            print(f"  [... {len(diffs) - 30} more ...]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
