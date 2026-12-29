"""iron.py NAME REF key=val,.. ...: price of a smoother wall"""
import sys; from fs import *; from waves import wave
m = Horn(sys.argv[1]); s = Fit(m).against(sys.argv[2])
for l in sys.argv[3:]:
    a = args(**{**dict(mm=1.5, rel=.03, load=.4, wload=5, reg=.1, zmax=1.62, all=3, wall=1.5, lead=.7, th=3.5, tv=2.2), **{p.split('=')[0]: float(p.split('=')[1]) for p in l.split(',')}}); x, c = s.solve(a); P1, F, q = tell(m, a, x, c, l, full=False); print('      waves, mm:', '  '.join(f'{t} {np.abs(wave(P1, r)).max():.2f}' for t, r in (('bottom', 0), ('low corner', 18), ('side', 30), ('high corner', 42), ('top', 60))), '| largest move', round(float(np.linalg.norm(P1 - m.P, axis=-1).max()), 1), flush=True)
