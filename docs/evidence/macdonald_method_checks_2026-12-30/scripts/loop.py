"""The repeat loop of the 2023 paper (AES Express Paper 146, Figure 3), on the thin sheet: solve steady flow, correct ripple height and gap, again.
How the correction is averaged is not in the paper. Here: over one ripple length, so the loop does not fight the ripple's own flanks.
loop.py bend [rounds]      his in-plane bend, Figures 4 and 6 (sizes read off Figure 4: half sine 189 x 30 mm, 60 mm wide, 6 ripples)
loop.py ours N [rounds] [lead]    our sizing example with N ripples: ring 40, slot 95 mm on a 50 degree arc, depth 85; lead: straight run-in and run-out, mm"""
import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
from sheet import *
mm = 1e-3


def along(q, m):                                                        # running mean over m steps along the way, ends kept honest by reflection
    m |= 1; p = np.pad(q, ((m // 2, m // 2), (0, 0)), 'reflect'); c = np.cumsum(np.vstack([np.zeros(q.shape[1]), p]), 0); return (c[m:] - c[:-m]) / m


def steep(S, a, b):                                                     # steepness and u at the design points of the sheet
    u = S._laplace('inlet', 'outlet'); M = lambda x: S._metric(x); f = lambda w_, w: (lambda q, G: np.sqrt(np.maximum((G[2] * q.grad[0]**2 - 2 * G[1] * q.grad[0] * q.grad[1] + G[0] * q.grad[1]**2) / (G[0] * G[2] - G[1]**2), 0)))(w['u'], M(w.x)) * w_
    g = splu(fem.BilinearForm(lambda p, q, w: p * q).assemble(S.B).tocsc()).solve(fem.LinearForm(f).assemble(S.B, u=S.B.interpolate(u))); A, B = np.meshgrid(a, b, indexing='ij'); P = S.B.probes(np.array([A.ravel(), B.ravel()])); return (P @ g).reshape(A.shape), (P @ u).reshape(A.shape)


def loop(S, n, rounds, offset=.01, trim=True):
    """Yields (round, sheet, error of stretch, error of area) for the smooth sheet and after every correction."""
    f = S.fronts(); X = f['X']; na, nb = X.shape[1:]; a, b = np.linspace(0, 1, na), np.linspace(0, 1, nb); Ta, Tb = np.gradient(X, axis=1), np.gradient(X, axis=2); N = np.cross(Ta, Tb, axis=0); N /= np.linalg.norm(N, axis=0)
    loc = f['sn'] * f['need'] / n; ph = np.sin(2 * np.pi * n * a)[:, None]; m = (na - 1) // n; ratio = 1 / (f['sn'] - offset); h = np.ones((na, nb)); w = (f['width'] / f['width'][0])[:, None]
    e = lambda q: float(((q / q.mean(1, keepdims=True) - 1) ** 2).mean()); yield 1, S, e(f['sn']), e(f['af']), dict(h=h, ratio=ratio * 0 + 1)
    if trim: h = w / f['af']
    for r in range(2, rounds + 1):
        P = Sheet(X + (loc * sine_height(ratio) * ph)[None] * N, h=h, na=max(90, 14 * n)); g, u = steep(P, a, b); yield r, P, e(1 / along(1 / g, m)), e(along(1 / g, m) * 0 + along(1 / g, m) / 1), dict(h=h, ratio=ratio)
        way = along(1 / g, m); short = way / way.max(1, keepdims=True); ratio = np.maximum(ratio / short, 1); ratio = 1 + (ratio - 1) - (ratio.min(1, keepdims=True) - 1) + offset
        if trim: tube = along(1 / g, m); h = h * np.clip((tube.mean(1, keepdims=True) / tube) ** .5, .8, 1.25)


if __name__ == '__main__':
    k = sys.argv[1]
    if k == 'bend': S, n, R = Sheet(strip(lambda t: (.189 * t, .03 * np.sin(np.pi * t)), .06)), 6, int(sys.argv[2]) if len(sys.argv) > 2 else 5
    else: le = float(sys.argv[4]) if len(sys.argv) > 4 else 0.; S, n, R = Sheet(ring_to_slot(40 * mm, 95 * mm, 85 * mm, fan=25, push=.22, belly=2.4 * mm, wing=-2.5 * mm, lead=le * mm), na=120), int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 6; k += ' lead %.0f' % le
    F = np.geomspace(2000, 20000, 60); e0 = None
    for r, P, es, ea, d in loop(S, n, R): e0 = e0 or es; o = P.wave(F); m = F < 16100; print('%s n%d round %d | stretch error %.1f dB | to 16k worst %.1f dB, middle %.2f dB, path %.1f mm | to 20k %.1f dB | gap %.2f to %.2f, path ratio up to %.2f' % (k, n, r, 10 * np.log10(es / e0), o[m, 0].max(), np.median(o[m, 0]), o[m, 1].max(), o[:, 0].max(), d['h'].min(), d['h'].max(), d['ratio'].max()), flush=True)
