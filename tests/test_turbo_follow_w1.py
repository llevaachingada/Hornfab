"""TuRBO adapter W1 repair: raw connected cuts, typed support, F/J separation, pinned dirs,
like-for-like gain and a no-dispatch dry-run.

Synthetic run directories only; the benchmark/bo modules are never executed.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from conftest import REPO

TURBO = REPO / "docs" / "evidence" / "campaign_home_2026-12-11" / "turbo_follow.py"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


turbo = _load(TURBO, "campaign_turbo_follow_test")

BRIEF = {"name": "fixture_brief", "objective": {"version": 11},
         "driver": {"exit_radius_mm": 18.0}}


def _arrays(*, h_half=40.0, v_half=25.0, wobble=0.0):
    freqs = 800.0 * 2.0 ** (np.arange(11) / 3.0)
    angles = np.arange(-90, 91, dtype=float)
    rows_h, rows_v = [], []
    for i in range(freqs.size):
        hh = h_half * (1.0 + wobble * np.sin(i))
        vv = v_half * (1.0 + wobble * np.cos(i))
        rows_h.append(-6.0 * (angles / hh) ** 2)
        rows_v.append(-6.0 * (angles / vv) ** 2)
    return freqs, angles, np.asarray(rows_h), np.asarray(rows_v)


def _npz(path: Path, **kwargs) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    freqs, angles, spl_h, spl_v = _arrays(**kwargs)
    np.savez(path, freqs_hz=freqs, h_angles_deg=angles, v_angles_deg=angles,
             spl_h_db=spl_h, spl_v_db=spl_v,
             meta=json.dumps({"source_motion": "normal", "distance_m": 10.0}))


def _row(design: str, n: int, *, objective=1.0, fit=True, J=3.0,
         metrics=None, mesh="meshfixture", solve="solve", mode="screen") -> dict:
    terms = {"fitness_id": "home_w1_v1", "J_v11": J} if fit else {}
    return {
        "n": n, "ok": True, "design_hash": design, "objective": objective,
        "objective_version": 11, "mode": mode, "backend": "beat_cuda",
        "family": "FAKEFAMILY", "params": {"hash": design},
        "mesh_hash": mesh, "solve_hash": f"{solve}-{design}",
        "terms": terms, "metrics": metrics or {},
    }


def _run(tmp: Path, run_id="pinned_run") -> Path:
    run = tmp / "runs" / run_id
    run.mkdir(parents=True)
    (run / "run.json").write_text(json.dumps({
        "run_id": run_id, "mode": "screen", "config_name": run_id,
        "config": {"brief": BRIEF, "source": None, "mounting": None},
    }), encoding="utf-8")
    return run


def _ndjson(run: Path, rows: list[dict]) -> None:
    (run / "search.ndjson").write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def test_measure_uses_raw_connected_cuts_not_legacy_bw_fields(tmp_path):
    run = _run(tmp_path)
    design = "aaaaaaaaaaaa"
    _npz(run / "designs" / design / "response.npz")
    misleading = {"bw_h_deg": [20.0] * 11, "bw_v_deg": [20.0] * 11}
    row = _row(design, 0, metrics=misleading)
    measured = turbo.measure(row, run)
    assert measured["status"] == "eligible"
    assert measured["h_mean_deg"] is not None and measured["v_mean_deg"] is not None
    assert abs(measured["h_mean_deg"] - 80.1) < 0.5
    assert abs(measured["v_mean_deg"] - 50.1) < 0.5
    assert measured["worst_rms_deg"] is not None and measured["worst_rms_deg"] < 1.0
    assert measured["h_mean_deg"] is not None and measured["v_mean_deg"] is not None
    assert measured["h_mean_deg"] != 20.0


def test_missing_response_is_typed_unsupported(tmp_path):
    run = _run(tmp_path)
    measured = turbo.measure(_row("bbbbbbbbbbbb", 0), run)
    assert measured["status"] == "unsupported"
    assert "no response.npz" in measured["reason"]
    assert measured["eligible"] is False


def test_f_and_native_j_are_separate_fields(tmp_path):
    run = _run(tmp_path)
    design = "aaaaaaaaaaaa"
    _npz(run / "designs" / design / "response.npz")
    fit = turbo.measure(_row(design, 0, objective=0.7, fit=True, J=3.2), run)
    assert fit["label"] == "F" and fit["F"] == 0.7 and fit["J"] == 3.2
    native = turbo.measure(_row("bbbbbbbbbbbb", 1, objective=2.4, fit=False), run)
    assert native["label"] == "J_v11" and native["F"] is None and native["J"] == 2.4


def test_w1_parity_with_home_fitness_on_the_same_response(tmp_path):
    from hornlab_search.search.home_fitness import home_w1_fitness
    run = _run(tmp_path)
    design = "aaaaaaaaaaaa"
    _npz(run / "designs" / design / "response.npz")
    freqs, angles, spl_h, spl_v = _arrays()
    response = SimpleNamespace(freqs_hz=freqs, h_angles_deg=angles, v_angles_deg=angles,
                               spl_h_db=spl_h, spl_v_db=spl_v, z_throat=None)
    _, terms = home_w1_fitness(response)
    measured = turbo.measure(_row(design, 0), run)
    assert terms["w1_worst_rms_deg"] == measured["worst_rms_deg"]
    assert terms["w1_sym_rms_deg"] == measured["symmetric_rms_deg"]
    assert terms["w1_h_mean_deg"] == measured["h_mean_deg"]
    assert terms["w1_v_mean_deg"] == measured["v_mean_deg"]


def test_cohort_reports_eligible_counts_and_like_for_like_gain(tmp_path, monkeypatch):
    from hornlab_search.search import rundir
    run = _run(tmp_path)
    raw_cfg = {"fixture": 1}
    meta = json.loads((run / "run.json").read_text(encoding="utf-8"))
    meta["config_sha"] = rundir.config_sha(raw_cfg)
    (run / "run.json").write_text(json.dumps(meta), encoding="utf-8")

    class FakeDesign:
        def __init__(self, family, params):
            self._hash = str(params.get("hash"))

        def hash(self):
            return self._hash

    class FakeSpace:
        def normalize(self, design):
            return [design.hash()]

        def denormalize(self, x):
            return FakeDesign("FAKEFAMILY", {"hash": x[0]})

    # n=0 is the seed with poor W1; n=1 improves by more than the 0.5 deg rule.
    _npz(run / "designs" / "aaaaaaaaaaaa" / "response.npz", wobble=0.30)
    _npz(run / "designs" / "bbbbbbbbbbbb" / "response.npz", wobble=0.00)
    _ndjson(run, [
        _row("aaaaaaaaaaaa", 0, objective=1.2, J=3.0),
        _row("bbbbbbbbbbbb", 1, objective=0.9, J=2.9),
    ])

    saved, rows, info = turbo.cohort(run, SimpleNamespace(raw=raw_cfg), FakeSpace())
    assert info["saved"] == 2
    assert info["unique_eligible"] == 2
    assert info["eligible_counts"]["w1_eligible_rows"] == 2
    assert info["eligible_counts"]["qualifying_gain"] == 1
    assert [item["design"] for item in info["qualifying"]] == ["bbbbbbbbbbbb"]
    assert info["score_labels"] == ["F"]
    assert info["sources"] == ["normal"]
    assert rows["bbbbbbbbbbbb"]["F"] == 0.9
    assert rows["bbbbbbbbbbbb"]["J"] == 2.9


def test_design_with_two_physical_identities_is_excluded_from_training(tmp_path, monkeypatch):
    from hornlab_search.search import rundir
    run = _run(tmp_path)
    raw_cfg = {"fixture": 2}
    meta = json.loads((run / "run.json").read_text(encoding="utf-8"))
    meta["config_sha"] = rundir.config_sha(raw_cfg)
    (run / "run.json").write_text(json.dumps(meta), encoding="utf-8")

    class FakeDesign:
        def __init__(self, family, params):
            self._hash = str(params.get("hash"))

        def hash(self):
            return self._hash

    class FakeSpace:
        def normalize(self, design):
            return [design.hash()]

        def denormalize(self, x):
            return FakeDesign("FAKEFAMILY", {"hash": x[0]})

    _npz(run / "designs" / "aaaaaaaaaaaa" / "response.npz")
    _ndjson(run, [
        _row("aaaaaaaaaaaa", 0, mesh="mesh_a"),
        _row("aaaaaaaaaaaa", 1, mesh="mesh_b"),
    ])
    saved, rows, info = turbo.cohort(run, SimpleNamespace(raw=raw_cfg), FakeSpace())
    assert saved and "aaaaaaaaaaaa" not in rows
    assert "aaaaaaaaaaaa" in info["design_conflicts"]
    assert any("multiple physical identities" in item["reason"]
               for item in info["rejected_rows"])
    assert info["seed"] is None


def test_cohort_identity_refuses_mixed_source_or_fidelity():
    from types import SimpleNamespace
    meta = {"config": {"brief": BRIEF}}
    cfg = SimpleNamespace(raw={})
    mixed_source = turbo._cohort_identity(meta, cfg, [
        {"source": "normal", "fidelity": "screen/n24", "label": "F"},
        {"source": "ideal", "fidelity": "screen/n24", "label": "F"},
    ])
    assert mixed_source["mixed"] is True
    mixed_fidelity = turbo._cohort_identity(meta, cfg, [
        {"source": "normal", "fidelity": "screen/n24", "label": "F"},
        {"source": "normal", "fidelity": "verify/n48", "label": "F"},
    ])
    assert mixed_fidelity["mixed"] is True
    same = turbo._cohort_identity(meta, cfg, [
        {"source": "normal", "fidelity": "screen/n24", "label": "F"},
        {"source": "normal", "fidelity": "screen/n24", "label": "F"},
    ])
    assert same["mixed"] is False


def test_cma_names_and_missing_run_dirs_are_typed_refusals(tmp_path, capsys):
    assert turbo.main(["turbo", "--night", "x", "--family", "f", "--cma", "arm",
                       "--dry-run"]) == 2
    assert "REFUSED" in capsys.readouterr().err
    assert not hasattr(turbo, "newest_run")
    assert turbo.main(["turbo", "--night", "x", "--family", "f",
                       "--run-dir", str(tmp_path / "missing"), "--dry-run"]) == 2
    assert "REFUSED" in capsys.readouterr().err


def _no_dispatch(*args, **kwargs):
    raise AssertionError("dispatch is forbidden in this fixture")


def test_dry_run_dispatch_nothing_and_writes_no_artifact(tmp_path, capsys, monkeypatch):
    task = {
        "arm": "fixture_arm",
        "run": tmp_path / "run",
        "cohort": {
            "brief_content_hash": "a" * 64, "brief_name": "fixture",
            "sources": ["normal"], "fidelities": ["screen/n24"],
            "score_labels": ["F"],
            "eligible_counts": {"measured_rows": 2, "w1_eligible_rows": 2,
                                "unique_eligible_designs": 2,
                                "ineligible_or_unsupported": 0, "qualifying_gain": 1},
            "admission_input": 2, "admission_eligible": 2, "admission_warm": 2,
            "rejected_rows": [],
        },
        "seed": {"design": "aaaaaaaaaaaa", "n": 0, "worst_rms_deg": 1.0,
                 "F": 1.0, "J": 3.0},
        "qualifying": [{"design": "bbbbbbbbbbbb", "n": 1, "worst_rms_deg": 0.2,
                        "symmetric_rms_deg": 0.1, "F": 0.8, "J": 2.8}],
        "admission": {"status": "ok", "fit": None, "counts": {},
                      "identity": {}, "eligible": []},
        "admission_warm_ids": [],
    }
    monkeypatch.setattr(turbo, "load_tasks", lambda args: [task])
    monkeypatch.setattr(turbo, "gpu_lock", _no_dispatch)
    monkeypatch.setattr(turbo.bench, "run_turbo", _no_dispatch)
    before = {str(path): (path.stat().st_mtime_ns, hashlib.sha256(path.read_bytes()).hexdigest())
              for path in sorted(tmp_path.rglob("*")) if path.is_file()}
    assert turbo.main(["turbo", "--night", "x", "--family", "f",
                       "--run-dir", "unused", "--dry-run"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["dispatch"] == "not run (--dry-run)"
    assert out["no_artifact_writes"] is True
    assert out["cohorts"][0]["eligible_counts"]["qualifying_gain"] == 1
    after = {str(path): (path.stat().st_mtime_ns, hashlib.sha256(path.read_bytes()).hexdigest())
             for path in sorted(tmp_path.rglob("*")) if path.is_file()}
    assert after == before


# ------------------------------------------------------------------ admission join


def _admission_ok(ids=None):
    ids = tuple(ids if ids is not None else (f"obs-{i}" for i in range(turbo.BUDGET)))
    return {
        "status": "ok", "reasons": [], "detail": None,
        "identity": {"pins": {"fitness": "home_w1_v1"}, "objective_version": "11"},
        "counts": {"input": len(ids), "admitted": len(ids),
                   "unique_identities": len(ids)},
        "refusals": [],
        "eligible": [
            {"observation_id": oid, "design_hash": f"design-{oid}",
             "observation_identity_hash": f"identity-{oid}",
             "J": float(i + 1),
             "x": [round(0.01 * (i + 1), 2), 0.2],
             "coordinate_status": "reconstructed", "approximate": True}
            for i, oid in enumerate(ids)
        ],
        "training": {"status": "ok", "n": len(ids), "d": 2, "ids": list(ids),
                     "selected_ids": list(ids), "excluded_ids": [], "n_unique": len(ids),
                     "active_keys": ["k1", "k2"]},
        "fit": {"status": "ok", "reason": "ok", "detail": None, "d": 2, "n": len(ids),
                "hyperparameters": {"lengthscale": [0.5]}, "fit": {}, "retry": None},
        "fit_diagnostics": {"n": len(ids), "d": 2},
        "y_standardization": {"method": "Standardize(m=1)", "y_mean": 1.5},
        "retry": None,
    }


def _admitted_task(tmp_path):
    ids = [f"obs-{i}" for i in range(turbo.BUDGET)]
    return {
        "arm": "fixture_arm", "run": tmp_path / "run",
        "cfg": SimpleNamespace(search=SimpleNamespace(seed=7)),
        "rows": {f"d{i}": {} for i in range(turbo.BUDGET)},
        "qualifying": [{"design": "d0", "worst_rms_deg": 1.0,
                        "symmetric_rms_deg": 0.5, "F": 0.8, "J": 2.8}],
        "cohort": {"eligible_counts": {"unique_eligible_designs": turbo.BUDGET},
                   "admission_warm": len(ids)},
        "admission": _admission_ok(ids),
        "admission_warm_ids": ids,
    }


def test_cohort_builds_admission_rows_and_filters_warm_to_w1_eligible(tmp_path, monkeypatch):
    from hornlab_search.search import rundir
    run = _run(tmp_path)
    raw_cfg = {"fixture": 3}
    meta = json.loads((run / "run.json").read_text(encoding="utf-8"))
    meta["config_sha"] = rundir.config_sha(raw_cfg)
    (run / "run.json").write_text(json.dumps(meta), encoding="utf-8")
    _npz(run / "designs" / "aaaaaaaaaaaa" / "response.npz")
    _npz(run / "designs" / "bbbbbbbbbbbb" / "response.npz", v_half=30.0)
    _ndjson(run, [
        _row("aaaaaaaaaaaa", 0, objective=1.0, J=1.0),
        _row("bbbbbbbbbbbb", 1, objective=2.0, J=2.0),
    ])

    captured = {}

    class Admission:
        def __init__(self, ids):
            self._ids = ids

        def to_dict(self):
            return _admission_ok(ids=self._ids)

    def fake_admit(rows, **kwargs):
        captured["rows"] = rows
        captured["kwargs"] = kwargs
        return Admission([row["observation_id"] for row in rows])

    class NoNormalizeSpace:
        def normalize(self, design):
            raise AssertionError("turbo_follow must not build warm x itself")

        def denormalize(self, x):
            raise AssertionError("turbo_follow must not build warm x itself")

    monkeypatch.setattr(turbo, "admit_observations", fake_admit)
    monkeypatch.setattr(turbo, "free_dimension", lambda cfg, space: 2)
    cfg = SimpleNamespace(raw=raw_cfg, search=SimpleNamespace(seed=7))
    saved, rows, info = turbo.cohort(run, cfg, NoNormalizeSpace(),
                                     admit=True, admit_fit=False)

    assert len(captured["rows"]) == 2
    assert captured["kwargs"]["d"] == 2
    assert captured["kwargs"]["fit"] is False
    first = captured["rows"][0]
    assert first["design"]["family"] == "FAKEFAMILY"
    assert first["design_hash"] and first["mesh_hash"] and first["solve_hash"]
    assert first["source"] == "normal" and first["fidelity"]
    assert first["brief_content_hash"] == info["brief_content_hash"]
    assert "x" not in first and first["x_exact"] is False
    assert info["admission_warm"] == 1
    assert info["admission_warm_ids"] == [first["observation_id"]]
    assert info["admission_input"] == 2 and info["admission_eligible"] == 2


def test_admitted_cohort_is_consumed_with_admitted_x_and_status(tmp_path, monkeypatch):
    captured = {}

    class StubProblem:
        def __init__(self, budget):
            self.budget = budget
            self.rows = []
            self.draws = 0
            self.run_dir = "stub_run"

    def fake_problem(task, folder, mode, budget):
        captured["budget"] = budget
        return StubProblem(budget)

    def fake_run(p, seed):
        captured["rows"] = [dict(row) for row in p.rows]
        captured["seed"] = seed

    monkeypatch.setattr(turbo, "problem", fake_problem)
    monkeypatch.setattr(turbo.bench, "run_turbo", fake_run)
    monkeypatch.setattr(turbo, "result", lambda path, payload: captured.setdefault("payload", payload))
    turbo.turbo([_admitted_task(tmp_path)], tmp_path / "out")

    assert captured["budget"] == turbo.BUDGET + 100
    rows = captured["rows"]
    assert [row["observation_id"] for row in rows[:2]] == ["obs-0", "obs-1"]
    assert [row["x"] for row in rows[:2]] == [[0.01, 0.2], [0.02, 0.2]]
    assert all(row["coordinate_status"] == "reconstructed" for row in rows)
    assert all(row["approximate"] is True for row in rows)
    payload = captured["payload"]
    assert payload["warm"]["coordinate_statuses"] == ["reconstructed"]
    assert payload["warm"]["approximate_rows"] == 100
    assert payload["admission"]["status"] == "ok"


def test_admission_refusal_holds_without_running_the_gp(tmp_path, monkeypatch):
    task = _admitted_task(tmp_path)
    task["admission"] = {
        **_admission_ok(), "status": "insufficient_data",
        "reasons": ["below_min_rows"],
        "detail": "21 usable unique compatible rows < 100",
        "fit": None, "eligible": [],
    }
    task["admission_warm_ids"] = []
    monkeypatch.setattr(turbo.bench, "run_turbo", _no_dispatch)
    monkeypatch.setattr(turbo, "problem", _no_dispatch)
    captured = {}
    monkeypatch.setattr(turbo, "result", lambda path, payload: captured.setdefault("payload", payload))
    turbo.turbo([task], tmp_path / "out")
    payload = captured["payload"]
    assert payload["status"] == "held"
    assert payload["reason"] == "21 usable unique compatible rows < 100"
    assert payload["held_cohorts"][0]["fit_status"] is None


def test_fit_refusal_holds_without_running_the_gp(tmp_path, monkeypatch):
    task = _admitted_task(tmp_path)
    task["admission"] = {
        **_admission_ok(), "status": "ok",
        "fit": {"status": "unavailable", "reason": "model_unavailable",
                "detail": "the bounded deterministic retry was exhausted; no prediction"},
    }
    monkeypatch.setattr(turbo.bench, "run_turbo", _no_dispatch)
    monkeypatch.setattr(turbo, "problem", _no_dispatch)
    captured = {}
    monkeypatch.setattr(turbo, "result", lambda path, payload: captured.setdefault("payload", payload))
    turbo.turbo([task], tmp_path / "out")
    payload = captured["payload"]
    assert payload["status"] == "held"
    assert "retry was exhausted" in payload["reason"]
    assert payload["held_cohorts"][0]["fit_status"] == "unavailable"
    assert payload["held_cohorts"][0]["fit_reason"] == "model_unavailable"

