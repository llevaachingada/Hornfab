"""Parity: engine values at the senior's published X04 850 setting, robust_v2_gated.tol, and the physical sign of woofer_delay_ms on stored fields."""
from xo220 import *; import robust_v2_gated as G
c = Case(CASES["X04 220/+80"]); print("time sign check (smaller error = convention):", A.propagation_sign_check(c.ctx)); print("directions", c.ang)
for fc, d, g in ((850, .05045, 2.0), (875, .0568, 3.71), (900, .06851, 3.92)):
    p = dict(fh=fc, fw=fc, sh="LR8", sw="LR8", pol=1., fref=fc, delay=d, gain=g); V = c.values(p, fc); ok, w = c.official(p, fc); print(fc, "engine worst", V.max(0).round(4), "margin", round(Case.margin(V), 4), "| official", ok, w.round(4), "| robust_v2_gated.tol", G.tol(c.ctx, G.row(c.ctx, float(fc), "LR8", d, g))[0])
    h, w2 = c.branches(p); print("   acoustic crossing", round(c.crossing(h, w2, fc), 1), "tau", round(tau_phys(c, fc), 4))
