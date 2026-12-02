"""Opt-in, bounded geometry-only BO preflight. No mesh, solve, or study creation."""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from time import perf_counter

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))


def _closed_surface_supported(block):
    # The opt-in contract may not be present in older registry checkouts.
    # A broken installed contract is an error, not an unsupported route.
    if importlib.util.find_spec("hornlab_search.bo.surface_contract") is None:
        return False
    from hornlab_search.bo import surface_contract
    return surface_contract.supports(block)


def provider_route(config):
    """Static capability only; never infer unsupported from a resolver exception."""
    from hornlab_search.design.generators import rolled_family

    gen = getattr(config, "generator", None) or {}
    seed = getattr(config, "seed_params", None) or {}
    if gen.get("name") in ("plughorn", "meh") or "cad" in seed:
        return "unsupported", "CAD has no canonical BO surface route"
    block = gen if gen.get("name") == "grid" else seed.get("grid")
    if block is None:
        return "probe_required", "native/formula or other generated route"
    if _closed_surface_supported(block):
        route = "closed_surface"
    elif rolled_family.is_family_spec(block):
        route = "legacy_rolled"
    else:
        return "unsupported", "point-grid kind has no registered BO surface provider"
    if getattr(config, "mounting", None) is not None:
        return "unsupported", "closed freestanding provider does not support mounting"
    if block.get("span", "quarter") != "quarter":
        return "unsupported", "closed freestanding provider requires quarter span"
    return route, "provider registered; resolution and lifecycle not yet verified"


def probe(config, *, n=2, seed=0):
    from hornlab_search.bo.data import (build_candidate_pool, geometry_checks,
        materialize_geometry, materialized_geometry_hash, canonical_design)
    from hornlab_search.bo.encoding import ActiveProjection
    from hornlab_search.design.space import DesignSpace

    if n not in (0, 2, 3, 4):
        raise ValueError("n must be 0 (seed only) or 2-4")
    start = perf_counter()
    route, reason = provider_route(config)
    result = dict(config=config.name, provider_route=route, reason=reason,
                  status="unsupported" if route == "unsupported" else "untested",
                  seed_status="untested", pool_status="untested",
                  pool_requested=n, pool_generated=0, seed_number=seed,
                  mesh="untested", acoustics="untested", study_lifecycle="untested")
    stage = "seed"
    try:
        if route == "unsupported":
            return result
        space = DesignSpace.from_config(config)
        stage = "encoding"
        enc = ActiveProjection.from_space(space)
        enc.normalize_design(space.seed, verify_round_trip=True)
        result.update(seed_status="roundtrip_passed", design_hash=space.seed.hash(),
                      dimensions=enc.d)
        stage = "surface"
        design = canonical_design(space.seed, config, space=space)
        mat = materialize_geometry(design, config, resolution_mm=30.0)
        desc, envelope, throat = geometry_checks(mat, config, design.params)
        result.update(surface_hash=materialized_geometry_hash(mat),
                      surface_formula=mat["formula"], descriptors=desc,
                      envelope_ok=envelope, throat_ok=throat,
                      seed_status="cheap_checks_passed" if envelope and throat else "geometry_refused")
        if not (envelope and throat):
            result.update(status="geometry_refused", reason="seed envelope/throat check failed")
            return result
        if n:
            stage = "pool"
            pool = build_candidate_pool(space, enc, config, n=n, seed=seed,
                                        max_extra_seeds=0, resolution_mm=30.0)
            result.update(pool_status=pool.status, pool_counts=pool.counts,
                          pool_generated=pool.counts["generated"])
            if not pool.candidates:
                result.update(status="pool_exhausted", reason=pool.note)
                return result
        result.update(status="cheap_checks_passed",
                      reason="mesh, acoustic and lifecycle eligibility untested")
    except Exception as exc:
        # Existing resolver wraps physical and capability errors in the same type.
        # Do not reclassify an ambiguous exception as either unsupported or invalid geometry.
        result.update(status="probe_failed", failed_stage=stage,
                      reason=f"{type(exc).__name__}: {exc}")
    finally:
        result["elapsed_s"] = round(perf_counter() - start, 6)
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", action="append", required=True)
    ap.add_argument("--pool-size", type=int, choices=(0, 2, 3, 4), default=2)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)
    from hornlab_search.config import load_config
    from hornlab_search.search.evaluate import collect_lib_shas
    results = []
    for path in args.config:
        try:
            row = probe(load_config(path), n=args.pool_size, seed=args.seed)
        except Exception as exc:
            row = dict(status="config_failed", reason=f"{type(exc).__name__}: {exc}")
        results.append(dict(path=path, **row))
    print(json.dumps(dict(package_pins=collect_lib_shas(), results=results), indent=2))
    return 0 if all(r["status"] == "cheap_checks_passed" for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
