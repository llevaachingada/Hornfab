r"""Leave-one-run-out offline validation: metric-composite GP vs scalar-J GP on a prepared cohort.

Generalizes runs/v11_bo_day_planning/acquisition_confirmation_2026-11-23 (Fold-only constants) to any
v11 cohort built by ``tools.analysis.study_cohort`` (including a B1 multi-config pool). Every row goes
through the canonical read-only intake path: stored terms from the dataset shard line (never re-scored),
``extract_contributions`` component parity, the task's own ``_historical_design`` recipe recovery with a
design-hash round trip, and ``ActiveProjection.normalize_design(verify_round_trip=True)``. Identity
(task, brief, score, mesh, grid, dependency, backend, fidelity) is read from each row's catalog entry and
must be single-valued across the cohort (refused otherwise, never mixed).

For each run (CMA seed) R: train on all other runs, evaluate on R's rows that share no geometry or
near-duplicate x with training. Reports per fold and pooled: MAE/RMSE/Spearman/top-decile recall/95 %
latent coverage for J (scalar GP and metric composite), and per-component 95 % coverage + Spearman for
the metric model. No acquisition, no solver, no writes outside --out.

Run with the BoTorch interpreter:
    ..\oc-wt\bo-study\bayes-venv\Scripts\python.exe -B -m tools.analysis.metric_bo_loro \
        --cohort runs/dt_bo_cohorts_2026-11-30/a2v2 --config <anchor.yaml> --out <dir>
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[2]
IDENTITY_KEYS = ("task_identity", "brief_hash", "score_identity", "mesh_hash", "grid_hash",
                 "dependency_hash", "backend", "fidelity")
NEAR_DUP_TOL = 1e-6


def load(cohort: Path, config: Path):
    from hornlab_search.bo.encoding import ActiveProjection
    from hornlab_search.bo.metric_contracts import MetricTrainingCandidate, parity_tolerance
    from hornlab_search.bo.metric_training import bounds_identity, extract_contributions
    from hornlab_search.config import load_config
    from hornlab_search.design.space import DesignSpace
    from hornlab_search.objective.replay import brief_from_config
    from hornlab_search.studies.metric_intake import _historical_design

    cfg, brief = load_config(config), brief_from_config(config)
    if int(cfg.objective_version) != 11:
        raise SystemExit("metric composite validation is defined for objective v11 only")
    space = DesignSpace.from_config(cfg)
    proj = ActiveProjection.from_space(space)
    with (cohort / "catalog.csv").open(newline="") as h:
        catalog = {(int(r["shard_index"]), int(r["row"])): r for r in csv.DictReader(h)}
    payload = json.loads((cohort / "offline_scores.json").read_text())
    shards: dict[int, list[str]] = {}
    ident = None
    cands, refused = [], []
    for row in payload["rows"]:
        s, i = int(row["shard"]), int(row["row"])
        if s not in shards:
            shards[s] = (ROOT / "dataset" / f"shard-{s:04d}.jsonl").read_text(encoding="utf-8").splitlines()
        meta = json.loads(shards[s][i])
        entry = catalog[s, i]
        this = {k: entry[k] for k in IDENTITY_KEYS}
        ident = ident or this
        if this != ident:
            raise SystemExit(f"identity mismatch at {s}:{i}: {this} != {ident}")
        c = extract_contributions(meta["terms"], objective_version=11, weights=brief.weights,
                                  params=brief.objective_params)
        j = float(meta["objective"])
        if c.status != "ok" or c.j_reconstructed is None or abs(j - float(c.j_reconstructed)) > parity_tolerance(j):
            refused.append(dict(shard=s, row=i, reason=f"component parity: {c.status}"))
            continue
        try:
            design = _historical_design(space, meta, f"{s}:{i}", {})
            if design.hash() != meta["design_hash"]:
                raise ValueError("design hash round trip")
            x = proj.normalize_design(design, verify_round_trip=True)
        except Exception as exc:  # noqa: BLE001 - recorded refusal
            refused.append(dict(shard=s, row=i, reason=f"recipe: {exc}"))
            continue
        oid = entry["physical_solve_id"]
        cands.append(MetricTrainingCandidate(
            observation_id=oid, x=x, J=j, objective_version=11, physical_id=oid,
            solve_id=meta["solve_hash"], design_hash=meta["design_hash"], geometry_hash=meta["design_hash"],
            task_identity=ident["task_identity"], brief_hash=ident["brief_hash"],
            score_hash=ident["score_identity"], mesh_hash=ident["mesh_hash"], grid_hash=ident["grid_hash"],
            dependency_hash=ident["dependency_hash"], backend=ident["backend"], fidelity=ident["fidelity"],
            active_keys=tuple(proj.active_keys), bounds_hash=bounds_identity(proj),
            components=c.components, component_names=c.component_names, cd_status=c.cd_status,
            quality_flags=c.quality_flags,
            source=dict(run_id=meta["run_id"], created_utc=meta["created_utc"], shard=s, row=i,
                        config_name=entry["config_name"])))
    return cands, refused, proj, ident


def dedup(cands):
    seen, xs, out = set(), [], []
    for c in sorted(cands, key=lambda c: (c.source["created_utc"], c.observation_id)):
        if c.geometry_hash in seen or (xs and np.any(np.max(np.abs(np.vstack(xs) - c.x), axis=1) <= NEAR_DUP_TOL)):
            continue
        seen.add(c.geometry_hash); xs.append(c.x); out.append(c)
    return out


def summarize(y, mean, sd):
    n = len(y); k = max(1, int(np.ceil(n / 10)))
    a = set(np.argsort(y, kind="stable")[:k]); p = set(np.argsort(mean, kind="stable")[:k])
    return dict(n=n, mae=float(np.abs(mean - y).mean()), rmse=float(np.sqrt(np.mean((mean - y) ** 2))),
                spearman=float(spearmanr(mean, y).statistic) if n > 2 else None,
                top_decile_recall=len(a & p) / k, bias=float(np.mean(mean - y)),
                cov95=float(np.mean(np.abs(mean - y) <= 1.96 * sd)),
                best_in_pred_topk=float(np.min(y[list(p)])), best=float(y.min()))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort", type=Path, required=True)
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    from hornlab_search.bo.data import TrainingObservation, build_training_set
    from hornlab_search.bo.metric_model import fit_metric_model, predict_metric_components
    from hornlab_search.bo.metric_training import build_metric_training_artifact, select_metric_training_observations
    from hornlab_search.bo.model import fit_model, predict_j

    cands, refused, proj, ident = load(a.cohort, a.config)
    cands = dedup(cands)
    runs = sorted({c.source["run_id"] for c in cands})
    print(f"{len(cands)} unique admitted rows, {len(refused)} refused, {len(runs)} runs; identity {ident}")
    folds, pooled = [], {"y": [], "s_m": [], "s_s": [], "m_m": [], "m_s": [], "c_true": [], "c_m": [], "c_s": []}
    names = None
    for held in runs:
        train = [c for c in cands if c.source["run_id"] != held]
        tgeo = {c.geometry_hash for c in train}; tx = np.vstack([c.x for c in train])
        test = [c for c in cands if c.source["run_id"] == held and c.geometry_hash not in tgeo
                and not np.any(np.max(np.abs(tx - c.x), axis=1) <= NEAR_DUP_TOL)]
        t0 = perf_counter()
        sel = select_metric_training_observations(train, encoding=proj)
        art = build_metric_training_artifact(sel, identity_metadata={
            "task_identity": ident["task_identity"], "brief_hash": ident["brief_hash"],
            "score_hash": ident["score_identity"], "mesh_hash": ident["mesh_hash"], "grid_hash": ident["grid_hash"],
            "dependency_hash": ident["dependency_hash"], "backend": ident["backend"], "fidelity": ident["fidelity"],
            "objective_version": 11, "encoding": proj}, require_identity=True)
        if not art.ok:
            raise SystemExit(f"artifact refused: {art.reasons}")
        scalar_ts = build_training_set([TrainingObservation(c.observation_id, c.x, c.J, geometry_hash=c.geometry_hash)
                                        for c in train], encoding=proj)
        sm = fit_model(scalar_ts, seed=a.seed); mm = fit_metric_model(art, seed=a.seed)
        if not (sm.ok and mm.ok):
            raise SystemExit(f"fit failed: {sm.reason} {mm.reason}")
        X = np.vstack([c.x for c in test]); y = np.array([c.J for c in test])
        sp = predict_j(sm, X); mp = predict_metric_components(mm, X)
        s_m, s_s = np.ravel(sp.j_mean), np.ravel(sp.y_sd)
        m_m, m_s = np.ravel(mp.j_mean), np.ravel(mp.j_sd)
        names = list(art.component_names)
        ct = np.vstack([c.components for c in test]); cm = np.asarray(mp.component_mean); cs = np.asarray(mp.component_sd)
        fold = dict(held_run=held, train_n=len(train), test_n=len(test), fit_s=perf_counter() - t0,
                    scalar=summarize(y, s_m, s_s), metric=summarize(y, m_m, m_s),
                    component_cov95={n: float(np.mean(np.abs(cm[:, k] - ct[:, k]) <= 1.96 * cs[:, k])) for k, n in enumerate(names)},
                    component_spearman={n: (float(spearmanr(cm[:, k], ct[:, k]).statistic) if np.ptp(ct[:, k]) > 0 else None)
                                        for k, n in enumerate(names)})
        folds.append(fold)
        for key, v in (("y", y), ("s_m", s_m), ("s_s", s_s), ("m_m", m_m), ("m_s", m_s), ("c_true", ct), ("c_m", cm), ("c_s", cs)):
            pooled[key].append(v)
        print(f"held {held}: n_test {len(test)} | scalar rho {fold['scalar']['spearman']:.3f} mae {fold['scalar']['mae']:.3f} "
              f"cov {fold['scalar']['cov95']:.2f} | metric rho {fold['metric']['spearman']:.3f} mae {fold['metric']['mae']:.3f} "
              f"cov {fold['metric']['cov95']:.2f} | best-in-pred-top10% S {fold['scalar']['best_in_pred_topk']:.3f} "
              f"M {fold['metric']['best_in_pred_topk']:.3f} (best {fold['metric']['best']:.3f})", flush=True)
    P = {k: np.concatenate(v) if k in ("y", "s_m", "s_s", "m_m", "m_s") else np.vstack(v) for k, v in pooled.items()}
    out = dict(cohort=a.cohort.as_posix(), config=a.config.as_posix(), identity=ident, n_admitted=len(cands),
               refused=refused, runs=runs, folds=folds,
               pooled=dict(scalar=summarize(P["y"], P["s_m"], P["s_s"]), metric=summarize(P["y"], P["m_m"], P["m_s"]),
                           component_cov95={n: float(np.mean(np.abs(P["c_m"][:, k] - P["c_true"][:, k]) <= 1.96 * P["c_s"][:, k]))
                                            for k, n in enumerate(names)}),
               note="LORO by CMA run: each fold's test rows are a different seed's trajectory (distribution shift "
                    "by design). Selection-biased CMA data; not a random holdout.")
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "loro.json").write_text(json.dumps(out, indent=1, default=float))
    print("POOLED scalar", json.dumps(out["pooled"]["scalar"]))
    print("POOLED metric", json.dumps(out["pooled"]["metric"]))
    print("POOLED component cov95", json.dumps(out["pooled"]["component_cov95"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
