"""Compare saved single-evaluation calibration arms (mesh policies x designs) against a reference arm.

Reads ``<root>/arms.json`` (written by the calibration config generator: arm config stem ->
base/rear/epw) and every ``<root>/runs/*/search.ndjson`` row. Arm identity is the run's config
``name`` (``calib_<design>__<arm>``); a throat-only arm is identified by the achieved
``mesh_meta.json`` throat size (the wrapper ``tools.analysis.throat_res_arm`` leaves the config
untouched), labelled ``<arm>__ts<scale>``.

Criteria are the ones frozen BEFORE the 2026-11-23 variable-mesh adoption comparison
(docs/evidence/variable_mesh_2026-11-23/ADOPTION_DECISION.md): on-axis <= 0.20 dB, DI <= 0.15 dB,
beamwidth <= 1.0 deg, normalised real throat impedance <= 0.03. J / term deltas are reported, not
gated (J is a composite; its sensitivity is what the campaign cares about).

    .venv\\Scripts\\python.exe -B -m tools.analysis.dt_calibration_compare runs/dt_A4_calib_2026-11-30 --ref r15_e12
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "analysis"))

CRIT = {"on_axis_max_abs_db": 0.20, "di_max_abs_db": 0.15, "bw_h_max_abs_deg": 1.0,
        "bw_v_max_abs_deg": 1.0, "z_real_max_abs": 0.03}


def _load(run: Path) -> dict | None:
    from hornlab_search.search.evaluate import metrics_from_json
    from hornlab_search.solve.cache import load_response
    rows = [json.loads(l) for l in (run / "search.ndjson").read_text().splitlines() if l.strip()]
    if not rows:
        return None
    row = rows[-1]
    name = json.loads((run / "run.json").read_text()).get("config_name") if (run / "run.json").exists() else None
    import yaml
    name = name or yaml.safe_load((run / "config.yaml").read_text())["name"]
    d = run / "designs" / row["design_hash"]
    out = {"run": run.name, "name": name, "row": row, "design_hash": row["design_hash"],
           "status": row.get("status") or ("ok" if row.get("objective") is not None else row.get("error"))}
    if row.get("objective") is None or not (d / "response.npz").exists():
        return out
    meta = json.loads((d / "mesh_meta.json").read_text())
    res = meta["result"]["res_mm"]
    out.update(response=load_response(d / "response.npz"),
               metrics=metrics_from_json(json.loads((d / "metrics.json").read_text())),
               res_mm=res, n_triangles=meta["result"]["n_triangles"],
               n_nodes=meta.get("summary", {}).get("n_nodes_used"))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--ref", default="r15_e12")
    a = ap.parse_args(argv)
    import mesh_acoustic_ab as mab

    arms = json.loads((a.root / "arms.json").read_text())
    loaded = [x for x in (_load(r) for r in sorted((a.root / "runs").iterdir()) if (r / "search.ndjson").exists()) if x]
    by_design: dict[str, dict] = {}
    for x in loaded:
        stem = x["name"].removeprefix("calib_")
        design, _, arm = stem.partition("__")
        base = arms.get(stem, {})
        if "res_mm" in x and base:
            from hornlab_search.mesh.sizing import res_mm_for
            nominal = res_mm_for(base["epw"], 8000.0)["throat"]
            scale = x["res_mm"]["throat"] / nominal
            if abs(scale - 1.0) > 1e-6:
                arm = f"{arm}__ts{scale:.2g}"
        x["arm"] = arm
        by_design.setdefault(design, {})[arm] = x
    out_rows = []
    for design, arms_d in sorted(by_design.items()):
        ref = arms_d.get(a.ref)
        for arm, x in sorted(arms_d.items()):
            row = {"design": design, "arm": arm, "design_hash": x["design_hash"], "status": x["status"],
                   "J": x["row"].get("objective"), "n_triangles": x.get("n_triangles"), "n_nodes": x.get("n_nodes"),
                   "res_throat_mm": (x.get("res_mm") or {}).get("throat"),
                   "solve_s": (x["row"].get("seconds") or {}).get("solve") if isinstance(x["row"].get("seconds"), dict) else None}
            for k, v in (x["row"].get("terms") or {}).items():
                row[f"t_{k}"] = v
            if ref is not None and "response" in x and "response" in ref and arm != a.ref:
                cmp = mab.compare_arm({"arm": arm, "response": x["response"], "metrics": x["metrics"],
                                       "rear_res_factor": None, "epw_multiplier": None, "n_triangles": None,
                                       "n_vertices": None, "dof_estimate": None, "n_dof_solved": None,
                                       "mesh_seconds": None, "solve_seconds": None},
                                      {"arm": a.ref, "response": ref["response"], "metrics": ref["metrics"]})
                for k in ("on_axis_max_abs_db", "polar_h_max_abs_db", "polar_v_max_abs_db", "di_max_abs_db",
                          "bw_h_max_abs_deg", "bw_v_max_abs_deg", "z_real_max_abs", "p_balloon_complex_rel_p95"):
                    row[k] = cmp.get(k)
                row["dJ_vs_ref"] = (x["row"]["objective"] - ref["row"]["objective"]) if ref["row"].get("objective") is not None else None
                row["dJ_rel_pct"] = 100.0 * row["dJ_vs_ref"] / ref["row"]["objective"] if row["dJ_vs_ref"] is not None else None
                fails = [k for k, lim in CRIT.items() if row.get(k) is not None and row[k] > lim]
                row["criteria"] = "PASS" if not fails else "FAIL:" + ",".join(fails)
            out_rows.append(row)
    cols = sorted({k for r in out_rows for k in r}, key=lambda k: (k.startswith("t_"), k))
    first = ["design", "arm", "status", "J", "dJ_vs_ref", "dJ_rel_pct", "criteria", "n_nodes", "res_throat_mm",
             "on_axis_max_abs_db", "di_max_abs_db", "bw_h_max_abs_deg", "bw_v_max_abs_deg", "z_real_max_abs",
             "p_balloon_complex_rel_p95"]
    cols = first + [c for c in cols if c not in first]
    with (a.root / "CALIBRATION.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out_rows)
    for r in out_rows:
        def f(v, p=3):
            return "-" if v is None else (f"{v:.{p}f}" if isinstance(v, float) else str(v))
        print(f"{r['design']:16s} {r['arm']:18s} J={f(r['J'])} dJ={f(r.get('dJ_vs_ref'))} ({f(r.get('dJ_rel_pct'),2)}%) "
              f"nodes={f(r.get('n_nodes'))} ax={f(r.get('on_axis_max_abs_db'))} di={f(r.get('di_max_abs_db'))} "
              f"bwH={f(r.get('bw_h_max_abs_deg'),2)} bwV={f(r.get('bw_v_max_abs_deg'),2)} z={f(r.get('z_real_max_abs'),4)} "
              f"pB={f(r.get('p_balloon_complex_rel_p95'))} {r.get('criteria','')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
