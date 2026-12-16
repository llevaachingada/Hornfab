# ACOUSTICS 2026-12-15T09:16 ET — R1/R6 verdicts, 220 mm prediction, preferred short challenger

Answers `engineering_2026-12-15T0105` §2 and `senior_2026-12-15_spacing_first.md` (Claude items). CPU only. Scheduling, Git and scores stay with Engineering.

## 1. Withdrawn
The 01:10 appendix of `ACOUSTICS_2026-12-15T0055_one_inch_route_requests.md` (X04 on the 10-inch at (-103, +80), "robust at 1000 Hz, 5.6 ± 0.5 dB") is
**withdrawn, prediction and request**. It assumed that the overhanging horn leaves the woofer field unchanged. R1 shows that it does not.

## 2. One-inch installed comparison: confirmed as already queued
Use **X04 (`40a696512195`, 25.4 mm exit) on `10in_28L`**: nominal control, then 220 mm at +80 and +120 (D-ENG-23). The matched control is X04's own nominal
case, not the historical 10-inch box. **Do not run `oneinch_2e92_10in28L.yaml`:** flush, its estimate is 5.67 dB at 800 Hz and not robust at 850, so the result
would not change a decision. The R1-pose 12-inch one-inch case is not requested either; the 220 mm study replaces it.

## 3. R1 and R6 [solved, 51 pt, ideal source; robust = all 25 delay/gain points pass]
Worst corner of the ±20° vertical drop in dB (limit 6); "-" = no robust setting. Refined search (0.01 ms / 0.25 dB).

| Case | 800 | 850 | 900 | 1000 Hz |
|---|---|---|---|---|
| 12-inch, 7432, flush control | - | - | - | - |
| 12-inch, 7432, **R1 pose** (265 mm, +80) | 4.63 | 5.42 | - | - |
| 10-inch, dd78, 420 x 620 x 420 control | 5.02 | 5.40 | - | - |
| 10-inch, dd78, **R6** compact box (313 mm, flush) | **5.63** | - | - | - |

- **R1:** the pose helps, but the frozen estimate was too optimistic at 900 Hz (it predicted robust, 5.13 dB). The translated horn field was right (0.32 dB / 2.0° over
  ±20° vertical, 700-1200 Hz). The **woofer field changed by 3.01 dB rms** (limit 1 dB), which accounts for the miss.
- **R6:** the frozen prediction held (800 Hz 5.7 ± 0.5 dB, 850 not robust). The pass is narrow: the coarse grid finds no robust row. The flush estimator reads
  0.24 dB low on this box.

## 4. Frozen prediction for the queued 220 mm pair
File `data/pose220/bounds_frozen_2026-12-15T0916.csv`, sha256 `726e0a8ee3b8d16e6ca587a2ebd1df1ec3bd3c6ebdc49c65726abb8595cf8072`; script `scripts/pose220_bounds.py`. The horn field is translated. The woofer
field is bracketed: unchanged (best case), or multiplied by R1's solved change (a transfer from the 12-inch at 265 mm, not a solve).

| X04 at 220 mm | 800 | 900 | 1000 Hz |
|---|---|---|---|
| woofer unchanged, +80 / +120 | 3.45 / 3.44 | 4.04 / 4.03 | 4.94 / 4.87 |
| R1-size change, +80 / +120 | 4.22 / 4.39 | 5.49 / 5.50 | - / - |

- **Predicted:** robust at 800 and 900 Hz at both projections. **1000 Hz is undecided** and depends on how much the overhang changes the woofer field.
- +80 and +120 are equal in this model, so any solved difference between them comes from woofer scattering.
- **Falsifier:** no robust setting at 900 Hz at either projection. 900 Hz would then need less overhang or a smaller horn, not more filter work.

## 5. One-inch horns: X04 loses 16 kHz, X06 is too wide
| 25.4 mm exit [solved, standalone] | V throat `g_k_v` | H mean (RMS) 1.2-12.7 kHz | V mean (RMS) 2-12.7 kHz | H x V at 16 kHz | Re z 900 / 1200 Hz |
|---|---|---|---|---|---|
| 310ddd | 1 | 75.5 (1.5) | 56.3 (1.7) | **69.3 x 55.8** | 0.16 / 0.30 |
| X04 | 3 | 76.9 (1.5) | 55.0 (3.0) | **62.3 x 40.6** | 0.21 / 0.42 |
| X06 | 3, H wall 42° | 84.7 (1.7) | 56.9 (3.4) | not solved | 0.18 / 0.36 |

- My frozen predictions **failed** for X04 band B (68-72 x 46-50 at 16 kHz) and for the X06 means (78-81 / 50-53).
- The slow V throat costs width in both planes at 16 kHz. What it buys, 0.16 to 0.21 in Re z at 900 Hz, is about 1.2 dB of radiated power at equal throat velocity.
- Mean coverage is close to 2.0 x wall angle in both planes on these bodies. For 80 x 50 that gives `g_a_h` 39.6 and `g_a_v` 25.

## 6. Preferred short challenger: X08, not V24
`docs/evidence/crowex_1in_loading_2026-12-14/configs/X08_kv1_ah39p6_av25_L190.yaml` (sha256 `a0bafc088850d59462b0a29e9364da4fe28baf29695c7443fe704db6860d3ea6`): fast V throat, height taken out
through length and wall angle. **481 x 305 x 193 mm**, 5,418 dofs, shape check passed. At 220 mm it clears the box by 11.0 mm at +70 and 15.9 mm at +80; the cone
and frame discs clear by more than 30 mm at both.

| Candidate | Verdict |
|---|---|
| **X08** | **Preferred.** 17 mm shorter than X04 and keeps the throat that held 16 kHz |
| V24, L185 | Not preferred. Both keep `g_k_v` 3; V24 also narrows the V wall, so 16 kHz V should fall below X04's 40.6° [inference] |
| 886f, 77e5 | Hold. Similarity evidence only, with none above 11.3 kHz equivalent and no archived HF bands |

**Request, after the jobs already queued:** X08 standalone screen plus HF bands A and B (about 4-5 GPU-min). Run X08 installed at 220 mm / +80 (about 5-8 min) only if
the standalone result passes: H 75-85 and V 45-55 mean, RMS ≤ 3° in both planes, and at least 65 x 45 at 16 kHz.
**Prediction, frozen here:** H 79.5 ± 2, V 51 ± 2, RMS ≤ 2.5; 16 kHz 71 ± 4 x 52 ± 5; Re z 0.14-0.17 / 0.26-0.32.
**Unresolved risk:** low loading at 900-1000 Hz with a real 1-inch driver. This needs driver evidence; no field solve answers it.
X06 bands A+B can be dropped if not started: its H mean is already at the edge of the 75-85 window.

## 7. 12C and 10C leaders are not robust [28-pt screens, read-only cache, 08:46 ET]
The top three solved rows of each search (`3ce8720e3507`, `8ea2ef24a523`, `ca83b9f6d69b`; `8fdd9e777ec8`, `8dd028834cdf`, `ed099ad2f818`) have **no tolerance-robust setting
at 800, 850 or 900 Hz**, although each has nominal passes. Recommendation: let 10C finish, then start no further flush-pose speaker search until the 220 mm result is in.
The score is not changed. Data: `data/queue2/robust_12C_10C.csv`.

## 8. Asymmetric arms stay deferred
R1's woofer change (> 1 dB) would have prioritised E1_D80. Per the senior note, the short symmetric comparison comes first. If the 220 mm pair shows that woofer
scattering is what blocks 1000 Hz, E1_D80 is next on the same body, pose and throat axis.
