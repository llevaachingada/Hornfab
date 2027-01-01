# ISSUES

Problems and open questions, newest first. Owner decisions are collected in [ACTIVE_STATE](ACTIVE_STATE.md#waiting-for-the-owner), wanted work in the [backlog](NEXT_DEV_PRIORITIES.md). Open GitHub issues: none on 2026-12-24.

## 2027-01-01 16:35 UTC - Senior review catches & primary-datasheet resolutions

- RESOLVED (datasheets): `BMS 4552ND` (`Ø85×36 mm`, `76.2 mm` PCD — note `2×M5` in 2021 BMS catalog p. 53 vs `Two M6` in legacy sheet; `1000 Hz` rec. XO; `$f_s \approx 780\text{ Hz}$`) and `FaitalPRO HF1440` (`Ø124×75 mm`, `4×M6` on `102 mm` PCD, `700 Hz @ ≥12 dB/oct`, `0.55 dm³`, zero adaptation throat) updated in [`MECHANICAL_INPUTS.md`](research/compression_driver_measurements_2026-12-14/MECHANICAL_INPUTS.md). Internal acoustic path length is not printed on BMS/Faital external CAD drawings and requires impulse/phase measurement on hardware.
- CATCH (`LR2` excursion danger): `alignment_study.joint_map` currently pre-flattens `H_eq` without tracking sub-cutoff EQ boost and picks `LR2@680–810 Hz`, putting the `-6 dB` corner directly on `BMS 4550`'s `~650–680 Hz` primary mechanical resonance peak where horn loading collapses (`SSD 1800` $1/\omega^2$ excursion rise). Fix ready in [`09_SENIOR_REVIEW_GROUNDED_VERDICT_2027-01-01.md`](handoffs/shape_tuning_roadmap_2026-12-31/09_SENIOR_REVIEW_GROUNDED_VERDICT_2027-01-01.md): report `shortlist_driver_safe` (`LR4+`, `fh >= rated_xo`) separately from `shortlist_unconstrained`.
- CATCH (additional `20261*` globs & negative port neck): found 6 additional `.glob("20261*-screen-*")` lines in `cma_night.py:37,40`, `variants_night.py:26,29`, `wall_night.py:36,39` beyond the 7 `2026*` lines; also verified Config 6/7 placeholder `Ø60 mm` ports into `208.8 / 185.0 L` have negative physical neck length at 42 Hz (`Fb` collapses to ~29 Hz) and sized partitioned `70 L` (`12PR320`) / `35 L` (`10PR320`) `bass_reference` replacements.
- OPEN, owner (5 decisions in [`09` §7](handoffs/shape_tuning_roadmap_2026-12-31/09_SENIOR_REVIEW_GROUNDED_VERDICT_2027-01-01.md#7-explicit-owner-decisions-needed)): (1) approve binding diffs B1–B6, (2) confirm CPU fix scope (`joint_map.py` split, dual shortlists, 13 year-globs, `docs_health.py` CLI check, `tune_surface.py` `ahead=0.`), (3) keep `Ø25.4 mm` 1" throat (`BMS 4550`) or resize to `Ø35.8 mm` 1.4" (`HF1440`), (4) adopt `12PR320` `70 L` / `10PR320` `35 L` partitioned boxes, (5) authorize 4 kHz flush Config 6/7 BEM solves on PC.

## 2027-01-01 00:26 UTC - Two-way spacing/crossover/delay workflow

- RESOLVED (code + verification): `alignment_study.py` delay discrepancy (`0.246 ms` raw `phase_delay_tau` vs `0.510 ms` EQ'd vs `0.536 ms` geometry on Config 4). Difference is the raw minimum-phase tilt (`−0.260 ms` at 898 Hz; reconciled residual `0.004 ms`). Implemented in `reconcile_delay` ([evidence](evidence/two_way_workflow_2026-12-31/README.md)).
- NOTE (correction to `06_FIND_THE_WORKFLOW.md`): R1 (+80 mm forward) *was* solved on 15 Dec (`r1_decomposition.txt`); woofer field shifted `3.01 dB / 6.8°`, breaking the paper move at large overhang.
- OPEN, owner: review proposed edits to `AGENTS.md`, `hornlab-system-integration`, `docs/START_HERE.md`, and `docs/TOOLS.md` (left untouched until approved), and decide whether to solve Config 6 (`265` / `290 mm`) and Config 7 (`240` / `265 mm`) to replace RED screening estimates.
- OPEN (minor): `driver_note` in `alignment_study.joint_map` checks target `fc_hz` rather than horn HP corner `fh`; check `fh` manually for asymmetric `LR2/LR4` splits.
- OPEN (PC data): Dec 14 `crossover_map.py` inputs (`system_runs/`, `runs/analysis/senior_review_2026-12-14/full.csv`, standalone `response.npz` for `7432`, `X01`, `4f95`, `ddef`) remain PC-only.
- OPEN (env): `tests/test_family_map.py::test_every_registered_family_has_a_map_row` fails without `hornlab_mesher` in the cloud venv.

## 2026-12-31 18:20 ET - Waveshaper two-way

- OPEN: the whole assembly has never been solved. Beam, load and crossover of our own horn are unknown ([five tests to do first](handoffs/waveshaper_and_plates_2026-12-30/08_ASSUMPTIONS.md#test-these-five-first)).
- OPEN: two yardsticks disagree on the crossover of B1 over the 12-inch, 440 against 700 Hz ([table](handoffs/waveshaper_and_plates_2026-12-30/07_TWO_WAY.md#the-numbers-to-beat-horn-b1-over-the-12-inch)).
- OPEN: `place.py` of pull request 97 puts horns 30 to 105 mm ahead of the box, which the owner no longer wants for this speaker.
- BUG: `tools/bassbox.py --driver` can't find the 12-inch woofers, they live in `examples/systems/driver_ts`. Way round in the [tool table](handoffs/waveshaper_and_plates_2026-12-30/07_TWO_WAY.md#tools).
- NOTE: `phase_delay_tau` in `speaker_score.py` includes the quarter-turn of an ideal constant-acceleration source. Without making both ways flat first it gives 0.23 ms for B1 instead of 0.49.
- ASK THE OWNER: does "horn edge not ahead of the box" hold for other horns over a woofer too?

## 2026-12-31 17:45 ET - Waveshaper and plates, after the 2023 paper

- OPEN: without plates the slot seems to load the driver very little below 2 kHz (0.10 at 800 Hz, one rough run). Check it on the full assembly, not on bare walls.
- NOTE: the [library](handoffs/waveshaper_and_plates_2026-12-30/library/README.md) holds third-party files in a public repo, by the owner's decision. If a rights holder objects, they must be removed from the history too.
- OPEN: nobody has shown more than 12 to 13 kHz with this kind of device, our goal is 16 ([KH-067](knowledge/claims/KH-067_makers_own_limit_is_half_wave_in_channel.md)).
- OPEN: the repeat loop stalls on our shape after round 2. Averaging rule, shape family or ripple length ([table](handoffs/waveshaper_and_plates_2026-12-30/05_LOOP_PAPER_2023.md#the-loop)).
- OPEN: driver load without plates, not modelled yet. The 2023 paper shows it can be poor.
- OPEN: no independent check by a second agent yet. Everything runs through one code base ([where to attack](handoffs/waveshaper_and_plates_2026-12-30/06_VERIFY_AND_CONTINUE.md#where-i-would-attack-first)).

## 2026-12-30 21:45 ET - Waveshaper and plates, after the dissertation

- OPEN, owner: OK for the [plan](handoffs/waveshaper_and_plates_2026-12-30/04_PLAN.md), curved slot, "no plates" as a fair outcome, driver.
- OPEN: at the top and bottom seam the ripples push the two halves of the waveshaper into each other. MacDonald's model leaves this out too ([plan, holes](handoffs/waveshaper_and_plates_2026-12-30/04_PLAN.md#known-holes-and-risks)).
- OPEN: the nose from a 36 mm round exit to the ring. Not in the dissertation, first ring mode at 11.6 kHz.
- OPEN: evenly spaced ripples reflect like a grating, load 0.64 at 10 kHz with 5 ripples. Uneven spacing helps a little.
- OPEN: is the plate part needed from a slot of 15 mm or less? Flat model says no ([KH-066](knowledge/claims/KH-066_narrow_slot_needs_no_plates_for_80_degrees.md)), 3D test is plan step 6.

## 2026-12-31 01:50 UTC - Shape tuning study

- **OPEN, has a date: from 1 January 2027 UTC (31 December, 19:00 ET) seven scripts no longer find new solves.** They look for run folders that start with `2026`, and folder names carry the UTC date. A good solve then ends in "left no response". `tools/analysis/gp_calibration.py:78`, `docs/evidence/crowex_1in_loading_2026-12-14/scripts/archive_scan.py:10`, in `docs/evidence/reference_speaker_2026-12-14/scripts/` `wrap_speakers.py:32`, `speaker_loop.py:38`, `cma_night.py:61`, `wall_night.py:66`, and in pull request 97 `docs/handoffs/two_way_six_2026-12-29/scripts/two_way_set.py:92`. Fix: `20*` instead of `2026*`. Not changed here, this was a study.
- **OPEN, first job:** agents do not find the tools we have for spacing, crossover and delay. Closest: `crossover_map.py` of 14 December, which needs free corners and the whole beam map ([assignment](handoffs/shape_tuning_roadmap_2026-12-31/06_FIND_THE_WORKFLOW.md)).
- OPEN: `alignment_study.py` gives 0.25 ms woofer delay at 900 Hz where geometry and flattened phase give 0.51, same speaker. Reconcile.
- OPEN: `assembly-fit` and `alignment_refinement.py` refuse the stored two-way solves: installed case and horn-alone solve carry different design hashes.
- **OPEN:** the up-and-down beam map of horn plus woofer does not look good, and the owner doubts the centre-to-centre distance of configurations 6 and 7 (265 and 240 mm). [What is known, what to do](handoffs/shape_tuning_roadmap_2026-12-31/05_NEXT_AGENT.md#start-with-these-two-the-owner-is-not-satisfied-with-them).
- OPEN, owner: 6 and 7 are not solved. Needs a yes.
- OPEN, owner: the older one-surface PC run sheet uses tucked bodies in all five runs; only layout `A` in run 4 is open. Do not start it as written. [New run list](handoffs/shape_tuning_roadmap_2026-12-31/05_NEXT_AGENT.md#next-steps).
- OPEN: `tune_surface.py` lets the skin come 30 mm forward and tucks an open body by itself. Set `ahead=0`.
- CLOSED 2026-12-31: a horn that hangs in front of the woofer is out too (owner).
- OPEN: the one-surface lane starts from horn `3c0f5201c601` and crosses at 800 Hz, the two-way lane found B1 and 400 to 600 Hz best. Neither page names the other.
- OPEN: **the whole-speaker score with free DSP (`system_best.py`, pull request 97) prefers 400 to 600 Hz partly because of what it does not see.** Its beam term is the horn alone, up and down only from 2 kHz up, and it has no loading term (B1: 0.18 at 500 Hz, 0.32 at 755). Replayed, 800 to 900 Hz holds the vertical beam far better ([table](handoffs/shape_tuning_roadmap_2026-12-31/crossover_free.txt)). Add the angle of the sum from the crossover up, and loading.
- OPEN: side to side the bare woofer is wider than the horn. Estimate for the sum at the crossover: configuration 6 94 degrees, 7 99, the horn above it 80.
- OPEN: the status of multiple-entry work (paused 2026-11-12) is written only in an old backlog page, the card and pull request 96.

## 2026-12-30 18:55 ET - Waveshaper and plates

- MOVED UP: slot shape, driver, make or buy.
- OPEN: horn B1 at 12.7 kHz, 61 degrees in the CPU model against 70 in the GPU archive. Not cured by a finer throat. No ranking against B1 above 11 kHz until it is ([check](handoffs/waveshaper_and_plates_2026-12-30/01_WHAT_WAS_TRIED.md#trust-check-on-the-cpu-model)).
- OPEN: no mesh route yet for a curved start or for thin plates. The pinned mesher stops with prohibited facet pairs.

## 2026-12-30 18:38 ET - Merge to main

- 2026-12-31: pull requests 95 to 98 are combined in 99. CLOSED: the owner said yes to `main`.

- OPEN, owner: the old side branches `claude/hungry-sinoussi-4bc609`, `docs/readme-refresh`, `fix/targeted-bo-preflight-2026-11-30`, `research/hf-speed-2026-12-11`, `task/08-home-reseed-2026-12-08` hold commits that are not in `main`. Review or drop them.

## 2026-12-30 16:20 ET - Lensguide research

- CLOSED: throat insert. Ceiling test run on the CPU, then the owner chose the whole device ([handoff](handoffs/waveshaper_and_plates_2026-12-30/README.md)).
- OPEN, owner, not urgent: two papers could not be read by an agent (AES 21894, IOA 2024). The Salford dissertation and AES 22300 came from the owner and are read.
- OPEN, owner: the GP Acoustics patent is live in the US, UK, Japan and China, and Europe announced a grant on 2026-12-04. Ask a patent lawyer before an insert of this kind is shared or sold.
- DONE 2026-12-31: added to KH-053 that it holds for one open surface, not for thin channels ([KH-060](knowledge/claims/KH-060_two_wall_fields_give_1p_in_thin_channels.md)).
- CLOSED: was the R5 cap result a sign mistake? No ([KH-061](knowledge/claims/KH-061_convex_exit_front_narrows_in_slow_throat.md)).

## 2026-12-29 19:30 ET - One-surface speaker: tuned bodies, GPU runs next

- CLOSED: no builder could fold the front back under the horn's lip. `one_body.py` can now ([27 December entry](#2026-12-27-1405-et---one-surface-speaker-handed-over)).
- CLOSED in simulation: does the pocket behind the lip ring? No, the woofer stays within 2 dB of the open one from 200 to 1200 Hz.
- REPLACED 2026-12-31 by configurations 6 and 7, do not start: the [run sheet](handoffs/one_surface_gpu_2026-12-29/README.md) on the PC. 5 GPU hours and 60 solves, unused so far.
- OPEN: finer meshes, box air, port and real motors. The loop ran on a 20 mm mesh up to 3.2 kHz and 7 mm from 4 to 8 kHz.
- OPEN: at the crossover itself the vertical error stays at 1.4 to 1.6 dB. A lower crossover helps (700 Hz: 0.83 instead of 0.97). 700 Hz is the lowest the HF1440 allows.
- OPEN: the tuned horn's top octaves, 4.6 to 8 kHz: 82 ±2.2 by 56 ±1.3 degrees. Up and down that is one degree over the 45 to 55 window. With plain filters the whole speaker sits at 57 from the crossover to 4 kHz, two over; the 650 mm body at 51. Tuned without those frequencies it opened to 89. Run 3 of the run sheet has to bring it back, at about 0.1 dB at the crossover.
- OPEN: a narrow null 40 to 60 degrees below the axis near 800 Hz. It no longer has a lobe behind it.
- OPEN: on one surface the better sum comes with a worse match of horn and woofer one by one, so the match score of the two-way work would rank these bodies the other way round.
- NOTE: Meyer Sound's US8406445 (2013) covers a horn and woofer whose crossover controls the vertical beam. Check before selling anything like this.

## 2026-12-29 18:30 ET - Everything in the DSP free

- OPEN, owner: a 1.4-inch coaxial driver (rated from 300 Hz), or stay with the HF1440 and 700 Hz? It decides which horn wins ([page](evidence/free_dsp_2026-12-29/README.md)).
- OPEN: the long throat's lower lip is shaped for a 10-inch. B1's last octave is 70 degrees. Finer mesh of both not run.
- OPEN: the usual 28 frequencies have only four below 600 Hz. Solve with `place.py ...:full` when the crossover is below 700 Hz.
- NOTE: conclusions from today that assume 833 Hz are overtaken: ranking W2, W1, W3, the 185 mm horn, spacing first.

## 2026-12-29 17:00 ET - Null up and down at the crossover

- CLOSED 17:30 ET for the two-way work: `crossover40.py` looks out to 40 degrees and limits the axis too ([result](evidence/vertical_null_2026-12-29/README.md#checked-new-crossovers-and-two-solves)). OPEN: December's `final220` and `best220` still look at +-20 only, and `two_way_set.py` still uses them.
- CLOSED 17:30 ET: tuned W3 solved with the 12-inch at 220 mm and the 10-inch at 190 mm. The null moves to 50 to 60 degrees below the axis, it does not go away.
- SET ASIDE 18:30 ET: the [low, wide horn](handoffs/low_wide_horn_2026-12-29/README.md) at 185 mm. Not needed with a crossover near 450 Hz.
- OPEN: at 220 mm and closer the driver body needs a step in the cabinet top (15 to 20 mm for W3, about 50 mm for the low horn). The solves do not contain the driver body.
- OPEN: a mouth in front of the cone makes the woofer spread wider and costs 1 to 2 dB of match.
- NOTE: the 12-inch speakers of the two-way work kept 250 mm. The owner's spacing-first rule was not applied.

## 2026-12-29 12:55 ET - Throat length rule

- FIXED: the 0.6 degrees per mm rule for longer throats was too general ([ledger L40](evidence/field_first_2026-12-29/LEDGER.md)).
- OPEN: 15 mm more throat on the long-throat horn, then a wall refit. Only worth it after the target is settled (match with the woofer).

## 2026-12-29 12:15 ET - Scores and the woofer match

- CLOSED 14:24 ET: `tune12.py` aims at the woofer really used, H and V, with listening points to 60 degrees. Proven on W1: predicted 2.537, solved 2.540 ([ledger L41](evidence/field_first_2026-12-29/LEDGER.md)). A 3 mm step failed above 9 kHz.
- OPEN: `two_way_match_r1` weights (dB / 2, both planes equal) are choices, not validated. The speaker loss does not react to the match, so it cannot confirm them.
- CLOSED, owner, 2026-12-29: the nearly straight 20 mm throat of tuned W1 and W2 is accepted, the performance counts ([ledger L43](evidence/field_first_2026-12-29/LEDGER.md)). The old "no cylinder first" rule is replaced: allowed if a fine sweep shows the beam holds to the top of the band ([rule 7](knowledge/typologies/throat_constriction.md#rules-for-a-correct-build)). OPEN: tuned W2 has two soft folds in its lower half.
- OPEN: at a 980 Hz crossover the longer throats lose more than the short ones (3.2 and 3.6 against 2.5). Not looked into; 830 to 880 Hz is unchanged.
- OPEN: W1 and W2 are too wide up and down below 1 kHz, B1 and the wrapped horns too narrow. Outside sources disagree on the vertical: JBL goes wide with the woofer, Parham and Meyer Sound stay near 40 to 50 degrees because of the driver spacing. The owner's rule is followed: match the woofer.
- NOTE: runs still print `home_w1_12k7_v1`. Do not read it as a ranking for horns over a woofer.

## 2026-12-29 12:10 ET - Adjoint method in the knowledge base

- FIXED: three plans said adjoint gradients need changes inside the solver. Not for rigid walls (KH-052).
- FIXED: `SRC-CAD-2021103126` was listed as a geometry lead. It is an adjoint paper.
- OPEN, owner: build the wall map into the project as a module? Today it is scratch code. Job `map_pilot` of the [GPU batch](handoffs/gpu_runs_2026-12-29/README.md) passed, so it can now be decided.
- OPEN, small: Udawalpola and Berggren 2008, the closest older work on beam and loading together, is read as abstract only.

## 2026-12-29 09:54 ET - Six horns for a two-way

- CLOSED 13:00 ET: 11 speakers solved ([result](handoffs/two_way_six_2026-12-29/README.md)). `7e305d5ec4c2` (W3) opens up and loads well, but its beam closes from 80 to about 50 degrees above 8 kHz.
- IN PROGRESS, owner said go 13:52 ET: tune W1_12w first, then W2_12w and W3_12w. The woofer target has to be built into the tuning code first (12:15 entry).
- OPEN: both tuning routes aim at 80 degrees from 900 Hz and would close a horn that should open toward the woofer. The woofer target exists (`home_handoff_12k7_r3v50`) but is not wired to either.
- NOTE: the speaker loss does not see the beam narrowing to 58 degrees at 1.1 kHz in `wrap051`. Read the hand-over plot next to it.

## 2026-12-29 06:45 ET, updated 09:45 ET - Wrapped speaker horn, ready for the GPU

- CLOSED 12:28 ET: the [GPU batch of 23 jobs](handoffs/gpu_runs_2026-12-29/README.md) ran without a failure and confirms both wrapped horns ([ledger L39](evidence/field_first_2026-12-29/LEDGER.md)).
- CLOSED: `speaker.py` and `gpu_map.py` have now run through real GPU solves. `map_pilot` passed.
- FOUND, not changed: `wrap_speakers.py` looks for solved horns only in `runs/2026*`, so it fails from 1 January 2027. The batch uses its own lookup.
- OPEN, owner: which one leads, the short horn (1.80 by the December score, weak loading) or the long throat (resistance 0.39, December score 2.48)? Recommendation: the long throat.
- OPEN, small: free-wall steps add up to waves of 0.5 to 0.8 mm along the top and bottom line. Halving them is free, removing them is not ([ledger L36](evidence/field_first_2026-12-29/LEDGER.md)).

## 2026-12-29 05:45 ET - The complete-speaker score punishes throat loading

- OPEN, owner: `speaker_score` flattens the whole speaker with one shared EQ limited to +-6 dB and an ideal driver. A horn with three times the throat resistance is 5 to 7 dB louder from 850 Hz to 1.4 kHz at the same diaphragm motion, runs into that limit and loses 0.4 points. All 60 December speakers were ranked that way. Suggestion: report a second number with the horn channel flattened first ([ledger L33](evidence/field_first_2026-12-29/LEDGER.md)). Nothing changed. The long throat scores 2.46 one way and 1.97 the other, its parent 2.21 and 2.30 ([L35](evidence/field_first_2026-12-29/LEDGER.md)).

## 2026-12-29 05:10 ET - Wrapped speaker horn with the wall map

- OPEN: the exact shape of `wrap051` is only in `runs/wrap_speakers_2026-12-17/spec/wrap051.json` on the owner's PC. Work goes on with its rebuilt parent.
- OPEN: loading of the wrapped horn. A 1-inch exit in a 190 mm deep body cannot exceed about 0.17 at 826 Hz. A 40 mm longer throat gives 0.375 (CPU solve, [ledger L30](evidence/field_first_2026-12-29/LEDGER.md)). After two wall steps it keeps 0.38 with a steadier beam than the parent ([L34](evidence/field_first_2026-12-29/LEDGER.md)); GPU check still to come.

## 2026-12-29 03:00 ET - Corner handles WIP

- OPEN: finish or restart the `c21_fav13` search (config `configs/c21_fav13.yaml`, up to 60 solves) and record its result in [spline ledger L29](evidence/spline_handles_2026-12-26/LEDGER.md). The code and docs are committed as WIP; no GPU solve completed.
- NOTE: `PR_BODY.md` is an unrelated untracked leftover from `task/rev55-sci-2026-12-11`, not part of this lane.

## 2026-12-29 02:55 ET - Stage 0 GPU confirmation

- CLOSED: GPU confirmation of `ff_w29` on the owner's PC. 0.454 (28 points) and 0.463 (55 points) against 0.762 for the working horn L24; 45 degrees +-1.9, lowest Re z 0.56 ([ledger L28](evidence/field_first_2026-12-29/LEDGER.md)).
- OPEN, owner: stages 1 to 4 of [PLAN.md](evidence/field_first_2026-12-29/PLAN.md), and the look of the slices (see 02:05 entry).

## 2026-12-29 02:05 ET - Wave first, wall second: hand-over horn

- OPEN: GPU confirmation, now `configs/ff_w29.yaml` (replaces `ff_w26`). Passes dry run, size, shape and section checks ([plan, stage 0](evidence/field_first_2026-12-29/PLAN.md)).
- OPEN, owner: the look. The pinch near the driver is 3.0 mm deep instead of 6.3, but the slices from 80 to 150 mm have more, shallower dips ([picture](evidence/field_first_2026-12-29/figures/working_horn_sections.png)).
- OPEN, small: `tools/horn_sections.py` warns when a centre stands out. A pinch at the centre is allowed on purpose and only printed; a pinch beside the centre is not measured at all. A string stretched around the whole slice shows both in mm ([ledger L21](evidence/field_first_2026-12-29/LEDGER.md)).
- CLOSED in simulation: the working FAV-013 wobbles at the diagonal. Now +-1.9 at 45 and +-2.5 at 35 degrees; worst direction +-4.0 at 20.

## 2026-12-29 01:30 ET - Handle lines and the diagonal

- OPEN: `record_handles_v1` and `record_handles_lip_v1` keep their diagonal at 45 degrees, so it misses the corner whenever H and V differ. Moving the point is not enough, the blend must be stretched ([guide](knowledge/typologies/handle_lines_guide.md)).
- OPEN: `home_w1_12k7_v1` hears only H and V. The working FAV-013 wobbles +-5.1 deg at 40 degrees around the axis; the search guard listens at 45 and allows 5.

## 2026-12-29 01:25 ET - Wave first, wall second: results on the working horn

- CLOSED: a free wall beats the 15-handle FAV-013 on a real solve with the shape rules met, 0.755 -> 0.441 ([ledger L16](evidence/field_first_2026-12-29/LEDGER.md)). CPU check solver.
- CLOSED for this solver: "H at 12.7 kHz stays at 65-66 deg, needs the driver ring or exit size" (2026-12-27). 72 solved with the same driver ring.
- OPEN: GPU confirmation, `configs/ff_w26.yaml` is ready and passes the dry run (replaced by `ff_w29`, see above) ([plan, stage 0](evidence/field_first_2026-12-29/PLAN.md)).
- OPEN, owner: allow a listening-point source in the solver fork (plan, stage 1).
- NOTE for the one-surface speaker: its kickoff leaves gradients out as "a solver project". For rigid walls two wall pressures are enough.

## 2026-12-29 00:55 ET - Wave first, wall second, 3D

- CLOSED: the returned-wave wall map holds on FAV-013 (the first question below). [Ledger L11, L12](evidence/field_first_2026-12-29/LEDGER.md).
- NOTE for anyone who builds it: with 6 elements per wavelength the plain formula is 7 to 40 % off at 8 kHz. Use the sharper reading in `scripts/three_d/map3.py`.
- OPEN: does a free wall (50 or more handles) beat the 15-handle FAV-013 (0.762) on a real solve, with the shape rules met?
- OPEN: GPU confirmation. The owner's PC does not offer `Hrns` to cloud sessions, so it has to run there.

## 2026-12-29 00:30 ET - Handle limits and spacing

- OPEN, owner: all wall handles share one limit in mm although those near the driver act 2 to 4 times as strongly, and no handle covers the first 47 mm or the outer third of the wall. Proposal in [ledger L27](evidence/spline_handles_2026-12-26/LEDGER.md); it needs a new module.

## 2026-12-29 00:25 ET - Wave first, wall second

- OPEN: does the returned-wave wall map hold on a real 3D horn (FAV-013) with the check solver? [Ledger, next steps](evidence/field_first_2026-12-29/LEDGER.md). If yes, a handle search needs far fewer solves to learn its handles.
- OPEN, owner, only if the wave fit is wanted in the project itself: hard rule 2 (no own solver or Green's function) would need an amendment.
- NOTE: the HF18K plan put gradients off because they need solver derivatives. For rigid walls two surface pressures are enough (checked on round horns).

## 2026-12-27 19:55 ET - Small SAWMOD or multiple-entry horn

- OPEN, owner: which route, true small SAWMOD, two-way with ported 6.5s, or his module with 6.5s in the bays ([compare](handoffs/meh_method_2026-12-27/README.md#5-making-it-smaller-what-the-owner-asked-for)). MEH design work has been paused since 2026-11-12 and needs a go.
- OPEN: at 65 % the throat is 16.5 mm, too small for a dome or a 1-inch driver, and a 6.5-inch frame does not fit the scaled box. A new throat with ports about 35 mm away is unstudied.
- OPEN: slot-loaded bays on a wall are unsolved.

## 2026-12-27 14:05 ET - One-surface speaker: handed over

- ANSWERED: does the better woofer match give a better complete speaker? Side to side yes (wobble ±6.7 to ±4.0 degrees with a filter tuned for the beam). Up and down no ([report](handoffs/one_surface_speaker_2026-12-27/05_REPORT.md)).
- OPEN, owner: [six questions](handoffs/one_surface_speaker_2026-12-27/06_NEXT_SESSION.md#six-questions-for-you) before the next session: box width, horn size, woofer under the horn, filters, compression driver, PC or cloud.
- OPEN: no builder can fold the front back under the horn's lip. `one_body.py` cuts the lip instead, which costs about 0.5 dB up and down. Needed for layout B.
- OPEN: does the pocket behind the lip ring in layout B? Not solved, paper only.
- OPEN: box air, port and motors on `main` need an inside mesh for our skin, as a half model. Not built. The method is known: Boundary Lab's SAWMOD example solves here, and HornFab pull request 96 builds one in code.
- OPEN: the beam filters run the compression driver to about 570 Hz with a 2nd-order slope. Travel not checked, driver values guessed.
- OPEN: 57 mm deep, the woofer guide lets the woofer's beam jump from 78 to 114 degrees near 1.5 kHz.

## 2026-12-27 13:55 ET - SAWMOD Rev 1.03

- CLOSED: the SAWMOD horns used guessed mouth and knuckle sizes. Replaced by the author's values ([dossier](research/typologies/SAWMOD_REV103_2026-12-27.md)). November results on the old ones do not describe the real horn.
- OPEN, owner: run `tools\cad\sawmod.py all` on the PC and solve on the graphics card ([steps](handoffs/sawmod_2026-12-27/README.md)).
- OPEN, owner: the SAWMOD whitepaper PDF has been in this public repo since November. His page allows personal use and says nothing about republishing.
- OPEN: delays, levels and EQ for the Rev 1.03 box; the diyAudio thread could not be read by us.

## 2026-12-27 13:05 ET - One-surface speaker: score replay, other horns

- OPEN, owner later: with the shape rules on, no stored horn has both a steady beam and good loading. Best passing: 2.8 degrees with 1.4 dB lost, or 4.0 degrees with 0.8 dB lost and 390 mm high ([list](evidence/one_surface_2026-12-27/data/shape_rules_stored_horns.csv)).
- OPEN: the `L_spk` limit of 2.0 in the proposed score decides the winner. Set it on real one-surface speakers before any search.
- OPEN: `solve/beat.py` `release()` stops all solver hosts, also those of a parallel job. Fine for one job at a time (the GPU rule), a trap on a CPU machine with several.

## 2026-12-27 12:36 ET - One-surface speaker: first builds

- CLOSED: the five owner decisions (accepted), the shape check of `0523bad3409d` (failed, replaced by FAV-013 tuned), the "no tool for a woofer flare" note of 2026-12-12 (research builder exists).
- ANSWERED at 14:05: does the better woofer match give a better complete speaker? Side to side yes, up and down no.
- ANSWERED at 13:05: the host loses about 2 dB at the crossover. Four stored horns pass the shape rules and stay inside 1 dB, at about 4 degrees of wobble.
- CLOSED at 13:05: "the first 0.3 dB is nearly free" is not true for horns that pass the shape rules. Expect nearly 2 degrees per dB ([correction](handoffs/one_surface_speaker_2026-12-27/04_SCORING_REVIEW.md)).
- OPEN: skin thickness (8 mm) is assumed. The 12PR300 opening is now the maker's cutout, 283 mm.

## 2026-12-27 11:15 ET - One-surface speaker: plan and scoring review

- CLOSED at 12:36, accepted: [five decisions](handoffs/one_surface_speaker_2026-12-27/03_PLAN.md#your-decisions-with-my-pick): host horn, three AGENTS.md rules, GPU hours, the 1 dB loading limit, a driver measurement later.
- ANSWERED, as a proposal: the exchange rate asked for at 02:15. Stored horns show about 1 degree of wobble per dB at the edge, and the first 0.3 dB nearly free ([review](handoffs/one_surface_speaker_2026-12-27/04_SCORING_REVIEW.md)).
- OPEN: `0523bad3409d`, the proposed host, was never solved above 8 kHz or checked against the owner's shape rules. The HF1440's depth is not in our files, and only 117 mm is left behind that horn.
- OPEN: `L_spk` differs by about 0.08 between good speakers. The listening model behind it misses by 0.8. Do not rank good speakers by it.
- OPEN: at 300 mm spacing the 12PR300 frame reaches 11 mm under the horn's lip, at 250 mm about 61 mm. The woofer needs rear mounting.

## 2026-12-27 03:05 ET - FAV-013 handles, wider limits

- CLOSED: two handles at their search limits (L24). More room gave 0.76 -> 0.71 and no handle ends near a limit ([ledger L26](evidence/spline_handles_2026-12-26/LEDGER.md)).
- OPEN: H at 12.7 kHz stays at 65-66 deg. The driver ring, exit size and entry angle are fixed in this family and untested.

## 2026-12-27 02:15 ET - Loading score, one-surface speaker

- OPEN, owner: the horn score sees no loading on most horns, and the planned formula charges reactance and high resistance that drivers hardly notice ([evidence](handoffs/one_surface_speaker_2026-12-27/01_THROAT_LOADING.md)). Needs an exchange rate: degrees of wobble per dB of crossover output.
- OPEN: the complete-speaker score has no loading term. The horn behind `wrap051` has resistance .12 at 830 Hz.
- OPEN, owner: three AGENTS.md rules are written for a separate horn and a 10-inch woofer. A one-surface speaker may need an amendment ([list](handoffs/one_surface_speaker_2026-12-27/README.md#rules-this-may-bend-ask-the-owner-do-not-decide)).

## 2026-12-26 21:10 ET - Front-edge handles

- CLOSED: FAV-013 corners ahead of the top. Fixed by `record_handles_lip_v1` with a better score, 0.76 (ledger L24). `04d3561b8b20` still has them.
- OPEN: that horn's throat resistance is 0.43 at 841 Hz (FAV-013 0.69), and its throat is strongly waisted 37-65 mm from the driver.
- OPEN: not yet solved with a woofer, a cabinet or a real driver's wavefront.

## 2026-12-26 20:20 ET - Front-edge handles, interim

- OPEN: bringing the FAV-013 corners back costs 2.3 score before tuning (ledger L23). Whether the handles win it back is being solved.

## 2026-12-26 20:15 ET - Front-edge handles

- IN WORK: the 17:30 issue (a handle that moves the lip). Built and tested; the FAV-013 search is running ([ledger L22](evidence/spline_handles_2026-12-26/LEDGER.md)).
- Lane A 19:30 check-in: no new issue.

## 2026-12-26 17:30 ET - Spline handles: what they cannot reach

- OPEN, owner: a handle that moves the lip, to bring the corners back on FAV-013 (73 mm ahead of the top) and on `04d3561b8b20` (48 mm).
- The 45-degree target `--diag-max 5` answers the 16:45 guard issue for new handle searches.

## 2026-12-26 17:15 ET - Evolution front view

- CLOSED: the time-lapse front view collapsed to a capsule on a non-planar mouth rim (z-max slab). It now draws the silhouette over all depths and 14 inner-wall slices, with a colour ramp and legend.

## 2026-12-26 16:49 ET - Documentation cleanup

- CLOSED: superseded Boundary Lab and GUI refresh entries of 2026-12-24 to 12-26 are marked below.
- OPEN: 52 MB of November study files in `scratch/` are tracked although the folder is ignored. About 140 files point at them, so they stay. History, not instructions.
- OPEN, OWNER: about 70 old branches on GitHub. Two are fully in `main` (`task/rev55-sci-2026-12-11`, `claude/sweet-franklin-zp7v30`). The others hold older history and were not reviewed.
- OPEN: the new map entries for 65 modules and 113 tools are their own first sentence, nobody reviewed them. Replace one when you work on that file.
- OPEN, small: `docs/history/CONTINUITY_2026-10-23_2026-10-31.md` does not match its recorded checksum. Older than this cleanup, the file was not touched. All other archives match.
- OPEN: entries before 2026-12-16 were archived. What still looked open is under [Carried over](#carried-over-from-before-2026-12-16).

## 2026-12-26 16:45 ET - Handle search guard

- OPEN: `--diag` only stops the 45 degree direction from getting worse than the parent. A parent that is uneven there gets no push to improve (beak, [ledger L18](evidence/spline_handles_2026-12-26/LEDGER.md)). Needs an absolute target.

## 2026-12-26 16:20 ET - X08 loading

- OPEN, set aside by the owner: X08 throat resistance is 0.12 at 841 Hz and passes 0.5 only from about 1.5 kHz. Idea not built: a throat-length handle ([ledger L16](evidence/spline_handles_2026-12-26/LEDGER.md)).

## 2026-12-26 15:50 ET - Spline handles

- OPEN: `home_w1_12k7_v1` sees only the H and V cuts. An optimizer can worsen 45 degrees to win (ledger L13). Handle searches now carry a guard; other searches do not.
- OPEN: X08 loading (Re z about 0.1) is unchanged by wall handles. It needs throat length.
- OPEN, owner: put handles on the wrapped speaker horn `wrap051`? Needs a half-model version.

## 2026-12-26 14:30 ET - Spline handles

- CLOSED: the 36 mm exit is not the whole limit. Wall shape alone moved H at 10 / 12.7 kHz from 55 / 48 to 75 / 65 deg.
- OPEN: the new horn has not been checked against a real driver's wavefront; at 12.7 kHz that matters.
- OPEN: its corners are 48 mm ahead of the top and the centre bulges 30 %. Handles that also move the lip are not built.

## 2026-12-26 14:10 ET - Spline handles

- ANSWERED by the 14:30 entry: is the 36 mm exit the limit above 8 kHz?

## 2026-12-26 14:00 ET - Spline handles

- ANSWERED by the 14:30 entry: `04d3561b8b20` narrows to 48 deg H at 12.7 kHz. Its 36 mm exit may be the limit; the 50-solve handle test will show how much the wall can do. [Plan](evidence/spline_handles_2026-12-26/PLAN.md).

## 2026-12-26 12:05 ET - Closed: two Lane A notes outside `main`

- CLOSED: the check-ins `2afd5575` (local `main`) and `a36cb8ac` (merged branch) were never pushed. Both are in `main` now.

## 2026-12-26 02:25 ET - Boundary Lab: one slow speaker solve

- **Seen once, cause not proven:** in the long gate run a whole speaker took 315 s in a warm window while the owner was also using it. The next run took 80 s. Measured in E31.

## 2026-12-26 01:36 ET - Boundary Lab: what stays open after stages 3 to 5

- OPEN: December's crossover settings break December's own rules once the real woofer and box air are in. All need tuning again before a build. Report only, scoring is unchanged.
- OPEN: the damping in that comparison (loss factor 0.2) is assumed. A lined box has to be measured.
- LIMIT: whole speakers need about 7.8 of 8 GB on the graphics card. Other programs on the card have to be closed first.

## 2026-12-26 01:06 ET - Boundary Lab: one CUDA crash, and whole speakers nearly fill the card

- **Seen once, cause not proven:** Boundary Lab's engine stopped a whole-speaker solve with CUDA error 700 (illegal memory access) with 7.8 of 8 GB in use. The same solve passed the next time.
- **Limit:** `wrap058` as a whole speaker with box air doesn't fit in 8 GB, because its horn only draws at the finest mesh.

## 2026-12-25 11:14 ET - Boundary Lab local run, stage 4

- OPEN: a speaker score from Boundary Lab includes box air and the real woofer, HornFab's own doesn't. The two are shown side by side and never ranked.

## 2026-12-25 11:03 ET - Boundary Lab local run, horn types

- OPEN, small: `cone_plughorn_2sh`, `cone_plughorn_7sh` and `throat_adapter` can be loaded with their own goal but not with the 80 x 50, 8 kHz one. The panel says so.

## 2026-12-25 10:42 ET - Boundary Lab local run, stages 3 to 5 (WIP)

- DUPLICATE of the 01:36 entry: a whole speaker with box air needs about 7.8 of the 8 GB of graphics memory.
- OPEN: the box in Boundary Lab is bare inside. Their plugin has no lining, so its standing waves show at full strength.
- RESOLVED: horns judged to 12.7 kHz came back without a score, because Boundary Lab takes whole hertz only.

## 2026-12-25 10:29 ET - Boundary Lab local run, stage 2

- ANSWERED: may nights move to Boundary Lab's engine? Yes by measurement ([E27](evidence/boundary_lab_integration_2026-12-25/README.md)). OPEN, OWNER: whether to do it (WP6). It needs a contract amendment.
- OPEN: their engine still lacks a source louder in the middle and the close-surface correction. An adapter must refuse those by name.

## 2026-12-25 09:52 ET - Boundary Lab local run, stage 1

- RESOLVED: WP1's Windows gate and "not tested on Windows or a GPU" ([E26](evidence/boundary_lab_integration_2026-12-25/README.md)).
- OPEN, owner should know: both copies of Boundary Lab share one settings store. HornFab is now ticked and the solver is Nvidia CUDA in both.

## 2026-12-25 02:35 ET - Boundary Lab local run, found on the way

- RESOLVED: "start the local run". It is running; see the Progress table in [05](handoffs/boundary_lab_integration_2026-12-25/05_LOCAL_RUN.md).
- OPEN: horns whose run used a campaign-only score id (`home_nest_*`, `home_handoff_*`, set up by scripts, not by `config.py`) are refused by the link with a raw config message.
- OPEN: 13 types in `param-catalog.v1.json` have the placeholder description "Config present in examples/typologies/ but not listed in examples/catalog.yaml", which the panel shows as the horn's type.

## 2026-12-25 02:00 ET - Boundary Lab local run

- CLOSED 2026-12-26 (run finished, merged): start [the local run](handoffs/boundary_lab_integration_2026-12-25/05_LOCAL_RUN.md). It replaces "run WP1's gate" below, and starting it answers the GPU test decision. Not blocking: the message to
  JW Sound (before a search goes into the panel), GPL-3.0-or-later for the plugin (before it is shared), merging the pull request.
- OPEN: the link refuses horns solved with `source_motion: axial`, `source_profile_alpha` or `near_correction`. Boundary Lab has its own stiff-piston drive (`rigid_translation`), so the first could be added later.
- OPEN: both copies of Boundary Lab on one PC share one settings store, so a preference changed in one changes the other.

## 2026-12-25 01:32 ET - Boundary Lab link built: what is left

- CLOSED (E26): run WP1's gate on the Windows PC. [Steps](guides/BOUNDARY_LAB_LINK.md). Also open, not blocking: message to JW Sound (before WP2), one GPU test on the 4060,
  GPL-3.0-or-later for the plugin (before it is shared).
- ANSWERED: go-ahead for WP1. RESOLVED: one sphere rule (rebuilt on our points, E18) and the mesh hash check (same sha256, E18).
- OPEN: Boundary Lab only takes evenly spaced frequencies, and most campaign runs use extra ones. Their scores are labelled "not the same test"; a change
  is compared with the stored horn solved there. Worth asking upstream: let a plugin set the exact list.
- OPEN, upstream: a plugin's new mesh is checked against the project's old symmetry before the plugin's new one is applied. We go through Off (E22).
- OPEN: the pinned Boundary Lab 0.5.0 checkout can't be used with the link, and must not be updated (`bl_results.BL_SOURCE_PINS`). A newer copy goes next to it.
- OPEN: horns with several drivers or several meshes are refused by the link. `speaker_v1` runs get the horn's own score.
- OPEN, cosmetic: some slider names in `param-catalog.v1.json` read oddly out of context ("Half-angle in this config", "Termination enabled here").
- OPEN, older than this change: `test_gui_horn_page.py::test_a_horn_only_the_live_index_holds_can_be_prepared_and_a_pin_still_means_that_generation` can fail on a busy machine. The app's
  `explorer-warm` thread (`gui/server.py`) sets `_live_view` after the test did. Seen once, 4 clean repeats, not changed.

## 2026-12-25 00:10 ET - Boundary Lab link test findings

- CLOSED (built): go-ahead for WP1, the link. Also open, not blocking: message to JW Sound, one GPU test on the 4060, GPL for the thin plugin.
  [Packet](handoffs/boundary_lab_integration_2026-12-25/README.md). This replaces the five decisions below.
- OPEN: our 512-point sphere grid reads DI 0.04 to 0.11 dB high against 8,192 points on one horn at three frequencies. Boundary Lab's 413 points
  don't. The same horn scored 7.92 here and 7.81 from their solve. One shared sphere rule is needed before both share a ranking.
  [E14](evidence/boundary_lab_integration_2026-12-25/README.md). No scoring change made.
- OPEN: showing our browser app inside Boundary Lab's window crashed every time on Linux without a GPU, cause unknown (E17). The plan
  doesn't depend on it. One retry on Windows.
- OPEN: the rebuilt horn's mesh hash was not compared with the archived one in E14. Beams match to 0.0004 dB relative to on axis. In WP1's gate.
- OPEN: a Boundary Lab plugin that answers with a single mesh is refused once the project has a box. Answer with an assembly instead (E15).

## 2026-12-24 23:20 ET - Boundary Lab review findings

- SUPERSEDED by the entry above, OWNER: five decisions in the [packet](handoffs/boundary_lab_integration_2026-12-25/README.md): partner and no fork, message JW Sound, one GPU test on the 4060, freeze our
  engine fork if it passes, GPL for the thin connector. No work package starts before they are answered.
- OPEN: `ab-bl compare` warns about a "different mesh hash" when the quarter-symmetry project was solved (`hornlab_search/compare/cli.py:230`
  only knows the full mesh). False alarm, seen in [E2](evidence/boundary_lab_integration_2026-12-25/README.md).
- OPEN: `ab-bl compare` balloon row warns (2.03 dB, limit 2) because it fills in between two different sphere grids. At matching points the
  difference is 0.0034 dB. Ask Boundary Lab for our own points instead.
- OPEN: the whole-speaker project our bridge writes puts horn and woofer on one channel, so Boundary Lab refuses its impedance and max SPL plots.
- OPEN: our GUI and `blab server` both default to port 8765.
- OPEN: `SolveSpec.hash()` holds the backend name but not the engine version. Before any new engine is added, put the version in, or an engine
  upgrade will silently reuse old solves.
- OPEN, upstream question: `burton_miller_assembly = direct_system` made Boundary Lab's outside-only CPU solves 2.4 to 2.9 times faster with
  under 0.003 dB change. Their CPU default is the slower one on purpose, reason unknown. No effect on solves with box air.
- OPEN: `docs/plan/01_CONTRACTS.md` lists three backend names, the code has four (`beat_metal`).

## 2026-12-24 20:20 ET - Child processes that watch stdin on Windows

- CONFIRMED ON WINDOWS (2026-12-24 20:54 ET): the GUI seed-shape check hung on Windows (`gui/seed_check.py`, introduced by `313cbec7`); fixed in `878fb388` and verified on `main` - `tests/test_gui_seed_check_async.py` 5 passed, Typologies 62/62 rows known with no `seed_check` process left, GUI/Explorer suite 1264 passed. See CONTINUITY.
- OPEN (lead, not reproduced): `gui/field_worker.py` also waits in a read on stdin. It starts the read after its server is up, so start-up is
  unaffected, but a later first-time import inside a request could hang the same way. Check on Windows before changing it.
- OPEN: a solve without its own mesh on this computer cannot be placed by spacing; 12,514 of 61,551 solves in the published data carry no mesh record. The refusal now says so and offers the
  flush placement; reading the throat height without a mesh is not built.
- OPEN: New system and New combination cannot open a horn whose run sits inside another folder (3,562 of 73,878 in the published data). The
  picker says so; the exact-asset and installed-plan readers accept only top-level runs.
- OPEN, cosmetic: Explorer cards ask for a 3D shape even when none is stored, so the browser log shows 404s; the card says "no picture".
- CONFIRMED ON WINDOWS (2026-12-24 21:10 ET): the speaker pages of 2026-12-24 20:35 to 21:00 ET (horn picker, Quick two-way,
  Systems) run on Windows (`d4cb14db` merged to `main`); GUI/Explorer suite 1279 passed, 0 failures, 0 errors, 0 skipped, plus the
  GUI checks (horn picker by name on Quick two-way, New combination Review refusing correctly on clearance, Systems and Solved
  speakers lists, speaker `wrap051` directivity maps and its horn-code link). See CONTINUITY.
- OPEN: New combination defaults to 220 mm axis spacing, which taller horns cannot clear on the 10in_28L box (seen: rolled_v3_s2 at 413 mm tall, cd11v__crowe_x_osse_cd at 450 mm). The refusal is correct, but the page should suggest the smallest spacing that clears.
- OPEN: the Systems table scrolls sideways in windows narrower than about 1440 px.
- OPEN: the "How sure?" scale is missing on Systems, New system, Screens and Cases; Cases and Screens still show disk paths as subtitles.
- OPEN: rebuilding the design-history index over the current archive (about 55,800 designs) is estimated at 15 to 17 hours, and a stopped
  build loses everything because the cache is saved only at the end.
- OPEN: `ci.yml` runs on Linux only, so Windows-only failures reach the owner's PC first. `install-check.yml` covers Windows by hand.

## 2026-12-24 08:10 ET - HF refresh upload (CLOSED - verified)

- First HF dataset upload since 2026-11-14 is complete and verified: 20 shards / 37.17 GB
  (text, solve, dataset, systems), root + `labs/hunter-4060/` sha256-identical to
  `stage_hashes_20261224.json`. Census 62,447 rows / 126 shards. Meshes and CPU-lane stores
  remain local-only by the 2026-11 convention. See docs/evidence/HF_UPLOAD_2026-12-24.md.

## 2026-12-24 07:15 ET - HF refresh upload in flight (CLOSED by the 08:10 entry)

## 2026-12-24 06:55 ET - size gate removed by owner decision (CLOSED)

- The pre-commit 10 MB/size limit in `tools/agent/git_gate.py` is removed (owner direction:
  evidence data must be publishable). Generated/data-path, skills-mirror and BOM checks remain.
  Reference-speaker `family_table.csv` / `land_pool.npz` / `pool.npz` are now committed.

## 2026-12-24 06:45 ET - GUI refresh (merged into `main` the same day)

- FIXED: Explorer hid directivity, let one run fill the results, took up to 27 s to fold near-copies, dropped a 7th compared
  horn silently, showed `J` without its version and reported "no stored horn" when horns fitted but lacked the sort value.
- FIXED: menu overflowed the screen, two items were called "Overview", Overview and Explorer never highlighted; Home led with a
  tutorial and two idle-GPU cards; a month-old stopped search kept a warning in the menu on every page (now three days).
- FIXED: Runs showed five rows per laptop screen and no angle; the run page led with ten boxes, drew a made-up target when no brief was
  stored, and presented a star on another horn of the run as the best horn's star.
- FIXED: the horn page hid the held angle, its place in its run and what cost it points; compare worked only inside the
  Explorer, without angle or wobble; a horn missing from the published archive could not be starred or refined; the old Compare page
  assumed a 700 Hz-5.5 kHz band when none was stored.
- FIXED: throat resonances were neither shown nor sortable, and one design check said "not seen" for sweeps that could not show a
  ripple; an Explorer limit of 0 was left out of the "what blocks this search" list; cached run summaries kept an old definition.
- OPEN (owner): resonance decisions 1 to 3 in [the resonance note](research/THROAT_RESONANCE_2026-12-24.md): fine sweep of finalists, A/B of a
  soft swing term under a new score name, 2000 and 7053 Hz in new briefs. Each needs GPU time or a scoring approval.
- OPEN: beam width between the normal search points. 17 of 32 finely swept horns hide a miss over 5 degrees, mostly near 2 kHz and 7 kHz.
- OPEN: `design/generators/grid.py::_cross_row_min_distance` holds every pair of points at once: 7.5 GB per call on the throat-sculpt test horn.
  Three of those at a time overran a 16 GB machine and killed test workers. The number is report-only; a chunked version would give the same value.
  Not changed here: generator source, bound to recipe identities.
- FIXED: Typologies took 44 s; a closed GUI left its seed-shape check running (seen: four orphans, one at 2.7 GB).
- CLOSED by the 2026-12-22 CI repair: the old PR #90 test failures (133 failures, 52 errors on a clean Linux checkout of
  `b5b54b7d`, before any of this work). `main` was merged into this branch at 07:35 ET and is the new baseline.
- DECIDED: the compare list holds horn keys (run + design hash) and reads the current index; `#/explorer?cmp=...&gen=` pins a published
  archive. A horn that index lacks is listed as "not shown", never dropped. Fixed 2026-12-24 20:35 ET: `#/hw/quick?horn=` keeps the pin.
- OPEN: 26 stored designs refuse to remesh because their generator changed (digest guard, expected). Their cards say
  "no stored mesh" wherever the original mesh was not kept.

## 2026-12-22 20:20 ET - PR #90 CI repair; quarter-mesh placement (CLOSED 2026-12-24)

- PR #90: CI root causes fixed in this commit; merge waits for green CI. GitHub open issues: none.
- FIXED 2026-12-24 (`speaker_solve.read_whole_horn`, 10 regression tests): review, preview, session and placement now give the solved
  case's numbers for a run + design. The report as filed:
- `component_assembly.preview_for_draft` with a run + design (or bare hash) source reads the
  stored fundamental-domain mesh as a whole horn. On 40a696512195 (quadrants 1, 220/80 mm) it
  reports offset y 53.668 mm instead of -101.914 mm and places the horn at y 308.668 mm instead of
  314.0 mm. The `quadrants` condition is inverted, and `installed_session.select_assembly` takes its
  nominal from the same unexpanded points; `data_installed_plan` needs the same check. Fix the
  expansion once, with identity regressions. Clones of a stored case are not affected.

## 2026-12-22 18:26 ET - QD v2 GUI integration (map filed; implementation OPEN)

- DONE (docs): existing-GUI/CMA-ME/DI factual map filed at
  `docs/handoffs/qd_gui_integration_2026-12-17/03_EXISTING_GUI_MAP_2026-12-22.md`,
  with runbook/design/briefs packet tracked in the same commit; INDEX/CODE_MAP/
  ACTIVE_STATE/START_HERE/CONTINUITY updated in the same commit.
- OPEN (design decisions, map §7): where QD lives in the GUI (Explorer tab vs new
  hash route vs Elites — different identity semantics); which store it reads
  (`live.db` read-only vs a separately published QD artifact, and who publishes it;
  live-generation DI is refused by design); how score identity is shown/joined
  (QD rows carry no `score_id`; Explorer rows never render `objective_version`/
  `score_id` — deliberate or unplumbed `_row_public`?); CMA-ME v3 vs v4-w1 cell
  pooling refusal and whether indexing cells into Explorer occurrences needs an ADR.
- OPEN (prerequisite hazards): compare tray keys carry no generation
  (`explorer.js:736-738,929-934` — gen-scope `gen|key` before portfolio work?);
  the `#/hw/quick?horn=` half is fixed (2026-12-24 20:35 ET).
- OPEN (unchanged, see 2026-12-16 QD v2 below): G4 owner review; 42% FAV-010
  structural floor decision; G2 human pair labels; priced verification batch not
  authorized; provisional 8 kHz / sparse loading / missing installed-system evidence.

## 2026-12-17 16:52 ET - publication audit (CLOSED: PR 90 is merged)

GitHub open issues: none (verified). PR #90 at published tip `c23f7b6d`: docs SUCCESS, test FAILURE, merge state UNSTABLE. Main release gate remains open; no weakening of tests. Lane A campaign queue remains blocked by `g_k` widening and the `spk12l` decision as recorded in the [13:30 check-in](evidence/campaign_rev6_2026-12-12/queue/CHECKIN_2026-12-17_1330.md); owner verify-tier work is separate. No new engineering conclusion.

## 2026-12-17 00:50 ET - CI reconciliation (CLOSED by the 2026-12-22 CI repair)

PR #90 latest complete full test CI at 50aff16c had 152 failed and 52 errors; one confirmed collection defect is duplicate module names tests/components/test_cli.py and tests/system/test_cli.py. Torch/BoTorch initialization error (torch.jit.script absent), missing machine-local case data and other failures need focused triage. Do not weaken tests or merge main until required gates. New CI running at 922f9e25.

## 2026-12-17 00:48 ET - Publication follow-up and remaining CI (CLOSED by the 2026-12-22 CI repair)

GitHub open issue list empty at check. PR #90 docs passed at 50aff16c, test CI failed (152 failed, 52 errors, 8681 passed, 114 skipped). Major clusters include torch.jit missing script and absent machine-local case manifests; also unrelated GUI/search assertions. Full CI/native release gate remains open; do not loosen tests or mark as validated.

## 2026-12-16 late - QD v2 corrective wave

- OPEN (owner decision): accept 42% FAV-010 structural floor in diverse portfolio under soft 20/30/40% caps or authorize new solves / relaxed envelope for greater lineage breadth.
- OPEN (owner approval): priced verification batch 12 context-stratified targets + 3 repeatability anchors / 15 solves / 22 freqs (~9.36 GPU-min lower bound) — not authorized; no GPU solve launched.
- OPEN (G2): human redundant/distinct pair labels still absent; production geometry fixtures 17/17 and proxy real-pair calibration pass, but near-duplicate proxy is P0-defined and pair-level split; G2 provisional/opt-in.
- OPEN (acoustic evidence): all selected portfolios are provisional 8 kHz; 16 kHz bins missing; loading sparse 1–2 bins for most selected; installed-system/woofer crossover evidence missing. 67 geometry descriptor errors/refusals (generator/config fitness allowlists) are typed and excluded.
- DONE: expanded census rev 3491 (historical 18-bin grid included, contexts separated), production qd_geometry v2, three portfolios, sensitivity consensus, v2 atlas and evidence manifest.

## 2026-12-16 19:05 ET - Reference speaker lane

- OPEN: H narrows from 8 to 12.7 kHz on P1-based horns; `hf21` searches queued from the P3 body.
- OPEN: speaker loss shifts 0.13-0.32 with a 20-point horn response; score finalists with the 30-point one.
- OPEN (older, fails at HEAD too): `tests/test_gui_overview_findings.py::test_later_run_in_same_line_resolves_budget`.
- CLOSED without a solve: `delay21_*` removed with the P3 and wide bodies (bad front edge, owner review 2026-12-17).
- DONE: complete speakers have their own GUI list and page. OPEN: only the 60 `wrap` speakers carry a score and solved crossovers there; 98 older ones show a plain 900 Hz crossover.
- OPEN: Acoustic fields cannot show a complete speaker; installed solves do not save surface pressure. Horn-alone captures for the best three are queued.
- OPEN: the installed sum leaves out the port (speaker score convention); only relevant near the bottom of the 200 Hz range.
- PARTLY DONE: `tools/horn_sections.py` checks shape before queueing. Still OPEN: no search runs it by itself, and no score term sees shape.
- OPEN: throat loading is weak on every nested horn (R at 830 Hz .12-.38). `load21c_*` searches use the new mismatch score; no driver model yet, no matched weight-0 control.
- OPEN: the old Home score rewards missing impedance (3.03 against 4.05 for one horn); fixed only in the new experimental ids.
- DONE: owner mesh policy adopted: rear factor 3 and a 5, 4 or 3 mm wall that does not fold (8 mm folded behind rolled lips; fixed 21:20).

## 2026-12-16 (component assembly closeout)

Component assembly preview foundation implemented and verified on CPU; one owner-authorized matching-source 10in_28L cabinet-only solve completed through the existing GPU lock (79.59 s, 5,349 DOFs, 51 freqs, artifact `a078c1e00c6a4c03`). Matched validation shows material installation error (cabinet cone H/V relative RMS 0.11 / 0.54 / 0.60; 900 Hz LR8 total preview H/V relative RMS 0.08 / 0.31 / 0.29; horn native overlap only 400 Hz, quarter vs full mesh), so approximate preview remains research/diagnostic and excluded from production optimizer ranking; installed BEM remains the verified reference. Open: isolated-server browser pixel/keyboard walkthrough; further preview caching for GUI latency targets. Evidence: [component assembly closeout](evidence/component_assembly_2026-12-16/README.md).

## 2026-12-16 18:10 ET - Publication reconciliation

GitHub issue list empty at preflight; PR #90 remains release blocked. HF research recovered; archive verified. Current docs CI failed on optional speaker_placement contract; corrected test explicitly asserts historical absent default, targeted config and placement checks passed locally. Remote CI rerun pending. Full/native validation and old CI branch reconciliation remain open. [Register](handoffs/GIT_CONSOLIDATION_2026-12-16.md).

## 2026-12-16 18:04 ET - GitHub publication / integration

GitHub open issue list returned no items at preflight; preserve internal outstanding work below. PR [#90](https://github.com/llevaachingada/Hornfab/pull/90) has failed docs and test checks at preflight; snapshot is not release validated. Branch reconciliation, CI validation and external archive verification remain open; see [publication register](handoffs/GIT_CONSOLIDATION_2026-12-16.md).

## 2026-12-16 17:31 ET - OPEN: broadband soft throat-loading policy

See [senior handoff](handoffs/THROAT_LOADING_SOFT_OBJECTIVE_SENIOR_HANDOFF_2026-12-16.md). Outstanding: scale-aware archive correction, signed impedance/source validity, new continuous objective and exact replay, BO/CMA integration, matched dense validation, and explicit promotion/default migration. No acoustic R/X/onset hard gates. Current scorer remains sanctioned until promotion; no silent legacy fallback afterward. No GPU launch or production change by this docs entry.


## 2026-12-16 09:30 ET (Installed GUI lane) — HW GUI senior audit filed; findings tracked in-report

- FILED: `docs/handoffs/HORN_WOOFER_GUI_SENIOR_AUDIT_2026-12-16.md` is the senior-agent entry
  point for any loudspeaker-GUI improve/expand/recompile work. Headline open items it records:
  decision 6 blocks both `hw-solve` and `installed-bem` (dead primary buttons today);
  decision 3 blocks the crossover system sum; HW→horn provenance is not navigable (one-way
  seams); three case libraries / two DSP surfaces / three compares; dead `/api/hw/overview`;
  hard-coded compare pairs and installed test path; DSP presets in localStorage only.
- No code changed by the audit. Owner Phase-0 decisions (readiness.yaml 1–6) remain the gate
  for Phase 1 wiring in the report's sequenced plan.

## 2026-12-16 08:10 ET (Installed GUI lane) — Runs Solves column invisible: fixed

- CLOSED: runs-table score-identity column ballooned to 731px (unwrappable long brief labels),
  pushing Solves done/Family/Brief off-screen right in the 1,767px-wide table. Capped at 340px with
  ellipsis + title tooltip; measured table width 1,375px and cell values present in-browser.
- OPEN (from senior GUI audit, owner decisions first): verify-from-unverified-run still CLI-only;
  Overview findings acknowledge endpoint unwired; sandbox/brief/campaign dead ends; HW duplications
  (3 libraries, 2 DSP, 3 compares) and locked solves pending readiness decisions 3 and 6. Full audit
  and phased consolidation proposal delivered in chat 2026-12-16.
- OPEN (minor): Runs list does not poll — a live run's solves count refreshes on reload/filter change.

## Carried over from before 2026-12-16

Read out of the archived entries on 2026-12-26. **Not checked again one by one**: confirm before working on one.

| Area | Still looked open | Archived entry |
|---|---|---|
| Speakers | Body, flange, support and cable room of the real 1-inch driver at 220 / +80 mm spacing unproven | 2026-12-15 21:12 |
| Speakers | No measured phase or acoustic centre for the drivers, so absolute delay is a model value | 2026-12-08 |
| Drivers | RCF CD350: no published minimum crossover. B&C 8MBX51: catalog gaps. PRV 10W650A: air-load convention | 2026-12-15 08:15, 2026-12-14 22:45 |
| Printing | Which 2-inch driver the plates of FAV-002, 004, 005 and HOME500 are drilled for | 2026-12-09 |
| Printing | 124 STEP files (229 MB) are not in git; keep out, store elsewhere, or commit | 2026-12-12 |
| 16 kHz | `560560` needs a grid config; three band-B solves refused for size | 2026-12-15 01:05 |
| Scoring | `score_id` can't be rebuilt from the brief alone, because it includes settings without effect | 2026-12-03 |
| Scoring | The v11 steadiness term charges a beam wandering 45 to 55 degrees only 0.17 `J` | 2026-12-08 |
| Search | A hard stop right after a strict resume can lose the resume marker for one generation | 2026-12-11 |
| Tools | `tools/system/speaker_solve_parity.py run` ends with 0 even when a case differs. Seen in the code again on 2026-12-26 | 2026-12-12 |
| Data | The Explorer data bundle still holds the 2026-12-02 snapshot. Where to host it is open | 2026-12-08 |
| Code | Paths of the owner's computer are still in some product code and tools | 2026-12-09 |

## Archive

Older entries, word for word: [2026-12-01 to 12-15](history/ISSUES_2026-12-01_2026-12-15.md), [November](history/ISSUES_2026-11-01_2026-11-30.md),
[closed GitHub issues 1 to 11](history/ISSUES_closed.md). Index: [history/](history/README.md).
