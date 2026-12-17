# Rev 6.2 lane protocol: three separate lanes, no owner relay

Owner-approved 2026-12-11. Where this differs from the plan or an earlier pasted handoff, this wins.
Skip anything already done; check the files first. Short paths are under
`docs/evidence/campaign_rev6_2026-12-12/`. "The plan" is
`docs/plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md`.

## 1. The loop

Every lane repeats this until its exit condition in §7:

1. Read the other two status files and do all work that is ready.
2. Update your own status file.
3. Wait in the foreground, then go to 1:
   `.venv\Scripts\python.exe docs/evidence/campaign_rev6_2026-12-12/lanes/wait_lanes.py --lane <A|S|B> --timeout 1500`

- Set the shell tool's own timeout above the wait. If the tool cuts it off, use the longest wait that works. A cut-off wait loses nothing.
- `TIMEOUT` is normal. Wait again. **Do not end your turn because you are waiting, finished one task, or have something to report.** Reports go in the status file.
- After a context compaction, re-read this file and your own status file.
- If the wait reports this file as CHANGED, re-read all of it before continuing.
- The owner can stop all lanes by creating `lanes/STOP`.

## 2. Status files and signals

A writes `queue/STATUS_A.md`, S writes `speaker/STATUS_S.md`, B writes `science/STATUS_B.md`. Never edit another lane's file.
Start each with the section below; every value carries a version number, so a redo is visible (`READY v2`).

```
## SIGNALS
NAME: VALUE vN - evidence path
## RESUME
the exact next step if this chat is lost
## DECISIONS
date, what was decided, which rule here it used
```

| Lane | Signal | Values |
|---|---|---|
| S | `PARITY_TOOL`, `GRID`, `KAPPA`, `SMOKE`, `LAND` | READY / WORKING / BLOCKED. `LAND` lists the exact files A may commit |
| S | `BO_TOOL` | READY / WORKING / BLOCKED, with exact commands |
| S, B | `GPU_REQUEST` | exact commands, expected minutes, where results go |
| A | `PARITY_RUN`, `SMOKE_RUN`, `CONFIG_ALLOWLIST`, `QUEUE2`, `SEGMENT_<id>` | DONE / RUNNING / FAILED, with result path |
| B | `S1`, `S2`, `S3` | PASS / FAIL / PENDING, naming the S version reviewed |
| B | `CONFIGS` | READY, with config paths, any new module, and any registry line A must add |
| any | `NEEDS_OWNER` | only for §6 |

A PASS covers only the version it names. If S changes reviewed code, that item returns to PENDING.

## 3. Work now

**S**
1. Fix `tools/system/speaker_solve_parity.py`. It interpolates complex pressure between sparse frequencies while phase moves up to about 180 degrees per step; that caused the failed parity. At the shared 400 and 1600 Hz samples, half and full agree within 0.01 dB. Solve the half model at the stored full-solve frequencies (252-4032 Hz) and compare sample to sample. Keep the limits. Save balloon pressure. Add a fast-phase regression test. Shut down the tool's own Julia host on exit.
2. Report full-versus-half `L_spk`, fc and slope at identical frequencies. That is the measured half-model error.
3. Frequency grid. Thinning 16 stored 12-inch EPW 8 cases from 51 to 29 samples kept fc and slope in 16/16, Spearman 0.985. Thirteen cases shift -0.009 to -0.095, but `05fe12484ab9` +0.102, `9398657f75fe` +0.145 and `e3225da2241d` +0.117. Find the cause, then the fewest added frequencies that bring every case, 10-inch included, within 0.05 of the common shift. If solve time grows 30 % or less, use that grid. Otherwise keep 28 for searching and re-solve each segment's top candidates on the full grid. Put the grid id in the score and cache identity.
4. Recompute and freeze kappa if the grid changed. Then write the smoke and kill/resume commands.
5. Add a full-model option for the in-loop solve. It is the fallback in §5.
6. Build the Bayesian follow-up tool in §4b. Start it once `PARITY_TOOL` is READY, whenever you would otherwise wait.

**A**
1. Keep the queue running. Add `speaker_v1` to the `search.fitness` allowlist in `hornlab_search/config.py` (near line 1763) in the main checkout, with a test. Never edit a runtime copy.
2. Apply §4a to the live queue now, in this order:
   - In `runs/nights/rev6_queue1b_2026-12-12.yaml`, remove the pending `hl2_child_7b8c`, `cl2_05fe` (same tip parent as CL-1) and all ten `ma_*` jobs. Keep `cl1_ffef`, `cl3_a6b3` and the end gate. Give both CL jobs a `watchdog` with every searched control in `pin_ignore`, so a bound warning cannot kill an improving run (that is what stopped HL-1). Confirm the log does not say RELOAD REFUSED or RELOAD FAILED.
   - If `hl3_child_0523` is still running, stop only that search process tree. You started it, so this is allowed. Keep its results and confirm the runner moved on to `cl1_ffef`.
   - Checkpoint HL-1 and HL-3, then close both.
   - New configs and modules do not exist in a frozen runtime copy, and adding files to one breaks its identity gate. For B's work, commit it, build and prove a new copy, and chain a new night behind the live runner with `-WaitPid`. Batch changes so this happens rarely.
   - New horn families must be listed in `design/generators/family_registry.py`. You own that one-line edit; make it when B's `CONFIGS` signal asks for it.
3. When `PARITY_TOOL` is READY, pause at the next job boundary and run it. If it passes and `SMOKE` is READY, run the smoke and one kill/resume in the same pause. Otherwise resume the queue and run the smoke at a later boundary.
4. Watch each search's valid-solve count. When one reaches the §4b trigger and `BO_TOOL` has passed review, queue the matched BO and CMA arms.
5. Commit only files listed in a `LAND` or `CONFIGS` signal, plus your own. Leave every other dirty file alone, including the GUI work.

**B**
1. Review S2 v2: phase error at fc, cycle choice, pre-EQ dip, changed results, kappa cohort. Do not sign PASS until `GRID` is READY and checked.
2. **New geometry.** Work in this order: G1 first, because it feeds the GPU; then the S2 review; then G2-G4. No HL-1 child and no M-A.
3. Supply the compact seed-check list for Queue 1 item 6, with at most one seed per root and different horn types first.
4. Review `BO_TOOL` against §4b. This never holds up S1-S3.
5. Review S1 on the identical-frequency rerun, then S3 on the smoke and kill/resume. Re-derive at least one number yourself in each review.

## 4. Standing rules for the speaker search

- **Launch.** When S1, S2 and S3 are PASS for the current versions, A lands S's files, builds and proves a new runtime copy, and launches Queue 2 in plan §7.2 order, with the hour split in §4a rule 7. No further approval is needed.
- **Parents.** SPK-12H starts from `7b8c0a55d1f3` unless another Home horn with both angles valid beats it by more than the tie margin. SPK-12L uses `0523bad3409d`. SPK-12C and SPK-10C use the best compact horn with both angles valid.
- **Tie margin:** the larger of 0.05 and the measured half-model error. Break ties by lower worst-plane wobble, then fewer or shallower SYS-18 nulls, then smaller size.
- **SYS-18 nulls** are always reported. They are not a hard gate, because no case passes.
- **Never compare** scores across frequency grids, score ids, mesh policies or kappa values.
- **Kappa and the score are frozen during Queue 2.** If a real defect is found, finish the current segment, fix it under a new score id, get B's PASS, re-score from stored fields and restart from the best parent.
- **After each segment:** A records hours and best results; B checks the top designs (angle and wobble per plane, shape, bounds, nulls) and supplies the next config; A appends it under plan §8.3. Do not wait for B with an idle GPU; run the next approved job.
- **Confirm before promoting:** top candidates get a full-model, full-grid installed solve.

## 4a. Search rules: new geometry before more polishing (all horn types)

**Why.** In December, `sculpted_rosse_dir_v2p` took 1,780 of 3,493 search rows and about 20 of 41 solve hours, nearly all on the same 13 shape controls. Its throat, entry and mid-body add-ons got 72 rows together, none scored with official W1. Three Home searches restarted from earlier winners gained little; HL-1 moved its best wobble only from about 1.90 to 1.79 degrees in 99 solves. The optimizer works. It keeps being given the same shape to polish.

**Rules**
1. **Every search states what is new:** a new shape feature, a different horn type, or a target the horn still fails. "Child of the best design" is not a reason.
2. **Close a horn type for polishing** when it passes its angle and wobble gates and its last 100 valid solves improved worst-plane wobble by less than 0.15 degrees. Home `sculpted_rosse_dir_v2p` with its existing controls is closed now. Reopen it only with a new feature or inside the speaker search.
3. **Same controls and bounds means resume the same run,** so CMA keeps its learned step size and shape. The small draw-count mismatch in WO-R5(b) is bookkeeping: record it and resume. This replaces the fixed-cap child-segment fallback.
4. **Start a new run only when controls, bounds, horn type or score change.** Start existing controls from the parent and new features at neutral. Use a wide step for new features (about 0.2-0.3 of their range) and a small one (0.1 or less) only for final polishing.
5. **Do not judge a new feature by one short run.** Give it about 20 CMA generations, unless its feature screen shows no effect.
6. **A bound warning must not stop a run that is still improving.** Let it finish, then decide.
7. **Hours.** From now on at most 25 % of horn-only hours go to existing controls. At least half of Queue 2 hours go to speakers whose horn has a new feature or is a different type. Known horns are the baseline: SPK-12H and SPK-12L get one 60-candidate segment each, and continue only if they beat the new-geometry speakers.

**Geometry work (B).** Start from `docs/research/typologies/freeform_hybrid_portfolio_2026-12-11.md` §8-§10. It already ranks new shapes and gives seeds, bounds and stop rules. Its "not approved" bounds are approved here for these searches.
- **G1, first.** Arm D: ten `fav008_roll_v2` screens. Four configs exist (`examples/typologies/rev55_append_2026-12-11/c1x_*.yaml`); write the other six from §8.4 in your own folder. Signal the first four as soon as they pass. Re-check each config against the current Home brief, then signal `CONFIGS`.
- **G2, no GPU.** Replay official W1 on stored responses for the non-v2p horn types and the v2p add-ons, where angular data allows. Rank by wobble with both angles valid, and list near misses with what fails.
- **G3, different horn types.** Arm A (`osse_rollback`) and Arm B (biradial). Both got only 40 solves on 2026-12-11 and were not converged. `osse_rollback` reached about 3.5 degrees wobble but sat near H 71 / V 59, so aim its bounds at a wider H and narrower V. If controls and bounds stay the same, resume those runs; otherwise start new ones. G2 may change the order.
- **G4, new shape controls.** Build a joint v2p family: all v2p controls plus smooth, low-order wall-shape corrections, separate for H and V, at 3-4 positions between throat and mouth. Zero correction must reproduce the parent exactly. Prove it meshes, then optimize the corrections **together with** the body. The existing add-ons only modify a frozen parent.
- **Do not repeat settled results.** The mid-body add-on alone did not fix the 1.26-1.6 kHz dip (`docs/evidence/midbody_2026-12-01/README.md`), and sharper or larger mouth lips made v2p worse (`docs/evidence/sixh_night_2026-12-02/README.md`, N2-N3). Read `docs/evidence/hf16k_entry_2026-12-01/README.md` before proposing any entry test. G4 must say how it differs from these.
- Features that fail are results. Report them plainly.

**No deadlock.** A new horn enters Queue 2 once its mean angles pass the speaker gate; it does not need to beat the Home wobble leaders first. If none qualifies yet, Queue 2 keeps running on the best speaker lineages and rule 7's split waits. Record it.

If G1 is not ready when the GPU frees up, use CL-1, CL-3, the seed check or installed solves. Do not fall back to polishing Home v2p.

---

## 4b. Bayesian follow-up after CMA (all horn types and the speaker search)

This replaces the plan's §10 line that left BO out. `bo/**` itself stays unedited.

**Why.** In the project's matched benchmark (`runs/optimizer_benchmark_home_goal_2026-12-08/report.json`: same 20 starting solves, 80 total), TuRBO beat CMA in 3/3 repeats on `fav008_roll_v2` and 3/3 on Crowe-X. That is short-run evidence on the older J score, so confirm it on ours.

**Trigger (changed 2026-12-11, replaces the 100-solve rule).** At least `max(20, 3 x searched controls)` unique valid solves with the same horn type, controls, brief, score, frequency grid and mesh. That is 24 for 8 controls, 33 for 11, 60 for 20. The benchmark above started BO from only 20 spread-out solves on 8 and 9 controls, so waiting for 100 had no support for these searches.
- Count every valid solve, including horns that miss an angle window. The score already penalizes misses, and the model must learn from them.
- Changed bounds do not discard data. Reuse every earlier solve that lies inside the new bounds and matches the rest of the identity.
- Never pool different scores, frequency grids, meshes or sets of controls. This limit stays: mixed data would teach the model wrong answers. Old solves count only if their stored response can be re-scored exactly under the current score and solve settings.
- Not for horn types closed in §4a, unless they have new controls.
- A minimum angle result or a minimum gain is never a condition for starting BO.

**What runs.**
- **New horn type or new controls:** start with a shared, spread-out set the size of the trigger, including the parent design. Then run 60 valid TuRBO solves and 60 valid CMA solves from that same set.
- **Search already past the trigger:** let its current job finish, then run 60 TuRBO solves trained on its data and resume CMA for 60.
- Same score and budget in both arms. Whichever improves the best score more per GPU hour gets that lineage's next hours; a tie inside the solve noise goes to CMA. Verify winners as usual.
- Once BO has won on three horn types, use it by default after the spread-out start and stop paying for the CMA comparison. If CMA wins on three, do the reverse.
- If TuRBO's search region collapses early, give the remaining solves to CMA from the best design.

**Order.** These already have enough Home-score data, subject to the identity checks: `freeform_osse_home_fit` (40 solves), `biradial_home_fit` (40) and `biradial_fit` (120). Use them in B's G3 work before new CMA runs of those types. Then the G1 type, CL-1 and CL-3, G4, and each speaker lineage at its own trigger.

**Tool (S).** `docs/evidence/campaign_home_2026-12-11/turbo_follow.py` cannot do this. It accepts only horns already inside both angle windows and also needs a 0.5 degree gain over an in-window seed. Existing biradial and `osse_rollback` searches have 0 such horns, so it would hold forever. It has also never completed a Home-score run.
- Write a new adapter, `tools/analysis/rev6_bo_follow.py`, that reuses `bo/cohort.py` admission, the repository TuRBO code and the solve journal. Keep strict identity checks; drop the in-window, 0.5 degree and 100-row gates.
- It must run in the Bayesian environment named in `docs/guides/BAYESIAN_STUDIES_RUNBOOK.md`, import `hornlab_search` from the runtime copy, resume after a stop, and refuse below the trigger with a clear reason. Pass the trigger as `min_rows`; the 100 in `bo/cohort.py` is only a default.
- Prove on the CPU that stored designs convert to search coordinates and back for `fav008_roll_v2`, `osse_rollback`, biradial, v2p and native v2. If a type cannot convert, name it and leave it on CMA.
- Measure fitting time per proposal. A dry run of the old tool on 250 rows took over 100 seconds. If fitting leaves the GPU idle for more than about 20 % of the time, propose small batches or cap the training rows at the 256 the code already allows or fewer.
- B reviews it. A lands it with the pending one-line `BRIEF is not None` fix in `tools/analysis/optimizer_benchmark.py`, then runs a 3-solve smoke before the first real arm.

**BO never blocks the queue.** If the tool is late, refuses or fails twice, record why and let CMA continue.

---

## 4c. Paused work that restarts by itself

`lanes/HF_CHECK.md` holds the high-frequency check of the top horns. **Lane A reads it at every check-in and after every Queue 2 segment,** and opens it when its conditions are met. No owner approval is needed. It must be DONE before anything is called ready to build, and before Lane A finishes under §7.
Never leave the queue paused while waiting for another agent. Outside an open HF window, the longest wait is 45 minutes; then resume.

---

## 5. If this happens, do this

| Problem | Action |
|---|---|
| Parity fails at identical frequencies | S gets two fix attempts. Then use the full-model solve in the loop, with fewer candidates. B reviews S1 on that basis. Never loosen the limits |
| B fails the same item twice | S and B each write their evidence in their status files. Take the more conservative reading and test it. After a third FAIL, use §6 for that item only and keep other work going |
| Queue would run dry before Queue 2 | A, in order: ready configs; compact seed check; full-model installed solves of the top 4 distinct horns of each finished segment, by F, not ranked as speakers until S2 PASS; +200 on improving lineages that §4a still allows |
| Watchdog stops a search at a bound | Checkpoint. If still improving and §4a still allows it, B widens that bound once within the generator's valid range and A appends a child. If it pins again or the range is exhausted, close that lineage |
| Search has no gain for two segments | Stop it and give the hours to the best lineage |
| A job crashes or runs out of memory | Retry once after the normal clean-up. Second failure: skip it, record it, continue |
| GPU lock held by something else | Wait and retry. Never kill it or delete the lock. **The queue waits for the lock; it is never left paused while waiting for another agent.** Every GPU night starts with `gate.py wait-lock` (owner decision 2026-12-12): if a foreign job holds the lock when a night is released, the first job blocks until it is free (or the holder is dead) instead of failing the next job on `GPU busy` |
| A night is about to start while another agent holds the GPU | Leave the night released. Do not create `PAUSE` to "reserve" the GPU for Lane A's own measurement: a parked queue with a busy GPU is the worst state. Run the measurement at a later job boundary, or hand it to the queue as a job |
| Controller gone, or PC slept or rebooted | A checks that no runner is alive, then resumes by plan App. A.10 |
| Disk below 40 GB | A stops adding jobs and reports sizes. Below 30 GB, pause between jobs. Delete nothing |
| A test failure that predates the change | Prove it on the untouched runtime copy, record it, continue |
| A plan detail is missing or contradicts itself | Pick the conservative reading that keeps the owner's one-constant-angle rule, log it under DECISIONS, continue |
| Another lane has been silent for 3 hours while it owes you work | Note it under SIGNALS and do other ready work. Do not take over its files |

Pauses are only between jobs. Batch GPU requests and keep each pause under about 60 minutes. A may stop only processes it started, including the smoke process for the kill/resume test.

## 6. Only these need the owner

Pushing or publishing; deleting data; changing `01_CONTRACTS.md`, the angle rule or an acceptance limit; more than 120 GPU hours; new purchases or installs; a hardware fault; a third FAIL on one review item.
Write `NEEDS_OWNER: <one-sentence question, with your recommendation>`, hold only that item, and continue everything else.

## 7. Finish

- **S** ends when Queue 2's first two segments have finished cleanly, B has no open FAIL, and its part of the build packages is done (crossover settings, predicted curves, known gaps).
- **B** ends when finalists are reviewed and its part is done (geometry, CAD and print split, prototype measurement plan).
- **A** ends when the approved hours are used or no lineage is improving, both build packages in plan §7.4 are assembled, and `queue/FINAL_REPORT.md` says in plain language what was found, what to build first, and what is unproven.
- If a lane has finished but is needed again, A writes `NEEDS_OWNER: restart lane <S|B>`.
