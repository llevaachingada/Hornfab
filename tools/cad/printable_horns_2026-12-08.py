"""One-off evidence runner: printable favourites, 2026-12-08 (build lane A).

Writes every export, its measurements and a summary JSON to
``docs/evidence/printable_horns_2026-12-08/``.  This is an evidence driver, not a library:
the reusable code is ``hornlab_search/mesh/export_solid.py``.

Run (thread caps required by the lane plan)::

    PYTHONPATH=C:/Users/hunte/Hrns/hornfab-build-lane \
    C:/Users/hunte/Hrns/hornlab-search/.venv/Scripts/python.exe \
    tools/cad/printable_horns_2026-12-08.py
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "docs" / "evidence" / "printable_horns_2026-12-08"
MAIN_RUNS = Path("C:/Users/hunte/Hrns/hornlab-search/runs")

#: (id, hash, run directory, short title)
FAVOURITES = [
    ("FAV-001", "4140768780f0", "20261120T084006Z-screen-fc4e18", "Crowe-X on OS-SE CD"),
    ("FAV-002", "7d60f705c030", "20261120T225416Z-screen-bdadec", "favL 2in home"),
    ("FAV-003", "c6f0d22ff2b0", "20261120T205235Z-screen-f96805", "crowe c500 xo900"),
    ("FAV-004", "d5667867185e", "20261121T003823Z-screen-75c147", "favL 2in c500"),
    ("FAV-005", "bd66cfff0b40", "20261121T011049Z-screen-0bc5aa", "favP1 split 2in"),
    ("FAV-006", "aa8c16949362", "20261125T185314Z-screen-5194ae", "rolled_v3_s2"),
    ("FAV-008", "6a04b927cdaa", "20261126T134417Z-screen-73885f", "sculpted_beak_r4"),
    ("FAV-009", "ade407ab4ebf", "20261126T023830Z-screen-8991b8", "iwar_beak_pm5"),
    ("FAV-010", "29362ea758c4", "20261126T115134Z-screen-2f0c92", "sculpted_sweep_r3"),
    ("FAV-011", "359540d37d77", "20261201T014950Z-screen-a09307", "rd2c_B_y01"),
    ("HOME500", "521ba24f0c73", "20261203T051114Z-screen-b0be29", "fav008 compact 500"),
]

FORMULA = ("FAV-007", "ce14b43d58c8", "20261122T161653Z-screen-c963ef",
           "x_s2b_fold_open_b",
           REPO / "examples" / "typologies" / "round2_2026-11-22" / "x_s2b_fold_open_b.yaml")


def _load_design(run: Path, hash_: str):
    import json as _json

    from hornlab_search.config import load_config
    from hornlab_search.types import Design

    design = _json.loads((run / "designs" / hash_ / "design.json").read_text(encoding="utf-8"))
    cfg = load_config(run / "config.yaml")
    return Design(design["family"], design["params"]), cfg, design


def _grid_row(favourite) -> dict:
    from hornlab_search.mesh.export_solid import export_grid_design

    favourite_id, hash_, run_name, title = favourite
    run = MAIN_RUNS / run_name
    started = time.time()
    try:
        design, cfg, raw = _load_design(run, hash_)
        mesh_path = run / "designs" / hash_ / "mesh.msh"
        report = export_grid_design(
            design, cfg, OUT, stem=f"{favourite_id}_{hash_}",
            mesh_path=mesh_path if mesh_path.is_file() else None)
        report.update({"id": favourite_id, "title": title, "run": run_name,
                       "exported": True, "seconds": round(time.time() - started, 1)})
        return report
    except Exception as exc:  # noqa: BLE001 - report per favourite, keep going
        return {"id": favourite_id, "title": title, "run": run_name, "exported": False,
                "reason": f"{type(exc).__name__}: {str(exc).splitlines()[0]}",
                "seconds": round(time.time() - started, 1)}


def _formula_row() -> dict:
    """The existing formula export (FAV-007): leave the path alone, add measures and sections."""
    from build123d import export_stl, import_step, split
    from build123d.build_enums import Keep

    from hornlab_search.config import load_config, mesh_spec
    from hornlab_search.mesh.build import export_step
    from hornlab_search.mesh.export_solid import (
        deviation_to_solid, plan_section_planes, self_intersects)

    favourite_id, hash_, run_name, title, config_path = FORMULA
    run = MAIN_RUNS / run_name
    started = time.time()
    try:
        design, cfg, raw = _load_design(run, hash_)
        out_step = OUT / f"{favourite_id}_{hash_}.step"
        path, info = export_step(design, mesh_spec("screen", cfg), cfg, out_step)
        solid = import_step(path)
        bbox = solid.bounding_box()
        report = {
            "id": favourite_id, "design_hash": hash_, "title": title, "run": run_name,
            "exported": True, "family": design.family,
            "path": "formula (mesh.build.export_step)",
            "valid": bool(solid.is_valid), "solids": len(solid.solids()),
            "watertight": bool(solid.is_valid and len(solid.solids()) == 1
                               and solid.is_manifold and solid.volume > 0.0),
            "self_intersection": self_intersects(solid),
            "volume_mm3": float(solid.volume),
            "bbox_mm": [float(bbox.min.X), float(bbox.min.Y), float(bbox.min.Z),
                        float(bbox.max.X), float(bbox.max.Y), float(bbox.max.Z)],
            "min_wall_mm": None,
            "wall_note": ("formula path: the mesher owns the shell; this lane did not "
                          "re-derive or change it, so its thickness is not re-measured"),
            "flange": None,
            "flange_note": "formula path has no driver flange (outside this lane's scope)",
            "sections": [],
            "paths": {"step": str(path)},
        }
        stl_path = OUT / f"{favourite_id}_{hash_}.stl"
        export_stl(solid, stl_path, tolerance=0.12, angular_tolerance=0.3, ascii_format=False)
        report["paths"]["stl"] = str(stl_path)

        mesh_path = run / "designs" / hash_ / "mesh.msh"
        if mesh_path.is_file():
            report["deviation"] = deviation_to_solid(mesh_path, solid)

        # Same 250 mm section plan as the GRID route.
        pieces = [solid]
        bbox = solid.bounding_box()
        plan = plan_section_planes(bbox, 250.0)
        from build123d import Plane

        for axis, entry in plan.items():
            for cut in entry["cuts"]:
                origin = (cut if axis == "x" else 0.0,
                          cut if axis == "y" else 0.0,
                          cut if axis == "z" else 0.0)
                z_dir = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
                new = []
                for piece in pieces:
                    result = split(piece, bisect_by=Plane(origin=origin, z_dir=z_dir),
                                   keep=Keep.BOTH)
                    for sub in result.solids():
                        if sub.volume > 1e-6 and sub.is_valid:
                            new.append(sub)
                pieces = new
        total = 0.0
        for index, piece in enumerate(pieces):
            name = f"{favourite_id}_{hash_}_sec{index:02d}"
            sec_step = OUT / f"{name}.step"
            sec_stl = OUT / f"{name}.stl"
            from build123d import export_step as write_step

            write_step(piece, sec_step)
            export_stl(piece, sec_stl, tolerance=0.12, angular_tolerance=0.3,
                       ascii_format=False)
            b = piece.bounding_box()
            total += float(piece.volume)
            report["sections"].append({
                "index": index,
                "bbox_mm": [float(b.min.X), float(b.min.Y), float(b.min.Z),
                            float(b.max.X), float(b.max.Y), float(b.max.Z)],
                "volume_mm3": float(piece.volume),
                "valid": bool(piece.is_valid),
                "step": str(sec_step), "stl": str(sec_stl),
            })
        report["section_volume_mm3"] = total
        report["section_volume_fraction"] = total / float(solid.volume) if solid.volume else None
        report["bed_mm"] = 250.0
        report["seconds"] = round(time.time() - started, 1)
        return report
    except Exception as exc:  # noqa: BLE001
        return {"id": favourite_id, "title": title, "run": run_name, "exported": False,
                "reason": f"{type(exc).__name__}: {str(exc).splitlines()[0]}",
                "seconds": round(time.time() - started, 1)}


def _render_sheet(stl_path: Path, out_png: Path) -> None:
    """One four-view sheet of an exported solid, read from its binary STL (evidence only)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    raw = Path(stl_path).read_bytes()
    count = int(np.frombuffer(raw[80:84], dtype="<u4")[0])
    record = np.dtype([("normal", "<f4", (3,)), ("vertices", "<f4", (3, 3)),
                       ("attr", "<u2")])
    triangles = np.frombuffer(raw[84:84 + 50 * count], dtype=record)["vertices"].astype(float)
    vertices = np.unique(triangles.reshape(-1, 3), axis=0)
    index = {tuple(v): i for i, v in enumerate(vertices)}
    faces = np.array([[index[tuple(v)] for v in tri] for tri in triangles], dtype=int)
    centre = (vertices.min(axis=0) + vertices.max(axis=0)) / 2.0
    points = vertices - centre

    views = [("isometric", 30, 45), ("front (+z)", 0, -90), ("side", 0, 0), ("top", 90, -90)]
    fig = plt.figure(figsize=(13, 11))
    for index, (label, elev, azim) in enumerate(views, 1):
        ax = fig.add_subplot(2, 2, index, projection="3d")
        ax.plot_trisurf(points[:, 0], points[:, 1], points[:, 2], triangles=faces,
                        color="#c9d4dd", edgecolor="none", shade=True,
                        linewidth=0, antialiased=True)
        ax.view_init(elev=elev, azim=azim)
        ax.set_box_aspect([1, 1, 1])
        ax.set_axis_off()
        ax.set_title(label, fontsize=10)
    fig.suptitle(f"{out_png.parent.name}: {stl_path.stem} (mm)", fontsize=12)
    fig.tight_layout()
    fig.savefig(out_png, dpi=160)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    argv = [] if argv is None else argv
    # ``--ids FAV-008,FAV-009`` resumes a subset and merges it into an existing summary.
    wanted = None
    if "--ids" in argv:
        wanted = set(argv[argv.index("--ids") + 1].split(","))
    OUT.mkdir(parents=True, exist_ok=True)
    existing: dict[str, dict] = {}
    summary_path = OUT / "summary.json"
    if wanted and summary_path.is_file():
        try:
            existing = {row["id"]: row
                        for row in json.loads(summary_path.read_text(encoding="utf-8"))["favourites"]}
        except Exception:  # noqa: BLE001 - a broken old summary is simply replaced for these ids
            existing = {}
    reports = []
    home_part = None

    def write_summary() -> None:
        merged = dict(existing)
        merged.update({row["id"]: row for row in reports})
        order = [f[0] for f in FAVOURITES] + [FORMULA[0]]
        payload = {"schema": "printable_horns_2026-12-08-v1",
                   "favourites": [merged[k] for k in order if k in merged]}
        summary_path.write_text(json.dumps(payload, indent=1), encoding="utf-8")

    for favourite in FAVOURITES:
        if wanted is not None and favourite[0] not in wanted:
            continue
        print(f"[{favourite[0]}] {favourite[1]} ...", flush=True)
        row = _grid_row(favourite)
        if row.get("exported"):
            print(f"  OK volume {row['volume_mm3'] / 1e6:.2f} L  min wall "
                  f"{row['min_wall_mm']:.2f} mm  dev "
                  f"{(row.get('deviation') or {}).get('p95_mm')} / "
                  f"{(row.get('deviation') or {}).get('max_mm')} mm  "
                  f"{len(row['sections'])} sections", flush=True)
        else:
            print(f"  FAILED {row['reason']}", flush=True)
        if favourite[0] == "HOME500" and row.get("exported"):
            home_part = Path(row["paths"]["stl"])
            _render_sheet(home_part, OUT / "sheet_521ba24f0c73.png")
        reports.append(row)
        write_summary()

    if wanted is None or FORMULA[0] in wanted:
        print(f"[{FORMULA[0]}] {FORMULA[1]} (formula path) ...", flush=True)
        formula = _formula_row()
        print(f"  {'OK' if formula.get('exported') else 'FAILED'} "
              f"{formula.get('volume_mm3', 0) / 1e6:.2f} L  "
              f"{len(formula.get('sections') or [])} sections", flush=True)
        reports.append(formula)
        write_summary()

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    exported = [r for r in summary["favourites"] if r.get("exported")]
    print(f"summary: {len(exported)} of {len(summary['favourites'])} exported -> "
          f"{OUT / 'summary.json'}")
    return 0 if len(exported) >= 9 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
