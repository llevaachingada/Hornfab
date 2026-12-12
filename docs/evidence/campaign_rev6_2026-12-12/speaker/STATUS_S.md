# STATUS_S - Lane S (whole-speaker engine)

Protocol 2026-12-11 (lanes/PROTOCOL.md) governs. ASCII only.

## SIGNALS

PARITY_TOOL: READY v3 - v2 parity PASS on both mesh policies (on-axis 0.010/0.009 dB, RMS60 0.019/0.013 dB, beamwidth 0.160/0.170 deg, dL_spk 0.0000/-0.0001, same fc+slope); S1 numbers below; B to review
GRID: READY v1 - keep 28 (g28_5dd2b042); evidence speaker/grid_choice.json + grid_cause.json; see GRID below
KAPPA: READY v3 - 0.49933954412631865 fitted on the SEARCH grid (digest 2fbd08b5547c2a89; LOO 0.3827-0.6661); B's one-line blocker fixed (kappa_status derives the grid id and the LOO from the record), digest unchanged
SMOKE: BLOCKED v3 - the first smoke run (runs/smoke_speaker_v1/20261212T054310Z-screen-75010c) is INVALID: every candidate returned score_failed "solver_meta.angle_convention does not declare the H/V planes" because the in-loop case record omitted solver_meta. FIXED and tested here; the half-model fields are unaffected but the two cached cases lack the meta and will re-solve. RESTART the smoke after this landing as a FRESH run directory (do NOT --resume the invalid run: its cached rows are 1000-point penalties); do not read that run. Commands below are unchanged except --runs-dir runs\smoke_speaker_v1b.
LAND: READY v2 - A's bfafb536 landed speaker_fitness.py BEFORE the grid/kappa/model edits, so a second land is needed; exact files below
BO_TOOL: READY v1 - tools/analysis/rev6_bo_follow.py + tests/test_rev6_bo_follow.py (12 passed in 17.7 s); round-trip 0.000e+00 for fav008_roll_v2, osse_rollback, biradial, v2p, native v2 OSSE; dry runs on two real runs; B to review before A lands
S4: READY v1 - SPK-12H/12L configs validated (speaker_v1, budget 60, height 250-340, Home brief): examples/typologies/campaign_rev6_2026-12-12/spk12{h_7b8c,l_0523}.yaml
GPU_REQUEST: READY v2 - two parity runs, one fresh process each, ~12 min total (see below)

## RESUME

Next step if this chat is lost:
1. read this file and `lanes/PROTOCOL.md`;
2. `grid_experiment.py` output is `speaker/grid_experiment.json` - finish the greedy, write the grid id;
3. then re-freeze kappa on the new grid if it changed, update `speaker_fitness.py` + its pinned digest test;
4. then update SMOKE and LAND signals and wait with `wait_lanes.py --lane S`.

## DECISIONS

2026-12-11, parity comparison: sample-to-sample at the stored frequencies, no complex interpolation (protocol §3 S.1; the old tool interpolated across ~180 deg phase steps and produced a false 2.2-2.5 dB error). The comparison now REFUSES differing grids (`_require_same_grid`, tested).
2026-12-11, parity output: the half solve also writes the balloon pressure and the tool scores BOTH fields with the current score, so the parity summary carries `dL_spk`, `d_fc`, `slope` (the measured half-model error). The tool calls `worker.shutdown()` in a finally block: one measurement, no Julia host left behind.
2026-12-12, in-loop model: `HORNLAB_SPEAKER_HALF=0|full` selects the full model (protocol §5 fallback); half is the default; the model is part of the cache identity and of every candidate's terms.
2026-12-12, any horn type: `tools/analysis/rev6_bo_follow.py`... (see below) and `speaker/any_horn_type_check.py` prove the installed engine builds `fav008_roll_v2` and `osse_rollback` designs, not only `sculpted_rosse_dir_v2p`.
2026-12-12, kappa freeze: 13 rows, Home brief + 12-inch + horn EPW 8 + centred + W1 measured and inside the gate, one row per horn; leave-one-out 0.271-0.453 (full-grid fit) then 0.383-0.666 after the search-grid fit.
2026-12-12, search grid: keep 28 samples (`g28_5dd2b042`). Measured: no addition set reaches every case within 0.05 of the common shift (28 -> 0.206 worst; +4 mids -> 0.134 with 9 cases over; +7 mids -> 0.127 with 3 over), because the shift is a roughness read (R_PIR) that densification moves rather than removes. The protocol's "solve time grows 30 % or less" branch therefore does not apply; the full-grid re-solve of each segment's top candidates before promotion (protocol §4) is the safeguard.
2026-12-12, kappa grid: kappa is fitted on the grid the optimiser optimises (28), not on full-grid L_spk. IQR(L_spk) over the 13 calibration rows is 0.0845 on 51 samples and 0.1501 on 28, so a full-grid kappa would leave F at 0.28 of L_spk's spread instead of 0.5. Same rows, same score id.
2026-12-12, shared helper: `lanes/wait_lanes.py` crashed on a non-ASCII character in another lane's status under the cp1252 console; stdout now reconfigures with `errors="replace"`. Behaviour and exit codes unchanged; it still writes only `lanes/.seen_<lane>.json`.

## GPU_REQUEST (for A)

One pause, at a job boundary, GPU lock free, `HORNLAB_GPU_LOCK=refuse`. Two runs, in this order,
each a FRESH process, each ~5-6 min (51 frequencies at ~8.0-8.2k dofs + CPU rebuild + score):

```powershell
cd C:\Users\hunte\Hrns\hornlab-search
$env:HORNLAB_GPU_LOCK="refuse"
.venv\Scripts\python.exe tools\system\speaker_solve_parity.py run --case FAV-001__12in
.venv\Scripts\python.exe tools\system\speaker_solve_parity.py run --case LEAD-500__12in
```

Results: `docs/evidence/campaign_rev6_2026-12-12/speaker/parity/{FAV-001__12in,LEAD-500__12in}.json`
plus the stdout lines (the tool prints every failing channel/plane). Do not run the smoke in the
same pause until I have read these: the smoke's grid identity depends on the GRID signal.

Note for A (no action needed unless the timing changes): the armed pause sits behind `cl1_ffef`,
which had 120 of 200 valid rows at 00:04 ET, ~1.9 rows/min, so ~43 min left and it should finish
inside the pause script's 01:18 deadline. I do not recommend interrupting it. If it does overrun the
deadline, stopping that search (A's own process, results kept) is cheaper than losing another hour:
the parity gates S1 and therefore Queue 2, while CL-1 is one compact lineage.

## Fallback armed (protocol §5, if parity fails at identical frequencies)

`HORNLAB_SPEAKER_HALF=0` switches the in-loop installed solve to the FULL model with no code change:
the same fitness, the same score, the same cache, with `model: "full"` in the cache identity and in
every candidate's terms. Cost per candidate rises from the half model's ~25 % of a stored full solve
to a full solve (~250-450 s at 12-22k unknowns over the 28-sample grid), so the smoke's budget 10
would take roughly an hour; protocol §5's "fewer candidates" is then `--budget 4`. The smoke command
with the fallback is the same with `$env:HORNLAB_SPEAKER_HALF="0"` added.


## SMOKE (for A) - commands (state is in SIGNALS: BLOCKED v3 until a fresh run)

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
  --runs-dir runs\smoke_speaker_v1 --budget 10
```

Kill (Ctrl-C in the console, or `Stop-Process -Id <pid>`; never `taskkill /IM julia.exe`), then
`hornlab-search gpu-clean` before the next measurement. Resume:

```powershell
$env:HORNLAB_GPU_LOCK="refuse"; $env:HORNLAB_SPEAKER_BOX="12in"
.venv\Scripts\python.exe -m hornlab_search.cli search --resume runs\smoke_speaker_v1\<run_dir>
```

Resume proof: each finished candidate has `runs\<run_dir>\speaker\<design_hash>\{mesh.msh,case.json,
fields.npz,score.json}`; a resume with an unchanged cache re-scores from `fields.npz` and does NOT
re-solve (`speaker_cache: "hit"`). A kill during a solve leaves `fields.partial.npz`, never treated
as solved (tested).

## LAND (LAND v2: what A may commit now)

A's `bfafb536` (LAND v1) committed `speaker_solve.py`, `speaker_score.py`, `speaker_fitness.py`,
`evaluate.py` and the `two_way_library.py` facade. Three files have changed since, and two test files
are new. Exact set for the second land:

- `hornlab_search/system/speaker_solve.py` (grid id helper; unchanged otherwise)
- `hornlab_search/system/speaker_score.py` (installed grid id in the diagnostics; EPW label fix)
- `hornlab_search/search/speaker_fitness.py` (kappa re-frozen on the search grid, grid id + model in
  the cache identity, full-model selector, unmeasured-angle refusal)
- `tools/system/speaker_solve_parity.py` (NEW: sample-to-sample comparison, balloon saved, host shutdown)
- `tests/test_rev6_speaker_solve.py`, `tests/test_rev6_speaker_score.py`,
  `tests/test_rev6_speaker_fitness.py`, `tests/test_rev6_speaker_parity_compare.py` (74 tests total)
- `docs/evidence/campaign_rev6_2026-12-12/speaker/**`
- `tools/analysis/rev6_bo_follow.py`, `tools/analysis/rev6_bo_follow_roundtrip.json`,
  `tests/test_rev6_bo_follow.py` (BO follow-up adapter, protocol §4b; **B reviews before A lands
  it**: `PYTHONPATH` must point at the checkout when running its tests, and it must import
  `hornlab_search` from the runtime copy when A runs it)
- `examples/typologies/campaign_rev6_2026-12-12/spk12h_7b8c.yaml` and `spk12l_0523.yaml` (S4
  speaker-lineage configs: `fitness: speaker_v1`, budget 60, `g_height_mm` 250-340, Home brief
  content sha16 f289e93c4d5e76ea; both validated by `campaign_size_policy`). They sit in Lane B's
  directory but are Lane S's S4 work order; B may comment, A may commit them for Queue 2.

Nothing else. `tools/analysis/rev6_bo_follow.py` is not in LAND yet; it will come as its own signal
after B reviews it.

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

## GRID (protocol §3 S.3) - keep 28 samples, `g28_5dd2b042`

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
candidates on the full grid before promotion (already required by protocol §4, "Confirm before
promoting"). Do not add frequencies for now.

**Emulation caveat.** The search-grid L_spk here is emulated by restricting the stored 51 samples;
a real 28-sample solve puts 300.0 Hz where the emulation uses the nearest stored sample (317.48),
plus one sample below 300 Hz so the score band is covered. That is a constant-ish edge
approximation and is why the common shift is quoted, not an absolute score.

## KAPPA (protocol §3 S.4) - frozen on the search grid

`kappa = 0.49933954412631865`, digest `2fbd08b5547c2a89`, `KAPPA_IS_FROZEN = true`.
Same 13 rows as before (Home brief, 12-inch, horn EPW 8, centred, W1 measured and inside the gate,
one row per horn). The grid did not change, but the earlier freeze used FULL-grid L_spk while the
fitness multiplies the SEARCH-grid L_spk; measured over the calibration rows IQR(L_spk) is 0.0845 on
51 samples and 0.1501 on 28, so the full-grid kappa would leave F at 0.28 of L_spk's spread instead of
the intended 0.5. Fitted where the optimiser optimises: `kappa * IQR(F) = 0.5 * IQR(L_spk) =
0.075074`. Leave-one-out 0.383-0.666 (span 0.28, 13 rows): do not quote kappa beyond that. Evidence
`kappa_calibration_search_grid.json`.



## BO_TOOL (protocol §4b) - READY v1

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
  runs the same TuRBO step `optimizer_benchmark.run_turbo` uses (the arm that produced §4b's 3/3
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
re-solved rather than scored into a penalty.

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


- GRID: greedy additions running on stored fields; will publish the grid id and the solve-time delta.
- KAPPA: re-freeze only if the grid changes the score.
- `config.py` `search.fitness` allowlist (`speaker_v1`) is A's one-line change; SMOKE stays blocked
  until it lands.
- BO follow-up adapter (`tools/analysis/rev6_bo_follow.py`, protocol §4b) is being written; it will
  appear here as a separate signal line when it is testable.
