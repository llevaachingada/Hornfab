"""Matched cold-start benchmark: plain random (Sobol) search, CMA-ES and TuRBO on real horn solves.

Every replicate starts with the same ``N_INIT`` random horns, charged to every arm. CMA-ES and TuRBO
then start from the best of them. All arms get the same number of valid solves. Earlier comparisons
gave TuRBO a large CMA archive and started CMA at a converged design, so they could not say which
method searches better.

TuRBO uses the repository's own GP, acquisition and trust-region code. CMA-ES is pycma with the same
box handling and redraw-on-refusal rule as ``search/cma.py``. Run it with the Bayesian environment:

    <bayes python> tools/analysis/optimizer_benchmark.py arm    --problem fav008 --rep 1 --arm cma
    <bayes python> tools/analysis/optimizer_benchmark.py noise  --problem fav008
    <bayes python> tools/analysis/optimizer_benchmark.py verify --problem fav008
    <any python>   tools/analysis/optimizer_benchmark.py report

``noise`` solves 16 nearly identical horns along a short line: the scatter about a smooth curve is the
numerical noise an optimizer sees. ``verify`` re-solves each arm's winner plus a spread of other horns
on the finer frequency grid, to test whether the fast score ranks horns correctly.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "runs" / "optimizer_benchmark_home_goal_2026-12-08"
#: The owner's goal: hold one constant angle, H 75-85 and V 45-55, 500 mm wide. The first arms used the old 60-90 corridor.
BRIEF = ROOT / "examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml"
PROBLEMS = {"fav008": "examples/typologies/fav008_compact_xo1000_2026-11-29/fav008_roll_v2_size5_cont_s91354.yaml",
            "crowe_x": "examples/typologies/cd_v11_completion_2026-11-20/cd11c__crowe_x_osse_cd.yaml"}
ARMS = ("sobol", "cma", "turbo")
N_INIT, N_TOTAL, SIGMA0 = 20, 80, 0.2
MAX_DRAWS = 20 * N_TOTAL
VERIFY_SPREAD = 8


class Stop(Exception):
    """The arm's budget is spent."""


class Problem:
    """Real evaluations through the production evaluator, with one budget counter."""

    def __init__(self, name: str, folder: Path, mode: str = "screen", budget: int = N_TOTAL, cache: str = "shared"):
        from hornlab_search.config import load_config
        from hornlab_search.dataset.store import DatasetStore
        from hornlab_search.design.space import DesignSpace
        from hornlab_search.search import cma as search_cma
        self.cfg = load_config(ROOT / PROBLEMS[name], brief=BRIEF)
        self.space = DesignSpace.from_config(self.cfg)
        self.d, self.mode, self.budget = len(search_cma.free_search_keys(self.cfg)), mode, budget
        self.store = DatasetStore(ROOT / "dataset")
        # The Bayesian environment has no bempp, and an unknown SHA turns the shared solve cache off.
        # These solves use beat_cuda only, so say "not installed" and let the arms share their first horns.
        from hornlab_search.search.evaluate import collect_lib_shas
        shas = collect_lib_shas()
        if shas.get("hornlab_bempp_bem") == "unknown":
            shas["hornlab_bempp_bem"] = "not-installed"
        self.run_dir, self.backend, self.ctx = search_cma._prepare(
            self.cfg, folder, mode, None, self.store, OUT / "cache" / name / cache, 0.0, "optimizer_benchmark",
            ROOT / PROBLEMS[name], shas)
        self.rows: list[dict] = []
        self.draws = self.failures = 0

    def solve(self, x, source: str) -> float | None:
        """J of a valid horn, or None for a refused shape (refusals cost no budget)."""
        from hornlab_search.search.cma import _refusal
        from hornlab_search.search.evaluate import evaluate
        if len(self.rows) >= self.budget or self.draws >= MAX_DRAWS:
            raise Stop
        self.draws += 1
        x = np.clip(np.asarray(x, float), 0.0, 1.0)
        for _ in range(2):
            ev = evaluate(self.space.denormalize(x), self.space, self.cfg, self.mode, self.run_dir, self.store,
                          self.backend, ctx=self.ctx)
            if not ev.error or _refusal(ev):
                break
        if ev.error:
            if not _refusal(ev):
                self.failures += 1
                if self.failures >= 3:
                    raise RuntimeError(f"three solver failures; last: {ev.error[:300]}")
            return None
        self.rows.append({"n": len(self.rows), "source": source, "J": float(ev.objective), "design": ev.design_hash,
                          "x": x.tolist()})
        print(f"{len(self.rows)}/{self.budget} {source} J={ev.objective:.4f}", flush=True)
        return float(ev.objective)

    def best(self) -> dict:
        return min(self.rows, key=lambda r: r["J"])


def sobol(d: int, seed: int, n: int) -> np.ndarray:
    from scipy.stats import qmc
    return qmc.Sobol(d, scramble=True, seed=seed).random(n)


def run_sobol(p: Problem, points: np.ndarray, start: int) -> None:
    for x in points[start:]:
        p.solve(x, "sobol")


def run_cma(p: Problem, seed: int) -> None:
    import cma
    es = cma.CMAEvolutionStrategy(p.best()["x"], SIGMA0, {"bounds": [0.0, 1.0], "seed": seed, "verbose": -9,
                                                        "tolfun": 0.0, "tolfunhist": 0.0, "tolflatfitness": 10**9})
    while not es.stop():
        X, F = es.ask(), []
        for i, x in enumerate(X):
            J = p.solve(x, "cma")
            while J is None:                       # same rule as the product: redraw a refused shape
                X[i] = es.ask(1)[0]
                J = p.solve(X[i], "cma")
            F.append(J)
        es.tell(X, F)


def run_turbo(p: Problem, seed: int) -> None:
    from hornlab_search.bo import turbo
    from hornlab_search.bo.acquisition import build_acquisition, evaluate_candidates, stable_argmax
    from hornlab_search.bo.model import fit_model
    def data():
        X, J = np.array([r["x"] for r in p.rows]), np.array([[r["J"]] for r in p.rows])
        return SimpleNamespace(status="ok", d=p.d, n=len(X), X=X, J=J, Y=-J, n_min=0, ids=tuple(f"{r['n']:04d}" for r in p.rows))
    state = turbo.initial_state(data())
    for k in range(MAX_DRAWS):
        fit = fit_model(data(), seed=seed)
        if not fit.ok:
            raise RuntimeError(f"GP fit failed: {fit.reason}: {fit.detail}")
        lo, hi = turbo.box_bounds(state, fit.hyperparameters["lengthscales"])
        pool = lo + (hi - lo) * sobol(p.d, 7919 * seed + k, turbo.LOCAL_SOBOL_N)
        scores = evaluate_candidates(build_acquisition(fit), pool)
        if not scores.ok:
            raise RuntimeError(f"acquisition failed: {scores.reason}: {scores.detail}")
        x = pool[stable_argmax(scores.values, [f"{i:04d}" for i in range(len(pool))])]
        J = p.solve(x, "turbo")
        outcome = turbo.OUTCOME_REFUSAL if J is None else turbo.OUTCOME_MEASURED
        state = turbo.update_state(state, outcome=outcome, candidate=x, J=J)
        if not state.active:                       # the product stops here too; unused budget is reported
            return


def run_arm(name: str, rep: int, arm: str) -> None:
    folder = OUT / name / f"rep{rep}_{arm}"
    if (folder / "arm.json").is_file():
        print(f"{folder.name}: already done")
        return
    p, start = Problem(name, folder, cache=f"rep{rep}"), time.time()
    points = sobol(p.d, 1000 + rep, 2048)
    used = 0
    try:
        while len(p.rows) < N_INIT:
            p.solve(points[used], "init")
            used += 1
        {"sobol": lambda: run_sobol(p, points, used), "cma": lambda: run_cma(p, 100 + rep),
         "turbo": lambda: run_turbo(p, 100 + rep)}[arm]()
    except Stop:
        pass
    write(folder / "arm.json", {"problem": name, "rep": rep, "arm": arm, "dimensions": p.d, "valid": len(p.rows),
                                "draws": p.draws, "solver_failures": p.failures, "hours": round((time.time() - start) / 3600, 2),
                                "rows": p.rows})


def arms(name: str) -> list[dict]:
    return [json.loads(f.read_text(encoding="utf-8")) for f in sorted((OUT / name).glob("rep*_*/arm.json"))]


def run_noise(name: str) -> None:
    """Sixteen horns along a line of length 0.02 (2% of the box) through the best horn found so far."""
    done = arms(name)
    if not done:
        raise SystemExit("run at least one arm first")
    best = min((r for a in done for r in a["rows"]), key=lambda r: r["J"])
    p = Problem(name, OUT / name / "noise", budget=32, cache="noise")
    out = []
    for k in range(2):
        u = np.random.default_rng(k).normal(size=p.d)
        u /= np.linalg.norm(u)
        for t in np.linspace(-0.01, 0.01, 16):
            J = p.solve(np.asarray(best["x"]) + t * u, "noise")
            out.append({"line": k, "t": float(t), "J": J})
    write(OUT / name / "noise.json", {"problem": name, "center": best, "points": out})


def run_verify(name: str) -> None:
    """Each arm's winner, plus a spread of other horns over the whole score range."""
    done = arms(name)
    rows = {r["design"]: r for a in done for r in a["rows"]}
    winners = {min(a["rows"], key=lambda r: r["J"])["design"] for a in done}
    rest = sorted((r for d, r in rows.items() if d not in winners), key=lambda r: r["J"])
    spread = [rest[int(i)] for i in np.linspace(0, len(rest) * 0.6, VERIFY_SPREAD)]
    picks = [rows[d] for d in sorted(winners)] + spread
    p = Problem(name, OUT / name / "verify", mode="verify", budget=len(picks), cache="verify")
    write(OUT / name / "verify.json", {"problem": name, "rows": [
        {"design": r["design"], "screen_J": r["J"], "winner": r["design"] in winners, "verify_J": p.solve(r["x"], "verify")} for r in picks]})


def write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    tmp.replace(path)


def summarize(name: str) -> dict:
    out: dict = {"arms": [], "paired": {}}
    done = arms(name)
    best = {}
    for a in done:
        J = np.minimum.accumulate([r["J"] for r in a["rows"]])
        best[a["rep"], a["arm"]] = float(J[-1])
        out["arms"].append({"rep": a["rep"], "arm": a["arm"], "valid": a["valid"], "draws": a["draws"],
                            "best_at": {str(n): round(float(J[min(n, len(J)) - 1]), 4) for n in (20, 40, 60, 80)}})
    for one, two in (("cma", "sobol"), ("turbo", "sobol"), ("turbo", "cma")):
        diff = [best[r, one] - best[r, two] for r in sorted({k[0] for k in best}) if (r, one) in best and (r, two) in best]
        if diff:
            out["paired"][f"{one} minus {two}"] = {"per_replicate": np.round(diff, 4).tolist(), "median": round(float(np.median(diff)), 4),
                                                   f"{one}_better_in": f"{sum(x < 0 for x in diff)}/{len(diff)}"}
    noise = OUT / name / "noise.json"
    if noise.is_file():
        pts = json.loads(noise.read_text(encoding="utf-8"))["points"]
        sd = []
        for k in (0, 1):
            t, J = np.array([(q["t"], q["J"]) for q in pts if q["line"] == k and q["J"] is not None]).T
            fit = np.polyval(np.polyfit(t, J, 2), t)
            sd.append(round(float(np.sqrt(((J - fit) ** 2).sum() / (len(J) - 3))), 5))
        out["noise_sd_J"] = sd
    verify = OUT / name / "verify.json"
    if verify.is_file():
        from scipy.stats import kendalltau
        rows = [r for r in json.loads(verify.read_text(encoding="utf-8"))["rows"] if r["verify_J"] is not None]
        s, v = np.array([(r["screen_J"], r["verify_J"]) for r in rows]).T
        out["screen_vs_verify"] = {"horns": len(rows), "kendall_tau": round(float(kendalltau(s, v).statistic), 3),
                                   "mean_shift": round(float((v - s).mean()), 4), "sd_shift": round(float((v - s).std(ddof=1)), 4)}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("action", choices=("arm", "noise", "verify", "report"))
    ap.add_argument("--problem", choices=sorted(PROBLEMS))
    ap.add_argument("--rep", type=int)
    ap.add_argument("--arm", choices=ARMS)
    a = ap.parse_args()
    if a.action == "report":
        result = {name: summarize(name) for name in PROBLEMS if arms(name)}
        write(OUT / "report.json", result)
        print(json.dumps(result, indent=1))
        return 0
    os.environ.setdefault("HORNLAB_GPU_LOCK", "refuse")
    from hornlab_search.search.gpulock import GpuBusyError, gpu_lock
    from hornlab_search.solve import worker
    try:
        with gpu_lock(f"optimizer_benchmark {a.action} {a.problem}", runs_root=ROOT / "runs", policy="refuse"):
            worker.install_handlers()
            if a.action == "arm":
                run_arm(a.problem, a.rep, a.arm)
            else:
                {"noise": run_noise, "verify": run_verify}[a.action](a.problem)
            worker.detach()
    except GpuBusyError as exc:
        print(exc, file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
