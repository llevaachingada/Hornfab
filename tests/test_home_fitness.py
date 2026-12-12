"""Close-out D-21 Phase S: the opt-in Home research fitness ``home_w1_v1``."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from hornlab_search.search import home_fitness as hf

ANGLES = np.arange(-90.0, 90.0 + 1e-9, 2.5)
FREQS = np.geomspace(300.0, 8000.0, 24)


def _plane(widths_deg) -> np.ndarray:
    """Parabolic-in-dB beam: exactly -6 dB at +/- width/2 at each frequency."""
    half = np.asarray(widths_deg, dtype=float)[:, None] / 2.0
    return 90.0 - 6.0 * (ANGLES[None, :] / half) ** 2


def _resp(h_widths, v_widths, re_z=1.0, freqs=FREQS):
    n = len(freqs)
    h = np.broadcast_to(np.asarray(h_widths, dtype=float), (n,)) if np.ndim(h_widths) == 0 else h_widths
    v = np.broadcast_to(np.asarray(v_widths, dtype=float), (n,)) if np.ndim(v_widths) == 0 else v_widths
    return SimpleNamespace(freqs_hz=np.asarray(freqs), h_angles_deg=ANGLES, v_angles_deg=ANGLES,
                           spl_h_db=_plane(h), spl_v_db=_plane(v),
                           z_throat=np.full(n, re_z, dtype=complex))


def test_constant_beam_in_window_scores_zero_plus_size():
    fit, t = hf.home_w1_fitness(_resp(80.0, 50.0), size_penalty=0.25)
    assert t["w1_status"] == "valid"
    assert t["fit_A1"] == pytest.approx(0.0, abs=1e-9)
    assert t["fit_angle_miss"] == pytest.approx(0.0, abs=1e-12)
    assert t["fit_load"] == pytest.approx(0.0, abs=1e-12)
    assert fit == pytest.approx(0.25, abs=1e-9)


def test_constant_46_ties_constant_50():
    """OWNER RULE: one constant angle anywhere in the window scores the same."""
    a, _ = hf.home_w1_fitness(_resp(80.0, 46.0))
    b, _ = hf.home_w1_fitness(_resp(80.0, 50.0))
    assert a == pytest.approx(b, abs=1e-9)


def test_wandering_beam_is_worse_than_constant():
    wander = np.where(np.arange(len(FREQS)) % 2 == 0, 46.0, 54.0)
    steady, _ = hf.home_w1_fitness(_resp(80.0, 50.0))
    moving, t = hf.home_w1_fitness(_resp(80.0, wander))
    assert t["w1_v_rms_deg"] > 2.0
    assert moving > steady + 0.3


def test_out_of_window_angle_pays_miss_not_wobble():
    fit, t = hf.home_w1_fitness(_resp(80.0, 60.0))
    assert t["fit_A1"] == pytest.approx(0.0, abs=1e-9)
    # W1 uses the exact half-pressure threshold (20 log10 0.5 = -6.0206 dB), so the synthetic
    # 60 deg beam (-6.000 dB at +/-30) measures 60 * sqrt(6.0206 / 6) deg, up to the linear-in-dB
    # interpolation error between 2.5 deg samples on a curved beam (< 0.02 deg here).
    measured = 60.0 * np.sqrt(-20.0 * np.log10(0.5) / 6.0)
    assert t["w1_v_miss_deg"] == pytest.approx(measured - 55.0, abs=0.02)
    expected = 2.0 * (t["w1_v_miss_deg"] / 5.0) ** 2
    assert expected == pytest.approx(2.0 * ((measured - 55.0) / 5.0) ** 2, abs=0.02)
    assert t["fit_angle_miss"] == pytest.approx(expected, abs=1e-12)
    assert fit == pytest.approx(expected, abs=1e-12)


def test_load_deficit_counts_only_below_half():
    fit_ok, _ = hf.home_w1_fitness(_resp(80.0, 50.0, re_z=0.6))
    fit_low, t = hf.home_w1_fitness(_resp(80.0, 50.0, re_z=0.35))
    assert fit_ok == pytest.approx(0.0, abs=1e-9)
    # d = 0.15 everywhere -> (0.6*0.15 + 0.4*0.15)/0.15 = 1.0, weighted 1/3
    assert t["fit_load"] == pytest.approx(1.0, abs=1e-9)
    assert fit_low == pytest.approx(1.0 / 3.0, abs=1e-9)


def test_unmeasurable_response_sits_between_cap_and_failure():
    short = np.geomspace(300.0, 1200.0, 6)            # no V support above 1.6 kHz
    fit, t = hf.home_w1_fitness(_resp(80.0, 50.0, freqs=short))
    assert fit == hf.UNMEASURED_FITNESS
    assert hf.FITNESS_CAP < hf.UNMEASURED_FITNESS < 1000.0
    assert t["fit_raw"] == hf.UNMEASURED_FITNESS


def test_cap_saturates_and_records_raw():
    fit, t = hf.home_w1_fitness(_resp(80.0, 50.0), size_penalty=10_000.0)
    assert fit == hf.FITNESS_CAP
    assert t["fit_saturated"] is True
    assert t["fit_raw"] > hf.FITNESS_CAP


def _config_with(tmp_path, fitness):
    import yaml

    from hornlab_search.config import load_config

    src = Path(__file__).resolve().parents[1] / "examples/typologies/home_next_2026-12-09/a.yaml"
    raw = yaml.safe_load(src.read_text(encoding="utf-8"))
    raw["brief_file"] = str((src.parent / raw["brief_file"]).resolve())
    if fitness is not None:
        raw["search"]["fitness"] = fitness
    out = tmp_path / "cfg.yaml"
    out.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    return load_config(out)


def test_config_accepts_fitness_key_and_refuses_unknown_value(tmp_path):
    from hornlab_search.config import ConfigError

    assert _config_with(tmp_path, "home_w1_v1").search.fitness == "home_w1_v1"
    assert _config_with(tmp_path, None).search.fitness == ""
    with pytest.raises(ConfigError):
        _config_with(tmp_path, "v12")
