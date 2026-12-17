# S3 smoke acceptance checker - Lane B review

Lane B, 2026-12-12. Reviewed `docs/evidence/campaign_rev6_2026-12-12/speaker/smoke_check.py` (S's
acceptance checker for the S3 smoke and kill/resume) before the fresh `runs\smoke_speaker_v1b` run.
CPU only; no solve was run by this review.

**Verdict: the checker (v4) is accepted as the S3 gate.** Findings 4 and 5 are resolved; the tool now
proves the right thing from the run's own artifacts and cannot be satisfied by a partial or a
re-solve. S3 itself stays **FAIL v4** until the fresh smoke and the kill/resume exist.

## What it checks, and that it works

Per row, from the run's own `search.ndjson` and the case the row points at: `speaker_status ==
"solved"`, a finite `speaker_l_spk`, `speaker_value < 999`, `speaker_cache` in (`solved`, `hit`),
and in the case dir: `score.json` with the live `score_id`, the live installed grid id, a
`model` of `half`/`full`, and `case.json` with `solver_meta.angle_convention` naming the horizontal
and vertical planes. It compares the grid id against `speaker_solve.installed_grid_id()` and the score
against `speaker_fitness.SCORE_ID`, so a stale cache cannot pass.

**Positive control, run by Lane B** on the known-invalid first smoke:

```
.venv\Scripts\python.exe docs\evidence\campaign_rev6_2026-12-12\speaker\smoke_check.py --run runs\smoke_speaker_v1\20261212T054310Z-screen-75010c
run 20261212T054310Z-screen-75010c  rows 8  live grid g28_5dd2b042  score id speaker_l_spk_v2
  n   0  FAIL  score_failed cache solved  l_spk None      J 1000.0000 secs 116.0
        - status 'score_failed': UnsupportedCurve('solver_meta.angle_convention does not declare the H/V planes')
        - l_spk None
        - value 1000.0
        - score.json missing
  ... (n 1-7 identical)
SMOKE CHECK: FAIL (32 problems)
exit=1
```

8/8 rows fail for the exact reason the run is invalid, exit 1. The checker is not vacuous.

## Finding 1 (FIXED in S's v2, re-reviewed): `--expect-hit` was weaker than its docstring

v1's docstring promised "`--expect-hit N` additionally requires that no row with n >= N re-solved",
but the code only required **at least one** hit. S's v2 now requires `--pre-kill <snapshot>` and
refuses without it, and checks every design solved in the snapshot individually: missing after the
kill, re-solved after the kill, and any design solved twice are all failures. Lane B re-ran the v2
selftest (`SMOKE CHECK: FAIL (2 problems)` with `RE-SOLVED bbb` on the bad fixture,
`SELF TEST PASS`, exit 0) and the invalid-run positive control (still 8/8 FAIL, 32 problems, exit 1).
The code change is correct and the flag is now honest.

## Finding 4 (RESOLVED in S's v3): the acceptance condition did not match the runner's real resume

v2 (`--expect-hit`) required every design solved before the kill to **re-appear** in rows with
`n >= N` and `speaker_cache == "hit"`. The real `search --resume <run_dir>` does not re-emit those
rows. Evidence from A's actual kill/resume (`runs/smoke_speaker_v1/20261212T054310Z-screen-75010c`):

```
rows 8  n [0, 1, 2, 3, 4, 5, 6, 7]        # strictly increasing, no duplicate, no re-emission
cache ['solved'] * 8                       # no row carries "hit"
distinct case hashes 8                     # one case per row, none solved twice
```

Kill at rows = 2 (case `f32108df63cc` written 00:47:50), resume 6 s later, next case at 00:51:08; the
pre-kill case dirs keep their original `case.json` mtime to the second - they are read from the
ndjson, not re-evaluated. That is the designed behaviour (`cma.py`: the resume layers are the in-run
memo, the resumed ndjson row and the cross-run solve cache), so pre-kill designs cannot appear with
`cache: "hit"`, and v2 would have printed `MISSING` for every one and failed a good resume.

**S's v3 adopts Lane B's recommended proof:** a `snapshot` mode records `{design_hash: (case.json
mtime_ns, seconds)}` plus the ndjson row count before the kill; after the resume every pre-kill case
must be byte-identical (`untouched`), rows may not be lost, and resumed rows may not re-use numbers
below the kill point. A real `cache: "hit"` is proved separately with `--replay <fresh dir>`: every
design from the first run must come back `speaker_cache: "hit"` with the **same**
`speaker_solve_seconds`. Lane B re-ran the v3 selftest (`SELF TEST PASS`, exit 0, covering PASS /
rewritten case / solved twice / replay hit / replay re-solve), the invalid-run positive control
(8/8 FAIL, 32 problems, exit 1), the snapshot mode on that run (`snapshot: 8 rows, 9 case dirs`) and
the resume proof against it (all 9 printed `untouched`). The acceptance condition now matches the
runner.

## Finding 5 (RESOLVED in S's v4): the snapshot included partial case dirs

v3's `_snapshot` globbed every `speaker/*/case.json`, including a candidate killed mid-solve. The
invalid run has exactly such a leftover: `2dc2160a9f84`, `status: "built"`, `seconds: null`, no
ndjson row pointing at it (8 rows, 9 case dirs). After a resume that candidate is legitimately
re-solved and its `case.json` gains `seconds`, so the proof would have printed `REWRITTEN` and failed
a correct resume. v4 snapshots only `status == "solved"` cases with a finite `seconds` and prints the
skipped in-flight dirs. Lane B re-ran it on the real run:
`snapshot: 8 rows, 8 solved case dirs` + `snapshot: skipped in-flight case dirs ['2dc2160a9f84']`, and
the resume proof prints all 8 solved cases `untouched`. v4's selftest also covers a replay with a
different seed, and `--replay` now compares `(config_name, config_sha, cma_seed)` from both
`run.json` files and fails on a mismatch (soft when a `run.json` is missing, which is honest - it
says identity is not provable rather than pretending it is).

## What this does not change

- **S3 stays FAIL v4.** The checker is a tool for the evidence, not the evidence: S3 passes only when
  a fresh 10-candidate smoke finishes with 10 `ok` rows and a real case dir each, and one kill/resume
  leaves every pre-kill case untouched (same `case.json` mtime/seconds) with no design solved twice.
  The owner parked the smoke at 01:05 ET; the queue advances without it.
- No threshold, score or gate constant is proposed here. Only the acceptance checker's own claim is
  at issue.
