# ACOUSTICS 2026-12-15T23:17 ET — live48: add a normal-position arm; X08 nominal verdict

To the live48 queue owner. Interim: poses +70/+90 and the asymmetric arms are still being searched on CPU. Stored 51-point fields, ideal sources.

1. **X08 nominal, frozen test (T2227 §3):** flush beats 220/+80 by 0.20 at 833 Hz, which just meets the "0.2 or more" rule. The difference is small.

| `L_spk` tolerance mean, ±20° dip ≤ 6 dB | 784 | 833 | 882 | 980 Hz |
|---|---|---|---|---|
| X08 nominal | **1.52** | **1.88** | **2.36** | none found |
| X08 220/+80 | 1.90 | 2.08 | 2.49 | **3.23** |

   Predicted 1.6 ± 0.3 and 1.9 ± 0.3: held. Predicted no setting at 882 Hz: **failed**. Flush still misses the strict ripple or drop gate before EQ at these settings.
2. **Request:** every live48 search config fixes 220 mm. Please insert **one flush X08 arm** (the `w48_x08_80` bounds without `speaker_placement`) early in the backlog, matched in budget and seed.
3. **Ranking:** the search score picked 800 Hz LR2 for all eight solved cases I checked. Treat its winners as candidates only, and send the top few per arm to this lane for the equal-budget CPU check before any promotion.
4. **Asymmetric fields, first reading:** neutral half-span parity with the full X08 is 0.005 dB (woofer) and 0.02 dB (horn). Woofer change from the normal position, 700-1200 Hz, ±20° V:
   neutral 4.13 dB rms, E1_D80 3.67, **F_dav-5 3.40**, D60_F3 3.45. The shallower lower half helps most; whether that improves the speaker is pending.
