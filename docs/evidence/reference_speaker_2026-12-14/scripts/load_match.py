"""Throat mismatch cost (experiment 2026-12-16, owner direction 21:38). CPU only, no monkeypatch on import.
m(f) = |(z-1)/(z+1)|^2 with z = normalised throat impedance; L = log-frequency mean of m over the band, optional smooth emphasis near crossover. Lower is better, 0 = plane-wave match, 1 = nothing accepted.
A plane-wave REFERENCE proxy: not driver efficiency. Resistance and reactance both count, no cap at R 0.5, no separate peak or |X| penalty, no gate.
f must be INTENDED physical Hz: divide the stored frequencies of *_x18 runs by 12.7/18 first (physical()). Missing or uncovered impedance returns the worst cost 1 with a status, never 0.
Complex z is interpolated in log f between solved points; nothing is extrapolated."""
import numpy as np
BAND = (650., 5600.); SX = 12.7/18.
def physical(f, fitness_id=""): return np.asarray(f, float)/(SX if str(fitness_id).endswith("_x18") else 1.)
def mismatch(z): z = np.asarray(z, complex); return abs((z-1)/(z+1))**2
def emphasis(f, centre=1025., octaves=.55, gain=0.): return 1+gain*np.exp(-.5*(np.log2(np.asarray(f, float)/centre)/octaves)**2)  # +-1 sigma = 700-1500 Hz
def cost(f, z, band=BAND, gain=0., n=400):
    """(L, status)"""
    if z is None: return 1., "missing"
    f, z = np.asarray(f, float), np.asarray(z, complex)
    if z.shape != f.shape or not np.isfinite(z).all(): return 1., "invalid"
    if f[0] > band[0] or f[-1] < band[1]: return 1., "uncovered"
    g = np.geomspace(*band, n); m = mismatch(at(f, z, g)); w = emphasis(g, gain=gain); x = np.log(g)
    return float(np.trapezoid(w*m, x)/np.trapezoid(w, x)), "ok" if m.max() <= 1+1e-9 else "ok_nonpassive"
def at(f, z, g): l, q = np.log(np.asarray(f, float)), np.log(np.asarray(g, float)); z = np.asarray(z, complex); return np.interp(q, l, z.real)+1j*np.interp(q, l, z.imag)
def report(f, z, pts=(700, 830, 900, 1000, 1200)):
    """R, X (engineering sign = -Im of the stored value) and m at the crossover points"""
    if z is None: return {}
    q = at(f, z, pts); return {k: v for p, a in zip(pts, q) for k, v in ((f"r_{p}", float(a.real)), (f"x_{p}", float(-a.imag)), (f"m_{p}", float(mismatch(a))))}
