"""Why did robust_v2_gated lose pairs while demoting no nominal row? Inspect the first failing tolerance corner per robust coarse row."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import robust_v2_gated as G; from modes import *; import pandas as pd
n, fc = sys.argv[1], float(sys.argv[2]); c = rebind(ss._prepare_case(G.Gd.CASES/n)); grid = pd.read_csv(G.DATA/f"robust_v2_grid/{n}.csv.gz")
g = grid[(grid.fc == fc) & (grid.seated >= -3) & (grid.ripple <= 3) & (grid.status == "PASS")].sort_values("drop")
from collections import Counter; why = Counter()
for _, r0 in g.iterrows():
    r = G.row(c, fc, r0.slope, r0.delay, r0.gain)
    fails = []
    for dd in np.linspace(-.05, .05, 5):
        for dg in np.linspace(-.5, .5, 5):
            q = G.row(c, fc, r["slope"], r["delay"]+dd, r["gain"]+dg)
            if not G.ok(q): fails.append((q["raw"][:12], q["gated"], q["support"], round(q["seated"], 2), round(q["ripple"], 2)))
    if not fails: why["robust"] += 1
    else:
        rawonly = [f for f in fails if f[0] == "PASS" and f[3] >= -3 and f[4] <= 3]
        why["gate-only fail" if len(rawonly) == len(fails) else "raw fail"] += 1
        if rawonly and why["shown"] < 3: why["shown"] += 1; print(r0.slope, round(r0.delay, 3), r0.gain, rawonly[:2])
print(n, fc, dict(why))
