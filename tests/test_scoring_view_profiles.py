"""v9 coverage-profile display truth (2026-11-17, amended RFC, orchestrator lane P1-3).

Pins the additive surface that lets the GUI draw the scored corridor without ever
inventing geometry the scorer does not see:

* ``targets.scoring_view.score_window`` — v9 onsets are ``max(anchor1_hz, plane f0)`` and
  the v9 ``cov_narrow_ratio`` default is 1.0 (amendment §B/§D).
* ``build_scoring_view["profile"]`` — mode/interpolation/onsets + a shared 32-point log
  grid carrying per-plane pref/min/max arrays with ``None`` below each plane's own onset
  (v7 targets keep the key absent entirely).
* ``tools.analysis.catalog._target_identity`` — legacy briefs keep the EXACT legacy
  identity dict (byte-stable ``target_hash``); a profile enters only when present.
* ``tools.analysis.cohorts`` — spec/record profile comparison is symmetric and strict.
* ``hornlab_search.dataset.record._target_dict`` — tuple anchors serialise to JSON lists.
"""
from __future__ import annotations

import dataclasses
import math
import sys
from pathlib import Path

import pytest

# ``tools/analysis`` modules import their siblings as top-level modules (``from _common import``);
# make that directory importable the same way the other analysis tool tests do.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "analysis"))

from hornlab_search.targets.scoring_view import build_scoring_view, score_window, _profile_view
from tools.analysis.catalog import _target_block, _target_identity, _sha16
from tools.analysis.cohorts import _record_matches_ath

WEIGHTS = {"cov_profile": 1.0, "rip": 1.0, "flat": 0.5, "load": 1.0,
           "dislope": 1.0, "di_roughness": 1.0, "flat_cv": 1.0}
V9_OBJECTIVE = {"version": 9, "cov_below_f0": "mask", "cov_narrow_ratio": 1.0,
                "tolerances": {"cov_profile": 8.0, "rip": 1.0, "flat": 1.5, "load": 0.3,
                               "dislope": 9.0, "di_roughness": 2.0, "flat_cv": 1.5}}
CORRIDOR_PROFILE = {
    "mode": "corridor", "interpolation": "log_frequency",
    "h": [{"hz": 700.0, "preferred_deg": 80.0, "min_deg": 70.0, "max_deg": 90.0},
          {"hz": 8000.0, "preferred_deg": 43.5, "min_deg": 35.0, "max_deg": 52.0}],
    "v": [{"hz": 700.0, "preferred_deg": 50.0, "min_deg": 40.0, "max_deg": 60.0},
          {"hz": 8000.0, "preferred_deg": 27.0, "min_deg": 20.0, "max_deg": 34.0}],
}
TARGET_PROFILE = {
    "mode": "target", "interpolation": "log_frequency",
    "h": [{"hz": 1000.0, "preferred_deg": 80.0}],          # single anchor: target mode only
    "v": [{"hz": 1000.0, "preferred_deg": 50.0}]}
TARGET_BASE = {"coverage_h_deg": 80.0, "coverage_v_deg": 50.0,
               "band_lo_hz": 350.0, "band_hi_hz": 8000.0, "f0_hz": 700.0}


def _brief_target(profile: dict | None) -> dict:
    out = dict(TARGET_BASE)
    if profile is not None:
        out["coverage_profile"] = profile
    return out


# --------------------------------------------------------------------- score_window (v9)

def test_v9_score_window_uses_profile_onsets_and_ratio():
    window = score_window(_brief_target(CORRIDOR_PROFILE), V9_OBJECTIVE, 9)
    assert window["h_lo_hz"] == 700.0 and window["v_lo_hz"] == 700.0
    assert window["below_mode"] == "mask" and window["narrow_ratio"] == 1.0


def test_v9_onset_is_max_anchor1_f0():
    # anchor 1000 Hz sits above f0 700 -> onset is the anchor, not the f0.
    view = build_scoring_view(_brief_target(TARGET_PROFILE), V9_OBJECTIVE, WEIGHTS, 9)
    assert view["coverage"]["h_lo_hz"] == 1000.0
    assert view["profile"]["onset_h_hz"] == 1000.0


def test_v9_narrow_ratio_default_is_one_even_without_explicit_key():
    obj = {k: v for k, v in V9_OBJECTIVE.items() if k != "cov_narrow_ratio"}
    window = score_window(_brief_target(CORRIDOR_PROFILE), obj, 9)
    assert window["narrow_ratio"] == 1.0


def test_legacy_versions_stay_full_width_even_with_profile_key_present():
    # A profile is v9-only (config refuses it elsewhere); the v7 window ignores it.
    window = score_window(_brief_target(CORRIDOR_PROFILE), {"version": 7}, 7)
    assert window["h_lo_hz"] == 700.0 and window["narrow_ratio"] == 2.0   # v7 default


# ------------------------------------------------------------ build_scoring_view["profile"]

def test_profile_block_corridor_arrays_and_grid():
    view = build_scoring_view(_brief_target(CORRIDOR_PROFILE), V9_OBJECTIVE, WEIGHTS, 9)
    prof = view["profile"]
    assert prof["mode"] == "corridor" and prof["interpolation"] == "log_frequency"
    assert prof["onset_h_hz"] == 700.0 and prof["onset_v_hz"] == 700.0
    assert len(prof["freqs_hz"]) == 32
    assert prof["freqs_hz"][0] == 700.0 and prof["freqs_hz"][-1] == 8000.0
    # grid is ascending log-spaced
    l = [math.log10(f) for f in prof["freqs_hz"]]
    assert all(b > a for a, b in zip(l, l[1:]))
    # endpoints exact; interior log-linear between the two anchors (2-point profile is exact)
    h0, h1 = CORRIDOR_PROFILE["h"][0], CORRIDOR_PROFILE["h"][1]
    for i, f in enumerate(prof["freqs_hz"]):
        frac = (math.log10(f) - math.log10(h0["hz"])) / (math.log10(h1["hz"]) - math.log10(h0["hz"]))
        for arr, key in (("h_pref", "preferred_deg"), ("h_min", "min_deg"), ("h_max", "max_deg")):
            expected = h0[key] + (h1[key] - h0[key]) * frac
            assert prof[arr][i] == pytest.approx(expected, abs=1e-9)
    v0, v1 = CORRIDOR_PROFILE["v"][0], CORRIDOR_PROFILE["v"][1]
    for i, f in enumerate(prof["freqs_hz"]):
        frac = (math.log10(f) - math.log10(v0["hz"])) / (math.log10(v1["hz"]) - math.log10(v0["hz"]))
        assert prof["v_pref"][i] == pytest.approx(v0["preferred_deg"] + (v1["preferred_deg"] - v0["preferred_deg"]) * frac, abs=1e-9)


def test_target_mode_minmax_are_none_and_v7_has_no_profile_key():
    view = build_scoring_view(_brief_target(TARGET_PROFILE), V9_OBJECTIVE, WEIGHTS, 9)
    prof = view["profile"]
    assert all(v is None for v in prof["h_min"] + prof["h_max"] + prof["v_min"] + prof["v_max"])
    assert all(v is not None for v in prof["h_pref"] + prof["v_pref"])
    legacy = build_scoring_view(_brief_target(None), V9_OBJECTIVE, WEIGHTS, 7)
    assert "profile" not in legacy


def test_profile_view_none_on_malformed():
    assert _profile_view({"coverage_profile": {"mode": "corridor", "h": [{"hz": -1}]}}) is None
    assert _profile_view(None) is None


# ------------------------------------------------------------------- catalog identity

def test_identity_profile_absent_keeps_legacy_keys_and_hash():
    without = _target_identity(_brief_target(None))
    legacy_keys = {"coverage_h_deg", "coverage_v_deg", "coverage_v_up_deg", "coverage_v_down_deg",
                   "band_lo_hz", "band_hi_hz", "f0_hz", "f0_v_hz", "di_target_db",
                   "di_slope_target", "z_min", "freq_weights"}
    assert set(without.keys()) == legacy_keys
    with_p = _target_identity(_brief_target(CORRIDOR_PROFILE))
    assert set(with_p.keys()) == legacy_keys | {"coverage_profile"}
    assert _sha16(without) != _sha16(with_p)


def test_target_block_carries_profile_only_when_present():
    assert "coverage_profile" not in _target_block({"target": _brief_target(None)})
    block = _target_block({"target": _brief_target(CORRIDOR_PROFILE)})
    assert block["coverage_profile"]["mode"] == "corridor"
    assert "coverage_profile" in block["raw_keys"]


# -------------------------------------------------------------------------- cohorts gate

def _record(profile):
    return {"provenance": {
                "brief": "room_landscape_80x50_700_hf1440_v7_smooth",
                "brief_hash": "89e7b98566b5"},
            "family": "FREEFORM",
            "objective_version": 9,
            "target": {**TARGET_BASE, "band_lo_hz": 350.0,
                       **({"coverage_profile": profile} if profile is not None else {})}}


def test_cohorts_profile_symmetric_strict_match():
    brief = "room_landscape_80x50_700_hf1440_v7_smooth"
    spec = {"brief": brief, "brief_hash": "89e7b98566b5",
            "family": "FREEFORM", "objective_version": 9,
            "target": {**TARGET_BASE, "coverage_profile": CORRIDOR_PROFILE}}
    ok, why = _record_matches_ath(_record(CORRIDOR_PROFILE), spec)
    assert ok and why is None
    ok2, why2 = _record_matches_ath(_record(None), spec)
    assert not ok2 and why2 == "target_coverage_profile_mismatch"
    spec2 = {"brief": brief, "brief_hash": "89e7b98566b5",
             "family": "FREEFORM", "objective_version": 9, "target": dict(TARGET_BASE)}
    ok3, why3 = _record_matches_ath(_record(CORRIDOR_PROFILE), spec2)
    assert not ok3 and why3 == "target_coverage_profile_mismatch"


def test_cohorts_profile_value_differences_mismatch():
    other = dict(CORRIDOR_PROFILE, h=CORRIDOR_PROFILE["h"][:-1] +
                [{"hz": 8000.0, "preferred_deg": 40.0, "min_deg": 30.0, "max_deg": 50.0}])
    spec = {"brief": "room_landscape_80x50_700_hf1440_v7_smooth", "brief_hash": "89e7b98566b5",
            "family": "FREEFORM", "objective_version": 9,
            "target": {**TARGET_BASE, "coverage_profile": CORRIDOR_PROFILE}}
    ok, why = _record_matches_ath(_record(other), spec)
    assert not ok and why == "target_coverage_profile_mismatch"


# ------------------------------------------------------- dataset record serialisation

def test_target_dict_serialises_tuple_anchors_to_lists():
    @dataclasses.dataclass
    class _T:
        coverage_h_deg: float = 80.0
        coverage_v_deg: float = 50.0
        band_lo_hz: float = 350.0
        band_hi_hz: float = 8000.0
        di_target_db: float | None = None
        coverage_profile_h: tuple | None = ((700.0, 80.0, 70.0, 90.0), (8000.0, 43.5, 35.0, 52.0))
        coverage_profile_v: tuple | None = None

    from hornlab_search.dataset.record import _target_dict
    view = _target_dict(_T())
    assert view["coverage_profile_h"] == [[700.0, 80.0, 70.0, 90.0], [8000.0, 43.5, 35.0, 52.0]]
    assert view["coverage_profile_v"] is None


@pytest.mark.parametrize("version", [10, 11])
@pytest.mark.parametrize("region", ["preferred_edge", "min_edge", "max_edge",
                                   {"mode": "seat_zone_deg", "h_deg": 64.0, "v_deg": 38.0}])
def test_new_profile_view_matches_registered_scoring_helpers(version, region):
    import copy
    from hornlab_search.targets.spec import Target
    from hornlab_search.objective.scalar_v9 import _plane_anchors, _plane_onset, _profile_at
    from hornlab_search.objective.scalar_v10 import V10Params, v10_inspected_total_deg
    from hornlab_search.objective.scalar_v11 import V11Params
    from test_objective_v11 import _cd_block

    profile = copy.deepcopy(CORRIDOR_PROFILE)
    profile["h"].insert(1, {"hz": 1431.0, "preferred_deg": 77.0, "min_deg": 65.0, "max_deg": 88.0})
    profile["v"][0]["hz"] = 1000.0
    raw = _brief_target(profile)
    raw["loaded_hi_hz"] = 5600.0
    objective = {**V9_OBJECTIVE, "version": version, "ripple_region": region,
                 "cov_below_f0": "one_sided", "loaded_re_z": 0.7}
    if version == 11:
        objective["cd"] = _cd_block()
    target = Target.from_dict(raw)
    params = (V10Params if version == 10 else V11Params).from_block(objective)
    view = build_scoring_view(raw, objective, {**WEIGHTS, "di": 99.0, "diag": 99.0}, version)
    assert view["objective_version"] == version
    assert view["coverage"]["below_mode"] == "one_sided"
    assert view["di"]["level_db"] is None and not view["di"]["level_scored"]
    assert not view["diag"]["scored"]
    assert view["loading"] == {"z_min": 0.7, "band_hz": [700.0, 5600.0]}
    assert view["ripple"]["region"] == params.ripple_region
    for plane in ("h", "v"):
        anchors = _plane_anchors(target, plane)
        onset = _plane_onset(target, plane)
        assert view["profile"]["anchors_" + plane] == [list(r) for r in anchors]
        assert view["profile"]["onset_" + plane + "_hz"] == onset
        assert view["coverage"][plane + "_lo_hz"] == onset
        for i, f in enumerate(view["profile"]["freqs_hz"]):
            assert view["ripple"][plane + "_total_deg"][i] == v10_inspected_total_deg(
                target, plane, f, params.ripple_region)
            actual = [view["profile"][plane + suffix][i] for suffix in ("_pref", "_min", "_max")]
            if f < onset - 1e-9:
                assert actual == [None, None, None]
            else:
                assert actual == list(_profile_at(anchors, f))
    if version == 11:
        assert view["cd"] == params.cd.to_block()
    else:
        assert "cd" not in view


@pytest.mark.parametrize("version", [10, 11])
def test_new_version_refuses_missing_or_invalid_blocks(version):
    from test_objective_v11 import _cd_block
    objective = {**V9_OBJECTIVE, "version": version, "ripple_region": "preferred_edge"}
    if version == 11:
        objective["cd"] = _cd_block()
    raw = _brief_target(CORRIDOR_PROFILE)
    assert build_scoring_view(raw, objective, WEIGHTS, version)
    for key in ("ripple_region", "tolerances", *(("cd",) if version == 11 else ())):
        bad = {k:v for k,v in objective.items() if k != key}
        assert build_scoring_view(raw, bad, WEIGHTS, version) is None
        assert score_window(raw, bad, version) is None
    assert build_scoring_view(_brief_target(None), objective, WEIGHTS, version) is None
    assert build_scoring_view(_brief_target(TARGET_PROFILE),
                              {**objective, "ripple_region": "min_edge"}, WEIGHTS, version) is None
    target_mode = build_scoring_view(_brief_target(TARGET_PROFILE), objective, WEIGHTS, version)
    assert target_mode["profile"]["mode"] == "target"
    assert target_mode["profile"]["anchors_h"] == [[1000.0, 80.0, None, None]]
    disabled = build_scoring_view(raw, objective, {"load": 0, "di_roughness": 0}, version)
    assert disabled["loading"] == {} and disabled["di"]["roughness_tolerance"] is None
