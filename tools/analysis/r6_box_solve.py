"""R6 compact 10PR320 box: one matched full-model installed solve of the stored dd78 control.

Owner decision 2026-12-15: 300 x 470 x 320 mm external, 18 mm walls, driver_y 94.0 mm
(141 mm below the top, 10.5 mm frame land), 76 cm2 round-equivalent port, net 29.74 L
(the box is labelled 29.74 L, not 28 L; the true 220 x 34.5 mm slot is not modelled by
the Boundary Lab provider).  The matched control is the stored full-model
``dd78be3866b6__10in`` case; the 51-frequency reference grid g51_a7aba877, 73 angles,
2048 balloon points, 10 m, horn EPW 8 / cabinet EPW 6 (full model, not the 28-point
speaker grid and not the half model).

The source design is the stored dd78 replay run because the original control case's
``run_name`` points at a renamed/failed run; the replay design hashes to dd78be3866b6.
The build is CPU; the solve is one authorized GPU job.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SOURCE = (str(REPO / "runs/smoke_speaker_v1d/20261214T183530Z-screen-1e4445"), "dd78be3866b6")
RUNS_ROOT = str(REPO / "runs/smoke_speaker_v1d")
DEFAULT_OUT = REPO / "system_runs/campaign_home_2026-12-11_epw8/cases/dd78be3866b6__10in_28L_land10p5c"


def _one(record: dict, path: str, default=None):
    node = record
    for part in path.split("."):
        if not isinstance(node, dict):
            return default
        node = node.get(part)
    return default if node is None else node


def checks(case_dir: Path) -> dict:
    record = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    tags = _one(record, "mesh.tags", {})
    out = {
        "case_dir": str(case_dir),
        "status": record.get("status"),
        "design_hash": record.get("design_hash"),
        "box": record.get("box"),
        "half": record.get("half"),
        "pose_offset_mm": record.get("pose_offset_mm"),
        "pose_source": record.get("pose_source"),
        "frame_origin_m": record.get("frame_origin_m"),
        "cone_center_m": record.get("cone_center_m"),
        "port_center_m": record.get("port_center_m"),
        "grid_id": record.get("grid_id"),
        "n_frequencies": record.get("n_frequencies"),
        "physical_identity": record.get("physical_identity"),
        "cabinet_mesh_sha256": record.get("cabinet_mesh_sha256"),
        "mesh_sha256": _one(record, "mesh.sha256"),
        "mesh_points": _one(record, "mesh.points"),
        "mesh_triangles": _one(record, "mesh.triangles"),
        "tags": tags,
        "fields_present": (case_dir / "fields.npz").is_file(),
    }
    c = {
        "box_10in_28L": record.get("box") == "10in_28L",
        "full_model": record.get("half") is False,
        "pose_nominal": record.get("pose_source") in ("verified_pose", "nominal")
        and list(record.get("pose_offset_mm") or []) == [0.0, 0.0, 0.0],
        "frame_origin": abs(float((record.get("frame_origin_m") or [0, 0, 0])[1]) - 0.4071195535529) < 1e-6,
        "cone_center": abs(float((record.get("cone_center_m") or [0, 0, 0])[1]) - 0.0940) < 1e-9,
        "port_center": abs(float((record.get("port_center_m") or [0, 0, 0])[1]) + 0.145) < 1e-9,
        "grid_g51": record.get("grid_id") == "g51_a7aba877" and int(record.get("n_frequencies") or 0) == 51,
        "tags_1234": set(int(k) for k in tags) == {1, 2, 3, 4},
    }
    out["checks"] = c
    out["all"] = all(c.values())
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--authorized-by", default="owner:2026-12-15-r6-compact-box")
    ap.add_argument("--build-only", action="store_true")
    args = ap.parse_args(argv)

    from hornlab_search.system import installed_session as S

    sel = S.select_assembly(SOURCE, box="10in_28L", model="full", runs_root=RUNS_ROOT)
    built = S.run_installed_session(sel, out_dir=args.out, source=SOURCE, mode="build",
                                    grid="full", authorized_by=args.authorized_by,
                                    runs_root=RUNS_ROOT)
    case_dir = Path(built["case_dir"])
    report = checks(case_dir)
    report["selection"] = sel.to_dict()
    report["built"] = {k: built.get(k) for k in
                       ("status", "grid", "grid_id", "n_frequencies", "physical_identity",
                        "pose_offset_mm", "frame_origin_m", "mesh_sha256", "cabinet_mesh_sha256")}
    print(json.dumps(report, indent=1))
    if not report["all"]:
        print("R6 CHECKS FAILED — no solve", file=sys.stderr)
        return 2
    if args.build_only:
        print("R6 BUILD-ONLY: checks passed; no solve requested", file=sys.stderr)
        return 0
    solved = S.run_installed_session(sel, out_dir=args.out, source=SOURCE, mode="auto",
                                     grid="full", authorized_by=args.authorized_by,
                                     runs_root=RUNS_ROOT)
    print(json.dumps({"solved": {k: solved.get(k) for k in
                                 ("status", "reused", "grid_id", "n_frequencies",
                                  "physical_identity", "mesh_sha256", "fields_sha256",
                                  "seconds", "dofs", "pose_offset_mm", "frame_origin_m",
                                  "tag_areas_m2")}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
