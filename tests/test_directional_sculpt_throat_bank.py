"""Throat-combination bank (tools/geometry/directional_sculpt_throat_bank.py) and its generic GPU router.

CPU only. The legacy reproduction test needs the local (git-ignored) photo bank and skips without it.
"""
import json
from pathlib import Path

import numpy as np
import pytest
import yaml

from tools.geometry import directional_sculpt_throat_bank as tb

ROOT = Path(__file__).resolve().parents[1]
LEGACY = ROOT / "runs/directional_sculpt_photo_throat_2026-11-28"
E6_SHA = "483d32688c2f9f55d4e28b9ef9074a593be4b1fda23aff0b61c0029faad0be4a"


@pytest.fixture(scope="module")
def info():
    doc = yaml.safe_load((ROOT / "examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml").read_text())
    e6 = next(c for c in doc["cases"] if c["id"] == "E6_replay")
    return tb.preview.build(e6)[4]


def _terms(**over):
    return tb.resolve({"variants": [dict(id="x", **over)]})["x"]


def test_resolve_defaults_null_merge_and_errors():
    t = _terms(h_waist={"radius_mm": 11.0})
    assert t["h_waist"]["radius_mm"] == 11.0 and t["h_waist"]["knots_mm"] == [8.0, 32.0, 68.0]
    assert _terms(v_channel=None)["v_channel"] is None
    with pytest.raises(ValueError, match="unknown term"):
        tb.resolve({"variants": [{"id": "a", "h_wiast": {}}]})
    with pytest.raises(ValueError, match="duplicate"):
        tb.resolve({"variants": [{"id": "a"}, {"id": "a"}]})


def test_sweep_is_cartesian_and_ids_are_stable():
    spec = {"sweeps": [{"prefix": "W", "grid": {"h_waist.radius_mm": [10.5, 11.0], "v_channel.lift_mm": [0.0, 0.8]}}]}
    v = tb.resolve(spec)
    assert len(v) == 4
    assert {t["h_waist"]["radius_mm"] for t in v.values()} == {10.5, 11.0}
    assert tb.resolve(spec).keys() == v.keys()
    assert len({tb.variant_sha(t) for t in v.values()}) == 4


def test_bump_is_c2_compact():
    z = np.linspace(0, 100, 100001)
    b = tb.bump(z, 20.0, 40.0, 80.0)
    assert b[z <= 20].max() == 0 and b[z >= 80].max() == 0 and abs(b[np.argmin(abs(z - 40))] - 1) < 1e-9
    d1 = np.gradient(b, z)
    assert abs(d1[np.argmin(abs(z - 20))]) < 1e-6 and abs(d1[np.argmin(abs(z - 80))]) < 1e-6


def test_clean_extension_leaves_upstream_identical_on_every_azimuth(info):
    short = _terms()
    ext = _terms(h_extension={"amp_mm": 2.0, "on_mm": 70.0, "peak_mm": 100.0, "end_mm": 160.0})
    *_, m0 = tb.axes_and_modifier(info, short)
    *_, m1 = tb.axes_and_modifier(info, ext)
    z = np.linspace(0.0, 200.0, 2001)
    for psi in np.linspace(0, np.pi / 2, 13):
        r = np.full_like(z, 20.0)
        a, b = m0(z, r, psi), m1(z, r, psi)
        np.testing.assert_array_equal(a[z <= 70.0], b[z <= 70.0])
        if psi < np.pi / 4:
            assert (b[(z > 75) & (z < 155)] < a[(z > 75) & (z < 155)]).all()
        else:
            np.testing.assert_array_equal(a, b)


def test_diagonal_only_touches_its_angular_window(info):
    base = _terms()
    diag = _terms(diagonal={"amp_mm": 1.5, "width_deg": 15.0, "on_mm": 10.0, "peak_mm": 40.0, "end_mm": 90.0})
    *_, m0 = tb.axes_and_modifier(info, base)
    *_, m1 = tb.axes_and_modifier(info, diag)
    z = np.linspace(0.0, 120.0, 601)
    r = np.full_like(z, 20.0)
    for deg in (0.0, 22.5, 29.9, 60.1, 67.5, 90.0):
        np.testing.assert_array_equal(m0(z, r, np.radians(deg)), m1(z, r, np.radians(deg)))
    d45 = m1(z, r, np.pi / 4) - m0(z, r, np.pi / 4)
    assert d45.max() == pytest.approx(1.5, abs=1e-3) and d45[z <= 10].max() == 0 and d45[z >= 90].max() == 0


def test_v_channel_guard_refuses_inward(info):
    with pytest.raises(ValueError, match="inward"):
        tb.axes_and_modifier(info, _terms(v_channel={"lift_mm": -2.0}))


@pytest.mark.skipif(not (LEGACY / "V_channel_H_long" / "case.json").exists(), reason="local photo bank absent")
def test_reproduces_legacy_photo_bank_and_e6_bit_for_bit(tmp_path):
    spec = yaml.safe_load((ROOT / "examples/typologies/directional_sculpt_throat_bank_2026-11-29/legacy_photo.yaml")
                          .read_text())
    spec["variants"].append({"id": "E6_null", "v_channel": None, "h_waist": None})
    p = tmp_path / "spec.yaml"
    p.write_text(yaml.safe_dump(spec))
    assert tb.main([str(p), "--out", str(tmp_path / "bank")]) == 0
    for cid in ("V_channel", "V_channel_H_round", "V_channel_H_long"):
        new = json.loads((tmp_path / "bank" / cid / "case.json").read_text())
        old = json.loads((LEGACY / cid / "case.json").read_text())
        assert new["mesh_sha256"] == old["mesh_sha256"]
        with np.load(tmp_path / "bank" / cid / "rows.npz") as x, np.load(LEGACY / cid / "rows.npz") as y:
            for k in y.files:
                np.testing.assert_array_equal(x[k], y[k])
    assert json.loads((tmp_path / "bank" / "E6_null" / "case.json").read_text())["mesh_sha256"] == E6_SHA


def test_router_refuses_short_hash_and_control():
    from tools.geometry import solve_directional_bank as router
    with pytest.raises(SystemExit, match="FULL 64-hex"):
        router.main(["screen", "--bank", "runs/x", "--case", "A", "--expect-sha", "cf997ef9618bc173"])
    with pytest.raises(SystemExit, match="never re-solve"):
        router.main(["screen", "--bank", "runs/x", "--case", "E6_replay", "--expect-sha", "0" * 64])


def test_gate_thresholds_are_the_predeclared_ones():
    """Locks the 2026-11-29 predeclared gates: changing one needs a new dated version (runbook section 0)."""
    from tools.analysis import directional_wave_gate as g
    assert g.TH == {"S1_dJ": -0.10, "G1_node_hz": 10000.0, "G2_gain_deg": 2.0, "G3_beam_deg": 3.0, "G4_di_db": 0.5,
                    "G5_axis_db": 1.5, "gain_band_hz": (5300.0, 7500.0), "beam_band_hz": (8000.0, 10000.0),
                    "axis_band_hz": (4000.0, 10000.0)}


def test_wave_next_coordinates_keep_span_and_drop_zero_terms():
    from tools.geometry import directional_wave_next as wn
    t = _terms()
    moved = wn.put(t, "h_waist", "waist_z_mm", 36.0)
    assert moved["h_waist"]["knots_mm"] == [8.0, 36.0, 72.0] and t["h_waist"]["knots_mm"] == [8.0, 32.0, 68.0]
    d = wn.put(t, "diagonal", "amp_mm", 0.5)
    assert d["diagonal"]["amp_mm"] == 0.5 and d["diagonal"]["width_deg"] == 20.0
    assert wn.put(d, "diagonal", "amp_mm", 0.0)["diagonal"] is None
    assert wn.get(t, "diagonal", "amp_mm") == 0.0 and wn.get(_terms(h_waist=None), "h_waist", "radius_mm") is None
    assert tb.variant_sha(wn.put(d, "diagonal", "amp_mm", 0.0)) == tb.variant_sha(t)


def test_queue_refuses_to_overwrite_a_live_night(tmp_path, monkeypatch):
    from tools.geometry import directional_wave_queue as q
    monkeypatch.setattr(q, "ROOT", tmp_path)
    (tmp_path / "runs" / "nights").mkdir(parents=True)
    (tmp_path / "runs" / "nights" / "n1.yaml").write_text("night: n1\n")
    with pytest.raises(SystemExit, match="live files"):
        q.main(["screen", "--bank", str(tmp_path / "runs" / "b"), "--night", "n1"])


def test_wave_next_never_ranks_study_only_arms(tmp_path):
    from tools.geometry import directional_wave_next as wn
    bank = tmp_path / "bank"
    (bank).mkdir()
    t = {k: None for k in tb.KINDS}
    (bank / "manifest.json").write_text(json.dumps({"STUDY_v": {"status": "meshed", "terms": t},
                                                    "ok_v": {"status": "meshed", "terms": t}}))
    (tmp_path / "bank_screen").mkdir()
    (tmp_path / "bank_screen" / "gate.json").write_text(json.dumps({"cases": {"STUDY_v": {"dJ": -9.0},
                                                                             "ok_v": {"dJ": -0.1}}}))
    assert [r[1] for r in wn.rank([bank])] == ["ok_v"]
