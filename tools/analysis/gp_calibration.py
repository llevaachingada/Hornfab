"""Are the Bayesian model's error bars honest on real searches? CPU only; needs the Bayesian environment.

    <bayes python> tools/analysis/gp_calibration.py --runs 12 --out docs/evidence/math_audit_2026-12-08/gp_calibration.json

For each large stored CMA run it fits the production GP to the first 60% of the valid solves and predicts
the next 20. That is the question a proposal asks: horns the model has not seen, in the region the
search is moving into. ``noise`` refits with a learned noise level instead of the fixed 1e-6, and
``log`` models log(J), to show whether either production choice costs accuracy.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
AHEAD = 20


def load(run: Path):
    """(X in the unit box, J) for the run's distinct valid designs, in search order."""
    from hornlab_search.config import load_config
    from hornlab_search.design.space import DesignSpace
    from hornlab_search.search.cma import free_search_keys
    from hornlab_search.search.evaluate import read_ndjson
    from hornlab_search.types import Design
    cfg = load_config(run / "config.yaml")
    space, X, J, seen = DesignSpace.from_config(cfg), [], [], set()
    for row in read_ndjson(run / "search.ndjson"):
        h, j = row.get("design_hash"), row.get("objective")
        path = run / "designs" / str(h) / "design.json"
        if row.get("error") or h in seen or j is None or j >= 900 or not path.is_file():
            continue
        seen.add(h)
        d = json.loads(path.read_text(encoding="utf-8"))
        X.append(space.normalize(Design(family=d["family"], params=d["params"])))
        J.append(float(j))
    X = np.array(X)
    if X.ndim != 2 or X.shape[1] != len(free_search_keys(cfg)) or not np.isfinite(X).all():
        raise ValueError("designs do not map to the search box")
    return X, np.array(J)


def forecast(X, J, n, kind: str):
    """(mean, sd) of the next AHEAD scores, in the modelled unit (J or log J)."""
    import torch
    y = np.log(J) if kind == "log" else J
    if kind == "noise":
        from botorch.fit import fit_gpytorch_mll
        from botorch.models import SingleTaskGP
        from botorch.models.transforms.outcome import Standardize
        from gpytorch.mlls import ExactMarginalLogLikelihood
        m = SingleTaskGP(torch.tensor(X[:n]), torch.tensor(y[:n, None]), outcome_transform=Standardize(m=1))
        fit_gpytorch_mll(ExactMarginalLogLikelihood(m.likelihood, m))
        post = m.posterior(torch.tensor(X[n:n + AHEAD]), observation_noise=True)
        return post.mean.detach().numpy()[:, 0], post.variance.detach().sqrt().numpy()[:, 0]
    from hornlab_search.bo.model import fit_model
    target = y[:n, None]
    fit = fit_model(SimpleNamespace(status="ok", d=X.shape[1], n=n, X=X[:n], J=target, Y=-target, n_min=0, ids=()))
    if not fit.ok:
        raise RuntimeError(fit.reason)
    post = fit.model.posterior(torch.tensor(X[n:n + AHEAD]))
    return -post.mean.detach().numpy()[:, 0], post.variance.detach().sqrt().numpy()[:, 0]


def main() -> int:
    from scipy.stats import spearmanr
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", type=int, default=12)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    found = []
    for path in (ROOT / "runs").glob("2026*-screen-*/run.json"):
        try:
            r = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if r.get("algorithm") is None and (r.get("stats") or {}).get("non_cached", 0) >= 100:
            found.append((r["config_name"], r["stats"]["non_cached"], path.parent))
    largest: dict[str, tuple] = {}
    for name, n, run in found:                           # one run per task, so no task dominates
        if n > largest.get(name, (0,))[0]:
            largest[name] = (n, run)
    rows, skipped = [], {}
    for name, (_, run) in sorted(largest.items(), key=lambda kv: -kv[1][0]):
        if len(rows) >= a.runs:
            break
        try:
            X, J = load(run)
            n = int(0.6 * len(J))
            if n < 50 or len(J) < n + AHEAD:
                raise ValueError(f"only {len(J)} usable designs")
            row = {"run": run.name, "task": name, "dimensions": X.shape[1], "trained_on": n}
            for kind in ("production", "noise", "log"):
                mean, sd = forecast(X, J, n, kind)
                y = (np.log(J) if kind == "log" else J)[n:n + AHEAD]
                z = (y - mean) / sd
                row[kind] = {"inside_95pct": round(float((np.abs(z) < 1.96).mean()), 2), "z_rms": round(float(np.sqrt((z ** 2).mean())), 2),
                             "rank_corr": round(float(spearmanr(mean, y).statistic), 2),
                             "error_vs_guessing_mean": round(float(np.sqrt(((y - mean) ** 2).mean()) / y.std()), 2)}
            rows.append(row)
            print(json.dumps(row), flush=True)
        except Exception as exc:  # noqa: BLE001 - an unusable old run is listed, not fatal
            skipped[run.name] = f"{type(exc).__name__}: {str(exc)[:120]}"
    summary = {kind: {k: round(float(np.median([r[kind][k] for r in rows])), 2) for k in rows[0][kind]}
               for kind in ("production", "noise", "log")} if rows else {}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps({"median": summary, "runs": rows, "skipped": skipped}, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(summary, indent=1), f"{len(skipped)} runs skipped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
