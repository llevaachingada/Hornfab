# One surface, tuned as a whole: the method works, and tucking the woofer pays

**2026-12-29. Simulation only, on the processor of a cloud machine. 0 GPU hours.** What to run on the PC: [run sheet](../../handoffs/one_surface_gpu_2026-12-29/README.md). Why it is set up this way, options and sources: [basis](../../handoffs/one_surface_gpu_2026-12-29/01_BASIS.md).

## In one minute

- **The woofer can slide up behind the horn's lip, and it pays at once.** Same horn, same 500 mm box, woofer 50 mm closer: the up-and-down error drops from 2.38 to 1.41 dB before any tuning. The lip stays whole, 19 mm of material behind it, no ringing pocket.
- **Then the wall map tunes the whole front as one surface,** with horn, woofer and crossover judged together: **0.97 dB** in the 500 mm box, **1.00** in a 650 mm box with a 30 % larger horn. Twelve steps, every one predicted within 0.035 dB.
- **It shows in the beam maps** with plain filters: vertical beam 57 ±2.0 degrees from the crossover to 4 kHz (first round 54 ±4.5), and the side lobe below the axis falls from -6 to -13 dB.
- **500 or 650 mm?** Level up and down. The larger one is better side to side (0.66 against 0.83 dB) and loads the driver better (throat resistance 0.44 against 0.34 at 800 Hz). With plain filters its beam is 51 degrees tall, inside your window of 45 to 55. The smaller one sits at 57, two over. The larger one still lacks the two rules added last, see below. The smaller one is what you asked for in size.
- **What is left sits at the crossover itself,** 1.4 to 1.6 dB from 800 to 900 Hz on tuck, up to 2.3 on B. A lower crossover helps, closer drivers should too. That is the first job for the PC.

![Tuned bodies](views.png)

## Layouts, before and after tuning

Error = how far the finished speaker is off one steady beam (53 degrees up and down, 80 side to side), mean over 800 Hz to 2 kHz, in dB. True crossover at 800 Hz, nowhere steeper than 48 dB per octave, phase free but smooth. Every number is a real solve, 20 mm mesh.

| Layout | Box width | Up and down, as built | **Tuned** | Side to side, as built | **Tuned** | Diagonal, tuned | Steps, largest move |
|---|---:|---:|---:|---:|---:|---:|---|
| First-round body, woofer 300 mm below | 500 mm | 2.38 | **1.41** | 1.44 | **0.79** | 0.74 | 3, 35 mm |
| **tuck:** same horn, woofer 250 mm below, under the lip | 500 mm | 1.41 | **0.97** | 1.39 | **0.83** | 0.71 | 5, 40 mm |
| A: horn 30 % larger, woofer 342 mm below | 650 mm | 2.16 | not tuned | 0.91 | | | |
| **B:** horn 30 % larger, woofer 275 mm below, under the lip | 650 mm | 1.61 | **1.00** | 1.01 | **0.66** | 0.70 | 4, 40 mm |
| W3, tuned horn of the two-way work, woofer 230 mm below, under the lip | 500 mm | 2.48 | 1.69 after one step | 2.68 | 1.84 after one step | 0.92 | 1, stopped |

W3 opens towards its woofer on purpose, to 100 degrees at 900 Hz. That is the opposite of one steady beam, so it doesn't fit this goal.

![Error after every step](race.png)

Tuck's steps 4 and 5 don't lower the error. They pay for two rules added after step 3, see [what a cleaner shape costs](#what-a-cleaner-shape-costs). B has not paid yet.

![Side cuts, before and after](cuts.png)

- Same goal, same filter rules and same limits for all: box outline, throat loading, your shape rule for the horn's edge, no ripples, material behind the nose.
- **These numbers can't be set against the ones of 27 December.** Those let the filter choose any level at any frequency.

## Where the blend is decided

![Front view, colour shows where the wall changes the vertical blend](heat.png)

- **First-round body:** the strip between horn and woofer is twice as powerful, spot for spot, as the horn's wall, and five times the woofer guide.
- **Woofer tucked:** the horn's roof and floor near the mouth weigh as much as the strip.
- The lower front and the box edges do little, on both.

Predicted for layout B, one step, under an earlier and looser filter rule. Read the differences, not the values:

| Zones allowed to move | Up and down |
|---|---:|
| Woofer guide and strip only | 1.27 dB (from 1.38) |
| Plus the horn's wall | 1.12 |
| Plus front and box edges | 1.03 |

## Is the wall map right?

| Check | Result |
|---|---|
| The returned wave gives the same beams as the normal solve, horn and woofer, both planes, 850 Hz to 1.7 kHz | Within 0.03 dB and 0.6 degrees |
| Boundary Lab's wall pressures against our solver's | 0.003 % apart. All sources in one solve, 9 s per frequency instead of 75 |
| **Predicted against solved,** today's body, moves up to 13 mm (strip only) | 1.66 against **1.65** dB |
| Same, all zones, up to 16 mm | 1.15 against **1.21** |
| Same, up to 26 mm | 0.85 against **1.09**. Too far for one step |
| Steps of the runs above, 10 mm each | Twelve steps on three bodies: **within 0.035 dB**, 0.013 on average. On W3 the first step missed by 0.11 |

The twelve pairs were compared under the filter rule of the run. Afterwards I found that rule still let the woofer drop faster than 48 dB per octave between two neighbouring frequencies, closed the gap and rated every solved step again. That moved single numbers by up to 0.08 dB. The tables show the corrected ones.

## Plain crossovers and beam maps

Full solves from 200 Hz to 4 kHz, finer mesh above 1.2 kHz. Ordinary Linkwitz-Riley filters and a delay, no FIR. The horn's filter protects the driver at least as well as 12 dB per octave at 700 Hz, the HF1440's limit.

![Beam maps, first-round body, tuck and B](beam_maps.png)

**How the two drivers share the beam on tuck:** alone the horn leans up and the woofer leans down. Together they make one straight beam.

![tuck: horn alone, woofer alone, both together](beam_tuck.png)

| | First-round body | **tuck** | **B** |
|---|---:|---:|---:|
| Vertical beam, crossover to 4 kHz | 54 ±4.5 deg | **57 ±2.0** | **51 ±2.2** |
| Horizontal beam, same | 81 ±5.4 | **79 ±3.4** | **78 ±3.2** |
| Loudest beyond 45 degrees below the axis, 800-1000 Hz | -6 dB | **-13** | **-14** |
| Same, 900-1500 Hz | -6 | -12 | -11 |
| Horn filter, woofer filter | LR2 700, LR8 1425 | LR2 700, LR8 1425 | LR4 592, LR4 1317 |
| Polarity, delay on the woofer, horn level | -, -0.07 ms, +6.8 dB | -, -0.12 ms, +6.7 | +, 0.71 ms, +4.2 |

- Both cross near 710 Hz, because the search is free within a small window round the 750 Hz it was given.
- **The horn alone from 4.6 to 8 kHz** (7 mm mesh, 7,642 points): 82 ±2.2 by 56 ±1.3 degrees tuned, 79 ±0.6 by 54 ±1.3 as built. Side to side that is inside your window of 75 to 85. Up and down it is one degree over 55, with a peak of 59 at 7 kHz (57 as built).
- A narrow null stays at 40 to 60 degrees below the axis near 800 Hz. There is no lobe behind it any more.
- B opens abruptly up and down between 350 and 450 Hz with this filter. tuck is smoother there, but has a small step at 2.5 kHz on the lower side.

## What a cleaner shape costs

Predicted for layout B, one step, same looser filter rule:

| Rule added, layout B, one step | Up and down |
|---|---:|
| Nothing but the box outline | 0.90 dB |
| No ripples (seven times smoother) | 1.03 |
| And no corner of the horn ahead of its top edge | 1.03 |

Two more rules came from looking at the results:

| Rule | Why | Price, tuck |
|---|---|---|
| The front below the woofer held quiet | Left alone, the search dug a trough from the woofer to the port for almost nothing (see B in the picture) | Up and down 0.03 dB, side to side none. Holding **all** box edges would cost 0.1 side to side: the edges beside the horn matter there |
| The horn alone is heard up to 8 kHz | Without it the horn opened from 79 to 89 degrees side to side at 4.6 to 8 kHz. With it 82 | Side to side 0.05 dB, up and down none |

Without the edge rule the search pushed the horn's corners 16 to 34 mm ahead of the top. With it they stay within 3 mm, at no cost.

## How steep, how low

The tuned **tuck** body, same surface, different filter limits. Up and down, dB:

| Crossover | 24 dB per octave | 48 | 96 |
|---|---:|---:|---:|
| 700 Hz | 0.90 | **0.83** | 0.83 |
| 750 Hz | 1.11 | 0.85 | 0.83 |
| 800 Hz | 1.17 | 0.97 | 0.86 |

**Steep and low wins.** 48 dB per octave needs DSP. 700 Hz is the lowest the HF1440 allows. Errors between the drivers matter little: 1 dB changes the result by up to 0.1, 15 degrees by up to 0.2.

## What is not real yet

- Stiff cones, ideal drivers, no box air, port shut. No print, no microphone.
- 20 mm mesh up to 3.2 kHz, 7 mm from 4 to 8 kHz. Nothing above 8 kHz was solved.
- The filter in the loop has free phase. Plain filters are the second check, see above.
- One horn family (FAV-013) and one other horn (W3). One goal. The nearest good shape, not proven to be the best one.

## Files

| File | What |
|---|---|
| [`tune_surface.py`](../one_surface_2026-12-27/scripts/tune_surface.py) | **The loop:** mesh, one Boundary Lab solve with all sources, wall map, step, repeat |
| [`one_body.py`](../one_surface_2026-12-27/scripts/one_body.py) | The builder, now with `fold=1`: the guide follows the horn's lip and runs back under it |
| [`apply_move.py`](../one_surface_2026-12-27/scripts/apply_move.py) | Puts a finished move on a finer mesh, checks it, writes an STL |
| [`wall_map.py`](../one_surface_2026-12-27/scripts/wall_map.py), [`wall_step.py`](../one_surface_2026-12-27/scripts/wall_step.py), [`wall_map_boundary_lab.py`](../one_surface_2026-12-27/scripts/wall_map_boundary_lab.py) | The first proof: our solver, Boundary Lab, zone by zone |
| `bodies/` | Mesh, sizes and finished move (`x.npy`) of every layout. `w3_2_wall.npy` = tuned horn W3 of the two-way work |
| `data/` | Every solved step as numbers, plus the cloud's results for runs 2 and 5 of the run sheet (`cloud_*.json`) |
| [`scripts/pictures.py`](scripts/pictures.py) | The pictures here |
| [`scripts/gpu_map.py`](scripts/gpu_map.py) | Unchanged copy from the two-way work (pull request 97): the multiplication of two wall pressures |
