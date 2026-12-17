"""Size vs acoustic quality, horn level (answers the owner size addendum and review B.2).
Source: runs/analysis/senior_review_2026-12-14/full.csv (W1 HOME_POLICY_V1 replay of every stored response: H 900-8000, V 1600-8000 Hz).
Unit = one physical horn = (run, design hash). Duplicates of the same hash in other runs are kept apart only if their mesh-relevant brief differs; here we keep the
best-fidelity row per (design hash, stored width) and report how many raw rows collapsed. Size = solved-mesh outer bounding box from status.json (rows without it are reported missing).
Acoustic-only metrics (no size term): angle-window miss, W1 worst RMS (max of H, V), min Re z 900-5600 Hz. Width bands are for reporting only."""
import sys; from pathlib import Path; import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[4]; out = Path(__file__).resolve().parents[1]/"data"
F = pd.read_csv(ROOT/"runs/analysis/senior_review_2026-12-14/full.csv", low_memory=False)
n_all = len(F); F = F[F.status == "valid"].copy(); n_valid = len(F); F["id"] = F.path.str.split("/").str[-1]; F["run"] = F.path.str.split("/").str[1]
F["has_size"] = F.w.notna() & F.h.notna() & F.d.notna()
F["miss"] = np.maximum.reduce([75-F.h_mean, F.h_mean-85, 45-F.v_mean, F.v_mean-55, 0*F.h_mean]); F["worst"] = F[["h_rms", "v_rms"]].max(axis=1)
F = F.sort_values(["tier", "n_f"], ascending=[False, False])        # verify before screen, denser grid first
G = F[F.has_size].drop_duplicates(["id", "w"]); print(f"responses {n_all}, W1-valid {n_valid}, with stored size {int(F.has_size.sum())}, unique horns with size {len(G)} (missing size: {F[~F.has_size].id.nunique()} hashes)")
G["band"] = pd.cut(G.w/25.4, [0, 14, 15, 16, 18, 99], labels=["<=14 in", "14-15 in", "15-16 in", "16-18 in", ">18 in"])
ok = G[(G.miss <= 0.0)]
print("\nhorns inside both angle windows (mean), by width band:")
t = ok.groupby("band", observed=False).agg(n=("id", "count"), best_worst_rms=("worst", "min"), q10_worst=("worst", lambda x: x.quantile(.1)), best_load=("re900_5600", "max"))
t["n_worst<=3"] = ok[ok.worst <= 3].groupby("band", observed=False).id.count(); t["n_worst<=3_and_load>=0.5"] = ok[(ok.worst <= 3) & (ok.re900_5600 >= .5)].groupby("band", observed=False).id.count(); print(t.round(2).to_string())
def pareto(df, cols):
    v = df[cols].values; keep = []
    for i in range(len(v)):
        if not any(np.all(v[j] <= v[i]) and np.any(v[j] < v[i]) for j in range(len(v)) if j != i): keep.append(i)
    return df.iloc[keep]
P = ok.assign(nl=-ok.re900_5600.fillna(0)); P = pareto(P, ["w", "worst", "nl"]).sort_values("w")
P[["band", "w", "h", "d", "worst", "h_mean", "h_rms", "v_mean", "v_rms", "re900_5600", "run", "id", "tier"]].to_csv(out/"size_pareto.csv", index=False)
print(f"\nPareto front (width, W1 worst RMS, -min Re z), {len(P)} horns; per band the 3 with lowest worst RMS:")
print(P.sort_values("worst").groupby("band", observed=True).head(3).sort_values(["band", "worst"])[["band", "w", "h", "d", "worst", "h_mean", "v_mean", "re900_5600", "run", "id"]].round(2).to_string())
print("\nmarginal benefit of size: best worst-RMS reachable within each width cap (inside windows)")
for cap in (330, 355.6, 381, 406, 432, 457, 508, 600):
    s = ok[ok.w <= cap]; s5 = s[s.re900_5600 >= .5]
    print(f"  width <= {cap:5.1f} mm: best worst RMS {s.worst.min():.2f} deg (n {len(s)}); with min Re z >= 0.5: {s5.worst.min() if len(s5) else float('nan'):.2f} (n {len(s5)})")

# ---- stratification check: same family, same frequency-grid size ----
S = pd.read_csv(ROOT/"runs/analysis/crowex_1in_2026-12-14/sim1in.csv", low_memory=False, usecols=["path", "family", "rows", "r0"])
S["fam"] = S.family.astype(str)+"/"+S.rows.fillna("").astype(str); ok2 = ok.merge(S.drop_duplicates("path")[["path", "fam", "r0"]], on="path", how="left")
print(f"\nfamily known for {ok2.fam.notna().sum()} of {len(ok2)} in-window horns (exit radius 18 mm unless noted)")
tab = ok2[ok2.fam.notna()].groupby(["fam", "band"], observed=True).agg(n=("id", "count"), best=("worst", "min"), med=("worst", "median")).round(2)
tab = tab[tab.n >= 3]; print(tab.to_string())
print("\nsame grid size only (n_f == 18, screen):")
g18 = ok2[(ok2.n_f == 18)]; print(g18.groupby("band", observed=True).agg(n=("id", "count"), best=("worst", "min"), q10=("worst", lambda x: x.quantile(.1))).round(2).to_string())
