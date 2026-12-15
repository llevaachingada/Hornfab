"""R3.1: score the four out-of-cohort installed cases with the existing reconcile / guarded rules.

Why a wrapper instead of an edit: `docs/evidence/reference_speaker_2026-12-14/scripts/` is the
acoustics lane's file set.  This script imports `modes.py`, `reconcile.py` and `guarded.py` **as
modules** from that directory (read only), rebinds each module's own `CASES` global to the
out-of-cohort directory and calls their own `job()` function unchanged.  No rule, band, tolerance,
delay step, gain or crossover list is re-implemented or altered here.

The four cases are `system_runs/home_next_2026-12-09_epw8/cases/{HOME-A,HOME-B}__{10in,12in}`.  Their
`freqs_hz` vector is element-wise equal to the 51-point control grid of
`campaign_home_2026-12-11_epw8/cases/7432736f593c__12in`, checked below before any scoring, so the
33 + 4 comparison is numerically matched (same grid id, same direction set).

Output: data/cohort4_reconcile.csv, data/cohort4_guarded.csv, data/cohort4_summary.txt.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
SCRIPTS = ROOT / "docs/evidence/reference_speaker_2026-12-14/scripts"
CASES = ROOT / "system_runs/home_next_2026-12-09_epw8/cases"
CONTROL = ROOT / "system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in"
OUT = Path(__file__).resolve().parents[1] / "data"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def grid_check() -> str:
    control = np.asarray(np.load(CONTROL / "fields.npz")["freqs_hz"], float)
    lines = [f"control grid: n={control.size} first={control[0]:.6f} last={control[-1]:.6f}"]
    ok = True
    for case in sorted(p.parent.name for p in CASES.glob("*/fields.npz")):
        f = np.asarray(np.load(CASES / case / "fields.npz")["freqs_hz"], float)
        same = f.shape == control.shape and np.array_equal(f, control)
        ok &= bool(same)
        lines.append(f"{case:16s} n={f.size:3d} identical_to_control={same}")
    lines.append(f"all_four_matched={ok}")
    return "\n".join(lines)


def main() -> int:
    cases = sorted(p.parent.name for p in CASES.glob("*/fields.npz")
                   if "pose" not in str(p) and "bc883f" not in str(p))
    print(grid_check())
    print(f"cases scored: {len(cases)} -> {cases}")

    reconcile = load("reconcile")
    guarded = load("guarded")
    reconcile.CASES = CASES
    guarded.CASES = CASES

    rec = pd.DataFrame([row for name in cases for row in reconcile.job(name)])
    grd = pd.DataFrame([row for name in cases for row in guarded.job(name)])

    OUT.mkdir(parents=True, exist_ok=True)
    rec.to_csv(OUT / "cohort4_reconcile.csv", index=False)
    grd.to_csv(OUT / "cohort4_guarded.csv", index=False)

    lines = [grid_check(), "", "== reconcile: four rules, four cases =="]
    t = rec.groupby(["fc", "rule"]).agg(
        feasible=("l_spk", "count"), L=("l_spk", "median"), drop20=("drop20", "median"),
        seated=("seated", "median"), refl=("refl", "median"), ripple=("ripple", "median"))
    lines.append(t.round(2).to_string())
    lines.append("")
    lines.append("== reconcile: per case, frozen_L and window choices ==")
    lines.append(rec[rec.rule.isin(["frozen_L", "window"])]
                 .pivot_table(index=["case", "fc"], columns="rule", values=["l_spk", "delay"])
                 .round(3).to_string())
    lines.append("")
    lines.append("== reconcile: chosen slope ==")
    lines.append(rec[rec.rule.isin(["frozen_L", "window"])]
                 .pivot_table(index=["case", "fc"], columns="rule", values="slope", aggfunc="first")
                 .to_string())
    lines.append("")
    lines.append("== guarded rule ==")
    lines.append(grd.groupby(["fc", "rule"]).agg(
        PASS=("passed", "sum"), L=("l_spk", "median"), drop=("drop", "median"),
        refl=("refl", "median")).round(2).to_string())
    lines.append("")
    lines.append("== guarded: every case at 900 Hz ==")
    lines.append(grd[grd.fc == 900.0].sort_values(["rule", "passed", "l_spk"], ascending=[True, False, True])
                 .round(3).to_string(index=False))
    text = "\n".join(lines)
    (OUT / "cohort4_summary.txt").write_text(text + "\n", encoding="utf-8")
    print(text)
    print(f"\nwrote {OUT/'cohort4_reconcile.csv'} {rec.shape} and {OUT/'cohort4_guarded.csv'} {grd.shape}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
