"""Rev 6.2 queue gates (typed exit codes, no controller behaviour change).

Exit codes: 0 = admit the next job, 75 = refuse (the runner records the typed refusal and moves on).

Subcommands:
* ``disk``     — free space on the checkout's drive must be at or above ``--min-gb`` (A.8 / A.10).
* ``identity`` — WO-R4.3 identity pin: the first gate job writes ``identity_pin.json``; every later
  gate compares and fails closed. Identity = git HEAD, a dirty-tree digest of ``hornlab_search/**``
  (path + content), the installed BEAT/mesher package fingerprints and the toolchain snapshot.
* ``state``    — read-only echo of the live-state inputs a check-in needs (no gate decision).
* ``wait-lock`` — block until the GPU lock is free, then admit. Owner decision 2026-12-12: the
  queue waits for a foreign job instead of failing its own jobs on ``GPU busy``. A stale lock
  (dead holder pid) admits at once, because the runner takes it over itself.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Sequence

ROOT = Path(__file__).resolve().parents[4]
REFUSE = 75
PIN_SCHEMA = "rev6-identity-pin-v1"


def _free_gb(path: Path) -> float:
    return shutil.disk_usage(str(path)).free / (1024 ** 3)


def _git(*args: str) -> str:
    out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return out.stdout.strip()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def dirty_tree_digest(*, subdir: str = "hornlab_search") -> dict[str, Any]:
    """Digest of the uncommitted state of ``subdir``: porcelain line + content hash per path.

    A path that is tracked-and-clean contributes nothing; a modified, staged, deleted or untracked
    path contributes its status line (and its file hash when it still exists). That makes the digest
    sensitive to an edit that leaves the status line unchanged in wording but changes bytes.
    """
    porcelain = subprocess.run(["git", "status", "--porcelain", "--", subdir], cwd=ROOT,
                               capture_output=True, text=True).stdout.splitlines()
    rows = []
    for line in sorted(porcelain):
        rel = line[3:].strip().strip('"')
        path = ROOT / rel
        rows.append({"status": line[:2], "path": rel,
                     "sha256": _sha256_file(path) if path.is_file() else None})
    blob = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
    return {"paths": [row["path"] for row in rows],
            "digest": hashlib.sha256(blob).hexdigest()}


def _package_fingerprint(module: str) -> dict[str, Any]:
    from hornlab_search.search.rundir import package_source_fingerprint
    return package_source_fingerprint(module)


def identity_payload() -> dict[str, Any]:
    from hornlab_search.search.rundir import toolchain_snapshot
    dirty = dirty_tree_digest()
    return {
        "schema": PIN_SCHEMA,
        "git_head": _git("rev-parse", "HEAD"),
        "git_branch": _git("branch", "--show-current"),
        "search_dirty": dirty,
        "packages": {name: _package_fingerprint(name)
                     for name in ("hornlab_beat_bem", "hornlab_mesher")},
        "toolchain": toolchain_snapshot(),
    }


def _compare(pin: dict[str, Any], now: dict[str, Any]) -> list[str]:
    """The identity fields that must not move inside one tranche."""
    problems = []
    for key in ("schema", "git_head", "git_branch"):
        if pin.get(key) != now.get(key):
            problems.append(f"{key}: pinned {pin.get(key)!r} != now {now.get(key)!r}")
    pin_dirty = (pin.get("search_dirty") or {}).get("digest")
    now_dirty = (now.get("search_dirty") or {}).get("digest")
    if pin_dirty != now_dirty:
        problems.append(f"hornlab_search dirty-tree digest: pinned {pin_dirty} != now {now_dirty}")
    for name, entry in (pin.get("packages") or {}).items():
        now_sha = ((now.get("packages") or {}).get(name) or {}).get("sha256")
        if (entry or {}).get("sha256") != now_sha:
            problems.append(f"{name} source fingerprint: pinned {(entry or {}).get('sha256')} "
                            f"!= now {now_sha}")
    pin_tc = (pin.get("toolchain") or {}).get("sha256")
    now_tc = (now.get("toolchain") or {}).get("sha256")
    if pin_tc != now_tc:
        problems.append(f"toolchain snapshot: pinned {pin_tc} != now {now_tc}")
    return problems


def _cmd_disk(args: argparse.Namespace) -> int:
    free = _free_gb(ROOT)
    payload = {"gate": "disk", "root": str(ROOT), "free_gb": round(free, 1),
               "min_gb": float(args.min_gb), "verdict": "pass" if free >= args.min_gb else "refuse"}
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0 if free >= args.min_gb else REFUSE


def _cmd_identity(args: argparse.Namespace) -> int:
    now = identity_payload()
    pin_path = Path(args.out)
    if args.pin or not pin_path.is_file():
        if not args.pin:
            print(json.dumps({"gate": "identity", "verdict": "refuse", "pinned": False,
                              "reason": f"no pin at {pin_path}; the first gate must use --pin",
                              "identity": now}, indent=2, sort_keys=True))
            return REFUSE
        pin_path.parent.mkdir(parents=True, exist_ok=True)
        from datetime import datetime, timezone
        payload = dict(now, created_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                       pinned_by="gate.py identity --pin")
        tmp = pin_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=1, sort_keys=True), encoding="utf-8")
        tmp.replace(pin_path)
        print(json.dumps({"gate": "identity", "verdict": "pinned", "pin": str(pin_path),
                          "schema": PIN_SCHEMA, "git_head": now["git_head"],
                          "dirty_digest": now["search_dirty"]["digest"]}, indent=2, sort_keys=True))
        return 0
    pin = json.loads(pin_path.read_text(encoding="utf-8"))
    problems = _compare(pin, now)
    verdict = "pass" if not problems else "refuse"
    print(json.dumps({"gate": "identity", "verdict": verdict, "pin": str(pin_path),
                      "problems": problems}, indent=2, sort_keys=True))
    return 0 if not problems else REFUSE


def _cmd_state(args: argparse.Namespace) -> int:
    lock = ROOT / "runs" / ".gpu.lock"
    payload = {
        "root": str(ROOT),
        "free_gb": round(_free_gb(ROOT), 1),
        "gpu_lock_exists": lock.exists(),
        "head": _git("rev-parse", "HEAD"),
        "branch": _git("branch", "--show-current"),
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


def _cmd_wait_lock(args: argparse.Namespace) -> int:
    """Block until the GPU lock is free (or its holder is dead), up to --timeout-s."""
    from hornlab_search.search.gpulock import _pid_alive, _read_lock

    lock = ROOT / "runs" / ".gpu.lock"
    deadline = time.monotonic() + float(args.timeout_s)
    started = time.monotonic()
    announced = False
    while True:
        if not lock.exists():
            print(f"gpu lock free after {time.monotonic() - started:.0f} s")
            return 0
        data = _read_lock(lock) or {}
        pid = int(data.get("pid") or 0)
        if pid and not _pid_alive(pid):
            print(f"gpu lock stale (holder pid {pid} is gone); admitting, the runner takes it over")
            return 0
        if not announced:
            print(f"waiting for the GPU lock held by pid {pid}: {data.get('command', '')}")
            announced = True
        if time.monotonic() >= deadline:
            print(f"GPU BUSY: lock still held by pid {pid} after {args.timeout_s} s")
            return 1
        time.sleep(float(args.poll_s))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="action", required=True)
    p_disk = sub.add_parser("disk")
    p_disk.add_argument("--min-gb", type=float, default=30.0)
    p_disk.set_defaults(func=_cmd_disk)
    p_identity = sub.add_parser("identity")
    p_identity.add_argument("--pin", action="store_true",
                            help="write the pin when absent (the night's first gate job)")
    p_identity.add_argument("--out", default="runs/nights/identity_pin.json")
    p_identity.set_defaults(func=_cmd_identity)
    p_state = sub.add_parser("state")
    p_state.set_defaults(func=_cmd_state)
    p_wait = sub.add_parser("wait-lock")
    p_wait.add_argument("--timeout-s", type=float, default=21600.0)
    p_wait.add_argument("--poll-s", type=float, default=30.0)
    p_wait.set_defaults(func=_cmd_wait_lock)
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
