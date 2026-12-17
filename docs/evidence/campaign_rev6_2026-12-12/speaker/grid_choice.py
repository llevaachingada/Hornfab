"""Which small set of extra frequencies fixes the 28-sample grid (protocol §3 S.3).

CPU only, stored 51-point fields, no solve.  For each candidate grid it scores every EPW8 case
(12-inch and 10-inch, pose variants excluded from selection) and prints:

* ``median`` - the common shift (L_grid - L_full) that a search absorbs as a constant;
* ``max |residual|`` - the worst per-case deviation from that shift, which is what mis-ranks horns;
* how many cases exceed 0.05.

Grids tried (each is the 28 search samples + the listed extra stored samples):
  base        : 28 + edge support only
  mid4        : + the four 1/12-octave midpoints of 1.6-4 kHz
  mid7        : + all seven 1/12-octave mids of 1.6-4 kHz
  seam        : + the stored top sample (4031.747 Hz), the reference's splice seam
Cache is written after every case, so a stop loses at most one case.

    .venv\\Scripts\\python.exe docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\grid_choice.py
"""
from __future__ import annotations

import contextvars
import json
import statistics
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))

from hornlab_search.system import speaker_score as ss  # noqa: E402
from hornlab_search.system.speaker_solve import installed_frequencies  # noqa: E402

CACHE_PATH = HERE / "grid_choice_cache.json"
REPORT_PATH = HERE / "grid_choice.json"
TARGET = 0.05

_ORIG = ss._load_case
_ACTIVE: contextvars.ContextVar = contextvars.ContextVar("active", default=None)


def _patched(case_dir):
    case, data, third = _ORIG(case_dir)
    idx = _ACTIVE.get()
    if idx is None:
        return case, data, third
    idx = np.asarray(idx, int)
    sub = dict(data)
    n = len(data["freqs_hz"])
    sub["freqs_hz"] = np.asarray(data["freqs_hz"])[idx]
    for key in ("pressure", "balloon_pressure", "impedance"):
        arr = np.asarray(data[key])
        if arr.shape[0] == n:
            sub[key] = arr[idx]
    return case, sub, third


ss._load_case = _patched


def nearest(freqs: np.ndarray, want: float) -> int:
    return int(np.argmin(np.abs(freqs - want)))


def main() -> int:
    cases = []
    for path in sorted((HERE / "cases_v2").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        diag = data.get("diagnostics") or {}
        if str(diag.get("score_id")) != ss.SPEAKER_SCORE_ID:
            continue
        case_dir = Path(str(diag.get("case_dir", "")))
        if not (case_dir / "fields.npz").is_file():
            continue
        record = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
        epw = float(record.get("horn_epw") or record.get("elements_per_wavelength") or 0.0)
        cases.append({"name": str(diag.get("case_name")), "case_dir": str(case_dir),
                      "box": str(record.get("box")), "epw": epw,
                      "pose": bool(record.get("pose_offset_mm") not in (None, [0.0, 0.0], [0, 0])),
                      "full_l_spk": float(data["l_spk"])})
    selection = [c for c in cases if c["epw"] == 8.0 and not c["pose"]]
    freqs = np.asarray(np.load(Path(selection[0]["case_dir"]) / "fields.npz")["freqs_hz"], float)

    want = np.asarray(installed_frequencies(), float)
    base = sorted({0} | {nearest(freqs, f) for f in want})
    mid_targets = [1858.0, 2135.744, 2397.291, 2690.869, 3020.398, 3390.282, 3805.463]
    mid_idx = [nearest(freqs, f) for f in mid_targets]
    seam_idx = [len(freqs) - 1]

    grids = {
        "base": base,
        "base+mid4": sorted(set(base) | set(mid_idx[1:3] + mid_idx[4:6])),
        "base+mid7": sorted(set(base) | set(mid_idx)),
        "base+seam": sorted(set(base) | set(seam_idx)),
        "base+mid7+seam": sorted(set(base) | set(mid_idx) | set(seam_idx)),
    }
    cache = json.loads(CACHE_PATH.read_text(encoding="utf-8")) if CACHE_PATH.is_file() else {}

    def score(case_dir: Path, idx) -> float:
        token = _ACTIVE.set(tuple(int(i) for i in idx))
        try:
            return float(ss.score_case(case_dir).l_spk)
        finally:
            _ACTIVE.reset(token)

    report = {}
    for gname, idx in grids.items():
        values = {}
        for c in selection:
            key = f"{c['name']}|{gname}"
            if key not in cache:
                cache[key] = score(Path(c["case_dir"]), idx)
                CACHE_PATH.write_text(json.dumps(cache), encoding="utf-8")
            values[c["name"]] = float(cache[key])
        deltas = {c["name"]: values[c["name"]] - c["full_l_spk"] for c in selection}
        median = float(statistics.median(deltas.values()))
        resid = {n: d - median for n, d in deltas.items()}
        worst = max(resid, key=lambda n: abs(resid[n]))
        over = sorted([n for n, r in resid.items() if abs(r) > TARGET], key=lambda n: -abs(resid[n]))
        n_solve = len(idx) - 1
        report[gname] = {
            "n_samples": len(idx), "n_solve_frequencies": n_solve,
            "added_vs_28": n_solve - 28,
            "solve_time_change_pct": 100.0 * (n_solve / 28.0 - 1.0),
            "grid_hz": [round(float(freqs[i]), 3) for i in idx],
            "median_shift": median,
            "max_abs_residual": abs(resid[worst]),
            "worst_case": worst,
            "n_over_target": len(over),
            "over": {n: resid[n] for n in over},
            "per_case_residual": resid,
        }
        print(f"{gname:16s} n={len(idx):2d} (+{n_solve - 28:2d} solve) "
              f"{report[gname]['solve_time_change_pct']:+5.1f}%  median {median:+.4f}  "
              f"max|r| {abs(resid[worst]):.4f} ({worst})  over {len(over)}")
        for n in over:
            print(f"    {n:28s} {resid[n]:+.4f}")
    REPORT_PATH.write_text(json.dumps(report, indent=1, sort_keys=True), encoding="utf-8")
    print(f"wrote {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
