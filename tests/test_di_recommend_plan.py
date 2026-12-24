"""Agent A step 5/6 tests: ranked investigations (fake operators/precedents) and plans."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from hornlab_search.design_intelligence import contracts as C
from hornlab_search.design_intelligence import plan as P
from hornlab_search.design_intelligence import recommend as R
from hornlab_search.design_intelligence.diagnose import diagnose
from test_di_diagnose import (BAND, CORR_H, CORR_V, _goal, _obs_ref, _run, _v_all, _W, _N1,
                              _N2, _write_design, di_repo)

REPO = Path(__file__).resolve().parents[1]

_FEASIBLE = {"plus": 0.2, "minus": 0.15}


def _op(op_id, role, *, status="active", rms=40.0, doses=(-1.5, 1.5), route="exact_parent_refine",
        feasible=_FEASIBLE, hard=(None, None), parent=26.757, span=(20.0, 40.0), gate="pass"):
    return {"id": op_id, "version": "op-v1", "family": "FREEFORM", "knob": op_id.split(":", 1)[1],
            "unit": "deg", "role": role, "label": f"label {op_id}", "summary": "",
            "parent_value": parent, "doses": list(doses), "dose_basis": "target 3 mm RMS",
            "hard_lo": hard[0], "hard_hi": hard[1], "source_span": list(span),
            "authority": {"status": status, "rms_mm_per_unit": rms, "evaluated_at": "parent"},
            "feasibility": {"route": route, "parent_seed_gate": gate, "size_policy": "unknown",
                            "feasible_unit_step": feasible, "notes": []}}


def _summary(grades=(), directions=("toward_target",)):
    by_grade = {g: 0 for g in ("P1", "P2", "P3", "P4")}
    for g in grades:
        by_grade[g] = by_grade.get(g, 0) + 1
    by_dir = {"toward_target": 0, "away_from_target": 0, "mixed": 0, "inconclusive": 0,
              "not_measured": 0}
    for d in directions:
        by_dir[d] = by_dir.get(d, 0) + 1
    return {"n": sum(by_grade.values()), "by_grade": by_grade, "by_direction": by_dir,
            "index": {"status": "ok"}}


@pytest.fixture(scope="module")
def rec_repo(di_repo):
    """A diagnosis whose COV_V_NARROW finding has an evidence-bearing geometry mechanism
    (a fixture copy of KH-043 in the tmp root) so the geometry gate can pass."""
    root, snap = di_repo
    claim = root / "docs" / "knowledge" / "claims"
    claim.mkdir(parents=True, exist_ok=True)
    (claim / "kh-043_downstream_v_dose_trades_v_for_h.md").write_text(
        "---\nid: KH-043\nshort_title: fixture downstream V dose\nstatus: unreviewed\n"
        "kind: empirical_result\nstatement: >\n  Fixture copy: a downstream V window trades "
        "V for H on the directional parent body.\nscope:\n"
        "  families: [directional_parent_v4]\n  mounting: [free_standing_rolled_return]\n"
        "  band_hz: [4000.0, 16000.0]\ndoes_not_apply_when: {}\nevidence: []\n"
        "review: {by: fixture, on: 2026-12-03, level: not_independently_checked}\n"
        "code_anchors: []\nsupersedes: []\n---\n\n# KH-043 fixture copy\n", encoding="utf-8")
    ref = _obs_ref(snap, "runs/da/designs/a1aaaaaaaaaa")
    goal = _goal(BAND, CORR_H, CORR_V)
    return root, snap, diagnose(snap, root, ref, goal)


def test_verify_first_sorts_first_and_geometry_follows_the_key(rec_repo):
    root, snap, diag = rec_repo
    finding = [f for f in diag["findings"] if f["code"] == "COV_V_NARROW"][0]
    calls = []

    def operators_fn(snap_, root_, obs_ref_, roles):
        calls.append(list(roles))
        # op_a: conditional authority, no precedents; op_b: active authority, P2 precedents.
        # Grade ranks before authority, so op_b comes first.
        return [_op("knob:g_v_timing", "v_timing", status="conditional"),
                _op("knob:g_waist_depth_v", "waist_depth_v", status="active")]

    def precedents_fn(snap_, root_, obs_ref_, *, finding, operator_id):
        return _summary(["P2"] if operator_id == "knob:g_waist_depth_v" else [])

    inv = R.investigations(snap, root, diag, operators_fn=operators_fn,
                           precedents_fn=precedents_fn)
    assert calls and set(calls[0]) >= {"v_timing", "waist_depth_v"}
    items = inv["items"]
    assert items[0]["type"] == "verify_first"                 # screen tier + top-third finding
    geom = [i for i in items if i["type"] == "registered_knob"]
    assert len(geom) == 2
    assert geom[0]["operator"]["id"] == "knob:g_waist_depth_v"    # P2 precedents beat authority
    assert geom[0]["rank_key"] == {"evidence": geom[0]["rank_key"]["evidence"], "precedent": "P2",
                                   "authority": "active", "route": "exact_parent_refine",
                                   "contrary": geom[0]["rank_key"]["contrary"], "cost": 3}
    assert geom[1]["rank_key"]["authority"] == "conditional"
    for it in geom:
        assert it["actions"] == {"precedents": True, "preview": False, "plan": True,
                                 "draft": False}
        assert it["feasibility"]["route"] == "exact_parent_refine"
        assert it["cost_class"] == "screen_solves:3"
        assert it["expected"]["direction"] == "two_sided_test"
    assert finding["id"] in geom[0]["addresses"]


def test_knob_with_no_feasible_doses_does_not_offer_a_plan(rec_repo):
    root, snap, diag = rec_repo
    inv = R.investigations(
        snap, root, diag,
        operators_fn=lambda *_args: [_op("knob:g_v_timing", "v_timing", doses=())],
        precedents_fn=lambda *args, **kwargs: _summary([]),
    )
    item = next(i for i in inv["items"] if i["type"] == "registered_knob")
    assert item["operator"]["doses"] == []
    assert item["actions"]["precedents"] is True
    assert item["actions"]["plan"] is False


def test_authority_breaks_ties_when_grades_are_equal(rec_repo):
    root, snap, diag = rec_repo

    def operators_fn(snap_, root_, obs_ref_, roles):
        return [_op("knob:g_waist_depth_v", "waist_depth_v", status="conditional"),
                _op("knob:g_v_timing", "v_timing", status="active")]

    inv = R.investigations(snap, root, diag, operators_fn=operators_fn,
                           precedents_fn=lambda *a, **k: _summary([]))
    geom = [i for i in inv["items"] if i["type"] == "registered_knob"]
    assert geom[0]["rank_key"]["authority"] == "active"
    assert geom[0]["operator"]["id"] == "knob:g_v_timing"


def test_route_breaks_ties_when_grades_and_authority_are_equal(rec_repo):
    root, snap, diag = rec_repo

    def operators_fn(snap_, root_, obs_ref_, roles):
        return [_op("knob:g_waist_depth_v", "waist_depth_v", route="not_supported"),
                _op("knob:g_v_timing", "v_timing", route="exact_parent_refine")]

    inv = R.investigations(snap, root, diag, operators_fn=operators_fn,
                           precedents_fn=lambda *a, **k: _summary([]))
    geom = [i for i in inv["items"] if i["type"] == "registered_knob"]
    assert geom[0]["rank_key"]["route"] == "exact_parent_refine"
    assert geom[0]["operator"]["id"] == "knob:g_v_timing"


def test_weak_and_not_computed_operators_are_omitted_with_reasons(rec_repo):
    root, snap, diag = rec_repo

    def operators_fn(snap_, root_, obs_ref_, roles):
        return [_op("knob:g_weak", "v_timing", status="weak"),
                _op("knob:g_nocomp", "waist_depth_v", status="not_computed",
                    feasible=None, route="not_supported"),
                _op("knob:g_active", "v_timing", status="active")]

    inv = R.investigations(snap, root, diag, operators_fn=operators_fn,
                           precedents_fn=lambda *a, **k: _summary([]))
    omitted = {o["operator"]: o["reason"] for o in inv["omitted"]}
    assert set(omitted) == {"knob:g_weak", "knob:g_nocomp"}
    assert "weak" in omitted["knob:g_weak"] or "authority weak" in omitted["knob:g_weak"]
    ids = [i["operator"]["id"] for i in inv["items"] if i["type"] == "registered_knob"]
    assert ids == ["knob:g_active"]


def test_no_geometry_item_for_incomplete_findings_except_collect_data(rec_repo):
    root, snap, diag = rec_repo
    # a2's narrow V bin is isolated -> incomplete with missing=[isolated_bins]
    ref = _obs_ref(snap, "runs/da/designs/a2aaaaaaaaaa")
    goal = _goal(BAND, CORR_H, CORR_V)
    diag2 = diagnose(snap, root, ref, goal)
    f = [x for x in diag2["findings"] if x["code"] == "COV_V_NARROW"][0]
    assert f["status"] == "incomplete"
    inv = R.investigations(snap, root, diag2, operators_fn=lambda *a, **k: [],
                           precedents_fn=lambda *a, **k: _summary([]))
    types = [i["type"] for i in inv["items"]]
    assert "collect_data" in types
    assert "registered_knob" not in types
    cd = [i for i in inv["items"] if i["type"] == "collect_data"][0]
    assert "adjacent stored frequencies" in cd["why"]
    ripple = next(x for x in diag2["findings"] if x["code"] == "REZ_RIPPLE")
    assert ripple["status"] == "unsupported" and ripple["missing"]
    assert not any(ripple["id"] in i["addresses"] for i in inv["items"])     # a search grid is no reason to solve again


def test_no_supported_action_when_nothing_qualifies(rec_repo):
    root, snap, diag = rec_repo
    ref = _obs_ref(snap, "runs/da/designs/a1aaaaaaaaaa")
    goal = _goal(BAND, CORR_H, None)                      # non-CD goal: nothing observed
    diag2 = diagnose(snap, root, ref, goal)
    inv = R.investigations(snap, root, diag2, operators_fn=lambda *a, **k: [],
                           precedents_fn=lambda *a, **k: _summary([]))
    assert [i["type"] for i in inv["items"]] == ["no_supported_action"]
    assert inv["items"][0]["why"]


def test_verify_first_for_numerical_only_evidence(rec_repo):
    root, snap, diag = rec_repo
    # a7 is screen tier with no top-third observed finding; the numerical mechanism still has
    # KH-014 evidence only when the root carries claims - the tmp root does not, so craft the
    # condition directly: the only evidence-bearing mechanism is numerical (fake ops add nothing).
    ref = _obs_ref(snap, "runs/da/designs/a7aaaaaaaaaa")
    goal = _goal(BAND, CORR_H, (40.0, 190.0))
    diag2 = diagnose(snap, root, ref, goal)
    obs_codes = [f["code"] for f in diag2["findings"] if f["status"] == "observed"]
    if not obs_codes:
        pytest.fail("fixture expected an observed finding")
    inv = R.investigations(snap, root, diag2, operators_fn=lambda *a, **k: [],
                           precedents_fn=lambda *a, **k: _summary([]))
    assert [i["type"] for i in inv["items"]]  # typed, never empty


# --------------------------------------------------------------------------- plans

def _plan_item(diag):
    """A synthetic registered_knob investigation over the fixture diagnosis's narrow-V finding
    (recommend normally copies the real catalog's operator block; the fake here keeps the plan
    tests independent of the companion index)."""
    finding = [f for f in diag["findings"] if f["code"] == "COV_V_NARROW"][0]
    return C.make_investigation_item({
        "id": "", "type": "registered_knob", "addresses": [finding["id"]],
        "mechanism_ids": ["MECH_DOWNSTREAM_V_DOSE"],
        "operator": _op_for_plan(),
        "authority": {"status": "active", "rms_mm_per_unit": 40.0, "evaluated_at": "parent"},
        "feasibility": {"route": "exact_parent_refine", "parent_seed_gate": "pass",
                        "size_policy": "unknown", "feasible_unit_step": _FEASIBLE, "notes": []},
        "precedents": _summary(["P2"]),
        "expected": {"direction": "two_sided_test", "tradeoffs": ["KH-027 qualifies"]},
        "contrary_count": 1, "cost_class": "screen_solves:3",
        "rank_key": {"evidence": 1, "precedent": "P2", "authority": "active",
                     "route": "exact_parent_refine", "contrary": 1, "cost": 3},
        "why": "fixture item", "actions": {"precedents": True, "preview": False, "plan": True,
                                           "draft": False}})


def _op_for_plan():
    return _op("knob:g_v_timing", "v_timing", doses=(-1.5, 1.5), parent=26.757,
               span=(20.0, 40.0), feasible=_FEASIBLE)


def _plan_of(rec_repo, inv=None, **kw):
    root, snap, diag = rec_repo
    item = inv if inv is not None else _plan_item(diag)
    return P.build_plan(snap, root, diag, item, **kw)


def test_plan_digest_stable_and_created_utc_excluded(rec_repo):
    p1 = _plan_of(rec_repo)
    p2 = _plan_of(rec_repo)
    assert p1["plan_digest"] == p2["plan_digest"]
    stripped = {k: v for k, v in p1.items() if k not in ("digest", "created_utc", "id",
                                                        "plan_digest")}
    assert C.digest(stripped) == p1["plan_digest"]
    # dict-order insensitivity of the digest
    shuffled = {k: stripped[k] for k in reversed(list(stripped))}
    assert C.digest(shuffled) == p1["plan_digest"]
    assert p1["approval"] == {"required": "owner", "granted": False}
    assert p1["launch"] == "never_from_this_object"
    assert p1["status"] == "draft_unapproved"


def test_plan_arms_held_constant_measurement_and_acceptance(rec_repo):
    plan = _plan_of(rec_repo)
    roles = [a["role"] for a in plan["arms"]]
    assert roles[:2] == ["baseline_stored", "same_route_control"]
    assert roles.count("treatment") == 2
    assert "remesh_noise" in roles
    for arm in plan["arms"]:
        if arm["role"] == "treatment":
            assert arm["design_hash"] == "unknown_until_DI4"
            assert arm["params_change"]["g_v_timing"] == pytest.approx(26.757 + arm["dose"])
            assert arm["dose"] in (-1.5, 1.5)
        if arm["role"] == "baseline_stored":
            assert arm["solve"] is False
        if arm["role"] == "same_route_control":
            assert arm["solve"] == "only_if_route_differs"
    assert plan["held_constant"] == ["source", "mounting", "mesh policy", "frequency grid",
                                     "brief", "objective_version", "observation_distance",
                                     "solver_sha"]
    prim = plan["measurement"]["primary"]
    assert prim["metric"] == "main_lobe_v_deg" and prim["unit"] == "deg"
    metrics = {a["metric"] for a in plan["measurement"]["adverse"]}
    assert "main_lobe_h_deg" in metrics
    root, snap, diag = rec_repo
    curve = snap.curve(snap.by_key["runs/da/designs/a1aaaaaaaaaa"])
    if curve.get("re_z_throat") is not None:
        assert "load_deficit" in metrics          # lowest octave of the goal band, Re(z) exists
    else:
        assert "load_deficit" not in metrics      # a1 stores no impedance: typed, never guessed
    assert {"outside_peak_h_db", "outside_peak_v_db"} <= metrics
    assert plan["acceptance"]["margin"].startswith("max(2 x noise_floor, 1.0 deg)")
    assert plan["acceptance"]["noise_floor"] is None
    assert plan["acceptance"]["noise_floor_source"] == "remesh_noise arm"
    assert plan["fidelity"] == {"screen": "all arms",
                                "verify": "control + the arm that moves most, separate approval"}
    assert plan["route"] == {"mode": "exact_parent_refine", "supported": True, "gap": None}
    assert plan["budget"]["solves"] == 3
    assert plan["provenance"]["code"] == {"rulebook": "di-rules-v1", "package_git_sha": None,
                                          "note": "git is never called on the DI path"}
    assert plan["hypothesis"]["predicted_direction"] == "unknown_sign"
    assert "stop after the arms" in plan["hypothesis"]["stopping_rule"]


def test_plan_doses_inside_feasible_steps_and_hard_limits(rec_repo):
    plan = _plan_of(rec_repo, doses=[0.5, -0.4])
    doses = [a["dose"] for a in plan["arms"] if a["role"] == "treatment"]
    assert doses == [0.5, -0.4]
    with pytest.raises(C.DIError) as e:
        _plan_of(rec_repo, doses=[5.0])          # unit step 0.25 > plus 0.2
    assert e.value.code == "bad_value"
    with pytest.raises(C.DIError) as e2:
        _plan_of(rec_repo, doses=[-4.0])         # unit step 0.2 > minus 0.15
    assert e2.value.code == "bad_value"
    with pytest.raises(C.DIError) as e3:
        _plan_of(rec_repo, doses=[13.5])         # leaves the run's own parameter box
    assert e3.value.code == "bad_value"
    # hard limits: rebuild the plan item with a bounded operator
    root, snap, diag = rec_repo
    item = _plan_item(diag)
    item = dict(item)
    item["operator"] = _op("knob:g_v_timing", "v_timing", doses=(-1.5, 1.5), parent=26.757,
                           span=(20.0, 40.0), feasible=_FEASIBLE, hard=(20.0, 30.0))
    item["operator"]["hard_lo"], item["operator"]["hard_hi"] = 20.0, 30.0
    with pytest.raises(C.DIError) as e4:
        P.build_plan(snap, root, diag, item, doses=[4.0])   # 26.757 + 4 > 30
    assert e4.value.code == "bad_value"
    # no feasible step recorded -> caller doses refused, the operator's own remain usable
    item2 = dict(_plan_item(diag))
    item2["operator"] = _op("knob:g_v_timing", "v_timing", feasible=None)
    item2["feasibility"] = dict(item2["feasibility"])
    item2["feasibility"]["feasible_unit_step"] = None   # the companion index holds the step
    with pytest.raises(C.DIError) as e5:
        P.build_plan(snap, root, diag, item2, doses=[1.0])
    assert e5.value.code == "bad_value"
    plan2 = P.build_plan(snap, root, diag, item2)
    assert [a["dose"] for a in plan2["arms"] if a["role"] == "treatment"] == [-1.5, 1.5]


def test_plan_remesh_arm_optional_and_budget_timing(rec_repo):
    plan = _plan_of(rec_repo, include_remesh_arm=False)
    assert "remesh_noise" not in [a["role"] for a in plan["arms"]]
    assert plan["acceptance"]["noise_floor_source"] == "unknown"
    assert plan["budget"]["solves"] == 2
    assert plan["budget"]["gpu_minutes_estimate"] is None
    assert plan["budget"]["basis"] == "unknown: no timing record found"
    # with a timing record the budget uses the median screen solve seconds of the run
    root, snap, diag = rec_repo
    nd = root / "runs/da/search.ndjson"
    rows = [json.loads(x) for x in nd.read_text(encoding="utf-8").splitlines() if x.strip()]
    rows.append({"design_hash": "timingrow", "ok": True, "seconds": {"solve": 8.0, "mesh": 1.0}})
    rows.append({"design_hash": "timingrow2", "ok": True, "seconds": {"solve": 4.0}})
    nd.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    plan2 = _plan_of(rec_repo)
    assert plan2["budget"]["solves"] == 3
    assert plan2["budget"]["gpu_minutes_estimate"] == pytest.approx(6.0 * 3 / 60.0)
    assert "median screen solve 6.000 s across 2 rows" in plan2["budget"]["basis"]


def test_plan_markdown_contains_every_arm(rec_repo):
    plan = _plan_of(rec_repo)
    md = P.to_markdown(plan)
    for arm in plan["arms"]:
        assert arm["role"] in md
    for key in ("Hypothesis", "Acceptance", "Unknowns", "Provenance", "stopping rule"):
        assert key in md


def test_plan_refuses_operatorless_investigations(rec_repo):
    root, snap, diag = rec_repo
    inv = R.investigations(snap, root, diag, operators_fn=lambda *a, **k: [],
                           precedents_fn=lambda *a, **k: _summary([]))
    vf = [i for i in inv["items"] if i["type"] == "verify_first"][0]
    with pytest.raises(C.DIError) as e:
        P.build_plan(snap, root, diag, vf)
    assert e.value.code == "bad_value"


def test_to_s8_spec_shape_and_none_for_knob_plans(rec_repo):
    plan = _plan_of(rec_repo)
    assert P.to_s8_spec(plan) is None
    root, snap, diag = rec_repo
    item = dict(_plan_item(diag))
    item["type"] = "two_parent_hybrid"
    item["operator"] = {"id": "s8:parenta+parentb", "version": "op-v1", "family": "FREEFORM",
                        "knob": None, "unit": None, "role": "scale", "parent_value": None,
                        "doses": [], "dose_basis": None, "hard_lo": None, "hard_hi": None,
                        "source_span": None}
    item["feasibility"] = {"route": "s8_hybrid_card", "parent_seed_gate": None,
                           "size_policy": "unknown", "feasible_unit_step": None, "notes": []}
    plan2 = P.build_plan(snap, root, diag, item)
    spec = P.to_s8_spec(plan2)
    assert spec is not None
    assert set(spec) >= {"parents", "identity", "expected_band_hz", "trade_off", "unknowns",
                         "features", "constraints", "experiments"}
    assert [e["role"] for e in spec["experiments"]] == [
        "parent_a", "parent_b", "combination", "ablate_a", "ablate_b", "broad_control"]
    assert all(e["config"] is None for e in spec["experiments"])
    assert spec["expected_band_hz"] == list(plan2["measurement"]["primary"]["band_hz"])
