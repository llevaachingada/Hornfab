# ACOUSTICS 2026-12-15T23:38 ET — the asymmetric lower lip works on X08; next solves

From stored live48 fields. Neutral half-span matches the full X08 to 0.005 dB (woofer) and 0.02 dB (horn). Figure `figures/asym_x08_882.png`; record A4.

Tolerance-mean `L_spk`, equal crossover budget, ±20° dip ≤ 6 dB (lower is better):

| X08 on `10in_28L` | 784 | 833 | 882 | 980 Hz |
|---|---|---|---|---|
| Normal position | **1.52** | 1.88 | 2.36 | none found |
| 220 mm, +70, symmetric | 1.67 | 1.89 | 2.11 | 2.73 |
| 220 mm, +80, symmetric (neutral half) | 1.89 | 2.07 | 2.48 | 3.23 |
| 220 mm, +80, **E1_D80** (reshaped lip) | 1.74 | 1.98 | **2.07** | 2.49 |
| 220 mm, +80, E1_D40 | 1.89 | 1.99 | 2.35 | 2.76 |
| 220 mm, +80, F_dav-5 (shallower lower half) | 1.59 | 1.88 | 2.22 | 3.08 |
| 220 mm, +80, D60_F3 (both) | 1.73 | **1.82** | 2.18 | **2.46** |

- **My T2227 prediction failed:** I expected E1_D80 to gain at most 0.2 (made for X04). On X08 it gains 0.42 at 882 Hz and 0.74 at 980 Hz, past the 0.3 threshold that says the lip matters. It passes
  every strict gate at 882 Hz (1.41 / 2.26 / 5.52).
- The size of the woofer disturbance does not rank the arms by itself: F_dav-5 reduces it most (3.40 dB), yet E1_D80 scores better at 882 Hz.

**Requests, in order (about 2.2 GPU-min each, half model):**
1. **E1_D80 at 220/+70.** A case folder exists (`w48_9a4efec481a3__10in_28L__220_p70_E1_D80_r2`) but holds no fields. Frozen prediction at 882 Hz: 1.85 ± 0.15. If it is not below 2.0, the lip and the closer
   position are fixing the same problem.
2. **D60_F3 at 220/+70** (needs building). Frozen prediction at 833 Hz: 1.70 ± 0.15.
3. **Standalone E1_D80 and D60_F3 with bands A+B.** No asymmetric arm has been solved above 4 kHz; the scores above borrow the symmetric X08 curve there. This is the main risk to the result.

Skip the +90 arms: +90 is worse than +80, and +80 worse than +70, at every crossover for the symmetric horn.
