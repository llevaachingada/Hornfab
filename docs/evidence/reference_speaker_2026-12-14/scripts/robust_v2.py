"""Robust crossover search v2 (answers the independent review B.3). No cancellation prefilter.
Stage 1, exhaustive coarse grid per case: fc 800-1200 Hz step 50; LR2/LR4/LR8; horn gain -4..+4 dB step 1; woofer delay tau(fc) + [-0.65, 0.65] ms step 0.05.
  Every row keeps raw metrics: seated floor, on-axis ripple, +/-20 deg cancellation floor, official SYS-18 (alignment_study.sys18, +/-20 deg) drop and status.
Stage 2, tolerance: every nominal-feasible row (seated >= -3, ripple <= 3, SYS-18 PASS) is re-tested on a 5 x 5 grid of delay +/-0.05 ms x gain +/-0.5 dB;
  ALL gates (seated, ripple, SYS-18) must hold at all 25 points. Worst-corner margin kept.
Stage 3, refinement: around the best robust row (else the best nominal row) per case and fc: delay step 0.01 ms, gain step 0.25 dB, +/-0.05 ms / +/-0.5 dB, same 25-point test.
L_spk only for the selected rows. The source is the ideal-drive installed BEM field; no driver response, no calibration."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from modes import *; import guarded as Gd
from concurrent.futures import ProcessPoolExecutor; import pandas as pd
FC = tuple(range(800, 1201, 50)); GAINS = np.arange(-4, 4.01, 1.0); D = np.arange(-.65, .651, .05)
def row(c, fc, s, d, g):
    r = A.evaluate(c, fc, s, d, g, details=False); i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"])
    lh = ss._level_at_fc(i["p_horn"], f, fc, i0)[0]*10**(g/20); lw = ss._level_at_fc(i["p_woofer"], f, fc, i0)[0]
    h, w = A._branches(c, ss._point(A._choice(fc, s, d)), lh, lw); y = A.sys18(c, h+w, fc, 20.)
    return dict(fc=fc, slope=s, delay=float(d), gain=float(g), seated=r["cancellation_floor_db"]["seated"], ripple=r["on_axis_ripple_db"], floor20=r["cancellation_floor_db"]["sys18_contract"], refl=r["cancellation_floor_db"]["reflection"], status=y["status"], drop=y["worst_drop_db"])
ok = lambda r: r["seated"] >= -3 and r["ripple"] <= 3 and r["status"] == "PASS"
def tol(c, r):
    w = 0.
    for dd in np.linspace(-.05, .05, 5):
        for dg in np.linspace(-.5, .5, 5):
            q = row(c, r["fc"], r["slope"], r["delay"]+dd, r["gain"]+dg)
            if not ok(q): return False, (99. if q["status"] != "PASS" else q["drop"]), q
            w = max(w, q["drop"])
    return True, w, None
def job(n):
    c = rebind(ss._prepare_case(Gd.CASES/n)); i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"]); out = []; grid = []
    for fc in FC:
        tau = ss.phase_delay_tau(f, np.asarray(i["p_horn"])[:, i0], np.asarray(i["p_woofer"])[:, i0], float(fc))["tau_ms"]
        rows = [row(c, float(fc), s, tau+d, g) for s in ss.CROSSOVER_TYPES for g in GAINS for d in D]; grid += [dict(case=n, **r) for r in rows]
        feas = sorted([r for r in rows if ok(r)], key=lambda r: r["drop"]); robust = []
        for r in feas:
            t = tol(c, r)
            if t[0]: robust.append((t[1], r))
        base = min(robust, key=lambda x: x[0])[1] if robust else (feas[0] if feas else None); best = None
        if base is not None:
            for dd in np.arange(-.05, .0501, .01):
                for dg in np.arange(-.5, .501, .25):
                    q = row(c, float(fc), base["slope"], base["delay"]+dd, base["gain"]+dg)
                    if ok(q):
                        t = tol(c, q)
                        if t[0] and (best is None or t[1] < best[0]): best = (t[1], q)
        sel = best[1] if best else None
        l = None if sel is None else A._fast(c, float(fc), sel["slope"], sel["delay"], sel["gain"])["l_spk"]
        out.append(dict(case=n, fc=fc, n_grid=len(rows), n_nominal=len(feas), n_robust_coarse=len(robust), robust=best is not None, worst_corner_drop=None if best is None else best[0],
                        slope=None if sel is None else sel["slope"], gain=None if sel is None else sel["gain"], l_spk=l, best_nominal_drop=None if not feas else feas[0]["drop"],
                        gain_at_edge=None if sel is None else abs(sel["gain"]) >= 3.75))
    pd.DataFrame(grid).to_csv(Path(__file__).resolve().parents[1]/f"data/robust_v2_grid/{n}.csv.gz", index=False)
    return out
if __name__ == "__main__":
    (Path(__file__).resolve().parents[1]/"data/robust_v2_grid").mkdir(exist_ok=True)
    L = sorted(p.parent.name for p in Gd.CASES.glob("*/fields.npz") if "pose" not in str(p) and "bc883f" not in str(p))
    with ProcessPoolExecutor(6) as ex: d = pd.DataFrame([x for r in ex.map(job, L) for x in r])
    d.to_csv(Path(__file__).resolve().parents[1]/"data/robust_v2.csv", index=False)
    print(d.groupby("fc").agg(nominal_cases=("n_nominal", lambda x: int((x > 0).sum())), robust_cases=("robust", "sum"), median_worst=("worst_corner_drop", "median"), L=("l_spk", "median"), gain_edge=("gain_at_edge", "sum")).to_string())
    print(d[d.robust].groupby("fc").slope.value_counts().unstack(fill_value=0).to_string())
    d["box"] = d.case.str.split("__").str[1]; print(d.groupby(["box", "fc"]).robust.agg(["sum", "count"]).unstack(0).to_string())
