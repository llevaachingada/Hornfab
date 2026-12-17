# STATUS_S - Lane S (whole-speaker engine)

Protocol 2026-12-11 (lanes/PROTOCOL.md) governs. ASCII only.

## SIGNALS

PARITY_TOOL: READY v3 - v2 parity PASS on both mesh policies (on-axis 0.010/0.009 dB, RMS60 0.019/0.013 dB, beamwidth 0.160/0.170 deg, dL_spk 0.0000/-0.0001, same fc+slope); S1 numbers below; B to review
GRID: READY v1 - keep 28 (g28_5dd2b042); evidence speaker/grid_choice.json + grid_cause.json; see GRID below
KAPPA: READY v3 - 0.49933954412631865 fitted on the SEARCH grid (digest 2fbd08b5547c2a89; LOO 0.3827-0.6661); B's one-line blocker fixed (kappa_status derives the grid id and the LOO from the record), digest unchanged
SMOKE: WORKING v9 - the 11:47 fresh run runs/smoke_speaker_v1c/20261212T161357Z-screen-a5a42b passes the ROW and RESUME proof: 15 solved rows (l_spk 2.78-3.08, fc 800, 100-136 s each), one legitimate angle-gate refusal (n=15, delta H -5.74 / V 1.19), and both pre-kill cases untouched (129.0 s / 112.4 s, original mtime). Only the cross-run cache proof is missing: the replay run 20261212T171750Z-screen-b62d67 hit GpuBusyError at its seed (g4 wall job held the lock), so 0/15 designs replayed; rerun that replay on a free GPU and the checker with --replay. Also fixed a strict-loop defect the run exposed: a gate refusal now draws a replacement (new Outcome.resample) instead of stopping the run as strict_uneligible.
LAND: READY v6 - A's bfafb536 predates the grid/kappa/model edits, BOTH smoke fixes, the speaker validity accounting and the strict gate-resample fix (solver_meta in the case record, standalone response.npz written before the score), so a second land is needed; exact files below
BO_TOOL: READY v1 - tools/analysis/rev6_bo_follow.py + tests/test_rev6_bo_follow.py (12 passed in 17.7 s); round-trip 0.000e+00 for fav008_roll_v2, osse_rollback, biradial, v2p, native v2 OSSE; dry runs on two real runs; B PASS v2 (sha c9561330da59775f), so A may land it with the set below
S3_CHECKER: READY v4 - B's Findings 4-5 resolved: resume proof is now a pre-kill snapshot (case.json mtime_ns + seconds must be identical after the resume; ndjson prefix kept), because the runner never re-emits solved candidates; the cache hit is proved separately with --replay on a fresh dir (every design back as cache hit, same solve seconds). Row checks unchanged plus finite values, increasing rows, no hash twice. Selftest covers PASS / rewritten case / solved twice / replay hit / replay re-solve; positive control on the invalid run 8/8 FAIL, 32 problems, exit 1.
S3_ACCOUNTING: FIXED v1 - B's validity-accounting defect (science/S3_CHECKER_REVIEW.md): error-free speaker_v1 refusals are CATEGORY_SPEAKER (not tell-eligible, not a valid budget unit), counted speaker_invalid in run.json, printed as speaker_failed: N of M; 3 consecutive pipeline refusals raise SpeakerUnhealthyError (SolverUnhealthyError subclass, resumable), while angle-gate refusals never abort. outcomes/budget/cma/cma_me/cli + tests; 216 focused tests pass.
S4: READY v1 - SPK-12H/12L configs validated (speaker_v1, budget 60, height 250-340, Home brief): examples/typologies/campaign_rev6_2026-12-12/spk12{h_7b8c,l_0523}.yaml
GPU_REQUEST: DONE v1 - both parity runs done inside the 00:27 ET pause and PASS; no GPU work requested from Lane S until the smoke is unparked
TO_A: GPU lock is now HELD by pid 33900 (hf_band_audit.py from .claude/worktrees/hf-research, started 10:25:56, not a campaign job); wait for it, never kill or delete runs\\.gpu.lock, then run the v1c smoke. Also: the 07:32 smoke cannot pass - it imported the pre-fix module (defect 2: standalone response.npz written after the score). Stop it, land LAND v4, then run a FRESH smoke as runs/smoke_speaker_v1c with the snapshot/kill/resume/replay proof; GPU is free

## RESUME

Next step if this chat is lost:
1. read this file and `lanes/PROTOCOL.md`; S1/S2/KAPPA/GRID/BO_TOOL/S4/S5 are done and reviewed.
2. S3 is the only open item: the two smoke defects are fixed in `evaluate.py` and
   `speaker_fitness.py`; A must land LAND v4 and run a FRESH 10-candidate smoke in
   `runs/smoke_speaker_v1c` (never resume v1 or v1b), with a `snapshot` before the kill and the
   `--pre-kill` / `--replay` checks after it.
3. then update SMOKE and LAND signals and wait with `wait_lanes.py --lane S`.

## DECISIONS

2026-12-11, parity comparison: sample-to-sample at the stored frequencies, no complex interpolation (protocol section 3 S.1; the old tool interpolated across ~180 deg phase steps and produced a false 2.2-2.5 dB error). The comparison now REFUSES differing grids (`_require_same_grid`, tested).
2026-12-11, parity output: the half solve also writes the balloon pressure and the tool scores BOTH fields with the current score, so the parity summary carries `dL_spk`, `d_fc`, `slope` (the measured half-model error). The tool calls `worker.shutdown()` in a finally block: one measurement, no Julia host left behind.
2026-12-12, in-loop model: `HORNLAB_SPEAKER_HALF=0|full` selects the full model (protocol section 5 fallback); half is the default; the model is part of the cache identity and of every candidate's terms.
2026-12-12, any horn type: `tools/analysis/rev6_bo_follow.py`... (see below) and `speaker/any_horn_type_check.py` prove the installed engine builds `fav008_roll_v2` and `osse_rollback` designs, not only `sculpted_rosse_dir_v2p`.
2026-12-12, kappa freeze: 13 rows, Home brief + 12-inch + horn EPW 8 + centred + W1 measured and inside the gate, one row per horn; leave-one-out 0.271-0.453 (full-grid fit) then 0.383-0.666 after the search-grid fit.
2026-12-12, search grid: keep 28 samples (`g28_5dd2b042`). Measured: no addition set reaches every case within 0.05 of the common shift (28 -> 0.206 worst; +4 mids -> 0.134 with 9 cases over; +7 mids -> 0.127 with 3 over), because the shift is a roughness read (R_PIR) that densification moves rather than removes. The protocol's "solve time grows 30 % or less" branch therefore does not apply; the full-grid re-solve of each segment's top candidates before promotion (protocol section 4) is the safeguard.
2026-12-12, kappa grid: kappa is fitted on the grid the optimiser optimises (28), not on full-grid L_spk. IQR(L_spk) over the 13 calibration rows is 0.0845 on 51 samples and 0.1501 on 28, so a full-grid kappa would leave F at 0.28 of L_spk's spread instead of 0.5. Same rows, same score id.
2026-12-12, S3 defect 2: `evaluate.py` persists `designs/<hash>/response.npz` only after the fitness, but `speaker_score` needs that standalone horn curve for the >4 kHz splice; the speaker branch now writes it with `solve_cache.save_response` before scoring (same bytes, no new solve), so every candidate - not only the stored seed - is scorable. Pinned by `test_the_standalone_response_written_before_scoring_is_enough`.
2026-12-12, S3 defect 3 (B): a speaker_v1 row can be error-free and still be a 1000-point penalty; the budget counter treated it as valid, so the smoke finished '10 valid of 10' with 15 penalties. Such rows are now `speaker_invalid` (never valid, never told) and printed in the summary. Three consecutive PIPELINE refusals abort the run resumably, mirroring MAX_CONSECUTIVE_SOLVE_FAILURES; angle-gate refusals are real design refusals and never abort. No acceptance limit, score or gate constant changed.
2026-12-12, shared helper: `lanes/wait_lanes.py` crashed on a non-ASCII character in another lane's status under the cp1252 console; stdout now reconfigures with `errors="replace"`. Behaviour and exit codes unchanged; it still writes only `lanes/.seen_<lane>.json`.
2026-12-12, S3 resume proof: the runner does not re-emit solved candidates on `--resume`, so the proof is (a) every pre-kill `case.json` keeps its mtime_ns and `seconds` (nothing rewritten) and (b) a fresh-dir replay from the same config and seed returns every design with `speaker_cache: "hit"` and the same solve seconds. A re-emitted hit row is not required and a re-solve is not mistaken for a hit (`science/S3_CHECKER_REVIEW.md` Finding 4; `speaker/smoke_check.py` implements it with `snapshot`/`--pre-kill`/`--replay`).

## GPU_REQUEST (for A) - DONE v1, no action left

Both parity cases ran inside the 00:27 ET pause, one fresh process each, and both PASS at identical
frequencies (S1 table below). Results:
`docs/evidence/campaign_rev6_2026-12-12/speaker/parity/{FAV-001__12in,LEAD-500__12in}.json`.
No GPU work is requested from Lane S until the smoke is unparked; the commands below are the record
of what was run.

```powershell
cd C:\Users\hunte\Hrns\hornlab-search
$env:HORNLAB_GPU_LOCK="refuse"
.venv\Scripts\python.exe tools\system\speaker_solve_parity.py run --case FAV-001__12in
.venv\Scripts\python.exe tools\system\speaker_solve_parity.py run --case LEAD-500__12in
```

## Fallback armed (protocol section 5, if parity fails at identical frequencies)

`HORNLAB_SPEAKER_HALF=0` switches the in-loop installed solve to the FULL model with no code change:
the same fitness, the same score, the same cache, with `model: "full"` in the cache identity and in
every candidate's terms. Cost per candidate rises from the half model's ~25 % of a stored full solve
to a full solve (~250-450 s at 12-22k unknowns over the 28-sample grid), so the smoke's budget 10
would take roughly an hour; protocol section 5's "fewer candidates" is then `--budget 4`. The smoke command
with the fallback is the same with `$env:HORNLAB_SPEAKER_HALF="0"` added.


## SMOKE (for A) - commands (state is in SIGNALS: BLOCKED v8, restart after defect 3)

Preflight already run here: `campaign_size_policy --config spk_smoke_10.yaml` passes (0 failures) and
`load_config` reads `fitness='speaker_v1' budget=10 algorithm=cma quadrants=1 epw=8.0`.
`smoke_preflight.py` also ran the in-loop BUILD path on the smoke seed with no solve:
design `7b8c0a55d1f3`, grid `g28_5dd2b042`, box `12in`, half model, windows H 80 / V 50, half mesh
8,443 points / 16,529 triangles, quadrants 14 (yz), cabinet min quality 0.4427, area error
0.000381 %, 193 free edges all on x=0, no non-manifold edge. So the first candidate's mesh is not a
surprise; the only untested part at A's pause is the GPU solve itself and the score behind it.

```powershell
cd C:\Users\hunte\Hrns\hornlab-search
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
$env:HORNLAB_GPU_LOCK="refuse"; $env:HORNLAB_SPEAKER_BOX="12in"
.venv\Scripts\python.exe -m hornlab_search.cli search `
  --config docs\evidence\campaign_rev6_2026-12-12\speaker\spk_smoke_10.yaml `
  --runs-dir runs\smoke_speaker_v1c --budget 10
```

Kill (Ctrl-C in the console, or `Stop-Process -Id <pid>`; never `taskkill /IM julia.exe`), then
`hornlab-search gpu-clean` before the next measurement. Resume:

```powershell
$env:HORNLAB_GPU_LOCK="refuse"; $env:HORNLAB_SPEAKER_BOX="12in"
.venv\Scripts\python.exe -m hornlab_search.cli search --resume runs\smoke_speaker_v1c\<run_dir>
```

Resume proof: each finished candidate has `runs\<run_dir>\speaker\<design_hash>\{mesh.msh,case.json,
fields.npz,score.json}`; a resume with an unchanged cache re-scores from `fields.npz` and does NOT
re-solve (`speaker_cache: "hit"`). A kill during a solve leaves `fields.partial.npz`, never treated
as solved (tested).

With defect 3 fixed, a smoke whose whole-speaker path is still broken does not run to 10 penalty
rows: 3 consecutive PIPELINE refusals abort it resumably (`SpeakerUnhealthyError`) and the summary
prints `speaker_failed: N of M`. If that happens, S3 is still FAIL - send me the `speaker_reason`
line and do not resume until it is fixed. The seed row (`7b8c0a55d1f3`) is expected around
`l_spk 2.91-2.93`, fc 800 LR2. Verify the finished run with the acceptance checker (exit 0 = S3 row evidence):

```powershell
# before the kill
.venv\Scripts\python.exe docs\evidence\campaign_rev6_2026-12-12\speaker\smoke_check.py snapshot `
  --run runs\smoke_speaker_v1c\<run_dir> --out speaker\pre_kill.json
# after the resume
.venv\Scripts\python.exe docs\evidence\campaign_rev6_2026-12-12\speaker\smoke_check.py `
  --run runs\smoke_speaker_v1c\<run_dir> --expect-hit <first row after the kill> --pre-kill speaker\pre_kill.json
```

## LAND (LAND v6: what A may commit now)

A's `bfafb536` (LAND v1) committed `speaker_solve.py`, `speaker_score.py`, `speaker_fitness.py`,
`evaluate.py` and the `two_way_library.py` facade. Those files and the fitness/score tests have
changed since, and the parity tool, the smoke checker and the BO adapter are new. Exact set:

- `hornlab_search/search/evaluate.py` (defect 2 fix: the speaker branch writes the standalone horn
  `response.npz` before the score runs; no other behaviour change)
- `hornlab_search/search/outcomes.py` (new `speaker_invalid` category: an error-free speaker
  refusal is never a complete score), `hornlab_search/search/cma.py` + `cma_me.py` (budget
  accounting, `speaker_failed` summary, 3-consecutive pipeline-refusal stop), `cli.py` (prints
  `speaker_failed: N of M`)
- `hornlab_search/system/speaker_solve.py` (grid id helper; unchanged otherwise)
- `hornlab_search/system/speaker_score.py` (installed grid id in the diagnostics; EPW label fix)
- `hornlab_search/search/speaker_fitness.py` (kappa re-frozen on the search grid, grid id + model in
  the cache identity, full-model selector, unmeasured-angle refusal, `solver_meta` in the in-loop
  case record, stale meta-less cache entries re-solved)
- `tools/system/speaker_solve_parity.py` (NEW: sample-to-sample comparison, balloon saved, host shutdown)
- `tests/test_rev6_speaker_solve.py`, `tests/test_rev6_speaker_score.py`,
  `tests/test_rev6_speaker_fitness.py`, `tests/test_rev6_speaker_parity_compare.py` (216 focused tests
  across the speaker, outcome, budget, cma and evaluate modules; includes the smoke-fix regressions)
- `docs/evidence/campaign_rev6_2026-12-12/speaker/**` (including `smoke_check.py`, the S3 acceptance
  checker: per-row status/cache/score-id/grid-id/solver_meta, `--expect-hit` + `--pre-kill` for the
  resume proof; `smoke_check_selftest.py` proves both branches)
- `tools/analysis/rev6_bo_follow.py`, `tools/analysis/rev6_bo_follow_roundtrip.json`,
  `tests/test_rev6_bo_follow.py` (BO follow-up adapter, protocol section 4b; B **PASS v2** at sha
  c9561330da59775f, so it may land with this set; `PYTHONPATH` must point at the checkout when
  running its tests, and it must import `hornlab_search` from the runtime copy when A runs it)
- `examples/typologies/campaign_rev6_2026-12-12/spk12h_7b8c.yaml` and `spk12l_0523.yaml` (S4
  speaker-lineage configs: `fitness: speaker_v1`, budget 60, `g_height_mm` 250-340, Home brief
  content sha16 f289e93c4d5e76ea; both validated by `campaign_size_policy`). They sit in Lane B's
  directory but are Lane S's S4 work order; B may comment, A may commit them for Queue 2.

Nothing else. B's BO_TOOL verdict is now on STATUS_B (PASS v2, sha c9561330da59775f), so the adapter can land with this set.

## Done (evidence paths under speaker/)

- S1 CPU: full-model hash parity both mesh policies; half audit; 26 tests (`test_rev6_speaker_solve.py`).
- S1 parity tool fixed: no interpolation, balloon saved, host shut down, 4 regression tests
  (`test_rev6_speaker_parity_compare.py`).
- S2 v2: `S2_readout_v2.md` + `cases_v2/` (50 scored, 1 refused for a 2 m vs 10 m frame); 20 tests.
- S3: `speaker_fitness.py` + dispatch, 22 tests; kappa frozen v2; mesh sha, model and score id in the
  cache identity; unmeasured angle refused before any solve.
- Any horn type: `any_horn_type_check.py` -> `any_horn_type_check.json` (fav008_roll_v2 8,186
  unknowns; osse_rollback 9,522; both quadrants 14/yz, free edges all on x=0, no solve).
- S5: narrow cabinets built+audited (`S5_cabinet_width_variants.md`); woofer waveguide declined
  (`S5_woofer_waveguide_feasibility.md`).

## GRID (protocol section 3 S.3) - keep 28 samples, `g28_5dd2b042`

Measured on the stored fields (`grid_choice.py`, `grid_cause.py`; 23 EPW8 cases, 10-inch included):

| grid | samples (solve) | time vs 28 | common shift | max abs residual | cases over 0.05 |
|---|---|---:|---:|---:|---:|
| 28 (base) | 28 | +0 % | -0.0636 | **0.206** (9398) | 5 |
| + 1/12-oct mids of 1.6-4 kHz, 4 points | 32 | +14.3 % | -0.0667 | 0.134 (a6b3) | 9 |
| + all seven 1/12-oct mids of 1.6-4 kHz | 35 | +25.0 % | -0.1524 | 0.127 (a6b3) | 3 |
| + the stored top sample (seam) | 28 | +0 % | unchanged | unchanged | 5 |

**Cause.** Not fc or slope: the four diagnosed cases keep the same fc and slope on both grids
(`grid_cause.json`). The shift is in the loss terms, dominated by R_PIR (+0.05 to +0.10 for the three
positive outliers) with NBD_ON moving the other way. The 1/2-octave band edges are fixed at 300-8000,
so the bands do not move; what moves is the value the sparse curve is read at inside each band. That
is a roughness sensitivity, and densification moves the outliers around (a6b3 becomes the worst)
rather than removing them. The seam sample changes nothing because 4031.747 is already the nearest
stored sample to the grid's 4000 Hz.

**Decision (protocol rule):** no candidate grid gets every case within 0.05, so the "solve time
grows 30 % or less" branch does not apply. Keep 28 for searching and re-solve each segment's top
candidates on the full grid before promotion (already required by protocol section 4, "Confirm before
promoting"). Do not add frequencies for now.

**Emulation caveat.** The search-grid L_spk here is emulated by restricting the stored 51 samples;
a real 28-sample solve puts 300.0 Hz where the emulation uses the nearest stored sample (317.48),
plus one sample below 300 Hz so the score band is covered. That is a constant-ish edge
approximation and is why the common shift is quoted, not an absolute score.

## KAPPA (protocol section 3 S.4) - frozen on the search grid

`kappa = 0.49933954412631865`, digest `2fbd08b5547c2a89`, `KAPPA_IS_FROZEN = true`.
Same 13 rows as before (Home brief, 12-inch, horn EPW 8, centred, W1 measured and inside the gate,
one row per horn). The grid did not change, but the earlier freeze used FULL-grid L_spk while the
fitness multiplies the SEARCH-grid L_spk; measured over the calibration rows IQR(L_spk) is 0.0845 on
51 samples and 0.1501 on 28, so the full-grid kappa would leave F at 0.28 of L_spk's spread instead of
the intended 0.5. Fitted where the optimiser optimises: `kappa * IQR(F) = 0.5 * IQR(L_spk) =
0.075074`. Leave-one-out 0.383-0.666 (span 0.28, 13 rows): do not quote kappa beyond that. Evidence
`kappa_calibration_search_grid.json`.



## BO_TOOL (protocol section 4b) - READY v1

`tools/analysis/rev6_bo_follow.py`. Trigger `max(20, 3 x searched controls)` (24/33/60), refuses
below it with one line; identity on brief, score id, grid, mesh/solve spec, source, fidelity, ordered
searched keys, generator spec, links, pinned values; bounds are NOT identity (earlier solves inside
the new bounds are reused, outside are typed refusals). Every admitted row is encoded from its own
recorded knobs and accepted only if the decoded design hash equals the stored one.

- CPU round trip: **0.000e+00 max unit error** for `fav008_roll_v2`, `osse_rollback`, biradial,
  `sculpted_rosse_dir_v2p` and native v2 `OSSE` (3 real designs each, hashes in
  `rev6_bo_follow_roundtrip.json`). **Nothing is left on CMA.**
- Dry runs: `fav008_roll_v2` run `20261203T023110Z-screen-a1df06` -> 120/120 rows, 8 controls,
  trigger 24 PASS, fit 3.2 s, propose 1.9 s, GPU idle 11.8 % at batch 1. `osse_rollback` run
  `20261028T150022Z-screen-c19113` -> 39 rows (1 typed `row_not_ok invalid_envelope`), 9 controls,
  trigger 27 PASS, idle 14.2 % at batch 1. Keep `--batch 1` (rows already capped at 256).
- Resume without duplicate: 2 proposals issued, resume with no new rows issued none and refitted
  nothing (2.13 s total).
- Proposals are written to the existing `BenchmarkJournal` (`proposal_journal.jsonl`); A dispatches
  `journal.recover().unresolved` and must not re-journal the same index through `Problem.solve`.
- Frozen-code contradiction, worked around without touching `bo/**`: `turbo.propose_turbo` cannot
  publish point-grid/CAD designs because `bo.data.materialize_geometry` refuses them; the adapter
  runs the same TuRBO step `optimizer_benchmark.run_turbo` uses (the arm that produced section 4b's 3/3
  evidence). Stated in the module docstring.
- First cohort proof costs ~126 s for 120 designs (generator re-materialisation); the state cache
  makes resumes 1.4 s. Native `search.links` runs are refused (not one of the five target types).

## SMOKE fix, proven on the real smoke fields

The invalid run's own fields were scored to prove the fix is sufficient (copy + the solver's own
`angle_convention` / `balloon_layout` restored, no re-solve):

```
score OK: speaker_l_spk_v2  l_spk 2.9251  fc 800.0 LR2  delay 0.5385 ms
grid g28_5dd2b042  epw 8.0
```

So the in-loop path now produces a real `speaker_v1` value; the seed (`7b8c0a55d1f3`) scores 2.9251 on
the 28-sample grid against 2.9231 on the stored 51-sample grid, which is the grid shift, not an error.
Two regression tests pin it: the in-loop record carries `solver_meta`, and a case without it is
re-solved rather than scored into a penalty. The smoke process A armed at 00:43 ET started before this
fix and still shows rows 0-7 as `score_failed` - expected, not a second bug; it re-imports nothing, so
the smoke must be a fresh process. Focused CPU suite after the fix: 89 passed
(`test_rev6_speaker_{solve,score,fitness,parity_compare}.py`, `test_rev6_bo_follow.py`).

**Acceptance check for the S3 PASS evidence** (CPU, reads run artifacts, never solves):

```
# BEFORE the kill
.venv\Scripts\python.exe docs\evidence\campaign_rev6_2026-12-12\speaker\smoke_check.py snapshot --run runs\<smoke run> --out <pre_kill.json>
# after the smoke
.venv\Scripts\python.exe docs\evidence\campaign_rev6_2026-12-12\speaker\smoke_check.py --run runs\<smoke run> --expect-hit <first row after the kill> --pre-kill <pre_kill.json>
# cross-run cache proof (fresh dir, same config and seed)
.venv\Scripts\python.exe docs\evidence\campaign_rev6_2026-12-12\speaker\smoke_check.py --run runs\<smoke run> --replay runs\<fresh replay dir>
```

Per row it requires `speaker_status: solved`, finite `speaker_l_spk`, `speaker_cache` in
{solved, hit}, row numbers strictly increasing, no design hash solved twice, and that the row's case
has `score.json` (live score id, grid id, model, design hash) and `case.json` with the H/V
`solver_meta`. Resume proof (B's Finding 4, `science/S3_CHECKER_REVIEW.md`): the runner does not
re-emit solved candidates, so the snapshot's `case.json` mtime_ns + `seconds` must be IDENTICAL after
the resume (any rewrite is the failure the flag exists to catch), and the ndjson prefix must survive.
The cross-run hit is proved separately by `--replay`: every design must come back `cache: hit` with
the same `speaker_solve_seconds`, and the replay's `run.json` config name + config sha + cma seed must
match the first run (printed either way). The snapshot includes only `status: solved` cases with a
finite `seconds`, so a candidate killed mid-solve (which the resume legitimately completes) is never
treated as solved evidence. `smoke_check_selftest.py` exercises PASS, rewritten case, solved twice,
replay hit, replay re-solve and replay seed mismatch; positive control on the invalid run: snapshot
8 rows / 8 solved cases with `2dc2160a9f84` skipped as in-flight, check 8/8 FAIL, 32 problems, exit 1.

## SMOKE defect 2 (07:32 run): the standalone horn curve was written too late

`runs/smoke_speaker_v1b/20261212T123200Z-screen-a734ae` (the 07:32 restart) rows, verbatim:

```
0 3.238  solved solved l 2.914113739012881 xo 800.0 secs 118.5
1 1000.0 score_failed solved l None  secs 104.4
2 1000.0 score_failed solved l None  secs 110.9
3 1000.0 score_failed solved l None  secs 99.6
4 1000.0 score_failed solved l None  secs 126.7

UnsupportedCurve('no standalone horn response (response.npz + metrics.json) for design f32108df63cc')
```

The installed solves are fine (110-127 s, cache `solved`). The failure is ordering: mtimes for
`f32108df63cc` show `speaker/fields.npz` 07:36:18 and `designs/response.npz` 07:36:19 - the standalone
horn curve is written by `_persist`, one step AFTER the speaker score runs, and `speaker_score`
needs it for the >4 kHz splice (the installed solve stops at 4031.747 Hz). The seed scored only
because its design dir already held a stored library response. Scoring the same case now, with the
file on disk, gives `l_spk 2.8207` / `2.9705` for the two candidates, so the fields themselves are
good.

Fix (evaluate.py, speaker branch): write the horn response before scoring, with the same writer
`_persist` uses, so the bytes are identical:

```python
design_dir.mkdir(parents=True, exist_ok=True)
solve_cache.save_response(design_dir / "response.npz", st["resp"])
sfit, sterms = speaker_terms_for(...)
```

Regression test: `test_the_standalone_response_written_before_scoring_is_enough` scores a case with
`response.npz` present and `metrics.json` absent. Focused suite after the fix: 97 passed
(`test_rev6_runtime_fitness`, `speaker_{solve,score,fitness,parity_compare}`, `bo_follow`).

Seed note: the run's seed row scored `l_spk 2.9141` against 2.9251 from the invalid run's stored
fields. The 0.011 is inside the 0.05 tie margin; it comes from a freshly solved installed field and
a freshly spliced standalone curve, not from a different grid or score id.



## SMOKE defect 3 (B): "10 valid of 10" while every row was a penalty

The 07:32 run reported:

```
budget counts: valid, 10 valid of 10 budget, 0 refusals free, attempts 10/560
search OK
```

with 15 error-free rows at `objective 1000.0`. The counter saw `ev.error == ""` and called each one
valid; nothing stopped the run and nothing in the summary said the whole-speaker score never
succeeded (B, `science/S3_CHECKER_REVIEW.md`).

Fix (accounting and reporting, no limit/score/gate change):

- `outcomes.classify` returns a new `CATEGORY_SPEAKER` (`speaker_invalid`) for an error-free row whose
  terms say `fitness_id: speaker_v1` and `speaker_status != "solved"`; it is never
  `strict_tell_eligible` and never `budget_counts_valid`.
- `cma.budget_count` counts it as `speaker_invalid`, not `n_valid`; the strict counters do the same and
  the pre-kill boundary carries the count across a resume. `run.json` gains
  `budget_counts.speaker_invalid` only when it is nonzero (other runs keep the old schema).
- the CLI and both search summaries print `speaker_failed: N of M attempts` when N > 0.
- 3 consecutive PIPELINE refusals raise `SpeakerUnhealthyError` (a `SolverUnhealthyError` subclass, so
  the existing resumable abort path is used). Angle-gate refusals are real design refusals and never
  abort; without the breaker the accounting fix would silently spend the 4x-budget attempt cap on a
  broken path.

Tests: `test_speaker_v1_penalty_row_is_a_refusal_not_a_complete_score`,
`test_a_speaker_v1_failure_is_speaker_invalid_not_a_valid_budget_unit`,
`test_three_consecutive_speaker_refusals_stop_the_search_resumably`,
`test_angle_gate_refusals_are_counted_but_never_abort_the_search`. Focused suite: 216 passed.



## SMOKE v1c (11:47) - rows and resume PASS, replay pending

Run `runs/smoke_speaker_v1c/20261212T161357Z-screen-a5a42b` (config `spk_smoke_10_speaker_v1`, sha `1af7d82d93bf`, seed 121201), checker verbatim (no replay):

```
n 0-14 solved, l_spk 2.7788-3.0842, fc 800, secs 100.7-136.0
n 15 refused angle_gate_failed  delta H -5.7420 / V 1.1877
solved rows 15, gate refusals 1
resume proof: snapshot has 2 rows and 2 case dirs
  untouched 7b8c0a55d1f3 (129.0 s, original mtime)
  untouched f32108df63cc (112.4 s, original mtime)
resume proof: rows after the kill [2..15]; cache hits none (runner does not re-emit)
SMOKE CHECK: PASS
```

The replay (`runs/smoke_speaker_v1c_replay/20261212T171750Z-screen-b62d67`, same config sha and cma seed) stopped at its seed with `GpuBusyError(... g4_v2p_wall_seed.yaml ... pid 29604 ...)` and `speaker_status: installed_solve_failed`, so the cross-run cache proof is NOT yet earned: rerun the replay when the GPU is free, then `smoke_check.py --run <v1c run> --replay <replay run>`. Nothing in the code failed; the lock was busy.

The same run exposed a strict-loop defect: the gate refusal at n=15 ended it with `stop_reason: strict_uneligible`, i.e. one out-of-window horn would end a Queue-2 search. Fixed: `outcomes` marks a gate refusal with `resample=True` (and keeps `deterministic_refusal=False`, so the GPU accounting still counts the backend call), and the strict loop draws a replacement for it, exactly as for a geometry refusal. `test_strict_resample_replaces_a_gate_refusal_instead_of_stopping` pins it; the 217-test focused set passes.

## S1 parity v2 (sample to sample) - **PASS, both mesh policies**

51/51 samples, no interpolation, one fresh process per case, balloon saved, host shut down.

| case | policy | half mesh | on-axis max | RMS60 max | beamwidth max | all_pass | L_spk full -> half | fc / slope | half solve |
|---|---|---:|---:|---:|---:|---|---|---|---:|
| FAV-001__12in | horn EPW 6 | 8245 / 16129 | **0.010 dB** | 0.019 dB | 0.160 deg | **True** | 2.9206 -> 2.9206 (d -0.0000) | 900 / LR2 same | 214.8 s @ 51 |
| LEAD-500__12in | horn EPW 8 | 8017 / 15685 | **0.009 dB** | 0.013 dB | 0.170 deg | **True** | 2.9954 -> 2.9954 (d -0.0001) | 800 / LR2 same | 189.9 s @ 51 |

Limits were not touched (0.3 dB on-axis per driver, 0.5 dB RMS within +-60 deg, 1.5 deg beamwidth).
The half model reproduces the full solve to a hundredth of a dB and the score to 1e-4; the v1 failure
was entirely the complex interpolation, as the protocol diagnosed. Full/half time ratio 2.03 and 2.06
at the same 51 frequencies.

**Measured half-model error:** `dL_spk = 0.000` with the same fc and slope on both cases, so the tie
margin is `max(0.05, 0.000) = 0.05`. The grid-thinning error is separate (GRID section: one horn moves
0.2) and is why segment tops are re-solved on the full grid before promotion.

**Seconds per candidate:** 190-215 s for the half model at 51 frequencies; at the 28-frequency search
grid that scales to roughly 105-120 s of solve plus the CPU rebuild (~20-40 s) and the score (~2 s),
i.e. about 2-3 min per gated candidate. That is inside S1's "up to 3 min per candidate: run it on
every gated candidate" branch, so no candidate needs to be skipped.


## B review support (S-ready questions 1-3), from `b_review_support.py`

Five owner-named cases, `speaker_l_spk_v2`, all at 800 Hz except FAV-001__12in (900):

```
case                          fc slope    tau  tau_fit  n  phi_fc  residual  dip_db ripple dir
FAV-001__12in                900 LR2  0.582    0.859  0  -3.292  -7.4e-03    8.51   0.91 v_m40
LEAD-420__12in               800 LR2  0.552    0.985  0  -2.776  +0.0e+00   17.63   1.82 v_p40
7b8c0a55d1f3__12in           800 LR2  0.537    0.961  0  -2.701  +0.0e+00   23.73   2.06 v_p40
HOME-B__10in                 800 LR2  0.539    0.889  0  -2.707  +0.0e+00   34.68   2.49 v_p40
FAV-010__12in                800 LR2  0.974    1.355  0  -4.896  +0.0e+00   12.87   2.27 v_p40
```

1. **Phase residual at fc:** 0 to 7.4e-3 rad (<= 0.42 deg) between the applied tau and the on-axis
   in-phase condition. The one non-zero value is a print/rounding residue, not a cycle error.
2. **Cycle choice:** `n = 0` in all five (tau nearest the 600-1600 Hz group-delay fit), never on a
   cycle boundary.
3. **Pre-EQ dip:** every one of the five FAILS the crossover-physics detector at a +/-40 deg VERTICAL
   direction, 8.5-34.7 dB, while the on-axis ripple is only 0.9-2.5 dB. The on-axis alignment is
   right; the vertical null is the physics of a 441-484 mm driver spacing at the crossover, and the
   common EQ hides it on axis. This is why `L_spk` never promotes a speaker alone.

## Open / waiting

- S1, S2, KAPPA, GRID, BO_TOOL, S4 and S5 are B-PASS or READY. S3 is one step from PASS: the v1c
  run's rows and resume are PASS, the strict gate-resample fix is in, and only the GPU-busy replay
  must be rerun (same config and seed, fresh dir) before B can sign.
- Queue 2 launches when S1/S2/S3 PASS and A lands this LAND; nothing else from Lane S blocks it.
- If the smoke's seed row differs from the proven seed score (l_spk 2.91-2.93, fc 800 LR2, delay
  ~0.54 ms on g28_5dd2b042), stop and compare the case bytes before any rerun. If the smoke aborts
  with `SpeakerUnhealthyError`, the pipeline is still broken: read `speaker_reason` and tell me.
