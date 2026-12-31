"""E2: one frequency at a time, 80 deg target. Fit waves + wall jointly, then hand the wall to the independent solver."""
import sys
from wavefit import *
from concurrent.futures import ProcessPoolExecutor
def job(a):
    f, half, S, start = a; F = Fit([f], half, extra=36, zc=-.02, w_wall=2., w_beam=1.5, w_smooth=.02, bmax=.2); p0 = np.r_[S, np.radians(start)]; t = time.time()
    p, hist = F.fit(p0, n=30, budget=35.); W0, _ = wall_from(p0); W, ang = wall_from(p); e, o = F.inner(W, ang, 0, 4)
    h, O, bw, Z = check(W, [f]); _, _, bw0, _ = check(W0, [f]); D = O[0]['D']; m = TH <= np.radians(50); tgt = -6.0206 * (TH / np.radians(half)) ** 2.5; err = 20 * np.log10(np.abs(D / D[0])) - tgt
    return dict(f=f, start=start, bw0=float(bw0[0]), bw=float(bw[0]), wish=o['leak'], join=o['hard'], fem_err=float(np.abs(err[m]).max()), depth=float(-W[0, 1]), mouth=float(W[-1, 0]), waist=float(W[:, 0].min()), sec=time.time() - t, its=len(hist), p=p.tolist())
if __name__ == "__main__":
    jobs = [(1500, 40, .24, [5, 20, 30, 36, 44, 64]), (4000, 40, .17, [5, 15, 25, 32, 42, 62]), (8000, 40, .17, [5, 15, 25, 32, 42, 62]), (12699, 40, .17, [5, 15, 25, 32, 42, 62])]
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(job, jobs):
            print(f"{r['f']:6d} Hz  start {r['bw0']:5.1f} deg -> solver says {r['bw']:5.1f} deg (want 80) | leak left {100*r['wish']:4.1f}% join {100*r['join']:.1f}% | worst beam error to 50 deg {r['fem_err']:.2f} dB | depth {1e3*r['depth']:.0f} mouth dia {2e3*r['mouth']:.0f} narrowest dia {2e3*r['waist']:.1f} mm | {r['its']} steps {r['sec']:.0f} s", flush=True)
            json.dump(r, open(f"e2_{r['f']}.json", "w"))
