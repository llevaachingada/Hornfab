"""Trusted execution adapter for the GUI's one-design study verify job.

``StudySolveDesignJobs`` (``hornlab_search.gui.study_jobs``) owns reservation,
idempotency, restart reconciliation and the ``(study, design) -> run`` ledger.  It does
*not* own process lifecycle: it receives a trusted executor by injection, the same way
``StudyCpuJobs`` receives its lane dispatcher and ``StudyRunBridge`` receives its
launcher.  This module is the production executor for that seam and the only place
under ``hornlab_search/gui/`` that starts a child for ``solve_design``.  It contains
exactly one reviewed child launch (the ``Popen`` call in :func:`run_verify`).

Contract
--------
``executor(run_dir, design_hash, env) -> int``

* ``run_dir`` -- an already-prepared standalone verify run (``prepare_verify_run``).
* ``design_hash`` -- the single study observation to re-solve.
* ``env`` -- the complete child environment.  The child acquires the GPU lane itself
  (``HORNLAB_GPU_LOCK=refuse``) and never inherits an owner claim from the GUI.
* return value -- the child's exit code.  A non-zero code is a failed verify; a raised
  exception is an *ambiguous* launch and the caller records ``unknown`` instead of
  relaunching.

Lifecycle boundaries
--------------------
This adapter starts exactly one child, waits for it and reports its exit code.  It
never lists, signals, terminates, kills or cleans up any process, and it never invokes
the GPU cleanup command; the child owns the GPU lane and its own shutdown.  The argv is
the ordinary ``hornlab_search.cli verify`` body (never a shell string) and the
interpreter is the study interpreter selected by ``hornlab_search.studies.production``.
"""
from __future__ import annotations

import subprocess
from functools import partial
from pathlib import Path


def verify_argv(run_dir, design_hash, *, root, runs_root) -> list[str]:
    """The reviewed argv for the one-design verify body (pure; no process is started)."""
    from hornlab_search.studies.production import study_interpreter

    root = Path(root)
    return [
        str(study_interpreter(root)),
        "-m", "hornlab_search.cli", "verify",
        "--run", str(run_dir),
        "--verify-dir", str(run_dir),
        "--designs", str(design_hash),
        "--runs-dir", str(runs_root),
        "--dataset-dir", str(root / "dataset"),
        "--cache-dir", str(root / "cache"),
    ]


def run_verify(run_dir, design_hash, env, *, root, runs_root) -> int:
    """Run the ordinary CLI verify body in the study interpreter (never a second solver)."""
    argv = verify_argv(run_dir, design_hash, root=root, runs_root=runs_root)
    with (Path(run_dir) / "worker.log").open("ab") as output:
        process = subprocess.Popen(
            argv, cwd=str(root), stdout=output, stderr=subprocess.STDOUT, env=env,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return process.wait()


def default_verify_executor(root, runs_root):
    """Bind the production executor to one checkout; the caller injects it as ``runner``."""
    return partial(run_verify, root=Path(root), runs_root=Path(runs_root))
