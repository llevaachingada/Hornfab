"""Tests for the joined component library: identity separation, evidence and refusals.

Offline only. The library is read-only over the production catalogs.
"""
from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest
import yaml

from hornlab_search.components.library import (
    CATALOG_EXTENSION_ROOT,
    COMPRESSION_EVIDENCE_ITEMS,
    ComponentLibraryError,
    load_component_library,
    load_compression_library,
    load_woofer_library,
)
from hornlab_search.driver.catalog import (
    DRIVERS_CATALOG,
    DriverModelIncomplete,
    UnsupportedArchitecture,
    load_catalog,
    load_driver,
)
from hornlab_search.system import woofer_seed

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def drivers():
    return load_compression_library()


@pytest.fixture(scope="module")
def woofers():
    return load_woofer_library()


def test_production_catalog_snapshot_is_untouched(drivers):
    production = load_catalog(DRIVERS_CATALOG)
    assert len(production) == 18
    assert load_catalog() == production
    assert woofer_seed.DEFAULT_DRIVER_STEMS == (
        "faitalpro_10pr300",
        "faitalpro_10pr320",
        "faitalpro_12pr300",
        "faitalpro_12pr320",
    )
    production_ids = {record.component_id for record in drivers.records if record.registry == "production"}
    assert production_ids == set(production)
    extension_ids = {record.component_id for record in drivers.records if record.registry == "extension"}
    assert extension_ids == {
        "D2200Ph-8",
        "D290Py-B-8",
        "DE10-8",
        "DE160-8",
        "CDX1-1010-8",
        "CDX1-1425-8",
    }
    assert not drivers.rejected


def test_extension_records_use_the_production_schema_and_parser():
    for path in sorted(CATALOG_EXTENSION_ROOT.glob("*.yaml")):
        spec = load_driver(path)  # the same strict parser/validator as the production anchors
        assert spec.identity.evidence_grade == "published"
        assert spec.model.p12_complete is False
        with pytest.raises(DriverModelIncomplete):
            spec.as_compression_driver()


def test_extension_record_never_shadows_a_production_variant(tmp_path):
    shadow = tmp_path / "shadow.yaml"
    shadow.write_text(
        (DRIVERS_CATALOG / "faitalpro_hf108_8.yaml").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    with pytest.raises(ComponentLibraryError, match="must not shadow"):
        load_compression_library(roots=(DRIVERS_CATALOG, tmp_path))


def test_missing_or_combined_exit_angle_is_never_converted(drivers):
    by_id = drivers.by_id()
    hf108 = by_id["HF108-8"].interface
    hf1440 = by_id["HF1440-8"].interface
    assert hf108.exit_angle_deg == 31.0
    assert hf108.exit_angle_convention == "unknown"
    assert hf108.angle_is_canonical_scalar is False
    assert hf108.angle_is_usable_for_solid_construction is False
    assert hf1440.exit_angle_convention == "combined_exit"
    assert hf1440.angle_is_canonical_scalar is False
    # published actual diameters are kept even when they differ from the nominal inch class
    assert by_id["HF1440-8"].interface.actual_exit_diameter_mm == pytest.approx(35.8)
    assert by_id["HF1440-8"].interface.actual_exit_diameter_mm != pytest.approx(1.4 * 25.4)


def test_no_parameter_is_invented_for_a_partial_datasheet(drivers):
    de10 = drivers.by_id()["DE10-8"]
    assert de10.simulation.published == {"le_mh": 0.1}
    assert de10.simulation.assumed == {}
    assert de10.simulation.fitted == {}
    assert de10.simulation.complete is False
    assert de10.simulation.model_available is False
    assert "re_ohm" in de10.simulation.unavailable
    assert de10.calibration.has_measured_terminal_transfer is False


def test_coaxial_multiport_keeps_refusing_scalar_coupling(drivers):
    for component_id in ("4590-8", "4590-16"):
        record = drivers.by_id()[component_id]
        assert record.simulation.model_available is False
        assert "coaxial" in record.simulation.reason
        with pytest.raises(UnsupportedArchitecture):
            record.driver_spec.as_compression_driver()


def test_price_is_not_part_of_an_acoustic_identity(drivers):
    original = drivers.by_id()["DE250-8"]
    assert original.economics is not None
    cheaper = original.economics.__class__(
        **{**original.economics.__dict__, "price_usd": 1.0, "price_unverified_reason": None}
    )
    repriced = original.with_economics(cheaper)
    assert repriced.identity_key == original.identity_key
    assert repriced.price_tier == "under_75"
    assert repriced.evidence.completeness > original.evidence.completeness or (
        "price" in repriced.evidence.present
    )
    # removing the economics row entirely must not change the identity either
    assert original.with_economics(None).identity_key == original.identity_key


def test_body_dimensions_are_not_part_of_the_acoustic_identity(drivers):
    record = drivers.by_id()["D290Py-B-8"]
    assert record.mechanical is not None
    bigger = record.mechanical.__class__(
        **{**record.mechanical.__dict__, "body_od_mm": 999.0}
    )
    altered = dataclasses.replace(record, mechanical=bigger)
    assert altered.identity_key == record.identity_key


def test_unknown_price_is_unknown_not_zero(drivers):
    record = drivers.by_id()["CDX1-1425-8"]
    assert record.price_usd is None
    assert record.price_tier is None
    assert record.economics.price_unverified_reason
    assert record.availability == "back_ordered"
    assert "price" in record.evidence.missing


def test_evidence_report_names_every_missing_item(drivers):
    record = drivers.by_id()["D2200Ph-8"]
    assert record.evidence.required == COMPRESSION_EVIDENCE_ITEMS
    assert "exit_angle_convention" in record.evidence.missing
    assert "adaptation_throat" in record.evidence.missing
    assert 0.0 < record.evidence.completeness < 1.0


def test_woofer_records_keep_geometry_gaps_visible(woofers):
    by_id = woofers.by_id()
    assert set(by_id) == {
        "faitalpro_10pr300",
        "faitalpro_10pr320",
        "faitalpro_12pr300",
        "faitalpro_12pr320",
        "faitalpro_8pr155",
        "prv_10w650a",
    }
    assert not woofers.rejected
    for record in woofers.records:
        assert record.cabinet is not None
        assert record.cabinet.complete_for_installed_bem is False
        assert "cone_depth_mm" in record.cabinet.missing_fields
        # C8 publishes Re, not rated nominal impedance
        assert record.impedance_ohm is None
        assert record.simulation.kind == "ts_lumped"
        assert record.calibration.has_measured_terminal_transfer is False


def test_library_is_deterministic_and_sorted():
    first = load_component_library()
    second = load_component_library()
    assert [r.component_id for r in first.records] == [r.component_id for r in second.records]
    assert first.records == second.records
    keys = [(r.kind, r.component_id) for r in first.records]
    assert keys == sorted(keys)
    assert len(first.of_kind("compression_driver")) == 24
    assert len(first.of_kind("woofer")) == 6


def test_kind_mismatch_between_companion_and_record_is_refused(tmp_path):
    economics = yaml.safe_load(
        (REPO / "drivers" / "market" / "economics_us_2026-12-14.yaml").read_text(encoding="utf-8")
    )
    for record in economics["records"]:
        if record["component_id"] == "DE10-8":
            record["component_kind"] = "woofer"
    path = tmp_path / "mismatch.yaml"
    path.write_text(yaml.safe_dump(economics, sort_keys=False), encoding="utf-8")
    with pytest.raises(ComponentLibraryError, match="not compression_driver"):
        load_compression_library(economics_path=path)


def test_default_catalog_path_is_the_repo_catalog():
    from hornlab_search.components.library import REPO_ROOT

    assert REPO_ROOT == REPO
    assert (REPO_ROOT / "drivers" / "catalog").is_dir()
