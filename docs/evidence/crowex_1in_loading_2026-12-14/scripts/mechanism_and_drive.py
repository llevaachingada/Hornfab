"""(a) which wall coordinates move with the exit, (b) wall-scale/source 2x2, (c) diaphragm displacement at equal SPL, (d) depth frontier."""
import json, pickle, sys; from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent)); from proxy import *
W = ROOT/"runs/analysis/crowex_1in_2026-12-14"; pd.set_option("display.width", 220)
B = json.loads([r for r in pickle.load(open(W/"archive.pkl","rb")) if r["run"].startswith("20261214T173425")][0]["knobs"])
print("(a) radius mm H|V at z, and wall slope deg H at z")
zz = np.array([5,10,20,40,80,150,200.])
A = {"r18 k1": (18., 1.), "r12.7 k1": (12.7, 1.), "r12.7 k1.417 (36 mm wall slopes, 1in source)": (12.7, 18/12.7), "r18 k0.706 (1in wall slopes, 36 mm source)": (18., 12.7/18)}
for n, (r0, k) in A.items():
    ph, ms = marches({**B, "g_k": k}, r0, 2.); o = []
    for m in (ms[0], ms[-1]): x, y = forward(m); o.append(np.interp(zz, x, y).round(1).tolist())
    x, y = forward(ms[0]); sl = np.degrees(np.arctan2(np.gradient(y), np.gradient(x)))
    print(f"{n:46s}", o, "slope", np.interp(zz, x, sl).round(1).tolist(), "size", [round(float(v)) for v in extents(ph, ms)[:3]], "Rez900/1000/1200", zt2(*area_cap(ph, ms), [900,1000,1200]).real.round(2).tolist())
print("(c) peak diaphragm displacement for 100 dB SPL at 1 m on axis, DI 9 dB, piston = coil area (ASSUMED Sd)")
rc = RHO*C
P = 4*np.pi*(20e-6*10**(100/20))**2/rc/10**.9
for n, rt, Sd, z in (("1.4in exit, 75 mm coil, 7432 as solved", .018, np.pi*.0375**2, (.36,.45,.62)), ("1in exit, 44.4 mm coil, Crowe-X control", .0127, np.pi*.0222**2, (.16,.21,.30)), ("1in exit, 44.4 mm coil, scaled 4f95", .0127, np.pi*.0222**2, (.25,.34,.50))):
    S = np.pi*rt**2; U = [np.sqrt(2*P*S/(rc*q)) for q in z]; print(f"{n:42s}", [f"{f} Hz: U {u*1e6:.0f} cm3/s  x {u/(2*np.pi*f)/Sd*1e6:.0f} um pk" for f, u in zip((900,1000,1200), U)])
print("(d) 1-inch similarity frontier, angle miss<=2, worst RMS<=4.5: best Re z(1200) by depth band")
k = pd.read_csv(W/"frontier.csv", low_memory=False); k["id"] = k.path.str[-12:]; k = k[(k.worst<=4.5)&(k.miss<=2)].sort_values("worst").drop_duplicates("id")
for lo, hi in ((0,180),(180,220),(220,260),(260,300),(300,400)):
    t = k[(k.d>lo)&(k.d<=hi)].sort_values("z1200", ascending=False); print(lo, hi, len(t)); print(t["rows hm hr vm vr z900 z1000 z1200 w h d id".split()].head(3).round(2).to_string(header=False))
