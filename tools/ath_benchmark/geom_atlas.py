"""Common-scale geometry atlas + measured descriptors for ATH reference surfaces (CPU only).

Inputs are the bank contracts:

* ``ath``  -- an Ath ``surface.npz`` (``xyz_mm, tri, phys, tag_ids, tag_names``);
* ``cad``  -- an imported original CAD surface, same contract (``import_cad_surface.py``);
* ``msh``  -- a HornFab ``.msh`` (metres; read through ``hornlab_search.compare.mshio``).

The measurements are computed the same way for every source, so an original CAD and a native
reconstruction are directly comparable:

* full-360 robust section at each axial station (ray first hit -> inner wall);
* r_H, r_V, r_D (45 deg), section area, aspect ratio, perimeter;
* flare onset by plane (first z where r > 1.05 x throat radius), waist (minimum r / area and its z),
  area expansion rate, wall angle, longitudinal curvature;
* mouth dimensions from the extreme-vertex slab (not from a failing plane cut at the rim);
* mouth roundover/rollback depth (wall vertices beyond the lip plane), when present.

Everything is written as JSON plus a multi-panel PNG (no per-case rendering pipeline is invented:
matplotlib is used directly).

Usage::

    .venv\\Scripts\\python.exe -m tools.ath_benchmark.geom_atlas \
        --case slot:cad:<...>/slot_2021.npz --case x:ath:<...>/surface.npz \
        --out <dir> --title "ATH geometry atlas"

    # single-case descriptor JSON only
    .venv\\Scripts\\python.exe -m tools.ath_benchmark.geom_atlas --case slot:cad:<...>.npz --out <dir>
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from tools.ath_benchmark import geom_metrics as gm

PHIS = np.linspace(0.0, 2.0 * math.pi, 181)[:-1]


def _load(kind: str, path: Path) -> dict:
    if kind in ("ath", "cad"):
        z = np.load(path, allow_pickle=True)
        return {"xyz": np.asarray(z["xyz_mm"], float), "tri": np.asarray(z["tri"], np.int64),
                "phys": np.asarray(z.get("phys", np.ones(len(z["tri"]), int)), np.int64),
                "names": {int(t): str(n) for t, n in zip(z["tag_ids"], z["tag_names"])}
                if "tag_ids" in z else {1: "SD1G0"}, "units": "mm"}
    if kind == "msh":
        from hornlab_search.compare.mshio import read_msh
        m = read_msh(path)
        return {"xyz": m.xyz * 1000.0, "tri": m.tri, "phys": m.phys,
                "names": dict(m.names), "units": "mm"}
    raise SystemExit(f"unknown case kind {kind!r} (ath|cad|msh)")


def _wall_tris(surf: dict, tag: str | None = None) -> np.ndarray:
    """Triangles of the radiating wall (tag name SD*G*), all when no tag matches.

    ``tag`` pins an explicit physical group (name or id), needed for an Ath surface that merges the
    horn and its enclosure into one tag (Tritonia-F/M); the native mesh splits them.
    """
    names = surf["names"]
    if tag:
        if tag.lstrip("-").isdigit():
            ids = [int(tag)]
        else:
            ids = [t for t in np.unique(surf["phys"]) if names.get(int(t), "") == tag]
        if not ids:
            raise SystemExit(f"tag {tag!r} not in {sorted(names.values())}")
        sel = np.isin(surf["phys"], ids)
    else:
        # Prefer the inner wall tag (SD1G0) when the export also carries an offset outer shell
        # (SD2G0); otherwise every G tag is wall-like (enclosure cases are pinned explicitly).
        if any(names.get(int(t), "") == "SD1G0" for t in np.unique(surf["phys"])):
            sel = np.isin(surf["phys"], [t for t in np.unique(surf["phys"])
                                         if names.get(int(t), "") == "SD1G0"])
        else:
            wall = [t for t in np.unique(surf["phys"]) if "G" in names.get(int(t), "")]
            sel = np.isin(surf["phys"], wall) if wall else np.ones(len(surf["tri"]), bool)
    return surf["xyz"][surf["tri"][sel]]


def _at(phis: np.ndarray, r: np.ndarray, ang_deg: float) -> float:
    return float(gm.radii_at_angles(r, phis, np.array([ang_deg]))[0])


def _perimeter(r: np.ndarray) -> float:
    phis = np.r_[PHIS, PHIS[0]]
    rr = np.r_[r, r[0]]
    x, y = rr * np.cos(phis), rr * np.sin(phis)
    return float(np.sum(np.hypot(np.diff(x), np.diff(y))))


def _section(tris: np.ndarray, z: float) -> dict | None:
    segs, _ = gm.section_segments_robust(tris, z)
    if segs.size == 0:
        return None
    radii, hits = gm.ray_hits(segs, PHIS)
    r = gm.first_hit(radii)
    ok = np.isfinite(r)
    if ok.sum() < 0.45 * PHIS.size:
        return None
    # fill the missing rays by interpolation so the closed area stays defined (a strongly
    # asymmetric or rolled wall can leave a plane without a hit on a sector)
    n_missing = int((~ok).sum())
    if not ok.all():
        r = np.interp(PHIS, PHIS[ok], r[ok], period=2.0 * math.pi)
    return {
        "z_mm": float(z),
        "n_missing_rays": n_missing,
        "area_mm2": gm.closed_area(PHIS, r),
        "r_h_mm": 0.5 * (_at(PHIS, r, 0.0) + _at(PHIS, r, 180.0)),
        "r_v_mm": 0.5 * (_at(PHIS, r, 90.0) + _at(PHIS, r, 270.0)),
        "r_d_mm": 0.25 * (_at(PHIS, r, 45.0) + _at(PHIS, r, 135.0)
                          + _at(PHIS, r, 225.0) + _at(PHIS, r, 315.0)),
        "perimeter_mm": float(_perimeter(r)),
        "r_min_mm": float(r.min()),
        "r_max_mm": float(r.max()),
        "r_phi_mm": [round(float(v), 3) for v in r],
        "phis_deg": [round(float(math.degrees(v)), 3) for v in PHIS],
    }


def describe(surf: dict, *, label: str, n_stations: int = 31,
             tag: str | None = None) -> dict:
    tris = _wall_tris(surf, tag)
    xyz = surf["xyz"]
    # The throat plane is the source-cap plane (SD*D* tag) when the export carries one; a native
    # mesh does. Anything behind it is a rear surface / rear chamber, not horn length.
    throat_z = 0.0
    for t in np.unique(surf["phys"]):
        nm = surf["names"].get(int(t), "")
        if "D" in nm and "G" not in nm:  # SD1D1001 source cap, not SD1G0 wall
            v = surf["xyz"][surf["tri"][np.isin(surf["phys"], [t])]].reshape(-1, 3)
            throat_z = float(np.median(v[:, 2]))
            break
    tris = tris[tris[:, :, 2].min(1) >= throat_z - 0.5]
    if len(tris) < 16:
        raise SystemExit(f"{label}: no wall triangles at/after the throat plane")
    zmax = float(tris[:, :, 2].max())
    zmin = max(float(tris[:, :, 2].min()), throat_z)
    length = zmax - zmin
    stations = []
    for z in np.linspace(zmin + 0.01 * length, zmin + 0.96 * length, n_stations):
        s = _section(tris, float(z))
        if s is not None:
            s["z_rel"] = (s["z_mm"] - zmin) / length
            stations.append(s)
    if len(stations) < 4:
        raise SystemExit(f"{label}: only {len(stations)} usable sections; the surface is not a "
                         "radial horn graph in this frame")

    st = {k: np.array([s[k] for s in stations]) for k in stations[0]}
    z = st["z_mm"]
    # smooth derivatives over the station spacing
    dz = np.gradient(z)
    dA = np.gradient(st["area_mm2"]) / dz
    ang_h = np.degrees(np.arctan2(np.gradient(st["r_h_mm"]), dz))
    ang_v = np.degrees(np.arctan2(np.gradient(st["r_v_mm"]), dz))

    def onset(key: str, factor: float = 1.10) -> float | None:
        base = float(st[key][0])
        d = st[key] - factor * base
        above = np.nonzero(d > 0)[0]
        if not above.size:
            return None
        i = int(above[0])
        if i == 0:
            return float(z[0])
        # linear crossing between station i-1 and i
        z0, z1, d0, d1 = z[i - 1], z[i], d[i - 1], d[i]
        return float(z0 + (z1 - z0) * (-d0) / (d1 - d0)) if d1 != d0 else float(z1)

    # mouth: the horn's widest lateral extent (the lip slab is unreliable on a nearly axial wall)
    mouth_w = float(tris[:, :, 0].max() - tris[:, :, 0].min())
    mouth_h = float(tris[:, :, 1].max() - tris[:, :, 1].min())
    # roundover/rollback: how far the final wall extends past the median last-station plane
    rollback = max(0.0, zmax - float(np.percentile(st["z_mm"], 96.0)))

    i_waist = int(np.argmin(st["area_mm2"]))
    i_wh = int(np.argmin(st["r_h_mm"]))
    i_wv = int(np.argmin(st["r_v_mm"]))

    return {
        "label": label,
        "length_mm": float(length),
        "frame_z_mm": [zmin, zmax],
        "throat_plane_source_z_mm": throat_z,
        "n_triangles_wall": int(len(tris)),
        "throat": {"z_mm": float(z[0]), "r_h_mm": float(st["r_h_mm"][0]),
                   "r_v_mm": float(st["r_v_mm"][0]), "area_mm2": float(st["area_mm2"][0])},
        "mouth": {"width_mm": mouth_w, "height_mm": mouth_h,
                  "width_height_ratio": mouth_w / mouth_h if mouth_h else None,
                  "rollback_depth_mm": rollback},
        "waist": {"area_min_mm2": float(st["area_mm2"][i_waist]),
                  "area_min_z_mm": float(z[i_waist]),
                  "r_h_min_mm": float(st["r_h_mm"][i_wh]), "r_h_min_z_mm": float(z[i_wh]),
                  "r_v_min_mm": float(st["r_v_mm"][i_wv]), "r_v_min_z_mm": float(z[i_wv])},
        "flare_onset": {"h_z_mm": onset("r_h_mm"), "v_z_mm": onset("r_v_mm"),
                        "d_z_mm": onset("r_d_mm")},
        "aspect": {"r_h_over_r_v_start": float(st["r_h_mm"][0] / st["r_v_mm"][0]),
                   "r_h_over_r_v_end": float(st["r_h_mm"][-1] / st["r_v_mm"][-1])},
        "expansion": {"area_ratio_end_start": float(st["area_mm2"][-1] / st["area_mm2"][0]),
                      "dA_dz_mm": [float(v) for v in dA],
                      "wall_angle_h_deg": [float(v) for v in ang_h],
                      "wall_angle_v_deg": [float(v) for v in ang_v],
                      "curvature_h_1_per_mm": [float(v) for v in
                                               np.gradient(np.gradient(st["r_h_mm"]), dz)],
                      "curvature_v_1_per_mm": [float(v) for v in
                                               np.gradient(np.gradient(st["r_v_mm"]), dz)]},
        "stations": stations,
    }


# --------------------------------------------------------------------------- plotting

def _style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"figure.dpi": 130, "font.size": 8, "axes.grid": True,
                         "grid.alpha": 0.25, "axes.spines.top": False,
                         "axes.spines.right": False})
    return plt


def _views(ax, tris, view: tuple[int, int], step: int = 7) -> None:
    a, b = view
    for tri in tris[::step]:
        ax.plot(np.r_[tri[:, a], tri[0, a]], np.r_[tri[:, b], tri[0, b]], "-", lw=0.15,
                color="0.15")
    ax.set_aspect("equal")
    ax.set_xlabel("xyz"[a] + " (mm)")
    ax.set_ylabel("xyz"[b] + " (mm)")


def plot_atlas(records: dict[str, dict], out: Path, title: str) -> None:
    plt = _style()
    order = list(records)
    fig = plt.figure(figsize=(15, 9))
    gs = fig.add_gridspec(3, 3, height_ratios=[1.0, 1.0, 1.0])
    panels = [("r_h_mm", "H meridian r(z)"), ("r_v_mm", "V meridian r(z)"),
              ("area_mm2", "section area A(z)")]
    for j, (key, lab) in enumerate(panels):
        ax = fig.add_subplot(gs[0, j])
        for name in order:
            rec = records[name]
            st = rec["stations"]
            z = np.array([s["z_rel"] for s in st])
            y = np.array([s[key] for s in st])
            ax.plot(z, y / (y[0] if key != "area_mm2" else 1.0), label=name)
        ax.set_title(lab + (" (x throat)" if key != "area_mm2" else ""))
        ax.set_xlabel("z / L")
        if j == 2:
            ax.legend(fontsize=6)
    for j, (key, lab) in enumerate([("r_h_mm", "H wall angle"), ("r_v_mm", "V wall angle")]):
        ax = fig.add_subplot(gs[1, j])
        for name in order:
            st = records[name]["stations"]
            z = np.array([s["z_rel"] for s in st])
            ang = np.array(records[name]["expansion"]["wall_angle_h_deg" if key == "r_h_mm"
                                                          else "wall_angle_v_deg"])
            ax.plot(z, ang, label=name)
        ax.set_title(lab + " (deg)")
        ax.set_xlabel("z / L")
    ax = fig.add_subplot(gs[1, 2])
    for name in order:
        st = records[name]["stations"]
        z = np.array([s["z_rel"] for s in st])
        ax.plot(z, np.array([s["r_h_mm"] for s in st]) / np.array([s["r_v_mm"] for s in st]),
                label=name)
    ax.set_title("aspect r_H / r_V")
    ax.set_xlabel("z / L")
    for j, name in enumerate(order[:3]):
        ax = fig.add_subplot(gs[2, j], projection=None)
        rec = records[name]
        surf = rec["_surface"]
        tris = _wall_tris(surf, rec["source"].get("tag"))
        _views(ax, tris, (0, 2) if j % 2 == 0 else (1, 2), step=17)
        ax.set_title(f"{name}: " + ("x-z" if j % 2 == 0 else "y-z"), fontsize=8)
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(out / "atlas.png")
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--case", action="append", required=True,
                    metavar="LABEL:KIND:PATH", help="KIND in ath|cad|msh; repeatable")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--title", default="ATH reference geometry atlas")
    ap.add_argument("--no-plot", action="store_true")
    args = ap.parse_args(argv)

    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    records: dict[str, dict] = {}
    for spec in args.case:
        try:
            label, kind, raw = spec.split(":", 2)
        except ValueError:
            raise SystemExit(f"--case expects LABEL:KIND:PATH, got {spec!r}")
        tag = None
        if "@" in raw:
            raw, tag = raw.split("@", 1)
        surf = _load(kind, Path(raw))
        rec = describe(surf, label=label, tag=tag)
        rec["source"] = {"kind": kind, "path": str(raw), "tag": tag}
        records[label] = rec
        if not args.no_plot:
            records[label]["_surface"] = surf

    payload = {k: {kk: vv for kk, vv in v.items() if not kk.startswith("_")}
               for k, v in records.items()}
    (out / "descriptors.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"{'case':24s} {'L':>7s} {'throat rH/rV':>15s} {'mouth':>14s} {'A ratio':>9s} "
          f"{'onset H/V/D':>20s}")
    for name, rec in payload.items():
        t, m, f = rec["throat"], rec["mouth"], rec["flare_onset"]
        print(f"{name:24s} {rec['length_mm']:7.1f} "
              f"{t['r_h_mm']:6.1f}/{t['r_v_mm']:5.1f} "
              f"{m['width_mm']:6.0f}x{m['height_mm']:5.0f} "
              f"{rec['expansion']['area_ratio_end_start']:9.1f} "
              f"{f['h_z_mm']!s:>6s}/{f['v_z_mm']!s:>6s}/{f['d_z_mm']!s:>6s}")
    if not args.no_plot and records:
        plot_atlas(records, out, args.title)
        print(f"wrote {out / 'atlas.png'}")
    print(f"wrote {out / 'descriptors.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
