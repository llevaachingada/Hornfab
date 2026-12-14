"""Rev 6.2 S3 smoke v1d: one exclusive night job (fresh run -> fresh replay -> checker).

Why this file exists (S3 replay root cause, 2026-12-13)
------------------------------------------------------
The v1c chain ran its replay beside rev6c's live ``g4_v2p_wall_seed`` search.  The replay search
locked ``runs/smoke_speaker_v1c_replay/.gpu.lock`` (its own ``--runs-dir``), while the in-loop
speaker installed solve fell back to ``<repo>/runs/.gpu.lock``, where rev6c was live:

    speaker installed solve failed for 7b8c0a55d1f3: GPU busy: hunte running "hornlab-search
    search --config examples/typologies/campaign_rev6_2026-12-12/g4/g4_v2p_wall_seed.yaml ..."

``speaker_fitness.speaker_terms_for`` recorded ``installed_solve_failed`` and returned the 1000
penalty, CMA stopped with ``strict_uneligible_seed`` and wrote one contaminated row.  The lock-root
mismatch is fixed in ``speaker_fitness._runs_root_of``; this driver makes the run itself exclusive:

 0. preflight - refuse (exit 3, a ``GPU busy`` marker the night runner classifies as blocked) unless
    ``runs/.gpu.lock`` is absent and no other ``run_campaign_night`` / ``hornlab-search search``
    process is live.  Our own ancestor processes (the night runner) are ignored.
 1. ``gpu-clean --lane gpu`` while nothing holds the lock (never during).
 2. hold ``runs/.gpu.lock`` for the whole job, policy ``refuse``; the campaign runner can never
    start a solve underneath this job and we can never start under one of its solves.
 3. fresh main run into ``runs/smoke_speaker_v1d`` and a fresh-dir replay of the same config and
    seed into ``runs/smoke_speaker_v1d_replay`` (two separate processes).
 4. after EACH run, scan every row and ``run.json``: a ``GpuBusyError`` / ``installed_solve_failed``
    / non-design ``speaker_status`` is an infrastructure abort (exit 4), never a design result.  A
    contaminated run is reported with the exact bytes and the checker is not run on it.
 5. ``smoke_check.py --run <main> --replay <replay>``: B's criterion as written.  The installed case
    lives in the run's shared horn cache (``<cache-dir>/speaker_cases/<identity>/<design_hash>``), so
    the fresh-dir replay re-scores from the stored cases: every design must come back
    ``speaker_cache: "hit"`` with identical ``speaker_solve_seconds`` (MISSING / RE-SOLVED /
    SECONDS CHANGED fail the checker).  Its exit code is this job's exit code.

Exit codes: 0 checker PASS; 1 checker FAIL; 2 a step could not run (nothing or partial work);
3 GPU busy / another campaign live (nothing started); 4 infrastructure failure inside a run.

Never kills another process, never deletes a lock it does not own, never removes a PAUSE file.

    .venv\\Scripts\\python.exe docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\smoke_v1d_chain.py
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
THREAD_ENV = {
    "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1", "VECLIB_MAXIMUM_THREADS": "1", "PYTHONUNBUFFERED": "1",
}
CONFIG = "docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\spk_smoke_10.yaml"
SPEAKER_DIR = REPO / "docs" / "evidence" / "campaign_rev6_2026-12-12" / "speaker"
PY = REPO / ".venv" / "Scripts" / "python.exe"
RUNS = REPO / "runs"

#: A speaker status that is a *design* property.  Anything else (installed_solve_failed,
#: score_failed, score_id_mismatch, design_hash_failed, box_invalid, model_invalid) is the
#: pipeline talking about itself, and must stop this job instead of becoming a budget row.
DESIGN_STATUSES = ("solved", "angle_gate_failed")
EXIT_BUSY = 3
EXIT_INFRA = 4


def _say(text: str) -> None:
    print(text, flush=True)


# ------------------------------------------------------------------ preflight

def _ancestors() -> set[int]:
    """Our own process plus every live ancestor: the night runner IS one of them."""
    import psutil
    me = psutil.Process(os.getpid())
    pids = {me.pid}
    try:
        for parent in me.parents():
            pids.add(parent.pid)
    except psutil.Error:  # pragma: no cover - best effort
        pass
    return pids


def _live_lookalikes() -> list[str]:
    """Other live campaign/search processes, formatted for the refusal message.

    Matched on argv *tokens*, not substrings of the whole command line: every path in this repo
    contains "hornlab-search", and ``hornlab-search gui`` / ``explorer live`` / a Julia worker host
    must never be mistaken for a solving search.
    """
    import psutil
    mine = _ancestors()
    found: list[str] = []
    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            if proc.info["pid"] in mine:
                continue
            args = [str(part) for part in (proc.info.get("cmdline") or [])]
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        if not args:
            continue
        text = " ".join(args)
        is_night = any(Path(arg).name.lower() in ("run_campaign_night.py", "run_campaign_night")
                       for arg in args)
        if is_night:
            found.append(f"run_campaign_night pid {proc.info['pid']}: {text[:160]}")
            continue
        is_cli = any(Path(arg).name.lower() in ("hornlab-search", "hornlab-search.exe")
                     or arg.lower().endswith("hornlab_search.cli")
                     for arg in args)
        if is_cli and "search" in args:
            found.append(f"search pid {proc.info['pid']}: {text[:160]}")
    return found


def _lock_holder() -> str | None:
    from hornlab_search.search.gpulock import _pid_alive, _read_lock, _lock_path
    path = _lock_path(RUNS)
    data = _read_lock(path)
    if not data:
        return None
    pid = data.get("pid")
    if pid is not None and _pid_alive(int(pid)):
        return (f'GPU busy: {data.get("user", "?")} running "{data.get("command", "?")}" '
                f'(pid {pid}) since {data.get("start_time", "?")}')
    return None                      # stale: gpu_lock takes it over; we never delete it here


def preflight() -> int:
    if not PY.is_file():
        _say(f"preflight: interpreter missing: {PY}")
        return EXIT_INFRA
    holder = _lock_holder()
    if holder:
        _say(holder)
        _say("preflight: runs/.gpu.lock is held by a live process; nothing started")
        return EXIT_BUSY
    others = _live_lookalikes()
    if others:
        _say("GPU busy: another campaign/search process is live; nothing started")
        for line in others:
            _say(f"  {line}")
        return EXIT_BUSY
    return 0


def gpu_clean() -> int:
    argv = [str(PY), "-m", "hornlab_search.cli", "gpu-clean", "--lane", "gpu"]
    _say(f"=== gpu-clean: {' '.join(argv[1:])}")
    proc = subprocess.run(argv, cwd=str(REPO))
    if proc.returncode == 3:
        _say("gpu-clean refused: GPU busy; nothing started")
        return EXIT_BUSY
    if proc.returncode != 0:
        _say(f"gpu-clean rc={proc.returncode}; continuing (hygiene only)")
    return 0


# ------------------------------------------------------------------ runs

def _fresh_dir(path: Path, what: str) -> int:
    """Refuse to reuse a runs dir: a rerun must start from an empty directory."""
    if path.exists() and any(path.iterdir()):
        _say(f"REFUSED: {what} {path} already contains {len(list(path.iterdir()))} entries; "
             f"a clean rerun needs an empty directory (move it aside, do not reuse it)")
        return 2
    path.mkdir(parents=True, exist_ok=True)
    return 0


def _run_dir(runs_dir: Path) -> Path | None:
    children = sorted((p for p in runs_dir.iterdir() if p.is_dir()), key=lambda p: p.name)
    return children[-1] if children else None


def _child_env() -> dict[str, str]:
    env = dict(os.environ)
    env.update(THREAD_ENV)
    env["HORNLAB_GPU_LOCK"] = "refuse"
    env["HORNLAB_SPEAKER_BOX"] = "12in"
    return env


def search(runs_dir: Path, budget: int, timeout_s: float, label: str,
           *, max_evals: int | None = None) -> int:
    argv = [str(PY), "-m", "hornlab_search.cli", "search", "--config", CONFIG,
            "--runs-dir", str(runs_dir.relative_to(REPO)), "--budget", str(budget)]
    if max_evals is not None:
        # The replay must reproduce the first run's candidate sequence and stop there.  Cache hits
        # never consume ``--budget`` (it caps NON-cached evaluations), so without this cap the
        # replay would keep drawing and spend real GPU solves past the proof it already has.
        argv += ["--max-evals", str(int(max_evals))]
    _say(f"=== {label}: {' '.join(argv[2:])} (timeout {timeout_s:g}s)")
    try:
        proc = subprocess.run(argv, cwd=str(REPO), env=_child_env(), timeout=timeout_s)
    except subprocess.TimeoutExpired:
        _say(f"{label} TIMED OUT after {timeout_s:g}s")
        return 2
    _say(f"{label} exit {proc.returncode}")
    if proc.returncode == 3:
        _say("GPU busy: refused by the lock; nothing scored")
        return EXIT_BUSY
    if proc.returncode != 0:
        return 2
    return 0


def scan_run(run_dir: Path, label: str) -> tuple[int, list[str]]:
    """Read every row + run.json; return (solved rows, infrastructure problems)."""
    problems: list[str] = []
    rows: list[dict] = []
    ndjson = run_dir / "search.ndjson"
    for line in ndjson.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                problems.append(f"unparseable row in {ndjson}")
    solved = gates = 0
    for row in rows:
        terms = row.get("terms") or {}
        status = terms.get("speaker_status")
        reason = str(terms.get("speaker_reason") or "")
        if status == "solved":
            solved += 1
        elif status == "angle_gate_failed":
            gates += 1
        if status is not None and status not in DESIGN_STATUSES:
            problems.append(f"{label} row {row.get('n')} {row.get('design_hash')}: "
                            f"speaker_status={status!r} speaker_reason={reason!r}")
        elif "GpuBusyError" in reason or "GPU busy" in reason:
            problems.append(f"{label} row {row.get('n')} {row.get('design_hash')}: "
                            f"GPU-lock refusal leaked into a row: {reason!r}")
    meta_path = run_dir / "run.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
    counts = meta.get("budget_counts") or {}
    stop_reason = meta.get("stop_reason")
    _say(f"{label} {run_dir.name}: rows {len(rows)}, solved {solved}, angle_gate {gates}, "
         f"valid {counts.get('valid')}, speaker_invalid {counts.get('speaker_invalid')}, "
         f"stop_reason {stop_reason!r}")
    if not rows:
        problems.append(f"{label} {run_dir.name}: search.ndjson is empty")
    if stop_reason in ("strict_infrastructure", "strict_metric_error", "strict_unknown_error"):
        problems.append(f"{label} {run_dir.name}: stop_reason {stop_reason!r} is an "
                        f"infrastructure stop, not a design verdict")
    return solved, problems


# ------------------------------------------------------------------ main


def _row_count(run_dir: Path) -> int:
    return sum(1 for line in (run_dir / "search.ndjson").read_text(encoding="utf-8").splitlines()
               if line.strip())


def _cache_counts(run_dir: Path) -> tuple[int, int]:
    """(speaker_cache hit rows, speaker_cache solved rows) in a run's ndjson."""
    hits = solved = 0
    for line in (run_dir / "search.ndjson").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        cache = (json.loads(line).get("terms") or {}).get("speaker_cache")
        if cache == "hit":
            hits += 1
        elif cache == "solved":
            solved += 1
    return hits, solved


def _infra_abort(problems: list[str]) -> None:
    _say(f"INFRASTRUCTURE ABORT ({len(problems)} problem(s)): a GPU-lock or pipeline failure is "
         f"not a design result. The checker was NOT run on this run.")
    for problem in problems:
        _say(f"  {problem}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--main-dir", default="runs\\smoke_speaker_v1d")
    ap.add_argument("--replay-dir", default="runs\\smoke_speaker_v1d_replay")
    ap.add_argument("--budget", type=int, default=10)
    ap.add_argument("--main-timeout-s", type=float, default=4800.0)
    ap.add_argument("--replay-timeout-s", type=float, default=1800.0)
    ap.add_argument("--skip-preflight", action="store_true",
                    help="tests only: skip the lock/process refusal")
    args = ap.parse_args(argv)

    os.chdir(REPO)
    main_dir = REPO / args.main_dir
    replay_dir = REPO / args.replay_dir

    if not args.skip_preflight:
        rc = preflight()
        if rc:
            return rc
    rc = gpu_clean()
    if rc:
        return rc
    for path, what in ((main_dir, "main runs dir"), (replay_dir, "replay runs dir")):
        rc = _fresh_dir(path, what)
        if rc:
            return rc

    from hornlab_search.search.gpulock import GpuBusyError, gpu_lock

    try:
        with gpu_lock("rev6 S3 smoke v1d (main + replay)", runs_root=RUNS, policy="refuse"):
            rc = search(main_dir, args.budget, args.main_timeout_s, "main")
            if rc:
                return rc
            main_run = _run_dir(main_dir)
            if main_run is None:
                _say("main run produced no run directory")
                return 2
            solved, problems = scan_run(main_run, "main")
            if problems:
                # A contaminated main run is never replayed: the replay would spend 20+ minutes
                # proving a cache of rows that must not exist.
                _infra_abort(problems)
                return EXIT_INFRA

            rc = search(replay_dir, args.budget, args.replay_timeout_s, "replay",
                        max_evals=_row_count(main_run))
            if rc:
                return rc
            replay_run = _run_dir(replay_dir)
            if replay_run is None:
                _say("replay produced no run directory")
                return 2
            _, problems = scan_run(replay_run, "replay")
    except GpuBusyError as exc:
        _say(str(exc))
        _say("GPU busy: the shared runs/.gpu.lock is held; nothing started")
        return EXIT_BUSY

    if problems:
        _infra_abort(problems)
        return EXIT_INFRA

    hits, re_solved = _cache_counts(replay_run)
    _say(f"replay cache: {hits} hit, {re_solved} re-solved (the checker requires every design from "
         f"the first run to come back as a hit with the same solve seconds)")

    # B's criterion, as written: the fresh-dir replay must return every design from the first run
    # with `speaker_cache == "hit"` and the same `speaker_solve_seconds`.  That is only possible now
    # that the installed case lives in the run's shared horn cache (speaker_cases/), so the checker
    # owns the verdict; MISSING / RE-SOLVED / SECONDS CHANGED are its failures, not ours.
    _say(f"=== checker: smoke_check.py --run {main_run} --replay {replay_run}")
    check = subprocess.run(
        [str(PY), str(SPEAKER_DIR / "smoke_check.py"), "--run", str(main_run),
         "--replay", str(replay_run)],
        cwd=str(REPO), env=_child_env())
    _say(f"checker exit {check.returncode}")
    return check.returncode


if __name__ == "__main__":
    raise SystemExit(main())
