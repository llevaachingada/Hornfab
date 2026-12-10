"""Install the committed minimal ``runs/`` fixture bundle for offline tests.

CI and a fresh clone do not contain git-ignored ``runs/`` data; 49 checkout-dependent
tests need a small, hash-locked subset of it. The files live in
``tests/fixtures/runs_minimal/`` and are copied into their expected repo-relative
locations only when absent. A real run directory is never overwritten.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

_REPO = Path(__file__).resolve().parent
_FIXTURES = _REPO / "tests" / "fixtures" / "runs_minimal"
_MANIFEST = _FIXTURES / "MANIFEST.tsv"
_WARM_START_DIRS = (
    "runs/20261116T030920Z-screen-5d1082",
    "runs/20261116T152544Z-screen-5f7d93",
)


def _install_fixtures() -> int:
    if not _MANIFEST.is_file():
        return 0
    installed = 0
    for line in _MANIFEST.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        _digest, _size, rel = line.split("\t")
        dst = _REPO / rel
        if dst.exists():  # never replace a real run
            continue
        src = _FIXTURES / rel
        if not src.is_file():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".fixture-%d.tmp" % os.getpid())
        shutil.copy2(src, tmp)
        os.replace(tmp, dst)  # atomic: a concurrent xdist worker sees whole files
        installed += 1
    for rel in _WARM_START_DIRS:
        (_REPO / rel).mkdir(parents=True, exist_ok=True)
    return installed


def _assert_canonical_checkout() -> None:
    """Every test run must import THIS checkout, not a sibling worktree or an installed copy.

    The owner's 2026-12-09 validation rule: a report is only meaningful when the interpreter and
    the imported package are the canonical tree. Fail loudly instead of silently testing another
    checkout (``oc-wt``, a fork, or a non-editable install).
    """
    import hornlab_search

    imported = Path(hornlab_search.__file__).resolve()
    repo = _REPO.resolve()
    if repo not in imported.parents:
        raise RuntimeError(
            f"hornlab_search was imported from {imported}, not the canonical checkout {repo}. "
            "Run with the canonical checkout as cwd/PYTHONPATH, or install it editable there."
        )


_install_fixtures()
_assert_canonical_checkout()
