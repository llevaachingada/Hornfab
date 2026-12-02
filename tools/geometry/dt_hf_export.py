r"""Export a STRATIFIED sample of generated-family directional designs to lane case dirs for gate-2 HF checks (CPU).

Why: production CMA/Sobol rows are 8 kHz-topped v11 J. The lane's validated HF evidence is gate 2 (EPW10 ts0.75 ladder
rung + 4-12 kHz sweep, `directional_wave_gate sweep`), which consumes saved point grids (rows.npz) in case dirs. V4/V5
designs are not overlay-term variants, so `directional_cma_to_wave` cannot export them; this tool does, by resolving
each saved recipe through its own family resolver (exact geometry) and building the lane EPW6 screen mesh with the
lane's own route (`directional_sculpt_v2.mesh_geo`, lane mesh config) so the convergence tool's route check holds.

Selection (never winners-only): unique ok rows of the given families/sources from the campaign ledger, split into J
quantile bins; within each bin, farthest-point sampling on standardized REALIZED descriptors (H-min radius/station,
V/H aspect, diagonal radius at the waist, section radius at 30 deg). The overall best row is always included.
HF outcomes are separate labels; nothing here is an 8 kHz training row.

    .venv\Scripts\python.exe -B -m tools.geometry.dt_hf_export --ledger docs/evidence/directional_campaign_2026-11-30/ledger.jsonl \
        --families directional_throat_v4 --n 15 --out runs/dt_hf_bank_2026-11-30
Then: directional_convergence_meshes --out <out>_ladder --epw 10 --throat-scale 0.75 --case ID=<out>/ID ... ;
      directional_wave_queue ladder-sweep --bank <out>_ladder --night <name>; directional_wave_gate sweep.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
FEATURES = ("h_min_mm", "h_min_z_mm", "aspect_v_over_h_at_waist", "diag_at_h_waist_mm", "r_w_30deg")


def _digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def select(rows, n, bins, seed):
    rows = sorted(rows, key=lambda r: r["J"])
    best = rows[0]
    F = np.array([[r[f] for f in FEATURES] for r in rows], dtype=float)
    F = (F - F.mean(0)) / np.where(F.std(0) > 0, F.std(0), 1.0)
    edges = np.quantile([r["J"] for r in rows], np.linspace(0, 1, bins + 1))
    picked = {0}
    per = max(1, n // bins)
    for b in range(bins):
        idx = [i for i, r in enumerate(rows) if edges[b] <= r["J"] <= edges[b + 1] and i not in picked]
        rng = np.random.default_rng(seed + b)
        if not idx:
            continue
        chosen = [idx[int(rng.integers(len(idx)))]]
        while len(chosen) < per and len(chosen) < len(idx):
            pool = [i for i in idx if i not in chosen]
            dmin = [min(np.linalg.norm(F[i] - F[j]) for j in chosen + list(picked)) for i in pool]
            chosen.append(pool[int(np.argmax(dmin))])
        picked.update(chosen)
    return [rows[i] for i in sorted(picked, key=lambda i: rows[i]["J"])], best


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", type=Path, required=True)
    ap.add_argument("--families", nargs="+", required=True)
    ap.add_argument("--sources", nargs="+", default=["cma", "sobol"])
    ap.add_argument("--n", type=int, default=15)
    ap.add_argument("--bins", type=int, default=5)
    ap.add_argument("--seed", type=int, default=20261130)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    from tools.geometry import directional_sculpt_v3 as preview
    from tools.analysis.dt_campaign_ledger import _family_module

    rows = [json.loads(l) for l in a.ledger.read_text().splitlines() if l.strip()]
    uniq = {}
    for r in rows:
        if (r["family"] in a.families and r["source"] in a.sources and r["ok"] and r.get("J") is not None
                and all(r.get(f) is not None for f in FEATURES)):
            uniq.setdefault(r["design_hash"], r)
    sel, best = select(list(uniq.values()), a.n, a.bins, a.seed)
    bank = yaml.safe_load((ROOT / "examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml").read_text())
    e6 = next(c for c in bank["cases"] if c["id"] == "E6_replay")
    cfg = preview.prior.load_config(preview.prior.ROOT / bank["mesh_config"])
    geo_meta = preview.build(e6)[0]["meta"]
    a.out.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for r in sel:
        cid = f"hf_{r['family'].replace('directional_throat_', '')}_{r['design_hash']}"
        d = a.out / cid
        if (d / "case.json").exists():
            manifest[cid] = json.loads((d / "case.json").read_text())
            continue
        ev = next(json.loads(l) for l in (ROOT / r["run"] / "search.ndjson").read_text().splitlines()
                  if l.strip() and json.loads(l).get("design_hash") == r["design_hash"])
        cfg_run = yaml.safe_load((ROOT / r["run"] / "config.yaml").read_text())
        g = _family_module(r["family"]).resolve_grid(ev["params"]["grid"], cfg_run.get("brief"))
        inner, outer = np.asarray(g["inner_points"]), np.asarray(g["outer_points"])
        d.mkdir(parents=True, exist_ok=True)
        np.savez(d / "rows.npz", inner=inner, outer=outer)
        geo = {"inner_points": inner, "outer_points": outer, "wall_thickness_mm": float(g["meta"].get("wall_thickness_mm", 3.0)),
               "meta": dict(geo_meta, rows_type=g["meta"].get("schema"))}
        rec = dict(id=cid, purpose="stratified HF verification (gate 2) of a production row", status="meshed",
                   schema=g["meta"].get("schema"), family=r["family"], source_run=r["run"], source_n=r["n"],
                   design_hash=r["design_hash"], screen_J_production=r["J"], is_overall_best=(r is best),
                   realized={f: r[f] for f in FEATURES}, knobs=r.get("knobs"),
                   rows_sha256=_digest(d / "rows.npz"), tool_sha256=_digest(__file__))
        try:
            mesh, ms = preview.prior.mesh_geo(geo, cfg, d / "mesh", "verify", 6.0, 0.5, 8000)
            rec.update(mesh_sha256=preview.digest(d / "mesh" / "mesh.msh"), mesh_epw=6.0, throat_res_scale=0.5,
                       mesh_f_max_hz=8000.0, n_triangles=mesh.n_triangles)
        except Exception as exc:  # noqa: BLE001 - pinned mesher guards kept; refusal recorded
            rec.update(status="refused", error=f"{type(exc).__name__}: {exc}")
        (d / "case.json").write_text(json.dumps(rec, indent=2) + "\n")
        manifest[cid] = rec
        print(f"{cid}: J {r['J']:.4f} {rec['status']} h_min {r['h_min_mm']:.2f}@{r['h_min_z_mm']:.1f} aspect {r['aspect_v_over_h_at_waist']:.2f}", flush=True)
    (a.out / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
