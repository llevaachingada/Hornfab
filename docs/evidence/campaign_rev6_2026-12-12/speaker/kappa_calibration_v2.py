"""Kappa re-freeze (owner rule 2026-12-11, step 3).

Calibration set, exactly as specified: **Home brief**, **12-inch** box, horn **EPW 8**,
**centred** pose, **W1 measured and inside the angle gate**, **one row per horn**.

Reads the v2 case JSONs only (``cases_v2/``); never solves, never re-scores.  Prints the table and
the frozen-candidate record; the parent copies the record into ``search/speaker_fitness.py``.

    .venv\\Scripts\\python.exe docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\kappa_calibration_v2.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
CASES = HERE / "cases_v2"
HOME_BRIEF = "home_two_way_80x50_xo900_w500_steady.yaml"
WINDOW = {"h": 80.0, "v": 50.0}      # brief target.coverage_h_deg / coverage_v_deg
TOL_DEG = 5.0
BOX, EPW = "12in", 8.0


def brief_basename(run_tier: str | None) -> str | None:
    """The brief_file basename recorded by the run whose standalone response was used."""
    if not run_tier:
        return None
    cfg = REPO / "runs" / str(run_tier) / "config.yaml"
    if not cfg.is_file():
        return None
    raw = yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}
    brief = raw.get("brief_file")
    return Path(str(brief)).name if brief else None


def horn_epw_of(case_dir: Path) -> float | None:
    """Horn mesh EPW as recorded by the case.

    ``horn_epw`` is authoritative.  ``elements_per_wavelength`` is stale for the
    ``home_next_2026-12-09_epw8`` staging (6.0 recorded while ``horn_epw`` is 8.0 and the horn mesh
    is byte-identical to the EPW8 campaign case of the same design hash), so it is only a fallback.
    """
    path = Path(case_dir) / "case.json"
    if not path.is_file():
        return None
    record = json.loads(path.read_text(encoding="utf-8"))
    for key in ("horn_epw", "elements_per_wavelength"):
        value = record.get(key)
        if isinstance(value, (int, float)):
            return float(value)
    return None


def centred(case_dir: Path) -> bool:
    path = Path(case_dir) / "case.json"
    if not path.is_file():
        return False
    record = json.loads(path.read_text(encoding="utf-8"))
    offset = record.get("pose_offset_mm")
    if offset in (None, [0.0, 0.0], [0, 0], (0.0, 0.0)):
        return True
    return False


def iqr(values) -> float:
    a = np.asarray(values, dtype=float)
    return float(np.percentile(a, 75) - np.percentile(a, 25))


def main() -> int:
    rows, rejected = [], {}
    for path in sorted(CASES.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        diag = data.get("diagnostics") or {}
        name = str(diag.get("case_name") or data.get("case_name") or path.stem)
        why = None
        if str(diag.get("box")) != BOX:
            why = f"box={diag.get('box')}"
        elif horn_epw_of(Path(str(diag.get("case_dir", "")))) != EPW:
            why = f"horn_epw={horn_epw_of(Path(str(diag.get('case_dir', ''))))}"
        elif not centred(Path(str(diag.get("case_dir", "")))):
            why = "not centred"
        elif brief_basename(diag.get("standalone_run_tier")) != HOME_BRIEF:
            why = f"brief={brief_basename(diag.get('standalone_run_tier'))}"
        else:
            w1 = diag.get("w1") or {}
            means = {a: w1.get(f"w1_{a}_mean_deg") for a in ("h", "v")}
            if means["h"] is None or means["v"] is None:
                why = "W1 mean unmeasured"
            else:
                outside = [a for a in ("h", "v") if abs(float(means[a]) - WINDOW[a]) > TOL_DEG]
                if outside:
                    why = "outside angle gate: " + ",".join(
                        f"{a}={float(means[a]):.1f}" for a in outside)
        f_value = diag.get("f_fitness")
        if why is None and f_value is None:
            why = "F unavailable"
        if why:
            rejected[name] = why
            continue
        rows.append({"case": name, "horn": str(diag.get("horn")),
                     "design_hash": str(diag.get("design_hash")),
                     "l_spk": float(data["l_spk"]), "f": float(f_value),
                     "h_mean": float((diag.get("w1") or {})["w1_h_mean_deg"]),
                     "v_mean": float((diag.get("w1") or {})["w1_v_mean_deg"])})

    # One row per horn.  Deterministic rule: keep the row with the lowest L_spk, report ties.
    by_horn: dict[str, dict] = {}
    duplicates = []
    for row in sorted(rows, key=lambda r: (r["design_hash"], r["l_spk"])):
        key = row["design_hash"]
        if key in by_horn:
            duplicates.append(f"{row['case']} (dropped, {by_horn[key]['case']} kept)")
            continue
        by_horn[key] = row
    selected = sorted(by_horn.values(), key=lambda r: r["case"])

    if len(selected) < 5:
        print(f"REFUSED: only {len(selected)} rows survive the calibration filter")
        print(json.dumps(rejected, indent=1))
        return 1

    l_spk = [r["l_spk"] for r in selected]
    f_val = [r["f"] for r in selected]
    iqr_l, iqr_f = iqr(l_spk), iqr(f_val)
    kappa = 0.5 * iqr_l / iqr_f
    loo = []
    for i in range(len(selected)):
        rest_l = [v for j, v in enumerate(l_spk) if j != i]
        rest_f = [v for j, v in enumerate(f_val) if j != i]
        loo.append(0.5 * iqr(rest_l) / iqr(rest_f))

    print(f"calibration rows: {len(selected)}  (from {len(rows)} candidates, "
          f"{len(rejected)} rejected)")
    print(f"  {'case':32s} {'horn':14s} {'L_spk':>7s} {'F':>7s} {'H':>6s} {'V':>6s}")
    for r in selected:
        print(f"  {r['case']:32s} {r['horn'][:14]:14s} {r['l_spk']:7.4f} {r['f']:7.4f} "
              f"{r['h_mean']:6.2f} {r['v_mean']:6.2f}")
    print(f"  IQR(L_spk) = {iqr_l:.10f}   IQR(F) = {iqr_f:.10f}")
    print(f"  kappa      = {kappa!r}   ratio 0.5*IQR(L)/(kappa*IQR(F)) = "
          f"{0.5 * iqr_l / (kappa * iqr_f):.6f}")
    print(f"  leave-one-out kappa: min {min(loo):.6f}  max {max(loo):.6f}  "
          f"span {max(loo) - min(loo):.6f}")

    case_list = [r["case"] for r in selected]
    list_hash = hashlib.sha256(json.dumps(case_list, separators=(",", ":")).encode()).hexdigest()[:16]
    print(f"  case-list sha256[:16] = {list_hash}")

    record = {
        "formula": "kappa = 0.5 * IQR(L_spk) / IQR(F)",
        "score_id": "speaker_l_spk_v2",
        "fitness_id": "home_w1_v1",
        "cohort": "Home brief, 12-inch, horn EPW 8, centred pose, W1 measured and inside the gate",
        "calibration_cases": case_list,
        "case_list_sha16": list_hash,
        "n_cases": len(selected),
        "iqr_l_spk": iqr_l, "iqr_f": iqr_f, "kappa": kappa,
        "kappa_leave_one_out_min": min(loo), "kappa_leave_one_out_max": max(loo),
        "frozen_utc_rev6_v2": "2026-12-12",
        "evidence": "docs/evidence/campaign_rev6_2026-12-12/speaker/cases_v2/*.json",
        "note": ("Re-frozen under the owner rule 2026-12-11 (phase-aligned delay, score v2). "
                 "One row per horn. Do not edit a field without re-freezing the record and its test."),
    }
    print("\nrecord:")
    print(json.dumps(record, indent=1, sort_keys=True))
    if rejected:
        print("\nrejected:")
        for name, why in sorted(rejected.items()):
            print(f"  {name}: {why}")
    (HERE / "kappa_calibration_v2.json").write_text(
        json.dumps({"record": record, "rejected": rejected, "duplicates": duplicates},
                   indent=1, sort_keys=True), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
