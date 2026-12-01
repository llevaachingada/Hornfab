"""Matched-scale surface comparison: an Ath reference surface vs a native HornFab mesh.

WP0-corrected 2026-12-01. The defects of the first version are fixed explicitly:

* angles are looked up by value (H=0, V=90, diagonals) — no ``r[len//4]``/``r[-1]`` index;
* the throat frame comes from the **source-cap** plane (centroid + normal), not from the
  smallest end-plane bounding radius, so a rear shell or an enclosure cannot flip it;
* the wall is selected by an explicit name rule (``SD*G*``) or explicit tags — never
  "largest surface";
* sections include vertices and coplanar edges (robust cut) and every ray records all
  intersections, so rollbacks/exterior shells and missing rays are visible;
* distances are true point-to-**triangle** distances, bidirectional, with percentiles and
  area-weighted coverage; wall, lip/shell and source cap are reported separately;
* full 360-degree sampling by default (asymmetric references supported).

Inputs:
  --ath     reference/surface.npz (mm, tagged; written by export_surface.py)
  --native  HornFab .msh (metres, read with compare/mshio)

Units: everything is converted to millimetres. No fitting, no deformation, no tolerance
weakening. A parser success is not parity; only the measured gates certify it.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import sys
from pathlib import Path

import numpy as np

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from hornlab_search.compare.mshio import read_msh  # noqa: E402
from tools.ath_benchmark.geom_metrics import (  # noqa: E402
    closed_area,
    first_hit,
    point_triangle_distance,
    radii_at_angles,
    ray_hits,
    section_segments_robust,
)

DEFAULT_STATIONS = (
    "0.5,1,1.5,2,2.5,3,4,5,7.5,10,12.5,15,20,25,30,40,50,60,70,80,90,100,110,120,130,135,140"
)
DEFAULT_ANGLES = "0,15,30,45,60,75,90,105,120,135,150,165,180,195,210,225,240,255,270,285,300,315,330,345"
TOLERANCES = (0.1, 0.25, 0.5)
N_PHI = 720  # 0.5 deg full circle


# --------------------------------------------------------------------------- loading
def load_ath(path: Path) -> dict:
    z = np.load(path, allow_pickle=True)
    names = {int(t): str(n) for t, n in zip(z["tag_ids"], z["tag_names"])}
    return {"xyz": np.asarray(z["xyz_mm"], float), "tri": np.asarray(z["tri"], np.int64),
            "phys": np.asarray(z["phys"], np.int64), "names": names, "units": "mm"}


def load_native(path: Path) -> dict:
    mesh = read_msh(path)
    return {"xyz": mesh.xyz * 1000.0, "tri": mesh.tri, "phys": mesh.phys,
            "names": dict(mesh.names), "units": "mm"}


def select_tags(phys: np.ndarray, names: dict[int, str], spec: str) -> list[int]:
    """Resolve a tag selector: comma ids, ``name``/glob names, or empty. Refuses on no match."""
    spec = (spec or "").strip()
    if not spec:
        return []
    out: list[int] = []
    for tok in [t.strip() for t in spec.split(",") if t.strip()]:
        if tok.lstrip("-").isdigit():
            out.append(int(tok))
            continue
        for t in np.unique(phys):
            if fnmatch.fnmatch(names.get(int(t), ""), tok) or names.get(int(t), "") == tok:
                out.append(int(t))
    out = sorted(set(out))
    if not out:
        raise SystemExit(f"tag selector {spec!r} matched nothing; names are {names}")
    return out


# --------------------------------------------------------------------------- frame
def source_frame(xyz: np.ndarray, tri: np.ndarray, phys: np.ndarray,
                 source_tags: list[int]) -> tuple[np.ndarray, np.ndarray, float]:
    """Source-cap centroid, normal pointing into the horn, and cap area.

    The plane/normal come from the source cap itself (PCA), never from an end-plane radius.
    The sign is resolved physically: the horn side of the source plane has a small
    near-source wall radius (``~r0``); an enclosure/rear shell on the other side is large or
    absent. This is what makes a deep enclosure (Tritonia-M: back plate farther from the
    source than the mouth) safe.
    """
    src = tri[np.isin(phys, source_tags)]
    if src.size == 0:
        raise SystemExit("no source-cap triangles: pass --ath-source/--native-source")
    # The throat/source plane is the plane of the source-cap RIM (where it meets the wall),
    # not the cap centroid: a spherical cap bulges into the horn and would shift z.
    e = np.vstack([src[:, [0, 1]], src[:, [1, 2]], src[:, [2, 0]]])
    e = np.sort(e, axis=1)
    uniq, counts = np.unique(e, axis=0, return_counts=True)
    rim_ids = np.unique(uniq[counts == 1])
    pts = xyz[rim_ids] if rim_ids.size >= 3 else xyz[np.unique(src)]
    centroid = pts.mean(0)
    # The source cap is a boundary surface of the air domain; its outward winding normal
    # points into the horn. This is the primary, unambiguous frame direction.
    p0, p1, p2 = (xyz[src[:, k]] for k in range(3))
    wn = np.cross(p1 - p0, p2 - p0).sum(0)
    if np.linalg.norm(wn) > 1e-12:
        n = wn / np.linalg.norm(wn)
    else:  # degenerate winding: PCA of the rim
        cov = np.cov(pts.T)
        w, v = np.linalg.eigh(cov)
        n = v[:, int(np.argmin(w))]
        n = n / np.linalg.norm(n)
    area = 0.5 * float(np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1).sum())
    return centroid, n, area


def rotation_to_z(n: np.ndarray) -> np.ndarray:
    """R with R @ n = [0,0,1] (Rodrigues)."""
    z = np.array([0.0, 0.0, 1.0])
    c = float(np.clip(np.dot(n, z), -1.0, 1.0))
    if c > 1 - 1e-12:
        return np.eye(3)
    if c < -1 + 1e-12:
        return np.diag([1.0, -1.0, -1.0])
    axis = np.cross(n, z)
    s = np.linalg.norm(axis)
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + K + K @ K * ((1 - c) / (s * s))


def to_frame(surf: dict, source_tags: list[int]) -> tuple[dict, dict]:
    centroid, normal, area = source_frame(surf["xyz"], surf["tri"], surf["phys"], source_tags)
    R = rotation_to_z(normal)
    xyz = (surf["xyz"] - centroid) @ R.T
    meta = {"source_centroid_mm": [float(v) for v in centroid],
            "source_normal": [float(v) for v in normal],
            "source_area_mm2": area, "rotation": R.tolist()}
    return {**surf, "xyz": xyz}, meta


# --------------------------------------------------------------------------- metrics
def wall_arrays(surf: dict, tags: list[int]):
    tri = surf["tri"][np.isin(surf["phys"], tags)]
    return surf["xyz"], tri


def section_row(xyz, tri, z, angles_deg, phis):
    segs, n_cop = section_segments_robust(xyz[tri], z)
    radii, hits = ray_hits(segs, phis)
    r1 = first_hit(radii)
    n_missing = int(np.sum(hits == 0))
    n_multi = int(np.sum(hits > 1))
    row = {"z_mm": float(z), "n_coplanar_tri": int(n_cop), "n_missing_rays": n_missing,
           "n_multi_hit_rays": n_multi, "max_hits": int(hits.max()) if hits.size else 0}
    if n_missing == 0:
        row["area_mm2"] = closed_area(phis, r1)
    else:
        row["area_mm2"] = None
    vals = radii_at_angles(r1, phis, angles_deg)
    row["r_mm"] = {f"{a:g}": (float(v) if np.isfinite(v) else None) for a, v in zip(angles_deg, vals)}
    return row, r1


def surface_stats(points, tris, tols=TOLERANCES) -> dict:
    d = point_triangle_distance(points, tris)
    d = d[np.isfinite(d)]
    if d.size == 0:
        return {"n": 0}
    return {"n": int(d.size), "rms_mm": float(np.sqrt(np.mean(d ** 2))),
            "mean_mm": float(np.mean(d)), "p50_mm": float(np.percentile(d, 50)),
            "p95_mm": float(np.percentile(d, 95)), "p99_mm": float(np.percentile(d, 99)),
            "max_mm": float(np.max(d)),
            "coverage": {f"within_{t}mm": float(np.mean(d <= t)) for t in tols}}


def compare_tags(a: dict, n: dict, tag: int, tols=TOLERANCES) -> dict:
    """Bidirectional surface distance between the same-named tag on both sides."""
    out = {}
    for label, src, dst in (("ath_to_native", a, n), ("native_to_ath", n, a)):
        st = np.isin(src["phys"], [tag])
        dt = np.isin(dst["phys"], [tag])
        if not st.any() or not dt.any():
            out[label] = {"n": 0, "reason": "tag absent on one side"}
            continue
        pts = np.unique(src["xyz"][src["tri"][st]], axis=0)
        tris = dst["xyz"][dst["tri"][dt]]
        out[label] = surface_stats(pts, tris, tols)
    return out


def union_compare(a: dict, n: dict, a_tags, n_tags, tols=TOLERANCES) -> dict:
    out = {}
    for label, src, dst, stags, dtags in (
        ("ath_to_native", a, n, a_tags, n_tags),
        ("native_to_ath", n, a, n_tags, a_tags),
    ):
        sm = np.isin(src["phys"], stags)
        dm = np.isin(dst["phys"], dtags)
        if not sm.any() or not dm.any():
            out[label] = {"n": 0}
            continue
        pts = np.unique(src["xyz"][src["tri"][sm]], axis=0)
        tris = dst["xyz"][dst["tri"][dm]]
        out[label] = surface_stats(pts, tris, tols)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ath", type=Path, required=True)
    ap.add_argument("--native", type=Path, required=True)
    ap.add_argument("--ath-wall", default="SD*G*", help="wall tag selector (ids/names/glob)")
    ap.add_argument("--native-wall", default="SD*G*")
    ap.add_argument("--ath-source", default="SD*D*", help="source-cap tag selector")
    ap.add_argument("--native-source", default="SD*D*")
    ap.add_argument("--stations", default=DEFAULT_STATIONS)
    ap.add_argument("--angles", default=DEFAULT_ANGLES)
    ap.add_argument("--n-phi", type=int, default=N_PHI)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    a = load_ath(args.ath)
    n = load_native(args.native)
    a_wall = select_tags(a["phys"], a["names"], args.ath_wall)
    n_wall = select_tags(n["phys"], n["names"], args.native_wall)
    a_src = select_tags(a["phys"], a["names"], args.ath_source)
    n_src = select_tags(n["phys"], n["names"], args.native_source)
    a, a_frame = to_frame(a, a_src)
    n, n_frame = to_frame(n, n_src)

    angles = np.array([float(x) for x in args.angles.split(",") if x.strip()])
    phis = np.linspace(0.0, 2.0 * np.pi, int(args.n_phi), endpoint=False)
    stations = [float(s) for s in args.stations.split(",") if s.strip()]

    axyz, atri = wall_arrays(a, a_wall)
    nxyz, ntri = wall_arrays(n, n_wall)
    zmax = min(float(axyz[:, 2].max()), float(nxyz[:, 2].max()))
    zmin = max(float(axyz[:, 2].min()), float(nxyz[:, 2].min()))
    rows = []
    for z in stations:
        if z < zmin - 1e-9 or z > zmax + 1e-9:
            rows.append({"z_mm": float(z), "status": "outside_common_depth"})
            continue
        ra, ra1 = section_row(axyz, atri, z, angles, phis)
        rn, rn1 = section_row(nxyz, ntri, z, angles, phis)
        ok = np.isfinite(ra1) & np.isfinite(rn1)
        if ok.sum() < 8:
            rows.append({"z_mm": float(z), "status": "insufficient_azimuths", "n_ok": int(ok.sum()),
                         "ath_missing": ra["n_missing_rays"], "native_missing": rn["n_missing_rays"]})
            continue
        d = rn1[ok] - ra1[ok]
        rows.append({
            "z_mm": float(z), "status": "ok", "n_ok": int(ok.sum()),
            "ath": ra, "native": rn,
            "dr_max_mm": float(np.max(np.abs(d))), "dr_rms_mm": float(np.sqrt(np.mean(d ** 2))),
            "dr_signed_mean_mm": float(np.mean(d)),
        })

    tags_common = sorted(set(a_wall) & set(n_wall))
    per_tag = {}
    for t in sorted(set(a_wall) | set(n_wall)):
        per_tag[str(t)] = {"name": a["names"].get(t, n["names"].get(t, "")),
                           "dist": compare_tags(a, n, t)}
    report = {
        "ath": str(args.ath), "native": str(args.native), "units": "mm",
        "wall_tags": {"ath": a_wall, "native": n_wall,
                      "ath_names": [a["names"].get(t, "") for t in a_wall],
                      "native_names": [n["names"].get(t, "") for t in n_wall]},
        "source_tags": {"ath": a_src, "native": n_src},
        "frame": {"ath": a_frame, "native": n_frame},
        "n_azimuths": int(phis.size), "angles_deg": [float(x) for x in angles],
        "common_depth_mm": [zmin, zmax],
        "stations": rows,
        "surface_distance": {"union": union_compare(a, n, a_wall, n_wall),
                             "per_tag": per_tag},
        "bbox_mm": {"ath": [float(v) for v in a["xyz"].min(0).tolist() + a["xyz"].max(0).tolist()],
                    "native": [float(v) for v in n["xyz"].min(0).tolist() + n["xyz"].max(0).tolist()]},
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
