# What MacDonald's dissertation gives us

2026-12-30. All 122 pages read, text, charts and appendix. Start page: [README](README.md). What we do with it: [04_PLAN](04_PLAN.md).
Labels: **V** read there, with page. **C** calculated here, [checks](../../evidence/macdonald_method_checks_2026-12-30/README.md). **I** inferred.

> Lewis MacDonald, *Metric-based optimisation of acoustic lenses and waveguides*, MScR Audio Acoustics, University of Salford, 2022. [Record](https://salford-repository.worktribe.com/output/1319650/metric-based-optimisation-of-acoustic-lenses-and-waveguides). [The PDF](library/MacDonald_2022_Metric-based_optimisation_of_acoustic_lenses_and_waveguides.pdf) is in the [library](library/README.md).

## In one minute

- **It is the recipe behind the teal part and the plates.** One loop makes both. He worked with the patent's inventors, Jack Oclee-Brown and Mark Dodd, "my colleagues, and mentors" (p. 3). **V**
- **He solves our two parts as test cases.** "Circle to square converter" (7.6) is our waveshaper. "Channel-wedge" (6.3, 7.4.4) is one of our plate channels. **V**
- **It works in simulation.** Unevenness at the outlet falls from 16 to about 3 dB for the first and from 19 to under 1 dB for the second, up to 20 kHz. **V**
- **We rebuilt it and got his curves again**, then ran it once at our size: 10.7 dB becomes 3.5 dB up to 16 kHz with a real 4 mm gap. **C**
- **Nothing was built or measured.** One pass, no losses, no driver, no horn behind the part. He says so himself (p. 108 to 110). **V**

![His loop in five steps on our own waveshaper](../../evidence/macdonald_method_checks_2026-12-30/figures/loop_in_five_steps.png)

## The method in plain words

Think of the passage as a sheet, the middle surface of the air gap.

| Step | What | His word | Page |
|---|---|---|---|
| 1 | Solve the "steady flow" (Laplace) from inlet to outlet. It has no frequency, so one cheap solve gives the fronts for all of them | `u` | 22, 24, 32 |
| 2 | Compare the way between fronts here with the longest way anywhere on the same front | stretch, `s_n` | 40 |
| 3 | Where the way is short, push the sheet in and out with sine ripples along the fronts, just tall enough | amplitude `A` from `s_n` | 53 to 62 |
| 4 | Where the flow would feel the passage widen or narrow, trim the gap | felt area `a_f` | 23, 84 to 85 |
| 5 | Give it thickness, solve the real wave equation, look at the level over the outlet | range of SPL | 85 |

**Two ratios are all it takes.** With `G` the steepness of `u` on the sheet: stretch = lowest `G` on that front / `G` here, and felt area = `G` at the inlet of that streamline / `G` here. That equals his streamline tracing, without the tracing. **C**

**How he tests a part alone** (our question Q2): even push over the inlet, plain `rho c` load at the outlet, then loudest minus quietest point over the outlet, 1 to 20 kHz (p. 85). **V** He scores level only. We add the phase.

## Numbers worth remembering

| Finding | Number | Page |
|---|---|---|
| Sine beats triangle ripples | Mean squared stretch error 4.7e-3 bare, 2.9e-4 triangle, 8.2e-6 sine | 68 |
| Path first, area second. Area alone is useless | Gentle bend at 19 kHz: 23 dB bare, 24 with area only, 1.4 with path only, 0.8 with both | 87 |
| Thin gaps are better, but 0.5 to 3 mm are nearly the same | Bend at 10.5 to 18 kHz: 0.3 to 1.1 dB up to 3 mm, about 1 dB at 6 mm, 3 to 8 dB and more at 15 mm | 88 |
| More ripples only help while the gap is thin | 1 mm gap: 3 ripples peak at 4.5 dB, 6 to 12 stay under 2.6. 6 mm gap: 3 or 6 are best, 12 peaks at 12.7 dB | 90, 91 |
| A little ripple everywhere is better than none at the edge | Offset of 0.01 on the stretch stops the sheet curling at the long side | 66 |
| Straight run-in and run-out, 30 mm, plus area | Best of his four S-bend versions, about 1 dB | 95 to 99 |
| Ring to slot, 1.5 mm gap | 16 dB bare, about 3 dB at worst near 11 kHz corrected | 100 to 102 |
| Channel to wedge, 1 mm gap | 19 dB bare, 2.4 dB ripples only, 0.6 dB with gap trim | 93 |

**Starting shapes for a waveshaper**, from the appendix by Oclee-Brown (p. 121, 122) and 7.6 (p. 99, 100): **V**

- Sweep an arc of **constant length** from a quarter circle to a straight line. Same strip width all the way, so the gap can stay even. Bare stretch only 0.82 to 1.02.
- For us that means ring circumference = twice the slot height. A 95 mm slot wants a 60 mm ring. **C**
- Blend ring and slot with a cosine, so nothing starts with a corner. Straight pieces at both ends. A cone leads from the driver to the ring, and **he does not design that cone**.

## Design rules for our two parts

| Rule | His evidence | Our check |
|---|---|---|
| **Shape first, ripples second.** Get the fronts even with the smooth sheet, then ripple what is left | Start from continuous curvature (p. 50, 71) | A flat 165 mm slot at Celestion's size grew a **36 mm belly** in the middle by itself. That is the fat teal core in the photo |
| **Ripple length at least 7 times the gap** | 12 ripples on a 6 mm gap, about 6 times, was his worst case (p. 91) | At 7 times a ripple delivers 95 % of its drawn path, at 5 times 91 %, below 4 times 85 % |
| **Gap up to a quarter wavelength** at the top frequency, 5.4 mm at 16 kHz | Same trend, no number given | Above that the added path changes with frequency |
| **Trim the gap from the smooth sheet**, not from the rippled one | His Figure 86, text unclear | Confirmed: near zero error below 5 kHz |
| **Ripples near the turn, smooth elsewhere** | Channel-wedge needs them only around the corner (p. 68, 69) | Same |
| **Watch the grating.** Evenly spaced ripples reflect where half a wave fits one ripple | Peaks at single frequencies in his charts | Load dips to 0.64 at 8, 10 and 12 kHz with 4, 5 and 6 ripples |
| **Use a fine frequency grid** | He plots peaks of 4 to 11 dB only one point wide | Ten frequencies missed a 4.9 dB peak of ours |

## What it changes in our notes

| We wrote | Now |
|---|---|
| "Curving the slot cuts the waveshaper's job to about a quarter" | **Wrong for a real ring.** That sum started from a point. From a 40 mm ring both slots need work: flat about 5 mm of extra path after shaping, curved about 8. Both end near 3 dB after one pass. Curved is still my choice, because it brings the 50 degrees with it. **C** |
| About 10 channels, 20 mm slot | The slot width decides how much the plates must do. **Up to 15 mm wide, plain walls do as well as rippled plates to 18 kHz** at 80 degrees, in a flat model. **C** |
| Slide a small microphone along the slot | He warns that a microphone inside a thin channel disturbs the wave, and suggests measuring the radiated front (p. 109). **V** Measure just outside |
| The waveshaper is the unknown part | Its middle section now has a recipe and a first shape. Unknown are the **nose** and the **seam** |

![Slot width against beam width](../../evidence/macdonald_method_checks_2026-12-30/figures/slot_width.png)

## Where his text, formula and charts disagree

An agent who copies formulas will trip over these.

| Where | Problem | Use |
|---|---|---|
| Eq 13, and 3.5 in the appendix | `s = abs(grad xi)` gives values **above** 1 where the way is short. All charts and Eq 35 need values below 1 | The reciprocal: way here / longest way on that front. His S-bend confirms it, 0.65 at the inside |
| Figure 100, p. 101 | Legend and text name different curves as the best. The text says path **and** area, about 3 dB. Our rebuild agrees with the text | Read red as path and area, yellow as path only |
| p. 85 against Figure 86 | Which sheet gives the gap trim? | The smooth one |
| Figure 83, p. 90 | Caption says 1 mm gap, text on p. 89 says 3 | Unclear |
| Figure 88, p. 93 | Caption says 8 ripples, text 6 | 8 fits our rebuild |
| Eq 48, p. 81 | `L` is called the period but works as half of it | Check before use |
| Eq 4, p. 17 | Sound speed ratio turned over, radius squared where his Eq 3 leads to a cube | Take it from Kock and Harvey |
| References | Spillmann and Riemersma carry Heil's patent number | US9571923B2 |

## What it does not cover

- The driver, the cone from its round exit to the ring, and a wave that is not even when it arrives.
- **The top and bottom seam**, where the two rippled halves meet. At our size they run into each other.
- Two-way bends: a curved slot or fanned plates. We tried the curved slot, it works on paper. **C**
- A stack: plate edges, plate thickness, slices joining again.
- Losses in thin gaps. Ours: about 0.8 dB per 100 mm at 16 kHz in a 4 mm gap, 1.1 at 3 mm. **C**, [table](../../evidence/lensguide_checks_2026-12-30/results/losses_and_budget.txt)
- The beam. He stops at the outlet.
- More than one pass. That is the subject of the 2023 paper, now read: [05_LOOP_PAPER_2023](05_LOOP_PAPER_2023.md), and the [2024](https://www.ioa.org.uk/conference-proceeding/reproduced-sound-2024/l-macdonald-j-oclee-brown-m-dodd-j-hargreaves-iterative-metric-based-waveguide-optimisation) papers. His own advice (p. 110): keep the sheet thin while you repeat, thicken once at the end. Otherwise the loop tries to remove its own ripples. **V**

## Questions of the brief, answered

| Question | Answer |
|---|---|
| Q2 Test a part alone | Above, "how he tests" |
| Q3 Solve apart, then combine | If a part is close to one-parameter, a simple one-dimensional model of it is "unusually accurate" (p. 108). **V** Still to be tested |
| A1 Which family | Rippled thin shells. The method fits a ring of any size |
| A2 First core shape | Constant-length arc or cosine blend, then shape, then ripples |
| A4 How thin | 3 to 5 mm works. Ripple length rules, see above |
| A5 Area growth | Free choice: gap = wanted area / width of the front (Eq 49) |
| B1, B3 Channels and ripples | Gap 5 mm or less while there are ripples, so more channels than the 10 we had, or none |
| B7 Are plates worth it | Depends on the slot width for the beam, and on the driver load. Test early |
| B4, B6 Fin edges and ends | From the [2023 paper](05_LOOP_PAPER_2023.md): cut off below 1 mm, the area jump at the end costs a dip in the load |
| Open | A3 nose, A6 distortion, A7 seam and mounting, B2, B5, Q4 |
