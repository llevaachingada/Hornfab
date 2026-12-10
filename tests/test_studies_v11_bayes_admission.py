"""v11 "let the model propose" admission from a horn (build-lane work package C).

CPU only, no solve.  Two real v11 tasks from **different generator families**
(``beak_v1`` and ``klangfilm_lame_hv_core``) of the ``cd_pm5const_2026-11-25`` campaign, both
with a standard size5 brief and >=100 compatible solves, are driven from the Explorer horn page
through the study chain on a synthetic cohort.  Tracked configs/briefs are real; the dataset is a
fixture written under ``tmp_path`` and never the live ``dataset/``.

Frozen acceptance (handoff 2026-12-09 C):

1. two v11 horns from different families pass cohort, study, analysis and the proposal data
   gate.  **Package/dry-run are blocked by a real gate** -- a generated-rows family without a
   registered BO closed-surface provider cannot build a candidate pool, so no candidate can be
   bound.  ``test_v11_package_is_blocked_by_the_real_candidate_pool_gate`` records the exact
   refusal instead of faking a pool; closing it is ``bo/`` work and outside this package.
2. a task with 99 solves is still refused.
3. a mixed-brief cohort is still refused.
4. an oversize brief is still refused.
5. v4/v7 admission is unchanged (``tests/test_studies_production_versions.py``, unmodified).
"""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import yaml

from conftest import make_fake_response

from hornlab_search.bo import policy as policy_mod
from hornlab_search.config import load_config
from hornlab_search.design.generated import brief_hash
from hornlab_search.design.space import DesignSpace
from hornlab_search.explorer import launchpad as LP
from hornlab_search.metrics.compute import compute_metrics
from hornlab_search.objective import replay
from hornlab_search.search import campaign_size_policy as SP
from hornlab_search.search.rundir import write_config_snapshot
from hornlab_search.studies import builders, production
from hornlab_search.studies.package import prepare_run_package
from hornlab_search.studies.schema import Unavailable
from hornlab_search.studies.service import StudyService

#: Two v11 tasks of one campaign whose generator row families differ.
TASKS = {
    "iwar_beak_pm5": {
        "name": builders.IWAR_BEAK_PM5_TASK_NAME,
        "config": builders.IWAR_BEAK_PM5_CONFIG,
        "brief": builders.PM5CONST_BRIEF,
        "rows": "beak_v1",
    },
    "klangfilm_pm5": {
        "name": builders.KLANGFILM_PM5_TASK_NAME,
        "config": builders.KLANGFILM_PM5_CONFIG,
        "brief": builders.PM5CONST_BRIEF,
        "rows": "klangfilm_lame_hv_core",
    },
}
COHORT_ROWS = 100          # the owner's Bayes data minimum (launchpad.BAYES_MIN_ROWS)
REPLAY_ROWS = 30           # >= the v11 selector's n_min (max(16, 2*(d+1))) for these spaces


def _arrays_and_brief(config_path: Path, *, tilt_db: float = 0.0):
    brief = replay.brief_from_config(config_path)
    response = make_fake_response()
    if tilt_db:
        # A per-row pattern tilt: identical rows would make the training response exactly flat,
        # which the real model refuses (flat_training_response) before the pool gate.  The tilt
        # is a fixture device, not a claim about a horn.
        response = dataclasses.replace(
            response,
            spl_h_db=response.spl_h_db + tilt_db * (response.h_angles_deg / 90.0),
            spl_v_db=response.spl_v_db - 0.5 * tilt_db * (response.v_angles_deg / 90.0),
        )
    metrics = compute_metrics(response, brief.target)
    arrays = replay._arrays_from_response(response)
    arrays.update({k: np.asarray(getattr(metrics, k)) for k in
                   ("bw_h_deg", "bw_v_deg", "di_db", "ripple_h_db", "ripple_v_db",
                    "on_axis_db")})
    return brief, arrays


def _write_dataset(dataset: Path, config_path: Path, *, rows: int, replay_rows: int):
    """A compatible cohort: ``replay_rows`` records carry their durable recipe + arrays.

    The remaining rows agree on config/version/backend/fidelity (so the Explorer's
    ``study_cohort.available`` counts them) but are refused at strict intake because an older
    record has no ``provenance.generator`` proof; they are never silently encoded or replayed.
    ``mesh_hash``/``solve_hash`` are the *spec* hashes of one task (constant across its records),
    exactly as production writes them.
    """
    cfg = load_config(config_path)
    space = DesignSpace.from_config(cfg)
    brief, base_arrays = _arrays_and_brief(config_path)
    n_keys = len(space.keys())
    designs = [space.denormalize(np.full(n_keys, 0.42 + 0.16 * (i / (replay_rows - 1))))
               for i in range(replay_rows)]
    recipes = [space.provenance(design) for design in designs]
    assert all(recipe is not None for recipe in recipes), "generator recipe missing"
    bh = brief_hash(cfg.brief)
    (dataset / "shard-0000").mkdir(parents=True, exist_ok=True)
    lines = []
    for i in range(rows):
        replayable = i < replay_rows
        design = designs[i] if replayable else designs[(i - replay_rows) % replay_rows]
        provenance = {"config": cfg.name, "brief": brief.name, "brief_hash": bh}
        if replayable:
            provenance["generator"] = recipes[i]
        meta = {
            "ok": True,
            "design_hash": design.hash(),
            "mesh_hash": "mesh-spec",
            "solve_hash": "solve-spec",
            "objective_version": cfg.objective_version,
            "objective": 1.0 + 0.01 * i if replayable else 20.0 + 0.01 * i,
            "terms": {},
            "metrics_scalars": {},
            "target": dataclasses.asdict(brief.target),
            "config_name": cfg.name,
            "run_id": "run",
            "family": design.family,
            "params": design.params,
            "provenance": provenance,
            "solve": {"mode": "screen", "backend": cfg.solve.backend,
                      "freqs_hz": [float(f) for f in base_arrays["freqs_hz"]]},
            "lib_shas": {"hornlab_beat_bem": "a", "hornlab_mesher": "m",
                         "hornlab_plots": "p", "hornlab_search": "s"},
        }
        lines.append(json.dumps(meta) + "\n")
        if replayable:
            _, row_arrays = _arrays_and_brief(config_path, tilt_db=0.2 * i)
            np.savez(dataset / "shard-0000" / f"rec-{i:04d}.npz", **row_arrays)
    dataset.mkdir(parents=True, exist_ok=True)
    (dataset / "shard-0000.jsonl").write_text("".join(lines), encoding="utf-8")


def _fixture(root: Path, config_path: Path, *, rows: int = COHORT_ROWS,
             replay_rows: int = REPLAY_ROWS):
    """One Explorer horn (run snapshot + saved design + its task cohort) under ``root``."""
    _write_dataset(root / "dataset", config_path, rows=rows, replay_rows=replay_rows)
    cfg = load_config(config_path)
    space = DesignSpace.from_config(cfg)
    design = space.denormalize(np.full(len(space.keys()), 0.42))
    recipe = space.provenance(design)
    run = root / "runs" / "rl"
    (run / "designs" / design.hash()).mkdir(parents=True)
    write_config_snapshot(run, cfg)
    (run / "designs" / design.hash() / "design.json").write_text(json.dumps({
        "design_hash": design.hash(), "family": design.family,
        "params": design.params, "generator": recipe}), encoding="utf-8")
    key = f"runs/rl/designs/{design.hash()}"
    snap = SimpleNamespace(by_key={key: 0},
                           obs=[{"key": key, "design_hash": design.hash(),
                                 "family": design.family}],
                           generation="fixture")
    return snap, key


def _study_chain(root: Path, task: dict) -> dict:
    """Horn page -> saved setup -> cohort -> snapshot/training/analysis; returns the handles."""
    snap, key = _fixture(root, task["config"])
    draft = LP.build_draft(root, snap, key, goal="bayes", policy="scalar")
    checks = {c["id"]: c for c in draft["checks"]}
    assert draft["ok"], [(cid, c["message"]) for cid, c in checks.items() if not c["ok"]]
    saved = LP.save_draft(root, snap, key, goal="bayes", policy="scalar",
                          draft_sha256=draft["yaml_sha256"])
    spec = LP.study_spec(root, saved["saved"], policy="scalar")
    spec["source"] = LP.study_data(root, saved["saved"])
    service = StudyService(root / "registry")
    sid = service.create_study(spec, "create")["id"]
    snapshot = builders.freeze_snapshot(service, sid, root=root, spec=spec)
    assert snapshot["status"] == "ok"
    training = builders.build_training(service, sid, root=root, spec=spec)
    assert training["status"] == "ok" and training["n"] == REPLAY_ROWS
    analysis = builders.build_analysis(service, sid, root=root, spec=spec)
    assert analysis["status"] == "ok"
    return {"snap": snap, "key": key, "draft": draft, "checks": checks, "saved": saved,
            "spec": spec, "service": service, "sid": sid, "training": training}


def test_two_v11_families_pass_admission_cohort_and_the_study_chain(tmp_path):
    """Acceptance 1 (admission .. proposal data gate) on two different generator families."""
    families = set()
    for slug, task in TASKS.items():
        cfg = load_config(task["config"])
        assert cfg.objective_version == 11
        assert (cfg.raw.get("generator") or {}).get("rows", {}).get("type") == task["rows"]
        families.add(task["rows"])
        assert builders.registered_task_for(
            11, str(task["config"]), str(task["brief"])) == builders._TASK_REGISTRY[task["name"]]
        assert production.objective_admission(
            cfg, {"config": str(task["config"]), "brief": str(task["brief"])}) is None

        root = tmp_path / slug
        handle = _study_chain(root, task)
        assert handle["checks"]["bayes_data"]["message"].startswith(f"{COHORT_ROWS} solves")
        assert handle["checks"]["size_policy"]["ok"] is True
        # The saved setup is a re-serialised copy of the ORIGINAL task: the derived identity
        # must admit it, while an unregistered task stays refused (tested elsewhere).
        draft_path = root / "runs/explorer/drafts" / f"{handle['draft']['name']}.yaml"
        brief_path = draft_path.with_name(f"{handle['draft']['name']}.brief.yaml")
        match = builders.registered_task_match(11, str(draft_path), str(brief_path))
        assert match is not None and match["basis"] == "derived_task_identity"

        cohort = json.loads(Path(handle["spec"]["source"]["scores_json"]).read_text(
            encoding="utf-8"))
        assert cohort["brief"]["objective_version"] == 11
        assert cohort["counts"].get("exact_complete", 0) == REPLAY_ROWS
        manifest = json.loads(handle["service"].store.read_artifact(
            handle["training"]["training_manifest"]["sha256"]))
        assert manifest["task"]["objective_version"] == 11
        assert manifest["metric_identity"]["schema"] == "bo-physical-metric-v11/1"

        # The proposal data gate passes for v11; the only remaining refusal is engine/pool
        # capability, never a scoring/identity disagreement.
        capability = policy_mod.capability_status(
            "scalar", training_set=production._training(handle["service"], handle["sid"]))
        assert capability["data_status"] == "ok"
        assert capability["status"] in {"ok", "capability_missing"}
        if capability["status"] != "ok":
            assert capability["engine_reason"] == "capability_missing"
        proposal = builders.build_proposal(handle["service"], handle["sid"], root=root,
                                           spec=handle["spec"], policy="scalar")
        # Engine-present (CI) returns the typed pool refusal as ``unavailable``; engine-absent
        # returns ``capability_missing``. Both are the same real gate, never a proposal.
        assert proposal["status"] in {"ok", "capability_missing", "pool_exhausted", "unavailable"}
        if proposal["status"] == "capability_missing":
            assert proposal["reason"] in {"capability_missing", "legal_pool_required"}
        elif proposal["status"] == "pool_exhausted":
            assert proposal["reason"] == "pool_exhausted"
        elif proposal["status"] == "unavailable":
            assert proposal["reason"] in {"legal_pool_required", "pool_exhausted"}
    assert len(families) == 2


def test_v11_package_is_blocked_by_the_real_candidate_pool_gate(tmp_path):
    """Record (do not fake away) the real gate that stops package/dry-run for these families.

    ``builders._load_pool`` refuses a generated-rows family with no registered BO closed-surface
    provider, so the pool artifact is unavailable; an exploration-mode scalar study may not bind
    a candidate policy without it and ``prepare_run_package`` refuses the typed proposal.  This is
    a ``bo/`` capability gap, not a registration gap: the test asserts the exact refusal.
    """
    task = TASKS["klangfilm_pm5"]
    root = tmp_path / "blocked"
    handle = _study_chain(root, task)
    with pytest.raises(Unavailable, match="no BO surface capability"):
        builders._load_pool(None, {}, task["config"], root=root, seed=0)
    proposal = builders.build_proposal(handle["service"], handle["sid"], root=root,
                                       spec=handle["spec"], policy="scalar")
    assert proposal["status"] in {"capability_missing", "pool_exhausted", "unavailable"}
    if proposal["status"] == "unavailable":
        assert proposal["reason"] in {"legal_pool_required", "pool_exhausted"}
    with pytest.raises(Unavailable, match="proposal artifact is"):
        prepare_run_package(handle["service"], handle["sid"], lane="cpu",
                            deadline="2099-01-01T00:00:00Z", idempotency_key="blocked")


def test_task_with_99_compatible_solves_is_still_refused(tmp_path):
    """Acceptance 2: one solve short of the owner's 100-row minimum is refused."""
    task = TASKS["klangfilm_pm5"]
    root = tmp_path / "short"
    snap, key = _fixture(root, task["config"], rows=99, replay_rows=24)
    draft = LP.build_draft(root, snap, key, goal="bayes", policy="scalar")
    checks = {c["id"]: c for c in draft["checks"]}
    assert checks["bayes_data"]["ok"] is False
    assert "only 99 solves" in checks["bayes_data"]["message"]
    assert "at least 100" in checks["bayes_data"]["message"]
    eligibility = LP.bayes_eligibility(
        root, root / "runs/explorer/drafts" / f"{draft['name']}.yaml",
        load_config(root / "runs/explorer/drafts" / f"{draft['name']}.yaml"),
        root / "runs/explorer/drafts" / f"{draft['name']}.brief.yaml")
    assert eligibility["measured"] == 99 and eligibility["threshold"] == 100
    assert eligibility["ok"] is False
    assert draft["ok"] is False
    with pytest.raises(LP.LaunchpadError, match="not saved"):
        LP.save_draft(root, snap, key, goal="bayes", policy="scalar")


def test_mixed_brief_cohort_is_still_refused(tmp_path):
    """Acceptance 3: a cohort whose catalog rows disagree on the brief is refused."""
    task = TASKS["klangfilm_pm5"]
    root = tmp_path / "mixed"
    handle = _study_chain(root, task)
    source = handle["spec"]["source"]
    catalog = Path(source["catalog_csv"])
    lines = catalog.read_text(encoding="utf-8").splitlines()
    header, rows = lines[0], lines[1:]
    index = header.split(",").index("brief_hash")
    fields = rows[0].split(",")
    fields[index] = "0" * 12
    rows[0] = ",".join(fields)
    mixed = catalog.with_name("catalog-mixed.csv")
    mixed.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    spec = dict(handle["spec"])
    spec["source"] = dict(source, catalog_csv=str(mixed))
    service = StudyService(root / "registry-mixed")
    sid = service.create_study(spec, "create")["id"]
    assert builders.freeze_snapshot(service, sid, root=root, spec=spec)["status"] == "ok"
    with pytest.raises(Unavailable, match="incompatible_cohort"):
        builders.build_training(service, sid, root=root, spec=spec)


def test_oversize_brief_is_still_refused(tmp_path):
    """Acceptance 4: a v11 brief that is not the size5 baseline is refused on the horn page."""
    cfg = load_config(TASKS["klangfilm_pm5"]["config"])
    raw = json.loads(json.dumps(cfg.raw, default=str))
    raw["brief"]["envelope"]["max_utilization"] = 1.15     # not the owner's 1.30 baseline
    root = tmp_path / "oversize"
    (root / "dataset").mkdir(parents=True)
    run = root / "runs" / "rl"
    run.mkdir(parents=True)
    (run / "config.yaml").write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    space = DesignSpace.from_config(cfg)
    design = space.denormalize(np.full(len(space.keys()), 0.42))
    design_dir = run / "designs" / design.hash()
    design_dir.mkdir(parents=True)
    (design_dir / "design.json").write_text(json.dumps({
        "design_hash": design.hash(), "family": design.family,
        "params": design.params, "generator": space.provenance(design)}), encoding="utf-8")
    key = f"runs/rl/designs/{design.hash()}"
    snap = SimpleNamespace(by_key={key: 0}, obs=[{"key": key, "design_hash": design.hash()}],
                           generation="fixture")
    with pytest.raises(Exception):
        SP.require_new_campaign(load_config(run / "config.yaml"), optimizer="scalar")
    draft = LP.build_draft(root, snap, key, goal="bayes", policy="scalar")
    checks = {c["id"]: c for c in draft["checks"]}
    assert checks["size_policy"]["ok"] is False
    assert "predates the current size rules" in checks["size_policy"]["message"]
    assert draft["ok"] is False
    with pytest.raises(LP.LaunchpadError, match="not saved"):
        LP.save_draft(root, snap, key, goal="bayes", policy="scalar")


def test_task_identity_keeps_the_space_and_drops_only_start_and_treatment(tmp_path):
    """Owner 2026-12-09: start coordinates and optimizer treatment are not identity; fixed
    values, parameter links and every other change to the feasible space are.

    The previous Klangfilm case changed a *fixed* parameter (``search: false``, lo == hi), which
    is not a different starting point.  These cases are nondegenerate: an active coordinate moves
    inside its own range; a fixed value is pinned and then changed; a link is added and then its
    scale is changed.
    """
    cfg = load_config(builders.KLANGFILM_PM5_CONFIG)
    raw = json.loads(json.dumps(cfg.raw, default=str))

    def ident(name, payload):
        path = tmp_path / f"{name}.yaml"
        path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
        return builders._task_identity_hash(path)

    base = ident("base", raw)
    active = next(k for k, b in raw["bounds"].items()
                  if b.get("search", True) is not False and k in raw["seed_params"]
                  and float(b["hi"]) > float(b["lo"]))
    lo, hi = float(raw["bounds"][active]["lo"]), float(raw["bounds"][active]["hi"])

    # 1. a different start along an ACTIVE coordinate (inside its own range) is the same task
    start = json.loads(json.dumps(raw))
    start["seed_params"][active] = lo + 0.5 * (hi - lo)
    assert ident("start", start) == base

    # 2. optimizer treatment alone (budget, RNG seed) is not the task
    treat = json.loads(json.dumps(raw))
    treat["search"]["budget"] = int(treat["search"]["budget"]) + 25
    treat["search"]["seed"] = int(treat["search"]["seed"]) + 7
    assert ident("treatment", treat) == base

    # 3. a fixed parameter's value is part of the feasible space
    pin = lo + 0.25 * (hi - lo)
    fixed_a = json.loads(json.dumps(raw))
    fixed_a["bounds"][active] = {"lo": pin, "hi": pin, "search": False}
    fixed_a["seed_params"][active] = pin
    pin2 = lo + 0.75 * (hi - lo)
    fixed_b = json.loads(json.dumps(fixed_a))
    fixed_b["bounds"][active] = {"lo": pin2, "hi": pin2, "search": False}
    fixed_b["seed_params"][active] = pin2
    ha = ident("fixed_a", fixed_a)
    hb = ident("fixed_b", fixed_b)
    assert ha != hb, "a different fixed parameter value must change the task"
    assert ha != base, "removing a searched coordinate must change the task"

    # 4. a parameter link changes the mapping into the feasible space
    parent = next(k for k, b in raw["bounds"].items()
                  if k != active and b.get("search", True) is not False)
    linked = json.loads(json.dumps(raw))
    linked["search"]["links"] = {active: {"from": parent}}
    hl = ident("linked", linked)
    assert hl != base, "a parameter link must change the task"
    linked2 = json.loads(json.dumps(linked))
    linked2["search"]["links"][active]["scale"] = 2.0
    assert ident("linked_scale", linked2) != hl, "a changed link must change the task"

    # 5. the brief and a bound change still change the task (the old boundary checks)
    brief = json.loads(json.dumps(raw))
    brief["brief"]["envelope"]["max_mouth_w_mm"] = 480.0
    assert ident("brief", brief) != base
    narrowed = json.loads(json.dumps(raw))
    narrowed["bounds"][active]["hi"] = lo + 0.9 * (hi - lo)
    assert ident("bounds", narrowed) != base
