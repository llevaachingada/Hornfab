"""Single process, stored curves only: strict-CD horns outside the ledger, favourites' relatives, per-brief bests."""
import importlib, json
from types import SimpleNamespace as NS
from common import *
from hornlab_search.objective import replay as R, scalar_v9 as V9
s = snap(); c = descriptors(s); z = np.load(HERE / "rescore_ledger.npz"); ids = z["ids"]; A = z["A"]; T = {t["tier_root"]: t for t in s.tiers}
el = np.array([not o.get("dup_of") and not o.get("exclusion") for o in s.obs]); led = np.isfinite(s._cols["canonical_j"]); sup = np.isfinite(c["h_mean"])
dist = np.array([(o.get("features") or {}).get("distance_m") or np.nan for o in s.obs])
print("eligible", el.sum(), "| support 700-8k", (el & sup).sum(), "| of those outside ledger", (el & sup & ~led).sum(), "| no 700-8k support", (el & ~sup).sum())
for nm, (a, b, v, d) in {"strict(H70-90,V.9,sd1)": (70, 90, .9, 1.), "loose(H65-95,V.8,sd1.2)": (65, 95, .8, 1.2), "tight(H72-88,V.9,sd1)": (72, 88, .9, 1.)}.items():
    m = el & sup & (c["h_min"] >= a) & (c["h_max"] <= b) & (c["v_in"] >= v) & (c["di_std"] <= d); hs = np.array([o["design_hash"] for o in s.obs])
    print(nm, "rows", m.sum(), "designs", len(set(hs[m])), "in ledger", (m & led).sum(), "outside", (m & ~led).sum(), "at 2 m", (m & (dist == 2)).sum(), "loaded>=0.5", (m & (c["rez_min_700_1000"] >= .5)).sum(), "| ids", "rows with obj ver", {k: int(sum(str((T.get(s.obs[i]['run']) or {}).get('objective_version')) == k for i in np.nonzero(m)[0])) for k in ("4", "7", "10", "11", "None")})
    if a == 70: strict = m
pb = R.load_brief_context(HERE / "proposed_home700_pm5.yaml"); p9 = pb.objective_params.v10.v9; cov = np.full(len(s.obs), np.nan)
for i in np.nonzero(el & sup)[0]:
    g, p = s.row_grid[i]; g = s.grids[g]; f = np.asarray(g["freqs"], float); m = NS(freqs_hz=f, bw_h_deg=g["bw_h"][p], bw_v_deg=g["bw_v"][p]); band = (f >= 350) & (f <= 8000)
    cov[i] = V9._cov_profile_term(m, pb.target, f, band, p9) / 3.0 + V9._constancy_term(m, pb.target, f, band, p9) / .25
o = np.nonzero(np.isfinite(cov))[0]; o = o[np.argsort(cov[o])]
print("coverage part of H700pm5: of the best 100/500 rows in the library, outside the ledger:", (~led[o[:100]]).sum(), (~led[o[:500]]).sum())
def size(i, box=(600, 480, 480)): u = (np.array(s.obs[i]["dims_mm"] or [np.nan] * 3) / np.array(box)).max(); return (max(0, u - 1) / .05) ** 2
JC = A[:, 0, 0]; JH = A[:, 1, 0] + np.array([size(i) for i in ids]); oC, oH = np.argsort(JC), np.argsort(JH); pos = {int(i): k for k, i in enumerate(ids)}
gen = lambda i: (T.get(s.obs[i]["run"]) or {}).get("config_name") or "?"
print("H top 20 configs", {g: sum(gen(i) == g for i in ids[oH[:20]]) for g in {gen(i) for i in ids[oH[:20]]}})
print("C top 20 configs", {g: sum(gen(i) == g for i in ids[oC[:20]]) for g in {gen(i) for i in ids[oC[:20]]}})
cell = lambda i: (s.obs[i]["family"], round(c["h_mean"][i] / 6), round(c["v_mean"][i] / 6), *(round(x / 75) for x in np.array(s.obs[i]["dims_mm"])[[0, 2]]))
for lab, order in (("C", oC), ("H", oH)):
    seen = {}; [seen.setdefault(cell(i), len(seen) + 1) for i in ids[order]]
    print(lab, "distinct groups", len(seen), "favourite's group rank", {f: seen.get(cell(s.by_key[fav_key(s, r, h)])) for f, h, t, r in favorites()})
best = {}
for i in ids:
    l = (s.obs[i].get("ledger") or {}).get("native") or {}
    if l.get("stored_j") is not None and l.get("brief") and (l["brief"] not in best or l["stored_j"] < best[l["brief"]][0]): best[l["brief"]] = (l["stored_j"], int(i))
rC, rH = np.argsort(oC), np.argsort(oH); print("per-brief native best: brief | J | rank C | rank H | H,V mean")
for b, (j, i) in sorted(best.items(), key=lambda x: x[0]): print(f"  {b[:62]:62s} {j:.2f} {rC[pos[i]]+1:5d} {rH[pos[i]]+1:5d}  {c['h_mean'][i]:.0f}/{c['v_mean'][i]:.0f} sl {c['di_slope'][i]:.1f}")
