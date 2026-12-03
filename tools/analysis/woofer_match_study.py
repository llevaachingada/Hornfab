"""WP1 CPU study: woofer-matched angular level vs level+slope on the archived horn patterns.

Research overlay only. Read-only over ``response.npz``; no solve, no mesher, no BL, no scoring
change. Implements the pre-declared protocol in
``docs/evidence/woofer_matched_directivity_2026-12-02/WP1_STUDY_PROTOCOL.md``.

Run from the repo root, e.g.

  .venv/Scripts/python.exe -B tools/analysis/woofer_match_study.py \
      --generation 20261202T041828Z-9eea76d0b9 --half 0.3333333333333333 \
      --out docs/evidence/woofer_matched_directivity_2026-12-02/wp1_study_level.json

Nothing in this module is imported by production code.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import time
from pathlib import Path

import numpy as np

from hornlab_search.solve.cache import load_response
from hornlab_search.system import angular_match as am
from hornlab_search.system import compatibility as compat

#: declared driver screen references (Sd cm^2 from the committed T/S YAML)
DRIVERS = {"10PR320": 347.0, "12PR300": 533.0}
#: declared angle sets per plane (protocol section 5)
ANGLE_SETS = {"H": (("H30", 30.0), ("H60", 60.0)),
              "V": (("V15", 15.0), ("V30", 30.0), ("V60", 60.0))}


def _fingerprint(plane: str, resp, angles: np.ndarray, levels: np.ndarray,
                 asset_id: str) -> compat.HornFingerprint:
    return compat.make_fingerprint(
        plane, resp.freqs_hz, angles, levels,
        source=f"stored_{plane.lower()}_cut", asset_id=asset_id,
        data_quality="SCREEN_MAGNITUDE level-only (stored cuts; no phase claim)")


def _subset(record: am.PatternRecord, limit_deg: float) -> am.PatternRecord:
    keep = np.abs(np.asarray(record.angles_deg, dtype=float)) <= float(limit_deg) + 1e-9
    return am.PatternRecord(
        plane=record.plane, freqs_hz=record.freqs_hz,
        angles_deg=np.asarray(record.angles_deg)[keep],
        levels_db=np.asarray(record.levels_db)[:, keep],
        null_mask=np.asarray(record.null_mask)[:, keep],
        reference=record.reference, source=record.source, fidelity=record.fidelity,
        asset_id=record.asset_id, reference_status=record.reference_status,
        floor_db=record.floor_db, support=record.support, unknown=record.unknown)


def _rank(x: np.ndarray) -> np.ndarray:
    order = np.argsort(x, kind="stable")
    ranks = np.empty(x.size, dtype=float)
    ranks[order] = np.arange(x.size, dtype=float)
    # average ties
    sx = x[order]
    i = 0
    while i < sx.size:
        j = i
        while j + 1 < sx.size and sx[j + 1] == sx[i]:
            j += 1
        if j > i:
            ranks[order[i:j + 1]] = 0.5 * (i + j)
        i = j + 1
    return ranks


def _spearman(a: np.ndarray, b: np.ndarray) -> float | None:
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 3:
        return None
    ra, rb = _rank(a[ok]), _rank(b[ok])
    ra = ra - ra.mean()
    rb = rb - rb.mean()
    den = math.sqrt(float((ra * ra).sum()) * float((rb * rb).sum()))
    return None if den == 0.0 else float((ra * rb).sum() / den)


def _pareto_front(points: list[tuple[float, float]]) -> list[int]:
    keep = []
    for i, (x, y) in enumerate(points):
        dominated = any(
            (xx <= x and yy <= y) and (xx < x or yy < y)
            for j, (xx, yy) in enumerate(points) if j != i)
        if not dominated:
            keep.append(i)
    return keep


def _top_k_overlap(a: np.ndarray, b: np.ndarray, k: int = 10) -> float:
    ok = np.isfinite(a) & np.isfinite(b)
    idx = np.nonzero(ok)[0]
    if idx.size < k:
        return float("nan")
    ta = set(idx[np.argsort(a[idx], kind="stable")[:k]].tolist())
    tb = set(idx[np.argsort(b[idx], kind="stable")[:k]].tolist())
    return len(ta & tb) / float(k)


def _candidate_rows(snap: dict, half: float, fc_list: list[float], min_freqs: int,
                    limit: int | None) -> list[dict]:
    obs = snap["observations"]
    rows = []
    seen_design: dict[str, int] = {}
    for o in obs:
        if not o.get("has_response") or o.get("dup_of") or o.get("error"):
            continue
        if o.get("physical_id_conflict"):
            continue
        feats = o.get("features") or {}
        dh = str(o.get("design_hash") or o["key"])
        seen_design[dh] = seen_design.get(dh, 0) + 1
        rows.append({
            "key": o["key"], "design_hash": dh,
            "family": o.get("family") or "?", "grid": o.get("grid"),
            "response_digest": o.get("response_digest"),
            "distance_m": feats.get("distance_m"),
            "source_motion": feats.get("source_motion"),
            "source_motion_basis": feats.get("source_motion_basis"),
            "angle_convention": feats.get("angle_convention"),
            "conv_key": feats.get("conv_key"),
        })
    rows.sort(key=lambda r: (r["family"], str(r["distance_m"]), r["grid"] or "", r["key"]))
    # One occurrence per physical horn (design hash). Repeats are the same geometry solved or
    # archived twice; counting them would inflate a rank. First in the deterministic order wins.
    deduped, seen = [], set()
    for r in rows:
        if r["design_hash"] in seen:
            continue
        seen.add(r["design_hash"])
        deduped.append(r)
    removed = len(rows) - len(deduped)
    rows = deduped
    for r in rows:
        r["duplicate_occurrences_removed"] = removed
    return rows


def _support_from_curves(curves_path: Path, half: float, fc_list: list[float],
                         min_freqs: int, rows: list[dict]) -> list[dict]:
    """Prefilter with the stored grid (cheap); the npz is the final authority."""
    z = np.load(curves_path)
    grids = {k.split("__")[0]: k for k in z.files}
    by_grid = {gid: z[gid + "__freqs"] for gid in grids}
    out = []
    for r in rows:
        f = by_grid.get(r["grid"])
        if f is None:
            continue
        n_ok = 0
        for fc in fc_list:
            lo, hi = fc / 2.0**half, fc * 2.0**half
            if int(((f >= lo) & (f <= hi)).sum()) >= min_freqs:
                n_ok += 1
        if n_ok:
            r = dict(r)
            r["fc_prefilter"] = n_ok
            out.append(r)
    return out


def _evaluate(row: dict, half: float, fc_list: list[float], min_freqs: int) -> dict:
    path = Path(row["key"]) / "response.npz"
    resp = load_response(path)
    result = {**row, "path": str(path), "planes": {}, "refusals": []}
    for plane, angle_attr, spl_attr in (("H", "h_angles_deg", "spl_h_db"),
                                        ("V", "v_angles_deg", "spl_v_db")):
        angles = getattr(resp, angle_attr, None)
        levels = getattr(resp, spl_attr, None)
        if angles is None or levels is None:
            result["refusals"].append(f"{plane}: no stored cut arrays")
            continue
        fp = _fingerprint(plane, resp, np.asarray(angles, dtype=float),
                          np.asarray(levels, dtype=float), row["key"])
        if not fp.accepted:
            result["refusals"].append(f"{plane}: " + "; ".join(fp.reasons))
            continue
        base = am.PatternRecord.from_fingerprint(fp)
        per_plane = {}
        for fc in fc_list:
            band = compat.select_overlap_band(fp.freqs_hz, fc, half_octaves=half,
                                              min_freqs=min_freqs)
            if not band.accepted:
                per_plane[str(fc)] = {"accepted": False, "reasons": list(band.reasons)}
                continue
            fc_out = {"band_hz": [band.f_lo_hz, band.f_hi_hz],
                      "n_freqs": band.n_freqs, "angles": {}}
            for driver, sd_cm2 in DRIVERS.items():
                a_m = math.sqrt(sd_cm2 * 1e-4 / math.pi)
                sets = {}
                for name, limit in ANGLE_SETS[plane]:
                    sub = _subset(base, limit)
                    ref_sub = am.piston_record(plane, fp.freqs_hz, sub.angles_deg, a_m)
                    lu = am.level_mismatch(sub, a_m=a_m, band=band,
                                           freq_weights=np.ones(band.n_freqs),
                                           dir_weights=np.ones(sub.n_dirs))
                    lw = am.level_mismatch(sub, a_m=a_m, band=band)
                    # Declared gap rule (adjudication N5): the bound must not be tighter than
                    # the archive's own sampling, or every coarse grid is refused by construction.
                    f_in = np.asarray(sub.freqs_hz, dtype=float)
                    f_in = f_in[(f_in >= band.f_lo_hz) & (f_in <= band.f_hi_hz)]
                    gaps = np.diff(np.log2(f_in)) if f_in.size > 1 else np.array([0.0])
                    max_gap = max(am.DEFAULT_MAX_GAP_OCT, 1.05 * float(gaps.max()))
                    sl = am.slope_mismatch(sub, ref_sub, f_span_hz=(band.f_lo_hz, band.f_hi_hz),
                                           max_gap_oct=max_gap, min_points=3)
                    sets[name] = {
                        "e_level_uniform_db": lu.e_level_db if lu.accepted else None,
                        "e_level_weighted_db": lw.e_level_db if lw.accepted else None,
                        "e_slope_db_per_oct": sl.e_slope_db_per_oct if sl.accepted else None,
                        "slope_residual_db": sl.fit_residual_db if sl.accepted else None,
                        "n_slope_points": sl.n_points, "n_angle_set": int(sub.n_dirs),
                        "max_gap_oct_used": (float(sl.max_gap_oct) if sl.accepted
                                             else float(max_gap)),
                        "null_fraction": (
                            float(np.mean(np.asarray(sub.null_mask, dtype=bool)))
                            if np.size(sub.null_mask) else None),
                        "reasons": (list(lu.reasons) + list(lw.reasons) + list(sl.reasons))[:4],
                    }
                fc_out["angles"][driver] = sets
            per_plane[str(fc)] = fc_out
        result["planes"][plane] = per_plane
    return result


def _cohort_key(case: dict) -> str:
    return (f"{case.get('distance_m')}|{case.get('source_motion')}|"
            f"{case.get('angle_convention')}")


def _summarise(cases: list[dict], half: float, fc_list: list[float]) -> dict:
    """Per cohort x (fc, plane, angle set, driver) rank statistics.

    Cohorts (distance_m, source_motion, angle_convention) are never pooled: a 2 m finite-radius
    pressure is not a 10 m one, and an inferred source motion is not a recorded one.
    """
    summary = {}
    cohorts = sorted({_cohort_key(c) for c in cases})
    for cohort in cohorts:
        sub_cases = [c for c in cases if _cohort_key(c) == cohort]
        for plane in ("H", "V"):
            for name, _limit in ANGLE_SETS[plane]:
                for fc in fc_list:
                    for driver in DRIVERS:
                        cohort_keys, lvl_u, lvl_w, slope = [], [], [], []
                        for case in sub_cases:
                            p = (case["planes"].get(plane) or {}).get(str(fc))
                            if not p or p.get("accepted") is False:
                                continue
                            s = (p.get("angles") or {}).get(driver, {}).get(name)
                            if not s or s.get("e_level_uniform_db") is None:
                                continue
                            cohort_keys.append(case["key"])
                            lvl_u.append(s["e_level_uniform_db"])
                            lvl_w.append(s["e_level_weighted_db"]
                                         if s["e_level_weighted_db"] is not None else np.nan)
                            slope.append(s["e_slope_db_per_oct"]
                                         if s["e_slope_db_per_oct"] is not None else np.nan)
                        a_u, a_w, a_s = (np.asarray(lvl_u, float), np.asarray(lvl_w, float),
                                         np.asarray(slope, float))
                        label = f"{cohort}|{plane}|{name}|{fc:g}|{driver}"
                        if a_u.size < 3:
                            summary[label] = {"n": int(a_u.size), "status": "insufficient"}
                            continue
                        both = np.isfinite(a_u) & np.isfinite(a_w) & np.isfinite(a_s)
                        idx = np.nonzero(both)[0]
                        pts = [(float(a_u[i]), float(a_s[i])) for i in idx]
                        front = _pareto_front(pts) if len(pts) >= 3 else []
                        reversals = []
                        for ii in range(len(idx)):
                            for jj in range(ii + 1, len(idx)):
                                i, j = idx[ii], idx[jj]
                                if abs(a_u[i] - a_u[j]) < 1.0 and abs(a_s[i] - a_s[j]) > 0.5:
                                    reversals.append({
                                        "a": cohort_keys[i], "b": cohort_keys[j],
                                        "d_level": float(a_u[i] - a_u[j]),
                                        "d_slope": float(a_s[i] - a_s[j])})
                        summary[label] = {
                            "n": int(both.sum()),
                            "spearman_level_uniform_vs_weighted": _spearman(a_u, a_w),
                            "spearman_level_vs_slope": _spearman(a_u, a_s),
                            "top10_overlap_uniform_vs_weighted": _top_k_overlap(a_u, a_w),
                            "top10_overlap_level_vs_slope": _top_k_overlap(a_u, a_s),
                            "pareto_front_size": len(front),
                            "reversal_pairs": len(reversals),
                            "reversal_examples": reversals[:5],
                            "median_e_level_uniform_db": float(np.nanmedian(a_u)),
                            "median_e_slope_db_per_oct": float(np.nanmedian(a_s)),
                            "status": "ok",
                        }
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--generation", default="20261202T041828Z-9eea76d0b9")
    ap.add_argument("--root", default="runs/explorer")
    ap.add_argument("--half", type=float, default=1.0 / 3.0)
    ap.add_argument("--min-freqs", type=int, default=3)
    ap.add_argument("--fc", type=float, nargs="+", default=[800, 900, 1000, 1100])
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--also-level-half", action="store_true",
                    help="also record the ±1/2-octave level value for comparison")
    args = ap.parse_args()

    root = Path(args.root)
    t0 = time.time()
    with gzip.open(root / f"snapshot-{args.generation}.json.gz", "rt", encoding="utf-8") as fh:
        snap = json.load(fh)
    rows = _candidate_rows(snap, args.half, args.fc, args.min_freqs, args.limit)
    rows = _support_from_curves(root / f"snapshot-{args.generation}.curves.npz",
                               args.half, args.fc, args.min_freqs, rows)
    if args.limit is not None and args.limit < len(rows):
        # deterministic stratified shortlist drawn from the ELIGIBLE set (protocol section 6)
        stride = max(1, len(rows) // args.limit)
        rows = rows[::stride][:args.limit]
    print(f"candidates after grid prefilter: {len(rows)}  ({time.time() - t0:.2f}s)")
    cases = []
    for n, row in enumerate(rows, 1):
        try:
            cases.append(_evaluate(row, args.half, args.fc, args.min_freqs))
        except Exception as exc:  # noqa: BLE001 - one bad file must not stop the census
            cases.append({**row, "planes": {}, "refusals": [f"{type(exc).__name__}: {exc}"]})
        if n % 100 == 0:
            print(f"  {n}/{len(rows)}  {time.time() - t0:.1f}s")
    summary = _summarise(cases, args.half, args.fc)
    payload = {
        "schema": "woofer-match-study-v1",
        "generation": args.generation,
        "half_octaves": args.half,
        "min_freqs": args.min_freqs,
        "fc_list": args.fc,
        "n_cases": len(cases),
        "n_refused": sum(1 for c in cases if not any(
            v for p in c["planes"].values() for v in p.values() if isinstance(v, dict))),
        "runtime_s": round(time.time() - t0, 3),
        "drivers": DRIVERS,
        "angle_sets": {k: [n for n, _ in v] for k, v in ANGLE_SETS.items()},
        "summary": summary,
        "cases": cases,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=1, sort_keys=True), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size} bytes, {payload['runtime_s']}s)")
    for key, val in summary.items():
        if val.get("status") == "ok":
            rho_lw = val.get("spearman_level_uniform_vs_weighted")
            rho_ls = val.get("spearman_level_vs_slope")
            top = val.get("top10_overlap_level_vs_slope")
            print(f"{key:22} n={val['n']:4d} "
                  f"rho(L,Lw)={rho_lw if rho_lw is None else round(rho_lw, 3)} "
                  f"rho(L,S)={rho_ls if rho_ls is None else round(rho_ls, 3)} "
                  f"top10={top if top is None else round(top, 2)} "
                  f"pareto={val['pareto_front_size']:3d} rev={val['reversal_pairs']:3d}")
        else:
            print(f"{key:22} {val}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
