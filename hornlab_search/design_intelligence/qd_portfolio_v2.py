"""QD corrective wave (v2): expanded archive census, corrected production geometry,
mechanism-aware portfolios, sensitivity consensus and verification pricing.

CPU-only, read-only sidecar.  Preserves all v1 evidence/artifacts; writes only to the
caller-selected output directory.
"""
from __future__ import annotations

import argparse
import collections
import csv
import gzip
import hashlib
import json
import math
import sqlite3
import sys
import time
from pathlib import Path

from . import qd_acoustics as A
from . import qd_geometry as G
from . import qd_portfolio as P
from . import qd_selection as S

POLICY_SCHEMA = "qd-portfolio-policy-v2"
RELABEL_GRIDS = {"110dc229a9094298", "856d4e51db3be122", "e2bc1241e11a1179"}
TARGET_EXITS = {12.7, 18.0, 25.4}


def classify_profile(brief) -> str:
    b = str(brief or "").lower()
    if "80x60" in b:
        return "80x60"
    if ("80x50" in b or "compact355" in b or "compact400" in b or
            "fav008_compact500" in b or "room_400box_80x50" in b or "home_80x50" in b):
        return "80x50"
    return "other"


def corrective_policy() -> dict:
    base = P.default_policy()
    return {
        "schema": POLICY_SCHEMA,
        "policy_id": "qd-portfolio-policy-2026-12-16-v2",
        "profiles": base["profiles"],
        "default_profile": "home_80x50",
        "discovery": {
            "description": "all scorable clean archive rows; target profiles 80x50/80x60 and all measured contexts included; incompatible contexts flagged research-only and ranked separately",
            "quarantine_run_prefixes": list(P.QUARANTINE_RUN_PREFIXES),
            "relabel_grids": sorted(RELABEL_GRIDS),
            "target_exits_radius_mm": sorted(TARGET_EXITS),
            "target_distance_m": 10.0,
            "context_key": ["profile", "grid", "tier", "distance_m", "driver_exit_radius_mm",
                            "conv_key", "size_scope"],
        },
        "quality_floor": {"soft_rms_reference_deg": 5.0, "require_complete_w1": True},
        "severe_failure": base["severe_failure"],
        "known_controls": base["known_controls"],
        "selection": {
            "limit": 30,
            "regret_band_deg": 1.0,
            "portfolio_quality_envelope_deg": 5.0,
            "regret_bands_sensitivity": [0.5, 1.0, 2.0],
            "cvt_cells": [30, 60, 120],
            "cvt_seed": 20261216,
            "pareto_eps": [0.25, 0.25, 0.05, 10.0],
            "lineage_cap_fractions": [0.2, 0.3, 0.4, None],
            "default_lineage_cap_fraction": 0.3,
            "mechanism_regret_band_deg": 2.0,
        },
        "geometry_policy_default": "P1",
        "raw_replay": {"require_selected": True,
                       "parity_tol": {"mean_deg": 1e-9, "rms_deg": 1e-9}},
        "portfolio_context_caps": {
            "80x50|500093b8cb6508f2|screen|d10.0|x18.0|c04050540f2f7|freestanding_solve_domain": 11,
            "80x50|addf0f077f2f2e8f|screen|d10.0|x18.0|c04050540f2f7|freestanding_solve_domain": 9,
            "80x60|8886144e1778616c|screen|d10.0|x18.0|c04050540f2f7|freestanding_solve_domain": 2,
            "80x60|addf0f077f2f2e8f|screen|d10.0|x18.0|c04050540f2f7|freestanding_solve_domain": 2,
            "80x50|526f55338d4a96db|screen|d10.0|x12.7|c04050540f2f7|freestanding_solve_domain": 1,
            "80x50|f790b6b2c88fe30e|verify|d10.0|x18.0|c04050540f2f7|freestanding_solve_domain": 1,
            "80x60|3df44bfd8f78c6f2|screen|d10.0|x12.7|c04050540f2f7|freestanding_solve_domain": 1,
            "80x50|3df44bfd8f78c6f2|screen|d10.0|x12.7|c04050540f2f7|freestanding_solve_domain": 1,
            "80x50|f0777d33db34ed07|screen|d10.0|x18.0|c04050540f2f7|freestanding_solve_domain": 1,
            "80x50|addf0f077f2f2e8f|screen|d10.0|x25.4|c04050540f2f7|freestanding_solve_domain": 1,
        },
        "frozen_utc": "2026-12-16",
        "note": "80x60 V 55-65 is a proposed research view; all 8 kHz archive evidence is provisional unless verified; no 16 kHz claim without stored bins/raw replay.",
    }


def _parse_json(v, default=None):
    if v is None:
        return default
    if isinstance(v, (dict, list)):
        return v
    try:
        return json.loads(v)
    except (TypeError, ValueError):
        return default


def _context_id(row: dict) -> str:
    conv = (row.get("features_meta") or {}).get("conv_key") or "noc"
    scope = ((row.get("features_meta") or {}).get("size") or {}).get("scope") or "noscope"
    return "|".join([
        str(row.get("profile")), str(row.get("grid")), str(row.get("tier")),
        f"d{row.get('distance_m')}", f"x{row.get('driver_exit_radius_mm')}",
        f"c{conv}", str(scope),
    ])


def _context_flag(row: dict, policy: dict) -> str | None:
    flags = []
    if int(row.get("quarantined") or 0):
        flags.append("cache_collision_quarantined")
    profile = row.get("profile")
    if profile == "other":
        flags.append("brief_not_target_profile")
    if row.get("distance_m") != 10.0:
        flags.append("distance_not_10m_incompatible")
    scope = ((row.get("features_meta") or {}).get("size") or {}).get("scope")
    if scope != "freestanding_solve_domain":
        flags.append("size_scope_not_freestanding" if scope else "size_scope_unknown")
    if str(row.get("grid")) in set(policy["discovery"]["relabel_grids"]):
        flags.append("scale_relabel_unverified")
    if row.get("driver_exit_radius_mm") not in TARGET_EXITS:
        flags.append("source_exit_unexpected")
    if not (row.get("features_meta") or {}).get("conv_key"):
        flags.append("conv_key_missing")
    return ";".join(flags) if flags else None


def read_expanded_census(root: Path, policy: dict, out_dir: Path) -> dict:
    """Pin all scorable clean archive rows (complete ledger) and qualify target contexts."""
    root = Path(root)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    db = root / "runs" / "explorer" / "live.db"
    con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True, timeout=20)
    con.row_factory = sqlite3.Row
    con.execute("BEGIN")
    meta = {r["key"]: r["value"] for r in con.execute("SELECT key, value FROM meta")}
    t0 = time.time()
    sql = (
        "SELECT o.*, t.objective_version AS t_objective_version, t.symmetry AS t_symmetry, "
        "t.source_cap AS t_source_cap, t.brief_name AS t_brief_name, "
        "t.config_name AS t_config_name, t.family AS t_family_tier, t.method AS t_method_tier "
        "FROM occurrences o LEFT JOIN tiers t ON t.run=o.run AND t.tier=o.tier "
        "WHERE o.state='scorable' AND o.has_response=1 AND o.has_mesh=1 "
        "AND o.dup_of IS NULL AND o.response_conflict=0 ORDER BY o.key"
    )
    rows = con.execute(sql).fetchall()
    out_rows = []
    contexts: dict[str, dict] = {}
    summary_profiles = collections.Counter()
    summary_flags = collections.Counter()
    for rr in rows:
        row = dict(rr)
        # capture blobs for metrics but keep ledger compact
        curves_blob = row.pop("curves_blob", None)
        features_blob = row.pop("features_blob", None)
        fj = _parse_json(row.get("features_json"), {}) or {}
        row["features_meta"] = {k: fj.get(k) for k in
                                ("status", "schema", "method", "conv_key", "conventions",
                                 "balloon_grid", "distance_m", "loading_onset_hz",
                                 "loading_status", "size", "source_motion",
                                 "source_motion_basis", "reasons", "n_freqs", "freqs_sha")}
        row["dims"] = _parse_json(row.get("dims_json"), []) or []
        profile = classify_profile(row.get("brief_name"))
        row["profile"] = profile
        row["symmetry"] = row.get("t_symmetry") or ((fj.get("size") or {}).get("symmetry_plane"))
        run_name = str(row.get("run") or "").split("/")[1] if "/" in str(row.get("run")) else str(row.get("run") or "")
        row["quarantined"] = int(any(run_name.startswith(p) for p in policy["discovery"]["quarantine_run_prefixes"]))
        flag = _context_flag(row, policy)
        row["cohort_flag"] = flag
        if flag:
            summary_flags[flag] += 1
        summary_profiles[profile] += 1
        row["context_id"] = _context_id(row)
        row["cohort_id"] = row["context_id"]
        metrics = None
        if profile in ("80x50", "80x60") and curves_blob is not None and features_blob is not None:
            view = P._profile_view(policy, "home_80x50" if profile == "80x50" else "research_80x60")
            try:
                metrics = A.indexed_metrics({"curves_blob": curves_blob,
                                             "features_blob": features_blob,
                                             "features_json": row.get("features_json")}, view)
            except Exception as exc:  # noqa: BLE001
                metrics = {"schema": A.SCHEMA, "error": f"{type(exc).__name__}:{str(exc)[:160]}"}
        row["metrics_indexed"] = metrics
        view = P._profile_view(policy, "home_80x50" if profile == "80x50" else "research_80x60")
        qual = S.acoustic_qualification(row, metrics, view)
        row["acoustic_qualification"] = qual
        row["row_digest"] = hashlib.sha256(json.dumps(
            {k: row.get(k) for k in sorted(row) if k not in ("metrics_indexed", "metrics_effective")},
            sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()
        out_rows.append(row)
        cid = row["context_id"]
        c = contexts.setdefault(cid, {
            "context_id": cid, "profile": profile, "grid": row.get("grid"),
            "tier": row.get("tier"), "distance_m": row.get("distance_m"),
            "driver_exit_radius_mm": row.get("driver_exit_radius_mm"),
            "conv_key": (row.get("features_meta") or {}).get("conv_key"),
            "size_scope": ((row.get("features_meta") or {}).get("size") or {}).get("scope"),
            "flag": flag, "rows": 0, "acoustic_qualified": 0,
            "reasons": collections.Counter(), "briefs": collections.Counter(),
            "freq_max_hz": (metrics or {}).get("freq_max_hz"),
            "evidence_tier": (metrics or {}).get("evidence_tier"),
        })
        c["rows"] += 1
        c["briefs"][str(row.get("brief_name"))] += 1
        c["reasons"].update(qual.get("reasons") or [])
        if qual.get("qualified"):
            c["acoustic_qualified"] += 1
    con.rollback()
    con.close()
    out_rows.sort(key=lambda r: (str(r.get("context_id")), str(r.get("key"))))
    ledger = out_dir / "census_ledger.jsonl.gz"
    with gzip.open(ledger, "wt", encoding="utf-8", newline="\n") as fh:
        for r in out_rows:
            fh.write(json.dumps(r, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n")
    contexts_out = {}
    for cid, c in sorted(contexts.items()):
        c = dict(c)
        c["briefs"] = dict(c["briefs"].most_common(12))
        c["reasons"] = dict(c["reasons"].most_common(20))
        contexts_out[cid] = c
    digest = hashlib.sha256("\n".join(r["row_digest"] for r in out_rows).encode()).hexdigest()
    summary = {
        "schema": "qd-census-v2", "policy_id": policy["policy_id"],
        "db": str(db.relative_to(root)).replace("\\", "/"),
        "mode": "ro_consistent_transaction", "revision": int(meta.get("revision", "0")),
        "content_sha": meta.get("content_sha"), "revision_utc": meta.get("revision_utc"),
        "captured_utc_unix": int(time.time()), "capture_seconds": round(time.time() - t0, 2),
        "rows": len(out_rows), "row_digest_sha256": digest,
        "ledger_file": ledger.name, "ledger_sha256": hashlib.sha256(ledger.read_bytes()).hexdigest(),
        "policy_sha256": S.sha256_json(policy),
        "profiles": dict(summary_profiles), "flags": dict(summary_flags),
        "contexts": contexts_out,
        "n_contexts": len(contexts_out),
        "n_contexts_with_qualified": sum(1 for c in contexts_out.values() if c["acoustic_qualified"] > 0),
    }
    (out_dir / "CENSUS.json").write_text(json.dumps(summary, indent=2, sort_keys=True),
                                         encoding="utf-8")
    return summary


# ------------------------------------------------------------------ provenance/mechanism

_BROAD_LINEAGE_RULES = (
    ("FAV-010", ("fav-010", "fav010", "sculpted-rosse")),
    ("FAV-008", ("fav-008", "fav008")),
    ("HYPOTHESIS_HYBRID", ("hypothesis",)),
    ("FAV-007", ("fav-007", "fav007", "folded")),
)


def classify_lineage(desc: dict | None) -> str:
    """Broad construction lineage from available provenance; never a hard identity."""
    d = desc or {}
    pid = d.get("parent_id")
    if pid:
        s = str(pid).strip()
        if s.upper().startswith("FAV-"):
            return s.upper()
        return s
    label = str(d.get("construction_label") or "")
    low = label.lower()
    for name, keys in _BROAD_LINEAGE_RULES:
        if any(k in low for k in keys):
            return name
    rt = str(d.get("recipe_type") or "")
    if rt:
        return rt
    fam = str(d.get("family") or "unknown")
    return fam


def _mechanism_provenance(desc: dict | None) -> str:
    d = desc or {}
    label = str(d.get("construction_label") or "").lower()
    rt = str(d.get("recipe_type") or "").lower()
    fam = str(d.get("family") or "").upper()
    if "sculpted-rosse-dir-v2p-wall" in label:
        return "sculpted_rosse_wall"
    if "sculpted-rosse-dir-v2p" in label:
        return "sculpted_rosse_v2p"
    if "sculpted-rosse-dir-v2f" in label:
        return "sculpted_rosse_v2f"
    if "fav008-roll" in label:
        return "fav008_roll"
    if "hypothesis" in label:
        return "hypothesis_hybrid"
    if "osse_rollback" in rt or "rollback" in rt:
        return "osse_rollback_grid"
    if rt:
        return rt[:32]
    if fam:
        return f"native_{fam.lower()}"
    return "unknown"


def classify_mechanism(desc: dict | None) -> str:
    """Construction/geometry mechanism: provenance category + rollback + throat waist + aspect."""
    d = desc or {}
    prov = _mechanism_provenance(d)
    rollback = "rollback" if bool(d.get("rollback")) else "forward"
    # throat waist/pinch: do forward-branch halfwidths decrease along z?
    waist = False
    for plane in ("h", "v"):
        fz = (d.get("planes") or {}).get(plane, {}).get("fixed_z") or {}
        seq = []
        for z in ("5.0", "10.0", "20.0", "30.0", "40.0", "55.0", "70.0"):
            v = (fz.get(z) or {}).get("halfwidth_mm")
            if v is not None:
                seq.append(float(v))
        if any(seq[i + 1] < seq[i] - 0.25 for i in range(len(seq) - 1)):
            waist = True
            break
    asp = d.get("terminal_aspect")
    if asp is None:
        asp = 1.0
    aspect = "square" if 0.85 <= float(asp) <= 1.15 else ("landscape" if float(asp) > 1.15 else "portrait")
    return f"{prov}|{rollback}|{'waist' if waist else 'monotone'}|{aspect}"


def acoustic_behavior(row: dict, metrics: dict | None) -> str:
    q = S.quality_summary(metrics, row)
    h = q.get("h_mean_deg")
    v = q.get("v_mean_deg")
    wr = max(q.get("h_rms_deg") or 999.0, q.get("v_rms_deg") or 999.0)
    lmin = q.get("loading_700_1000_min_re")
    ldef = max(0.0, 0.5 - float(lmin)) if lmin is not None else 999.0
    rms_band = "<2" if wr < 2.0 else ("<3" if wr < 3.0 else ("<5" if wr < 5.0 else ">=5"))
    hb = int(round(h / 2.0) * 2) if h is not None else -1
    vb = int(round(v / 2.0) * 2) if v is not None else -1
    return (f"H{hb}|V{vb}|rms{rms_band}|load{'ok' if ldef == 0.0 else 'deficit'}|"
            f"hf{metrics.get('evidence_tier') if metrics else 'NA'}")


def load_v2_pools(root: Path, out_dir: Path, policy: dict) -> dict:
    """Merge frozen ledger + raw exact screen + v2 descriptors into qualified context pools."""
    rows = P.read_ledger(out_dir)
    raw = P.load_raw_screen(out_dir)
    descs = P.load_descriptors(out_dir)
    pools: dict[str, list[dict]] = {}
    all_rows = []
    for r in rows:
        profile = str(r.get("profile") or "other")
        view = P._profile_view(policy, "home_80x50" if profile == "80x50" else
                               ("research_80x60" if profile == "80x60" else "home_80x50"))
        m = P._raw_effective_metrics(r.get("metrics_indexed"), raw.get(r["key"], {}))
        P._apply_window_miss(m, view["profile"])
        r["metrics_effective"] = m
        q = S.acoustic_qualification(r, m, view)
        r["acoustic_qualification_final"] = q
        de = descs.get((str(r.get("run")), str(r.get("design_hash"))))
        r["descriptor_entry"] = de
        r["geometry_status"] = (de or {}).get("status", "missing")
        r["lineage_broad"] = None
        r["mechanism_class"] = None
        r["acoustic_behavior"] = None
        if q.get("qualified") and de and de.get("status") == "ok" and de.get("descriptor"):
            d = de["descriptor"]
            cv = G.normalized_cvt_vector(d)
            r["cvt_vector"] = cv
            r["lineage_broad"] = classify_lineage(d)
            r["mechanism_class"] = classify_mechanism(d)
            r["acoustic_behavior"] = acoustic_behavior(r, m)
            if cv is not None:
                pools.setdefault(str(r.get("context_id")), []).append(r)
        all_rows.append(r)
    return {"rows": all_rows, "raw": raw, "descs": descs, "pools": pools}


def _item(r: dict, view: dict) -> dict:
    de = r.get("descriptor_entry") or {}
    desc = de.get("descriptor")
    m = r.get("metrics_effective")
    return {"key": r["key"], "row": r, "metrics": m, "descriptor": desc,
            "descriptor_entry": de, "preference": S.preference_key(r, m, desc, view)}


def _fast_extremes(keys: list[str], axes_fn, eps: tuple) -> set[str]:
    import numpy as np
    if not keys:
        return set()
    arr = np.asarray([axes_fn(k) for k in keys], dtype=float)
    n = len(keys)
    dominated = np.zeros(n, dtype=bool)
    low = arr - np.asarray(eps, dtype=float) * 0.5
    high = arr + np.asarray(eps, dtype=float) * 0.5
    for start in range(0, n, 256):
        end = min(n, start + 256)
        hi = high[start:end]
        lo = low[start:end]
        # b dominates a if b <= a + eps/2 on all axes and b < a - eps/2 on some axis
        dom = ((arr[None, :, :] <= hi[:, None, :]).all(axis=2) &
               (arr[None, :, :] < lo[:, None, :]).any(axis=2))
        dominated[start:end] |= dom.any(axis=1)
    return {keys[i] for i in range(n) if not dominated[i]}


def _admissible_context(items: list[dict], policy: dict, view: dict, geom_policy: dict,
                        regret_band: float | None, variant: str, ignore_regret: bool = False,
                        require_loading: bool = False) -> dict:
    keys, reps, dropped = S._prep_reps(items, geom_policy)
    pref_of = {k: S.preference_key(reps[k]["row"], reps[k].get("metrics"),
                                   reps[k].get("descriptor"), view, variant=variant) for k in keys}
    worst_of = {}
    for k in keys:
        q = S.quality_summary(reps[k].get("metrics"), reps[k]["row"])
        worst_of[k] = max(q.get("h_rms_deg") or 999.0, q.get("v_rms_deg") or 999.0)
    best_worst = min(worst_of.values()) if worst_of else 999.0
    envelope = view.get("selection", {}).get("portfolio_quality_envelope_deg", 5.0)
    eps = tuple(view.get("selection", {}).get("pareto_eps", S.PARETO_EPS))
    if ignore_regret or regret_band is None:
        extremes = set()
    else:
        extremes = _fast_extremes(keys, lambda k: S.pareto_axes(reps[k]["row"], reps[k].get("metrics"), view), eps)
    envelope_keys = {k for k in keys if envelope is None or worst_of[k] <= float(envelope)}
    if ignore_regret or regret_band is None:
        admissible = set(envelope_keys)
    else:
        admissible = {k for k in envelope_keys
                      if worst_of[k] <= best_worst + float(regret_band) or k in extremes}
    if require_loading:
        admissible = {k for k in admissible
                      if ((reps[k].get("metrics") or {}).get("loading_700_1000") or {}).get("status") == A.STATUS_VALID
                      and ((reps[k].get("metrics") or {}).get("loading_700_1000") or {}).get("min_re_z") is not None}
    return {"keys": keys, "reps": reps, "dropped": dropped, "pref_of": pref_of,
            "worst_of": worst_of, "best_worst": best_worst, "admissible": admissible,
            "envelope_keys": envelope_keys, "extreme_keys": extremes, "envelope": envelope}


def select_quality_first(items: list[dict], *, policy: dict, geom_policy: dict, limit: int,
                         regret_band: float | None = None, variant: str = "quality",
                         ignore_regret: bool = True, require_loading: bool = False,
                         compute_competitors: bool = False) -> dict:
    view = policy if "profile" in policy else policy
    A_ = _admissible_context(items, view, view, geom_policy, regret_band, variant,
                             ignore_regret=ignore_regret, require_loading=require_loading)
    reps, pref_of = A_["reps"], A_["pref_of"]
    sym_of = {k: (reps[k]["row"].get("symmetry") or None) for k in A_["keys"]}
    selected: list[str] = []
    status: dict[str, dict] = dict(A_["dropped"])
    for k in A_["keys"]:
        status.setdefault(k, {"status": "not_selected", "reason": "pending"})
    for k in sorted(A_["admissible"], key=lambda x: (pref_of[x], S.stable_key(reps[x]["row"]))):
        if len(selected) >= int(limit):
            status[k] = {"status": "rejected", "reason": "budget_limit"}
            continue
        red = None
        for s in selected:
            rel = S._relation(reps, k, s, geom_policy, sym_of)
            if rel.get("redundant"):
                red = s
                break
        if red:
            status[k] = {"status": "rejected", "reason": "redundant_with_selected",
                         "representative": red}
        else:
            selected.append(k)
            status[k] = {"status": "selected", "reason": f"quality_first_{variant}"}
    for k in A_["keys"]:
        if k in selected or status[k].get("reason") != "pending":
            continue
        if k not in A_["envelope_keys"]:
            status[k] = {"status": "rejected", "reason": "quality_envelope_exceeded"}
        elif k not in A_["admissible"]:
            status[k] = {"status": "rejected", "reason": "quality_regret_band_or_loading"}
    return {"selected": selected, "status": status, "reps": reps, "pref_of": pref_of,
            "worst_of": A_["worst_of"], "admissible": sorted(A_["admissible"]),
            "best_worst": A_["best_worst"], "anchor_info": {}}


def select_mechanism_hierarchical(items: list[dict], *, policy: dict, geom_policy: dict,
                                  limit: int, regret_band: float | None = 1.0,
                                  variant: str = "quality", lineage_cap_fraction: float | None = 0.3,
                                  require_loading: bool = False,
                                  compute_competitors: bool = False) -> dict:
    """Hierarchical mechanism-aware selection with soft broad-lineage attention.

    Stage 1: one best acoustic candidate per mechanism class (by preference, ordered by
    class best).  Stage 2: quality-constrained greedy max-min geometry novelty.  A broad
    lineage soft cap is enforced only while another admissible non-redundant candidate
    exists; actual geometry novelty and the acoustic leaderboard are never rewritten.
    """
    view = policy
    A_ = _admissible_context(items, view, view, geom_policy, regret_band, variant,
                             ignore_regret=False, require_loading=require_loading)
    reps, pref_of = A_["reps"], A_["pref_of"]
    keys = A_["keys"]
    admissible = set(A_["admissible"])
    sym_of = {k: (reps[k]["row"].get("symmetry") or None) for k in keys}
    mech_of = {k: (reps[k]["row"].get("mechanism_class") or "unknown") for k in keys}
    lin_of = {k: (reps[k]["row"].get("lineage_broad") or "unknown") for k in keys}
    cap_count = None if lineage_cap_fraction is None else max(
        1, int(math.ceil(float(lineage_cap_fraction) * int(limit))))
    lineage_count: collections.Counter = collections.Counter()
    selected: list[str] = []
    anchor_info: dict[str, str] = {}
    status: dict[str, dict] = dict(A_["dropped"])
    for k in keys:
        status.setdefault(k, {"status": "not_selected", "reason": "pending"})
    min_dist = {k: float("inf") for k in keys}
    nearest_sel: dict[str, str | None] = {k: None for k in keys}
    redundant_with: dict[str, str] = {}
    dist_cache: dict[tuple[str, str], float | None] = {}

    def rel_dist(k: str, s: str) -> tuple[bool, float | None, bool]:
        key = (k, s) if k < s else (s, k)
        if key in dist_cache:
            pass
        rel = S._relation(reps, k, s, geom_policy, sym_of)
        d = rel.get("distance")
        return bool(rel.get("redundant")), (float(d) if d is not None else None), bool(rel.get("comparable"))

    def can_add(k: str) -> tuple[bool, str | None]:
        red = None
        noncomp = False
        for s in selected:
            rel = S._relation(reps, k, s, geom_policy, sym_of)
            if rel.get("redundant"):
                red = s
                break
            if not rel.get("comparable"):
                noncomp = True
        if red:
            return False, f"redundant_with_selected:{red}"
        if selected and noncomp:
            pass
        return True, None

    def update_after(added: str) -> None:
        for k in admissible:
            if k in selected or k in redundant_with:
                continue
            rel = S._relation(reps, k, added, geom_policy, sym_of)
            if rel.get("redundant"):
                redundant_with.setdefault(k, added)
            d = rel.get("distance")
            if d is not None and float(d) < min_dist[k]:
                min_dist[k] = float(d)
                nearest_sel[k] = added

    # Stage 1: mechanism-class bests, ordered by their best preference.
    med_best: dict[str, tuple] = {}
    for k in admissible:
        if k in redundant_with:
            continue
        m = mech_of[k]
        cand = (pref_of[k], S.stable_key(reps[k]["row"]), k)
        if m not in med_best or cand < med_best[m]:
            med_best[m] = cand
    for m in sorted(med_best, key=lambda x: (med_best[x][0], med_best[x][1])):
        if len(selected) >= int(limit):
            break
        k = med_best[m][2]
        if k in selected or k in redundant_with:
            continue
        # soft lineage cap: skip if over cap and another mechanism candidate under cap exists
        over = cap_count is not None and lineage_count[lin_of[k]] >= cap_count
        if over:
            alt = [kk for kk in admissible if kk not in selected and kk not in redundant_with
                   and (cap_count is None or lineage_count[lin_of[kk]] < cap_count)]
            if not alt:
                over = False
        if over:
            continue
        ok, why = can_add(k)
        if not ok:
            redundant_with.setdefault(k, why.split(":")[-1] if why else "selected")
            continue
        selected.append(k)
        lineage_count[lin_of[k]] += 1
        anchor_info[k] = f"mechanism_first:{m}"
        status[k] = {"status": "selected", "reason": f"mechanism_first:{m}"}
        update_after(k)
    # Stage 2: greedy quality-constrained max-min geometry novelty with soft lineage cap.
    while len(selected) < int(limit):
        pool = [k for k in admissible if k not in selected and k not in redundant_with]
        if not pool:
            break
        under = [k for k in pool if cap_count is None or lineage_count[lin_of[k]] < cap_count]
        cand_pool = under if under else pool
        best = None
        for k in cand_pool:
            if k in redundant_with:
                continue
            nov = min_dist[k] if selected else float("inf")
            cand = (nov, pref_of[k], S.stable_key(reps[k]["row"]), k)
            if best is None or (nov > best[0] or (nov == best[0] and
                                (pref_of[k], S.stable_key(reps[k]["row"])) <
                                (pref_of[best[3]], S.stable_key(reps[best[3]]["row"])))):
                best = cand
        if best is None:
            break
        k = best[3]
        selected.append(k)
        lineage_count[lin_of[k]] += 1
        anchor_info[k] = "greedy_maxmin_mechanism"
        status[k] = {"status": "selected", "reason": "greedy_maxmin_mechanism"}
        update_after(k)
    for k in keys:
        if k in selected:
            continue
        if status[k].get("reason") == "pending":
            if k in redundant_with:
                status[k] = {"status": "rejected", "reason": "redundant_with_selected",
                             "representative": redundant_with[k]}
            elif k not in A_["envelope_keys"]:
                status[k] = {"status": "rejected", "reason": "quality_envelope_exceeded"}
            elif k not in admissible:
                status[k] = {"status": "rejected", "reason": "quality_regret_band"}
            else:
                status[k] = {"status": "rejected",
                             "reason": "budget_limit_or_lineage_cap"}
    return {"selected": selected, "status": status, "reps": reps, "pref_of": pref_of,
            "worst_of": A_["worst_of"], "admissible": sorted(admissible),
            "best_worst": A_["best_worst"], "anchor_info": anchor_info,
            "lineage_counts": dict(lineage_count), "soft_cap_count": cap_count}


def _missing_evidence(row: dict, metrics: dict | None) -> list[str]:
    m = metrics or {}
    de = row.get("descriptor_entry") or {}
    d = de.get("descriptor") or {}
    out = ["human_redundant_distinct_pair_labels_missing",
           "geometry_policy_provisional_G2_blocked",
           "installed_system_woofer_crossover_not_verified"]
    fmax = m.get("freq_max_hz") or 0.0
    if fmax < 15500:
        out.append(f"hf_16k_not_verified_max_{fmax/1000:.1f}k")
    if fmax < 12500:
        out.append(f"hf_12p7_16k_not_measured_max_{fmax/1000:.1f}k")
    ld = m.get("loading_700_1000") or {}
    if ld.get("status") == A.STATUS_VALID and int(ld.get("n_bins") or 0) < 3:
        out.append(f"dense_loading_missing_sparse_n{ld.get('n_bins')}")
    if str(row.get("grid")) == "addf0f077f2f2e8f":
        out.append("historical_18_bin_grid_uncertainty_common_band_secondary")
    if str(row.get("profile")) == "research_80x60" or str(row.get("profile")) == "80x60":
        out.append("80x60_proposed_research_view_not_registered")
    if str(row.get("tier")) != "verify":
        out.append("screen_tier_only_no_verify_solve")
    return out


def _confidence(row: dict, metrics: dict | None) -> str:
    m = metrics or {}
    tier = m.get("evidence_tier")
    if row.get("tier") == "verify":
        return "verify_grid_8k_provisional"
    if str(row.get("grid")) == "addf0f077f2f2e8f":
        return "historical_8k_18bin_provisional"
    if tier == "provisional_12k7":
        return "provisional_12k7_hf_partial"
    if tier == "provisional_8k":
        return "provisional_8k_raw_screen"
    return "provisional_other"


def _make_portfolio_row(row: dict, *, portfolio: str, display_index: int, context_id: str,
                        reason: str, cap: int, rank_in_context: int,
                        acoustic_rank: int | None, competitors: dict, policy: dict) -> dict:
    m = row.get("metrics_effective") or {}
    q = S.quality_summary(m, row)
    de = row.get("descriptor_entry") or {}
    desc = de.get("descriptor") or {}
    ld = m.get("loading_700_1000") or {}
    fe = row.get("features_meta") or {}
    return {
        "portfolio": portfolio, "display_index": display_index, "context_id": context_id,
        "rank_in_context": rank_in_context, "acoustic_leaderboard_rank_in_context": acoustic_rank,
        "context_cap": cap,
        "design_hash": row.get("design_hash"), "key": row.get("key"), "run": row.get("run"),
        "profile": row.get("profile"), "grid": row.get("grid"), "tier": row.get("tier"),
        "distance_m": row.get("distance_m"),
        "driver_exit_radius_mm": row.get("driver_exit_radius_mm"),
        "driver_exit_diameter_mm": (2.0 * row["driver_exit_radius_mm"]
                                     if row.get("driver_exit_radius_mm") else None),
        "source_exit_radius_mm": desc.get("source_exit_radius_mm"),
        "source_exit_angle_deg": desc.get("source_exit_angle_deg"),
        "family": row.get("family"), "brief_name": row.get("brief_name"),
        "objective_version": row.get("t_objective_version"), "native_j": row.get("native_j"),
        "n_dof": row.get("n_dof"), "response_digest": row.get("response_digest"),
        "record_sha256": de.get("record_sha256"), "descriptor_digest_entry": de.get("record_sha256"),
        "conv_key": fe.get("conv_key"),
        "size_scope": (fe.get("size") or {}).get("scope"),
        "symmetry": row.get("symmetry"), "span": desc.get("span"),
        "construction_label": desc.get("construction_label"),
        "parent_id": desc.get("parent_id"), "recipe_type": desc.get("recipe_type"),
        "lineage_broad": row.get("lineage_broad"),
        "mechanism_class": row.get("mechanism_class"),
        "acoustic_behavior": row.get("acoustic_behavior"),
        "evidence_tier": m.get("evidence_tier"),
        "confidence": _confidence(row, m),
        "metrics_source": m.get("w1_source", "raw_measure_home"),
        "quality": q,
        "geometry": {
            "mouth_width_mm": desc.get("mouth_width_mm"),
            "mouth_height_mm": desc.get("mouth_height_mm"),
            "terminal_width_mm": desc.get("terminal_width_mm"),
            "terminal_height_mm": desc.get("terminal_height_mm"),
            "terminal_area_mm2": desc.get("terminal_area_mm2"),
            "terminal_aspect": desc.get("terminal_aspect"),
            "terminal_shape_index": desc.get("terminal_shape_index"),
            "depth_mm": desc.get("depth_mm"), "rollback": desc.get("rollback"),
            "route": desc.get("route"),
        },
        "loading_700_1000": ld,
        "loading_800_1100": m.get("loading_800_1100"),
        "common_band": m.get("common_band"),
        "selection_rationale": reason,
        "selection_reason_code": reason,
        "is_acoustic_leaderboard_modified": False,
        "nearest_competitors": competitors,
        "missing_evidence": _missing_evidence(row, m),
        "cvt_vector": row.get("cvt_vector"),
    }


def build_portfolios_v2(root: Path, out_dir: Path, policy: dict) -> dict:
    out_dir = Path(out_dir)
    data = load_v2_pools(Path(root), out_dir, policy)
    pools = data["pools"]
    rows_by_key = {r["key"]: r for r in data["rows"]}
    caps = policy.get("portfolio_context_caps") or {}
    context_order = [cid for cid in caps if cid in pools]
    for cid in pools:
        if cid not in context_order:
            context_order.append(cid)
    specs = {
        "acoustic_performance": {
            "description": "Best demonstrated acoustic performance per context: quality-first non-redundant acoustic leaderboard; lineage unrestricted.",
            "mode": "quality_first", "variant": "quality", "ignore_regret": True,
            "regret_band": None, "lineage_cap_fraction": None, "require_loading": False,
        },
        "diverse_mechanisms": {
            "description": "Best diverse mechanisms for further research/optimization: hierarchical mechanism coverage + geometry novelty, regret band 2.0 deg, global soft broad-lineage cap 30% (20/40/unrestricted variants reported separately).",
            "mode": "mechanism_hierarchical", "variant": "quality", "ignore_regret": False,
            "regret_band": float(policy["selection"].get("mechanism_regret_band_deg", 2.0)),
            "lineage_cap_fraction": float(policy["selection"].get("default_lineage_cap_fraction", 0.3)),
            "require_loading": False,
        },
        "compact_loading_woofer_ready": {
            "description": "Best compact, loading-capable and woofer-ready candidates: compact/loading preference within quality envelope, global soft broad-lineage cap 30% for diversity; loading is 2-bin sparse screening only; installed system evidence is missing.",
            "mode": "quality_first", "variant": "compact_loading", "ignore_regret": True,
            "regret_band": None,
            "lineage_cap_fraction": float(policy["selection"].get("default_lineage_cap_fraction", 0.3)),
            "require_loading": True,
        },
    }
    geom_policy = G.DISTANCE_POLICIES[policy.get("geometry_policy_default", "P1")]
    acoustic_rank_cache: dict[str, dict[str, int]] = {}
    context_items: dict[str, list[dict]] = {}
    context_views: dict[str, dict] = {}
    for cid in context_order:
        profile = str(cid.split("|")[0])
        view = P._profile_view(policy, "home_80x50" if profile == "80x50" else
                               ("research_80x60" if profile == "80x60" else "home_80x50"))
        context_views[cid] = view
        its = [_item(r, view) for r in pools[cid]]
        context_items[cid] = its
        keys, reps, _ = S._prep_reps(its, geom_policy)
        qpref = {k: S.preference_key(reps[k]["row"], reps[k].get("metrics"),
                                     reps[k].get("descriptor"), view, variant="quality") for k in keys}
        acoustic_rank_cache[cid] = {k: i + 1 for i, k in enumerate(
            sorted(keys, key=lambda x: (qpref[x], S.stable_key(reps[x]["row"]))))}
    portfolios = {}
    rejected_by_portfolio: dict[str, list[dict]] = {}
    nc_rows = []
    orders_cache: dict[tuple, dict] = {}
    for name, spec in specs.items():
        # context orders are computed once per (mode, variant, regret, loading) signature
        sig = (spec["mode"], spec["variant"], spec.get("regret_band"),
               bool(spec.get("require_loading")))
        if sig not in orders_cache:
            orders = {}
            for cid in context_order:
                cap = int(caps.get(cid, 0))
                if cap <= 0 or cid not in context_items:
                    continue
                its = context_items[cid]
                limit = min(len(its), max(cap * 2, 8))
                orders[cid] = order_context_candidates(
                    its, view=context_views[cid], geom_policy=geom_policy, limit=limit,
                    mode=spec["mode"], variant=spec["variant"],
                    regret_band=spec.get("regret_band"),
                    require_loading=bool(spec.get("require_loading")),
                    expand_for_cap=(spec.get("lineage_cap_fraction") is not None))
            orders_cache[sig] = orders
        orders = orders_cache[sig]
        merged = merge_context_orders(orders, caps, context_order,
                                      spec.get("lineage_cap_fraction"), total_limit=30)
        selected_rows = []
        rejected = []
        per_context = {}
        for cid in context_order:
            if cid not in merged["context_results"]:
                continue
            res = merged["context_results"][cid]
            cap = int(caps.get(cid, 0))
            sel_keys = res["selected"]
            comp = _competitors_for_selected(sel_keys, res["reps"], res["status"],
                                             res["pref_of"], geom_policy)
            per_context[cid] = {
                "cap": cap, "selected": len(sel_keys), "pool": len(context_items[cid]),
                "ordered_candidates": len(orders[cid]["ordered"]),
                "lineage_counts": dict(collections.Counter(
                    res["reps"][k]["row"].get("lineage_broad") for k in sel_keys)),
                "mechanism_counts": dict(collections.Counter(
                    res["reps"][k]["row"].get("mechanism_class") for k in sel_keys)),
            }
            for rank, k in enumerate(sel_keys, 1):
                row = res["reps"][k]["row"]
                reason = res["status"].get(k, {}).get("reason", "selected")
                if name == "diverse_mechanisms":
                    reason = (f"{reason}; lineage={row.get('lineage_broad')}; "
                              f"mechanism={row.get('mechanism_class')}; global_cap={spec['lineage_cap_fraction']}; "
                              f"regret_band={spec.get('regret_band')}")
                elif name == "acoustic_performance":
                    reason = f"quality_first; acoustic_rank={acoustic_rank_cache[cid].get(k)}; no lineage weighting"
                else:
                    reason = (f"compact_loading_first; acoustic_rank={acoustic_rank_cache[cid].get(k)}; "
                              f"loading_sparse_n={((row.get('metrics_effective') or {}).get('loading_700_1000') or {}).get('n_bins')}; "
                              f"global_cap={spec['lineage_cap_fraction']}")
                prow = _make_portfolio_row(
                    row, portfolio=name, display_index=len(selected_rows) + 1,
                    context_id=cid, reason=reason, cap=cap, rank_in_context=rank,
                    acoustic_rank=acoustic_rank_cache[cid].get(k),
                    competitors=comp.get(k, {}), policy=policy)
                selected_rows.append(prow)
                ncg = comp.get(k, {}).get("nearest_geometric_excluded") or []
                ncq = comp.get(k, {}).get("nearest_quality_excluded") or []
                for j, c in enumerate(ncg, 1):
                    nc_rows.append({"portfolio": name, "selected_design_hash": prow["design_hash"],
                                    "selected_context": cid, "kind": "geometric", "rank": j,
                                    "competitor_design_hash": c.get("design_hash"),
                                    "competitor_context": c.get("context_id"),
                                    "competitor_key": c.get("key"), "distance": c.get("distance"),
                                    "status": c.get("status"), "acoustic_veto": c.get("acoustic_veto")})
                for j, c in enumerate(ncq, 1):
                    nc_rows.append({"portfolio": name, "selected_design_hash": prow["design_hash"],
                                    "selected_context": cid, "kind": "quality", "rank": j,
                                    "competitor_design_hash": c.get("design_hash"),
                                    "competitor_context": c.get("context_id"),
                                    "competitor_key": c.get("key"), "distance": None,
                                    "status": c.get("status"), "acoustic_veto": None})
            sel_set = set(sel_keys)
            for k in res["reps"]:
                if k in sel_set:
                    continue
                st = res["status"].get(k, {})
                rejected.append({"key": k, "design_hash": res["reps"][k]["row"].get("design_hash"),
                                 "context_id": cid, "reason": st.get("reason", "not_selected"),
                                 "representative": st.get("representative")})
        # reorder selected rows by context policy order, preserving per-context order
        ctx_rank = {cid: i for i, cid in enumerate(context_order)}
        selected_rows.sort(key=lambda r: (ctx_rank.get(r["context_id"], 999), r["rank_in_context"]))
        for i, r in enumerate(selected_rows, 1):
            r["display_index"] = i
        manifest = {
            "schema": "qd-portfolio-v2", "portfolio": name, "description": spec["description"],
            "policy_id": policy["policy_id"], "policy_sha256": S.sha256_json(policy),
            "selection_spec": spec,
            "global_lineage_cap_fraction": spec.get("lineage_cap_fraction"),
            "global_lineage_counts": merged.get("lineage_counts"),
            "soft_cap_count": merged.get("soft_cap_count"),
            "selected_count": len(selected_rows),
            "contexts": per_context,
            "selected": selected_rows,
            "note": "Contexts ranked separately; no pooled acoustic rank. Native objective identities retained, never compared across versions.",
        }
        portfolios[name] = manifest
        rejected_by_portfolio[name] = rejected
        (out_dir / f"portfolio_{name}.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True, default=str), encoding="utf-8")
        # CSV
        fields = ["display_index", "design_hash", "key", "run", "context_id", "profile", "grid",
                  "tier", "driver_exit_diameter_mm", "brief_name", "family", "lineage_broad",
                  "mechanism_class", "acoustic_behavior", "evidence_tier", "confidence",
                  "h_mean", "h_rms", "v_mean", "v_rms", "width_mm", "height_mm", "depth_mm",
                  "loading_min_re", "loading_im_max", "loading_n_bins", "acoustic_leaderboard_rank_in_context",
                  "rank_in_context", "selection_rationale", "record_sha256", "missing_evidence"]
        with open(out_dir / f"portfolio_{name}.csv", "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            for p in selected_rows:
                q = p["quality"]
                ld = p.get("loading_700_1000") or {}
                w.writerow({
                    "display_index": p["display_index"], "design_hash": p["design_hash"],
                    "key": p["key"], "run": p["run"], "context_id": p["context_id"],
                    "profile": p["profile"], "grid": p["grid"], "tier": p["tier"],
                    "driver_exit_diameter_mm": p["driver_exit_diameter_mm"],
                    "brief_name": p["brief_name"], "family": p["family"],
                    "lineage_broad": p["lineage_broad"], "mechanism_class": p["mechanism_class"],
                    "acoustic_behavior": p["acoustic_behavior"],
                    "evidence_tier": p["evidence_tier"], "confidence": p["confidence"],
                    "h_mean": q.get("h_mean_deg"), "h_rms": q.get("h_rms_deg"),
                    "v_mean": q.get("v_mean_deg"), "v_rms": q.get("v_rms_deg"),
                    "width_mm": q.get("width_mm"), "height_mm": q.get("height_mm"),
                    "depth_mm": q.get("depth_mm"),
                    "loading_min_re": ld.get("min_re_z"), "loading_im_max": ld.get("max_abs_im_z"),
                    "loading_n_bins": ld.get("n_bins"),
                    "acoustic_leaderboard_rank_in_context": p["acoustic_leaderboard_rank_in_context"],
                    "rank_in_context": p["rank_in_context"],
                    "selection_rationale": p["selection_rationale"],
                    "record_sha256": p["record_sha256"],
                    "missing_evidence": ";".join(p["missing_evidence"]),
                })
        with gzip.open(out_dir / f"rejected_controls_{name}.jsonl.gz", "wt", encoding="utf-8") as fh:
            for rr in rejected:
                fh.write(json.dumps(rr, sort_keys=True) + "\n")
    # combined nearest competitors CSV
    nc_fields = ["portfolio", "selected_design_hash", "selected_context", "kind", "rank",
                 "competitor_design_hash", "competitor_context", "competitor_key", "distance",
                 "status", "acoustic_veto"]
    with open(out_dir / "nearest_competitors_v2.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=nc_fields, extrasaction="ignore")
        w.writeheader()
        for rr in nc_rows:
            w.writerow(rr)
    # combined manifest
    combo = {
        "schema": "qd-portfolios-v2", "policy_id": policy["policy_id"],
        "policy_sha256": S.sha256_json(policy),
        "portfolios": {k: {"selected_count": v["selected_count"], "description": v["description"],
                           "contexts": v["contexts"]}
                       for k, v in portfolios.items()},
    }
    (out_dir / "portfolios_v2.json").write_text(json.dumps(combo, indent=2, sort_keys=True),
                                                encoding="utf-8")
    return {"portfolios": portfolios, "context_items": context_items,
            "context_views": context_views, "context_order": context_order,
            "orders_cache": orders_cache, "rows_by_key": rows_by_key, "data": data}


def mechanism_attention_variants(out_dir: Path, policy: dict, build_result: dict) -> dict:
    """Test soft broad-lineage caps 20/30/40/unrestricted on the same pools; no leaderboard edit."""
    out_dir = Path(out_dir)
    pools = build_result["data"]["pools"]
    caps = policy.get("portfolio_context_caps") or {}
    context_items = build_result["context_items"]
    context_views = build_result["context_views"]
    geom_policy = G.DISTANCE_POLICIES[policy.get("geometry_policy_default", "P1")]
    order = [cid for cid in caps if cid in context_items]
    out = {"schema": "qd-mechanism-attention-variants-v1", "policy_id": policy["policy_id"],
           "base_leaderboard": "portfolio_acoustic_performance.json (unchanged)",
           "variants": {}}
    order_cache = build_result.get("orders_cache") or {}
    sig = ("mechanism_hierarchical", "quality",
           float(policy["selection"].get("mechanism_regret_band_deg", 2.0)), False)
    orders = order_cache.get(sig)
    if orders is None:
        orders = {}
        for cid in order:
            cap = int(caps.get(cid, 0))
            if cap <= 0 or cid not in context_items:
                continue
            its = context_items[cid]
            orders[cid] = order_context_candidates(
                its, view=context_views[cid], geom_policy=geom_policy,
                limit=min(len(its), max(cap * 2, 8)), mode="mechanism_hierarchical",
                variant="quality", regret_band=float(policy["selection"]["mechanism_regret_band_deg"]),
                expand_for_cap=True)
    context_order = build_result.get("context_order") or order
    for frac in [0.2, 0.3, 0.4, None]:
        label = "unrestricted" if frac is None else f"{int(round(frac*100))}pct"
        merged = merge_context_orders(orders, caps, context_order, frac, total_limit=30)
        selected_rows = []
        for cid, res in merged["context_results"].items():
            for k in res["selected"]:
                r = res["reps"][k]["row"]
                q = S.quality_summary(r.get("metrics_effective"), r)
                selected_rows.append({
                    "key": k, "design_hash": r.get("design_hash"), "context_id": cid,
                    "lineage_broad": r.get("lineage_broad"), "mechanism_class": r.get("mechanism_class"),
                    "acoustic_behavior": r.get("acoustic_behavior"),
                    "worst_rms_deg": max(q.get("h_rms_deg") or 999.0, q.get("v_rms_deg") or 999.0),
                    "width_mm": q.get("width_mm"),
                    "acoustic_leaderboard_rank": None,
                })
        lineages = collections.Counter(x["lineage_broad"] for x in selected_rows)
        mechs = collections.Counter(x["mechanism_class"] for x in selected_rows)
        out["variants"][label] = {
            "lineage_cap_fraction": frac, "selected_count": len(selected_rows),
            "lineage_counts": dict(lineages.most_common()),
            "max_lineage_share": (max(lineages.values()) / len(selected_rows)) if selected_rows else None,
            "mechanism_classes": len(mechs),
            "mechanism_counts": dict(mechs.most_common()),
            "median_worst_rms_deg": (float(__import__("numpy").median([x["worst_rms_deg"] for x in selected_rows]))
                                     if selected_rows else None),
            "selected": selected_rows,
        }
    (out_dir / "mechanism_attention_variants.json").write_text(
        json.dumps(out, indent=2, sort_keys=True, default=str), encoding="utf-8")
    return out


def acoustic_leaderboard(out_dir: Path, policy: dict, build_result: dict) -> dict:
    """Unchanged acoustic leaderboard per context (top 100) for audit against portfolios."""
    out_dir = Path(out_dir)
    caps = policy.get("portfolio_context_caps") or {}
    context_items = build_result["context_items"]
    context_views = build_result["context_views"]
    geom_policy = G.DISTANCE_POLICIES[policy.get("geometry_policy_default", "P1")]
    rows = []
    summary = {}
    for cid, items in context_items.items():
        if cid not in caps and cid not in {r["context_id"] for r in build_result["data"]["rows"]}:
            continue
        keys, reps, _ = S._prep_reps(items, geom_policy)
        pref = {k: S.preference_key(reps[k]["row"], reps[k].get("metrics"),
                                    reps[k].get("descriptor"), context_views[cid], variant="quality")
                for k in keys}
        ordered = sorted(keys, key=lambda k: (pref[k], S.stable_key(reps[k]["row"])))
        summary[cid] = {"pool": len(keys), "top_3": [
            {"rank": i + 1, "design_hash": reps[k]["row"].get("design_hash"),
             "worst_rms_deg": max((S.quality_summary(reps[k].get("metrics"), reps[k]["row"]).get("h_rms_deg") or 999),
                                  (S.quality_summary(reps[k].get("metrics"), reps[k]["row"]).get("v_rms_deg") or 999)),
             "preference": list(pref[k][:8])}
            for i, k in enumerate(ordered[:3])]}
        for i, k in enumerate(ordered[:100]):
            r = reps[k]["row"]
            q = S.quality_summary(r.get("metrics_effective"), r)
            rows.append({"context_id": cid, "rank": i + 1, "design_hash": r.get("design_hash"),
                         "key": k, "lineage_broad": r.get("lineage_broad"),
                         "mechanism_class": r.get("mechanism_class"),
                         "h_rms": q.get("h_rms_deg"), "v_rms": q.get("v_rms_deg"),
                         "worst_rms": max(q.get("h_rms_deg") or 999.0, q.get("v_rms_deg") or 999.0),
                         "h_mean": q.get("h_mean_deg"), "v_mean": q.get("v_mean_deg"),
                         "width_mm": q.get("width_mm")})
    with open(out_dir / "acoustic_leaderboard.csv", "w", encoding="utf-8", newline="") as fh:
        fields = ["context_id", "rank", "design_hash", "key", "lineage_broad", "mechanism_class",
                  "h_rms", "v_rms", "worst_rms", "h_mean", "v_mean", "width_mm"]
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for rr in rows:
            w.writerow(rr)
    data = {"schema": "qd-acoustic-leaderboard-v1", "contexts": summary,
            "note": "Unchanged quality-only per-context leaderboard; diversity selections never rewrite this."}
    (out_dir / "acoustic_leaderboard.json").write_text(json.dumps(data, indent=2, sort_keys=True),
                                                       encoding="utf-8")
    return data


def sensitivity_consensus(out_dir: Path, policy: dict, build_result: dict,
                          max_pool_per_context: int = 450) -> dict:
    out_dir = Path(out_dir)
    caps = policy.get("portfolio_context_caps") or {}
    context_items = build_result["context_items"]
    context_views = build_result["context_views"]
    geom_policy = G.DISTANCE_POLICIES[policy.get("geometry_policy_default", "P1")]
    ports = build_result["portfolios"]
    sel_by_context: dict[str, set] = collections.defaultdict(set)
    for p in ports.values():
        for r in p["selected"]:
            sel_by_context[r["context_id"]].add(r["key"])
    # reduced candidate pool per context: union of portfolio picks + top preference slices + mechanism bests
    pool_items: dict[str, list[dict]] = {}
    for cid in [c for c in caps if c in context_items and caps[c] > 0]:
        its = context_items[cid]
        keys, reps, _ = S._prep_reps(its, geom_policy)
        chosen = set(sel_by_context.get(cid, set()))
        for variant, n in (("quality", 120), ("loading", 80), ("compact_loading", 80)):
            pref = {k: S.preference_key(reps[k]["row"], reps[k].get("metrics"),
                                        reps[k].get("descriptor"), context_views[cid], variant=variant)
                    for k in keys}
            for k in sorted(keys, key=lambda x: (pref[x], S.stable_key(reps[x]["row"])))[:n]:
                chosen.add(k)
        # one best per mechanism class and lineage
        prefq = {k: S.preference_key(reps[k]["row"], reps[k].get("metrics"),
                                     reps[k].get("descriptor"), context_views[cid], variant="quality")
                 for k in keys}
        best_mech = {}
        best_lin = {}
        for k in keys:
            m = reps[k]["row"].get("mechanism_class")
            l = reps[k]["row"].get("lineage_broad")
            cand = (prefq[k], S.stable_key(reps[k]["row"]), k)
            if m not in best_mech or cand < best_mech[m]:
                best_mech[m] = cand
            if l not in best_lin or cand < best_lin[l]:
                best_lin[l] = cand
        chosen.update(v[2] for v in best_mech.values())
        chosen.update(v[2] for v in best_lin.values())
        if len(chosen) > max_pool_per_context:
            # keep portfolio picks, mechanism/lineage bests, then best quality remainder
            must = set(sel_by_context.get(cid, set())) | {v[2] for v in best_mech.values()} | {v[2] for v in best_lin.values()}
            rest = sorted(chosen - must, key=lambda x: (prefq[x], S.stable_key(reps[x]["row"])))
            chosen = must | set(rest[:max(0, max_pool_per_context - len(must))])
        pool_items[cid] = [reps[k] for k in keys if k in chosen]
    variants = []
    for pname in ("P0", "P1", "P2"):
        for band in policy["selection"]["regret_bands_sensitivity"]:
            for variant in ("quality", "loading", "compact_loading"):
                variants.append({"geometry_policy": pname, "regret_band": float(band),
                                 "preference_variant": variant})
    freq = collections.Counter()
    per_variant_selected = {}
    variant_selected_by_context: dict[str, set] = collections.defaultdict(set)
    # for each variant run per context and combine with caps
    ctx_order = build_result.get("context_order") or list(pool_items)
    for vi, v in enumerate(variants):
        gpol = G.DISTANCE_POLICIES[v["geometry_policy"]]
        orders = {}
        for cid, its in pool_items.items():
            cap = int(caps.get(cid, 0))
            if cap <= 0 or not its:
                continue
            orders[cid] = order_context_candidates(
                its, view=context_views[cid], geom_policy=gpol,
                limit=min(len(its), max(cap * 2, 6)),
                mode="mechanism_hierarchical", variant=v["preference_variant"],
                regret_band=v["regret_band"], expand_for_cap=True)
        merged = merge_context_orders(
            orders, caps, ctx_order,
            float(policy["selection"].get("default_lineage_cap_fraction", 0.3)),
            total_limit=30)
        sel = merged["selected"]
        for k in set(sel):
            freq[k] += 1
        per_variant_selected[f"{v['geometry_policy']}|b{v['regret_band']}|{v['preference_variant']}"] = sorted(set(sel))
        if (vi + 1) % 9 == 0:
            print(f"sensitivity variant {vi+1}/{len(variants)}", flush=True)
    nvar = len(variants)
    all_keys = set(freq) | {r["key"] for p in ports.values() for r in p["selected"]}
    rows = []
    for cid in pool_items:
        pass
    key_to_info = {}
    for cid, its in pool_items.items():
        for it in its:
            k = it["key"]
            r = it["row"]
            q = S.quality_summary(r.get("metrics_effective"), r)
            key_to_info[k] = {
                "key": k, "design_hash": r.get("design_hash"), "context_id": cid,
                "lineage_broad": r.get("lineage_broad"), "mechanism_class": r.get("mechanism_class"),
                "worst_rms_deg": max(q.get("h_rms_deg") or 999.0, q.get("v_rms_deg") or 999.0),
                "selection_frequency": freq[k] / nvar,
                "selected_in_variants": freq[k],
                "n_variants": nvar,
            }
    # portfolio union keys not in reduced pool (should be few) -> compute frequency 0 or look up
    for pname, p in ports.items():
        for r in p["selected"]:
            if r["key"] not in key_to_info:
                key_to_info[r["key"]] = {
                    "key": r["key"], "design_hash": r["design_hash"], "context_id": r["context_id"],
                    "lineage_broad": r["lineage_broad"], "mechanism_class": r["mechanism_class"],
                    "worst_rms_deg": max((r["quality"].get("h_rms_deg") or 999.0),
                                         (r["quality"].get("v_rms_deg") or 999.0)),
                    "selection_frequency": freq[r["key"]] / nvar,
                    "selected_in_variants": freq[r["key"]], "n_variants": nvar,
                }
    rows = sorted(key_to_info.values(), key=lambda x: (-x["selection_frequency"],
                                                       x["worst_rms_deg"], str(x["design_hash"])))
    consensus = [x for x in rows if x["selection_frequency"] >= 0.70]
    sensitive = [x for x in rows if 0 < x["selection_frequency"] <= 0.30]
    out = {
        "schema": "qd-sensitivity-consensus-v1", "policy_id": policy["policy_id"],
        "ensemble": {
            "variants": variants, "n_variants": nvar,
            "geometry_policies": ["P0", "P1", "P2"],
            "regret_bands": list(policy["selection"]["regret_bands_sensitivity"]),
            "preference_variants": ["quality", "loading", "compact_loading"],
            "pool_cap_per_context": max_pool_per_context,
            "pool_policy": "union of main portfolio picks, top quality/loading/compact slices, mechanism/lineage bests",
            "lineage_cap_fraction": float(policy["selection"].get("default_lineage_cap_fraction", 0.3)),
        },
        "n_candidates_considered": len(rows),
        "consensus_threshold": 0.70,
        "sensitive_threshold_upper": 0.30,
        "consensus_candidates": consensus[:60],
        "policy_sensitive_candidates": sensitive[:80],
        "all_candidate_frequencies": rows,
        "per_variant_selected": per_variant_selected,
    }
    (out_dir / "sensitivity_consensus.json").write_text(
        json.dumps(out, indent=2, sort_keys=True, default=str), encoding="utf-8")
    return out


def common_band_validation(root: Path, out_dir: Path, policy: dict, build_result: dict) -> dict:
    """Validate common-band W1 construction against raw measure_home and compare leaders."""
    out_dir = Path(out_dir)
    rows_by_key = build_result["rows_by_key"]
    selected_keys = []
    for p in build_result["portfolios"].values():
        for r in p["selected"]:
            if r["key"] not in selected_keys:
                selected_keys.append(r["key"])
    checked = []
    max_mean = max_rms = 0.0
    for k in selected_keys:
        r = rows_by_key.get(k)
        if not r:
            continue
        m = r.get("metrics_effective") or {}
        cb = m.get("common_band") or {}
        if cb.get("status") != A.STATUS_VALID:
            checked.append({"key": k, "status": "unavailable", "reason": cb.get("reason")})
            continue
        view = P._profile_view(policy, "home_80x50" if r.get("profile") == "80x50" else "research_80x60")
        raw = A.raw_measure_common_band(Path(root), r, view)
        if raw.get("status") != "ok":
            checked.append({"key": k, "status": "raw_failed", "reason": raw.get("reason")})
            continue
        deltas = {}
        for plane in ("h", "v"):
            rv = raw["common_band"][plane]
            iv = cb[f"w1_{plane}"]
            for metric in ("mean_deg", "rms_deg"):
                d = abs(float(rv.get(metric)) - float(iv.get(metric)))
                deltas[f"{plane}_{metric}"] = d
                if metric == "mean_deg":
                    max_mean = max(max_mean, d)
                else:
                    max_rms = max(max_rms, d)
        checked.append({"key": k, "status": "ok", "deltas": deltas,
                        "common_band_status": raw["common_band"]["status"]})
    # context leaders native vs common band
    leaders = {}
    for cid, items in build_result["context_items"].items():
        caps = policy.get("portfolio_context_caps") or {}
        if caps.get(cid, 0) <= 0:
            continue
        view = build_result["context_views"][cid]
        keys, reps, _ = S._prep_reps(items, G.DISTANCE_POLICIES[policy.get("geometry_policy_default", "P1")])
        pref = {k: S.preference_key(reps[k]["row"], reps[k].get("metrics"),
                                    reps[k].get("descriptor"), view, variant="quality") for k in keys}
        top = min(keys, key=lambda k: (pref[k], S.stable_key(reps[k]["row"])))
        r = reps[top]["row"]
        m = r.get("metrics_effective") or {}
        cb = m.get("common_band") or {}
        leaders[cid] = {
            "design_hash": r.get("design_hash"),
            "native_w1": {"h": (m.get("w1_h") or {}).get("mean_deg"), "h_rms": (m.get("w1_h") or {}).get("rms_deg"),
                          "v": (m.get("w1_v") or {}).get("mean_deg"), "v_rms": (m.get("w1_v") or {}).get("rms_deg")},
            "common_band_status": cb.get("status"),
            "common_band_w1": (None if cb.get("status") != A.STATUS_VALID else {
                "h": cb["w1_h"].get("mean_deg"), "h_rms": cb["w1_h"].get("rms_deg"),
                "v": cb["w1_v"].get("mean_deg"), "v_rms": cb["w1_v"].get("rms_deg")}),
        }
    out = {
        "schema": "qd-common-band-validation-v1", "protocol_id": A.COMMON_BAND_ID,
        "common_bins_hz": list(A.COMMON_BAND_FREQS),
        "selected_rows_checked": len(checked),
        "selected_rows_ok": sum(1 for x in checked if x.get("status") == "ok"),
        "selected_rows_unavailable": sum(1 for x in checked if x.get("status") == "unavailable"),
        "max_abs_mean_delta_vs_raw": max_mean, "max_abs_rms_delta_vs_raw": max_rms,
        "note": "Common-band view uses exactly the shared stored bins of the 18-bin and 24-bin grids; it is a secondary validated comparison, never a pooled ranking replacement.",
        "checks": checked, "context_leaders": leaders,
    }
    (out_dir / "common_band_validation.json").write_text(
        json.dumps(out, indent=2, sort_keys=True, default=str), encoding="utf-8")
    return out


def replay_portfolios_v2(root: Path, out_dir: Path, policy: dict, build_result: dict) -> dict:
    out_dir = Path(out_dir)
    rows_by_key = build_result["rows_by_key"]
    targets = {}
    for pname, p in build_result["portfolios"].items():
        for r in p["selected"]:
            targets[r["key"]] = ("selected", pname, r["profile"])
            nc = r.get("nearest_competitors") or {}
            for c in (nc.get("nearest_geometric_excluded") or []) + (nc.get("nearest_quality_excluded") or []):
                k = c.get("key")
                if k and k in rows_by_key:
                    targets.setdefault(k, ("nearest_competitor", pname, rows_by_key[k].get("profile") or "80x50"))
    out = {}
    t0 = time.time()
    for i, (k, (kind, pname, profile)) in enumerate(sorted(targets.items())):
        r = rows_by_key.get(k)
        if not r:
            continue
        prof_name = "home_80x50" if profile == "80x50" else ("research_80x60" if profile == "80x60" else "home_80x50")
        view = P._profile_view(policy, prof_name)
        rec = A.replay_raw(Path(root), r, view)
        rec["replay_kind"] = kind
        rec["portfolio"] = pname
        rec["profile"] = profile
        idx = r.get("metrics_indexed")
        rec["parity_indexed"] = A.parity_vs_indexed(rec, idx)
        out[k] = rec
        if (i + 1) % 25 == 0:
            print(f"replay v2 {i+1}/{len(targets)} ({time.time()-t0:.1f}s)", flush=True)
    summary = {"schema": "qd-raw-replay-v2", "rows": len(out), "selected_unique": 0,
               "selected_ok": 0, "selected_failed": 0, "failed": [], "records": out,
               "seconds": round(time.time() - t0, 2)}
    seen = set()
    for pname, p in build_result["portfolios"].items():
        for r in p["selected"]:
            k = r["key"]
            rec = out.get(k)
            # attach replay evidence to EVERY portfolio row (same key can appear in multiple
            # portfolios); count unique selected rows once.
            unique = k not in seen
            if unique:
                seen.add(k)
                summary["selected_unique"] += 1
            if rec and rec.get("status") == "ok":
                if unique:
                    summary["selected_ok"] += 1
                r["raw_replay_status"] = "ok"
                r["raw_replay_home_status"] = (rec.get("home_measurement") or {}).get("status")
                r["raw_replay_parity"] = rec.get("parity_indexed")
                r["response_sha256"] = rec.get("response_sha256")
            else:
                if unique:
                    summary["selected_failed"] += 1
                    summary["failed"].append({"key": k, "portfolio": pname,
                                              "reason": (rec or {}).get("reason")})
                r["raw_replay_status"] = "failed"
    (out_dir / "raw_replay_parity_v2.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True, default=str), encoding="utf-8")
    # rewrite portfolio manifests with replay annotation
    for pname, p in build_result["portfolios"].items():
        (out_dir / f"portfolio_{pname}.json").write_text(
            json.dumps(p, indent=2, sort_keys=True, default=str), encoding="utf-8")
    return summary


def verification_proposal(root: Path, out_dir: Path, policy: dict, build_result: dict) -> dict:
    """Price a bounded CPU/GPU verification batch from measured historical per-solve timings."""
    out_dir = Path(out_dir)
    root = Path(root)
    selected_by_key = {}
    for pname, p in build_result["portfolios"].items():
        for r in p["selected"]:
            selected_by_key.setdefault(r["key"], r)
    # Stratify up to 4 targets per portfolio across distinct contexts first, then fill.
    targets = []
    seen = set()
    for pname, p in build_result["portfolios"].items():
        picked = []
        used_ctx = set()
        for r in p["selected"]:
            if r["key"] in seen or r["context_id"] in used_ctx:
                continue
            picked.append(r)
            used_ctx.add(r["context_id"])
            seen.add(r["key"])
            if len(picked) >= 4:
                break
        for r in p["selected"]:
            if len(picked) >= 4:
                break
            if r["key"] in seen:
                continue
            picked.append(r)
            seen.add(r["key"])
        for r in picked:
            targets.append({"portfolio": pname, "design_hash": r["design_hash"], "key": r["key"],
                            "context_id": r["context_id"],
                            "h_mean": r["quality"].get("h_mean_deg"), "h_rms": r["quality"].get("h_rms_deg"),
                            "v_mean": r["quality"].get("v_mean_deg"), "v_rms": r["quality"].get("v_rms_deg")})
    # repeatability re-solves: one selected design from each of the first three distinct contexts
    repeatability_targets = []
    seen_ctx = set()
    for pname, p in build_result["portfolios"].items():
        for r in p["selected"]:
            if r["context_id"] in seen_ctx:
                continue
            seen_ctx.add(r["context_id"])
            repeatability_targets.append({"portfolio": pname, "design_hash": r["design_hash"],
                                          "key": r["key"], "context_id": r["context_id"]})
            if len(repeatability_targets) >= 3:
                break
        if len(repeatability_targets) >= 3:
            break

    def historical_stats(key):
        d = root / key
        out = {}
        sp = d / "status.json"
        if sp.is_file():
            try:
                st = json.loads(sp.read_text(encoding="utf-8-sig"))
                sec = st.get("seconds") or {}
                out["solve_seconds"] = sec.get("solve")
                out["mesh_seconds"] = sec.get("mesh")
                out["total_seconds"] = sec.get("total")
            except (OSError, ValueError):
                pass
        rp = d / "response.npz"
        mp = d / "mesh.msh"
        if rp.is_file():
            out["response_bytes"] = rp.stat().st_size
            try:
                z = __import__("numpy").load(rp, allow_pickle=True)
                out["n_freqs"] = int(len(z["freqs_hz"]))
            except Exception:  # noqa: BLE001
                pass
        if mp.is_file():
            out["mesh_bytes"] = mp.stat().st_size
        return out

    hist = {t["key"]: historical_stats(t["key"]) for t in targets}
    rep_hist = {t["key"]: historical_stats(t["key"]) for t in repeatability_targets}
    unique_keys = list(dict.fromkeys(list(selected_by_key) + [t["key"] for t in targets]
                                     + [t["key"] for t in repeatability_targets]))
    all_stats = [historical_stats(k) for k in unique_keys]
    def med(vals):
        vals = [float(v) for v in vals if v is not None]
        if not vals:
            return None
        vals = sorted(vals)
        return vals[len(vals) // 2]
    per_freq, mesh_secs = [], []
    for s in all_stats:
        if s.get("solve_seconds") and s.get("n_freqs"):
            per_freq.append(float(s["solve_seconds"]) / int(s["n_freqs"]))
        if s.get("mesh_seconds") is not None:
            mesh_secs.append(float(s["mesh_seconds"]))
    median_per_freq = med(per_freq)
    median_mesh = med(mesh_secs)
    dense_loading_hz = [700, 750, 800, 850, 900, 950, 1000, 1050, 1100]
    hf_hz = [8000, 10000, 11300, 12700, 14200, 16000]
    mid_check_hz = [1200, 1600, 2000, 3000, 4000, 6000, 7000]
    proposed_freqs = sorted(set(dense_loading_hz + hf_hz + mid_check_hz))
    n_new_freqs = len(proposed_freqs)
    n_solves = len(targets) + len(repeatability_targets)
    solve_seconds_total = (median_per_freq * n_new_freqs + (median_mesh or 0.0)) * n_solves if median_per_freq else None
    gpu_minutes = (solve_seconds_total / 60.0) if solve_seconds_total else None
    disk_bytes = 0
    for s in list(hist.values()) + list(rep_hist.values()):
        ratio = (n_new_freqs / max(1, s.get("n_freqs") or 1)) if s.get("n_freqs") else 1.0
        disk_bytes += int((s.get("response_bytes") or 0) * ratio + (s.get("mesh_bytes") or 0))
    out = {
        "schema": "qd-verification-proposal-v1",
        "status": "PROPOSED_NOT_AUTHORIZED",
        "estimate_class": "lower_bound_historical_8k_proxy",
        "policy_id": policy["policy_id"],
        "g4_gate": "requires owner approval of G4 and priced batch before any GPU solve",
        "targets": [dict(t, historical=hist.get(t["key"])) for t in targets],
        "repeatability_targets": [dict(t, historical=rep_hist.get(t["key"])) for t in repeatability_targets],
        "target_contexts": sorted({t["context_id"] for t in targets}),
        "proposed_frequency_plan": {
            "dense_loading_700_1100_hz": dense_loading_hz,
            "hf_extension_hz": hf_hz,
            "midband_checks_hz": mid_check_hz,
            "n_frequencies": n_new_freqs,
            "note": "proposed bins; native source/mesh preflight, EPW/mesh convergence and repeatability required; no 16k claim without convergence/support; 16 kHz mesh/EPW may raise cost above the 8 kHz historical proxy",
        },
        "repeatability_designs": len(repeatability_targets),
        "measured_history": {
            "median_solve_seconds_per_frequency": median_per_freq,
            "median_mesh_seconds": median_mesh,
            "n_timing_samples_unique": len(unique_keys),
            "note": "derived from stored status.json timings and n_freqs for unique selected designs; historical screen timings are a cost proxy and lower bound, not a fresh benchmark",
        },
        "price_estimate": {
            "formula": "N_solves * (median_mesh_s + n_freqs * median_solve_s_per_freq)",
            "n_designs": len(targets), "n_solves": n_solves,
            "estimated_gpu_minutes": gpu_minutes,
            "estimated_wall_hours": (gpu_minutes / 60.0) if gpu_minutes else None,
            "estimated_disk_gb": disk_bytes / 1e9 if disk_bytes else None,
            "assumptions": [
                "one GPU solve at a time; existing lock/queue/watchdog; no parallel launcher",
                "per-frequency cost linear with frequency count (historical 8 kHz screen grid)",
                "historical mesh cost median; dense EPW/16k mesh may increase cost; this price is a lower bound",
                "includes 3 repeatability re-solves; excludes owner review/analysis CPU time",
                "price must be refreshed from actual measured t_solve before dispatch",
            ],
        },
    }
    (out_dir / "VERIFICATION_PROPOSAL.json").write_text(json.dumps(out, indent=2, sort_keys=True,
                                                                   default=str), encoding="utf-8")
    return out


def order_context_candidates(items: list[dict], *, view: dict, geom_policy: dict, limit: int,
                             mode: str, variant: str, regret_band: float | None,
                             require_loading: bool = False,
                             expand_for_cap: bool = False) -> dict:
    """Per-context ordered candidate list for global portfolio merge.

    With ``expand_for_cap`` a lineage-balanced non-redundant tail is appended from the
    admissible pool so a global soft broad-lineage cap has genuine alternatives to choose
    from instead of silently exceeding the cap for lack of ordered candidates.
    """
    if mode == "mechanism_hierarchical":
        res = select_mechanism_hierarchical(
            items, policy=view, geom_policy=geom_policy, limit=limit,
            regret_band=regret_band, variant=variant,
            lineage_cap_fraction=None, require_loading=require_loading)
    else:
        res = select_quality_first(
            items, policy=view, geom_policy=geom_policy, limit=limit,
            regret_band=regret_band, variant=variant,
            ignore_regret=(regret_band is None), require_loading=require_loading)
    ordered = list(res["selected"])
    status = res["status"]
    reps = res["reps"]
    pref_of = res["pref_of"]
    if expand_for_cap:
        admissible = list(res.get("admissible") or [])
        accepted = set(ordered)
        sym_of = {k: (reps[k]["row"].get("symmetry") or None) for k in reps}
        buckets: dict[str, list[str]] = collections.defaultdict(list)
        for k in admissible:
            if k in accepted:
                continue
            lin = reps[k]["row"].get("lineage_broad") or "unknown"
            buckets[lin].append(k)
        for lin in buckets:
            buckets[lin].sort(key=lambda k: (pref_of[k], S.stable_key(reps[k]["row"])))
        lines = sorted(buckets, key=lambda l: (pref_of[buckets[l][0]] if buckets[l] else (999,),
                                               str(l)))
        # target ordered list length: enough under-cap alternatives for the global merge
        target_len = min(len(admissible), max(int(limit) * 4, 64))
        cursors = {l: 0 for l in lines}
        while len(ordered) < target_len:
            progressed = False
            for lin in lines:
                if len(ordered) >= target_len:
                    break
                b = buckets[lin]
                while cursors[lin] < len(b):
                    k = b[cursors[lin]]
                    cursors[lin] += 1
                    if k in accepted:
                        continue
                    red = False
                    for s in ordered:
                        rel = S._relation(reps, k, s, geom_policy, sym_of)
                        if rel.get("redundant"):
                            red = True
                            break
                    if not red:
                        ordered.append(k)
                        accepted.add(k)
                        status[k] = {"status": "not_selected",
                                     "reason": "ordered_alternative_lineage_balancing"}
                        progressed = True
                        break
            if not progressed:
                break
    return {"ordered": ordered, "reps": reps,
            "pref_of": pref_of, "status": status,
            "worst_of": res.get("worst_of", {}), "anchor_info": res.get("anchor_info", {})}


def merge_context_orders(orders: dict[str, dict], caps: dict[str, int], context_order: list[str],
                         lineage_cap_fraction: float | None, total_limit: int = 30) -> dict:
    """Round-robin merge across contexts with per-context caps and a GLOBAL soft lineage cap."""
    remaining = {}
    ctx_cap = {}
    for cid in context_order:
        cap = int(caps.get(cid, 0))
        if cap <= 0 or cid not in orders:
            continue
        ctx_cap[cid] = cap
        remaining[cid] = list(orders[cid]["ordered"])
    available_total = sum(min(ctx_cap[c], len(remaining[c])) for c in remaining)
    target = min(int(total_limit), available_total)
    cap_count = None if lineage_cap_fraction is None else max(
        1, int(math.ceil(float(lineage_cap_fraction) * max(1, target))))
    lineage_count: collections.Counter = collections.Counter()
    ctx_count: collections.Counter = collections.Counter()
    selected: list[tuple[str, str]] = []
    # round-robin cursor over contexts
    contexts = [c for c in context_order if c in remaining]
    while len(selected) < target:
        progressed = False
        # first try under-cap candidates in round-robin order
        for cid in contexts:
            if len(selected) >= target:
                break
            if ctx_count[cid] >= ctx_cap[cid] or not remaining[cid]:
                continue
            reps = orders[cid]["reps"]
            pick_idx = None
            if cap_count is None:
                pick_idx = 0
            else:
                for j, k in enumerate(remaining[cid]):
                    if lineage_count[reps[k]["row"].get("lineage_broad")] < cap_count:
                        pick_idx = j
                        break
            if pick_idx is not None:
                k = remaining[cid].pop(pick_idx)
                selected.append((cid, k))
                ctx_count[cid] += 1
                lineage_count[reps[k]["row"].get("lineage_broad")] += 1
                progressed = True
        if progressed:
            continue
        # no under-cap candidate anywhere: soft cap allows over-cap selection in order
        for cid in contexts:
            if len(selected) >= target:
                break
            if ctx_count[cid] >= ctx_cap[cid] or not remaining[cid]:
                continue
            k = remaining[cid].pop(0)
            selected.append((cid, k))
            ctx_count[cid] += 1
            lineage_count[orders[cid]["reps"][k]["row"].get("lineage_broad")] += 1
            progressed = True
        if not progressed:
            break
    selected_keys = [k for _, k in selected]
    by_ctx: dict[str, list[str]] = collections.defaultdict(list)
    for cid, k in selected:
        by_ctx[cid].append(k)
    merged = {}
    for cid in context_order:
        if cid not in orders:
            continue
        o = orders[cid]
        sel_ctx = by_ctx.get(cid, [])
        status = dict(o["status"])
        for k in sel_ctx:
            status[k] = {"status": "selected", "reason": o["status"].get(k, {}).get("reason", "selected")}
        merged[cid] = {"selected": sel_ctx, "reps": o["reps"], "pref_of": o["pref_of"],
                       "status": status, "worst_of": o["worst_of"],
                       "admissible": sorted(o["ordered"]), "anchor_info": o.get("anchor_info", {})}
    return {"selected": selected_keys, "selected_by_context": dict(by_ctx),
            "context_results": merged, "lineage_counts": dict(lineage_count),
            "soft_cap_count": cap_count, "cap_fraction": lineage_cap_fraction,
            "target": target}


def _competitors_for_selected(selected_keys: list[str], reps: dict, status: dict, pref_of: dict,
                              geom_policy: dict) -> dict:
    sym_of = {k: (reps[k]["row"].get("symmetry") or None) for k in reps}
    out = {}
    excluded = [k for k in reps if k not in set(selected_keys)]
    for s in selected_keys:
        geom = []
        for k in excluded:
            rel = G.geometry_distance(reps[s].get("descriptor"), reps[k].get("descriptor"),
                                      geom_policy, symmetry_a=sym_of.get(s), symmetry_b=sym_of.get(k))
            if rel.get("comparable") and rel.get("distance") is not None:
                veto, why = G.acoustic_veto(reps[s].get("metrics"), reps[k].get("metrics"), geom_policy)
                geom.append({"key": k, "design_hash": reps[k]["row"].get("design_hash"),
                             "context_id": reps[k]["row"].get("context_id"),
                             "distance": rel["distance"],
                             "status": status.get(k, {}).get("reason"),
                             "acoustic_veto": veto, "veto_reasons": why})
        geom.sort(key=lambda x: (x["distance"], str(x["design_hash"])))
        qs = sorted(excluded, key=lambda k: (pref_of.get(k, (999,)), S.stable_key(reps[k]["row"])))
        qcomp = [{"key": k, "design_hash": reps[k]["row"].get("design_hash"),
                  "context_id": reps[k]["row"].get("context_id"),
                  "status": status.get(k, {}).get("reason"),
                  "worst_rms_deg": max((S.quality_summary(reps[k].get("metrics"), reps[k]["row"]).get("h_rms_deg") or 999),
                                       (S.quality_summary(reps[k].get("metrics"), reps[k]["row"]).get("v_rms_deg") or 999))}
                 for k in qs[:3]]
        out[s] = {"nearest_geometric_excluded": geom[:3], "nearest_quality_excluded": qcomp}
    return out
