"""The 2026-11-19 SCOUT40 night: every job names an existing config, 40-eval budget, 1 h timeout,
warm starts only from same-brief runs, smooth-brief constructions kept on their own brief.

The committed queue is the 24-job queue that actually ran that night, not the original 18: two
dated, owner-directed commits on 2026-11-19 added the requeues after the first pass hit the
bound-pinned watchdog --

* ``da4f48d3`` requeued the five bound-pinned lanes as ``s40w__*``: same smooth v7 brief, measured
  widened boxes / ``pin_ignore``, warm-started from each lane's own best;
* ``143c0784`` added ``s40w2__klangfilm_b3_soft`` (the b3_soft v2 continuation) after the requeue
  reached 2.841 and pinned at the kernel hard ceiling.

All 24 ids have a ``runs/nights/fable_scout40_2026-11-19/<id>.log`` from that night, so the pinned
count is the queue that ran (18 originals + 6 same-brief requeues), and the group boundary below
is the queue's own order: smooth originals, smooth requeues, then the home-v7 group.
"""
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
NIGHT = ROOT / "docs/queue/fable_scout40_2026-11-19.yaml"

#: The queue's documented order: jobs 1-6 smooth originals, 7-12 smooth requeues, 13-24 home v7.
SMOOTH_ORIGINALS = 6
SMOOTH_REQUEUES = 6
HOME_V7_JOBS = 12
TOTAL_JOBS = SMOOTH_ORIGINALS + SMOOTH_REQUEUES + HOME_V7_JOBS


def _cfg_path(job):
    if job["kind"] == "search":
        return ROOT / job["config"]
    argv = job["argv"]
    return ROOT / argv[argv.index("--config") + 1]


def test_scout40_jobs_are_budgeted_and_grouped():
    jobs = yaml.safe_load(NIGHT.read_text(encoding="utf-8"))["jobs"]
    assert len(jobs) == TOTAL_JOBS and len({j["id"] for j in jobs}) == TOTAL_JOBS
    smooth = 0
    for index, j in enumerate(jobs):
        p = _cfg_path(j)
        assert p.is_file(), p
        assert j["timeout_s"] == 3600
        budget = j["budget"] if j["kind"] == "search" else int(j["argv"][j["argv"].index("--budget") + 1])
        assert budget == 40
        raw = yaml.safe_load(p.read_text(encoding="utf-8"))
        brief = str(raw["brief_file"])
        assert "home_landscape_2026-11-15" in brief
        ws = raw["search"].get("warm_start")
        is_smooth = "smooth" in brief
        if is_smooth:
            smooth += 1
            assert index < SMOOTH_ORIGINALS + SMOOTH_REQUEUES       # the smooth group leads
            if index < SMOOTH_ORIGINALS:
                # The originals are the controls and predate any smooth-brief history: a warm
                # start here could only have come from the other (home v7) brief.  The s40w
                # requeues may warm-start, but only inside the smooth brief (allow_cross_brief
                # stays false; checked below).
                assert ws is None
        else:
            assert index >= SMOOTH_ORIGINALS + SMOOTH_REQUEUES
        if ws:
            assert ws["top_k"] == 10 and not ws.get("allow_cross_brief", False)
    assert smooth == SMOOTH_ORIGINALS + SMOOTH_REQUEUES

    # The requeue group is the s40w__ / s40w2__ prefix and sits directly after its originals.
    requeues = [j["id"] for j in jobs[SMOOTH_ORIGINALS:SMOOTH_ORIGINALS + SMOOTH_REQUEUES]]
    assert all(i.startswith("s40w") for i in requeues), requeues

    # The first group is the smooth brief (owner: run first); the tail is home v7 (CD intent).
    def _brief(job):
        return str(yaml.safe_load(_cfg_path(job).read_text(encoding="utf-8"))["brief_file"])

    assert all("smooth" in _brief(j) for j in jobs[:SMOOTH_ORIGINALS])
    assert all("smooth" not in _brief(j) for j in jobs[SMOOTH_ORIGINALS + SMOOTH_REQUEUES:])
