"""Frequency-grid experiment (Protocol §3 S.3): how few extra samples fix the thinning outliers.

CPU only.  Every number comes from the STORED 51-point complex fields scored with the current
speaker score; no solve is run.  A grid is a set of indices into the stored frequency axis, so a
"grid" here is exactly "which stored samples the search would solve at".

Method
------
1. Reference: every case scored on all 51 stored samples (the full-solve score).
2. Base: the 28 search frequencies mapped to their nearest stored sample.
3. ``delta_i = L_i(grid) - L_i(reference)``; the *common shift* is ``median(delta)``; the residual
   ``r_i = delta_i - median`` is what a search mis-ranks.  Target: ``max |r_i| <= 0.05`` over all
   EPW8 cases, 10-inch included.
4. Greedy: add the single stored frequency that most reduces ``max|r|`` over the failing cases,
   repeat.  Selection is on the failing cases only; every round ends with a full verification over
   all cases, and the acceptance uses the final grid's own median.

    .venv\\Scripts\\python.exe docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\grid_experiment.py
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
CASES_DIR = HERE / "cases_v2"
OUT = HERE / "grid_experiment.json"
TARGET = 0.05

sys.path.insert(0, str(REPO))

from hornlab_search.system import speaker_score as ss  # noqa: E402


def load_cases() -> list[dict]:
    cases = []
    for path in sorted(CASES_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        diag = data.get("diagnostics") or {}
        if str(diag.get("score_id")) != ss.SPEAKER_SCORE_ID:
            continue
        case_dir = Path(str(diag.get("case_dir", "")))
        if not (case_dir / "fields.npz").is_file():
            continue
        record = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
        epw = float(record.get("horn_epw") or record.get("elements_per_wavelength") or 0.0)
        cases.append({
            "name": str(diag.get("case_name")),
            "case_dir": str(case_dir),
            "box": str(record.get("box")),
            "epw": epw,
            "pose": bool(record.get("pose_offset_mm") not in (None, [0.0, 0.0], [0, 0])),
            "full_l_spk": float(data["l_spk"]),
        })
    return cases


_STORED_FREQS: dict[str, np.ndarray] = {}
_ORIG_LOAD = ss._load_case


def _patched_load(case_dir):
    """``score_case`` with the installed frequency axis restricted to a subset."""
    case, data, third = _ORIG_LOAD(case_dir)
    idx = _ACTIVE_INDEX.get()
    if idx is None:
        return case, data, third
    n = len(data["freqs_hz"])
    idx = np.asarray(idx, int)
    sub = dict(data)
    sub["freqs_hz"] = np.asarray(data["freqs_hz"])[idx]
    for key in ("pressure", "balloon_pressure", "impedance"):
        arr = np.asarray(data[key])
        if arr.shape[0] == n:
            sub[key] = arr[idx]
    return case, sub, third


import contextvars  # noqa: E402

_ACTIVE_INDEX: contextvars.ContextVar = contextvars.ContextVar("active_index", default=None)


def score_case_on(case_dir: Path, freqs: np.ndarray, idx) -> float:
    token = _ACTIVE_INDEX.set(tuple(int(i) for i in idx))
    try:
        return float(ss.score_case(case_dir).l_spk)
    finally:
        _ACTIVE_INDEX.reset(token)


def base_index(freqs: np.ndarray) -> list[int]:
    """The 28 search frequencies mapped to their nearest stored sample.

    Index 0 (251.984 Hz) is added as **edge support**: the score's band starts at 300 Hz and the
    stored grid brackets it at 251.984/317.480, so a subset without a sample below 300 Hz cannot
    be scored at all.  A real solve at 300 Hz does not need this point; it exists so the
    experiment compares like with like, and it is excluded from the solve-time estimate.
    """
    from hornlab_search.system.speaker_solve import installed_frequencies

    want = np.asarray(installed_frequencies(), float)
    return sorted({0} | {int(np.argmin(np.abs(freqs - f))) for f in want})


def evaluate(cases, freqs, idx, cache) -> dict[str, float]:
    out = {}
    for c in cases:
        key = f"{c['name']}|{','.join(str(i) for i in idx)}"
        if key not in cache:
            cache[key] = score_case_on(Path(c["case_dir"]), freqs, idx)
        out[c["name"]] = float(cache[key])
    return out


def residuals(cases, values, full, *, median: float | None = None) -> tuple[dict[str, float], float]:
    deltas = {c["name"]: values[c["name"]] - full[c["name"]] for c in cases}
    if median is None:
        median = float(statistics.median(deltas.values()))
    return {name: d - median for name, d in deltas.items()}, median


def main() -> int:
    ss._load_case = _patched_load
    cases = load_cases()
    selection = [c for c in cases if c["epw"] == 8.0 and not c["pose"]]
    print(f"cases {len(cases)} (EPW8 selection {len(selection)})")
    freqs = None
    for c in cases:
        f = np.load(Path(c["case_dir"]) / "fields.npz")["freqs_hz"]
        if freqs is None:
            freqs = np.asarray(f, float)
        elif not np.allclose(freqs, f):
            raise SystemExit(f"{c['name']} stored grid differs from the first case")
    n_full = len(freqs)

    cache = json.loads(OUT.read_text(encoding="utf-8"))["cache"] if OUT.is_file() else {}
    full = {c["name"]: c["full_l_spk"] for c in cases}

    idx = base_index(freqs)
    values = evaluate(selection, freqs, idx, cache)
    res, median = residuals(selection, values, full)
    failing = sorted([n for n, r in res.items() if abs(r) > TARGET], key=lambda n: -abs(res[n]))
    print(f"base {len(idx)} samples: median shift {median:+.4f}, "
          f"max |residual| {max(abs(v) for v in res.values()):.4f}, failing {len(failing)}")
    for n in failing:
        print(f"   {n:28s} {res[n]:+.4f}")

    candidates = [i for i in range(n_full) if i not in idx]
    rounds = []
    while failing and candidates:
        best = None
        for f in candidates:
            trial = sorted(idx + [f])
            failing_cases = [c for c in selection if c["name"] in failing]
            vals = evaluate(failing_cases, freqs, trial, cache)
            # Rank against the CURRENT grid's common shift so a candidate cannot win by
            # re-centring the median on the failing subset alone.
            r, _ = residuals(failing_cases, vals, full, median=median)
            worst = max(abs(v) for v in r.values())
            if best is None or worst < best[1] - 1e-9:
                best = (f, worst, trial)
        worst_now = max(abs(v) for v in res.values())
        if best is None or best[1] >= worst_now - 1e-6:
            print("no single addition improves the failing set; stopping")
            break
        idx = best[2]
        candidates = [i for i in range(n_full) if i not in idx]
        values = evaluate(selection, freqs, idx, cache)
        res, median = residuals(selection, values, full)
        failing = sorted([n for n, r in res.items() if abs(r) > TARGET], key=lambda n: -abs(res[n]))
        rounds.append({"added_hz": float(freqs[best[0]]), "n": len(idx),
                       "max_abs_residual": max(abs(v) for v in res.values())})
        print(f"add {freqs[best[0]]:.3f} Hz -> {len(idx)} samples, median {median:+.4f}, "
              f"max |residual| {max(abs(v) for v in res.values()):.4f}, failing {len(failing)}")

    # Final verification on ALL cases (EPW8 selection, 10-inch, pose variants and EPW6 for report).
    all_values = evaluate(cases, freqs, idx, cache)
    all_res, all_median = residuals(cases, all_values, full)
    groups = {}
    for c in cases:
        key = f"EPW{int(c['epw'])}" + (" pose" if c["pose"] else "") + f" {c['box']}"
        groups.setdefault(key, []).append(c["name"])

    print(f"\nfinal grid: {len(idx)} samples  ({[(round(float(freqs[i]), 3)) for i in idx]})")
    print(f"final median shift over all {len(cases)} cases: {all_median:+.4f}")
    for key, names in sorted(groups.items()):
        worst = max(names, key=lambda n: abs(all_res[n]))
        print(f"  {key:16s} n={len(names):2d}  max |residual| {abs(all_res[worst]):.4f}  ({worst})")

    grid_hz = [round(float(freqs[i]), 3) for i in idx]
    grid_id = "g" + str(len(idx)) + "_" + __import__("hashlib").sha256(
        json.dumps(grid_hz, separators=(",", ":")).encode()).hexdigest()[:8]
    print(f"grid id: {grid_id}")
    print(f"estimated solve-time change: {len(idx) - 1}/{len(base_index(freqs)) - 1} = "
          f"{100.0 * ((len(idx) - 1) / max(len(base_index(freqs)) - 1, 1) - 1.0):+.1f} % frequencies "
          f"(BEM cost is superlinear in dof, roughly linear in frequency count)")

    OUT.write_text(json.dumps({
        "base_index": base_index(freqs),
        "final_index": idx,
        "grid_hz": grid_hz,
        "grid_id": grid_id,
        "rounds": rounds,
        "median_shift_all_cases": all_median,
        "residual_all_cases": all_res,
        "target": TARGET,
        "cache": cache,
    }, indent=1, sort_keys=True), encoding="utf-8")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
