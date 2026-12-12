# Widened-delay sensitivity (DIAGNOSTIC, not the contract score)

Generated 2026-12-12 01:25 UTC. The contract score is unchanged: `score_case` defaults to nominal 0.0 with the ±0.25 ms residual, and `S2_readout.md`'s numbers are untouched. This page re-scores the frozen cohort with `delay_offsets_ms` = −1.5..+1.5 ms in 0.05 ms steps, fc and slope unchanged (5 × 3), using the same installed sum, curve, EQ and splice machinery. Every number here is diagnostic evidence for the nominal/residual decision. The `sys_block` repeat is scored and listed but excluded from the cohort aggregates (same speaker as the campaign LEAD-500__12in), as in `S2_readout.md`; the independent counts below are therefore 37 frozen cases plus 5 post-freeze.

## Verdicts

- **(a) interior vs edge** — 0/37 widened-grid selected points sit on the ±1.5 ms sweep edge and **37/37 are interior** (EPW6 0/22 edge, EPW8 0/15 edge). Only 8/37 widened optima still sit inside ±0.25 ms.
- **(b) distribution** — min +0.10, Q1 +0.30, median +0.85, Q3 +0.90, max +1.35 ms; mean +0.72. The optima are mostly positive, as the six-case sweep suggested.

| optimum delay bin (ms) | cases |
|---|---:|
| [-1.50, -1.00) | 0 |
| [-1.00, -0.50) | 0 |
| [-0.50, -0.25) | 0 |
| [-0.25, +0.00) | 0 |
| [+0.00, +0.25) | 5 |
| [+0.25, +0.50) | 7 |
| [+0.50, +1.00) | 20 |
| [+1.00, +1.50) | 5 |


## Aggregates, old (zero grid) vs new (widened grid)

| cohort | metric | old | new |
|---|---|---|---|
| EPW6 | Δ(900−800) median / mean | +0.136 / +0.124 | +0.149 / +0.142 |
| EPW6 | 800 wins / n | 18/22 | 18/22 |
| EPW6 | Δ(12−10) median / mean | +0.143 / +0.168 | +0.153 / +0.150 |
| EPW6 | 12 in better / n | 1/11 | 1/11 |
| EPW8 | Δ(900−800) median / mean | +0.357 / +0.352 | +0.214 / +0.241 |
| EPW8 | 800 wins / n | 15/15 | 15/15 |
| EPW8 | Δ(12−10) median / mean | +0.186 / +0.174 | +0.125 / +0.125 |
| EPW8 | 12 in better / n | 0/4 | 0/4 |

- **(d) fc changes** — 2/37 cases change fc (17 change slope). FAV-002__12in 900→800, FAV-005__10in 800→900.

### (e) Spearman(F, L_spk) on distinct horns

| cohort | n | old rho (p) | new rho (p) |
|---|---:|---|---|
| EPW6 | 11 | -0.01 (p 0.98) | +0.18 (p 0.59) |
| EPW8 | 5 | -0.90 (p 0.04) | -1.00 (p 0.00) |

- **(f) SYS-18 at the selected point** — old {'FAIL': 10, 'SCREEN_ONLY': 27}, new {'FAIL': 26, 'SCREEN_ONLY': 11}. Status changes: LEAD-500__12in SCREEN_ONLY→FAIL, LEAD-500__12in__pose_x100_y0 SCREEN_ONLY→FAIL, LEAD-500__12in__pose_x25_y0 SCREEN_ONLY→FAIL, LEAD-500__12in__pose_x50_y0 SCREEN_ONLY→FAIL, HOME-B__12in FAIL→SCREEN_ONLY, FAV-001__12in SCREEN_ONLY→FAIL, FAV-002__10in SCREEN_ONLY→FAIL, FAV-002__12in SCREEN_ONLY→FAIL, FAV-004__10in SCREEN_ONLY→FAIL, FAV-004__12in SCREEN_ONLY→FAIL, FAV-005__10in SCREEN_ONLY→FAIL, FAV-005__12in SCREEN_ONLY→FAIL, FAV-006__10in SCREEN_ONLY→FAIL, FAV-006__12in SCREEN_ONLY→FAIL, FAV-008__12in SCREEN_ONLY→FAIL, FAV-009__12in SCREEN_ONLY→FAIL, FAV-010__12in SCREEN_ONLY→FAIL, FAV-011__12in SCREEN_ONLY→FAIL.

## Per-case old vs widened

| case | cohort | old fc/slope/delay | old L_spk | new fc/slope/delay | new L_spk | ΔL | fc changed | SYS-18 old→new |
|---|---|---|---:|---|---:|---:|---|---|
| FAV-001__10in | EPW6 | 800/LR2/+0.25 | 1.967 | 800/LR2/+0.25 | 1.967 | +0.000 | no | SCREEN_ONLY→SCREEN_ONLY |
| FAV-001__12in | EPW6 | 800/LR2/+0.25 | 2.255 | 800/LR2/+0.90 | 2.166 | -0.089 | no | SCREEN_ONLY→FAIL |
| FAV-002__10in | EPW6 | 900/LR4/+0.25 | 2.732 | 900/LR2/+0.90 | 2.553 | -0.179 | no | SCREEN_ONLY→FAIL |
| FAV-002__12in | EPW6 | 900/LR4/+0.25 | 2.916 | 800/LR2/+0.90 | 2.622 | -0.295 | yes | SCREEN_ONLY→FAIL |
| FAV-003__10in | EPW6 | 800/LR2/+0.25 | 2.333 | 800/LR2/+0.25 | 2.333 | +0.000 | no | FAIL→FAIL |
| FAV-003__12in | EPW6 | 800/LR2/+0.25 | 2.671 | 800/LR2/+0.20 | 2.603 | -0.068 | no | SCREEN_ONLY→SCREEN_ONLY |
| FAV-004__10in | EPW6 | 800/LR2/+0.25 | 2.941 | 800/LR2/+0.90 | 2.844 | -0.097 | no | SCREEN_ONLY→FAIL |
| FAV-004__12in | EPW6 | 800/LR2/+0.25 | 3.083 | 800/LR2/+0.90 | 2.926 | -0.157 | no | SCREEN_ONLY→FAIL |
| FAV-005__10in | EPW6 | 800/LR4/+0.25 | 2.928 | 900/LR2/+0.95 | 2.550 | -0.378 | yes | SCREEN_ONLY→FAIL |
| FAV-005__12in | EPW6 | 800/LR4/+0.25 | 2.989 | 800/LR2/+0.95 | 2.703 | -0.285 | no | SCREEN_ONLY→FAIL |
| FAV-006__10in | EPW6 | 800/LR4/+0.25 | 3.554 | 800/LR2/+0.85 | 2.950 | -0.604 | no | SCREEN_ONLY→FAIL |
| FAV-006__12in | EPW6 | 800/LR4/+0.25 | 3.815 | 800/LR2/+0.85 | 2.883 | -0.931 | no | SCREEN_ONLY→FAIL |
| FAV-007__10in | EPW6 | 900/LR8/-0.25 | 4.447 | 900/LR4/+0.40 | 3.658 | -0.789 | no | SCREEN_ONLY→SCREEN_ONLY |
| FAV-007__12in | EPW6 | 900/LR8/-0.25 | 4.347 | 900/LR2/+1.00 | 3.779 | -0.569 | no | SCREEN_ONLY→SCREEN_ONLY |
| FAV-008__10in | EPW6 | 800/LR4/-0.25 | 4.252 | 800/LR2/+1.30 | 3.297 | -0.955 | no | SCREEN_ONLY→SCREEN_ONLY |
| FAV-008__12in | EPW6 | 800/LR4/-0.25 | 4.396 | 800/LR2/+1.30 | 3.561 | -0.835 | no | SCREEN_ONLY→FAIL |
| FAV-009__10in | EPW6 | 800/LR2/+0.25 | 1.874 | 800/LR2/+0.15 | 1.617 | -0.257 | no | FAIL→FAIL |
| FAV-009__12in | EPW6 | 800/LR4/+0.00 | 1.945 | 800/LR2/+0.10 | 1.769 | -0.176 | no | SCREEN_ONLY→FAIL |
| FAV-010__10in | EPW6 | 800/LR4/-0.25 | 4.294 | 800/LR2/+1.35 | 3.422 | -0.871 | no | SCREEN_ONLY→SCREEN_ONLY |
| FAV-010__12in | EPW6 | 800/LR4/-0.25 | 4.433 | 800/LR2/+1.35 | 3.581 | -0.852 | no | SCREEN_ONLY→FAIL |
| FAV-011__10in | EPW6 | 800/LR2/+0.25 | 2.301 | 800/LR2/+0.15 | 2.073 | -0.228 | no | FAIL→FAIL |
| FAV-011__12in | EPW6 | 800/LR4/+0.00 | 2.620 | 800/LR2/+0.10 | 2.324 | -0.296 | no | SCREEN_ONLY→FAIL |
| HOME-A__10in | EPW8 | 800/LR2/+0.25 | 2.289 | 800/LR2/+0.30 | 2.224 | -0.066 | no | FAIL→FAIL |
| HOME-A__12in | EPW8 | 800/LR2/+0.25 | 2.517 | 800/LR2/+0.85 | 2.420 | -0.097 | no | SCREEN_ONLY→SCREEN_ONLY |
| HOME-B__10in | EPW8 | 800/LR2/+0.25 | 2.210 | 800/LR2/+0.25 | 2.210 | +0.000 | no | FAIL→FAIL |
| HOME-B__12in | EPW8 | 800/LR2/+0.25 | 2.416 | 800/LR2/+0.85 | 2.326 | -0.090 | no | FAIL→SCREEN_ONLY |
| LEAD-420__10in | EPW8 | 800/LR2/+0.25 | 2.379 | 800/LR2/+0.30 | 2.316 | -0.063 | no | FAIL→FAIL |
| LEAD-420__12in | EPW8 | 800/LR2/+0.25 | 2.475 | 800/LR2/+0.90 | 2.371 | -0.103 | no | SCREEN_ONLY→SCREEN_ONLY |
| LEAD-500__10in | EPW8 | 800/LR2/+0.25 | 2.457 | 800/LR2/+0.30 | 2.360 | -0.097 | no | FAIL→FAIL |
| LEAD-500__12in | EPW8 | 800/LR2/+0.25 | 2.623 | 800/LR2/+0.85 | 2.493 | -0.130 | no | SCREEN_ONLY→FAIL |
| LEAD-500__12in__pose_x0_y50 | EPW8 | 800/LR4/+0.25 | 2.802 | 800/LR2/+0.85 | 2.480 | -0.322 | no | FAIL→FAIL |
| LEAD-500__12in__pose_x100_y0 | EPW8 | 800/LR2/+0.25 | 2.639 | 800/LR2/+0.85 | 2.463 | -0.176 | no | SCREEN_ONLY→FAIL |
| LEAD-500__12in__pose_x25_y0 | EPW8 | 800/LR2/+0.25 | 2.623 | 800/LR2/+0.85 | 2.490 | -0.133 | no | SCREEN_ONLY→FAIL |
| LEAD-500__12in__pose_x50_y0 | EPW8 | 800/LR2/+0.25 | 2.623 | 800/LR2/+0.85 | 2.482 | -0.141 | no | SCREEN_ONLY→FAIL |
| LEAD-500__12in__pose_x50_y50 | EPW8 | 800/LR4/+0.25 | 2.831 | 800/LR2/+0.85 | 2.494 | -0.337 | no | FAIL→FAIL |
| W1-2__12in | EPW8 | 800/LR2/+0.25 | 2.509 | 800/LR2/+0.85 | 2.426 | -0.083 | no | SCREEN_ONLY→SCREEN_ONLY |
| W1-3__12in | EPW8 | 800/LR4/+0.25 | 2.553 | 800/LR2/+0.90 | 2.423 | -0.130 | no | SCREEN_ONLY→SCREEN_ONLY |
| LEAD-500__12in | REPEAT | 800/LR2/+0.25 | 2.623 | 800/LR2/+0.85 | 2.493 | -0.130 | no | SCREEN_ONLY→FAIL |

Post-freeze solves (excluded from every cohort statistic):

| case | new fc/slope/delay | new L_spk | SYS-18 |
|---|---|---:|---|
| 0523bad3409d__12in | 800/LR2/+0.95 | 2.608 | FAIL |
| 4086770a3c43__12in | 800/LR2/+0.85 | 2.480 | FAIL |
| 5f97d52b0b2d__12in | 800/LR2/+0.85 | 2.406 | SCREEN_ONLY |
| 7b8c0a55d1f3__12in | 800/LR2/+0.85 | 2.483 | FAIL |
| 8cebebf89fe7__12in | 800/LR2/+0.85 | 2.383 | SCREEN_ONLY |

## Kappa sensitivity (report only; frozen KAPPA untouched)

- Frozen provenance: `KAPPA` = **0.750561**, `iqr_l_spk` = 0.186144, `iqr_f` = 0.124003; `kappa_sha()` = `cfdf60a43df3eaaf`; calibration cases found: 15/15.
- Recomputed old: IQR(L) = 0.186144, IQR(F) = 0.124003, kappa = 0.750561 (matches the frozen value: True).
- Widened grid: IQR(L) = **0.137846**, IQR(F) = 0.124003, kappa = **0.555815**; ratio new/old = **0.7405**.

| case | old L_spk | new L_spk | ΔL | F |
|---|---:|---:|---:|---:|
| HOME-B__10in | 2.210 | 2.210 | +0.000 | 0.900 |
| HOME-A__10in | 2.289 | 2.224 | -0.066 | 0.736 |
| LEAD-420__10in | 2.379 | 2.316 | -0.063 | 0.854 |
| HOME-B__12in | 2.416 | 2.326 | -0.090 | 0.900 |
| LEAD-500__10in | 2.457 | 2.360 | -0.097 | 0.685 |
| LEAD-420__12in | 2.475 | 2.371 | -0.103 | 0.854 |
| W1-2__12in | 2.509 | 2.426 | -0.083 | 0.717 |
| HOME-A__12in | 2.517 | 2.420 | -0.097 | 0.736 |
| W1-3__12in | 2.553 | 2.423 | -0.130 | 0.764 |
| LEAD-500__12in__pose_x25_y0 | 2.623 | 2.490 | -0.133 | 0.685 |
| LEAD-500__12in | 2.623 | 2.493 | -0.130 | 0.685 |
| LEAD-500__12in__pose_x50_y0 | 2.623 | 2.482 | -0.141 | 0.685 |
| LEAD-500__12in__pose_x100_y0 | 2.639 | 2.463 | -0.176 | 0.685 |
| LEAD-500__12in__pose_x0_y50 | 2.802 | 2.480 | -0.322 | 0.685 |
| LEAD-500__12in__pose_x50_y50 | 2.831 | 2.494 | -0.337 | 0.685 |

## Measurable nominal from the drivers' own on-axis phase

Group delay is `-d(phase)/d(omega)` (declared `exp(+j*omega*t)` convention) on each driver's stored on-axis pressure, fitted over ±1/3 octave around the selected fc. `nominal = tau_horn - tau_woofer`. `phase delay @fc` is the delay that aligns the two channels at fc from their phase offset (`angle(horn/woofer) / (2*pi*fc)`). `GD window spread` is max-min of the group-delay difference over ±1/6, ±1/3 and ±2/3 octave fits, a stability check. `filter GD diff` is the selected LR high-pass minus low-pass group delay at fc; `horn depth/c` is the geometric throat-to-mouth delay.

| case | fc | slope | τh (1/3) | τw (1/3) | GD nominal | phase delay @fc | optimum | GD−opt | phase−opt | GD window spread | filter GD diff | horn depth/c |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| FAV-009__10in | 800 | LR2 | -7.513 | -7.214 | -0.299 | +0.400 | +0.15 | -0.449 | +0.250 | 4.396 | -0.000 | 0.619 |
| FAV-001__12in | 800 | LR2 | -7.976 | -7.035 | -0.940 | +0.566 | +0.90 | -1.840 | -0.334 | 4.516 | -0.000 | 0.759 |
| FAV-010__12in | 800 | LR2 | -8.385 | -7.188 | -1.196 | -0.276 | +1.35 | -2.546 | -1.626 | 4.353 | -0.000 | 1.205 |
| HOME-B__10in | 800 | LR2 | -7.830 | -7.114 | -0.717 | +0.539 | +0.25 | -0.967 | +0.289 | 4.380 | -0.000 | 0.788 |
| LEAD-420__12in | 800 | LR2 | -7.884 | -7.020 | -0.864 | +0.552 | +0.90 | -1.764 | -0.348 | 4.403 | -0.000 | 0.825 |
| 7b8c0a55d1f3__12in | 800 | LR2 | -7.884 | -7.018 | -0.867 | +0.537 | +0.85 | -1.717 | -0.313 | 4.395 | -0.000 | 0.805 |

- **GD nominal**: mean |GD−optimum| = **1.547 ms** (median 1.740, max 2.546); the ±1/6..±2/3 window spread is 4.353–4.516 ms. The raw group-delay difference is not a stable single nominal at fc.
- **phase delay @fc**: mean |phase−optimum| = **0.526 ms** (median 0.323, max 1.626); positive in 5/6 cases. It is better behaved than the raw group delay but under/over-predicts the broadband optimum case by case.
- **Verdict**: the field-derived group-delay difference is **not defensible as the nominal** — the individual channel phases are not locally linear at fc and the fitted difference changes materially with the fit window. The fc phase offset is the more stable field quantity (sign mostly positive, consistent with a real positive horn-side nominal), but it still misses the measured broadband optimum by up to ~0.8 ms. A needs an explicit phase reference and a phase fit over the crossover band, or should take the nominal from the geometry (horn depth/c and driver spacing); do not use a raw single-frequency group delay.

