"""CPU Webster proxy + wall readout for osse_rollback horns. No solver. Rows come from the production generator (read-only)."""
import sys, math
from pathlib import Path
import numpy as np
from scipy.special import j1, struve
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
from hornlab_search.design.generators import grid
C, RHO = 343.0, 1.2
def marches(kn, r0, a0, n=13):
    ph = np.linspace(0, np.pi/2, n)
    return ph, grid._rows_osse_rollback_marches(grid._rows_osse_rollback_knobs(kn), ph, r0, a0)
def forward(m):
    i = int(np.argmax(m["x"])); return m["x"][:i+1], m["y"][:i+1]
def extents(ph, ms):
    w = 2*max(np.max(m["y"]*math.cos(p)) for p, m in zip(ph, ms)); h = 2*max(np.max(m["y"]*math.sin(p)) for p, m in zip(ph, ms))
    front = max(np.max(m["x"]) for m in ms); back = min(0, min(np.min(m["x"]) for m in ms)); return w, h, front-back, front
def area(ph, ms, dz=1.0):
    f = [forward(m) for m in ms]; zm = min(x[-1] for x, _ in f); z = np.linspace(0, zm, int(zm/dz)+1)
    R = np.array([np.interp(z, x, y) for x, y in f]); d = ph[1]-ph[0]
    return z*1e-3, 4*0.5*math.sin(d)*np.sum(R[1:]*R[:-1], axis=0)*1e-6
def zt(z, A, f):
    """Throat impedance / (rho c / S_throat), plane-wave segments, unflanged-ish piston (flanged) end."""
    k = 2*np.pi*np.asarray(f, float)/C; a = math.sqrt(A[-1]/math.pi); x = 2*k*a
    Z = RHO*C/A[-1]*((1-j1(x)/(k*a))+1j*struve(1, x)/(k*a))
    for i in range(len(z)-1, 0, -1):
        L = z[i]-z[i-1]; S = 0.5*(A[i]+A[i-1]); Zc = RHO*C/S; c, s = np.cos(k*L), np.sin(k*L)
        Z = (Z*c+1j*Zc*s)/(1j*Z*s/Zc+c)
    return Z*A[0]/(RHO*C)
def wall(m, degs=(20, 30)):
    """Radius at which the meridian slope first reaches each angle (mm)."""
    x, y = forward(m); s = np.degrees(np.arctan2(np.diff(y), np.diff(x))); out = []
    for d in degs:
        i = np.argmax(s >= d); out.append(float(y[i]) if s[i] >= d else float("nan"))
    return out
def area_cap(ph, ms, dz=1.5):
    """Spherical-cap style wavefront area: each azimuth sector uses the cap normal to its wall; path = mean wall/axis length."""
    f = [forward(m) for m in ms]; n = 260; A = np.zeros(n); P = np.zeros(n); d = ph[1]-ph[0]; w = np.full(len(ph), d); w[0] = w[-1] = d/2
    for (x, y), wi in zip(f, w):
        s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))]); q = np.linspace(0, s[-1], n)
        X, R = np.interp(q, s, x), np.interp(q, s, y); t = np.arctan2(np.gradient(R, q), np.gradient(X, q)); t = np.clip(t, 1e-3, 1.35)
        A += 4*wi*R**2/(1+np.cos(t)); ax = X + R*np.tan(t/2); P += wi*0.5*(q+ax)/(np.pi/2)
    P = np.maximum.accumulate(P-P[0]) + np.arange(n)*1e-6; return P*1e-3, A*1e-6
def zt2(z, A, f, g=1.0):
    """As zt(), with the mouth reflection coefficient scaled by g (calibrated against stored BEM)."""
    k = 2*np.pi*np.asarray(f, float)/C; a = math.sqrt(A[-1]/math.pi); x = 2*k*a
    Z = (1-j1(x)/(k*a))+1j*struve(1, x)/(k*a); G = g*(Z-1)/(Z+1); Z = RHO*C/A[-1]*(1+G)/(1-G)
    for i in range(len(z)-1, 0, -1):
        L = z[i]-z[i-1]; S = 0.5*(A[i]+A[i-1]); Zc = RHO*C/S; c, s = np.cos(k*L), np.sin(k*L); Z = (Z*c+1j*Zc*s)/(1j*Z*s/Zc+c)
    return Z*A[0]/(RHO*C)
