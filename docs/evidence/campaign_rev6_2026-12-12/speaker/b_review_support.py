"""B's S-ready questions 1-3 (phase residual at fc, cycle choice, pre-EQ dip) on the owner's cases.

CPU only, reads the v2 case JSONs.  Prints one row per case so B can check the alignment target
without re-deriving the rule.
"""
from __future__ import annotations

import glob
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = ["FAV-001__12in", "LEAD-420__12in", "7b8c0a55d1f3__12in", "HOME-B__10in", "FAV-010__12in"]


def main() -> int:
    rows = {}
    for path in glob.glob(str(HERE / "cases_v2" / "*.json")):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        diag = data.get("diagnostics") or {}
        name = str(diag.get("case_name"))
        if name in NAMES:
            rows[name] = data
    print(f"{'case':28s} {'fc':>5s} {'slope':4s} {'tau':>7s} {'tau_fit':>8s} {'n':>2s} "
          f"{'phi_fc':>7s} {'residual':>9s} {'dip_db':>9s} {'ripple':>6s} {'dir':8s} status'")
    for name in NAMES:
        data = rows.get(name)
        if data is None:
            print(f"{name:28s} MISSING")
            continue
        diag = data["diagnostics"]
        rule = (diag.get("delay_rule") or {}).get("selected") or {}
        phi = float(rule.get("phi_at_fc_rad", float("nan")))
        f = float(rule.get("sample_hz", float("nan")))
        tau = float(rule.get("tau_s", float("nan")))
        residual = phi + 2.0 * math.pi * f * tau          # 0 mod 2*pi by construction
        residual_wrapped = math.atan2(math.sin(residual), math.cos(residual))
        dips = diag.get("crossover_dips") or {}
        dip = dips.get("worst_drop_db")
        ripple = dips.get("on_axis_ripple_db")
        print(f"{name:28s} {data['choice']['xo_hz']:5.0f} {data['choice']['crossover_type']:4s} "
              f"{rule.get('tau_ms', float('nan')):7.3f} {rule.get('tau_fit_ms', float('nan')):8.3f} "
              f"{rule.get('cycle_n', -1):2d} {phi:7.3f} {residual_wrapped:+.2e} "
              f"{('n/a' if dip is None else f'{float(dip):9.2f}')} "
              f"{('n/a' if ripple is None else f'{float(ripple):6.2f}')} "
              f"{dips.get('worst_direction', ''):8s} {dips.get('status', '')[:24]}")
    print("\ncrossover_dips keys on one case:")
    any_case = next(iter(rows.values()))["diagnostics"].get("crossover_dips")
    print(json.dumps(any_case, indent=1)[:700])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
