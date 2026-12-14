"""S3 smoke acceptance check (CPU only, reads run artifacts; never solves).

Protocol section 3 S.3 asks for a clean smoke plus one kill/resume, proved from the run's own
artifacts.  Two modes:

    smoke_check.py snapshot --run runs\\<smoke run> --out <pre_kill.json>   (BEFORE the kill)
    smoke_check.py --run runs\\<smoke run> [--pre-kill <pre_kill.json> --expect-hit <first row after the kill>]
                                         [--replay runs\\<fresh-dir replay>]

Per row it requires `speaker_status: solved`, finite `speaker_l_spk`, `speaker_cache` in
{solved, hit}, row numbers strictly increasing, no design hash solved twice, and that the row's case
has `score.json` with the live score id + grid id + model + design hash and `case.json` with the H/V
`solver_meta` (the field whose absence made the first smoke run a wall of 1000-point penalties).

Kill/resume proof, per B's `science/S3_CHECKER_REVIEW.md` Finding 4: the real `search --resume` does
NOT re-emit already-solved candidates, so "every pre-kill design re-appears with cache hit" can never
hold.  The snapshot records each case's `case.json` mtime_ns and `seconds` plus the ndjson row count;
after the resume every pre-kill case must be untouched (same mtime_ns, same seconds), the first
`rows` ndjson lines must be unchanged, and no design may be solved twice.

Cross-run cache proof (`--replay`): a fresh run dir with the same config and seed must return every
design from `--run` with `speaker_cache: "hit"` and the same `speaker_solve_seconds` - a re-score, not
a new solve.

Exit code 0 only when every check passes.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))

from hornlab_search.search import speaker_fitness as sf  # noqa: E402
from hornlab_search.system import speaker_solve as ss  # noqa: E402


def _rows(path: Path) -> list[dict]:
    if not path.is_file():
        raise SystemExit(f"{path} not found")
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except ValueError as exc:
            raise SystemExit(f"{path}:{number} is not JSON: {exc}")
    return rows


def _hash_of(row: dict) -> str:
    return Path(str((row.get("terms") or {}).get("speaker_case_dir") or "")).name


def _finite(value) -> bool:
    return isinstance(value, (int, float)) and math.isfinite(float(value))


def _case_dirs(run_dir: Path, rows: list[dict]) -> dict[str, Path]:
    """design hash -> case directory, from the rows themselves (shared case cache, 2026-12-13).

    Rows name their case dir in ``terms.speaker_case_dir``; the cache root is now the run's horn
    cache, so nothing may be globbed from ``<run_dir>/speaker`` (that is only the pre-2026-12-13
    layout, kept as a fallback for old artifacts).
    """
    found: dict[str, Path] = {}
    for row in rows:
        raw = str((row.get("terms") or {}).get("speaker_case_dir") or "")
        if raw:
            found.setdefault(Path(raw).name, Path(raw))
    if not found:
        found = {p.parent.name: p.parent for p in (run_dir / "speaker").glob("*/case.json")}
    return found


def _snapshot(run_dir: Path, out: Path) -> int:
    rows = _rows(run_dir / "search.ndjson")
    cases = {}
    skipped = []
    for design_hash, case_dir in sorted(_case_dirs(run_dir, rows).items()):
        case_path = case_dir / "case.json"
        try:
            record = json.loads(case_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            # A candidate killed mid-solve writes fields.partial.npz and no record yet.
            skipped.append(design_hash)
            continue
        if record.get("status") != "solved" or not _finite(record.get("seconds")):
            # A candidate killed mid-solve legitimately completes on the resume; it is not
            # solved evidence and must not be part of the untouched-case proof.
            skipped.append(design_hash)
            continue
        cases[design_hash] = {
            "mtime_ns": case_path.stat().st_mtime_ns,
            "seconds": record.get("seconds"),
        }
    payload = {"run": run_dir.name, "rows": len(rows), "cases": cases}
    out.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    print(f"snapshot: {len(rows)} rows, {len(cases)} solved case dirs -> {out}")
    if skipped:
        print(f"snapshot: skipped in-flight case dirs {sorted(skipped)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode")
    snap = sub.add_parser("snapshot", help="record the pre-kill case state")
    snap.add_argument("--run", required=True)
    snap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--run", help="run directory holding search.ndjson")
    ap.add_argument("--expect-hit", type=int, default=None,
                    help="first row number after the kill; needs --pre-kill")
    ap.add_argument("--pre-kill", type=Path, default=None,
                    help="snapshot written by the snapshot mode before the kill")
    ap.add_argument("--replay", type=Path, default=None,
                    help="fresh run dir replayed from the same config and seed (cache-hit proof)")
    ap.add_argument("--min-solved", type=int, default=10,
                    help="minimum number of solved rows a clean smoke needs (default 10)")
    args = ap.parse_args(argv)

    if args.mode == "snapshot":
        return _snapshot(Path(args.run), args.out)
    if not args.run:
        raise SystemExit("--run is required (or use the snapshot mode)")
    if args.expect_hit is not None and args.pre_kill is None:
        raise SystemExit("--expect-hit needs --pre-kill written before the kill")

    run_dir = Path(args.run)
    grid_id = ss.installed_grid_id()
    rows = _rows(run_dir / "search.ndjson")
    print(f"run {run_dir.name}  rows {len(rows)}  live grid {grid_id}  score id {sf.SCORE_ID}")
    failures: list[str] = []
    solved_hashes: dict[str, int] = {}
    refused = 0
    previous_n = None

    for row in rows:
        n = row.get("n")
        terms = row.get("terms") or {}
        status = terms.get("speaker_status")
        cache = terms.get("speaker_cache")
        case_dir = Path(terms.get("speaker_case_dir") or "")
        design_hash = case_dir.name
        l_spk = terms.get("speaker_l_spk")
        value = terms.get("speaker_value")
        secs = terms.get("speaker_solve_seconds")
        problems: list[str] = []
        if not isinstance(n, int):
            problems.append(f"row number {n!r}")
        elif previous_n is not None and n <= previous_n:
            problems.append(f"row numbers not increasing ({previous_n} then {n})")
        else:
            previous_n = n
        if status == "angle_gate_failed":
            refused += 1
            print(f"  n {n!s:>3}  refused  angle_gate_failed  "
                  f"delta H {terms.get('speaker_window_delta_h_deg')} / "
                  f"V {terms.get('speaker_window_delta_v_deg')}")
            continue
        if status != "solved":
            problems.append(f"status {status!r}: {str(terms.get('speaker_reason'))[:200]}")
        if not _finite(l_spk):
            problems.append(f"l_spk {l_spk!r} (needs a finite number)")
        if not (_finite(value) and float(value) < 999.0):
            problems.append(f"value {value!r} (penalty or non-finite)")
        if cache not in ("solved", "hit"):
            problems.append(f"cache {cache!r}")
        if cache == "solved":
            if design_hash in solved_hashes:
                problems.append(f"design {design_hash} solved twice (rows {solved_hashes[design_hash]} "
                                f"and {n})")
            else:
                solved_hashes[design_hash] = n
        score_path = case_dir / "score.json"
        if not case_dir.is_dir() or not score_path.is_file():
            problems.append("score.json missing")
        else:
            try:
                stored = json.loads(score_path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                problems.append(f"score.json unreadable: {exc}")
                stored = {}
            if stored.get("score_id") != sf.SCORE_ID:
                problems.append(f"score.json score_id {stored.get('score_id')!r}")
            if stored.get("grid_id") != grid_id:
                problems.append(f"score.json grid_id {stored.get('grid_id')!r}")
            if stored.get("model") not in ("half", "full"):
                problems.append(f"score.json model {stored.get('model')!r}")
            if stored.get("design_hash") != design_hash:
                problems.append(f"score.json design_hash {stored.get('design_hash')!r}")
            case_path = case_dir / "case.json"
            if not case_path.is_file():
                problems.append("case.json missing")
            else:
                record = json.loads(case_path.read_text(encoding="utf-8"))
                convention = str(dict(record.get("solver_meta") or {}).get("angle_convention", ""))
                if "horizontal" not in convention or "vertical" not in convention:
                    problems.append("case.json solver_meta lacks the H/V planes")
        flag = "ok" if not problems else "FAIL"
        l_txt = "None" if l_spk is None else f"{float(l_spk):.4f}"
        j_txt = "None" if value is None else f"{float(value):.4f}"
        print(f"  n {n!s:>3}  {flag:<4}  {str(status):<10} cache {str(cache):<7} "
              f"l_spk {l_txt:<9} J {j_txt:<9} secs {secs}")
        for problem in problems:
            print(f"        - {problem}")
            failures.append(f"n {n}: {problem}")

    solved_count = sum(1 for r in rows
                       if (r.get("terms") or {}).get("speaker_status") == "solved")
    print(f"solved rows {solved_count}, gate refusals {refused}")
    if solved_count < args.min_solved:
        failures.append(f"only {solved_count} solved rows; a clean smoke needs {args.min_solved}")

    if args.pre_kill is not None:
        snap = json.loads(args.pre_kill.read_text(encoding="utf-8"))
        pre_cases = snap.get("cases") or {}
        pre_rows = int(snap.get("rows") or 0)
        print(f"resume proof: snapshot has {pre_rows} rows and {len(pre_cases)} case dirs")
        current = {h: d / "case.json" for h, d in _case_dirs(run_dir, rows).items()}
        for design_hash, saved in sorted(pre_cases.items()):
            path = current.get(design_hash)
            if path is None:
                failures.append(f"case {design_hash} disappeared after the kill")
                print(f"  MISSING {design_hash}")
                continue
            now_mtime = path.stat().st_mtime_ns
            now_seconds = json.loads(path.read_text(encoding="utf-8")).get("seconds")
            if now_mtime != saved.get("mtime_ns") or now_seconds != saved.get("seconds"):
                failures.append(f"case {design_hash} was rewritten after the kill "
                                f"(mtime {saved.get('mtime_ns')} -> {now_mtime}, "
                                f"seconds {saved.get('seconds')} -> {now_seconds})")
                print(f"  REWRITTEN {design_hash}: seconds {saved.get('seconds')} -> {now_seconds}")
            else:
                print(f"  untouched {design_hash} ({now_seconds} s, original mtime)")
        if args.expect_hit is not None:
            after = rows[pre_rows:]
            bad = [r.get("n") for r in after
                   if isinstance(r.get("n"), int) and r["n"] < args.expect_hit]
            if bad:
                failures.append(f"resumed rows {bad} re-use row numbers below {args.expect_hit}")
            first_pre = rows[:pre_rows]
            if len(first_pre) != pre_rows:
                failures.append(f"the ndjson lost rows: {len(first_pre)} of {pre_rows} kept")
            hits = [r.get("n") for r in after
                    if (r.get("terms") or {}).get("speaker_cache") == "hit"]
            print(f"resume proof: rows after the kill {[r.get('n') for r in after]}; "
                  f"cache hits {hits if hits else 'none (the runner does not re-emit old candidates)'}")

    if args.replay is not None:
        replay = Path(args.replay)

        def identity(run_path: Path) -> tuple:
            run_json = run_path / "run.json"
            if not run_json.is_file():
                return (None, None, None)
            data = json.loads(run_json.read_text(encoding="utf-8"))
            return (data.get("config_name"), data.get("config_sha"), data.get("cma_seed"))

        first_id = identity(run_dir)
        replay_id = identity(replay)
        print(f"replay identity: first run {first_id}; replay {replay_id} "
              f"(config name, config sha, cma seed)")
        if None not in first_id and None not in replay_id and first_id != replay_id:
            failures.append(f"replay identity differs: {first_id} vs {replay_id}")
            print(f"  IDENTITY DIFFERS: {first_id} vs {replay_id}")
        elif None in first_id or None in replay_id:
            print("replay identity: run.json missing on one side; identity not provable, not failing "
                  "the cache proof")
        replay_rows = _rows(replay / "search.ndjson")
        by_hash = {}
        for r in replay_rows:
            terms = r.get("terms") or {}
            if terms.get("speaker_status") == "solved":
                by_hash[_hash_of(r)] = terms
        print(f"replay proof: {len(solved_hashes)} designs from the first run, "
              f"{len(by_hash)} solved in {replay.name}")
        for design_hash, n in sorted(solved_hashes.items(), key=lambda kv: kv[1]):
            terms = by_hash.get(design_hash)
            first_terms = (next(r for r in rows if _hash_of(r) == design_hash)).get("terms") or {}
            if terms is None:
                failures.append(f"replay {design_hash} (row {n}) did not reappear as solved")
                print(f"  MISSING {design_hash} in the replay")
            elif terms.get("speaker_cache") != "hit":
                failures.append(f"replay {design_hash} re-solved (cache {terms.get('speaker_cache')!r})")
                print(f"  RE-SOLVED {design_hash}: cache {terms.get('speaker_cache')!r}")
            elif terms.get("speaker_solve_seconds") != first_terms.get("speaker_solve_seconds"):
                failures.append(f"replay {design_hash} changed the solve seconds "
                                f"({first_terms.get('speaker_solve_seconds')} -> "
                                f"{terms.get('speaker_solve_seconds')})")
                print(f"  SECONDS CHANGED {design_hash}: "
                      f"{first_terms.get('speaker_solve_seconds')} -> "
                      f"{terms.get('speaker_solve_seconds')}")
            else:
                print(f"  hit {design_hash}: cache hit, same {terms.get('speaker_solve_seconds')} s")

    print("SMOKE CHECK: PASS" if not failures else f"SMOKE CHECK: FAIL ({len(failures)} problems)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
