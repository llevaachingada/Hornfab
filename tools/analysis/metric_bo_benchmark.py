"""Offline benchmark C6 on archived ordinary-v11 size5 cohorts (CPU only, bayes runtime).

Loads one or more archived screen runs as one cohort (exact vector encoding, measured size
authority and v11 acoustic components), builds chronological forward slates, and compares
scalar / acoustic-only / size-aware proposals on the identical finite slate.  Read-only on
``runs/``; no solver or mesher call.

Run with the sanctioned bayes interpreter and PYTHONPATH containing the canonical checkout:

    bayes-venv/Scripts/python.exe tools/analysis/metric_bo_benchmark.py \
        --run runs/<run1> --run runs/<run2> --out runs/.../benchmark.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np

from hornlab_search.bo.metric_benchmark import (
    aggregate_results,
    dedupe_rows,
    evaluate_slate,
    make_slates,
    pilot_decision,
    CONSERVATIVE_TRAIN_ROWS,
)
from hornlab_search.bo.metric_size_authority import vector_digest
from hornlab_search.bo.metric_size_parity import build_size_parity_row
from hornlab_search.config import envelope_policy, load_config
from hornlab_search.design.generated import design_from_recipe
from hornlab_search.design.space import DesignSpace
from hornlab_search.objective.replay import brief_from_config, brief_content_hash
from hornlab_search.objective.size_penalty import soft_penalty_block
from hornlab_search.studies.builders import _task_encoding


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_cohort(run_dirs):
    rows, refused = [], {}
    manifests = []
    for run_dir in run_dirs:
        run = Path(run_dir)
        cfg_path = run / "config.yaml"
        ndjson = run / "search.ndjson"
        cfg = load_config(cfg_path)
        brief = brief_from_config(cfg_path)
        raw_b = brief.raw.get("brief") if isinstance(brief.raw.get("brief"), dict) else brief.raw
        soft = soft_penalty_block(raw_b)
        policy = envelope_policy(cfg.brief)
        space = DesignSpace.from_config(cfg)
        projection = _task_encoding(space)
        metadata = json.loads((run / "run.json").read_text(encoding="utf-8"))
        design_cache: dict[str, np.ndarray] = {}
        lines = ndjson.read_text(encoding="utf-8", errors="replace").splitlines()
        counts = {"ndjson_rows": len(lines), "adapter_ok": 0, "adapter_refused": 0,
                  "excluded": 0}
        for line in lines:
            try:
                rec = json.loads(line)
            except Exception:
                continue
            counts["ndjson_rows"] += 0
            if not isinstance(rec, dict) or not rec.get("ok"):
                continue
            if rec.get("mode") not in (None, "screen"):
                continue
            if int(rec.get("objective_version", 11) or 11) != 11:
                continue
            terms = rec.get("terms") or {}
            if any(k in terms for k in ("fitness_id", "fit_raw", "speaker_value")):
                continue
            ob = {
                "terms": terms, "objective": rec.get("objective"),
                "objective_version": rec.get("objective_version", 11),
                "size_feasibility": rec.get("size_feasibility"),
                "design_hash": rec.get("design_hash"), "mesh_hash": rec.get("mesh_hash"),
                "solve_hash": rec.get("solve_hash"), "cached": rec.get("cached"),
                "mode": rec.get("mode"), "ok": rec.get("ok"), "error": rec.get("error"),
            }
            res = build_size_parity_row(
                ob, soft_penalty=soft, weights=brief.weights,
                params=brief.objective_params,
                product_limits_mm=policy.product_limits_mm,
                boundary_policy_id=policy.policy_id,
                brief_hash=brief_content_hash(cfg.brief),
                observation_id=f"{run.name}:{rec.get('design_hash')}")
            if not res.ok:
                counts["adapter_refused"] += 1
                refused[res.reason] = refused.get(res.reason, 0) + 1
                continue
            if not res.training_eligible:
                counts["excluded"] += 1
                for r in res.exclusion_reasons:
                    refused[r] = refused.get(r, 0) + 1
                continue
            dh = rec.get("design_hash")
            if dh in design_cache:
                x = design_cache[dh]
            else:
                meta = json.loads((run / "designs" / str(dh) / "design.json")
                                  .read_text(encoding="utf-8"))
                recipe = meta.get("generator")
                if not isinstance(recipe, dict) or not recipe:
                    refused["no_generator_recipe"] = refused.get("no_generator_recipe", 0) + 1
                    continue
                design = design_from_recipe(space, recipe, expected_design_hash=dh)
                x = projection.normalize_design(design, verify_round_trip=True)
                design_cache[dh] = x
            counts["adapter_ok"] += 1
            rows.append({
                "run_id": run.name, "physical_id": res.physical_id,
                "design_hash": dh, "mesh_hash": rec.get("mesh_hash"),
                "solve_hash": rec.get("solve_hash"), "created_utc": rec.get("created_utc"),
                "vector": x, "vector_digest": vector_digest(x),
                "acoustic_components": list(res.acoustic_components),
                "total": float(res.j_total_expected),
                "acoustic_j": float(res.acoustic_j),
                "size_cost": float(res.size_cost),
                "size_utilization": res.size_utilization,
                "width_mm": res.width_mm, "height_mm": res.height_mm,
                "depth_mm": res.depth_mm, "soft_penalty": soft,
            })
        manifests.append({
            "run": run.name, "config_name": metadata.get("config_name"),
            "config_sha": metadata.get("config_sha"), "family": metadata.get("family"),
            "objective_version": metadata.get("objective_version"),
            "brief_content_hash": brief_content_hash(cfg.brief),
            "fitness": str(getattr(cfg.search, "fitness", "") or ""),
            "soft_penalty": soft, "mode": metadata.get("mode"),
            "encoding_dim": len(projection.active_keys),
            "counts": counts,
            "search_ndjson_sha256": _sha256(ndjson),
            "config_sha256": _sha256(cfg_path),
        })
    unique, dd = dedupe_rows(rows)
    manifest = {
        "runs": manifests,
        "raw_rows": len(rows), "unique_rows": len(unique),
        "duplicates": dd["duplicates"], "conflicts": dd["conflicts"],
        "refusals": refused,
        "identity_fields": {
            "brief_content_hashes": sorted({m["brief_content_hash"] for m in manifests}),
            "fitness_ids": sorted({m["fitness"] for m in manifests}),
            "objective_versions": sorted({m["objective_version"] for m in manifests}),
            "encoding_dims": sorted({m["encoding_dim"] for m in manifests}),
        },
    }
    return unique, manifest


def run_cohort(name: str, run_dirs, *, seed: int = 0, sample_shape: int = 128,
               slate_size: int = 30, min_train: int = 40, n_slates: int = 3):
    t0 = time.perf_counter()
    rows, manifest = load_cohort(run_dirs)
    slates = make_slates(rows, slate_size=slate_size, min_train=min_train, n_slates=n_slates)
    slate_results = []
    for slate in slates:
        res = evaluate_slate(slate["train"], slate["test"], seed=seed,
                             sample_shape=sample_shape)
        res["slate_index"] = slate["slate_index"]
        res["train_index_range"] = [0, slate["n_train"] - 1]
        res["test_index_range"] = [slate["n_train"], slate["n_train"] + slate["n_test"] - 1]
        slate_results.append(res)
    agg = aggregate_results(slate_results)
    parity_ok = bool(all(s.get("scalar_fit_status") == "ok"
                         and s.get("composite_fit_status") == "ok"
                         for s in slate_results)
                     and manifest["conflicts"] == [])
    training_max = max((s.get("n_train", 0) for s in slate_results), default=0)
    decision = pilot_decision(slate_results, training_rows_max=training_max,
                              preregistered_tolerance=0.0,
                              fidelity_note=("exact same-fidelity archived screen slate; "
                                             "no mixed screen/verify fidelity"),
                              parity_ok=parity_ok)
    return {
        "name": name, "manifest": manifest, "slates": slate_results,
        "aggregate": agg, "pilot_decision": decision,
        "conservative_training_floor": CONSERVATIVE_TRAIN_ROWS,
        "load_and_run_s": time.perf_counter() - t0,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort", action="append", default=[],
                    help="NAME=run_dir[,run_dir...]")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--sample-shape", type=int, default=128)
    ap.add_argument("--slate-size", type=int, default=30)
    ap.add_argument("--min-train", type=int, default=40)
    ap.add_argument("--n-slates", type=int, default=3)
    args = ap.parse_args(argv)
    cohorts = []
    for spec in args.cohort:
        if "=" not in spec:
            raise SystemExit(f"--cohort must be NAME=run_dir[,run_dir]: {spec!r}")
        name, paths = spec.split("=", 1)
        run_dirs = [Path(p.strip()) for p in paths.split(",") if p.strip()]
        cohorts.append(run_cohort(name, run_dirs, seed=args.seed,
                                  sample_shape=args.sample_shape,
                                  slate_size=args.slate_size, min_train=args.min_train,
                                  n_slates=args.n_slates))
    report = {"schema": "metric-bo-offline-benchmark-run-v1", "seed": args.seed,
              "sample_shape": args.sample_shape, "cohorts": cohorts}
    text = json.dumps(report, indent=1, sort_keys=True, default=str)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    summary = [{
        "name": c["name"],
        "unique_rows": c["manifest"]["unique_rows"],
        "slates": len(c["slates"]),
        "pilot_status": c["pilot_decision"]["status"],
        "pilot_reasons": c["pilot_decision"].get("reasons"),
        "pilot_checks": c["pilot_decision"].get("checks"),
        "aggregate": c["aggregate"],
        "load_and_run_s": c["load_and_run_s"],
    } for c in cohorts]
    print(json.dumps(summary, indent=1, sort_keys=True, default=str))
    return 0 if all(c["slates"] for c in cohorts) else 1


if __name__ == "__main__":
    raise SystemExit(main())
