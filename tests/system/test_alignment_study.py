"""Alignment sidecar: cancellation oracles, the phase-sign equality, and no change to the scorer."""
from __future__ import annotations

import inspect
import math

import numpy as np
import pytest

from hornlab_search.system import alignment_study as al
from hornlab_search.system import dsp
from hornlab_search.system import speaker_score as ss


def test_cancellation_oracles():
    assert al.cancellation_db(1 + 0j, 1 + 0j) == pytest.approx(0.0, abs=1e-12)
    assert al.cancellation_db(1 + 0j, 1j) == pytest.approx(20 * math.log10(math.sqrt(2) / 2), abs=1e-9)
    assert al.cancellation_db(1 + 0j, -1 + 0j) == pytest.approx(-200.0)


def test_coverage_loss_is_not_a_null():
    """Both drivers 20 dB down but in phase: the direction is quiet, not cancelled."""
    assert al.cancellation_db(0.1 + 0j, 0.1 + 0j) == pytest.approx(0.0, abs=1e-12)
    assert al.cancellation_db(1.0 + 0j, -0.01 + 0j) > -0.2


def test_missing_data_is_refused():
    for bad in (np.nan, np.inf):
        with pytest.raises(ValueError):
            al.cancellation_db(np.array([1.0, bad]), np.array([1.0, 1.0]))
    with pytest.raises(ValueError):
        al.cancellation_db(0.0, 0.0)


@pytest.mark.parametrize("slope", ss.CROSSOVER_TYPES)
def test_conjugating_fields_and_negating_the_delay_keeps_the_magnitude(slope):
    """Why stored L_spk survives the time-convention mix-up, and why the delay sign does not."""
    rng = np.random.default_rng(1)
    f = np.geomspace(200.0, 4000.0, 40)
    h, w = (rng.normal(size=40) + 1j * rng.normal(size=40) for _ in range(2))

    def total(h_, w_, delay):
        bank = dsp.filter_bank(ss._point(al._choice(800.0, slope, delay)), f)
        return np.abs(h_ * bank["horn"] + w_ * bank["woofer"])

    assert total(np.conj(h), np.conj(w), -0.53) == pytest.approx(total(h, w, 0.53), rel=1e-9)
    assert not np.allclose(total(np.conj(h), np.conj(w), 0.53), total(h, w, 0.53))


def test_a_later_source_gets_the_physical_sign():
    """exp(-iwt): a horn 0.5 ms behind the woofer needs a 0.5 ms WOOFER delay, stored as +0.5."""
    f = np.linspace(500.0, 1700.0, 121)
    horn = np.exp(+2j * np.pi * f * 0.5e-3)          # arrives later, in the stored convention
    tau = ss.phase_delay_tau(f, horn, np.ones_like(horn), 800.0)["tau_ms"]
    assert tau == pytest.approx(0.5, abs=1e-6)


def test_zones_keep_the_contract_window_and_the_wide_angles():
    assert max(map(abs, al.ZONES["sys18_contract"][1])) == 20
    assert {-40, 40} <= set(al.ZONES["reflection"][1])
    assert set(al.ZONES["seated"][1]) == {-10, 10}


def test_the_scorer_does_not_depend_on_the_sidecar():
    assert "alignment_study" not in inspect.getsource(ss)
    assert al.REFERENCE_FC_HZ in al.FCS_HZ and ss.REPORT_ONLY_XO_HZ not in al.FCS_HZ
