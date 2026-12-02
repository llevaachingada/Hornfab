"""Multi-config cohort pooling identity (B1, 2026-11-30).

A CMA campaign is deliberately several configs (one per seed / start) of ONE optimisation task.
Before this module the cohort builder and ``build_native_training_set`` pooled by config NAME, so
a campaign of three 40-row seeds could never reach the 100-row floor (WP6 readiness, B1).

Pooling is allowed only between configs whose *task-defining* content is identical. The
fingerprint is the SHA-256 of the canonical config mapping with ONLY the per-run fields removed:

- ``name``, ``description``                    (labels)
- searched, nondegenerate scalar seed values only (the start point; fixed values remain)
- ``search.seed``, ``search.budget``, ``search.max_attempts``, ``search.sigma0``,
  ``search.tolfun``, ``search.popsize``        (optimiser run controls, not task identity)

Everything else -- generator spec (parent, family, implementation-bearing rows), bounds (which
define the BO encoding), brief, target, weights, objective, grid, mesh policy, solve spec -- must
be byte-identical after canonicalisation, otherwise the configs are separate tasks and are
REFUSED here, never silently pooled. The row-level policy identity checks in ``bo.data`` (backend,
brief hash, dependency hash, task identity, fidelity, grid, solve hash) still apply per row; this
fingerprint is an additional, config-level fail-closed guard, not a replacement.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import yaml

SCHEMA = "config-pool-v2"
REPO_ROOT = Path(__file__).resolve().parents[2]
RUN_ONLY_TOP = ("name", "description")
RUN_ONLY_SEARCH = ("seed", "budget", "max_attempts", "sigma0", "tolfun", "popsize")


class ConfigPoolError(ValueError):
    """Configs that do not share one task identity."""


def _canonical(raw: dict) -> dict:
    c = copy.deepcopy(raw)
    for k in RUN_ONLY_TOP:
        c.pop(k, None)
    seeds = c.get("seed_params")
    bounds = c.get("bounds") or {}
    if isinstance(seeds, dict):
        for key, bound in bounds.items():
            if (key in seeds and isinstance(bound, dict)
                    and bound.get("search", True) is True
                    and isinstance(seeds[key], (int, float))
                    and not isinstance(seeds[key], bool)
                    and float(bound["hi"]) > float(bound["lo"])):
                del seeds[key]
    search = c.get("search")
    if isinstance(search, dict):
        for k in RUN_ONLY_SEARCH:
            search.pop(k, None)
    return c


def fingerprint_raw(raw: dict) -> str:
    text = json.dumps(_canonical(raw), sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256((SCHEMA + "\0" + text).encode("utf-8")).hexdigest()[:20]


def _resolved(path):
    from dataclasses import asdict
    from hornlab_search.config import load_config, mesh_spec, solve_spec
    from hornlab_search.design.generators.family_registry import generated_space_families

    cfg = load_config(path)
    raw = copy.deepcopy(cfg.raw)
    raw["seed_params"] = copy.deepcopy(cfg.seed_params)
    raw["bounds"] = copy.deepcopy(cfg.bounds_raw)
    raw.pop("brief_file", None)
    raw["brief"] = {k: v for k, v in (cfg.brief or {}).items() if k != "path"}
    raw["resolved"] = {
        "generator": cfg.generator,
        "target": cfg.target_raw,
        "weights": cfg.weights,
        "objective_version": cfg.objective_version,
        "objective_params": cfg.objective_params,
        "grid": cfg.grid,
        "mounting": cfg.mounting,
        "mesh": asdict(cfg.mesh),
        "solve": asdict(cfg.solve),
        "screen_mesh_hash": mesh_spec("screen", cfg).hash(),
        "screen_solve_hash": solve_spec("screen", cfg).hash(),
    }
    if cfg.generator:
        for family in generated_space_families():
            if family.is_family_spec(cfg.generator):
                digest = getattr(family, "implementation_digest", None)
                if callable(digest):
                    raw["resolved"]["generator_digest"] = digest()
                break
    return cfg.name, fingerprint_raw(raw)


def fingerprint(path) -> str:
    """Hash resolved policy, not the relative YAML reference or all seed values."""
    return _resolved(Path(path))[1]


def check_poolable(paths, *, portable=True) -> dict:
    """Pin sources relative to the checkout when possible; external inputs remain local."""
    paths = [Path(p).resolve() for p in paths]
    if not paths:
        raise ConfigPoolError("no configs given")
    resolved = [_resolved(p) for p in paths]
    names, fps = map(list, zip(*resolved))
    if len(set(names)) != len(names):
        raise ConfigPoolError(f"duplicate config names in pool: {names}")
    if len(set(fps)) != 1:
        detail = ", ".join(f"{n}={f}" for n, f in zip(names, fps))
        raise ConfigPoolError(f"configs differ in task-defining content and cannot be pooled: {detail}")
    root = REPO_ROOT.resolve()
    relative = portable and all(p.is_relative_to(root) for p in paths)
    locators = [p.relative_to(root).as_posix() if relative else p.as_posix() for p in paths]
    sources = {name: {"path": locator, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
               for name, p, locator in zip(names, paths, locators)}
    return {"schema": SCHEMA, "fingerprint": fps[0], "names": sorted(names),
            "path_base": "repo" if relative else "absolute",
            "paths": locators, "sources": sources}


def validate_cohort_pool(cohort, config_path):
    """Recheck explicit multi-source proof; single-config artifacts stay unchanged."""
    names = cohort.get("native_configs")
    if names is None:
        return None
    if not isinstance(names, list) or len(names) < 2 or len(set(names)) != len(names):
        raise ConfigPoolError("invalid multi-config names")
    proof = cohort.get("config_pool") or {}
    if proof.get("schema") != SCHEMA or not isinstance(proof.get("sources"), dict):
        raise ConfigPoolError("multi-config proof missing or obsolete; rebuild cohort")
    sources = proof["sources"]
    if set(sources) != set(names) or cohort.get("native_config") not in names:
        raise ConfigPoolError("multi-config source/name mismatch")
    base = proof.get("path_base", "absolute")  # original v2 proofs remain local
    if base not in ("repo", "absolute"):
        raise ConfigPoolError("unknown multi-config source path base")
    root = REPO_ROOT.resolve()
    paths = []
    for name in names:
        item = sources[name]
        locator = Path(item["path"])
        if base == "repo":
            if locator.is_absolute() or locator.drive or ".." in locator.parts:
                raise ConfigPoolError(f"invalid repository source locator: {name}")
            path = (root / locator).resolve()
            if not path.is_relative_to(root):
                raise ConfigPoolError(f"source escapes repository: {name}")
        else:
            if not locator.is_absolute():
                raise ConfigPoolError(f"invalid absolute source locator: {name}")
            path = locator.resolve()
        if not path.is_file():
            raise ConfigPoolError(f"source config missing: {name}; rebuild cohort from available sources")
        if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
            raise ConfigPoolError(f"source config changed: {name}")
        paths.append(path)
    current = check_poolable(paths, portable=base == "repo")
    if (current["names"] != sorted(names) or current["sources"] != sources
            or current["fingerprint"] != proof.get("fingerprint")
            or fingerprint(config_path) != current["fingerprint"]):
        raise ConfigPoolError("multi-config resolved task proof mismatch")
    return set(names)


def record_catalog_mismatches(meta, entry):
    """Independently re-derive catalog row identity from the actual stored record."""
    from hornlab_search.dataset.catalog_identity import catalog_identity_from_record
    actual = catalog_identity_from_record(meta)
    expected = {k: entry.get(k) for k in actual}
    expected["score_hash"] = entry.get("score_identity")
    changed = [k for k in actual if actual[k] is None or not expected[k]
               or str(actual[k]) != str(expected[k])]
    for key in ("design_hash", "solve_hash", "objective_version"):
        if meta.get(key) is None or str(meta.get(key)) != str(entry.get(key)):
            changed.append(key)
    if meta.get("ok") is not True:
        changed.append("ok")
    return sorted(set(changed))
