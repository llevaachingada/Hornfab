"""Full-library result under the home goal, driver classes, near misses and per-plane feasibility at <=500 mm. Single process."""
import json
from collections import Counter
from common import *
from scipy.stats import spearmanr
s = snap(); Z = np.load(HERE / "home_scores.npz"); ids = Z["ids"]; A = Z["A"].astype(float); TT = list(Z["terms"]); z = np.load(HERE / "home_columns.npz"); T = {t["tier_root"]: t for t in s.tiers}
L = yaml.CSafeLoader if hasattr(yaml, "CSafeLoader") else yaml.SafeLoader; rad = {}
for t in s.tiers:
    r = None; p = ROOT / t["tier_root"] / "config.yaml"; p = p if p.is_file() else p.parent.parent / "config.yaml"
    try: b = yaml.load(p.read_text(encoding="utf-8"), Loader=L); r = ((b.get("brief") if isinstance(b.get("brief"), dict) else {}) or {}).get("driver", {}).get("exit_radius_mm") or (b.get("target") or {}).get("driver_exit_radius_mm") or (b.get("seed_params") or {}).get("r0_mm")
    except Exception: pass
    rad[t["tier_root"]] = r
cls = lambda r: "unknown" if r is None else "1in" if r < 14.5 else "1.4in" if 16.5 <= r <= 19.5 else "2in" if 23 <= r <= 27.5 else "other"
D = np.array([cls(rad.get(o["run"])) for o in s.obs]); el = np.array([not o.get("dup_of") and not o.get("exclusion") for o in s.obs])
print("driver class from config.yaml, eligible solves:", Counter(D[el])); print("  scored rows:", Counter(D[ids]), "| radii seen", Counter(round(float(v), 1) for v in rad.values() if v is not None).most_common(12))
dims = np.array([o.get("dims_mm") or [np.nan] * 3 for o in s.obs], float); dist = np.array([(o.get("features") or {}).get("distance_m") or np.nan for o in s.obs]); hs = np.array([o["design_hash"] for o in s.obs])
size = lambda box: (np.maximum(0, (dims[ids] / np.array(box)).max(1) - 1) / .05) ** 2
JN, JS = A[:, 0, 0] + size((500, 390, 300)), A[:, 1, 0] + size((500, 390, 300)); fit = z["fit"][ids]; led = np.isfinite(s._cols["canonical_j"][ids])
m = (dist[ids] == 10) & (D[ids] == "1.4in") & (dims[ids, 0] <= 505) & np.isfinite(JN); q = np.nonzero(m)[0]; print("\nscored", len(ids), "nan", int(np.isnan(A[:, 0, 0]).sum()), "| 1.4in, 10 m, <=505 mm:", len(q))
def top(v, k=20):
    o, seen = [], set()
    for i in q[np.argsort(v[q])]:
        if hs[ids[i]] not in seen: seen.add(hs[ids[i]]); o.append(i)
        if len(o) == k: break
    return np.array(o)
t = {n: top(v) for n, v in (("N recommended", JN), ("S starting values", JS), ("home_fit", fit))}
for n, o in t.items(): g = lambda k: np.median(z[k][ids[o]]); print(f"  {n:18s} top20: H {g('hl'):.0f}+-{g('hw'):.1f} V {g('vl'):.0f}+-{g('vw'):.1f} V(828) {g('v900'):.0f} load {g('rez'):.2f} size {'x'.join(str(round(x)) for x in np.median(dims[ids[o]], 0))} outside old ledger {int((~led[o]).sum())}  shared with N {len(set(o) & set(t['N recommended']))}")
print("  rho N/S", round(spearmanr(JN[q], JS[q])[0], 3), "N/home_fit", round(spearmanr(JN[q], fit[q])[0], 3), "| J N rank 1, 20:", JN[t["N recommended"][[0, 19]]].round(2))
for i in t["N recommended"][:10]: k = ids[i]; print(f"   {JN[i]:.2f} {hs[k]} {'x'.join(str(round(x)) for x in dims[k])} H {z['hl'][k]:.0f}+-{z['hw'][k]:.1f} V {z['vl'][k]:.0f}+-{z['vw'][k]:.1f} load {z['rez'][k]:.2f} {T[s.obs[k]['run']].get('config_name')} " + " ".join(f"{n}={A[i, 0, TT.index(n)]:.2f}" for n in ("constancy", "cov_profile", "load", "cd_lw", "offaxis_smooth")))
ok = el & (dist == 10) & (dims[:, 0] <= 505) & np.isfinite(z["fit"]); H = (z["hl"] >= 75) & (z["hl"] <= 85); V = (z["vl"] >= 45) & (z["vl"] <= 55)
print("\nper plane at <=505 mm (designs): " + " | ".join(f"wobble<={w}: H alone {len(set(hs[ok & H & (z['hw'] <= w)]))}, V alone {len(set(hs[ok & V & (z['vw'] <= w)]))}, both {len(set(hs[ok & H & V & (z['hw'] <= w) & (z['vw'] <= w)]))}" for w in (2, 2.5, 3, 3.5, 4)))
nz = ok & (z["hw"] <= 3) & (z["vw"] <= 3); print("both planes <=3 deg at ANY angle:", len(set(hs[nz])), "| H angle quartiles", np.quantile(z["hl"][nz], [.25, .5, .75]).round(), "V", np.quantile(z["vl"][nz], [.25, .5, .75]).round())
c = Counter(((s.obs[i]["family"]), (T[s.obs[i]["run"]].get("config_name") or "")[:14]) for i in np.nonzero(ok & H & V & (z["hw"] <= 4) & (z["vw"] <= 4))[0]); print("both <=4 in window, by config:", c.most_common(8))
for d in ("1in", "2in"): k = ok & (D == d); o = np.nonzero(k)[0]; o = o[np.argsort(z["fit"][o])][:1]; print(d, "solves <=505 mm 10 m:", int(k.sum()), [(hs[i], round(z["fit"][i], 1), round(z["hl"][i]), round(z["vl"][i])) for i in o])
