"""Independent check of the owner's in-phase installed delay rule (2026-12-11 amendment).

Rule being checked (owner, amends plan 3.2):
  at each fc, delay the HORN so the unfiltered installed horn and woofer pressures are in
  phase on-axis; keep the pinned LR polarities; choose the cycle nearest the horn-woofer
  group-delay difference fitted over 600-1600 Hz.  No free delay in the fitness.

This tool is a reviewer, not the score: it reads stored installed fields and reports the delay
the rule implies at 800 Hz for the five anchor cases and for synthetic pairs with a known delay.
It never calls a solver and never edits the score module.

    .venv\\Scripts\\python.exe tools/analysis/rev6_delay_rule.py [--out DIR]
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

from hornlab_search.system import speaker_score as ss

FIT_BAND_HZ = (600.0, 1600.0)


def _interp(p: np.ndarray, f: np.ndarray, fc: float) -> complex:
    return complex(np.interp(fc, f, p.real), np.interp(fc, f, p.imag))


def rule_delay_ms(p_horn, p_woofer, freqs, fc: float,
                  fit_band=FIT_BAND_HZ) -> dict:
    """Delay on the horn (ms) from the in-phase rule, with the cycle nearest the GD difference."""
    f = np.asarray(freqs, float)
    ph = np.asarray(p_horn, complex)
    pw = np.asarray(p_woofer, complex)
    band = (f >= fit_band[0]) & (f <= fit_band[1])
    if band.sum() < 4:
        return {"status": "unsupported", "reason": "fewer than 4 bins in the fit band"}
    # Group delay of (horn - woofer): slope of the unwrapped phase difference vs omega.
    dp = np.unwrap(np.angle(ph[band] / pw[band]))
    w = 2.0 * np.pi * f[band]
    slope_s = float(np.polyfit(w, dp, 1)[0])
    tau_gd = slope_s * 1e3                      # ms
    # In-phase delay at fc: tau such that phi_h - omega*tau = phi_w (mod 2 pi).
    ratio = _interp(ph, f, fc) / _interp(pw, f, fc)
    tau_mod = float(np.angle(ratio) / (2.0 * np.pi * fc)) * 1e3   # ms, one cycle
    period = 1e3 / fc
    k = round((tau_gd - tau_mod) / period)
    tau = tau_mod + k * period
    return {"status": "ok", "fc_hz": float(fc), "tau_mod_ms": tau_mod,
            "group_delay_ms": tau_gd, "cycle_k": int(k), "delay_ms": tau,
            "phase_mod_deg": float(math.degrees(np.angle(ratio)))}


def case_fields(case_dir: Path):
    ctx = ss._prepare_case(case_dir)
    inst = ctx["inst"]
    return inst["p_horn"][:, inst["i0"]], inst["p_woofer"][:, inst["i0"]], inst["freqs"]


def synthetic_pair(tau_ms: float, fc: float, *, radius_m: float = 10.0) -> dict:
    """Two equal monopoles, the horn source advanced by a known propagation delay."""
    c = 343.0
    f = np.geomspace(200.0, 2000.0, 73)
    # Far-field axial pressure ~ exp(-j k r)/r; shift the horn distance by c*tau.
    r_h = radius_m
    r_w = radius_m + c * tau_ms * 1e-3
    ph = np.exp(-1j * 2 * np.pi * f / c * r_h) / r_h
    pw = np.exp(-1j * 2 * np.pi * f / c * r_w) / r_w
    return rule_delay_ms(ph, pw, f, fc)


ANCHORS = ("FAV-001__12in", "LEAD-420__12in", "7b8c0a55d1f3__12in", "HOME-B__10in",
           "FAV-010__12in")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    cases = {c.name: c for c in ss.find_cases("system_runs")}
    rows = []
    for name in ANCHORS:
        if name not in cases:
            rows.append({"case": name, "status": "missing"})
            continue
        ph, pw, f = case_fields(cases[name])
        r = rule_delay_ms(ph, pw, f, 800.0)
        rows.append({"case": name, **r})
        print(f"{name}: delay {r.get('delay_ms')} ms (mod {r.get('tau_mod_ms')} ms, "
              f"GD {r.get('group_delay_ms')} ms, k={r.get('cycle_k')})")
    syn = {f"synth_{tau}": synthetic_pair(tau, 800.0) for tau in (0.55, 0.97, 1.80)}
    for k, r in syn.items():
        print(f"{k}: delay {r.get('delay_ms')} ms (mod {r.get('tau_mod_ms')} ms, "
              f"GD {r.get('group_delay_ms')} ms, k={r.get('cycle_k')})")
    payload = {"anchors": rows, "synthetic": syn, "expected_owner_ms":
               {"FAV-001__12in": 0.55, "LEAD-420__12in": 0.55, "7b8c0a55d1f3__12in": 0.55,
                "HOME-B__10in": 0.55, "FAV-010__12in": 0.97}}
    if a.out:
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / "delay_rule_check.json").write_text(json.dumps(payload, indent=1) + "\n",
                                                     encoding="utf-8")
        print(f"wrote {a.out / 'delay_rule_check.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
