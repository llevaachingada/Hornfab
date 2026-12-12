# STATUS_A — Lane A (GPU queue, runtime, Git, integration)

Updated: 2026-12-11 20:16 ET. Owner protocol 2026-12-11 20:00 governs; it overrides the plan where they differ.

## Done

- **Queue 1 (rev6a, `hornlab-runtime-rev6a` @ `ff6ccbc3`, night `runs/nights/rev6_queue1_2026-12-12.yaml`):**
  11 of 18 installed solves complete (12 in box), each 4.7–8.7 min, `exit 0`, peaks 3.4–3.9 GB.
  `i1_12in_ffef21b39989` was solving when the PAUSE was created at 20:14 ET; HL-1 resume has not started.
- **PAUSE armed** on the live night (`runs/nights/rev6_queue1_2026-12-12/PAUSE`); the running job is not
  killed, and the rev6b waiter stays blocked while the rev6a runner is alive.
- **rev6b ready** (`hornlab-runtime-rev6b` @ `3884cd4b`, night `rev6_queue1b_2026-12-12.yaml`, waiter pid
  34804 `-WaitPid 15900`): items 4-5 = HL-3, HL-2, CL-1, CL-2, CL-3, 200 valid each, plus identity pin and
  disk gates. Starts only when the rev6a runner exits; the PAUSE holds it.
- **R1-R4 landed** (typed seed logging, GRID wall analysis, stale-runner truth, append-only reload + identity
  pin); **R5 (b) BLOCKED** by the conservative valid under-count (163 draws for a 160-cap extension; first
  160 vectors identical) - fallback = fixed-cap child segments. Focused receipt 257 tests / 256 pass; the one
  failure is a pre-existing repo-count constant (`test_home_fitness_support.py`, 669 != 127) reproduced in the
  pristine worktree.
- **Plan §3.2-3.3 recorded** per owner: horn delay locked to on-axis phase alignment at fc, no free delay in
  the fitness; kappa recomputed after the in-phase re-score and frozen again; an unmeasured H or V angle is
  refused.

## Blocked / waiting

- **Parity solves (owner item 2):** waiting for the ffef solve to end and `queue_state.json` to say `paused`
  with a free GPU lock, then running, one at a time, from the main checkout:
  - `.venv\Scripts\python.exe tools/system/speaker_solve_parity.py run --case FAV-001__12in`
  - `.venv\Scripts\python.exe tools/system/speaker_solve_parity.py run --case LEAD-500__12in`
  (tool present, 20 KB, written 19:16.) Results and seconds per solve will be recorded here.
- **No speaker ranking / day-0 loop** until `speaker/STATUS_S.md` says the in-phase re-score is done and
  `science/STATUS_B.md` says S2 PASS (owner item 5).
- **Queue 2 not prepared** until `science/STATUS_B.md` says PASS for S1, S2 and S3 (owner item 9).

## Needs from Lane S (`speaker/STATUS_S.md` — absent)

1. The in-phase re-score note (for ranking permission, item 5).
2. The smoke-run command + `READY` line (item 6); Lane A will pause between jobs, run it, do one
   kill/resume of that smoke run only, then resume.
3. Nothing else: `tools/system/speaker_solve_parity.py`, `speaker_solve.py`, `speaker_score.py` are present
   and unmodified by Lane A.

## Needs from Lane B (`science/STATUS_B.md` — absent)

1. PASS/FAIL for S1, S2, S3 (gates Queue 2).
2. No new horn configs needed for now: B1 (HL-2/3, CL-1/2/3) is already queued; M-A's 10 configs are
   present and will be appended after CL-3 (M-B closed per `science/B4_MECHANISM_PREREG.md`).

## Next actions (Lane A)

1. Pause confirmed -> two parity solves -> remove only that PAUSE file -> confirm resume -> record here.
2. At the rev6a/rev6b boundary: append B's 10 M-A verify solves after CL-3 (`--mode verify`,
   `HORNLAB_GPU_LOCK=refuse`, one fresh process each) and keep the night append-only.
3. Keep >= 24 h of ready work; check `STATUS_S.md`/`STATUS_B.md` at every check-in.
