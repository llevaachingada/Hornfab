"""R1: one matched full-grid installed placement solve of the stored 7432/12-inch control.

Request: docs/coordination/installed_system/REQUESTS/
         ACOUSTICS_2026-12-14T2045_R1-R3_placement_stageA.md

Exact pose ``pose_offset_mm=(0.0, -103.0, +80.0)`` on
``system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in``, full model, horn EPW 8,
cabinet EPW 6, named grid ``full`` (g51_a7aba877), frozen frame origin.

Pre-solve evidence this script *can* prove on the built mesh:

* the assembled pose reproduces the request's landmark numbers (throat z -131.13 mm, mouth front
  +80.00 mm, axis y 405.18 mm) within 0.2 mm;
* the posed mesh differs from the stored control mesh (b00ad0d549ba538c);
* the placement policy that admitted the pose reports PASS clearance (the policy's ``c_req``).

Two of the request's margins can **not** be computed from this mesh and are reported as
NOT TESTED, not as passes: the merged mesh carries a single exterior tag (1) for horn *and*
cabinet, so "the horn clears the cabinet solid" and "the HF1440 body clears the cabinet" need a
separated solid or a dimensioned drawing.  The geometric argument that replaces them is published
with the result: the pose is a pure +80 mm axial translation with a -103 mm vertical drop and no
lateral move, so every horn point and the driver body move 80 mm further from the baffle plane,
i.e. no closer to the cabinet than in the stored flush control that the campaign already solved;
the vertical drop is the component the placement policy's clearance test admits or refuses.

``--build-only`` stops after the checks (CPU only). A failed check exits 2 without solving.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
CONTROL = REPO / "system_runs" / "campaign_home_2026-12-11_epw8" / "cases" / "7432736f593c__12in"
POSE = (0.0, -103.0, +80.0)
LANDMARKS = {"throat_z_mm": -131.13, "mouth_front_mm": 80.00, "axis_y_mm": 405.18}
LANDMARK_TOL_MM = 0.2
STORED_CONTROL_MESH = "b00ad0d549ba538c"


def _parts(mesh_path: Path):
    from hornlab_search.system import speaker_solve as ss

    points, tris, tags = ss.read_mesh(mesh_path)
    return points * 1e3, tris, tags


def _bbox(p):
    return {"min": [round(float(v), 2) for v in p.min(axis=0)],
            "max": [round(float(v), 2) for v in p.max(axis=0)]}


def checks(case_dir: Path) -> dict:
    record = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    horn_pts, tris, tags = _parts(case_dir / "mesh.msh")
    throat = horn_pts[np.unique(tris[tags == 2])] if (tags == 2).any() else None
    translation = [float(v) * 1e3 for v in record["horn_translation_m"]]
    nominal = [float(v) * 1e3 for v in record["horn_translation_nominal_m"]]
    frame = [float(v) * 1e3 for v in record["frame_origin_m"]]
    throat_z = float(throat[:, 2].min()) if throat is not None else None
    mouth_front = float(horn_pts[:, 2].max())
    axis_y = float(translation[1])
    observed = {"throat_z_mm": None if throat_z is None else round(throat_z, 3),
                "mouth_front_mm": round(mouth_front, 3), "axis_y_mm": round(axis_y, 3)}
    stored_mesh = str(dict(record.get("mesh") or {}).get("sha256", ""))
    offset = [float(v) for v in (record.get("pose_offset_mm") or [])]
    clearance_status = record.get("pose_clearance_status")
    out = {
        "case_dir": str(case_dir), "pose_offset_mm": offset,
        "translation_mm": [round(v, 3) for v in translation],
        "nominal_mm": [round(v, 3) for v in nominal],
        "frame_origin_mm": [round(v, 3) for v in frame],
        "observed_landmarks": observed, "expected_landmarks": LANDMARKS,
        "mesh_sha256": stored_mesh,
        "mesh_differs_from_stored_control": not stored_mesh.startswith(STORED_CONTROL_MESH),
        "placement_policy_id": record.get("placement_policy_id"),
        "placement_policy_digest": record.get("placement_policy_digest"),
        "pose_clearance_status": clearance_status,
        "mesh_bbox_mm": _bbox(horn_pts),
        "not_tested": {
            "horn_to_cabinet_solid_10mm": "merged single exterior tag; needs separated solids",
            "hf1440_body_25mm": "no dimensioned cabinet interior / driver solid in the installed mesh",
            "cone_zone_30mm": "merged mesh; replaced by the axial-translation argument below",
        },
        "axial_argument": {
            "dz_mm": offset[2] if len(offset) == 3 else None,
            "dy_mm": offset[1] if len(offset) == 3 else None,
            "dx_mm": offset[0] if len(offset) == 3 else None,
            "statement": ("pure +dz axial translation with a vertical drop and no lateral move: every "
                          "horn point and the driver body move dz further from the baffle plane, so "
                          "axially no closer to the cabinet than the already-solved flush control; the "
                          "vertical component is what the placement policy clearance test admits"),
        },
        "checks": {},
    }
    c = out["checks"]
    c["landmarks"] = all(
        observed[k] is not None and abs(observed[k] - v) <= LANDMARK_TOL_MM
        for k, v in LANDMARKS.items())
    c["mesh_differs"] = out["mesh_differs_from_stored_control"]
    c["pose_exact"] = offset == [POSE[0], POSE[1], POSE[2]]
    c["placement_policy_pass"] = str(clearance_status).upper() == "PASS"
    c["axial_forward"] = bool(len(offset) == 3 and offset[2] > 0 and offset[0] == 0.0)
    c["all"] = all(c.values())
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(CONTROL.parent / f"{CONTROL.name}__pose_dz80_dym103"))
    ap.add_argument("--authorized-by", default="owner:2026-12-14 R1 placement request")
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--grid", default="full")
    args = ap.parse_args(argv)

    from hornlab_search.system import installed_session as S

    source = CONTROL / "case.json"
    record = json.loads(source.read_text(encoding="utf-8"))
    horn_mesh = record.get("horn_mesh_path") or record.get("horn", {}).get("mesh_path")
    sel = S.select_assembly(source, box="12in", model="full", horn_mesh=horn_mesh,
                           pose_offset_mm=POSE)
    built = S.run_installed_session(sel, out_dir=args.out, source=source, mode="build",
                                    grid=args.grid, authorized_by=args.authorized_by)
    case_dir = Path(built["case_dir"])
    report = checks(case_dir)
    report["build"] = {k: built[k] for k in ("status", "grid_id", "n_frequencies",
                                             "pose_offset_mm", "physical_identity")}
    report["selection_clearance"] = dict(sel.clearance or {})
    print(json.dumps(report, indent=1))
    if not report["checks"]["all"]:
        print("R1 CHECKS FAILED — no solve", file=sys.stderr)
        return 2
    if args.build_only:
        print("R1 BUILD-ONLY: checks passed; no solve requested", file=sys.stderr)
        return 0
    solved = S.run_installed_session(sel, out_dir=args.out, source=source, mode="auto",
                                     grid=args.grid, authorized_by=args.authorized_by)
    print(json.dumps({"solved": {k: solved.get(k) for k in
                                 ("status", "reused", "grid_id", "n_frequencies", "physical_identity",
                                  "mesh_sha256", "fields_sha256", "seconds", "dofs",
                                  "pose_offset_mm", "frame_origin_m", "tag_areas_m2")}},
                     indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
