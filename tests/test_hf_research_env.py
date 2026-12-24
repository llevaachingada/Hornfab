"""A0: offline tests for tools/hf/research_env.py (worktree import, canonical roots, GPU lock,
provenance). The lock is exercised against a temp runs root; the canonical root is never touched.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOL = REPO_ROOT / "tools" / "hf" / "research_env.py"

_spec = importlib.util.spec_from_file_location("hf_research_env", TOOL)
env = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(env)


def test_canonical_roots_are_the_canonical_checkout():
    roots = env.canonical_roots()
    assert roots["runs"] == Path(r"C:\Users\hunte\Hrns\hornlab-search\runs")
    assert roots["cache"] == Path(r"C:\Users\hunte\Hrns\hornlab-search\cache")
    assert env.CANONICAL_RUNS == roots["runs"]
    assert env.CANONICAL_CACHE == roots["cache"]


def test_assert_worktree_import_accepts_the_worktree(tmp_path, monkeypatch):
    import hornlab_search

    fake = tmp_path / "wt" / "hornlab_search" / "__init__.py"
    monkeypatch.setattr(hornlab_search, "__file__", str(fake))
    assert env.assert_worktree_import(tmp_path / "wt") == fake


def test_assert_worktree_import_rejects_the_canonical_checkout(monkeypatch):
    import hornlab_search

    fake = Path(r"C:\Users\hunte\Hrns\hornlab-search\hornlab_search\__init__.py")
    monkeypatch.setattr(hornlab_search, "__file__", str(fake))
    with pytest.raises(RuntimeError, match="not under the research worktree"):
        env.assert_worktree_import(Path(r"C:\tmp\wt"))


@pytest.mark.parametrize("value", [None, "", "warn", "off"])
def test_gpu_job_refuses_without_refuse_policy(monkeypatch, tmp_path, value):
    if value is None:
        monkeypatch.delenv("HORNLAB_GPU_LOCK", raising=False)
    else:
        monkeypatch.setenv("HORNLAB_GPU_LOCK", value)
    with pytest.raises(RuntimeError, match="HORNLAB_GPU_LOCK must be 'refuse'"):
        with env.gpu_job("test job", runs_root=tmp_path):
            pass
    assert not (tmp_path / ".gpu.lock").exists()


def test_gpu_job_takes_and_releases_the_temp_lock(monkeypatch, tmp_path):
    monkeypatch.setenv("HORNLAB_GPU_LOCK", "refuse")
    with env.gpu_job("pytest temp job", runs_root=tmp_path):
        lock = tmp_path / ".gpu.lock"
        assert lock.exists()
        assert json.loads(lock.read_text(encoding="utf-8"))["command"] == "pytest temp job"
    assert not (tmp_path / ".gpu.lock").exists()


def test_gpu_job_refuses_a_live_holder(monkeypatch, tmp_path):
    monkeypatch.setenv("HORNLAB_GPU_LOCK", "refuse")
    (tmp_path / ".gpu.lock").write_text(
        json.dumps({"pid": __import__("os").getpid(), "user": "u",
                    "command": "night", "start_time": "2026-12-11T00:00:00"}),
        encoding="utf-8",
    )
    from hornlab_search.search.gpulock import GpuBusyError

    with pytest.raises(GpuBusyError):
        with env.gpu_job("blocked job", runs_root=tmp_path):
            pass
    assert (tmp_path / ".gpu.lock").exists()  # the live holder's lock is never removed


def test_write_provenance_records_head_diff_shas_and_env(monkeypatch, tmp_path):
    head = "a" * 40
    diff_bytes = b"diff --git a/x b/x\n+changed\n"

    def fake_git(args, cwd):
        if args[:2] == ["rev-parse", "HEAD"]:
            return subprocess.CompletedProcess(["git", *args], 0, head.encode(), b"")
        if args[:2] == ["diff", "HEAD"]:
            return subprocess.CompletedProcess(["git", *args], 0, diff_bytes, b"")
        raise AssertionError(args)

    monkeypatch.setattr(env, "_run_git", fake_git)
    for name in env.BLAS_ENV_VARS:
        monkeypatch.setenv(name, "1")

    out = tmp_path / "prov"
    path = env.write_provenance(
        out, "python -m hornlab_search.cli selftest", 
        extra={"code_root": tmp_path, "started_utc": "2026-12-11T00:00:00+00:00"},
    )
    assert path.parent == out
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["schema"] == env.PROVENANCE_SCHEMA
    assert payload["command"] == "python -m hornlab_search.cli selftest"
    assert payload["code_root"] == str(Path(tmp_path).resolve())
    assert payload["git_head"] == head
    assert payload["dirty_diff_sha256"] == hashlib.sha256(diff_bytes).hexdigest()
    assert payload["started_utc"] == "2026-12-11T00:00:00+00:00"
    assert payload["ended_utc"]
    assert payload["executable"]
    assert payload["blas_env"] == {name: "1" for name in env.BLAS_ENV_VARS}
    assert isinstance(payload["argv"], list)
    assert payload["lib_shas"]["hornlab_search"]
    assert payload["extra"] == {}


def test_write_provenance_survives_a_non_repo(monkeypatch, tmp_path):
    def boom(args, cwd):
        raise FileNotFoundError("git not found")

    monkeypatch.setattr(env, "_run_git", boom)
    path = env.write_provenance(tmp_path / "prov", "job", extra={"code_root": tmp_path})
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["git_head"] == "unknown"
    assert payload["dirty_diff_sha256"] == "unknown"
