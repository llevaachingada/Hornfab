"""Owner gate 2026-12-14: ``home_w1_12k7_v1`` judges one constant angle up to 12.7 kHz."""
from __future__ import annotations

import numpy as np
import pytest

from hornlab_search.metrics import home_measurement as hm
from hornlab_search.search import home_fitness as hf
from tests.test_home_fitness import _resp

F = np.unique(np.concatenate([np.geomspace(300.0, 8000.0, 24), np.geomspace(8000.0, hf.BAND_HI_12K7_HZ, 5)]))
NEW = hf.FITNESS_ID_12K7


def _collapse(w):
    return np.where(F > 8000.0, w * 8000.0 / F, w)


def test_default_is_still_home_w1_v1():
    r = _resp(_collapse(80.0), 50.0, freqs=F)
    assert hf.home_w1_fitness(r) == hf.home_w1_fitness(r, fitness_id=hf.FITNESS_ID)
    assert hf.home_w1_fitness(r)[1]["fitness_id"] == "home_w1_v1"
    assert hm.measurement_profile_id(hm.HOME_POLICY_V1) == "816cb3e56efdf5dd"


def test_only_the_band_top_moves():
    p, q = hm.HOME_POLICY_V1, hf.HOME_POLICY_12K7
    assert (q.h.band_lo_hz, q.v.band_lo_hz) == (p.h.band_lo_hz, p.v.band_lo_hz) == (900.0, 1600.0)
    assert q.h.band_hi_hz == q.v.band_hi_hz == 12699.21
    assert hm.measurement_profile_id(q) != hm.measurement_profile_id(p)


def test_constant_beam_scores_zero_anywhere_in_the_window():
    for h, v in ((80.0, 50.0), (77.0, 47.0)):
        assert hf.home_w1_fitness(_resp(h, v, freqs=F), fitness_id=NEW)[0] == pytest.approx(0.0, abs=1e-9)


@pytest.mark.parametrize("plane", ["h", "v"])
def test_collapse_above_8k_is_invisible_to_v1_and_charged_by_12k7(plane):
    w = (_collapse(80.0), 50.0) if plane == "h" else (80.0, _collapse(50.0))
    r = _resp(*w, freqs=F)
    assert hf.home_w1_fitness(r)[0] == pytest.approx(0.0, abs=1e-6)
    fit, t = hf.home_w1_fitness(r, fitness_id=NEW)
    assert fit > 0.5 and t[f"w1_{plane}_rms_deg"] > 3.0


def test_a_response_that_stops_at_8k_is_unmeasured_not_extrapolated():
    fit, t = hf.home_w1_fitness(_resp(80.0, 50.0), fitness_id=NEW)
    assert fit == hf.UNMEASURED_FITNESS and t["w1_status"] == hm.STATUS_UNSUPPORTED


def test_unknown_id_is_refused():
    with pytest.raises(KeyError):
        hf.home_w1_fitness(_resp(80.0, 50.0), fitness_id="nope")


def test_config_accepts_the_id(tmp_path):
    from tests.test_rev6_runtime_fitness import _config_with
    assert _config_with(tmp_path, NEW).search.fitness == NEW


def test_hf_hold_is_measured_from_the_established_angle():
    """A clean step to a new constant HF angle is zero wobble about itself but must still fail."""
    step = np.where(F >= 8000.0, 60.0, 80.0)
    step[np.isclose(F, 8000.0)] = 60.0
    t = hf.home_w1_fitness(_resp(step, 50.0, freqs=F), fitness_id=NEW)[1]
    assert t["hf_hold_h_rms_deg"] > 15.0 and t["hf_hold_pass"] is False
    good = hf.home_w1_fitness(_resp(80.0, 50.0, freqs=F), fitness_id=NEW)[1]
    assert good["hf_hold_pass"] is True and good["hf_hold_h_rms_deg"] == pytest.approx(0.0, abs=1e-6)


def test_hf_hold_never_enters_home_w1_v1():
    assert not any(k.startswith("hf_hold") for k in hf.home_w1_fitness(_resp(80.0, 50.0, freqs=F))[1])
