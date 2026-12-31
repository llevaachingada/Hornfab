"""Part B: one plate channel = his channel-wedge, at our size. Slot of a given width opening to 80 degrees (40 each side), outlet arc 80 mm from the apex.
Prints evenness across the arc and the free-space beam of that arc in this one plane. CPU.
plate_channel.py SLOT_MM CORNER_RADIUS_MM [ripples ...]     ripples 0 = plain walls or flat plates
plate_channel.py csv OUT.csv     beam against frequency for the figure"""
import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
from sheet import *


def beam(S, k, th, R, flat_y):
    """-6 dB full angle of the outlet arc, both halves, 2D aperture integral. th: half angle at the wall, R: arc radius."""
    y, p = S.last; g = np.interp(y, *flat_y); G = np.r_[-g[::-1], g]; P = np.r_[p[::-1], p]; w = np.gradient(G) * R; a = np.radians(np.arange(0, 90.1, .5))[:, None]
    F = ((1j * k * np.cos(a - G[None]) + 1j * k + .5 / R) * P * np.exp(1j * k * R * np.cos(a - G[None])) * w).sum(1); L = 20 * np.log10(np.abs(F)); L -= L[0]; j = np.flatnonzero(L <= -6.02)
    return 180. if not len(j) else 2 * float(np.degrees(np.interp(6.02, [-L[j[0] - 1], -L[j[0]]], [a[j[0] - 1, 0], a[j[0], 0]])))


def sweep(slot, rad, n, F, R=.08):
    S = Sheet(channel_wedge(half=slot / 2e3, lead=.015, rad=rad * 1e-3, ang=40, out=R)); f = S.fronts() if n else None; X = f['X'][:, -1] if n else S.X[:, -1]; ap = X[0, 0] - R; ang = np.arctan2(X[1], X[0] - ap)
    P = S.ripple(n, fr=f, gap='smooth')[0] if n else S; return [(slot, n, round(q), round(float(P.wave([q], curv=.5 / R)[0, 0]), 2), round(beam(P, 2 * np.pi * q / C, np.radians(40), R, (np.linspace(0, 1, len(ang)), ang)), 1)) for q in F]


if __name__ == '__main__' and sys.argv[1] == 'csv':
    import csv
    with open(sys.argv[2], 'w', newline='') as h: w = csv.writer(h, lineterminator='\n'); w.writerow(['slot_mm', 'ripples', 'hz', 'level_range_db', 'beam_deg']); [w.writerows(sweep(s, 12.5 if s <= 20 else 25., n, np.geomspace(4000, 20000, 25))) for s, n in ((10, 0), (15, 0), (20, 0), (30, 0), (20, 6), (30, 6))]
elif __name__ == '__main__':
    slot, rad = float(sys.argv[1]), float(sys.argv[2]); F = [4000, 8000, 10000, 12700, 16000, 18000, 20000]; R = .08
    S = Sheet(channel_wedge(half=slot / 2e3, lead=.015, rad=rad * 1e-3, ang=40, out=R)); f = S.fronts(); X = f['X'][:, -1]; ap = X[0, 0] - R; ang = np.arctan2(X[1], X[0] - ap); fy = (np.linspace(0, 1, len(ang)), ang)
    e = Sheet(np.array(S.X)); XX = S.X[:, -1]; fy0 = (S.b, np.arctan2(XX[1], XX[0] - ap))
    for n in [int(q) for q in sys.argv[3:]] or [0]:
        if n: P, i = S.ripple(n, fr=f, gap='smooth')
        else: P, i = S, None
        o, B = [], []
        for q in F: o.append(P.wave([q], curv=.5 / R)[0]); B.append(beam(P, 2 * np.pi * q / C, np.radians(40), R, fy if n else fy0))
        o = np.array(o); print('slot %4.1f corner %4.1f n%d | dB %s | mm %s | beam %s%s' % (slot, rad, n, ' '.join('%4.1f' % q for q in o[:, 0]), ' '.join('%.1f' % q for q in o[:, 1]), ' '.join('%3.0f' % q for q in B), '' if not i else ' | height %.1f period %.0f..%.0f radius %.1f path added %.1f' % (i['height_mm'], *i['period_mm'], i['tightest_radius_mm'], f['need'] * 1e3 - f['path'].min() * 1e3)), flush=True)
