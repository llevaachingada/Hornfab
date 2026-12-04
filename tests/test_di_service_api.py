"""Parent-owned DI service/API tests (runbook section 4).

These pin the HTTP-facing contract: ObservationRef/GoalRef shapes, the typed goal resolution, the
capabilities payload, strict query/body validation, read-only GETs and byte determinism. They use
the synthetic snapshot in ``tests/di_fixtures.py`` plus one tiny on-disk run config, never a real
solve or the live generation.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import di_fixtures as F  # noqa: E402

from hornlab_search.design_intelligence import contracts as C  # noqa: E402
from hornlab_search.design_intelligence import http as DIH  # noqa: E402
from hornlab_search.design_intelligence import refs, service  # noqa: E402

CD_KEY = "runs/r_cd/designs/cxxxxxxxxxxx"
MIRROR_KEY = "runs/r_mirror/designs/mxxxxxxxxxxx"
LEGACY_KEY = "runs/r_legacy/designs/lxxxxxxxxxxx"

_V9_CONFIG = """\
name: di_fixture_v9
family: FREEFORM
solve:
  distance_m: 10.0
target:
  coverage_h_deg: 80.0
  coverage_v_deg: 50.0
  band_lo_hz: 350.0
  band_hi_hz: 8000.0
  di_target_db: null
  di_slope_target: 0.0
  z_min: 0.5
  f0_hz: 700.0
  f0_v_hz: 700.0
  coverage_profile:
    mode: corridor
    interpolation: log_frequency
    h:
    - {hz: 700.0, preferred_deg: 80.0, min_deg: 60.0, max_deg: 90.0}
    - {hz: 8000.0, preferred_deg: 80.0, min_deg: 60.0, max_deg: 90.0}
    v:
    - {hz: 700.0, preferred_deg: 50.0, min_deg: 40.0, max_deg: 60.0}
    - {hz: 8000.0, preferred_deg: 50.0, min_deg: 40.0, max_deg: 60.0}
weights:
  cov_profile: 1.0
  rip: 1.0
  flat: 0.5
  load: 1.0
  dislope: 1.0
  di_roughness: 1.0
brief:
  name: di_fixture_v9
objective:
  version: 9
  tolerances:
    cov_profile: 3.0
    di_roughness: 1.0
"""


@pytest.fixture()
def repo(tmp_path):
    root, snap = F.di_repo(tmp_path)
    run = root / "runs" / "r_cd"
    run.mkdir(parents=True, exist_ok=True)
    (run / "config.yaml").write_text(_V9_CONFIG, encoding="utf-8")
    design = run / "designs" / "cxxxxxxxxxxx"
    design.mkdir(parents=True, exist_ok=True)
    (design / "design.json").write_text(json.dumps({"params": {"g_a_v_deg": 26.0}}),
                                        encoding="utf-8")
    return root, snap


def _tree_digest(root: Path) -> dict:
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file() and "explorer" not in p.parts}


def test_improve_cache_respects_and_validates_diagnosis_options(repo):
    root, snap = repo
    obs = refs.observation_ref(snap, CD_KEY)
    goal = refs.goal_ref(root, snap, obs, kind="historical")
    service.clear_cache()
    default = service.improve(snap, root, obs, goal)
    legacy = service.improve(snap, root, obs, goal, options={"width_basis": "legacy"})
    assert legacy is not default
    assert service.improve(snap, root, obs, goal, options={"width_basis": "legacy"}) == legacy
    with pytest.raises(C.DIError):
        service.improve(snap, root, obs, goal, options={"width_basis": "invalid"})
    service.clear_cache()


def test_cli_selection_goal_keeps_goal_fields_out_of_diagnosis_options(repo, monkeypatch, capsys):
    from hornlab_search.design_intelligence import __main__ as cli

    root, snap = repo
    monkeypatch.setattr(cli, "_snapshot", lambda _root, _gen: snap)
    captured = {}
    def improve(_snap, _root, _obs, goal, *, options):
        captured.update(goal=goal, options=options)
        return {"ok": True}
    monkeypatch.setattr(service, "improve", improve)
    assert cli.main(["--root", str(root), "improve", "--gen", F.GEN, "--key", CD_KEY,
                     "--goal", "selection", "--band-lo", "700", "--band-hi", "8000",
                     "--h-lo", "70", "--h-hi", "90", "--load-threshold", "0.7",
                     "--max-gap-oct", "0.4"]) == 0
    assert captured["options"] == {"max_gap_oct": 0.4}
    assert captured["goal"]["band_hz"] == [700.0, 8000.0]
    assert captured["goal"]["loading"]["z_min"] == 0.7
    assert json.loads(capsys.readouterr().out) == {"ok": True}


def test_improve_does_not_reuse_diagnosis_after_live_evidence_changes(repo, monkeypatch):
    from hornlab_search.design_intelligence import diagnose, recommend
    root, snap = repo
    obs = refs.observation_ref(snap, CD_KEY)
    goal = refs.goal_ref(root, snap, obs, kind="historical")
    state = {"version": "first"}
    monkeypatch.setattr(diagnose, "diagnose", lambda *a, **k: {"version": state["version"]})
    monkeypatch.setattr(recommend, "investigations", lambda *a, **k: {})
    assert service.improve(snap, root, obs, goal)["diagnosis"]["version"] == "first"
    state["version"] = "changed"
    assert service.improve(snap, root, obs, goal)["diagnosis"]["version"] == "changed"


# --------------------------------------------------------------------------- ObservationRef

def test_observation_ref_shape_and_digest(repo):
    _root, snap = repo
    ref = refs.observation_ref(snap, CD_KEY)
    assert ref["schema"] == "di-observation-ref-v1"
    assert ref["key"] == CD_KEY and ref["resolved_from"] is None
    assert ref["generation"] == F.GEN
    assert ref["feature_status"] == "ok"
    assert ref["response_sha256"] is None
    assert ref["conventions"]["conv_key"] == "testconv"
    assert ref["digest"] == C.digest(ref)
    assert refs.observation_ref(snap, CD_KEY) == ref


def test_observation_ref_resolves_folded_mirror(repo):
    _root, snap = repo
    ref = refs.observation_ref(snap, MIRROR_KEY)
    assert ref["key"] == CD_KEY
    assert ref["resolved_from"] == MIRROR_KEY
    assert ref["dup_of"] is None


def test_observation_ref_unknown_key_is_typed(repo):
    _root, snap = repo
    with pytest.raises(C.DIError) as err:
        refs.observation_ref(snap, "runs/nope/designs/000000000000")
    assert err.value.code == "unknown_key"


# --------------------------------------------------------------------------- GoalRef

def test_historical_goal_resolves_profile_corridor(repo):
    root, snap = repo
    obs = refs.observation_ref(snap, CD_KEY)
    goal = refs.goal_ref(root, snap, obs, kind="historical")
    assert goal["status"] == "resolved"
    assert goal["kind"] == "historical_brief"
    assert goal["coverage"]["derivation"] == "profile_corridor"
    assert goal["coverage"]["onset_hz"] == {"h": 700.0, "v": 700.0}
    assert goal["band_hz"] == [350.0, 8000.0]
    assert goal["coverage"]["plane_v"]["anchors"][0][2:] == [40.0, 60.0]
    assert goal["mapping"]["status"] == "historical_exact"
    assert goal["digest"] == C.digest(goal)


def test_historical_goal_missing_config_is_unresolved_not_an_error(repo):
    root, snap = repo
    obs = refs.observation_ref(snap, LEGACY_KEY)
    goal = refs.goal_ref(root, snap, obs, kind="historical")
    assert goal["status"] == "unresolved"
    assert goal["mapping"]["status"] == "unsupported"
    assert "config" in " ".join(goal.get("notes") or []).lower()


def test_selection_goal_is_a_flat_corridor(repo):
    root, snap = repo
    obs = refs.observation_ref(snap, CD_KEY)
    goal = refs.goal_ref(root, snap, obs, kind="selection",
                         params={"band_lo": 700.0, "band_hi": 8000.0,
                                 "h_lo": 70.0, "h_hi": 90.0, "v_lo": 40.0, "v_hi": 60.0})
    assert goal["status"] == "resolved"
    assert goal["kind"] == "selection"
    assert goal["mapping"]["status"] == "selection_only_not_an_objective"
    assert goal["coverage"]["plane_h"]["mode"] == "corridor"
    assert goal["coverage"]["plane_h"]["anchors"] == [[700.0, 90.0, 70.0, 90.0],
                                                      [8000.0, 90.0, 70.0, 90.0]]
    assert goal["coverage"]["derivation"] == "target_plus_tolerance"


def test_explicit_goal_carries_di_fields_and_pending_mapping(repo):
    root, snap = repo
    obs = refs.observation_ref(snap, CD_KEY)
    goal = refs.goal_ref(root, snap, obs, kind="explicit",
                         params={"band_lo": 700.0, "band_hi": 8000.0,
                                 "v_lo": 40.0, "v_hi": 60.0,
                                 "di_slope": -1.5, "di_slope_tol": 0.5})
    assert goal["mapping"]["status"] == "pending_universal_scoring_R4"
    assert goal["di"]["slope_target_db_per_dec"] == -1.5
    assert goal["di"]["slope_tolerance"] == 0.5
    assert goal["coverage"]["plane_h"]["mode"] == "none"


def test_goal_is_byte_deterministic(repo):
    root, snap = repo
    obs = refs.observation_ref(snap, CD_KEY)
    a = refs.goal_ref(root, snap, obs, kind="selection",
                      params={"band_lo": 700.0, "band_hi": 8000.0, "v_lo": 40.0, "v_hi": 60.0})
    b = refs.goal_ref(root, snap, obs, kind="selection",
                      params={"band_lo": 700.0, "band_hi": 8000.0, "v_lo": 40.0, "v_hi": 60.0})
    assert C.canon(a) == C.canon(b)


def test_bad_selection_is_a_typed_bad_value(repo):
    root, snap = repo
    obs = refs.observation_ref(snap, CD_KEY)
    with pytest.raises(C.DIError) as err:
        refs.goal_ref(root, snap, obs, kind="selection",
                      params={"band_lo": 8000.0, "band_hi": 700.0})
    assert err.value.code == "bad_value"


# --------------------------------------------------------------------------- capabilities + HTTP

def test_capabilities_payload(repo):
    root, snap = repo
    caps = service.capabilities(root, snap)
    assert caps["schema"] == "di-capabilities-v1"
    assert caps["rulebook"] == "di-rules-v1"
    assert caps["goals"] == ["historical", "selection", "explicit"]
    assert caps["index"]["status"] == "missing"
    assert "build-index" in caps["index"]["build_command"]
    assert caps["routes"]["changed_child_run"] is False
    assert caps["plan_post"] is True and caps["preview_post"] is False
    assert caps["research_index"]["status"] in ("ok", "missing", "stale")


def test_http_capabilities_and_typed_errors(repo):
    root, snap = repo
    caps = DIH.get(root, snap, ["capabilities"], {})
    assert caps["schema"] == "di-capabilities-v1"
    with pytest.raises(C.DIError) as err:
        DIH.get(root, snap, ["improve"], {"gen": F.GEN})
    assert err.value.code == "bad_value"
    with pytest.raises(C.DIError) as err:
        DIH.get(root, snap, ["improve"], {"key": CD_KEY, "bogus": "1"})
    assert err.value.code == "unknown_field"
    with pytest.raises(FileNotFoundError):
        DIH.get(root, snap, ["nope"], {})


def test_http_body_limits(repo):
    _root, _snap = repo
    with pytest.raises(C.DIError) as err:
        DIH.post(".", ["plan"], {"blob": "x" * 70000})
    assert err.value.code == "too_large"
    with pytest.raises(C.DIError) as err:
        DIH.post(".", ["plan"], {"n": float("nan")})
    assert err.value.code == "nonfinite"
    with pytest.raises(C.DIError) as err:
        DIH.post(".", ["preview"], {})
    assert err.value.code == "unsupported_route"


def test_http_get_is_read_only(repo):
    root, snap = repo
    before = _tree_digest(root)
    DIH.get(root, snap, ["capabilities"], {})
    refs.observation_ref(snap, CD_KEY)
    obs = refs.observation_ref(snap, CD_KEY)
    refs.goal_ref(root, snap, obs, kind="selection",
                  params={"band_lo": 700.0, "band_hi": 8000.0, "v_lo": 40.0, "v_hi": 60.0})
    assert _tree_digest(root) == before



def test_precedents_uses_one_fresh_improve_report(repo, monkeypatch):
    from hornlab_search.design_intelligence import precedents as P

    root, snap = repo
    obs = refs.observation_ref(snap, CD_KEY)
    goal = refs.goal_ref(root, snap, obs, kind="historical")
    calls = []
    finding = {"id": "F-fixture"}
    def fresh(*args, **kwargs):
        calls.append(kwargs.get("options"))
        return {
            "diagnosis": {"findings": [finding]},
            "investigations": {"items": [
                {"id": "INV-fixture", "addresses": ["F-fixture"],
                 "operator": {"id": "knob:fixture"}},
            ]},
        }
    monkeypatch.setattr(service, "improve", fresh)
    monkeypatch.setattr(service, "load_index", lambda *a: None)
    monkeypatch.setattr(P, "precedents_for", lambda *a, **kw: kw)
    options = {"width_basis": "legacy"}
    result = service.precedents(snap, root, obs, goal, inv="INV-fixture", options=options)
    assert calls == [options]
    assert result["finding"] is finding
    assert result["operator_id"] == "knob:fixture"
