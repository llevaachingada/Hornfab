"""One-inch installed spacing study: X04 (25.4 mm exit) on the 10PR320 compact box.

Owner amendment 2026-12-15 ("start with vertical driver spacing") and
``docs/coordination/installed_system/REQUESTS/senior_2026-12-15_spacing_first.md``.

The vertical axis-to-axis spacing is set **first** from the intended crossover and held fixed
while the permitted fore-aft positions are compared.  For the present 10PR320 900-1000 Hz study
the target is ``--spacing-mm 220``.  The transform follows the handoff exactly, in the centered
cabinet frame (mm)::

    horn_axis_y  = woofer_axis_y + target_spacing
    translate_y  = horn_axis_y - horn_local_axis_y      # axis from the throat, not the mouth
    translate_z  = requested_foremost_projection - max(local_z)

The horn's local axis is the throat-ring centroid of the built full mesh; the woofer axis is the
box's ``driver_y``.  The additive pose offset is then ``translate - nominal_translation`` through
the production ``speaker_solve.pose_offset_from_assembly`` (never a copied -103 mm).

Modes:
* default: CPU only.  Build the nominal control, then build each requested fore-aft projection
  at the fixed spacing and print the study gates (10 mm box gap, 30 mm forward zone over the
  driver's own frame radius and the moving-cone radius, 25 mm body gap as NOT APPLICABLE).
* ``--solve``: the same, through ``mode="auto"`` on the named 51-point grid with an explicit
  ``authorized_by``.

The 10 mm box gap and the 30 mm zone are the request's explicit *study* allowances, not universal
defaults; the pose policy's own ``c_req`` is 3 mm.  Ideal-source BEM amplitudes: no commercial
driver response, distortion, crossover or fabrication validation is claimed.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DEFAULT_DESIGN = REPO / "runs" / "20261215T050239Z-screen-5b5995" / "designs" / "40a696512195"
DEFAULT_OUT = REPO / "system_runs" / "campaign_home_2026-12-11_epw8" / "cases"

#: Adjudication-A / study geometry.  Frame OD per driver: 10PR320 261 mm (DECISIONS.md
#: 2026-12-14), 12PR300 315.2 mm; the cone radius comes from the box's moving diameter + surround.
FRAME_OD_MM = {"10in_28L": 261.0, "10in": 261.0, "12in": 315.2}
STUDY_BOX_GAP_MM = 10.0
STUDY_FORWARD_ZONE_MM = 30.0
STUDY_BODY_GAP_MM = 25.0


def _load_r1_checks():
    """The adjudication-A cone/frame gates, imported from the R1 tool (no second copy)."""
    path = REPO / "tools" / "analysis" / "r1_pose_solve.py"
    spec = importlib.util.spec_from_file_location("_r1_pose_solve", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def _gate_reading(gate: dict) -> dict:
    """A cylinder with no horn surface inside is not an obstruction: the margin is vacuous.

    ``_surface_min_z_in_disc`` returns ``None`` when no vertex/edge of the surface lies inside the
    cylinder.  The R1 tool reads that as FAIL because its 12-inch posed case always had a surface
    there; a pose where the horn is entirely clear of the cone/frame projection has nothing to
    shadow, so the requirement is satisfied with no surface at all.  The raw value is preserved.
    """
    out = dict(gate)
    if out.get("surface_min_z_mm") is None:
        out["status"] = "PASS"
        out["no_surface_inside"] = True
    return out


def _mesh_axis(horn_full: Path) -> dict:
    """Local throat axis y and foremost local z of the built horn mesh (mm)."""
    import numpy as np

    from hornlab_search.system import speaker_solve as ss

    points, triangles, tags = ss.read_mesh(horn_full)
    points = np.asarray(points, dtype=float) * 1e3
    tags = np.asarray(tags).ravel()
    throat_ids = np.unique(np.asarray(triangles)[np.asarray(tags == ss.THROAT)])
    if throat_ids.size == 0:
        raise SystemExit("the built horn mesh carries no throat tag")
    ring = points[throat_ids]
    return {"local_axis_y_mm": float(ring[:, 1].mean()),
            "local_max_z_mm": float(points[:, 2].max()),
            "throat_z_min_mm": float(ring[:, 2].min()),
            "throat_ring_vertices": int(throat_ids.size)}


def _placement(box: str, mesh_axis: dict, nominal_mm: list[float], *, spacing_mm: float,
               projection_mm: float) -> dict:
    """The handoff transform: fixed axis spacing, requested foremost projection."""
    from hornlab_search.system import speaker_solve as ss

    woofer_y = float(ss.BOXES[box]["driver_y_m"]) * 1e3
    horn_axis_y = woofer_y + float(spacing_mm)
    translate_y = horn_axis_y - float(mesh_axis["local_axis_y_mm"])
    translate_z = float(projection_mm) - float(mesh_axis["local_max_z_mm"])
    offset = [0.0, translate_y - float(nominal_mm[1]), translate_z - float(nominal_mm[2])]
    return {"spacing_mm": float(spacing_mm), "projection_mm": float(projection_mm),
            "woofer_axis_y_mm": woofer_y, "horn_axis_y_mm": horn_axis_y,
            "absolute_mm": {"dx": 0.0, "dy": translate_y, "dz": translate_z},
            "offset_mm": [round(v, 6) for v in offset]}


def _frame_gate(r1mod, record: dict, case_dir: Path, radius_mm: float) -> dict:
    """Adjudication-A frame gate re-measured for THIS woofer's frame radius."""
    import numpy as np

    horn = r1mod._horn_surface(record, case_dir)
    pts = np.asarray(horn.points) * 1e3
    tris = np.asarray(horn.triangles)
    cone_y = float(record["box_parameters"]["driver_y_m"]) * 1e3
    z, extra = r1mod._surface_min_z_in_disc(pts, tris, radius_mm=radius_mm,
                                            centre_y_mm=cone_y)
    return _gate_reading({
        "status": "PASS" if (z is not None and z >= STUDY_FORWARD_ZONE_MM) else "FAIL",
        "surface_min_z_mm": z, "vertex_min_z_mm": extra.get("vertex_min_z_mm"),
        "depth_mm": STUDY_FORWARD_ZONE_MM, "radius_mm": float(radius_mm),
        "centre_y_mm": cone_y,
        "gate": "author adjudication A 2026-12-14T2340, frame radius re-derived per driver"})


def _select(design_dir: Path, box: str, *, pose_request: dict | None, horn_mesh: Path | None):
    from hornlab_search.system import installed_session as S

    return S.select_assembly((design_dir.parents[1], design_dir.name), box=box, model="full",
                             pose_request=pose_request, horn_mesh=horn_mesh)


def _run_case(design_dir: Path, box: str, out_dir: Path, *, pose_request: dict | None,
              authorized_by: str, mode: str, horn_mesh: Path | None) -> dict:
    from hornlab_search.system import installed_session as S

    sel = _select(design_dir, box, pose_request=pose_request, horn_mesh=horn_mesh)
    return S.run_installed_session(sel, out_dir=out_dir,
                                   source=(design_dir.parents[1], design_dir.name), mode=mode,
                                   grid="full", authorized_by=authorized_by)


def _case_dir(out_root: Path, design_hash: str, box: str, label: str) -> Path:
    return out_root / f"{design_hash}__{box}__{label}"


def _case_report(r1mod, res: dict, box: str) -> dict:
    cd = Path(res["case_dir"])
    rec = json.loads((cd / "case.json").read_text(encoding="utf-8"))
    checks = r1mod.request_checks(rec, cd)
    frame_r = FRAME_OD_MM.get(box, 315.2) / 2.0
    cone = _gate_reading(checks["cone_sweep_30mm"])
    frame = _frame_gate(r1mod, rec, cd, frame_r)
    box_gap = checks["horn_cabinet_10mm"]
    body = checks["hf1440_body_25mm"]
    study = (box_gap["status"] == "PASS"
             and (box_gap.get("min_distance_mm") or 0.0) >= STUDY_BOX_GAP_MM
             and cone["status"] == "PASS" and frame["status"] == "PASS")
    return {
        "case_dir": str(cd), "status": res.get("status"), "reused": res.get("reused"),
        "physical_identity": res.get("physical_identity"),
        "grid_id": res.get("grid_id"), "n_frequencies": res.get("n_frequencies"),
        "seconds": res.get("seconds"), "dofs": res.get("dofs"),
        "driver_exit": rec.get("physical_inputs", {}).get("driver_exit"),
        "source": rec.get("physical_inputs", {}).get("source"),
        "pose_offset_mm": res.get("pose_offset_mm"),
        "pose_clearance_status": res.get("pose_clearance_status"),
        "pose": rec.get("pose"),
        "horn_cabinet_10mm": box_gap,
        "cone_sweep_30mm": cone,
        "frame_30mm": frame,
        "hf1440_body_25mm_NOT_APPLICABLE": body,
        "study_checks_pass": bool(study),
        "body_and_support": "UNPROVEN: actual 1-inch body, flange, studs, leads, excursion",
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--design-dir", default=str(DEFAULT_DESIGN))
    ap.add_argument("--box", default="10in_28L")
    ap.add_argument("--out-root", default=str(DEFAULT_OUT))
    ap.add_argument("--spacing-mm", type=float, default=220.0)
    ap.add_argument("--projections", default="80,120",
                    help="comma-separated foremost-point-ahead-of-baffle positions (mm)")
    ap.add_argument("--control", action="store_true", default=True,
                    help="also build/solve the verified nominal placement (default on)")
    ap.add_argument("--no-control", dest="control", action="store_false")
    ap.add_argument("--solve", action="store_true")
    ap.add_argument("--authorized-by", default="owner:2026-12-15-one-inch-installed-pair")
    args = ap.parse_args(argv)

    design_dir = Path(args.design_dir)
    out_root = Path(args.out_root)
    design_hash = design_dir.name
    from hornlab_search.system import installed_session as S

    nominal_dir = _case_dir(out_root, design_hash, args.box, "nominal")
    S.run_installed_session(_select(design_dir, args.box, pose_request=None, horn_mesh=None),
                            out_dir=nominal_dir, source=(design_dir.parents[1], design_hash),
                            mode="build", grid="full")
    horn_full = nominal_dir / "case" / "horn_full.msh"
    if not horn_full.is_file():
        print(f"no horn_full.msh under {nominal_dir}", file=sys.stderr)
        return 2
    mesh_axis = _mesh_axis(horn_full)
    nominal_mm = [0.0, 0.0, 0.0]
    from hornlab_search.system import speaker_solve as ss
    pts = ss.read_mesh(horn_full)[0]
    nominal_mm = [float(v) * 1e3 for v in ss.nominal_translation_m(pts, args.box)]

    projections = [float(v) for v in args.projections.split(",") if v.strip()]
    placements = [_placement(args.box, mesh_axis, nominal_mm, spacing_mm=args.spacing_mm,
                             projection_mm=p) for p in projections]
    report: dict = {"design_dir": str(design_dir), "box": args.box,
                    "target_spacing_mm": float(args.spacing_mm),
                    "mesh_axis": mesh_axis,
                    "nominal_translation_mm": [round(v, 6) for v in nominal_mm],
                    "placements": placements, "cases": {}}

    mode = "auto" if args.solve else "build"
    labels = []
    if args.control:
        labels.append(("control_nominal", None))
    for p in placements:
        labels.append((f"spacing{int(round(args.spacing_mm))}_p{int(round(p['projection_mm']))}",
                       {"dx_mm": 0.0, "dy_mm": p["absolute_mm"]["dy"],
                        "dz_mm": p["absolute_mm"]["dz"], "layout": "freestanding"}))

    r1mod = _load_r1_checks()
    for label, request in labels:
        res = _run_case(design_dir, args.box, _case_dir(out_root, design_hash, args.box, label),
                        pose_request=request, authorized_by=args.authorized_by, mode=mode,
                        horn_mesh=horn_full if request is not None else None)
        report["cases"][label] = _case_report(r1mod, res, args.box)
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
