"""Release rule: at frequency f the beam edge leaves the wall where the wall has opened past the angle a slot of that width spreads to by itself.
 half angle = wall angle at the half-width w where  wall_angle(w) = asin(c * lambda / w).   Test on the solved pool, per plane."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np
from shape_study import R, FQ
L = 343000./FQ
def wall(P): k = int(P[:, 0].argmax()); z, r = P[:k+1, 0], P[:k+1, 1]; zz = np.arange(0, z[-1], .5); rr = np.interp(zz, z, r); rr = np.convolve(np.pad(rr, 3, mode="edge"), np.ones(7)/7, "valid"); return zz, rr, np.degrees(np.arctan(np.gradient(rr, zz)))
def release(P, c, f=None):
    """full angle per frequency, and the half-width where it lets go"""
    z, r, t = wall(P); w = int(r[:max(3, int(len(r)*.7))].argmin()); r, t = r[w:], t[w:]; lam = L if f is None else 343000./np.asarray(f, float); o, wd = [], []
    for l in lam:
        n = np.degrees(np.arcsin(np.clip(c*l/r, 0, 1))); d = t-n; k = np.flatnonzero(d >= 0)
        if not len(k): o.append(2*n[-1]); wd.append(r[-1]); continue
        k = k[0]; q = 0. if k == 0 else d[k-1]/(d[k-1]-d[k]); o.append(2*(n[k] if k == 0 else n[k-1]+q*(n[k]-n[k-1]))); wd.append(r[k])
    return np.array(o), np.array(wd)
if __name__ == "__main__":
    D = np.load(R/"data/shape_study/pool.npz"); P, H, V, pool = D["P"], D["H"], D["V"], D["pool"]; i = [list(FQ).index(x) for x in (4000, 6300, 8000, 10000, 12700, 16000)]
    for nm, Y, j in (("H", H, 0), ("V", V, -1)):
        for c in (.3, .38, .46, .55, .65):
            X = np.array([release(p[j], c)[0] for p in P]); s = []
            for k in i:
                m = np.isfinite(Y[:, k]); s.append(f"{FQ[k]/1000:g}k n{m.sum()} r{np.corrcoef(X[m, k], Y[m, k])[0, 1]:.2f} bias{np.mean(X[m, k]-Y[m, k]):+.0f} rms{np.std(X[m, k]-Y[m, k]):.0f}" if m.sum() > 8 else "-")
            print(nm, "c", c, " | ".join(s))
    for p in set(pool): m = pool == p; print(p, m.sum(), "H", np.nanmedian(H[m][:, i], 0).round(), "V", np.nanmedian(V[m][:, i], 0).round(), "waist", np.round([np.min(q[0][:60, 1]) for q in P[m]][:6], 1))
