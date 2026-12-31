"""price.py NAME: what do the wishes cost on this horn? One solve, many answers (predictions)."""
import sys; from fs import *
m = Horn(sys.argv[1]); s = Fit(m); base = dict(mm=1.5, rel=.03, load=.13)
def go(label, **k): a = args(**{**base, **k}); x, c = s.solve(a); tell(m, a, x, c, label, full=False); return x
F, t = home(m.f, m.p, m.z); H, V, h = beam(m.p); q = pattern(m.f, H, V); print(f"now: home {F:.3f} H +-{q['H_rms']:.2f} V {q['V_mean']:.1f} +-{q['V_rms']:.2f} pen {q['pen']:.2f}")
for l in sys.argv[2:]: go(l, **{p.split('=')[0]: float(p.split('=')[1]) for p in l.split(',')})
