"""CMA-ME on the cheap linear model: one set of nudge solves in, a menu of different horns out. CPU only, about a minute.

    .venv\\Scripts\\python.exe -B docs/handoffs/two_way_six_2026-12-29/scripts/menu_cma_me.py RUN [--evals 12000] [--reach 2]

RUN = a finished handle_search run (runs/spline_handles_2026-12-26/RUN). Its host and one-handle solves give the Jacobian J of the sound
pressure. pyribs then fills a grid over two traits with the best horn found in every cell. Nothing is solved, every number is a
PREDICTION: solve the cells you like. Change ``traits`` for another menu. This is the use of CMA-ME that fits a 45-second solve;
driving real solves with it needs several hundred of them.
"""
import argparse, json, sys, time, types
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "docs/evidence/spline_handles_2026-12-26/scripts"), str(Path(__file__).parent)]
from handle_search import features, fitness
from archive_map import widths


def load(run):
    d = ROOT / "runs/spline_handles_2026-12-26" / run; rows = [json.loads(l) for l in (d / "ledger.jsonl").read_text().splitlines()]; keys = json.loads((d / "keys.json").read_text()); z = lambda r: np.load(d / "designs" / r["hash"] / "response.npz", allow_pickle=True)
    h = rows[0]; a = z(h); m = types.SimpleNamespace(f=a["freqs_hz"], h=a["h_angles_deg"], v=a["v_angles_deg"]); y = features(a); J, mm = np.zeros((len(keys), len(y)), complex), np.zeros(len(keys))
    for r in rows:
        if r["kind"].startswith("probe:") and r["ok"]: i = keys.index(r["kind"][6:]); mm[i] = r["x"][i] - h["x"][i]; J[i] = features(z(r)) - y          # J per probe step, so all handles share one unit
    return keys, m, y, J, mm


def traits(y, m):
    """(H width at 1 kHz, throat resistance 800-1400 Hz in dB)"""
    n = len(m.f); w = widths(20 * np.log10(abs(y[:n * len(m.h)].reshape(n, -1)) + 1e-12), np.asarray(m.h, float)); re = np.real(y[n * (len(m.h) + len(m.v)):n * (len(m.h) + len(m.v)) + n]); g = np.log(np.geomspace(800, 1400, 16)); return float(np.interp(np.log(1000), np.log(m.f), w)), float(10 * np.log10(np.mean(np.clip(np.interp(g, np.log(m.f), re), 1e-3, None))))


def main():
    from ribs.archives import GridArchive; from ribs.emitters import EvolutionStrategyEmitter; from ribs.schedulers import Scheduler
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--evals", type=int, default=12000); ap.add_argument("--reach", type=float, default=2., help="largest move of any handle, in probe steps"); a = ap.parse_args(); keys, m, y, J, mm = load(a.run); n = len(keys); t = time.time()
    rng = np.random.default_rng(0); T = np.array([traits(y + x @ J, m) for x in rng.uniform(-a.reach, a.reach, (400, n))]); lo, hi = T.min(0), T.max(0); pad = .15 * (hi - lo); A = GridArchive(solution_dim=n, dims=[8, 8], ranges=list(zip(lo - pad, hi + pad)), seed=1)
    S = Scheduler(A, [EvolutionStrategyEmitter(A, x0=np.zeros(n), sigma0=.4, batch_size=30, bounds=[(-a.reach, a.reach)] * n, seed=s) for s in range(4)]); done = 0
    while done < a.evals: X = S.ask(); Q = [y + x @ J for x in X]; S.tell(np.array([-fitness(q, m)[0] for q in Q]), np.array([traits(q, m) for q in Q])); done += len(X)
    F0, T0 = fitness(y, m)[0], traits(y, m); d = A.data(return_type="pandas").sort_values("objective", ascending=False); print(f"{a.run}: {n} handles, {n + 1} real solves used, {done} model calls in {time.time() - t:.0f} s, {len(d)} of 64 cells filled"); print(f"host: score {F0:.2f}, H at 1 kHz {T0[0]:.0f} deg, crossover output {T0[1]:+.1f} dB"); print(f"reachable: H at 1 kHz {d.measures_0.min():.0f} to {d.measures_0.max():.0f} deg, output {d.measures_1.min():+.1f} to {d.measures_1.max():+.1f} dB")
    print("best predicted score per cell (rows: crossover output, columns: H width at 1 kHz)"); G = np.full((8, 8), np.nan); i = np.array(np.unravel_index(d["index"].to_numpy(int), (8, 8))); G[i[1], i[0]] = -d.objective.to_numpy(); b = A.boundaries; print("          " + " ".join(f"{(b[0][k] + b[0][k + 1]) / 2:6.1f}" for k in range(8)))
    for r in range(7, -1, -1): print(f"{(b[1][r] + b[1][r + 1]) / 2:+7.2f} dB " + " ".join("     ." if np.isnan(v) else f"{v:6.2f}" for v in G[r]))


if __name__ == "__main__": main()
