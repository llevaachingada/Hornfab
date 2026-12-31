"""Step 7.3 and 7.4 of the dissertation: give the rippled sheet a real gap and solve the wave equation in 3D. Interior only, CPU.
The gap is laid half to each side of the sheet along its normal. Even push at the inlet, plain rho-c at the outlet, as he did.
thick_part.py NAME D H L fan push belly wing lead n gap_mm [area] [over] [warp] [fine]    area=1: gap follows his area step, 0: even gap; n=0: no ripples; over, warp: see sheet.py; fine or fine121: 40 or that many frequencies, prints the worst ones"""
import sys, time; sys.path.insert(0, __file__.rsplit('/', 1)[0])
from sheet import *


def solid(S, gap, F, nc=2, na=None, nb=20):
    """gap: base gap in metres; the sheet's own h (relative) scales it. Returns level range dB and path range mm over the whole outlet face."""
    na = na or 90; m = fem.MeshHex.init_tensor(np.linspace(0, 1, na + 1), np.linspace(0, 1, nb + 1), np.linspace(-.5, .5, nc + 1)); a, b, c = m.p
    ev = lambda **k: np.array([f.ev(a, b, **k) for f in S.S])
    Ta, Tb = ev(dx=1), ev(dy=1); N = np.cross(Ta, Tb, axis=0); N /= np.linalg.norm(N, axis=0); h = gap * (S.h.ev(a, b) if S.h else 1.)
    M = fem.MeshHex(ev() + c * h * N, m.t); B = fem.Basis(M, fem.ElementHex2(), intorder=3); J = fem.MappingIsoparametric(M, fem.ElementHex1()).detDF(np.array([[.5], [.5], [.5]]))
    if J.min() <= 0 < J.max(): raise SystemExit('folded: the gap is too thick for this ripple')
    f0, f1 = m.facets_satisfying(lambda q: q[0] < 1e-9), m.facets_satisfying(lambda q: q[0] > 1 - 1e-9); bi, bo = (fem.FacetBasis(M, fem.ElementHex2(), facets=q, intorder=3) for q in (f0, f1))
    K = fem.BilinearForm(lambda u, v, w: (u.grad * v.grad).sum(0)).assemble(B).tocsc(); Q = fem.BilinearForm(lambda u, v, w: u * v).assemble(B).tocsc()
    Bo = fem.BilinearForm(lambda u, v, w: u * v).assemble(bo).tocsc(); Li = fem.LinearForm(lambda v, w: v).assemble(bi); out = []
    for f in F:
        k = 2 * np.pi * f / C; p = splu((K - k * k * Q + 1j * k * Bo).tocsc(), permc_spec='MMD_AT_PLUS_A', options=dict(SymmetricMode=True)).solve(1j * k * Li.astype(complex)); q = np.asarray(bo.interpolate(p.real)) + 1j * np.asarray(bo.interpolate(p.imag)); q = q.ravel()                 # read at the points of the outlet face
        L = 20 * np.log10(np.abs(q)); ph = np.angle(q / q.mean()); z = (Li @ p) / Li.sum(); out.append((np.ptp(L), np.ptp(ph) / k * 1e3, z.real, z.imag))
    return np.array(out), int(B.N)


if __name__ == '__main__':
    t0 = time.time(); nm = sys.argv[1]; D, H, L, fan, push, be, wi, le = [float(q) for q in sys.argv[2:10]]; n, g = int(sys.argv[10]), float(sys.argv[11]) * 1e-3; area = len(sys.argv) < 13 or sys.argv[12] == '1'; mm = 1e-3; ov = float(sys.argv[13]) if len(sys.argv) > 13 else 1.; wp = float(sys.argv[14]) if len(sys.argv) > 14 else 0.
    F = np.array([2000, 4000, 6300, 8000, 10000, 11300, 12700, 14300, 16000., 20000]); S = Sheet(ring_to_slot(D * mm, H * mm, L * mm, fan=fan, push=push, belly=be * mm, wing=wi * mm, lead=le * mm))
    if n: S, i = S.ripple(n, gap='smooth' if area else None, over=ov, warp=wp)
    if sys.argv[-1].startswith('fine'):
        F = np.geomspace(2000, 20000, int(sys.argv[-1][4:] or 40)); o, N = solid(S, g, F, na=max(60, 16 * n), nb=16); m = F < 16100; w = np.argsort(-o[:, 0])[:4]
        print('%-16s gap %.1f n%d area%d over %.2f warp %+.1f | to 16k: worst %.1f dB, half of all below %.1f dB, path error %.1f mm | to 20k: %.1f dB, %.1f mm | worst spots %s | lowest load %.2f at %.1f kHz | %d frequencies' % (nm, g * 1e3, n, area, ov, wp, o[m, 0].max(), np.median(o[m, 0]), o[m, 1].max(), o[:, 0].max(), o[:, 1].max(), ', '.join('%.1f dB at %.1f kHz' % (o[q, 0], F[q] / 1e3) for q in w), o[:, 2].min(), F[o[:, 2].argmin()] / 1e3, len(F))); sys.exit()
    o, N = solid(S, g, F, na=max(60, 16 * n)); print('%-24s gap %.1f n%d area%d over %.2f warp %+.2f | to 16k: %.1f dB, %.1f mm | dB %s | mm %s | load %s | %d unknowns %.0f s' % (nm, g * 1e3, n, area, ov, wp, o[:-1, 0].max(), o[:-1, 1].max(), ' '.join('%.1f' % q for q in o[:, 0]), ' '.join('%.1f' % q for q in o[:, 1]), ' '.join('%.2f%+.2fj' % tuple(q) for q in o[:, 2:]), N, time.time() - t0), flush=True)
