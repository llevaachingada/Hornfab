"""CLI for the read-only component library (``python -m hornlab_search.components``).

Three subcommands, all CPU-only and read-only:

* ``library``  - print the joined component records (identity, price, capability, evidence gaps).
* ``select``   - apply deterministic filters / a Pareto front over declared axes.
* ``enclosure``- run the bounded compact NET-volume comparison for one driver and one size band.

Nothing here dispatches, solves, scores or writes into a run directory unless ``--out`` is given.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .enclosure import SIZE_BANDS_NET_L, compare_compact, spec_for_size
from .library import load_component_library, load_woofer_library
from .selection import AXES, FilterSpec, Objective, filter_components, pareto_front


def _driver_row(record) -> dict:
    interface = record.interface
    return {
        "component_id": record.component_id,
        "kind": record.kind,
        "registry": record.registry,
        "manufacturer": record.manufacturer,
        "model": record.model,
        "impedance_ohm": record.impedance_ohm,
        "price_usd": record.price_usd,
        "price_tier": record.price_tier,
        "availability": record.availability,
        "min_crossover_hz": record.min_crossover_hz,
        "sensitivity_db": record.sensitivity_db,
        "physical_size_mm": record.physical_size_mm,
        "net_volume_l": record.net_volume_l,
        "evidence_completeness": round(record.evidence.completeness, 4),
        "evidence_missing": list(record.evidence.missing),
        "identity_key": record.identity_key,
        "interface": (
            None
            if interface is None
            else {
                "nominal_exit": interface.nominal_exit,
                "actual_exit_diameter_mm": interface.actual_exit_diameter_mm,
                "exit_angle_deg": interface.exit_angle_deg,
                "exit_angle_convention": interface.exit_angle_convention,
                "angle_is_canonical_scalar": interface.angle_is_canonical_scalar,
                "adaptation_throat": interface.adaptation_throat,
                "mounting": interface.mounting,
                "unresolved": list(interface.unresolved),
            }
        ),
        "cabinet": (
            None
            if record.cabinet is None
            else {
                "cutout_mm": record.cabinet.cutout_mm,
                "frame_od_mm": record.cabinet.frame_od_mm,
                "depth_mm": record.cabinet.depth_mm,
                "complete_for_installed_bem": record.cabinet.complete_for_installed_bem,
                "missing_fields": list(record.cabinet.missing_fields),
            }
        ),
    }


def _library_command(args: argparse.Namespace) -> int:
    library = load_component_library()
    records = (
        library.records
        if args.kind == "all"
        else tuple(record for record in library.records if record.kind == args.kind)
    )
    rows = [_driver_row(record) for record in records]
    if args.json:
        print(json.dumps({"records": rows, "rejected": list(library.rejected)}, indent=2))
        return 0
    header = (
        f"{'id':<22} {'kind':<18} {'tier':<12} {'price':>8} {'XO Hz':>7} {'dB':>6} "
        f"{'evid':>5}  missing"
    )
    print(header)
    print("-" * len(header))
    for row in rows:
        price = "-" if row["price_usd"] is None else f"{row['price_usd']:.2f}"
        xo = "-" if row["min_crossover_hz"] is None else f"{row['min_crossover_hz']:.0f}"
        sens = "-" if row["sensitivity_db"] is None else f"{row['sensitivity_db']:.1f}"
        missing = ",".join(row["evidence_missing"]) or "-"
        print(
            f"{row['component_id']:<22} {row['kind']:<18} {str(row['price_tier'] or '-'):<12} "
            f"{price:>8} {xo:>7} {sens:>6} {row['evidence_completeness']:>5.2f}  {missing}"
        )
    return 0


def _select_command(args: argparse.Namespace) -> int:
    library = load_component_library()
    spec = FilterSpec(
        kinds=tuple(args.kinds),
        max_price_usd=args.max_price,
        price_tiers=tuple(args.tier),
        require_price=args.require_price,
        max_min_crossover_hz=args.max_xo,
        min_sensitivity_db=args.min_sensitivity,
        min_evidence_completeness=args.min_evidence,
        require_resolved_exit_angle=args.require_angle,
        impedance_ohm=args.impedance,
    )
    result = filter_components(library.records, spec)
    payload: dict = {
        "included": [_driver_row(record) for record in result.included],
        "excluded": [
            {"component_id": item.component_id, "reasons": list(item.reasons)}
            for item in result.excluded
        ],
    }
    if args.pareto:
        objectives = []
        for entry in args.pareto:
            axis, _, direction = entry.partition(":")
            objectives.append(Objective(axis, direction or "min"))
        front = pareto_front(result.included, objectives)
        payload["pareto"] = {
            "objectives": [{"axis": o.axis, "direction": o.direction} for o in objectives],
            "front": [point.component_id for point in front.front],
            "dominated": [{"id": cid, "by": list(by)} for cid, by in front.dominated],
            "unknown": [{"id": cid, "axes": list(axes)} for cid, axes in front.unknown],
        }
    if args.json:
        print(json.dumps(payload, indent=2))
        return 0
    for row in payload["included"]:
        print(f"{row['component_id']:<22} price={row['price_usd']} xo={row['min_crossover_hz']}")
    for item in payload["excluded"]:
        print(f"EXCLUDED {item['component_id']:<22} {'; '.join(item['reasons'])}")
    if "pareto" in payload:
        print("front:", ", ".join(payload["pareto"]["front"]))
    return 0


def _enclosure_command(args: argparse.Namespace) -> int:
    library = load_woofer_library()
    step = library.by_id().get(args.driver)
    if step is None:
        print(
            f"unknown woofer {args.driver!r}; known: {', '.join(sorted(library.by_id()))}",
            file=sys.stderr,
        )
        return 2
    if step.cone_driver is None:
        print(f"{args.driver} has no cone record", file=sys.stderr)
        return 2
    spec = spec_for_size(
        args.size,
        tuning_hz_range=tuple(args.tuning),
        port_throat_area_cm2_range=tuple(args.port_area),
        wall_mm=args.wall_mm,
    )
    study = compare_compact(step.cone_driver, spec, driver_id=args.driver)
    payload = {
        "driver_id": study.driver_id,
        "size_band": args.size,
        "net_volume_l_range": list(spec.net_volume_l_range),
        "spec": {
            "tuning_hz_range": list(spec.tuning_hz_range),
            "port_throat_area_cm2_range": list(spec.port_throat_area_cm2_range),
            "wall_mm": spec.wall_mm,
            "port_end_variant": spec.port_end_variant,
            "integration_hz": spec.integration_hz,
            "analysis_band_hz": list(spec.analysis_band_hz),
            "flat_band_hz": list(spec.flat_band_hz),
            "drive_volts_rms": spec.drive_volts_rms,
            "report_highpass_hz": spec.report_highpass_hz,
            "report_highpass_order": spec.report_highpass_order,
            "external_envelope_mm": [
                spec.max_external_width_mm,
                spec.max_external_height_mm,
                spec.max_external_depth_mm,
            ],
        },
        "assumptions": list(study.assumptions),
        "refusals": list(study.refusals),
        "vented": [row.as_row() for row in study.vented],
        "sealed": [row.as_row() for row in study.sealed],
        "overall": study.overall(),
        "best_by_volume": study.best_by_volume(),
    }
    text = json.dumps(payload, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {args.out}")
        return 0
    if args.json:
        print(text)
        return 0
    print(f"{study.driver_id} | {args.size} band {spec.net_volume_l_range} L net")
    print(f"vented rows {len(study.vented)} | sealed rows {len(study.sealed)}")
    for refusal in study.refusals:
        print(f"REFUSAL: {refusal}")
    for key, row in (study.overall()["vented"] or {}).items():
        if row is None:
            continue
        print(
            f"{key:<18} V={row['net_volume_l']:.1f} L Fb={row['tuning_hz']:.1f} Hz "
            f"ext={row['external_width_mm']:.0f}x{row['external_height_mm']:.0f}"
            f"x{row['external_depth_mm']:.0f} mm "
            f"flat={row['flatness_band_db']:.2f} dB "
            f"spl_max_min={row['spl_max_min_band_db']:.1f} dB "
            f"limit={row['limiting_factor_at_band_min']}"
        )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m hornlab_search.components",
        description="Read-only component library and compact-enclosure comparison (CPU only).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    library = sub.add_parser("library", help="print the joined component records")
    library.add_argument("--kind", choices=("all", "compression_driver", "woofer"), default="all")
    library.add_argument("--json", action="store_true")
    library.set_defaults(func=_library_command)

    select = sub.add_parser("select", help="deterministic filters and optional Pareto front")
    select.add_argument("--kinds", nargs="*", default=[])
    select.add_argument("--max-price", type=float)
    select.add_argument("--tier", nargs="*", default=[])
    select.add_argument("--require-price", action="store_true")
    select.add_argument("--max-xo", type=float, help="published minimum crossover ceiling [Hz]")
    select.add_argument("--min-sensitivity", type=float)
    select.add_argument("--min-evidence", type=float, default=0.0)
    select.add_argument("--require-angle", action="store_true")
    select.add_argument("--impedance", type=float)
    select.add_argument(
        "--pareto",
        nargs="*",
        default=None,
        metavar="AXIS[:min|max]",
        help=f"axes: {', '.join(sorted(AXES))}",
    )
    select.add_argument("--json", action="store_true")
    select.set_defaults(func=_select_command)

    enclosure = sub.add_parser("enclosure", help="bounded compact NET-volume comparison")
    enclosure.add_argument("--driver", required=True, help="woofer stem, e.g. prv_10w650a")
    enclosure.add_argument("--size", required=True, choices=tuple(SIZE_BANDS_NET_L))
    enclosure.add_argument("--tuning", nargs=2, type=float, default=[35.0, 80.0])
    enclosure.add_argument("--port-area", nargs=2, type=float, default=[30.0, 90.0])
    enclosure.add_argument("--wall-mm", type=float, default=18.0)
    enclosure.add_argument("--out", help="write the full study JSON here")
    enclosure.add_argument("--json", action="store_true")
    enclosure.set_defaults(func=_enclosure_command)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":  # pragma: no cover - exercised through main() in tests
    raise SystemExit(main())
