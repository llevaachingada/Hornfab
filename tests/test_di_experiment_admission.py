"""S02 admission through the public DI handlers with a pure GRID fixture."""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from hornlab_search.config import load_config
from hornlab_search.design.space import DesignSpace
from hornlab_search.design_intelligence import contracts as C
from hornlab_search.design_intelligence import http, refs, service
from hornlab_search.explorer import experiment_setup

_EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
_GOAL = {"band_lo": 1000.0, "band_hi": 4000.0,
         "h_lo": 70.0, "h_hi": 100.0, "v_lo": 70.0, "v_hi": 100.0}


@pytest.fixture
def admission(tmp_path, monkeypatch):
    cfg_path = tmp_path / "runs/fixture/config.yaml"
    cfg_path.parent.mkdir(parents=True)
    raw = yaml.safe_load((_EXAMPLES / "typologies/grid_ellipse.yaml").read_text(encoding="utf-8"))
    raw.pop("brief_file")
    raw["brief"] = yaml.safe_load(
        (_EXAMPLES / "briefs/axi_90x90_1in.yaml").read_text(encoding="utf-8")
    )
    raw["seed_params"]["wall_thickness_mm"] = 3.0
    raw["bounds"]["wall_thickness_mm"] = {"lo": 3.0, "hi": 4.0}
    cfg_path.write_text(yaml.safe_dump(raw), encoding="utf-8")
    seed = DesignSpace.from_config(load_config(cfg_path)).seed
    run = "runs/fixture"
    key = f"{run}/designs/{seed.hash()}"
    design_dir = tmp_path / key
    design_dir.mkdir(parents=True)
    (design_dir / "design.json").write_text(json.dumps({"params": seed.params}), encoding="utf-8")
    row = {"key": key, "run": run, "tier": "screen", "family": seed.family,
           "design_hash": seed.hash(), "method": "search_cma",
           "metrics_sha256": "fixture-metrics", "physical_id": "fixture-physical"}
    snap = SimpleNamespace(generation="fixture-generation", meta={"content_identity": "fixture-content"},
                           obs=[row], by_key={key: 0}, curve=lambda _index: None)
    monkeypatch.setattr(http, "_snapshot", lambda _root, _body: snap)
    monkeypatch.setattr(experiment_setup, "_publish", lambda *_args: pytest.fail("fixture attempted publication"))

    knob = {"name": "L_mm", "parent": 180.0, "span": [120.0, 220.0]}
    finding = {"id": "finding", "code": "COV_V_NARROW", "plane": "v", "band_hz": [1000.0, 4000.0]}

    def recommendations(_snap, _root, obs, goal, **_kwargs):
        # Only the recommendation/evidence is supplied. Admission regenerates
        # the actual plan and materializes geometry and YAML through normal handlers.
        name = knob["name"]
        operator = {"id": f"knob:{name}", "version": "op-v1", "knob": name,
                    "parent_value": knob["parent"], "source_span": knob["span"]}
        investigation = {
            "id": f"investigation-{goal['digest']}", "addresses": [finding["id"]],
            "operator": operator,
            "feasibility": {"route": "exact_parent_refine",
                            "feasible_unit_step": {"minus": 0.5, "plus": 0.5}},
        }
        return {"diagnosis": {"observation": obs, "goal": goal, "findings": [finding]},
                "investigations": {"items": [investigation]}}

    monkeypatch.setattr(service, "improve", recommendations)
    ref = refs.observation_ref(snap, key)
    goal = refs.goal_ref(tmp_path, snap, ref, kind="explicit", params=_GOAL)
    request = {"gen": snap.generation, "key": key, "goal": {"kind": "explicit", **_GOAL},
               "inv": f"investigation-{goal['digest']}", "include_remesh_arm": False}

    def plan(doses, *, remesh=False):
        return http.post(tmp_path, ["plan"], {**request, "doses": doses, "include_remesh_arm": remesh})

    def check(draft):
        return http.post(tmp_path, ["experiment-check"],
                         {"gen": snap.generation, "key": key, "plan": draft})

    return SimpleNamespace(root=tmp_path, plan=plan, check=check, raw=raw, row=row,
                           cfg_path=cfg_path, snap=snap, knob=knob)


def test_public_check_preserves_control_and_held_config(admission):
    plan = admission.plan([-4.0, 4.0])
    result = admission.check(plan)
    assert result["plan_digest"] == plan["plan_digest"]
    assert result["plan"]["approval"]["granted"] is False
    assert result["ready_to_save"] is True
    assert [arm["role"] for arm in result["arms"]] == ["same_route_control", "treatment", "treatment"]
    assert result["arms"][0]["design_hash"] == admission.row["design_hash"]
    assert result["arms"][0]["params_change"] == {}
    assert len({arm["design_hash"] for arm in result["arms"]}) == 3
    for arm, depth in zip(result["arms"], (180.0, 176.0, 184.0)):
        raw = yaml.safe_load(arm["yaml"])
        assert raw["seed_params"] == {"L_mm": depth, "h_rm_mm": 120.0, "wall_thickness_mm": 3.0}
        for field in ("generator", "bounds", "mesh", "solve", "search", "target", "weights", "brief"):
            assert raw[field] == admission.raw[field]
        assert all(arm["checks"].values())
    assert not (admission.root / "examples/explorer").exists()


@pytest.mark.parametrize(("doses", "remesh", "message"), [
    ([4.0, 4.0], False, "same design identity"),
    ([4.0], True, "remesh-noise"),
])
def test_public_check_refuses_duplicate_geometry_and_unvalidated_remesh(admission, doses, remesh, message):
    with pytest.raises(C.DIError, match=message) as refused:
        admission.check(admission.plan(doses, remesh=remesh))
    assert refused.value.code == "unsupported_route"
    assert not (admission.root / "examples/explorer").exists()


def test_public_check_refuses_inert_and_outside_box_treatments(admission):
    with pytest.raises(C.DIError, match="feasible unit step") as outside:
        admission.plan([1000.0])
    assert outside.value.code == "bad_value"
    admission.knob.update(name="wall_thickness_mm", parent=3.0, span=[3.0, 4.0])
    with pytest.raises(C.DIError, match="inert_dose") as inert:
        admission.check(admission.plan([0.25]))
    assert inert.value.code == "unsupported_route"
    assert not (admission.root / "examples/explorer").exists()


def test_public_check_rejects_rehashed_parent_goal_and_operator_changes(admission):
    plan = admission.plan([4.0])

    edited = deepcopy(plan)
    edited["operator"]["id"] = "knob:wall_thickness_mm"
    with pytest.raises(C.DIError, match="different plan") as changed_operator:
        admission.check(C.make_plan(edited))
    assert changed_operator.value.code == "stale_plan"

    edited = deepcopy(plan)
    parent = refs.observation_ref(admission.snap, admission.row["key"])
    edited["goal"] = refs.goal_ref(admission.root, admission.snap, parent, kind="explicit",
                                  params={**_GOAL, "band_hi": 3500.0})
    with pytest.raises(C.DIError, match="current authority cannot reproduce") as changed_goal:
        admission.check(C.make_plan(edited))
    assert changed_goal.value.code == "stale_plan"

    admission.row["metrics_sha256"] = "different-source-metrics"
    with pytest.raises(C.DIError, match="pinned parent differs") as changed_parent:
        admission.check(plan)
    assert changed_parent.value.code == "stale_plan"
    assert not (admission.root / "examples/explorer").exists()


def _save(admission, plan, digest):
    return http.post(admission.root, ["experiment-save"], {
        "gen": admission.snap.generation, "key": admission.row["key"], "plan": plan,
        "approve_digest": digest})


def test_public_save_meshes_the_exact_arms_before_publishing(admission, monkeypatch):
    plan = admission.plan([-4.0, 4.0])
    checked = admission.check(plan)
    seen, published = [], []

    def run(argv, **kwargs):
        config = Path(argv[argv.index("--config") + 1])
        assert argv[-1] == "--dry-run" and "run" in argv
        seen.append(config.read_bytes().decode("utf-8"))
        assert load_config(config).name == config.stem
        return SimpleNamespace(returncode=0, stdout="dry-run OK: no solver was launched", stderr="")

    monkeypatch.setattr(experiment_setup.subprocess, "run", run)
    monkeypatch.setattr(experiment_setup, "_publish",
                        lambda _root, d: published.append(d) or {"manifest": "m", "files": []})
    with pytest.raises(C.DIError, match="approval digest"):
        _save(admission, plan, "wrong")
    assert not seen and not published
    result = _save(admission, plan, checked["approval_digest"])
    assert seen == [a["yaml"] for a in checked["arms"]]
    assert len(published) == 1 and len(result["mesh_dry_run"]) == 3


def test_public_save_refuses_a_failed_mesh_and_a_warned_arm(admission, monkeypatch):
    plan = admission.plan([4.0])
    digest = admission.check(plan)["approval_digest"]
    monkeypatch.setattr(experiment_setup.subprocess, "run", lambda *_a, **_k: SimpleNamespace(
        returncode=1, stdout="dry-run FAILED: seed cannot be meshed", stderr=""))
    with pytest.raises(C.DIError, match="cannot be meshed") as refused:
        _save(admission, plan, digest)
    assert refused.value.code == "mesh_failed"

    real = experiment_setup.GP.preview

    def warned(*args):
        out = real(*args)
        return out if args[-1] == 0 else {**out, "warnings": ["upstream_change_for_local_operator"]}

    monkeypatch.setattr(experiment_setup.GP, "preview", warned)
    monkeypatch.setattr(experiment_setup.subprocess, "run", lambda *_a, **_k: pytest.fail("meshed a preview-only arm"))
    checked = admission.check(plan)
    assert checked["ready_to_save"] is False
    with pytest.raises(C.DIError, match="not admitted runnable"):
        _save(admission, plan, checked["approval_digest"])


def test_plan_without_knob_doses_is_a_typed_refusal(admission, monkeypatch):
    plan = admission.plan([4.0])
    report = service.improve(admission.snap, admission.root, plan["parent"], plan["goal"])
    monkeypatch.setattr(service, "improve", lambda *_a, **_k: {
        **report, "investigations": {"items": []},
        "authority": {"status": "not_computed", "needed": True}})
    for attempt in (lambda: admission.plan([4.0]), lambda: admission.check(plan)):
        with pytest.raises(C.DIError, match="compute them") as refused:
            attempt()
        assert refused.value.code == "authority_not_computed"


def test_authority_route_computes_only_for_a_pinned_horn(admission, monkeypatch):
    from hornlab_search.design_intelligence import operators
    calls = []
    monkeypatch.setattr(operators, "compute_authority",
                        lambda *_a: calls.append(1) or {"knobs": {"L_mm": {"status": "active"}}})
    body = {"gen": admission.snap.generation, "key": admission.row["key"]}
    for bad in ({"key": body["key"]}, {**body, "gen": ""}, {**body, "extra": 1}):
        with pytest.raises(C.DIError):
            http.post(admission.root, ["authority"], bad)
    assert not calls
    state = http.post(admission.root, ["authority"], body)
    assert state["status"] == "computed" and state["knobs"] == 1
    assert http.post(admission.root, ["authority"], body) == state and calls == [1]
    operators.clear_authority_cache()
