"""DI HTTP dispatcher (GET/POST under ``/api/explorer/di/``).

Parent-owned. This DI0 stub exists only so ``test_di_imports_no_solver`` can import the HTTP
path and assert no solver/mesher module loads; the request validation, limits and facade wiring
are written in Session 2 (runbook section 4). Never imports heavy modules at module import
time; never touches solver, mesher, gmsh, BEM, GPU, jobs or git.
"""

from __future__ import annotations

from .contracts import DIError


def get(root, snap, parts, q):  # noqa: ANN001 - frozen dispatch signature (01 section 5)
    raise NotImplementedError("written by the parent in Session 2")


def post(root, parts, body):  # noqa: ANN001 - frozen dispatch signature (01 section 5)
    raise NotImplementedError("written by the parent in Session 2")
