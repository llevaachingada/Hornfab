"""C10 loading frequency-axis provenance and soft fitness-extension contract (CPU)."""
from __future__ import annotations

import numpy as np
import pytest

from hornlab_search.metrics import loading_labels as ll
from hornlab_search.search import fitness_extension as fe
from hornlab_search.search import home_fitness as hf

F = np.geomspace(500.0, 8000.0, 60)
Z = np.full(F.size, 0.6) + 1j * 0.15


def test_declared_physical_frequency_factor_is_recorded_not_guessed():
    stored = ll.loading_label_from_arrays(F, Z, band=ll.BAND_LF)
    assert stored.frequency_axis["source"] == "stored_axis_not_scaled"
    assert stored.frequency_axis["physical_freqs_hz"] is None
    assert stored.frequency_axis["physical_frequency_factor"] == 1.0
    # x18-style declared factor shifts the evaluation axis explicitly while preserving raw data
    scaled = ll.loading_label_from_arrays(F, Z, band=ll.BAND_LF,
                                          physical_frequency_factor=18.0 / 12.7)
    assert scaled.frequency_axis["source"] == "caller_declared_geometric_scale"
    assert scaled.frequency_axis["verified"] is False
    assert scaled.frequency_axis["physical_frequency_factor"] == pytest.approx(18.0 / 12.7)
    scaled_f = F * (18.0 / 12.7)
    in_band = (scaled_f >= 700.0) & (scaled_f <= 1000.0)
    assert scaled.raw_freqs_hz == pytest.approx(tuple(scaled_f[in_band]))
    assert stored.raw_freqs_hz != scaled.raw_freqs_hz
    bad = ll.loading_label_from_arrays(F, Z, band=ll.BAND_LF,
                                       physical_frequency_factor=-1.0)
    assert not bad.ok and bad.reason == ll.REASON_INVALID_INPUT


def _base():
    fit, terms = hf.home_w1_fitness(_resp_stub(), 0.25)
    return fit, terms


def _resp_stub():
    from tests.test_home_fitness import _resp
    return _resp(80.0, 50.0)


def test_extensions_none_preserves_base_fitness_bytewise():
    fit, terms = _base()
    out = fe.compose_home_fitness_with_extensions(fit, terms)
    assert out["fitness"] == fit and out["terms"] == terms and out["changed"] is False
    assert out["extensions"] == []


def test_research_extension_requires_explicit_opt_in_and_approved_only_for_production():
    fit, terms = _base()
    spec = fe.FitnessExtensionSpec(
        extension_id="soft_loading_placeholder", version="research-0",
        component_name="soft_loading", source="future_broadband_mismatch",
        authority="research_only", status=fe.STATUS_RESEARCH)
    fn = lambda t: fe.ExtensionComponentResult(status="ok", value=0.5,
                                               terms={"raw_L": 0.25})
    with pytest.raises(PermissionError):
        fe.compose_home_fitness_with_extensions(fit, terms, extensions=[(spec, fn)])
    out = fe.compose_home_fitness_with_extensions(
        fit, terms, extensions=[(spec, fn)], allow_research=True)
    assert out["changed"] is True
    assert out["fitness"] == pytest.approx(min(fit + 0.5, hf.FITNESS_CAP))
    assert out["terms"]["ext_soft_loading"] == 0.5
    assert out["terms"]["ext_soft_loading_id"] == "soft_loading_placeholder:research-0"
    assert out["terms"]["fit_base"] == pytest.approx(fit)
    approved = fe.FitnessExtensionSpec(
        extension_id="soft_loading_approved", version="v1", component_name="soft_loading",
        source="future", authority="approved", status=fe.STATUS_APPROVED)
    out2 = fe.compose_home_fitness_with_extensions(fit, terms,
                                                   extensions=[(approved, fn)])
    assert out2["fitness"] == pytest.approx(min(fit + 0.5, hf.FITNESS_CAP))
    hard = fe.FitnessExtensionSpec(
        extension_id="hard", version="v1", component_name="hard", source="x",
        authority="x", status=fe.STATUS_APPROVED, hard_gate=True)
    with pytest.raises(ValueError):
        fe.compose_home_fitness_with_extensions(fit, terms, extensions=[(hard, fn)])
    unavailable = lambda t: fe.ExtensionComponentResult(status="unavailable", reason="missing z")
    with pytest.raises(ValueError):
        fe.compose_home_fitness_with_extensions(fit, terms, extensions=[(approved, unavailable)])
