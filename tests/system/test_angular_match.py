"""Adversarial + analytic-oracle tests for the WP1 angular-match research overlay.

Lane C, docs/handoffs/HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md WP1.
Nothing here touches a solver, GPU, mesher or Boundary Lab.  The piston table and the two-source
interference numbers are independent analytic oracles; the overlay is a report-only research
metric, not a production objective and not an archive ranking.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import numpy as np
import pytest
from scipy.optimize import brentq
from scipy.special import j1

from hornlab_search.constants import C_AIR
from hornlab_search.system import angular_match as A
from hornlab_search.system import compatibility as K
from hornlab_search.system import piston

# ---------------------------------------------------------------- helpers


def _a_from_sd_cm2(sd_cm2: float) -> float:
    return math.sqrt(float(sd_cm2) * 1e-4 / math.pi)


def _record(
    plane: str,
    freqs: np.ndarray,
    angles: np.ndarray,
    levels: np.ndarray,
    *,
    reference: str = "synthetic_declared_reference",
    reference_status: str = "declared",
    source: str = "synthetic",
    fidelity: str = "SYNTHETIC",
    null_mask: np.ndarray | None = None,
) -> A.PatternRecord:
    levels = np.asarray(levels, dtype=float)
    if null_mask is None:
        null_mask = np.zeros(levels.shape, dtype=bool)
    return A.PatternRecord(
        plane=plane, freqs_hz=np.asarray(freqs, dtype=float),
        angles_deg=np.asarray(angles, dtype=float), levels_db=levels,
        null_mask=np.asarray(null_mask, dtype=bool), reference=reference,
        source=source, fidelity=fidelity, reference_status=reference_status)


def _flat_record(freqs, angles, value: float = 0.0, *, plane: str = "H") -> A.PatternRecord:
    levels = np.full((len(freqs), len(angles)), float(value))
    return _record(plane, freqs, angles, levels)


def _piston_from_sd(plane: str, freqs, angles, sd_cm2: float) -> A.PatternRecord:
    return A.piston_record(plane, freqs, angles, _a_from_sd_cm2(sd_cm2))


# ---------------------------------------------------------------- 1. analytic piston oracle


# Handoff table §2.1: D at 900 Hz for 30/45/60 deg and the -6 dB frequency landmarks.
_TABLE = {
    "10PR320": {"sd": 347.0, "d30": -0.83, "d45": -1.68, "d60": -2.57,
                "f_first6": 1151.0, "f_80deg": 1790.0},
    "12PR300": {"sd": 533.0, "d30": -1.28, "d45": -2.64, "d60": -4.07,
                "f_first6": 928.0, "f_80deg": 1444.0},
}


def _closed_form_db(f: float, a: float, theta_deg: float) -> float:
    x = 2.0 * math.pi * f / C_AIR * a * math.sin(math.radians(theta_deg))
    if x == 0.0:
        return 0.0
    return 20.0 * math.log10(abs(2.0 * j1(x) / x))


def _minus6_x() -> float:
    """Independent root of 20log10|2J1(x)/x| = -6 on the first main lobe."""
    return brentq(lambda x: _closed_form_db_x(x) + 6.0, 0.5, 3.0, xtol=1e-14)


def _closed_form_db_x(x: float) -> float:
    return 0.0 if x == 0.0 else 20.0 * math.log10(abs(2.0 * j1(x) / x))


def test_piston_900hz_table_within_two_decimal_rounding() -> None:
    # The handoff table is quoted to 0.01 dB, so |error| <= 0.01 dB is the justified tolerance.
    for name, row in _TABLE.items():
        a = _a_from_sd_cm2(row["sd"])
        got = {30: float(piston.relative_level_db(900.0, a, 30.0)),
               45: float(piston.relative_level_db(900.0, a, 45.0)),
               60: float(piston.relative_level_db(900.0, a, 60.0))}
        assert got[30] == pytest.approx(row["d30"], abs=0.01), name
        assert got[45] == pytest.approx(row["d45"], abs=0.01), name
        assert got[60] == pytest.approx(row["d60"], abs=0.01), name
        # Independent closed form, not the module helper.
        for theta, key in ((30, "d30"), (45, "d45"), (60, "d60")):
            assert _closed_form_db(900.0, a, theta) == pytest.approx(row[key], abs=0.01)


def test_piston_minus6_landmarks_match_handoff_table() -> None:
    x0 = _minus6_x()
    # Tolerance rationale: the table's frequency landmarks are consistent with x ~= 2.215 while
    # the exact first crossing is x = 2.211785..., a 0.15 % rounding in x.  A 0.5 % relative
    # tolerance therefore covers the table's own rounding and nothing looser.
    for name, row in _TABLE.items():
        a = _a_from_sd_cm2(row["sd"])
        f_first6 = x0 * C_AIR / (2.0 * math.pi * a)
        f_80 = x0 * C_AIR / (2.0 * math.pi * a * math.sin(math.radians(40.0)))
        assert f_first6 == pytest.approx(row["f_first6"], rel=0.005), name
        assert f_80 == pytest.approx(row["f_80deg"], rel=0.005), name

        # The module's own first-crossing angle at those frequencies must agree with 90 and 40
        # degrees (the beamwidth is twice the half-angle).  Abs 0.5 deg is far below one grid step
        # of the module's 9001-point dense search.
        assert piston.first_minus6db_angle(f_first6, a) == pytest.approx(90.0, abs=0.5), name
        assert piston.first_minus6db_angle(f_80, a) == pytest.approx(40.0, abs=0.2), name


def test_piston_record_keeps_raw_null_as_floor_and_mask() -> None:
    a = _a_from_sd_cm2(347.0)
    x_zero = 3.831705970207512      # first zero of J1
    f_null = x_zero * C_AIR / (2.0 * math.pi * a * math.sin(math.radians(60.0)))
    rec = A.piston_record("H", [f_null], [0.0, 30.0, 60.0], a)
    assert rec.null_mask[0, 2] is np.True_ or bool(rec.null_mask[0, 2]) is True
    # The floored level is finite and sits on the declared floor; the null is NOT a measurement.
    assert math.isfinite(float(rec.levels_db[0, 2]))
    assert float(rec.levels_db[0, 2]) == pytest.approx(rec.floor_db, abs=0.0)
    report = piston.relative_report([f_null], a, np.array([0.0, 30.0, 60.0]))
    assert bool(report["null_mask"][2]) is True
    raw = float(piston._relative_values(  # noqa: SLF001 - deliberate raw check
        [f_null], a, np.array([0.0, 30.0, 60.0]), None, piston.REPORT_FLOOR_DB)[1][2])
    assert raw <= piston.NULL_FLAG_DB and raw < piston.REPORT_FLOOR_DB
    lm = A.level_mismatch(rec, a_m=a)
    assert lm.accepted is True
    assert lm.null_fraction is not None and lm.null_fraction > 0.0


# ---------------------------------------------------------------- 2. legacy bit parity


def test_e_level_is_bit_identical_to_legacy_shape_mismatch() -> None:
    freqs = np.array([400.0, 500.0, 630.0, 800.0, 1000.0, 1250.0, 1600.0])
    angles = np.arange(-30.0, 30.1, 5.0)
    a_m = _a_from_sd_cm2(347.0)
    rel = np.asarray(piston.relative_level_db(freqs[:, None], a_m, angles[None, :]), dtype=float)
    abs_levels = 94.0 + rel + 0.25 * np.sin(freqs[:, None] / 200.0 + angles[None, :] / 15.0)
    fp = K.make_fingerprint("H", freqs, angles, abs_levels, source="synthetic-parity")
    assert fp.accepted is True

    band = K.select_overlap_band(freqs, 800.0, half_octaves=2.0, min_freqs=3)
    assert band.accepted is True and len(band.freqs_hz) == freqs.size

    legacy = K.shape_mismatch(
        fp, a_m, 800.0, half_octaves=2.0, min_freqs=3,
        freq_weights=np.ones(len(band.freqs_hz)),
        dir_weights=np.ones(len(angles)))
    assert legacy.accepted is True and legacy.e_shape_db2 is not None

    record = A.PatternRecord.from_fingerprint(fp)
    overlay = A.level_mismatch(
        record, a_m=a_m, band=band,
        freq_weights=np.ones(len(band.freqs_hz)),
        dir_weights=np.ones(len(angles)))

    # Bit precision, not approximate: same floats, same operations, same order.
    assert overlay.e_level_db2 == legacy.e_shape_db2
    assert overlay.e_level_db == math.sqrt(legacy.e_shape_db2)
    assert overlay.freq_weight_rule == "caller_supplied"


# ---------------------------------------------------------------- 3. equal width / different lobe


def test_equal_width_different_lobe_is_detected_by_level_not_width() -> None:
    freqs = np.array([700.0, 800.0, 900.0, 1000.0, 1100.0])
    angles = np.arange(-60.0, 60.1, 1.0)
    base = np.zeros((freqs.size, angles.size))
    base[:, np.abs(angles) >= 41.0] = -10.0
    lobe = base.copy()
    lobe[:, (np.abs(angles) >= 50.0)] = -3.0      # same main lobe, elevated detached lobe

    rec_a = _record("H", freqs, angles, base)
    rec_b = _record("H", freqs, angles, lobe)

    width_a = A.main_lobe_transition(rec_a)
    width_b = A.main_lobe_transition(rec_b)
    assert width_a.accepted and width_b.accepted
    np.testing.assert_allclose(width_a.width_deg, width_b.width_deg, rtol=0.0, atol=1e-12)

    e_ab = A.level_mismatch(rec_b, reference=rec_a)
    assert e_ab.accepted is True
    assert e_ab.e_level_db is not None and e_ab.e_level_db > 0.0
    assert A.level_mismatch(rec_a, reference=rec_a).e_level_db == 0.0


# ---------------------------------------------------------------- 4. offset vs slope


def _offset_and_slope_records():
    freqs = np.array([400.0, 500.0, 630.0, 800.0, 1000.0])
    angles = np.array([-20.0, -10.0, 0.0, 10.0, 20.0])
    zeros = np.zeros((freqs.size, angles.size))
    offset = np.full_like(zeros, 3.0)
    lf = np.log2(freqs)
    slope_profile = 2.0 * (lf - lf.mean())
    sloped = np.repeat(slope_profile[:, None], angles.size, axis=1)
    return freqs, angles, zeros, offset, sloped


def test_constant_offset_has_zero_slope_and_nonzero_slope_is_seen() -> None:
    freqs, angles, zeros, offset, sloped = _offset_and_slope_records()
    ref = _record("H", freqs, angles, zeros)

    const = _record("H", freqs, angles, offset)
    const_level = A.level_mismatch(const, reference=ref)
    const_slope = A.slope_mismatch(const, ref, f_span_hz=(400.0, 1000.0))
    assert const_level.e_level_db == pytest.approx(3.0, abs=1e-12)
    assert const_slope.accepted is True
    assert const_slope.e_slope_db_per_oct == pytest.approx(0.0, abs=1e-12)
    assert const_slope.fit_residual_db == pytest.approx(0.0, abs=1e-12)

    sloped_rec = _record("H", freqs, angles, sloped)
    slope_level = A.level_mismatch(sloped_rec, reference=ref)
    slope_slope = A.slope_mismatch(sloped_rec, ref, f_span_hz=(400.0, 1000.0))
    # Zero mean offset but a real 2 dB/oct slope difference: E_slope carries new information.
    assert float(np.mean(sloped_rec.levels_db - ref.levels_db)) == pytest.approx(0.0, abs=1e-12)
    assert slope_level.e_level_db is not None and slope_level.e_level_db > 0.0
    assert slope_slope.e_slope_db_per_oct == pytest.approx(2.0, abs=1e-9)


def test_identical_inputs_are_exactly_zero() -> None:
    freqs = np.array([500.0, 630.0, 800.0, 1000.0])
    angles = np.arange(-20.0, 20.1, 10.0)
    levels = 0.5 * np.cos(np.radians(angles))[None, :] * np.ones((freqs.size, 1))
    rec = _record("H", freqs, angles, levels)
    assert A.level_mismatch(rec, reference=rec).e_level_db == 0.0
    sm = A.slope_mismatch(rec, rec, f_span_hz=(500.0, 1000.0))
    assert sm.accepted is True
    assert sm.e_slope_db_per_oct == 0.0


# ---------------------------------------------------------------- 5. nonuniform log weighting


def test_nonuniform_log_frequency_trapezoid_weighting() -> None:
    freqs = np.array([400.0, 1600.0, 1700.0, 1800.0])
    angles = np.array([-10.0, 0.0, 10.0])
    diffs = np.array([1.0, 1.0, 1.0, 9.0])
    levels = np.repeat(diffs[:, None], angles.size, axis=1)
    ref = _record("H", freqs, angles, np.zeros_like(levels))
    pat = _record("H", freqs, angles, levels)

    lm = A.level_mismatch(pat, reference=ref)
    lf = np.log2(freqs)
    w = np.empty(4)
    w[0] = (lf[1] - lf[0]) / 2.0
    w[3] = (lf[3] - lf[2]) / 2.0
    w[1] = (lf[2] - lf[0]) / 2.0
    w[2] = (lf[3] - lf[1]) / 2.0
    expected = math.sqrt(float(np.sum(w * diffs ** 2) / np.sum(w)))
    uniform = math.sqrt(float(np.mean(diffs ** 2)))

    assert lm.freq_weight_rule == "log2_trapezoid"
    assert lm.e_level_db == pytest.approx(expected, abs=1e-12)
    assert lm.e_level_db != pytest.approx(uniform, abs=1e-6)
    # Caller-supplied uniform weights reproduce the legacy mean-of-squares value.
    lm_uniform = A.level_mismatch(pat, reference=ref,
                                  freq_weights=np.ones(4), dir_weights=np.ones(3))
    assert lm_uniform.e_level_db == pytest.approx(uniform, abs=1e-12)


# ---------------------------------------------------------------- 6. reference honesty


def test_absent_and_null_reference_are_typed_refusals() -> None:
    freqs = np.array([500.0, 800.0, 1000.0])
    angles = np.array([-10.0, 0.0, 10.0])
    levels = np.zeros((3, 3))
    missing = _record("H", freqs, angles, levels, reference="")
    lm = A.level_mismatch(missing, a_m=0.105)
    assert lm.accepted is False
    assert any("REFERENCE_ABSENT" in r for r in lm.reasons)

    nulled = _record("H", freqs, angles, levels, reference_status="null")
    lm = A.level_mismatch(nulled, a_m=0.105)
    assert lm.accepted is False
    assert any("REFERENCE_NULL" in r for r in lm.reasons)

    pat = _record("H", freqs, angles, levels, reference="declared")
    lm = A.level_mismatch(pat, reference=nulled)
    assert lm.accepted is False
    assert any("REFERENCE_NULL" in r for r in lm.reasons)


# ---------------------------------------------------------------- 7. censored / unsupported


def test_censored_minus6_is_a_lower_bound_not_180deg() -> None:
    freqs = np.array([500.0, 700.0, 900.0, 1100.0])
    angles = np.arange(-80.0, 80.1, 1.0)
    rec = _flat_record(freqs, angles)
    ml = A.main_lobe_transition(rec)
    assert ml.accepted is False
    assert all(st == "censored" for st in ml.status)
    assert len(ml.censored_lower_bound_hz) == freqs.size
    assert max(ml.width_deg) < 180.0
    assert ml.width_deg[0] == pytest.approx(160.0, abs=1e-9)
    assert any("INSUFFICIENT_MAIN_LOBE_SUPPORT" in r for r in ml.reasons)
    assert ml.to_dict()["censored_is_not_180deg"] is True


def test_unsupported_frequency_band_is_a_typed_refusal() -> None:
    freqs = np.array([400.0, 630.0, 1000.0, 1600.0])
    angles = np.array([-10.0, 0.0, 10.0])
    rec = _flat_record(freqs, angles)
    lm = A.level_mismatch(rec, a_m=0.105, f_band_hz=(200.0, 300.0))
    assert lm.accepted is False
    assert any("UNSUPPORTED_FREQUENCY_BAND" in r for r in lm.reasons)

    sm = A.slope_mismatch(rec, rec, f_span_hz=(2000.0, 3000.0))
    assert sm.accepted is False
    assert any("INSUFFICIENT_SLOPE_SUPPORT" in r for r in sm.reasons)


# ---------------------------------------------------------------- 8. plane / half-angle guards


def test_plane_swap_and_half_angle_bug_are_detected() -> None:
    freqs = np.array([800.0, 900.0, 1000.0])
    angles = np.arange(-40.0, 40.1, 1.0)
    rec = _flat_record(freqs, angles, plane="V")
    assert A.plane_guard(rec, "H")
    assert any("PLANE_SWAP" in f for f in A.plane_guard(rec, "H"))
    assert A.plane_guard(_flat_record(freqs, angles, plane="H"), "H") == ()

    half_angles = np.arange(-20.0, 20.1, 1.0)
    half_rec = _flat_record(freqs, half_angles)
    flags = A.coverage_guard(half_rec, declared_full_width_deg=80.0)
    assert any("HALF_ANGLE_MISMATCH" in f for f in flags)
    assert A.coverage_guard(_flat_record(freqs, angles), declared_full_width_deg=80.0) == ()

    # Numeric demonstration: halving the angle grid halves the reported full width (and censors).
    wide_angles = np.arange(-89.0, 89.1, 1.0)
    full = _piston_from_sd("H", [1300.0], wide_angles, 347.0)
    half = _piston_from_sd("H", [1300.0], half_angles, 347.0)
    w_full = A.main_lobe_transition(full)
    w_half = A.main_lobe_transition(half)
    assert w_full.status == ("valid",)
    assert w_half.accepted is False and w_half.status == ("censored",)
    assert w_full.width_deg[0] > 1.9 * w_half.width_deg[0]


# ---------------------------------------------------------------- 9. identity / dup / fold


def test_identity_is_content_addressed_not_path_or_mtime(tmp_path: Path) -> None:
    freqs = np.array([500.0, 800.0, 1000.0])
    angles = np.array([-10.0, 0.0, 10.0])
    levels = np.array([[0.0, 0.0, 0.0], [-1.0, 0.0, -1.0], [-2.0, 0.0, -2.0]])
    rec = _record("H", freqs, angles, levels)
    duplicate = _record("H", freqs.copy(), angles.copy(), levels.copy())
    assert A.pattern_identity(rec) == A.pattern_identity(duplicate)

    changed = levels.copy()
    changed[1, 0] = -1.5
    assert A.pattern_identity(rec) != A.pattern_identity(_record("H", freqs, angles, changed))

    # Folded occurrence: identical raw bytes at different grid orientation are the *same* raw
    # payload only when the bytes are identical; a reversed fold is a different payload.
    reversed_rec = _record("H", freqs[::-1].copy(), angles, levels[::-1].copy())
    assert A.pattern_identity(rec) != A.pattern_identity(reversed_rec)

    path = tmp_path / "response.bin"
    path.write_bytes(b"first-payload")
    stamp = os.stat(path)
    first = A.file_content_identity(path)
    path.write_bytes(b"second-payload")
    os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    second = A.file_content_identity(path)
    assert first != second
    assert os.stat(path).st_mtime_ns == stamp.st_mtime_ns

    # Duplicated occurrence with identical raw bytes: different path, same content identity.
    other = tmp_path / "duplicate.bin"
    other.write_bytes(b"first-payload")
    path.write_bytes(b"first-payload")
    assert A.file_content_identity(path) == A.file_content_identity(other)


# ---------------------------------------------------------------- 10. interference oracle


def test_two_source_interference_oracle_is_independent() -> None:
    """No coherent-sum helper is implemented in ``angular_match``; this is the closed form."""
    lam = C_AIR / 900.0
    expected = {0.250: 49.7, 0.300: 39.4, 0.350: 33.0}
    for d, table in expected.items():
        first_null = math.degrees(math.asin(lam / (2.0 * d)))
        assert first_null == pytest.approx(table, abs=0.1)

        def pattern(theta_deg: float) -> float:
            return abs(math.cos(math.pi * d * math.sin(math.radians(theta_deg)) / lam))

        assert pattern(0.0) == pytest.approx(1.0, abs=1e-12)
        assert pattern(first_null) == pytest.approx(0.0, abs=1e-9)


# ---------------------------------------------------------------- 11. overlap weight


def test_overlap_weight_support_branch_and_band_gaming_check() -> None:
    assert A.overlap_weight(0.0, 0.0).weight == pytest.approx(1.0, abs=1e-15)
    assert A.overlap_weight(-6.0, -6.0).weight == pytest.approx(1.0, abs=1e-15)

    unsupported = A.overlap_weight(-3.0, None, support_b=False)
    assert unsupported.weight == 0.0
    assert unsupported.branch_b_db is None
    assert any("BRANCH_B_UNSUPPORTED" in f for f in unsupported.flags)

    starved = A.overlap_weight(0.0, -40.0)
    assert starved.weight == pytest.approx(4.0 * 10 ** (-40.0 / 20.0) / (1.0 + 10 ** (-40.0 / 20.0)) ** 2)
    assert starved.starved_branch == "B"
    assert any("BRANCH_STARVED_B" in f for f in starved.flags)

    mismatch = A.overlap_weight(
        -3.0, -3.0, requested_band_hz=(700.0, 1400.0), evaluated_band_hz=(500.0, 1600.0))
    assert mismatch.band_matches_requested is False
    assert any("EVALUATED_BAND_DIFFERS_FROM_REQUESTED" in f for f in mismatch.flags)
    assert mismatch.branch_a_db == -3.0 and mismatch.branch_b_db == -3.0

    ok = A.overlap_weight(-3.0, -3.0, requested_band_hz=(700.0, 1400.0),
                          evaluated_band_hz=(700.0, 1400.0))
    assert ok.band_matches_requested is True and ok.weight == pytest.approx(1.0)

    series = A.overlap_report(
        [-3.0, -6.0, -10.0], [-3.0, None, -40.0],
        support_b=[True, False, True],
        requested_band_hz=(700.0, 1400.0), evaluated_band_hz=(500.0, 1600.0))
    assert series["weight"][1] == 0.0
    assert series["band_matches_requested"] is False
    assert "EVALUATED_BAND_DIFFERS_FROM_REQUESTED" in series["flags"]
    assert series["starved_branches"] == ["B"]


# ---------------------------------------------------------------- 12. report + main lobe fit


def test_main_lobe_transition_fits_supported_piston_band() -> None:
    freqs = np.array([1200.0, 1300.0, 1400.0, 1500.0, 1600.0, 1800.0])
    angles = np.arange(-89.0, 89.1, 1.0)
    rec = _piston_from_sd("H", freqs, angles, 347.0)
    ml = A.main_lobe_transition(rec)
    assert ml.accepted is True
    assert ml.n_points == freqs.size
    assert ml.width_slope_deg_per_oct is not None and ml.width_slope_deg_per_oct < 0.0
    assert ml.fit_residual_deg is not None and ml.fit_residual_deg >= 0.0
    assert ml.monotonicity in {"nonincreasing", "flat", "nonmonotone"}
    assert ml.supported_band_hz == (float(freqs[0]), float(freqs[-1]))


def test_case_report_is_json_safe_and_flags_no_ranking() -> None:
    freqs = np.array([1200.0, 1300.0, 1400.0, 1500.0, 1600.0])
    angles = np.arange(-60.0, 60.1, 2.0)
    rec = _piston_from_sd("H", freqs, angles, 347.0)
    report = A.case_report(rec, a_m=_a_from_sd_cm2(347.0), f_band_hz=(1200.0, 1600.0))
    blob = json.dumps(report, allow_nan=False)
    assert "NaN" not in blob and "Infinity" not in blob
    assert report["no_phase_claim"] is True
    assert report["no_ranking_claim"] is True
    assert report["no_production_objective"] is True
    assert report["level"]["accepted"] is True
    assert report["slope"]["accepted"] is True
    assert report["main_lobe"]["accepted"] is True
    assert report["reference"]["fidelity"] == "ANALYTIC_PISTON"
    assert report["identity"] == A.pattern_identity(rec)
