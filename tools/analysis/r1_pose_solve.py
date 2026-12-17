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

The three margins the request names are computed on the **separated** solids, not on the merged
installed mesh: the stored horn mesh is the design surface, the cabinet is its declared box, and the
HF1440 body is the request's 124 mm diameter x 75 mm body plus 30 mm terminals behind the throat.
The gate follows the author's 2026-12-14T2340 adjudication **A**: the continuous surface must keep
30 mm in front of the baffle inside the moving cone+surround radius and inside the frame radius.
The 167.6 mm radius (frame + 10 mm static margin) is reported as a diagnostic only; front-view
overlap there is shadowing, which R1 measures, not penetration.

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


#: Request constants (ACOUSTICS_2026-12-14T2045_R1-R3_placement_stageA.md, "Checks before solving").
HORN_CABINET_MIN_MM = 10.0
HF1440_BODY_MIN_MM = 25.0
HF1440_BODY_RADIUS_MM = 62.0          # 124 mm body diameter
HF1440_TERMINALS_MM = 30.0
HF1440_BODY_LENGTH_MM = 75.0
CONE_ZONE_RADIUS_MM = 167.6
CONE_ZONE_CENTRE_Y_MM = 140.0
CONE_ZONE_DEPTH_MM = 30.0
#: 12PR300 frame OD / 2.  The request's 167.6 mm radius was this plus a 10 mm static margin;
#: the author's 2026-12-14T2340 adjudication A makes the physical gates the moving cone+surround
#: radius and the frame radius, with the 167.6 annulus a diagnostic only.
FRAME_RADIUS_MM = 157.6


def _horn_surface(record: dict, case_dir: Path | None = None):
    """The separated horn surface at the recorded world translation.

    ``horn_full.msh`` next to the case is the posed-case export of the design surface in local
    coordinates; the stored control record points at the same surface by path.  The cabinet is
    never merged into this surface, so the request's horn-vs-cabinet and body checks are on
    separated solids.
    """
    from hornlab_search.system.boundarylab import collision

    candidates: list[Path] = []
    if case_dir is not None:
        candidates.append(case_dir / "horn_full.msh")
    if record.get("horn_mesh_path"):
        raw = Path(str(record["horn_mesh_path"]))
        candidates.extend([raw, REPO / raw])
    mesh = next((p for p in candidates if p.is_file()), None)
    if mesh is None:
        raise FileNotFoundError(f"no separated horn mesh for {record.get('horn')!r}")
    translation = tuple(float(v) * 1e3 for v in record["horn_translation_m"])
    return collision.transform_surface(collision.read_surface(mesh, label="horn"),
                                       translation_mm=translation)


def _surface_min_z_in_disc(points_mm: np.ndarray, triangles: np.ndarray, *, radius_mm: float,
                           centre_y_mm: float) -> tuple[float | None, dict]:
    """Exact minimum z of the triangulated surface inside a vertical cylinder.

    Over a clipped triangle the surface height is affine, so its minimum is at a clipped-polygon
    vertex: a triangle vertex inside the circle or an edge/circle intersection.  No sampling.
    """
    pts = np.asarray(points_mm, dtype=np.float64)
    tris = np.asarray(triangles, dtype=np.int64)
    r2 = float(radius_mm) ** 2
    inside = (pts[:, 0] ** 2 + (pts[:, 1] - centre_y_mm) ** 2) <= r2
    candidates = [float(v) for v in pts[inside, 2]]
    for tri in tris:
        p = pts[tri]
        for a, b in ((0, 1), (1, 2), (2, 0)):
            p0, p1 = p[a], p[b]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            fx, fy = p0[0], p0[1] - centre_y_mm
            aa = dx * dx + dy * dy
            if aa <= 0.0:
                continue
            bb = 2.0 * (fx * dx + fy * dy)
            cc = fx * fx + fy * fy - r2
            disc = bb * bb - 4.0 * aa * cc
            if disc < 0.0:
                continue
            sq = float(np.sqrt(disc))
            for t in ((-bb - sq) / (2.0 * aa), (-bb + sq) / (2.0 * aa)):
                if 0.0 <= t <= 1.0:
                    candidates.append(float(p0[2] + t * (p1[2] - p0[2])))
    if not candidates:
        return None, {"vertices_inside_disc": int(inside.sum())}
    value = float(min(candidates))
    return value, {"vertices_inside_disc": int(inside.sum()),
                   "vertex_min_z_mm": None if not bool(inside.any())
                   else float(pts[inside, 2].min())}


def request_checks(record: dict, case_dir: Path | None = None) -> dict:
    """The three request margins on separated solids, with exact geometry."""
    from hornlab_search.system.boundarylab import collision
    from hornlab_search.system.placement import feasibility as F

    horn = _horn_surface(record, case_dir)
    pts = np.asarray(horn.points) * 1e3
    tris = np.asarray(horn.triangles)
    box_params = record["box_parameters"]
    box = collision.box_from_cabinet_mm(width_mm=float(box_params["width_m"]) * 1e3,
                                        height_mm=float(box_params["height_m"]) * 1e3,
                                        depth_mm=float(box_params["depth_m"]) * 1e3)
    cone_y = float(box_params["driver_y_m"]) * 1e3
    move_r = float(box_params["driver_diameter_m"]) * 1e3 / 2.0
    surround_mm = float(box_params["surround_width_m"]) * 1e3
    out: dict = {}

    hit = collision.test_horn_box_clearance(horn, box, min_gap_m=HORN_CABINET_MIN_MM / 1e3,
                                            cutoff_m=0.05)
    hit_d = hit.to_dict()
    min_mm = None if hit.min_distance_m is None else float(hit.min_distance_m) * 1e3
    out["horn_cabinet_10mm"] = {
        "status": "PASS" if (min_mm is not None and min_mm >= HORN_CABINET_MIN_MM
                             and not hit.intersecting) else "FAIL",
        "min_distance_mm": min_mm, "intersecting": bool(hit.intersecting),
        "required_mm": HORN_CABINET_MIN_MM, "method": hit_d.get("method"),
        "witness_horn_mm": None if hit_d.get("witness_horn_m") is None
        else [round(float(v) * 1e3, 3) for v in hit_d["witness_horn_m"]],
        "witness_box_mm": None if hit_d.get("witness_box_m") is None
        else [round(float(v) * 1e3, 3) for v in hit_d["witness_box_m"]],
    }

    translation = [float(v) * 1e3 for v in record["horn_translation_m"]]
    throat_y, throat_z = translation[1], translation[2]
    body = F.Prism(centre_xy_mm=(0.0, throat_y), radius_mm=HF1440_BODY_RADIUS_MM,
                   z0_mm=throat_z - (HF1440_BODY_LENGTH_MM + HF1440_TERMINALS_MM),
                   z1_mm=throat_z, label="hf1440_body")
    body_surface = F.prism_surface(body)
    body_hit = collision.triangle_surface_box_distance_v2(body_surface, box, cutoff_m=0.05)
    body_mm = (None if body_hit.get("min_distance_m") is None
               else float(body_hit["min_distance_m"]) * 1e3)
    out["hf1440_body_25mm"] = {
        "status": "PASS" if (body_mm is not None and body_mm >= HF1440_BODY_MIN_MM
                             and not body_hit.get("intersecting")) else "FAIL",
        "min_distance_mm": body_mm, "intersecting": bool(body_hit.get("intersecting")),
        "required_mm": HF1440_BODY_MIN_MM, "exact": bool(body_hit.get("exact")),
        "solid": body.to_dict(),
        "model": "124 mm body diameter x 75 mm body + 30 mm terminals behind the throat",
        "witness_box_mm": None if body_hit.get("witness_box_m") is None
        else [round(float(v) * 1e3, 3) for v in body_hit["witness_box_m"]],
    }

    z_sweep, extra_sweep = _surface_min_z_in_disc(pts, tris, radius_mm=move_r + surround_mm,
                                                  centre_y_mm=cone_y)
    z_frame, extra_frame = _surface_min_z_in_disc(pts, tris, radius_mm=FRAME_RADIUS_MM,
                                                  centre_y_mm=cone_y)
    z_static, extra_static = _surface_min_z_in_disc(pts, tris, radius_mm=CONE_ZONE_RADIUS_MM,
                                                    centre_y_mm=cone_y)
    in_sweep = ((pts[:, 0] ** 2 + (pts[:, 1] - cone_y) ** 2) <= (move_r + surround_mm) ** 2)
    in_volume = in_sweep & (pts[:, 2] >= 0.0) & (pts[:, 2] < CONE_ZONE_DEPTH_MM)
    out["cone_sweep_30mm"] = {
        "status": "PASS" if (z_sweep is not None and z_sweep >= CONE_ZONE_DEPTH_MM) else "FAIL",
        "surface_min_z_mm": z_sweep, "vertex_min_z_mm": extra_sweep.get("vertex_min_z_mm"),
        "depth_mm": CONE_ZONE_DEPTH_MM, "radius_mm": move_r + surround_mm,
        "moving_radius_mm": move_r, "surround_mm": surround_mm, "centre_y_mm": cone_y,
        "vertices_inside_volume": int(in_volume.sum()),
        "method": "exact triangulated-surface minimum in the moving cone+surround cylinder",
        "gate": "author adjudication A, 2026-12-14T2340",
    }
    out["frame_30mm"] = {
        "status": "PASS" if (z_frame is not None and z_frame >= CONE_ZONE_DEPTH_MM) else "FAIL",
        "surface_min_z_mm": z_frame, "vertex_min_z_mm": extra_frame.get("vertex_min_z_mm"),
        "depth_mm": CONE_ZONE_DEPTH_MM, "radius_mm": FRAME_RADIUS_MM,
        "centre_y_mm": cone_y, "gate": "author adjudication A, 2026-12-14T2340",
    }
    out["static_margin_167_6"] = {
        "diagnostic_only": True,
        "surface_min_z_mm": z_static, "vertex_min_z_mm": extra_static.get("vertex_min_z_mm"),
        "radius_mm": CONE_ZONE_RADIUS_MM, "centre_y_mm": cone_y,
        "vertices_inside_disc": int(extra_static.get("vertices_inside_disc", 0)),
        "note": ("not a gate: the author's 167.6 mm radius is the 12PR300 frame radius plus a "
                 "10 mm static margin; front-view overlap here is shadowing, which R1 measures"),
    }
    return out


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
    if record.get("box_parameters") and record.get("horn_translation_m"):
        req = request_checks(record, case_dir)
        out["request_checks"] = req
        c["horn_cabinet_10mm"] = req["horn_cabinet_10mm"]["status"] == "PASS"
        c["hf1440_body_25mm"] = req["hf1440_body_25mm"]["status"] == "PASS"
        c["cone_sweep_30mm"] = req["cone_sweep_30mm"]["status"] == "PASS"
        c["frame_30mm"] = req["frame_30mm"]["status"] == "PASS"
    else:
        for key in ("horn_cabinet_10mm", "hf1440_body_25mm", "cone_sweep_30mm", "frame_30mm"):
            c[key] = False
        out["request_checks"] = {"not_run": "case record lacks box_parameters or horn_translation_m"}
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
