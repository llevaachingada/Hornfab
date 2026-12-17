"""Measure the fav008_roll_v4 rect sweep on the generator surface and the saved solver meshes.

CPU only (numpy; the project .msh reader; no solver, no pyvista).  Definitions used here:

* terminal rim: last sampled station of each inner meridian (the visible mouth edge);
* crest: station of maximum radius on each inner meridian (the widest lip);
* plan deviation: least-squares plane z = a*x + b*y + c fitted to the mirrored full rim, then
  max |z - plane|.  Raw z range is reported beside it;
* local axis bump: rim z on the axis minus the largest rim z 15-30 deg away from that axis
  (positive means the axis projects forward of its neighbours, i.e. a local beak);
* ridge depth at z: radial 45-degree wall hit minus the ellipse radius through the H and V
  wall hits at the same z (positive = diagonal stands proud).  Mesh values use the first
  inner-wall hit of the saved quarter mesh; analytic values use the v4 core law.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "geometry"))

from hornlab_search.config import load_config  # noqa: E402
from hornlab_search.design.generators import _fav008_roll_v4 as K  # noqa: E402
from hornlab_search.design.generators import fav008_roll_v4_family as F  # noqa: E402
from hornlab_search.design.size import full_bbox_extents_mm  # noqa: E402
from hornlab_search.geometry._sculpted_rosse_v1 import Planes  # noqa: E402
from hornlab_search.mesh.build import read_msh_summary  # noqa: E402
import section_v3_diagnostics as S  # noqa: E402

FOLDER = ROOT / "examples/typologies/rolled_family_2026-12-12"
MESHES = HERE / "meshes"
CASES = {
    "neutral": "fav008_roll_v4_neutral",
    "rho_h30": "fav008_roll_v4_rho_h30",
    "rho_h70": "fav008_roll_v4_rho_h70",
    "rect6": "fav008_roll_v4_rect6",
    "wrap220": "fav008_roll_v4_wrap220",
    "hangle70": "fav008_roll_v4_hangle70",
    "mouth330": "fav008_roll_v4_mouth330",
}
PHI = np.linspace(0.0, np.pi / 2, 73)
DEG = np.degrees(PHI)


def plane_fit(points: np.ndarray) -> dict:
    """Mirror a quarter rim four ways and fit z = a*x + b*y + c."""
    pts = []
    for sx in (1.0, -1.0):
        for sy in (1.0, -1.0):
            q = np.asarray(points, float).copy()
            q[:, 0] *= sx
            q[:, 1] *= sy
            pts.append(q)
    p = np.vstack(pts)
    a = np.c_[p[:, 0], p[:, 1], np.ones(len(p))]
    coef, *_ = np.linalg.lstsq(a, p[:, 2], rcond=None)
    residual = p[:, 2] - a @ coef
    return {"max_abs_mm": float(np.max(np.abs(residual))),
            "rms_mm": float(np.sqrt(np.mean(residual ** 2))),
            "z_range_mm": float(np.ptp(p[:, 2])),
            "plane": {"a": float(coef[0]), "b": float(coef[1]), "c": float(coef[2])}}


def core_radii(knobs: dict, z: float) -> dict:
    depth = Planes(knobs["g_join_h_mm"], knobs["g_join_d_mm"], knobs["g_join_v_mm"]).at(PHI)
    rho = knobs["g_rho_h_mm"] * np.cos(PHI) ** 2 + knobs["g_rho_v_mm"] * np.sin(PHI) ** 2
    target = ((np.cos(PHI) / (0.5 * knobs["g_mouth_w_mm"])) ** knobs["g_rect_exponent"]
              + (np.sin(PHI) / (0.5 * knobs["g_mouth_h_mm"])) ** knobs["g_rect_exponent"]) ** (-1 / knobs["g_rect_exponent"])
    wrap = knobs["g_wrap_h_deg"] + (knobs["g_wrap_v_deg"] - knobs["g_wrap_h_deg"]) * np.sin(PHI) ** 2
    angle = np.radians(knobs["g_h_angle_deg"] + (knobs["g_v_angle_deg"] - knobs["g_h_angle_deg"]) * np.sin(PHI) ** 2)
    returns = [K.rounded_return(0.0, 0.0, t, 0.0, rr, np.radians(w), 16) for t, rr, w in zip(angle, rho, wrap)]
    joins = target - np.array([r.max() for _z, r, _b in returns])
    radii = []
    for p, length, rj, theta in zip(PHI, depth, joins, angle):
        entry = (knobs["g_h_entry_frac"] if knobs["g_h_entry_frac"] == knobs["g_v_entry_frac"]
                 else knobs["g_h_entry_frac"] * np.cos(p) ** 2 + knobs["g_v_entry_frac"] * np.sin(p) ** 2)
        exit_ = (knobs["g_h_exit_frac"] if knobs["g_h_exit_frac"] == knobs["g_v_exit_frac"]
                 else knobs["g_h_exit_frac"] * np.cos(p) ** 2 + knobs["g_v_exit_frac"] * np.sin(p) ** 2)
        radii.append(float(K.core(np.array([z]), length, rj, theta, entry, exit_)[0]))
    r_h, r_d, r_v = radii[0], radii[36], radii[-1]
    ellipse = r_h * r_v / np.hypot(r_h, r_v)
    return {"z_mm": float(z), "h_mm": r_h, "diagonal_mm": r_d, "v_mm": r_v,
            "ellipse_diagonal_mm": float(ellipse), "ridge_mm": float(r_d - ellipse)}


def mesh_section_ridge(mesh_path: Path, z: float) -> dict:
    summary, xyz, tri = read_msh_summary(mesh_path, return_arrays=True)
    tris = xyz[tri] * 1000.0
    segs = S.section_segments(tris, z)
    radii, hits = S.ray_radii(segs, np.radians(np.array([0.0, 45.0, 90.0])))
    r_h, r_d, r_v = (float(v) for v in radii)
    ellipse = r_h * r_v / np.hypot(r_h, r_v)
    return {"z_mm": float(z), "h_mm": r_h, "diagonal_mm": r_d, "v_mm": r_v,
            "ellipse_diagonal_mm": float(ellipse), "ridge_mm": float(r_d - ellipse),
            "hits": [int(v) for v in hits]}


def measure(label: str, stem: str) -> dict:
    cfg_path = FOLDER / f"{stem}.yaml"
    cfg = load_config(cfg_path)
    knobs = {k: float(v) for k, v in cfg.seed_params.items()}
    block = {
        "rows": {"type": F.KIND, "schema": F.SCHEMA,
                 "implementation_sha256": F.implementation_digest()},
        "span": cfg.generator["span"], "wall_thickness_mm": cfg.generator["wall_thickness_mm"],
        "n_phi": cfg.generator["n_phi"], "n_s": cfg.generator["n_s"],
        "size_policy": cfg.generator["size_policy"], "knobs": knobs,
    }
    res = F.resolve_grid(block, cfg.brief)
    inner = res["inner_points"]
    z_term = inner[:, -1, 2]
    radius = np.linalg.norm(inner[:, :, :2], axis=2)
    crest_idx = radius.argmax(axis=1)
    crest = np.array([inner[j, crest_idx[j], :] for j in range(inner.shape[0])])
    depth = Planes(knobs["g_join_h_mm"], knobs["g_join_d_mm"], knobs["g_join_v_mm"]).at(PHI)

    mesh_dir = MESHES / stem
    mesh_path = mesh_dir / "mesh.msh"
    summary = read_msh_summary(mesh_path)
    width, height, depth_mm = full_bbox_extents_mm(summary["bbox_m"], "yz+xz")

    term_plan = plane_fit(inner[:, -1, :])
    crest_plan = plane_fit(crest)
    bumps = {
        "h_mm": float(z_term[0] - z_term[8:25].max()),
        "v_mm": float(z_term[-1] - z_term[48:65].max()),
    }
    extrema = [int(i) for i in range(1, len(z_term) - 1)
               if (z_term[i] - z_term[i - 1]) * (z_term[i + 1] - z_term[i]) < 0.0]

    ridge = [core_radii(knobs, z) for z in (60.0, 100.0, 120.0)]
    ridge_mesh = [mesh_section_ridge(mesh_path, z) for z in (60.0, 100.0, 120.0)]

    return {
        "label": label,
        "config": str(cfg_path.relative_to(ROOT)).replace("\\", "/"),
        "mesh": str(mesh_path.relative_to(ROOT)).replace("\\", "/"),
        "dofs": int(summary["n_nodes_used"]),
        "mesh_bbox_mm": {"width": float(width), "height": float(height), "depth": float(depth_mm)},
        "generator": {"mouth_w_mm": res["meta"]["mouth_w_mm"], "mouth_h_mm": res["meta"]["mouth_h_mm"],
                      "x_span_mm": res["meta"]["x_span_mm"],
                      "sampled_clearance_mm": res["meta"]["sampled_clearance_mm"],
                      "record_digest": res["meta"]["record_digest"]},
        "width_admission_mm": F.WIDTH_MAX_MM,
        "width_admitted": bool(res["meta"]["mouth_w_mm"] <= F.WIDTH_MAX_MM),
        "knobs": knobs,
        "return_radius_mm": {"h": knobs["g_rho_h_mm"], "v": knobs["g_rho_v_mm"]},
        "wrap_deg": {"h": knobs["g_wrap_h_deg"], "v": knobs["g_wrap_v_deg"],
                     "realized_turn_h": knobs["g_wrap_h_deg"] - knobs["g_h_angle_deg"],
                     "realized_turn_v": knobs["g_wrap_v_deg"] - knobs["g_v_angle_deg"]},
        "wall_angle_deg": {"h": knobs["g_h_angle_deg"], "v": knobs["g_v_angle_deg"]},
        "terminal": {
            "z_h_mm": float(z_term[0]), "z_d_mm": float(z_term[36]), "z_v_mm": float(z_term[-1]),
            "return_dz_h_mm": float(z_term[0] - depth[0]),
            "return_dz_d_mm": float(z_term[36] - depth[36]),
            "return_dz_v_mm": float(z_term[-1] - depth[-1]),
            "plan": term_plan, "local_axis_bump": bumps,
            "interior_extrema_deg": [float(DEG[i]) for i in extrema],
            "phi_deg": [float(v) for v in DEG],
            "z_profile_mm": [float(v) for v in z_term],
            "z_plane_residual_mm": [float(v) for v in
                                    (z_term - (term_plan["plane"]["a"] * inner[:, -1, 0]
                                               + term_plan["plane"]["b"] * inner[:, -1, 1]
                                               + term_plan["plane"]["c"]))],
        },
        "crest": {
            "z_h_mm": float(crest[0, 2]), "z_d_mm": float(crest[36, 2]), "z_v_mm": float(crest[-1, 2]),
            "plan": crest_plan,
            "z_profile_mm": [float(v) for v in crest[:, 2]],
        },
        "ridge_analytic": ridge,
        "ridge_mesh": ridge_mesh,
    }


def probe_metrics(knobs: dict, brief: dict) -> dict:
    """Generator-only control-space probe (no config, no mesh, no render)."""
    block = {"rows": {"type": F.KIND, "schema": F.SCHEMA,
                      "implementation_sha256": F.implementation_digest()},
             "span": "quarter", "wall_thickness_mm": 3.0, "n_phi": 73, "n_s": 257,
             "size_policy": "report_only", "knobs": dict(knobs)}
    inner = F.resolve_grid(block, brief)["inner_points"]
    z_term = inner[:, -1, 2]
    return {
        "z_h_mm": float(z_term[0]), "z_d_mm": float(z_term[36]), "z_v_mm": float(z_term[-1]),
        "plan": plane_fit(inner[:, -1, :]),
        "local_axis_bump": {"h_mm": float(z_term[0] - z_term[8:25].max()),
                            "v_mm": float(z_term[-1] - z_term[48:65].max())},
    }


def main():
    brief = load_config(FOLDER / "fav008_roll_v4_neutral.yaml").brief
    base = {k: float(v) for k, v in load_config(FOLDER / "fav008_roll_v4_neutral.yaml").seed_params.items()}
    probes = {}
    for name, change in {
        "wrap_h240_v180": {"g_wrap_h_deg": 240.0, "g_wrap_v_deg": 180.0},
        "wrap_h180_v240": {"g_wrap_h_deg": 180.0, "g_wrap_v_deg": 240.0},
        "rho_h80_v12": {"g_rho_h_mm": 80.0, "g_rho_v_mm": 12.0},
    }.items():
        probes[name] = probe_metrics({**base, **change}, brief)
    out = {"brief": "examples/briefs/home_goal_2026-12-08/home_two_way_80x60_xo900_w500_steady_2026-12-12.yaml",
           "generator": F.KIND, "implementation_digest": F.implementation_digest(),
           "definitions": {
               "terminal_rim": "last sampled inner-meridian station (visible mouth edge)",
               "crest": "maximum-radius station per inner meridian (widest lip)",
               "plan_deviation": "max |z - least-squares plane| over the fourfold-mirrored rim",
               "local_axis_bump": "axis rim z minus max rim z 15-30 deg from that axis",
               "ridge_depth": "45-deg wall radius minus ellipse radius through the H/V wall radii at the same z",
           },
           "control_space_probe": probes,
           "cases": {label: measure(label, stem) for label, stem in CASES.items()}}
    (HERE / "measurements.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("wrote", (HERE / "measurements.json").relative_to(ROOT))
    print("| case | W x H x D mesh (mm) | dofs | mouth W (gen) | term z H/D/V | term dev | crest dev | ridge 60/100/120 | bump H/V |")
    print("|---|---:|---:|---:|---|---:|---:|---|---|")
    for label, c in out["cases"].items():
        m = c["mesh_bbox_mm"]
        t = c["terminal"]
        rg = "/".join(f"{r['ridge_mm']:+.2f}" for r in c["ridge_analytic"])
        print(f"| {label} | {m['width']:.3f} x {m['height']:.3f} x {m['depth']:.3f} | {c['dofs']} | "
              f"{c['generator']['mouth_w_mm']:.3f} | {t['z_h_mm']:.2f}/{t['z_d_mm']:.2f}/{t['z_v_mm']:.2f} | "
              f"{t['plan']['max_abs_mm']:.2f} | {c['crest']['plan']['max_abs_mm']:.2f} | {rg} | "
              f"{t['local_axis_bump']['h_mm']:+.2f}/{t['local_axis_bump']['v_mm']:+.2f} |")


if __name__ == "__main__":
    main()
