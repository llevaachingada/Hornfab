# Design the wave first, then find the wall: what we found, and how to use it

2026-12-29. Simulation only, flat 36 mm source, no print, no measurement. Labels: **M** measured in our own tests, **C** calculated, **P** published, **I** inferred. Step-by-step record: [LEDGER.md](LEDGER.md). How to build it in: [PLAN.md](PLAN.md).

## Answer

1. **As asked, it does not work.** Pick a beam, trace it back, put the wall where no air crosses: that wall does not exist, except roughly in the outer horn at the top of the band. (C, M)
2. **Turned around once more, it works very well.** Send the wanted beam *back into the real horn*. Where the outgoing and the returned wave meet on the wall, you can read what every spot of the wall does to the beam and to the loading. One solve shows all spots at once. (M)
3. **It beats our best search on our best horn.** The working horn (FAV-013, spline ledger L24) goes from score **0.755 to 0.439**. The diagonal beam steadies from ± 4.8 to ± 1.9 degrees, loading at the bottom of the band goes up by a third, and the pinch near the driver is half as deep. (M) The handle search needed 41 solves to find that horn, and 33 more only brought it to 0.71.
4. **The GPU solver confirms it** (owner's PC, 2026-12-29, [ledger L28](LEDGER.md)): fine check **0.463** against 0.762 for the working horn, diagonal ± 5.0 to ± 1.9, lowest throat resistance 0.43 to 0.56. (M)
5. **Second horn: the wrapped speaker horn.** Complete speaker 1.80 by December's score against 2.03 for `wrap051`, or a long-throat version with more than twice the loading and a home score of 0.98 against 2.43. [Own page](WRAPPED_HORN.md). (M, CPU, GPU check to come)
6. **Recommendation: option B below.** Use it now as it is, then build it into the project.

![Where to push the wall](figures/wall_map_w24.png)

*This is the idea as a picture. Close to the driver a patch of wall steers the top octave. The middle of the horn sets the loading.*

## Results with real 3D solves (M)

Score `home_w1_12k7_v1`, lower is better, 23 frequencies, CPU check solver. Every "after" is a new mesh and a new solve, not a prediction. Solves count the starting horn, not the trust checks further down.

| Start | before | after | solves | for comparison |
|---|---:|---:|---:|---|
| FAV-013, original. Shape rules not asked: it breaks them, like its start | 2.784 | **0.628** | 2 | GPU handle search: 1.049 after 31 |
| Working horn, **beam first** | 0.755 | **0.424** | 4 | GPU handle search, wider limits: 0.71 after 33 more |
| Working horn, **hand-over version:** steady diagonal and shallow dents asked too | 0.755 | **0.439** | 6 | the old search never asked for these |
| Textbook 80 x 50 horn, drawn from formulas, in no archive | 6.457 | **1.333** | 5, one thrown away | not finished, see option C |

The two versions of the working horn (files `w27` and `w29` in `data/walls/`):

| | before | beam first | **hand-over** | your rule |
|---|---|---|---|---|
| Side to side | 76.9 ± 2.3 | 76.4 ± 1.1 | **76.5 ± 1.3** | one angle in 75 to 85 |
| Up and down | 53.6 ± 2.3 | 53.9 ± 1.3 | **53.4 ± 1.3** | one angle in 45 to 55 |
| Side to side at 12.7 kHz | 67 | 72 | **71** | |
| Diagonal, 45 degrees | ± 4.8 | ± 4.6 | **± 1.9** | 5 or less |
| Worst direction around the axis | ± 5.1 (at 40 degrees) | not checked | **± 4.0** (at 20 degrees) | 5 or less |
| Throat resistance at 826 Hz, the lowest point | 0.39 | 0.56 | **0.51** | |
| Deepest dent in any slice | 6.3 mm | 8.1 mm | **3.0 mm** | your open question: does the waist look right? |
| Corners ahead of the top | 2.0 mm | 1.0 mm | **1.1 mm** | 2 mm or less |
| Centre bulge | 0 % | 2 % | **5 %** | 8 % or less |

± is the average wobble over frequency.

![Before and after](figures/working_horn_before_after.png)
![Slices](figures/working_horn_sections.png)
![What moved](figures/working_horn_wall_change.png)

**What got worse, or is still not right:**

- The loading hump at 1.4 to 1.6 kHz grows from 1.7 to 1.95.
- From 80 to 150 mm the slices have more, shallower dips (4 to 6, before 2 to 4), and at 150 mm a soft hump in the middle of the top. It is not an oval horn.
- At 12.7 kHz the beam is still 5 degrees narrower than its average (before: 10).
- The largest wobble moved to 20 degrees from horizontal, a direction I did not listen to. Next time listen there too, it is free.

**Fine check** (frequencies halfway between the search points, finer mesh): **passes.** 0.439 on all 45 frequencies, the same as on the 23 used for tuning. The finer mesh changes the beam by 0.7 degrees at most, at 12.7 kHz ([numbers](data/dense_w29.txt)).

**Independent check** (the project's own `run` command and its pinned Bempp solver on the same config file, none of my scratch code): **agrees** within 0.4 degrees and 0.01 in throat resistance at 826 Hz, 2, 3.3, 4.8 and 6.2 kHz, and within 1.1 degrees at 8 kHz ([numbers](data/independent_check_w29.txt)). So the loading gain is real for this solver. 

**GPU check** (owner's PC, ledger L28): **passes.** 0.454 on 28 frequencies, 0.463 on 55. H 76.2 ± 1.4, V 53.3 ± 1.3, 45 degrees ± 1.9.

## The part that changes how you work: wishes have a visible price

One solve answers "what if" questions in seconds. Predictions for the working horn, ledger L16, L20, L21:

| Wish | What it costs |
|---|---|
| Diagonal as steady as H and V (± 5 to ± 2) | almost nothing |
| Throat resistance at 826 Hz of 0.43 / 0.51 / 0.58 / 0.60 | score 0.430 / 0.454 / 0.521 / 0.570 |
| Dents of at most 5 mm / 3 mm anywhere | score 0.396 / 0.429 |
| 15 handles / 63 / 123 | score 0.69 / 0.49 / 0.44 |

## Can we trust the map? (M)

| Check | Result |
|---|---|
| Blind test: predict 12 old GPU handle probes from one CPU solve | correlation 0.999, typical miss 0.012 where the score moved 0.27 |
| Five wall movements really made and solved again | misses 0.5-0.8 % at 1 kHz, 0.3-0.7 % at 4 kHz, 1-2.4 % at 8 kHz, 3-5 % at 12.7 kHz |
| Predicted and then solved, six steps of 3 to 4 mm | 0.58 / 0.53 / 0.45 / 0.42 / 0.43 / 0.43, solved 0.63 / 0.52 / 0.44 / 0.42 / 0.47 / 0.44 |
| One step that failed: 6 mm at the throat of a raw start, only 2 frequencies watched above 8 kHz | predicted 1.97, solved 3.73, rejected |
| Driver to listener against listener to driver | equal within 0.1 % (1 kHz) to 3 % (12.7 kHz) of the loudest angle |

![Blind test](figures/blind_test.png)
![Solves](figures/solves_race.png)

**Why the old search got stuck:** too few handles, not too little room. From the same solve, 15 handles can reach about 0.69, 63 handles 0.49, 123 handles 0.44 (predictions, ledger L15). Every handle used to cost a solve. Now they are free.

![How many handles](figures/handle_count.png)

## How it works, in plain words

- **Wave 1:** the driver plays. Note the pressure everywhere on the wall, `p`.
- **Wave 2:** the driver is silent. A small source stands where the listener is and plays into the horn. Note the wall pressure again, `q`. By reciprocity this is the wanted direction, travelling back to the driver.
- **Multiply them on the wall:** `change at the listener = sum over the wall of (outward push) x (k² p q - slope(p) . slope(q))`.
- For throat loading wave 2 is wave 1 itself. That map costs nothing.
- All listening angles share one solve, because only the source changes, not the horn. Any number of handles then costs a multiplication.
- It is a compass, not a map of the whole country: true for a few millimetres. Step, solve again, step.

This is why the gradient idea was put off in December (HF18K plan, C4: "needs BEAT shape derivatives with singular terms"). For rigid walls it does not need them. Two wall pressures are enough. (M)

## Options

| | Option | Your idea in it | What you get | Evidence | Cost | Verdict |
|---|---|---|---|---|---|---|
| **B** | **Send the wave back** | The wanted beam goes back to the driver, through the real horn | A finished horn in 3 to 6 solves, any number of handles, loading and shape rules included | 3D, real solves (M) | One new kind of source in the GPU solver, one map module | **Do this** |
| **B-lite** | The same, as it stands today | | The same horns, slower: 4.5 minutes per solve on 4 CPU cores | (M) | Nothing. Scratch code, cloud session | **Start here** |
| **C** | Textbook waves as starts | Rays near the mouth, slow flow in the throat: horn = hyperbola | New starting shapes, not finished horns | Round and 3D (M) | Nothing new | Use with B |
| **0** | Limit map | What could *any* wave from this mouth do? | Says in seconds which goals are impossible | Formula (C) | Nothing new | Use before every goal |
| **A** | Fit wave and wall together | Closest to your first idea | Rough starts without a solver | One frequency works, seven partly, no new families found (M, round) | A new 3D tool, and your word on hard rule 2 | Keep in reserve |
| **D** | Hand-over surface | Choose the wave on a cap 80 to 100 mm out, design the throat for it, let a plain cone do the rest | Two small problems instead of one | Not run. Leak numbers say it can only work above about 4 kHz (I) | A study | Only if the throat becomes the bottleneck, or for a phase plug |
| **E** | Optimal transport | Map driver energy to the target | Lens and reflector shapes | No acoustic use found (P). Needs one bounce and a point source | A study | Skip for horns |

### B in detail: send the wave back

- **Do:** solve once with the driver and the listening sources. Read the table for 60 smooth wall fields and 3 front-edge fields. Let the optimizer pick the best step with the rules in it: at most 3 to 4 mm, from a raw start 2.5 mm near the driver and more toward the mouth. Mesh, solve, repeat.
- **Stops when:** the real gain is under half of the predicted gain twice, or under 0.02.
- **Risk:** it walks downhill from its start. It will not jump to another family. That is what C and the archive are for.
- **Needs in the GPU solver:** a point source at a listening position as one more right-hand side. The fork already solves several sources with one factorization ([TOOLCHAIN](../../../TOOLCHAIN.md), 2026-11-03), so the extra cost should be small (I).

### C in detail: textbook waves as starts

- The start is drawn from textbook waves only: the flow lines of a round disc are hyperbolas, so the side wall is a hyperbola that ends at 40 degrees and the top wall one that ends at 25. Rounded-rectangle sections between them, a 60 mm roll at the mouth.
- It is not a good horn: score 6.46, V only 30 to 35 degrees above 8 kHz. Option B took it to **1.33** in five solves: H 76.7 ± 2.1, V 55.0 ± 4.5, and 77 degrees at 12.7 kHz. The next step is predicted at 1.14. One step in between failed and was thrown away: too big at the throat, too few frequencies watched (ledger L18).
- Its value is that it comes from no earlier design of ours. Other cheap starts of this kind: two apex lines at different depths (the old constant-directivity recipe), or a mild waist, which was the best family in the round test.

### 0 in detail: the limit map

Lowest frequency at which a flat mouth can hold a beam, textbook formula `sin(half angle) = 3.79 / (k x mouth size)` (C):

| Mouth 466 x 311 mm | holds from about |
|---|---:|
| 80 degrees across 466 mm | 690 Hz |
| 50 degrees across 311 mm | 1,570 Hz |

So V cannot hold 50 below about 1.6 kHz on this mouth, whatever the wall does. That is exactly where the score starts to count V. For 50 from 900 Hz the mouth would have to be about 540 mm high.

### A in detail: wave and wall together

- One frequency, no solver, 5 seconds: 93 to 79 degrees at 1.5 kHz, 56 to 78 at 4 kHz, checked by an independent solver. One wall for seven frequencies: ± 7 to 11 degrees from three of four starts, worse from the fourth. (M, round horns)
- It is your idea in its working form: do not demand the exact beam *and* a perfect wall. Allow a little of both errors and shrink them together. Photonics came to the same point ("objective-first", 2012) and then finished with option B's method.
- As a start for B it saved about half the solves in one case of four, and led to no shape that ordinary starts miss.

## Why the literal version fails

A rigid wall must stop the air at every moment, not on average. In plain words, **the wavefronts and the lines of equal loudness must both meet the wall at a right angle.** The first is free: energy flow lines do it. The second fails wherever the beam gets quieter toward its edge, and a beam that is 6 dB down at the edge always does.

![Leak through the no-flow wall](figures/literal_idea_leak.png)

- **Counting:** a wall is one free surface. Every frequency asks for two conditions on it. One picked beam already asks too much, 23 frequencies hopelessly so. (C)
- **Errors blow up:** traced back to 25 mm at 1 kHz, the field is about 2,000 times stronger than a plain wave. (C)
- **The exceptions prove it:** only flat, cylindrical and spherical waves keep the same rigid walls at all frequencies (Putland 1993, P). That means tubes, wedges and cones. An 80 x 50 cone *is* the field-first answer for the middle of the horn. What is left to design is the throat at the top and the mouth at the bottom of the band. (I)
- **Your zones were right:** slow flow below about 3 kHz and rays above about 30 kHz for a 36 mm throat, 0.4 and 4 kHz for a 300 mm mouth. The throat is in neither zone in the top two octaves. (C)

## What this could change

| Where | Change | Label |
|---|---|---|
| Handle searches | No probing solves. 22 solves before the first step (the new three-line, five-place layout) become 1 | M |
| Handle guide on main | "Start with 3 lines, go to 5 only when stalled" saves solves that are now free. Start with 5 | M, one horn |
| Loading | The price is visible: resistance at 826 Hz of 0.43 / 0.51 / 0.58 / 0.60 costs score 0.430 / 0.454 / 0.521 / 0.570 on this horn | M, predictions |
| **One-surface speaker** | Its kickoff leaves gradients out as "a solver project". They are not one for rigid walls. On the wrapped speaker horn one map already covers horn, box, woofer and crossover, and predicts the complete-speaker score within 0.02 for steps up to 3 mm, 0.06 for one of 7 mm ([page](WRAPPED_HORN.md)). Cabinet edges are only more wall | M for the horn on its box. I for moving the cabinet itself |
| **Throat loading** | It needs length, not a cleverer wall. A throat 40 mm longer tripled it, and the free wall brought the beam back ([page](WRAPPED_HORN.md)) | M, one horn |
| **Speaker score** | One shared EQ of at most +-6 dB punishes a well-loaded horn ([ledger L33](LEDGER.md)) | M |

## Not proven

- **Second solver: done** for the hand-over horn (above). The other horns in the first table (original FAV-013, beam first, textbook) were solved on the CPU only.
- **Real driver, woofer, box, print.** The source is a flat 36 mm cap. At 12.7 kHz the result depends on the driver's exit wave.
- **Buildability.** Slices near the driver are still a rounded X, not an oval. Bends along the wall are about as before: tightest 24 mm (26 before), front edge 12 mm (12 before). No print was made.
- **A free wall finds every hole in a rule.** It did so once here: a limit on the centre dent moved the pinch 30 degrees to the side (ledger L21). Shape rules must cover the whole surface.
- **Other goals.** Three horn families and one goal (80 x 50) tested.
- Round-horn results do not carry over by themselves.

## Who did this before

| Field | What they did | What it tells us | Read |
|---|---|---|---|
| Photonics, Lu and Vuckovic 2012, 2013 | Asked your exact question: give the solver the field, get the structure. The plain way "would inevitably run into many problems". Fix: keep the field, shrink the physics error, then finish with steepest descent | A first, then B. Two materials only (our air or wall) is the hard case | at the source |
| Inverse scattering, Kirsch, Kress, Colton | Find the wave, then the surface where the wall condition holds | Only stable as a joint fit. "Less popular", less accurate than stepping the wall | at the source |
| Seismics, van Leeuwen, Herrmann; Aghamiry 2018 | Relax the wave equation to get out of wrong local answers | Helps from poor starts. The weight is the hard part | at the source (2018) |
| Horns, Schmidt, Wadbro, Berggren 2016 | Same kind of wall map, 1,762 wall points, 1,789 steps, for efficiency only | Beam was left for the future | at the source |
| Horns, Udawalpola, Berggren 2008 | Same method for efficiency **and** directivity, in 2D. Forcing directivity cost much efficiency | The beam goal is not new. Added 2026-12-29 | abstract |
| Horns, Hipperson, Hargreaves, Cox 2026 (JAX-BEM) | 70 x 50 horn, 4 to 18 kHz, gradients through the whole solver, about 100 GB | Closest to us. We need two wall pressures instead | at the source |
| Sound-hard objects, Takahashi 2021 | The same formula, 3D, with a point source as wave 2 | Confirms our formula | at the source |
| Gyrotron launchers (170 GHz tubes), KIT 2019 | Correct the wall until both waves match. Built and measured | 96 % of the wanted beam. Smoothing the ripples from 1.5 to 29 mm radius cost 0.3 % | at the source |
| Lamps and solar, Winston, US4237332 (1980) | A mirror along the lines of energy flow leaves the flow undisturbed | For a round disc the answer is a turned hyperbola, the same curve as the oblate spheroidal waveguide (I). Walls that are not round are possible if they are made of flow lines. That is your idea for rays, and our textbook start | patent at the source |
| Low to high frequency, Borges and Greengard 2014 | Fit the low end first, add wall detail as frequency rises | Good rule for raw starts | at the source |

Outside agent's full report: [research/outside_report.md](research/outside_report.md). Where it differs, this page wins.

## Ideas to keep

1. **Hear all directions.** Extra listening angles are free. Ask for a steady beam in 12 directions around the axis, not in 2. With 4 directions the wobble moved to a fifth one (ledger L27).
2. **Free phase.** The target is loudness only. The phase of the far wave is free, and any field-first fit should use that freedom.
3. **Breathing wall.** Ask for the exact beam, let the wall leak as little as possible, then replace the leak by a wall move. This is option A without a new solver.
4. **Two focal lines.** 80 x 50 in ray terms is one apex line for H and another for V at different depths. That is the old constant-directivity horn, and a good start for C.
5. **Driver exit and phase plug.** The same map works on any rigid surface, also inside the driver.
6. **CBT cap** as the wanted wave across the mouth, stretched to 80 x 50. No published version found.

**Name of the method:** adjoint shape optimization. Decision tree, terms and sources for daily use: [ADJOINT_METHOD.md](../../knowledge/ADJOINT_METHOD.md).

## Sources

All opened on 2026-12-28 or 2026-12-29. Only from this lane's own research.

- Lu and Vuckovic 2012, objective-first design: https://arxiv.org/pdf/1207.2499
- Lu and Vuckovic 2013, nanophotonic computational design: https://arxiv.org/pdf/1303.5823
- Colton and Kress, Looking back on inverse scattering theory: https://num.math.uni-goettingen.de/kress/looking-back.pdf
- Serranho, thesis on the hybrid method: https://d-nb.info/988952734/34
- Borges and Greengard 2014, from low to high frequency: https://arxiv.org/pdf/1408.5436
- Aghamiry et al. 2018, relaxed wave equation: https://arxiv.org/pdf/1809.00891
- Takahashi et al. 2021, shape sensitivity for hard objects: https://arxiv.org/pdf/2105.04456
- Bao et al. 2025, higher-order shape derivatives: https://arxiv.org/pdf/2501.03719
- Schmidt, Wadbro, Berggren 2016, 3D horn optimization: https://people.cs.umu.se/martinb/downloads/Papers/ScWaBe16.pdf
- Kasolis, Wadbro, Berggren 2012, curvature control: https://people.cs.umu.se/martinb/downloads/Papers/KaWaBe12M.pdf
- Hipperson, Hargreaves, Cox 2026, JAX-BEM: https://arxiv.org/html/2604.21431
- Jin et al. 2019, smoothed gyrotron launcher: https://publikationen.bibliothek.kit.edu/1000092676/24865289
- Winston 1980, US4237332: https://patentimages.storage.googleapis.com/b6/61/72/f98a5498df9884/US4237332.pdf
- Putland 1993, one-parameter waves (abstract only): https://www.aes.org/e-lib/browse.cfm?elib=6999
- de Castro, Merigot, Thibert, reflectors by optimal transport: https://arxiv.org/pdf/1403.0062
- Barnett and Betcke 2008, error growth in wave fits: https://arxiv.org/pdf/0708.3533
