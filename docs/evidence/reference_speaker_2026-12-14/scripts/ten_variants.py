"""Ten wide horns (and six more up to 450 mm wide, 11:19) designed from our solved horns and Keele's rules (owner 2026-12-16 11:04). Three matched pairs with and without the pinch; one solve each first."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np; from wall_geo import *
OUT = Path(__file__).resolve().parents[1]/"geometry_pinch/ten"; _S = Path(__file__).resolve().parents[1]/"data/shape_study"; _D = json.loads((_S/"ten.json").read_text()) | json.loads((_S/"ten_450.json").read_text()); q = lambda k: {a: round(float(b), 3) for a, b in _D[k]["params"].items()} if k in _D else None
KEELE = dict(WL.BASE, waist=8.5, pinch_in=14., turn_h=1.8, turn_v=1.2, blend=0., blend_v=0., a_h=36., a_v=22.5, v_in=14., w=300., h=205., depth=150., lead=9., sweep=4., n=4.5, rho_h=14., rho_v=9., wide=4., wrap=190.)
V = {"T01_mid_open": ("Wide, 50 degrees, no pinch", 50, q("T01_mid_open"), None), "T02_mid_pinch": ("Wide, 50 degrees, pinch", 50, q("T02_mid_pinch"), None), "T03_low_open": ("Low, 60 degrees, no pinch", 60, q("T03_low_open"), None), "T04_low_pinch": ("Low, 60 degrees, pinch", 60, q("T04_low_pinch"), None),
 "T05_tall_open": ("Full size, 50 degrees, no pinch", 50, q("T05_tall_open"), None), "T06_tall_pinch": ("Full size, 50 degrees, pinch", 50, q("T06_tall_pinch"), None), "T07_load_first": ("Longer throat for loading, 50 degrees, pinch", 50, q("T07_load_first"), None), "T08_keele": ("Keele's published rules, smooth pinch as his gap", 50, KEELE, None),
 "T09_small": ("Smallest, 60 degrees, no pinch", 60, q("T09_small"), None), "T10_ten_inch": ("T02 fitted round the 10-inch, 205 mm spacing", 50, dict(q("T02_mid_pinch"), rho_v=15., h=196.), dict(w="10", S=205.)),
 "T11_360_open": ("360 wide, full height, no pinch", 50, q("T11_360_open"), None), "T12_400_open": ("400 wide, no pinch", 50, q("T12_400_open"), None), "T13_400_pinch": ("400 wide, pinch", 50, q("T13_400_pinch"), None), "T14_450_pinch": ("450 wide, pinch", 50, q("T14_450_pinch"), None), "T15_380_sixty": ("380 wide and low, 60 degrees, no pinch", 60, q("T15_380_sixty"), None), "T16_450_open": ("450 wide, full height, no pinch", 50, q("T16_450_open"), None)}
V = {k: v for k, v in V.items() if v[2]}
def params(k): return V[k][2]
if __name__ == "__main__":
    import wall_variants as W, design_ten as DT; OUT.mkdir(exist_ok=True); W.V, W.OUT, W.params = V, OUT, params; D = {}
    for k in V:
        D[k] = W.one(k)[1]; d = D[k]
        if "fail" in d: print(k, d["fail"]); continue
        o = DT.feats(WL.inner(params(k))[0]); g = DT.predict(o); d["work"] = [round(o["side_mouth"]), round(o["top_mouth"])]; print(k, {a: d[a] for a in ("size", "work", "waist", "at", "steepest", "area", "lip", "lead", "short") if a in d}, {a: round(b, 2) if "load" in a else round(b, 1) for a, b in g.items()})
    (OUT/"variants.json").write_text(json.dumps(D, indent=1, default=float))
