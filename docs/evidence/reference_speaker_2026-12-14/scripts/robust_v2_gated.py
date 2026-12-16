"""(v2 of this script mirrors robust_v2 stage 3: refinement also runs around the best nominal row.)
Reconcile robust_v2 against the corrected support gate (installed_support_gate_v2 via alignment_study.sys18_with_gate).
robust_v2 accepted a row on the raw SYS-18 status. The gate can only demote a PASS (to INSUFFICIENT_SUPPORT), never add one,
so only the (case, fc) pairs robust_v2 called robust are re-tested: stages 2+3 are repeated from the stored stage-1 grid with
the acceptance predicate seated >= -3, ripple <= 3 AND gated verdict == PASS at all 25 tolerance corners. Selected delay is kept."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from modes import *; import guarded as Gd
from concurrent.futures import ProcessPoolExecutor; import pandas as pd
DATA = Path(__file__).resolve().parents[1]/"data"
def row(c, fc, s, d, g):
    r = A.evaluate(c, fc, s, d, g, details=False); i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"])
    lh = ss._level_at_fc(i["p_horn"], f, fc, i0)[0]*10**(g/20); lw = ss._level_at_fc(i["p_woofer"], f, fc, i0)[0]
    h, w = A._branches(c, ss._point(A._choice(fc, s, d)), lh, lw); y = A.sys18_with_gate(c, h+w, fc, 20.); v = y["verdict"]["verdict"]
    return dict(fc=fc, slope=s, delay=float(d), gain=float(g), seated=r["cancellation_floor_db"]["seated"], ripple=r["on_axis_ripple_db"],
                raw=y["raw"]["status"], gated=v, support=y["support"].get("overall"), drop=y["raw"]["worst_drop_db"])
ok = lambda r: r["seated"] >= -3 and r["ripple"] <= 3 and r["gated"] == "PASS"
def tol(c, r):
    w = 0.
    for dd in np.linspace(-.05, .05, 5):
        for dg in np.linspace(-.5, .5, 5):
            q = row(c, r["fc"], r["slope"], r["delay"]+dd, r["gain"]+dg)
            if not ok(q): return False, q
            w = max(w, q["drop"])
    return True, w
def job(pair):
    n, fcs = pair; c = rebind(ss._prepare_case(Gd.CASES/n)); G = pd.read_csv(DATA/f"robust_v2_grid/{n}.csv.gz"); out = []
    for fc in fcs:
        g = G[(G.fc == fc) & (G.seated >= -3) & (G.ripple <= 3) & (G.status == "PASS")].sort_values("drop")
        robust, demoted, feas = [], 0, []
        for _, r0 in g.iterrows():
            r = row(c, float(fc), r0.slope, r0.delay, r0.gain)
            if not ok(r): demoted += 1; continue
            feas.append(r); t = tol(c, r)
            if t[0]: robust.append((t[1], r))
        best = None
        base = min(robust, key=lambda x: x[0])[1] if robust else (feas[0] if feas else None)  # as robust_v2: refine around best nominal if no coarse robust row
        if base is not None:
            for dd in np.arange(-.05, .0501, .01):
                for dg in np.arange(-.5, .501, .25):
                    q = row(c, float(fc), base["slope"], base["delay"]+dd, base["gain"]+dg)
                    if ok(q):
                        t = tol(c, q)
                        if t[0] and (best is None or t[1] < best[0]): best = (t[1], q)
        s = best[1] if best else {}
        out.append(dict(case=n, fc=fc, n_nominal_raw=len(g), n_nominal_demoted=demoted, n_robust_gated=len(robust), robust_gated=best is not None,
                        worst=None if not best else best[0], slope=s.get("slope"), delay=s.get("delay"), gain=s.get("gain"), support=s.get("support"),
                        l_spk=None if not best else A._fast(c, float(fc), s["slope"], s["delay"], s["gain"])["l_spk"]))
    return out
if __name__ == "__main__":
    d = pd.read_csv(DATA/"robust_v2.csv"); d = d[d.robust]; pairs = list(d.groupby("case").fc.apply(list).items())
    with ProcessPoolExecutor(6) as ex: o = pd.DataFrame([x for r in ex.map(job, pairs) for x in r])
    o.to_csv(DATA/"robust_v2_gated.csv", index=False)
    print(o.groupby("fc").agg(raw_robust=("case", "size"), gated_robust=("robust_gated", "sum"), demoted_rows=("n_nominal_demoted", "sum"), nominal_rows=("n_nominal_raw", "sum")).to_string())
    print(o[["case", "fc", "robust_gated", "slope", "delay", "gain", "worst", "l_spk", "support"]].to_string(index=False))
