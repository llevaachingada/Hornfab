"""Part A before any ripple: how even can the smooth ring-to-slot sheet be made by shape alone? Three knobs, lowest rms of (1 - stretch) wins.
start_shape.py D H L fan     ring diameter, slot height along its line, depth in mm, half angle of the slot arc in degrees"""
import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
from sheet import *
from scipy.optimize import minimize
D, H, L, fan = [float(q) for q in sys.argv[1:5]]; mm = 1e-3; F = np.array([2000, 4000, 6000, 8000, 10000, 12700, 16000., 20000])
mk = lambda p, **k: Sheet(ring_to_slot(D * mm, H * mm, L * mm, fan=fan, push=p[0], belly=p[1] * 10 * mm, wing=p[2] * 10 * mm), **k)


def cost(p):
    if not .2 < p[0] < 2.2: return 1.
    f = mk(p, na=44, nb=12).fronts(61, 21, (91, 31)); return float(np.sqrt(((1 - f['sn']) ** 2).mean()))


r = minimize(cost, [1, 0, 0], method='Nelder-Mead', options=dict(maxfev=70, initial_simplex=[[1, 0, 0], [.7, 0, 0], [1, .5, 0], [1, 0, .5]], xatol=.01, fatol=1e-4))
for nm, p in (('plain blend', [1, 0, 0]), ('shaped', r.x)):
    S = mk(p); f = S.fronts(); o = S.wave(F); print('ring %5.1f slot %3.0f depth %3.0f fan %2.0f %-11s| push %.2f belly %5.1f wing %5.1f mm | rms %.3f lowest stretch %.2f | paths %.1f to %.1f mm, needs %.1f | dB %s | mm %s' % (D, H, L, fan * 2, nm, p[0], p[1] * 10, p[2] * 10, np.sqrt(((1 - f['sn']) ** 2).mean()), f['sn'].min(), f['path'].min() * 1e3, f['path'].max() * 1e3, f['need'] * 1e3, ' '.join('%.1f' % q for q in o[:, 0]), ' '.join('%.1f' % q for q in o[:, 1])), flush=True)
