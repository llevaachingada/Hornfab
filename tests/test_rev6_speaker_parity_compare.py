"""Parity comparison: sample-to-sample only, and why fast phase forbids interpolation.

CPU only.  Guards the fix that made the S1 parity test meaningful: the earlier tool solved the
half model on the 28-point search grid and interpolated the stored 51-point complex pressure
between samples where the phase moves up to ~180 deg per step.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
_TOOL = ROOT / "tools" / "system" / "speaker_solve_parity.py"


def _load_tool():
    spec = importlib.util.spec_from_file_location("speaker_solve_parity_under_test", _TOOL)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


P = _load_tool()
ANGLES = np.linspace(-90.0, 90.0, 73)


def _fields(freqs, pressure):
    return {
        "freqs_hz": np.asarray(freqs, float),
        "angles_deg": ANGLES.copy(),
        "channel_tags": np.array([2, 3, 4]),
        "pressure": np.asarray(pressure, complex),
    }


def _fast_phase_pressure(freqs, tags=3, planes=2):
    """|p| = 1 everywhere, phase advancing by pi per sample (180 deg per frequency step)."""
    phase = np.pi * np.arange(len(freqs), dtype=float)
    p = np.exp(1j * phase)[:, None, None, None] * np.ones((1, tags, planes, len(ANGLES)))
    return p


def test_differing_grids_are_refused_not_interpolated():
    stored = _fields([100.0, 200.0, 400.0], _fast_phase_pressure([100.0, 200.0, 400.0]))
    half = _fields([100.0, 200.5, 400.0], _fast_phase_pressure([100.0, 200.5, 400.0]))
    with pytest.raises(ValueError, match="refusing to interpolate"):
        P.compare_half_to_stored(half, stored)


def test_identical_fields_compare_exactly():
    freqs = np.array([300.0, 400.0, 800.0, 1600.0, 3150.0])
    p = _fast_phase_pressure(freqs)
    out = P.compare_half_to_stored(_fields(freqs, p), _fields(freqs, p))
    assert out["interpolated_reference"] is False and out["sample_to_sample"] is True
    for tag in out["channels"].values():
        for entry in tag.values():
            assert entry["on_axis_max_abs_db"] == pytest.approx(0.0, abs=1e-9)
            assert entry["rms60_max_db"] == pytest.approx(0.0, abs=1e-9)
            assert entry["beamwidth_max_deg"] == pytest.approx(0.0, abs=1e-9)


def test_fast_phase_makes_complex_interpolation_meaningless():
    """The documented reason for the fix: a 180 deg step interpolates to a null, not a level."""
    k0, k1 = np.array([1000.0]), np.array([1122.462])      # one 1/12-octave step
    p0, p1 = np.exp(0j), np.exp(1j * np.pi)                # 180 deg apart
    midpoint = float(np.sqrt(k0[0] * k1[0]))               # log-frequency midpoint
    w = (np.log(midpoint) - np.log(k0[0])) / (np.log(k1[0]) - np.log(k0[0]))
    interpolated = (1.0 - w) * p0 + w * p1
    true_magnitude_db = P._db(np.array([np.exp(0.5j * np.pi)]))[0]
    interpolated_db = P._db(np.array([interpolated]))[0]
    assert true_magnitude_db == pytest.approx(0.0, abs=1e-12)
    assert interpolated_db < -20.0                          # catastrophic level error
    assert abs(interpolated_db - true_magnitude_db) > 20.0


def test_thresholds_are_the_pinned_ones():
    assert P.ON_AXIS_MAX_DB == 0.3
    assert P.RMS60_MAX_DB == 0.5
    assert P.BEAMWIDTH_MAX_DEG == 1.5
