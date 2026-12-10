"""Steadiness-first rule: grid noise of the wobble measure, where the wobble sits, what correlates with it, height vs knee.
Single process, stored snapshot curves only."""
import json
from common import *
from scipy.stats import spearmanr
s = snap(); n = len(s.obs); T = {t["tier_root"]: t for t in s.tiers}
el = np.array([not o.get("dup_of") and not o.get("exclusion") for o in s.obs]); dims = np.array([o.get("dims_mm") or [np.nan] * 3 for o in s.obs], float)
dist = np.array([(o.get("features") or {}).get("distance_m") or np.nan for o in s.obs]); tier = np.array([o["tier"] for o in s.obs]); hs = np.array([o["design_hash"] for o in s.obs])
K = {k: np.full(n, np.nan) for k in ("hl", "hw", "vl", "vw", "hs", "vs", "hmaxd", "vmaxd", "knee", "pinch", "v900", "v_oct", "rez", "step")}
def wob(B, w): m = B @ w; return m, np.sqrt(((B - m[:, None]) ** 2) @ w)
for g in s.grids.values():
    f, r = np.asarray(g["freqs"], float), g["rows"].astype(int)
    if f.min() > 900 or f.max() < 7500: continue
    for ax, lo in (("h", 880), ("v", 1568)):
        m = (f >= lo) & (f <= 8100)
        if m.sum() < 5: continue
        w = lw(f[m]); w /= w.sum(); B = g[f"bw_{ax}"][:, m].astype(float); L, S = wob(B, w); K[ax + "l"][r], K[ax + "w"][r] = L, S; K[ax + "maxd"][r] = np.abs(B - L[:, None]).max(1)
        x = np.log2(f[m]); x = x - x @ w; K[ax + "s"][r] = (B @ (w * x)) / (w @ x ** 2)
    V = g["bw_v"].astype(float); L = K["vl"][r]; a = np.nonzero((f >= 600) & (f <= 8100))[0]
    for q, i in enumerate(r):                       # knee: lowest bin from which V stays within 5 deg of the horn's own angle up to 2.5 kHz
        if not np.isfinite(L[q]): continue
        k = None
        for j in [j for j in a if f[j] <= 2600][::-1]:
            if abs(V[q, j] - L[q]) <= 5: k = f[j]
            else: break
        K["knee"][i] = k if k else np.nan
        lowb = [j for j in a if f[j] <= 2600]; K["pinch"][i] = max(0, L[q] - V[q, lowb].min()); d = np.diff(V[q, lowb]); K["step"][i] = max(0, d.max())   # widening again as f rises = not smooth
    K["v900"][r] = V[:, np.argmin(abs(np.log(f / 900)))]
    if "re_z" in g:
        m = (f >= 780) & (f <= 1120); K["rez"][r] = g["re_z"][:, m].astype(float).min(1) if m.any() else np.nan
fit = K["hw"] + K["vw"] + np.maximum(0, 75 - K["hl"]) + np.maximum(0, K["hl"] - 85) + np.maximum(0, 45 - K["vl"]) + np.maximum(0, K["vl"] - 55)
np.savez_compressed(HERE / "home_columns.npz", fit=fit, **K)
ok = el & np.isfinite(fit) & np.isfinite(dims[:, 0]); s500 = ok & (dims[:, 0] <= 505) & (dist == 10)
pr = [(np.nonzero(ok & (hs == h) & (dist == 10) & (tier == "screen"))[0], np.nonzero(ok & (hs == h) & (dist == 10) & (tier == "verify"))[0]) for h in set(hs[ok & (dist == 10) & (tier == "verify")])]
pr = np.array([(a[0], b[0]) for a, b in pr if len(a) and len(b)])
print("screen/verify pairs at 10 m", len(pr))
for k, v in dict(H_wobble=K["hw"], V_wobble=K["vw"], H_angle=K["hl"], V_angle=K["vl"], home_fit=fit, v900=K["v900"]).items():
    d = v[pr[:, 1]] - v[pr[:, 0]]; print(f"  {k:9s} verify-screen median {np.median(d):+.2f} sd {d.std():.2f} p90|d| {np.quantile(abs(d), .9):.2f} rho {spearmanr(v[pr[:,0]], v[pr[:,1]])[0]:.2f}")
print("<=505 mm wide, 10 m:", s500.sum())
o = np.nonzero(s500)[0]; o = o[np.argsort(fit[o])]; seen = set(); L = []
for i in o:
    key = (T[s.obs[i]["run"]].get("config_name"))
    if key in seen: continue
    seen.add(key); L.append(f"{fit[i]:.1f} {hs[i]} {'x'.join(str(round(x)) for x in dims[i])} H {K['hl'][i]:.0f}+-{K['hw'][i]:.1f} V {K['vl'][i]:.0f}+-{K['vw'][i]:.1f} knee {K['knee'][i]:.0f} pinch {K['pinch'][i]:.1f} V900 {K['v900'][i]:.0f} Rez {K['rez'][i]:.2f} {s.obs[i]['family']} {key} {s.obs[i]['run'][5:13]}")
    if len(L) == 22: break
print("\n".join(L))
for i in o[:1].tolist() + [s.by_hash[h][0] for h in ("48a606bb82e8", "9df2eed7d038", "c428ea5e7e6a")]:
    c = s.curve(i); print(hs[i], " ".join(f"{f:.0f}:{h:.0f}/{v:.0f}" for f, h, v in zip(c["freqs_hz"], c["bw_h_deg"], c["bw_v_deg"]) if f > 600))
# vertical knee against mouth height, reasonable horns only
good = ok & (dist == 10) & (K["vl"] >= 42) & (K["vl"] <= 58) & (K["vw"] <= 5) & (K["hw"] <= 8)
print("height bin | n designs | knee quartiles Hz | K=knee*V*h (median) | V at 900 median | Keele 25400/(50 h)")
for a, b in ((280, 320), (320, 360), (360, 410), (410, 440), (440, 480)):
    m = good & (dims[:, 1] >= a) & (dims[:, 1] < b) & np.isfinite(K["knee"])
    if m.sum() > 5: h = np.median(dims[m, 1]); q = np.quantile(K["knee"][m], [.1, .5, .9]); print(f"  {a}-{b} | {len(set(hs[m]))} | {q.round()} | {np.median(K['knee'][m]*K['vl'][m]*dims[m,1]/1e3):.0f} | {np.median(K['v900'][m]):.0f} | {25400e3/(50*h)/1e0/1e0:.0f}")
