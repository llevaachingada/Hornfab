"""His four test shapes, rebuilt from sizes read off his drawings (Figures 9, 10, 12, 13, 97), then solved bare, with ripples, and with ripples and gap.
his_cases.py NAME OUTDIR   -> OUTDIR/his_case_NAME.csv and one line of text"""
import sys, csv; sys.path.insert(0, __file__.rsplit('/', 1)[0])
from sheet import *


def s_bend(t, R=.0943, th=np.radians(50.25)):
    q = t * 2 * th; a, b = np.minimum(q, th), np.maximum(q - th, 0); return R * np.sin(a) + R * (np.sin(th) - np.sin(th - b)), R * (1 - np.cos(a)) + R * (np.cos(th - b) - np.cos(th))


CASES = dict(half_sine=(lambda: strip(lambda t: (.377 * t, .06 * np.sin(np.pi * t)), .05), 6), s_bend=(lambda: strip(s_bend, .04), 12), channel_wedge=(channel_wedge, 8),
             circle_to_square=(lambda: ring_to_slot(.08, .12, .10, lead=.02), 10), annular_arc=(lambda: ring_to_slot(.0509, .08, .10, law='arc'), 0))
if __name__ == '__main__':
    nm, out = sys.argv[1:3]; mk, n = CASES[nm]; S = Sheet(mk()); f = S.fronts(); F = np.geomspace(2000, 20000, 41)
    line = '%-17s lowest stretch %.3f | area measure %.2f to %.2f | his longest way %.1f mm, streamlines %.1f to %.1f mm' % (nm, f['sn'].min(), f['af'].min(), f['af'].max(), f['need'] * 1e3, f['path'].min() * 1e3, f['path'].max() * 1e3)
    if n:
        P, i = S.ripple(n, fr=f); Q, j = S.ripple(n, fr=f, gap='smooth'); r = [('plain', S), ('path', P), ('both', Q)]
        with open('%s/his_case_%s.csv' % (out, nm), 'w', newline='') as h:
            w = csv.writer(h, lineterminator='\n'); w.writerow(['case', 'variant', 'hz', 'level_range_db', 'phase_range_mm'])
            for v, q in r: o = q.wave(F); [w.writerow([nm, v, round(a), round(b, 3), round(c, 3)]) for a, b, c in zip(F, o[:, 0], o[:, 1])]; line += ' | %s worst %.1f dB' % (v, o[:, 0].max())
        g = P.fronts(); e = lambda q: float(((q['sn'].max(1, keepdims=True) * 0 + q['sn'] / q['sn'].mean(1, keepdims=True) - 1) ** 2).mean())
        line += ' | %d ripples, up to %.1f mm high | gap correction %.2f to %.2f | mean squared stretch error %.1e, after ripples %.1e' % (n, i['height_mm'], *j['gap_correction'], e(f), e(g))
    print(line, flush=True)
