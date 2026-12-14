"""Self-test for speaker/smoke_check.py: proves the PASS and FAIL branches on synthetic artifacts.

    .venv\\Scripts\\python.exe docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\smoke_check_selftest.py

The fixture follows the real runner shape B documented (science/S3_CHECKER_REVIEW.md Finding 4):
the resume appends new rows and never re-emits already-solved candidates, so the pass case has no
cache "hit" row at all.  Failures exercised: a pre-kill case rewritten, a design solved twice, and a
replay that re-solves instead of hitting the cross-run cache.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

CHECK = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("smoke_check.py")
ROOT = CHECK.parents[3]
sys.path.insert(0, str(ROOT))
from hornlab_search.system import speaker_solve as ss  # noqa: E402

GRID = ss.installed_grid_id()
CONVENTION = "ascending; +angle = +X on horizontal, +Y on vertical"


def write_case(run: Path, design_hash: str, seconds: float | None = 110.0,
               status: str = "solved") -> None:
    case = run / "speaker" / design_hash
    case.mkdir(parents=True, exist_ok=True)
    (case / "mesh.msh").write_bytes(b"x")
    (case / "fields.npz").write_bytes(b"x")
    (case / "case.json").write_text(json.dumps({
        "status": status,
        "solver_meta": {"angle_convention": CONVENTION, "balloon_layout": "theta-major"},
        "seconds": seconds}), encoding="utf-8")
    if status != "solved":
        return
    (case / "score.json").write_text(json.dumps({
        "cache_schema": "v", "score_id": "speaker_l_spk_v2", "design_hash": design_hash,
        "grid_id": GRID, "model": "half", "l_spk": 2.9, "terms": {}}), encoding="utf-8")


def write_run_json(run: Path, sha: str = "aa11bb22cc33", seed: int = 121205) -> None:
    (run / "run.json").write_text(json.dumps({
        "config_name": "spk_smoke_10", "config_sha": sha, "cma_seed": seed}), encoding="utf-8")


def row(run: Path, n: int, design_hash: str, cache: str = "solved",
        seconds: float = 110.0) -> dict:
    return {"n": n, "objective": 3.2, "terms": {
        "speaker_status": "solved", "speaker_cache": cache,
        "speaker_case_dir": str(run / "speaker" / design_hash),
        "speaker_l_spk": 2.9, "speaker_value": 3.2, "speaker_solve_seconds": seconds}}


def write_rows(run: Path, rows: list[dict]) -> None:
    (run / "search.ndjson").write_text("\n".join(json.dumps(r) for r in rows) + "\n",
                                       encoding="utf-8")


def build(tmp: Path) -> tuple[Path, Path]:
    """Two solved candidates, an in-flight leftover, a snapshot, then one new candidate."""
    run = tmp / "run"
    run.mkdir(parents=True)
    write_run_json(run)
    for h in ("aaa", "bbb"):
        write_case(run, h)
    write_case(run, "inflight", seconds=None, status="built")   # killed mid-solve
    write_rows(run, [row(run, 0, "aaa"), row(run, 1, "bbb")])
    snap = tmp / "pre_kill.json"
    subprocess.run([sys.executable, str(CHECK), "snapshot", "--run", str(run),
                    "--out", str(snap)], check=True, capture_output=True)
    write_case(run, "inflight")          # the resume completes the in-flight candidate
    write_case(run, "ccc")
    write_rows(run, [row(run, 0, "aaa"), row(run, 1, "bbb"), row(run, 2, "inflight"),
                     row(run, 3, "ccc")])
    return run, snap


def call(run: Path, snap: Path | None = None, replay: Path | None = None) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(CHECK), "--run", str(run), "--min-solved", "1"]
    if snap is not None:
        cmd += ["--expect-hit", "2", "--pre-kill", str(snap)]
    if replay is not None:
        cmd += ["--replay", str(replay)]
    return subprocess.run(cmd, capture_output=True, text=True)


def build_replay(tmp: Path, bad: bool, sha: str = "aa11bb22cc33",
                 seed: int = 121205) -> Path:
    replay = tmp / "replay"
    replay.mkdir(parents=True)
    write_run_json(replay, sha=sha, seed=seed)
    rows = []
    for i, h in enumerate(("aaa", "bbb", "inflight", "ccc")):
        write_case(replay, h)
        rows.append(row(replay, i, h, cache="solved" if (bad and h == "ccc") else "hit"))
    write_rows(replay, rows)
    return replay


with tempfile.TemporaryDirectory(prefix="smokecheck_") as tmp:
    tmp_path = Path(tmp)
    run, snap = build(tmp_path / "good")

    res = call(run, snap)
    print("== resume, good:", res.returncode)
    print(res.stdout)
    assert res.returncode == 0, res.stderr

    res = call(run)
    print("== rows only, good:", res.returncode)
    assert res.returncode == 0, res.stderr

    # a) a pre-kill case rewritten after the kill
    case = run / "speaker" / "aaa" / "case.json"
    record = json.loads(case.read_text(encoding="utf-8"))
    record["seconds"] = 200.0
    case.write_text(json.dumps(record), encoding="utf-8")
    res = call(run, snap)
    print("== resume, rewritten case:", res.returncode)
    assert res.returncode == 1 and "REWRITTEN" in res.stdout, res.stdout
    record["seconds"] = 110.0
    case.write_text(json.dumps(record), encoding="utf-8")

    # b) a design solved twice
    rows = [row(run, 0, "aaa"), row(run, 1, "bbb"), row(run, 2, "inflight"),
            row(run, 3, "ccc"), row(run, 4, "ccc")]
    write_rows(run, rows)
    res = call(run)
    print("== rows only, solved twice:", res.returncode)
    assert res.returncode == 1 and "solved twice" in res.stdout, res.stdout

    # c) replay proofs
    good_replay = build_replay(tmp_path, bad=False)
    write_rows(run, [row(run, 0, "aaa"), row(run, 1, "bbb"), row(run, 2, "inflight"),
                     row(run, 3, "ccc")])
    res = call(run, None, good_replay)
    print("== replay, good:", res.returncode)
    print(res.stdout)
    assert res.returncode == 0, res.stdout

    bad_replay = build_replay(tmp_path / "bad", bad=True)
    res = call(run, None, bad_replay)
    print("== replay, re-solved:", res.returncode)
    assert res.returncode == 1 and "RE-SOLVED" in res.stdout, res.stdout

    other_replay = build_replay(tmp_path / "other", bad=False, seed=999)
    res = call(run, None, other_replay)
    print("== replay, different seed:", res.returncode)
    assert res.returncode == 1 and "IDENTITY DIFFERS" in res.stdout, res.stdout

print("SELF TEST PASS")
