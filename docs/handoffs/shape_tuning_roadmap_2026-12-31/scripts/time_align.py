"""Delay and crossover settings from the real geometry and the solved phase, for configurations 3 to 7. Arithmetic on stored solves, no solver.
    python time_align.py ZIPS_DIR                                  (needs numpy, scipy; about a minute on 4 cores)
    python time_align.py ZIPS_DIR runs/open_2026-12-31/open12 6    the same line for a REAL solve of 6 or 7 (bands low and mid of speaker.py), under its estimate
ZIPS_DIR = docs/evidence/two_way_solves_2026-12-29 (pull request 97).

How the delay is found
  1. Stored field on the axis, 10 m of air taken off, turned into exp(+jwt) so that late = falling phase.
  2. Split into the part an equaliser fixes by itself (minimum phase, from the level) and the rest. The rest is pure delay: 0 to 1 degree is left over between 500 and 2000 Hz where the solve starts at 40 Hz (configuration 4).
  3. That delay is the driver exit's depth behind the cone's edge, divided by 343 m/s. The woofer starts 10 mm behind its edge.
  4. 6 and 7 are not solved: same horn and woofer as 4 and 5, horn moved 60 and 80 mm back until the mouth is level with the cone. Their new front is not in the numbers.
  5. Filters: 12, 24 or 48 dB per octave, own corners, delay, gain, polarity, both sources in step (12 degrees free, then punished) wherever they are within 12 dB of each other.
Not in it: the path inside the compression driver (adds to the woofer's delay, measure it) and the motors."""
import io, json, sys, zipfile
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); import crossover_free as X
C = 343.
#: name, stored solve, spacing mm, how far the mouth is moved back mm, mouth forward of the cone afterwards mm, driver exit behind the cone's edge mm
CFG = {"3": ("B1 wrapped, 12-inch, 250 mm", "step2/B1_12w", None, 0., 90, 149), "4": ("long throat, 12-inch, 280 mm", "place/spk_lt_load_12_280__0_full", None, 0., 60, 184), "5": ("long throat, 10-inch, 240 mm", "step1/spk_long_S240", None, 0., 80, 160),
       "6": ("ONE SURFACE, 12-inch, 265 mm", "place/spk_lt_load_12_280__0_full", 265., 60., 0, 244), "7": ("ONE SURFACE, 10-inch, 240 mm", "step1/spk_long_S240", 240., 80., 0, 244)}


def minphase(f, mag):
    """phase of the minimum-phase system with this level: flat below the data, same slope as the last octave above it"""
    N, fs = 1 << 17, 192000.; g = np.fft.rfftfreq(N, 1 / fs); d = 20 * np.log10(mag); k = f >= f[-1] / 2; m = np.polyfit(np.log2(f[k]), d[k], 1)[0]; L = np.interp(np.log(np.maximum(g, 1)), np.log(f), d); hi = g > f[-1]; L[hi] = d[-1] + m * np.log2(g[hi] / f[-1])
    c = np.fft.irfft(L / 8.685889638, N); w = np.zeros(N); w[0] = w[N // 2] = 1; w[1:N // 2] = 2; return np.interp(f, g, np.fft.rfft(c * w).imag)


def travel(D, name):
    """ms that horn and woofer need beyond what an equaliser corrects, and the worst degrees left over, 500 to 2000 Hz"""
    z = zipfile.ZipFile(Path(D) / f"{name}.zip"); n = next(i for i in z.namelist() if i.endswith("case/fields.npz")); q = np.load(io.BytesIO(z.read(n))); r = json.loads(z.read(n.replace("fields.npz", "case.json")))["distance_m"]; f = q["freqs_hz"].astype(float); return arrive(f, q["pressure"][:, :2, 0, int(np.argmin(abs(q["angles_deg"])))].astype(complex), r)


def arrive(f, p, r):
    p = np.conj(p * np.exp(-2j * np.pi * f / C * r)[:, None]); k = (f >= 500) & (f <= 2000); o = []
    for q in p.T: e = np.unwrap(np.angle(q)) - minphase(f, abs(q)); e = e[k] - 2 * np.pi * np.round(e[k][0] / 2 / np.pi); a = -2 * np.pi * f[k] / 1e3; t = float(a @ e / (a @ a)); o += [t, float(np.degrees(abs(e - a * t)).max())]
    return o


def solved(folder):
    """bands low and mid of the project's speaker.py as one speaker"""
    q = [np.load(Path(folder) / b / "fields.npz") for b in ("low", "mid") if (Path(folder) / b / "fields.npz").exists()]; f = np.concatenate([z["freqs_hz"] for z in q]).astype(float); o = np.argsort(f); p = np.concatenate([z["pressure"][:, :2] for z in q]).astype(complex)[o]; f = f[o]; a = q[0]["angles_deg"].astype(float); i0 = int(np.argmin(abs(a))); t = arrive(f, p[:, :, 0, i0], 10.); k = f >= 290
    return dict(n=Path(folder).name, f=f[k], a=a, i0=i0, H=p[k, 0] / p[k, 0][:, :, [i0]], W=p[k, 1] / p[k, 1][:, :, [i0]], S=0., size=[], box=""), t


def settings(q):
    D, c, fx, how, folder = q; name, zipped, S, back, _, _ = CFG[c]
    if folder: s, t = solved(folder); gap = t[0] - t[2]
    else: s = X.change(X.load(Path(D) / f"{zipped}.zip"), S=S, back=-back); t = travel(D, zipped); gap = t[0] - t[2] + back / C
    w, h, txt = getattr(X, how)(s, fx, 800.); j = X.judge(s, w, h, 800.); f = s["f"]; H = X.beam(s, s["H"][:, 0] * h[:, None] + s["W"][:, 0] * w[:, None]); at = lambda v, x: float(np.interp(np.log(x), np.log(f), v))
    late = X.late(f, w, h, fx); flip = at(20 * np.log10(abs(h - w) / abs(h + w)), fx); d = float(txt.split("woofer ")[2].split(" ms")[0]) if txt else 0.
    return dict(c=c, name=name, fx=fx, how=how, gap=gap, delay=gap + d, text=txt, apart=float(X.apart(w, h).max()), late=late, flip=flip, v=j["v"], V=j["V"], v20=j["v20"], h=j["h"], hx=at(H, fx), t=t, real=bool(folder), s=s, w=w, hh=h)


def line(r): p = r["text"].split(", "); return f"  {r['c']} {'SOLVED' if r['real'] else r['name']:30s} {r['fx']:5.0f} {'T' if r['how'] == 'textbook' else 'O'} | {p[0]:16s} {p[1]:18s} woofer delay {r['delay']:5.2f} ms, {p[3]}{', reversed' if 'reversed' in r['text'] else ''} | {r['apart']:3.0f} deg apart at most, {r['late']:+.2f} ms at the crossover, flipped {r['flip']:4.0f} dB | {r['v'].mean():3.0f} +-{r['v'].std():.1f} ({r['v'].min():.0f} to {r['v'].max():.0f}), at 20 deg {r['v20']:.1f} dB | side {r['h'].mean():.0f} +-{r['h'].std():.1f}, {r['hx']:.0f} at the crossover"


if __name__ == "__main__":
    D = sys.argv[1]; extra = [(D, sys.argv[3], x, m, sys.argv[2]) for x in (800., 850., 900., 1000.) for m in ("textbook", "ordinary")] if len(sys.argv) > 3 else []; J = [(D, c, x, m, None) for c in (CFG if not extra else [sys.argv[3]]) for x in (800., 850., 900., 1000.) for m in ("textbook", "ordinary")]
    with Pool(4) as p: R = p.map(settings, J + extra, chunksize=1)
    if not extra:
        print("A. TRAVEL TIME. Tape measure against the solved sound, on the axis, ms"); print(f"  {'':34s} mouth forward   driver exit behind cone edge   by tape   from the solve: horn   woofer   left over   woofer must wait")
        for c in CFG: r = next(r for r in R if r["c"] == c); n, _, _, back, fw, depth = CFG[c]; t = r["t"]; print(f"  {c} {n:32s} {fw:5d} mm {depth:18d} mm {depth / C:18.3f} {t[0] + back / C:18.3f} {t[2]:10.3f} {max(t[1], t[3]):7.0f} deg {r['gap']:14.3f}{'   = solve of ' + ('4' if c == '6' else '5') + f' plus {back:.0f} mm of path' if back else ''}")
        print("  Heard from 3 m the woofer is about 12 mm further away than the horn, so take off 0.03 ms there. At 2 m, 0.05 ms.\n")
    print("B. SETTINGS, both sources in step. Beam up and down from 800 Hz to 4 kHz, full angle.\n   T = textbook: 24 dB per octave Linkwitz-Riley on both sides at the crossover, nothing searched. O = corners, delay and slopes searched for the steadiest beam"); last = None
    for r in sorted(R, key=lambda r: (r["c"], r["fx"], r["real"], r["how"] == "ordinary")): print(("\n" if last and last != r["c"] else "") + line(r)); last = r["c"]
    if not extra:
        print("\nC. WHAT A WRONG DELAY COSTS. 6 and 7 at 850 Hz, textbook filters, only the woofer's delay changed\n  error ms " + "".join(f"{x:+10.2f}" for x in (-.69, -.2, -.1, -.05, 0, .05, .1, .2)))
        for r in (r for r in R if r["c"] in "67" and r["fx"] == 850. and r["how"] == "textbook"):
            o = [X.judge(r["s"], r["w"] * np.exp(2j * np.pi * r["s"]["f"] * x / 1e3), r["hh"], 800.) for x in (-.69, -.2, -.1, -.05, 0, .05, .1, .2)]; print(f"  {r['c']} beam   " + "".join(f"{j['v'].mean():5.0f}+-{j['v'].std():<3.0f}" for j in o)); print(f"    at 20deg" + "".join(f"{j['v20']:7.1f} dB" for j in o))
