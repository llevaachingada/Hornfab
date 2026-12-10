"""Re-solve the top screen designs of a refill arm at the verify tier (GPU job; queued by the night).

    promote_latest.py --run runs/<dir> --top 3          # a known run dir (resumes)
    promote_latest.py --config-name hyb_ab_union --top 3 # newest screen run whose run.json config_name matches

Refuses (exit 2) when no matching run exists or the run has no valid rows. Never edits a run.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def newest_run(config_name: str) -> Path | None:
    hits = []
    for rj in (ROOT / "runs").glob("2026121*-screen-*/run.json"):
        try:
            meta = json.loads(rj.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if meta.get("config_name") == config_name:
            hits.append((meta.get("created_utc") or meta.get("started_utc") or "", rj.parent))
    return max(hits)[1] if hits else None


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--run")
    g.add_argument("--config-name")
    ap.add_argument("--top", type=int, default=3)
    a = ap.parse_args()
    run = (ROOT / a.run) if a.run else newest_run(a.config_name)
    if run is None or not (run / "search.ndjson").is_file():
        print(f"promote REFUSED: no screen run found for {a.run or a.config_name}")
        return 2
    print(f"promote: verify top {a.top} of {run.relative_to(ROOT).as_posix()}", flush=True)
    cmd = [sys.executable, "-m", "hornlab_search.cli", "verify", "--run", str(run), "--top", str(a.top)]
    return subprocess.call(cmd, cwd=ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
