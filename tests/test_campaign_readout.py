"""C2 readout/status semantics: exact mesh size, F/J separation, no cross-cohort dedupe,
screen/verify separation, deterministic ties, and read-only displays.

Fixtures are synthetic run directories and response arrays; no solver, controller or GPU is used.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

from conftest import REPO

READOUT = REPO / "docs" / "evidence" / "campaign_home_2026-12-11" / "readout.py"
NIGHT = REPO / "tools" / "night_status.py"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


readout = _load(READOUT, "campaign_readout_test")
night = _load(NIGHT, "night_status_readout_test")

NIGHT_NAME = "fixture_night"
BRIEF = {"name": "fixture_brief", "objective": {"version": 11},
         "driver": {"exit_radius_mm": 18.0}}


# ------------------------------------------------------------------ fixtures


def _run(tmp: Path, run_id: str, *, source=None, mode="screen") -> Path:
    run = tmp / "runs" / run_id
    run.mkdir(parents=True)
    (run / "run.json").write_text(json.dumps({
        "run_id": run_id, "mode": mode, "config_name": run_id,
        "config": {"brief": BRIEF, "source": source, "mounting": None},
    }), encoding="utf-8")
    return run


def _size(design: str, width: float = 410.0, height: float = 330.0,
          depth: float = 260.0, status: str = "mesh_measured") -> dict:
    return {
        "status": status,
        "source": "solved_mesh_bbox",
        "surface_identity": {"design_hash": design, "mesh_spec_hash": "meshfixture"},
        "width_mm": width, "height_mm": height, "depth_mm": depth,
    }


def _npz(path: Path, *, h_half: float = 40.0, v_half: float = 25.0,
         wobble: float = 0.0) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    freqs = 800.0 * 2.0 ** (np.arange(11) / 3.0)
    angles = np.arange(-90, 91, dtype=float)
    rows_h = []
    rows_v = []
    for i in range(freqs.size):
        hh = h_half * (1.0 + wobble * np.sin(i))
        vv = v_half * (1.0 + wobble * np.cos(i))
        rows_h.append(-6.0 * (angles / hh) ** 2)
        rows_v.append(-6.0 * (angles / vv) ** 2)
    np.savez(
        path, freqs_hz=freqs, h_angles_deg=angles, v_angles_deg=angles,
        spl_h_db=np.asarray(rows_h), spl_v_db=np.asarray(rows_v),
        meta=json.dumps({"source_motion": "normal", "distance_m": 10.0}),
    )


def _row(run: Path, design: str, n: int, *, objective=1.0, fit=False,
         terms=None, size=None, mode="screen", mesh="meshfixture") -> dict:
    if size is None:
        size = _size(design)
    base_terms = {"fitness_id": "home_w1_v1", "J_v11": 3.0} if fit else {}
    if terms:
        base_terms.update(terms)
    return {
        "n": n, "ok": True, "design_hash": design, "objective": objective,
        "objective_version": 11, "mode": mode, "backend": "beat_cuda",
        "mesh_hash": mesh, "solve_hash": f"solve-{design}",
        "terms": base_terms, "size_feasibility": size,
        "created_utc": f"2026-12-11T10:0{n}:00Z",
    }


def _ndjson(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def _summary(tmp: Path, rows: list[dict]) -> Path:
    path = tmp / "runs" / "nights" / NIGHT_NAME / "summary.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return path


def _snapshot(root: Path) -> dict[str, tuple[int, str]]:
    out = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            out[str(path)] = (path.stat().st_mtime_ns,
                              hashlib.sha256(path.read_bytes()).hexdigest())
    return out


def _records(tmp: Path) -> dict[str, dict]:
    data = readout.build_readout(NIGHT_NAME, root=tmp)
    return {record["design_hash"]: record for record in data["records"]}


# ------------------------------------------------------------------ readout


def test_readout_uses_row_size_and_keeps_f_j_separate(tmp_path):
    run = _run(tmp_path, "fit_run")
    _npz(run / "designs" / "aaaaaaaaaaaa" / "response.npz")
    _npz(run / "designs" / "bbbbbbbbbbbb" / "response.npz")
    _ndjson(run / "search.ndjson", [
        _row(run, "aaaaaaaaaaaa", 0, objective=1.25, fit=True,
             terms={"J_v11": 3.5, "fit_load_status": "valid", "fit_size_status": "valid"},
             size=_size("aaaaaaaaaaaa", width=410.0, height=331.0, depth=261.0)),
        _row(run, "bbbbbbbbbbbb", 1, objective=2.5),
    ])
    _summary(tmp_path, [{"id": "job", "run_dir": str(run), "mode": "screen"}])

    records = _records(tmp_path)
    fit = records["aaaaaaaaaaaa"]
    native = records["bbbbbbbbbbbb"]
    assert fit["score_label"] == "F"
    assert fit["F"] == 1.25 and fit["J"] == 3.5
    assert fit["width_mm"] == 410.0 and fit["height_mm"] == 331.0
    assert fit["size_class"] == "<=420"
    assert fit["eligible"] is True
    assert native["score_label"] == "J_v11"
    assert native["F"] is None and native["J"] == 2.5
    assert native["size_class"] == "<=420"


def test_missing_size_is_typed_unknown_and_never_classified(tmp_path):
    run = _run(tmp_path, "no_size")
    _npz(run / "designs" / "cccccccccccc" / "response.npz")
    row = _row(run, "cccccccccccc", 0, objective=1.0)
    row["size_feasibility"] = None
    _ndjson(run / "search.ndjson", [row])
    _summary(tmp_path, [{"id": "job", "run_dir": str(run), "mode": "screen"}])

    record = _records(tmp_path)["cccccccccccc"]
    assert record["width_mm"] is None
    assert record["size_status"] == "unknown"
    assert record["size_class"] == "unknown"
    assert "no size_feasibility" in record["size_reason"]
    # Size unknown does not fabricate a class, but W1 itself can still be eligible.
    assert record["eligible"] is True


def test_size_identity_mismatch_is_unknown(tmp_path):
    run = _run(tmp_path, "bad_identity")
    _npz(run / "designs" / "dddddddddddd" / "response.npz")
    bad = _size("other_design")
    _ndjson(run / "search.ndjson", [_row(run, "dddddddddddd", 0, size=bad)])
    _summary(tmp_path, [{"id": "job", "run_dir": str(run), "mode": "screen"}])

    record = _records(tmp_path)["dddddddddddd"]
    assert record["size_class"] == "unknown"
    assert "does not match" in record["size_reason"]


def test_fit_support_present_nonvalid_disqualifies_and_absent_is_unknown(tmp_path):
    run = _run(tmp_path, "support")
    _npz(run / "designs" / "eeeeeeeeeeee" / "response.npz")
    _npz(run / "designs" / "ffffffffffff" / "response.npz")
    _ndjson(run / "search.ndjson", [
        _row(run, "eeeeeeeeeeee", 0, fit=True,
             terms={"fit_load_status": "unsupported", "fit_size_status": "valid"}),
        _row(run, "ffffffffffff", 1, fit=True, terms={}),
    ])
    _summary(tmp_path, [{"id": "job", "run_dir": str(run), "mode": "screen"}])

    records = _records(tmp_path)
    assert records["eeeeeeeeeeee"]["eligible"] is False
    assert records["ffffffffffff"]["eligible"] is True
    assert records["ffffffffffff"]["fit_load_status"] is None
    assert records["ffffffffffff"]["fit_size_status"] is None
    assert records["ffffffffffff"]["fit_support_known"] is False


def test_same_design_in_two_sources_is_not_deduplicated(tmp_path):
    run_a = _run(tmp_path, "run_a", source={"profile": "normal"})
    run_b = _run(tmp_path, "run_b", source={"profile": "ideal"})
    for run in (run_a, run_b):
        _npz(run / "designs" / "aaaaaaaaaaaa" / "response.npz")
        _ndjson(run / "search.ndjson", [_row(run, "aaaaaaaaaaaa", 0, objective=1.0)])
    _summary(tmp_path, [
        {"id": "job_a", "run_dir": str(run_a), "mode": "screen"},
        {"id": "job_b", "run_dir": str(run_b), "mode": "screen"},
    ])

    data = readout.build_readout(NIGHT_NAME, root=tmp_path)
    same = [record for record in data["records"] if record["design_hash"] == "aaaaaaaaaaaa"]
    assert len(same) == 2
    assert {record["source"] for record in same} == {"normal", "ideal"}
    assert {record["job"] for record in same} == {"job_a", "job_b"}


def test_screen_and_verify_are_separate_cohorts(tmp_path):
    run = _run(tmp_path, "screen_run")
    _npz(run / "designs" / "aaaaaaaaaaaa" / "response.npz")
    _ndjson(run / "search.ndjson", [_row(run, "aaaaaaaaaaaa", 0, objective=1.0)])
    verify = run / "verify"
    _npz(verify / "designs" / "aaaaaaaaaaaa" / "response.npz", h_half=41.0)
    _ndjson(verify / "search.ndjson",
            [_row(verify, "aaaaaaaaaaaa", 0, objective=2.0, mode="verify")])
    _summary(tmp_path, [{"id": "screen_job", "run_dir": str(run), "mode": "screen"}])

    data = readout.build_readout(NIGHT_NAME, root=tmp_path)
    by_tier = {}
    for record in data["records"]:
        by_tier.setdefault(record["tier"], []).append(record)
    assert len(by_tier["screen"]) == 1 and len(by_tier["verify"]) == 1
    text = "\n".join(readout.render(data))
    assert "## Screen" in text and "## Verify" in text
    assert "screen_job:verify" in text


def test_tie_break_is_job_then_design_and_ties_are_reported(tmp_path):
    run = _run(tmp_path, "ties")
    for design in ("aaaaaaaaaaaa", "bbbbbbbbbbbb"):
        _npz(run / "designs" / design / "response.npz")
    _ndjson(run / "search.ndjson", [
        _row(run, "bbbbbbbbbbbb", 1, objective=1.0),
        _row(run, "aaaaaaaaaaaa", 0, objective=2.0),
    ])
    _summary(tmp_path, [{"id": "z_job", "run_dir": str(run), "mode": "screen"},
                        {"id": "a_job", "run_dir": str(run), "mode": "screen"}])
    # Two summary rows point at the same run dir; the unit is kept once (job identity first).
    data = readout.build_readout(NIGHT_NAME, root=tmp_path)
    assert len(data["records"]) == 2
    ordered = sorted(data["records"], key=readout._sort_key)
    assert [record["design_hash"] for record in ordered] == ["aaaaaaaaaaaa", "bbbbbbbbbbbb"]
    text = "\n".join(readout.render(data))
    assert "tie x2" in text


def test_stdout_is_read_only_and_writes_no_report(tmp_path, capsys):
    run = _run(tmp_path, "readonly")
    _npz(run / "designs" / "aaaaaaaaaaaa" / "response.npz")
    _ndjson(run / "search.ndjson", [_row(run, "aaaaaaaaaaaa", 0, objective=1.0)])
    _summary(tmp_path, [{"id": "job", "run_dir": str(run), "mode": "screen"}])
    before = _snapshot(tmp_path)
    target = tmp_path / "READOUT.md"
    assert readout.main([NIGHT_NAME, "--root", str(tmp_path), "--stdout",
                         "--out", str(target)]) == 0
    text = capsys.readouterr().out
    assert "W1 readout" in text
    assert _snapshot(tmp_path) == before
    assert not target.exists()


# ------------------------------------------------------------------ night_status labels


def _night_run(tmp_path: Path, name: str, rows: list[dict]) -> Path:
    run = _run(tmp_path, name)
    _ndjson(run / "search.ndjson", rows)
    return run


def test_night_status_labels_f_separately_from_native_j(tmp_path):
    run = _night_run(tmp_path, "fit_status", [
        {"n": 0, "ok": True, "objective": 0.9, "objective_version": 11,
         "design_hash": "aaaaaaaaaaaa", "created_utc": "2026-12-11T10:01:00Z",
         "terms": {"fitness_id": "home_w1_v1", "J_v11": 3.1}},
        {"n": 1, "ok": True, "objective": 0.8, "objective_version": 11,
         "design_hash": "bbbbbbbbbbbb", "created_utc": "2026-12-11T10:02:00Z",
         "terms": {"fitness_id": "home_w1_v1", "J_v11": 2.9}},
    ])
    summary = {"id": "fit_job", "run_dir": str(run), "exit_code": 0, "seconds": 600,
               "start": "2026-12-11T10:00:00Z", "end": "2026-12-11T11:00:00Z"}
    truth = night.job_truth(summary, tmp_path / "runs" / "nights" / NIGHT_NAME, tmp_path)
    assert truth["score_label"] == "F"
    assert truth["best_F"] == 0.8 and truth["best_J"] == 2.9
    line = night.format_summary_row(summary, truth)
    assert "best F 0.8" in line and "native best J 2.9" in line
    assert "best J 0.8" not in line


def test_night_status_labels_native_j(tmp_path):
    run = _night_run(tmp_path, "native_status", [
        {"n": 0, "ok": True, "objective": 2.0, "objective_version": 11,
         "design_hash": "aaaaaaaaaaaa", "created_utc": "2026-12-11T10:01:00Z", "terms": {}},
        {"n": 1, "ok": True, "objective": 1.5, "objective_version": 11,
         "design_hash": "bbbbbbbbbbbb", "created_utc": "2026-12-11T10:02:00Z", "terms": {}},
    ])
    summary = {"id": "native_job", "run_dir": str(run), "exit_code": 0, "seconds": 60,
               "start": "2026-12-11T10:00:00Z", "end": "2026-12-11T11:00:00Z"}
    truth = night.job_truth(summary, tmp_path / "runs" / "nights" / NIGHT_NAME, tmp_path)
    assert truth["score_label"] == "J_v11"
    assert truth["best_F"] is None and truth["best_J"] == 1.5
    assert night.format_summary_row(summary, truth).startswith(
        "    native_job: best J 1.5, 2 evals")


def test_night_status_groups_by_canonical_brief_hash_and_score_identity(tmp_path, monkeypatch, capsys):
    from hornlab_search.objective.replay import brief_content_hash
    fit_run = _night_run(tmp_path, "fit_group", [
        {"n": 0, "ok": True, "objective": 0.8, "objective_version": 11,
         "design_hash": "aaaaaaaaaaaa", "terms": {"fitness_id": "home_w1_v1", "J_v11": 2.9}},
    ])
    native_run = _night_run(tmp_path, "native_group", [
        {"n": 0, "ok": True, "objective": 2.0, "objective_version": 11,
         "design_hash": "bbbbbbbbbbbb", "terms": {}},
    ])
    _summary(tmp_path, [
        {"id": "fit_job", "run_dir": str(fit_run)},
        {"id": "native_job", "run_dir": str(native_run)},
    ])
    monkeypatch.setattr(night, "REPO", tmp_path)
    monkeypatch.setattr(night, "_live_jobs", lambda: [])
    assert night.main(["--since-hours", "100000", "--top", "3"]) == 0
    text = capsys.readouterr().out
    expected = brief_content_hash(BRIEF)
    assert f"brief {expected[:12]}" in text
    assert "| F (comparable only within this cohort)" in text
    assert "| J_v11 (comparable only within this cohort)" in text


def test_night_status_and_readout_do_not_modify_run_artifacts(tmp_path, monkeypatch, capsys):
    run = _night_run(tmp_path, "readonly_status", [
        {"n": 0, "ok": True, "objective": 0.9, "objective_version": 11,
         "design_hash": "aaaaaaaaaaaa", "terms": {"fitness_id": "home_w1_v1", "J_v11": 3.1}},
    ])
    _npz(run / "designs" / "aaaaaaaaaaaa" / "response.npz")
    _summary(tmp_path, [{"id": "job", "run_dir": str(run)}])
    before = _snapshot(tmp_path)
    night.job_truth({"id": "job", "run_dir": str(run)},
                    tmp_path / "runs" / "nights" / NIGHT_NAME, tmp_path)
    monkeypatch.setattr(night, "REPO", tmp_path)
    monkeypatch.setattr(night, "_live_jobs", lambda: [])
    night.main(["--since-hours", "100000", "--top", "3"])
    readout.main([NIGHT_NAME, "--root", str(tmp_path), "--stdout"])
    capsys.readouterr()
    assert _snapshot(tmp_path) == before
