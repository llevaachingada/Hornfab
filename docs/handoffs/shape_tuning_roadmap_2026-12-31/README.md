# Shape tuning roadmap: one method, then one surface, then multiple entry

**2026-12-31. A study: reading, outside research and planning. No solve, no change to solvers or scores. Status: proposal, waits for the owner.**
Parent integrator: the cloud Claude Code session on branch `claude/confident-pasteur-zvhwsf`. Whoever takes over writes their name here, commits, pushes, compares the remote SHA and lists leftovers.
Labels: **M** solved by one of our branches (simulation), **C** calculated here, **P** published and read, **I** inferred.

> **Owner's rule, 2026-12-31: the woofer is never tucked under the horn's lip.** The one-surface lane had built it that way, and the first draft of this study carried it along. That was a mistake, and our own data shows why ([evidence](02_ONE_SURFACE.md#why-not-tucked)). Every plan here has the woofer in the open.

## In one minute

1. **Your two methods are one method.** The returned wave says *where* a push matters. The B-spline says *what* a smooth, buildable push looks like. The step chooser says *how far*. The wave-back code already moves the wall with B-spline bumps. Only the handle search still gets its numbers the slow way, one solve per handle.
2. **`main` does not have this work.** 46 commits sit in four open pull requests: [#97][pr97] wave-back, [#95][pr95] one surface, [#96][pr96] SAWMOD and multiple entry, [#98][pr98] Lensguide. They clash only in log and index pages, not in code. This study read all four.
3. **The blended two-way needs a new start shape, not a new tool.** Horn B1, woofer flush and in the open, crossover near 450 to 500 Hz. Down there close spacing buys nothing: B1 scores 2.13 with the woofer 340 mm below and 2.20 at 250 mm (M, lower is better, scatter 0.14).
4. **New: the two waves are also a port map.** One map of a horn shows, for every spot on its wall, how a woofer would sound from there and how much a hole there would hurt the treble. The math is published. Nobody has tried it on our horns yet.
5. **A catch in the low crossover:** B1 has a throat resistance of only **0.18 at 500 Hz** (M; 1.0 is fully loaded). It wins on beam and loses on loading. That is the next job for the wall map.

![One method](figures/one_method.png)

## Same or different?

| Part | Handle search | Wave-back | Verdict |
|---|---|---|---|
| What moves | 12 to 21 B-spline handles | 50 to 131 B-spline bumps on horns, about 180 round bumps on the one-surface front | Same idea, more freedom |
| How the slopes are found | Nudge one handle, solve, repeat | Two waves, multiplied on the wall | **The only real difference** |
| What the slopes are | Change of the complex sound at every angle, per mm | The same numbers | Same table |
| How the step is chosen | Best point inside a small box, shape rules as costs | Same | Same |
| Check | A real solve | A real solve | Same |

**Proof they agree (M):** one wave-back solve predicted 12 old handle nudges with correlation 0.999 ([ledger L12][ledger]). It also predicted why the handle search stalled: 15 handles can reach about 0.69, the search ended at 0.71 (L15).

## What I would improve, in this order

| # | Change | What you get | Cost |
|---|---|---|---|
| 1 | **Keep the two waves on disk**, not only the finished slopes | New handles, ports, driver shapes and print errors can be tested later without a solve | About 34 MB per horn (C) |
| 2 | **All listeners in one solve** | The PC route runs 37 solves for one map (845 s on W1, M). Boundary Lab's engine already takes 25 sources at once | Small |
| 3 | **Let the map pick the handles** | Your "where exactly do we put the point". Today the places are fixed by us, then the map fills in how far | Free test on the stored maps of W1, W2, W3 |
| 4 | **Hard no-go zones in the tuner** | It stops buying dB with shapes you would never build. Without one, even the open body crept 15 mm over the cone by itself (M) | Small |
| 5 | **One shared tool** instead of eight script copies of the map and seven step choosers | Every speaker type uses the same checked code | One work package, needs your yes |
| 6 | **One ruler for both lanes:** the whole speaker with free DSP, plus loading at the crossover | The lanes stop picking opposite horns | Small |
| 7 | **Step limits by wavelength**, not by mm | Fewer failed steps in the top octave | Free |
| 8 | **Print error and driver shape for free** | A map of where the print must be exact and where sanding is harmless | Free once 1 is done |
| 9 | **Print B1 and measure it** | Nothing here has met a microphone yet. This is the largest unknown | One print, one driver, one measuring session |

Details, evidence and tests: [01 One method](01_ONE_METHOD.md).

## Fast path to the blended two-way

- [ ] **1. Merge** the four pull requests, #97 first, then #95, #96, #98.
- [ ] **2. Hold the PC run sheet waiting in #95.** It still tunes tucked bodies.
- [ ] **3. Pick the compression driver.** It sets the crossover, and the crossover decides how much room the woofer gets.
- [ ] **4. Build the open body** round horn B1: lip flows into the front, cone flush, nothing in front of it. **You look at it before anything is solved.**
- [ ] **5. One wall map** from 350 Hz to 1.6 kHz. It shows which zones of the front matter.
- [ ] **6. Three steps**, with the no-go zone on. You see the shape after each one.
- [ ] **7. Ask the same map for the price of loading** at 500 Hz: a longer throat, paid back by the wall.
- [ ] **8. Fine check to 12.7 kHz,** then real drivers and box air in Boundary Lab.
- [ ] **9. Print and measure.**

About 21 solves for steps 5 to 8. Shape, numbers and stop rules: [02 One surface](02_ONE_SURFACE.md).

## The same tools for a multiple-entry horn

![One family](figures/one_family.png)

- **One map answers the first two questions below for every spot of the wall.** Today each port position costs its own solve. Of the six shape knobs in our multiple-entry search, only the two horn angles would still need one (C).

![Three port questions](figures/port_questions.png)

- **A crossover near 475 to 600 Hz is what makes it practical.** Ports may sit much further out, where the horn is big and a hole hurts the treble less.

![Entry zone](figures/entry_zone.png)

- **The chamber and canal get tuned the same way,** with one change learned from published compression driver work: aim at the ideal smooth response, do not ask for "as loud as possible". Asking for loud left the resonances in (P).
- **Honest limit:** at 440 to 455 Hz the ordinary two-way has little interference left, 8 to 9 dB at 60 degrees below the axis (M). Multiple entry buys a symmetric beam and a front without a woofer on it. It is not a rescue, so it comes second.

Workflow, first candidate, cavity rules and what to write into the repo: [03 Multiple entry](03_MULTIPLE_ENTRY.md).

## Decisions for you

| # | Question | My pick | What would change it |
|---|---|---|---|
| 1 | Merge the four pull requests? | **Yes, first.** Agents keep starting from an old `main` | A lane you want to drop |
| 2 | May I change the run sheet in #95, so no run uses a tucked body? | **Yes** | |
| 3 | 1.4-inch coaxial driver, or the HF1440? | **Coaxial.** B&C recommends 300 Hz for the [DCX464][dcx]'s mid section, Faital 700 Hz for the HF1440 (P). A low crossover is what lets a 12-inch sit in the open | Its price: $762 at one US shop, seen in a search result on 2026-12-31, check it. With the HF1440: a 10-inch in the open at about 275 mm |
| 4 | Does "never tucked" also cover a separate horn that hangs in front of the cone? | **Yes** at low crossovers, it gains nothing there | Your rule of 14 December allows that overlap. I left it as it is until you say |
| 5 | Lift the multiple-entry pause of 2026-11-12 for two desk stages? | **Yes,** the port map and its check only | |
| 6 | Build the shared tool? | **Yes,** after the merge | |
| 7 | Print B1 now, before more tuning? | **Yes** | |

## Not proven

- Everything is simulation. No print, no microphone, no real driver in any of these numbers.
- **The open one-surface body with B1 has never been solved.** The case for it comes from B1 on a plain box, from the first flush bodies at 800 Hz, and from plain sums.
- The port map is derived and has published support. It has not been checked on our horns. The check is stage 2 in [03](03_MULTIPLE_ENTRY.md#the-ladder).
- The low-crossover ranking uses a report measure with chosen weights. It has no loading term.
- I read what is on GitHub. Work that exists only on the PC is not in here.

## Pages

| Page | For |
|---|---|
| [01 One method](01_ONE_METHOD.md) | The study: math, code, proof, improvements with tests |
| [02 One surface](02_ONE_SURFACE.md) | The blended two-way: shape, why not tucked, new run list, stop rules |
| [03 Multiple entry](03_MULTIPLE_ENTRY.md) | Port map, chamber and canal, ladder, repo set-up |
| [04 Sources](04_SOURCES.md) | What was read, how deeply, and what it supports |
| [desk_numbers.txt](desk_numbers.txt), `scripts/` | The arithmetic, the pictures, and `free_view.py`: is the woofer in the open? |

[pr95]: https://github.com/llevaachingada/Hornfab/pull/95
[pr96]: https://github.com/llevaachingada/Hornfab/pull/96
[pr97]: https://github.com/llevaachingada/Hornfab/pull/97
[pr98]: https://github.com/llevaachingada/Hornfab/pull/98
[ledger]: https://github.com/llevaachingada/Hornfab/blob/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/field_first_2026-12-29/LEDGER.md
[dcx]: https://www.bcspeakers.com/en/products/hf-driver/1-4/8/DCX464
