"""Tests for deterministic component filtering and Pareto reporting."""
from __future__ import annotations

import pytest

from hornlab_search.components.library import load_component_library
from hornlab_search.components.selection import (
    FilterSpec,
    Objective,
    axis_value,
    filter_components,
    pareto_front,
)


@pytest.fixture(scope="module")
def library():
    return load_component_library()


def test_price_ceiling_excludes_unknown_prices_with_a_reason(library):
    result = filter_components(
        library.of_kind("compression_driver"), FilterSpec(max_price_usd=75.0)
    )
    assert result.ids() == ("CDX1-1010-8", "D2200Ph-8", "D290Py-B-8", "DE10-8")
    reasons = dict((e.component_id, e.reasons) for e in result.excluded)
    assert any("price unknown" in " ".join(v) for v in reasons.values())
    assert any("exceeds ceiling" in " ".join(v) for k, v in reasons.items() if k == "DE160-8")


def test_tier_filter_and_require_price(library):
    cheap = filter_components(
        library.of_kind("compression_driver"), FilterSpec(price_tiers=("under_75",))
    )
    assert cheap.ids() == ("CDX1-1010-8", "D2200Ph-8", "D290Py-B-8", "DE10-8")
    with_price = filter_components(
        library.of_kind("compression_driver"), FilterSpec(require_price=True)
    )
    assert set(with_price.ids()) == {
        "CDX1-1010-8",
        "D2200Ph-8",
        "D290Py-B-8",
        "DE10-8",
        "DE160-8",
        "DE250-8",
    }


def test_crossover_capability_filter_refuses_unknown_minimum_crossover(library):
    result = filter_components(
        library.of_kind("compression_driver"), FilterSpec(max_min_crossover_hz=1500.0)
    )
    assert "D2200Ph-8" in result.ids()
    assert "D290Py-B-8" in result.ids()
    assert "CDX1-1010-8" not in result.ids()
    excluded = {e.component_id: e.reasons for e in result.excluded}
    assert "published minimum crossover unknown" in " ".join(excluded["Axi2050-8"])


def test_exit_angle_filter_is_honest_about_conventions(library):
    result = filter_components(
        library.of_kind("compression_driver"), FilterSpec(require_resolved_exit_angle=True)
    )
    assert result.ids() == ()
    for exclusion in result.excluded:
        assert any(
            "half/full convention is unstated" in reason for reason in exclusion.reasons
        )


def test_impedance_filter_keeps_variants_separate(library):
    sixteen = filter_components(
        library.of_kind("compression_driver"), FilterSpec(impedance_ohm=16.0)
    )
    assert sixteen.ids() == ("2451J-16", "4590-16", "DE1090TN-16", "HF146-16", "ND1460A-16")


def test_impossible_filter_values_are_refused():
    with pytest.raises(ValueError, match="min_evidence_completeness"):
        FilterSpec(min_evidence_completeness=1.5).validate()
    with pytest.raises(ValueError, match="finite number"):
        FilterSpec(max_price_usd=float("inf")).validate()
    with pytest.raises(ValueError, match="unknown axis"):
        Objective("price", "min")
    with pytest.raises(ValueError, match="direction must be"):
        Objective("price_usd", "cheap")


def test_pareto_front_and_unknowns(library):
    objectives = (
        Objective("price_usd", "min"),
        Objective("min_crossover_hz", "min"),
        Objective("sensitivity_db", "max"),
    )
    result = pareto_front(library.of_kind("compression_driver"), objectives)
    front = set(result.front_ids())
    assert {"D2200Ph-8", "D290Py-B-8"} <= front
    dominated = dict(result.dominated)
    assert "DE250-8" in dominated
    assert "D290Py-B-8" in dominated["DE250-8"]
    unknown = dict(result.unknown)
    assert "price_usd" in unknown["HF1440-8"]
    assert "HF1440-8" not in front
    # deterministic: same inputs, same order and same membership
    again = pareto_front(library.of_kind("compression_driver"), objectives)
    assert again == result


def test_pareto_requires_an_objective(library):
    with pytest.raises(ValueError, match="at least one objective"):
        pareto_front(library.records, ())


def test_selection_is_independent_of_input_order(library):
    records = library.of_kind("compression_driver")
    spec = FilterSpec(max_price_usd=200.0, min_evidence_completeness=0.7)
    forward = filter_components(records, spec)
    backward = filter_components(tuple(reversed(records)), spec)
    assert forward == backward


def test_headroom_axis_is_the_published_sensitivity_and_only_for_compression_drivers(library):
    by_id = library.by_id()
    assert axis_value(by_id["D290Py-B-8"], "headroom_db") == pytest.approx(109.0)
    assert axis_value(by_id["HF1440-8"], "headroom_db") == pytest.approx(109.0)
    # a woofer has no published headroom figure at this tier, so the axis stays unknown
    assert axis_value(by_id["prv_10w650a"], "headroom_db") is None
    result = pareto_front(
        library.of_kind("compression_driver"),
        (Objective("price_usd", "min"), Objective("headroom_db", "max")),
    )
    unknown = dict(result.unknown)
    assert "headroom_db" not in unknown  # every compression record publishes a sensitivity
    assert result.front
