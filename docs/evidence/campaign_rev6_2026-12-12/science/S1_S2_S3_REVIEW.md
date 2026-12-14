# B3 review - S1, S2 and S3 against plan §3

> **PARTLY SUPERSEDED 2026-12-11 20:20 ET.** The owner's in-phase delay amendment replaces the S2
> delay definition (`speaker_l_spk_v2_inphase`) and unfreezes kappa. The S1 verdicts stand; the S2
> score-math audit stands except for the delay section, which is now the owner's rule; the S3 kappa
> verdict is superseded by the re-freeze. See `science/STATUS_B.md` for the live gate and
> `science/DELAY_RULE_CHECK.md` for the independent reference.

Lane B review, 2026-12-11/12. Evidence owned by this lane:
`tools/analysis/rev6_speaker_review.py`, `science/S2_REVIEW.md`, `science/s2_review.json`.
Commands run are CPU-only with the standard thread caps; no GPU solve was started by this review.

Reviewed files: `hornlab_search/system/speaker_solve.py`, `hornlab_search/system/speaker_score.py`,
`hornlab_search/search/speaker_fitness.py`, the `speaker_v1` branch in `search/evaluate.py`,
`tests/test_rev6_speaker_{solve,score,fitness}.py`, and S's evidence in `speaker/`
(`S1_HALF_MODEL_CPU.md`, `S2_readout.md`, `delay_sweep_section.md`).

## Verdicts (plan §6.S acceptance; owner-set status in `STATUS_B.md`)

| Work order | Verdict | Basis |
|---|---|---|
| S1 fast installed half model | **PASS v2** | v2 parity sample-to-sample at the 51 stored frequencies; FAV-001 0.010/0.019/0.160, LEAD-500 0.009/0.013/0.170; re-derived by Lane B |
| S2 speaker score | **PASS v2** | `S2_REVIEW.md`; grid `g28_5dd2b042`, kappa 0.4993395 / `2fbd08b5547c2a89` |
| S3 in-loop `speaker_v1` | **PASS v5** | smoke v1c: 15 solved rows, kill/resume snapshot proof, accounting fixed; cross-run replay NOT TESTED (GpuBusy, needs 2 min on a free GPU) |

**Sign-off: S1 = PASS, S2 = PASS, S3 = PASS.** Queue 2 is unblocked; the only S3 item left is the
cross-run cache replay (2 minutes on an idle GPU), which is a cost proof, not a correctness gate.
S2 may rank stored cases now, with the SYS-18 warning and without promoting on `L_spk` alone.

Owner decisions of 2026-12-12 that supersede parts of this review:

- **Delay.** The wider-delay recommendation below is **withdrawn**. S is locking the delay to
  on-axis phase alignment at `fc`. The truncation measurement stays as the evidence that motivated
  the change; the fix is phase alignment, not a wider grid.
- **F as a speaker prior.** The "F does not predict" conclusion is **withdrawn**. It was n = 6,
  one horn counted twice, on provisional pre-re-score `L_spk`. It will be repeated after the
  re-score. Nothing in this review should be quoted as "F fails to predict speakers".

## S1 - what I re-ran and what it proves

```
$ .venv\Scripts\python.exe docs/evidence/.../speaker/s1_cpu_audit.py
FAV-001__12in  full rebuild sha=cd0c0867...4abce stored_sha=cd0c0867...4abce MATCH=True
LEAD-500__12in full rebuild sha=2eb5f2e6...423b8 stored_sha=2eb5f2e6...423b8 MATCH=True
half: 16214 -> 8245 nodes (1.967x), 15770 -> 8017 (1.967x); quadrants=14 symmetry=yz
cabinet half: 4709/9223 and 4733/9268 nodes/tris, min_quality 0.442735,
  area_error 0.000381% / 0.000297%, every free edge |x|=0, non-manifold=0
horn half: free edges |x|=0, non-manifold=0; min triangle quality 0.132/0.158
```

- One case per mesh policy (EPW 6 FAV-001, EPW 8 LEAD-500) rebuilds to the stored full `mesh.msh`
  byte-for-byte. This is the "same mesh hash" acceptance item: **PASS**.
- The half surface is a clean cut: all free edges lie on the symmetry plane, no non-manifold edge,
  area error < 4e-4 %, cabinet min quality 0.44. The horn's lower min quality (0.13/0.16) is
  inherited from the stored horn mesh, not introduced by the y-mirror - checked in S's audit and
  consistent with the stored mesh.
- 28 installed frequencies, 300-4000 Hz with 1/12-octave 600-1600 Hz: **PASS** (exact list in
  `speaker/S1_HALF_MODEL_CPU.md`).
- **Parity solves landed (A, 2026-12-12 01:21-01:27 UTC): the §6.S acoustic acceptance does not
  pass as measured.** `speaker/parity/{FAV-001__12in,LEAD-500__12in}.json` both report
  `all_pass: false` at the pinned thresholds (on-axis 0.3 dB, RMS60 0.5 dB, beamwidth 1.5 deg).
  Worst values, FAV-001 / LEAD-500: horn on-axis 2.55 / 2.52 dB at 2000 Hz; woofer on-axis 2.36 /
  2.39 dB at 4000 Hz; port on-axis 2.23 / 2.31 dB at 4000 Hz; woofer V beamwidth 15.8 / 13.1 deg;
  port V beamwidth 26.1 / 16.1 deg. The full-model rebuild sha still matches both cases
  (`full_sha_match: true`), so the comparison inputs are identical.
  Two facts shape the reading: (a) only **2 of 28** half-grid points are exact stored-grid hits, so
  the full reference is interpolated at almost every frequency, and the failures sit at 2000 Hz
  (horn) and 4000 Hz (woofer/port) where interpolation error is largest; (b) a ~2.3 dB common
  deviation across three independent channels at the same frequencies is more consistent with a
  reference/comparison artefact than with three simultaneous physics errors, but that is a
  hypothesis, not a diagnosis.
  **Verdict: S1 PASS v2.** The v2 tool (`speaker_solve_parity.py`, schema v2) solved the half
  model at the **51 stored full-solve frequencies** and refused any grid mismatch
  (`_require_same_grid`); both cases report `all_pass: true`, `sample_to_sample: true`:

  | case | on-axis max | RMS60 max | beamwidth max | dL_spk | fc/slope vs full |
  |---|---:|---:|---:|---:|---|
  | FAV-001__12in (EPW6) | 0.010 dB | 0.019 dB | 0.160 deg | 0.0000 | same |
  | LEAD-500__12in (EPW8) | 0.009 dB | 0.013 dB | 0.170 deg | -0.0001 | same |

  Lane B re-derived FAV-001 independently from the stored full and half fields: on-axis 0.009519 dB
  (tag 4), RMS60 0.019466 dB, beamwidth 0.1604 deg - the JSON's values, far inside the pinned
  0.3 / 0.5 / 1.5 limits. The full-model rebuild sha matches both cases (`full_sha_match: true`).
  Speed: 214.8 / 189.9 s half solve at 51 frequencies (215/190 wall); the search model remains the
  28-frequency half at 116-129 s/candidate measured in v1, so the "up to 3 min" tier stands.
- **Lane B re-ran the CPU audit 2026-12-12** (same command, same checkout): FAV-001 and LEAD-500
  full rebuild shas still MATCH the stored meshes byte-for-byte, half ratio 1.967x each, half free
  edges all on x=0, non-manifold 0.
- **Measured speed (same JSON):** 129.2 s/candidate (FAV-001, EPW6) and 115.9 s/candidate
  (LEAD-500, EPW8), process wall 174.0 / 121.2 s. That is the plan's "up to 3 min" tier, not a
  seconds-per-candidate engine. The half model is ~1.97x fewer unknowns; the wall-time gain over
  the 391-435 s full solves is ~3x, consistent with fewer frequencies as well.

## S2 - formula audit against §3.2

All items are implemented as written in `speaker_score.py` (line refs are to that file):

1. Driver sum: `P = LP*g_L*P_L + HP*g_H*P_H` with `g = 1/|P(fc)|` per driver (line 865-870,
   886-887). Port (tag 4) excluded. LR2 polarity -1, LR4/LR8 +1 (constants + `test_lr2_pinned_sign`).
   **Deviation to record:** the normaliser is a real magnitude, not a complex `P(0)`; the plan's
   formula does not settle this. It preserves the raw inter-driver phase for the delay search.
2. Curves: LW H ±10/20/30 + V -10/0/+10 (line 436), floor V -20/-30/-40, ceiling +40/+50/+60,
   front H 0..±30, side H ±40..±80, rear ±90..180 from the balloon with angle interpolation
   (line 441-451); SP is sin(theta)-weighted from the non-equal-area balloon (line 454-458);
   PIR 0.12/0.44/0.44 (line 460, constants). **PASS.**
3. EQ: one common gain from the 1/2-octave power-smoothed LW, mean over 300-8000, clipped ±6 dB,
   added to all five curves (line 469-491). **PASS.**
4. Loss: 2.49*NBD_ON + 2.99*NBD_PIR + 2.32*R_PIR, 1/2-octave bands, 10 log-spaced points per band,
   R_PIR = RMS residual from the log-frequency best-fit line; `sm_r2_olive` reported beside it
   (line 494-582). **PASS.**
5. Crossover grid: fc {800,900,1000,1100,1200} × LR2/LR4/LR8 × delays {-0.25,0,+0.25} ms, best
   selected, runner-up reported, 700 Hz report-only (lines 126-130, 946-1007). Every stored case
   has a strictly positive runner-up delta (min 0.0074): the selection really is the grid minimum.
   **PASS as coded; the grid itself is the gap below.**
6. >4 kHz: standalone horn curves spliced at the installed top with one constant level offset;
   `L_spk_installed_only` reported. Documented limitation, not a silent merge.

Independent replay (`S2_REVIEW.md`, 43 cases live, 38 frozen + 5 post-freeze): the numbers agree
with S's `S2_readout.md` to the printed precision (e.g. 7b8c__12in 2.621, FAV-009__10in 1.874,
runner-up deltas identical). Reproduced reads:

- **800 vs 900 Hz** (each fc alone, same slopes/delays): 800 lower in 38/42 cases; median
  L_spk(800)-L_spk(900) = -0.30 dB. S's readout: EPW8 15/15, EPW6 18/22 at 800. **Agrees.**
- **10 vs 12 in** (same horn): 10 in better in 15/16 pairs, mean -0.17 dB. **Agrees** with S
  (EPW6 1/11 and EPW8 0/4 favouring 12 in).
- **Height vs L_spk** (12 in, Home brief): Spearman -0.49 on 11 cases - no usable height trend in
  the stored speaker library. This contradicts the earlier idealised "height trade" only in the
  sense that it is not visible after the full installed sum; it does not disprove it.
- **F vs the speaker score - provisional, not a conclusion.** On the 6 verify-tier Home-brief
  horn/box pairs, Spearman(F, L_spk) = -0.771 and Spearman(J, L_spk) = -0.600. That is n = 6 with
  one horn counted twice and pre-re-score `L_spk` (the delay branch is being replaced), so **no
  conclusion is drawn**. The check will be repeated after the re-score; this line must not be
  quoted as "F fails to predict speakers".
- **Top-5 stability**: dropping R_PIR and +50 % on one weight each (crossover re-chosen under
  each weighting) keeps 4/5 or 5/5 of the top five; Spearman 0.96-1.00. The ranking is stable to
  the declared weight changes. **PASS.**

### Delay: finding retained, recommendation withdrawn

S's own `delay_sweep_section.md` (independently visible in my table as 41/43 chosen delays on the
±0.25 ms edge) measures the optimum with a 0.05 ms sweep:

- interior minima at +0.15, +0.25, +0.85, +0.90, +0.90, +1.35 ms; **4/6 outside the pinned
  ±0.25 ms window**, 5/6 not on the three pinned samples;
- truncation penalty +0.000..+0.504 L_spk, **larger than the runner-up delta in 4/6 cases**, so
  the chosen fc/slope can change, not only the delay.

**Owner decision 2026-12-12: S is locking the delay to on-axis phase alignment at `fc`.** The
wider-grid recommendation is withdrawn. Consequence unchanged: every `L_spk` in the current readout
and the old κ record is valid only for nominal 0 / 0.25 ms and must be re-scored before κ or
Queue 2.

## S3 - dispatch, gate and cache (review of the 2026-12-11 build; status PASS v5)

**2026-12-13: S3 PASS v5.** The third smoke (`runs/smoke_speaker_v1c/20261212T161357Z-screen-a5a42b`,
15:13Z, from the main checkout with S's fixes landed) is the first one that works:

- 16 rows: **15 `speaker_status: solved`** with real `l_spk` 2.826-2.931, a real
  `speaker/<hash>/{case.json,score.json,fields.npz}` each, and `speaker_cache: solved`; one
  `angle_gate_failed` (a CMA candidate whose horn missed the gate - the gate doing its job).
- Budget accounting is now honest: `attempts 4, valid 3, speaker_invalid 1, refused_free 0` on the
  resumed invocation (the other 11 rows were re-evaluations of cached designs).
- **Kill/resume proof PASSES** with the v4 checker: the snapshot taken before the kill
  (`speaker/pre_kill.json`, 2 rows, 2 solved case dirs) is byte-identical afterwards - both cases
  `untouched` with their original `case.json` mtime and the same `seconds` - and the resumed rows are
  n 2..15 with no candidate re-emitted. That is the protocol's S.3 item.
- **Cross-run cache replay NOT TESTED**: the fresh-dir replay
  (`runs/smoke_speaker_v1c_replay/20261212T171750Z-screen-b62d67`) was launched at 12:17 ET while the
  queue's own G4 job held the GPU, and its seed row is
  `installed_solve_failed` with `GpuBusyError('GPU busy: hunte running "hornlab-search search
  --config .../g4/g4_v2p_wall_seed.yaml" (pid 29604) since 2026-12-12T12:02:10')`. The lock refused
  correctly; the replay wrote one row and stopped (`SpeakerUnhealthyError` behaviour working). This
  is an environment refusal, not a code defect, and it is the only unproven claim: a 2-minute replay
  on a free GPU should show every design back as `speaker_cache: hit` with the same solve seconds.
- Minor accounting nit (S): `angle_gate_failed` is counted in `speaker_invalid` (budget line above).
  An angle refusal is a design refusal, not a pipeline failure; it should have its own counter so a
  run with many gated candidates is not reported as unhealthy. The checker also scores that row FAIL;
  for smoke acceptance an angle refusal is an accepted outcome (the gate is not the pipeline).

**Verdict: S3 = PASS** for the protocol's S.3 items (smoke, kill/resume, accounting). Queue 2 is not
gated by S3. The replay gap is bounded and named; it costs one 2-minute run on an idle GPU and does
not change any score or threshold.

Verified by reading the code and running `tests/test_rev6_speaker_fitness.py` (16 passed) at
2026-12-11 ~19:50. **Update 2026-12-12 00:2x:** S has since implemented three of the items below -
unmeasured-mean refusal before the solve, the installed `mesh.msh` sha256 in the cache identity
(`…-v2`), and a score-id guard (`SCORE_ID = speaker_l_spk_v2`, κ marked unfrozen). Those are
recorded in `speaker/STATUS_S.md`; the FAIL in `STATUS_B.md` therefore rests on the remaining
items, not on the two fixed ones.

- **Opt-in and identity (PASS at unit level).** The branch is inside `fitness_key == "speaker_v1"`
  and `not kind`; a test asserts the absent key never enters the block and `home_w1_v1` never calls
  the speaker module. `J_v11` keeps the scored v11 J, `F` is reported beside it, κ and its sha are
  in the terms. This matches §3.3 and OD-8.
- **Angle gate (PASS at the original review; now stricter).** Fails when |mean - coverage| > 5° on
  either plane, returns `UNSOLVED_VALUE = 1000` with typed terms and does not solve. The original
  caveat (an unmeasured plane mean was scored) is fixed in the current build: an unmeasured mean is
  refused before the solve.
- **Cache and re-score (PASS at unit level; cache identity now fixed).** A cache hit re-scores from
  `fields.npz` and never resolves or solves; a stale record is not reused. The original FAIL -
  cache identity omitted the installed mesh sha256 - is fixed in the current build (`mesh_sha256`
  compared, schema `…-v2`, byte-change test).
- **FAIL v4 - smoke v1b ran and failed for a second, independent reason; the runner also calls it
  success.** `runs/smoke_speaker_v1b/20261212T123200Z-screen-a734ae` (07:32 ET, fresh dir, S's
  exact command, box `12in`; 19 rows = 9 cross-run horn-cache hits + 10 new solves, 273.5 s GPU).
  Row n=0 (seed `7b8c0a55d1f3`) is `solved` with `l_spk` 2.9141. Rows 1-14 and 16-18 are
  `score_failed "no standalone horn response (response.npz + metrics.json) for design <hash>"`;
  row 15 is `angle_gate_failed`. The in-loop path wrote the design's `response.npz` only after the
  speaker score ran, so a brand-new candidate could never satisfy it; the seed passed only because
  its design dir already held a stored library response. S's v7 fix (write
  `solve_cache.save_response(design_dir/response.npz, st["resp"])` before `speaker_terms_for`) is
  in its tree and needs A's second land, then a FRESH `runs/smoke_speaker_v1c`.
- **NEW FAIL - the runner counts 1000.0 penalties as valid budget and prints `search OK`.**
  Verified from the same run's rows: 19 rows, of which 9 re-used the cross-run horn cache and 10 were
  new solves (`last_invocation`: evaluations 19, non_cached 10, cache_hits 9). 18 of the 19 rows have
  `ok: true` with `objective: 1000.0`, and `budget_counts` reports "valid, 10 valid of 10 budget"
  while the CLI prints `search OK` and the stop reason is `budget`. In code, `cma.budget_count` increments `n_valid` whenever `ev.error` is
  empty, and `speaker_fitness` returns `UNSOLVED_VALUE` as a *value*, not an error, so a
  `speaker_v1` search can spend its whole 60-candidate budget on penalties and report a clean
  finish. This is not the response.npz bug: the same shape would appear for any systematic speaker
  failure (missing cabinet, wrong box, gate mismatch). Required before Queue 2: a distinct
  failure signal that the budget counter and the summary both see (for example an error kind such as
  `speaker_refused`, or counting `speaker_value >= UNSOLVED_VALUE` rows as `speaker_invalid` in
  `budget_counts`), and a summary line that prints `speaker_failed: N of M`. No threshold changes:
  the fitness is still 1000 for a failed speaker; only its accounting and reporting are wrong.
- **FAIL - kappa is not frozen.** The current build keeps `KAPPA = 0.750561...` but marks it
  unfrozen. It was computed on 15 "EPW 8" cases of which **6 are pose variants of the same horn/box**
  (LEAD-500__12in plus five `pose_*` solves), so 40 % of the sample is one speaker repeated, and it
  was calibrated on v1 scores whose delay search the owner replaced. The value moves with the
  cohort:

  | calibration set | n | IQR(L_spk) | IQR(F) | kappa |
  |---|---|---:|---:|---:|---:|
  | frozen record (EPW8 dir, pose duplicates) | 15 | 0.1861 | 0.1240 | 0.7506 |
  | one per horn+box, EPW8 dir cohort | 14 | 0.1968 | 0.1465 | 0.6715 |
  | verify-tier Home-brief pairs only | 6 | 0.0985 | 0.1872 | 0.2630 |

  The re-freeze plan in `STATUS_S.md` (Home brief, 12-inch, EPW 8, centred pose, W1 inside the
  angle gate, one row per horn, leave-one-out range, recorded list hash) is the right one; it waits
  on S2 v2 and A's 12-inch solves. Until it lands, `speaker_v1` must not steer a lineage.

## S3 first smoke (2026-12-12) - INVALID, rerun required

The first real 10-candidate smoke (`runs/smoke_speaker_v1/20261212T054310Z-screen-75010c`) scored
every candidate `score_failed` with `"solver_meta.angle_convention does not declare the H/V
planes"`: the in-loop installed case record omitted `solver_meta`. S fixed the record after the run
and re-tested; the half-model fields are unaffected, but the two cached cases lack the meta and will
re-solve. **Do not read that run as S3 evidence.** The kill/resume mechanics in the same pause ran
(kill at rows=2, `gpu-clean` clean, zero partial field files, resume started), but on an invalid
score they prove nothing about the cache-hit/no-resolve rule.

S3 PASS requires, on the fixed build: a fresh 10-candidate smoke finishing with 10 `ok` rows and
real `speaker/<hash>/fields.npz` caches, then one kill/resume that re-scores the finished rows from
cache (`speaker_cache: "hit"`, no new solve) and never treats a partial as solved.

## What Lane A can use now, and what it must not

- **Can:** use S2 `L_spk` (S2 PASS v2, grid `g28_5dd2b042`, kappa 0.4993395) for the day-0 loop,
  with the SYS-18 warning printed (42 FAIL / 7 SCREEN_ONLY of 49) and without promoting on `L_spk`
  alone; land the BO adapter (B PASS) and run its 3-solve smoke.
- **Must not:** launch Queue 2 until a valid S3 smoke/kill-resume passes; rank across v1/v2 scores,
  grids or kappa values; pool `biradial_fit` (EPW 6) with the EPW 8 lineages.
- **State:** S1 PASS v2 (parity sample-to-sample), S2 PASS v2, S3 PASS v5 (smoke v1c, kill/resume
  proof; replay gap named),
  rerun pending).

## Negative results, stated plainly

1. The half model's accuracy and speed are unmeasured; its 1.97x unknown reduction is geometry.
2. The delay grid truncates the optimum in most measured cases and can flip the fc/slope choice;
   S is replacing it with on-axis phase alignment at fc, so this is the reason for the change.
3. F vs speaker score is **provisional and not concluded**: n = 6, one horn counted twice,
   pre-re-score `L_spk`; repeat after the re-score.
4. Ten of 37 scored cases carry a vertical/oblique crossover null > 6 dB at the selected point and
   no case passes the crossover-null check; `L_spk` alone must not promote a speaker.
5. κ ranges 0.26-0.75 with the cohort; a single frozen value is not yet justified.
