# The up-and-down null: cause and fix

> **Overtaken the same evening:** all of this assumes a crossover near 700 to 850 Hz. With the crossover free, every speaker is best at 400 to 600 Hz. What is left up and down is 8 to 9 dB, 60 degrees below the axis, instead of 23 dB at 35 degrees, and it hardly depends on spacing from 250 to 340 mm ([everything in the DSP free](../free_dsp_2026-12-29/README.md)). What stays true: spacing against wavelength decides.

**2026-12-29. Answer: horn and woofer are too far apart for the crossover frequency, and the crossover search does not look where the null is. Tuning the horn wall cannot fix either.** Calculated from the [solved speakers](../two_way_solves_2026-12-29/README.md), CPU only.

**Checked the same day, 17:30 ET: steps 1 and 2 below are done.** [Results](#checked-new-crossovers-and-two-solves). The predictions hold inside 40 degrees. Inside 60 they were far too kind: a deep, narrow null remains at 50 to 60 degrees below the axis.

![Today, better crossover, lower crossover, closer drivers](vertical_null.png)

## Why it is there

| Cause | Fact | Status |
|---|---|---|
| **Spacing** | 250 mm between horn and woofer axes is 0.61 wavelength at 833 Hz. Above half a wavelength (206 mm) two sources in phase must cancel somewhere in front | calculated |
| **It is interference, not the horn** | W2 at 950 Hz, 35 degrees down: horn -11 dB, woofer -10.5 dB, together -27 dB | from the solve |
| **The search is blind there** | The crossover search limits dips inside +-20 degrees only (`speaker_loop.py`, `best220.py`). The null sits at 35 to 40 | in the code |
| **Shallow horn filter** | All stored picks use 12 dB per octave on the horn. Horn and woofer play together over most of an octave | in the stored crossovers |
| **Owner rule not applied** | [AGENTS.md](../../../AGENTS.md#owner-amendment-2026-12-15-start-with-vertical-driver-spacing): set the spacing from the crossover first. The 12-inch speakers kept 250 mm from an older case | in the case files |

A smooth joint between horn and cabinet does not remove the null by itself. It matters because it lets the two get closer.

## What each fix brings

Loss by interference, dB, worst point inside 40 and 60 degrees up and down, and the share of the +-60 degree map (500 to 1600 Hz) that loses more than 6 dB.

| Speaker | Inside 40 | Inside 60 | Share |
|---|---:|---:|---:|
| W2 today, 250 mm, 833 Hz, 12 and 48 dB per octave | -27 | -30 | 9.4 % |
| W2, ordinary 48 dB per octave filters both ways, in phase | -34 | -34 | 2.7 % |
| W3 today, 250 mm, 833 Hz | -24 | -24 | 7.7 % |
| W3, 250 mm, 700 Hz, ordinary 48 dB filters | -10 | -25 | 2.2 % |
| W3, 220 mm, 700 Hz, ideal 48 dB filters (paper) | -6 | -13 | 1.6 % |
| **W3, 190 mm, 700 Hz, ideal 48 dB filters (paper)** | **-3** | **-7** | **0.3 %** |
| W2, 190 mm, 833 Hz, ideal 48 dB filters (paper) | -9 | -10 | 1.6 % |
| W3 and 10-inch, 190 mm, 750 Hz, ideal 48 dB filters (paper) | -4 | -11 | 1.1 % |

- **Steep slopes make the null narrow, not shallow.** Only spacing or a lower crossover makes it shallow.
- **W3 is the horn for this,** although it has the worst woofer match. Its 36 mm (1.4-inch) exit suits a 700 Hz crossover and it keeps its loading there: resistance 0.36 at 700 Hz, against 0.22 (W2) and 0.20 (W1).
- W1 and W2 have a 25.4 mm (1-inch) exit. A 1.4-inch driver does not fit them without a new shape and new solves.

## How close today's box allows

Horn in front of a square box, 11.5 mm clearance, front edge at most 140 mm ahead of the box (`speaker_loop.position`):

| Horn | 12-inch, closest | 10-inch, closest |
|---|---:|---:|
| W3 | 220 mm, 125 mm ahead | 190 mm, 130 mm ahead |
| W2 | 210 mm, 120 mm ahead | 180 mm, 120 mm ahead |
| W1 | 210 mm, 110 mm ahead | 180 mm, 115 mm ahead |

Closer than that, the horn hits the top of the box. A 12-inch at 180 to 190 mm therefore needs a cabinet that opens up for the horn: the [one-surface speaker](../../handoffs/one_surface_speaker_2026-12-27/README.md). This gives that project a measurable goal.

## Checked: new crossovers and two solves

![Up and down, before and after](../../handoffs/two_way_six_2026-12-29/figures/crossover40_maps.png)

**Step 1, crossover search again,** no solve. Horn on its own EQ, 24 or 48 dB per octave on the horn, 48 on the woofer. "Hole" = share of the +-60 degree map, 500 to 1600 Hz, that loses more than 6 dB.

| Speaker | Crossover | Hole, before and after | Deepest dip inside 40 deg, before and after | On-axis ripple after EQ | Loss L |
|---|---:|---|---|---|---|
| **W1**, 12-inch, 250 mm | 833 Hz | 7.6 to **2.0 %** | -40 to -37 dB | 1.7 to 1.2 dB | 1.48 to 1.66 |
| **W2**, 12-inch, 250 mm | 833 Hz | 9.6 to **2.0 %** | -45 to -36 dB | 1.8 to 1.5 dB | 1.57 to 1.81 |
| W3, 12-inch, 250 mm | 833 Hz | 7.9 to 5.5 % | -50 to -19 dB | 1.5 to 2.1 dB | 1.53 to 2.24 |
| W3, 12-inch, 250 mm | 686 Hz | 7.9 to 5.3 % | -50 to -15 dB | 1.5 to 1.7 dB | 1.53 to 1.43 |
| W3, 12-inch, **220 mm** | 686 Hz | 4.5 to 2.7 % | -35 to -24 dB | 2.1 to 2.4 dB | 2.20 to 1.66 |
| **W3, 10-inch, 190 mm** | 686 Hz | 5.7 to **2.0 %** | -23 to **-8 dB** | 3.0 to 1.7 dB | 2.00 to 1.53 |

- **The null gets narrow, not shallow,** as this page said. "No dip beyond 6 dB inside 40 degrees" cannot be met by any of the five.
- **A trap:** a wider window alone makes the search move the null onto the axis, because dips are read relative to the axis. It "passed" with 20 dB of ripple. The new search therefore limits on-axis loss and ripple to 3 dB, keeps December's 6 dB limit inside 20 degrees, and shrinks the hole out to 40.
- 48 dB per octave on both sides wins at 690 Hz. At 833 Hz the search prefers 24 on the horn.
- Every setting in the table came back from two other random starts. [All settings](../../handoffs/two_way_six_2026-12-29/data/crossover40.md), script `crossover40.py`.

**Step 2, tuned W3 solved closer,** ideal 48 dB per octave filters as in the table above, interference inside 40 / 60 degrees and hole:

| | This page's prediction | Solved |
|---|---|---|
| 12-inch at 220 mm, 700 Hz | -5.7 / -13 dB, 1.6 % | **-6.4 / -30 dB, 1.8 %** |
| 12-inch at 220 mm, 750 Hz | -6.6 / -13 dB, 1.6 % | **-6.3 / -33 dB, 1.7 %** |
| 10-inch at 190 mm, 700 Hz | -5.0 / -12 dB, 1.8 % | **-4.8 / -33 dB, 1.7 %** |
| 10-inch at 190 mm, 750 Hz | -4.2 / -11 dB, 1.1 % | **-2.8 / -46 dB, 1.3 %** |

- **The null moved from 35 to 50 or 60 degrees below the axis.** It did not go away. Numbers for 180 and 190 mm with a 12-inch need the same caution.
- **A cost this page did not name:** the mouth now hangs in front of the cone and shades it, so the woofer spreads wider. Match side to side 1.4 to 2.5 dB (12-inch) and 3.4 dB (10-inch), up and down 3.0 to 4.6 and 5.4 dB. The whole speaker side to side stays smooth with the 12-inch at 686 Hz (5 degrees of wobble, 4 before), less so with the 10-inch (8).
- **The driver body is not in the solves.** At 220 mm the horn axis is 50 mm above the box top, and an HF1440 is 124 mm across: it needs a step of about 15 to 20 mm in the cabinet top. Same for the 10-inch at 190 mm.

## Proposed order (1 and 2 done)

1. No solve: search the crossover again for W1, W2 and W3 with the window at +-40 degrees and 48 dB per octave allowed on both sides. Check on-axis ripple, which this page does not.
2. Two complete-speaker solves on today's box: tuned W3 with the 12-inch at 220 mm and with the 10-inch at 190 mm.
3. Instead of or before a new cabinet: a [low, wide horn](../../handoffs/low_wide_horn_2026-12-29/README.md) that fits 185 mm from the 12-inch on today's box (proposal).
4. If step 2 agrees with the table, a one-surface cabinet for W3 and a 12-inch at 180 to 190 mm, crossover 700 to 750 Hz.

## Limits

- "Paper" moves the woofer's phase and leaves its shadowing alone. Checked against real solves from 240 to 220 mm only: at 833 Hz -3.0 / -14 / -32 on paper, -3.0 / -11 / -30 solved. 60 to 70 mm is an extrapolation.
- "Ideal" means flat and in phase on axis, active DSP. For W3 at 180 mm and 700 Hz, 0.05 ms of timing error costs up to 3 dB more at 60 degrees.
- No real driver, no box air. Woofer match H and V was not scored again at 700 Hz.

## Sources

- Rane Note 160, Linkwitz-Riley crossovers: the cancellation directions come from the vertical distance of the drivers, the crossover only steers them. https://ranecommercial.com/legacy/note160.html
- Linkwitz, crossovers: drivers in phase at the crossover do not tilt the vertical pattern. https://linkwitzlab.com/crossovers.htm
- Danley, US 8284976 B2: a woofer entering the horn must stay below the first cancellation notch. Route with no spacing at all, a different speaker. https://patents.google.com/patent/US8284976B2/en
- Earlier here: [spacing first](../../coordination/installed_system/REQUESTS/senior_2026-12-15_spacing_first.md), [decision record, point 8](../reference_speaker_2026-12-14/DECISION_RECORD.md), claim `KH-046`.

Numbers: `vertical_null.json`. Rerun: `python -B docs/evidence/vertical_null_2026-12-29/vertical_null.py`, 4 seconds.
