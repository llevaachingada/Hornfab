"""How data/his_chart_points.csv was made: curves picked out of the dissertation's charts by colour. Needs the PDF (in the handoff's library folder),
pdftoppm and Pillow. Axis positions were found by hand on pages rendered at 220 dpi.   read_his_charts.py DISSERTATION.pdf OUT.csv"""
import sys, csv, glob, subprocess, tempfile, numpy as np; from PIL import Image
CFG = {'half_sine': (87, (450, 1e3, 1443, 2e4), (1015, 0, 232, 25), dict(plain='blue', path='red', both='purple'), 415), 'channel_wedge': (93, (618.6, 2e3, 1368, 2e4), (2068.5, 0, 1428.7, 20), dict(plain='blue', path='yellow', both='red'), 1552),
       's_bend': (94, (1000, 1e3, 1361, 2e4), (2017.6, 0, 1333, 40), dict(plain='blue', path='yellow', both='red'), 1465), 'circle_to_square': (101, (464, 2e3, 1419, 2e4), (1968, 0, 1212.5, 18), dict(plain='blue', path='yellow', both='red'), 1360)}   # Figure 100: red read as path and gap, against its legend


def mask(q, n): R, G, B = q[..., 0], q[..., 1], q[..., 2]; return {'blue': (B - R > 60) & (R < 140) & (B > 120), 'red': (R - B > 70) & (R - G > 60) & (G < 150), 'yellow': (R - B > 70) & (R - G < 75) & (R - G > 5) & (R > 190), 'purple': (B - G > 35) & (R - G > 25) & (R < 200)}[n]


out, d = [], tempfile.mkdtemp()
for c, (p, X, Y, C, top) in CFG.items():
    subprocess.run(['pdftoppm', '-r', '220', '-f', str(p), '-l', str(p), '-png', sys.argv[1], '%s/h%d' % (d, p)], check=True); a = np.asarray(Image.open(glob.glob('%s/h%d-*.png' % (d, p))[0]).convert('RGB')).astype(int)
    for v, co in C.items():
        for f in np.geomspace(3.5e3 if c == 'half_sine' else 2e3, 19.8e3, 34):
            x = int(round(X[0] + np.log(f / X[1]) / np.log(X[3] / X[1]) * (X[2] - X[0]))); y0 = int(Y[2]) - 2; ys = np.flatnonzero(mask(a[y0:int(Y[0]) + 3, x - 1:x + 2], co).any(1)) + y0
            if v != 'plain': ys = ys[ys > top]                                                                                     # below the legend box
            elif len(ys): ys = max(np.split(ys, np.flatnonzero(np.diff(ys) > 12) + 1), key=lambda z: z[-1])
            if len(ys): out.append((c, v, round(f), round(max(0, float(Y[1] + (ys.mean() - Y[0]) / (Y[2] - Y[0]) * (Y[3] - Y[1]))), 2)))
with open(sys.argv[2], 'w', newline='') as h: w = csv.writer(h, lineterminator='\n'); w.writerow(['case', 'variant', 'hz', 'level_range_db_read_off_chart']); w.writerows(out)
