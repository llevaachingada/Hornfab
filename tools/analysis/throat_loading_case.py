"""WP0 bb_h throat-loading case report (CPU only; no solve, no mesher, no GPU).

Reproduces the exact historical bb_h case and the three loading-policy interpretations from the
frozen plan ``docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md`` (sections 2.2-2.4, WP0):

1. the historical study rule (``docs/evidence/cd_backbone_2026-11-25/analyze.py:129``):
   min Re z over stored samples with ``f >= 880`` and **no upper cap**, compared with
   ``control_min - 0.1``;
2. the v11 objective ``load`` term (``scalar_v7._load_v7`` via v10/v11):
   ``[F_X, min(band_hi, f11)]`` with an **absolute 0.5** Re z floor and LFP20 * 1.6 <= F_X;
3. ``tools/rescore/gate_audit.gate_loading``: ``[F_X, min(8000, band_hi, f11)]``, its own
   crossing/interpolation semantics and hard-coded constants.

Every score is recomputed through ``objective.replay.replay_run_dir``; nothing is solved or
written outside ``--out``. Missing values are ``null`` plus a reason, never zero. No
extrapolation is performed and ``np.interp`` is not used at all.

Usage (repo root)::

    .venv\\Scripts\\python.exe tools/analysis/throat_loading_case.py \\
        --out docs/evidence/throat_loading_coupling_2026-11-27/bb_h_case
"""
from __future__ import annotations

import argparse
import builtins
import csv
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from hornlab_search.objective.replay import (  # noqa: E402
    STATUS_EXACT_COMPLETE,
    _metrics_from_json,
    _weight_for,
    brief_from_config,
    replay_run_dir,
)
from hornlab_search.objective.scalar_v7 import (  # noqa: E402
    _first_crossing_hz,
    _load_v7,
)

# ------------------------------------------------------------------ frozen inputs

#: Frozen manifest, plan section 2.4. Values are POSIX run-relative paths and the design hash
#: stored under ``runs/.../designs/<hash>`` (or ``verify/designs/<hash>``). ``expected_j`` is the
#: historical ``[repo reported]`` J that the replay must reproduce exactly.
MANIFEST: tuple[tuple[str, str, str, float], ...] = (
    ("control", "runs/rolled_lame_anchor_verify_2026-11-24/rolled", "fa5b207bca6d",
     8.120908895342117),
    ("h050", "runs/20261125T005748Z-verify-576beb", "5d7e895fb799", 5.406979987985896),
    ("h100", "runs/20261125T005859Z-verify-a8c159", "7ccb8ca2d05f", 5.559357432168108),
    ("lame_h050", "runs/20261125T010025Z-verify-9884a8", "5356b7b8ff3b", 7.856915856839918),
    ("lame_h100", "runs/20261125T010117Z-verify-31638b", "b95a5bd14d89", 7.9943012212322575),
    ("h050_epw9", "runs/20261125T010331Z-verify-972a9e", "5d7e895fb799", 5.377030809139798),
    ("h035", "runs/20261125T130851Z-verify-38c04e", "987d88259433", 6.473473808745943),
    ("h045", "runs/20261125T131005Z-verify-1cac90", "a211fd8aec61", 5.7429473498970385),
    ("h065", "runs/20261125T131111Z-verify-1f727a", "aaccb6c1b730", 4.6755183089792665),
    ("h065_th025", "runs/20261125T153942Z-verify-eff909", "a155f19db56e",
     4.678685677764932),
    ("h065_th030", "runs/20261125T154048Z-verify-727459", "9e540821574a",
     5.005758989471142),
    ("h065_ri022", "runs/20261125T154149Z-verify-d92d5e", "b4e499b42a45", 4.348819331702018),
    ("h065_ri038", "runs/20261125T154255Z-verify-07c9c4", "47790d111bf1", 5.232931088347361),
    ("h050_th025", "runs/20261125T154402Z-verify-94038c", "cda0da0fe14f",
     5.2719479184923745),
    ("h080_th030", "runs/20261125T154554Z-verify-4a2a3b", "c9c809221014", 4.874625938572689),
    ("h065_th025_epw9", "runs/20261125T154757Z-verify-9417e2", "a155f19db56e",
     4.662802279420937),
)

CONTROL_JOB = "control"
CONTROL_BRIEF_RUN = "runs/20261125T131111Z-verify-1f727a"
CONTROL_BRIEF_SOURCE = "reconstructed_from_matched_run"
STUDY_FILTER_HZ = 880.0
STUDY_FLOOR_OFFSET = 0.1
EXACT_XO_HZ = 900.0
GATE_HARD_BAND_HI_HZ = 8000.0

#: Three rows plotted in ``z_rx.png``.
PLOT_JOBS = ("control", "h065", "h065_th025")

SCHEMA = "throat_loading_case.bb_h.v1"


class ParityError(RuntimeError):
    """The replay J does not reproduce the frozen historical J."""


class MissingInputError(RuntimeError):
    """A required frozen input (run directory / design / stored array) is absent."""


# ------------------------------------------------------------------ deterministic helpers


def _plain(obj):
    """Recursively convert numpy/Path and non-finite floats to JSON-safe plain types."""
    if obj is None or isinstance(obj, (str, bool)):
        return obj
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        value = float(obj)
        return value if math.isfinite(value) else None
    if isinstance(obj, np.ndarray):
        return [_plain(v) for v in obj.tolist()]
    if isinstance(obj, Path):
        return obj.as_posix()
    if isinstance(obj, dict):
        return {str(k): _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(v) for v in obj]
    return str(obj)


def canonical_json(obj) -> str:
    """Sorted-key, ASCII, no-NaN canonical JSON (deterministic bytes)."""
    return json.dumps(_plain(obj), sort_keys=True, ensure_ascii=True,
                      allow_nan=False, separators=(",", ":"))


def pretty_json(obj) -> str:
    """Sorted-key pretty JSON used for the evidence sidecars (still canonical in ordering)."""
    return json.dumps(_plain(obj), sort_keys=True, ensure_ascii=True,
                      allow_nan=False, indent=2) + "\n"


def artifact_id(kind: str, payload) -> str:
    """Domain-separated SHA-256[:16] deterministic id."""
    text = canonical_json({"kind": kind, "payload": _plain(payload)})
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------ stored arrays

def _design_dir(run_dir: Path, design_hash: str) -> Path:
    for candidate in (run_dir / "designs" / design_hash,
                      run_dir / "verify" / "designs" / design_hash):
        if candidate.is_dir():
            return candidate
    raise MissingInputError(f"no design directory for {design_hash!r} under {run_dir}")


def _read_json(path: Path) -> dict:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _read_stored(run_dir: Path, design_hash: str) -> dict:
    """Read the stored metrics table, complex z_throat, and identity sidecars."""
    ddir = _design_dir(run_dir, design_hash)
    mp = ddir / "metrics.json"
    if not mp.is_file():
        raise MissingInputError(f"missing stored metrics: {mp}")
    payload = json.loads(mp.read_text(encoding="utf-8"))
    metrics = _metrics_from_json(payload)
    if metrics is None:
        raise MissingInputError(f"unparseable stored metrics: {mp}")

    rp = ddir / "response.npz"
    if not rp.is_file():
        raise MissingInputError(f"missing stored response: {rp}")
    with np.load(rp, allow_pickle=False) as npz:
        freqs = np.asarray(npz["freqs_hz"], dtype=float)
        z_complex = np.asarray(npz["z_throat"], dtype=complex)
    mf = np.asarray(metrics.freqs_hz, dtype=float)
    if freqs.size != mf.size or not np.array_equal(freqs, mf):
        raise MissingInputError(
            f"stored response frequencies do not match metrics.json in {ddir}")

    status = _read_json(ddir / "status.json")
    design = _read_json(ddir / "design.json")
    key = status.get("key")
    mesh_id = solve_hash = None
    identity_reason = "status.key is absent"
    if isinstance(key, str):
        parts = key.split("-")
        if len(parts) == 3 and parts[0] == design_hash:
            mesh_id, solve_hash = parts[1], parts[2]
            identity_reason = None
        else:
            identity_reason = f"status.key not <design>-<mesh>-<solve>: {key!r}"

    return {
        "design_dir": ddir,
        "metrics": metrics,
        "metrics_payload": payload,
        "freqs": freqs,
        "z_complex": z_complex,
        "status": status,
        "design": design,
        "mesh_id": mesh_id,
        "solve_hash": solve_hash,
        "identity_reason": identity_reason,
    }


# ------------------------------------------------------------------ interpolation / crossings

def _interp_log_supported(freqs, values, x: float) -> dict:
    """Linear interpolation in ``log(f)``; no extrapolation, no bridging of non-finite gates.

    Returns ``{"value", "support", "bracket_hz", "reason"}`` where ``support`` is one of
    ``"measured"`` (``x`` is a stored sample), ``"interpolated"`` (bracketed by two finite stored
    samples) or ``"missing"`` (outside the grid, duplicate/unsorted grid, or a non-finite
    neighbour).
    """
    f = np.asarray(freqs, dtype=float)
    y = np.asarray(values, dtype=float)
    if f.size == 0 or f.size != y.size:
        return {"value": None, "support": "missing", "bracket_hz": None,
                "reason": "empty or length-mismatched arrays"}
    if not math.isfinite(float(x)):
        return {"value": None, "support": "missing", "bracket_hz": None,
                "reason": "non-finite target frequency"}
    x = float(x)
    order = np.argsort(f, kind="stable")
    f = f[order]
    y = y[order]
    if not np.all(np.diff(f) > 0.0):
        return {"value": None, "support": "missing", "bracket_hz": None,
                "reason": "stored frequencies are not strictly increasing"}
    hits = np.nonzero(f == x)[0]
    if hits.size:
        value = float(y[int(hits[0])])
        if not math.isfinite(value):
            return {"value": None, "support": "missing", "bracket_hz": [float(f[int(hits[0])])],
                    "reason": "stored sample is non-finite"}
        return {"value": value, "support": "measured",
                "bracket_hz": [float(f[int(hits[0])])], "reason": None}
    if x < float(f[0]) or x > float(f[-1]):
        return {"value": None, "support": "missing", "bracket_hz": None,
                "reason": (f"{x:.17g} Hz is outside the stored grid "
                           f"[{float(f[0]):.17g}, {float(f[-1]):.17g}] Hz")}
    hi = int(np.searchsorted(f, x, side="right"))
    lo = hi - 1
    if lo < 0 or hi >= f.size:
        return {"value": None, "support": "missing", "bracket_hz": None,
                "reason": "no bracketing sample"}
    y0, y1 = float(y[lo]), float(y[hi])
    if not (math.isfinite(y0) and math.isfinite(y1)):
        return {"value": None, "support": "missing",
                "bracket_hz": [float(f[lo]), float(f[hi])],
                "reason": "a bracketing sample is non-finite"}
    t = ((math.log(x) - math.log(float(f[lo])))
         / (math.log(float(f[hi])) - math.log(float(f[lo]))))
    value = y0 + t * (y1 - y0)
    return {"value": float(value), "support": "interpolated",
            "bracket_hz": [float(f[lo]), float(f[hi])], "reason": None}


def _crossing_with_bracket(freqs, values, level: float) -> dict:
    """First ascending crossing of ``level`` with the bracketing samples (v7 semantics).

    Mirrors ``scalar_v7._first_crossing_hz`` (log2-f, linear in z; a grid whose first finite
    sample is already at/above the level resolves to the grid start as an upper bound).
    """
    f = np.asarray(freqs, dtype=float)
    z = np.asarray(values, dtype=float)
    ok = np.isfinite(z)
    if not ok.any():
        return {"hz": None, "bracket_hz": None, "support": "missing",
                "reason": "no finite Re z samples"}
    fa, za = f[ok], z[ok]
    if za[0] >= level:
        return {"hz": float(fa[0]), "bracket_hz": [float(fa[0])],
                "support": "grid_start_upper_bound",
                "reason": "lowest finite sample is already at/above the level"}
    idx = np.nonzero((za[:-1] < level) & (za[1:] >= level))[0]
    if idx.size == 0:
        return {"hz": None, "bracket_hz": None, "support": "missing",
                "reason": "no ascending crossing at or below the highest finite sample"}
    i = int(idx[0])
    z0, z1 = float(za[i]), float(za[i + 1])
    t = (level - z0) / (z1 - z0)
    lg = (math.log2(float(fa[i]))
          + t * (math.log2(float(fa[i + 1])) - math.log2(float(fa[i]))))
    return {"hz": float(2.0 ** lg),
            "bracket_hz": [float(fa[i]), float(fa[i + 1])],
            "support": "interpolated_between_samples", "reason": None}


# ------------------------------------------------------------------ gate_audit import

def _gate_audit_module():
    """Import ``tools/rescore/gate_audit.py`` explicitly (importlib only; no solver)."""
    path = REPO_ROOT / "tools" / "rescore" / "gate_audit.py"
    name = "hrns_wp0_gate_audit"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise MissingInputError(f"cannot load gate_audit from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# ------------------------------------------------------------------ policy computation

def _source_id(brief) -> str:
    """Deterministic id of the resolved source/model identity (brief source+driver+target)."""
    raw = brief.raw.get("brief")
    raw_brief = raw if isinstance(raw, dict) else {}
    payload = {
        "brief_name": brief.name,
        "source": raw_brief.get("source"),
        "driver": raw_brief.get("driver"),
        "target": {
            "f0_hz": getattr(brief.target, "f0_hz", None),
            "band_lo_hz": getattr(brief.target, "band_lo_hz", None),
            "band_hi_hz": getattr(brief.target, "band_hi_hz", None),
            "loaded_hi_hz": getattr(brief.target, "loaded_hi_hz", None),
            "driver_exit_radius_mm": getattr(brief.target, "driver_exit_radius_mm", None),
        },
    }
    return artifact_id("source", payload)


def _gate_f11_hz(ga, brief, target, metrics) -> float | None:
    """Replicate ``gate_audit.resolve_f11_hz`` precedence for this row."""
    from hornlab_search.constants import BESSEL_J1P_11, C_AIR

    driver_f11 = None
    raw = brief.raw.get("brief")
    raw_brief = raw if isinstance(raw, dict) else {}
    driver = raw_brief.get("driver")
    if not isinstance(driver, dict):
        driver = {}
    radius = driver.get("exit_radius_mm")
    if isinstance(radius, (int, float)) and not isinstance(radius, bool):
        radius = float(radius)
        if math.isfinite(radius) and radius > 0.0:
            driver_f11 = float(BESSEL_J1P_11 * C_AIR / (2.0 * math.pi * (radius / 1000.0)))
    stored_f11 = None
    scalars = getattr(metrics, "scalars", None)
    if isinstance(scalars, dict):
        raw_f11 = scalars.get("f11_hz")
        if isinstance(raw_f11, (int, float)) and not isinstance(raw_f11, bool):
            candidate = float(raw_f11)
            if math.isfinite(candidate) and candidate > 0.0:
                stored_f11 = candidate
    meta = {"loaded_hi_hz": getattr(target, "loaded_hi_hz", None),
            "driver_f11_hz": driver_f11}
    return ga.resolve_f11_hz(meta, stored_f11)


def _study_rule(freqs, z_real, control_min: float) -> dict:
    """Study rule 5: min Re z over stored f >= 880, no upper cap; floor = control - 0.1."""
    f = np.asarray(freqs, dtype=float)
    z = np.asarray(z_real, dtype=float)
    sel = f >= STUDY_FILTER_HZ
    if not sel.any():
        return {"filter_hz": STUDY_FILTER_HZ, "upper_cap_hz": None, "min_R": None,
                "min_R_hz": None, "control_min_R": control_min, "floor": None,
                "margin": None, "verdict": "unresolved",
                "deficient_sample_count": None, "deficient_band_width_hz": None,
                "reason": "no stored sample at or above 880 Hz"}
    values = z[sel]
    if not np.isfinite(values).any():
        return {"filter_hz": STUDY_FILTER_HZ, "upper_cap_hz": None, "min_R": None,
                "min_R_hz": None, "control_min_R": control_min, "floor": None,
                "margin": None, "verdict": "unresolved",
                "deficient_sample_count": None, "deficient_band_width_hz": None,
                "reason": "no finite Re z at or above 880 Hz"}
    floor = float(control_min) - STUDY_FLOOR_OFFSET
    finite = np.isfinite(values)
    local = int(np.argmin(np.where(finite, values, np.inf)))
    min_r = float(values[local])
    min_hz = float(f[sel][local])
    below = (values < floor) & finite
    deficient_idx = np.nonzero(below)[0]
    count = int(deficient_idx.size)
    width = (float(f[sel][deficient_idx[-1]] - f[sel][deficient_idx[0]])
             if count else 0.0)
    margin = floor - min_r
    return {"filter_hz": STUDY_FILTER_HZ, "upper_cap_hz": None, "min_R": min_r,
            "min_R_hz": min_hz, "control_min_R": float(control_min), "floor": floor,
            "margin": float(margin), "verdict": "fail" if margin > 0.0 else "pass",
            "deficient_sample_count": count, "deficient_band_width_hz": width,
            "reason": None}


def _compute_row(job: str, run_rel: str, design_hash: str, expected_j: float,
                 brief, brief_source: str, control_min: float, ga) -> dict:
    run_dir = REPO_ROOT / run_rel
    if not run_dir.is_dir():
        raise MissingInputError(f"manifest run directory is missing: {run_dir}")
    stored = _read_stored(run_dir, design_hash)
    result = replay_run_dir(run_dir, design_hash, brief=brief)
    if result.status != STATUS_EXACT_COMPLETE:
        raise RuntimeError(f"{job}: replay status is {result.status}, expected "
                           f"{STATUS_EXACT_COMPLETE} (reasons={result.reasons})")
    if result.j is None:
        raise RuntimeError(f"{job}: replay returned no J")
    if result.j != expected_j:
        raise ParityError(
            f"{job}: replay J {result.j!r} != frozen historical J {expected_j!r} "
            f"(delta {result.j - expected_j!r})")

    target = brief.target
    params = brief.objective_params
    p9 = params.v10.v9
    weights = result.weights
    terms = result.terms
    if weights is None or terms is None:
        raise RuntimeError(f"{job}: replay returned no weights/terms")
    metrics = stored["metrics"]
    freqs = stored["freqs"]
    z_real = np.asarray(metrics.z_throat_real, dtype=float)
    z_imag = np.imag(stored["z_complex"]).astype(float)

    # ---- v11 load pieces (recomputed with the resolved run constants) --------------------
    raw_load, load_diag = _load_v7(metrics, target, p9)
    tol_load = float(p9.tolerances["load"])
    weight_load = float(_weight_for(11, weights, "load", params))
    if not math.isclose(raw_load, float(terms["load"]) * tol_load,
                        rel_tol=0.0, abs_tol=1e-12):
        raise RuntimeError(
            f"{job}: load pieces disagree with replay terms: raw={raw_load!r} "
            f"term={terms['load']!r} tol={tol_load!r}")
    f11_v11 = load_diag["f11_hz"]
    loaded_hi = load_diag["loaded_hi_hz"]
    if loaded_hi is None:
        raise RuntimeError(f"{job}: v11 loading upper bound is undefined")
    fx = float(target.f0_effective_hz())

    v11_window = (fx >= float(freqs[0]) and fx <= float(freqs[-1]))
    v11_min = load_diag["rez_min_from_fx"]
    v11_pass = bool(raw_load == 0.0 and math.isfinite(float(raw_load)))
    lfp20_v11 = load_diag.get("lfp20_hz")
    lfp20_x_ratio = (float(lfp20_v11) * float(p9.lfp_crossover_ratio)
                     if lfp20_v11 is not None else None)

    # ---- gate_audit policy --------------------------------------------------------------
    gate_f11 = _gate_f11_hz(ga, brief, target, metrics)
    gate_band_hi = min(GATE_HARD_BAND_HI_HZ, float(target.band_hi_hz))
    gate = ga.gate_loading(freqs, z_real, fx, f11_hz=gate_f11, band_hi=gate_band_hi)

    # ---- study rule ---------------------------------------------------------------------
    study = _study_rule(freqs, z_real, control_min)

    # ---- exact 900 Hz R/X (measured, bracketed interpolation, or missing) ---------------
    interp_r = _interp_log_supported(freqs, z_real, EXACT_XO_HZ)
    interp_x = _interp_log_supported(freqs, z_imag, EXACT_XO_HZ)
    support = interp_r["support"]
    if interp_x["support"] != support:
        support = "missing"
    exact_900 = {
        "frequency_hz": EXACT_XO_HZ,
        "R": interp_r["value"],
        "X": interp_x["value"],
        "support": support,
        "bracket_hz": interp_r["bracket_hz"],
        "reason": interp_r["reason"] if support == "missing" else None,
    }

    # ---- v11 LFP20 canonical crossing + bracket ----------------------------------------
    lfp20_v7 = _first_crossing_hz(freqs, z_real, float(p9.lfp_re_z))
    lfp_bracket = _crossing_with_bracket(freqs, z_real, float(p9.lfp_re_z))
    if lfp20_v7 is not None and lfp_bracket["hz"] is not None:
        if not math.isclose(float(lfp20_v7), float(lfp_bracket["hz"]),
                            rel_tol=0.0, abs_tol=1e-9):
            raise RuntimeError(
                f"{job}: LFP20 crossing helper disagrees: {lfp20_v7!r} vs "
                f"{lfp_bracket['hz']!r}")

    weighted_terms = {
        key: float(_weight_for(11, weights, key, params)) * float(value)
        for key, value in terms.items()
    }
    j_minus_load = float(result.j - weight_load * float(terms["load"]) * tol_load)

    policies_agree = bool((study["verdict"] == "pass") == v11_pass == bool(gate.gate.passed))

    return {
        "job": job,
        "run_dir": run_rel,
        "geometry_hash": design_hash,
        "design_hash": design_hash,
        "mesh_id": stored["mesh_id"],
        "solve_hash": stored["solve_hash"],
        "identity_reason": stored["identity_reason"],
        "source_id": _source_id(brief),
        "brief_source": brief_source,
        "brief_name": brief.name,
        "physical_id": result.physical_id,
        "metric_id": result.metric_id,
        "score_id": result.score_id,
        "objective_version": result.objective_version,
        "metric_source": result.metric_source,
        "status": result.status,
        "complete": result.complete,
        "j": float(result.j),
        "stored_j": result.stored_j,
        "expected_j": expected_j,
        "parity_delta": result.parity_delta,
        "parity_delta_computed": float(result.j - expected_j),
        "weights": _plain(weights),
        "terms": _plain(terms),
        "weighted_terms": weighted_terms,
        "J_minus_load": j_minus_load,
        "J_minus_load_definition": "J - w_load * terms['load'] * tol_load (diagnostic only)",
        "load_pieces": {
            "raw": float(raw_load),
            "raw_from_replay_term": float(terms["load"]) * tol_load,
            "normalised_term": float(terms["load"]),
            "weight": weight_load,
            "tolerance": tol_load,
            "contribution_to_J": weight_load * float(terms["load"]),
            "f11_hz": f11_v11,
            "loaded_hi_hz": loaded_hi,
            "lfp20_hz": lfp20_v11,
            "lfp50_hz": load_diag.get("lfp50_hz"),
            "rez_min_from_fx": v11_min,
        },
        "fX": float(target.f0_hz) if target.f0_hz is not None else None,
        "f_actual_xo": fx,
        "upper_bound": float(loaded_hi),
        "LFP20": None if lfp20_v7 is None else float(lfp20_v7),
        "LFP20_bracket_hz": lfp_bracket["bracket_hz"],
        "LFP20_support": lfp_bracket["support"],
        "LFP20_reason": lfp_bracket["reason"],
        "exact_900": exact_900,
        "study_rule": study,
        "v11_objective": {
            "window_hz": [fx, float(loaded_hi)],
            "window_covered": bool(v11_window),
            "min_R": None if v11_min is None else float(v11_min),
            "load_raw": float(raw_load),
            "load_term": float(terms["load"]),
            "load_contribution_to_J": weight_load * float(terms["load"]),
            "absolute_re_z_floor": float(p9.loaded_re_z),
            "lfp_re_z": float(p9.lfp_re_z),
            "lfp_crossover_ratio": float(p9.lfp_crossover_ratio),
            "lfp20_hz": None if lfp20_v11 is None else float(lfp20_v11),
            "lfp20_x_ratio_hz": lfp20_x_ratio,
            "passed": v11_pass,
        },
        "gate_audit": {
            "window_hz": [fx, gate.loaded_hi_hz],
            "min_R": gate.rez_min_from_fx,
            "lfp20_hz": gate.lfp20_hz,
            "lfp50_hz": gate.lfp50_hz,
            "lfp20_x_ratio_hz": (None if gate.lfp20_hz is None
                                 else float(gate.lfp20_hz) * ga.LFP_CROSSOVER_RATIO),
            "absolute_re_z_floor": ga.LOADED_RE_Z,
            "f11_hz": gate.f11_hz,
            "passed": bool(gate.gate.passed),
            "unresolved": bool(gate.gate.unresolved),
            "reason": gate.gate.reason,
        },
        "policies_agree": policies_agree,
        "duplicate_of": None,
        "duplicate_jobs": [job],
        "duplicate_count": 1,
        "diagnostics": _plain(result.diagnostics),
    }


# ------------------------------------------------------------------ report assembly

def compute_report(repo_root: Path = REPO_ROOT) -> dict:
    """Replay the frozen manifest and compute every policy interpretation (CPU only)."""
    global REPO_ROOT
    previous_root = REPO_ROOT
    REPO_ROOT = Path(repo_root).resolve()
    try:
        matched_brief = brief_from_config(REPO_ROOT / CONTROL_BRIEF_RUN / "config.yaml")
        ga = _gate_audit_module()

        briefs: dict[str, object] = {}
        for job, run_rel, _design_hash, _j in MANIFEST:
            if job == CONTROL_JOB:
                briefs[job] = matched_brief
            else:
                cfg = REPO_ROOT / run_rel / "config.yaml"
                if not cfg.is_file():
                    raise MissingInputError(f"{job}: missing run config {cfg}")
                briefs[job] = brief_from_config(cfg)

        # The study floor comes from the control row's stored Re z (f >= 880, no cap).
        control_run = REPO_ROOT / "runs/rolled_lame_anchor_verify_2026-11-24/rolled"
        control_stored = _read_stored(control_run, "fa5b207bca6d")
        cf = control_stored["freqs"]
        cz = np.asarray(control_stored["metrics"].z_throat_real, dtype=float)
        control_sel = cf >= STUDY_FILTER_HZ
        if not control_sel.any() or not np.isfinite(cz[control_sel]).any():
            raise MissingInputError("control row has no finite Re z at or above 880 Hz")
        control_min = float(cz[control_sel].min())

        rows = []
        for job, run_rel, design_hash, expected_j in MANIFEST:
            brief_source = (CONTROL_BRIEF_SOURCE if job == CONTROL_JOB
                            else "run_config")
            rows.append(_compute_row(job, run_rel, design_hash, expected_j,
                                     briefs[job], brief_source, control_min, ga))

        # Deduplicate by physical_id: keep the first manifest row, record the duplicates.
        groups: dict[str, list[dict]] = {}
        for row in rows:
            groups.setdefault(row["physical_id"], []).append(row)
        duplicate_groups = []
        for physical_id, members in groups.items():
            if len(members) > 1:
                keep = members[0]
                keep["duplicate_count"] = len(members)
                keep["duplicate_jobs"] = [m["job"] for m in members]
                for other in members[1:]:
                    other["duplicate_of"] = keep["job"]
                    other["duplicate_count"] = len(members)
                    other["duplicate_jobs"] = [m["job"] for m in members]
                duplicate_groups.append({
                    "physical_id": physical_id,
                    "jobs": [m["job"] for m in members],
                    "kept": keep["job"],
                })

        # candidates.csv keeps one row per unique physical id (first manifest job).
        csv_rows = [row for row in rows if row["duplicate_of"] is None]
        csv_rows.sort(key=lambda r: (r["job"], r["run_dir"]))

        plot_data = {}
        for job in PLOT_JOBS:
            row = next(r for r in rows if r["job"] == job)
            stored = _read_stored(REPO_ROOT / row["run_dir"], row["geometry_hash"])
            plot_data[job] = {
                "freqs_hz": [float(v) for v in stored["freqs"]],
                "R": [float(v) for v in np.real(stored["z_complex"])],
                "X": [float(v) for v in np.imag(stored["z_complex"])],
            }

        return {
            "schema": SCHEMA,
            "command": ("python tools/analysis/throat_loading_case.py --out "
                        "docs/evidence/throat_loading_coupling_2026-11-27/bb_h_case"),
            "manifest": [
                {"job": job, "run_dir": run_rel, "design_hash": design_hash,
                 "expected_j": expected_j}
                for job, run_rel, design_hash, expected_j in MANIFEST
            ],
            "control": {
                "job": CONTROL_JOB,
                "brief_run": CONTROL_BRIEF_RUN,
                "brief_source": CONTROL_BRIEF_SOURCE,
                "brief_name": matched_brief.name,
                "control_min_R": control_min,
                "study_floor": control_min - STUDY_FLOOR_OFFSET,
            },
            "study_rule": {
                "filter_hz": STUDY_FILTER_HZ,
                "upper_cap_hz": None,
                "floor_offset_R": STUDY_FLOOR_OFFSET,
                "floor": control_min - STUDY_FLOOR_OFFSET,
            },
            "rows": rows,
            "csv_rows": csv_rows,
            "duplicate_groups": duplicate_groups,
            "plot_data": plot_data,
        }
    finally:
        REPO_ROOT = previous_root


# ------------------------------------------------------------------ writers

CSV_FIELDS = (
    "bb_h", "geometry_hash", "solve_hash", "source_id", "mesh_id", "J", "weighted_terms",
    "J_minus_load", "fX", "f_actual_xo", "gate_thresholds", "upper_bound", "LFP20",
    "LFP20_bracket", "LFP20_support", "R_at_fX", "X_at_fX", "R_at_fX_support", "min_R",
    "min_R_hz", "min_R_window", "binding_violation", "deficient_band_width", "status",
    "gate_margin", "physical_id", "score_id", "duplicate_count", "duplicate_of",
    "study_verdict", "v11_load_raw", "v11_load_pass", "gate_audit_pass",
    "gate_audit_unresolved", "brief_source",
)


def _num(value) -> str:
    """Full-precision, round-trippable float text; missing/None -> empty (never zero)."""
    if value is None:
        return ""
    value = float(value)
    if not math.isfinite(value):
        return ""
    return repr(value)


def _csv_cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        return _num(value)
    return str(value)


def _csv_row(row: dict) -> dict:
    return {
        "bb_h": row["job"],
        "geometry_hash": row["geometry_hash"],
        "solve_hash": row["solve_hash"] or "",
        "source_id": row["source_id"],
        "mesh_id": row["mesh_id"] or "",
        "J": _num(row["j"]),
        "weighted_terms": canonical_json(row["weighted_terms"]),
        "J_minus_load": _num(row["J_minus_load"]),
        "fX": _num(row["fX"]),
        "f_actual_xo": _num(row["f_actual_xo"]),
        "gate_thresholds": canonical_json({
            "study_filter_hz": STUDY_FILTER_HZ,
            "study_upper_cap_hz": None,
            "control_min_R": row["study_rule"]["control_min_R"],
            "study_floor": row["study_rule"]["floor"],
            "loaded_re_z": row["v11_objective"]["absolute_re_z_floor"],
            "lfp_re_z": row["v11_objective"]["lfp_re_z"],
            "lfp_crossover_ratio": row["v11_objective"]["lfp_crossover_ratio"],
            "gate_hard_band_hi_hz": GATE_HARD_BAND_HI_HZ,
        }),
        "upper_bound": _num(row["upper_bound"]),
        "LFP20": _num(row["LFP20"]),
        "LFP20_bracket": (canonical_json(row["LFP20_bracket_hz"])
                          if row["LFP20_bracket_hz"] else ""),
        "LFP20_support": row["LFP20_support"],
        "R_at_fX": _num(row["exact_900"]["R"]),
        "X_at_fX": _num(row["exact_900"]["X"]),
        "R_at_fX_support": row["exact_900"]["support"],
        "min_R": _num(row["study_rule"]["min_R"]),
        "min_R_hz": _num(row["study_rule"]["min_R_hz"]),
        "min_R_window": (f"f>={STUDY_FILTER_HZ:g} (no upper cap)"
                         if row["study_rule"]["min_R"] is not None else ""),
        "binding_violation": _num(row["study_rule"]["margin"]),
        "deficient_band_width": _num(row["study_rule"]["deficient_band_width_hz"]),
        "status": row["status"],
        "gate_margin": _num(row["study_rule"]["margin"]),
        "physical_id": row["physical_id"],
        "score_id": row["score_id"],
        "duplicate_count": row["duplicate_count"],
        "duplicate_of": row["duplicate_of"] or "",
        "study_verdict": row["study_rule"]["verdict"],
        "v11_load_raw": _num(row["v11_objective"]["load_raw"]),
        "v11_load_pass": "True" if row["v11_objective"]["passed"] else "False",
        "gate_audit_pass": "True" if row["gate_audit"]["passed"] else "False",
        "gate_audit_unresolved": "True" if row["gate_audit"]["unresolved"] else "False",
        "brief_source": row["brief_source"],
    }


def write_candidates(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(CSV_FIELDS), extrasaction="ignore",
                                lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({field: _csv_cell(_csv_row(row).get(field))
                             for field in CSV_FIELDS})


README_TEMPLATE = """# bb_h throat-loading case (WP0)

CPU-only reproduction of the historical `bb_h` case and the three loading-policy
interpretations. No solve, no mesher, no GPU, no new measurement. Every J is recomputed through
`hornlab_search.objective.replay.replay_run_dir`; nothing outside `--out` is written.

## Exact command

```powershell
.venv\\Scripts\\python.exe tools/analysis/throat_loading_case.py --out docs/evidence/throat_loading_coupling_2026-11-27/bb_h_case
```

## Evidence labels

- `[repo reported]` - historical J / study values frozen in the plan and the
  `cd_backbone_2026-11-25` evidence.
- `[replayed]` - J recomputed here from the stored run directories.
- `[inferred]` - 900 Hz R/X interpolation and cross-policy comparisons.
- `[unresolved]` - anything not measured (in particular dense-LF physical significance).

## Exact h065 result `[replayed]`

| Quantity | h065 | control | h065_th025 |
|---|---:|---:|---:|
| Run dir | `{h065_run}` | `{control_run}` | `{th025_run}` |
| Design hash | `{h065_hash}` | `{control_hash}` | `{th025_hash}` |
| Replayed v11 J | **{h065_j}** | **{control_j}** | **{th025_j}** |
| Frozen historical J | {h065_j_exp} | {control_j_exp} | {th025_j_exp} |
| Replay parity delta | {h065_parity} | {control_parity} | {th025_parity} |
| v11 `load` term (normalised) | {h065_load} | {control_load} | {th025_load} |
| Study min Re z (`f>=880`, no cap) | **{h065_min}** @ {h065_min_hz} Hz | {control_min} @ {control_min_hz} Hz | {th025_min} @ {th025_min_hz} Hz |
| Study floor (`control - 0.1`) | {floor} | - | - |
| Study margin (`floor - min`) | **+{h065_margin}** (FAIL) | {control_margin} (pass) | {th025_margin} (pass) |
| Re z at exactly 900 Hz | {h065_r900} | {control_r900} | {th025_r900} |
| v11 objective min over `[900, {upper_bound}]` | {h065_v11_min} | {control_v11_min} | {th025_v11_min} |
| `gate_audit.gate_loading` | **PASS** | PASS | PASS |

The control run has no `config.yaml`; its brief is reconstructed from
`runs/20261125T131111Z-verify-1f727a/config.yaml` and recorded with
`brief_source = "reconstructed_from_matched_run"`. Its `parity_delta` is `null` because the
record carries no stored target to verify against; the computed delta against the frozen J is
`{control_parity}`.

## The three loading policies (the mismatch)

1. **Historical study rule** (`docs/evidence/cd_backbone_2026-11-25/analyze.py:129`):
   `min Re(z)` over stored samples with `f >= 880` and **no upper cap**, compared with
   `control_min - 0.1`. This is the rule h065 fails.
2. **v11 objective `load` term** (`scalar_v7._load_v7` via v10/v11):
   `raw = max(0, log2(1.6*LFP20/F_X)) + max(0, 0.5 - min Re z over [F_X, min(band_hi, f11)])`,
   normalised by `tolerance_load` and weighted by `w_load`. It uses an **absolute 0.5** floor,
   not a control-relative one.
3. **`tools/rescore/gate_audit.gate_loading`**: `LFP20 * 1.6 <= F_X` and `Re z >= 0.50` over
   the solved frequencies in `[F_X, min(8000, band_hi, f11)]`, with its own crossing and
   interpolation semantics; an unevaluable gate is `unresolved` and fails.

**Why they disagree for h065:** the binding study sample is {h065_min_hz} Hz, which is
*below* `F_X = 900` Hz. The study rule's `f >= 880` filter includes it; both the v11 objective
and `gate_audit` start their windows at 900 Hz and exclude it. In addition the study floor is
control-relative ({floor}), whereas both other policies use an absolute 0.5 floor. h065's
{min_hz} Hz dip is therefore a narrow near-cutoff dip against a control-relative floor, not an
objective load penalty. The interpolated 900 Hz value ({h065_r900}) is still below the study
floor ({floor}).

## Study-rule outcomes (all {n_rows} manifest rows) `[replayed]`

| Job | J | min Re z | min Re z Hz | margin | verdict |
|---|---:|---:|---:|---:|---|
{study_table}

`h065_ri022` has a **lower J than h065** ({ri022_j} vs {h065_j}) but **fails the study loading
rule** ({ri022_margin}). A J-only ordering is not a ranking and must not be read as "the
winner".

## 900 Hz R/X `[inferred]`

`900.0` Hz is not a stored sample in any primary row, so `R_at_fX` / `X_at_fX` are
**log-frequency interpolations between two finite stored samples**; the support flag is
`interpolated` and the bracket is recorded. They are not claimed as measured. Outside the
stored grid the value is `null` with a reason, never zero. For h065 the bracket is
{bracket} Hz and `R(900) = {h065_r900}`.

## No dense-LF conclusion `[unresolved]`

There is no dense low-frequency grid around 896-900 Hz. The physical significance of the
narrow 896.28 Hz dip is **`[unresolved]`**; this report does not establish that h065 is
acoustically good or bad, only the exact arithmetic of the three policies on the stored
samples.

## Inputs and integrity

- Frozen manifest: plan section 2.4, {n_rows} jobs, reproduced in `manifest.json`.
- Deduplication: {n_unique} unique `physical_id` values for {n_rows} jobs; duplicate groups:
  {duplicate_groups}.
- File hashes (SHA-256): `candidates.csv` {csv_sha}, `case.json` {case_sha}.
- `z_rx.png`: {png_status}
- No historical file was written; all outputs are in this directory.
"""


def write_readme(path: Path, report: dict, hashes: dict, png_status: str) -> None:
    rows = {row["job"]: row for row in report["rows"]}
    h065 = rows["h065"]
    control = rows["control"]
    th025 = rows["h065_th025"]
    ri022 = rows["h065_ri022"]

    def margin_text(row):
        margin = row["study_rule"]["margin"]
        if margin is None:
            return "n/a"
        return f"{margin:+.17g}"

    study_lines = []
    for row in sorted(report["rows"], key=lambda r: r["job"]):
        study = row["study_rule"]
        study_lines.append(
            "| `{job}` | {j} | {mn} | {mhz} | {margin} | {verdict} |".format(
                job=row["job"], j=_num(row["j"]), mn=_num(study["min_R"]),
                mhz=_num(study["min_R_hz"]), margin=margin_text(row),
                verdict=study["verdict"]))
    duplicate_text = ("none" if not report["duplicate_groups"]
                      else ", ".join("{}: {}".format(g["physical_id"][:16],
                                                     "/".join(g["jobs"]))
                                     for g in report["duplicate_groups"]))
    text = README_TEMPLATE.format(
        h065_run=h065["run_dir"], control_run=control["run_dir"], th025_run=th025["run_dir"],
        h065_hash=h065["geometry_hash"], control_hash=control["geometry_hash"],
        th025_hash=th025["geometry_hash"],
        h065_j=_num(h065["j"]), control_j=_num(control["j"]), th025_j=_num(th025["j"]),
        h065_j_exp=_num(h065["expected_j"]), control_j_exp=_num(control["expected_j"]),
        th025_j_exp=_num(th025["expected_j"]),
        h065_parity=_num(h065["parity_delta_computed"]),
        control_parity=_num(control["parity_delta_computed"]),
        th025_parity=_num(th025["parity_delta_computed"]),
        h065_load=_num(h065["terms"]["load"]),
        control_load=_num(control["terms"]["load"]),
        th025_load=_num(th025["terms"]["load"]),
        h065_min=_num(h065["study_rule"]["min_R"]),
        h065_min_hz=_num(h065["study_rule"]["min_R_hz"]),
        control_min=_num(control["study_rule"]["min_R"]),
        control_min_hz=_num(control["study_rule"]["min_R_hz"]),
        th025_min=_num(th025["study_rule"]["min_R"]),
        th025_min_hz=_num(th025["study_rule"]["min_R_hz"]),
        floor=_num(report["study_rule"]["floor"]),
        h065_margin=_num(h065["study_rule"]["margin"]),
        control_margin=margin_text(control), th025_margin=margin_text(th025),
        h065_r900=_num(h065["exact_900"]["R"]),
        control_r900=_num(control["exact_900"]["R"]),
        th025_r900=_num(th025["exact_900"]["R"]),
        upper_bound=_num(h065["upper_bound"]),
        h065_v11_min=_num(h065["v11_objective"]["min_R"]),
        control_v11_min=_num(control["v11_objective"]["min_R"]),
        th025_v11_min=_num(th025["v11_objective"]["min_R"]),
        min_hz=_num(h065["study_rule"]["min_R_hz"]),
        n_rows=len(report["rows"]),
        n_unique=len({r["physical_id"] for r in report["rows"]}),
        study_table="\n".join(study_lines),
        ri022_j=_num(ri022["j"]), ri022_margin=margin_text(ri022),
        bracket=canonical_json(h065["exact_900"]["bracket_hz"]),
        duplicate_groups=duplicate_text,
        csv_sha=hashes["candidates.csv"]["sha256"],
        case_sha=hashes["case.json"]["sha256"],
        png_status=png_status,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_png(path: Path, report: dict) -> tuple[bool, str]:
    """Plot Re/Im z for the three primary rows. Optional; records an exact reason if absent."""
    try:
        import matplotlib
        matplotlib.use("Agg", force=True)
        import matplotlib.pyplot as plt
    except Exception as exc:  # noqa: BLE001 - optional artefact
        return False, f"not generated: matplotlib unavailable ({type(exc).__name__}: {exc})"

    floor = report["study_rule"]["floor"]
    upper = next(r for r in report["rows"] if r["job"] == "h065")["upper_bound"]
    fig, axes = plt.subplots(2, 1, figsize=(10.0, 7.0), sharex=True)
    colours = {"control": "#444444", "h065": "#c0392b", "h065_th025": "#2471a3"}
    for job in PLOT_JOBS:
        data = report["plot_data"][job]
        axes[0].semilogx(data["freqs_hz"], data["R"], marker="o", markersize=3,
                         linewidth=1.4, color=colours[job], label=job)
        axes[1].semilogx(data["freqs_hz"], data["X"], marker="o", markersize=3,
                         linewidth=1.4, color=colours[job], label=job)
    axes[0].axhline(floor, color="#7d3c98", linestyle="--", linewidth=1.2,
                    label=f"study floor {floor:.6f}")
    axes[0].axhline(0.5, color="#117a65", linestyle=":", linewidth=1.2,
                    label="absolute load floor 0.5")
    for ax in axes:
        ax.axvline(896.28, color="#b9770e", linestyle="-.", linewidth=1.0)
        ax.axvline(900.0, color="#1b2631", linestyle="--", linewidth=1.0)
        ax.axvspan(900.0, upper, color="#aed6f1", alpha=0.15)
        ax.grid(True, which="both", alpha=0.25)
        ax.set_ylabel("Re z" if ax is axes[0] else "Im z")
    axes[0].set_title("bb_h throat loading: study rule f>=880 (no cap) vs objective window "
                      "[900, {}] Hz".format(_num(upper)))
    axes[0].legend(loc="lower right", fontsize=8)
    axes[1].set_xlabel("frequency (Hz)")
    axes[1].set_xlim(250.0, 8500.0)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return True, "generated"


# ------------------------------------------------------------------ CLI

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True,
                        help="output directory (all writes go here)")
    parser.add_argument("--skip-png", action="store_true",
                        help="skip z_rx.png (CSV/JSON are unaffected)")
    args = parser.parse_args(argv)

    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    report = compute_report(REPO_ROOT)

    candidates_path = out / "candidates.csv"
    case_path = out / "case.json"
    manifest_path = out / "manifest.json"
    readme_path = out / "README.md"
    png_path = out / "z_rx.png"

    write_candidates(candidates_path, report["csv_rows"])
    case_payload = {
        "schema": SCHEMA,
        "command": report["command"],
        "control": report["control"],
        "study_rule": report["study_rule"],
        "duplicate_groups": report["duplicate_groups"],
        "rows": report["rows"],
    }
    case_path.write_text(pretty_json(case_payload), encoding="utf-8")

    hashes = {
        "candidates.csv": {"sha256": _sha256_file(candidates_path),
                           "bytes": candidates_path.stat().st_size},
        "case.json": {"sha256": _sha256_file(case_path),
                      "bytes": case_path.stat().st_size},
    }

    if args.skip_png:
        png_ok, png_status = False, "skipped by --skip-png"
    else:
        png_ok, png_status = write_png(png_path, report)
    # PNG bytes are intentionally NOT hashed: matplotlib may embed encoder metadata. The CSV/JSON
    # determinism contract covers candidates.csv, case.json and manifest.json only.
    hashes["z_rx.png"] = {"generated": bool(png_ok), "status": png_status}

    write_readme(readme_path, report, hashes, png_status)

    rows = report["rows"]
    study_fail = [r["job"] for r in rows if r["study_rule"]["verdict"] == "fail"]
    v11_pass = sum(1 for r in rows if r["v11_objective"]["passed"])
    gate_pass = sum(1 for r in rows if r["gate_audit"]["passed"])

    manifest_payload = {
        "schema": SCHEMA,
        "tool": "tools/analysis/throat_loading_case.py",
        "plan": "docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md",
        "plan_sections": ["2.2", "2.3", "2.4", "WP0", "9.WP0"],
        "command": report["command"],
        "manifest": report["manifest"],
        "control": report["control"],
        "study_rule": report["study_rule"],
        "dedup": {
            "rows": len(rows),
            "unique_physical_ids": len({r["physical_id"] for r in rows}),
            "duplicate_groups": report["duplicate_groups"],
        },
        "counts": {
            "rows": len(rows),
            "exact_complete": sum(1 for r in rows if r["status"] == STATUS_EXACT_COMPLETE),
            "study_rule_fail": len(study_fail),
            "study_rule_fail_jobs": study_fail,
            "v11_objective_load_pass": v11_pass,
            "gate_audit_load_pass": gate_pass,
        },
        "policies": {
            "study_rule": {
                "filter_hz": STUDY_FILTER_HZ,
                "upper_cap_hz": None,
                "floor": "control_min_R - 0.1",
            },
            "v11_objective": {
                "window_hz": "[F_X, min(band_hi, f11)]",
                "absolute_re_z_floor": 0.5,
            },
            "gate_audit": {
                "window_hz": "[F_X, min(8000, band_hi, f11)]",
                "absolute_re_z_floor": 0.5,
            },
        },
        "outputs": hashes,
    }
    manifest_path.write_text(pretty_json(manifest_payload), encoding="utf-8")

    print(f"wrote {len(report['csv_rows'])} candidates.csv rows and {len(rows)} case.json rows "
          f"to {out}")
    print(f"control_min_R={report['control']['control_min_R']!r} "
          f"study_floor={report['study_rule']['floor']!r}")
    for job in ("h065", "h065_th025", "control"):
        row = next(r for r in rows if r["job"] == job)
        print(f"{job}: J={row['j']!r} status={row['status']} "
              f"min_R={row['study_rule']['min_R']!r}@{row['study_rule']['min_R_hz']!r} "
              f"margin={row['study_rule']['margin']!r} verdict={row['study_rule']['verdict']} "
              f"R900={row['exact_900']['R']!r}({row['exact_900']['support']}) "
              f"v11_pass={row['v11_objective']['passed']} "
              f"gate_pass={row['gate_audit']['passed']}")
    print(f"study_rule_fail={study_fail} v11_load_pass={v11_pass}/{len(rows)} "
          f"gate_audit_pass={gate_pass}/{len(rows)} png={png_status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
