# S3 replay proof — root cause, fix, and the clean rerun (2026-12-13)

Status: **diagnosed, fixed and re-queued offline; the rerun as a night job has NOT run.** No GPU
solve was started, no lock deleted, no process killed, no `gpu-clean` invoked in this work. Cause B
below was resolved on the same day by an owner decision (criterion kept, cross-run case cache
implemented); the evidence note is not a substitute for the night's own output.

Two independent causes, both real:

- **A. infrastructure race (fixed).** The v1c replay ran beside rev6c's live `g4_v2p_wall_seed`
  search. The in-loop speaker installed solve locked `<repo>/runs/.gpu.lock` while its owning search
  held `runs/smoke_speaker_v1c_replay/.gpu.lock`, refused on rev6c's holder, and the refusal was
  scored as a design (`installed_solve_failed`, J=1000) until CMA stopped with
  `strict_uneligible_seed`.
- **B. the replay criterion had no implementation behind it (RESOLVED 2026-12-13).** `smoke_check.py
  --replay` demands `speaker_cache == "hit"` in a *fresh* run dir, but the speaker case cache was per
  run (`speaker_case_dir(run_dir, hash) -> <run_dir>/speaker/<hash>`); a fresh dir re-solved every
  design and reported `speaker_cache: "solved"`. Even with a free GPU the `--replay` assertion could
  only fail. Decision: the criterion is kept as written and the missing cross-run cache was
  implemented (see "Resolution" below).

## Evidence, quoted bytes

Replay run `runs/smoke_speaker_v1c_replay/20261212T171750Z-screen-b62d67/run.json` (UTF-8 JSON,
unbroken in the file):

```json
 "budget_counts": {
  "attempts": 0,
  "attempts_cap": 560,
  "budget": 10,
  "mode": "valid",
  "refused_free": 0,
  "speaker_invalid": 1,
  "valid": 0
 },
```

```json
  "speaker_reason": "GpuBusyError('GPU busy: hunte running \"hornlab-search search --config examples/typologies/campaign_rev6_2026-12-12/g4/g4_v2p_wall_seed.yaml --budget 260 --mode screen\" (pid 29604) since 2026-12-12T12:02:10')",
  "speaker_score_id": "speaker_l_spk_v2",
  "speaker_status": "installed_solve_failed",
  "speaker_value": 1000.0,
```

```json
 "stop_reason": "strict_uneligible_seed",
 "strict": {
  "category": "speaker_invalid",
  "eligible": false,
  "kind": "speaker_refused",
  "objective": 1000.0
```

The chain log (`%TEMP%\rev6_smoke_v1c_chain.log`) is **UTF-16LE with a `FF FE` BOM**; these are the
decoded bytes, line numbers as written by `Tee-Object` (lines 60-62 are console-wrapped — the record's
own `speaker_reason` above is unbroken):

```
52: === replay 2026-12-12T12:17:48.7700207-05:00
53: python.exe : 12:17:57 WARNING hornlab_search.solve.worker: lane gpu lock is live: leaving its BEAT host pid 12036 alone
...
60: 12:18:38 WARNING hornlab_search.search.speaker_fitness: speaker installed solve failed for 7b8c0a55d1f3: GPU busy: 
61: hunte running "hornlab-search search --config examples/typologies/campaign_rev6_2026-12-12/g4/g4_v2p_wall_seed.yaml 
62: --budget 260 --mode screen" (pid 29604) since 2026-12-12T12:02:10
...
70:   budget counts: valid, 0 valid of 10 budget, 0 refusals free, attempts 0/560, speaker_failed 1 of 0 attempts
71: search OK: 1 rows in runs\smoke_speaker_v1c_replay\20261212T171750Z-screen-b62d67\search.ndjson; best in ...
72: replay exit 0
```

`replay exit 0` is the trap: the search *succeeded* with one contaminated row. The checker then
reported the honest consequence (line 118): `SMOKE CHECK: FAIL (20 problems)` with 15 `MISSING`
designs, because `by_hash` was empty — the replay solved nothing.

## Cause A: why the locks did not nest (code)

`hornlab_search/cli.py::_cmd_search` takes `_solve_lock(..., d["runs"])`, and `_dirs` maps that to
`args.runs_dir` — so `search --runs-dir runs/smoke_speaker_v1c_replay` locks
`runs/smoke_speaker_v1c_replay/.gpu.lock`. The evidence is still on disk: the killed v1c main run
left `runs/smoke_speaker_v1c/.gpu.lock` (pid 29140, the search command with `--runs-dir
runs\smoke_speaker_v1c`), while `runs/.gpu.lock` is a separate file owned by the live chain.

`hornlab_search/search/speaker_fitness.py::_solve_and_store` called
`speaker_solve.solve_installed(...)` **without** `runs_root`, so `speaker_solve.py:709` fell back to
`ROOT / "runs"` — the repo root where rev6c was live. `gpu_lock`'s reentrancy check
(`gpulock.py::_locked`) compares the env-owner pid with *that file's* pid; different file, no match,
`policy="refuse"` (set by the chain, correctly) raises `GpuBusyError`. `speaker_terms_for` catches it
as `installed_solve_failed` and returns `UNSOLVED_VALUE`; `outcomes.classify` maps any non-solved
`speaker_v1` row to `CATEGORY_SPEAKER`; for the seed that means `strict_uneligible_seed` with
`valid: 0`.

The chain script made it possible: `smoke_v1c_chain.ps1` waited only for
`hf_band_audit|run_with_memwatch` and `runs\.gpu.lock`, both of which were clear while the rev6c
runner was between jobs, and then also removed the rev6c `PAUSE` at the end (line 82-83 of the old
file) so it could have restarted rev6c on top of the smoke.

## Cause B: the replay criterion (open — needs B)

`speaker_case_dir` (speaker_fitness.py:268) is `Path(run_dir) / "speaker" / design_hash`; there is no
cross-run speaker cache and no env or CLI knob for one. `_cache_is_current` therefore returns None for
every design in a fresh replay dir, the solve runs, and the row records `speaker_cache: "solved"`.
`smoke_check.py` lines 267-269 turn exactly that into `RE-SOLVED` failures. `status_S` claims the
replay proves the cache; the selftest passes because it synthesises a replay dir that already
contains case dirs.

The two candidate rulings originally put to B, of which the second was chosen (owner decision
2026-12-13: keep the criterion, build the cache):

1. Restate the proof as determinism (the option the first version of this note recommended).
2. **Make the speaker case cache cross-run** — chosen. See "Resolution" below.

## Fixes landed (all offline)

- `hornlab_search/search/speaker_fitness.py`: new `_runs_root_of(run_dir)` (the owning search's runs
  root = `Path(run_dir).parent`) and `_solve_and_store(..., runs_root=...)` now forwards it to
  `solve_installed`. The in-loop solve nests under the lock the search actually holds, whatever
  `--runs-dir` was used. Module docstring's "GPU lock" section corrected. No score, validity or
  budget semantics changed.
- `tests/test_rev6_speaker_fitness.py`: `test_the_in_loop_solve_takes_the_runs_root_of_its_own_search`
  reproduces the production chain (a live foreign lock at a different runs root) and fails on the old
  code with `speaker_status='installed_solve_failed'` / `GpuBusyError`; plus
  `test_a_mismatched_lock_root_is_what_turned_busy_into_a_penalty` as the negative control.
- `docs/evidence/campaign_rev6_2026-12-12/queue/smoke_v1c_chain.ps1`: hardened (superseded for the
  rerun). It now waits for *and re-checks* the absence of `run_campaign_night`, any other
  `hornlab-search ... search` and `runs\.gpu.lock`; it never sets or removes a PAUSE; and it aborts
  with exit 4 on any `GpuBusyError` / `installed_solve_failed` row in either run instead of running
  the checker on it.
- `docs/evidence/campaign_rev6_2026-12-12/speaker/smoke_v1d_chain.py` (new): the one night job.
  Preflight (shared lock + live runner/search refusal, exit 3, nothing started), `gpu-clean --lane
  gpu`, holds `runs/.gpu.lock` for its whole life, fresh main run, fresh-dir replay, per-row
  infrastructure scan after each run (exit 4, checker not run), cross-run comparison, then
  `smoke_check.py --run <main>`. It does **not** pass `--replay` while criterion B is open.
- `runs/nights/rev6_s3_smoke_2026-12-13.yaml` (new): the night job, `timeout_s: 7200`, thread caps,
  `HORNLAB_GPU_LOCK=refuse`, `HORNLAB_SPEAKER_BOX=12in`.

## The exact rerun command

Run only after the live chain (Roll V2 CMA -> rev6c + owner night) has finished. In
`C:/Users/hunte/Hrns/hornlab-search`:

```powershell
.venv\Scripts\python.exe tools\run_campaign_night.py --night runs\nights\rev6_s3_smoke_2026-12-13.yaml
```

Dry-run (already validated, exit 0):

```powershell
.venv\Scripts\python.exe tools\run_campaign_night.py --night runs\nights\rev6_s3_smoke_2026-12-13.yaml --dry-run
```

It refuses (exit 3, `GPU busy`, nothing started, no row written) if any campaign runner or other
search is live or `runs\.gpu.lock` exists. Expected output: main run ~15-16 rows and one legitimate
angle-gate refusal, a replay that re-scores every design from the shared case cache, and
`SMOKE CHECK: PASS` including the `--replay` proof (`hit <design>: cache hit, same <seconds> s`).

## Resolution (2026-12-13, later the same day): the cache moved, the criterion did not

Owner decision: keep B's criterion as written; build the missing cross-run speaker case cache.

- `hornlab_search/search/speaker_fitness.py`: the installed case now lives at
  `<cache-dir>/speaker_cases/<identity>/<design_hash>/`, where the identity is a 16-hex digest of
  (cache schema, score id, installed grid id, box, model) and `<cache-dir>` is the run's horn cache
  (`EvalContext.cache_dir` = `--cache-dir`, default `<repo>/cache`). `_case_cache_root` falls back to
  the search's runs root when a one-off `evaluate()` has no context, so a replay on the same tree is
  still a hit. The last path component stays the design hash (`smoke_check` reads `case_dir.name`).
- `_cache_is_current` remains the only authority (cache schema, score id, design hash, box, grid,
  n_frequencies, mesh sha256, solver_meta H/V convention): an identity-dir mismatch or a stale record
  re-solves; a dir without a current `score.json` is a miss. Storage is still atomic
  (`*.partial` + replace).
- `hornlab_search/search/evaluate.py` passes `cache_dir=ctx.cache_dir` into `speaker_terms_for`.
- `smoke_check.py`: the kill/resume snapshot and the resume lookup now resolve case dirs from the
  rows' own `speaker_case_dir` (`_case_dirs`), with the old `<run_dir>/speaker` glob only as a
  fallback for pre-2026-12-13 artifacts. Its selftest still passes both branches.
- `smoke_v1d_chain.py` calls `smoke_check.py --run <main> --replay <replay>` again (MISSING /
  RE-SOLVED / SECONDS CHANGED are hard failures), and bounds the replay with
  `--max-evals <main run rows>`: cache hits never consume `--budget`, so without that cap the replay
  would keep drawing past the proof it already holds and spend real solves.
- Tests: `test_two_run_dirs_share_one_case_cache` (two run dirs, one solve call, second row `hit` with
  identical seconds), `test_a_changed_identity_or_stored_record_resolves_again` (box / model /
  score_id / grid_id each re-solve exactly once), `test_the_case_dir_ends_with_the_design_hash`,
  and `test_evaluate_passes_the_context_cache_dir_to_the_speaker_case` (the wiring).

A run started before this change keeps its cases under `<run_dir>/speaker/`; it is a miss and
re-solves once. No stored evidence was moved or rewritten.

## What B still must sign

1. **The replay criterion** (Cause B): decided 2026-12-13 — kept as written; the cross-run cache is
   implemented and the v1d night can now satisfy it.
2. **One classification question, proposed not implemented** (see the 2026-12-13 block in
   `NOTES_FOR_SENIOR.md`): should a `GpuBusyError` during the in-loop speaker solve classify as
   `CATEGORY_TRANSIENT` (infrastructure stop / retry) instead of `CATEGORY_SPEAKER` (design refusal)?
   That changes `evaluate()`'s "NEVER raises" contract and the `budget_counts.speaker_invalid`
   accounting, so it was not made here. Fix A removes the trigger; the classification gap remains the
   reason a foreign lock could ever be scored as a design again.

Not touched: `runs/.gpu.lock`, any PAUSE file, `01_CONTRACTS.md`, the objective versions, any
campaign result, and any GPU process.
