"""What in the shape goes with midrange narrowing, top-octave narrowing, vertical hold and throat loading? 799 solved wide horns at 1-inch scale. Association in an archive, not a controlled test."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np, pandas as pd; from shape_study import R, FQ; from shape_rule import wall
D = np.load(R/"data/shape_study/land_pool.npz"); P, H, V, Z = D["P"], D["H"], D["V"], D["Z"]; q = list(FQ); ix = lambda *f: [q.index(x) for x in f]; n = len(P); X = []
def at_r(r, t, x): k = np.flatnonzero(r >= x); return t[k[0]] if len(k) else np.nan
for p in P:
    a = wall(p[0]); b = wall(p[-1]); d = wall(p[12]); o = {}
    for nm, (z, r, t) in (("side", a), ("top", b)):
        k = np.flatnonzero(t >= 60); m = r[k[0]] if len(k) else r[-1]; o[nm+"_mouth"] = 2*m; o[nm+"_mouth_z"] = z[k[0]] if len(k) else z[-1]; o[nm+"_ang15"] = at_r(r, t, 15.); o[nm+"_ang20"] = at_r(r, t, 20.); o[nm+"_ang30"] = at_r(r, t, 30.); o[nm+"_body"] = np.median(t[(r > .35*m) & (r < .7*m)]) if ((r > .35*m) & (r < .7*m)).any() else np.nan; o[nm+"_late"] = np.interp(.85*m, r, t)-o[nm+"_body"]; o[nm+"_z20"] = np.interp(20., r, z); o[nm+"_lip"] = p[0 if nm == "side" else -1][:, 0].max()
    o["lead"] = o["top_lip"]-o["side_lip"]; o["corner_lead"] = d[0][-1]-max(o["top_lip"], o["side_lip"]); o["W"] = 2*p[0][:, 1].max(); o["Ht"] = 2*p[-1][:, 1].max(); o["area30"] = np.interp(30., a[0], a[1])*np.interp(30., b[0], b[1]); o["area60"] = np.interp(60., a[0], a[1])*np.interp(60., b[0], b[1]); X.append(o)
X = pd.DataFrame(X); m = lambda A, *f: np.nanmean(A[:, ix(*f)], 1)
Y = pd.DataFrame(dict(H_body=m(H, 3150, 4000, 5000, 6300), H_mid_dip=np.nanmin(H[:, ix(1500, 2000, 2500)], 1)-m(H, 3150, 4000, 5000, 6300), H_top_drop=m(H, 10000, 11300)-m(H, 3150, 4000, 5000, 6300), V_body=m(V, 3150, 4000, 5000, 6300), V_top_drop=m(V, 10000, 11300)-m(V, 3150, 4000, 5000, 6300), V_2k=H[:, q.index(2000)]*0+V[:, q.index(2000)], V_wobble=np.nanstd(V[:, ix(2500, 3150, 4000, 5000, 6300, 8000, 10000, 11300)], 1), H_wobble=np.nanstd(H[:, ix(1500, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 11300)], 1), H_1200=H[:, q.index(1200)], load_900=Z[:, q.index(900)], load_1200=m(Z, 1000, 1200, 1500)))
if __name__ == "__main__":
    X.to_csv(R/"data/shape_study/land_X.csv"); Y.assign(id=D["id"], pool=D["pool"]).to_csv(R/"data/shape_study/land_Y.csv")
    from sklearn.ensemble import RandomForestRegressor as RF; from sklearn.model_selection import GroupKFold, cross_val_predict; from sklearn.inspection import permutation_importance
    ok = X.notna().all(axis=1) & Y.notna().all(axis=1) & Y.H_body.between(60, 110) & Y.V_body.between(30, 85); A = X[ok]; print("horns used", ok.sum()); g = D["pool"][ok]
    for y in Y:
        t = Y[y][ok]; f = RF(300, min_samples_leaf=4, n_jobs=5, random_state=0); r = cross_val_predict(f, A, t, groups=g, cv=GroupKFold(6)); r2 = 1-((t-r)**2).sum()/((t-t.mean())**2).sum(); f.fit(A, t); pi = permutation_importance(f, A, t, n_repeats=4, random_state=0).importances_mean; o = np.argsort(-pi)[:6]; s = []
        for j in o: c = A.columns[j]; lo, hi = A[c].quantile([.15, .85]); B1, B2 = A.copy(), A.copy(); B1[c], B2[c] = lo, hi; s.append(f"{c} {lo:.0f}->{hi:.0f}: {f.predict(B2).mean()-f.predict(B1).mean():+.2f}" if "load" in y else f"{c} {lo:.0f}->{hi:.0f}: {f.predict(B2).mean()-f.predict(B1).mean():+.1f}")
        print(f"{y:11s} typical {t.median():.2f}  predicts unseen families R2 {r2:.2f} | "+" | ".join(s))
