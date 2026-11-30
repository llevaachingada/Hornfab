"""WP2 driver-catalog tests (2026-11-27).

Covers the frozen acceptance list: schema strictness/nulls, the HF1440/HF200/HD1480T/Axi2050/BMS/JBL
anchors, 8/16 ohm isolation, no coil-to-Sd or nominal-to-actual inference, interface matching, cache
reuse and f11 values. No GPU/solver is touched.
"""
from __future__ import annotations

import copy
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from hornlab_search.driver.catalog import (
    DRIVERS_CATALOG,
    DriverCatalogError,
    DriverModelIncomplete,
    DriverSpec,
    UnsupportedArchitecture,
    cache_reusable,
    f11_hz,
    interface_matches_response,
    load_catalog,
    load_driver,
    validate_driver_spec,
)
from hornlab_search.metrics.loading import SourcePortSpec
from hornlab_search.solve.cache import load_response

REPO = Path(__file__).resolve().parents[1]
CATALOG_DIR = REPO / "drivers" / "catalog"
BASE_YAML = CATALOG_DIR / "faitalpro_hf1440_8.yaml"
#: Pre-solved h065 response (CPU-only; read from the stored ``response.npz``).
H065_RESPONSE = (
    REPO / "runs" / "20261125T131111Z-verify-1f727a" / "designs"
    / "aaccb6c1b730" / "response.npz"
)

#: Every YAML row from the plan research-annex table, with the JBL and BMS impedance variants split
#: into separate identities (16 model rows -> 18 identities).
EXPECTED_VARIANTS = {
    "HF1440-8",
    "HF108-8",
    "HF146-16",
    "HF200-8",
    "HMF200-8",
    "DE250-8",
    "DE1090TN-16",
    "DE1085TN-8",
    "ND1460A-16",
    "HD1480T-8",
    "CDX1-1412-8",
    "CDX14-3050-8",
    "CDX20-3000-8",
    "Axi2050-8",
    "4590-8",
    "4590-16",
    "2451H-8",
    "2451J-16",
}


@pytest.fixture(scope="module")
def catalog() -> dict[str, DriverSpec]:
    return load_catalog(CATALOG_DIR)


def _base_raw() -> dict:
    with BASE_YAML.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _write_raw(tmp_path: Path, raw: dict, name: str = "bad.yaml") -> Path:
    path = tmp_path / name
    path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    return path


# ------------------------------------------------------------------------------------------------
# Catalog level
# ------------------------------------------------------------------------------------------------
def test_all_yaml_load_and_all_anchors_present(catalog):
    assert set(catalog) == EXPECTED_VARIANTS
    assert len(catalog) == len(EXPECTED_VARIANTS) == 18
    assert all(isinstance(spec, DriverSpec) for spec in catalog.values())
    # default root is the repo catalog
    assert load_catalog() == catalog


def test_duplicate_variant_is_rejected(tmp_path):
    raw = _base_raw()
    _write_raw(tmp_path, raw, "a.yaml")
    _write_raw(tmp_path, raw, "b.yaml")
    with pytest.raises(DriverCatalogError, match="duplicate driver variant"):
        load_catalog(tmp_path)


# ------------------------------------------------------------------------------------------------
# Schema strictness
# ------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "mutate",
    [
        lambda r: r.__setitem__("bogus", 1),
        lambda r: r["identity"].__setitem__("bogus", 1),
        lambda r: r["interface"].__setitem__("bogus", 1),
        lambda r: r["model"].__setitem__("bogus", 1),
        lambda r: r["limits"].__setitem__("bogus", 1),
        lambda r: r["model"].__setitem__("published", {"not_a_p12_key": 1.0}),
        lambda r: r["model"].__setitem__("unavailable", ["not_a_p12_key"]),
        lambda r: r.__setitem__("schema", "wrong_schema"),
        lambda r: r["identity"].__setitem__("architecture", "not_an_architecture"),
        lambda r: r["interface"].__setitem__("exit_angle_convention", "not_a_convention"),
        lambda r: r["identity"].__setitem__("evidence_grade", "not_a_grade"),
    ],
)
def test_schema_rejects_unknown_or_invalid_keys(tmp_path, mutate):
    raw = copy.deepcopy(_base_raw())
    mutate(raw)
    path = _write_raw(tmp_path, raw)
    with pytest.raises(DriverCatalogError):
        load_driver(path)


def test_schema_preserves_nulls(tmp_path):
    raw = _base_raw()
    # The source file really carries explicit nulls...
    assert "exit_angle_deg" in raw["interface"] and raw["interface"]["exit_angle_deg"] is None
    assert "xmax_mm" in raw["limits"] and raw["limits"]["xmax_mm"] is None
    spec = load_driver(BASE_YAML)
    # ...and the parsed spec keeps them as None instead of dropping/defaulting them.
    assert spec.interface.exit_angle_deg is None
    assert spec.interface.adaptation_throat_length_mm is None
    assert spec.limits.xmax_mm is None
    assert spec.limits.calibrated_validity_band_hz is None


def test_p12_complete_must_match_published_data(tmp_path):
    raw = copy.deepcopy(_base_raw())
    raw["model"]["p12_complete"] = True
    with pytest.raises(DriverCatalogError, match="p12_complete"):
        load_driver(_write_raw(tmp_path, raw))


def test_unavailable_must_declare_every_absent_required_key(tmp_path):
    raw = copy.deepcopy(_base_raw())
    raw["model"]["unavailable"] = [k for k in raw["model"]["unavailable"] if k != "sd_cm2"]
    with pytest.raises(DriverCatalogError, match="unavailable"):
        load_driver(_write_raw(tmp_path, raw))


def test_unavailable_cannot_list_a_published_key(tmp_path):
    raw = copy.deepcopy(_base_raw())
    raw["model"]["unavailable"].append("re_ohm")
    with pytest.raises(DriverCatalogError, match="unavailable"):
        load_driver(_write_raw(tmp_path, raw))


# ------------------------------------------------------------------------------------------------
# Anchor behaviour
# ------------------------------------------------------------------------------------------------
def test_hf1440_interface_and_incomplete_p12(catalog):
    spec = catalog["HF1440-8"]
    assert spec.interface.actual_exit_diameter_mm == pytest.approx(35.8)
    assert spec.interface.exit_angle_convention == "combined_exit"
    assert spec.interface.adaptation_throat == "none"
    assert spec.limits.min_crossover_hz == pytest.approx(700.0)
    assert "12 dB/oct" in spec.limits.min_crossover_filter
    assert spec.model.p12_complete is False
    assert spec.model.published["re_ohm"] == pytest.approx(6.8)

    with pytest.raises(DriverModelIncomplete) as excinfo:
        spec.as_compression_driver()
    missing = set(excinfo.value.missing)
    assert missing == {"sd_cm2", "mmd_g", "fs_hz", "cms_mm_per_n", "qms", "bl_tm"}
    assert "re_ohm" not in missing  # published, must not be reported missing


def test_hf200_conical_adapter_and_separate_lower_band_power(catalog):
    spec = catalog["HF200-8"]
    assert spec.interface.actual_exit_diameter_mm == pytest.approx(50.8)
    assert spec.interface.adaptation_throat == "conical"
    assert spec.interface.exit_angle_deg == pytest.approx(24.0)
    assert spec.limits.power_aes_w == pytest.approx(70.0)
    cond = spec.limits.power_condition or ""
    assert "0.9 kHz" in cond and "0.65 kHz" in cond
    assert "70 W" in cond and "50 W" in cond


def test_hd1480t_conflict_recorded_not_silently_chosen(catalog):
    spec = catalog["HD1480T-8"]
    assert spec.interface.actual_exit_diameter_mm == pytest.approx(35.0)
    assert spec.limits.min_crossover_hz == pytest.approx(800.0)
    text = " ".join(
        filter(
            None,
            [spec.limits.min_crossover_condition, spec.notes],
        )
    ).lower()
    assert "1,2khz" in text or "1.2 khz" in text or "1.2khz" in text
    assert "0.8" in text


def test_axi2050_min_crossover_is_null_not_frequency_range(catalog):
    spec = catalog["Axi2050-8"]
    assert spec.limits.min_crossover_hz is None
    assert spec.limits.frequency_range_hz == (300.0, 20000.0)
    text = " ".join(filter(None, [spec.limits.min_crossover_condition, spec.notes])).lower()
    assert "frequency range" in text
    assert "not a minimum crossover" in text


def test_bms_coaxial_multiport_refuses_scalar_coupling(catalog):
    for key in ("4590-8", "4590-16"):
        spec = catalog[key]
        assert spec.identity.architecture == "coaxial_multiport"
        with pytest.raises(UnsupportedArchitecture):
            spec.as_compression_driver()
    assert catalog["4590-8"].identity.impedance_ohm == 8
    assert catalog["4590-16"].identity.impedance_ohm == 16


def test_jbl_variants_are_separate_and_pdf_exit_is_used(catalog):
    h = catalog["2451H-8"]
    j = catalog["2451J-16"]
    assert h.identity.variant != j.identity.variant
    assert h.identity.impedance_ohm == 8 and j.identity.impedance_ohm == 16
    # Actual exit read from the primary PDF; not the nominal 1.5 in class (38.1 mm).
    assert h.interface.actual_exit_diameter_mm == pytest.approx(38.0)
    assert j.interface.actual_exit_diameter_mm == pytest.approx(38.0)
    assert h.interface.actual_exit_diameter_mm != pytest.approx(38.1)
    # Variant-specific published motor values, not copied between variants.
    assert h.model.published["re_ohm"] == pytest.approx(4.3)
    assert j.model.published["re_ohm"] == pytest.approx(8.5)
    assert h.model.published["bl_tm"] == pytest.approx(12.7)
    assert j.model.published["bl_tm"] == pytest.approx(18.0)
    # No separately labelled minimum crossover in the PDF.
    assert h.limits.min_crossover_hz is None and j.limits.min_crossover_hz is None
    for spec in (h, j):
        with pytest.raises(DriverModelIncomplete):
            spec.as_compression_driver()


def test_8_and_16_ohm_variants_never_mix(catalog):
    for key, spec in catalog.items():
        if key.endswith("-16"):
            assert spec.identity.impedance_ohm == 16, key
        elif key.endswith("-8"):
            assert spec.identity.impedance_ohm == 8, key
        else:  # pragma: no cover - guards the fixture naming convention
            pytest.fail(f"unexpected variant suffix: {key}")
    assert catalog["HF1440-8"].identity.impedance_ohm != catalog["HF146-16"].identity.impedance_ohm


# ------------------------------------------------------------------------------------------------
# No invented parameters
# ------------------------------------------------------------------------------------------------
def test_no_coil_diameter_to_sd_and_no_nominal_to_actual(catalog):
    # No compression-driver Sd was published for any anchor, so none may be invented.
    for key, spec in catalog.items():
        assert "sd_cm2" not in spec.model.published, key
        assert "sd_cm2" in spec.model.unavailable, key

    # Where nominal and actual differ, the actual diameter is stored, not nominal * 25.4.
    assert catalog["HF1440-8"].interface.actual_exit_diameter_mm == pytest.approx(35.8)
    assert catalog["HF1440-8"].interface.actual_exit_diameter_mm != pytest.approx(1.4 * 25.4)
    assert catalog["CDX1-1412-8"].interface.actual_exit_diameter_mm == pytest.approx(25.0)
    assert catalog["CDX1-1412-8"].interface.actual_exit_diameter_mm != pytest.approx(1.0 * 25.4)
    assert catalog["2451H-8"].interface.actual_exit_diameter_mm == pytest.approx(38.0)
    assert catalog["2451H-8"].interface.actual_exit_diameter_mm != pytest.approx(1.5 * 25.4)

    # f11 uses the actual diameter, so 25.0 and 25.4 are not interchangeable.
    assert f11_hz(25.0) != pytest.approx(f11_hz(25.4))


# ------------------------------------------------------------------------------------------------
# Interface matching
# ------------------------------------------------------------------------------------------------
class _Port:
    def __init__(self, *, diameter_mm=None, area_m2=None, shape_verified=False):
        if diameter_mm is not None:
            self.diameter_mm = diameter_mm
        if area_m2 is not None:
            self.area_m2 = area_m2
        self.shape_verified = shape_verified


def test_interface_match_declared_diameter(catalog):
    hf1440 = catalog["HF1440-8"]
    match = interface_matches_response(hf1440, _Port(diameter_mm=35.8, shape_verified=True))
    assert match.matched is True
    assert match.method == "declared_diameter"
    assert match.shape_verified is True
    assert match.tolerance_mm == pytest.approx(0.5)


def test_interface_mismatch_declared_diameter(catalog):
    match = interface_matches_response(catalog["HF1440-8"], _Port(diameter_mm=50.8))
    assert match.matched is False
    assert match.delta_mm == pytest.approx(15.0)


def test_interface_match_area_equivalent_is_not_shape_verified(catalog):
    area = 3.141592653589793 * (25.0e-3 / 2.0) ** 2  # 25.0 mm circle
    match = interface_matches_response(catalog["DE250-8"], _Port(area_m2=area))
    assert match.method == "area_equivalent"
    assert match.response_diameter_mm == pytest.approx(25.0, abs=1e-6)
    assert match.matched is True
    assert match.shape_verified is False


def test_interface_match_unresolved(catalog):
    match = interface_matches_response(catalog["HF1440-8"], None)
    assert match.matched is False
    assert match.method == "unresolved"
    assert match.shape_verified is False


def test_interface_match_real_source_port_uses_driven_area(catalog):
    """Regression: a real SourcePortSpec carries area as driven_area_m2, not area_m2."""
    assert H065_RESPONSE.is_file(), f"missing h065 stored response: {H065_RESPONSE}"
    spec = catalog["HF1440-8"]
    source = SourcePortSpec.from_response(load_response(H065_RESPONSE))
    assert source.diameter_mm is None
    assert source.driven_area_m2 == pytest.approx(0.0010115642925069917)

    match = interface_matches_response(spec, source)
    assert match.matched is True
    assert match.method == "area_equivalent"
    assert match.shape_verified is False
    assert match.response_diameter_mm == pytest.approx(35.8882, abs=1e-3)
    assert match.delta_mm == pytest.approx(0.0882, abs=1e-3)

    # A declared diameter of 25.0 mm with the same driven area must refuse: the declared
    # branch wins and is compared, never the area-equivalent diameter.
    declared_25 = replace(source, diameter_mm=25.0)
    refused = interface_matches_response(spec, declared_25)
    assert refused.matched is False
    assert refused.method == "declared_diameter"
    assert refused.response_diameter_mm == pytest.approx(25.0)
    assert refused.delta_mm == pytest.approx(abs(35.8 - 25.0))


# ------------------------------------------------------------------------------------------------
# Cache reuse
# ------------------------------------------------------------------------------------------------
def test_cache_reuse_same_interface_different_motor(catalog):
    h = catalog["2451H-8"]
    j = catalog["2451J-16"]
    reusable, reason = cache_reusable(h, j, interface_unchanged=True)
    assert reusable is True, reason
    assert "motor" in reason


def test_cache_not_reusable_when_interface_flag_says_changed(catalog):
    h = catalog["2451H-8"]
    j = catalog["2451J-16"]
    reusable, reason = cache_reusable(h, j, interface_unchanged=False)
    assert reusable is False
    assert "changed" in reason


def test_cache_not_reusable_when_catalog_interface_differs(catalog):
    reusable, reason = cache_reusable(
        catalog["HF1440-8"], catalog["HF200-8"], interface_unchanged=True
    )
    assert reusable is False
    assert "interface fields differ" in reason


def test_cache_not_reusable_for_coaxial(catalog):
    reusable, reason = cache_reusable(
        catalog["4590-8"], catalog["4590-16"], interface_unchanged=True
    )
    assert reusable is False
    assert "coaxial" in reason


def test_cache_reuse_identical_spec(catalog):
    spec = catalog["HF1440-8"]
    reusable, reason = cache_reusable(spec, spec, interface_unchanged=True)
    assert reusable is True
    assert "identical" in reason


# ------------------------------------------------------------------------------------------------
# f11
# ------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "diameter_mm, expected_khz",
    [
        (25.0, 8.04),
        (25.4, 7.91),
        (35.5, 5.66),
        (35.6, 5.65),
        (35.8, 5.61),
        (36.0, 5.58),
        (38.0, 5.29),
        (50.0, 4.02),
        (50.8, 3.96),
    ],
)
def test_f11_matches_plan_table(diameter_mm, expected_khz):
    assert f11_hz(diameter_mm) / 1000.0 == pytest.approx(expected_khz, abs=0.02)


def test_f11_rejects_invalid_diameter():
    with pytest.raises(DriverCatalogError):
        f11_hz(0.0)
    with pytest.raises(DriverCatalogError):
        f11_hz(-35.8)


# ------------------------------------------------------------------------------------------------
# Direct-construction validation
# ------------------------------------------------------------------------------------------------
def test_validate_driver_spec_rejects_bad_impedance(catalog):
    import dataclasses

    spec = catalog["HF1440-8"]
    bad_identity = dataclasses.replace(spec.identity, impedance_ohm=0.0)
    bad = dataclasses.replace(spec, identity=bad_identity)
    with pytest.raises(DriverCatalogError, match="impedance_ohm"):
        validate_driver_spec(bad)
