> **Superseded by the owner's 2026-12-11 amendment to plan §3.2–3.3.** The delay search below
> (nominal 0.0, ±0.25 ms, 45 points) is **v1**; the current rule derives the horn delay from
> the two drivers' unfiltered on-axis phase difference (no delay search, 15 points) and
> produces `speaker_l_spk_v2`. Current results: [`S2_readout_v2.md`](S2_readout_v2.md). The v1
> numbers below are kept unchanged as the historical record; `delay_sensitivity.md` is the v1
> widened-grid diagnostic.

# S2 speaker score — the frozen 38 stored installed solves

Score id `speaker_l_spk_v1`. CPU only; every number is re-scored from the stored complex fields, never re-solved.

Generated 2026-12-12 00:45 UTC against the live checkout; the campaign queue kept storing solves during this run, so the post-freeze section below is a snapshot, not a closed list.

`L_spk = 2.49·NBD_ON + 2.99·NBD_PIR + 2.32·R_PIR` over 300–8000 Hz, lower is better. It is a **band-limited adaptation of Olive's terms, not a published preference rating**, and it is not complete system merit. `L_spk_inst` repeats the identical terms over 300–4000 Hz (installed data only, no standalone splice). `F` is the unmodified horn-only `home_w1_v1` value, reported beside the score, never inside it.

Cohorts are never compared across mesh policy: **EPW6** = `two_way_library` (horn mesh elements-per-wavelength 6); **EPW8** = `campaign_home_2026-12-11_epw8` and `home_next_2026-12-09_epw8` (EPW8 horn mesh, library EPW6 cabinet surface). `sys_block_2026-12-11/repeat` is the 38th stored solve and is the **same** (horn, box, mesh policy) as `campaign_home` LEAD-500__12in: a repeat/stability check, never an independent speaker.

Resolved: **38/38** frozen cases scored, **0 unresolved**. Post-freeze solves observed while this ran: **5** (0523bad3409d__12in, 4086770a3c43__12in, 5f97d52b0b2d__12in, 7b8c0a55d1f3__12in, 8cebebf89fe7__12in), reported separately and excluded from every comparison below.

Known limitations in every row: the installed solve stops at 4031.747 Hz, so the >4 kHz curves come from the standalone horn response of the same design hash (screen/verify tier, often a different mesh policy and a smaller balloon) spliced as curves with a constant on-axis level match; that band has 1–5 samples per half-octave depending on the tier, so its NBD is under-sampled. The port channel is excluded above 300 Hz. The stored drive is per unit normal acceleration (declared `normal_velocity_mps` per the pinned contract; no acceleration→velocity tilt is applied). **The delay grid is the dominant truncation:** 36/38 selected points sit on the ±0.25 ms edge (-0.25 ms: 6, +0.00 ms: 2, +0.25 ms: 30), so the chosen delay is not a resolved alignment and the true optimum is probably outside the pinned grid. Angle/wobble, loading and size are per horn (identical for both boxes); they are in the horn-facts table and in every case JSON.

## Scores, EPW6 (22 cases)

| case | horn | box | L_spk | L_spk_inst | fc | slope | delay | runner Δ | F | dip ±10/±40 |
|---|---|---|---:|---:|---:|---|---:|---:|---:|---|
| FAV-009__10in | FAV-009 | 10in | 1.874 | 1.948 | 800 | LR2 | +0.25 | 0.060 | 2.273 | FAIL 14.1 |
| FAV-009__12in | FAV-009 | 12in | 1.945 | 1.947 | 800 | LR4 | +0.00 | 0.120 | 2.273 | SCREEN_ONLY |
| FAV-001__10in | FAV-001 | 10in | 1.967 | 1.600 | 800 | LR2 | +0.25 | 0.147 | 3.532 | SCREEN_ONLY |
| FAV-001__12in | FAV-001 | 12in | 2.255 | 1.658 | 800 | LR2 | +0.25 | 0.160 | 3.532 | SCREEN_ONLY |
| FAV-011__10in | FAV-011 | 10in | 2.301 | 1.934 | 800 | LR2 | +0.25 | 0.301 | 2.197 | FAIL 11.5 |
| FAV-003__10in | FAV-003 | 10in | 2.333 | 1.614 | 800 | LR2 | +0.25 | 0.163 | 9.701 | FAIL 11.8 |
| FAV-011__12in | FAV-011 | 12in | 2.620 | 2.182 | 800 | LR4 | +0.00 | 0.047 | 2.197 | SCREEN_ONLY |
| FAV-003__12in | FAV-003 | 12in | 2.671 | 1.733 | 800 | LR2 | +0.25 | 0.166 | 9.701 | SCREEN_ONLY |
| FAV-002__10in | FAV-002 | 10in | 2.732 | 1.641 | 900 | LR4 | +0.25 | 0.067 | 7.380 | SCREEN_ONLY |
| FAV-002__12in | FAV-002 | 12in | 2.916 | 1.491 | 900 | LR4 | +0.25 | 0.060 | 7.380 | SCREEN_ONLY |
| FAV-005__10in | FAV-005 | 10in | 2.928 | 1.853 | 800 | LR4 | +0.25 | 0.084 | 7.412 | SCREEN_ONLY |
| FAV-004__10in | FAV-004 | 10in | 2.941 | 1.942 | 800 | LR2 | +0.25 | 0.025 | 12.539 | SCREEN_ONLY |
| FAV-005__12in | FAV-005 | 12in | 2.989 | 1.577 | 800 | LR4 | +0.25 | 0.016 | 7.412 | SCREEN_ONLY |
| FAV-004__12in | FAV-004 | 12in | 3.083 | 1.792 | 800 | LR2 | +0.25 | 0.019 | 12.539 | SCREEN_ONLY |
| FAV-006__10in | FAV-006 | 10in | 3.554 | 2.543 | 800 | LR4 | +0.25 | 0.125 | 8.927 | SCREEN_ONLY |
| FAV-006__12in | FAV-006 | 12in | 3.815 | 2.582 | 800 | LR4 | +0.25 | 0.109 | 8.927 | SCREEN_ONLY |
| FAV-008__10in | FAV-008 | 10in | 4.252 | 3.637 | 800 | LR4 | -0.25 | 0.138 | 1.870 | SCREEN_ONLY |
| FAV-010__10in | FAV-010 | 10in | 4.294 | 3.636 | 800 | LR4 | -0.25 | 0.203 | 1.700 | SCREEN_ONLY |
| FAV-007__12in | FAV-007 | 12in | 4.347 | 2.728 | 900 | LR8 | -0.25 | 0.166 | 18.727 | SCREEN_ONLY |
| FAV-008__12in | FAV-008 | 12in | 4.396 | 3.507 | 800 | LR4 | -0.25 | 0.024 | 1.870 | SCREEN_ONLY |
| FAV-010__12in | FAV-010 | 12in | 4.433 | 3.503 | 800 | LR4 | -0.25 | 0.060 | 1.700 | SCREEN_ONLY |
| FAV-007__10in | FAV-007 | 10in | 4.447 | 3.265 | 900 | LR8 | -0.25 | 0.087 | 18.727 | SCREEN_ONLY |

## Scores, EPW8 (15 cases) and the repeat (1)

| case | cohort | horn | box | L_spk | L_spk_inst | fc | slope | delay | runner Δ | F | dip ±10/±40 |
|---|---|---|---|---:|---:|---:|---|---:|---:|---:|---|
| HOME-B__10in | EPW8 | HOME-B | 10in | 2.210 | 2.022 | 800 | LR2 | +0.25 | 0.219 | 0.900 | FAIL 7.9 |
| HOME-A__10in | EPW8 | HOME-A | 10in | 2.289 | 2.158 | 800 | LR2 | +0.25 | 0.116 | 0.736 | FAIL 7.0 |
| LEAD-420__10in | EPW8 | LEAD-420 | 10in | 2.379 | 2.227 | 800 | LR2 | +0.25 | 0.018 | 0.854 | FAIL 8.2 |
| HOME-B__12in | EPW8 | HOME-B | 12in | 2.416 | 2.016 | 800 | LR2 | +0.25 | 0.267 | 0.900 | FAIL 7.7 |
| LEAD-500__10in | EPW8 | LEAD-500 | 10in | 2.457 | 2.258 | 800 | LR2 | +0.25 | 0.058 | 0.685 | FAIL 8.0 |
| LEAD-420__12in | EPW8 | LEAD-420 | 12in | 2.475 | 2.090 | 800 | LR2 | +0.25 | 0.066 | 0.854 | SCREEN_ONLY |
| W1-2__12in | EPW8 | W1-2 | 12in | 2.509 | 2.086 | 800 | LR2 | +0.25 | 0.092 | 0.717 | SCREEN_ONLY |
| HOME-A__12in | EPW8 | HOME-A | 12in | 2.517 | 2.123 | 800 | LR2 | +0.25 | 0.084 | 0.736 | SCREEN_ONLY |
| W1-3__12in | EPW8 | W1-3 | 12in | 2.553 | 1.883 | 800 | LR4 | +0.25 | 0.191 | 0.764 | SCREEN_ONLY |
| LEAD-500__12in__pose_x25_y0 | EPW8 | LEAD-500 | 12in | 2.623 | 2.147 | 800 | LR2 | +0.25 | 0.087 | 0.685 | SCREEN_ONLY |
| LEAD-500__12in | EPW8 | LEAD-500 | 12in | 2.623 | 2.153 | 800 | LR2 | +0.25 | 0.085 | 0.685 | SCREEN_ONLY |
| LEAD-500__12in__pose_x50_y0 | EPW8 | LEAD-500 | 12in | 2.623 | 2.132 | 800 | LR2 | +0.25 | 0.092 | 0.685 | SCREEN_ONLY |
| LEAD-500__12in__pose_x100_y0 | EPW8 | LEAD-500 | 12in | 2.639 | 2.121 | 800 | LR2 | +0.25 | 0.085 | 0.685 | SCREEN_ONLY |
| LEAD-500__12in__pose_x0_y50 | EPW8 | LEAD-500 | 12in | 2.802 | 1.905 | 800 | LR4 | +0.25 | 0.025 | 0.685 | FAIL 8.9 |
| LEAD-500__12in__pose_x50_y50 | EPW8 | LEAD-500 | 12in | 2.831 | 1.912 | 800 | LR4 | +0.25 | 0.014 | 0.685 | FAIL 8.9 |
| LEAD-500__12in | REPEAT | LEAD-500 | 12in | 2.623 | 2.153 | 800 | LR2 | +0.25 | 0.085 | 0.685 | SCREEN_ONLY |

## Post-freeze solves (not part of the 38)

| case | cohort | horn | box | L_spk | fc | slope | delay | F |
|---|---|---|---|---:|---:|---|---:|---:|
| 0523bad3409d__12in | EPW8 | 0523bad3409d | 12in | 2.733 | 800 | LR4 | +0.25 | 0.757 |
| 4086770a3c43__12in | EPW8 | 4086770a3c43 | 12in | 2.606 | 800 | LR2 | +0.25 | 0.629 |
| 5f97d52b0b2d__12in | EPW8 | 5f97d52b0b2d | 12in | 2.510 | 800 | LR2 | +0.25 | 0.631 |
| 7b8c0a55d1f3__12in | EPW8 | 7b8c0a55d1f3 | 12in | 2.621 | 800 | LR2 | +0.25 | 0.637 |
| 8cebebf89fe7__12in | EPW8 | 8cebebf89fe7 | 12in | 2.540 | 800 | LR2 | +0.25 | 0.776 |

## Horn facts (one row per distinct horn, EPW8/EPW6 rows never pooled)

| cohort | horn | height mm | width mm | H angle° / wobble° | V angle° / wobble° | Re z @0.7fc | installed bw H/V° | dip ±10/±40 | spacing 3-D mm | L_spk (12 in) | F |
|---|---|---:|---:|---|---|---:|---|---|---:|---:|---:|
| EPW6 | FAV-001 | 450.3 | 587.4 | 72.1 / 3.50 | 59.6 / 3.10 | 0.126 | 91 / 75 | SCREEN_ONLY | 490.1 | 2.255 | 3.532 |
| EPW6 | FAV-002 | 454.1 | 536.7 | 66.8 / 4.03 | 57.5 / 4.94 | 0.371 | 84 / 75 | SCREEN_ONLY | 484.8 | 2.916 | 7.380 |
| EPW6 | FAV-003 | 429.6 | 493.2 | 65.2 / 3.97 | 58.2 / 2.47 | 0.150 | 77 / 71 | SCREEN_ONLY | 480.3 | 2.671 | 9.701 |
| EPW6 | FAV-004 | 442.5 | 491.6 | 63.2 / 2.84 | 57.4 / 1.36 | 0.245 | 74 / 71 | SCREEN_ONLY | 484.1 | 3.083 | 12.539 |
| EPW6 | FAV-005 | 455.4 | 547.9 | 66.6 / 4.22 | 56.9 / 4.50 | 0.276 | 80 / 73 | SCREEN_ONLY | 494.2 | 2.989 | 7.412 |
| EPW6 | FAV-006 | 413.3 | 597.9 | 74.3 / 5.58 | 63.4 / 10.74 | 0.295 | 87 / 94 | SCREEN_ONLY | 468.2 | 3.815 | 8.927 |
| EPW6 | FAV-007 | 351.9 | 388.6 | 60.3 / 5.27 | 54.0 / 1.47 | 0.562 | 73 / 66 | SCREEN_ONLY | 469.5 | 4.347 | 18.727 |
| EPW6 | FAV-008 | 443.0 | 575.5 | 74.8 / 6.25 | 49.8 / 3.14 | 0.220 | 83 / 57 | SCREEN_ONLY | 568.5 | 4.396 | 1.870 |
| EPW6 | FAV-009 | 318.7 | 449.4 | 72.5 / 5.66 | 52.8 / 4.39 | 0.178 | 81 / 79 | SCREEN_ONLY | 408.9 | 1.945 | 2.273 |
| EPW6 | FAV-010 | 436.4 | 566.9 | 76.0 / 5.51 | 50.2 / 3.69 | 0.208 | 85 / 58 | SCREEN_ONLY | 580.9 | 4.433 | 1.700 |
| EPW6 | FAV-011 | 344.3 | 370.6 | 73.0 / 5.69 | 56.4 / 3.05 | 0.218 | 84 / 80 | SCREEN_ONLY | 430.1 | 2.620 | 2.197 |
| EPW8 | HOME-B | 340.5 | 429.3 | 77.9 / 2.57 | 54.1 / 2.74 | 0.195 | 90 / 76 | FAIL 7.7 | 450.4 | 2.416 | 0.900 |
| EPW8 | LEAD-420 | 342.4 | 414.6 | 76.7 / 2.61 | 52.5 / 2.42 | 0.219 | 87 / 76 | SCREEN_ONLY | 458.9 | 2.475 | 0.854 |
| EPW8 | LEAD-500 | 317.1 | 479.2 | 77.5 / 1.77 | 50.8 / 2.14 | 0.211 | 90 / 75 | SCREEN_ONLY | 441.9 | 2.623 | 0.685 |
| EPW8 | W1-2 | 313.7 | 454.9 | 77.6 / 2.21 | 51.1 / 1.95 | 0.218 | 90 / 75 | SCREEN_ONLY | 439.3 | 2.509 | 0.717 |
| EPW8 | W1-3 | 309.1 | 441.2 | 75.7 / 2.07 | 49.1 / 2.36 | 0.236 | 86 / 76 | SCREEN_ONLY | 448.9 | 2.553 | 0.764 |

Installed bandwidths are -6 dB means over 700–4000 Hz on the selected total. Spacing is the geometric throat-to-cone distance (mouth-plane vertical + horn depth); the acoustic phase-centre spacing is not modelled, so it is a position fact, not the crossover phase distance.

- Throat-loading cross-check at 0.7·fc: the standalone `z_throat` and the stored installed impedance self-term (same `-j 2 pi f / (rho c)` conversion) differ by median 0.010, range 0.000–0.049 (n=38). The installed value is a cross-check, not the score's loading term; F still uses the standalone `z_throat`. The difference is a mesh/assembly effect, not a new loading model.

## Splice, EQ and provenance (what the numbers rest on)

- The >4 kHz splice is a constant on-axis level match between two solves of the same design hash. Its magnitude `splice_solve_delta_db` (installed horn-only on-axis at the seam minus the standalone on-axis at the first high point) is median +0.152 dB, range -0.384..+0.491 dB across the 38: the solves agree closely at the seam, but the standalone is a different mesh tier, a free-standing horn solve, and a different source-motion setting (`normal` vs the installed `axial`), so its >4 kHz shape is not proven equal to the installed horn and cabinet/baffle effects on the horn above 4 kHz are not represented.
- High-band sampling: 4 cases resolve their standalone response by the newest-complete-pair glob (HOME-A/B, which have no run field), 10 by a verify/designs path and 24 by a designs path. High points above the seam: {4: 14, 6: 13, 10: 11}; i.e. about 2–5 per half-octave depending on the standalone tier, still far sparser than the installed 1/12-octave region and with only 1–2 points in the top half-octave, so the >4 kHz NBD is under-sampled by construction.
- The common EQ reaches the +6 dB boost limit inside the band in 38/38 cases (first clipped sample 3592–8000 Hz) and the −6 dB cut limit in 1 case(s) (first at 566 Hz). The boost is the spliced top octave sitting below the 300–8000 Hz mean: the common EQ cannot fully flatten it, so the score includes that residual (its linear part is absorbed by R_PIR, its curvature is not). The largest log-uniform clipped fraction is 0.280 of the band samples, and the EQ is derived over the whole 300–8000 band including the coarse high segment; its outer half-octave is a one-sided smoothing window. Both are stated limitations of the definition.
- Adding the high band moves the score by mean -0.683 L_spk (range -1.619..+0.073); a negative value means the spliced high band was smoother than the installed band. `L_spk_installed_only` uses the **same** full-band EQ (it is a decomposition of the scored curves, not an independent score) and is reported per case.
- The `dip ±10/±40` column is the SYS-18 magnitude-only detector on the selected total over fc ±0.5 octave (raw, not masked). `SCREEN_ONLY` means the crossover band has fewer than 5 stored samples or the on-axis ripple exceeds 3 dB, so it can neither show nor exclude a null; a PASS/FAIL number is the worst drop of the four vertical directions relative to the on-axis band mean. Installed -6 dB widths use the canonical `metrics.polar.beamwidth_deg` over 700–4000 Hz; the censored counts are in each case JSON. Neither reading enters `L_spk`.
- SYS-18 crossover status at the `L_spk`-selected point (37 independent cases; the repeat is excluded): 10 FAIL with a vertical or oblique null >6 dB in the crossover octave (on-axis ripple 1.6–3.0 dB, i.e. smooth enough to attribute), 27 SCREEN_ONLY because the on-axis ripple in that octave exceeds 3 dB (3.0–6.3 dB), and 0 PASS. The FAILs include the best EPW6 score (FAV-009__10in) and the best EPW8 score (HOME-B__10in), and split by box as 10 in 7/15 vs 12 in 3/22. **`L_spk` alone must not promote a speaker**: a better whole-band score can hide a crossover null, and the 10-inch score advantage comes with more of them. The detector is magnitude-only and SCREEN_ONLY proves neither presence nor absence (the recorded SYS-18 residual, `render_report` counting SCREEN_ONLY as winner-eligible, is unchanged by this module). The FAIL is at the L_spk-selected point only; the combo table does not carry the detector, so another (fc, slope, delay) might avoid the null. The crossover-octave ripple and the grid-edge delays together say the pinned ±0.25 ms grid is the first thing a finer alignment should test.

## Answers

### (a) 800 Hz vs 900 Hz crossover

- **EPW6**: best-at-800 vs best-at-900 (each with its own best slope/delay): Δ(900−800) median +0.136, mean +0.124 L_spk (n=22); 800 wins 18, 900 wins 4, ties 0. Chosen fc distribution: {800: 18, 900: 4}. Report-only 700: mean Δ vs the selected point -0.153, and it is lower in 20/22 cases — which is exactly why it is report-only, not selectable.
- **EPW8**: best-at-800 vs best-at-900 (each with its own best slope/delay): Δ(900−800) median +0.357, mean +0.352 L_spk (n=15); 800 wins 15, 900 wins 0, ties 0. Chosen fc distribution: {800: 15}. Report-only 700: mean Δ vs the selected point -0.288, and it is lower in 15/15 cases — which is exactly why it is report-only, not selectable.

- Reading: the 45-combo search chooses 800 Hz in almost every case, and the fixed-fc comparison says the same. The 900 Hz brief name does not survive the installed score on these stored fields (four EPW6 cases still pick 900). The report-only 700 Hz point is lower on this score in most cases, so its exclusion is a contract/design decision, not an acoustic verdict: this score cannot price driver excursion, stress or directivity overlap that 700 Hz would break. Nothing here is a driver-stress, excursion or power-handling result.

### (b) 10 inch vs 12 inch (same horn, paired)

- **EPW6** (11 pairs): ΔL_spk(12−10) median +0.143, mean +0.168, range -0.100..+0.338; 12 in better in 1/11 pairs.
- **EPW8** (4 pairs): ΔL_spk(12−10) median +0.186, mean +0.174, range +0.096..+0.228; 12 in better in 0/4 pairs.

- Reading: the 12-inch box is worse on this score in almost every pair. The horn and crossover rules are unchanged between boxes, so the difference is the woofer model, its centre position and the larger baffle, not the horn. **But the 10-inch lead is not free:** the SYS-18 crossover status fails in 7/15 ten-inch cases vs 3/22 twelve-inch, so the box that scores better is also the box with more vertical/oblique crossover nulls in this set. This is a modelled result on the stored idealised woofer/box, not a measured 10- vs 12-inch driver comparison, and it is not a box recommendation.

### (c) Effect of horn height

- **EPW6** (11 distinct horns): height 319–455 mm; Spearman(height, L_spk) rho=0.17 (p=0.61). Heights/L_spk: FAV-009 319 mm/1.95, FAV-011 344 mm/2.62, FAV-007 352 mm/4.35, FAV-006 413 mm/3.81, FAV-003 430 mm/2.67, FAV-010 436 mm/4.43, FAV-004 442 mm/3.08, FAV-008 443 mm/4.40, FAV-001 450 mm/2.25, FAV-002 454 mm/2.92, FAV-005 455 mm/2.99.
- **EPW8** (5 distinct horns): height 309–342 mm; Spearman(height, L_spk) rho=-0.60 (p=0.28). Heights/L_spk: W1-3 309 mm/2.55, W1-2 314 mm/2.51, LEAD-500 317 mm/2.62, HOME-B 341 mm/2.42, LEAD-420 342 mm/2.47.

- Reading: EPW6 shows no usable rank trend over 319–455 mm (rho +0.17, p 0.61); the best horn FAV-009 and the second-best FAV-001 sit at different heights, and the worst FAV-010 is not at an extreme. EPW8 covers only 309–342 mm and gives rho -0.60 (p 0.28, n=5); that is a five-horn confound with the design, not a height law. Do not use height as a prediction of `L_spk`; angle, loading and woofer-overlap differences dominate.

### (d) Does horn-only F predict speaker L_spk?

- **EPW6** (11 distinct horns): Spearman(F, L_spk) rho=-0.01 (p=0.98); F range 1.70–18.73, L_spk range 1.95–4.43.
- **EPW8** (5 distinct horns): Spearman(F, L_spk) rho=-0.90 (p=0.04); F range 0.68–0.90, L_spk range 2.42–2.62.

- Reading: the horn-only F does not predict the speaker score. EPW6 gives rho -0.01 (p 0.98) over a wide F range 1.70–18.73; the two lowest-F FAV horns are among the worst on `L_spk`. EPW8 gives rho -0.90 (p 0.04, n=5), the wrong sign for a predictor. F measures the horn alone (angle, wobble, loading); `L_spk` also contains the woofer overlap, the crossover search and the >4 kHz splice. Never substitute F for `L_spk`; this is a small-sample descriptive statistic, not a calibration. The F values come from standalone responses of mixed tier (see `standalone_source` in each case JSON), always the same design hash as the installed case.

### (e) The five pose variants of LEAD-500__12in

| case | pose offset x,y (mm) | spacing 3-D mm | L_spk | Δ vs base | fc | slope | delay |
|---|---|---:|---:|---:|---|---:|
| LEAD-500__12in (base) | 0, 0 | 441.9 | 2.623 | 0.000 | 800 | LR2 | +0.25 |
| LEAD-500__12in__pose_x25_y0 | 25, 0 | 442.6 | 2.623 | -0.000 | 800 | LR2 | +0.25 |
| LEAD-500__12in__pose_x50_y0 | 50, 0 | 444.7 | 2.623 | +0.000 | 800 | LR2 | +0.25 |
| LEAD-500__12in__pose_x100_y0 | 100, 0 | 453.1 | 2.639 | +0.016 | 800 | LR2 | +0.25 |
| LEAD-500__12in__pose_x0_y50 | 0, 50 | 482.3 | 2.802 | +0.179 | 800 | LR4 | +0.25 |
| LEAD-500__12in__pose_x50_y50 | 50, 50 | 484.9 | 2.831 | +0.208 | 800 | LR4 | +0.25 |

- Reading: forward-only offsets (25/50/100 mm in x) are neutral to ~+0.02; adding a vertical offset (y=50 mm) costs ~0.18–0.21 and flips the best slope from LR2 to LR4. F is constant across poses (same horn), so this is a pure installation/overlap effect.

### Repeat/stability check (38th stored solve)

- `sys_block_2026-12-11/repeat` vs `campaign_home` LEAD-500__12in: ΔL_spk -0.000000, max |curve difference| 0.000002 dB. Same choice: True.
- The two independent solves of one (horn, box, mesh policy) land on the same score to the printed precision; this is a short-term stability check, not an independent speaker.

## Unresolved / unsupported

- None. All 38 frozen cases have a resolved standalone response and every curve could be computed. The only normalisation that is not from the installed case is the >4 kHz splice level, which is a reported constant (`splice_solve_delta_db`); no curve was silently dropped.

## Per-case artifacts

Every row has `cases/<cohort>__<case>.json` with the choice, runner-up, 700 Hz report, all score terms (including `eq_gain_db`), the combo table, the splice diagnostics, F/W1 terms, loading, installed beamwidths, the SYS-18 dip status, driver spacing and size. The curve arrays are included so the numbers can be audited without re-running the score.

## Delay-grid truncation: measured

Measured 2026-12-12 00:55 UTC with `system.speaker_score.delay_sweep`: at the fc/slope each `score_case` selected, the installed sum, curves, common EQ and `L_spk` are recomputed for delay −2.0..+2.0 ms in 0.05 ms steps. The only changed input is `DspPoint.relative_delay_ms`; no solver is called. The plan's “extra delay within ±0.25 ms” defines no nominal, so the existing scores use nominal 0.0.

| case | cohort | fc | slope | selected delay | L_spk @ selected | interior min delay | L_spk @ min | truncation penalty | min at sweep edge? |
|---|---|---:|---|---:|---:|---:|---:|---:|---|
| FAV-009__10in | EPW6 | 800 | LR2 | +0.25 | 1.874 | +0.15 | 1.617 | +0.257 | no |
| FAV-001__12in | EPW6 | 800 | LR2 | +0.25 | 2.255 | +0.90 | 2.166 | +0.089 | no |
| FAV-010__12in | EPW6 | 800 | LR4 | -0.25 | 4.433 | +1.35 | 3.929 | +0.504 | no |
| HOME-B__10in | EPW8 | 800 | LR2 | +0.25 | 2.210 | +0.25 | 2.210 | +0.000 | no |
| LEAD-420__12in | EPW8 | 800 | LR2 | +0.25 | 2.475 | +0.90 | 2.371 | +0.103 | no |
| 7b8c0a55d1f3__12in | EPW8 post-freeze | 800 | LR2 | +0.25 | 2.621 | +0.85 | 2.483 | +0.137 | no |

- Truncation penalty range **+0.000..+0.504 L_spk** across the measured cases; the interior minimum lies outside the pinned ±0.25 ms window in **4/6**, and in **5/6** it is not even one of the three pinned samples. HOME-B's minimum is exactly +0.25 ms (penalty 0 at this resolution), so even that case cannot prove the optimum is not just beyond the edge. The 0.05 ms sweep also shows the 0.25 ms step is coarse: FAV-009's minimum is +0.15 ms, between pinned samples. The cost is therefore both range and step.
- **The penalty exceeds the runner-up delta in 4/6 measured cases** (FAV-009__10in +0.257 vs +0.060, FAV-010__12in +0.504 vs +0.060, LEAD-420__12in +0.103 vs +0.066, 7b8c0a55d1f3__12in +0.137 vs +0.007), so the truncation can change the selected fc/slope/delay, not only the score. In those cases the current readout choice is not the best available point.

### Joint fc × slope × delay on FAV-001__12in

Minimum `L_spk` over the full delay range for every fc × slope (cell = L_spk @ delay):

| fc Hz | LR2 | LR4 | LR8 |
|---:|---|---|---|
| 800 | 2.166 @ +0.90 | 2.493 @ +0.20 | 2.900 @ +0.90 |
| 900 | 2.197 @ +0.90 | 2.415 @ +0.25 | 2.956 @ +0.25 |
| 1000 | 2.386 @ +0.90 | 2.960 @ +0.90 | 3.437 @ +0.30 |
| 1100 | 2.860 @ +0.90 | 3.493 @ +0.95 | 3.954 @ +1.35 |
| 1200 | 2.970 @ +0.90 | 3.545 @ +0.90 | 4.000 @ +0.50 |

- Global wide-delay minimum: **2.166 at 800 Hz / LR2 / +0.90 ms**. 800 Hz still wins when delay is free: **YES** — 800 Hz best 2.166 @ +0.90, 900 Hz best 2.197 @ +0.90, a +0.031 gap. That is much smaller than the +0.136 median fixed-grid gap in (a): the fc choice survives on this case, but the margin depends on the delay grid, so do not treat (a) as delay-independent.

### Recommendation

- §3.2 item 5 is a contract gap: “extra delay within ±0.25 ms” has no defined nominal. Nominal 0.0 is a choice, not a measurement. The measured optima are +0.15, +0.25, +0.85, +0.90, +0.90 and +1.35 ms: four of six sit at a positive delay well outside ±0.25 ms, consistent with a positive nominal horn delay (the horn path is shorter), not with a zero-centred residual.
- **State the nominal** from the geometric throat-to-cone path difference already in each case JSON (the acoustic phase centre is not measured, so it is a stated assumption), and search a measured residual around it. **Widen the residual to at least ±0.5 ms and step ≤0.05 ms**; until the nominal is agreed, widen the whole grid to at least ±1.5 ms (the observed optimum reaches +1.35 ms) with a ≤0.05 ms step. Do not keep the three-point ±0.25 ms grid: 0.25 ms is ~81° at 900 Hz and cannot resolve an alignment.
- Re-score all 38 frozen cases with the adopted nominal/step before freezing κ or accepting S3. The existing numbers are valid **for nominal 0.0 and the 0.25 ms step only**; they are not evidence that the selected delay is the physical optimum.

**What is unaffected by this finding:** the curve, EQ and loss definitions; driver normalisation; the >4 kHz splice method; the SYS-18 detector; and every existing default score (re-scored byte-identically by `test_stored_case_json_reproduces_at_default`).

**What would move if a nominal or a wider/finer grid is adopted:** the selected delay for every case whose minimum is not on the current grid; the selected fc/slope where the truncation penalty exceeds the runner-up gap; the corresponding `L_spk`, runner-up deltas and SYS-18 status at the selected point; and the (a)/(b)/(e) aggregates in this readout to the extent their selected points move. Re-score rather than patching individual numbers.
