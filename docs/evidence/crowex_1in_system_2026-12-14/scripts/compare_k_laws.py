"""X04 (k_V 3, linear-in-cos2 k law) against e_cx25_hv3 (hv ratio 3, geometric k law): actual wall difference. CPU."""
import sys, yaml, numpy as np; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT/"docs/evidence/crowex_1in_loading_2026-12-14/scripts")); from proxy import *
a = yaml.safe_load(open(ROOT/"docs/evidence/crowex_1in_loading_2026-12-14/configs/X04_kv3.yaml")); b = yaml.safe_load(open(ROOT/"docs/evidence/hf_narrowing_candidate_designs_2026-12-14/configs/e_cx25_hv3.yaml"))
ka, kb = a["seed_params"], b["seed_params"]; print("knobs that differ:", {k: (ka.get(k), kb.get(k)) for k in sorted(set(ka)|set(kb)) if ka.get(k) != kb.get(k)}); print("briefs", a["brief_file"], b["brief_file"], "| same solve:", a["solve"] == b["solve"], "same mesh:", a["mesh"] == b["mesh"], "generator:", a["generator"] == b["generator"])
n = 19; pa, A = marches(ka, 12.7, 2., n); pb, B = marches(kb, 12.7, 2., n); z = np.linspace(0, 205, 400); worst = (0,)
for i in range(n):
    (xa, ya), (xb, yb) = forward(A[i]), forward(B[i]); zz = z[z <= min(xa[-1], xb[-1])]; d = np.interp(zz, xa, ya)-np.interp(zz, xb, yb); j = np.argmax(abs(d)); worst = max(worst, (abs(d[j]), float(np.degrees(pa[i])), zz[j], d[j]))
    if i % 3 == 0: print(f"azimuth {np.degrees(pa[i]):4.0f} deg  X04-e_hv3 radius at z 10/20/40/80/150:", np.round(np.interp([10,20,40,80,150], zz, d), 2).tolist(), f"max {d[j]:+.2f} mm at z {zz[j]:.0f}")
print("largest difference mm, azimuth, z:", [round(float(v), 2) for v in worst]); q = [800,900,1000,1100,1200,1600]
(za, Sa), (zb, Sb) = area(pa, A), area(pb, B); m = min(len(za), len(zb)); r = Sa[:m]/Sb[:m]; print("section area ratio at z 10/20/40/80/150:", np.round([r[t] for t in (10,20,40,80,150)], 4).tolist())
for nme, g in (("X04", (pa, A)), ("e_hv3", (pb, B))): print(nme, "proxy Re z", dict(zip(q, zt2(*area_cap(*g), q).real.round(3).tolist())), "size", [round(float(v), 1) for v in extents(*g)[:3]])
