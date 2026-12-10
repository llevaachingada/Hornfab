"""CPU-only proof that the registered home brief loads and scores (report-only, no solve).

Run from the worktree root with the main checkout's venv (see FINAL_BRIEF_AND_RULES.md for
the exact command). Reads stored response.npz from the main checkout READ-ONLY; writes
nothing. The two report-only diagnostics that 03_rescore.py stubs for speed are stubbed here
too (EV.directivity_extras, scalar_v*._diag_term); both have weight 0 in every v11 brief used.

Output sections
  1. the brief resolves through the production loader and its identity fields;
  2. five stored designs score, with the plane descriptors this goal is about;
  3. five designs under the parent brief, to show the identity change is real;
  4. the below-knee V numbers (V at 900/1600, secant, floor) that the rule uses;
  5. synthetic beams: constant vs random vs edge-to-edge, per plane, on the brief that
     produced the owner's README table and on the registered brief;
  6. band_lo sensitivity (900 vs 350) on the same five designs.
"""
import logging
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
RUNS = Path(os.environ.get("HORNLAB_RUNS_ROOT", r"C:\Users\hunte\Hrns\hornlab-search\runs"))
sys.path.insert(0, str(ROOT))

logging.disable(logging.CRITICAL)

from hornlab_search.config import envelope_policy  # noqa: E402
from hornlab_search.objective import replay as R, scalar_v4, scalar_v7, scalar_v9, scalar_v10  # noqa: E402
from hornlab_search.objective.scalar_v11 import objective_v11  # noqa: E402
from hornlab_search.search import evaluate as EV  # noqa: E402
from hornlab_search.solve.cache import load_response  # noqa: E402
from hornlab_search.targets.spec import Target  # noqa: E402

EV.directivity_extras = lambda *a, **k: {}
for _m in (scalar_v4, scalar_v7, scalar_v9, scalar_v10):
    if hasattr(_m, "_diag_term"):
        _m._diag_term = lambda *a, **k: 0.0

BRIEF = ROOT / "examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml"
PARENT = ROOT / "examples/briefs/home_xo900_2026-11-20/room_landscape_80x50_900_hf1440_v11cd_open115_pm5const_size5_2026-11-25.yaml"
TABLE_BRIEF = ROOT / "docs/evidence/explorer_alignment_2026-12-08/proposed_home700_pm5.yaml"
DESIGNS = (
    ("48a606bb82e8", "20261203T041103Z-screen-c874b4"),
    ("9df2eed7d038", "20261203T043221Z-screen-7d4f19"),
    ("c428ea5e7e6a", "20261203T023110Z-screen-a1df06"),
    ("521ba24f0c73", "20261203T051114Z-screen-b0be29"),
    ("6552f5c8c536", "20261125T204727Z-screen-02b4bf"),
)
TERMS = ("cov_profile", "constancy", "rip", "load", "flat", "flat_cv",
         "cd_lw", "cd_di_std", "cd_nacc", "offaxis_smooth", "cd_status_code")


def lw(f):
    x = np.log2(f)
    w = np.zeros(len(f))
    if len(f) > 1:
        d = np.diff(x)
        w[:-1] += d / 2
        w[1:] += d / 2
    return w


def plane(f, bw, lo, hi):
    use = (f >= lo) & (f <= hi) & np.isfinite(bw)
    if use.sum() < 2:
        return float("nan"), float("nan")
    w = lw(f[use])
    w = w / w.sum()
    level = float(bw[use] @ w)
    return level, float(np.sqrt(((bw[use] - level) ** 2) @ w))


def interp(f, y, at):
    f, y = np.asarray(f, float), np.asarray(y, float)
    g = np.isfinite(f) & np.isfinite(y)
    f, y = f[g], y[g]
    if f.size < 2:
        return float("nan")
    x = np.log(f)
    return float(np.interp(np.log(at), x, y))


def score(brief, h, run):
    r = load_response(RUNS / run / "designs" / h / "response.npz")
    m = EV.metrics_from_response(r, brief.target)
    j, t = objective_v11(m, r, True, brief.target, brief.weights, brief.objective_params)
    return r, m, float(j), t


def variant(brief, **target_changes):
    raw = dict(brief.raw)
    raw["target"] = {**raw["target"], **target_changes}
    return R.Brief(name=brief.name, target=Target.from_dict(raw["target"]), weights=brief.weights,
                   objective_version=brief.objective_version, objective_block=brief.objective_block,
                   objective_params=brief.objective_params, raw=raw, source_path=brief.source_path)


def main():
    final = R.load_brief_context(BRIEF)
    parent = R.load_brief_context(PARENT)
    table = R.load_brief_context(TABLE_BRIEF)
    t = final.target
    pol = envelope_policy(final.raw)
    print("1. brief loads")
    print(f"   name {final.name}  objective v{final.objective_version}")
    print(f"   target band {t.band_lo_hz:.0f}-{t.band_hi_hz:.0f} Hz  f0 {t.f0_hz:.0f}  f0_v {t.f0_v_hz:.0f}"
          f"  H {t.coverage_profile_h[0][2]:.0f}-{t.coverage_profile_h[0][3]:.0f}"
          f" @{t.coverage_profile_h[0][0]:.0f}-{t.coverage_profile_h[-1][0]:.0f} Hz"
          f"  V {t.coverage_profile_v[0][2]:.0f}-{t.coverage_profile_v[0][3]:.0f}"
          f" @{t.coverage_profile_v[0][0]:.0f}-{t.coverage_profile_v[-1][0]:.0f} Hz")
    o = final.objective_block
    cst = o["constancy"]
    print(f"   objective cov_v {o['cov_v_weight']}  cov_below_f0 {o['cov_below_f0']}"
          f"  cov_narrow_ratio {o['cov_narrow_ratio']}"
          f"  constancy {cst['mode']} w{cst['weight']} tol{cst['tolerance']}"
          f" ratio {cst['weight'] / cst['tolerance']:.0f}/plane")
    print(f"   CD band {o['cd']['band_hz'][0]:.0f}-{o['cd']['band_hz'][1]:.0f} Hz"
          f"  envelope {pol.mode} product {pol.product_limits_mm} candidate {pol.candidate_limits_mm}")
    print(f"   brief_hash {final.brief_hash()[:16]}")

    print("2. five stored designs under the registered brief (10 m screen tier)")
    print("   hash          run     H lvl+-wob         V lvl+-wob         V900 V1600 secant  minV<c  J    cst   cov")
    rows = {}
    for h, run in DESIGNS:
        r, m, j, tt = score(final, h, run)
        f = np.asarray(m.freqs_hz, float)
        bh = np.asarray(m.bw_h_deg, float)
        bv = np.asarray(m.bw_v_deg, float)
        hl, hw = plane(f, bh, 900.0, 8000.0)
        vl, vw = plane(f, bv, 1600.0, 8000.0)
        v900, v1600 = interp(f, bv, 900.0), interp(f, bv, 1600.0)
        sec = (v1600 - v900) / np.log2(1600.0 / 900.0)
        pre = (f >= 900.0) & (f < 1600.0)
        rows[h] = (r, m, j, tt, f, bv, v900, v1600, sec)
        print(f"   {h}  {str(run)[-6:]}  H {hl:5.1f}+-{hw:4.1f}   V {vl:5.1f}+-{vw:4.1f}"
              f"   {v900:5.1f} {v1600:5.1f} {sec:6.1f}  {np.nanmin(bv[pre]):5.1f}"
              f" {j:6.3f} {tt['constancy']:5.3f} {tt['cov_profile']:5.3f}")

    print("3. the same five under the parent brief (different score identity; not comparable)")
    for h, run in DESIGNS:
        _, _, jp, tp = score(parent, h, run)
        print(f"   {h}  J_parent {jp:6.3f}  cst {tp['constancy']:5.3f}  cov {tp['cov_profile']:5.3f}")

    print("4. below-knee V numbers (log-f interpolation to 900/1600; stored bins 828/1763)")
    for h, run in DESIGNS:
        _, _, _, _, f, bv, v900, v1600, sec = rows[h]
        pre = (f >= 900.0) & (f < 1600.0)
        below = bv[pre][np.isfinite(bv[pre])] < 45.0
        print(f"   {h}  V900 {v900:5.1f}  V1600 {v1600:5.1f}  secant {sec:6.1f} deg/oct"
              f"  samples<900-1600 {int(pre.sum())}  below45 {int(np.sum(below))}")
    print("   woofer 12in installed (11 cases): V900 122 (117-135), V1600 74 (70-80)"
          " [09_woofer_rerun.txt]; per-case secant median -56.7, range -52.3..-66.4 [woofer_secant.txt]")

    print("5. synthetic beams, per-plane constancy J (coverage separately)")
    f = np.geomspace(700.0, 8000.0, 36)
    rng = np.random.default_rng(0)
    cases = {
        "V constant 50": (80 + 0 * f, 50 + 0 * f),
        "V constant 46": (80 + 0 * f, 46 + 0 * f),
        "V random 45-55": (80 + 0 * f, rng.uniform(45, 55, len(f))),
        "V jumps 45/55": (80 + 0 * f, np.where(np.arange(len(f)) % 2, 45.0, 55.0)),
        "H random 75-85": (rng.uniform(75, 85, len(f)), 50 + 0 * f),
        "H jumps 75/85": (np.where(np.arange(len(f)) % 2, 75.0, 85.0), 50 + 0 * f),
    }
    for nm, br in (("table brief (proposed_home700_pm5)", table),
                   ("parent pm5const_size5", parent),
                   ("registered final", final)):
        band = (f >= br.target.band_lo_hz) & (f <= br.target.band_hi_hz)
        p = br.objective_params.v10.v9
        print(f"   [{nm}]  band {br.target.band_lo_hz:.0f}-{br.target.band_hi_hz:.0f}"
              f"  ratio {p.constancy['weight'] / p.constancy['tolerance']:.0f}"
              f"  cov_v {p.cov_v_weight}")
        for name, (h, v) in cases.items():
            mm = SimpleNamespace(freqs_hz=f, bw_h_deg=h, bw_v_deg=v)
            cj = p.constancy["weight"] * scalar_v9._constancy_term(mm, br.target, f, band, p) / p.constancy["tolerance"]
            cv = scalar_v9._cov_profile_term(mm, br.target, f, band, p) / p.tolerances["cov_profile"]
            print(f"     {name:16s} constancy {cj:6.3f}  coverage {cv:6.3f}")
    print("   analytic at ratio 32, cov_v 1: 2.89 deg rms plane = 2.67 J; 5 deg rms = 8.00 J")

    print("6. band_lo sensitivity on the five stored designs (identity differs; J shown for audit only)")
    alt = variant(final, band_lo_hz=350.0)
    for h, run in DESIGNS:
        _, _, j350, _ = score(alt, h, run)
        print(f"   {h}  J(900) {rows[h][2]:6.3f}  J(350) {j350:6.3f}  delta {j350 - rows[h][2]:+.3f}")
    alt2 = variant(final, f0_v_hz=900.0)
    print("   f0_v 1600 -> 900 (same anchor): "
          + ", ".join(f"{h} {score(alt2, h, run)[2] - rows[h][2]:+.6f}" for h, run in DESIGNS))
    print("   do not rank: each variant is a different brief_hash")


if __name__ == "__main__":
    main()
