"""Full-horn views of BUILT directional-sculpt v2 meshes (viz env: scratch\\vizenv\\Scripts\\python.exe).

Reads <bank>/manifest.json, mirrors each quarter mesh to the full horn and renders, per case, with ONE fixed camera
scale per group (no autozoom) and a fixed raking light:
  front (orthographic down the axis; source face tag 2 in red), front 3/4, rear 3/4, side, top,
  and a mean-curvature coloured 3/4 view.
    scratch\\vizenv\\Scripts\\python.exe tools/geometry/directional_sculpt_v2_render.py runs/directional_sculpt_v2_2026-11-28
"""
import json
import sys
from pathlib import Path

import meshio
import numpy as np
import pyvista as pv

VIEWS = ("front", "q34", "rear", "side", "top", "curv")


def load_full(msh: Path):
    m = meshio.read(msh)
    pts = m.points * 1000.0
    tris, tags = [], []
    phys = m.cell_data.get("gmsh:physical")
    for k, c in enumerate(m.cells):
        if c.type != "triangle":
            continue
        tris.append(c.data)
        tags.append(np.asarray(phys[k]) if phys is not None else np.ones(len(c.data), int))
    tri = np.vstack(tris)
    tag = np.concatenate(tags)
    parts = []
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        p = pts * np.array([sx, sy, 1.0])
        faces = np.hstack([np.full((len(tri), 1), 3), tri]).ravel()
        pd = pv.PolyData(p, faces)
        pd.cell_data["tag"] = tag
        parts.append(pd)
    return parts[0].merge(parts[1:]).clean(tolerance=1e-6)


def light(pl, pos):
    pl.remove_all_lights()
    pl.add_light(pv.Light(position=pos, focal_point=(0, 0, 80), intensity=0.85, light_type="scene light"))
    pl.add_light(pv.Light(position=(0, 0, 600), focal_point=(0, 0, 0), intensity=0.25, light_type="scene light"))


def shot(mesh, out, view, scale, label):
    pl = pv.Plotter(off_screen=True, window_size=(900, 700))
    pl.set_background("white")
    zc = float(mesh.points[:, 2].mean())
    cams = {"front": [(0, 0, 900), (0, 0, zc), (0, 1, 0)], "q34": [(520, 330, 700), (0, 0, zc), (0, 1, 0)],
            "rear": [(-520, 330, -650), (0, 0, zc), (0, 1, 0)], "side": [(900, 0, zc), (0, 0, zc), (0, 1, 0)],
            "top": [(0, 900, zc), (0, 0, zc), (0, 0, -1)], "curv": [(520, 330, 700), (0, 0, zc), (0, 1, 0)]}
    if view == "curv":
        c = mesh.extract_surface().curvature("mean")
        lim = np.nanpercentile(np.abs(c), 97)
        pl.add_mesh(mesh, scalars=np.clip(c, -lim, lim), cmap="coolwarm", clim=(-lim, lim), show_scalar_bar=False,
                    smooth_shading=True)
    else:
        wall = mesh.extract_cells(np.where(mesh.cell_data["tag"] != 2)[0])
        pl.add_mesh(wall, color="#b9bcc2", smooth_shading=True, specular=0.15, diffuse=0.9, ambient=0.15)
        src = mesh.extract_cells(np.where(mesh.cell_data["tag"] == 2)[0])
        if src.n_cells:
            pl.add_mesh(src, color="#d41159")
    light(pl, (-500, 450, -650) if view == "rear" else (-500, 450, 650))
    pl.camera_position = cams[view]
    pl.camera.parallel_projection = True
    pl.camera.parallel_scale = scale
    pl.add_text(f"{label}  [{view}]", font_size=9, color="black")
    if view == "front":
        pl.add_text(f"view half-height {scale:.0f} mm", position="lower_right", font_size=8, color="black")
    pl.screenshot(str(out))
    pl.close()


def main():
    bank = Path(sys.argv[1])
    only = set(sys.argv[2:])
    man = json.loads((bank / "manifest.json").read_text())
    scale = {}
    for cid, row in man.items():
        d = row.get("descriptors") or {}
        g = row.get("group")
        scale[g] = max(scale.get(g, 0.0), 0.47 * max(d.get("outer_W_mm", 0.0) / 1.29, d.get("outer_H_mm", 0.0), d.get("outer_D_mm", 0.0) * 1.25))
    for cid, row in man.items():
        if only and cid not in only:
            continue
        msh = bank / cid / "mesh" / "mesh.msh"
        if row.get("status") != "meshed" or not msh.exists():
            print(cid, "skip", row.get("status"))
            continue
        mesh = load_full(msh)
        od = bank / cid / "views"
        od.mkdir(exist_ok=True)
        for v in VIEWS:
            shot(mesh, od / f"{v}.png", v, scale[row.get("group")], cid)
        print(cid, "ok", flush=True)


if __name__ == "__main__":
    main()
