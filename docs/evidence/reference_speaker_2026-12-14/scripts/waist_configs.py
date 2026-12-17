"""Locked-body throat-waist arms (owner 2026-12-16 08:10). Body = a solved pinched horn, frozen; free: H waist radius and curvature; waist position differs by arm. 36 mm enlargement units."""
import sys, json, yaml, copy; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); R = Path(__file__).resolve().parents[1]/"configs/handoff"
from hornlab_search.design.generators import sculpted_rosse_dir_v2p_throat_family as T
S = json.loads((ROOT/"runs/pinched_cma_2026-12-16/state.json").read_text()); B = {"50": ("P50_pinched_cma", "2309d4e1ab1b"), "60": ("P60_pinched_cma", "70ec6e67d633")}; K = {"early": (10, 25, 60), "mid": (14, 35, 75), "late": (14, 45, 75)}; L = {"early": (12.8, 14.8), "mid": (14.2, 15.8), "late": (15.8, 16.7)}   # (smallest buildable radius, seed)
for v, (a, h) in B.items():
    g = json.loads((Path(S[a]["run"])/"designs"/h/"design.json").read_text(encoding="utf8"))["params"]["grid"]; x = yaml.safe_load((R/f"T{v}_topoctave_cma.yaml").read_text(encoding="utf8"))
    for i, (p, kn) in enumerate(K.items()):
        y = copy.deepcopy(x); n = f"T{v}_waist_{p}"; y["name"] = n; y["description"] = f"Body {h} locked; horizontal throat waist at {kn[1]} mm (real {kn[1]*12.7/18:.0f} mm); free: waist radius and curvature. Exact 36 mm enlargement of a 1-inch horn."
        y["generator"] = dict(name="grid", seed_policy="explicit", span="quarter", wall_thickness_mm=3.0, n_phi=49, n_s=96, size_policy="report_only", rows=dict(type=T.KIND, schema=T.SCHEMA, implementation_sha256=T.implementation_digest(), parent_spec={k: copy.deepcopy(g[k]) for k in ("rows", "knobs", "span", "wall_thickness_mm", "n_phi", "n_s", "size_policy")}, terms=dict(h_waist=dict(knots_mm=list(kn), radius_mm=L[p][1], curvature_per_mm=.008, end_offset_mm=0.0))))
        y["seed_params"] = dict(g_dst_h_radius_mm=L[p][1], g_dst_h_curv_per_mm=.008); y["bounds"] = dict(g_dst_h_radius_mm=dict(lo=L[p][0], hi=17.9, search=True), g_dst_h_curv_per_mm=dict(lo=.003, hi=.02, search=True)); y["search"].update(seed=121640+i+(10 if v == "60" else 0), sigma0=.2, budget=18, max_attempts=400)
        t = yaml.safe_dump(y, sort_keys=False); (R/f"{n}.yaml").write_text(t, encoding="utf8"); (R/f"_pf_{n}.yaml").write_text(t.replace(f"home_handoff_16k_r4v{v}_x18", "home_w1_12k7_v1"), encoding="utf8")
