"""Frozen HF band profiles for the 18 kHz broadband program (HF18K §4.2, §5.1).

A profile is a set of per-band solve identities: which frequencies are solved on which
mesh (``f_max_hz``, ``epw``).  It owns no solver, no GPU and no config key; the tools
that consume it (``tools/hf/hf_band_audit.py``) build ``MeshSpec``/``SolveSpec`` objects
with ``dataclasses.replace`` from the run config.

Identity rule: a profile id is a domain-separated content hash of the whole profile, so
changing an EPW, a frequency or an observation override changes the id.  The literal
``hf18k_ext_v1`` / ``hf18k_audit_v1`` names are NOT defined here: WP-7 writes them once,
after the WP-6 rules fix ``EPW_A``/``EPW_B``/``EPW_REF`` (HF18K §5.7).  Until then only
the ``*_draft`` builders exist.

Frequencies (HF18K §4.2):

* 6 points per octave: ``round(8000 * 2**(k/6), 2)``, k = 0..7 ->
  8000.00, 8979.70, 10079.37, 11313.71, 12699.21, 14254.38, 16000.00, 17959.39 Hz.
  Band A is k = 0..4, band B is k = 4..7 (band B repeats 12699.21 on purpose: it is
  the A/B seam sample).
* the audit draft adds 24 points per octave (``round(8000 * 2**(k/24), 2)``, k = 0..28)
  plus three pinned off-grid half-step points, 8850.96 / 11814.61 / 15770.61 Hz.
  A seeded random draw was rejected at review because it could put a point on the grid;
  these three are literal constants and the test pins them by value.
* ``rough_full_draft`` keeps the ext frequencies and adds the run's own legacy ``<=``
  8 kHz grid, re-meshed at ``epw_low``.  That band's frequency list is not a constant of
  the profile (each run has its own legacy grid), so ``freqs_hz`` is None and
  ``freqs_source`` says the consumer must fill it from the run config.  Its
  ``balloon_points`` override is 0: the rough pass uses cuts only (WP-R).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping

from ..metrics.evidence import artifact_id

__all__ = [
    "HF_BAND_DOF_MAX", "HF_BAND_LO_HZ", "HF_BAND_HI_HZ",
    "EXT_BAND_A_TOP_HZ", "EXT_FREQS_HZ", "EXT_BAND_A_FREQS_HZ", "EXT_BAND_B_FREQS_HZ",
    "AUDIT_FREQS_HZ", "AUDIT_OFFGRID_FREQS_HZ",
    "AUDIT_BAND_A_FREQS_HZ", "AUDIT_BAND_B_FREQS_HZ",
    "FREQS_SOURCE_LITERAL", "FREQS_SOURCE_RUN_LEGACY_LE_8KHZ",
    "HFBand", "HFProfile",
    "hf18k_ext_draft", "hf18k_audit_draft", "rough_full_draft", "hf_bands",
]

#: Per-band DOF guard (HF18K §4.2): below the measured 23,850 fit, ~3.5 % margin.
#: A band above this is refused with a typed status; this is a profile resource guard,
#: not a change to any config dof cap.
HF_BAND_DOF_MAX = 23000

#: The scored HF report band (HF18K §4.3).  Band C (audit only) sits above it.
HF_BAND_LO_HZ = 8000.0
HF_BAND_HI_HZ = 17959.39

#: The A/B split frequency, shared by both bands as the seam sample.
EXT_BAND_A_TOP_HZ = 12699.21

FREQS_SOURCE_LITERAL = "literal"
FREQS_SOURCE_RUN_LEGACY_LE_8KHZ = "run_legacy_le_8khz"
_FREQS_SOURCES = (FREQS_SOURCE_LITERAL, FREQS_SOURCE_RUN_LEGACY_LE_8KHZ)

#: 6 points per octave, 8,000-17,959.39 Hz (HF18K §4.2).
EXT_FREQS_HZ: tuple[float, ...] = tuple(
    round(8000.0 * 2.0 ** (k / 6.0), 2) for k in range(8))
EXT_BAND_A_FREQS_HZ: tuple[float, ...] = EXT_FREQS_HZ[:5]
EXT_BAND_B_FREQS_HZ: tuple[float, ...] = EXT_FREQS_HZ[4:]

#: 24 points per octave (HF18K §4.2), k = 0..28.
AUDIT_FREQS_HZ: tuple[float, ...] = tuple(
    round(8000.0 * 2.0 ** (k / 24.0), 2) for k in range(29))

#: Pinned off-grid half-step points (k = 3, 13, 23 at ``(k + 0.5) / 24``).  Literal
#: values, NOT recomputed: a floating-point change must be a reviewed constant change.
AUDIT_OFFGRID_FREQS_HZ: tuple[float, ...] = (8850.96, 11814.61, 15770.61)

AUDIT_BAND_A_FREQS_HZ: tuple[float, ...] = tuple(sorted(
    [f for f in AUDIT_FREQS_HZ if f <= EXT_BAND_A_TOP_HZ]
    + [AUDIT_OFFGRID_FREQS_HZ[0], AUDIT_OFFGRID_FREQS_HZ[1]]))
AUDIT_BAND_B_FREQS_HZ: tuple[float, ...] = tuple(sorted(
    [f for f in AUDIT_FREQS_HZ if f >= EXT_BAND_A_TOP_HZ]
    + [AUDIT_OFFGRID_FREQS_HZ[2]]))


def _finite(value: Any, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{where} must be a finite number, got {value!r}")
    out = float(value)
    if not math.isfinite(out):
        raise ValueError(f"{where} must be a finite number, got {value!r}")
    return out


def _positive(value: Any, where: str) -> float:
    out = _finite(value, where)
    if out <= 0.0:
        raise ValueError(f"{where} must be > 0, got {value!r}")
    return out


@dataclass(frozen=True)
class HFBand:
    """One solved band: a frequency list on a mesh that resolves ``f_max_hz`` at ``epw``.

    ``freqs_hz`` is ``None`` only when ``freqs_source`` says the consumer must supply the
    run's own grid (``run_legacy_le_8khz``).  A literal band is strictly increasing,
    finite and entirely at or below its own ``f_max_hz``.
    """

    name: str
    freqs_hz: tuple[float, ...] | None
    f_max_hz: float
    epw: float
    freqs_source: str = FREQS_SOURCE_LITERAL

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("HFBand.name must be a non-empty string")
        source = str(self.freqs_source)
        if source not in _FREQS_SOURCES:
            raise ValueError(f"HFBand {self.name!r}: freqs_source must be one of "
                             f"{list(_FREQS_SOURCES)}, got {self.freqs_source!r}")
        f_max = _positive(self.f_max_hz, f"HFBand {self.name!r}.f_max_hz")
        epw = _positive(self.epw, f"HFBand {self.name!r}.epw")
        object.__setattr__(self, "f_max_hz", f_max)
        object.__setattr__(self, "epw", epw)
        object.__setattr__(self, "freqs_source", source)

        if source == FREQS_SOURCE_LITERAL:
            if self.freqs_hz is None:
                raise ValueError(f"HFBand {self.name!r}: a literal band needs freqs_hz")
            freqs = tuple(_positive(f, f"HFBand {self.name!r}.freqs_hz[{i}]")
                          for i, f in enumerate(self.freqs_hz))
            if not freqs:
                raise ValueError(f"HFBand {self.name!r}: freqs_hz must not be empty")
            if any(b <= a for a, b in zip(freqs, freqs[1:])):
                raise ValueError(f"HFBand {self.name!r}: freqs_hz must be strictly increasing")
            if freqs[-1] > f_max * (1.0 + 1e-9):
                raise ValueError(
                    f"HFBand {self.name!r}: solved frequency {freqs[-1]:g} Hz is above the "
                    f"mesh f_max_hz {f_max:g} Hz")
            object.__setattr__(self, "freqs_hz", freqs)
        else:
            if self.freqs_hz is not None:
                raise ValueError(
                    f"HFBand {self.name!r}: freqs_source={source!r} takes the run's grid; "
                    "freqs_hz must be None")
            if abs(f_max - 8000.0) > 1e-9:
                raise ValueError(
                    f"HFBand {self.name!r}: the run legacy band is <= 8 kHz; f_max_hz must "
                    f"be 8000.0, got {f_max:g}")


def _band_payload(band: HFBand) -> dict:
    return {
        "name": band.name,
        "freqs_hz": None if band.freqs_hz is None else [float(f) for f in band.freqs_hz],
        "f_max_hz": float(band.f_max_hz),
        "epw": float(band.epw),
        "freqs_source": band.freqs_source,
    }


@dataclass(frozen=True)
class HFProfile:
    """A named set of bands plus the resource guard and observation overrides.

    ``profile_id`` is ``<family>_<content digest>``.  ``observation_overrides`` is
    inherited by the caller and may carry ``angle_count``, ``distance_m`` or
    ``balloon_points`` (HF18K §4.2); it is part of the content id because it changes the
    solved response.
    """

    profile_id: str
    bands: tuple[HFBand, ...]
    dof_max: int
    observation_overrides: Mapping[str, Any]

    def __post_init__(self) -> None:
        if not isinstance(self.profile_id, str) or not self.profile_id:
            raise ValueError("HFProfile.profile_id must be a non-empty string")
        bands = tuple(self.bands)
        if not bands:
            raise ValueError("HFProfile.bands must not be empty")
        if not all(isinstance(b, HFBand) for b in bands):
            raise TypeError("HFProfile.bands must contain HFBand objects")
        names = [b.name for b in bands]
        if len(set(names)) != len(names):
            raise ValueError(f"HFProfile.bands has duplicate names: {names}")
        if isinstance(self.dof_max, bool) or not isinstance(self.dof_max, int):
            raise ValueError(f"HFProfile.dof_max must be an integer, got {self.dof_max!r}")
        if self.dof_max <= 0:
            raise ValueError(f"HFProfile.dof_max must be > 0, got {self.dof_max!r}")
        if not isinstance(self.observation_overrides, Mapping):
            raise TypeError("HFProfile.observation_overrides must be a mapping")
        object.__setattr__(self, "bands", bands)
        object.__setattr__(self, "observation_overrides", dict(self.observation_overrides))


def _make_profile(family: str, bands: list[HFBand], observation_overrides: dict) -> HFProfile:
    payload = {
        "family": family,
        "bands": [_band_payload(b) for b in bands],
        "dof_max": int(HF_BAND_DOF_MAX),
        "observation_overrides": dict(observation_overrides),
    }
    profile_id = f"{family}_{artifact_id('hf.profile', payload)}"
    return HFProfile(profile_id=profile_id, bands=tuple(bands),
                     dof_max=int(HF_BAND_DOF_MAX),
                     observation_overrides=dict(observation_overrides))


def hf18k_ext_draft(epw_a, epw_b) -> HFProfile:
    """Draft ``hf_ext`` profile: bands A/B at the caller's WP-6 EPW values.

    Band B deliberately repeats ``12699.21`` Hz: it is the A/B seam sample, compared
    against band A's own solve of the same frequency (HF18K §4.2).
    """
    epw_a_f = _positive(epw_a, "hf18k_ext_draft.epw_a")
    epw_b_f = _positive(epw_b, "hf18k_ext_draft.epw_b")
    bands = [
        HFBand("A", EXT_BAND_A_FREQS_HZ, EXT_BAND_A_TOP_HZ, epw_a_f),
        HFBand("B", EXT_BAND_B_FREQS_HZ, HF_BAND_HI_HZ, epw_b_f),
    ]
    return _make_profile("hf18k_ext_draft", bands, {})


def hf18k_audit_draft(epw_ref) -> HFProfile:
    """Draft ``hf_audit`` profile: 24 points/octave plus the three pinned off-grid points.

    Both bands use ``epw_ref`` (HF18K §4.2).  The three off-grid frequencies are literal
    module constants; the test pins them by value.
    """
    epw = _positive(epw_ref, "hf18k_audit_draft.epw_ref")
    bands = [
        HFBand("A", AUDIT_BAND_A_FREQS_HZ, EXT_BAND_A_TOP_HZ, epw),
        HFBand("B", AUDIT_BAND_B_FREQS_HZ, HF_BAND_HI_HZ, epw),
    ]
    return _make_profile("hf18k_audit_draft", bands, {})


def rough_full_draft(epw_low, epw_a, epw_b) -> HFProfile:
    """Draft rough full-band profile (WP-R): legacy <= 8 kHz at ``epw_low`` + ext HF bands.

    The legacy band's frequencies are the run's own (``freqs_hz=None``,
    ``freqs_source="run_legacy_le_8khz"``): a profile cannot know a run's screen grid.
    ``balloon_points=0`` because the rough pass uses cuts only (HF18K §13.2).
    """
    low = _positive(epw_low, "rough_full_draft.epw_low")
    epw_a_f = _positive(epw_a, "rough_full_draft.epw_a")
    epw_b_f = _positive(epw_b, "rough_full_draft.epw_b")
    bands = [
        HFBand("legacy_le_8khz", None, HF_BAND_LO_HZ, low,
               freqs_source=FREQS_SOURCE_RUN_LEGACY_LE_8KHZ),
        HFBand("A", EXT_BAND_A_FREQS_HZ, EXT_BAND_A_TOP_HZ, epw_a_f),
        HFBand("B", EXT_BAND_B_FREQS_HZ, HF_BAND_HI_HZ, epw_b_f),
    ]
    return _make_profile("rough_full_draft", bands, {"balloon_points": 0})


def hf_bands(profile: HFProfile) -> tuple[HFBand, ...]:
    """The profile's HF (>= 8 kHz) literal bands, in profile order.

    The rough profile's legacy band has no literal frequencies and is excluded; a future
    band C stays in (``hf_report.compute`` clips its report band to 8000-17959.39 Hz).
    """
    if not isinstance(profile, HFProfile):
        raise TypeError("hf_bands: HFProfile required")
    out = []
    for band in profile.bands:
        if band.freqs_source != FREQS_SOURCE_LITERAL or not band.freqs_hz:
            continue
        if float(band.freqs_hz[0]) >= HF_BAND_LO_HZ * (1.0 - 1e-9):
            out.append(band)
    return tuple(out)
