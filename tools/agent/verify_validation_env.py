"""Verify one validation interpreter: provenance, pinned versions and real functionality.

Usage (from the canonical checkout, with the thread caps the suite uses)::

    python tools/agent/verify_validation_env.py
    python tools/agent/verify_validation_env.py --json runs/junit/validation_env.json

Exit 0 only when every required module imports AND a minimal functional check passes.
This is a CPU-only compatibility check, not a substitute for the test suite.
"""
from __future__ import annotations

import argparse
import importlib
import importlib.metadata as md
import json
import os
import platform
import sys
from pathlib import Path

# Must be set before numpy/torch import so the check runs with the suite's resource posture.
for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
             "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_var, "1")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = ("numpy", "scipy", "torch", "botorch", "gpytorch", "numba", "ribs", "cma")
DIST = {"torch": "torch", "botorch": "botorch", "gpytorch": "gpytorch", "numba": "numba",
        "ribs": "ribs", "cma": "cma", "numpy": "numpy", "scipy": "scipy"}


def _version(name: str) -> str:
    try:
        return md.version(DIST[name])
    except md.PackageNotFoundError:
        module = importlib.import_module(name)
        return str(getattr(module, "__version__", "?"))


def _canonical_checkout() -> tuple[bool, str]:
    import hornlab_search
    imported = Path(hornlab_search.__file__).resolve()
    ok = ROOT.resolve() in imported.parents
    return ok, str(imported)


def _functional() -> list[tuple[str, bool, str]]:
    results: list[tuple[str, bool, str]] = []

    def run(name, fn):
        try:
            detail = fn()
            results.append((name, True, str(detail)[:160]))
        except Exception as exc:  # noqa: BLE001 - the report must name the failure
            results.append((name, False, f"{type(exc).__name__}: {exc}"[:160]))

    def numpy_check():
        import numpy as np
        out = np.arange(6).reshape(2, 3) @ np.ones((3, 2))
        assert out.shape == (2, 2)
        return f"matmul shape {out.shape}"

    def scipy_check():
        import scipy.linalg
        import scipy.optimize
        assert abs(scipy.linalg.norm([3.0, 4.0]) - 5.0) < 1e-12
        x = scipy.optimize.minimize_scalar(lambda t: (t - 2.0) ** 2).x
        assert abs(x - 2.0) < 1e-4
        return "linear algebra + scalar optimization"

    def torch_check():
        import torch
        out = torch.tensor([[1.0, 2.0]]).mm(torch.ones(2, 1))
        assert tuple(out.shape) == (1, 1)
        return f"cpu mm {tuple(out.shape)}, threads={torch.get_num_threads()}"

    def gpytorch_check():
        import gpytorch
        import torch
        kernel = gpytorch.kernels.RBFKernel()
        out = kernel(torch.linspace(0.0, 1.0, 5)).evaluate()
        assert tuple(out.shape)[-2:] == (5, 5)
        return f"RBFKernel {tuple(out.shape)}"

    def botorch_check():
        import botorch
        from botorch.models import SingleTaskGP
        import torch
        train_x = torch.tensor([[0.0], [0.5], [1.0]])
        train_y = torch.tensor([[0.0], [1.0], [0.0]])
        model = SingleTaskGP(train_x, train_y)
        assert model is not None
        return f"SingleTaskGP {botorch.__version__}"

    def numba_check():
        import numba

        @numba.njit
        def inc(x):
            return x + 1

        assert int(inc(41)) == 42
        return f"njit ok {numba.__version__}"

    def ribs_check():
        import numpy as np
        from ribs.archives import GridArchive
        archive = GridArchive(solution_dim=2, dims=[5, 5], ranges=[(0.0, 1.0), (0.0, 1.0)])
        archive.add(np.array([0.5, 0.5]), 1.0, np.array([0.2, 0.7]))
        assert len(archive) >= 1
        return f"GridArchive len={len(archive)}"

    def cma_check():
        import cma
        es = cma.CMAEvolutionStrategy([0.5, 0.5], 0.3, {"verbose": -9})
        xs = es.ask()
        es.tell(xs, [float(sum(x * x for x in row)) for row in xs])
        return f"CMAES {cma.__version__} ask/tell"

    run("numpy", numpy_check)
    run("scipy", scipy_check)
    run("torch", torch_check)
    run("gpytorch", gpytorch_check)
    run("botorch", botorch_check)
    run("numba", numba_check)
    run("ribs", ribs_check)
    run("cma", cma_check)
    return results


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", help="write the full report to this path")
    args = ap.parse_args(argv)

    ok, imported = _canonical_checkout()
    versions, missing = {}, []
    for name in REQUIRED:
        try:
            importlib.import_module(name)
            versions[name] = _version(name)
        except Exception as exc:  # noqa: BLE001
            versions[name] = None
            missing.append(f"{name}: {type(exc).__name__}: {exc}")

    functional = _functional() if not missing else []
    report = {
        "python": sys.version.split()[0],
        "executable": sys.executable,
        "platform": platform.platform(),
        "canonical_checkout": ok,
        "hornlab_search": imported,
        "root": str(ROOT),
        "versions": versions,
        "functional": [{"name": n, "ok": o, "detail": d} for n, o, d in functional],
        "missing": missing,
    }
    passed = ok and not missing and all(o for _, o, _ in functional)
    report["passed"] = passed

    print(f"python      {report['python']}  {sys.executable}")
    print(f"checkout    {'OK' if ok else 'WRONG'}  {imported}")
    print(f"root        {ROOT}")
    for name in REQUIRED:
        print(f"  {name:9s} {versions[name] if versions[name] else 'MISSING'}")
    for item in report["functional"]:
        print(f"  {item['name']:9s} {'OK' if item['ok'] else 'FAIL'}  {item['detail']}")
    if missing:
        for line in missing:
            print(f"MISSING {line}")
    if args.json:
        path = Path(args.json)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
        print(f"report      {path}")
    print("RESULT", "PASS" if passed else "FAIL")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
