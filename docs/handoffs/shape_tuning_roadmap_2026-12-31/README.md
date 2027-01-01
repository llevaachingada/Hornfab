# Shape tuning roadmap: one method, then one surface, then multiple entry

**2026-12-31. A study: reading, outside research and planning. No solve, no change to solvers or scores. Status: handed off, 6 and 7 not solved.**
Parent integrator: the cloud Claude Code session on branch `claude/confident-pasteur-zvhwsf`. Whoever takes over writes their name here, commits, pushes, compares the remote SHA and lists leftovers.
Labels: **M** solved by one of our branches (simulation), **C** calculated here, **P** published and read, **I** inferred.

> **New here? Start with [assignment 06](06_FIND_THE_WORKFLOW.md), then the [handoff](05_NEXT_AGENT.md).** First job: find the right way to choose spacing, crossover and delay together, from our tools and from research. The owner picked configurations 6 and 7 as shapes, their spacing is open.
>
> **Owner's rules, 2026-12-31:** the woofer is never tucked, the horn's mouth never sits in front of the woofer, horn and woofer are truly time-aligned.

## In one minute

1. **Your two methods are one method.** The returned wave says *where* a push matters. The B-spline says *what* a smooth, buildable push looks like. The step chooser says *how far*. The wave-back code already moves the wall with B-spline bumps. Only the handle search still gets its numbers the slow way, one solve per handle.
2. **Four pull requests are combined here:** [#97][pr97] wave-back, [#95][pr95] one surface, [#96][pr96] SAWMOD and multiple entry, [#98][pr98] waveshaper, plates and Lensguide. They clashed only in notes, not in code.
3. **The blended two-way is drawn: [6 and 7](02_ONE_SURFACE.md).** Horn shaped round a 12-inch at 265 mm or a 10-inch at 240 mm, mouth level with the cone, crossover 850 to 900 Hz, woofer delayed 0.68 ms. Estimate: 55 degrees up and down, +-4, from 800 Hz to 4 kHz. **Not solved, and the map below 800 Hz and outside the beam is not good yet.**
4. **New: the two waves are also a port map.** One map of a horn shows, for every spot on its wall, how a woofer would sound from there and how much a hole there would hurt the treble. The math is published. Nobody has tried it on our horns yet.
5. **Earlier pages said 475 Hz, then 700 to 750 Hz. Both were wrong.** They came from a score with blind spots and from forced equal slopes on a horn that was not shaped round its woofer. 800 to 1000 Hz works.

![6 and 7](figures/pursue.png)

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
| 6 | **One ruler for both lanes:** the whole speaker with free DSP, plus loading, plus the angle up and down from the crossover up | The lanes stop picking opposite horns and crossovers | Small |
| 7 | **Step limits by wavelength**, not by mm | Fewer failed steps in the top octave | Free |
| 8 | **Print error and driver shape for free** | A map of where the print must be exact and where sanding is harmless | Free once 1 is done |
| 9 | **Print B1 and measure it** | Nothing here has met a microphone yet. This is the largest unknown | One print, one driver, one measuring session |

Details, evidence and tests: [01 One method](01_ONE_METHOD.md).

## Fast path to the blended two-way

- [x] **1. Combine** the four pull requests. Done on 31 December in #99.
- [ ] **2. Hold the PC run sheet waiting in #95.** It still tunes tucked bodies.
- [ ] **3. Solve 6 and 7 as built,** after your yes.
- [ ] **4. Get the centre-to-centre distance right** from the real acoustic centres, refit the lip.
- [ ] **5. One wall map,** then three steps, mouth limit 0 mm. You see the shape and the map after each.
- [ ] **6. Fine check, real drivers, print, measure.**

Details and stop signs: [handoff](05_NEXT_AGENT.md#next-steps).

## The same tools for a multiple-entry horn

- **One map answers the first two questions below for every spot of the wall.** Today each port position costs its own solve. Of the six shape knobs in our multiple-entry search, only the two horn angles would still need one (C).

![Three port questions](figures/port_questions.png)

- **It takes over where a direct woofer stops, from about 1000 Hz up.** That needs small mids, 5 to 6.5-inch, and a horn that opens faster near the throat than B1. With 8-inch cones it wants 475 to 700 Hz: ports may then sit further out, where the horn is big and a hole hurts the treble less.

![Entry zone](figures/entry_zone.png)

- **The chamber and canal get tuned the same way,** with one change learned from published compression driver work: aim at the ideal smooth response, do not ask for "as loud as possible". Asking for loud left the resonances in (P).
- **Honest limit:** up to about 1000 Hz the ordinary two-way should do without it. Multiple entry buys a higher crossover, a symmetric beam and a front without a woofer on it. So it comes second.

Workflow, first candidate, cavity rules and what to write into the repo: [03 Multiple entry](03_MULTIPLE_ENTRY.md).

## Decisions for you

| # | Question | My pick | What would change it |
|---|---|---|---|
| 1 | ~~Put the combined work (#99) on `main`?~~ | **Answered: yes,** 31 December | |
| 2 | May I change the run sheet in #95, so no run uses a tucked body? | **Yes** | |
| 3 | Solve 6 and 7? | **Yes,** two bodies, about 12 minutes each on a processor by the tool's own notes | |
| 4 | ~~Does the rule also cover a horn that hangs in front?~~ | **Answered: yes.** The mouth stays level with the woofer | |
| 5 | Lift the multiple-entry pause of 2026-11-12 for two desk stages? | **Yes,** the port map and its check only | |
| 6 | Build the shared tool? | **Yes,** after the merge | |
| 7 | Print B1 now, before more tuning? | **Yes** | |

## Not proven

- Everything is simulation. No print, no microphone, no real driver in any of these numbers.
- **6 and 7 have never been solved.** Their numbers come from the same horn and woofers as separate boxes, moved on paper. The new front is not in them.
- **The centre-to-centre distance is in doubt** ([why](05_NEXT_AGENT.md#start-with-these-two-the-owner-is-not-satisfied-with-them)).
- The port map is derived and has published support. It has not been checked on our horns. The check is stage 2 in [03](03_MULTIPLE_ENTRY.md#the-ladder).
- I read what is on GitHub. Work that exists only on the PC is not in here.

## Pages

| Page | For |
|---|---|
| [01 One method](01_ONE_METHOD.md) | The study: math, code, proof, improvements with tests |
| [02 One surface](02_ONE_SURFACE.md) | Configurations 6 and 7: sizes, sections, beam maps, time alignment, why not tucked or forward |
| [03 Multiple entry](03_MULTIPLE_ENTRY.md) | Port map, chamber and canal, ladder, repo set-up |
| [04 Sources](04_SOURCES.md) | What was read, how deeply, and what it supports |
| **[06 Assignment](06_FIND_THE_WORKFLOW.md)** | **First job:** audit of our tools and sessions, research, one workflow, how to make agents use it |
| **[07 Next-agent brief](07_NEXT_AGENT_BRIEF.md)** | Renders, section cuts, 1-inch throat & flange catches, past agent mistakes, Phase A–D plan |
| **[08 Senior-review proposal](08_SENIOR_REVIEW_SKILLS_AND_FIXES.md)** | Line-cited root-cause taxonomy F1–F9, proposed edits P1–P10, and 7 adversarial questions |
| **[09 Senior-review grounded verdict](09_SENIOR_REVIEW_GROUNDED_VERDICT_2027-01-01.md)** | Primary-paper & PDF datasheet audit, answers to all 7 questions, `bass_reference` box designs, and exact binding diffs awaiting owner yes |
| **[05 Handoff](05_NEXT_AGENT.md)** | **Start here to continue:** open doubts, rules, files, commands, next steps, start prompt |
| [desk_numbers](desk_numbers.txt), [time_align](time_align.txt), [spacing_check](spacing_check.txt), [crossover_free](crossover_free.txt), `scripts/`, `bodies/` | The arithmetic, the pictures, the two bodies and how to build them |

[pr95]: https://github.com/llevaachingada/Hornfab/pull/95
[pr96]: https://github.com/llevaachingada/Hornfab/pull/96
[pr97]: https://github.com/llevaachingada/Hornfab/pull/97
[pr98]: https://github.com/llevaachingada/Hornfab/pull/98
[ledger]: https://github.com/llevaachingada/Hornfab/blob/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/field_first_2026-12-29/LEDGER.md
