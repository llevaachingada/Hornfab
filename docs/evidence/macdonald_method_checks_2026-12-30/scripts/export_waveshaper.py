"""Writes the smooth and the rippled waveshaper sheet of the sizing example, with the wave on them, for render_waveshaper.py.
export_waveshaper.py OUT.npz [kHz]    ring 40, slot 95 along a 50 degree arc, depth 85, 5 ripples, 4 mm gap"""
import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
from sheet import *
mm = 1e-3; f0 = float(sys.argv[2]) * 1e3 if len(sys.argv) > 2 else 12700.; S = Sheet(ring_to_slot(40 * mm, 95 * mm, 85 * mm, fan=25, push=.22, belly=2.4 * mm, wing=-2.5 * mm)); R, i = S.ripple(5, gap='smooth'); out = {}
a, b = np.linspace(0, 1, 241), np.linspace(0, 1, 91); A, B = np.meshgrid(a, b, indexing='ij'); k = 2 * np.pi * f0 / C
for nm, s in (('smooth', S), ('rippled', R)):
    X = np.array([q(a, b) for q in s.S]); Ta, Tb = np.array([q(a, b, dx=1) for q in s.S]), np.array([q(a, b, dy=1) for q in s.S]); N = np.cross(Ta, Tb, axis=0); N /= np.linalg.norm(N, axis=0)
    w = lambda u, v, w: (lambda q: q[3] * np.sqrt(q[2]))(s._metric(w.x)) * u * v; l = lambda v, w: (lambda q: q[3] * np.sqrt(q[2]))(s._metric(w.x)) * v
    bo, bi = (fem.FacetBasis(s.m, s.e, facets=s.fac[z], intorder=4) for z in ('outlet', 'inlet')); p = splu((s.K - k * k * s.M + 1j * k * fem.BilinearForm(w).assemble(bo).tocsc()).tocsc()).solve(1j * k * fem.LinearForm(l).assemble(bi).astype(complex))
    P = s.B.probes(np.array([A.ravel(), B.ravel()])); out.update({nm + '_x': X, nm + '_n': N * np.sign(N[2, 0, 0] or 1), nm + '_p': (P @ p).reshape(A.shape), nm + '_h': np.ones(A.shape) if s.h is None else s.h(a, b)})
    print(nm, 'level range at the slot %.1f dB at %.1f kHz' % (s.wave([f0])[0, 0], f0 / 1e3))
np.savez_compressed(sys.argv[1], **out); print({q: np.round(v, 1) for q, v in i.items()})
