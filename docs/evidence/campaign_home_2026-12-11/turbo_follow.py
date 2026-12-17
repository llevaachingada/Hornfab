"""Campaign-only adapter for fresh CMA data, the benchmark TuRBO arm and verify meshes.

W1 here is the canonical raw-cut measurement (``metrics.home_measurement`` /
``HOME_POLICY_V1``), never the legacy Explorer 880/1568 Hz ``metrics.bw_*`` fields. Run dirs are
pinned by ``--run-dir``; the old ``--cma <name>`` newest-by-name lookup is refused. F
(``home_w1_v1``) and native J (``J_v*``/``terms.J_v11``) stay separate. Counts, gain and picks are
only compared inside one like-for-like brief/source/fidelity cohort. A row with no readable
response or an unsupported W1 measurement is reported as unsupported, never silently dropped.

Warm GP rows come only from ``hornlab_search.bo.cohort.admit_observations(...).to_dict()``: the
strict identity/durability admission and locked fit gate. If admission or its fit is not ``ok``,
the action writes a typed ``held`` receipt and returns before any GP run. Admitted ``x`` is used
as-is with its ``coordinate_status``; reconstructed or unverified coordinates are approximate,
never an exact GP trajectory. No failure penalty is added and no cohort is pooled across pins.

The benchmark call site stays narrow: ``tools/analysis/optimizer_benchmark.Problem`` still names
its GP target ``J``. For a ``home_w1_v1`` run that value is the run's search objective F; the
admission identity pins ``fitness=home_w1_v1`` and native J stays in the run/source rows, not in
the warm GP row. The parallel TuRBO cohort repair owns ``bo/**``; this adapter does not edit it.

    .venv\\Scripts\\python.exe docs/evidence/campaign_home_2026-12-11/turbo_follow.py \\
        turbo --night campaign_home_2026-12-11_p2 --family narrow \\
        --run-dir runs/<exact-screen-run> --dry-run
"""

import argparse
import json
import math
import os
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # docs/evidence/<campaign>/turbo_follow.py
sys.path.insert(0, str(ROOT))
from hornlab_search.config import load_config
from hornlab_search.design.space import DesignSpace
from hornlab_search.bo.cohort import admit_observations
from hornlab_search.metrics import home_measurement as hm
from hornlab_search.objective.replay import brief_content_hash
from hornlab_search.search import rundir
from hornlab_search.search.campaign_size_policy import require_constant_angle, require_new_campaign
from hornlab_search.search.gpulock import GpuBusyError, gpu_lock
from tools.analysis import optimizer_benchmark as bench

BUDGET = 100
MIN_GAIN = 0.5
ROUNDING_EPSILON = 1e-9
FITNESS_ID_HOME = "home_w1_v1"


def ndjson(path):
    with Path(path).open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def _finite(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def _read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _npz_meta(loaded) -> dict:
    try:
        meta = loaded["meta"]
        meta = meta.item() if hasattr(meta, "item") else meta
    except (KeyError, ValueError, TypeError):
        return {}
    if isinstance(meta, str):
        try:
            meta = json.loads(meta)
        except ValueError:
            return {}
    return meta if isinstance(meta, dict) else {}


def _response_path(run: Path, design_hash: str):
    candidates = [Path(run) / "designs" / design_hash / "response.npz",
                  Path(run) / design_hash / "response.npz"]
    hits = [path for path in candidates if path.is_file()]
    if not hits:
        return None, f"no response.npz for design {design_hash}"
    if len(hits) > 1:
        return None, f"ambiguous response.npz for design {design_hash}"
    return hits[0], None


def size_of(row: dict) -> dict:
    """Exact solved-mesh extents from the row's own size_feasibility; unknown is typed."""
    out = {"size_mm": None, "size_status": "unknown", "size_class": "unknown",
           "size_reason": None, "surface_identity": None}
    size = row.get("size_feasibility")
    if not isinstance(size, dict):
        out["size_reason"] = "row has no size_feasibility"
        return out
    if size.get("status") != "mesh_measured":
        out["size_reason"] = f"status {size.get('status')!r}, not 'mesh_measured'"
        return out
    identity = size.get("surface_identity")
    if not isinstance(identity, dict) or identity.get("design_hash") != row.get("design_hash"):
        out["size_reason"] = "surface_identity missing or does not match row.design_hash"
        return out
    dims = [_finite(size.get(key)) for key in ("width_mm", "height_mm", "depth_mm")]
    if any(value is None or value <= 0.0 for value in dims):
        out["size_reason"] = f"dimensions absent/non-finite: {dims}"
        return out
    out.update(size_mm=dims, size_status="mesh_measured", surface_identity=identity)
    width = float(dims[0])
    out["size_class"] = ("<=400" if width <= 400 + ROUNDING_EPSILON else
                         "<=420" if width <= 420 + ROUNDING_EPSILON else ">420")
    return out


def score_of(row: dict) -> dict:
    terms = row.get("terms") if isinstance(row.get("terms"), dict) else {}
    objective = _finite(row.get("objective"))
    fitness_id = terms.get("fitness_id")
    version = row.get("objective_version")
    if fitness_id == FITNESS_ID_HOME:
        return {"F": objective, "J": _finite(terms.get("J_v11")),
                "label": "F", "fitness_id": FITNESS_ID_HOME,
                "search_value": objective}
    return {"F": None, "J": objective,
            "label": f"J_v{version}" if version is not None else "J",
            "fitness_id": None, "search_value": objective}


def fit_support(row: dict) -> dict:
    terms = row.get("terms") if isinstance(row.get("terms"), dict) else {}
    load = terms.get("fit_load_status")
    size = terms.get("fit_size_status")
    load = None if load is None else str(load)
    size = None if size is None else str(size)
    ok = all(value is None or value == hm.STATUS_VALID for value in (load, size))
    return {"fit_load_status": load, "fit_size_status": size, "fit_support_ok": ok}


def _source_of(cfg: dict, response_meta: dict) -> str:
    source = cfg.get("source") if isinstance(cfg, dict) else None
    if isinstance(source, dict):
        source = source.get("profile") or source.get("name") or source.get("type")
    if source:
        return str(source)
    for key in ("source_motion", "source_profile", "source"):
        if response_meta.get(key):
            return str(response_meta[key])
    return "unknown"


def measure(row, run: Path) -> dict:
    """Canonical W1 on the raw connected signed cuts of one row, with typed support."""
    run = Path(run)
    design = str(row.get("design_hash") or "")
    out = {"design": design, "n": row.get("n"), "status": "unsupported", "reason": "",
           "worst_rms_deg": None, "symmetric_rms_deg": None,
           "h_mean_deg": None, "h_rms_deg": None, "h_miss_deg": None,
           "v_mean_deg": None, "v_rms_deg": None, "v_miss_deg": None,
           "n_freqs": 0, "response_meta": {}, "size_mm": None,
           "size_status": "unknown", "size_class": "unknown", "size_reason": None,
           "surface_identity": None, "F": None, "J": None, "label": "J",
           "fitness_id": None, "search_value": None,
           "mesh_hash": row.get("mesh_hash"), "solve_hash": row.get("solve_hash"),
           "objective_version": row.get("objective_version"),
           "family": row.get("family"), "params": row.get("params"),
           "fit_load_status": None, "fit_size_status": None, "fit_support_ok": True,
           "source": "unknown", "fidelity": "unknown", "eligible": False,
           "measurement_status": None}
    if not design:
        out["reason"] = "row has no design_hash"
        return out
    size = size_of(row)
    out.update(size)
    score = score_of(row)
    out.update(score)
    support = fit_support(row)
    out.update(support)
    npz, reason = _response_path(run, design)
    if npz is None:
        out["reason"] = reason or "no response.npz"
        return out
    try:
        z = np.load(npz)
        freqs = z["freqs_hz"]
        measurement = hm.measure_home(
            h_freqs_hz=freqs, h_angles_deg=z["h_angles_deg"], h_spl_db=z["spl_h_db"],
            v_freqs_hz=freqs, v_angles_deg=z["v_angles_deg"], v_spl_db=z["spl_v_db"],
            policy=hm.HOME_POLICY_V1,
        )
        key = hm.measurement_order_key(measurement)
        meta = _npz_meta(z)
    except Exception as exc:  # noqa: BLE001 - typed unsupported, never a fabricated value
        out["reason"] = f"response unreadable: {type(exc).__name__}: {exc}"
        return out
    out.update({
        "worst_rms_deg": _finite(key.worst_plane_rms_deg),
        "symmetric_rms_deg": _finite(key.symmetric_rms_deg),
        "h_mean_deg": _finite(measurement.h.mean.value),
        "h_rms_deg": _finite(measurement.h.rms.value),
        "h_miss_deg": _finite(measurement.h.miss.value),
        "v_mean_deg": _finite(measurement.v.mean.value),
        "v_rms_deg": _finite(measurement.v.rms.value),
        "v_miss_deg": _finite(measurement.v.miss.value),
        "n_freqs": int(np.asarray(freqs).size),
        "response_meta": meta,
        "measurement_status": measurement.status,
        "measurement_reason": measurement.reason,
        "source": _source_of({}, meta),
        "fidelity": f"{row.get('mode')}/{row.get('backend')}/n{int(np.asarray(freqs).size)}"
                    f"/mesh{row.get('mesh_hash') or '?'}",
    })
    reasons = []
    if key.status != hm.STATUS_VALID:
        reasons.append(key.reason or measurement.reason or "W1 order key is not valid")
    if out["h_mean_deg"] is None or out["v_mean_deg"] is None:
        reasons.append("W1 mean missing")
    else:
        if not 75.0 <= float(out["h_mean_deg"]) <= 85.0:
            reasons.append("H mean outside 75-85")
        if not 45.0 <= float(out["v_mean_deg"]) <= 55.0:
            reasons.append("V mean outside 45-55")
    if not support["fit_support_ok"]:
        reasons.append("fit support not valid")
    if reasons:
        out["status"] = "ineligible"
        out["reason"] = "; ".join(reasons)
        return out
    out["status"] = "eligible"
    out["eligible"] = True
    return out


def rank(record: dict):
    return (record["worst_rms_deg"],
            record["symmetric_rms_deg"] if record["symmetric_rms_deg"] is not None
            else float("inf"),
            record["design"], record.get("n") if isinstance(record.get("n"), int) else 1 << 30)


def _cohort_identity(meta: dict, cfg: dict, measured: list[dict]) -> dict:
    brief = (meta.get("config") or {}).get("brief") if isinstance(meta, dict) else None
    brief_hash = None
    brief_name = "?"
    brief_reason = None
    if isinstance(brief, dict):
        brief_name = brief.get("name") or "?"
        try:
            brief_hash = brief_content_hash(brief)
        except Exception as exc:  # noqa: BLE001
            brief_reason = f"canonical brief hash failed: {type(exc).__name__}: {exc}"
    sources = {item["source"] for item in measured}
    fidelities = {item["fidelity"] for item in measured}
    labels = {item["label"] for item in measured}
    return {"brief_content_hash": brief_hash, "brief_name": brief_name,
            "brief_reason": brief_reason,
            "sources": sorted(sources), "fidelities": sorted(fidelities),
            "score_labels": sorted(labels),
            "mixed": (len(sources) > 1 or len(fidelities) > 1 or len(labels) > 1),
            "reason": ("mixed source/fidelity/score identity; not like-for-like"
                       if (len(sources) > 1 or len(fidelities) > 1 or len(labels) > 1)
                       else "")}


def free_dimension(cfg, space) -> int:
    """The CMA/TuRBO vector dimension: searched keys minus ``search.links`` (no solver import)."""
    from hornlab_search.search import links as links_mod
    reduced, _linked = links_mod.reduce_space(space, cfg)
    return len(list(reduced.keys()))


def cohort(run: Path, cfg, space, *, admit: bool = False,
           admit_fit: bool = True) -> tuple[list[dict], dict[str, dict], dict]:
    """Measured rows and the unique W1-eligible round trips for one pinned run dir."""
    run = Path(run)
    meta = _read_json(run / "run.json", {}) or {}
    if meta.get("config_sha") != rundir.config_sha(cfg.raw) or meta.get("mode") != "screen":
        raise ValueError(f"CMA run has a different resolved config/fidelity: {run}")
    saved: list[dict] = []
    rows: dict[str, dict] = {}
    rejected: list[dict] = []
    physical_by_design: dict[str, set[tuple]] = {}
    seen_physical: set[tuple] = set()
    physical_duplicates = 0
    for raw in ndjson(run / "search.ndjson"):
        if not raw.get("ok"):
            rejected.append({"design": raw.get("design_hash"), "n": raw.get("n"),
                             "reason": f"row not ok: {raw.get('kind') or raw.get('error')}"})
            continue
        physical = (str(raw.get("design_hash")), str(raw.get("mesh_hash")),
                    str(raw.get("solve_hash")), str(raw.get("backend")),
                    str(raw.get("mode")))
        if physical in seen_physical:
            physical_duplicates += 1
            continue
        seen_physical.add(physical)
        physical_by_design.setdefault(str(raw.get("design_hash")), set()).add(physical)
        measured = measure(raw, run)
        measured["source"] = _source_of(
            (meta.get("config") if isinstance(meta.get("config"), dict) else {}),
            measured.get("response_meta") or {})
        measured["observation_id"] = (
            f"{run.name}:{measured.get('n')}:{measured.get('design')}:"
            f"{measured.get('mesh_hash')}:{measured.get('solve_hash')}")
        if measured.get("search_value") is None:
            measured["status"] = "ineligible"
            measured["reason"] = (measured.get("reason") or "") + \
                ("; " if measured.get("reason") else "") + "search objective is not finite"
            measured["eligible"] = False
        saved.append(measured)
        if not measured["eligible"]:
            rejected.append({"design": measured["design"], "n": measured["n"],
                             "reason": measured["reason"] or measured["status"]})
            continue
        key = measured["design"]
        existing = rows.get(key)
        if existing is None or rank(measured) < rank(existing):
            rows[key] = measured
    design_conflicts = {design: sorted(values)
                        for design, values in physical_by_design.items() if len(values) > 1}
    for design in design_conflicts:
        rows.pop(design, None)
        rejected.append({"design": design,
                         "reason": "multiple physical identities for one design hash; "
                                   "excluded from training"})
    measured_for_identity = [item for item in saved
                             if item.get("measurement_status") is not None]
    info = _cohort_identity(meta, cfg, measured_for_identity or saved)
    if admit:
        eligible_ids = {item["observation_id"] for item in saved if item["eligible"]}
        admission_rows = []
        for item in measured_for_identity:
            row = {
                "observation_id": item["observation_id"],
                "design": {"family": item.get("family"), "params": item.get("params")},
                "design_hash": item["design"],
                "mesh_hash": item.get("mesh_hash"),
                "solve_hash": item.get("solve_hash"),
                "source": item.get("source"),
                "fidelity": item.get("fidelity"),
                "brief_content_hash": info.get("brief_content_hash"),
                "objective_version": item.get("objective_version"),
                "J": item.get("search_value"),
                "x_exact": False,
            }
            if item.get("fitness_id"):
                row["fitness"] = item["fitness_id"]
            admission_rows.append(row)
        admission = admit_observations(
            admission_rows, d=free_dimension(cfg, space), space=space,
            objective_version=meta.get("objective_version"), min_rows=BUDGET,
            seed=getattr(getattr(cfg, "search", None), "seed", 0), fit=admit_fit,
        ).to_dict()
        warm_ids = [row["observation_id"] for row in admission.get("eligible") or []
                    if row.get("observation_id") in eligible_ids]
        info["admission"] = admission
        info["admission_warm_ids"] = warm_ids
        info["admission_input"] = len(admission_rows)
        info["admission_eligible"] = len(admission.get("eligible") or [])
        info["admission_warm"] = len(warm_ids)
    else:
        info["admission"] = None
        info["admission_warm_ids"] = []
        info["admission_input"] = 0
        info["admission_eligible"] = 0
        info["admission_warm"] = 0
    seed = next((item for item in saved
                 if item.get("n") == 0 and item["eligible"]
                 and item["design"] not in design_conflicts), None)
    qualifying = []
    if seed is not None and seed["worst_rms_deg"] is not None:
        for item in rows.values():
            if item["worst_rms_deg"] is None:
                continue
            if seed["worst_rms_deg"] - item["worst_rms_deg"] >= MIN_GAIN - ROUNDING_EPSILON:
                qualifying.append(item)
    info.update({
        "run": str(run),
        "config_sha": meta.get("config_sha"),
        "saved": len(saved), "eligible_saved": sum(1 for item in saved if item["eligible"]),
        "unique_eligible": len(rows), "rejected": len(rejected),
        "rejected_rows": rejected,
        "physical_duplicates": physical_duplicates,
        "design_conflicts": design_conflicts,
        "seed": seed,
        "qualifying": qualifying,
        "eligible_counts": {
            "measured_rows": len(saved),
            "w1_eligible_rows": sum(1 for item in saved if item["eligible"]),
            "unique_eligible_designs": len(rows),
            "ineligible_or_unsupported": len(rejected),
            "qualifying_gain": len(qualifying),
        },
    })
    return saved, rows, info


def resolve_config(path):
    cfg = load_config(path)
    require_constant_angle(cfg)
    require_new_campaign(cfg)
    return cfg, DesignSpace.from_config(cfg)


def load_tasks(args):
    if args.cma:
        raise ValueError(
            "--cma arm names resolve the newest run by name and are refused; "
            "pass --run-dir <exact screen run> for each pinned cohort")
    if not args.run_dir:
        raise ValueError("turbo/verify need at least one explicit --run-dir")
    tasks = []
    for value in args.run_dir:
        run = Path(value)
        if not run.is_absolute():
            run = ROOT / run
        if not (run / "run.json").is_file() or not (run / "search.ndjson").is_file():
            raise ValueError(f"pinned run dir is not a readable screen run: {run}")
        cfg, space = resolve_config(run / "config.yaml")
        saved, rows, info = cohort(
            run, cfg, space, admit=args.action == "turbo",
            admit_fit=not args.dry_run)
        if not info["brief_content_hash"]:
            raise ValueError(
                f"{run}: no canonical brief content hash ({info['brief_reason']}); "
                "refusing a cohort that cannot be compared")
        if info["mixed"]:
            raise ValueError(
                f"{run}: {info['reason']} (sources={info['sources']}, "
                f"fidelities={info['fidelities']}, labels={info['score_labels']})")
        print(
            f"{info['brief_name']}: {info['saved']} measured, "
            f"{info['unique_eligible']} unique W1-eligible, "
            f"{info['eligible_counts']['ineligible_or_unsupported']} unsupported/ineligible, "
            f"{info['eligible_counts']['qualifying_gain']} with at least {MIN_GAIN} deg gain"
        )
        admission = info.get("admission")
        if admission is not None:
            fit = admission.get("fit") or {}
            print(
                f"  admission: {admission.get('status')} "
                f"input {admission.get('counts', {}).get('input')} "
                f"admitted {admission.get('counts', {}).get('admitted')} "
                f"warm {info.get('admission_warm')} "
                f"fit {fit.get('status')} {fit.get('reason') or ''}".rstrip()
            )
        tasks.append({"arm": _read_json(run / "run.json", {}).get("config_name") or run.name,
                      "run": run, "config": run / "config.yaml", "cfg": cfg,
                      "space": space, "rows": rows, "saved": saved,
                      "qualifying": info["qualifying"], "cohort": info, "seed": info["seed"],
                      "admission": admission,
                      "admission_warm_ids": info.get("admission_warm_ids") or []})
    return tasks


class UniqueProblem(bench.Problem):
    """Budget counts new physical candidates, including when archive caches are present."""

    def solve(self, x, source):
        if len(self.rows) >= self.budget or self.draws >= bench.MAX_DRAWS:
            raise bench.Stop
        d = self.space.denormalize(x)
        if d.hash() in self.seen:
            self.draws += 1
            return None
        val = super().solve(x, source)
        if val is not None:
            self.seen.add(d.hash())
        return val


def problem(task, folder, mode, budget):
    path = Path(task["config"]).resolve()
    name = f"pinned_{path.parent.name}"
    bench.PROBLEMS = {name: str(path)}
    # The pinned run config embeds its resolved brief; None keeps that exact identity.
    bench.BRIEF = None
    p = UniqueProblem(name, folder, mode=mode, budget=budget, cache=mode)
    if rundir.config_sha(p.cfg.raw) != rundir.config_sha(task["cfg"].raw):
        raise ValueError("benchmark and pinned CMA resolve different configs")
    p.seen = set()
    return p


def _admitted_rows(task):
    admission = task.get("admission") or {}
    wanted = set(task.get("admission_warm_ids") or [])
    rows = [row for row in admission.get("eligible") or []
            if row.get("observation_id") in wanted]
    return sorted(rows, key=lambda row: (float(row["J"]), str(row["design_hash"]),
                                         str(row["observation_id"])))


def _warm_rows(task):
    """Warm rows are the admitted eligible rows; the admitted x/status are never rebuilt here."""
    warm = []
    for i, row in enumerate(_admitted_rows(task)):
        warm.append({
            "n": i,
            "J": float(row["J"]),
            "design": row["design_hash"],
            "x": row["x"],
            "source": "cma",
            "observation_id": row["observation_id"],
            "coordinate_status": row["coordinate_status"],
            "approximate": bool(row.get("approximate")),
        })
    return warm


def _admission_refusal(task):
    admission = task.get("admission")
    if not isinstance(admission, dict):
        return "admission was not run"
    if admission.get("status") != "ok":
        return (admission.get("detail") or
                "; ".join(admission.get("reasons") or []) or
                f"admission status {admission.get('status')!r}")
    fit = admission.get("fit")
    if not isinstance(fit, dict):
        return "admission fit was not attempted"
    if fit.get("status") != "ok":
        return (fit.get("detail") or fit.get("reason") or
                f"fit status {fit.get('status')!r}")
    return None


def _admission_receipt(task):
    admission = task.get("admission")
    if not isinstance(admission, dict):
        return None
    return {
        "status": admission.get("status"),
        "reasons": admission.get("reasons"),
        "detail": admission.get("detail"),
        "identity": admission.get("identity"),
        "counts": admission.get("counts"),
        "refusals": admission.get("refusals"),
        "training": admission.get("training"),
        "fit": admission.get("fit"),
        "fit_diagnostics": admission.get("fit_diagnostics"),
        "y_standardization": admission.get("y_standardization"),
        "retry": admission.get("retry"),
    }


def result(path, payload):
    bench.write(path, payload)
    print(json.dumps(payload, indent=2), flush=True)


def turbo(tasks, folder):
    admitted_tasks = []
    held_tasks = []
    for task in tasks:
        reason = _admission_refusal(task)
        if reason is not None:
            admission = task.get("admission") or {}
            fit = admission.get("fit") if isinstance(admission.get("fit"), dict) else {}
            held_tasks.append({
                "arm": task["arm"], "run": str(task["run"]), "reason": reason,
                "admission": _admission_receipt(task),
                "counts": admission.get("counts"),
                "identity": admission.get("identity"),
                "fit_status": fit.get("status"),
                "fit_reason": fit.get("reason"),
            })
        else:
            admitted_tasks.append(task)
    if not admitted_tasks:
        result(folder / "turbo.json", {
            "status": "held",
            "reason": held_tasks[0]["reason"] if held_tasks else "no admitted cohort",
            "held_cohorts": held_tasks,
            "cohorts": [{"arm": task["arm"], "run": str(task["run"]),
                         "eligible_counts": task["cohort"]["eligible_counts"]}
                        for task in tasks],
        })
        return
    eligible = [task for task in admitted_tasks
                if len(task["rows"]) >= BUDGET and task["qualifying"]]
    if not eligible:
        result(folder / "turbo.json", {
            "status": "held",
            "reason": "no admitted like-for-like cohort with >=100 unique W1-eligible rows "
                      f"and a {MIN_GAIN} deg W1 gain",
            "held_cohorts": held_tasks,
            "cohorts": [{"arm": task["arm"], "run": str(task["run"]),
                         "eligible_counts": task["cohort"]["eligible_counts"],
                         "admission": _admission_receipt(task)}
                        for task in tasks],
        })
        return
    task = min(eligible, key=lambda item: rank(min(item["qualifying"], key=rank)))
    warm = _warm_rows(task)
    if len(warm) < BUDGET:
        result(folder / "turbo.json", {
            "status": "held",
            "reason": (f"admission returned {len(warm)} W1-eligible admitted rows < "
                       f"{BUDGET}; no warm start is trained"),
            "admission": _admission_receipt(task),
            "held_cohorts": held_tasks,
        })
        return
    if shutil.disk_usage(ROOT).free < 4 * 1024**3:
        raise RuntimeError("less than 4 GiB of disk space before BO")
    p = problem(task, folder / f"turbo_{task['arm']}", "screen", len(warm) + BUDGET)
    p.rows = warm.copy()
    p.seen = {row["design"] for row in warm}
    try:
        bench.run_turbo(p, task["cfg"].search.seed)
    except bench.Stop:
        pass
    result(folder / "turbo.json", {
        "status": "complete" if len(p.rows) == p.budget else "early_stop",
        "cma_rows": len(warm),
        "new_rows": len(p.rows) - len(warm),
        "draws": p.draws,
        "arm": task["arm"],
        "run": str(p.run_dir),
        "pinned_cma_run": str(task["run"]),
        "cohort": task["cohort"],
        "eligible_counts": task["cohort"]["eligible_counts"],
        "admission": _admission_receipt(task),
        "warm": {
            "n": len(warm),
            "coordinate_statuses": sorted({row["coordinate_status"] for row in warm}),
            "approximate_rows": sum(1 for row in warm if row["approximate"]),
            "observation_ids": [row["observation_id"] for row in warm],
        },
        "held_cohorts": held_tasks,
        "target_semantics": (
            "warm J is the admitted search objective carried in optimizer_benchmark's 'J' "
            "field; admitted x is used as-is with its coordinate_status. Reconstructed or "
            "unverified x is approximate, not an exact GP trajectory."),
    })


def _top_w1(task, limit=3):
    eligible = [item for item in task["rows"].values() if item["eligible"]]
    return sorted(eligible, key=rank)[:max(0, int(limit))]


def _design_x(task, screen):
    """Verify-only design vector. Warm GP rows never use this path."""
    from hornlab_search.types import Design
    try:
        design = Design(screen["family"], screen["params"])
        x = np.asarray(task["space"].normalize(design), dtype=float)
        if task["space"].denormalize(x).hash() != screen["design"]:
            return None
    except (TypeError, ValueError, KeyError, AttributeError):
        return None
    return x


def verify(tasks, folder):
    out = []
    for task in tasks:
        turbo_run = folder / f"turbo_{task['arm']}"
        if (turbo_run / "search.ndjson").is_file():
            task["runs"] = [*task.get("runs", []), turbo_run]
        picks = _top_w1(task, limit=3)
        for screen in picks:
            x = _design_x(task, screen)
            if x is None:
                out.append({"screen": _screen_payload(task, screen),
                            "verify_status": "design_round_trip_failed",
                            "cohort": task["cohort"]})
                continue
            p = problem(task, folder / "verify" / screen["design"], "verify", 1)
            value = p.solve(x, "verify")
            measured = [measure(row, p.run_dir) for row in ndjson(p.run_dir / "search.ndjson")]
            measured = [item for item in measured
                        if item.get("design") == screen["design"]]
            supported = [item for item in measured if item["eligible"]]
            out.append({
                "screen": _screen_payload(task, screen),
                "verify_status": ("ok" if value is not None and supported else
                                  "unsupported" if measured else "unmeasured"),
                "verify": _verify_payload(supported[0]) if supported else None,
                "verify_reason": "; ".join(item["reason"] for item in measured
                                           if not item["eligible"])[:300],
                "cohort": task["cohort"],
            })
            result(folder / "verify_progress.json", {"picks": out})
    result(folder / "verify.json", {
        "picks": out,
        "status": "complete" if out else "no_measurable_screen_rows",
        "cohorts": [task["cohort"] for task in tasks],
    })


def _screen_payload(task, item):
    return {"design": item["design"], "n": item["n"],
            "worst_rms_deg": item["worst_rms_deg"],
            "symmetric_rms_deg": item["symmetric_rms_deg"],
            "h_mean_deg": item["h_mean_deg"], "v_mean_deg": item["v_mean_deg"],
            "F": item["F"], "J": item["J"], "score_label": item["label"],
            "size_mm": item["size_mm"], "size_class": item["size_class"],
            "source": item["source"], "fidelity": item["fidelity"],
            "brief_content_hash": task["cohort"]["brief_content_hash"],
            "brief_name": task["cohort"]["brief_name"]}


def _verify_payload(item):
    return {"design": item["design"], "n": item["n"],
            "worst_rms_deg": item["worst_rms_deg"],
            "symmetric_rms_deg": item["symmetric_rms_deg"],
            "h_mean_deg": item["h_mean_deg"], "h_rms_deg": item["h_rms_deg"],
            "v_mean_deg": item["v_mean_deg"], "v_rms_deg": item["v_rms_deg"],
            "F": item["F"], "J": item["J"], "score_label": item["label"],
            "size_mm": item["size_mm"], "size_class": item["size_class"],
            "source": item["source"], "fidelity": item["fidelity"]}


def readout(folders, out):
    lines = [
        "# Home reseed verification",
        "",
        "W1 = HOME_POLICY_V1 on raw connected signed cuts. F (home_w1_v1) and native J "
        "are separate columns; cohorts are never ranked across brief/source/fidelity.",
        "",
        "| Cohort | Best verified design | W1 worst / sym | H | V | F | J | Size | Class |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for family in folders:
        folder = out / family
        done = folder / "verify.json"
        path = done if done.is_file() else folder / "verify_progress.json"
        if not path.is_file():
            lines.append(f"| {family} | - | - | - | - | - | - | - | verify pending |")
            continue
        picks = json.loads(path.read_text(encoding="utf-8")).get("picks", [])
        cohorts: dict[tuple, list[dict]] = {}
        for pick in picks:
            if pick.get("verify_status") != "ok" or not pick.get("verify"):
                continue
            cohort = pick.get("cohort") or {}
            key = (cohort.get("brief_content_hash"), cohort.get("sources"),
                   cohort.get("fidelities"), cohort.get("brief_name"))
            cohorts.setdefault(key, []).append(pick["verify"])
        if not cohorts:
            lines.append(f"| {family} | - | - | - | - | - | - | - | no measurable verify |")
            continue
        for (brief_hash, sources, fidelities, brief_name), candidates in sorted(
                cohorts.items(), key=lambda item: str(item[0])):
            best = min(candidates, key=rank)
            dims = ("-".join(f"{v:.1f}" for v in best["size_mm"])
                    if best.get("size_mm") else "unknown")
            lines.append(
                f"| {family} / `{str(brief_hash)[:12]}` / {sources} / {fidelities} | "
                f"`{best['design']}` | {best['worst_rms_deg']:.2f} / "
                f"{best['symmetric_rms_deg']:.2f} | "
                f"{best['h_mean_deg']:.1f}±{best['h_rms_deg']:.1f} | "
                f"{best['v_mean_deg']:.1f}±{best['v_rms_deg']:.1f} | "
                f"{best['F'] if best['F'] is not None else '-'} | "
                f"{best['J'] if best['J'] is not None else '-'} | {dims} | "
                f"{best['size_class']} |")
    out.mkdir(parents=True, exist_ok=True)
    (out / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def _manifest(tasks, *, dry_run: bool = True) -> dict:
    held = []
    cohorts = []
    for task in tasks:
        admission = task.get("admission")
        reason = None
        if isinstance(admission, dict):
            if admission.get("status") != "ok":
                reason = (admission.get("detail") or
                          "; ".join(admission.get("reasons") or []) or
                          f"admission status {admission.get('status')!r}")
            elif not dry_run:
                fit = admission.get("fit") or {}
                if fit.get("status") != "ok":
                    reason = fit.get("detail") or fit.get("reason") or "fit not ok"
        if reason is not None:
            held.append({"arm": task["arm"], "run": str(task["run"]), "reason": reason})
        cohorts.append({
            "arm": task["arm"], "run": str(task["run"]),
            "brief_content_hash": task["cohort"]["brief_content_hash"],
            "brief_name": task["cohort"]["brief_name"],
            "sources": task["cohort"]["sources"],
            "fidelities": task["cohort"]["fidelities"],
            "score_labels": task["cohort"]["score_labels"],
            "eligible_counts": task["cohort"]["eligible_counts"],
            "admission": _admission_receipt(task),
            "admission_input": task["cohort"].get("admission_input"),
            "admission_eligible": task["cohort"].get("admission_eligible"),
            "admission_warm": task["cohort"].get("admission_warm"),
            "seed": None if task["seed"] is None else {
                "design": task["seed"]["design"], "n": task["seed"]["n"],
                "worst_rms_deg": task["seed"]["worst_rms_deg"],
                "F": task["seed"]["F"], "J": task["seed"]["J"]},
            "qualifying": [{"design": item["design"], "n": item["n"],
                            "worst_rms_deg": item["worst_rms_deg"],
                            "symmetric_rms_deg": item["symmetric_rms_deg"],
                            "F": item["F"], "J": item["J"]}
                           for item in sorted(task["qualifying"], key=rank)],
            "rejected_rows": task["cohort"]["rejected_rows"][:20],
        })
    return {
        "status": "held" if held else "ok",
        "reason": held[0]["reason"] if held else None,
        "held_cohorts": held,
        "cohorts": cohorts,
        "dispatch": "not run (--dry-run)",
        "dry_run_fit_attempted": not dry_run,
        "no_artifact_writes": True,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=("turbo", "verify", "report"))
    parser.add_argument("--night", required=True)
    parser.add_argument("--family", nargs="+", required=True)
    parser.add_argument("--run-dir", action="append", default=[],
                        help="exact pinned screen run dir (repeatable; required for turbo/verify)")
    parser.add_argument("--cma", nargs="+", default=None,
                        help="refused: arm names resolve newest-by-name")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the cohort manifest and dispatch nothing")
    args = parser.parse_args(argv)
    night = ROOT / "runs" / "nights" / args.night
    bench.OUT = night / "reseed_results"
    if args.action == "report":
        readout(args.family, bench.OUT)
        return 0
    if args.cma:
        print("turbo REFUSED: --cma arm names resolve the newest run by name; "
              "pass --run-dir <exact screen run> for each pinned cohort.", file=sys.stderr)
        return 2
    if not args.run_dir:
        parser.error("turbo and verify require at least one explicit --run-dir")
    if len(args.family) != 1:
        parser.error("turbo and verify require exactly one --family")
    try:
        tasks = load_tasks(args)
    except ValueError as exc:
        print(f"turbo REFUSED: {exc}", file=sys.stderr)
        return 2
    if args.dry_run:
        print(json.dumps(_manifest(tasks), indent=2, sort_keys=True), flush=True)
        return 0
    family = args.family[0]
    folder = bench.OUT / family
    done = folder / f"{args.action}.json"
    if done.exists():
        print(f"Existing result: {done}")
        return 0
    os.environ["HORNLAB_GPU_LOCK"] = "refuse"
    from hornlab_search.solve import worker

    try:
        with gpu_lock(f"reseed {args.action} {family}", runs_root=ROOT / "runs", policy="refuse"):
            worker.install_handlers()
            try:
                {"turbo": turbo, "verify": verify}[args.action](tasks, folder)
            finally:
                worker.detach()
    except GpuBusyError as exc:
        print(exc, file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
