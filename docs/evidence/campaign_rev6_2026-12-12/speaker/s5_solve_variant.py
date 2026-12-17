"""S5 variant installed solve: one design on one cabinet-width variant, one fresh process.

This is the future queue entry point for the S5 cabinet-width variants.  It builds the left-right
half model through :func:`hornlab_search.system.speaker_solve.build_installed` (CPU, including the
narrow cabinet and its audit) and then performs ONE installed GPU solve over the search-grade
grid.  It never compares against a stored full solve (that was S1's parity job); it stores the
half-model field for S2/scoring.

    $env:HORNLAB_GPU_LOCK="refuse"
    .venv\\Scripts\\python.exe docs/evidence/campaign_rev6_2026-12-12/speaker/s5_solve_variant.py `
      --case system_runs\\two_way_library\\cases\\FAV-001__12in\\case.json `
      --box 12in_narrow --horn-epw 8 `
      --out system_runs\\two_way_library\\cases\\FAV-001__12in_narrow

The same command with `--case ...FAV-001__10in\\case.json --box 10in_narrow` solves the 10-inch
variant.  `--horn-epw 8` is the installed campaign policy (EPW 8 horn / EPW 6 cabinet); omit it
to use the source run's own `mesh.epw`.  `--mesh-only` builds/audits without a GPU call.

No acoustic claim is made by this script.  It writes ``mesh.msh``, ``case.json`` and
``fields.npz`` in ``--out``; scoring and any product/size decision belong elsewhere.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hornlab_search.system import speaker_solve as ss


def _utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _already_solved(out: Path) -> bool:
    fields = out / "fields.npz"
    case = out / "case.json"
    if not fields.is_file() or not case.is_file():
        return False
    try:
        return json.loads(case.read_text(encoding="utf-8")).get("status") == "solved"
    except (OSError, ValueError):
        return False


def run(args: argparse.Namespace) -> int:
    if args.box not in ss.BOXES:
        raise SystemExit(f"unknown box {args.box!r}; known {sorted(ss.BOXES)}")
    out = Path(args.out)
    if out.exists() and (out / "fields.npz").exists():
        if _already_solved(out):
            print(f"{out}: already solved; skipping")
            return 0
        raise SystemExit(f"{out} has fields.npz but is not a solved case; refusing to overwrite")
    resolved = ss.resolve_case(args.case, args.source_box)
    # The source case's cabinet belongs to the source box.  A target variant gets its own
    # cabinet through build_installed(box=...); only a same-box rebuild may reuse the recorded path.
    cabinet_path = resolved.cabinet_mesh if args.box == resolved.box else None
    out.mkdir(parents=True, exist_ok=True)
    built = ss.build_installed(resolved.design, resolved.cfg, args.box, out, half=True,
                               horn_epw=args.horn_epw, reference_mesh=resolved.stored_mesh,
                               expected_hash=resolved.design_hash, cabinet_path=cabinet_path,
                               label=resolved.label)
    print(json.dumps({
        "design_hash": resolved.design_hash,
        "run_name": resolved.run_name,
        "source_box": resolved.box,
        "target_box": args.box,
        "width_m": ss.BOXES[args.box]["width_m"],
        "horn_epw": float(args.horn_epw) if args.horn_epw is not None else float(resolved.cfg.mesh.epw),
        "points": built.info["points"],
        "triangles": built.info["triangles"],
        "unknowns": built.n_points,
        "quadrants": built.quadrants,
        "symmetry_plane": built.symmetry_plane,
        "mesh_sha256": built.info["sha256"],
        "case_dir": str(out),
    }, indent=1))
    if args.mesh_only:
        print("mesh-only: no solve started")
        return 0
    if os.environ.get("HORNLAB_GPU_LOCK") != "refuse":
        raise SystemExit("refusing to start a GPU solve without HORNLAB_GPU_LOCK=refuse")

    freqs = ss.installed_frequencies()
    started = time.perf_counter()
    response, seconds = ss.solve_installed(built.mesh_path, built.info, freqs, built.frame_origin_m,
                                           ss.DISTANCE_M, angle_count=73, balloon=2048)
    wall = time.perf_counter() - started
    tmp = out / "fields.partial.npz"
    np.savez_compressed(
        tmp, freqs_hz=response.freqs_hz, angles_deg=response.h_angles_deg,
        channel_tags=np.array(response.channel_tags),
        pressure=np.asarray(response.channel_pressure),
        balloon_dirs=response.balloon_dirs,
        balloon_pressure=np.asarray(response.channel_sphere_pressure),
        impedance=np.asarray(response.impedance_matrix),
        half=np.array(True), quadrants=np.array(built.quadrants),
        symmetry_plane=np.array(built.symmetry_plane),
    )
    tmp.replace(out / "fields.npz")
    record = built.as_record()
    record.update(status="solved", seconds=round(float(seconds), 3), distance_m=ss.DISTANCE_M,
                  dofs=int(response.n_dof), frequencies=int(len(response.freqs_hz)),
                  tag_areas_m2={str(k): float(v) for k, v in (response.tag_areas_m2 or {}).items()},
                  drive=("one surface at a time, unit axial ACCELERATION (solver basis); "
                         "multiply by -i*omega for unit velocity"),
                  solver_meta={k: response.meta.get(k) for k in
                               ("cuda_fused", "source_motion", "spl_reference",
                                "angle_convention", "balloon_layout")},
                  solved_utc=_utc_now())
    (out / "case.json").write_text(json.dumps(record, indent=1, default=str), encoding="utf-8")
    print(json.dumps({"case": args.box, "out": str(out), "seconds": round(float(seconds), 3),
                      "process_wall_seconds": round(float(wall), 3),
                      "dofs": int(response.n_dof), "frequencies": int(len(response.freqs_hz)),
                      "fields": str(out / "fields.npz")}, indent=1))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--case", required=True,
                    help="FAVORITES id, case.json / case directory, or unambiguous 12-hex hash")
    ap.add_argument("--source-box", help="box of a favourite/hash source (case.json infers it)")
    ap.add_argument("--box", required=True, help=f"target cabinet: {sorted(ss.BOXES)}")
    ap.add_argument("--out", required=True, help="case directory for mesh.msh/case.json/fields.npz")
    ap.add_argument("--horn-epw", type=float, default=None,
                    help="horn mesh EPW (default: the source config's mesh.epw)")
    ap.add_argument("--mesh-only", action="store_true", help="build and audit; do not solve")
    return run(ap.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
