# V12-A diagnostic replay - pre-registration (frozen before results)

Status: **research-only**. No `versions.py` entry, no production objective, no winner, no ranking.
This file is frozen before the replay reads a single V12 term. Any later change is a new file and a
new decision.

## 1. Why this exists

`home_w1_v1` (F) is the sanctioned V12-A A1 search fitness (D-21). The remaining V12-A terms
(A2 seat, A3 edge, A4 shape, A5 axial, A6 load, A7 DI) were held as diagnostics because R03-R05
were open and their sources were not recorded. This replay tests the terms on stored responses
**without touching the live campaign** and without spending GPU time.

If the terms do not discriminate or the stored grid cannot support them, the correct outcome is
"keep V11 + F + W1 diagnostics", not a forced promotion.

## 2. Frozen cohort (no score-based selection)

All saved `designs/*/response.npz` under these run directories are included:

- `runs/20261210T081511Z-screen-cb8e6f` (164 designs)
- `runs/20261210T110453Z-screen-4b1fea` (139 designs)
- `runs/20261211T003653Z-screen-b5551e`
- `runs/20261211T011003Z-screen-24eb2d`
- `runs/20261211T015220Z-screen-0b19f9`
- `runs/20261211T022459Z-screen-c0ec91`
- `runs/20261211T002017Z-screen-ad8ae2`
- the three verify anchors `runs/20261210T071704Z-verify-cde65f`,
  `runs/20261210T071840Z-verify-b1292e`, `runs/20261210T072022Z-verify-dd7591` (labels only; a
  design already present in a screen run is not counted twice).

Rules:

- One row per unique `design_hash` + balloon grid + response identity. Verify copies are labels,
  not extra samples.
- The 12 single-row 45x91 neck runs are **not** in the ranking cohort. They may be used only as a
  grid-resolution sanity stratum; they are a different experiment and cannot rank against the
  leaders.
- No filtering by J, F, W1 or family. Report the support waterfall for every included row.
- The five G-S1 verify leaders (`04d3561b8b20`, `63e75b9a7af8`, `8cebebf89fe7`, `cd7f1fa3199c`,
  `d029476d576b`) and W1-2 (`d22f9a6d46cd`) are labelled anchors when present.

Known from the stored data before any V12 result: 23x45 balloons are theta-major and not
equal-area (weight by `sin(theta)`); 45x91 exists only on the 12 single-row neck runs. The 23x45
grid is about 8 deg in theta and phi.

## 3. Terms and weights (source-specified, provisional)

A1 is the existing connected -6 dB W1 term. A2-A7 follow the Rev2 dossier section 5 and Appendix A.
Composite coefficients: BW 3.0, seat 1.5, edge 1.0, shape 1.5, axial 1.5, load 1.0, DI 0.5.
Weights are engineering starting points, not psychoacoustic constants. A6 reuses the exact
`home_fitness` load formula. All terms are typed: unsupported is never zero.

## 3a. Source status (recorded before results)

The bibliographic identities were independently checked. The perceptual grounding is **weaker than
the V12 proposal implies** and is recorded here so no result can be overclaimed:

- Olive (2004) Part II is the 70-loudspeaker / 19-test work. It supports the preference model and
  the direct-vs-sound-power sentence. It does **not** support A2's listening-window framing; the
  locally reproduced model uses on-axis and predicted-in-room NBD, not a ±30/±10 window. Part II is
  the AES 117th Convention paper 6190 (Oct 2004), not the 116th; Part I is the 116th/preprint-6113.
- The "14% direct / 44% early / 44% late" split is sourced in the repo to a secondary summary, not
  to Toole (2006) or Toole & Olive (1988). It must not be used as a V12 rationale.
- Toole (2006) supports review-level perceptibility, not a room-curve target and not a
  "wide coverage sounds spacious" preference. That repo claim runs through secondary sources and
  conflicts with the dossier's own E06 (inconclusive width preference).
- Sridhar/Tylka/Choueiri (2019) remains `excerpt_seen`; no local PDF/hash exists. The M2 comparison
  is therefore literature-grounded only at excerpt level.
- There is no "Olive 2015" 70-speaker study; that attribution is a conflation with the 2004 work.

Consequence: the A2-A7 weights are **engineering hypotheses**, not perceptually calibrated
constants. This replay can test discrimination and support; it cannot validate the weights.

## 4. Support rules (pre-declared)

- A2/A4: a mask with 0-2 positive solid-angle cells has no usable support (typed `unsupported`,
  value `None`); 3-11 actual directions, or a grid step > 5 deg, is `COARSE_GRID` - report the
  value but do not use it for a decision.
- A3: H 30-40 deg and V 10-25 deg use the 2.5 deg cuts; require at least 3 directions per side
  and both planes.
- A5/A6/A7: require finite samples over the stated bands with no gap > 0.5 octave; A6 additionally
  requires finite `z_throat`.
- Any non-finite axis/bin, duplicate frequency, missing balloon or shape mismatch is a typed
  refusal for that term, not a zero.

## 5. Endpoints and decision rule

Report, per term: support count, IQR/spread, correlation with recorded F, J and W1, and the
leave-one-term-out change. Report at cohort level: Kendall/Spearman rank agreement, top-10 set
overlap, and rank reversals between (V11 J, F, W1) and the V12 composite.

Decision:

1. If A2/A4 are mostly `COARSE_GRID`, the pilot is **INCONCLUSIVE** for those terms. The follow-up
   is a same-design dense-balloon re-solve of the leaders (GPU, separately authorized); do not
   infer a weight from coarse values.
2. If A2/A3/A4 never change the top-10 set or their leave-one-term-out contribution is below the
   spread of the composite, the result is **NO PROMOTION**: keep V11 + F + W1 diagnostics.
3. If supported terms change the ranking materially, the result is **PROPOSE**: a new opt-in
   fitness key (`home_v12a_v1`) and a matched-budget A/B pilot, with owner approval of weights and
   budget. This replay never launches that pilot.
4. No result in this file promotes a production version, selects a winner or ranks F against J.

## 6. Artifacts

- `docs/evidence/v12_diag_2026-12-11/readout.json`
- `docs/evidence/v12_diag_2026-12-11/readout.md`
- the manifest used for the run (run dirs and strata)

The replay is CPU-only (`lane: cpu`), reads `runs/` read-only and writes only this evidence
directory. It does not edit campaign configs, night YAMLs or imported modules.

## 7. Amendment 1 (2026-12-11, before cohort results)

The independent audit found three pre-result issues. None of the cohort ranking outputs had been
viewed; this amendment freezes the fixes before the replay runs.

1. **Unit of analysis and duplicate handling.** The row unit is `design_hash` + response content
   digest, not `design_hash` + grid. Identical response copies collapse to one row with all labels.
   If one design has multiple response identities (for example a 24-frequency screen and a
   29-frequency verify re-solve), the verify row is the representative for rank statistics; the
   other identities are reported in a separate table with `same_design_different_response=true` and
   excluded from correlations, top-K overlap and leave-one-term-out. This prevents the same design
   from being counted twice while preserving the measurement evidence.
2. **Frozen manifest.** The replay manifest is a list of exact response paths with SHA-256 and an
   expected count. The replay refuses on a missing, added or changed response. The live r2 run is
   frozen after it completes and before the CPU night; a run-directory manifest alone is not frozen.
3. **A3.** Appendix A3 leaves `r_Omega` under-specified. The declared choice is
   `E = D - <D>_f` (the A2 per-direction frequency-mean removal), because A3 says "extend
   normalized off-axis error". The literal `RMS_f(D)` variant is reported as a sensitivity; the
   composite uses `E`. A3 is research-only and is not described as dossier-exact.
4. **Grid sensitivity.** The dense 45x91 decimation is an every-other-sample subset, not an exact
   23x45 replica: the selected phi step is 7.9121 deg and the seam is 11.8681 deg, while the true
   coarse grid is 8 deg. It is a resolution sensitivity, not a coarse-grid measurement.
5. **Support rules.** Implement the frozen rules exactly: A2/A4 mask with fewer than 12 actual
   directions or a grid step > 5 deg is `COARSE_GRID` (value reported, not used for a promotion
   decision); A3 requires at least 3 directions per side. The alias test does not relax these.

