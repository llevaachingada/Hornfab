r"""Write sculpted_rosse_dir_v2 configs from a sculpted_rosse_meridians_v1 parent config (same brief/mesh/solve).

The seed is the parent's EFFECTIVE body (v1 knobs applied), so the seed reproduces the parent geometry
exactly (checked: --check). Bounds are physical hypotheses for the 80x50 / 700 Hz home brief:
height/width deliberately reach PAST the 480/600 product box (Keele: 50 deg V needs ~508 mm at 1 kHz); size is
handled by the brief's soft penalty (--brief, objective/size_penalty.py), never by refusing in the box.
    .venv\Scripts\python.exe -B -m tools.geometry.rosse_dir_v2_config PARENT.yaml --name N --seed S --out DIR
Space-filling points: tools.geometry.sobol_seed_configs on the written config.
"""
from __future__ import annotations
import argparse, copy
from pathlib import Path
import numpy as np
import yaml

BOUNDS = {"g_height_mm": (380.0, 500.0), "g_width_mm": (480.0, 624.0), "g_angle_h_deg": (30.0, 46.0),
          "g_angle_v_deg": (14.0, 28.0), "g_angle_d_deg": (18.0, 38.0), "g_exponent": (3.0, 10.0),
          "g_k": (1.0, 4.5), "g_q": (1.5, 6.0), "g_tmax": (0.85, 1.0), "g_apex_radius": (0.1, 1.0),
          "g_apex_shift": (0.7, 0.95)}


def parent_seed(raw):
    from hornlab_search.design.generators import sculpted_rosse_family as P
    from hornlab_search.geometry import _sculpted_rosse_v1 as S
    rows = raw["generator"]["rows"]
    body = dict(rows["body"])
    for k in ("angle_deg", "apex_shift", "apex_radius", "bend"):
        body[k] = S.Planes(**body[k])
    b, _ = P._shapes(S.Body(**body), S.Planes(**rows["finish_start"]), raw["seed_params"])
    if len({b.apex_radius.h, b.apex_radius.d, b.apex_radius.v}) != 1 or len({b.apex_shift.h, b.apex_shift.d, b.apex_shift.v}) != 1:
        raise SystemExit("parent apex radius/shift not uniform: v2 seed cannot reproduce it")
    return {"g_height_mm": b.height_mm, "g_width_mm": b.width_mm, "g_angle_h_deg": b.angle_deg.h,
            "g_angle_v_deg": b.angle_deg.v, "g_angle_d_deg": b.angle_deg.d, "g_exponent": b.exponent, "g_k": b.k,
            "g_q": b.q, "g_tmax": b.tmax, "g_apex_radius": b.apex_radius.h, "g_apex_shift": b.apex_shift.h}


def make(raw, parent_id, name, seed, knobs, budget, sigma, desc):
    c = copy.deepcopy(raw)
    c["generator"]["rows"]["type"] = "sculpted_rosse_dir_v2"
    c["generator"]["rows"]["parent_id"] = parent_id
    c["bounds"] = {k: {"lo": lo, "hi": hi, "search": True} for k, (lo, hi) in BOUNDS.items()}
    c["seed_params"] = {k: float(v) for k, v in knobs.items()}
    c["name"], c["description"] = name, desc
    c["search"].update(seed=seed, sigma0=sigma, budget=budget, max_attempts=4 * budget)
    return c


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("parent", type=Path); ap.add_argument("--parent-id", required=True)
    ap.add_argument("--name", required=True); ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", type=Path, required=True); ap.add_argument("--budget", type=int, default=40)
    ap.add_argument("--sigma", type=float, default=0.15); ap.add_argument("--brief", type=Path, default=None)
    ap.add_argument("--bound", action="append", default=[], metavar="KEY=LO:HI")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="seed override (compact descendant)")
    a = ap.parse_args(argv)
    raw = yaml.safe_load(a.parent.read_text(encoding="utf-8"))
    if raw["generator"]["rows"]["type"] != "sculpted_rosse_meridians_v1":
        raise SystemExit("parent must be sculpted_rosse_meridians_v1")
    if a.brief:
        # An inline ``brief:`` is treated by config.load as an already-MERGED brief: target/weights/objective/grid
        # are taken from the config's own top-level blocks. So all of them must be replaced together (bug found
        # 2026-11-30 20:30: home400B configs kept the parent's 80x50 target while embedding brief B).
        b = yaml.safe_load(a.brief.read_text(encoding="utf-8"))
        raw["brief"] = b
        for key in ("target", "weights", "objective", "grid"):
            if key in b:
                raw[key] = copy.deepcopy(b[key])
        raw.pop("feasibility", None)
    s0 = parent_seed(raw)
    for it in a.set:
        k, _, v = it.partition("=")
        if k not in BOUNDS:
            raise SystemExit(f"unknown knob {k}")
        s0[k] = float(v)
    for it in a.bound:
        k, _, v = it.partition("="); lo, _, hi = v.partition(":")
        if k not in BOUNDS or not float(lo) < float(hi):
            raise SystemExit(f"bad --bound {it}")
        BOUNDS[k] = (float(lo), float(hi))
    for k, v in s0.items():
        lo, hi = BOUNDS[k]
        if not lo <= v <= hi:
            raise SystemExit(f"parent {k}={v} outside v2 box")
    a.out.mkdir(parents=True, exist_ok=True)
    out = []
    c = make(raw, a.parent_id, a.name, a.seed, s0, a.budget, a.sigma,
             f"sculpted R-OSSE dir v2 on {a.parent_id} (seed = parent); directivity levers; separate identity")
    out.append(a.out / f"{a.name}.yaml"); out[-1].write_text(yaml.safe_dump(c, sort_keys=False), encoding="utf-8")
    for p in out:
        print(p.as_posix())


if __name__ == "__main__":
    main()
