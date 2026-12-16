import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from estimate import *
from scipy.stats import spearmanr
t = lambda d: json.load(open(Path(d)/"case.json"))["horn_translation_m"]
print("A. field check, same case: standalone horn moved to its installed pose vs installed horn field (dB / deg error, +/-20 deg, 500-2000 Hz)")
L = sorted(p.parent for p in CASES.glob("*/fields.npz") if "pose" not in str(p)); rows = []
for d in L:
    try:
        c = ctx(d); T = t(d); s = swapped(d, horn_of(d), T[1], T[2]); f = np.asarray(c["inst"]["freqs"]); ang, H, V = cuts(c["inst"]); k = (f >= 500)&(f <= 2000); j = V[abs(ang) <= 20.1]; i = H[len(H)//2]
        a, b = np.asarray(c["inst"]["p_horn"]), s["inst"]["p_horn"]; r = (a[:, j]/a[:, [i]])/(b[:, j]/b[:, [i]]); r = r[k]; rows.append((d.name, np.sqrt(np.mean((20*np.log10(abs(r)))**2)), np.degrees(np.sqrt(np.mean(np.angle(r)**2)))))
    except Exception as e: print(d.name, "skip", repr(e)[:90])
e = np.array([x[1:] for x in rows]); print(len(rows), "cases; median rms", np.median(e, 0).round(2), "worst", e.max(0).round(2))
print("B. +/-20 deg floor: solved vs estimated with ANOTHER horn's woofer field (donor 7432 12in / dd78 10in)")
D = {"12in": CASES/"7432736f593c__12in", "10in": CASES/"dd78be3866b6__10in"}; out = []
for name, *_ in rows:
    d = CASES/name; box = name.split("__")[1]; T = t(d)
    if d == D[box]: continue
    c, s = ctx(d), swapped(D[box], horn_of(d), T[1], T[2])
    for fc in FC: (a, fa), (b, fb) = best(c, fc), best(s, fc); out.append((fc, val(a), val(b), val(fa), val(fb)))
o = np.array(out)
for fc in FC:
    q = o[o[:, 0] == fc]; m = np.isfinite(q[:, 1])&np.isfinite(q[:, 2]); e = q[m, 2]-q[m, 1]; print(f"{fc:.0f} Hz n {m.sum()} (solved-feasible {np.isfinite(q[:,1]).sum()}, est-feasible {np.isfinite(q[:,2]).sum()}) solved median {np.median(q[m,1]):.1f} est {np.median(q[m,2]):.1f} bias {e.mean():+.2f} sd {e.std():.2f} max {abs(e).max():.1f} rho {spearmanr(q[m,1],q[m,2])[0]:.2f}")
print("C. solved +50 mm pose, same horn")
b = CASES/"LEAD-500__12in"; p = CASES/"LEAD-500__12in__pose_x0_y50"
try:
    T = t(b); s = swapped(b, horn_of(b), T[1]+.05, T[2])
    for fc in FC: print(int(fc), "base solved %.1f | +50 solved %.1f | +50 estimated %.1f"%(val(best(ctx(b), fc)[0]), val(best(ctx(p), fc)[0]), val(best(s, fc)[0])))
except Exception as e: print(repr(e)[:200])
