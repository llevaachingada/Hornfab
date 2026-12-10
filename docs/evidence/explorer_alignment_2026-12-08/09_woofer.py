"""Installed horn + cone fields (solved two_way_library cases): cone widths, installed vs free-standing horn, ideal LR4 sum,
and whether a level or slope mismatch predicts the combined result. Read-only, single process, no solve.

Ideal crossover: each branch is equalised to its LR4 acoustic target and phase-aligned at 0 deg on the horn axis
(10 m). Port channel ignored (bass reflex output near 900 Hz is not modelled). D = level re 0 deg."""
import json, warnings
from common import *
from scipy.stats import spearmanr
warnings.filterwarnings("ignore"); s = snap(); C = []
for p in sorted((ROOT / "system_runs/two_way_library/cases").glob("*/case.json")):
    j = json.loads(p.read_text(encoding="utf-8"))
    if j["status"] == "solved" and (p.parent / "fields.npz").is_file(): C.append((p.parent.name, j, {k: v for k, v in np.load(p.parent / "fields.npz").items()}))
print("solved cases", len(C), [c[0] for c in C])
db = lambda p: 20 * np.log10(np.abs(p) + 1e-30)
def width(a, L):                                   # first -6 dB crossing each side; nan when a side never crosses
    z = np.argmin(abs(a)); out = []
    for sg in (1, -1):
        k = z
        while 0 <= k + sg < len(a) and L[k + sg] - L[z] > -6: k += sg
        if not 0 <= k + sg < len(a): return np.nan
        y0, y1 = L[k] - L[z], L[k + sg] - L[z]; out.append(abs(a[k] + (a[k + sg] - a[k]) * (-6 - y0) / (y1 - y0)))
    return sum(out)
F = (700, 800, 900, 1000, 1100, 1300, 1600); favs = {f: (h, r) for f, h, t, r in favorites()}; W = {}
for nm, j, z in C:
    f, a = z["freqs_hz"], z["angles_deg"]; ch = list(z["channel_tags"]); P = z["pressure"]
    W[nm] = {(c, pl): np.array([width(a, db(P[i, ch.index(t), q])) for i in range(len(f))]) for c, t in (("horn", 2), ("cone", 3)) for q, pl in enumerate("HV")}
f = C[0][2]["freqs_hz"]; at = lambda y, x: float(np.interp(np.log(x), np.log(f), y))
print("cone -6 dB width, median (min-max) over cases; nan = no crossing within +-90")
for box in ("12in", "10in"):
    N = [n for n, _, _ in C if n.endswith(box)]
    for pl in "HV":
        if N: print(f"  {box} {pl}", " ".join(f"{x}:" + (lambda v: f"{np.nanmedian(v):.0f}({np.nanmin(v):.0f}-{np.nanmax(v):.0f})/{np.isfinite(v).sum()}")(np.array([at(W[n][('cone', pl)], x) for n in N])) for x in F if any(np.isfinite(at(W[n][('cone', pl)], x)) for n in N)))
print("horn V width: free-standing (stored, log-f interpolated) -> installed"); dl = []
for nm, j, z in C:
    k = fav_key(s, favs[nm[:7]][1], favs[nm[:7]][0]); c = s.curve(s.by_key[k]); fr = lambda b, x: float(np.interp(np.log(x), np.log(c["freqs_hz"]), c[b])); X = (800, 900, 1000, 1300, 1600, 2500)
    dl.append([at(W[nm][("horn", "V")], x) - fr("bw_v_deg", x) for x in X] + [at(W[nm][("horn", "H")], x) - fr("bw_h_deg", x) for x in X])
    print(" ", nm, "H", round(s.obs[s.by_key[k]]["dims_mm"][1]), "mm", " ".join(f"{x}:{fr('bw_v_deg', x):.0f}->{at(W[nm][('horn', 'V')], x):.0f}" for x in X))
dl = np.array(dl); print("  installed-free V at", X, np.nanmedian(dl[:, :6], 0).round(1), "H", np.nanmedian(dl[:, 6:], 0).round(1))
R = []
for nm, j, z in C:
    P, a, ch = z["pressure"], z["angles_deg"], list(z["channel_tags"]); B, dirs = z["balloon_pressure"], z["balloon_dirs"]; h, c = ch.index(2), ch.index(3); i0 = np.argmin(abs(a))
    d = j["frame_origin_m"][1] - j["cone_center_m"][1]; h0, c0 = P[:, h, 1, i0], P[:, c, 1, i0]
    for fc in (800, 900, 1000, 1100):
        sj = 1j * f / fc; D2 = (sj ** 2 + np.sqrt(2) * sj + 1) ** 2; lo, hi = 1 / D2, sj ** 4 / D2
        S = lo[:, None, None] * P[:, c] / c0[:, None, None] + hi[:, None, None] * P[:, h] / h0[:, None, None]
        Sb = lo[:, None] * B[:, c] / c0[:, None] + hi[:, None] * B[:, h] / h0[:, None]; DI = -10 * np.log10((abs(Sb) ** 2).mean(1))
        Dh, Dc = db(P[:, h]) - db(h0)[:, None, None], db(P[:, c]) - db(c0)[:, None, None]
        m = (f >= fc / 2 ** .5 * .99) & (f <= fc * 2 ** .5 * 1.01); wide = (f >= fc / 2 * .99) & (f <= fc * 2 * 1.01); x = np.log2(f)
        res = lambda y: np.sqrt(np.mean((y - np.polyval(np.polyfit(x[wide], y, 1), x[wide])) ** 2))
        r = dict(case=nm, fc=fc, d=d)
        for q, pl, A in ((0, "H", (15, 30, 45, 60)), (1, "V", (15, 30, 45, 60))):
            ix = [k for k, v in enumerate(a) if any(abs(abs(v) - t) < 1.3 for t in A)]; e = (Dh - Dc)[m][:, q][:, ix]
            r["Elev" + pl] = np.sqrt((e ** 2).mean()); sl = lambda Dx: np.polyfit(x[m], Dx[m][:, q][:, ix], 1)[0]; r["Eslope" + pl] = np.sqrt(((sl(Dh) - sl(Dc)) ** 2).mean())
            Ls = db(S[:, q]) - db(S[:, q, i0])[:, None]; r["off" + pl] = np.mean([res(Ls[wide][:, k]) for k in ix if abs(a[k]) <= 47])
        r["DIrough"] = res(DI[wide]); r["dDI"] = float(np.ptp(DI[wide] - np.polyval(np.polyfit(x[wide], DI[wide], 1), x[wide])))
        k = np.argmin(abs(np.log(f / fc))); LV = db(S[k, 1]) - db(S[k, 1, i0])
        for sg, nm2 in ((1, "up"), (-1, "down")):
            b = np.nonzero((a * sg >= 0) & (abs(a) <= 60))[0]; b = b[np.argsort(abs(a[b]))]; v = LV[b]; r["min_" + nm2] = float(v.min()); r["null_" + nm2] = float(abs(a[b][v.argmin()])); lo3 = np.nonzero(v < -3)[0]; r["w3_" + nm2] = float(abs(a[b][lo3[0]])) if len(lo3) else 60.
        r["s10"] = float(LV[abs(a) <= 10.1].min()); R.append(r)
print("ideal LR4 sum, vertical, at the crossover: case fc spacing_mm | level within +-10 deg | -3 dB up/down | deepest within 60 deg up/down (angle)")
for r in R:
    if r["fc"] == 900: print(f"  {r['case']} {r['d']*1e3:.0f} | {r['s10']:.1f} | {r['w3_up']:.0f}/{r['w3_down']:.0f} | {r['min_up']:.0f}@{r['null_up']:.0f} / {r['min_down']:.0f}@{r['null_down']:.0f} | ElevV {r['ElevV']:.1f} EslopeV {r['EslopeV']:.1f} offV {r['offV']:.2f} offH {r['offH']:.2f} DIrough {r['DIrough']:.2f}")
print("does mismatch predict the combined result? Spearman across horns, one value per fc (n cases per fc)")
out = {}
for y in ("DIrough", "offV", "offH"):
    for xk in ("ElevV", "EslopeV", "ElevH", "EslopeH", "d"):
        v = []
        for fc in (800, 900, 1000, 1100): q = [r for r in R if r["fc"] == fc and r["case"].endswith("12in")]; v.append(round(float(spearmanr([r[xk] for r in q], [r[y] for r in q])[0]), 2))
        out[f"{xk}->{y}"] = v; print(f"  {xk:8s} -> {y:8s} {v}")
(HERE / "09_woofer.json").write_text(json.dumps(dict(rows=R, spearman=out), indent=1, default=float))
