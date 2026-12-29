"""E1: the literal idea. Pick an 80 deg beam, continue it back towards the driver with outgoing spherical waves, look for a wall no air crosses.
Leak = air speed through the wall / air speed along it. 0 = a rigid wall fits exactly."""
import numpy as np, scipy.special as sp
from axi2 import hank, dhank, legP, C0
def dlegP(P, c):                                  # dP_n/dtheta
    n = np.arange(len(P)); s = np.sqrt(np.maximum(1 - c ** 2, 1e-14)); out = np.zeros_like(P)
    for m in n[1:]: out[m] = m * (c * P[m] - P[m - 1]) / s
    return out
half = np.radians(40.); g, gw = np.polynomial.legendre.leggauss(400); tq = np.arccos(g)
def target(t, q=2.0): return 10 ** (-6.0206 / 20 * (np.abs(t) / half) ** q) + 0j
def coeffs(N, q=2.0):                             # Legendre fit of the far field
    P = legP(N, g); n = np.arange(N + 1); return (2 * n + 1) / 2 * (P * gw * target(tq, q)).sum(1)
def field(c, k, r, t):
    N = len(c) - 1; n = np.arange(N + 1); P = legP(N, np.cos(t)); dP = dlegP(P, np.cos(t)); z = k * r
    H = np.array([hank(m, z) for m in n]); dH = np.array([dhank(m, z) for m in n]); a = c * 1j ** (n + 1)
    return (a[:, None] * H * P).sum(0), (a[:, None] * dH * P).sum(0) * k, (a[:, None] * H * dP).sum(0) / r
def streamline(c, k, r0, t0, r1, n=500):          # follow the time-averaged energy flow outward from (r0,t0)
    r = np.linspace(r0, r1, n); t = np.empty(n); t[0] = t0
    f = lambda rr, tt: (lambda p, pr, pt: float((np.imag(np.conj(p) * pt) / np.imag(np.conj(p) * pr) / rr)[0]))(*field(c, k, np.array([rr]), np.array([tt])))
    for i in range(n - 1):
        h = r[i + 1] - r[i]; k1 = f(r[i], t[i]); k2 = f(r[i] + h / 2, np.clip(t[i] + h / 2 * k1, .01, 3)); t[i + 1] = np.clip(t[i] + h * k2, .01, 3.)
    return r, t
def leak(c, k, r, t):                             # wall r,t ; normal from the curve itself
    p, pr, pt = field(c, k, r, t); dt = np.gradient(t, r); tr, tt = 1 / np.hypot(1, r * dt), r * dt / np.hypot(1, r * dt)
    vn = -pr * tt + pt * tr; vt = pr * tr + pt * tt; return np.abs(vn) / np.sqrt(np.abs(vn) ** 2 + np.abs(vt) ** 2)
if __name__ == "__main__":
    print("beam 80 deg (-6 dB full), waves up to order N; walls followed from 40 deg at the mouth radius back in, as energy streamlines")
    print(f"{'Hz':>6} {'N':>3} {'fit dB':>7} | leak on the energy line at r = 25, 50, 100, 150, 250 mm | near-field blow-up at 25 mm")
    for f in (1000, 2000, 4000, 8000, 12699):
        k = 2 * np.pi * f / C0
        for N in (6,):
            c = coeffs(N); t = np.radians(np.arange(0, 61, 5.)); P = legP(N, np.cos(t)); fit = np.abs(20 * np.log10(np.abs(c @ P) / np.abs(target(t)))).max()
            out = []
            for R in (.025, .05, .1, .15, .25):
                r, th = streamline(c, k, R, half, R * 1.02, 12); out.append(leak(c, k, r, th)[5])
            p, *_ = field(c, k, np.array([.025]), np.array([0.])); blow = np.abs(p[0]) * k * .025 / np.abs(c.sum())
            print(f"{f:6d} {N:3d} {fit:7.2f} | " + "  ".join(f"{100*v:5.1f}%" for v in out) + f" | {blow:9.2f} x")
    print("rule of thumb, slope of the loudness across the wall / (k r):")
    sl = 6.0206 / 20 * np.log(10) * 2 / half
    for f in (1000, 4000, 12699): print(f, [f"{100*sl/np.hypot(sl,(2*np.pi*f/C0*R)):.0f}%" for R in (.025, .05, .1, .15, .25)])
