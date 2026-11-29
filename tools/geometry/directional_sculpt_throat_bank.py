r"""Parameterized throat-combination bank on the frozen E6 directional-sculpt parent (CPU geometry + screen mesh).

Generalizes ``directional_sculpt_photo_throat.py`` (whose three cases it reproduces BIT-FOR-BIT: same rows, same mesh
SHA256; see tests/test_directional_sculpt_throat_bank.py) so new throat combinations are YAML, not code.

Every variant is E6 plus up to five independent, named deformations of the INNER forward core (source disk, return
and, unless ``diagonal`` is set, the 45 deg row stay frozen; the outer shell is recomputed at constant 3 mm):

  v_channel   outward V relief (psi > 45 deg side): C2 piecewise curve through breaks_mm [start, entry, shoulder,
              end]; nearly cylindrical slope ``slope`` between entry and shoulder, lifted ``lift_mm`` above E6 at
              the shoulder. Guard: never inward, never a reverse V flare.
  h_waist     rounded H pinch (psi < 45 deg side): C2 curve through knots_mm [start, waist, end] with radius
              ``radius_mm``, zero slope and second derivative ``curvature_per_mm`` at the waist; ``end_offset_mm``
              moves the end knot radially (legacy "long" used -2.2, which also reshapes waist..end).
  h_soften    legacy angular softening of the H-adjacent rows (only with h_waist): r -= amp*w(z)*(r - r_H)
  h_tail      legacy "long" tail: -amp_mm held from the end knot to hold_mm, recovering to 0 at end_mm.
  h_extension CLEAN downstream H extension (fixes review P1): delta -= amp_mm * bump(z; on_mm, peak_mm, end_mm),
              bump C2 with zero value/slope/curvature at on_mm and end_mm. Upstream of on_mm the variant is
              identical to the same variant without it, on every azimuth.
  diagonal    signed radial change near 45 deg: + amp_mm * g(psi) * bump(z), g = 1 - S(|psi-45|/width_deg)
              (C2, compact). amp_mm > 0 opens the diagonal, < 0 closes it. Unfreezes the 45 deg row only.

Angular split: H terms are weighted 1 - S(psi/45deg), V terms S((psi-45)/45deg) (separate smoothstep halves).

    .venv\Scripts\python.exe -B -m tools.geometry.directional_sculpt_throat_bank SPEC.yaml --out runs/<new_bank>
    .venv\Scripts\python.exe -B -m tools.geometry.directional_sculpt_throat_bank SPEC.yaml --out ... --only ID [ID ...]
    .venv\Scripts\python.exe -B -m tools.geometry.directional_sculpt_throat_bank SPEC.yaml --list   # resolved variants

Output per variant: <out>/<id>/{case.json, rows.npz, dense_forward.npz, mesh/mesh.msh}; <out>/manifest.json.
case.json carries everything the shared screen admission (solve_directional_vneck_screen.admission) checks.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy.interpolate import BPoly, CubicSpline

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hornlab_search.design.generators import grid  # noqa: E402
from hornlab_search.mesh.grid_build import source_cap_provenance  # noqa: E402
from tools.geometry import directional_sculpt_v3 as preview  # noqa: E402
from tools.geometry.directional_sculpt_vneck import save_dense  # noqa: E402

SCHEMA = "directional-sculpt-throat-bank-v1"
ROOT = Path(__file__).resolve().parents[2]
from hornlab_search.design.generators import _directional_throat_v1 as kern  # noqa: E402
from hornlab_search.design.generators._directional_throat_v1 import (  # noqa: E402,F401  (re-exported for tests)
    KINDS, LEGACY_DEFAULTS, blend, endpoint, channel, waist, difference, bump, neck_descriptors, axes_and_modifier,
    variant_sha)
MESH = {"mode": "verify", "epw": 6.0, "throat_res_scale": 0.5, "f_max_hz": 8000.0}


# ----------------------------------------------------------------------------- spec
def resolve(spec: dict) -> dict[str, dict]:
    """Variants after defaults (+ optional cartesian ``sweep`` blocks). A key set to null disables that term;
    a mapping is merged shallowly over the default mapping."""
    base = copy.deepcopy(LEGACY_DEFAULTS)
    for k, v in (spec.get("defaults") or {}).items():
        if k not in KINDS:
            raise ValueError(f"defaults: unknown term {k!r} (allowed {KINDS})")
        base[k] = None if v is None else {**(base[k] or {}), **v}
    out = {}

    def add(vid, body):
        if vid in out:
            raise ValueError(f"duplicate variant id {vid!r}")
        if not vid.replace("_", "").replace("-", "").replace(".", "").isalnum():
            raise ValueError(f"variant id {vid!r}: use letters, digits, _ - . only")
        terms = copy.deepcopy(base)
        for k, v in body.items():
            if k in ("id", "note"):
                continue
            if k not in KINDS:
                raise ValueError(f"{vid}: unknown term {k!r} (allowed {KINDS})")
            terms[k] = None if v is None else {**(base.get(k) or {}), **v}
        terms["note"] = body.get("note", "")
        out[vid] = terms

    for v in spec.get("variants") or []:
        add(v["id"], v)
    for sw in spec.get("sweeps") or []:
        # {prefix, base: {term: {...}}, grid: {"term.key": [values], ...}}
        keys = list(sw["grid"])
        for combo in itertools.product(*(sw["grid"][k] for k in keys)):
            body = copy.deepcopy(sw.get("base") or {})
            tag = []
            for k, val in zip(keys, combo):
                term, key = k.split(".", 1)
                body.setdefault(term, dict(base.get(term) or {}))
                if body[term] is None:
                    body[term] = {}
                body[term][key] = val
                tag.append(f"{key.split('_')[0]}{val:g}" if isinstance(val, (int, float)) else f"{key}{val}")
            add(f"{sw['prefix']}__" + "_".join(tag).replace("-", "m"), body)
    return out


# ----------------------------------------------------------------------------- curves
# curves, guards and descriptors: hornlab_search.design.generators._directional_throat_v1 (single source)


# ----------------------------------------------------------------------------- build
def build_variant(case_dir: Path, vid: str, terms: dict, parent, cfg, parent_sha: str, mesh: bool = True) -> dict:
    geo, baseline, base_outer, psi, info, join, spec = parent
    case_dir.mkdir(parents=True)
    r0, wall, angle = float(spec["r0"]), float(spec["wall_thickness_mm"]), float(spec["entry"]["angle_deg"])
    rec = dict(id=vid, status="refused", schema=SCHEMA, control="E6_replay", resolved_spec=spec,
               parent_rows_sha256=parent_sha, core_join_station=join, source_auto_angle_deg=angle,
               source_cap=source_cap_provenance(cfg, angle), mesh_f_max_hz=MESH["f_max_hz"], mesh_epw=MESH["epw"],
               tool_sha256=preview.digest(__file__), terms={k: terms[k] for k in KINDS}, note=terms.get("note", ""),
               variant_sha256=variant_sha(terms))
    try:
        inner, forward, h0, v0, h, v, modify = kern.apply(baseline, info, psi, join, terms)
        outer = grid.grid_outer_points(inner, wall, check=False)
        gap = grid.check_self_approach(inner, outer, wall)
        source_equal = np.array_equal(inner[:, 0], baseline[:, 0]) and np.array_equal(outer[:, 0], base_outer[:, 0])
        return_equal = (np.array_equal(inner[:, join:], baseline[:, join:])
                        and np.array_equal(outer[:, join:], base_outer[:, join:]))
        diag_equal = np.array_equal(inner[len(psi) // 2], baseline[len(psi) // 2])
        if not (source_equal and return_equal and (diag_equal or terms.get("diagonal"))):
            raise ValueError("the variant changed a frozen source, return or (without `diagonal`) 45 degree row")
        desc, arrays = preview.prior.descriptors(inner, outer, psi, r0)
        np.savez_compressed(case_dir / "rows.npz", inner=inner, outer=outer, **arrays)
        save_dense(case_dir / "dense_forward.npz", psi, forward)
        h_z = np.array([60.0, 100.0, 140.0, 168.0])
        rec.update(neck=neck_descriptors(forward, r0))
        rec.update(status="built", descriptors=desc, source_grid_equal=True, return_grids_equal=True,
                   diagonal_row_equal=bool(diag_equal), min_self_approach_grid_proxy_mm=float(gap),
                   rows_sha256=preview.digest(case_dir / "rows.npz"),
                   h_waist_radius_mm=float(forward[0][1].min()),
                   h_radial_change=dict(zip(map(str, h_z), modify(h_z, h0(h_z), 0.0).tolist())),
                   h_waist_curvature_per_mm=float(h(terms["h_waist"]["knots_mm"][1], nu=2) if h else h0(32, nu=2)),
                   v_max_relief_mm=float((v(np.linspace(*terms["v_channel"]["breaks_mm"][::3], 2001))
                                          - v0(np.linspace(*terms["v_channel"]["breaks_mm"][::3], 2001))).max())
                   if v is not None else 0.0)
        if mesh:
            m, _ = preview.prior.mesh_geo({"inner_points": inner, "outer_points": outer,
                                           "meta": dict(geo["meta"], rows_type="directional-sculpt-photo-throat-trial"),
                                           "wall_thickness_mm": wall},
                                          cfg, case_dir / "mesh", MESH["mode"], MESH["epw"], MESH["throat_res_scale"],
                                          MESH["f_max_hz"])
            sha = preview.digest(case_dir / "mesh" / "mesh.msh")
            rec.update(status="meshed", n_triangles=m.n_triangles, throat_res_scale=MESH["throat_res_scale"],
                       mesh_sha256=sha, mesh_sha16=sha[:16], achieved_res_mm=m.res_mm)
    except (RuntimeError, ValueError) as exc:
        rec.update(status="refused", error=f"{type(exc).__name__}: {exc}")
    (case_dir / "case.json").write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    print(f"{vid}: {rec['status']} | H waist r {rec.get('h_waist_radius_mm', 0):.3f} | V relief "
          f"{rec.get('v_max_relief_mm', 0):.3f} | min A/A0 {rec.get('descriptors', {}).get('area_min_over_source', 0):.3f}"
          f" | {rec.get('n_triangles', 'no')} tri | {rec.get('mesh_sha256', '')[:16]} {rec.get('error', '')}", flush=True)
    return rec


def load_parent(spec: dict):
    pb = spec.get("parent") or {}
    bank_path = ROOT / pb.get("bank", "examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml")
    ref = ROOT / pb.get("reference", "runs/directional_sculpt_v3_2026-11-28_r2/E6_replay")
    bank = yaml.safe_load(bank_path.read_text(encoding="utf-8"))
    case = next(c for c in bank["cases"] if c["id"] == pb.get("case", "E6_replay"))
    cfg = preview.prior.load_config(preview.prior.ROOT / bank["mesh_config"])
    geo, inner, outer, psi, info, join, _ = preview.build(case)
    with np.load(ref / "rows.npz") as saved:
        if not np.array_equal(inner, saved["inner"]) or not np.array_equal(outer, saved["outer"]):
            raise ValueError("E6 station grids disagree with the archived parent")
    return (geo, inner, outer, psi, info, join, case["spec"]), cfg, preview.digest(ref / "rows.npz")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--list", action="store_true", help="print resolved variants and exit (no build)")
    ap.add_argument("--no-mesh", action="store_true")
    a = ap.parse_args(argv)
    spec = yaml.safe_load(a.spec.read_text(encoding="utf-8"))
    variants = resolve(spec)
    if a.only:
        missing = set(a.only) - set(variants)
        if missing:
            raise SystemExit(f"unknown variant ids: {sorted(missing)}")
        variants = {k: variants[k] for k in a.only}
    if a.list:
        for vid, t in variants.items():
            print(vid, variant_sha(t)[:12], json.dumps({k: t[k] for k in KINDS if t[k]}))
        return 0
    if a.out is None:
        raise SystemExit("--out is required unless --list")
    parent, cfg, parent_sha = load_parent(spec)
    a.out.mkdir(parents=True, exist_ok=True)
    man_path = a.out / "manifest.json"
    manifest = json.loads(man_path.read_text()) if man_path.exists() else {}
    for vid, terms in variants.items():
        if (a.out / vid).exists():
            print(f"{vid}: exists, skipped (banks are append-only; use a new id)", flush=True)
            continue
        manifest[vid] = build_variant(a.out / vid, vid, terms, parent, cfg, parent_sha, mesh=not a.no_mesh)
        man_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return int(any(manifest[v]["status"] not in ("meshed", "built") for v in variants if v in manifest))


if __name__ == "__main__":
    raise SystemExit(main())
