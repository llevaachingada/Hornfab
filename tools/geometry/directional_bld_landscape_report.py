"""Authority report for the native-BLD landscape bank (plan T1; WP3). CPU only, emitted point grids + built meshes.

Per built step of `runs/directional_sculpt_bld_landscape_2026-11-29`: realized constriction (min r/r0, waist psi/z),
the opening orthogonal to the waist, outer W x H x D and the front (roll-on) aperture, section-area monotonicity and
min A/A0, hull ratio, the v2 deviation/authority transform against the declared control and against E6, and the neck
aspect descriptor. Everything is recomputed from `rows.npz` / `dense_forward.npz` with the same code the builders use
(`_directional_sculpt_v2.descriptors/deviation/authority`, `_directional_throat_v1.neck_descriptors`), so archived
cases and new cases are measured by one path.

    .venv\\Scripts\\python.exe tools/geometry/directional_bld_landscape_report.py runs/directional_sculpt_bld_landscape_2026-11-29 ^
        --out runs/directional_sculpt_bld_landscape_2026-11-29/report.json ^
        --md docs/evidence/directional_sculpt_bld_landscape_2026-11-29/authority_table.md

`--viewset DIR` stages the run's cases plus the E6/R4_entry references into one directory with one manifest and one
shared camera scale, for the v2 render and atlas tools (they read a single bank dir):

    scratch\\vizenv\\Scripts\\python.exe tools/geometry/directional_sculpt_v2_render.py <viewset>
    .venv\\Scripts\\python.exe tools/geometry/directional_sculpt_v2_atlas.py <viewset> --out <evidence>/atlas

`--feasibility-case ID` also scans the (a0, a) pairs the existing laws admit for that case's body (rows only, no
mesh) — the "which parameter is missing" evidence for the landscape development.
"""
from __future__ import annotations

import argparse
import copy
import json
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "geometry"))

from hornlab_search.design.generators import _directional_sculpt_v2 as K  # noqa: E402
from hornlab_search.design.generators import _directional_throat_v1 as N  # noqa: E402
from tools.geometry import directional_sculpt_v2 as P  # noqa: E402

DEFAULT_REF = ROOT / "runs" / "directional_sculpt_v3_2026-11-28_r2"
REF_CASES = ("E6_replay", "R4_entry")
NECK_Z_MM = 80.0


def load_case(run: Path, cid: str):
    """Return (case_row, rows dict) or (case_row, None) when the case was refused / has no grid."""
    row = json.loads((run / cid / "case.json").read_text(encoding="utf-8"))
    if not (run / cid / "rows.npz").exists():
        return row, None
    with np.load(run / cid / "rows.npz") as data:
        rows = {k: data[k] for k in ("inner", "outer", "z", "R", "psis", "area")}
    return row, rows


def dense_forward(run: Path, cid: str):
    """[(z, r)] per row from dense_forward.npz, NaN padding dropped."""
    with np.load(run / cid / "dense_forward.npz") as data:
        z, r = data["z_mm"], data["r_mm"]
    out = []
    for i in range(z.shape[0]):
        ok = np.isfinite(z[i])
        out.append((z[i][ok], r[i][ok]))
    return out


def orthogonal_opening(rows, z_mm: float, waist_psi_deg: float):
    """Inside radius of the section orthogonal to the waist azimuth at the waist station (psi + 90 deg)."""
    psis = rows["psis"]
    orth = 90.0 if abs(waist_psi_deg) < 1e-6 else 0.0
    j = int(np.argmin(np.abs(np.degrees(psis) - orth)))
    zc, rc = rows["z"], rows["R"][j]
    ok = np.isfinite(rc)
    return {"psi_deg": orth, "r_mm": float(np.interp(z_mm, zc[ok], rc[ok]))}


def case_metrics(run: Path, cid: str, row, rows) -> dict:
    spec = row.get("resolved_spec") or {}
    r0 = float(spec.get("r0", 18.0))
    desc, _arrays = P.descriptors(rows["inner"], rows["outer"], rows["psis"], r0)
    fwd = dense_forward(run, cid)
    neck = N.neck_descriptors(fwd, r0, z_max=NECK_Z_MM)
    orth = orthogonal_opening(rows, float(desc["waist_z_mm"]), float(desc["waist_psi_deg"]))
    join = row.get("core_join_station")
    join_z = None if join is None else [float(rows["inner"][:, join, 2].min()), float(rows["inner"][:, join, 2].max())]
    roll_on = None
    if join is not None:
        roll_on = {"W_mm": 2.0 * float(np.max(np.abs(rows["inner"][:, join, 0]))),
                   "H_mm": 2.0 * float(np.max(np.abs(rows["inner"][:, join, 1])))}
    return {
        "id": cid,
        "status": row.get("status"),
        "control": row.get("control"),
        "purpose": row.get("purpose"),
        "mesh_sha256": row.get("mesh_sha256"),
        "n_triangles": row.get("n_triangles"),
        "throat_res_scale": row.get("throat_res_scale"),
        "throat_res_refused": row.get("throat_res_refused") or [],
        "realized_R_law": spec.get("laws", {}).get("R"),
        "realized_a_law": spec.get("laws", {}).get("a"),
        "r0_mm": r0,
        "min_r_over_r0": desc["min_r_over_r0"],
        "waist_psi_deg": desc["waist_psi_deg"],
        "waist_z_mm": desc["waist_z_mm"],
        "waist_z_over_d": desc["waist_z_over_d"],
        "min_opposing_chord_mm": desc["min_opposing_chord_mm"],
        "orthogonal_opening_at_waist": {"psi_deg": orth["psi_deg"], "diameter_mm": 2.0 * orth["r_mm"]},
        "waist_aspect_r_orth_over_r_waist": orth["r_mm"] / (0.5 * desc["min_opposing_chord_mm"]),
        "outer_W_mm": desc["outer_W_mm"],
        "outer_H_mm": desc["outer_H_mm"],
        "outer_D_mm": desc["outer_D_mm"],
        "roll_on_aperture": roll_on,
        "front_aperture_W_mm": desc["front_aperture_W_mm"],
        "front_aperture_H_mm": desc["front_aperture_H_mm"],
        "core_join_z_mm_range": join_z,
        "rim_z_spread_mm": desc["roll_on_z_spread_mm"],
        "rim_z_mm_minmax": desc["rim_z_mm_minmax"],
        "forward_core_min_z_mm": desc["forward_core_min_z_mm"],
        "area_monotone": desc["area_monotone"],
        "area_min_over_source": desc["area_min_over_source"],
        "area_min_z_mm": desc["area_min_z_mm"],
        "hull_ratio_min": desc["hull_ratio_min"],
        "source_disk_occlusion": desc["source_disk_occlusion"],
        "recross_z_mm": desc["recross_z_mm"],
        "entry_angle_deg_range": desc["entry_angle_deg_range"],
        "shell_offset_mm_minmax": desc["shell_offset_mm_minmax"],
        "min_self_approach_mm": row.get("min_self_approach_grid_proxy_mm"),
        "neck": neck,
    }


def deviation_block(rows, ctrl_rows, thr: float) -> dict:
    A = {k: rows[k] for k in ("z", "R", "psis")}
    C = {k: ctrl_rows[k] for k in ("z", "R", "psis")}
    z, delta, _ = P.deviation(A, C)
    aut = P.authority(z, delta, float(z[-1]), thr)
    i, j = np.unravel_index(np.nanargmax(np.abs(delta)), delta.shape)
    return {
        "common_domain_z_mm": [float(z[0]), float(z[-1])],
        "max_abs_delta_mm": aut["max_abs_delta_mm"],
        "max_abs_delta_at": {"z_mm": float(z[j]), "psi_deg": float(np.degrees(rows["psis"][i]))},
        "threshold_mm": aut["threshold_mm"],
        "contiguous_in_0.4_0.8L_mm": aut["contiguous_in_0.4-0.8L_mm"],
        "contiguous_fraction_of_L": aut["contiguous_fraction_of_L"],
        "last_z_mm": aut["last_z_mm"],
        "last_z_over_L": aut["last_z_over_L"],
        "max_abs_delta_in_0.4_0.8L_mm": aut["max_abs_delta_in_0.4-0.8L_mm"],
    }


def resolve_control(cid, cases, hops=4):
    """Walk the declared control chain to the nearest case that actually has a grid. Returns (id, note)."""
    chain = []
    cur = cases[cid][0].get("control")
    while cur is not None and hops > 0:
        if cur in cases and cases[cur][1] is not None:
            return cur, ("direct" if not chain else f"via refused {', '.join(chain)}")
        if cur in cases:
            chain.append(cur)
            cur = cases[cur][0].get("control")
        else:
            return None, f"control {cur} not in this run"
        hops -= 1
    return None, "no built control in the chain"


def fmt(v, nd=1):
    if v is None:
        return "-"
    if isinstance(v, bool):
        return "yes" if v else "NO"
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    return f"{float(v):.{nd}f}"


def constriction_table(order, metrics) -> str:
    head = ("| case | status | min r/r0 | waist psi (deg) | waist z (mm) | waist z / d | waist chord (mm) "
            "| orth. opening at waist (mm) | orth / waist | mouth z spread (mm) | roll-on station z range (mm) |")
    lines = [head, "|" + "---|" * head.count("|")]
    for cid in order:
        m = metrics.get(cid)
        if m is None:
            continue
        jz = m["core_join_z_mm_range"]
        lines.append(
            f"| {cid} | {m['status']} | {fmt(m['min_r_over_r0'], 3)} | {fmt(m['waist_psi_deg'], 1)} | "
            f"{fmt(m['waist_z_mm'], 1)} | {fmt(m['waist_z_over_d'], 2)} | {fmt(m['min_opposing_chord_mm'], 1)} | "
            f"{fmt(m['orthogonal_opening_at_waist']['diameter_mm'], 1)} | "
            f"{fmt(m['waist_aspect_r_orth_over_r_waist'], 2)} | {fmt(m['rim_z_spread_mm'])} | "
            f"{'-' if jz is None else f'{fmt(jz[0])} .. {fmt(jz[1])}'} |")
    return "\n".join(lines)


def envelope_table(order, metrics) -> str:
    head = ("| case | outer W x H x D (mm) | roll-on aperture W x H (mm) | widest aperture W x H (mm) | area monotone "
            "| min A/A0 | min A at z (mm) | hull | neck aspect max (@ z mm) | aspect @ 20/40/60 mm | r_H min/r0 |")
    lines = [head, "|" + "---|" * head.count("|")]
    for cid in order:
        m = metrics.get(cid)
        if m is None:
            continue
        n = m["neck"]
        ra = m["roll_on_aperture"]
        roll_on = "-" if ra is None else f"{fmt(ra['W_mm'])} x {fmt(ra['H_mm'])}"
        lines.append(
            f"| {cid} | {fmt(m['outer_W_mm'])} x {fmt(m['outer_H_mm'])} x {fmt(m['outer_D_mm'])} | "
            f"{roll_on} | "
            f"{fmt(m['front_aperture_W_mm'])} x {fmt(m['front_aperture_H_mm'])} | "
            f"{fmt(m['area_monotone'])} | {fmt(m['area_min_over_source'], 3)} | {fmt(m['area_min_z_mm'], 1)} | "
            f"{fmt(m['hull_ratio_min'], 3)} | {fmt(n['aspect_max'], 3)} ({fmt(n['aspect_max_z_mm'], 1)}) | "
            f"{'/'.join(fmt(v, 2) for v in n['aspect_at_20_40_60_mm'])} | {fmt(n['r_h_min_over_r0'], 3)} |")
    return "\n".join(lines)


def deviation_table(order, metrics, dev) -> str:
    head = ("| case | vs | common domain (mm) | max abs delta (mm) | at z / psi | contiguous >= thr in 0.4-0.8 L (mm) | "
            "fraction of L | last z/L | max |delta| in 0.4-0.8 L (mm) |")
    lines = [head, "|" + "---|" * head.count("|")]
    for cid in order:
        if cid not in dev:
            continue
        for ref, blk in dev[cid].items():
            lines.append(
                f"| {cid} | {ref} | {fmt(blk['common_domain_z_mm'][1])} | {fmt(blk['max_abs_delta_mm'], 2)} | "
                f"{fmt(blk['max_abs_delta_at']['z_mm'], 1)} / {fmt(blk['max_abs_delta_at']['psi_deg'], 1)} | "
                f"{fmt(blk['contiguous_in_0.4_0.8L_mm'])} | {fmt(blk['contiguous_fraction_of_L'], 2)} | "
                f"{fmt(blk['last_z_over_L'], 2)} | {fmt(blk['max_abs_delta_in_0.4_0.8L_mm'], 2)} |")
    return "\n".join(lines)


def feasibility_scan(run: Path, cid: str = "L4b") -> dict:
    """Which (a0, a) pairs the existing laws admit: rows only (n_phi 7), no mesh, the case's own spec."""
    row = json.loads((run / cid / "case.json").read_text(encoding="utf-8"))
    spec = dict(row["resolved_spec"], n_phi=7)
    bld_a0 = {"value": 8.0, "pinch": {"amp": 35.0, "pow": 4.0, "axis": "h"}}

    def probe(a_law, a0_law):
        s = dict(copy.deepcopy(spec), laws=dict(copy.deepcopy(spec["laws"]), a=a_law, a0=a0_law))
        try:
            _rows, _psis, info, _n = K.build_rows(s, float(spec["r0"]))
        except Exception as exc:                                   # noqa: BLE001 - refusals are the result
            return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        m = min(float(np.min(i["dense_forward"][1])) for i in info)
        return {"ok": True, "min_r_over_r0": m / float(spec["r0"])}

    out = {"case": cid, "n_phi": 7, "grid": {}}
    for a in (30.0, 32.0, 34.0, 35.0, 39.5, 45.0):
        out["grid"][f"constant a={a:g}"] = probe(a, bld_a0)
    rx = [30.0, 28.5, 26.0, 22.0, 20.0]
    for amp in (35.0, 30.0, 28.0, 27.0, 26.0, 25.0):
        out["grid"][f"RX anchors, pinch amp={amp:g}"] = probe({"anchors": rx},
                                                             {"value": 8.0, "pinch": {"amp": amp, "pow": 4.0, "axis": "h"}})
    lo, hi = 20.0, 39.5
    for _ in range(24):
        mid = 0.5 * (lo + hi)
        if probe(mid, bld_a0)["ok"]:
            hi = mid
        else:
            lo = mid
    out["constant_a_floor_deg"] = hi
    return out


def feasibility_table(scan: dict) -> str:
    lines = [f"| {scan['case']} body variant (rows only, n_phi {scan['n_phi']}) | min r/r0 | result |",
             "|---|---|---|"]
    for k, v in scan["grid"].items():
        lines.append(f"| {k} | {fmt(v.get('min_r_over_r0'), 3)} | {'built' if v['ok'] else v['error']} |")
    lines.append(f"| **constant a floor with the BLD a0 law** | | **a_H >= {scan['constant_a_floor_deg']:.2f} deg** |")
    return "\n".join(lines)


def build_viewset(run: Path, ref: Path, out: Path, metrics: dict, cases: dict) -> None:
    """One directory, one manifest, one camera scale for the v2 render + atlas tools."""
    out.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for src, cid in [(run, c) for c in cases] + [(ref, c) for c in REF_CASES]:
        row, rows = cases[cid] if src is run else load_case(ref, cid)
        if rows is None or not (src / cid / "mesh" / "mesh.msh").exists():
            print(f"viewset: skip {cid} ({row.get('status')})", flush=True)
            continue
        (out / cid / "mesh").mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / cid / "mesh" / "mesh.msh", out / cid / "mesh" / "mesh.msh")
        shutil.copy2(src / cid / "rows.npz", out / cid / "rows.npz")
        desc = (row.get("descriptors") or {})
        if cid in metrics:
            desc = dict(desc, **{k: metrics[cid][k] for k in ("min_r_over_r0", "outer_W_mm", "outer_H_mm", "outer_D_mm")})
        manifest[cid] = {"id": cid, "status": row.get("status"), "group": "bld_landscape", "control": row.get("control"),
                         "purpose": row.get("purpose"), "descriptors": desc, "n_triangles": row.get("n_triangles")}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(f"viewset: {out} ({len(manifest)} cases, group bld_landscape -> one camera scale)", flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run", type=Path)
    ap.add_argument("--ref-dir", type=Path, default=DEFAULT_REF, help="archived run holding E6_replay and R4_entry")
    ap.add_argument("--out", type=Path, help="write the JSON report here")
    ap.add_argument("--md", type=Path, help="write the markdown tables here")
    ap.add_argument("--viewset", type=Path, help="stage cases + E6/R4_entry references into one render dir")
    ap.add_argument("--feasibility-case", help="also scan the (a0, a) pairs the laws admit for this case's body "
                    "(rows only, no mesh; default off)")
    ap.add_argument("--surface-err-mm", type=float, default=0.25,
                    help="measured emitted-surface error; the authority threshold is max(1 mm, 3x this)")
    a = ap.parse_args(argv)

    man = json.loads((a.run / "manifest.json").read_text(encoding="utf-8"))
    order = list(man)
    cases = {cid: load_case(a.run, cid) for cid in order}
    for cid in REF_CASES:
        if cid not in cases:
            cases[cid] = load_case(a.ref_dir, cid)

    thr = max(1.0, 3.0 * float(a.surface_err_mm))
    metrics, refusals, dev = {}, [], {}
    for cid in list(order) + list(REF_CASES):
        row, rows = cases[cid]
        if rows is None:
            refusals.append({"id": cid, "status": row.get("status"), "error": row.get("error")})
            continue
        metrics[cid] = case_metrics(a.run if cid in man else a.ref_dir, cid, row, rows)
    for cid in list(metrics):
        if cid not in man:
            continue
        dev[cid] = {}
        ctl, note = resolve_control(cid, cases)
        if ctl is not None:
            key = f"{ctl}" + (f" ({note})" if note != "direct" else "")
            dev[cid][key] = deviation_block(cases[cid][1], cases[ctl][1], thr)
        e6 = cases.get("E6_replay")
        if e6 is not None and e6[1] is not None and cid != "E6_replay":
            dev[cid]["E6_replay"] = deviation_block(cases[cid][1], e6[1], thr)

    report = {"run": str(a.run), "references": str(a.ref_dir), "authority_threshold_mm": thr,
              "reference_cases": list(REF_CASES), "cases": metrics, "refusals": refusals,
              "deviation_vs_control_and_E6": dev}
    scan = feasibility_scan(a.run, a.feasibility_case) if a.feasibility_case else None
    if scan is not None:
        report["feasibility"] = scan
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(report, indent=1, default=float) + "\n", encoding="utf-8")

    built = [c for c in list(order) + list(REF_CASES) if c in metrics]
    md = ["## Constriction and termination (recomputed from emitted grids)", "", constriction_table(built, metrics), "",
          "## Envelope, area and neck", "", envelope_table(built, metrics), "",
          f"## Deviation / authority (threshold {thr:g} mm)", "", deviation_table(built, metrics, dev),
          ""]
    if scan is not None:
        md += ["## Feasibility of the (a0, a) pair (rows only, no mesh)", "", feasibility_table(scan), ""]
    md += ["## Refusals", ""]
    md += [f"- `{r['id']}`: {r['status']} — {r.get('error') or 'no grid emitted'}" for r in refusals]
    text = "\n".join(md) + "\n"
    print(text)
    if a.md:
        a.md.parent.mkdir(parents=True, exist_ok=True)
        a.md.write_text(text, encoding="utf-8")
    if a.viewset:
        build_viewset(a.run, a.ref_dir, a.viewset, metrics, {c: cases[c] for c in order})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
