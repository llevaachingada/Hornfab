"""Block until another lane (or the GPU queue, for lane A) has news. Standard library only.

  .venv\\Scripts\\python.exe docs/evidence/campaign_rev6_2026-12-12/lanes/wait_lanes.py --lane S --timeout 1500

Compares against what this lane last saw, so news that arrived while the lane was working is
reported at once. Being cut off mid-wait is safe: nothing is marked as seen until it is printed.
Prints CHANGED / TIMEOUT / STOP. All three exit 0. Only writes lanes/.seen_<lane>.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

#: Status files may carry non-ASCII characters (arrows, degree signs) while the Windows console is
#: cp1252; a print must never abort the wait loop.  Replacing unencodable characters keeps the
#: protocol's "CHANGED / TIMEOUT / STOP" contract intact.
try:
    sys.stdout.reconfigure(errors="replace")
except Exception:  # pragma: no cover - older interpreters have no reconfigure
    pass

REPO = Path(__file__).resolve().parents[4]
STATUS = {"A": "queue/STATUS_A.md", "S": "speaker/STATUS_S.md", "B": "science/STATUS_B.md"}


def snapshot(lane: str, campaign: Path, nights: Path) -> dict[str, str]:
    seen: dict[str, str] = {}
    files = [campaign / rel for who, rel in STATUS.items() if who != lane]
    files.append(campaign / "lanes" / "PROTOCOL.md")
    for path in files:
        try:
            raw = path.read_bytes()
        except OSError:
            seen[str(path)] = "missing"
            continue
        if path.suffix == ".md":
            # News is the SIGNALS section, not the lane's running log: hashing the whole file made
            # the loop wake on every log edit with identical signals.  Fall back to the whole file
            # when a status has no SIGNALS section.
            news = "\n".join(signals(path))
            raw = news.encode("utf-8") if news else raw
        seen[str(path)] = hashlib.sha256(raw).hexdigest()
    if lane == "A":
        for path in sorted(nights.glob("rev6*/queue_state.json")):
            try:
                state = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                continue  # mid-write; the next poll reads it
            keep = {k: state.get(k) for k in ("state", "running", "done")}
            seen[str(path)] = json.dumps(keep, sort_keys=True)
    return seen


def signals(path: Path) -> list[str]:
    """Lines of the first '## SIGNALS' section."""
    try:
        lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        return []
    out, inside = [], False
    for line in lines:
        if line.startswith("## "):
            if inside:
                break
            inside = line.strip().upper() == "## SIGNALS"
        elif inside and line.strip():
            out.append(line.strip())
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lane", required=True, choices=sorted(STATUS))
    ap.add_argument("--timeout", type=float, default=1500)
    ap.add_argument("--poll", type=float, default=15)
    ap.add_argument("--campaign", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--nights", type=Path, default=REPO / "runs" / "nights")
    args = ap.parse_args()
    memory = args.campaign / "lanes" / f".seen_{args.lane}.json"
    try:
        old = json.loads(memory.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    deadline = time.monotonic() + args.timeout
    while True:
        if (args.campaign / "lanes" / "STOP").exists():
            print("STOP: the owner stopped the lanes. Write your status and end.")
            return 0
        new = snapshot(args.lane, args.campaign, args.nights)
        changed = [key for key, value in new.items() if old.get(key) != value]
        if changed:
            for key in changed:
                print(f"CHANGED {key}")
                if key.endswith(".md"):
                    for line in signals(Path(key)):
                        print(f"    {line}")
                else:
                    state = json.loads(new[key])
                    print(f"    state={state['state']} running={state['running']} done={len(state['done'] or [])}")
            memory.write_text(json.dumps(new, indent=1), encoding="utf-8")
            return 0
        left = deadline - time.monotonic()
        if left <= 0:
            print("TIMEOUT: nothing new. Do any ready work, then wait again.")
            return 0
        time.sleep(min(args.poll, left))


if __name__ == "__main__":
    raise SystemExit(main())
