"""Phase 1.6 cohort labelling: runs started 2026-12-09T20:00Z .. 2026-12-10T23:59Z.

Reads runs/*/run.json (read-only) and groups runs by run.json.lib_shas.hornlab_search, printing
started_utc, run id, config, mode and the lib sha. Marks the known non-poolable cohorts:
23ccca8b (optimised grid, rows_bb digest e339...) and 0d1e30f6 / 118fae69 (reverted, 3c0e...).
"""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

def _repo_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / "hornlab_search" / "__init__.py").is_file() and (candidate / "dataset").is_dir():
            return candidate
    raise SystemExit("repo root (with hornlab_search/ and dataset/) not found from " + str(start))


ROOT = _repo_root(Path(__file__).resolve())
RUNS = ROOT / "runs"
START = datetime(2026, 12, 9, 20, 0, tzinfo=timezone.utc)
END = datetime(2026, 12, 11, 0, 0, tzinfo=timezone.utc)
NON_POOLABLE = {
    "23ccca8b": "optimised grid memory (rows_bb digest e339...) - non-poolable",
    "0d1e30f6": "reverted grid (rows_bb digest 3c0e...) - non-poolable",
    "118fae69": "reverted grid (rows_bb digest 3c0e...) - non-poolable",
}


def _parse(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        value = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def main() -> int:
    groups: dict[str, list[dict]] = defaultdict(list)
    skipped = 0
    for run_json in sorted(RUNS.glob("*/run.json")):
        try:
            meta = json.loads(run_json.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            skipped += 1
            continue
        started = _parse(meta.get("started_utc") or meta.get("created_utc"))
        if started is None or not (START <= started < END):
            continue
        sha = str((meta.get("lib_shas") or {}).get("hornlab_search") or "<none>")
        groups[sha[:12]].append({
            "run": run_json.parent.name,
            "started_utc": started.isoformat(),
            "config": meta.get("config_name"),
            "mode": meta.get("mode"),
            "status": meta.get("status"),
        })

    print(f"runs parsed: {sum(len(v) for v in groups.values())} (unreadable: {skipped})")
    for sha, items in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        marker = NON_POOLABLE.get(sha)
        print(f"\n== hornlab_search sha {sha}  runs {len(items)}"
              + (f"  [{marker}]" if marker else ""))
        for item in sorted(items, key=lambda r: r["started_utc"]):
            print(f"  {item['started_utc']}  {item['run']:<46} {item['mode'] or '':<10} "
                  f"{item['config'] or ''}")
    print("\nnon-poolable rule: rows-family statistics must never mix these cohorts with any other.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
