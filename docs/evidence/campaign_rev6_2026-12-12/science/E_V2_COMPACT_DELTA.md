# E-V2 (compact): freeze the compact-lineage delta - Lane B spec

Lane B, 2026-12-12. Requested by Lane A (`CHECKPOINT_CL3` refused: "its delta must be frozen by
Lane B from E-V2 before the first checkpoint"). This note defines the experiment, the estimator and
the frozen value's provenance. **B does not invent the number**: the plan fixes the formula
(§ "minimum meaningful W1 change") and E-V2 supplies the compact SD.

Plan rule (HORNFAB...REV6 line ~790-792):

```
delta = max(0.10 deg, 2 * SD_sv)
SD_sv = screen-vs-verify standard deviation of worst-plane W1 on the lineage's product class
Home:  n = 4 hyb_ba, deltas -0.071..+0.056 -> SD ~ 0.055 deg -> delta_Home = 0.11 deg (frozen)
Compact: "comes from E-V2 at T0. Frozen in the ledger before T1 and never lowered afterwards."
```

and plan §6 line 131: "Smallest meaningful wobble change: 0.11 deg for Home; measure it for
Compact." No compact SD exists anywhere in the campaign tree yet (checked: no E-V2 result, no
compact verify run). So E-V2 must produce it.

## Experiment (4 designs, 4 GPU solves)

- **Run:** `runs/20261212T033943Z-screen-e1d1be` (CL-1, 200 valid, compact c12 brief
  `compact355_80x50_xo900_c12_v1`, 24-bin screen grid, all rows carry official W1).
- **Designs (top 4 distinct by F, the same rule as the Home measurement):**
  `11f1bdb1a69f`, `f712c7d598c7`, `0bd4e9795ca3`, `b8675f98dee6`.
- **Verify solve:** `hornlab-search verify --run <run> --designs 11f1bdb1a69f,f712c7d598c7,0bd4e9795ca3,b8675f98dee6`
  with the run's own config (no backend override), in the main checkout, `HORNLAB_GPU_LOCK=refuse`,
  after `gpu-clean`, one process, log to `docs/evidence/campaign_rev6_2026-12-12/queue/e_v2_compact.out`.
- **W1 on both sides:** screen W1 is already in the run's rows. Verify W1 is computed from each
  verify `response.npz` with the production `home_w1_fitness` (the same offline call used for the G1
  read-out), because the verify pass may not write the `w1_*` terms. Both use the same W1 policy
  (`816cb3e56efdf5dd`); the grids legitimately differ (that difference is part of screen->verify).

## Result (measured 2026-12-12, read by Lane B 2026-12-13)

Verify run: `rev6c/runs/20261212T033943Z-screen-e1d1be/verify` (`e_v2_compact`, exit 0, 4 rows,
29-frequency verify grid).

| design | screen W1 | verify W1 | d = verify - screen |
|---|---:|---:|---:|
| `11f1bdb1a69f` | 4.27482 | 4.24410 | **-0.0307** |
| `f712c7d598c7` | 4.30735 | 4.18474 | **-0.1226** |
| `0bd4e9795ca3` | 4.35229 | 4.23706 | **-0.1152** |
| `b8675f98dee6` | 4.33146 | 4.21382 | **-0.1176** |

mean d = -0.0965 deg, **SD_sv = 0.0440 deg**, 2 x SD = 0.0880 deg.

**Frozen: `delta_compact = 0.10 deg`** (the plan's 0.10 floor binds; 2*SD = 0.088 < 0.10). Recorded
here; compact lineages only; never lowered. It is not the Home 0.11. Two things not to over-read:
the verify solve reads systematically ~0.10 deg *lower* wobble than the screen solve on all four
designs (a fidelity bias, not a design change), and n = 4 puts roughly 35 % one-sigma uncertainty on
SD, exactly as the Home measurement did.

## Checkpoints run with the frozen delta (CPU, 2026-12-13)

`checkpoint.py <run> --compact --delta 0.10`:

| run | segments | delta_best | new W1 cells | refusal | decision |
|---|---:|---:|---:|---:|---|
| CL-1 `20261212T033943Z-screen-e1d1be` | 2 x 100 valid | 0.0514 | 1 | 0.99 % / 9.9 % | **CONTINUE** |
| CL-3 `20261212T060645Z-screen-54599b` | 2 x 100 valid | 0.0000 | 4 | 0 % / 0 % | **CONTINUE** |

Both CONTINUE on new W1 cells. That does not contradict section 4a's closure of CL-1 for *polling*:
A.9 answers "has this lineage somewhere to go", 4a rule 2 answers "should the same shape get more
solves". CL-1 stays closed for polishing under 4a; a compact lineage that wants more hours needs a
new feature, and CL-3's CONTINUE comes from four new cells, not from a better score.

## Estimator (fixed before the data were seen)

For each design i: `d_i = worst_rms_verify,i - worst_rms_screen,i`.
`SD_sv = sqrt(sum (d_i - mean(d))^2 / (n - 1))` with n = 4.
`delta_compact = max(0.10, 2 * SD_sv)`, reported to 2 decimals; the frozen value is the smallest
0.01 that is >= the computed value (never rounded down).

Expected range, stated in advance so the result is checkable: the Home measurement gave SD 0.055 deg
on 4 designs, so `2*SD` was 0.11 and the 0.10 floor did not bind. If the compact SD comes out below
0.05 the floor 0.10 binds and `delta_compact = 0.10`; if it comes out above 0.30 the estimate is
probably contaminated (a grid or mesher change, not solve noise) and the designs must be checked
before freezing - that is a finding, not a reason to lower the value.

## What B will do with the result

1. Record `delta_compact`, `SD_sv`, the four `d_i`, the verify run dir and the W1 both sides in this
   file and in `STATUS_B.md`, then run the two refused A.9 checkpoints:
   `checkpoint.py --run <cl1 run> --delta <frozen>` and `--run <cl3 run> --delta <frozen>` (CPU).
2. The frozen value applies to compact lineages only, is never lowered, and is not the Home 0.11.

## Cost and priority

Four compact verify solves; at the measured 18.5 s/candidate screen cost and a typical verify
multiplier this is well under 15 GPU minutes. It does not compete with Queue 2: it can run at the
next free boundary, and it blocks only the two A.9 checkpoint decisions, not the queue.

## Not claimed here

- This is not a new acceptance limit. It is the plan's own minimum-meaningful-change estimator, run
  on the compact class because the plan leaves its value to this measurement.
- No statement about whether CL-1/CL-3 pass. That is the checkpoint's decision, computed after the
  delta is frozen.
