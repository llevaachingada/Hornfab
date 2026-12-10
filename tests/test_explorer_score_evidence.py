"""Score-evidence identity (SCORING_REVIEW B/C) on synthetic fixtures only.

No live index, no database, no archive, no solver, no GPU and no real run directory is
opened. Briefs are resolved through the real loader from a temp YAML copy of the checked-in
home brief; response arrays are numpy literals; run directories hold only the empty
artifact folders, ``config.yaml`` and the recorded ``status.json``/``design.json`` the
selector reads.
"""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import numpy as np
import pytest
import yaml

from hornlab_search.explorer.score_evidence import (
    DIAGNOSTIC_TERM_KEYS, RELEASE_SCHEMA, TERM_EVIDENCE, TERM_KEYS, TIER_NESTED_VERIFY,
    TIER_SCREEN, WEIGHTED_TERM_KEYS, ArtifactIdentity, EvidenceRefusal, ScoreProfile,
    admission, artifact_identity, build_profile, build_result, derived_total, ensure_fresh,
    pin_release, resolve_result, response_bytes_sha256, scorer_code_manifest, select_artifact,
    target_box_utilization, term_supports, validate_release)
from hornlab_search.objective.replay import ReplayResult, load_brief_context

ROOT = Path(__file__).resolve().parents[1]
HOME_BRIEF = (ROOT / "examples" / "briefs" / "home_goal_2026-12-08"
              / "home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml")
DESIGN = "48a606bb82e8"
#: A fixed synthetic code manifest keeps profile digests deterministic in this file; the
#: real manifest is exercised separately.
CODE = {"hornlab_search.objective.scalar_v11": "0" * 64}

F = np.array([900.0, 1600.0, 2500.0, 4000.0, 5600.0, 8000.0])
ANG = np.array([-90.0, -60.0, -30.0, 0.0, 30.0, 60.0, 90.0])
#: 300 x 330 x 250 mm against the home 500 x 390 x 300 box -> u = 330/390 = 0.84615385.
HOME_DIMS = (300.0, 330.0, 250.0)
#: 525 mm wide -> u = 525/500 = 1.05 -> +1.0 J under soft_penalty {1.0, 0.05}.
OVER_DIMS = (525.0, 390.0, 300.0)


# ------------------------------------------------------------------ fixtures

def _raw_brief() -> dict:
    raw = yaml.safe_load(HOME_BRIEF.read_text(encoding="utf-8"))
    raw.pop("path", None)                      # load_brief writes it; it is not a brief key
    return raw


def _write_brief(tmp_path, raw, name="brief.yaml") -> Path:
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(raw), encoding="utf-8")
    return path


def _brief(tmp_path, *, constancy=None, envelope=None, name=None):
    raw = _raw_brief()
    if constancy is not None:
        raw["objective"]["constancy"] = dict(constancy)
    if envelope is not None:
        raw["envelope"].update(envelope)
    if name is not None:
        raw["name"] = name
    return load_brief_context(_write_brief(tmp_path, raw))


def _draft_brief(tmp_path):
    """The earlier comparison brief: constancy 1 / 0.165 instead of strict 2 / 0.0625."""
    return _brief(tmp_path, constancy={"mode": "strict", "weight": 1.0, "tolerance": 0.165},
                  name="draft_comparison")


def _arrays(*, dims_shift: float = 0.0):
    h = ANG + dims_shift
    return {
        "freqs_hz": F.copy(),
        "h_angles_deg": h,
        "v_angles_deg": h.copy(),
        "spl_h_db": np.tile(np.linspace(-30.0, 0.0, ANG.size), (F.size, 1)),
        "spl_v_db": np.tile(np.linspace(-30.0, 0.0, ANG.size), (F.size, 1)),
        "z_throat": np.ones(F.size, dtype=complex),
    }


def _artifact(*, tier=TIER_SCREEN, dims=HOME_DIMS, source="beat_cuda", arrays=None,
              response_sha256="a" * 64) -> ArtifactIdentity:
    return artifact_identity(arrays=arrays if arrays is not None else _arrays(),
                             response_sha256=response_sha256, tier=tier, source=source,
                             design_hash=DESIGN, dims_mm=dims,
                             dims_provenance={"scope": "freestanding_solve_domain"})


def _replay(*, terms=None, j=3.07820985, stored=3.08029692, status="exact_complete"):
    return ReplayResult(status=status, reasons=(), physical_id="pid-1", metric_id="mid-1",
                        score_id="sid-1", objective_version=11, metric_source="stored",
                        design_hash=DESIGN, j=j, terms=terms, stored_j=stored)


def _evidence(*, drop=(), fallback=None, **overrides) -> dict:
    """A clean evidence record per term (all declared needs provided)."""
    out = {}
    for term, spec in TERM_EVIDENCE.items():
        out[term] = {"status": "ok", "provided": list(spec["needs"]), "finite": True}
    for term in drop:
        out.pop(term)
    if fallback:
        out[fallback]["fallback"] = "cuts_fallback"
    for term, patch in overrides.items():
        out.setdefault(term, {})["provided"] = list(TERM_EVIDENCE[term]["needs"])
        out[term].update(patch)
    return out


def _run_dir(tmp_path, *, screen=True, nested=True, recorded_mode="screen") -> Path:
    run = tmp_path / "runs" / "r1"
    if screen:
        (run / "designs" / DESIGN).mkdir(parents=True)
        (run / "designs" / DESIGN / "status.json").write_text(
            json.dumps({"mode": recorded_mode}), encoding="utf-8")
        (run / "designs" / DESIGN / "design.json").write_text(
            json.dumps({"design_hash": DESIGN}), encoding="utf-8")
    if nested:
        (run / "verify" / "designs" / DESIGN).mkdir(parents=True)
    (run / "config.yaml").write_text("name: r1\n", encoding="utf-8")
    return run


def _manifest(results, *, extra=(), expected=None, active=True, integrity=True,
              view="home", revision="rev-1", unique=None, aliases=None) -> dict:
    members = [{"key": f"occ-{index}", "state": "complete", "result": result}
               for index, result in enumerate(results)]
    members.extend(extra)
    manifest = {
        "schema": RELEASE_SCHEMA, "view": view, "source_revision": revision,
        "policy_digest": "policy-v1", "goals": {"home": "batch-1"}, "active": active,
        "expected": len(members) if expected is None else expected,
        "members": members, "integrity_ok": integrity,
    }
    if unique is not None:
        manifest["unique_artifacts"] = unique
    if aliases is not None:
        manifest["alias_count"] = aliases
    return manifest


# ------------------------------------------------------------------ profile identity

def test_same_horn_under_two_profiles_stays_separate(tmp_path):
    strict, draft = _brief(tmp_path), _draft_brief(tmp_path)
    p_strict = build_profile(strict, code_manifest=CODE)
    p_draft = build_profile(draft, code_manifest=CODE)

    assert isinstance(p_strict, ScoreProfile)
    assert p_strict.digest != p_draft.digest
    assert len(p_strict.digest.rsplit("-", 1)[1]) == 64          # full SHA-256, not truncated
    assert p_strict.canonical["objective"]["constancy"]["tolerance"] == 0.0625
    assert p_draft.canonical["objective"]["constancy"]["tolerance"] == 0.165
    # The nested CD weights are resolved from objective.cd, not from brief weights.
    assert p_strict.weights["cd_lw"] == pytest.approx(1.5)
    assert p_strict.weights["offaxis_smooth"] == pytest.approx(1.0)
    assert p_strict.weights["di_roughness"] == pytest.approx(0.0)

    artifact = _artifact()
    a = build_result(profile=p_strict, artifact=artifact, replay=_replay(),
                     brief=strict, evidence=_evidence())
    b = build_result(profile=p_draft, artifact=artifact, replay=_replay(),
                     brief=draft, evidence=_evidence())
    assert a["artifact"] == b["artifact"] == artifact.compatibility_key
    assert a["profile"] != b["profile"]
    assert a["size"]["total"] == pytest.approx(b["size"]["total"])   # same artifact, same J

    records = [a, b]
    assert resolve_result(records, artifact_key=artifact.compatibility_key,
                          profile_digest=p_strict.digest) == a
    assert resolve_result(records, artifact_key=artifact.compatibility_key,
                          profile_digest=p_draft.digest) == b
    # Native ids are retained verbatim and never replaced by the derived total.
    assert a["native"]["J"] == pytest.approx(3.08029692)
    assert a["native"]["score_id"] == "sid-1"
    assert a["replay"]["J"] == pytest.approx(3.07820985)


def test_duplicate_alias_is_one_profile_with_two_labels(tmp_path):
    first = _brief(tmp_path)
    second = _brief(tmp_path / "other", name="duplicate_alias")
    p_first = build_profile(first, code_manifest=CODE)
    p_second = build_profile(second, code_manifest=CODE)

    assert p_first.digest == p_second.digest
    assert "duplicate_alias" in p_second.aliases
    assert p_first.aliases != p_second.aliases        # display data, not identity
    assert first.raw["path"] != second.raw["path"]    # the loader's path really did differ


def test_path_comment_and_prose_edits_are_neutral_but_tolerances_are_not(tmp_path,
                                                                       monkeypatch):
    raw = _raw_brief()
    monkeypatch.chdir(tmp_path)
    relative = load_brief_context(_write_brief(tmp_path, raw, "b.yaml").name)
    absolute = load_brief_context(str(tmp_path / "b.yaml"))
    assert relative.raw["path"] != absolute.raw["path"]
    assert build_profile(relative, code_manifest=CODE).digest == \
        build_profile(absolute, code_manifest=CODE).digest

    edited = dataclasses.replace(relative, raw={**relative.raw, "comment": "why not",
                                                "notes": ["prose"], "description": "rewritten",
                                                "name": "renamed"})
    assert build_profile(edited, code_manifest=CODE).digest == \
        build_profile(relative, code_manifest=CODE).digest

    tougher_raw = _raw_brief()
    tougher_raw["objective"]["tolerances"]["flat"] = 1.6
    tighter = load_brief_context(_write_brief(tmp_path, tougher_raw, "tighter.yaml"))
    assert build_profile(tighter, code_manifest=CODE).digest != \
        build_profile(relative, code_manifest=CODE).digest

    other_code = {"hornlab_search.objective.scalar_v11": "1" * 64}
    assert build_profile(relative, code_manifest=other_code).digest != \
        build_profile(relative, code_manifest=CODE).digest
    # The default manifest is the real dependency digest, and the build is deterministic.
    assert build_profile(relative).digest == \
        build_profile(relative, code_manifest=scorer_code_manifest()).digest


def test_default_code_manifest_is_content_hashed_source():
    manifest = scorer_code_manifest()
    assert set(manifest) == {
        "hornlab_search.config", "hornlab_search.types", "hornlab_search.objective.terms",
        "hornlab_search.objective.scalar_v9", "hornlab_search.objective.scalar_v10",
        "hornlab_search.objective.scalar_v11", "hornlab_search.objective.size_penalty"}
    assert all(len(digest) == 64 for digest in manifest.values())


def test_profile_rejects_non_finite_input(tmp_path):
    brief = _brief(tmp_path)
    poisoned = dataclasses.replace(brief, weights={**brief.weights, "flat": float("nan")})
    with pytest.raises(EvidenceRefusal, match="profile_not_finite"):
        build_profile(poisoned, code_manifest=CODE)


# ------------------------------------------------------------------ artifact identity / tiers

def test_two_tiers_sharing_a_design_hash_do_not_share_a_total(tmp_path):
    run = _run_dir(tmp_path)
    screen = select_artifact(run, DESIGN, mode=TIER_SCREEN)
    nested = select_artifact(run, DESIGN, mode=TIER_NESTED_VERIFY)

    assert screen.mode == TIER_SCREEN and nested.mode == TIER_NESTED_VERIFY
    assert screen.relative == f"designs/{DESIGN}"
    assert nested.relative == f"verify/designs/{DESIGN}"

    arrays = _arrays()
    a = artifact_identity(arrays=arrays, response_sha256="b" * 64, tier=screen.mode,
                          source="beat_cuda", design_hash=DESIGN, dims_mm=HOME_DIMS)
    b = artifact_identity(arrays=arrays, response_sha256="b" * 64, tier=nested.mode,
                          source="beat_cuda", design_hash=DESIGN, dims_mm=HOME_DIMS)
    assert a.content_digest == b.content_digest            # the same response bytes
    assert a.context_digest != b.context_digest            # different tier
    assert a.compatibility_key != b.compatibility_key      # so the totals stay separate

    changed_dims = artifact_identity(arrays=arrays, response_sha256="b" * 64,
                                     tier=TIER_SCREEN, source="beat_cuda",
                                     design_hash=DESIGN, dims_mm=OVER_DIMS)
    assert changed_dims.content_digest == a.content_digest
    assert changed_dims.compatibility_key != a.compatibility_key

    changed_source = artifact_identity(arrays=arrays, response_sha256="b" * 64,
                                       tier=TIER_SCREEN, source="beat_cpu",
                                       design_hash=DESIGN, dims_mm=HOME_DIMS)
    assert changed_source.compatibility_key != a.compatibility_key

    changed_grid = artifact_identity(arrays=_arrays(dims_shift=1.0), response_sha256="b" * 64,
                                     tier=TIER_SCREEN, source="beat_cuda",
                                     design_hash=DESIGN, dims_mm=HOME_DIMS)
    assert changed_grid.content_digest != a.content_digest


def test_tier_selection_refuses_rather_than_defaulting(tmp_path):
    run = _run_dir(tmp_path)
    with pytest.raises(EvidenceRefusal, match="tier_required"):
        select_artifact(run, DESIGN)
    with pytest.raises(EvidenceRefusal, match="tier_unknown"):
        select_artifact(run, DESIGN, mode="best")
    # The top-level directory records mode screen; citing it as a verify artifact is wrong.
    with pytest.raises(EvidenceRefusal, match="artifact_mode_mismatch"):
        select_artifact(run, DESIGN, mode="verify")
    with pytest.raises(EvidenceRefusal, match="artifact_mode_mismatch"):
        select_artifact(run, DESIGN, artifact_dir=run / "verify" / "designs" / DESIGN,
                        mode=TIER_SCREEN)
    with pytest.raises(EvidenceRefusal, match="artifact_missing"):
        select_artifact(run, "deadbeefdead", mode=TIER_SCREEN)

    nested_only = _run_dir(tmp_path / "second", screen=False)
    with pytest.raises(EvidenceRefusal, match="artifact_missing"):
        select_artifact(nested_only, DESIGN, mode=TIER_SCREEN)
    assert select_artifact(nested_only, DESIGN, mode=TIER_NESTED_VERIFY).mode == \
        TIER_NESTED_VERIFY


def test_artifact_identity_rejects_bad_dimensions_and_missing_grid():
    for dims in ((300.0, 0.0, 250.0), (300.0, float("nan"), 250.0), ("a", 1, 2), (1, 2)):
        with pytest.raises(EvidenceRefusal, match="dimensions_invalid"):
            artifact_identity(arrays=_arrays(), response_sha256="c" * 64, tier=TIER_SCREEN,
                              source="beat_cuda", design_hash=DESIGN, dims_mm=dims)
    with pytest.raises(EvidenceRefusal, match="grid_missing"):
        artifact_identity(arrays={"spl_h_db": np.zeros((2, 2))}, response_sha256="c" * 64,
                          tier=TIER_SCREEN, source="beat_cuda", design_hash=DESIGN,
                          dims_mm=HOME_DIMS)
    with pytest.raises(EvidenceRefusal, match="tier_unknown"):
        _artifact(tier="draft")
    with pytest.raises(EvidenceRefusal, match="response_bytes_missing"):
        _artifact(response_sha256="")
    with pytest.raises(EvidenceRefusal, match="source_missing"):
        artifact_identity(arrays=_arrays(), response_sha256="c" * 64, tier=TIER_SCREEN,
                          source=" ", design_hash=DESIGN, dims_mm=HOME_DIMS)


def test_target_box_utilization_uses_product_limits_in_declared_order(tmp_path):
    brief = _brief(tmp_path)
    assert target_box_utilization(HOME_DIMS, brief) == pytest.approx(0.8461538462)
    assert target_box_utilization(OVER_DIMS, brief) == pytest.approx(1.05)
    assert target_box_utilization((500.0, 390.0, 300.0), brief) == pytest.approx(1.0)


# ------------------------------------------------------------------ size correction once

def test_changed_box_correction_applied_exactly_once(tmp_path):
    home = _brief(tmp_path)
    wide = _brief(tmp_path / "wide", envelope={"max_mouth_w_mm": 600.0})
    assert build_profile(home, code_manifest=CODE).digest != \
        build_profile(wide, code_manifest=CODE).digest

    first = derived_total(3.0, brief=home, dims_mm=OVER_DIMS)
    assert first.utilization == pytest.approx(1.05)
    assert first.penalty == pytest.approx(1.0)          # exactly one tolerance step
    assert first.total == pytest.approx(4.0)            # not 5.0: the box is not applied twice
    again = derived_total(3.0, brief=home, dims_mm=OVER_DIMS)
    assert again == first                                # unchanged box parity

    same_dims_other_box = derived_total(3.0, brief=wide, dims_mm=OVER_DIMS)
    assert same_dims_other_box.utilization == pytest.approx(1.0)
    assert same_dims_other_box.penalty == 0.0
    assert same_dims_other_box.total == pytest.approx(3.0)

    with pytest.raises(EvidenceRefusal, match="size_already_applied"):
        derived_total(3.0, brief=home, dims_mm=OVER_DIMS,
                      terms={"size_penalty": 4.0, "size_utilization": 1.10})
    with pytest.raises(EvidenceRefusal, match="dimensions_missing"):
        derived_total(3.0, brief=home)


def test_rebased_home_total_never_reuses_the_stored_utilization(tmp_path):
    """Spot-probe 48a606bb82e8: stored 1.00228422, home 0.84615385, archive J 3.08029692."""
    brief = _brief(tmp_path)
    stored_terms = {"J_acoustic": 3.07820985, "size_penalty": 0.00208707,
                    "size_utilization": 1.00228422, "total": 3.08029692}
    with pytest.raises(EvidenceRefusal, match="size_already_applied"):
        derived_total(3.07820985, brief=brief, dims_mm=HOME_DIMS, terms=stored_terms)

    result = build_result(profile=build_profile(brief, code_manifest=CODE),
                          artifact=_artifact(), replay=_replay(terms=stored_terms),
                          brief=brief, evidence=_evidence())
    assert result["size"]["utilization"] == pytest.approx(0.8461538462)
    assert result["size"]["penalty"] == 0.0
    assert result["size"]["total"] == pytest.approx(3.07820985)      # the rebased home J
    assert result["historical"]["size_utilization"] == pytest.approx(1.00228422)
    assert result["historical"]["size_penalty"] == pytest.approx(0.00208707)
    assert result["size"]["total"] != pytest.approx(3.08029692)


# ------------------------------------------------------------------ term support

def test_active_terms_need_evidence_and_inactive_terms_are_retained(tmp_path):
    brief = _brief(tmp_path)
    supports = term_supports(build_profile(brief, code_manifest=CODE).weights,
                             _evidence(drop=("cd_di_std",)))
    assert set(supports) == set(TERM_KEYS)
    assert set(WEIGHTED_TERM_KEYS) | set(DIAGNOSTIC_TERM_KEYS) == set(TERM_KEYS)
    assert supports["cd_lw"].active is True
    assert supports["cd_lw"].status == "ok"
    assert supports["cd_di_std"].status == "missing"
    assert "no evidence record" in " ".join(supports["cd_di_std"].reasons)
    assert supports["hf_floor"].active is False            # not declared by this brief
    assert supports["hf_floor"].status == "inactive"
    assert supports["diag"].status == "diagnostic"
    assert supports["distd"].active is False

    decision = admission(supports)
    assert decision["admitted"] is False
    assert [refusal["term"] for refusal in decision["refusals"]] == ["cd_di_std"]


def test_missing_active_term_refuses_the_result_unless_diagnostic(tmp_path):
    brief = _brief(tmp_path)
    profile = build_profile(brief, code_manifest=CODE)
    evidence = _evidence(drop=("cd_nacc",))

    with pytest.raises(EvidenceRefusal, match="evidence_missing"):
        build_result(profile=profile, artifact=_artifact(), replay=_replay(), brief=brief,
                     evidence=evidence)

    diagnostic = build_result(profile=profile, artifact=_artifact(), replay=_replay(),
                              brief=brief, evidence=evidence, strict=False)
    assert diagnostic["admission"]["measurement_ok"] is False
    assert diagnostic["admission"]["product_ok"] is True
    assert diagnostic["admission"]["default_home_shortlist"] is False
    assert diagnostic["admission"]["refusals"][0]["term"] == "cd_nacc"
    assert diagnostic["native"]["J"] == pytest.approx(3.08029692)

    clean = build_result(profile=profile, artifact=_artifact(), replay=_replay(),
                         brief=brief, evidence=_evidence())
    assert clean["admission"] == {
        "measurement_ok": True, "v11_complete": True, "product_ok": True,
        "default_home_shortlist": True, "refusals": [],
        "counts": {"active": 10, "ok": 10, "refused": 0}}


def test_fallback_and_unsupported_band_refuse_an_active_term(tmp_path):
    brief = _brief(tmp_path)
    supports = term_supports(build_profile(brief, code_manifest=CODE).weights,
                             _evidence(fallback="cd_di_std"))
    assert supports["cd_di_std"].status == "unsupported"
    assert "fallback" in " ".join(supports["cd_di_std"].reasons)

    supports = term_supports(build_profile(brief, code_manifest=CODE).weights,
                             _evidence(offaxis_smooth={"band_ok": False}))
    assert supports["offaxis_smooth"].status == "unsupported"

    supports = term_supports(build_profile(brief, code_manifest=CODE).weights,
                             _evidence(rip={"n_samples": 2, "min_samples": 3}))
    assert supports["rip"].status == "unsupported"
    assert "samples" in " ".join(supports["rip"].reasons)


# ------------------------------------------------------------------ profiles / resolution

def test_refused_third_profile_never_falls_back_to_native_j(tmp_path):
    strict, draft, third = _brief(tmp_path), _draft_brief(tmp_path), _brief(
        tmp_path / "third", constancy={"mode": "strict", "weight": 3.0, "tolerance": 0.05})
    profiles = [build_profile(b, code_manifest=CODE) for b in (strict, draft, third)]
    assert len({profile.digest for profile in profiles}) == 3

    artifact = _artifact()
    records = [build_result(profile=profiles[0], artifact=artifact, replay=_replay(),
                            brief=strict, evidence=_evidence()),
               build_result(profile=profiles[1], artifact=artifact, replay=_replay(j=3.5),
                            brief=draft, evidence=_evidence())]
    with pytest.raises(EvidenceRefusal, match="profile_unknown") as excinfo:
        resolve_result(records, artifact_key=artifact.compatibility_key,
                       profile_digest=profiles[2].digest)
    assert "native J is not a score" in excinfo.value.detail
    with pytest.raises(EvidenceRefusal, match="result_missing"):
        resolve_result(records, artifact_key="artifact-v1-" + "f" * 64,
                       profile_digest=profiles[0].digest)

    with pytest.raises(EvidenceRefusal, match="result_conflict"):
        resolve_result(records + [{**records[0], "size": {"total": 9.9}}],
                       artifact_key=artifact.compatibility_key,
                       profile_digest=profiles[0].digest)


# ------------------------------------------------------------------ publication

def test_incomplete_or_interrupted_publication_is_refused(tmp_path):
    brief = _brief(tmp_path)
    result = build_result(profile=build_profile(brief, code_manifest=CODE),
                          artifact=_artifact(), replay=_replay(), brief=brief,
                          evidence=_evidence())

    token = validate_release(_manifest([result]))
    assert token.view == "home"
    assert token.source_revision == "rev-1"
    assert token.expected == 1 and token.unique_artifacts == 1 and token.alias_count == 1

    interrupted = _manifest([result], extra=[{"key": "occ-1", "state": "pending"}])
    with pytest.raises(EvidenceRefusal, match="publication_incomplete"):
        validate_release(interrupted)

    missing_member = _manifest([result], expected=2)
    with pytest.raises(EvidenceRefusal, match="publication_incomplete"):
        validate_release(missing_member)

    with pytest.raises(EvidenceRefusal, match="publication_incomplete"):
        validate_release(_manifest([result]), expected_count=2)

    unexplained = _manifest([result], extra=[{"key": "occ-1", "state": "refused"}])
    with pytest.raises(EvidenceRefusal, match="publication_incomplete"):
        validate_release(unexplained)
    explained = validate_release(_manifest(
        [result], extra=[{"key": "occ-1", "state": "refused", "reason": "artifact_missing"}]))
    assert explained.expected == 2 and explained.alias_count == 2

    with pytest.raises(EvidenceRefusal, match="publication_integrity_failed"):
        validate_release(_manifest([result], integrity=False))

    with pytest.raises(EvidenceRefusal, match="publication_conflict"):
        validate_release(_manifest([result, {**result, "size": {"total": 9.9}}], unique=1))


def test_release_pointer_pinning_and_expired_tokens(tmp_path):
    brief = _brief(tmp_path)
    result = build_result(profile=build_profile(brief, code_manifest=CODE),
                          artifact=_artifact(), replay=_replay(), brief=brief,
                          evidence=_evidence())

    old = _manifest([result], active=False, revision="rev-1")
    new = _manifest([result], active=True, revision="rev-2")
    old_token = validate_release(old)
    new_token = pin_release([old, new], "home")
    assert new_token.source_revision == "rev-2"

    sealed = pin_release([old, new], "home", token=old_token)      # sealed generation
    assert sealed.release_id == old_token.release_id
    assert sealed.source_revision == "rev-1"

    with pytest.raises(EvidenceRefusal, match="release_unknown"):
        pin_release([old, new], "home", release_id="release-v1-" + "0" * 64)
    with pytest.raises(EvidenceRefusal, match="release_token_mismatch"):
        pin_release([old, new], "verify", token=old_token)
    with pytest.raises(EvidenceRefusal, match="release_ambiguous"):
        pin_release([old, _manifest([result], active=True), new], "home")
    with pytest.raises(EvidenceRefusal, match="release_unpublished"):
        pin_release([old], "home")


def test_duplicate_alias_is_counted_beside_unique_artifacts(tmp_path):
    brief = _brief(tmp_path)
    result = build_result(profile=build_profile(brief, code_manifest=CODE),
                          artifact=_artifact(), replay=_replay(), brief=brief,
                          evidence=_evidence())
    token = validate_release(_manifest([result, dict(result)], unique=1, aliases=2))
    assert token.alias_count == 2
    assert token.unique_artifacts == 1
    with pytest.raises(EvidenceRefusal, match="publication_incomplete"):
        validate_release(_manifest([result, dict(result)], unique=2, aliases=2))
    with pytest.raises(EvidenceRefusal, match="publication_incomplete"):
        validate_release(_manifest([result], unique=1, aliases=5))


# ------------------------------------------------------------------ staleness

def test_changed_response_bytes_refuse_a_stale_staged_row(tmp_path):
    path = tmp_path / "response.npz"
    path.write_bytes(b"first")
    before = {"response": response_bytes_sha256(path)}
    path.write_bytes(b"second")
    after = {"response": response_bytes_sha256(path)}
    assert before != after
    with pytest.raises(EvidenceRefusal, match="stale_input"):
        ensure_fresh(before, after)
    ensure_fresh(after, dict(after))
    with pytest.raises(EvidenceRefusal, match="stale_input"):
        ensure_fresh({"response": "x"}, {"response": "x", "grid": "y"})
    with pytest.raises(EvidenceRefusal, match="artifact_missing"):
        response_bytes_sha256(tmp_path / "absent.npz")
