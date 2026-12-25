"""Quick two-way check: known physics, honest gaps, sourced records. CPU only, no archive needed."""
import math
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.meh.drivers import load_cone
from hornlab_search.system import bass_reference as BR
from hornlab_search.system import quick_two_way as Q
from hornlab_search.system.piston import first_minus6db_angle, piston_directivity

ROOT = Path(__file__).resolve().parents[2]
TS = ROOT / "examples/systems/driver_ts"
F = [float(x) for x in np.geomspace(400, 2600, 24)]


def cone(stem="faitalpro_10pr320"):
    return load_cone(stem, directory=TS)


def horn(h, v=60.0, load=1.0, **extra):
    n = len(F)
    return {"freqs_hz": F, "main_lobe_h_deg": h if isinstance(h, list) else [h] * n, "main_lobe_v_deg": [v] * n,
            "main_lobe_h_censored": [0] * n, "main_lobe_v_censored": [0] * n, "re_z_throat": [load] * n, **extra}


def test_bass_matches_bassbox_and_reports_the_port():
    out = Q.bass(cone(), kind="vented", volume_l=50, tuning_hz=42, port_area_cm2=80)
    box = BR.bassbox.Box("vented", 50, 42, 80, out["port_length_mm"])
    assert out["tuning_hz"] == pytest.approx(42, abs=0.05)
    f = BR.LF_FREQS_HZ
    assert out["f3_hz"] == pytest.approx(BR.bassbox._f3_hz(f, BR.bassbox.evaluate(f, cone(), box).spl_db), abs=0.1)
    assert Q.bass(cone(), kind="sealed", volume_l=30)["port_length_mm"] is None
    with pytest.raises(ValueError, match="too short to build"):
        Q.bass(cone(), kind="vented", volume_l=200, tuning_hz=100, port_area_cm2=20)
    for bad in ({"volume_l": "nan"}, {"volume_l": -1}, {"volume_l": True}):
        with pytest.raises(ValueError):
            Q.bass(cone(), kind="sealed", **bad)


def test_edge_difference_is_zero_for_a_horn_as_wide_as_the_piston():
    c = cone()
    width = 2 * first_minus6db_angle(1600.0, math.sqrt(c.sd_m2 / math.pi))
    s = Q.match(horn(width), c, mouth_height_mm=400, xo_hz=1600)["selected"]
    assert s["hz"] == 1600 and abs(s["edge_difference_h_db"]) <= 0.1 and s["match"] == "close"
    # below ka 2.2 an infinite-baffle piston has no -6 dB width, but the edge comparison still works
    low = Q.match(horn(90.0), c, mouth_height_mm=400, xo_hz=800)["selected"]
    assert low["woofer_deg"] is None and low["edge_difference_h_db"] > 2


def test_suggestion_is_the_lowest_frequency_that_passes_every_check():
    free = Q.match(horn(80.0), cone(), mouth_height_mm=400)
    assert free["suggested"]["match"] == "fair"
    driver = Q.match(horn(80.0), cone(), mouth_height_mm=400, cd_min_hz=1500)["suggested"]
    assert driver["hz"] >= 1500 > free["suggested"]["hz"]
    limited = Q.match(horn(80.0), cone(), mouth_height_mm=400, cd_min_hz=1500, woofer_max_hz=1400)
    assert limited["suggested"] is None and limited["selected"] is None
    weak = Q.match(horn(80.0, load=0.4), cone(), mouth_height_mm=400)
    assert weak["suggested"] is None and any("throat loading" in x for x in weak["selected"]["cautions"])


def test_censored_missing_and_sparse_widths_are_never_invented():
    censored = horn(80.0, main_lobe_h_censored=[1] * len(F))
    assert Q.match(censored, cone(), mouth_height_mm=None)["selected"] is None
    sparse = {"freqs_hz": [400.0, 2500.0], "main_lobe_h_deg": [80.0, 80.0], "main_lobe_v_deg": [60.0, 60.0]}
    out = Q.match(sparse, cone(), mouth_height_mm=None)
    assert out["suggested"] is None and set(out["curve"]["horn_h_deg"][1:-1]) == {None}
    legacy = {"freqs_hz": F, "bw_h_deg": [180.0] * len(F), "bw_v_deg": [60.0] * len(F)}
    assert Q.match(legacy, cone(), mouth_height_mm=None)["selected"] is None


def test_vertical_null_follows_source_spacing():
    s = Q.match(horn(80.0), cone(), mouth_height_mm=400, xo_hz=1000)
    d = (400 + cone().frame_od_mm) / 2
    assert s["selected"]["vertical_null_deg"] == pytest.approx(math.degrees(math.asin(343e3 / (2000 * d))), abs=0.3)


def test_measurement_records_are_sourced_and_support_the_piston_model():
    records = sorted((ROOT / Q.MEASUREMENTS_DIR).glob("*.yaml"))
    assert len(records) >= 3
    for path in records:
        data, c = Q.load_measurements(ROOT, path.stem), cone(path.stem)
        hz = data["beam_check"]["minus3db_30deg_hz"]
        level = 20 * math.log10(abs(piston_directivity(hz, math.sqrt(c.sd_m2 / math.pi), 30.0)))
        if c.sd_cm2 < 460:                      # 10-inch: the ideal piston holds
            assert level == pytest.approx(-3.0, abs=0.6), path.stem
        a = Q.beam_model(c, data)["radius_m"]   # every woofer: its own lab point is reproduced
        assert 20 * math.log10(abs(piston_directivity(hz, a, 30.0))) == pytest.approx(-3.0, abs=0.05)
    limited, info = Q.with_measured_excursion(cone("faitalpro_10pr330"), Q.load_measurements(ROOT, "faitalpro_10pr330"))
    assert limited.xmax_mm == pytest.approx(4.99) and info["published_mm"] == 7.37
    kept, _ = Q.with_measured_excursion(cone("bc_10nw76"), Q.load_measurements(ROOT, "bc_10nw76"))
    assert kept.xmax_mm == pytest.approx(6.8)               # a higher measured limit never raises it


def test_unsourced_measurement_record_is_refused(tmp_path):
    folder = tmp_path / Q.MEASUREMENTS_DIR
    folder.mkdir(parents=True)
    (folder / "x.yaml").write_text(f"schema: {Q.MEASUREMENT_SCHEMA}\ndriver_id: x\nfacts:\n  - text: flat\n")
    with pytest.raises(ValueError, match="source_url"):
        Q.load_measurements(tmp_path, "x")
    assert Q.load_measurements(tmp_path, "other") is None


def test_options_work_without_explorer_data(tmp_path):
    from hornlab_search.gui.data_hw_quick import hw_quick, hw_quick_options
    (tmp_path / "examples/systems").mkdir(parents=True)
    out = hw_quick_options(tmp_path)
    assert out["default_horn"] is None and "EXPLORER_DATA_BUNDLE" in out["notes"][-1]
    with pytest.raises(ValueError, match="unknown woofer"):
        hw_quick(tmp_path, {"woofer": ["../secrets"]})


def test_twelve_inch_cones_use_the_lab_average_not_the_ideal_piston():
    twelve, ten = Q.beam_model(cone("faitalpro_12pr300"), None), Q.beam_model(cone(), None)
    assert ten["basis"] == "ideal piston" and ten["factor"] == 1.0
    assert twelve["basis"].startswith("average") and 0.65 < twelve["factor"] < 0.72
    level = 20 * math.log10(abs(piston_directivity(930.0, twelve["radius_m"], 30.0)))
    assert level == pytest.approx(-3.0, abs=0.3)


def test_every_library_woofer_loads_and_is_self_consistent():
    for path in TS.glob("*.yaml"):
        c = cone(path.stem)
        mms_kg = c.mms_kg
        if path.stem == "prv_10w650a":
            # The maker's Mms-Mmd gap is a one-sided air load; the model adds a two-sided one, so
            # its mass is 38.99 g against a published 34.04 g (conflict recorded in the YAML).
            # Pin that conflict, and hold the published numbers to the same 5 %.
            assert mms_kg == pytest.approx(0.03899, rel=0.002)
            mms_kg = float(c.raw["mms_g"]) / 1e3
        cms = 1.0 / ((2 * math.pi * c.fs_hz) ** 2 * mms_kg)
        vas_l = 1.2 * 343.0 ** 2 * c.sd_m2 ** 2 * cms * 1e3
        # 10NMB420 is discontinued and its maker page is gone; its published Vas disagrees by 16%.
        assert vas_l == pytest.approx(float(c.raw["vas_l"]), rel=0.17 if path.stem == "eighteensound_10nmb420" else 0.05), path.stem
