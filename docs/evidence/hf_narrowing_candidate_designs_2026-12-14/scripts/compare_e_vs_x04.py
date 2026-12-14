"""CPU geometry comparison: our e_cx25_hv3 (throat_hv_ratio) vs Claude X04_kv3 (g_k_v).
Reads only configs/generator; no solver, no edits to Claude's files."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import meshio
import numpy as np
import yaml

from hornlab_search.design.generators import grid

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parents[1]
E_CFG = HERE / "configs" / "e_cx25_hv3.yaml"
X_CFG = ROOT / "docs/evidence/crowex_1in_loading_2026-12-14/configs/X04_kv3.yaml"
PHIS_DEG = [0, 15, 30, 45, 60, 75, 90]
Z_ST = [0, 5, 10, 20, 30, 40, 55, 70, 90, 120, 160, 200]
DENSE_DEG = np.linspace(0, 90, 361)


def load_knobs(p: Path) -> dict:
    c = yaml.safe_load(p.read_text(encoding="utf-8"))
    return c["seed_params"]


def marches(knobs: dict, phis_deg, r0=12.7, a0=2.0):
    ok = grid._rows_osse_rollback_knobs(knobs)
    phis = [math.radians(float(d)) for d in phis_deg]
    ms = grid._rows_osse_rollback_marches(ok, phis, r0, a0)
    out = []
    for m in ms:
        x = np.asarray(m["x"], float)
        y = np.asarray(m["y"], float)
        peak = int(np.argmax(x))
        out.append((x[:peak + 1], y[:peak + 1], m))
    return out


def interp_radius(xy, zs):
    x, y, _ = xy
    return np.interp(zs, x, y, left=np.nan, right=np.nan)


def dense_area_and_curv(knobs: dict):
    mm = marches(knobs, DENSE_DEG)
    ph = np.radians(DENSE_DEG)
    zgrid = np.arange(0.0, 201.0, 0.25)
    R = np.array([interp_radius(m, zgrid) for m in mm])  # (nphi, nz)
    # Simpson integral over phi (uniform 0..90 inclusive, n=360 even)
    w = np.ones(len(ph)); w[1:-1:2] = 4; w[2:-1:2] = 2
    dphi = ph[1] - ph[0]
    A = 2.0 * (w @ (R**2)) * dphi / 3.0
    # finite-difference slope/curvature per azimuth on the dense z grid
    dR = np.gradient(R, zgrid, axis=1, edge_order=2)
    ddR = np.gradient(dR, zgrid, axis=1, edge_order=2)
    slope_deg = np.degrees(np.arctan(dR))
    curv = np.abs(ddR) / (1.0 + dR**2) ** 1.5
    return ph, zgrid, R, A, slope_deg, curv


def at_z(zgrid, arr, z):
    return arr[:, int(np.argmin(np.abs(zgrid - z)))]


def mesh_info(path: Path):
    m = meshio.read(str(path))
    pts = m.points * 1000.0
    tris = None; tags = None
    for c, t in zip(m.cells, m.cell_data.get("gmsh:physical", [])):
        if c.type == "triangle":
            tris = np.asarray(c.data, np.int64); tags = np.asarray(t, np.int64); break
    d = {"path": str(path), "sha256_16": hashlib.sha256(path.read_bytes()).hexdigest()[:16],
         "n_points": int(len(pts)), "n_triangles": int(len(tris)),
         "bbox_min_mm": pts.min(0).tolist(), "bbox_max_mm": pts.max(0).tolist(),
         "size_mm": (pts.max(0) - pts.min(0)).tolist()}
    if tags is not None:
        t2 = tris[tags == 2]
        if len(t2):
            d["source_tag2_triangles"] = int(len(t2))
            p2 = pts[np.unique(t2)]
            d["source_tag2_radius_mm"] = float(np.hypot(p2[:, 0], p2[:, 1]).max())
            d["source_tag2_z_minmax_mm"] = [float(p2[:, 2].min()), float(p2[:, 2].max())]
            tri2 = pts[t2]
            area = 0.5 * np.linalg.norm(np.cross(tri2[:, 1] - tri2[:, 0], tri2[:, 2] - tri2[:, 0]), axis=1).sum()
            d["source_tag2_area_mm2"] = float(area)
    return d


def main() -> None:
    e_kn = load_knobs(E_CFG)
    x_kn = load_knobs(X_CFG)
    print("E knobs extras:", {k: v for k, v in e_kn.items() if k not in x_kn or e_kn[k] != x_kn.get(k)})
    print("X knobs extras:", {k: v for k, v in x_kn.items() if k not in e_kn or x_kn[k] != e_kn.get(k)})
    res = {"e": {}, "x": {}}
    for key, kn in (("e", e_kn), ("x", x_kn)):
        mm = marches(kn, PHIS_DEG)
        tables = {}
        for phi, xy in zip(PHIS_DEG, mm):
            tables[str(phi)] = interp_radius(xy, Z_ST)
        res[key]["r_at_phi_z"] = tables
        ph, zg, R, A, sl, cu = dense_area_and_curv(kn)
        res[key]["area_z"] = {str(int(z)): float(A[int(np.argmin(np.abs(zg - z)))]) for z in Z_ST}
        res[key]["area_ratio"] = {str(int(z)): float(A[int(np.argmin(np.abs(zg - z)))] / A[0]) for z in Z_ST}
        res[key]["dense"] = (ph, zg, R, A, sl, cu)
    # Print meridians
    print("\n=== Meridian radius r(z) mm at azimuths (E / X04 / E-X04) ===")
    for phi in PHIS_DEG:
        print(f"\nphi={phi:2d} deg  r_E   r_X04   diff")
        e = res["e"]["r_at_phi_z"][str(phi)]
        x = res["x"]["r_at_phi_z"][str(phi)]
        print(" z  " + " ".join(f"{z:7.0f}" for z in Z_ST))
        print(" E  " + " ".join(f"{v:7.2f}" for v in e))
        print(" X  " + " ".join(f"{v:7.2f}" for v in x))
        print(" d  " + " ".join(f"{a-b:7.3f}" for a, b in zip(e, x)))
    # area & ratios
    print("\n=== Section area A(z) mm^2 / ratio to throat ===")
    print(" z  " + " ".join(f"{z:7.0f}" for z in Z_ST))
    for key in ("e", "x"):
        A = res[key]["area_z"]
        print(f" {key} A  " + " ".join(f"{A[str(z)]:7.1f}" for z in Z_ST))
        R = res[key]["area_ratio"]
        print(f" {key} A/A0 " + " ".join(f"{R[str(z)]:7.4f}" for z in Z_ST))
    # slopes and curvature at phis
    print("\n=== Local wall slope deg / meridian curvature 1/mm ===")
    for z in (5, 10, 20, 40, 55, 90, 120):
        print(f"\nz={z} mm   phi : slope_E slope_X diff | curv_E curv_X diff")
        for key in ("e", "x"):
            pass
        pe = res["e"]["dense"]; px = res["x"]["dense"]
        for phi in PHIS_DEG:
            idx = int(np.argmin(np.abs(DENSE_DEG - phi)))
            se = at_z(pe[1], pe[4], z)[idx]; sx = at_z(px[1], px[4], z)[idx]
            ce = at_z(pe[1], pe[5], z)[idx]; cx = at_z(px[1], px[5], z)[idx]
            print(f" {phi:2d}: {se:7.2f} {sx:7.2f} {se-sx:+6.2f} | {ce:9.5f} {cx:9.5f} {ce-cx:+9.5f}")
    # diagonal departures
    print("\n=== Diagonal departures: r45 - 0.5(rH+rV) mm, and E-X diff at phi ===")
    print(" z  " + " ".join(f"{z:7.0f}" for z in Z_ST))
    for key in ("e", "x"):
        t = res[key]["r_at_phi_z"]
        dep = t["45"] - 0.5 * (t["0"] + t["90"])
        print(f" {key} diag " + " ".join(f"{v:7.2f}" for v in dep))
    diffs = []
    for phi in PHIS_DEG:
        e = np.array(res["e"]["r_at_phi_z"][str(phi)]); x = np.array(res["x"]["r_at_phi_z"][str(phi)])
        diffs.append((phi, float(np.max(np.abs(e - x))), float(np.nanmean(np.abs(e - x)))))
    print(" max |E-X04| by phi:", diffs)
    # mouth region radii at z=200 and bbox
    print("\n=== mouth-region r(z=200) at phi and mesh identity ===")
    for phi in PHIS_DEG:
        print(f" phi {phi:2d}: r_E200 {res['e']['r_at_phi_z'][str(phi)][-1]:7.2f} r_X200 {res['x']['r_at_phi_z'][str(phi)][-1]:7.2f} diff {res['e']['r_at_phi_z'][str(phi)][-1]-res['x']['r_at_phi_z'][str(phi)][-1]:+7.3f}")
    for key, path in (("e", HERE / "meshes/e_cx25_hv3/mesh.msh"), ("x", HERE / "meshes/X04_kv3/mesh.msh")):
        info = mesh_info(path)
        res[key]["mesh"] = info
        print(key, json.dumps(info, indent=1))
    # Save JSON without dense arrays
    out = {"e": {k: v for k, v in res["e"].items() if k != "dense"},
           "x": {k: v for k, v in res["x"].items() if k != "dense"}}
    (HERE / "data/e_vs_x04.json").write_text(json.dumps(out, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
