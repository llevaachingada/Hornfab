"""Summarise a woofer_match_study JSON under the pre-declared protocol rules.

Read-only over the study artifact. Prints the compact table used in WP1_STUDY.md and applies
the protocol's positive / negative / indeterminate decision rule.
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np


def _cohort(case: dict) -> str:
    return f"{case.get('distance_m')}|{case.get('source_motion')}|{case.get('angle_convention')}"


def _metric(payload: dict, cohort: str, plane: str, set_name: str, fc: float, driver: str):
    rows = []
    for c in payload["cases"]:
        if _cohort(c) != cohort:
            continue
        p = (c["planes"].get(plane) or {}).get(f"{fc:g}")
        if not p or p.get("accepted") is False:
            continue
        s = (p.get("angles") or {}).get(driver, {}).get(set_name)
        if not s or s.get("e_level_uniform_db") is None:
            continue
        rows.append((c["key"], s["e_level_uniform_db"], s["e_slope_db_per_oct"]))
    return rows


def main(path: str) -> int:
    d = json.load(open(path))
    fcs = [float(x) for x in d["fc_list"]]
    print(f"half_octaves={d['half_octaves']:.4f} min_freqs={d['min_freqs']} "
          f"cases={d['n_cases']} runtime={d['runtime_s']}s")
    by_cohort: dict[str, int] = {}
    for c in d["cases"]:
        by_cohort[_cohort(c)] = by_cohort.get(_cohort(c), 0) + 1
    print("cases per cohort:", by_cohort)

    print("\ncohort x plane x set x driver: Spearman(E_level, E_slope) at 800/900/1000/1100")
    seen = set()
    for key, val in sorted(d["summary"].items()):
        if val.get("status") != "ok":
            continue
        parts = key.split("|")
        driver, fc, set_name, plane = parts[-1], parts[-2], parts[-3], parts[-4]
        cohort = "|".join(parts[:-4])
        if (cohort, plane, set_name, driver) in seen:
            continue
        seen.add((cohort, plane, set_name, driver))
        rhos = []
        for f in fcs:
            v = d["summary"].get(f"{cohort}|{plane}|{set_name}|{f:g}|{driver}", {})
            rhos.append(v.get("spearman_level_vs_slope"))
        finite = [r for r in rhos if r is not None]
        sign_stable = (len({int(np.sign(r)) for r in finite}) == 1) if finite else False
        print(f"  {cohort:22} {plane}|{set_name:3} {driver:8} n={val['n']:3d} "
              f"rho={['.' if r is None else round(r, 2) for r in rhos]} "
              f"sign_stable={sign_stable}")

    print("\npairs meeting the pre-declared positive criterion "
          "(|dL|<1 dB at 900, |dS|>0.5 dB/oct, slope order stable across 800/900/1000/1100):")
    for cohort in sorted(by_cohort):
        for plane, sets in (("H", ("H30", "H60")), ("V", ("V15", "V30", "V60"))):
            for set_name in sets:
                for driver in ("10PR320", "12PR300"):
                    per_fc = {f: {k: (l, s) for k, l, s in
                                  _metric(d, cohort, plane, set_name, f, driver)}
                              for f in fcs}
                    base = per_fc.get(900.0, {})
                    keys = [k for k, (l, s) in base.items() if s is not None]
                    hits = []
                    for i in range(len(keys)):
                        for j in range(i + 1, len(keys)):
                            a, b = keys[i], keys[j]
                            la, sa = base[a]
                            lb, sb = base[b]
                            if abs(la - lb) >= 1.0 or abs(sa - sb) <= 0.5:
                                continue
                            sign = math.copysign(1.0, sa - sb)
                            stable = True
                            for f in fcs:
                                if a not in per_fc[f] or b not in per_fc[f]:
                                    stable = False
                                    break
                                _, sa2 = per_fc[f][a]
                                _, sb2 = per_fc[f][b]
                                if sa2 is None or sb2 is None or \
                                        math.copysign(1.0, sa2 - sb2) != sign:
                                    stable = False
                                    break
                            if stable:
                                hits.append((a, b, la - lb, sa - sb))
                    if hits:
                        print(f"  {cohort:22} {plane}|{set_name:3} {driver:8}: "
                              f"{len(hits):4d} stable pair(s) of {len(keys)} eligible; e.g. "
                              f"{hits[0][0].split('/')[-1]} vs {hits[0][1].split('/')[-1]} "
                              f"dL={hits[0][2]:.3f} dS={hits[0][3]:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
