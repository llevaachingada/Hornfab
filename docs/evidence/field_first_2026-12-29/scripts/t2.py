import time
from axi2 import *
W = cone(.018, .1, 35); ref = Horn(W, h_lam=0.35, order=7, gap=1.0, extra=30, hc=5e-5); fs = (1000, 4000, 8000, 12699); R = [ref.solve(f) for f in fs]
print('ref ndof', ref.nd, [round(float(beamwidth(o['D'])), 2) for o in R], [np.round(o['Z'], 3) for o in R])
def power(o, a=.018):                 # radiated power / input power, must be 1
    x, w = np.polynomial.legendre.leggauss(60); t = np.arccos(.5 * (x + 1)); return t, .5 * w
for kw in (dict(), dict(hc=.003), dict(hc=2e-4), dict(gap=.6, extra=24, hc=2e-4), dict(gap=.6, extra=24, hc=1e-4, h_lam=.5)):
    t = time.time(); h = Horn(W, **kw); tq, wq = power(None); O = [h.solve(f) for f in fs]; dt = time.time() - t; m = TH < np.radians(61)
    E = [float(2 * np.pi * (wq * np.abs(h.solve(f, th=tq)['D']) ** 2).sum() / (RHO * C0) / (np.pi * .018 ** 2 * o['Z'].real * RHO * C0)) for f, o in zip(fs, O)]
    print(kw, h.nd, 'bw', [round(float(beamwidth(o['D'])), 2) for o in O], 'dB<=60', [float(np.abs(20*np.log10(np.abs(o['D']/r['D'])))[m].max().round(3)) for o, r in zip(O, R)], 'dZ', [float(abs(o['Z']-r['Z']).round(4)) for o, r in zip(O, R)], 'power', np.round(E, 4), round(dt, 2), 's')
