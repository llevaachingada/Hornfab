"""Mouth height against spacing, on paper, from fields that are already SOLVED. No new solve:
  spacing  the woofer's solved field is moved up or down (extra travel = move x sin angle)
  mouth    a horn made k times larger has at f the field the solved one has at k x f, so the horn's field is read at k x f
What moves or grows is the field only: the front between horn and woofer stays as it was solved. So this shows what a layout could reach if the surface between them did no more and no less harm than today.
Checked against real solves (layout_checks.py): mouth 361 mm at 342 mm spacing 1.82 dB on paper, 1.83 solved. Do not use two ideal, evenly filled openings instead: that sum says all layouts are equal (1.3 to 1.5 dB), and it is wrong.
proportions.py OUT.csv DIR [DIR ...]      DIR = a solved shape folder. Error as in perfect_filter.py: dB off the horn's own beam, best level and phase at every frequency, one pair for both planes"""
import sys, csv, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np; import blend as B, perfect_filter as PF
SPACE = (200, 225, 250, 275, 300, 325, 350, 400); SCALE = (1., 1.15, 1.3, 1.45, 1.6); C = 343.; BANDS = dict(PF.BANDS, **{"800-2000": (800, 2000)})
def field(s, H, k):
    """solved horn field read at k x f: the k times larger horn"""
    x, g = np.log(s.f*k), np.log(s.f); return np.stack([np.exp(np.interp(x, g, np.log(abs(H[:, i])+1e-30))+1j*np.interp(x, g, np.unwrap(np.angle(H[:, i])))) for i in range(H.shape[1])], 1)
def limit(s, k, move, lo=800., hi=2000.):
    z = abs(s.a) <= 60.01; g = [PF.goal(s, q) for q in (0, 1)]; H = [field(s, s.H[q], k) for q in (0, 1)]; W = [s.W[0], s.W[1]*np.exp(-2j*np.pi*s.f[:, None]/C*move*np.sin(np.radians(s.a))[None])]; o = []
    for n in np.flatnonzero((s.f >= lo*.999) & (s.f <= hi*1.001)):
        e = []
        for q in (0, 1): P = H[q][n]/H[q][n, s.i0]+PF.RATIO[:, None]*(W[q][n]/W[q][n, s.i0]); L = 20*np.log10(abs(P)/abs(P[:, [s.i0]])+1e-9); e.append(np.sqrt(((np.maximum(L, PF.FLOOR)-g[q])[:, z]**2).mean(1)))
        loss = 20*np.log10((1+abs(PF.RATIO))/abs(1+PF.RATIO)); j = int(np.argmin(np.hypot(*e)/2**.5+2*np.maximum(loss-2, 0))); o.append((s.f[n], e[0][0], e[1][0], e[0][j], e[1][j]))
    return np.array(o)
if __name__ == "__main__":
    R = []
    for d in sys.argv[2:]:
        s = B.Shape(d); p = json.loads((Path(d)/"low"/"body.json").read_text())["p"]; S0, h0 = float(p["S"]), 278.
        print(f"\n{s.name}: solved at {S0:.0f} mm spacing, {h0:.0f} mm mouth. Up and down, 800-2000 Hz, dB off the goal. * = closer than horn and woofer fit side by side"); print("mouth  alone "+"".join(f"{x:7d}" for x in SPACE))
        for k in SCALE:
            row = []
            for x in SPACE:
                o = limit(s, k, (x-S0)/1e3); r = dict(shape=s.name, mouth_mm=round(h0*k), spacing_mm=x); [r.update({f"{q} {n}": round(float(o[(o[:, 0] >= a*.999) & (o[:, 0] <= b*1.001), c].mean()), 2) for q, c in (("V alone", 2), ("V", 4), ("H", 3))}) for n, (a, b) in BANDS.items()]; R.append(r); row.append(r)
            fit = h0*k/2+19+130+11.5; print(f"{h0*k:4.0f}  {row[0]['V alone 800-2000']:5.1f}  "+"".join(f"{r['V 800-2000']:6.1f}{'*' if r['spacing_mm'] < fit-6 else ' '}" for r in row), flush=True)
    w = csv.DictWriter(open(sys.argv[1], "w", newline=""), R[0].keys()); w.writeheader(); w.writerows(R)
