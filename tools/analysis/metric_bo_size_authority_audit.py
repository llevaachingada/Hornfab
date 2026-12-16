"""CPU-only C2 audit: sampled-surface size proxy vs archived solved-mesh size.

Uses archived run directories as read-only snapshots.  Rebuilds each design from its saved
generator recipe (never from geometry) and resolves the canonical surface point grid
(``bo.data.materialize_geometry``); no mesher write, no BEM solve, no file in ``runs/`` is
modified.

Only families with a registered closed-surface provider can be paired; every other archived
design is counted as unsupported (never filled or guessed).  Penalty errors are reported under
the resolved brief's ``soft_penalty`` when present, otherwise under the declared research
baseline ``{weight: 1.0, tolerance: 0.05}`` (labelled ``soft_source``).

Usage::

    .venv/Scripts/python.exe tools/analysis/metric_bo_size_authority_audit.py \
        --runs-dir runs --out runs/metric_bo_restore_2026-12-16/c2_size_authority.json \
        [--max-pairs 60] [--max-runs 2000]
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from hornlab_search.bo.data import materialize_geometry
from hornlab_search.bo.metric_size_authority import (
    AUTHORITY_SAMPLED_PROXY,
    AUTHORITY_SOLVED_MESH,
    BudgetTracker,
    paired_error_diagnostics,
    record_from_measured_size,
)
from hornlab_search.bo.surface_contract import SCHEMA as SURFACE_SCHEMA
from hornlab_search.bo.surface_contract import supports as surface_supports
from hornlab_search.config import envelope_policy, load_config
from hornlab_search.design.generated import design_from_recipe
from hornlab_search.design.size import sampled_surface_extents_mm
from hornlab_search.design.space import DesignSpace
from hornlab_search.objective.replay import brief_from_config
from hornlab_search.objective.size_penalty import soft_penalty_block
from hornlab_search.studies.builders import _task_encoding

BASELINE_SOFT = {"weight": 1.0, "tolerance": 0.05}


def _descriptor_dims(mat):
    inner = np.asarray(mat["inner_points"], dtype=float)
    symmetry = mat.get("native_symmetry_plane")
    if mat.get("formula") == "rolled-family-v1" or mat.get("surface_contract") == SURFACE_SCHEMA:
        both = np.concatenate((inner.reshape(-1, 3),
                               np.asarray(mat["outer_points"], dtype=float).reshape(-1, 3)))
        return sampled_surface_extents_mm(both, symmetry or "yz+xz")
    return sampled_surface_extents_mm(inner, symmetry)


def _proxy_size_record(dims, product_limits_mm):
    limits = tuple(float(v) for v in product_limits_mm)
    w, h, d = (float(v) for v in dims)
    return {"status": "sampled_surface_descriptor", "source": "sampled_surface_descriptor",
            "width_mm": w, "height_mm": h, "depth_mm": d,
            "max_utilization": max(w / limits[0], h / limits[1], d / limits[2])}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", type=Path, default=Path("runs"))
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--max-pairs", type=int, default=60)
    ap.add_argument("--max-runs", type=int, default=2000)
    args = ap.parse_args(argv)
    tracker = BudgetTracker()
    pairs, unsupported = [], []
    seen_runs = 0
    runs = sorted((p for p in args.runs_dir.iterdir() if p.is_dir()), reverse=True)
    for run in runs:
        if len(pairs) >= args.max_pairs or seen_runs >= args.max_runs:
            break
        cfg_path, ndjson = run / "config.yaml", run / "search.ndjson"
        if not cfg_path.exists() or not ndjson.exists():
            continue
        seen_runs += 1
        try:
            lines = ndjson.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        # Cheap pre-filter: only runs whose first saved screen design uses a registered provider.
        supported_rows = []
        for line in lines:
            try:
                rec = json.loads(line)
            except Exception:
                continue
            if not isinstance(rec, dict) or rec.get("mode") != "screen":
                continue
            sf = rec.get("size_feasibility") or {}
            if sf.get("status") != "mesh_measured" or sf.get("source") != "solved_mesh_bbox":
                continue
            dh = rec.get("design_hash")
            design_path = run / "designs" / str(dh) / "design.json"
            if not design_path.exists():
                continue
            try:
                meta = json.loads(design_path.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not surface_supports((meta.get("params") or {}).get("grid")):
                unsupported.append({"run": run.name, "design_hash": dh,
                                    "reason": "no registered closed-surface provider"})
                continue
            supported_rows.append((rec, meta, design_path))
            if len(supported_rows) >= 2:
                break
        if not supported_rows:
            continue
        try:
            cfg = load_config(cfg_path)
            brief = brief_from_config(cfg_path)
            space = DesignSpace.from_config(cfg)
            projection = _task_encoding(space)
            policy = envelope_policy(cfg.brief)
        except Exception as exc:  # noqa: BLE001
            unsupported.append({"run": run.name, "reason": f"{type(exc).__name__}: {exc}"[:200]})
            continue
        raw_b = brief.raw.get("brief") if isinstance(brief.raw.get("brief"), dict) else brief.raw
        soft = soft_penalty_block(raw_b)
        soft_source = "resolved_brief" if soft is not None else "research_baseline"
        soft_used = soft or BASELINE_SOFT
        for rec, meta, design_path in supported_rows:
            if len(pairs) >= args.max_pairs:
                break
            dh = rec.get("design_hash")
            try:
                recipe = meta.get("generator")
                if not isinstance(recipe, dict) or not recipe:
                    raise ValueError("no generator recipe proof")
                design = design_from_recipe(space, recipe, expected_design_hash=dh)
                vector = projection.normalize_design(design, verify_round_trip=True)
                t0 = time.perf_counter()
                mat = materialize_geometry(design, cfg, resolution_mm=20.0)
                elapsed = time.perf_counter() - t0
                dims = _descriptor_dims(mat)
                proxy_rec = _proxy_size_record(dims, policy.product_limits_mm)
                sf = rec["size_feasibility"]
                proxy = record_from_measured_size(
                    vector=vector, size_record=proxy_rec, soft_penalty=soft_used,
                    design_hash=str(dh or ""), authority=AUTHORITY_SAMPLED_PROXY)
                solved = record_from_measured_size(
                    vector=vector, size_record=sf, soft_penalty=soft_used,
                    design_hash=str(dh or ""), mesh_hash=str(rec.get("mesh_hash") or ""),
                    size_policy_id=str(sf.get("policy_id") or policy.policy_id),
                    observation_id=f"{run.name}:{dh}", authority=AUTHORITY_SOLVED_MESH)
                pairs.append({
                    "proxy": proxy.to_dict(), "solved": solved.to_dict(),
                    "family": str(rec.get("family") or meta.get("family") or ""),
                    "mount": str(sf.get("surface_scope") or "freestanding_solve_domain"),
                    "run_id": run.name, "design_hash": dh,
                    "soft_source": soft_source,
                    "sampled_descriptor_seconds": elapsed,
                })
            except Exception as exc:  # noqa: BLE001
                unsupported.append({"run": run.name, "design_hash": dh,
                                    "reason": f"{type(exc).__name__}: {exc}"[:300]})
    report = paired_error_diagnostics(pairs)
    report.update({
        "schema": "metric-size5-c2-audit-v1",
        "runs_scanned_limit": args.max_runs,
        "runs_scanned": seen_runs,
        "unsupported_count": len(unsupported),
        "unsupported_reason_counts": _reasons(unsupported),
        "unsupported_sample": unsupported[:10],
        "proxy_authority": AUTHORITY_SAMPLED_PROXY,
        "solved_authority": AUTHORITY_SOLVED_MESH,
        "soft_sources": _counts(p.get("soft_source") for p in pairs),
        "sampled_descriptor_seconds": {
            "n": len(pairs),
            "total": float(sum(p["sampled_descriptor_seconds"] for p in pairs)),
            "max": (max((p["sampled_descriptor_seconds"] for p in pairs), default=None)),
            "median": (float(np.median([p["sampled_descriptor_seconds"] for p in pairs]))
                       if pairs else None),
        },
        "budget": tracker.report(),
    })
    text = json.dumps(report, indent=1, sort_keys=True, default=str)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "pairs"},
                     indent=1, sort_keys=True, default=str))
    return 0 if pairs else 1


def _counts(values):
    out = {}
    for v in values:
        out[str(v)] = out.get(str(v), 0) + 1
    return out


def _reasons(items):
    out = {}
    for item in items:
        r = str(item.get("reason", "")).split(":")[0]
        out[r] = out.get(r, 0) + 1
    return out


if __name__ == "__main__":
    raise SystemExit(main())
