"""Rev 6.2 queue gates (typed exit codes, no controller behaviour change).

Exit codes: 0 = admit the next job, 75 = refuse (the runner records the typed refusal and moves on).

Subcommands:
* ``disk``   — free space on the checkout's drive must be at or above ``--min-gb`` (plan A.8 / A.10).
* ``state``  — read-only echo of the live-state inputs a check-in needs (no gate decision).
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Sequence

ROOT = Path(__file__).resolve().parents[4]
REFUSE = 75


def _free_gb(path: Path) -> float:
    return shutil.disk_usage(str(path)).free / (1024 ** 3)


def _cmd_disk(args: argparse.Namespace) -> int:
    free = _free_gb(ROOT)
    payload = {"gate": "disk", "root": str(ROOT), "free_gb": round(free, 1),
               "min_gb": float(args.min_gb), "verdict": "pass" if free >= args.min_gb else "refuse"}
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0 if free >= args.min_gb else REFUSE


def _cmd_state(args: argparse.Namespace) -> int:
    lock = ROOT / "runs" / ".gpu.lock"
    payload = {
        "root": str(ROOT),
        "free_gb": round(_free_gb(ROOT), 1),
        "gpu_lock_exists": lock.exists(),
        "head": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                               text=True).stdout.strip(),
        "branch": subprocess.run(["git", "branch", "--show-current"], cwd=ROOT,
                                 capture_output=True, text=True).stdout.strip(),
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="action", required=True)
    p_disk = sub.add_parser("disk")
    p_disk.add_argument("--min-gb", type=float, default=30.0)
    p_disk.set_defaults(func=_cmd_disk)
    p_state = sub.add_parser("state")
    p_state.set_defaults(func=_cmd_state)
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
