"""CPU-only geometry frontier for dedea434 and Home A/B (WP7a 7a-8 / Phase 4.5).

No BEM, no solver, no mesh generation and no campaign files.  Reads the vendored
fixtures under ``tests/system/fixtures/placement/`` (D-06) and the committed 12PR300
geometry record; writes a JSON next to this script.

Three views, all reported side by side:

1. **Dossier replay** -- the WP7a root-cause row 6 poses (Home A/B, dz -100/-50/0,
   12PR300 at y_w = 140 mm) with the frozen v1 edge scan and the additive v2 exact
   distance.  This is the reproduction check for the published 3.8/3.757/... numbers.
2. **Geometry frontier** -- every 10 mm of signed depth from the cabinet rear bound to
   the mouth 269.61/270.27/139.87 mm forward of the baffle, cabinet-only, v1 vs v2.
   This is the "geometry only, exact-v2" frontier; it includes the forward poses that
   policy v1 (P_fwd = 0) marks as fixed-pose controls.
3. **Policy-v1 frontier** -- P_fwd = 0 (mouth flush or recessed), cabinet-only, v1 vs v2.
   With P_fwd = 0 every horn vertex is behind the baffle, so the analytic vertex bound
   is the global minimum-y vertex and dy_min is flat in dz for a fixed y_w; the report
   records that rather than inventing variation.
4. **Frame-inclusive v2 rows** -- the declared woofer frame prism added to F1 at selected
   depths.  F2-F4 remain UNPROVEN (surround height, driver mass and compression-driver
   geometry are absent, owner D1); this is a geometry proxy, not product admission.

Run:
    .venv\\Scripts\\python.exe docs/evidence/placement_frontier_2026-12-10/frontier.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tests" / "system" / "placement"))

from placement_fixtures import dedea434_surface, home_surface  # noqa: E402

from hornlab_search.system import assembly_pose as AP  # noqa: E402
from hornlab_search.system.boundarylab import collision as K  # noqa: E402
from hornlab_search.system.placement import (  # noqa: E402
    Cabinet,
    DEFAULT_POLICY,
    DriverGeometry,
    FrontierRequest,
    SupportGeometry,
    dz_bounds,
    run_frontier,
)

CABINET = Cabinet(width_mm=420.0, height_mm=620.0, depth_mm=420.0, wall_mm=18.0)
DRIVER = DriverGeometry(
    driver_id="faitalpro_12pr300", frame_od_mm=315.2, cutout_mm=283.0, depth_mm=140.6,
    moving_diameter_mm=260.5, xmax_mm=4.92, port_position="rear",
    source="examples/systems/driver_geometry/faitalpro_12pr300.yaml + driver_ts xmax")
SUPPORT = SupportGeometry(model="support_unverified", note="owner D1: no mass record")
Y_W_MM = 140.0

HORNS = {
    "dedea434": dedea434_surface(),
    "HOME-A": home_surface("A"),
    "HOME-B": home_surface("B"),
}


def _request(name: str, *, method: str, dz, frame: bool = False,
             refine: bool = False) -> FrontierRequest:
    return FrontierRequest(
        horn=HORNS[name], cabinet=CABINET, driver=DRIVER, compression=None,
        support=SUPPORT, clearance=method, dz_mm=tuple(float(v) for v in dz),
        y_w_mm=(Y_W_MM,), include_frame=frame, include_motor=False,
        include_compression=False, refine_dz=refine, label=name)


def _rows(result) -> list[dict]:
    out = []
    for candidate in result.candidates:
        row = candidate.to_dict()
        out.append({
            "dz_mm": row["pose"]["dz_mm"],
            "dy_mm": row["pose"]["dy_mm"],
            "s_y_mm": row["pose"]["s_y_mm"],
            "mouth_z_mm": row["pose"]["mouth_z_mm"],
            "cabinet_clearance_mm": row["clearance"]["solids"].get("cabinet", {}).get(
                "min_distance_mm"),
            "frame_clearance_mm": row["clearance"]["solids"].get("woofer_frame", {}).get(
                "min_distance_mm"),
            "F1": row["predicates"]["F1"]["status"],
            "F2": row["predicates"]["F2"]["status"],
            "F3": row["predicates"]["F3"]["status"],
            "F4": row["predicates"]["F4"]["status"],
            "placement_status": row["placement_status"],
            "pose_id": row["pose_id"],
        })
    return out


def dossier_replay() -> list[dict]:
    box = CABINET.box()
    cabinet = {"external_width_mm": CABINET.width_mm,
               "external_height_mm": CABINET.height_mm,
               "external_depth_mm": CABINET.depth_mm}
    rows = []
    for name in ("HOME-A", "HOME-B"):
        horn = HORNS[name]
        points_mm = horn.points * 1e3
        for dz in (-100.0, -50.0, 0.0):
            dy = AP.min_legal_dy_mm(points_mm, dz_mm=dz, cabinet=cabinet,
                                    clearance_mm=DEFAULT_POLICY.c_req_mm)
            placed = K.transform_surface(horn, translation_mm=(0.0, dy, dz))
            v1 = K.triangle_surface_box_distance(placed, box, cutoff_m=0.05)
            v2 = K.triangle_surface_box_distance_v2(placed, box, cutoff_m=0.05)
            rows.append({
                "design": name, "dz_mm": dz, "dy_mm": float(dy),
                "s_y_mm": float(dy - Y_W_MM),
                "v1_clearance_mm": float(v1["min_distance_m"]) * 1e3,
                "v2_clearance_mm": float(v2["min_distance_m"]) * 1e3,
                "v2_minus_v1_mm": (float(v2["min_distance_m"]) - float(v1["min_distance_m"]))
                * 1e3,
                "v1_exact": bool(v1["exact"]),
                "v2_exact": bool(v2["exact"]),
            })
    return rows


def geometry_frontier() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for name in HORNS:
        dz = tuple(float(v) for v in np.append(np.arange(-417.0, 0.0, 10.0), 0.0))
        entry: dict[str, dict] = {}
        for method in ("v1", "v2"):
            started = time.time()
            result = run_frontier(_request(name, method=method, dz=dz, refine=False))
            entry[method] = {"rows": _rows(result), "ledger": [dict(r) for r in result.ledger],
                             "seconds": round(time.time() - started, 2)}
        out[name] = entry
    return out


def policy_frontier() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for name in HORNS:
        req = _request(name, method="v2", dz=(-300.0,), refine=False)
        lo, hi = dz_bounds(req)
        dz = tuple(float(v) for v in np.append(np.arange(lo, hi, 10.0), hi))
        entry: dict[str, dict] = {}
        for method in ("v1", "v2"):
            started = time.time()
            result = run_frontier(_request(name, method=method, dz=dz, refine=False))
            entry[method] = {"rows": _rows(result), "ledger": [dict(r) for r in result.ledger],
                             "dz_bounds_mm": [lo, hi], "seconds": round(time.time() - started, 2)}
        out[name] = entry
    return out


def frame_rows() -> dict[str, dict]:
    out: dict[str, dict] = {}
    dz = (-417.0, -300.0, -200.0, -140.0, -100.0, -50.0, 0.0)
    for name in ("dedea434", "HOME-A"):
        started = time.time()
        result = run_frontier(_request(name, method="v2", dz=dz, frame=True, refine=False))
        out[name] = {"rows": _rows(result), "ledger": [dict(r) for r in result.ledger],
                     "seconds": round(time.time() - started, 2)}
    return out


def _summary(entry: dict[str, dict]) -> dict:
    summary = {}
    for method, data in entry.items():
        rows = data["rows"]
        if not rows:
            summary[method] = {"rows": 0}
            continue
        best = min(rows, key=lambda r: r["s_y_mm"])
        summary[method] = {
            "rows": len(rows),
            "ledger": len(data["ledger"]),
            "min_s_y_mm": best["s_y_mm"],
            "min_s_y_at_dz_mm": best["dz_mm"],
            "dy_at_dz_0_mm": next((r["dy_mm"] for r in rows if r["dz_mm"] == 0.0), None),
            "dy_at_dz_min_mm": next((r["dy_mm"] for r in rows
                                     if r["dz_mm"] == rows[0]["dz_mm"]), None),
            "seconds": data["seconds"],
        }
    return summary


def main() -> int:
    payload: dict = {
        "kind": "placement_frontier_evidence_2026-12-10",
        "policy": DEFAULT_POLICY.to_dict(),
        "cabinet": CABINET.to_dict(),
        "driver": DRIVER.payload(),
        "support": {"model": SUPPORT.model, "note": SUPPORT.note},
        "y_w_mm": Y_W_MM,
        "fixtures": "tests/system/fixtures/placement/ (dedea434 mesh + Home A/B npz)",
        "dossier_replay": dossier_replay(),
    }
    payload["geometry_frontier"] = geometry_frontier()
    payload["geometry_summary"] = {name: _summary(entry)
                                   for name, entry in payload["geometry_frontier"].items()}
    payload["policy_frontier"] = policy_frontier()
    payload["policy_summary"] = {name: _summary(entry)
                                 for name, entry in payload["policy_frontier"].items()}
    payload["frame_inclusive_v2"] = frame_rows()
    payload["frame_summary"] = {name: _summary({"v2": entry})
                                for name, entry in payload["frame_inclusive_v2"].items()}
    out = HERE / "frontier.json"
    out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size} bytes)")
    for name, summary in payload["geometry_summary"].items():
        print(name, json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
