# 05 Handoff: continue the one-surface two-way

**For an agent coming in fresh. Written 2026-12-31 by the cloud Claude Code session on `claude/confident-pasteur-zvhwsf`, pull request 99.** You become the parent integrator: put your name and branch here, commit, push, compare the remote SHA, list what is left over.

**Goal:** a two-way in which horn, cabinet front and woofer are one smooth surface, crossing between 800 and 1000 Hz, with one constant beam in both planes. The owner picked **configurations 6 and 7**. They are drawn and meshed. **Neither has been solved.**

![6 and 7](figures/pursue.png)

## Before anything else: [assignment 06](06_FIND_THE_WORKFLOW.md)

The owner does not want another guess at spacing and crossover. First investigate what we did and which tools exist, research it, then propose one workflow that varies spacing, crossover and delay together, and how to make agents use it. [Everything known so far](06_FIND_THE_WORKFLOW.md). Treat 265, 240, 850 and 900 on this page as start values.

## Start with these two. The owner is not satisfied with them

> Owner, 31 December: "the vertical isobar chart for the combined response does not look good. I still think that you are not getting the axis to axis or center line to center line distance between the horn and the woofer correct."

**1. The up-and-down map of the sum is not good enough.** Look at [6](figures/isobars_6.png) and [7](figures/isobars_7.png), bottom right:

| What you see | Where (6) | What is known |
|---|---|---|
| Beam opens and leans down | 500 to 750 Hz | The woofer plays alone there. Its field comes from the old separate box with the horn hanging over it, so part of this may vanish or change in the real body |
| Hole above | +45 to +60 degrees, near 800 Hz | Horn and woofer cancel there |
| Lobe below | -50 to -65 degrees, near 1070 Hz, only 6 to 10 dB down | Same cause, other side |
| Pinch | about 1000 Hz, down to 48 degrees | |

**My "55 +-4 degrees" hides all of this.** It starts at 800 Hz and counts only the 6 dB edge. Judge by the whole map from 500 Hz up, holes and lobes included, and show the owner the map, not the number.

**2. The centre-to-centre distance is probably not right.** 265 mm (6) and 240 mm (7) are distances from the *driver's axis* to the *cone's centre*. The sound does not have to come from there:

| Check ([numbers](spacing_check.txt)) | Result |
|---|---|
| Distance the solved sound acts from, drawn 280 mm | 253 to 287 mm from 750 to 1130 Hz, but **299 at 635 Hz, 370 at 566, 428 at 504** |
| The mouth is not centred on the driver axis | It reaches about 135 mm up and 102 mm down in the middle, so its middle sits about 16 mm above the axis |
| Woofer moved on paper, 6 crossed at 850 Hz | Wobble 3.2 at 220 mm, **2.9 at 240**, 3.6 at 265, 5.1 at 290 |
| Same, 7 crossed at 900 Hz | 4.4 at 220 mm, **4.0 at 240**, 4.9 at 265 |

**A second session came to the same rule on its own:** 0.6 to 0.7 of a wavelength at the crossover. It uses [300 to 340 mm at 700 Hz](../waveshaper_and_plates_2026-12-30/07_TWO_WAY.md#spacing-how-far-apart-axis-to-axis) for a horn that is not shaped round its woofer. 6 and 7 cross higher, so they need less. Compare the two before you change anything. Its [delay rule](../../knowledge/claims/KH-068_woofer_delay_is_the_horn_path.md) matches ours too.

So 6 may want about 240 mm instead of 265. The lip has to rise about 25 mm more for that. But this is paper: it moves the old woofer field and leaves the front out. **Do this:** solve 6 and 7 as built, measure the acoustic centres of both sources from 500 Hz to 1.6 kHz, then sweep the distance (220, 240, 265 mm) with the lip refitted each time, and choose by the whole map. Treat 265 and 240 as start values, not as settled.

## The owner's rules, all binding

| Rule | In numbers |
|---|---|
| Woofer never tucked | 0 % of the cone hidden |
| **Mouth never in front of the woofer** ("or if it does, minimally") | 0 mm in 6 and 7. All 40 stored speakers have 60 to 130 mm: data only, never a proposal ([picture](figures/ruled_out.png)) |
| Distance first, then shape the horn round the woofer, then blend | One smooth skin, no step |
| Crossover 800 to 1000 Hz (wish: 700 to 1500) | |
| Horn and woofer really time-aligned, delay from the real geometry and filters | In step through the whole overlap |
| One constant angle, not a range | See [AGENTS.md](../../../AGENTS.md) |
| No solve without the owner's yes | "Do not do any testing or BEM" (30 December) still stands |

## 6 and 7

| | 6 | 7 |
|---|---|---|
| Woofer | 12-inch, 265 mm below the driver axis | 10-inch, 240 mm |
| Horn | Wrapped long throat, mouth 444 x 237 mm (middle), 244 mm deep. Wall: [npy](bodies/long_throat_wrapped_wall.npy) | Same |
| Cabinet, start values | 580 x 900 x 420 mm | 580 x 800 x 420 mm |
| Crossover, start | 850 Hz, 24 dB per octave Linkwitz-Riley both, same polarity | 900 Hz, same |
| **Woofer delay** | **0.68 ms** | **0.67 ms** |
| Beam up and down, 800 Hz to 4 kHz (estimate) | 55 +-3.6 degrees | 55 +-4.0 |
| Side to side at the crossover (estimate) | 94 degrees, horn 80 | 99 degrees |
| Basket to horn wall | 12 mm, tight | 15 mm |

![Sections](figures/plans.png)

**Delay, how it was found** ([numbers](time_align.txt), [picture](figures/time_align.png)): the horn arrives late by its depth from driver exit to the woofer's edge, 244 mm or 0.71 ms, and the woofer starts about 10 mm behind its edge. The solved phase of three stored speakers agrees with the tape measure within 0.03 ms. Add the path inside the compression driver, not known yet. Take off 0.03 ms for a listener at 3 m. 0.05 ms of error is harmless, 0.2 ms ruins the beam. **If the depth or the filters change, compute it again.**

## Files and commands

Everything is in one place now: pull requests 95 to 98 came in with 99. Nothing to export.

`ONE` = `docs/evidence/one_surface_2026-12-27`, `TUNE` = `docs/evidence/one_surface_tuning_2026-12-29`, `ZIPS` = `docs/evidence/two_way_solves_2026-12-29`, `HERE` = this folder. Run from the top of the repository.

| To | Command | State |
|---|---|---|
| Build the meshes for the solver | `python HERE/scripts/build_open.py ONE OUT/open12 open12 bands` (also `open10`, `open12_530`, `open10_530`) | Tested. Refuses a covered cone or a mouth in front |
| Change a size | `python HERE/scripts/build_open.py ONE OUT open12 12 '{"S": 260}'` | Tested |
| Delay and filters | `python HERE/scripts/time_align.py ZIPS` | Tested |
| Distance check | `python HERE/scripts/spacing_check.py ZIPS` | Tested |
| Pictures | `python HERE/scripts/pictures.py ZIPS TUNE` | Tested, needs pyvista |
| **Solve, only after a yes** | `python ONE/scripts/speaker.py OUT open12 open10 --bands=low,mid` | It finds the meshes. About 12 minutes per body on 4 cores to 4 kHz, by its own notes. Not run |
| Same ruler for the solve | `python HERE/scripts/time_align.py ZIPS OUT/open12 6` | Tested on a stored solve |
| Move the lip | `pull()` in `docs/evidence/reference_speaker_2026-12-14/scripts/pull_up.py` | Existing tool |
| Tune the whole front | `ONE/scripts/tune_surface.py`, with `ahead=0` (default is 30 mm) | Loads 6 and 7, not run on them |

Sizes live in [layouts_open.json](bodies/layouts_open.json), in the format of the run sheet's `layouts.json`. Python needs numpy, scipy, matplotlib, gmsh, pyvista; on bare Linux also libGLU.

## Next steps

| # | Step | Solves | Go on when |
|---|---|---:|---|
| 0 | **[Assignment 06](06_FIND_THE_WORKFLOW.md):** audit, research, workflow, integration | 0 | The owner likes the proposal and the map |
| 1 | Ask the owner for a yes to solve. Which layouts: the best of the map, 6 and 7 as drawn may lose | 0 | Yes |
| 2 | Solve both, 200 Hz to 4 kHz. Beam maps and delay from the real field | 2 | Compared with the estimate, map shown to the owner |
| 3 | **Acoustic centres and distance**, see the top. Refit the lip at 220, 240 and 265 mm | 2 to 4 | The map from 500 Hz up is clean, or the reason is known |
| 4 | Width: 580 against 530 mm. On an older body a wider front made the woofer wider side to side, 150 against 130 degrees at 825 Hz | 1 | |
| 5 | One wall map, 500 Hz to 2 kHz, `--fx=850`, `ahead=0`. Move the `799` limits in `tune_surface.py` down to 500 | 2 | Shows which zones matter |
| 6 | Three steps. Picture to the owner after each | 6 | Real gain at least half of the predicted one |
| 7 | Fine check to 12.7 kHz, real motors and box air in Boundary Lab, then print | 8 | |

## Mistakes already made, do not repeat them

1. Tucking the woofer, or hanging the mouth in front, because a score liked it.
2. Saying "800 to 1000 Hz is impossible". That came from forced equal slopes and a horn that was not wrapped.
3. Mixing time directions: stored fields run as `exp(-iwt)`, filters as `exp(+jwt)`. Conjugate one. `crossover_free.py` had this wrong until today.
4. Quoting delays "from in step" as if they were real milliseconds.
5. Trusting a beam number that starts at 800 Hz.
6. Trusting `system_best.py` (pull request 97) for the crossover: its vertical term is the horn alone from 2 kHz up.
7. The older [PC run sheet](../one_surface_gpu_2026-12-29/README.md) tunes tucked bodies. Do not start it.
8. Taking the 400 to 600 Hz of the [free DSP page](../../evidence/free_dsp_2026-12-29/README.md) as settled. See 6.

## Waiting for the owner

- [ ] Yes to solve 6 and 7.
- [ ] Yes to change the older PC run sheet to 6 and 7.
- [ ] Yes to fix seven scripts that look only in `runs/2026*` and miss every solve from 2027 on ([list](../../ISSUES.md)).
- [x] Pull request 99, with 95 to 98, goes to `main`: yes, 31 December.
- [ ] Before selling: the lip that follows the woofer is close to Meyer Sound's [US8406445][meyer], listed as active to December 2030. Not legal advice.

## Start prompt

```
Continue the HornFab two-way work: how to choose horn-to-woofer spacing, crossover and delay. Repo llevaachingada/Hornfab, start from the latest main. Make your own branch.

Read AGENTS.md, then in docs/handoffs/shape_tuning_roadmap_2026-12-31: 06_FIND_THE_WORKFLOW.md first, 05_NEXT_AGENT.md second.

Your job, in this order:
1. Investigate what the recent agents did and which tools we already have for spacing, crossover and delay. Begin with crossover_map.py of 14 December (docs/evidence/crowex_1in_system_2026-12-14): it already varies horn, box, spacing, position and crossover together and matched 126 of 134 real solves. Every recent agent missed it. Say what is valid and what is not. Check it yourself, do not trust the pages.
2. Research how this should be done.
3. Propose one workflow that varies spacing, crossover, delay, slopes and level together, quickly, so we know what is worth solving. Nothing locked in advance. Judge the whole beam map from 500 Hz up, both planes, not one number.
4. Propose how to build that into agent files, skills and start pages so every agent uses it. Show me before you change rules.

Extend an existing tool, do not write another one-off script. The solved cases crossover_map.py needs are only on my PC (system_runs/). If you work in the cloud, say what you need from there, or use the 40 solved speakers in docs/evidence/two_way_solves_2026-12-29.

My rules: woofer never tucked, horn mouth never in front of the woofer, one smooth surface from horn to cabinet front, horn and woofer truly time-aligned from the real geometry and filters. I want to cross between 800 and 1000 Hz if the map supports it. Configurations 6 and 7 are start shapes, their spacing is not settled, and the vertical beam map of horn plus woofer does not look good yet.

No solve without my yes. Show me maps and pictures, keep it short and plain.
```

[meyer]: https://patents.google.com/patent/US8406445B1/en
