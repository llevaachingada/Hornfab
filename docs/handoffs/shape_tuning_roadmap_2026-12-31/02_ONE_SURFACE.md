# 02 The blended two-way, woofer in the open

**Answer: keep the tuning loop, throw away the tucked shape, cross lower.** The horn's lower lip keeps curving and becomes the front of the cabinet. The cone sits below it, flush, in plain sight. 2026-12-31, planning only. Labels as in the [README](README.md).

## The shape

| | Value | Why |
|---|---|---|
| Horn | **B1** (`ff_w29`, 466 x 311 x 244 mm) | Best home score so far, 0.46. The one-surface lane still starts from its older sister at 0.76 (M) |
| Woofer | 12-inch, **300 to 340 mm** below the horn's axis | Closest a 12-inch gets in the open is 300 mm (C). At 340 the strip between lip and cone is 55 mm tall, room for a real curve |
| Cone | **Flush.** At most 20 mm back | 20 mm is 1/36 of a wave at 475 Hz (C). No deep guide, so no pocket |
| In front of the cone | **Nothing.** Seen from the front, 0 % hidden | Owner's rule |
| Free view up from the cone's top edge | 45 degrees or more | My proposal, to turn the rule into a number |
| Strip between lip and cone | One smooth curve, no step, no gap | Strongest spot of the whole front in the first map: twice the horn's wall, five times the woofer guide (M, crossing at 800 Hz) |
| Crossover | **450 to 500 Hz** | At 340 mm half a wave is 504 Hz: no null in front at all (C) |
| Box | 500 x 950 x 420 mm, as before | |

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

**How it happened twice:** the December spacing rule says keep the spacing short and try overhang before moving the woofer away. It was written for a crossover of 900 to 1000 Hz. Both agents kept applying it. At a low crossover it has no job: B1 over the 12-inch scores 2.13 at 340 mm and 2.20 at 250 mm, each at its own best crossover of 350 to 400 Hz (M). Nobody has compared the two at 475 Hz yet, step 3 below does.

## What the crossover decides

First angle below the axis where horn and woofer cancel, plain sum (C). Inside about 60 degrees it matters:

| Woofer in the open | 500 Hz | 550 | 600 | 700 | 800 |
|---|---|---|---|---|---|
| 12-inch at 340 mm | none | 67 | 57 | 46 | 39 |
| 12-inch at 300 mm, as close as it gets | none | none | 72 | 55 | 46 |
| 10-inch at 275 mm, as close as it gets | none | none | none | 63 | 51 |

| | Cross near 475 Hz | Cross near 700 Hz |
|---|---|---|
| Driver | 1.4-inch coaxial. B&C DCX464: maker recommends 300 Hz for its mid section, 4 kHz inside (P) | FaitalPRO HF1440, maker's lowest 700 Hz (P) |
| Woofer | 12-inch, 300 to 340 mm | 10-inch, about 275 mm |
| Who shapes the beam from 500 Hz to 1.6 kHz | The horn's mouth and the front around it | Horn and woofer together |
| **Job of the blended surface** | Keep the box from roughening the horn. B1 is 0.66 dB rough up and down alone, **1.00 in front of today's box** (M). That gap is the target | Make the sum of two waves right |
| Best score of a horn on a box (M, report measure) | 2.3 to 2.4 | About 3.0 |
| Main risk | Light loading, next section. The coaxial's inner crossover is not in our model | A null at 63 degrees |

**My pick: 475 Hz, coaxial, 12-inch.** The 700 Hz column is the fallback if you want the HF1440. Neither one needs a tuck.

## The catch: loading at the low crossover

Throat resistance from the stored solves (M). 1.0 is fully loaded:

| Hz | 400 | 500 | 643 | 826 | 1065 |
|---|---:|---:|---:|---:|---:|
| **B1** | 0.05 | **0.18** | 0.21 | 0.52 | 1.17 |
| Long throat | 0.02 | 0.11 | 0.17 | 0.51 | 1.65 |

- At 0.18 the diaphragm travels about 2.4 times as far as with a full load for the same sound (C, one over the square root).
- The free-DSP page limits travel, 0.09 mm at 100 dB for B1, and that is fine at home. It does not show resistance, so the reader cannot see the price.
- B&C's own prototype horn for this driver, good to 300 Hz, is **445 mm deep** with a 597 x 445 mm mouth (P, 2019 bench test). B1 is 239 mm deep inside.
- **What to do:** ask the map for the price of 0.2, 0.3 and 0.4 at 500 Hz. The lever is throat length, the wall map wins the beam back: 40 mm more length tripled the resistance on the wrapped horn, and three wall steps repaired the beam (M).
- **Stop sign:** too much length rings. 30 mm more on that same horn gave 2.4 near 900 Hz (M).

## Aim at a beam the mouth can hold

`largest of (your goal, 2 asin(3.79 / (k x mouth height)))` (C)

| Mouth height | 826 Hz | 1000 Hz | 1200 Hz | 1570 Hz |
|---|---:|---:|---:|---:|
| 311 mm, B1 | 107 | 83 | 67 | 50 |
| 365 mm | 87 | 69 | 56 | 42 |
| 540 mm | 55 | 45 | 37 | 28 |

The formula fits: B1 solved at 826 Hz is 106 degrees up and down (M). So asking for 53 degrees from 800 Hz up makes the loop fight a limit no wall can move, and it answers with lumps. Only more mouth helps down there.
**Open question worth one map:** can the front, shaped as a continuing flare, act as extra mouth height? A larger flat front made it worse (M). A flared one was never tried. This is the best argument for your one-surface idea at a low crossover.

## Run list. Replaces runs 1 to 5 of the [sheet in #95][runsheet], if you agree

| # | What | Solves | Go on when | Stop when |
|---|---|---:|---|---|
| 0 | `check` as written | 0 | `CHECK OK` | Anything else |
| 1 | `gate` on the **open** first body `today` instead of `tuck`. It only compares two computers. Note the seconds per map | 1 | `GATE PASS` | `GATE FAIL` |
| 2 | Build `open`. Front, side and three-quarter picture to the owner | 0 | **The owner likes the look.** `free_view.py` says `IN THE OPEN` | Any part of the cone hidden |
| 3 | Score `open` as built with `system_best.py`, next to B1 on a plain box at 340 mm. Same crossover first, then each at its best | 2 | One table, one ruler | |
| 4 | One map, 350 Hz to 1.6 kHz, crossover from step 3 | 2 | The picture shows which zones matter | |
| 5 | Price list for loading at 500 Hz from that map, one solve with a longer throat | 2 | | Resistance peak above 2 |
| 6 | Three steps, no-go zone on. The owner sees the shape after each | 6 | Real gain at least half of the predicted gain | Under half twice in a row, or the skin gets lumpy |
| 7 | Fine check to 12.7 kHz and plain filters | 8 | H 75 to 85, V 45 to 55 where the mouth allows | |

About 21 solves, inside the 60 approved on 27 December, if that approval carries over to the new shape.

**The honest stop:** if the blended body does not beat B1 on a plain box by more than 0.15 on the same ruler, the blend is a matter of looks and building, not sound. 0.14 is the spread between random starts of that ruler (M). Then choose by looks.

## What an agent has to touch

| File on the one-surface branch | Change |
|---|---|
| `layouts.json` | New `open`: `"horn": "docs/evidence/field_first_2026-12-29/data/walls/w29_wall.npy"`, `S` 340, `d` 0, `port_y` -600, the rest as the builder's own shape `3_blend` (`a` 36, `b` 150, `a_low` 76, `r_in` 84), which is built and solved with a flush cone at 300 mm. Every layout with `fold` 1 goes: `tuck`, `tuck235`, `B`, `B265`, `B295`, `B115`, `W3` |
| `pc.py` | `gate` has the name `tuck` written into the code three times. `body()` should refuse a layout that `free_view.py` does not call `IN THE OPEN`. The gate is the only exception, it judges the computer and not the shape |
| `tune_surface.py` `step()` | **No-go zone:** for every skin point more than 3 mm in front of the cone's ring, its distance from the woofer's axis minus the opening's radius must be at least its height above the ring. Same kind of term as `ahead`, in `res` and in `jac`. After each step check with [`free_view.py`](scripts/free_view.py) |
| `tune_surface.py`, front | Soft, large bumps on the front (`sig` 80 to 100 mm instead of 42), at most 15 mm of total movement there, front below the woofer held still (`calm`). Shape detail much smaller than a quarter wave does little below 1.6 kHz (I), it only looks bad |
| `tune_surface.py` `FREQ` | Starts at 700 Hz. Needs about 350 Hz up. `pc.py --f=` can pass the list |
| `tune_surface.py` `goals()` | One beam for every frequency today. Needs a beam per frequency, table above |
| `tune_surface.py`, lines 88, 92, 99, 109 | The error and the loading floor count from 800 Hz up only (`799`) |
| `tune_surface.py` `Body` | The zone name `between` needs a guide edge, and the loop has only run on bodies with a guide. Check the zones on `open` before the first solve |
| `pc.py speaker` | Pass `--fx=475`, then hand the fields to `system_best.py` |

It is research code in evidence folders. Nothing in `hornlab_search/` changes.

## After the shape is found

- [ ] Box air, port and real motors for the winner, in Boundary Lab.
- [ ] A clean skin: fit a B-spline or subdivision surface, check it moves the sound by less than 0.1 dB, export STEP.
- [ ] A map of allowed print error from the stored waves ([01, H](01_ONE_METHOD.md#4-improvements-with-a-test-for-each)).
- [ ] Print the horn half first. Measure polars H, V and corner, plus impedance in free air and on the horn.

[runsheet]: https://github.com/llevaachingada/Hornfab/blob/da9b875431db335f14c85fdfb96a23911082f8fc/docs/handoffs/one_surface_gpu_2026-12-29/README.md
[maps]: https://github.com/llevaachingada/Hornfab/blob/da9b875431db335f14c85fdfb96a23911082f8fc/docs/evidence/one_surface_tuning_2026-12-29/beam_tuck.png
[meyer]: https://patents.google.com/patent/US8406445B1/en

**Where the numbers come from:** [one-surface tuning](https://github.com/llevaachingada/Hornfab/blob/da9b875431db335f14c85fdfb96a23911082f8fc/docs/evidence/one_surface_tuning_2026-12-29/README.md) and its `data/tune_today.json`, `tune_tuck.json`; [first bodies](https://github.com/llevaachingada/Hornfab/blob/da9b875431db335f14c85fdfb96a23911082f8fc/docs/evidence/one_surface_2026-12-27/README.md); [woofer guide card](https://github.com/llevaachingada/Hornfab/blob/da9b875431db335f14c85fdfb96a23911082f8fc/docs/knowledge/typologies/woofer_waveguide.md); [free DSP](https://github.com/llevaachingada/Hornfab/blob/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/free_dsp_2026-12-29/README.md); [vertical null](https://github.com/llevaachingada/Hornfab/blob/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/vertical_null_2026-12-29/README.md); [wrapped horn](https://github.com/llevaachingada/Hornfab/blob/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/field_first_2026-12-29/WRAPPED_HORN.md); resistance read from `place/B1_12p_12_280__0_full.zip` and `place/spk_lt_load_12_280__0_full.zip` in the [solve bundle](https://github.com/llevaachingada/Hornfab/tree/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/two_way_solves_2026-12-29); sums in [desk_numbers.txt](desk_numbers.txt).
