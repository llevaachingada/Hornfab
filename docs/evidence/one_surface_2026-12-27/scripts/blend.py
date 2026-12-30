"""The handover between horn and woofer, 250 Hz to 4 kHz: how evenly the two beams become one, and the filter that does it best. Research measure, NOT the scoring in force; compare only shapes read by this same file.
blend.py DIR [DIR ...]      DIR = a shape folder from speaker.py (bands low and mid)
Goal in words: from the crossover up ONE constant angle in each plane, below it the beam may only open up smoothly; no pinch, no bulge, no tilt.
  up_V, up_H   how much the beam width moves about its own mean from the crossover to 4 kHz (degrees rms)
  low_V, low_H below the crossover: distance from the nearest curve that only gets narrower with frequency, 300 Hz up to the crossover (degrees rms)
  tilt         half the difference between the upper and lower beam edge, 500 Hz to 2 kHz (degrees rms)
  mean_V, mean_H   beam width, mean from the crossover to 4 kHz
All widths at -6 dB re the axis, full angle. One filter per shape: slopes LR2 / LR4 / LR8, two corners, delay, level, polarity, as in final220.py; the acoustic crossing is held within 6 % of the target."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np; from scipy.optimize import differential_evolution, minimize
ORD = {"LR2": 2, "LR4": 4, "LR8": 8}; SLOPES = [(a, b, q) for a in ("LR2", "LR4", "LR8") for b in ("LR2", "LR4", "LR8") for q in (1., -1.)]
WEIGHTS = dict(up_V=1., up_H=1., low_V=.3, low_H=.3, tilt=.5, angle=.5, loss=3., dip=2.)
def lr(f, fc, n, kind):
    """Linkwitz-Riley of order n: a Butterworth of half the order, squared"""
    m = n//2; s = 1j*np.asarray(f, float)/fc; k = np.arange(1, m+1); p = np.exp(1j*np.pi*(2*k+m-1)/(2*m)); d = np.prod(s[:, None]-p, axis=1); return ((s**m if kind == "hp" else 1.)/d)**2
class Shape:
    """horn and woofer fields of one shape up to 4 kHz, on a dense log grid (magnitude and unwrapped phase interpolated), causal phase"""
    def __init__(s, d, lo=250., hi=4000., per_oct=24):
        import judge as J; F = J.fields(Path(d)); k = F["f"] <= hi+1; f = F["f"][k]; s.name = Path(d).name; s.raw = F; s.f = np.geomspace(lo, hi, int(per_oct*np.log2(hi/lo))+1); s.a = F["a"]; s.i0 = int(np.argmin(abs(s.a))); g, x = np.log(s.f), np.log(f); P = F["p"][k].conj()
        r = np.array([np.exp(-2j*np.pi*q*10./343.) for q in f])[:, None]                      # take the 10 m travel out before interpolating the phase
        def dense(c): c = c/r; m = np.log(abs(c)+1e-30); u = np.unwrap(np.angle(c), axis=0); return np.stack([np.exp(np.interp(g, x, m[:, i])+1j*np.interp(g, x, u[:, i])) for i in range(c.shape[1])], 1)
        s.H = [dense(P[:, 0, j]) for j in (0, 1)]; s.W = [dense(P[:, 1, j]) for j in (0, 1)]; s.z = F["z"][k]; s.fs = f
    def total(s, p):
        """[H plane, V plane] of the sum, one filter; both channels levelled at p['fref'] on the axis, then gain on the horn"""
        n = int(np.argmin(abs(s.f-p["fref"]))); h = lr(s.f, p["fh"], ORD[p["sh"]], "hp")*10**(p["gain"]/20)/abs(s.H[0][n, s.i0]); w = lr(s.f, p["fw"], ORD[p["sw"]], "lp")*p["pol"]*np.exp(-2j*np.pi*s.f*p["delay"]*1e-3)/abs(s.W[0][n, s.i0]); return [s.H[j]*h[:, None] for j in (0, 1)], [s.W[j]*w[:, None] for j in (0, 1)]
def edges(a, L, drop=6.):
    """angle where the level first falls `drop` below the axis: (down or left, up or right), positive degrees, 90 if never. L = level (n_f, n_angle) in dB re the axis"""
    o = []
    for side in (-1, 1):
        k = np.flatnonzero(a*side >= -1e-9); k = k[np.argsort(abs(a[k]))]; x, y = abs(a[k]), L[:, k]; m = y < -drop; j = np.where(m.any(1), m.argmax(1), 0); i = np.arange(len(L)); y1, y0 = y[i, j], y[i, np.maximum(j-1, 0)]; t = np.where(j > 0, (y0+drop)/np.where(abs(y0-y1) < 1e-9, 1e-9, y0-y1), 0); o.append(np.where(j > 0, x[np.maximum(j-1, 0)]+t*(x[j]-x[np.maximum(j-1, 0)]), 90.))
    return o
def only_narrower(y):
    """nearest curve that never gets wider (pool adjacent violators)"""
    v, w = [], []
    for q in y:
        v.append(float(q)); w.append(1.)
        while len(v) > 1 and v[-2] < v[-1]: a = (v[-2]*w[-2]+v[-1]*w[-1])/(w[-2]+w[-1]); n = w[-2]+w[-1]; v[-2:], w[-2:] = [a], [n]
    return np.concatenate([np.full(int(n), a) for a, n in zip(v, w)])
def reading(s, p, fx):
    """all parts of the measure for one filter"""
    h, w = s.total(p); f = s.f; up = f >= fx*.999; lo = (f >= 300) & (f <= fx*1.001); rms = lambda x: float(np.sqrt(np.mean(x**2))); o = {}
    for j, q in enumerate("HV"):
        t = h[j]+w[j]; L = 20*np.log10(abs(t)/abs(t[:, [s.i0]])+1e-9); d, u = edges(s.a, L); W = d+u; m = float(W[up].mean()); o["up_"+q] = float(W[up].std()); o["mean_"+q] = m; o["low_"+q] = rms(W[lo]-only_narrower(W[lo])); o["width_"+q] = W
        if q == "V": k = (f >= 500) & (f <= 2000); o["tilt"] = rms((u-d)[k]/2); o["edge_up"], o["edge_down"] = u, d; z = abs(s.a) <= 20.01; b = (f >= fx/2) & (f <= 2*fx); o["dip20"] = float(-L[b][:, z].min())
    a, b = abs(h[0][:, s.i0]), abs(w[0][:, s.i0]); t = abs(h[0][:, s.i0]+w[0][:, s.i0]); k = (f >= fx/1.6) & (f <= fx*1.6); o["loss"] = float((10*np.log10((a**2+b**2)/t**2))[k].max()); r = 20*np.log10(a/b); c = np.flatnonzero((r[:-1] < 0) & (r[1:] >= 0)); o["fx"] = float(f[c[np.argmin(abs(np.log(f[c]/fx)))]]) if len(c) else np.nan; o["crossings"] = len(c); o["on_axis"] = 20*np.log10(t); return o
def cost(o, fx, W=WEIGHTS):
    if not np.isfinite(o["fx"]): return 200.
    ang = max(45-o["mean_V"], o["mean_V"]-55, 0)+max(75-o["mean_H"], o["mean_H"]-85, 0); return W["up_V"]*o["up_V"]+W["up_H"]*o["up_H"]+W["low_V"]*o["low_V"]+W["low_H"]*o["low_H"]+W["tilt"]*o["tilt"]+W["angle"]*ang+W["loss"]*max(0., o["loss"]-3.)+W["dip"]*max(0., o["dip20"]-6.)+60*max(0., abs(np.log2(o["fx"]/fx))-.084)+5*(o["crossings"] != 1)
PROTECT = True
def protect(p, f0=700., n0=2):
    """dB by which the horn's high-pass lets more bass through than the driver's maker allows: HF1440, 700 Hz at 12 dB per octave (data sheet read 2026-12-29)"""
    f = np.array([350., 500.]); d = lambda c, n: 20*np.log10(abs(lr(f, c, n, "hp"))); return float(np.maximum(d(p["fh"], ORD[p["sh"]])-d(f0, n0), 0).max()) if PROTECT else 0.
def best(s, fx, slopes=SLOPES, seed=3, fh=(.7, 2.), fw=(.6, 1.9)):
    """filter with the lowest cost over all slope pairs"""
    i = int(np.argmin(abs(s.f-fx))); ph = lambda C: np.gradient(np.unwrap(np.angle(C[0][:, s.i0])), s.f)[i]/(-2*np.pi)*1e3; tau = ph(s.H)-ph(s.W); T = 1000/fx; R = []
    for sl in slopes:
        mk = lambda x: dict(fh=x[2], fw=x[3], sh=sl[0], sw=sl[1], pol=sl[2], fref=fx, delay=x[0], gain=x[1]); bnd = [(tau-.6*T, tau+.6*T), (-10, 10), (fh[0]*fx, fh[1]*fx), (fw[0]*fx, fw[1]*fx)]; fun = lambda x: cost(reading(s, mk(x), fx), fx)+4*protect(mk(x))+100*sum(max(a-v, v-b, 0)/(b-a) for v, (a, b) in zip(x, bnd)); r = differential_evolution(fun, bnd, seed=seed, popsize=8, maxiter=45, tol=1e-5, init="sobol", polish=False); q = minimize(fun, r.x, method="Nelder-Mead", options=dict(maxiter=300, xatol=1e-4, fatol=1e-4)); x = q.x if q.fun < r.fun else r.x; R.append((float(min(q.fun, r.fun)), {k: (v if isinstance(v, str) else float(v)) for k, v in mk(x).items()}))
    return sorted(R, key=lambda r: r[0])
def job(a):
    global PROTECT; d, fx, sl, PROTECT = a; s = Shape(d); return d, fx, best(s, fx, [sl])[0]
def line(n, c, o, p): return f"{n:16s} cost {c:5.1f} | V {o['mean_V']:.0f} +-{o['up_V']:.1f}, below {o['low_V']:.1f}, tilt {o['tilt']:.1f} | H {o['mean_H']:.0f} +-{o['up_H']:.1f}, below {o['low_H']:.1f} | dip {o['dip20']:.1f} loss {o['loss']:.1f} | fx {o['fx']:.0f} {p['sh']} {p['fh']:.0f} / {p['sw']} {p['fw']:.0f} pol {p['pol']:+.0f} delay {p['delay']:.2f} gain {p['gain']:.1f}"
if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor; D = [x for x in sys.argv[1:] if not x.startswith("--")]; fxs = next(([float(v) for v in x[5:].split(",")] for x in sys.argv if x.startswith("--fx=")), [825.])
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(job, [(d, fx, sl, "--free-driver" not in sys.argv) for d in D for fx in fxs for sl in SLOPES]))
    for d in D: c, p, fx = min((r[0], r[1], q) for x, q, r in R if x == d); s = Shape(d); o = reading(s, p, fx); print(line(s.name, c, o, p), flush=True); (Path(d)/"blend.json").write_text(json.dumps(dict(cost=c, fx_target=fx, filter=p, **{k: (v.round(2).tolist() if isinstance(v, np.ndarray) else v) for k, v in o.items()}, f=s.f.round(1).tolist())))
