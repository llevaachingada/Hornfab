# Queue & GPU accounting — month window 2026-11-14T00:00Z → 2026-12-14T13:26:02Z (frozen cutoff)

Read-only reconstruction; deliverable 1 is `data/queue_ledger.csv` — **1772 rows, 193 queue nights, 13 columns**.
Extended backwards from the 14-day report (which started 2026-11-25): all 1095 original rows are present with every
pre-existing data column unchanged (0 missing, 0 changed); only `notes` was rewritten where GPU telemetry existed, and
45 rows (5 of them original) gained `gpu_dup=1(owner=…)`. Tags: **VERIFIED** · **REPORTED** · **INFERRED** · **NOT MEASURED**.

## 1. Method and uncertainty

- **Source of record** = `runs/overnight/queue_<night>.log` `=== … START <id> : argv` / `… END <id> exit N`.
  `summary.jsonl` is append-only and never truncated; `SUMMARY.md` is a **stale partial render** — never use it for totals.
- **Clock:** queue-log stamps are local **ET (UTC−5)**, re-verified across the new range:
  `queue_bo_vs_cma_2026-11-15.log:1` `2026-11-14T22:53:05` vs `…/bo_vs_cma_2026-11-15/summary.jsonl`
  `"start":"2026-11-15T03:53:05Z"` (+5 h exact); same on `speed_round_a_2026-11-14` (01:18:33Z).
- **`gpu_seconds` (13th column)** = run.json `stats.total_gpu_seconds`, in **seconds**. Resume chains repeat the parent's
  cumulative total, so each run is recorded once — on the row of its **earliest dispatch**; its other rows carry **0** and
  `gpu_dup=1(owner=<night>|job)` in `notes`. Blank = no run.json. No duplicate group crosses a bin, so bin totals do not
  depend on that choice. Naive 147.34 h → **deduped 121.21 h** (−26.13 h, 45 rows, 973 runs); e.g.
  `cd_rrect_2026-11-17|cont_p80_ath_core14_700_200` and `print80x60_jobs23_2026-11-14|p80x60__ath_core_14in` both
  report `20261114T015916Z-screen-db8e2f` = 17 959 s.
- **Span rule (changed from the 14-day report).** `queue-live` = union over nights of `[first dispatch, last
  finish-or-log-last-write]`, clipped per bin. A job with no `END` used to stretch its night to the cutoff; it is now
  capped at the night log's last write. Un-clipped, `cd_bo_cohort_2026-11-25`'s unclosed `lcl_beak_cohort` claimed
  Nov 25 → Nov 30 (see §3).
- **Under-count:** unfinalised run.json (`g4_v2p_wall_seed`), 73 run dirs with no run.json, and non-queue GPU users
  (`hf_band_audit.py`, GUI workers) are outside the ledger ⇒ 121.21 h is a lower bound on machine occupancy.

## 2. Month accounting (ET-aligned bins; additive)

| bin | calendar h | queue-live h | job-executing h | GPU h | GPU % | live-but-idle h | no queue h |
|---|---:|---:|---:|---:|---:|---:|---:|
| M0 Nov14–Nov24 | 264.00 | 181.78 | 160.92 | 69.89 | 26.47% | 20.85 | 82.22 |
| M1 Nov25–Nov29 | 125.00 | 42.09 | 35.08 | 21.22 | 16.98% | 7.02 | 82.91 |
| M2 Nov30–Dec06 | 168.00 | 20.36 | 19.64 | 8.36 | 4.98% | 0.72 | 147.64 |
| M3 Dec07–cutoff | 176.43 | 107.33 | 64.96 | 21.73 | 12.31% | 42.38 | 69.10 |
| **MONTH** | **733.43** | **351.56** | **280.61** | **121.21** | **16.53%** | **70.95** | **381.87** |
| DX Dec12–cutoff | 56.43 | 45.09 | 7.34 | 3.74 | 6.62% | 37.75 | 11.34 |

Closure 121.21 + 159.40 (non-GPU job wall) + 70.95 + 381.87 = 733.43 ✔. Bins tile the month, so live/idle/dead are
additive. **Month GPU recomputed from the CSV alone** (`sum(gpu_seconds)/3600`, utf-8-sig) = **121.21 h**, bins 69.89 /
21.22 / 8.36 / 21.73 — the acceptance `python -c` check prints the same total.

- **November 14–24 is the month's most GPU-productive block: 69.89 h = 57.7 % of all month GPU in 36 % of the
  calendar**, at 26.5 % utilisation, producing 9 731 of the month's 18 011 admissible rows from 620 dispatches.
- **52.1 % of the month had no queue running at all** and only 16.5 % was GPU-solving; but inside M0 the queue was
  near-continuous (181.78 h live of 264.00 h) and busy (160.92 h executing).
- M2's 147.64 h of dead time is the Dec 4–7 gap (unchanged finding); M0's dead time is mostly Nov 14 early hours and
  the Nov 24 tail.

## 3. Correction to the 14-day report (conclusion changes)

- The 14-day sub-window recomputes to cal 469.43 h, live **169.79 h**, job 119.67 h, GPU **51.32 h** (previously
  51.2 h — rounding), idle **50.12 h**, dead **299.65 h**.
- My 14-day report said "28.7 % queue-live with nothing executing, 45.8 % no queue". **Corrected: 10.7 % idle,
  63.8 % no queue.** The 134.8 h "live-but-idle" was largely an artifact of unclosed jobs stretching night spans to
  the cutoff (M1 alone: 108.4 h → 42.09 h live, 73.4 h → 7.02 h idle).
- GPU hours and every outcome/discrepancy finding are unaffected; only the live/idle/dead split changed.
- The 14-day claim "waste is wall-clock, not GPU burn" holds for M1–M3 (0.34 h) but **not** for the month — see §9.

## 4. Month-extension discrepancies (2026-11-14 → 2026-11-24)

M0 has 620 dispatches: 299 scored, 80 zero-eval, **229 failed (36.9 %)** vs 8–15 % in later bins.

1. **Chronic timeouts: 154 × `exit 75` = 24.8 % of M0** (vs 57 in the whole 14-day window). 116 still banked a
   `best_J`, 38 banked nothing; only 3 of those 38 burned GPU. Worst nights: `compact400_next10_2026-11-19` (19),
   `home_day2_2026-11-16` (18), `fable_expand_2026-11-19` (15), `fable_scout40_2026-11-19` (14),
   `fable_scout40w2_2026-11-19` (14). Timeouts truncated budgets but usually not results.
2. **`exit 3` — a failure class absent from the 14-day window (16 jobs).** All `status=failed` with no cause:
   `home_day2_2026-11-16` `ext_v9_*`/`ext_ath_*`/`ext_core_*` (7), `cd_rrect_2026-11-17` `t_hvlaw_{turbo,scalar}100`
   (2), `fav8_2026-11-20` `fav{P1,SC}_verify_top3` (2), plus `home18_b` and `home_landscape_c` entries.
3. **Silent skip (failed job re-run returns 0): `prep_hl_turbo_s62001` and `prep_hl_pareto_s63001`.** They exit **1**
   in `queue_home_landscape_b_2026-11-15.log` and **0** when re-dispatched in `home_landscape_d_2026-11-15`; their
   downstream `hl_turbo_s62001`/`hl_pareto_s63001` then run 0→0. Transient prep failure, silently absorbed.
4. **Controller no-op relaunch counted as success (same mechanism as the Dec 13 smoke trap).**
   `queue_cd_rrect_2026-11-17.log:100` `2026-11-18T08:27:29 RESUME: 34 job(s) already done, not re-run` followed by
   `:107 STOP requested` and `:109 RESUME: 37 job(s) already done, not re-run` → `QUEUE DONE` with nothing dispatched.
   Also `queue_ripple_audit_2026-11-20.log:24` `RESUME: 11 job(s) already done` → `QUEUE DONE` (line 29).
5. **`home_day_2026-11-16` was STOPped mid-flight and re-run as `home_day2_2026-11-16`.** 36 jobs in `home_day` have
   no `END`; seven of them (`c_warm_s9012`, `c_warm_s3456`, `c_rosse_s1234`, `c_rosse_s5678`, `c_crowex_s1234`,
   `c_twin_wide_s9012`) then **timed out again** in `home_day2` (X→75), and seven `ext_v9_*` jobs failed with exit 3.
6. **Continuation-night attribution is unattributable.** `cd_rrect_2026-11-17` resumed ≥10 runs created on
   2026-11-14..11-17 (`cont_*`, `*_resume*`). Their run.json still reports the **parent** run's cumulative GPU, so the
   night's own GPU contribution cannot be separated — this is the source of the 26.13 h naive double count.
7. **Regression in the other direction:** `ss_morph_cap60` runs 0→0→1 across
   `source_sensitivity{,_2,_3}_2026-11-20` — success twice, then failure. No re-run followed.

## 5. 14-day discrepancies (unchanged, condensed)

1. **argv defect `-m hornlab_search run` vs `-m hornlab_search.cli run` (14 jobs).** `queue_rev6_queue1c_2026-12-12.log:49`
   → exit 1 (`No module named hornlab_search.__main__`); `queue_rev6_combined_fix_2026-12-14.log:1` with `.cli` → **exit 0**.
2. **Queue no-op relaunch as success:** `queue_rev6_bo_arm1_smoke_2026-12-13.log:4` (exit 2 → nothing dispatched) and
   `queue_rev6_s3_smoke_2026-12-13.log:2,4` (exit 1 → no-op).
3. **`g4_v2p_wall_seed`:** exit 1 at 1250 s / 27 evals / best J **0.6849**, then frozen as "done" (`rev6_queue1c…log:45,48`).
4. **`e_v2_compact`:** exit 0, 4 rows, best J 1.4212 — checkpoint A.9 **REFUSED (no frozen delta)**.
5. **`bo_arm1_smoke` 2026-12-14:** exit 0 with zero search rows (`done_zero_eval`).

## 6. Zero-eval, refusal, repeats, cache (month)

- **357 `done_zero_eval`** of 1301 exit-0 jobs (27 %); M0 contributes 80, M3 159. Aux gates/reports plus solver-kind
  jobs on nights without rows telemetry.
- **Exit histogram (month):** 75→211, 0→1301, 1→100, 3→16, 124→8, 2→6, −1→2, 4→1, 6→1, blank→68.
- **Refusal rate at job level: NOT MEASURED** — no refusals counter in `summary.jsonl`; observed `s3_smoke_v1d` "speaker_failed 3 of 4 attempts" and the watchdog `refusal_max: 0.60`.
- **Repeats:** 36 + new M0 ids appear in >1 night; 21 changed nonzero→zero exit (19 from §5 plus the 2 `prep_hl_*`).
- **Cache hits:** 62 of 598 14-day run.json jobs have `total_gpu_seconds == 0` (e.g. `20261214T063601Z-screen-83b258`).

## 7. Throughput (month)

- **Admissible rows 18 011** (`valid_rows` summed: M0 9 731, M1 3 754, M2 1 355, M3 3 171). Coverage is only **761 of
  1772** rows (rev6-era onward carries `rows_window`; earlier nights `evals_ndjson` only) ⇒ 24.6 rows/calendar hour,
   **149 per GPU-hour**.
- **Unique solves/hour: NOT MEASURED** — no design-hash index in queue telemetry; `valid_rows` counts rows written.
- **Verified improvement: NOT MEASURED.** Proxy: "improved on the seed" lines = **625 / 823 = 75.9 %** (`runs/nights/*/*.log`).

## 8. Live queue/gate state at cutoff (13:26:02Z)

| item | state | evidence |
|---|---|---|
| GPU lock | **HELD, pid 2980**, `search --budget 80 --mode screen --resume runs/20261211T160728Z-screen-b0a825`, `start_time 2026-12-14T08:22:25` ET = 13:22:25Z | `runs/.gpu.lock` |
| S3 | **UNSIGNED, smoke FAILING**: exit **4** 08:15:42 ET (13:15:42Z); `INFRASTRUCTURE ABORT`, `ConnectionResetError(10054)` | `queue_rev6_s3_smoke_2026-12-14.log:2-3` |
| BO | `rev6_bo_arm1_smoke_2026-12-14` exit 0, 2 solved / 1 skipped | log `:3` (REPORTED) |
| Queue 2 | **never launched** — yaml exists, no log, no run dir | absence, VERIFIED |
| g4 / e_v2_compact | **STOP** (delta 0.11) / job exit 0 but **REFUSED** | REPORTED |

Never dispatched: 9 night files with no log and no run dir (`rev6_queue2_2026-12-12`, `rev6_hf_hybrid_2026-12-12`,
`rev6_hybrid_screen_2026-12-12`, `campaign_home_2026-12-11_r4`, `ds_parent_baselines{,_sweep}_2026-11-29`,
`favl_c500_continue_2026-11-25`, `home_next_2026-12-09`, `refill_home_2026-12-11`).

## 9. Wasted effort (GPU consumed, no admissible row)

| job | wall | GPU | why no row |
|---|---:|---:|---|
| `home18_b b_biradial_s9012` (M0) | — | 1.47 h (5 292 s) | exit 75, no rows |
| `cd_rrect c_rrect_100w_rc2` (M0) | — | 1.23 h (4 434 s) | exit 1, no rows |
| `ab4fb9` warm run (M0, counted once) | — | 0.51 h (1 846 s) | exit 75, no rows |
| `g4_v2p_wall_seed` (M3) | 20.8 min | ~0.3 h (INFERRED) | exit 1, never resumed |
| `s3_smoke_v1d` (M3) | 40.4 min | 0.04 h | exit 4, infra abort |
| 14 argv-defect jobs (M3) | 4 s each | 0 | wrong argv / `rev6_installed.py:109` |

**Month waste ≈ 3.6 GPU-h (3.0 % of 121.21 h)** vs the 14-day report's 0.34 h — the increase is entirely M0's three
abandoned runs. Still small, but no longer negligible, and it reverses the 14-day "waste is not GPU burn" conclusion.

## 10. Reconciliation

- 1772 rows = **1704 dispatched** (M0 620, M1 238, M2 403, M3 443) **+ 68 planned-only** (6 `skipped_silent`,
  62 `stopped` at plan). Dispatched without `exit`: 2 `censored_live` (`campaign_home_2026-12-11_p1/n420_2964_fit_c1`,
  `cd_bo_cohort_2026-11-25/lcl_beak_cohort`), 2 `stopped` (`rev6_hf16k_diag/roll_v3_hf16k_diag`,
  `rev6_roll_cma32b/roll_v2_cma32`). 1 `gated` = `q1c_wait_gpu`.
- Roots read: `runs/nights`, `runs/overnight`, `runs/.gpu.lock`, `C:\Users\hunte\Hrns\hornlab-runtime-rev6c\runs`;
  **no root was unreadable**. Blind spots: nights with a run dir but **no queue log** are invisible (`rd2_fav010_2026-11-30`,
  `b1_mesh_2026-11-18`, `night31_2026-11-17`, `klangfilm_hv_2026-11-16`, `throat_hv_2026-11-18`, `radial_wide_25x2_2026-11-15`).
