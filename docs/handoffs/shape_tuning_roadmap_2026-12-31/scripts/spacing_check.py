"""Is the centre-to-centre distance right? For the next agent, open question 1. Arithmetic on stored solves, no solver.
    python spacing_check.py ZIPS_DIR        (numpy, scipy; under a minute)
A. Where the sound of horn and woofer seems to come from, up and down: slope of the phase against sin(angle) within +-20 degrees of the axis. Drawn distance = driver axis to cone centre.
B. 6 and 7 with the woofer moved on paper, textbook filters, both in step. Beam 800 Hz to 4 kHz; lobe = loudest spot more than 40 degrees off the axis, 700 to 1600 Hz; tilt = middle of the beam below the crossover.
Limits: the woofer's field still comes from the old separate box with the horn 60 to 80 mm in front. Closer than about 250 mm (12-inch) or 235 mm (10-inch) the lip has to be reshaped first."""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); import crossover_free as X, time_align as TA
D = sys.argv[1]


def centre(s, P):
    k = abs(s["a"]) <= 20.1; t = np.sin(np.radians(s["a"][k])); return np.array([-np.polyfit(t, np.unwrap(np.angle(p[k])), 1)[0] / (2 * np.pi * f / X.C) * 1e3 for f, p in zip(s["f"], P)])


def row(q):
    c, S, fx = q; _, z, _, back, _, _ = TA.CFG[c]; s = X.change(X.load(Path(D) / f"{z}.zip"), S=S, back=-back); w, h, _ = X.textbook(s, fx); P = s["H"][:, 1] * h[:, None] + s["W"][:, 1] * w[:, None]; L = X.db(P, s["i0"]); f, a = s["f"], s["a"]; V = X.beam(s, P); b = (f >= 799) & (f <= 4100); n = (f >= 700) & (f <= 1600); far = L[n][:, abs(a) >= 40]
    lo = (f >= 500) & (f <= 700); e = [[next((x for x, v in zip(X.ANG, np.interp(m * X.ANG, a, l)) if v <= -6), 90.) for m in (1, -1)] for l in L[lo]]; return c, S, fx, V[b].mean(), V[b].std(), V[b].min(), V[b].max(), far.max(), float(np.mean([(u - d) / 2 for u, d in e]))


if __name__ == "__main__":
    print("A. CENTRE TO CENTRE, mm, from the solved phase")
    for c in "345":
        s = X.load(Path(D) / f"{TA.CFG[c][1]}.zip"); g = centre(s, s["H"][:, 1]) - centre(s, s["W"][:, 1]); print(f"  configuration {c}, drawn {s['S']:.0f}: " + "  ".join(f"{x:.0f} Hz {y:.0f}" for x, y in zip(s["f"], g) if 500 <= x <= 1650))
    J = [(c, S, x) for c in "67" for S in (160., 180., 200., 220., 240., 265., 290., 320.) for x in (800., 850., 900., 1000.)]
    with Pool(4) as p: R = p.map(row, J)
    print("\nB. SPACING, estimate. wavelengths | beam mean +-wobble (narrowest to widest) | lobe | tilt 500 to 700 Hz")
    for c, S, x, m, d, a, b, l, t in R: print(f"  {c} {S:3.0f} mm cross {x:4.0f} Hz  {S * x / 343e3:.2f} | {m:3.0f} +-{d:4.1f} ({a:3.0f} to {b:3.0f}) | {l:5.1f} dB | {t:+4.0f} deg")
