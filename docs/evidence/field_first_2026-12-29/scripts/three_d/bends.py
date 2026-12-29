"""bends.py NAME...: tightest bend radius (mm) of the wall along each profile line (driver to lip), split into throat, body and lip, and around the slices"""
import sys; from flex import *; from ripples import outline
def radius(c):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; t = np.arange(0, s[-1], 1.0); q = np.c_[np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])]; k = 6; a, b, d = q[:-2 * k], q[k:-k], q[2 * k:]
    u, v, w = np.hypot(*(b - a).T), np.hypot(*(d - b).T), np.hypot(*(d - a).T); ar = ((b - a)[:, 0] * (d - a)[:, 1] - (b - a)[:, 1] * (d - a)[:, 0]) / 2; return b, u * v * w / (4 * ar + 1e-12)
for n in sys.argv[1:]:
    P = np.load(SW / f'{n}_wall.npy'); ax = int(np.argmax(np.ptp(P[0], axis=0) * 0 + np.abs(P[:, 0]).max(0) < 1e-6)); o = [i for i in range(3) if i != ax]; print(n, 'axis column', ax)
    ang = np.degrees(np.arctan2(P[:, 0, o[1]], P[:, 0, o[0]]))
    for lab, a0 in (('side line', 0), ('35 deg line', 35), ('45 deg line', 45), ('top line', 90)):
        j = int(np.abs(ang - a0).argmin()); L = P[j]; c = np.c_[L[:, ax], np.hypot(L[:, o[0]], L[:, o[1]])]; b, R = radius(c); f = c[:, 0].max(); m = np.arange(len(b)) < np.argmax(b[:, 0] > .8 * f); R = np.abs(R); print(f'   {lab:12s} ({ang[j]:.0f}) body tightest {R[m].min():5.0f} mm at {b[m][R[m].argmin(), 0]:.0f} mm from the driver | front edge tightest {R[~m].min():4.0f} mm')
