"""CPU-only C5 audit: replayable loading labels on archived responses (read-only).

Samples strongest and weakest rows from at least two current compatible cohorts (by run
``config_name``/``family``), computes the solver-free loading labels on 700-1000 Hz and
900-5600 Hz from stored ``response.npz`` files, and reports coverage/completeness.  It never
writes to a run directory, never calls a mesher or solver and never fabricates missing values.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from hornlab_search.metrics.loading_labels import (
    BAND_HOME,
    BAND_LF,
    loading_label_from_arrays,
    loading_score_fractions,
)
from hornlab_search.objective.replay import brief_from_config
from hornlab_search.solve.cache import load_response

CHECK_FREQS = (700.0, 800.0, 900.0, 1000.0)


def _freq_status(label: dict, hz: float) -> dict:
    sampled = label.get("sampled_frequencies_hz") or []
    for v in sampled:
        if abs(float(v) - hz) <= 1e-6 * max(1.0, hz):
            return {"hz": hz, "status": "sampled"}
    brackets = []
    for key in ("bracket_lo_hz", "bracket_hi_hz"):
        br = label.get(key)
        if br and br[0] is not None and br[1] is not None and br[0] <= hz <= br[1]:
            brackets.append({"source": key, "bracket_hz": br})
    if brackets:
        return {"hz": hz, "status": "bracketed_not_interpolated",
                "brackets": brackets,
                "max_bracket_gap_oct": max(
                    (float(np.log2(b["bracket_hz"][1] / b["bracket_hz"][0]))
                     if b["bracket_hz"][1] > b["bracket_hz"][0] else 0.0)
                    for b in brackets)}
    return {"hz": hz, "status": "unsupported_no_bracket"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", type=Path, default=Path("runs"))
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--max-runs", type=int, default=400)
    ap.add_argument("--cohorts", type=int, default=2)
    ap.add_argument("--per-run-rows", type=int, default=2)
    args = ap.parse_args(argv)
    cohorts: dict[str, dict] = {}
    scanned = 0
    for run in sorted((p for p in args.runs_dir.iterdir() if p.is_dir()), reverse=True):
        if len(cohorts) >= args.cohorts or scanned >= args.max_runs:
            break
        run_json = run / "run.json"
        ndjson = run / "search.ndjson"
        if not run_json.exists() or not ndjson.exists():
            continue
        try:
            meta = json.loads(run_json.read_text(encoding="utf-8"))
            lines = ndjson.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception:
            continue
        config_name = str(meta.get("config_name") or meta.get("family") or run.name)
        family = str(meta.get("family") or "")
        cohort_key = f"{config_name}|{family}"
        scanned += 1
        if cohort_key not in cohorts and len(cohorts) >= args.cohorts:
            continue
        rows_here = 0
        for line in lines:
            if rows_here >= args.per_run_rows:
                break
            try:
                rec = json.loads(line)
            except Exception:
                continue
            if not isinstance(rec, dict) or not rec.get("ok"):
                continue
            dh = rec.get("design_hash")
            resp_path = run / "designs" / str(dh) / "response.npz"
            if not resp_path.exists():
                continue
            try:
                resp = load_response(resp_path)
            except Exception:
                continue
            if getattr(resp, "z_throat", None) is None:
                continue
            ident = {"run_id": run.name, "design_hash": dh, "family": family,
                     "config_name": config_name,
                     "solve_hash": rec.get("solve_hash"), "mesh_hash": rec.get("mesh_hash"),
                     "mode": rec.get("mode")}
            lf = loading_label_from_arrays(resp.freqs_hz, resp.z_throat, band=BAND_LF,
                                           source_identity=ident)
            home = loading_label_from_arrays(resp.freqs_hz, resp.z_throat, band=BAND_HOME,
                                             source_identity=ident)
            load_weight = 1.0
            try:
                brief = brief_from_config(run / "config.yaml")
                load_weight = float((brief.weights or {}).get("load", 1.0))
            except Exception:
                pass
            fractions = loading_score_fractions(
                rec.get("terms") or {}, objective=rec.get("objective"),
                load_weight=load_weight)
            cohorts.setdefault(cohort_key, {"key": cohort_key, "rows": []})
            cohorts[cohort_key]["rows"].append({
                "run_id": run.name, "design_hash": dh, "objective": rec.get("objective"),
                "fitness_id": (rec.get("terms") or {}).get("fitness_id"),
                "frequency_count": int(np.asarray(resp.freqs_hz).size),
                "lf_700_1000": lf.to_dict(), "home_900_5600": home.to_dict(),
                "score_fractions": fractions,
                "checked_frequency_flags": {
                    "lf_700_1000": [_freq_status(lf.to_dict(), hz) for hz in CHECK_FREQS],
                },
            })
            rows_here += 1
    cohort_reports = []
    for key, cohort in cohorts.items():
        rows = cohort["rows"]
        if not rows:
            continue
        by_obj = sorted(rows, key=lambda r: (r["objective"] is None, r["objective"]))
        sampled = []
        if by_obj:
            sampled.append(("strongest", by_obj[0]))
            if len(by_obj) > 1:
                sampled.append(("weakest", by_obj[-1]))
            if len(by_obj) > 2:
                sampled.append(("middle", by_obj[len(by_obj) // 2]))
        lf_complete = sum(1 for r in rows if r["lf_700_1000"]["complete"])
        home_complete = sum(1 for r in rows if r["home_900_5600"]["complete"])
        cohort_reports.append({
            "cohort": key, "n_rows": len(rows),
            "lf_complete": lf_complete, "home_complete": home_complete,
            "frequency_counts": sorted({r["frequency_count"] for r in rows}),
            "all_rows": [{"run_id": r["run_id"], "design_hash": r["design_hash"],
                          "objective": r["objective"], "frequency_count": r["frequency_count"],
                          "lf_status": r["lf_700_1000"]["status"],
                          "lf_complete": r["lf_700_1000"]["complete"],
                          "lf_n_finite": r["lf_700_1000"]["n_finite_in_band"],
                          "lf_reasons": r["lf_700_1000"]["completeness_reasons"],
                          "home_complete": r["home_900_5600"]["complete"],
                          "home_min_r": r["home_900_5600"]["min_r"],
                          "frequency_axis": r["lf_700_1000"].get("frequency_axis")}
                         for r in rows],
            "sampled": [{"role": role, **r} for role, r in sampled],
        })
    lf_total = sum(c["n_rows"] for c in cohort_reports)
    lf_complete_total = sum(c["lf_complete"] for c in cohort_reports)
    report = {
        "schema": "loading-label-c5-audit-v1",
        "runs_scanned": scanned,
        "cohorts": cohort_reports,
        "n_cohorts": len(cohort_reports),
        "n_rows_sampled": lf_total,
        "lf_700_1000_complete_rows": lf_complete_total,
        "lf_700_1000_status": ("TESTED_PARTIAL" if lf_complete_total > 0
                               and lf_complete_total < lf_total else
                               ("TESTED" if lf_complete_total == lf_total and lf_total > 0
                                else "NOT TESTED")),
        "proposed_verification_frequency_additions_hz": (
            list(CHECK_FREQS) if lf_complete_total == 0 else []),
        "note": ("labels are solver-free replays from stored response.npz; a sparse screen grid "
                 "is reported as incomplete and never filled or extrapolated. No new solve is "
                 "authorized by this audit."),
    }
    text = json.dumps(report, indent=1, sort_keys=True)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "cohorts"}, indent=1,
                     sort_keys=True))
    return 0 if cohort_reports else 1


if __name__ == "__main__":
    raise SystemExit(main())
