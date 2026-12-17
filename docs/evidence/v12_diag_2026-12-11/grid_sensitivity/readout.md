# V12-A diagnostic replay (research only)

- schema: `v12_diagnostic_replay.v1`
- **research_only: true**
- **winner: null**
- **ranking: null**
- **weights: provisional**
- **manifest_frozen: true**
- cohort unit: **design_hash + response_content_sha256**
- A3 is **research-only / not dossier-exact**; `a3_raw` is the literal RMS_f(D) sensitivity
- grid sensitivity is an **every-other-sample resolution sensitivity**, not a ranking

## Scope

- manifest: `C:\Users\hunte\Hrns\hornlab-search\docs\evidence\v12_diag_2026-12-11\grid_frozen\frozen_manifest.json`
- manifest kind: `responses`; frozen: true; verified: true; expected_count: 12
- run dirs: 12
- responses loaded: 12
- unique design+digest identities: 12
- designs / statistical representatives: 12 / 12
- same-design different-response alternates (excluded): 0
- identical copies collapsed: 0 (0 identity group(s))
- errors: 0

### Provenance

- source_motion: normal=12
- distance_m: 10.0=12
- mesh_scale: 1.0=12
- quadrants: 1=12
- symmetry_plane: yz+xz=12
- backend: beat_cuda=12

All rows are finite-radius pressure at the meta distance (10 m in the current cohort) with an ideal normal source. Far-field convergence is not validated; this is not a driver-informed, excursion-limited or thermal measurement.

## Per-term support waterfall

| term | statuses | grid_support | decision_usable | n_freq median | n_dirs median | max gap oct | value mean | value median | n valid |
|---|---|---|---|---|---|---|---|---|---|
| A1 | valid=12 | dense=12 | None=12 | - | - | 0.2429 | 2.703 | 2.69 | 12 |
| A2 | valid=12 | SUPPORTED=12 | True=12 | 13 | 307 | 0.1926 | 0.5187 | 0.4882 | 12 |
| A3 | valid=12 | dense=12 | None=12 | - | - | 0.2429 | 1.016 | 0.9638 | 12 |
| A4 | valid=12 | SUPPORTED=12 | True=12 | 13 | 497 | 0.1926 | 0.004928 | 2.061e-05 | 12 |
| A5 | valid=12 | dense=12 | None=12 | 18 | 73 | 0.2429 | 0.8229 | 0.7884 | 12 |
| A6 | valid=12 | stored=12 | None=12 | 15 | - | 0.2429 | 0 | 0 | 12 |
| A7 | valid=12 | SUPPORTED=12 | None=12 | 13 | 4095 | 0.1926 | 0.6197 | 0.5446 | 12 |

Composite statuses: valid=12; COARSE_GRID terms: -

### Support reasons (top 5 per term)

- **A3**: 12x research-only: not dossier-exact; a3_raw is the literal RMS_f(D) sensitivity

## Values

| term | n | mean | median | min | max |
|---|---|---|---|---|---|
| A1 | 12 | 2.703 | 2.69 | 2.359 | 3.083 |
| A2 | 12 | 0.5187 | 0.4882 | 0.4065 | 0.6681 |
| A3 | 12 | 1.016 | 0.9638 | 0.8714 | 1.399 |
| A4 | 12 | 0.004928 | 2.061e-05 | 0 | 0.02895 |
| A5 | 12 | 0.8229 | 0.7884 | 0.7162 | 0.9803 |
| A6 | 12 | 0 | 0 | 0 | 0 |
| A7 | 12 | 0.6197 | 0.5446 | 0.3359 | 1.095 |

## Correlations

Metric sources: V12=v12_diagnostics.v1 (derived from the stored response), V11=recorded=12, F=derived=12, W1=derived=12

| pair | n | Pearson | Spearman | Kendall tau (no ties) |
|---|---|---|---|---|
| V12 vs V11 | 12 | 0.9213 | 0.965 | 0.8788 |
| V12 vs F | 12 | 0.9025 | 0.9371 | 0.8485 |
| V12 vs W1 | 12 | 0.9818 | 0.993 | 0.9697 |
| V11 vs F | 12 | 0.9204 | 0.979 | 0.9091 |
| V11 vs W1 | 12 | 0.8816 | 0.958 | 0.8485 |
| F vs W1 | 12 | 0.9285 | 0.9231 | 0.8182 |

## Top-10 overlap with V12 (ascending; lower is better)

| metric | k | n valid (V12) | n valid (metric) | overlap | union |
|---|---|---|---|---|---|
| V11 | 10 | 12 | 12 | 10 | 10 |
| F | 10 | 12 | 12 | 9 | 11 |
| W1 | 10 | 12 | 12 | 10 | 10 |

## Rank reversals vs V12

| metric | pairs | reversals | ties | reversal fraction | Kendall tau (no ties) |
|---|---|---|---|---|---|
| V11 | 66 | 4 | 0 | 0.06061 | 0.8788 |
| F | 66 | 5 | 0 | 0.07576 | 0.8485 |
| W1 | 66 | 1 | 0 | 0.01515 | 0.9697 |

## Leave-one-term-out (remaining weights renormalised)

Rows with a valid full composite: 12

| dropped | n | Pearson vs full V12 | Spearman vs full V12 | top-k overlap | top-k membership changed | n with W1 | Pearson vs W1 | Spearman vs W1 |
|---|---|---|---|---|---|---|---|---|
| A1 | 12 | 0.9425 | 0.8881 | 10 | 0 | 12 | 0.8755 | 0.8811 |
| A2 | 12 | 0.9931 | 0.993 | 10 | 0 | 12 | 0.9832 | 0.979 |
| A3 | 12 | 0.9961 | 1 | 10 | 0 | 12 | 0.9866 | 0.993 |
| A4 | 12 | 0.9999 | 1 | 10 | 0 | 12 | 0.9832 | 0.993 |
| A5 | 12 | 0.9919 | 1 | 10 | 0 | 12 | 0.9745 | 0.993 |
| A6 | 12 | 1 | 1 | 10 | 0 | 12 | 0.9818 | 0.993 |
| A7 | 12 | 0.9939 | 0.972 | 10 | 0 | 12 | 0.9763 | 0.965 |

## Grid sensitivity (dense 45x91 vs every-other-sample decimation)

**resolution_sensitivity_not_a_ranking** - applicable: 12, skipped: 0

- actual selected phi step: 7.9120879 deg
- nominal phi step: 8 deg
- actual seam (360 - phi_last): 11.868132 deg

Every-other-sample decimation theta[::2], phi[::2][:45], near but NOT an exact 23x45 replica: actual selected phi step 7.9120879 deg, seam 11.868132 deg, nominal 8 deg. It simulates what a coarser sampling saw on the same design; it is not a standalone measurement, a defect verdict or a ranking.

| design | run | A2 full | A2 decimated | A2 delta | A4 full | A4 decimated | A4 delta | A7 full | A7 decimated | A7 delta |
|---|---|---|---|---|---|---|---|---|---|---|
| 17c48dc2e794 | neck_08 | 0.4717 | 0.466 | -0.005657 | 4.121e-05 | 5.685e-05 | 1.564e-05 | 0.6346 | 0.6396 | 0.004949 |
| 2870baf962da | neck_10 | 0.5547 | 0.5465 | -0.008252 | 0.02895 | 0.01168 | -0.01726 | 1.033 | 1.046 | 0.01288 |
| 3f98f93672b6 | neck_12 | 0.6681 | 0.652 | -0.01619 | 0.001851 | 0.001695 | -0.0001558 | 0.4497 | 0.4478 | -0.001978 |
| 491e31b2f9b2 | neck_05 | 0.5713 | 0.5617 | -0.009577 | 0.0269 | 0.0132 | -0.0137 | 1.095 | 1.109 | 0.01379 |
| 4aeb12ac3967 | neck_01 | 0.4391 | 0.428 | -0.01111 | 0 | 0 | 0 | 0.4084 | 0.4126 | 0.004178 |
| 7aa1ffb55a07 | neck_06 | 0.5922 | 0.5785 | -0.01371 | 0.0003757 | 0.0003872 | 1.151e-05 | 0.4547 | 0.4551 | 0.0003823 |
| 81a44acc02dd | neck_07 | 0.6309 | 0.616 | -0.01491 | 0.001017 | 0.0009935 | -2.329e-05 | 0.443 | 0.4421 | -0.0009248 |
| 95bcb68425e2 | neck_04 | 0.4419 | 0.4389 | -0.002928 | 0 | 0 | 0 | 0.8027 | 0.8117 | 0.008949 |
| 987f53c6e9e8 | neck_09 | 0.4718 | 0.4676 | -0.004154 | 0 | 0 | 0 | 0.7347 | 0.7414 | 0.006688 |
| b1a2c5d0e204 | neck_11 | 0.5047 | 0.4912 | -0.01346 | 0 | 0 | 0 | 0.3359 | 0.3371 | 0.001261 |
| dd4dcdfd507e | neck_02 | 0.4712 | 0.459 | -0.01216 | 0 | 0 | 0 | 0.3585 | 0.3612 | 0.002736 |
| ef7bced7d883 | neck_03 | 0.4065 | 0.4029 | -0.003573 | 0 | 0 | 0 | 0.686 | 0.6934 | 0.007414 |

A4 subcomponent deltas (decimated - full):

| design | run | off-axis excess dB | detached fraction | interior deficit dB |
|---|---|---|---|---|
| 17c48dc2e794 | neck_08 | 5.214e-05 | 0 | 0 |
| 2870baf962da | neck_10 | 0 | 0 | -0.04933 |
| 3f98f93672b6 | neck_12 | -0.0005195 | 0 | 0 |
| 491e31b2f9b2 | neck_05 | 0 | 0 | -0.03915 |
| 4aeb12ac3967 | neck_01 | 0 | 0 | 0 |
| 7aa1ffb55a07 | neck_06 | 3.837e-05 | 0 | 0 |
| 81a44acc02dd | neck_07 | -7.764e-05 | 0 | 0 |
| 95bcb68425e2 | neck_04 | 0 | 0 | 0 |
| 987f53c6e9e8 | neck_09 | 0 | 0 | 0 |
| b1a2c5d0e204 | neck_11 | 0 | 0 | 0 |
| dd4dcdfd507e | neck_02 | 0 | 0 | 0 |
| ef7bced7d883 | neck_03 | 0 | 0 | 0 |

## Per-design representative rows (statistics cohort)

One row per design: the verify identity when one exists, otherwise the highest-frequency identity. Same-design alternates are excluded above.

| design | run | grid | V12 | A1 | A2 | A3 | A3 raw | A4 | A5 | A6 | A7 | V11 J | F | W1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 17c48dc2e794 | neck_08 | [45, 91] | 11.22 | 2.686 | 0.4717 | 0.954 | 4.648 | 4.121e-05 | 0.79 | 0 | 0.6346 | 8.949 | 2.702 | 9.285 |
| 2870baf962da | neck_10 | [45, 91] | 13.11 | 3.083 | 0.5547 | 1.399 | 4.774 | 0.02895 | 0.7162 | 0 | 1.033 | 13.89 | 3.517 | 10.47 |
| 3f98f93672b6 | neck_12 | [45, 91] | 12.24 | 2.841 | 0.6681 | 1.02 | 4.7 | 0.001851 | 0.9803 | 0 | 0.4497 | 9.525 | 2.841 | 9.881 |
| 491e31b2f9b2 | neck_05 | [45, 91] | 12.8 | 2.983 | 0.5713 | 1.287 | 4.861 | 0.0269 | 0.744 | 0 | 1.095 | 13.04 | 3.169 | 10.09 |
| 4aeb12ac3967 | neck_01 | [45, 91] | 9.992 | 2.359 | 0.4391 | 0.8714 | 4.916 | 0 | 0.7869 | 0 | 0.4084 | 7.458 | 2.359 | 8.036 |
| 7aa1ffb55a07 | neck_06 | [45, 91] | 11 | 2.554 | 0.5922 | 0.924 | 4.813 | 0.0003757 | 0.8678 | 0 | 0.4547 | 8.437 | 2.554 | 8.843 |
| 81a44acc02dd | neck_07 | [45, 91] | 11.61 | 2.694 | 0.6309 | 0.9702 | 4.75 | 0.001017 | 0.9236 | 0 | 0.443 | 8.884 | 2.694 | 9.35 |
| 95bcb68425e2 | neck_04 | [45, 91] | 11.33 | 2.707 | 0.4419 | 0.9656 | 4.677 | 0 | 0.7868 | 0 | 0.8027 | 9.377 | 2.895 | 9.239 |
| 987f53c6e9e8 | neck_09 | [45, 91] | 11.86 | 2.865 | 0.4718 | 1.018 | 4.567 | 0 | 0.7783 | 0 | 0.7347 | 10.18 | 3.262 | 9.879 |
| b1a2c5d0e204 | neck_11 | [45, 91] | 11.17 | 2.643 | 0.5047 | 0.962 | 4.796 | 0 | 0.9026 | 0 | 0.3359 | 8.304 | 2.643 | 9.071 |
| dd4dcdfd507e | neck_02 | [45, 91] | 10.55 | 2.496 | 0.4712 | 0.9112 | 4.848 | 0 | 0.8438 | 0 | 0.3585 | 7.762 | 2.496 | 8.539 |
| ef7bced7d883 | neck_03 | [45, 91] | 10.57 | 2.525 | 0.4065 | 0.9063 | 4.754 | 0 | 0.7547 | 0 | 0.686 | 8.278 | 2.525 | 8.613 |

### Representative provenance

| design | source_motion | distance_m | mesh_scale | quadrants | symmetry_plane | backend | n_dof | response_sha256 |
|---|---|---|---|---|---|---|---|---|
| 17c48dc2e794 | normal | 10 | 1 | 1 | yz+xz | beat_cuda | 4983 | eabc867947c5322c |
| 2870baf962da | normal | 10 | 1 | 1 | yz+xz | beat_cuda | 5426 | b0d2939365418d7d |
| 3f98f93672b6 | normal | 10 | 1 | 1 | yz+xz | beat_cuda | 4917 | dfa3027479272bcc |
| 491e31b2f9b2 | normal | 10 | 1 | 1 | yz+xz | beat_cuda | 5659 | e298199127956755 |
| 4aeb12ac3967 | normal | 10 | 1 | 1 | yz+xz | beat_cuda | 4479 | da0c47d9dfd8261e |
| 7aa1ffb55a07 | normal | 10 | 1 | 1 | yz+xz | beat_cuda | 4288 | 270016e6c8daef7e |
| 81a44acc02dd | normal | 10 | 1 | 1 | yz+xz | beat_cuda | 4767 | c77228c0ee3ab854 |
| 95bcb68425e2 | normal | 10 | 1 | 1 | yz+xz | beat_cuda | 5532 | 7c1af03d41289ade |
| 987f53c6e9e8 | normal | 10 | 1 | 1 | yz+xz | beat_cuda | 5284 | c552e14546125dde |
| b1a2c5d0e204 | normal | 10 | 1 | 1 | yz+xz | beat_cuda | 5120 | e023002114f36749 |
| dd4dcdfd507e | normal | 10 | 1 | 1 | yz+xz | beat_cuda | 4941 | 1b38915747ac090a |
| ef7bced7d883 | normal | 10 | 1 | 1 | yz+xz | beat_cuda | 5148 | 7757c4f3148ca12f |

## Caveats

- research_only: not an objective version, no winner, no ranking, weights provisional
- A4 detached-lobe power is above-threshold & not boresight-connected, weighted by normalised solid angle and linear power q=10**(D/10); the legacy all-outside fraction is a separate diagnostic (R03).
- A4/A2 frequency aggregation uses the actual stored in-band bins, no interpolation; the realised band and edge gaps are reported.
- A3 is research-only and NOT dossier-exact: Appendix A leaves r_Omega under-specified. The declared choice is E = D - <D>_f (A2 per-direction frequency mean removed); the literal RMS_f(D) variant is reported as a3_raw and is a sensitivity, not the term.
- A2/A4 support follows the preregistered rule: a mask with fewer than 12 actual directions or a grid step > 5 deg is COARSE_GRID; the value is reported but is not used for a promotion decision.
- A4 subcomponents use per-frequency directional weighted RMS followed by a log-frequency weighted RMS; the detached fraction also reports its integrated value. The 1% / 1 dB scales are initial references, not calibrated facts.
- Coarse-grid support is a declared sampling policy: hard refusal if one theta/phi step exceeds the full requested angular window; 'coarse' if fewer than ~5 samples span that window. It is not an acoustic threshold.
- A6 reuses home_w1_v1's equal-weight in-band load deficit for parity; it is not a new trapezoid weighting.
- A7 is on-axis-referenced full-sphere balloon DI. Listening-window sound-power DI, NACC and DI roughness are not computed; the on-axis DI slope is reported.
- An unresolved narrow lobe is not absent: the A4 support reports theta/phi steps and coarse-grid status, and a detached island narrower than one grid cell is not resolved by that stored balloon.
- Grid sensitivity is an every-other-sample decimation of the dense solve, near but not an exact 23x45 replica; it is a resolution sensitivity, not a coarse measurement and not a ranking.
- Current stored balloons are finite-radius pressure at the meta distance (10 m in this cohort) with an ideal normal source; far-field convergence is not validated and this is not a driver-informed, excursion-limited or thermal measurement.
