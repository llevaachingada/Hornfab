# Home two-way goal (owner, 2026-12-08)

This replaces the goal in the first version of the Explorer alignment plan. Data: [results.json](results.json),
script: [steady_first.py](steady_first.py).

## The rule, in the owner's words

> "constant directivity but pinned to an angle that's within plus or minus 5 degrees so constant directivity at 49 would pass or
> 55 or 45 but it's not saying that something that varies randomly between 45 and 55 degrees should score the same at all as
> something that is actually constant directivity 47 or 50 or 51."

> "we were targeting more like 500mm width max" ... "controlling vertical [directivity] is equally as important" ... below that,
> "have that fall off slope on vertical coverage match with [the woofer]".

## What it means

| Part | Requirement |
|---|---|
| **1. Steadiness, first** | Each plane holds one angle. Measure the distance from the horn's *own* angle, not from 80 or 50 |
| **2. Angle, second** | That angle is free inside H 75-85 and V 45-55. A constant 46 equals a constant 50 |
| **3. H and V count equally** | Earlier briefs gave V half weight |
| **4. Size** | 500 mm wide at most. Height is a trade, below |
| **5. Below the vertical knee** | V widens smoothly, at a rate that follows the chosen woofer through the crossover. Not "anything goes" |
| **6. Loading** | Judged at the chosen crossover |
| **7. Driver size** | 1-inch, 1.4-inch and 2-inch horns get their own lists. With no driver filter, and for DI and aggregate analysis, include all |

**Height trade.** A taller mouth holds the vertical beam lower but moves the horn further from the woofer. By Keele's rule of
thumb, 50 degrees holds down to about 1.7 kHz with a 300 mm mouth and 1.3 kHz with 390 mm. Stacked over a 315 mm woofer frame,
the first vertical null at 900 Hz is near 38 and 33 degrees (two point sources, touching; analytic, not simulated). Rank on both.

**Crossover.** Not restated by the owner today. Use the recorded two-way plan: about 900 Hz, comparing 800-1100.

## What the current scorer does

The steadiness term measures the right thing but is too weak. Cost in J, with the proposed +/-5 degree brief:

| Beam | Vertical | Horizontal |
|---|---|---|
| Constant anywhere in the window | 0 | 0 |
| Random inside the window | **0.17** | 0.33 |
| Jumping edge to edge | 0.50 | 1.00 |

Coarse frequency grids alone move J by 0.13-0.49, so a wandering beam can tie with a constant one.

**Fix:** in Explorer, rank on steadiness directly, then angle, then the rest. For new searches, make a new brief identity with
equal H and V weight and a much stronger steadiness term. Starting point: `constancy` weight 2, tolerance 0.0625,
`cov_v_weight` 1, so a random 45-55 beam costs about 2.7 J. Test it on stored horns before any GPU run.

## What the library holds

33,760 stored solves have a size and cover the band. H is judged 900 Hz-8 kHz, V above 1600 Hz. Wobble is rms about the horn's own angle.

| Both angles in the window, and each plane's wobble within | 500 mm or less | 600 mm or less |
|---|---|---|
| 2 degrees | 0 | 0 |
| 3 degrees | **0** | 27 |
| 4 degrees | 22 | 188 |

Counts include near-copies. Best at 500 mm, all from the Dec 3 FAV-008 and R-OSSE work:

| Design | Size (mm) | H | V above 1.6 kHz | V at 900 Hz | Load 800-1100 Hz |
|---|---|---|---|---|---|
| `48a606bb82e8` | 400 x 330 x 251 | 76 +/-3.6 | 54 +/-2.8 | 108 | 0.55 |
| `9df2eed7d038` | 500 x 390 x 292 | 82 +/-2.7 | 53 +/-3.8 | 92 | 0.47 |
| `c428ea5e7e6a` | 500 x 390 x 282 | 79 +/-3.1 | 55 +/-3.6 | 91 | 0.52 |
| `521ba24f0c73` | 500 x 390 x 289 | 80 +/-2.9 | 56 +/-3.3 | 89 | 0.78 |

- **The starred horns mostly miss the 80 degree angle** (59-77), and 6 of 11 are wider than 500 mm. FAV-004 is the steadiest
  (H 63 +/-2.7, V 57 +/-1.1), at the wrong angle.
- **First woofer match:** in tonight's FAV-001 case the installed 12-inch cone is about 100 H x 118 V degrees at 900 Hz. The 500 mm
  horns are near 90 V there. One cabinet and one horn; the remaining cases will show whether it holds.

**Limits:** stored screen grids are coarse (about 3 points per octave), so wobble between points is unseen and 1 degree
differences are not rankings. Widths are the outermost -6 dB points.
