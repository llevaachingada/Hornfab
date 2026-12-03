"""Offline tests for the canonical replay adapter (R0).

Synthetic Response/MetricSet fixtures only: no mesh, no BEM, no GPU, no backend. The real ATH v4
brief is resolved through ``config.load_brief`` so the test exercises the production brief path.

Contracts pinned here:
* original v4 replay reproduces the stored J from the preserved raw response + metric arrays;
* a weights/tolerances change creates a new score identity with the same physical and metric ids;
* a supported target/band/coverage change regenerates target-dependent metrics from the response
  (new metric id, same physical id) and never reweights stored terms;
* a target change without response arrays refuses (``additional_data_or_solve_required``);
* missing balloon (weighted diag), impedance (weighted load), MEH/v5 inputs refuse or are labelled
  partial; incomplete rows never rank beside complete rows;
* identity hashes are deterministic.
"""
from __future__ import annotations

import dataclasses
import json
import math
from pathlib import Path

import numpy as np
import pytest

from conftest import REPO, make_fake_response
from hornlab_search.metrics.compute import compute_metrics
from hornlab_search.objective import replay
from hornlab_search.objective.scalar_v4 import V4Params, objective_v4
from hornlab_search.solve.cache import save_response
from hornlab_search.targets.spec import Target

BRIEF_PATH = (REPO / "examples" / "briefs" / "campaign_2026-10-26_v4"
              / "native_ath_core_2in_v4.yaml")
TYPOLOGY = (REPO / "examples" / "typologies" / "campaign_2026-10-26_v4"
            / "native__ath_core_v4.yaml")


@pytest.fixture(scope="module")
def brief():
    return replay.load_brief_context(BRIEF_PATH)


def _record(brief, *, response=None, target=None, weights=None, block=None):
    """Build (meta, arrays) for a synthetic evaluation scored with the canonical v4 objective."""
    resp = response or make_fake_response()
    t = target or brief.target
    w = weights or brief.weights
    b = block or brief.objective_block
    m = compute_metrics(resp, t)
    params = V4Params.from_block(b)
    j, terms = objective_v4(m, resp, True, t, w, params)
    arrays = {
        "freqs_hz": np.asarray(resp.freqs_hz),
        "h_angles_deg": np.asarray(resp.h_angles_deg),
        "v_angles_deg": np.asarray(resp.v_angles_deg),
        "spl_h_db": np.asarray(resp.spl_h_db),
        "spl_v_db": np.asarray(resp.spl_v_db),
        "balloon_dirs": np.asarray(resp.balloon_dirs),
        "spl_balloon_db": np.asarray(resp.spl_balloon_db),
        "z_throat": np.asarray(resp.z_throat),
        "bw_h_deg": np.asarray(m.bw_h_deg),
        "bw_v_deg": np.asarray(m.bw_v_deg),
        "di_db": np.asarray(m.di_db),
        "ripple_h_db": np.asarray(m.ripple_h_db),
        "ripple_v_db": np.asarray(m.ripple_v_db),
        "on_axis_db": np.asarray(m.on_axis_db),
    }
    meta = {
        "ok": True,
        "design_hash": "design-1",
        "mesh_hash": "mesh-1",
        "solve_hash": "solve-1",
        "family": "OSSE",
        "params": {"L_mm": 260.0, "a_deg": 24.2},
        "mesh": {"n_triangles": 5000, "n_dof": 2598},
        "solve": {"backend": "fake", "n_dof": 2598, "freqs_hz": list(resp.freqs_hz),
                  "observation": {"distance_m": 2.0}},
        "excitation": {"kind": "uniform_normal_velocity"},
        "lib_shas": {"hornlab_mesher": "m" * 40},
        "metrics_scalars": dict(m.scalars),
        "objective": j,
        "terms": terms,
        "objective_version": 4,
        "target": dataclasses.asdict(t),
    }
    return meta, arrays, float(j), m, resp


# ------------------------------------------------------------------ brief resolution

def test_real_brief_resolves_through_the_production_loader(brief):
    assert brief.name == "native_ath_core_2in_v4"
    assert brief.objective_version == 4
    assert isinstance(brief.objective_params, V4Params)
    assert brief.objective_params.cov_narrow_ratio == 2.0
    assert brief.weights["diag"] == pytest.approx(0.5)
    t = brief.target
    assert (t.coverage_h_deg, t.coverage_v_deg) == (50.0, 50.0)
    assert (t.band_lo_hz, t.band_hi_hz) == (300.0, 8000.0)
    assert t.f0_effective_hz() == 1280.0


def test_brief_from_config_uses_config_resolution(brief):
    resolved = replay.brief_from_config(TYPOLOGY)
    # The full config resolver additionally surfaces the brief driver's exit radius on the
    # target; every scoring-relevant core field still matches the brief.
    assert (resolved.target.coverage_h_deg, resolved.target.coverage_v_deg) == (50.0, 50.0)
    assert (resolved.target.band_lo_hz, resolved.target.band_hi_hz) == (300.0, 8000.0)
    assert resolved.target.f0_effective_hz() == 1280.0
    assert resolved.target.driver_exit_radius_mm == 25.4
    assert resolved.objective_version == 4
    assert resolved.weights == brief.weights
    assert resolved.objective_params.cov_narrow_ratio == 2.0


# ------------------------------------------------------------------ original parity

def test_original_v4_replay_reproduces_stored_j(brief):
    meta, arrays, stored_j, _m, _r = _record(brief)
    res = replay.replay_record(meta, arrays, brief=brief)
    assert res.status == replay.STATUS_EXACT_COMPLETE
    assert res.reasons == ()
    assert res.metric_source == "stored"
    assert res.j == pytest.approx(stored_j, rel=0, abs=1e-9)
    assert res.parity_delta == pytest.approx(0.0, rel=0, abs=1e-9)
    assert res.diagnostics["ripple_used_response"] is True
    assert res.diagnostics["flat_used_response"] is True
    assert res.diagnostics["diag_available"] is True
    assert res.diagnostics["stored_metrics_used"] is True


def test_replay_accepts_a_brief_path(brief):
    meta, arrays, stored_j, _m, _r = _record(brief)
    res = replay.replay_record(meta, arrays, brief=str(BRIEF_PATH))
    assert res.j == pytest.approx(stored_j, abs=1e-9)
    assert res.status == replay.STATUS_EXACT_COMPLETE


def test_brief_target_is_the_scoring_target_not_the_stored_target(brief):
    """Parent gate test (M0 freeze section 2): a record whose stored target lacks the brief's
    optional freq_weights (2500-5500 Hz x2) is scored under the RESOLVED BRIEF when replaying
    with that brief; the stored target stays the original-parity comparator, and the score
    identity carries the brief's identity/hashes. Historical parity only applies when the
    requested and stored target keys are identical."""
    from conftest import make_fake_response

    # A frequency-independent pattern is indifferent to frequency weights by construction; give
    # the cuts a frequency-varying beam so the x2 band actually changes the cov term.
    resp2 = make_fake_response()
    freqs = np.asarray(resp2.freqs_hz, dtype=float)
    span = (freqs / freqs.max())
    lift_h = 3.0 * span[:, None] * (1.0 - np.cos(np.radians(np.abs(
        np.asarray(resp2.h_angles_deg, dtype=float)))))[None, :]
    lift_v = 2.5 * span[:, None] * (1.0 - np.cos(np.radians(np.abs(
        np.asarray(resp2.v_angles_deg, dtype=float)))))[None, :]
    resp2.spl_h_db = resp2.spl_h_db - lift_h
    resp2.spl_v_db = resp2.spl_v_db - lift_v

    stored_t = dataclasses.replace(brief.target, freq_weights=None)
    meta, arrays, stored_j, _m, _resp = _record(brief, target=stored_t, response=resp2)

    orig = replay.replay_record(meta, arrays, brief=brief, target=stored_t)
    assert orig.status == replay.STATUS_EXACT_COMPLETE
    assert orig.parity_delta == pytest.approx(0.0, abs=1e-9)
    assert orig.target["freq_weights"] is None

    base = replay.replay_record(meta, arrays, brief=brief)
    assert base.status == replay.STATUS_EXACT_COMPLETE
    assert base.target["freq_weights"] == {"band_hz": [[2500.0, 5500.0, 2.0]]}
    assert base.j != pytest.approx(orig.j)
    assert base.parity_delta is None          # targets differ -> never historical parity
    assert base.physical_id == orig.physical_id
    assert base.metric_id != orig.metric_id   # target-dependent metric identity
    assert base.score_id != orig.score_id
    assert "native_ath_core_2in_v4" == brief.name
    # The diagnostic surface separates the two worlds honestly.
    assert base.diagnostics["target_changed"] is True
    assert orig.diagnostics["target_changed"] is False


# ------------------------------------------------------------------ weight / tolerance-only

def test_weight_only_change_is_a_new_score_identity_only(brief):
    meta, arrays, stored_j, _m, _r = _record(brief)
    base = replay.replay_record(meta, arrays, brief=brief)
    w2 = dict(brief.weights)
    w2["di"] = 0.6
    changed = replay.replay_record(meta, arrays, brief=brief, weights=w2)
    assert changed.status == replay.STATUS_EXACT_COMPLETE
    assert changed.physical_id == base.physical_id
    assert changed.metric_id == base.metric_id
    assert changed.score_id != base.score_id
    assert changed.j == pytest.approx(changed.terms["total"])
    assert changed.j != pytest.approx(stored_j, abs=1e-9)
    assert changed.parity_delta is None


def test_tolerance_only_change_is_a_new_score_identity(brief):
    meta, arrays, _stored_j, _m, _r = _record(brief)
    base = replay.replay_record(meta, arrays, brief=brief)
    block = dict(brief.objective_block)
    block["tolerances"] = dict(block["tolerances"], cov=3.0)
    changed = replay.replay_record(meta, arrays, brief=brief, objective_params=block)
    assert changed.status == replay.STATUS_EXACT_COMPLETE
    assert changed.physical_id == base.physical_id
    assert changed.metric_id == base.metric_id
    assert changed.score_id != base.score_id
    assert changed.j != pytest.approx(base.j)


# ------------------------------------------------------------------ target change

def test_supported_target_change_regenerates_metrics(brief):
    meta, arrays, _stored_j, _m, _r = _record(brief)
    base = replay.replay_record(meta, arrays, brief=brief)
    t2 = dataclasses.replace(brief.target, coverage_h_deg=60.0, coverage_v_deg=45.0,
                             band_hi_hz=6000.0)
    changed = replay.replay_record(meta, arrays, brief=brief, target=t2)
    assert changed.status == replay.STATUS_EXACT_COMPLETE
    assert changed.physical_id == base.physical_id
    assert changed.metric_id != base.metric_id
    assert changed.score_id != base.score_id
    assert changed.metric_source == "regenerated"
    assert changed.diagnostics["target_changed"] is True
    assert changed.diagnostics["stored_metrics_used"] is False
    assert math.isfinite(changed.j)


def test_target_change_without_response_arrays_refuses(brief):
    meta, arrays, _stored_j, _m, _r = _record(brief)
    metrics_only = {k: v for k, v in arrays.items()
                    if k in ("freqs_hz", "bw_h_deg", "bw_v_deg", "di_db", "ripple_h_db",
                             "ripple_v_db", "on_axis_db", "z_throat")}
    t2 = dataclasses.replace(brief.target, coverage_h_deg=60.0)
    res = replay.replay_record(meta, metrics_only, brief=brief, target=t2)
    assert res.status == replay.STATUS_ADDITIONAL_DATA_OR_SOLVE_REQUIRED
    assert replay.R_TARGET_REGEN_UNSUPPORTED in res.reasons
    assert res.j is None


def test_target_change_outside_the_stored_band_refuses(brief):
    meta, arrays, _stored_j, _m, _r = _record(brief)
    t2 = Target.from_dict({
        "coverage_h_deg": 50.0, "coverage_v_deg": 50.0,
        "band_lo_hz": 300.0, "band_hi_hz": 400.0, "f0_hz": 350.0,
    })
    res = replay.replay_record(meta, arrays, brief=brief, target=t2)
    assert res.status == replay.STATUS_ADDITIONAL_DATA_OR_SOLVE_REQUIRED
    assert replay.R_BAND_NOT_COVERED in res.reasons
    assert res.j is None


# ------------------------------------------------------------------ missing-input refusals

def test_metrics_only_replay_is_partial_not_exact(brief):
    meta, arrays, _stored_j, _m, _r = _record(brief)
    metrics_only = {k: v for k, v in arrays.items()
                    if k in ("freqs_hz", "bw_h_deg", "bw_v_deg", "di_db", "ripple_h_db",
                             "ripple_v_db", "on_axis_db", "z_throat")}
    res = replay.replay_record(meta, metrics_only, brief=brief)
    assert res.status == replay.STATUS_PARTIAL_UNSUPPORTED
    assert replay.R_NO_RESPONSE in res.reasons
    assert replay.R_MISSING_BALLOON in res.reasons
    assert res.j is not None            # diagnostic only; never ranks as complete


def test_missing_balloon_with_weighted_diag_is_partial(brief):
    meta, arrays, _stored_j, _m, _r = _record(brief)
    no_balloon = {k: v for k, v in arrays.items()
                  if k not in ("balloon_dirs", "spl_balloon_db")}
    res = replay.replay_record(meta, no_balloon, brief=brief)
    assert res.status == replay.STATUS_PARTIAL_UNSUPPORTED
    assert replay.R_MISSING_BALLOON in res.reasons


def test_missing_impedance_with_active_load_refuses(brief):
    meta, arrays, _stored_j, _m, _r = _record(brief)
    no_z = {k: v for k, v in arrays.items() if k != "z_throat"}
    w2 = dict(brief.weights)
    w2["load"] = 0.5
    res = replay.replay_record(meta, no_z, brief=brief, weights=w2)
    assert res.status == replay.STATUS_ADDITIONAL_DATA_OR_SOLVE_REQUIRED
    assert replay.R_MISSING_IMPEDANCE in res.reasons
    assert res.j is None


def test_unweighted_missing_impedance_is_not_a_loading_pass(brief):
    # load weight is 0 in the ATH brief, so a missing z is irrelevant to this score.
    meta, arrays, _stored_j, _m, _r = _record(brief)
    no_z = {k: v for k, v in arrays.items() if k != "z_throat"}
    res = replay.replay_record(meta, no_z, brief=brief)
    assert res.status == replay.STATUS_EXACT_COMPLETE


def test_meh_v5_requires_meh_inputs(brief):
    meta, arrays, _stored_j, _m, _r = _record(brief)
    res = replay.replay_record(meta, arrays, brief=brief, objective_version=5)
    assert res.status == replay.STATUS_ADDITIONAL_DATA_OR_SOLVE_REQUIRED
    assert replay.R_REPLAY_VERSION_UNSUPPORTED in res.reasons
    assert res.j is None


def test_requested_throat_gate_refuses_without_stored_geometry(brief):
    gate_brief = dataclasses.replace(
        brief, raw={**brief.raw, "gates": {"round_throat": True}})
    meta, arrays, _stored_j, _m, _r = _record(brief)
    res = replay.replay_record(meta, arrays, brief=gate_brief)
    assert res.status == replay.STATUS_ADDITIONAL_DATA_OR_SOLVE_REQUIRED
    assert replay.R_MISSING_THROAT in res.reasons
    assert res.j is None


# ------------------------------------------------------------------ ranking + determinism

def test_incomplete_rows_never_rank_beside_complete_rows(brief):
    meta, arrays, _stored_j, _m, _r = _record(brief)
    complete = replay.replay_record(meta, arrays, brief=brief)
    metrics_only = {k: v for k, v in arrays.items()
                    if k in ("freqs_hz", "bw_h_deg", "bw_v_deg", "di_db", "ripple_h_db",
                             "ripple_v_db", "on_axis_db", "z_throat")}
    partial_meta = dict(meta, design_hash="design-2")
    partial = replay.replay_record(partial_meta, metrics_only, brief=brief)
    assert partial.j is not None
    ranked = replay.rank_complete([partial, complete])
    assert ranked == [complete]
    assert replay.incomplete_results([partial, complete]) == [partial]


def test_identity_hashes_are_deterministic(brief):
    meta, arrays, _stored_j, _m, _r = _record(brief)
    a = replay.replay_record(meta, arrays, brief=brief)
    b = replay.replay_record(meta, arrays, brief=brief)
    assert (a.physical_id, a.metric_id, a.score_id) == (b.physical_id, b.metric_id, b.score_id)
    assert a.to_dict() == b.to_dict()
    assert len(a.physical_id) == 64 and len(a.metric_id) == 64 and len(a.score_id) == 64


# ------------------------------------------------------------------ run-dir path

def test_replay_run_dir(tmp_path, brief):
    meta, arrays, stored_j, _m, resp = _record(brief)
    ddir = tmp_path / "designs" / "design-1"
    ddir.mkdir(parents=True)
    save_response(ddir / "response.npz", resp)
    payload = {
        "freqs_hz": list(arrays["freqs_hz"]),
        "bw_h_deg": list(arrays["bw_h_deg"]),
        "bw_v_deg": list(arrays["bw_v_deg"]),
        "di_db": list(arrays["di_db"]),
        "di_source": "balloon",
        "ripple_h_db": list(arrays["ripple_h_db"]),
        "ripple_v_db": list(arrays["ripple_v_db"]),
        "on_axis_db": list(arrays["on_axis_db"]),
        "z_throat_real": list(np.real(arrays["z_throat"])),
        "scalars": meta["metrics_scalars"],
    }
    (ddir / "metrics.json").write_text(
        __import__("json").dumps(payload), encoding="utf-8")
    res = replay.replay_run_dir(tmp_path, "design-1", brief=brief)
    assert res.status == replay.STATUS_EXACT_COMPLETE
    assert res.j == pytest.approx(stored_j, abs=1e-9)


# ------------------------------------------------------------------ explicit artifact selection (H02)

def _write_artifact(run: Path, sub: str, brief, *, design_hash: str = "design-1", tighten: float = 0.0,
                    ok: bool = True, mode: str | None = None, recorded_hash: str | None = None) -> Path:
    """One stored design dir under ``sub`` (``designs`` or ``verify/designs``).

    ``tighten`` narrows the synthetic cardioid's cuts so the artifact's bytes/J differ from the other
    artifact of the same design: selecting the wrong directory is then visible in J.
    """
    ddir = run / sub / design_hash
    ddir.mkdir(parents=True)
    resp = make_fake_response()
    if tighten:
        for name in ("spl_h_db", "spl_v_db"):
            angles = np.asarray(resp.h_angles_deg if name == "spl_h_db" else resp.v_angles_deg, float)
            lift = tighten * (1.0 - np.cos(np.radians(np.abs(angles))))[None, :]
            setattr(resp, name, np.asarray(getattr(resp, name), float) - lift)
    save_response(ddir / "response.npz", resp)
    m = compute_metrics(resp, brief.target)
    payload = {
        "freqs_hz": list(np.asarray(resp.freqs_hz, float)),
        "bw_h_deg": list(m.bw_h_deg),
        "bw_v_deg": list(m.bw_v_deg),
        "di_db": list(m.di_db),
        "di_source": "balloon",
        "ripple_h_db": list(m.ripple_h_db),
        "ripple_v_db": list(m.ripple_v_db),
        "on_axis_db": list(m.on_axis_db),
        "z_throat_real": list(np.real(np.asarray(resp.z_throat, complex))),
        "scalars": dict(m.scalars),
    }
    (ddir / "metrics.json").write_text(json.dumps(payload), encoding="utf-8")
    (ddir / "design.json").write_text(
        json.dumps({"design_hash": recorded_hash or design_hash, "family": "OSSE", "params": {}}),
        encoding="utf-8")
    (ddir / "status.json").write_text(json.dumps({"ok": ok, "mode": mode}), encoding="utf-8")
    return ddir


def _both_tiers(tmp_path, brief, *, screen_ok: bool = True) -> Path:
    run = tmp_path / "run"
    _write_artifact(run, "designs", brief, tighten=0.0, ok=screen_ok, mode="screen")
    _write_artifact(run, "verify/designs", brief, tighten=6.0, mode="verify")
    return run


def test_default_selection_is_unchanged_and_still_prefers_screen(tmp_path, brief):
    """Historical callers keep the screen-first default (this is the behaviour the ledger used to cite)."""
    run = _both_tiers(tmp_path, brief)
    legacy = replay.replay_run_dir(run, "design-1", brief=brief, config_path=TYPOLOGY)
    explicit_screen = replay.replay_run_dir(run, "design-1", brief=brief, config_path=TYPOLOGY,
                                            artifact_mode=replay.ARTIFACT_SCREEN)
    assert legacy.j == explicit_screen.j
    assert "artifact_mode" not in legacy.diagnostics          # unchanged for old callers
    assert explicit_screen.diagnostics["artifact_mode"] == "screen"


def test_explicit_modes_select_their_own_bytes(tmp_path, brief):
    run = _both_tiers(tmp_path, brief)
    screen = replay.replay_run_dir(run, "design-1", brief=brief, config_path=TYPOLOGY,
                                   artifact_mode="screen")
    nested = replay.replay_run_dir(run, "design-1", brief=brief, config_path=TYPOLOGY,
                                   artifact_mode="nested_verify")
    assert screen.j != pytest.approx(nested.j)
    assert nested.diagnostics["artifact"] == "verify/designs/design-1"
    assert nested.diagnostics["artifact_mode"] == "nested_verify"
    # An explicit artifact DIRECTORY is validated, not followed blindly.
    by_dir = replay.replay_run_dir(run, "design-1", brief=brief, config_path=TYPOLOGY,
                                   artifact_dir=run / "verify" / "designs" / "design-1")
    assert by_dir.j == nested.j
    assert by_dir.diagnostics["artifact_mode"] == "nested_verify"


def test_verify_only_run_replays_verify_bytes(tmp_path, brief):
    run = tmp_path / "run"
    _write_artifact(run, "verify/designs", brief, tighten=6.0, mode="verify")
    ref = replay.resolve_design_artifact(run, "design-1", require_config=False)
    assert ref.mode == "nested_verify"
    res = replay.replay_run_dir(run, "design-1", brief=brief, config_path=TYPOLOGY,
                                artifact_mode=ref.mode)
    assert res.status == replay.STATUS_EXACT_COMPLETE
    # The verify-only copy of the same artifact scores identically through the historical selector.
    lone = tmp_path / "lone"
    _write_artifact(lone, "verify/designs", brief, tighten=6.0, mode="verify")
    assert res.j == replay.replay_run_dir(lone, "design-1", brief=brief, config_path=TYPOLOGY).j


def test_screen_only_run_still_resolves_screen(tmp_path, brief):
    run = tmp_path / "run"
    ddir = _write_artifact(run, "designs", brief, mode="screen")
    ref = replay.resolve_design_artifact(run, "design-1", require_config=False)
    assert ref.mode == "screen" and ref.dir == ddir
    res = replay.replay_run_dir(run, "design-1", brief=brief, config_path=TYPOLOGY,
                                artifact_mode="screen")
    assert res.status == replay.STATUS_EXACT_COMPLETE


def test_ambiguous_artifact_refuses_without_a_mode(tmp_path, brief):
    run = _both_tiers(tmp_path, brief)
    with pytest.raises(replay.ArtifactSelectionError) as err:
        replay.resolve_design_artifact(run, "design-1", require_config=False)
    assert err.value.reason == "artifact_ambiguous"
    assert set(err.value.candidates) == {"screen", "nested_verify"}
    # Asking for the verify artifact of a run that only has a screen one never falls back.
    only_screen = tmp_path / "only_screen"
    _write_artifact(only_screen, "designs", brief, mode="screen")
    with pytest.raises(replay.ArtifactSelectionError) as err2:
        replay.replay_run_dir(only_screen, "design-1", brief=brief, config_path=TYPOLOGY,
                              artifact_mode="nested_verify")
    assert err2.value.reason == "artifact_missing"


def test_failed_screen_plus_valid_verify_chooses_verify_only_when_asked(tmp_path, brief):
    run = _both_tiers(tmp_path, brief, screen_ok=False)
    legacy = replay.replay_run_dir(run, "design-1", brief=brief, config_path=TYPOLOGY)
    assert legacy.status == replay.STATUS_ADDITIONAL_DATA_OR_SOLVE_REQUIRED
    assert replay.R_RECORD_NOT_OK in legacy.reasons          # no silent verify fallback
    asked = replay.replay_run_dir(run, "design-1", brief=brief, config_path=TYPOLOGY,
                                  artifact_mode="nested_verify")
    assert asked.status == replay.STATUS_EXACT_COMPLETE
    assert asked.j is not None


def test_artifact_selector_mismatches_are_typed(tmp_path, brief):
    run = _both_tiers(tmp_path, brief)
    other = tmp_path / "other"
    _write_artifact(other, "designs", brief, mode="screen")
    with pytest.raises(replay.ArtifactSelectionError) as err:
        replay.replay_run_dir(run, "design-1", brief=brief, config_path=TYPOLOGY,
                              artifact_dir=other / "designs" / "design-1")
    assert err.value.reason == "artifact_not_in_run"
    with pytest.raises(replay.ArtifactSelectionError) as err2:
        replay.replay_run_dir(run, "design-2", brief=brief, config_path=TYPOLOGY,
                              artifact_dir=run / "designs" / "design-1")
    assert err2.value.reason == "artifact_design_mismatch"
    # A design.json that names a different hash is a metadata conflict, not a usable artifact.
    bad = tmp_path / "bad"
    _write_artifact(bad, "designs", brief, mode="screen", recorded_hash="deadbeef")
    with pytest.raises(replay.ArtifactSelectionError) as err3:
        replay.resolve_design_artifact(bad, "design-1", require_config=False)
    assert err3.value.reason == "artifact_metadata_conflict"
    with pytest.raises(replay.ArtifactSelectionError) as err4:
        replay.resolve_design_artifact(run, "design-1", mode="nope", require_config=False)
    assert err4.value.reason == "artifact_mode_unknown"


def test_absent_config_is_a_typed_refusal_on_the_explicit_path(tmp_path, brief):
    run = _both_tiers(tmp_path, brief)          # no config.yaml: the earlier tests cite TYPOLOGY instead
    with pytest.raises(replay.ArtifactSelectionError) as err:
        replay.resolve_design_artifact(run, "design-1", mode="screen")
    assert err.value.reason == "run_config_missing"
    with pytest.raises(replay.ArtifactSelectionError) as err2:
        replay.replay_run_dir(run, "design-1", brief=brief, artifact_mode="screen")
    assert err2.value.reason == "run_config_missing"
