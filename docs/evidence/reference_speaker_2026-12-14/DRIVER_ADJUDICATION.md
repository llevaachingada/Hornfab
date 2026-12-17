# Compression-driver adjudication for the shortlist (acoustics lane, 2026-12-14 23:12 ET)

> **Update 15 December 2026, 09:17 ET.** R1 is solved: an overhanging horn changes the woofer field by 3 dB rms, so any estimate here that combines overhang with an unchanged woofer field is
> withdrawn. Solved and robust so far: 800-850 Hz (12-inch R1 pose, 10-inch large box), 800 Hz only (compact 10-inch, flush). The affordable 1-inch route at 900-1000 Hz now rests on the
> queued 220 mm spacing solves (decision record A2.3). Flush estimates on the compact box read about 0.24 dB low.

Inputs: Components research `docs/research/compression_driver_measurements_2026-12-14/` (second pass: digitized Voice Coil, FaitalPRO, PRV, Celestion
curves; crossover feasibility matrix; crossover-quality table), this lane's installed robustness results (decision record §1.2, `data/robust_v2_gated.csv`,
`data/queue2/robust_q2.csv`) and HF evidence (`data/hf16k/`). Evidence classes kept separate: [maker] published rating; [bench] independent lab;
[solved] ideal-source BEM; [derived] arithmetic on those. No hardware claim; no purchase.

## 1. The constraint the installed simulations impose (solved, ideal source)
At today's horn-over-woofer spacings (≈ 344-368 mm, flush or R1-like poses) a woofer-to-horn crossover that survives ±0.05 ms / ±0.5 dB is found
**only at 800-850 Hz** (51-pt cohort: 16/5 of 33 cases; Queue 2 screen: 10/0 of 12) and very rarely at 900-950 Hz (LR8, high gain). Nothing at ≥ 1000 Hz.
So "which driver" and "where to cross" cannot be separated from spacing. Two consistent product routes exist:
- **Route L (low crossover, current geometry):** a driver that is clean at 800-850 Hz on an 80 x 50 horn.
- **Route H (higher crossover, new geometry):** cross at 1.0-1.6 kHz, which requires smaller centre spacing (R1 pose, lower-half flare F, cabinet top pocket)
  or a smaller woofer (8-inch) and is **not yet demonstrated** in any solved installed case.

## 2. Drivers against each route (maker minimum is protection, not quality)

| Driver | Exit | Maker min xo | Independent evidence | Route L (800-850) | Route H (1.0-1.6 k) | Price evidence |
|---|---|---|---|---|---|---|
| Faital HF1440 | 1.4" | 700 Hz [maker] | AudioHorn relative response, matched-output distortion, polars; best-of-samples caveat | **candidate** | yes | not acquired |
| 18 Sound ND1460A | 1.4" | 800 Hz [maker] | datasheet only | candidate, unverified | yes | not acquired |
| Faital HF146 | 1.4" | 900 Hz [maker] | vector sheet only | below at 800-850 | yes | not acquired |
| BMS 4550 | 1" | 800 Hz [maker] | datasheet only | **only 1" candidate**, unverified | yes | reverify |
| BMS 5530ND / 4552ND | 1" | 1000 Hz | 5530ND: Voice Coil bench (SPL, loaded/free Z, distortion at a declared level) | no | **yes** (5530ND best evidenced) | reverify |
| B&C DH450-8 | 1" | 1000 Hz, ≥ 2nd order | Voice Coil bench | no | yes | unresolved |
| PRV D290Py-B | 1" | 1000 Hz @12 / 900 Hz @18 | maker curves digitized; DIY report "usable near 1.2 kHz" | no | **yes, budget lead** (US$69.91) | verified retailer |
| Celestion CDX1-1720 / 1425, Faital HF108, 18 Sound HD1050 | 1" | 1300-2500 Hz | PWT + horn pairs (Celestion) | no | 1.5 kHz+ only (8-inch route) | mixed |

## 3. Coupled physics that decides between 1" and 1.4" exits [solved + derived]
- **HF width:** on the same Crowe-X body, the 25.4 mm exit holds H 74.9 / V 56.3 deg at 12.7 kHz against 62.8 / 58.8 for 36 mm (ideal source).
  Across 99 stored designs every 36 mm horn in the v2p, Crowe-X and rolled families is 36-44 deg at 16 kHz; a 1" exit is one of the few levers that moves this.
- **Loading at the crossover:** Re z (normalised) at 900 / 1200 Hz drops from 0.36 / 0.62 (36 mm) to 0.16 / 0.30 (25.4 mm) on that body.
  For the same acoustic output a lower Re z needs more diaphragm velocity: about sqrt(0.36/0.16) = 1.5x (+3.5 dB) at 900 Hz [derived; ignores the
  driver's own compression ratio and source impedance, which is why the L2 two-port correction in §3.5 matters].
- **Displacement vs crossover frequency:** at fixed output and fixed loading, diaphragm displacement scales as 1/f, so 900 vs 1200 Hz costs +2.5 dB of
  displacement; together with the loading drop on a 1" Crowe-X body, ≈ +5 dB at 900 vs 1200 Hz [derived].
- **Normalised directivity is not repaired by a driver scalar.** A measured PWT magnitude multiplies all angles equally at a frequency; only the source
  wavefront (curvature, exit modes) changes normalised polars. Celestion's two same-driver PWT/horn pairs give ≈ +5.7 dB horn loading, a per-maker,
  per-horn number, not a transferable constant.

## 4. Adjudication (prediction, to be tested; not a selection)
1. **Route L with a 1.4" driver (HF1440 class or ND1460A) is the only route consistent with every solved installed result today.** It inherits the 36 mm
   exit's HF narrowing (≈ 42 deg at 16 kHz on current horns), so it needs the HF geometry work (HF16K) rather than a different driver.
2. **Route H with an affordable 1" driver (D290Py-B, 5530ND, DH450) is the best-value product route if geometry can make 1.0-1.2 kHz robust.** It gains HF
   width from the smaller exit and avoids the 800 Hz displacement burden. The deciding evidence is installed, not driver: R1 (lowered pose) and the
   F-arm/cabinet-pocket spacing levers must produce a robust 1.0-1.2 kHz setting. If they cannot, Route H needs the 8-inch woofer.
3. **BMS 4550 is the single 1" driver that could bridge both routes** (800 Hz rating), and it has no independent data. It is the highest-value data gap.

## 5. Exact data requested from Components (request file T2313)
Matched conditions wherever possible: 80 x 50-class horn or PWT, LR4 high-pass, levels 95 and 100 dB at 1 m, H2 and H3 separately, 700-2000 Hz.
1. BMS 4550: any independent SPL / impedance / distortion; digitize the datasheet SPL and impedance plots (acquired, not digitized).
2. 18 Sound ND1460A: digitize the acquired datasheet plots; any independent distortion.
3. PRV D290Py-B: the original DIY PWT / multi-horn measurement (fixture, level, horn) and any distortion at 900-1500 Hz.
4. Faital HF1440: US price; the AudioHorn sample-variation statement in numbers.
5. Faital 8PR155: the missing record fields (`p_aes_w`, `cutout_mm`, `depth`, cone depth, Xmech) so an 8-inch installed case can be built.
6. Any published complex (phase) or multi-load impedance data for any candidate, labelled; no reconstructed phase.

## 6. Spacing sweep: is Route H reachable by lowering the horn? [estimate, `data/r6/spacing_sweep.*`]
Horn moved down at flush depth on each case's own woofer field (validated flush-pose estimator); below the legal flush limit this assumes a pocketed or
sloped cabinet top whose own diffraction is not modelled. Worst-corner SYS-18 drop at the 25 tolerance points (blank = not robust):

| Case | lowering | 800 Hz | 900 Hz | 1000-1100 Hz |
|---|---|---|---|---|
| dd78 / 10" | 0 | 5.40 | - | - |
| | 30 mm | 4.61 | **5.86** | - |
| | 60 mm | 3.92 | 5.01 | - (nominal passes, never robust) |
| 7432 / 12" | 0 | - | - | - |
| | 30 mm | 5.92 | - | - |
| | 60 mm | 5.09 | - | - |

**Consequence:** with these horns on 10"/12" woofers, **1.0-1.2 kHz is not reachable by lowering alone**, even 60 mm. **900 Hz becomes robust on the 10"
from about 30 mm lower**, which matches PRV D290Py-B's published 900 Hz rating at ≥ 18 dB/oct (an LR4 acoustic slope exceeds it) and HF146's 900 Hz.
So the affordable 1" route moves to **900 Hz on a 10" with a pocketed cabinet top**, or to an 8" woofer for 1.2-1.6 kHz. Route H at 1.0-1.2 kHz on 10/12"
would need a different horn vertical pattern near crossover (the F-arm family), not just placement. To verify: R1 (overhang lowering, 12") and one
posed 10" solve 30 mm lower once a pocket geometry exists.
