"""Do the pages agents start from still match the repository? Reads only, takes about a second.

    .venv\\Scripts\\python.exe tools/agent/docs_health.py            # list the problems, always exit 0
    .venv\\Scripts\\python.exe tools/agent/docs_health.py --strict   # exit 1 when there are any

Checks:
  links      every link in the live pages (LIVE below) leads to a file that exists
  modules    every module of hornlab_search/ is named in docs/CODE_MAP.md
  tools      every script in tools/ is named in docs/TOOLS.md or docs/CODE_MAP.md
  plans      every plan and handoff has a status in docs/handoffs/README.md
  evidence   every folder in docs/evidence/ has a line in docs/evidence/CATALOG.md
  research   every study in docs/research/ has a line in docs/research/README.md
  state      docs/ACTIVE_STATE.md is still one page (STATE_LINES at most)

``repo_health.py`` shows the total at session start. Archived pages (docs/history, docs/archive) are not checked.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

LIVE = ("README.md", "AGENTS.md", "CLAUDE.md", "CONTRIBUTING.md", "docs/START_HERE.md", "docs/ACTIVE_STATE.md",
        "docs/INDEX.md", "docs/CODE_MAP.md", "docs/TOOLS.md", "docs/NEXT_DEV_PRIORITIES.md", "docs/CONTINUITY.md",
        "docs/ISSUES.md", "docs/handoffs/README.md", "docs/plan/README.md", "docs/evidence/CATALOG.md",
        "docs/research/README.md", "docs/queue/README.md", "docs/guides/*.md", "docs/knowledge/*.md",
        "docs/knowledge/typologies/*.md")
STATE_LINES = 90
LINK = re.compile(r"\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)")
# Written by a run on the owner's computer and never committed, so a link to them is not a mistake.
LOCAL_ONLY = ("runs/", "scratch/", "system_runs/", "dataset/", "cache/")


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig", errors="replace") if p.is_file() else ""


def _prose(text: str) -> str:
    """Without code: a link inside backticks is an example."""
    return re.sub(r"`[^`\n]*`", "", re.sub(r"^```.*?^```", "", text, flags=re.S | re.M))


def dead_links(root: Path) -> list[str]:
    out = []
    for pattern in LIVE:
        for page in sorted(root.glob(pattern)):
            for target in LINK.findall(_prose(_read(page))):
                target = unquote(target.split("#")[0].split("?")[0])
                if not target or re.match(r"[a-z][a-z+.-]+:", target):
                    continue
                full = (page.parent / target).resolve()
                if full.exists():
                    continue
                try:
                    rel = full.relative_to(root.resolve()).as_posix()
                except ValueError:
                    rel = target
                if not rel.startswith(LOCAL_ONLY):
                    out.append(f"{page.relative_to(root).as_posix()} -> {target}")
    return out


def _named(name: str, text: str) -> bool:
    return re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text) is not None


def unmapped(root: Path) -> tuple[list[str], list[str]]:
    code_map = _read(root / "docs/CODE_MAP.md")
    both = code_map + _read(root / "docs/TOOLS.md")
    skip = {"__init__", "__main__"}
    modules = [p.relative_to(root).as_posix() for p in sorted((root / "hornlab_search").rglob("*.py"))
               if p.stem not in skip and not _named(p.stem, code_map)]
    tools = [p.relative_to(root).as_posix() for p in sorted((root / "tools").rglob("*.py"))
             if p.stem not in skip and not _named(p.stem, both)]
    return modules, tools


def plans_without_status(root: Path) -> list[str]:
    register = _read(root / "docs/handoffs/README.md")
    out = []
    for folder in ("handoffs", "plan"):
        base = root / "docs" / folder
        for p in sorted(base.iterdir()) if base.is_dir() else []:
            if p.name != "README.md" and (p.is_dir() or p.suffix == ".md") and p.name not in register:
                out.append(f"docs/{folder}/{p.name}")
    return out


def evidence_without_line(root: Path) -> list[str]:
    catalog, base = _read(root / "docs/evidence/CATALOG.md"), root / "docs/evidence"
    return [f"docs/evidence/{p.name}/" for p in sorted(base.iterdir()) if p.is_dir() and p.name not in catalog] \
        if base.is_dir() else []


def research_without_line(root: Path) -> list[str]:
    readme, out = _read(root / "docs/research/README.md"), []
    for folder in ("docs/research", "docs/research/typologies"):
        base = root / folder
        for p in sorted(base.iterdir()) if base.is_dir() else []:
            if p.name not in ("README.md", "typologies") and (p.is_dir() or p.suffix == ".md") and p.name not in readme:
                out.append(f"{folder}/{p.name}")
    return out


def problems(root: Path) -> dict[str, list[str]]:
    modules, tools = unmapped(root)
    lines = len(_read(root / "docs/ACTIVE_STATE.md").splitlines())
    return {
        "links": dead_links(root), "modules": modules, "tools": tools,
        "plans": plans_without_status(root), "evidence": evidence_without_line(root),
        "research": research_without_line(root),
        "state": [f"docs/ACTIVE_STATE.md has {lines} lines, at most {STATE_LINES}: replace old lines"]
        if lines > STATE_LINES else [],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="do the pages agents start from still match the repository?")
    ap.add_argument("--strict", action="store_true", help="exit 1 when anything is wrong")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    a = ap.parse_args(argv)
    found = problems(Path(a.root))
    for name, items in found.items():
        print(f"{'OK  ' if not items else 'WARN'} {name:<9} {len(items)} problem(s)")
        for item in items:
            print(f"       {item}")
    return 1 if a.strict and any(found.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
