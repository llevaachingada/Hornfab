# Two-way with a 12-inch: baseline, tools, workflow

2026-12-31. The owner wants the next agent to **start optimizing**. This page holds what we already know, which tools work, and the order to do it in. Start page: [README](README.md). Every assumption behind it, with a test: [08_ASSUMPTIONS](08_ASSUMPTIONS.md).
Labels: **solved** = one of our stored solves, simulation. **calculated** = arithmetic on those. **published**. **guess**.

## The assembly

![Every part, labelled](figures/assembly_labelled.png)

![Next to Celestion's](figures/assembly_next_to_celestion.png)

![Over the 12-inch, to scale](figures/assembly_over_12inch.png)

- First-pass sizes, **not optimized and not solved as a whole**. The core and the plate ripples come out of the method, the nose is drawn by hand. Sizes: [assembly.json](data/assembly.json).
- The project's shape checker (`tools/horn_sections.py`) gives no warnings: top and bottom sit 12 mm ahead of the sides.
- Redraw it: `python scripts/assembly_shape.py a.npz` (scikit-fem), then `python scripts/assembly_draw.py a.npz OUT` (pyvista). About 15 seconds.

## Owner's rules for this speaker

| Rule | Date |
|---|---|
| **The horn's front edge never sits ahead of the box.** Flush or behind | 2026-12-31 |
| **Move the horn forward or back, and the delay moves with it** | 2026-12-31 |
| The woofer is never tucked under the horn's lip, nothing in front of the cone | 2026-12-31, [pull request 99](https://github.com/llevaachingada/Hornfab/pull/99) |
| Crossover between 700 and 1500 Hz where the shape allows it | 2026-12-31, same |
| 80 x 50 degrees, one constant angle, steady to 16 kHz, opening toward the 12-inch near the crossover | 2026-12-30 |
| Compare no plates, flat plates and corrugated plates. Show cuts before big runs | 2026-12-30 |
| Top and bottom edges never behind the sides, corners never ahead of the top | [AGENTS.md](../../../AGENTS.md) |

The first rule retires the positions of our solved speakers: B1 was solved 60 mm ahead of the box. Their fields are still good as a yardstick.

## Spacing: how far apart, axis to axis

**Start value, not locked: 330 mm, crossed near 700 Hz (300 to 340).** The owner wants spacing, crossover and delay varied together before anything is solved: [assignment 06](../shape_tuning_roadmap_2026-12-31/06_FIND_THE_WORKFLOW.md). Calculated from the solved B1 and 12-inch, horn moved back flush, delay corrected ([script](scripts/spacing_sweep.py), [all numbers](data/spacing_sweep.csv)):

| Spacing | In wavelengths at 700 Hz | Up-and-down beam, 600 to 2000 Hz | Error against one steady beam |
|---:|---:|---|---:|
| 280 mm | 0.57 | 52 to 76 degrees | 1.65 dB |
| 310 | 0.63 | 50 to 70 | 1.90 |
| 320 | 0.65 | 48 to 67 | 1.97 |
| **330** | **0.67** | **46 to 66** | **2.04** |
| 340 | 0.69 | 46 to 64 | 2.10 |
| 365 | 0.74 | 44 to 64 | 2.24 |

- **Rule of thumb:** 0.6 to 0.7 of a wavelength at the crossover. Error grows slowly, about 0.1 dB per 15 mm.
- **What sets the minimum:** half a 12-inch frame (158 mm) plus half the horn (157) plus 5 is 320 mm with one shared front. With a separate horn on today's box it is 330, because the box top sits 170 mm above the cone's centre.
- **Closer needs a lower horn:** every 10 mm less mouth height buys 5 mm. It also costs up-and-down control.
- Crossed at 750 Hz, 330 mm still works (44 to 72 degrees). Crossed at 800 or 850 Hz the beam opens to 106 and 136 degrees somewhere in the band.

## Delay: follows the geometry

**Delay the woofer by the time the sound needs inside the horn.**

> woofer delay = (driver exit to horn edge along the sound path + how far the edge sits behind the box) / 343 m/s, minus 0.03 ms, plus the path inside the real driver

| Case | Woofer delay |
|---|---:|
| **Ours, edge flush:** path 20 + 88.4 + 124.7 = 233 mm | **0.65 ms** + driver |
| Every 10 mm the horn moves back | + 0.03 ms |
| Every 10 mm the horn moves forward | - 0.03 ms |
| Listening at 3 m, ears level with the horn: the woofer is 18 mm further away | - 0.04 ms against the 10 m of our solves |

- **Checked on five solved speakers:** with each channel made flat first, one delay fits from 600 to 1000 Hz, and it is 0.02 to 0.04 ms less than the drawing says ([script](scripts/delay_check.py), [output](data/delay_check.txt)).
- **Why it works, published:** a driver behaves as its own minimum-phase response plus pure travel time (Purifi). Linkwitz-Riley filters assume both sources sit in one plane, so the nearer one has to be delayed, or the beam tilts toward the later one (Rane Note 160).
- **What a wrong delay does,** B1 at 330 mm and 700 Hz, calculated:

| Mistake | On axis at 700 Hz | Beam points |
|---|---:|---|
| None | 0 dB | straight, within 2 degrees |
| Horn moved 60 mm forward, delay not changed | -0.7 dB | 10 degrees down |
| Horn moved 60 mm back, delay not changed | -0.7 dB | 8 degrees up |
| No delay at all | **-17 dB** | a hole straight ahead |

- With the delay corrected, 60 mm forward or back changes the beam by only 0.01 dB. So the edge can go flush for looks at no cost here. The change in edge reflections is not in that number.
- **Traps:** `phase_delay_tau` in `speaker_score.py` reads the raw phase of ideal sources and gives 0.23 ms for B1 instead of 0.49. Make both channels flat first. Unequal slopes (24 and 48 dB) need extra delay on top, so start with equal ones.
- **On the real speaker:** set the calculated value, measure both ways at the listening spot, fine-tune within about 0.1 ms, then flip one polarity. The deepest hole at the crossover means the delay is right.

## The numbers to beat: horn B1 over the 12-inch

Solved at 280 mm, 60 mm ahead of the box, 420 x 620 x 420 mm. Full angles, 6 dB down:

| Hz | Horn, side to side | 12-inch, side to side | Horn, up and down | 12-inch, up and down | Driver load, 1 = full |
|---:|---:|---:|---:|---:|---:|
| 599 | 107 | 154 | 178 | 180 | 0.19 |
| 713 | 92 | 135 | 138 | 132 | 0.26 |
| 800 | 89 | 124 | 134 | 119 | 0.42 |
| 898 | 83 | 118 | 118 | 136 | 0.76 |
| 1008 | 76 | 108 | 81 | 146 | 1.06 |
| 1270 | 75 | 106 | 68 | 97 | |
| 1600 | 78 | 79 | 58 | 76 | |

- **A real 12-inch is narrower than this model.** The B&C 12NDL88 is 3 dB down at 30 degrees from 900 Hz in a lab test, an ideal piston only from about 1360. With that shift it is about 118 degrees at 720 Hz, 93 at 850 and 76 at 1000. That makes the match with an 80 degree horn better than the table shows.
- **Our two yardsticks disagree. Always report both:**

| B1, crossed at | 440 Hz | 590 | 705 | 833 | Says |
|---|---:|---:|---:|---:|---|
| Whole-speaker score with free DSP, lower is better | **2.42** | 2.97 | 3.83 | 4.70 | Cross low |
| Same speaker, crossed at | 475 Hz | 600 | 700 | 800 | |
| Error of the up-and-down beam, 800 to 2000 Hz, dB | 2.38 | 1.92 | **1.70** | 1.82 | Cross at 700 |

  The score weighs response on axis and in the room. It looks at the horn's own beam only and leaves loading out. The owner wants 700 Hz or higher, so the second row leads and the first is a check.
- **Loading is the open wound at 700 Hz.** B1 has 0.26 there. The bare slot without plates gave 0.10 at 800 Hz in one rough run (commit `c7f59f23`, not checked). In Celestion's 2023 paper the finned horn held 0.85 to 1.27 from 900 Hz, a plain cone behind the same slot swung from 0.2 to above 2. **This may be the real reason to keep the plates.**
- **Drivers, published:** FaitalPRO HF1440 rated from 700 Hz, with one third-party report of a burnt coil at 750 Hz and high level. B&C DCX464 and BMS 4594, coaxial, from 300 Hz. More in the [feasibility matrix](../../research/compression_driver_measurements_2026-12-14/CROSSOVER_FEASIBILITY_MATRIX.md) and [1.4-inch drivers](../../evidence/driver_crossover_2026-12-08/README.md).
- **Bass, box model:** 12NDL88 in 50 litres tuned to 45 Hz reaches 45 Hz, 111 dB at 40 Hz. FaitalPRO 12PR320 in the same box reaches 60 Hz.

## Tools

**Run** = I ran it on 2026-12-31 on Linux. Pull requests 97 and 99 are on `main` now. Restoring the stored solves writes many files, so do it in a copy:

```
git fetch origin main
mkdir -p scratch/pr97
git archive origin/main docs AGENTS.md tools hornlab_search | tar -x -C scratch/pr97
python scratch/pr97/docs/evidence/two_way_solves_2026-12-29/solves.py restore
```

Packages: `numpy scipy matplotlib scikit-fem pandas pyvista pyyaml`. **Tested the same evening from a fresh copy with a fresh environment:** the scripts here, `verify.py`, `match.py`, `crossover_replay.py`, `system_best.py`, the box and the shape check all ran, numbers identical. Only `place.py check` also needs the project's own mesher ([how](01_WHAT_WAS_TRIED.md#run-it-again)).

| Question | Tool | Lives in | State | Watch out |
|---|---|---|---|---|
| Spacing and crossover | [spacing_sweep.py](scripts/spacing_sweep.py) `ZIPS` | here | Run | Moves a solved field, no new solve |
| Same, more cases | [crossover_free.py, time_align.py, spacing_check.py](../shape_tuning_roadmap_2026-12-31/05_NEXT_AGENT.md#files-and-commands) | main | Run | They replace `crossover_replay.py`, which is gone |
| **Spacing, position and crossover in one map** | [`crossover_map.py`](../../evidence/crowex_1in_system_2026-12-14/README.md), December | main | Not run, needs the PC's solved cases | Closest existing tool, see [assignment 06](../shape_tuning_roadmap_2026-12-31/06_FIND_THE_WORKFLOW.md) |
| Delay | [delay_check.py](scripts/delay_check.py) `scratch/pr97` | here | Run | Needs numpy, scipy, pandas |
| Is the place legal? | `place.py check HORN 12 310 330` | main | Run | Puts the horn 30 to 105 mm **ahead** of the box. Not allowed any more |
| Same on `main` | `tools/system/pose.py` | main | Read, not run | Wants a full mesh of the horn |
| Is the cone in the open? | `free_view.py` | main | Read, not run | Takes one-surface bodies only. Ours is in `assembly.json` |
| Does the horn match the woofer, both planes? | `match.py` | main | Run, 2 s | 800 to 1500 Hz only |
| Quick check with a real woofer | `quick_two_way.match` | main | Run | Its loading limit of 0.7 suggests 883 Hz for B1 |
| Box, bass, port | `quick_two_way.bass` | main | Run | `tools/bassbox.py --driver` can't find the 12-inch files. Load them with `load_woofer(name, directory='examples/systems/driver_ts')` |
| Best DSP for a solved speaker | `system_best.py run NAME` | main | Run, 30 s per search. Gives 2.42 for B1 as stored | Read the two yardsticks above |
| Shape rules | `tools/horn_sections.py`, `check(inner)` | main | Run | |
| Solve a complete speaker | `place.py solve` on the PC, or the CPU route in `field_first_2026-12-29/scripts/wrap/` | main | Not run | The PC route needs its GPU |
| Which wall spot does what | [ADJOINT_METHOD](https://github.com/llevaachingada/Hornfab/blob/claude/eloquent-mendel-inyaoo/docs/knowledge/ADJOINT_METHOD.md), `tune12.py` | main | Not run | Steps of 1 mm near the driver |
| Level-only match, slopes of the beam | `compatibility.screen_xo_bands`, `angular_match` | main | Loaded, not run | Ideal piston as woofer |
| Crossover studies, assembly preview | `python -m hornlab_search.system.cli --help` | main | Help only | Screening, never a pass |

## How to split the work

Nobody can solve 4 mm gaps, 16 plates and a box in one go. Cut it at three surfaces and hand the sound over from one to the next.

| Piece | From, to | Model | Hands over |
|---|---|---|---|
| 1 | Driver exit to slot | Thin sheet, then 3D gap ([scripts](../../evidence/macdonald_method_checks_2026-12-30/README.md)) | Level and timing along the slot |
| 2 | Slot to plate ends | Same method, one channel, then all | Level and timing over the curved front |
| 3 | Plate ends to the room, with walls, mouth, box and 12-inch | Boundary elements ([beam_run.py](scripts/beam_run.py) for the horn alone, PR 97 for the speaker) | Beam, and the load going back |

The load travels backward: piece 3 gives it to 2, 2 to 1, 1 to the driver. A one-dimensional model of the whole chain does that in a second and agrees with Celestion's full model below 10 kHz (published). Format for `system_best.py` and `match.py`: `fields.npz` as described in PR 97's [solve bundle](https://github.com/llevaachingada/Hornfab/blob/claude/eloquent-mendel-inyaoo/docs/evidence/two_way_solves_2026-12-29/README.md).

## Workflow

| # | Do | Go on when | If not |
|---|---|---|---|
| 0 | Set up, run `verify.py`, `spacing_sweep.py`, `delay_check.py` | Same numbers as here | Stop, find out why |
| 1 | **Load first.** One-dimensional model of the whole chain. Prove it on B1's solved load, then try the area law: ring, slot width, plates, mouth | B1 matched within 0.1. Ours at least 0.4 from 700 to 850 Hz, no peak above 2 | Longer or slower opening. Plates carry the area |
| 2 | **Waveshaper**, [plan](04_PLAN.md) steps 2 to 5. **Picture to the owner** | 3 dB and 1.5 mm with the real gap, 120 frequencies | Deeper, thinner gap |
| 3 | **Plates:** none, smooth, rippled, same outlet surface. Judge beam **and** load. **Picture to the owner** | One wins by 5 degrees, or on load at equal beam | Take the simplest |
| 4 | **Walls and mouth** from the plate ends outward | H 75 to 85 from 1.5 kHz, V 45 to 55 from 2 kHz, up to 16 kHz, no shape warnings | Walls first, then back to 2 or 3 |
| 5 | **Over the 12-inch:** 330 mm, edge flush, box and woofer in the same solve | Solve is sane, 28 or more frequencies, dense near 700 Hz | |
| 6 | **DSP:** delay from the drawing, equal slopes, crossover from 600 to 900 Hz. Report both yardsticks, load and driver travel. **Picture to the owner** | Up-and-down error under 2.04 dB, B1's own at this place, or clearly better load at the same beam | Mouth height, then spacing |
| 7 | **Wall map**, at most three steps, no-go zones for the box front and the cone | Real gain at least half of the predicted one | Stop after two misses |
| 8 | Real driver, box air, print the waveshaper alone, measure | Within 1 dB of the same part simulated in the open room | Find the cause before printing more |

- Baseline for every step is B1. If the new horn does not beat it in beam, load or top octave, say so early.
- At most 60 solves per search. A GPU night or any change in `hornlab_search/` needs the owner's yes.
- Steps 1 and 2 can run side by side.

## Not known yet

- The whole assembly has never been solved. Beam, load and crossover of **our** horn are open.
- The spacing table uses B1's beam, because our own does not exist yet. Repeat it with our field after step 4.
- Nothing here has met a microphone.

## Sources

- Rane Note 160, Linkwitz-Riley Crossovers: A Primer: https://www.ranecommercial.com/legacy/note160.html
- Purifi, Time/Phase Alignment, Acoustic Center, Lobing: https://purifi-audio.com/blog/tech-notes-1/time-phase-alignment-acoustic-center-lobing-etc-14
- Linkwitz, Crossovers: https://linkwitzlab.com/crossovers.htm
- Elliott, Acoustic centre offset, how to measure it: https://sound-au.com/articles/ac-offset.htm
- Celestion's 2023 paper: [in the library](library/MacDonald_et_al_2023_AES155_Iterative_metric-based_waveguide_optimization.pdf)
- Woofer lab tests: [TWELVE_INCH.md](../../research/woofer_measurements_2026-12-08/TWELVE_INCH.md)
