"""Resume the newest screen run of a campaign config to a new CUMULATIVE budget (pausable chunks).

    resume_latest.py <config_name> <cumulative_budget>
Refuses (exit 2) if no run exists. Same run dir, same config_sha (strict resume, search/cma.py).
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "docs/evidence/refill_home_2026-12-11"))
from promote_latest import newest_run  # noqa: E402

name, budget = sys.argv[1], sys.argv[2]
run = newest_run(name)
if run is None:
    print(f"resume REFUSED: no run for {name}")
    raise SystemExit(2)
print(f"resume {run.relative_to(ROOT).as_posix()} -> cumulative budget {budget}", flush=True)
raise SystemExit(subprocess.call([str(ROOT / ".venv/Scripts/hornlab-search.exe"), "search", "--resume", str(run),
                                  "--budget", budget, "--mode", "screen"], cwd=ROOT))
