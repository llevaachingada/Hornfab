"""WO-R1 (Rev 6.1 runtime logging): the seed log must survive TYPED objective ``terms``.

``terms`` carries text fields (``fitness_id``, ``w1_status``) and ``None`` on a refusal, so the old
``{k: round(v, 4) for k, v in terms.items()}`` raised in the seed log AFTER the seed had already
been evaluated and recorded. These tests pin ``_loggable_terms`` and drive BOTH real seed-log call
sites with a fake evaluator: offline, no mesher, no solver, no GPU.
"""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.search import cma as cma_mod
from hornlab_search.search import cma_me as qd_mod
from hornlab_search.search.evaluate import append_ndjson, evaluation_to_row, read_ndjson
from hornlab_search.types import Evaluation, MetricSet, SolveOutcome
from test_search_support import LIBS, SyntheticBackend, fast_cfg

#: (a) the helper's contract: text/bool/None pass through, finite numbers round, non-finite
#: numbers become strings, anything else falls back to ``repr``.
TERMS = {
    "fitness_id": "home_w1_v1",
    "w1_status": "ok",
    "j": 1.23456789,
    "nan_v": float("nan"),
    "inf_v": float("inf"),
    "flag": True,
    "none_v": None,
    "nested": {"a": 1},
}
EXPECTED = {
    "fitness_id": "home_w1_v1",
    "w1_status": "ok",
    "j": 1.2346,
    "nan_v": "nan",
    "inf_v": "inf",
    "flag": True,
    "none_v": None,
    "nested": "{'a': 1}",
}

#: (b)/(c) the terms a fake evaluator returns on the real path. Strictly JSON-serialisable
#: (``append_ndjson`` uses ``allow_nan=False``), so the stored content can be compared verbatim.
LIVE_TERMS = {"fitness_id": "home_w1_v1", "w1_status": "ok", "j": 1.23456789,
              "flag": True, "none_v": None, "nested": {"a": 1}}
LIVE_EXPECTED = {"fitness_id": "home_w1_v1", "w1_status": "ok", "j": 1.2346,
                 "flag": True, "none_v": None, "nested": "{'a': 1}"}


class _Log:
    """Records every line the module logger would emit (the exact surface the modules use)."""

    def __init__(self):
        self.lines = []

    def _record(self, level, msg, args):
        self.lines.append((level, msg, args))

    def info(self, msg, *args):
        self._record("info", msg, args)

    def debug(self, msg, *args):
        self._record("debug", msg, args)

    def warning(self, msg, *args):
        self._record("warning", msg, args)

    def error(self, msg, *args):
        self._record("error", msg, args)

    def seed_lines(self):
        return [line for line in self.lines if line[1].startswith("seed J=")]


def _cma_eval(terms: dict, returned: list):
    """A drop-in for ``cma``'s module-global ``evaluate`` (same signature, fake acoustics)."""
    def fake(design, space, cfg, mode, run_dir, store, backend, *, ctx=None, **kw):
        j = 0.5 + float(design.params["a_deg"]) / 1000.0
        ev = Evaluation(design_hash=design.hash(), design=design, mesh_hash="m", solve_hash="s",
                        objective=j, terms=terms, metrics=None, mesh=None,
                        outcome=SolveOutcome(True, None, 0.0, None, ""), cached=False, error="")
        returned.append(ev)
        return ev
    return fake


def _qd_cfg(smoke):
    """The smoke family reduced to two searchable knobs plus a small ``search.qd`` grid."""
    qd = {"descriptor_h": "mean_bw_h_deg", "descriptor_v": "mean_bw_v_deg",
          "bins_h": 4, "bins_v": 4}
    bounds = {k: dict(v) for k, v in smoke.bounds_raw.items()}
    for key in bounds:
        bounds[key]["search"] = key in ("a_deg", "aspect_ratio")
    raw = json.loads(json.dumps(smoke.raw))
    raw["search"] = {**raw["search"], "algorithm": "cma_me", "qd": qd}
    s = dataclasses.replace(smoke.search, algorithm="cma_me", qd=qd, tolfun=1e-12, restarts=None)
    return dataclasses.replace(smoke, bounds_raw=bounds, search=s, raw=raw)


def _qd_eval(terms: dict, returned: list):
    """A drop-in for ``cma_me``'s module-global ``evaluate``: real ndjson rows, fake metrics."""
    freqs = np.linspace(700.0, 4500.0, 5)

    def fake(design, space, cfg, mode, run_dir, store, backend, *, ctx=None, **kw):
        p = design.params
        u1 = (float(p["a_deg"]) - 5.0) / 50.0
        u2 = (float(p["aspect_ratio"]) - 1.0) / 1.0
        n = freqs.size
        metrics = MetricSet(freqs_hz=freqs.copy(), bw_h_deg=np.full(n, 180.0 * u1),
                            bw_v_deg=np.full(n, 180.0 * u2), di_db=np.zeros(n),
                            di_source="cuts_estimate", ripple_h_db=np.zeros(n),
                            ripple_v_db=np.zeros(n), on_axis_db=np.zeros(n),
                            z_throat_real=None, scalars={})
        j = float((u1 - 0.62) ** 2 + (u2 - 0.37) ** 2)
        ev = Evaluation(design_hash=design.hash(), design=design, mesh_hash="fake-mesh",
                        solve_hash="fake-solve", objective=j, terms=terms, metrics=metrics,
                        mesh=None, outcome=SolveOutcome(True, None, 0.0, None, ""),
                        cached=False, error="")
        if run_dir is not None:
            append_ndjson(Path(run_dir) / "search.ndjson",
                          evaluation_to_row(ev, mode, len(returned) + 1,
                                            {"mesh": 0.0, "solve": 0.0, "total": 0.0}))
        returned.append(ev)
        return ev
    return fake


# (a) ------------------------------------------------------------------ the helper


@pytest.mark.parametrize("mod", [cma_mod, qd_mod], ids=["cma", "cma_me"])
def test_loggable_terms_types_and_no_mutation(mod):
    terms = dict(TERMS)
    snapshot = json.dumps(terms, sort_keys=True)
    view = mod._loggable_terms(terms)
    assert view == EXPECTED
    assert view is not terms
    assert type(view["flag"]) is bool and view["flag"] is True    # bool before Number
    assert type(view["j"]) is float and view["j"] == 1.2346
    assert type(view["nan_v"]) is str and view["nan_v"] == "nan"
    assert type(view["inf_v"]) is str and view["inf_v"] == "inf"
    # LOGGING ONLY: the input dict is untouched, nan/inf included
    assert json.dumps(terms, sort_keys=True) == snapshot
    assert terms["nan_v"] != terms["nan_v"]
    assert isinstance(terms["nested"], dict)


# (b)+(c) ------------------------------------------------------------- the two call sites


def test_cma_seed_log_survives_typed_terms(smoke_cfg, tmp_path, monkeypatch):
    terms = json.loads(json.dumps(LIVE_TERMS))
    returned: list[Evaluation] = []
    monkeypatch.setattr(cma_mod, "evaluate", _cma_eval(terms, returned))
    recorder = _Log()
    monkeypatch.setattr(cma_mod, "log", recorder)
    cma_mod.search(fast_cfg(smoke_cfg), tmp_path / "r", "screen", backend=SyntheticBackend(),
                   budget=6, store=None, lib_shas=LIBS)

    seeds = recorder.seed_lines()
    assert len(seeds) == 1                                  # the seed log ran, once, and did not raise
    assert seeds[0][2][1] == LIVE_EXPECTED
    # stored terms unchanged: same object handed to/returned by the evaluator, same content
    assert returned and all(ev.terms is terms for ev in returned)
    assert terms == LIVE_TERMS
    assert json.dumps(terms, allow_nan=False, sort_keys=True) == \
        json.dumps(LIVE_TERMS, allow_nan=False, sort_keys=True)


def test_cma_me_seed_log_survives_typed_terms(smoke_cfg, tmp_path, monkeypatch):
    pytest.importorskip("ribs", reason="ribs not installed")
    terms = json.loads(json.dumps(LIVE_TERMS))
    returned: list[Evaluation] = []
    monkeypatch.setattr(qd_mod, "evaluate", _qd_eval(terms, returned))
    recorder = _Log()
    monkeypatch.setattr(qd_mod, "log", recorder)
    cma_mod.search(_qd_cfg(smoke_cfg), tmp_path / "r", "screen", backend=SyntheticBackend(),
                   budget=6, lib_shas=LIBS)

    seeds = recorder.seed_lines()
    assert len(seeds) == 1
    assert seeds[0][2][1] == LIVE_EXPECTED                  # args[1] is the terms view
    assert returned and all(ev.terms is terms for ev in returned)
    assert terms == LIVE_TERMS
    # the ndjson row the fake evaluator wrote still carries the ORIGINAL (unrounded, typed) terms
    rows = read_ndjson(tmp_path / "r" / "search.ndjson")
    assert rows and rows[0]["terms"] == LIVE_TERMS
