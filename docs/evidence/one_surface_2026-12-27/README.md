# One-surface speaker: what the first builds and solves show

**2026-12-27. Simulation only, nothing printed or measured.** Runs part A and the start of part B of [the plan](../../handoffs/one_surface_speaker_2026-12-27/03_PLAN.md), plus the owner's new idea: shape the area round the woofer as a waveguide.
Everything ran on the CPU of a cloud machine. **GPU hours used: 0 of 5.**

## In one minute

- **The woofer waveguide works, and it can be shallow.** With a flat front the 12-inch spreads 130 degrees at 825 Hz, the horn 92. A guide 50 to 75 mm deep brings the woofer to 90-95.
- **The recipe carries over to other horns.** Same rules, four other base horns, three woofer sizes, 700 to 1000 Hz: the woofer lands within 10 degrees of the horn at the crossover in every case with room for a guide.
- **Depth is the knob that matters.** 30 mm does half the job. From 100 mm on, the woofer gets too narrow above 1 kHz and the horn's own beam starts to suffer.
- **One closed body works.** Horn, blend, woofer area and box close into one skin, for eight shapes, with the horn wall within 0.04 mm of the original.
- **The first host horn is out.** `0523bad3409d` breaks your shape rules. The tuned FAV-013 passes and is now the host.
- **Complete speakers are being solved.** Whether the better match also gives a better speaker is not known yet.

![Beam width of the woofer against frequency for four guide depths](waveguide_depth.png)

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

![Woofer beam at the crossover, flat front against waveguide, for eight combinations](reuse.png)

Is the suggested depth the right one? Three cases with a shallower and a deeper guide:

| Horn, woofer, crossover | Shallower | **Suggested depth** | Deeper |
|---|---:|---:|---:|
| X08, 12-inch, 825 Hz | 45 mm: 0.50 dB | **75 mm: 0.13** | 109 mm: 0.42 |
| FAV-013 tuned, 10-inch, 900 Hz | 41 mm: 0.59 | **69 mm: 0.10** | 99 mm: 0.38 |
| Keele bi-radial, 10-inch, 1000 Hz | 35 mm: 1.08 | 59 mm: 0.62 | **85 mm: 0.23** |

- **Right in two of three.** The bi-radial narrows to 64 degrees just above the crossover, so it wants a deeper guide. That is why `fit_guide.py` always solves three depths.
- **The 15-inch needs a wider horn.** Its opening nearly fills a 414 mm mouth, so the guide can only be 21 mm deep and does half the job.
- **A horn as small as the cone gets no guide.** The tool says so and leaves the front flat.
- **Up and down does not improve.** The vertical mismatch goes from about 1 dB to 1.2-2.4 dB, because the guide narrows the woofer there too while the horn is still wide. At the crossover the spacing decides the vertical beam anyway.

Full table: [sweep2_other_horns.csv](data/sweep2_other_horns.csv), sizes used: [sweep2_list.json](data/sweep2_list.json).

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
- The crossover filter, the box air and the port are not part of the guide sweeps.

## Files

| File | What it does |
|---|---|
| [`one_body.py`](scripts/one_body.py) | Builds one closed body from any base horn and the sizes of box, woofer, blend and guide |
| [`sizing.py`](scripts/sizing.py) | Suggests those sizes from horn, woofer, crossover and box width |
| [`fit_guide.py`](scripts/fit_guide.py) | One command: suggested sizes, a flat front and three guide depths solved, best depth picked. About 3 minutes |
| [`speaker.py`](scripts/speaker.py), [`solve_cpu.py`](scripts/solve_cpu.py) | Solve a complete speaker on the CPU, restartable |
| [`separate.py`](scripts/separate.py) | Shape 0, with the repository's own builder |
| [`sweep.py`](scripts/sweep.py), [`sweep_table.py`](scripts/sweep_table.py) | Many guide sizes on a coarse mesh |
| [`judge.py`](scripts/judge.py), [`polar_tools.py`](scripts/polar_tools.py) | Read the results with the repository's own crossover engine |
| [`score_v1.py`](scripts/score_v1.py), [`replay_score.py`](scripts/replay_score.py) | The proposed score as research code, and its test on 60 December speakers. Not in force |
| [`pictures.py`](scripts/pictures.py), [`chart_depth.py`](scripts/chart_depth.py), [`chart_reuse.py`](scripts/chart_reuse.py), [`chart_loading.py`](scripts/chart_loading.py) | The pictures on this page |
