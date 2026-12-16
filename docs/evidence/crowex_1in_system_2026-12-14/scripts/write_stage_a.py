"""S2 config: the stored 4f95 recipe, all knobs fixed, one dense EPW-8 grid at source scale (1-inch frequency x 0.70556)."""
import json, sys; from pathlib import Path; import yaml
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); H = Path(__file__).resolve().parents[1]
run = ROOT/"runs/20261201T024417Z-screen-89002b"; c = yaml.safe_load(open(run/"config.yaml", encoding="utf8")); d = json.load(open(run/"designs/4f9521493af3/design.json", encoding="utf8"))
kn = d["params"]["grid"]["knobs"]; c["name"] = "c1in_S2_4f95_dense"; c["description"] = "Stage A S2: stored 4f95 recipe on one dense EPW-8 mesh; read at 25.4 mm scale by similarity."
c["seed_params"] = dict(kn); c["bounds"] = {k: {"lo": v, "hi": v, "search": False} for k, v in kn.items()}; s = 12.7/18
T = [500,630,800,900,1000,1100,1200,1370,1600,1800,2000,2270,2570,2920,3310,3760,4260,4830,5500,6220,7000,8000,8980,10079,11314,12699.21,14254,16000]
c["solve"]["screen_grid"] = {"freqs_hz": [round(f*s, 2) for f in T]}; c["solve"].pop("freq_grid", None); c["mesh"]["epw"] = 8.0
for k in list(c["mesh"]):
    if k.startswith("dof_cap"): c["mesh"][k] = 24000
b = c.get("brief_file")
if b: p = next((ROOT/"examples/briefs").rglob(Path(b).name)); c["brief_file"] = str(p.relative_to(ROOT)).replace("\\", "/") if False else "../../../../"+str(p.relative_to(ROOT)).replace("\\", "/")
c["brief"].setdefault("envelope", {}).update(enforce=False, max_utilization=1.3, sanity_max_mm=1200.0, soft_penalty={"weight": 1.0, "tolerance": 0.05})
for g in (c.get("grid") or {}, (c.get("brief") or {}).get("grid") or {}): g.pop("screen_extra_hz", None)
for t in (c["target"], (c.get("brief") or {}).get("target") or {}): t["band_hi_hz"] = 11289.6      # report-only identity; never compared by score
yaml.safe_dump(c, open(H/"stage_a/S2_4f95_dense.yaml", "w", encoding="utf8", newline="\n"), sort_keys=False); print("brief", c.get("brief_file"), "keys", list(c))
