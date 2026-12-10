"""Height trade: where V control ends for a mouth height (library), spacing null (analytic, checked on cases), and how much of the
installed vertical error is spacing rather than pattern mismatch (same fields, sources made coincident by dropping phase)."""
import json
from common import *
s = snap(); z = np.load(HERE / "home_columns.npz"); hs = np.array([o["design_hash"] for o in s.obs]); n = len(s.obs)
el = np.array([not o.get("dup_of") and not o.get("exclusion") for o in s.obs]); dims = np.array([o.get("dims_mm") or [np.nan] * 3 for o in s.obs], float)
dist = np.array([(o.get("features") or {}).get("distance_m") or np.nan for o in s.obs]); f10 = np.full(n, np.nan); V = {x: np.full(n, np.nan) for x in (800, 900, 1000, 1100)}; H9 = np.full(n, np.nan)
for g in s.grids.values():
    f, r = np.asarray(g["freqs"], float), g["rows"].astype(int)
    if f.min() > 800 or f.max() < 7500: continue
    B = g["bw_v"].astype(float); x = np.log(f); k = np.nonzero(f <= 3000)[0]
    for t in V: V[t][r] = [np.interp(np.log(t), x, b) for b in B]
    H9[r] = [np.interp(np.log(900), x, b) for b in g["bw_h"].astype(float)]
    for q, i in enumerate(r):
        lim = z["vl"][i] + 10
        for j in k[::-1]:
            if B[q, j] > lim:
                if j < len(f) - 1 and B[q, j + 1] <= lim: f10[i] = np.exp(np.interp(-lim, [-B[q, j], -B[q, j + 1]], [x[j], x[j + 1]]))
                break
good = el & (dist == 10) & (z["vl"] >= 45) & (z["vl"] <= 57) & (z["vw"] <= 4.5) & (z["hw"] <= 8) & np.isfinite(f10)
print("knee = frequency where V is 10 deg wider than the horn's own angle. Designs with V 45-57, V wobble<=4.5, H wobble<=8")
print("mouth height | designs | knee 10/50/90% | knee*(angle+10)*height/1e3 median | free V at 800/900/1000/1100 median | V wobble best 5% ")
for a, b in ((280, 320), (320, 350), (350, 380), (380, 400), (400, 430), (430, 455), (455, 485)):
    m = good & (dims[:, 1] >= a) & (dims[:, 1] < b)
    if len(set(hs[m])) > 4: q = np.quantile(f10[m], [.1, .5, .9]); print(f"  {a}-{b} | {len(set(hs[m]))} | {q[0]:.0f}/{q[1]:.0f}/{q[2]:.0f} | {np.median(f10[m]*(z['vl'][m]+10)*dims[m,1])/1e3:.0f} | " + "/".join(f"{np.median(V[t][m]):.0f}" for t in V) + f" | {np.quantile(z['vw'][m], .05):.1f}")
print("\nspacing: mouth/2 + 20 mm gap + woofer centre 170 mm below the box top (12in case geometry). 'tight' = 157.5 frame + 10 + mouth/2; 10in tight = 130.5+10")
print("mouth | d case/tight12/tight10 | first null deg at 800/900/1000/1100 (case) | same, tight12 | level at +-10 deg at 900: case/tight12/tight10")
c0 = 343e3; nul = lambda d, f: np.degrees(np.arcsin(min(1, c0 / f / 2 / d))); lv = lambda d, f, t=10: 20 * np.log10(abs(np.cos(np.pi * d * np.sin(np.radians(t)) * f / c0)))
for h in (300, 340, 390, 430, 450):
    d = (190 + h / 2, 167.5 + h / 2, 140.5 + h / 2); print(f"  {h} | " + "/".join(f"{x:.0f}" for x in d) + " | " + "/".join(f"{nul(d[0], q):.0f}" for q in (800, 900, 1000, 1100)) + " | " + "/".join(f"{nul(d[1], q):.0f}" for q in (800, 900, 1000, 1100)) + " | " + "/".join(f"{lv(x, 900):.1f}" for x in d))
print("\nsame installed fields: real sum vs coincident sum (phase dropped). rms residual about a log-f line, fc/2..2fc, dB; median over 12in cases")
from scipy.stats import spearmanr
R = []
for p in sorted((ROOT / "system_runs/two_way_library/cases").glob("*/case.json")):
    j = json.loads(p.read_text(encoding="utf-8"))
    if j["status"] != "solved" or not (p.parent / "fields.npz").is_file(): continue
    q = np.load(p.parent / "fields.npz"); f, a, ch, P, B = q["freqs_hz"], q["angles_deg"], list(q["channel_tags"]), q["pressure"], q["balloon_pressure"]; h, c = ch.index(2), ch.index(3); i0 = np.argmin(abs(a)); x = np.log2(f)
    for fc in (800, 900, 1000, 1100):
        sj = 1j * f / fc; D2 = (sj ** 2 + 2 ** .5 * sj + 1) ** 2; lo, hi = abs(1 / D2), abs(sj ** 4 / D2); w = (f >= fc / 2 * .99) & (f <= fc * 2.02); m = (f >= fc / 1.43) & (f <= fc * 1.43)
        h0, cc = P[:, h, 1, i0], P[:, c, 1, i0]; nh, nc = P[:, h] / h0[:, None, None], P[:, c] / cc[:, None, None]; bh, bc = B[:, h] / h0[:, None], B[:, c] / cc[:, None]
        res = lambda y: np.sqrt(np.mean((y[w] - np.polyval(np.polyfit(x[w], y[w], 1), x[w])) ** 2)); r = dict(case=p.parent.name, fc=fc)
        for nm, S, Sb in (("real", lo[:, None, None] * nc + hi[:, None, None] * nh, lo[:, None] * bc + hi[:, None] * bh), ("coin", lo[:, None, None] * abs(nc) + hi[:, None, None] * abs(nh), lo[:, None] * abs(bc) + hi[:, None] * abs(bh))):
            L = 20 * np.log10(abs(S) + 1e-9); L -= L[:, :, i0:i0 + 1]
            for t, lab in (((10, 15, 20, 25), "in25"), ((30, 45), "30_45")): r[nm + lab] = np.mean([res(L[:, 1, k]) for k, v in enumerate(a) if any(abs(abs(v) - u) < 1.3 for u in t)])
            r[nm + "DI"] = res(-10 * np.log10((abs(Sb) ** 2).mean(1)))
        ix = [k for k, v in enumerate(a) if any(abs(abs(v) - u) < 1.3 for u in (15, 30, 45, 60))]; dh, dc = 20 * np.log10(abs(nh[:, 1][:, ix])), 20 * np.log10(abs(nc[:, 1][:, ix]))
        r["Elev"] = np.sqrt(((dh - dc)[m] ** 2).mean()); r["Esl"] = np.sqrt(((np.polyfit(x[m], dh[m], 1)[0] - np.polyfit(x[m], dc[m], 1)[0]) ** 2).mean()); R.append(r)
R12 = [r for r in R if r["case"].endswith("12in")]
for k in ("in25", "30_45", "DI"): print(f"  {k:6s} real {np.median([r['real'+k] for r in R12]):.2f}  coincident {np.median([r['coin'+k] for r in R12]):.2f}")
for k in ("coin30_45", "coinDI", "real30_45", "realDI"):
    for e in ("Elev", "Esl"): print(f"  {e} -> {k}", [round(float(spearmanr([r[e] for r in R12 if r['fc'] == fc], [r[k] for r in R12 if r['fc'] == fc])[0]), 2) for fc in (800, 900, 1000, 1100)])
