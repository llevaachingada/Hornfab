"""CLI for the Design Intelligence package (pure CPU; never a job, solve or mesh build).

Usage::

    python -m hornlab_search.design_intelligence build-index --gen GEN [--workers 4] [--replace]
    python -m hornlab_search.design_intelligence census --gen GEN [--out DIR]
    python -m hornlab_search.design_intelligence improve --gen GEN --key KEY [--goal historical]
    python -m hornlab_search.design_intelligence history --gen GEN --key KEY
    python -m hornlab_search.design_intelligence plan --gen GEN --key KEY --inv INV-ID
    python -m hornlab_search.design_intelligence demo --gen GEN [--keys K1,K2]

Every command prints canonical JSON on stdout. ``build-index`` is the only command that writes
(``runs/explorer/di/<generation>/``, atomic and locked by ``index_build``); nothing launches.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import contracts as C
from . import http as DIH
from . import refs, service


def _snapshot(root: Path, gen: str | None):
    from ..explorer import query as EX

    return EX.load_snapshot(root, generation=gen or None)


def _print(obj) -> None:
    sys.stdout.write(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n")


def _goal(root: Path, snap, obs: dict, kind: str, params: dict | None = None) -> dict:
    return refs.goal_ref(root, snap, obs, kind=kind, params=params or {})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="hornlab_search.design_intelligence")
    parser.add_argument("--root", default=".", help="repository root (default: .)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("build-index", help="build the companion index for one generation")
    p.add_argument("--gen", required=True)
    p.add_argument("--families", default="")
    p.add_argument("--runs", default="", help="comma-separated run dirs to scope the build")
    p.add_argument("--keys", default="", help="comma-separated observation keys always included")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--replace", action="store_true")

    p = sub.add_parser("census", help="controlled-intervention census")
    p.add_argument("--gen", required=True)
    p.add_argument("--out", default="")

    p = sub.add_parser("improve", help="diagnosis + investigations for one horn")
    p.add_argument("--gen", required=True)
    p.add_argument("--key", required=True)
    p.add_argument("--goal", default="historical", choices=refs.GOAL_KINDS)
    p.add_argument("--band-lo", type=float)
    p.add_argument("--band-hi", type=float)
    p.add_argument("--h-lo", type=float)
    p.add_argument("--h-hi", type=float)
    p.add_argument("--v-lo", type=float)
    p.add_argument("--v-hi", type=float)
    p.add_argument("--max-gap-oct", type=float)
    p.add_argument("--load-threshold", type=float)
    p.add_argument("--doses", action="store_true", help="compute knob doses first (up to about a minute)")

    p = sub.add_parser("history", help="lineage for one horn")
    p.add_argument("--gen", required=True)
    p.add_argument("--key", required=True)

    p = sub.add_parser("plan", help="draft a plan for one investigation")
    p.add_argument("--gen", required=True)
    p.add_argument("--key", required=True)
    p.add_argument("--inv", required=True)
    p.add_argument("--goal", default="historical", choices=refs.GOAL_KINDS)

    p = sub.add_parser("demo", help="improve on a few pilot horns (read-only)")
    p.add_argument("--gen", required=True)
    p.add_argument("--keys", default="")

    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        if args.cmd == "build-index":
            from . import index_build

            families = [f for f in str(args.families).split(",") if f] or None
            runs = [r for r in str(args.runs).split(",") if r] or None
            keys = [k for k in str(args.keys).split(",") if k] or None
            out = index_build.build(root, args.gen, families=families, runs=runs, keys=keys,
                                    replace=bool(args.replace),
                                    workers=max(1, int(args.workers)))
            _print(out)
            return 0
        snap = _snapshot(root, args.gen)
        if args.cmd == "census":
            from . import index_build

            index = index_build.load(root, args.gen)
            if index is None:
                raise C.DIError("unsupported_route",
                                f"no companion index for {args.gen}; run build-index first")
            from .census import census as run_census

            out = run_census(snap, root, index)
            if args.out:
                outdir = Path(args.out)
                outdir.mkdir(parents=True, exist_ok=True)
                (outdir / "census.json").write_text(
                    json.dumps(out, indent=2, sort_keys=True, allow_nan=False), encoding="utf-8")
            _print(out)
            return 0
        if args.cmd == "improve":
            params = {k: v for k, v in {
                "band_lo": args.band_lo, "band_hi": args.band_hi, "h_lo": args.h_lo,
                "h_hi": args.h_hi, "v_lo": args.v_lo, "v_hi": args.v_hi,
                "max_gap_oct": args.max_gap_oct, "load_threshold": args.load_threshold,
            }.items() if v is not None}
            obs = refs.observation_ref(snap, args.key)
            goal = _goal(root, snap, obs, args.goal, params)
            options = {k: params[k] for k in ("max_gap_oct",) if k in params}
            if args.doses:
                service.compute_authority(snap, root, obs)
            _print(service.improve(snap, root, obs, goal, options=options))
            return 0
        if args.cmd == "history":
            obs = refs.observation_ref(snap, args.key)
            _print(service.history(snap, root, obs))
            return 0
        if args.cmd == "plan":
            obs = refs.observation_ref(snap, args.key)
            goal = _goal(root, snap, obs, args.goal)
            service.compute_authority(snap, root, obs)  # a fresh process holds no knob doses
            _print(service.plan(snap, root, obs, goal, args.inv))
            return 0
        if args.cmd == "demo":
            if args.keys:
                keys = [k.strip() for k in args.keys.split(",") if k.strip()]
            else:
                pilot = root / "docs/evidence/design_intelligence_2026-12-02/pilot_set.json"
                keys = [p["key"] for p in json.loads(pilot.read_text(encoding="utf-8"))["pilots"]]
            results = []
            for key in keys:
                obs = refs.observation_ref(snap, key)
                goal = _goal(root, snap, obs, "historical")
                out = service.improve(snap, root, obs, goal)
                results.append({"key": key, "goal_status": goal.get("status"),
                                "diagnosis_status": (out.get("diagnosis") or {}).get("status"),
                                "findings": len((out.get("diagnosis") or {}).get("findings") or []),
                                "investigations": len((out.get("investigations") or {}).get("items") or [])})
            _print({"generation": snap.generation, "results": results})
            return 0
    except C.DIError as exc:
        sys.stderr.write(f"{exc.code}: {exc.message}\n")
        return 2
    except FileNotFoundError as exc:
        sys.stderr.write(f"not found: {exc}\n")
        return 4
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
