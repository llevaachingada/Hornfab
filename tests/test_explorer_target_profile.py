"""WP2 woofer-derived target-profile compiler (CPU-only, additive research module).

No solver, GPU, mesher, Boundary Lab or real run directory is touched.  Briefs are written under
``tmp_path`` and validated through the repository's real ``config.load_brief`` path.
"""
from __future__ import annotations

import ast
import hashlib
import inspect
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from hornlab_search.explorer import target_profile as TP
from hornlab_search.explorer import launchpad as LP
from hornlab_search.config import ConfigError
from hornlab_search.objective.scalar_v9 import V9Params, _plane_cov_cost
from hornlab_search.targets.profile import profile_onset_hz, profile_value
from hornlab_search.targets.spec import Target

FREQS = [600.0, 800.0, 1000.0, 1200.0, 1500.0, 1800.0, 2400.0, 3000.0, 4000.0]
DRIVER = {"exit_radius_mm": 18.0, "exit_angle_deg": 2.0}
ENVELOPE = {"max_mouth_w_mm": 600.0, "max_mouth_h_mm": 480.0, "max_depth_mm": 480.0}
CD_BLOCK = {
    "band_hz": [1200.0, 4000.0], "window_h_deg": 30.0, "window_v_deg": 10.0,
    "lw": {"weight": 1.5, "tolerance_db": 1.5},
    "di_std": {"weight": 0.75, "tolerance_db": 1.0},
    "nacc": {"weight": 0.75, "tolerance": 0.02},
    "offaxis": {"weight": 1.0, "tolerance_db": 1.0, "reference": "band_mean",
                "band_hz": [2400.0, 4000.0], "angles_h_deg": [-40, -30, 30, 40],
                "angles_v_deg": [-25, -10, 10, 25]},
    "report": {"omega": True, "contour": False},
}


def _piston_profile(onset=1200.0, plateau_hz=1800.0, sup=(600.0, 4000.0),
                    plateaus=("h", 80.0, "v", 50.0)):
    rh = TP.analytic_piston_reference("h", 347.0, FREQS)
    rv = TP.analytic_piston_reference("v", 347.0, FREQS)
    return TP.compile_target_profile(
        references={"h": rh, "v": rv},
        plateaus_deg={"h": plateaus[1], "v": plateaus[3]},
        transitions_hz={"h": (onset, plateau_hz), "v": (onset, plateau_hz)},
        supported_hz={"h": sup, "v": sup},
        source_pin={"repo_head": "238f8b9d", "snapshot_generation": "20261202T041828Z-9eea76d0b9"},
    )


def _brief(profile, **kw):
    return TP.profile_to_brief(profile, name=kw.pop("name", "woofer_target"),
                               driver=DRIVER, envelope=ENVELOPE, **kw)


# ------------------------------------------------------------------ parser / schema

def test_profile_parser_and_versioned_provenance(tmp_path):
    profile = _piston_profile()
    assert profile["schema"] == "hornlab-woofer-target-v1"
    assert profile["width_basis"] == "legacy"
    for key in ("source_pin", "weights", "unknowns", "uncertainties", "planes", "brief_contract"):
        assert key in profile
    for plane in ("h", "v"):
        p = profile["planes"][plane]
        for key in ("reference", "case_fidelity", "transition_hz", "anchors", "support_hz",
                    "uncertainties", "unknowns", "reference_identity_sha256"):
            assert key in p, (plane, key)
        assert p["anchors"][0]["hz"] == p["support_hz"][0]
        assert p["anchors"][-1]["preferred_deg"] == p["plateau_deg"]

    brief = _brief(profile)
    path = tmp_path / "woofer_target.yaml"
    resolved = TP.write_brief(path, brief)          # the real config.load_brief path
    target = Target.from_dict(dict(resolved["target"]))
    assert target.coverage_profile_mode == "target"
    assert target.coverage_profile_interpolation == "log_frequency"
    assert target.coverage_profile_h[0][0] == profile["planes"]["h"]["anchors"][0]["hz"]
    assert target.coverage_profile_h[-1][1] == 80.0
    assert target.coverage_profile_v[-1][1] == 50.0
    assert target.f0_hz == 1200.0 and target.f0_v_hz == 1200.0
    assert resolved["objective"]["version"] == 9


# ------------------------------------------------------------------ monotone blend / censor

def test_monotone_blend_only_where_supported_and_censored_never_fabricated():
    # Piston has no -6 dB crossing at low frequency: an onset there must refuse, not invent 180.
    with pytest.raises(TP.TargetProfileError) as exc:
        _piston_profile(onset=200.0, plateau_hz=1800.0, sup=(200.0, 4000.0))
    assert "not a supported width" in str(exc.value)

    profile = _piston_profile(onset=1200.0, plateau_hz=1800.0, sup=(600.0, 4000.0))
    h = profile["planes"]["h"]
    assert h["blend"]["direction"] == "decreasing"
    assert h["blend"]["monotone"] is True
    assert h["anchors"][0]["preferred_deg"] > h["anchors"][1]["preferred_deg"]
    assert all(a["preferred_deg"] != 180.0 for a in h["anchors"])
    # Censored low-frequency samples are recorded as unknowns and never emitted as anchors.
    censored = [u for u in h["unknowns"] if u["kind"] == "censored_low"]
    assert censored and all(u["value"] is None for u in censored)
    assert all(u["hz"] < h["support_hz"][0] for u in censored)

    # Log-frequency linear interpolation of the two anchors is monotone across the window.
    vals = [profile_value(tuple((a["hz"], a["preferred_deg"], None, None)
                                for a in h["anchors"]), f)[0]
            for f in np.geomspace(h["anchors"][0]["hz"], h["anchors"][1]["hz"], 25)]
    assert all(b <= a + 1e-12 for a, b in zip(vals, vals[1:]))


def test_level_array_reference_derives_width_and_marks_no_crossing():
    angles = [0.0, 10.0, 20.0, 30.0, 40.0, 50.0]
    # 20 deg -> -6 dB exactly; 30 deg never reaches -6 dB (floor -3) -> censored.
    level = [[0.0, -2.0, -6.0, -8.0, -12.0, -20.0],
             [0.0, -1.0, -2.0, -3.0, -4.0, -5.0]]
    ref = TP.level_array_reference("h", [1000.0, 2000.0], angles, level,
                                   fidelity="CABINET_ONLY_SIMULATED", distance_m=2.0)
    assert ref["width_deg"][0] == pytest.approx(40.0)
    assert ref["width_status"] == ["valid", "censored_low"]
    with pytest.raises(TP.TargetProfileError):
        TP.level_array_reference("h", [1000.0], [0.0, 10.0], [[0.0, -1.0]],
                                 fidelity="ANALYTIC_PISTON")


# ------------------------------------------------------------------ corridor vs target

def _target_for_mode(mode: str) -> Target:
    anchors_h = [{"hz": 700.0, "preferred_deg": 80.0},
                 {"hz": 8000.0, "preferred_deg": 80.0}]
    anchors_v = [{"hz": 700.0, "preferred_deg": 50.0},
                 {"hz": 8000.0, "preferred_deg": 50.0}]
    if mode == "corridor":
        for a in anchors_h:
            a.update(min_deg=60.0, max_deg=100.0)
        for a in anchors_v:
            a.update(min_deg=40.0, max_deg=70.0)
    return Target.from_dict({
        "band_lo_hz": 350.0, "band_hi_hz": 8000.0,
        "coverage_h_deg": 80.0, "coverage_v_deg": 50.0,
        "f0_hz": 700.0, "f0_v_hz": 700.0,
        "coverage_profile": {"mode": mode, "interpolation": "log_frequency",
                             "h": anchors_h, "v": anchors_v},
    })


def test_corridor_does_not_pull_but_target_does():
    params = V9Params.from_block({"version": 9, "tolerances": dict(TP.DEFAULT_TOLERANCES)})
    f = np.asarray([1000.0])
    band = np.ones(1, dtype=bool)

    tc = _target_for_mode("corridor")
    metrics_c = SimpleNamespace(bw_h_deg=np.asarray([60.0]), bw_v_deg=np.asarray([55.0]))
    assert _plane_cov_cost(metrics_c, tc, f, band, params, "h") == 0.0
    assert _plane_cov_cost(metrics_c, tc, f, band, params, "v") == 0.0

    tt = _target_for_mode("target")
    metrics_t = SimpleNamespace(bw_h_deg=np.asarray([60.0]), bw_v_deg=np.asarray([45.0]))
    assert _plane_cov_cost(metrics_t, tt, f, band, params, "h") > 0.0
    assert _plane_cov_cost(metrics_t, tt, f, band, params, "v") > 0.0


# ------------------------------------------------------------------ 80x50 control

def test_constant_80x50_control_loader_accepted_and_neutral(tmp_path):
    profile = TP.constant_profile(plateaus_deg={"h": 80.0, "v": 50.0},
                                  band_hz=(700.0, 8000.0))
    brief = _brief(profile, name="control_80x50")
    resolved = TP.write_brief(tmp_path / "control.yaml", brief)
    target = Target.from_dict(dict(resolved["target"]))
    assert target.coverage_profile_mode == "target"
    for plane, plateau in (("h", 80.0), ("v", 50.0)):
        anchors = getattr(target, f"coverage_profile_{plane}")
        assert [a[1] for a in anchors] == [plateau, plateau]
    # Real scorer path: a response equal to the constant target costs exactly 0.
    assert TP.neutral_self_cost(profile) == {"h": 0.0, "v": 0.0}


# ------------------------------------------------------------------ refusals

def test_refuses_missing_v11_objective_term():
    profile = _piston_profile()
    with pytest.raises(TP.MissingBriefKeyError) as exc:
        _brief(profile, objective_version=11)
    assert "objective.cd" in str(exc.value)
    # A caller-supplied, validated CD block is accepted (no invented term).
    b11 = _brief(profile, objective_version=11, objective_cd=CD_BLOCK)
    assert b11["objective"]["version"] == 11
    assert b11["objective"]["cd"]["band_hz"] == [1200.0, 4000.0]


def test_refuses_independent_earlier_vertical_onset():
    rh = TP.analytic_piston_reference("h", 347.0, FREQS)
    rv = TP.analytic_piston_reference("v", 347.0, FREQS)
    profile = TP.compile_target_profile(
        references={"h": rh, "v": rv}, plateaus_deg={"h": 80.0, "v": 50.0},
        transitions_hz={"h": (1500.0, 1800.0), "v": (1200.0, 1500.0)},
        supported_hz={"h": (600.0, 4000.0), "v": (600.0, 4000.0)})
    with pytest.raises(TP.MissingBriefKeyError) as exc:
        _brief(profile)
    assert "target.f0_v_hz" in str(exc.value) and "target.f0_hz" in str(exc.value)


def test_refuses_main_lobe_width_basis_translation():
    profile = _piston_profile()
    profile["width_basis"] = "main_lobe"
    with pytest.raises(TP.MissingBriefKeyError) as exc:
        _brief(profile)
    assert "main_lobe" in str(exc.value) and "legacy" in str(exc.value)


def test_refuses_non_existent_brief_key_without_inventing_one(tmp_path):
    with pytest.raises(TP.MissingBriefKeyError) as exc:
        TP.validate_brief_keys({"name": "x", "preference_profile": {"mode": "target"}})
    assert "preference_profile" in str(exc.value)

    profile = _piston_profile()
    brief = _brief(profile)
    brief["target"]["transition_profile"] = "plateau_blend"   # not a Target field
    with pytest.raises(TP.TargetProfileError) as exc2:
        TP.write_brief(tmp_path / "never_valid.yaml", brief)
    assert "transition_profile" in str(exc2.value)


# ------------------------------------------------------------------ lineage / immutability

def test_parent_lineage_and_immutable_raw_bytes(tmp_path):
    angles = [0.0, 10.0, 20.0, 30.0, 40.0, 50.0]
    level = [[0.0, -2.0, -6.0, -8.0, -12.0, -20.0]] * 6
    level = np.asarray(level, dtype=float)
    raw_digest = hashlib.sha256(level.tobytes()).hexdigest()
    ref = TP.level_array_reference("h", [600.0, 800.0, 1000.0, 1200.0, 1500.0, 1800.0],
                                   angles, level, fidelity="MEASURED_FIXTURE")
    rv = TP.analytic_piston_reference("v", 347.0, FREQS)
    profile = TP.compile_target_profile(
        references={"h": ref, "v": rv}, plateaus_deg={"h": 70.0, "v": 50.0},
        transitions_hz={"h": (1000.0, 1800.0), "v": (1200.0, 1800.0)},
        supported_hz={"h": (600.0, 1800.0), "v": (600.0, 4000.0)},
        source_pin={"repo_head": "238f8b9d", "snapshot_generation": "g"})
    assert profile["planes"]["h"]["reference"]["raw_digest_sha256"] == raw_digest
    assert profile["source_pin"]["repo_head"] == "238f8b9d"
    frozen = json.dumps(profile, sort_keys=True, default=str)

    # Mutating the caller's array / dict after compilation must not change the profile.
    level[:] = -99.0
    ref["width_deg"][0] = 123.0
    assert json.dumps(profile, sort_keys=True, default=str) == frozen

    # Recompiling from the same declared bytes is byte-identical (immutable raw record).
    ref2 = TP.level_array_reference(
        "h", [600.0, 800.0, 1000.0, 1200.0, 1500.0, 1800.0], angles,
        np.tile(np.asarray([0.0, -2.0, -6.0, -8.0, -12.0, -20.0]), (6, 1)),
        fidelity="MEASURED_FIXTURE")
    rv2 = TP.analytic_piston_reference("v", 347.0, FREQS)
    profile2 = TP.compile_target_profile(
        references={"h": ref2, "v": rv2}, plateaus_deg={"h": 70.0, "v": 50.0},
        transitions_hz={"h": (1000.0, 1800.0), "v": (1200.0, 1800.0)},
        supported_hz={"h": (600.0, 1800.0), "v": (600.0, 4000.0)},
        source_pin={"repo_head": "238f8b9d", "snapshot_generation": "g"})
    assert json.dumps(profile2, sort_keys=True, default=str) == frozen


# ------------------------------------------------------------------ size5 / documented gap

def test_size5_admission_and_documented_draft_wiring_gap():
    profile = _piston_profile()
    b11 = _brief(profile, objective_version=11, objective_cd=CD_BLOCK)
    from hornlab_search.search import campaign_size_policy as SP
    info = SP.require_new_campaign(SimpleNamespace(brief=b11, objective_version=11))
    assert info["envelope"]["max_utilization"] == 1.30
    assert info["envelope"]["sanity_max_mm"] == 1200.0

    without_policy = {**b11, "envelope": {k: v for k, v in b11["envelope"].items()
                                          if k != "soft_penalty"}}
    with pytest.raises(ConfigError):
        SP.require_new_campaign(SimpleNamespace(brief=without_policy, objective_version=11))

    # The documented gap: build_draft has no parameter that can carry a compiled profile/brief,
    # so the compiled target cannot reach a resolved draft through existing APIs.
    params = set(inspect.signature(LP.build_draft).parameters)
    assert not (params & {"target_profile", "profile", "preference", "brief", "brief_file"})


# ------------------------------------------------------------------ import hygiene

def test_module_has_no_solver_mesher_or_boundarylab_imports():
    src = Path(TP.__file__).read_text(encoding="utf-8")
    tree = ast.parse(src)
    bad = []
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
        for name in names:
            if any(tok in name for tok in ("hornlab_search.solve", "hornlab_search.mesh",
                                           "hornlab_search.boundarylab", "hornlab_beat_bem",
                                           "hornlab_bempp_bem", "hornlab_mesher", "blab",
                                           "boundarylab")):
                bad.append(name)
    assert bad == []

# ------------------------------------------------------------------ patch_brief (score identity)

def test_patch_brief_changes_only_the_coverage_intent(tmp_path):
    parent = _brief(_piston_profile(), name="parent_v9")
    parent["grid"] = {"verify_points_per_octave": 6}
    child = TP.compile_target_profile(
        references={"h": TP.analytic_piston_reference("h", 347.0, FREQS),
                    "v": TP.analytic_piston_reference("v", 347.0, FREQS)},
        plateaus_deg={"h": 80.0, "v": 65.0},
        transitions_hz={"h": (1200.0, 1800.0), "v": (1200.0, 1800.0)},
        supported_hz={"h": (600.0, 4000.0), "v": (600.0, 4000.0)},
        source_pin={"repo_head": "238f8b9d"},
    )
    patched = TP.patch_brief(parent, child, name="child_v9")
    diff = TP.brief_diff(parent, patched)
    assert diff["changed_top_level"] == ["name"]
    assert set(diff["changed_target"]) <= {
        "coverage_profile", "f0_hz", "f0_v_hz", "coverage_h_deg", "coverage_v_deg"}
    assert patched["objective"] == parent["objective"]
    assert patched["weights"] == parent["weights"]
    assert patched["grid"] == parent["grid"]
    assert patched["driver"] == parent["driver"]
    assert patched["envelope"] == parent["envelope"]          # v9: no size5 overlay
    assert patched["target"]["coverage_profile"]["v"] == child["planes"]["v"]["anchors"]
    assert patched["target"]["coverage_v_deg"] == 65.0
    assert patched["target"]["band_lo_hz"] == parent["target"]["band_lo_hz"]
    resolved = TP.write_brief(tmp_path / "child.yaml", patched)
    assert resolved["objective"] == parent["objective"]
    assert Target.from_dict(dict(resolved["target"])).coverage_profile_mode == "target"


def test_patch_brief_v11_applies_size5_and_keeps_cd_block():
    parent = _brief(_piston_profile(), name="parent_v11", objective_version=11,
                    objective_cd=dict(CD_BLOCK))
    child = _piston_profile(plateaus=("h", 80.0, "v", 70.0))
    patched = TP.patch_brief(parent, child)
    assert patched["objective"] == parent["objective"]        # CD block untouched
    for key, value in TP.SIZE5_ENVELOPE.items():
        assert patched["envelope"][key] == value
    assert patched["envelope"]["max_mouth_w_mm"] == 600.0     # parent keys preserved


def test_patch_brief_refuses_a_parent_without_target():
    parent = _brief(_piston_profile())
    parent.pop("target")
    with pytest.raises(TP.TargetProfileError):
        TP.patch_brief(parent, _piston_profile())


def test_patch_brief_refuses_corridor_anchors():
    profile = _piston_profile()
    profile["planes"]["h"] = dict(profile["planes"]["h"])
    profile["planes"]["h"]["anchors"] = [
        {"hz": 1200.0, "preferred_deg": 80.0, "min_deg": 60.0, "max_deg": 90.0}]
    parent = _brief(_piston_profile())
    with pytest.raises(TP.TargetProfileError):
        TP.patch_brief(parent, profile)


def test_patch_brief_refuses_onset_above_the_first_anchor():
    parent = _brief(_piston_profile())       # first anchor 1200 Hz
    with pytest.raises(TP.TargetProfileError):
        TP.patch_brief(parent, _piston_profile(), f0_hz=1500.0)


def test_patch_brief_allows_a_scoring_floor_below_the_first_anchor(tmp_path):
    parent = _brief(_piston_profile())       # first anchor 1200 Hz on both planes
    patched = TP.patch_brief(parent, _piston_profile(), f0_hz=500.0)
    # each plane's floor is overridden independently; V keeps its own first anchor
    assert patched["target"]["f0_hz"] == 500.0
    assert patched["target"]["f0_v_hz"] == 1200.0
    resolved = TP.write_brief(tmp_path / "wp2_f0_floor.yaml", patched)
    target = Target.from_dict(dict(resolved["target"]))
    # the scorer's effective onset is max(first anchor, f0): the profile still owns 1200 Hz
    assert profile_onset_hz(target.coverage_profile_h, 500.0) == 1200.0


def test_brief_diff_refuses_an_objective_change():
    parent = _brief(_piston_profile())
    patched = TP.patch_brief(parent, _piston_profile(plateaus=("h", 80.0, "v", 60.0)))
    broken = json.loads(json.dumps(patched))
    broken["objective"]["cov_narrow_ratio"] = 3.0
    with pytest.raises(TP.TargetProfileError):
        TP.brief_diff(parent, broken)
