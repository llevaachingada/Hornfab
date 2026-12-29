# The up-and-down null: cause and fix

**2026-12-29. Answer: horn and woofer are too far apart for the crossover frequency, and the crossover search does not look where the null is. Tuning the horn wall cannot fix either.** Calculated from the [solved speakers](../two_way_solves_2026-12-29/README.md), CPU only. No new solve.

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

## Proposed order (nothing started, owner decides)

1. No solve: search the crossover again for W1, W2 and W3 with the window at +-40 degrees and 48 dB per octave allowed on both sides. Check on-axis ripple, which this page does not.
2. Two complete-speaker solves on today's box: tuned W3 with the 12-inch at 220 mm and with the 10-inch at 190 mm.
3. If step 2 agrees with the table, a one-surface cabinet for W3 and a 12-inch at 180 to 190 mm, crossover 700 to 750 Hz.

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
