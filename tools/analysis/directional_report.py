"""Report directional fidelity and loading from stored HornLab responses.

Run from the checkout as ``python -m tools.analysis.directional_report``.
The reported pressure and pattern are tied to the saved observation coordinates.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from hornlab_search.metrics.directional_report import compare_observation_radii, directional_report
from hornlab_search.metrics.evidence import canonical_json
from hornlab_search.solve.cache import load_response


def _provenance(path: Path) -> dict:
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"path": str(path.resolve()), "sha256": digest}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("response", type=Path)
    parser.add_argument("--out", required=True, type=Path, help="new JSON sidecar path")
    parser.add_argument("--band", nargs=3, action="append", metavar=("NAME", "LO_HZ", "HI_HZ"))
    parser.add_argument("--target-ellipse", type=float, nargs=3, metavar=("MAJOR_DEG", "MINOR_DEG", "PHI_DEG"))
    parser.add_argument("--contour-drop-db", type=float, default=6.0)
    parser.add_argument("--null-floor-db", type=float, default=-60.0)
    parser.add_argument("--coverage-target", action="append", nargs=3,
                        metavar=("MERIDIAN", "WIDTH_DEG", "TOL_DEG"))
    parser.add_argument("--pattern-dwell", type=int, default=3)
    parser.add_argument("--compare-radius-response", type=Path,
                        help="same case, geometry, excitation and angular grid at a second radius")
    parser.add_argument("--common-origin-m", type=float, nargs=3, metavar=("X", "Y", "Z"))
    parser.add_argument("--sound-speed-m-s", type=float)
    args = parser.parse_args()
    comparison_inputs = (args.compare_radius_response, args.common_origin_m, args.sound_speed_m_s)
    if any(item is not None for item in comparison_inputs) and not all(item is not None for item in comparison_inputs):
        parser.error("radius comparison requires --compare-radius-response, --common-origin-m and --sound-speed-m-s")
    if args.out.exists():
        parser.error("--out must be a new path")

    bands = None
    if args.band:
        bands = {name: (float(lo), float(hi)) for name, lo, hi in args.band}
        if len(bands) != len(args.band):
            parser.error("band names must be unique")
    targets = None
    if args.coverage_target:
        targets = {name: (float(width), float(tol)) for name, width, tol in args.coverage_target}
        if len(targets) != len(args.coverage_target):
            parser.error("coverage target meridians must be unique")
    response = load_response(args.response)
    report = directional_report(response, bands_hz=bands, target_ellipse=args.target_ellipse,
                                null_floor_db=args.null_floor_db, contour_drop_db=args.contour_drop_db,
                                coverage_targets_deg=targets, pattern_dwell=args.pattern_dwell)
    report["response"] = _provenance(args.response)
    if args.compare_radius_response is not None:
        comparison = load_response(args.compare_radius_response)
        report["observation"]["convergence"] = {
            **compare_observation_radii(response, comparison, origin_m=args.common_origin_m,
                                        sound_speed_m_s=args.sound_speed_m_s, null_floor_db=args.null_floor_db),
            "response": _provenance(args.compare_radius_response),
        }

    serial = canonical_json(report)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(serial + "\n")
    print(f"{args.out}: balloon={report['balloon']['status']} over {len(report['freqs_hz'])} stored frequencies")


if __name__ == "__main__":
    main()
