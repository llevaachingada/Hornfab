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


def test_geometry_refusal_is_separate_from_acoustic_findings(repo, monkeypatch):
    from types import SimpleNamespace
    from hornlab_search.design_intelligence import diagnose, recommend

    root, snap = repo
    obs = refs.observation_ref(snap, CD_KEY)
    goal = refs.goal_ref(root, snap, obs, kind="historical")
    findings = [{"code": "LOBE_DETACHED_V", "status": "observed"},
                {"code": "WIDTH_BASIS_DIVERGENCE", "status": "observed"}]
    monkeypatch.setattr(diagnose, "diagnose", lambda *a, **kw: {"findings": findings})
    monkeypatch.setattr(recommend, "investigations", lambda *a, **kw: {"items": []})
    entry = {"status": "refused", "code": "cad_body", "message": "CAD body",
             "design_hash": obs["design_hash"]}
    index = SimpleNamespace(generation=snap.generation, descriptors={CD_KEY: entry})
    report = service.improve(snap, root, obs, goal, _index=index)
    assert report["diagnosis"]["findings"] == findings
    assert report["geometry_capability"] == {
        "status": "refused", "scope": "geometry_record", "code": "cad_body",
        "message": "CAD body", "source": "companion_index_descriptor"}
    entry["design_hash"] = "different"
    assert service.improve(snap, root, obs, goal, _index=index)["geometry_capability"]["status"] == "not_computed"
    assert service.improve(snap, root, obs, goal, _index=None)["geometry_capability"]["status"] == "not_computed"
    index.descriptors[CD_KEY] = {"status": "ok", "design_hash": obs["design_hash"]}
    assert service.improve(snap, root, obs, goal, _index=index)["geometry_capability"]["status"] == "ok"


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
    assert caps["plan_post"] is True and caps["preview_post"] is True
    assert caps["routes"]["changed_child_preview_only"] is True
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
    assert err.value.code == "bad_value"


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


@pytest.mark.parametrize("by_inv", [True, False])
@pytest.mark.parametrize("missing", [True, False])
def test_precedents_pins_one_index_for_summary_and_detail(repo, monkeypatch, by_inv, missing):
    from hornlab_search.design_intelligence import diagnose, recommend, precedents as P

    root, snap = repo
    obs = refs.observation_ref(snap, CD_KEY)
    goal = refs.goal_ref(root, snap, obs, kind="historical")
    f = {"id": "F-fixture"}
    loads, summaries, details = [], [], []
    def load(*args):
        value = None if missing else object()
        loads.append(value)
        return value
    def investigations(snap_, root_, diag, *, operators_fn, precedents_fn):
        precedents_fn(snap_, root_, obs, finding=f, operator_id="knob:fixture")
        return {"items": [{"id": "INV-fixture", "addresses": [f["id"]],
                           "operator": {"id": "knob:fixture"}}]}
    monkeypatch.setattr(service, "load_index", load)
    monkeypatch.setattr(diagnose, "diagnose", lambda *a, **kw: {"findings": [f]})
    monkeypatch.setattr(recommend, "investigations", investigations)
    monkeypatch.setattr(P, "summary_for", lambda *a, **kw: summaries.append(kw["index"]))
    monkeypatch.setattr(P, "precedents_for", lambda *a, **kw: details.append(kw["index"]))
    fields = {"inv": "INV-fixture"} if by_inv else {"finding": f["id"], "operator_id": "knob:fixture"}

    for _ in range(2):
        service.precedents(snap, root, obs, goal, **fields)
    assert len(loads) == len(summaries) == len(details) == 2
    assert all(a is b is c for a, b, c in zip(loads, summaries, details))
    if not missing:
        assert loads[0] is not loads[1]


def test_invalid_options_refused_before_companion_load(repo, monkeypatch):
    root, snap = repo
    obs = refs.observation_ref(snap, CD_KEY)
    goal = refs.goal_ref(root, snap, obs, kind="historical")
    def forbidden_load(*args):
        pytest.fail("invalid request must not read companion index")
    monkeypatch.setattr(service, "load_index", forbidden_load)
    with pytest.raises(C.DIError) as err:
        service.improve(snap, root, obs, goal, options={"width_basis": "invalid"})
    assert err.value.code == "bad_value"
    with pytest.raises(C.DIError) as err:
        service.precedents(snap, root, obs, goal, inv="INV-fixture",
                           options={"width_basis": "invalid"})
    assert err.value.code == "bad_value"


@pytest.mark.parametrize("version", [10, 11])
def test_historical_new_goal_exact_knots_and_later_vertical_onset(repo, version):
    import yaml
    from test_scoring_view_profiles import V9_OBJECTIVE
    from test_objective_v11 import _cd_block
    root, snap = repo
    cfg_path = root / "runs/r_cd/config.yaml"
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    cfg["objective"] = {**V9_OBJECTIVE, "version": version, "ripple_region": "preferred_edge"}
    if version == 11:
        cfg["objective"]["cd"] = _cd_block()
    prof = cfg["target"]["coverage_profile"]
    prof["h"].insert(1, {"hz": 1431, "preferred_deg": 74, "min_deg": 65, "max_deg": 85})
    prof["v"][0]["hz"] = 1000
    cfg["target"]["loaded_hi_hz"] = 5600
    cfg_path.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    obs = refs.observation_ref(snap, CD_KEY)
    goal = refs.goal_ref(root, snap, obs, kind="historical")
    assert goal["status"] == "resolved" and goal["source"]["objective_version"] == version
    assert goal["coverage"]["onset_hz"] == {"h": 700.0, "v": 1000.0}
    assert goal["coverage"]["plane_h"]["anchors"][1] == [1431.0, 74.0, 65.0, 85.0]
    assert len(goal["coverage"]["plane_v"]["anchors"]) == 2
    assert goal["coverage"]["plane_v"]["anchors"][0] == [1000.0, 50.0, 40.0, 60.0]
    assert goal["loading"] == {"z_min": 0.5, "band_hz": [700.0, 5600.0]}
    # Corrupt objective is unresolved, never silently projected to v9.
    del cfg["objective"]["ripple_region"]
    cfg_path.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    assert refs.goal_ref(root, snap, obs, kind="historical")["status"] == "unresolved"


def test_improve_reuses_p4_rank_only_within_current_request(repo, monkeypatch):
    from types import SimpleNamespace
    from hornlab_search.design_intelligence import diagnose, recommend, precedents as P
    root, snap = repo
    obs = refs.observation_ref(snap, CD_KEY)
    goal = refs.goal_ref(root, snap, obs, kind="historical")
    ranks, passed = [], []
    def load(*args):
        return SimpleNamespace(edges=[])
    def rank(snap_, index, key):
        value = ((), {"generation": len(ranks)})
        ranks.append(value)
        return value
    def investigations(snap_, root_, diag, *, operators_fn, precedents_fn):
        for k in range(3):
            precedents_fn(snap_, root_, obs, finding={"id": str(k)}, operator_id="knob:fixture")
        return {}
    monkeypatch.setattr(service, "load_index", load)
    monkeypatch.setattr(P, "_rank_p4_candidates", rank)
    monkeypatch.setattr(P, "summary_for", lambda *a, **kw: passed.append(kw["_p4_candidates"]))
    monkeypatch.setattr(diagnose, "diagnose", lambda *a, **kw: {})
    monkeypatch.setattr(recommend, "investigations", investigations)
    service.improve(snap, root, obs, goal)
    service.improve(snap, root, obs, goal)
    assert len(ranks) == 2 and passed == [ranks[0]] * 3 + [ranks[1]] * 3


@pytest.mark.parametrize("route", ["preview", "preview-options"])
@pytest.mark.parametrize("invalid", [None, "", "   ", 123, True])
def test_preview_requires_explicit_generation(route, invalid, monkeypatch):
    # Missing or malformed pins must never select CURRENT or call geometry.
    def forbidden(*args, **kwargs):
        pytest.fail("unvalidated generation reached snapshot loader")
    monkeypatch.setattr(DIH, "_snapshot", forbidden)
    body = {"key": CD_KEY, "gen": invalid}
    if route == "preview":
        body.update(op="knob:L_mm", dose=1)
    with pytest.raises(C.DIError, match="pinned generation") as err:
        DIH.post(".", [route], body)
    assert err.value.code == "bad_value"
    del body["gen"]
    with pytest.raises(C.DIError, match="pinned generation"):
        DIH.post(".", [route], body)


@pytest.mark.parametrize("kind", ["selection", "explicit"])
def test_plan_preserves_diagnosis_options_and_goal_roundtrip(repo, monkeypatch, kind):
    from hornlab_search.explorer import experiment_setup as E
    root,snap=repo
    obs=refs.observation_ref(snap,CD_KEY)
    fields={"band_lo":"700","band_hi":"8000","h_lo":"70","h_hi":"90",
            "max_gap_oct":"0.2","width_basis":"legacy"}
    goal=refs.goal_ref(root,snap,obs,kind=kind,params=fields)
    assert refs.goal_options(goal)=={"max_gap_oct":0.2,"width_basis":"legacy"}
    k,p=E._goal_request(goal)
    assert C.canon(refs.goal_ref(root,snap,obs,kind=k,params=p))==C.canon(goal)
    calls=[]
    def improve(_snap,_root,_obs,g,*,options):
        calls.append((g,options))
        return {"ok":True}
    def plan(_snap,_root,_obs,g,inv,*,doses,include_remesh_arm,options):
        calls.append((g,options))
        return {"ok":True}
    monkeypatch.setattr(DIH,"_snapshot",lambda *a:snap)
    monkeypatch.setattr(service,"improve",improve)
    monkeypatch.setattr(service,"plan",plan)
    DIH.get(root,snap,["improve"],{"gen":F.GEN,"key":CD_KEY,"goal":kind,**fields})
    DIH.post(root,["plan"],{"gen":F.GEN,"key":CD_KEY,"inv":"fixture",
                             "goal":{"kind":kind,**fields}})
    assert calls[0]==calls[1]==(goal,{"max_gap_oct":0.2,"width_basis":"legacy"})


def test_goal_default_basis_is_not_an_explicit_override(repo):
    from hornlab_search.explorer import experiment_setup as E
    root,snap=repo
    obs=refs.observation_ref(snap,CD_KEY)
    fields={"band_lo":700,"band_hi":8000,"h_lo":70,"h_hi":90}
    goal=refs.goal_ref(root,snap,obs,kind="selection",params=fields)
    assert refs.goal_options(goal)=={"max_gap_oct":0.5}
    k,p=E._goal_request(goal)
    assert "width_basis" not in p
    assert C.canon(refs.goal_ref(root,snap,obs,kind=k,params=p))==C.canon(goal)
    for params in ({**fields,"max_gap_oct":-1},{**fields,"width_basis":"invented"}):
        with pytest.raises(C.DIError):
            refs.goal_ref(root,snap,obs,kind="selection",params=params)
