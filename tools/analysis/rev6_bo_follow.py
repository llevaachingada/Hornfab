"""Rev 6.2 section 4b: TuRBO follow-up after CMA. CPU proposals only; never solves.

This is the S-lane adapter required by
``docs/evidence/campaign_rev6_2026-12-12/lanes/PROTOCOL.md`` section 4b.  It reads a
finished (or still running) screen run, proves one strict cohort identity, trains
the repository's locked scalar GP and issues trust-region (TuRBO) candidates in
the run's own search coordinates.  It does not mesh, call a solver, take the GPU
lock, or launch a search: ``hornlab_search.bo.turbo`` proposes, Lane A's runner
solves.

Why it replaces ``docs/evidence/campaign_home_2026-12-11/turbo_follow.py``
-----------------------------------------------------------------------
That adapter admitted only horns already **inside both angle windows** and
required a **0.5 deg worst-plane gain** over an in-window seed.  Searches whose
horns all miss the window (``osse_rollback``, ``biradial``) therefore held
forever, and it also demanded 100 rows.  section 4b removes exactly those three gates
and keeps every identity rule:

* **Dropped:** the in-window gate, the 0.5 deg gain gate, and the 100-row floor.
* **Kept (strict):** brief content hash, score id (objective version + fitness),
  frequency grid, mesh policy (mesh/solve spec + source + fidelity), and the
  control set (ordered searched keys, pinned control values, generator spec,
  ``search.links``).  Bounds are *not* identity: a changed bound is handled by
  re-encoding each earlier solve through the current bounds and refusing only
  the rows that fall outside them, exactly as section 4b says.
* **Trigger:** ``min_rows = max(20, 3 * n_searched_controls)`` (24 for 8
  controls, 33 for 11, 60 for 20).  Every valid solve counts, including horns
  that miss an angle window; the score already penalises those and the model
  must learn from them.  Below the trigger the tool refuses with one line that
  names the shortfall.
* **Identity is proved, not assumed.**  Each row is encoded from the run's own
  recorded generator knobs (or native params), decoded back through the same
  space, and accepted only if the rebuilt design hash equals the stored one.
  Rows whose stored recipe cannot rebuild their design are typed refusals.

What is reused
--------------
``hornlab_search.bo.cohort.admit_observations`` (the row-census arm of the
cohort admission, with ``CohortAdmission`` / ``CohortRowRefusal``) does the
strict per-row identity/output/duplicate gate, the unique count and the training
set.  ``validate_cohort`` is the joined S0-catalog/R0-replay gate and does not
accept solve-journal rows, so the run path uses its row-census arm from the same
module and the same result types.  ``hornlab_search.bo.model.fit_with_retry`` is
the locked GP.
``hornlab_search.bo.turbo`` supplies ``initial_state``, ``box_bounds``,
``update_state``, ``TurboState``, ``TURBO_POLICY`` and ``LOCAL_SOBOL_N``;
``hornlab_search.bo.acquisition`` supplies the qLogNEI builder, the chunked
scorer and the stable argmax.  Nothing in ``bo/**`` is edited.

``turbo.propose_turbo`` itself cannot publish the campaign's main horn types:
its candidate validation calls ``bo.data.materialize_geometry``, which raises
``UnsupportedGeometryError: CAD/point-grid designs are unsupported by the
canonical radial surface sampler`` for every point-grid design
(``fav008_roll_v2``, ``osse_rollback``, ``sculpted_rosse_dir_v2p``).  The tool
therefore uses the same one-step loop that ``optimizer_benchmark.run_turbo``
runs — trust-region box -> scrambled Sobol -> qLogNEI -> stable argmax — because
that is the arm that produced the protocol's 3/3 matched-benchmark evidence.
The chosen vector is decoded once through the run's own space so the journal can
carry the design hash and params.

Resumability
-------------
``<out>/state.json`` is the durable state: admitted rows digest, fitted
hyperparameters, the trust-region state, the issued proposals and (for a fast
restart) the proven ``x -> stored design`` cohort cache.  A restart with no new
solve refits nothing and issues nothing; a restart with new solves replays each
outcome into the trust region exactly once (``applied``) and issues the next
indices only.  The proposal index is global and strictly increasing, so a
duplicate proposal cannot be issued from a resumed state.

Proposal file
-------------
Proposals are appended through ``tools.analysis.optimizer_benchmark.BenchmarkJournal``
(``proposal_journal.jsonl``, schema ``optimizer-benchmark-journal-v1``).  That is
the repository's only durable BO proposal interface and it is what
``Problem.solve`` / ``Problem.resume_from_journal`` already read and write; this
tool does not invent a second format.  Each ``proposed`` record carries the exact
unit vector, ordered keys, bounds and bounds/transform identity, objective and
fitness id, source, fidelity, seed, proposal index, the decoded design hash and
its params.  A record is fsynced before any runner may solve it; the runner's
resolution records (``measured`` / ``geometry_refusal`` / ...) are read back from
the run journal as the proposal's outcome.  The tool never writes a resolution.

A's runner consumes it with ``BenchmarkJournal(path).recover()``: every
``unresolved`` record is a proposal awaiting a solve, identified by
``proposal_index`` and ``design_hash``.  Dispatch its ``x``/``params`` through the
runner's own evaluator and record the outcome in the run journal.  Do not
re-journal the same index through ``optimizer_benchmark.Problem.solve``: that
class writes its own proposal record and would claim the same index/seed.

Interpreter and checkout (mandatory)
------------------------------------
Run it in the Bayesian interpreter named by
``docs/guides/BAYESIAN_STUDIES_RUNBOOK.md``: the ``.venv-bayes`` environment
(``py -3.12 -m venv .venv-bayes`` then
``.venv-bayes\\Scripts\\python.exe -m pip install -e ".[bayes,dev]"``), or the
owner's ``bayes-venv``
(``C:\\Users\\hunte\\Hrns\\oc-wt\\bo-study\\bayes-venv\\Scripts\\python.exe``);
``HORNLAB_STUDY_PYTHON`` selects another one.  The production ``.venv`` has no
BoTorch and cannot propose.

The tool **must import ``hornlab_search`` from the runtime copy (PYTHONPATH),
never from a worktree**.  ``ROOT`` is appended (not prepended) to ``sys.path`` so
an installed or ``PYTHONPATH`` runtime copy always wins; the resolved
``hornlab_search.__file__`` is printed and recorded in every report, and a
``-wt``/``forks``/``consolidation-backup`` path is reported as a worktree import.

``torch``/``botorch``/``gpytorch`` are imported only inside the lock
(``hornlab_search.bo.model``) and the acquisition builder; importing this module
never needs the Bayesian stack.

Commands
--------
    <bayes python> tools/analysis/rev6_bo_follow.py --roundtrip-check
    <bayes python> tools/analysis/rev6_bo_follow.py --time-fit --run RUN
    <bayes python> tools/analysis/rev6_bo_follow.py --run RUN --budget 60 --dry-run
    <bayes python> tools/analysis/rev6_bo_follow.py --run RUN --min-rows 24 --budget 60 \
        [--resume runs/bo_follow/<run_id>/state.json] [--batch 4] [--smoke 3] [--out DIR]

Exit codes: 0 ok / dry-run / round trip clean; 2 typed refusal (trigger,
identity, fit, proposal, a type that cannot convert); 3 unreadable run or
manifest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

#: Repo root of THIS file.  Appended, never prepended: a runtime copy of
#: ``hornlab_search`` already on PYTHONPATH (or installed editable) wins.
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

import hornlab_search  # noqa: E402  (path established above)
from hornlab_search.bo import turbo  # noqa: E402
from hornlab_search.bo.acquisition import (build_acquisition, evaluate_candidates,  # noqa: E402
                                           stable_argmax)
from hornlab_search.bo.cohort import STATUS_OK, CohortAdmission, admit_observations  # noqa: E402
from hornlab_search.bo.data import NEAR_DUPLICATE_TOL, is_near_duplicate  # noqa: E402
from hornlab_search.bo.model import fit_with_retry, predict_j  # noqa: E402
from hornlab_search.config import load_config, mesh_spec, solve_spec  # noqa: E402
from hornlab_search.design import families  # noqa: E402
from hornlab_search.design.space import DesignSpace  # noqa: E402
from hornlab_search.objective.replay import brief_content_hash  # noqa: E402
from hornlab_search.search import rundir  # noqa: E402
from hornlab_search.search.links import apply_links, reduce_space  # noqa: E402
from hornlab_search.types import Design  # noqa: E402
from tools.analysis.optimizer_benchmark import (  # noqa: E402
    JOURNAL_NAME,
    BenchmarkJournal,
    BenchmarkJournalConflict,
    BenchmarkJournalError,
    sobol as benchmark_sobol,
)

PROTOCOL = "Rev 6.2 section 4b"
TOOL = "tools/analysis/rev6_bo_follow.py"
STATE_SCHEMA = "rev6-bo-follow-state-v1"
REPORT_SCHEMA = "rev6-bo-follow-report-v1"
ROUNDTRIP_SCHEMA = "rev6-bo-follow-roundtrip-v1"
ROUNDTRIP_MANIFEST = Path(__file__).with_name("rev6_bo_follow_roundtrip.json")

#: section 4b trigger: max(20, 3 x searched controls) unique valid solves.
TRIGGER_MIN_ROWS = 20
TRIGGER_ROWS_PER_CONTROL = 3
#: The locked training-set cap (``bo/data.build_training_set`` DEFAULT_N_MAX).
TRAIN_N_MAX = 256
DEFAULT_BUDGET = 60
DEFAULT_BATCH = 1
#: Above this fraction of a solve the CPU fit/propose is considered to starve the GPU.
IDLE_CEILING = 0.20
BATCH_CANDIDATES = (1, 2, 4, 8)

WORKTREE_MARKERS = ("-wt", "forks", "consolidation-backup", "hf_stage_hunter")


class FollowRefusal(RuntimeError):
    """A typed refusal: never a fabricated cohort, fit or proposal."""


class EncodeRefusal(ValueError):
    """A stored row cannot be represented in the resolved search space."""

    def __init__(self, reason: str, detail: str | None = None):
        super().__init__(f"{reason}: {detail}" if detail else str(reason))
        self.reason = str(reason)
        self.detail = None if detail is None else str(detail)


# --------------------------------------------------------------------------- small helpers


def trigger_rows(searched_controls: int) -> int:
    """section 4b trigger: ``max(20, 3 x searched controls)`` (8 -> 24, 11 -> 33, 20 -> 60)."""
    d = int(searched_controls)
    if d < 1:
        raise ValueError("searched_controls must be >= 1")
    return max(TRIGGER_MIN_ROWS, TRIGGER_ROWS_PER_CONTROL * d)


def trigger_shortfall(n_admitted: int, floor: int, trigger: int, searched_controls: int,
                      run_label: str) -> str:
    """One-line refusal that names the shortfall (section 4b)."""
    detail = f"section 4b trigger = max({TRIGGER_MIN_ROWS}, {TRIGGER_ROWS_PER_CONTROL} x " \
             f"{int(searched_controls)} searched controls) = {int(trigger)}"
    if int(floor) != int(trigger):
        detail += f"; --min-rows {int(floor)}"
    return (f"{int(n_admitted)} unique valid solves < {int(floor)} ({detail}) "
            f"in {run_label}; short by {int(floor) - int(n_admitted)}")


def _canonical(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _sha(value) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _grid_signature(freqs) -> str | None:
    try:
        arr = np.asarray(freqs, dtype=float).reshape(-1)
    except (TypeError, ValueError):
        return None
    if arr.size == 0 or not np.all(np.isfinite(arr)):
        return None
    return hashlib.sha256(np.round(arr, 6).tobytes()).hexdigest()[:12]


def _write_json(path: Path, payload: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    tmp.replace(path)


def _read_json(path: Path) -> dict:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise FollowRefusal(f"{path}: JSON root is not an object")
    return payload


def read_ndjson(path: Path) -> tuple[list[dict], bool]:
    """Read a solve journal, tolerating one incomplete trailing line (never modify it)."""
    path = Path(path)
    data = path.read_bytes()
    if not data:
        return [], False
    complete = data.endswith(b"\n")
    payload = data if complete else data[: data.rfind(b"\n") + 1]
    text = payload.decode("utf-8-sig")
    records = []
    for line in text.splitlines():
        if line.strip():
            records.append(json.loads(line))
    return records, not complete


def imported_from() -> dict:
    """Which ``hornlab_search`` this process actually imported, and a worktree warning."""
    path = Path(hornlab_search.__file__).resolve()
    text = str(path)
    marker = next((m for m in WORKTREE_MARKERS if m in text), None)
    return {"hornlab_search_file": text, "worktree_marker": marker,
            "warning": (f"hornlab_search imported from a worktree path ({marker}); "
                        "the tool must import the runtime copy via PYTHONPATH" if marker else None)}


def _fitness_name(cfg) -> str:
    return str(getattr(cfg.search, "fitness", "") or "")


def fitness_id(cfg) -> str:
    return f"objective-v{int(cfg.objective_version)}:{_fitness_name(cfg) or 'native'}"


def _bounds_dict(space) -> dict:
    return {str(key): {"lo": float(b.lo), "hi": float(b.hi), "log": bool(b.log),
                       "search": bool(b.search)}
            for key, b in sorted(space.bounds.items())}


def _identity_hashes(space, cfg, keys) -> dict:
    """The same payloads ``optimizer_benchmark.Problem._identity`` journals."""
    config_sha = rundir.config_sha(cfg.raw)
    bounds_payload = {"ordered_keys": list(keys), "bounds": _bounds_dict(space),
                      "config_sha": config_sha, "space": type(space).__name__,
                      "objective_version": int(cfg.objective_version),
                      "fitness": _fitness_name(cfg)}
    transform_payload = {"space": type(space).__name__, "config_sha": config_sha,
                         "generator": getattr(cfg, "generator", None),
                         "brief_content_hash": (brief_content_hash(cfg.brief)
                                                if cfg.brief else None),
                         "objective_version": int(cfg.objective_version),
                         "fitness": _fitness_name(cfg)}
    return {"config_sha": config_sha,
            "bounds_identity": _sha(bounds_payload),
            "transform_identity": _sha(transform_payload)}


def _pinned_values(space, cfg) -> dict:
    """Values of non-searched controls; part of the control-set identity."""
    out = {}
    for key, bound in sorted(space.bounds.items()):
        if bound.search:
            continue
        try:
            if hasattr(space, "seed_knobs"):
                out[str(key)] = float(space.seed_knobs[key])
            else:
                out[str(key)] = float(families.param_get(space.family, space.seed.params, key))
        except (KeyError, TypeError, ValueError, AttributeError):
            out[str(key)] = None
    return out


# --------------------------------------------------------------------------- one run


@dataclass
class RowNote:
    """One typed row decision; never a fabricated observation."""

    run: str
    n: object
    reason: str
    detail: str | None = None

    def to_dict(self) -> dict:
        return {"run": self.run, "n": self.n, "reason": self.reason, "detail": self.detail}


@dataclass
class RunPlan:
    path: Path
    meta: dict
    cfg: object
    space: object
    links: dict | None
    identity: dict
    records: list[dict]
    rows: list[dict]
    refusals: list[RowNote]
    counts: dict
    incomplete_tail: bool


@dataclass
class Cohort:
    anchor: Path
    runs: list[dict]
    identity: dict
    d: int
    keys: tuple[str, ...]
    space: object
    cfg: object
    admission: CohortAdmission
    rows_by_design: dict
    refusals: list[RowNote]
    counts: dict
    incomplete_tail: list[str]
    trigger: int
    floor: int
    study_seed: int
    records: list[dict]
    run_metas: list[dict] = field(default_factory=list)
    cohort_cache: list[dict] = field(default_factory=list)

    @property
    def admitted(self) -> int:
        return len(self.admission.observations)


def _load_run_head(path: Path) -> tuple[dict, object, object, object, dict | None, dict]:
    path = Path(path)
    if not (path / "run.json").is_file() or not (path / "search.ndjson").is_file():
        raise FollowRefusal(f"{path}: not a readable screen run (run.json/search.ndjson missing)")
    try:
        meta = json.loads((path / "run.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise FollowRefusal(f"{path}: run.json unreadable: {exc}") from None
    config_path = path / "config.yaml"
    if not config_path.is_file():
        raise FollowRefusal(f"{path}: config.yaml missing; the run's resolved task is required")
    try:
        cfg = load_config(config_path)
    except Exception as exc:  # noqa: BLE001 - a config failure is a typed refusal
        raise FollowRefusal(f"{path}: config.yaml refused: {type(exc).__name__}: {exc}") from None
    if meta.get("mode") != "screen":
        raise FollowRefusal(f"{path}: cohort admission requires screen mode, got "
                            f"{meta.get('mode')!r}")
    try:
        meta_version = int(meta.get("objective_version"))
    except (TypeError, ValueError):
        meta_version = None
    if meta_version != int(cfg.objective_version):
        raise FollowRefusal(
            f"{path}: score id mismatch: run.json objective_version "
            f"{meta.get('objective_version')!r} != resolved config {cfg.objective_version!r}")
    config_sha = rundir.config_sha(cfg.raw)
    if meta.get("config_sha") != config_sha:
        raise FollowRefusal(
            f"{path}: run.json config_sha {meta.get('config_sha')!r} != config.yaml "
            f"{config_sha!r}; the run's own resolved config cannot be proven")
    if not cfg.brief:
        raise FollowRefusal(f"{path}: no resolved brief; cohort identity requires a brief hash")
    try:
        brief_hash = brief_content_hash(cfg.brief)
    except (TypeError, ValueError) as exc:
        raise FollowRefusal(f"{path}: canonical brief hash failed: {exc}") from None
    if not brief_hash:
        raise FollowRefusal(f"{path}: canonical brief hash is empty")
    try:
        mesh_hash = mesh_spec("screen", cfg).hash()
        solve_hash = solve_spec("screen", cfg).hash()
    except Exception as exc:  # noqa: BLE001
        raise FollowRefusal(f"{path}: mesh/solve spec unavailable: {type(exc).__name__}: {exc}") from None
    base_space = DesignSpace.from_config(cfg)
    space, links = reduce_space(base_space, cfg)
    if links and not getattr(cfg, "generator", None):
        raise FollowRefusal(
            f"{path}: native search.links cannot pass the frozen cohort round trip "
            "(admit_observations decodes without apply_links); leave this type on CMA")
    keys = tuple(str(k) for k in space.keys())
    if not keys:
        raise FollowRefusal(f"{path}: zero searched controls")
    hashes = _identity_hashes(space, cfg, keys)
    identity = {
        "brief_content_hash": brief_hash,
        "objective_version": int(cfg.objective_version),
        "fitness_id": fitness_id(cfg),
        "fidelity": str(meta.get("mode")),
        "mesh_hash": mesh_hash,
        "solve_hash": solve_hash,
        "ordered_keys": list(keys),
        "generator": (_canonical(space.gen) if getattr(cfg, "generator", None) else None),
        "family": (None if getattr(cfg, "generator", None) else str(space.family)),
        "links": (_canonical(links) if links else None),
        "pinned": _pinned_values(space, cfg),
        "source": None,
        "grid_signature": None,
        **hashes,
    }
    return meta, cfg, base_space, space, links, identity


def _encode_from_recipe(space, recipe_knobs: dict) -> np.ndarray:
    expected = set(getattr(space, "seed_knobs", {}) or {})
    got = set(recipe_knobs)
    if got != expected:
        diff = sorted(expected.symmetric_difference(got))
        raise EncodeRefusal("control_set_mismatch",
                            f"recorded knob set differs at {diff[:6]}")
    values = []
    for key in space.keys():
        raw = recipe_knobs.get(key)
        try:
            value = float(raw)
        except (TypeError, ValueError):
            raise EncodeRefusal("control_set_mismatch",
                                f"knob {key!r} is not numeric ({raw!r})") from None
        if not math.isfinite(value):
            raise EncodeRefusal("control_set_mismatch", f"knob {key!r} is not finite")
        bound = space.bounds[key]
        unit, clipped = bound.to_unit(value)
        if clipped:
            raise EncodeRefusal(
                "outside_bounds",
                f"{key}={value!r} outside the current bounds [{bound.lo}, {bound.hi}]")
        values.append(unit)
    return np.asarray(values, dtype=float)


def encode_design(space, design, *, recipe_knobs: dict | None = None) -> np.ndarray:
    """Design -> unit search vector, from the recorded recipe when the space is generated."""
    keys = list(space.keys())
    if isinstance(recipe_knobs, dict) and recipe_knobs:
        x = _encode_from_recipe(space, recipe_knobs)
    else:
        if not isinstance(getattr(design, "params", None), dict):
            raise EncodeRefusal("coordinates_unavailable", "design has no params mapping")
        try:
            x = np.asarray(space.normalize(design), dtype=float).reshape(-1)
        except Exception as exc:  # noqa: BLE001 - normalize refusal is a typed row refusal
            raise EncodeRefusal("normalize_refused", f"{type(exc).__name__}: {exc}") from None
    if x.size != len(keys):
        raise EncodeRefusal("invalid_coordinate",
                            f"vector size {x.size} != {len(keys)} searched controls")
    if not np.all(np.isfinite(x)):
        raise EncodeRefusal("invalid_coordinate", "vector is non-finite")
    if np.any(x < 0.0) or np.any(x > 1.0):
        raise EncodeRefusal("invalid_coordinate", "vector leaves [0, 1]")
    return x


def decode_vector(space, cfg, x) -> Design:
    """Unit vector -> the design the search would evaluate (links applied exactly once)."""
    return apply_links(space.denormalize(np.asarray(x, dtype=float)), space, cfg)


def _unit_of(space, design) -> np.ndarray:
    """Unit vector of a decoded design without inverting geometry where knobs are recorded."""
    if hasattr(space, "seed_knobs"):
        knobs = None
        try:
            knobs = space.knobs_for(design)
        except Exception:  # noqa: BLE001 - fall back to the stored grid recipe
            knobs = None
        if knobs is None:
            block = (design.params or {}).get("grid") or {}
            knobs = block.get("knobs")
        if not isinstance(knobs, dict):
            raise EncodeRefusal("coordinates_unavailable",
                                "the decoded design carries no recorded knobs")
        return np.asarray([space.bounds[k].to_unit(float(knobs[k]))[0]
                           for k in space.keys()], dtype=float)
    return np.asarray(space.normalize(design), dtype=float).reshape(-1)


def _source_of(record: dict, meta: dict) -> str:
    generator = record.get("generator") if isinstance(record.get("generator"), dict) else {}
    profile = (((generator.get("recipe_meta") or {}).get("source_cap") or {})
               .get("source"))
    backend = record.get("backend") or meta.get("backend")
    return f"{backend}|{profile}" if profile else str(backend or "unknown")


def _recipe_knobs(record: dict) -> dict | None:
    generator = record.get("generator") if isinstance(record.get("generator"), dict) else {}
    knobs = generator.get("knobs")
    if isinstance(knobs, dict) and knobs:
        return knobs
    params = record.get("params") if isinstance(record.get("params"), dict) else {}
    block = params.get("grid") if isinstance(params.get("grid"), dict) else {}
    knobs = block.get("knobs")
    return knobs if isinstance(knobs, dict) and knobs else None


def _x_key(x) -> bytes:
    return np.round(np.asarray(x, dtype=float).reshape(-1), 12).tobytes()


class _MemoSpace:
    """Transparent memoizing proxy for a generated space.

    ``GeneratedSpace.denormalize`` re-materialises the whole surface (about a
    second per call for the grid rows).  The cohort proof and the admission
    bound check ask for the same vector, so the second call must not repeat it.
    Behaviour is unchanged: every attribute delegates to the wrapped space.
    """

    def __init__(self, space, cache: dict):
        object.__setattr__(self, "_space", space)
        object.__setattr__(self, "_cache", cache)

    def __getattr__(self, name):
        return getattr(self._space, name)

    def denormalize(self, x):
        key = _x_key(x)
        hit = self._cache.get(key)
        if hit is None:
            hit = self._space.denormalize(x)
            self._cache[key] = hit
        return hit

    def normalize(self, design):
        return self._space.normalize(design)


def load_run(path: Path, *, memo: dict | None = None, reuse: dict | None = None,
             encode_space=None) -> RunPlan:
    """Load one run, prove its own identity, and encode every valid solve.

    ``encode_space`` is the anchor space when this run is pooled: a physical
    solve recorded under older bounds must be mapped through the *current*
    bounds, so a row inside the new bounds is reused and a row outside them is a
    typed ``outside_bounds`` refusal (section 4b).  ``reuse`` is the previous
    ``cohort_cache`` (keyed by observation id): a row whose stored design hash
    and J still agree is re-encoded from the cached vector and the stored params
    hash is re-checked, so the generator replay is paid once per state identity,
    not on every restart.
    """
    path = Path(path)
    meta, cfg, _base_space, space, links, identity = _load_run_head(path)
    generated = bool(getattr(cfg, "generator", None))
    memo = {} if memo is None else memo
    if encode_space is not None:
        proxy = encode_space
    elif generated:
        proxy = _MemoSpace(space, memo)
    else:
        proxy = space
    records, incomplete_tail = read_ndjson(path / "search.ndjson")
    counts = {"records": len(records), "ok": 0, "not_ok": 0, "encoded": 0, "reused": 0,
              "outside_bounds": 0, "round_trip_mismatch": 0, "control_set_mismatch": 0,
              "frequency_grid_mismatch": 0, "frequency_grid_missing": 0,
              "score_id_mismatch": 0, "mesh_policy_mismatch": 0,
              "fidelity_mismatch": 0, "identity_missing": 0, "normalize_refused": 0,
              "coordinates_unavailable": 0, "invalid_coordinate": 0}
    refusals: list[RowNote] = []
    rows: list[dict] = []
    sources, grids, meshes, solves = set(), set(), set(), set()

    def refuse(record, reason, detail=None):
        counts[reason] = counts.get(reason, 0) + 1
        refusals.append(RowNote(path.name, record.get("n"), reason, detail))

    for record in records:
        n = record.get("n")
        if record.get("ok") is not True:
            counts["not_ok"] += 1
            refusals.append(RowNote(path.name, n, "row_not_ok",
                                    str(record.get("kind") or record.get("error") or "")[:200]))
            continue
        counts["ok"] += 1
        if str(record.get("mode")) != identity["fidelity"]:
            refuse(record, "fidelity_mismatch",
                   f"row mode {record.get('mode')!r} != {identity['fidelity']!r}")
            continue
        if record.get("objective_version") is None:
            refuse(record, "score_id_mismatch", "row has no objective_version")
            continue
        try:
            row_version = int(record["objective_version"])
        except (TypeError, ValueError):
            row_version = None
        if row_version != identity["objective_version"]:
            refuse(record, "score_id_mismatch",
                   f"objective_version {record.get('objective_version')!r} != "
                   f"{identity['objective_version']}")
            continue
        row_fitness = (record.get("terms") or {}).get("fitness_id")
        if row_fitness is not None and str(row_fitness) != _fitness_name(cfg):
            refuse(record, "score_id_mismatch",
                   f"terms.fitness_id {row_fitness!r} != {_fitness_name(cfg)!r}")
            continue
        design_hash = record.get("design_hash")
        if not design_hash:
            refuse(record, "identity_missing", "row has no design_hash")
            continue
        mesh_hash = str(record.get("mesh_hash") or "")
        solve_hash = str(record.get("solve_hash") or "")
        if mesh_hash != identity["mesh_hash"] or solve_hash != identity["solve_hash"]:
            refuse(record, "mesh_policy_mismatch",
                   f"mesh {mesh_hash!r}/{solve_hash!r} != "
                   f"{identity['mesh_hash']!r}/{identity['solve_hash']!r}")
            continue
        grid_sig = _grid_signature((record.get("metrics") or {}).get("freqs_hz"))
        if grid_sig is None:
            refuse(record, "frequency_grid_missing", "metrics.freqs_hz absent or non-finite")
            continue
        meshes.add(mesh_hash)
        solves.add(solve_hash)
        grids.add(grid_sig)
        sources.add(_source_of(record, meta))
        try:
            objective = float(record.get("objective"))
            if not math.isfinite(objective):
                raise ValueError("non-finite")
        except (TypeError, ValueError):
            refuse(record, "nonfinite_output", f"objective {record.get('objective')!r}")
            continue
        observation_id = f"{path.name}:{n}"
        cached = (reuse or {}).get(observation_id)
        decoded = None
        if generated and isinstance(cached, dict):
            try:
                if (str(cached.get("design_hash")) == str(design_hash)
                        and float(cached.get("J")) == float(objective)):
                    cached_design = Design(str(cached["family"]), dict(cached["params"]))
                    cached_x = np.asarray(cached["x"], dtype=float).reshape(-1)
                    if cached_design.hash() == str(design_hash) \
                            and cached_x.size == len(proxy.keys()) \
                            and np.all(np.isfinite(cached_x)):
                        memo[_x_key(cached_x)] = cached_design
                        decoded = (cached_x, cached_design)
            except (KeyError, TypeError, ValueError):
                decoded = None
        if decoded is None:
            try:
                x = encode_design(proxy, Design(str(record.get("family") or proxy.family),
                                                dict(record.get("params") or {})),
                                  recipe_knobs=_recipe_knobs(record))
                back = decode_vector(proxy, cfg, x)
            except EncodeRefusal as exc:
                refuse(record, exc.reason, exc.detail)
                continue
            if back.hash() != str(design_hash):
                refuse(record, "round_trip_mismatch",
                       f"rebuilt {back.hash()!r} != stored {design_hash!r}")
                continue
        else:
            x, back = decoded
            counts["reused"] += 1
        counts["encoded"] += 1
        rows.append({
            "observation_id": observation_id,
            "n": n,
            "family": record.get("family"),
            "params": record.get("params"),
            "design": {"family": record.get("family"), "params": record.get("params")},
            "design_hash": str(design_hash),
            "mesh_hash": mesh_hash,
            "solve_hash": solve_hash,
            "J": float(objective),
            "x": np.asarray(x, dtype=float).tolist(),
            "reused": bool(decoded is not None),
            "record": record,
        })

    # One run cannot mix solve policies, grids, sources or scores.
    mixed = []
    for name, values in (("mesh/solve", {(m, s) for m in meshes for s in solves}),
                         ("frequency_grid", grids), ("source", sources)):
        if len(values) > 1:
            mixed.append(f"mixed {name}: {sorted(values)}")
    if mixed:
        raise FollowRefusal(f"{path}: " + "; ".join(mixed) +
                            " (never pool different meshes, grids or sources)")
    if grids:
        identity["grid_signature"] = sorted(grids)[0]
    if sources:
        identity["source"] = sorted(sources)[0]
    else:
        identity["source"] = str(meta.get("backend") or "unknown")
    if identity["source"] is None:
        raise FollowRefusal(f"{path}: source identity unknown")
    for row in rows:
        # The exact identity `admit_observations` pins across the cohort.
        row["source"] = identity["source"]
        row["fidelity"] = identity["fidelity"]
        row["brief_content_hash"] = identity["brief_content_hash"]
        row["fitness"] = identity["fitness_id"]
        row["objective_version"] = identity["objective_version"]
    return RunPlan(path=path, meta=meta, cfg=cfg, space=proxy, links=links,
                   identity=identity, records=records, rows=rows, refusals=refusals,
                   counts=counts, incomplete_tail=incomplete_tail)


IDENTITY_FIELDS = ("brief_content_hash", "objective_version", "fitness_id", "fidelity",
                   "mesh_hash", "solve_hash", "ordered_keys", "generator", "family",
                   "links", "pinned", "source", "grid_signature")


def compare_run_identity(anchor: RunPlan, other: RunPlan) -> list[str]:
    """Fields on which ``other`` may not join ``anchor``'s cohort (bounds excluded by design)."""
    diffs = []
    for name in IDENTITY_FIELDS:
        if anchor.identity.get(name) != other.identity.get(name):
            diffs.append(name)
    return diffs


def build_cohort(run_paths, *, min_rows: int | None, root: Path = ROOT,
                 _fit=None, fit: bool = False, reuse: dict | None = None) -> Cohort:
    """Prove one strict cohort from one or more screen runs (section 4b identity).

    Bounds are deliberately not part of the identity: every earlier solve is
    re-encoded through the anchor run's current bounds and refused only when it
    falls outside them.
    """
    if not run_paths:
        raise FollowRefusal("at least one --run is required")
    memo: dict = {}
    plans = []
    for index, value in enumerate(run_paths):
        path = Path(value) if Path(value).is_absolute() else Path(root) / value
        plans.append(load_run(path, memo=memo, reuse=reuse,
                              encode_space=(plans[0].space if index else None)))
    anchor = plans[0]
    study_seed = int(getattr(anchor.cfg.search, "seed", 0) or 0)
    run_notes = []
    for plan in plans:
        run_notes.append({
            "run": str(plan.path), "status": plan.meta.get("status"),
            "records": plan.counts["records"], "ok": plan.counts["ok"],
            "encoded": plan.counts["encoded"], "refusals": len(plan.refusals),
            "incomplete_tail": plan.incomplete_tail,
            "designs": sorted({row["design_hash"] for row in plan.rows}),
        })
    for index, plan in enumerate(plans[1:], start=1):
        diffs = compare_run_identity(anchor, plan)
        if diffs:
            raise FollowRefusal(
                f"{plan.path}: cannot pool with {anchor.path}: identity differs at "
                f"{', '.join(diffs)} (section 4b never pools different scores, grids, meshes or "
                "control sets)")
        run_notes[index]["pooled"] = True
    rows = [row for plan in plans for row in plan.rows]
    refusals = [note for plan in plans for note in plan.refusals]
    counts = {}
    for plan in plans:
        for key, value in plan.counts.items():
            if isinstance(value, int):
                counts[key] = counts.get(key, 0) + value
    d = len(anchor.space.keys())
    trigger = trigger_rows(d)
    floor = trigger if min_rows is None else max(int(min_rows), trigger)
    admission = admit_observations(
        rows, d=d, space=anchor.space,
        objective_version=anchor.identity["objective_version"],
        min_rows=floor, n_max=TRAIN_N_MAX, seed=study_seed, fit=bool(fit), _fit=_fit)
    rows_by_design: dict[str, list[dict]] = {}
    for plan in plans:
        for record in plan.records:
            if record.get("design_hash"):
                rows_by_design.setdefault(str(record["design_hash"]), []).append(record)
    cache_rows = [{"observation_id": row["observation_id"], "design_hash": row["design_hash"],
                   "J": row["J"], "family": row["family"], "params": row["params"],
                   "x": row["x"], "reused": row.get("reused", False)}
                  for plan in plans for row in plan.rows]
    cohort = Cohort(
        anchor=anchor.path, runs=run_notes, identity=dict(anchor.identity), d=d,
        keys=tuple(anchor.space.keys()), space=anchor.space, cfg=anchor.cfg,
        admission=admission, rows_by_design=rows_by_design, refusals=refusals,
        counts=counts, incomplete_tail=[str(p.path) for p in plans if p.incomplete_tail],
        trigger=trigger, floor=floor, study_seed=study_seed,
        records=[record for plan in plans for record in plan.records],
        run_metas=[plan.meta for plan in plans],
        cohort_cache=cache_rows)
    return cohort


# --------------------------------------------------------------------------- state


def _rows_digest(admission: CohortAdmission) -> str:
    items = sorted((obs.observation_id, obs.geometry_hash or "", repr(float(obs.J)))
                   for obs in admission.observations)
    return _sha(items)


def _solve_reference(records: list[dict], metas=()) -> dict:
    values = []
    for record in records:
        if record.get("ok") is not True or record.get("cached") is True:
            continue
        value = record.get("seconds")
        if isinstance(value, dict):
            value = value.get("total")
        if isinstance(value, (int, float)) and math.isfinite(float(value)) and float(value) > 0:
            values.append(float(value))
    if values:
        return {"seconds": float(np.median(values)), "n": len(values),
                "method": "median row seconds.total (uncached screen rows)"}
    for meta in metas:
        stats = meta.get("stats") if isinstance(meta, dict) else None
        if not isinstance(stats, dict):
            continue
        try:
            evaluations = float(stats.get("non_cached") or stats.get("evaluations") or 0)
            gpu = float(stats.get("total_gpu_seconds") or 0)
        except (TypeError, ValueError):
            continue
        if evaluations > 0 and gpu > 0:
            return {"seconds": gpu / evaluations, "n": int(evaluations),
                    "method": "run.json stats.total_gpu_seconds / non_cached"}
        mean = stats.get("mean_seconds_per_candidate")
        if isinstance(mean, (int, float)) and math.isfinite(float(mean)) and float(mean) > 0:
            return {"seconds": float(mean), "n": int(evaluations),
                    "method": "run.json stats.mean_seconds_per_candidate"}
    return {"seconds": None, "n": 0, "method": "unavailable"}


def idle_fraction(fit_s: float | None, propose_s: float | None,
                  solve_s: float | None, batch: int) -> float | None:
    if fit_s is None or propose_s is None or solve_s is None or solve_s <= 0:
        return None
    cpu = float(fit_s) / max(1, int(batch)) + float(propose_s)
    return cpu / (cpu + float(solve_s))


def recommend_batch(fit_s, propose_s, solve_s) -> dict:
    """The section 4b cost rule: hold GPU idle at or below ~20 % with batch/fit-cap."""
    table = {b: idle_fraction(fit_s, propose_s, solve_s, b) for b in BATCH_CANDIDATES}
    known = {b: v for b, v in table.items() if v is not None}
    if not known:
        return {"idle": table, "batch": None, "text": "solve seconds unavailable; idle not computed"}
    if known[1] <= IDLE_CEILING:
        return {"idle": table, "batch": 1,
                "text": (f"keep --batch 1 ({known[1]:.1%} <= {IDLE_CEILING:.0%} ceiling; "
                         "rows already capped at 256)")}
    fit_only = float(fit_s or 0.0) / (float(fit_s or 0.0) + float(solve_s or 1.0))
    if 4 in known and known[4] <= IDLE_CEILING:
        return {"idle": table, "batch": 4,
                "text": (f"default to --batch 4 ({known[4]:.1%} <= {IDLE_CEILING:.0%}; "
                         "training rows already capped at 256)")}
    best = min(known, key=lambda b: known[b])
    return {"idle": table, "batch": best,
            "text": (f"cannot reach {IDLE_CEILING:.0%} by batching (fit alone is "
                     f"{fit_only:.1%} of a solve at batch 1); smallest idle is --batch {best} "
                     f"at {known[best]:.1%}; record it and leave the lineage on CMA if propose "
                     "cost, not fitting, is the cause")}


def new_state(*, cohort: Cohort, budget: int, batch: int, fitted: dict,
              turbo_state: turbo.TurboState, digest: str, journal_path: str | None) -> dict:
    return {
        "schema": STATE_SCHEMA,
        "tool": TOOL,
        "protocol": PROTOCOL,
        "anchor_run": str(cohort.anchor),
        "runs": cohort.runs,
        "identity": dict(cohort.identity),
        "d": cohort.d,
        "trigger": cohort.trigger,
        "min_rows": cohort.floor,
        "budget": int(budget),
        "batch": int(batch),
        "study_seed": cohort.study_seed,
        "rows_digest": digest,
        "rows_admitted": cohort.admitted,
        "rows_design_hashes": sorted({obs.geometry_hash for obs in cohort.admission.observations
                                      if obs.geometry_hash}),
        "fitted": fitted,
        "turbo": turbo_state.to_dict(),
        "proposal_index": 0,
        "issued": [],
        "journal": journal_path,
        "notes": [],
        "_turbo": turbo_state,
    }


def state_to_dict(state: dict) -> dict:
    payload = {key: value for key, value in state.items() if not key.startswith("_")}
    payload["turbo"] = state["_turbo"].to_dict()
    return payload


def load_state(path: Path, *, cohort: Cohort) -> dict:
    payload = _read_json(path)
    if payload.get("schema") != STATE_SCHEMA:
        raise FollowRefusal(f"{path}: not a {STATE_SCHEMA} state file")
    if payload.get("anchor_run") and str(payload["anchor_run"]) != str(cohort.anchor):
        raise FollowRefusal(
            f"{path}: state belongs to {payload['anchor_run']}, not {cohort.anchor}; a new "
            "anchor run starts a new state")
    diffs = [name for name in IDENTITY_FIELDS
             if payload.get("identity", {}).get(name) != cohort.identity.get(name)]
    if diffs:
        raise FollowRefusal(
            f"{path}: resume identity differs from the current cohort at "
            f"{', '.join(diffs)}; start a new run instead of pooling")
    if int(payload.get("d", -1)) != cohort.d:
        raise FollowRefusal(f"{path}: state d={payload.get('d')} != {cohort.d}")
    if int(payload.get("study_seed", -1)) != cohort.study_seed:
        raise FollowRefusal(
            f"{path}: state study seed {payload.get('study_seed')} != current "
            f"{cohort.study_seed}; the deterministic local Sobol stream would change")
    try:
        payload["_turbo"] = turbo.TurboState.from_dict(payload["turbo"])
    except (KeyError, TypeError, ValueError) as exc:
        raise FollowRefusal(f"{path}: trust-region state refused: {exc}") from None
    if not isinstance(payload.get("issued"), list):
        raise FollowRefusal(f"{path}: state has no issued list")
    return payload


def _resolution(entry: dict, rows_by_design: dict) -> tuple[str, float | None]:
    records = rows_by_design.get(str(entry.get("design_hash")), [])
    if not records:
        return "pending", None
    measured = [float(r["objective"]) for r in records
                if r.get("ok") is True and isinstance(r.get("objective"), (int, float))
                and math.isfinite(float(r["objective"]))]
    if measured:
        return "measured", measured[0]
    return "refused", None


def apply_resolutions(state: dict, rows_by_design: dict) -> dict:
    """Replay each solved issued proposal into the persisted trust region exactly once."""
    applied = 0
    for entry in state["issued"]:
        if entry.get("applied"):
            continue
        kind, J = _resolution(entry, rows_by_design)
        if kind == "pending":
            continue
        entry["resolution"] = kind
        state["_turbo"] = turbo.update_state(
            state["_turbo"],
            outcome=(turbo.OUTCOME_MEASURED if kind == "measured" else turbo.OUTCOME_REFUSAL),
            candidate=(np.asarray(entry["x"], dtype=float) if kind == "measured" else None),
            J=J, solve_id=f"bo:{int(entry['proposal_index'])}:{entry['design_hash']}")
        entry["applied"] = True
        entry["resolution"] = kind
        if kind == "measured":
            entry["J"] = J
        applied += 1
    return {"applied": applied}


MAX_PROPOSAL_ATTEMPTS = 8
MAX_RANKED_ALTERNATIVES = 16


def _prediction_payload(fitted, x) -> dict | None:
    result = predict_j(fitted, np.asarray(x, dtype=float).reshape(1, -1))
    if getattr(result, "status", None) != "ok":
        return None
    return {"j_mean": float(result.j_mean[0]), "j_lower": float(result.j_lower[0]),
            "j_upper": float(result.j_upper[0]), "y_mean": float(result.y_mean[0]),
            "y_sd": float(result.y_sd[0]), "flags": list(result.flags),
            "nonphysical": bool(result.nonphysical),
            "interval_label": result.interval_label, "observation_noise": False}


def turbo_proposal(fitted, space, cfg, state, *, seed: int, index: int,
                   excluded_hashes: set, excluded_vectors: list) -> dict:
    """One step of the repository TuRBO arm, exactly as the matched benchmark ran it.

    ``turbo.propose_turbo`` cannot publish a point-grid/CAD design: its candidate
    validation calls ``bo.data.materialize_geometry``, which raises
    ``UnsupportedGeometryError: CAD/point-grid designs are unsupported by the
    canonical radial surface sampler``.  Three of the campaign's horn types
    (``fav008_roll_v2``, ``osse_rollback``, ``sculpted_rosse_dir_v2p``) are grid
    rows, so this adapter uses the same trust-region box -> scrambled Sobol ->
    qLogNEI -> stable-argmax step as ``optimizer_benchmark.run_turbo`` (the arm
    that produced the protocol's 3/3 TuRBO evidence), with ``turbo.box_bounds``
    and ``TurboState`` unchanged.  The chosen vector is decoded once through the
    run's own space, so the journal records the design hash and params.
    """
    started = time.perf_counter()
    lengthscales = (getattr(fitted, "hyperparameters", {}) or {}).get("lengthscales")
    try:
        lengthscales = np.asarray(lengthscales, dtype=float).reshape(-1)
        if (lengthscales.shape != (len(space.keys()),) or not np.all(np.isfinite(lengthscales))
                or np.any(lengthscales <= 0)):
            raise ValueError("fitted ARD lengthscales unavailable or mismatched")
    except (TypeError, ValueError) as exc:
        raise FollowRefusal(
            f"propose: trust-region box needs ARD lengthscales: {exc}") from None
    lo, hi = turbo.box_bounds(state, lengthscales)
    acquisition = build_acquisition(fitted)
    if not acquisition.ok or getattr(acquisition, "acq", None) is None:
        raise FollowRefusal(
            f"propose: acquisition refused ({acquisition.reason}): {acquisition.detail}")
    d = len(space.keys())
    seen = [np.asarray(vector, dtype=float).reshape(-1) for vector in excluded_vectors]
    excluded = {str(value) for value in excluded_hashes}
    for attempt in range(MAX_PROPOSAL_ATTEMPTS):
        points = lo + (hi - lo) * benchmark_sobol(
            d, 7919 * int(seed) + 10 * int(index) + attempt, turbo.LOCAL_SOBOL_N)
        scores = evaluate_candidates(acquisition, points)
        if not scores.ok or scores.values is None:
            raise FollowRefusal(
                f"propose: acquisition failed ({scores.reason}): {scores.detail}")
        values = np.asarray(scores.values, dtype=float).reshape(-1).copy()
        ids = [f"{i:05d}" for i in range(values.size)]
        for _ in range(MAX_RANKED_ALTERNATIVES):
            chosen = stable_argmax(values, ids)
            if chosen is None:
                break
            x = np.asarray(points[chosen], dtype=float)
            score = float(values[chosen])
            if is_near_duplicate(x, seen, tol=NEAR_DUPLICATE_TOL):
                values[chosen] = -np.inf
                continue
            try:
                design = space.denormalize(x)
            except Exception:  # noqa: BLE001 - a bad decode is a rejected candidate
                values[chosen] = -np.inf
                continue
            if (design.params or {}).get("_generator_error"):
                values[chosen] = -np.inf
                continue
            if design.hash() in excluded:
                values[chosen] = -np.inf
                continue
            return {"x": x, "design_hash": design.hash(), "params": design.params,
                    "predicted": _prediction_payload(fitted, x),
                    "acquisition": {"value": score, "attempt": attempt,
                                    "n_candidates": int(values.size),
                                    "units": getattr(scores, "units", None)},
                    "timing_s": time.perf_counter() - started,
                    "state_after": state.to_dict()}
    raise FollowRefusal(
        f"propose: no fresh legal candidate after {MAX_PROPOSAL_ATTEMPTS} draws")


def issue_proposals(*, state: dict, fitted, space, cfg, identity: dict,
                    run_label: str, journal, batch: int, budget: int, seed: int,
                    propose_fn=None, on_issued=None) -> list[dict]:
    """Issue up to ``batch`` fresh TuRBO candidates; never repeats an issued index."""
    if fitted is None:
        raise FollowRefusal("no fitted model: proposals require the locked GP")
    remaining = int(budget) - int(state["proposal_index"])
    pending = [entry for entry in state["issued"] if entry.get("resolution") == "pending"]
    to_issue = min(max(0, int(batch) - len(pending)), max(0, remaining))
    if to_issue <= 0:
        return []
    observations = tuple(state.get("_observations", ()) or ())
    excluded_hashes = {obs.geometry_hash for obs in observations if obs.geometry_hash}
    excluded_hashes |= {entry["design_hash"] for entry in state["issued"]}
    excluded_vectors = [np.asarray(obs.x, dtype=float) for obs in observations]
    excluded_vectors += [np.asarray(entry["x"], dtype=float) for entry in state["issued"]]
    propose = propose_fn or turbo_proposal
    issued = []
    for _ in range(to_issue):
        index = int(state["proposal_index"])
        proposal = propose(fitted, space, cfg, state["_turbo"], seed=int(seed), index=index,
                           excluded_hashes=set(excluded_hashes),
                           excluded_vectors=list(excluded_vectors))
        try:
            x = np.asarray(proposal["x"], dtype=float).reshape(-1)
            design_hash = str(proposal["design_hash"])
        except (KeyError, TypeError, ValueError):
            raise FollowRefusal(f"{run_label}: propose returned no vector/design") from None
        if x.size != len(space.keys()) or not np.all(np.isfinite(x)) \
                or np.any((x < 0.0) | (x > 1.0)):
            raise FollowRefusal(f"{run_label}: propose returned an invalid active vector")
        if index != int(state["proposal_index"]):
            raise FollowRefusal(
                f"{run_label}: propose index {index} != state proposal index "
                f"{state['proposal_index']}; refusing an out-of-order proposal")
        try:
            state["_turbo"] = turbo.TurboState.from_dict(proposal["state_after"])
        except (KeyError, TypeError, ValueError) as exc:
            raise FollowRefusal(f"{run_label}: propose returned a bad trust region: {exc}") from None
        entry = {
            "proposal_index": index,
            "x": [float(v) for v in x],
            "design_hash": design_hash,
            "params": proposal.get("params"),
            "predicted": proposal.get("predicted"),
            "acquisition": proposal.get("acquisition"),
            "propose_seconds": proposal.get("timing_s"),
            "resolution": "pending",
            "applied": False,
        }
        if journal is not None:
            try:
                entry["record_id"] = journal.propose(
                    x=entry["x"], ordered_keys=[str(k) for k in space.keys()],
                    bounds=_bounds_dict(space),
                    bounds_identity=identity["bounds_identity"],
                    transform_identity=identity["transform_identity"],
                    algorithm="turbo", policy=turbo.TURBO_POLICY,
                    objective_id=f"objective-v{int(identity['objective_version'])}",
                    fitness_id=identity["fitness_id"], source="turbo",
                    fidelity=identity["fidelity"], seed=int(seed),
                    proposal_index=index, coordinate_status="exact",
                    valid_count=int(state.get("rows_admitted") or 0),
                    arm=run_label, design_hash=entry["design_hash"],
                    params=proposal.get("params"))
            except (BenchmarkJournalError, BenchmarkJournalConflict) as exc:
                raise FollowRefusal(f"{run_label}: proposal journal refused: {exc}") from None
        state["issued"].append(entry)
        state["proposal_index"] = index + 1
        issued.append(entry)
        excluded_hashes.add(entry["design_hash"])
        excluded_vectors.append(x)
        if on_issued is not None:
            on_issued(entry)
    return issued


# --------------------------------------------------------------------------- round trip


def roundtrip_manifest(path: Path = ROUNDTRIP_MANIFEST) -> dict:
    path = Path(path)
    if not path.is_file():
        raise FollowRefusal(f"{path}: round-trip manifest missing")
    payload = _read_json(path)
    if payload.get("schema") != ROUNDTRIP_SCHEMA:
        raise FollowRefusal(f"{path}: not a {ROUNDTRIP_SCHEMA} manifest")
    if not isinstance(payload.get("types"), dict) or not payload["types"]:
        raise FollowRefusal(f"{path}: manifest lists no horn types")
    return payload


def _design_path(run: Path, design_hash: str) -> Path | None:
    for candidate in (run / "designs" / design_hash / "design.json",
                      run / "verify" / "designs" / design_hash / "design.json"):
        if candidate.is_file():
            return candidate
    return None


def roundtrip_check(root: Path = ROOT, manifest: Path = ROUNDTRIP_MANIFEST) -> dict:
    """Prove stored designs -> search coordinates -> design for every listed horn type."""
    payload = roundtrip_manifest(manifest)
    results, failed = [], []
    for name, entry in payload["types"].items():
        run = Path(entry["run"])
        run = run if run.is_absolute() else Path(root) / run
        try:
            _meta, cfg, _base, space, _links, _identity = _load_run_head(run)
        except FollowRefusal as exc:
            failed.append({"type": name, "reason": str(exc)})
            continue
        max_error = 0.0
        tested = []
        bad = []
        for design_hash in entry.get("designs") or ():
            path = _design_path(run, str(design_hash))
            if path is None:
                bad.append(f"{design_hash}: design.json missing in designs/ or verify/designs/")
                continue
            try:
                stored = json.loads(path.read_text(encoding="utf-8"))
                design = Design(str(stored["family"]), dict(stored["params"]))
                recipe = ((stored.get("generator") or {}).get("knobs")
                          if isinstance(stored.get("generator"), dict) else None)
                x = encode_design(space, design, recipe_knobs=recipe)
                back = decode_vector(space, cfg, x)
                x2 = _unit_of(space, back)
                error = float(np.max(np.abs(x - x2)))
                if back.hash() != str(design_hash):
                    bad.append(f"{design_hash}: rebuilt {back.hash()!r} != stored hash")
                    continue
                max_error = max(max_error, error)
                tested.append({"design_hash": str(design_hash), "path": str(path),
                               "max_unit_error": error})
            except (KeyError, TypeError, ValueError, EncodeRefusal) as exc:
                bad.append(f"{design_hash}: {type(exc).__name__}: {exc}")
        record = {"type": name, "run": str(run), "designs": tested,
                  "n": len(tested), "max_unit_error": max_error,
                  "design_hashes": [item["design_hash"] for item in tested],
                  "failures": bad}
        results.append(record)
        if bad or not tested:
            failed.append({"type": name,
                           "reason": "; ".join(bad) if bad else "no design could be tested"})
    return {"schema": ROUNDTRIP_SCHEMA, "manifest": str(manifest), "types": results,
            "converted": [r["type"] for r in results if r["n"] and not r["failures"]],
            "failed": failed}


# --------------------------------------------------------------------------- report


def _print_roundtrip(report: dict) -> None:
    print("roundtrip (CPU only, no mesh, no BEM): stored design -> unit search vector -> design")
    print(f"  {'type':<24} {'designs':>7}  {'max_unit_error':>14}  run")
    for row in report["types"]:
        print(f"  {row['type']:<24} {row['n']:>7}  {row['max_unit_error']:>14.3e}  {row['run']}")
        for failure in row["failures"]:
            print(f"      FAIL {failure}")
    print("convert: " + (", ".join(report["converted"]) or "none"))
    left = [item["type"] for item in report["failed"]]
    print("left on CMA: " + (", ".join(left) or "none"))
    for item in report["failed"]:
        print(f"REFUSED: {item['type']} cannot convert: {item['reason']}")


def _fmt(value, digits=2):
    return "n/a" if value is None else f"{float(value):.{digits}f}"


def _print_follow(report: dict, *, verbose: bool = True) -> None:
    print(f"rev6_bo_follow {PROTOCOL}  (CPU proposals; no GPU lock, no solve)")
    print(f"imported hornlab_search: {report['imported']['hornlab_search_file']}")
    if report["imported"].get("warning"):
        print("WARNING: " + report["imported"]["warning"])
    print(f"run: {report['anchor_run']}")
    for run in report["runs"]:
        tail = " (pooled)" if run.get("pooled") else ""
        print(f"  {run['run']}: status {run['status']}, {run['ok']}/{run['records']} ok rows, "
              f"{run['encoded']} encoded, {run['refusals']} row refusals{tail}")
    print(f"horn type: {report['horn_type']}")
    ident = report["identity"]
    print(f"identity: brief {ident['brief_content_hash'][:12]} | score {ident['fitness_id']} | "
          f"grid {ident['grid_signature']} | mesh {ident['mesh_hash']} | "
          f"solve {ident['solve_hash']} | source {ident['source']} | "
          f"fidelity {ident['fidelity']}")
    print(f"controls: {report['d']} searched ({', '.join(report['keys'])})")
    rows = report["rows"]
    print(f"rows: {rows['ok']} ok rows -> {rows['unique_valid']} unique valid solves "
          f"(every valid solve counts, angle misses included); "
          f"{rows['cached']} cached; {rows['duplicates']} duplicate identities; "
          f"{rows['typed_refusals']} typed refusals; {rows['not_ok']} not-ok")
    for note in rows["refusal_sample"]:
        print(f"  row refusal: {note.get('run', '-')}:{note.get('n', note.get('observation_id'))} "
              f"{note['reason']} {(note.get('detail') or '')[:160]}")
    print(f"trigger: max({TRIGGER_MIN_ROWS}, {TRIGGER_ROWS_PER_CONTROL} x {report['d']}) = "
          f"{report['trigger']}; --min-rows {report['floor']} -> "
          f"{'PASS' if rows['unique_valid'] >= report['floor'] else 'REFUSE'} "
          f"({rows['unique_valid']} >= {report['floor']})")
    if report.get("cohort_seconds") is not None:
        print(f"cohort: {report['cohort_seconds']:.1f} s (row proof + admission; a resume reads "
              "the state cache instead of replaying the generator)")
    fit = report["fit"]
    cap = report["training"]
    print(f"fit: {_fmt(fit['seconds'], 3)} s (n={fit['n']}, d={fit['d']}, status {fit['status']}, "
          f"{'refit' if fit.get('refit') else 'persisted (no refit this invocation)'}, "
          f"rows used {cap['used']} of {cap['admitted']}, n_max={cap['n_max']})")
    prop = report["propose"]
    print(f"propose: {_fmt(prop['seconds'], 3)} s for {prop['n']} candidate(s) "
          f"(mean {_fmt(prop['mean_seconds'], 3)} s)")
    solve = report["solve_reference"]
    print(f"solve reference: median {_fmt(solve['seconds'], 1)} s over {solve['n']} "
          f"({solve['method']})")
    idle = report["idle"]
    if idle["batch"] is None:
        print("GPU idle: solve seconds unavailable; not computed")
    else:
        parts = ", ".join(f"batch {b} {v:.1%}" for b, v in idle["idle"].items() if v is not None)
        print(f"GPU idle for 60 solves: {parts}")
        print("recommendation: " + idle["text"])
    for entry in prop["candidates"]:
        predicted = entry.get("predicted") or {}
        line = f"proposal {entry['proposal_index']}: design {entry['design_hash']}"
        if predicted.get("j_mean") is not None:
            line += (f" predicted J {predicted['j_mean']:.3f} "
                     f"[{predicted['j_lower']:.3f}, {predicted['j_upper']:.3f}]")
            line += " (model estimate, not a measurement)"
        print(line)
    if report["resumed"] is not None:
        print(f"resume: {report['resumed']['text']}")
    if report["journal"]:
        print(f"proposal journal: {report['journal']}")
    if report["state"]:
        print(f"state: {report['state']}")
    if report["dry_run"]:
        print("dry-run: no journal and no state written")
    if report.get("time_fit"):
        print("time-fit: no journal and no state written")
    if report.get("notes"):
        for note in report["notes"]:
            print(f"note: {note}")


# --------------------------------------------------------------------------- run


def run_follow(run_paths, *, out: Path | None = None, resume: Path | None = None,
               dry_run: bool = False, min_rows: int | None = None,
               budget: int = DEFAULT_BUDGET, batch: int | None = None,
               smoke: int | None = None, time_fit: bool = False,
               _fit=None, _propose=None, _cohort: Cohort | None = None,
               root: Path = ROOT) -> dict:
    """Build the cohort, fit once, and issue proposals (or just measure, for a dry run)."""
    root = Path(root)
    reuse = None
    cohort_started = time.perf_counter()
    if _cohort is None:
        if resume is not None:
            try:
                cached_state = _read_json(Path(resume))
            except (OSError, ValueError, FollowRefusal):
                cached_state = {}
            if cached_state.get("schema") == STATE_SCHEMA:
                reuse = {entry["observation_id"]: entry
                         for entry in cached_state.get("cohort_cache") or []
                         if isinstance(entry, dict) and entry.get("observation_id")}
        cohort = build_cohort(run_paths, min_rows=min_rows, root=root, reuse=reuse)
    else:
        cohort = _cohort
    cohort_seconds = (None if _cohort is not None
                      else time.perf_counter() - cohort_started)
    if min_rows is not None and int(min_rows) < cohort.trigger:
        raise FollowRefusal(
            f"--min-rows {int(min_rows)} is below the section 4b trigger {cohort.trigger} = "
            f"max({TRIGGER_MIN_ROWS}, {TRIGGER_ROWS_PER_CONTROL} x {cohort.d} searched "
            "controls); the trigger cannot be lowered")
    if cohort.admission.status not in (STATUS_OK, "insufficient_data"):
        raise FollowRefusal(
            f"{cohort.anchor}: cohort admission {cohort.admission.status!r}: "
            f"{cohort.admission.detail or '; '.join(cohort.admission.reasons)}")
    if cohort.admitted < cohort.floor:
        raise FollowRefusal(trigger_shortfall(cohort.admitted, cohort.floor, cohort.trigger,
                                              cohort.d, str(cohort.anchor)))
    if cohort.admission.status != STATUS_OK:
        raise FollowRefusal(
            f"{cohort.anchor}: cohort training set not available: "
            f"{cohort.admission.detail or '; '.join(cohort.admission.reasons)}")
    if smoke is not None:
        budget = int(smoke)
    if int(budget) < 1:
        raise FollowRefusal(f"--budget must be >= 1, got {budget}")
    run_id = str(cohort.anchor.name)
    out = Path(out) if out is not None else root / "runs" / "bo_follow" / run_id
    journal_path = out / JOURNAL_NAME
    state_path = out / "state.json"
    state = None
    resumed = None
    if resume is not None:
        state = load_state(Path(resume), cohort=cohort)
        if state.get("journal") and str(journal_path) != str(state["journal"]):
            raise FollowRefusal(
                f"--out {out} does not hold the journal this state used "
                f"({state['journal']}); refusing to split the proposal stream")
        if int(budget) < int(state["proposal_index"]):
            raise FollowRefusal(
                f"--budget {budget} < {state['proposal_index']} proposals already issued; "
                "the budget cannot shrink below issued proposals")
        if smoke is not None and int(state["proposal_index"]) >= int(budget):
            raise FollowRefusal(
                f"--smoke {budget} but the state already has {state['proposal_index']} "
                "proposals issued")
        resumed = {"path": str(resume), "proposal_index": int(state["proposal_index"])}
    elif not dry_run and not time_fit and state_path.is_file():
        raise FollowRefusal(
            f"{state_path} already exists; pass --resume {state_path} to continue or choose "
            "another --out (a silent restart would issue duplicate proposals)")

    digest = _rows_digest(cohort.admission)
    fit_result = None
    needs_fit = (state is None or state.get("rows_digest") != digest
                 or (state.get("fitted") or {}).get("status") != "ok")
    if needs_fit or dry_run or time_fit:
        try:
            fit_result = fit_with_retry(cohort.admission.training, seed=cohort.study_seed,
                                        _fit=_fit)
        except Exception as exc:  # noqa: BLE001 - a fit failure is a typed refusal
            raise FollowRefusal(f"fit raised {type(exc).__name__}: {exc}") from None
        if getattr(fit_result, "status", None) != "ok":
            raise FollowRefusal(
                f"fit refused ({fit_result.status!r}): {fit_result.reason}: "
                f"{fit_result.detail or ''}; no proposal is fabricated")
    fitted_block = None
    if fit_result is not None:
        fitted_block = {
            "status": fit_result.status, "reason": fit_result.reason, "n": fit_result.n,
            "d": fit_result.d, "seed": int(cohort.study_seed),
            "model_policy": fit_result.model_policy,
            "hyperparameters": dict(fit_result.hyperparameters or {}),
            "library_versions": dict(fit_result.library_versions or {}),
            "timing_s": fit_result.timing_s, "rows_digest": digest,
        }
        fitted = fit_result
    else:
        fitted = None  # no refit: the persisted fit metadata is reused

    if state is None:
        if fitted is None:
            raise FollowRefusal("no fitted model and no state; cannot start a proposal stream")
        turbo_state = turbo.initial_state(cohort.admission.training)
        state = new_state(cohort=cohort, budget=int(budget),
                          batch=int(batch or DEFAULT_BATCH), fitted=fitted_block,
                          turbo_state=turbo_state, digest=digest,
                          journal_path=None if (dry_run or time_fit) else str(journal_path))
    else:
        if fit_result is not None:
            state["fitted"] = fitted_block
            state["rows_digest"] = digest
            state["rows_admitted"] = cohort.admitted
            state["rows_design_hashes"] = sorted(
                {obs.geometry_hash for obs in cohort.admission.observations if obs.geometry_hash})
        state["budget"] = int(budget)
        if batch is not None:
            state["batch"] = int(batch)
    state["_observations"] = cohort.admission.observations
    state["cohort_cache"] = list(cohort.cohort_cache)
    resolution_info = apply_resolutions(state, cohort.rows_by_design)
    if resolution_info["applied"]:
        state.setdefault("notes", []).append(
            f"replayed {resolution_info['applied']} solved proposal outcome(s) into the "
            "trust region")
    try:
        state["_turbo"] = turbo.TurboState.from_dict(state["_turbo"].to_dict())
    except (TypeError, ValueError) as exc:
        raise FollowRefusal(f"trust-region state refused: {exc}") from None

    journal = None
    if not dry_run and not time_fit:
        journal = BenchmarkJournal(journal_path)
        if journal.repair_incomplete_tail():
            state.setdefault("notes", []).append(
                "repaired an incomplete proposal-journal tail (complete records intact)")
        if state.get("journal") is None:
            state["journal"] = str(journal_path)

    pending = [entry for entry in state["issued"] if entry.get("resolution") == "pending"]
    remaining = int(budget) - int(state["proposal_index"])
    if time_fit or smoke is not None:
        cap = 1
    elif batch is not None:
        cap = int(batch)
    elif state is not None:
        cap = int(state.get("batch") or DEFAULT_BATCH)
    else:
        cap = DEFAULT_BATCH
    to_issue_hint = max(0, min(cap - len(pending), remaining))
    if to_issue_hint > 0 and fitted is None:
        try:
            fit_result = fit_with_retry(cohort.admission.training, seed=cohort.study_seed,
                                        _fit=_fit)
        except Exception as exc:  # noqa: BLE001
            raise FollowRefusal(f"refit raised {type(exc).__name__}: {exc}") from None
        if getattr(fit_result, "status", None) != "ok":
            raise FollowRefusal(f"refit refused: {fit_result.reason}: {fit_result.detail}")
        fitted = fit_result
        state.setdefault("notes", []).append("refit after a partially issued batch")
    timings = []
    issued_now = []
    if to_issue_hint > 0:
        # One proposal first, then let the measured cost choose the default batch (section 4b).
        issued_now += issue_proposals(
            state=state, fitted=fitted,
            space=cohort.space, cfg=cohort.cfg, identity=cohort.identity,
            run_label=run_id, journal=journal, batch=len(pending) + 1, budget=int(budget),
            seed=cohort.study_seed, propose_fn=_propose,
            on_issued=(lambda entry: _write_json(state_path, state_to_dict(state))
                       if journal is not None else None))
        if issued_now:
            timings.extend(float(e.get("propose_seconds") or 0.0) for e in issued_now)
        if batch is None and not time_fit and smoke is None and cap == DEFAULT_BATCH:
            solve = _solve_reference(cohort.records, cohort.run_metas)
            one = idle_fraction((fit_result.timing_s if fit_result else
                                 (state.get("fitted") or {}).get("timing_s")),
                                timings[0] if timings else 0.0, solve["seconds"], 1)
            four = idle_fraction((fit_result.timing_s if fit_result else
                                  (state.get("fitted") or {}).get("timing_s")),
                                 timings[0] if timings else 0.0, solve["seconds"], 4)
            if one is not None and one > IDLE_CEILING and four is not None \
                    and four <= IDLE_CEILING:
                cap = 4
                state["batch"] = 4
                state.setdefault("notes", []).append(
                    f"auto-batch 4: fit at batch 1 would idle the GPU {one:.1%}")
        if cap > len(pending) + len(issued_now):
            issued_now += issue_proposals(
                state=state, fitted=fitted,
                space=cohort.space, cfg=cohort.cfg, identity=cohort.identity,
                run_label=run_id, journal=journal, batch=cap, budget=int(budget),
                seed=cohort.study_seed, propose_fn=_propose,
                on_issued=(lambda entry: _write_json(state_path, state_to_dict(state))
                           if journal is not None else None))
            timings.extend(float(e.get("propose_seconds") or 0.0)
                           for e in issued_now[1:])
    if journal is not None:
        _write_json(state_path, state_to_dict(state))
    propose_seconds = float(sum(timings))
    mean_propose = float(np.mean(timings)) if timings else None
    idle_mean_propose = mean_propose
    if idle_mean_propose is None:
        stored = [float(entry["propose_seconds"]) for entry in state["issued"]
                  if entry.get("propose_seconds") is not None]
        if stored:
            idle_mean_propose = float(np.mean(stored))
    fit_seconds = (float(fit_result.timing_s) if fit_result is not None and
                   fit_result.timing_s is not None else None)
    if fit_seconds is None and state.get("fitted"):
        fit_seconds = state["fitted"].get("timing_s")
    solve = _solve_reference(cohort.records, cohort.run_metas)
    idle = recommend_batch(fit_seconds, idle_mean_propose, solve["seconds"])
    rows = {
        "records": cohort.counts.get("records", 0),
        "ok": cohort.counts.get("ok", 0),
        "not_ok": cohort.counts.get("not_ok", 0),
        "cached": sum(1 for record in cohort.records if record.get("cached") is True),
        "unique_valid": cohort.admitted,
        "duplicates": int(cohort.admission.counts.get("duplicates", 0)),
        "typed_refusals": sum(1 for note in cohort.refusals if note.reason != "row_not_ok"),
        "admission_refusals": len(cohort.admission.refusals),
        "refusal_sample": [note.to_dict() for note in cohort.refusals[:8]]
                         + [item.to_dict() for item in cohort.admission.refusals[:8]],
    }
    training = cohort.admission.training
    report = {
        "schema": REPORT_SCHEMA,
        "protocol": PROTOCOL,
        "tool": TOOL,
        "anchor_run": str(cohort.anchor),
        "runs": cohort.runs,
        "horn_type": _horn_type(cohort),
        "identity": dict(cohort.identity),
        "keys": list(cohort.keys),
        "d": cohort.d,
        "trigger": cohort.trigger,
        "floor": cohort.floor,
        "rows": rows,
        "cohort_seconds": cohort_seconds,
        "training": {"used": int(getattr(training, "n", 0) or 0),
                     "admitted": cohort.admitted, "n_max": TRAIN_N_MAX,
                     "capped": cohort.admitted > TRAIN_N_MAX},
        "fit": {"seconds": fit_seconds,
                "n": (fit_result.n if fit_result is not None else
                      (state.get("fitted") or {}).get("n")),
                "d": (fit_result.d if fit_result is not None else
                      (state.get("fitted") or {}).get("d")),
                "refit": bool(needs_fit), "status": "ok"},
        "propose": {"n": len(issued_now), "seconds": propose_seconds,
                    "mean_seconds": mean_propose,
                    "idle_mean_seconds": idle_mean_propose,
                    "candidates": [{key: entry.get(key) for key in
                                    ("proposal_index", "design_hash", "predicted",
                                     "propose_seconds")} for entry in issued_now]},
        "solve_reference": solve,
        "idle": idle,
        "resumed": (None if resumed is None else {
            "path": resumed["path"],
            "proposal_index": state["proposal_index"],
            "refit": bool(needs_fit),
            "pending": len([e for e in state["issued"] if e.get("resolution") == "pending"]),
            "text": (f"{resumed['path']}: {state['proposal_index']} issued, "
                     f"{len([e for e in state['issued'] if e.get('resolution') == 'pending'])} "
                     f"pending, {'refit' if needs_fit else 'no refit (rows unchanged)'}")}),
        "journal": (None if journal is None else str(journal_path)),
        "state": (None if (dry_run or time_fit) else str(state_path)),
        "dry_run": bool(dry_run),
        "time_fit": bool(time_fit),
        "imported": imported_from(),
        "notes": list(state.get("notes") or []),
        "identity_counts": dict(cohort.admission.counts),
        "incomplete_tail": cohort.incomplete_tail,
    }
    if not dry_run and not time_fit:
        _write_json(out / "report.json", report)
    return report


def _horn_type(cohort: Cohort) -> str:
    gen = getattr(cohort.space, "gen", None)
    if isinstance(gen, dict):
        rows = gen.get("rows")
        if isinstance(rows, dict) and rows.get("type"):
            return f"{rows['type']} (generator {gen.get('name', 'grid')})"
        profiles = []
        for key in ("profile_h", "profile_v"):
            block = gen.get(key)
            if isinstance(block, dict) and block.get("type"):
                profiles.append(str(block["type"]))
        if profiles:
            return f"{'/'.join(sorted(set(profiles)))} (generator {gen.get('name', 'typology')})"
        return f"generator {gen.get('name', '?')}"
    return f"{getattr(cohort.space, 'family', '?')} (native)"


# --------------------------------------------------------------------------- CLI


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Rev 6.2 section 4b TuRBO follow-up (CPU only)")
    parser.add_argument("--run", type=Path, action="append", default=[],
                        help="screen run dir. The FIRST run is the current run and anchors "
                             "the identity and bounds; repeat earlier runs after it to reuse "
                             "their solves that lie inside the current bounds")
    parser.add_argument("--min-rows", type=int, default=None,
                        help="admission floor (default and hard floor: the section 4b trigger)")
    parser.add_argument("--budget", type=int, default=DEFAULT_BUDGET,
                        help="total TuRBO proposals for this run (default 60)")
    parser.add_argument("--resume", type=Path, default=None, help="state.json to continue")
    parser.add_argument("--dry-run", action="store_true",
                        help="count, fit and propose on the CPU but write nothing")
    parser.add_argument("--smoke", type=int, default=None,
                        help="issue N proposals at batch 1 (3-solve smoke before a real arm)")
    parser.add_argument("--batch", type=int, default=None,
                        help="proposals per fit (default 1; the cost rule may pick 4)")
    parser.add_argument("--out", type=Path, default=None, help="artifact directory")
    parser.add_argument("--time-fit", action="store_true",
                        help="print rows used, fit/propose seconds and the implied GPU idle")
    parser.add_argument("--roundtrip-check", action="store_true",
                        help="prove stored designs convert to search coordinates and back")
    args = parser.parse_args(argv)
    try:
        if args.roundtrip_check:
            if args.run or args.dry_run:
                parser.error("--roundtrip-check takes neither --run nor --dry-run")
            report = roundtrip_check()
            _print_roundtrip(report)
            return 0 if not report["failed"] else 2
        if not args.run:
            parser.error("--run is required (repeatable) unless --roundtrip-check is used")
        report = run_follow(args.run, out=args.out, resume=args.resume,
                            dry_run=args.dry_run, min_rows=args.min_rows,
                            budget=args.budget, batch=args.batch, smoke=args.smoke,
                            time_fit=args.time_fit)
        _print_follow(report)
        return 0
    except FollowRefusal as exc:
        print(f"rev6_bo_follow REFUSED: {exc}", file=sys.stderr)
        return 2
    except (BenchmarkJournalError, BenchmarkJournalConflict) as exc:
        print(f"rev6_bo_follow REFUSED: proposal journal: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
