"""Asymmetric X08 arms at 220/+80 [solved]: neutral half-span parity with the full X08 case, then woofer/horn field changes and standalone-in-place horn widths. Reads fields.npz only."""
import numpy as np, glob, json; from pathlib import Path
B = Path(__file__).resolve().parents[4]/"system_runs/campaign_home_2026-12-11_epw8/cases"; C = {"X08 full": B/"570524569ede__10in_28L__spacing220_p80/case", "nominal": B/"570524569ede__10in_28L__nominal/case"}
for p in sorted(B.glob("w48_*/**/fields.npz")): C[p.parent.name if p.parent.name != "case" else p.parent.parent.name] = p.parent
Z = {k: np.load(v/"fields.npz") for k, v in C.items()}; N = [k for k in C if k.endswith("_N")][0]; f = Z[N]["freqs_hz"]; a = Z[N]["angles_deg"]; lev = lambda z, ch, pl: 20*np.log10(abs(z["pressure"][:, ch, pl]))
def wid(L): 
    o = []
    for r in L:
        i0 = int(np.argmin(abs(a))); e = []
        for s in (1, -1):
            j = i0
            while 0 <= j+s < len(a) and r[j+s] > r[i0]-6: j += s
            e.append(abs(a[j]+(a[min(max(j+s, 0), len(a)-1)]-a[j])*((r[i0]-6-r[j])/(r[min(max(j+s, 0), len(a)-1)]-r[j]+1e-12))))
        o.append(e)
    return np.array(o)
print(json.load(open(C[N]/"case.json"))["status"], "dofs", {k.split("_")[-1]: json.load(open(v/"case.json")).get("dofs") for k, v in C.items()})
b = (f >= 700) & (f <= 1200); m = abs(a) <= 20; print("\nparity neutral half vs full X08: level rms dB (woofer, horn), V+-20 / H+-40, 300-4000 Hz")
for ch, n in ((1, "woofer"), (0, "horn")): print(n, [round(float(np.sqrt(np.mean((lev(Z[N], ch, pl)-lev(Z["X08 full"], ch, pl))[f >= 300][:, abs(a) <= q]**2))), 3) for pl, q in ((1, 20), (0, 40))])
i = lambda x: int(np.argmin(abs(a-x))); W0 = lev(Z["nominal"], 1, 1)
print("\nwoofer change re normal position, 700-1200 Hz: rms V+-20 | on-axis mean | -20 | +20 || horn V upper/lower half angle mean 2-4 kHz, H width")
for k, z in Z.items():
    d = lev(z, 1, 1)-W0; w = wid(lev(z, 0, 1)); h = wid(lev(z, 0, 0)); q = f >= 2000; print(f"{k[-28:]:28s} {np.sqrt((d[b][:, m]**2).mean()):.2f} | {d[b][:, i(0)].mean():+.2f} | {d[b][:, i(-20)].mean():+.2f} | {d[b][:, i(20)].mean():+.2f} || {w[q, 0].mean():.1f} / {w[q, 1].mean():.1f}, {h[q].sum(1).mean():.1f}")
