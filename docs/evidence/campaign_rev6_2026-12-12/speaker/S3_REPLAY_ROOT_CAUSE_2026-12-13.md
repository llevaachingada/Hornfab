# S3 replay proof — root cause, fix, and the clean rerun (2026-12-13)

Status: **diagnosed and fixed offline; the rerun is queued as a night job and has NOT run.** No GPU
solve was started, no lock deleted, no process killed in this work. The GPU held the Roll V2 CMA
chain throughout.

Two independent causes, both real:

- **A. infrastructure race (fixed).** The v1c replay ran beside rev6c's live `g4_v2p_wall_seed`
  search. The in-loop speaker installed solve locked `<repo>/runs/.gpu.lock` while its owning search
  held `runs/smoke_speaker_v1c_replay/.gpu.lock`, refused on rev6c's holder, and the refusal was
  scored as a design (`installed_solve_failed`, J=1000) until CMA stopped with
  `strict_uneligible_seed`.
- **B. the replay criterion itself is not implementable (open, needs B).** `smoke_check.py --replay`
  demands `speaker_cache == "hit"` in a *fresh* run dir, but the speaker case cache is per run
  (`speaker_fitness.speaker_case_dir(run_dir, hash) -> <run_dir>/speaker/<hash>`); a fresh dir
  re-solves every design and reports `speaker_cache: "solved"`. Even with a free GPU the `--replay`
  assertion can only fail. Fixing A alone would not have produced a passing proof.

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

The two candidate rulings (both are B's call, one is a contract/implementation decision):

1. **Restate the proof as determinism**: a fresh-dir replay must reproduce the same solved design set
   and the same scores from the same config and seed, reporting the cache-hit count as data. This is
   what `smoke_v1d_chain.py::compare_runs` measures; nothing about the pipeline changes.
2. **Make the speaker case cache cross-run** (shared root keyed by design hash + box + grid + mesh
   sha, e.g. under `system_runs` or a `--speaker-cache-dir`): then a fresh-dir replay really is a
   re-score with `speaker_cache: "hit"` and the current `--replay` assertion becomes true. That is a
   storage/contract change with its own tests, not a smoke-script edit.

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
angle-gate refusal, replay re-solving the same designs from a fresh process, `SMOKE CHECK: PASS` on
the main run, and the cross-run line `cache hit 0, cache solved N` with
`CROSS-RUN CRITERION PENDING B`.

## What B must sign

1. **The replay criterion** (Cause B): determinism-only (option 1), or a cross-run speaker cache
   (option 2). Until then S3 has a passing rows/kill-resume proof (v1c, unchanged code path) and a
   replay that can only be evidence, not a pass.
2. **One classification question, proposed not implemented** (see the 2026-12-13 block in
   `NOTES_FOR_SENIOR.md`): should a `GpuBusyError` during the in-loop speaker solve classify as
   `CATEGORY_TRANSIENT` (infrastructure stop / retry) instead of `CATEGORY_SPEAKER` (design refusal)?
   That changes `evaluate()`'s "NEVER raises" contract and the `budget_counts.speaker_invalid`
   accounting, so it was not made here. Fix A removes the trigger; the classification gap remains the
   reason a foreign lock could ever be scored as a design again.

Not touched: `runs/.gpu.lock`, any PAUSE file, `01_CONTRACTS.md`, the objective versions, any
campaign result, and any GPU process.
