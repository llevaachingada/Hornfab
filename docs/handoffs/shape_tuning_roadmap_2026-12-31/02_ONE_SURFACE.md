# 02 The blended two-way, woofer in the open

**Answer: keep the tuning loop, throw away the tucked shape, cross at 700 to 750 Hz.** The horn's lower lip keeps curving and becomes the front of the cabinet. The cone sits below it, flush, in plain sight. 2026-12-31, planning only. Labels as in the [README](README.md).

> **Corrected the same day.** The first version of this page said 450 to 500 Hz. The owner asked: why can't we keep the crossover between 700 and 1500 Hz and adjust the geometry? We can. See [the crossover](#the-crossover-700-to-750-hz).

## The shape

| | Value | Why |
|---|---|---|
| Horn | **B1** (`ff_w29`, 466 x 311 x 244 mm) | Best home score so far, 0.46. The one-surface lane still starts from its older sister at 0.76 (M) |
| Woofer | 12-inch, **about 310 mm** below the horn's axis | Closest a 12-inch gets in the open is 300 mm (C). 310 leaves a strip of 25 mm for the curve |
| Cone | **Flush, or up to 25 mm back** in an open flare all round | A 30 mm flare brought the 12-inch from 130 to 104 degrees side to side at 825 Hz, the horn has 92 (M) |
| In front of the cone | **Nothing.** Seen from the front, 0 % hidden | Owner's rule |
| Free view up from the cone's top edge | 45 degrees or more, so the recess is never deeper than the strip is tall | My proposal, to turn the rule into a number |
| Strip between lip and cone | One smooth curve, no step, no gap | Strongest spot of the whole front in the first map: twice the horn's wall, five times the woofer guide (M, crossing at 800 Hz) |
| Crossover | **700 to 750 Hz**, 24 dB per octave | Holds one beam, next section |
| Box | 500 x 950 x 420 mm, as before | |
| Next size up | Horn mouth 370 mm tall instead of 286, woofer about 360 mm down | Takes another third off the up-and-down error (C from M) |

![One family](figures/one_family.png)

## Why not tucked

![The tuck only helped next to an 800 Hz crossover](figures/no_tuck.png)

- **It hides the cone and muddies the woofer.** In the tuned tuck the lip covers 12 % of the cone (C, `free_view.py` on the stored mesh). In the [beam maps][maps] the woofer alone pinches near 1 kHz, bulges near 1.5 kHz and grows lobes up and down (M).
- **A pocket is a resonator.** 57 mm of recess is a quarter wave at 1.5 kHz (C). The repo's own card names a jump of the woofer's beam from 78 to 114 degrees right there, "likely a resonance of the recess" (I).
- **It never fixed the null, it moved it.** The tuned tuck still has a hole near 45 degrees below the axis from 750 to 950 Hz ([picture][maps], M). The two-way lane saw the same with the horn hung over the cone, and wrote down that the lip shades the woofer (M).
- **It paid only next to an 800 Hz crossover.** After tuning, open against tucked, up and down: 2.4 against 1.5 dB at 800 to 900 Hz, 1.4 against 0.7 at 1000 to 1130, and 0.8 against 0.8 from 1270 Hz up (M).
- **Flush was never the problem.** With the best possible filter the first flush body came to 2.0 dB up and down and 0.7 side to side. The one with a 57 mm guide: 1.9 and 0.9 (M).
- **The tuner tucks by itself.** It pulled the lip of the *open* first body 15 mm over the cone, 60 mm in front of it (C, stored mesh). A good start shape is not enough, the tool needs a no-go zone.
- **It sat close to a patent.** Meyer Sound's [US8406445][meyer] describes a woofer that overlaps the horn's cut-out lower edge. Google lists it as active to December 2030. Not legal advice.

**How it happened twice:** the December spacing rule says keep the spacing short and try overhang before moving the woofer away. It was written for a crossover of 900 to 1000 Hz with a 10-inch. Both agents kept pushing a 12-inch into it. A slightly lower crossover solves the same problem in the open.

## The crossover: 700 to 750 Hz

![Crossing at 700 Hz holds one beam](figures/crossover.png)

**Why it works.** Alone, B1's mouth is too low to aim up and down below about 1.6 kHz: 134 degrees at 800 Hz, 81 at 1000, 58 at 1600 (M, same solve as the table). Horn and woofer in step act like one tall source, and a tall source has a narrow beam. At the right spacing their sum lands on the horn's own angle and stays there.

Same band for every crossover, 800 Hz to 2 kHz, horn B1 over the 12-inch ([replay](crossover_replay.txt) of stored solves, C from M):

| Crossover | Real solve, 280 mm | In the open, 310 mm | Taller mouth, 372 mm, woofer at 358 | Side to side at 310 mm |
|---|---:|---:|---:|---:|
| 475 Hz | 69 +-14 degrees | 70 +-14 | 59 +-3 | 0.9 dB |
| 600 | 61 +-4 | 61 +-3 | 55 +-3 | 0.9 |
| **700** | 57 +-2 | **56 +-3** | 58 +-3 | 1.0 |
| **750** | 54 +-2 | **53 +-3** | 56 +-4 | 1.0 |
| 800 | 60 +-5 | 60 +-6 | 54 +-5 | 1.0 |
| 900 | 57 +-5 | 56 +-6 | 52 +-8 | 1.2 |
| 1000 | 56 +-11 | 56 +-13 | 56 +-17 | 1.4 |

**The rule behind it (C):** spacing between 0.6 and 0.75 of a wavelength at the crossover. Closer and the beam opens, further and it pinches.

| Crossover | Spacing that works | Fits in the open under B1 |
|---|---|---|
| 700 Hz | 295 to 370 mm | **12-inch** (300 mm at the closest) |
| 800 | 255 to 320 | 12-inch, 10-inch (273) |
| 900 | 230 to 285 | 10-inch, 8-inch (253) |
| 1000 | 205 to 255 | 8-inch, just |
| 1200 | 170 to 215 | Nothing. A 6.5-inch needs 231 |
| 1500 | 135 to 170 | Nothing |

So the lower half of 700 to 1500 Hz is open to us. From about 1000 Hz up, no shape brings a direct woofer close enough, and [multiple entry](03_MULTIPLE_ENTRY.md) takes over.

**Why I said 475 Hz before, and what was wrong with it.** The whole-speaker score with free DSP falls steadily toward 400 to 500 Hz: B1 with the 10-inch 2.1 at 400 Hz, 3.3 at 700, 4.7 at 1000 (M). That score has two blind spots. It checks the vertical angle of the horn alone, and only from 2 kHz up. And it leaves out loading. What it does see is real: at 700 to 750 Hz the bare 12-inch is 130 to 135 degrees wide side to side while the horn is at 90 to 92 (M), so the sound in the room steps there. **That is the job left for the geometry:** the open flare and the wide, rounded front.

| | Cross at 700 to 750 Hz | Cross near 475 Hz |
|---|---|---|
| Up and down, 800 Hz to 2 kHz | **53 to 56 degrees, +-3** | 70 +-14 |
| Below 700 Hz | Wide, the woofer plays alone | 72 to 80 degrees up and down, better |
| Throat resistance at the crossover | 0.26 to 0.32 | 0.15 |
| Driver | FaitalPRO HF1440, rated from 700 Hz (P), or any 1.4-inch as low | Needs a coaxial such as the B&C DCX464 (300 Hz, P) |
| Whole-speaker score so far, no shape tuned for it | About 3.0 | 2.3 to 2.4 |

## Loading

B1 on a box, stored solve (M). 1.0 is fully loaded:

| Hz | 504 | 599 | 713 | 755 | 800 | 848 | 951 | 1068 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **B1** | 0.18 | 0.19 | **0.26** | **0.32** | 0.42 | 0.57 | 0.94 | 1.15 |

- Better than at 475 Hz, still light. At 0.3 the diaphragm travels about 1.8 times as far as with a full load for the same sound (C).
- A 30 % larger horn loads about a third better at 750 Hz: 0.36 against 0.27 on the first one-surface horn (M).
- **Ask the map for the price** of 0.4 and 0.5 at 750 Hz. The lever is throat length, the wall map wins the beam back: 40 mm more length tripled the resistance on the wrapped horn, and three wall steps repaired the beam (M).
- **Stop sign:** too much length rings. 30 mm more on that same horn gave 2.4 near 900 Hz (M).

## Run list. Replaces runs 1 to 5 of the [sheet in #95][runsheet], if you agree

| # | What | Solves | Go on when | Stop when |
|---|---|---:|---|---|
| 0 | `check` as written | 0 | `CHECK OK` | Anything else |
| 1 | `gate` on the **open** first body `today` instead of `tuck`. It only compares two computers. Note the seconds per map | 1 | `GATE PASS` | `GATE FAIL` |
| 2 | Build `open`. Front, side and three-quarter picture to the owner | 0 | **The owner likes the look.** `free_view.py` says `IN THE OPEN` | Any part of the cone hidden |
| 3 | Score `open` as built with `system_best.py`, next to B1 on a plain box at 310 mm, both at 720 Hz. Add the vertical angle from the crossover up to that table | 2 | One table, one ruler | |
| 4 | One map, 500 Hz to 2 kHz, crossover at 720 Hz | 2 | The picture shows which zones matter | |
| 5 | Price list for loading at 750 Hz from that map, one solve with a longer throat | 2 | | Resistance peak above 2 |
| 6 | Three steps, no-go zone on. The owner sees the shape after each | 6 | Real gain at least half of the predicted gain | Under half twice in a row, or the skin gets lumpy |
| 7 | Fine check to 12.7 kHz and plain filters | 8 | H 75 to 85, V 45 to 55, wobble 3 degrees or less from 800 Hz up | |

About 21 solves, inside the 60 approved on 27 December, if that approval carries over to the new shape.

**The honest stop:** if the blended body does not beat B1 on a plain box, both at 720 Hz, by more than 0.15 on the same score or by a steadier beam, the blend is a matter of looks and building, not sound. 0.14 is the spread between random starts of that score (M). Then choose by looks.

## What an agent has to touch

| File on the one-surface branch | Change |
|---|---|
| `layouts.json` | New `open`: `"horn": "docs/evidence/field_first_2026-12-29/data/walls/w29_wall.npy"`, `S` 310, `d` 0 first and 25 second, `port_y` -600, the rest as the builder's own shape `3_blend` (`a` 36, `b` 150, `a_low` 76, `r_in` 84), which is built and solved with a flush cone at 300 mm. Every layout with `fold` 1 goes: `tuck`, `tuck235`, `B`, `B265`, `B295`, `B115`, `W3` |
| `pc.py` | `gate` has the name `tuck` written into the code three times. `body()` should refuse a layout that `free_view.py` does not call `IN THE OPEN`. The gate is the only exception, it judges the computer and not the shape |
| `tune_surface.py` `step()` | **No-go zone:** for every skin point more than 3 mm in front of the cone's ring, its distance from the woofer's axis minus the opening's radius must be at least its height above the ring. Same kind of term as `ahead`, in `res` and in `jac`. After each step check with [`free_view.py`](scripts/free_view.py) |
| `tune_surface.py`, front | Soft, large bumps on the front (`sig` 80 to 100 mm instead of 42), at most 15 mm of total movement there, front below the woofer held still (`calm`). Shape detail much smaller than a quarter wave does little below 1.6 kHz (I), it only looks bad |
| `tune_surface.py` `FREQ` | Starts at 700 Hz. Take 500 Hz up, so the handover is inside the picture. `pc.py --f=` can pass the list |
| `tune_surface.py`, lines 88, 92, 99, 109 | The error and the loading floor count from 800 Hz up only (`799`). Move that to 700 |
| `tune_surface.py` `Body` | The zone name `between` needs a guide edge, and the loop has only run on bodies with a guide. Check the zones on `open` before the first solve |
| `pc.py` | Pass `--fx=720` to `tune` and `speaker`, then hand the fields to `system_best.py` |

It is research code in evidence folders. Nothing in `hornlab_search/` changes.

## After the shape is found

- [ ] Box air, port and real motors for the winner, in Boundary Lab.
- [ ] A clean skin: fit a B-spline or subdivision surface, check it moves the sound by less than 0.1 dB, export STEP.
- [ ] A map of allowed print error from the stored waves ([01, H](01_ONE_METHOD.md#4-improvements-with-a-test-for-each)).
- [ ] Print the horn half first. Measure polars H, V and corner, plus impedance in free air and on the horn.

[runsheet]: https://github.com/llevaachingada/Hornfab/blob/da9b875431db335f14c85fdfb96a23911082f8fc/docs/handoffs/one_surface_gpu_2026-12-29/README.md
[maps]: https://github.com/llevaachingada/Hornfab/blob/da9b875431db335f14c85fdfb96a23911082f8fc/docs/evidence/one_surface_tuning_2026-12-29/beam_tuck.png
[meyer]: https://patents.google.com/patent/US8406445B1/en

**Where the numbers come from:** [one-surface tuning](https://github.com/llevaachingada/Hornfab/blob/da9b875431db335f14c85fdfb96a23911082f8fc/docs/evidence/one_surface_tuning_2026-12-29/README.md) and its `data/tune_today.json`, `tune_tuck.json`; [first bodies](https://github.com/llevaachingada/Hornfab/blob/da9b875431db335f14c85fdfb96a23911082f8fc/docs/evidence/one_surface_2026-12-27/README.md); [woofer guide card](https://github.com/llevaachingada/Hornfab/blob/da9b875431db335f14c85fdfb96a23911082f8fc/docs/knowledge/typologies/woofer_waveguide.md); [free DSP](https://github.com/llevaachingada/Hornfab/blob/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/free_dsp_2026-12-29/README.md); [vertical null](https://github.com/llevaachingada/Hornfab/blob/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/vertical_null_2026-12-29/README.md); [wrapped horn](https://github.com/llevaachingada/Hornfab/blob/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/field_first_2026-12-29/WRAPPED_HORN.md); resistance and beams read from `place/B1_12p_12_280__0_full.zip` and `step2/B1_10p.zip` in the [solve bundle](https://github.com/llevaachingada/Hornfab/tree/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/two_way_solves_2026-12-29); sums in [desk_numbers.txt](desk_numbers.txt).
