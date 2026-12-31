# The 2023 paper: Celestion's team builds our two parts

2026-12-31. Read in full, 8 pages, text and charts. Start page: [README](README.md).
Labels: **V** read there, with page. **V~** read off a chart, so roughly. **C** calculated here. **I** inferred.

> L. MacDonald, J. Oclee-Brown, M. Dodd, J. A. Hargreaves, *Iterative Metric-based Waveguide Optimization*, AES 155th Convention, Express Paper 146, October 2023. [AES page](https://aes.org/publications/elibrary-page/?id=22300). [The PDF](library/MacDonald_et_al_2023_AES155_Iterative_metric-based_waveguide_optimization.pdf) is in the [library](library/README.md), with [snips of its charts](library/README.md#the-2023-paper-chart-snips). Copyright AES. The paper itself says that only its synopsis was peer reviewed.

## In one minute

- **This is the device we are after.** A 1.4-inch driver, a wave-shaper, then a horn split by rippled fins into 16 channels, 150 degrees wide. **V** p. 4, 5
- **Our plan's split is theirs.** "Each part (wave-shaper and horn) was optimized separately, using around 8 iterations" (p. 4). **V**
- **Even their optimized version holds only to about 12 to 13 kHz.** Our 16 kHz goal goes beyond what the makers show. **V** p. 6, 7
- **A plain cone behind a slot loads the driver badly.** That is a price of "no plates" we had not counted. **V** p. 6
- **Simulation only.** No part built or measured in this paper either. **V**

## Their numbers

| What | Value | Page |
|---|---|---|
| Input | Flat round wave from a 1.4-inch exit | 4, 5 |
| Wave-shaper size | About 36 mm in, slot about 225 mm tall and 25 wide, 175 mm deep, the last 55 mm straight. **V~** | 5, 7 |
| Its belly, seen from above | About 140 mm wide in the middle. **V~** The fat teal core again | 5 |
| Evenness at its slot | Under 1 dB to 9 kHz, under 2 dB to 12, **one narrow 14 dB peak at 12.3 kHz**, then 2 to 6 dB to 15. **V~** An ordinary wave-shaper: 5 dB with peaks of 14 to 38 | 7 |
| Horn | 16 channels, 150 degrees, ripples strongest right after the slot. Fins cut off where they get thinner than 1 mm | 5, 7 |
| Beam, side to side | At least 150 degrees at -3 dB to 12 kHz, pinched near 12 to 13. **V~** | 5 |
| Same with plain cone | Falls inside 150 degrees from about 7 kHz. **V~** | 5 |
| Driver load, normalised | Optimized: 0.85 to 1.27 from 900 Hz to 11 kHz, dip to 0.47 at 650 Hz. **Plain cone: 0.2 to above 2 between 600 Hz and 3 kHz.** **V~** | 6 |
| Dip at 600 Hz | Comes from the jump in area where the fins end. Moves with the fin dimensions. **V** | 6 |
| One-dimensional model | Fits their full model below 10 kHz. **V** | 7 |

**Where their limit comes from.** They blame the channel thickness (p. 7). **V** The numbers fit: 225 mm over 16 channels is 14 mm each, and half a wavelength is 14 mm at 12.2 kHz. **I** So for 16 kHz every channel must stay **well under 10.7 mm**, about 8, and 5.4 mm where it is rippled.

## The loop

Shape, steady-flow solve, compare way and area, correct ripple height, correct gap, solve again. All on the thin sheet, with the gap as a material property. Thicken once at the end, then check with sound (Figure 3, p. 3). **V**

| | Their bend, round 3 | Round 5 | Our rebuild, round 3 | Round 5 |
|---|---|---|---|---|
| Error of the way, against round 1 | -55.5 dB | -63.3 dB | -44 dB | -59 dB |
| Worst unevenness to 16 kHz | about 4.5 dB, 5 mm gap **V~** | about 2.4 dB **V~** | 1.3 dB, thin sheet | 1.0 dB |

The trend is the same. The absolute numbers differ because they do not say how they average along a ripple, and ours is my choice: over one ripple length ([loop.py](../../evidence/macdonald_method_checks_2026-12-30/scripts/loop.py)). **C**

**On our own shape the loop stalls. C**

| Ripples | One pass | Five rounds | |
|---|---|---|---|
| 4 | 3.6 dB | 4.3 dB | worst spot, 2 to 16 kHz, thin sheet |
| 5 | 2.0 | 2.3 | |
| 6 | 1.9 | 2.1 | |
| **8** | **0.7** | **0.6** | |

Straight run-in and run-out of 10 or 20 mm did not help. So for us the lever is **ripple length, not more rounds**. Eight ripples on 85 mm are 11 mm long and want a gap under 2 mm, which is too tight. That is the core trade of the waveshaper: **deeper part, or thinner and more passages.** Either the averaging rule or the shape family may also be at fault. An open point for the next agent.

## What it changes in the plan

| Plan said | Now |
|---|---|
| Repeat the loop until 2 dB and 1 mm | Repeat 5 to 8 rounds, but expect little from it alone. Sweep depth and ripple length first |
| Plates stay if they win 5 degrees of beam | **Beam and driver load** decide together |
| 16 kHz | Stays the goal. Channels of 8 mm or less everywhere. Expect trouble first where two sheets join |
| Nose: a hole | Their CAD picture shows a small cone inside the round entry and their model starts from a full disc, so it can be done. **How is not described** |
| Fin edges, no source | Cut off below 1 mm. The area jump at their end costs a dip in the load |
| Choose the area law by feel | Use a one-dimensional model of the whole chain first, driver to mouth |

## Slips in the paper

Figure numbers in the text are off by one from Figure 11 on: "Figure 12" for the impedance is 11, "13" is 12, "14 and 15" are 13 and 14. They call the device symmetric in two planes, but the fins nest the same way up (Figures 9, 10), so that holds for each stack of whole channels, not as a mirror. **I**
