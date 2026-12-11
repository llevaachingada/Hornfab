"""B1 / Q-C: strict CMA resume across an EXTERNAL kill (2026-12-11 campaign close-out).

Synthetic fixture only (``SyntheticBackend`` + the ``install_fakes`` mesh stub): no mesher, no
solver, no GPU. What is pinned here is the resume contract of ``hornlab_search.search.cma``:

1. A hard kill (``taskkill /F /T`` from the night watchdog, or a dead controller) leaves
   ``cma/strict_state.json`` as the last COMPLETED-TELL checkpoint: ``pending`` is null and every
   counter equals ``boundary``. The rows of the interrupted generation exist only in
   ``search.ndjson`` (and on disk under ``designs/``). That is the exact shape of
   ``runs/20261211T022459Z-screen-c0ec91/cma/strict_state.json`` (and the three exit-75 runs);
   an in-process stop would instead have written a ``pending`` block.
2. On resume the ES is rebuilt from ``search.seed`` + x0/sigma0 and the recorded candidates are
   re-asked from the start, so the interrupted generation is proposed again with the SAME vectors,
   its cached rows cost no solve, and the batch is ``tell``-ed exactly once when complete. The
   trajectory (design hashes and objectives in order) is identical to the uninterrupted run.
3. A changed config surface (spec_sha: bounds, free-key set, fitness, target) or changed installed
   library SHAs refuses the resume; the cap/identity rules live in ``_strict_setup``.

Known, un-repaired accounting detail pinned by ``test_hard_kill_*``: rows evaluated before the kill
replay as cache hits, so they consume a DRAW but are not added to ``attempts``/``valid`` (the
counters of the lost invocation are never persisted). They are never double-counted; the effect is
a conservative under-count of cumulative valid work after a hard kill.
"""
from __future__ import annotations

import dataclasses
import json
from types import SimpleNamespace

import numpy as np
import pytest

from hornlab_search.config import ConfigError
from hornlab_search.dataset.store import DatasetStore
from hornlab_search.search import cma as cma_mod
from hornlab_search.search.evaluate import read_ndjson
from test_search_support import LIBS, SyntheticBackend, fast_cfg, install_fakes

STRICT = {"infeasible_penalty": "resample_strict",
          "error_policy": "retry_same_then_stop", "budget_counts": "valid"}


@pytest.fixture
def es_spy(monkeypatch):
    """Same spy as tests/test_search_strict_resume.py: records every real ES tell(X, F)."""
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


def _run(cfg, rd, be, *, budget, resume=None, cache_dir=None, max_evals=None, lib_shas=LIBS):
    return cma_mod.search(cfg, rd, "screen", resume=resume, backend=be, budget=budget,
                          store=DatasetStore(rd / "ds"), lib_shas=lib_shas,
                          cache_dir=cache_dir, max_evals=max_evals)


def _strict_json(rd):
    return json.loads((rd / "cma" / "strict_state.json").read_text(encoding="utf-8"))


def _rows(rd):
    return read_ndjson(rd / "search.ndjson")


def _rewrite_as_hard_kill(rd):
    """Turn the in-process ``pending`` checkpoint into the artifact an external kill leaves.

    Mirrors ``runs/20261211T022459Z-screen-c0ec91/cma/strict_state.json``: ``pending`` is null and
    every cumulative counter equals the ``boundary`` snapshot taken at the last completed tell.
    Dropping the partial counters is exactly what the missing final write loses; the ndjson rows of
    the interrupted generation stay on disk (a kill cannot remove them).
    """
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


# ------------------------------------------------------------------ external kill mid-generation

def test_hard_kill_mid_generation_replays_cached_rows_and_tells_the_same_vectors(
        smoke_cfg, tmp_path, monkeypatch, es_spy):
    """Kill two slots into generation 2; the resume solves only the two missing rows and tells the
    completed batch once with the vectors an uninterrupted run tells."""
    cfg = fast_cfg(smoke_cfg, popsize=4, max_attempts=13, **STRICT)   # 1 seed + 3 gens of 4
    killed_rd = tmp_path / "killed"
    be1 = SyntheticBackend()
    install_fakes(monkeypatch, be1)
    # 1 seed + 2 full generations + 2 slots: an in-process mid-generation stop ...
    _run(cfg, killed_rd, be1, budget=1000, max_evals=11)
    st1 = _strict_json(killed_rd)
    rows1 = _rows(killed_rd)
    assert len(rows1) == 11 and be1.calls == 11
    assert st1["pending"]["evaluated"] == 2 and st1["pending"]["slot"] == 2
    assert st1["boundary"]["told"] == 8 and st1["boundary"]["draws"] == 9, \
        "the last completed tell is generation 2's boundary (seed + 8 told)"

    # ... which an external kill rewrites to the last-tell artifact shape.
    _rewrite_as_hard_kill(killed_rd)
    st1k = _strict_json(killed_rd)
    assert st1k["pending"] is None
    assert all(st1k[k] == st1k["boundary"][k] for k in cma_mod.STRICT_COUNTER_KEYS)

    # Resume to the full 13-draw cap: 9 replayed + 2 cached partial rows + 2 genuinely new rows.
    be2 = SyntheticBackend()
    install_fakes(monkeypatch, be2)
    _run(cfg, killed_rd, be2, budget=1000, resume=killed_rd, max_evals=13)
    st2 = _strict_json(killed_rd)
    rows2 = _rows(killed_rd)
    assert be2.calls == 2, "only the two rows that never got an evaluation reach the backend"
    assert be2.designs == [rows2[-2]["design_hash"], rows2[-1]["design_hash"]], \
        "the two rows evaluated before the kill are replayed from the ndjson, not re-solved"
    assert [r["design_hash"] for r in rows2[:11]] == [r["design_hash"] for r in rows1], \
        "replaying the prefix appended no duplicate rows"
    assert st2["told"] == 12, "generations are told exactly once: 8 replayed/told + 4 once"
    assert st2["draws"] == 13, "each proposal consumes one draw; replays are not re-counted"
    assert st2["attempts"] == 11 and st2["valid"] == 11, \
        ("cached replay is free: the 2 rows from the killed invocation are not re-counted "
         "(documented under-count, never a double count)")
    assert st2["stop_reason"] == "strict_draw_cap"
    assert st2["generation"] == 3, \
        "generation counts generations told; replayed ones are not counted a second time"
    assert st2["boundary"]["generation"] == st2["generation"]
    assert st2["generation"] == st2["told"] // 4

    # Reference: the same 13 draws with no interruption at all.
    clean_rd = tmp_path / "clean"
    be3 = SyntheticBackend()
    install_fakes(monkeypatch, be3)
    _run(cfg, clean_rd, be3, budget=1000, max_evals=13)
    rows3 = _rows(clean_rd)
    assert be3.calls == 13
    assert [r["design_hash"] for r in rows3] == [r["design_hash"] for r in rows2]
    assert [r["objective"] for r in rows3] == [r["objective"] for r in rows2]

    # The vectors, not the fitness: generation 2 is the third tell of each ES instance.
    resumed_tells = es_spy.instances[-2].tell_calls
    clean_tells = es_spy.instances[-1].tell_calls
    assert len(resumed_tells) == len(clean_tells) == 3
    for i, ((xa, fa), (xb, fb)) in enumerate(zip(resumed_tells, clean_tells)):
        assert len(xa) == len(xb) == 4
        for a, b in zip(xa, xb):
            assert np.array_equal(a, b), f"tell {i}: resumed proposal vector differs"
        assert fa == fb, f"tell {i}: fitness differs"
    assert _strict_json(killed_rd)["generation"] == _strict_json(clean_rd)["generation"] == 3


def test_wholly_cached_generation_is_told_but_not_counted_valid(smoke_cfg, tmp_path, monkeypatch,
                                                                es_spy):
    """A second run over the same cache re-tells a fully cached generation: told counts it, valid
    and attempts do not (the 20261211T011003Z-screen-24eb2d shape: told=22, valid=11)."""
    cache = tmp_path / "cache"
    cfg = fast_cfg(smoke_cfg, popsize=4, max_attempts=5, **STRICT)    # seed + one generation
    be1 = SyntheticBackend()
    install_fakes(monkeypatch, be1)
    warm_rd = tmp_path / "warm"
    _run(cfg, warm_rd, be1, budget=1000, cache_dir=cache)
    assert be1.calls == 5

    be2 = SyntheticBackend()
    install_fakes(monkeypatch, be2)
    rd = tmp_path / "cached"
    _run(cfg, rd, be2, budget=1000, cache_dir=cache)
    st = _strict_json(rd)
    assert be2.calls == 0, "every candidate of the replayed generation was a cache hit"
    assert st["draws"] == 5, "the seed and the four generation slots still consume draws"
    assert st["told"] == 4, "a fully cached batch is told (the ES must see its fitness)"
    assert st["attempts"] == 0 and st["valid"] == 0 and st["scored"] == 0, \
        "a cache hit is free: it consumes neither budget nor the attempt cap"
    assert all(r.get("cached") for r in _rows(rd)), "no row of this run was solved"


def test_pending_generation_label_names_the_real_generation_after_a_resume(
        smoke_cfg, tmp_path, monkeypatch, es_spy):
    """``pending.generation`` is the 0-based index of the interrupted generation, also on resume.

    A resume re-tells the already-counted generations to rebuild the ES; those must not advance
    the generation counter (they used to, doubling ``pending.generation`` and ``generation``).
    """
    cfg = fast_cfg(smoke_cfg, popsize=4, max_attempts=13, **STRICT)
    rd = tmp_path / "r"
    be = SyntheticBackend()
    install_fakes(monkeypatch, be)
    _run(cfg, rd, be, budget=1000, max_evals=11)
    _rewrite_as_hard_kill(rd)

    be2 = SyntheticBackend()
    install_fakes(monkeypatch, be2)
    _run(cfg, rd, be2, budget=1000, resume=rd, max_evals=12)   # 9 replayed + 2 cached + 1 new
    st = _strict_json(rd)
    assert be2.calls == 1
    assert st["stop_reason"] == "max_evals"
    assert st["pending"]["evaluated"] == 3 and st["pending"]["slot"] == 3
    assert st["generation"] == 2, "two generations were told before the interruption"
    assert st["pending"]["generation"] == st["generation"], \
        "the pending label must name the interrupted generation, not boundary + replayed ones"
    assert st["boundary"]["generation"] == 2


# ------------------------------------------------------------------ identity refusals

@pytest.mark.parametrize("case", ["bounds", "free_keys", "fitness", "target", "seed"])
def test_changed_config_surface_refuses_resume(smoke_cfg, tmp_path, monkeypatch, es_spy, case):
    """Every config knob outside ``search.budget``/``search.max_attempts`` is inside spec_sha."""
    cfg = fast_cfg(smoke_cfg, popsize=4, max_attempts=9, **STRICT)
    be = SyntheticBackend()
    install_fakes(monkeypatch, be)
    rd = tmp_path / "r"
    _run(cfg, rd, be, budget=1000)

    raw = json.loads(json.dumps(cfg.raw))
    search = cfg.search
    if case == "bounds":
        raw["bounds"]["a_deg"]["hi"] = float(raw["bounds"]["a_deg"]["hi"]) + 5.0
    elif case == "free_keys":
        raw["bounds"]["a_deg"]["search"] = False
    elif case == "fitness":
        raw["search"]["fitness"] = "home_w1_v1"
    elif case == "target":
        raw["target"]["coverage_h_deg"] = float(raw["target"]["coverage_h_deg"]) + 5.0
    elif case == "seed":
        raw["search"]["seed"] = int(raw["search"]["seed"]) + 1
        search = dataclasses.replace(search, seed=int(search.seed) + 1)
    changed = dataclasses.replace(cfg, raw=raw, search=search)

    with pytest.raises(ConfigError, match="spec_sha changed"):
        _run(changed, rd, SyntheticBackend(), budget=1000, resume=rd)


def test_changed_installed_library_shas_refuse_resume(smoke_cfg, tmp_path, monkeypatch, es_spy):
    cfg = fast_cfg(smoke_cfg, popsize=4, max_attempts=5, **STRICT)
    be = SyntheticBackend()
    install_fakes(monkeypatch, be)
    rd = tmp_path / "r"
    _run(cfg, rd, be, budget=1000)
    other = dict(LIBS)
    other["hornlab_mesher"] = "fedcba9876543210"
    with pytest.raises(ConfigError, match="installed library SHAs changed"):
        _run(cfg, rd, SyntheticBackend(), budget=1000, resume=rd, lib_shas=other)
