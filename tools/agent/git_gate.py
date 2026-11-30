"""Git hook logic (called by .githooks/pre-commit and .githooks/pre-push), tool-agnostic.

Claude Code, OpenCode and Codex all commit through git, so rules enforced here hold no matter
which agent or model is driving. Activate once per clone::

    git config core.hooksPath .githooks

pre-commit (blocks the commit):
  * the .agents/skills mirror must match .claude/skills (tools/agent/sync_skills.py)
  * no staged file larger than 10 MB (data belongs in runs/, which is gitignored)
  * no staged path under runs/, .venv/, cache/, dataset/ or a root-level scratch_* path
  * no staged .py file starting with a UTF-8 BOM (tools reading source as utf-8 skip it)
pre-push (blocks the push) for main and hornfab-all-*:
  * the pushed range must touch docs/CONTINUITY.md AND docs/ISSUES.md (the repo push rule)
  * the skills mirror must be in sync
Emergency bypass is `--no-verify`, which agents must never use (AGENTS.md); the owner may.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_skills  # noqa: E402

MAX_FILE_BYTES = 10 * 1024 * 1024
BLOCKED_PREFIXES = ("runs/", ".venv/", "cache/", "dataset/", "cache_cpu/", "dataset_cpu/")
BLOCKED_ROOT = re.compile(r"^scratch_[^/]*")
PROTECTED_REFS = re.compile(r"^refs/heads/(main|hornfab-all-[\w.-]+)$")
PUSH_RULE_FILES = ("docs/CONTINUITY.md", "docs/ISSUES.md")
ZERO = "0" * 40


def git(*args: str) -> str:
    r = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


def staged_problems(staged: list[tuple[str, int]]) -> list[str]:
    """Pure: problems for a list of (path, size_bytes) staged additions/modifications."""
    errs = []
    for path, size in staged:
        if path.startswith(BLOCKED_PREFIXES) or BLOCKED_ROOT.match(path):
            errs.append(f"{path}: generated/data path must not be committed (keep it in runs/)")
        elif size > MAX_FILE_BYTES:
            errs.append(f"{path}: {size / 1e6:.1f} MB > 10 MB; commit a summary, keep the data in runs/")
    return errs


def push_rule_problems(ref: str, changed: list[str]) -> list[str]:
    """Pure: the repo push rule for one pushed ref given the files changed in its pushed range."""
    if not PROTECTED_REFS.match(ref):
        return []
    missing = [f for f in PUSH_RULE_FILES if f not in changed]
    if not missing:
        return []
    return [f"push to {ref.split('/')[-1]} must update {' and '.join(missing)} "
            "(every pushed change gets a dated CONTINUITY entry and an ISSUES status line)"]


def pre_commit() -> list[str]:
    root = Path(git("rev-parse", "--show-toplevel").strip())
    names = [n for n in git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z").split("\0") if n]
    staged = []
    for n in names:
        try:
            size = int(git("cat-file", "-s", f":{n}").strip())
        except (RuntimeError, ValueError):
            size = 0
        staged.append((n, size))
    errs = staged_problems(staged)
    errs += bom_problems(n for n, _ in staged)
    errs += [f"skills: {e}" for e in sync_skills.check(root)]
    return errs


def bom_problems(names) -> list[str]:
    """Staged .py files that start with a UTF-8 BOM. Python imports them, but tools that read
    source as plain UTF-8 (ast-based audits) silently skip them: cache_producer_audit missed
    search/evaluate.py that way until 2026-11-28."""
    errs = []
    for n in names:
        if not n.endswith(".py"):
            continue
        head = subprocess.run(["git", "cat-file", "-p", f":{n}"], capture_output=True).stdout[:3]
        if head == b"\xef\xbb\xbf":
            errs.append(f"{n}: starts with a UTF-8 BOM; save it as UTF-8 without BOM")
    return errs


def pre_push(stdin_lines: list[str]) -> list[str]:
    root = Path(git("rev-parse", "--show-toplevel").strip())
    errs = []
    for line in stdin_lines:
        parts = line.split()
        if len(parts) != 4:
            continue
        _local_ref, local_sha, remote_ref, remote_sha = parts
        if local_sha == ZERO or remote_sha == ZERO:      # deleting a ref / creating a new one
            continue
        changed = git("diff", "--name-only", f"{remote_sha}..{local_sha}").split()
        if not changed:
            continue
        errs += push_rule_problems(remote_ref, changed)
    errs += [f"skills: {e}" for e in sync_skills.check(root)]
    return errs


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    mode = argv[0] if argv else ""
    if mode == "pre-commit":
        errs = pre_commit()
    elif mode == "pre-push":
        errs = pre_push(sys.stdin.read().splitlines())
    else:
        print("usage: git_gate.py pre-commit|pre-push", file=sys.stderr)
        return 2
    if errs:
        print(f"\n[{mode}] blocked by tools/agent/git_gate.py:", file=sys.stderr)
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        print("Fix the items above and retry. Agents: never bypass with --no-verify.\n", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
