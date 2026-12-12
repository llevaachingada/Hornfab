# STATUS_S - Lane S (whole-speaker engine)

Protocol 2026-12-11 (lanes/PROTOCOL.md) governs. ASCII only.

## SIGNALS

PARITY_TOOL: READY v2 - tools/system/speaker_solve_parity.py; see GPU_REQUEST below
GRID: READY v1 - keep 28 (g28_5dd2b042); evidence speaker/grid_choice.json + grid_cause.json; see GRID below
KAPPA: READY v3 - 0.49933954412631865 fitted on the SEARCH grid (digest 2fbd08b5547c2a89; LOO 0.3827-0.6661); B's one-line blocker fixed (kappa_status derives the grid id and the LOO from the record), digest unchanged
SMOKE: READY v2 - config.py acceptlist DONE (A, CONFIG_ALLOWLIST v1); smoke config validated by campaign_size_policy (0 failures after the allowlist); commands below
LAND: READY v2 - A's bfafb536 landed speaker_fitness.py BEFORE the grid/kappa/model edits, so a second land is needed; exact files below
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

## SMOKE (for A) - READY, unblocked (config.py allowlist landed)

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
