"""How many different good horns are there, and does the start matter? Same score, same method, many starts."""
import sys; from back import *; from seeds import named; from concurrent.futures import ProcessPoolExecutor, as_completed
F6 = 1000 * 2 ** (np.arange(1, 12) / 3.)          # 1.26 .. 12.7 kHz, third octave; every result is re-checked at sixth octave
def smooth_up(p, K):                              # resample the angle law to K knobs
    n = len(p); u = np.linspace(0, 1, n); cs = CubicSpline(u, np.r_[p[1:], np.pi / 2], bc_type=((2, 0.), (1, 0.))); return np.r_[p[0], cs(np.linspace(0, 1, K + 1)[:-1])]
def run(p0, half, bmax, budget=40., q=2.5, freqs=F6, nfev=70, **kw):
    B = Back(half, freqs=freqs, bmax=bmax, ws=.25, q=q, **kw); memo = {}; t0 = time.time(); best = [np.inf, p0]
    def ev(p):
        key = p.tobytes()
        if key not in memo:
            memo.clear()
            if time.time() - t0 > budget: raise TimeoutError
            try: r, J, bw, Z = B.res(p, True)
            except TimeoutError: raise
            except Exception as e:
                if not np.isfinite(best[0]): raise
                r = None
            if r is None: r, J = np.full(ev.n, 30.), np.zeros((ev.n, len(p)))
            ev.n = len(r); memo[key] = (r, J); c = float(r @ r)
            if c < best[0]: best[:] = [c, p.copy()]
        return memo[key]
    ev.n = 1; lo = np.r_[.07, np.full(len(p0) - 1, -.8)]; hi = np.r_[.5, np.full(len(p0) - 1, 1.95)]
    try: least_squares(lambda p: ev(p)[0], np.clip(p0, lo + 1e-3, hi - 1e-3), jac=lambda p: ev(p)[1], bounds=(lo, hi), x_scale=np.r_[.03, np.full(len(p0) - 1, .15)], max_nfev=nfev, ftol=2e-4, xtol=1e-5)
    except TimeoutError: pass
    return best[1], best[0], B.n
def random_start(seed, K, half, bmax):
    g = np.random.default_rng(seed)
    while True:
        S = g.uniform(.12, .3); a = np.r_[g.uniform(-15, 35), g.uniform(-5, 45), g.uniform(5, half + 15), g.uniform(15, half + 25), g.uniform(half - 10, 80)]
        p = smooth_up(np.r_[S, np.radians(a)], K); W, _ = wall_from(p)
        if .012 < W[:, 0].min() and .08 < W[-1, 0] < bmax * 1.05 and -W[0, 1] > .05: return p
def job(a):
    tag, p0, half, bmax, budget = a; t = time.time(); p, c, n = run(np.array(p0), half, bmax, budget); return dict(tag=tag, half=half, p0=list(map(float, p0)), p=p.tolist(), cost=c, solves=n, sec=time.time() - t, end=report(p, half))
def line(r):
    f = np.array(r['end']['f']); b = np.array(r['end']['bw'])[f >= 1550]; return f"{r['tag']:16s} cost {r['cost']:6.2f}  {b.mean():5.1f} +-{b.std():4.1f}  12.7k {b[-1]:.0f}  depth {1e3*r['end']['depth']:.0f} mouth {1e3*r['end']['mouth']:.0f} narrowest {1e3*r['end']['waist']:.1f}  load min {min(r['end']['Zr']):.2f}  {r['solves']} solves {r['sec']:.0f} s"
if __name__ == "__main__":
    half, K, lo, hi, budget = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]); bmax = .17 if half == 40 else .19; jobs = []
    if lo == 0:
        jobs += [(n, smooth_up(p, K), half, bmax, budget) for n, p in named(half, S=.19 if half == 40 else .24).items()]
        try: jobs += [('wave_' + r['name'], smooth_up(np.array(r['p']), K), half, bmax, budget) for r in json.load(open(f"e3_{int(2*half)}.json"))]
        except FileNotFoundError: pass
    jobs += [(f"random{i}", random_start(i, K, half, bmax), half, bmax, budget) for i in range(lo, hi)]; out = []
    with ProcessPoolExecutor(4) as ex:
        for fu in as_completed([ex.submit(job, j) for j in jobs]):
            try: r = fu.result(); out.append(r); print(line(r), flush=True)
            except Exception as e: print("failed:", str(e)[:80], flush=True)
    json.dump(out, open(f"land_{int(2*half)}_{K}_{lo}.json", "w"))
