"""Can an 800 to 1000 Hz crossover hold one beam? Replays solved speakers with the crossover set properly. Arithmetic on stored solves, no solver.
    python crossover_free.py ZIPS_DIR        (needs numpy, scipy; about a minute on 4 cores)
ZIPS_DIR = docs/evidence/two_way_solves_2026-12-29 on branch claude/eloquent-mendel-inyaoo at 8d9062ab: 40 speakers, horn, woofer and box solved together.

Three ways to cross, always a true crossing (horn = woofer) at the stated frequency:
  matched   Linkwitz-Riley 24 or 48 dB per octave on both sides, delay only +-0.08 ms from in step. THE MISTAKE of 30 December: this made 1000 Hz look impossible
  ordinary  plain DSP: own corner (0.6 to 1.7 x the crossover) and slope for each side, one delay, gain within about 1.5 dB so the sum stays flat, polarity. No FIR. Time-aligned: in step through the whole overlap, same arrival within 0.04 ms
  free      level and phase between the drivers free at every frequency, but smooth, 12 to 48 dB per octave (FIR). Same method as best() in tune_surface.py of pull request 95
All 40 speakers have the horn's mouth 60 to 130 mm forward of the woofer. RULED OUT by the owner on 31 December: they are measurements to borrow from, not shapes to build. time_align.py does the two flush bodies.
Delays printed here count from 'both in step on the axis'. The real DSP delay adds the horn's depth: time_align.py.
Every driver is first made flat on the axis. Level lost on the axis at most 2 dB (it ends at 0 to 0.4).
Beam = full angle, 6 dB down. Error = dB off the horn's own steady beam (its mean from 2 to 4 kHz) within 60 degrees.
Moved on paper: woofer lower or further back = extra path; horn k times larger = its field read at k x f. Such moves hit a real solve within 0.01 dB on average, 0.4 dB at single frequencies (one-surface work, layout_checks.py)."""
import io, json, sys, zipfile
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
C = 343.; ANG = np.arange(0, 90.1, .5)
R = (10 ** (np.r_[-80, np.arange(-26, 24.1, 1.)] / 20)[:, None] * np.exp(1j * np.radians(np.arange(-180, 180, 10.)))[None]).ravel(); LR, AR = 20 * np.log10(abs(R)), np.degrees(np.angle(R)); STEP = abs(LR[:, None] - LR[None])
SMOOTH = .35 * ((np.minimum(STEP, 40) / 6) ** 2 + (abs((AR[:, None] - AR[None] + 180) % 360 - 180) / 45) ** 2); LOSS = 20 * np.log10((1 + abs(R)) / (abs(1 + R) + 1e-9))


def load(path):
    z = zipfile.ZipFile(path); n = [i for i in z.namelist() if i.endswith("case/fields.npz")]
    if not n: return None
    q = np.load(io.BytesIO(z.read(n[0]))); c = json.loads(z.read(n[0].replace("fields.npz", "case.json"))); f = q["freqs_hz"].astype(float); k = f >= 290; p = q["pressure"].astype(complex)[k]; a = q["angles_deg"].astype(float); i0 = int(np.argmin(abs(a))); b = np.array(c["pose"]["horn_bbox_mm"], float).ravel()
    return dict(n=Path(path).stem, f=f[k], a=a, i0=i0, H=p[:, 0] / p[:, 0][:, :, [i0]], W=p[:, 1] / p[:, 1][:, :, [i0]], S=1e3 * (c["horn_translation_m"][1] - c["cone_center_m"][1]), size=(b[3:] - b[:3]).round().astype(int).tolist(), box=c["box"])


def change(s, S=None, back=0., k=1.):
    s = dict(s); f, th = s["f"], np.radians(s["a"]); w = 2 * np.pi * f / C / 1e3; dS = 0. if S is None else S - s["S"]; W = s["W"] * np.exp(1j * w[:, None, None] * back * (np.cos(th) - 1)); W[:, 1] = W[:, 1] * np.exp(1j * w[:, None] * dS * np.sin(th)); s["W"], s["S"] = W, s["S"] + dS
    if k != 1:
        x, g = np.minimum(np.log(f * k), np.log(f[-1])), np.log(f); s["H"] = np.stack([np.stack([np.exp(np.interp(x, g, np.log(abs(y) + 1e-30)) + 1j * np.interp(x, g, np.unwrap(np.angle(y)))) for y in s["H"][:, q].T], 1) for q in (0, 1)], 1)
    return s


def db(P, i0): return 20 * np.log10(abs(P) / abs(P[..., [i0]]) + 1e-9)


def goal(s, q): L = db(s["H"][:, q], s["i0"])[s["f"] >= 2000].mean(0); return np.maximum((L + np.interp(-s["a"], s["a"], L)) / 2, -15.)


def beam(s, P): return np.array([sum(next((x for x, v in zip(ANG, np.interp(m * ANG, s["a"], l)) if v <= -6), 90.) for m in (1, -1)) for l in db(P, s["i0"])])


def error(s, P, q): return np.sqrt(((np.maximum(db(P, s["i0"]), -15.) - goal(s, q))[:, abs(s["a"]) <= 60.01] ** 2).mean(1))


def free(s, fx, lo=None):
    """best smooth path of woofer over horn"""
    f, a, i0 = s["f"], s["a"], s["i0"]; lo = lo or fx * .94; k = np.flatnonzero((f >= min(fx / 1.42, lo)) & (f <= 2300)); z = np.flatnonzero((abs(a) <= 60.01) & np.isclose(a % 5, 0)); o = np.log2(f[k] / fx); g = [goal(s, q)[z] for q in (0, 1)]; cost = []
    top, low = np.where(o > 0, 1.5 - 12 * abs(o), 48 * abs(o) + 1.5), np.where(o > 0, -48 * abs(o) - 1.5, 12 * abs(o) - 1.5)
    for n, i in enumerate(k):
        e = sum(w * ((np.maximum(20 * np.log10(abs(s["H"][i, q][z] + R[:, None] * s["W"][i, q][z]) / abs(1 + R)[:, None] + 1e-9), -15.) - g[q]) ** 2).mean(1) for q, w in ((1, 1.), (0, .5))); cost.append((1. if f[i] >= lo else .35) * e + 4 * np.maximum(LOSS - 2, 0) ** 2 + np.where((LR > top[n] + .01) | (LR < max(low[n], -26) - .01), 1e6, 0))
    t, back = cost[0], []
    for c, m in zip(cost[1:], 48 * np.diff(np.log2(f[k])) + 1): u = t[:, None] + SMOOTH + 1e6 * (STEP > m + .01); j = u.argmin(0); back.append(j); t = u[j, np.arange(len(R))] + c
    p = [int(t.argmin())]; [p.append(int(j[p[-1]])) for j in back[::-1]]; r = np.zeros(len(f), complex); r[k] = R[p[::-1]]; r[f < f[k[0]]] = 1e3; return r, np.ones(len(f)), None


def lr(x, n, kind): s = 1j * x; m = n // 2; return ((s ** m if kind == "hp" else 1.) / np.prod([s - np.exp(1j * np.pi * (2 * i + m + 1) / (2 * m)) for i in range(m)], 0)) ** 2


def matched(s, fx, lo=None):
    f = s["f"]; b = None
    for n in (4, 8):
        for d in np.arange(-.08, .081, .02):
            x = (f / fx) ** n; r = np.exp(2j * np.pi * f * d / 1e3) / (1 + x), x / (1 + x); e = judge(s, *r, lo or fx * .94)["V"]
            if b is None or e < b[0]: b = (e, r, f"LR{n} both, {d:+.2f} ms")
    return (*b[1], b[2])


def apart(w, h, within=12.):
    """degrees between the two sources on the axis, wherever they are within 12 dB of each other. 0 = in step"""
    r = w / h; k = abs(20 * np.log10(abs(r) + 1e-9)) <= within; return abs(np.degrees(np.angle(r[k]))) if k.any() else np.array([180.])


def late(f, w, h, fx):
    """ms the woofer arrives later than the horn at the crossover, filters included (fields and filters here are exp(-iwt))"""
    return float(np.interp(np.log(fx), np.log(f), np.gradient(np.unwrap(np.angle(w / h)), 2 * np.pi * f))) * 1e3


def textbook(s, fx, lo=None):
    """Linkwitz-Riley 24 dB per octave on both sides at the same corner, same level, sources in step. Nothing searched"""
    f = s["f"]; return np.conj(lr(f / fx, 4, "lp")), np.conj(lr(f / fx, 4, "hp")), f"horn LR4 {fx:.0f} Hz, woofer LR4 {fx:.0f} Hz, woofer +0.00 ms, +0.0 dB"


def ordinary(s, fx, lo=None, aligned=True):
    """aligned: both sources in step through the whole overlap, not only at one frequency"""
    f, a = s["f"], s["a"]; lo = lo or fx * .94; k = np.where(f >= lo, 1., .35) * (f >= min(fx * .7, lo)) * (f <= 2300); oct2 = (f >= 1.96 * fx) & (f <= 2.2 * fx); near = (f >= fx * .6) & (f <= fx * 1.7); b = None
    def make(p, nh, nw, pol): return np.conj(lr(f / 2 ** p[1], nw, "lp") * pol * 10 ** (p[3] / 20) * np.exp(-2j * np.pi * f * p[2] / 1e3)), np.conj(lr(f / 2 ** p[0], nh, "hp"))     # conj: filters are exp(+jwt), the stored fields exp(-iwt)
    def cost(p, *m):
        w, h = make(p, *m); v = 20 * np.log10(abs(w) / abs(h) + 1e-9); P = [s["H"][:, q] * h[:, None] + s["W"][:, q] * w[:, None] for q in (0, 1)]; loss = (20 * np.log10((abs(w) + abs(h)) / (abs(w + h) + 1e-9)))[near].max(); x = np.interp(np.log(fx), np.log(f), v)
        return (k * (error(s, P[1], 1) + .35 * error(s, P[0], 0))).sum() / k.sum() + 2 * max(0., loss - 2) + .75 * abs(x) * (abs(x) > .6) + .3 * max(0., (v[oct2].max() if oct2.any() else -20) + 20) + 6 * (max(0., abs(p[0] - np.log2(fx)) - .75) + max(0., abs(p[1] - np.log2(fx)) - .75)) + .5 * max(0., abs(p[3]) - 1.5) + ((.06 * np.maximum(apart(w, h) - 12, 0).mean() + 10 * max(0., abs(late(f, w, h, fx)) - .04)) if aligned else 0.)
    for m in ((2, 8, 1.), (2, 8, -1.), (4, 8, 1.), (4, 8, -1.), (4, 4, 1.), (4, 4, -1.)):
        for d in (-.4, .1): x = np.array([np.log2(fx), np.log2(fx), d, 0.]); y = minimize(cost, x, m, method="Nelder-Mead", options=dict(maxiter=170, xatol=1e-3, fatol=1e-3, initial_simplex=np.vstack([x] + [x + q for q in np.diag([.35, .35, .15, 2.])]))); b = min(b or (9e9,), (y.fun, tuple(y.x), m))
    p, m = b[1:]; return (*make(p, *m), f"horn LR{m[0]} {2 ** p[0]:.0f} Hz, woofer LR{m[1]} {2 ** p[1]:.0f} Hz, woofer {'-' if p[2] < 0 else '+'}{abs(p[2]):.2f} ms, {p[3]:+.1f} dB{', reversed' if m[2] < 0 else ''}")


def judge(s, w, h, lo, hi=4100.):
    f, a, i0 = s["f"], s["a"], s["i0"]; P = [s["H"][:, q] * h[:, None] + s["W"][:, q] * w[:, None] for q in (0, 1)]; b = (f >= lo * .999) & (f <= hi); n = (f >= lo * .75) & (f <= 2050); V, H = beam(s, P[1]), beam(s, P[0]); L = db(P[1], i0)
    return dict(V=error(s, P[1], 1)[(f >= lo * .999) & (f <= 2050)].mean(), H=error(s, P[0], 0)[(f >= lo * .999) & (f <= 2050)].mean(), v=V[b], h=H[b], v20=L[(f >= lo * .999) & (f <= 2050)][:, abs(a) <= 20.1].min(), all=V)


def text(j): return f"{j['v'].mean():3.0f} +-{j['v'].std():4.1f} ({j['v'].min():3.0f} to {j['v'].max():3.0f}), {j['V']:.2f} dB, at 20 deg {j['v20']:5.1f} dB | side {j['h'].mean():.0f} +-{j['h'].std():.1f}"


def job(q):
    how, path, fx, kw, lo = q; s = change(load(path), **kw); w, h, t = dict(free=free, ordinary=ordinary, matched=matched)[how](s, fx, lo); j = judge(s, w, h, lo or fx * .94); return q, s["n"], s["S"], s["size"], j, t, s["f"]


def covered(path):
    """does the horn hide the cone, seen from straight ahead? From the solver's own mesh"""
    z = zipfile.ZipFile(path); t = z.read(next(i for i in z.namelist() if i.endswith("case/mesh.msh"))).decode("latin1"); n = t.split("$Nodes")[1].split("$EndNodes")[0].split(); a = np.array(n[1:1 + 4 * int(n[0])], float).reshape(-1, 4); X = np.zeros((int(a[:, 0].max()) + 1, 3)); X[a[:, 0].astype(int)] = a[:, 1:]
    E = [list(map(int, l.split())) for l in t.split("$Elements")[1].split("$EndElements")[0].strip().split("\n")[1:]]; E = [(e[3], *e[3 + e[2]:6 + e[2]]) for e in E if e[1] == 2]; E = np.array(E); X *= 1e3 if abs(X).max() < 20 else 1.
    c = X[np.unique(E[E[:, 0] == 3][:, 1:])]; cy, r, face = (c[:, 1].min() + c[:, 1].max()) / 2, np.ptp(c[:, 1]) / 2, c[:, 2].max(); A = X[E[E[:, 0] < 3][:, 1:]]; A = A[A[:, :, 2].max(1) > face + 4]; u, v = np.meshgrid(np.linspace(0, r, 90), np.linspace(-r, r, 180) + cy); P = np.c_[u.ravel(), v.ravel()]; P = P[np.hypot(P[:, 0], P[:, 1] - cy) <= r]; hid = np.zeros(len(P), bool)
    for q in A[:, :, :2]:
        k = np.flatnonzero(np.all((P >= q.min(0)) & (P <= q.max(0)), 1) & ~hid); M = np.array([q[1] - q[0], q[2] - q[0]]).T
        if len(k) and abs(np.linalg.det(M)) > 1e-9: w = np.linalg.solve(M, (P[k] - q[0]).T); hid[k[(w > -1e-9).all(0) & (w.sum(0) < 1 + 1e-9)]] = True
    m = A.reshape(-1, 3); m = m[m[:, 1] > cy]; return 100 * hid.mean(), float((np.hypot(m[:, 0], m[:, 1] - cy) - r).min())


def load_curve(path): z = zipfile.ZipFile(path); q = np.load(io.BytesIO(z.read(next(i for i in z.namelist() if i.endswith("case/fields.npz"))))); f = q["freqs_hz"].astype(float); return f, 2 * np.pi * f * q["impedance"][:, 0, 0].imag / (1.21 * C)


if __name__ == "__main__":
    D = Path(sys.argv[1]); LT, B1, B1W, TEN = (str(D / f"{n}.zip") for n in ("place/spk_lt_load_12_280__0_full", "place/B1_12p_12_280__0_full", "step2/B1_12w", "step1/spk_long_S240")); FX = (500., 600., 700., 800., 850., 900., 1000., 1100.)
    Z = [str(p) for p in sorted(D.glob("*/*.zip")) if load(p)]; K = [(m, p, x, dict(S=S), 800.) for p, S in ((LT, 265.), (B1, 300.)) for m in ("matched", "ordinary", "free") for x in FX]; J = [("free", z, x, {}, None) for z in Z for x in (800., 900., 1000.)]
    G = [("free", p, x, dict(S=S), 800.) for p in (LT, B1W, TEN) for x in (800., 900., 1000.) for S in (220., 240., 255., 265., 280., 300., 320.)]; M = [("free", LT, x, dict(S=265., back=b), 800.) for x in (900., 1000.) for b in (-80., -40., 0., 40., 80.)]; N = [("free", B1, x, dict(S=143 * k + 156.5, k=k), 800.) for x in (900., 1000.) for k in (.8, .9, 1., 1.15, 1.3)]
    with Pool(4) as pool: O = pool.map(job, K + J + G + M + N, chunksize=1); V = pool.map(covered, [LT, B1W, TEN, str(D / "december/sloop_wrap054.zip"), str(D / "step2/B1_12p.zip"), B1])
    cut = np.cumsum([0, len(K), len(J), len(G), len(M), len(N)]); a, b, g, e, d = (O[i:j] for i, j in zip(cut[:-1], cut[1:]))
    for q, p, t in (("A", LT, "THE LEAD. Wrapped long-throat horn (487 x 301 x 247 mm) over a 12-inch, 265 mm, cone fully visible. 15 mm from the real solve at 280"), ("B", B1, "Horn B1, not wrapped (mouth 286 mm tall inside), over a 12-inch in the open at 300 mm. 20 mm from the real solve at 280")):
        print(f"{q}. {t}\n   Beam up and down, the SAME band for every crossover, 800 Hz to 4 kHz")
        for m in ("matched", "ordinary", "free"): print(f"  {m}"); [print(f"    cross {y[0][2]:4.0f} Hz: {text(y[4])}{'   ' + y[5] if y[5] else ''}") for y in a if y[0][0] == m and y[0][1] == p]
        print()
    print(f"C. All {len(Z)} real solves, nothing moved, free, from the crossover to 4 kHz")
    for x in (800., 900., 1000.): r = sorted((y for y in b if y[0][2] == x), key=lambda y: y[4]["v"].std()); w = [y[4]["v"].std() for y in r]; print(f"  cross {x:.0f} Hz: within +-4 degrees {sum(v <= 4 for v in w)} of {len(w)}, within +-5 {sum(v <= 5 for v in w)}, worst +-{max(w):.0f}"); [print(f"    {n:30s} {S:3.0f} mm, horn {'x'.join(map(str, z))}: {text(j)}") for _, n, S, z, j, _, _ in r[:6]]
    print("\nD. Distance first. Free. Wobble up and down in degrees (error in dB), 800 Hz to 4 kHz\n                                            " + "".join(f"{S:>14d}" for S in (220, 240, 255, 265, 280, 300, 320)) + "  mm")
    for p, t in ((LT, "long throat, wrapped, 12-inch, solved 280"), (B1W, "B1, wrapped, 12-inch, solved 250"), (TEN, "long throat, wrapped, 10-inch, solved 240")):
        for x in (800., 900., 1000.): print(f"  {t:42s} {x:4.0f} Hz" + "".join(f"  +-{y[4]['v'].std():3.1f} ({y[4]['V']:.2f})" for y in g if y[0][1] == p and y[0][2] == x))
    print("\nE. Fore and aft on the lead at 265 mm, free. Columns: woofer 80 and 40 mm forward, as solved, 40 and 80 mm back"); [print(f"  cross {x:.0f} Hz: " + " | ".join(f"{y[4]['V']:.2f} dB +-{y[4]['v'].std():.1f}" for y in e if y[0][2] == x)) for x in (900., 1000.)]
    print("\nF. An unwrapped horn made smaller or larger, 12-inch always in the open, 15 mm strip, free"); [print(f"  cross {y[0][2]:.0f} Hz, mouth {286 * y[0][3]['k']:.0f} mm tall, spacing {y[2]:.0f} mm ({y[2] / 343e3 * y[0][2]:.2f} wavelengths): {text(y[4])}") for y in d]
    print("\nG. Does the horn hide the cone, seen from the front? Solver meshes"); [print(f"  {t:52s} hidden {h:4.1f} %, nearest edge {c:+.0f} mm from the cone") for t, (h, c) in zip(("long throat wrapped, 12-inch at 280", "B1 wrapped, 12-inch at 250", "long throat wrapped, 10-inch at 240", "wrap054, 10-inch at 217", "B1 not wrapped, 12-inch at 250", "B1 not wrapped, 12-inch at 280"), V)]
    print("\nH. Throat resistance, 1.0 is fully loaded"); [print(f"  {t:12s} " + ", ".join(f"{x:.0f} Hz {y:.2f}" for x, y in zip(*load_curve(p)) if 480 <= x <= 1100)) for t, p in (("long throat", LT), ("B1", B1))]
    f = a[0][6]; k = (f >= 590) & (f <= 4100); print("\nI. Beam up and down, the lead at 265 mm, full degrees\n  Hz                  " + " ".join(f"{x:4.0f}" for x in f[k])); [print(f"  {y[0][0]:9s} {y[0][2]:4.0f} Hz   " + " ".join(f"{x:4.0f}" for x in y[4]["all"][k])) for y in a if y[0][1] == LT and y[0][2] in (850., 900., 1000.)]
