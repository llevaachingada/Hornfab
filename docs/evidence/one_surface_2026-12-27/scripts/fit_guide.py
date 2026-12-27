"""Fit the woofer waveguide to a base horn in one go: sizes from sizing.py, then a flat front and three guide depths solved on a coarse mesh, then the best depth. About 3 minutes on 4 CPU cores.
fit_guide.py OUTDIR [the options of sizing.py: --horn --woofer --fc --h --v --width --height --spacing --fit]      writes OUTDIR/list.json (what was solved) and OUTDIR/speaker.json (sizes with the best depth, ready for speaker.py)
Best = lowest mismatch between woofer and horn pattern, left and right, within 40 degrees of the axis, 0.73 to 1.45 x crossover. It says nothing about the finished speaker: solve and judge that with speaker.py and judge.py."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np, sizing as sz, sweep, polar_tools as pt; STEPS = (.6, 1., 1.45)
def lowest(d, m):
    """depth with the lowest mismatch from a parabola through the solved points, kept inside the solved range"""
    d, m = np.asarray(d, float), np.asarray(m, float); i = int(m.argmin()); j = slice(max(i-1, 0), max(i-1, 0)+3); x, y = d[j], m[j]
    if len(x) < 3 or i in (0, len(d)-1): return float(d[i])
    a, b, _ = np.polyfit(x, y, 2); return float(np.clip(-b/2/a, x[0], x[-1])) if a > 0 else float(d[i])
def main(argv):
    out = Path(argv[0]); a = sz.options().parse_args(argv[1:]); I, name, k, W = sz.base(a); H = dict(horn=str(a.horn or sz.HOST), horn_scale=k, fc=a.fc); p, why = sz.layout(I, a.woofer, a.fc, (a.h, a.v), W, a.spacing, True, a.wall, a.height); [print(f"{x:14s} {y:22s} {z}") for x, y, z in why]; q, _ = sz.layout(I, a.woofer, a.fc, (a.h, a.v), W, a.spacing, False, a.wall, a.height)
    L = {"flat": dict(q, **H)}; L.update({f"d{s*p['d']:.0f}": dict(p, **H, d=round(s*p["d"], 1)) for s in STEPS}); out.mkdir(parents=True, exist_ok=True); (out/"list.json").write_text(json.dumps(L, indent=1)); R = sweep.run(L, out); read = lambda n: (lambda z: (pt.match(z, a.fc*600/825, a.fc*1200/825, 0, 40.), pt.at(z, pt.widths(z, 1, 0), a.fc), pt.at(z, pt.widths(z, 0, 0), a.fc), pt.at(z, pt.widths(z, 0, 0), 1.5*a.fc)))(pt.load(out/n/"fields.npz"))
    rows = {n: read(n) for n in L if not R[n].startswith("FAILED")}; print(f"\n{'':8s}mismatch  woofer / horn beam at crossover  horn beam at 1.5 x crossover"); [print(f"{n:8s}{r[0]:5.2f} dB {r[1]:8.0f} / {r[2]:.0f} deg {r[3]:18.0f} deg") for n, r in rows.items()]
    g = sorted((L[n]["d"], r[0]) for n, r in rows.items() if n != "flat"); d = lowest(*zip(*g)); o = dict(p, **H, d=round(d, 1)); (out/"speaker.json").write_text(json.dumps(o, indent=1)); print(f"\nbest depth about {d:.0f} mm. Mismatch without guide {rows['flat'][0]:.2f} dB, best solved {min(x[1] for x in g):.2f} dB"+("  The deepest one won: try deeper by hand" if d >= g[-1][0]-.1 else "")); return o
if __name__ == "__main__": main(sys.argv[1:])
