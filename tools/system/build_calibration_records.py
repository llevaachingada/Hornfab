"""Write Lane A ``CalibrationRecord`` JSON for the solved system cases inside the store.

Read-only with respect to every case: it reads each case's recorded BL result, asks Lane A's own
builder (``docs/evidence/horn_woofer_system_2026-11-30/replay_calibration.py::build_record``) for a
record, validates that record against *that case's own* response, and writes the JSON into
``<store>/system/calibrations/``.  No solver, no mesher, no GPU, no case-directory write.

Why it exists: the crossover workbench unlocks only on a validated ``CalibrationRecord``, and the
GUI looks records up in the store (``gui/data_hw_calibration.py``).  Before this tool the only
records on disk were the five from the 2026-11-22 polar/probe replay, so most solved cases had no
selectable record and the DSP controls stayed unreachable.

Quality is whatever the builder declares — currently ``APPROXIMATION`` with a synthetic
compression driver, because no compression-driver motor model exists for the 1-inch throat.  This
tool never upgrades that label and never invents a transfer.

Usage::

    .venv\\Scripts\\python.exe tools/system/build_calibration_records.py
    .venv\\Scripts\\python.exe tools/system/build_calibration_records.py --dry-run
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any, Iterable, Sequence

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from hornlab_search.gui import data_hw as HW  # noqa: E402
from hornlab_search.system import calibration as CAL  # noqa: E402
from hornlab_search.system import contracts as C  # noqa: E402
from hornlab_search.system.boundarylab import bl_results as R  # noqa: E402

BUILDER = REPO / "docs" / "evidence" / "horn_woofer_system_2026-11-30" / "replay_calibration.py"

#: Domains requested per case, in this order.  The first one is the domain
#: ``gui/data_hw_dsp.hw_dsp_preview`` uses, so a record for it is what unlocks the workbench.
PREFERRED_DOMAINS: tuple[str, ...] = (
    "observation:probe:on_axis_2m",
    "observation:horizontal-polar",
)

OUT_DIR_REL = Path("system") / "calibrations"


def _load_builder(path: Path):
    spec = importlib.util.spec_from_file_location("_lane_a_replay_calibration", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"cannot load the Lane A builder at {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    build = getattr(module, "build_record", None)
    if not callable(build):
        raise SystemExit(f"{path} exposes no build_record(case_dir, domain_id)")
    return build


def _solved_cases(store: Path) -> list[tuple[str, Path]]:
    base = HW.store_dir(store)
    out: list[tuple[str, Path]] = []
    if not base.is_dir():
        return out
    for exp in sorted(p for p in base.iterdir() if p.is_dir()):
        for case in sorted(p for p in exp.iterdir() if p.is_dir()):
            run = HW._run_manifest(case)
            if run is not None and str(run.get("status")) == "complete":
                out.append((f"{exp.name}/{case.name}", case))
    return out


def _domains_for(case: Path) -> list[str]:
    result = R.read_bl_headless_result(case / "run")
    present = set(result.domain_ids())
    chosen = [d for d in PREFERRED_DOMAINS if d in present]
    if not chosen:
        fallback = next((d for d in result.domain_ids()
                         if result.observation_sets[d].kind == "point_probe"), None)
        if fallback:
            chosen.append(fallback)
    return chosen


def _slug(text: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in text)


def _validate(case: Path, domain: str, record: CAL.CalibrationRecord) -> None:
    """The record must be admitted by this case's own response, or it is not written.

    The response is narrowed to the record's declared band first — the same
    ``crossover_study.band_slice`` step ``data_hw_dsp.hw_dsp_preview`` performs — so a written
    record is one the GUI can actually use.  A case whose solved grid has fewer than four samples
    inside the band is refused here instead of producing an unusable file.
    """
    from hornlab_search.gui import data_hw_dsp as DSPMOD

    result = R.read_bl_headless_result(case / "run")
    response = R.to_system_response(result, domain, fidelity=DSPMOD._fidelity_for(result))
    sliced, _dropped = DSPMOD.band_view(response, record.validity_band_hz)
    CAL.validate_calibration(sliced, record)


def build(store: Path, out_dir: Path, cases: Iterable[tuple[str, Path]],
          *, dry_run: bool = False) -> dict[str, Any]:
    build_record = _load_builder(BUILDER)
    written: list[dict[str, Any]] = []
    refused: list[dict[str, Any]] = []
    index: dict[str, Any] = {"schema": "system.calibration_catalog_v1", "cases": {}}

    for key, case in cases:
        domains = _domains_for(case)
        if not domains:
            refused.append({"case": key, "reason": "no point-probe or polar domain in the run"})
            continue
        index["cases"][key] = {"case_dir": case.as_posix(), "records": {}}
        for domain in domains:
            try:
                record = build_record(case, domain)
                _validate(case, domain, record)
            except (C.DataQualityError, C.IncompatibleBasis, C.PhaseUnavailable) as exc:
                refused.append({"case": key, "domain": domain,
                                "reason": f"{type(exc).__name__}: {exc}"})
                continue
            except Exception as exc:  # noqa: BLE001 - one bad case must not stop the batch
                refused.append({"case": key, "domain": domain,
                                "reason": f"{type(exc).__name__}: {exc}"})
                continue
            record_id = CAL.calibration_id(record)
            name = f"{_slug(key)}__{_slug(domain)}.json"
            payload = record.to_dict()
            index["cases"][key]["records"][domain] = {
                "calibration_id": record_id,
                "file": name,
                "quality": record.quality,
                "validity_band_hz": list(record.validity_band_hz),
            }
            written.append({"case": key, "domain": domain, "calibration_id": record_id,
                            "quality": record.quality, "file": name,
                            "band_hz": list(record.validity_band_hz)})
            if dry_run:
                continue
            out_dir.mkdir(parents=True, exist_ok=True)
            text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
            target = out_dir / name
            if target.is_file() and target.read_text(encoding="utf-8") != text:
                raise SystemExit(f"{target} exists with different content; refusing to overwrite")
            target.write_text(text, encoding="utf-8", newline="\n")

    if not dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.json").write_text(
            json.dumps(index, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return {"written": written, "refused": refused, "out_dir": out_dir.as_posix()}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--store", default="system_runs",
                        help="system store root (default: system_runs)")
    parser.add_argument("--out", default=None,
                        help=f"output directory (default: <store>/{OUT_DIR_REL.as_posix()})")
    parser.add_argument("--case", action="append", default=None,
                        help="restrict to <experiment>/<case> (repeatable)")
    parser.add_argument("--dry-run", action="store_true",
                        help="validate and report, write nothing")
    args = parser.parse_args(list(argv) if argv is not None else None)

    store = Path(args.store)
    out_dir = Path(args.out) if args.out else store / OUT_DIR_REL
    cases = _solved_cases(store)
    if args.case:
        wanted = {c.strip("/") for c in args.case}
        cases = [(k, p) for k, p in cases if k in wanted]
        missing = wanted - {k for k, _ in cases}
        if missing:
            raise SystemExit(f"not a solved case in {store}: {sorted(missing)}")
    if not cases:
        raise SystemExit(f"no solved cases under {store}")

    result = build(store, out_dir, cases, dry_run=args.dry_run)
    for row in result["written"]:
        print(f"{row['case']:<64} {row['domain']:<34} {row['calibration_id']}  "
              f"{row['quality']:<15} band {row['band_hz'][0]:g}-{row['band_hz'][1]:g} Hz")
    for row in result["refused"]:
        print(f"REFUSED {row['case']} {row.get('domain') or ''}: {row['reason']}",
              file=sys.stderr)
    print(f"\n{len(result['written'])} record(s) admitted, {len(result['refused'])} refused; "
          f"{'dry run, nothing written' if args.dry_run else 'written to ' + result['out_dir']}")
    return 0 if result["written"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
