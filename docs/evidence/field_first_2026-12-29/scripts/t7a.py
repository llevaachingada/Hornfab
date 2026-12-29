"""E3: ONE wall for seven frequencies by the simple-wave fit (no solver in the loop), then FEM check"""
import sys; from wavefit import *; from back import report; from seeds import named; from concurrent.futures import ProcessPoolExecutor
FF = np.array([1300, 2000, 3150, 5000, 7100, 9500, 12699.])
def job(a):
    half, name = a; S = .19 if half == 40 else .24; p0 = named(half, S=S)[name]; F = Fit(FF, half, extra=30, zc=-.03, w_wall=2., w_beam=1.2, w_smooth=.03, bmax=.17 if half == 40 else .19); t = time.time()
    p, hist = F.fit(p0, n=20, budget=42.); W, ang = wall_from(p); lk = [F.inner(W, ang, i, 4)[1]['leak'] for i in range(len(FF))]; R0, R = report(p0, half), report(p, half)
    return dict(half=half, name=name, p0=p0.tolist(), p=p.tolist(), hist=hist, leak=lk, sec=time.time() - t, start=R0, end=R)
if __name__ == "__main__":
    half = float(sys.argv[1]); out = []
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(job, [(half, n) for n in ("cone", "hyperbola", "exponential", "pinched")]):
            out.append(r); f = np.array(r['end']['f']); hi = f >= 1550
            for tag in ('start', 'end'):
                b = np.array(r[tag]['bw'])[hi]; print(f"{2*r['half']:.0f} deg {r['name']:12s} {tag:5s}: {b.mean():5.1f} +-{b.std():4.1f}  at 12.7k {b[-1]:.0f}  depth {1e3*r[tag]['depth']:.0f} mouth {1e3*r[tag]['mouth']:.0f} narrowest {1e3*r[tag]['waist']:.1f}", "| leak % " + str((100*np.array(r['leak'])).round(1).tolist()) + f" {r['sec']:.0f} s" if tag == 'end' else "", flush=True)
    json.dump(out, open(f"e3_{int(2*half)}.json", "w"))
