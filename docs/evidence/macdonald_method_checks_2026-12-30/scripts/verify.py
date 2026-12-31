"""One command for an agent who wants to check this folder instead of believing it.   verify.py [GROUP]
Groups: known (answers known by hand), his (his charts), gap, sheet, rounds (the repeat loop), mesh3d. Without a group: all, side by side, half a minute on 4 cores.
Prints what was expected, what came out, and OK or LOOK. It shares sheet.py with the other checks, so it finds slips and coarse meshes, not a wrong idea."""
import sys, os; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
D = os.path.dirname(H); mm = 1e-3


def say(name, want, got, ok): print('%-5s %-62s expected %-22s got %s' % ('OK' if ok else 'LOOK', name, want, got), flush=True)
def ours(**k): from sheet import Sheet, ring_to_slot; return Sheet(ring_to_slot(40 * mm, 95 * mm, 85 * mm, fan=25, push=.22, belly=2.4 * mm, wing=-2.5 * mm), **k)


def known():
    from sheet import Sheet, strip, sine_height, C; import numpy as np, thick_part as T
    x, y = np.meshgrid(np.linspace(0, .1, 61), np.linspace(0, .04, 21), indexing='ij'); o = T.solid(Sheet(np.array([x, y, 0 * x])), 1.5 * mm, [2000, 16000], na=30, nb=8)[0]
    say('straight box in 3D: level range dB, load', '0.00, 1.00', '%.2f, %.2f' % (o[:, 0].max(), o[:, 2].mean()), o[:, 0].max() < .01 and abs(o[:, 2] - 1).max() < .01)
    f = Sheet(strip(lambda t: (.08 * np.sin(t * np.pi / 2), .08 * (1 - np.cos(t * np.pi / 2))), .04)).fronts(); say('90 degree bend, radius 60 to 100 mm: lowest stretch', '0.600 = 60 / 100', '%.3f' % f['sn'].min(), abs(f['sn'].min() - .6) < .005)
    say('same bend: his longest way', '157.1 mm = 100 x pi / 2', '%.1f mm' % (f['need'] * 1e3), abs(f['need'] * 1e3 - 157.08) < .3); say('same bend: no change of felt area', '1.00 to 1.00', '%.2f to %.2f' % (f['af'].min(), f['af'].max()), abs(f['af'] - 1).max() < .02)
    r, a = np.meshgrid(np.linspace(.03, .1, 61), np.linspace(0, .7, 31), indexing='ij'); S = Sheet(np.array([r * np.cos(a), r * np.sin(a), 0 * r])); f = S.fronts(); say('pure wedge 30 to 100 mm: stretch 1, area grows', '1.000, 3.33', '%.3f, %.2f' % (f['sn'].min(), f['af'].max()), f['sn'].min() > .995 and abs(f['af'].max() - 3.333) < .03)
    say('pure wedge: wave stays even, dB at 20 kHz', '0.00', '%.2f' % S.wave([20000])[0, 0], S.wave([20000])[0, 0] < .02)
    say('sine with height 1 and period 2 pi: length 7.64 (his Figure 38)', '1.000', '%.3f' % (sine_height(7.64 / (2 * np.pi)) * 2 * np.pi), abs(sine_height(7.64 / (2 * np.pi)) * 2 * np.pi - 1) < .005)


def his():
    import csv, numpy as np; h = list(csv.DictReader(open(D + '/data/his_chart_points.csv'))); med = []
    for c in ('half_sine', 's_bend', 'channel_wedge', 'circle_to_square'):
        m = list(csv.DictReader(open(D + '/results/his_case_%s.csv' % c)))
        for v in ('plain', 'path', 'both'):
            x, y = zip(*[(float(r['hz']), float(r['level_range_db'])) for r in m if r['variant'] == v]); d = [abs(float(r['level_range_db_read_off_chart']) - np.interp(np.log(float(r['hz'])), np.log(x), y)) for r in h if r['case'] == c and r['variant'] == v]; med.append(np.median(d)); say('his chart, %s, %s: median difference dB' % (c, v), 'under 1', '%.2f  (worst single point %.1f)' % (med[-1], max(d)), med[-1] < 1)


def gap():
    from sheet import Sheet, channel_wedge; import numpy as np; F = [3000, 4000, 5000, 7000]; S = Sheet(channel_wedge()); f = S.fronts(); say('channel-wedge, lowest stretch (his Figure 58: about 0.73)', '0.73', '%.3f' % f['sn'].min(), abs(f['sn'].min() - .73) < .01)
    P = S.ripple(8, fr=f)[0]; A = S.ripple(8, fr=f, gap='smooth')[0]; g = P.fronts(); B = Sheet(g['X'], h=(g['width'] / g['width'][0])[:, None] / g['af'], na=112); r = [q.wave(F)[:, 0].max() for q in (P, A, B)]
    say('gap trim from the smooth sheet: worst dB 3 to 7 kHz', 'under 0.5', '%.2f  (ripples only %.2f)' % (r[1], r[0]), r[1] < .5); say('gap trim from the rippled sheet does little', 'over 1', '%.2f' % r[2], r[2] > 1)


def sheet():
    import numpy as np; F = np.geomspace(2000, 20000, 60); S = ours(); f = S.fronts()
    for n, lo, hi in ((3, 4, 9), (4, 3, 4.5), (5, 1.5, 2.5), (6, 1.5, 2.5)): o = S.ripple(n, fr=f, gap='smooth')[0].wave(F); say('our waveshaper as a thin sheet, %d ripples: worst dB, path mm' % n, '%g to %g dB' % (lo, hi), '%.1f, %.1f' % (o[:, 0].max(), o[:, 1].max()), lo < o[:, 0].max() < hi)
    P = S.ripple(5, fr=f, gap='smooth')[0]; from sheet import Sheet; Q = Sheet(P.X, h=P.h(P.a, P.b), na=180, nb=44); F = np.geomspace(3000, 20000, 14); d = abs(P.wave(F)[:, 0] - Q.wave(F)[:, 0]).max(); say('same with 5 ripples on a mesh twice as fine: largest change dB', 'under 0.1', '%.3f' % d, d < .1)


def rounds():
    from loop import loop; from sheet import Sheet, strip; import numpy as np; e = [10 * np.log10(q[2]) for q in loop(Sheet(strip(lambda t: (.189 * t, .03 * np.sin(np.pi * t)), .06)), 6, 5)]
    say('his in-plane bend, stretch error in round 3 (2023 paper: -55.5)', 'below -35 dB', '%.1f' % (e[2] - e[0]), e[2] - e[0] < -35); say('same in round 5 (2023 paper: -63.3)', 'below -50 dB', '%.1f' % (e[4] - e[0]), e[4] - e[0] < -50)


def mesh3d():
    import numpy as np, thick_part as T; P = ours().ripple(5, gap='smooth')[0]; F = [9800, 11800, 12500, 15800]
    a = T.solid(P, 4 * mm, F, na=80, nb=16)[0]; b = T.solid(P, 4 * mm, F, na=130, nb=24, nc=2)[0]; d = abs(a[:, 0] - b[:, 0]).max(); say('3D, 4 mm gap, 5 ripples, finer mesh: largest change dB', 'under 0.3', '%.2f  (%s against %s dB)' % (d, ' '.join('%.1f' % q for q in a[:, 0]), ' '.join('%.1f' % q for q in b[:, 0])), d < .3); say('same: lowest load at 9.8 kHz', '0.64', '%.2f and %.2f' % (a[0, 2], b[0, 2]), abs(a[0, 2] - b[0, 2]) < .03)


if __name__ == '__main__':
    G = ('mesh3d', 'sheet', 'rounds', 'gap', 'known', 'his')
    if len(sys.argv) > 1: globals()[sys.argv[1]](); sys.exit()
    import subprocess; from concurrent.futures import ThreadPoolExecutor as E
    with E(4) as e: out = list(e.map(lambda g: subprocess.run([sys.executable, '-W', 'ignore', __file__, g], capture_output=True, text=True), G))
    t = ''.join(o.stdout for o in out); print(t + ''.join(o.stderr[-400:] for o in out if o.returncode)); print('%d checks, %d OK, %d to look at, %d groups crashed' % (t.count('expected'), t.count('OK   '), t.count('LOOK '), sum(o.returncode != 0 for o in out)))
