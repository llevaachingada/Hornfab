"""CPU regressions for the actual corrected native cases and frozen E6 pair."""
from pathlib import Path

import numpy as np
import pytest
import yaml

from hornlab_search.design.generators import _directional_sculpt_v3 as v3
from tools.geometry import directional_sculpt_v3 as builder
from tools.geometry import directional_sculpt_continuous_return as trial

ROOT = Path(__file__).resolve().parents[1]


def bank(version):
    path = ROOT / f"examples/typologies/directional_sculpt_v{version}_2026-11-28/bank.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_exact_native_bank_entry_rotates_and_keeps_rollback():
    historical = bank(2)
    corrected = {case["id"]: case["spec"] for case in bank(3)["cases"]}
    for cid in ("R4", "R5"):
        resolved = builder.prior.resolve_case(historical, cid)["spec"]
        assert resolved["return"].pop("native") is True
        resolved["return"] = {"native": True}
        assert corrected[f"{cid}_entry"] == resolved
    frozen = builder.prior.resolve_case(historical, "R3")["spec"]
    original, _, _, _ = builder.prior.K.build_rows(frozen, 18)
    h, _, ih, _ = v3.build_rows(corrected["R4_entry"], 18)
    v, _, iv, _ = v3.build_rows(corrected["R5_entry"], 18)
    for k, ((x, y), (xr, yr), (xn, yn)) in enumerate(zip(v, reversed(h), original)):
        np.testing.assert_allclose(x, xr, atol=1e-11, rtol=0)
        np.testing.assert_allclose(y, yr, atol=1e-11, rtol=0)
        np.testing.assert_array_equal(x, xn)
        downstream = (x >= 9) | (np.arange(len(x)) > np.argmax(x))
        np.testing.assert_array_equal(y[downstream], yn[downstream])
        assert np.any(y[~downstream] != yn[~downstream])
        z, r = iv[k]["dense_forward"]
        assert z[0] == 0 and r[0] == 18
        # Recover the quintic's tangent from the dense samples without truncating its fifth-order term.
        slope = np.polynomial.polynomial.polyfit(z[:7], r[:7] - 18, 5)[1]
        assert np.degrees(np.arctan(slope)) == pytest.approx(2, abs=1e-8)
        assert np.min(r) == pytest.approx(np.min(ih[-1 - k]["dense_forward"][1]), abs=1e-11)


@pytest.mark.parametrize("changes,error", [
    ({"slot": {"depth_h_mm": 1, "recover_mm": 40}}, "cannot be combined"),
    ({"front_plane": 160}, "cannot be combined"),
    ({"return": {"native": True, "rho_mm": 40}}, "cannot be combined"),
    ({"entry": {"length_mm": 100, "angle_deg": 2}}, "first half"),
    ({"entry": {"length_mm": 9, "angle_deg": float("nan")}}, "entry angle"),
])
def test_native_entry_refuses_inactive_or_invalid_controls(changes, error):
    spec = bank(3)["cases"][0]["spec"]
    with pytest.raises(ValueError, match=error):
        v3.build_rows(dict(spec, **changes), 18)


def test_laws_refuse_conflicting_bases_invalid_axis_and_between_anchor_negatives():
    original = bank(3)["cases"][0]["spec"]
    for key, law, error in (
        ("a0", {"value": 8, "pinch": {"axis": "typo", "amp": 20}}, "pinch axis"),
        ("R", {"value": 100, "anchors": [100] * 5}, "one base"),
        ("R", {"anchors": [1, 50, 1, 1, 1]}, "between anchors"),
    ):
        with pytest.raises(ValueError, match=error):
            v3.build_rows(dict(original, laws=dict(original["laws"], **{key: law})), 18)


def test_exact_frozen_e6_pair_preserves_true_join_and_entire_core():
    cases = {case["id"]: case for case in bank(3)["cases"]}
    long, short = (cases[cid] for cid in ("E6_replay", "E6_short"))
    assert {k: v for k, v in long["spec"].items() if k != "return"} == {
        k: v for k, v in short["spec"].items() if k != "return"}
    _, inner_long, _, _, info_long, join, _ = builder.build(long)
    _, inner_short, _, _, info_short, short_join, _ = builder.build(short)
    assert join == short_join == 140
    np.testing.assert_array_equal(inner_long[:, :join + 1], inner_short[:, :join + 1])
    for a, b in zip(info_long, info_short):
        np.testing.assert_array_equal(a["dense_forward"], b["dense_forward"])
    assert not np.array_equal(inner_long[:, join + 1:], inner_short[:, join + 1:])


def test_continuous_rollon_finds_exact_pre_stretch_angle_on_e6():
    spec = next(case["spec"] for case in bank(3)["cases"] if case["id"] == "E6_replay")
    for psi in np.linspace(0, np.pi / 2, 25):
        params = {key: float(trial.mirrored_law(law, psi)) for key, law in spec["laws"].items()}
        _, _, tj, tangent, _ = trial.forward(dict(params, r0=18), np.radians(72), spec["entry"])
        assert 0 < tj < 1
        assert np.degrees(np.arctan2(tangent[1], tangent[0])) == pytest.approx(72, abs=1e-9)


def test_return_keeps_negative_seam_curvature():
    z, r, _ = trial.rounded_return(100, 30, np.radians(70), -0.014, 32, np.radians(205), 12)
    s = np.r_[0, np.cumsum(np.hypot(np.diff(z[:7]), np.diff(r[:7])))]
    tangent, second = np.polynomial.polynomial.polyfit(s, np.column_stack([z[:7] - 100, r[:7] - 30]), 3)[1:3]
    curvature = 2 * np.linalg.det(np.stack([tangent, second])) / np.linalg.norm(tangent) ** 3
    assert np.degrees(np.arctan2(tangent[1], tangent[0])) == pytest.approx(70, abs=0.001)
    assert curvature == pytest.approx(-0.014, abs=1e-5)


def test_broad_periodic_lobe_has_continuous_derivative_at_both_mirrors():
    law = {"value": 5, "lobes": [{"amp": 4, "psi_deg": 28, "width_deg": 42},
                                 {"amp": -2, "psi_deg": 79, "width_deg": 65}]}
    for mirror in (0, np.pi / 2):
        for extent in (1e-3, 1e-4):
            values = trial.mirrored_law(law, mirror + extent * np.arange(-2, 3))
            np.testing.assert_allclose(values, values[::-1], atol=1e-12, rtol=0)
            assert abs((values[3] - values[2]) / extent) < 0.01
