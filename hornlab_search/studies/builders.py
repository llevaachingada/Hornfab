"""Real study-scoped artifact builders (protocol ``bo-study-v1.1`` M3).

The functions here turn a draft study + explicit, resolvable inputs into the
immutable artifacts the rest of the workflow consumes::

    freeze_snapshot(service, study_id, *, root, spec=None, idempotency_key=None)
    build_training(service, study_id, *, root, spec=None, idempotency_key=None)
    build_analysis(service, study_id, *, root, spec=None, idempotency_key=None)
    build_proposal(service, study_id, *, root, policy=None, seed=None, idempotency_key=None)

Design rules (frozen in the spec):

* every *write* goes through the study service's atomic, hash-verified,
  content-addressed publication; no dataset/cache/acoustic path is written and
  no writable ``DatasetStore`` is ever constructed;
* every input path must exist; a missing/unreadable input is a typed
  :class:`~hornlab_search.studies.schema.Unavailable` naming the exact path,
  never a fabricated empty artifact;
* the default source is the committed evidence at
  ``docs/evidence/bo_study_2026-11-12/`` for the signed native task
  (``native__ath_core_v4`` / ``native_ath_core_2in_v4``);
* predictions are never appended to measured rows, and a missing optional
  BoTorch engine is an explicit ``capability_missing`` result, not a fake
  candidate.

Nothing in this module imports torch/botorch at import time or calls a solver,
mesher, GPU, lane or job manager.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .schema import (PROTOCOL, Conflict, StudyError, Unavailable, canonical, digest)

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TASK_NAME = "native__ath_core_v4"
DEFAULT_BRIEF_NAME = "native_ath_core_2in_v4"
DEFAULT_CONFIG = (REPO_ROOT / "examples" / "typologies" / "campaign_2026-10-26_v4"
                  / "native__ath_core_v4.yaml")
DEFAULT_BRIEF = (REPO_ROOT / "examples" / "briefs" / "campaign_2026-10-26_v4"
                 / "native_ath_core_2in_v4.yaml")
DEFAULT_EVIDENCE_ROOT = REPO_ROOT / "docs" / "evidence" / "bo_study_2026-11-12"
DEFAULT_SCORES = DEFAULT_EVIDENCE_ROOT / "r0" / "offline_scores.json"
DEFAULT_COHORTS = DEFAULT_EVIDENCE_ROOT / "s0" / "cohorts.json"
DEFAULT_CATALOG = REPO_ROOT / "scratch" / "bo_m0" / "s0" / "catalog" / "catalog.csv"
DEFAULT_DATASET_ROOT = REPO_ROOT / "dataset"
DEFAULT_TRAINING_JSON = DEFAULT_EVIDENCE_ROOT / "b2_native" / "native_trainingset.json"
DEFAULT_POOL_JSON = REPO_ROOT / "scratch" / "bo_m0" / "m2" / "pools" / "pool-20261112.json"

# Home 80x60/700 target task (registered 2026-11-13, objective v7).
# Evidence root does NOT exist until the first cohort of runs completes; any
# snapshot or training build for this task fails with Unavailable (insufficient
# data) until explicit source paths are supplied by the caller.
HOME_TASK_NAME = "p80x60__osse_ext_throat_home700_v7"
HOME_BRIEF_NAME = "room_80x60_700_hf1440_v7"
HOME_CONFIG = (REPO_ROOT / "examples" / "typologies" / "print_80x60_2026-11-13"
               / "p80x60__osse_ext_throat_700_v7.yaml")
HOME_BRIEF = (REPO_ROOT / "examples" / "briefs" / "print_80x60_2026-11-13"
              / "room_80x60_700_hf1440_v7.yaml")
HOME_OBJECTIVE_VERSION = 7
HOME_SEED5678_TASK_NAME = "p80x60__osse_ext_throat_home700_v7_seed5678"
HOME_SEED5678_CONFIG = (HOME_CONFIG.parent / "p80x60__osse_ext_throat_700_v7_seed5678.yaml")

# Home LANDSCAPE task (registered 2026-11-15, objective v7): 80H x 50V, no K-law mouth, vertical half-weighted.
# Cohort comes from night home_landscape_a_2026-11-15 (CMA seeds of this exact config).
LANDSCAPE_TASK_NAME = "hl__ext_throat_hvlaw_v7"
LANDSCAPE_CONFIG = (REPO_ROOT / "examples" / "typologies" / "home_landscape_2026-11-15"
                    / "hl__ext_throat_hvlaw_v7.yaml")
LANDSCAPE_BRIEF = (REPO_ROOT / "examples" / "briefs" / "home_landscape_2026-11-15"
                   / "room_landscape_80x50_700_hf1440_v7.yaml")

# Home 80x60 strict-coverage cell (registered 2026-11-15, objective v7): 231 usable rows, d=9.
# Cohort: runs/bo_multityp_2026-11-16/ext_throat_hvlaw_cov/cohort.
P80X60_EXT_THROAT_HVLAW_COV_TASK_NAME = "p80x60__ext_throat_hvlaw_cov_v7"
P80X60_EXT_THROAT_HVLAW_COV_CONFIG = (
    REPO_ROOT / "examples" / "typologies" / "bo_vs_cma_2026-11-15"
    / "p80x60__ext_throat_hvlaw_cov_v7.yaml")
P80X60_EXT_THROAT_HVLAW_COV_BRIEF = (
    REPO_ROOT / "examples" / "briefs" / "print_80x60_2026-11-13"
    / "room_80x60_700_hf1440_v7_cov.yaml")

# PRINT 80x60/700 ATH-core cell (registered 2026-11-15, objective v7): 219 usable rows, d=14.
# Cohort: runs/bo_multityp_2026-11-16/ath_core_14in/cohort.
P80X60_ATH_CORE_14IN_HOME700_TASK_NAME = "p80x60__ath_core_14in_home700_v7"
P80X60_ATH_CORE_14IN_HOME700_CONFIG = (
    REPO_ROOT / "examples" / "typologies" / "print_80x60_2026-11-13"
    / "p80x60__ath_core_14in_700_v7.yaml")
P80X60_ATH_CORE_14IN_HOME700_BRIEF = (
    REPO_ROOT / "examples" / "briefs" / "print_80x60_2026-11-13"
    / "room_80x60_700_hf1440_v7.yaml")

# HOME 80x60 ATH CORE-style law cell (registered 2026-11-15, objective v7): 206 usable rows, d=9.
# Cohort: runs/bo_multityp_2026-11-16/ext_throat_corelaw/cohort.
P80X60_EXT_THROAT_CORELAW_TASK_NAME = "p80x60__ext_throat_corelaw_v7"
P80X60_EXT_THROAT_CORELAW_CONFIG = (
    REPO_ROOT / "examples" / "typologies" / "suggest_ab_2026-11-14"
    / "p80x60__ext_throat_corelaw_v7.yaml")
P80X60_EXT_THROAT_CORELAW_BRIEF = (
    REPO_ROOT / "examples" / "briefs" / "print_80x60_2026-11-13"
    / "room_80x60_700_hf1440_v7.yaml")

# Atlas OSSE ext-throat cell (registered 2026-11-15, objective v7): 256 rows (limit-capped), d=6.
# Cohort: runs/bo_multityp_2026-11-16/atlas_osse_ext_throat/cohort. Brief resolved from the
# config's own brief_file (the filename says _v5 but the applied objective is v7).
ATLAS_OSSE_EXT_THROAT_TASK_NAME = "atlas__osse_ext_throat"
ATLAS_OSSE_EXT_THROAT_CONFIG = (
    REPO_ROOT / "examples" / "typologies" / "atlas_2026-10-30"
    / "atlas__osse_ext_throat.yaml")
ATLAS_OSSE_EXT_THROAT_BRIEF = (
    REPO_ROOT / "examples" / "briefs" / "hardened_2026-10-29_v5"
    / "b1w_hifi_90x60_850_wide_v5.yaml")

# COMPACT400 v10 (objective v10xo) task (registered 2026-11-21).  Config is the compact400
# fold-warm leader cell (published v10 1.4214); its brief_file resolves to the compact400 v10xo
# brief.  Version 10 is opt-in for production studies only through a registered task like this.
COMPACT400_V10XO_TASK_NAME = "compact400__fold_warm_v10xo"
COMPACT400_V10XO_CONFIG = (
    REPO_ROOT / "examples" / "typologies" / "compact400_2026-11-19"
    / "c4_01_fold_warm__hl__osse_rrect_fold_warm_v7__b6_v10_s1.yaml")
COMPACT400_V10XO_BRIEF = (
    REPO_ROOT / "examples" / "briefs" / "compact400_2026-11-19"
    / "compact400_xo1000_1400_hf1440_v10xo.yaml")
COMPACT400_V10XO_OBJECTIVE_VERSION = 10

# HOME v10 morph task (registered 2026-11-21).  A d=14 production v10 task with a completed
# single-ES source run that carries the full C sidecar, so the audit's covariance-transfer
# pilot is runnable on the registered task.  Version 10 is opt-in through the registry.
HOME_V10_TASK_NAME = "home_v10__morph"
HOME_V10_CONFIG = (
    REPO_ROOT / "examples" / "typologies" / "b6_2026-11-19"
    / "hl__osse_rrect_morph_v7__b6_v10_s1.yaml")
HOME_V10_BRIEF = (
    REPO_ROOT / "examples" / "briefs" / "home_landscape_2026-11-18_v10"
    / "room_landscape_80x50_700_hf1440_v10.yaml")
HOME_V10_OBJECTIVE_VERSION = 10

# HOME 900 v11 CD task (registered 2026-11-21).  The real config lives under fav8_2026-11-20 and
# its brief_file resolves to the HOME XO900 v11 CD brief; there is no home_xo900_2026-11-20
# typology directory.  Version 11 is opt-in for production studies only through a registered task.
HOME900_V11CD_TASK_NAME = "home900__landscape_v11cd"
HOME900_V11CD_CONFIG = (
    REPO_ROOT / "examples" / "typologies" / "fav8_2026-11-20" / "fav8__x900_k1.yaml")
HOME900_V11CD_BRIEF = (
    REPO_ROOT / "examples" / "briefs" / "home_xo900_2026-11-20"
    / "room_landscape_80x50_900_hf1440_v11cd.yaml")
HOME900_V11CD_OBJECTIVE_VERSION = 11
# RX directional-throat campaign A (registered 2026-11-29, owner: "CMA first, metric BO once enough rows"):
# registered generator directional_throat_v1 on the E6_replay parent, H-only waist, Home-700 v11 brief.
# Seed/start arms are derived configs of the same task identity (same bounds/terms/brief).
DT_A_HONLY_TASK_NAME = "dt_A_honly__home700_v11cd"
DT_A_HONLY_CONFIG = (
    REPO_ROOT / "examples" / "typologies" / "directional_throat_2026-11-29" / "dt_A_honly_s1.yaml")
DT_A_HONLY_BRIEF = (
    REPO_ROOT / "examples" / "briefs" / "cd_v11_2026-11-20" / "room_landscape_80x50_700_hf1440_v11cd.yaml")
DT_A_HONLY_OBJECTIVE_VERSION = 11

# HOME XO900 2-inch PM5-constant campaign (registered 2026-12-09).  Three v11 tasks of the
# cd_pm5const_2026-11-25 campaign, each with its own generator family, a standard size5 brief and
# at least 100 compatible screen solves in the canonical dataset (study_cohort.available: 300,
# 150 and 114).  Version 11 stays opt-in: registration admits only these exact task identities;
# the identity, size-policy and >=100-solve data minimum are unchanged.  (The campaign's
# favl_pm5_size task is eligible too but its osse_rollback rows cannot be re-encoded by
# bo.data.build_native_training_set after a restart, so it is not registered until that real
# intake gap is closed.)
PM5CONST_BRIEF = (
    REPO_ROOT / "examples" / "briefs" / "home_xo900_2026-11-20"
    / "room_landscape_80x50_900_hf1440_v11cd_open115_pm5const_size5_2026-11-25.yaml")
IWAR_BEAK_PM5_TASK_NAME = "iwar_beak_pm5__home900_v11cd"
IWAR_BEAK_PM5_CONFIG = (
    REPO_ROOT / "examples" / "typologies" / "cd_pm5const_2026-11-25" / "iwar_beak_pm5.yaml")
KLANGFILM_PM5_TASK_NAME = "klangfilm_pm5__home900_v11cd"
KLANGFILM_PM5_CONFIG = (
    REPO_ROOT / "examples" / "typologies" / "cd_pm5const_2026-11-25" / "klangfilm_pm5.yaml")
ROLLED_PM5_TASK_NAME = "rolled_pm5__home900_v11cd"
ROLLED_PM5_CONFIG = (
    REPO_ROOT / "examples" / "typologies" / "cd_pm5const_2026-11-25" / "rolled_pm5.yaml")

# Task registry: maps every accepted task name to its (config, brief, objective_version).
# A task in this registry may be used by _read_task as a named task; a name absent from
# this registry is refused.  The M0 contract is frozen; registry additions do NOT alter it.
_TASK_REGISTRY: dict[str, dict] = {
    # M0 signed native task — frozen (do NOT change these paths or version)
    DEFAULT_TASK_NAME: {
        "config": DEFAULT_CONFIG,
        "brief": DEFAULT_BRIEF,
        "objective_version": 4,
    },
    # Home 80x60/700 living-room target (registered 2026-11-13)
    HOME_TASK_NAME: {
        "config": HOME_CONFIG,
        "brief": HOME_BRIEF,
        "objective_version": HOME_OBJECTIVE_VERSION,
    },
    HOME_SEED5678_TASK_NAME: {
        "config": HOME_SEED5678_CONFIG,
        "brief": HOME_BRIEF,
        "objective_version": HOME_OBJECTIVE_VERSION,
    },
    LANDSCAPE_TASK_NAME: {
        "config": LANDSCAPE_CONFIG,
        "brief": LANDSCAPE_BRIEF,
        "objective_version": 7,
    },
    P80X60_EXT_THROAT_HVLAW_COV_TASK_NAME: {
        "config": P80X60_EXT_THROAT_HVLAW_COV_CONFIG,
        "brief": P80X60_EXT_THROAT_HVLAW_COV_BRIEF,
        "objective_version": 7,
    },
    P80X60_ATH_CORE_14IN_HOME700_TASK_NAME: {
        "config": P80X60_ATH_CORE_14IN_HOME700_CONFIG,
        "brief": P80X60_ATH_CORE_14IN_HOME700_BRIEF,
        "objective_version": 7,
    },
    P80X60_EXT_THROAT_CORELAW_TASK_NAME: {
        "config": P80X60_EXT_THROAT_CORELAW_CONFIG,
        "brief": P80X60_EXT_THROAT_CORELAW_BRIEF,
        "objective_version": 7,
    },
    ATLAS_OSSE_EXT_THROAT_TASK_NAME: {
        "config": ATLAS_OSSE_EXT_THROAT_CONFIG,
        "brief": ATLAS_OSSE_EXT_THROAT_BRIEF,
        "objective_version": 7,
    },
    # Objective v10 (opt-in): compact400 v10xo cell.
    COMPACT400_V10XO_TASK_NAME: {
        "config": COMPACT400_V10XO_CONFIG,
        "brief": COMPACT400_V10XO_BRIEF,
        "objective_version": COMPACT400_V10XO_OBJECTIVE_VERSION,
    },
    HOME_V10_TASK_NAME: {
        "config": HOME_V10_CONFIG,
        "brief": HOME_V10_BRIEF,
        "objective_version": HOME_V10_OBJECTIVE_VERSION,
    },
    # Objective v11 (opt-in): HOME 900 v11 CD cell.
    HOME900_V11CD_TASK_NAME: {
        "config": HOME900_V11CD_CONFIG,
        "brief": HOME900_V11CD_BRIEF,
        "objective_version": HOME900_V11CD_OBJECTIVE_VERSION,
    },
    DT_A_HONLY_TASK_NAME: {
        "config": DT_A_HONLY_CONFIG,
        "brief": DT_A_HONLY_BRIEF,
        "objective_version": DT_A_HONLY_OBJECTIVE_VERSION,
    },
    IWAR_BEAK_PM5_TASK_NAME: {
        "config": IWAR_BEAK_PM5_CONFIG,
        "brief": PM5CONST_BRIEF,
        "objective_version": 11,
    },
    KLANGFILM_PM5_TASK_NAME: {
        "config": KLANGFILM_PM5_CONFIG,
        "brief": PM5CONST_BRIEF,
        "objective_version": 11,
    },
    ROLLED_PM5_TASK_NAME: {
        "config": ROLLED_PM5_CONFIG,
        "brief": PM5CONST_BRIEF,
        "objective_version": 11,
    },
}

SNAPSHOT_SCHEMA = "study-snapshot-v1"
TRAINING_MANIFEST_SCHEMA = "study-training-manifest-v1"
ANALYSIS_SCHEMA = "study-analysis-v1"
MODEL_MANIFEST_SCHEMA = "study-model-manifest-v1"
POOL_MANIFEST_SCHEMA = "study-pool-manifest-v1"
PROPOSAL_SCHEMA = "study-proposal-v1"
DATASET_SCHEMA = "study-training-dataset-v1"
PARETO_METRICS_SCHEMA = "study-pareto-metrics-v1"
PARETO_METRICS_KIND = "pareto_metrics"

POOL_STATUS_NOTE = "cheap-check-passed; mesh/acoustic eligibility unknown"
_ALLOWED_TASK_NAMES = {
    DEFAULT_TASK_NAME, DEFAULT_CONFIG.stem, DEFAULT_BRIEF_NAME, DEFAULT_BRIEF.stem,
    HOME_TASK_NAME, HOME_CONFIG.stem, HOME_BRIEF_NAME, HOME_BRIEF.stem,
    HOME_SEED5678_TASK_NAME, HOME_SEED5678_CONFIG.stem,
    LANDSCAPE_TASK_NAME, LANDSCAPE_CONFIG.stem,
    P80X60_EXT_THROAT_HVLAW_COV_TASK_NAME, P80X60_EXT_THROAT_HVLAW_COV_CONFIG.stem,
    P80X60_ATH_CORE_14IN_HOME700_TASK_NAME, P80X60_ATH_CORE_14IN_HOME700_CONFIG.stem,
    P80X60_EXT_THROAT_CORELAW_TASK_NAME, P80X60_EXT_THROAT_CORELAW_CONFIG.stem,
    ATLAS_OSSE_EXT_THROAT_TASK_NAME, ATLAS_OSSE_EXT_THROAT_CONFIG.stem,
    COMPACT400_V10XO_TASK_NAME,
    HOME_V10_TASK_NAME,
    HOME900_V11CD_TASK_NAME,
    DT_A_HONLY_TASK_NAME,
    IWAR_BEAK_PM5_TASK_NAME, IWAR_BEAK_PM5_CONFIG.stem,
    KLANGFILM_PM5_TASK_NAME, KLANGFILM_PM5_CONFIG.stem,
    ROLLED_PM5_TASK_NAME, ROLLED_PM5_CONFIG.stem,
}


def registered_objective_versions() -> frozenset[int]:
    """Objective versions that appear in the explicit production task registry."""
    return frozenset(int(entry["objective_version"]) for entry in _TASK_REGISTRY.values())


def registered_task_for(objective_version, config, brief):
    """Return the registry entry matching (version, config, brief) or ``None``.

    Paths are compared after resolution so a snapshot's absolute paths match the registry's
    repository paths.  This is the exact-path basis; :func:`registered_task_match` additionally
    admits a derived config that preserves the registered task identity.
    """
    try:
        version = int(objective_version)
    except (TypeError, ValueError):
        return None
    if config is None or brief is None:
        return None
    try:
        config_path, brief_path = Path(config).resolve(), Path(brief).resolve()
    except (OSError, TypeError, ValueError):
        return None
    for entry in _TASK_REGISTRY.values():
        if int(entry["objective_version"]) != version:
            continue
        try:
            if (entry["config"].resolve() == config_path
                    and entry["brief"].resolve() == brief_path):
                return entry
        except OSError:
            continue
    return None


def _brief_content_sha256(brief) -> str:
    """Location- and formatting-independent identity of a **resolved** brief.

    The same resolved brief reaches a task from a brief file, from a run snapshot's embedded
    copy, or from a launchpad draft's own copy (a re-serialised YAML file).  Raw file bytes differ
    between those spellings for one unchanged task, so identity is the canonical payload of the
    resolved brief with loader metadata removed; any field that changes the task (target,
    weights, objective block, envelope, driver, grid, mounting...) changes the hash.
    """
    payload = {k: v for k, v in dict(brief or {}).items() if k not in ("path", "config", "brief")}
    text = json.dumps(payload, sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _brief_file_sha256(config_path) -> str:
    """sha256 of the resolved brief a config is actually scored with.

    ``Brief.brief_hash()`` folds loader metadata (the config/brief paths) and is therefore not
    location-independent for two configs that resolve the same brief.  The matched-arm admission
    needs the brief's content identity, whether the config carries an embedded brief (a run
    snapshot) or a ``brief_file`` (a source config), so both are resolved through ``load_config``
    and hashed as the canonical resolved payload.
    """
    from hornlab_search.config import load_config

    return _brief_content_sha256(load_config(config_path).brief or {})


def _task_identity(config_path) -> dict:
    """Canonical NON-search task identity of a resolved config.

    A matched-benchmark arm or an Explorer "start at this horn" draft may differ in optimizer
    *treatment* (algorithm, budget, seed, restarts, surrogate, warm start, gates) and in the
    **starting coordinates of searched knobs**.  Neither changes the optimization problem, so
    neither is identity.

    Everything that changes the feasible space or the physics remains identity: family, the
    normalized bounds (including ``search: False`` pins), fixed parameter values, parameter
    links (``search.links``), the generator/shape law, mesh, solve, mounting, grid, target,
    objective, weights and the resolved brief content.  The seed is the *resolved* seed with
    only the searched coordinates removed, so a missing active knob filled with its bound
    midpoint and the same knob written out explicitly are one identity.
    """
    import copy

    from hornlab_search.config import load_config
    from hornlab_search.design.space import DesignSpace

    cfg = load_config(config_path)
    raw = dict(cfg.raw or {})
    search = getattr(cfg, "search", None)
    links = getattr(search, "links", None) if search is not None else None
    for key in ("brief", "brief_file", "description", "name", "search", "seed_params", "bounds"):
        raw.pop(key, None)
    # Normalize textual spellings (absent ``search``/``log`` keys, key order) to the space the
    # loader actually builds, so a formatting change is not a new task.
    bounds = {str(k): {"lo": float(b["lo"]), "hi": float(b["hi"]),
                       "search": bool(b.get("search", True)),
                       "log": bool(b.get("log", False))}
              for k, b in (cfg.bounds_raw or {}).items()}
    space = DesignSpace.from_config(cfg)
    fixed_seed = copy.deepcopy(getattr(space, "seed_knobs", space.seed.params))
    for key in space.keys():
        _drop_setting(fixed_seed, key)
    identity = {"objective_version": int(cfg.objective_version),
                "brief_sha256": _brief_file_sha256(config_path),
                "bounds": bounds,
                "fixed_seed": fixed_seed,
                "task": raw}
    if links:
        identity["links"] = links
    return identity


def _drop_setting(params: dict, key: str) -> None:
    """Remove one searched coordinate from a seed mapping; fixed settings stay."""
    if not isinstance(params, dict):
        return
    if key in params:
        params.pop(key)
        return
    parts = key.split(".")
    cur = params
    for part in parts[:-1]:
        if not isinstance(cur, dict) or part not in cur:
            return
        cur = cur[part]
    if isinstance(cur, dict):
        cur.pop(parts[-1], None)


def _task_identity_hash(config_path) -> str:
    payload = json.dumps(_task_identity(config_path), sort_keys=True, default=str,
                         separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def registered_task_match(objective_version, config, brief):
    """Admission match: exact registered path first, then an unchanged task identity.

    Returns ``{"entry": <registry entry>, "basis": "exact_path"|"derived_task_identity"}`` or
    ``None``.  The derived basis exists for the controlled matched-benchmark orchestrator (one
    arm config per treatment) and for the Explorer's "start at this horn" draft.  It never admits
    a different brief, objective version, bounds, target, objective, weights, mesh, solve,
    parameter link, fixed setting or family: only optimizer treatment, the starting coordinates
    of searched knobs, and descriptive metadata may differ.  v4/v7 keep their historical blanket
    admission in :func:`hornlab_search.studies.production.objective_admission`; this helper is
    used for the opt-in v10/v11 registry only.
    """
    exact = registered_task_for(objective_version, config, brief)
    if exact is not None:
        return {"entry": exact, "basis": "exact_path"}
    try:
        version = int(objective_version)
    except (TypeError, ValueError):
        return None
    if version not in (10, 11) or config is None or brief is None:
        return None

    def _brief_sha(path) -> str | None:
        """Resolved brief content hash; the file spelling/formatting must not decide identity."""
        p = Path(str(path))
        candidates = [p] if p.is_absolute() else [Path(config).resolve().parent / p, p,
                                                  REPO_ROOT / p]
        from hornlab_search.config import load_brief
        for candidate in candidates:
            if candidate.is_file():
                try:
                    return _brief_content_sha256(load_brief(candidate))
                except (OSError, TypeError, ValueError, KeyError):
                    return None
        return None

    for entry in _TASK_REGISTRY.values():
        if int(entry["objective_version"]) != version:
            continue
        try:
            if _task_identity_hash(entry["config"]) != _task_identity_hash(config):
                continue
            want_brief = _brief_sha(entry["brief"])
            got_brief = _brief_sha(brief)
            if want_brief is None or want_brief != got_brief:
                continue
        except (OSError, TypeError, ValueError, KeyError):
            continue
        return {"entry": entry, "basis": "derived_task_identity"}
    return None


# --------------------------------------------------------------------------- helpers


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_bytes(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def _json_value(value):
    """Coerce numpy/scalar values to strict, finite JSON (no NaN/Infinity)."""
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise StudyError("artifact contains a non-finite float")
        return value
    if hasattr(value, "item") and not isinstance(value, (bytes, bytearray)):
        return _json_value(value.item())
    if isinstance(value, (bytes, bytearray)):
        return hashlib.sha256(bytes(value)).hexdigest()
    if isinstance(value, (list, tuple)):
        return [_json_value(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _json_value(v) for k, v in value.items()}
    return str(value)


def _json_bytes(value) -> bytes:
    return canonical(_json_value(value)).encode("utf-8")


def _deterministic_npz(arrays: dict) -> bytes:
    """Write an ``.npz`` with fixed member timestamps so bytes are reproducible.

    ``np.savez`` embeds the current time in the zip members; this writer keeps
    the same ``np.load`` contract but pins ``date_time`` so repeated builds of
    identical arrays hash identically.  Pickle is disabled.
    """
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        for name in sorted(arrays):
            value = arrays[name]
            if value is None:
                continue
            stream = io.BytesIO()
            import numpy as np
            np.lib.format.write_array(stream, np.asarray(value), allow_pickle=False)
            info = zipfile.ZipInfo(f"{name}.npy", date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED
            archive.writestr(info, stream.getvalue())
    return buffer.getvalue()


def _allowed_roots(root) -> tuple[Path, ...]:
    """Inputs may come from the repository (signed evidence/config) or the study root."""
    roots = [REPO_ROOT.resolve()]
    if root is not None:
        roots.append(Path(root).resolve())
    return tuple(dict.fromkeys(roots))


def _inside(path: Path, roots: tuple[Path, ...]) -> bool:
    return any(path == base or base in path.parents for base in roots)


def _resolve_input(root, value, default: Path | None, label: str) -> Path:
    """Resolve an input path, requiring it to exist **and** stay in an allowed root.

    Allowed roots are the repository root (signed evidence/config) and the
    explicit study root.  A client-supplied spec cannot read an arbitrary file
    even if it exists; a path-like or traversal value is refused as
    ``Unavailable`` naming the resolved path.  Writes happen only through the
    study store, which is rooted at the explicit study root.
    """
    if value is None:
        if default is None:
            raise Unavailable(f"{label} is required")
        path = Path(default)
    else:
        path = Path(str(value))
        if not path.is_absolute():
            # A horn-page study names its setup relative to the checkout (examples/explorer/...).
            in_study = Path(root) / path
            path = in_study if in_study.exists() or not (REPO_ROOT / path).exists() else REPO_ROOT / path
    path = path.resolve()
    if not _inside(path, _allowed_roots(root)):
        raise Unavailable(
            f"{label} is outside the allowed study/repository roots: {path}")
    if not path.exists():
        raise Unavailable(f"{label} not found: {path}")
    return path


def _canonical_ok(value) -> bool:
    return isinstance(value, str) and value.strip().lower() not in {"", "unknown", "none", "missing"}


def _load_json(path: Path, label: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise Unavailable(f"{label} could not be read: {path}: {exc}") from exc


def _study_spec(service, study_id, spec):
    study = service.get_study(study_id)
    if spec is None:
        return study, study["spec"]
    if not isinstance(spec, dict):
        raise StudyError("study spec override must be an object")
    return study, spec


def _read_task(task, *, root, config=None, brief=None):
    """Resolve config/brief/objective identity; unknown task identity refuses.

    When a named task is supplied without explicit config/brief paths, the task
    registry provides the correct defaults.  The M0 native task falls through to
    ``DEFAULT_CONFIG`` / ``DEFAULT_BRIEF`` as before; the home task uses its own
    registered paths.  Tasks absent from ``_ALLOWED_TASK_NAMES`` are refused.
    """
    task = task if isinstance(task, dict) else {}
    raw_config = config if config is not None else task.get("config")
    raw_brief = brief if brief is not None else task.get("brief")
    # Determine effective defaults from the task registry when no paths are given.
    effective_config_default = DEFAULT_CONFIG
    effective_brief_default = DEFAULT_BRIEF
    effective_version_default = 4
    if raw_config is None and raw_brief is None:
        name = task.get("name")
        if name is not None:
            name_str = str(name)
            if name_str not in _ALLOWED_TASK_NAMES:
                known = ", ".join(sorted(_TASK_REGISTRY))
                raise Unavailable(
                    f"unknown task identity {name_str!r}; known tasks: {known}")
            # Look up registry entry matching the canonical task name.
            for reg_name, entry in _TASK_REGISTRY.items():
                if name_str in (reg_name, entry["config"].stem,
                                entry["brief"].stem):
                    effective_config_default = entry["config"]
                    effective_brief_default = entry["brief"]
                    effective_version_default = entry["objective_version"]
                    break
    config_path = _resolve_input(root, raw_config, effective_config_default, "task config")
    if raw_brief is None:
        try:
            import yaml
            raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
            brief_ref = raw.get("brief_file") if isinstance(raw, dict) else None
        except Exception:  # noqa: BLE001 - unreadable config is refused below
            brief_ref = None
        if brief_ref:
            candidate = (config_path.parent / str(brief_ref))
            raw_brief = candidate.resolve() if candidate.exists() else None
    brief_path = _resolve_input(root, raw_brief, effective_brief_default, "task brief")
    from hornlab_search.config import load_config
    resolved_version = load_config(config_path).objective_version
    version = task.get("objective_version", resolved_version)
    if isinstance(version, bool) or not isinstance(version, int) or version < 0:
        raise StudyError("task objective_version must be a non-negative integer")
    if version != resolved_version:
        raise Unavailable("task objective_version disagrees with its resolved configuration")
    return {
        "config": config_path,
        "brief": brief_path,
        "config_sha256": _sha256_file(config_path),
        "brief_sha256": _sha256_file(brief_path),
        "config_name": config_path.name,
        "brief_name": brief_path.stem,
        "objective_version": version,
    }


def _read_sources(source, *, root, scores_json=None, catalog_csv=None, dataset_root=None):
    source = source if isinstance(source, dict) else {}
    scores = _resolve_input(root, scores_json if scores_json is not None
                            else source.get("scores_json", source.get("scores")),
                            DEFAULT_SCORES, "scores_json")
    catalog = _resolve_input(root, catalog_csv if catalog_csv is not None
                             else source.get("catalog_csv", source.get("catalog")),
                             DEFAULT_CATALOG, "catalog_csv")
    dataset = _resolve_input(root, dataset_root if dataset_root is not None
                             else source.get("dataset_root", source.get("dataset")),
                             DEFAULT_DATASET_ROOT, "dataset_root")
    if not dataset.is_dir():
        raise Unavailable(f"dataset_root is not a directory: {dataset}")
    return {"scores_json": scores, "catalog_csv": catalog, "dataset_root": dataset}


def _existing(service, study_id, revision, kind):
    meta = service.get_artifact_metadata(study_id, kind, revision=revision)
    return meta if meta.get("status") in ("available", "stale") else None


def _attach_once(service, study_id, revision, kind, content, dependencies, key):
    """Attach ``content`` once; a matching existing artifact is returned unchanged."""
    existing = _existing(service, study_id, revision, kind)
    sha = _sha256_bytes(content)
    if existing is not None:
        if existing.get("sha256") == sha:
            return existing
        raise Conflict(f"{kind} artifact already attached with different content")
    return service.attach_artifact(study_id, revision, kind, content, dependencies, key)


def _unwrap(meta):
    return {k: meta[k] for k in ("study_id", "revision", "kind", "sha256", "status")
            if k in meta}


# --------------------------------------------------------------------------- snapshot


def _cohort_counts(scores_payload, catalog_path):
    rows = scores_payload.get("rows") if isinstance(scores_payload, dict) else None
    rows = [r for r in rows or () if isinstance(r, dict)]
    statuses = Counter(str(r.get("status") or "unknown") for r in rows)
    complete = statuses.get("exact_complete", 0)
    catalogue_rows = 0
    configs = set()
    try:
        import csv
        with open(catalog_path, encoding="utf-8", newline="") as fh:
            for rec in csv.DictReader(fh):
                catalogue_rows += 1
                name = str(rec.get("config_name") or "").strip()
                if name:
                    configs.add(name)
    except OSError as exc:
        raise Unavailable(f"catalog_csv could not be read: {catalog_path}: {exc}") from exc
    return {
        "scores": {
            "records": len(rows),
            "ok": complete,
            "failed": len(rows) - complete,
            "failed_by_status": {k: v for k, v in sorted(statuses.items())
                                 if k != "exact_complete"},
            "unique_geometries": len({str(r.get("design_hash")) for r in rows
                                      if r.get("design_hash")}),
            "unique_physical_solves": len({str(r.get("physical_id")) for r in rows
                                           if r.get("physical_id")}),
            "unknown_provenance": {
                "run_id_missing": sum(1 for r in rows
                                      if not _canonical_ok(r.get("catalog_run_id"))),
            },
        },
        "catalog": {"rows": catalogue_rows, "configs": sorted(configs)},
    }


def freeze_snapshot(service, study_id, *, root, spec=None, idempotency_key=None):
    """Build/attach the read-only ``study-snapshot-v1`` identity artifact."""
    study, effective = _study_spec(service, study_id, spec)
    revision = study["revision"]
    existing = _existing(service, study_id, revision, "snapshot")
    if existing is not None:
        return {"status": "ok", "snapshot": _unwrap(existing), "revision": revision,
                "artifact": existing, "idempotent": True}

    task = _read_task(effective.get("task"), root=root,
                      config=(effective.get("task") or {}).get("config")
                      if isinstance(effective.get("task"), dict) else None)
    sources = _read_sources(effective.get("source"), root=root)
    scores_payload = _load_json(sources["scores_json"], "scores_json")
    counts = _cohort_counts(scores_payload, sources["catalog_csv"])
    brief_block = scores_payload.get("brief") if isinstance(scores_payload, dict) else None
    resolved_target = (brief_block or {}).get("target") if isinstance(brief_block, dict) else None
    parity = scores_payload.get("parity") if isinstance(scores_payload, dict) else None
    cohort_ref = None
    if DEFAULT_COHORTS.is_file():
        cohort_payload = _load_json(DEFAULT_COHORTS, "cohorts artifact")
        cohort_ref = {
            "path": str(DEFAULT_COHORTS),
            "sha256": _sha256_file(DEFAULT_COHORTS),
            "status": cohort_payload.get("status"),
            "eligibility": cohort_payload.get("eligibility"),
            "independent_experiments": cohort_payload.get("independent_experiments"),
            "totals_descriptive_only": {
                k: cohort_payload.get("totals_descriptive_only", {}).get(k)
                for k in ("n_records", "n_ok", "n_failed", "n_unique_geometries",
                          "n_unique_physical_solves", "n_complete_replayable")
            },
        }
    dataset_exists = sources["dataset_root"].is_dir()
    snapshot = {
        "tool": "study_snapshot",
        "schema": SNAPSHOT_SCHEMA,
        "schema_version": 1,
        "protocol": PROTOCOL,
        "generated_utc": _utc_now(),
        "study_id": study_id,
        "revision": revision,
        "spec_hash": study["spec_hash"],
        "task": {
            "config": str(task["config"]),
            "config_name": task["config_name"],
            "config_sha256": task["config_sha256"],
            "brief": str(task["brief"]),
            "brief_name": task["brief_name"],
            "brief_sha256": task["brief_sha256"],
            "objective_version": task["objective_version"],
            "resolved_target": resolved_target,
        },
        "source": {
            "dataset_root": str(sources["dataset_root"]),
            "dataset_root_exists": dataset_exists,
            "scores_json": str(sources["scores_json"]),
            "scores_json_sha256": _sha256_file(sources["scores_json"]),
            "catalog_csv": str(sources["catalog_csv"]),
            "catalog_csv_sha256": _sha256_file(sources["catalog_csv"]),
            "cohorts_artifact": cohort_ref,
        },
        "cohort": counts,
        "parity": parity,
        "exclusions": {
            "failed_scores": counts["scores"]["failed"],
            "unknown_run_identity": counts["scores"]["unknown_provenance"]["run_id_missing"],
        },
        "unknown_provenance": {
            "independent_experiments": (cohort_ref or {}).get("independent_experiments"),
            "run_identity": ("insufficient_evidence"
                             if counts["scores"]["unknown_provenance"]["run_id_missing"]
                             else "present"),
        },
        "completeness": {
            "scores_json": "complete",
            "catalog_csv": "complete",
            "dataset_root": "present" if dataset_exists else "missing",
            "parity_compared": (parity or {}).get("n_compared") if isinstance(parity, dict) else None,
        },
        "no_backend_calls": True,
        "limitations": [
            "Read-only identity snapshot; no writable DatasetStore was constructed and no "
            "acoustic artifact was written.",
            "Completeness means the referenced inputs were readable, not that every row is "
            "eligible for a GP; independent experiment groups remain separately evidenced.",
        ],
    }
    content = _json_bytes(snapshot)
    key = idempotency_key or f"snapshot:{revision}:{_sha256_bytes(content)}"
    meta = service.attach_artifact(study_id, revision, "snapshot", content, {}, key)
    return {"status": "ok", "snapshot": _unwrap(meta), "revision": revision,
            "artifact": meta, "idempotent": False}


# --------------------------------------------------------------------------- training


def _require(service, study_id, kind):
    meta = service.get_artifact_metadata(study_id, kind)
    if meta.get("status") == "missing":
        raise Unavailable(f"current {kind} artifact is missing; build it first")
    if meta.get("status") != "available":
        raise Unavailable(f"current {kind} artifact is {meta.get('status')}")
    return meta


def _load_or_build_training(*, config_path, sources, root):
    """Prefer the committed native TrainingSet; otherwise build from the real inputs."""
    from hornlab_search.bo.data import build_native_training_set

    if sources is None:
        if Path(config_path).resolve() != DEFAULT_CONFIG.resolve():
            raise Unavailable("this task requires explicit compatible score/catalog/dataset sources")
        if (DEFAULT_TRAINING_JSON.is_file()
                and DEFAULT_TRAINING_JSON.with_suffix(".npz").is_file()):
            from tools.analysis.bo_sensitivity import load_native_training_set
            loaded = load_native_training_set(DEFAULT_TRAINING_JSON)
            if loaded.get("status") == "ok":
                return loaded["training"], loaded, "committed_artifact"
            raise Unavailable(
                f"committed training artifact is invalid: {loaded.get('reason')}")
        sources = _read_sources({}, root=root)
    training = build_native_training_set(
        config_path, scores_json=sources["scores_json"],
        catalog_csv=sources["catalog_csv"], dataset_root=sources["dataset_root"],
        require_single_fidelity=Path(config_path).resolve() != DEFAULT_CONFIG.resolve())
    payload = _load_json(sources['scores_json'], 'score source')
    selection = payload.get('selection') if isinstance(payload.get('selection'), dict) else {}
    measured_pins = selection.get('dependency_pins')
    if isinstance(measured_pins, dict):
        from dataclasses import replace
        training = replace(training, meta={**training.meta,
                                           'measured_dependency_pins': dict(measured_pins)})
    return training, None, "native_build"


def build_training(service, study_id, *, root, spec=None, idempotency_key=None):
    """Build/attach ``training.npz``, ``training_ids.json`` and ``training_manifest.json``."""
    study, effective = _study_spec(service, study_id, spec)
    revision = study["revision"]
    existing = {kind: _existing(service, study_id, revision, kind)
                for kind in ("training", "training_ids", "training_manifest")}
    if all(existing.values()):
        return {"status": "ok", "revision": revision, "idempotent": True,
                "training": _unwrap(existing["training"]),
                "training_ids": _unwrap(existing["training_ids"]),
                "training_manifest": _unwrap(existing["training_manifest"]),
                "artifact": existing["training_manifest"]}

    snapshot = _require(service, study_id, "snapshot")
    task = _read_task(effective.get("task"), root=root,
                      config=(effective.get("task") or {}).get("config")
                      if isinstance(effective.get("task"), dict) else None)
    source_spec = effective.get("source") if isinstance(effective.get("source"), dict) else None
    sources = _read_sources(source_spec, root=root) if source_spec else None
    training, loaded, origin = _load_or_build_training(config_path=task["config"],
                                                       sources=sources, root=root)
    if getattr(training, "status", None) != "ok" or training.X is None:
        raise Unavailable(
            f"training set is {getattr(training, 'status', 'unavailable')!r}; "
            f"n_min={getattr(training, 'n_min', None)} n={getattr(training, 'n', 0)}")

    import numpy as np
    X = np.asarray(training.X, dtype=np.float64)
    J = np.asarray(training.J, dtype=np.float64).reshape(-1)
    Y = np.asarray(training.Y, dtype=np.float64).reshape(-1)
    Y_phys = None if training.Y_phys is None else np.asarray(training.Y_phys, dtype=np.float64)
    if not (np.all(np.isfinite(X)) and np.all(np.isfinite(J)) and np.all(np.isfinite(Y))):
        raise Unavailable("training arrays contain NaN/Infinity; refusing to publish")
    ids = tuple(str(i) for i in training.ids)
    dataset_bytes = _deterministic_npz({
        "X": X, "J": J, "Y": Y, "Y_phys": Y_phys,
        "ids": np.asarray(ids, dtype=np.str_),
    })
    dataset_sha = _sha256_bytes(dataset_bytes)
    ids_payload = {
        "tool": "study_training_ids",
        "schema": DATASET_SCHEMA,
        "protocol": PROTOCOL,
        "training_set_id": dataset_sha,
        "ids": list(ids),
        "selected_ids": list(training.selected_ids),
        "excluded_ids": list(training.excluded_ids),
        "elite_ids": list(training.elite_ids),
        "maximin_ids": list(training.maximin_ids),
    }
    metric_identity = _training_metric_identity(task, training, sources)
    manifest = {
        "tool": "study_training_manifest",
        "schema": TRAINING_MANIFEST_SCHEMA,
        "schema_version": 1,
        "protocol": PROTOCOL,
        "generated_utc": _utc_now(),
        "study_id": study_id,
        "revision": revision,
        "origin": origin,
        "training_set_id": dataset_sha,
        "status": training.status,
        "meta": dict(training.meta),
        "d": int(training.d),
        "n": int(training.n),
        "n_min": int(training.n_min),
        "n_max": int(training.n_max),
        "n_eligible": int(training.n_eligible),
        "n_unique": int(training.n_unique),
        "active_keys": list(training.active_keys),
        "projection_version": training.projection_version,
        "ids": list(ids),
        "selected_ids": list(training.selected_ids),
        "excluded_ids": list(training.excluded_ids),
        "elite_ids": list(training.elite_ids),
        "maximin_ids": list(training.maximin_ids),
        "subset_policy": {
            "method": "build_training_set",
            "n_min": int(training.n_min),
            "n_max": int(training.n_max),
            "rule": "64 lowest-J + 192 deterministic maximin when above the cap; "
                    "ties by observation/design ID",
        },
        "task": {
            "config": str(task["config"]),
            "config_sha256": task["config_sha256"],
            "brief": str(task["brief"]),
            "brief_sha256": task["brief_sha256"],
            "objective_version": task["objective_version"],
        },
        "sources": ({
            "scores_json": str(sources["scores_json"]),
            "scores_json_sha256": _sha256_file(sources["scores_json"]),
            "catalog_csv": str(sources["catalog_csv"]),
            "catalog_csv_sha256": _sha256_file(sources["catalog_csv"]),
            "dataset_root": str(sources["dataset_root"]),
        } if sources else ({
            "committed_artifact": str(DEFAULT_TRAINING_JSON),
            "committed_artifact_sha256": _sha256_file(DEFAULT_TRAINING_JSON),
        } if origin == "committed_artifact" else {})),
        "refusals": (
            [dict(r) for r in (getattr(training, "meta", {}) or {}).get("refused", ())]
            if origin == "native_build" else
            list((getattr(training, "meta", {}) or {}).get("refused", ()))),
        "refusal_reasons": dict((getattr(training, "meta", {}) or {}).get("refusal_reasons", {})),
        # v10/v11 only: the version-specific metric identity/hash is part of the training
        # identity. v4/v7 manifests stay byte-identical (no key, no change).
        **({"metric_identity": metric_identity} if metric_identity is not None else {}),
        "no_backend_calls": True,
        "predictions_appended_to_measured_rows": False,
        "limitations": [
            "Training rows are measured/canonicalised observations only; no prediction is "
            "appended and no J=1000 failure row is trained.",
            "The frozen min/cap/subset policy is applied; excluded IDs are published.",
        ],
    }
    if loaded is not None:
        manifest["limitations"].extend(list(loaded.get("limitations") or ()))
    deps = {"snapshot": snapshot["sha256"]}
    dataset_meta = _attach_once(service, study_id, revision, "training", dataset_bytes,
                                deps, f"training:{revision}:{dataset_sha}")
    ids_meta = _attach_once(service, study_id, revision, "training_ids",
                            _json_bytes(ids_payload), deps, f"training_ids:{revision}:{dataset_sha}")
    manifest["dependencies"] = {"snapshot": snapshot["sha256"],
                                "training": dataset_meta["sha256"],
                                "training_ids": ids_meta["sha256"]}
    manifest_meta = _attach_once(service, study_id, revision, "training_manifest",
                                 _json_bytes(manifest), deps,
                                 f"training_manifest:{revision}:{dataset_sha}")
    return {"status": "ok", "revision": revision, "idempotent": False,
            "training": _unwrap(dataset_meta), "training_ids": _unwrap(ids_meta),
            "training_manifest": _unwrap(manifest_meta), "artifact": manifest_meta,
            "training_set_id": dataset_sha, "d": int(training.d), "n": int(training.n)}


# --------------------------------------------------------------------------- analysis


def build_analysis(service, study_id, *, root, spec=None, idempotency_key=None):
    """Emit a bounded analysis summary; never duplicating scorer mathematics."""
    study, _ = _study_spec(service, study_id, spec)
    revision = study["revision"]
    existing = _existing(service, study_id, revision, "analysis")
    if existing is not None:
        return {"status": "ok", "revision": revision, "artifact": existing,
                "analysis": _unwrap(existing), "idempotent": True}

    snapshot_meta = _require(service, study_id, "snapshot")
    training_meta = _require(service, study_id, "training")
    ids_meta = _require(service, study_id, "training_ids")
    manifest_meta = _require(service, study_id, "training_manifest")
    snapshot = _load_json(service.store.artifacts / snapshot_meta["sha256"], "snapshot")
    manifest = _load_json(service.store.artifacts / manifest_meta["sha256"], "training manifest")

    selected = list(manifest.get("selected_ids") or ())
    excluded = list(manifest.get("excluded_ids") or ())
    independent = ((snapshot.get("unknown_provenance") or {}).get("independent_experiments")
                   if isinstance(snapshot, dict) else None)
    insufficient = (not isinstance(independent, dict)
                    or independent.get("status") in (None, "insufficient_evidence")
                    or independent.get("known", 0) == 0)
    refusals = manifest.get("refusal_reasons") or {}
    analysis = {
        "tool": "study_analysis",
        "schema": ANALYSIS_SCHEMA,
        "schema_version": 1,
        "protocol": PROTOCOL,
        "generated_utc": _utc_now(),
        "study_id": study_id,
        "revision": revision,
        "snapshot": _unwrap(snapshot_meta),
        "training": {
            "artifact": _unwrap(training_meta),
            "ids": _unwrap(ids_meta),
            "manifest": _unwrap(manifest_meta),
            "training_set_id": manifest.get("training_set_id"),
            "d": manifest.get("d"),
            "n": manifest.get("n"),
            "n_min": manifest.get("n_min"),
            "n_max": manifest.get("n_max"),
            "active_keys": list(manifest.get("active_keys") or ()),
            "projection_version": manifest.get("projection_version"),
        },
        "subset": {
            "retained_ids": selected,
            "excluded_ids": excluded,
            "elite_ids": list(manifest.get("elite_ids") or ()),
            "maximin_ids": list(manifest.get("maximin_ids") or ()),
            "retained": len(selected),
            "excluded": len(excluded),
            "rule": (manifest.get("subset_policy") or {}).get("rule"),
        },
        "refusals_by_reason": dict(refusals),
        "metric_score_identity": {
            "brief_name": (snapshot.get("task") or {}).get("brief_name"),
            "brief_sha256": (snapshot.get("task") or {}).get("brief_sha256"),
            "objective_version": (snapshot.get("task") or {}).get("objective_version"),
            "parity": snapshot.get("parity"),
        },
        "heldout_support": {
            "status": ("insufficient_evidence" if insufficient else "descriptive"),
            "independent_experiments": independent,
            "note": ("independent run/resume groups are not established; descriptive fields "
                     "only and recommendations are suppressed" if insufficient
                     else "group identity is present; validation remains a caller decision"),
        },
        "recommendation_status": "suppressed" if insufficient else "descriptive",
        "metric_math_recomputed": False,
        "no_backend_calls": True,
        "limitations": [
            "Reuses bo.data/bo.cohort/bo.metrics identity metadata; no scorer math is copied here.",
            "A usable evidence report can coexist with a suppressed recommendation.",
        ],
    }
    deps = {"snapshot": snapshot_meta["sha256"], "training": training_meta["sha256"],
            "training_ids": ids_meta["sha256"], "training_manifest": manifest_meta["sha256"]}
    content = _json_bytes(analysis)
    meta = _attach_once(service, study_id, revision, "analysis", content, deps,
                        f"analysis:{revision}:{_sha256_bytes(content)}")
    return {"status": "ok", "revision": revision, "artifact": meta,
            "analysis": _unwrap(meta), "idempotent": False}


# --------------------------------------------------------------------------- proposal


def _task_encoding(space):
    from hornlab_search.bo.encoding import ActiveProjection
    no_ops = ({"morph_exponent": 4.0}
              if "morph_exponent" in space.keys()
              and int(space.seed.params.get("morph_target", 0)) == 1 else {})
    return ActiveProjection.from_space(space, no_ops=no_ops)


def _load_pool(pool_arg, source_spec, config_path, *, root, seed=0,
               known_geometry_hashes=None, trusted_family=False):
    source = source_spec if isinstance(source_spec, dict) else {}
    if trusted_family and (pool_arg is not None or source.get("pool_json") is not None):
        raise Unavailable("rolled-family external pools require authenticated surface replay")
    if pool_arg is not None:
        return pool_arg
    raw = source.get("pool_json")
    if raw is None and Path(config_path).resolve() != DEFAULT_CONFIG.resolve():
        from hornlab_search.bo.data import build_candidate_pool
        from hornlab_search.config import load_config
        from hornlab_search.design.space import DesignSpace
        cfg = load_config(config_path)
        from hornlab_search.bo import surface_contract
        from hornlab_search.design.generators import rolled_family
        gen = cfg.generator or {}
        if "rows" in gen and not (surface_contract.supports(gen) or rolled_family.is_family_spec(gen)):
            raise Unavailable("generated rows family has no BO surface capability")
        if surface_contract.supports(gen) and (cfg.mounting is not None or gen.get("span", "quarter") != "quarter"):
            raise Unavailable("registered closed-surface BO capability requires unmounted quarter geometry")
        space = DesignSpace.from_config(cfg)
        if trusted_family:
            return build_candidate_pool(space, _task_encoding(space), cfg, seed=int(seed),
                                        known_geometry_hashes=known_geometry_hashes)
        return build_candidate_pool(space, _task_encoding(space), cfg, seed=int(seed))
    path = _resolve_input(root, raw,
                          DEFAULT_POOL_JSON if (Path(config_path).resolve() == DEFAULT_CONFIG.resolve()
                                                and DEFAULT_POOL_JSON.is_file()) else None,
                          "pool_json")
    from tools.analysis.bo_sensitivity import load_candidate_pool
    return load_candidate_pool(path)


def _pool_manifest(pool, *, policy, config_path, encoding):
    from hornlab_search.config import envelope_policy, load_config
    policy_fields = {}
    if policy in ("scalar", "turbo"):
        policy_fields["candidate_policy"] = envelope_policy(load_config(config_path).brief).as_dict()
    summary = pool.summary() if hasattr(pool, "summary") else {}
    sample = []
    for candidate in tuple(getattr(pool, "candidates", ()) or ())[:5]:
        try:
            sample.append(candidate.as_dict(include_vectors=False))
        except Exception:  # noqa: BLE001 - bounded, best-effort provenance only
            sample.append({"candidate_id": getattr(candidate, "candidate_id", None)})
    return {
        "tool": "study_pool_manifest",
        "schema": POOL_MANIFEST_SCHEMA,
        "schema_version": 1,
        "protocol": PROTOCOL,
        "generated_utc": _utc_now(),
        "policy": policy,
        "config": str(config_path),
        **policy_fields,
        "encoding": (None if encoding is None else {
            "version": getattr(encoding, "version", None),
            "d": int(getattr(encoding, "d", 0)),
            "active_keys": list(getattr(encoding, "active_keys", ())),
        }),
        "summary": summary,
        "n_candidates": len(getattr(pool, "candidates", ()) or ()),
        "candidate_sample": sample,
        "candidates": [c.as_dict(include_vectors=True) for c in pool.candidates],
        "status_note": POOL_STATUS_NOTE,
        "no_backend_calls": True,
    }


def _proposal_limitations(policy, objective_version=4):
    return [
        "Advisory offline proposal; no BEM/GPU solve was run.",
        POOL_STATUS_NOTE,
        "Predicted J and its credible interval are model outputs, not measured results, and "
        "are never appended as measured rows.",
        "The acquisition value is a technical ranking diagnostic, not predicted J or a "
        "probability of success.",
        f"J uses objective v{objective_version}; no cross-version ranking.",
        "The every-fourth exploration cadence is stateful and does not reset on resume.",
        f"proposal policy: {policy}; verification mode follows the frozen selection rule.",
    ] + ([
        "turbo_pool_v1: candidates are restricted to a trust-region box around the best measured "
        "design; there is no every-fourth exploration cadence (the box manages exploration); "
        "the trust-region state is persisted and never silently restarted.",
    ] if policy == "turbo" else []) + ([
        "pareto_pool_v1: coverage/ripple trade-off frontier against a hypervolume reference "
        "frozen once from the training snapshot; not the acoustic optimum.",
    ] if policy == "pareto" else [])


def _read_dataset_record(dataset_root: Path, shard: int, row: int):
    """Read one stored record (meta line + arrays) read-only; ``(None, None)`` when absent."""
    import numpy as np
    meta = None
    jsonl = dataset_root / f"shard-{int(shard):04d}.jsonl"
    try:
        with open(jsonl, encoding="utf-8") as fh:
            for index, line in enumerate(fh):
                if index == int(row):
                    meta = json.loads(line)
                    break
    except (OSError, ValueError):
        return None, None
    npz = dataset_root / f"shard-{int(shard):04d}" / f"rec-{int(row):04d}.npz"
    arrays = None
    if npz.is_file():
        try:
            with np.load(npz, allow_pickle=False) as values:
                arrays = {key: values[key] for key in values.files}
        except Exception:  # noqa: BLE001 - corrupt arrays are an exclusion, not a fill
            arrays = None
    return meta, arrays


def _read_record_meta(dataset_root: Path, shard: int, row: int):
    """Read one stored record's meta line only (no arrays); ``None`` when absent/corrupt."""
    jsonl = dataset_root / f"shard-{int(shard):04d}.jsonl"
    try:
        with open(jsonl, encoding="utf-8") as fh:
            for index, line in enumerate(fh):
                if index == int(row):
                    return json.loads(line)
    except (OSError, ValueError):
        return None
    return None


def _training_metric_identity(task, training, sources):
    """Version-specific metric identity for a v10/v11 training manifest (else ``None``).

    v4/v7 return ``None`` so their manifest bytes are unchanged.  For v10/v11 the frozen
    metric policy is resolved from the task brief and the cohort's stored frequency grid; its
    deterministic hash is recorded.  A stored row whose objective version disagrees, or a frozen
    policy whose version disagrees, is a mixed-version training set and is refused.
    """
    import numpy as np

    version = int(task["objective_version"])
    if version not in (10, 11):
        return None
    meta = getattr(training, "meta", {}) or {}
    identities = meta.get("identities") or {}
    if not identities:
        raise Unavailable(f"objective v{version} training needs per-row dataset identities to "
                          f"freeze its metric identity")
    dataset_raw = (sources or {}).get("dataset_root")
    if not dataset_raw:
        raise Unavailable(f"objective v{version} training needs explicit dataset sources")
    dataset_root = Path(dataset_raw)
    grid = None
    seen_versions = set()
    for oid in getattr(training, "ids", ()) or tuple(identities):
        ident = identities.get(str(oid)) or {}
        if "shard" not in ident or "row" not in ident:
            continue
        record_meta = _read_record_meta(dataset_root, ident["shard"], ident["row"])
        if isinstance(record_meta, dict) and record_meta.get("objective_version") is not None:
            try:
                seen_versions.add(int(record_meta["objective_version"]))
            except (TypeError, ValueError):
                raise Unavailable("stored training row has a malformed objective version")
        if grid is None:
            _meta, arrays = _read_dataset_record(dataset_root, ident["shard"], ident["row"])
            if arrays is not None and arrays.get("freqs_hz") is not None:
                grid = np.asarray(arrays["freqs_hz"], dtype=float)
    if seen_versions and seen_versions != {version}:
        raise Unavailable(f"training rows mix objective versions {sorted(seen_versions)}; "
                          f"refusing a v{version} metric identity")
    if grid is None:
        raise Unavailable("no training record carries a stored frequency grid for the metric "
                          "identity")
    from hornlab_search.bo.metrics import freeze_metric_policy_for_version
    from hornlab_search.objective import replay
    brief = replay.brief_from_config(task["config"])
    if int(brief.objective_version) != version:
        raise Unavailable("training task and resolved brief disagree on objective version")
    try:
        policy = freeze_metric_policy_for_version(brief, grid)
    except ValueError as exc:
        raise Unavailable(f"metric policy cannot be frozen for this task: {exc}") from exc
    if int(policy.payload.get("objective_version")) != version:
        raise Unavailable("frozen metric policy objective version differs from the training task")
    identity = {
        "objective_version": version,
        "schema": policy.payload["schema"],
        "physical_metric_spec_hash": policy.physical_metric_spec_hash,
        "code_sha256": dict(policy.payload.get("code_sha256") or {}),
    }
    if version == 11:
        identity["cd"] = policy.payload.get("cd")
    return identity


def measure_record_metrics(policy, meta, arrays, target):
    """Physical coverage/ripple error of one stored record under a frozen metric policy.

    Reuses the replay module's stored-array readers and the explicit metric-policy dispatcher;
    no metric math lives here.  Returns a ``MetricObservation``.
    """
    from hornlab_search.bo.metrics import MetricObservation, measure_metrics_for_policy
    from hornlab_search.objective import replay
    if meta is None or arrays is None:
        return MetricObservation("capability_missing", "stored record or arrays missing",
                                 policy.physical_metric_spec_hash)
    metrics, _reasons = replay._metricset_from_arrays(meta, arrays, target)
    response, missing = replay._response_from_arrays(meta, arrays)
    if metrics is None or response is None:
        return MetricObservation("capability_missing", missing or "stored metrics missing",
                                 policy.physical_metric_spec_hash)
    return measure_metrics_for_policy(policy, metrics, response)


def build_pareto_metrics(service, study_id, *, root, idempotency_key=None):
    """Attach ``pareto_metrics``: frozen metric policy, per-row physical errors, frozen reference.

    Every training row is re-read from its stored dataset record (shard/row from the training
    manifest identities) and measured with ONE frozen metric policy (``freeze_metric_policy``
    on the resolved task brief and the cohort's frequency grid).  Rows whose observation is
    not ``complete`` are excluded and listed with the reason -- never filled.  The hypervolume
    reference is frozen here, once, from the complete training rows (spec 3.5).
    """
    study, _ = _study_spec(service, study_id, None)
    revision = study["revision"]
    existing = _existing(service, study_id, revision, PARETO_METRICS_KIND)
    if existing is not None:
        return {"status": "ok", "revision": revision, "artifact": existing, "idempotent": True}
    snapshot_meta = _require(service, study_id, "snapshot")
    training_meta = _require(service, study_id, "training")
    manifest_meta = _require(service, study_id, "training_manifest")
    snapshot = _load_json(service.store.artifacts / snapshot_meta["sha256"], "snapshot")
    manifest = _load_json(service.store.artifacts / manifest_meta["sha256"], "training manifest")
    identities = (manifest.get("meta") or {}).get("identities") or {}
    dataset_raw = (manifest.get("sources") or {}).get("dataset_root")
    if not dataset_raw or not identities:
        raise Unavailable("pareto metrics need a native-build training manifest with per-row "
                          "dataset identities (shard/row) and a dataset_root")
    dataset_root = _resolve_input(root, dataset_raw, None, "dataset_root")
    from hornlab_search.bo.metrics import freeze_metric_policy_for_version
    from hornlab_search.bo.pareto import frozen_reference
    from hornlab_search.objective import replay
    brief = replay.brief_from_config(snapshot["task"]["config"])
    version = int(snapshot["task"]["objective_version"])
    if int(brief.objective_version) != version:
        raise Unavailable("snapshot task and resolved brief disagree on objective version")
    ids = list(manifest["ids"])
    records = {}
    for oid in ids:
        ident = identities.get(oid) or {}
        if "shard" not in ident or "row" not in ident:
            records[oid] = (None, None)
            continue
        records[oid] = _read_dataset_record(dataset_root, ident["shard"], ident["row"])
    grid = next((a["freqs_hz"] for _m, a in records.values()
                 if a is not None and a.get("freqs_hz") is not None), None)
    if grid is None:
        raise Unavailable("no training record carries a stored frequency grid")
    try:
        policy = freeze_metric_policy_for_version(brief, grid)
    except ValueError as exc:
        raise Unavailable(f"metric policy cannot be frozen for this task: {exc}") from exc
    recorded_identity = manifest.get("metric_identity")
    if recorded_identity is not None:
        if (int(recorded_identity.get("objective_version", -1)) != version
                or recorded_identity.get("physical_metric_spec_hash")
                != policy.physical_metric_spec_hash):
            raise Unavailable("training metric identity differs from this task's frozen policy")
    observations, excluded = {}, {}
    for oid in ids:
        meta, arrays = records[oid]
        obs = measure_record_metrics(policy, meta, arrays, brief.target)
        row = {"status": obs.status, "reason": obs.reason,
               "physical_metric_spec_hash": obs.physical_metric_spec_hash,
               "coverage_deg": obs.coverage_deg, "ripple_db": obs.ripple_db}
        if obs.status == "complete":
            observations[oid] = row
        else:
            excluded[oid] = row
    if not observations:
        raise Unavailable("no training row has a complete physical metric observation")
    import numpy as np
    errors = np.asarray([[observations[o]["coverage_deg"], observations[o]["ripple_db"]]
                         for o in ids if o in observations], dtype=float)
    reference = frozen_reference(errors)
    payload = {
        "tool": "study_pareto_metrics", "schema": PARETO_METRICS_SCHEMA, "schema_version": 1,
        "protocol": PROTOCOL, "generated_utc": _utc_now(), "study_id": study_id,
        "revision": revision, "status": "ok",
        "training_set_id": manifest.get("training_set_id"),
        "metric_policy": {"physical_metric_spec_hash": policy.physical_metric_spec_hash,
                          "payload_json": policy.payload_json,
                          "objective_version": brief.objective_version},
        "reference": reference,
        "reference_policy": "frozen once from the complete training rows; never recomputed",
        "observations": observations, "excluded": excluded,
        "n_complete": len(observations), "n_excluded": len(excluded),
        "dataset_root": str(dataset_root), "no_backend_calls": True,
        "limitations": [
            "Physical errors from the frozen version-specific raw helper (coverage deg, "
            "response-detrended ripple dB); rows without complete support are excluded, "
            "never filled.",
        ],
    }
    deps = {"snapshot": snapshot_meta["sha256"], "training": training_meta["sha256"],
            "training_manifest": manifest_meta["sha256"]}
    content = _json_bytes(payload)
    meta = _attach_once(service, study_id, revision, PARETO_METRICS_KIND, content, deps,
                        idempotency_key or f"pareto_metrics:{revision}:{_sha256_bytes(content)}")
    return {"status": "ok", "revision": revision, "artifact": meta, "idempotent": False,
            "n_complete": len(observations), "n_excluded": len(excluded),
            "reference": reference}


def pareto_training_from_artifacts(training_set, pareto_metrics):
    """Join the training arrays with the complete metric rows into a ``ParetoTraining``."""
    import numpy as np
    from hornlab_search.bo.pareto import ParetoTraining
    obs = pareto_metrics.get("observations") or {}
    identities = (getattr(training_set, "meta", {}) or {}).get("identities") or {}
    J = np.asarray(training_set.J, dtype=float).reshape(-1)
    rows = [i for i, oid in enumerate(training_set.ids) if str(oid) in obs]
    ids = tuple(str(training_set.ids[i]) for i in rows)
    geo = tuple(str((identities.get(oid) or {}).get("geometry_hash")
                    or (identities.get(oid) or {}).get("design_hash") or oid) for oid in ids)
    return ParetoTraining(
        X=np.asarray(training_set.X, dtype=float)[rows], J=J[rows],
        errors=np.asarray([[obs[o]["coverage_deg"], obs[o]["ripple_db"]] for o in ids], float),
        ids=ids, geometry_ids=geo, reference=dict(pareto_metrics["reference"]),
        metric_spec_hash=pareto_metrics["metric_policy"]["physical_metric_spec_hash"])


def build_proposal(service, study_id, *, root, policy=None, seed=None, idempotency_key=None,
                   spec=None, pool=None, cohort=None, metric_observations=None,
                   cma_seed_candidates=None):
    """Build/attach model/pool/proposal artifacts through the landed policy dispatcher."""
    from hornlab_search.bo import policy as policy_mod

    study, effective = _study_spec(service, study_id, spec)
    revision = study["revision"]
    existing = {kind: _existing(service, study_id, revision, kind)
                for kind in ("model", "pool", "proposal")}
    if all(existing.values()):
        return {"status": "ok", "revision": revision, "idempotent": True,
                "model": _unwrap(existing["model"]), "pool": _unwrap(existing["pool"]),
                "proposal": _unwrap(existing["proposal"]), "artifact": existing["proposal"]}

    snapshot_meta = _require(service, study_id, "snapshot")
    training_meta = _require(service, study_id, "training")
    analysis_meta = _require(service, study_id, "analysis")
    manifest_meta = _require(service, study_id, "training_manifest")

    spec_policy = effective.get("policy") if isinstance(effective.get("policy"), dict) else {}
    chosen = (policy or spec_policy.get("proposal_policy")
              or (spec_policy.get("mode") if spec_policy.get("mode")
                  in policy_mod.PROPOSAL_POLICIES else None)
              or "scalar")
    if chosen not in policy_mod.PROPOSAL_POLICIES:
        raise StudyError(f"unsupported proposal policy {chosen!r}")
    if seed is None:
        seed = spec_policy.get("seed", spec_policy.get("acq_seed", 0))
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise StudyError("proposal seed must be an integer")

    task = _read_task(effective.get("task"), root=root,
                      config=(effective.get("task") or {}).get("config")
                      if isinstance(effective.get("task"), dict) else None)
    from hornlab_search.bo.encoding import ActiveProjection
    from hornlab_search.bo.data import TrainingSet
    from hornlab_search.config import envelope_policy, load_config
    from hornlab_search.design.space import DesignSpace

    cfg = load_config(task["config"])
    space = DesignSpace.from_config(cfg)
    encoding = _task_encoding(space)
    manifest = _load_json(service.store.artifacts / manifest_meta["sha256"], "training manifest")
    import numpy as np
    with np.load(service.store.artifacts / training_meta["sha256"], allow_pickle=False) as arrays:
        training_set = TrainingSet(
            status=manifest["status"], d=int(manifest["d"]), n=int(manifest["n"]),
            X=np.asarray(arrays["X"], dtype=np.float64),
            J=np.asarray(arrays["J"], dtype=np.float64).reshape(-1, 1),
            Y=np.asarray(arrays["Y"], dtype=np.float64).reshape(-1, 1),
            Y_phys=(np.asarray(arrays["Y_phys"], dtype=np.float64).reshape(-1, 1)
                    if "Y_phys" in arrays.files else None),
            G=None, ids=tuple(manifest["ids"]),
            selected_ids=tuple(manifest["selected_ids"]),
            excluded_ids=tuple(manifest["excluded_ids"]),
            elite_ids=tuple(manifest["elite_ids"]),
            maximin_ids=tuple(manifest["maximin_ids"]),
            n_eligible=int(manifest["n_eligible"]), n_unique=int(manifest["n_unique"]),
            n_min=int(manifest["n_min"]), n_max=int(manifest["n_max"]),
            active_keys=tuple(manifest["active_keys"]),
            projection_version=manifest.get("projection_version"), preparation=None,
            meta=dict(manifest.get("meta") or {}))
    if (training_set.d != encoding.d
            or training_set.active_keys != tuple(encoding.active_keys)):
        raise Unavailable("training encoding does not match the selected task")

    candidate_pool = None
    pool_error = None
    try:
        from hornlab_search.design.generators import rolled_family
        from hornlab_search.bo import surface_contract
        is_family = (rolled_family.is_family_spec(getattr(space, "gen", None))
                     or surface_contract.supports(getattr(space, "gen", None)))
        region = envelope_policy(cfg.brief)
        source = effective.get("source") or {}
        external_pool = pool is not None or source.get("pool_json") is not None
        if chosen in ("scalar", "turbo") and region.mode in ("exploration", "discovery") and external_pool:
            raise Unavailable("open or near-envelope studies must build their pool from the resolved task")
        known_geometry_hashes = None
        if is_family:
            identities = (training_set.meta or {}).get("identities") or {}
            if (not isinstance(identities, dict)
                    or any(not isinstance(item, dict) or not item.get("geometry_hash")
                           for item in identities.values())
                    or any(not (identities.get(str(oid)) or {}).get("geometry_hash")
                    for oid in training_set.ids)
                    ):
                raise Unavailable("rolled-family training lacks verified surface identities")
            known_geometry_hashes = [str(item["geometry_hash"]) for item in identities.values()]
        candidate_pool = _load_pool(pool, effective.get("source"), task["config"], root=root,
                                    seed=seed, known_geometry_hashes=known_geometry_hashes,
                                    trusted_family=is_family)
    except (Unavailable, StudyError, OSError, ValueError) as exc:
        pool_error = str(exc)

    pareto_training = None
    pareto_meta = None
    pareto_error = None
    if chosen == "pareto" and cohort is None and metric_observations is None:
        # Production path: bindings come from the study's own frozen pareto_metrics artifact.
        try:
            build_pareto_metrics(service, study_id, root=root)
            pareto_meta = _require(service, study_id, PARETO_METRICS_KIND)
            pareto_payload = _load_json(service.store.artifacts / pareto_meta["sha256"],
                                        "pareto metrics")
            pareto_training = pareto_training_from_artifacts(training_set, pareto_payload)
        except Unavailable as exc:
            pareto_training, pareto_meta, pareto_error = None, None, str(exc)
    extra = {"pareto_training": pareto_training} if pareto_training is not None else {}
    capability = policy_mod.capability_status(
        chosen, training_set=training_set, cohort=cohort,
        metric_observations=metric_observations, pool=candidate_pool,
        seeds=cma_seed_candidates, **extra)
    if pareto_error is not None:
        # Keep the existing refusal reason; name the missing production binding.
        capability = dict(capability, detail=(f"{capability.get('detail')}; frozen "
                                              f"pareto_metrics bindings unavailable: {pareto_error}"))
    pool_payload = (_pool_manifest(candidate_pool, policy=chosen, config_path=task["config"],
                                   encoding=encoding) if candidate_pool is not None else {
        "tool": "study_pool_manifest", "schema": POOL_MANIFEST_SCHEMA,
        "schema_version": 1, "protocol": PROTOCOL, "generated_utc": _utc_now(),
        "policy": chosen, "status": "unavailable", "reason": pool_error,
        "status_note": POOL_STATUS_NOTE, "no_backend_calls": True,
    })
    pool_meta = _attach_once(service, study_id, revision, "pool", _json_bytes(pool_payload),
                             {"snapshot": snapshot_meta["sha256"]},
                             f"pool:{revision}:{chosen}")

    outcome = None
    if capability.get("status") == "ok":
        outcome = policy_mod.fit_and_propose(
            chosen, training_set=training_set, cohort=cohort,
            metric_observations=metric_observations, pool=candidate_pool,
            seed=int(seed), encoding=encoding, config=cfg,
            cma_seed_candidates=cma_seed_candidates, **extra)
        status = outcome.status
        reason = outcome.reason
        detail = outcome.detail
    else:
        status = capability.get("status")
        reason = capability.get("reason")
        detail = capability.get("detail")
        # A preflight data/engine gap is a capability refusal, never a fabricated
        # proposal; the exact reason is preserved in the artifact.
        status = ("pool_exhausted" if status == "pool_exhausted" else "capability_missing")

    model_manifest = {
        "tool": "study_model_manifest",
        "schema": MODEL_MANIFEST_SCHEMA,
        "schema_version": 1,
        "protocol": PROTOCOL,
        "generated_utc": _utc_now(),
        "study_id": study_id,
        "revision": revision,
        "policy": chosen,
        "verification_mode": policy_mod.verification_mode(chosen),
        "seed": int(seed),
        "status": status,
        "reason": reason,
        "detail": detail,
        "training_set_id": manifest.get("training_set_id"),
        "training_set": _unwrap(training_meta),
        "library_versions": (outcome.library_versions if outcome is not None
                             else capability.get("library_versions")),
        "protocol": PROTOCOL,
        "selection_reason": getattr(outcome, "selection_reason", None),
        "counts": (outcome.counts if outcome is not None else {}),
        "hyperparameters": (getattr(outcome, "model_hyperparameters", None)
                            if outcome is not None else None),
        "model_state_persisted": bool(outcome is not None
                                      and getattr(outcome, "model_hyperparameters", None)),
        "no_backend_calls": True,
        "limitations": [
            "Hyperparameters are published as JSON for diagnostics; no pickled model object is "
            "serialised. Future adaptive refits use the manifest hashes.",
        ],
    }
    deps_model = {"snapshot": snapshot_meta["sha256"], "training": training_meta["sha256"],
                  "training_manifest": manifest_meta["sha256"]}
    model_meta = _attach_once(service, study_id, revision, "model", _json_bytes(model_manifest),
                              deps_model, f"model:{revision}:{chosen}")

    proposal = {
        "tool": "study_proposal",
        "schema": PROPOSAL_SCHEMA,
        "schema_version": 1,
        "protocol": PROTOCOL,
        "generated_utc": _utc_now(),
        "study_id": study_id,
        "revision": revision,
        "status": status,
        "reason": reason,
        "detail": detail,
        "proposal_policy": chosen,
        **({"candidate_policy": envelope_policy(cfg.brief).as_dict()}
           if chosen in ("scalar", "turbo") else {}),
        "verification_mode": policy_mod.verification_mode(chosen),
        "proposal": (outcome.proposal if outcome is not None else None),
        "candidate": (outcome.proposal if outcome is not None else None),
        "predicted": (outcome.predicted if outcome is not None else None),
        "acquisition": (outcome.acquisition if outcome is not None else None),
        "selection_reason": getattr(outcome, "selection_reason", None),
        "fallback": bool(getattr(outcome, "fallback", False)),
        "counts": (outcome.counts if outcome is not None else {}),
        "library_versions": (outcome.library_versions if outcome is not None
                             else capability.get("library_versions")),
        "predictions_appended_to_measured_rows": False,
        "status_note": POOL_STATUS_NOTE,
        "limitations": _proposal_limitations(chosen, task["objective_version"]),
    }
    if proposal["proposal"] is not None:
        proposal["proposal"].setdefault("status_note", POOL_STATUS_NOTE)
    if chosen == "turbo":
        proposal["trust_region"] = getattr(outcome, "trust_region", None)
    if chosen == "pareto" and pareto_meta is not None:
        proposal["pareto"] = {"pareto_metrics": pareto_meta["sha256"],
                              "reference": dict(pareto_training.reference),
                              "metric_spec_hash": pareto_training.metric_spec_hash,
                              "n_training": len(pareto_training.ids)}
    deps_proposal = {"snapshot": snapshot_meta["sha256"], "training": training_meta["sha256"],
                     "analysis": analysis_meta["sha256"], "model": model_meta["sha256"],
                     "pool": pool_meta["sha256"], "training_manifest": manifest_meta["sha256"]}
    if chosen == "pareto" and pareto_meta is not None:
        deps_proposal[PARETO_METRICS_KIND] = pareto_meta["sha256"]
    proposal_meta = _attach_once(service, study_id, revision, "proposal", _json_bytes(proposal),
                                 deps_proposal,
                                 f"proposal:{revision}:{chosen}:{_sha256_bytes(_json_bytes(proposal))}")
    return {"status": status, "reason": reason, "revision": revision, "idempotent": False,
            "model": _unwrap(model_meta), "pool": _unwrap(pool_meta),
            "proposal": _unwrap(proposal_meta), "artifact": proposal_meta,
            "proposal_policy": chosen,
            "verification_mode": policy_mod.verification_mode(chosen),
            "predicted": proposal["predicted"]}


__all__ = [
    "SNAPSHOT_SCHEMA", "TRAINING_MANIFEST_SCHEMA", "ANALYSIS_SCHEMA",
    "MODEL_MANIFEST_SCHEMA", "POOL_MANIFEST_SCHEMA", "PROPOSAL_SCHEMA",
    "DEFAULT_CONFIG", "DEFAULT_BRIEF", "DEFAULT_EVIDENCE_ROOT", "DEFAULT_SCORES",
    "DEFAULT_CATALOG", "DEFAULT_DATASET_ROOT", "DEFAULT_TRAINING_JSON", "DEFAULT_POOL_JSON",
    "freeze_snapshot", "build_training", "build_analysis", "build_proposal",
    "build_pareto_metrics", "measure_record_metrics", "pareto_training_from_artifacts",
    "PARETO_METRICS_KIND",
]
