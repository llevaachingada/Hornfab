"""Robust crossover search (robust_v2 rules, support gate v2 at every tested point) on Queue 2's installed SCREEN cases.
Evidence class: 12-inch control box (420 x 620 x 420), 28-frequency installed search grid g28_5dd2b042, ideal source, frozen runtime rev6d cache
(read-only). Never pooled with the 51-frequency cohort. fc 800-1000 step 50. Top 12 by speaker L_spk."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
import robust_v2_gated as G; from modes import *; import pandas as pd; from concurrent.futures import ProcessPoolExecutor
CACHE = Path("C:/Users/hunte/Hrns/hornlab-runtime-rev6d/cache/speaker_cases/bdf59a55d7cc45ef"); OUT = Path(__file__).resolve().parents[1]/"data/queue2"
FC = (800, 850, 900, 950, 1000); GAINS = np.arange(-4, 4.01, 1.0); DD = np.arange(-.65, .651, .05)
def job(h):
    c = rebind(ss._prepare_case(CACHE/h)); i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"]); out = []
    for fc in FC:
        tau = ss.phase_delay_tau(f, np.asarray(i["p_horn"])[:, i0], np.asarray(i["p_woofer"])[:, i0], float(fc))["tau_ms"]
        rows = [G.row(c, float(fc), s, tau+d, g) for s in ss.CROSSOVER_TYPES for g in GAINS for d in DD]
        feas = sorted([r for r in rows if G.ok(r)], key=lambda r: r["drop"]); robust = []
        for r in feas:
            t = G.tol(c, r)
            if t[0]: robust.append((t[1], r))
        base = min(robust, key=lambda x: x[0])[1] if robust else (feas[0] if feas else None); best = None
        if base is not None:
            for dd in np.arange(-.05, .0501, .01):
                for dg in np.arange(-.5, .501, .25):
                    q = G.row(c, float(fc), base["slope"], base["delay"]+dd, base["gain"]+dg)
                    if G.ok(q):
                        t = G.tol(c, q)
                        if t[0] and (best is None or t[1] < best[0]): best = (t[1], q)
        s = best[1] if best else {}
        out.append(dict(hash=h, fc=fc, n_freq=len(f), n_nominal=len(feas), n_robust_coarse=len(robust), robust=best is not None, worst=None if not best else best[0],
                        slope=s.get("slope"), delay=s.get("delay"), gain=s.get("gain"), best_nominal_drop=feas[0]["drop"] if feas else None,
                        l_spk=None if not best else A._fast(c, float(fc), s["slope"], s["delay"], s["gain"])["l_spk"]))
    return out
if __name__ == "__main__":
    Q = pd.read_csv(OUT/"queue2_rows.csv").sort_values("L"); H = list(Q.hash.head(12))
    with ProcessPoolExecutor(6) as ex: d = pd.DataFrame([x for r in ex.map(job, H) for x in r])
    d.to_csv(OUT/"robust_q2.csv", index=False)
    print(d.groupby("fc").agg(nominal=("n_nominal", lambda x: int((x > 0).sum())), robust=("robust", "sum"), worst=("worst", "median"), L=("l_spk", "median")).to_string())
    print(d[d.robust].groupby("fc").slope.value_counts().unstack(fill_value=0).to_string())
    print(d[["hash", "fc", "robust", "slope", "delay", "gain", "worst", "best_nominal_drop", "l_spk"]].round(2).to_string(index=False))
