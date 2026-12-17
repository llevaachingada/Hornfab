"""Phase-correct channel calibration adapter (Stage: horn + woofer, 2026-11-30).

Why this module exists
----------------------
Two independent channels arrive in *different* per-input bases:

* an installed horn field is ``Pa`` per ``1 m/s`` normal velocity (``contracts.SourceBasis``
  ``per_input="normal_velocity_mps"``), and
* an installed woofer field is ``Pa`` per voltage (``per_input="V_rms"``; Boundary Lab drives
  the voltage port at :data:`BL_DEFAULT_REFERENCE_V` = 2.83 V RMS by default and records it as
  ``diagnostics.transducer_reference_voltage_v``, so the literal ``"V_rms"`` alone does not tell
  you whether the basis is per 2.83 V or per 1 V).

:func:`hornlab_search.system.combine.combine` refuses to sum those bases, correctly. This module
is the only supported route by which such a pair becomes *physically comparable*: an explicit,
validated :class:`CalibrationRecord` converts every channel to one declared per-input unit, and
:func:`apply_calibration` returns a **new** :class:`contracts.SystemResponse` with new
``SystemResponse`` arrays and provenance. The uncalibrated refusal stays exactly as it was.

What a record may not do
------------------------
* It may not impute phase. A channel without a complex transfer is refused with
  :class:`contracts.PhaseUnavailable` (token ``MAGNITUDE_ONLY / PHASE_ALIGNMENT_UNAVAILABLE``).
* It may not rescale across a frequency grid it does not cover: ``interpolation="exact"`` needs
  the identical grid; ``interpolation="bounded_linear_complex"`` interpolates **once** inside the
  record's own grid (linear in ``log10(f)`` for the real and imaginary parts, the axis recorded in
  :data:`INTERPOLATION_AXIS`) and refuses any target outside the declared validity band or outside
  the record grid. No extrapolation, ever.
* It may not hide its reference: :attr:`CalibrationRecord.reference_v_rms` must be exactly
  ``1.0`` (unit volt). A 2.83 V display reference is *metadata* carried in
  ``assumptions["display_reference_v"]``; it is not baked into a "per volt" claim.

The one arithmetic rule
-----------------------
``p_out[n] = p_stored[n] * T_n`` with no other factor. In particular no propagation/spatial phase
(``exp(-jkr)``) is applied here: the imported fields already carry the spatial phase, and the
phase-once rule of ``combine`` applies here too. ``polarity`` declares the sign convention that
the transfer array already encodes; it is validated, not multiplied in a second time.

Driver-informed bridge
----------------------
:func:`driver_informed_record` uses :func:`hornlab_search.driver.compression.drive` exactly once::

    H_horn [Pa / (m/s)] * (throat_velocity_mps_complex / volts_rms) [ (m/s) / V ] -> Pa / V

``drive()`` returns ``throat_velocity_mps_complex`` in ``exp(+j omega t)`` (its throat impedance
is ``conj(z_throat)`` of the stored ``exp(-i omega t)`` specific impedance scaled by ``rho*c/A``),
which is the canonical system convention, so no second conversion or conjugation is allowed.

Applying a **standalone** (isolated-horn) throat impedance to an **installed** horn field is an
APPROXIMATION: baffle/cabinet loading is not captured. Such a record is labelled
``quality="APPROXIMATION"`` and carries the caveat in ``assumptions``.

Scenarios (2026-12-01 correction, additive)
-------------------------------------------
:attr:`CalibrationRecord.scenario` is a **separate** field (never a rewrite of ``kind`` or
``quality``) naming one explicit, user-visible calibration scenario:

``RAW``
    the uncalibrated state: mixed per-input basis, no sum. It is never a record; a coherent sum
    of raw fields is refused (:func:`require_scenario_sum`, token ``CALIBRATION_SCENARIO_NO_SUM``).
``GEOMETRY_NORMALIZED``
    geometry/unit-normalized sandbox: one **declared complex constant coefficient** per channel,
    relative comparisons only, never an absolute SPL.
``SYNTHETIC_DRIVER_SCENARIO``
    conditional relative prediction from a synthetic driver model (the 2026-11-30 demo state).
``REAL_DRIVER_INFORMED``
    a really measured/identified complex driver transfer, or a documented physical model; levels
    are per 1 V RMS, never per watt.
``MEASURED_VALIDATED``
    only with actual validation evidence (``provenance["validation"]``), ``quality="MEASURED"``.

``None`` keeps every pre-existing record byte-identical (``to_dict()`` omits the key, so
:func:`calibration_id` does not move); :func:`scenario_of` reports such a record as
``UNSPECIFIED`` and the emitted level policy stays relative-only. See :data:`SCENARIO_SPECS`.

A caller that wants to say "conditional on this scenario envelope" instead of "stable" uses
:func:`scenario_sensitivity`: it perturbs the uncertain channel transfer inside a declared,
physically bounded gain/delay envelope and returns per-band spreads, never an absolute SPL.
:func:`require_installed_asset_matches` refuses to apply a standalone horn impedance to an
installed asset whose declared physical identity does not match the source horn.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from hornlab_search.system import contracts as C

__all__ = [
    "CALIBRATION_DOMAIN",
    "CALIBRATION_KINDS",
    "CALIBRATION_QUALITIES",
    "CALIBRATION_SCENARIOS",
    "RECORD_SCENARIOS",
    "SCENARIO_UNSPECIFIED",
    "SCENARIO_SPECS",
    "SPL_POLICIES",
    "DRIVER_TRANSFER_SOURCES",
    "DEFAULT_GAIN_ENVELOPE_DB",
    "DEFAULT_DELAY_ENVELOPE_MS",
    "INSTALLED_ASSET_TOKEN",
    "INSTALLED_ASSET_UNVERIFIED_TOKEN",
    "TERMINAL_PRODUCER_COMMIT_FIELD",
    "COUPLED_SOLVE_KINDS",
    "TERMINAL_TOKEN_NOT_RECORD",
    "TERMINAL_TOKEN_MIXED_PER_INPUT",
    "TERMINAL_TOKEN_NOT_COUPLED",
    "TERMINAL_TOKEN_CONVERSION_MISSING",
    "TERMINAL_TOKEN_CONVERSION_MISMATCH",
    "TERMINAL_TOKEN_MANIFEST_MISSING",
    "TERMINAL_TOKEN_COMMIT_MISSING",
    "TERMINAL_TOKEN_COMMIT_INVALID",
    "TERMINAL_TOKEN_DOUBLE_CONVERSION",
    "TERMINAL_TOKEN_MANIFEST_UNREADABLE",
    "TERMINAL_TOKEN_MANIFEST_DIGEST_MISMATCH",
    "producer_manifest_evidence",
    "require_coupled_all_vrms_terminal",
    "INTERPOLATION_MODES",
    "INTERPOLATION_AXIS",
    "CALIBRATION_TARGETS",
    "BL_DEFAULT_REFERENCE_V",
    "PHASE_REFUSAL",
    "CalibrationRecord",
    "ScenarioSpec",
    "ScenarioEnvelope",
    "calibration_id",
    "validate_calibration",
    "apply_calibration",
    "driver_informed_record",
    "scenario_spec",
    "scenario_of",
    "spl_policy_for",
    "require_scenario_sum",
    "check_scenario",
    "unit_normalized_record",
    "installed_asset_identity",
    "require_installed_asset_matches",
    "scenario_sensitivity",
]

#: Domain separator for :func:`calibration_id` (never a horn score/physics id).
CALIBRATION_DOMAIN = "system.calibration_v1"

CALIBRATION_KINDS: tuple[str, ...] = ("driver_informed", "user_complex")
CALIBRATION_QUALITIES: tuple[str, ...] = ("DRIVER_INFORMED", "APPROXIMATION", "MEASURED")
INTERPOLATION_MODES: tuple[str, ...] = ("exact", "bounded_linear_complex")
#: ``bounded_linear_complex`` interpolates the real/imag parts linearly in ``log10(f)``.
INTERPOLATION_AXIS = "log10_hz"
CALIBRATION_TARGETS: tuple[str, ...] = ("V_rms", "normal_velocity_mps")

#: Explicit, user-visible calibration scenarios (the 2026-12-01 correction vocabulary).
#: ``RAW`` is the *uncalibrated* state and is therefore never a record scenario.
CALIBRATION_SCENARIOS: tuple[str, ...] = (
    "RAW",
    "GEOMETRY_NORMALIZED",
    "SYNTHETIC_DRIVER_SCENARIO",
    "REAL_DRIVER_INFORMED",
    "MEASURED_VALIDATED",
)
#: Scenarios a :class:`CalibrationRecord` may declare (everything except ``RAW``).
RECORD_SCENARIOS: tuple[str, ...] = CALIBRATION_SCENARIOS[1:]
#: Report token for a legacy record that predates the scenario vocabulary (``scenario is None``).
SCENARIO_UNSPECIFIED = "UNSPECIFIED"

#: How a scenario may express a level. Never inferred into a stronger policy.
SPL_POLICIES: tuple[str, ...] = (
    "NONE",                     # no coherent level at all (RAW)
    "RELATIVE_ONLY",            # relative dB only; absolute SPL is not claimed
    "PER_VOLT_NOT_PER_WATT",    # Pa per 1 V_rms from a real driver transfer; never per watt
    "PER_VOLT_VALIDATED",       # per 1 V_rms, validated against a declared measurement
)

#: Declared source of the complex driver transfer (``provenance["driver_transfer_source"]``).
DRIVER_TRANSFER_SOURCES: tuple[str, ...] = (
    "synthetic", "measured", "identified", "documented_physical_model",
)

#: Declared *default* sensitivity envelope (a declared assumption, not a measurement):
#: +/- 3 dB covers the observed standalone-vs-installed horn spread scale, and +/- 0.5 ms is the
#: coarse crossover delay grid of the 2026-11-30 study (144 deg at 800 Hz). Callers may narrow or
#: widen it, but must pass it explicitly when they want a different one.
DEFAULT_GAIN_ENVELOPE_DB: tuple[float, float] = (-3.0, 3.0)
DEFAULT_DELAY_ENVELOPE_MS: tuple[float, float] = (-0.5, 0.5)

#: Named refusal tokens for the installed-asset identity check.
INSTALLED_ASSET_TOKEN = "CALIBRATION_INSTALLED_ASSET_MISMATCH"
INSTALLED_ASSET_UNVERIFIED_TOKEN = "CALIBRATION_INSTALLED_ASSET_UNVERIFIED"

#: Evidence-gated all-``V_rms`` terminal path (B2, 2026-12-14).  The producer commit must be
#: written by the producer into its own result manifest, and that manifest must be the one the
#: result addresses by digest: :func:`producer_manifest_evidence` loads the retained artifact,
#: hashes its bytes and requires an exact match before the commit is read.  The reader's installed
#: revision (``boundarylab.bl_results.BL_INSTALL_COMMIT``) is a different fact about this machine
#: and is never substituted for it: a result whose manifest lacks the field is NOT ELIGIBLE.
TERMINAL_PRODUCER_COMMIT_FIELD = "producer_commit"
#: Solve kinds that carry the passive driver/cabinet/port network by construction.  Same two
#: literals as ``crossover_study.TERMINAL_SOLVE_KINDS``; restated here so this module stays free
#: of the study module (``tests/system/test_calibration.py`` pins the parity).
COUPLED_SOLVE_KINDS: tuple[str, ...] = ("coupled_bem_fem", "coupled_fem_bem_lem")
TERMINAL_TOKEN_NOT_RECORD = "CALIBRATION_TERMINAL_NOT_A_RECORD"
TERMINAL_TOKEN_MIXED_PER_INPUT = "CALIBRATION_TERMINAL_MIXED_PER_INPUT"
TERMINAL_TOKEN_NOT_COUPLED = "CALIBRATION_TERMINAL_NOT_COUPLED"
TERMINAL_TOKEN_CONVERSION_MISSING = "CALIBRATION_TERMINAL_UNIT_CONVERSION_MISSING"
TERMINAL_TOKEN_CONVERSION_MISMATCH = "CALIBRATION_TERMINAL_UNIT_CONVERSION_MISMATCH"
TERMINAL_TOKEN_MANIFEST_MISSING = "CALIBRATION_TERMINAL_PRODUCER_MANIFEST_MISSING"
TERMINAL_TOKEN_COMMIT_MISSING = "CALIBRATION_TERMINAL_PRODUCER_COMMIT_MISSING"
TERMINAL_TOKEN_COMMIT_INVALID = "CALIBRATION_TERMINAL_PRODUCER_COMMIT_INVALID"
TERMINAL_TOKEN_DOUBLE_CONVERSION = "CALIBRATION_TERMINAL_DOUBLE_CONVERSION"
TERMINAL_TOKEN_MANIFEST_UNREADABLE = "CALIBRATION_TERMINAL_PRODUCER_MANIFEST_UNREADABLE"
TERMINAL_TOKEN_MANIFEST_DIGEST_MISMATCH = (
    "CALIBRATION_TERMINAL_PRODUCER_MANIFEST_DIGEST_MISMATCH")

#: Artifact names a Boundary Lab result directory retains (``boundarylab.bl_results`` reads the
#: same two: ``root / "manifest.json"`` and ``root / "compiled-system.json"``).  A result block
#: addresses one of them with a sha256; the artifact is what carries the producer's own commit.
PRODUCER_MANIFEST_ARTIFACT = "manifest.json"
PRODUCER_COMPILED_SYSTEM_ARTIFACT = "compiled-system.json"

#: ``(kind, explicit path key, digest key, default name inside output_dir)``, in the order a
#: result block is asked for an address.  The manifest is preferred: it is where the producer
#: writes ``producer_commit``.  The compiled-system pair is used only when no manifest digest is
#: declared, so a result that retains only that artifact can still be audited.
_PRODUCER_ADDRESS_FIELDS: tuple[tuple[str, str, str, str], ...] = (
    ("manifest", "manifest_path", "manifest_sha256", PRODUCER_MANIFEST_ARTIFACT),
    ("compiled_system", "compiled_system_path", "compiled_system_sha256",
     PRODUCER_COMPILED_SYSTEM_ARTIFACT),
)


def _sha256_hex(value: Any) -> str | None:
    """Return ``value`` when it is a 64-hex sha256, else ``None`` (never a repaired digest)."""
    text = str(value or "").strip().lower()
    return text if len(text) == 64 and all(ch in "0123456789abcdef" for ch in text) else None


def _sha256_file(path: Path) -> str:
    """sha256 of the file's own bytes (the only thing a manifest digest may describe)."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _producer_artifact_address(
        bl_result: Mapping[str, Any]) -> tuple[str, Path, str] | None:
    """Where the result block says its retained producer artifact lives, and its digest."""
    for kind, path_key, digest_key, artifact_name in _PRODUCER_ADDRESS_FIELDS:
        declared = bl_result.get(digest_key)
        if declared is None or str(declared).strip() == "":
            continue
        explicit = bl_result.get(path_key)
        if isinstance(explicit, str) and explicit.strip():
            return kind, Path(explicit).expanduser(), str(declared).strip()
        output_dir = bl_result.get("output_dir")
        if isinstance(output_dir, str) and output_dir.strip():
            return kind, Path(output_dir).expanduser() / artifact_name, str(declared).strip()
        raise C.DataQualityError(
            f"{TERMINAL_TOKEN_MANIFEST_MISSING}: the result block declares {digest_key} but "
            f"neither {path_key!r} nor 'output_dir', so the retained {kind} artifact cannot be "
            "located; an unlocatable manifest is not evidence")
    return None


def producer_manifest_evidence(bl_result: Mapping[str, Any]) -> dict[str, Any]:
    """Bind a result's ``producer_commit`` to the bytes of the manifest that result addresses.

    This is the **only** admitted source of the producer's revision.  The block the response
    carries is a set of *addresses* (a path plus a sha256), never a claim: this function locates
    the retained manifest (or, when no manifest digest is declared, the retained compiled-system
    artifact), hashes its bytes, requires an exact match with the declared digest and reads
    ``producer_commit`` out of the loaded artifact.  A caller-supplied commit string has no route
    into this function at all, and the reader's installed revision is never consulted.

    Returns ``{"manifest_kind", "manifest_path", "manifest_sha256", "manifest",
    "producer_commit"}``.  Raises ``DataQualityError`` with a named token when the artifact is
    unaddressed (:data:`TERMINAL_TOKEN_MANIFEST_MISSING`), unreadable or not a JSON object
    (:data:`TERMINAL_TOKEN_MANIFEST_UNREADABLE`) or does not hash to the declared digest
    (:data:`TERMINAL_TOKEN_MANIFEST_DIGEST_MISMATCH`).  The returned ``producer_commit`` is only
    the raw field; :func:`require_coupled_all_vrms_terminal` checks that it is usable.
    """
    if not isinstance(bl_result, Mapping):
        raise C.DataQualityError(
            f"{TERMINAL_TOKEN_MANIFEST_MISSING}: expected the producer's result block, got "
            f"{type(bl_result).__name__}")
    address = _producer_artifact_address(bl_result)
    if address is None:
        raise C.DataQualityError(
            f"{TERMINAL_TOKEN_MANIFEST_MISSING}: the result block addresses no retained producer "
            "artifact (manifest_sha256 / compiled_system_sha256); the producer commit is a caller "
            "assertion, not evidence")
    kind, path, declared = address
    if not path.is_file():
        raise C.DataQualityError(
            f"{TERMINAL_TOKEN_MANIFEST_MISSING}: the addressed {kind} artifact {str(path)!r} is "
            "absent (or not a regular file); a result that does not retain its manifest cannot "
            "prove its producer commit")
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise C.DataQualityError(
            f"{TERMINAL_TOKEN_MANIFEST_UNREADABLE}: the addressed {kind} artifact {str(path)!r} "
            f"cannot be read ({exc.__class__.__name__}: {exc}); NOT ELIGIBLE") from exc
    actual = hashlib.sha256(raw).hexdigest()
    expected = _sha256_hex(declared)
    if expected is None or actual != expected:
        raise C.DataQualityError(
            f"{TERMINAL_TOKEN_MANIFEST_DIGEST_MISMATCH}: the addressed {kind} artifact "
            f"{str(path)!r} hashes to {actual!r}, not the declared {declared!r}; the manifest the "
            "response names is not the manifest it carries")
    try:
        manifest = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise C.DataQualityError(
            f"{TERMINAL_TOKEN_MANIFEST_UNREADABLE}: the addressed {kind} artifact {str(path)!r} "
            f"is not UTF-8 JSON ({exc.__class__.__name__}); NOT ELIGIBLE") from exc
    if not isinstance(manifest, Mapping):
        raise C.DataQualityError(
            f"{TERMINAL_TOKEN_MANIFEST_UNREADABLE}: the addressed {kind} artifact {str(path)!r} is "
            f"a JSON {type(manifest).__name__}, not an object; NOT ELIGIBLE")
    return {
        "manifest_kind": kind,
        "manifest_path": str(path),
        "manifest_sha256": actual,
        "manifest": manifest,
        "producer_commit": manifest.get(TERMINAL_PRODUCER_COMMIT_FIELD),
    }


#: Boundary Lab's default voltage-port drive (``src/blab/config.py:17``): a "V_rms" basis imported
#: without an explicit reference voltage is Pa per 2.83 V, not per 1 V.
BL_DEFAULT_REFERENCE_V = 2.83

#: Contract wording kept byte-exact (same token as ``combine.PHASE_REFUSAL``).
PHASE_REFUSAL = (
    "coherent calibration refused: MAGNITUDE_ONLY / PHASE_ALIGNMENT_UNAVAILABLE — "
    "a magnitude-only channel carries no complex transfer, so phase-sensitive calibration "
    "and any calibrated sum are refused"
)

#: Identity keys every record must declare (frozen interface).
IDENTITY_KEYS: tuple[str, ...] = (
    "case_id", "project_id", "solve_id", "source_geometry_hash", "domain_id",
)

#: Keys a Boundary Lab import uses to surface ``diagnostics.transducer_reference_voltage_v``
#: (``bl_results.read_bl_headless_result``). Read here so callers never re-parse the raw JSON.
_SURFACED_REFERENCE = "transducer_reference_voltage_v"
_SURFACED_REFERENCE_STATUS = "transducer_reference_voltage_v_status"
_SURFACED_REFERENCE_BY_FREQUENCY = "transducer_reference_voltage_v_by_frequency"


# --------------------------------------------------------------------------- helpers

def _canonical_number(value: Any, what: str) -> float:
    """A finite float rounded exactly like :func:`contracts.canonical_json` rounds it.

    Rounding here (not only inside the hash) is what makes the stored frequency grid survive a
    ``to_dict``/JSON/``from_dict`` round trip and still compare *exactly* with a response grid.
    """
    try:
        out = float(value)
    except (TypeError, ValueError):
        raise C.DataQualityError(f"{what} must be a number, got {value!r}") from None
    if not math.isfinite(out):
        raise C.DataQualityError(f"{what} must be finite, got {out!r}")
    return float(f"{out:.12g}")


def _canonical_frequencies(values: Any, what: str) -> tuple[float, ...]:
    try:
        raw = list(values)
    except TypeError:
        raise C.DataQualityError(f"{what} must be a sequence of frequencies") from None
    if not raw:
        raise C.DataQualityError(f"{what} must not be empty")
    grid = tuple(_canonical_number(v, f"{what} entry") for v in raw)
    if any(f <= 0.0 for f in grid):
        raise C.DataQualityError(f"{what} must be positive frequencies, got {grid}")
    if any(b <= a for a, b in zip(grid, grid[1:])):
        raise C.DataQualityError(f"{what} must be strictly increasing, got {grid}")
    return grid


def _transfer_arrays(channel: Mapping[str, Any], name: str) -> tuple[np.ndarray, np.ndarray]:
    re = channel.get("transfer_re")
    im = channel.get("transfer_im")
    if re is None or im is None:
        raise C.PhaseUnavailable(PHASE_REFUSAL)
    try:
        re_arr = np.asarray(list(re), dtype=np.float64)
        im_arr = np.asarray(list(im), dtype=np.float64)
    except (TypeError, ValueError):
        raise C.DataQualityError(
            f"channel {name!r} transfer_re/transfer_im must be numeric sequences") from None
    if re_arr.ndim != 1 or im_arr.ndim != 1 or re_arr.size != im_arr.size:
        raise C.DataQualityError(
            f"channel {name!r} transfer_re/transfer_im must be 1-D and equal length, "
            f"got {re_arr.shape} and {im_arr.shape}")
    if not (np.all(np.isfinite(re_arr)) and np.all(np.isfinite(im_arr))):
        raise C.DataQualityError(f"channel {name!r} transfer contains non-finite values")
    transfer = re_arr + 1j * im_arr
    if np.any(np.abs(transfer) == 0.0):
        index = int(np.flatnonzero(np.abs(transfer) == 0.0)[0])
        raise C.DataQualityError(
            f"channel {name!r} transfer magnitude is zero at sample {index} "
            f"({channel.get('freq_hz', [0.0])[index] if channel.get('freq_hz') else '?'} Hz); "
            "a zero transfer is a missing/phase-less sample, not a calibration")
    return re_arr, im_arr


def _channel_grid(channel: Mapping[str, Any], name: str,
                  record_grid: tuple[float, ...]) -> tuple[float, ...]:
    grid = _canonical_frequencies(channel.get("freq_hz"), f"channel {name!r} freq_hz")
    if grid != record_grid:
        raise C.DataQualityError(
            f"channel {name!r} frequency grid {grid} != record grid {record_grid}")
    return grid


def _channel_transfer(record: Any, name: str) -> np.ndarray:
    """The record's complex transfer for one channel (phase-bearing; never imputed)."""
    channels = dict(record.channels)
    if name not in channels:
        raise C.DataQualityError(
            f"CALIBRATION_CHANNEL_SET: record has no channel {name!r} "
            f"(channels {sorted(channels)})")
    channel = channels[name]
    re_arr, im_arr = _transfer_arrays(channel, name)
    grid = channel.get("freq_hz")
    if grid is not None and re_arr.size != len(tuple(grid)):
        raise C.DataQualityError(
            f"channel {name!r} has {re_arr.size} transfer samples for {len(tuple(grid))} "
            "frequencies")
    return re_arr + 1j * im_arr


def _response_grid(response: C.SystemResponse) -> tuple[float, ...]:
    return _canonical_frequencies(np.asarray(response.frequencies_hz, dtype=np.float64).tolist(),
                                  "SystemResponse frequencies_hz")


def _derived_identities(response: C.SystemResponse) -> dict[str, str]:
    """Identity facts the response itself declares (BL provenance), if any."""
    prov = dict(response.physics_provenance or {})
    out: dict[str, str] = {}
    bl = prov.get("bl_result")
    if isinstance(bl, Mapping):
        if bl.get("source_geometry_hash"):
            out["source_geometry_hash"] = str(bl["source_geometry_hash"])
        if bl.get("project_sha256"):
            out["project_id"] = str(bl["project_sha256"])
        if bl.get("manifest_sha256"):
            out["solve_id"] = str(bl["manifest_sha256"])
    domain = prov.get("domain")
    if isinstance(domain, Mapping) and domain.get("domain_id"):
        out["domain_id"] = str(domain["domain_id"])
    return out


def _refuse_identity(key: str, declared: str, actual: str) -> None:
    error = C.IncompatibleBasis if key in ("domain_id", "source_geometry_hash") else C.DataQualityError
    raise error(
        f"CALIBRATION_IDENTITY_MISMATCH: record {key} {declared!r} != response {key} {actual!r}; "
        "a calibration record applies only to the case/solve/domain it was built from")


def _convention_disagrees(declared: str) -> bool:
    """Whether a declared time-convention text is the *opposite* convention (or a peak basis).

    ``drive()`` labels its convention ``"exp(+j w t), rms"`` while
    :data:`contracts.TIME_CONVENTION` is ``"exp(+jomega_t)"``: the same convention written
    differently, so an exact string comparison would be wrong. What must never pass is the other
    sign (``exp(-j...)`` / ``exp(-i...)``) or an unstated peak basis.
    """
    text = str(declared or "").replace(" ", "").lower()
    if not text:
        return False
    if "-j" in text or "-i" in text:
        return True
    return "peak" in text and "rms" not in text


def _interp_transfer(transfer: np.ndarray, source_hz: tuple[float, ...],
                     target_hz: tuple[float, ...]) -> np.ndarray:
    """Linear-in-``log10(f)`` complex interpolation, bounded by ``source_hz`` (no extrapolation)."""
    if len(source_hz) == len(transfer) and target_hz == source_hz:
        return transfer.copy()
    x = np.log10(np.asarray(source_hz, dtype=np.float64))
    xi = np.log10(np.asarray(target_hz, dtype=np.float64))
    if xi.min() < x.min() or xi.max() > x.max():
        raise C.DataQualityError(
            f"CALIBRATION_EXTRAPOLATION: target grid [{xi.min():.6g}, {xi.max():.6g}] Hz is not "
            f"covered by the record grid [{source_hz[0]:g}, {source_hz[-1]:g}] Hz; "
            "bounded interpolation never extrapolates")
    real = np.interp(xi, x, np.real(transfer))
    imag = np.interp(xi, x, np.imag(transfer))
    return real + 1j * imag


# --------------------------------------------------------------------------- record

@dataclass(frozen=True)
class CalibrationRecord:
    """One validated channel-calibration record (frozen interface).

    ``channels[excitation]`` declares, per channel: ``input_unit`` (the per-input unit of the
    stored field this transfer rescales), ``output_unit`` (``"Pa"``, RMS), ``target_per_input``
    (the per-input unit the calibrated field is normalised to), ``freq_hz``/``transfer_re``/
    ``transfer_im`` (the complex transfer samples on exactly ``frequencies_hz``) and the optional
    ``delay_ms``/``gain_db`` assumptions that the transfer already contains.

    ``quality`` separates what is *measured* from what is *assumed*; ``assumptions`` must state
    every non-ideality (delay, gain, baffle, standalone impedance, interpolation).

    ``scenario`` is the additive, user-visible scenario label (:data:`CALIBRATION_SCENARIOS`);
    ``None`` means "legacy record, no scenario declared" and keeps the serialised payload - and
    therefore :func:`calibration_id` - byte-identical to a record written before the vocabulary
    existed. A declared scenario must be consistent with ``kind``/``quality`` and with its declared
    requirements (:func:`check_scenario`); it never replaces or renames ``quality``.
    """

    kind: str
    channels: Mapping[str, Mapping[str, Any]]
    frequencies_hz: tuple[float, ...]
    reference_v_rms: float
    polarity: int
    time_convention: str
    validity_band_hz: tuple[float, float]
    quality: str
    provenance: Mapping[str, Any]
    identities: Mapping[str, str]
    assumptions: Mapping[str, Any]
    interpolation: str = "exact"
    scenario: str | None = None

    def __post_init__(self) -> None:
        if self.kind not in CALIBRATION_KINDS:
            raise C.DataQualityError(
                f"calibration kind must be one of {CALIBRATION_KINDS}, got {self.kind!r}")
        if self.quality not in CALIBRATION_QUALITIES:
            raise C.DataQualityError(
                f"calibration quality must be one of {CALIBRATION_QUALITIES}, got {self.quality!r}")
        if self.interpolation not in INTERPOLATION_MODES:
            raise C.DataQualityError(
                f"interpolation must be one of {INTERPOLATION_MODES}, got {self.interpolation!r}")
        if self.time_convention != C.TIME_CONVENTION:
            raise C.IncompatibleBasis(
                f"calibration time_convention must be {C.TIME_CONVENTION!r}, "
                f"got {self.time_convention!r}")
        if self.polarity not in (1, -1) or isinstance(self.polarity, bool):
            raise C.DataQualityError(f"polarity must be +1 or -1, got {self.polarity!r}")
        reference = _canonical_number(self.reference_v_rms, "reference_v_rms")
        if reference <= 0.0:
            raise C.DataQualityError(f"reference_v_rms must be > 0, got {reference!r}")
        if reference != 1.0:
            raise C.DataQualityError(
                f"REFERENCE_NOT_UNIT: reference_v_rms must be 1.0 (unit volt; a 1 V_rms "
                f"normalisation), got {reference!r}. Divide a 2.83 V measurement by 2.83 and "
                "declare the display reference in assumptions instead of rescaling silently.")

        grid = _canonical_frequencies(self.frequencies_hz, "frequencies_hz")
        band = tuple(_canonical_number(v, "validity_band_hz entry") for v in self.validity_band_hz)
        if len(band) != 2 or not (0.0 < band[0] <= band[1]):
            raise C.DataQualityError(
                f"validity_band_hz must be (lo, hi) with 0 < lo <= hi, got {band!r}")
        if band[0] < grid[0] or band[1] > grid[-1]:
            raise C.DataQualityError(
                f"validity_band_hz {band!r} is not inside the record grid "
                f"[{grid[0]:g}, {grid[-1]:g}] Hz")

        identities = {str(k): str(v) for k, v in dict(self.identities).items()}
        missing = [key for key in IDENTITY_KEYS if not identities.get(key)]
        if missing:
            raise C.DataQualityError(
                f"calibration identities must declare {list(IDENTITY_KEYS)}; missing/empty {missing}")

        channels = dict(self.channels or {})
        if not channels:
            raise C.DataQualityError("calibration record must declare at least one channel")
        normalized: dict[str, dict[str, Any]] = {}
        targets: set[str] = set()
        for name, raw in channels.items():
            if not isinstance(raw, Mapping):
                raise C.DataQualityError(f"channel {name!r} must be a mapping")
            channel = dict(raw)
            input_unit = str(channel.get("input_unit", ""))
            target = str(channel.get("target_per_input", ""))
            output_unit = str(channel.get("output_unit", "Pa"))
            if input_unit not in CALIBRATION_TARGETS:
                raise C.IncompatibleBasis(
                    f"channel {name!r} input_unit must be one of {CALIBRATION_TARGETS}, "
                    f"got {input_unit!r}")
            if target not in CALIBRATION_TARGETS:
                raise C.IncompatibleBasis(
                    f"channel {name!r} target_per_input must be one of {CALIBRATION_TARGETS}, "
                    f"got {target!r}")
            if output_unit != "Pa":
                raise C.IncompatibleBasis(
                    f"channel {name!r} output_unit must be 'Pa' (RMS pressure), got {output_unit!r}")
            targets.add(target)
            channel_grid = _channel_grid(channel, name, grid)
            re_arr, im_arr = _transfer_arrays(channel, name)
            if re_arr.size != len(channel_grid):
                raise C.DataQualityError(
                    f"channel {name!r} has {re_arr.size} transfer samples for "
                    f"{len(channel_grid)} frequencies")
            if channel.get("delay_ms") is not None:
                delay = _canonical_number(channel["delay_ms"], f"channel {name!r} delay_ms")
                channel["delay_ms"] = delay
            if channel.get("gain_db") is not None:
                channel["gain_db"] = _canonical_number(channel["gain_db"],
                                                       f"channel {name!r} gain_db")
            channel["input_unit"] = input_unit
            channel["target_per_input"] = target
            channel["output_unit"] = output_unit
            channel["freq_hz"] = channel_grid
            channel["transfer_re"] = tuple(float(v) for v in re_arr)
            channel["transfer_im"] = tuple(float(v) for v in im_arr)
            normalized[str(name)] = channel
        if len(targets) != 1:
            raise C.IncompatibleBasis(
                f"a calibration record must declare one target_per_input, got {sorted(targets)}")

        object.__setattr__(self, "frequencies_hz", grid)
        object.__setattr__(self, "validity_band_hz", (band[0], band[1]))
        object.__setattr__(self, "reference_v_rms", reference)
        object.__setattr__(self, "channels", normalized)
        object.__setattr__(self, "identities", identities)
        object.__setattr__(self, "provenance", dict(self.provenance or {}))
        object.__setattr__(self, "assumptions", dict(self.assumptions or {}))
        scenario = self.scenario
        if scenario is not None:
            scenario = str(scenario).strip().upper()
            if not scenario:
                scenario = None
        object.__setattr__(self, "scenario", scenario)
        # Additive scenario consistency check (a no-op for a legacy record with scenario=None),
        # so a record that declares an inconsistent scenario can never be built or loaded.
        check_scenario(self)

    @property
    def target_per_input(self) -> str:
        """The single per-input unit every channel is converted to."""
        return next(iter(dict(self.channels).values()))["target_per_input"]

    def to_dict(self) -> dict[str, Any]:
        """JSON-friendly, hash-stable view (lists for arrays; one target per channel)."""
        grid = list(self.frequencies_hz)
        channels: dict[str, Any] = {}
        for name, channel in self.channels.items():
            channels[str(name)] = {
                "input_unit": channel["input_unit"],
                "output_unit": channel["output_unit"],
                "target_per_input": channel["target_per_input"],
                "freq_hz": list(channel["freq_hz"]),
                "transfer_re": list(channel["transfer_re"]),
                "transfer_im": list(channel["transfer_im"]),
                "delay_ms": channel.get("delay_ms"),
                "gain_db": channel.get("gain_db"),
            }
        payload: dict[str, Any] = {
            "kind": self.kind,
            "channels": channels,
            "frequencies_hz": grid,
            "reference_v_rms": self.reference_v_rms,
            "polarity": int(self.polarity),
            "time_convention": self.time_convention,
            "validity_band_hz": list(self.validity_band_hz),
            "quality": self.quality,
            "provenance": dict(self.provenance),
            "identities": dict(self.identities),
            "assumptions": dict(self.assumptions),
            "interpolation": self.interpolation,
        }
        # Only a *declared* scenario is serialised: a legacy record (scenario=None) keeps the exact
        # payload (and therefore calibration_id) it had before the scenario vocabulary existed.
        if self.scenario is not None:
            payload["scenario"] = self.scenario
        return payload

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CalibrationRecord":
        payload = dict(data)
        try:
            channel_payload = dict(payload.pop("channels"))
            return cls(channels=channel_payload, **payload)
        except KeyError as exc:
            raise C.DataQualityError(
                f"calibration record is missing required key {exc.args[0]!r}") from None


# --------------------------------------------------------------------------- scenarios


@dataclass(frozen=True)
class ScenarioSpec:
    """What one explicit calibration scenario may claim.

    Display vocabulary only: the frozen ``kind``/``quality`` enums stay exactly as they were and
    the scenario travels as its own field. ``spl_policy`` states what a level number may mean;
    ``must_not_display`` is the list a GUI must not render for that scenario.
    """

    scenario: str
    kinds: tuple[str, ...]
    qualities: tuple[str, ...]
    sums_channels: bool
    spl_policy: str
    label: str
    display: str
    must_not_display: tuple[str, ...] = ()
    requirements: tuple[str, ...] = ()

    def allows_absolute_spl(self) -> bool:
        """Whether an absolute level (still per 1 V RMS, never per watt) may be shown."""
        return self.spl_policy in ("PER_VOLT_NOT_PER_WATT", "PER_VOLT_VALIDATED")

    def to_dict(self) -> dict[str, Any]:
        return {
            "scenario": self.scenario,
            "kinds": list(self.kinds),
            "qualities": list(self.qualities),
            "sums_channels": bool(self.sums_channels),
            "spl_policy": self.spl_policy,
            "allows_absolute_spl": self.allows_absolute_spl(),
            "label": self.label,
            "display": self.display,
            "must_not_display": list(self.must_not_display),
            "requirements": list(self.requirements),
        }


SCENARIO_SPECS: Mapping[str, ScenarioSpec] = {
    "RAW": ScenarioSpec(
        scenario="RAW",
        kinds=(),
        qualities=(),
        sums_channels=False,
        spl_policy="NONE",
        label="Raw stored fields (mixed per-input basis)",
        display=("Uncalibrated per-channel fields exactly as stored; one channel is Pa per 1 m/s, "
                 "the other Pa per its declared voltage reference. No sum exists."),
        must_not_display=("a summed total response", "any absolute SPL",
                          "any crossover level difference or ranking"),
    ),
    "GEOMETRY_NORMALIZED": ScenarioSpec(
        scenario="GEOMETRY_NORMALIZED",
        kinds=("user_complex",),
        qualities=("APPROXIMATION",),
        sums_channels=True,
        spl_policy="RELATIVE_ONLY",
        label="Geometry/unit-normalized sandbox",
        display=("Relative comparison only, produced by one declared complex unit coefficient per "
                 "channel."),
        must_not_display=("absolute SPL", "sensitivity/efficiency in dB per watt",
                          "a driver-informed or measured claim", "a level match to a measurement"),
        requirements=("declared_coefficient",),
    ),
    "SYNTHETIC_DRIVER_SCENARIO": ScenarioSpec(
        scenario="SYNTHETIC_DRIVER_SCENARIO",
        kinds=("driver_informed",),
        qualities=("APPROXIMATION", "DRIVER_INFORMED"),
        sums_channels=True,
        spl_policy="RELATIVE_ONLY",
        label="Synthetic driver scenario (conditional relative prediction)",
        display=("Conditional relative prediction under a synthetic driver model; every number is "
                 "conditional on the declared scenario envelope."),
        must_not_display=("absolute SPL", "a 1 W sensitivity", "a measured level match",
                          "a driver comparison claim"),
        requirements=("driver_transfer_source_synthetic",),
    ),
    "REAL_DRIVER_INFORMED": ScenarioSpec(
        scenario="REAL_DRIVER_INFORMED",
        kinds=("driver_informed", "user_complex"),
        qualities=("DRIVER_INFORMED", "MEASURED"),
        sums_channels=True,
        spl_policy="PER_VOLT_NOT_PER_WATT",
        label="Real driver-informed transfer (measured/identified transfer or documented model)",
        display=("Levels per 1 V RMS from a declared real complex driver transfer or documented "
                 "physical model; not per watt."),
        must_not_display=("per-watt (1 W) SPL", "watt-normalised sensitivity",
                          "a validated-measurement claim"),
        requirements=("driver_transfer_source_real",),
    ),
    "MEASURED_VALIDATED": ScenarioSpec(
        scenario="MEASURED_VALIDATED",
        kinds=("driver_informed", "user_complex"),
        qualities=("MEASURED",),
        sums_channels=True,
        spl_policy="PER_VOLT_VALIDATED",
        label="Measured and validated",
        display="Levels per 1 V RMS validated against a declared measurement.",
        must_not_display=("per-watt SPL unless the load itself is measured",
                          "any claim outside the validated band"),
        requirements=("driver_transfer_source_real", "validation_evidence"),
    ),
    SCENARIO_UNSPECIFIED: ScenarioSpec(
        scenario=SCENARIO_UNSPECIFIED,
        kinds=(),
        qualities=(),
        sums_channels=True,
        spl_policy="RELATIVE_ONLY",
        label="Legacy record without a declared scenario",
        display=("Record predates the scenario vocabulary; treat as relative-only and declare a "
                 "scenario before quoting it."),
        must_not_display=("absolute SPL", "a scenario-specific claim"),
    ),
}

_SCENARIO_REAL_TRANSFER_SOURCES: tuple[str, ...] = tuple(
    source for source in DRIVER_TRANSFER_SOURCES if source != "synthetic")


def scenario_spec(scenario: str) -> ScenarioSpec:
    """The :class:`ScenarioSpec` for one scenario token (case-insensitive, uppercase vocabulary)."""
    token = str(scenario or "").strip().upper()
    spec = SCENARIO_SPECS.get(token)
    if spec is None:
        raise C.DataQualityError(
            f"CALIBRATION_SCENARIO_UNKNOWN: scenario {scenario!r} is not one of "
            f"{CALIBRATION_SCENARIOS + (SCENARIO_UNSPECIFIED,)}")
    return spec


def _declared_driver_transfer_source(record: Any) -> str:
    raw = dict(record.provenance or {}).get("driver_transfer_source")
    return str(raw or "").strip().lower()


def _infer_driver_transfer_source(provenance: Mapping[str, Any]) -> str | None:
    """Infer the transfer source only in the safe direction (never synthetic -> real)."""
    text = " ".join(str(provenance.get(key) or "") for key in
                    ("driver_model_provenance", "driver_model", "method")).lower()
    if any(token in text for token in ("synthetic", "demonstration", "not a datasheet",
                                       "not manufacturer", "provisional")):
        return "synthetic"
    return None


def _require_declared_coefficient(record: Any) -> None:
    """A sandbox record must declare one constant complex coefficient per channel."""
    declared = dict(record.assumptions or {}).get("declared_coefficient")
    if not isinstance(declared, Mapping) or not declared:
        raise C.DataQualityError(
            "CALIBRATION_SCENARIO_COEFFICIENT_UNDECLARED: scenario GEOMETRY_NORMALIZED admits "
            "only a declared complex coefficient; assumptions['declared_coefficient'] is "
            f"missing/empty (got {declared!r})")
    for name, channel in dict(record.channels).items():
        entry = declared.get(name)
        if not isinstance(entry, Mapping) or "re" not in entry or "im" not in entry:
            raise C.DataQualityError(
                "CALIBRATION_SCENARIO_COEFFICIENT_UNDECLARED: channel "
                f"{name!r} declares no {{'re', 'im'}} coefficient in assumptions"
                "['declared_coefficient']")
        try:
            declared_value = complex(_canonical_number(entry["re"], f"coefficient[{name!r}] re"),
                                     _canonical_number(entry["im"], f"coefficient[{name!r}] im"))
        except C.DataQualityError:
            raise
        except (TypeError, ValueError):
            raise C.DataQualityError(
                f"CALIBRATION_SCENARIO_COEFFICIENT_UNDECLARED: channel {name!r} coefficient is "
                "not numeric") from None
        transfer = _channel_transfer(record, name)
        base = complex(transfer[0])
        tolerance = 1e-12 * max(1.0, abs(base))
        if float(np.max(np.abs(transfer - base))) > tolerance:
            raise C.DataQualityError(
                "CALIBRATION_SCENARIO_COEFFICIENT_NOT_CONSTANT: channel "
                f"{name!r} transfer varies with frequency; the geometry/unit-normalized sandbox "
                "admits one declared constant coefficient per channel, not a fabricated transfer")
        if abs(declared_value - base) > tolerance:
            raise C.DataQualityError(
                "CALIBRATION_SCENARIO_COEFFICIENT_MISMATCH: channel "
                f"{name!r} declares coefficient {declared_value!r} but the stored transfer is "
                f"{base!r}")


def _require_driver_transfer_source(record: Any, *, synthetic: bool) -> None:
    source = _declared_driver_transfer_source(record)
    if synthetic:
        if source != "synthetic":
            raise C.DataQualityError(
                "CALIBRATION_SCENARIO_DRIVER_TRANSFER_UNDECLARED: scenario "
                "SYNTHETIC_DRIVER_SCENARIO requires "
                "provenance['driver_transfer_source'] = 'synthetic', got "
                f"{source or None!r}")
        return
    if source not in _SCENARIO_REAL_TRANSFER_SOURCES:
        raise C.DataQualityError(
            "CALIBRATION_SCENARIO_DRIVER_TRANSFER_UNDECLARED: this scenario requires a real "
            "complex driver transfer, i.e. provenance['driver_transfer_source'] in "
            f"{list(_SCENARIO_REAL_TRANSFER_SOURCES)}, got {source or None!r}")


def _require_validation_evidence(record: Any) -> None:
    validation = dict(record.provenance or {}).get("validation")
    if not isinstance(validation, Mapping) or not validation or not validation.get("method"):
        raise C.DataQualityError(
            "CALIBRATION_SCENARIO_VALIDATION_MISSING: scenario MEASURED_VALIDATED needs actual "
            "validation evidence (provenance['validation'] with a 'method'); quality='MEASURED' "
            "alone is not validation")


def check_scenario(record: Any) -> None:
    """Refuse a declared scenario that its own record does not support.

    A record with ``scenario is None`` (every pre-2026-12-01 record) is untouched: this never
    tightens an existing record and never changes ``apply_calibration``'s behaviour for one.
    """
    scenario = getattr(record, "scenario", None)
    if scenario is None:
        return
    token = str(scenario).strip().upper()
    spec = scenario_spec(token)
    if token == "RAW":
        raise C.DataQualityError(
            "CALIBRATION_SCENARIO_RAW_NOT_A_RECORD: RAW is the uncalibrated mixed-basis state, "
            "not a CalibrationRecord; build a record only for one of "
            f"{list(RECORD_SCENARIOS)}")
    if str(getattr(record, "kind", "")) not in spec.kinds:
        raise C.DataQualityError(
            f"CALIBRATION_SCENARIO_KIND: scenario {token!r} accepts kind(s) {list(spec.kinds)}, "
            f"got {getattr(record, 'kind', None)!r}")
    if str(getattr(record, "quality", "")) not in spec.qualities:
        raise C.DataQualityError(
            f"CALIBRATION_SCENARIO_QUALITY: scenario {token!r} accepts quality "
            f"{list(spec.qualities)}, got {getattr(record, 'quality', None)!r}")
    for requirement in spec.requirements:
        if requirement == "declared_coefficient":
            _require_declared_coefficient(record)
        elif requirement == "driver_transfer_source_synthetic":
            _require_driver_transfer_source(record, synthetic=True)
        elif requirement == "driver_transfer_source_real":
            _require_driver_transfer_source(record, synthetic=False)
        elif requirement == "validation_evidence":
            _require_validation_evidence(record)
        else:  # pragma: no cover - the table above is the only source of requirements
            raise C.DataQualityError(
                f"CALIBRATION_SCENARIO_REQUIREMENT_UNKNOWN: {requirement!r}")


def scenario_of(record: CalibrationRecord) -> str:
    """The record's declared scenario, a conservative inference, or :data:`SCENARIO_UNSPECIFIED`.

    Inference is only used where the record itself proves it (``provenance
    ["driver_transfer_source"]`` plus validation evidence); a legacy record never gets upgraded
    to a stronger scenario, and ``quality="MEASURED"`` alone never becomes
    ``MEASURED_VALIDATED``.
    """
    if record.scenario is not None:
        return str(record.scenario)
    source = _declared_driver_transfer_source(record)
    kind = str(record.kind)
    if source == "synthetic" and kind == "driver_informed":
        return "SYNTHETIC_DRIVER_SCENARIO"
    if (source in _SCENARIO_REAL_TRANSFER_SOURCES and kind in ("driver_informed", "user_complex")
            and record.quality in ("DRIVER_INFORMED", "MEASURED")):
        validation = dict(record.provenance or {}).get("validation")
        if (record.quality == "MEASURED" and isinstance(validation, Mapping)
                and validation.get("method")):
            return "MEASURED_VALIDATED"
        return "REAL_DRIVER_INFORMED"
    return SCENARIO_UNSPECIFIED


def spl_policy_for(record: CalibrationRecord) -> str:
    """The level policy a caller may emit for this record (never inferred upwards)."""
    return scenario_spec(scenario_of(record)).spl_policy


def require_scenario_sum(subject: "CalibrationRecord | str") -> ScenarioSpec:
    """Refuse a coherent sum for a scenario that does not permit one (``RAW``).

    Returns the :class:`ScenarioSpec` on success so a caller can read the level policy it may use.
    """
    if isinstance(subject, CalibrationRecord):
        spec = scenario_spec(scenario_of(subject))
    elif isinstance(subject, str):
        spec = scenario_spec(subject)
    else:
        raise C.DataQualityError(
            f"require_scenario_sum expects a CalibrationRecord or a scenario token, got "
            f"{type(subject).__name__}")
    if not spec.sums_channels:
        raise C.IncompatibleBasis(
            f"CALIBRATION_SCENARIO_NO_SUM: scenario {spec.scenario!r} does not permit a coherent "
            f"sum ({spec.display}). The stored channels keep their own per-input basis; declare "
            "one shared basis (a validated CalibrationRecord) before summing.")
    return spec


# --------------------------------------------------------------------------- identity

def calibration_id(record: CalibrationRecord) -> str:
    """Deterministic 16-hex identity of one record (domain-separated)."""
    return C.domain_sha16(CALIBRATION_DOMAIN, record.to_dict())


# --------------------------------------------------------------------------- validation

def validate_calibration(response: C.SystemResponse, record: CalibrationRecord, *,
                         expected_identities: Mapping[str, str] | None = None) -> None:
    """Refuse (never impute) any calibration that cannot be applied to *response*.

    Refusal classes and exception types:

    * phase-less / magnitude-only response or channel -> ``PhaseUnavailable``;
    * missing or extra channel, shape mismatch, bad ``reference_v_rms``, non-finite/zero
      transfer, frequency-grid mismatch, extrapolation, case/project/solve id mismatch ->
      ``DataQualityError``;
    * wrong time convention, mixed/unsupported per-input units, domain or source-geometry
      identity mismatch -> ``IncompatibleBasis``.

    ``expected_identities`` are the caller's own case/solve/domain facts; each must equal the
    record's declared identity. Identities the response itself declares (BL provenance) are
    checked even without ``expected_identities``.
    """
    if not isinstance(record, CalibrationRecord):
        raise C.DataQualityError(f"expected a CalibrationRecord, got {type(record).__name__}")

    if record.time_convention != C.TIME_CONVENTION:
        raise C.IncompatibleBasis(
            f"calibration time_convention {record.time_convention!r} != {C.TIME_CONVENTION!r}")
    if record.reference_v_rms != 1.0:
        raise C.DataQualityError(
            f"REFERENCE_NOT_UNIT: reference_v_rms must be 1.0, got {record.reference_v_rms!r}")

    grid = _check_channels_against_response(response, record)
    low, high = record.validity_band_hz
    outside = [f for f in grid if f < low or f > high]
    if outside:
        raise C.DataQualityError(
            f"CALIBRATION_OUT_OF_BAND: response frequencies {outside} Hz are outside the declared "
            f"validity band [{low:g}, {high:g}] Hz; no extrapolation is allowed")
    record_grid = record.frequencies_hz
    if record.interpolation == "exact":
        if grid != record_grid:
            raise C.DataQualityError(
                f"CALIBRATION_GRID_MISMATCH: response grid {grid} != record grid {record_grid}; "
                "use interpolation='bounded_linear_complex' for a documented bounded "
                "interpolation (no extrapolation)")
    else:
        if grid[0] < record_grid[0] or grid[-1] > record_grid[-1]:
            raise C.DataQualityError(
                f"CALIBRATION_EXTRAPOLATION: response grid [{grid[0]:g}, {grid[-1]:g}] Hz is not "
                f"inside the record grid [{record_grid[0]:g}, {record_grid[-1]:g}] Hz")

    declared = {str(k): str(v) for k, v in dict(record.identities).items()}
    for key, value in dict(expected_identities or {}).items():
        if declared.get(str(key)) != str(value):
            _refuse_identity(str(key), str(declared.get(str(key))), str(value))
    for key, value in _derived_identities(response).items():
        if key in declared and declared[key] != value:
            _refuse_identity(key, declared[key], value)


def _check_channels_against_response(response: C.SystemResponse,
                                     record: CalibrationRecord) -> tuple[float, ...]:
    """Phase/identity-free structural check shared by validation and record construction.

    Refuses a phase-less response or channel (``PhaseUnavailable``), a channel-set, input-unit or
    shape mismatch (``DataQualityError``/``IncompatibleBasis``). The frequency *band/grid* decision
    belongs to :func:`validate_calibration` (and therefore to :func:`apply_calibration`), so a
    record can be built from a full-band response and then applied to an in-band subset.
    """
    if response.p_by_excitation is None or not response.excitation_names:
        raise C.PhaseUnavailable(PHASE_REFUSAL)
    quality = str(dict(response.data_quality).get("quality", "")).upper()
    if response.fidelity == "SCREEN_MAGNITUDE" or quality == "MAGNITUDE_ONLY":
        raise C.PhaseUnavailable(PHASE_REFUSAL)

    names = tuple(str(name) for name in response.excitation_names)
    record_channels = dict(record.channels)
    missing = [name for name in names if name not in record_channels]
    extra = [name for name in record_channels if name not in names]
    if missing or extra:
        raise C.DataQualityError(
            f"CALIBRATION_CHANNEL_SET: record channels {sorted(record_channels)} do not match "
            f"response excitations {list(names)}; missing {missing}, extra {extra}")

    grid = _response_grid(response)
    for name in names:
        channel = record_channels[name]
        if channel.get("transfer_re") is None or channel.get("transfer_im") is None:
            raise C.PhaseUnavailable(PHASE_REFUSAL)
        if channel["input_unit"] != response.excitation_bases[name].per_input:
            raise C.IncompatibleBasis(
                f"CALIBRATION_INPUT_UNIT: channel {name!r} declares input_unit "
                f"{channel['input_unit']!r} but the stored basis is "
                f"{response.excitation_bases[name].per_input!r}")
        field = np.asarray(response.p_by_excitation[name])
        if field.ndim != 2 or field.shape[0] != len(grid):
            raise C.DataQualityError(
                f"CALIBRATION_SHAPE: field {name!r} has shape {field.shape}, expected "
                f"({len(grid)}, nobs)")
        if not np.all(np.isfinite(field)):
            raise C.DataQualityError(
                f"CALIBRATION_SHAPE: field {name!r} contains non-finite pressure values")
    return grid


# --------------------------------------------------------------------------- application

def apply_calibration(response: C.SystemResponse, record: CalibrationRecord, *,
                      target_per_input: str = "V_rms") -> C.SystemResponse:
    """Return a NEW response whose channels are all in ``target_per_input``.

    ``p_by_excitation[n] = p_stored[n] * T_n`` exactly; ``p_total`` is cleared (it must be
    recomputed from the calibrated fields) and ``p_by_excitation``/``excitation_bases`` are new
    objects containing new arrays. The input response and its arrays are never modified.
    """
    if target_per_input not in CALIBRATION_TARGETS:
        raise C.IncompatibleBasis(
            f"target_per_input must be one of {CALIBRATION_TARGETS}, got {target_per_input!r}")
    if record.target_per_input != target_per_input:
        raise C.IncompatibleBasis(
            f"CALIBRATION_TARGET_MISMATCH: record targets {record.target_per_input!r} but "
            f"{target_per_input!r} was requested; mixed per-input units are never summed")
    validate_calibration(response, record)
    names = tuple(str(name) for name in response.excitation_names)
    assert response.p_by_excitation is not None           # guaranteed by validate_calibration
    grid = _response_grid(response)

    fields: dict[str, np.ndarray] = {}
    bases: dict[str, C.SourceBasis] = {}
    input_basis: dict[str, str] = {}
    for name in names:
        channel = record.channels[name]
        re = np.asarray(channel["transfer_re"], dtype=np.float64)
        im = np.asarray(channel["transfer_im"], dtype=np.float64)
        transfer = re + 1j * im
        if record.interpolation == "bounded_linear_complex" and grid != record.frequencies_hz:
            transfer = _interp_transfer(transfer, record.frequencies_hz, grid)
        stored = response.p_by_excitation[name]
        fields[name] = np.ascontiguousarray(
            np.asarray(stored, dtype=np.complex128) * transfer[:, None], dtype=np.complex128)
        old = response.excitation_bases[name]
        bases[name] = C.SourceBasis(
            per_input=target_per_input,
            time_convention=C.TIME_CONVENTION,
            quantity=old.quantity,
            distance_m=old.distance_m,
            origin_xyz_m=old.origin_xyz_m,
            angular_frame=old.angular_frame,
            source_geometry_hash=old.source_geometry_hash,
        )
        input_basis[name] = old.per_input

    provenance = dict(response.physics_provenance or {})
    scenario = scenario_of(record)
    spec = scenario_spec(scenario)
    provenance["calibration"] = {
        "calibration_id": calibration_id(record),
        "kind": record.kind,
        "quality": record.quality,
        "scenario": scenario,
        "scenario_label": spec.label,
        "scenario_spl_policy": spec.spl_policy,
        "absolute_spl_allowed": spec.allows_absolute_spl(),
        "validity_band_hz": list(record.validity_band_hz),
        "reference_v_rms": record.reference_v_rms,
        "polarity": int(record.polarity),
        "time_convention": record.time_convention,
        "assumptions": dict(record.assumptions),
        "identities": dict(record.identities),
        "input_basis": input_basis,
        "target_per_input": target_per_input,
        "interpolation": record.interpolation,
    }
    data_quality = dict(response.data_quality or {})
    data_quality["calibrated"] = True
    data_quality["calibration_id"] = provenance["calibration"]["calibration_id"]
    data_quality["calibration_quality"] = record.quality

    return C.SystemResponse(
        frequencies_hz=np.array(response.frequencies_hz, dtype=np.float64, copy=True),
        excitation_names=response.excitation_names,
        p_by_excitation=fields,
        excitation_bases=bases,
        p_total=None,
        magnitude_screen=response.magnitude_screen,
        observation_directions=response.observation_directions,
        observation_angles_deg=response.observation_angles_deg,
        fidelity=response.fidelity,
        physics_provenance=provenance,
        data_quality=data_quality,
    )


# --------------------------------------------------------------------------- driver bridge

def _surfaced_reference(response: C.SystemResponse) -> float | None:
    """The voltage-port reference the BL artifact itself declares, if any.

    A Boundary Lab import surfaces ``data_quality["transducer_reference_voltage_v"]`` when every
    completed frequency declares the same value. ``partial``/``inconsistent`` is a genuine
    disagreement and is refused here rather than averaged away.
    """
    data_quality = dict(response.data_quality or {})
    status = str(data_quality.get(_SURFACED_REFERENCE_STATUS) or "")
    if status in ("partial", "inconsistent"):
        raise C.DataQualityError(
            f"CALIBRATION_REFERENCE_INCONSISTENT: the artifact declares "
            f"{_SURFACED_REFERENCE_STATUS}={status!r} "
            f"({data_quality.get(_SURFACED_REFERENCE_BY_FREQUENCY)!r} by frequency); no single "
            "voltage reference can be applied and an explicit value cannot repair a "
            "per-frequency disagreement")
    raw = data_quality.get(_SURFACED_REFERENCE)
    if raw is None:
        return None
    value = _canonical_number(raw, f"data_quality[{_SURFACED_REFERENCE!r}]")
    if value <= 0.0:
        raise C.DataQualityError(f"{_SURFACED_REFERENCE} must be > 0, got {value!r}")
    return value


def _voltage_reference(provenance: Mapping[str, Any], channel: str,
                       response: C.SystemResponse) -> tuple[float, str]:
    """Reference voltage for a ``V_rms`` channel: artifact value, or a matching explicit one.

    Never guesses between 1 V and 2.83 V. The artifact-declared value is the default; an explicit
    ``provenance["voltage_reference_v"]`` (scalar or mapping) overrides it only when it agrees.
    """
    surfaced = _surfaced_reference(response)
    declared = provenance.get("voltage_reference_v")
    if isinstance(declared, Mapping):
        declared = declared.get(channel)
    if declared is None:
        if surfaced is None:
            raise C.DataQualityError(
                f"CALIBRATION_REFERENCE_UNKNOWN: channel {channel!r} is declared 'V_rms' but neither "
                "the artifact nor the caller declares the reference voltage. Boundary Lab defaults "
                f"to 2.83 V ({BL_DEFAULT_REFERENCE_V!r} V, src/blab/config.py:17) and records it as "
                "diagnostics.transducer_reference_voltage_v; the contract literal means per 1 V, so "
                "the value must be declared instead of guessed (pass "
                "provenance={'voltage_reference_v': <value or mapping>})")
        return surfaced, f"artifact:data_quality.{_SURFACED_REFERENCE}"
    value = _canonical_number(declared, f"voltage_reference_v[{channel!r}]")
    if value <= 0.0:
        raise C.DataQualityError(
            f"voltage_reference_v[{channel!r}] must be > 0, got {value!r}")
    if surfaced is not None and not math.isclose(value, surfaced, rel_tol=1e-9):
        raise C.DataQualityError(
            f"CALIBRATION_REFERENCE_CONFLICT: caller declares voltage_reference_v={value!r} for "
            f"channel {channel!r} but the artifact declares {surfaced!r}; an explicit value may "
            "confirm the artifact, never silently replace it")
    return value, "caller_provenance"


# --------------------------------------------------------------------------- coupled terminal

def require_coupled_all_vrms_terminal(
    response: C.SystemResponse,
    record: CalibrationRecord,
    *,
    expected_identities: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Admit a genuinely coupled, all-``V_rms`` terminal response; never converts anything.

    A two-way terminal response may be called *calibrated* only when every one of these holds:

    1. **all terminals are** ``Pa`` per ``V_rms`` -- both the stored bases and every record
       channel.  A normal-velocity terminal is refused: turning it into a voltage terminal
       would need an actual motor/throat load mapping, and this path never fabricates one.
    2. **the producer result is coupled** -- ``physics_provenance["source"] ==
       "boundary_lab_headless_result"``, a ``bl_result`` block with ``status == "complete"`` and
       a ``solve_kind`` in :data:`COUPLED_SOLVE_KINDS`, so the passive driver/cabinet/port
       network is inside the solve by construction rather than modelled here.
    3. **an explicit unit conversion is recorded** for every terminal: ``V_rms -> V_rms``,
       ``to_unit == "Pa"`` and ``factor == 1.0``.  A non-unit factor would rescale a basis that is
       already per ``V_rms``, i.e. the record would apply it a second time.
    4. **the producer commit is bound to the result's own bytes**: the result block addresses a
       retained manifest (``manifest_sha256``, or the compiled-system pair when that is what it
       declares), :func:`producer_manifest_evidence` hashes that artifact and requires an exact
       digest match, and the commit (:data:`TERMINAL_PRODUCER_COMMIT_FIELD`, 40 hex) is read from
       the loaded artifact.  There is no argument by which a caller can supply the commit; the
       reader's installed revision (``bl_results.BL_INSTALL_COMMIT``) is never consulted and never
       substituted.  An unaddressed, absent, unreadable or digest-mismatched manifest is NOT
       ELIGIBLE.
    5. **the frozen calibration contract still holds**: :func:`validate_calibration` checks the
       channel set, grid, validity band, phase and case/solve/domain identities exactly as for
       every other record.

    Where each conversion is applied, exactly once:

    * the producer applies the voltage-port reference and the motor/port network inside the
      coupled solve, and records the (identity) unit conversion;
    * this function applies nothing -- it only audits the evidence;
    * :func:`apply_calibration` then applies the record transfer once, ``p_out = p_stored * T``.

    Returns the admission evidence; raises ``DataQualityError``/``IncompatibleBasis``/
    ``PhaseUnavailable`` with a named token for every refusal.  It writes nothing and never
    calls :func:`driver_informed_record`.
    """
    if not isinstance(record, CalibrationRecord):
        raise C.DataQualityError(
            f"{TERMINAL_TOKEN_NOT_RECORD}: expected a CalibrationRecord, got "
            f"{type(record).__name__}")
    names = tuple(str(name) for name in (response.excitation_names or ()))
    if not names:
        raise C.DataQualityError(
            f"{TERMINAL_TOKEN_NOT_COUPLED}: the response declares no terminals")
    if response.p_by_excitation is None:
        raise C.PhaseUnavailable(PHASE_REFUSAL)

    # 1. all terminals Pa per V_rms, in the stored bases and in the record.
    bases = dict(response.excitation_bases or {})
    channels = dict(record.channels)
    base_units = {name: getattr(bases.get(name), "per_input", None) for name in names}
    record_units = {name: str((channels.get(name) or {}).get("input_unit"))
                    for name in names if name in channels}
    offenders = [f"{name} (stored {base_units[name]!r}, record {record_units.get(name)!r})"
                 for name in names
                 if base_units[name] != "V_rms"
                 or (record_units.get(name) is not None and record_units[name] != "V_rms")]
    if offenders:
        raise C.IncompatibleBasis(
            f"{TERMINAL_TOKEN_MIXED_PER_INPUT}: " + "; ".join(offenders)
            + " are not Pa per 'V_rms'; a velocity terminal would need a fabricated "
              "motor/throat conversion, which this path refuses")
    if str(record.target_per_input) != "V_rms":
        raise C.IncompatibleBasis(
            f"{TERMINAL_TOKEN_MIXED_PER_INPUT}: the record targets "
            f"{record.target_per_input!r}, not 'V_rms'; an all-V_rms terminal sum needs one "
            "voltage basis")

    # 2. a genuinely coupled producer result.
    prov = dict(response.physics_provenance or {})
    bl = prov.get("bl_result")
    if str(prov.get("source")) != "boundary_lab_headless_result" or not isinstance(bl, Mapping):
        raise C.DataQualityError(
            f"{TERMINAL_TOKEN_NOT_COUPLED}: the response carries no Boundary Lab result block "
            "(physics_provenance.source / bl_result); an unproven basis cannot be a coupled "
            "terminal transfer")
    if str(bl.get("status")) != "complete":
        raise C.DataQualityError(
            f"{TERMINAL_TOKEN_NOT_COUPLED}: bl_result.status is {bl.get('status')!r}, not "
            "'complete'; an incomplete run is not a terminal transfer")
    solve_kind = str(bl.get("solve_kind") or "")
    if solve_kind not in COUPLED_SOLVE_KINDS:
        raise C.DataQualityError(
            f"{TERMINAL_TOKEN_NOT_COUPLED}: bl_result.solve_kind {solve_kind!r} is not one of "
            f"{list(COUPLED_SOLVE_KINDS)}; an exterior/decoupled solve does not carry the "
            "passive terminal network")

    # 3. one explicit, identity unit conversion per terminal.
    conversions = {str(entry.get("excitation_id")): entry
                   for entry in (prov.get("unit_conversion") or ())
                   if isinstance(entry, Mapping)}
    for name in names:
        entry = conversions.get(name)
        if entry is None:
            raise C.DataQualityError(
                f"{TERMINAL_TOKEN_CONVERSION_MISSING}: no recorded unit conversion for terminal "
                f"{name!r}; the stored basis cannot be proven to be Pa per V_rms")
        if (str(entry.get("from_per_input")) != "V_rms"
                or str(entry.get("to_per_input")) != "V_rms"
                or str(entry.get("to_unit")) != "Pa"):
            raise C.DataQualityError(
                f"{TERMINAL_TOKEN_CONVERSION_MISMATCH}: terminal {name!r} was recorded as "
                f"{entry.get('from_per_input')!r} -> {entry.get('to_per_input')!r} "
                f"{entry.get('to_unit')!r}; this path admits V_rms -> V_rms Pa only")
        factor = entry.get("factor")
        if (isinstance(factor, bool) or not isinstance(factor, (int, float))
                or not math.isfinite(float(factor)) or float(factor) != 1.0):
            raise C.IncompatibleBasis(
                f"{TERMINAL_TOKEN_CONVERSION_MISMATCH}: the recorded conversion factor for "
                f"terminal {name!r} is {factor!r}, not 1.0; rescaling an already-V_rms basis "
                "and then applying the record transfer would convert twice")

    # 4. no second (velocity) conversion: this record must not be a drive()/motor bridge.
    provenance = dict(record.provenance or {})
    bridge = sorted(key for key in ("velocity_channel", "impedance_provenance",
                                    "throat_velocity_mps_complex")
                    if key in provenance)
    drive_method = str(provenance.get("method", "")).startswith("driver.compression.drive")
    if str(record.kind) != "user_complex" or bridge or drive_method:
        raise C.IncompatibleBasis(
            f"{TERMINAL_TOKEN_DOUBLE_CONVERSION}: record kind {record.kind!r} "
            f"(bridge markers {bridge}{', drive() method' if drive_method else ''}) is a "
            "drive()/motor/throat bridge; the coupled producer result already contains the "
            "motor/port network, so applying it again would double-convert. Declare a "
            "measured/identified user_complex terminal transfer instead")

    # 5. the producer's commit, bound to the bytes of the manifest this result addresses.
    producer = producer_manifest_evidence(bl)
    commit = producer["producer_commit"]
    if not isinstance(commit, str) or not commit.strip():
        raise C.DataQualityError(
            f"{TERMINAL_TOKEN_COMMIT_MISSING}: the retained {producer['manifest_kind']} artifact "
            f"{producer['manifest_path']!r} has no {TERMINAL_PRODUCER_COMMIT_FIELD!r}; Boundary Lab "
            "0.5.0 does not write it, so this result is NOT ELIGIBLE (the reader's "
            "BL_INSTALL_COMMIT is not a substitute)")
    commit = commit.strip().lower()
    if len(commit) != 40 or any(ch not in "0123456789abcdef" for ch in commit):
        raise C.DataQualityError(
            f"{TERMINAL_TOKEN_COMMIT_INVALID}: producer commit {commit!r} is not a 40-hex git "
            "commit; an unattributable revision cannot carry a terminal claim")

    # 6. the frozen calibration contract.
    validate_calibration(response, record, expected_identities=expected_identities)

    evidence: dict[str, Any] = {
        "basis": "coupled_all_vrms_terminal",
        "terminals": {
            name: {
                "per_input": "V_rms",
                "input_unit": "V_rms",
                "conversion": dict(conversions[name]),
                "angular_frame": getattr(bases[name], "angular_frame", None),
                "distance_m": getattr(bases[name], "distance_m", None),
                "origin_xyz_m": getattr(bases[name], "origin_xyz_m", None),
                "source_geometry_hash": getattr(bases[name], "source_geometry_hash", None),
            }
            for name in names
        },
        "producer": {"commit": commit, "solve_kind": solve_kind,
                     "manifest_kind": producer["manifest_kind"],
                     "manifest_path": producer["manifest_path"],
                     "manifest_sha256": producer["manifest_sha256"],
                     "compiled_system_sha256": bl.get("compiled_system_sha256")},
        "calibration": {"calibration_id": calibration_id(record), "kind": record.kind,
                        "quality": record.quality,
                        "validity_band_hz": list(record.validity_band_hz)},
        # Exactly where each conversion is applied (and that none is applied here).
        "where_applied": {
            "voltage_reference_and_motor_port": "inside the coupled producer solve; never "
                                                "re-applied by this module",
            "reader_unit_conversion": "recorded identity V_rms -> V_rms Pa; no rescale applied",
            "calibration_transfer": "once, by apply_calibration: p_out = p_stored * T",
        },
    }
    evidence["digest"] = C.domain_sha16("system.calibration_terminal_v1", evidence)
    return evidence


def driver_informed_record(*, drive_result: Mapping[str, Any], frequencies_hz,
                           driver_id: str, response: C.SystemResponse,
                           validity_band_hz: tuple[float, float],
                           provenance: Mapping[str, Any],
                           identities: Mapping[str, str],
                           scenario: str | None = None,
                           impedance_source: Mapping[str, Any] | None = None
                           ) -> CalibrationRecord:
    """Build a driver-informed record by converting the velocity channel ONCE through ``drive()``.

    The complex throat velocity per volt (``throat_velocity_mps_complex / volts_rms``) converts
    the horn's ``Pa / (m/s)`` field to ``Pa / V_rms``. Channels already declared ``V_rms`` are
    rescaled by ``1 / voltage_reference_v`` so that every channel ends up per **1 V_rms**
    (a Boundary Lab 2.83 V basis therefore becomes Pa/V, not Pa/2.83 V). ``voltage_reference_v``
    defaults to the value the artifact itself declares
    (``response.data_quality["transducer_reference_voltage_v"]``, surfaced by the BL reader) and a
    caller-supplied value may only confirm it.

    ``scenario`` (additive) labels the record with one of :data:`RECORD_SCENARIOS`; it defaults to
    ``None`` so an existing caller produces the byte-identical legacy record. ``impedance_source``,
    when given, declares the horn whose standalone impedance produced the transfer; the installed
    asset's declared identity is checked against it with
    :func:`require_installed_asset_matches` (never inferred from a fixed path). A declared scenario
    on a standalone impedance without that declaration records
    ``assumptions["installed_asset_check"] = "NOT_PERFORMED"`` rather than pretending it passed.

    Refusals: a missing/non-finite complex velocity, a complex-vs-magnitude parity failure, a
    different frequency grid, an undeclared/ambiguous velocity channel, an absent/partial/
    inconsistent voltage reference, an explicit voltage reference that conflicts with the artifact,
    a non-unit ``reference_v_rms`` target, a ``drive()`` time convention that is not the
    canonical one, a mismatched installed-asset identity or a scenario its record does not support
    all raise ``DataQualityError``/``IncompatibleBasis``/``PhaseUnavailable``.
    """
    if response.p_by_excitation is None or not response.excitation_names:
        raise C.PhaseUnavailable(PHASE_REFUSAL)
    names = tuple(str(name) for name in response.excitation_names)

    grid = _canonical_frequencies(np.asarray(frequencies_hz, dtype=np.float64).tolist(),
                                  "frequencies_hz")
    interpolation = str(provenance.get("interpolation", "exact"))
    if interpolation not in INTERPOLATION_MODES:
        raise C.DataQualityError(
            f"provenance interpolation must be one of {INTERPOLATION_MODES}, got {interpolation!r}")
    if interpolation == "exact":
        response_grid = _response_grid(response)
        if grid != response_grid:
            raise C.DataQualityError(
                f"CALIBRATION_GRID_MISMATCH: record grid {grid} != response grid "
                f"{response_grid}; declare provenance interpolation='bounded_linear_complex' for "
                "a documented bounded interpolation (never extrapolation)")

    drive_grid = _canonical_frequencies(
        np.asarray(drive_result.get("freqs_hz"), dtype=np.float64).tolist()
        if drive_result.get("freqs_hz") is not None else [],
        "drive_result freqs_hz")
    if drive_grid != grid:
        raise C.DataQualityError(
            f"CALIBRATION_GRID_MISMATCH: drive() grid {drive_grid} != {grid}; the bridge converts "
            "exactly once on one common grid (no resampling of a solve)")

    volts = drive_result.get("volts_rms")
    if volts is None:
        raise C.DataQualityError("drive_result has no volts_rms; the per-volt normalisation is "
                                 "undefined")
    volts = _canonical_number(volts, "drive_result volts_rms")
    if volts <= 0.0:
        raise C.DataQualityError(f"drive_result volts_rms must be > 0, got {volts!r}")

    vt_raw = drive_result.get("throat_velocity_mps_complex")
    if vt_raw is None:
        raise C.PhaseUnavailable(
            PHASE_REFUSAL + " (drive_result has no throat_velocity_mps_complex)")
    vt = np.asarray(vt_raw, dtype=np.complex128)
    if vt.ndim != 1 or vt.size != len(grid):
        raise C.DataQualityError(
            f"throat_velocity_mps_complex has shape {vt.shape} for {len(grid)} frequencies")
    if not np.all(np.isfinite(vt)):
        raise C.DataQualityError("throat_velocity_mps_complex contains non-finite values")

    magnitude = drive_result.get("throat_velocity_mps")
    if magnitude is not None:
        magnitude = np.asarray(magnitude, dtype=np.float64)
        if magnitude.shape != vt.shape:
            raise C.DataQualityError(
                f"throat_velocity_mps shape {magnitude.shape} != complex shape {vt.shape}")
        if not np.allclose(np.abs(vt), magnitude, rtol=1e-12, atol=0.0):
            worst = float(np.max(np.abs(np.abs(vt) - magnitude)))
            raise C.DataQualityError(
                "THROAT_VELOCITY_PARITY: |throat_velocity_mps_complex| != throat_velocity_mps "
                f"(max abs difference {worst:.3e}); the complex and magnitude drive paths "
                "disagree, so a phase-bearing transfer cannot be trusted")

    coupling = dict(drive_result.get("coupling_assumptions")
                    or provenance.get("coupling_assumptions") or {})
    convention = str(coupling.get("time_convention", ""))
    if _convention_disagrees(convention):
        raise C.IncompatibleBasis(
            f"drive() time convention {convention!r} is not {C.TIME_CONVENTION!r}")

    velocity_names = [name for name in names
                      if response.excitation_bases[name].per_input == "normal_velocity_mps"]
    declared_velocity = provenance.get("velocity_channel")
    if declared_velocity is not None:
        declared_velocity = str(declared_velocity)
        if declared_velocity not in names:
            raise C.DataQualityError(
                f"provenance velocity_channel {declared_velocity!r} is not a response excitation "
                f"{list(names)}")
        if declared_velocity not in velocity_names:
            raise C.IncompatibleBasis(
                f"provenance velocity_channel {declared_velocity!r} is not a normal-velocity "
                f"channel (velocity channels: {velocity_names})")
        velocity_names = [declared_velocity]
    if not velocity_names:
        raise C.IncompatibleBasis(
            "CALIBRATION_VELOCITY_CHANNEL_MISSING: no channel is Pa per normal velocity, so "
            "drive() has nothing to convert")
    if len(velocity_names) > 1:
        raise C.DataQualityError(
            f"CALIBRATION_VELOCITY_CHANNEL_AMBIGUOUS: {velocity_names} are all Pa per normal "
            "velocity and one driver/throat can only drive one of them; name the channel with "
            "provenance velocity_channel")
    velocity_channel = velocity_names[0]

    per_volt = vt / volts
    if not np.all(np.isfinite(per_volt)) or np.any(np.abs(per_volt) == 0.0):
        raise C.DataQualityError(
            "THROAT_VELOCITY_ZERO: the per-volt throat velocity has a non-finite or zero sample")

    channels: dict[str, dict[str, Any]] = {}
    channel_reference_v: dict[str, float] = {}
    channel_reference_source: dict[str, str] = {}
    for name in names:
        basis = response.excitation_bases[name]
        if name == velocity_channel:
            transfer = per_volt
        elif basis.per_input == "V_rms":
            reference, reference_source = _voltage_reference(provenance, name, response)
            channel_reference_v[name] = reference
            channel_reference_source[name] = reference_source
            transfer = np.full(len(grid), 1.0 / reference, dtype=np.complex128)
        else:  # pragma: no cover - SourceBasis only allows the two literals
            raise C.IncompatibleBasis(
                f"channel {name!r} per_input {basis.per_input!r} has no drive() conversion")
        channels[name] = {
            "input_unit": basis.per_input,
            "output_unit": "Pa",
            "target_per_input": "V_rms",
            "freq_hz": list(grid),
            "transfer_re": [float(v) for v in np.real(transfer)],
            "transfer_im": [float(v) for v in np.imag(transfer)],
            "delay_ms": 0.0,
            "gain_db": 0.0,
        }

    impedance_provenance = str(provenance.get("impedance_provenance", "standalone_isolated_horn"))
    installed_field = response.fidelity in ("INSTALLED_EXTERIOR_BEM", "COUPLED_VENTED_FEM_BEM_LEM")
    quality = provenance.get("quality")
    if quality is None:
        quality = ("APPROXIMATION"
                   if impedance_provenance.startswith("standalone") and installed_field
                   else "DRIVER_INFORMED")

    stated = dict(provenance.get("assumptions") or {})
    stated.setdefault("driver_id", str(driver_id))
    stated.setdefault("drive_volts_rms", volts)
    stated.setdefault("display_reference_v", BL_DEFAULT_REFERENCE_V)
    stated.setdefault("delay_ms", 0.0)
    stated.setdefault("gain_db", 0.0)
    stated.setdefault("interpolation",
                      "none (exact grid)" if interpolation == "exact"
                      else f"{interpolation} in {INTERPOLATION_AXIS}, bounded, no extrapolation")
    stated.setdefault("baffle_non_ideality", "not modelled by drive(); declared, not captured")
    stated.setdefault(
        "horn_impedance", f"{impedance_provenance} (specific z_throat conj'ed by "
                          "driver/compression._load_impedance to exp(+j omega t), scaled rho*c/A)")
    if impedance_provenance.startswith("standalone") and installed_field:
        stated.setdefault(
            "standalone_horn_impedance_on_installed_field",
            "APPROXIMATION: the isolated-horn throat impedance is applied to an installed field; "
            "baffle/cabinet loading and the coupling to the woofer are not captured")
    if channel_reference_v:
        stated.setdefault("channel_reference_v", dict(channel_reference_v))
        stated.setdefault("channel_reference_v_source", dict(channel_reference_source))

    provenance_out = dict(provenance)
    provenance_out.setdefault("method", "driver.compression.drive -> throat velocity per volt")
    provenance_out.setdefault("driver_id", str(driver_id))
    provenance_out.setdefault("impedance_provenance", impedance_provenance)
    provenance_out.setdefault("target_per_input", "V_rms")
    provenance_out.setdefault("reference_v_rms", 1.0)

    # Scenario (additive): declare the driver-transfer source honestly and check the installed
    # asset identity when the caller supplied it. Neither key is added for a legacy call, so an
    # existing record keeps its exact provenance (and therefore its calibration_id).
    resolved_scenario = None if scenario is None else str(scenario).strip().upper()
    declared_source = provenance.get("driver_transfer_source")
    resolved_source = (str(declared_source).strip().lower() if declared_source is not None
                       else _infer_driver_transfer_source(provenance))
    if resolved_scenario is not None:
        if resolved_source is not None:
            provenance_out.setdefault("driver_transfer_source", resolved_source)
        if impedance_source is not None:
            receipt = require_installed_asset_matches(
                impedance_source=impedance_source, response=response,
                expected_identities=identities)
            stated.setdefault("installed_asset_check", {
                "verdict": receipt["verdict"],
                "checked_keys": list(receipt["checked_keys"]),
            })
            provenance_out.setdefault("installed_asset_check", receipt["verdict"])
        else:
            stated.setdefault(
                "installed_asset_check",
                "NOT_PERFORMED: no installed-asset/mesh identity was declared for the horn whose "
                "standalone impedance produced this transfer; a fixed path is not a match")

    record = CalibrationRecord(
        kind="driver_informed",
        channels=channels,
        frequencies_hz=grid,
        reference_v_rms=1.0,
        polarity=int(provenance.get("polarity", 1)),
        time_convention=C.TIME_CONVENTION,
        validity_band_hz=(float(validity_band_hz[0]), float(validity_band_hz[1])),
        quality=str(quality),
        provenance=provenance_out,
        identities=dict(identities),
        assumptions=stated,
        interpolation=interpolation,
        scenario=resolved_scenario,
    )
    # Structural check only (phase, channel set, input units, shapes): the band/grid decision is
    # made by ``validate_calibration`` at application time, so a record built from the full-band
    # response can be applied to an in-band subset without resampling the solve.
    _check_channels_against_response(response, record)
    return record


# --------------------------------------------------------------------------- scenario builders

def _complex_number(value: Any, what: str) -> complex:
    """One declared complex scalar from ``complex``, ``(re, im)`` or ``{"re": .., "im": ..}``."""
    if isinstance(value, Mapping):
        if "re" not in value or "im" not in value:
            raise C.DataQualityError(f"{what} mapping needs 're' and 'im', got {value!r}")
        re_part, im_part = value["re"], value["im"]
    elif isinstance(value, (tuple, list)):
        if len(value) != 2:
            raise C.DataQualityError(f"{what} pair must be (re, im), got {value!r}")
        re_part, im_part = value[0], value[1]
    elif isinstance(value, complex):
        re_part, im_part = value.real, value.imag
    else:
        re_part, im_part = value, 0.0
    out = complex(_canonical_number(re_part, f"{what} real part"),
                  _canonical_number(im_part, f"{what} imaginary part"))
    if out == 0.0:
        raise C.DataQualityError(f"{what} must be non-zero; a zero unit coefficient is not a "
                                 "calibration")
    return out


def _channel_coefficients(coefficient: Any, names: tuple[str, ...]) -> dict[str, complex]:
    if isinstance(coefficient, Mapping):
        keys = {str(key) for key in coefficient}
        missing = [name for name in names if name not in keys]
        extra = sorted(keys - set(names))
        if missing or extra:
            raise C.DataQualityError(
                f"CALIBRATION_SCENARIO_COEFFICIENT_CHANNEL_SET: declared coefficient covers "
                f"{sorted(keys)}, response excitations are {list(names)}; missing {missing}, "
                f"extra {extra}")
        return {name: _complex_number(coefficient[name], f"coefficient[{name!r}]")
                for name in names}
    value = _complex_number(coefficient, "coefficient")
    return {name: value for name in names}


def unit_normalized_record(*, response: C.SystemResponse, coefficient: Any,
                           identities: Mapping[str, str],
                           validity_band_hz: tuple[float, float],
                           target_per_input: str = "V_rms",
                           description: str = "",
                           assumptions: Mapping[str, Any] | None = None,
                           provenance: Mapping[str, Any] | None = None,
                           polarity: int = 1,
                           interpolation: str = "exact") -> CalibrationRecord:
    """Build a ``GEOMETRY_NORMALIZED`` sandbox record from ONE declared complex coefficient.

    ``coefficient`` is a complex scalar (or ``(re, im)`` / ``{"re", "im"}`` / per-excitation
    mapping). Every channel is multiplied by that declared constant, so the record is a *unit*
    normalization, not a modelled transfer: no absolute SPL, sensitivity, efficiency or driver
    claim is produced (``spl_policy == "RELATIVE_ONLY"``). ``assumptions["declared_coefficient"]``
    is emitted per channel and re-checked at construction
    (:func:`check_scenario`), so a frequency-varying or mis-declared transfer is refused.
    """
    if response.p_by_excitation is None or not response.excitation_names:
        raise C.PhaseUnavailable(PHASE_REFUSAL)
    if target_per_input not in CALIBRATION_TARGETS:
        raise C.IncompatibleBasis(
            f"target_per_input must be one of {CALIBRATION_TARGETS}, got {target_per_input!r}")
    names = tuple(str(name) for name in response.excitation_names)
    grid = _response_grid(response)
    values = _channel_coefficients(coefficient, names)

    channels: dict[str, dict[str, Any]] = {}
    declared: dict[str, dict[str, Any]] = {}
    for name in names:
        value = values[name]
        basis = response.excitation_bases[name]
        channels[name] = {
            "input_unit": basis.per_input,
            "output_unit": "Pa",
            "target_per_input": target_per_input,
            "freq_hz": list(grid),
            "transfer_re": [float(value.real)] * len(grid),
            "transfer_im": [float(value.imag)] * len(grid),
            "delay_ms": 0.0,
            "gain_db": 0.0,
        }
        declared[name] = {
            "re": float(value.real),
            "im": float(value.imag),
            "magnitude": float(abs(value)),
            "phase_deg": float(np.degrees(np.angle(value))),
            "description": str(description),
        }

    stated = dict(assumptions or {})
    stated.setdefault("declared_coefficient", declared)
    stated.setdefault(
        "normalization",
        f"unit-normalized to {target_per_input} by one declared complex coefficient per channel; "
        "no absolute level, sensitivity or efficiency is implied")
    stated.setdefault(
        "absolute_spl",
        "NOT CLAIMED: scenario GEOMETRY_NORMALIZED is a geometry/unit sandbox, not a level "
        "calibration")

    provenance_out = dict(provenance or {})
    provenance_out.setdefault(
        "method", "declared unit-normalized complex coefficient (geometry sandbox)")

    record = CalibrationRecord(
        kind="user_complex",
        channels=channels,
        frequencies_hz=grid,
        reference_v_rms=1.0,
        polarity=polarity,
        time_convention=C.TIME_CONVENTION,
        validity_band_hz=(float(validity_band_hz[0]), float(validity_band_hz[1])),
        quality="APPROXIMATION",
        provenance=provenance_out,
        identities=dict(identities),
        assumptions=stated,
        interpolation=interpolation,
        scenario="GEOMETRY_NORMALIZED",
    )
    _check_channels_against_response(response, record)
    return record


# --------------------------------------------------------------------------- installed asset

#: Keys treated as numeric when two physical identities are compared.
_NUMERIC_IDENTITY_KEYS: tuple[str, ...] = (
    "throat_area_m2", "sd_area_m2", "area_m2", "distance_m",
)


def installed_asset_identity(response: C.SystemResponse, *,
                             expected_identities: Mapping[str, Any] | None = None
                             ) -> dict[str, Any]:
    """The installed asset's declared physical identity, collected from *response* alone.

    Sources, in order: an explicit ``physics_provenance["installed_asset"]`` mapping stamped by
    the builder, the Boundary Lab result identity the response carries, the caller's own case
    facts (``expected_identities``, which are authoritative and must not contradict the response),
    and the channel bases' ``source_geometry_hash`` (all channels must declare the same one).
    """
    identity: dict[str, Any] = {}
    provenance = dict(response.physics_provenance or {})
    declared = provenance.get("installed_asset")
    if isinstance(declared, Mapping):
        identity.update({str(key): value for key, value in declared.items()})
    for key, value in _derived_identities(response).items():
        identity.setdefault(key, value)
    for key, value in dict(expected_identities or {}).items():
        key = str(key)
        if key in identity and str(identity[key]) != str(value):
            raise C.IncompatibleBasis(
                f"{INSTALLED_ASSET_TOKEN}: caller declares {key}={value!r} but the response "
                f"declares {identity[key]!r}")
        identity[key] = value
    hashes = {str(basis.source_geometry_hash)
              for basis in dict(response.excitation_bases).values()
              if basis.source_geometry_hash}
    if len(hashes) > 1:
        raise C.IncompatibleBasis(
            f"{INSTALLED_ASSET_TOKEN}: response channels declare different source geometries "
            f"{sorted(hashes)}; one installed asset cannot have two")
    if hashes:
        value = hashes.pop()
        existing = identity.get("source_geometry_hash")
        if existing is not None and str(existing) != value:
            raise C.IncompatibleBasis(
                f"{INSTALLED_ASSET_TOKEN}: response provenance declares source_geometry_hash "
                f"{existing!r} but its channels declare {value!r}")
        identity.setdefault("source_geometry_hash", value)
    return identity


def require_installed_asset_matches(*, impedance_source: Mapping[str, Any],
                                    response: C.SystemResponse | None = None,
                                    installed_identity: Mapping[str, Any] | None = None,
                                    expected_identities: Mapping[str, Any] | None = None
                                    ) -> dict[str, Any]:
    """Refuse to apply a standalone horn impedance to a differently identified installed asset.

    ``impedance_source`` declares the horn whose standalone (isolated) ``z_throat`` produced the
    driver transfer (e.g. ``{"design_hash": ..., "mesh_sha256": ..., "source_group": ...}``); the
    installed identity comes from *response* (see :func:`installed_asset_identity`) and/or an
    explicit ``installed_identity``. Only keys declared on BOTH sides are comparable.

    Refusals (never a silent pass, no fixed path implied):

    * any comparable key disagrees -> ``IncompatibleBasis`` with token
      :data:`INSTALLED_ASSET_TOKEN`;
    * nothing is comparable (no shared key) -> ``DataQualityError`` with token
      :data:`INSTALLED_ASSET_UNVERIFIED_TOKEN`, because "no evidence" is not "matches".

    Returns a receipt ``{"verdict": "MATCHED", "checked_keys": [...], "matched": {...}, ...}``.
    """
    source = {str(key): value for key, value in dict(impedance_source or {}).items()}
    if not source:
        raise C.DataQualityError(
            f"{INSTALLED_ASSET_UNVERIFIED_TOKEN}: the impedance source declares no physical "
            "identity (design hash / mesh hash / geometry hash / source group), so a fixed path "
            "or an unnamed horn cannot be matched to the installed asset")
    installed: dict[str, Any] = {}
    if installed_identity is not None:
        installed.update({str(key): value for key, value in dict(installed_identity).items()})
    if response is not None:
        collected = installed_asset_identity(response, expected_identities=expected_identities)
        for key, value in collected.items():
            existing = installed.get(key)
            if existing is not None and str(existing) != str(value):
                raise C.IncompatibleBasis(
                    f"{INSTALLED_ASSET_TOKEN}: explicit installed identity {key}={existing!r} "
                    f"contradicts the response's {value!r}")
            installed.setdefault(key, value)
    elif expected_identities is not None:
        for key, value in dict(expected_identities).items():
            installed.setdefault(str(key), value)
    if not installed:
        raise C.DataQualityError(
            f"{INSTALLED_ASSET_UNVERIFIED_TOKEN}: no installed-asset identity was supplied "
            "(pass response=... or installed_identity=...); an unmatched standalone impedance "
            "may not be applied")

    compared: dict[str, Any] = {}
    mismatched: list[str] = []
    for key in sorted(source):
        if key not in installed:
            continue
        left, right = source[key], installed[key]
        if key in _NUMERIC_IDENTITY_KEYS and _is_number(left) and _is_number(right):
            same = math.isclose(float(left), float(right), rel_tol=1e-9, abs_tol=0.0)
        else:
            same = str(left) == str(right)
        compared[key] = {"impedance_source": left, "installed": right, "match": bool(same)}
        if not same:
            mismatched.append(key)
    if mismatched:
        detail = "; ".join(f"{key}: source {source[key]!r} != installed {installed[key]!r}"
                           for key in mismatched)
        raise C.IncompatibleBasis(
            f"{INSTALLED_ASSET_TOKEN}: the installed asset/mesh is not the horn whose standalone "
            f"impedance is being applied ({detail}); a fixed path is never a production default")
    if not compared:
        raise C.DataQualityError(
            f"{INSTALLED_ASSET_UNVERIFIED_TOKEN}: the impedance source keys {sorted(source)} and "
            f"the installed identity keys {sorted(installed)} share no comparable key; the match "
            "is unproven, not established")
    return {
        "verdict": "MATCHED",
        "checked_keys": sorted(compared),
        "matched": {key: compared[key]["installed"] for key in compared},
        "compared": compared,
        "impedance_source": source,
        "installed_identity": installed,
    }


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


# --------------------------------------------------------------------------- sensitivity

@dataclass(frozen=True)
class ScenarioEnvelope:
    """A declared, physically bounded perturbation envelope around one stored transfer.

    ``gain_db`` and ``delay_ms`` are ``(low, high)`` bounds that must contain ``0.0`` (the nominal
    transfer is one corner). The defaults are a *declared assumption*, not a measurement; a caller
    that wants a different envelope passes its own. Corners are the 3x3 cross of
    ``{low, 0, high}`` in each axis, enumerated deterministically.
    """

    gain_db: tuple[float, float] = DEFAULT_GAIN_ENVELOPE_DB
    delay_ms: tuple[float, float] = DEFAULT_DELAY_ENVELOPE_MS

    def __post_init__(self) -> None:
        object.__setattr__(self, "gain_db", _envelope_bounds(self.gain_db, "gain_db"))
        object.__setattr__(self, "delay_ms", _envelope_bounds(self.delay_ms, "delay_ms"))

    def corners(self) -> tuple[tuple[float, float], ...]:
        gains = _axis_values(self.gain_db)
        delays = _axis_values(self.delay_ms)
        return tuple((gain, delay) for gain in gains for delay in delays)

    def to_dict(self) -> dict[str, Any]:
        return {
            "gain_db": list(self.gain_db),
            "delay_ms": list(self.delay_ms),
            "corners": [list(corner) for corner in self.corners()],
        }


def _envelope_bounds(bounds: Any, what: str) -> tuple[float, float]:
    try:
        low, high = (float(bounds[0]), float(bounds[1]))
    except (TypeError, ValueError, IndexError):
        raise C.DataQualityError(
            f"SCENARIO_ENVELOPE_INVALID: {what} must be a (low, high) pair, got {bounds!r}") from None
    low = _canonical_number(low, f"{what} low")
    high = _canonical_number(high, f"{what} high")
    if low > high:
        raise C.DataQualityError(
            f"SCENARIO_ENVELOPE_INVALID: {what} low {low!r} > high {high!r}")
    if not (low <= 0.0 <= high):
        raise C.DataQualityError(
            f"SCENARIO_ENVELOPE_INVALID: {what} bounds {low!r}..{high!r} must contain 0.0 (the "
            "record's own declared transfer is the nominal corner)")
    return (low, high)


def _axis_values(bounds: tuple[float, float]) -> tuple[float, ...]:
    low, high = bounds
    values = sorted({low, 0.0, high})
    return tuple(float(value) for value in values)


def _band_rows(frequencies: np.ndarray, bands_hz: Any) -> list[tuple[tuple[float, float],
                                                                     np.ndarray]]:
    try:
        bands = [(band[0], band[1]) for band in bands_hz]
    except (TypeError, IndexError):
        raise C.DataQualityError(
            f"SCENARIO_BANDS_INVALID: bands_hz must be a sequence of (low, high) pairs, got "
            f"{bands_hz!r}") from None
    if not bands:
        raise C.DataQualityError("SCENARIO_BANDS_INVALID: at least one band is required")
    out: list[tuple[tuple[float, float], np.ndarray]] = []
    for low, high in bands:
        low = _canonical_number(low, "band low")
        high = _canonical_number(high, "band high")
        if not (0.0 < low <= high):
            raise C.DataQualityError(
                f"SCENARIO_BANDS_INVALID: band must be (low, high) with 0 < low <= high, got "
                f"{(low, high)!r}")
        rows = np.flatnonzero((frequencies >= low) & (frequencies <= high))
        if rows.size == 0:
            raise C.DataQualityError(
                f"SCENARIO_BAND_EMPTY: band [{low:g}, {high:g}] Hz contains no stored sample; "
                "refusing to report a spread over an empty band")
        out.append(((low, high), rows))
    return out


def scenario_sensitivity(response: C.SystemResponse, record: CalibrationRecord, *,
                         bands_hz: Any,
                         envelope: ScenarioEnvelope | None = None,
                         excitation: str | None = None,
                         observation_index: int = 0) -> dict[str, Any]:
    """Per-band spread of one stored case across a declared gain/delay scenario envelope.

    The chosen channel's complex transfer (the one whose driver/frequency shaping is uncertain) is
    multiplied by ``10**(gain_db/20) * exp(-j*2*pi*f*delay_ms*1e-3)`` at every envelope corner; the
    other channels and every stored field stay exactly as solved. Each band reports

    * ``level_spread_db`` - raw spread of the equal-level coherent sum (a scalar gain difference
      is *absorbable* by an adjustable level);
    * ``residual_level_spread_db`` - spread after removing each corner's own band mean (the
      frequency-dependent part a level control cannot absorb);
    * ``phase_spread_deg`` / ``residual_phase_spread_deg`` - the same split for the total's phase
      relative to the nominal corner, the residual being what no single time alignment absorbs.

    Nothing here is an absolute SPL: levels are ``dB relative to the band's own mean`` and the
    emitted policy is the record's scenario policy (never upgraded). The verdict is
    ``CONDITIONAL_ON_SCENARIO_ENVELOPE`` - this helper never says "stable".
    """
    if not isinstance(record, CalibrationRecord):
        raise C.DataQualityError(
            f"scenario_sensitivity expects a CalibrationRecord, got {type(record).__name__}")
    require_scenario_sum(record)
    validate_calibration(response, record)

    names = tuple(str(name) for name in response.excitation_names)
    if excitation is None:
        velocity = [name for name in names
                    if response.excitation_bases[name].per_input == "normal_velocity_mps"]
        if len(velocity) != 1:
            raise C.DataQualityError(
                "SCENARIO_EXCITATION_UNDECLARED: cannot pick the uncertain channel automatically "
                f"(normal-velocity channels: {velocity}); name it with excitation=...")
        excitation = velocity[0]
    excitation = str(excitation)
    if excitation not in names:
        raise C.DataQualityError(
            f"SCENARIO_EXCITATION_UNDECLARED: excitation {excitation!r} is not one of {list(names)}")

    assert response.p_by_excitation is not None            # guaranteed by validate_calibration
    frequencies = np.asarray(response.frequencies_hz, dtype=np.float64)
    fields = {name: np.asarray(response.p_by_excitation[name], dtype=np.complex128)
              for name in names}
    nobs = fields[names[0]].shape[1]
    index = int(observation_index)
    if not 0 <= index < nobs:
        raise C.DataQualityError(
            f"SCENARIO_OBSERVATION_INVALID: observation_index {index!r} is outside the response's "
            f"{nobs} observation(s)")

    transfers = {name: _channel_transfer(record, name) for name in names}
    fixed_total = np.zeros_like(fields[names[0]])
    for name in names:
        if name != excitation:
            fixed_total = fixed_total + fields[name] * transfers[name][:, None]

    env = ScenarioEnvelope() if envelope is None else envelope
    if not isinstance(env, ScenarioEnvelope):
        raise C.DataQualityError(
            f"scenario_sensitivity expects a ScenarioEnvelope, got {type(env).__name__}")
    corners = env.corners()
    nominal_index = corners.index((0.0, 0.0))               # guaranteed by the envelope rule

    totals = np.empty((len(corners), frequencies.size), dtype=np.complex128)
    for row, (gain_db, delay_ms) in enumerate(corners):
        factor = (10.0 ** (float(gain_db) / 20.0)
                  * np.exp(-2j * np.pi * frequencies * (float(delay_ms) * 1e-3)))
        total = fixed_total + fields[excitation] * (transfers[excitation] * factor)[:, None]
        totals[row] = total[:, index]

    nominal = totals[nominal_index]
    levels = 20.0 * np.log10(np.abs(totals) + 1e-300)        # relative dB; 1e-300 only avoids -inf
    # Phase of each corner relative to the nominal one, unwrapped along frequency so a genuine
    # full-cycle delay rotation is not reported as a 360 deg "spread".
    phase = np.degrees(np.unwrap(np.angle(totals * np.conj(nominal)), axis=1))

    bands: list[dict[str, Any]] = []
    for (low, high), rows in _band_rows(frequencies, bands_hz):
        band_levels = levels[:, rows]
        means = band_levels.mean(axis=1)
        residual = band_levels - means[:, None]
        band_phase = phase[:, rows]
        x = frequencies[rows] - float(frequencies[rows].mean())
        residual_phase = np.empty_like(band_phase)
        for row in range(band_phase.shape[0]):
            if x.size >= 2:
                slope, intercept = np.polyfit(x, band_phase[row], 1)
                residual_phase[row] = band_phase[row] - (slope * x + intercept)
            else:
                residual_phase[row] = band_phase[row] - band_phase[row].mean()
        worst_row, worst_col = np.unravel_index(int(np.argmax(band_levels)), band_levels.shape)
        best_row, best_col = np.unravel_index(int(np.argmin(band_levels)), band_levels.shape)
        bands.append({
            "band_hz": [low, high],
            "samples": int(rows.size),
            "level_spread_db": float(band_levels.max() - band_levels.min()),
            "residual_level_spread_db": float(residual.max() - residual.min()),
            "phase_spread_deg": float(band_phase.max() - band_phase.min()),
            "residual_phase_spread_deg": float(residual_phase.max() - residual_phase.min()),
            "absorbable_gain_db": float(means.max() - means.min()),
            "level_max_corner": {"gain_db": float(corners[worst_row][0]),
                                 "delay_ms": float(corners[worst_row][1]),
                                 "frequency_hz": float(frequencies[rows][worst_col])},
            "level_min_corner": {"gain_db": float(corners[best_row][0]),
                                 "delay_ms": float(corners[best_row][1]),
                                 "frequency_hz": float(frequencies[rows][best_col])},
        })

    worst_band = max(bands, key=lambda band: band["residual_level_spread_db"])
    scenario = scenario_of(record)
    spec = scenario_spec(scenario)
    return {
        "scenario": scenario,
        "scenario_label": spec.label,
        "scenario_spl_policy": spec.spl_policy,
        "absolute_spl": False,
        "watt_equivalent": False,
        "claim": "CONDITIONAL_ON_SCENARIO_ENVELOPE",
        "stable_claim": None,
        "calibration_id": calibration_id(record),
        "identities": dict(record.identities),
        "excitation": excitation,
        "observation_index": index,
        "envelope": env.to_dict(),
        "bands_hz": [[band["band_hz"][0], band["band_hz"][1]] for band in bands],
        "bands": bands,
        "worst_band_hz": list(worst_band["band_hz"]),
        "max_residual_level_spread_db": worst_band["residual_level_spread_db"],
        "max_residual_phase_spread_deg": max(
            band["residual_phase_spread_deg"] for band in bands),
        "max_level_spread_db": max(band["level_spread_db"] for band in bands),
        "levels": {
            "unit": "dB relative to each band's own mean (relative comparison only)",
            "absolute_spl": False,
        },
        "drive_reference": {
            "reference_v_rms": record.reference_v_rms,
            "display_reference_v": record.assumptions.get("display_reference_v"),
            "unit": "Pa per 1 V_rms (unit volt)",
            "watt_equivalent": False,
            "note": ("2.83 V RMS is a voltage display reference, not 1 W: it dissipates 1 W only "
                     "across a resistive 8 ohm load. No 1 W normalisation is applied and no "
                     "watt-normalised sensitivity is implied."),
        },
        "notes": [
            "Every number is conditional on the declared envelope; this is not a stability claim.",
            "No absolute SPL is reported for a hypothetical/synthetic record.",
            "A scalar level difference can be absorbed by an adjustable gain; the residual "
            "spread is the part no gain or single time alignment absorbs.",
        ],
    }
