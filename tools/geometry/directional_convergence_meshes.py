"""Mesh-refinement ladder for saved directional-sculpt cases (CPU; no solve).

Re-meshes the SAVED point grids (rows.npz: inner/outer) of a case with the same mesher route as the screen
(verify mode, f_max 8 kHz, throat res scale 0.5) at higher EPW. Step 0 rebuilds the screen EPW 6 mesh and
requires its SHA256 to equal the pinned screen mesh, which proves the route is identical before refining.

    .venv\\Scripts\\python.exe -B -m tools.geometry.directional_convergence_meshes --out runs/directional_sculpt_convergence_2026-11-28
"""
import argparse
import json
from pathlib import Path

import numpy as np
import yaml

from tools.geometry import directional_sculpt_v3 as preview

ROOT = Path(__file__).resolve().parents[2]
BANK = ROOT / "examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml"
CASES = {
    "E6_replay": ROOT / "runs/directional_sculpt_v3_2026-11-28_r2/E6_replay",
    "V_channel_H_round": ROOT / "runs/directional_sculpt_photo_throat_2026-11-28/V_channel_H_round",
}
LADDER = (9.0, 12.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--epw", type=float, nargs="+", default=list(LADDER))
    ap.add_argument("--throat-scale", type=float, default=0.5)
    ap.add_argument("--case", action="append", metavar="ID=DIR",
                    help="case id and its saved screen-bank dir (repeatable); default: E6_replay + V_channel_H_round")
    a = ap.parse_args()
    cases = dict(CASES)
    if a.case:
        cases = {}
        for item in a.case:
            cid, _, d = item.partition("=")
            cases[cid] = (ROOT / d) if not Path(d).is_absolute() else Path(d)
    bank = yaml.safe_load(BANK.read_text(encoding="utf-8"))
    case = next(c for c in bank["cases"] if c["id"] == "E6_replay")
    cfg = preview.prior.load_config(preview.prior.ROOT / bank["mesh_config"])
    geo = preview.build(case)[0]
    a.out.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for cid, src in cases.items():
        rec_src = json.loads((src / "case.json").read_text(encoding="utf-8"))
        with np.load(src / "rows.npz") as d:
            inner, outer = d["inner"], d["outer"]
        g = {"inner_points": inner, "outer_points": outer, "wall_thickness_mm": float(case["spec"]["wall_thickness_mm"]),
             "meta": dict(geo["meta"], rows_type=rec_src.get("schema", geo["meta"].get("rows_type")))}
        for epw in [6.0] + list(a.epw):
            ts = 0.5 if epw == 6.0 else a.throat_scale
            name = f"{cid}__epw{int(epw)}" + ("" if ts == 0.5 else f"_ts{ts:g}")
            d = a.out / name
            if (d / "case.json").exists():
                manifest[name] = json.loads((d / "case.json").read_text())
                continue
            try:
                mesh, ms = preview.prior.mesh_geo(g, cfg, d / "mesh", "verify", epw, ts, 8000)
            except Exception as exc:            # noqa: BLE001  the pinned mesher's guards are kept, not bypassed
                rec = dict(id=name, parent_case=cid, mesh_epw=epw, status="refused", error=f"{type(exc).__name__}: {exc}")
                d.mkdir(parents=True, exist_ok=True)
                (d / "case.json").write_text(json.dumps(rec, indent=2) + "\n")
                manifest[name] = rec
                print(f"{name}: REFUSED {exc}", flush=True)
                continue
            sha = preview.digest(d / "mesh" / "mesh.msh")
            rec = dict(id=name, parent_case=cid, parent_dir=str(src), parent_mesh_sha256=rec_src["mesh_sha256"],
                       parent_rows_sha256=preview.digest(src / "rows.npz"), mesh_f_max_hz=8000.0, mesh_epw=epw,
                       throat_res_scale=ts, mode="verify", mesh_sha256=sha, n_triangles=mesh.n_triangles,
                       achieved_res_mm=mesh.res_mm, tool_sha256=preview.digest(__file__),
                       identical_to_screen_mesh=(sha == rec_src["mesh_sha256"]) if epw == 6.0 else None)
            if epw == 6.0 and sha != rec_src["mesh_sha256"]:
                rec["status"] = "route_mismatch"
                (d / "case.json").write_text(json.dumps(rec, indent=2) + "\n")
                raise SystemExit(f"{cid}: EPW 6 rebuild {sha[:16]} != screen mesh {rec_src['mesh_sha256'][:16]}")
            rec["status"] = "meshed"
            (d / "case.json").write_text(json.dumps(rec, indent=2) + "\n")
            manifest[name] = rec
            print(f"{name}: {mesh.n_triangles} tri, res {mesh.res_mm}, sha {sha[:16]}", flush=True)
    man = a.out / "manifest.json"
    old = json.loads(man.read_text()) if man.exists() else {}
    man.write_text(json.dumps({**old, **manifest}, indent=2) + "\n")


if __name__ == "__main__":
    main()
