"""WO-R4: append-only live reload, the identity pin, and the typed verify refusal readout.

The live-queue contract (2026-11-16) let an edit to the night file change, remove or reorder a job
that had already run or was running; only re-running was prevented. WO-R4 makes the reload
append-only around the finished frontier: a started or finished job keeps its exact definition, its
position relative to pending jobs, and its id. Pending jobs stay free — that is the operator's lever.

The identity pin is the other half: the night's first gate job writes git HEAD + the dirty-tree
digest of ``hornlab_search/**`` + the installed BEAT/mesher source fingerprints + the toolchain
snapshot, and every later gate refuses on a mismatch instead of solving with unknown code.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

import tools.run_campaign_night as night

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "docs" / "evidence" / "campaign_rev6_2026-12-12" / "queue" / "gate.py"


class HookRunner:
    """Fake runner: hygiene is a no-op and the job just returns 0 (nothing is launched)."""

    def __init__(self, hooks=None):
        self.hooks = dict(hooks or {})
        self.ran: list[str] = []

    def pre_hygiene(self, job, log_path):
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text("pre\n", encoding="utf-8")
        return {"baseline_mb": None, "note": ""}

    def run(self, job, log_path):
        self.ran.append(job.id)
        hook = self.hooks.get(job.id)
        if hook:
            hook()
        return 0, False

    def post_hygiene(self, job, log_path):
        return {"after_mb": None, "peak_mb": None, "note": ""}


def _write(path: Path, jobs, *, name: str = "rev6_t") -> None:
    lines = [f"night: {name}", "jobs:"]
    for job in jobs:
        if isinstance(job, str):
            lines.append(f"  - {{id: {job}, kind: command, argv: [python, -c, pass]}}")
        else:
            job_id, marker = job
            lines.append(f"  - {{id: {job_id}, kind: command, "
                         f"argv: [python, -c, 'open(r\"{marker}\", \"a\").close()']}}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _run(tmp_path: Path, night_file: Path, runner, **kw):
    plan = night.load_night(night_file, repo_root=tmp_path)
    runs_root = tmp_path / "runs"
    night.run_night(plan, repo_root=tmp_path, runs_root=runs_root, runner=runner,
                    control_poll_s=0.01, **kw)
    return runs_root / "nights" / plan.night


def _log(night_dir: Path) -> str:
    return (night_dir.parents[1] / "overnight" / f"queue_{night_dir.name}.log").read_text(
        encoding="utf-8")


def test_appending_a_pending_job_is_admitted(tmp_path):
    night_file = tmp_path / "n.yaml"
    _write(night_file, ["a", "b"])
    runner = HookRunner({"a": lambda: _write(night_file, ["a", "b", "c"])})
    _run(tmp_path, night_file, runner)
    assert runner.ran == ["a", "b", "c"]


def test_editing_a_finished_job_is_refused_and_the_old_plan_continues(tmp_path):
    night_file = tmp_path / "n.yaml"
    marker = tmp_path / "marker_a.txt"
    _write(night_file, [("a", marker), "b"])

    def edit_done():
        # same id, different definition (the marker path moved)
        _write(night_file, [("a", tmp_path / "changed.txt"), "b"])

    runner = HookRunner({"a": edit_done})
    night_dir = _run(tmp_path, night_file, runner)
    log = _log(night_dir)
    assert "RELOAD REFUSED (keeping previous plan): append-only" in log
    assert "changed its definition" in log
    # the night still ran to completion on the kept plan
    assert runner.ran == ["a", "b"]
    assert json.loads((night_dir / "queue_state.json").read_text(encoding="utf-8"))["state"] == "done"


def test_removing_a_finished_job_is_refused(tmp_path):
    night_file = tmp_path / "n.yaml"
    _write(night_file, ["a", "b", "c"])
    runner = HookRunner({"b": lambda: _write(night_file, ["b", "c"])})
    _run(tmp_path, night_file, runner)
    assert runner.ran == ["a", "b", "c"]


def test_reordering_a_finished_job_past_a_pending_job_is_refused(tmp_path):
    night_file = tmp_path / "n.yaml"
    _write(night_file, ["a", "b", "c"])
    runner = HookRunner({"a": lambda: _write(night_file, ["b", "a", "c"])})
    night_dir = _run(tmp_path, night_file, runner)
    assert "reordered after pending job" in _log(night_dir)
    # the kept plan keeps the original order after the finished job
    assert runner.ran == ["a", "b", "c"]


def test_editing_or_reordering_pending_jobs_stays_allowed(tmp_path):
    night_file = tmp_path / "n.yaml"
    _write(night_file, ["a", "b", "c"])
    runner = HookRunner({"a": lambda: _write(night_file, ["a", "c", "b"])})
    _run(tmp_path, night_file, runner)
    assert runner.ran == ["a", "c", "b"]


def test_malformed_edit_keeps_the_previous_plan(tmp_path):
    night_file = tmp_path / "n.yaml"
    _write(night_file, ["a", "b"])
    runner = HookRunner({"a": lambda: night_file.write_text("night: rev6_t\njobs: [ {id: x",
                                                           encoding="utf-8")})
    night_dir = _run(tmp_path, night_file, runner)
    assert runner.ran == ["a", "b"]
    assert "RELOAD FAILED" in _log(night_dir)


def test_restart_after_a_dead_runner_reads_queue_state_and_skips_done_jobs(tmp_path):
    night_file = tmp_path / "n.yaml"
    _write(night_file, ["a", "b"])
    plan = night.load_night(night_file, repo_root=tmp_path)
    night_dir = tmp_path / "runs" / "nights" / plan.night
    night_dir.mkdir(parents=True)
    (night_dir / "queue_state.json").write_text(json.dumps({
        "night": plan.night, "night_file": str(night_file), "state": "running",
        "updated": "2026-12-11T00:00:00Z", "done": ["a"], "running": None,
        "pending": ["b"]}), encoding="utf-8")

    runner = HookRunner()
    night.run_night(plan, repo_root=tmp_path, runs_root=tmp_path / "runs", runner=runner,
                    control_poll_s=0.01)
    assert runner.ran == ["b"], "a finished job must never be re-run after a restart"
    assert "RESUME: 1 job(s) already done, not re-run: a" in _log(night_dir)
    state = json.loads((night_dir / "queue_state.json").read_text(encoding="utf-8"))
    assert state["done"] == ["a", "b"]


# ------------------------------------------------------------------ typed verify refusal readout

@pytest.mark.parametrize("text,expected", [
    ("verify FAILED: 2 design hash(es) have no ok row in runs/x/search.ndjson: aa, bb",
     night.STOP_REFUSED_NO_ELIGIBLE),
    ("verify FAILED: no successful evaluation to verify", night.STOP_REFUSED_NO_ELIGIBLE),
    ("verify REFUSED: --verify-dir runs/v already holds rows from backend(s) cpu", night.STOP_REFUSED),
])
def test_verify_refusals_are_typed_not_failures(text, expected):
    got = night.classify_stop_reason(2, False, night.STATUS_FAILED, [text])
    assert got == expected
    assert got != night.STOP_ERROR_LINE


def test_a_real_crash_still_classifies_as_a_crash():
    tail = ["Traceback (most recent call last):", "RuntimeError: boom"]
    assert night.classify_stop_reason(2, False, night.STATUS_FAILED, tail) == night.STOP_TRACEBACK


# ------------------------------------------------------------------------------- identity pin

def _gate_module():
    """Load the queue gate by path (it lives in evidence, not in the package)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("rev6_queue_gate", GATE)
    module = importlib.util.module_from_spec(spec)
    sys.modules["rev6_queue_gate"] = module
    spec.loader.exec_module(module)
    return module


def _fixed_identity(monkeypatch, gate, *, head="a" * 40, dirty="d1", beat="b1", mesher="m1"):
    monkeypatch.setattr(gate, "identity_payload",
                        lambda: _fixed_payload(head=head, dirty=dirty, beat=beat, mesher=mesher))


def _fixed_payload(*, head, dirty, beat, mesher):
    return {"schema": "rev6-identity-pin-v1", "git_head": head, "git_branch": "rev6-test",
            "search_dirty": {"paths": ["hornlab_search/x.py"], "digest": dirty},
            "packages": {"hornlab_beat_bem": {"module": "hornlab_beat_bem", "sha256": beat},
                         "hornlab_mesher": {"module": "hornlab_mesher", "sha256": mesher}},
            "toolchain": {"present": True, "sha256": "t1"}}


def test_identity_pin_writes_then_passes_then_fails_closed_on_a_tree_change(tmp_path, monkeypatch):
    gate = _gate_module()
    _fixed_identity(monkeypatch, gate)
    pin = tmp_path / "identity_pin.json"

    first = gate.main(["identity", "--pin", "--out", str(pin)])
    assert first == 0
    pinned = json.loads(pin.read_text(encoding="utf-8"))
    assert pinned["schema"] == "rev6-identity-pin-v1"
    assert pinned["git_head"] == "a" * 40
    assert pinned["created_utc"]
    assert set(pinned["packages"]) == {"hornlab_beat_bem", "hornlab_mesher"}

    assert gate.main(["identity", "--out", str(pin)]) == 0

    # the code moves under the night: same HEAD, edited hornlab_search file
    _fixed_identity(monkeypatch, gate, dirty="d2")
    assert gate.main(["identity", "--out", str(pin)]) == 75

    # a different BEAT build is a different identity too
    _fixed_identity(monkeypatch, gate, beat="b2")
    assert gate.main(["identity", "--out", str(pin)]) == 75


def test_identity_without_a_pin_refuses_instead_of_guessing(tmp_path, monkeypatch):
    gate = _gate_module()
    _fixed_identity(monkeypatch, gate)
    missing = tmp_path / "absent.json"
    assert gate.main(["identity", "--out", str(missing)]) == 75
    assert not missing.exists()
