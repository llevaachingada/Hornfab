"""Render and section the archived E6 and V-neck meshes on common physical scales."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
import numpy as np
import pyvista as pv
from PIL import Image, ImageDraw, ImageFont, ImageOps

import directional_sculpt_v2_render as shared_render

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D

BACKGROUND = "#f5f6f7"
INK = "#182630"
WALL_TAG = 1
VIEW_SIZE = (760, 500)
# Camera vectors point from a shared target toward the lens, in model x/y/z.
VIEWS = {
    "front_open": ((0, 0, 1), (0, 1, 0), "Front, source disk hidden"),
    "rear_upright": ((0.59, 1, -0.41), (0, 0, -1), "Driver-up rear three-quarter"),
    "v_side_upright": ((1, 0, 0), (0, 0, -1), "Driver-up V side"),
}


def mesh_view(mesh, camera, centre, scale):
    look, up, _ = camera
    plotter = pv.Plotter(off_screen=True, window_size=VIEW_SIZE)
    try:
        plotter.set_background(BACKGROUND)
        plotter.add_mesh(mesh, color="#8da8ba", smooth_shading=True,
                         ambient=0.29, diffuse=0.82, specular=0.12, specular_power=18)
        position = centre + 950 * np.asarray(look, dtype=float)
        plotter.camera_position = [tuple(position), tuple(centre), up]
        plotter.camera.parallel_projection = True
        plotter.camera.parallel_scale = scale
        plotter.remove_all_lights()
        plotter.add_light(pv.Light(position=position + (240, 360, -190), focal_point=centre,
                                   intensity=0.78, light_type="scene light"))
        plotter.add_light(pv.Light(position=position + (-240, -360, 190), focal_point=centre,
                                   intensity=0.42, light_type="scene light"))
        return Image.fromarray(plotter.screenshot(return_img=True)).convert("RGB")
    finally:
        plotter.close()


def font(size, bold=False):
    return ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)


def contact_sheet(pictures, labels, photo=None):
    width, height = VIEW_SIZE
    header = 101
    label_h = 39
    row_h = height + label_h + 12
    count = len(labels) + (1 if photo else 0)
    sheet = Image.new("RGB", (3 * (width + 10) + 16, header + count * row_h + 10), BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    draw.text((24, 16), "E6 vertical throat transition", font=font(31, bold=True), fill=INK)
    draw.text((24, 57), "Built wall meshes · fixed orthographic cameras and millimetre scale within each view",
              font=font(19), fill="#455862")
    for index, label in enumerate(labels):
        y = header + index * row_h
        for col, (view, (_, _, title)) in enumerate(VIEWS.items()):
            x = 18 + col * (width + 10)
            draw.text((x + 11, y + 7), f"{label}  |  {title}", font=font(20, bold=True), fill=INK)
            sheet.paste(pictures[(label, view)], (x, y + label_h))
    if photo:
        y = header + len(labels) * row_h
        with Image.open(photo) as file:
            picture = ImageOps.contain(ImageOps.exif_transpose(file).convert("RGB"), (width * 2, height))
        draw.text((29, y + 7), "Owner photo · perspective reference, unscaled", font=font(20, bold=True), fill=INK)
        sheet.paste(picture, ((sheet.width - picture.width) // 2, y + label_h))
    return sheet


def half_section(mesh, plane, axis):
    slc = mesh.slice(normal=plane, origin=(0, 0, 0))
    polyline = slc.lines
    endpoints = []
    start = 0
    while start < len(polyline):
        n = polyline[start]
        indices = polyline[start + 1:start + n + 1]
        points = slc.points[indices][:, [2, axis]]
        for p, q in zip(points[:-1], points[1:], strict=True):
            if p[1] >= -1e-7 and q[1] >= -1e-7:
                endpoints.append([p, q])
        start += n + 1
    if not endpoints:
        raise ValueError("built wall mesh did not intersect a requested throat plane")
    return np.asarray(endpoints)


def section_sheet(out, cases, walls):
    figure_height = 2.65 * len(cases) + 1.7
    fig, panels = plt.subplots(len(cases), 2, figsize=(11.2, figure_height),
                               squeeze=False, sharex=True, sharey=True, dpi=170)
    fig.patch.set_facecolor(BACKGROUND)
    fig.suptitle("Throat sections at the H and V symmetry planes", x=0.09, y=1 - 0.13 / figure_height,
                 ha="left", weight="bold", fontsize=17, color=INK)
    with np.load(cases[0][1] / "rows.npz", allow_pickle=False) as rows:
        reference_v = rows["inner"][-1]
    for i, (name, case_dir) in enumerate(cases):
        with np.load(case_dir / "rows.npz", allow_pickle=False) as rows:
            grid = rows["inner"]
        for col, (azimuth, normal, axis, station) in enumerate(
            (("H", (0, 1, 0), 0, 0), ("V", (1, 0, 0), 1, -1))
        ):
            ax = panels[i, col]
            ax.set_facecolor(BACKGROUND)
            ax.add_collection(LineCollection(half_section(walls[name], normal, axis),
                                             colors="#326986", linewidths=1.55, zorder=2))
            if i and azimuth == "V":
                ax.plot(reference_v[:, 2], reference_v[:, 1], ":", color="#617078", lw=1.3, zorder=3)
            ax.plot(grid[station, :, 2], grid[station, :, axis], "--", color="#bc6540",
                    lw=1.0, zorder=3)
            ax.set(xlim=(0, 68), ylim=(9, 50), ylabel="Radius (mm)")
            ax.grid(alpha=0.28)
            ax.set_title(f"{name}  |  {azimuth} meridian", loc="left", fontsize=11, color=INK, weight="bold")
            if i == len(cases) - 1:
                ax.set_xlabel("Depth from source (mm)")
    legend = [
        Line2D([], [], color="#326986", label="Actual mesh cut (inner and outer wall)"),
        Line2D([], [], linestyle="--", color="#bc6540", label="Emitted inner-wall stations"),
    ]
    if len(cases) > 1:
        legend.append(Line2D([], [], linestyle=":", color="#617078", label="E6 V reference"))
    fig.legend(handles=legend, loc="lower center", ncol=len(legend), frameon=False,
               bbox_to_anchor=(0.5, 0.11 / figure_height))
    fig.subplots_adjust(left=0.09, right=0.98, top=1 - 0.80 / figure_height,
                        bottom=0.94 / figure_height, wspace=0.24, hspace=0.45)
    fig.savefig(out, facecolor=fig.get_facecolor())
    plt.close(fig)


def camera_scale(relative_points):
    required_half_height = []
    aspect = VIEW_SIZE[0] / VIEW_SIZE[1]
    for look, up, _ in VIEWS.values():
        direction = np.array(look) / np.linalg.norm(look)
        horizontal = np.cross(up, direction)
        horizontal /= np.linalg.norm(horizontal)
        vertical = np.cross(direction, horizontal)
        required_half_height.extend(
            [float(np.abs(relative_points @ vertical).max()),
             float(np.abs(relative_points @ horizontal).max()) / aspect]
        )
    return 1.13 * max(required_half_height)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive_case", type=Path)
    parser.add_argument("bank", type=Path)
    parser.add_argument("--case", nargs="*", default=["V14", "V21", "V26"])
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--photo", type=Path)
    args = parser.parse_args()
    cases = [("E6 replay", args.archive_case)] + [(name, args.bank / name) for name in args.case]
    walls = {}
    for name, directory in cases:
        mesh = shared_render.load_full(directory / "mesh" / "mesh.msh")
        walls[name] = mesh.extract_cells(np.flatnonzero(mesh.cell_data["tag"] == WALL_TAG)).extract_surface(
            algorithm="dataset_surface")
    all_points = np.concatenate([m.points for m in walls.values()])
    centre = np.array([0.0, 0.0, 0.5 * (all_points[:, 2].max() + all_points[:, 2].min())])
    scale = camera_scale(all_points - centre)
    args.out.mkdir(parents=True, exist_ok=False)
    pictures = {}
    for name, wall in walls.items():
        for view, camera in VIEWS.items():
            pictures[(name, view)] = mesh_view(wall, camera, centre, scale)
            pictures[(name, view)].save(args.out / f"{name.replace(' ', '_')}_{view}.png")
        print(f"{name}: wall triangles {wall.n_cells}, view height {2 * scale:.1f} mm", flush=True)
    contact_sheet(pictures, list(walls)).save(args.out / "vneck_contact_sheet.png")
    if args.photo:
        contact_sheet(pictures, list(walls), args.photo).save(args.out / "vneck_owner_reference.png")
    section_sheet(args.out / "vneck_throat_sections.png", cases, walls)
    print(f"Rendered {len(cases)} cases and their H/V cuts to {args.out}", flush=True)


if __name__ == "__main__":
    main()
