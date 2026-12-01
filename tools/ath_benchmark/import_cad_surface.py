"""Import an original CAD reference (STL/STEP) into the ATH surface bank contract.

The reference bank's geometry tools (``geom_atlas.py``, ``surface_compare.py``) read the Ath export
contract: an ``.npz`` with ``xyz_mm`` (N,3), ``tri`` (M,3), ``phys`` (M,), ``tag_ids`` and
``tag_names``. The acquisition phase collected original CAD (Slot 2021 STL, TwinRay STEP, Sheeple
STEP/STL, Tritonia-Mefisto STEP/STL, ATHEX/ST260/MAXVAR STEP+STL) that no tool could read, so the
bank stopped at the Ath-generated cases.

This tool turns such a file into that contract **without** claiming it is an Ath export:

* STL  -> ``meshio`` triangles.
* STEP -> gmsh OCC import + a fixed-resolution 2D surface mesh (the same gmsh entry the mesher's
  CAD path uses; no new writer).

Frame normalisation (recorded in the sidecar JSON, never implicit):

* units -> millimetres (``auto`` assumes metres when the largest extent is < 10);
* horn depth = the shortest bbox extent (any horn is wider/taller than deep) unless ``--depth-axis``;
* the horn axis is the centroid of the innermost vertex ring (works for a closed print solid whose
  outer shell surrounds the acoustic wall);
* the throat ring is placed at ``z = 0`` and the mouth is at positive z.

Classification is explicit (``geometry_class``): ``original_cad`` for an author STL/STEP,
``version_converted`` when the format was regenerated (never claimed as native).

Usage::

    .venv\\Scripts\\python.exe -m tools.ath_benchmark.import_cad_surface \
        --src "reference/.../slot/slot.stl" --label slot_2021 --out reference/.../cad/imported
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

_STEP_SUFFIXES = {".step", ".stp", ".iges", ".igs"}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _read_stl(path: Path) -> tuple[np.ndarray, np.ndarray]:
    import meshio

    mesh = meshio.read(path)
    tri = np.asarray(mesh.cells_dict.get("triangle"), dtype=np.int64)
    if tri.size == 0:
        raise SystemExit(f"{path}: no triangle cells (a point/line CAD is not a surface reference)")
    return np.asarray(mesh.points, dtype=float), tri


def _read_step(path: Path, res_mm: float) -> tuple[np.ndarray, np.ndarray]:
    """Triangulate a STEP surface with gmsh OCC at a fixed target size."""
    import gmsh

    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.add("ref")
        gmsh.model.occ.importShapes(str(path), highestDimOnly=True)
        gmsh.model.occ.synchronize()
        gmsh.option.setNumber("Mesh.MeshSizeMax", float(res_mm))
        gmsh.option.setNumber("Mesh.MeshSizeMin", float(res_mm) * 0.25)
        gmsh.option.setNumber("Mesh.Algorithm", 6)
        gmsh.model.mesh.generate(2)
        etypes, _, enodes = gmsh.model.mesh.getElements(dim=2)
        tris = []
        for et, nodes in zip(etypes, enodes):
            if et != 2:  # 2 = 3-node triangle
                continue
            tris.append(np.asarray(nodes, dtype=np.int64).reshape(-1, 3))
        if not tris:
            raise SystemExit(f"{path}: gmsh produced no triangle surface elements")
        tag, coords, _ = gmsh.model.mesh.getNodes()
        order = np.argsort(tag)
        xyz = np.asarray(coords, dtype=float).reshape(-1, 3)[order]
        remap = np.zeros(int(tag.max()) + 1, dtype=np.int64)
        remap[tag.astype(np.int64)] = np.arange(tag.size)
        tri = np.vstack([remap[t] for t in tris])
        return xyz, tri
    finally:
        gmsh.finalize()


def _solid_note(tri: np.ndarray) -> str | None:
    e = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
    _, counts = np.unique(e, axis=0, return_counts=True)
    if int((counts == 1).sum()) == 0:
        return ("closed manifold (solid): outer shell and rim are present; rays take the first hit, "
                "which is the acoustic wall")
    return None


def _estimate_axis_and_throat(pts: np.ndarray, depth_axis: int
                              ) -> tuple[float, float, float, float]:
    """(x0, y0, z_throat, throat_radius) from the innermost vertex ring."""
    others = [i for i in range(3) if i != depth_axis]
    x, y, z = pts[:, others[0]], pts[:, others[1]], pts[:, depth_axis]
    x0, y0 = float(x.mean()), float(y.mean())
    r = np.hypot(x - x0, y - y0)
    for _ in range(4):
        cut = np.percentile(r, 2.0)
        sel = r <= max(cut, 1e-9)
        if sel.sum() < 6:
            break
        x0, y0 = float(x[sel].mean()), float(y[sel].mean())
        r = np.hypot(x - x0, y - y0)
    rmin = float(np.percentile(r, 0.5))
    ring = r <= max(1.3 * rmin, rmin + 1.0)
    # the throat PLANE is the start of the innermost ring (a delayed-expansion horn holds the ring
    # over several mm; the median would put the origin inside the horn)
    z_throat = float(np.percentile(z[ring], 2.0)) if ring.any() else float(z.min())
    return x0, y0, z_throat, rmin


def _normalise(points: np.ndarray, tri: np.ndarray, *, flip_z: bool | None,
               units: str, depth_axis: int | None = None) -> tuple[np.ndarray, np.ndarray, dict]:
    pts = np.asarray(points, dtype=float).copy()
    ext0 = pts.max(0) - pts.min(0)
    notes: list[str] = []
    scale = 1.0
    if units == "auto" and float(ext0.max()) < 10.0:
        scale = 1000.0
        notes.append(f"units: largest extent {ext0.max():.3f} -> metres assumed, scaled x1000")
    elif units == "m":
        scale = 1000.0
        notes.append("units: forced metres -> scaled x1000")
    pts *= scale
    ext = pts.max(0) - pts.min(0)

    if depth_axis is None:
        depth_axis = int(np.argmin(ext))
        rule = "shortest extent"
    else:
        depth_axis = int(depth_axis)
        rule = "explicit --depth-axis"
    others = [i for i in range(3) if i != depth_axis]
    others.sort(key=lambda i: ext[i], reverse=True)   # x = wider lateral, y = the other
    axis_map = {"x": int(others[0]), "y": int(others[1]), "z": int(depth_axis)}

    x0, y0, z_throat, throat_r = _estimate_axis_and_throat(pts, depth_axis)
    pts = pts[:, [axis_map["x"], axis_map["y"], axis_map["z"]]]
    pts[:, 0] -= x0
    pts[:, 1] -= y0

    r = np.hypot(pts[:, 0], pts[:, 1])
    z = pts[:, 2]
    z_mouth = float(z[int(np.argmax(r))])
    direction = 1.0 if z_mouth >= z_throat else -1.0
    if flip_z is True and direction > 0:
        direction = -1.0
    elif flip_z is False and direction < 0:
        direction = 1.0
    if direction < 0:
        pts[:, 2] = -pts[:, 2]
        z_throat = -z_throat
        notes.append("z reversed so the throat ring is at low z")
    pts[:, 2] -= z_throat
    notes.append(f"depth axis <- source axis {depth_axis} ({rule}); x<-{others[0]}, "
                 f"y<-{others[1]}; axis at ({x0:.2f}, {y0:.2f}) mm; throat ring r~{throat_r:.2f} mm")
    return pts, tri, {"axis_map": axis_map, "units_scale": scale, "flipped_z": direction < 0,
                      "throat_radius_est_mm": throat_r, "axis_xy_mm": [x0, y0],
                      "throat_source_z_mm": z_throat, "notes": notes}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--out", type=Path, required=True, help="output directory (writes <label>.npz)")
    ap.add_argument("--units", choices=("auto", "mm", "m"), default="auto")
    ap.add_argument("--res-mm", type=float, default=1.5, help="STEP triangulation target size")
    ap.add_argument("--flip-z", dest="flip_z", action="store_true", default=None)
    ap.add_argument("--no-flip-z", dest="flip_z", action="store_false")
    ap.add_argument("--depth-axis", type=int, default=None, choices=(0, 1, 2),
                    help="source axis that is the horn depth (default: shortest extent)")
    ap.add_argument("--geometry-class", default="original_cad",
                    choices=("original_cad", "version_converted", "author_mesh", "derived"))
    ap.add_argument("--note", default="")
    args = ap.parse_args(argv)

    src: Path = args.src
    if not src.is_file():
        raise SystemExit(f"source not found: {src}")
    suffix = src.suffix.lower()
    if suffix == ".stl":
        points, tri = _read_stl(src)
        fmt = "stl"
    elif suffix in _STEP_SUFFIXES:
        points, tri = _read_step(src, args.res_mm)
        fmt = "step"
    else:
        raise SystemExit(f"unsupported source suffix {suffix!r} (STL or STEP only)")

    tri = np.asarray(tri, dtype=np.int64)
    ok = (points[tri[:, 0]] != points[tri[:, 1]]).any(1) & \
         (points[tri[:, 1]] != points[tri[:, 2]]).any(1) & \
         (points[tri[:, 0]] != points[tri[:, 2]]).any(1)
    n_dropped = int((~ok).sum())
    tri = tri[ok]

    pts, tri, norm = _normalise(points, tri, flip_z=args.flip_z, units=args.units,
                                depth_axis=args.depth_axis)
    solid = _solid_note(tri)

    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    npz = out / f"{args.label}.npz"
    np.savez_compressed(
        npz,
        xyz_mm=pts.astype(np.float64),
        tri=tri.astype(np.int64),
        phys=np.ones(len(tri), dtype=np.int64),
        tag_ids=np.asarray([1], dtype=np.int64),
        tag_names=np.asarray(["SD1G0"], dtype=object),
    )
    meta: dict[str, Any] = {
        "schema": "ath_reference_imported_surface/v1",
        "label": args.label,
        "created_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": str(src).replace("\\", "/"),
        "source_sha256": _sha256(src),
        "format": fmt,
        "geometry_class": args.geometry_class,
        "note": args.note,
        "units": "mm",
        "triangulation_res_mm": args.res_mm if fmt == "step" else None,
        "n_triangles": int(len(tri)),
        "n_vertices_used": int(len(np.unique(tri))),
        "n_degenerate_dropped": n_dropped,
        "bbox_mm": {"x": [float(pts[:, 0].min()), float(pts[:, 0].max())],
                    "y": [float(pts[:, 1].min()), float(pts[:, 1].max())],
                    "z": [float(pts[:, 2].min()), float(pts[:, 2].max())]},
        "dims_mm": [float(pts[:, i].max() - pts[:, i].min()) for i in range(3)],
        "frame": norm,
        "surface_note": solid,
        "tags": {"SD1G0": "all imported triangles; rays use first hit (inner wall for a solid)"},
        "npz_sha256": _sha256(npz),
    }
    (out / f"{args.label}.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    print(f"{args.label}: {len(tri)} tris, dims "
          f"{meta['dims_mm'][0]:.2f} x {meta['dims_mm'][1]:.2f} x {meta['dims_mm'][2]:.2f} mm -> {npz}")
    for n in norm["notes"]:
        print("  " + n)
    if solid:
        print("  " + solid)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
