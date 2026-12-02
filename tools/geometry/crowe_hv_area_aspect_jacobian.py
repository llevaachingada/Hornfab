"""T2 identifiability check for the CROWE-inspired V2A four-DOF family (CPU geometry only).

Loads a config with searched bounds, perturbs each of the four variables by +-10% of its
normalized box at three parent designs, and reports the descriptor Jacobian SVD, practical rank,
weak variables and pairwise collinearity. This is the addendum's T2 law-level check; it is not a
mesh-level or acoustic Jacobian.

Run:
  .venv\\Scripts\\python.exe tools/geometry/crowe_hv_area_aspect_jacobian.py `
      --config examples/typologies/crowe_hv_area_aspect_2026-11-16/configs/c1_four_dof_bounds.yaml
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from hornlab_search.config import load_config
from hornlab_search.design.generators import crowe_hv_area_aspect_v1 as family
from hornlab_search.design.space import Bound


def _bounds(cfg) -> dict:
    return {str(k): Bound(lo=float(b["lo"]), hi=float(b["hi"]),
                          search=bool(b.get("search", True)))
            for k, b in cfg.bounds_raw.items()}


def _parents(cfg) -> list[tuple[str, dict]]:
    seed = {k: float(v) for k, v in cfg.seed_params.items()}
    low = {k: float(b["lo"]) + 0.25 * (float(b["hi"]) - float(b["lo"]))
           for k, b in cfg.bounds_raw.items()}
    high = {k: float(b["lo"]) + 0.75 * (float(b["hi"]) - float(b["lo"]))
            for k, b in cfg.bounds_raw.items()}
    return [("seed", seed), ("low_quarter", low), ("high_three_quarter", high)]


def directional_report(cfg, *, delta=0.02):
    """Use the existing directional laws on common forward-only physical stations."""
    import numpy as np
    from hornlab_search.design.generators import family_registry
    from tools.analysis.geometry_effects import local_radius_authority
    spec = cfg.generator
    provider = next((m for m in family_registry.grid_families()
                     if m.is_family_spec(spec)), None)
    if provider is None or not str(provider.KIND).startswith("directional_throat_v"):
        raise ValueError("unsupported directional diagnostic family")
    seed = dict(cfg.seed_params)
    bounds = _bounds(cfg)
    keys = [k for k,b in bounds.items() if b.search and b.hi > b.lo]
    x = np.array([bounds[k].to_unit(seed[k])[0] for k in keys])
    if callable(getattr(provider, "continuous_model", None)):
        _, _, phi, info, _ = provider.continuous_model({**spec,"knobs":seed}, cfg.brief)
        def rows(knobs):
            m, _, angles, details, _ = provider.continuous_model({**spec,"knobs":knobs}, cfg.brief)
            if not np.array_equal(angles, phi):
                raise ValueError("azimuth changed")
            return [(z, m.modify(z,r,p)) for p,(z,r) in zip(phi,(v["dense_forward"] for v in details))]
    elif provider.KIND in ("directional_throat_v1","directional_throat_v2","directional_throat_v3"):
        from hornlab_search.design.generators import grid
        parent = spec["rows"]["parent_spec"]
        prow, phi, info, n = provider.K2.build_rows(parent,float(parent["r0"]))
        inner, _ = grid._build_rows_grid(prow,phi,n,{},resample=False)
        def rows(knobs):
            return provider.kernel.apply(inner,info,phi,int(parent["n_core"]),
                                         provider.terms_for(spec,knobs))[1]
    else:
        raise ValueError("no audited forward law adapter")
    zlo = max(8., max(float(v["dense_forward"][0][0]) for v in info))
    zhi = min(160., min(float(v["dense_forward"][0][-1]) for v in info))
    if zhi <= zlo:
        raise ValueError("no common forward interval")
    zq = np.linspace(zlo,zhi,153)
    def sample(u):
        knobs = {**seed, **{k:bounds[k].from_unit(float(v)) for k,v in zip(keys,u)}}
        data = rows(knobs)
        out = []
        for z,r in data:
            if np.any(np.diff(z)<=0) or zq[0]<z[0] or zq[-1]>z[-1] or np.any(r<=0):
                raise ValueError("forward radius not valid at fixed physical stations")
            out.append(np.interp(zq,z,r))
        return np.asarray(out)
    field = sample(x)
    h = field[0]
    i = int(np.argmin(h))
    return {"schema":"directional-radius-authority-v1","kind":provider.KIND,
            "implementation_sha256":provider.implementation_digest(),
            "z_interval_mm":[zlo,zhi],"azimuth_samples":len(phi),"axial_samples":len(zq),
            "sampled_h_min_mm":float(h[i]),"sampled_h_min_z_mm":float(zq[i]),
            "steps":[local_radius_authority(sample,x,keys,delta=d) for d in (delta,delta/2)],
            "limitations":"forward law only; excludes return, outer shell and mesh guards; minimum is sampled, not exact; no acoustic inference"}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, help="config under examples/ with searched bounds")
    parser.add_argument("--delta", type=float, default=0.1, help="normalized box half-step")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args(argv)

    cfg = load_config(Path(args.config))
    if not family.is_family_spec(cfg.generator):
        try:
            payload = directional_report(cfg, delta=args.delta)
        except (ValueError, ArithmeticError) as exc:
            parser.error(str(exc))
        print(json.dumps({"config": args.config, **payload}, indent=2, sort_keys=True))
        return 0
    bounds = _bounds(cfg)
    reports = []
    for name, knobs in _parents(cfg):
        report = family.identifiability_report(cfg.generator, knobs, bounds, cfg.brief,
                                               delta=args.delta)
        reports.append({"parent": name, "knobs": knobs, **report})
    payload = {"config": args.config, "kind": family.KIND,
               "implementation_sha256": family.implementation_digest(),
               "parents": reports}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0
    print(f"# {Path(args.config).name} T2 identifiability (delta {args.delta:g})")
    for report in reports:
        print(f"\n## {report['parent']}")
        print(f"keys: {report['keys']}")
        print(f"singular values: {[round(v, 6) for v in report['singular_values']]}")
        print(f"effective rank {report['effective_rank']}, practical rank "
              f"{report['practical_rank']}, weak {report['weak_keys']}, "
              f"max |cosine| {report['max_pairwise_abs_cosine']:.6f}")
        print("column norms: " + ", ".join(
            f"{k}={v:.4f}" for k, v in report["column_norms"].items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
