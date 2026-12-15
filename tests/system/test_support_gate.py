"""The support gate must never turn missing coverage into an absence claim."""
from __future__ import annotations

import numpy as np
import pytest

from hornlab_search.system import support_gate as sg


def _values(n_freq=21, n_dirs=3, *, fill=np.nan, one_finite=False):
    v = np.full((n_freq, n_dirs), fill, dtype=float)
    if one_finite:
        v[10, 1] = 0.5
    return v


def _adequate(n_freq=21, n_dirs=3):
    v = np.linspace(0.4, 1.0, n_freq)[:, None] * np.ones((1, n_dirs))
    return v


def _support(values, *, fc=900.0, freqs=None):
    if freqs is None:
        freqs = np.geomspace(450.0, 1800.0, values.shape[0])
    return sg.angular_support(None, fc=fc, freqs_hz=freqs, values=values)


PASS_DETECTOR = {"status": "PASS", "proves_absence": True}
PASS_NO_PROOF = {"status": "PASS", "proves_absence": False}
FAIL_DETECTOR = {"status": "FAIL", "proves_absence": False, "worst_drop_db": 8.0}


def test_all_missing_samples_cannot_pass():
    verdict = sg.gate_null_verdict(PASS_DETECTOR, _support(_values()))
    assert verdict["verdict"] == sg.INSUFFICIENT_SUPPORT
    assert verdict["support"] == sg.UNSUPPORTED


def test_the_demonstrated_single_sample_case_cannot_pass():
    """The 2026-12-14 counterexample: 21 in-band nodes, one finite off-axis sample, PASS."""
    verdict = sg.gate_null_verdict(PASS_DETECTOR, _support(_values(one_finite=True)))
    assert verdict["verdict"] == sg.INSUFFICIENT_SUPPORT
    dirs = verdict and _support(_values(one_finite=True))["directions"]
    assert any(v["status"] == sg.SPARSE for v in dirs.values())
    assert any(v["status"] == sg.UNSUPPORTED for v in dirs.values())


def test_a_real_dip_is_preserved_whatever_the_support():
    verdict = sg.gate_null_verdict(FAIL_DETECTOR, _support(_values()))
    assert verdict["verdict"] == sg.FAIL


def test_a_real_dip_is_preserved_with_adequate_support():
    verdict = sg.gate_null_verdict(FAIL_DETECTOR, _support(_adequate()))
    assert verdict["verdict"] == sg.FAIL


def test_adequate_support_and_a_proof_of_absence_may_pass():
    support = _support(_adequate())
    assert support["overall"] == sg.SUPPORTED
    verdict = sg.gate_null_verdict(PASS_DETECTOR, support)
    assert verdict["verdict"] == sg.PASS
    assert verdict["gate_id"] == sg.GATE_ID


def test_support_alone_does_not_manufacture_a_proof_of_absence_under_v1():
    """v1 semantics, kept readable: only a detector that declares absence may pass."""
    verdict = sg.gate_null_verdict(PASS_NO_PROOF, _support(_adequate()), policy="v1")
    assert verdict["verdict"] == sg.INSUFFICIENT_SUPPORT
    assert verdict["gate_id"] == sg.GATE_ID_V1
    assert "proves_absence" in verdict["reason"]


def test_adequate_support_qualifies_a_pass_and_still_records_the_detector_claim():
    """v2 (2026-12-14 acoustics finding): a supported no-dip is a coverage-qualified PASS."""
    support = _support(_adequate())
    verdict = sg.gate_null_verdict(PASS_NO_PROOF, support)
    assert verdict["verdict"] == sg.PASS
    assert verdict["gate_id"] == sg.GATE_ID == "installed_support_gate_v2"
    assert verdict["policy"] == "v2"
    assert verdict["detector_proves_absence"] is False, "the detector claim is recorded, not upgraded"
    assert "coverage-qualified" in verdict["claim"]
    assert "not a proof" in verdict["claim"]
    # Sparse coverage never passes under v2 either.
    sparse = sg.gate_null_verdict(PASS_NO_PROOF, _support(_values(one_finite=True)))
    assert sparse["verdict"] == sg.INSUFFICIENT_SUPPORT
    # A real failure is preserved under both policies.
    for policy in sg.POLICIES:
        assert sg.gate_null_verdict(FAIL_DETECTOR, _support(_values()), policy=policy)["verdict"] \
            == sg.FAIL


def test_an_unknown_policy_is_refused():
    with pytest.raises(ValueError, match="unknown support-gate policy"):
        sg.gate_null_verdict(PASS_DETECTOR, _support(_adequate()), policy="v3")


def test_a_pass_without_any_support_evidence_cannot_pass():
    verdict = sg.gate_null_verdict(PASS_DETECTOR, None)
    assert verdict["verdict"] == sg.INSUFFICIENT_SUPPORT


def test_duplicate_identical_values_are_not_repeated_evidence():
    v = np.full((21, 3), 0.7)
    support = _support(v)
    assert support["overall"] == sg.SPARSE
    assert all(d["n_distinct"] == 1 for d in support["directions"].values())


def test_non_pass_fail_detector_states_are_not_applicable():
    verdict = sg.gate_null_verdict({"status": "SCREEN_ONLY"}, _support(_adequate()))
    assert verdict["verdict"] == sg.NOT_APPLICABLE


def test_verdicts_are_versioned():
    assert sg.GATE_ID == "installed_support_gate_v2"
    assert sg.GATE_ID_V1 == "installed_support_gate_v1"
    assert sg.POLICIES == ("v1", "v2")
    assert set(sg.VERDICTS) == {sg.PASS, sg.FAIL, sg.INSUFFICIENT_SUPPORT, sg.NOT_APPLICABLE}


def test_band_edges_follow_the_declared_overlap():
    support = _support(_adequate(), fc=900.0)
    assert support["band_hz"] == [450.0, 1800.0]


def test_shape_mismatch_is_refused():
    with pytest.raises(ValueError):
        sg.angular_support(None, fc=900.0, freqs_hz=np.geomspace(450, 1800, 10),
                           values=np.ones((9, 3)))


def test_sys18_fail_prefix_is_preserved_not_downgraded():
    raw = {"status": "FAIL: vertical/oblique null", "proves_absence": False,
           "worst_drop_db": 10.9}
    verdict = sg.gate_null_verdict(raw, None)
    assert verdict["verdict"] == sg.FAIL
    assert verdict["detector_status"] == "FAIL: vertical/oblique null"
    assert verdict["detector_proves_absence"] is False


def test_angular_support_requires_the_filtered_complex_response():
    with pytest.raises(ValueError, match="filtered complex combined response"):
        sg.angular_support(None, fc=900.0)
    with pytest.raises(ValueError, match="filtered complex combined response"):
        sg.angular_support(None, fc=900.0, freqs_hz=np.geomspace(450.0, 1800.0, 9))


def test_complex_response_is_converted_to_db_and_absent_directions_are_named():
    freqs = np.geomspace(450.0, 1800.0, 13)
    db = np.linspace(80.0, 86.0, freqs.size)
    p = 2.0e-5 * 10.0 ** (db / 20.0)
    values = np.column_stack([p, p * 0.9]) * np.exp(1j * 0.1)
    support = sg.angular_support(None, fc=900.0, freqs_hz=freqs, values=values,
                                 direction_names=["on_axis", "v-20"],
                                 directions=["on_axis", "v-20", "v+20"])
    assert support["gate_id"] == sg.GATE_ID
    assert support["band_hz"][0] == pytest.approx(450.0)
    assert support["band_hz"][1] == pytest.approx(1800.0)
    assert support["directions"]["on_axis"]["status"] == sg.SUPPORTED
    assert support["directions"]["v-20"]["status"] == sg.SUPPORTED
    assert support["directions"]["v+20"]["status"] == sg.UNSUPPORTED
    assert support["directions"]["v+20"]["reason"] == "direction absent from the stored curves"
    assert support["overall"] == sg.UNSUPPORTED


def test_a_dense_on_axis_column_does_not_cover_a_missing_off_axis_direction():
    values = np.column_stack([np.linspace(0.4, 1.0, 21)])
    support = sg.angular_support(None, fc=900.0, freqs_hz=np.geomspace(450.0, 1800.0, 21),
                                 values=values, direction_names=["on_axis"],
                                 directions=["on_axis", "v-20"])
    assert support["directions"]["on_axis"]["status"] == sg.SUPPORTED
    assert support["directions"]["v-20"]["status"] == sg.UNSUPPORTED
    verdict = sg.gate_null_verdict(PASS_DETECTOR, support)
    assert verdict["verdict"] == sg.INSUFFICIENT_SUPPORT
    assert verdict["unsupported_directions"] == ["v-20"]


def test_a_sparse_off_axis_column_blocks_a_pass():
    freqs = np.geomspace(450.0, 1800.0, 21)
    on = np.linspace(0.4, 1.0, 21)
    off = np.full(21, np.nan)
    off[5], off[6] = 0.5, 0.7
    support = sg.angular_support(None, fc=900.0, freqs_hz=freqs,
                                 values=np.column_stack([on, off]),
                                 direction_names=["on_axis", "v-20"],
                                 directions=["on_axis", "v-20"])
    assert support["directions"]["on_axis"]["status"] == sg.SUPPORTED
    assert support["directions"]["v-20"]["status"] == sg.SPARSE
    assert support["directions"]["v-20"]["n_finite"] == 2
    assert support["overall"] == sg.SPARSE
    verdict = sg.gate_null_verdict(PASS_DETECTOR, support)
    assert verdict["verdict"] == sg.INSUFFICIENT_SUPPORT
    assert verdict["unsupported_directions"] == ["v-20"]
