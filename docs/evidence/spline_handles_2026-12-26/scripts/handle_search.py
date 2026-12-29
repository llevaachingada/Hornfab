"""Trust-region search on a linear model of the complex pressure. One GPU process, resumes from its own ledger.

    handle_search.py CONFIG --name NAME [--solves 50] [--probe 2.0]

Probe every knob once (one-sided), then repeat: minimise the real fitness on the model inside a box, solve that point,
correct the Jacobian (Broyden), move only if the SOLVED fitness is lower. When it stalls, measure the Jacobian once
more at the best point if the budget allows, then stop. Works for any searched knobs: every knob is
measured in twelfths of its own range, so one unit is 1 mm for a +-6 mm handle. Probe and radius are in those units.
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


def diagonal(z, at=45.0):
    """(columns, weights): dB at 0-90 degrees off axis, ``at`` degrees around the axis (0 = H, 90 = V) = weights @ dB(balloon[columns])"""
    from scipy.spatial import Delaunay
    d = z["balloon_dirs"]; th = np.degrees(np.arccos(np.clip(d[:, 2], -1, 1))); ph = np.arctan2(np.abs(d[:, 1]), np.abs(d[:, 0]))
    keep = np.flatnonzero(th <= 100); xy = np.c_[th * np.cos(ph), th * np.sin(ph)][keep]
    _, u = np.unique(np.round(xy, 6), axis=0, return_index=True); keep, xy = keep[u], xy[u]
    q = np.arange(0, 91); q = np.c_[q * np.sqrt(0.5), q * np.sqrt(0.5)] if at == 45 else np.c_[q * np.cos(np.radians(at)), q * np.sin(np.radians(at))]; tri = Delaunay(xy); i = tri.find_simplex(q); T = tri.transform[i]
    b = np.einsum("kij,kj->ki", T[:, :2], q - T[:, 2]); b = np.c_[b, 1 - b.sum(1)]; v = tri.simplices[i]
    cols = np.unique(v); W = np.zeros((len(q), len(cols)))
    for k in range(len(q)): np.add.at(W[k], np.searchsorted(cols, v[k]), b[k])
    return keep[cols], W


def wobble45(y, m, dg, lo=1600.0):
    """rms of the beam width on the diagonal line of ``dg`` about its own mean, 1.6 kHz up"""
    n = len(m.f); k0 = n * (len(m.h) + len(m.v)) + n
    s = 20 * np.log10(np.abs(y[k0:].reshape(n, -1)) + 1e-12) @ dg[1].T; s = s - s[:, :1]; w = []
    for row in s[m.f >= lo]:
        i = np.flatnonzero(row < -6)
        w.append(180.0 if not len(i) else 2 * (i[0] - 1 + (row[i[0] - 1] + 6) / (row[i[0] - 1] - row[i[0]])))
    return float(np.std(w))


def features(z, dg=None):
    """on-axis-normalised complex cuts + throat impedance (+ the balloon points of the 45-degree line)"""
    ih, iv = int(np.argmin(abs(z["h_angles_deg"]))), int(np.argmin(abs(z["v_angles_deg"])))
    return np.concatenate([(z["p_h"] / z["p_h"][:, ih:ih + 1]).ravel(), (z["p_v"] / z["p_v"][:, iv:iv + 1]).ravel(), z["z_throat"]]
                          + ([] if dg is None else [(z["p_balloon"][:, dg[0]] / z["p_h"][:, ih:ih + 1]).ravel()]))


def fitness(y, m, size=0.0, fid=FID):
    n, a, b = len(m.f), len(m.h), len(m.v)
    db = lambda p: 20 * np.log10(np.abs(p) + 1e-12)
    r = types.SimpleNamespace(freqs_hz=m.f, h_angles_deg=m.h, v_angles_deg=m.v, spl_h_db=db(y[:n * a].reshape(n, a)),
                              spl_v_db=db(y[n * a:n * (a + b)].reshape(n, b)), z_throat=y[n * (a + b):n * (a + b) + n])
    return home_w1_fitness(r, size, fitness_id=fid)


def minimise(fun, x0, lo, hi, seed, seconds=25.0):
    import cma
    seconds = seconds if len(x0) <= 15 else 2 * seconds
    best, t0 = (fun(x0), np.array(x0)), time.time()
    for k in range(3):
        es = cma.CMAEvolutionStrategy(np.clip(x0, lo + 1e-6, hi - 1e-6), 0.3 * float((hi - lo).max()) / 2 ** k,
                                      {"bounds": [lo, hi], "seed": seed + k + 1, "verbose": -9, "maxfevals": 1200 if len(x0) <= 15 else 4000})
        while not es.stop() and time.time() - t0 < seconds:
            X = es.ask(); F = [fun(x) for x in X]; es.tell(X, F)
            i = int(np.argmin(F))
            if F[i] < best[0]: best = (F[i], np.array(X[i]))
    return best


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("config"); ap.add_argument("--name", required=True)
    ap.add_argument("--solves", type=int, default=50); ap.add_argument("--probe", type=float, default=2.0)
    ap.add_argument("--radius", type=float, default=2.0)
    ap.add_argument("--diag", action="store_true", help="cost for 45-degree beam-width wobble above the host's own")
    ap.add_argument("--bulge", type=float, help="handles only: centreline bulge limit in percent, or the host's own bulge where that is larger (tools/horn_sections.py); a cost, not a refusal")
    ap.add_argument("--diag-max", type=float, help="with --diag: 45-degree wobble target in degrees when the host is worse than this")
    ap.add_argument("--diag-at", type=float, default=45.0, help="with --diag: angle around the axis to listen at; use the corner (tools/handle_lines.py)")
    ap.add_argument("--lead", type=float, help="with --bulge: mm by which the corners or sides may stand ahead of the top (owner's front-edge rule); a cost")
    a = ap.parse_args()
    from hornlab_search.dataset.store import DatasetStore
    from hornlab_search.search import cma as C
    from hornlab_search.search.evaluate import evaluate
    from hornlab_search.search.gpulock import gpu_lock
    cfg = load_config(a.config); space = DesignSpace.from_config(cfg)
    run = ROOT / "runs/spline_handles_2026-12-26" / a.name; run.mkdir(parents=True, exist_ok=True)
    names, kf = list(space.keys()), run / "keys.json"          # the order of "x" in the ledger, fixed by the first launch
    if not kf.exists(): kf.write_text(json.dumps(names))
    keys = json.loads(kf.read_text()); perm = [keys.index(k) for k in names]
    lo = np.array([cfg.bounds_raw[k]["lo"] for k in keys], float)
    hi = np.array([cfg.bounds_raw[k]["hi"] for k in keys], float); x_host = np.array([cfg.seed_params[k] for k in keys], float)
    led = run / "ledger.jsonl"; rows = [json.loads(l) for l in led.read_text().splitlines()] if led.exists() else []
    S, lo0 = (hi - lo) / 12.0, lo.copy(); lo, hi, x_host = lo / S, hi / S, x_host / S

    def design(x): return space.denormalize(((np.asarray(x) * S - lo0) / (12.0 * S))[perm])
    assert design(x_host).hash() == space.seed.hash(), "host does not round-trip"

    # shape cost: the walls are linear in the handles, so the bulge is read from a first-order model of the sections
    if a.bulge is not None:
        from hornlab_search.design.generators import family_registry
        from tools.horn_sections import check
        R = next(f for f in family_registry.mesh_build_families() if f.is_family_spec(cfg.generator))
        P = np.asarray(cfg.generator["rows"]["points"], float); kn = cfg.generator["rows"]["knots"]
        extra = {"corner_deg": cfg.generator["rows"]["corner_deg"]} if "corner_deg" in cfg.generator["rows"] else {}

        def bulges(x):
            c = check(R.deform(P, dict(zip(keys, np.asarray(x) * S)), kn, **extra)); e = c["edge_mm"]
            return np.nan_to_num(np.r_[c["bulge_pct"]["top"], c["bulge_pct"]["side"], e["corner"] - e["top"], e["side"] - e["top"]])
        memo, limit = {}, np.maximum(a.bulge, bulges(x_host)); limit[-2:] = np.inf if a.lead is None else a.lead

        def shape_cost(x, near=None):
            if near is None: b = bulges(x)
            else:
                t = tuple(np.round(near, 6))
                if t not in memo: memo[t] = (bulges(near), np.array([(bulges(near + d) - bulges(near - d)) / 2 for d in np.eye(len(keys))]))
                b = memo[t][0] + (np.asarray(x) - near) @ memo[t][1]
            return 0.02 * float(np.sum(np.clip(b - limit, 0, None) ** 2))
    else:
        def shape_cost(x, near=None): return 0.0

    store = DatasetStore(ROOT / "dataset")
    with gpu_lock(f"handle_search {a.name}", runs_root=ROOT / "runs"):
        run, backend, ctx = C._prepare(cfg, run, "screen", None, store, ROOT / "cache", 0.0, " ".join(sys.argv), a.config, None)

        def solve(x, kind, pred=None, radius=None, base=0):
            n = len(rows)
            if n >= a.solves: return None
            ev = evaluate(design(x), space, cfg, "screen", run, store, backend, ctx=ctx)
            r = {"n": n, "kind": kind, "x": [round(float(v), 6) for v in np.asarray(x) * S], "hash": ev.design_hash, "F": float(ev.objective),
                 "pred": pred, "radius": radius, "base": base, "ok": not ev.error, "error": (ev.error or "")[:200], "utc": time.strftime("%FT%TZ", time.gmtime())}
            r.update({k: (ev.terms or {}).get(k) for k in ("w1_h_mean_deg", "w1_h_rms_deg", "w1_v_mean_deg", "w1_v_rms_deg", "fit_load",
                                                         "fit_size", "hf_hold_h_rms_deg", "hf_hold_v_rms_deg", "J_v11")})
            rows.append(r); led.open("a").write(json.dumps(r) + "\n")
            print(json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k not in ("utc", "error") or v}), flush=True)
            return r

        def load(r): return np.load(run / "designs" / r["hash"] / "response.npz", allow_pickle=True)
        host = next((r for r in rows if r["kind"] == "host"), None) or solve(x_host, "host")
        z = load(host); m = types.SimpleNamespace(f=z["freqs_hz"], h=z["h_angles_deg"], v=z["v_angles_deg"])
        chk, _ = fitness(features(z), m, host["fit_size"] or 0.0); print("rescore check", chk, host["F"]); assert abs(chk - host["F"]) < 1e-6
        # one state machine for live solves and for replaying the ledger, so a resumed run continues where it stopped
        dg = diagonal(z, a.diag_at) if a.diag else None; w0 = wobble45(features(z, dg), m, dg) if a.diag else 0.0
        def diag_cost(y): return max(0.0, wobble45(y, m, dg) - w0) / 3.0 if a.diag else 0.0
        if a.diag: print(f"host wobble at {a.diag_at:.0f} degrees {w0:.2f}")
        if a.diag and a.diag_max is not None: w0 = min(w0, a.diag_max)
        X, Y, J = {}, {}, np.zeros((len(keys), len(features(z, dg))), complex)
        st = {"best": 0, "radius": a.radius, "new": [], "again": False}

        def score(n): return rows[n]["F"] + (sc.setdefault(n, shape_cost(X[n]) + diag_cost(Y[n])) if n in X else 0.0)
        sc = {}

        def absorb(r):
            n, kind = r["n"], r["kind"]
            if not r["ok"]:
                if kind == "step": st["radius"] *= 0.6
                return
            X[n], Y[n] = np.array(r["x"]) / S, features(load(r), dg)
            if kind.startswith(("probe:", "reprobe:")):
                i, b = keys.index(kind.split(":")[1]), r.get("base", 0)
                J[i] = (Y[n] - Y[b]) / (X[n][i] - X[b][i]); st["new"].append(n)
                if kind.startswith("re"): st["again"] = True
            elif kind == "step":
                settle(); b = st["best"]; dx = X[n] - X[b]; q = float(dx @ dx)
                if q > 1e-9: J[:] += np.outer(dx, Y[n] - Y[b] - dx @ J) / q
                if score(n) < score(b): st.update(best=n, radius=min(6.0, r["radius"] * 1.3))
                else: st["radius"] = r["radius"] * 0.6

        def settle():
            """after a block of probes: move to the best one; after a re-measured Jacobian also reset the radius"""
            if any(rows[n]["kind"].startswith("re") for n in st["new"]): st["radius"] = a.radius
            for n in st["new"]:
                if score(n) < score(st["best"]): st["best"] = n
            st["new"] = []

        def probes(prefix, base, size):
            done = {r["kind"] for r in rows}
            for i, k in enumerate(keys):
                if f"{prefix}:{k}" in done: continue
                x = X[base].copy(); x[i] += size if x[i] + size <= hi[i] else -size
                r = solve(x, f"{prefix}:{k}", base=base)
                if r is None: return
                absorb(r)

        for r in rows: absorb(r)
        probes("probe", 0, a.probe)
        half = [r for r in rows if r["kind"].startswith("reprobe:")]
        if half and rows[-1]["kind"].startswith("re"): probes("reprobe", half[0]["base"], 1.0)
        while len(rows) < a.solves:
            settle(); best, radius = st["best"], st["radius"]; size = rows[best]["fit_size"] or 0.0
            def fun(x):
                y = Y[best] + (np.asarray(x) - X[best]) @ J
                return fitness(y, m, size)[0] + shape_cost(x, X[best]) + diag_cost(y)
            l, h = np.maximum(lo, X[best] - radius), np.minimum(hi, X[best] + radius)
            pred, x = minimise(fun, X[best], l, h, len(rows)); gain = score(best) - pred
            if gain < 0.01 or radius < 0.25:
                print(f"stalled: best {best} F {rows[best]['F']:.3f}, predicted gain {gain:.3f}, radius {radius:.2f}", flush=True)
                if st["again"] or a.solves - len(rows) < len(keys) + 3: break
                probes("reprobe", best, 1.0); st["again"] = True; continue
            r = solve(x, "step", float(pred), float(radius))
            if r is None: break
            absorb(r)
        settle(); best = st["best"]
        C._detach(backend)
    print("BEST", json.dumps({**rows[best], "guarded_score": round(score(best), 4), "wobble45": wobble45(Y[best], m, dg) if a.diag else None}))


if __name__ == "__main__": main()
