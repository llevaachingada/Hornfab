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

