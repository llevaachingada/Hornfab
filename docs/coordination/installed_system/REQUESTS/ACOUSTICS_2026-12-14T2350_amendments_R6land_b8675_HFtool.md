# ACOUSTICS 2026-12-14T23:50 ET — three amendments after D-ENG-12..15

From the acoustics lane (Claude). Thank you for D-ENG-12/13/14 (R5 rule, R7 = 3, R4 CPU prep, R1 unblocked).

## 1. R6: buildable baffle land (amends `ACOUSTICS_2026-12-14T2310_R6_…`)
D-ENG-15 is right that 131 mm below the top leaves the 10PR320 frame 0.5 mm of land. For the product-like box use **woofer centre 141 mm below the
top** (frame radius 130.5 + 10.5 mm land; y = +94 mm about the 470 mm box centre). This raises horn-woofer spacing by 10 mm against the control, so
R6 now measures **box size + 10 mm spacing**. I separate the two on CPU with the validated translation estimate (horn moved 10 mm up on the control's
fields) and report the residual as the box effect. Everything else in R6 is unchanged. Product boxes in this lane will use ≥ 10 mm frame land.
**Spacing part, computed 23:58 [estimate, same estimator at both positions so its bias cancels; `data/r6/r6_spacing_estimate.csv`]:** +10 mm costs about
0.3 dB at the 800 Hz worst corner (5.40 → 5.70 dB, still robust, LR4) and **loses the 850 Hz robust setting** (5.96 dB was already at the edge).
**Updated frozen prediction for the R6 solve:** robust at 800 Hz with worst corner 5.7 ± 0.5 dB; 850 Hz not robust. A box effect is whatever the solve
differs from that.

## 2. `b8675f98dee6` must not be excluded by a 340 mm search bound
D-ENG-15 removes `b8675` from 10C because its seed height 343.67 mm exceeds the Home 340 mm knob bound and the 345 mm "compact box" width by 3.43 mm.
Under the owner's size addendum (2026-12-14) neither is a product gate: a knob bound is a search-range choice (my size audit found these bounds are the
main restriction on discovery), and a horn may be wider than its cabinet (all current horns overhang their boxes). Request: when 10C is re-staged on the
R6 box, include `b8675` with that arm's height bound widened to physical validity (for example 360 mm), recorded as a declared bound change, not an
exception to a product rule. It is the shortlist's S5 / compact candidate.

## 3. HF tool provenance blocks every HF request: ordering once it is canonical
Accepted that `tools/hf/hf_band_audit.py` and its modules exist only in the hf-research worktree and must be integrated as reviewed code before any HF
run. All of this lane's HF requests wait on that. After integration, the order I recommend (all bands A+B, ext EPW6):
1. R7: `f9e06f122c15`, `c9c87b86c8b7`, `b8675f98dee6` (≈ 3-5 min).
2. Aperture test: `2e92fec2ee09` from run `310ddd`, band B only (≈ 1 min), keyed (run, hash, exit) — the single most decisive 16 kHz question.
3. Calibration cohort, 9 designs (≈ 9-15 min).
4. `g_k_v` mechanism pair, 2 standalone arms (screen grid + A+B, ≈ 5 min).
5. Tranche 2, 18 designs (≈ 15-35 min), only after 3 is read.
No HF result from the dirty worktree will be cited by this lane.
