"""Session-start repo health report: the things that went wrong silently in November 2026.

Run it first in every agent session (Claude Code runs it automatically from .claude/settings.json;
AGENTS.md tells OpenCode and Codex to run it)::

    .venv\\Scripts\\python.exe tools/agent/repo_health.py            # advisory, always exit 0
    .venv\\Scripts\\python.exe tools/agent/repo_health.py --strict   # exit 1 on any FAIL
    .venv\\Scripts\\python.exe tools/agent/repo_health.py --fetch    # also compare with origin

Checks (each prints OK / WARN / FAIL with the fix):
  hooks     git hooks active (core.hooksPath = .githooks), else nothing is enforced
  checkout  this is the canonical checkout, and no extra worktrees hold work
  unsaved   tracked files modified and not committed; FAIL when the oldest edit is > 12 h old
            (finished work left uncommitted for days happened three times in November)
  untracked non-ignored files; WARN on big untracked folders that look like data
  branch    ahead/behind origin (with --fetch)
  skills    .agents/skills mirror matches .claude/skills (tools/agent/sync_skills.py)
  agents_md AGENTS.md fits Codex's 32 KiB project-doc budget
  docs      the start pages match the repository (tools/agent/docs_health.py)
Stdlib only; never writes anything.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_health  # noqa: E402
import sync_skills  # noqa: E402

CANONICAL = Path("C:/Users/hunte/Hrns/hornlab-search")
STALE_HOURS = 12.0
BIG_UNTRACKED_MB = 20.0
CODEX_DOC_BUDGET = 32 * 1024


def git(root: Path, *args: str, timeout: int = 30) -> str:
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    # rstrip only: `git status --porcelain` lines start with a significant space (" M path").
    return r.stdout.rstrip() if r.returncode == 0 else ""


def _du_mb(p: Path) -> float:
    if p.is_file():
        return p.stat().st_size / 1e6
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) / 1e6


def checks(root: Path, fetch: bool = False, now: float | None = None) -> list[tuple[str, str, str]]:
    now = time.time() if now is None else now
    out: list[tuple[str, str, str]] = []

    hooks = git(root, "config", "--get", "core.hooksPath").strip()
    if hooks.replace("\\", "/").rstrip("/") == ".githooks":
        out.append(("OK", "hooks", "git hooks active (.githooks)"))
    else:
        out.append(("FAIL", "hooks", "git hooks are OFF - run: git config core.hooksPath .githooks"))

    top = Path(git(root, "rev-parse", "--show-toplevel").strip() or root)
    wts = [ln[9:] for ln in git(root, "worktree", "list", "--porcelain").splitlines()
           if ln.startswith("worktree ")]
    extra = [w for w in wts if Path(w).resolve() != CANONICAL.resolve()]
    where = "canonical checkout" if top.resolve() == CANONICAL.resolve() else f"NOT canonical ({top})"
    out.append(("OK" if not extra else "WARN", "checkout",
                f"{where}; extra worktrees: {len(extra)}" + (f" ({', '.join(extra)})" if extra else "")))

    status = git(root, "status", "--porcelain", "--untracked-files=normal").splitlines()
    tracked = [ln[3:].split(" -> ")[-1].strip('"') for ln in status if not ln.startswith("??")]
    untracked = [ln[3:].strip('"') for ln in status if ln.startswith("??")]
    ages = []
    for rel in tracked:
        p = top / rel
        if p.exists():
            ages.append((now - p.stat().st_mtime) / 3600.0)
    if not tracked:
        out.append(("OK", "unsaved", "no uncommitted tracked changes"))
    else:
        oldest = max(ages) if ages else 0.0
        level = "FAIL" if oldest > STALE_HOURS else "WARN"
        out.append((level, "unsaved", f"{len(tracked)} tracked files changed, oldest edit {oldest:.1f} h ago"
                    + (" - commit the finished work (or ask the owner whose it is)" if level == "FAIL" else "")))

    big = []
    for rel in untracked:
        p = top / rel
        if p.is_dir():
            mb = _du_mb(p)
            if mb >= BIG_UNTRACKED_MB:
                big.append(f"{rel} ({mb:.0f} MB)")
    out.append(("WARN" if big else "OK", "untracked",
                f"{len(untracked)} untracked paths" + (f"; large data folders: {', '.join(big)} - move "
                                                         "data to runs/ (gitignored)" if big else "")))

    branch = git(root, "branch", "--show-current")
    if fetch:
        git(root, "fetch", "-q", "origin", timeout=60)
    ab = git(root, "rev-list", "--left-right", "--count", f"{branch}...origin/{branch}") if branch else ""
    msg = f"on {branch or '(detached)'}"
    level = "OK"
    if ab:
        ahead, behind = (int(x) for x in ab.split())
        msg += f"; vs origin: {ahead} ahead, {behind} behind" + ("" if fetch else " (last fetch)")
        if behind:
            level = "WARN"
    out.append((level, "branch", msg))

    errs = sync_skills.check(top)
    out.append(("OK", "skills", "shared skills mirror in sync") if not errs else
               ("FAIL", "skills", f"{len(errs)} problem(s): {errs[0]} - run tools/agent/sync_skills.py"))

    agents_md = top / "AGENTS.md"
    size = agents_md.stat().st_size if agents_md.is_file() else 0
    out.append(("OK" if 0 < size <= CODEX_DOC_BUDGET else "FAIL", "agents_md",
                f"AGENTS.md {size / 1024:.1f} KiB (Codex reads at most 32 KiB)"))

    wrong = {name: len(items) for name, items in docs_health.problems(top).items() if items}
    out.append(("OK", "docs", "start pages match the repository") if not wrong else
               ("WARN", "docs", ", ".join(f"{n} {k}" for k, n in wrong.items())
                + " - list: tools/agent/docs_health.py"))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="hornlab-search repo health (session start)")
    ap.add_argument("--strict", action="store_true", help="exit 1 when any check FAILs")
    ap.add_argument("--fetch", action="store_true", help="git fetch origin first")
    ap.add_argument("--root", default=str(Path.cwd()))
    a = ap.parse_args(argv)
    try:
        rows = checks(Path(a.root), fetch=a.fetch)
    except Exception as exc:  # noqa: BLE001 - advisory: never break a session start
        print(f"repo_health: could not run ({type(exc).__name__}: {exc})")
        return 1 if a.strict else 0
    print("repo health (tools/agent/repo_health.py):")
    for level, name, msg in rows:
        print(f"  {level:<4} {name:<9} {msg}")
    fails = [r for r in rows if r[0] == "FAIL"]
    if fails:
        print("  -> fix the FAIL lines before starting new work (see AGENTS.md 'Session start').")
    return 1 if (a.strict and fails) else 0


if __name__ == "__main__":
    sys.exit(main())
