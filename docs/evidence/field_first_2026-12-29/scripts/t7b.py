"""Same starts, 'send the wave back' method; also started from the simple-wave result (A then B)"""
import sys; from back import *; from seeds import named; from concurrent.futures import ProcessPoolExecutor
def job(a):
    half, name, src, budget = a; S = .19 if half == 40 else .24
    p0 = named(half, S=S)[name] if src == 'B' else np.array(next(r for r in json.load(open(f"e3_{int(2*half)}.json")) if r['name'] == name)['p'])
    B = Back(half, bmax=.17 if half == 40 else .19); t = time.time(); p, H = B.fit(p0, n=30, budget=budget); return dict(half=half, name=name, src=src, p0=p0.tolist(), p=p.tolist(), cost=[float(h[0]) for h in H], solves=B.n, sec=time.time() - t, end=report(p, half))
if __name__ == "__main__":
    half = float(sys.argv[1]); src = sys.argv[2]; out = []
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(job, [(half, n, src, 48.) for n in ("cone", "hyperbola", "exponential", "pinched")]):
            out.append(r); f = np.array(r['end']['f']); hi = f >= 1550; b = np.array(r['end']['bw'])[hi]
            print(f"{2*half:.0f} deg {r['name']:12s} {src}: {b.mean():5.1f} +-{b.std():4.1f}  at 12.7k {b[-1]:.0f}  depth {1e3*r['end']['depth']:.0f} mouth {1e3*r['end']['mouth']:.0f} narrowest {1e3*r['end']['waist']:.1f} | cost {r['cost'][0]:.1f} -> {r['cost'][-1]:.2f} in {len(r['cost'])-1} steps, {r['solves']} solves, {r['sec']:.0f} s", flush=True)
    json.dump(out, open(f"e4_{int(2*half)}_{src}.json", "w"))
