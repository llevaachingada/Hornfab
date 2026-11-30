"""3D throat views of the BUILT throat-sculpt meshes (viz env: scratch\\vizenv\\Scripts\\python.exe).

Mirrors the quarter mesh to full, clips to z < ZCUT, and renders (1) looking into the throat from the mouth
side and (2) a half cut-away (y > 0 removed) seen from the side, coloured by z. One plotter per view.
    scratch\\vizenv\\Scripts\\python.exe docs/evidence/throat_sculpt_anatomy_2026-11-28/throat_3d_views.py
"""
from pathlib import Path

import meshio
import numpy as np
import pyvista as pv

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
MESH = REPO / "scratch" / "geomcheck" / "sculpt" / "meshes"
CASES = ["B0s_station", "S_h10", "S_h20", "S_four30", "P20_h", "PA20_h", "P20_v", "X_bldlike_h", "X_bldfit_h"]
ZCUT = 70.0


def full(case):
    m = meshio.read(MESH / case / "mesh.msh")
    pts = m.points * 1000.0
    tri = np.vstack([c.data for c in m.cells if c.type == "triangle"])
    parts = []
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        p = pts * np.array([sx, sy, 1.0])
        faces = np.hstack([np.full((len(tri), 1), 3), tri]).ravel()
        parts.append(pv.PolyData(p, faces))
    s = parts[0].merge(parts[1:]).clean(tolerance=1e-6)
    return s.clip(normal=(0, 0, 1), origin=(0, 0, ZCUT), invert=True)


def shot(mesh, out, view):
    pl = pv.Plotter(off_screen=True, window_size=(700, 700))
    pl.set_background("white")
    if view == "into":
        mesh = mesh.clip(normal=(0, 0, -1), origin=(0, 0, 0.5), invert=True)  # drop the back plate
        pl.add_mesh(mesh, scalars=mesh.points[:, 2], cmap="viridis", clim=(0, ZCUT), show_scalar_bar=False,
                    smooth_shading=True)
        pl.camera_position = [(0, 0, 260), (0, 0, 0), (0, 1, 0)]
        pl.camera.parallel_projection = True
        pl.camera.parallel_scale = 75
        pl.add_mesh(pv.Circle(radius=18.0, resolution=120).translate((0, 0, 0.6)), color="red", style="wireframe",
                    line_width=3)
    else:
        mesh = mesh.clip(normal=(0, 1, 0), origin=(0, 0.0, 0))
        pl.add_mesh(mesh, scalars=mesh.points[:, 2], cmap="viridis", clim=(0, ZCUT), show_scalar_bar=False,
                    smooth_shading=True, show_edges=True, edge_color="#555555", line_width=0.3)
        pl.camera_position = [(260, -260, 150), (0, 0, 30), (0, 0, 1)]
        pl.camera.parallel_projection = True
        pl.camera.parallel_scale = 70
    pl.add_text(f"{out.stem}", font_size=10, color="black")
    pl.screenshot(str(out))
    pl.close()


def main():
    od = HERE / "views"
    od.mkdir(exist_ok=True)
    for c in CASES:
        m = full(c)
        shot(m, od / f"{c}__into.png", "into")
        shot(m, od / f"{c}__cut.png", "cut")
        print(c, "ok")


if __name__ == "__main__":
    main()
