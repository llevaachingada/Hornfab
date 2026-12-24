"""Slice E/F backend: installed plan reviews, argv builders, worker receipts (handoff §§6–8).

No real solver runs here: the worker's session runner is injected, GPU authorization is
monkeypatched, and every dispatch assertion goes through the plan/jobs builders.  Real-artifact
tests skip cleanly when the reference campaign is absent.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "system"))

from hornlab_search.gui import data_installed_library as LIB  # noqa: E402
from hornlab_search.gui import data_installed_plan as PLAN  # noqa: E402
from hornlab_search.gui.jobs import Job, JobError, JobManager  # noqa: E402

CASES = REPO / "system_runs" / "campaign_home_2026-12-11_epw8" / "cases"
X04_P80 = CASES / "40a696512195__10in_28L__spacing220_p80" / "case"
pytestmark = pytest.mark.skipif(not (X04_P80 / "case.json").is_file(),
                                reason="reference installed campaign not present")
#: The offline fixture bundle carries the p80 case but not the stored p120 solve.
needs_p120 = pytest.mark.skipif(
    not (CASES / "40a696512195__10in_28L__spacing220_p120" / "case" / "fields.npz").is_file(),
    reason="the stored p120 reference solve is not in this checkout")


def _ref80() -> str:
    rows, _ = LIB.scan_case_rows(REPO)
    return next(r["ref"] for r in rows
                if r["physical_identity"] and r["physical_identity"].startswith("e980b2832663"))


def _draft(projection=120):
    return {"clone_ref": _ref80(), "box": "10in_28L", "model": "full", "grid": "full",
            "placement": {"kind": "spacing", "spacing_mm": 220, "projection_mm": projection}}


@needs_p120
def test_plan_clone_to_p120_finds_exact_stored_hit(tmp_path):
    out = PLAN.installed_plan(REPO, {"draft": _draft(120)}, runs_root=tmp_path)
    assert out["ok"] is True
    summary = out["summary"]
    assert summary["exact_hit"] is True and summary["needs_build"] is False
    assert summary["reuse"][0]["result_state"] == "solved"
    assert [round(v, 3) for v in summary["pose_offset_mm"]] == [0.0, -101.919, 120.0]
    assert (PLAN.reviews_dir(tmp_path) / f"{out['review_id']}.json").is_file()


def test_plan_clone_identical_adopts_stored_identity(tmp_path):
    out = PLAN.installed_plan(REPO, {"draft": _draft(80)}, runs_root=tmp_path)
    assert out["ok"] is True
    assert out["summary"]["physical_identity"].startswith("e980b2832663")
    assert out["summary"]["identity_source"] == "stored_case"


def test_plan_rejects_unknown_box(tmp_path):
    draft = _draft(80)
    draft["box"] = "bogus"
    with pytest.raises(LIB.LibraryArgError):
        PLAN.installed_plan(REPO, {"draft": draft}, runs_root=tmp_path)


def test_review_drift_is_refused(tmp_path):
    out = PLAN.installed_plan(REPO, {"draft": _draft(90)}, runs_root=tmp_path)
    review_path = PLAN.reviews_dir(tmp_path) / f"{out['review_id']}.json"
    review = json.loads(review_path.read_text(encoding="utf-8"))
    review["draft"]["placement"]["projection_mm"] = 95
    review_path.write_text(json.dumps(review), encoding="utf-8")
    with pytest.raises(LIB.LibraryArgError, match="Assembly changed"):
        PLAN.validate_review(REPO, tmp_path, out["review_id"], solve=False)


def test_bem_argv_requires_authorization_and_approval_is_once(tmp_path, monkeypatch):
    from hornlab_search.gui import data_hw_stage as HWS

    out = PLAN.installed_plan(REPO, {"draft": _draft(90)}, runs_root=tmp_path)
    review_id = out["review_id"]
    monkeypatch.setattr(HWS, "authorization_state",
                        lambda root: {"allowed": False, "reason": "not authorized in test"})
    with pytest.raises(LIB.LibraryArgError, match="not authorized"):
        PLAN.installed_bem_argv(REPO, tmp_path, {"review_id": review_id})
    monkeypatch.setattr(HWS, "authorization_state", lambda root: {"allowed": True})
    argv, gpu = PLAN.installed_bem_argv(REPO, tmp_path, {"review_id": review_id})
    assert gpu is True and argv[2] == "solve" and argv[3] == review_id
    PLAN.stamp_approval(tmp_path, review_id, "job-1")
    with pytest.raises(LIB.LibraryArgError, match="already approved"):
        PLAN.installed_bem_argv(REPO, tmp_path, {"review_id": review_id})


@needs_p120
def test_worker_reuses_stored_hit_without_calling_runner(tmp_path):
    import gui_installed_job as worker

    out = PLAN.installed_plan(REPO, {"draft": _draft(120)}, runs_root=tmp_path)
    calls = []

    def runner(selection, **kwargs):
        calls.append(kwargs)
        raise AssertionError("runner must not be called for a stored hit")

    receipt = worker.execute_review(out["review_id"], "build", tmp_path, root=REPO, runner=runner)
    assert receipt["status"] == "reused_existing" and calls == []
    on_disk = json.loads((tmp_path / "gui_installed" / "receipts" / f"{out['review_id']}.json").read_text())
    assert on_disk["status"] == "reused_existing" and on_disk["result_ref"]


def test_worker_bad_success_is_failed_not_solved(tmp_path, monkeypatch):
    import gui_installed_job as worker
    from hornlab_search.gui import data_hw_stage as HWS

    monkeypatch.setattr(HWS, "authorization_state", lambda root: {"allowed": True})
    out = PLAN.installed_plan(REPO, {"draft": _draft(90)}, runs_root=tmp_path)
    PLAN.stamp_approval(tmp_path, out["review_id"], "job-9")

    def fake_runner(selection, **kwargs):
        assert kwargs["mode"] == "auto" and kwargs["authorized_by"]
        return {"case_dir": str(tmp_path / "nowhere" / "case"), "status": "solved", "reused": False}

    receipt = worker.execute_review(out["review_id"], "solve", tmp_path, root=REPO, runner=fake_runner)
    assert receipt["status"] == "failed" and "did not verify" in receipt["error"]


def test_jobs_routing_and_cancel_exclusion(tmp_path, monkeypatch):
    from hornlab_search.gui import data_hw_stage as HWS

    monkeypatch.setattr(HWS, "authorization_state", lambda root: {"allowed": True})
    manager = JobManager(REPO, tmp_path)
    assert manager._entry_for("installed-bem", []) == "tools/system/gui_installed_job.py"
    assert manager._entry_for("hw-installed-build", []) == "tools/system/gui_installed_job.py"
    assert manager._entry_for("hw-solve", []) == "tools/system/gui_system_job.py"

    out = PLAN.installed_plan(REPO, {"draft": _draft(90)}, runs_root=tmp_path)
    argv, gpu = manager.build_argv("hw-installed-build", {"review_id": out["review_id"]})
    assert gpu is False and argv[2] == "build"
    monkeypatch.setattr(manager, "gpu_busy", lambda: None)
    argv, gpu = manager.build_argv("installed-bem", {"review_id": out["review_id"]})
    assert gpu is True and argv[2] == "solve"

    job = Job("t1", "installed-bem", argv, tmp_path / "t1.log", True, status="running",
              entry="tools/system/gui_installed_job.py")
    job.proc = object()  # never touched: cancel must refuse before any kill/cleanup
    manager.jobs[job.id] = job
    with pytest.raises(JobError, match="cannot be cancelled"):
        manager.cancel(job.id)
    assert job.status == "running"
