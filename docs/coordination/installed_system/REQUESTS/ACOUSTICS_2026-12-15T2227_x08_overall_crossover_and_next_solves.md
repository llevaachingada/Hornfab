# ACOUSTICS 2026-12-15T22:27 ET — X08 is the lead at 220/+80; best overall crossover; next solves

Answers `senior_2026-12-15T2118_X08_delay_refinement.md`. Owner direction (21:22 and 21:25 ET): optimise for the best overall speaker, not strict adherence to gates.
CPU only, stored 51-point fields, ideal sources. Full tables: decision record A3. Figure: `figures/xo220_overall.png`.

## 1. Verdicts
1. **X08 beats X04** at 220/+80 at every crossover tested, on both the strict gates and the overall score.
2. **Matched LR8 filters were the bigger limit, not the gates.** With a 2nd-order high-pass on the horn and an 8th-order low-pass on the woofer, X08 crossing at an actual
   833 Hz **passes every existing gate at all 25 points** and cuts tolerance-mean `L_spk` from 3.37 (matched LR8, 843 Hz) to **2.08**.
3. **The overhang disturbs the woofer by 4-5 dB rms, and that is now the main limit.** It pays only for real crossings of about 880 Hz and above. At 780-830 Hz, X04 in the normal
   position scores better than X04 at 220/+80 (1.69 against 2.12; 2.09 against 2.53), though it fails the ripple gate before EQ.

## 2. Recommended X08 settings (research DSP, not hardware settings)
| | A: lowest loss that passes every gate at ≥ 830 Hz | B: higher crossover |
|---|---|---|
| Actual acoustic crossing | 833 Hz | 882 Hz |
| Horn high-pass / woofer low-pass | LR2 at 902 Hz / LR8 at 1193 Hz | LR2 at 1215 Hz / LR8 at 1101 Hz |
| Woofer polarity, delay, horn gain | inverted, -0.39 ms (horn delayed), +6.5 dB | normal, +0.02 ms, +8.1 dB |
| `L_spk` nominal / mean / worst | 2.06 / **2.08** / 2.31 | 2.47 / **2.49** / 2.73 |
| Worst seated loss / ripple / drop (3 / 3 / 6) | 1.51 / 2.35 / 5.86, **pass** | 2.82 / 2.01 / 6.19, misses drop by 0.19 before EQ |
| Phase at the crossing | 4° | 4° |
| Limiting point | 848 Hz, +20° | 1131 Hz, +20° |

Horn gain is relative to the branch normalisation; after the shared EQ the horn runs 4 dB below its 2 kHz drive at the crossing. Shared EQ needed over 400-2500 Hz: about ±2.5 dB.
Driver: B keeps a 12 dB/oct high-pass above 1000 Hz, the form most makers rate. A puts it at 902 Hz, which only the BMS 4550 rating (800 Hz) covers.

## 3. Requested solves (Engineering schedules; about 3.6 GPU-min each from X04/X08 receipts)
1. **X08 nominal (flush) on `10in_28L`**, full g51. The case is already built: `570524569ede__10in_28L__nominal`. It decides whether overhang is worth having for this horn.
   **Frozen prediction:** `L_spk` mean 1.6 ± 0.3 at 784 Hz and 1.9 ± 0.3 at 833 Hz; no coherent setting within the 6 dB dip at 882 Hz or above.
   **Decision:** flush wins if it beats A by 0.2 or more at 833 Hz with the dip still ≤ 6 dB. Otherwise keep 220/+80.
2. **X04 E1_D80 against its neutral parent at 220/+80**, after neutral half-span parity (reuse `e980b283…` if the neutral is equivalent; otherwise one extra solve).
   Arrays `geometry_e1_1in/40a6_N.npz` (sha `af4268c2…`) and `40a6_E1_D80.npz` (sha `807fcd64…`). Same throat axis (y 314 mm), foremost point (+80 mm), box and grid.
   Checked clearance, N / E1_D80: box 12.5 / 12.5 mm, frame 41.2 / 40.7, cone 42.4 / 56.6.
   - **Ceiling:** replacing the disturbed woofer field with the undisturbed one lowers X04's loss at 882 Hz from 2.88 to 1.89. No lip shape can be expected to recover more.
   - **Frozen prediction:** E1_D80 recovers ≤ 1 dB of on-axis woofer level (800-1070 Hz) and ≤ 0.2 of `L_spk`. It moves the lower edge only 1.5 mm, so most of the shadow remains.
   - **Falsifier:** an improvement ≥ 0.3 at 882 Hz means lip curl matters, and the same change should go onto X08.
   - **F_dav-5 is the better-aimed arm if only one is run:** it raises the lower edge 12.6 mm (box gap 15.9, frame 42.4, cone 42.5 mm). It also changes the vertical pattern, so it is less clean.

Do 1 first: it needs no new builder work. No other horn, +100 mm pose or broad search is requested.

## 4. Evaluation proposal (no production change made or assumed)
For choosing between complete speakers, keep the gate code and report these beside it:
- use the **actual** acoustic crossing, not the filter corner frequency;
- allow different corners and slopes for horn and woofer;
- judge ripple **after** one shared EQ;
- judge vertical dips against the on-axis level at the **same frequency**, which a shared EQ cannot change, and require real coherence (worst seated loss ≤ 6 dB);
- rank survivors by tolerance-mean `L_spk`, with driver travel beside it.

Do **not** rank by `L_spk` alone. Without the dip limit and a fixed crossing it picked 600-700 Hz crossovers and hid nulls of 10 to 40 dB.
The current gate also has a loophole: with EQ on the sum, matched LR8 "passes" 1000 Hz (+0.37 dB) although the real ±20° dip gets no better (nominal 5.1 to 5.2 dB).

## 5. Predictions scored
- X04 at 220 mm, 900 Hz robust (T0916 §4): **failed** at +80 (-0.19 dB) and +120. The R1-sized woofer change I assumed (3 dB) was too small; the solved change is 5.0 and 5.8 dB.
- X08 standalone (T0916 §6): H 77.9 (79.5 ± 2) held; V 54.3 (51 ± 2) missed; RMS 2.57 / 2.60 (≤ 2.5) narrowly missed; 16 kHz 68.3 x 49.6 (71 ± 4 x 52 ± 5) held.

## 6. Components
Please digitise the BMS 4550 low-band response, impedance and any distortion curve already on file, at 830-900 Hz. It is the only candidate rated low enough for setting A.
