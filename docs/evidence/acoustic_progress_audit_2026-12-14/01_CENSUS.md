# 01 — Census, time boundaries and compute accounting

Audit: HornFab acoustic progress and prototype readiness.
Owner scope change 2026-12-14: the primary window is the **last month of solves**, 2026-11-14T00:00Z →
cutoff 2026-12-14T13:26:02Z (08:26:02 ET). The original 14-day window (2026-11-30 → cutoff) is kept as
two sub-bins (`w1` Nov30–Dec06, `w2` Dec07–cutoff) so the 14-day question is still answered separately.

Snapshot: `HEAD 080be154149b8df7e2dfcd45978aff7a1ed75d7f`, branch `task/rev55-sci-2026-12-11`, dirty
worktree; cutoff **2026-12-14T13:26:02Z**. All tags: **VERIFIED** (reproduced artifact),
**REPORTED** (not replayed), **INFERRED**, **PROPOSED**, **REFUSED**, **NOT TESTED**.

## 1. Roots and omissions

| root | state | note |
|---|---|---|
| `runs/` (top-level + nested `run.json`) | VERIFIED, 2 256 run dirs | all created 2026-10-13 → cutoff |
| `runs/nights/`, `runs/overnight/` | VERIFIED via queue ledger | 193 queue nights in the month |
| `dataset/index.jsonl` | VERIFIED, **LIVE** | 59 895 rows at read, 29 past cutoff → filtered to 59 866 |
| `dataset_cpu/index.jsonl` | VERIFIED | 1 887 rows, 2026-11-12 → 2026-11-18 only |
| `system_runs/` | VERIFIED | 17 top-level trees; installed campaign `campaign_home_2026-12-11_epw8` |
| `runs/20261211T160728Z-screen-b0a825` | finished after audit | released `runs/.gpu.lock` at 08:56:46 ET (13:56Z), best 1.9711; after the cutoff |
| `hornlab-runtime-rev6c/runs` | REPORTED by queue lane | read-only runtime root, no separate copy found |

Omissions: no network sync; no GPU; no writes outside this evidence folder. `runs/explorer` and
`cache/speaker_cases` were inspected only through existing indices/telemetry, not re-indexed.

## 2. Run ledger (all runs, bucketed by creation day)

Source: `data/run_ledger.csv` (one row per run dir; `created_utc` or first-row fallback), summary
`data/census_month.csv`. `compute_h` = Σ `solve_seconds_sum` (seconds reported by each run, includes
mesh + solve + postprocess, **not** GPU-only time).

| bin | runs | rows | ok | not_ok | cached | compute_h | runs with 0 ok | peak VRAM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| pre 2026-11-14 | 738 | 55 955 | 47 221 | 8 734 | 6 176 | 227.39 | 41 | 7 510 MB |
| **m1 11-14…11-24** | 673 | 30 243 | 26 727 | 3 516 | 817 | **210.45** | 14 | 3 982 MB |
| **m2 11-25…11-29** | 151 | 4 595 | 4 071 | 524 | 13 | **33.09** | 2 | 2 766 MB |
| **w1 11-30…12-06** | 380 | 1 536 | 1 429 | 107 | 22 | **17.41** | 14 | 5 128 MB |
| **w2 12-07…cutoff** | 314 | 5 404 | 5 189 | 215 | 306 | **55.46** | 1 | 3 440 MB |
| **month total** | **1 518** | **41 778** | **37 416** | **4 362** | **1 158** | **316.41** | **31** | 5 128 MB |

VERIFIED from `data/census_month.csv` (script `analysis/census_month.py`, exit 0).

### Unique-solve reconciliation (no double counting)

| ledger | rows | unique design hashes | window |
|---|---:|---:|---|
| `runs/*/search.ndjson` via run ledger | 97 733 all / 41 778 month | not deduped across runs | run-local rows |
| `dataset/index.jsonl` (unique solve registry) | **59 866 ≤ cutoff** / **29 073 month** | **57 807** / **28 501** | unique solves |
| `data/w1_replay_all.json` (verify-tier responses) | 455 | **384** | stratified verify pool |

VERIFIED. The run ledger deliberately counts repeated rows (resumes, verify replays, re-scores); the
dataset index and the replay pool are the deduped denominators. Month `ok` fraction is 89.6 % vs
89.0 % in the two ledgers (37 416/41 778 vs 25 875/29 073), which is the cross-check that the two
censuses agree.

## 3. GPU accounting (queue-dispatched work)

Source: `data/queue_ledger.csv` + `data/queue_findings.md` (queue lane; 1 772 rows, 193 nights,
`stats.total_gpu_seconds` deduped per run dir). REPORTED by the lane; spot-checked rows are VERIFIED.

| bin | calendar h | queue-live h | GPU h | GPU % | live-idle h | no queue h |
|---|---:|---:|---:|---:|---:|---:|
| M0 Nov14–24 | 264.00 | 181.78 | **69.89** | 26.47 % | 20.85 | 82.22 |
| M1 Nov25–29 | 125.00 | 42.09 | 21.22 | 16.98 % | 7.02 | 82.91 |
| M2 Nov30–Dec06 | 168.00 | 20.36 | **8.36** | 4.98 % | 0.72 | 147.64 |
| M3 Dec07–cutoff | 176.43 | 107.33 | **21.73** | 12.31 % | 42.38 | 69.10 |
| **month** | **733.43** | **351.56** | **121.21** | **16.53 %** | **70.95** | **381.87** |
| DX Dec12–cutoff | 56.43 | 45.09 | 3.74 | 6.62 % | 37.75 | 11.34 |

Closure: 121.21 + 159.40 non-GPU job wall + 70.95 idle + 381.87 no-queue = 733.43 h ✔ (lane).

- **The month's most GPU-productive block was Nov 14–24**: 69.89 h = 57.7 % of all month GPU in 36 % of
  the calendar, at 26.5 % utilisation, producing 9 731 of 18 011 admissible rows. The last two weeks used
  far less GPU: 30.1 h (M2+M3), i.e. 25 % of the month's GPU hours.
- **M2 (Nov 30–Dec 06), the first 14-day sub-bin, was the least productive block**: 8.36 GPU-h,
  4.98 % utilisation, 147.6 h with no queue at all (Dec 4–7 gap). REPORTED.
- Month waste with no admissible row ≈ **3.6 GPU-h (3.0 %)** — M0's three abandoned runs (1.47 h
  `home18_b b_biradial`, 1.23 h `cd_rrect c_rrect_100w_rc2`, 0.51 h `ab4fb9`), `g4_v2p_wall_seed`
  (~0.3 h), `s3_smoke` (0.04 h), 14 argv-defect jobs (0 GPU). REPORTED.
- Independent cross-check: my run-ledger **compute_h = 316.4 h** over the month is 2.6× the queue-lane
  121.2 GPU-h, consistent with the run seconds including CPU meshing/postprocess and with ad-hoc
  (non-queue) GPU users. The two ledgers do not contradict; they measure different things.

## 4. Queue outcome ledger

REPORTED from `data/queue_ledger.csv` (month): 1 772 rows = 1 704 dispatched + 68 planned-only.
Outcomes: 678 `done_scored`, 277 `done_zero_eval`, 120 `failed`, 11 `stopped`, 6 `skipped_silent`,
2 `censored_live`, 1 `gated`. Exit histogram: 0→1 301, 75→211, 1→100, 3→16, 124→8, 2→6, −1→2,
4→1, 6→1, blank→68. **357 of 1 301 exit-0 jobs wrote zero rows (27 %)** — exit 0 is not acoustic success.

Spot-checks performed by the coordinator:

| check | evidence | result |
|---|---|---|
| S3 smoke, Dec 14 | `runs/nights/queue_s3_smoke_2026-12-14.log:4` says queue exit 1; ledger row `s3_smoke_v1d` says job exit **4**, 20 rows, best 3.08412, finish 13:15:42Z | **VERIFIED (two exit layers)** |
| BO arm1 smoke, Dec 14 | ledger `bo_arm1_smoke`: exit 0, `done_zero_eval`, 12:35:00Z; queue log line 3 | VERIFIED |
| ET vs UTC | `queue_bo_smoke_2026-12-14.log:1` 07:32:41 local vs ledger dispatch 12:32:41Z (+5 h) | VERIFIED |
| live lock | `runs/.gpu.lock` → pid 2980, `--resume …b0a825`, start 08:22:25 local = 13:22:25Z; released 08:56:46 local = 13:56:46Z when the run finished | VERIFIED |

## 5. Refusals, cache and repeats

- Replay refusal reasons (`data/unmatched_refusals.csv`): 3 `unsupported` (stored grid does not bracket
  8 kHz, all Oct-13 smoke OSSE), 1 `no_response`.
- Run-level refusals (month, `refusal_kinds` non-empty): 374 runs (m1 285, m2 47, w1 24, w2 18).
  These are run-level flags, not unique refused solves; the exact solve-level refusal counter is NOT
  MEASURED in queue telemetry.
- Cache: 1 158 cached rows in the month (m1 817, w2 306, w1 22, m2 13). w2 cache rate 5.7 % of rows.
- Repeats: 70 design hashes appear in more than one verify response; `data/tier_duplicates.csv` has the
  19 pairs whose screen and verify W1 differ (max |Δ| 0.123°). Score-side repeats (same design under a
  new brief/objective) are tracked in `data/parent_child_pairs.csv`; they are **not** new horns.

## 6. Data dictionary (deliverable files)

| file | grain | key columns |
|---|---|---|
| `data/run_ledger.csv` | one row per run dir | `run_id, path, created_utc, status, family, mode, budget, config_name, config_sha, seed, resumes, best_objective, best_design_hash, n_rows, n_ok, n_cached, refusal_kinds, solve_seconds_sum, peak_vram_mb_max, week, fitness, brief` |
| `data/census_month.csv/.json` | one row per calendar bin + month union | `bin, runs, rows, ok, not_ok, cached, solve_hours, gpu_hours_per_100_ok, calendar_hours, gpu_busy_fraction, status, families, modes` |
| `data/queue_ledger.csv` | one row per night job | `night, job_id, planned_order, dispatch_utc, finish_utc, exit_code, rows_seen, valid_rows, best_objective, stop_reason, outcome_class, notes` (+ `gpu_seconds` when the lane's follow-up lands) |
| `data/queue_findings.md` | narrative + method | per-bin GPU accounting, discrepancies |
| `data/w1_replay_all.csv/.json` | one row per stored verify response | `run, design_hash, fidelity, status, reason, h/v_mean, h/v_rms, worst_rms_deg, loading, dims_mm, profile_id, physical_key` |
| `data/response_ledger.csv` | one row per replayed response (455) | as above + `corridor_ok, within_4deg` |
| `data/cohort_designs.csv` | one row per unique design (384) | `cohort, created_utc, worst_rms_deg, both_ok, width_mm, recorded_f` |
| `data/cohort_metrics.csv` | one row per cohort | `n_designs, worst_min/median, frac_both_corridor, frac_within_4deg, width_median` |
| `data/parent_child_pairs.csv` | one row per run with a seed | `child_run, parent_run, link_type, seed_F/J, best_objective, delta_basis, delta_objective` |
| `data/physical_comparison.csv` | one row per named design | F, J, W1 means/RMS, DI, f_break, Re z at 900, dims |
| `data/verify_recall.csv/.json` | screen↔verify paired tier rows | `n_pairs, spearman, top3_overlap, gate4_flips` |
| `data/tier_duplicates.csv` | same design in two tiers | `base_worst, tier worst, delta_worst` |

## 7. Input manifest

Per-file SHA-256, size and role: `data/input_manifest.csv`; deliverable hashes:
`data/evidence_manifest.csv`. Producer versions, commands and exit codes: `data/commands.log` and
`05_REPRODUCTION_AND_LIMITATIONS.md`. The cutoff is the analysis boundary; historical run
directories are immutable, but the then-running `b0a825` files were hashed **at delivery**, after
the run finished; the GPU lock was released at 13:56:46Z and is therefore not a manifest row. Their
row counts quoted above are the values read during the audit, not a guarantee of the delivery-time
state.

## 8. Bottom line for this deliverable

VERIFIED: the month contains 1 518 run dirs, 29 073 dataset rows (28 501 unique design hashes,
25 875 ok), 384 unique verify-replayed designs and 121.2 queue GPU-hours. The compute was **front-loaded**: 58 % of the GPU
hours were spent Nov 14–24, while the two 14-day sub-bins together used 30.1 GPU-h and the Nov 30–Dec 06
bin ran at 5 % GPU utilisation. The archive is large enough to answer the acoustic question; the
constraint is not sample size but identity (fitness/objective/brief/source) and system scoring, handled
in `02` and `03`.
