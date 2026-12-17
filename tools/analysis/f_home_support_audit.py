"""A1 materiality audit for the opt-in ``home_w1_v1`` search fitness (close-out Q-F).

Read-only over the real 2026-12-11 campaign responses.  For every stored response it
records whether the response carries a throat impedance, how many stored bins are inside
the frozen 900-5600 Hz load band and how many of those are finite, the minimum Re(z),
the frozen numeric load term, and the recorded ``fit_load`` / ``fit_size`` /
``fitness_id``.  It then quantifies whether the load term changes the F ordering by
ranking the recorded-F rows with and without the load contribution.

It also replays the pre-A1 formulas (kept verbatim below) against the current
implementation and against the recorded terms, so the additive support keys are proven
not to change fitness or any pre-existing term.

    .venv\\Scripts\\python.exe tools/analysis/f_home_support_audit.py --out <audit.md>

Exit codes: 0 all rows supported / replay-exact / recorded-exact; 2 replay or recorded
mismatch; 3 at least one row has unsupported load or size input.  The script never
launches a solve, a mesher, a controller or a queue job, and never writes into ``runs``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from hornlab_search.metrics import home_measurement as hm  # noqa: E402
from hornlab_search.search import home_fitness as hf  # noqa: E402
from hornlab_search.search import outcomes  # noqa: E402
from hornlab_search.types import Evaluation  # noqa: E402

#: The real P1 / neck-screen cohort: five multi-row runs plus twelve single-row neck runs.
COHORT_RUNS = (
    "20261211T002017Z-screen-ad8ae2",
    "20261211T003653Z-screen-b5551e",
    "20261211T011003Z-screen-24eb2d",
    "20261211T013215Z-screen-07c25c",
    "20261211T013344Z-screen-8a646a",
    "20261211T013521Z-screen-31309e",
    "20261211T013703Z-screen-65dd69",
    "20261211T013856Z-screen-e2a689",
    "20261211T014048Z-screen-d921a8",
    "20261211T014213Z-screen-b75ba6",
    "20261211T014352Z-screen-2709d2",
    "20261211T014532Z-screen-d67d15",
    "20261211T014717Z-screen-23be51",
    "20261211T014902Z-screen-5e0490",
    "20261211T015045Z-screen-5467b1",
    "20261211T015220Z-screen-0b19f9",
    "20261211T022459Z-screen-c0ec91",
)

_OLD_LOAD_BAND_HZ = (900.0, 5600.0)
_OLD_LOAD_THRESHOLD = 0.5
_OLD_LOAD_SCALE = 0.15
_OLD_FITNESS_ID = "home_w1_v1"
_OLD_FITNESS_CAP = 500.0
_OLD_UNMEASURED_FITNESS = 700.0
_OLD_RMS_SCALE_DEG = 3.0
_OLD_MISS_SCALE_DEG = 5.0
_OLD_MISS_WEIGHT = 2.0
_OLD_LOAD_WEIGHT = 1.0 / 3.0


def _old_finite(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _old_load_deficit(freqs_hz, z_throat):
    """Frozen pre-A1 ``home_fitness.load_deficit`` (numeric identity reference)."""
    if z_throat is None:
        return 0.0, None
    f = np.asarray(freqs_hz, dtype=float)
    re = np.real(np.asarray(z_throat))
    band = (f >= _OLD_LOAD_BAND_HZ[0]) & (f <= _OLD_LOAD_BAND_HZ[1]) & np.isfinite(re)
    if not band.any():
        return 0.0, None
    d = np.clip(_OLD_LOAD_THRESHOLD - re[band], 0.0, None)
    value = (0.6 * math.sqrt(float(np.mean(d * d))) + 0.4 * float(d.max())) / _OLD_LOAD_SCALE
    return float(value), float(re[band].min())


def _old_home_w1_fitness(resp, size_penalty: float = 0.0) -> tuple[float, dict]:
    """Frozen pre-A1 ``home_fitness.home_w1_fitness`` (numeric identity reference)."""
    m = hm.measure_home(h_freqs_hz=resp.freqs_hz, h_angles_deg=resp.h_angles_deg, h_spl_db=resp.spl_h_db,
                        v_freqs_hz=resp.freqs_hz, v_angles_deg=resp.v_angles_deg, v_spl_db=resp.spl_v_db,
                        policy=hm.HOME_POLICY_V1)
    terms: dict = {"fitness_id": _OLD_FITNESS_ID, "w1_profile_id": m.policy_id,
                   "w1_status": m.status}
    for name, plane in (("h", m.h), ("v", m.v)):
        terms[f"w1_{name}_status"] = plane.status
        terms[f"w1_{name}_mean_deg"] = _old_finite(plane.mean.value) if plane.status == hm.STATUS_VALID else None
        terms[f"w1_{name}_rms_deg"] = _old_finite(plane.rms.value) if plane.status == hm.STATUS_VALID else None
        terms[f"w1_{name}_miss_deg"] = _old_finite(plane.miss.value) if plane.status == hm.STATUS_VALID else None
    size = _old_finite(size_penalty) or 0.0
    key = hm.measurement_order_key(m)
    if key.worst_plane_rms_deg is None:
        terms.update({"fit_raw": _OLD_UNMEASURED_FITNESS, "fit_saturated": False, "fit_size": size,
                      "fit_reason": key.reason or m.reason})
        return _OLD_UNMEASURED_FITNESS, terms
    worst, sym = float(key.worst_plane_rms_deg), float(key.symmetric_rms_deg)
    a1 = 0.5 * worst / _OLD_RMS_SCALE_DEG + 0.5 * sym / _OLD_RMS_SCALE_DEG
    miss_h = terms["w1_h_miss_deg"] or 0.0
    miss_v = terms["w1_v_miss_deg"] or 0.0
    miss = _OLD_MISS_WEIGHT * ((miss_h / _OLD_MISS_SCALE_DEG) ** 2 + (miss_v / _OLD_MISS_SCALE_DEG) ** 2)
    load, min_re = _old_load_deficit(resp.freqs_hz, getattr(resp, "z_throat", None))
    raw = a1 + _OLD_LOAD_WEIGHT * load + miss + size
    fit = min(raw, _OLD_FITNESS_CAP)
    terms.update({"w1_worst_rms_deg": worst, "w1_sym_rms_deg": sym, "fit_A1": a1,
                  "fit_load": load, "fit_min_re_z": min_re, "fit_angle_miss": miss, "fit_size": size,
                  "fit_raw": raw, "fit_saturated": raw > _OLD_FITNESS_CAP})
    return float(fit), terms


def _pre_existing_terms_equal(old: dict, new: dict) -> list[str]:
    problems: list[str] = []
    for key, old_value in old.items():
        if key not in new:
            problems.append(f"missing term {key!r}")
            continue
        new_value = new[key]
        if isinstance(old_value, float):
            if not isinstance(new_value, (int, float)) or isinstance(new_value, bool):
                problems.append(f"term {key!r} type changed: {old_value!r} -> {new_value!r}")
            elif new_value != old_value:
                problems.append(f"term {key!r} drifted: {old_value!r} -> {new_value!r}")
        elif new_value != old_value:
            problems.append(f"term {key!r} drifted: {old_value!r} -> {new_value!r}")
    return problems


def _rows(run_dir: Path) -> dict[str, dict]:
    path = run_dir / "search.ndjson"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    return {str(row["design_hash"]): row for row in rows}


def _outcome(row: dict) -> str:
    ev = Evaluation(design_hash=str(row.get("design_hash") or ""), design=None,
                    mesh_hash=str(row.get("mesh_hash") or ""), solve_hash=str(row.get("solve_hash") or ""),
                    objective=float(row.get("objective") or 0.0), terms=dict(row.get("terms") or {}),
                    metrics=None, mesh=None, outcome=None, error=str(row.get("error") or ""))
    return outcomes.classify(ev).category


def _rank(values: list[float]) -> list[float]:
    """Average-tie 1-based ranks (lower value = better rank)."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def audit(runs_root: Path) -> tuple[list[dict], dict, int]:
    rows: list[dict] = []
    replay_failures: list[str] = []
    for run in COHORT_RUNS:
        run_dir = runs_root / run
        recorded = _rows(run_dir)
        for path in sorted(run_dir.glob("designs/*/response.npz")):
            design_hash = path.parent.name
            row = recorded.get(design_hash)
            if row is None:
                replay_failures.append(f"{run}/{design_hash}: response has no search.ndjson row")
                continue
            with np.load(path, allow_pickle=False) as npz:
                freqs = np.asarray(npz["freqs_hz"], dtype=float)
                resp = SimpleNamespace(
                    freqs_hz=freqs,
                    h_angles_deg=np.asarray(npz["h_angles_deg"]),
                    v_angles_deg=np.asarray(npz["v_angles_deg"]),
                    spl_h_db=np.asarray(npz["spl_h_db"]),
                    spl_v_db=np.asarray(npz["spl_v_db"]),
                    z_throat=np.asarray(npz["z_throat"]) if "z_throat" in npz.files else None,
                )
                meta: dict = {}
                if "meta" in npz.files:
                    try:
                        parsed = json.loads(str(npz["meta"]))
                    except (TypeError, ValueError):
                        parsed = {}
                    if isinstance(parsed, dict):
                        meta = parsed
            freq_hash = hashlib.sha1(np.ascontiguousarray(freqs).tobytes()).hexdigest()[:10]
            terms = dict(row.get("terms") or {})
            size_penalty = terms.get("size_penalty", 0.0)
            support = hm.fit_input_support(freqs, resp.z_throat, size_penalty,
                                           band_lo_hz=_OLD_LOAD_BAND_HZ[0],
                                           band_hi_hz=_OLD_LOAD_BAND_HZ[1])
            old_fit, old_terms = _old_home_w1_fitness(resp, size_penalty=size_penalty)
            new_fit, new_terms = hf.home_w1_fitness(resp, size_penalty=size_penalty)
            if new_fit != old_fit:
                replay_failures.append(f"{run}/{design_hash}: fitness {new_fit!r} != old {old_fit!r}")
            replay_failures.extend(
                f"{run}/{design_hash}: {problem}"
                for problem in _pre_existing_terms_equal(old_terms, new_terms)
            )
            if (support.load_status != new_terms["fit_load_status"]
                    or support.load_n_band_bins != new_terms["fit_load_n_band"]
                    or support.load_n_finite != new_terms["fit_load_n_finite"]
                    or support.load_min_re_z != new_terms["fit_load_min_re_z"]):
                replay_failures.append(f"{run}/{design_hash}: support helper and terms disagree")

            fit_recorded = bool(terms.get("fitness_id"))
            recorded_match: bool | None = None
            if fit_recorded:
                rec_load = terms.get("fit_load")
                rec_size = terms.get("fit_size")
                rec_raw = terms.get("fit_raw")
                numeric = all(isinstance(v, (int, float)) and not isinstance(v, bool)
                              for v in (rec_load, rec_size, rec_raw))
                recorded_match = bool(
                    numeric
                    and float(rec_load) == new_terms["fit_load"]
                    and float(rec_size) == new_terms["fit_size"]
                    and abs(float(rec_raw) - float(new_terms["fit_raw"])) <= 1e-12
                )
                if not recorded_match:
                    replay_failures.append(
                        f"{run}/{design_hash}: recorded terms do not match replay "
                        f"(load {rec_load!r} vs {new_terms['fit_load']!r}, "
                        f"size {rec_size!r} vs {new_terms['fit_size']!r}, "
                        f"raw {rec_raw!r} vs {new_terms['fit_raw']!r})"
                    )
                if _old_finite(terms.get("J_v11")) is None:
                    replay_failures.append(f"{run}/{design_hash}: F row lacks a finite J_v11 label")

            rows.append({
                "run": run,
                "design_hash": design_hash,
                "outcome": _outcome(row),
                "cached": bool(row.get("cached")),
                "error": str(row.get("error") or ""),
                "source_motion": str(meta.get("source_motion")),
                "quadrants": str(meta.get("quadrants")),
                "mesh_scale": str(meta.get("mesh_scale")),
                "distance_m": str(meta.get("distance_m")),
                "freq_hash": freq_hash,
                "n_freqs": int(freqs.size),
                "angle_key": f"{resp.h_angles_deg.size}/{resp.v_angles_deg.size}",
                "z_present": resp.z_throat is not None,
                "n_band": support.load_n_band_bins,
                "n_finite": support.load_n_finite,
                "min_re_z": support.load_min_re_z,
                "load": new_terms.get("fit_load") if "fit_load" in new_terms else None,
                "load_status": support.load_status,
                "load_reason": support.load_reason,
                "size_status": support.size_status,
                "size_reason": support.size_reason,
                "fit_recorded": fit_recorded,
                "fitness_id": terms.get("fitness_id"),
                "recorded_fit_load": terms.get("fit_load"),
                "recorded_fit_size": terms.get("fit_size"),
                "recorded_fit_raw": terms.get("fit_raw"),
                "recorded_J_v11": terms.get("J_v11"),
                "new_fit": new_fit,
                "new_fit_raw": new_terms["fit_raw"],
                "saturated": bool(new_terms["fit_saturated"]),
                "replay_ok": True,
                "recorded_match": recorded_match,
            })

    # Rank effect on the rows that actually recorded F and were measured.  Use the capped
    # fitness (the value the optimiser sees) on both sides so the comparison is exact even
    # if a row saturates.
    eligible = [r for r in rows if r["fit_recorded"] and r["new_fit_raw"] < hf.UNMEASURED_FITNESS]
    with_load = [min(r["new_fit_raw"], hf.FITNESS_CAP) for r in eligible]
    without_load = [min(r["new_fit_raw"] - (1.0 / 3.0) * (r["load"] or 0.0), hf.FITNESS_CAP)
                    for r in eligible]
    r_with = _rank(with_load)
    r_without = _rank(without_load)
    deltas = [r_without[i] - r_with[i] for i in range(len(eligible))]
    changed = [i for i, delta in enumerate(deltas) if abs(delta) > 1e-12]
    delta_counts: dict[float, int] = {}
    for delta in deltas:
        key = round(float(delta), 6)
        delta_counts[key] = delta_counts.get(key, 0) + 1
    if len(eligible) > 1 and len(set(with_load)) > 1 and len(set(without_load)) > 1:
        spearman = float(np.corrcoef(r_with, r_without)[0, 1])
    else:
        spearman = 1.0
    rank_summary = {
        "eligible": len(eligible),
        "with_load": with_load,
        "without_load": without_load,
        "rank_with": r_with,
        "rank_without": r_without,
        "deltas": deltas,
        "changed": changed,
        "worst_abs_delta": max((abs(d) for d in deltas), default=0.0),
        "delta_counts": delta_counts,
        "spearman": spearman,
    }

    identity_counts: dict[tuple[str, ...], int] = {}
    for r in rows:
        key = (r["source_motion"], r["quadrants"], r["mesh_scale"], r["distance_m"])
        identity_counts[key] = identity_counts.get(key, 0) + 1
    fit_rows = [r for r in rows if r["fit_recorded"]]

    summary = {
        "n_responses": len(rows),
        "n_runs": len(COHORT_RUNS),
        "observation_identity": {
            "/".join(key): count for key, count in sorted(identity_counts.items())
        },
        "f_freq_hashes": sorted({r["freq_hash"] for r in fit_rows}),
        "f_n_freqs": sorted({r["n_freqs"] for r in fit_rows}),
        "f_angle_keys": sorted({r["angle_key"] for r in fit_rows}),
        "n_outcomes": {key: sum(1 for r in rows if r["outcome"] == key)
                       for key in sorted({r["outcome"] for r in rows})},
        "n_z_present": sum(1 for r in rows if r["z_present"]),
        "n_load_valid": sum(1 for r in rows if r["load_status"] == hm.STATUS_VALID),
        "n_load_full": sum(1 for r in rows if r["load_status"] == hm.STATUS_VALID
                           and r["n_finite"] == r["n_band"] and r["n_band"] > 0),
        "n_load_positive": sum(1 for r in rows if (r["load"] or 0.0) > 0.0),
        "n_fit_recorded": sum(1 for r in rows if r["fit_recorded"]),
        "n_f_recomputable_measured": sum(1 for r in rows if r["new_fit_raw"] < hf.UNMEASURED_FITNESS),
        "n_load_term_present": sum(1 for r in rows if r["load"] is not None),
        "n_cached": sum(1 for r in rows if r["cached"]),
        "n_saturated": sum(1 for r in rows if r["saturated"]),
        "n_size_valid": sum(1 for r in rows if r["size_status"] == hm.STATUS_VALID),
        "n_size_nonfinite": sum(1 for r in rows if r["size_status"] == hm.STATUS_FAILED),
        "load_min": min((r["min_re_z"] for r in rows if r["min_re_z"] is not None), default=None),
        "load_max": max((r["min_re_z"] for r in rows if r["min_re_z"] is not None), default=None),
        "rank": rank_summary,
        "replay_failures": replay_failures,
        "runs": {},
    }
    for run in COHORT_RUNS:
        sub = [r for r in rows if r["run"] == run]
        summary["runs"][run] = {
            "n": len(sub),
            "outcomes": {key: sum(1 for r in sub if r["outcome"] == key)
                         for key in sorted({r["outcome"] for r in sub})},
            "n_fit_recorded": sum(1 for r in sub if r["fit_recorded"]),
            "n_load_valid": sum(1 for r in sub if r["load_status"] == hm.STATUS_VALID),
            "n_load_positive": sum(1 for r in sub if (r["load"] or 0.0) > 0.0),
            "min_re_z": min((r["min_re_z"] for r in sub if r["min_re_z"] is not None), default=None),
            "max_load": max((r["load"] or 0.0) for r in sub),
        }
    if len(rows) != 127:
        replay_failures.append(f"cohort has {len(rows)} stored responses, expected 127")
    exit_code = 0
    if replay_failures:
        exit_code = 2
    if any(r["load_status"] != hm.STATUS_VALID or r["size_status"] == hm.STATUS_FAILED for r in rows):
        exit_code = 3
    return rows, summary, exit_code


def _fmt(value, digits: int = 6) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.{digits}g}"
    return str(value)


def render(rows: list[dict], summary: dict) -> str:
    out: list[str] = []
    out.append("# Home F support / materiality audit (2026-12-11 cohort)")
    out.append("")
    out.append("Read-only audit of the real P1 + neck-screen responses. No solve, mesh, GPU, "
               "queue or artifact write.")
    out.append("")
    out.append("## Summary")
    out.append("")
    out.append(f"- runs: {summary['n_runs']}")
    out.append(f"- stored responses: {summary['n_responses']}")
    out.append(f"- outcome categories: {summary['n_outcomes']}")
    out.append(f"- z_throat present: {summary['n_z_present']}/{summary['n_responses']}")
    out.append(f"- load support valid: {summary['n_load_valid']}/{summary['n_responses']}")
    out.append(f"- full finite in-band support: {summary['n_load_full']}/{summary['n_responses']}")
    out.append(f"- load > 0: {summary['n_load_positive']}/{summary['n_responses']}")
    out.append(f"- recorded F rows: {summary['n_fit_recorded']}/{summary['n_responses']}")
    out.append(f"- measured rows with a recomputable F (<700): "
               f"{summary['n_f_recomputable_measured']}/{summary['n_responses']}")
    out.append(f"- rows with a computed load term: {summary['n_load_term_present']}/{summary['n_responses']}")
    out.append(f"- cached rows replayed: {summary['n_cached']}/{summary['n_responses']}")
    out.append(f"- saturated F rows: {summary['n_saturated']}")
    out.append(f"- size support valid: {summary['n_size_valid']}/{summary['n_responses']}; "
               f"non-finite size: {summary['n_size_nonfinite']}")
    out.append(f"- min Re(z) range in band: {_fmt(summary['load_min'])} .. {_fmt(summary['load_max'])}")
    out.append("")
    out.append("### Observation identity")
    out.append("")
    out.append(f"- unique (source_motion/quadrants/mesh_scale/distance_m): "
               f"{summary['observation_identity']}")
    out.append(f"- recorded-F frequency-grid hashes: {summary['f_freq_hashes']} "
               f"(n_freqs {summary['f_n_freqs']})")
    out.append(f"- recorded-F angular grid (H/V samples): {summary['f_angle_keys']}")
    out.append("")
    rank = summary["rank"]
    out.append("### Rank effect of the load term (recorded-F measured rows)")
    out.append("")
    out.append(f"- eligible rows: {rank['eligible']}")
    out.append(f"- worst |rank delta| (load vs load=0): {_fmt(rank['worst_abs_delta'], 3)}")
    out.append(f"- rank delta distribution: {rank['delta_counts']}")
    out.append(f"- rows changing rank: {len(rank['changed'])}")
    out.append(f"- Spearman rank correlation: {_fmt(rank['spearman'], 12)}")
    if rank["changed"]:
        out.append("")
        out.append("| changed row | run | design | load | F | rank(load) | rank(load=0) | delta |")
        out.append("|---|---|---|---|---|---|---|---|")
        for idx in rank["changed"]:
            row = [r for r in rows if r["fit_recorded"] and r["new_fit_raw"] < hf.UNMEASURED_FITNESS][idx]
            out.append(f"| {idx} | {row['run']} | {row['design_hash']} | {_fmt(row['load'])} | "
                       f"{_fmt(row['new_fit_raw'])} | {_fmt(rank['rank_with'][idx], 3)} | "
                       f"{_fmt(rank['rank_without'][idx], 3)} | {_fmt(rank['deltas'][idx], 3)} |")
    out.append("")
    out.append("## Per-run counts")
    out.append("")
    out.append("| run | responses | outcomes | F rows | load valid | load>0 | min Re z | max load |")
    out.append("|---|---|---|---|---|---|---|---|")
    for run, r in summary["runs"].items():
        out.append(f"| {run} | {r['n']} | {r['outcomes']} | {r['n_fit_recorded']} | "
                   f"{r['n_load_valid']} | {r['n_load_positive']} | {_fmt(r['min_re_z'])} | "
                   f"{_fmt(r['max_load'])} |")
    out.append("")
    out.append("## Per-row table")
    out.append("")
    out.append("| run | design | outcome | cached | z | n_band | n_finite | min Re z | load | load>0 | "
               "load status | size status | F recorded | fitness_id | rec fit_load | rec fit_size | "
               "rec fit_raw | rec J_v11 | saturated | replay |")
    out.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        out.append(
            f"| {r['run']} | {r['design_hash']} | {r['outcome']} | {int(r['cached'])} | "
            f"{int(r['z_present'])} | "
            f"{r['n_band']} | {r['n_finite']} | {_fmt(r['min_re_z'])} | {_fmt(r['load'])} | "
            f"{int((r['load'] or 0.0) > 0.0)} | "
            f"{r['load_status']} | {r['size_status']} | {int(r['fit_recorded'])} | "
            f"{_fmt(r['fitness_id'])} | {_fmt(r['recorded_fit_load'])} | "
            f"{_fmt(r['recorded_fit_size'])} | {_fmt(r['recorded_fit_raw'])} | "
            f"{_fmt(r['recorded_J_v11'])} | {int(r['saturated'])} | "
            f"{'ok' if r['recorded_match'] in (None, True) else 'MISMATCH'} |"
        )
    out.append("")
    out.append("## Replay equality")
    out.append("")
    out.append(f"- pre-existing-term / fitness failures: {len(summary['replay_failures'])}")
    if summary["replay_failures"]:
        for failure in summary["replay_failures"][:50]:
            out.append(f"  - {failure}")
    else:
        out.append("- all 127 responses: current fitness and every pre-existing term are "
                   "numerically identical to the frozen pre-A1 formulas; recorded F terms match.")
    out.append("")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs-root", default=str(REPO / "runs"),
                        help="runs/ root (read-only)")
    parser.add_argument("--out", default="", help="write the markdown audit table here")
    args = parser.parse_args(argv)

    rows, summary, exit_code = audit(Path(args.runs_root))
    text = render(rows, summary)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")
        print(f"audit table: {out_path}")
    else:
        print(text)
    print(f"responses={summary['n_responses']} load_valid={summary['n_load_valid']} "
          f"fit_rows={summary['n_fit_recorded']} load_positive={summary['n_load_positive']} "
          f"rank_changed={len(summary['rank']['changed'])} "
          f"replay_failures={len(summary['replay_failures'])}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
