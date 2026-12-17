"""Named variants only (fast): same emulator as explore.py, smaller forest cache."""
import sys, json, pickle; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import explore as X, numpy as np, pandas as pd
pd.set_option("display.width", 220)
B = json.loads([r for r in pickle.load(open(X.W/"archive.pkl","rb")) if r["run"].startswith("20261214T173425")][0]["knobs"])
def t(V, r0=12.7, a0=2.): print(X.table(list(V), [{**B, **v} for v in V.values()], r0, a0).round(2).to_string(), flush=True)
print("36 mm exit (1-inch-equivalent frequencies do not apply: widths shown at f*0.706)"); t({"r18 k1": {}, "r18 k.706": {"g_k": .7056}}, 18.)
print("25.4 mm exit"); a = {}
for k in (1., 1.417, 2.): 
    for kv in (1., 2., 3., 4.):
        a[f"kH{k} kV{kv}"] = {"g_k": k, "g_k_v": kv}
for L in (170., 190., 240., 270.): a[f"L{L:.0f}"] = {"g_L_mm": L}
for L in (190., 211., 250.):
    for av in (24., 26., 30.): a[f"kH1.4 kV3 L{L:.0f} aV{av:.0f}"] = {"g_k": 1.4, "g_k_v": 3., "g_L_mm": L, "g_a_v_deg": av}
a |= {"s.2": {"g_s": .2}, "s.5": {"g_s": .5}, "n2.3": {"g_n": 2.3}, "n3.6": {"g_n": 3.6}, "aH41 kH1.8 kV3": {"g_a_h_deg": 41., "g_k": 1.8, "g_k_v": 3.}, "aH42 kH2.4 kV4": {"g_a_h_deg": 42., "g_k": 2.4, "g_k_v": 4.}}
t(a)
