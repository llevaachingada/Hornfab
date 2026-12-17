"""Which knobs of the proven horn family (sculpted_rosse_dir_v2p) matter? Regression on its own solved searches at 1-inch scale (exact scaling: the 36 mm horns read at 12.7 mm)."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np, pandas as pd, handoff_cma as HC; R = HC.ROOT/"runs"; S = 12.7/18
def rows():
    P = pd.read_csv(R/"analysis/senior_review_2026-12-14/full.csv", low_memory=False); P = P[(P.status == "valid") & P.path.str.startswith("runs") & (P.fmax >= 7900) & (P.fmin <= 700)]; P["p"] = P.path.str.replace("\\", "/"); runs = P.p.str.split("/").str[1].value_counts(); o = []
    for run, n in runs.items():
        c = R/run/"config.yaml"
        if n < 25 or not c.exists() or "type: sculpted_rosse_dir_v2p\n" not in c.read_text(encoding="utf8"): continue
        for h in P[P.p.str.split("/").str[1] == run].p.str.split("/").str[3].unique():
            try: g = json.loads((R/run/"designs"/h/"design.json").read_text())["params"]["grid"]; z = np.load(R/run/"designs"/h/"response.npz"); f = z["freqs_hz"]/S; H, V = (HC.width(f, np.asarray(z[a], float), z[b]) for a, b in (("h_angles_deg", "spl_h_db"), ("v_angles_deg", "spl_v_db"))); Z = np.real(z["z_throat"]); i = lambda y, a, b: np.interp(np.log(np.geomspace(a, b, 25)), np.log(f), y)
            except Exception: continue
            o.append(dict(run=run, parent=g["rows"]["parent_id"], **g["knobs"], H_body=i(H, 2500, 8000).mean(), H_mid=i(H, 1500, 2500).mean(), H_top=i(H, 9500, 11300).mean(), H_wobble=i(H, 1500, 11300).std(), V_body=i(V, 2500, 8000).mean(), V_2k=i(V, 1800, 2200).mean(), V_top=i(V, 9500, 11300).mean(), V_wobble=i(V, 2500, 11300).std(), H_1200=i(H, 1100, 1300).mean(), load_900=i(Z, 850, 950).mean(), load_1200=i(Z, 1000, 1500).mean()))
    return pd.DataFrame(o)
if __name__ == "__main__":
    D = rows(); D.to_csv(Path(__file__).resolve().parents[1]/"data/shape_study/v2p_knobs.csv", index=False); K = [c for c in D if c.startswith("g_")]; Y = list(D.columns[D.columns.get_loc("H_body"):]); print(len(D), "horns", D.run.nunique(), "runs", dict(D.parent.value_counts())); D = D[(D.g_width_mm < 620) & D.H_body.between(60, 100)]
    from sklearn.ensemble import RandomForestRegressor as RF; from sklearn.inspection import permutation_importance as PI; from sklearn.model_selection import cross_val_score, GroupKFold; I = {}
    for y in Y:
        m = RF(250, min_samples_leaf=3, n_jobs=4, random_state=0); r2 = cross_val_score(m, D[K], D[y], groups=D.run, cv=GroupKFold(5)).mean(); m.fit(D[K], D[y]); p = PI(m, D[K], D[y], n_repeats=5, random_state=0).importances_mean; I[y] = p/p.sum(); q = {}
        for k in K: lo, hi = D[k].quantile([.15, .85]); A, B = D[K].copy(), D[K].copy(); A[k], B[k] = lo, hi; q[k] = m.predict(B).mean()-m.predict(A).mean()
        o = np.argsort(-p)[:5]; print(f"{y:9s} R2 {r2:.2f} typical {D[y].median():.2f} | "+" | ".join(f"{K[j][2:]} {q[K[j]]:+.2f}" for j in o))
    T = pd.DataFrame(I, index=[k[2:] for k in K]); print("\nshare of influence, best result it controls / average"); print(pd.DataFrame(dict(best=T.max(1).round(2), mean=T.mean(1).round(3), where=T.idxmax(1))).sort_values("best", ascending=False).to_string()); print(D[K].corr(method="spearman").abs().where(~np.eye(len(K), dtype=bool)).max().round(2).to_dict())
