"""Extra pyvista views (top, rear, straight mouth) of the saved fav008_roll_v4 solver meshes.

Viz env only (pyvista + meshio), same style as the 2026-12-12 roll_v2_views.py:
    "%LOCALAPPDATA%/hornlab/vizenv/Scripts/python.exe" render_extra.py --out DIR label=PATH ...

PATH is a mesh.msh or a directory containing mesh.msh.  Nothing is solver/GPU-compute; this is a
short off-screen display render of the actual saved mesh.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import meshio
import numpy as np
import pyvista as pv

pv.OFF_SCREEN = True


def load(path: str) -> pv.PolyData:
    m = meshio.read(path)
    tris = np.asarray([c.data for c in m.cells if c.type == "triangle"][0], dtype=np.int64)
    pts = np.asarray(m.points, float) * 1000.0
    if pts[:, 0].min() >= -1e-6 and pts[:, 1].min() >= -1e-6:
        n = len(pts)
        p2 = pts.copy(); p2[:, 0] *= -1.0
        half = np.vstack([pts, p2]); hf = np.vstack([tris, tris[:, ::-1] + n])
        p3 = half.copy(); p3[:, 1] *= -1.0
        pts = np.vstack([half, p3]); tris = np.vstack([hf, hf[:, ::-1] + len(half)])
    faces = np.c_[np.full(len(tris), 3), tris].ravel()
    return pv.PolyData(pts, faces).clean(tolerance=1e-5)


def render(surf: pv.PolyData, view: str, out: Path) -> None:
    c = np.array(surf.center)
    ext = float(np.ptp(np.array(surf.points), axis=0).max())
    p = pv.Plotter(off_screen=True, window_size=(1200, 900))
    p.set_background("#1c1c1c")
    p.add_mesh(surf, color="#9a9a9a", show_edges=True, edge_color="#333333",
               line_width=0.22, smooth_shading=False, lighting=True)
    if view == "top":
        p.camera_position = [tuple(c + np.array([0.0, ext * 2.6, 0.0])), tuple(c), (0.0, 0.0, 1.0)]
        p.enable_parallel_projection()
        p.camera.zoom(1.05)
    elif view == "mouth":
        p.camera_position = [tuple(c + np.array([0.0, 0.0, ext * 2.6])), tuple(c), (0.0, 1.0, 0.0)]
        p.enable_parallel_projection()
        p.camera.zoom(1.05)
    elif view == "rear":
        d = np.array([1.0, 0.55, -0.45], float)
        d /= np.linalg.norm(d)
        p.camera_position = [tuple(c + d * ext * 2.6), tuple(c), (0.0, 1.0, 0.0)]
        p.camera.view_angle = 30
    else:
        raise SystemExit(f"unknown view {view}")
    p.add_text({"top": "top (plan, x-z)", "mouth": "mouth (along axis)",
                "rear": "rear 3/4 (throat side)"}[view], font_size=11, color="white")
    p.screenshot(out)
    p.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("targets", nargs="+", help="label=PATH or PATH")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for target in args.targets:
        label, _, path = target.rpartition("=") if "=" in target else ("", "", target)
        p = Path(path)
        mesh = p if p.suffix == ".msh" else p / "mesh.msh"
        if not mesh.exists():
            raise SystemExit(f"no mesh at {mesh}")
        surf = load(str(mesh))
        label = label or p.stem
        print("ok", label, "bounds_mm", [round(float(v), 3) for v in surf.bounds])
        for view in ("top", "mouth", "rear"):
            render(surf, view, out / f"{label}_{view}.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
