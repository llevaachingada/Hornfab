"""External check on the clean 25.4/36 mm factorial, then named one-change variants and a random scan. Emulator = screening only."""
import pickle, json, sys; from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent)); from proxy import *; import emulator as E
from sklearn.ensemble import ExtraTreesRegressor
W = ROOT/"runs/analysis/crowex_1in_2026-12-14"; X, Y, G, K = pickle.load(open(W/"emu.pkl","rb"))
new = np.array([g.startswith("20261214T17") for g in G]); ok = np.all(np.isfinite(Y),1)&~new
M = ExtraTreesRegressor(300, min_samples_leaf=2, max_features=.5, n_jobs=6, random_state=0).fit(X[ok], Y[ok])
mu, sd = X[ok].mean(0), X[ok].std(0)+1e-9; from sklearn.neighbors import NearestNeighbors
KC = np.r_[0:18]; NN = NearestNeighbors(n_neighbors=3).fit(((X[ok]-mu)/sd)[:, KC]); ref = np.quantile(NN.kneighbors(((X[ok]-mu)/sd)[:, KC])[0][:,2], .95)
nF = len(E.FQ); lf = np.log(E.FQ)
def summ(p):
    h, v = p[:nF], p[nF:2*nF]; i = np.arange(nF); vi = i[1:]
    tr = lambda a, j: np.trapezoid(a[j], lf[j])/(lf[j][-1]-lf[j][0])
    hm, vm = tr(h, i), tr(v, vi); return hm, tr((h-hm)**2, i)**.5, vm, tr((v-vm)**2, vi)**.5, h[-1], v[-1], *p[2*nF:]
def pred(kns, r0=12.7, a0=2.):
    x = np.array([E.feat(k, r0, a0) for k in kns]); d = NN.kneighbors(((x-mu)/sd)[:, KC])[0][:,2]/ref
    return np.array([summ(p) for p in M.predict(x)]), x[:, :3]*r0, d
C_ = "Hm Hrms Vm Vrms H11k V11k z900 z1000 z1200 W H D novelty".split()
def table(names, kns, r0=12.7, a0=2.):
    p, s, d = pred(kns, r0, a0); t = pd.DataFrame(np.c_[p, s, d], columns=C_, index=names); return t
if __name__ == "__main__":
    pd.set_option("display.width", 220)
    B = json.loads([r for r in pickle.load(open(W/"archive.pkl","rb")) if r["run"].startswith("20261214T173425")][0]["knobs"])
    from importlib import import_module; sys.path.insert(0, str(ROOT/"docs/evidence/acoustic_audit_senior_review_2026-12-14/scripts")); from score_12k7 import load
    print("EXTERNAL CHECK (BEM then emulator)")
    for i in np.where(new)[0]:
        r0, a0, run, des = K[i]; t = table(["emu"], [B], r0, a0).iloc[0]
        y = Y[i] if np.all(np.isfinite(Y[i])) else E.targ(load(ROOT/"runs"/run/"designs"/des/"response.npz"), r0)+list(Y[i][-3:])
        print(r0, a0, "BEM", np.round(summ(np.array(y)), 2).tolist()); print("          EMU", t.iloc[:9].round(2).tolist(), "nov", round(t.novelty, 2))
    V = {"C1 control k1": {}, "kH1.417 kV1.417": {"g_k": 1.417}, "kV2": {"g_k_v": 2.}, "kV3": {"g_k_v": 3.}, "kV4": {"g_k_v": 4.}, "kH1.417 kV3": {"g_k": 1.417, "g_k_v": 3.}, "kH2 kV3": {"g_k": 2., "g_k_v": 3.},
         "L185": {"g_L_mm": 185.}, "L240": {"g_L_mm": 240.}, "L270": {"g_L_mm": 270.}, "n2.2": {"g_n": 2.2}, "s.2": {"g_s": .2}, "aV24": {"g_a_v_deg": 24.}, "aV24 kV2": {"g_a_v_deg": 24., "g_k_v": 2.}, "aV25 kV3": {"g_a_v_deg": 25., "g_k_v": 3.}}
    print(table(list(V), [{**B, **v} for v in V.values()]).round(2).to_string())
    rng = np.random.default_rng(3); R = dict(g_L_mm=(150,300), g_a_h_deg=(30,46), g_a_v_deg=(18,32), g_k=(.9,2.6), g_k_v=(.9,5), g_n=(2.2,4.5), g_s=(.1,.7), g_sf_amt=(0,.35), g_sf_ab=(.6,1), g_r_lip_mm=(10,28), g_wrap_deg=(80,180)); S, n = [], 0
    while len(S) < 6000 and n < 60000:
        n += 1; k = {**B, **{a: float(rng.uniform(*b)) for a, b in R.items()}}
        try: ph, ms = marches(k, 12.7, 2., 5); w, h, d, _ = extents(ph, ms)
        except Exception: continue
        if 380 <= w <= 505 and 240 <= h <= 395 and d <= 300: S.append(k)
    t = table(range(len(S)), S); t["kn"] = [json.dumps(k) for k in S]; t.to_pickle(W/"scan.pkl"); print("sampled", len(S), "of", n)
