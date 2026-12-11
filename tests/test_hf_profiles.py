"""HF profile identities: frequencies, bands, DOF guard and the rough-full family.

These are identity tests (HF18K §4.2/§5.1).  A changed frequency, f_max, EPW or
observation override must change the content id; the three audit off-grid points are
pinned literally because a seeded draw was rejected at review.
"""
from __future__ import annotations

import math

import pytest

from hornlab_search.search import hf_profiles as hp


def test_ext_frequencies_are_the_pinned_6_per_octave_grid():
    expected = [round(8000.0 * 2.0 ** (k / 6.0), 2) for k in range(8)]
    assert list(hp.EXT_FREQS_HZ) == expected
    assert expected == [8000.0, 8979.7, 10079.37, 11313.71, 12699.21, 14254.38,
                        16000.0, 17959.39]


def test_ext_band_split_and_mesh_tops():
    prof = hp.hf18k_ext_draft(6, 8)
    bands = {b.name: b for b in prof.bands}
    assert set(bands) == {"A", "B"}
    assert list(bands["A"].freqs_hz) == list(hp.EXT_FREQS_HZ[:5])
    assert list(bands["B"].freqs_hz) == list(hp.EXT_FREQS_HZ[4:])
    # Band B repeats 12699.21 on purpose: it is the A/B seam sample.
    assert bands["A"].freqs_hz[-1] == bands["B"].freqs_hz[0] == 12699.21
    assert bands["A"].f_max_hz == 12699.21
    assert bands["B"].f_max_hz == 17959.39
    assert bands["A"].epw == 6.0
    assert bands["B"].epw == 8.0
    assert prof.dof_max == hp.HF_BAND_DOF_MAX == 23000
    assert dict(prof.observation_overrides) == {}


def test_ext_profile_id_changes_with_epw_and_is_stable_otherwise():
    a = hp.hf18k_ext_draft(6, 8)
    b = hp.hf18k_ext_draft(6, 8)
    c = hp.hf18k_ext_draft(6, 9)
    assert a.profile_id == b.profile_id
    assert a.profile_id.startswith("hf18k_ext_draft_")
    assert a.profile_id != c.profile_id


def test_audit_frequencies_and_the_three_pinned_offgrid_points():
    assert len(hp.AUDIT_FREQS_HZ) == 29
    assert list(hp.AUDIT_FREQS_HZ) == [round(8000.0 * 2.0 ** (k / 24.0), 2)
                                       for k in range(29)]
    assert hp.AUDIT_OFFGRID_FREQS_HZ == (8850.96, 11814.61, 15770.61)
    prof = hp.hf18k_audit_draft(7)
    bands = {b.name: b for b in prof.bands}
    assert bands["A"].epw == bands["B"].epw == 7.0
    assert bands["A"].f_max_hz == 12699.21
    assert bands["B"].f_max_hz == 17959.39
    # 17 grid points + 2 off-grid in A; 13 grid points + 1 off-grid in B; 32 unique.
    assert len(bands["A"].freqs_hz) == 19
    assert len(bands["B"].freqs_hz) == 14
    assert len(set(bands["A"].freqs_hz) | set(bands["B"].freqs_hz)) == 32
    assert 8850.96 in bands["A"].freqs_hz
    assert 11814.61 in bands["A"].freqs_hz
    assert 15770.61 in bands["B"].freqs_hz
    assert 8850.96 not in hp.AUDIT_FREQS_HZ          # genuinely off the 24/octave grid
    assert 11814.61 not in hp.AUDIT_FREQS_HZ
    assert 15770.61 not in hp.AUDIT_FREQS_HZ
    # Sorted and strictly increasing inside each band.
    for band in (bands["A"], bands["B"]):
        assert all(b > a for a, b in zip(band.freqs_hz, band.freqs_hz[1:]))


def test_rough_full_has_the_run_legacy_band_and_no_balloon():
    prof = hp.rough_full_draft(4, 6, 6)
    assert prof.profile_id.startswith("rough_full_draft_")
    assert dict(prof.observation_overrides) == {"balloon_points": 0}
    legacy, band_a, band_b = prof.bands
    assert legacy.name == "legacy_le_8khz"
    assert legacy.freqs_hz is None
    assert legacy.freqs_source == hp.FREQS_SOURCE_RUN_LEGACY_LE_8KHZ
    assert legacy.f_max_hz == 8000.0
    assert legacy.epw == 4.0
    assert band_a.freqs_hz == hp.EXT_BAND_A_FREQS_HZ
    assert band_b.freqs_hz == hp.EXT_BAND_B_FREQS_HZ
    assert band_a.epw == 6.0 and band_b.epw == 6.0
    # HF bands are the two literal ones; the run's legacy band is not an HF band.
    assert [b.name for b in hp.hf_bands(prof)] == ["A", "B"]
    assert prof.profile_id != hp.hf18k_ext_draft(6, 6).profile_id


def test_epw_change_changes_rough_profile_identity():
    a = hp.rough_full_draft(4, 6, 6)
    b = hp.rough_full_draft(3, 6, 6)
    assert a.profile_id != b.profile_id


@pytest.mark.parametrize("bad", [0, -1, float("nan"), float("inf"), True, "6"])
def test_epw_must_be_a_finite_positive_number(bad):
    with pytest.raises(ValueError):
        hp.hf18k_ext_draft(bad, 6)


def test_band_rejects_frequency_above_its_f_max():
    with pytest.raises(ValueError, match="above the mesh f_max_hz"):
        hp.HFBand("A", (8000.0, 9000.0), 8500.0, 6)


def test_band_rejects_unsorted_or_duplicate_frequencies():
    with pytest.raises(ValueError, match="strictly increasing"):
        hp.HFBand("A", (9000.0, 8000.0), 9000.0, 6)
    with pytest.raises(ValueError, match="strictly increasing"):
        hp.HFBand("A", (8000.0, 8000.0), 9000.0, 6)


def test_legacy_band_requires_none_freqs_and_an_8k_top():
    with pytest.raises(ValueError, match="takes the run's grid"):
        hp.HFBand("legacy", (8000.0,), 8000.0, 4,
                  freqs_source=hp.FREQS_SOURCE_RUN_LEGACY_LE_8KHZ)
    with pytest.raises(ValueError, match="must be 8000"):
        hp.HFBand("legacy", None, 9000.0, 4,
                  freqs_source=hp.FREQS_SOURCE_RUN_LEGACY_LE_8KHZ)


def test_unknown_freqs_source_is_refused():
    with pytest.raises(ValueError, match="freqs_source"):
        hp.HFBand("A", (8000.0,), 8000.0, 6, freqs_source="seeded")


def test_profile_rejects_duplicate_band_names_and_bad_dof_max():
    band = hp.HFBand("A", (8000.0,), 8000.0, 6)
    with pytest.raises(ValueError, match="duplicate"):
        hp.HFProfile("p", (band, band), 23000, {})
    with pytest.raises(ValueError, match="dof_max"):
        hp.HFProfile("p", (band,), 0, {})
    with pytest.raises(ValueError, match="dof_max"):
        hp.HFProfile("p", (band,), True, {})


def test_profile_observation_overrides_are_part_of_the_identity():
    band = hp.HFBand("A", (8000.0,), 8000.0, 6)
    p1 = hp._make_profile("x", [band], {})
    p2 = hp._make_profile("x", [band], {"angle_count": 181})
    assert p1.profile_id != p2.profile_id


def test_hf_bands_requires_a_profile():
    with pytest.raises(TypeError):
        hp.hf_bands("hf18k_ext_draft")


def test_cuton_constant_matches_the_plan_and_not_the_first_duct_mode():
    # HF18K §4.3 pins the (0,1) cut-on coefficient literally at 3.8317.  The repo's
    # BESSEL_J1P_11 = 1.8412 is a DIFFERENT (first non-axisymmetric) mode; the report
    # must not substitute it.
    from hornlab_search.constants import BESSEL_J1P_11
    from hornlab_search.metrics.hf_report import CUTON_COEFFICIENT_01
    assert CUTON_COEFFICIENT_01 == 3.8317
    assert math.isclose(BESSEL_J1P_11, 1.8412, rel_tol=0, abs_tol=0)
    assert not math.isclose(CUTON_COEFFICIENT_01, BESSEL_J1P_11, rel_tol=0.01)
