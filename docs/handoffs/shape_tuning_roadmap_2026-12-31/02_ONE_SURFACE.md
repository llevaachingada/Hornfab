# 02 The blended two-way: one surface, mouth level with the woofer

**Answer: configurations 6 and 7.** A horn whose lower lip is shaped round the woofer, flowing into the cabinet front. Mouth and cone sit in the same plane, nothing hangs in front. Cross at 800 to 1000 Hz, start at 850 to 900. 2026-12-31, planning only: **drawn and meshed, not solved.** Labels as in the [README](README.md).

> **Still open, owner's doubt:** the up-and-down map of the sum does not look good, and the centre-to-centre distance may be wrong. That is the first job in the [handoff](05_NEXT_AGENT.md#start-with-these-two-the-owner-is-not-satisfied-with-them).

![6 and 7](figures/pursue.png)

## The order that works

1. **Distance.** About 0.6 to 0.7 of a wavelength at the crossover between horn and woofer: 240 to 265 mm for 800 to 900 Hz (C from M).
2. **Shape the horn round the woofer.** Pull only the lower lip up onto a circle round the cone. The tool exists: `pull()` in `docs/evidence/reference_speaker_2026-12-14/scripts/pull_up.py`.
3. **Blend** lip and front into one skin. Builder: [`build_open.py`](scripts/build_open.py).
4. **Set the delay** from the horn's depth, then the filters.
5. **Tune** the whole front with the wall map, with the mouth limit at 0 mm.

I had this order wrong for two days: crossover first, distance last, and a horn that was not made for its woofer.

## Sizes

![Sections](figures/plans.png)

| | 6 | 7 |
|---|---|---|
| Woofer | 12-inch, 265 mm below the driver axis | 10-inch, 240 mm |
| Mouth in front of the woofer | 0 mm | 0 mm |
| Cone hidden | 0 % | 0 % |
| Strip between lip and cone | 32 mm | 33 mm |
| Corner where horn meets front | 5 degrees at most | 5 |
| Cabinet, start values | 580 x 900 x 420 mm. 530 wide also builds | 580 x 800 x 420 mm. 530 also builds |

## What to expect

Estimate (C from M): the same horn and woofers were solved as separate boxes with the mouth 60 and 80 mm forward, then moved on paper until level. Textbook filters, 24 dB per octave both, time-aligned, 800 Hz to 4 kHz.

| Crossover | 6 up and down | 6 side to side at the crossover | 7 up and down | 7 side to side |
|---|---:|---:|---:|---:|
| 800 Hz | 57 +-3.8 | 97 | 58 +-5.2 | 111 |
| **850** | **55 +-3.6** | 94 | 56 +-4.4 | 105 |
| **900** | 54 +-4.1 | 93 | **55 +-4.0** | 99 |
| 1000 | 52 +-6.0 | 88 | 53 +-5.6 | 87 |

![6](figures/isobars_6.png)

![7](figures/isobars_7.png)

- **These numbers look better than the maps.** They leave out everything below 800 Hz and every lobe outside the beam.
- **Is level as good as forward?** On paper yes, within half a degree once the delay follows. And three flush bodies with an older horn were really solved on 27 December: 54 to 56 degrees, +-5.5 to 6.3, crossed at 794 Hz with the woofer at 300 mm ([study][first]).
- **Loading** of this horn: 0.40 at 800 Hz, 0.58 at 848, 0.87 at 898, 1.22 at 951 (M, 1.0 is full). About the same as horn B1 up to 850 Hz, better above.

## Time alignment

![Alignment](figures/time_align.png)

| | 6 | 7 |
|---|---:|---:|
| Driver exit behind the woofer's edge | 244 mm | 244 mm |
| Horn late by | 0.71 ms | 0.71 ms |
| **Delay the woofer by** | **0.68 ms** | **0.67 ms** |
| Degrees apart through the overlap | 0 | 0 |

- Equal 24 dB slopes add no delay of their own. Unequal slopes do: compute again with [`time_align.py`](scripts/time_align.py).
- Needs a DSP. On the bench: flip the woofer's polarity, the right delay gives the deepest, most even notch at the crossover.
- Without the delay the sum drops about 12 dB at the crossover.

## Why not tucked, and why not forward

![The tuck only helped next to an 800 Hz crossover](figures/no_tuck.png)

- **It hides the cone and muddies the woofer.** The tuned tuck covers 12 % of the cone. In the [beam maps][maps] the woofer alone pinches near 1 kHz, bulges near 1.5 kHz and grows lobes (M).
- **A pocket is a resonator.** 57 mm of recess is a quarter wave at 1.5 kHz (C).
- **It never fixed the null, it moved it** (M).
- **It paid only from 800 to 1130 Hz.** From 1270 Hz up open and tucked are equal (M).
- **The tuner tucks by itself** without a limit: it pulled the open body's lip 15 mm over the cone (C).
- **Forward is the same problem in small.** All 40 stored speakers hang the mouth 60 to 130 mm in front of the woofer (C, their meshes). They lend data, nothing else.

![Ruled out](figures/ruled_out.png)

## Run list

The list with solves and stop signs is in the [handoff](05_NEXT_AGENT.md#next-steps). It replaces runs 1 to 5 of the [sheet in #95][runsheet], if the owner agrees.

**What the tuner needs:** `ahead=0` instead of 30, error counted from 500 Hz instead of `799` (lines 88, 92, 99, 109), `FREQ` from 500 Hz, `--fx=850`. The zone `between` stays empty on these bodies, the strip counts as `front`. The `gate` in `pc.py` should use the open body `today`. Nothing in `hornlab_search/` changes.

## After the shape is found

- [ ] Box air, port and real motors in Boundary Lab.
- [ ] A clean skin: fit a B-spline or subdivision surface, check it moves the sound by less than 0.1 dB, export STEP.
- [ ] A map of allowed print error from the stored waves ([01, H](01_ONE_METHOD.md#4-improvements-with-a-test-for-each)).
- [ ] Print, measure polars H, V and corner, plus impedance.

**More numbers:** [delay and settings](time_align.txt), [distance](spacing_check.txt), [all 40 stored speakers](crossover_free.txt).

[runsheet]: https://github.com/llevaachingada/Hornfab/blob/da9b875431db335f14c85fdfb96a23911082f8fc/docs/handoffs/one_surface_gpu_2026-12-29/README.md
[maps]: https://github.com/llevaachingada/Hornfab/blob/da9b875431db335f14c85fdfb96a23911082f8fc/docs/evidence/one_surface_tuning_2026-12-29/beam_tuck.png
[first]: https://github.com/llevaachingada/Hornfab/blob/da9b875431db335f14c85fdfb96a23911082f8fc/docs/evidence/one_surface_2026-12-27/README.md
