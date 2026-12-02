"""Additive catalog / GUI discovery regressions; no solver or meshing."""
from pathlib import Path

from hornlab_search.gui import data_hw_new as H
from hornlab_search.system import woofer_seed as W

ROOT = Path(__file__).resolve().parents[2]
NEW = {
    "bc_10ndl64", "bc_10nw76", "eighteensound_10nmb420",
    "eighteensound_10nmba520", "eighteensound_10nw650",
    "eighteensound_10nw750", "faitalpro_10pr330", "faitalpro_10rs430",
    "purifi_ptt10_0x04_nab_01", "purifi_ptt10_0x08_nab_01",
    "sbacoustics_satori_wo24p_8",
}


def test_additive_catalog_loads_and_is_selectable():
    catalog = W.load_driver_catalog(sorted(NEW))
    assert not catalog.rejected
    assert {entry.driver_id for entry in catalog.entries} == NEW
    assert all(entry.driver.data_quality["supports_lf_ts_screening"]
               for entry in catalog.entries)
    assert all(not entry.driver.data_quality["supports_installed_exterior_bem"]
               for entry in catalog.entries)
    response = H.hw_drivers(ROOT, ROOT / "system_runs")
    by_id = {d["driver_id"]: d for d in response["drivers"]}
    assert NEW <= by_id.keys()
    for key in NEW:
        assert by_id[key]["ts_verified"]
        assert by_id[key]["provenance"]["ts_source"].startswith("https://")
    assert H._drivers_arg(ROOT, sorted(NEW)) == sorted(NEW)
    argv = H.screen_argv(ROOT, {
        "spec": "examples/systems/two_way_80x50_700_research.yaml",
        "asset_id": "10fe5028a87c6fed",
        "drivers": sorted(NEW),
    })
    assert set(NEW) <= set(argv)


def test_archived_default_study_cohort_not_changed():
    assert W.DEFAULT_DRIVER_STEMS == (
        "faitalpro_10pr300", "faitalpro_10pr320",
        "faitalpro_12pr300", "faitalpro_12pr320",
    )


def test_purifi_variants_preserve_voltage_sensitivity_and_conservative_power():
    catalog = W.load_driver_catalog([
        "purifi_ptt10_0x04_nab_01", "purifi_ptt10_0x08_nab_01"])
    four, eight = [entry.cone for entry in catalog.entries]
    assert four.re_ohm == 3.9 and eight.re_ohm == 6.4
    assert four.sens_db_2v83 == 88 and eight.sens_db_2v83 == 84.2
    assert four.raw["xmax_mm"] == eight.raw["xmax_mm"] == 14.75
    assert four.xmax_m == eight.xmax_m == 14.75 * 1e-3
    assert four.p_aes_w == eight.p_aes_w == 135
    assert all("NOT AES equivalent" in driver.notes for driver in (four, eight))
