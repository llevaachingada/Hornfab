"""A start that is in no archive: textbook 80 x 50 horn. Side and top profiles are hyperbolas (oblate spheroidal waveguide) with 40 and 25 degree walls, then a circular roll at the mouth.
   Cross sections go from the round 36 mm throat to a rounded rectangle.   start3d.py NAME [half H deg] [half V deg] [roll mm] [corner power]"""
import sys; from walls import *
def profile(half, R, rmax, r0=18., exit_=2., end=150., n=97, tipcol=78):
    """(z, r) with the roll sized so that the largest half width is rmax. tipcol = column of the front edge."""
    a0, ax, e = np.radians(half), np.radians(exit_), np.radians(end); top = R * (np.cos(a0) + 1) if end >= 180 else R * (np.cos(a0) - np.cos(e)); r1 = rmax - top; z1 = np.sqrt((r1 / r0) ** 2 - 1) * r0 / np.tan(a0)
    z = np.linspace(0, 1, 4000) ** 1.5 * z1; r = np.sqrt(r0 ** 2 + (z * np.tan(a0)) ** 2) + z * np.tan(ax) * np.exp(-(z / 15.) ** 2); al0 = np.arctan2(r[-1] - r[-2], z[-1] - z[-2]); al = np.linspace(al0, e, 3000)[1:]; Z = np.r_[z, z[-1] + R * (np.sin(al) - np.sin(al0))]; Q = np.r_[r, r[-1] + R * (np.cos(al0) - np.cos(al))]
    s = np.r_[0, np.cumsum(np.hypot(np.diff(Z), np.diff(Q)))]; k = Z.argmax(); u = np.r_[np.linspace(0, 1, tipcol) ** 1.05 * s[k], np.linspace(s[k], s[-1], n - tipcol + 1)[1:]]; return np.interp(u, s, Z), np.interp(u, s, Q), k
def build(hh=40., hv=25., R=60., pw=4.5, W=233., H=155.6):
    (za, a, _), (zb, b_, _) = profile(hh, R, W), profile(hv, R, H); phi = np.linspace(0, np.pi / 2, 49); zb = zb * za.max() / zb.max() if abs(zb.max() / za.max() - 1) < .35 else zb; t = np.clip((np.arange(97) / 78.), 0, 1); n = 2 + (pw - 2) * (3 * t ** 2 - 2 * t ** 3); P = np.zeros((49, 97, 3)); c, s = np.cos(phi)[:, None], np.sin(phi)[:, None]
    r = ((c / a) ** n + (s / b_) ** n) ** (-1 / n); P[..., 0], P[..., 1], P[..., 2] = r * c, r * s, za * c ** 2 + zb * s ** 2; P[0, :, 1] = 0; P[-1, :, 0] = 0; return P
if __name__ == "__main__":
    from flex import SW, check, skin; name = sys.argv[1]; P = build(*[float(x) for x in sys.argv[2:]]); c = check(P); print(name, c['edge_mm'], 'bulge top %.0f side %.0f' % (max(c['bulge_pct']['top']), max(c['bulge_pct']['side'])), '; '.join(c['warnings'])); print('size', np.round(P.reshape(-1, 3).max(0), 1))
    for mode in ('normal', 'grid'):
        try: O = skin(P, 5., mode); d = np.linalg.norm(O - P, axis=-1); print(mode, 'skin ok, thickness', d.min().round(2), d.max().round(2))
        except Exception as e: print(mode, 'skin fails:', str(e)[:160])
    np.save(SW / f'{name}_wall.npy', P)
