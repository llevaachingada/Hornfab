"""Which shape features control which acoustic result? Solved 1-inch-equivalent horns (real mm, real Hz). CPU only.
For every solved horn: wall profiles side / 45 deg / top on the inner grid + H and V -6 dB widths + throat loading -> data/shape_study/pool.npz"""
import sys, json, glob, os; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np; from concurrent.futures import ProcessPoolExecutor
R = Path(__file__).resolve().parents[1]; ROOT = R.parents[2]; F = 12.7/18
FQ = np.array([900, 1000, 1200, 1500, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 11300, 12700, 14250, 16000.])
def one(a):
    run, h, pool = a
    try:
        import handoff_cma as HC; from pull_up import quarter; Q, _ = quarter(run, h); d = np.load(ROOT/"runs"/run/"designs"/h/"response.npz", allow_pickle=True); r0 = float(np.hypot(*Q[0, 0, :2])); s = 12.7/r0; Q = np.asarray(Q)*s; f = np.asarray(d["freqs_hz"], float)/s
        ks = list(d.keys()); g = lambda *n: next(np.asarray(d[k]) for k in n if k in ks); wh = HC.width(f, g("h_angles_deg").astype(float), g("spl_h_db")); wv = HC.width(f, g("v_angles_deg").astype(float), g("spl_v_db")); it = lambda y: np.interp(np.log(FQ), np.log(f), y, right=np.nan)
        z = np.real(g("z_throat")) if "z_throat" in ks else np.full(len(f), np.nan); P = []
        for r in Q[:, :]: P.append(np.c_[r[:, 2]-r[0, 2], np.hypot(r[:, 0], r[:, 1])])
        P = np.array(P); n = P.shape[1]; i = np.linspace(0, len(P)-1, 25).round().astype(int); u = np.linspace(0, n-1, 97); P = np.array([[np.interp(u, np.arange(n), P[j, :, c]) for c in (0, 1)] for j in i]).transpose(0, 2, 1)
        a0 = np.arctan2(Q[:, -20, 1], Q[:, -20, 0])[i]; return dict(id=f"{run}/{h}", pool=pool, r0=r0, P=P, ang=a0, H=it(wh), V=it(wv), Z=it(z), W=2*Q[..., 0].max(), Ht=2*Q[..., 1].max(), D=np.ptp(Q[..., 2]))
    except Exception as e: return dict(id=f"{run}/{h}", fail=repr(e)[:160])
if __name__ == "__main__":
    rng = np.random.default_rng(3); J = []; S = json.loads((ROOT/"runs/pinched_cma_2026-12-16/state.json").read_text()); V = json.loads((ROOT/"runs/variants25_2026-12-16/state.json").read_text())
    def add(run, pool, n=999):
        d = sorted(p.parent.name for p in (ROOT/"runs"/run/"designs").glob("*/response.npz")); J.extend((run, h, pool) for h in (d if len(d) <= n else rng.choice(d, n, replace=False)))
    for a in ("P50_pinched_cma", "P60_pinched_cma"): add(Path(S[a]["run"]).name, a[:3], 110)
    for k, v in V.items():
        if isinstance(v, dict) and v.get("run"): add(Path(v["run"]).name, "pinch")
    for p in sorted((ROOT/"runs").glob("2026120[1-9]T*"))+sorted((ROOT/"runs").glob("202612[01]*T*")):      # HF16K tracks and others whose config goes past 12 kHz
        try: t = (p/"config.yaml").read_text(encoding="utf8")
        except OSError: continue
        if ("hf16k" in t or "directional_parent" in t or "directional_sculpt" in t) and "T14" not in p.name[:15] and p.name not in {j[0] for j in J}: add(p.name, "hf16k", 12)
    print(len(J), "horns"); env = os.environ; env.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    with ProcessPoolExecutor(6) as ex: O = list(ex.map(one, J, chunksize=4))
    ok = [o for o in O if "fail" not in o]; print("ok", len(ok), "failed", len(O)-len(ok), {o["fail"][:90] for o in O if "fail" in o}); np.savez_compressed(R/"data/shape_study/pool.npz", **{k: np.array([o[k] for o in ok]) for k in ok[0]})
    import collections; print(collections.Counter(o["pool"] for o in ok), collections.Counter(round(o["r0"], 1) for o in ok))
