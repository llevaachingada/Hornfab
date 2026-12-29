"""installed_beam.py NAME: beam of the horn on its box (woofer silent) against the horn alone, up to 4 kHz"""
import sys; from hmodel import *; from pathlib import Path
n = sys.argv[1]; Z = [np.load(W / 'cases' / n / f'part{k}.npz') for k in range(4)]; f = np.concatenate([z['f'] for z in Z]); i = np.argsort(f); f = f[i]; p = np.concatenate([z['p'][:, 0, :146] for z in Z])[i]; ang = np.arange(-90, 90.1, 2.5)
def w6(row): s = 20 * np.log10(np.abs(row) / np.abs(row[36]) + 1e-12); o = []; [o.append(next((abs(ang[k]) - 2.5 + 2.5 * (s[k - g] + 6) / (s[k - g] - s[k]) for k in (range(37, 73) if g > 0 else range(35, -1, -1)) if s[k] < -6), 90.)) for g in (1, -1)]; return o
fa, pa, za, _ = load(n); H, V, h = beam(pa); print('   Hz   H on box / alone     V on box / alone      up, down on box / alone')
for x in (900, 1200, 1550, 2000, 2520, 3175, 4000):
    k = np.abs(f - x).argmin(); a = w6(p[k, :73]); b = w6(p[k, 73:]); I = lambda y: np.interp(np.log(f[k]), np.log(fa), y); print(f'{f[k]:6.0f}   {sum(a):3.0f} / {I(H):3.0f}            {sum(b):3.0f} / {I(V):3.0f}             {b[0]:.0f}, {b[1]:.0f} / {I(h[90]):.0f}, {I(h[-90]):.0f}')
