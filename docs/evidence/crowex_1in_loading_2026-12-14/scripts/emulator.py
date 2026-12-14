"""Exit-normalised emulator for osse_rollback: lengths / r0, frequency in 1-inch terms. Grouped (by run) cross-validation."""
import pickle, json, sys, math; from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); from proxy import *
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.model_selection import GroupKFold
FQ = [1200,1600,2000,2500,3200,4000,5000,6300,8000,10000,11300]; ZQ = [900,1000,1200]
D0 = dict(grid.ROWS_OSSE_ROLL_KNOB_DEFAULTS)
def feat(kn, r0, a0):
    g = {k[2:]: v for k, v in kn.items()}; v = {**D0, **g}
    k = v["k"]; kv = v.get("k_v", k); rh = v.get("throat_hv_ratio")
    if rh: k, kv = k*rh**-0.5, k*rh**0.5
    ph, ms = marches(kn, r0, a0); z, A = area_cap(ph, ms); s = r0/12.7; pz = zt2(z, A, np.array([800,900,1000,1200,1600])/s).real
    W, H, D, fr = extents(ph, ms); w = wall(ms[0], (15,20,25,30)) + wall(ms[6], (15,20,25)) + wall(ms[-1], (10,15,20))
    slope = []
    for m in (ms[0], ms[6], ms[-1]):
        x, y = forward(m); sl = np.degrees(np.arctan2(np.gradient(y), np.gradient(x))); slope += list(np.interp(np.array([1,2,4,7,11])*r0, x, sl))
        slope += list(np.interp(np.array([1.5,2.5,4,6,9,13]), y/r0, sl))
    e = np.array([W, H, D, v["L_mm"], v["r_lip_mm"]])/r0
    return np.nan_to_num(np.r_[e, a0, v["a_h_deg"], v["a_v_deg"], k, kv, v["s"], v.get("s_v", v["s"]), v["n"], v["sf_amt"], v["sf_ab"], v["sf_n2"], v["wrap_deg"], v.get("v_exp_mm",0)/r0, np.array(w)/r0, slope, pz], nan=99.)
def targ(rr, r0):
    """First-connected -6 dB widths (Home kernel) at 1-inch-equivalent frequencies."""
    from dataclasses import replace; from hornlab_search.metrics import home_measurement as hm
    f = rr.freqs_hz; b = hm.HOME_POLICY_V1; lo = max(640., float(f[0])*1.001); hi = min(12699. if r0 < 13 else 8000., float(f[-1])*.99999)
    p = replace(b, h=replace(b.h, band_lo_hz=lo, band_hi_hz=hi), v=replace(b.v, band_lo_hz=lo, band_hi_hz=hi))
    m = hm.measure_home(h_freqs_hz=f, h_angles_deg=rr.h_angles_deg, h_spl_db=rr.spl_h_db, v_freqs_hz=f, v_angles_deg=rr.v_angles_deg, v_spl_db=rr.spl_v_db, policy=p); out = []
    for P in (m.h, m.v):
        g = np.array(P.bin_freqs_hz or [], float)*r0/12.7; w = np.array(P.bin_widths_deg or [], float)
        out += [float(np.interp(np.log(q), np.log(g), w)) if len(g) and g[0] <= q*1.1 and g[-1] >= q*.97 else np.nan for q in FQ]
    return out
if __name__ == "__main__":
    rec = pickle.load(open(ROOT/"runs/analysis/crowex_1in_2026-12-14/archive.pkl","rb")); X, Y, G, K = [], [], [], []
    sys.path.insert(0, str(ROOT/"docs/evidence/acoustic_audit_senior_review_2026-12-14/scripts")); from score_12k7 import load
    for r in rec:
        s = r["r0"]/12.7
        rr = load(ROOT/"runs"/r["run"]/"designs"/r["design"]/"response.npz"); f = rr.freqs_hz*s
        zz = [float(np.interp(np.log(q), np.log(f), rr.z_throat.real)) if f[0] <= q else np.nan for q in ZQ]
        X.append(feat(json.loads(r["knobs"]), r["r0"], r["a0"])); Y.append(targ(rr, r["r0"])+zz); G.append(r["run"]); K.append((r["r0"], r["a0"], r["run"], r["design"]))
    X, Y, G = np.array(X), np.array(Y), np.array(G); pickle.dump((X, Y, G, K), open(ROOT/"runs/analysis/crowex_1in_2026-12-14/emu.pkl","wb"))
    print(X.shape, "L/r0 quantiles by exit", {r: np.quantile(X[[k[0]==r for k in K], 3], [0,.1,.5,.9,1]).round(1).tolist() for r in (12.7, 18., 25.4)})
    ok = np.all(np.isfinite(Y), 1); print("complete rows", ok.sum(), "by exit", {r: int(sum(ok[i] and K[i][0]==r for i in range(len(K)))) for r in (12.7,18.,25.4)})
    X, Y, G = X[ok], Y[ok], G[ok]; P = np.zeros_like(Y)
    for tr, te in GroupKFold(5).split(X, Y, G): P[te] = ExtraTreesRegressor(300, min_samples_leaf=2, max_features=.5, n_jobs=6, random_state=0).fit(X[tr], Y[tr]).predict(X[te])
    n = [f"H{q}" for q in FQ]+[f"V{q}" for q in FQ]+[f"z{q}" for q in ZQ]
    for i, a in enumerate(n): print(a, "MAE %.2f  R2 %.2f  p90 %.2f"%(np.mean(abs(P[:,i]-Y[:,i])), 1-np.var(P[:,i]-Y[:,i])/np.var(Y[:,i]), np.quantile(abs(P[:,i]-Y[:,i]), .9)))
