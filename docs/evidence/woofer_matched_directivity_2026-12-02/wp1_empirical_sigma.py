"""Empirical-sigma check: pair slope differences vs each case's across-fc slope spread.

The fit residual is an optimistic noise model on smooth BEM curves. A stricter, self-calibrating
one is how much a case's own E_slope moves when the candidate band centre moves over the declared
800/900/1000/1100 grid (same stored samples, different weights). A pair is only 'incremental' if
|dS| exceeds sqrt(sd_a^2 + sd_b^2).
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np


def _cohort(c: dict) -> str:
    return f"{c.get('distance_m')}|{c.get('source_motion')}|{c.get('angle_convention')}"


def table(d: dict, cohort: str, plane: str, set_name: str, driver: str):
    fcs = [f"{float(x):g}" for x in d["fc_list"]]
    out: dict[str, dict[str, dict]] = {}
    for c in d["cases"]:
        if _cohort(c) != cohort:
            continue
        per = {}
        for f in fcs:
            p = (c["planes"].get(plane) or {}).get(f)
            if not p or p.get("accepted") is False:
                continue
            s = (p.get("angles") or {}).get(driver, {}).get(set_name)
            if s and s.get("e_level_uniform_db") is not None:
                per[f] = s
        if per:
            out[c["key"]] = per
    return out, fcs


def main(path: str) -> int:
    d = json.load(open(path))
    print(f"{'cohort':22} {'plane|set':9} {'driver':8} {'n_all4':>6} {'pairs':>6} "
          f"{'sig>=1':>6} {'sig>=2':>6} {'median':>7}")
    for cohort in sorted({_cohort(c) for c in d["cases"]}):
        for plane, sets in (("H", ("H30", "H60")), ("V", ("V15", "V30", "V60"))):
            for set_name in sets:
                for driver in ("10PR320", "12PR300"):
                    tab, fcs = table(d, cohort, plane, set_name, driver)
                    full = {k: v for k, v in tab.items() if len(v) == len(fcs)}
                    sd = {k: float(np.std([v[f]["e_slope_db_per_oct"] for f in fcs], ddof=1))
                          for k, v in full.items()
                          if all(v[f].get("e_slope_db_per_oct") is not None for f in fcs)}
                    keys = [k for k in sd]
                    sigs = []
                    for i in range(len(keys)):
                        for j in range(i + 1, len(keys)):
                            a, b = keys[i], keys[j]
                            sa = full[a]["900"]
                            sb = full[b]["900"]
                            if abs(sa["e_level_uniform_db"] - sb["e_level_uniform_db"]) >= 1.0:
                                continue
                            dslope = abs(sa["e_slope_db_per_oct"] - sb["e_slope_db_per_oct"])
                            if dslope <= 0.5:
                                continue
                            den = math.sqrt(sd[a] ** 2 + sd[b] ** 2)
                            if den <= 0:
                                continue
                            sigs.append(dslope / den)
                    if sigs:
                        print(f"{cohort:22} {plane + '|' + set_name:9} {driver:8} "
                              f"{len(full):6d} {len(sigs):6d} "
                              f"{sum(1 for s in sigs if s >= 1):6d} "
                              f"{sum(1 for s in sigs if s >= 2):6d} {np.median(sigs):7.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
