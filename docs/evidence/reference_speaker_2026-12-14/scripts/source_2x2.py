"""Separate wall start angle from source-cap curvature at a fixed 36 mm exit (Crowe-X 7432 body, the clean factorial body).
The 'auto' cap radius is r0/sin(a0): the generator ties wavefront curvature to the wall start angle. Two new arms break the tie.
Existing solved diagonal: (a0 2, cap auto 515.8 mm) run e27674; (a0 14.5, cap auto 71.9 mm) run 64a9fb. Writes configs + wall table."""
import copy, math, sys; from pathlib import Path; import yaml, numpy as np
ROOT = Path(__file__).resolve().parents[4]; H = Path(__file__).resolve().parents[1]; O = H/"configs/source_2x2"
sys.path.insert(0, str(ROOT/"docs/evidence/crowex_1in_loading_2026-12-14/scripts")); from proxy import marches, forward, zt2, area_cap
T = yaml.safe_load(open(ROOT/"examples/typologies/home_hf12k7_2026-12-14/exit_study/crowex_r18_a2.yaml")); BR = ROOT/"examples/briefs/home_goal_2026-12-08/exit_study"
r0 = 18.0; cap = lambda a: r0/math.sin(math.radians(a))
for name, a0, capmm, src in (("S00_a2_capauto", 2.0, "auto", "r18_a2"), ("S01_a2_cap72", 2.0, round(cap(14.5), 3), "r18_a2"), ("S10_a14p5_cap516", 14.5, round(cap(2.0), 3), "r18_a14p5"), ("S11_a14p5_capauto", 14.5, "auto", "r18_a14p5")):
    b = yaml.safe_load(open(BR/f"home_hf12k7_exit_{src}.yaml")); b["name"] = b["name"]+f"__{name}"; b["source"] = {"cap": capmm}
    b["description"] = f"Source 2x2 arm {name}: wall start angle {a0} deg, source cap radius {capmm} (auto = r0/sin a0). Not a named driver."
    yaml.safe_dump(b, open(O/f"brief_{name}.yaml", "w", encoding="utf8", newline="\n"), sort_keys=False)
    c = copy.deepcopy(T); c["name"] = f"src2x2_{name}"; c["brief_file"] = f"brief_{name}.yaml"; c["description"] = b["description"]
    yaml.safe_dump(c, open(O/f"{name}.yaml", "w", encoding="utf8", newline="\n"), sort_keys=False)
print("wall start angle changes the wall itself (H plane radius mm at z):")
zz = [2, 5, 10, 20, 40, 80]
for a0 in (2., 7., 14.5):
    ph, ms = marches(T["seed_params"], r0, a0); x, y = forward(ms[0]); x2, y2 = forward(ms[-1])
    print(f"  a0 {a0:4.1f}: cap radius {cap(a0):6.1f} mm, cap sagitta {cap(a0)-math.sqrt(cap(a0)**2-r0**2):4.2f} mm | H", np.round(np.interp(zz, x, y), 2).tolist(), "V", np.round(np.interp(zz, x2, y2), 2).tolist(), "| proxy Re z 900/1200", zt2(*area_cap(ph, ms), [900, 1200]).real.round(2).tolist())
