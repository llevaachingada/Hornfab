"""Write 1-inch CMA configs whose seeds are archived pinched-throat horns scaled by 12.7/18 (exact similarity). Args: name hash brief_v(50|60) cma_seed"""
import sys, json, glob, yaml, copy; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; R = Path(__file__).resolve().parents[1]/"configs/handoff"; import pandas as pd; D = pd.read_csv(R.parents[1]/"data/handoff/scaled_replay.csv")
name, h, v, sd = sys.argv[1:5]; h = D[D.hash.str.startswith(h)].hash.iloc[0]; e = D[D.hash == h].iloc[0]; run = ROOT/"runs"/e.run
b = yaml.safe_load((R/"brief_handoff2_r12p7_a2.yaml").read_text(encoding="utf8"))
if v == "60":
    b["name"] = b["name"].replace("80x50", "80x60"); b["target"]["coverage_v_deg"] = 60.
    for a in b["target"]["coverage_profile"]["v"]: a.update(min_deg=55, max_deg=65, preferred_deg=60)
F = 12.7/18                                                     # enlarged brief: every Hz * F, every mm / F
def hz(o):
    for k, q in list(o.items()):
        if k in ("band_hi_hz", "band_lo_hz", "f0_hz", "f0_v_hz", "loaded_hi_hz", "hz"): o[k] = round(q*F, 2)
        elif k == "band_hz": o[k] = [round(i*F, 2) for i in q]
        elif isinstance(q, dict): hz(q)
        elif isinstance(q, list): [hz(i) for i in q if isinstance(i, dict)]
hz(b["target"]); hz(b["objective"]); b["driver"]["exit_radius_mm"] = 18.0; b["envelope"].update({k: round(b["envelope"][k]/F, 2) for k in ("max_mouth_h_mm", "max_mouth_w_mm", "max_depth_mm", "sanity_max_mm")}); b["name"] = b["name"].replace("r12p7", "r12p7_enlarged_x18")
bf = f"brief_handoff2_v{v}_x18.yaml"; (R/bf).write_text(yaml.safe_dump(b, sort_keys=False), encoding="utf8")
src = yaml.safe_load((run/"config.yaml").read_text(encoding="utf8")); x = yaml.safe_load((R/"X10_handoff_cma.yaml").read_text(encoding="utf8")); g = json.loads((run/"designs"/h/"design.json").read_text(encoding="utf8"))["params"]["grid"]; kn = dict(g["knobs"]); s = 1.
y = dict(name=name, family="FREEFORM", brief_file=bf, description=f"Pinched-throat {e.family} {h} ({e.run}) solved as the exact 36 mm enlargement of a 1-inch horn (real size = lengths * 0.7056, real Hz = Hz / 0.7056); 80 x {v}, woofer clearance, woofer directivity and throat loading scored softly.", generator=copy.deepcopy(src["generator"]), seed_params={}, bounds={}, mesh=x["mesh"], solve=x["solve"], search=dict(x["search"], fitness=f"home_handoff_12k7_r3v{v}_x18", seed=int(sd), sigma0=.12))
y["solve"] = copy.deepcopy(x["solve"]); y["solve"]["screen_grid"]["freqs_hz"] = [round(f*F, 2) for f in x["solve"]["screen_grid"]["freqs_hz"]]; y["generator"]["seed_policy"] = "explicit"
FREE = dict(g_apex_radius=(.26, .5), g_apex_radius_v=(.26, .46), g_k=(2.2, 4.3), g_q=(1.8, 3.0))     # throat and pinch knobs stay free in every arm
for k, q in src["bounds"].items():
    if k in FREE: q = dict(lo=min(FREE[k][0], float(kn[k])), hi=max(FREE[k][1], float(kn[k])), search=True)
    mm = k.endswith("_mm"); val = float(kn[k])*(s if mm else 1); lo, hi = float(q["lo"])*(s if mm else 1), float(q["hi"])*(s if mm else 1); fr = bool(q.get("search", True)) and hi > lo
    if fr and mm: lo, hi = val*.75, val*1.3
    elif fr: r = max(hi-lo, .3*abs(val)); lo, hi = min(lo, val-.25*r), max(hi, val+.25*r)
    y["seed_params"][k] = round(val, 6); y["bounds"][k] = dict(lo=round(lo if fr else val, 6), hi=round(hi if fr else val, 6), search=fr)
(R/(name+".yaml")).write_text(yaml.safe_dump(y, sort_keys=False), encoding="utf8"); (R/f"_pf_{name}.yaml").write_text((R/(name+".yaml")).read_text(encoding="utf8").replace(f"home_handoff_12k7_r3v{v}_x18", "home_w1_12k7_v1"), encoding="utf8")
print(name, h, e.family, "free", sum(q["search"] for q in y["bounds"].values())); print({k: (round(y["seed_params"][k], 3), q["lo"], q["hi"]) for k, q in y["bounds"].items() if q["search"]})
