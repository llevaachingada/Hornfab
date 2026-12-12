"""Freeze kappa on the grid the SEARCH actually optimises (protocol §3 S.3/S.4).

Why this exists: `speaker_v1 = L_spk + kappa*F` is optimised on the 28-sample search grid, but the
first freeze used full-grid (51-sample) L_spk.  Measured on the 13 calibration rows, IQR(L_spk) is
0.0845 on the full grid and 0.1501 on the search grid, so the full-grid kappa would leave F at 0.28
of L_spk's spread instead of the intended 0.5 - a silent 1.8x re-weighting.  kappa is therefore
fitted on the same grid as the L_spk it multiplies.  Same rows, same score id, no row dropped.

Emulation caveat, stated because it cannot be removed without a solve: the search-grid L_spk is
produced by scoring the stored 51-sample fields restricted to the 28 search samples (plus one
sample below 300 Hz, because the score band starts there and the stored grid brackets it).  A real
28-sample solve would put 300.0 Hz where the emulation uses the nearest stored sample.  That is a
constant-ish edge approximation; it is recorded and does not change the ordering.

    .venv\\Scripts\\python.exe docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\kappa_search_grid.py
"""
from __future__ import annotations

import glob
import hashlib
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = HERE / "kappa_calibration_search_grid.json"


def iqr(values) -> float:
    a = np.asarray(values, float)
    return float(np.percentile(a, 75) - np.percentile(a, 25))


def main() -> int:
    kappa_doc = json.loads((HERE / "kappa_calibration_v2.json").read_text(encoding="utf-8"))
    old = kappa_doc["record"]
    cal = list(old["calibration_cases"])
    grid = json.loads((HERE / "grid_choice.json").read_text(encoding="utf-8"))["base"]

    full, f_val = {}, {}
    for path in glob.glob(str(HERE / "cases_v2" / "*.json")):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        diag = data.get("diagnostics") or {}
        name = str(diag.get("case_name"))
        if name in cal:
            full[name] = float(data["l_spk"])
            f_val[name] = float(diag["f_fitness"])
    missing = [n for n in cal if n not in full]
    if missing:
        raise SystemExit(f"calibration rows missing from cases_v2: {missing}")

    rows = []
    for name in cal:
        residual = float(grid["per_case_residual"][name])
        median = float(grid["median_shift"])
        rows.append({"case": name, "l_spk_full": full[name],
                     "l_spk_search_grid": full[name] + median + residual,
                     "f": f_val[name], "residual": residual})
    l_spk = [r["l_spk_search_grid"] for r in rows]
    f_vals = [r["f"] for r in rows]
    iqr_full, iqr_l, iqr_f = iqr([r["l_spk_full"] for r in rows]), iqr(l_spk), iqr(f_vals)
    kappa = 0.5 * iqr_l / iqr_f
    loo = []
    for i in range(len(rows)):
        rest_l = [v for j, v in enumerate(l_spk) if j != i]
        rest_f = [v for j, v in enumerate(f_vals) if j != i]
        loo.append(0.5 * iqr(rest_l) / iqr(rest_f))

    case_list = [r["case"] for r in rows]
    record = {
        "formula": "kappa = 0.5 * IQR(L_spk) / IQR(F), both on the SEARCH grid",
        "score_id": "speaker_l_spk_v2",
        "fitness_id": "home_w1_v1",
        "cohort": "Home brief, 12-inch box, horn EPW 8, centred pose, W1 measured and inside the gate",
        "calibration_cases": case_list,
        "case_list_sha16": hashlib.sha256(
            json.dumps(case_list, separators=(",", ":")).encode()).hexdigest()[:16],
        "n_cases": len(rows),
        "grid_id": grid["grid_hz"] and "see grid_choice.json",
        "grid_samples_emulated": int(grid["n_samples"]),
        "iqr_l_spk": iqr_l,
        "iqr_f": iqr_f,
        "iqr_l_spk_full_grid": iqr_full,
        "kappa_leave_one_out_min": min(loo),
        "kappa_leave_one_out_max": max(loo),
        "frozen_utc_rev6_v2_search_grid": "2026-12-12",
        "evidence": "docs/evidence/campaign_rev6_2026-12-12/speaker/{grid_choice.json,cases_v2/*.json}",
        "note": ("Fitted on the grid the optimiser optimises, because L_spk in speaker_v1 is the "
                 "search-grid L_spk. Fitting on full-grid L_spk would leave F at 0.28 of L_spk's "
                 "spread instead of 0.5. Search-grid L_spk is emulated from stored fields; see the "
                 "module docstring for the one-sample edge approximation."),
    }
    # kappa is a derived field, kept out of the hashed record so the digest covers the inputs.
    payload = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    out = {"record": record, "kappa": kappa, "rows": rows,
           "record_sha16": hashlib.sha256(payload).hexdigest()[:16],
           "old_full_grid": {"kappa": old["kappa"], "iqr_l_spk": old["iqr_l_spk"],
                             "case_list_sha16": old["case_list_sha16"]}}
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")

    print(f"rows {len(rows)}  IQR(L) full {iqr_full:.6f}  search {iqr_l:.6f}  IQR(F) {iqr_f:.6f}")
    print(f"kappa search-grid = {kappa!r}   (old full-grid {old['kappa']!r})")
    print(f"kappa*IQR(F) = {kappa * iqr_f:.6f}  0.5*IQR(L) = {0.5 * iqr_l:.6f}")
    print(f"leave-one-out {min(loo):.6f} .. {max(loo):.6f}  span {max(loo) - min(loo):.6f}")
    print(f"record sha16 {out['record_sha16']}")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
