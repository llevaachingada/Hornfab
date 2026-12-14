"""Write the 12 CPU-only candidate/mesh-check configs for the HF narrowing design review (2026-12-14).

No solver, no queue, no shared-file edits. Every config is a fixed single-point evaluation
(budget 1) used only for geometry + meshing proof (tools/shape_check.py).
"""
from __future__ import annotations

import copy
import math
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parents[1] / "configs"
OUT.mkdir(parents=True, exist_ok=True)

BRIEF_36 = "../../../../examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_hf12k7_2026-12-14.yaml"
BRIEF_254 = "../../../../examples/briefs/home_goal_2026-12-08/exit_study/home_hf12k7_exit_r12p7_a2.yaml"

CROWE_BODY = {
    "g_L_mm": 210.8600378841,
    "g_a_h_deg": 38.0336424791,
    "g_a_v_deg": 27.6439542703,
    "g_k": 1.0,
    "g_n": 2.9175221833,
    "g_q": 0.996,
    "g_r_lip_mm": 20.3901381825,
    "g_s": 0.3548030707,
    "g_sf_ab": 0.7095067976,
    "g_sf_amt": 0.1504137657,
    "g_sf_m": 4.0,
    "g_sf_n1": 1.8,
    "g_sf_n2": 7.0,
    "g_sf_start": 0.25,
    "g_wrap_deg": 157.1211036944,
}

MESH = {
    "epw": 6.0, "quadrants": "1", "dof_cap_screen": 24000, "dof_cap_verify": 24000,
    "dof_cap_final": 24000, "dof_per_triangle": 0.51, "rear_res_factor": 1.5,
}
SOLVE = {
    "angle_count": 73, "backend": "beat_cuda", "balloon": True,
    "balloon_points_screen": 1024, "balloon_points_verify": 1024, "cuda_fused": True,
    "distance_m": 10.0, "gmres_tol": 1.0e-05, "timeout_s": 900,
    "screen_grid": {
        "freqs_hz": [
            250.0, 315.0, 400.0, 500.0, 642.79, 826.37, 900.0, 1065.04, 1200.0,
            1370.0, 1550.0, 1763.0, 2000.0, 2269.0, 2573.0, 2919.0, 3311.0,
            3756.0, 4260.0, 4832.0, 5500.0, 6218.0, 7000.0, 8000.0, 8979.7,
            10079.37, 11313.71, 12699.21,
        ]
    },
}
SEARCH = {
    "algorithm": "cma", "budget": 1, "budget_counts": "valid", "max_attempts": 1,
    "popsize": None, "sigma0": 0.08, "seed": 121471, "tolfun": 0.0,
    "infeasible_penalty": "flat", "error_policy": "retry_same_then_stop",
    "fitness": "home_w1_12k7_v1",
}


def crowe_config(name: str, brief: str, knobs: dict, description: str) -> dict:
    bounds = {k: {"lo": float(v), "hi": float(v), "search": False} for k, v in knobs.items()}
    return {
        "name": name,
        "family": "FREEFORM",
        "brief_file": brief,
        "description": description,
        "generator": {
            "name": "grid",
            "rows": {"type": "osse_rollback"},
            "n_phi": 49,
            "n_s": 96,
            "wall_thickness_mm": 3.0,
            "seed_policy": "explicit",
            "span": "quarter",
        },
        "seed_params": {k: float(v) for k, v in knobs.items()},
        "bounds": bounds,
        "mesh": copy.deepcopy(MESH),
        "solve": copy.deepcopy(SOLVE),
        "search": copy.deepcopy(SEARCH),
    }


def osse_config(name: str, seed: dict, description: str) -> dict:
    bounds = {k: {"lo": v if isinstance(v, int) else float(v),
                  "hi": v if isinstance(v, int) else float(v),
                  "search": False} for k, v in seed.items()}
    return {
        "name": name,
        "family": "OSSE",
        "brief_file": BRIEF_36,
        "description": description,
        "seed_params": dict(seed),
        "bounds": bounds,
        "mesh": copy.deepcopy(MESH),
        "solve": copy.deepcopy(SOLVE),
        "search": copy.deepcopy(SEARCH),
    }


OSSE_BASE = {
    "r0_mm": 18.0,
    "a0_deg": 2.0,
    "a_deg": 27.6439542703,
    "az_a_cos_amp": 13.8560457297,
    "az_a_cos_pow": 2.0,
    "L_mm": 210.8600378841,
    "n": 2.9175221833,
    "s": 0.3548030707,
    "q": 0.996,
    "k": 1.0,
    "exponent": 2.0,
    "aspect_ratio": 1.0,
    "throat_ext_length_mm": 0.0,
    "throat_ext_angle_deg": 2.0,
    "slot_length_mm": 0.0,
    "morph_target": 0,
    "morph_width_mm": 0.0,
    "morph_height_mm": 0.0,
    "morph_corner_mm": 0.0,
    "morph_exponent": 4.0,
    "morph_rate": 3.0,
    "morph_fixed": 0.0,
    "morph_allow_shrinkage": 0,
    "wall_thickness_mm": 3.0,
}
# Straight-wall match to the OSSE_BASE mouth footprint at z = L, with the same
# throat r0 / depth / wall: r_straight(phi) = r0 + L tan(a_s(phi)) fitted to the
# straight-wall angles recovered from r_prog(L, phi); max angle error ~0.001 deg.
OSSE_STRAIGHT = {
    **OSSE_BASE,
    "a_deg": 36.12009819226381,
    "az_a_cos_amp": 11.23099894,
    "az_a_cos_pow": 1.99874242,
    "s": 0.0,
    "k": 0.0,
}


def main() -> None:
    rows = []
    # Controls (unchanged Crowe-X body from exit study 2e92fec2ee09)
    rows.append(("cx36_ctl", crowe_config(
        "hf_cand__cx36_ctl", BRIEF_36, CROWE_BODY,
        "Control: unchanged 36 mm Crowe-X osse_rollback body (knobs 2e92fec2ee09), 36.0 mm / 2 deg exit.")))
    rows.append(("cx25_ctl", crowe_config(
        "hf_cand__cx25_ctl", BRIEF_254, CROWE_BODY,
        "Control: unchanged 25.4 mm Crowe-X osse_rollback body (knobs 2e92fec2ee09), 25.4 mm / 2 deg exit.")))
    # Idea C: straight cylindrical section 0/5/10/20 mm after the throat on one native OSSE body
    for s_mm in (0.0, 5.0, 10.0, 20.0):
        seed = {**OSSE_BASE, "slot_length_mm": s_mm}
        rows.append((f"c_slot{int(s_mm):02d}", osse_config(
            f"hf_cand__c_slot{int(s_mm):02d}", seed,
            f"Idea C: native OSSE test body (36 mm/2 deg, H 41.5 / V 27.64 deg) with {s_mm:g} mm straight "
            f"cylindrical slot after the throat; downstream main horn unchanged, depth grows by {s_mm:g} mm.")))
    # Idea D: straight cone wall matching the same throat and mouth as c_slot00
    rows.append(("d_straight", osse_config(
        "hf_cand__d_straight", OSSE_STRAIGHT,
        "Idea D: straight conical wall (k=0, s=0) with the same throat r0=18 mm, mouth W/H, depth and flat "
        "termination as c_slot00; H wall 47.35 deg / V wall 36.12 deg constant.")))
    # Idea B: 36 mm Crowe-X with V angle retuned and H angle raised
    b_knobs = {**CROWE_BODY, "g_a_h_deg": 39.0, "g_a_v_deg": 25.5}
    rows.append(("b_cx36_angles", crowe_config(
        "hf_cand__b_cx36_angles", BRIEF_36, b_knobs,
        "Idea B: 36 mm Crowe-X with H wall angle raised 38.03 -> 39.0 deg and V wall angle reduced "
        "27.64 -> 25.5 deg; exit unchanged.")))
    # Idea E: two-stage throat, k_H=1 kept exact by k=sqrt(rho) with rho=g_throat_hv_ratio (V-only slower)
    hv3 = {**CROWE_BODY, "g_k": math.sqrt(3.0), "g_throat_hv_ratio": 3.0}
    hv2 = {**CROWE_BODY, "g_k": math.sqrt(2.0), "g_throat_hv_ratio": 2.0}
    rows.append(("e_cx25_hv2", crowe_config(
        "hf_cand__e_cx25_hv2", BRIEF_254, hv2,
        "Idea E dose: 25.4 mm Crowe-X, V-only slower throat rho=2 (k_H=1, k_V=2 via g_k=sqrt(2), g_throat_hv_ratio=2).")))
    rows.append(("e_cx25_hv3", crowe_config(
        "hf_cand__e_cx25_hv3", BRIEF_254, hv3,
        "Idea E: 25.4 mm Crowe-X, V-only slower throat rho=3 (k_H=1, k_V=3 via g_k=sqrt(3), g_throat_hv_ratio=3).")))
    rows.append(("e_cx36_hv3", crowe_config(
        "hf_cand__e_cx36_hv3", BRIEF_36, hv3,
        "Idea E: 36 mm Crowe-X, V-only slower throat rho=3 (k_H=1, k_V=3); tests the same lever on 36 mm.")))
    # Composition of B + E on 36 mm
    be = {**b_knobs, "g_k": math.sqrt(3.0), "g_throat_hv_ratio": 3.0}
    rows.append(("be_cx36_hv3_angles", crowe_config(
        "hf_cand__be_cx36_hv3_angles", BRIEF_36, be,
        "Composition: 36 mm Crowe-X with B angle retune (H 39.0, V 25.5) AND E V-only slower throat rho=3.")))

    for tag, cfg in rows:
        path = OUT / f"{tag}.yaml"
        path.write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True), encoding="utf-8")
        print("wrote", path.name, cfg["name"])


if __name__ == "__main__":
    main()
