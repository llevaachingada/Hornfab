"""Recompute kappa for speaker_v1 after the in-phase re-score (owner 2026-12-11 amendment).

Owner cohort, exactly:
  Home brief (home_two_way_80x50_xo900_w500_steady), 12-inch box, horn EPW 8,
  centred pose (no __pose_ case), W1 measured and both means inside 75-85 / 45-55,
  one row per horn.

It scores each case with the CURRENT speaker score (so run it after the in-phase v2 lands),
reads F from the case's standalone design record (fitness_id home_w1_v1), and reports
IQR(L), IQR(F), kappa = 0.5*IQR(L)/IQR(F), the leave-one-out kappa range, the row list and a
16-hex record hash.  It does not edit the frozen constant; the record is handed to Lane S to
freeze.

    .venv\\Scripts\\python.exe tools/analysis/rev6_kappa.py --out DIR
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from hornlab_search.system import speaker_score as ss
from hornlab_search.metrics import home_measurement as hm
from hornlab_search.search import home_fitness as hf

HOME_BRIEF = "home_two_way_80x50_xo900_w500_steady"
H_WINDOW = (75.0, 85.0)
V_WINDOW = (45.0, 55.0)


def _standalone_status(design_dir: Path) -> dict:
    p = design_dir / "status.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _f_from_response(design_dir: Path) -> tuple[float | None, dict]:
    p = design_dir / "response.npz"
    if not p.exists():
        return None, {}
    with np.load(p, allow_pickle=False) as z:
        resp = SimpleNamespace(
            freqs_hz=z["freqs_hz"], h_angles_deg=z["h_angles_deg"], spl_h_db=z["spl_h_db"],
            v_angles_deg=z["v_angles_deg"], spl_v_db=z["spl_v_db"],
            z_throat=z["z_throat"] if "z_throat" in z.files else None,
        )
    return hf.home_w1_fitness(resp)


def collect() -> list[dict]:
    rows = []
    for case_dir in ss.find_cases("system_runs"):
        case = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
        if case.get("status") != "solved" or case.get("box") != "12in":
            continue
        if float(case.get("horn_epw", 0.0) or 0.0) != 8.0:
            continue
        if "__pose_" in case_dir.name:
            continue
        try:
            design_dir, source = ss.resolve_horn_response(case)
        except Exception:
            continue
        design_dir = Path(design_dir)
        dj = design_dir / "design.json"
        brief = None
        if dj.exists():
            brief = ((json.loads(dj.read_text(encoding="utf-8")).get("generator") or {}).get("brief"))
        if brief != HOME_BRIEF:
            continue
        st = _standalone_status(design_dir)
        t = st.get("terms") or {}
        f, ft = _f_from_response(design_dir)
        if f is None:
            continue
        m = ft.get("w1_status"), ft.get("w1_h_mean_deg"), ft.get("w1_v_mean_deg")
        if m[0] != "valid" or m[1] is None or m[2] is None:
            continue
        h, v = m[1], m[2]
        if not (H_WINDOW[0] <= h <= H_WINDOW[1]) or not (V_WINDOW[0] <= v <= V_WINDOW[1]):
            continue
        try:
            score = ss.score_case(case_dir)
        except Exception as exc:
            rows.append({"case": case_dir.name, "status": "score_failed", "reason": repr(exc)[:200]})
            continue
        rows.append({
            "case": case_dir.name, "design_hash": case.get("design_hash"),
            "standalone": str(design_dir), "standalone_fidelity": st.get("mode") or source,
            "h_mean": h, "v_mean": v, "h_rms": ft.get("w1_h_rms_deg"),
            "v_rms": ft.get("w1_v_rms_deg"), "f": f, "l_spk": score.l_spk,
            "score_id": score.terms.get("score_id"),
            "xo_hz": score.choice.xo_hz, "type": score.choice.crossover_type,
            "delay_ms": score.choice.relative_delay_ms,
        })
    # One row per horn: keep the first solved centred case; report duplicates.
    uniq, dups = {}, []
    for r in rows:
        if r.get("status") == "score_failed":
            continue
        k = r["design_hash"]
        if k in uniq:
            dups.append(r["case"])
        else:
            uniq[k] = r
    return list(uniq.values()) + ([{"duplicates_ignored": dups}] if dups else [])


def q(a) -> float:
    return float(np.percentile(a, 75) - np.percentile(a, 25))


def kappa_of(rows) -> tuple[float, float, float]:
    l = np.array([r["l_spk"] for r in rows], float)
    f = np.array([r["f"] for r in rows], float)
    return q(l), q(f), 0.5 * q(l) / q(f)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    rows = [r for r in collect() if r.get("design_hash")]
    print(f"cohort {len(rows)} horns")
    if len(rows) < 4:
        print("not enough rows for IQR; no kappa")
        return 2
    iqr_l, iqr_f, kappa = kappa_of(rows)
    loo = []
    for i in range(len(rows)):
        rest = rows[:i] + rows[i + 1:]
        loo.append(kappa_of(rest)[2])
    record = {
        "formula": "kappa = 0.5 * IQR(L_spk) / IQR(F)",
        "score_id": ss.SPEAKER_SCORE_ID,
        "cohort": "Home brief / 12in / horn EPW 8 / centred / W1 valid and inside 75-85 & 45-55 / one per horn",
        "cases": [r["case"] for r in rows],
        "design_hashes": [r["design_hash"] for r in rows],
        "fidelities": sorted({str(r.get("standalone_fidelity")) for r in rows}),
        "n_cases": len(rows),
        "iqr_l_spk": iqr_l, "iqr_f": iqr_f, "kappa": kappa,
        "kappa_loo_min": float(min(loo)), "kappa_loo_max": float(max(loo)),
    }
    record["kappa_sha16"] = hashlib.sha256(
        json.dumps(record, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:16]
    for r in rows:
        print(f"{r['case']:28s} {r['design_hash']} L={r['l_spk']:.4f} F={r['f']:.4f} "
              f"fid={r.get('standalone_fidelity')}")
    print(f"IQR(L) {iqr_l:.6f}  IQR(F) {iqr_f:.6f}  kappa {kappa:.6f}  "
          f"LOO {min(loo):.6f}..{max(loo):.6f}  sha {record['kappa_sha16']}")
    if a.out:
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / "kappa_recommit.json").write_text(json.dumps({"record": record, "rows": rows},
                                                              indent=1) + "\n", encoding="utf-8")
        print(f"wrote {a.out / 'kappa_recommit.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

