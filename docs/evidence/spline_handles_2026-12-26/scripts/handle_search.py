"""Trust-region search on a linear model of the complex pressure. One GPU process, resumes from its own ledger.

    handle_search.py CONFIG --name NAME [--solves 50] [--probe 2.0]

Probe every knob once (one-sided), then repeat: minimise the real fitness on the model inside a box, solve that point,
correct the Jacobian (Broyden), move only if the SOLVED fitness is lower. Works for any config whose knobs are the
searched ones: ``--scale`` is the number of knob units that count as 1 (mm for handles).
"""
import argparse, json, os, sys, time, types
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); os.environ.setdefault("HORNLAB_GPU_LOCK", "refuse")
from hornlab_search.config import load_config
from hornlab_search.design.space import DesignSpace
from hornlab_search.search.home_fitness import home_w1_fitness

FID = "home_w1_12k7_v1"


def features(z):
    """on-axis-normalised complex cuts + throat impedance"""
    ih, iv = int(np.argmin(abs(z["h_angles_deg"]))), int(np.argmin(abs(z["v_angles_deg"])))
    return np.concatenate([(z["p_h"] / z["p_h"][:, ih:ih + 1]).ravel(), (z["p_v"] / z["p_v"][:, iv:iv + 1]).ravel(), z["z_throat"]])


def fitness(y, m, size=0.0, fid=FID):
    n, a, b = len(m.f), len(m.h), len(m.v)
    db = lambda p: 20 * np.log10(np.abs(p) + 1e-12)
    r = types.SimpleNamespace(freqs_hz=m.f, h_angles_deg=m.h, v_angles_deg=m.v, spl_h_db=db(y[:n * a].reshape(n, a)),
                              spl_v_db=db(y[n * a:n * (a + b)].reshape(n, b)), z_throat=y[n * (a + b):])
    return home_w1_fitness(r, size, fitness_id=fid)


def minimise(fun, x0, lo, hi, seed, seconds=25.0):
    import cma
    best, t0 = (fun(x0), np.array(x0)), time.time()
    for k in range(3):
        es = cma.CMAEvolutionStrategy(np.clip(x0, lo + 1e-6, hi - 1e-6), 0.3 * float((hi - lo).max()) / 2 ** k,
                                      {"bounds": [lo, hi], "seed": seed + k + 1, "verbose": -9, "maxfevals": 1200})
        while not es.stop() and time.time() - t0 < seconds:
            X = es.ask(); F = [fun(x) for x in X]; es.tell(X, F)
            i = int(np.argmin(F))
            if F[i] < best[0]: best = (F[i], np.array(X[i]))
    return best


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("config"); ap.add_argument("--name", required=True)
    ap.add_argument("--solves", type=int, default=50); ap.add_argument("--probe", type=float, default=2.0)
    ap.add_argument("--radius", type=float, default=2.0); a = ap.parse_args()
    from hornlab_search.dataset.store import DatasetStore
    from hornlab_search.search import cma as C
    from hornlab_search.search.evaluate import evaluate
    from hornlab_search.search.gpulock import gpu_lock
    cfg = load_config(a.config); space = DesignSpace.from_config(cfg)
    keys = list(cfg.bounds_raw); lo = np.array([cfg.bounds_raw[k]["lo"] for k in keys], float)
    hi = np.array([cfg.bounds_raw[k]["hi"] for k in keys], float); x_host = np.array([cfg.seed_params[k] for k in keys], float)
    run = ROOT / "runs/spline_handles_2026-12-26" / a.name; run.mkdir(parents=True, exist_ok=True)
    led = run / "ledger.jsonl"; rows = [json.loads(l) for l in led.read_text().splitlines()] if led.exists() else []
    order = list(space.keys())
    assert sorted(order) == sorted(keys), (order, keys)

    def design(x):
        u = (np.asarray(x) - lo) / (hi - lo); d = dict(zip(keys, u))
        return space.denormalize(np.array([d[k] for k in order]))
    assert design(x_host).hash() == space.seed.hash(), "host does not round-trip"

    store = DatasetStore(ROOT / "dataset")
    with gpu_lock(f"handle_search {a.name}", runs_root=ROOT / "runs"):
        run, backend, ctx = C._prepare(cfg, run, "screen", None, store, ROOT / "cache", 0.0, " ".join(sys.argv), a.config, None)

        def solve(x, kind, pred=None, radius=None):
            n = len(rows)
            if n >= a.solves: return None
            ev = evaluate(design(x), space, cfg, "screen", run, store, backend, ctx=ctx)
            r = {"n": n, "kind": kind, "x": [round(float(v), 6) for v in x], "hash": ev.design_hash, "F": float(ev.objective),
                 "pred": pred, "radius": radius, "ok": not ev.error, "error": (ev.error or "")[:200], "utc": time.strftime("%FT%TZ", time.gmtime())}
            r.update({k: (ev.terms or {}).get(k) for k in ("w1_h_mean_deg", "w1_h_rms_deg", "w1_v_mean_deg", "w1_v_rms_deg", "fit_load",
                                                         "fit_size", "hf_hold_h_rms_deg", "hf_hold_v_rms_deg", "J_v11")})
            rows.append(r); led.open("a").write(json.dumps(r) + "\n")
            print(json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k not in ("utc", "error") or v}), flush=True)
            return r

        def load(r): return np.load(run / "designs" / r["hash"] / "response.npz", allow_pickle=True)
        host = next((r for r in rows if r["kind"] == "host"), None) or solve(x_host, "host")
        z = load(host); m = types.SimpleNamespace(f=z["freqs_hz"], h=z["h_angles_deg"], v=z["v_angles_deg"])
        chk, _ = fitness(features(z), m, host["fit_size"] or 0.0); print("rescore check", chk, host["F"]); assert abs(chk - host["F"]) < 1e-6
        done = {r["kind"] for r in rows}
        for i, k in enumerate(keys):
            if f"probe:{k}" in done: continue
            x = x_host.copy(); x[i] += a.probe if x[i] + a.probe <= hi[i] else -a.probe; solve(x, f"probe:{k}")
        # rebuild the model from the ledger, so a resumed run continues from the same state
        X = {r["n"]: np.array(r["x"]) for r in rows if r["ok"]}; Y = {r["n"]: features(load(r)) for r in rows if r["ok"]}
        J = np.zeros((len(keys), len(Y[0])), complex)
        for r in rows:
            if r["kind"].startswith("probe:") and r["ok"]:
                i = keys.index(r["kind"][6:]); J[i] = (Y[r["n"]] - Y[0]) / (X[r["n"]][i] - X[0][i])
        best = 0; radius = a.radius

        def learn(n, base):
            dx = X[n] - X[base]; q = float(dx @ dx)
            if q > 1e-9: J[:] += np.outer(dx, Y[n] - Y[base] - dx @ J) / q
        for r in rows:
            if r["ok"] and r["kind"].startswith("probe:") and r["F"] < rows[best]["F"]: best = r["n"]
        for r in rows:
            if r["ok"] and r["kind"] == "step":
                learn(r["n"], best); radius = r["next_radius"] if "next_radius" in r else r["radius"]
                if r["F"] < rows[best]["F"]: best = r["n"]; radius = min(6.0, radius * 1.3)
                else: radius *= 0.6
        while len(rows) < a.solves:
            size = rows[best]["fit_size"] or 0.0
            fun = lambda x: fitness(Y[best] + (np.asarray(x) - X[best]) @ J, m, size)[0]
            l, h = np.maximum(lo, X[best] - radius), np.minimum(hi, X[best] + radius)
            pred, x = minimise(fun, X[best], l, h, len(rows)); gain = rows[best]["F"] - pred
            if gain < 0.01 or radius < 0.25:
                print(f"stop: best {best} F {rows[best]['F']:.3f}, predicted gain {gain:.3f}, radius {radius:.2f}"); break
            r = solve(x, "step", float(pred), float(radius))
            if r is None: break
            if not r["ok"]: radius *= 0.6; continue
            X[r["n"]], Y[r["n"]] = np.array(r["x"]), features(load(r)); learn(r["n"], best)
            if r["F"] < rows[best]["F"]: best = r["n"]; radius = min(6.0, radius * 1.3)
            else: radius *= 0.6
        C._detach(backend)
    print("BEST", json.dumps(rows[best]))


if __name__ == "__main__": main()
