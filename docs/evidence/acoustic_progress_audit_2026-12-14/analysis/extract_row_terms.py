"""Extract per-row acoustic terms from selected runs' search.ndjson (read-only)."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parents[1] / "data"

RUNS = {
    "home_f95f7c": "20261211T144842Z-screen-f95f7c",
    "home_b5551e": "20261211T003653Z-screen-b5551e",
    "home_c0ec91": "20261211T022459Z-screen-c0ec91",
    "home_24eb2d": "20261211T011003Z-screen-24eb2d",
    "home_cb8e6f": "20261210T081511Z-screen-cb8e6f",
    "home_fad467": "20261209T204746Z-screen-fad467",
    "compact_cl1": "20261212T033943Z-screen-e1d1be",
    "compact_cl3": "20261212T060645Z-screen-54599b",
    "fav008_b0be29": "20261203T051114Z-screen-b0be29",
    "fav008_f1d4f4": "20261203T072517Z-screen-f1d4f4",
    "compact500_02b4bf": "20261125T204727Z-screen-02b4bf",
}

TERMS = ["J_v11", "J_acoustic", "fit_A1", "fit_load_min_re_z", "fit_load_status", "fit_size",
         "w1_worst_rms_deg", "w1_h_mean_deg", "w1_v_mean_deg", "w1_h_rms_deg", "w1_v_rms_deg",
         "f11_hz", "lfp20_hz", "lfp50_hz", "di_roughness", "constancy", "cov_profile", "rip",
         "flat", "flat_cv", "load", "diag", "dislope"]


def main():
    rows = []
    for label, run in RUNS.items():
        p = ROOT / "runs" / run / "search.ndjson"
        if not p.exists():
            print("missing", p, file=sys.stderr)
            continue
        with p.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    d = json.loads(line)
                except json.JSONDecodeError:
                    continue
                t = d.get("terms") or {}
                rec = {
                    "label": label, "run": run, "n": d.get("n"), "design_hash": d.get("design_hash"),
                    "ok": d.get("ok"), "cached": d.get("cached"), "objective": d.get("objective"),
                    "objective_version": d.get("objective_version"), "family": d.get("family"),
                    "seconds_total": (d.get("seconds") or {}).get("total") if isinstance(d.get("seconds"), dict) else d.get("seconds"),
                    "n_dof": d.get("n_dof"), "peak_vram_mb": d.get("peak_vram_mb"),
                }
                for k in TERMS:
                    rec[k] = t.get(k)
                bb = d.get("bbox_m")
                if isinstance(bb, (list, tuple)) and len(bb) == 3:
                    rec["dims_mm"] = "x".join(f"{v * 1000:.1f}" for v in bb)
                gen = (d.get("generator") or {})
                rec["brief"] = gen.get("brief")
                rec["typology"] = ((gen.get("spec") or {}).get("rows") or {}).get("type")
                rows.append(rec)
    fields = list(rows[0].keys())
    with (OUT / "run_row_terms.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print("rows", len(rows), "runs", len({r["run"] for r in rows}))


if __name__ == "__main__":
    main()
