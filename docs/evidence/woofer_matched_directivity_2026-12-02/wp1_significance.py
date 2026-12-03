"""Significance check for the E_slope reversal pairs (WP1, pre-declared protocol).

A reversal is only incremental evidence if the slope difference exceeds the fit uncertainty.
The study reports an RMS fit residual (dB) and a point count per case; a conservative slope
standard error is `residual_db / span_log2` (upper bound: it ignores the sqrt(n) gain).
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np


def _cohort(c: dict) -> str:
    return f"{c.get('distance_m')}|{c.get('source_motion')}|{c.get('angle_convention')}"


def rows_for(d: dict, cohort: str, plane: str, set_name: str, fc: float, driver: str):
    out = {}
    for c in d["cases"]:
        if _cohort(c) != cohort:
            continue
        p = (c["planes"].get(plane) or {}).get(f"{fc:g}")
        if not p or p.get("accepted") is False:
            continue
        s = (p.get("angles") or {}).get(driver, {}).get(set_name)
        if not s or s.get("e_level_uniform_db") is None:
            continue
        out[c["key"]] = s
    return out


def main(path: str) -> int:
    d = json.load(open(path))
    fcs = [float(x) for x in d["fc_list"]]
    print(f"{'cohort':22} {'plane|set':9} {'driver':8} {'pairs':>6} {'sig>=2':>6} "
          f"{'sig>=3':>6} {'median_sig':>10}")
    for cohort in sorted({_cohort(c) for c in d["cases"]}):
        for plane, sets in (("H", ("H30", "H60")), ("V", ("V15", "V30", "V60"))):
            for set_name in sets:
                for driver in ("10PR320", "12PR300"):
                    per_fc = {f: rows_for(d, cohort, plane, set_name, f, driver) for f in fcs}
                    base = per_fc.get(900.0, {})
                    keys = [k for k, s in base.items() if s.get("e_slope_db_per_oct") is not None]
                    sigs, hits = [], 0
                    for i in range(len(keys)):
                        for j in range(i + 1, len(keys)):
                            a, b = keys[i], keys[j]
                            sa, sb = base[a], base[b]
                            if abs(sa["e_level_uniform_db"] - sb["e_level_uniform_db"]) >= 1.0:
                                continue
                            dslope = abs(sa["e_slope_db_per_oct"] - sb["e_slope_db_per_oct"])
                            if dslope <= 0.5:
                                continue
                            sign = math.copysign(1.0, sa["e_slope_db_per_oct"]
                                                 - sb["e_slope_db_per_oct"])
                            stable = True
                            for f in fcs:
                                if a not in per_fc[f] or b not in per_fc[f]:
                                    stable = False
                                    break
                                x, y = per_fc[f][a], per_fc[f][b]
                                if x.get("e_slope_db_per_oct") is None or \
                                        y.get("e_slope_db_per_oct") is None or \
                                        math.copysign(1.0, x["e_slope_db_per_oct"]
                                                      - y["e_slope_db_per_oct"]) != sign:
                                    stable = False
                                    break
                            if not stable:
                                continue
                            span_log2 = 2.0 * d["half_octaves"]
                            se_a = (sa.get("slope_residual_db") or 0.0) / span_log2
                            se_b = (sb.get("slope_residual_db") or 0.0) / span_log2
                            den = math.sqrt(se_a * se_a + se_b * se_b)
                            if den <= 0.0:
                                continue
                            sigs.append(dslope / den)
                    if sigs:
                        print(f"{cohort:22} {plane + '|' + set_name:9} {driver:8} "
                              f"{len(sigs):6d} {sum(1 for s in sigs if s >= 2):6d} "
                              f"{sum(1 for s in sigs if s >= 3):6d} {np.median(sigs):10.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
