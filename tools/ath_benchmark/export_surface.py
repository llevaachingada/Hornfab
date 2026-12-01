"""Export an Ath `bem_mesh.geo` boundary to a tagged surface point cloud (mm).

Ath itself writes the sampled boundary as a gmsh .geo. This tool runs the *existing*
gmsh install on that file (no custom mesher), reads the resulting MSH 2.2 ASCII with
`hornlab_search.compare.mshio`, mirrors a reduced-symmetry domain to full, and saves the
triangle soup plus per-tag metadata in millimetres.

Usage:
  python tools/ath_benchmark/export_surface.py --geo RUN/bem_mesh.geo --out surface.npz \
      --quadrants 1 --label core_free
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from hornlab_search.compare.mshio import mirror_to_full, read_msh


def mesh_geo(geo: Path, reuse: bool) -> Path:
    msh = geo.with_name("ath.msh")
    if reuse and msh.exists():
        return msh
    import gmsh

    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)
        gmsh.open(str(geo))
        gmsh.model.mesh.generate(2)
        gmsh.write(str(msh))
    finally:
        gmsh.finalize()
    return msh


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--geo", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--quadrants", default="1")
    ap.add_argument("--label", required=True)
    ap.add_argument("--reuse", action="store_true", help="reuse an existing ath.msh next to the geo")
    args = ap.parse_args()

    msh = mesh_geo(args.geo, args.reuse)
    mesh = read_msh(msh)
    # gmsh keeps the .geo numbers unchanged; Ath writes that file in millimetres, so the
    # raw coordinates are already mm (read_msh's "metres" contract is for HornFab meshes).
    if args.quadrants != "1234":
        mesh = mirror_to_full(mesh, args.quadrants)

    tags = {int(t): int((mesh.phys == t).sum()) for t in np.unique(mesh.phys)}
    areas = mesh.tag_areas()
    r = np.linalg.norm(mesh.xyz[:, :2], axis=1)
    stats = {
        "label": args.label,
        "geo": str(args.geo),
        "geo_sha256": __import__("hashlib").sha256(args.geo.read_bytes()).hexdigest(),
        "msh": str(msh),
        "quadrants": args.quadrants,
        "units": "mm",
        "n_vertices": int(mesh.xyz.shape[0]),
        "n_triangles": int(mesh.tri.shape[0]),
        "bbox_mm": [float(v) for v in mesh.bbox()],
        "radius_mm": {"min": float(r.min()), "max": float(r.max())},
        "tags": {
            str(t): {
                "name": mesh.names.get(t, ""),
                "triangles": tags[t],
                "area_mm2": float(areas.get(t, 0.0)),
            }
            for t in tags
        },
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        args.out,
        xyz_mm=mesh.xyz.astype(np.float64),
        tri=mesh.tri.astype(np.int64),
        phys=mesh.phys.astype(np.int64),
        tag_ids=np.array(sorted(tags), dtype=np.int64),
        tag_names=np.array([mesh.names.get(t, "") for t in sorted(tags)], dtype=object),
    )
    meta = args.out.with_suffix(".json")
    meta.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
