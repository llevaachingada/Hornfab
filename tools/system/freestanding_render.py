"""Render freestanding horn placements from stored meshes (CPU, evidence only).

Owner 2026-12-14 demonstration: the same stored horn mesh at explicit
translations, cabinet + woofer frame as exact solids, cone disc shown as a
*projection* diagnostic only.  Each panel row reports the exact cabinet and
frame-prism clearances, the front-view cone-shadow fraction (never a refusal),
and the minimum z of horn material projecting inside the cone disc.

    .venv\\Scripts\\python.exe tools\\system\\freestanding_render.py ^
        --out-dir docs\\evidence\\freestanding_placement_2026-12-14
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from assembly_render import _equal_3d, _perspective, _poly, _rect  # noqa: E402
from hornlab_search.system.boundarylab import collision  # noqa: E402
from hornlab_search.system.placement.feasibility import (  # noqa: E402
    Prism,
    projected_cone_shadow,
    triangle_prism_distance,
)

REPO = Path(__file__).resolve().parents[2]
DEFAULT_HORN = REPO / "system_runs/system/ref_case/horn_full/" \
    "lecleach_rollback_1in_v6_9e02db06ecc3/mesh.msh"
DEFAULT_BODY = REPO / "tests/system/fixtures/placement/bl_horn_assembly/exterior.msh"

CABINET = (320.0, 500.0, 360.0)          # Nov22 cabinet W x H x D mm
FRAME_OD_MM = 315.2                      # 12PR300 frame (evidence d2 JSON)
FRAME_DEPTH_MM = 140.6
DRIVER_Y_MM = 98.0                       # Nov22 mounted driver centre
MOVING_DIAMETER_PROXY_MM = 260.5         # area-equivalent (Sd), labelled proxy
C_REQ_MM = 3.0

POSES = [
    ("01_above_top_P1", (0.0, 369.673, 0.0)),
    ("02_overhang_front_P2b", (0.0, 268.674, 13.0)),
    ("03_cone_overlap_clear_P3", (0.0, 268.674, 40.0)),
    ("04_true_collision_refused_P2", (0.0, 268.674, 0.0)),
]


def _min_z_inside_cone_disc(pts_mm, tris, *, cy_mm, radius_mm):
    """Minimum z (mm) of horn vertices/centroids projecting inside the disc."""
    tri_pts = pts_mm[tris]
    samples = np.vstack([tri_pts.reshape(-1, 3),
                         tri_pts.mean(axis=1)])
    inside = (samples[:, 0] ** 2 + (samples[:, 1] - cy_mm) ** 2) <= radius_mm ** 2
    if not bool(np.any(inside)):
        return None
    return float(samples[inside, 2].min())


def measure(surface, translation_mm):
    placed = collision.transform_surface(surface, translation_mm=translation_mm)
    w, h, d = CABINET
    box = collision.box_from_cabinet_mm(width_mm=w, height_mm=h, depth_mm=d)
    cab = collision.triangle_surface_box_distance_v2(placed, box, cutoff_m=0.05)
    frame = Prism(centre_xy_mm=(0.0, DRIVER_Y_MM), radius_mm=FRAME_OD_MM / 2.0,
                  z0_mm=-FRAME_DEPTH_MM, z1_mm=0.0, label="woofer_frame")
    finfo = triangle_prism_distance(placed, frame, cutoff_m=0.05)
    pts_mm = placed.points * 1e3
    shadow = projected_cone_shadow(
        placed, centre_xy_mm=(0.0, DRIVER_Y_MM),
        radius_mm=MOVING_DIAMETER_PROXY_MM / 2.0,
        radius_mode="moving_diameter_area_equivalent_proxy", step_mm=1.0)
    refused = bool(cab["intersecting"]) or bool(finfo["intersecting"]) \
        or float(cab["min_distance_m"]) * 1e3 < C_REQ_MM - 1e-9 \
        or float(finfo["min_distance_m"]) * 1e3 < C_REQ_MM - 1e-9
    return {
        "translation_mm": [float(v) for v in translation_mm],
        "cabinet_clearance_mm": float(cab["min_distance_m"]) * 1e3,
        "cabinet_intersecting": bool(cab["intersecting"]),
        "cabinet_exact": bool(cab["exact"]),
        "frame_clearance_mm": float(finfo["min_distance_m"]) * 1e3,
        "frame_intersecting": bool(finfo["intersecting"]),
        "frame_exact": bool(finfo["exact"]),
        "cone_shadow": shadow,
        "min_z_mm_material_inside_cone_disc": _min_z_inside_cone_disc(
            pts_mm, placed.triangles, cy_mm=DRIVER_Y_MM,
            radius_mm=MOVING_DIAMETER_PROXY_MM / 2.0),
        "verdict": "REFUSED" if refused else "CLEAR",
        "qualified_verdict": ("REFUSED" if refused else
                              "CLEAR_CABINET_FRAME_ONLY__SWEEP_SUPPORT_UNPROVEN"),
        "note": "cone sweep (surround height + declared xmech) undeclared for "
                "12PR300 in catalog geometry: sweep status UNPROVEN; cabinet "
                "and frame clearances above are exact",
    }


def render_pose(name, surface, body_pts, body_tris, result, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle

    placed = collision.transform_surface(
        surface, translation_mm=tuple(result["translation_mm"]))
    horn_pts = placed.points * 1e3
    horn_tris = placed.triangles
    w, h, d = CABINET
    x0, y0, z0, x1, y1, z1 = -w / 2, -h / 2, -d, w / 2, h / 2, 0.0
    hb = [horn_pts.min(axis=0), horn_pts.max(axis=0)]

    fig = plt.figure(figsize=(15.5, 11.0), dpi=130)
    grid = fig.add_gridspec(2, 2, hspace=0.20, wspace=0.14,
                            left=0.06, right=0.985, top=0.82, bottom=0.07)

    ax = fig.add_subplot(grid[0, 0])
    _rect(ax, x0, y0, x1, y1, color="#222222", lw=1.6)
    _poly(ax, body_pts, body_tris, (0, 1), "#cfd8e3", 0.30, 1)
    ax.add_patch(Circle((0, DRIVER_Y_MM), MOVING_DIAMETER_PROXY_MM / 2.0,
                        fill=False, color="#c0392b", lw=1.4, ls="--",
                        label="cone disc (projection only)"))
    ax.add_patch(Circle((0, DRIVER_Y_MM), FRAME_OD_MM / 2.0,
                        fill=False, color="#7d3c98", lw=1.0, ls=":",
                        label="woofer frame OD"))
    _poly(ax, horn_pts, horn_tris, (0, 1), "#2f6fb5", 0.42, 3)
    ax.set_title("Front (x-y): overlap here is projection, not collision", fontsize=10)
    ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]"); ax.set_aspect("equal")
    ax.legend(fontsize=7, loc="lower left")

    ax = fig.add_subplot(grid[0, 1])
    _rect(ax, z0, y0, z1, y1, color="#222222", lw=1.6)
    _poly(ax, body_pts, body_tris, (2, 1), "#cfd8e3", 0.30, 1)
    _poly(ax, horn_pts, horn_tris, (2, 1), "#2f6fb5", 0.42, 3)
    ax.axvline(0.0, color="#c0392b", lw=0.7, ls=":", label="baffle z=0")
    ax.axhline(y1, color="#c0392b", lw=0.6, ls=":")
    ax.set_title("Side (z-y): physical gap lives here", fontsize=10)
    ax.set_xlabel("z [mm] (forward +)"); ax.set_ylabel("y [mm]"); ax.set_aspect("equal")

    ax = fig.add_subplot(grid[1, 0])
    _rect(ax, x0, z0, x1, z1, color="#222222", lw=1.6)
    _poly(ax, body_pts, body_tris, (0, 2), "#cfd8e3", 0.30, 1)
    _poly(ax, horn_pts, horn_tris, (0, 2), "#2f6fb5", 0.42, 3)
    ax.axhline(0.0, color="#c0392b", lw=0.7, ls=":")
    ax.set_title("Top/plan (x-z)", fontsize=10)
    ax.set_xlabel("x [mm]"); ax.set_ylabel("z [mm] (forward +)"); ax.set_aspect("equal")

    ax = fig.add_subplot(grid[1, 1], projection="3d")
    _perspective(ax, horn_pts, horn_tris, "#2f6fb5")
    _perspective(ax, body_pts, body_tris, "#b8c2cf", alpha=0.30)
    ax.set_title("Perspective", fontsize=10)
    ax.set_xlabel("x"); ax.set_ylabel("z"); ax.set_zlabel("y")
    ax.view_init(elev=18, azim=-58)
    _equal_3d(ax, np.vstack([horn_pts, body_pts]))

    shadow = result["cone_shadow"]
    min_z = result["min_z_mm_material_inside_cone_disc"]
    txt = (
        f"{name}  translation (x,y,z) = {result['translation_mm']} mm\n"
        f"exact cabinet clearance = {result['cabinet_clearance_mm']:.3f} mm "
        f"(intersecting={result['cabinet_intersecting']}, exact={result['cabinet_exact']})   "
        f"exact frame clearance = {result['frame_clearance_mm']:.3f} mm "
        f"(intersecting={result['frame_intersecting']})\n"
        f"cone projection overlap = {shadow['overlap_area_mm2']:.0f} mm2 "
        f"({shadow['overlap_fraction'] * 100:.1f}% of disc, diagnostic only)   "
        f"min z of material inside cone disc = "
        f"{'none' if min_z is None else f'{min_z:.1f}' + ' mm'}\n"
        f"VERDICT (cabinet+frame exact, c_req={C_REQ_MM:.0f} mm): {result['verdict']}"
    )
    plt.suptitle("Freestanding placement - stored Nov22 horn mesh (lecleach_rollback_1in_v6)",
                 fontsize=12, y=0.978)
    fig.text(0.06, 0.945, txt, fontsize=9.0, family="DejaVu Sans Mono", va="top",
             color="#c0392b" if result["verdict"] == "REFUSED" else "#145a32")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--horn", default=str(DEFAULT_HORN))
    parser.add_argument("--body", default=str(DEFAULT_BODY))
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)

    surface = collision.read_surface(args.horn, label="horn")
    body = collision.read_surface(args.body, label="cabinet_exterior")
    body_pts, body_tris = body.points * 1e3, body.triangles
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for name, translation in POSES:
        result = measure(surface, translation)
        out = render_pose(name, surface, body_pts, body_tris, result,
                          out_dir / f"{name}.png")
        records.append({"pose": name, "png": out.name, **result})
        print(json.dumps({"pose": name, "verdict": result["verdict"],
                          "cabinet_mm": result["cabinet_clearance_mm"],
                          "frame_mm": result["frame_clearance_mm"],
                          "shadow_fraction": result["cone_shadow"]["overlap_fraction"],
                          "min_z_inside_disc_mm":
                              result["min_z_mm_material_inside_cone_disc"]}))
    payload = {
        "horn_mesh": str(Path(args.horn)),
        "cabinet_mm": list(CABINET),
        "driver": {"frame_od_mm": FRAME_OD_MM, "frame_depth_mm": FRAME_DEPTH_MM,
                   "center_y_mm": DRIVER_Y_MM,
                   "moving_diameter_proxy_mm": MOVING_DIAMETER_PROXY_MM},
        "c_req_mm": C_REQ_MM,
        "method": "exact_triangle_box_v2 + exact_triangle_prism_v1 (frame)",
        "poses": records,
    }
    (out_dir / "measurements.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({"ok": True, "out_dir": str(out_dir)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
