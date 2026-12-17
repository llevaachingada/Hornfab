"""Alignment sidecar: cancellation oracles, the phase-sign equality, and no change to the scorer."""
from __future__ import annotations

import inspect
import json
import math
import shutil
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.system import alignment_study as al
from hornlab_search.system import dsp
from hornlab_search.system import speaker_score as ss

_CONTROL_DIR = (Path(__file__).resolve().parents[2] / "system_runs"
                / "campaign_home_2026-12-11_epw8" / "cases" / "7432736f593c__12in")


def test_cancellation_oracles():
    assert al.cancellation_db(1 + 0j, 1 + 0j) == pytest.approx(0.0, abs=1e-12)
    assert al.cancellation_db(1 + 0j, 1j) == pytest.approx(20 * math.log10(math.sqrt(2) / 2), abs=1e-9)
    assert al.cancellation_db(1 + 0j, -1 + 0j) == pytest.approx(-200.0)


def test_coverage_loss_is_not_a_null():
    """Both drivers 20 dB down but in phase: the direction is quiet, not cancelled."""
    assert al.cancellation_db(0.1 + 0j, 0.1 + 0j) == pytest.approx(0.0, abs=1e-12)
    assert al.cancellation_db(1.0 + 0j, -0.01 + 0j) > -0.2


def test_missing_data_is_refused():
    for bad in (np.nan, np.inf):
        with pytest.raises(ValueError):
            al.cancellation_db(np.array([1.0, bad]), np.array([1.0, 1.0]))
    with pytest.raises(ValueError):
        al.cancellation_db(0.0, 0.0)


@pytest.mark.parametrize("slope", ss.CROSSOVER_TYPES)
def test_conjugating_fields_and_negating_the_delay_keeps_the_magnitude(slope):
    """Why stored L_spk survives the time-convention mix-up, and why the delay sign does not."""
    rng = np.random.default_rng(1)
    f = np.geomspace(200.0, 4000.0, 40)
    h, w = (rng.normal(size=40) + 1j * rng.normal(size=40) for _ in range(2))

    def total(h_, w_, delay):
        bank = dsp.filter_bank(ss._point(al._choice(800.0, slope, delay)), f)
        return np.abs(h_ * bank["horn"] + w_ * bank["woofer"])

    assert total(np.conj(h), np.conj(w), -0.53) == pytest.approx(total(h, w, 0.53), rel=1e-9)
    assert not np.allclose(total(np.conj(h), np.conj(w), 0.53), total(h, w, 0.53))


def test_a_later_source_gets_the_physical_sign():
    """exp(-iwt): a horn 0.5 ms behind the woofer needs a 0.5 ms WOOFER delay, stored as +0.5."""
    f = np.linspace(500.0, 1700.0, 121)
    horn = np.exp(+2j * np.pi * f * 0.5e-3)          # arrives later, in the stored convention
    tau = ss.phase_delay_tau(f, horn, np.ones_like(horn), 800.0)["tau_ms"]
    assert tau == pytest.approx(0.5, abs=1e-6)


def test_zones_keep_the_contract_window_and_the_wide_angles():
    assert max(map(abs, al.ZONES["sys18_contract"][1])) == 20
    assert {-40, 40} <= set(al.ZONES["reflection"][1])
    assert set(al.ZONES["seated"][1]) == {-10, 10}


def test_the_scorer_does_not_depend_on_the_sidecar():
    assert "alignment_study" not in inspect.getsource(ss)
    assert al.REFERENCE_FC_HZ in al.FCS_HZ and ss.REPORT_ONLY_XO_HZ not in al.FCS_HZ


class _Obs:
    def __init__(self, horizontal, vertical):
        self.horizontal = horizontal
        self.vertical = vertical


def _synthetic_ctx(*, dip: bool):
    """A minimal ctx matching the detector's direction map, without touching stored fields."""
    nf = 61
    freqs = np.geomspace(450.0, 1800.0, nf)
    angles = np.array([-20.0, -10.0, 0.0, 10.0, 20.0])
    obs = _Obs(np.array([0, 1, 2]), np.array([3, 4, 5, 6, 7]))
    inst = {"freqs": freqs, "angles": angles, "obs": obs, "i0": 1}
    db = np.empty((nf, 8), float)
    ramp = 0.6 * np.sin(np.linspace(0.0, 2.0 * np.pi, nf))
    db[:, 0] = 89.0 + ramp
    db[:, 1] = 90.0 + ramp          # on-axis: ripple 1.2 dB, inside the smoothness gate
    db[:, 2] = 89.0 + ramp
    db[:, 3] = 88.0 + ramp          # v-20
    db[:, 4] = 89.0 + ramp          # v-10
    db[:, 5] = 89.0 + ramp          # vertical zero-angle (outside the detector map)
    db[:, 6] = 89.0 + ramp          # v+10
    db[:, 7] = 88.0 + ramp          # v+20
    if dip:
        db[nf // 2, 3] = 65.0       # a >6 dB vertical null inside the crossover band
    p = 2.0e-5 * 10.0 ** (db / 20.0) * np.exp(1j * 0.01 * np.arange(nf)[:, None])
    return {"inst": inst}, p


def test_sys18_with_gate_preserves_a_real_fail_and_maps_the_detector_directions():
    ctx, p_total = _synthetic_ctx(dip=True)
    result = al.sys18_with_gate(ctx, p_total, 900.0, 20.0)
    assert result["raw"]["status"] == "FAIL: vertical/oblique null"
    assert result["raw"]["worst_direction"] == "v-20"
    assert result["support"]["overall"] == "SUPPORTED"
    assert result["verdict"]["verdict"] == "FAIL"
    assert result["verdict"]["detector_status"] == "FAIL: vertical/oblique null"
    assert result["direction_map"] == {"on_axis": 1, "v-20": 3, "v-10": 4,
                                       "v+10": 6, "v+20": 7}
    assert result["band_hz"][0] == pytest.approx(900.0 * 2.0 ** -0.5)
    assert result["band_hz"][1] == pytest.approx(900.0 * 2.0 ** 0.5)
    assert result["gate_id"] == "installed_support_gate_v2"


def test_sys18_with_gate_qualifies_a_supported_pass_and_preserves_the_detector_claim():
    """v2 (2026-12-14 acoustics finding): a supported no-dip is a coverage-qualified PASS.
    The detector's own ``proves_absence`` is recorded, never upgraded; v1 still refuses."""
    ctx, p_total = _synthetic_ctx(dip=False)
    result = al.sys18_with_gate(ctx, p_total, 900.0, 20.0)
    assert result["raw"]["status"] == "PASS"
    assert result["support"]["overall"] == "SUPPORTED"
    assert result["verdict"]["verdict"] == "PASS"
    assert result["verdict"]["detector_proves_absence"] is not True
    assert "coverage-qualified" in result["verdict"]["claim"]
    v1 = al.sg.gate_null_verdict(result["raw"], result["support"], policy="v1")
    assert v1["verdict"] == "INSUFFICIENT_SUPPORT"


def _control_copy(tmp_path) -> Path:
    dst = tmp_path / "variant"
    dst.mkdir()
    shutil.copyfile(_CONTROL_DIR / "fields.npz", dst / "fields.npz")
    shutil.copyfile(_CONTROL_DIR / "case.json", dst / "case.json")
    return dst


def test_validate_comparable_accepts_the_control_and_its_pose_variant(tmp_path):
    same = al.validate_comparable(_CONTROL_DIR, _CONTROL_DIR)
    assert same["compatible"] is True
    assert same["grid_id"] == "g51_a7aba877"
    assert same["n_frequencies"] == 51 and same["n_angles"] == 73
    assert "quadrants" in same["legacy_missing_declarations"]
    variant = _control_copy(tmp_path)
    case = json.loads((variant / "case.json").read_text(encoding="utf-8"))
    case["pose_offset_mm"] = [0.0, -103.0, 80.0]
    (variant / "case.json").write_text(json.dumps(case), encoding="utf-8")
    posed = al.validate_comparable(_CONTROL_DIR, variant)
    assert posed["compatible"] is True


def test_validate_comparable_refuses_each_incompatible_field_aspect(tmp_path):
    variant = _control_copy(tmp_path)
    original_case = (variant / "case.json").read_text(encoding="utf-8")

    def edit_case(mutate, expected: str):
        case = json.loads(original_case)
        mutate(case)
        (variant / "case.json").write_text(json.dumps(case), encoding="utf-8")
        try:
            with pytest.raises(al.IncompatibleFields) as exc:
                al.validate_comparable(_CONTROL_DIR, variant)
            assert expected in str(exc.value), str(exc.value)
        finally:
            (variant / "case.json").write_text(original_case, encoding="utf-8")

    edit_case(lambda c: c.__setitem__("frame_origin_m", [0.0, 0.6, 0.0]),
              "observation frame differs")
    edit_case(lambda c: c.__setitem__("distance_m", 5.0), "observation distance differs")
    edit_case(lambda c: c["solver_meta"].__setitem__("cuda_fused", False),
              "numerical solver_meta differs")
    edit_case(lambda c: c.__setitem__("design_hash", "aaaaaaaaaaaa"), "design_hash differs")
    edit_case(lambda c: c["mesh"].__setitem__("points", 1), "mesh vertex count differs")

    def edit_fields(mutate, expected: str):
        shutil.copyfile(_CONTROL_DIR / "fields.npz", variant / "fields.npz")
        with np.load(variant / "fields.npz") as z:
            data = {k: z[k] for k in z.files}
        mutate(data)
        np.savez_compressed(variant / "fields.npz", **data)
        with pytest.raises(al.IncompatibleFields) as exc:
            al.validate_comparable(_CONTROL_DIR, variant)
        assert expected in str(exc.value), str(exc.value)
        shutil.copyfile(_CONTROL_DIR / "fields.npz", variant / "fields.npz")

    edit_fields(lambda d: d.__setitem__("freqs_hz", d["freqs_hz"] * (1.0 + 1e-4)),
                "frequency grid differs")
    edit_fields(lambda d: d.__setitem__("angles_deg", d["angles_deg"][:-1]),
                "angular sampling differs")
    edit_fields(lambda d: d.__setitem__("channel_tags", np.array([2, 3, 5])),
                "channel tags differ")
