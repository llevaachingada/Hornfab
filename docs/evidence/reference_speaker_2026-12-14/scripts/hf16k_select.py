"""HF16K steps 3-5: bounded preselection, geometry descriptors, diverse selection, ledger. CPU, read-only; no shared index written.
Preselection (per family/kind): composite rank = rank(worst RMS) + 0.5 rank(-Re z 900-5600) + 0.3 rank(width); per-run cap 8 (lineage proxy); up to 60 per kind.
Descriptors (record route, canonical forward branch, no extrapolation): H/V half-width at z = 5, 10, 20, 40, 70 mm; H/V wall half-angle at 10, 20, 40 mm;
mouth W, H, depth. Robust z-scores (median/IQR) within the single source stratum present (36 mm / 2 deg exits).
Exact duplicates: identical rounded descriptor vector AND identical W1 means -> one physical horn, kept as alias rows.
Selection: soft quota per kind q = clip(round(sqrt(n_pre)/2), 1, 5); greedy farthest-first within kind among rows whose composite rank is in the kind's
better half, seeded by the best composite; the 9 calibration designs are pre-seeded. Designs with existing >= 16 kHz evidence are controls, not selected.
Every considered row gets a reason. Output: data/hf16k/ledger_all.csv, data/hf16k/selection_v1.csv, txt summary."""
import sys, json, numpy as np, pandas as pd; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; D16 = Path(__file__).resolve().parents[1]/"data/hf16k"; sys.path.insert(0, str(Path(__file__).resolve().parent)); import hf16k_metrics as M
P = pd.read_csv(D16/"pool.csv", low_memory=False); P = P[P.kind.notna() & (P.kind != "FREEFORM")]
P["comp"] = P.groupby("kind").worst.rank() + .5*P.groupby("kind").re900_5600.rank(ascending=False) + .3*P.groupby("kind").w.rank(na_option="bottom")
pre = []
for k, g in P.groupby("kind"):
    g = g.sort_values("comp"); g = g.groupby("run", group_keys=False).head(8); pre.append(g.head(60))
pre = pd.concat(pre); print(flush=True); print("preselected", len(pre), "from", len(P), "pool rows;", pre.kind.nunique(), "kinds")
KEYS = [f"{p}_r{z}" for p in "hv" for z in (5, 10, 20, 40, 70)] + [f"{p}_a{z}" for p in "hv" for z in (10, 20, 40)] + ["mouth_w", "mouth_h", "depth"]
GC = D16/"selection_geometry_cache.csv"
if GC.exists() and set(pd.read_csv(GC).hash) >= set(pre.hash): G = pd.read_csv(GC)
else:
    rows = []
    for _, r in pre.iterrows():
        g = M.geometry(r.hash, r.path); rows.append(dict(hash=r.hash, **{k: g.get(k) for k in KEYS + ["geom_status"]}))
    G = pd.DataFrame(rows); G.to_csv(GC, index=False); L = pre.merge(G, on="hash", how="left")
X = L[KEYS].astype(float); Z = (X - X.median())/(X.quantile(.75) - X.quantile(.25)).replace(0, 1)
L["desc_key"] = [ "|".join(f"{v:.1f}" for v in row) for row in X.values ]; L["desc_key"] = L.desc_key + "|" + [f"{a:.2f}|{b:.2f}" for a, b in zip(L.h_mean, L.v_mean)]
L["dup_of"] = None
for key, g in L[L.geom_status == "ok"].groupby("desc_key"):
    if len(g) > 1: L.loc[g.index[1:], "dup_of"] = g.hash.iloc[0]
CAL = ["2c313fc0707c", "7f8f6b53cf36", "e3225da2241d", "16d1b116ee4c", "633fd6ee2f61", "1a98dfdd578f", "560560538705", "429fb51658f1", "20247d07ab7e"]
L["reason"] = ""; L.loc[L.hf_16k.astype(bool), "reason"] = "control: existing >=16 kHz evidence"; L.loc[L.dup_of.notna(), "reason"] = "alias: exact duplicate of " + L.dup_of.astype(str)
L.loc[L.geom_status != "ok", "reason"] = L.reason.where(L.reason != "", "geometry record unavailable (" + L.geom_status.astype(str).str[:40] + "); eligible on acoustics only")
sel = set(h for h in CAL)
Zf = Z.fillna(0).values; idx = {h: i for i, h in enumerate(L.hash)}
for k, g in L.groupby("kind"):
    q = int(np.clip(round(np.sqrt(len(g))/2), 1, 5)); elig = g[(g.reason.isin(["", None]) | g.reason.str.startswith("geometry")) & (g.comp <= g.comp.median())]
    chosen = [h for h in g.hash if h in sel]
    if not chosen and len(elig): chosen = [elig.sort_values("comp").hash.iloc[0]]
    while len(chosen) < q and len(elig) > len(chosen):
        cand = [h for h in elig.hash if h not in chosen]
        dmin = [min(np.linalg.norm(Zf[idx[h]] - Zf[idx[c]]) for c in chosen) for h in cand]
        chosen.append(cand[int(np.argmax(dmin))])
    sel.update(chosen)
L["selected"] = L.hash.isin(sel); L.loc[L.selected & (L.reason == ""), "reason"] = "selected: diverse within kind (farthest-first, better-half quality)"
L.loc[L.hash.isin(CAL), "reason"] = "selected: calibration cohort (published 23:30)"
L.loc[(~L.selected) & (L.reason == ""), "reason"] = "not selected: nearer to a chosen design of the same kind or lower quality half"
def nn(h):
    others = [o for o in sel if o != h and o in idx]; d = [np.linalg.norm(Zf[idx[h]] - Zf[idx[o]]) for o in others]
    return (others[int(np.argmin(d))], float(min(d))) if d else (None, np.nan)
L[["nearest_selected", "nn_dist"]] = [nn(h) if h in idx else (None, np.nan) for h in L.hash]
L.to_csv(D16/"ledger_all.csv", index=False); S = L[L.selected].copy(); S.to_csv(D16/"selection_v1.csv", index=False)
print("selected", len(S), "kinds", S.kind.nunique(), "runs", S.run.nunique(), "max share of one run", round(S.run.value_counts().iloc[0]/len(S), 2))
print("aliases found", int(L.dup_of.notna().sum()), "; controls (>=16k)", int(L.hf_16k.astype(bool).sum()))
print(S.sort_values(["kind", "comp"])[["kind", "hash", "run", "worst", "h_mean", "v_mean", "re900_5600", "w", "v_a20", "h_a40", "nn_dist"]].round(2).to_string(index=False))
