"""Write a V5 (true-waist) search config from an existing V4 config of the SAME parent/brief/mesh.

Only ``generator.rows.type``, ``bounds``, ``seed_params``, ``name``, ``description`` and
``search.seed``/``search.sigma0``/``search.budget`` change; parent_spec, brief, target, weights,
objective, grid, mesh (EPW8, rear 1.5 per runs/dt_A4_calib_2026-11-30/README.md) and solve are copied
byte-for-byte, so V5 rows differ from V4 rows only by the generator identity (separate task; never
pooled with V4).

    .venv\\Scripts\\python.exe -B -m tools.geometry.directional_throat_v5_config BASE_V4.yaml \\
        --name dt_A5_e6_s71 --seed 71 --out examples/typologies/directional_throat_2026-11-30_true_waist \\
        [--set g_dt5_crest_radius_mm=6.35 ...]
"""
from __future__ import annotations

import argparse
import copy
from pathlib import Path

import yaml

BOUNDS = {
    "g_dt5_depth_frac": (0.05, 0.35),
    "g_dt5_waist_u": (0.10, 0.32),
    "g_dt5_onset_frac": (0.0, 0.85),
    "g_dt5_hold_u": (0.0, 0.12),
    "g_dt5_recovery_frac": (0.2, 0.8),
    "g_dt5_crest_radius_mm": (3.175, 12.0),
    "g_dt5_shoulder_deg": (28.0, 44.0),
    "g_dt5_diagonal_mm": (-3.0, 2.0),
    "g_dt5_v_relief_mm": (0.3, 3.0),
    "g_dt5_crest_growth": (0.0, 2.0),
}
SEED = {
    "g_dt5_depth_frac": 0.15, "g_dt5_waist_u": 0.18, "g_dt5_onset_frac": 0.4, "g_dt5_hold_u": 0.04,
    "g_dt5_recovery_frac": 0.5, "g_dt5_crest_radius_mm": 6.35, "g_dt5_shoulder_deg": 38.0,
    "g_dt5_diagonal_mm": -2.0, "g_dt5_v_relief_mm": 1.0, "g_dt5_crest_growth": 1.0,
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("base", type=Path)
    ap.add_argument("--name", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--sigma", type=float, default=0.12)
    ap.add_argument("--budget", type=int, default=40)
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--bound", action="append", default=[], metavar="KEY=LO:HI",
                    help="per-parent box override (e.g. BLD L3 slot: g_dt5_crest_radius_mm=3.175:7)")
    a = ap.parse_args(argv)
    raw = yaml.safe_load(a.base.read_text(encoding="utf-8"))
    rows = raw["generator"]["rows"]
    if rows.get("type") != "directional_throat_v4":
        raise SystemExit("base must be a directional_throat_v4 config (same parent/brief/mesh)")
    c = copy.deepcopy(raw)
    c["generator"]["rows"]["type"] = "directional_throat_v5"
    bounds = dict(BOUNDS)
    for item in a.bound:
        k, _, v = item.partition("=")
        lo, _, hi = v.partition(":")
        if k not in BOUNDS or not float(lo) < float(hi):
            raise SystemExit(f"bad --bound {item}")
        bounds[k] = (float(lo), float(hi))
    seed = dict(SEED)
    for item in a.set:
        k, _, v = item.partition("=")
        if k not in BOUNDS:
            raise SystemExit(f"unknown V5 knob {k}")
        seed[k] = float(v)
    for k, v in seed.items():
        lo, hi = bounds[k]
        if not lo <= v <= hi:
            raise SystemExit(f"seed {k}={v} outside [{lo}, {hi}]")
    c["bounds"] = {k: {"lo": lo, "hi": hi, "search": True} for k, (lo, hi) in bounds.items()}
    c["seed_params"] = seed
    c["name"] = a.name
    c["description"] = (f"V5 true-waist directional throat (variable fillet) on {rows.get('parent_id')}; "
                        f"derived from {a.base.name}; separate task identity from V4; experimental")
    c["search"].update(seed=a.seed, sigma0=a.sigma, budget=a.budget, max_attempts=4 * a.budget)
    a.out.mkdir(parents=True, exist_ok=True)
    path = a.out / f"{a.name}.yaml"
    path.write_text(yaml.safe_dump(c, sort_keys=False), encoding="utf-8")
    print(path.as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
