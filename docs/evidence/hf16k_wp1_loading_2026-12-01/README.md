# HF16K WP1 - actual loading consequences of the Track C pinch (2026-12-01 late)

Senior WP1: reuse the 2026-11-27 driver-coupling and reflection infrastructure; compare p65, p60, c2 and neutral with
complex impedance, equal-voltage and equal-output scenarios, electrical power, modelled diaphragm motion, transfer
phase and crossover-region behaviour. "The increased radiation resistance of p65 is potentially beneficial. Do not
classify it as acoustic failure based on standard deviation alone."

Tool: `analyze_loading.py` (this folder) -> `loading.json`. It calls `hornlab_search.driver.coupling.couple` /
`same_acoustic_target` and `hornlab_search.metrics.reflection.port_reflection` unchanged, over stored `response.npz`.
CPU only. No new solve except one dense c2 arm (below).

**All driver parameters are the [inferred] bracket models from
`docs/evidence/throat_loading_coupling_2026-11-27/coupling_pilot/REPORT.md`** (HF1440-class: Re 6.8 ohm, Sd 10 cm^2,
Mmd 1.5 g, fs 600 Hz, Qms 3, Bl 12 T*m, Le 0.08 mH; HF200-class: 5.6 ohm / 12 cm^2 / 1.8 g / 500 Hz / 11 T*m).
They are not measured HF1440/HF146 properties. With Sd 10 cm^2 against a 10.2 cm^2 throat the bracket model has ~1:1
compression, so **absolute SPL and efficiency are not calibrated** (about 13 dB low for a real 1.4 in driver); only
arm-to-arm ratios are used below. xmax, AES power, chamber volumes and two-port calibration remain unresolved and are
reported in every coupled result.

## Inputs
| arm | 4-16 kHz run | dense 300-8000 Hz run |
|---|---|---|
| neutral `tb1_n` | 20261201T205748Z-d05e90 | 20261202T002022Z-adfc77 |
| c2 `c2_p75h25` | 20261201T215300Z-28561b | **20261202T010330Z-e30e60** (new, 1 job, 2544 dofs, 30 s) |
| p65 `c5_p65h25` | 20261201T222615Z-4e3f3e | 20261202T001825Z-3484f1 |
| p60h25 `c6_p60h25` | 20261201T234231Z-a2f35d | 20261202T001923Z-64cae7 |

Same geometry/brief; the dense arms differ only in `solve.freq_grid` (300-8000, 1/12 oct) and `rear_res_factor` 4.
Compared within the same driver model and interface (area-equivalent 35.888 mm), never across brackets as an absolute.

## 1. Equal voltage (2.83 V rms) - HF1440-class bracket

| arm | 4-8 kHz ReZ / SPL / V for 104 dB | 8-12.7 kHz | 12.7-16 kHz |
|---|---|---|---|
| neutral | 1.029 / 96.8 dB / 6.57 V | 1.017 / 92.6 dB / 10.68 V | 1.021 / 88.9 dB / 16.10 V |
| c2 | 1.036 / 96.9 / 6.53 | 1.008 / 90.1 / 14.31 | 1.011 / 89.0 / 16.09 |
| p65 | 1.038 / 97.1 / 6.40 | 1.009 / 90.0 / 14.46 | 1.013 / 89.0 / 15.89 |
| p60h25 | 1.039 / 97.2 / 6.35 | 1.010 / 90.0 / 14.48 | 1.013 / 89.0 / 15.99 |

HF200-class bracket gives the same pattern within 0.2 dB / 0.05 ReZ.

## 2. Crossover region (dense grid) - Re(Z) mean / detrended ripple / SPL at 2.83 V / V for 104 dB

| arm | 0.3-1 kHz | **1-2 kHz** | 2-4 kHz | 4-8 kHz |
|---|---|---|---|---|
| neutral | 0.141 / 0.027 / 85.4 / 39.1 | **0.861 / 0.041 / 100.3 / 4.42** | 1.072 / 0.017 / 100.9 / 4.07 | 1.029 / 0.001 / 96.8 / 6.56 |
| c2 | 0.212 / 0.073 / 86.1 / 38.4 | **1.533 / 0.193 / 102.6 / 3.34** | 0.910 / 0.071 / 100.1 / 4.48 | 1.036 / 0.056 / 96.9 / 6.53 |
| p65 | 0.224 / 0.074 / 86.2 / 38.2 | **1.548 / 0.211 / 102.6 / 3.33** | 0.898 / 0.068 / 100.0 / 4.51 | 1.038 / 0.063 / 97.1 / 6.40 |
| p60h25 | 0.229 / 0.075 / 86.3 / 38.2 | **1.554 / 0.219 / 102.6 / 3.33** | 0.894 / 0.067 / 100.0 / 4.52 | 1.038 / 0.064 / 97.2 / 6.34 |

Raw std versus detrended (the WP0.5 distinction): at 1-2 kHz p65 raw std is 0.285 and detrended 0.211, so most of the
spread is a genuine ~1-octave-wide feature, not a monotone trend. At 4-8 kHz raw 0.061 / detrended 0.063 (trend-free).

## 3. What the numbers say

1. **The increased radiation resistance is real and sits at 1-2 kHz**: 0.86 -> 1.55 acoustic ohm (normalised), i.e.
   **+2.5 dB in Re(Z)**. At equal voltage that is +2.4 dB output, and it needs 1.1 dB *less* drive for the same SPL.
   This is the potentially beneficial effect the senior named - it is not a defect.
2. **Its cost is a crossover-region tilt and ripple, not a failure**: detrended Re(Z) ripple rises 0.04 -> 0.21 (5x),
   the band above (2-4 kHz) loses ~0.9 dB of resistance (1.07 -> 0.90) and ~0.9 dB of output, so the horn gains a
   **~3.3 dB tilt between 1-2 and 2-4 kHz** plus a systematic **-16 deg phase** in 1-2 kHz (range -21..+4). A crossover
   has to absorb that; it is a design constraint, not a reason to reject the pinch.
3. **The 8-12.7 kHz change is NOT loading.** Re(Z) is 1.017 -> 1.009 (unchanged), yet equal-voltage output drops
   2.6 dB and the equal-output drive rises 10.7 -> 14.5 V. So the pinch trades HF pressure/coverage for width there;
   no amount of driver matching recovers it. Keep this separate from the loading discussion.
4. **4-8 kHz is neutral** on both counts (ReZ 1.029 -> 1.038, SPL +0.3 dB, drive -0.2 dB).
5. **Excursion does not bind within this model**: peak 0.007 mm at 4-8 kHz on 2.83 V, ~0.02 mm at the 104 dB target.
   With xmax unresolved and a bracket driver, this is not a safe-SPL statement.
6. Reflection diagnostics (`port_reflection`) are computed per arm as proxies only (`proxy_only`, sparse grid,
   `port_mode_verified=False`); no reflection conclusion is drawn from them here.

## 4. What would settle it (not done)
A measured complex impedance and on-axis SPL of one real 36 mm driver on p65 and on the neutral body would replace the
whole bracket. Until then the 1-2 kHz benefit/tilt is an [inferred] consequence of the modelled load, and every
absolute level above is bracket-dependent.

## 5. Limits
- One radial source model (piston), no exit mode here; WP0's bracket covers the source axis separately.
- No thermal compression, no nonlinearity, no two-port calibration.
- The [inferred] driver Sd/Bl set the absolute acoustic power; only ratios are reported.
