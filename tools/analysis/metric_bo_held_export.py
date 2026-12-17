"""Export a HELD metric-size5 research package with zero backend calls (C6).

Reads one archived ordinary-v11 size5 run, builds the exact measured candidate cost table via
the C1/C2 modules, freezes a deterministic candidate order and writes:
* the full held package JSON (``--out``), and
* a small tracked summary (``--summary``) with package identity and the dry-run/refusal result.

The package status is always HELD_FOR_SENIOR_REVIEW; no solver is imported or called.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tools" / "analysis") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools" / "analysis"))

from metric_bo_benchmark import load_cohort  # noqa: E402
from hornlab_search.bo import metric_held_package as hp  # noqa: E402
from hornlab_search.bo.metric_size_authority import (  # noqa: E402
    AUTHORITY_SOLVED_MESH,
    build_cost_table,
    record_from_measured_size,
)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--summary", type=Path, default=None)
    ap.add_argument("--max-candidates", type=int, default=40)
    args = ap.parse_args(argv)
    rows, manifest = load_cohort([args.run])
    if not rows:
        print(json.dumps({"status": "refused", "reason": "no_eligible_rows"}))
        return 1
    recs = []
    for row in rows:
        rec = {"status": "mesh_measured", "source": "solved_mesh_bbox",
               "accuracy": "mesh_bounds", "max_utilization": row["size_utilization"],
               "width_mm": row["width_mm"], "height_mm": row["height_mm"],
               "depth_mm": row["depth_mm"]}
        recs.append(record_from_measured_size(
            vector=row["vector"], size_record=rec, soft_penalty=row.get("soft_penalty"),
            design_hash=str(row.get("design_hash") or ""),
            mesh_hash=str(row.get("mesh_hash") or ""),
            observation_id=str(row.get("physical_id") or ""),
            authority=AUTHORITY_SOLVED_MESH))
    table = build_cost_table(recs, soft_penalty=rows[0].get("soft_penalty"))
    # research-only prediction proxy for the frozen candidate slate (explicitly labelled)
    X = np.asarray([r["vector"] for r in rows], dtype=float)
    y = np.asarray([r["total"] for r in rows], dtype=float)
    A = np.column_stack([np.ones(len(rows)), X])
    ridge = 1e-6 * np.eye(A.shape[1])
    coeff = np.linalg.solve(A.T @ A + ridge, A.T @ y)
    pred = A @ coeff
    candidates = [{
        "candidate_id": row["physical_id"], "vector": row["vector"],
        "params": {"design_hash": row.get("design_hash")},
        "predicted_total": float(pred[i]),
        "predicted_acoustic_mean": float(pred[i]) - float(row.get("size_cost") or 0.0),
        "size_cost": float(row.get("size_cost") or 0.0),
        "acquisition": {"method": "ridge_research_proxy", "units": "predicted total proxy; "
                        "not a solved result"},
    } for i, row in enumerate(rows[:int(args.max_candidates)])]
    package = hp.build_held_package(
        cohort_identity={
            "manifest_identity_fields": manifest["identity_fields"],
            "runs": [m["run"] for m in manifest["runs"]],
            "unique_rows": manifest["unique_rows"],
            "search_ndjson_sha256": [m["search_ndjson_sha256"] for m in manifest["runs"]],
            "config_sha256": [m["config_sha256"] for m in manifest["runs"]],
        },
        cost_table=table, fitness_id="objective-v11",
        objective_identity={"policy_label": hp.POLICY_LABEL, "objective_version": 11,
                            "fitness_id": "", "soft_penalty": rows[0].get("soft_penalty"),
                            "component_schema": "v11-metric-components-v1"},
        candidates=candidates, config_hash=manifest["runs"][0]["config_sha"],
        provenance={"export": "tools/analysis/metric_bo_held_export.py",
                    "refusals": manifest["refusals"],
                    "prediction_proxy": "ridge_research_proxy (explicitly not a GP/BEM result)"},
        policy_label=hp.POLICY_LABEL)
    dry = hp.dry_run(package)
    ex = hp.execute_held(package)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(package, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    summary = {
        "schema": "metric-size5-held-package-summary-v1",
        "package_id": package["package_id"],
        "status": package["status"],
        "policy_label": package["policy_label"],
        "table_checksum": package["table_checksum"],
        "n_candidates": len(package["candidates"]),
        "n_cost_records": len(package["cost_table"]["records"]),
        "code_hash": package["code_hash"],
        "dry_run": dry,
        "execute_held": ex,
        "full_package": {"path": str(args.out).replace("\\", "/"),
                         "sha256": hashlib.sha256(args.out.read_bytes()).hexdigest()},
    }
    if args.summary:
        args.summary.parent.mkdir(parents=True, exist_ok=True)
        args.summary.write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n",
                                encoding="utf-8")
    print(json.dumps(summary, indent=1, sort_keys=True))
    return 0 if dry["status"] == "dry_run_ok" and ex["status"] == "refused" else 1


if __name__ == "__main__":
    raise SystemExit(main())
