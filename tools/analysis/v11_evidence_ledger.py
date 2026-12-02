r"""P0 common V11 evidence ledger: every stored v11 solve, replayed (CPU) against the canonical Home700 V11 brief
and the experimental Home400 A/B product briefs, with physical-solve identity, fidelity and size kept separate.

Handoff: scratch/HORNFAB_SENIOR_V11_RECONCILIATION_HANDOFF_2026-11-30.md, section 5 P0. Additive and read-only on
runs/: nothing is re-solved, no scorer or brief changes, no score identity is created. Scoring goes through the one
sanctioned path, ``hornlab_search.objective.replay.replay_run_dir`` (production v11, unchanged).

Per stored design (``runs/*/designs/<h>`` and ``runs/*/verify/designs/<h>``) the ledger records:

* NATIVE identity: the run's declared brief name + objective version, the registry id from
  ``examples/score_identities.yaml`` (or ``unregistered``), stored J, and LABEL PARITY: the run's RESOLVED target,
  weights, objective block, grid and driver vs the brief file of the same name. A mismatch (the 2026-11-30 home400B
  night1/s97/s98/xc01-02 bug: inline brief B, top-level 80x50 target) marks the native J as belonging to the resolved
  target, not to the label. Old snapshots are never rewritten or relabelled.
* PHYSICAL compatibility with the canonical brief: driver exit radius/angle, source cap, mounting, observation
  (distance, angle count, balloon) and source motion. Incompatible rows are kept with the differing fields as the
  reason and are NOT replayed (a different source is a different physical experiment, not a different score).
* Fidelity: screen vs verify tier, frequency count + grid digest, backend, EPW / rear factor / quadrants, n_dof.
  Rankings are only shown within one (tier, grid) group.
* Replays: canonical V11 acoustic J (+ score parity vs stored J when the resolved target equals the canonical one),
  A and B acoustic J and J_total = J_acoustic + w*(max(0,u-1)/t)^2 against THAT brief's own product box. Replay
  re-uses the stored run's size record, so the size cost is computed here, never taken from the replay terms.
* W/H/D from the solved mesh bbox with the DECLARED symmetry plane (mesh_meta ``result.symmetry_plane``), else the
  stored mesh-measured size record, else a bbox-sign heuristic (labelled); missing dims stay None (never 0) and give
  no J_total.
* Corridor features per brief (onset of the brief's own V/H corridor, waist, pinch), all metric components, physical
  dedup (one row per physical_id; every run that reproduced it is listed), and an evidence grade.

Run (CPU only; safe beside a GPU solve):

    .venv\Scripts\python.exe -B -m tools.analysis.v11_evidence_ledger --out runs/ledgers/v11_common_2026-11-30 \
        --summary docs/evidence/v11_common_ledger_2026-11-30 --workers 4

Launch check for one config (exit 1 on label/target mismatch; legacy exceptions must be named):

    .venv\Scripts\python.exe -B -m tools.analysis.v11_evidence_ledger --check-config PATH
"""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
BRIEF_DIR = ROOT / "examples" / "briefs"
CANON = "examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml"
BRIEF_A = "examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd_home400A_2026-11-30.yaml"
BRIEF_B = "examples/briefs/cd_v11_2026-11-20/room_landscape_80x60_700_hf1440_v11cd_home400B_2026-11-30.yaml"
REGISTRY = ROOT / "examples" / "score_identities.yaml"
LEDGER_SCHEMA = "v11_evidence_ledger_v1"
PARITY_TOL = 1e-9
#: Fields of the resolved config that define the PHYSICAL experiment for cross-brief comparison.
PHYS_FIELDS = ("driver_exit_radius_mm", "driver_exit_angle_deg", "source_cap", "mounting", "distance_m",
               "angle_count", "balloon", "source_motion")


# ------------------------------------------------------------------ pure helpers (unit-tested)

def dims_from_meta(mesh_meta: dict | None, size_record: dict | None) -> tuple[tuple | None, str]:
    """(W, H, D) mm and how it was measured. Never returns zeros for missing data."""
    from hornlab_search.design.size import full_bbox_extents_mm

    res = (mesh_meta or {}).get("result") or {}
    bb = res.get("bbox_m") or ((mesh_meta or {}).get("summary") or {}).get("bbox_m")
    if bb and "symmetry_plane" in res:
        dims = full_bbox_extents_mm(bb, res.get("symmetry_plane"))
        if all(math.isfinite(v) and v > 0 for v in dims):
            return dims, "declared_symmetry"
    sr = size_record or {}
    if sr.get("status") == "mesh_measured":
        dims = tuple(float(sr.get(k) or 0.0) for k in ("width_mm", "height_mm", "depth_mm"))
        if all(math.isfinite(v) and v > 0 for v in dims):
            return dims, "stored_size_record"
    if bb:
        sym = "+".join((["yz"] if bb[0] >= -1e-9 else []) + (["xz"] if bb[1] >= -1e-9 else [])) or None
        dims = full_bbox_extents_mm(bb, sym)
        if all(math.isfinite(v) and v > 0 for v in dims):
            return dims, "bbox_sign_heuristic"
    return None, "missing"


def size_cost(dims, box, soft) -> tuple[float | None, float | None]:
    """(utilization, soft cost) against a product box; (None, None) when dims are unknown."""
    if dims is None or box is None:
        return None, None
    u = max(dims[0] / box[0], dims[1] / box[1], dims[2] / box[2])
    w, t = float(soft.get("weight", 1.0)), float(soft.get("tolerance", 0.05))
    return u, w * (max(0.0, u - 1.0) / t) ** 2


def corridor(target_cov: dict | None, axis: str) -> dict | None:
    """First anchor of a brief's coverage_profile corridor: {hz, min_deg, max_deg, preferred_deg}."""
    rows = ((target_cov or {}).get(axis) or [])
    if not rows:
        return None
    r0 = sorted(rows, key=lambda r: float(r["hz"]))[0]
    return {k: (None if r0.get(k) is None else float(r0[k])) for k in ("hz", "min_deg", "max_deg", "preferred_deg")}


def onset_hz(f, bw, lo, hi):
    """Lowest solved frequency from which the beamwidth stays inside [lo, hi] to the top (None if never)."""
    f, bw = np.asarray(f, float), np.asarray(bw, float)
    ok = (bw >= lo) & (bw <= hi)
    for i in range(len(f)):
        if ok[i:].all():
            return float(f[i])
    return None


def corridor_features(m: dict, cov: dict | None) -> dict:
    """Beamwidth features against THIS brief's corridors (not fixed 50-70 / 60-90 numbers)."""
    f = np.asarray(m["freqs_hz"], float)
    bh, bv = np.asarray(m["bw_h_deg"], float), np.asarray(m["bw_v_deg"], float)
    sel = lambda a, b: (f >= a) & (f <= b)  # noqa: E731
    out = {}
    for ax, bw in (("v", bv), ("h", bh)):
        c = corridor(cov, ax)
        if c is None:
            out[f"{ax}_corridor"] = None
            out[f"{ax}_onset_hz"] = None
            out[f"{ax}_in_corridor_frac_from_anchor"] = None
            continue
        out[f"{ax}_corridor"] = [c["min_deg"], c["max_deg"], c["hz"]]
        out[f"{ax}_onset_hz"] = onset_hz(f, bw, c["min_deg"], c["max_deg"])
        above = f >= c["hz"]
        out[f"{ax}_in_corridor_frac_from_anchor"] = (
            float(((bw[above] >= c["min_deg"]) & (bw[above] <= c["max_deg"])).mean()) if above.any() else None)
    out["h_waist_min_deg_0p7_1p2k"] = float(np.nanmin(bh[sel(700, 1200)])) if sel(700, 1200).any() else None
    vmin = float(np.nanmin(bv[sel(1400, 2000)])) if sel(1400, 2000).any() else None
    vmax = float(np.nanmax(bv[sel(2000, 2700)])) if sel(2000, 2700).any() else None
    out["v_min_1p4_2k"], out["v_max_2_2p7k"] = vmin, vmax
    out["v_pinch_rebound_deg"] = None if vmin is None or vmax is None else vmax - vmin
    out["v_bw_1200"] = float(np.interp(1200, f, bv)) if f.size else None
    return out


def _norm(obj):
    """JSON-stable normal form (floats rounded to 9 digits, ints == floats) for parity comparison."""
    if isinstance(obj, dict):
        return {str(k): _norm(v) for k, v in sorted(obj.items(), key=lambda kv: str(kv[0])) if v is not None}
    if isinstance(obj, (list, tuple)):
        return [_norm(v) for v in obj]
    if isinstance(obj, bool) or obj is None or isinstance(obj, str):
        return obj
    if isinstance(obj, (int, float, np.floating, np.integer)):
        return round(float(obj), 9)
    return str(obj)


def label_parity(resolved: dict, declared: dict | None) -> dict:
    """Compare the RESOLVED scoring inputs of a config with the brief file of the same name.

    ``resolved`` / ``declared``: {target, weights, objective, grid, driver}. Returns
    {"status": "match" | "mismatch" | "brief_file_unresolved", "keys": [...]}.
    """
    if declared is None:
        return {"status": "brief_file_unresolved", "keys": []}
    keys = [k for k in ("target", "weights", "objective", "grid", "driver")
            if _norm(resolved.get(k)) != _norm(declared.get(k))]
    return {"status": "mismatch" if keys else "match", "keys": keys}


def phys_key(cfg_view: dict) -> dict:
    return {k: cfg_view.get(k) for k in PHYS_FIELDS}


def phys_diff(a: dict, ref: dict) -> list[str]:
    return [k for k in PHYS_FIELDS if _norm(a.get(k)) != _norm(ref.get(k))]


def evidence_grade(row: dict) -> str:
    """E1 verify+exact+compatible+declared dims; E2 screen exact compatible label-match; E3 exact but caveated
    (label mismatch, heuristic/missing dims, parity fail); E4 not replayed/incomplete/incompatible."""
    can = row.get("canonical") or {}
    if row.get("compat_status") != "compatible" or can.get("status") != "exact_complete":
        return "E4"
    caveat = (row.get("native", {}).get("label_parity", {}).get("status") != "match"
              or row.get("dims_source") != "declared_symmetry"
              or can.get("parity") == "fail")
    if caveat:
        return "E3"
    return "E1" if row.get("fidelity", {}).get("tier") == "verify" else "E2"


def grid_digest(freqs) -> str:
    return hashlib.sha256(json.dumps([round(float(x), 3) for x in freqs]).encode()).hexdigest()[:10]


# ------------------------------------------------------------------ brief / registry resolution

def brief_index() -> dict[str, Path]:
    """name -> brief file. A name defined by two files is recorded as ambiguous (value None)."""
    idx: dict[str, Path | None] = {}
    for p in sorted(BRIEF_DIR.rglob("*.yaml")):
        try:
            raw = yaml.safe_load(p.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        if isinstance(raw, dict) and isinstance(raw.get("name"), str) and "target" in raw:
            idx[raw["name"]] = None if raw["name"] in idx else p
    return idx


def registry_lookup() -> dict[tuple[str, int], str]:
    raw = yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))
    return {(i["brief"], int(i["objective_version"])): i["id"] for i in raw.get("identities", [])}


def _target_norm(t: dict | None):
    """Target in the scorer's parsed form (defaults filled), so raw-vs-parsed spellings compare equal."""
    if not isinstance(t, dict):
        return t
    from hornlab_search.targets.spec import Target
    try:
        return dataclasses.asdict(Target.from_dict(dict(t)))
    except Exception:  # noqa: BLE001 - compare raw
        return t


def _obj_norm(block: dict | None):
    """Objective block in the scorer's own parsed form (shorthand like ``ripple_region: preferred_edge`` and its
    expanded dict compare equal); unparseable blocks fall back to the raw dict."""
    if not isinstance(block, dict):
        return block
    from hornlab_search.objective.replay import _params_from_block
    try:
        p = _params_from_block(int(block.get("version", 1)), block)
    except Exception:  # noqa: BLE001 - compare raw
        return block
    if p is None:
        return block
    return dataclasses.asdict(p) if dataclasses.is_dataclass(p) else repr(p)


def declared_view(brief_path: Path | None) -> dict | None:
    if brief_path is None:
        return None
    from hornlab_search.config import load_brief
    raw = load_brief(brief_path)
    return {"target": _target_norm(raw.get("target")), "weights": raw.get("weights"),
            "objective": _obj_norm(raw.get("objective") if isinstance(raw.get("objective"), dict) else None),
            "grid": raw.get("grid"), "driver": raw.get("driver")}


def resolved_view(cfg) -> dict:
    b = cfg.brief or {}
    drv = b.get("driver") or {}
    obj = dict(cfg.objective_params) if cfg.objective_params is not None else (
        b.get("objective") if isinstance(b.get("objective"), dict) else None)
    return {"target": _target_norm(cfg.target_raw), "weights": cfg.weights, "objective": _obj_norm(obj), "grid": cfg.grid, "driver": drv or None,
            "driver_exit_radius_mm": drv.get("exit_radius_mm"), "driver_exit_angle_deg": drv.get("exit_angle_deg"),
            "source_cap": (b.get("source") or {}).get("cap"),
            "mounting": None if cfg.mounting is None else json.dumps(cfg.mounting, sort_keys=True, default=str),
            "distance_m": cfg.solve.distance_m, "angle_count": cfg.solve.angle_count, "balloon": cfg.solve.balloon,
            "source_motion": cfg.solve.source_motion}


def check_config(path, legacy_exception: str | None = None) -> int:
    """Launch-time label/target parity check (CPU, no solve). 0 = match or named exception, 1 = mismatch."""
    from hornlab_search.config import load_config
    cfg = load_config(path)
    name = (cfg.brief or {}).get("name")
    idx = brief_index()
    par = label_parity(resolved_view(cfg), declared_view(idx.get(name)))
    print(json.dumps({"config": str(path), "brief": name, "objective_version": cfg.objective_version, **par,
                      "legacy_exception": legacy_exception}))
    if par["status"] == "match":
        return 0
    if legacy_exception:
        print(f"LEGACY EXCEPTION recorded: {legacy_exception}", file=sys.stderr)
        return 0
    print(f"REFUSE: resolved {par['keys']} differ from brief file {idx.get(name)}; the native J would belong to the "
          "resolved target, not to the label. Fix the config or pass --legacy-exception REASON.", file=sys.stderr)
    return 1


# ------------------------------------------------------------------ per-run worker

def _load_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _brief_ctx(path: str):
    from hornlab_search.objective.replay import load_brief_context
    b = load_brief_context(ROOT / path)
    env = b.raw.get("envelope") or {}
    box = None
    if all(k in env for k in ("max_mouth_w_mm", "max_mouth_h_mm", "max_depth_mm")):
        box = (float(env["max_mouth_w_mm"]), float(env["max_mouth_h_mm"]), float(env["max_depth_mm"]))
    soft = env.get("soft_penalty") or {"weight": 1.0, "tolerance": 0.05}
    return b, box, soft, env.get("max_utilization")


def process_run(cfg_path: str, ref_phys: dict, briefs: dict, idx: dict, reg: dict) -> list[dict]:
    from hornlab_search.config import load_config
    from hornlab_search.objective.replay import replay_run_dir

    cfg_path = Path(cfg_path)
    run = cfg_path.parent
    rel = run.relative_to(ROOT).as_posix()
    ddirs = [(d, "screen") for d in sorted((run / "designs").glob("*")) if d.is_dir()]
    ddirs += [(d, "verify") for d in sorted((run / "verify" / "designs").glob("*")) if d.is_dir()]
    if not ddirs:
        return []
    try:
        cfg = load_config(cfg_path)
    except Exception as exc:  # noqa: BLE001 - recorded, not hidden
        return [{"run": rel, "design_hash": d.name, "row_status": "config_unloadable",
                 "reason": f"{type(exc).__name__}: {exc}"[:240]} for d, _ in ddirs]
    rv = resolved_view(cfg)
    bname = (cfg.brief or {}).get("name")
    native = {"brief": bname, "config_name": cfg.name, "objective_version": int(cfg.objective_version),
              "score_identity": reg.get((bname, int(cfg.objective_version)), "unregistered"),
              "label_parity": label_parity(rv, declared_view(idx.get(bname))),
              "resolved_target_digest": hashlib.sha256(json.dumps(_norm(rv["target"])).encode()).hexdigest()[:12]}
    pdiff = phys_diff(phys_key(rv), ref_phys)
    gen = cfg.generator or {}
    rows_type = ((gen.get("rows") or {}).get("type") if isinstance(gen.get("rows"), dict) else None)
    fam = rows_type or gen.get("name") or cfg.family
    canon_view = declared_view(ROOT / briefs["canonical"][0].source_path)  # ROOT / absolute -> absolute
    canon_inputs = {k: _norm(canon_view[k]) for k in ("target", "weights", "objective")}
    out = []
    for ddir, tier in ddirs:
        h = ddir.name
        row = {"schema": LEDGER_SCHEMA, "run": rel, "design_hash": h, "family": fam, "native": dict(native),
               "phys": phys_key(rv)}
        st = _load_json(ddir / "status.json") or {}
        row["native"]["stored_j"] = (st.get("terms") or {}).get("total", st.get("objective"))
        row["native"]["stored_j_acoustic"] = (st.get("terms") or {}).get("J_acoustic")
        row["native"]["ok"] = st.get("ok")
        mm = _load_json(ddir / "mesh_meta.json")
        dims, dsrc = dims_from_meta(mm, st.get("size_feasibility"))
        row["dims_mm"] = None if dims is None else [round(v, 2) for v in dims]
        row["dims_source"] = dsrc
        res = (mm or {}).get("result") or {}
        # A run launched with --mode verify keeps its designs under designs/, so the stored solve mode decides the tier.
        tier = "verify" if (tier == "verify" or st.get("mode") == "verify") else "screen"
        row["fidelity"] = {"tier": tier, "mode": st.get("mode"), "epw": cfg.mesh.epw,
                           "rear_res_factor": cfg.mesh.rear_res_factor, "quadrants": res.get("quadrants"),
                           "symmetry_plane": res.get("symmetry_plane"), "backend": cfg.solve.backend,
                           "n_triangles": res.get("n_triangles"), "res_mm": res.get("res_mm")}
        if not (ddir / "response.npz").exists() or not (ddir / "metrics.json").exists():
            row.update(compat_status="no_stored_response", row_status="not_replayed",
                       reason="response.npz or metrics.json missing")
            row["grade"] = "E4"
            out.append(row)
            continue
        if pdiff:
            row.update(compat_status="incompatible", row_status="not_replayed",
                       reason="physical setup differs from canonical: " + ", ".join(
                           f"{k}={row['phys'].get(k)!r} (ref {ref_phys.get(k)!r})" for k in pdiff))
            row["grade"] = "E4"
            out.append(row)
            continue
        row["compat_status"] = "compatible"
        m = _load_json(ddir / "metrics.json") or {}
        if m.get("freqs_hz"):
            row["fidelity"].update(n_freqs=len(m["freqs_hz"]), grid=grid_digest(m["freqs_hz"]),
                                   f_lo=float(m["freqs_hz"][0]), f_hi=float(m["freqs_hz"][-1]),
                                   di_source=m.get("di_source"))
        for key, (brief, box, soft, cap) in briefs.items():
            try:
                r = replay_run_dir(run, h, brief=brief).to_dict()
            except Exception as exc:  # noqa: BLE001
                row[key] = {"status": "error", "reason": f"{type(exc).__name__}: {exc}"[:240]}
                continue
            t = r.get("terms") or {}
            jac = t.get("J_acoustic", r.get("j"))
            rec = {"status": r["status"], "reasons": r["reasons"], "j_acoustic": jac, "score_id": r["score_id"]}
            if key == "canonical":
                row["physical_id"] = r["physical_id"]
                row["metric_id"] = r["metric_id"]
                rec["terms"] = {k: t.get(k) for k in (
                    "cov_profile", "load", "flat", "flat_cv", "rip", "dislope", "di_roughness", "diag", "distd",
                    "hf_floor", "constancy", "penalty", "cd_lw", "cd_di_std", "cd_nacc", "offaxis_smooth",
                    "cd_omega_2pi", "lfp20_hz", "lfp50_hz", "f11_hz", "oa_excess_raw", "n_nan", "n_in_band")}
                # Parity is only defined when the run's RESOLVED scoring inputs (target, weights, objective block)
                # are the canonical ones; same target + different CD block is a different score, not a parity fail.
                same = {k: _norm(rv[k]) == canon_inputs[k] for k in canon_inputs}
                sj = row["native"]["stored_j_acoustic"]
                if sj is None:
                    sj = row["native"]["stored_j"]
                if not same["target"]:
                    rec["parity"] = "n/a_target_differs"
                elif not (same["weights"] and same["objective"]):
                    rec["parity"] = "n/a_score_inputs_differ"
                elif jac is None or sj is None or r["status"] != "exact_complete":
                    rec["parity"] = "n/a_incomplete"
                else:
                    rec["parity_delta"] = float(jac) - float(sj)
                    rec["parity"] = "pass" if abs(rec["parity_delta"]) <= PARITY_TOL * max(1.0, abs(sj)) else "fail"
            else:
                u, c = size_cost(dims, box, soft)
                rec.update(size_utilization=u, size_cost=c,
                           j_total=None if (c is None or jac is None) else float(jac) + c,
                           over_ceiling=None if (u is None or cap is None) else bool(u > float(cap) + 1e-9))
            rec["features"] = corridor_features(m, brief.raw["target"].get("coverage_profile")) if m.get(
                "freqs_hz") else None
            row[key] = rec
        row["row_status"] = "replayed"
        row["grade"] = evidence_grade(row)
        out.append(row)
    return out


# ------------------------------------------------------------------ discovery, dedup, report

def discover(min_version: int = 11) -> list[Path]:
    import re
    cfgs = sorted(ROOT.glob("runs/*/config.yaml")) + sorted(ROOT.glob("runs/*/runs/*/config.yaml"))
    keep = []
    for c in cfgs:
        txt = c.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"v1[1-9]", txt) or re.search(r"^\s+version:\s*1[1-9]\b", txt, re.M):
            keep.append(c)
    return keep


def reference_phys(canon_path: str, cfgs: list[Path]) -> tuple[dict, dict]:
    """Canonical physical setup: the brief's driver/source + the MODAL solve setup of runs natively on that brief."""
    from collections import Counter

    from hornlab_search.config import load_config
    canon = yaml.safe_load((ROOT / canon_path).read_text())
    seen: Counter = Counter()
    for c in cfgs:
        txt = c.read_text(encoding="utf-8", errors="ignore")
        if f"name: {canon['name']}\n" not in txt:
            continue
        try:
            cfg = load_config(c)
        except Exception:  # noqa: BLE001
            continue
        if (cfg.brief or {}).get("name") != canon["name"]:
            continue
        seen[json.dumps(_norm(phys_key(resolved_view(cfg))), sort_keys=True)] += 1
    if not seen:
        raise SystemExit("no native canonical runs found to define the reference physical setup")
    top, n = seen.most_common(1)[0]
    ref = json.loads(top)
    ref = {k: ref.get(k) for k in PHYS_FIELDS}
    assert _norm(ref["driver_exit_radius_mm"]) == _norm(canon["driver"]["exit_radius_mm"])
    return ref, {"modal_count": n, "n_canonical_native_runs": sum(seen.values()),
                 "variants": {k: v for k, v in seen.most_common()}}


def dedupe(rows: list[dict]) -> list[dict]:
    """One row per physical solve (physical_id); rows without one (not replayed) dedupe on (run, hash)."""
    by: dict[str, dict] = {}
    for r in rows:
        key = r.get("physical_id") or f"{r['run']}::{r['design_hash']}"
        if key in by:
            by[key].setdefault("also_in", []).append({"run": r["run"], "design_hash": r["design_hash"],
                                                      "brief": r.get("native", {}).get("brief")})
        else:
            by[key] = r
    return list(by.values())


def _f(v, n=3):
    return "-" if v is None else (f"{v:.{n}f}" if isinstance(v, float) else str(v))


def write_summary(rows: list[dict], meta: dict, out: Path, top: int = 30) -> None:
    from collections import Counter, defaultdict
    out.mkdir(parents=True, exist_ok=True)
    (out / "meta.json").write_text(json.dumps(meta, indent=1, default=str))
    L = [f"# Common V11 evidence ledger ({meta['generated']})", "",
         "Generated by `tools/analysis/v11_evidence_ledger.py` (P0 of scratch/HORNFAB_SENIOR_V11_RECONCILIATION_HANDOFF"
         "_2026-11-30.md). CPU replay of STORED solves; no new solves, production v11 scorer unchanged. Canonical = "
         "original Home700 V11 (`room_landscape_80x50_700_hf1440_v11cd`, acoustic J). A/B = experimental Home400 "
         "product briefs, J_total = J_acoustic + size cost vs THAT brief's 400x340x250 box. J is ranked only inside one "
         "(brief, fidelity tier, frequency grid) group. Screen results are not converged-mesh results.", "",
         f"Full ledger (not committed, large): `{meta['ledger_path']}` ({meta['n_rows_raw']} raw rows, "
         f"{meta['n_rows_dedup']} after physical-solve dedup).", "",
         "## Row accounting", ""]
    cnt = Counter((r.get("row_status"), r.get("compat_status")) for r in rows)
    L += ["| row status | compat | n |", "|---|---|---:|"] + [f"| {a} | {b} | {n} |" for (a, b), n in sorted(
        cnt.items(), key=lambda kv: -kv[1])]
    inc = Counter(r.get("reason", "").split(": ", 1)[-1][:150] for r in rows if r.get("compat_status") == "incompatible")
    L += ["", "### Incompatible physical setups (kept, not replayed)", "", "| n | differing fields |", "|---:|---|"]
    L += [f"| {n} | {k} |" for k, n in inc.most_common(12)]
    g = Counter(r.get("grade") for r in rows)
    L += ["", "Evidence grades: " + ", ".join(f"{k} {g[k]}" for k in sorted(g, key=str)) +
          " (E1 verify exact compatible; E2 screen exact, label match, declared-symmetry dims; E3 exact with caveat; "
          "E4 not replayed).", ""]
    # label parity / corrected cohorts
    mis = defaultdict(list)
    for r in rows:
        lp = r.get("native", {}).get("label_parity", {})
        if lp.get("status") not in (None, "match"):
            mis[(r["native"]["brief"], lp["status"], ",".join(lp.get("keys", [])))].append(r)
    L += ["## Native label parity (resolved config vs brief file of the same name)", "",
          "A mismatch means the stored native J belongs to the RESOLVED target, not to the label; old snapshots are not "
          "rewritten. Briefs edited after a run also show here (historical drift), so a mismatch is a flag to inspect, "
          "not proof of a bug.", "", "| brief label | status | differing | rows | runs (first 4) |", "|---|---|---|---:|---|"]
    for (b, s, k), rs in sorted(mis.items(), key=lambda kv: -len(kv[1])):
        runs = sorted({x["run"].split("/")[1] for x in rs})
        L.append(f"| {b} | {s} | {k} | {len(rs)} | {', '.join(runs[:4])}{' ...' if len(runs) > 4 else ''} |")
    par = Counter((r.get("canonical") or {}).get("parity") for r in rows if r.get("canonical"))
    L += ["", "Canonical score parity (replay J vs stored J where the resolved target, weights and objective block ARE canonical): " +
          ", ".join(f"{k} {v}" for k, v in par.items()), ""]
    fails = [r for r in rows if (r.get("canonical") or {}).get("parity") == "fail"]
    if fails:
        L += ["| run | hash | stored | replay | delta |", "|---|---|---:|---:|---:|"]
        for r in sorted(fails, key=lambda r: -abs(r["canonical"]["parity_delta"]))[:20]:
            L.append(f"| {r['run']} | {r['design_hash']} | {_f(r['native']['stored_j_acoustic'] or r['native']['stored_j'], 4)}"
                     f" | {_f(r['canonical']['j_acoustic'], 4)} | {r['canonical']['parity_delta']:+.2e} |")
        L.append("")

    def groups(key):
        gs = defaultdict(list)
        for r in rows:
            rec = r.get(key) or {}
            if r.get("compat_status") == "compatible" and rec.get("status") == "exact_complete":
                fd = r["fidelity"]
                gs[(fd["tier"], fd.get("n_freqs"), fd.get("grid"))].append(r)
        return gs

    def row_line(r, key):
        rec, d = r[key], r.get("dims_mm")
        fe = rec.get("features") or {}
        dims = "-" if d is None else f"{d[0]:.0f}x{d[1]:.0f}x{d[2]:.0f}"
        size = "" if key == "canonical" else f" {_f(rec.get('size_utilization'))} | {_f(rec.get('size_cost'))} | {_f(rec.get('j_total'))} |"
        return (f"| {rec['j_acoustic']:.4f} |{size} {dims} ({r['dims_source'][:8]}) | {_f(fe.get('v_onset_hz'), 0)} | "
                f"{_f(fe.get('h_waist_min_deg_0p7_1p2k'), 0)} | {_f((r['canonical'].get('terms') or {}).get('load'))} | "
                f"{_f(r['fidelity'].get('epw'), 0)}/{_f(r['fidelity'].get('rear_res_factor'), 1)} | "
                f"{r['grade']} | {r['native']['brief']} | {r['native']['label_parity']['status']} | {r['family']} | "
                f"{r['native']['config_name']} | {r['design_hash']} | {r['physical_id'][:10]} |")

    for key, title in (("canonical", "Canonical Home700 V11 (acoustic J; size-free)"),
                       ("brief_a", "Home400 A (product study; J_total = J_ac + size vs 400x340x250)"),
                       ("brief_b", "Home400 B (product study; J_total = J_ac + size vs 400x340x250)")):
        L += ["", f"## {title}", ""]
        for (tier, nf, gd), rs in sorted(groups(key).items(), key=lambda kv: (kv[0][0] != "screen", -len(kv[1]))):
            sk = (lambda r: r[key]["j_acoustic"]) if key == "canonical" else (
                lambda r: (r[key]["j_total"] is None, r[key]["j_total"] if r[key]["j_total"] is not None else 1e9))
            rs = sorted(rs, key=sk)
            L += [f"### tier {tier}, {nf} freqs, grid {gd}: {len(rs)} physical solves (top {min(top, len(rs))})", ""]
            hdr = "| J_ac |" + ("" if key == "canonical" else " u | size cost | J_total |")
            L += [hdr + " W x H x D mm (dims src) | V onset | H waist | load | EPW/rear | grade | native brief | label | family | "
                        "config | hash | physical_id |",
                  "|" + "---|" * (hdr.count("|") - 1 + 12)]
            L += [row_line(r, key) for r in rs[:top]]
            L.append("")
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")


#: Handoff (2026-11-30) leaders and reference families; label -> design hash. Display only, not a ranking.
LEADERS = {"q10 (R-OSSE, size-increased)": "884b10da3d16", "q03": "6ca546702670", "mrnp01 (H-only RX parent)": "34c1edbce8ec",
           "FAV-010 v2p control": "156146b3da90", "v02 (acoustic-only)": "b71e5f7aeb9b", "v01": "98dae9aca35a",
           "w08": "656d9f86e496", "v04": "5c54310f27b4", "y02": "8596e4472485", "v03": "4e895c84c00b",
           "s98 control": "0af34bfddc64", "z04": "97d3bc05ddd7", "OSSE ext throat": "ec561c920d47",
           "OSSE rollback": "5987a94e99c0", "FAV-001 Crowe": "4140768780f0", "directional V2": "cd7a1a1617d7",
           "Klangfilm-Lame": "0e2cd51de51c", "directional V4": "48c97d108a59", "directional V5": "cfb8969d7422",
           "E6 parent": "64d805b58ad1"}


def leaders_table(ledger: Path, out: Path) -> None:
    """Portable table: every stored physical solve of the LEADERS hashes, with identities and source paths."""
    rows = [json.loads(x) for x in ledger.read_text(encoding="utf-8").splitlines() if x.strip()]
    L = ["# Leaders across the common V11 ledger (one line per stored physical solve)", "",
         f"Source: `{ledger.relative_to(ROOT).as_posix() if ledger.is_relative_to(ROOT) else ledger}` (sha256 "
         f"{hashlib.sha256(ledger.read_bytes()).hexdigest()[:16]}); regenerate with `python -m "
         "tools.analysis.v11_evidence_ledger --leaders LEDGER --summary DIR`. Canonical = Home700 V11 acoustic J (size-free). "
         "A/B J_total = J_ac + size cost vs 400x340x250. Screen 18-freq unless stated; J gaps below the same-design "
         "mesh-tier spread are not resolved. Native J is the run's own identity; `label` = resolved-vs-brief-file parity.", "",
         "| label | hash | V11 J_ac | A J_ac | A J_total | B J_ac | B J_total | W x H x D mm | EPW/rear | nf | native brief "
         "| native J | label | grade | run | physical_id |", "|" + "---|" * 16]
    for lab, h in LEADERS.items():
        for r in sorted([r for r in rows if r["design_hash"] == h and r.get("row_status") == "replayed"],
                        key=lambda r: (r["fidelity"].get("epw") or 0, r["run"])):
            c, a, b, f, d = r["canonical"], r["brief_a"], r["brief_b"], r["fidelity"], r.get("dims_mm")
            L.append(f"| {lab} | {h} | {_f(c.get('j_acoustic'), 4)} | {_f(a.get('j_acoustic'), 4)} | "
                     f"{_f(a.get('j_total'), 4)} | {_f(b.get('j_acoustic'), 4)} | {_f(b.get('j_total'), 4)} | "
                     f"{'-' if d is None else f'{d[0]:.1f} x {d[1]:.1f} x {d[2]:.1f}'} | {_f(f.get('epw'), 0)}/"
                     f"{_f(f.get('rear_res_factor'), 1)} | {f.get('n_freqs')} | {r['native']['brief']} | "
                     f"{_f(r['native'].get('stored_j'), 4)} | {r['native']['label_parity']['status']} | {r['grade']} | "
                     f"`{r['run']}` | {r['physical_id'][:12]} |")
    out.mkdir(parents=True, exist_ok=True)
    (out / "leaders.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=ROOT / "runs" / "ledgers" / "v11_common_2026-11-30")
    ap.add_argument("--summary", type=Path, default=None, help="small committed tables (summary.md, meta.json)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit-runs", type=int, default=0, help="debug: first N runs only")
    ap.add_argument("--run-glob", default=None, help="debug: only runs whose dir name contains this")
    ap.add_argument("--canonical", default=CANON)
    ap.add_argument("--brief-a", default=BRIEF_A)
    ap.add_argument("--brief-b", default=BRIEF_B)
    ap.add_argument("--check-config", default=None)
    ap.add_argument("--legacy-exception", default=None)
    ap.add_argument("--leaders", type=Path, default=None, help="write leaders.md from an existing ledger.jsonl")
    a = ap.parse_args(argv)
    if a.leaders:
        leaders_table(a.leaders, a.summary or a.leaders.parent)
        return 0
    if a.check_config:
        return check_config(a.check_config, a.legacy_exception)
    t0 = time.time()
    cfgs = discover()
    ref, refmeta = reference_phys(a.canonical, cfgs)
    if a.run_glob:
        cfgs = [c for c in cfgs if a.run_glob in c.parent.as_posix()]
    if a.limit_runs:
        cfgs = cfgs[: a.limit_runs]
    idx = {k: v for k, v in brief_index().items()}
    reg = registry_lookup()
    paths = {"canonical": a.canonical, "brief_a": a.brief_a, "brief_b": a.brief_b}
    rows: list[dict] = []
    errors = []
    with ProcessPoolExecutor(max_workers=a.workers, initializer=_init_worker, initargs=(paths,)) as ex:
        futs = {ex.submit(_worker, str(c), ref, idx, reg): c for c in cfgs}
        for i, fu in enumerate(as_completed(futs), 1):
            try:
                rows.extend(fu.result())
            except Exception as exc:  # noqa: BLE001
                errors.append({"config": futs[fu].relative_to(ROOT).as_posix(), "error": f"{type(exc).__name__}: {exc}"[:300]})
            if i % 50 == 0:
                print(f"{i}/{len(cfgs)} runs, {len(rows)} rows, {time.time() - t0:.0f}s", flush=True)
    rows = [r for r in rows if r.get("native", {}).get("objective_version", 11) >= 11 or r.get("row_status") ==
            "config_unloadable"]
    ded = dedupe(rows)
    a.out.mkdir(parents=True, exist_ok=True)
    with (a.out / "ledger.jsonl").open("w", encoding="utf-8") as fh:
        for r in ded:
            fh.write(json.dumps(r, default=str) + "\n")
    meta = {"schema": LEDGER_SCHEMA, "generated": time.strftime("%Y-%m-%d %H:%M"), "seconds": round(time.time() - t0),
            "briefs": {k: {"path": v, "sha256": hashlib.sha256((ROOT / v).read_bytes()).hexdigest()}
                       for k, v in paths.items()},
            "reference_physical_setup": ref, "reference_physical_meta": refmeta, "n_configs": len(cfgs),
            "n_rows_raw": len(rows), "n_rows_dedup": len(ded), "worker_errors": errors,
            "ledger_path": (a.out / "ledger.jsonl").relative_to(ROOT).as_posix() if a.out.is_relative_to(ROOT) else str(a.out),
            "parity_tol_rel": PARITY_TOL, "note": "read-only replay; no solves; production v11 scorer unchanged"}
    (a.out / "meta.json").write_text(json.dumps(meta, indent=1, default=str))
    write_summary(ded, meta, a.summary or a.out)
    print(json.dumps({k: meta[k] for k in ("n_configs", "n_rows_raw", "n_rows_dedup", "seconds")} |
                     {"worker_errors": len(errors)}))
    return 0


_BRIEFS = None


def _init_worker(paths):
    global _BRIEFS
    _BRIEFS = {k: _brief_ctx(v) for k, v in paths.items()}


def _worker(cfg, ref, idx, reg):
    return process_run(cfg, ref, _BRIEFS, idx, reg)


if __name__ == "__main__":
    raise SystemExit(main())
