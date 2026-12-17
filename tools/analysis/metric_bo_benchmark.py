"""Offline benchmark C6/C7/C11 on archived cohorts (CPU only, bayes runtime).

Loads one or more archived screen runs as one cohort only after full compatible modelling
identity checks (active parameter ordering, encoding transform, bounds/re-encoding, family
implementation, brief, source, mounting, mesh/solve/grid identity, fidelity, fitness).
Chronology is explicit (created_utc sort); physical observations are deduplicated and
near-duplicate train/test leakage is filtered.  Read-only on ``runs/``; no solver call.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np

from hornlab_search.bo.metric_benchmark import (
    CONSERVATIVE_TRAIN_ROWS,
    aggregate_results,
    check_identity_group,
    dedupe_rows,
    evaluate_slate,
    make_slates,
    paired_regret_summary,
    pilot_decision,
    sort_chronologically,
    training_size_sensitivity,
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


def _canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False)


def _sha_obj(obj) -> str:
    return hashlib.sha256(_canon(obj).encode()).hexdigest()


def _context(run_dir):
    run = Path(run_dir)
    cfg_path = run / "config.yaml"
    ndjson = run / "search.ndjson"
    cfg = load_config(cfg_path)
    brief = brief_from_config(cfg_path)
    raw_b = brief.raw.get("brief") if isinstance(brief.raw.get("brief"), dict) else brief.raw
    soft = soft_penalty_block(raw_b)
    space = DesignSpace.from_config(cfg)
    projection = _task_encoding(space)
    metadata = json.loads((run / "run.json").read_text(encoding="utf-8"))
    try:
        bounds_payload = {str(k): {"lo": float(v.lo), "hi": float(v.hi),
                                   "log": bool(v.log), "search": bool(v.search)}
                          for k, v in sorted(space.bounds.items())}
    except Exception:
        bounds_payload = {}
    try:
        mesh_hash = cfg_mod_mesh_spec(cfg)
        solve_hash = cfg_mod_solve_spec(cfg)
    except Exception:
        mesh_hash, solve_hash = "", ""
    identity = {
        "brief_content_hash": brief_content_hash(cfg.brief),
        "objective_version": int(cfg.objective_version),
        "fitness_id": str(getattr(cfg.search, "fitness", "") or ""),
        "source": str(metadata.get("backend") or ""),
        "mounting": _canon(getattr(cfg, "mounting", None)),
        "family": str(metadata.get("family") or ""),
        "family_implementation": _sha_obj({
            "family": metadata.get("family"), "generator": getattr(cfg, "generator", None),
            "space": type(space).__name__, "recipe": metadata.get("generator")}),
        "active_keys": list(getattr(projection, "active_keys", ())),
        "encoding_transform": _sha_obj({
            "class": type(projection).__name__,
            "full_keys": list(getattr(projection, "full_keys", ()) or ()),
            "fixed_values": getattr(projection, "fixed_values", None),
            "n": len(getattr(projection, "active_keys", ()) or ()),
            "transform": getattr(projection, "transform_identity", None)}),
        "bounds_identity": _sha_obj(bounds_payload),
        "bounds": bounds_payload,
        "soft_penalty": soft,
        "mesh_spec_hash": mesh_hash, "solve_spec_hash": solve_hash,
        "grid_signature": _sha_obj({"target_raw": getattr(cfg, "target_raw", None),
                                     "objective_params": getattr(cfg, "objective_params", None)}),
        "fidelity": str(metadata.get("mode") or "screen"),
        "mode": str(metadata.get("mode") or ""),
        "library_pins": _sha_obj(metadata.get("lib_shas") or {}),
    }
    return {"run": run, "cfg": cfg, "cfg_path": cfg_path, "ndjson": ndjson, "brief": brief,
            "soft": soft, "policy": envelope_policy(cfg.brief), "space": space,
            "projection": projection, "metadata": metadata, "identity": identity}


def cfg_mod_mesh_spec(cfg):
    import hornlab_search.config as config_mod
    return config_mod.mesh_spec("screen", cfg).hash()


def cfg_mod_solve_spec(cfg):
    import hornlab_search.config as config_mod
    return config_mod.solve_spec("screen", cfg).hash()


def _encode(ctx, meta, dh, target_projection):
    recipe = meta.get("generator")
    if not isinstance(recipe, dict) or not recipe:
        return None, "no_generator_recipe"
    design = design_from_recipe(ctx["space"], recipe, expected_design_hash=dh)
    x = target_projection.normalize_design(design, verify_round_trip=True)
    return x, None


def load_cohort(run_dirs, *, allow_reencode_bounds: bool = True):
    contexts = [_context(r) for r in run_dirs]
    identities = [c["identity"] for c in contexts]
    identity_check = check_identity_group(identities, allow_reencode_bounds=allow_reencode_bounds)
    if not identity_check["compatible"]:
        return [], {
            "runs": [], "raw_rows": 0, "unique_rows": 0, "duplicates": [],
            "conflicts": [], "refusals": {"modeling_identity_mismatch": 1},
            "identity_check": identity_check,
            "identity_fields": {
                "brief_content_hashes": sorted({i["brief_content_hash"] for i in identities}),
                "fitness_ids": sorted({i["fitness_id"] for i in identities}),
                "objective_versions": sorted({i["objective_version"] for i in identities}),
                "encoding_dims": sorted({len(i["active_keys"]) for i in identities}),
            },
        }
    anchor_projection = contexts[0]["projection"]
    reencode = bool(identity_check.get("reencode_required"))
    rows, refused, manifests = [], {}, []
    for ctx in contexts:
        run = ctx["run"]
        cfg, brief, soft, policy = ctx["cfg"], ctx["brief"], ctx["soft"], ctx["policy"]
        target_projection = anchor_projection if reencode else ctx["projection"]
        design_cache: dict[str, np.ndarray] = {}
        lines = ctx["ndjson"].read_text(encoding="utf-8", errors="replace").splitlines()
        counts = {"ndjson_rows": len(lines), "adapter_ok": 0, "adapter_refused": 0,
                  "excluded": 0, "reencoded": 0}
        for line in lines:
            try:
                rec = json.loads(line)
            except Exception:
                continue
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
                try:
                    x, err = _encode(ctx, meta, dh, target_projection)
                except Exception as exc:  # noqa: BLE001
                    x, err = None, f"encode_error:{type(exc).__name__}"
                if err:
                    refused[err] = refused.get(err, 0) + 1
                    continue
                if reencode and not np.allclose(
                        target_projection.normalize_design(
                            design_from_recipe(ctx["space"], meta["generator"],
                                               expected_design_hash=dh),
                            verify_round_trip=True), x, atol=1e-12):
                    refused["reencode_roundtrip_failed"] = (
                        refused.get("reencode_roundtrip_failed", 0) + 1)
                    continue
                design_cache[dh] = x
            counts["adapter_ok"] += 1
            if reencode and ctx is not contexts[0]:
                counts["reencoded"] += 1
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
            "run": run.name, "config_name": ctx["metadata"].get("config_name"),
            "config_sha": ctx["metadata"].get("config_sha"),
            "family": ctx["metadata"].get("family"),
            "objective_version": ctx["metadata"].get("objective_version"),
            "brief_content_hash": brief_content_hash(cfg.brief),
            "fitness": str(getattr(cfg.search, "fitness", "") or ""),
            "soft_penalty": soft, "mode": ctx["metadata"].get("mode"),
            "encoding_dim": len(target_projection.active_keys),
            "identity": {k: v for k, v in ctx["identity"].items() if k != "bounds"},
            "counts": counts,
            "search_ndjson_sha256": _sha256(ctx["ndjson"]),
            "config_sha256": _sha256(ctx["cfg_path"]),
        })
    unique, dd = dedupe_rows(rows)
    try:
        unique = sort_chronologically(unique)
        chronology_ok = True
    except ValueError as exc:
        chronology_ok = False
        refused["chronology_invalid"] = refused.get("chronology_invalid", 0) + 1
    manifest = {
        "runs": manifests,
        "raw_rows": len(rows), "unique_rows": len(unique),
        "duplicates": dd["duplicates"], "conflicts": dd["conflicts"],
        "refusals": refused,
        "identity_check": identity_check,
        "reencode_applied": reencode,
        "chronology_validated": chronology_ok,
        "identity_fields": {
            "brief_content_hashes": sorted({m["brief_content_hash"] for m in manifests}),
            "fitness_ids": sorted({m["fitness"] for m in manifests}),
            "objective_versions": sorted({m["objective_version"] for m in manifests}),
            "encoding_dims": sorted({m["encoding_dim"] for m in manifests}),
        },
    }
    return unique, manifest


def run_cohort(name: str, run_dirs, *, seed: int = 0, sample_shape: int = 128,
               slate_size: int = 30, min_train: int = 40, n_slates: int = 3,
               train_sizes: list[int] | None = None, allow_reencode_bounds: bool = True):
    t0 = time.perf_counter()
    rows, manifest = load_cohort(run_dirs, allow_reencode_bounds=allow_reencode_bounds)
    if not rows:
        decision = pilot_decision([], training_rows_max=0, parity_ok=False,
                                  independent_runs=len(run_dirs))
        decision["reasons"] = list(decision.get("reasons") or []) + [
            f"cohort_unavailable:{manifest.get('identity_check', {}).get('reason', 'no_rows')}"]
        return {"name": name, "manifest": manifest, "slates": [], "aggregate": {},
                "pilot_decision": decision,
                "conservative_training_floor": CONSERVATIVE_TRAIN_ROWS,
                "load_and_run_s": time.perf_counter() - t0}
    slates = make_slates(rows, slate_size=slate_size, min_train=min_train, n_slates=n_slates)
    slate_results = []
    for slate in slates:
        res = evaluate_slate(slate["train"], slate["test"], seed=seed,
                             sample_shape=sample_shape)
        res["slate_index"] = slate["slate_index"]
        res["n_train"] = slate["n_train"]
        res["leakage_removed"] = slate["leakage_removed"]
        res["chronology"] = slate["chronology"]
        slate_results.append(res)
    agg = aggregate_results(slate_results)
    parity_ok = bool(all(s.get("scalar_fit_status") == "ok"
                         and s.get("composite_fit_status") == "ok"
                         for s in slate_results)
                     and manifest["conflicts"] == []
                     and manifest.get("chronology_validated", False))
    training_max = max((s.get("n_train", 0) for s in slate_results), default=0)
    decision = pilot_decision(
        slate_results, training_rows_max=training_max, preregistered_tolerance=0.0,
        fidelity_note="exact same-fidelity archived screen slate; no mixed screen/verify",
        parity_ok=parity_ok, independent_runs=len({r["run_id"] for r in rows}),
        study_kind="exploratory_training_size_sensitivity")
    sensitivity = None
    if train_sizes:
        by_train = {}
        for n_train in train_sizes:
            n_test = min(slate_size, max(1, len(rows) - n_train))
            if len(rows) - n_train < 2:
                continue
            train = rows[:n_train]
            test_raw = rows[n_train:n_train + n_test]
            from hornlab_search.bo.metric_benchmark import filter_near_duplicates
            test, _ = filter_near_duplicates(train, test_raw)
            if not test:
                continue
            by_train[n_train] = [evaluate_slate(train, test, seed=seed,
                                                sample_shape=sample_shape)]
        sensitivity = training_size_sensitivity(by_train)
    return {
        "name": name, "manifest": manifest, "slates": slate_results,
        "aggregate": agg, "pilot_decision": decision,
        "training_size_sensitivity": sensitivity,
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
    ap.add_argument("--train-sizes", default="",
                    help="comma-separated exploratory train sizes, e.g. 40,70,100,150")
    ap.add_argument("--no-reencode-bounds", action="store_true")
    args = ap.parse_args(argv)
    sizes = [int(x) for x in args.train_sizes.split(",") if x.strip()]
    cohorts = []
    for spec in args.cohort:
        if "=" not in spec:
            raise SystemExit(f"--cohort must be NAME=run_dir[,run_dir]: {spec!r}")
        name, paths = spec.split("=", 1)
        run_dirs = [Path(p.strip()) for p in paths.split(",") if p.strip()]
        cohorts.append(run_cohort(
            name, run_dirs, seed=args.seed, sample_shape=args.sample_shape,
            slate_size=args.slate_size, min_train=args.min_train, n_slates=args.n_slates,
            train_sizes=sizes, allow_reencode_bounds=not args.no_reencode_bounds))
    report = {"schema": "metric-bo-offline-benchmark-run-v2", "seed": args.seed,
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
        "validation_level": c["pilot_decision"].get("validation_level"),
        "paired_regret": c["pilot_decision"].get("paired_regret"),
        "aggregate": c["aggregate"],
        "load_and_run_s": c["load_and_run_s"],
    } for c in cohorts]
    print(json.dumps(summary, indent=1, sort_keys=True, default=str))
    return 0 if all(c["slates"] for c in cohorts) else 1


if __name__ == "__main__":
    raise SystemExit(main())
