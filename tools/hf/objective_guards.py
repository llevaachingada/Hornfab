"""Objective guards: fitness-term shares, dominant terms, regressions and drift.

Read-only over ``<runs-root>/*/search.ndjson`` + ``run.json``.  No solver, no GPU, no
write inside a run directory.  For every run started on or after ``--since``:

* decompose each row's stored fitness into its additive terms
  (``home_w1_v1``: A1 worst/sym parts, LOAD/3, MISS, size; v11 J: its stored weighted
  terms plus any size penalty);
* per generation, take the generation-best row and report every term's share of that
  fitness, flagging terms above 40 %;
* compare the first and last POPULATED generation's best rows: any term worse by more
  than 10 % is a scored regression;
* report held-out drift (W1 per-plane mean angle and RMS, ``fit_load_min_re_z``, size)
  between those two rows.

Generations are a deterministic row grouping: rows are blocked in ``n`` order with the
run's population size.  ``search.ndjson`` does not store per-row generation boundaries
(the strict checkpoint keeps only the last generation and a counter), so the tool never
pretends to replay the optimiser's tell boundaries: it records the basis it used.  An
empty generation (a block with no rows or no scorable row) is SKIPPED explicitly and
listed -- the vacuous-pass failure mode is a reported reason, never a silent pass.

Output: ``guards.json`` + ``GUARDS.md`` in ``--out``.  Nothing here changes a score, a
weight or a threshold: the 40 % / 10 % bars are the A-1 brief's reporting bars.
"""
from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path

from hornlab_search.objective.scalar_v9 import (V9_DEFAULT_WEIGHTS,
                                                V9_OPTIONAL_WEIGHTED_KEYS,
                                                V9_WEIGHTED_KEYS)
from hornlab_search.objective.scalar_v11 import V11_CD_TERM_KEYS
from hornlab_search.search.evaluate import read_ndjson
from hornlab_search.search.home_fitness import (FITNESS_ID as HOME_FITNESS_ID,
                                                FITNESS_CAP, LOAD_WEIGHT,
                                                RMS_SCALE_DEG, UNMEASURED_FITNESS)

TOOL = "objective_guards"
DOMINANT_SHARE = 0.40
REGRESSION_FRACTION = 0.10
_RESIDUAL_RTOL = 1e-6

HOME_TERM_A1_WORST = "A1_worst"
HOME_TERM_A1_SYM = "A1_sym"
HOME_TERM_A1_COMBINED = "A1_combined"
HOME_TERM_LOAD = "LOAD/3"
HOME_TERM_MISS = "MISS"
HOME_TERM_SIZE = "size"

HELD_OUT_KEYS = (
    ("w1_h_mean_deg", ("w1_h_mean_deg",)),
    ("w1_v_mean_deg", ("w1_v_mean_deg",)),
    ("w1_h_rms_deg", ("w1_h_rms_deg",)),
    ("w1_v_rms_deg", ("w1_v_rms_deg",)),
    ("fit_load_min_re_z", ("fit_load_min_re_z",)),
    ("size", ("fit_size", "size_penalty")),
)


def _num(value) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _parse_utc(value) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _parse_since(value: str) -> datetime:
    parsed = _parse_utc(value)
    if parsed is None:
        raise ValueError(f"--since is not an ISO date/time: {value!r}")
    return parsed


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_run_json(run_dir: Path) -> dict:
    path = run_dir / "run.json"
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return raw if isinstance(raw, dict) else {}


def _term_model(run_json: dict, rows: list[dict]) -> tuple[str, str]:
    config = run_json.get("config") if isinstance(run_json.get("config"), dict) else {}
    search = config.get("search") if isinstance(config.get("search"), dict) else {}
    fitness_id = str(search.get("fitness") or "")
    if not fitness_id:
        for row in rows:
            terms = row.get("terms") if isinstance(row.get("terms"), dict) else {}
            fitness_id = str(terms.get("fitness_id") or "")
            if fitness_id:
                break
    if fitness_id == HOME_FITNESS_ID:
        return "home_w1_v1", ""
    version = run_json.get("objective_version")
    if version is None:
        for row in rows:
            if row.get("objective_version") is not None:
                version = row.get("objective_version")
                break
    if version == 11:
        return "v11", ""
    return "unsupported", (f"no term model for fitness {fitness_id!r} / objective version "
                           f"{version!r}; only home_w1_v1 and v11 J are supported")


def _popsize(run_json: dict) -> tuple[int, str]:
    config = run_json.get("config") if isinstance(run_json.get("config"), dict) else {}
    search = config.get("search") if isinstance(config.get("search"), dict) else {}
    value = search.get("popsize")
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return int(value), "config.search.popsize"
    strict = run_json.get("strict") if isinstance(run_json.get("strict"), dict) else {}
    last = strict.get("last_generation") if isinstance(strict.get("last_generation"), dict) else {}
    hashes = last.get("design_hashes")
    if isinstance(hashes, list) and hashes:
        return len(hashes), "strict.last_generation.design_hashes"
    return 1, "row"


def _row_generation(row: dict, ordinal: int, popsize: int) -> tuple[int, bool]:
    value = row.get("n")
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return int(value) // int(popsize), True
    return int(ordinal) // int(popsize), False


def _scorable(row: dict) -> bool:
    return bool(row.get("ok")) and _num(row.get("objective")) is not None


def _row_kind(row: dict, objective: float) -> str:
    if not row.get("ok"):
        return "failure_row"
    terms = row.get("terms") if isinstance(row.get("terms"), dict) else {}
    if str(terms.get("fitness_id") or "") == HOME_FITNESS_ID:
        if objective >= UNMEASURED_FITNESS:
            return "unmeasured_sentinel"
        return "measured"
    if objective >= 1000.0:                       # objective.terms.PENALTY_FAILED
        return "failure_penalty"
    return "measured"


def _home_components(terms: dict) -> tuple[dict, list[str]]:
    """Additive ``home_w1_v1`` terms exactly as ``home_fitness.home_w1_fitness`` builds them."""
    out: dict[str, float] = {}
    warnings: list[str] = []
    worst = _num(terms.get("w1_worst_rms_deg"))
    sym = _num(terms.get("w1_sym_rms_deg"))
    if worst is None or sym is None:
        h = _num(terms.get("w1_h_rms_deg"))
        v = _num(terms.get("w1_v_rms_deg"))
        if h is not None and v is not None:
            worst = max(h, v)
            sym = math.sqrt((h * h + v * v) / 2.0)
    if worst is not None and sym is not None:
        out[HOME_TERM_A1_WORST] = 0.5 * float(worst) / RMS_SCALE_DEG
        out[HOME_TERM_A1_SYM] = 0.5 * float(sym) / RMS_SCALE_DEG
    elif _num(terms.get("fit_A1")) is not None:
        out[HOME_TERM_A1_COMBINED] = float(terms["fit_A1"])
        warnings.append("A1 worst/sym split unavailable; using the stored combined fit_A1")
    else:
        warnings.append("no A1 component on this row")
    load = _num(terms.get("fit_load"))
    if load is not None:
        out[HOME_TERM_LOAD] = LOAD_WEIGHT * float(load)
    miss = _num(terms.get("fit_angle_miss"))
    if miss is not None:
        out[HOME_TERM_MISS] = float(miss)
    size = _num(terms.get("fit_size"))
    if size is not None:
        out[HOME_TERM_SIZE] = float(size)
    return out, warnings


#: v11 config block key for each CD weighted TERM key (the config block names the
#: parameter, the ndjson names the term: ``objective.cd.lw.weight`` -> ``terms.cd_lw``).
_V11_CD_BLOCK_KEYS = {
    "cd_lw": "lw",
    "cd_di_std": "di_std",
    "cd_nacc": "nacc",
    "offaxis_smooth": "offaxis",
}


def _v11_weights(config: dict) -> tuple[dict, list[str]]:
    warnings: list[str] = []
    weights = dict(V9_DEFAULT_WEIGHTS)
    objective = config.get("objective") if isinstance(config.get("objective"), dict) else {}
    for key in V9_OPTIONAL_WEIGHTED_KEYS:
        block = objective.get(key)
        value = _num(block.get("weight")) if isinstance(block, dict) else None
        if value is not None:
            weights[key] = value
    declared = config.get("weights")
    if isinstance(declared, dict):
        for key, raw in declared.items():
            if key in ("diag", "distd"):
                continue
            value = _num(raw)
            if value is None:
                warnings.append(f"weight {key!r} is not a finite number; default kept")
                continue
            if key in weights:
                weights[key] = value
            else:
                warnings.append(f"unknown weight {key!r} ignored")
    cd = objective.get("cd") if isinstance(objective.get("cd"), dict) else {}
    for term_key, block_key in _V11_CD_BLOCK_KEYS.items():
        block = cd.get(block_key)
        value = _num(block.get("weight")) if isinstance(block, dict) else None
        if value is None:
            weights[term_key] = 0.0
            warnings.append(f"objective.cd.{block_key}.weight is absent; share computed with 0")
        else:
            weights[term_key] = value
    return weights, warnings


def _v11_components(terms: dict, config: dict) -> tuple[dict, list[str], list[str]]:
    weights, warnings = _v11_weights(config)
    active = list(V9_WEIGHTED_KEYS)
    active += [k for k in V9_OPTIONAL_WEIGHTED_KEYS if k in weights]
    active += list(V11_CD_TERM_KEYS)
    out: dict[str, float] = {}
    missing: list[str] = []
    for key in active:
        value = _num(terms.get(key))
        if value is None:
            missing.append(key)
            continue
        weight = weights.get(key)
        if weight is None:
            missing.append(key)
            continue
        out[key] = float(weight) * float(value)
    size = _num(terms.get("size_penalty"))
    if size is not None and size != 0.0:
        out["size_penalty"] = float(size)
    if missing:
        warnings.append("weighted terms absent from the row: " + ", ".join(missing))
    return out, warnings, missing


def _decompose(row: dict, model: str, config: dict) -> dict:
    terms = row.get("terms") if isinstance(row.get("terms"), dict) else {}
    objective = _num(row.get("objective"))
    out = {"components": {}, "warnings": [], "term_model_complete": True,
           "unexplained": None, "residual": None}
    if objective is None:
        out["term_model_complete"] = False
        out["warnings"].append("row has no finite objective")
        return out
    if model == "home_w1_v1":
        components, warnings = _home_components(terms)
    elif model == "v11":
        components, warnings, missing = _v11_components(terms, config)
        if missing:
            out["term_model_complete"] = False
    else:
        out["term_model_complete"] = False
        out["warnings"].append(f"unsupported term model {model!r}")
        return out
    out["components"] = components
    out["warnings"].extend(warnings)
    total = math.fsum(components.values())
    residual = float(objective) - total
    out["residual"] = float(residual)
    tolerance = _RESIDUAL_RTOL * max(1.0, abs(float(objective)))
    if abs(residual) > tolerance:
        # A capped home fitness (fit_raw > 500) or an unmeasured sentinel leaves a real
        # unexplained remainder.  Report it explicitly instead of rescaling the terms.
        out["unexplained"] = float(residual)
        out["warnings"].append(
            f"components sum to {total:.6g} but the fitness is {objective:.6g} "
            f"(unexplained {residual:.6g})")
        if model == "v11":
            out["term_model_complete"] = False
    out["fitness_cap"] = FITNESS_CAP
    out["fitness_saturated"] = bool(model == "home_w1_v1" and objective >= FITNESS_CAP
                                    and abs(residual) > tolerance)
    return out


def _shares(decomposed: dict, objective: float) -> tuple[dict, dict, bool]:
    components = dict(decomposed["components"])
    if decomposed.get("unexplained") is not None:
        components["unexplained"] = decomposed["unexplained"]
    if objective <= 0.0:
        return {}, components, False
    return ({name: float(value) / float(objective) for name, value in components.items()},
            components, True)


def _best_row(rows: list[dict]) -> dict:
    return min(rows, key=lambda r: float(r["objective"]))


def _held_out(row: dict) -> dict:
    terms = row.get("terms") if isinstance(row.get("terms"), dict) else {}
    out = {}
    for label, keys in HELD_OUT_KEYS:
        value = None
        used = None
        for key in keys:
            value = _num(terms.get(key))
            if value is not None:
                used = key
                break
        out[label] = {"value": value, "key": used,
                      "status": "ok" if value is not None else "not_applicable"}
    return out


def _empty_reason(rows: list[dict]) -> str:
    if not rows:
        return "no rows in this generation block"
    return "no scorable row (all refused/failed or non-finite objective)"


def _analyse_generations(rows: list[dict], model: str, config: dict,
                         popsize: int) -> dict:
    by_gen: dict[int, list[dict]] = {}
    n_fallback = 0
    for ordinal, row in enumerate(rows):
        gen, used_n = _row_generation(row, ordinal, popsize)
        if not used_n:
            n_fallback += 1
        by_gen.setdefault(gen, []).append(row)

    max_gen = max(by_gen) if by_gen else -1
    generations: list[dict] = []
    skipped_empty: list[dict] = []
    for gen in range(0, max_gen + 1):
        block = by_gen.get(gen, [])
        scorable = [r for r in block if _scorable(r)]
        if not scorable:
            reason = _empty_reason(block)
            entry = {"generation": int(gen), "n_rows": len(block), "n_scorable": 0,
                     "skipped_empty": True, "reason": reason}
            generations.append(entry)
            skipped_empty.append({"generation": int(gen), "reason": reason})
            continue
        best = _best_row(scorable)
        objective = float(best["objective"])
        decomposed = _decompose(best, model, config)
        shares, components, shares_defined = _shares(decomposed, objective)
        dominant = sorted((name for name, share in shares.items() if share > DOMINANT_SHARE),
                          key=lambda name: (-shares[name], name))
        entry = {
            "generation": int(gen),
            "n_rows": len(block),
            "n_scorable": len(scorable),
            "skipped_empty": False,
            "best_n": best.get("n"),
            "best_fitness": objective,
            "best_row_kind": _row_kind(best, objective),
            "shares_defined": shares_defined,
            "components": components,
            "term_shares": shares,
            "dominant_terms": dominant,
            "term_model_complete": bool(decomposed.get("term_model_complete")),
            "unexplained": decomposed.get("unexplained"),
            "residual": decomposed.get("residual"),
            "fit_saturated": bool(decomposed.get("fitness_saturated")),
            "warnings": list(decomposed.get("warnings") or []),
        }
        if not shares_defined:
            entry["warnings"].append("generation-best fitness is zero/negative; shares are "
                                     "undefined (no division by zero, no dominant term)")
        generations.append(entry)

    populated = [g for g in generations if not g["skipped_empty"]]
    result = {
        "generations": generations,
        "skipped_empty_generations": skipped_empty,
        "n_generations": len(generations),
        "n_populated_generations": len(populated),
        "n_rows_without_n": int(n_fallback),
        "dominant": [],
        "dominant_terms": [],
        "scored_regression": [],
        "term_deltas": [],
        "held_out_drift": {},
        "regression_status": "not_assessable",
        "regression_reason": "",
    }
    for entry in populated:
        for name in entry["dominant_terms"]:
            result["dominant"].append({"generation": entry["generation"], "term": name,
                                       "share": entry["term_shares"][name]})
    result["dominant_terms"] = sorted({d["term"] for d in result["dominant"]})

    if len(populated) < 2:
        result["regression_reason"] = (
            f"{len(populated)} populated generation(s); a first->last comparison needs >= 2")
        result["held_out_drift"] = {
            label: {"first": None, "last": None, "delta": None,
                    "status": "not_assessable", "reason": result["regression_reason"]}
            for label, _ in HELD_OUT_KEYS}
        return result

    first, last = populated[0], populated[-1]
    result["regression_status"] = "ok"
    first_row = _best_row([r for r in by_gen[first["generation"]] if _scorable(r)])
    last_row = _best_row([r for r in by_gen[last["generation"]] if _scorable(r)])
    names = sorted(set(first["components"]) | set(last["components"]))
    for name in names:
        a = first["components"].get(name)
        b = last["components"].get(name)
        entry = {"term": name, "first": a, "last": b, "delta": None, "pct": None,
                 "regression": False, "note": ""}
        if a is None or b is None:
            entry["note"] = "term present in only one of the two best rows"
        else:
            delta = float(b) - float(a)
            entry["delta"] = delta
            if abs(float(a)) > 0.0:
                pct = delta / abs(float(a))
                entry["pct"] = float(pct)
                if pct > REGRESSION_FRACTION:
                    entry["regression"] = True
            elif delta > 0.0:
                entry["regression"] = True
                entry["note"] = "rose from zero"
        result["term_deltas"].append(entry)
        if entry["regression"]:
            result["scored_regression"].append(dict(entry))
    result["objective_delta"] = {
        "first": first["best_fitness"], "last": last["best_fitness"],
        "delta": float(last["best_fitness"] - first["best_fitness"]),
        "first_generation": first["generation"], "last_generation": last["generation"],
    }

    held_first = _held_out(first_row)
    held_last = _held_out(last_row)
    drift = {}
    for label, _ in HELD_OUT_KEYS:
        a = held_first[label]["value"]
        b = held_last[label]["value"]
        if a is None or b is None:
            drift[label] = {"first": a, "last": b, "delta": None,
                            "status": "not_assessable",
                            "reason": f"missing on the {'first' if a is None else 'last'} best row",
                            "first_key": held_first[label]["key"],
                            "last_key": held_last[label]["key"]}
        else:
            drift[label] = {"first": float(a), "last": float(b), "delta": float(b - a),
                            "status": "ok",
                            "first_key": held_first[label]["key"],
                            "last_key": held_last[label]["key"]}
    result["held_out_drift"] = drift
    return result


def analyse_run(run_dir: Path, since: datetime) -> dict | None:
    """One run record, or None when the directory is not a run."""
    run_dir = Path(run_dir)
    if not (run_dir / "search.ndjson").is_file():
        return None
    run_json = _read_run_json(run_dir)
    started_raw = run_json.get("started_utc") or run_json.get("created_utc")
    started = _parse_utc(started_raw)
    record = {
        "run_id": run_dir.name,
        "run_dir": str(run_dir),
        "started_utc": None if started is None else started.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "started_field": ("started_utc" if run_json.get("started_utc")
                          else "created_utc" if run_json.get("created_utc") else None),
        "included": False,
        "skip_reason": "",
        "mode": run_json.get("mode"),
        "objective_version": run_json.get("objective_version"),
        "n_rows": 0,
        "n_scorable": 0,
        "term_model": None,
        "term_model_reason": "",
        "generation_basis": None,
        "popsize": None,
        "status": "not_assessable",
    }
    if started is None:
        record["skip_reason"] = "no parseable started_utc/created_utc in run.json"
        return record
    if started < since:
        record["skip_reason"] = f"started before --since ({record['started_utc']} < {since.isoformat()})"
        return record
    rows = read_ndjson(run_dir / "search.ndjson")
    record["included"] = True
    record["n_rows"] = len(rows)
    record["n_scorable"] = sum(1 for r in rows if _scorable(r))
    model, model_reason = _term_model(run_json, rows)
    record["term_model"] = model
    record["term_model_reason"] = model_reason
    popsize, basis = _popsize(run_json)
    record["popsize"] = int(popsize)
    record["generation_basis"] = basis
    config = run_json.get("config") if isinstance(run_json.get("config"), dict) else {}
    result = _analyse_generations(rows, model, config, popsize)
    record.update(result)
    record["status"] = "ok" if (model != "unsupported"
                                 and result["n_populated_generations"] >= 2) else "not_assessable"
    if model == "unsupported":
        record["status_reason"] = model_reason
    elif result["n_populated_generations"] < 2:
        record["status_reason"] = result["regression_reason"]
    else:
        record["status_reason"] = ""
    record["warnings"] = []
    if basis == "row":
        record["warnings"].append("population size unknown; every row is its own generation")
    if result["n_rows_without_n"]:
        record["warnings"].append(f"{result['n_rows_without_n']} row(s) without an integer "
                                  "'n'; row order used")
    return record


def analyse(runs_root, since: datetime) -> dict:
    root = Path(runs_root)
    if not root.is_dir():
        raise FileNotFoundError(f"--runs-root is not a directory: {root}")
    runs: list[dict] = []
    skipped: list[dict] = []
    for child in sorted(root.iterdir(), key=lambda p: p.name):
        if not child.is_dir() or child.name.startswith("."):
            continue
        record = analyse_run(child, since)
        if record is None:
            continue
        if record["included"]:
            runs.append(record)
        else:
            skipped.append({"run_id": record["run_id"], "started_utc": record["started_utc"],
                            "reason": record["skip_reason"]})
    dominant_runs = [r["run_id"] for r in runs if r["dominant"]]
    regression_runs = [r["run_id"] for r in runs if r["scored_regression"]]
    payload = {
        "tool": TOOL,
        "generated_utc": _utc_now(),
        "since": since.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "runs_root": str(root),
        "rules": {"dominant_share": DOMINANT_SHARE,
                  "regression_fraction": REGRESSION_FRACTION,
                  "generation_grouping": "n // popsize in row order; the seed shares "
                                         "generation 0; popsize from "
                                         "config.search.popsize else the strict last "
                                         "generation length else 1"},
        "runs": runs,
        "skipped": skipped,
        "summary": {
            "n_runs": len(runs),
            "n_skipped": len(skipped),
            "n_dominant": len(dominant_runs),
            "n_regression": len(regression_runs),
            "n_not_assessable": sum(1 for r in runs if r["status"] != "ok"),
            "runs_with_dominant": dominant_runs,
            "runs_with_regression": regression_runs,
        },
    }
    return payload


def _fmt(value, ndigits: int = 3) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.{ndigits}f}"
    return str(value)


def markdown(payload: dict) -> str:
    lines = [
        "# Objective guards",
        "",
        f"Tool `{payload['tool']}`, since **{payload['since']}**, runs root "
        f"`{payload['runs_root']}`.",
        "",
        f"Reporting bars: dominant term > **{payload['rules']['dominant_share']:.0%}** of the "
        f"generation-best fitness; scored regression > "
        f"**{payload['rules']['regression_fraction']:.0%}** first->last populated generation.",
        "Generation grouping is a deterministic row block (`n // popsize`); "
        "`search.ndjson` stores no per-row generation boundary. Empty generations are "
        "skipped and listed, never scored.",
        "",
        "| run | started | rows | gens | populated | model | dominant | regression | status |",
        "|---|---|---:|---:|---:|---|---|---|---|",
    ]
    for run in payload["runs"]:
        lines.append(
            f"| `{run['run_id']}` | {run['started_utc']} | {run['n_rows']} | "
            f"{run['n_generations']} | {run['n_populated_generations']} | "
            f"{run['term_model']} | "
            f"{', '.join(run['dominant_terms']) or '-'} | "
            f"{', '.join(t['term'] for t in run['scored_regression']) or '-'} | "
            f"{run['status']} |")
    if not payload["runs"]:
        lines.append("| - | - | 0 | 0 | 0 | - | - | - | no included runs |")
    lines += ["", "## Offenders", ""]
    any_offender = False
    for run in payload["runs"]:
        if run["dominant"]:
            any_offender = True
            lines.append(f"- `{run['run_id']}` dominant (>40 %):")
            for entry in run["dominant"]:
                lines.append(f"  - gen {entry['generation']}: `{entry['term']}` "
                             f"{entry['share']:.1%} of fitness")
        if run["scored_regression"]:
            any_offender = True
            lines.append(f"- `{run['run_id']}` scored regression (>10 %):")
            for entry in run["scored_regression"]:
                pct = "from zero" if entry["pct"] is None else f"{entry['pct']:+.2%}"
                lines.append(f"  - `{entry['term']}` {pct} "
                             f"({_fmt(entry['first'])} -> {_fmt(entry['last'])})")
    if not any_offender:
        lines.append("- None.")
    lines += ["", "## Empty generations (skipped)", ""]
    any_empty = False
    for run in payload["runs"]:
        for entry in run["skipped_empty_generations"]:
            any_empty = True
            lines.append(f"- `{run['run_id']}` gen {entry['generation']}: {entry['reason']}")
    if not any_empty:
        lines.append("- None.")
    lines += ["", "## Held-out drift (first -> last populated generation best row)", ""]
    for run in payload["runs"]:
        if not run["held_out_drift"]:
            continue
        lines.append(f"### `{run['run_id']}`")
        lines.append("")
        lines.append("| metric | first | last | delta | status |")
        lines.append("|---|---:|---:|---:|---|")
        for label, _ in HELD_OUT_KEYS:
            d = run["held_out_drift"].get(label)
            if d is None:
                continue
            lines.append(f"| {label} | {_fmt(d['first'])} | {_fmt(d['last'])} | "
                         f"{_fmt(d['delta'], 4)} | {d['status']} |")
        lines.append("")
    if payload["skipped"]:
        lines += ["", "## Skipped runs", ""]
        for entry in payload["skipped"]:
            lines.append(f"- `{entry['run_id']}`: {entry['reason']}")
    lines.append("")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--runs-root", required=True,
                        help="runs directory; each child with search.ndjson is a run")
    parser.add_argument("--since", required=True,
                        help="include runs started on/after this ISO date/time (UTC)")
    parser.add_argument("--out", required=True, help="output directory (JSON + Markdown)")
    args = parser.parse_args(argv)
    since = _parse_since(args.since)
    payload = analyse(args.runs_root, since)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "guards.json").write_text(
        json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (out / "GUARDS.md").write_text(markdown(payload), encoding="utf-8")
    summary = payload["summary"]
    print(f"{TOOL} OK: {summary['n_runs']} run(s), {summary['n_dominant']} with a dominant "
          f"term, {summary['n_regression']} with a scored regression, "
          f"{summary['n_not_assessable']} not assessable -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

