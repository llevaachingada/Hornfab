"""D-11 run provenance sidecar (Phase 1.5).

Pins the sidecar contract: ``<run_dir>/provenance.json`` schema
``hornfab-run-provenance-v1`` with one ``starts`` entry per start or resume. Git is never allowed
to break a run: a failed call records null plus a reason. ``run.json`` keys are not touched.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from hornlab_search.search import rundir


class _Proc:
    def __init__(self, returncode: int, stdout: str = "", stderr: str = "") -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def _fake_git(monkeypatch, mapping):
    calls = []

    def run(cmd, **kwargs):
        calls.append(list(cmd))
        key = " ".join(cmd[1:])
        for prefix, result in mapping.items():
            if key.startswith(prefix):
                if isinstance(result, Exception):
                    raise result
                return result
        if cmd[1] == "status":
            return _Proc(0, "")
        return _Proc(0, "")

    monkeypatch.setattr(subprocess, "run", run)
    return calls


def _cfg(tmp_path: Path, *, band_lo: float = 350.0, brief_path: str | None = None):
    brief_raw = {
        "name": "home_test",
        "target": {"band_lo_hz": band_lo},
        "objective": {"weights": {"flat": 1.0}},
    }
    if brief_path is not None:
        brief_raw["path"] = brief_path
    return SimpleNamespace(
        raw={"name": "cfg", "family": "FREEFORM"},
        brief=SimpleNamespace(raw=brief_raw, name="home_test", objective_version=11),
        generator={"name": "grid", "rows": {"type": "beak_v1"}},
    )


def _entries(run_dir: Path) -> dict:
    return json.loads((run_dir / "provenance.json").read_text(encoding="utf-8"))


def test_clean_repo_writes_one_entry_with_schema(tmp_path, monkeypatch):
    run_dir = tmp_path / "run-clean"
    _fake_git(monkeypatch, {
        "status --porcelain": _Proc(0, ""),
        "rev-parse --abbrev-ref HEAD": _Proc(0, "task/closeout-scorer-queue-2026-12-10\n"),
        "rev-parse HEAD": _Proc(0, "0123456789abcdef0123456789abcdef01234567\n"),
    })
    entry = rundir.write_run_provenance(run_dir, _cfg(tmp_path), event="start",
                                        root=tmp_path)
    payload = _entries(run_dir)
    assert payload["schema"] == "hornfab-run-provenance-v1"
    assert len(payload["starts"]) == 1
    assert payload["starts"][0] == entry
    assert entry["event"] == "start"
    assert entry["git_head"] == "0123456789abcdef0123456789abcdef01234567"
    assert entry["git_branch"] == "task/closeout-scorer-queue-2026-12-10"
    assert entry["dirty"] is False
    assert entry["dirty_paths"] == []
    assert entry["porcelain_sha256"] == hashlib.sha256(b"").hexdigest()
    assert entry["config_sha"] == rundir.config_sha({"name": "cfg", "family": "FREEFORM"})
    assert entry["sys_executable"]
    assert entry["sys_prefix"]
    assert Path(entry["hornlab_search_file"]).name == "__init__.py"
    assert Path(entry["hornlab_search_file"]).parent.name == "hornlab_search"
    assert entry["utc"]
    assert "run.json" not in {p.name for p in run_dir.iterdir()}


def test_dirty_repo_records_tracked_scoped_paths_only(tmp_path, monkeypatch):
    run_dir = tmp_path / "run-dirty"
    status = (
        " M hornlab_search/search/rundir.py\n"
        " M tools/agent/test_runner.py\n"
        " M docs/CONTINUITY.md\n"
        "?? scratch/closeout_code_2026-12-10/beak_probe.py\n"
        " D examples/briefs/gone.yaml\n"
    )
    _fake_git(monkeypatch, {
        "status --porcelain": _Proc(0, status),
        "rev-parse --abbrev-ref HEAD": _Proc(0, "main\n"),
        "rev-parse HEAD": _Proc(0, "f" * 40 + "\n"),
    })
    entry = rundir.write_run_provenance(run_dir, _cfg(tmp_path), event="start", root=tmp_path)
    assert entry["dirty"] is True
    assert entry["porcelain_sha256"] == hashlib.sha256(status.encode()).hexdigest()
    assert entry["dirty_paths"] == [
        "D examples/briefs/gone.yaml",
        "M hornlab_search/search/rundir.py",
        "M tools/agent/test_runner.py",
    ]
    assert "docs/CONTINUITY.md" not in " ".join(entry["dirty_paths"])
    assert "scratch/" not in " ".join(entry["dirty_paths"])


def test_resume_appends_a_second_entry(tmp_path, monkeypatch):
    run_dir = tmp_path / "run-resume"
    _fake_git(monkeypatch, {
        "status --porcelain": _Proc(0, " M hornlab_search/search/cma.py\n"),
        "rev-parse --abbrev-ref HEAD": _Proc(0, "main\n"),
        "rev-parse HEAD": _Proc(0, "a" * 40 + "\n"),
    })
    rundir.write_run_provenance(run_dir, _cfg(tmp_path), event="start", root=tmp_path)
    rundir.write_run_provenance(run_dir, _cfg(tmp_path), event="resume", root=tmp_path)
    starts = _entries(run_dir)["starts"]
    assert [entry["event"] for entry in starts] == ["start", "resume"]
    assert len(starts) == 2


def test_git_failure_is_recorded_and_never_raises(tmp_path, monkeypatch):
    run_dir = tmp_path / "run-nogit"
    _fake_git(monkeypatch, {
        "status --porcelain": FileNotFoundError("git missing"),
        "rev-parse --abbrev-ref HEAD": FileNotFoundError("git missing"),
        "rev-parse HEAD": FileNotFoundError("git missing"),
    })
    entry = rundir.write_run_provenance(run_dir, _cfg(tmp_path), event="start", root=tmp_path)
    assert entry["dirty"] is None
    assert entry["git_head"] is None
    assert entry["git_branch"] is None
    assert entry["porcelain_sha256"] is None
    assert entry["dirty_paths"] == []
    assert entry["git_error"]
    assert len(_entries(run_dir)["starts"]) == 1


def test_nonzero_git_exit_is_a_recorded_failure(tmp_path, monkeypatch):
    run_dir = tmp_path / "run-badgit"

    def run(cmd, **kwargs):
        if cmd[1] == "status":
            return _Proc(128, "", "fatal: not a git repository")
        return _Proc(128, "", "fatal: not a git repository")

    monkeypatch.setattr(subprocess, "run", run)
    entry = rundir.write_run_provenance(run_dir, _cfg(tmp_path), event="start", root=tmp_path)
    assert entry["dirty"] is None
    assert entry["git_error"]
    assert len(_entries(run_dir)["starts"]) == 1


def test_generators_tree_hash_is_path_and_content_sensitive(tmp_path, monkeypatch):
    run_dir = tmp_path / "run-tree"
    _fake_git(monkeypatch, {})
    gen = tmp_path / "hornlab_search" / "design" / "generators"
    gen.mkdir(parents=True)
    (gen / "a.py").write_text("A = 1\n", encoding="utf-8")
    first = rundir.write_run_provenance(run_dir, _cfg(tmp_path), event="start", root=tmp_path)
    (gen / "b.py").write_text("B = 2\n", encoding="utf-8")
    second = rundir.write_run_provenance(run_dir, _cfg(tmp_path), event="resume", root=tmp_path)
    assert first["generators_tree_sha256"]
    assert second["generators_tree_sha256"] != first["generators_tree_sha256"]


def test_missing_generator_tree_is_null_with_reason(tmp_path, monkeypatch):
    run_dir = tmp_path / "run-notree"
    _fake_git(monkeypatch, {})
    entry = rundir.write_run_provenance(run_dir, _cfg(tmp_path), event="start", root=tmp_path)
    assert entry["generators_tree_sha256"] is None
    assert entry["generators_tree_reason"]


def test_family_digest_uses_the_generator_module(tmp_path, monkeypatch):
    run_dir = tmp_path / "run-family"
    _fake_git(monkeypatch, {})
    entry = rundir.write_run_provenance(run_dir, _cfg(tmp_path), event="start", root=tmp_path)
    # beak_v1 has an implementation_digest; it must be the 64-hex digest, not a placeholder.
    assert isinstance(entry["family_digest"], str)
    assert len(entry["family_digest"]) == 64
    assert entry["family_digest_reason"] is None


def test_family_digest_null_with_reason_without_a_generator(tmp_path, monkeypatch):
    run_dir = tmp_path / "run-nogen"
    _fake_git(monkeypatch, {})
    cfg = _cfg(tmp_path)
    cfg.generator = None
    entry = rundir.write_run_provenance(run_dir, cfg, event="start", root=tmp_path)
    assert entry["family_digest"] is None
    assert entry["family_digest_reason"] == "config has no generator block"


def test_brief_content_hash_ignores_path_but_tracks_content(tmp_path, monkeypatch):
    _fake_git(monkeypatch, {})
    rel = rundir.write_run_provenance(tmp_path / "r1", _cfg(tmp_path, brief_path="a.yaml"),
                                      event="start", root=tmp_path)
    absolute = rundir.write_run_provenance(
        tmp_path / "r2", _cfg(tmp_path, brief_path=str(tmp_path / "a.yaml")),
        event="start", root=tmp_path)
    other_band = rundir.write_run_provenance(tmp_path / "r3", _cfg(tmp_path, band_lo=300.0),
                                             event="start", root=tmp_path)
    assert rel["brief_content_hash"] == absolute["brief_content_hash"]
    assert other_band["brief_content_hash"] != rel["brief_content_hash"]


def test_dict_brief_matches_the_real_config_shape_and_stays_path_free(tmp_path, monkeypatch):
    # ``hornlab_search.config.Config.brief`` is a plain dict, not a Brief object: pin that shape.
    _fake_git(monkeypatch, {})
    def cfg(path):
        return SimpleNamespace(
            raw={"name": "cfg", "family": "FREEFORM"},
            brief={"name": "b", "path": path, "target": {"band_lo_hz": 350.0}},
            generator=None,
        )
    rel = rundir.write_run_provenance(tmp_path / "r1", cfg("a.yaml"), event="start",
                                      root=tmp_path)
    absolute = rundir.write_run_provenance(tmp_path / "r2", cfg(str(tmp_path / "a.yaml")),
                                           event="start", root=tmp_path)
    assert rel["brief_content_hash"]
    assert rel["brief_content_hash"] == absolute["brief_content_hash"]


def test_second_write_never_duplicates_or_drops_earlier_entries(tmp_path, monkeypatch):
    run_dir = tmp_path / "run-many"
    _fake_git(monkeypatch, {})
    for index in range(3):
        rundir.write_run_provenance(run_dir, _cfg(tmp_path), event=f"event{index}",
                                    root=tmp_path)
    starts = _entries(run_dir)["starts"]
    assert [entry["event"] for entry in starts] == ["event0", "event1", "event2"]


def test_write_failure_returns_none_without_raising(tmp_path, monkeypatch):
    _fake_git(monkeypatch, {})
    blocker = tmp_path / "blocked"
    blocker.write_text("not a directory", encoding="utf-8")
    assert rundir.write_run_provenance(blocker / "run", _cfg(tmp_path), event="start",
                                       root=tmp_path) is None
