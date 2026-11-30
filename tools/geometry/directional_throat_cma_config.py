r"""Write a production CMA search config for the registered ``directional_throat_v1`` family (CPU; no solve).

Campaigns (docs/plan/DIRECTIONAL_SCULPT_PROGRAM_PLAN_2026-11-29.md section 4). Each campaign is a frozen recipe:
parent E6_replay (resolved v2 spec from its case.json, embedded verbatim so the design hash carries it), an overlay
TERMS template, the searched g_dst_* knobs with bounds, and the Home-700 v11 brief (embedded). Every config of one
campaign shares bounds and terms (one BO identity); only the CMA seed / start point differ between tranches.

  A_honly   H-only waist (no V channel: wave 1 showed the channel carries the 8.5 kHz neck node)
            free: g_dst_h_radius_mm [9.6, 11.6], g_dst_h_waist_z_mm [20, 68], g_dst_h_curv_per_mm [0.003, 0.035]
            (bounds widened 2026-11-29 by owner amendment: curvature was watchdog-pinned at hi 0.02; the owner asked
            for a longer driver-to-constriction section, so the waist-z cap moved 48 -> 68. s1-s3 rows predate it.)
  A_honly_diag   A_honly + diagonal (width 20 deg, z 10->40->90 mm); free adds g_dst_diag_amp_mm [-2, 2]
  B_ridge   A_honly + clean h_extension (z 70->100->160); free adds g_dst_ext_amp_mm [0, 3]   (after A converges)

Mesh: screen EPW 8 (throat 2.68 / mouth 5.36 mm at f_max 8 kHz) instead of the template's 6: the lane's mesh ladder
showed EPW 6->8 changes widths <= 0.2 deg, but the production route has no 0.5x throat refinement, so EPW 8 keeps the
waist at >= the lane's screen sampling. ~6.4k P1 DOF (cap 24000), ~70 s per eval on the RTX 4060.

    .venv\Scripts\python.exe -B -m tools.geometry.directional_throat_cma_config A_honly --seed 1 --out examples/typologies/directional_throat_2026-11-29/dt_A_honly_s1.yaml [--start H_only_r10p5]
"""
import argparse
import copy
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "examples/typologies/cd_explore_2026-11-25/sculpted_beak_r4.yaml"
BRIEF = ROOT / "examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml"
E6 = ROOT / "runs/directional_sculpt_v3_2026-11-28_r2/E6_replay/case.json"
H_WAIST = {"knots_mm": [8.0, 32.0, 68.0], "radius_mm": 10.5, "curvature_per_mm": 0.008, "end_offset_mm": 0.0}
H_SOFTEN = {"amp": 0.48, "on_mm": 8.0, "rise_mm": 21.0, "off_mm": 43.0, "fall_mm": 25.0}
DIAG = {"amp_mm": 0.0, "width_deg": 20.0, "on_mm": 10.0, "peak_mm": 40.0, "end_mm": 90.0}
EXT = {"amp_mm": 0.0, "on_mm": 70.0, "peak_mm": 100.0, "end_mm": 160.0}
BASE_TERMS = {"v_channel": None, "h_waist": H_WAIST, "h_soften": H_SOFTEN, "h_tail": None, "h_extension": None,
              "diagonal": None}
# v2 campaign template (WP4 family directional_throat_v2): h_waist gains angular_width_deg,
# h_soften amp is a knob and follow_waist moves its windows with the waist z (owner request),
# fourfold/h_extension enabled at zero effect so their knobs are searchable; v_channel/v_waist
# stay null (owner D-1: V-side constrictions only as STUDY_ arms, never optimizer candidates).
H_WAIST_V2 = {"knots_mm": [8.0, 32.0, 68.0], "radius_mm": 10.5, "curvature_per_mm": 0.008, "end_offset_mm": 0.0,
              "angular_width_deg": 45.0}
H_SOFTEN_V2 = {"amp": 0.48, "on_mm": 8.0, "rise_mm": 21.0, "off_mm": 43.0, "fall_mm": 25.0,
               "follow_waist": True, "z_ref_mm": None}
FOURFOLD = {"amp_mm": 0.0, "rot_deg": 0.0, "width_deg": 20.0, "on_mm": 10.0, "peak_mm": 40.0, "end_mm": 90.0}
BASE_TERMS_V2 = {"v_channel": None, "h_waist": H_WAIST_V2, "h_soften": H_SOFTEN_V2, "h_tail": None,
                 "h_extension": dict(EXT), "diagonal": dict(DIAG), "v_waist": None, "fourfold": dict(FOURFOLD),
                 "extent": None, "area_match": None}
# Owner amendment 2026-11-29 (chat, "WAY TOO CONSTRAINED" / "min and max parameters less
# constrained on the next runs"): tranche-3 box opens both ends of every knob.
# History: tranche-1 box z (20,48), curv (0.003,0.02), radius (9.6,11.6);
# widening 1 (longer-throat + pinned curv): z 68, curv 0.035;
# widening 2 ("let the optimizer actually explore"): radius (9.0,12.5), diag campaign on.
# widening 3 (this): radius (8.0,13.5), z (15,90), curv (0.002,0.05), diag +/-4.
# The waist-z knob keeps the knot span (end = waist + 36), so z > 68 is structurally safe.
# h_soften amp is NOT a v1 knob (KNOBS has radius/waist_z/curv/v_lift/diag/ext only);
# opening it needs a new family kind (v2), not a bound edit.
CAMPAIGNS = {
    "A_honly": {"terms": {}, "bounds": {"g_dst_h_radius_mm": (8.0, 13.5), "g_dst_h_waist_z_mm": (15.0, 90.0),
                                         "g_dst_h_curv_per_mm": (0.002, 0.05)}},
    "A_honly_diag": {"terms": {"diagonal": DIAG},
                     "bounds": {"g_dst_h_radius_mm": (8.0, 13.5), "g_dst_h_waist_z_mm": (15.0, 90.0),
                                "g_dst_h_curv_per_mm": (0.002, 0.05), "g_dst_diag_amp_mm": (-4.0, 4.0)}},
    "B_ridge": {"terms": {"h_extension": EXT},
                "bounds": {"g_dst_h_radius_mm": (8.0, 13.5), "g_dst_h_waist_z_mm": (15.0, 90.0),
                           "g_dst_h_curv_per_mm": (0.002, 0.05), "g_dst_ext_amp_mm": (0.0, 3.0)}},
    # Owner 2026-11-29 (~18:20 chat): "skip to actually running these on the optimizer without so
    # many constraints and parameters locked" -> the v2 vocabulary campaign: 9 searched knobs,
    # widest box, angular width/soften amp/fourfold/ext unlocked (v2 family, WP4). V-side terms
    # stay null (D-1). sigma0 comes from the preflight sweep (rule), not a fixed 0.25.
    "A2_v2": {"family": "directional_throat_v2",
              "bounds": {"g_dt2_h_radius_mm": (8.0, 13.5), "g_dt2_h_waist_z_mm": (15.0, 90.0),
                         "g_dt2_h_curv_per_mm": (0.002, 0.05), "g_dt2_h_width_deg": (25.0, 75.0),
                         "g_dt2_soften_amp": (0.0, 0.9), "g_dt2_diag_amp_mm": (-4.0, 4.0),
                         "g_dt2_ext_amp_mm": (0.0, 3.0), "g_dt2_four_amp_mm": (-1.0, 1.0),
                         "g_dt2_four_rot_deg": (0.0, 45.0)}},
}
STARTS_V2 = {  # v2 knob values at the same geometric starts as v1 (width 45 = v1 bytes)
    "H_only_r10p5": {"g_dt2_h_radius_mm": 10.5, "g_dt2_h_waist_z_mm": 32.0, "g_dt2_h_curv_per_mm": 0.008,
                     "g_dt2_h_width_deg": 45.0, "g_dt2_soften_amp": 0.48, "g_dt2_diag_amp_mm": 0.0,
                     "g_dt2_ext_amp_mm": 0.0, "g_dt2_four_amp_mm": 0.0, "g_dt2_four_rot_deg": 0.0},
    "mild": {"g_dt2_h_radius_mm": 11.2, "g_dt2_h_waist_z_mm": 32.0, "g_dt2_h_curv_per_mm": 0.008,
             "g_dt2_h_width_deg": 45.0, "g_dt2_soften_amp": 0.48, "g_dt2_diag_amp_mm": 0.0,
             "g_dt2_ext_amp_mm": 0.0, "g_dt2_four_amp_mm": 0.0, "g_dt2_four_rot_deg": 0.0},
    "deep_late": {"g_dt2_h_radius_mm": 10.0, "g_dt2_h_waist_z_mm": 40.0, "g_dt2_h_curv_per_mm": 0.012,
                  "g_dt2_h_width_deg": 45.0, "g_dt2_soften_amp": 0.48, "g_dt2_diag_amp_mm": 0.0,
                  "g_dt2_ext_amp_mm": 0.0, "g_dt2_four_amp_mm": 0.0, "g_dt2_four_rot_deg": 0.0},
}
STARTS = {  # named start points (knob values); H_only_r10p5 = wave-1's only node-free variant
    "H_only_r10p5": {"g_dst_h_radius_mm": 10.5, "g_dst_h_waist_z_mm": 32.0, "g_dst_h_curv_per_mm": 0.008},
    "mild": {"g_dst_h_radius_mm": 11.2, "g_dst_h_waist_z_mm": 32.0, "g_dst_h_curv_per_mm": 0.008},
    "deep_late": {"g_dst_h_radius_mm": 10.0, "g_dst_h_waist_z_mm": 40.0, "g_dst_h_curv_per_mm": 0.012},
}


def make(campaign: str, seed: int, start: str, budget: int, sigma0: float = 0.25) -> dict:
    c = CAMPAIGNS[campaign]
    family = c.get("family", "directional_throat_v1")
    is_v2 = family == "directional_throat_v2"
    cfg = yaml.safe_load(TEMPLATE.read_text(encoding="utf-8"))
    brief = yaml.safe_load(BRIEF.read_text(encoding="utf-8"))
    e6 = json.loads(E6.read_text(encoding="utf-8"))
    terms = copy.deepcopy(BASE_TERMS_V2 if is_v2 else BASE_TERMS)
    terms.update(copy.deepcopy(c.get("terms", {})))
    cfg.pop("feasibility", None)
    cfg["name"] = f"dt_{campaign}_s{seed}"
    cfg["description"] = (f"directional_throat_v1 campaign {campaign} on E6_replay (LABELED HYPOTHESIS; "
                          f"docs/plan/DIRECTIONAL_SCULPT_PROGRAM_PLAN_2026-11-29.md). Start {start}, CMA seed {seed}. "
                          "All configs of this campaign share bounds/terms (one BO identity). Screen J is 8 kHz-topped: "
                          "every finalist must pass the lane's 4-12 kHz sweep gates before any claim.")
    cfg["brief"] = brief
    for key in ("target", "weights", "objective", "grid"):
        if key in brief:
            cfg[key] = copy.deepcopy(brief[key])
    cfg["brief_file"] = None
    cfg["generator"] = {"name": "grid", "span": "quarter", "wall_thickness_mm": 3.0, "seed_policy": "explicit",
                        "size_policy": "report_only",
                        "rows": {"type": family, "parent_spec": e6["resolved_spec"], "terms": terms,
                                 "parent_id": "E6_replay"}}
    cfg["bounds"] = {k: {"lo": lo, "hi": hi, "search": True} for k, (lo, hi) in c["bounds"].items()}
    starts = STARTS_V2 if is_v2 else STARTS
    seed_params = {k: v for k, v in starts[start].items() if k in c["bounds"]}
    for k, (lo, hi) in c["bounds"].items():
        seed_params.setdefault(k, 0.0 if k in ("g_dst_diag_amp_mm", "g_dst_ext_amp_mm", "g_dt2_diag_amp_mm",
                                               "g_dt2_ext_amp_mm", "g_dt2_four_amp_mm", "g_dt2_four_rot_deg")
                               else 0.5 * (lo + hi))
    cfg["seed_params"] = seed_params
    cfg["search"] = {"algorithm": "cma", "budget_counts": "valid", "error_policy": "retry_same_then_stop",
                     "infeasible_penalty": "resample_strict", "popsize": None, "tolfun": 0.001, "budget": budget,
                     "max_attempts": 4 * budget, "sigma0": float(sigma0), "seed": int(seed)}
    cfg["mesh"] = {**cfg["mesh"], "epw": 8.0}
    return cfg


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("campaign", choices=tuple(CAMPAIGNS))
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--start", default="H_only_r10p5", choices=tuple(STARTS))
    ap.add_argument("--budget", type=int, default=40)
    ap.add_argument("--sigma0", type=float, default=0.25,
                    help="CMA sigma0 (fraction of each box side). The sigma0 rule requires the "
                         "tools/search_preflight.py sigma sweep before queueing a widened box; pick the "
                         "recommended value for ~>=20%% expected in-basin hits.")
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args(argv)
    if a.out.exists():
        raise SystemExit(f"{a.out} exists: configs used by runs are frozen; write a new file")
    cfg = make(a.campaign, a.seed, a.start, a.budget, sigma0=a.sigma0)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    head = (f"# Generated by tools/geometry/directional_throat_cma_config.py {a.campaign} --seed {a.seed} "
            f"--start {a.start} --budget {a.budget} --sigma0 {a.sigma0}. "
            "Do not hand-edit; regenerate under a new name.\n")
    a.out.write_text(head + yaml.safe_dump(cfg, sort_keys=False, width=140), encoding="utf-8")
    from hornlab_search.config import load_config
    loaded = load_config(a.out)
    print(f"wrote {a.out}; load_config ok (objective v{loaded.objective_version}); knobs {sorted(cfg['bounds'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
