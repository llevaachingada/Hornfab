"""Tests for the component-library companion schemas (economics + mechanical).

Offline only: YAML parsing and validation, no solver, mesher or GPU.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from hornlab_search.components.companions import (
    CompanionDataError,
    DEFAULT_ECONOMICS_PATH,
    DEFAULT_MECHANICAL_PATH,
    load_economics,
    load_mechanical,
    price_tier,
)

REPO = Path(__file__).resolve().parents[2]

_BASE_ECONOMICS = {
    "component_id": "TEST-8",
    "component_kind": "compression_driver",
    "price_usd": 50.0,
    "availability": "in_stock",
    "retailer": "Example Audio",
    "sku": "123-456",
    "source_url": "https://example.invalid/product",
    "observed_utc": "2026-12-14",
    "evidence": "retailer_listing",
    "price_unverified_reason": None,
    "replacement_part": None,
    "replacement_source_url": None,
    "notes": "",
}


def _write(tmp_path: Path, records, *, top=None, name="economics.yaml") -> Path:
    doc = {
        "schema": "hornfab_component_economics_v1",
        "currency": "USD",
        "market": "US retail",
        "retrieved_utc": "2026-12-14",
        "records": records,
    }
    doc.update(top or {})
    path = tmp_path / name
    path.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
    return path


def test_shipped_companion_files_load_and_are_dated():
    economics = load_economics(DEFAULT_ECONOMICS_PATH)
    mechanical = load_mechanical(DEFAULT_MECHANICAL_PATH)
    assert economics and mechanical
    for record in economics.values():
        assert record.observed_utc == "2026-12-14"
        assert record.source_url.startswith("http")
        if record.price_usd is None:
            assert record.price_unverified_reason
            assert record.tier is None
        else:
            assert record.price_usd > 0.0
            assert record.tier in {"under_75", "75_to_125", "125_to_200", "premium"}
            assert record.price_unverified_reason is None


def test_price_tier_boundaries_are_lower_inclusive():
    assert price_tier(0.01) == "under_75"
    assert price_tier(74.99) == "under_75"
    assert price_tier(75.0) == "75_to_125"
    assert price_tier(124.99) == "75_to_125"
    assert price_tier(125.0) == "125_to_200"
    assert price_tier(200.0) == "premium"
    assert price_tier(None) is None
    with pytest.raises(CompanionDataError):
        price_tier(0.0)
    with pytest.raises(CompanionDataError):
        price_tier(float("nan"))


def test_null_price_requires_a_reason(tmp_path):
    record = dict(_BASE_ECONOMICS)
    record["price_usd"] = None
    record["availability"] = "back_ordered"
    record["price_unverified_reason"] = None
    with pytest.raises(CompanionDataError, match="requires price_unverified_reason"):
        load_economics(_write(tmp_path, [record]))


def test_verified_price_must_not_carry_an_unverified_reason(tmp_path):
    record = dict(_BASE_ECONOMICS)
    record["price_unverified_reason"] = "looked roughly like $50"
    with pytest.raises(CompanionDataError, match="must not carry an unverified reason"):
        load_economics(_write(tmp_path, [record]))


def test_unknown_key_and_bad_schema_and_duplicates_are_refused(tmp_path):
    record = dict(_BASE_ECONOMICS)
    record["estimated_msrp"] = 99.0
    with pytest.raises(CompanionDataError, match="unknown key"):
        load_economics(_write(tmp_path, [record]))

    with pytest.raises(CompanionDataError, match="schema must be"):
        load_economics(
            _write(tmp_path, [dict(_BASE_ECONOMICS)], top={"schema": "wrong_schema"})
        )

    with pytest.raises(CompanionDataError, match="duplicate economics row"):
        load_economics(
            _write(tmp_path, [dict(_BASE_ECONOMICS), dict(_BASE_ECONOMICS)])
        )


def test_bad_availability_evidence_and_date_are_refused(tmp_path):
    for field, value, match in (
        ("availability", "cheap", "availability must be one of"),
        ("evidence", "trust_me", "evidence must be one of"),
        ("observed_utc", "14 December 2026", "ISO date"),
        ("component_kind", "tweeter", "component_kind must be one of"),
        ("source_url", "ftp://example.invalid", "http"),
    ):
        record = dict(_BASE_ECONOMICS)
        record[field] = value
        with pytest.raises(CompanionDataError, match=match):
            load_economics(_write(tmp_path, [record]))


def test_mechanical_rows_reject_unknown_keys_and_nonpositive_dimensions(tmp_path):
    doc = {
        "schema": "hornfab_component_mechanical_v1",
        "retrieved_utc": "2026-12-14",
        "records": [
            {
                "component_id": "TEST-8",
                "component_kind": "compression_driver",
                "body_od_mm": 90.0,
                "body_depth_mm": 53.0,
                "weight_kg": 0.8,
                "terminal_clearance_mm": None,
                "source_url": "https://example.invalid/product",
                "observed_utc": "2026-12-14",
                "notes": "body only",
            }
        ],
    }
    good = tmp_path / "mech_good.yaml"
    good.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
    assert load_mechanical(good)["TEST-8"].body_depth_mm == 53.0

    bad = yaml.safe_load(yaml.safe_dump(doc, sort_keys=False))
    bad["records"][0]["body_od_mm"] = 0.0
    path = tmp_path / "mech_bad.yaml"
    path.write_text(yaml.safe_dump(bad, sort_keys=False), encoding="utf-8")
    with pytest.raises(CompanionDataError, match="positive and finite"):
        load_mechanical(path)

    bad2 = yaml.safe_load(yaml.safe_dump(doc, sort_keys=False))
    bad2["records"][0]["baffle_hole_mm"] = 76.0
    path2 = tmp_path / "mech_bad2.yaml"
    path2.write_text(yaml.safe_dump(bad2, sort_keys=False), encoding="utf-8")
    with pytest.raises(CompanionDataError, match="unknown key"):
        load_mechanical(path2)


def test_missing_companion_file_is_an_error_not_an_empty_library(tmp_path):
    with pytest.raises(CompanionDataError, match="companion file not found"):
        load_economics(tmp_path / "absent.yaml")
