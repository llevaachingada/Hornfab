"""``speaker_v1`` — opt-in whole-speaker research fitness (Rev 6.2 §3.3).

    speaker_v1 = L_spk + KAPPA * F

``L_spk`` is the installed speaker loss from :mod:`hornlab_search.system.speaker_score`
(score id ``speaker_l_spk_v1``, lower is better); ``F`` is the **unmodified** ``home_w1_v1``
value from :mod:`hornlab_search.search.home_fitness`.  Kappa is frozen once, on the EPW 8
calibration set, so that the spread (IQR) of ``KAPPA * F`` is half the spread of ``L_spk``:

    KAPPA = 0.5 * IQR(L_spk) / IQR(F)

The provenance record below is part of the frozen value: :func:`kappa_record` and
:func:`kappa_sha` recompute it and a test pins both, so changing ``L_spk`` (for example a new
delay grid or a new score definition) forces a *deliberate* re-freeze instead of a silent drift.

Not an objective version
------------------------
This is a research fitness, opt-in through ``search.fitness: speaker_v1`` (plan §11 OD-8).  It is
never an objective version, never appears in ``terms.J_v11`` (which keeps the v11 J), and is never
ranked against ``J`` or ``F``.  With the key absent — or set to ``home_w1_v1``/anything else —
this module is never called and the evaluation row is byte-identical to before it existed.

Angle gate (§3.3)
-----------------
A horn whose measured mean beam angle is more than ``ANGLE_TOL_DEG`` outside either coverage
window (the brief's own ``target.coverage_h_deg`` / ``coverage_v_deg``) skips the installed solve
and receives :data:`UNSOLVED_VALUE`, which is worse than any solved candidate.  The mean angle is
the W1 plane mean (profile ``816cb3e56efdf5dd``) already computed by ``home_w1_fitness``.

Cost and caching
----------------
One half-model installed solve per *design* (S1, ``system/speaker_solve.py``), scored on CPU.
The complex fields and the score are cached per design under
``<cache-dir>/speaker_cases/<identity>/<design_hash>/`` (identity = score id + installed grid + box
+ model).  The root is the run's horn cache, not the run directory, so a kill/resume *and* a
fresh-dir replay of the same config and seed re-score without re-solving, and a crossover-only
change re-scores from the stored field (§3.1).  The cache key covers the design hash, the installed
mesh sha256, the installed frequency grid, the box and the score id.  A case under an old per-run
``<run_dir>/speaker/`` root (any run before 2026-12-13) is a miss and re-solves once; nothing is ever
served from a dir without a current ``score.json``.

GPU lock
--------
``evaluate()`` runs inside the search's own ``<runs root>/.gpu.lock`` (the root is the one the
CLI took, i.e. ``--runs-dir``).  ``gpu_lock`` advertises its holder through
``HORNLAB_GPU_LOCK_OWNER``, and a nested acquisition whose env pid matches the lock file's pid
yields without touching the file - so the in-loop solve nests correctly under ``policy="refuse"``
and still refuses a genuine collision with another lane.  The nested solve therefore takes the
*same* root as the owning search (:func:`_runs_root_of`), never the repo default; a mismatch would
turn a foreign GPU holder into a 1000-point "design" row.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
from pathlib import Path

import numpy as np

log = logging.getLogger("hornlab_search.search.speaker_fitness")

__all__ = [
    "ANGLE_TOL_DEG",
    "FITNESS_ID",
    "KAPPA",
    "KAPPA_PROVENANCE",
    "UNSOLVED_VALUE",
    "angle_gate",
    "box_for_run",
    "kappa_record",
    "kappa_sha",
    "speaker_case_dir",
    "speaker_fitness",
    "speaker_identity",
    "speaker_terms_for",
]

FITNESS_ID = "speaker_v1"
#: The score definition was amended by the owner on 2026-12-11: the delay is now the
#: phase-alignment rule at fc (cycle nearest the 600-1600 Hz group-delay fit), not a search.
SCORE_ID = "speaker_l_spk_v2"
CACHE_SCHEMA = "hornlab-speaker-fitness-cache-v2"

#: Plan §3.3: "more than 5 degrees outside either window".
ANGLE_TOL_DEG = 5.0

#: Worse than any solved candidate.  The solved range is ~1.5-5 for L_spk and <=375 for
#: ``KAPPA * F`` (F is capped at 500 by ``home_fitness.FITNESS_CAP``), so 1000 is unreachable
#: by a solved candidate and still finite for the optimiser.
UNSOLVED_VALUE = 1000.0

DEFAULT_BOX = "12in"
BOX_ENV = "HORNLAB_SPEAKER_BOX"
#: In-loop installed model: the half model (default) or the full model (protocol §5 fallback,
#: owner step 4 of 2026-12-12).  ``0``/``full`` selects the full model; ``1``/``half``/absent the half.
MODEL_ENV = "HORNLAB_SPEAKER_HALF"

#: Frozen 2026-12-12 on the ``speaker_l_spk_v2`` definition (owner rule 2026-12-11).  Calibration
#: set: Home brief, 12-inch box, horn EPW 8, centred pose, W1 measured and inside the angle gate,
#: one row per horn (13 rows; HOME-A__12in dropped as a duplicate of W1-2__12in, the repeat dropped
#: as a duplicate of LEAD-500__12in).  ``IQR`` is the linear-interpolated 25th-75th percentile spread.
#: Do not edit a field without re-freezing the whole record and its test.
KAPPA_PROVENANCE: dict = {
    "formula": "kappa = 0.5 * IQR(L_spk) / IQR(F), both on the SEARCH grid",
    # Literal, never the module constant: this record was calibrated on v2 scores.
    "score_id": "speaker_l_spk_v2",
    "fitness_id": "home_w1_v1",
    "cohort": "Home brief, 12-inch box, horn EPW 8, centred pose, W1 measured and inside the gate",
    "calibration_cases": [
        "0523bad3409d__12in", "4086770a3c43__12in", "5f97d52b0b2d__12in", "7b8c0a55d1f3__12in",
        "8cebebf89fe7__12in", "HOME-B__12in", "LEAD-420__12in", "LEAD-500__12in", "W1-2__12in",
        "W1-3__12in", "c0c68e441525__12in", "d18619ed243c__12in", "ffef21b39989__12in",
    ],
    "case_list_sha16": "da386a738ae2ff22",
    "n_cases": 13,
    "fitted_on_grid": "installed search grid (28 samples; emulated from stored fields)",
    "iqr_l_spk": 0.15014722587605345,
    "iqr_f": 0.15034581943511216,
    "iqr_l_spk_full_grid": 0.08449175510432294,
    "kappa": 0.49933954412631865,
    "kappa_leave_one_out_min": 0.38270358848781555,
    "kappa_leave_one_out_max": 0.6661451006882168,
    "frozen_utc_rev6_v2": "2026-12-12",
    "evidence": "docs/evidence/campaign_rev6_2026-12-12/speaker/{grid_choice.json,cases_v2/*.json}",
    "note": ("Fitted on the grid the optimiser optimises, because the L_spk inside speaker_v1 is the "
             "search-grid L_spk. Fitting on full-grid L_spk would leave F at 0.28 of L_spk's spread "
             "instead of the intended 0.5. Leave-one-out span is 0.28 of kappa on 13 rows: the "
             "calibration is small and one case moves it, so never quote kappa beyond that "
             "resolution."),
}

KAPPA = float(KAPPA_PROVENANCE["kappa"])

#: Frozen 2026-12-12 on the v2 score, fitted on the SEARCH grid.  The status string is DERIVED from
#: the record and the live grid id so it cannot go stale again (B's S2 review, 2026-12-12: it quoted
#: the old leave-one-out range and omitted the grid id).
KAPPA_IS_FROZEN = True


def kappa_status() -> str:
    """One line: what kappa is frozen on, which grid, and its leave-one-out resolution."""
    from ..system.speaker_solve import installed_grid_id

    record = KAPPA_PROVENANCE
    return (f"frozen {record['frozen_utc_rev6_v2']} on {record['score_id']}, "
            f"grid {installed_grid_id()} ({record['fitted_on_grid']}); "
            f"leave-one-out kappa {record['kappa_leave_one_out_min']:.4f}-"
            f"{record['kappa_leave_one_out_max']:.4f}")


def kappa_record() -> dict:
    """The frozen kappa provenance record (deep copy, JSON-normalised)."""
    return json.loads(json.dumps(KAPPA_PROVENANCE, sort_keys=True))


def kappa_sha() -> str:
    """16-hex digest of :func:`kappa_record`; a re-freeze changes it, a silent edit fails the test."""
    payload = json.dumps(kappa_record(), sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()[:16]


def speaker_fitness(l_spk: float, f_value: float, *, kappa: float = KAPPA) -> float:
    """``L_spk + kappa * F``; refuses non-finite inputs rather than returning a silent NaN."""
    l_spk = float(l_spk)
    f_value = float(f_value)
    if not (np.isfinite(l_spk) and np.isfinite(f_value)):
        raise ValueError(f"speaker_v1 needs finite terms, got L_spk={l_spk!r}, F={f_value!r}")
    return l_spk + float(kappa) * f_value


def _windows(cfg) -> dict[str, float]:
    """Coverage windows (total included angle, degrees) from the brief's own target block."""
    brief = getattr(cfg, "brief", None) or {}
    target = brief.get("target") if isinstance(brief, dict) else None
    if not isinstance(target, dict):
        return {}
    out = {}
    for axis in ("h", "v"):
        value = target.get(f"coverage_{axis}_deg")
        if isinstance(value, (int, float)) and np.isfinite(float(value)) and float(value) > 0:
            out[axis] = float(value)
    return out


def angle_gate(f_terms: dict, cfg) -> tuple[bool, dict]:
    """Whether the horn may be installed; ``(passed, terms)``; never raises.

    ``passed`` is True when both plane means sit inside their window +- ``ANGLE_TOL_DEG``.
    A missing coverage window cannot be gated, so the gate reports ``gate_status``
    ``"unwindowed"`` and lets the candidate be scored (the promotion gate is a separate, later
    check).  An **unmeasured** plane mean is refused before the solve (owner rule 2026-12-11):
    ``gate_status`` ``"unmeasured"`` and ``passed`` False.
    """
    windows = _windows(cfg)
    terms: dict = {
        "speaker_gate_tol_deg": ANGLE_TOL_DEG,
        "speaker_window_h_deg": windows.get("h"),
        "speaker_window_v_deg": windows.get("v"),
    }
    means = {axis: f_terms.get(f"w1_{axis}_mean_deg") for axis in ("h", "v")}
    for axis, value in means.items():
        terms[f"speaker_mean_{axis}_deg"] = value
    if not windows:
        terms["speaker_gate_status"] = "unwindowed"
        terms["speaker_gate_reason"] = "brief target has no coverage_h_deg/coverage_v_deg"
        return True, terms
    missing = [axis for axis in ("h", "v") if axis not in windows]
    if missing:
        terms["speaker_gate_status"] = "unwindowed"
        terms["speaker_gate_reason"] = f"brief target lacks coverage for {missing}"
        return True, terms
    unmeasured = [axis for axis in ("h", "v") if means[axis] is None]
    if unmeasured:
        # Owner rule 2026-12-11: an unmeasured plane mean is refused BEFORE the solve, never
        # silently scored.  A horn whose angle cannot be measured cannot pass the constant-angle
        # gate, so it cannot be a speaker candidate.
        terms["speaker_gate_status"] = "unmeasured"
        terms["speaker_gate_reason"] = f"W1 mean angle unavailable for {unmeasured}; refused"
        return False, terms
    outside = {}
    for axis in ("h", "v"):
        delta = float(means[axis]) - float(windows[axis])
        terms[f"speaker_window_delta_{axis}_deg"] = delta
        if abs(delta) > ANGLE_TOL_DEG:
            outside[axis] = delta
    if outside:
        terms["speaker_gate_status"] = "failed"
        terms["speaker_gate_reason"] = (
            "mean angle more than "
            f"{ANGLE_TOL_DEG:g} deg outside the window: "
            + ", ".join(f"{a}_{'high' if d > 0 else 'low'} by {abs(d):.2f} deg"
                        for a, d in sorted(outside.items())))
        return False, terms
    terms["speaker_gate_status"] = "passed"
    terms["speaker_gate_reason"] = ""
    return True, terms


def use_half_model() -> bool:
    """Whether the in-loop installed solve uses the half model (default) or the full model.

    Protocol §5 fallback: if half-model parity keeps failing, the same search runs on the full
    model with fewer candidates.  ``0``/``full`` selects the full model, ``1``/``half``/absent the
    half model; anything else is refused rather than guessed.
    """
    raw = os.environ.get(MODEL_ENV, "").strip().lower()
    if raw in ("", "1", "half", "true", "yes"):
        return True
    if raw in ("0", "full", "false", "no"):
        return False
    raise ValueError(f"unknown {MODEL_ENV}={raw!r}; use 1/half or 0/full")


def box_for_run(cfg=None) -> str:
    """Which cabinet/woofer the installed solve uses.

    Order: ``search.speaker_box`` (only if a future amendment adds the field) -> env
    ``HORNLAB_SPEAKER_BOX`` -> ``"12in"``.  The env route exists because the search block is a
    validated dataclass and a new key is a contract amendment, not a code change.
    """
    from ..system.speaker_solve import BOXES

    value = getattr(getattr(cfg, "search", None), "speaker_box", None) \
        or os.environ.get(BOX_ENV) or DEFAULT_BOX
    value = str(value).strip()
    if value not in BOXES:
        raise ValueError(f"unknown speaker box {value!r}; known {sorted(BOXES)}")
    return value


CASE_CACHE_SUBDIR = "speaker_cases"


def speaker_identity(box: str, model: str) -> str:
    """Short digest of every non-design input of a stored case.

    The case root is sharded by this digest so two searches that differ in score definition, grid,
    box or model can never read each other's files.  It is a *sharding* key only:
    :func:`_cache_is_current` stays the authority that decides whether a stored case may be served.
    """
    from ..system.speaker_solve import installed_grid_id

    payload = {"cache_schema": CACHE_SCHEMA, "score_id": SCORE_ID, "grid_id": installed_grid_id(),
               "box": str(box), "model": str(model)}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def speaker_case_dir(cache_root, design_hash: str, *, box: str, model: str) -> Path:
    """``<cache root>/speaker_cases/<identity>/<design_hash>``.

    The root is the run's horn cache (``--cache-dir``), not the run directory, so a *fresh-dir*
    replay of the same config and seed re-scores from the stored cases instead of re-solving them
    (S3 replay criterion, see ``S3_REPLAY_ROOT_CAUSE_2026-12-13.md``).  The **last** path component
    is exactly the design hash: ``smoke_check.py`` derives it from ``case_dir.name``.
    """
    return Path(cache_root) / CASE_CACHE_SUBDIR / speaker_identity(box, model) / str(design_hash)


def _case_cache_root(run_dir, cache_dir) -> Path:
    """The shared case root: the run's horn cache when known, else the search's runs root.

    ``cache_dir`` is ``EvalContext.cache_dir`` (the CLI's ``--cache-dir``, default ``<repo>/cache``).
    A one-off ``evaluate()`` without a context has none; the runs root still gives one shared root
    per search tree, which keeps a replay on that same tree a cache hit.
    """
    return Path(cache_dir) if cache_dir is not None else Path(run_dir).parent


def _write_atomic(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".partial")
    tmp.write_bytes(payload)
    tmp.replace(path)


def _cache_is_current(case_dir: Path, design_hash: str, box: str, model: str) -> dict | None:
    """The stored score for this design, or None when it is absent/stale.

    The identity covers the design hash, the box, the installed frequency grid, the score id and
    the **installed mesh sha256** (owner rule 2026-12-11): a case whose mesh bytes changed is never
    served from an older score, even if the design hash and box still match.
    """
    score_path = case_dir / "score.json"
    if not (score_path.is_file() and (case_dir / "fields.npz").is_file()):
        return None
    mesh_path = case_dir / "mesh.msh"
    if not mesh_path.is_file():
        return None
    try:
        record = json.loads(score_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    from ..system.speaker_solve import installed_frequencies, installed_grid_id

    expected = {
        "cache_schema": CACHE_SCHEMA,
        "score_id": SCORE_ID,
        "design_hash": str(design_hash),
        "box": str(box),
        "n_frequencies": int(installed_frequencies().size),
        "grid_id": installed_grid_id(),
        "mesh_sha256": hashlib.sha256(mesh_path.read_bytes()).hexdigest(),
        "model": str(model),
    }
    for key, value in expected.items():
        if record.get(key) != value:
            return None
    # The score refuses a case whose solver_meta does not declare the H/V planes; a cache entry
    # written before that field existed must be re-solved, not re-scored into a penalty.
    case_path = case_dir / "case.json"
    try:
        case_record = json.loads(case_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    convention = str(dict(case_record.get("solver_meta") or {}).get("angle_convention", ""))
    if "horizontal" not in convention or "vertical" not in convention:
        return None
    return record


def _runs_root_of(run_dir) -> Path:
    """The runs root whose ``.gpu.lock`` the search that owns *run_dir* holds.

    ``run_dir`` is always ``<runs root>/<run id>`` (``hornlab_search.search.rundir``), and the
    CLI takes its lock at ``--runs-dir/.gpu.lock``.  The in-loop installed solve must nest under
    that same lock: with a non-default ``--runs-dir`` it used to fall back to ``<repo>/runs``,
    miss the reentrancy match and refuse against whatever held the repo lock (smoke
    ``20261212T171750Z-screen-b62d67``: `GpuBusyError` -> ``installed_solve_failed`` ->
    J=1000 -> ``strict_uneligible_seed``, no design row).
    """
    return Path(run_dir).parent


def _solve_and_store(design, cfg, *, case_dir: Path, box: str, backend, design_hash: str,
                     half: bool = True, runs_root: Path | str | None = None) -> dict:
    """Build + one installed solve + score, stored atomically; returns the cache record.

    ``runs_root`` is the lock root of the search that owns this candidate (see
    :func:`_runs_root_of`); ``None`` keeps the standalone default (``<repo>/runs``).
    """
    from ..system import speaker_solve, speaker_score

    built = speaker_solve.build_installed(design, cfg, box, case_dir, half=bool(half),
                                          label=f"speaker_v1 {design_hash}")
    response, seconds = speaker_solve.solve_installed(
        built.mesh_path, built.info, speaker_solve.installed_frequencies(),
        built.frame_origin_m, speaker_solve.DISTANCE_M,
        backend=backend, manage_worker=False, runs_root=runs_root)
    if response.channel_pressure is None or response.channel_sphere_pressure is None:
        raise RuntimeError("the installed solve returned no per-tag complex fields")
    arrays = {
        "freqs_hz": response.freqs_hz,
        "angles_deg": response.h_angles_deg,
        "channel_tags": np.asarray(response.channel_tags),
        "pressure": response.channel_pressure.astype(np.complex64),
        "balloon_dirs": response.balloon_dirs,
        "balloon_pressure": response.channel_sphere_pressure.astype(np.complex64),
        "impedance": response.impedance_matrix,
        # The solver's own meta, so a cached field can still be audited after the solve process is
        # gone (the score refuses a case whose solver_meta does not declare the H/V planes).
        "meta": np.array(json.dumps({k: response.meta.get(k) for k in
                                     ("cuda_fused", "source_motion", "spl_reference",
                                      "angle_convention", "balloon_layout")})),
    }
    fields_tmp = case_dir / "fields.partial.npz"
    np.savez_compressed(fields_tmp, **arrays)
    fields_tmp.replace(case_dir / "fields.npz")

    record = dict(built.record)
    solver_meta = {k: response.meta.get(k) for k in
                   ("cuda_fused", "source_motion", "spl_reference", "angle_convention",
                    "balloon_layout")}
    record.update({"status": "solved", "seconds": round(float(seconds), 1), "dofs": int(response.n_dof or 0),
                   "distance_m": float(speaker_solve.DISTANCE_M),
                   "frequencies": int(len(response.freqs_hz)),
                   "tag_areas_m2": {str(k): float(v) for k, v in (response.tag_areas_m2 or {}).items()},
                   "solver_meta": solver_meta,
                   "drive": ("one surface at a time, unit axial ACCELERATION (solver basis); "
                             "multiply by -i*omega for unit velocity")})
    _write_atomic(case_dir / "case.json", json.dumps(record, indent=1, default=str).encode())
    return {"case_dir": str(case_dir), "seconds": round(float(seconds), 1),
            "dofs": int(response.n_dof or 0), "n_frequencies": int(len(response.freqs_hz))}


def _score_stored(case_dir: Path, design_dir: Path) -> "object":
    """Score the stored field; re-scoring never calls the solver.

    The standalone horn response is taken from the candidate's own design dir when it is there
    (the in-loop case); otherwise the score module's own resolver finds it by design hash.
    """
    from ..system import speaker_score

    design_dir = Path(design_dir)
    horn = design_dir if (design_dir / "response.npz").is_file() else None
    return speaker_score.score_case(case_dir, horn_response=horn)


def speaker_terms_for(design, cfg, *, run_dir, design_dir, backend, f_value: float,
                      f_terms: dict, box: str | None = None,
                      cache_dir=None) -> tuple[float, dict]:
    """Whole-speaker fitness for one solved candidate; never raises.

    Returns ``(value, terms)``.  ``value`` is ``UNSOLVED_VALUE`` whenever the horn is gated out,
    the installed solve fails, or the score cannot be computed — each with its own
    ``speaker_status``/``speaker_reason`` so a failure is never a silent zero.

    ``cache_dir`` is the run's horn cache root (``EvalContext.cache_dir``); the stored installed
    case lives there, shared across runs, so a fresh-dir replay hits instead of re-solving.
    """
    terms: dict = {"fitness_id": FITNESS_ID, "speaker_score_id": SCORE_ID,
                   "speaker_kappa": KAPPA, "speaker_kappa_sha": kappa_sha(),
                   "speaker_kappa_frozen": KAPPA_IS_FROZEN, "speaker_kappa_status": kappa_status(),
                   "speaker_f_value": float(f_value)}
    passed, gate = angle_gate(f_terms, cfg)
    terms.update(gate)
    if not passed:
        terms.update({"speaker_status": "angle_gate_failed", "speaker_l_spk": None,
                      "speaker_value": UNSOLVED_VALUE})
        return UNSOLVED_VALUE, terms

    try:
        design_hash = design.hash()
    except Exception as exc:  # noqa: BLE001 - a broken design is a penalty row, not a crash
        terms.update({"speaker_status": "design_hash_failed", "speaker_reason": repr(exc)[:800],
                      "speaker_l_spk": None, "speaker_value": UNSOLVED_VALUE})
        return UNSOLVED_VALUE, terms
    try:
        box_name = box_for_run(cfg) if box is None else str(box)
    except Exception as exc:  # noqa: BLE001 - a bad box selector is a candidate failure
        terms.update({"speaker_status": "box_invalid", "speaker_reason": repr(exc),
                      "speaker_l_spk": None, "speaker_value": UNSOLVED_VALUE})
        return UNSOLVED_VALUE, terms
    terms["speaker_box"] = box_name
    try:
        half = use_half_model()
    except Exception as exc:  # noqa: BLE001 - a bad model selector is a candidate failure
        terms.update({"speaker_status": "model_invalid", "speaker_reason": repr(exc),
                      "speaker_l_spk": None, "speaker_value": UNSOLVED_VALUE})
        return UNSOLVED_VALUE, terms
    model = "half" if half else "full"
    terms["speaker_model"] = model
    case_dir = speaker_case_dir(_case_cache_root(run_dir, cache_dir), design_hash,
                                box=box_name, model=model)
    terms["speaker_case_dir"] = str(case_dir)

    try:
        stored = _cache_is_current(case_dir, design_hash, box_name, model)
        if stored is None:
            solved = _solve_and_store(design, cfg, case_dir=case_dir, box=box_name,
                                      backend=backend, design_hash=design_hash, half=half,
                                      runs_root=_runs_root_of(run_dir))
            terms.update({"speaker_solve_seconds": solved["seconds"],
                          "speaker_solve_dofs": solved["dofs"],
                          "speaker_solve_frequencies": solved["n_frequencies"],
                          "speaker_cache": "solved"})
        else:
            terms.update({"speaker_solve_seconds": stored.get("seconds"),
                          "speaker_solve_dofs": stored.get("dofs"),
                          "speaker_solve_frequencies": stored.get("n_frequencies"),
                          "speaker_cache": "hit"})
    except Exception as exc:  # noqa: BLE001 - a failed solve is a penalty row, not a crash
        log.warning("speaker installed solve failed for %s: %s", design_hash, exc)
        terms.update({"speaker_status": "installed_solve_failed", "speaker_reason": repr(exc)[:800],
                      "speaker_l_spk": None, "speaker_value": UNSOLVED_VALUE})
        return UNSOLVED_VALUE, terms

    try:
        score = _score_stored(case_dir, design_dir)
    except Exception as exc:  # noqa: BLE001
        log.warning("speaker score failed for %s: %s", design_hash, exc)
        terms.update({"speaker_status": "score_failed", "speaker_reason": repr(exc)[:800],
                      "speaker_l_spk": None, "speaker_value": UNSOLVED_VALUE})
        return UNSOLVED_VALUE, terms

    produced = str(dict(score.terms).get("score_id", ""))
    if produced != SCORE_ID:
        # Integrity guard (owner rule 2026-12-11): never present a superseded definition under
        # the current id.  speaker_score.py must produce SCORE_ID before this fitness is usable.
        terms.update({"speaker_status": "score_id_mismatch", "speaker_l_spk": None,
                      "speaker_reason": f"score module produced {produced!r}, fitness expects {SCORE_ID!r}",
                      "speaker_value": UNSOLVED_VALUE})
        return UNSOLVED_VALUE, terms

    l_spk = float(score.l_spk)
    value = speaker_fitness(l_spk, f_value)
    choice = score.choice
    terms.update({
        "speaker_status": "solved",
        "speaker_reason": "",
        "speaker_l_spk": l_spk,
        "speaker_l_spk_installed_only": float(score.terms.get("l_spk_installed_only", float("nan"))),
        "speaker_value": value,
        "speaker_xo_hz": float(getattr(choice, "xo_hz", float("nan"))),
        "speaker_crossover_type": str(getattr(choice, "crossover_type", "")),
        "speaker_delay_ms": float(getattr(choice, "relative_delay_ms", float("nan"))),
        "speaker_polarity_woofer": float(getattr(choice, "polarity_woofer", float("nan"))),
    })
    from ..system.speaker_solve import installed_frequencies, installed_grid_id
    _write_atomic(case_dir / "score.json", json.dumps({
        "cache_schema": CACHE_SCHEMA, "score_id": SCORE_ID, "design_hash": design_hash,
        "box": box_name, "n_frequencies": int(installed_frequencies().size),
        "grid_id": installed_grid_id(),
        "mesh_sha256": hashlib.sha256((case_dir / "mesh.msh").read_bytes()).hexdigest(),
        "model": model,
        "score_frequencies": int(len(score.freqs_hz)),
        "seconds": terms.get("speaker_solve_seconds"),
        "dofs": terms.get("speaker_solve_dofs"),
        "l_spk": l_spk, "terms": dict(score.terms),
    }, indent=1, default=str).encode())
    return value, terms
