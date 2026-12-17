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

Verified-cache guard (opt-in, default OFF)
------------------------------------------
``speaker_terms_for(..., verified_cache=<guard>)`` replaces the currency predicate with the
verified one for that call: the stored case must be bound by
``preview_identity.verified_installed_key`` to the grant's declared physical inputs and to the
candidate's own request (design/box/model/score/grid).  Any refusal -- malformed grant, absent
grant, changed request, replay miss, stale evidence, unverified case -- is a blocker row with
zero solver calls, never a solve.  With ``verified_cache=None`` (every existing caller, and every
authorized campaign path) this module behaves exactly as it did before the guard existed.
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
    "CACHE_SCHEMA",
    "FITNESS_ID",
    "KAPPA",
    "KAPPA_PROVENANCE",
    "LEGACY_CACHE_SCHEMA",
    "PHYSICAL_IDENTITY_SCHEMA",
    "PRODUCER_MANIFEST_SCHEMA",
    "PhysicalIdentityError",
    "PLACEMENT_ENV",
    "PLACEMENT_BOX_KEY",
    "PLACEMENT_KEYS",
    "UNSOLVED_VALUE",
    "angle_gate",
    "box_for_run",
    "kappa_record",
    "kappa_sha",
    "legacy_speaker_case_dir",
    "legacy_speaker_identity",
    "physical_identity_digest",
    "resolved_physical_inputs",
    "speaker_case_dir",
    "speaker_fitness",
    "speaker_identity",
    "speaker_placement_of",
    "speaker_terms_for",
    "spacing_pose_offset_from_mesh",
    "spacing_pose_offset_mm",
    "verified_cache_decision",
    "verified_cache_request",
]

FITNESS_ID = "speaker_v1"
#: The score definition was amended by the owner on 2026-12-11: the delay is now the
#: phase-alignment rule at fc (cycle nearest the 600-1600 Hz group-delay fit), not a search.
SCORE_ID = "speaker_l_spk_v2"
#: v3 adds an explicit canonical physical-input manifest and digest to every new record.
CACHE_SCHEMA = "hornlab-speaker-fitness-cache-v3"
#: Historical pre-manifest records.  **Never served automatically** (2026-12-14 independent
#: audit): a v2 record cannot prove which driver exit produced it, so a legacy-compatible request
#: must not be answered from it.  The bytes are preserved read-only; historical baselines are
#: imported explicitly through ``system.installed_session.historical_field_record``.
LEGACY_CACHE_SCHEMA = "hornlab-speaker-fitness-cache-v2"
PHYSICAL_IDENTITY_SCHEMA = "hornlab-installed-physical-identity-v1"
PRODUCER_MANIFEST_SCHEMA = "hornlab-installed-producer-manifest-v1"


class PhysicalIdentityError(ValueError):
    """The resolved physical inputs of an installed case are missing, malformed or ambiguous."""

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


#: Opt-in freestanding placement (owner amendment 2026-12-15: start from vertical driver spacing).
#: The block is ``{"spacing_mm": <axis-to-axis>, "projection_mm": <foremost point ahead of the
#: baffle>[, "box": <speaker_solve.BOXES key>]}``.  The validated
#: :class:`~hornlab_search.config.SearchSettings.speaker_placement` field is authoritative; a raw
#: ``cfg.raw["search"]["speaker_placement"]`` is read too and must agree with it.  The env mirror
#: ``HORNLAB_SPEAKER_PLACEMENT`` (JSON, or ``"220,80"``) is the last fallback, for exactly the
#: reason :func:`box_for_run`'s env route exists.  Absent block == the historical flush placement,
#: byte-identical replay.
PLACEMENT_ENV = "HORNLAB_SPEAKER_PLACEMENT"
PLACEMENT_KEY = "speaker_placement"
PLACEMENT_KEYS = ("spacing_mm", "projection_mm")
#: Optional key: the pinned cabinet/woofer.  Without it the placement inherits ``box_for_run``,
#: which defaults to ``"12in"`` -- a 10in_28L design would then be placed on the wrong driver
#: height (dy off by 29 mm for the 10in_28L / 12in pair), so a search that means a specific box
#: should pin it here.
PLACEMENT_BOX_KEY = "box"

#: Quadrant code -> the mirror axes that restore the whole horn from its fundamental domain.
#: ``mirror_quarter`` runs both axes, so the quarter is handled separately.
_QUADRANT_MIRROR_AXES: dict[str, tuple[int, ...] | None] = {"1234": None, "14": (0,), "12": (1,),
                                                            "1": (0, 1)}


def _validated_placement(block, where: str) -> dict:
    """One placement block as ``{spacing_mm, projection_mm[, box]}``, or :class:`ValueError`."""
    from ..system.speaker_solve import BOXES

    if not isinstance(block, dict):
        raise ValueError(f"{where} must be a mapping with {list(PLACEMENT_KEYS)} "
                         f"(and optionally {PLACEMENT_BOX_KEY!r}), got {block!r}")
    unknown = set(block) - set(PLACEMENT_KEYS) - {PLACEMENT_BOX_KEY}
    if unknown:
        raise ValueError(f"{where}: unknown key(s) {sorted(unknown)}; expected "
                         f"{list(PLACEMENT_KEYS)} and optionally {PLACEMENT_BOX_KEY!r}")
    values: dict = {}
    for key in PLACEMENT_KEYS:
        if key not in block:
            raise ValueError(f"{where}.{key} is required")
        try:
            values[key] = float(block[key])
        except (TypeError, ValueError):
            raise ValueError(f"{where}.{key} must be a number, got {block[key]!r}") from None
        if not np.isfinite(values[key]):
            raise ValueError(f"{where}.{key} must be finite, got {block[key]!r}")
    if values["spacing_mm"] <= 0.0:
        raise ValueError(f"{where}.spacing_mm must be positive (axis-to-axis spacing), "
                         f"got {values['spacing_mm']!r}")
    if block.get(PLACEMENT_BOX_KEY) is not None:
        box = str(block[PLACEMENT_BOX_KEY]).strip()
        if box not in BOXES:
            raise ValueError(f"{where}.{PLACEMENT_BOX_KEY} {box!r} is not a wired speaker box; "
                             f"known {sorted(BOXES)}")
        values[PLACEMENT_BOX_KEY] = box
    return values


def speaker_placement_of(cfg=None) -> dict | None:
    """The opt-in ``search.speaker_placement`` block, or ``None`` for the flush placement.

    Sources, in order, and never mixed silently:

    1. ``cfg.search.speaker_placement`` (the validated config field);
    2. ``cfg.raw["search"]["speaker_placement"]`` (the same block before validation);
    3. env ``HORNLAB_SPEAKER_PLACEMENT`` (JSON, or ``"spacing,projection"``).

    When (1) and (2) are both present they must resolve to the same block; a disagreement raises
    instead of picking one.  ``spacing_mm``/``projection_mm`` are required and finite
    (``spacing_mm`` positive; ``projection_mm`` is the foremost horn point ahead of the baffle, so
    negative is behind it).  The optional ``"box"`` names the cabinet/woofer and must be a
    :data:`speaker_solve.BOXES` key; without it the caller falls back to :func:`box_for_run`.
    Any malformed block raises :class:`ValueError` with the reason: a caller must record an
    explicit refusal, never fall back to flush.

    A returned offset is a **search-derived, provisional** placement: it is not the recorded
    installed case's identity (see :func:`spacing_pose_offset_mm`).
    """
    field_block = None
    raw_block = None
    if cfg is not None:
        field_block = getattr(getattr(cfg, "search", None), "speaker_placement", None)
        raw = getattr(cfg, "raw", None)
        if isinstance(raw, dict):
            raw_search = raw.get("search")
            if isinstance(raw_search, dict):
                raw_block = raw_search.get(PLACEMENT_KEY)
    if field_block is not None and raw_block is not None:
        field_values = _validated_placement(field_block, f"search.{PLACEMENT_KEY}")
        raw_values = _validated_placement(raw_block, f"{PLACEMENT_KEY} (config raw)")
        if field_values != raw_values:
            raise ValueError(
                f"search.{PLACEMENT_KEY} disagrees between the validated search section "
                f"({field_values!r}) and the raw config ({raw_values!r}); refusing to pick one "
                "silently")
        return field_values
    if field_block is not None:
        return _validated_placement(field_block, f"search.{PLACEMENT_KEY}")
    if raw_block is not None:
        return _validated_placement(raw_block, f"{PLACEMENT_KEY} (config raw)")
    env = os.environ.get(PLACEMENT_ENV, "").strip()
    if not env:
        return None
    try:
        block = json.loads(env)
    except ValueError:
        parts = [p for p in env.replace(";", ",").split(",") if p.strip()]
        block = dict(zip(PLACEMENT_KEYS, parts))
    return _validated_placement(block, PLACEMENT_ENV)


def spacing_pose_offset_mm(points_mm, tris, tags, box: str, spacing_mm: float,
                           projection_mm: float, *, quadrants: str | None = None
                           ) -> tuple[float, float, float]:
    """The additive pose offset ``[dx, dy, dz]`` mm for one spacing-first placement.

    Exactly the 2026-12-15 handoff transform, in the centred cabinet frame, millimetres::

        horn_axis_y  = woofer_y (BOXES[box]["driver_y_m"]) + spacing_mm
        translate_y  = horn_axis_y - throat_ring_centroid_y      # THROAT vertices, never the mouth
        translate_z  = projection_mm - max(local_z)
        offset       = translate - nominal_translation_m           # additive, dx = 0

    The horn axis comes from the throat **ring centroid** (tag :data:`speaker_solve.THROAT`), not
    from the mouth midpoint: on an asymmetric horn those differ, and copying an offset across
    designs is forbidden.  ``points_mm``/``tris``/``tags`` is a built horn mesh (``tags`` are the
    per-triangle physical tags, as :func:`speaker_solve.read_mesh` returns them); when
    ``quadrants`` names a fundamental-domain mesh the surface is expanded symmetrically first, so
    the throat centroid and the envelope are those of the whole horn.

    Raises :class:`ValueError` with the reason for an unknown box, a malformed mesh, a missing
    throat tag, or a non-finite input: the caller must refuse, never assume flush.

    The result is a **provisional, search-derived** offset, not the recorded installed case's
    identity: the search mesh differs from the installed rebuild in envelope (about 5-7 um on
    X04/X08) and the float serialisation differs by roughly one ulp, so a placement-enabled
    search builds and verifies its own installed case instead of reproducing the recorded one.
    Final cases re-derive the offset through the installed build; never force bit-exact reuse.
    """
    from ..system import speaker_solve as solver

    if box not in solver.BOXES:
        raise ValueError(f"box {box!r} is not a wired speaker box; known {sorted(solver.BOXES)}")
    for name, value in (("spacing_mm", spacing_mm), ("projection_mm", projection_mm)):
        try:
            finite = np.isfinite(float(value))
        except (TypeError, ValueError):
            finite = False
        if not finite:
            raise ValueError(f"{name} must be a finite number, got {value!r}")
    if float(spacing_mm) <= 0.0:
        raise ValueError(f"spacing_mm must be positive, got {spacing_mm!r}")

    points = np.asarray(points_mm, float)
    triangles = np.asarray(tris, int)
    tri_tags = np.asarray(tags, int).ravel()
    if points.ndim != 2 or points.shape[1] != 3 or points.shape[0] == 0:
        raise ValueError(f"horn points must be (n, 3) in mm, got {points.shape}")
    if triangles.ndim != 2 or triangles.shape[1] != 3 or triangles.shape[0] != tri_tags.size:
        raise ValueError(f"need one tag per triangle: tris {triangles.shape}, "
                         f"tags {tri_tags.shape}")
    if not np.all(np.isfinite(points)):
        raise ValueError("horn points carry non-finite coordinates")

    if quadrants is not None:
        code = str(quadrants)
        if code not in _QUADRANT_MIRROR_AXES:
            raise ValueError(f"unknown quadrants {quadrants!r}; known {sorted(_QUADRANT_MIRROR_AXES)}")
        axes = _QUADRANT_MIRROR_AXES[code]
        if axes == (0, 1):
            points, triangles, tri_tags = solver.mirror_quarter(points, triangles, tri_tags)
        elif axes is not None:
            points, triangles, tri_tags = solver.mirror_axis(points, triangles, tri_tags, axes[0])

    throat = tri_tags == int(solver.THROAT)
    if not throat.any():
        raise ValueError(f"the built horn mesh has no throat (tag {int(solver.THROAT)}) triangles; "
                         "the horn axis must come from the throat ring, never a mouth midpoint")
    ring = points[np.unique(triangles[throat])]
    horn_axis_y = 1.0e3 * float(solver.BOXES[box]["driver_y_m"]) + float(spacing_mm)
    translate_y = horn_axis_y - float(ring[:, 1].mean())
    translate_z = float(projection_mm) - float(points[:, 2].max())
    nominal = np.asarray(solver.nominal_translation_m(points * 1.0e-3, box), float) * 1.0e3
    return (0.0, translate_y - float(nominal[1]), translate_z - float(nominal[2]))


def spacing_pose_offset_from_mesh(mesh_path, box: str, *, spacing_mm: float,
                                  projection_mm: float, quadrants: str | None = None
                                  ) -> tuple[float, float, float]:
    """:func:`spacing_pose_offset_mm` from a built horn ``.msh`` (metres on disk), no solver."""
    from ..system import speaker_solve as solver

    points_m, triangles, tri_tags = solver.read_mesh(Path(mesh_path))
    return spacing_pose_offset_mm(points_m * 1.0e3, triangles, tri_tags, box,
                                  spacing_mm, projection_mm, quadrants=quadrants)



def _pose_key(pose_offset_mm) -> list[float] | str:
    """Canonical ``[dx, dy, dz]`` mm for an installed pose offset, or ``"malformed"``.

    One reader for both the identity payload and the stored-record comparison: a value that cannot
    be normalised is never silently treated as the nominal placement.
    """
    from ..system.speaker_solve import normalise_pose_offset

    try:
        return [float(v) for v in normalise_pose_offset(pose_offset_mm)]
    except Exception:  # noqa: BLE001 - any unreadable offset is a refusal, not a default
        return "malformed"


def _canonical_digest(payload) -> str:
    """Canonical lossless-JSON SHA-256 (the system layer's existing digest)."""
    from ..system.preview_identity import digest

    return digest(payload)


def _plain_json(value, *, where: str):
    """Finite, lossless JSON copy used in the physical manifest (tuples become lists)."""
    try:
        encoded = json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))
    except (TypeError, ValueError) as exc:
        raise PhysicalIdentityError(f"{where} is not finite JSON: {exc}") from None
    return json.loads(encoded)


def _design_parts(design, *, design_hash: str | None = None):
    """Return ``(design_hash, proxy, family, params_sha256)`` without re-implementing the hash."""
    if design_hash is None and isinstance(design, str):
        design_hash = design
    if design_hash is None and design is not None and callable(getattr(design, "hash", None)):
        design_hash = design.hash()
    if not isinstance(design_hash, str) or not design_hash.strip():
        raise PhysicalIdentityError("a design hash/identity is required")
    design_hash = design_hash.strip()
    family = getattr(design, "family", None)
    family = family if isinstance(family, str) and family else None
    params = getattr(design, "params", None)
    params_sha = None
    if isinstance(params, dict):
        params_sha = _canonical_digest({"family": family, "params": _plain_json(
            params, where="design.params")})
    elif design is not None and not isinstance(design, str):
        # A real Design has a params mapping; a hash-only test double is still explicit (None),
        # never silently filled from the brief.
        params_sha = None

    class _HashOnlyDesign:
        def __init__(self, h):
            self._h = h

        def hash(self):
            return self._h

    proxy = design if callable(getattr(design, "hash", None)) else _HashOnlyDesign(design_hash)
    return design_hash, proxy, family, params_sha


def _portable_pose_path(value) -> str:
    """Stable identity spelling for a pose's provenance path.

    The verified-pose record carries ``horn_mesh_path`` for provenance.  That spelling must not
    change the physical identity when the same bytes are read from a frozen runtime whose
    ``system_runs``/``runs`` junctions point at the canonical checkout: normalise an absolute path
    under either canonical root to the repository-relative POSIX spelling.  Paths outside both
    roots keep their absolute spelling (the mesh sha256 remains the content authority).
    """
    from ..system import speaker_solve

    path = Path(str(value))
    if not path.is_absolute():
        return path.as_posix()
    resolved = path.resolve()
    roots: list[Path] = []
    for name in ("system_runs", "runs"):
        link = Path(speaker_solve.ROOT) / name
        try:
            roots.append(link.resolve().parent)
        except OSError:
            continue
    for root in roots:
        try:
            return resolved.relative_to(root).as_posix()
        except ValueError:
            continue
    return resolved.as_posix()


def _portable_stored_pose(value) -> dict | str:
    """A stored ``case.pose`` record with the portable provenance spelling, or ``"malformed"``.

    The case writer records the pose it actually consumed (the raw absolute ``horn_mesh_path``
    the builder resolved), while the canonical physical inputs normalise that same field with
    :func:`_portable_pose_path`.  Comparing the two records byte-for-byte therefore refused a
    physically correct solved case whose bytes never changed (R1, 2026-12-15).  Normalise the
    **read** side with the same function instead of exempting the field: every other key is
    still compared exactly, a non-string path is refused, and the mesh content hash remains the
    authority (the path spelling is provenance only).  The stored record is never mutated.
    """
    if not isinstance(value, dict):
        return "malformed"
    pose = dict(value)
    if "horn_mesh_path" in pose:
        raw = pose["horn_mesh_path"]
        if not isinstance(raw, str) or not raw.strip():
            return "malformed"
        pose["horn_mesh_path"] = _portable_pose_path(raw)
    return pose


def resolved_physical_inputs(design, cfg, *, box: str, model: str,
                             design_hash: str | None = None,
                             pose_offset_mm=None, grid: str = "search",
                             horn_epw: float | None = None,
                             f_max_hz: float | None = None,
                             placement: dict | None = None,
                             explicit_geometry: dict | None = None) -> dict:
    """Canonical resolved physical inputs for one installed build (no mesh/solve).

    Uses the authoritative resolved config/brief helpers (``config.resolved_driver_exit`` and
    ``config.resolved_source_definition``), the canonical ``mesh_spec``/``mesh_cache_key``,
    the real cabinet file digest, the installed build constants and ``speaker_solve``'s pose
    normaliser.  Missing/malformed data raises :class:`PhysicalIdentityError`; a missing exit is
    never treated as the legacy 18 mm / 2 deg exit.  Non-physical (score/DSP/target/search)
    fields are deliberately excluded so a DSP-only change keeps the same physical fields.

    ``grid`` names the explicit installed frequency grid (``"search"`` 28-pt default,
    ``"full"`` 51-pt reference); the default reproduces the existing manifest bytes exactly.
    ``horn_epw``/``f_max_hz`` bind the mesh policy actually used by the build when it differs
    from the run's ``cfg.mesh.epw`` (the stored campaign cases use horn EPW 8).  ``placement``
    binds a verified pose record; omitted, no placement key is added (historical identity).

    ``explicit_geometry`` binds a build whose horn is the caller's stored point-grid arrays
    rather than a recipe rebuild: its canonical content digest (recomputed by
    ``speaker_solve.normalise_explicit_geometry``, never trusted) is the single added field
    ``geometry["explicit_geometry"]``, which also records the arrays' ``row_span`` and the
    recipe's ``declared_span`` so a case built under one declaration is never served for the
    other.  Omitted => the payload is byte-identical to the historical manifest (no new keys).
    """
    from dataclasses import replace

    from .. import config as config_mod
    from ..system import speaker_solve

    if model not in ("half", "full"):
        raise PhysicalIdentityError(f"model must be 'half' or 'full', got {model!r}")
    if not isinstance(box, str) or box not in speaker_solve.BOXES:
        raise PhysicalIdentityError(f"unknown cabinet box {box!r}; known {sorted(speaker_solve.BOXES)}")
    explicit = None
    if explicit_geometry is not None:
        try:
            # The arrays' span governs the mesh; the recipe's declaration is bound beside it.
            explicit = speaker_solve.normalise_explicit_geometry(
                explicit_geometry, declared_span=speaker_solve.declared_row_span(cfg))
        except Exception as exc:  # noqa: BLE001 - any refused explicit geometry is an identity refusal
            raise PhysicalIdentityError(f"explicit geometry refused: {exc}") from None
    dhash, proxy, family, params_sha = _design_parts(design, design_hash=design_hash)
    try:
        driver_exit = config_mod.resolved_driver_exit(cfg)
        source_def = config_mod.resolved_source_definition(cfg)
    except Exception as exc:  # noqa: BLE001 - ConfigError and any malformed object
        raise PhysicalIdentityError(str(exc)) from None
    mesh_cfg = getattr(cfg, "mesh", None)
    if mesh_cfg is None:
        raise PhysicalIdentityError("resolved config lacks mesh settings")
    try:
        epw = float(mesh_cfg.epw if horn_epw is None else horn_epw)
        if not (epw > 0.0):
            raise ValueError("mesh.epw must be positive")
        mesh_fmax = float(speaker_solve.F_MAX_HZ if f_max_hz is None else f_max_hz)
        if not (mesh_fmax > 0.0):
            raise ValueError("f_max_hz must be positive")
        # The explicit binding is the ONLY added field: the spec (and therefore the recipe mesh
        # cache key) stays byte-identical to the neutral manifest, exactly as the declared-half
        # recipe route already leaves it.  The build's own quadrants are bound by the arrays'
        # span and recorded in ``numerical`` / ``geometry.explicit_geometry.row_span``.
        spec = replace(config_mod.mesh_spec("screen", cfg), epw=epw,
                       f_max_hz=mesh_fmax, quadrants="1")
        from ..mesh import build as mesh_build
        mesh_key = mesh_build.mesh_cache_key(proxy, spec, cfg)
        rear = float(mesh_build.rear_res_factor(cfg))
        mounting = mesh_build.mounting_of(cfg)
        if mounting is not None and not isinstance(mounting, dict):
            raise ValueError("resolved brief mounting must be a mapping or None")
        mounting = _plain_json(mounting, where="mounting") if mounting is not None else None
    except PhysicalIdentityError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise PhysicalIdentityError(f"cannot resolve mesh identity: {exc}") from None
    if not (bool(spec.source_cap_mm) == bool(source_def["radius_mm"]) and
            (source_def["radius_mm"] is None or
             float(spec.source_cap_mm) == float(source_def["radius_mm"]))):
        raise PhysicalIdentityError("mesh spec source cap disagrees with resolved brief source definition")

    pose = _pose_key(pose_offset_mm)
    if pose == "malformed":
        raise PhysicalIdentityError(f"malformed pose offset {pose_offset_mm!r}")
    if model == "half" and pose[0] != 0.0:
        raise PhysicalIdentityError(
            f"pose offset dx={pose[0]:g} mm is incompatible with the x=0 half model")

    cabinet_rel = f"cabinets/{box}/exterior.msh"
    cabinet_path = Path(speaker_solve.LIBRARY) / "cabinets" / box / "exterior.msh"
    if not cabinet_path.is_file():
        raise PhysicalIdentityError(f"cabinet mesh is missing for box {box!r}: {cabinet_path}")
    cabinet_sha = hashlib.sha256(cabinet_path.read_bytes()).hexdigest()

    try:
        grid_values = speaker_solve.installed_grid_frequencies(grid)
    except ValueError as exc:
        raise PhysicalIdentityError(str(exc)) from None
    freqs = [float(f) for f in grid_values]
    grid_id = speaker_solve.grid_id(grid_values)
    placement_payload = {
        "profile": "legacy_separate_above_centered_v1",
        "pose_offset_mm": list(pose),
        "gap_m": float(speaker_solve.GAP_M),
        "frame_origin_policy": getattr(speaker_solve, "FRAME_ORIGIN_FROZEN", "frozen_nominal"),
        "reference": "horn centred on x=0; mouth plane at z=0; rim gap above cabinet top",
    }
    if placement is not None:
        if not isinstance(placement, dict):
            raise PhysicalIdentityError("placement must be a mapping when supplied")
        pose_payload = _plain_json(placement, where="placement.verified_pose")
        if isinstance(pose_payload, dict) and "horn_mesh_path" in pose_payload:
            pose_payload["horn_mesh_path"] = _portable_pose_path(pose_payload["horn_mesh_path"])
        placement_payload["verified_pose"] = pose_payload
    half = model == "half"
    manifest = {
        "schema": PHYSICAL_IDENTITY_SCHEMA,
        "design": {"hash": dhash, "family": family, "params_sha256": params_sha},
        "driver_exit": driver_exit,
        "source": {
            **source_def,
            "source_motion": "axial",
            "excitation_tags": [int(speaker_solve.THROAT), int(speaker_solve.CONE),
                                int(speaker_solve.PORT)],
            "drive": ("one surface at a time, unit axial ACCELERATION (solver basis); "
                      "multiply by -i*omega for unit velocity"),
        },
        "geometry": {
            "mesh_spec": {
                "hash": spec.hash(),
                "epw": float(spec.epw),
                "f_max_hz": float(spec.f_max_hz),
                "quadrants": str(spec.quadrants),
                "max_triangles": int(spec.max_triangles),
                "allow_large_mesh": bool(spec.allow_large_mesh),
                "curvature_npts": float(spec.curvature_npts),
                "source_cap_mm": float(spec.source_cap_mm),
                "driver_exit": list(spec.driver_exit) if spec.driver_exit else None,
            },
            "mesh_cache_key": str(mesh_key),
            "rear_res_factor": rear,
            "mounting": mounting,
            "effective_scale": 1.0,
            "units": "metres (mesher scale_to_metres=True; solver mesh_scale=1.0)",
        },
        "placement": placement_payload,
        "cabinet": {
            "box": box,
            "box_parameters": _plain_json(speaker_solve.BOXES[box], where="cabinet.box_parameters"),
            "cabinet_mesh_relpath": cabinet_rel,
            "cabinet_mesh_sha256": cabinet_sha,
        },
        "numerical": {
            "model": model,
            "half": half,
            "quadrants": speaker_solve.HALF_QUADRANTS if half else "1234",
            "symmetry_plane": speaker_solve.HALF_SYMMETRY_PLANE if half else None,
            "cabinet_snap_m": float(speaker_solve.HALF_CABINET_SNAP_M) if half else None,
            "grid_id": grid_id,
            "n_frequencies": len(freqs),
            "frequencies_hz": freqs,
            "frequencies_sha256": _canonical_digest(freqs),
            "solver": {
                "backend": "beat_cuda",
                "source_motion": "axial",
                "cuda_fused": True,
                "angle_count": 73,
                "balloon_points": 2048,
                "distance_m": float(speaker_solve.DISTANCE_M),
                "gmres_tol": 1e-05,
                "mesh_scale": 1.0,
            },
        },
    }
    if explicit is not None:
        # Additive binding only: the content digest of the supplied arrays (recomputed above) is
        # part of the identity, so an explicit build can never share a case with the neutral
        # recipe build of the same design.  Absent => the historical bytes are unchanged.
        manifest["geometry"]["explicit_geometry"] = speaker_solve.explicit_geometry_binding(explicit)
    return manifest


def physical_identity_digest(physical_inputs: dict) -> str:
    """Full 64-hex SHA-256 digest of a canonical physical-input manifest."""
    if not _physical_manifest_ok(physical_inputs):
        raise PhysicalIdentityError("malformed physical-input manifest")
    return _canonical_digest(physical_inputs)


def _physical_manifest_ok(manifest) -> bool:
    """Structural validation: a manifest missing/malformed fields is never a cache hit."""
    if not isinstance(manifest, dict) or manifest.get("schema") != PHYSICAL_IDENTITY_SCHEMA:
        return False
    try:
        design = manifest.get("design")
        exit_ = manifest.get("driver_exit")
        source = manifest.get("source")
        geometry = manifest.get("geometry")
        placement = manifest.get("placement")
        cabinet = manifest.get("cabinet")
        numerical = manifest.get("numerical")
        if not all(isinstance(x, dict) for x in
                   (design, exit_, source, geometry, placement, cabinet, numerical)):
            return False
        if not isinstance(design.get("hash"), str) or not design["hash"].strip():
            return False
        if exit_.get("status") != "resolved" and "radius_mm" not in exit_:
            return False
        r, a = exit_.get("radius_mm"), exit_.get("angle_deg")
        if isinstance(r, bool) or not isinstance(r, (int, float)):
            return False
        if isinstance(a, bool) or not isinstance(a, (int, float)):
            return False
        if not (0.0 < float(r) < 100.0) or not (0.0 <= float(a) < 45.0):
            return False
        if not isinstance(exit_.get("legacy"), bool) or not isinstance(exit_.get("source"), str):
            return False
        if not isinstance(source.get("cap"), (str, int, float)) or isinstance(source.get("cap"), bool):
            return False
        if not isinstance(geometry.get("mesh_cache_key"), str) or not geometry["mesh_cache_key"]:
            return False
        if geometry.get("effective_scale") != 1.0:
            return False
        if not isinstance(geometry.get("mesh_spec"), dict):
            return False
        if "explicit_geometry" in geometry:
            # The explicit-geometry binding is hash-only: a missing/malformed digest, kind, shape
            # or span means the manifest cannot describe the arrays it claims, so it is refused.
            explicit = geometry["explicit_geometry"]
            if not isinstance(explicit, dict):
                return False
            if not isinstance(explicit.get("sha256"), str) or len(explicit["sha256"]) != 64:
                return False
            if not isinstance(explicit.get("kind"), str) or not explicit["kind"].strip():
                return False
            shape = explicit.get("shape")
            if not isinstance(shape, list) or len(shape) != 3 or not all(
                    isinstance(v, int) and not isinstance(v, bool) and v > 0 for v in shape):
                return False
            if explicit.get("row_span") not in ("quarter", "half"):
                return False
            if explicit.get("declared_span") not in ("quarter", "half"):
                return False
            outer = explicit.get("outer_points_sha256")
            if outer is not None and (not isinstance(outer, str) or len(outer) != 64):
                return False
        if not isinstance(placement.get("pose_offset_mm"), list) or len(placement["pose_offset_mm"]) != 3:
            return False
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool)
                   for v in placement["pose_offset_mm"]):
            return False
        if not isinstance(cabinet.get("box"), str) or not isinstance(cabinet.get("box_parameters"), dict):
            return False
        if not isinstance(cabinet.get("cabinet_mesh_sha256"), str) or len(cabinet["cabinet_mesh_sha256"]) != 64:
            return False
        if numerical.get("model") not in ("half", "full"):
            return False
        if not isinstance(numerical.get("grid_id"), str) or not numerical.get("grid_id"):
            return False
        if not isinstance(numerical.get("solver"), dict):
            return False
        freqs = numerical.get("frequencies_hz")
        if not isinstance(freqs, list) or not freqs:
            return False
        if numerical.get("n_frequencies") != len(freqs):
            return False
        from ..system.speaker_solve import grid_id as _grid_id
        if numerical.get("grid_id") != _grid_id(freqs):
            return False
        if "verified_pose" in placement and not isinstance(placement["verified_pose"], dict):
            return False
        # canonical JSON/finite check catches NaN/inf/None-alternatives
        _canonical_digest(manifest)
        return True
    except Exception:  # noqa: BLE001 - any malformed manifest is a refusal
        return False


def _legacy_reuse_justified(physical_inputs: dict) -> bool:
    """Whether a pre-manifest v2 record may be served for this explicit physical request.

    Historical records cannot prove their driver exit.  They are reused read-only only for the
    explicit legacy (18 mm, 2 deg) default source (auto cap, no mounting, 0 curvature, nominal
    pose); any other request refuses legacy reuse and solves into a new physical identity dir.
    """
    if not _physical_manifest_ok(physical_inputs):
        return False
    from ..system.speaker_solve import installed_grid_id

    if physical_inputs["numerical"].get("grid_id") != installed_grid_id():
        return False
    exit_ = physical_inputs["driver_exit"]
    source = physical_inputs["source"]
    geo = physical_inputs["geometry"]
    return (exit_.get("legacy") is True
            and source.get("cap") == "auto" and source.get("radius_mm") is None
            and geo.get("mounting") is None
            # An explicit-geometry request is a different surface from the historical case; a
            # pre-manifest record never proves it, so it is never served for one.
            and geo.get("explicit_geometry") is None
            and float(geo["mesh_spec"].get("curvature_npts", 0.0) or 0.0) == 0.0
            and float(geo["mesh_spec"].get("source_cap_mm", 0.0) or 0.0) == 0.0
            and physical_inputs["placement"].get("pose_offset_mm") == [0.0, 0.0, 0.0])


def _identity_payload(box: str, model: str, pose_offset_mm=None,
                      physical_identity: str | None = None,
                      grid: str | None = None,
                      physical_inputs: dict | None = None) -> dict:
    """The sharding payload; non-nominal physical fields enter explicitly."""
    from ..system.speaker_solve import installed_grid_id_for

    if physical_inputs is not None and _physical_manifest_ok(physical_inputs):
        grid_id = str(physical_inputs["numerical"]["grid_id"])
    else:
        grid_id = installed_grid_id_for(grid or "search")
    payload = {"cache_schema": CACHE_SCHEMA, "score_id": SCORE_ID, "grid_id": grid_id,
               "box": str(box), "model": str(model)}
    pose = _pose_key(pose_offset_mm)
    if pose != [0.0, 0.0, 0.0]:
        payload["pose_offset_mm"] = pose
    payload["physical_identity"] = physical_identity if physical_identity else "unresolved"
    return payload


def _resolve_identity(design, cfg, *, box: str, model: str,
                      design_hash: str | None = None, pose_offset_mm=None,
                      physical_identity: str | None = None,
                      physical_inputs: dict | None = None,
                      grid: str = "search", horn_epw: float | None = None,
                      f_max_hz: float | None = None,
                      placement: dict | None = None):
    if physical_identity is not None:
        if not isinstance(physical_identity, str) or not physical_identity:
            raise PhysicalIdentityError("physical identity must be a non-empty string")
        return physical_identity
    if physical_inputs is not None:
        return physical_identity_digest(physical_inputs)
    if cfg is not None:
        manifest = resolved_physical_inputs(design, cfg, box=box, model=model,
                                            design_hash=design_hash,
                                            pose_offset_mm=pose_offset_mm, grid=grid,
                                            horn_epw=horn_epw, f_max_hz=f_max_hz,
                                            placement=placement)
        return physical_identity_digest(manifest)
    return None


def speaker_identity(box: str, model: str, *, pose_offset_mm=None,
                     physical_identity: str | None = None,
                     physical_inputs: dict | None = None,
                     cfg=None, design=None, design_hash: str | None = None,
                     grid: str | None = None, horn_epw: float | None = None,
                     f_max_hz: float | None = None,
                     placement: dict | None = None) -> str:
    """Short digest of every non-design input of a stored case (v3 physical identity)."""
    if physical_identity is None:
        physical_identity = _resolve_identity(
            design, cfg, box=box, model=model, design_hash=design_hash,
            pose_offset_mm=pose_offset_mm, physical_inputs=physical_inputs,
            grid=grid or "search", horn_epw=horn_epw, f_max_hz=f_max_hz,
            placement=placement)
    payload = _identity_payload(box, model, pose_offset_mm, physical_identity,
                                grid=grid, physical_inputs=physical_inputs)
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def legacy_speaker_identity(box: str, model: str) -> str:
    """Historical v2 sharding digest (pre driver-exit / physical manifest)."""
    from ..system.speaker_solve import installed_grid_id

    payload = {"cache_schema": LEGACY_CACHE_SCHEMA, "score_id": SCORE_ID,
               "grid_id": installed_grid_id(), "box": str(box), "model": str(model)}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def speaker_case_dir(cache_root, design_hash: str, *, box: str, model: str,
                     pose_offset_mm=None, physical_identity: str | None = None,
                     physical_inputs: dict | None = None, cfg=None, design=None,
                     grid: str | None = None, horn_epw: float | None = None,
                     f_max_hz: float | None = None,
                     placement: dict | None = None) -> Path:
    """``<cache root>/speaker_cases/<physical identity>/<design_hash>``.

    The **last** path component is exactly the design hash (smoke_check reads case_dir.name).
    """
    if physical_identity is None:
        physical_identity = _resolve_identity(
            design, cfg, box=box, model=model, design_hash=design_hash,
            pose_offset_mm=pose_offset_mm, physical_inputs=physical_inputs,
            grid=grid or "search", horn_epw=horn_epw, f_max_hz=f_max_hz,
            placement=placement)
    ident = speaker_identity(box, model, pose_offset_mm=pose_offset_mm,
                             physical_identity=physical_identity, grid=grid,
                             physical_inputs=physical_inputs)
    return Path(cache_root) / CASE_CACHE_SUBDIR / ident / str(design_hash)


def legacy_speaker_case_dir(cache_root, design_hash: str, *, box: str, model: str) -> Path:
    """Historical v2 root for read-only compatible legacy reuse (never written by v3)."""
    return (Path(cache_root) / CASE_CACHE_SUBDIR / legacy_speaker_identity(box, model)
            / str(design_hash))


def _case_cache_root(run_dir, cache_dir) -> Path:
    return Path(cache_dir) if cache_dir is not None else Path(run_dir).parent


def _write_atomic(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".partial")
    tmp.write_bytes(payload)
    tmp.replace(path)


def _sha_file(path: Path) -> str | None:
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


#: Absolute tolerance (Hz) for "this is the requested grid".  The grids are round decimal
#: frequencies computed once and reused; 1e-6 Hz is far below any physical bandwidth and far above
#: npz/JSON serialisation noise, so it accepts the same grid written twice and refuses a different
#: one.  A matching *count* is never sufficient: 28 and 51 share neither values nor sampling.
GRID_ATOL_HZ = 1e-6


def _grid_problem(freqs, expected) -> str | None:
    """``None`` when ``freqs`` is exactly the requested grid, else a one-line reason."""
    got = np.asarray(freqs, dtype=float)
    want = np.asarray(expected, dtype=float)
    if got.ndim != 1 or want.ndim != 1 or got.size == 0 or got.shape != want.shape:
        return (f"returned {got.size} frequencies for a requested {want.size}-point grid")
    if not (np.all(np.isfinite(got)) and np.all(np.isfinite(want))):
        return "the frequency vector is not finite"
    if np.any(np.diff(got) <= 0.0):
        return "the returned frequency vector is not strictly increasing (reordered or duplicated)"
    if np.any(np.diff(want) <= 0.0):
        return "the requested frequency vector is not strictly increasing"
    if not np.allclose(got, want, rtol=0.0, atol=GRID_ATOL_HZ):
        bad = int(np.argmax(np.abs(got - want)))
        return (f"the returned grid differs from the requested grid "
                f"(index {bad}: {float(got[bad])!r} vs {float(want[bad])!r})")
    return None


def _check_grid_vector(freqs, expected, *, where: str) -> np.ndarray:
    """The returned frequency vector must be exactly the requested physical grid."""
    problem = _grid_problem(freqs, expected)
    if problem is not None:
        raise PhysicalIdentityError(f"{where}: {problem}")
    return np.asarray(freqs, dtype=float)


def _check_field_arrays(*, freqs, angles, tags, pressure, balloon, where: str) -> tuple:
    """Validate that the returned field arrays are dimensioned on the returned frequency vector."""
    f = np.asarray(freqs, dtype=float)
    a = np.asarray(angles, dtype=float)
    t = np.asarray(tags).ravel()
    pr = np.asarray(pressure)
    bl = np.asarray(balloon)
    if a.ndim != 1 or a.size < 3 or not np.all(np.isfinite(a)) or np.any(np.diff(a) <= 0.0):
        raise PhysicalIdentityError(f"{where}: the returned angle grid is malformed")
    if t.size == 0:
        raise PhysicalIdentityError(f"{where}: the solve returned no excitation tags")
    if pr.ndim != 4 or pr.shape[0] != f.size or pr.shape[1] != t.size or pr.shape[3] != a.size:
        raise PhysicalIdentityError(
            f"{where}: pressure shape {pr.shape} is inconsistent with {f.size} frequencies, "
            f"{t.size} tags and {a.size} angles")
    if bl.ndim != 3 or bl.shape[0] != f.size or bl.shape[1] != t.size:
        raise PhysicalIdentityError(
            f"{where}: balloon shape {bl.shape} is inconsistent with {f.size} frequencies and "
            f"{t.size} tags")
    if not (np.all(np.isfinite(pr)) and np.all(np.isfinite(bl))):
        raise PhysicalIdentityError(f"{where}: the returned field arrays contain non-finite values")
    return f, a, t, pr, bl


def _case_matches_physical(case: dict, physical: dict, model: str, *, legacy: bool) -> bool:
    """Compare the stored build record against the canonical resolved physical inputs."""
    if not isinstance(case, dict) or case.get("status") != "solved":
        return False
    if str(case.get("design_hash") or "") != str(physical["design"]["hash"]):
        return False
    cabinet = physical["cabinet"]
    if str(case.get("box") or "") != cabinet["box"]:
        return False
    try:
        if _plain_json(case.get("box_parameters"), where="case.box_parameters") != cabinet["box_parameters"]:
            return False
    except Exception:  # noqa: BLE001
        return False
    if legacy:
        # v2 records may predate the explicit cabinet/mesh fields; if present they must agree.
        if case.get("cabinet_mesh_sha256") is not None and                 case.get("cabinet_mesh_sha256") != cabinet["cabinet_mesh_sha256"]:
            return False
        if case.get("elements_per_wavelength") is not None and                 float(case["elements_per_wavelength"]) != float(physical["geometry"]["mesh_spec"]["epw"]):
            return False
        if case.get("f_max_hz") is not None and                 float(case["f_max_hz"]) != float(physical["geometry"]["mesh_spec"]["f_max_hz"]):
            return False
        if case.get("distance_m") is not None and                 float(case["distance_m"]) != float(physical["numerical"]["solver"]["distance_m"]):
            return False
        if case.get("frequencies") is not None and \
                int(case["frequencies"]) != int(physical["numerical"]["n_frequencies"]):
            # A legacy record written on another grid is not this request's field.  The old
            # 51/34 exemption let one grid satisfy a different requested grid; it is removed.
            return False
    else:
        if case.get("cabinet_mesh_sha256") != cabinet["cabinet_mesh_sha256"]:
            return False
        if case.get("elements_per_wavelength") is None or                 float(case["elements_per_wavelength"]) != float(physical["geometry"]["mesh_spec"]["epw"]):
            return False
        if case.get("f_max_hz") is None or                 float(case["f_max_hz"]) != float(physical["geometry"]["mesh_spec"]["f_max_hz"]):
            return False
        if case.get("distance_m") is None or                 float(case["distance_m"]) != float(physical["numerical"]["solver"]["distance_m"]):
            return False
        if case.get("frequencies") is None or not isinstance(case["frequencies"], int) or \
                int(case["frequencies"]) != int(physical["numerical"]["n_frequencies"]):
            # The stored record must declare the requested grid size, not merely a positive count.
            return False
    half = model == "half"
    if case.get("half") is not None and bool(case["half"]) != half:
        return False
    if not legacy and case.get("half") is None:
        return False
    for key, want in (("quadrants", physical["numerical"]["quadrants"]),
                      ("symmetry_plane", physical["numerical"]["symmetry_plane"])):
        if case.get(key) is not None and case.get(key) != want:
            return False
        if not legacy and case.get(key) != want:
            return False
    expected_explicit = physical["geometry"].get("explicit_geometry")
    if expected_explicit is not None:
        # The record's own binding must be exactly the manifest's: a case whose build recorded a
        # different surface (or an edited digest) is not this request's field.
        try:
            if _plain_json(case.get("explicit_geometry"),
                           where="case.explicit_geometry") != expected_explicit:
                return False
        except Exception:  # noqa: BLE001 - any unreadable binding is a refusal
            return False
    stored_pose = _pose_key(case.get("pose_offset_mm"))
    if stored_pose == "malformed" or stored_pose != physical["placement"]["pose_offset_mm"]:
        return False
    expected_pose = physical["placement"].get("verified_pose")
    if expected_pose is not None:
        # Read-boundary spelling: the stored pose keeps the absolute path the builder consumed;
        # the manifest keeps the portable spelling.  Compare the normalised read side, never by
        # exempting the key (a changed path still changes the comparison unless it resolves to
        # the same repository-relative location).
        stored_pose_record = _portable_stored_pose(case.get("pose"))
        if stored_pose_record == "malformed":
            return False
        try:
            if _plain_json(stored_pose_record, where="case.pose") != expected_pose:
                return False
        except Exception:  # noqa: BLE001 - any unreadable pose record is a refusal
            return False
    return True


def _case_producer_manifest(case: dict, physical: dict, physical_identity: str) -> dict | None:
    if not isinstance(case, dict):
        return None
    manifest = case.get("producer_manifest")
    if not isinstance(manifest, dict):
        return None
    if manifest.get("schema") != PRODUCER_MANIFEST_SCHEMA:
        return None
    if manifest.get("physical_identity") != physical_identity:
        return None
    if manifest.get("physical_inputs") != physical:
        return None
    if manifest.get("design_hash") != physical["design"]["hash"]:
        return None
    return manifest


def _cache_is_current(case_dir: Path, design_hash: str, box: str, model: str,
                      *, pose_offset_mm=None, expected_physical=None,
                      expected_physical_identity: str | None = None,
                      legacy: bool = False) -> dict | None:
    """The stored score for this design, or None when absent/stale/tampered/incompatible.

    A v3 record must carry the exact canonical physical manifest and a producer manifest whose
    recorded mesh/field hashes match the bytes on disk; the expected resolved physical inputs
    (driver exit, source cap, mesh spec/cache key, cabinet, pose, numerical constants) are
    compared when supplied.  A historical v2 record is served read-only only under explicit
    legacy justification (``_legacy_reuse_justified``), never for a missing/malformed or
    nonlegacy exit.
    """
    score_path = case_dir / "score.json"
    if not (score_path.is_file() and (case_dir / "fields.npz").is_file()):
        return None
    mesh_path = case_dir / "mesh.msh"
    if not mesh_path.is_file():
        return None
    try:
        record = json.loads(score_path.read_text(encoding="utf-8"))
        case_record = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict) or not isinstance(case_record, dict):
        return None
    from ..system.speaker_solve import installed_frequencies, installed_grid_id

    if expected_physical is not None and _physical_manifest_ok(expected_physical):
        exp_n_frequencies = int(expected_physical["numerical"]["n_frequencies"])
        exp_grid_id = str(expected_physical["numerical"]["grid_id"])
    else:
        exp_n_frequencies = int(installed_frequencies().size)
        exp_grid_id = installed_grid_id()
    mesh_sha = _sha_file(mesh_path)
    fields_sha = _sha_file(case_dir / "fields.npz")
    if not mesh_sha or not fields_sha:
        return None
    expected_fields = {
        "score_id": SCORE_ID,
        "design_hash": str(design_hash),
        "box": str(box),
        "n_frequencies": exp_n_frequencies,
        "grid_id": exp_grid_id,
        "mesh_sha256": mesh_sha,
        "model": str(model),
    }
    for key, value in expected_fields.items():
        if record.get(key) != value:
            return None
    # Read-boundary verification of the stored field bytes: the vector in fields.npz must be the
    # requested grid (values, order and finiteness), and the arrays must be dimensioned on it.  A
    # matching scalar count in score.json/case.json is never sufficient.
    expected_freqs = np.asarray(
        (expected_physical["numerical"]["frequencies_hz"]
         if expected_physical is not None and _physical_manifest_ok(expected_physical)
         else installed_frequencies()), dtype=float)
    expected_tags = ([int(t) for t in expected_physical["source"]["excitation_tags"]]
                     if expected_physical is not None and _physical_manifest_ok(expected_physical)
                     else None)
    try:
        with np.load(case_dir / "fields.npz", allow_pickle=False) as z:
            field_freqs = np.asarray(z["freqs_hz"], dtype=float)
            field_angles = np.asarray(z["angles_deg"], dtype=float)
            field_tags = [int(t) for t in np.asarray(z["channel_tags"]).ravel()]
            field_shape = tuple(int(v) for v in np.asarray(z["pressure"]).shape)
            balloon_shape = tuple(int(v) for v in np.asarray(z["balloon_pressure"]).shape)
    except Exception:  # noqa: BLE001 - unreadable fields are a miss
        return None
    if _grid_problem(field_freqs, expected_freqs) is not None:
        return None
    if field_angles.ndim != 1 or field_angles.size < 3 or np.any(np.diff(field_angles) <= 0.0) \
            or not np.any(np.abs(field_angles) <= 1e-9):
        return None
    if expected_tags is not None and field_tags != expected_tags:
        return None
    if len(field_shape) != 4 or field_shape[0] != field_freqs.size or \
            field_shape[1] != len(field_tags) or field_shape[3] != field_angles.size:
        return None
    if len(balloon_shape) != 3 or balloon_shape[0] != field_freqs.size or \
            balloon_shape[1] != len(field_tags):
        return None
    declared_solver = dict((expected_physical or {}).get("numerical", {}).get("solver") or {})
    if declared_solver.get("angle_count") is not None and \
            int(declared_solver["angle_count"]) != int(field_angles.size):
        return None
    if declared_solver.get("balloon_points") is not None and \
            int(declared_solver["balloon_points"]) != int(balloon_shape[2]):
        return None
    requested_pose = _pose_key(pose_offset_mm)
    stored_pose = _pose_key(record.get("pose_offset_mm"))
    if "malformed" in (requested_pose, stored_pose) or requested_pose != stored_pose:
        return None

    schema = record.get("cache_schema")
    if schema == LEGACY_CACHE_SCHEMA:
        justified = legacy or (expected_physical is not None and
                               _legacy_reuse_justified(expected_physical))
        if not justified:
            return None
        if expected_physical is not None:
            if not _physical_manifest_ok(expected_physical):
                return None
            if not _legacy_reuse_justified(expected_physical):
                return None
            if not _case_matches_physical(case_record, expected_physical, model, legacy=True):
                return None
        convention = str(dict(case_record.get("solver_meta") or {}).get("angle_convention", ""))
        if "horizontal" not in convention or "vertical" not in convention:
            return None
        return record
    if schema != CACHE_SCHEMA:
        return None

    stored_physical = record.get("physical_inputs")
    stored_identity = record.get("physical_identity")
    if not _physical_manifest_ok(stored_physical) or not isinstance(stored_identity, str):
        return None
    try:
        computed_identity = _canonical_digest(stored_physical)
    except Exception:  # noqa: BLE001
        return None
    if computed_identity != stored_identity:
        return None
    if expected_physical_identity is not None and stored_identity != expected_physical_identity:
        return None
    if expected_physical is not None:
        if not _physical_manifest_ok(expected_physical):
            return None
        try:
            if _canonical_digest(expected_physical) != stored_identity:
                return None
        except Exception:  # noqa: BLE001
            return None
        if stored_physical != _plain_json(expected_physical, where="expected physical inputs"):
            return None
    convention = str(dict(case_record.get("solver_meta") or {}).get("angle_convention", ""))
    if "horizontal" not in convention or "vertical" not in convention:
        return None
    if case_record.get("status") != "solved":
        return None
    if expected_physical is not None and not _case_matches_physical(case_record, expected_physical, model, legacy=False):
        return None
    if case_record.get("physical_identity") != stored_identity:
        return None
    if case_record.get("physical_inputs") != stored_physical:
        return None
    producer = _case_producer_manifest(case_record, stored_physical, stored_identity)
    if producer is None:
        return None
    if producer.get("mesh_sha256") != mesh_sha or producer.get("fields_sha256") != fields_sha:
        return None
    if record.get("fields_sha256") is not None and record.get("fields_sha256") != fields_sha:
        return None
    return record


def fields_case_record(case_dir, design_hash: str, box: str, model: str, *,
                       pose_offset_mm=None, expected_physical: dict | None = None,
                       expected_physical_identity: str | None = None) -> dict | None:
    """Validated physical **field** record for a solved case, or None.

    The physical boundary is ``case.json`` + ``mesh.msh`` + ``fields.npz`` with a v3 producer
    manifest.  It deliberately does **not** require ``score.json``: a score is a derived artifact
    that can be recomputed from the fields with zero solver calls.  This is what a session uses
    for reopen/reuse; the search cache (``_cache_is_current``) keeps its score-gated contract.

    Every bound byte is checked: canonical manifest vs identity digest, expected physical
    inputs, design/box/model/pose, producer manifest binding mesh and fields hashes, the actual
    grid vector and source tags in ``fields.npz``, and finite array shapes.  Any tamper or
    mismatch returns None (read-only; nothing is written, historical artifacts untouched).
    """
    case_dir = Path(case_dir)
    case_path = case_dir / "case.json"
    mesh_path = case_dir / "mesh.msh"
    fields_path = case_dir / "fields.npz"
    if not (case_path.is_file() and mesh_path.is_file() and fields_path.is_file()):
        return None
    if not isinstance(expected_physical, dict) or not _physical_manifest_ok(expected_physical):
        return None
    if pose_offset_mm is not None:
        # The argument is only a convenience unless it agrees with the manifest it is meant to
        # describe; an inconsistent pair must refuse rather than silently compare the manifest.
        if _pose_key(pose_offset_mm) != expected_physical["placement"].get("pose_offset_mm"):
            return None
    try:
        computed_identity = _canonical_digest(expected_physical)
    except Exception:  # noqa: BLE001
        return None
    if expected_physical_identity is not None and expected_physical_identity != computed_identity:
        return None
    try:
        case = json.loads(case_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(case, dict) or case.get("status") != "solved":
        return None
    if str(case.get("design_hash") or "") != str(design_hash) or str(case.get("box") or "") != str(box):
        return None
    if case.get("physical_identity") != computed_identity:
        return None
    stored_physical = case.get("physical_inputs")
    if not _physical_manifest_ok(stored_physical):
        return None
    try:
        if stored_physical != _plain_json(expected_physical, where="expected physical inputs"):
            return None
    except Exception:  # noqa: BLE001
        return None
    if not _case_matches_physical(case, expected_physical, model, legacy=False):
        return None
    mesh_sha = _sha_file(mesh_path)
    fields_sha = _sha_file(fields_path)
    if not mesh_sha or not fields_sha:
        return None
    mesh_record = case.get("mesh") if isinstance(case.get("mesh"), dict) else {}
    if mesh_record.get("sha256") and mesh_record.get("sha256") != mesh_sha:
        return None
    producer = _case_producer_manifest(case, stored_physical, computed_identity)
    if producer is None:
        return None
    if producer.get("mesh_sha256") != mesh_sha or producer.get("fields_sha256") != fields_sha:
        return None
    if case.get("fields_sha256") not in (None, fields_sha):
        return None
    expected_freqs = np.asarray(expected_physical["numerical"]["frequencies_hz"], dtype=float)
    expected_tags = [int(t) for t in expected_physical["source"]["excitation_tags"]]
    try:
        with np.load(fields_path, allow_pickle=False) as z:
            freqs = np.asarray(z["freqs_hz"], dtype=float)
            angles = np.asarray(z["angles_deg"], dtype=float)
            tags = [int(t) for t in np.asarray(z["channel_tags"]).ravel()]
            pressure = np.asarray(z["pressure"])
            balloon = np.asarray(z["balloon_pressure"])
    except Exception:  # noqa: BLE001
        return None
    if freqs.ndim != 1 or freqs.shape != expected_freqs.shape or \
            not np.allclose(freqs, expected_freqs, rtol=0.0, atol=1e-6):
        return None
    if angles.ndim != 1 or angles.size < 3 or np.any(np.diff(angles) <= 0.0) \
            or not np.any(np.abs(angles) <= 1e-9):
        return None
    if tags != expected_tags:
        return None
    if pressure.ndim != 4 or pressure.shape != (freqs.size, len(tags), 2, angles.size):
        return None
    if balloon.ndim != 3 or balloon.shape[0] != freqs.size or balloon.shape[1] != len(tags):
        return None
    solver = dict(expected_physical["numerical"].get("solver") or {})
    if solver.get("angle_count") is not None and int(solver["angle_count"]) != int(angles.size):
        return None
    if solver.get("balloon_points") is not None and int(solver["balloon_points"]) != int(balloon.shape[2]):
        return None
    if not (np.all(np.isfinite(pressure)) and np.all(np.isfinite(balloon))):
        return None
    solver_meta = dict(case.get("solver_meta") or {})
    convention = str(solver_meta.get("angle_convention", ""))
    if "horizontal" not in convention or "vertical" not in convention:
        return None
    return {
        "case_dir": str(case_dir), "design_hash": str(design_hash), "box": str(box),
        "model": str(model),
        "pose_offset_mm": list(case.get("pose_offset_mm") or [0.0, 0.0, 0.0]),
        "physical_identity": computed_identity, "physical_inputs": stored_physical,
        "grid_id": str(expected_physical["numerical"]["grid_id"]),
        "n_frequencies": int(freqs.size), "n_angles": int(angles.size),
        "mesh_sha256": mesh_sha, "fields_sha256": fields_sha,
        "seconds": case.get("seconds"), "dofs": case.get("dofs"),
        "solver_meta": solver_meta, "producer_manifest": producer,
        "score_present": (case_dir / "score.json").is_file(),
    }


# --------------------------------------------------------------------------- verified cache
#
# Opt-in route (B2 installed join, 2026-12-14).  ``speaker_terms_for(..., verified_cache=None)``
# -- the default, and every authorized campaign call -- takes exactly the path above: the
# ``_cache_is_current`` predicate with one solve on a miss.  Passing a ``verified_cache`` guard
# switches that same function to the fail-closed predicate below.
#
# This is a cache predicate, not a second verifier: the case bytes are bound by the existing
# inspector, ``preview_identity.verified_installed_key`` (the sibling evidence check for stage
# packets is ``preview_identity.inspect_stage_plan``; it is not re-implemented here).  A guarded
# replay never solves to discover whether evidence is good, and never serves a case whose bytes
# changed after the binding was written.

#: Schema of the binding stored next to a guarded ``score.json``.
VERIFIED_CACHE_SCHEMA = "hornlab-speaker-verified-cache-v1"

#: Blocker tokens.  Ledger vocabulary for this opt-in route only: not config keys, contract
#: fields or units.
VERIFIED_CACHE_MALFORMED = "VERIFIED_CACHE_MALFORMED"
VERIFIED_CACHE_NO_GRANT = "VERIFIED_CACHE_NO_GRANT"
VERIFIED_CACHE_REQUEST_CHANGED = "VERIFIED_CACHE_REQUEST_CHANGED"
VERIFIED_CACHE_REPLAY_MISS = "VERIFIED_CACHE_REPLAY_MISS"
VERIFIED_CACHE_STALE_EVIDENCE = "VERIFIED_CACHE_STALE_EVIDENCE"
VERIFIED_CACHE_UNVERIFIED_CASE = "VERIFIED_CACHE_UNVERIFIED_CASE"

#: The eleven physical discriminants ``preview_identity.verified_installed_key`` requires: the ten
#: ``_REQUIRED_PHYSICS`` names plus the independently retained ``fields_sha256``.
VERIFIED_CACHE_INPUT_KEYS: tuple[str, ...] = (
    "geometry", "mesh", "boundary_conditions", "sources", "solver", "precision", "symmetry",
    "frequencies", "observations", "basis", "fields_sha256",
)


def verified_cache_request(design_hash: str, box: str, model: str, *, pose_offset_mm=None,
                           physical_identity: str | None = None,
                           physical_inputs: dict | None = None,
                           cfg=None, design=None,
                           grid: str | None = None) -> dict:
    """The request a verified-cache grant is bound to (design, box, model, score, grid, pose,
    canonical physical identity).

    A guard that names a different request cannot authorize this candidate's case directory.
    ``physical_identity`` binds the resolved driver exit/source/mesh/cabinet/pose/numerical
    manifest; a request without it cannot authorize a v3 physical case.
    """
    if physical_identity is None:
        physical_identity = _resolve_identity(
            design, cfg, box=box, model=model, design_hash=design_hash,
            pose_offset_mm=pose_offset_mm, physical_inputs=physical_inputs,
            grid=grid or "search")
    payload = _identity_payload(box, model, pose_offset_mm, physical_identity,
                                grid=grid, physical_inputs=physical_inputs)
    payload["design_hash"] = str(design_hash)
    return payload


def _verified_inputs_sha(physical_inputs) -> str:
    """SHA-256 of the sorted-key JSON declarations; detects a changed declaration set."""
    payload = json.dumps(physical_inputs, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _verified_binding(case_dir: Path, *, design_hash: str, box: str, model: str,
                      physical_inputs, authorized_by: str, pose_offset_mm=None,
                      physical_identity: str | None = None) -> dict:
    """Bind one stored case to its declared physical inputs with the existing inspector."""
    from ..system.preview_identity import verified_installed_key

    physical = dict(physical_inputs)
    key = verified_installed_key(Path(case_dir), physical)
    return {"schema": VERIFIED_CACHE_SCHEMA, "verified_key": key,
            "physical_inputs_sha256": _verified_inputs_sha(physical),
            "request": verified_cache_request(design_hash, box, model,
                                              pose_offset_mm=pose_offset_mm,
                                              physical_identity=physical_identity),
            "authorized_by": str(authorized_by)}


def verified_cache_decision(*, design_hash: str, box: str, model: str, case_dir,
                            guard, pose_offset_mm=None,
                            expected_physical: dict | None = None,
                            expected_physical_identity: str | None = None,
                            cfg=None, design=None) -> dict:
    """Decide ``reuse`` / ``solve`` / ``blocked`` for one candidate; never solves or writes.

    The guard must name this candidate's full request including the canonical physical identity
    (resolved driver exit/geometry/source/cabinet/pose/numerical manifest).  A stored case must
    carry the same producer manifest and matching bytes.  Rules unchanged otherwise: malformed
    guard/missing keys -> MALFORMED; empty/absent authorized_by -> NO_GRANT; request differs ->
    REQUEST_CHANGED; replay target missing/unbound -> REPLAY_MISS; stale/tampered case ->
    STALE_EVIDENCE or UNVERIFIED_CASE.  Only an authorized no-case miss returns ``solve``.
    """

    def blocked(token: str, detail: str) -> dict:
        return {"status": "blocked", "blocker": token, "detail": str(detail)[:800],
                "verified_key": None}

    from collections.abc import Mapping

    if expected_physical is None and (cfg is not None or expected_physical_identity is not None):
        if expected_physical is None and cfg is not None:
            try:
                expected_physical = resolved_physical_inputs(
                    design, cfg, box=box, model=model, design_hash=design_hash,
                    pose_offset_mm=pose_offset_mm)
            except Exception as exc:  # noqa: BLE001
                return blocked(VERIFIED_CACHE_MALFORMED,
                               f"cannot resolve canonical physical inputs: {exc}")
    if expected_physical is not None:
        if not _physical_manifest_ok(expected_physical):
            return blocked(VERIFIED_CACHE_MALFORMED, "canonical physical manifest is malformed")
        try:
            resolved_identity = _canonical_digest(expected_physical)
        except Exception as exc:  # noqa: BLE001
            return blocked(VERIFIED_CACHE_MALFORMED, f"canonical physical manifest invalid: {exc}")
        if expected_physical_identity is not None and expected_physical_identity != resolved_identity:
            return blocked(VERIFIED_CACHE_MALFORMED,
                           "canonical physical identity disagrees with expected manifest")
        expected_physical_identity = resolved_identity
    if expected_physical_identity is None:
        return blocked(VERIFIED_CACHE_MALFORMED,
                       "canonical resolved physical identity is required for verified reuse")

    if not isinstance(guard, Mapping):
        return blocked(VERIFIED_CACHE_MALFORMED, "verified_cache guard must be a mapping")
    missing = [name for name in ("authorized_by", "request", "physical_inputs")
               if name not in guard]
    if missing:
        return blocked(VERIFIED_CACHE_MALFORMED, f"guard lacks {missing}")
    authorized_by = guard.get("authorized_by")
    if not isinstance(authorized_by, str) or not authorized_by.strip():
        return blocked(VERIFIED_CACHE_NO_GRANT,
                       "authorized_by is empty; reuse is never implied by a caller's intent")
    expected = verified_cache_request(design_hash, box, model, pose_offset_mm=pose_offset_mm,
                                      physical_identity=expected_physical_identity)
    request = guard.get("request")
    if not isinstance(request, Mapping) or dict(request) != expected:
        return blocked(VERIFIED_CACHE_REQUEST_CHANGED,
                       f"guard request {request!r} is not this candidate's {expected!r}")
    physical = guard.get("physical_inputs")
    if not isinstance(physical, Mapping):
        return blocked(VERIFIED_CACHE_MALFORMED, "physical_inputs must be a mapping")
    absent = [name for name in VERIFIED_CACHE_INPUT_KEYS if not physical.get(name)]
    if absent:
        return blocked(VERIFIED_CACHE_MALFORMED, f"physical_inputs lacks {absent}")
    try:
        inputs_sha = _verified_inputs_sha(dict(physical))
    except (TypeError, ValueError) as exc:
        return blocked(VERIFIED_CACHE_MALFORMED, f"physical_inputs are not lossless JSON: {exc}")

    case_dir = Path(case_dir)
    replay = guard.get("replay_case_dir")
    if replay is not None and Path(replay).resolve() != case_dir.resolve():
        return blocked(VERIFIED_CACHE_REQUEST_CHANGED,
                       f"replay_case_dir {replay!r} is not this request's case {case_dir}")
    if replay is not None and not case_dir.is_dir():
        return blocked(VERIFIED_CACHE_REPLAY_MISS, f"no case directory at {case_dir}")
    if not (case_dir / "score.json").is_file():
        if replay is not None:
            return blocked(VERIFIED_CACHE_REPLAY_MISS,
                           "the replay target has no score.json (never scored)")
        return {"status": "solve", "reason": "no scored case for this request",
                "verified_key": None}

    stored = _cache_is_current(case_dir, design_hash, box, model,
                               pose_offset_mm=pose_offset_mm,
                               expected_physical=expected_physical,
                               expected_physical_identity=expected_physical_identity,
                               legacy=False)
    if stored is None:
        try:
            case_check = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            case_check = None
        if not isinstance(case_check, dict) or case_check.get("status") != "solved":
            return blocked(VERIFIED_CACHE_UNVERIFIED_CASE,
                           "installed case is not a solved producer record")
        return blocked(VERIFIED_CACHE_STALE_EVIDENCE,
                       "stored score.json is not current for this request "
                       "(design/grid/score/mesh/model/physical manifest)")
    try:
        record = json.loads((case_dir / "score.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return blocked(VERIFIED_CACHE_UNVERIFIED_CASE, f"score.json is unreadable: {exc}")
    if record.get("physical_identity") != expected_physical_identity:
        return blocked(VERIFIED_CACHE_REQUEST_CHANGED,
                       "the stored case was produced for another physical identity")
    try:
        key = _verified_binding(case_dir, design_hash=design_hash, box=box, model=model,
                                physical_inputs=dict(physical),
                                authorized_by=authorized_by,
                                pose_offset_mm=pose_offset_mm,
                                physical_identity=expected_physical_identity)["verified_key"]
    except Exception as exc:  # noqa: BLE001 - every inspector refusal is a blocker
        return blocked(VERIFIED_CACHE_UNVERIFIED_CASE, f"invalid installed evidence: {exc}")
    binding = record.get("verified_cache")
    if not isinstance(binding, Mapping):
        if replay is not None:
            return blocked(VERIFIED_CACHE_REPLAY_MISS,
                           "the replay target carries no verified binding")
        return {"status": "solve", "reason": "no verified binding recorded",
                "verified_key": key}
    if binding.get("schema") != VERIFIED_CACHE_SCHEMA:
        return blocked(VERIFIED_CACHE_MALFORMED,
                       f"binding schema {binding.get('schema')!r} is not {VERIFIED_CACHE_SCHEMA!r}")
    if binding.get("verified_key") != key:
        return blocked(VERIFIED_CACHE_STALE_EVIDENCE,
                       "installed bytes or declared physical inputs changed since the binding")
    if binding.get("physical_inputs_sha256") != inputs_sha:
        return blocked(VERIFIED_CACHE_REQUEST_CHANGED,
                       "the binding was written for different physical declarations")
    if dict(binding.get("request") or {}) != expected:
        return blocked(VERIFIED_CACHE_REQUEST_CHANGED,
                       "the binding was written for another design/box/model/grid/pose/physical identity")
    return {"status": "reuse", "record": stored, "verified_key": key,
            "authorized_by": authorized_by.strip()}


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


def _producer_manifest(physical_inputs: dict, physical_identity: str, design_hash: str,
                      mesh_sha256: str | None, fields_sha256: str | None) -> dict:
    return {
        "schema": PRODUCER_MANIFEST_SCHEMA,
        "physical_identity": physical_identity,
        "physical_inputs": physical_inputs,
        "design_hash": str(design_hash),
        "mesh_sha256": mesh_sha256,
        "fields_sha256": fields_sha256,
    }


def _solve_and_store(design, cfg, *, case_dir: Path, box: str, backend, design_hash: str,
                     half: bool = True, runs_root: Path | str | None = None,
                     pose_offset_mm=None, physical_inputs: dict | None = None,
                     physical_identity: str | None = None, pose=None,
                     horn_epw: float | None = None, f_max_hz: float | None = None,
                     provenance: dict | None = None,
                     explicit_geometry: dict | None = None) -> dict:
    """Build + one installed solve + score, stored atomically; returns the cache record.

    ``runs_root`` is the lock root of the search that owns this candidate.  When a canonical
    physical manifest is supplied (the speaker_terms_for path) it is embedded in both the
    producer manifest (case.json) and the cache record (score.json), binding exit/source/mesh/
    cabinet/pose/numerical identity to the produced mesh and field bytes.  The solve frequency
    vector is taken from the manifest's resolved grid (search 28-pt by default, full 51-pt for
    reference work).  ``pose`` is a verified pose record converted by ``build_installed``;
    ``provenance`` fields (for example ``leader_run``) are recorded on the case, never hashed
    into the physical identity.  ``explicit_geometry`` (optional) supplies the horn's point-grid
    arrays to ``build_installed`` and, when the manifest is resolved here, the same binding the
    identity then carries; absent, both paths are unchanged.
    """
    from ..system import speaker_solve, speaker_score

    if physical_inputs is None and design is not None and cfg is not None:
        physical_inputs = resolved_physical_inputs(
            design, cfg, box=box, model="half" if half else "full",
            design_hash=design_hash, pose_offset_mm=pose_offset_mm,
            horn_epw=horn_epw, f_max_hz=f_max_hz, explicit_geometry=explicit_geometry)
    if physical_inputs is not None and physical_identity is None:
        physical_identity = physical_identity_digest(physical_inputs)
    if physical_inputs is not None and not _physical_manifest_ok(physical_inputs):
        raise PhysicalIdentityError("malformed physical-input manifest passed to solve")
    if physical_inputs is not None:
        freqs = np.asarray(physical_inputs["numerical"]["frequencies_hz"], dtype=float)
        if speaker_solve.grid_id(freqs) != physical_inputs["numerical"]["grid_id"]:
            raise PhysicalIdentityError("physical manifest grid_id does not match its frequencies")
    else:
        freqs = np.asarray(speaker_solve.installed_frequencies(), dtype=float)

    build_kwargs: dict = {"half": bool(half), "label": f"speaker_v1 {design_hash}"}
    if explicit_geometry is not None:
        build_kwargs["explicit_geometry"] = explicit_geometry
    if pose is not None:
        build_kwargs["pose"] = pose
    elif pose_offset_mm is not None:
        build_kwargs["pose_offset_mm"] = pose_offset_mm
    if horn_epw is not None:
        build_kwargs["horn_epw"] = float(horn_epw)
    if f_max_hz is not None:
        build_kwargs["f_max_hz"] = float(f_max_hz)

    def _check_built_pose(built) -> None:
        if pose is None or physical_inputs is None:
            return
        recorded = [float(v) for v in (built.record.get("pose_offset_mm") or ())]
        expected = [float(v) for v in physical_inputs["placement"]["pose_offset_mm"]]
        if recorded != expected:
            raise PhysicalIdentityError(
                f"built pose offset {recorded} disagrees with the resolved physical manifest {expected}")

    if physical_identity is None:
        # Direct unit-test call without a resolved config: no manifest is fabricated.
        built = speaker_solve.build_installed(design, cfg, box, case_dir, **build_kwargs)
        _check_built_pose(built)
        response, seconds = speaker_solve.solve_installed(
            built.mesh_path, built.info, freqs,
            built.frame_origin_m, speaker_solve.DISTANCE_M,
            backend=backend, manage_worker=False, runs_root=runs_root)
        if response.channel_pressure is None or response.channel_sphere_pressure is None:
            raise RuntimeError("the installed solve returned no per-tag complex fields")
        # Refuse to publish a field that is not on the requested grid, before any byte is written.
        returned = _check_grid_vector(response.freqs_hz, freqs, where="solve_installed")
        _check_field_arrays(freqs=returned, angles=response.h_angles_deg,
                            tags=response.channel_tags, pressure=response.channel_pressure,
                            balloon=response.channel_sphere_pressure, where="solve_installed")
        fields_tmp = case_dir / "fields.partial.npz"
        np.savez_compressed(fields_tmp, **{
            "freqs_hz": returned, "angles_deg": response.h_angles_deg,
            "channel_tags": np.asarray(response.channel_tags),
            "pressure": response.channel_pressure.astype(np.complex64),
            "balloon_dirs": response.balloon_dirs,
            "balloon_pressure": response.channel_sphere_pressure.astype(np.complex64),
            "impedance": response.impedance_matrix,
            "meta": np.array(json.dumps({k: response.meta.get(k) for k in
                ("cuda_fused", "source_motion", "spl_reference", "angle_convention", "balloon_layout")})),
        })
        fields_tmp.replace(case_dir / "fields.npz")
        record = dict(built.record)
        solver_meta = {k: response.meta.get(k) for k in
                       ("cuda_fused", "source_motion", "spl_reference", "angle_convention",
                        "balloon_layout")}
        record.update({"status": "solved", "seconds": round(float(seconds), 1),
                       "dofs": int(response.n_dof or 0),
                       "distance_m": float(speaker_solve.DISTANCE_M),
                       "frequencies": int(returned.size),
                       # No canonical physical manifest was supplied, so this record must never
                       # be served as a cache hit: mark it explicitly non-reusable.
                       "reusable": False, "physical_identity": None,
                       "tag_areas_m2": {str(k): float(v) for k, v in (response.tag_areas_m2 or {}).items()},
                       "solver_meta": solver_meta,
                       "drive": ("one surface at a time, unit axial ACCELERATION (solver basis); "
                                 "multiply by -i*omega for unit velocity")})
        _write_atomic(case_dir / "case.json", json.dumps(record, indent=1, default=str).encode())
        return {"case_dir": str(case_dir), "seconds": round(float(seconds), 1),
                "dofs": int(response.n_dof or 0), "n_frequencies": int(len(response.freqs_hz))}

    # A verified physical field for this exact identity is never rebuilt or overwritten, even when
    # the caller reached the solve path (for example because only the derived score was missing).
    # The field is the expensive evidence; the score is recomputable.
    existing_field = fields_case_record(
        case_dir, design_hash, box, "half" if half else "full", pose_offset_mm=pose_offset_mm,
        expected_physical=physical_inputs, expected_physical_identity=physical_identity)
    if existing_field is not None:
        raise PhysicalIdentityError(
            f"a verified installed field case already exists at {case_dir}; reuse it instead of "
            "rebuilding or re-solving it")
    built = speaker_solve.build_installed(design, cfg, box, case_dir, **build_kwargs)
    _check_built_pose(built)
    # Stamp the requested identity on the build record *before* the solve.  An interrupted solve
    # then leaves an unmistakable retryable CPU build ("status": "built" + this request's identity)
    # instead of an anonymous directory the session would have to refuse forever.
    try:
        pending = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
        if isinstance(pending, dict) and pending.get("status") == "built":
            pending.update({"physical_identity": physical_identity,
                            "physical_inputs": physical_inputs,
                            "grid_id": physical_inputs["numerical"]["grid_id"],
                            "n_frequencies": int(freqs.size)})
            _write_atomic(case_dir / "case.json", json.dumps(pending, indent=1, default=str).encode())
    except (OSError, ValueError):
        pass
    response, seconds = speaker_solve.solve_installed(
        built.mesh_path, built.info, freqs,
        built.frame_origin_m, speaker_solve.DISTANCE_M,
        backend=backend, manage_worker=False, runs_root=runs_root)
    if response.channel_pressure is None or response.channel_sphere_pressure is None:
        raise RuntimeError("the installed solve returned no per-tag complex fields")
    # Refuse to publish a field that is not on the requested grid, before any byte is written.
    returned = _check_grid_vector(response.freqs_hz, freqs, where="solve_installed")
    _, returned_angles, _, _, returned_balloon = _check_field_arrays(
        freqs=returned, angles=response.h_angles_deg,
        tags=response.channel_tags, pressure=response.channel_pressure,
        balloon=response.channel_sphere_pressure, where="solve_installed")
    declared_solver = dict(physical_inputs["numerical"].get("solver") or {})
    if declared_solver.get("angle_count") is not None and \
            int(declared_solver["angle_count"]) != int(returned_angles.size):
        raise PhysicalIdentityError(
            f"solve_installed: the manifest declares {declared_solver['angle_count']} angles but "
            f"the solve returned {returned_angles.size}")
    if declared_solver.get("balloon_points") is not None and \
            int(declared_solver["balloon_points"]) != int(returned_balloon.shape[2]):
        raise PhysicalIdentityError(
            f"solve_installed: the manifest declares {declared_solver['balloon_points']} balloon "
            f"points but the solve returned {returned_balloon.shape[2]}")
    arrays = {
        "freqs_hz": returned,
        "angles_deg": response.h_angles_deg,
        "channel_tags": np.asarray(response.channel_tags),
        "pressure": response.channel_pressure.astype(np.complex64),
        "balloon_dirs": response.balloon_dirs,
        "balloon_pressure": response.channel_sphere_pressure.astype(np.complex64),
        "impedance": response.impedance_matrix,
        "meta": np.array(json.dumps({k: response.meta.get(k) for k in
                                     ("cuda_fused", "source_motion", "spl_reference",
                                      "angle_convention", "balloon_layout")})),
    }
    fields_tmp = case_dir / "fields.partial.npz"
    np.savez_compressed(fields_tmp, **arrays)
    fields_tmp.replace(case_dir / "fields.npz")
    fields_sha = _sha_file(case_dir / "fields.npz")
    mesh_sha = _sha_file(case_dir / "mesh.msh")

    record = dict(built.record)
    solver_meta = {k: response.meta.get(k) for k in
                   ("cuda_fused", "source_motion", "spl_reference", "angle_convention",
                    "balloon_layout")}
    record.update({"status": "solved", "seconds": round(float(seconds), 1), "dofs": int(response.n_dof or 0),
                   "distance_m": float(speaker_solve.DISTANCE_M),
                   "frequencies": int(returned.size),
                   "grid_id": physical_inputs["numerical"]["grid_id"],
                   "n_frequencies": int(returned.size),
                   "tag_areas_m2": {str(k): float(v) for k, v in (response.tag_areas_m2 or {}).items()},
                   "solver_meta": solver_meta,
                   "drive": ("one surface at a time, unit axial ACCELERATION (solver basis); "
                             "multiply by -i*omega for unit velocity")})
    # Complete canonical case fields when a test double supplied a minimal record; a real
    # build_installed record already carries these and they are checked not to conflict.
    record.setdefault("schema", speaker_solve.SCHEMA)
    record.setdefault("box", box)
    record.setdefault("box_parameters", _plain_json(speaker_solve.BOXES[box], where="box"))
    record.setdefault("half", bool(half))
    record.setdefault("quadrants", physical_inputs["numerical"]["quadrants"])
    record.setdefault("symmetry_plane", physical_inputs["numerical"]["symmetry_plane"])
    record.setdefault("cabinet_mesh_sha256", physical_inputs["cabinet"]["cabinet_mesh_sha256"])
    record.setdefault("elements_per_wavelength", physical_inputs["geometry"]["mesh_spec"]["epw"])
    record.setdefault("f_max_hz", physical_inputs["geometry"]["mesh_spec"]["f_max_hz"])
    record.setdefault("pose_offset_mm", physical_inputs["placement"]["pose_offset_mm"])
    record.setdefault("pose_source",
                      "verified_pose" if pose is not None else
                      ("manual_offset" if _pose_key(pose_offset_mm) != [0.0, 0.0, 0.0] else "nominal"))
    for key, value in (provenance or {}).items():
        record.setdefault(str(key), value)
    record["fields_sha256"] = fields_sha
    record["physical_identity"] = physical_identity
    record["physical_inputs"] = physical_inputs
    record["producer_manifest"] = _producer_manifest(
        physical_inputs, physical_identity, design_hash, mesh_sha, fields_sha)
    _write_atomic(case_dir / "case.json", json.dumps(record, indent=1, default=str).encode())
    return {"case_dir": str(case_dir), "seconds": round(float(seconds), 1),
            "dofs": int(response.n_dof or 0), "n_frequencies": int(len(response.freqs_hz))}


def _score_stored(case_dir: Path, design_dir: Path) -> "object":
    """Score the stored field; re-scoring never calls the solver."""
    from ..system import speaker_score

    design_dir = Path(design_dir)
    horn = design_dir if (design_dir / "response.npz").is_file() else None
    return speaker_score.score_case(case_dir, horn_response=horn)


def speaker_terms_for(design, cfg, *, run_dir, design_dir, backend, f_value: float,
                      f_terms: dict, box: str | None = None,
                      cache_dir=None, verified_cache=None,
                      pose_offset_mm=None) -> tuple[float, dict]:
    """Whole-speaker fitness for one solved candidate; never raises.

    The cached case is addressed by the canonical physical identity (v3) derived from the
    resolved config/design/box/model/pose; a missing/malformed exit or source identity is an
    explicit refusal, never a legacy default.  A pre-manifest v2 case is **never** served
    automatically: the requested configuration cannot prove which exit produced the stored
    field.  Such a miss re-solves into this request's v3 identity and records
    ``speaker_legacy_v2_refused``; the historical bytes stay readable through
    ``installed_session.historical_field_record``.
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
    except Exception as exc:  # noqa: BLE001
        terms.update({"speaker_status": "design_hash_failed", "speaker_reason": repr(exc)[:800],
                      "speaker_l_spk": None, "speaker_value": UNSOLVED_VALUE})
        return UNSOLVED_VALUE, terms
    try:
        box_name = box_for_run(cfg) if box is None else str(box)
    except Exception as exc:  # noqa: BLE001
        terms.update({"speaker_status": "box_invalid", "speaker_reason": repr(exc),
                      "speaker_l_spk": None, "speaker_value": UNSOLVED_VALUE})
        return UNSOLVED_VALUE, terms
    terms["speaker_box"] = box_name
    try:
        half = use_half_model()
    except Exception as exc:  # noqa: BLE001
        terms.update({"speaker_status": "model_invalid", "speaker_reason": repr(exc),
                      "speaker_l_spk": None, "speaker_value": UNSOLVED_VALUE})
        return UNSOLVED_VALUE, terms
    model = "half" if half else "full"
    terms["speaker_model"] = model
    if pose_offset_mm is not None:
        terms["speaker_pose_offset_mm"] = _pose_key(pose_offset_mm)
    try:
        physical_inputs = resolved_physical_inputs(
            design, cfg, box=box_name, model=model, design_hash=design_hash,
            pose_offset_mm=pose_offset_mm)
        physical_identity = physical_identity_digest(physical_inputs)
    except Exception as exc:  # noqa: BLE001 - malformed/missing source identity is a refusal
        terms.update({"speaker_status": "physical_identity_invalid",
                      "speaker_reason": f"cannot resolve installed physical identity: {exc}"[:800],
                      "speaker_l_spk": None, "speaker_value": UNSOLVED_VALUE})
        return UNSOLVED_VALUE, terms
    terms["speaker_physical_identity"] = physical_identity

    cache_root = _case_cache_root(run_dir, cache_dir)
    case_dir = speaker_case_dir(cache_root, design_hash, box=box_name, model=model,
                                pose_offset_mm=pose_offset_mm,
                                physical_identity=physical_identity)
    legacy_dir = legacy_speaker_case_dir(cache_root, design_hash, box=box_name, model=model)
    terms["speaker_case_dir"] = str(case_dir)
    reused_current = False

    binding: dict | None = None
    if verified_cache is None:
        try:
            stored = None
            if (case_dir / "score.json").is_file():
                stored = _cache_is_current(
                    case_dir, design_hash, box_name, model, pose_offset_mm=pose_offset_mm,
                    expected_physical=physical_inputs,
                    expected_physical_identity=physical_identity,
                    legacy=False)
            if stored is None and legacy_dir != case_dir and (legacy_dir / "score.json").is_file() \
                    and _legacy_reuse_justified(physical_inputs):
                # Ambiguous pre-manifest v2 bytes are never served automatically (2026-12-14
                # audit): the record cannot prove which driver exit produced it, so an 18 mm / 2
                # deg request could be answered with an alternate-exit field.  The requested
                # configuration is not evidence about the producer.  Historical fields stay
                # readable, explicitly, through installed_session.historical_field_record().
                terms["speaker_legacy_cache_refused"] = str(legacy_dir)
            if stored is None:
                # A verified physical field without a derived score is still a hit: the score is
                # recomputable from the fields with zero solver calls.  Only the BEM field needs a
                # solve.
                field_record = fields_case_record(
                    case_dir, design_hash, box_name, model, pose_offset_mm=pose_offset_mm,
                    expected_physical=physical_inputs,
                    expected_physical_identity=physical_identity)
                if field_record is not None:
                    stored = {"seconds": field_record.get("seconds"),
                              "dofs": field_record.get("dofs"),
                              "n_frequencies": field_record.get("n_frequencies"),
                              "fields_sha256": field_record.get("fields_sha256"),
                              "score_present": field_record.get("score_present")}
                    terms["speaker_field_reuse"] = True
            if stored is None:
                solved = _solve_and_store(
                    design, cfg, case_dir=case_dir, box=box_name,
                    backend=backend, design_hash=design_hash, half=half,
                    pose_offset_mm=pose_offset_mm,
                    physical_inputs=physical_inputs, physical_identity=physical_identity,
                    runs_root=_runs_root_of(run_dir))
                terms.update({"speaker_solve_seconds": solved["seconds"],
                              "speaker_solve_dofs": solved["dofs"],
                              "speaker_solve_frequencies": solved["n_frequencies"],
                              "speaker_cache": "solved"})
                if "speaker_legacy_cache_refused" in terms:
                    # Visible, not silent: the miss re-solved into this request's v3 identity.
                    terms["speaker_legacy_v2_refused"] = True
            else:
                reused_current = not terms.get("speaker_field_reuse", False)
                terms.update({"speaker_solve_seconds": stored.get("seconds"),
                              "speaker_solve_dofs": stored.get("dofs"),
                              "speaker_solve_frequencies": stored.get("n_frequencies"),
                              "speaker_cache": ("field_hit" if terms.get("speaker_field_reuse")
                                                else "hit")})
        except Exception as exc:  # noqa: BLE001
            log.warning("speaker installed solve failed for %s: %s", design_hash, exc)
            terms.update({"speaker_status": "installed_solve_failed", "speaker_reason": repr(exc)[:800],
                          "speaker_l_spk": None, "speaker_value": UNSOLVED_VALUE})
            return UNSOLVED_VALUE, terms
    else:
        try:
            decision = verified_cache_decision(
                design_hash=design_hash, box=box_name, model=model, case_dir=case_dir,
                guard=verified_cache, pose_offset_mm=pose_offset_mm,
                expected_physical=physical_inputs,
                expected_physical_identity=physical_identity)
        except Exception as exc:  # noqa: BLE001
            decision = {"status": "blocked", "blocker": VERIFIED_CACHE_MALFORMED,
                        "detail": f"guard evaluation failed: {exc!r}"[:800],
                        "verified_key": None}
        terms["speaker_verified_cache"] = decision["status"]
        terms["speaker_verified_cache_key"] = decision.get("verified_key")
        if decision["status"] == "blocked":
            terms.update({"speaker_status": "verified_cache_blocked",
                          "speaker_verified_cache_blocker": decision["blocker"],
                          "speaker_reason": f"{decision['blocker']}: {decision['detail']}"[:800],
                          "speaker_l_spk": None, "speaker_value": UNSOLVED_VALUE})
            return UNSOLVED_VALUE, terms
        if decision["status"] == "reuse":
            stored = decision["record"]
            reused_current = True
            terms.update({"speaker_solve_seconds": stored.get("seconds"),
                          "speaker_solve_dofs": stored.get("dofs"),
                          "speaker_solve_frequencies": stored.get("n_frequencies"),
                          "speaker_cache": "verified_hit"})
        else:
            # A verified physical field without a score or binding is not a physical miss: derive
            # the score from the stored field (zero solver calls) and write the binding.
            field_record = fields_case_record(
                case_dir, design_hash, box_name, model, pose_offset_mm=pose_offset_mm,
                expected_physical=physical_inputs,
                expected_physical_identity=physical_identity)
            if field_record is not None:
                reused_current = False
                terms.update({"speaker_solve_seconds": field_record.get("seconds"),
                              "speaker_solve_dofs": field_record.get("dofs"),
                              "speaker_solve_frequencies": field_record.get("n_frequencies"),
                              "speaker_verified_field_reuse": True,
                              "speaker_cache": "verified_field_reuse"})
            else:
                try:
                    solved = _solve_and_store(
                        design, cfg, case_dir=case_dir, box=box_name,
                        backend=backend, design_hash=design_hash, half=half,
                        pose_offset_mm=pose_offset_mm,
                        physical_inputs=physical_inputs, physical_identity=physical_identity,
                        runs_root=_runs_root_of(run_dir))
                except Exception as exc:  # noqa: BLE001
                    log.warning("speaker installed solve failed for %s: %s", design_hash, exc)
                    terms.update({"speaker_status": "installed_solve_failed",
                                  "speaker_reason": repr(exc)[:800],
                                  "speaker_l_spk": None, "speaker_value": UNSOLVED_VALUE})
                    return UNSOLVED_VALUE, terms
                terms.update({"speaker_solve_seconds": solved["seconds"],
                              "speaker_solve_dofs": solved["dofs"],
                              "speaker_solve_frequencies": solved["n_frequencies"],
                              "speaker_cache": "verified_solved"})
        try:
            physical = dict(verified_cache["physical_inputs"])
            physical["fields_sha256"] = hashlib.sha256(
                (case_dir / "fields.npz").read_bytes()).hexdigest()
            binding = _verified_binding(
                case_dir, design_hash=design_hash, box=box_name, model=model,
                physical_inputs=physical,
                authorized_by=str(verified_cache["authorized_by"]),
                pose_offset_mm=pose_offset_mm,
                physical_identity=physical_identity)
        except Exception as exc:  # noqa: BLE001
            terms.update({"speaker_status": "verified_cache_blocked",
                          "speaker_verified_cache_blocker": VERIFIED_CACHE_UNVERIFIED_CASE,
                          "speaker_reason": f"{VERIFIED_CACHE_UNVERIFIED_CASE}: "
                                            f"the case does not verify: {exc}"[:800],
                          "speaker_l_spk": None, "speaker_value": UNSOLVED_VALUE})
            return UNSOLVED_VALUE, terms
        terms["speaker_verified_cache_key"] = binding["verified_key"]

    try:
        score = _score_stored(case_dir, design_dir)
    except Exception as exc:  # noqa: BLE001
        log.warning("speaker score failed for %s: %s", design_hash, exc)
        terms.update({"speaker_status": "score_failed", "speaker_reason": repr(exc)[:800],
                      "speaker_l_spk": None, "speaker_value": UNSOLVED_VALUE})
        return UNSOLVED_VALUE, terms

    produced = str(dict(score.terms).get("score_id", ""))
    if produced != SCORE_ID:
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
    if reused_current:
        # Preserve historical and current cache bytes: a hit is read-only (never rewrite cache data).
        return value, terms
    from ..system.speaker_solve import installed_frequencies, installed_grid_id
    mesh_sha = _sha_file(case_dir / "mesh.msh")
    fields_sha = _sha_file(case_dir / "fields.npz")
    case_payload = {}
    try:
        case_payload = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        case_payload = {}
    cache_record = {
        "cache_schema": CACHE_SCHEMA, "score_id": SCORE_ID, "design_hash": design_hash,
        "box": box_name, "n_frequencies": int(installed_frequencies().size),
        "grid_id": installed_grid_id(),
        "mesh_sha256": mesh_sha,
        "fields_sha256": fields_sha,
        "model": model,
        "pose_offset_mm": _pose_key(pose_offset_mm),
        "physical_identity": physical_identity,
        "physical_inputs": physical_inputs,
        "score_frequencies": int(len(score.freqs_hz)),
        "seconds": terms.get("speaker_solve_seconds"),
        "dofs": terms.get("speaker_solve_dofs"),
        "l_spk": l_spk, "terms": dict(score.terms),
    }
    if isinstance(case_payload.get("producer_manifest"), dict):
        cache_record["producer_manifest_sha256"] = _canonical_digest(case_payload["producer_manifest"])
    if binding is not None:
        cache_record["verified_cache"] = binding
    _write_atomic(case_dir / "score.json", json.dumps(cache_record, indent=1,
                                                      default=str).encode())
    return value, terms
