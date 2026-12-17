"""QD archive elite selection - offline CPU orchestration and CLI.

Usage (read-only sidecar; no solver, no GPU, no archive writes):
  python -m hornlab_search.design_intelligence.qd_portfolio census ...
  python -m hornlab_search.design_intelligence.qd_portfolio raw-screen ...
  python -m hornlab_search.design_intelligence.qd_portfolio descriptors ...
  python -m hornlab_search.design_intelligence.qd_portfolio select ...
  python -m hornlab_search.design_intelligence.qd_portfolio replay ...
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import sqlite3
import sys
import time
from collections import Counter
from pathlib import Path

from . import qd_acoustics as A
from . import qd_geometry as G
from . import qd_selection as S

POLICY_SCHEMA = "qd-portfolio-policy-v1"

QUARANTINE_RUN_PREFIXES = (
    "20261026T020452Z-screen-03ede0", "20261025T191415Z-screen-335571",
    "20261121T031239Z-screen-5f5b94", "20261214T173611Z-screen-b2e150",
    "20261214T173647Z-screen-bccf9f", "20261214T173717Z-screen-6d66af",
)

PROFILES = {
    "home_80x50": {
        "band_id": "home_80x50",
        "h": {"band_lo_hz": 900.0, "band_hi_hz": 8000.0, "angle_lo_deg": 75.0, "angle_hi_deg": 85.0},
        "v": {"band_lo_hz": 1600.0, "band_hi_hz": 8000.0, "angle_lo_deg": 45.0, "angle_hi_deg": 55.0},
    },
    "research_80x60": {
        "band_id": "research_80x60_proposed_view",
        "h": {"band_lo_hz": 900.0, "band_hi_hz": 8000.0, "angle_lo_deg": 75.0, "angle_hi_deg": 85.0},
        "v": {"band_lo_hz": 1600.0, "band_hi_hz": 8000.0, "angle_lo_deg": 55.0, "angle_hi_deg": 65.0},
    },
}


def default_policy() -> dict:
    cohorts = [
        {"id": "primary_36mm_80x50_g500", "profile": "home_80x50",
         "filters": {"tier": "screen", "grid": "500093b8cb6508f2", "distance_m": 10.0,
                     "driver_exit_radius_mm": 18.0},
         "display_cap": 25},
        {"id": "x12p7_80x50_g526f", "profile": "home_80x50",
         "filters": {"brief_like": "%80x50%", "brief_not_like": ["%_a7%", "%a14p5%"],
                     "grid": "526f55338d4a96db", "distance_m": 10.0,
                     "driver_exit_radius_mm": 12.7},
         "display_cap": 2},
        {"id": "x12p7_80x50_g3d4a", "profile": "home_80x50",
         "filters": {"brief_like": "%80x50%", "brief_not_like": ["%_a7%", "%a14p5%"],
                     "grid": "3d4a51e95ce14938", "distance_m": 10.0,
                     "driver_exit_radius_mm": 12.7},
         "display_cap": 1},
        {"id": "x12p7_80x50_g1a42", "profile": "home_80x50",
         "filters": {"brief_like": "%80x50%", "grid": "1a42500e4c52a7ba", "distance_m": 10.0,
                     "driver_exit_radius_mm": 12.7},
         "display_cap": 0},
        {"id": "x18_80x60_g110dc", "profile": "research_80x60",
         "filters": {"brief_like": "%80x60%", "grid": "110dc229a9094298", "distance_m": 10.0,
                     "driver_exit_radius_mm": 18.0},
         "display_cap": 0, "flag": "scale_relabel_unverified"},
        {"id": "x18_80x60_g856d", "profile": "research_80x60",
         "filters": {"brief_like": "%80x60%", "grid": "856d4e51db3be122", "distance_m": 10.0,
                     "driver_exit_radius_mm": 18.0},
         "display_cap": 0, "flag": "scale_relabel_unverified"},
        {"id": "x18_80x60_g8886", "profile": "research_80x60",
         "filters": {"brief_like": "%80x60%", "grid": "8886144e1778616c", "distance_m": 10.0,
                     "driver_exit_radius_mm": 18.0},
         "display_cap": 2},
        {"id": "x18_80x60_ge2bc", "profile": "research_80x60",
         "filters": {"brief_like": "%80x60%", "grid": "e2bc1241e11a1179", "distance_m": 10.0,
                     "driver_exit_radius_mm": 18.0},
         "display_cap": 0, "flag": "scale_relabel_unverified"},
        {"id": "x18_80x60_gdd18", "profile": "research_80x60",
         "filters": {"brief_like": "%80x60%", "grid": "dd18b89f97d4d6be", "distance_m": 10.0,
                     "driver_exit_radius_mm": 18.0},
         "display_cap": 0},
        {"id": "x25p4_2in_80x50_control", "profile": "home_80x50",
         "filters": {"brief_like": "%2in%", "distance_m": 10.0,
                     "driver_exit_radius_mm": 25.4},
         "display_cap": 0},
    ]
    return {
        "schema": POLICY_SCHEMA,
        "policy_id": "qd-portfolio-policy-2026-12-16-v1",
        "profiles": PROFILES,
        "default_profile": "home_80x50",
        "cohorts": cohorts,
        "quality_floor": {"soft_rms_reference_deg": 5.0, "require_complete_w1": True},
        "severe_failure": {"hf_excursion_deg": 15.0, "hf_min_deg": 20.0,
                           "lobe_outside_db": -1.0, "loading_min_re_z": 0.0},
        "known_controls": {
            "e914a2d42736": {"qualified": False, "label": "known_hf_failure_H42.6_at_16k_verify_a058b7"},
            "024a01a2a8da": {"qualified": False, "label": "scale_identity_unresolved_P1_700refusal"},
            "570524569ede": {"qualified": False, "label": "control_X08_low_Re_0.12_0.16_near_crossover"},
        },
        "selection": {"limit": 30, "regret_band_deg": 1.0,
                      "portfolio_quality_envelope_deg": 5.0,
                      "regret_bands_sensitivity": [0.5, 1.0, 2.0],
                      "cvt_cells": [30, 60, 120], "cvt_seed": 20261216,
                      "pareto_eps": [0.25, 0.25, 0.05, 10.0]},
        "quarantine_run_prefixes": list(QUARANTINE_RUN_PREFIXES),
        "geometry_policy_default": "P1",
        "raw_replay": {"require_selected": True,
                       "parity_tol": {"mean_deg": 1.0, "rms_deg": 0.6}},
        "frozen_utc": "2026-12-16",
        "note": "80x60 window is a proposed research view, not a registered production policy id; "
                "primary evidence is HOME_POLICY_V1 on the exact compatible stratum.",
    }


def _profile_view(policy: dict, profile_name: str) -> dict:
    view = dict(policy)
    profiles = policy.get("profiles") or {}
    view["profile"] = profiles.get(profile_name, profiles.get(policy.get("default_profile", "home_80x50"), {}))
    return view


def _sql_filters(filters: dict) -> tuple[str, list]:
    parts, params = [], []
    for k, v in filters.items():
        if k == "brief_like":
            parts.append("o.brief_name LIKE ?")
            params.append(v)
        elif k == "brief_not_like":
            for pat in (v if isinstance(v, list) else [v]):
                parts.append("(o.brief_name IS NULL OR o.brief_name NOT LIKE ?)")
                params.append(pat)
        else:
            parts.append(f"o.{k} = ?")
            params.append(v)
    return " AND ".join(parts), params


def _parse_json(v, default=None):
    if v is None:
        return default
    if isinstance(v, (dict, list)):
        return v
    try:
        return json.loads(v)
    except (TypeError, ValueError):
        return default


def _row_digest(row: dict) -> str:
    keep = {k: row.get(k) for k in sorted(row) if k not in ("metrics_indexed", "metrics")}
    return hashlib.sha256(json.dumps(keep, sort_keys=True, separators=(",", ":"),
                                     default=str).encode("utf-8")).hexdigest()


def read_live_census(root: Path, policy: dict, out_dir: Path) -> dict:
    """Read live.db in one read-only transaction; write frozen census ledger + summary."""
    root = Path(root)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    db = root / "runs" / "explorer" / "live.db"
    con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("BEGIN")
    meta = {r["key"]: r["value"] for r in con.execute("SELECT key, value FROM meta")}
    revision = int(meta.get("revision", "0"))
    content_sha = meta.get("content_sha")
    rows_out = []
    cohort_stats = {}
    t0 = time.time()
    for cohort in policy["cohorts"]:
        where, params = _sql_filters(cohort["filters"])
        sql = (f"SELECT o.*, t.objective_version AS t_objective_version, "
               f"t.symmetry AS t_symmetry, t.source_cap AS t_source_cap, "
               f"t.brief_name AS t_brief_name, t.config_name AS t_config_name, "
               f"t.family AS t_family_tier, t.method AS t_method_tier "
               f"FROM occurrences o LEFT JOIN tiers t ON t.run=o.run AND t.tier=o.tier "
               f"WHERE {where} ORDER BY o.key")
        rows = con.execute(sql, params).fetchall()
        view = _profile_view(policy, cohort["profile"])
        cstat = Counter()
        for rr in rows:
            row = dict(rr)
            for blob_col in ("curves_blob", "features_blob"):
                row.pop(blob_col, None)
            fj = _parse_json(row.get("features_json"), {}) or {}
            row["features_meta"] = {k: fj.get(k) for k in
                                    ("status", "schema", "method", "conv_key", "conventions",
                                     "balloon_grid", "distance_m", "loading_onset_hz",
                                     "loading_status", "size", "source_motion",
                                     "source_motion_basis", "reasons", "n_freqs", "freqs_sha")}
            row["dims"] = _parse_json(row.get("dims_json"), []) or []
            row["cohort_id"] = cohort["id"]
            row["profile"] = cohort["profile"]
            row["cohort_flag"] = cohort.get("flag")
            row["symmetry"] = row.get("t_symmetry") or (fj.get("size") or {}).get("symmetry_plane")
            run_name = str(row.get("run") or "").split("/")[1] if "/" in str(row.get("run")) else str(row.get("run") or "")
            row["quarantined"] = int(any(run_name.startswith(p) for p in policy["quarantine_run_prefixes"]))
            # indexed acoustic metrics require blobs; re-read row from DB for blobs
            # (kept out of the row dict afterwards to keep ledger small)
            metrics = None
            if rr["curves_blob"] is not None and rr["features_blob"] is not None:
                try:
                    metrics = A.indexed_metrics(dict(rr), view)
                except Exception as exc:  # noqa: BLE001
                    metrics = {"schema": A.SCHEMA, "error": f"{type(exc).__name__}:{str(exc)[:160]}"}
            row["metrics_indexed"] = metrics
            qual = S.acoustic_qualification(row, metrics, view)
            row["acoustic_qualification"] = qual
            row["row_digest"] = _row_digest(row)
            rows_out.append(row)
            cstat["rows"] += 1
            cstat[f"state:{row.get('state')}"] += 1
            if qual["qualified"]:
                cstat["acoustic_qualified"] += 1
            for rsn in qual["reasons"]:
                cstat[f"reason:{rsn}"] += 1
            if row.get("quarantined"):
                cstat["quarantined"] += 1
        cohort_stats[cohort["id"]] = {"filter": cohort["filters"], "profile": cohort["profile"],
                                      "display_cap": cohort.get("display_cap", 0),
                                      "denominators": dict(cstat),
                                      "rows": len(rows)}
    con.rollback()
    con.close()
    rows_out.sort(key=lambda r: (str(r.get("cohort_id")), str(r.get("key"))))
    ledger = out_dir / "census_ledger.jsonl.gz"
    with gzip.open(ledger, "wt", encoding="utf-8", newline="\n") as fh:
        for r in rows_out:
            fh.write(json.dumps(r, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n")
    ledger_sha = hashlib.sha256(ledger.read_bytes()).hexdigest()
    digest = hashlib.sha256("\n".join(r["row_digest"] for r in rows_out).encode()).hexdigest()
    summary = {
        "schema": "qd-census-v1", "policy_id": policy["policy_id"],
        "db": str(db.relative_to(root)).replace("\\", "/"), "mode": "ro_consistent_transaction",
        "revision": revision, "content_sha": content_sha,
        "revision_utc": meta.get("revision_utc"), "captured_utc_unix": int(time.time()),
        "capture_seconds": round(time.time() - t0, 2),
        "rows": len(rows_out), "row_digest_sha256": digest,
        "ledger_file": ledger.name, "ledger_sha256": ledger_sha,
        "policy_sha256": S.sha256_json(policy),
        "cohorts": cohort_stats,
    }
    (out_dir / "CENSUS.json").write_text(json.dumps(summary, indent=2, sort_keys=True),
                                         encoding="utf-8")
    return summary


def read_ledger(out_dir: Path) -> list[dict]:
    p = Path(out_dir) / "census_ledger.jsonl.gz"
    rows = []
    with gzip.open(p, "rt", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _raw_effective_metrics(indexed: dict | None, raw: dict) -> dict | None:
    if not indexed:
        return None
    out = json.loads(json.dumps(indexed))
    home = raw.get("home")
    if home:
        for plane in ("h", "v"):
            rp = home[plane]
            ip = out[f"w1_{plane}"]
            ip.update({
                "status": rp["status"], "reason": rp.get("reason", ""),
                "mean_deg": rp.get("mean_deg"), "rms_deg": rp.get("rms_deg"),
                "largest_abs_residual_deg": rp.get("largest_abs_residual_deg"),
                "largest_abs_residual_hz": rp.get("largest_abs_residual_hz"),
                "n_bins_used": rp.get("n_bins_used"),
                "n_censored_bins": rp.get("n_censored_bins"),
                "support": rp.get("support"),
                "source": "raw_measure_home",
                "indexed_status": indexed[f"w1_{plane}"].get("status"),
                "indexed_mean_deg": indexed[f"w1_{plane}"].get("mean_deg"),
                "indexed_rms_deg": indexed[f"w1_{plane}"].get("rms_deg"),
            })
            # recompute window miss with the cohort profile window (caller sets; see below)
        out["w1_source"] = "raw_measure_home"
    ld = raw.get("loading") or {}
    for band, key in (("700_1000", "loading_700_1000"), ("800_1100", "loading_800_1100")):
        b = ld.get(band)
        if b and b.get("status") == A.STATUS_VALID:
            out[key].update({"status": A.STATUS_VALID, "min_re_z": b["min_re_z"],
                             "mean_re_z": b["mean_re_z"], "max_re_z": b["max_re_z"],
                             "max_abs_im_z": b["max_abs_im_z"], "min_im_z": b["min_im_z"],
                             "max_im_z": b["max_im_z"], "n_bins": b["n_bins"],
                             "source": "raw_response"})
    return out


def _apply_window_miss(metrics: dict | None, profile: dict) -> None:
    if not metrics:
        return
    for plane in ("h", "v"):
        w = metrics.get(f"w1_{plane}") or {}
        if w.get("mean_deg") is not None:
            w["window_miss_deg"] = A.window_miss(w["mean_deg"], profile[plane]["angle_lo_deg"],
                                                 profile[plane]["angle_hi_deg"])


def raw_screen(root: Path, out_dir: Path, policy: dict) -> dict:
    """Exact raw W1/loading measurement for indexed-qualified rows (CPU-only)."""
    root = Path(root)
    out_dir = Path(out_dir)
    rows = read_ledger(out_dir)
    ledger_by_key = {r["key"]: r for r in rows}
    # include rows that are indexed-qualified (before geometry) in any cohort
    todo = [r for r in rows if (r.get("acoustic_qualification") or {}).get("qualified")]
    old = load_raw_screen(out_dir) if (out_dir / "raw_screen.jsonl.gz").is_file() else {}
    out = {}
    keep_keys = {r["key"] for r in todo}
    t0 = time.time()
    for i, r in enumerate(todo):
        if r["key"] in old and old[r["key"]].get("status") == "ok":
            out[r["key"]] = old[r["key"]]
            continue
        view = _profile_view(policy, r["profile"])
        rec = A.raw_measure_screen(root, r, view)
        out[r["key"]] = rec
        if (i + 1) % 250 == 0:
            print(f"raw-screen {i+1}/{len(todo)} ({time.time()-t0:.1f}s)", flush=True)
    dest = out_dir / "raw_screen.jsonl.gz"
    with gzip.open(dest, "wt", encoding="utf-8", newline="\n") as fh:
        for k in sorted(out):
            fh.write(json.dumps({"key": k, **out[k]}, sort_keys=True, allow_nan=False) + "\n")
    parity = {"rows": len(out), "ok": 0, "failed": 0, "parity": {"within_tol": 0, "outside_tol": 0,
                                                                 "max_abs_mean_delta": 0.0,
                                                                 "max_abs_rms_delta": 0.0},
              "examples_outside_tol": []}
    for k, rec in out.items():
        if rec.get("status") != "ok":
            parity["failed"] += 1
            continue
        parity["ok"] += 1
        idx = ledger_by_key[k].get("metrics_indexed")
        p = A.parity_vs_indexed({"home_measurement": rec.get("home")}, idx)
        if p.get("available"):
            # recompute mean/rms deltas against indexed w1
            for plane in ("h", "v"):
                for metric in ("mean_deg", "rms_deg"):
                    rv = rec["home"][plane].get(metric)
                    iv = (idx or {}).get(f"w1_{plane}", {}).get(metric)
                    if rv is not None and iv is not None:
                        d = abs(float(rv) - float(iv))
                        key = "max_abs_mean_delta" if metric == "mean_deg" else "max_abs_rms_delta"
                        parity["parity"][key] = max(parity["parity"][key], round(d, 4))
            if p.get("within_tol"):
                parity["parity"]["within_tol"] += 1
            else:
                parity["parity"]["outside_tol"] += 1
                if len(parity["examples_outside_tol"]) < 20:
                    parity["examples_outside_tol"].append(
                        {"key": k, "deltas": p.get("deltas"), "freqs_max_hz": rec.get("freq_max_hz")})
    parity["seconds"] = round(time.time() - t0, 2)
    (out_dir / "RAW_SCREEN_PARITY.json").write_text(json.dumps(parity, indent=2, sort_keys=True),
                                                     encoding="utf-8")
    return parity


def load_raw_screen(out_dir: Path) -> dict[str, dict]:
    p = Path(out_dir) / "raw_screen.jsonl.gz"
    out = {}
    if p.is_file():
        with gzip.open(p, "rt", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    d = json.loads(line)
                    out[d["key"]] = d
    return out


def _descriptor_task(args):
    root_str, row = args
    return G.extract_one(Path(root_str), row)


def descriptors_extract(root: Path, out_dir: Path, policy: dict, workers: int = 2,
                        include_borderline: bool = False) -> dict:
    """Extract geometry descriptors for acoustic-qualified rows using record-v2."""
    from concurrent.futures import ProcessPoolExecutor

    root = Path(root)
    out_dir = Path(out_dir)
    rows = read_ledger(out_dir)
    raw = load_raw_screen(out_dir)
    todo = []
    for r in rows:
        view = _profile_view(policy, r["profile"])
        metrics = _raw_effective_metrics(r.get("metrics_indexed"), raw.get(r["key"], {}))
        _apply_window_miss(metrics, view["profile"])
        qual = S.acoustic_qualification(r, metrics, view)
        r["_final_qual"] = qual
        if qual["qualified"]:
            todo.append(r)
    # unique by (run, design_hash, key) but keep every row key mapping
    tasks = {}
    for r in todo:
        tasks.setdefault((str(r["run"]), str(r["design_hash"])), {"key": r["key"], "run": r["run"],
                                                                "design_hash": r["design_hash"],
                                                                "family": r.get("family")})
    print(f"descriptors: {len(todo)} qualified rows, {len(tasks)} unique run/design", flush=True)
    t0 = time.time()
    existing = load_descriptors(out_dir)
    entries = []
    pending = []
    for key, stub in sorted(tasks.items()):
        hit = existing.get(key)
        if hit is not None and hit.get("status") in ("ok", "refused"):
            entries.append(hit)
        else:
            pending.append(key)
    print(f"descriptors reuse={len(entries)} pending={len(pending)}", flush=True)
    if workers <= 1:
        for i, k in enumerate(pending):
            entries.append(G.extract_one(root, tasks[k]))
            if (i + 1) % 100 == 0:
                print(f"descriptors {i+1}/{len(pending)} ({time.time()-t0:.1f}s)", flush=True)
    else:
        jobs = [(str(root), tasks[k]) for k in pending]
        with ProcessPoolExecutor(max_workers=int(workers)) as ex:
            for i, e in enumerate(ex.map(_descriptor_task, jobs, chunksize=4)):
                entries.append(e)
                if (i + 1) % 100 == 0:
                    print(f"descriptors {i+1}/{len(pending)} ({time.time()-t0:.1f}s)", flush=True)
    dest = out_dir / "descriptors.jsonl.gz"
    with gzip.open(dest, "wt", encoding="utf-8", newline="\n") as fh:
        for e in sorted(entries, key=lambda x: (str(x.get("run")), str(x.get("design_hash")))):
            fh.write(json.dumps(e, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n")
    counts = Counter(e.get("status") for e in entries)
    reasons = Counter(e.get("reason") for e in entries if e.get("status") != "ok")
    summary = {"schema": "qd-descriptors-v1", "policy_id": policy["policy_id"],
               "rows_requested": len(todo), "unique_run_design": len(tasks),
               "entries": len(entries), "status": dict(counts), "reasons": dict(reasons),
               "descriptor_digest": G.descriptor_digest(entries),
               "file_sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
               "seconds": round(time.time() - t0, 2),
               "workers": int(workers)}
    (out_dir / "DESCRIPTORS.json").write_text(json.dumps(summary, indent=2, sort_keys=True),
                                              encoding="utf-8")
    return summary


def load_descriptors(out_dir: Path) -> dict[str, dict]:
    p = Path(out_dir) / "descriptors.jsonl.gz"
    out = {}
    if p.is_file():
        with gzip.open(p, "rt", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    e = json.loads(line)
                    out[(str(e.get("run")), str(e.get("design_hash")))] = e
    return out


def _row_view_summary(r: dict, metrics: dict | None, desc_entry: dict | None) -> dict:
    q = S.quality_summary(metrics, r)
    fe = r.get("features_meta") or {}
    de = desc_entry or {}
    return {
        "key": r.get("key"), "run": r.get("run"), "design_hash": r.get("design_hash"),
        "cohort_id": r.get("cohort_id"), "profile": r.get("profile"),
        "tier": r.get("tier"), "grid": r.get("grid"), "distance_m": r.get("distance_m"),
        "driver_exit_radius_mm": r.get("driver_exit_radius_mm"),
        "driver_exit_diameter_mm": (2.0 * r["driver_exit_radius_mm"] if r.get("driver_exit_radius_mm") else None),
        "family": r.get("family"), "brief_name": r.get("brief_name"),
        "t_family": r.get("t_family_tier"), "symmetry": r.get("symmetry"),
        "source_cap": r.get("t_source_cap"), "objective_version": r.get("t_objective_version"),
        "native_j": r.get("native_j"), "n_dof": r.get("n_dof"),
        "conv_key": fe.get("conv_key"), "size_scope": (fe.get("size") or {}).get("scope"),
        "source_motion": fe.get("source_motion"),
        "response_digest": r.get("response_digest"), "physical_id": r.get("physical_id"),
        "quarantined": r.get("quarantined"),
        "evidence_tier": (metrics or {}).get("evidence_tier"),
        "metrics_source": ((metrics or {}).get("w1_source") or "indexed"),
        "quality": q,
        "geometry_status": de.get("status"), "geometry_reason": de.get("reason"),
        "record_sha256": de.get("record_sha256"),
        "generator_type": de.get("generator_type"),
        "geometry": (None if not de.get("descriptor") else {
            "mouth_width_mm": de["descriptor"].get("mouth_width_mm"),
            "mouth_height_mm": de["descriptor"].get("mouth_height_mm"),
            "depth_mm": de["descriptor"].get("depth_mm"),
            "mouth_area_mm2": de["descriptor"].get("mouth_area_mm2"),
            "rollback": de["descriptor"].get("rollback"),
            "route": de["descriptor"].get("route"),
            "record_sha256": de["descriptor"].get("record_sha256"),
        }),
    }


def _write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def build_selection(root: Path, out_dir: Path, policy: dict, *, policy_path: Path | None = None,
                    limit: int = 30) -> dict:
    """Run primary selection + baselines + sensitivity over all display cohorts."""
    root = Path(root)
    out_dir = Path(out_dir)
    rows = read_ledger(out_dir)
    raw = load_raw_screen(out_dir)
    descs = load_descriptors(out_dir)
    # effective metrics & final acoustic qualification per row
    for r in rows:
        view = _profile_view(policy, r["profile"])
        metrics = _raw_effective_metrics(r.get("metrics_indexed"), raw.get(r["key"], {}))
        _apply_window_miss(metrics, view["profile"])
        r["metrics_effective"] = metrics
        r["acoustic_qualification_final"] = S.acoustic_qualification(r, metrics, view)
        de = descs.get((str(r.get("run")), str(r.get("design_hash"))))
        r["descriptor_entry"] = de
        r["geometry_status"] = (de or {}).get("status", "missing")
    # cohort-level pools
    by_cohort: dict[str, list[dict]] = {}
    for r in rows:
        cid = str(r.get("cohort_id"))
        if r["acoustic_qualification_final"]["qualified"] and r.get("geometry_status") == "ok":
            de = r["descriptor_entry"]
            desc = de.get("descriptor")
            cvt = G.normalized_cvt_vector(desc)
            r["cvt_vector"] = cvt
            by_cohort.setdefault(cid, []).append(r)
    policy_hash = S.sha256_json(policy)
    cohort_by_id = {c["id"]: c for c in policy["cohorts"]}
    cohort_results = {}
    selected_all = []
    primary_status_by_cohort: dict[str, dict] = {}
    benchmark = {"schema": "qd-benchmark-v1", "policy_id": policy["policy_id"],
                 "policy_sha256": policy_hash, "cohorts": {},
                 "evidence": {}}
    try:
        census_meta = json.loads((out_dir / "CENSUS.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        census_meta = {}
    benchmark["evidence"] = {
        "census_revision": census_meta.get("revision"),
        "census_content_sha": census_meta.get("content_sha"),
        "census_ledger_sha256": census_meta.get("ledger_sha256"),
        "census_row_digest_sha256": census_meta.get("row_digest_sha256"),
        "census_policy_sha256": census_meta.get("policy_sha256"),
    }
    for cohort in policy["cohorts"]:
        cid = cohort["id"]
        view = _profile_view(policy, cohort["profile"])
        pool_rows = by_cohort.get(cid, [])
        # require CVT projection for niche assignment; geometry distance can still work without it
        items = []
        excluded_projection = []
        for r in pool_rows:
            if r.get("cvt_vector") is None:
                excluded_projection.append(r)
                continue
            desc = r["descriptor_entry"]["descriptor"]
            pref = S.preference_key(r, r["metrics_effective"], desc, view)
            items.append({"key": r["key"], "row": r, "metrics": r["metrics_effective"],
                          "descriptor_entry": r["descriptor_entry"], "descriptor": desc,
                          "preference": pref})
        if not items:
            cohort_results[cid] = {"display_cap": cohort.get("display_cap", 0), "pool": 0,
                                   "selected": [], "excluded_projection": len(excluded_projection)}
            continue
        cap = min(int(cohort.get("display_cap", 0)), int(limit))
        geom_policies = G.DISTANCE_POLICIES
        # primary selection under P1; sensitivity across P0/P2 and regret bands
        primary = S.select_portfolio(items, policy=view, geom_policy=geom_policies["P1"],
                                     limit=cap if cap > 0 else 1,
                                     regret_band=float(policy["selection"]["regret_band_deg"]))
        primary_status_by_cohort[cid] = primary["status"]
        # CVT baseline for coverage metrics
        cvt_res = S.baseline_cvt(items, policy=view, geom_policy=geom_policies["P1"],
                                 limit=max(1, cap), k_cells=60)
        cell_of = {}
        if cvt_res.get("cvt") and cvt_res.get("cvt").get("centroids") is not None:
            c = cvt_res["cvt"]["centroids"]
            for it in items:
                cell_of[it["key"]] = S.assign_cvt_vector(
                    G.normalized_cvt_vector(it["descriptor"]), c)
        # baselines
        baselines = {}
        for name, fn in (
            ("score_ordered_suppression", lambda: S.baseline_score_ordered(
                items, policy=view, geom_policy=geom_policies["P1"], limit=max(1, cap))),
            ("raw_top_quality", lambda: S.baseline_top_quality(
                items, policy=view, geom_policy=geom_policies["P1"], limit=max(1, cap))),
            ("one_per_run", lambda: S.baseline_one_per_run(
                items, policy=view, geom_policy=geom_policies["P1"], limit=max(1, cap))),
            ("dimension_only", lambda: S.baseline_dimension_only(
                items, policy=view, geom_policy=geom_policies["P1"], limit=max(1, cap))),
            ("cvt_60", lambda: cvt_res),
        ):
            b = fn()
            ev = S.evaluate_selection(b, items, geom_policies["P1"], view, cvt_cells=cell_of)
            ev["selected_keys"] = b["selected"]
            baselines[name] = ev
        ev_primary = S.evaluate_selection(primary, items, geom_policies["P1"], view,
                                          cvt_cells=cell_of)
        # sensitivity: distance policy and regret band
        sens = {}
        for pname in ("P0", "P2"):
            alt = S.select_portfolio(items, policy=view, geom_policy=geom_policies[pname],
                                     limit=cap if cap > 0 else 1,
                                     regret_band=float(policy["selection"]["regret_band_deg"]),
                                     compute_competitors=False)
            sens[f"geom_{pname}"] = {
                "jaccard": S.jaccard(primary["selected"], alt["selected"]),
                "selected_keys": alt["selected"],
                "eval": S.evaluate_selection(alt, items, geom_policies[pname], view,
                                             cvt_cells=cell_of)}
        for band in policy["selection"]["regret_bands_sensitivity"]:
            alt = S.select_portfolio(items, policy=view, geom_policy=geom_policies["P1"],
                                     limit=cap if cap > 0 else 1, regret_band=float(band),
                                     compute_competitors=False)
            sens[f"regret_{band}"] = {
                "jaccard": S.jaccard(primary["selected"], alt["selected"]),
                "selected_keys": alt["selected"],
                "eval": S.evaluate_selection(alt, items, geom_policies["P1"], view,
                                             cvt_cells=cell_of)}
        for variant in ("loading", "compact"):
            alt = S.select_portfolio(items, policy=view, geom_policy=geom_policies["P1"],
                                     limit=cap if cap > 0 else 1,
                                     regret_band=float(policy["selection"]["regret_band_deg"]),
                                     variant=variant, compute_competitors=False)
            sens[f"view_{variant}"] = {
                "jaccard": S.jaccard(primary["selected"], alt["selected"]),
                "selected_keys": alt["selected"],
                "eval": S.evaluate_selection(alt, items, geom_policies["P1"], view,
                                             cvt_cells=cell_of)}
        cohort_results[cid] = {
            "display_cap": cap, "pool": len(items),
            "acoustic_qualified_pre_geometry": sum(
                1 for r in rows if r.get("cohort_id") == cid
                and r["acoustic_qualification_final"]["qualified"]),
            "geometry_excluded": sum(
                1 for r in rows if r.get("cohort_id") == cid
                and r["acoustic_qualification_final"]["qualified"]
                and r.get("geometry_status") != "ok"),
            "excluded_projection": len(excluded_projection),
            "selected": primary["selected"], "eval": ev_primary,
            "baselines": baselines, "sensitivity": sens,
            "cvt": {"k": cvt_res.get("cvt", {}).get("k"),
                    "centroid_sha256": cvt_res.get("cvt", {}).get("centroid_sha256"),
                    "n_cells_occupied": cvt_res.get("n_cells")},
        }
        benchmark["cohorts"][cid] = {
            "pool": len(items), "eval_primary": ev_primary,
            "baselines": {k: {kk: vv for kk, vv in v.items() if kk != "selected_keys"}
                          for k, v in baselines.items()},
            "sensitivity": {k: {"jaccard": v["jaccard"], "eval": v["eval"]}
                            for k, v in sens.items()},
        }
        if cap > 0:
            # record selected rows with full provenance
            for rank, k in enumerate(primary["selected"], 1):
                it = primary["reps"][k]
                r = it["row"]
                row_out = _row_view_summary(r, r["metrics_effective"], r["descriptor_entry"])
                row_out.update({
                    "portfolio_cohort": cid, "rank_in_cohort": rank,
                    "selection_reason": primary["status"].get(k, {}).get("reason"),
                    "anchor": primary["anchor_info"].get(k),
                    "niche_cvt_cell": cell_of.get(k),
                    "niche_id": f"{cid}|cvt60|{cell_of.get(k)}" if cell_of.get(k) is not None else None,
                    "nearest_selected_distance": primary["competitors"].get(str(r["key"]), {}).get(
                        "nearest_selected_distance"),
                    "nearest_competitors": primary["competitors"].get(str(r["key"]), {}),
                    "metrics_effective": r["metrics_effective"],
                    "geometry_full": r["descriptor_entry"]["descriptor"],
                    "cvt_vector": r.get("cvt_vector"),
                })
                selected_all.append({"cohort_id": cid, "row": row_out,
                                     "selection": primary, "items": items, "view": view,
                                     "cell_of": cell_of})
        cohort_results[cid]["rows"] = len([r for r in rows if r.get("cohort_id") == cid])
    # finalize global ranked list: cohort order as policy, rank within; no pooled numeric rank
    portfolio_rows = []
    for idx, rec in enumerate(selected_all, 1):
        ro = rec["row"]
        ro["display_index"] = idx
        portfolio_rows.append(ro)
    # rejection controls: all rows not selected in each cohort, with reasons
    rejected = []
    selected_keys = {r["key"] for r in portfolio_rows}
    for r in rows:
        cid = str(r.get("cohort_id"))
        if r["key"] in selected_keys:
            continue
        reason = None
        if r.get("quarantined"):
            reason = "cache_collision_quarantined"
        elif not r["acoustic_qualification_final"]["qualified"]:
            reason = ";".join(r["acoustic_qualification_final"]["reasons"]) or "acoustic_unqualified"
        elif r.get("geometry_status") != "ok":
            reason = f"geometry_{r.get('geometry_status')}:{((r.get('descriptor_entry') or {}).get('reason'))}"
        elif r.get("cvt_vector") is None:
            reason = "cvt_projection_missing"
        else:
            st = primary_status_by_cohort.get(cid, {}).get(r["key"])
            if int(cohort_by_id.get(cid, {}).get("display_cap", 0)) == 0:
                reason = "research_or_control_cohort_display_cap_0"
            elif st:
                reason = st.get("reason", "not_selected")
                if st.get("representative"):
                    reason += f":{st.get('representative')}"
            else:
                reason = "not_selected_or_no_display_cap"
        rejected.append({
            "key": r.get("key"), "run": r.get("run"), "design_hash": r.get("design_hash"),
            "cohort_id": cid, "reason": reason,
            "acoustic_qualified": bool(r["acoustic_qualification_final"]["qualified"]),
            "geometry_status": r.get("geometry_status"),
            "native_j": r.get("native_j"), "brief_name": r.get("brief_name"),
            "quality": S.quality_summary(r.get("metrics_effective"), r).get("h_rms_deg"),
        })
    # write artifacts
    out = {
        "schema": S.SCHEMA, "policy_id": policy["policy_id"], "policy_sha256": policy_hash,
        "generated_utc_unix": int(time.time()),
        "census": {k: census_meta.get(k) for k in
                   ("revision", "content_sha", "ledger_sha256", "row_digest_sha256",
                    "policy_sha256", "db", "mode")},
        "cohorts": {k: {kk: vv for kk, vv in v.items() if kk not in ("selected",)}
                    for k, v in cohort_results.items()},
        "selected": portfolio_rows,
        "selected_count": len(portfolio_rows),
    }
    (out_dir / "selection.json").write_text(json.dumps(out, indent=2, sort_keys=True, default=str),
                                            encoding="utf-8")
    # CSV rows
    csv_rows = []
    for ro in portfolio_rows:
        q = ro.get("quality") or {}
        csv_rows.append({
            "display_index": ro.get("display_index"), "portfolio_cohort": ro.get("portfolio_cohort"),
            "rank_in_cohort": ro.get("rank_in_cohort"), "design_hash": ro.get("design_hash"),
            "key": ro.get("key"), "run": ro.get("run"), "driver_exit_diameter_mm": ro.get("driver_exit_diameter_mm"),
            "grid": ro.get("grid"), "brief_name": ro.get("brief_name"), "family": ro.get("family"),
            "generator_type": ro.get("generator_type"),
            "evidence_tier": ro.get("evidence_tier"), "metrics_source": ro.get("metrics_source"),
            "h_mean_deg": q.get("h_mean_deg"), "h_rms_deg": q.get("h_rms_deg"),
            "v_mean_deg": q.get("v_mean_deg"), "v_rms_deg": q.get("v_rms_deg"),
            "width_mm": q.get("width_mm"), "height_mm": q.get("height_mm"), "depth_mm": q.get("depth_mm"),
            "loading_700_1000_min_re": q.get("loading_700_1000_min_re"),
            "offaxis_outside_max_db": q.get("offaxis_outside_max_db"),
            "native_j": ro.get("native_j"), "objective_version": ro.get("objective_version"),
            "record_sha256": ro.get("record_sha256"),
            "niche_id": ro.get("niche_id"), "selection_reason": ro.get("selection_reason"),
            "anchor": ro.get("anchor"),
            "nearest_selected_distance": ro.get("nearest_selected_distance"),
        })
    _write_csv(out_dir / "selection.csv", csv_rows,
               ["display_index", "portfolio_cohort", "rank_in_cohort", "design_hash", "key", "run",
                "driver_exit_diameter_mm", "grid", "brief_name", "family", "generator_type",
                "evidence_tier", "metrics_source", "h_mean_deg", "h_rms_deg", "v_mean_deg",
                "v_rms_deg", "width_mm", "height_mm", "depth_mm", "loading_700_1000_min_re",
                "offaxis_outside_max_db", "native_j", "objective_version", "record_sha256",
                "niche_id", "selection_reason", "anchor", "nearest_selected_distance"])
    # nearest competitors CSV
    nc_rows = []
    for ro in portfolio_rows:
        nc = ro.get("nearest_competitors") or {}
        for j, c in enumerate(nc.get("nearest_geometric_excluded") or [], 1):
            nc_rows.append({"selected_design_hash": ro.get("design_hash"),
                            "selected_key": ro.get("key"), "kind": "geometric", "rank": j,
                            "competitor_design_hash": c.get("design_hash"),
                            "competitor_key": c.get("key"), "distance": c.get("distance"),
                            "status": c.get("status"), "acoustic_veto": c.get("acoustic_veto")})
        for j, c in enumerate(nc.get("nearest_quality_excluded") or [], 1):
            nc_rows.append({"selected_design_hash": ro.get("design_hash"),
                            "selected_key": ro.get("key"), "kind": "quality", "rank": j,
                            "competitor_design_hash": c.get("design_hash"),
                            "competitor_key": c.get("key"), "distance": None,
                            "status": c.get("status"), "acoustic_veto": None})
    _write_csv(out_dir / "nearest_competitors.csv", nc_rows,
               ["selected_design_hash", "selected_key", "kind", "rank",
                "competitor_design_hash", "competitor_key", "distance", "status", "acoustic_veto"])
    (out_dir / "rejected_controls.json").write_text(
        json.dumps({"count": len(rejected), "rows": rejected}, indent=1), encoding="utf-8")
    (out_dir / "benchmark.json").write_text(json.dumps(benchmark, indent=2, sort_keys=True,
                                                       default=str), encoding="utf-8")
    # manifest hashes
    def _sha(p: Path):
        return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
    manifest = {
        "schema": "qd-artifact-manifest-v1", "policy_id": policy["policy_id"],
        "policy_sha256": policy_hash,
        "files": {name: {"sha256": _sha(out_dir / name), "bytes": (out_dir / name).stat().st_size}
                  for name in ("selection.json", "selection.csv", "nearest_competitors.csv",
                               "rejected_controls.json", "benchmark.json", "CENSUS.json",
                               "DESCRIPTORS.json", "RAW_SCREEN_PARITY.json")},
        "selected_count": len(portfolio_rows),
        "selection_sha256": _sha(out_dir / "selection.json"),
    }
    (out_dir / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True),
                                           encoding="utf-8")
    return {"selection": out, "manifest": manifest, "benchmark": benchmark,
            "cohort_results": cohort_results, "rejected": rejected}


def replay_selected(root: Path, out_dir: Path, policy: dict) -> dict:
    """Raw replay selected rows + nearest competitors; write parity and update manifest."""
    root = Path(root)
    out_dir = Path(out_dir)
    sel = json.loads((out_dir / "selection.json").read_text(encoding="utf-8"))
    rows = read_ledger(out_dir)
    by_key = {r["key"]: r for r in rows}
    targets = {}
    for ro in sel.get("selected", []):
        targets[ro["key"]] = ("selected", ro.get("profile") or "home_80x50")
        nc = ro.get("nearest_competitors") or {}
        for c in (nc.get("nearest_geometric_excluded") or []) + (nc.get("nearest_quality_excluded") or []):
            k = c.get("key")
            if k and k in by_key:
                targets.setdefault(k, ("nearest_competitor", by_key[k].get("profile") or "home_80x50"))
    out = {}
    t0 = time.time()
    for i, (k, (kind, profile)) in enumerate(sorted(targets.items())):
        r = by_key.get(k)
        if not r:
            continue
        view = _profile_view(policy, profile)
        rec = A.replay_raw(root, r, view)
        rec["replay_kind"] = kind
        rec["profile"] = profile
        idx = r.get("metrics_indexed")
        rec["parity_indexed"] = A.parity_vs_indexed(rec, idx)
        out[k] = rec
        if (i + 1) % 20 == 0:
            print(f"replay {i+1}/{len(targets)} ({time.time()-t0:.1f}s)", flush=True)
    dest = out_dir / "raw_replay_parity.json"
    summary = {"schema": "qd-raw-replay-v1", "rows": len(out), "selected": 0,
               "selected_ok": 0, "selected_failed": 0, "failed": [],
               "records": out, "seconds": round(time.time() - t0, 2)}
    for ro in sel.get("selected", []):
        rec = out.get(ro["key"])
        summary["selected"] += 1
        if rec and rec.get("status") == "ok":
            summary["selected_ok"] += 1
        else:
            summary["selected_failed"] += 1
            summary["failed"].append({"key": ro["key"], "reason": (rec or {}).get("reason")})
    dest.write_text(json.dumps(summary, indent=2, sort_keys=True, default=str), encoding="utf-8")
    return summary


def export_niche_artifacts(root: Path, out_dir: Path, policy: dict) -> dict:
    """Write CVT centroids, niche_members.jsonl.gz and bounded per-niche fronts for primary."""
    import numpy as np

    out_dir = Path(out_dir)
    rows = read_ledger(out_dir)
    raw = load_raw_screen(out_dir)
    descs = load_descriptors(out_dir)
    sel = json.loads((out_dir / "selection.json").read_text(encoding="utf-8"))
    selected_keys = {r["key"] for r in sel.get("selected", [])}
    rejected = json.loads((out_dir / "rejected_controls.json").read_text(encoding="utf-8"))
    reason_by_key = {r["key"]: r["reason"] for r in rejected.get("rows", [])}
    cohort_id = "primary_36mm_80x50_g500"
    cohort = next(c for c in policy["cohorts"] if c["id"] == cohort_id)
    view = _profile_view(policy, cohort["profile"])
    items = []
    for r in rows:
        if r.get("cohort_id") != cohort_id:
            continue
        m = _raw_effective_metrics(r.get("metrics_indexed"), raw.get(r["key"], {}))
        _apply_window_miss(m, view["profile"])
        q = S.acoustic_qualification(r, m, view)
        if not q["qualified"]:
            continue
        de = descs.get((str(r["run"]), str(r["design_hash"])))
        if not de or de.get("status") != "ok":
            continue
        d = de["descriptor"]
        v = G.normalized_cvt_vector(d)
        if v is None:
            continue
        items.append({"key": r["key"], "row": r, "metrics": m, "descriptor": d,
                      "cvt": v, "preference": S.preference_key(r, m, d, view)})
    # Match the exact representative order/dedup used by build_selection's CVT baseline.
    rep_keys, reps, _dropped = S._prep_reps(items, G.DISTANCE_POLICIES["P1"])
    ordered = [reps[k] for k in rep_keys]
    vecs = [x["cvt"] for x in ordered]
    k = int(policy["selection"].get("cvt_k_cells", 60))
    cvt = S.fit_cvt(vecs, k, seed=int(policy["selection"].get("cvt_seed", 20261216)))
    c = cvt["centroids"]
    np.save(out_dir / "centroids_k60.npy", np.ascontiguousarray(c, dtype="<f8"))
    (out_dir / "centroids_k60.json").write_text(json.dumps({
        "k": cvt["k"], "seed": cvt["seed"], "centroid_sha256": cvt["centroid_sha256"],
        "feature_names": cvt["feature_names"], "feature_scales": cvt["feature_scales"],
        "cohort_id": cohort_id, "policy_id": policy["policy_id"],
        "n_pool_items": len(items), "n_representatives": len(ordered),
        "note": "centroids fitted on qualified deduplicated representatives; cells are niches, not equivalence"},
        indent=2, sort_keys=True), encoding="utf-8")
    cells: dict[int, list[dict]] = {}
    members = []
    for it in ordered:
        ci = S.assign_cvt_vector(it["cvt"], c)
        it["cell"] = ci
        cells.setdefault(ci, []).append(it)
        members.append({
            "key": it["key"], "design_hash": it["row"].get("design_hash"),
            "run": it["row"].get("run"), "cohort_id": cohort_id, "cvt_cell": ci,
            "status": "selected" if it["key"] in selected_keys else "not_selected",
            "reason": "selected" if it["key"] in selected_keys else reason_by_key.get(it["key"], "not_selected"),
            "quality": S.quality_summary(it["metrics"], it["row"]),
            "preference": list(it["preference"][:8]),
        })
    with gzip.open(out_dir / "niche_members.jsonl.gz", "wt", encoding="utf-8", newline="\n") as fh:
        for m in sorted(members, key=lambda x: (x["cvt_cell"], x["design_hash"] or "")):
            fh.write(json.dumps(m, sort_keys=True, default=str) + "\n")
    fronts = {}
    for ci, members_i in sorted(cells.items()):
        axes_fn = lambda it: S.pareto_axes(it["row"], it["metrics"], view)
        eps = tuple(policy["selection"].get("pareto_eps", S.PARETO_EPS))
        front = S.epsilon_nondominated(members_i, axes_fn, eps)
        front_sorted = sorted(front, key=lambda it: (it["preference"], S.stable_key(it["row"])))
        fronts[f"cvt60-{ci:03d}"] = {
            "cell": ci, "members": len(members_i),
            "local_quality_winner": min(members_i, key=lambda it: (it["preference"], S.stable_key(it["row"])))["row"].get("design_hash"),
            "front_count": len(front_sorted),
            "displayed": [{"design_hash": it["row"].get("design_hash"), "key": it["key"],
                           "worst_rms_deg": max(S.quality_summary(it["metrics"], it["row"])["h_rms_deg"] or 999,
                                                S.quality_summary(it["metrics"], it["row"])["v_rms_deg"] or 999),
                           "selected": it["key"] in selected_keys,
                           "axes": list(axes_fn(it))}
                          for it in front_sorted[:5]],
            "backing_keys": [it["key"] for it in front_sorted],
            "note": "display cap 5 is presentation only; backing_keys retains the full bounded front",
        }
    (out_dir / "niche_fronts.json").write_text(json.dumps({
        "schema": "qd-niche-fronts-v1", "cohort_id": cohort_id,
        "k": cvt["k"], "centroid_sha256": cvt["centroid_sha256"],
        "epsilons": list(policy["selection"].get("pareto_eps", S.PARETO_EPS)),
        "cells": fronts}, indent=2, sort_keys=True, default=str), encoding="utf-8")
    return {"k": cvt["k"], "centroid_sha256": cvt["centroid_sha256"],
            "items": len(items), "occupied_cells": len(cells),
            "centroid_file": "centroids_k60.npy", "members": "niche_members.jsonl.gz",
            "fronts": "niche_fronts.json"}


def refresh_census_from_ledger(out_dir: Path, policy: dict) -> dict:
    """Recompute CENSUS.json qualification/denominators from the frozen ledger under current policy.

    Does not reopen live.db: revision/content_sha/ledger hashes stay pinned to the captured
    transaction; only the policy hash and derived denominators are refreshed.
    """
    out_dir = Path(out_dir)
    rows = read_ledger(out_dir)
    summary = json.loads((out_dir / "CENSUS.json").read_text(encoding="utf-8"))
    cohort_stats = {}
    for cohort in policy["cohorts"]:
        view = _profile_view(policy, cohort["profile"])
        mine = [r for r in rows if r.get("cohort_id") == cohort["id"]]
        cstat = Counter()
        for row in mine:
            cstat["rows"] += 1
            cstat[f"state:{row.get('state')}"] += 1
            qual = S.acoustic_qualification(row, row.get("metrics_indexed"), view)
            row["acoustic_qualification"] = qual
            if qual["qualified"]:
                cstat["acoustic_qualified"] += 1
            for rsn in qual["reasons"]:
                cstat[f"reason:{rsn}"] += 1
            if row.get("quarantined"):
                cstat["quarantined"] += 1
        cohort_stats[cohort["id"]] = {"filter": cohort["filters"], "profile": cohort["profile"],
                                      "display_cap": cohort.get("display_cap", 0),
                                      "denominators": dict(cstat), "rows": len(mine)}
    summary["cohorts"] = cohort_stats
    summary["policy_sha256"] = S.sha256_json(policy)
    summary["policy_refresh_note"] = ("denominators recomputed from frozen ledger under the "
                                      "final policy; live.db revision/content_sha unchanged")
    (out_dir / "CENSUS.json").write_text(json.dumps(summary, indent=2, sort_keys=True),
                                         encoding="utf-8")
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="HornFab QD archive elite selection (CPU-only, read-only sidecar)")
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="scratch/qd_archive_2026-12-16")
    ap.add_argument("--policy", default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("census", "raw-screen", "descriptors", "select", "replay", "niches", "all"):
        sp = sub.add_parser(name)
        if name == "descriptors":
            sp.add_argument("--workers", type=int, default=2)
        if name == "select":
            sp.add_argument("--limit", type=int, default=30)
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    out_dir = Path(args.out)
    if not out_dir.is_absolute():
        out_dir = root / out_dir
    if args.policy:
        policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
    else:
        policy = default_policy()
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "policy.json").write_text(json.dumps(policy, indent=2, sort_keys=True),
                                         encoding="utf-8")
    if args.cmd in ("census", "all"):
        print(json.dumps(read_live_census(root, policy, out_dir), indent=1)[:4000])
    if args.cmd in ("raw-screen", "all"):
        print(json.dumps(raw_screen(root, out_dir, policy), indent=1)[:3000])
    if args.cmd in ("descriptors", "all"):
        print(json.dumps(descriptors_extract(root, out_dir, policy,
                                             workers=getattr(args, "workers", 2)), indent=1)[:3000])
    if args.cmd in ("select", "all"):
        res = build_selection(root, out_dir, policy, limit=getattr(args, "limit", 30))
        print(json.dumps({"selected_count": res["manifest"]["selected_count"],
                          "manifest": res["manifest"]}, indent=1)[:4000])
    if args.cmd in ("replay", "all"):
        print(json.dumps({k: v for k, v in replay_selected(root, out_dir, policy).items()
                          if k != "records"}, indent=1)[:3000])
    if args.cmd in ("niches", "all"):
        print(json.dumps(export_niche_artifacts(root, out_dir, policy), indent=1)[:3000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
