"""Isolated research configs (not registered, not queued). One evaluation each, all knobs fixed."""
import copy, sys; from pathlib import Path
import yaml
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[2]; OUT = HERE/"configs"
BR = ROOT/"examples/briefs/home_goal_2026-12-08/exit_study"
def brief(tag):
    b = yaml.safe_load(open(BR/f"home_hf12k7_exit_{tag}.yaml", encoding="utf8")); p = OUT/f"brief_{tag}.yaml"
    yaml.safe_dump(b, open(p, "w", encoding="utf8", newline="\n"), sort_keys=False); return p.name
T = yaml.safe_load(open(ROOT/"examples/typologies/home_hf12k7_2026-12-14/exit_study/crowex_r12p7_a2.yaml", encoding="utf8"))
def emit(name, tag, delta, why, base=None, rows=None):
    c = copy.deepcopy(T); c["name"] = f"c1in_{name}"; c["brief_file"] = brief(tag); c["description"] = why
    s = dict(base or c["seed_params"]); s.update(delta); c["seed_params"] = s
    c["bounds"] = {k: {"lo": v, "hi": v, "search": False} for k, v in s.items()}
    if rows: c["generator"]["rows"] = rows; c["generator"]["n_phi"], c["generator"]["n_s"] = 49, 96
    yaml.safe_dump(c, open(OUT/f"{name}.yaml", "w", encoding="utf8", newline="\n"), sort_keys=False)
R = 18/12.7
emit("X00_ctrl_r18", "r18_a2", {}, "Control: existing 36 mm / 2 deg Crowe-X (already solved; reuse).")
emit("X01_ctrl_r12p7", "r12p7_a2", {}, "Control: clean 25.4 mm / 2 deg Crowe-X (already solved; reuse).")
emit("X02_r12p7_wall36", "r12p7_a2", {"g_k": R}, "Mechanism: 1-inch source, wall slopes of the 36 mm horn (k*r0 = 18).")
emit("X03_r18_wall25", "r18_a2", {"g_k": 1/R}, "Mechanism: 36 mm source, wall slopes of the 1-inch horn (k*r0 = 12.7).")
emit("X04_kv3", "r12p7_a2", {"g_k_v": 3.0}, "Vertical correction + loading: H wall unchanged, slower V throat.")
emit("X05_kh2_kv4_ah42", "r12p7_a2", {"g_k": 2.0, "g_k_v": 4.0, "g_a_h_deg": 42.0}, "Loading bracket: slow throat in both planes, H angle opened to compensate.")
emit("X06_compact_L185", "r12p7_a2", {"g_k_v": 3.0, "g_L_mm": 185.0}, "Reduced depth, height and spacing.")
emit("X07_kv3_a7", "r12p7_a7", {"g_k_v": 3.0}, "Exit-angle interaction at the corrected V throat.")
RR = dict(g_width_mm=500., g_height_mm=360., g_rect_exponent=4.789, g_a_h_deg=34.0, g_a_v_deg=22.6, g_a_diag_deg=0., g_k=.8, g_r=.372, g_m=.85, g_b=.121, g_q=3., g_tmax=.998)
emit("R01_rosserect_r18", "r18_a2", {}, "Independent construction (R-OSSE rectangle), 36 mm.", RR, {"type": "rosse_rect"})
emit("R02_rosserect_r12p7", "r12p7_a2", {}, "Independent construction (R-OSSE rectangle), same body, 25.4 mm.", RR, {"type": "rosse_rect"})
