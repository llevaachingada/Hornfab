"""Directional-throat overlay kernel v2, its family and the builder's ``kernel:`` option (WP4).

CPU only: the mesh checks build geometry on the CPU (no solver, no GPU). Tests that need the local (git-ignored)
photo bank skip without it.
"""
from conftest import measured_on_windows

import json
import math
from pathlib import Path

import numpy as np
import pytest
import yaml
from scipy.integrate import quad
from scipy.optimize import brentq

from hornlab_search.design.generators import _directional_sculpt_v2 as K2
from hornlab_search.design.generators import _directional_throat_v1 as K1
from hornlab_search.design.generators import _directional_throat_v2 as K
from hornlab_search.design.generators import directional_throat_v2_family as F
from hornlab_search.design.generators import grid
from hornlab_search.design.generators.registry import GeneratorError
from tools.geometry import directional_sculpt_throat_bank as tb

ROOT = Path(__file__).resolve().parents[1]
E6 = ROOT / "runs/directional_sculpt_v3_2026-11-28_r2/E6_replay"
LEGACY = ROOT / "runs/directional_sculpt_photo_throat_2026-11-28"
BANK = ROOT / "examples/typologies/directional_sculpt_throat_bank_2026-11-29"
BRIEF = yaml.safe_load((ROOT / "examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml").read_text())


@pytest.fixture(scope="module")
def e6():
    doc = yaml.safe_load((ROOT / "examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml").read_text())
    case = next(c for c in doc["cases"] if c["id"] == "E6_replay")
    rows, psi, info, n_s = K2.build_rows(case["spec"], float(case["spec"]["r0"]))
    meta = {"family": "grid", "rows_type": K2.SCHEMA, "source_auto_angle_deg": 2.0, "wall_thickness_mm": 3.0}
    inner, _ = grid._build_rows_grid(rows, psi, n_s, meta, resample=False)
    return {"spec": case["spec"], "psi": psi, "info": info, "inner": inner, "r0": float(case["spec"]["r0"]),
            "join": int(case["spec"]["n_core"]), "depth": float(info[0]["dense_forward"][0][-1])}


def _flat(terms, depth=100.0):
    """A synthetic flat parent (r = 20 mm everywhere) for hand-computable descriptor rows."""
    z = np.linspace(0.0, depth, 4001)
    info = [{"dense_forward": (z, np.full_like(z, 20.0))} for _ in range(49)]
    psi = np.linspace(0.0, 0.5 * math.pi, 49)
    *_, modify = K.axes_and_modifier(info, terms)
    parent = [row["dense_forward"] for row in info]
    forward = [(zz, np.full_like(zz, 20.0) + modify(zz, np.full_like(zz, 20.0), p)) for (zz, _), p in zip(parent, psi)]
    return forward, parent, psi, modify, info


# ------------------------------------------------------------------ v1 bytes, unchanged
def test_v1_terms_reproduce_the_frozen_kernel_bit_for_bit(e6):
    t1 = K1.merge_terms(None, {})
    t2 = K.merge_terms(None, {})
    i1, f1, *_ = K1.apply(e6["inner"], e6["info"], e6["psi"], e6["join"], t1)
    i2, f2, *_ = K.apply(e6["inner"], e6["info"], e6["psi"], e6["join"], t2)
    np.testing.assert_array_equal(i1, i2)
    for (z1, r1), (z2, r2) in zip(f1, f2):
        np.testing.assert_array_equal(z1, z2)
        np.testing.assert_array_equal(r1, r2)


def test_v1_half_depth_formula_is_untouched_at_the_default_width(e6):
    """w = 45 must take the v1 expression, not ``radians(45)``; both terms are checked on the same grid."""
    for deg in (0.0, 10.0, 22.5, 44.9, 60.0, 89.0):
        psi = math.radians(deg)
        assert (1.0 - K.blend(psi / math.radians(45.0))) == (1.0 - K.blend(psi / (np.pi / 4)))


def test_kernel_option_defaults_to_v1_and_validates():
    assert tb.kernel_of({}) is tb.kern
    assert tb.kernel_of({"kernel": "v2"}) is tb.kern2
    with pytest.raises(ValueError, match="kernel must be"):
        tb.kernel_of({"kernel": "v3"})
    v1 = tb.resolve({"variants": [{"id": "a"}]})["a"]
    v2 = tb.resolve({"kernel": "v2", "variants": [{"id": "a"}]})["a"]
    assert set(v2) - {"note"} == set(K.KINDS) and set(v1) - {"note"} == set(K1.KINDS)
    with pytest.raises(ValueError, match="unknown term"):
        tb.resolve({"kernel": "v2", "variants": [{"id": "a", "h_wiast": {}}]})
    with pytest.raises(ValueError, match="angular_width_deg"):
        tb.resolve({"kernel": "v2", "variants": [{"id": "a", "h_waist": {"angular_width_deg": 0.0}}]})


@pytest.mark.skipif(not (LEGACY / "V_channel_H_long" / "case.json").exists(), reason="local photo bank absent")
def test_v2_kernel_reproduces_the_legacy_photo_bank_and_e6_meshes(tmp_path):
    spec = yaml.safe_load((BANK / "legacy_photo.yaml").read_text())
    spec["kernel"] = "v2"
    spec["variants"].append({"id": "E6_null", "v_channel": None, "h_waist": None})
    p = tmp_path / "spec.yaml"
    p.write_text(yaml.safe_dump(spec))
    assert tb.main([str(p), "--out", str(tmp_path / "bank")]) == 0
    for cid in ("V_channel", "V_channel_H_round", "V_channel_H_long"):
        new = json.loads((tmp_path / "bank" / cid / "case.json").read_text())
        old = json.loads((LEGACY / cid / "case.json").read_text())
        assert new["kernel"] == K.SCHEMA
        assert new["mesh_sha256"] == old["mesh_sha256"]
        with np.load(tmp_path / "bank" / cid / "rows.npz") as x, np.load(LEGACY / cid / "rows.npz") as y:
            for k in y.files:
                np.testing.assert_array_equal(x[k], y[k])


# ------------------------------------------------------------------ new terms: off / compact
def test_every_new_term_is_zero_when_off(e6):
    base = K.merge_terms(None, {})
    *_, m0 = K.axes_and_modifier(e6["info"], base)
    z = np.linspace(0.0, 210.0, 4001)
    r = np.full_like(z, 20.0)
    for psi in np.linspace(0.0, 0.5 * math.pi, 13):
        ref = m0(z, r, psi)
        for kind, body in (("v_waist", {"radius_mm": 15.0}),
                           ("fourfold", {"amp_mm": 0.6, "rot_deg": 0.0, "width_deg": 20.0, "on_mm": 10.0,
                                         "peak_mm": 40.0, "end_mm": 90.0})):
            t = {**K.merge_terms(None, {kind: body}), kind: None}
            *_, m1 = K.axes_and_modifier(e6["info"], t)
            np.testing.assert_array_equal(ref, m1(z, r, psi))
    with pytest.raises(ValueError, match="extent needs"):
        K.merge_terms(None, {"extent": {"class": "mid"}})
    # area_match alone is a no-op: every term is off, so the parent IS the variant
    am = K.merge_terms(None, {**{k: None for k in K.KINDS}, "area_match": True})
    inner, forward, *_ = K.apply(e6["inner"], e6["info"], e6["psi"], e6["join"], am)
    np.testing.assert_array_equal(inner, e6["inner"])


def test_fourfold_and_extent_are_compact_in_z(e6):
    t = K.merge_terms(None, {"h_waist": None, "h_soften": None, "v_channel": None,
                             "fourfold": {"amp_mm": 0.6, "rot_deg": 0.0, "width_deg": 20.0, "on_mm": 20.0,
                                         "peak_mm": 40.0, "end_mm": 80.0},
                             "h_extension": {"amp_mm": 1.5, "on_mm": 30.0, "peak_mm": 60.0},
                             "extent": {"class": "body"}})
    *_, modify = K.axes_and_modifier(e6["info"], t)
    z = np.linspace(0.0, 210.0, 21001)
    r = np.full_like(z, 20.0)
    for psi in np.linspace(0.0, 0.5 * math.pi, 25):
        d = modify(z, r, psi)
        assert np.all(d[z <= 20.0] == 0.0)                  # fourfold window
        assert np.all(d[z >= 0.8 * e6["depth"]] == 0.0)     # extent end
    t2 = K.merge_terms(None, {"h_waist": None, "h_soften": None, "v_waist": {"radius_mm": 15.0}, "v_channel": None})
    *_, modify2 = K.axes_and_modifier(e6["info"], t2)
    d = modify2(z, r, math.radians(80.0))
    assert d[z <= 8.0].max() == 0.0 and d[z >= 68.0].max() == 0.0


def test_angular_width_narrows_or_widens_the_h_weight():
    w = 30.0
    psi = np.linspace(0.0, 0.5 * math.pi, 1001)
    weight = 1.0 - K.blend(psi / math.radians(w))
    assert np.all(weight[psi >= math.radians(w)] == 0.0)                 # compact: zero past the width
    assert np.all(np.diff(weight) <= 1e-12)                              # monotone decreasing
    assert abs(float(np.interp(math.radians(w / 2.0), psi, weight)) - 0.5) < 1e-4


# ------------------------------------------------------------------ descriptors vs hand rows
def test_half_depth_angle_and_curvature_match_the_hand_computed_rows():
    terms = K.merge_terms(None, {"v_channel": None, "h_soften": None,
                                 "h_waist": {"radius_mm": 15.0, "angular_width_deg": 30.0}})
    forward, parent, psi, modify, _ = _flat(terms)
    d = K.describe(forward, parent, psi, 20.0, terms, modify)
    h = d["h_waist"]
    assert h["weight_half_angle_deg"] == pytest.approx(15.0)
    assert h["half_depth_angle_deg"] == pytest.approx(15.0, abs=0.05)
    assert h["depth_mm"] == pytest.approx(5.0, rel=1e-9)                     # 20 -> 15 mm at H
    # flat parent: r = 20 - 5 (1 - S(psi/w)); at the 50 % angle r' = 5 S'(0.5)/w and r'' = 0 (S''(0.5) = 0)
    r, d1 = 17.5, 5.0 * 1.875 / math.radians(30.0)
    kappa = (r * r + 2.0 * d1 * d1) / (r * r + d1 * d1) ** 1.5
    assert h["circumferential_curvature_1_per_mm"] == pytest.approx(kappa, rel=2e-3)


def test_fourfold_a4_matches_an_independent_integral():
    terms = K.merge_terms(None, {"v_channel": None, "h_soften": None, "h_waist": {"radius_mm": 19.0},
                                 "fourfold": {"amp_mm": 0.6, "rot_deg": 0.0, "width_deg": 20.0,
                                              "on_mm": 10.0, "peak_mm": 40.0, "end_mm": 90.0}})
    forward, parent, psi, modify, _ = _flat(terms)
    zw = 32.0                                   # the h_waist waist z
    b = float(K.bump(np.array([zw]), 10.0, 40.0, 90.0)[0])

    def integrand(phi):
        fold = abs(math.atan2(abs(math.sin(phi)), abs(math.cos(phi))))
        return 0.6 * b * float(K._fourfold_weight(np.array([fold]), 0.0, 20.0)[0]) * math.cos(4.0 * phi)

    ref, _err = quad(integrand, 0.0, 2.0 * math.pi, limit=400)
    d = K.describe(forward, parent, psi, 20.0, terms, modify)["fourfold"]
    assert d["a4_mechanism_mm"] == pytest.approx(ref / math.pi, rel=1e-3)     # two independent quadratures
    # rot 45 with the opposite sign gives the same a4 (cos 4 psi = -1 at 45 deg)
    t45 = {**terms, "fourfold": {**terms["fourfold"], "amp_mm": -0.6, "rot_deg": 45.0}}
    d45 = K.describe(forward, parent, psi, 20.0, t45, modify)["fourfold"]
    assert d45["a4_mechanism_mm"] == pytest.approx(d["a4_mechanism_mm"], rel=5e-3)


def test_extent_sets_the_bump_end_and_the_measured_authority():
    peak, amp = 5.0, 1.5
    t_end = brentq(lambda t: 1.0 - K.blend(t) - 0.25 / amp, 0.0, 1.0)     # where the bump falls below 0.25 mm
    for cls, frac in K.EXTENT_FRACTION.items():
        terms = K.merge_terms(None, {"v_channel": None, "h_waist": None,
                                     "h_extension": {"amp_mm": amp, "on_mm": 2.0, "peak_mm": peak},
                                     "extent": {"class": cls}})
        forward, parent, psi, modify, _ = _flat(terms)
        d = K.describe(forward, parent, psi, 20.0, terms, modify)["extent"]
        assert d["target_end_mm"] == pytest.approx(frac * 100.0)
        assert d["measured_last_z_over_depth"] == pytest.approx((peak + t_end * (frac * 100.0 - peak)) / 100.0,
                                                                abs=1e-3)


def test_v_waist_descriptor_is_the_min_v_radius_over_r0():
    terms = K.merge_terms(None, {"v_channel": None, "h_waist": None,
                                 "v_waist": {"radius_mm": 15.0}, "area_match": True})
    forward, parent, psi, modify, _ = _flat(terms)
    d = K.describe(forward, parent, psi, 20.0, terms, modify)["v_waist"]
    assert d["min_r_over_r0"] == pytest.approx(15.0 / 20.0, rel=1e-6)


def test_soften_windows_can_follow_the_waist_z():
    """On a flat parent (h0 = 20 mm) the soften component is ``0.48 * W(z) * (r - h0)``; ``follow_waist`` moves
    W from the absolute [8, 43] window to the window shifted by (waist_z - 32) mm."""
    z = np.linspace(0.0, 120.0, 4001)
    info = [{"dense_forward": (z, np.full_like(z, 20.0))} for _ in range(49)]
    base = {"v_channel": None, "h_waist": {"knots_mm": [8.0, 42.0, 78.0]}}
    absolute = K.merge_terms(None, {**base, "h_soften": {"follow_waist": False}})
    follows = K.merge_terms(None, {**base, "h_soften": {"follow_waist": True}})
    ref32 = K.merge_terms(None, {"v_channel": None, "h_waist": {"knots_mm": [8.0, 32.0, 68.0]},
                                 "h_soften": {"follow_waist": False}})
    same = K.merge_terms(None, {"v_channel": None, "h_waist": {"knots_mm": [8.0, 32.0, 68.0]},
                                "h_soften": {"follow_waist": True}})
    r = np.full_like(z, 25.0)
    *_, m_abs = K.axes_and_modifier(info, absolute)
    *_, m_rel = K.axes_and_modifier(info, follows)
    *_, m_ref32 = K.axes_and_modifier(info, ref32)
    *_, m_same = K.axes_and_modifier(info, same)
    d_abs, d_rel = m_abs(z, r, 0.0), m_rel(z, r, 0.0)

    def window(on, off):
        return K.blend((z - on) / 21.0) * (1.0 - K.blend((z - off) / 25.0))

    expected = -0.48 * (r - 20.0) * (window(18.0, 53.0) - window(8.0, 43.0))
    assert np.max(np.abs((d_rel - d_abs) - expected)) < 1e-9
    assert np.max(np.abs(window(18.0, 53.0) - window(8.0, 43.0))) > 0.1      # the windows really differ
    # a 32 mm waist IS the reference: follow_waist then changes nothing
    np.testing.assert_array_equal(m_same(z, r, 0.0), m_ref32(z, r, 0.0))


# ------------------------------------------------------------------ area match
def test_area_match_preserves_each_section_area(e6):
    terms = K.merge_terms(None, {"v_channel": None, "h_waist": {"radius_mm": 10.5}, "area_match": True})
    inner, forward, *_rest = K.apply(e6["inner"], e6["info"], e6["psi"], e6["join"], terms)
    modify = _rest[-1]
    d = K.describe(forward, [row["dense_forward"] for row in e6["info"]], e6["psi"], e6["r0"], terms, modify)
    assert d["area_match"]["max_rel_area_error"] <= 1e-6
    z = np.linspace(0.0, min(float(row["dense_forward"][0][-1]) for row in e6["info"]), K._AREA_N)
    A = K._section_area(z, e6["psi"], K._radii_at(forward, z))
    Ap = K._section_area(z, e6["psi"], K._radii_at([row["dense_forward"] for row in e6["info"]], z))
    assert np.max(np.abs(A / Ap - 1.0)) <= 1e-6
    # the sculpt still moves the H row (shape changed, area kept)
    assert not np.array_equal(np.hypot(inner[0, :, 0], inner[0, :, 1]),
                              np.hypot(e6["inner"][0, :, 0], e6["inner"][0, :, 1]))


def test_area_match_refuses_when_no_azimuth_is_free(e6):
    """A width-90 deg twofold H + V waist sculpts every azimuth, so there is no free area to compensate with."""
    terms = K.merge_terms(None, {"h_waist": {"radius_mm": 10.5, "angular_width_deg": 90.0},
                                 "v_waist": {"radius_mm": 15.0, "angular_width_deg": 90.0}, "area_match": True})
    with pytest.raises(ValueError, match="area_match"):
        K.apply(e6["inner"], e6["info"], e6["psi"], e6["join"], terms)


# ------------------------------------------------------------------ D-1 study-only
def test_v_waist_and_v_inward_fourfold_need_a_study_arm():
    vw = K.merge_terms(None, {"v_waist": {"radius_mm": 15.0}})
    with pytest.raises(ValueError, match="study-only"):
        K.check_study_only("H_only", vw)
    with pytest.raises(ValueError, match="study-only"):
        K.check_study_only("STUDY_v", vw)                               # note must be labelled too
    K.check_study_only("STUDY_v", vw, f"{K.STUDY_NOTE}: twofold V constriction")
    ff = K.merge_terms(None, {"fourfold": {"amp_mm": -0.6, "rot_deg": 0.0, "width_deg": 20.0, "on_mm": 10.0,
                                           "peak_mm": 40.0, "end_mm": 90.0}})
    with pytest.raises(ValueError, match="study-only"):
        K.check_study_only("diag_in", ff)                               # rot 0 reaches the V axis
    K.check_study_only("STUDY_diag_in", ff, f"{K.STUDY_NOTE}: inward fourfold")
    ff45 = {**ff, "fourfold": {**ff["fourfold"], "rot_deg": 45.0}}
    K.check_study_only("diag_in", ff45)                                 # 45 deg lobes are not V-inward


@measured_on_windows
def test_builder_refuses_v_waist_without_a_study_variant_id(tmp_path):
    spec = {"kernel": "v2", "schema": tb.SCHEMA,
            "parent": {"bank": "examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml", "case": "E6_replay",
                       "reference": "runs/directional_sculpt_v3_2026-11-28_r2/E6_replay"},
            "variants": [{"id": "v_only", "v_channel": None, "h_waist": None, "v_waist": {"radius_mm": 15.0}}]}
    p = tmp_path / "spec.yaml"
    p.write_text(yaml.safe_dump(spec))
    assert tb.main([str(p), "--out", str(tmp_path / "bank"), "--no-mesh"]) == 1      # refused -> nonzero
    row = json.loads((tmp_path / "bank" / "v_only" / "case.json").read_text())
    assert row["status"] == "refused" and "study-only" in row["error"]


# ------------------------------------------------------------------ family
def _family_spec(terms, variant_id="v2_arm", note=""):
    e6 = json.loads((E6 / "case.json").read_text()) if (E6 / "case.json").exists() else None
    return {"span": "quarter", "wall_thickness_mm": 3.0,
            "rows": {"type": F.KIND, "parent_spec": (e6 or {}).get("resolved_spec"), "terms": terms,
                     "parent_id": "E6_replay", "variant_id": variant_id, "note": note}}


@pytest.mark.skipif(not (E6 / "case.json").exists(), reason="local E6 bank absent")
def test_family_knobs_digest_and_dispatch():
    null = {k: None for k in K.KINDS}
    terms = K.merge_terms(None, {"h_waist": {"radius_mm": 10.5}, "fourfold": {
        "amp_mm": 0.6, "rot_deg": 0.0, "width_deg": 20.0, "on_mm": 10.0, "peak_mm": 40.0, "end_mm": 90.0}})
    spec = _family_spec(terms)
    t = F.terms_for(spec, {"g_dt2_h_radius_mm": 11.0, "g_dt2_h_width_deg": 60.0, "g_dt2_four_amp_mm": 0.4,
                           "g_dt2_soften_amp": 0.3})
    assert t["h_waist"]["radius_mm"] == 11.0 and t["h_waist"]["angular_width_deg"] == 60.0
    assert t["fourfold"]["amp_mm"] == 0.4 and t["h_soften"]["amp"] == 0.3
    assert t["v_waist"] is None
    with pytest.raises(GeneratorError, match="dormant"):
        F.terms_for(spec, {"g_dt2_v_radius_mm": 15.0})
    with pytest.raises(GeneratorError, match="unknown"):
        F.terms_for(spec, {"g_dt2_nope": 1.0})
    assert len(F.implementation_digest()) == 64
    block = grid.design_params({"name": "grid", **spec}, {"g_dt2_h_radius_mm": 10.8}, BRIEF)["grid"]
    assert block["rows"]["implementation_sha256"] == F.implementation_digest()
    assert block["rows"]["type"] == F.KIND and block["rows"]["variant_id"] == "v2_arm"
    inner, meta = grid.rows_grid_points(block, block["knobs"], BRIEF)
    assert meta["schema"] == F.SCHEMA
    assert meta["vocabulary"]["core_depth_mm"] > 0 and meta["vocabulary"]["fourfold"]["a4_mm"] < 0
    assert 10.2 < meta["neck"]["r_h_min_mm"] < 11.6          # ~10.8 waist plus the fourfold ridge at H
    assert meta["study_only"] is False
    assert null["fourfold"] is None


@pytest.mark.skipif(not (E6 / "case.json").exists(), reason="local E6 bank absent")
def test_family_refuses_a_study_arm_without_the_study_label():
    terms = K.merge_terms(None, {"v_channel": None, "h_waist": None, "v_waist": {"radius_mm": 15.0}})
    with pytest.raises(GeneratorError, match="study-only"):
        F.terms_for(_family_spec(terms, variant_id="v_only", note=""), {})
    t = F.terms_for(_family_spec(terms, variant_id="STUDY_v", note=f"{K.STUDY_NOTE}: V constriction"), {})
    assert t["v_waist"]["radius_mm"] == 15.0


@measured_on_windows
@pytest.mark.skipif(not (E6 / "case.json").exists(), reason="local E6 bank absent")
def test_family_v1_terms_reproduce_the_e6_parent_rows():
    null = {k: None for k in K.KINDS}
    inner, outer, meta = F.build({**_family_spec(null), "knobs": {}}, BRIEF)
    with np.load(E6 / "rows.npz") as s:
        np.testing.assert_array_equal(inner, s["inner"])
        np.testing.assert_array_equal(outer, s["outer"])
    assert meta["vocabulary"]["core_depth_mm"] == pytest.approx(204.0)


@pytest.mark.skipif(not (E6 / "case.json").exists(), reason="local E6 bank absent")
def test_family_waist_beyond_the_diagonal_is_allowed_only_when_a_term_moves_it():
    terms = K.merge_terms(None, {"v_channel": None, "h_waist": {"angular_width_deg": 60.0}})
    assert K.diagonal_row_is_frozen(terms) is False
    assert 1.0 - K.blend(math.radians(45.0) / math.radians(60.0)) > 0.0      # the weight reaches the diagonal
    _inner, _outer, meta = F.build({**_family_spec(terms), "knobs": {}}, BRIEF)
    # the realised section is broader than the 30 deg nominal half angle (the soften widens it further)
    assert meta["vocabulary"]["h_waist"]["half_depth_angle_deg"] > 30.0
    assert K.diagonal_row_is_frozen(K.merge_terms(None, {"v_channel": None})) is True


def test_pilot_wave_yaml_is_resolvable_and_within_the_variant_budget():
    spec = yaml.safe_load((BANK / "wave_vocab_pilot.yaml").read_text())
    assert spec["kernel"] == "v2"
    variants = tb.resolve(spec)
    assert len(variants) <= 10
    assert any(vid.startswith("STUDY_") for vid in variants)
    for vid, t in variants.items():
        if t.get("v_waist") is not None:
            assert vid.startswith("STUDY_") and t["note"].startswith(K.STUDY_NOTE)
