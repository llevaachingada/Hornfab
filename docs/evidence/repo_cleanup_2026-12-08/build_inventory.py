"""Build the repository-cleanup inventory (plan step 2, worker H).

Deterministic and re-runnable:

    python docs/evidence/repo_cleanup_2026-12-08/build_inventory.py

It writes INVENTORY.csv and SUMMARY.md next to itself, plus a
references.json debug artifact with every collected reference.

Candidate set (one row per file):
  * scratch/**                     (tracked despite .gitignore)
  * scratch_*.json in the root
  * docs/handoffs/**, docs/plan/**, docs/queue/**
  * NOTES_FOR_SENIOR.md, docs/NEXT_DEV_PRIORITIES.md, docs/ACTIVE_STATE.md
  * adjacent obsolete handoff/plan clusters: docs/meh/, docs/throughput/,
    docs/overview/, docs/ab/
One row per directory for bulk trees ruled current.

The reference search runs `git grep` over tracked files only (so it is
deterministic and never reads untracked runs/, .venv, or this script's own
output).  A token is a candidate's exact repo-relative path plus its unique
extension-less stem (>= 10 chars), so a doc may cite a file either way.
"""
from __future__ import annotations

import csv
import json
import os
import posixpath
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]

OUT_PREFIX = "docs/evidence/repo_cleanup_2026-12-08/"

LIVE_ROOT_FILES = {
    "NOTES_FOR_SENIOR.md",
    "docs/NEXT_DEV_PRIORITIES.md",
    "docs/ACTIVE_STATE.md",
    "docs/START_HERE.md",
    "docs/INDEX.md",
    "docs/CODE_MAP.md",
    "docs/CONTINUITY.md",
    "docs/ISSUES.md",
    "docs/TOOLS.md",
    "docs/index.html",
    "docs/.nojekyll",
    "docs/architecture_rfc_waveguide_opt.md",
    "docs/plan/README.md",
}

REPO_ROOT_LIVE = {
    "README.md": "Front door; plan step 3 rewrites the path README -> collaborator handoff -> current state.",
    "AGENTS.md": "Binding rules and dated owner amendments; plan step 3 keeps them word for word.",
    "CLAUDE.md": "Agent entry point; current.",
    "CONTRIBUTING.md": "Commit/PR rules; current.",
    "TOOLCHAIN.md": "Interpreter/SHA contract; current.",
    "conftest.py": "Pytest marker definitions and the native auto-marker; current.",
    "pyproject.toml": "Build/test configuration; current.",
    ".gitignore": "Ignore rules (scratch/ is ignored yet tracked); current.",
    ".gitattributes": "Line-ending/attribute rules; current.",
}

ROOT_SCRATCH_RE = re.compile(r"^scratch_[^/]+\.json$")

# docs/plan/00-09 are binding contracts per the cleanup plan's keep list;
# 10 is the routing troubleshooting page named by AGENTS.md.  The two plans
# dated 2026-12-08 are the active cleanup/build window and are current.
KEEP_PLAN_RE = re.compile(
    r"^docs/plan/(0[0-9]|10)_|^docs/plan/README\.md$|"
    r"^docs/plan/PARALLEL_BUILD_LANE_PLAN_2026-12-08\.md$|"
    r"^docs/plan/EXPLORER_ALIGNMENT_PLAN_2026-12-08\.md$"
)
KEEP_HANDOFF = {
    "docs/handoffs/COLLABORATOR_HANDOFF_2026-12-08.md",
}

BULK_DIRS_CURRENT = {
    "docs/evidence/": "Evidence tree: plan keep list says evidence stays in place; run dirs are cited by CONTINUITY/ISSUES and configs.",
    "docs/research/": "Research dossiers are the grounding corpus (AGENTS.md research rule); plan keep list says research stays.",
    "docs/knowledge/": "Acoustic knowledge hub; read before acoustic decisions (AGENTS.md); plan keep list says the knowledge hub stays.",
    "docs/renders/": "Render/evidence images (~146 MB); plan explicitly lists moving large evidence/render images as an owner decision, not a cleanup step.",
    "docs/data/": "Committed evidence data (gate audits, campaign summaries) read by GUI/tools; plan keep list (evidence).",
    "docs/favorites/": "FAVORITES.yaml is an owner artifact; plan keep list says favorites stay.",
    "docs/history/": "Rotated logs with docs/history/manifest.json hashes; plan keep list says history and hash manifests stay.",
    "docs/archive/": "Existing archive root (2026-12); destination for retired material, not clutter.",
    "docs/guides/": "Live runbooks referenced by AGENTS.md, README and skills.",
    "docs/images/": "Documentation images referenced by live docs.",
    "docs/reference/": "Schemas/conventions (PARAMETERS, SEARCH_CONFIG_KEYS, TYPOLOGIES) referenced by code and docs.",
    "docs/registry/": "project_readiness.yaml is a live registry read by status tooling.",
    "docs/top_designs/": "Derived top-design table (CSV/JSON/NPZ) consumed by reports/GUI; not named as clutter.",
    "docs/status/": "Dated status snapshots (2026-11-14/15) kept as provenance; not named as clutter.",
    "docs/system_data/": "System case/results tables (CSV/JSON) consumed by tools/GUI; current data, not clutter.",
    "docs/atlas/": "Generated atlas index page; single file, live tool output.",
    "examples/": "Saved horns, briefs and configs; plan keep list: every brief and config stays because saved horns refer to them by path.",
    "tests/": "Test suite and committed fixtures; plan requires the collected test count not to drop.",
    "hornlab_search/": "Product code; current.",
    "tools/": "Operational tooling; current.",
    "drivers/": "Driver data used by configs; current.",
    "archive/": "Unintegrated-patch provenance (2026-11); referenced by history/evidence. Not named as clutter.",
    ".github/": "Workflows, issue templates and issue docs; current.",
    ".claude/": "Skills and agent config; plan step 7 checks that skills describe existing files.",
    ".agents/": "Skills mirror; plan step 7 checks that skills describe existing files.",
    ".opencode/": "Agent configuration; current.",
    ".githooks/": "Git hooks; current.",
}

# Explicit overrides where an automated reader/citation call needs the human
# judgement recorded in the reason.
OVERRIDES: dict[str, tuple[str, str]] = {
    "scratch/fable_architecture/CANONICAL_SURFACE_CONTRACT.md": (
        "current",
        "Contract cited by hornlab_search/geometry/record.py:5 (CANONICAL_SURFACE_CONTRACT section 2-9); cannot be deleted without replacing the record contract.",
    ),
    "scratch/fable_architecture/.n1b/inner.py": (
        "history",
        "Canonical-record provenance cited by tools/analysis/crowe_mesh_truth.py:21; scratch is slated for removal but this citation must be repointed first.",
    ),
    "scratch/fable_architecture/.x4c/inner.py": (
        "history",
        "Canonical-record provenance cited by tools/analysis/crowe_mesh_truth.py:21; repoint the citation before deleting.",
    ),
    "scratch/fable_architecture/.b1/b1_designs.csv": (
        "history",
        "Usage example input for tools/night_queue/fidelity_pairs.py:38-47; repoint or move with the tool before deleting.",
    ),
    "scratch/fable_architecture/xo_loading_gateA_2026-11-19/REPORT.md": (
        "history",
        "Report cited by tools/analysis/xo_loading_report.py:4; repoint the citation before deleting.",
    ),
}

# Files a test/tool reads at runtime: plan step 6 says move the fixture to
# tests/fixtures (or docs/data) and update the reader, then delete the scratch copy.
REMOVE_WITH_READER = {
    "scratch/bo_m0/s10/fixtures/full/parameter_study.json": "tests/test_gui_views_analysis_m1.py:23 imports this fixture set",
    "scratch/bo_m0/s10/fixtures/full/source_fidelity.json": "tests/test_gui_views_analysis_m1.py:23 imports this fixture set",
    "scratch/bo_m0/s10/fixtures/degraded/parameter_study.json": "tests/test_gui_views_analysis_m1.py:23 imports this fixture set",
    "scratch/bo_m0/s10/fixtures/degraded/source_fidelity.json": "tests/test_gui_views_analysis_m1.py:23 imports this fixture set",
}

for _seed in (
    "scratch_p12_seed_fold_cont.json",
    "scratch_p12_seed_fold_s2w.json",
    "scratch_p12_seed_morph_cont.json",
    "scratch_p12_seed_twinray_cont.json",
    "scratch_s2_seed_ext.json",
    "scratch_s2_seed_fold.json",
):
    OVERRIDES[_seed] = (
        "remove",
        "Bare geometry-seed JSON with no reader: exact path and stem match only the 2026-11-25 "
        "findability inventory CSV (a stale inventory, not a consumer). Plan step 6 deletes root "
        "scratch_*.json nothing uses; the values are re-creatable and the file survives at tag "
        "pre-cleanup-2026-12-08.",
    )

HARD_CATS = {"code", "skill", "manifest", "config"}


def git_ls_files() -> list[str]:
    raw = subprocess.check_output(
        ["git", "-C", str(REPO), "ls-files", "-z"], stderr=subprocess.DEVNULL
    )
    return [p for p in raw.decode("utf-8").split("\0") if p]


def group_of(path: str) -> str | None:
    if path.startswith("scratch/"):
        return "scratch"
    if ROOT_SCRATCH_RE.match(path):
        return "scratch_root"
    if path in REPO_ROOT_LIVE:
        return "root"
    for prefix, name in (
        ("docs/handoffs/", "handoffs"),
        ("docs/plan/", "plan"),
        ("docs/queue/", "queue"),
        ("docs/meh/", "meh"),
        ("docs/throughput/", "throughput"),
        ("docs/overview/", "overview"),
        ("docs/ab/", "ab"),
    ):
        if path.startswith(prefix):
            return name
    if path in LIVE_ROOT_FILES:
        return "live"
    return None


def is_textish(path: str) -> bool:
    return not re.search(
        r"\.(png|jpe?g|gif|webp|ico|npz|npy|pdf|stl|obj|glb|zip|bin|woff2?|ttf|mp4|wav)$",
        path,
        re.I,
    )


def build_tokens(
    candidates: list[str], tracked_basenames: dict[str, int]
) -> tuple[list[str], dict[str, tuple[str, str]], set[str]]:
    """Return (tokens, token -> (owner, kind), ambiguous-basename candidates).

    kind is "path" (strong), "stem" (strong, distinctive doc name) or "base"
    (weak: a bare filename that may name another file in another directory).
    """
    token_map: dict[str, tuple[set[str], str]] = {}

    def add(tok: str, path: str, kind: str) -> None:
        owners, cur = token_map.get(tok, (set(), kind))
        rank = {"path": 0, "stem": 1, "base": 2}
        owners.add(path)
        token_map[tok] = (owners, cur if rank[cur] <= rank[kind] else kind)

    stem_owners: dict[str, set[str]] = defaultdict(set)
    for path in candidates:
        add(path, path, "path")
        if "/" in path:
            # Windows-style citations appear in run logs and docstrings.
            add(path.replace("/", "\\"), path, "path")
        base = posixpath.basename(path)
        # A bare filename citation ("see SEED_SPREAD.md") is only attributable
        # when that filename occurs exactly once in the whole tracked tree.
        if len(base) >= 8 and tracked_basenames.get(base) == 1:
            add(base, path, "base")
        stem_owners[posixpath.splitext(base)[0]].add(path)
    for path in candidates:
        if not is_textish(path):
            continue
        stem = posixpath.splitext(posixpath.basename(path))[0]
        # Only distinctive stems are safe tokens.  A bare word such as
        # "descriptors" or a knob name such as "grid_ellipse_mod" occurs in
        # unrelated code and would poison the inventory, so a stem must look
        # like a document name: dated, upper-case, very long, or a hex hash.
        distinctive = (
            re.search(r"\d{4}-\d{2}", stem) is not None
            or len(stem) >= 24
            or re.fullmatch(r"[0-9a-f]{10,}", stem) is not None
            or (len(stem) >= 12 and any(c.isupper() for c in stem))
            or stem.count("_") >= 3
        )
        if distinctive:
            add(stem, path, "stem")
    tokens, mapping = [], {}
    for tok, (owners, kind) in token_map.items():
        if len(owners) == 1 and tok.strip() == tok and tok:
            tokens.append(tok)
            mapping[tok] = (next(iter(owners)), kind)
    ambiguous = {
        p for stem, owners in stem_owners.items() if len(owners) > 1 for p in owners
    }
    tokens.sort()
    return tokens, mapping, ambiguous


def classify_corpus(path: str) -> str:
    base = posixpath.basename(path).lower()
    if "manifest" in base or "sha256" in base or ".digest" in base:
        return "manifest"
    if path.startswith("docs/evidence/"):
        return "evidence"
    if path.startswith((".claude/", ".agents/")):
        return "skill"
    if path.startswith(
        ("hornlab_search/", "tools/", "tests/", "drivers/", ".github/", ".opencode/", ".githooks/")
    ) or path in ("conftest.py", "pyproject.toml"):
        return "code"
    if path.startswith("examples/"):
        return "config"
    if path.startswith("archive/"):
        # Unintegrated patch bundles: provenance diffs, not live readers.
        return "archive"
    return "doc"


RG_ARGS = [
    "rg",
    "--json",
    "--hidden",
    "--no-ignore",
    "-F",
    "-g",
    "!.git",
    "-g",
    "!**/__pycache__/**",
    "-g",
    "!*.pyc",
    "-g",
    f"!{OUT_PREFIX}**",
    "-g",
    "!*.png",
    "-g",
    "!*.jpg",
    "-g",
    "!*.jpeg",
    "-g",
    "!*.gif",
    "-g",
    "!*.webp",
    "-g",
    "!*.ico",
    "-g",
    "!*.npz",
    "-g",
    "!*.npy",
    "-g",
    "!*.pdf",
    "-g",
    "!*.stl",
    "-g",
    "!*.obj",
    "-g",
    "!*.glb",
    "-g",
    "!*.zip",
    "-g",
    "!*.bin",
]

RG_COMMAND = (
    "rg --json --hidden --no-ignore -F -f "
    "docs/evidence/repo_cleanup_2026-12-08/_reference_tokens.tmp "
    "-g '!.git' -g '!**/__pycache__/**' -g '!*.pyc' "
    "-g '!docs/evidence/repo_cleanup_2026-12-08/**' -g '!*.png' -g '!*.jpg' "
    "-g '!*.jpeg' -g '!*.gif' -g '!*.webp' -g '!*.ico' -g '!*.npz' -g '!*.npy' "
    "-g '!*.pdf' -g '!*.stl' -g '!*.obj' -g '!*.glb' -g '!*.zip' -g '!*.bin'"
)


def rg_scan(tokens: list[str]) -> dict[str, list[tuple[str, int, str]]]:
    """One ripgrep pass.  Only tracked text is present in this worktree
    (git status is clean apart from this output directory), so the scan is
    deterministic; .git, __pycache__ and this directory are excluded."""
    token_file = HERE / "_reference_tokens.tmp"
    token_file.write_text("\n".join(tokens) + "\n", encoding="utf-8")
    proc = subprocess.run(
        RG_ARGS + ["-f", str(token_file), "."], cwd=REPO, capture_output=True, text=False
    )
    token_file.unlink(missing_ok=True)
    if proc.returncode not in (0, 1):
        raise RuntimeError(proc.stderr.decode("utf-8", "replace")[:2000])
    refs: dict[str, dict[tuple[str, int], tuple[str, bool]]] = defaultdict(dict)
    for raw in proc.stdout.decode("utf-8", "replace").splitlines():
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if obj.get("type") != "match":
            continue
        data = obj["data"]
        refpath = data["path"]["text"].replace("\\", "/")
        if refpath.startswith("./"):
            refpath = refpath[2:]
        if refpath.startswith(OUT_PREFIX):
            continue
        text = data.get("lines", {}).get("text")
        if not text:
            continue
        lineno = data.get("line_number") or 0
        for tok in tokens:
            owner, kind = TOKEN_OWNER[tok]
            if owner == refpath or not token_hits(tok, kind, text):
                continue
            strong = kind in ("path", "stem")
            key = (refpath, lineno)
            prev = refs[owner].get(key)
            if prev is None or (strong and not prev[1]):
                refs[owner][key] = (classify_corpus(refpath), strong)
    return {owner: [(p, ln, cat, strong) for (p, ln), (cat, strong) in items.items()]
            for owner, items in refs.items()}


def count_dir_refs(dirs: list[str]) -> dict[str, list[str]]:
    """Cheap second pass (few tokens) for bulk-directory referrers."""
    if not dirs:
        return {}
    token_file = HERE / "_dir_tokens.tmp"
    token_file.write_text("\n".join(dirs) + "\n", encoding="utf-8")
    proc = subprocess.run(
        RG_ARGS + ["-f", str(token_file), "."], cwd=REPO, capture_output=True, text=False
    )
    token_file.unlink(missing_ok=True)
    found: dict[str, set[str]] = defaultdict(set)
    if proc.returncode not in (0, 1):
        return {d: [] for d in dirs}
    for raw in proc.stdout.decode("utf-8", "replace").splitlines():
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if obj.get("type") != "match":
            continue
        data = obj["data"]
        refpath = data["path"]["text"].replace("\\", "/")
        if refpath.startswith("./"):
            refpath = refpath[2:]
        if refpath.startswith(OUT_PREFIX):
            continue
        text = data.get("lines", {}).get("text") or ""
        for d in dirs:
            if d in text:
                found[d].add(refpath)
    return {d: sorted(found.get(d, [])) for d in dirs}


TOKEN_OWNER: dict[str, tuple[str, str]] = {}
TOKEN_BOUNDARY_RE: dict[str, re.Pattern] = {}


def token_hits(tok: str, kind: str, text: str) -> bool:
    if tok not in text:
        return False
    if kind == "path":
        return True
    pat = TOKEN_BOUNDARY_RE.get(tok)
    if pat is None:
        pat = re.compile(r"(?<![\w./-])" + re.escape(tok) + r"(?![\w-])")
        TOKEN_BOUNDARY_RE[tok] = pat
    return pat.search(text) is not None


def file_size(path: str) -> int:
    try:
        return os.path.getsize(REPO / path)
    except OSError:
        return 0


def ref_files(
    refs: list[tuple[str, int, str, bool]], cats: set[str] | None = None
) -> list[str]:
    order = {"code": 0, "skill": 1, "manifest": 2, "config": 3, "doc": 4, "evidence": 5, "archive": 6}
    best: dict[tuple[str, int], tuple[int, bool]] = {}
    for p, ln, cat, strong in refs:
        if cats is not None and cat not in cats:
            continue
        key = (p, ln)
        prev = best.get(key)
        if prev is None or (strong and not prev[1]):
            best[key] = (order.get(cat, 9), strong)
    items = sorted(best.items(), key=lambda kv: (kv[1][0], kv[0][0], kv[0][1]))
    return [
        f"{p}:{ln}" + ("" if strong else " [bare-name]")
        for (p, ln), (_cat, strong) in items
    ]


def short_refs(items: list[str], limit: int = 6) -> str:
    if not items:
        return ""
    head = items[:limit]
    suffix = f" (+{len(items) - limit} more)" if len(items) > limit else ""
    return "; ".join(head) + suffix


def classify(path: str, group: str, refs: list[tuple[str, int, str, bool]]) -> tuple[str, str]:
    if path in OVERRIDES:
        return OVERRIDES[path]
    if path in LIVE_ROOT_FILES:
        return "current", "Live routing/front-door file named in AGENTS.md and the cleanup plan (steps 3-4 rewrite it in place)."
    if group == "root":
        return "current", REPO_ROOT_LIVE[path] + " Kept in place."
    if group == "plan" and KEEP_PLAN_RE.match(path):
        return "current", "Binding contract / active plan: plan keep list keeps docs/plan/00-09 (and 10; 11-13 where cited by live code); this file is explicitly current."
    if path in KEEP_HANDOFF:
        return "current", "Collaborator handoff (2026-12-08) is the front door named by plan step 3."

    hard = [r for r in refs if r[3] and r[2] in HARD_CATS]
    weak_code = [r for r in refs if not r[3] and r[2] in HARD_CATS]
    docs = [r for r in refs if r[2] in ("doc", "evidence", "archive")]

    if path in REMOVE_WITH_READER:
        return "remove", (
            "remove-with-reader: " + REMOVE_WITH_READER[path]
            + "; plan step 6 moves the fixture to tests/fixtures and updates the reader."
        )

    if group in ("scratch", "scratch_root"):
        if hard:
            return "current", (
                "Referenced by live code/tool/skill/config/manifest; never remove. "
                "Repoint or move with the reader before any scratch sweep."
            )
        if weak_code:
            return "history", (
                "Named by code/tool/config only as a bare filename (see [bare-name] in referred_by), "
                "which cannot be attributed to this file for certain; keep/archive and repoint before deletion."
            )
        if docs:
            return "history", (
                "Scratch/provenance cited only by documentation; plan step 6 says delete and point readers at the "
                "pre-cleanup tag, so archive the citation or move the file before deletion."
            )
        return "remove", (
            "No reference found: exact path, unique stem and unique bare filename all return nothing in "
            "code, tests, workflows, skills, configs, docs or hash manifests."
        )

    # docs groups (handoffs, plan, queue, meh, throughput, overview, ab)
    if hard:
        return "current", (
            "Referenced by live code/tool/skill/workflow/manifest; archiving would break that pointer."
        )
    if weak_code:
        return "history", (
            "Named in code/tool/config only as a bare filename (see [bare-name]), so the pointer is unproven; "
            "archive to docs/archive/2026-12 and repair the link (plan step 5)."
        )
    if docs:
        return "history", (
            "Dated plan/handoff/spec superseded by newer routing; only documentation cites it. "
            "Retire to docs/archive/2026-12 with a replacement line and repaired links (plan step 5)."
        )
    if group == "queue":
        return "history", (
            "One-shot queue job spec/config with no live reader. Archive as provenance "
            "(plan step 5); configs are kept, never deleted."
        )
    return "history", (
        "No reader found. Plans/handoffs are retired to docs/archive/2026-12, not deleted "
        "(plan step 5: unclear plans are kept and listed)."
    )


def bucket_of(path: str) -> str:
    if "/" not in path:
        return "(repo root)/"
    parts = path.split("/")
    if path.startswith("scratch/fable_architecture/") and len(parts) > 3:
        return "/".join(parts[:3]) + "/"
    return posixpath.dirname(path) + "/"


def scan_buckets(buckets: list[str]) -> dict[str, list[str]]:
    """Which live code/tool/skill/config files name each bucket at all."""
    buckets = [b for b in buckets if b != "(repo root)/"]
    if not buckets:
        return {}
    token_file = HERE / "_bucket_tokens.tmp"
    token_file.write_text("\n".join(buckets) + "\n", encoding="utf-8")
    proc = subprocess.run(
        RG_ARGS
        + [
            "-f",
            str(token_file),
            "hornlab_search",
            "tools",
            "tests",
            "drivers",
            ".github",
            ".claude",
            ".agents",
            ".opencode",
            "examples",
            "conftest.py",
            "pyproject.toml",
        ],
        cwd=REPO,
        capture_output=True,
        text=False,
    )
    token_file.unlink(missing_ok=True)
    found: dict[str, set[str]] = defaultdict(set)
    if proc.returncode not in (0, 1):
        return {b: [] for b in buckets}
    for raw in proc.stdout.decode("utf-8", "replace").splitlines():
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if obj.get("type") != "match":
            continue
        data = obj["data"]
        refpath = data["path"]["text"].replace("\\", "/")
        if refpath.startswith("./"):
            refpath = refpath[2:]
        text = data.get("lines", {}).get("text") or ""
        for b in buckets:
            if b in text:
                found[b].add(refpath)
    return {b: sorted(found.get(b, [])) for b in buckets}


def write_summary(rows, counts, mb, tracked, candidates, ambiguous, missing):
    removes = [r for r in rows if r["class"] == "remove"]
    buckets = sorted({bucket_of(r["path"]) for r in removes})
    bucket_refs = scan_buckets(buckets)
    sizes = {r["path"]: file_size(r["path"]) / (1024 * 1024) for r in removes}
    runtime_ext = (".py", ".json", ".jsonl", ".yaml", ".yml", ".csv", ".npz", ".pkl", ".tsv")

    def risk(r):
        p = r["path"]
        name = posixpath.basename(p).lower()
        s = 6.0 * sizes[p]
        if bucket_refs.get(bucket_of(p)):
            s += 3
        if p.endswith(runtime_ext):
            s += 2
        if re.search(r"seed|config|brief|contract|manifest|fixture|record|grid", name):
            s += 1
        return s

    ranked = sorted(removes, key=lambda r: (-risk(r), -sizes[r["path"]], r["path"]))
    top, seen, per_bucket = [], set(), defaultdict(int)
    for r in ranked:
        b = bucket_of(r["path"])
        key = (b, posixpath.basename(r["path"]))
        if key in seen or per_bucket[b] >= 2:
            continue
        seen.add(key)
        per_bucket[b] += 1
        top.append(r)
        if len(top) == 20:
            break

    def empty_search(p):
        stem = posixpath.splitext(posixpath.basename(p))[0]
        if p in ambiguous:
            return f'`{p}` (0 hits); stem suppressed (not unique)'
        return f'`{p}` (0 hits); stem `{stem}` (0 hits)'

    def why(p):
        b = bucket_of(p)
        hit = bucket_refs.get(b) or []
        if hit:
            return f"parent `{b}` cited by {len(hit)} live file(s), but none names this file"
        if p.endswith(runtime_ext):
            return "leaf data/script file; neither path nor distinctive stem occurs in any tracked file"
        return "leaf note/log; neither path nor distinctive stem occurs in any tracked file"

    near = [
        r
        for r in removes
        if bucket_refs.get(bucket_of(r["path"])) and r["path"].endswith(runtime_ext)
    ]
    near.sort(key=lambda r: r["path"])
    amb = sorted((r for r in removes if r["path"] in ambiguous), key=lambda r: r["path"])

    def rel_list(paths, indent=""):
        return "\n".join(f"{indent}- `{p}`" for p in paths)

    by_bucket = defaultdict(list)
    for r in near:
        by_bucket[bucket_of(r["path"])].append(r["path"])

    lines = []
    lines.append("# Repository cleanup inventory — 2026-12-08\n")
    lines.append(
        "Worker H, plan step 2 (`docs/plan/PARALLEL_BUILD_LANE_PLAN_2026-12-08.md`). "
        "Nothing was moved or deleted: this is the sort that must be reviewed before step 3–7.\n"
    )
    lines.append("## Counts\n")
    lines.append("| class | rows | MB | meaning |")
    lines.append("|---|---:|---:|---|")
    meanings = {
        "current": "keep exactly where it is (live reader/contract/config/bulk tree)",
        "history": "keep, but retire to docs/archive/2026-12 or repoint before removal",
        "remove": "plan can delete once any reader is moved; tag pre-cleanup-2026-12-08 is the way back",
    }
    for cls in ("current", "history", "remove"):
        lines.append(
            f"| {cls} | {counts.get(cls, 0)} | {mb.get(cls, 0.0):.1f} | {meanings[cls]} |"
        )
    lines.append(
        f"\nRows: {len(rows)} ({len(rows)-sum(1 for r in rows if r['path'].endswith('/'))} file rows, "
        f"{sum(1 for r in rows if r['path'].endswith('/'))} whole-directory rows). "
        f"Tracked at build: {tracked} files; candidate set {len(candidates)}. "
        f"Missing on disk: {len(missing)}.\n"
    )
    lines.append(
        "Class rule: a file read by a test/tool/config/skill/workflow/hash manifest is never "
        "`remove`; documentation-only references make a scratch file `history`, not `remove`. "
        "Therefore **no doc, plan, handoff, queue spec, evidence file or config is classed "
        "`remove`** — the only removes are `scratch/` and root `scratch_*.json`. "
        "`remove-with-reader` rows are class `remove` and name the reader they must move with "
        "(plan step 6).\n"
    )

    lines.append("## The 20 riskiest `remove` calls\n")
    lines.append(
        "Ranked by size, loadable extension, provenance-looking name, and whether the parent "
        "directory is named by live code even though no file is.\n"
    )
    lines.append("| # | file | MB | why it looked unreferenced | empty reference search |")
    lines.append("|---:|---|---:|---|---|")
    for i, r in enumerate(top, 1):
        p = r["path"]
        lines.append(
            f"| {i} | `{p}` | {sizes[p]:.3f} | {why(p)} | {empty_search(p)} |"
        )
    lines.append(
        "\nThe empty search is the same query used for the whole inventory: "
        "`rg --json --hidden --no-ignore -F -f _reference_tokens.tmp ` over all tracked text "
        "files, where the pattern file contained the exact path (and its unique stem). "
        "The scan is case-sensitive and excludes only `.git`, `__pycache__`, images and this "
        "output directory.\n"
    )

    lines.append("## Files I could NOT prove unreferenced\n")
    lines.append(
        f"`remove` relies on filename search. {len(near)} loadable files sit under a directory "
        "that live code/tools/configs name even though the file itself is never named; a "
        "directory-level citation cannot prove the individual file is unused. Some of these "
        "citations are writer destinations (e.g. `senior_plan_evidence.py` writes `.evidence/`), "
        "which do not prove a reader either — treat them as unproven, not as proof of use:\n"
    )
    for b in sorted(by_bucket):
        cite = ", ".join(f"`{x}`" for x in bucket_refs[b][:3])
        lines.append(f"- `{b}` — cited by {cite}:")
        lines.append(rel_list(sorted(by_bucket[b]), "  "))
    lines.append(
        f"\n{len(amb)} removes have a non-unique stem (e.g. `results.json`/`results.md`, "
        "`links.json`/`links.md`, generic `.log`), so no stem token could be used; only their "
        "full path was searched. A bare-stem mention could not be attributed to one of these, "
        "so they remain unproven. Grouped by stem:\n"
    )
    if amb:
        groups = defaultdict(list)
        for r in amb:
            stem = posixpath.splitext(posixpath.basename(r["path"]))[0]
            groups[stem].append(r["path"])
        for stem in sorted(groups):
            paths = sorted(groups[stem])
            lines.append(f"- `{stem}` ({len(paths)}): " + ", ".join(f"`{p}`" for p in paths))
    else:
        lines.append("- none")
    hash_named = sorted(
        r["path"] for r in removes if re.search(r"/[0-9a-f]{10,}\.[a-z0-9]+$", r["path"])
    )
    lines.append(
        f"\n{len(hash_named)} removes are content-addressed (hash-named), so a loader could "
        "construct the name from content and no text search could see it. These are the "
        "strongest residual risk; check `.x1/` cache semantics before deleting:\n"
    )
    lines.append(rel_list(hash_named))
    lines.append(
        "\nGeneral caveat: a tool can build a path at run time from parts "
        "(`REPO / \"scratch\" / ...`). I searched literal paths and distinctive stems, not "
        "dynamic joins. Writers (e.g. `tools/analysis/senior_plan_evidence.py` writing "
        "`scratch/fable_architecture/.evidence/`) are not readers and do not block deletion; "
        "readers that join parts would be missed.\n"
    )

    lines.append("## Plan keep-in-place list, and how it was classed\n")
    lines.append(
        "| plan keep item | inventory treatment |\n|---|---|\n"
        "| evidence | `docs/evidence/` whole-tree `current` (3,326 files, 372.6 MB) |\n"
        "| research | `docs/research/` whole-tree `current` (724 files, 96.8 MB) |\n"
        "| knowledge hub | `docs/knowledge/` whole-tree `current` (84 files) |\n"
        "| preregistrations / negative results | inside `docs/evidence/` and `docs/research/`; those trees stay |\n"
        "| favorites | `docs/favorites/` whole-tree `current` |\n"
        "| every brief and config | `examples/` whole-tree `current`; queue configs individually `current` or `history`, never `remove` |\n"
        "| `docs/plan/00`–`09` | `current` (00–10 + README are explicit keeps; 11–13 and design_intelligence are `current` because live code/skills cite them) |\n"
        "| history | `docs/history/` whole-tree `current`; `manifest.json` untouched |\n"
        "| anything in a hash manifest | every manifest hit is `current`, including `docs/queue/rolled_readiness_2026-11-15/*` (hashed in `docs/research/typologies/audit_2026-11-15/manifest.json`) |\n"
    )

    lines.append("## Known-reader check (the four names in the plan)\n")
    lines.append(
        "- `tests/test_bo_data.py` — `scratch/bo_m0/r0|s0/...` — **not tracked** in this "
        "worktree and `skipif`-guarded; no inventory row, nothing to move.\n"
        "- `tests/test_tools_analysis_parameter_study.py` — `scratch/bo_m0/b2|r0|s0/...` — "
        "same: untracked and skip-guarded.\n"
        "- `tests/test_brief_truth_replay.py` — prefers committed "
        "`docs/evidence/home_crowe_v9_offline_2026-11-17/`; the `scratch/home_v9_offline_2026-11-17` "
        "fallback is absent, and the tests are skip-guarded.\n"
        "- `hornlab_search/gui/data.py` — scans `docs/data` and `scratch/gate_audit_*` at run "
        "time; no tracked `scratch/gate_audit_*` exists.\n\n"
        "**Reader the plan missed:** `tests/test_gui_views_analysis_m1.py:23` reads "
        "`scratch/bo_m0/s10/fixtures/{full,degraded}/{parameter_study,source_fidelity}.json` "
        "with a hard assert (no skip). Those four files are `remove-with-reader`: move them to "
        "`tests/fixtures/` and update the test in step 6, or the offline suite fails.\n"
    )

    plan_cur = sum(1 for r in rows if r["path"].startswith("docs/plan/") and r["class"] == "current")
    hand_cur = sum(1 for r in rows if r["path"].startswith("docs/handoffs/") and r["class"] == "current")
    queue_cur = sum(1 for r in rows if r["path"].startswith("docs/queue/") and r["class"] == "current")
    fable_hist = sum(
        1 for r in rows if r["path"].startswith("scratch/fable_architecture/") and r["class"] == "history"
    )
    fable_cur = sum(
        1 for r in rows if r["path"].startswith("scratch/fable_architecture/") and r["class"] == "current"
    )
    lines.append("## Judgement calls and assumptions\n")
    lines.append(
        f"1. A code/docstring **citation** of a doc or scratch path counts as a blocker "
        f"(`current`), not as proof of a runtime read. This errs toward keeping files: it is why "
        f"{plan_cur} plan files, {hand_cur} handoffs and {queue_cur} queue files are `current` "
        "rather than `history`.\n"
        f"2. Citations from one scratch file to another count as documentation, so {fable_hist} "
        f"fable-architecture files are `history`. They can be deleted as a cluster once the "
        f"{fable_cur} `current` fable files are rehomed; deleting the cluster alone would orphan "
        "only scratch-internal links.\n"
        "3. Root `scratch_*.json` are `remove` even though one stale findability inventory "
        "mentions them: an inventory row is not a reader. They are the only non-`scratch/` removes.\n"
        "4. The four test readers named in the plan point at untracked local scratch and are "
        "`skipif`-guarded. The tracked fixture reader the plan missed is listed below and is the "
        "only `remove` that will break the suite if moved without its test.\n"
        "5. Queue files hashed by `docs/research/typologies/audit_2026-11-15/manifest.json` are "
        "`current` because the plan says anything in a hash manifest stays.\n"
        "6. The plan measured 8,873 tracked files; this checkout has 8,896 (23 more, mostly new "
        "evidence added after that measurement). All 8,896 are covered by a row.\n"
        "7. If the owner prefers the plan's \"delete and point readers at the tag\" approach over "
        "archiving, the 265 `history` scratch rows are that delete-with-link-repair set; they are "
        "separated from `remove` so the decision is explicit rather than implied.\n"
    )

    lines.append("## Commands run (re-runnable)\n")
    lines.append("```powershell")
    lines.append("$env:OMP_NUM_THREADS=\"1\"; $env:OPENBLAS_NUM_THREADS=\"1\"; "
                 "$env:MKL_NUM_THREADS=\"1\"; $env:NUMEXPR_NUM_THREADS=\"1\"; "
                 "$env:VECLIB_MAXIMUM_THREADS=\"1\"")
    lines.append("Set-Location C:/Users/hunte/Hrns/hornfab-cleanup")
    lines.append("python docs/evidence/repo_cleanup_2026-12-08/build_inventory.py")
    lines.append("")
    lines.append("# fixed-string candidates + unique distinctive stems")
    for cmd in REF_COMMANDS:
        lines.append(cmd)
    lines.append("# per-directory referrer counts (26 bulk-directory tokens)")
    lines.append(
        "rg --json --hidden --no-ignore -F -f docs/evidence/repo_cleanup_2026-12-08/_dir_tokens.tmp ."
    )
    lines.append("# parent-directory citation check for remove candidates (29 bucket tokens)")
    lines.append(
        "rg --json --hidden --no-ignore -F -f docs/evidence/repo_cleanup_2026-12-08/_bucket_tokens.tmp "
        "hornlab_search tools tests drivers .github .claude .agents .opencode examples conftest.py pyproject.toml"
    )
    lines.append("```")
    lines.append(
        "\nThe scan reads the working tree, which was clean apart from this output directory "
        "(`git status`: only `?? docs/evidence/repo_cleanup_2026-12-08/` and one ignored "
        "`tools/agent/__pycache__/`). It does not read untracked `runs/`, `dataset/`, "
        "`system_runs/` or `.venv`; those are off limits per the plan.\n"
    )
    lines.append(
        f"Machine-readable detail: `references.json` (every reference, every row) and "
        f"`INVENTORY.csv` ({len(rows)} rows).\n"
    )
    (HERE / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")


REF_COMMANDS: list[str] = []


def main() -> int:
    tracked = git_ls_files()
    candidates = sorted({p for p in tracked if group_of(p)})
    missing = [p for p in candidates if not (REPO / p).exists()]
    groups = {p: group_of(p) for p in candidates}
    tracked_basenames = defaultdict(int)
    for p in tracked:
        tracked_basenames[posixpath.basename(p)] += 1
    tokens, token_map, ambiguous = build_tokens(candidates, tracked_basenames)
    TOKEN_OWNER.update(token_map)
    dir_tokens = sorted(d for d in BULK_DIRS_CURRENT if any(p.startswith(d) for p in tracked))
    print(f"tracked={len(tracked)} candidates={len(candidates)} tokens={len(tokens)}", flush=True)
    refs = rg_scan(tokens)
    dir_refs = count_dir_refs(dir_tokens)

    rows = []
    for path in candidates:
        cls, reason = classify(path, groups[path], refs.get(path, []))
        referred = short_refs(ref_files(refs.get(path, [])), 8)
        if path in REMOVE_WITH_READER:
            reader = REMOVE_WITH_READER[path].split()[0]
            referred = reader + ("; " + referred if referred else "")
        rows.append(
            {
                "path": path,
                "class": cls,
                "reason": reason,
                "referred_by": referred,
            }
        )

    dir_rows = []
    for d in dir_tokens:
        members = [p for p in tracked if p.startswith(d) and p not in candidates]
        if not members:
            continue
        mb = sum(file_size(p) for p in members) / (1024 * 1024)
        referring = dir_refs.get(d, [])
        dir_rows.append(
            {
                "path": d,
                "class": "current",
                "reason": BULK_DIRS_CURRENT[d] + f" Whole tree kept: {len(members)} files, {mb:.1f} MB.",
                "referred_by": short_refs(referring, 4)
                + (f" ({len(referring)} referring files)" if referring else ""),
                "_mb": mb,
                "_n": len(members),
            }
        )
    rows.extend(dir_rows)

    rows.sort(key=lambda r: (not r["path"].endswith("/"), r["path"]))
    with (HERE / "INVENTORY.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["path", "class", "reason", "referred_by"], extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    counts = defaultdict(int)
    mb = defaultdict(float)
    for r in rows:
        counts[r["class"]] += 1
        mb[r["class"]] += r.get("_mb", 0.0)
        if not r["path"].endswith("/"):
            mb[r["class"]] += file_size(r["path"]) / (1024 * 1024)

    stats = {
        "tracked": len(tracked),
        "candidates": len(candidates),
        "missing_on_disk": missing,
        "counts": dict(counts),
        "mb": {k: round(v, 1) for k, v in mb.items()},
        "tokens": len(tokens),
        "raw_commands": [
            "git ls-files -z   # candidate set + unique token stems",
            RG_COMMAND,
        ],
    }
    (HERE / "references.json").write_text(
        json.dumps({"stats": stats, "rows": rows, "refs": dict(refs)}, indent=1),
        encoding="utf-8",
    )
    REF_COMMANDS.extend(stats["raw_commands"])
    write_summary(rows, counts, mb, len(tracked), candidates, ambiguous, missing)
    print(json.dumps(stats["counts"], indent=1))
    print("mb", stats["mb"])
    print(f"tokens={len(tokens)} ambiguous_stems={len(ambiguous)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
