"""PARKED 2026-12-31, NOT the Lensguide assembly: no driver, no waveshaper, no plates. Only the bare "no plates" side test: a slot pushed evenly + plain 80 x 50 walls + rolled lip, free in the air. CPU, quarter model.
The owner stopped it. Do not continue it, or show its shape as the design, without asking. Tried at 800 and 2000 Hz only, no check on a finer mesh.
    R97=<unpacked PR 97 branch> python slot_horn.py NAME W H f1,f2,... [w=9] [slot=95] [th=40] [tv=25] [rh=60] [rv=40] [start=10 ease=80] [epw=6] [fine=.4]
W, H: outer mouth in mm. w: slot width. start, ease: walls start at that side angle and reach their full angle after `ease` mm (not tried). Writes $WP_OUT/NAME_<Hz>.npz: far field at 10 m side to side and up and down (0 to 90 degrees) and the load on the slot.
Geometry: the up and down apex sits slot/arc behind the slot, the side to side apex just behind it. Not a project mesher, not a design: a check."""
import os, sys, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from bem import *; sys.path.insert(0, R97); import stitch; from stitch import model, quality


def walls(W=472., H=317., w=9., slot=95., th=40., tv=25., rh=60., rv=40., end=150., n=8., nphi=57, ns=129, frac=.66, ease=0., start=None):
    """(nphi, ns, 3) inner wall in mm, z = 0 at the up-and-down apex. Row 0 = side (y = 0), last row = top (x = 0). start: side angle at the slot in degrees, eased to th over `ease` mm"""
    Ra = slot / 2 / np.radians(tv); a = w / 2; T, V, E = np.radians([th, tv, end]); tt = np.linspace(0, np.pi / 2, 6001); u, v = np.cos(tt) ** (2 / n), np.sin(tt) ** (2 / n); u[-1] = 0; v[0] = 0
    def half(r):                                                                    # half width of the passage at distance r from the apex
        s = np.maximum(r - Ra, 0.)
        if not ease: return a + s * np.tan(T)
        t0 = np.tan(np.radians(start)); g = np.linspace(0, s.max() + 1e-9, 4000); q = np.clip(g / ease, 0, 1); sl = t0 + (np.tan(T) - t0) * q * q * (3 - 2 * q); return a + np.interp(s, g, np.r_[0, np.cumsum((sl[1:] + sl[:-1]) / 2 * np.diff(g))])
    g = np.linspace(Ra, 900, 8000); R1h = np.interp(W / 2 - rh * (np.cos(T) - np.cos(E)), half(g), g); R1v = (H / 2 - rv * (np.cos(V) - np.cos(E))) / np.sin(V)
    xm, ym = half(np.array([R1h]))[0], R1v * np.sin(V); s = np.r_[0, np.cumsum(np.hypot(np.diff(u * xm), np.diff(v * ym)))]; q = np.linspace(0, s[-1], nphi); U, Q = np.interp(q, s, u), np.interp(q, s, v); U[-1] = 0; Q[0] = 0
    ph = np.arctan2(Q * ym, U * xm); m = np.sin(ph) ** 2; R1 = R1h * (1 - m) + R1v * m; rho = rh * (1 - m) + rv * m; P = np.zeros((nphi, ns, 3)); k = int(round(frac * (ns - 1)))
    pt = lambda i, r: np.c_[U[i] * half(r), r * np.sin(Q[i] * V), r * np.cos(Q[i] * V)]
    for i in range(nphi):
        r = Ra + (R1[i] - Ra) * np.linspace(0, 1, k + 1) ** 1.35; A = pt(i, r); t = A[-1] - A[-2]; t /= np.linalg.norm(t); o = np.array([np.cos(ph[i]), np.sin(ph[i]), 0.]); o -= (o @ t) * t; o /= np.linalg.norm(o)        # roll in the plane of the wall line and the outward direction
        a1 = E - np.arccos(np.clip(t[2], -1, 1)); g = np.linspace(0, a1, ns - k)[1:, None]; L = A[-1] + rho[i] * (np.sin(g) * t + (1 - np.cos(g)) * o); P[i] = np.r_[A, L]
    P[0, :, 1] = 0; P[-1, :, 0] = 0; info = dict(arc_radius=Ra, straight_side=R1h - Ra, straight_top=R1v - Ra, slot_mm2=float(2 * a * slot)); return P, (U, Q, Ra, a, V), info


def shell(P, t):
    """outer skin: every wall line moved t mm outward in its own plane (the project's offset wants a round start)"""
    d = np.gradient(P, axis=1); d /= np.linalg.norm(d, axis=2, keepdims=True); e = P[:, -40] * [1, 1, 0]; e /= np.linalg.norm(e, axis=1, keepdims=True); b = np.cross(d[:, 40], e); b /= np.linalg.norm(b, axis=1, keepdims=True)
    n = np.cross(b[:, None], d); n /= np.linalg.norm(n, axis=2, keepdims=True); O = P + t * n; O[0, :, 1] = 0; O[-1, :, 0] = 0; return O


stitch.shell = shell


def slot_front(o):
    """source surface: strips parallel to the outline of the slot, starting on its middle line"""
    U, Q, Ra, a, V = o; core = 1 - a / (Ra * V); c = np.minimum(Q, core)
    def f(q): b = (c + q * (Q - c)) * V; return np.c_[q * U * a, Ra * np.sin(b), Ra * np.cos(b)]
    return f


def solve(name, P, front, F, epw=6., fine=.4, hmax=8., back=70.):
    from fast3 import Fast
    out = os.environ.get('WP_OUT', os.path.join(HERE, 'out')); os.makedirs(out, exist_ok=True); X = listen()
    for f in F:
        h = min(343e3 / f / epw, hmax); t = time.time(); V, T, G = model(P, front, h, fine=fine, back=back, reach=(P[0, 0, 2] - 20, 200.)); q = Fast(V, T, G); q.factor(f); far = q.at(X); L = 20 * np.log10(abs(far) + 1e-30); N = len(DEG); d = q.drv; pm = (q.p[q.dof[d]].mean(1) * q.A[d]).sum() / q.A[d].sum(); z = pm * (-1j * 2 * np.pi * f) / (1.21 * 343.)
        print(f'{name} {f:6.0f} Hz  {2 * half(L[:N]):4.0f} x {2 * half(L[N:]):4.0f} deg  load {z.real:5.2f} {z.imag:+5.2f}j  | {q.nd} unknowns, {time.time() - t:.0f} s', flush=True); np.savez(f'{out}/{name}_{int(round(f))}.npz', f=f, far=far, z=z, area=4 * q.A[d].sum())
    return quality(V, T, G)


if __name__ == '__main__':
    kw = {a.split('=')[0]: float(a.split('=')[1]) for a in sys.argv[5:]}; s = {k: kw.pop(k) for k in ('epw', 'fine', 'hmax') if k in kw}; F = np.geomspace(*[float(x) for x in sys.argv[4][1:].split(':')[:2]], int(sys.argv[4].split(':')[2])) if sys.argv[4][0] == 'g' else [float(x) for x in sys.argv[4].split(',')]
    P, o, info = walls(float(sys.argv[2]), float(sys.argv[3]), **kw); print({k: round(v, 1) for k, v in info.items()}, 'outer', [round(float(x)) for x in (2 * P[..., 0].max(), 2 * P[..., 1].max(), np.ptp(P[..., 2]))]); print(solve(sys.argv[1], P, slot_front(o), F, **s))
