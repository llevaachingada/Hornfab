# S2 review - `speaker_l_spk_v2` (owner in-phase delay rule)

Lane B, 2026-12-12. Reviews `speaker/S2_readout_v2.md`, `speaker/cases_v2/*.json`,
`hornlab_search/search/speaker_fitness.py` and `kappa_calibration_v2.json`. CPU only; no solver.
The v1 review is superseded and its numbers must not be reused.

**Verdict: S2 stays PENDING.** The score, re-score, cycle rule and kappa are internally coherent
and reproduce; the gate is `GRID`, which is not READY (PROTOCOL S item 3). No PASS is claimed.

## What the score does (verified in the code and one case)

`L_spk = 2.49*NBD_ON + 2.99*NBD_PIR + 2.32*R_PIR` over 300-8000 Hz after one common EQ, with the
horn delay fixed to the on-axis in-phase cycle at the selected fc (score id `speaker_l_spk_v2`,
cache schema `hornlab-speaker-fitness-cache-v2`). The 15-point search is fc x slope only; the free
delay sweep is diagnostic and cannot enter `L_spk`.

## 1. Phase at fc

The rule sets `tau_mod = -arg(W/H)(fs)/(2*pi*fs)` and then `tau = tau_mod + k/fc`, so the residual
on-axis phase at the sample frequency is zero modulo `2*pi*k`. That is verified arithmetically on
all 50 scored case files. The residual is not exactly zero only because the stored grid sample is
not the nominal fc at four fc values:

| nominal fc | stored sample | worst residual (selected cases) |
|---:|---:|---:|
| 800 | 800.00 | 0 rad |
| 900 | 897.97 | 0.008 rad (0.44 deg) |
| 1000 | 1007.94 | 0.034 rad (1.94 deg), `e3225da2241d__12in` |
| 1100 | 1131.37 | 0.02 rad |
| 1200 | 1198.65 | 0.02 rad |

No case has a residual larger than 2 deg, so the alignment target is met where it is claimed.

## 2. Cycle choice

`k = round((tau_gd - tau_mod)*fc)`; the cycle is a choice, not a boundary optimum. At the
**selected** point 48 cases have k = 0 and 2 have k = 1 (`FAV-009__10in`, `FAV-011__10in`, both at
800 Hz; their rounding fractions are 1.186 and 1.274, i.e. 0.19-0.27 cycles from the boundary).
The smallest selected-point margin is 0.164 cycles (`FAV-002__10in` at 900 Hz), so no selected
case sits near a cycle boundary. At *non-selected* fc the margin can be as small as 0.013 cycles
(`FAV-011__10in` at 1000 Hz), which is a fragility of the 1000 Hz point but does not change the
selected result; recorded, not a gate.

## 3. Pre-EQ dip (crossover nulls)

Recounted from the 50 case files (repeat excluded): **42 FAIL and 7 SCREEN_ONLY, 0 PASS**
(EPW6 17/5, EPW8 25/2). This is worse than v1 (10 FAIL / 27 SCREEN_ONLY on 37 independent cases).
The in-phase on-axis rule concentrates energy on-axis and does **not** remove vertical/oblique
crossover nulls. `L_spk` alone must never promote a speaker, and the SYS-18 status must be printed
with every candidate.

## 4. Re-scored results and identity

- 42 case names are scored in both v1 and v2 (the repeat and seven new queue cases are outside the
  common set). Identity is unchanged: same design hash, horn, box and standalone response for every
  common case; the only field change is the documented `installed_epw` correction for HOME-A/HOME-B
  (recorded 6.0 -> authoritative 8.0, same byte-identical mesh).
- Every v2 `signature.fields_mtime_ns` / `fields_size` matches the actual `fields.npz` on disk, so
  the re-score is reading the same stored fields.
- `L_spk` change (v2 - v1): median **+0.340**, mean **+0.273**, range **-0.415 .. +0.765**. fc
  changed 6/42 and slope changed 18/42 (mostly LR4 -> LR2). The rule is not a rescaling of v1; v1
  orderings and any v1 calibration are unusable.

## 5. Kappa

Re-derived independently from the 13 case files:

| quantity | recorded | re-derived |
|---|---:|---:|
| IQR(L_spk) | 0.08449175510432294 | 0.08449175510432294 |
| IQR(F) | 0.15034581943511216 | 0.15034581943511216 |
| kappa = 0.5*IQR(L)/IQR(F) | 0.28099136850555656 | 0.28099136850555656 |
| leave-one-out min / max | 0.271096 / 0.452596 | 0.271096 / 0.452596 |

The 13 calibration rows are 13 distinct design hashes (one row per horn), Home brief, 12-inch,
horn EPW 8, centred pose. This is the cohort the owner asked for and it is no longer contaminated
by pose duplicates. The leave-one-out span is 0.18 of kappa; the value is frozen but its resolution
is coarse, and that limitation is part of the record.

## 6. F vs L_spk after the re-score

S repeated the association on distinct horns (one row per design hash, no pose copies): Spearman(F,
L_spk) = **+0.01** (EPW6, n=11) and **+0.02** (EPW8, n=17). This replaces the withdrawn n=6
statement. It is reported, not concluded: F is a horn-only `home_w1_v1` fitness, `L_spk` is a
speaker metric, the samples are small, and the EPW8 set adds seven queue designs with no v1
reference. The day-0 loop ranks on `L_spk`; F is not a speaker predictor in this sample.

## 7. Why this is not a PASS

`GRID` is not READY. S's work item 3 (thin the 51-point library grid to the fewest frequencies
that keep every case's fc/slope shift within 0.05 of the common shift) is not finished, so the
v2 score is still measured on the 28-frequency installed grid and the grid id is not in the score
or cache identity. Signing S2 now would allow Queue 2 to compare scores across a grid change
(PROTOCOL §4: never compare scores across frequency grids, score ids, mesh policies or kappa).
When `GRID` is READY this review is re-run against the new readout; the checks above are the
template.

## Limits

- Above ~4 kHz the installed fields are the standalone horn spliced with one level offset, as in
  v1; NBD there is under-sampled. This is a property of the stored data, not of the delay rule.
- The 15-point fc x slope search is coarse; the runner-up delta is small in places and the
  free-delay diagnostic can be 0.11-0.76 L_spk better, but neither is a defect of the owner's rule.
- `L_spk` is a band-limited adaptation, not a published preference rating.
