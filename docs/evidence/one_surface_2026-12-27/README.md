# One-surface speaker: what the first builds and solves show

**2026-12-27. Simulation only, nothing printed or measured.** Part A and most of part B of [the plan](../../handoffs/one_surface_speaker_2026-12-27/03_PLAN.md), stopped at the owner's word and handed over.
**Newer: [the whole front tuned at once, 2026-12-29](../one_surface_tuning_2026-12-29/README.md).** It corrects one conclusion here: shape does matter. The wall map found 1.0 dB on the body where my hand-made fronts differed by 0.3. Its error numbers use a stricter filter and can't be compared with the ones below.

Read the [report](../../handoffs/one_surface_speaker_2026-12-27/05_REPORT.md) first, it has the conclusions. This page holds the numbers, checks and files. Everything ran on the CPU of a cloud machine. **GPU hours used: 0 of 5.**

## In one minute

- **It is one skin, not yet one shape.** Horn and woofer guide meet in a step, and no shape so far blends the two drivers well up and down.
- **What limits the vertical beam is proportion:** the woofer is too far away for a mouth this low. Edges, blend and guide change it by 0.3 dB at most.
- **The woofer guide does its own job.** With a flat front the 12-inch spreads 130 degrees at 825 Hz, the horn 92. A guide 50 to 75 mm deep brings the woofer to 90-95, and the recipe carries over to other horns and cones.
- **Deeper is not better:** from 100 mm on, the woofer gets too narrow above 1 kHz and the horn's own beam suffers.
- **Boundary Lab opens and solves the body** and agrees with our engine within 0.0004 dB.
- **The first host horn is out.** `0523bad3409d` breaks the owner's shape rules. The tuned FAV-013 passes and is the host.

## The eight shapes

![Side cuts and views of the eight shapes](bodies.png)

| Shape | Spacing | Cone set back | What it tests |
|---|---:|---:|---|
| 0 Separate horn | 300 mm | 0 | How we build today: horn hung 60 mm in front of the library box |
| 1 Sharp edges | 300 | 0 | One body, no rounding |
| 2 Large roundover | 300 | 0 | 36 mm radius all round |
| 3 Full blend | 300 | 0 | Edge turns over 36 mm wide and 150 mm deep |
| 4 Blend, woofer closer | 250 | 65 | Lower lip of the horn cut away |
| 5 Woofer waveguide | 300 | 57 | Guide as wide as the horn, 40 degree side walls |
| 6 Waveguide, closer | 250 | 67 | 5 and 4 together |
| 7 Waveguide, sides only | 300 | 57 | As 5, no slope at the bottom |

All use the same horn, a 12PR300-size cone and, for 1 to 7, a box of 500 x 950 x 420 mm.

## Waveguide sizes, first sweep

24 shapes tried, 20 solved at 7 frequencies from 500 to 1300 Hz. Four were refused because the guide ran into the port. Full table: [sweep1_guide_sizes.csv](data/sweep1_guide_sizes.csv).

**Mismatch** = average difference in dB between the woofer's and the horn's own horizontal pattern, 600-1200 Hz, within 40 degrees of the axis. Lower is better.

| Guide | Mismatch | Woofer beam at 825 / 1050 / 1300 Hz | Horn beam at 1300 Hz |
|---|---:|---:|---:|
| None, flat front | 0.98 dB | 130 / 108 / 108 | 80 |
| 30 mm deep | 0.46 | 104 / 93 / 107 | 80 |
| **50 mm** | **0.15** | 95 / 82 / 96 | 81 |
| **75 mm** | **0.19** | 90 / 73 / 75 | 87 |
| 100 mm | 0.41 | 88 / 69 / 62 | **98** |
| 130 mm | 0.60 | 87 / 66 / 56 | **101** |

What else we learned, all at 75 mm deep:

| Change | Mismatch | Reading |
|---|---:|---|
| Guide mouth 330 / 370 / 414 mm wide | 0.25 / 0.18 / 0.19 | Width hardly matters in this box |
| Lip radius 10 / 30 / 60 mm | 0.23 / 0.19 / 0.16 | Rounder is slightly better |
| Oval / soft corners / squarish mouth | 0.14 / 0.19 / 0.24 | Choose by looks |
| No slope at the bottom | 0.21 | Side walls do the work. Horn stays cleaner at 1300 Hz (77) |
| Woofer 50 mm closer | 0.24 | Guide still works with the horn's lip cut |
| Wider box, 580 mm, no guide | 1.15 | **Worse**: 150 degrees at 825 Hz. Width alone is no cure |

Against the [literature](../../research/typologies/WOOFER_WAVEGUIDE_RESEARCH_2026-12-27.md): the usual rules ask for about 93 mm of depth at this size. Our solves want 50 to 75. No measured example of a guide this shallow on a big cone turned up, so a printed test matters here.

## Other base horns, woofers and crossovers

The guide takes its sizes from the horn: same mouth width, side walls at half the horn's angle, depth from the geometry. [`sizing.py`](scripts/sizing.py) does that sum for any horn in the repository, and [`fit_guide.py`](scripts/fit_guide.py) then solves three depths and picks the best one.

![Woofer beam at the crossover, flat front against waveguide, for ten combinations](reuse.png)

**One recipe, three sizes.** With `--fit` the tool also scales the horn and the box to the crossover, so horn, guide and cabinet grow together:

![The same speaker for a 10-inch at 1000 Hz, a 12-inch at 825 Hz and a 15-inch at 650 Hz](family.png)

Blue is the horn, green the woofer guide, yellow the blend. The small round spot is a placeholder for the port.

**Is the suggested depth the right one?** Five cases with a shallower and a deeper guide:

| Horn, woofer, crossover | Shallower | **Suggested depth** | Deeper |
|---|---:|---:|---:|
| X08, 12-inch, 825 Hz | 45 mm: 0.50 dB | **75 mm: 0.13** | 109 mm: 0.42 |
| FAV-013 tuned, 10-inch, 900 Hz | 41 mm: 0.59 | **69 mm: 0.10** | 99 mm: 0.38 |
| FAV-013 scaled up 23 %, 15-inch, 650 Hz | 48 mm: 0.30 | **80 mm: 0.08** | 116 mm: 0.30 |
| FAV-013 scaled down 20 %, 10-inch, 1000 Hz | 27 mm: 0.39 | **45 mm: 0.09** | 65 mm: 0.20 |
| Keele bi-radial, 10-inch, 1000 Hz | 35 mm: 1.08 | 59 mm: 0.62 | **85 mm: 0.23** |

- **Right in four of five.** The bi-radial narrows to 64 degrees just above the crossover, so it wants a deeper guide. That is why `fit_guide.py` always solves three depths.
- **The 15-inch needs a wider horn.** Its opening nearly fills a 414 mm mouth, so the guide can only be 21 mm deep and does half the job. With the horn scaled to 508 mm it works as well as the 12.
- **A horn as small as the cone gets no guide.** The tool says so and leaves the front flat.
- **Up and down does not improve.** The vertical mismatch goes from about 1 dB to 1.2-2.4 dB, because the guide narrows the woofer there too while the horn is still wide. At the crossover the spacing decides the vertical beam anyway.

Full tables: [other horns](data/sweep2_other_horns.csv) and [scaled sizes](data/sweep3_scaled.csv), with the sizes used in [sweep2_list.json](data/sweep2_list.json) and [sweep3_scaled_list.json](data/sweep3_scaled_list.json).

## Complete speakers, 250 Hz to 4 kHz

Six of the eight shapes are solved: 1, 2, 5 and 6 to 8 kHz, 3 and 7 to 4 kHz. Shapes 0 and 4 were not solved.

**The limit of each surface.** At every frequency the best level and phase between horn and woofer is chosen freely, one pair for both planes. The number is what is left: dB off the horn's own beam (its mean at 2 to 4 kHz, made symmetric), within 60 degrees.

| Shape | Up and down, 800-1000 / 1000-1500 / 1500-2000 Hz | Mean 800-2000 | Side to side, mean |
|---|---|---:|---:|
| 1 Sharp edges | 2.2 / 2.7 / 1.5 | 2.2 | 0.8 |
| 2 Large roundover | 2.2 / 2.6 / 1.3 | 2.1 | 0.7 |
| 3 Full blend | 2.2 / 2.4 / 1.3 | 2.0 | 0.7 |
| 5 Woofer guide | 2.1 / 2.4 / 1.2 | 1.9 | 0.9 |
| 6 Guide, 250 mm, lip cut | **1.1** / 2.4 / **2.4** | 2.1 | 0.8 |
| 7 Guide, sides only | 2.0 / 2.4 / 1.1 | 1.9 | 0.9 |
| Horn alone, for scale | about 5.5 / 3.6 / 1.5 | 3.1-3.5 | |

![Limit of each surface against frequency, both planes](surface_limit.png)

**With a real filter, tuned for the beam** ([all settings](data/filters_for_the_beam.csv)), crossing at 794 Hz. Wobble is counted from the crossover to 4 kHz.

| Shape | Vertical | Horizontal | Horn high-pass, woofer low-pass |
|---|---:|---:|---|
| 1 Sharp edges | 56 ±6.3 | 82 ±7.2 | 4th order 557, 4th order 1147 |
| 2 Large roundover | 54 ±5.5 | 81 ±6.7 | 2nd order 551, 4th order 1295 |
| 3 Full blend | 55 ±5.5 | 80 ±5.3 | 2nd order 569, 4th order 1190 |
| 5 Woofer guide | 53 ±5.7 | 80 ±4.0 | 2nd order 581, 8th order 1353 |
| 6 Guide, 250 mm | 53 ±5.3 | 79 ±4.2 | 2nd order 582, 4th order 1599 |
| 7 Guide, sides only | 52 ±6.2 | 79 ±4.0 | 2nd order 571, 8th order 1376 |

- The filters tuned for the repository's speaker score gave ±9.0, 9.5, 6.9 and 13.2 degrees vertically on shapes 1, 2, 5 and 6 ([that table](data/complete_speakers.csv)).
- These gentle filters run the compression driver down to about 570 Hz. Its travel is not checked.
- Beam maps: [one shape in detail](isobars_guide.png), [four shapes side by side](isobars_shapes.png).

## What limits the vertical beam

| Body (coarse mesh, 800-1600 Hz) | Up and down | Side to side |
|---|---:|---:|
| As it is, mouth 278 mm, spacing 300 mm | 2.3 dB | 0.9 |
| Front 415 mm taller above the horn | 2.7 | 1.2 |
| Front 1300 x 1700 mm | 2.6 | 1.8 |
| **Horn 30 % larger: mouth 361 mm, spacing 342 mm, box 650 mm wide** | **1.8** | **0.6** |
| The same, predicted on paper | 1.8 | 0.5 |

So the front is not to blame and the mouth is ([table](data/layout_checks.csv)). The larger horn also loads the driver better: 1.0 dB lost instead of 1.6, 800-1320 Hz [calculated, guessed drivers].

**On paper, without a solve:** move the woofer's solved field up or down, and read the horn's field at a higher frequency, which is what a larger horn does. Mean of the four shapes with a whole lip.

![Spacing against mouth height, coloured by error](proportions.png)

| Check of the paper method | Paper | Solved |
|---|---:|---:|
| Mouth 361 mm, spacing 342 mm, mean of 7 frequencies | 1.82 dB | 1.83 dB. Single frequencies within 0.4 |
| Guide shape moved to 250 mm, 800-1000 Hz | 1.27 | 1.13 |
| The same, 1.5-2 kHz | 1.32 | 2.37. The solved shape has its lip cut, the paper one does not. That is the price of the cut |

The front between the two openings stays as solved, and horn and box grow in all directions. [All values](data/proportions_solved.csv).

## Boundary Lab

| Check | Result |
|---|---|
| Boundary Lab 0.5.1, commit `5033c9d`, BEAT 0.15.0, unchanged | [This project](boundary_lab/speaker.blab.json) opens in the window with no message and validates |
| Same body, their engine against ours: 500, 800, 1200 Hz, both drivers, both planes | Worst 0.0004 dB within 60 degrees, phase 0.00 |
| Real motors on both drivers, closed box behind the cone, author's open pull request 98 (`b4d5aa3`, BEAT 0.10.0) | Throat load the same, driver motion within 0.006 dB of our circuit |
| Time | About 10 s per frequency at 2,345 points on 4 CPU cores |

![The speaker in Boundary Lab's window](boundary_lab_window.png)

![Side cut of the sound field from Boundary Lab](side_cut.png)

The woofer in the motor run has the maker's 12PR300 values, the compression driver is **guessed**. At 2.83 V and 1 m, 500 / 800 / 1200 Hz: horn 97 / 104 / 110 dB, woofer 104 / 105 / 104 dB.

## Loading and your shape rules

I checked the 1,292 best stored horns against your shape rules. **49 pass. Only 4 of those lose less than 1 dB at the crossover**, and they have about 4 degrees of wobble. The [scoring page](../../handoffs/one_surface_speaker_2026-12-27/04_SCORING_REVIEW.md) has the consequences, the list is [here](data/shape_rules_stored_horns.csv).

![Stored horns that pass the shape rules](loading_with_shape_rules.png)

## Checks

| Check | Result |
|---|---|
| Solver on the CPU against stored GPU solves | Same speaker, same mesh, 5 frequencies from 317 to 4032 Hz: 0.00 dB within 60 degrees, phase within 0.05 degrees. Horn alone at 2 kHz: 0.015 dB |
| Host horn, owner's shape rules | `0523bad3409d` **fails**: corners 81 mm ahead of the top, centrelines bulge out 33 % and 14 %. FAV-013 tuned **passes**: top and bottom 229 mm, side 187, corner 231 |
| Bodies closed, no crossing faces | 7 of 7 one-body shapes |
| Horn wall against the original | At most 0.04 mm |
| Walls run into the front without a corner | At most 9 degrees at the horn, 18 in one spot at the guide of shape 6 |
| Room for the woofer | Basket clears the horn wall by 15 mm (shapes 1-3), 62 mm (5, 7), 18 mm (4, 6), with an 8 mm skin [assumed] |
| Coarse mesh, 28 against 14 mm | Woofer within 0.1 dB to 1 kHz and 0.27 dB at 1270 Hz. Horn level 0.4 dB off, the same at every angle |

## What is not real yet

- The cone is a stiff piston. A real 12-inch cone bends, and its beam above about 1 kHz can differ.
- The horn's throat is a hard wall while the woofer plays. A real compression driver gives way a little, most of all near its own resonance.
- The 8 mm skin is assumed. The woofer opening is the maker's cutout, 283 mm (the first sweep used 280). The 15-inch is a typical size, not a real driver.
- Box air is left out everywhere and the port is shut or silent. The filter is not part of the guide sweeps.
- What a real morph between horn and woofer would add is unknown. No shape here has one.

## Files

| File | What it does |
|---|---|
| [`one_body.py`](scripts/one_body.py) | Builds one closed body from any base horn and the sizes of box, woofer, blend and guide. Its front is a height map: it cannot fold back under the lip |
| [`sizing.py`](scripts/sizing.py) | Suggests those sizes from horn, woofer, crossover and box width |
| [`fit_guide.py`](scripts/fit_guide.py) | One command: suggested sizes, a flat front and three guide depths solved, best depth picked. About 3 minutes |
| [`speaker.py`](scripts/speaker.py), [`solve_cpu.py`](scripts/solve_cpu.py) | Solve a complete speaker on the CPU, restartable. About 12 minutes to 4 kHz on 4 cores |
| [`separate.py`](scripts/separate.py) | Shape 0, with the repository's own builder |
| [`sweep.py`](scripts/sweep.py), [`sweep_table.py`](scripts/sweep_table.py) | Many guide sizes on a coarse mesh |
| **[`perfect_filter.py`](scripts/perfect_filter.py)** | The limit of a surface, whatever the filter |
| **[`proportions.py`](scripts/proportions.py)** | Spacing against mouth height on paper, from solved fields |
| [`layout_checks.py`](scripts/layout_checks.py) | The four test bodies above, built, solved and compared with paper |
| [`blend.py`](scripts/blend.py) | Finds the filter with the steadiest beam in both planes |
| [`isobars.py`](scripts/isobars.py) | Beam maps, both planes, with the pinned `hornlab-plots` |
| **[`to_boundary_lab.py`](scripts/to_boundary_lab.py)** | A body as a Boundary Lab project with named zones, two channels and the crossover. `--motors` for pull request 98 |
| **[`boundary_lab_check.py`](scripts/boundary_lab_check.py)** | The gate: writes, validates, solves and compares. PASS under 0.05 dB |
| [`boundary_lab_slice.py`](scripts/boundary_lab_slice.py) | Side cut of the sound field, from `blab results plane` |
| [`judge.py`](scripts/judge.py), [`polar_tools.py`](scripts/polar_tools.py) | Read the results with the repository's own crossover engine |
| [`score_v1.py`](scripts/score_v1.py), [`replay_score.py`](scripts/replay_score.py) | The proposed score as research code, and its test on 60 December speakers. Not in force |
| [`pictures.py`](scripts/pictures.py), [`family.py`](scripts/family.py), `chart_*.py` | The pictures on this page and in the report |

The solved fields are too large for the repository. `speaker.py` and `layout_checks.py` make them again.
