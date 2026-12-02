#!/usr/bin/env python
"""Reproducible, read-only replay of the Lane A channel-calibration demo (2026-11-30).

Run from the repository root::

    .venv\\Scripts\\python.exe docs\\evidence\\horn_woofer_system_2026-11-30\\replay_calibration.py

What it does
------------
1. reads ONE real solved two-channel case with the real reader
   (:func:`hornlab_search.system.boundarylab.bl_results.read_bl_headless_result`);
2. shows that ``combine`` refuses the raw pair (woofer ``V_rms`` vs horn
   ``normal_velocity_mps``) and why;
3. builds a driver-informed :class:`~hornlab_search.system.calibration.CalibrationRecord` from the
   installed horn's own solved response, using the voltage reference the artifact itself declares
   (no hand-supplied 2.83 V), with bounded complex interpolation from the horn grid to the BL grid;
4. proves the out-of-band refusal, applies the calibration to the in-band samples and prints the
   per-sample on-axis summed magnitude and phase plus every declared assumption.

It never solves, meshes, writes to the case directory or touches the GPU: every input is opened
read-only, the case manifest is re-hashed at the end to prove nothing changed, and without
``--write-records`` the only write is to stdout.

``--write-records DIR`` (optional)
----------------------------------
Writes one ``CalibrationRecord.to_dict()`` JSON per observation domain of that case - the script's
own polar domain plus every ``point_probe`` domain - plus ``index.json`` mapping
``domain -> {calibration_id, file}``. Each record carries that domain's identity (``domain_id``,
project/solve ids, ``source_geometry_hash``) and the same band/grid/transfer, so
:func:`~hornlab_search.system.calibration.validate_calibration` accepts it for its own domain and
refuses it for another. The default run (no flag) writes nothing and prints the block below.

Exit codes
----------
0   success (the demo ran and every expected refusal happened)
1   unexpected exception (traceback on stderr)
2   a required input is missing in this checkout (path named on stderr)
3   an expected refusal did not happen, or a value the demo relies on is absent/inconsistent

Determinism
-----------
All inputs are fixed paths and the record is built from bytes on disk; the only arithmetic is
float64 numpy on the same grid, so two runs print identical bytes. Numbers are printed at a fixed
precision (1e-2 dB, 1e-2 deg, 1e-3 for a transfer magnitude) - that precision is presentation, not
an uncertainty claim, and it is far coarser than the float64 values it formats.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from hornlab_search.compare.hornfab_side import accel_to_canonical  # noqa: E402
from hornlab_search.constants import REF_P  # noqa: E402
from hornlab_search.driver import CompressionDriver, drive  # noqa: E402
from hornlab_search.metrics.loudness import throat_area_m2  # noqa: E402
from hornlab_search.solve.cache import load_response  # noqa: E402
from hornlab_search.system import calibration as CAL  # noqa: E402
from hornlab_search.system import combine as COMB  # noqa: E402
from hornlab_search.system import contracts as C  # noqa: E402
from hornlab_search.system.boundarylab import bl_results as R  # noqa: E402

# --------------------------------------------------------------------------- fixed inputs
CASE_REL = Path("system_runs/system/hf_overhang_2026-11-22/20261122T212531Z-assembly-21700-98b4310e")
CASE = REPO_ROOT / CASE_REL
HORN_REL = Path("runs/20261118T200653Z-screen-31495a/designs/9e02db06ecc3/response.npz")
HORN = REPO_ROOT / HORN_REL
DOMAIN = "observation:horizontal-polar"

#: Validity band: the installed horn solve's own in-band coverage. The BL axis has 21 samples from
#: 400 Hz to 2500 Hz; every sample outside this band is REFUSED, never extrapolated.
BAND_HZ = (500.0, 2300.0)

#: Drive voltage for ``drive()``. The record itself is normalised to 1 V RMS; 2.83 V is only the
#: traditional display reference kept in ``assumptions["display_reference_v"]``.
DRIVE_VOLTS_RMS = 2.83

#: Interpolation mode for horn grid (12 points) -> BL grid (21 points). Linear in log10(f) for the
#: real and imaginary parts, bounded by the record grid; see
#: :data:`hornlab_search.system.calibration.INTERPOLATION_AXIS`.
INTERPOLATION = "bounded_linear_complex"

# --------------------------------------------------------------------------- demonstration driver
# DEMONSTRATION INPUT ONLY -- NOT MANUFACTURER EVIDENCE.
# These numbers exist so the conversion pipeline can be exercised end to end. They are not a real
# compression driver's Thiele/Small parameters, they are not a datasheet transcription, and they
# must never be quoted as one. A genuine DRIVER_INFORMED record needs a complete 1-inch
# compression-driver model (re_ohm, sd_cm2, mmd_g, fs_hz, qms, bl_tm or qes); no such file exists in
# this repository (the catalog entries for 1-inch HF drivers publish at most Re).
DRIVER_ID = "SYNTHETIC-DEMO-1IN (demonstration input, not manufacturer evidence)"
DRIVER_RE_OHM = 6.0
DRIVER_SD_CM2 = 44.0
DRIVER_MMD_G = 2.5
DRIVER_FS_HZ = 500.0
DRIVER_QMS = 4.0
DRIVER_BL_TM = 16.0


class Refusal(RuntimeError):
    """A required input is absent, or a value the demo relies on cannot be proved."""


def _driver() -> CompressionDriver:
    return CompressionDriver.from_dict({
        "name": DRIVER_ID,
        "re_ohm": DRIVER_RE_OHM,
        "sd_cm2": DRIVER_SD_CM2,
        "mmd_g": DRIVER_MMD_G,
        "fs_hz": DRIVER_FS_HZ,
        "qms": DRIVER_QMS,
        "bl_tm": DRIVER_BL_TM,
    })


def _head(title: str) -> None:
    print()
    print("=" * 78)
    print(title)
    print("=" * 78)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _resolve(case_dir: str | Path) -> tuple[Path, Path]:
    """``(case_root, run_dir)`` for a case directory or its ``run/`` directory."""
    root = Path(case_dir)
    if (root / "run" / "manifest.json").is_file():
        return root, root / "run"
    if (root / "manifest.json").is_file():
        return root.parent, root
    raise Refusal(f"not a Boundary Lab case directory (no run/manifest.json): {root}")


def _require_inputs(case_dir: Path, run_dir: Path) -> None:
    missing = [path for path in (case_dir, run_dir, HORN) if not path.exists()]
    if missing:
        raise Refusal(
            "missing input(s) in this checkout: "
            + ", ".join(
                str(p.relative_to(REPO_ROOT)) if p.is_relative_to(REPO_ROOT) else str(p)
                for p in missing)
            + ". These artefacts are untracked working-tree data (a solved Boundary Lab case and "
              "the installed horn's saved solve); the replay is read-only and cannot regenerate "
              "them without a solve, which this script never performs.")


def _record_provenance() -> dict[str, Any]:
    """The declared provenance/assumptions of the demonstration record (one source of truth)."""
    return {
        "impedance_provenance": "standalone_isolated_horn",
        "interpolation": INTERPOLATION,
        "driver_model": DRIVER_ID,
        "driver_model_provenance": "demonstration constants in this script; not a datasheet "
                                   "transcription and not manufacturer evidence",
        "assumptions": {
            "standalone_horn_impedance": (
                "the isolated-horn throat impedance is applied to the installed horn field; "
                "baffle, cabinet and woofer coupling are not captured"),
            "interpolation": (
                "linear in log10(f) over the horn grid, bounded, applied once; no extrapolation"),
            "validity_band": (
                "the installed horn solve's in-band coverage; BL samples outside it are refused"),
        },
    }


class PreparedCase:
    """Everything one ``build_record`` call needs and produces, for the replay's print block.

    A plain class (no ``@dataclass``) so the module can also be loaded with
    ``importlib.util.spec_from_file_location`` without a ``sys.modules`` entry - the way a consumer
    outside this script imports :func:`build_record`.
    """

    __slots__ = ("case_dir", "run_dir", "domain_id", "result", "response", "horn",
                 "drive_result", "record", "raw_refusal", "provenance")

    def __init__(self, *, case_dir: Path, run_dir: Path, domain_id: str,
                 result: R.BLHeadlessResult, response: C.SystemResponse, horn: Any,
                 drive_result: Mapping[str, Any], record: CAL.CalibrationRecord,
                 raw_refusal: str, provenance: Mapping[str, Any]) -> None:
        self.case_dir = case_dir
        self.run_dir = run_dir
        self.domain_id = domain_id
        self.result = result
        self.response = response
        self.horn = horn
        self.drive_result = drive_result
        self.record = record
        self.raw_refusal = raw_refusal
        self.provenance = provenance


def _prepare(case_dir: str | Path, domain_id: str, *, probe_index: int | None = None,
             result: R.BLHeadlessResult | None = None) -> PreparedCase:
    """Read one case + its horn solve and build that domain's calibration record.

    ``probe_index`` optionally pins the observation column the demo reports on for a multi-point
    domain; it is recorded in the assumptions (and therefore in ``calibration_id``) only when given,
    so the default replay's record is unchanged.
    """
    root, run_dir = _resolve(case_dir)
    _require_inputs(root, run_dir)
    if result is None:
        result = R.read_bl_headless_result(run_dir)
    if domain_id not in result.observation_sets:
        raise Refusal(f"domain {domain_id!r} is not declared by {run_dir}; available: "
                      f"{', '.join(result.domain_ids())}")
    observation = result.observation_sets[domain_id]
    if probe_index is not None:
        if not 0 <= int(probe_index) < observation.count:
            raise Refusal(f"probe_index {probe_index!r} is outside domain {domain_id!r} "
                          f"({observation.count} observation(s))")

    response = R.to_system_response(result, domain_id, fidelity="INSTALLED_EXTERIOR_BEM")
    raw_bank = {name: np.ones(result.frequencies_hz.size) for name in response.excitation_names}
    raw_levels = {name: 1.0 for name in response.excitation_names}
    try:
        COMB.combine(response, raw_bank, raw_levels)
    except C.IncompatibleBasis as exc:
        raw_refusal = str(exc)
    else:
        raise Refusal("the uncalibrated mixed-unit pair summed; that contradicts the contract")
    if "per_input" not in raw_refusal:
        raise Refusal(f"unexpected refusal reason {raw_refusal!r}")

    if result.data_quality["transducer_reference_voltage_v_status"] != "consistent":
        raise Refusal("the artifact does not declare one consistent voltage reference "
                      f"(status {result.data_quality['transducer_reference_voltage_v_status']!r})")

    horn = load_response(HORN)
    horn_freqs = np.asarray(horn.freqs_hz, dtype=float)
    if horn.z_throat is None or throat_area_m2(horn) <= 0.0:
        raise Refusal("the horn solve has no usable throat impedance/area")

    out = drive(_driver(), horn, volts_rms=DRIVE_VOLTS_RMS,
                ref_distance_m=float((horn.meta or {}).get("distance_m", 1.0)))
    provenance = _record_provenance()
    if probe_index is not None:
        provenance = {**provenance,
                      "assumptions": {**provenance["assumptions"],
                                      "probe_index": int(probe_index)}}
    identities = {
        "case_id": root.name,
        "project_id": result.provenance.project_sha256,
        "solve_id": result.provenance.manifest_sha256,
        "source_geometry_hash": result.provenance.source_geometry_hash,
        "domain_id": domain_id,
    }
    try:
        record = CAL.driver_informed_record(
            drive_result=out,
            frequencies_hz=horn_freqs,
            driver_id=DRIVER_ID,
            response=response,
            validity_band_hz=BAND_HZ,
            provenance=provenance,
            identities=identities,
        )
    except (C.DataQualityError, C.IncompatibleBasis, C.PhaseUnavailable) as exc:
        raise Refusal(f"the calibration record could not be built: {exc}") from None
    return PreparedCase(case_dir=root, run_dir=run_dir, domain_id=domain_id, result=result,
                        response=response, horn=horn, drive_result=out, record=record,
                        raw_refusal=raw_refusal, provenance=provenance)


def build_record(case_dir: str | Path, domain_id: str, *,
                 probe_index: int | None = None) -> CAL.CalibrationRecord:
    """Build THE calibration record for ``domain_id`` of the case at ``case_dir``.

    Single entry point for every consumer (this replay, Lane C's crossover reports): it reads the
    case with the real reader, converts the installed horn field to Pa/V RMS through
    ``driver.compression.drive`` using the artifact-declared voltage reference, and returns a
    :class:`~hornlab_search.system.calibration.CalibrationRecord` whose identities carry
    ``domain_id``, the project/solve ids and the source-geometry hash of that case.

    ``case_dir`` may be the case directory (containing ``run/``) or its ``run/`` directory.
    ``probe_index`` optionally pins the observation column for a multi-point domain; it is recorded
    in ``assumptions`` (changing ``calibration_id``) only when supplied.
    """
    return _prepare(case_dir, domain_id, probe_index=probe_index).record


def _in_band(response: C.SystemResponse) -> tuple[C.SystemResponse, np.ndarray]:
    """The *frequency* rows of ``response`` inside :data:`BAND_HZ` (observations unchanged).

    Only the frequency axis is subset: the observation columns (and their declared directions) are
    the domain's, and the replay never reorders or drops an observation.
    """
    frequencies = np.asarray(response.frequencies_hz, dtype=float)
    keep = np.flatnonzero((frequencies >= BAND_HZ[0]) & (frequencies <= BAND_HZ[1]))
    sub = C.SystemResponse(
        frequencies_hz=frequencies[keep],
        excitation_names=response.excitation_names,
        p_by_excitation={name: response.p_by_excitation[name][keep]
                         for name in response.excitation_names},
        excitation_bases=dict(response.excitation_bases),
        p_total=None,
        magnitude_screen=None,
        observation_directions=response.observation_directions,
        observation_angles_deg=response.observation_angles_deg,
        fidelity=response.fidelity,
        physics_provenance=dict(response.physics_provenance),
        data_quality=dict(response.data_quality),
    )
    return sub, keep


def _write_records(case_dir: str | Path, out_dir: str | Path,
                   domains: Sequence[str] | None = None) -> dict[str, Any]:
    """Write one ``CalibrationRecord.to_dict()`` JSON per domain plus ``index.json``.

    Domains default to the polar domain plus every ``point_probe`` domain of the case. Each record
    is validated against its own domain's in-band response before it is written (a refusal here is
    a bug, not a result), and one cross-domain refusal is checked so a record cannot silently apply
    elsewhere.
    """
    root, run_dir = _resolve(case_dir)
    result = R.read_bl_headless_result(run_dir)
    if domains is None:
        domains = [DOMAIN] + [domain for domain in result.domain_ids()
                              if result.observation_sets[domain].kind == "point_probe"]
    prepared = {domain: _prepare(root, domain, result=result) for domain in domains}

    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)
    index: dict[str, Any] = {"case_dir": str(root), "records": {}}
    for domain, item in prepared.items():
        sub, _ = _in_band(item.response)
        CAL.validate_calibration(sub, item.record)                    # accepts its own domain
        calibration_id = CAL.calibration_id(item.record)
        name = re.sub(r"[^0-9A-Za-z]+", "_", domain).strip("_") + ".json"
        payload = dict(item.record.to_dict())
        (target / name).write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        index["records"][domain] = {"calibration_id": calibration_id, "file": name}

    first = next(iter(prepared))
    other = next(domain for domain in prepared if domain != first)
    other_sub, _ = _in_band(prepared[other].response)
    try:
        CAL.validate_calibration(other_sub, prepared[first].record)
    except C.IncompatibleBasis:
        pass
    else:
        raise Refusal(f"a record for {first!r} was accepted for {other!r}; identities are not "
                      "domain-specific")

    (target / "index.json").write_text(
        json.dumps(index, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return index


def _format_report(  # noqa: PLR0913 - one reporting block, kept explicit for a verbatim paste
    *,
    result: R.BLHeadlessResult,
    horn: Any,
    record: CAL.CalibrationRecord,
    calibration_id: str,
    refused_hz: Sequence[float],
    freqs: np.ndarray,
    horn_db: np.ndarray,
    woofer_db: np.ndarray,
    total: np.ndarray,
    axis: int,
    axis_point: Sequence[float],
    raw_refusal: str,
) -> None:
    meta = dict(horn.meta or {})
    _head("1. Boundary Lab result (real reader, read-only)")
    print(f"case_dir                 {CASE_REL.as_posix()}")
    print(f"run_dir                  {(CASE_REL / 'run').as_posix()}")
    print(f"status                   {result.provenance.status}")
    print(f"solve_kind               {result.provenance.solve_kind}")
    print(f"backend                  {result.provenance.backend_id}")
    print(f"quality                  {result.data_quality['quality']}")
    print(f"frequencies_hz           {result.frequencies_hz.size} samples "
          f"{result.frequencies_hz[0]:g}..{result.frequencies_hz[-1]:g} Hz")
    print(f"excitations              {', '.join(result.excitation_ids)}")
    for name in result.excitation_ids:
        print(f"per_input[{name}]"
              f"{' ' * max(1, 17 - len(name))}{result.data_quality['per_input_by_excitation'][name]}")
    print(f"source_geometry_hash     {result.provenance.source_geometry_hash}")
    print(f"transducer_reference_v   "
          f"{result.data_quality['transducer_reference_voltage_v']!r} "
          f"(status {result.data_quality['transducer_reference_voltage_v_status']!r}, "
          f"source {result.data_quality['transducer_reference_voltage_v_source']!r})")
    print(f"domains                  {', '.join(result.domain_ids())}")

    _head("2. The uncalibrated pair is refused (one reason only)")
    print(raw_refusal)

    _head("3. Horn provenance (installed horn's own saved solve)")
    print(f"file                     {HORN_REL.as_posix()}")
    print(f"frequencies_hz           {np.asarray(horn.freqs_hz).size} samples "
          f"{np.asarray(horn.freqs_hz)[0]:g}..{np.asarray(horn.freqs_hz)[-1]:g} Hz")
    print(f"distance_m               {meta.get('distance_m')}")
    print(f"quadrants                {meta.get('quadrants')}")
    print(f"z_throat_convention      {meta.get('z_throat_convention')}")
    print(f"tag_areas_m2             {meta.get('physical_tag_areas_m2')}")
    print(f"throat_area_m2 (tag 2)   {throat_area_m2(horn):.12g}")
    print(f"complex fields           p_h={horn.p_h is not None} p_v={horn.p_v is not None} "
          f"z_throat={horn.z_throat is not None}")

    _head("4. Driver model (DEMONSTRATION ONLY -- not manufacturer evidence)")
    print(f"driver_id                {DRIVER_ID}")
    print(f"re_ohm                   {DRIVER_RE_OHM}")
    print(f"sd_cm2                   {DRIVER_SD_CM2}")
    print(f"mmd_g                    {DRIVER_MMD_G}")
    print(f"fs_hz                    {DRIVER_FS_HZ}")
    print(f"qms                      {DRIVER_QMS}")
    print(f"bl_tm                    {DRIVER_BL_TM}")
    print("note                     These constants are a declared demonstration input. A genuine")
    print("                         DRIVER_INFORMED record needs a datasheet-backed 1-inch")
    print("                         compression-driver model; none exists in this repository.")

    _head("5. Calibration record")
    print(f"calibration_id           {calibration_id}")
    print(f"kind                     {record.kind}")
    print(f"quality                  {record.quality}")
    print(f"interpolation            {record.interpolation} "
          f"(axis {CAL.INTERPOLATION_AXIS})")
    print(f"validity_band_hz         [{record.validity_band_hz[0]:g}, "
          f"{record.validity_band_hz[1]:g}]")
    print(f"reference_v_rms          {record.reference_v_rms!r} (unit volt)")
    print(f"polarity                 {record.polarity:+d}")
    print(f"time_convention          {record.time_convention}")
    for key in sorted(record.identities):
        print(f"identity[{key}]"
              f"{' ' * max(1, 14 - len(key))}{record.identities[key]}")
    for name in result.excitation_ids:
        channel = record.channels[name]
        magnitude = np.hypot(channel["transfer_re"], channel["transfer_im"])
        print(f"channel[{name}]"
              f"{' ' * max(1, 18 - len(name))}"
              f"{channel['input_unit']} -> {channel['target_per_input']} "
              f"|T| {magnitude.min():.6g}..{magnitude.max():.6g} "
              f"({len(channel['freq_hz'])} samples)")
    print("assumptions:")
    for key in sorted(record.assumptions):
        print(f"  {key} = {record.assumptions[key]}")

    _head("6. Refused samples (no extrapolation)")
    print(f"validity band            [{BAND_HZ[0]:g}, {BAND_HZ[1]:g}] Hz")
    print(f"refused frequencies_hz   "
          f"{', '.join(f'{value:g}' for value in refused_hz)}")

    _head(f"7. Calibrated in-band sum on axis at "
          f"[{axis_point[0]:g}, {axis_point[1]:g}, {axis_point[2]:g}] m (observation {axis})")
    print("freq_hz  horn_dB_re_1Pa  woofer_dB_re_1Pa  sum_dB_re_1Pa  sum_phase_deg  "
          "sum_SPL_dB_re_20uPa")
    for index, frequency in enumerate(freqs):
        phase = float(np.degrees(np.angle(total[index])))
        if phase <= -180.0:
            phase += 360.0
        print(f"{frequency:7.1f}  {horn_db[index]:14.2f}  {woofer_db[index]:16.2f}  "
              f"{20.0 * np.log10(abs(total[index]) + 1e-300):13.2f}  {phase:13.2f}  "
              f"{20.0 * np.log10(abs(total[index]) / REF_P + 1e-300):17.2f}")


def main(argv: Sequence[str] = ()) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only replay of the Lane A channel-calibration demo (no solve).")
    parser.add_argument(
        "--write-records", metavar="DIR", default=None,
        help="write one CalibrationRecord JSON per observation domain (polar + probes) plus "
             "index.json into DIR; nothing is written without this flag")
    args = parser.parse_args(list(argv))

    try:
        prepared = _prepare(CASE, DOMAIN)
    except Refusal as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    except (C.DataQualityError, C.IncompatibleBasis, C.PhaseUnavailable) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 3

    result = prepared.result
    response = prepared.response
    horn = prepared.horn
    record = prepared.record
    manifest = prepared.run_dir / "manifest.json"
    manifest_before = _sha256(manifest)

    # ------------------------------------------------------------------ refusals + apply
    blocked = [float(f) for f in result.frequencies_hz
               if f < BAND_HZ[0] or f > BAND_HZ[1]]
    try:
        CAL.apply_calibration(response, record)
    except C.DataQualityError as exc:
        if "OUT_OF_BAND" not in str(exc) or not blocked:
            print(f"REFUSED: unexpected apply refusal {exc!r}", file=sys.stderr)
            return 3
    else:
        print("REFUSED: the full-band response was calibrated instead of refusing the "
              "out-of-band samples", file=sys.stderr)
        return 3

    sub, keep = _in_band(response)
    calibrated = CAL.apply_calibration(sub, record)
    bank = {name: np.ones(keep.size) for name in calibrated.excitation_names}
    total = COMB.combine(calibrated, bank,
                         {name: 1.0 for name in calibrated.excitation_names}).p_total
    if total is None:
        print("REFUSED: combine produced no total after calibration", file=sys.stderr)
        return 3

    points = result.observation_sets[DOMAIN].points_m
    axis = int(np.argmax(points[:, 2]))
    axis_point = points[axis]
    horn_column = calibrated.p_by_excitation["excitation:horn"][:, axis]
    woofer_name = next(name for name in calibrated.excitation_names
                       if calibrated.excitation_bases[name].per_input == "V_rms"
                       and name != "excitation:horn")
    woofer_column = calibrated.p_by_excitation[woofer_name][:, axis]

    _format_report(
        result=result,
        horn=horn,
        record=record,
        calibration_id=CAL.calibration_id(record),
        refused_hz=blocked,
        freqs=np.asarray(calibrated.frequencies_hz, dtype=float),
        horn_db=20.0 * np.log10(np.abs(horn_column) + 1e-300),
        woofer_db=20.0 * np.log10(np.abs(woofer_column) + 1e-300),
        total=np.asarray(total[:, axis], dtype=np.complex128),
        axis=axis,
        axis_point=axis_point,
        raw_refusal=prepared.raw_refusal,
    )

    _head("8. Read-only check")
    manifest_after = _sha256(manifest)
    print(f"case manifest.json sha256 unchanged   {manifest_after == manifest_before}")
    print(f"case manifest.json sha256             {manifest_after}")
    if manifest_after != manifest_before:
        print("REFUSED: the case directory changed during the replay", file=sys.stderr)
        return 3
    print("replay done: no solve, no mesh, no GPU, no write into the case directory")

    if args.write_records is not None:
        try:
            index = _write_records(CASE, args.write_records)
        except Refusal as exc:
            print(f"REFUSED: {exc}", file=sys.stderr)
            return 3
        _head(f"9. Records written to {Path(args.write_records).as_posix()}")
        for domain in sorted(index["records"]):
            entry = index["records"][domain]
            print(f"{domain}{' ' * max(1, 40 - len(domain))}"
                  f"{entry['calibration_id']}  {entry['file']}")
        print(f"index.json{' ' * 30}{len(index['records'])} records")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
