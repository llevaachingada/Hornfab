"""One cut through a rippled passage of real thickness (his 7.2, but with our sizes). Plane wave in, rho-c out, straight leads. CPU.
Question: how much path does a ripple really add when the gap is not thin, and how much does it reflect?
Columns: gap, ripple length L, height A, number, tightest centre-line radius, wanted extra path, then per frequency: share of the wanted path delivered, reflection dB.
Usage: thick_ripple.py gap L ratio [n]   (mm, mm, path over length)"""
import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
from sheet import *


def run(t, L, ratio, n=3, F=(2000, 4000, 8000, 12700, 16000, 20000), lead=30e-3):
    A = L * sine_height(ratio); q = np.linspace(0, 2 * lead + n * L, 1601); s = np.clip((q - lead) / (n * L), 0, 1)
    y = A * (1 - np.cos(2 * np.pi * n * s)); d = np.r_[0, np.cumsum(np.hypot(np.diff(q), np.diff(y)))]; extra = d[-1] - q[-1]                    # starts and ends flat; same curvature as the sine
    k = np.abs(np.gradient(np.gradient(y, q), q)) / (1 + np.gradient(y, q) ** 2) ** 1.5; dy = np.gradient(y, q); m = np.hypot(1, dy); o = np.linspace(-.5, .5, 21) * t
    X = np.array([q[:, None] - (dy / m)[:, None] * o, y[:, None] + (1 / m)[:, None] * o, np.zeros((len(q), 21))])
    S = Sheet(X, na=int(max(200, (q[-1]) / 6e-4)), nb=6); w = lambda v, w: np.sqrt(S._metric(w.x)[2]) * v; ww = lambda u, v, w: np.sqrt(S._metric(w.x)[2]) * u * v
    bi, bo = (fem.FacetBasis(S.m, S.e, facets=S.fac[z], intorder=4) for z in ('inlet', 'outlet')); Li, Lo = fem.LinearForm(w).assemble(bi), fem.LinearForm(w).assemble(bo)
    Bi, Bo = fem.BilinearForm(ww).assemble(bi).tocsc(), fem.BilinearForm(ww).assemble(bo).tocsc(); out = []
    for fr in F:
        kk = 2 * np.pi * fr / C; p = splu((S.K - kk * kk * S.M + 1j * kk * (Bi + Bo)).tocsc()).solve(2j * kk * Li.astype(complex)); T, R = (Lo @ p) / t, (Li @ p) / t - 1
        turn = np.angle(T * np.exp(1j * kk * (q[-1] + extra))); out.append((1 - turn / kk / extra, 20 * np.log10(abs(R) + 1e-9)))                # phase against the full centre-line path
    if 1 / k.max() < t / 2: raise SystemExit('gap %.1f L %.0f ratio %.2f: radius %.1f mm is under half the gap, the inner wall folds over itself' % (t * 1e3, L * 1e3, ratio, 1e3 / k.max()))
    return dict(gap=t * 1e3, L=L * 1e3, A=A * 1e3, n=n, radius=1e3 / k.max(), extra=extra * 1e3, got=np.array(out))


if __name__ == '__main__':
    a = [float(x) for x in sys.argv[1:]]; r = run(a[0] * 1e-3, a[1] * 1e-3, a[2], int(a[3]) if len(a) > 3 else 3); g = r['got']
    print('gap %.1f  L %.0f  A %.2f  n %d  radius %.1f  extra path %.2f mm | share delivered %s | reflection dB %s' % (r['gap'], r['L'], r['A'], r['n'], r['radius'], r['extra'], ' '.join('%.2f' % x for x in g[:, 0]), ' '.join('%.0f' % x for x in g[:, 1])), flush=True)
