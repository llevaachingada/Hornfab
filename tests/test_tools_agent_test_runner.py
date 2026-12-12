"""Focused contract checks for the test runner; no pytest subprocess is launched."""
import pytest

from tools.agent import test_runner as runner


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setattr(runner, "python_exe", lambda: tmp_path / "python")
    monkeypatch.setattr(runner, "target_files", lambda name: (["tests/test_example.py"], []))
    monkeypatch.setattr(runner, "live_holder", lambda: None)
    monkeypatch.setattr(runner, "LOCK_PATH", tmp_path / "missing.lock")
    monkeypatch.setattr(runner, "JUNIT_DIR", tmp_path / "junit")


@pytest.mark.parametrize("workers", [None, 1, 2, 3, 4])
def test_target_worker_argv(monkeypatch, workers):
    calls = []
    monkeypatch.setattr(runner, "run", lambda argv, **kwargs: calls.append(argv) or 5)
    args = ["--target", "core"] + ([] if workers is None else ["--workers", str(workers)])
    assert runner.main(args) == 5
    command = calls[0]
    assert runner.SELECTION in command and "no:cacheprovider" in command
    assert "--durations=10" in command
    if workers and workers > 1:
        assert command[command.index("-n") + 1] == str(workers)
        assert command[command.index("--dist") + 1] == "loadscope"
    else:
        assert "-n" not in command


@pytest.mark.parametrize("workers", [0, -1, 5])
def test_target_invalid_workers(workers):
    with pytest.raises(SystemExit) as exc:
        runner.main(["--target", "core", "--workers", str(workers)])
    assert exc.value.code == 2


def test_native_rejects_parallel():
    with pytest.raises(SystemExit) as exc:
        runner.main(["--target", "native", "--workers", "2"])
    assert exc.value.code == 2
    assert "-n" not in runner.targeted_argv("native", 10)


def test_dry_run_holder_never_runs_or_writes(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(runner, "live_holder", lambda: {"pid": 1})
    monkeypatch.setattr(runner, "describe_lock", lambda holder: "live")
    monkeypatch.setattr(runner, "run", lambda *a, **kw: pytest.fail("ran pytest"))
    assert runner.main(["--target", "core", "--workers", "2", "--dry-run"]) == 0
    output = capsys.readouterr().out
    assert "live full-suite holder" in output and "-n 2" in output
    assert all(f"{k}=1" in output for k in runner.THREAD_CAPS)
    assert not runner.LOCK_PATH.exists() and not runner.JUNIT_DIR.exists()
    assert runner.main(["--target", "core", "--workers", "2"]) == runner.LOCK_EXIT


@pytest.mark.parametrize("workers", [None, 1, 2, 3, 4])
def test_mapped_offline_and_mixed(workers, capsys):
    suffix = [] if workers is None else ["--workers", str(workers)]
    assert runner.main(["--mapped", "--changed", "tests/test_example.py", *suffix]) == 0
    output = capsys.readouterr().out
    assert ("-n " in output) == bool(workers and workers > 1)
    assert runner.main(["--mapped", "--changed", "hornlab_search/solve/foo.py", *suffix]) == 0
    output = capsys.readouterr().out
    assert "NATIVE CATEGORY REQUIRED" in output and 'native' in output
    assert ("-n " in output) == bool(workers and workers > 1)


def test_mapped_restrictions_and_full(capsys):
    assert runner.main(["--mapped", "--changed", "tests/test_example.py", "--workers", "5"]) == 2
    assert runner.main(["--mapped", "--changed", "hornlab_search/mesh/a.py", "--workers", "2"]) == 2
    for value in (None, 7):
        args = ["--mapped", "--changed", "pyproject.toml"]
        if value:
            args += ["--workers", str(value)]
        assert runner.main(args) == 0
        result = capsys.readouterr()
        assert "test_runner.py" in result.out and "--full" in result.out
        assert f"--workers {value or 6}" in result.out
        assert ("warning" in result.err) == (value == 7)


def test_full_defaults_and_warning(capsys):
    assert runner.main(["--full", "--dry-run"]) == 0
    result = capsys.readouterr()
    assert "-n 6" in result.out
    assert all(f"{k}=1" in result.out for k in runner.THREAD_CAPS)
    assert not runner.JUNIT_DIR.exists() and not runner.LOCK_PATH.exists()
    assert runner.main(["--full", "--workers", "7", "--dry-run"]) == 0
    result = capsys.readouterr()
    assert "-n 7" in result.out and "warning" in result.err
