"""WO-R5 (Rev 6.2, 2026-12-11): runtime resume/extension receipts, test only.

Four behaviours are exercised against the production ``search.cma`` / ``search.cma_me`` paths
with a tiny CPU fake: ``SyntheticBackend`` + the ``install_fakes`` mesher stub (plain CMA) and the
two-knob ``knob_eval`` / ``w1_knob_eval`` caching stand-ins (CMA-ME). No solver, no mesher, no
worker, no GPU; every artifact is written under ``tmp_path``.

(a) A kill after a partial strict generation resumes with the SAME config: the fake evaluator
    counts only the rows that never got an evaluation, the interrupted generation is proposed
    again with the same vectors, and ``generation`` is not double-advanced.
(b) Extending the strict budget 60 -> 160 through the supported resume path (an explicit cap
    increase recorded in ``extensions``) is compared with an uninterrupted 160-evaluation run.
    The first 160 evaluated candidate vectors are identical; the continuation then spends three
    extra evaluations because ``_strict_setup`` restores ``n_valid`` from ``boundary``, which by
    design excludes the interrupted generation's rows (``cma.py`` ``_strict_boundary`` /
    ``_strict_setup``). Receipt status for WO-R5 (b): FAIL/BLOCKED; the fallback in force is
    fixed-cap lineages run as new child segments (App. A.3).
(c) Changing a bound refuses the exact strict resume (``spec_sha changed``); the supported child
    lineage instead starts a NEW run with ``search.warm_start`` from the parent and records the
    ``warm_start`` block built from the parent's PHYSICAL knob values, clipped into the new box.
(d) CMA-ME W1 (``cma-me-archive-v4-w1``) and legacy (``cma-me-archive-v3``) runs cannot be resumed
    as each other: the descriptor pair selects the archive identity and the mismatch is refused
    before any evaluation.

The hard-kill artifact shape in (a) is the one an external ``taskkill /F /T`` leaves: the last
completed-told ``boundary`` with ``pending`` gone (same emulation as
``tests/test_cma_resume_real_checkpoint.py``).
"""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from hornlab_search.config import ConfigError, load_config
from hornlab_search.dataset.store import DatasetStore
from hornlab_search.design.space import DesignSpace
from hornlab_search.search import cma as cma_mod
from hornlab_search.search import cma_me as qd_mod
from hornlab_search.search import warmstart
from hornlab_search.search.evaluate import read_ndjson
from test_search_cma_me import knob_eval, qd_block, run_qd, two_knob_cfg
from test_search_cma_me_w1 import w1_knob_eval, w1_qd_block
from test_search_support import LIBS, SyntheticBackend, fast_cfg, install_fakes

STRICT = {"infeasible_penalty": "resample_strict",
          "error_policy": "retry_same_then_stop", "budget_counts": "valid"}


@pytest.fixture
def es_spy(monkeypatch):
    """Record every real pycma ``tell(X, F)`` (the vectors, not just the scores)."""
    rec = SimpleNamespace(instances=[])
    real = cma_mod.cma_lib.CMAEvolutionStrategy

    class Spy(real):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.tell_calls = []
            inner = self.tell

            def tell(X, F):
                self.tell_calls.append(([np.asarray(x, dtype=float).copy() for x in X],
                                        [float(v) for v in F]))
                return inner(X, F)

            self.tell = tell
            rec.instances.append(self)

    monkeypatch.setattr(cma_mod.cma_lib, "CMAEvolutionStrategy", Spy)
    return rec


def _run(cfg, rd, be, *, budget, resume=None, max_evals=None):
    return cma_mod.search(cfg, rd, "screen", resume=resume, backend=be, budget=budget,
                          store=DatasetStore(rd / "ds"), lib_shas=LIBS, max_evals=max_evals)


def _strict_json(rd):
    return json.loads((rd / "cma" / "strict_state.json").read_text(encoding="utf-8"))


def _hard_kill_shape(rd):
    """Rewrite the checkpoint to what an external kill leaves: boundary counters, no pending."""
    p = rd / "cma" / "strict_state.json"
    ss = json.loads(p.read_text(encoding="utf-8"))
    boundary = ss["boundary"]
    assert boundary is not None, "no told generation: nothing for a hard kill to preserve"
    for k in cma_mod.STRICT_COUNTER_KEYS:
        ss[k] = int(boundary.get(k, 0))
    ss["generation"] = int(boundary["generation"])
    ss["slot"] = int(boundary["slot"])
    ss["pending"] = None
    ss["stop_reason"] = ""
    p.write_text(json.dumps(ss), encoding="utf-8")


def _unit_vectors(cfg, rows) -> list[np.ndarray]:
    """The recorded candidate coordinates in the config's unit box, in ndjson order."""
    space = DesignSpace.from_config(cfg)
    keys = space.keys()
    return [np.asarray([space.bounds[k].to_unit(float(r["params"][k]))[0] for k in keys],
                       dtype=float) for r in rows]


# ------------------------------------------------------------------ (a) kill mid-generation

def test_kill_after_a_partial_generation_resumes_without_re_solving(
        smoke_cfg, tmp_path, monkeypatch, es_spy):
    """Seed + 2 told generations + 2 slots, then an external kill; the resume solves only the two
    rows that never got an evaluation and re-proposes the interrupted generation identically."""
    cfg = fast_cfg(smoke_cfg, popsize=4, max_attempts=13, **STRICT)
    rd = tmp_path / "killed"
    be1 = SyntheticBackend()
    install_fakes(monkeypatch, be1)
    _run(cfg, rd, be1, budget=1000, max_evals=11)
    st1 = _strict_json(rd)
    rows1 = read_ndjson(rd / "search.ndjson")
    assert be1.calls == len(rows1) == 11, "the fake evaluator solved exactly the 11 proposals"
    pending = json.loads(json.dumps(st1["pending"]))
    assert pending["generation"] == 2 and pending["evaluated"] == 2 and pending["slot"] == 2
    assert len(pending["originals"]) == 4 and len(pending["evaluated_vectors"]) == 2
    assert st1["boundary"]["generation"] == 2 and st1["boundary"]["told"] == 8

    _hard_kill_shape(rd)
    assert _strict_json(rd)["pending"] is None, "an external kill loses the in-process pending block"

    be2 = SyntheticBackend()
    install_fakes(monkeypatch, be2)
    _run(cfg, rd, be2, budget=1000, resume=rd, max_evals=13)
    st2 = _strict_json(rd)
    rows2 = read_ndjson(rd / "search.ndjson")

    # (a1) zero re-solves: only the two rows without an evaluation reach the backend.
    assert be2.calls == 2
    assert be2.designs == [r["design_hash"] for r in rows2[-2:]]
    assert all(h not in pending["design_hashes"] for h in be2.designs)
    assert [r["design_hash"] for r in rows2[:11]] == [r["design_hash"] for r in rows1], \
        "replaying the prefix appended no duplicate row"

    # (a2) identical pending vectors: the resumed ES's third tell is the interrupted generation.
    tells = es_spy.instances[-1].tell_calls
    assert len(tells) == 3, "two replayed generations + the one genuinely new tell"
    resumed_batch = tells[2][0]
    assert len(resumed_batch) == len(pending["originals"]) == 4
    for i, (got, want) in enumerate(zip(resumed_batch, pending["originals"])):
        assert np.array_equal(got, np.asarray(want, dtype=float)), \
            f"pending vector {i} differs on resume"

    # (a3) the generation counter advances exactly once.
    assert st2["told"] == 12 and st2["generation"] == 3
    assert st2["boundary"]["generation"] == st2["generation"] == 3
    assert st2["draws"] == 13


# ------------------------------------------------------------------ (b) budget extension

@pytest.fixture(scope="module")
def budget_extension(tmp_path_factory):
    """60 -> 160 strict-budget extension, plus the uninterrupted 160 reference (one set of runs)."""
    repo = Path(__file__).resolve().parents[1]
    smoke = load_config(repo / "examples" / "search_smoke.yaml")
    cfg = fast_cfg(smoke, popsize=4, max_attempts=180, **STRICT)   # plan A.5: budget 60, cap 180
    tmp = tmp_path_factory.mktemp("rev6-budget-extension")
    seg_rd, clean_rd = tmp / "segment", tmp / "clean"

    be1 = SyntheticBackend()
    mp = pytest.MonkeyPatch()
    try:
        install_fakes(mp, be1)
        _run(cfg, seg_rd, be1, budget=60)
    finally:
        mp.undo()
    st_seg = _strict_json(seg_rd)
    segment_rows = read_ndjson(seg_rd / "search.ndjson")

    be2 = SyntheticBackend()
    mp = pytest.MonkeyPatch()
    try:
        install_fakes(mp, be2)
        _run(cfg, seg_rd, be2, budget=160, resume=seg_rd)      # the supported extension path
    finally:
        mp.undo()
    st_resumed = _strict_json(seg_rd)

    be3 = SyntheticBackend()
    mp = pytest.MonkeyPatch()
    try:
        install_fakes(mp, be3)
        _run(cfg, clean_rd, be3, budget=160)
    finally:
        mp.undo()
    st_clean = _strict_json(clean_rd)

    return {
        "st_seg": st_seg, "st_resumed": st_resumed, "st_clean": st_clean,
        "segment_rows": segment_rows,
        "resumed_rows": read_ndjson(seg_rd / "search.ndjson"),
        "clean_rows": read_ndjson(clean_rd / "search.ndjson"),
        "resumed_vec": _unit_vectors(cfg, read_ndjson(seg_rd / "search.ndjson")),
        "clean_vec": _unit_vectors(cfg, read_ndjson(clean_rd / "search.ndjson")),
        "resume_calls": be2.calls,
    }


def test_budget_extension_records_the_supported_extension_and_replays_the_same_prefix(
        budget_extension):
    """The 60 -> 160 extension is explicit and the continuation reproduces the first 160
    candidate vectors of an uninterrupted 160-evaluation run."""
    ev = budget_extension
    st_seg, st_res = ev["st_seg"], ev["st_resumed"]
    assert st_seg["stop_reason"] == "budget" and st_seg["draws"] == 60
    assert st_seg["told"] == 56 and st_seg["generation"] == 14
    assert st_seg["pending"]["generation"] == 14 and st_seg["pending"]["evaluated"] == 3

    assert st_res["extensions"] == [{"cap": "budget", "from": 60, "to": 160}], \
        "an increased budget is the recorded supported extension, not a silent cap change"
    assert st_res["caps"]["budget"] == 160 and st_res["caps"]["draws"] == 180

    # The continuation replays the solved rows and solves only what the segment had not solved.
    assert ev["resume_calls"] == 103
    assert len(ev["resumed_rows"]) == len(ev["segment_rows"]) + ev["resume_calls"] == 163

    assert len(ev["clean_vec"]) == 160
    assert len(ev["resumed_vec"]) >= 160
    for i, (got, want) in enumerate(zip(ev["resumed_vec"][:160], ev["clean_vec"])):
        assert np.array_equal(got, want), f"candidate {i} differs from the uninterrupted 160 run"


def test_budget_extension_is_blocked_by_the_conservative_valid_undercount(budget_extension):
    """WO-R5 (b) receipt: the supported extension is recorded, but the sequence is not equal.

    App. A.3 WO-R5 (b) requires sequence equality; it is BLOCKED by the conservative under-count
    at hornlab_search/search/cma.py:872-883 (a budget-cut partial generation is not re-counted
    valid, so its 3 rows are re-solved). Receipt status: FAIL. Fallback in force: fixed-cap
    lineages run as new child segments.
    """
    ev = budget_extension
    st_res = ev["st_resumed"]
    assert st_res["extensions"] == [{"cap": "budget", "from": 60, "to": 160}], \
        "an increased budget is the recorded supported extension, not a silent cap change"
    assert st_res["caps"]["budget"] == 160

    resumed, clean = ev["resumed_vec"], ev["clean_vec"]
    assert len(clean) == 160
    for i, (got, want) in enumerate(zip(resumed[:160], clean)):
        assert np.array_equal(got, want), f"candidate {i} differs from the uninterrupted 160 run"

    # Measured facts of the blocker: the continuation solves three more designs than the
    # uninterrupted 160-evaluation run (its 3 partial-generation rows are re-solved) even though
    # the counted-valid budget lands on the same 160.
    assert len(resumed) == 163
    assert len(clean) == 160
    assert st_res["valid"] == 160
    assert len(resumed) - len(clean) == 3


# ------------------------------------------------------------------ (c) changed bounds + child

def test_changed_bounds_refuse_exact_resume_and_the_child_records_the_physical_warm_mean(
        smoke_cfg, tmp_path, monkeypatch, es_spy):
    """A bound change refuses the exact strict resume; a new child run warm-started from the
    parent records ``warm_start`` built from the parent's physical knobs, clipped into the new
    box, and the child ES mean is those physical values normalised in the child box."""
    cfg = fast_cfg(smoke_cfg, popsize=4, max_attempts=9, **STRICT)
    parent_rd = tmp_path / "parent"
    be1 = SyntheticBackend()
    install_fakes(monkeypatch, be1)
    _run(cfg, parent_rd, be1, budget=1000)
    parent_rows = read_ndjson(parent_rd / "search.ndjson")
    parent_json = json.loads((parent_rd / "run.json").read_text(encoding="utf-8"))
    best = min((r for r in parent_rows if r.get("ok")), key=lambda r: float(r["objective"]))

    # A changed PHYSICAL bound (a_deg hi 55 -> 40); same knobs, same brief/objective.
    bounds = {k: dict(v) for k, v in cfg.bounds_raw.items()}
    bounds["a_deg"]["hi"] = 40.0
    raw = json.loads(json.dumps(cfg.raw))
    raw["bounds"]["a_deg"]["hi"] = 40.0
    changed = dataclasses.replace(cfg, bounds_raw=bounds, raw=raw)

    # The supported child lineage: a NEW run that warm-starts from the parent.
    warm = {"from_runs": [str(parent_rd)], "sigma_from_spread": False}
    child = dataclasses.replace(
        changed, search=dataclasses.replace(changed.search, warm_start=warm))
    child_rd = tmp_path / "child"
    n_instances = len(es_spy.instances)
    be2 = SyntheticBackend()
    install_fakes(monkeypatch, be2)
    _run(child, child_rd, be2, budget=4)
    assert be2.calls == 4
    assert len(es_spy.instances) == n_instances + 1, "the child built its own ES"
    child_es = es_spy.instances[n_instances]

    rj = json.loads((child_rd / "run.json").read_text(encoding="utf-8"))
    rec = rj["warm_start"]
    assert rec["from_runs"] == [str(parent_rd)]
    assert rec["mean_design_hash"] == best["design_hash"]
    assert rec["mean_objective"] == float(best["objective"])
    assert rec["sources"][0]["config_sha"] == parent_json["config_sha"]
    assert rec["sigma0"] == float(changed.search.sigma0)
    assert rec["sigma_from_spread"] is None

    # The recorded block IS the production record over the parent's PHYSICAL params.
    child_space = DesignSpace.from_config(child)
    design, unit_record = warmstart.mean_and_sigma(child, child_space)
    assert unit_record == rec
    keys = child_space.keys()
    for k in keys:
        assert child_space.bounds[k].to_unit(float(design.params[k]))[0] == \
            child_space.bounds[k].to_unit(float(best["params"][k]))[0], \
            f"{k}: the warm mean does not come from the parent's physical value"
    expected_mean = child_space.normalize(child_space.denormalize(np.asarray(
        [child_space.bounds[k].to_unit(float(best["params"][k]))[0] for k in keys])))
    # pycma keeps the ES mean in its unbounded internal coordinates; transform() maps it back
    # into the [0,1] phenotype box (cma 4.5.0, the pinned version).
    es_mean = np.asarray(child_es.boundary_handler.transform(np.array(child_es.mean, copy=True)))
    assert np.array_equal(es_mean, expected_mean), \
        "the child ES mean is not the parent's physical design normalised in the child box"

    # Physical clipping into the changed box is recorded for every clipped source row.
    n_clipped = sum(
        1 for r in parent_rows
        if r.get("ok") and any(child_space.bounds[k].to_unit(float(r["params"][k]))[1]
                               for k in keys))
    assert rec["designs_clipped_to_box"] == n_clipped
    assert child_space.bounds["a_deg"].to_unit(float(best["params"]["a_deg"]))[1] == \
        (float(best["params"]["a_deg"]) > 40.0)

    # The same bound change refuses an EXACT resume of the parent run.
    with pytest.raises(ConfigError, match="spec_sha changed"):
        _run(changed, parent_rd, SyntheticBackend(), budget=1000, resume=parent_rd)


# ------------------------------------------------------------------ (d) CMA-ME descriptor identity

def test_cma_me_w1_resume_refuses_a_descriptor_pair_mismatch(smoke_cfg, tmp_path, monkeypatch):
    """A W1 run is never resumed as a legacy run (or vice versa); the refusal happens before any
    evaluation, so no archive row is reinterpreted."""
    w1_cfg = two_knob_cfg(smoke_cfg, qd=w1_qd_block())
    legacy_qd = qd_block(bins_h=5, bins_v=5)
    legacy_cfg = two_knob_cfg(smoke_cfg, qd=legacy_qd)

    w1_rd = tmp_path / "w1"
    monkeypatch.setattr(qd_mod, "evaluate", w1_knob_eval(w1_cfg))
    run_qd(w1_cfg, w1_rd, 4)
    legacy_rd = tmp_path / "legacy"
    monkeypatch.setattr(qd_mod, "evaluate", knob_eval(legacy_cfg))
    run_qd(legacy_cfg, legacy_rd, 4)

    assert json.loads((w1_rd / "run.json").read_text())["qd"]["protocol"] == \
        qd_mod.QD_PROTOCOL_W1 == "cma-me-archive-v4-w1"
    assert json.loads((legacy_rd / "run.json").read_text())["qd"]["protocol"] == \
        qd_mod.QD_PROTOCOL == "cma-me-archive-v3"

    def boom(*a, **k):
        raise AssertionError("evaluate ran before the descriptor-pair refusal")

    monkeypatch.setattr(qd_mod, "evaluate", boom)
    with pytest.raises(ConfigError, match="identity mismatch"):
        run_qd(legacy_cfg, None, 4, resume=w1_rd)
    with pytest.raises(ConfigError, match="identity mismatch"):
        run_qd(w1_cfg, None, 4, resume=legacy_rd)
