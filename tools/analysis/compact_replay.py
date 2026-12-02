r"""CPU replay of stored responses against a revised brief, with size measured against THAT brief's product box.

Why: the 80x60 compact home brief (room_landscape_80x60_700_hf1440_v11cd_compact450_2026-11-30) changes only the V target
and the product box. Stored responses of the same physical solve identity (home700 v11cd, 36 mm/2 deg source, screen grid)
can be rescored without the GPU via ``objective.replay.replay_run_dir``. Replay re-uses the STORED size_feasibility (measured
against the original run's box), so this tool measures W/H/D itself from the solved mesh bbox (mesh_meta summary, symmetry
restored as ``design/size.full_bbox_extents_mm``) and applies the brief's own soft_penalty: cost = w*(max(0,u-1)/t)^2.

Per design it records: J_acoustic (replayed), size utilization/cost/total, hard-ceiling flag, W/H/D, the term breakdown,
lfp20/lfp50 loading, H/V -6 dB beamwidth curves, vertical control onset, H waistband (min H bw 0.7-1.2 kHz), V pinch/rebound
(min V bw 1.4-2.0 kHz vs max 2.0-2.7 kHz) and off-axis smoothness. Read-only on runs/.

2026-11-30 P0 corrections (scratch/HORNFAB_SENIOR_V11_RECONCILIATION_HANDOFF_2026-11-30.md; helpers shared with
tools/analysis/v11_evidence_ledger.py): V/H onset uses THE BRIEF'S OWN corridor (``v_onset_hz``/``v_corridor``; the old
fixed ``v_onset_50_70_hz`` key is no longer written); W/H/D uses the DECLARED mesh symmetry plane before the bbox-sign
heuristic (``size_source``) and missing dims stay None; rows dedupe on the physical solve id, not the design hash; runs
whose driver differs from the replay brief, or whose physical setup (source/mounting/observation) differs from the first
compatible source run, are kept as ``status: incompatible`` with the reason instead of being rescored. For the common
cross-brief ledger use v11_evidence_ledger.py.

    .venv\Scripts\python.exe -B -m tools.analysis.compact_replay --brief BRIEF --out DIR [--source-brief NAME ...]
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
SOURCE_BRIEFS = ("room_landscape_80x50_700_hf1440_v11cd", "room_landscape_80x50_700_hf1440_v11cd_open",
                 "room_landscape_80x50_700_hf1440_v11cd_size5")


def dims_mm(ddir: Path, size_record: dict | None = None):
    """(W, H, D) mm and its source; declared symmetry first, never zeros for missing data."""
    from tools.analysis.v11_evidence_ledger import dims_from_meta
    p = ddir / "mesh_meta.json"
    meta = json.loads(p.read_text()) if p.exists() else None
    return dims_from_meta(meta, size_record)


def features(m, coverage_profile):
    """Beamwidth features against the replay brief's own corridors (shared with v11_evidence_ledger)."""
    from tools.analysis.v11_evidence_ledger import corridor_features
    f = np.asarray(m["freqs_hz"], float)
    bh, bv = np.asarray(m["bw_h_deg"], float), np.asarray(m["bw_v_deg"], float)
    out = corridor_features(m, coverage_profile)
    out["v_bw_1065"] = float(np.interp(1065, f, bv))
    return out, f.round(1).tolist(), bh.round(1).tolist(), bv.round(1).tolist()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--source-brief", nargs="+", default=list(SOURCE_BRIEFS))
    a = ap.parse_args(argv)
    from hornlab_search.objective.replay import load_brief_context, replay_run_dir
    braw = yaml.safe_load(a.brief.read_text())
    env = braw["envelope"]
    box = (float(env["max_mouth_w_mm"]), float(env["max_mouth_h_mm"]), float(env["max_depth_mm"]))
    sp = env.get("soft_penalty") or {"weight": 1.0, "tolerance": 0.05}
    hard = float(env.get("max_utilization") or 1e9)
    brief = load_brief_context(a.brief)
    from hornlab_search.config import load_config
    from tools.analysis.v11_evidence_ledger import phys_diff, phys_key, resolved_view
    drv = braw.get("driver") or {}
    ref_phys = None  # first driver-compatible source run defines the physical setup; later runs must match it
    a.out.mkdir(parents=True, exist_ok=True)
    rows, seen = [], set()
    for cfg in sorted(ROOT.glob("runs/*/config.yaml")) + sorted(ROOT.glob("runs/*/runs/*/config.yaml")):
        try:
            c = yaml.safe_load(cfg.read_text(encoding="utf-8", errors="ignore"))
        except Exception:  # noqa: BLE001
            continue
        if not isinstance(c, dict) or (c.get("brief") or {}).get("name") not in a.source_brief:
            continue
        run = cfg.parent
        try:
            pk = phys_key(resolved_view(load_config(cfg)))
        except Exception as exc:  # noqa: BLE001 - recorded, not hidden
            rows.append({"run": run.relative_to(ROOT).as_posix(), "status": "config_unloadable",
                         "error": f"{type(exc).__name__}: {exc}"[:200]})
            continue
        if (pk["driver_exit_radius_mm"], pk["driver_exit_angle_deg"]) != (drv.get("exit_radius_mm"),
                                                                           drv.get("exit_angle_deg")):
            rows.append({"run": run.relative_to(ROOT).as_posix(), "status": "incompatible",
                         "reason": f"driver {pk['driver_exit_radius_mm']}/{pk['driver_exit_angle_deg']} vs brief {drv}"})
            continue
        if ref_phys is None:
            ref_phys = pk
        elif phys_diff(pk, ref_phys):
            rows.append({"run": run.relative_to(ROOT).as_posix(), "status": "incompatible",
                         "reason": "physical setup differs: " + ", ".join(phys_diff(pk, ref_phys))})
            continue
        for ddir in sorted((run / "designs").glob("*")):
            h = ddir.name
            if not (ddir / "response.npz").exists() or not (ddir / "metrics.json").exists():
                continue
            try:
                r = replay_run_dir(run, h, brief=brief)
            except Exception as exc:  # noqa: BLE001 - recorded, not hidden
                rows.append({"design_hash": h, "run": run.relative_to(ROOT).as_posix(), "status": "error",
                             "error": f"{type(exc).__name__}: {exc}"[:200]})
                continue
            d = r.to_dict()
            if d["physical_id"] in seen:  # the same physical solve reached through another run (cache re-use)
                continue
            seen.add(d["physical_id"])
            if not d["complete"]:
                rows.append({"design_hash": h, "run": run.relative_to(ROOT).as_posix(), "status": d["status"],
                             "reasons": d["reasons"]})
                continue
            t = d["terms"] or {}
            st = json.loads((ddir / "status.json").read_text()) if (ddir / "status.json").exists() else {}
            dm, dsrc = dims_mm(ddir, st.get("size_feasibility"))
            u = None if dm is None else max(dm[0] / box[0], dm[1] / box[1], dm[2] / box[2])
            cost = None if u is None else sp["weight"] * (max(0.0, u - 1.0) / sp["tolerance"]) ** 2
            m = json.loads((ddir / "metrics.json").read_text())
            feat, f, bh, bv = features(m, braw["target"].get("coverage_profile"))
            J_ac = float(t.get("J_acoustic", d["j"]))
            rows.append({"design_hash": h, "physical_id": d["physical_id"], "size_source": dsrc,
                         "native_brief": (c.get("brief") or {}).get("name"),
                         "run": run.relative_to(ROOT).as_posix(), "config": c.get("name"),
                         "family": (c.get("generator") or {}).get("rows", {}).get("type") if isinstance(
                             (c.get("generator") or {}).get("rows"), dict) else c.get("family"),
                         "status": "ok", "stored_J_native": d["stored_j"], "J_acoustic": J_ac,
                         "size_W_mm": dm and round(dm[0], 1), "size_H_mm": dm and round(dm[1], 1),
                         "size_D_mm": dm and round(dm[2], 1), "size_utilization": u, "size_cost": cost,
                         "J_total": None if cost is None else J_ac + cost,
                         "over_hard_ceiling": None if u is None else bool(u > hard + 1e-9),
                         "terms": {k: t.get(k) for k in ("cov_profile", "load", "flat", "flat_cv", "rip", "dislope",
                                                         "di_roughness", "diag", "distd", "cd_lw", "cd_di_std",
                                                         "cd_nacc", "offaxis_smooth", "lfp20_hz", "lfp50_hz")},
                         **feat, "freqs_hz": f, "bw_h_deg": bh, "bw_v_deg": bv})
    with (a.out / "replay.jsonl").open("w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    ok = [r for r in rows if r["status"] == "ok"]
    meta = {"brief": a.brief.as_posix(), "brief_name": braw["name"], "box_mm": box, "soft_penalty": sp,
            "hard_ceiling": hard, "source_briefs": a.source_brief, "n_rows": len(rows), "n_ok": len(ok),
            "n_not_ok": len(rows) - len(ok),
            "note": "J_acoustic = replay of stored response under the brief; size measured here vs the brief box"}
    (a.out / "meta.json").write_text(json.dumps(meta, indent=1))
    fmt = lambda v, n=2: "-" if v is None else (f"{v:.{n}f}" if isinstance(v, float) else str(v))
    ok.sort(key=lambda r: r["J_acoustic"])
    lines = [f"# Compact replay vs {braw['name']} (box {box}, hard {hard}x)", "",
             f"{len(ok)} ok / {len(rows)} designs. J_acoustic = replayed acoustic J; size cost separate.", "",
             "| J_ac | size u | size cost | WxHxD mm | V onset | V@1.2k | H waist | V pinch | load | offaxis | lfp50 | family | config | hash |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in ok[:40]:
        lines.append(f"| {r['J_acoustic']:.3f} | {fmt(r['size_utilization'])} | {fmt(r['size_cost'])} | "
                     f"{fmt(r['size_W_mm'],0)}x{fmt(r['size_H_mm'],0)}x{fmt(r['size_D_mm'],0)} | {fmt(r['v_onset_hz'],0)} | "
                     f"{fmt(r['v_bw_1200'],0)} | {fmt(r['h_waist_min_deg_0p7_1p2k'],0)} | {fmt(r.get('v_pinch_rebound_deg'),0)} | "
                     f"{fmt(r['terms']['load'])} | {fmt(r['terms']['offaxis_smooth'])} | {fmt(r['terms']['lfp50_hz'],0)} | "
                     f"{r['family']} | {r['config']} | {r['design_hash']} |")
    small = sorted([r for r in ok if r["size_utilization"] is not None and r["size_utilization"] <= 1.10],
                   key=lambda r: r["J_total"])
    lines += ["", f"## Inside the 1.10x hard ceiling of the compact box: {len(small)} designs (by J_total)", "",
              "| J_total | J_ac | size u | WxHxD | V onset | H waist | V pinch | family | config | hash |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in small[:25]:
        lines.append(f"| {r['J_total']:.3f} | {r['J_acoustic']:.3f} | {r['size_utilization']:.3f} | "
                     f"{fmt(r['size_W_mm'],0)}x{fmt(r['size_H_mm'],0)}x{fmt(r['size_D_mm'],0)} | {fmt(r['v_onset_hz'],0)} | "
                     f"{fmt(r['h_waist_min_deg_0p7_1p2k'],0)} | {fmt(r.get('v_pinch_rebound_deg'),0)} | {r['family']} | {r['config']} | {r['design_hash']} |")
    (a.out / "summary.md").write_text("\n".join(lines) + "\n")
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
