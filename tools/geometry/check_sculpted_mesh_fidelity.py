r"""Measure sampled design-sheet distance to emitted wall triangles, on CPU.

Run with a Python containing numpy and VTK, e.g.::
  scratch\vizenv\Scripts\python.exe tools/geometry/check_sculpted_mesh_fidelity.py \
    scratch/sculpted_meridians/study/manifest.json --out scratch/sculpted_meridians/study/fidelity.json

Nearest distance is to *either* wall sheet or lip, not a correspondence test. It
is one-sided at discrete generator stations: it cannot certify intervening surface,
mesh topology, acoustic convergence, or a tolerance. Source triangles are excluded.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def read_wall_mesh(path):
    """Read ASCII Gmsh 2.x triangles carrying physical wall tag 1, metres to mm."""
    lines = path.read_text(encoding="utf-8").splitlines()
    section = {line.strip(): i for i, line in enumerate(lines) if line.startswith("$")}
    fmt = lines[section["$MeshFormat"] + 1].split()
    if not fmt[0].startswith("2.") or fmt[1] != "0":
        raise ValueError("expected ASCII Gmsh 2.x")
    i = section["$Nodes"]
    count = int(lines[i + 1])
    rows = [line.split() for line in lines[i + 2 : i + 2 + count]]
    ids = {int(row[0]): n for n, row in enumerate(rows)}
    xyz = np.array([[float(v) for v in row[1:4]] for row in rows]) * 1000
    i = section["$Elements"]
    count = int(lines[i + 1])
    triangles = []
    for line in lines[i + 2 : i + 2 + count]:
        row = line.split()
        ntag = int(row[2])
        if int(row[1]) == 2 and ntag and int(row[3]) == 1:
            triangles.append([ids[int(v)] for v in row[3 + ntag : 6 + ntag]])
    if not triangles:
        raise ValueError("no physical tag 1 wall triangles")
    return xyz, np.asarray(triangles, dtype=int)


def locator_for(xyz, triangles):
    import vtk
    points = vtk.vtkPoints()
    points.SetDataTypeToDouble()
    for point in xyz:
        points.InsertNextPoint(*point)
    cells = vtk.vtkCellArray()
    for tri in triangles:
        cells.InsertNextCell(3)
        for vertex in tri:
            cells.InsertCellPoint(int(vertex))
    poly = vtk.vtkPolyData()
    poly.SetPoints(points)
    poly.SetPolys(cells)
    locator = vtk.vtkStaticCellLocator()
    locator.SetDataSet(poly)
    locator.BuildLocator()
    return locator


def distances(locator, samples):
    import vtk
    values = []
    for sample in samples.reshape(-1, 3):
        closest = [0.0, 0.0, 0.0]
        cell = vtk.reference(0)
        sub = vtk.reference(0)
        dist2 = vtk.reference(0.0)
        locator.FindClosestPoint(sample, closest, cell, sub, dist2)
        values.append(float(dist2) ** 0.5)
    return np.asarray(values).reshape(samples.shape[:-1])


def stats(dist):
    worst = np.unravel_index(np.argmax(dist), dist.shape)
    return {
        "n": int(dist.size),
        "median_mm": float(np.median(dist)),
        "p95_mm": float(np.quantile(dist, 0.95)),
        "max_mm": float(dist[worst]),
        "worst_grid_index": [int(x) for x in worst],
    }


def region_mask(points, z_interval, phi_max_deg):
    """Physical quarter-domain H-side region; no row-index assumptions."""
    points = np.asarray(points, dtype=float)
    phi = np.degrees(np.arctan2(np.abs(points[...,1]), np.abs(points[...,0])))
    return ((points[...,2] >= z_interval[0]) & (points[...,2] <= z_interval[1])
            & (phi <= phi_max_deg))


def region_summary(xyz, tri, z_interval, phi_max_deg):
    pts = xyz[tri]
    chosen = pts[region_mask(pts.mean(axis=1), z_interval, phi_max_deg)]
    if not len(chosen):
        return {"status":"missing","triangles":0}
    lengths = np.linalg.norm(chosen-np.roll(chosen,1,axis=1),axis=2).ravel()
    return {"status":"ok","triangles":int(len(chosen)),
            "edge_p50_mm":float(np.median(lengths)),
            "edge_p95_mm":float(np.quantile(lengths,.95)),
            "edge_max_mm":float(np.max(lengths))}


def analyze(surface, mesh, lip_stations, *, crest=None):
    with np.load(surface) as data:
        sheets = {name: np.asarray(data[name], dtype=float) for name in ("inner", "outer")}
    xyz, tri = read_wall_mesh(mesh)
    locator = locator_for(xyz, tri)
    try:
        mesh_ref = str(mesh.relative_to(ROOT))
    except ValueError:
        mesh_ref = str(mesh)  # external input: keep the real path, but only outside the repo
    result = {
        "mesh": mesh_ref,
        "surface_sha256": hashlib.sha256(surface.read_bytes()).hexdigest(),
        "mesh_sha256": hashlib.sha256(mesh.read_bytes()).hexdigest(),
        "wall_triangles": len(tri),
        "sheets": {},
    }
    if crest is not None:
        result["crest_region"] = {**crest, **region_summary(xyz,tri,crest["z_interval_mm"],crest["phi_max_deg"])}
    for name, sheet in sheets.items():
        if sheet.ndim != 3 or sheet.shape[-1] != 3 or not np.isfinite(sheet).all():
            raise ValueError(f"{name} must be finite (azimuth, station, 3)")
        d = distances(locator, sheet)
        count = min(lip_stations, d.shape[1])
        near = stats(d[:, -count:])
        near["worst_grid_index"][1] += d.shape[1] - count
        result["sheets"][name] = {"all": stats(d), "near_lip": near, "lip_station_count": count}
        if crest is not None:
            mask = region_mask(sheet, crest["z_interval_mm"], crest["phi_max_deg"])
            local = d[mask]
            if local.size:
                indices = np.argwhere(mask)
                rec = stats(local)
                rec["worst_grid_index"] = indices[int(np.argmax(local))].tolist()
                rec["status"] = "ok"
            else:
                rec = {"status":"missing","n":0}
            result["sheets"][name]["crest"] = rec
    return result


def main():
    import vtk
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--lip-stations", type=int, default=6)
    p.add_argument("--crest-z-mm", nargs=2, type=float)
    p.add_argument("--crest-phi-deg", type=float, default=20.)
    args = p.parse_args()
    crest = None
    if args.crest_z_mm is not None:
        lo, hi = args.crest_z_mm
        if not (np.isfinite([lo,hi,args.crest_phi_deg]).all() and lo < hi and 0 < args.crest_phi_deg <= 90):
            p.error("invalid crest region")
        crest = {"z_interval_mm":[lo,hi],"phi_max_deg":args.crest_phi_deg}
    if args.lip_stations < 1:
        p.error("--lip-stations must be positive")
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    report = {
        "schema": "sculpted-mesh-fidelity-v1",
        "manifest": str(args.manifest),
        "units": "mm",
        "vtk_version": vtk.vtkVersion.GetVTKVersion(),
        "method": "nearest physical tag 1 triangle; discrete saved sheet samples; either sheet may be nearest",
        "limitations": "one-sided and unsigned; no sampling between nodes; no topology or acoustic convergence claim",
        "cases": [],
    }
    for case in manifest["cases"]:
        row = {"id": case["id"], "surface": case.get("surface"), "meshes": {}}
        if not case.get("surface"):
            row["error"] = "surface missing"
        else:
            for key in ("mesh", "fine_mesh"):
                if case.get(key):
                    try:
                        row["meshes"][key] = analyze(
                            ROOT / case["surface"], ROOT / case[key], args.lip_stations, crest=crest
                        )
                    except (OSError, ValueError, KeyError) as exc:
                        row["meshes"][key] = {"error": f"{type(exc).__name__}: {exc}"}
        report["cases"].append(row)
    text = json.dumps(report, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
