"""WP1 refusal ledger: how many cases each cohort loses, and why, per plane and fc.

Read-only over the study artifacts. Prints the table quoted in WP1_STUDY.md and writes
``wp1_refusals.json`` next to this script.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).parent
SETS = {"H": "H30", "V": "V15"}


def cohort(case: dict) -> str:
    return f"{case.get('distance_m')}|{case.get('source_motion')}|{case.get('angle_convention')}"


def main() -> int:
    out = {"schema": "wp1-refusals-v1", "studies": {}}
    for name in ("level", "slope"):
        payload = json.loads((HERE / f"wp1_study_{name}.json").read_text(encoding="utf-8"))
        rows = {}
        cohorts = sorted({cohort(c) for c in payload["cases"]})
        for coh in cohorts:
            cases = [c for c in payload["cases"] if cohort(c) == coh]
            per_fc = {}
            for fc in (f"{float(x):g}" for x in payload["fc_list"]):
                rec = {"cases": len(cases), "level_ok": {}, "slope_ok": {},
                       "band_refused": 0, "slope_refused": 0}
                for plane, set_name in SETS.items():
                    ok = 0
                    for c in cases:
                        p = (c["planes"].get(plane) or {}).get(fc)
                        if not p or p.get("accepted") is False:
                            continue
                        s = (p.get("angles") or {}).get("10PR320", {}).get(set_name)
                        if s and s.get("e_level_uniform_db") is not None:
                            ok += 1
                        if s and s.get("e_slope_db_per_oct") is None:
                            rec["slope_refused"] += 1
                    rec["level_ok"][plane] = ok
                    rec["slope_ok"][plane] = sum(
                        1 for c in cases
                        for s in [(((c["planes"].get(plane) or {}).get(fc) or {})
                                   .get("angles") or {}).get("10PR320", {}).get(set_name)]
                        if s and s.get("e_slope_db_per_oct") is not None)
                rec["band_refused"] = sum(
                    1 for c in cases
                    if ((c["planes"].get("H") or {}).get(fc) or {}).get("accepted") is False)
                per_fc[fc] = rec
            rows[coh] = per_fc
        out["studies"][name] = rows

    dest = HERE / "wp1_refusals.json"
    dest.write_text(json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")
    print(f"wrote {dest}")
    for name, rows in out["studies"].items():
        print(f"\n{name} study")
        for coh, per_fc in rows.items():
            for fc, r in per_fc.items():
                print(f"  {coh:22} fc={fc:>4} n={r['cases']:3d} "
                      f"level H/V={r['level_ok']['H']:3d}/{r['level_ok']['V']:3d} "
                      f"slope H/V={r['slope_ok']['H']:3d}/{r['slope_ok']['V']:3d} "
                      f"band_refused={r['band_refused']:3d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
