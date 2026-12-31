"""Which crossover holds one beam, with the woofer in the open? Replays stored solves with an ideal crossover. Arithmetic only, no solver.
    python crossover_replay.py ZIPS_DIR        (needs numpy)
ZIPS_DIR = docs/evidence/two_way_solves_2026-12-29 on branch claude/eloquent-mendel-inyaoo at 8d9062ab (horn B1 with a 12-inch and with a 10-inch).
Spacing: the woofer's solved field is moved, extra path = move x sin(angle). Taller mouth: a k times larger horn has at f the field the solved one has at k f. Same two tricks as
proportions.py of the one-surface work, which hit a real solve within 0.01 dB on average and 0.4 dB at single frequencies. Here: B1 at 250 mm moved to 280 on paper against the real solve at 280 differs by 0.3 dB at 800 Hz and 0.6 at 1000.
Crossover: horn and woofer flat and in step on the axis, Linkwitz-Riley 24 or 48 dB per octave, small extra delay chosen for the steadiest vertical beam.
Error = dB off one steady beam (B1's own mean from 2 to 4 kHz), within 60 degrees. Beam = full angle, 6 dB down."""
import io, json, sys, zipfile
from pathlib import Path
import numpy as np
C = 343.; DELAYS = np.arange(-.08, .081, .02)


def load(zips, name):
    z = zipfile.ZipFile(Path(zips) / f"{name}.zip"); at = lambda e: z.read(next(i for i in z.namelist() if i.endswith("case/" + e))); q = np.load(io.BytesIO(at("fields.npz"))); c = json.loads(at("case.json"))
    p = q["pressure"].astype(complex); return dict(f=q["freqs_hz"].astype(float), a=q["angles_deg"].astype(float), H=p[:, 0], W=p[:, 1], Z=q["impedance"][:, 0, 0], S=1e3 * (c["horn_translation_m"][1] - c["cone_center_m"][1]), i0=int(np.argmin(abs(q["angles_deg"]))))


def larger(s, X, k):
    x, g = np.minimum(np.log(s["f"] * k), np.log(s["f"][-1])), np.log(s["f"]); return np.stack([np.exp(np.interp(x, g, np.log(abs(X[:, i]) + 1e-30)) + 1j * np.interp(x, g, np.unwrap(np.angle(X[:, i])))) for i in range(X.shape[1])], 1)


def total(s, k, S, fx, order, delay):
    """horizontal and vertical field of horn plus woofer"""
    f, i0 = s["f"], s["i0"]; x = (f / fx) ** order; o = []
    for q in (0, 1):
        H = larger(s, s["H"][:, q], k); W = s["W"][:, q]
        if q: W = W * np.exp(2j * np.pi * f[:, None] / C * (S - s["S"]) / 1e3 * np.sin(np.radians(s["a"])))
        o.append(H / H[:, [i0]] * (x / (1 + x))[:, None] + W / W[:, [i0]] * (np.exp(2j * np.pi * f * delay / 1e3) / (1 + x))[:, None])
    return o


def level(s, P): return 20 * np.log10(abs(P) / abs(P[:, [s["i0"]]]) + 1e-9)


def beam(s, P):
    a = s["a"]; t = np.arange(0, 90.1, .5); o = []
    for l in level(s, P): o.append(sum(next((x for x, v in zip(t, np.interp(m * t, a, l)) if v <= -6), 90.) for m in (1, -1)))
    return np.array(o)


def error(s, P, q, lo, hi):
    a, f = s["a"], s["f"]; g = level(s, s["H"][:, q])[f >= 2000].mean(0); g = np.maximum((g + np.interp(-a, a, g)) / 2, -15.); z = abs(a) <= 60.01; return float(np.sqrt(((np.maximum(level(s, P), -15.) - g)[:, z][(f >= lo * .999) & (f <= hi * 1.001)] ** 2).mean(1)).mean())


def best(s, k, S, fx, lo=800., hi=2000.):
    r = [(error(s, total(s, k, S, fx, o, t)[1], 1, lo, hi), o, t) for o in (4, 8) for t in DELAYS]; e, o, t = min(r); return (*total(s, k, S, fx, o, t), o, t)


def table(s, title, k, S, FX, lo=800., hi=2000.):
    print(title)
    for fx in FX: h, v, o, t = best(s, k, S, float(fx), lo, hi); j = (s["f"] >= lo) & (s["f"] <= hi * 1.01); V, H = beam(s, v)[j], beam(s, h)[j]; print(f"  cross {fx:4d} Hz, {o * 6} dB/oct | up and down {error(s, v, 1, lo, hi):.2f} dB, {V.min():3.0f} to {V.max():3.0f} deg, mean {V.mean():.0f} +-{V.std():.0f} | side to side {error(s, h, 0, lo, hi):.2f} dB, {H.min():.0f} to {H.max():.0f}")


if __name__ == "__main__":
    D = Path(sys.argv[1]); s = load(D, "place/B1_12p_12_280__0_full"); FX = (475, 600, 700, 750, 800, 900, 1000)
    table(s, "A. Real solve, nothing moved: B1 over the 12-inch, 280 mm. Same band for every crossover, 800 to 2000 Hz", 1., s["S"], FX)
    table(s, "B. Woofer moved 30 mm further down, 310 mm, in the open", 1., 310., FX)
    table(s, "C. Horn 30 % larger, mouth 372 mm tall inside, woofer in the open at 358 mm", 1.3, 358., FX)
    t = load(D, "step2/B1_10p"); table(t, "D. How high can a smaller woofer go? 10-inch in the open at 275 mm, from the crossover's own octave", 1., 275., (800, 900, 1000), 900., 2000.); table(t, "E. 8-inch in the open at 253 mm (the 10-inch's field, moved)", 1., 253., (900, 1000, 1200), 1000., 2000.)
    print("Horn and woofer alone in that real solve, full degrees"); j = (s["f"] >= 590) & (s["f"] <= 1700)
    for n, X in (("horn", s["H"]), ("12-inch", s["W"])): print("\n".join(f"  {n:8s}{k}: " + " ".join(f"{x:.0f} Hz {v:.0f}," for x, v in zip(s["f"][j], beam(s, X[:, q])[j])).rstrip(",") for q, k in ((0, "side to side"), (1, "up and down "))))
    print("F. Beam up and down at 310 mm, full degrees"); j = (s["f"] >= 500) & (s["f"] <= 4100); print("  Hz        " + " ".join(f"{x:4.0f}" for x in s["f"][j]))
    for fx in (475, 700, 1000): print(f"  cross {fx:4d}" + " ".join(f"{x:4.0f}" for x in beam(s, best(s, 1., 310., float(fx))[1])[j]))
    r = 2 * np.pi * s["f"] * s["Z"].imag / (1.21 * C); print("G. Throat resistance of B1, 1.0 is fully loaded: " + ", ".join(f"{x:.0f} Hz {y:.2f}" for x, y in zip(s["f"], r) if 390 <= x <= 1100))
