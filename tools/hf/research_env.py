"""Shared environment guards for the HF-speed research lanes (2026-12-11 worktree).

Lane A and Lane B both run code from ``.claude/worktrees/hf-research`` while the canonical
checkout owns ``runs/`` (and therefore ``runs/.gpu.lock``) and ``cache/``. This module is the one
place that:

* proves the imported ``hornlab_search`` is the worktree copy, not the canonical one;
* resolves the canonical runs/cache roots every command must use;
* refuses to start a GPU job unless ``HORNLAB_GPU_LOCK=refuse`` and then takes the **canonical**
  GPU lock (never the worktree's own ``runs/``);
* writes a provenance JSON (worktree HEAD, dirty-diff hash, ``lib_shas``, interpreter, BLAS caps,
  argv, UTC start/end) next to research outputs.

No solver, mesher or scoring code lives here; it only guards and records.
"""
from __future__ import annotations

import contextlib
import datetime as _dt
import hashlib
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

#: Canonical checkout roots (plan §2.1). The worktree must never use its own ``runs/`` for GPU
#: work: the CLI derives ``runs/`` from the code location, which would bypass the live queue lock.
CANONICAL_RUNS = Path(r"C:\Users\hunte\Hrns\hornlab-search\runs")
CANONICAL_CACHE = Path(r"C:\Users\hunte\Hrns\hornlab-search\cache")

#: Repo root of *this* file (``<worktree>/tools/hf/research_env.py`` -> ``<worktree>``).
CODE_ROOT = Path(__file__).resolve().parents[2]

BLAS_ENV_VARS = (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
)

PROVENANCE_SCHEMA = "hf_research_provenance_v1"


def canonical_roots() -> dict[str, Path]:
    """The canonical runs/cache roots every BEM command and tool must pass explicitly."""
    return {"runs": CANONICAL_RUNS, "cache": CANONICAL_CACHE}


def assert_worktree_import(worktree: Path) -> Path:
    """Return the imported package file, raising unless it is under *worktree*.

    ``hornlab_search`` must be imported from the research worktree. The canonical checkout's
    editable install would silently resolve the CLI to different code; this guard turns that
    into a loud failure before any solve or measurement.
    """
    import hornlab_search

    root = Path(worktree).resolve()
    module_file = Path(hornlab_search.__file__).resolve()
    try:
        module_file.relative_to(root)
    except ValueError:
        raise RuntimeError(
            f"hornlab_search imported from {module_file}, which is not under the research "
            f"worktree {root}; set PYTHONPATH to the worktree and re-run"
        ) from None
    return module_file


@contextlib.contextmanager
def gpu_job(cmd: str, *, runs_root: Path | None = None):
    """Take the canonical GPU lock for *cmd*; refuse unless ``HORNLAB_GPU_LOCK=refuse``.

    ``runs_root`` exists for tests only: it defaults to the canonical runs root and must never
    be the worktree's own ``runs/`` in a real job. One GPU job at a time machine-wide.
    """
    policy = os.environ.get("HORNLAB_GPU_LOCK", "").strip().lower()
    if policy != "refuse":
        raise RuntimeError(
            "HORNLAB_GPU_LOCK must be 'refuse' before starting an HF research GPU job "
            f"(got {os.environ.get('HORNLAB_GPU_LOCK')!r}); refusing to run {cmd!r}"
        )

    from hornlab_search.search.gpulock import gpu_lock

    root = Path(runs_root) if runs_root is not None else canonical_roots()["runs"]
    with gpu_lock(cmd, runs_root=root, policy="refuse"):
        yield


def _run_git(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    """Run ``git`` in *cwd* capturing raw bytes (kept separate so tests can monkeypatch it)."""
    return subprocess.run(
        ["git", *args], cwd=Path(cwd), capture_output=True, timeout=30, check=False
    )


def _utc_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")


def write_provenance(out_dir: Path, cmd: str, extra: dict | None = None) -> Path:
    """Write one provenance JSON under *out_dir* and return its path.

    Records: worktree HEAD, sha256 of ``git diff HEAD`` (staged + unstaged), ``collect_lib_shas()``,
    the running interpreter, the five BLAS caps, ``sys.argv``, the command line and UTC start/end.

    ``extra`` is free-form job metadata written under ``"extra"``. Two reserved keys are consumed:
    ``code_root`` (default :data:`CODE_ROOT`; tests use a temp dir) and ``started_utc`` (UTC ISO
    string captured when the job started; defaults to now).
    """
    extra = dict(extra or {})
    code_root = Path(extra.pop("code_root", CODE_ROOT)).resolve()
    started_utc = extra.pop("started_utc", None) or _utc_now()

    git_head = "unknown"
    dirty_sha = "unknown"
    try:
        head = _run_git(["rev-parse", "HEAD"], code_root)
        if head.returncode == 0 and head.stdout.strip():
            git_head = head.stdout.decode("utf-8", "replace").strip()
        diff = _run_git(["diff", "HEAD"], code_root)
        if diff.returncode == 0:
            dirty_sha = hashlib.sha256(diff.stdout).hexdigest()
    except (OSError, subprocess.SubprocessError):
        pass

    from hornlab_search.search.evaluate import collect_lib_shas

    ended_utc = _utc_now()
    stamp = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    payload = {
        "schema": PROVENANCE_SCHEMA,
        "command": cmd,
        "code_root": str(code_root),
        "git_head": git_head,
        "dirty_diff_sha256": dirty_sha,
        "lib_shas": collect_lib_shas(),
        "executable": sys.executable,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "blas_env": {name: os.environ.get(name) for name in BLAS_ENV_VARS},
        "argv": list(sys.argv),
        "started_utc": started_utc,
        "ended_utc": ended_utc,
        "extra": extra,
    }
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"provenance_{stamp}.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path
