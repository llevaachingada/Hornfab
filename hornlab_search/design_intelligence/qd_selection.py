"""QD archive elite selection - quality-diversity selection, baselines and manifests.

Pure, deterministic CPU functions over a census ledger, indexed acoustic screening
metrics and realized geometry descriptors.  No solver, no GPU, no archive writes.
The retrospective archive is an indexing/decision aid, not a claim of evolution.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np

from . import qd_acoustics as A
from . import qd_geometry as G

SCHEMA = "qd-portfolio-v1"


def canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False)


def sha256_json(obj) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def stable_key(row: dict) -> tuple:
    return (str(row.get("design_hash") or ""), str(row.get("key") or ""),
            str(row.get("run") or ""))


def _row_dims(row: dict) -> list[float]:
    dims = row.get("dims")
    if dims is None:
        try:
            dims = json.loads(row.get("dims_json") or "[]")
        except ValueError:
            dims = []
    return [float(x) for x in (dims or [])[:3]]


def quality_summary(metrics: dict | None, row: dict) -> dict:
    dims = _row_dims(row)
    out = {"width_mm": dims[0] if len(dims) > 0 else None,
           "height_mm": dims[1] if len(dims) > 1 else None,
           "depth_mm": dims[2] if len(dims) > 2 else None,
           "h_mean_deg": None, "h_rms_deg": None, "v_mean_deg": None, "v_rms_deg": None,
           "h_window_miss_deg": None, "v_window_miss_deg": None,
           "hf_h_excursion_deg": None, "hf_v_excursion_deg": None,
           "hf_8_127_h_min_deg": None, "hf_8_127_v_min_deg": None,
           "hf_127_16_h_min_deg": None, "hf_127_16_v_min_deg": None,
           "loading_700_1000_min_re": None, "loading_700_1000_max_abs_im": None,
           "loading_800_1100_min_re": None,
           "offaxis_outside_max_db": None, "di_mean_db": None, "islands_max": None}
    if not metrics:
        return out
    w1h, w1v = metrics.get("w1_h") or {}, metrics.get("w1_v") or {}
    out.update({
        "h_mean_deg": w1h.get("mean_deg"), "h_rms_deg": w1h.get("rms_deg"),
        "v_mean_deg": w1v.get("mean_deg"), "v_rms_deg": w1v.get("rms_deg"),
        "h_window_miss_deg": w1h.get("window_miss_deg"),
        "v_window_miss_deg": w1v.get("window_miss_deg"),
        "hf_8_127_h_min_deg": (((metrics.get("hf_8_127") or {}).get("h") or {}).get("min_deg")),
        "hf_8_127_v_min_deg": (((metrics.get("hf_8_127") or {}).get("v") or {}).get("min_deg")),
        "hf_127_16_h_min_deg": (((metrics.get("hf_127_16") or {}).get("h") or {}).get("min_deg")),
        "hf_127_16_v_min_deg": (((metrics.get("hf_127_16") or {}).get("v") or {}).get("min_deg")),
        "loading_700_1000_min_re": (metrics.get("loading_700_1000") or {}).get("min_re_z"),
        "loading_700_1000_max_abs_im": (metrics.get("loading_700_1000") or {}).get("max_abs_im_z"),
        "loading_800_1100_min_re": (metrics.get("loading_800_1100") or {}).get("min_re_z"),
        "offaxis_outside_max_db": _max_optional([
            (metrics.get("offaxis") or {}).get("cut_out_h_max_db"),
            (metrics.get("offaxis") or {}).get("cut_out_v_max_db"),
            (metrics.get("offaxis") or {}).get("lobe_out_max_db")]),
        "di_mean_db": (metrics.get("offaxis") or {}).get("di_mean_db"),
        "islands_max": (metrics.get("offaxis") or {}).get("islands_max"),
    })
    exc = []
    for band in ("hf_8_127", "hf_127_16"):
        for plane in ("h", "v"):
            e = (((metrics.get(band) or {}).get(plane) or {}).get("worst_window_excursion_deg"))
            if e is not None:
                exc.append(float(e))
    if exc:
        out["hf_h_excursion_deg"] = max(
            [float((((metrics.get(b) or {}).get("h") or {}).get("worst_window_excursion_deg"))
                   or 0.0) for b in ("hf_8_127", "hf_127_16")])
        out["hf_v_excursion_deg"] = max(
            [float((((metrics.get(b) or {}).get("v") or {}).get("worst_window_excursion_deg"))
                   or 0.0) for b in ("hf_8_127", "hf_127_16")])
    return out


def _max_optional(vals):
    vv = [float(v) for v in vals if v is not None and math.isfinite(float(v))]
    return max(vv) if vv else None


def acoustic_qualification(row: dict, metrics: dict | None, policy: dict) -> dict:
    """Quality-floor screening; categorical support rules, no hard RMS gate by default.

    Owner amendment 2026-12-14: the ~5 degree per-plane RMS is a soft review reference that
    neither rejects nor qualifies.  An optional ``max_rms_deg`` or ``max_h/v_rms_deg`` in
    the policy floor is available for an explicit diagnostic sensitivity lane only.
    """
    prof = policy["profile"]
    floor = policy.get("quality_floor") or {}
    reasons: list[str] = []
    soft_flags: list[str] = []
    if int(row.get("quarantined") or 0):
        reasons.append("cache_collision_quarantined")
    cohort_flag = str(row.get("cohort_flag") or "")
    if cohort_flag:
        reasons.append(f"research_only:{cohort_flag}")
    if str(row.get("profile") or "") == "other":
        reasons.append("brief_not_target_profile")
    state = str(row.get("state") or "")
    if state != "scorable":
        reasons.append(f"state_{state or 'unknown'}")
    if row.get("dup_of"):
        reasons.append("duplicate_marker")
    if int(row.get("response_conflict") or 0):
        reasons.append("response_conflict")
    if not int(row.get("has_response") or 0):
        reasons.append("missing_response")
    if not int(row.get("has_mesh") or 0):
        reasons.append("missing_mesh")
    known = policy.get("known_controls") or {}
    dh = str(row.get("design_hash") or "")
    if dh in known:
        ctl = known[dh]
        if ctl.get("qualified") is False:
            reasons.append(f"known_control:{ctl.get('label', 'control')}")
    if reasons:
        return {"qualified": False, "stage": "eligibility", "reasons": reasons,
                "soft_flags": soft_flags, "band": None,
                "evidence_tier": (metrics or {}).get("evidence_tier")}
    if not metrics:
        return {"qualified": False, "stage": "indexed", "reasons": ["indexed_features_unavailable"],
                "soft_flags": soft_flags, "band": None, "evidence_tier": None}
    band = prof["band_id"]
    for plane in ("h", "v"):
        w = metrics.get(f"w1_{plane}") or {}
        if w.get("status") != A.STATUS_VALID:
            reasons.append(f"w1_{plane}_{w.get('status', 'missing')}")
            continue
        mean = w.get("mean_deg")
        rms = w.get("rms_deg")
        pw = prof[plane]
        if mean is None or rms is None:
            reasons.append(f"w1_{plane}_missing_value")
            continue
        if not (pw["angle_lo_deg"] <= mean <= pw["angle_hi_deg"]):
            reasons.append(f"mean_{plane}_outside_window")
        if rms > float(floor.get("soft_rms_reference_deg", 5.0)):
            soft_flags.append(f"soft_rms_{plane}_above_5deg")
        tol = floor.get("max_rms_deg", floor.get(f"max_{plane}_rms_deg"))
        if tol is not None and rms > float(tol):
            reasons.append(f"rms_{plane}_above_diagnostic_floor")
    # F3 in-band multilobe islands (categorical multibole flag per acoustic policy)
    off = metrics.get("offaxis") or {}
    isl = off.get("islands_max")
    if isl is not None and float(isl) > 0.0:
        reasons.append("multilobe_island_in_band")
    # Severe HF / lobe / loading failure flags (documented; not used to fill).
    severe = policy.get("severe_failure", {})
    if metrics.get("evidence_tier") in ("verified_16k", "provisional_12k7"):
        for bandk in ("hf_8_127", "hf_127_16"):
            for plane in ("h", "v"):
                hb = ((metrics.get(bandk) or {}).get(plane) or {})
                if hb.get("status") == A.STATUS_CENSORED:
                    reasons.append(f"{bandk}_{plane}_hf_censored")
                if hb.get("status") == A.STATUS_VALID:
                    exc = hb.get("worst_window_excursion_deg")
                    if exc is not None and exc > float(severe.get("hf_excursion_deg", 15.0)):
                        reasons.append(f"{bandk}_{plane}_severe_window_excursion")
                    mn = hb.get("min_deg")
                    if mn is not None and mn < float(severe.get("hf_min_deg", 20.0)):
                        reasons.append(f"{bandk}_{plane}_severe_narrowing")
    cut = _max_optional([off.get("cut_out_h_max_db"), off.get("cut_out_v_max_db"),
                         off.get("lobe_out_max_db")])
    if cut is not None and cut > float(severe.get("lobe_outside_db", -1.0)):
        reasons.append("severe_lobe_outside_peak")
    ld = metrics.get("loading_700_1000") or {}
    if ld.get("status") == A.STATUS_VALID and ld.get("min_re_z") is not None:
        if float(ld["min_re_z"]) <= float(severe.get("loading_min_re_z", 0.0)):
            reasons.append("severe_nonpositive_loading_re")
    return {"qualified": not reasons, "stage": "acoustic_floor" if reasons else "qualified",
            "reasons": reasons, "soft_flags": soft_flags, "band": band,
            "evidence_tier": metrics.get("evidence_tier")}


def preference_key(row: dict, metrics: dict | None, desc: dict | None,
                   policy: dict, variant: str = "quality") -> tuple:
    """Frozen lexicographic preference key (lower is better). H and V equal weight."""
    q = quality_summary(metrics, row)
    h_rms = 999.0 if q["h_rms_deg"] is None else float(q["h_rms_deg"])
    v_rms = 999.0 if q["v_rms_deg"] is None else float(q["v_rms_deg"])
    worst = max(h_rms, v_rms)
    sym = math.sqrt((h_rms * h_rms + v_rms * v_rms) / 2.0)
    if q["h_window_miss_deg"] is None or q["v_window_miss_deg"] is None:
        miss = 999.0
    else:
        miss = float(q["h_window_miss_deg"]) + float(q["v_window_miss_deg"])
    hf_exc = None
    if q["hf_h_excursion_deg"] is not None or q["hf_v_excursion_deg"] is not None:
        hf_exc = max(q["hf_h_excursion_deg"] or 0.0, q["hf_v_excursion_deg"] or 0.0)
    hf_missing = 1 if hf_exc is None else 0
    hf_val = hf_exc if hf_exc is not None else 999.0
    lmin = q["loading_700_1000_min_re"]
    lim = q["loading_700_1000_max_abs_im"]
    # Loading preference is a deficit from the declared 0.5 diagnostic reference, not a
    # reward for arbitrarily high Re (a high-Re resonance can be worse). Lower |Im| is
    # preferred only as a tie-break; both raw Re and signed Im are reported separately.
    load_def = max(0.0, 0.5 - float(lmin)) if lmin is not None else 999.0
    load_im = float(lim) if lim is not None else 999.0
    outside = q["offaxis_outside_max_db"]
    outside_pen = float(outside) if outside is not None else 0.0  # more negative better
    width = q["width_mm"] if q["width_mm"] is not None else 1e6
    key_stable = stable_key(row)
    if variant == "loading":
        return (round(load_def, 6), round(load_im, 6), round(miss, 6), round(worst, 6),
                round(sym, 6), hf_missing, round(hf_val, 6), round(outside_pen, 6),
                round(width, 3), key_stable)
    if variant == "compact":
        return (round(width, 3), round(miss, 6), round(worst, 6), round(sym, 6),
                hf_missing, round(hf_val, 6), round(load_def, 6), round(load_im, 6),
                round(outside_pen, 6), key_stable)
    if variant == "compact_loading":
        return (round(width, 3), round(load_def, 6), round(load_im, 6), round(miss, 6),
                round(worst, 6), round(sym, 6), hf_missing, round(hf_val, 6),
                round(outside_pen, 6), key_stable)
    return (round(miss, 6), round(worst, 6), round(sym, 6), hf_missing, round(hf_val, 6),
            round(load_def, 6), round(load_im, 6), round(outside_pen, 6), round(width, 3),
            key_stable)


def pareto_axes(row: dict, metrics: dict | None, policy: dict) -> tuple[float, ...]:
    q = quality_summary(metrics, row)
    h = 999.0 if q["h_rms_deg"] is None else float(q["h_rms_deg"])
    v = 999.0 if q["v_rms_deg"] is None else float(q["v_rms_deg"])
    lmin = q["loading_700_1000_min_re"]
    loading = max(0.0, 0.5 - float(lmin)) if lmin is not None else 999.0
    width = 1e6 if q["width_mm"] is None else float(q["width_mm"])
    return (h, v, loading, width)


PARETO_EPS = (0.25, 0.25, 0.05, 10.0)


def epsilon_nondominated(items: list[dict], axes_fn, eps: tuple) -> list[dict]:
    """Simple epsilon-tolerance nondominated filter (lower better on all axes)."""
    scored = [(axes_fn(it), it) for it in items]
    out = []
    for i, (a, it) in enumerate(scored):
        dominated = False
        for j, (b, other) in enumerate(scored):
            if i == j:
                continue
            if (all(b[k] <= a[k] + eps[k] * 0.5 for k in range(len(a)))
                    and any(b[k] < a[k] - eps[k] * 0.5 for k in range(len(a)))):
                dominated = True
                break
        if not dominated:
            out.append(it)
    return out


# ------------------------------------------------------------------ CVT

def fit_cvt(vectors: list[list[float]], k: int, seed: int = 20261216,
            max_iter: int = 50) -> dict:
    v = np.asarray(vectors, dtype=float)
    if v.ndim != 2 or len(v) == 0:
        return {"error": "no_vectors"}
    k = max(1, min(int(k), len(v)))
    rng = np.random.default_rng(int(seed))
    # k-means++ deterministic with rng
    centers = [v[rng.integers(0, len(v))].copy()]
    d2 = np.sum((v - centers[0]) ** 2, axis=1)
    for _ in range(1, k):
        tot = float(d2.sum())
        if tot <= 0:
            idx = int(rng.integers(0, len(v)))
        else:
            probs = d2 / tot
            idx = int(rng.choice(len(v), p=probs))
        centers.append(v[idx].copy())
        d2 = np.minimum(d2, np.sum((v - centers[-1]) ** 2, axis=1))
    c = np.asarray(centers, dtype=float)
    for _ in range(int(max_iter)):
        dist = np.sum((v[:, None, :] - c[None, :, :]) ** 2, axis=2)
        lab = np.argmin(dist, axis=1)
        newc = c.copy()
        for j in range(k):
            m = lab == j
            if np.any(m):
                newc[j] = v[m].mean(axis=0)
        if np.allclose(newc, c, atol=1e-9):
            c = newc
            break
        c = newc
    # canonical order: lexicographic rows, then digest
    order = np.lexsort(np.flipud(c.T))
    c = c[order]
    digest = hashlib.sha256(np.ascontiguousarray(c, dtype="<f8").tobytes()).hexdigest()
    return {"k": int(k), "seed": int(seed), "centroids": c, "centroid_sha256": digest,
            "feature_names": list(G.CVT_FEATURE_NAMES),
            "feature_scales": list(G.CVT_FEATURE_SCALES)}


def assign_cvt_vector(vec: list[float] | None, centroids: np.ndarray) -> int | None:
    if vec is None:
        return None
    a = np.asarray(vec, dtype=float)
    d = np.sum((centroids - a[None, :]) ** 2, axis=1)
    return int(np.argmin(d))


# ------------------------------------------------------------------ selection

def _relation(reps: dict, a_key: str, b_key: str, geom_policy: dict,
              sym_of: dict) -> dict:
    a, b = reps[a_key], reps[b_key]
    rel = G.geometry_distance(a.get("descriptor"), b.get("descriptor"), geom_policy,
                              symmetry_a=sym_of.get(a_key), symmetry_b=sym_of.get(b_key))
    identity_ok = (rel.get("comparable") and rel.get("symmetry_ok", False)
                   and rel.get("source_ok", False) and rel.get("span_ok", False))
    threshold = float(geom_policy.get("redundancy_threshold", 1.0))
    eps = float(geom_policy.get("boundary_eps", 1e-6))
    near_boundary = rel.get("distance") is not None and abs(rel["distance"] - threshold) <= eps
    if rel.get("exact"):
        if identity_ok:
            veto, why = G.acoustic_veto(a.get("metrics"), b.get("metrics"), geom_policy)
            rel["acoustic_veto"] = veto
            rel["acoustic_veto_reasons"] = why
            rel["redundant"] = (not veto)
        else:
            rel["acoustic_veto"] = False
            rel["acoustic_veto_reasons"] = []
            rel["redundant"] = False
            rel["indeterminate"] = True
    elif (identity_ok and rel.get("distance") is not None
          and rel["distance"] < threshold - eps and not near_boundary):
        veto, why = G.acoustic_veto(a.get("metrics"), b.get("metrics"), geom_policy)
        rel["acoustic_veto"] = veto
        rel["acoustic_veto_reasons"] = why
        rel["redundant"] = (not veto)
    else:
        # Partial/unknown geometry, identity mismatch or boundary interval: never collapse.
        rel["acoustic_veto"] = False
        rel["acoustic_veto_reasons"] = []
        rel["redundant"] = False
        if near_boundary:
            rel["indeterminate"] = True
    return rel


def _identity_key(desc: dict | None) -> tuple:
    d = desc or {}
    return (d.get("record_sha256"), d.get("span"), d.get("symmetry"),
            d.get("source_exit_radius_mm"), d.get("source_exit_angle_deg"))


def _prep_reps(items: list[dict], geom_policy: dict) -> tuple[list[str], dict, dict]:
    """Canonical qualified representatives (unique design/record identity, not mirrors)."""
    items = sorted(items, key=lambda x: (x["preference"], stable_key(x["row"])))
    reps: dict[str, dict] = {}
    dropped: dict[str, dict] = {}
    seen_design: dict[tuple, str] = {}
    seen_record: dict[tuple, str] = {}
    for it in items:
        row = it["row"]
        k = str(row["key"])
        dh = str(row.get("design_hash") or "")
        key_id = _identity_key(it.get("descriptor"))
        design_key = (dh, key_id[2], key_id[3], key_id[4])  # design + source/symmetry identity
        if design_key in seen_design:
            dropped[k] = {"status": "rejected", "reason": "same_design_duplicate",
                          "representative": seen_design[design_key]}
            continue
        if key_id[0] and key_id in seen_record:
            dropped[k] = {"status": "rejected", "reason": "exact_geometry_duplicate",
                          "representative": seen_record[key_id]}
            continue
        seen_design[design_key] = k
        if key_id[0]:
            seen_record[key_id] = k
        reps[k] = it
    return list(reps.keys()), reps, dropped


def select_portfolio(items: list[dict], *, policy: dict, geom_policy: dict,
                     limit: int = 30, regret_band: float | None = None,
                     variant: str = "quality", anchors: bool = True,
                     compute_competitors: bool = True) -> dict:
    """Quality-constrained greedy max-min selection over qualified representatives."""
    keys, reps, dropped = _prep_reps(items, geom_policy)
    sym_of = {k: (reps[k]["row"].get("symmetry") or None) for k in keys}
    pref_of = {k: preference_key(reps[k]["row"], reps[k].get("metrics"),
                                 reps[k].get("descriptor"), policy, variant=variant)
               for k in keys}
    if regret_band is None:
        regret_band = float(policy.get("selection", {}).get("regret_band_deg", 1.0))
    worst_of = {}
    for k in keys:
        q = quality_summary(reps[k].get("metrics"), reps[k]["row"])
        wr = max(q["h_rms_deg"] or 999.0, q["v_rms_deg"] or 999.0)
        worst_of[k] = wr
    best_worst = min(worst_of.values()) if worst_of else 999.0
    # admissible = quality within declared regret band AND soft review envelope;
    # epsilon Pareto extremes are also admitted only inside that envelope.
    envelope = policy.get("selection", {}).get("portfolio_quality_envelope_deg", 5.0)
    pareto_eps = tuple(policy.get("selection", {}).get("pareto_eps", PARETO_EPS))
    pareto_items = [{"k": k} for k in keys]
    pareto_axes_fn = lambda it: pareto_axes(reps[it["k"]]["row"], reps[it["k"]].get("metrics"), policy)
    extremes = epsilon_nondominated(pareto_items, pareto_axes_fn, pareto_eps)
    extreme_keys = {it["k"] for it in extremes}
    envelope_keys = {k for k in keys if envelope is None or worst_of[k] <= float(envelope)}
    admissible = {k for k in keys
                  if k in envelope_keys and
                  (worst_of[k] <= best_worst + float(regret_band) or k in extreme_keys)}
    # anchors (only from admissible pool; a poor candidate is never rescued by a niche)
    selected: list[str] = []
    anchor_info: dict[str, str] = {}
    status: dict[str, dict] = dict(dropped)
    for k in keys:
        status.setdefault(k, {"status": "not_selected", "reason": "pending"})

    def _add_anchor(key: str, label: str) -> None:
        if key is None or key in selected or len(selected) >= int(limit):
            return
        if key not in reps or key not in admissible:
            return
        if selected:
            for s in selected:
                rel = _relation(reps, key, s, geom_policy, sym_of)
                if rel.get("redundant"):
                    anchor_info[key] = f"anchor_{label}_redundant_with_{s}"
                    return
        selected.append(key)
        anchor_info[key] = label

    if anchors:
        if admissible:
            _add_anchor(min(admissible, key=lambda k: pref_of[k]), "quality")
            # best loading, best compact, best HF among admissible (ties by preference)
            def _load_key(k):
                qs = quality_summary(reps[k].get("metrics"), reps[k]["row"])
                lmin = qs["loading_700_1000_min_re"]
                lim = qs["loading_700_1000_max_abs_im"]
                if lmin is None:
                    return (999.0, 999.0, pref_of[k])
                return (max(0.0, 0.5 - float(lmin)),
                        float(lim) if lim is not None else 999.0, pref_of[k])
            load_keys = [k for k in admissible
                         if quality_summary(reps[k].get("metrics"), reps[k]["row"])[
                             "loading_700_1000_min_re"] is not None]
            if load_keys:
                _add_anchor(min(load_keys, key=_load_key), "loading")
            widths = [k for k in admissible if quality_summary(reps[k].get("metrics"),
                                                               reps[k]["row"])["width_mm"] is not None]
            if widths:
                _add_anchor(min(widths, key=lambda k: (quality_summary(reps[k].get("metrics"),
                                                                        reps[k]["row"])["width_mm"],
                                                         pref_of[k])), "compact")
            hf_keys = [k for k in admissible
                       if quality_summary(reps[k].get("metrics"), reps[k]["row"])[
                           "hf_h_excursion_deg"] is not None]
            if hf_keys:
                _add_anchor(min(hf_keys, key=lambda k: pref_of[k]), "hf")
    # incremental state for remaining keys
    min_dist: dict[str, float] = {k: float("inf") for k in keys}
    nearest_sel: dict[str, str | None] = {k: None for k in keys}
    redundant_with: dict[str, str] = {}
    noncomparable: set[str] = set()
    veto_edges: set[tuple[str, str]] = set()
    dist_to_selected: dict[str, dict[str, dict]] = {}

    def _record(s: str, k: str, rel: dict) -> None:
        dist_to_selected.setdefault(s, {})[k] = {
            "distance": rel.get("distance"), "comparable": bool(rel.get("comparable")),
            "redundant": bool(rel.get("redundant")),
            "acoustic_veto": bool(rel.get("acoustic_veto")),
            "veto_reasons": rel.get("acoustic_veto_reasons") or [],
        }

    if selected:
        # update all against each existing anchor (in order)
        for s in selected:
            for k in keys:
                if k in selected:
                    continue
                if k in status and status[k].get("reason") in (
                        "same_design_duplicate", "exact_geometry_duplicate"):
                    continue
                rel = _relation(reps, k, s, geom_policy, sym_of)
                _record(s, k, rel)
                d = rel.get("distance")
                if d is None:
                    noncomparable.add(k)
                    continue
                if not rel.get("comparable"):
                    noncomparable.add(k)
                if rel.get("redundant"):
                    redundant_with.setdefault(k, s)
                if rel.get("acoustic_veto") and d <= float(
                        geom_policy["redundancy_threshold"]):
                    veto_edges.add((k, s))
                if d < min_dist[k]:
                    min_dist[k] = d
                    nearest_sel[k] = s
    # greedy
    while len(selected) < int(limit):
        best = None
        for k in keys:
            if k in selected:
                continue
            if k in redundant_with:
                continue
            if k not in admissible:
                continue
            if selected and not math.isfinite(min_dist[k]):
                continue
            nov = min_dist[k] if selected else float("inf")
            # maximize novelty; tie-break pref_of ascending, then stable key ascending
            cand = (nov,)
            if best is None or (nov > best[0] or
                                (nov == best[0] and (pref_of[k], stable_key(reps[k]["row"])) <
                                 (pref_of[best[1]], stable_key(reps[best[1]]["row"])))):
                best = (nov, k)
        if best is None:
            break
        k = best[1]
        selected.append(k)
        # update distances to this new selected
        for kk in keys:
            if kk in selected:
                continue
            if kk in status and status[kk].get("reason") in (
                    "same_design_duplicate", "exact_geometry_duplicate"):
                continue
            rel = _relation(reps, kk, k, geom_policy, sym_of)
            _record(k, kk, rel)
            d = rel.get("distance")
            if d is None:
                noncomparable.add(kk)
                continue
            if not rel.get("comparable"):
                noncomparable.add(kk)
            if rel.get("redundant"):
                redundant_with.setdefault(kk, k)
            if rel.get("acoustic_veto") and d <= float(
                    geom_policy["redundancy_threshold"]):
                veto_edges.add((kk, k))
            if d < min_dist[kk]:
                min_dist[kk] = d
                nearest_sel[kk] = k
    # final statuses
    sel_set = set(selected)
    for k in keys:
        if k in sel_set:
            status[k] = {"status": "selected", "reason": anchor_info.get(k, "greedy_maxmin")}
        elif k in redundant_with:
            status[k] = {"status": "rejected", "reason": "redundant_with_selected",
                         "representative": redundant_with[k],
                         "distance": min_dist[k]}
        elif k not in envelope_keys:
            status[k] = {"status": "rejected", "reason": "quality_envelope_exceeded",
                         "partial_geometry": k in noncomparable}
        elif k not in admissible:
            status[k] = {"status": "rejected", "reason": "quality_regret_band",
                         "partial_geometry": k in noncomparable}
        else:
            status[k] = {"status": "rejected", "reason": "budget_limit",
                         "distance": min_dist[k] if math.isfinite(min_dist[k]) else None,
                         "partial_geometry": k in noncomparable}
    # nearest selected distance for every selected (pairwise among the selected set)
    nearest_sel_sel: dict[str, float | None] = {}
    for s in selected:
        ds = []
        for o in selected:
            if o == s:
                continue
            rel = _relation(reps, s, o, geom_policy, sym_of)
            if rel.get("distance") is not None:
                ds.append(float(rel["distance"]))
        nearest_sel_sel[s] = min(ds) if ds else None
    # nearest competitors for each selected (geometric and quality)
    competitors: dict[str, dict] = {}
    excluded = [k for k in keys if k not in sel_set]
    for s in selected:
        nearest_geom = []
        if compute_competitors:
            cached = dist_to_selected.get(s, {})
            for k in excluded:
                rec = cached.get(k)
                if rec is None:
                    rel = _relation(reps, s, k, geom_policy, sym_of)
                    rec = {"distance": rel.get("distance"),
                           "comparable": bool(rel.get("comparable")),
                           "acoustic_veto": bool(rel.get("acoustic_veto")),
                           "veto_reasons": rel.get("acoustic_veto_reasons") or []}
                if rec.get("comparable") and rec.get("distance") is not None:
                    nearest_geom.append({"key": k, "design_hash": reps[k]["row"].get("design_hash"),
                                         "distance": rec["distance"],
                                         "status": status.get(k, {}).get("reason"),
                                         "acoustic_veto": rec.get("acoustic_veto", False),
                                         "veto_reasons": rec.get("veto_reasons", [])})
            nearest_geom.sort(key=lambda x: (x["distance"], x["design_hash"]))
        # quality competitor: closest in preference rank (or best better-quality)
        q_sorted = sorted(excluded, key=lambda k: (pref_of[k], stable_key(reps[k]["row"])))
        nearest_q = [
            {"key": k, "design_hash": reps[k]["row"].get("design_hash"),
             "status": status.get(k, {}).get("reason"),
             "preference": list(pref_of[k][:5]), "worst_rms_deg": worst_of[k]}
            for k in q_sorted[:3]
        ] if compute_competitors else []
        competitors[str(reps[s]["row"]["key"])] = {
            "selected_design_hash": reps[s]["row"].get("design_hash"),
            "nearest_geometric_excluded": nearest_geom[:3],
            "nearest_quality_excluded": nearest_q,
            "nearest_selected_distance": nearest_sel_sel.get(s),
            "anchor": anchor_info.get(s),
            "acoustic_veto_edges": sorted([list(x) for x in veto_edges if s in x])[:5],
        }
    return {
        "selected": selected,
        "status": status,
        "reps": reps,
        "pref_of": pref_of,
        "worst_of": worst_of,
        "extreme_keys": sorted(extreme_keys),
        "admissible": sorted(admissible),
        "competitors": competitors,
        "anchor_info": anchor_info,
        "best_worst_rms": best_worst,
        "regret_band": float(regret_band),
        "variant": variant,
    }


# ------------------------------------------------------------------ baselines

def baseline_score_ordered(items: list[dict], *, policy: dict, geom_policy: dict,
                           limit: int = 30) -> dict:
    keys, reps, dropped = _prep_reps(items, geom_policy)
    sym_of = {k: (reps[k]["row"].get("symmetry") or None) for k in keys}
    order = sorted(keys, key=lambda k: (preference_key(reps[k]["row"], reps[k].get("metrics"),
                                                       reps[k].get("descriptor"), policy),
                                        stable_key(reps[k]["row"])))
    selected: list[str] = []
    status = dict(dropped)
    for k in keys:
        status.setdefault(k, {"status": "not_selected", "reason": "pending"})
    for k in order:
        if len(selected) >= limit:
            status[k] = {"status": "rejected", "reason": "budget_limit"}
            continue
        red = None
        for s in selected:
            rel = _relation(reps, k, s, geom_policy, sym_of)
            if rel.get("redundant"):
                red = s
                break
        if red:
            status[k] = {"status": "rejected", "reason": "redundant_with_selected",
                         "representative": red}
        else:
            selected.append(k)
            status[k] = {"status": "selected", "reason": "score_ordered"}
    return {"selected": selected, "status": status, "reps": reps}


def baseline_top_quality(items: list[dict], *, policy: dict, geom_policy: dict,
                         limit: int = 30) -> dict:
    keys, reps, dropped = _prep_reps(items, geom_policy)
    order = sorted(keys, key=lambda k: (preference_key(reps[k]["row"], reps[k].get("metrics"),
                                                       reps[k].get("descriptor"), policy),
                                        stable_key(reps[k]["row"])))
    selected = order[:limit]
    status = dict(dropped)
    for k in keys:
        status[k] = {"status": "selected" if k in selected else "rejected",
                     "reason": "top_quality" if k in selected else "budget_limit"}
    return {"selected": selected, "status": status, "reps": reps}


def baseline_one_per_run(items: list[dict], *, policy: dict, geom_policy: dict,
                         limit: int = 30) -> dict:
    keys, reps, dropped = _prep_reps(items, geom_policy)
    best_by_run: dict[str, str] = {}
    for k in sorted(keys, key=lambda k: (preference_key(reps[k]["row"], reps[k].get("metrics"),
                                                        reps[k].get("descriptor"), policy),
                                         stable_key(reps[k]["row"]))):
        run = str(reps[k]["row"].get("run") or "")
        best_by_run.setdefault(run, k)
    selected = list(best_by_run.values())[:limit]
    status = dict(dropped)
    for k in keys:
        status[k] = {"status": "selected" if k in selected else "rejected",
                     "reason": "one_per_run" if k in selected else "budget_limit"}
    return {"selected": selected, "status": status, "reps": reps}


def baseline_dimension_only(items: list[dict], *, policy: dict, geom_policy: dict,
                            limit: int = 30, tol_mm: float = 30.0) -> dict:
    keys, reps, dropped = _prep_reps(items, geom_policy)
    order = sorted(keys, key=lambda k: (preference_key(reps[k]["row"], reps[k].get("metrics"),
                                                       reps[k].get("descriptor"), policy),
                                        stable_key(reps[k]["row"])))
    selected, dims = [], []
    status = dict(dropped)
    for k in keys:
        status.setdefault(k, {"status": "not_selected", "reason": "pending"})
    for k in order:
        if len(selected) >= limit:
            status[k] = {"status": "rejected", "reason": "budget_limit"}
            continue
        d = _row_dims(reps[k]["row"])
        if len(d) < 3:
            status[k] = {"status": "rejected", "reason": "missing_dims"}
            continue
        dup = None
        for s_idx, sd in zip(selected, dims):
            if all(abs(a - b) <= tol_mm for a, b in zip(d, sd)):
                dup = s_idx
                break
        if dup:
            status[k] = {"status": "rejected", "reason": "redundant_dimensions",
                         "representative": dup}
        else:
            selected.append(k)
            dims.append(d)
            status[k] = {"status": "selected", "reason": "dimension_only"}
    return {"selected": selected, "status": status, "reps": reps}


def baseline_cvt(items: list[dict], *, policy: dict, geom_policy: dict,
                 limit: int = 30, k_cells: int = 60) -> dict:
    keys, reps, dropped = _prep_reps(items, geom_policy)
    vecs, vkeys = [], []
    for k in keys:
        v = G.normalized_cvt_vector(reps[k].get("descriptor"))
        if v is not None:
            vecs.append(v)
            vkeys.append(k)
    if not vecs:
        return {"selected": [], "status": dropped, "reps": reps, "cvt": {"error": "no_vectors"}}
    cvt = fit_cvt(vecs, k_cells)
    c = cvt["centroids"]
    cells: dict[int, list[str]] = {}
    cell_of = {}
    for k, v in zip(vkeys, vecs):
        ci = assign_cvt_vector(v, c)
        cell_of[k] = ci
        cells.setdefault(ci, []).append(k)
    elites = []
    for ci, ks in cells.items():
        best = min(ks, key=lambda k: (preference_key(reps[k]["row"], reps[k].get("metrics"),
                                                     reps[k].get("descriptor"), policy),
                                      stable_key(reps[k]["row"])))
        elites.append((preference_key(reps[best]["row"], reps[best].get("metrics"),
                                      reps[best].get("descriptor"), policy), best, ci))
    elites.sort(key=lambda x: (x[0], x[1]))
    selected = [best for _, best, _ in elites[:limit]]
    status = dict(dropped)
    for k in keys:
        if k not in cell_of:
            status[k] = {"status": "rejected", "reason": "missing_cvt_projection"}
        elif k in selected:
            status[k] = {"status": "selected", "reason": f"cvt_{k_cells}_elite",
                         "cell": int(cell_of[k])}
        else:
            status[k] = {"status": "rejected", "reason": "cvt_not_elite_or_budget",
                         "cell": int(cell_of[k])}
    return {"selected": selected, "status": status, "reps": reps, "cvt": cvt,
            "cell_of": cell_of, "n_cells": len(cells)}


def evaluate_selection(res: dict, items: list[dict], geom_policy: dict,
                       policy: dict, *, cvt_cells: dict | None = None) -> dict:
    reps = res["reps"]
    sel = res["selected"]
    sym_of = {k: (reps[k]["row"].get("symmetry") or None) for k in reps}
    keys = list(reps.keys())
    q = [quality_summary(reps[k].get("metrics"), reps[k]["row"]) for k in sel]
    worst = [max(x["h_rms_deg"] or 999.0, x["v_rms_deg"] or 999.0) for x in q]
    best_all = min(max(quality_summary(reps[k].get("metrics"), reps[k]["row"])["h_rms_deg"] or 999.0,
                       quality_summary(reps[k].get("metrics"), reps[k]["row"])["v_rms_deg"] or 999.0)
                   for k in keys) if keys else None
    # pairwise distinctness among selected
    pair_d, redundant_pairs, noncomp_pairs = [], 0, 0
    for i in range(len(sel)):
        for j in range(i + 1, len(sel)):
            rel = _relation(reps, sel[i], sel[j], geom_policy, sym_of)
            if not rel.get("comparable"):
                noncomp_pairs += 1
                continue
            pair_d.append(float(rel["distance"]))
            if rel.get("redundant"):
                redundant_pairs += 1
    # nearest selected distance (for each selected after the first)
    nearest_sel = []
    for i, a in enumerate(sel):
        ds = []
        for j, b in enumerate(sel):
            if i == j:
                continue
            rel = _relation(reps, a, b, geom_policy, sym_of)
            if rel.get("comparable"):
                ds.append(float(rel["distance"]))
        if ds:
            nearest_sel.append(min(ds))
    cov = None
    if cvt_cells is not None:
        cells = {cvt_cells.get(k) for k in sel if cvt_cells.get(k) is not None}
        cov = {"covered_cells": len(cells), "total_cells": len(set(cvt_cells.values())),
               "share": (len(cells) / max(1, len(set(cvt_cells.values()))))}
    return {
        "selected_count": len(sel),
        "best_pool_worst_rms": best_all,
        "selected_best_worst_rms": min(worst) if worst else None,
        "selected_median_worst_rms": float(np.median(worst)) if worst else None,
        "selected_worst_worst_rms": max(worst) if worst else None,
        "quality_regret_median": (float(np.median(worst) - best_all) if worst and best_all is not None else None),
        "h_mean_range": [min([x["h_mean_deg"] or 0 for x in q] or [0]),
                         max([x["h_mean_deg"] or 0 for x in q] or [0])],
        "v_mean_range": [min([x["v_mean_deg"] or 0 for x in q] or [0]),
                         max([x["v_mean_deg"] or 0 for x in q] or [0])],
        "width_median_mm": float(np.median([x["width_mm"] for x in q if x["width_mm"] is not None]))
        if any(x["width_mm"] is not None for x in q) else None,
        "width_max_mm": max([x["width_mm"] for x in q if x["width_mm"] is not None], default=None),
        "loading_min_re_median": float(np.median([x["loading_700_1000_min_re"] for x in q
                                                  if x["loading_700_1000_min_re"] is not None]))
        if any(x["loading_700_1000_min_re"] is not None for x in q) else None,
        "pairwise_distance_min": min(pair_d) if pair_d else None,
        "pairwise_distance_median": float(np.median(pair_d)) if pair_d else None,
        "distinct_pairs": len(sel) * (len(sel) - 1) // 2,
        "redundant_pairs": redundant_pairs,
        "noncomparable_pairs": noncomp_pairs,
        "nearest_selected_distance_min": min(nearest_sel) if nearest_sel else None,
        "nearest_selected_distance_median": float(np.median(nearest_sel)) if nearest_sel else None,
        "cvt_coverage": cov,
    }


def jaccard(a: list[str] | set[str], b: list[str] | set[str]) -> float:
    sa, sb = set(a), set(b)
    if not sa and not sb:
        return 1.0
    return len(sa & sb) / max(1, len(sa | sb))
