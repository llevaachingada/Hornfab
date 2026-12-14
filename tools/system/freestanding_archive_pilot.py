"""Reproducible freestanding archive pilot (CPU only, no solves).

Runs ``portfolio.preview_archive`` over an explicit observation list under
the freestanding profile (owner 2026-12-14 default), twice with permuted
order, and persists the complete measurements: pair counts vs unique
assemblies, Pareto fronts, digests, and refusals.  Synthetic fixture assets
are built in a temp root; nothing is staged or dispatched.

    .venv\\Scripts\\python.exe tools\\system\\freestanding_archive_pilot.py \
        --out-dir docs/evidence/freestanding_archive_pilot_2026-12-14
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hornlab_search.system import fixed_preview as P  # noqa: E402
from hornlab_search.system.portfolio import preview_archive  # noqa: E402

DRIVER = "faitalpro_10pr320"


def _fixture_asset(root: Path, run_name: str, seed_offset: float) -> dict:
    source = P.W.REPO_ROOT / "examples/systems"
    for sub in ("driver_ts", "driver_geometry"):
        folder = root / "examples/systems" / sub
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copy(source / sub / f"{DRIVER}.yaml", folder)
    run = root / "runs" / run_name
    d = run / "designs/abcdef123456"
    d.mkdir(parents=True, exist_ok=True)
    (d / "status.json").write_text(
        '{"ok":true,"key":"abcdef123456-123456789abc-abcdefabcdef"}')
    (d / "design.json").write_text('{"family":"fixture"}')
    (run / "run.json").write_text('{"family":"fixture"}')
    h, depth = 0.1, 0.14
    points = [(-h, -h, 0.0), (h, -h, 0.0), (h, h, 0.0), (-h, h, 0.0),
              (-h, -h, depth), (h, -h, depth), (h, h, depth), (-h, h, depth)]
    triangles = [(1, 3, 2), (1, 4, 3), (5, 6, 8), (5, 8, 7),
                 (1, 2, 6), (1, 6, 5), (2, 4, 8), (2, 8, 6),
                 (4, 3, 7), (4, 7, 8), (3, 1, 5), (3, 5, 7)]
    lines = ["$MeshFormat", "2.2 0 8", "$EndMeshFormat", "$Nodes",
             str(len(points))]
    lines += [f"{i + 1} {p[0]} {p[1]} {p[2]}" for i, p in enumerate(points)]
    lines += ["$EndNodes", "$Elements", str(len(triangles))]
    lines += [f"{i + 1} 2 2 1 1 1 {a} {b} {c}"
              for i, (a, b, c) in enumerate(triangles)]
    lines += ["$EndElements"]
    (d / "mesh.msh").write_text("\n".join(lines) + "\n")
    f = np.arange(400., 1601., 100.)
    a = np.arange(-30., 31., 5.)
    # Deterministic per-asset offset so the two observations are distinct.
    spl = np.full((len(f), len(a)), seed_offset)
    np.savez(d / "response.npz", freqs_hz=f, h_angles_deg=a,
             v_angles_deg=a, spl_h_db=spl, spl_v_db=spl,
             p_h=spl.astype(complex), p_v=spl.astype(complex))
    return dict(run=run_name, design=d.name)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--limit", type=int, default=8)
    args = parser.parse_args(argv)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="freestanding-pilot-") as td:
        root = Path(td)
        spec_doc = yaml.safe_load(
            (P.W.REPO_ROOT / "examples/systems"
             / "two_way_80x50_700_research.yaml").read_text())
        obs_a = _fixture_asset(root, "old/fixture", 0.0)
        obs_b = _fixture_asset(root, "old/fixture2", 0.25)
        spec = dict(spec_doc, mode="horn_portfolio")
        observations = [obs_a, obs_b, obs_a, dict(run="missing/run",
                                                  design="abcdef123456")]
        result = preview_archive(root, observations, spec, limit=args.limit)
        reversed_result = preview_archive(root, observations[::-1], spec,
                                          limit=args.limit)
        legacy = preview_archive(root, [obs_a], spec, limit=args.limit,
                                 placement_profile="legacy_flush")

    def summarise(res):
        assemblies = set()
        pairs = 0
        fronts = {}
        for group_key, group in res["groups"].items():
            pairs += group["pairs"]
            fronts[group_key] = len(group["front"])
            for row in group["front"]:
                assemblies.add(row["placement"])
        # Unique assemblies across all evidence boxes (not just fronts).
        all_assemblies = set()
        for payload in res["evidence"].values():
            for driver in payload["drivers"]:
                for box in driver.get("boxes", []):
                    all_assemblies.add(box["assembly_sha256"])
        return {
            "evidence_observations": sorted(res["evidence"].keys()),
            "refused": res["refused"],
            "duplicate_observations": res["duplicate_observations"],
            "group_pairs_total": pairs,
            "front_rows_total": sum(fronts.values()),
            "unique_front_assemblies": len(assemblies),
            "unique_assemblies_all_boxes": len(all_assemblies),
            "groups": {k: {"pairs": v["pairs"], "front": len(v["front"])}
                       for k, v in sorted(res["groups"].items())},
        }

    summary = summarise(result)
    reversed_summary = summarise(reversed_result)
    reproducible = (
        result["evidence"].keys() == reversed_result["evidence"].keys()
        and result["groups"] == reversed_result["groups"]
        and summary["unique_assemblies_all_boxes"]
        == reversed_summary["unique_assemblies_all_boxes"]
        and result["duplicate_observations"]
        == reversed_result["duplicate_observations"])
    legacy_payload = next(iter(legacy["evidence"].values()))
    measurements = {
        "profile": "freestanding (default for new requests)",
        "placement_profile": result["evidence"][
            sorted(result["evidence"])[0]]["placement_profile"]
            if result["evidence"] else None,
        "limit": args.limit,
        "observations": observations,
        "elapsed_s": time.monotonic() - started,
        "summary": summary,
        "reproducible_under_permutation": reproducible,
        "legacy_control": {
            "placement_profile": legacy_payload["placement_profile"],
            "request_sha256": legacy_payload["request_sha256"],
        },
        "evidence_request_sha256": {
            sha: payload["request_sha256"]
            for sha, payload in sorted(result["evidence"].items())},
        "recipe_sha256": next(iter(result["evidence"].values()))["recipe_sha256"]
            if result["evidence"] else None,
    }
    (out_dir / "measurements.json").write_text(
        json.dumps(measurements, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps({"ok": True, "reproducible": reproducible,
                      "summary": summary, "out_dir": str(out_dir)}))
    return 0 if reproducible else 1


if __name__ == "__main__":
    raise SystemExit(main())
