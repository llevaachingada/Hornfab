r"""Directional-sculpt geometry -> acoustics evidence ledger (CPU; deterministic rebuild from saved artifacts).

One JSON row per (bank, variant), including refused builds and failed solves, joined across the lane's naming
convention:
  runs/<bank>/<id>/case.json                      geometry, terms, variant_sha256, neck descriptors, mesh sha
  runs/<bank>_screen/<id>/result.json + gate.json  screen J, v11 terms, gate 1      (legacy photo: explicit map)
  runs/<bank>_ladder/<id>__<rung>/case.json        ladder rung identity
  runs/<bank>_ladder_hf_sweep/<id>__<rung>/...     sweep gate 2 values (+ _probe neck node)
Plus the E6 control row (P1 baseline). Banks are discovered from runs/directional_sculpt_throat_bank_*/manifest.json
and the legacy photo bank. Re-running rebuilds the same file byte-for-byte from the same artifacts (append-only
semantics are carried by the artifacts themselves, which are never overwritten).

Each row carries `x`: the search coordinates of tools/geometry/directional_wave_next.COORDS, with absent terms
encoded at their neutral value (no H waist -> radius 11.7 mm = E6's own H minimum, waist z 32, curvature 0.008;
no V channel -> lift 0; no diagonal/extension -> 0), plus `x_unit` scaled to [0, 1] by the COORDS bounds. That is
the BO feature vector (tools/geometry/directional_bo_advisor.py).

    .venv\Scripts\python.exe -B -m tools.analysis.directional_ledger build
    .venv\Scripts\python.exe -B -m tools.analysis.directional_ledger plots
Output: docs/evidence/directional_sculpt_ledger/{ledger.jsonl, ledger.csv, summary.md, sensitivity.png}
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/evidence/directional_sculpt_ledger"
E6_DIR = ROOT / "runs/directional_sculpt_v3_2026-11-28_r2/E6_replay"
E6_SCREEN = ROOT / "runs/directional_sculpt_relief_screen_2026-11-28/E6_replay"
LEGACY = {"bank": ROOT / "runs/directional_sculpt_photo_throat_2026-11-28",
          "screen": ROOT / "runs/directional_sculpt_photo_throat_screen_2026-11-28_r1",
          "ladder": ROOT / "runs/directional_sculpt_convergence_2026-11-28",
          "sweep": ROOT / "runs/directional_sculpt_hf_sweep_2026-11-28",
          "spec": ROOT / "examples/typologies/directional_sculpt_throat_bank_2026-11-29/legacy_photo.yaml"}
NEUTRAL = {("h_waist", "radius_mm"): 11.7, ("h_waist", "waist_z_mm"): 32.0, ("h_waist", "curvature_per_mm"): 0.008,
           ("v_channel", "lift_mm"): 0.0, ("diagonal", "amp_mm"): 0.0, ("h_extension", "amp_mm"): 0.0}
V11_TERMS = ("diag", "dislope", "distd", "flat", "load", "offaxis_smooth", "rip", "cd_lw", "cd_di_std", "di_roughness",
             "rez_min_from_fx", "f11_hz")


def coords():
    from tools.geometry.directional_wave_next import COORDS
    return COORDS


def encode(terms: dict | None):
    x, xu = [], []
    for term, key, _s, _m, lo, hi in coords():
        t = (terms or {}).get(term)
        if t is None:
            v = NEUTRAL[(term, key)]
        elif key == "waist_z_mm":
            v = t["knots_mm"][1]
        else:
            v = t.get(key, NEUTRAL[(term, key)])
        x.append(float(v))
        xu.append(float(np.clip((v - lo) / (hi - lo), 0.0, 1.0)))
    return x, xu


def _j(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _rel(p):
    return str(Path(p).relative_to(ROOT)).replace("\\", "/") if p else None


def banks():
    out = []
    lt = yaml.safe_load(LEGACY["spec"].read_text())
    from tools.geometry import directional_sculpt_throat_bank as tb
    legacy_terms = {k: {kk: v[kk] for kk in tb.KINDS} for k, v in tb.resolve(lt).items()}
    out.append({"bank": LEGACY["bank"], "screen": LEGACY["screen"], "ladder": LEGACY["ladder"],
                "sweep": LEGACY["sweep"], "wave": "photo", "terms_override": legacy_terms})
    for man in sorted((ROOT / "runs").glob("directional_sculpt_throat_bank_*/manifest.json")):
        b = man.parent
        if b.name.endswith(("_ladder", "_screen", "_hf_sweep")):
            continue
        wave = b.name.rsplit("_", 1)[-1]
        out.append({"bank": b, "screen": b.parent / f"{b.name}_screen", "ladder": b.parent / f"{b.name}_ladder",
                    "sweep": b.parent / f"{b.name}_ladder_hf_sweep", "wave": wave, "terms_override": {}})
    return out


def sweep_entry(sweep_dir: Path, cid: str):
    gate = _j(sweep_dir / "gate.json") or {}
    for name, v in (gate.get("cases") or {}).items():
        if name.split("__epw")[0] == cid:
            res = _j(sweep_dir / name / "result.json") or {}
            return {"case_dir": _rel(sweep_dir / name), "rung": name.split("__", 1)[1], "verdict": v["verdict"],
                    "gates": v["gates"], "values": v["values"], "solve_hash": res.get("solve_hash"),
                    "mesh_sha256": res.get("input_mesh_sha256")}
    for d in sorted(sweep_dir.glob(f"{cid}__epw*")):
        res = _j(d / "result.json") or {}
        return {"case_dir": _rel(d), "rung": d.name.split("__", 1)[1], "verdict": "not_gated",
                "status": res.get("status"), "solve_hash": res.get("solve_hash")}
    return None


def row_for(b, cid, case, e6):
    terms = case.get("terms") or b["terms_override"].get(cid)
    x, xu = encode(terms)
    scr = _j(b["screen"] / cid / "result.json")
    g1 = ((_j(b["screen"] / "gate.json") or {}).get("cases") or {}).get(cid, {})
    screen = None
    if scr:
        screen = {"status": scr.get("status"), "case_dir": _rel(b["screen"] / cid), "J": scr.get("J_v11"),
                  "dJ_vs_parent": (scr["J_v11"] - e6["J_v11"]) if scr.get("J_v11") is not None else None,
                  "terms": {k: scr["terms"].get(k) for k in V11_TERMS} if scr.get("terms") else None,
                  "terms_delta": {k: scr["terms"][k] - e6["terms"][k] for k in V11_TERMS
                                  if isinstance(scr.get("terms", {}).get(k), (int, float))} if scr.get("terms") else None,
                  "gate1": g1.get("verdict"), "solve_hash": scr.get("solve_hash"), "error": scr.get("error"),
                  "mesh_sha256": scr.get("input_mesh_sha256"), "lib_shas": scr.get("lib_shas")}
    neck = case.get("neck") or {}
    d = case.get("descriptors") or {}
    sweep = sweep_entry(b["sweep"], cid)
    study = cid.startswith("STUDY_")
    return {
        "row_id": f"{b['bank'].name}/{cid}", "wave": b["wave"], "variant_id": cid, "study_only": study,
        "parent": {"id": "E6_replay", "mesh_sha256": e6["input_mesh_sha256"], "baseline_screen": _rel(E6_SCREEN)},
        "campaign": "A-pilot" if b["wave"] in ("photo", "wave1") else None,
        "terms": terms, "variant_sha256": case.get("variant_sha256"), "note": case.get("note", ""),
        "x": x, "x_unit": xu,
        "realized": {"r_h_min_over_r0": neck.get("r_h_min_over_r0"), "aspect_max": neck.get("aspect_max"),
                     "aspect_max_z_over_d": (neck["aspect_max_z_mm"] / 36.0) if neck.get("aspect_max_z_mm") else None,
                     "min_r_over_r0": d.get("min_r_over_r0"), "area_min_over_source": d.get("area_min_over_source"),
                     "area_monotone": d.get("area_monotone"), "hull_ratio_min": d.get("hull_ratio_min"),
                     "outer_WHD_mm": [d.get("outer_W_mm"), d.get("outer_H_mm"), d.get("outer_D_mm")],
                     "v_max_relief_mm": case.get("v_max_relief_mm"), "h_waist_radius_mm": case.get("h_waist_radius_mm")},
        "geometry_status": case.get("status"), "geometry_error": case.get("error"),
        "identity": {"mesh_sha256": case.get("mesh_sha256"), "rows_sha256": case.get("rows_sha256"),
                     "tool_sha256": case.get("tool_sha256"), "mesh": "verify f8000 epw6 throat0.5"},
        "screen": screen, "sweep": sweep,
        "uncertainty": {"mesh_ladder_screen_drift_e6_family": {"w6_deg": 0.23, "di_db": 0.03, "axis_db": 0.02,
                                                               "J": 0.02},
                        "convergence_checked": False},
        "artifacts": {"bank_case": _rel(b["bank"] / cid)},
    }


def build():
    e6 = _j(E6_SCREEN / "result.json")
    rows = [{"row_id": "baseline/E6_replay", "wave": "baseline", "variant_id": "E6_replay", "study_only": False,
             "parent": {"id": "E6_replay", "mesh_sha256": e6["input_mesh_sha256"]}, "campaign": "baseline",
             "terms": None, "x": encode(None)[0], "x_unit": encode(None)[1], "geometry_status": "meshed",
             "identity": {"mesh_sha256": e6["input_mesh_sha256"]},
             "screen": {"status": "ok", "J": e6["J_v11"], "dJ_vs_parent": 0.0, "case_dir": _rel(E6_SCREEN),
                        "terms": {k: e6["terms"].get(k) for k in V11_TERMS}, "solve_hash": e6.get("solve_hash")},
             "sweep": sweep_entry(LEGACY["sweep"], "E6_replay"), "realized": {}, "note": "P1 parent baseline"}]
    for b in banks():
        man = _j(b["bank"] / "manifest.json") or {}
        for cid in sorted(man):
            case = _j(b["bank"] / cid / "case.json") or man[cid]
            rows.append(row_for(b, cid, case, e6))
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "ledger.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True, default=float) + "\n")
    cols = ["row_id", "wave", "study_only", "geometry_status", "screen_J", "screen_dJ", "gate1", "sweep_verdict",
            "first_node_hz", "gain_deg", "di_max_8_10k", "axis_dev_db"] + [f"x_{c[0]}.{c[1]}" for c in coords()] + \
           ["aspect_max", "r_h_min_over_r0"]
    with open(OUT / "ledger.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            s, sw = r.get("screen") or {}, r.get("sweep") or {}
            v = sw.get("values") or {}
            w.writerow([r["row_id"], r["wave"], r["study_only"], r["geometry_status"], s.get("J"), s.get("dJ_vs_parent"),
                        s.get("gate1"), sw.get("verdict"), v.get("first_node_hz"), v.get("gain_deg"),
                        v.get("di_max_8_10k"), v.get("axis_max_abs_delta_db")] + r["x"] +
                       [(r.get("realized") or {}).get("aspect_max"), (r.get("realized") or {}).get("r_h_min_over_r0")])
    n_screen = sum(1 for r in rows if (r.get("screen") or {}).get("status") == "ok")
    n_sweep = sum(1 for r in rows if (r.get("sweep") or {}).get("values"))
    cand = [r["row_id"] for r in rows if (r.get("sweep") or {}).get("verdict") == "CANDIDATE"]
    (OUT / "summary.md").write_text(
        f"# Directional-sculpt ledger summary (generated; do not hand-edit)\n\n"
        f"Rows {len(rows)}; screened ok {n_screen}; gated sweeps {n_sweep}; CANDIDATEs {len(cand)}: {cand}\n\n"
        f"Rebuild: `.venv\\Scripts\\python.exe -B -m tools.analysis.directional_ledger build` (and `plots`).\n",
        encoding="utf-8")
    print(f"ledger: {len(rows)} rows, {n_screen} screened, {n_sweep} gated sweeps, CANDIDATE {cand}")
    return rows


def plots():
    rows = [json.loads(line) for line in (OUT / "ledger.jsonl").read_text().splitlines()]
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cs = coords()
    metrics = [("screen dJ (8 kHz screen)", lambda r: (r.get("screen") or {}).get("dJ_vs_parent")),
               ("sweep G2 gain deg (5.3-7.5k)", lambda r: ((r.get("sweep") or {}).get("values") or {}).get("gain_deg")),
               ("first neck node Hz (None=12k+)", lambda r: (((r.get("sweep") or {}).get("values") or {}).get("first_node_hz")
                                                            or (12500.0 if (r.get("sweep") or {}).get("values") else None))),
               ("max DI 8-10k dB", lambda r: ((r.get("sweep") or {}).get("values") or {}).get("di_max_8_10k"))]
    fig, ax = plt.subplots(len(metrics), len(cs), figsize=(3.2 * len(cs), 2.8 * len(metrics)), squeeze=False)
    for i, (mname, fn) in enumerate(metrics):
        for j, c in enumerate(cs):
            xs, ys, col = [], [], []
            for r in rows:
                y = fn(r)
                if y is None:
                    continue
                xs.append(r["x"][j])
                ys.append(y)
                col.append("tab:red" if r["wave"] == "baseline" else ("tab:purple" if r.get("study_only") else "tab:blue"))
            ax[i, j].scatter(xs, ys, c=col, s=18)
            ax[i, j].set_xlabel(f"{c[0]}.{c[1]}", fontsize=7)
            ax[i, j].set_ylabel(mname, fontsize=7)
            ax[i, j].grid(alpha=0.3)
            ax[i, j].tick_params(labelsize=6)
    fig.suptitle("Ledger sensitivity: one point per solved variant (red = E6 baseline). Raw, not partial effects.")
    fig.tight_layout()
    fig.savefig(OUT / "sensitivity.png", dpi=80)
    print(OUT / "sensitivity.png")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=("build", "plots"))
    a = ap.parse_args(argv)
    build() if a.action == "build" else plots()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
