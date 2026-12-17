"""Pinned promotion candidate lists: W1 ranking + native control, no raw ``--top`` dispatch.

Synthetic run directories only; no solver, controller or GPU. The dry-run path is proven to call
no subprocess and to leave every run artifact byte-identical.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

from conftest import REPO

PROMOTE = REPO / "docs" / "evidence" / "refill_home_2026-12-11" / "promote_latest.py"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


promote = _load(PROMOTE, "campaign_promote_test")

BRIEF = {"name": "fixture_brief", "objective": {"version": 11},
         "driver": {"exit_radius_mm": 18.0}}


def _run(tmp: Path, run_id: str = "pinned_run", *, source=None) -> Path:
    run = tmp / "runs" / run_id
    run.mkdir(parents=True)
    (run / "run.json").write_text(json.dumps({
        "run_id": run_id, "mode": "screen", "config_name": run_id,
        "config_sha": "fixture",
        "config": {"brief": BRIEF, "source": source, "mounting": None},
    }), encoding="utf-8")
    return run


def _npz(path: Path, *, h_half: float = 40.0, v_half: float = 25.0,
         wobble: float = 0.0, source="normal") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    freqs = 800.0 * 2.0 ** (np.arange(11) / 3.0)
    angles = np.arange(-90, 91, dtype=float)
    rows_h, rows_v = [], []
    for i in range(freqs.size):
        hh = h_half * (1.0 + wobble * np.sin(i))
        vv = v_half * (1.0 + wobble * np.cos(i))
        rows_h.append(-6.0 * (angles / hh) ** 2)
        rows_v.append(-6.0 * (angles / vv) ** 2)
    np.savez(path, freqs_hz=freqs, h_angles_deg=angles, v_angles_deg=angles,
             spl_h_db=np.asarray(rows_h), spl_v_db=np.asarray(rows_v),
             meta=json.dumps({"source_motion": source, "distance_m": 10.0}))


def _row(design: str, n: int, *, objective=1.0, fit=True, J=3.0, mesh="meshfixture",
         solve="solve", mode="screen", backend="beat_cuda") -> dict:
    terms = {"fitness_id": "home_w1_v1", "J_v11": J} if fit else {}
    return {
        "n": n, "ok": True, "design_hash": design, "objective": objective,
        "objective_version": 11, "mode": mode, "backend": backend,
        "mesh_hash": mesh, "solve_hash": f"{solve}-{design}",
        "terms": terms,
    }


def _ndjson(run: Path, rows: list[dict]) -> None:
    (run / "search.ndjson").write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def _summary(tmp: Path, night: str, rows: list[dict]) -> Path:
    path = tmp / "runs" / "nights" / night / "summary.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return path


def _snapshot(root: Path) -> dict[str, tuple[int, str]]:
    return {str(path): (path.stat().st_mtime_ns, hashlib.sha256(path.read_bytes()).hexdigest())
            for path in sorted(root.rglob("*")) if path.is_file()}


def _add_response(run: Path, design: str, **kwargs) -> None:
    _npz(run / "designs" / design / "response.npz", **kwargs)


def test_w1_ranking_and_native_control_outside_the_list(tmp_path):
    run = _run(tmp_path)
    specs = [
        ("aaaaaaaaaaaa", 0, 10.0, 40.0, 0.00),
        ("bbbbbbbbbbbb", 1, 9.0, 39.5, 0.05),
        ("cccccccccccc", 2, 1.0, 40.0, 0.35),
        ("dddddddddddd", 3, 8.0, 39.0, 0.10),
    ]
    rows = []
    for design, n, native, h_half, wobble in specs:
        _add_response(run, design, h_half=h_half, wobble=wobble)
        rows.append(_row(design, n, objective=float(n), J=native))
    _ndjson(run, rows)

    manifest = promote.build_manifest(run, top=2)
    assert manifest["status"] == "ok"
    # Independent W1 worst-plane ordering from the same raw responses.
    measured = [(row["design_hash"], promote.measure_row(run, row)["worst"])
                for row in rows]
    expected = [design for design, _ in sorted(measured, key=lambda item: item[1])]
    assert [candidate["design"] for candidate in manifest["candidates"][:2]] == expected[:2]
    roles = {candidate["design"]: candidate["roles"] for candidate in manifest["candidates"]}
    control = next(candidate for candidate in manifest["candidates"]
                   if "native_control" in candidate["roles"])
    assert control["J"] == 1.0
    assert control["design"] not in expected[:2]
    assert manifest["native_control_in_w1_list"] is False
    assert manifest["designs"].split(",") == [expected[0], expected[1], control["design"]]
    assert "--designs" in manifest["command"] and "--top" not in manifest["command"]


def test_native_control_already_in_w1_list_is_not_duplicated(tmp_path):
    run = _run(tmp_path)
    for design in ("aaaaaaaaaaaa", "bbbbbbbbbbbb"):
        _add_response(run, design)
    # The lowest native J is also the first W1-ranked design.
    _ndjson(run, [
        _row("aaaaaaaaaaaa", 0, objective=0.5, J=0.2),
        _row("bbbbbbbbbbbb", 1, objective=0.9, J=9.0),
    ])
    manifest = promote.build_manifest(run, top=2)
    assert manifest["status"] == "ok"
    assert manifest["native_control_in_w1_list"] is True
    assert len(manifest["candidates"]) == 2
    first = manifest["candidates"][0]
    assert "native_control" in first["roles"]
    assert manifest["designs"].split(",") == ["aaaaaaaaaaaa", "bbbbbbbbbbbb"]


def test_mixed_fitness_identity_is_refused(tmp_path):
    run = _run(tmp_path)
    for design in ("aaaaaaaaaaaa", "bbbbbbbbbbbb"):
        _add_response(run, design)
    _ndjson(run, [
        _row("aaaaaaaaaaaa", 0, fit=True),
        _row("bbbbbbbbbbbb", 1, fit=False, objective=2.0),
    ])
    manifest = promote.build_manifest(run, top=2)
    assert manifest["status"] == "refused"
    assert "mixed fitness identities" in manifest["reason"]


def test_mixed_fidelity_is_refused(tmp_path):
    run = _run(tmp_path)
    for design in ("aaaaaaaaaaaa", "bbbbbbbbbbbb"):
        _add_response(run, design)
    _ndjson(run, [
        _row("aaaaaaaaaaaa", 0, mode="screen"),
        _row("bbbbbbbbbbbb", 1, mode="verify"),
    ])
    manifest = promote.build_manifest(run, top=2)
    assert manifest["status"] == "refused"
    assert "mixed fidelity identity" in manifest["reason"]


def test_mixed_source_is_refused(tmp_path):
    run = _run(tmp_path)
    _add_response(run, "aaaaaaaaaaaa", source="normal")
    _add_response(run, "bbbbbbbbbbbb", source="ideal")
    _ndjson(run, [_row("aaaaaaaaaaaa", 0), _row("bbbbbbbbbbbb", 1)])
    manifest = promote.build_manifest(run, top=2)
    assert manifest["status"] == "refused"
    assert "mixed source identity" in manifest["reason"]


def test_same_design_with_two_physical_identities_is_refused(tmp_path):
    run = _run(tmp_path)
    _add_response(run, "aaaaaaaaaaaa")
    _ndjson(run, [
        _row("aaaaaaaaaaaa", 0, mesh="mesh_a", solve="solve_a"),
        _row("aaaaaaaaaaaa", 1, mesh="mesh_b", solve="solve_b"),
    ])
    manifest = promote.build_manifest(run, top=2)
    assert manifest["status"] == "refused"
    assert "multiple physical identities" in manifest["reason"]


def test_no_w1_eligible_row_is_refused(tmp_path):
    run = _run(tmp_path)
    _add_response(run, "aaaaaaaaaaaa", v_half=30.0)  # V mean ~60 deg, outside 45-55
    _ndjson(run, [_row("aaaaaaaaaaaa", 0)])
    manifest = promote.build_manifest(run, top=2)
    assert manifest["status"] == "refused"
    assert "no W1-eligible row" in manifest["reason"]


def test_missing_native_control_is_refused(tmp_path):
    run = _run(tmp_path)
    _add_response(run, "aaaaaaaaaaaa")
    row = _row("aaaaaaaaaaaa", 0)
    row["terms"] = {"fitness_id": "home_w1_v1"}  # no J_v11
    _ndjson(run, [row])
    manifest = promote.build_manifest(run, top=1)
    assert manifest["status"] == "refused"
    assert "no native J/J_v11 control" in manifest["reason"]


def _no_dispatch(*args, **kwargs):
    raise AssertionError("subprocess dispatch is forbidden in this fixture")


def test_config_name_is_refused_and_no_newest_helper_exists(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(promote.subprocess, "call", _no_dispatch)
    assert promote.main(["--config-name", "arm", "--top", "1", "--dry-run"]) == 2
    assert "REFUSED" in capsys.readouterr().out
    assert not hasattr(promote, "newest_run")


def test_dry_run_dispatches_nothing_and_changes_no_artifact(tmp_path, capsys, monkeypatch):
    run = _run(tmp_path)
    for design in ("aaaaaaaaaaaa", "bbbbbbbbbbbb"):
        _add_response(run, design)
    _ndjson(run, [_row("aaaaaaaaaaaa", 0, J=1.0), _row("bbbbbbbbbbbb", 1, J=2.0)])
    before = _snapshot(run)
    monkeypatch.setattr(promote.subprocess, "call", _no_dispatch)
    assert promote.main(["--run", str(run), "--top", "1", "--dry-run"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "ok"
    assert out["dispatch"] == "not run (--dry-run)"
    assert _snapshot(run) == before


# ------------------------------------------------------------------ pinned summary/job selector


def _summary_fixture(tmp_path: Path, monkeypatch, *, night="fixture_night", job="job1",
                     run_id="pinned_run", run_dir=None, rows=None) -> Path:
    run = _run(tmp_path, "pinned_run")
    if run_id != "pinned_run":
        meta = json.loads((run / "run.json").read_text(encoding="utf-8"))
        meta["run_id"] = run_id
        (run / "run.json").write_text(json.dumps(meta), encoding="utf-8")
    for design in ("aaaaaaaaaaaa", "bbbbbbbbbbbb"):
        _add_response(run, design)
    _ndjson(run, [_row("aaaaaaaaaaaa", 0, J=1.0), _row("bbbbbbbbbbbb", 1, J=2.0)])
    if rows is None:
        rows = [{"id": job, "run_dir": str(run_dir if run_dir is not None else run)}]
    _summary(tmp_path, night, rows)
    monkeypatch.setattr(promote, "ROOT", tmp_path)
    return run


def test_summary_job_selector_uses_the_pinned_run(tmp_path, capsys, monkeypatch):
    run = _summary_fixture(tmp_path, monkeypatch)
    monkeypatch.setattr(promote.subprocess, "call", _no_dispatch)
    assert promote.main(["--summary", "fixture_night", "--job", "job1",
                         "--top", "1", "--dry-run"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "ok"
    assert out["run"] == str(run.resolve())
    assert out["dispatch"] == "not run (--dry-run)"


def test_summary_missing_job_is_refused(tmp_path, capsys, monkeypatch):
    _summary_fixture(tmp_path, monkeypatch, job="present")
    assert promote.main(["--summary", "fixture_night", "--job", "absent",
                         "--top", "1", "--dry-run"]) == 2
    assert "no summary row with id 'absent'" in capsys.readouterr().out


def test_summary_duplicate_job_id_is_refused(tmp_path, capsys, monkeypatch):
    run = _summary_fixture(tmp_path, monkeypatch)
    _summary(tmp_path, "fixture_night", [
        {"id": "job1", "run_dir": str(run)},
        {"id": "job1", "run_dir": str(run)},
    ])
    assert promote.main(["--summary", "fixture_night", "--job", "job1",
                         "--top", "1", "--dry-run"]) == 2
    assert "duplicate summary rows with id 'job1'" in capsys.readouterr().out


def test_summary_missing_run_dir_is_refused(tmp_path, capsys, monkeypatch):
    _summary_fixture(tmp_path, monkeypatch, rows=[{"id": "job1"}])
    assert promote.main(["--summary", "fixture_night", "--job", "job1",
                         "--top", "1", "--dry-run"]) == 2
    assert "has no run_dir" in capsys.readouterr().out


def test_summary_run_id_mismatch_is_refused(tmp_path, capsys, monkeypatch):
    _summary_fixture(tmp_path, monkeypatch, run_id="different_run_id")
    assert promote.main(["--summary", "fixture_night", "--job", "job1",
                         "--top", "1", "--dry-run"]) == 2
    assert "run-id mismatch" in capsys.readouterr().out


def test_both_selectors_are_refused(tmp_path, capsys, monkeypatch):
    run = _summary_fixture(tmp_path, monkeypatch)
    assert promote.main(["--run", str(run), "--summary", "fixture_night",
                         "--job", "job1", "--top", "1", "--dry-run"]) == 2
    assert "exactly one selector" in capsys.readouterr().out


def test_neither_or_a_partial_selector_is_refused(tmp_path, capsys, monkeypatch):
    assert promote.main(["--top", "1", "--dry-run"]) == 2
    assert "one selector is required" in capsys.readouterr().out
    assert promote.main(["--summary", "fixture_night", "--top", "1", "--dry-run"]) == 2
    assert "--summary and --job must be given together" in capsys.readouterr().out
    assert promote.main(["--job", "job1", "--top", "1", "--dry-run"]) == 2
    assert "--summary and --job must be given together" in capsys.readouterr().out
