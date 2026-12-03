"""Bounded canonical-replay pilot (Gate 3 of 07_SENIOR_HARDENING_AND_PILOT_PROTOCOL).

Read-only over ``runs/`` and the published Explorer snapshot. Replays a stratified sample of
stored responses under one or more candidate comparison briefs with ``regenerate_metrics=True``,
classifies each row by first failure, and reports coverage, per-term status, runtime and memory.
Writes only its ``--out`` JSON.

No solver, no GPU, no archive write, no published-generation change.

Usage::

    python tools/analysis/canonical_pilot.py --brief B.yaml --distance 2.0 --sample 80
    python tools/analysis/canonical_pilot.py --brief A.yaml --brief B.yaml --distance 2.0
"""
from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

#: A weighted-term value equal to the objective's unmeasurable fill is not evidence of quality.
NAN_TERM_FILL = 30.0


def _snapshot(root: Path) -> dict:
    import gzip

    ptr = root / "runs" / "explorer" / "CURRENT"
    gen = ptr.read_text(encoding="utf-8").strip()
    with gzip.open(root / "runs" / "explorer" / gen, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def _strata(rows: list[dict], distance: float | None) -> dict[tuple[str, str], list[dict]]:
    """Candidate rows grouped by (family, method bucket), deduped by physical response."""
    out: dict[tuple[str, str], list[dict]] = defaultdict(list)
    seen: set[str] = set()
    for r in rows:
        if not (r.get("has_response") and r.get("exclusion") is None and not r.get("dup_of")):
            continue
        feat = r.get("features") or {}
        d = feat.get("distance_m")
        if distance is not None and (d is None or abs(float(d) - distance) > 1e-9):
            continue
        pid = r.get("physical_id") or r["key"]
        if pid in seen:
            continue
        seen.add(pid)
        method = r.get("method") or "unknown"
        bucket = next((b for b in ("search_cma", "search_cma_strict", "cma_me", "bo_study",
                                   "verification") if method.startswith(b)), "other")
        out[(r.get("family") or "?", bucket)].append(r)
    for rows_ in out.values():
        rows_.sort(key=lambda r: r["key"])
    return out


def _sample(strata: dict, n: int, seed: int) -> list[dict]:
    """Round-robin across strata so no family or method bucket dominates the pilot."""
    rng = random.Random(seed)
    keys = sorted(strata)
    for k in keys:
        rng.shuffle(strata[k])
    picked: list[dict] = []
    depth = 0
    while len(picked) < n and any(depth < len(strata[k]) for k in keys):
        for k in keys:
            if depth < len(strata[k]) and len(picked) < n:
                picked.append(strata[k][depth])
        depth += 1
    return picked


def _artifact_dirs(key: str, design_hash: str) -> dict:
    """Report screen/verify ambiguity without guessing (H02): the pilot never picks silently."""
    run = Path(key).parent.parent
    screen = run / "designs" / design_hash
    verify = run / "verify" / "designs" / design_hash
    return {"screen": screen.is_dir(), "verify": verify.is_dir(), "run": str(run)}


def _classify(rec: dict, weighted: set[str]) -> tuple[str, str | None]:
    """First-failure admission class, mutually exclusive, plus detail.

    Only *weighted* terms may disqualify a row: diagnostics such as ``oa_excess_raw`` are
    declared "extra, NEVER weighted" by the objective (scalar_v7.py:82-85), so a fill there says
    nothing about the score.
    """
    if rec.get("error"):
        return "replay_error", rec["error"][:160]
    if rec["status"] != "exact_complete":
        return f"replay_{rec['status']}", "; ".join(rec["reasons"])[:160] or None
    terms = rec.get("terms") or {}
    if terms.get("cd_status_code") == 2.0:
        return "cd_unmeasurable", "cd_status_code=2"
    filled = sorted(k for k, v in terms.items()
                    if k in weighted and isinstance(v, (int, float)) and v == NAN_TERM_FILL)
    if filled:
        return "term_unmeasurable", ",".join(filled)
    if terms.get("cd_status_code") == 1.0:
        return "admitted_cuts_fallback", "cd_status_code=1"
    return "admitted_balloon", None


def _recorded_driver(run: Path, root: Path) -> dict | None:
    """The run's declared throat pin, for stratum labelling only (never for scoring).

    The pin lives at ``driver`` in the config, inside the embedded ``brief`` block, or in the
    referenced brief file, in that order. An unrecorded pin is reported as unknown, never guessed.
    """
    cfg = run / "config.yaml"
    if not cfg.is_file():
        return None
    try:
        import yaml

        raw = yaml.safe_load(cfg.read_text(encoding="utf-8", errors="replace")) or {}
        for d in (raw.get("driver"), (raw.get("brief") or {}).get("driver")):
            if isinstance(d, dict) and (d.get("exit_radius_mm") is not None
                                        or d.get("exit_angle_deg") is not None):
                return {"exit_radius_mm": d.get("exit_radius_mm"),
                        "exit_angle_deg": d.get("exit_angle_deg"), "source": "config"}
        ref = raw.get("brief_file")
        if isinstance(ref, str) and (root / ref).is_file():
            b = yaml.safe_load((root / ref).read_text(encoding="utf-8", errors="replace")) or {}
            d = b.get("driver") or {}
            if d.get("exit_radius_mm") is not None or d.get("exit_angle_deg") is not None:
                return {"exit_radius_mm": d.get("exit_radius_mm"),
                        "exit_angle_deg": d.get("exit_angle_deg"), "source": ref}
        return None
    except Exception:  # noqa: BLE001 - labelling must never break a replay
        return None


def _run_one(row: dict, brief, replay, weighted: set[str], root: Path) -> dict:
    art = _artifact_dirs(row["key"], row["design_hash"])
    rec = {"key": row["key"], "family": row.get("family"), "method": row.get("method"),
           "tier": row.get("tier"), "design_hash": row["design_hash"], "artifact": art,
           "recorded_driver": _recorded_driver(Path(art["run"]), root)}
    t0 = time.perf_counter()
    try:
        res = replay.replay_run_dir(Path(art["run"]), row["design_hash"], brief=brief,
                                    regenerate_metrics=True)
        if isinstance(res, list):
            res = res[0]
        d = res.to_dict()
        rec.update({k: d.get(k) for k in ("status", "reasons", "j", "metric_source", "score_id",
                                          "metric_id", "objective_version", "terms", "stored_j",
                                          "parity_delta")})
    except Exception as exc:  # noqa: BLE001 - one bad row must not stop the pilot
        rec.update({"status": "error", "error": f"{type(exc).__name__}: {exc}"[:240]})
    rec["elapsed_s"] = round(time.perf_counter() - t0, 4)
    rec["admission"], rec["admission_detail"] = _classify(rec, weighted)
    # Reproducibility against the delivered ledger: if the published canonical column already
    # scored this artifact under the same brief, the new replay must reproduce it exactly.
    led = row.get("ledger") or {}
    can = led.get("canonical") or {}
    rec["ledger_j"] = can.get("j_acoustic")
    rec["ledger_score_id"] = can.get("score_id")
    rec["ledger_status"] = can.get("status")
    rec["ledger_label_parity"] = led.get("label_parity")
    rec["ledger_native_stored_j"] = (led.get("native") or {}).get("stored_j")
    rec["ledger_artifact_basis"] = led.get("artifact_basis")
    if rec.get("j") is not None and rec["ledger_j"] is not None:
        rec["delta_vs_ledger"] = round(float(rec["j"]) - float(rec["ledger_j"]), 9)
    else:
        rec["delta_vs_ledger"] = None
    rec["score_id_matches_ledger"] = (rec.get("score_id") == rec["ledger_score_id"]
                                      if rec["ledger_score_id"] else None)
    return rec


def _peak_rss_mb() -> float | None:
    """Peak working set of this process, Windows only (the pilot's memory evidence)."""
    try:
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

        pmc = PMC()
        pmc.cb = ctypes.sizeof(PMC)
        k32 = ctypes.windll.kernel32
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        h = k32.GetCurrentProcess()
        psapi = ctypes.windll.psapi
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        if not psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
            return None
        return round(pmc.PeakWorkingSetSize / (1024 * 1024), 1)
    except Exception:  # noqa: BLE001 - memory reporting must never break the pilot
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="canonical-pilot")
    ap.add_argument("--brief", action="append", required=True,
                    help="candidate comparison brief (repeatable); label=path allowed")
    ap.add_argument("--distance", type=float, default=None,
                    help="cohort observation distance in metres (from the recorded response)")
    ap.add_argument("--sample", type=int, default=80)
    ap.add_argument("--seed", type=int, default=20261202)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--root", type=Path, default=ROOT)
    a = ap.parse_args(argv)

    root = a.root.resolve()
    sys.path.insert(0, str(root))
    from hornlab_search.objective import replay

    snap = _snapshot(root)
    rows = snap["observations"]
    strata = _strata(rows, a.distance)
    picked = _sample(strata, a.sample, a.seed)
    cohort_rows = sum(len(v) for v in strata.values())

    report: dict = {
        "generation": snap.get("generation"),
        "content_identity": snap.get("content_identity"),
        "curves_sha256": snap.get("curves_sha256"),
        "curves_verified": getattr(snap, "curves_verified", None),
        "distance_m": a.distance,
        "seed": a.seed,
        "snapshot_rows": len(rows),
        "cohort_candidates": cohort_rows,
        "strata": {f"{k[0]}|{k[1]}": len(v) for k, v in sorted(strata.items())},
        "sample_n": len(picked),
        "briefs": {},
    }

    for spec in a.brief:
        label, _, path = spec.partition("=")
        if not path:
            label, path = Path(spec).stem, spec
        brief = replay.load_brief_context(path)
        t0 = time.perf_counter()
        recs = [_run_one(r, brief, replay, set(brief.weights), root) for r in picked]
        wall = time.perf_counter() - t0
        adm = Counter(r["admission"] for r in recs)
        times = [r["elapsed_s"] for r in recs]
        report["briefs"][label] = {
            "path": path,
            "brief_name": brief.name,
            "objective_version": brief.objective_version,
            "wall_s": round(wall, 2),
            "mean_row_s": round(statistics.fmean(times), 4) if times else None,
            "p95_row_s": round(sorted(times)[max(0, int(0.95 * (len(times) - 1)))], 4) if times else None,
            "admission": dict(adm),
            "admitted_frac_of_sample": round(
                sum(v for k, v in adm.items() if k.startswith("admitted")) / max(1, len(recs)), 4),
            "ambiguous_artifacts": sum(1 for r in recs
                                       if r["artifact"]["screen"] and r["artifact"]["verify"]),
            "rows": recs,
        }
        # Per-term fill counts across rows that reached the evaluator.
        fills: Counter = Counter()
        for r in recs:
            for k, v in (r.get("terms") or {}).items():
                if v == NAN_TERM_FILL:
                    fills[k] += 1
        report["briefs"][label]["term_fill_counts"] = dict(fills)
        j = [r["j"] for r in recs if r.get("j") is not None]
        report["briefs"][label]["j_range"] = [round(min(j), 3), round(max(j), 3)] if j else None
        deltas = [r["delta_vs_ledger"] for r in recs if r.get("delta_vs_ledger") is not None]
        report["briefs"][label]["ledger_agreement"] = {
            "compared": len(deltas),
            "max_abs_delta": round(max(abs(d) for d in deltas), 9) if deltas else None,
            "all_exact": all(abs(d) < 1e-9 for d in deltas) if deltas else None,
            "score_id_matches": sum(1 for r in recs if r.get("score_id_matches_ledger") is True),
            "score_id_mismatches": sum(1 for r in recs if r.get("score_id_matches_ledger") is False),
        }
        strata_rec: Counter = Counter()
        for r in recs:
            d = r.get("recorded_driver") or {}
            key = f"{d.get('exit_radius_mm')}|{d.get('exit_angle_deg')}"
            strata_rec[key] += 1
        report["briefs"][label]["recorded_driver_strata"] = dict(strata_rec)

    # Rank stability between the first two briefs on rows admitted by both.
    labels = list(report["briefs"])
    if len(labels) >= 2:
        a_, b_ = labels[0], labels[1]
        ja = {r["key"]: r["j"] for r in report["briefs"][a_]["rows"] if r.get("j") is not None}
        jb = {r["key"]: r["j"] for r in report["briefs"][b_]["rows"] if r.get("j") is not None}
        shared = sorted(set(ja) & set(jb))
        report["rank_stability"] = {
            "briefs": [a_, b_],
            "shared_rows": len(shared),
            "top10_overlap": len(set(sorted(shared, key=lambda k: ja[k])[:10])
                                 & set(sorted(shared, key=lambda k: jb[k])[:10])),
            "spearman": _spearman([ja[k] for k in shared], [jb[k] for k in shared]),
        }

    a.out.parent.mkdir(parents=True, exist_ok=True)
    report["peak_rss_mb"] = _peak_rss_mb()
    a.out.write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
    summary = {k: {kk: v[kk] for kk in ("brief_name", "wall_s", "admission", "admitted_frac_of_sample",
                                        "term_fill_counts", "j_range")}
               for k, v in report["briefs"].items()}
    print(json.dumps({"generation": report["generation"], "cohort_candidates": cohort_rows,
                      "sample_n": report["sample_n"], "briefs": summary,
                      "rank_stability": report.get("rank_stability")}, indent=1))
    print(f"wrote {a.out}")
    return 0


def _spearman(x: list[float], y: list[float]) -> float | None:
    """Rank correlation with average ranks for ties; None when fewer than 3 rows."""
    n = len(x)
    if n < 3:
        return None

    def ranks(v):
        order = sorted(range(n), key=lambda i: v[i])
        out = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and v[order[j + 1]] == v[order[i]]:
                j += 1
            avg = (i + j) / 2 + 1
            for k in range(i, j + 1):
                out[order[k]] = avg
            i = j + 1
        return out

    rx, ry = ranks(x), ranks(y)
    mx, my = statistics.fmean(rx), statistics.fmean(ry)
    num = sum((p - mx) * (q - my) for p, q in zip(rx, ry))
    dx = sum((p - mx) ** 2 for p in rx) ** 0.5
    dy = sum((q - my) ** 2 for q in ry) ** 0.5
    return None if dx == 0 or dy == 0 else round(num / (dx * dy), 4)


if __name__ == "__main__":
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    raise SystemExit(main())
