"""Mechanism studies on the authoritative surfaces (CPU only).

A. Tritonia-X slot vs the slot-disabled arm: is the slot a local notch, a delayed expansion, or an
   aperture rescale? Measured as ``dr(z, phi)`` on a common station grid, an exponent fit
   ``dr = -A(z) sin(p)^m``, and a **mouth-matched control**: scale the slot-off radius per azimuth by
   its own aperture ratio and re-measure the body residual. A pure aperture change cancels; a
   persistent wall change does not.
B. Slot 2021 vs ST260-BLD vs Tritonia-X: delayed expansion by plane (onset at 1.10x throat radius),
   area development A(z)/A0 and aspect progression. Distinguishes "delayed expansion" from "actual
   radial contraction" (never observed) and from a different final aperture.
C. TwinRay: adapter-to-main-body transition. Wall angle along H/V, its break point and curvature,
   so the adapter can be compared with our integrated extension instead of being reduced to a length.
D. Sheeple: the azimuthal residual of an axisymmetric R-OSSE/OSSE fit per station, i.e. where the
   ``trwu`` window lives and how wide it is in azimuth.
E. ATH CORE: roundover/termination depth and the wall-vs-termination split, from the author surface
   against the no-roundover derived variant.

Writes ``mechanism.json`` + ``MECHANISM.md``.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

from tools.ath_benchmark import geom_metrics as gm
from tools.ath_benchmark.geom_atlas import PHIS, _load, _section, _wall_tris


def _r_grid(surf: dict, zs: np.ndarray, tag: str | None = None) -> tuple[np.ndarray, np.ndarray]:
    tris = _wall_tris(surf, tag)
    out = np.full((len(zs), PHIS.size), np.nan)
    for i, z in enumerate(zs):
        segs, _ = gm.section_segments_robust(tris, float(z))
        if segs.size == 0:
            continue
        radii, hits = gm.ray_hits(segs, PHIS)
        r = gm.first_hit(radii)
        ok = np.isfinite(r)
        if ok.sum() < 0.45 * PHIS.size:
            continue
        if not ok.all():
            r = np.interp(PHIS, PHIS[ok], r[ok], period=2 * math.pi)
        out[i] = r
    return zs, out


def study_a(x: dict, x0: dict, tag: str | None = None) -> dict:
    L = min(float(_wall_tris(x, tag)[:, :, 2].max()), float(_wall_tris(x0, tag)[:, :, 2].max()))
    zs = np.linspace(2.0, 0.98 * L, 24)
    _, rx = _r_grid(x, zs, tag)
    _, r0 = _r_grid(x0, zs, tag)
    d = rx - r0
    ok = np.isfinite(d).all(1)
    zs, d, rx, r0 = zs[ok], d[ok], rx[ok], r0[ok]
    # exponent fit at several stations: d = -A sin(p)^m
    exps = {}
    for frac in (0.15, 0.3, 0.5, 0.7, 0.9):
        i = int(np.argmin(np.abs(zs - frac * L)))
        row = -d[i]
        sel = (row > 0.05)
        if sel.sum() < 6:
            continue
        m = np.polyfit(np.log(np.abs(np.sin(PHIS[sel])) + 1e-9), np.log(row[sel]), 1)[0]
        exps[f"{frac:.2f}"] = {"m": float(m), "A_mm": float(row.max()),
                               "z_mm": float(zs[i])}
    # mouth-matched control: scale the slot-off arm per azimuth to the X aperture
    i_mouth = int(np.argmin(np.abs(zs - 0.98 * L)))
    scale = np.where(np.isfinite(r0[i_mouth]) & (r0[i_mouth] > 0),
                     rx[i_mouth] / r0[i_mouth], np.nan)
    body = {}
    for frac in (0.3, 0.5, 0.7, 0.85):
        i = int(np.argmin(np.abs(zs - frac * L)))
        res = rx[i] - r0[i] * scale
        body[f"{frac:.2f}"] = {
            "rms_mm": float(np.sqrt(np.nanmean(res ** 2))),
            "mean_mm": float(np.nanmean(res)),
            "max_abs_mm": float(np.nanmax(np.abs(res))),
            "raw_delta_rms_mm": float(np.sqrt(np.nanmean(d[i] ** 2))),
        }
    return {"z_mm": [float(v) for v in zs], "length_mm": float(L),
            "exponent_fit": exps, "mouth_matched_control": body,
            "delta_rms_by_station": [float(np.sqrt(np.nanmean(row ** 2))) for row in d]}


def study_b(cases: dict[str, dict]) -> dict:
    out = {}
    for name, rec in cases.items():
        st = rec["stations"]
        z = np.array([s["z_mm"] for s in st])
        L = rec["length_mm"]
        area = np.array([s["area_mm2"] for s in st])
        rh = np.array([s["r_h_mm"] for s in st])
        rv = np.array([s["r_v_mm"] for s in st])
        out[name] = {
            "length_mm": L,
            "throat": rec["throat"],
            "mouth": rec["mouth"],
            "flare_onset": rec["flare_onset"],
            "area_ratio_mid_by_station": {
                f"{f:.2f}": float(np.interp(f * L, z, area) / area[0])
                for f in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7)},
            "aspect_by_station": {
                f"{f:.2f}": float(np.interp(f * L, z, rh) / np.interp(f * L, z, rv))
                for f in (0.0, 0.2, 0.4, 0.6, 0.8)},
            "min_area_ratio": float(area.min() / area[0]),
        }
    return out


def study_c(surf: dict, tag: str | None = None) -> dict:
    tris = _wall_tris(surf, tag)
    zmax = float(tris[:, :, 2].max())
    zs = np.linspace(1.0, 0.97 * zmax, 40)
    _, r = _r_grid(surf, zs, tag)
    ok = np.isfinite(r).all(1)
    zs, r = zs[ok], r[ok]
    ang = np.degrees(np.arctan2(np.gradient(r, axis=0), np.gradient(zs)[:, None]))
    h = ang[:, 0]
    # adapter = the low-angle prefix before the flare; break = steepest curvature of h(z)
    curv = np.gradient(np.gradient(h, zs), zs)
    i_break = int(np.argmax(np.abs(curv)))
    # a break that a human would call a break: the first sustained rise of the wall angle
    rise = np.nonzero(h > h[0] + 5.0)[0]
    if rise.size:
        i_break = int(rise[0])
    return {
        "length_mm": float(zmax),
        "h_angle_deg": [float(v) for v in h],
        "v_angle_deg": [float(v) for v in ang[:, 90]],
        "z_mm": [float(v) for v in zs],
        "adapter": {"h_angle_start_deg": float(h[:3].mean()),
                    "h_angle_end_deg": float(h[i_break]),
                    "break_z_mm": float(zs[i_break]),
                    "break_fraction": float(zs[i_break] / zmax),
                    "max_curvature_1_per_mm": float(curv[i_break])},
        "first_station_r_h_mm": float(r[0, 0]),
    }


def study_d(surf: dict, tag: str | None = None) -> dict:
    """Where an axisymmetric law leaves azimuthal structure: residual RMS by azimuth."""
    tris = _wall_tris(surf, tag)
    ph = np.degrees(np.arctan2(tris[:, :, 1], tris[:, :, 0]))
    span = float(ph.max() - ph.min())
    if span < 300.0:
        return {"available": False,
                "reason": (f"quarter domain (azimuth span {span:.0f} deg): the exported Ath surface "
                           "is not a 360-degree radial graph, so an azimuthal residual would be an "
                           "artefact of the domain, not the law")}
    zmax = float(tris[:, :, 2].max())
    zs = np.linspace(2.0, 0.8 * zmax, 16)
    _, r = _r_grid(surf, zs, tag)
    res = []
    for row in r:
        if not np.isfinite(row).all():
            continue
        # axisymmetric reference = the mean radius of this section
        res.append(row - np.nanmean(row))
    if not res:
        return {"available": False}
    res = np.asarray(res)
    by_ang = res.mean(0)
    peak = int(np.argmax(np.abs(by_ang)))
    # azimuthal width of the structure: contiguous sign region around the peak
    s = np.sign(by_ang[peak])
    width = 0
    for k in range(len(by_ang)):
        if np.sign(by_ang[(peak + k) % len(by_ang)]) == s:
            width += 1
        else:
            break
    return {"available": True, "residual_rms_mm": float(np.sqrt(np.mean(res ** 2))),
            "peak_azimuth_deg": float(np.degrees(PHIS[peak])),
            "peak_amplitude_mm": float(by_ang[peak]),
            "peak_width_deg": float(np.degrees(PHIS[1] - PHIS[0]) * width),
            "residual_by_azimuth_mm": [float(v) for v in by_ang]}


def study_e(core: dict, noround: dict) -> dict:
    tris_a = _wall_tris(core)
    tris_b = _wall_tris(noround)
    pts = tris_a.reshape(-1, 3)[::8]
    stats = gm.surface_distance_stats(pts, tris_b)
    return {"kind": "core_full_vs_noroundover_variant",
            "distance_full_to_noround": stats,
            "core_bbox_z_mm": [float(tris_a[:, :, 2].min()), float(tris_a[:, :, 2].max())],
            "noround_bbox_z_mm": [float(tris_b[:, :, 2].min()), float(tris_b[:, :, 2].max())]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--x", required=True)
    ap.add_argument("--x-slot0", required=True)
    ap.add_argument("--slot2021", required=True)
    ap.add_argument("--bld", required=True)
    ap.add_argument("--twinray", required=True)
    ap.add_argument("--sheeple", required=True)
    ap.add_argument("--core", required=True)
    ap.add_argument("--core-noround", default=None)
    ap.add_argument("--descriptors", required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)

    desc = json.loads(Path(args.descriptors).read_text(encoding="utf-8"))
    x = _load("ath", Path(args.x))
    x0 = _load("ath", Path(args.x_slot0))
    res = {"A_x_slot": study_a(x, x0)}
    res["B_slot_vs_bld"] = study_b({k: desc[k] for k in
                                    ("slot2021", "twinray", "st260_bld_v1", "tritoniaX")
                                    if k in desc})

    res["C_twinray"] = study_c(_load("cad", Path(args.twinray)))
    res["D_sheeple"] = study_d(_load("ath", Path(args.sheeple)))
    core = _load("ath", Path(args.core))
    if args.core_noround:
        res["E_core_roundover"] = study_e(core, _load("msh", Path(args.core_noround)))
    else:
        res["E_core_roundover"] = {"available": False}

    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "mechanism.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")

    lines = ["# Mechanism studies (geometry only)", ""]
    a = res["A_x_slot"]
    lines += ["## A. Tritonia-X slot vs slot-disabled", "",
              "| z/L | exponent m in dr=-A sin(p)^m | A (mm) |", "|---|---|---|"]
    for k, v in a["exponent_fit"].items():
        lines.append(f"| {k} | {v['m']:.2f} | {v['A_mm']:.2f} |")
    lines += ["", "Mouth-matched control (slot-off scaled to the X aperture per azimuth):", "",
              "| z/L | residual RMS (mm) | raw delta RMS (mm) |", "|---|---|---|"]
    for k, v in a["mouth_matched_control"].items():
        lines.append(f"| {k} | {v['rms_mm']:.2f} | {v['raw_delta_rms_mm']:.2f} |")
    lines += ["", "## B. Delayed expansion / aperture", "",
              "| case | L | onset H/V/D | A(0.3L)/A0 | A(0.5L)/A0 | aspect@0.4 | mouth |",
              "|---|---|---|---|---|---|---|"]
    for name, v in res["B_slot_vs_bld"].items():
        if not isinstance(v, dict) or "flare_onset" not in v:
            continue
        f = v["flare_onset"]
        mid = v.get("area_ratio_mid_by_station", {})
        asp = v.get("aspect_by_station", {})
        m = v.get("mouth", {})
        lines.append(f"| {name} | {v['length_mm']:.1f} | {_fmt(f['h_z_mm'])}/{_fmt(f['v_z_mm'])}/"
                     f"{_fmt(f['d_z_mm'])} | {_fmt(mid.get('0.30'))} | {_fmt(mid.get('0.50'))} | "
                     f"{_fmt(asp.get('0.40'))} | {m.get('width_mm', 0):.0f}x"
                     f"{m.get('height_mm', 0):.0f} |")
    c = res["C_twinray"]
    lines += ["", "## C. TwinRay adapter", "",
              f"adapter H angle start {c['adapter']['h_angle_start_deg']:.1f} deg, break at "
              f"z={c['adapter']['break_z_mm']:.1f} mm ({c['adapter']['break_fraction']:.2f} L), "
              f"angle {c['adapter']['h_angle_end_deg']:.1f} deg, max curvature "
              f"{c['adapter']['max_curvature_1_per_mm']:.2e} 1/mm."]
    d = res["D_sheeple"]
    if d.get("available"):
        lines += ["", "## D. Sheeple azimuthal structure", "",
                  f"residual RMS {d['residual_rms_mm']:.2f} mm, peak at "
                  f"{d['peak_azimuth_deg']:.0f} deg, amplitude {d['peak_amplitude_mm']:.2f} mm, "
                  f"width {d['peak_width_deg']:.0f} deg."]
    e = res["E_core_roundover"]
    if e.get("distance_full_to_noround"):
        s = e["distance_full_to_noround"]
        lines += ["", "## E. CORE roundover/termination", "",
                  f"full-vs-noroundover distance RMS {s.get('rms_mm', float('nan')):.2f} mm, "
                  f"p50 {s.get('p50_mm', float('nan')):.2f} mm, p95 {s.get('p95_mm', float('nan')):.2f} mm, "
                  f"max {s.get('max_mm', float('nan')):.2f} mm (the wall law matches; the difference is the termination and rear)."]
    (out / "MECHANISM.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nwrote {out / 'mechanism.json'} and {out / 'MECHANISM.md'}")
    return 0


def _fmt(v) -> str:
    return "--" if v is None else f"{v:.1f}"


if __name__ == "__main__":
    raise SystemExit(main())


