"""WP7a 4.1: the phase-alignment seed sign must match ``DspPoint.relative_delay_ms``.

Contract (``hornlab_search/system/contracts.py`` and ``hornlab_search/system/dsp.py``):
``relative_delay_ms`` delays the **horn** (positive = horn later) and is applied as
``exp(-j 2 pi f tau)`` under ``exp(+j omega t)``.  Therefore a horn that *leads* the
woofer by ``tau`` has phase ``+2 pi f tau`` and the seed must return ``+tau``.

``_phase_alignment_seed`` is a diagnostic seed, not a selection input, but its sign is
still a contract: ``crossover_study._refine_delay`` and the recorded reports consume it.
"""
from __future__ import annotations

import numpy as np
import pytest

from hornlab_search.system import contracts as C
from hornlab_search.system import crossover_study as X


def _curve(freqs_hz: np.ndarray, horn: np.ndarray, woofer: np.ndarray) -> X._Curve:
    """One synthetic on-axis observation with exactly one horn and one woofer field."""
    return X._Curve(
        label="on_axis",
        domain_id="synthetic.seed_sign",
        azimuth_deg=0.0,
        elevation_deg=0.0,
        fields={
            "horn": np.asarray(horn, dtype=np.complex128)[:, None],
            "woofer": np.asarray(woofer, dtype=np.complex128)[:, None],
        },
        bases={},
        per_input={},
    )


def test_leading_horn_seed_is_positive_and_matches_dsp_delay() -> None:
    """Horn leads by 0.2 ms at 1000 Hz: seed = +0.2 ms and that delay aligns the horn.

    In ``exp(+j omega t)`` an earlier arrival is a positive phase.  The DSP contract
    delays the horn with ``exp(-j omega tau)``; applying the seed must remove the lead.
    """
    fc = 1000.0
    tau_ms = 0.2
    freqs = np.array([fc], dtype=np.float64)
    horn = np.exp(+2j * np.pi * freqs * tau_ms * 1e-3)   # leads the woofer by tau
    woofer = np.ones_like(horn)

    seeded = X._phase_alignment_seed(freqs=freqs, curve=_curve(freqs, horn, woofer), fc=fc)

    assert seeded["status"] == "MEASURED"
    assert seeded["relative_delay_ms"] == pytest.approx(tau_ms, abs=1e-9)

    # The same arithmetic as hornlab_search/system/dsp.py: positive delay -> exp(-j omega tau).
    aligned = horn * np.exp(-2j * np.pi * freqs * seeded["relative_delay_ms"] * 1e-3)
    assert np.angle(aligned[0]) == pytest.approx(np.angle(woofer[0]), abs=1e-12)


def test_lagging_horn_seed_is_negative() -> None:
    """Horn lags by 0.15 ms: the contract's signed delay is negative (delay the woofer)."""
    fc = 900.0
    tau_ms = 0.15
    freqs = np.array([fc], dtype=np.float64)
    horn = np.exp(-2j * np.pi * freqs * tau_ms * 1e-3)
    woofer = np.ones_like(horn)

    seeded = X._phase_alignment_seed(freqs=freqs, curve=_curve(freqs, horn, woofer), fc=fc)

    assert seeded["status"] == "MEASURED"
    assert seeded["relative_delay_ms"] == pytest.approx(-tau_ms, abs=1e-9)


def test_seed_is_wrap_safe_beyond_half_a_period() -> None:
    """A 0.9 ms lead at 700 Hz is more than half a period: the wrapped seed must stay signed.

    ``wrap`` is expected to fold the phase, so the seed is only exact modulo one period
    at the sample frequency; the contract sign is what this test pins, not uniqueness.
    """
    fc = 700.0
    tau_ms = 0.9
    freqs = np.array([fc], dtype=np.float64)
    horn = np.exp(+2j * np.pi * freqs * tau_ms * 1e-3)
    woofer = np.ones_like(horn)

    seeded = X._phase_alignment_seed(freqs=freqs, curve=_curve(freqs, horn, woofer), fc=fc)

    # tau = 0.9 ms at 700 Hz is 226.8 deg -> wraps to -133.2 deg -> -0.5286 ms.
    expected = tau_ms - 1000.0 / fc
    assert seeded["relative_delay_ms"] == pytest.approx(expected, abs=1e-9)


def test_contract_semantics_are_the_reference() -> None:
    """Pin the frozen contract this test relies on (``DspPoint`` text, not prose)."""
    point = C.DspPoint(crossover_type="LR4", xo_hz=1000.0, gain_db_woofer=0.0,
                       gain_db_horn=0.0, relative_delay_ms=0.25, polarity_woofer=1.0,
                       peq_bands_woofer=())
    assert point.relative_delay_ms == 0.25
    assert "delays the HORN" in (C.DspPoint.__doc__ or "")
    assert "positive = horn later" in (C.DspPoint.__doc__ or "")


def test_seed_reproduces_the_reported_2p8_percent_scale_error() -> None:
    """D-06: reproduce the reported 2.8 % scale error before changing anything else.

    The seed phase comes from the stored sample nearest ``fc`` but divides by the
    requested ``fc``.  A 0.5 ms lead, stored at 681.3 Hz and requested at 700 Hz, returns
    0.4866 ms: 681.3/700 = 0.9733, a 2.67 % low scale (the dossier's "2.8 %" rounded).
    The seed stays a *diagnostic*; the WP7a phase estimator (7a-4) is the component that
    must use the stored frequency.  This test pins the diagnostic's known error, it does
    not license a fix in the seed.
    """
    stored = 681.3
    fc = 700.0
    tau_ms = 0.5
    freqs = np.array([stored])
    horn = np.exp(+2j * np.pi * freqs * tau_ms * 1e-3)
    woofer = np.ones_like(horn)

    seeded = X._phase_alignment_seed(freqs=freqs, curve=_curve(freqs, horn, woofer), fc=fc)

    assert seeded["freq_hz"] == pytest.approx(stored)
    assert seeded["relative_delay_ms"] == pytest.approx(0.4866, abs=5e-5)
    assert seeded["relative_delay_ms"] / tau_ms - 1.0 == pytest.approx(-0.0266, abs=5e-4)
