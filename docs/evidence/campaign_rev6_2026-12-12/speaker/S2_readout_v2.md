# S2 speaker score v2 — owner delay rule (2026-12-11)

Generated 2026-12-12 01:49 UTC with `score_id=speaker_l_spk_v2`. Scored **50 solved stored cases** (1 unscorable).  The superseded v1 readout is `S2_readout.md`; its numbers are untouched and are marked as v1.  The v1 widened-delay diagnostic is `delay_sensitivity.md` (diagnostic only).

**Rule.** At each fc the horn delay is the on-axis in-phase cycle nearest the group delay fitted on `arg(W)-arg(H)` over the installed samples in 600-1600 Hz. No delay search: 5 fc × 3 slopes = 15 points. Polarity is the pinned LR rule (LR2 -1, LR4/LR8 +1). The free-delay sweep (-2..+2 ms, 0.05 ms) is reported per selected point as a **diagnostic only** and never enters selection or `L_spk`.

Reproduce with:

```powershell
.venv\Scripts\python.exe docs\evidence\campaign_rev6_2026-12-12\speaker\run_readout_v2.py
```

- **EPW provenance.** `home_next_2026-12-09_epw8` records `elements_per_wavelength: 6.0` although its horn mesh is the EPW8 mesh (`horn_epw: 8.0`, byte-identical to the campaign case of the same design hash).  `installed_epw` now reports the authoritative `horn_epw`; `installed_epw_recorded` carries the stale raw value and `installed_epw_note` records the disagreement.  The cohort split has always been directory-based, so no aggregate ever mixed mesh policies.

Unscorable cases:

- `system_runs/campaign_home_2026-12-11_epw8/cases/bc883f25e3f6__12in` (EPW8): C:\Users\hunte\Hrns\hornlab-search\runs\20261030T064105Z-screen-1206a5\designs\bc883f25e3f6\response.npz: standalone observation distance 2.0 m differs from the installed case's 10.0 m; the levels are not one shared frame

Counts: EPW6 22, EPW8 27, repeat 1 (excluded from the cohort statistics), other 0. Of the scored cases, 43 have a v1 reference JSON; the rest landed after the v1 freeze.

## Owner 800 Hz verification (observations, not targets)

| case | owner expectation | rule at 800 Hz | sample Hz | n | difference | selected fc/tau |
|---|---:|---:|---:|---:|---:|---|
| FAV-001__12in | +0.55 | +0.566 | 800.00 | 0 | +0.016 | 900/LR2/+0.58 |
| LEAD-420__12in | +0.55 | +0.552 | 800.00 | 0 | +0.002 | 800/LR2/+0.55 |
| 7b8c0a55d1f3__12in | +0.55 | +0.537 | 800.00 | 0 | -0.013 | 800/LR2/+0.54 |
| HOME-B__10in | +0.55 | +0.539 | 800.00 | 0 | -0.011 | 800/LR2/+0.54 |
| FAV-010__12in | +0.97 | +0.974 | 800.00 | 0 | +0.004 | 800/LR2/+0.97 |

The stored 51-point library grid has a sample at 800.00 Hz exactly (900 -> 897.97), so the rule uses 800.00 here. The owner's 800.62/898.55 parenthetical is a different installed grid; the choice and diagnostics record the sample actually used. The selected fc can differ from 800 because the v2 score is a 15-point minimum, not the 800 Hz observation point.

## Changed vs v1

- fc changed in **6/43** cases with a v1 reference; slope changed in **18/43**. 7 scored cases have no v1 reference (new queue solves).
- fc changes: FAV-001__10in 800→900, FAV-001__12in 800→900, FAV-004__10in 800→900, FAV-004__12in 800→900, FAV-005__10in 800→900, FAV-005__12in 800→900.
- Slope changes: 0523bad3409d__12in LR4→LR2, LEAD-500__12in__pose_x0_y50 LR4→LR2, LEAD-500__12in__pose_x50_y50 LR4→LR2, W1-3__12in LR4→LR2, FAV-002__10in LR4→LR2, FAV-002__12in LR4→LR2, FAV-005__10in LR4→LR2, FAV-005__12in LR4→LR2, FAV-006__10in LR4→LR2, FAV-006__12in LR4→LR2, FAV-007__10in LR8→LR2, FAV-007__12in LR8→LR2, FAV-008__10in LR4→LR2, FAV-008__12in LR4→LR2, FAV-009__12in LR4→LR2, FAV-010__10in LR4→LR2, FAV-010__12in LR4→LR2, FAV-011__12in LR4→LR2.

## Aggregates, v1 → v2 (cohorts separate; repeat excluded)

| cohort | metric | v1 | v2 |
|---|---|---|---|
| EPW6 | Δ(900−800) median / mean | +0.136 / +0.124 | +0.021 / +0.057 |
| EPW6 | 800 wins / n | 18/22 | 12/22 |
| EPW6 | Δ(12−10) median / mean | +0.143 / +0.168 | +0.110 / +0.112 |
| EPW6 | 12 in better / n | 1/11 | 1/11 |
| EPW8 | Δ(900−800) median / mean | +0.348 / +0.348 | +0.112 / +0.122 |
| EPW8 | 800 wins / n | 20/20 | 26/27 |
| EPW8 | Δ(12−10) median / mean | +0.186 / +0.174 | +0.131 / +0.121 |
| EPW8 | 12 in better / n | 0/4 | 0/4 |

The v1 EPW8 column includes the 15 frozen cases plus the 5 v1 post-freeze cases (20 with a v1 reference); the frozen-15 v1 readout had Δ(900−800) median +0.357 and 15/15 800 wins.  The v2 EPW8 cohort also includes the queue cases added after the v1 freeze.  The v1 SYS-18 counts are 10 FAIL / 27 SCREEN_ONLY across the 37 independent frozen cases; this table splits the same statuses by cohort and adds the v1 post-freeze rows.
- Reading: 800 still wins the fixed-fc comparison in both cohorts, but the v2 margin shrinks (EPW6 18/22 → 12/22, median +0.136 → +0.021; EPW8 20/20 → 26/27, median +0.348 → +0.112).  The 12-inch penalty survives (median +0.143 → +0.110 EPW6, +0.186 → +0.131 EPW8; 12 in better 1/11 and 0/4).

## Top 5 by L_spk (per cohort)

| cohort | rank | case | horn | box | L_spk | fc/slope/tau | best free delay (diagnostic) | SYS-18 |
|---|---:|---|---|---|---:|---|---|---|
| EPW6 | 1 | FAV-009__10in | FAV-009 | 10in | 2.200 | 800/LR2/+0.40 | +0.15 ms (penalty +0.583) | SCREEN_ONLY |
| EPW6 | 2 | FAV-009__12in | FAV-009 | 12in | 2.243 | 800/LR2/+0.37 | +0.10 ms (penalty +0.474) | FAIL |
| EPW6 | 3 | FAV-011__10in | FAV-011 | 10in | 2.691 | 800/LR2/+0.42 | +0.15 ms (penalty +0.618) | SCREEN_ONLY |
| EPW6 | 4 | FAV-001__10in | FAV-001 | 10in | 2.731 | 900/LR2/+0.60 | +0.30 ms (penalty +0.741) | FAIL |
| EPW6 | 5 | FAV-011__12in | FAV-011 | 12in | 2.801 | 800/LR2/+0.39 | +0.10 ms (penalty +0.477) | FAIL |
| EPW8 | 1 | HOME-A__10in | HOME-A | 10in | 2.723 | 800/LR2/+0.54 | +0.30 ms (penalty +0.499) | FAIL |
| EPW8 | 2 | ffef21b39989__12in | ffef21b39989 | 12in | 2.730 | 800/LR2/+0.45 | +0.75 ms (penalty +0.528) | FAIL |
| EPW8 | 3 | a6b3a35c9367__12in | a6b3a35c9367 | 12in | 2.739 | 800/LR2/+0.42 | +0.10 ms (penalty +0.538) | FAIL |
| EPW8 | 4 | d18619ed243c__12in | d18619ed243c | 12in | 2.769 | 800/LR2/+0.49 | +0.85 ms (penalty +0.439) | FAIL |
| EPW8 | 5 | HOME-B__10in | HOME-B | 10in | 2.777 | 800/LR2/+0.54 | +0.25 ms (penalty +0.568) | FAIL |

## SYS-18 null counts at the selected points

| cohort | v1 FAIL / SCREEN_ONLY / PASS | v2 FAIL / SCREEN_ONLY / PASS |
|---|---|---|
| EPW6 | 3 / 19 / 0 | 17 / 5 / 0 |
| EPW8 | 7 / 13 / 0 | 25 / 2 / 0 |

v1 counts use the v1-reference subset (43 cases); v2 counts use all scored cases in the cohort, including the queue additions.
- v2 FAIL cases: FAV-001__10in, FAV-001__12in, FAV-002__10in, FAV-002__12in, FAV-003__10in, FAV-003__12in, FAV-004__10in, FAV-004__12in, FAV-005__10in, FAV-005__12in, FAV-006__10in, FAV-006__12in, FAV-007__10in, FAV-008__12in, FAV-009__12in, FAV-010__12in, FAV-011__12in, 0523bad3409d__12in, 05fe12484ab9__12in, 4086770a3c43__12in, 5f97d52b0b2d__12in, 7b8c0a55d1f3__12in, 8cebebf89fe7__12in, a6b3a35c9367__12in, c0c68e441525__12in, d18619ed243c__12in, ffef21b39989__12in, LEAD-420__10in, LEAD-420__12in, LEAD-500__10in, LEAD-500__12in, LEAD-500__12in__pose_x0_y50, LEAD-500__12in__pose_x100_y0, LEAD-500__12in__pose_x25_y0, LEAD-500__12in__pose_x50_y0, LEAD-500__12in__pose_x50_y50, W1-2__12in, W1-3__12in, HOME-A__10in, HOME-A__12in, HOME-B__10in, HOME-B__12in.
- The v2 rule **increases** the SYS-18 FAIL count vs v1 (EPW6 3→17, EPW8 7→25): the on-axis in-phase delay is not a vertical/oblique-null-avoiding alignment.  The free-delay diagnostic is the lower-L_spk alternative (penalty 0.11–0.76 in the top-5 table and each case JSON), but it is diagnostic only and is not selected.  This is the main reason the v2 score must not be read as a null-free speaker.

## Pose-variant ordering (LEAD-500__12in)

| case | v1 L_spk | v2 L_spk | Δ vs v2 base | v2 fc/slope/tau |
|---|---:|---:|---:|---|
| LEAD-500__12in | 2.623 | 2.995 | +0.000 | 800/LR2/+0.53 |
| LEAD-500__12in__pose_x25_y0 | 2.623 | 2.995 | +0.000 | 800/LR2/+0.53 |
| LEAD-500__12in__pose_x50_y0 | 2.623 | 2.998 | +0.003 | 800/LR2/+0.53 |
| LEAD-500__12in__pose_x100_y0 | 2.639 | 3.012 | +0.016 | 800/LR2/+0.53 |
| LEAD-500__12in__pose_x0_y50 | 2.802 | 3.100 | +0.105 | 800/LR2/+0.53 |
| LEAD-500__12in__pose_x50_y50 | 2.831 | 3.112 | +0.116 | 800/LR2/+0.53 |

- v1 order: LEAD-500__12in__pose_x25_y0 > LEAD-500__12in > LEAD-500__12in__pose_x50_y0 > LEAD-500__12in__pose_x100_y0 > LEAD-500__12in__pose_x0_y50 > LEAD-500__12in__pose_x50_y50. v2 order: LEAD-500__12in > LEAD-500__12in__pose_x25_y0 > LEAD-500__12in__pose_x50_y0 > LEAD-500__12in__pose_x100_y0 > LEAD-500__12in__pose_x0_y50 > LEAD-500__12in__pose_x50_y50. Order changed: yes. The only change is the base/x25 tie order; the substantive order is unchanged: forward-only offsets are neutral, the y=50 poses are worst. v2 compresses the y=50 penalty (0.105/0.116 vs v1 0.179/0.208) but does not remove it.

## Spearman(F, L_spk) on distinct horns

| cohort | n | v1 rho (p) | v2 rho (p) |
|---|---:|---|---|
| EPW6 | 11 | -0.01 (p 0.98) | +0.01 (p 0.98) |
| EPW8 | 17 | -0.52 (p 0.13) | +0.02 (p 0.93) |

- Reading: the v2 rule does not rescue F as a predictor: EPW6 +0.01 (p 0.98, n=11), EPW8 +0.02 (p 0.93, n=17). The v1 EPW8 rho here uses the 10 horns that have a v1 reference (the v2 EPW8 cohort adds new queue designs); the frozen-5 EPW8 v1 rho was −0.90 (p 0.04) in the v1 readout.

## Kappa diagnostic (v2; frozen KAPPA untouched)

- The 15 EPW8 calibration cases: v2 IQR(L_spk) = **0.084492**, IQR(F) = 0.150346, kappa = **0.280991**; frozen v1 kappa = 0.280991 (v1 IQR(L) = 0.084492); ratio v2/v1 = **1.0000**. `speaker_fitness.py` is the owner's file and still declares the v1 score id and cache; it was not edited. A re-freeze is the owner's decision.

## Best free delay (diagnostic only, never selected)

- 49 cases: penalty of the selected v2 point vs the free-delay minimum min +0.112, median +0.528, max +0.760 L_spk; free minimum at the ±2 ms sweep edge in 0.  The per-case delay and L_spk are in `cases_v2/*.json` and the table above.  The v1 widened-grid diagnostic (`delay_sensitivity.md`) is a different, older sweep and is not a v2 selection criterion.

## Per-case results

| case | cohort | EPW | L_spk | fc/slope/tau | best free delay | SYS-18 | v1 ref |
|---|---|---|---:|---|---:|---|---|
| FAV-009__10in | EPW6 | 6.0 | 2.200 | 800/LR2/+0.40 | +0.15 | SCREEN_ONLY | yes |
| FAV-009__12in | EPW6 | 6.0 | 2.243 | 800/LR2/+0.37 | +0.10 | FAIL | yes |
| FAV-011__10in | EPW6 | 6.0 | 2.691 | 800/LR2/+0.42 | +0.15 | SCREEN_ONLY | yes |
| FAV-001__10in | EPW6 | 6.0 | 2.731 | 900/LR2/+0.60 | +0.30 | FAIL | yes |
| FAV-011__12in | EPW6 | 6.0 | 2.801 | 800/LR2/+0.39 | +0.10 | FAIL | yes |
| FAV-001__12in | EPW6 | 6.0 | 2.921 | 900/LR2/+0.58 | +0.90 | FAIL | yes |
| FAV-003__10in | EPW6 | 6.0 | 2.957 | 800/LR2/+0.55 | +0.25 | FAIL | yes |
| FAV-003__12in | EPW6 | 6.0 | 2.997 | 800/LR2/+0.52 | +0.20 | FAIL | yes |
| FAV-002__10in | EPW6 | 6.0 | 3.120 | 900/LR2/+0.60 | +0.90 | FAIL | yes |
| FAV-005__10in | EPW6 | 6.0 | 3.165 | 900/LR2/+0.65 | +0.95 | FAIL | yes |
| FAV-002__12in | EPW6 | 6.0 | 3.224 | 900/LR2/+0.58 | +0.90 | FAIL | yes |
| FAV-005__12in | EPW6 | 6.0 | 3.274 | 900/LR2/+0.62 | +0.95 | FAIL | yes |
| FAV-004__10in | EPW6 | 6.0 | 3.284 | 900/LR2/+0.61 | +0.90 | FAIL | yes |
| FAV-004__12in | EPW6 | 6.0 | 3.422 | 900/LR2/+0.59 | +0.90 | FAIL | yes |
| FAV-006__10in | EPW6 | 6.0 | 3.427 | 800/LR2/+0.53 | +0.85 | FAIL | yes |
| FAV-006__12in | EPW6 | 6.0 | 3.561 | 800/LR2/+0.52 | +0.85 | FAIL | yes |
| FAV-007__12in | EPW6 | 6.0 | 4.010 | 900/LR2/+0.71 | +1.00 | SCREEN_ONLY | yes |
| FAV-007__10in | EPW6 | 6.0 | 4.032 | 900/LR2/+0.73 | +0.50 | FAIL | yes |
| FAV-008__10in | EPW6 | 6.0 | 4.057 | 800/LR2/+0.94 | +1.30 | SCREEN_ONLY | yes |
| FAV-010__10in | EPW6 | 6.0 | 4.152 | 800/LR2/+1.00 | +1.35 | SCREEN_ONLY | yes |
| FAV-008__12in | EPW6 | 6.0 | 4.274 | 800/LR2/+0.91 | +1.30 | FAIL | yes |
| FAV-010__12in | EPW6 | 6.0 | 4.324 | 800/LR2/+0.97 | +1.35 | FAIL | yes |
| HOME-A__10in | EPW8 | 8.0 (rec 6.0) | 2.723 | 800/LR2/+0.54 | +0.30 | FAIL | yes |
| ffef21b39989__12in | EPW8 | 8.0 | 2.730 | 800/LR2/+0.45 | +0.75 | FAIL | no |
| a6b3a35c9367__12in | EPW8 | 8.0 | 2.739 | 800/LR2/+0.42 | +0.10 | FAIL | no |
| d18619ed243c__12in | EPW8 | 8.0 | 2.769 | 800/LR2/+0.49 | +0.85 | FAIL | no |
| HOME-B__10in | EPW8 | 8.0 (rec 6.0) | 2.777 | 800/LR2/+0.54 | +0.25 | FAIL | yes |
| LEAD-420__10in | EPW8 | 8.0 | 2.810 | 800/LR2/+0.58 | +0.30 | FAIL | yes |
| c0c68e441525__12in | EPW8 | 8.0 | 2.817 | 800/LR2/+0.53 | +0.85 | FAIL | no |
| W1-2__12in | EPW8 | 8.0 | 2.843 | 800/LR2/+0.52 | +0.85 | FAIL | yes |
| 5f97d52b0b2d__12in | EPW8 | 8.0 | 2.850 | 800/LR2/+0.52 | +0.85 | FAIL | yes |
| HOME-A__12in | EPW8 | 8.0 (rec 6.0) | 2.861 | 800/LR2/+0.52 | +0.85 | FAIL | yes |
| LEAD-500__10in | EPW8 | 8.0 | 2.861 | 800/LR2/+0.56 | +0.30 | FAIL | yes |
| LEAD-420__12in | EPW8 | 8.0 | 2.893 | 800/LR2/+0.55 | +0.90 | FAIL | yes |
| HOME-B__12in | EPW8 | 8.0 (rec 6.0) | 2.904 | 800/LR2/+0.52 | +0.85 | FAIL | yes |
| 7b8c0a55d1f3__12in | EPW8 | 8.0 | 2.923 | 800/LR2/+0.54 | +0.85 | FAIL | yes |
| 8cebebf89fe7__12in | EPW8 | 8.0 | 2.927 | 800/LR2/+0.54 | +0.85 | FAIL | yes |
| 4086770a3c43__12in | EPW8 | 8.0 | 2.928 | 800/LR2/+0.53 | +0.85 | FAIL | yes |
| 05fe12484ab9__12in | EPW8 | 8.0 | 2.972 | 800/LR2/+0.47 | +0.80 | FAIL | no |
| W1-3__12in | EPW8 | 8.0 | 2.994 | 800/LR2/+0.57 | +0.90 | FAIL | yes |
| LEAD-500__12in | EPW8 | 8.0 | 2.995 | 800/LR2/+0.53 | +0.85 | FAIL | yes |
| LEAD-500__12in__pose_x25_y0 | EPW8 | 8.0 | 2.995 | 800/LR2/+0.53 | +0.85 | FAIL | yes |
| LEAD-500__12in__pose_x50_y0 | EPW8 | 8.0 | 2.998 | 800/LR2/+0.53 | +0.85 | FAIL | yes |
| LEAD-500__12in__pose_x100_y0 | EPW8 | 8.0 | 3.012 | 800/LR2/+0.53 | +0.85 | FAIL | yes |
| LEAD-500__12in__pose_x0_y50 | EPW8 | 8.0 | 3.100 | 800/LR2/+0.53 | +0.85 | FAIL | yes |
| LEAD-500__12in__pose_x50_y50 | EPW8 | 8.0 | 3.112 | 800/LR2/+0.53 | +0.85 | FAIL | yes |
| 0523bad3409d__12in | EPW8 | 8.0 | 3.165 | 800/LR2/+0.62 | +0.95 | FAIL | yes |
| 9398657f75fe__12in | EPW8 | 8.0 | 3.557 | 800/LR2/+0.36 | +1.45 | SCREEN_ONLY | no |
| e3225da2241d__12in | EPW8 | 8.0 | 4.128 | 1000/LR2/+0.68 | +0.45 | SCREEN_ONLY | no |
| LEAD-500__12in | REPEAT | 8.0 | 2.995 | 800/LR2/+0.53 | +0.85 | FAIL | yes |
