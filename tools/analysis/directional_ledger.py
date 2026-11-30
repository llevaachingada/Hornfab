r"""Directional-sculpt geometry -> acoustics evidence ledger (CPU; deterministic rebuild from saved artifacts).

One JSON row per experiment, including refused builds and failed solves, joined across the lane's naming
convention:
  runs/<bank>/<id>/case.json                      geometry, terms, variant_sha256, neck descriptors, mesh sha
  runs/<bank>_screen/<id>/result.json + gate.json  screen J, v11 terms, gate 1      (legacy photo: explicit map)
  runs/<bank>_ladder/<id>__<rung>/case.json        ladder rung identity
  runs/<bank>_ladder_hf_sweep/<id>__<rung>/...     sweep gate 2 values (+ _probe neck node)

Sources (`source`):
  "parent"  the P-set parents: the E6 control baseline, the WP2 parent bank
            (runs/directional_parents_2026-11-29) and the WP3 BLD-landscape steps
            (runs/directional_sculpt_bld_landscape_2026-11-29/report.json, refused steps included). Descriptors are
            normalized by throat diameter (2 r0) and by horn depth per the owner brief §7.
  "lane"    overlay banks built and solved by the lane (photo, wave 1, cmaA1, ...), plus the relief scoops and the
            V-neck trials. `x` is the overlay feature vector; the relief/V-neck trials are separate E6 builders,
            not overlay terms, so their `x` is null and the builder parameters are in `params`/`note`.
  "cma"     one row per evaluation of a production `directional_throat_v1` CMA run (runs/*-screen-*/config.yaml):
            `objective`, `ok`, `error`, `knobs`, `n`, `design_hash` (in the `cma` block), `x` from the knobs
            through directional_throat_family.terms_for and the same `encode`. Lane gate results are joined back
            by `variant_sha256` (same geometry) and by the directional_cma_to_wave export id `cma_<run tag>_e<n>`
            into `lane`. CMA J is a production EPW-8 screen: it is NOT on the lane screen's scale, never compare.

`x` is the search coordinate vector of tools/geometry/directional_wave_next.COORDS, with absent terms encoded at
their neutral value (no H waist -> radius 11.7 mm = E6's own H minimum, waist z 32, curvature 0.008; no V channel
-> lift 0; no diagonal/extension -> 0), plus `x_unit` scaled to [0, 1] by the COORDS bounds. That is the BO feature
vector (tools/geometry/directional_bo_advisor.py).

    .venv\Scripts\python.exe -B -m tools.analysis.directional_ledger build
    .venv\Scripts\python.exe -B -m tools.analysis.directional_ledger plots
Output: docs/evidence/directional_sculpt_ledger/{ledger.jsonl, ledger.csv, summary.md, sensitivity.png,
        convergence.png, pareto.png, interactions.png}

The rebuild is deterministic for a fixed artifact set: sorted discovery, no timestamps, no wall-clock values. A
live night appends to its own search.ndjson / result.json, so rebuilding while a solve runs adds that run's rows
(by design); re-run it after the night settles.
"""
import argparse
import csv
import json
import re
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
PARENT_BANK = ROOT / "runs/directional_parents_2026-11-29"
BLD_REPORT = ROOT / "runs/directional_sculpt_bld_landscape_2026-11-29/report.json"
TRIALS = ({"name": "relief", "bank": ROOT / "runs/directional_sculpt_relief_2026-11-28",
           "screen": ROOT / "runs/directional_sculpt_relief_screen_2026-11-28",
           "note": "E6 outward V relief scoop (directional_sculpt_relief builder; outer shell held fixed)"},
          {"name": "vneck", "bank": ROOT / "runs/directional_sculpt_vneck_2026-11-28", "screen": None,
           "note": "E6 V-neck trial (inward V entry, pre-correction); geometry only, never screened, superseded by "
                   "the relief scoops"})
CMA_RUN_GLOB = "*-screen-*"
KIND = "directional_throat_v1"
CAMPAIGN_RE = re.compile(r"_s\d+$")
NEUTRAL = {("h_waist", "radius_mm"): 11.7, ("h_waist", "waist_z_mm"): 32.0, ("h_waist", "curvature_per_mm"): 0.008,
           ("v_channel", "lift_mm"): 0.0, ("diagonal", "amp_mm"): 0.0, ("h_extension", "amp_mm"): 0.0}
V11_TERMS = ("diag", "dislope", "distd", "flat", "load", "offaxis_smooth", "rip", "cd_lw", "cd_di_std", "di_roughness",
             "rez_min_from_fx", "f11_hz")
SOURCES = ("parent", "lane", "cma")
BASELINE = {"row_id": "baseline/E6_replay", "variant_id": "E6_replay"}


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
    except (OSError, ValueError, TypeError):
        return None


def _under(p, root=ROOT):
    """The same relative artifact path under another root (tests build a synthetic tree)."""
    p = Path(p)
    try:
        return Path(root) / p.relative_to(ROOT)
    except ValueError:
        return p


def _rel(p, root=ROOT):
    if not p:
        return None
    p = Path(p)
    try:
        return str(p.resolve().relative_to(Path(root).resolve())).replace("\\", "/")
    except ValueError:
        return str(p).replace("\\", "/")


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def campaign_of(name):
    """Campaign id from a config name: dt_A_honly_s1 -> dt_A_honly (one campaign = one terms/bounds identity)."""
    return CAMPAIGN_RE.sub("", str(name).strip()) if name else None


# --------------------------------------------------------------------------- geometry-normalized descriptors

def normalized(desc, resolved):
    """Descriptors re-expressed per the owner brief §7: lengths by throat diameter (2 r0) and by horn depth."""
    desc, resolved = desc or {}, resolved or {}
    r0 = _num(resolved.get("r0"))
    if not r0:
        return {}
    d2, out = 2.0 * r0, {}
    for key, name in (("outer_W_mm", "outer_W_over_2r0"), ("outer_H_mm", "outer_H_over_2r0"),
                      ("outer_D_mm", "depth_over_2r0"), ("front_aperture_W_mm", "front_aperture_W_over_2r0"),
                      ("front_aperture_H_mm", "front_aperture_H_over_2r0"), ("waist_z_mm", "waist_z_over_2r0")):
        v = _num(desc.get(key))
        if v is not None:
            out[name] = v / d2
    wz, depth = _num(desc.get("waist_z_mm")), _num(desc.get("outer_D_mm"))
    if wz is not None and depth:
        out["waist_z_over_horn_depth"] = wz / depth
    return out


def realized_block(case):
    neck = case.get("neck") or {}
    d = case.get("descriptors") or {}
    z_of_aspect = _num(neck.get("aspect_max_z_mm"))
    out = {"r_h_min_over_r0": neck.get("r_h_min_over_r0"), "aspect_max": neck.get("aspect_max"),
           "aspect_max_z_over_d": (z_of_aspect / 36.0) if z_of_aspect else None,
           "aspect_at_20_40_60_mm": neck.get("aspect_at_20_40_60_mm"),
           "min_r_over_r0": d.get("min_r_over_r0"), "waist_z_mm": d.get("waist_z_mm"),
           "waist_z_over_d": d.get("waist_z_over_d"), "waist_psi_deg": d.get("waist_psi_deg"),
           "area_min_over_source": d.get("area_min_over_source"), "area_monotone": d.get("area_monotone"),
           "hull_ratio_min": d.get("hull_ratio_min"),
           "outer_WHD_mm": [d.get("outer_W_mm"), d.get("outer_H_mm"), d.get("outer_D_mm")],
           "v_max_relief_mm": case.get("v_max_relief_mm"), "h_waist_radius_mm": case.get("h_waist_radius_mm")}
    out.update(normalized(d, case.get("resolved_spec")))
    return out


def baseline_parent(e6, root=ROOT):
    """The P1 parent part of a row: identity + mesh pin of the control the row is measured against."""
    return {"id": "E6_replay", "r0_mm": 18.0, "mesh_sha256": (e6 or {}).get("input_mesh_sha256"),
            "baseline_screen": _rel(_under(E6_SCREEN, root), root)}


# --------------------------------------------------------------------------- lane discovery

def banks(root=ROOT):
    out = []
    legacy_spec = _under(LEGACY["spec"], root)
    if legacy_spec.exists():
        lt = yaml.safe_load(legacy_spec.read_text(encoding="utf-8"))
        from tools.geometry import directional_sculpt_throat_bank as tb
        legacy_terms = {k: {kk: v[kk] for kk in tb.KINDS} for k, v in tb.resolve(lt).items()}
        legacy_bank = _under(LEGACY["bank"], root)
        out.append({"bank": legacy_bank, "screen": _under(LEGACY["screen"], root),
                    "ladder": _under(LEGACY["ladder"], root),
                    "sweeps": [_under(LEGACY["sweep"], root),
                               legacy_bank.parent / f"{legacy_bank.name}_ladder_hf_sweep"],
                    "wave": "photo", "terms_override": legacy_terms})
    for man in sorted((Path(root) / "runs").glob("directional_sculpt_throat_bank_*/manifest.json")):
        b = man.parent
        if b.name.endswith(("_ladder", "_screen", "_hf_sweep")):
            continue
        out.append({"bank": b, "screen": b.parent / f"{b.name}_screen", "ladder": b.parent / f"{b.name}_ladder",
                    "sweeps": [b.parent / f"{b.name}_ladder_hf_sweep"], "wave": b.name.rsplit("_", 1)[-1],
                    "terms_override": {}})
    return out


def sweep_entry(sweep_dirs, cid, root=ROOT):
    """First gate entry for `cid` across the bank's sweep directories (a bank may be swept on more than one rung)."""
    dirs = sweep_dirs if isinstance(sweep_dirs, (list, tuple)) else [sweep_dirs]
    for d in dirs:
        entry = _sweep_in(Path(d), cid, root)
        if entry:
            return entry
    return None


def _sweep_in(sweep_dir, cid, root=ROOT):
    gate = _j(sweep_dir / "gate.json") or {}
    for name, v in sorted((gate.get("cases") or {}).items()):
        if name.split("__epw")[0] == cid:
            res = _j(sweep_dir / name / "result.json") or {}
            return {"case_dir": _rel(sweep_dir / name, root), "rung": name.split("__", 1)[1],
                    "verdict": v["verdict"], "gates": v["gates"], "values": v["values"],
                    "solve_hash": res.get("solve_hash"), "mesh_sha256": res.get("input_mesh_sha256")}
    for d in sorted(sweep_dir.glob(f"{cid}__epw*")):
        res = _j(d / "result.json") or {}
        return {"case_dir": _rel(d, root), "rung": d.name.split("__", 1)[1], "verdict": "not_gated",
                "status": res.get("status"), "solve_hash": res.get("solve_hash")}
    return None


def screen_block(scr, case_dir, e6, gate1=None, root=ROOT):
    if not scr:
        return None
    e6 = e6 or {}
    j, ej = _num(scr.get("J_v11")), _num(e6.get("J_v11"))
    terms, e6_terms = scr.get("terms") or {}, e6.get("terms") or {}
    return {"status": scr.get("status"), "case_dir": _rel(case_dir, root), "J": j,
            "dJ_vs_parent": (j - ej) if (j is not None and ej is not None) else None,
            "terms": {k: terms.get(k) for k in V11_TERMS} if terms else None,
            "terms_delta": {k: terms[k] - e6_terms[k] for k in V11_TERMS
                            if isinstance(terms.get(k), (int, float)) and isinstance(e6_terms.get(k), (int, float))}
            if terms else None,
            "gate1": (gate1 or {}).get("verdict"), "solve_hash": scr.get("solve_hash"), "error": scr.get("error"),
            "mesh_sha256": scr.get("input_mesh_sha256"), "lib_shas": scr.get("lib_shas"),
            "objective_version": scr.get("objective_version")}


def lane_row(b, cid, case, e6, root=ROOT):
    terms = case.get("terms") or b["terms_override"].get(cid)
    x, xu = encode(terms)
    g1 = ((_j(Path(b["screen"]) / "gate.json") or {}).get("cases") or {}).get(cid, {})
    return {
        "row_id": f"{Path(b['bank']).name}/{cid}", "source": "lane", "wave": b["wave"], "variant_id": cid,
        "study_only": cid.startswith("STUDY_"),
        "parent": baseline_parent(e6, root),
        "campaign": "A-pilot" if b["wave"] in ("photo", "wave1") else None,
        "terms": terms, "variant_sha256": case.get("variant_sha256"), "note": case.get("note", ""),
        "x": x, "x_unit": xu, "realized": realized_block(case),
        "geometry_status": case.get("status"), "geometry_error": case.get("error"),
        "identity": {"mesh_sha256": case.get("mesh_sha256"), "rows_sha256": case.get("rows_sha256"),
                     "tool_sha256": case.get("tool_sha256"), "mesh": "verify f8000 epw6 throat0.5"},
        "screen": screen_block(_j(Path(b["screen"]) / cid / "result.json"), Path(b["screen"]) / cid, e6, g1, root),
        "sweep": sweep_entry(b["sweeps"], cid, root),
        "uncertainty": {"mesh_ladder_screen_drift_e6_family": {"w6_deg": 0.23, "di_db": 0.03, "axis_db": 0.02,
                                                               "J": 0.02},
                        "convergence_checked": False},
        "artifacts": {"bank_case": _rel(Path(b["bank"]) / cid, root)},
    }


def trial_rows(t, e6, root=ROOT):
    """Relief scoops / V-neck trials: separate E6 builders, so no overlay x. Refused builds stay as rows."""
    out, bank, screen = [], Path(t["bank"]), Path(t["screen"]) if t["screen"] else None
    for cid in sorted(_j(bank / "manifest.json") or {}):
        case = _j(bank / cid / "case.json") or (_j(bank / "manifest.json") or {})[cid]
        params = case.get("relief") or case.get("vneck") or {}
        out.append({
            "row_id": f"{bank.name}/{cid}", "source": "lane", "wave": t["name"], "variant_id": cid,
            "study_only": False, "campaign": "A-pilot", "parent": baseline_parent(e6, root),
            "terms": None, "variant_sha256": case.get("variant_sha256"),
            "note": f"{t['note']}; params {json.dumps(params, sort_keys=True)}; x is null by construction",
            "x": None, "x_unit": None, "params": params, "realized": realized_block(case),
            "geometry_status": case.get("status"), "geometry_error": case.get("error"),
            "identity": {"mesh_sha256": case.get("mesh_sha256"), "tool_sha256": case.get("tool_sha256")},
            "screen": screen_block(_j(screen / cid / "result.json") if screen else None,
                                   screen / cid if screen else None, e6, None, root),
            "sweep": None, "uncertainty": {"ladder_checked": False, "convergence_checked": False},
            "artifacts": {"bank_case": _rel(bank / cid, root)},
        })
    return out


# --------------------------------------------------------------------------- parents

def parent_rows(e6, root=ROOT):
    """P-set parents (WP2 overlay bank, WP3 BLD-landscape steps). `screen` is filled only once a baseline is solved."""
    bank, report_path = _under(PARENT_BANK, root), _under(BLD_REPORT, root)
    rows, base_sha = [], (e6 or {}).get("input_mesh_sha256")
    man = _j(bank / "manifest.json") or {}
    for cid in sorted(man):
        case = _j(bank / cid / "case.json") or man[cid]
        if case.get("mesh_sha256") == base_sha:
            continue                       # P1 is the baseline row; do not emit the same geometry twice
        res = case.get("resolved_spec") or {}
        scr = None
        for suf in ("_baseline", "_screen"):
            cand = bank.parent / f"{bank.name}{suf}" / cid / "result.json"
            scr = cand if cand.exists() else scr
        rows.append({"row_id": f"parent/{cid}", "source": "parent", "wave": "parents", "campaign": "P-set",
                     "variant_id": cid, "study_only": False,
                     "parent": {"id": cid, "r0_mm": _num(res.get("r0")), "depth_mm": _num((case.get("descriptors") or {}).get("outer_D_mm")),
                                "variant_sha256": case.get("variant_sha256"), "mesh_sha256": case.get("mesh_sha256"),
                                "baseline_mesh_sha256": base_sha, "reference": _rel(bank / cid, root)},
                     "terms": case.get("terms"), "variant_sha256": case.get("variant_sha256"),
                     "note": case.get("note") or "P-set parent (all-null overlay on its own parent case)",
                     "x": encode(case.get("terms"))[0], "x_unit": encode(case.get("terms"))[1],
                     "realized": realized_block(case),
                     "geometry_status": case.get("status"), "geometry_error": case.get("error"),
                     "identity": {"mesh_sha256": case.get("mesh_sha256"), "rows_sha256": case.get("rows_sha256"),
                                  "tool_sha256": case.get("tool_sha256")},
                     "screen": screen_block(_j(scr) if scr else None, scr.parent if scr else None, e6, None, root),
                     "sweep": None, "uncertainty": {"baseline_solved": scr is not None},
                     "artifacts": {"bank_case": _rel(bank / cid, root)}})
    report = _j(report_path) or {}
    seen = {base_sha}
    for cid in sorted(report.get("cases") or {}):
        c = report["cases"][cid]
        neck = c.get("neck") or {}
        if c.get("mesh_sha256") in seen:
            continue          # reference control already represented (E6 = baseline row, R4_entry = L0)
        seen.add(c.get("mesh_sha256"))
        rows.append({"row_id": f"parent/bld_{cid}", "source": "parent", "wave": "parents", "campaign": "P-set",
                     "variant_id": f"bld_{cid}", "study_only": False,
                     "parent": {"id": f"bld_{cid}", "r0_mm": _num(c.get("r0_mm")), "depth_mm": _num(c.get("outer_D_mm")),
                                "control": c.get("control"), "step": cid, "variant_sha256": None,
                                "mesh_sha256": c.get("mesh_sha256"), "reference": _rel(report_path, root)},
                     "terms": None, "variant_sha256": None,
                     "note": f"P2 BLD-landscape step {cid} (WP3): {c.get('purpose') or ''}; geometry only, "
                             "no baseline solve yet",
                     "x": None, "x_unit": None,
                     "realized": {"aspect_max": neck.get("aspect_max"),
                                  "aspect_at_20_40_60_mm": neck.get("aspect_at_20_40_60_mm"),
                                  "r_h_min_over_r0": neck.get("r_h_min_over_r0"),
                                  "min_r_over_r0": c.get("min_r_over_r0"), "waist_z_mm": c.get("waist_z_mm"),
                                  "waist_z_over_d": c.get("waist_z_over_d"), "waist_psi_deg": c.get("waist_psi_deg"),
                                  "area_min_over_source": c.get("area_min_over_source"),
                                  "area_monotone": c.get("area_monotone"), "hull_ratio_min": c.get("hull_ratio_min"),
                                  "outer_WHD_mm": [c.get("outer_W_mm"), c.get("outer_H_mm"), c.get("outer_D_mm")],
                                  **normalized({k: c.get(k) for k in ("outer_W_mm", "outer_H_mm", "outer_D_mm",
                                                                      "front_aperture_W_mm", "front_aperture_H_mm",
                                                                      "waist_z_mm")},
                                               {"r0": c.get("r0_mm")})},
                     "geometry_status": c.get("status"), "geometry_error": None,
                     "identity": {"mesh_sha256": c.get("mesh_sha256")},
                     "screen": None, "sweep": None, "uncertainty": {"baseline_solved": False},
                     "artifacts": {"report": _rel(report_path, root)}})
    for ref in report.get("refusals") or []:
        rows.append({"row_id": f"parent/bld_{ref.get('id')}", "source": "parent", "wave": "parents",
                     "campaign": "P-set", "variant_id": f"bld_{ref.get('id')}", "study_only": False,
                     "parent": {"id": f"bld_{ref.get('id')}", "step": ref.get("id"), "variant_sha256": None,
                                "mesh_sha256": None, "reference": _rel(report_path, root)},
                     "terms": None, "variant_sha256": None,
                     "note": "P2 BLD-landscape step refused by the v2/v3 kernels; kept as a row (brief §7)",
                     "x": None, "x_unit": None, "realized": {},
                     "geometry_status": ref.get("status") or "refused", "geometry_error": ref.get("error"),
                     "identity": {}, "screen": None, "sweep": None, "uncertainty": {"baseline_solved": False},
                     "artifacts": {"report": _rel(report_path, root)}})
    return rows


# --------------------------------------------------------------------------- production CMA runs

def cma_runs(root=ROOT):
    out = []
    for cfg_path in sorted((Path(root) / "runs").glob(f"{CMA_RUN_GLOB}/config.yaml")):
        cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        gen = cfg.get("generator") or {}
        if (gen.get("rows") or {}).get("type") != KIND:
            continue
        out.append({"dir": cfg_path.parent, "config": cfg_path, "spec": gen, "name": cfg.get("name"),
                    "campaign": campaign_of(cfg.get("name")), "tag": cfg_path.parent.name.split("-")[-1],
                    "budget": (cfg.get("search") or {}).get("budget"),
                    "seed": (cfg.get("search") or {}).get("seed"),
                    "brief": (cfg.get("brief") or {}).get("name")})
    return out


def _knobs(row):
    gen = row.get("generator") or {}
    knobs = gen.get("knobs") or ((row.get("params") or {}).get("grid") or {}).get("knobs") or {}
    return {k: float(v) for k, v in knobs.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}


def cma_rows(runs, e6, lane_index, root=ROOT):
    from hornlab_search.design.generators import _directional_throat_v1 as K
    from hornlab_search.design.generators import directional_throat_family as F
    rows = []
    for run in runs:
        run_rel = _rel(run["dir"], root)
        for i, line in enumerate((run["dir"] / "search.ndjson").read_text(encoding="utf-8").splitlines()):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            n, knobs, err = r.get("n", i), _knobs(r), r.get("error") or ""
            terms, term_err = None, None
            try:
                terms = F.terms_for(run["spec"], {k: v for k, v in knobs.items() if k in F.KNOBS})
            except Exception as exc:                                            # noqa: BLE001 (record, never raise)
                term_err = f"{type(exc).__name__}: {exc}"
            sha = K.variant_sha(terms) if terms else None
            export_id = f"cma_{run['tag']}_e{n}"
            ok, j = r.get("ok") is True, _num(r.get("objective"))
            x, xu = encode(terms) if terms else (None, None)
            join = lane_index.get(sha) if sha else lane_index.get(export_id)
            rows.append({
                "row_id": f"cma/{run['dir'].name}/n{n}", "source": "cma", "wave": "cma",
                "campaign": run["campaign"], "variant_id": export_id, "study_only": export_id.startswith("STUDY_"),
                "parent": baseline_parent(e6, root),
                "terms": terms, "variant_sha256": sha,
                "note": f"production CMA {run['name']} (seed {run['seed']}, budget {run['budget']}) eval n={n}"
                        + ("" if ok else f"; {err or term_err}"),
                "x": x, "x_unit": xu, "realized": {},
                "geometry_status": "meshed" if ok else ("refused" if ("ValueError" in err or term_err) else "failed"),
                "geometry_error": err or term_err,
                "identity": {"design_hash": r.get("design_hash"), "mesh_hash": r.get("mesh_hash"),
                             "solve_hash": r.get("solve_hash")},
                "cma": {"run": run_rel, "config": _rel(run["config"], root), "name": run["name"],
                        "campaign": run["campaign"], "brief": run["brief"], "n": n, "objective": j, "ok": ok,
                        "error": err, "terms_error": term_err, "knobs": knobs,
                        "design_hash": r.get("design_hash"), "mesh_hash": r.get("mesh_hash"),
                        "solve_hash": r.get("solve_hash"), "cached": r.get("cached"), "n_dof": r.get("n_dof"),
                        "objective_version": r.get("objective_version"),
                        "terms_v11": {k: (r.get("terms") or {}).get(k) for k in V11_TERMS} if ok else None},
                "lane": join,
                "screen": None, "sweep": None,
                "uncertainty": {"gate2_checked": bool(join and join.get("sweep_verdict")
                                                      not in (None, "not_gated"))},
                "artifacts": {"search_ndjson": _rel(run["dir"] / "search.ndjson", root)},
            })
    return rows


def lane_index(lane_rows):
    """variant_sha256 (same geometry) and the directional_cma_to_wave export id -> the lane row's gate results."""
    idx = {}
    for r in lane_rows:
        block = _join_block(r)
        if r.get("variant_sha256"):
            idx.setdefault(r["variant_sha256"], block)
        idx.setdefault(r["variant_id"], block)
    return idx


def _join_block(r):
    sw, scr = r.get("sweep") or {}, r.get("screen") or {}
    return {"row_id": r["row_id"], "variant_id": r["variant_id"], "wave": r.get("wave"),
            "screen_J": scr.get("J"), "gate1": scr.get("gate1"), "sweep_rung": sw.get("rung"),
            "sweep_verdict": sw.get("verdict"), "first_node_hz": (sw.get("values") or {}).get("first_node_hz"),
            "gain_deg": (sw.get("values") or {}).get("gain_deg"),
            "di_8_10k": (sw.get("values") or {}).get("di_max_8_10k")}


# --------------------------------------------------------------------------- build

def build(root=ROOT, out=OUT):
    root, out = Path(root), Path(out)
    e6_screen = _under(E6_SCREEN, root)
    e6 = _j(e6_screen / "result.json")
    rows = [dict(BASELINE, source="parent", wave="baseline", campaign="baseline", study_only=False,
                 parent={"id": "E6_replay", "r0_mm": 18.0, "mesh_sha256": (e6 or {}).get("input_mesh_sha256"),
                         "baseline_screen": _rel(e6_screen, root),
                         "bank_case": _rel(_under(E6_DIR, root), root) if _under(E6_DIR, root).exists() else None},
                 terms=None, x=encode(None)[0], x_unit=encode(None)[1], realized={},
                 geometry_status="meshed", geometry_error=None,
                 identity={"mesh_sha256": (e6 or {}).get("input_mesh_sha256")},
                 screen=screen_block(e6, e6_screen, e6, None, root),
                 sweep=sweep_entry([_under(LEGACY["sweep"], root),
                                    _under(LEGACY["bank"], root).parent
                                    / f"{_under(LEGACY['bank'], root).name}_ladder_hf_sweep"], "E6_replay", root),
                 uncertainty={"baseline": True},
                 note="P1 parent baseline (E6 control; never re-solved)")]
    lane = []
    for b in banks(root):
        man = _j(Path(b["bank"]) / "manifest.json") or {}
        for cid in sorted(man):
            lane.append(lane_row(b, cid, _j(Path(b["bank"]) / cid / "case.json") or man[cid], e6, root))
    for t in TRIALS:
        bank = _under(t["bank"], root)
        if bank.exists():
            lane.extend(trial_rows({**t, "bank": bank,
                                    "screen": _under(t["screen"], root) if t["screen"] else None}, e6, root))
    parents = parent_rows(e6, root)
    runs = cma_runs(root)
    cma = cma_rows(runs, e6, lane_index(lane), root)
    rows.extend(parents + lane + cma)

    out.mkdir(parents=True, exist_ok=True)
    with open(out / "ledger.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True, default=float) + "\n")
    cols = ["row_id", "source", "wave", "campaign", "study_only", "geometry_status", "screen_J", "cma_J", "screen_dJ",
            "gate1", "sweep_verdict", "first_node_hz", "gain_deg", "di_max_8_10k", "axis_dev_db"] + \
           [f"x_{c[0]}.{c[1]}" for c in coords()] + ["aspect_max", "r_h_min_over_r0", "lane_row"]
    with open(out / "ledger.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            s, sw, lane_j = r.get("screen") or {}, r.get("sweep") or {}, r.get("lane") or {}
            v = sw.get("values") or {}
            w.writerow([r["row_id"], r["source"], r.get("wave"), r.get("campaign"), r.get("study_only"),
                        r.get("geometry_status"), s.get("J"), (r.get("cma") or {}).get("objective"),
                        s.get("dJ_vs_parent"), s.get("gate1") or lane_j.get("gate1"),
                        sw.get("verdict") or lane_j.get("sweep_verdict"),
                        v.get("first_node_hz") or lane_j.get("first_node_hz"), v.get("gain_deg"),
                        v.get("di_max_8_10k"), v.get("axis_max_abs_delta_db")] +
                       (r.get("x") or [None] * len(cols))[:len(coords())] +
                       [(r.get("realized") or {}).get("aspect_max"), (r.get("realized") or {}).get("r_h_min_over_r0"),
                        lane_j.get("row_id")])
    counts = {s: sum(1 for r in rows if r["source"] == s) for s in SOURCES}
    n_screen = sum(1 for r in rows if (r.get("screen") or {}).get("status") == "ok")
    n_cma_ok = sum(1 for r in rows if (r.get("cma") or {}).get("ok"))
    n_sweep = sum(1 for r in rows if (r.get("sweep") or {}).get("values"))
    cand = [r["row_id"] for r in rows if (r.get("sweep") or {}).get("verdict") == "CANDIDATE"]
    joined = [r for r in rows if r["source"] == "cma" and r.get("lane")]
    lines = []
    for x in runs:
        run_rel = _rel(x["dir"], root)
        mine = [r["cma"] for r in rows if r["source"] == "cma" and (r.get("cma") or {}).get("run") == run_rel]
        best = min((c["objective"] for c in mine if c["ok"] and c["objective"] is not None), default=float("nan"))
        lines.append(f"| `{run_rel}` | {x['name']} | {x['campaign']} | {x['seed']} | {x['budget']} | "
                     f"{len(mine)} | {best:.4f} |")
    (out / "summary.md").write_text(
        "# Directional-sculpt ledger summary (generated; do not hand-edit)\n\n"
        f"Rows {len(rows)} by source: parent {counts['parent']}, lane {counts['lane']}, cma {counts['cma']}.\n\n"
        f"Lane screen ok {n_screen}; production CMA evals ok {n_cma_ok}; gated sweeps {n_sweep}; "
        f"CANDIDATEs {len(cand)}: {cand}\n"
        f"CMA rows joined to a lane gate result: {len(joined)}/{counts['cma']}"
        + (": " + ", ".join(r["row_id"] for r in joined) if joined else "") + "\n\n"
        "Production CMA J is an EPW-8 screen and is never on the lane screen's scale; only gate 2 defines a "
        "CANDIDATE.\n\n"
        "## CMA runs\n\n| run | config | campaign | seed | budget | rows | best J |\n|---|---|---|---|---:|---:|---:|\n"
        + "\n".join(lines) + "\n\n"
        "Rebuild: `.venv\\Scripts\\python.exe -B -m tools.analysis.directional_ledger build` (and `plots`). "
        "While a night is solving, a rebuild adds that run's new rows; re-run it once the night settles.\n",
        encoding="utf-8")
    print(f"ledger: {len(rows)} rows (parent {counts['parent']}, lane {counts['lane']}, cma {counts['cma']}), "
          f"{n_screen} screened, {n_cma_ok} cma ok, {n_sweep} gated sweeps, CANDIDATE {cand}, joined {len(joined)}")
    return rows


# --------------------------------------------------------------------------- plots

COLOR = {"parent": "tab:red", "lane": "tab:blue", "cma": "tab:orange"}


def values(r):
    return (r.get("sweep") or {}).get("values") or {}


def sensitivity(rows, out):
    import matplotlib.pyplot as plt
    cs = coords()
    metrics = [("lane screen dJ (8 kHz screen)", lambda r: (r.get("screen") or {}).get("dJ_vs_parent")),
               ("production CMA J (EPW 8 screen)", lambda r: (r.get("cma") or {}).get("objective")),
               ("sweep G2 gain deg (5.3-7.5k)", lambda r: values(r).get("gain_deg")),
               ("first neck node Hz (None = 12k+)",
                lambda r: (values(r).get("first_node_hz") or 12500.0) if values(r) else None),
               ("max DI 8-10k dB", lambda r: values(r).get("di_max_8_10k"))]
    fig, ax = plt.subplots(len(metrics), len(cs), figsize=(3.2 * len(cs), 2.8 * len(metrics)), squeeze=False)
    for i, (mname, fn) in enumerate(metrics):
        for j in range(len(cs)):
            for src in SOURCES:
                pts = [((r["x"] or [None] * len(cs))[j], fn(r), r.get("study_only"))
                       for r in rows if r["source"] == src]
                pts = [p for p in pts if p[0] is not None and p[1] is not None]
                if pts:
                    ax[i, j].scatter([p[0] for p in pts], [p[1] for p in pts], s=18, c=COLOR[src], label=src,
                                     edgecolors=["black" if p[2] else "none" for p in pts], linewidths=0.6)
            ax[i, j].set_xlabel(f"{cs[j][0]}.{cs[j][1]}", fontsize=7)
            ax[i, j].set_ylabel(mname, fontsize=7)
            ax[i, j].grid(alpha=0.3)
            ax[i, j].tick_params(labelsize=6)
    ax[0, 0].legend(fontsize=6, title="source", title_fontsize=6)
    fig.suptitle("Ledger sensitivity per coordinate, split by source (black edge = D-1 study-only). "
                 "Raw scatter, not partial effects.", fontsize=9)
    fig.tight_layout()
    fig.savefig(Path(out) / "sensitivity.png", dpi=80)
    plt.close(fig)
    return Path(out) / "sensitivity.png"


def convergence(rows, out):
    import matplotlib.pyplot as plt
    runs = sorted({r["cma"]["run"]: r["cma"] for r in rows if r["source"] == "cma" and r.get("cma")}.items())
    if not runs:
        return None
    ncol = min(3, len(runs))
    nrow = (len(runs) + ncol - 1) // ncol
    fig, ax = plt.subplots(nrow, ncol, figsize=(3.6 * ncol, 2.6 * nrow), squeeze=False)
    for k, (run, head) in enumerate(runs):
        pts = sorted((r["cma"]["n"], r["cma"]["objective"]) for r in rows
                     if r["source"] == "cma" and (r.get("cma") or {}).get("run") == run
                     and r["cma"]["ok"] and r["cma"]["objective"] is not None)
        a = ax[k // ncol][k % ncol]
        if pts:
            best, line = float("inf"), []
            for _n, j in pts:
                best = min(best, j)
                line.append(best)
            a.plot([p[0] for p in pts], [p[1] for p in pts], ".", ms=3, color="tab:blue", label="eval J")
            a.plot([p[0] for p in pts], line, "-", lw=1.2, color="tab:red", label="best so far")
        a.set_title(f"{head['name']} (run {run.rsplit('/', 1)[-1]}, campaign {head['campaign']})\n"
                    f"J_best {min((p[1] for p in pts), default=float('nan')):.4f}", fontsize=6)
        a.set_xlabel("evaluation n", fontsize=7)
        a.set_ylabel("production J (EPW 8 screen)", fontsize=7)
        a.grid(alpha=0.3)
        a.tick_params(labelsize=6)
    for k in range(len(runs), nrow * ncol):
        ax[k // ncol][k % ncol].axis("off")
    ax[0][0].legend(fontsize=6)
    fig.suptitle("CMA convergence traces (one panel per production run; not comparable with lane screen J)",
                 fontsize=9)
    fig.tight_layout()
    fig.savefig(Path(out) / "convergence.png", dpi=80)
    plt.close(fig)
    return Path(out) / "convergence.png"


def pareto(rows, out):
    import matplotlib.pyplot as plt
    gated = [r for r in rows if values(r).get("gain_deg") is not None]
    if not gated:
        return None
    node = lambda r: values(r).get("first_node_hz") or 12500.0                        # noqa: E731
    di = lambda r: values(r).get("di_max_8_10k") or float("nan")                      # noqa: E731
    edge = ["black" if r["source"] == "parent" else "none" for r in gated]
    fig, ax = plt.subplots(1, 2, figsize=(11.0, 4.2))
    sc = ax[0].scatter([node(r) for r in gated], [values(r)["gain_deg"] for r in gated], c=[di(r) for r in gated],
                       cmap="viridis", s=26, edgecolors=edge, linewidths=0.6)
    group = {}
    for r in gated:
        group.setdefault(node(r), []).append(r)
    for nx in sorted(group):
        g = group[nx]
        if len(g) > 2:
            gy = float(np.median([values(r)["gain_deg"] for r in g]))
            ax[0].annotate(f"{len(g)} arms, median gain {gy:.1f} deg", (nx, gy), fontsize=6, alpha=0.85,
                           xytext=(6, 0), textcoords="offset points")
        else:
            for r in g:
                ax[0].annotate(r["variant_id"], (nx, values(r)["gain_deg"]), fontsize=5, alpha=0.8,
                               xytext=(3, 3), textcoords="offset points")
    ax[0].axhline(2.0, ls="--", lw=0.8, color="grey")
    ax[0].axvline(10000.0, ls="--", lw=0.8, color="grey")
    ax[0].set_xlabel("first neck node, Hz (12500 = none up to 12 kHz)")
    ax[0].set_ylabel("H gain, 5.3-7.5 kHz, deg")
    ax[0].set_title("H gain vs neck node (G1/G2); colour = max DI 8-10 kHz", fontsize=8)
    fig.colorbar(sc, ax=ax[0], label="DI 8-10k dB")
    sc2 = ax[1].scatter([values(r)["gain_deg"] for r in gated], [di(r) for r in gated], c=[node(r) for r in gated],
                        cmap="plasma", s=26, edgecolors=edge, linewidths=0.6)
    ax[1].axvline(2.0, ls="--", lw=0.8, color="grey")
    ax[1].set_xlabel("H gain, 5.3-7.5 kHz, deg")
    ax[1].set_ylabel("max DI 8-10 kHz, dB")
    ax[1].set_title("H gain vs DI 8-10 kHz (G2/G4); colour = neck node Hz", fontsize=8)
    fig.colorbar(sc2, ax=ax[1], label="first node Hz")
    for a in ax:
        a.grid(alpha=0.3)
    fig.suptitle(f"Pareto view of the {len(gated)} gated rows (dashed = gate thresholds, E6 control included)",
                 fontsize=9)
    fig.tight_layout()
    fig.savefig(Path(out) / "pareto.png", dpi=80)
    plt.close(fig)
    return Path(out) / "pareto.png"


def interactions(rows, out, minimum=6, bins=3):
    """Interaction heatmaps for coordinate pairs with at least `minimum` gated rows.

    Each cell is the median H gain (5.3-7.5 kHz) of the gated rows whose two coordinates fall in it, over a
    `bins` x `bins` grid of the COORDS-normalized coordinates; the cell text gives the row count, because with a
    handful of gated rows an empty or single-row cell is not an interaction estimate.
    """
    import matplotlib.pyplot as plt
    cs, gated = coords(), [r for r in rows if values(r).get("gain_deg") is not None and r.get("x")]
    pairs = [(i, j) for i in range(len(cs)) for j in range(i + 1, len(cs))
             if sum(1 for r in gated if r["x"][i] is not None and r["x"][j] is not None) >= minimum]
    if not pairs:
        return None
    ncol = min(4, len(pairs))
    nrow = (len(pairs) + ncol - 1) // ncol
    fig, ax = plt.subplots(nrow, ncol, figsize=(3.3 * ncol, 2.9 * nrow), squeeze=False)
    edges = np.linspace(0.0, 1.0, bins + 1)
    for k, (i, j) in enumerate(pairs):
        a = ax[k // ncol][k % ncol]
        ui = np.digitize([r["x_unit"][i] for r in gated], edges[1:-1])
        uj = np.digitize([r["x_unit"][j] for r in gated], edges[1:-1])
        g = np.array([values(r)["gain_deg"] for r in gated], dtype=float)
        med = np.full((bins, bins), np.nan)
        cnt = np.zeros((bins, bins), dtype=int)
        for bi in range(bins):
            for bj in range(bins):
                sel = (ui == bi) & (uj == bj)
                cnt[bi, bj] = int(sel.sum())
                if sel.any():
                    med[bi, bj] = float(np.median(g[sel]))
        mesh = a.pcolormesh(edges, edges, med.T, cmap="coolwarm", vmin=-1.0, vmax=7.0, shading="flat")
        for bi in range(bins):
            for bj in range(bins):
                a.text((edges[bi] + edges[bi + 1]) / 2, (edges[bj] + edges[bj + 1]) / 2, str(cnt[bi, bj]),
                       ha="center", va="center", fontsize=6,
                       color="black" if cnt[bi, bj] else "0.55")
        a.set_xlabel(f"{cs[i][0]}.{cs[i][1]} (unit)", fontsize=7)
        a.set_ylabel(f"{cs[j][0]}.{cs[j][1]} (unit)", fontsize=7)
        a.tick_params(labelsize=6)
        a.set_xlim(0, 1)
        a.set_ylim(0, 1)
        fig.colorbar(mesh, ax=a, label="median H gain deg", fraction=0.046)
    for k in range(len(pairs), nrow * ncol):
        ax[k // ncol][k % ncol].axis("off")
    fig.suptitle(f"Interaction heatmaps: pairs with >= {minimum} gated rows ({len(gated)} gated rows total). "
                 "Cell = median H gain 5.3-7.5 kHz, number = rows in the cell.", fontsize=9)
    fig.tight_layout()
    fig.savefig(Path(out) / "interactions.png", dpi=80)
    plt.close(fig)
    return Path(out) / "interactions.png"


def plots(out=OUT):
    import matplotlib
    matplotlib.use("Agg")
    out = Path(out)
    rows = [json.loads(line) for line in (out / "ledger.jsonl").read_text(encoding="utf-8").splitlines()]
    for fn in (sensitivity, convergence, pareto, interactions):
        p = fn(rows, out)
        print(p if p else f"{fn.__name__}: nothing to plot yet")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=("build", "plots"))
    a = ap.parse_args(argv)
    build() if a.action == "build" else plots()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
