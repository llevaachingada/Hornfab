"""Directional-sculpt v2 geometry bank: resolve, shell, mesh and measure every case (CPU only).

Isolated preview/mesh route (no dispatch registration; see the evidence README for the digest blocker):
case YAML -> ``_directional_sculpt_v2.build_rows`` -> ``grid._build_rows_grid`` -> ``grid.grid_outer_points`` ->
``grid.check_self_approach`` -> ``mesh.grid_build.build_grid_mesh`` (the same mesher entry a search uses), with the
matched-brief config's mesh spec. v1 reference rows (FAV-001 parent, X_bldlike_h) go through
``tools/geometry/throat_sculpt_pilot.py`` unchanged.

    .venv\\Scripts\\python.exe tools/geometry/directional_sculpt_v2.py bank examples/typologies/directional_sculpt_v2_2026-11-28/bank.yaml --out runs/directional_sculpt_v2_2026-11-28
    (--only ID ... ; --no-mesh ; --epw 9 ; --throat-res-scale 0.5)

Writes <out>/<id>/{case.json, rows.npz, mesh/mesh.msh} and <out>/manifest.{json,csv}.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import math
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "geometry"))

from hornlab_search.config import load_config, mesh_spec  # noqa: E402
from hornlab_search.design.generators import _directional_sculpt_v2 as K  # noqa: E402
from hornlab_search.design.generators import grid  # noqa: E402

Z_OVER_D = (0.0, 0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)
S_FRACS = (0.25, 0.5, 0.75, 0.9, 1.0)


# ----------------------------------------------------------------------------- case resolution
def deep_merge(a, b):
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict) and not ({"anchors", "superellipse", "value"} & set(v)):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def resolve_case(doc: dict, cid: str) -> dict:
    cases = {c["id"]: c for c in doc["cases"]}
    c = cases[cid]
    chain = []
    while c is not None:
        chain.append(c)
        c = cases.get(c.get("like")) if c.get("like") else None
    spec = copy.deepcopy(doc.get("defaults") or {})
    for c in reversed(chain):
        spec = deep_merge(spec, c.get("spec") or {})
    out = {}
    for c in reversed(chain):                 # case-level keys (waist, size_to, ...) inherit too
        out.update({k: copy.deepcopy(v) for k, v in c.items() if k not in ("spec", "id", "like", "purpose", "control", "group")})
    out.update({k: chain[0].get(k) for k in ("id", "like", "purpose", "control", "group")})
    out = {k: v for k, v in out.items() if v is not None}
    out["spec"] = spec
    return out


def _rows(spec, r0):
    return K.build_rows(spec, r0)


def min_forward_radius(spec, r0):
    rows, psis, info, _ = _rows(dict(spec, n_phi=min(int(spec.get("n_phi", 49)), 25)), r0)
    return min(float(np.min(i["dense_forward"][1])) for i in info)


def size_to(spec, r0, W, H, iters=10):
    """Iterate the R superellipse half-axes so the OUTER W x H match (pinch-free sizing pass)."""
    se = spec["laws"]["R"]["superellipse"]
    for _ in range(iters):
        rows, psis, info, _ = _rows(dict(spec, n_phi=7), r0)
        w, h = 2 * np.max(rows[0][1]), 2 * np.max(rows[-1][1])
        se["a"] *= (W / w) ** 0.9
        se["b"] *= (H / h) ** 0.9
    se["a"], se["b"] = round(se["a"], 4), round(se["b"], 4)
    return spec


def solve_waist(spec, r0, ratio):
    """Bisect the a0 pinch amplitude so min forward r / r0 == ratio."""
    a0 = spec["laws"]["a0"]
    if not isinstance(a0, dict) or "pinch" not in a0:
        raise ValueError("waist target needs laws.a0.pinch")
    lo, hi = 0.0, 80.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        a0["pinch"]["amp"] = mid
        try:
            w = min_forward_radius(spec, r0) / r0
        except ValueError:
            hi = mid
            continue
        if w > ratio:
            lo = mid
        else:
            hi = mid
    a0["pinch"]["amp"] = round(0.5 * (lo + hi), 6)
    return spec


# ----------------------------------------------------------------------------- geometry
def build_geometry(case: dict):
    spec = case["spec"]
    r0 = float(spec.get("r0", 18.0))
    t0 = time.perf_counter()
    if case.get("size_to"):
        base = copy.deepcopy(spec)
        if isinstance(base["laws"]["a0"], dict):
            base["laws"]["a0"] = {k: v for k, v in base["laws"]["a0"].items() if k != "pinch"}
        if case["size_to"].get("sizing_return"):
            base["return"] = case["size_to"]["sizing_return"]     # size the core with the control's return
        size_to(base, r0, float(case["size_to"]["W"]), float(case["size_to"]["H"]))
        spec["laws"]["R"] = base["laws"]["R"]
    if case.get("waist"):
        solve_waist(spec, r0, float(case["waist"]))
    rows, psis, info, n_s = _rows(spec, r0)
    angle = float((spec.get("entry") or {}).get("angle_deg", 2.0)) or 2.0
    base_meta = {"family": "grid", "rows_type": K.SCHEMA, "construction_label":
                 "LABELED HYPOTHESIS-SHAPE EXPERIMENT: directional-sculpt-v2 (per-azimuth R-OSSE + independent return)",
                 "source_auto_angle_deg": angle, "wall_thickness_mm": float(spec.get("wall_thickness_mm", 3.0))}
    if case.get("span") == "half":
        # Half model (mirror plane x = 0 only): an H pinch on y = 0 is then interior, not on a mirror plane.
        rows = [rows[i] for i in range(len(rows) - 1, 0, -1)] + list(rows)
        psis = np.concatenate([-psis[::-1][:-1], psis])
    inner, meta = grid._build_rows_grid(rows, psis, n_s, base_meta, resample=False)
    wall = float(spec.get("wall_thickness_mm", 3.0))
    outer = grid.grid_outer_points(inner, wall, half=case.get("span") == "half")
    gap = grid.check_self_approach(inner, outer, wall)
    if case.get("span") == "half":            # descriptors work on the quarter (0..90 deg) rows
        q = np.where(psis >= -1e-12)[0]
        geo_q = (inner[q], outer[q], psis[q])
    else:
        geo_q = (inner, outer, psis)
    meta.update(schema=K.SCHEMA, implementation_sha256=K.implementation_digest(), min_self_approach_mm=float(gap),
                resolved_spec=spec)
    geo = {"inner_points": inner, "outer_points": outer, "meta": meta, "wall_thickness_mm": wall, "_quarter": geo_q}
    return geo, rows, geo_q[2], info, r0, time.perf_counter() - t0


def build_pilot_v1(case: dict):
    import throat_sculpt_pilot as P
    doc = P.load_cases(ROOT / case["pilot"]["cases"])
    cfg = P._cfg(doc)
    cc = {c["id"]: c for c in doc["cases"]}[case["pilot"]["id"]]
    _, geo, ts = P.build(cc, doc, cfg)
    geo = dict(geo)
    if "outer_points" not in geo:
        geo["outer_points"] = grid.grid_outer_points(np.asarray(geo["inner_points"]), float(geo["wall_thickness_mm"]))
    return geo, float(cfg.brief["driver"]["exit_radius_mm"]), ts


# ----------------------------------------------------------------------------- descriptors
def r_of_z(inner, z):
    """r(z, row) on the forward branch of every row (stations up to that row's max z)."""
    R = []
    for row in inner:
        f = int(np.argmax(row[:, 2]))
        R.append(np.interp(z, row[: f + 1, 2], np.hypot(row[: f + 1, 0], row[: f + 1, 1]), right=np.nan))
    return np.array(R)                                    # (rows, nz)


def full_circle(R, psis, n=720):
    phi = np.linspace(0, 2 * math.pi, n, endpoint=False)
    fold = np.arctan2(np.abs(np.sin(phi)), np.abs(np.cos(phi)))
    return phi, np.stack([np.interp(fold, psis, R[:, j]) for j in range(R.shape[1])])   # (nz, n)


def hull_ratio(phi, r):
    from scipy.spatial import ConvexHull
    P = np.column_stack([r * np.cos(phi), r * np.sin(phi)])
    A = 0.5 * abs(np.dot(P[:, 0], np.roll(P[:, 1], -1)) - np.dot(P[:, 1], np.roll(P[:, 0], -1)))
    return float(A / ConvexHull(P).volume)


def descriptors(inner, outer, psis, r0, info=None):
    zf = min(float(row[int(np.argmax(row[:, 2])), 2]) for row in inner)
    z = np.linspace(0.0, zf, 801)
    R = r_of_z(inner, z)
    phi, Rf = full_circle(R, psis)
    area = 0.5 * np.trapezoid(np.concatenate([Rf, Rf[:, :1]], axis=1) ** 2,
                              np.concatenate([phi, [2 * math.pi]]), axis=1)
    a0 = math.pi * r0 ** 2
    i, j = np.unravel_index(np.nanargmin(R), R.shape)
    rmin = float(R[i, j])
    after = z > z[j]
    rec = np.where(after & (np.nanmin(R, axis=0) >= r0 - 1e-9))[0]
    # axial occlusion of the source disk: fraction of the disk area beyond min_z r(z, psi)
    rmin_psi = np.nanmin(Rf, axis=0)
    occl = float(np.mean(np.clip(1.0 - (np.minimum(rmin_psi, r0) / r0) ** 2, 0, 1)))
    four = {}
    for n in (2, 4, 6):
        c = (Rf * np.cos(n * phi)).mean(axis=1) * 2 / Rf.mean(axis=1)
        four[f"c{n}"] = c
    hull = [hull_ratio(phi, Rf[k]) for k in range(0, len(z), 20)]
    zt = np.array([row[int(np.argmax(row[:, 2])), 2] for row in inner])
    rt = np.array([np.hypot(*row[int(np.argmax(row[:, 2])), :2]) for row in inner])
    pts = np.concatenate([inner.reshape(-1, 3), outer.reshape(-1, 3)])
    from scipy.spatial import cKDTree
    d_shell, _ = cKDTree(inner.reshape(-1, 3)).query(outer.reshape(-1, 3))
    entry = []
    for row in inner:
        entry.append(math.degrees(math.atan2(np.hypot(*row[1, :2]) - np.hypot(*row[0, :2]), row[1, 2] - row[0, 2])))
    rim = inner[:, -1, :]
    d = {
        "r0_mm": r0, "min_r_over_r0": rmin / r0, "waist_psi_deg": float(math.degrees(psis[i])), "waist_z_mm": float(z[j]),
        "waist_z_over_d": float(z[j] / (2 * r0)), "true_pinch": bool(rmin < r0 - 1e-6),
        "recross_z_mm": float(z[rec[0]]) if (rmin < r0 - 1e-6 and rec.size) else None,
        "source_disk_occlusion": occl, "min_opposing_chord_mm": float(2 * rmin),
        "area_min_over_source": float(np.min(area) / a0), "area_min_z_mm": float(z[int(np.argmin(area))]),
        "area_monotone": bool(np.all(np.diff(area) >= -1e-6 * a0)),
        "hull_ratio_min": float(min(hull)),
        "entry_angle_deg_range": [float(min(entry)), float(max(entry))],
        "shell_offset_mm_minmax": [float(d_shell.min()), float(d_shell.max())],
        "outer_W_mm": float(2 * np.max(np.abs(pts[:, 0]))), "outer_H_mm": float(2 * np.max(np.abs(pts[:, 1]))),
        "outer_D_mm": float(pts[:, 2].max() - min(pts[:, 2].min(), -3.0)),
        "front_aperture_W_mm": float(2 * rt[0]), "front_aperture_H_mm": float(2 * rt[-1]),
        "roll_on_z_spread_mm": float(np.ptp(zt)), "rim_z_mm_minmax": [float(rim[:, 2].min()), float(rim[:, 2].max())],
        "max_wall_z_mm": float(inner[..., 2].max()), "forward_core_min_z_mm": zf,
    }
    arrays = {"z": z, "R": R, "psis": psis, "area": area, **{k: v for k, v in four.items()}}
    return d, arrays


def deviation(arr, ctrl):
    """delta(z, psi) = r - r_ref on the common forward domain."""
    z = arr["z"] if arr["z"][-1] <= ctrl["z"][-1] else ctrl["z"]
    Ra = np.stack([np.interp(z, arr["z"], r) for r in arr["R"]])
    Rc = np.stack([np.interp(z, ctrl["z"], r) for r in ctrl["R"]])
    if Ra.shape[0] != Rc.shape[0]:
        Rc = np.stack([np.interp(arr["psis"], ctrl["psis"], Rc[:, k]) for k in range(len(z))], axis=1)
    return z, Ra - Rc, Rc


def authority(z, delta, L, thr):
    """Axial extent of a coherent directional departure: z where max_psi |delta| >= thr."""
    on = np.nanmax(np.abs(delta), axis=0) >= thr
    band = (z >= 0.4 * L) & (z <= 0.8 * L)
    runs, best, cur = [], 0.0, 0.0
    dz = z[1] - z[0]
    for k in range(len(z)):
        cur = cur + dz if (on[k] and band[k]) else 0.0
        best = max(best, cur)
    last = float(z[np.where(on)[0][-1]]) if on.any() else None
    return {"threshold_mm": thr, "contiguous_in_0.4-0.8L_mm": best, "contiguous_fraction_of_L": best / L,
            "last_z_mm": last, "last_z_over_L": None if last is None else last / L,
            "max_abs_delta_mm": float(np.nanmax(np.abs(delta))),
            "max_abs_delta_in_0.4-0.8L_mm": float(np.nanmax(np.abs(delta[:, band]))) if band.any() else None}


# ----------------------------------------------------------------------------- mesh
def mesh_geo(geo, cfg, out_dir, mode, epw=None, throat_res_scale=None, f_max=None):
    from hornlab_search.mesh import grid_build
    ms = mesh_spec(mode, cfg)
    if f_max:
        ms = replace(ms, f_max_hz=float(f_max))
    if epw is not None:
        ms = replace(ms, epw=float(epw))
    if geo["meta"].get("row_span") == "half":
        ms = replace(ms, quadrants="14")
    orig = grid_build.res_mm_for_spec
    if throat_res_scale:
        def patched(mesh, cfg_):
            res = orig(mesh, cfg_)
            res["throat"] = res["throat"] * float(throat_res_scale)
            return res
        grid_build.res_mm_for_spec = patched
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        g = {k: v for k, v in geo.items()}
        res = grid_build.build_grid_mesh(g, ms, out_dir / "mesh.msh", cfg, mode=mode)
    finally:
        grid_build.res_mm_for_spec = orig
    return res, ms


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


# ----------------------------------------------------------------------------- bank
def cmd_bank(args):
    doc = yaml.safe_load(Path(args.cases).read_text(encoding="utf-8"))
    cfg = load_config(ROOT / doc["mesh_config"])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    ids = [c["id"] for c in doc["cases"]] if not args.only else args.only
    man_path = out / "manifest.json"
    manifest = json.loads(man_path.read_text()) if man_path.exists() else {}
    arrays_by = {}
    for cid in ids:
        case = resolve_case(doc, cid)
        if args.span:
            case["span"] = args.span
        row = {"id": cid, "group": case.get("group"), "purpose": case.get("purpose"), "control": case.get("control"),
               "status": "?", "schema": K.SCHEMA}
        cdir = out / cid
        cdir.mkdir(parents=True, exist_ok=True)
        try:
            if case.get("pilot"):
                geo, r0, ts = build_pilot_v1(case)
                psis = np.arctan2(np.asarray(geo["inner_points"])[:, 0, 1], np.asarray(geo["inner_points"])[:, 0, 0])
                psis[0], psis[-1] = 0.0, 0.5 * math.pi
                row.update(schema="throat-sculpt-v1 / parent (pilot route, unchanged)", ts=ts, build_s=None)
            else:
                geo, rows, psis, info, r0, dt = build_geometry(case)
                row.update(build_s=round(dt, 2), resolved_spec=case["spec"],
                           rows_info=[{k: v for k, v in i.items() if k != "dense_forward"} for i in info[:: max(1, len(info) // 8)]],
                           min_self_approach_mm=geo["meta"]["min_self_approach_mm"],
                           implementation_sha256=K.implementation_digest()[:16])
            inner, outer = (geo["_quarter"][0], geo["_quarter"][1]) if "_quarter" in geo else (
                np.asarray(geo["inner_points"]), np.asarray(geo["outer_points"]))
            geo.pop("_quarter", None)
            d, arr = descriptors(inner, outer, psis, r0)
            row.update(descriptors=d)
            np.savez_compressed(cdir / "rows.npz", inner=inner, outer=outer, **arr)
            arrays_by[cid] = arr
            row["status"] = "built"
            if not args.no_mesh:
                t0 = time.perf_counter()
                # Finer throat elements next to a deep pinch on a mirror plane can trip the pinned mesher's
                # symmetry-plane guard (mesher.py _remove_symmetry_plane_slivers). Step back and RECORD it.
                scales = [args.throat_res_scale] if args.throat_res_scale else [None]
                scales += [s for s in (0.75, 1.0) if args.throat_res_scale and s > args.throat_res_scale]
                attempts = []
                for sc in scales:
                    try:
                        mres, ms = mesh_geo(geo, cfg, cdir / "mesh", args.mode, args.epw, sc, args.fmax)
                        break
                    except Exception as exc:          # noqa: BLE001
                        attempts.append({"throat_res_scale": sc, "error": f"{type(exc).__name__}: {exc}"})
                        if sc == scales[-1]:
                            raise
                row.update(status="meshed", mesh_s=round(time.perf_counter() - t0, 1), mesh_epw=ms.epw,
                           mesh_f_max_hz=ms.f_max_hz, mesh_sha16=sha(cdir / "mesh" / "mesh.msh"),
                           n_triangles=getattr(mres, "n_triangles", None), dofs=getattr(mres, "dofs", None),
                           throat_res_scale=sc, throat_res_refused=attempts)
        except Exception as exc:                      # noqa: BLE001 - every refusal is evidence
            row.update(status="refused", error=f"{type(exc).__name__}: {exc}")
        (cdir / "case.json").write_text(json.dumps(row, indent=1, default=_js) + "\n", encoding="utf-8")
        manifest[cid] = row
        dd = row.get("descriptors") or {}
        print(f"{cid:12s} {row['status']:8s} min r/r0 {dd.get('min_r_over_r0', float('nan')):.3f} "
              f"outer {dd.get('outer_W_mm', 0):.0f}x{dd.get('outer_H_mm', 0):.0f}x{dd.get('outer_D_mm', 0):.0f} "
              f"tri {row.get('n_triangles')} {row.get('error', '')}", flush=True)
    # deviations vs declared controls (needs both rows.npz on disk)
    for cid in ids:
        row = manifest[cid]
        ctl = row.get("control")
        if not ctl or row["status"] == "refused" or (out / ctl / "rows.npz").exists() is False:
            continue
        A = dict(np.load(out / cid / "rows.npz"))
        C = dict(np.load(out / ctl / "rows.npz"))
        if abs(float(row["descriptors"]["r0_mm"]) - float(manifest[ctl]["descriptors"]["r0_mm"])) > 1e-9:
            continue
        z, delta, _ = deviation(A, C)
        L = float(z[-1])
        thr = max(1.0, 3.0 * float(args.surface_err_mm))
        row["vs_control"] = authority(z, delta, L, thr)
        (out / cid / "case.json").write_text(json.dumps(row, indent=1, default=_js) + "\n", encoding="utf-8")
    man_path.write_text(json.dumps(manifest, indent=1, default=_js) + "\n", encoding="utf-8")
    keys = ["id", "group", "status", "control", "min_r_over_r0", "waist_psi_deg", "waist_z_mm", "recross_z_mm",
            "source_disk_occlusion", "area_min_over_source", "hull_ratio_min", "outer_W_mm", "outer_H_mm", "outer_D_mm",
            "front_aperture_W_mm", "front_aperture_H_mm", "roll_on_z_spread_mm", "n_triangles", "mesh_sha16",
            "authority_mm", "authority_last_z_over_L", "error"]
    with open(out / "manifest.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(keys)
        for cid, row in manifest.items():
            d = row.get("descriptors") or {}
            vc = row.get("vs_control") or {}
            w.writerow([cid, row.get("group"), row["status"], row.get("control"),
                        *[_r(d.get(k)) for k in keys[4:17]], row.get("n_triangles"), row.get("mesh_sha16"),
                        _r(vc.get("contiguous_in_0.4-0.8L_mm")), _r(vc.get("last_z_over_L")), row.get("error", "")])


def _r(v):
    return round(v, 4) if isinstance(v, float) else v


def _js(o):
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.bool_):
        return bool(o)
    return str(o)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("bank")
    b.add_argument("cases")
    b.add_argument("--out", required=True)
    b.add_argument("--only", nargs="*")
    b.add_argument("--no-mesh", action="store_true")
    b.add_argument("--mode", default="verify")
    b.add_argument("--epw", type=float)
    b.add_argument("--throat-res-scale", type=float)
    b.add_argument("--span", choices=("quarter", "half"), help="override every case's span")
    b.add_argument("--fmax", type=float, help="mesh f_max (Hz); default = the config mode's")
    b.add_argument("--surface-err-mm", type=float, default=0.25,
                   help="measured emitted-surface error; the authority threshold is max(1 mm, 3x this)")
    args = ap.parse_args(argv)
    if args.cmd == "bank":
        cmd_bank(args)


if __name__ == "__main__":
    main()
