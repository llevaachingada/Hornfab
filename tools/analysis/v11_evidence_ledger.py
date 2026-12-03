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

Comparison column for a cohort with no native runs (e.g. an experimental 2 m profile), 2026-12-02 hardening:

    .venv\Scripts\python.exe -B -m tools.analysis.v11_evidence_ledger --cohort-spec COHORT.json --out DIR

2026-12-02 hardening (07_SENIOR_HARDENING_AND_PILOT_PROTOCOL.md H01-H04), all additive fields:

* H02 each row records the ACTUAL replayed artifact (``artifact``, ``artifact_mode`` screen|verify|
  nested_verify, ``response_sha256``); ``process_run`` enumerates the design dirs itself and passes
  the explicit path to ``replay.replay_run_dir`` instead of letting a hash-only selector prefer
  ``designs/``.
* H03 ``comparison_id`` is derived from the run's full effective SCORING contract (objective version,
  objective block/options, weights, target, grid, envelope policy id, metric/score code versions) —
  never from a brief name and never from inert physical input (the brief ``driver`` block is measured
  inert for a v9/v10/v11 score). ``stratum_id`` carries the physical setup instead (distance, angles,
  balloon, mounting, source motion, driver pin, source cap): it labels comparability and never enters
  a score identity. ``score_id`` stays the replay identity. ``dedupe`` keys on the response digest
  (plus tier for rows without one), keeps every occurrence as an alias record, never merges conflicting
  response variants, and chooses the representative by a fixed rule, so worker completion order cannot
  change the ledger.
* H01 ``--cohort-spec PATH`` (JSON, ``PHYS_FIELDS`` + optional name/note) states a comparison cohort
  explicitly; it is validated and checked against observed setups. Absent, the historical modal
  derivation is unchanged.
* H04 the new canonical column is replayed with ``regenerate_metrics=True`` explicitly and every row
  records ``metric_source``.
* ``--include-other-native-versions`` (default OFF) also replays and carries runs whose native
  objective version is older but supported (R-OSSE v1, ICW v3, ...): the discovery text pre-filter is
  skipped (it hides those configs entirely), rows are marked ``native_status="replayed_other_native"``,
  ``score_scope="comparison_only"`` and ``compat_status="replayed_other_native"`` so the replayed J is
  never read as a native score.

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
    (label mismatch, heuristic/missing dims, parity fail, other-native replay); E4 not replayed/incomplete/incompatible."""
    can = row.get("canonical") or {}
    if row.get("compat_status") not in ("compatible", "replayed_other_native") \
            or can.get("status") != "exact_complete":
        return "E4"
    caveat = (row.get("native", {}).get("label_parity", {}).get("status") != "match"
              or row.get("dims_source") != "declared_symmetry"
              or can.get("parity") == "fail"
              or row.get("compat_status") == "replayed_other_native")
    if caveat:
        return "E3"
    return "E1" if row.get("fidelity", {}).get("tier") == "verify" else "E2"


def grid_digest(freqs) -> str:
    return hashlib.sha256(json.dumps([round(float(x), 3) for x in freqs]).encode()).hexdigest()[:10]


def file_sha256(path) -> str | None:
    """Raw byte digest of one stored file (None when it is absent/unreadable)."""
    p = Path(path)
    h = hashlib.sha256()
    try:
        with p.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
    except OSError:
        return None
    return h.hexdigest()


def _rel_path(p) -> str:
    p = Path(p)
    try:
        return p.resolve().relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return str(p)


def artifact_records(run, ddir, mode: str) -> dict:
    """H02 artifact identity of ONE enumerated design directory (the bytes actually replayed)."""
    return {"artifact": _rel_path(ddir), "artifact_mode": mode,
            "response_sha256": file_sha256(Path(ddir) / "response.npz")}


def enumerate_artifacts(run) -> list[tuple[Path, str]]:
    """Every stored artifact of a run with its mode: designs/ is screen or verify (by stored solve
    mode), verify/designs/ is nested_verify. Order is deterministic (designs/ first, then nested)."""
    run = Path(run)
    out: list[tuple[Path, str]] = []
    designs = run / "designs"
    if designs.is_dir():
        for d in sorted(designs.glob("*")):
            if d.is_dir():
                st = _load_json(d / "status.json") or {}
                out.append((d, "verify" if st.get("mode") == "verify" else "screen"))
    vdesigns = run / "verify" / "designs"
    if vdesigns.is_dir():
        for d in sorted(vdesigns.glob("*")):
            if d.is_dir():
                out.append((d, "nested_verify"))
    return out


def incompat_reason(diff: list[str], phys: dict, ref: dict, label: str = "canonical") -> str:
    return f"physical setup differs from {label}: " + ", ".join(
        f"{k}={phys.get(k)!r} (ref {ref.get(k)!r})" for k in diff)


def phys_compat(phys: dict, ref: dict, label: str = "canonical") -> tuple[str, str | None]:
    """(compatible|incompatible, reason). The distance is never overridden to force a row through."""
    diff = phys_diff(phys, ref)
    if not diff:
        return "compatible", None
    return "incompatible", incompat_reason(diff, phys, ref, label)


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


#: Target keys surfaced from the brief's ``driver`` block: a physical input, not a scoring input.
#: Only the v7/v8 objectives actually read the driver-exit radius (driver-exit cross-mode); the
#: v9/v10/v11 scored path is measured inert under a driver change (2026-12-02, parent probe:
#: identical j and metric_id, different score_id). It is therefore kept in the contract only for the
#: versions whose score can move with it, and always recorded in the stratum identity.
_DRIVER_SURFACED_TARGET_KEYS = ("driver_exit_radius_mm",)
_DRIVER_SCORED_VERSIONS = (7, 8)


def _scoring_target(target_norm: dict | None, version: int) -> dict | None:
    """Target as a scoring input: driver-surfaced keys dropped where the scorer cannot read them."""
    if not isinstance(target_norm, dict) or version in _DRIVER_SCORED_VERSIONS:
        return target_norm
    return {k: v for k, v in target_norm.items() if k not in _DRIVER_SURFACED_TARGET_KEYS}


def comparison_identity(cfg) -> tuple[str | None, str, list[str]]:
    """Derived comparison identity of a run: ONLY what can change its score.

    Historical rows carry no comparison identity when the run recorded no native brief (272 tiers);
    hashing the brief *name* there would be a guess. So the identity is derived from the effective
    contract the stored native score actually used: objective version, parsed objective block/options,
    weights, target/coverage/band, frequency grid, envelope/size-adapter policy id, and the metric and
    score implementation versions. Brief ``driver``/``source`` blocks and the driver-surfaced target
    key are PHYSICAL (see :func:`stratum_identity`): they are not hashed here, because a driver change
    does not move a v9/v10/v11 score. Missing pieces make the identity ``unresolved`` with reasons
    instead of a fabricated digest. This is a NEW field; the registry ``score_id`` stays immutable.

    Returns ``(comparison_id, status, reasons)`` with status ``native_brief`` (the resolved config
    carries a named brief), ``resolved_inline`` (a fully resolved inline contract) or ``unresolved``.
    """
    if not isinstance(getattr(cfg, "target_raw", None), dict) or not cfg.target_raw:
        return None, "unresolved", ["no_target"]
    reasons: list[str] = []
    weights = getattr(cfg, "weights", None)
    if not isinstance(weights, dict) or not weights:
        reasons.append("no_weights")
    try:
        version = int(getattr(cfg, "objective_version", 1) or 1)
    except (TypeError, ValueError):
        return None, "unresolved", ["unreadable_objective_version"]
    brief = getattr(cfg, "brief", None)
    brief = brief if isinstance(brief, dict) else {}
    block = None
    if getattr(cfg, "objective_params", None) is not None:
        try:
            block = dict(cfg.objective_params)
        except (TypeError, ValueError):
            reasons.append("unreadable_objective_block")
    elif isinstance(brief.get("objective"), dict):
        block = dict(brief["objective"])
    if block is None and version in (4, 7, 9, 10, 11):
        reasons.append("no_objective_block")
    if reasons:
        return None, "unresolved", reasons
    try:
        from hornlab_search.config import envelope_policy
        envelope = envelope_policy(brief or None).as_dict()
        from hornlab_search.objective.replay import METRIC_CODE_VERSION, SCORE_CODE_VERSION
    except Exception as exc:  # noqa: BLE001 - recorded, never guessed
        return None, "unresolved", [f"envelope_unresolved:{type(exc).__name__}"]
    contract = {
        "objective_version": version,
        "objective": _obj_norm(block if block is not None else {"version": version}),
        "weights": _norm(weights),
        "target": _scoring_target(_target_norm(cfg.target_raw), version),
        "grid": _norm(getattr(cfg, "grid", None)),
        "envelope_policy_id": envelope["policy_id"],
        "metric_code": METRIC_CODE_VERSION,
        "score_code": SCORE_CODE_VERSION,
    }
    payload = json.dumps(_norm(contract), sort_keys=True, ensure_ascii=True, separators=(",", ":"),
                         default=str)
    status = "native_brief" if isinstance(brief.get("name"), str) and brief.get("name") else "resolved_inline"
    return "cmp_" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24], status, []


def stratum_identity(rv: dict | None) -> tuple[str | None, str, list[str]]:
    """Physical stratum of a stored solve: comparability label, never a score input.

    Distance/angles/balloon/mounting/source motion PLUS the resolved driver pin (exit radius/angle)
    and source cap. Two solves in different strata are not compared, even when their scoring contract
    (``comparison_id``) is identical; two solves with the same stratum and the same contract are.
    """
    if not isinstance(rv, dict):
        return None, "unresolved", ["no_resolved_view"]
    phys = phys_key(rv)
    missing = [k for k in ("distance_m", "angle_count", "balloon", "source_motion")
               if phys.get(k) is None]
    if missing:
        return None, "unresolved", [f"missing:{k}" for k in missing]
    payload = json.dumps(_norm(phys), sort_keys=True, ensure_ascii=True, separators=(",", ":"),
                         default=str)
    return "str_" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24], "resolved", []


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


def process_run(cfg_path: str, ref_phys: dict, briefs: dict, idx: dict, reg: dict,
                cohort_label: str = "canonical") -> list[dict]:
    from hornlab_search.config import load_config
    from hornlab_search.objective.replay import replay_run_dir

    cfg_path = Path(cfg_path)
    run = cfg_path.parent
    rel = _rel_path(run)
    # H02: enumerate the ACTUAL artifacts and replay each one's own bytes; the historical helper
    # preferred designs/ whenever both existed, so a verify ddir could be scored from screen bytes.
    ddirs = enumerate_artifacts(run)
    if not ddirs:
        return []
    try:
        cfg = load_config(cfg_path)
    except Exception as exc:  # noqa: BLE001 - recorded, not hidden
        return [{"run": rel, "design_hash": d.name, "row_status": "config_unloadable",
                 **artifact_records(run, d, mode),
                 "reason": f"{type(exc).__name__}: {exc}"[:240]} for d, mode in ddirs]
    rv = resolved_view(cfg)
    bname = (cfg.brief or {}).get("name")
    native = {"brief": bname, "config_name": cfg.name, "objective_version": int(cfg.objective_version),
              "score_identity": reg.get((bname, int(cfg.objective_version)), "unregistered"),
              "label_parity": label_parity(rv, declared_view(idx.get(bname))),
              "resolved_target_digest": hashlib.sha256(json.dumps(_norm(rv["target"])).encode()).hexdigest()[:12]}
    # H03: a derived comparison identity (never a hash of a guessed brief name); score_id untouched.
    # CHANGE 1 (2026-12-02): the scoring contract (comparison_id) is split from the physical stratum
    # (stratum_id), so a driver block that cannot move a v11 score cannot split a comparison either.
    comparison_id, comparison_status, comparison_reasons = comparison_identity(cfg)
    s_id, s_status, s_reasons = stratum_identity(rv)
    compat_status, compat_reason = phys_compat(phys_key(rv), ref_phys, cohort_label)
    gen = cfg.generator or {}
    rows_type = ((gen.get("rows") or {}).get("type") if isinstance(gen.get("rows"), dict) else None)
    fam = rows_type or gen.get("name") or cfg.family
    canon_view = declared_view(ROOT / briefs["canonical"][0].source_path)  # ROOT / absolute -> absolute
    canon_inputs = {k: _norm(canon_view[k]) for k in ("target", "weights", "objective")}
    out = []
    for ddir, mode in ddirs:
        h = ddir.name
        row = {"schema": LEDGER_SCHEMA, "run": rel, "design_hash": h, "family": fam, "native": dict(native),
               "phys": phys_key(rv)}
        row.update(artifact_records(run, ddir, mode))
        row["comparison_id"] = comparison_id
        row["comparison_id_status"] = comparison_status
        if comparison_reasons:
            row["comparison_id_reasons"] = list(comparison_reasons)
        row["stratum_id"] = s_id
        row["stratum_id_status"] = s_status
        if s_reasons:
            row["stratum_id_reasons"] = list(s_reasons)
        st = _load_json(ddir / "status.json") or {}
        row["native"]["stored_j"] = (st.get("terms") or {}).get("total", st.get("objective"))
        row["native"]["stored_j_acoustic"] = (st.get("terms") or {}).get("J_acoustic")
        row["native"]["ok"] = st.get("ok")
        mm = _load_json(ddir / "mesh_meta.json")
        dims, dsrc = dims_from_meta(mm, st.get("size_feasibility"))
        row["dims_mm"] = None if dims is None else [round(v, 2) for v in dims]
        row["dims_source"] = dsrc
        res = (mm or {}).get("result") or {}
        # The enumerated artifact mode decides the tier: designs/ is screen or verify (a run launched
        # with --mode verify keeps its designs there), verify/designs/ is nested verify.
        tier = "verify" if mode in ("verify", "nested_verify") else "screen"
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
        if compat_status != "compatible":
            row.update(compat_status=compat_status, row_status="not_replayed", reason=compat_reason)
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
                # H02/H04: replay THIS artifact explicitly and regenerate metrics for the new column
                # instead of relying on the target_changed inference.
                r = replay_run_dir(run, h, brief=brief, artifact_dir=ddir,
                                   regenerate_metrics=True).to_dict()
            except Exception as exc:  # noqa: BLE001
                row[key] = {"status": "error", "reason": f"{type(exc).__name__}: {exc}"[:240]}
                continue
            t = r.get("terms") or {}
            jac = t.get("J_acoustic", r.get("j"))
            rec = {"status": r["status"], "reasons": r["reasons"], "j_acoustic": jac, "score_id": r["score_id"],
                   "metric_source": r["metric_source"], "artifact_mode": r["diagnostics"].get("artifact_mode", mode)}
            if key == "canonical":
                row["physical_id"] = r["physical_id"]
                row["metric_id"] = r["metric_id"]
                row["metric_source"] = r["metric_source"]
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

def discover(min_version: int = 11, include_other_native: bool = False) -> list[Path]:
    """Run configs to process.

    Default = the historical text pre-filter (a config that never mentions v11 is invisible). With
    ``include_other_native`` the pre-filter is skipped, because a v1/v3-native run's config cannot
    match it at all; admission then happens on the RESOLVED rows in :func:`keep_rows`. This is what
    actually reaches the R-OSSE/ICW v1/v3 responses the v11 text filter hides.
    """
    import re
    cfgs = sorted(ROOT.glob("runs/*/config.yaml")) + sorted(ROOT.glob("runs/*/runs/*/config.yaml"))
    if include_other_native:
        return cfgs
    keep = []
    for c in cfgs:
        txt = c.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"v1[1-9]", txt) or re.search(r"^\s+version:\s*1[1-9]\b", txt, re.M):
            keep.append(c)
    return keep


def keep_rows(rows: list[dict], include_other_native: bool = False) -> list[dict]:
    """Row admission gate. Default = the historical v11-native filter, byte-identical.

    ``include_other_native`` (CLI ``--include-other-native-versions``, default OFF) additionally keeps
    runs whose NATIVE objective version is older but supported by the objective registry, and rows
    whose native contract cannot be resolved at all. Those rows are replayed under the comparison
    brief and marked so the replayed J is never read as a native score:

    * ``native_status``: ``native`` | ``replayed_other_native`` | ``unresolved_native_contract``
    * ``score_scope``: ``native`` | ``comparison_only``
    * ``compat_status="replayed_other_native"`` (the physical status moves to ``phys_compat``)
    * ``native.objective_version`` is kept untouched as provenance.
    """
    if not include_other_native:
        # Historical expression, kept literally: default output must not move.
        return [r for r in rows
                if r.get("native", {}).get("objective_version", 11) >= 11
                or r.get("row_status") == "config_unloadable"]
    from hornlab_search.objective.versions import is_supported_objective_version

    kept: list[dict] = []
    for r in rows:
        if r.get("row_status") == "config_unloadable":
            kept.append(r)
            continue
        ov = (r.get("native") or {}).get("objective_version")
        try:
            ov_int = None if ov is None else int(ov)
        except (TypeError, ValueError):
            ov_int = None
        if ov_int is None:
            # No resolvable native contract: retained, explicitly unresolved (never guessed).
            r["native_status"] = "unresolved_native_contract"
            r["score_scope"] = "comparison_only"
            kept.append(r)
            continue
        if ov_int >= 11:
            r["native_status"] = "native"
            r["score_scope"] = "native"
            kept.append(r)
            continue
        if not is_supported_objective_version(ov_int):
            continue
        r["native_status"] = "replayed_other_native"
        r["score_scope"] = "comparison_only"
        if r.get("row_status") == "replayed":
            r["phys_compat"] = r.get("compat_status")
            r["compat_status"] = "replayed_other_native"
        kept.append(r)
    return kept


#: Cohort-spec keys that are documentation, not physical setup.
COHORT_META_KEYS = ("name", "note", "reason", "description", "derived_from", "source")


def _finite_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def validate_cohort_spec(spec) -> dict:
    """Validate an explicit comparison cohort (H01). Returns {PHYS_FIELDS} or raises ValueError.

    The spec is a derived tool input (JSON passed with ``--cohort-spec``), NOT a new production YAML
    key: it states the physical setup a column is compared within, so a comparison-only brief with no
    native runs is possible without inventing a reference run or overriding a distance.
    """
    if not isinstance(spec, dict):
        raise ValueError("must be a JSON object holding the physical setup")
    unknown = sorted(str(k) for k in spec if k not in PHYS_FIELDS and k not in COHORT_META_KEYS)
    missing = [k for k in PHYS_FIELDS if k not in spec]
    problems = []
    if unknown:
        problems.append("unknown field(s): " + ", ".join(unknown))
    if missing:
        problems.append("missing field(s) (state the whole physical setup): " + ", ".join(missing))
    if problems:
        raise ValueError("invalid cohort spec: " + "; ".join(problems))
    checks = {
        "distance_m": lambda v: _finite_number(v) and float(v) > 0.0,
        "angle_count": lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 1,
        "balloon": lambda v: isinstance(v, bool),
        "source_motion": lambda v: isinstance(v, str) and bool(v),
        "driver_exit_radius_mm": lambda v: v is None or (_finite_number(v) and float(v) > 0.0),
        "driver_exit_angle_deg": lambda v: v is None or _finite_number(v),
        "source_cap": lambda v: v is None or _finite_number(v) or isinstance(v, str),
        "mounting": lambda v: v is None or isinstance(v, str),
    }
    bad = [f"{k}={spec.get(k)!r}" for k, ok in checks.items() if not ok(spec.get(k))]
    if bad:
        raise ValueError("invalid cohort spec value(s): " + ", ".join(bad))
    return {k: spec.get(k) for k in PHYS_FIELDS}


def load_cohort_spec(path) -> dict:
    """Read + validate a ``--cohort-spec`` JSON file (typed SystemExit on any problem)."""
    p = Path(path)
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except OSError as exc:
        raise SystemExit(f"--cohort-spec: cannot read {path}: {type(exc).__name__}: {exc}")
    except ValueError as exc:
        raise SystemExit(f"--cohort-spec: {path} is not valid JSON: {exc}")
    try:
        return validate_cohort_spec(raw)
    except ValueError as exc:
        raise SystemExit(f"--cohort-spec: {path}: {exc}")


def _explicit_cohort(canon: dict, cfgs: list[Path], spec: dict) -> tuple[dict, dict]:
    """Explicit cohort reference: no native runs required, but observed setups are checked."""
    from collections import Counter

    from hornlab_search.config import load_config
    ref = validate_cohort_spec(spec)
    pin = (canon.get("driver") or {}).get("exit_radius_mm")
    got = ref.get("driver_exit_radius_mm")
    if pin is not None and got is not None and _norm(pin) != _norm(got):
        raise SystemExit(
            f"cohort spec driver_exit_radius_mm={got!r} conflicts with the requested brief's driver pin "
            f"{pin!r}: a changed driver is a different physical experiment, not a distance change")
    # Census observation: every loadable run in the scan, independent of any named design brief.
    seen: Counter = Counter()
    unreadable = 0
    for c in cfgs:
        try:
            cfg = load_config(c)
        except Exception:  # noqa: BLE001 - counted, not fatal
            unreadable += 1
            continue
        seen[json.dumps(_norm(phys_key(resolved_view(cfg))), sort_keys=True)] += 1
    key = json.dumps(_norm(phys_key(ref)), sort_keys=True)
    observed = seen.get(key, 0)
    if seen and not observed:
        raise SystemExit(
            "cohort setup is not observed in the census, so it is a claim rather than a measured "
            f"stratum: {key}")
    return ref, {"mode": "explicit_cohort_spec", "name": spec.get("name"),
                 "native_brief_required": False, "observed_count": observed,
                 "n_census_setups": sum(seen.values()), "n_census_unreadable": unreadable,
                 "variants": {k: v for k, v in seen.most_common()}}


def reference_phys(canon_path: str, cfgs: list[Path], cohort_spec: dict | None = None) -> tuple[dict, dict]:
    """Canonical physical setup: the brief's driver/source + the MODAL solve setup of runs natively on that brief.

    ``cohort_spec`` (H01) replaces the modal derivation with a validated explicit comparison cohort,
    so a new comparison-only brief (e.g. 2 m) needs no native runs. Absent (the legacy CLI path) the
    historical behaviour is unchanged: modal setup of native runs, SystemExit when there are none.
    """
    from collections import Counter

    from hornlab_search.config import load_config
    canon = yaml.safe_load((ROOT / canon_path).read_text())
    if cohort_spec is not None:
        return _explicit_cohort(canon, cfgs, cohort_spec)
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


#: Representative preference: strongest artifact first, then a stable lexical order. Never input order.
_TIER_RANK = {"verify": 0, "nested_verify": 1, "screen": 2}


def _occ_tier(r: dict) -> str | None:
    return r.get("artifact_mode") or (r.get("fidelity") or {}).get("tier")


def _occurrence(r: dict) -> dict:
    """Complete alias record for ONE stored occurrence (never dropped by dedup)."""
    return {"run": r.get("run"), "design_hash": r.get("design_hash"), "tier": _occ_tier(r),
            "artifact": r.get("artifact"), "artifact_mode": r.get("artifact_mode"),
            "response_sha256": r.get("response_sha256"), "physical_id": r.get("physical_id"),
            "backend": (r.get("fidelity") or {}).get("backend"),
            "brief": (r.get("native") or {}).get("brief")}


def _occ_sort_key(occ: dict):
    return (str(occ.get("run")), str(occ.get("tier")), str(occ.get("design_hash")),
            str(occ.get("artifact")))


def _group_key(r: dict):
    """Group ONLY on proven equality of the stored response.

    The group key carries the response digest, so the same ``physical_id`` with different response
    bytes (same-stat / phase-only swap) is a conflicting variant and stays separate. A physical id
    without a response digest is the weaker historical identity: it still groups (the id hashes the
    stored arrays) but the row is labelled ``solve_unverified``. Not-replayed rows keep the
    run+tier+hash key so two tiers of one design stay distinct and worker order cannot matter.
    """
    pid = r.get("physical_id")
    sha = r.get("response_sha256")
    tier = _occ_tier(r)
    if pid:
        return ("solve", str(pid), (None if sha is None else str(sha)))
    return ("occurrence", str(r.get("run")), str(tier), str(r.get("design_hash")), str(sha))


def dedupe(rows: list[dict]) -> list[dict]:
    """One row per verified physical solve; every occurrence kept as an explicit alias record.

    Deterministic and non-lossy (H03): the group key contains the response digest (and the tier for
    rows without one), all occurrences are retained with their run/tier/method/hash/artifact, rows
    whose ``physical_id`` collides with different response bytes are kept as separate variants, and
    the representative is chosen by a fixed rule (verify > nested_verify > screen, then run/hash)
    rather than by first arrival. The output is sorted, so worker completion order cannot change it.
    """
    groups: dict[tuple, list[dict]] = {}
    for r in rows:
        groups.setdefault(_group_key(r), []).append(r)

    out: list[dict] = []
    for key, members in groups.items():
        occ = sorted((_occurrence(r) for r in members), key=_occ_sort_key)
        rep = min(members, key=lambda r: (_TIER_RANK.get(_occ_tier(r) or "", 3), str(r.get("run")),
                                          str(r.get("design_hash")), str(r.get("artifact"))))
        row = dict(rep)
        row["occurrences"] = occ
        row["n_occurrences"] = len(occ)
        if key[0] == "solve":
            row["identity_status"] = "verified" if key[2] is not None else "solve_unverified"
        else:
            row["identity_status"] = "occurrence_only"
        if len(members) > 1:
            # Historical shape: every OTHER occurrence, in the fixed order (never input order).
            row["also_in"] = [{"run": o["run"], "design_hash": o["design_hash"], "brief": o["brief"]}
                              for o in occ if not _same_occurrence(o, rep)]
        out.append(row)

    # Conflicting response variants: same physical id, different response bytes -> both kept + flagged.
    by_pid: dict[str, set] = {}
    for r in out:
        if r.get("physical_id"):
            by_pid.setdefault(str(r["physical_id"]), set()).add(r.get("response_sha256"))
    for r in out:
        pid = r.get("physical_id")
        if pid and len(by_pid.get(str(pid), set())) > 1:
            r["identity_status"] = "variant_conflict"
            r["identity_variants"] = sorted(s for s in by_pid[str(pid)] if s)
    return sorted(out, key=lambda r: (str(r.get("run")), str(_occ_tier(r)), str(r.get("design_hash")),
                                      str(r.get("artifact"))))


def _same_occurrence(occ: dict, row: dict) -> bool:
    return (occ.get("run") == row.get("run") and occ.get("design_hash") == row.get("design_hash")
            and occ.get("tier") == _occ_tier(row) and occ.get("artifact") == row.get("artifact")
            and occ.get("response_sha256") == row.get("response_sha256"))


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
    ns = Counter(r.get("native_status") for r in rows if r.get("native_status"))
    if ns:
        L += ["Native-version scope: " + ", ".join(f"{k} {v}" for k, v in sorted(ns.items(), key=lambda kv: -kv[1])) +
              ". `replayed_other_native` = replayed under the comparison brief, NOT a native score "
              "(`native.objective_version` and `native.stored_j` are the provenance); "
              "`unresolved_native_contract` = no derivable native scoring contract. "
              "`comparison_id` is the scoring contract, `stratum_id` the physical setup.", ""]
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
            if r.get("compat_status") in ("compatible", "replayed_other_native") \
                    and rec.get("status") == "exact_complete":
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
    ap.add_argument("--cohort-spec", type=Path, default=None,
                    help="explicit comparison cohort (JSON): physical setup of a column, so a "
                         "comparison-only brief (e.g. 2 m) needs no native runs. Absent = legacy modal setup.")
    ap.add_argument("--include-other-native-versions", action="store_true",
                    help="also replay/carry runs whose native objective version is older but supported "
                         "(marked replayed_other_native / comparison_only; default OFF)")
    ap.add_argument("--leaders", type=Path, default=None, help="write leaders.md from an existing ledger.jsonl")
    a = ap.parse_args(argv)
    if a.leaders:
        leaders_table(a.leaders, a.summary or a.leaders.parent)
        return 0
    if a.check_config:
        return check_config(a.check_config, a.legacy_exception)
    t0 = time.time()
    cfgs = discover(include_other_native=a.include_other_native_versions)
    cohort = load_cohort_spec(a.cohort_spec) if a.cohort_spec else None
    ref, refmeta = reference_phys(a.canonical, cfgs, cohort_spec=cohort)
    if a.cohort_spec:
        refmeta["cohort_spec_path"] = str(a.cohort_spec)
        cohort_label = f"cohort {refmeta.get('name') or a.cohort_spec.stem}"
    else:
        cohort_label = "canonical"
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
        futs = {ex.submit(_worker, str(c), ref, idx, reg, cohort_label): c for c in cfgs}
        for i, fu in enumerate(as_completed(futs), 1):
            try:
                rows.extend(fu.result())
            except Exception as exc:  # noqa: BLE001
                errors.append({"config": futs[fu].relative_to(ROOT).as_posix(), "error": f"{type(exc).__name__}: {exc}"[:300]})
            if i % 50 == 0:
                print(f"{i}/{len(cfgs)} runs, {len(rows)} rows, {time.time() - t0:.0f}s", flush=True)
    rows = keep_rows(rows, include_other_native=a.include_other_native_versions)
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
    if a.include_other_native_versions:
        meta["include_other_native_versions"] = True
        meta["native_status_counts"] = {k: sum(1 for r in rows if r.get("native_status") == k)
                                        for k in ("native", "replayed_other_native",
                                                  "unresolved_native_contract")}
    (a.out / "meta.json").write_text(json.dumps(meta, indent=1, default=str))
    write_summary(ded, meta, a.summary or a.out)
    print(json.dumps({k: meta[k] for k in ("n_configs", "n_rows_raw", "n_rows_dedup", "seconds")} |
                     {"worker_errors": len(errors)}))
    return 0


_BRIEFS = None


def _init_worker(paths):
    global _BRIEFS
    _BRIEFS = {k: _brief_ctx(v) for k, v in paths.items()}


def _worker(cfg, ref, idx, reg, cohort_label="canonical"):
    return process_run(cfg, ref, _BRIEFS, idx, reg, cohort_label)


if __name__ == "__main__":
    raise SystemExit(main())
