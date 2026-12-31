# Plan: the one-surface speaker

**Stopped and handed over, 2026-12-27.** Part A done, B4 done for six of eight shapes, the rest not started. The owner asked for a report and a fresh start with more research: [05 Report](05_REPORT.md), [06 Next session](06_NEXT_SESSION.md). **Do not continue this plan as it stands**, 06 replaces its order of work.
It was approved with "I trust you to make decisions. Continue" and answers the [kickoff](README.md). Results: [evidence page](../../evidence/one_surface_2026-12-27/README.md). Scoring: [04](04_SCORING_REVIEW.md).
Parent integrator: the session that runs the work, one at a time. For this plan, the cloud session on `claude/nifty-bell-hrfrn9`.

## In one minute

- **Do it.** Build the horn, blend, woofer area and cabinet as one closed body, and judge the whole speaker. Our own data backs this: a horn's score alone says nothing about how good the finished speaker is (rank match +0.01 and +0.02 on 11 and 17 horns) [measured, simulation].
- **Do not assume the full blend wins.** Wrapping the horn further round the woofer improved the crossover but spoiled the beam. The shape test decides.
- **My pick:** one CAD half body, grown from the "fitted flush" box we already have. 12-inch woofer, about 825 Hz, 36 mm throat.
- **Loading:** set a limit, not a price. "Lose no more than 1 dB at the crossover, then make the beam as steady as you can."
- **First GPU budget: 3.5 hours expected, 5 hours maximum, about 60 solves.** Every step has a stop rule.

![Zones of the speaker and the five shapes of the test](shape_test.svg)

## What changed since you approved it

| Change | Why |
|---|---|
| **Host horn is now FAV-013 tuned** | Step A1 threw out `0523bad3409d`: its corners run 81 mm ahead of the top and its centrelines bulge out 33 % and 14 % |
| **That host misses the 1 dB loading limit** | It loses about 2 dB at the crossover. The shape test still works, since every shape uses the same horn. The loading question moves to B7 |
| **Three new shapes, 5, 6 and 7: a waveguide round the woofer** | Your idea of 2026-12-27. First solves: a guide 50 to 75 mm deep makes the woofer's beam follow the horn's |
| **Part B runs on a cloud CPU, not on your GPU** | Your PC is not reachable from here. The CPU gives the same numbers as your GPU (0.00 dB on a stored speaker). GPU hours used: 0 |
| **The shape test has its answer: none of the six wins up and down** | All sit 1.9 to 2.2 dB off a steady vertical beam with the best possible filter. Spacing and mouth height decide, not the edges ([report](05_REPORT.md#why-up-and-down-does-not-blend)). None of the six had a real morph between horn and woofer, so that zone is still untested |
| **B1 to B3 and B5 to B7 were not run** | You stopped the work to set it up better first |

## What you decided

| Question | Your answer | What it fixes |
|---|---|---|
| Woofer, crossover | 12-inch, 800-850 Hz | 12PR300 as first woofer, 825 Hz as design point |
| Build | Printed front in bolted sections, plywood box | The blend may be any printable shape. The box behind stays flat and simple |
| Size | About 500 x 950 x 420 mm, soft | Horns of 465-480 mm fit |
| Loading price | "Re-evaluate the scoring" | Done as research, [page 04](04_SCORING_REVIEW.md). No price needed from you |

## The end product, zone by zone

| Zone | Job | Range | May change | Judged by | Build limits |
|---|---|---|---|---|---|
| 1 Throat | Load the driver | 660 Hz up | Nothing at first. Length later | Loading in dB, resonance | Fits a real 36 mm driver |
| 2 Horn wall | Hold one constant angle | 1.2-12.7 kHz | Nothing at first, smooth handles later | H, V and 45 degree wobble | Owner shape rules, wall 3 mm or more |
| 3 Blend | End the horn without a hard edge | 500 Hz-5 kHz | Lip roll, radius, how far it runs, more at the corners | Wobble, drop above and below axis | Printable, smooth |
| 4 Woofer area | Bring the woofer close, keep its beam clean | 300 Hz-1.3 kHz | Woofer height, surround shape, how much lip is cut | Crossover handover | Flat seat, frame 315 mm, cone free to move |
| 5 Outer shell | Soften edges, hold volume | 200 Hz-2 kHz | Edge radius, taper, height | Wobble below 2 kHz, size | Joint to plywood on a flat plane behind the front |
| Not surface | Box air, port, damping, motors, filter | 30 Hz-1.3 kHz | Tuned at the end | Box-air check | Lining must be measured one day |

**A width problem the kickoff missed.** A 470 mm horn in a 500 mm front leaves 15 mm each side. The radius that starts to matter at 800 Hz is about 54 mm, and that would need a cabinet near 580 mm wide [calculated]. So at the sides the horn's own lip **must be** the cabinet edge. That is the best argument for one surface. The room to blend is at the corners, above, and below.

A 2026 paper points the same way. An optimizer working on a 70 x 50 degree horn added a smooth mouth ending by itself, with the largest flare at 45 degrees. The authors credit that with most of the gain. It ran 4-18 kHz, simulation only, no cabinet [paper read].

## Three routes

| | **1. One CAD half body (pick)** | 2. Extend our point grid past the lip | 3. Weld meshes in Boundary Lab |
|---|---|---|---|
| Idea | `recess.py` already cuts a horn-shaped pocket in a half box, with cone, port and named faces. Close the gap and join the skins | Let the horn's rows of points run on over the front and round the edges | Horn mesh and cabinet mesh stitched into one skin |
| Good | Real corners, real woofer seat, same file can go to print | The smooth handles work on it at once | Exists today, brings box air |
| Risk | Joining can leave slivers at the lip | The woofer hole does not fit a grid that fans out from the throat | Its box generator has no half model. The seam must match point for point |
| Effort | Medium | Large | Small for one shape, large for many |
| What kills it | No clean closed mesh after three honest tries on two shapes | Folded cells round the woofer | Seam errors, or it needs whole models |
| Use it for | Everything first | Later, for tuning zones 2 and 3 | Second opinion, and the box-air check |

Route 1 needs new geometry code in our own scripts. It needs no new mesher or solver, and no edits to installed packages.

## Which horn goes in

| | Pick: `0523bad3409d` | Backup: FAV-013 tuned, `3c0f5201c601` |
|---|---|---|
| Size W x H x D | 470 x 306 x 303 mm | about 465 wide, 229 deep |
| Beam to 8 kHz | H 76 +-2.4, V 48 +-1.2 | H 77, V 53 |
| Beam to 12.7 kHz | **Unknown, stored solve stops at 8 kHz** | H +-2.3, V +-2.3, narrows to 66 at the top |
| Crossover loading | -0.7 dB, resistance .82 at 841 Hz | about -2.0 dB, resistance .43 |
| Shape | **Fails the owner shape rules** (A1) | **Passes** (A1). Strong waist near the driver. You have not approved the look |

Of 1,862 stored horns that fit your size, `0523bad3409d` sits on the best line between steady beam and loading ([chart](04_SCORING_REVIEW.md#what-our-own-horns-say)). If it fails the shape check or falls apart above 8 kHz, switch to the backup. **It failed the shape check, so the backup is in.**

Check early: 303 mm of horn plus the driver behind it must fit in 420 mm. That leaves 117 mm for driver, cable and panel. The HF1440's depth is not in our files.

## Steps and gates

**Part A. Proofs on the CPU, no GPU**

- [x] **A1 Horn check.** `tools/horn_sections.py` on the host. *Stop:* corners ahead of top or a centre bulge, use the backup. **Done: first pick failed, backup passes and is the host.**
- [x] **A2 One closed half body.** Named faces for all five zones, cone and port. *Pass:* watertight, no crossing faces, no slivers, horn wall within 0.2 mm of the original.
- [x] **A3 Five shapes from one recipe.** (Now eight.) Only the drawn differences change. Slice pictures for you to look at. *Stop:* if route 1 fails here, go to route 3 for the shape test.
- [x] **A4 Score replay.** The checks in [page 04](04_SCORING_REVIEW.md#tests-before-any-search-uses-it), on stored solves only. **Done: works after one fix, not ready for a search.** The `L_spk` limit has to be set on real one-surface speakers first.

**Part B. Small GPU steps, one job at a time**

| Step | Solves | Time | Go | Stop |
|---|---:|---:|---|---|
| B1 Host horn alone to 12.7 kHz | 1 | 5 min | Wobble 4 degrees or less | Use the backup horn |
| B2 Rebuild a known speaker with the new builder | 2 | 5 min | Within 0.5 dB of the stored one, 300 Hz-4 kHz, inside +-60 degrees | Fix the geometry, no further solves |
| B3 Half model with box air against whole model | 2 | 30 min | Same within 0.5 dB | Box-air checks run as whole models, coarser |
| B4 Shape test, 200 Hz-8 kHz, air off | 5 + 2 repeats | 15 min | See next table | See next table |
| B5 Top band to 12.7 kHz for the shapes still alive | up to 5 | 75 min | Beam holds | Drop that shape |
| B6 Box air on the best two, filter tuned again | 2 | 30 min | Order stays the same | Say so, and rank with air on |
| B7 Loading limit test ([page 04](04_SCORING_REVIEW.md#the-one-gpu-test)) | up to 42 | 50 min | Holds 1 dB for 0.5 degree or less | Limit goes back to the drawing board |
| **Total** | **about 60** | **3.5 h** | | **Hard cap 5 h** |

Times: B4 and B7 come from our own runs (about 2 min per speaker, 41 horn solves in 45 min). B3, B5 and B6 are estimates, the weakest numbers here.

**Part C. After the gates, ask again.** A whole-surface search with 10 to 15 handles on zones 3, 4 and 5, at most 60 solves. Then freeze those and open zones 1 and 2.

## The shape test

Shapes 0 to 4 are in the drawing, and [pictures of all eight](../../evidence/one_surface_2026-12-27/bodies.png) are on the evidence page. Shapes 5, 6 and 7 add the woofer waveguide: 5 at 300 mm spacing, 6 at 250 mm, 7 with sloped side walls only. Same drivers, filter tuned separately for each. Shape 0 hangs in front of our 12-inch library box, 420 x 620 x 420 mm. Shapes 1 to 3 also share the horn wall and the 300 mm driver spacing, about as close as horn and cone go without touching. Shape 4 moves the woofer up to 250 mm, and that is only possible by cutting the horn's lower lip.

**Mounting:** the 12PR300 frame is 315 mm across. At 300 mm it already reaches 11 mm under the horn's lip, at 250 mm about 61 mm. So the woofer goes in from behind, set back a little. Check this clash in A2 before any solve.

Judged side by side, never as one number:

| Measure | A real win is at least |
|---|---|
| Wobble H, V and 45 degrees, 1.2-12.7 kHz | 1 degree |
| Worst drop within 20 degrees up or down, crossover region | 1 dB |
| Speaker score (`L_spk`), as a check only | 0.25 |
| Crossover loading | 0.3 dB |

| Result | Then |
|---|---|
| 3 or 4 beats 2 | The blend earns its keep. Go to part C with all blend handles |
| 2 ties or beats 3 | Still one body, with a simple radius. Easier to build, fewer handles |
| 1 ties with everything | The surface between the parts does not matter here. Spend the effort on spacing and horn |
| 5, 6 or 7 beats 3 and 4 | The waveguide goes into the design. Its sizes become handles in part C |
| 0 beats them all | Stop the one-surface line and say so |

**My forecast** [inferred]: 4 is best up and down at crossover and worst on horizontal wobble. 2 and 3 land close together. 250 mm instead of 300 mm is worth about 1.6 dB at 25 degrees off axis [calculated].

## Where the kickoff was off

| Kickoff said | What I found |
|---|---|
| `wrap051` hints that merging helps | Half the story. At fixed spacing, wrap 30 / 60 / 100 % improved loss at 833 Hz from 1.63 to 1.51 to 1.45, but H wobble went 3.4 / 5.3 / 8.4 degrees. Pinching top and bottom won most of it back ([rules](../../knowledge/typologies/wide_horn_design_rules.md)) |
| Nothing close to one surface exists | [Fitted horns, front flush with the box](../../knowledge/GEOMETRY_LOG.md) ran on 2026-12-16. It worked and was very even across the crossover, though not better than the best |
| A 12-inch means about 300 mm spacing | True only while horn and cone do not overlap. December's 12-inch speakers ran 240-290 mm with the horn hanging in front. One surface gets there by cutting the lower lip |
| 12.7 kHz does not fit on the card | Only with box air on. Outside sound alone fits: 20,152 points used 3.4 GB. About 24,500 should need 5 GB [inferred] |
| Box air belongs in the loop | Not in the loop. With damping and a re-tuned filter the ranking matched at 0.95. Check finalists only |
| 85 % of horns pay nothing for loading, so the score is blind | Those horns lose 0.3 dB in the middle case. The real fault is that nothing stops a **slow slide**: FAV-013 lost about 1 dB while the score saw nothing |
| Average resistance in dB matches driver output at 0.998 | Nearly the same calculation twice. It also rewards a resonance peak |
| `wrap051` loses about 8 dB of driver output | At one frequency, and for a 36 mm throat. Its throat is 25.4 mm. Averaged over the crossover, with the same diaphragm, about 4.5 dB |

## Your decisions, with my pick

**Answered 2026-12-27: "I trust you to make decisions. Continue".** So the picks below stand, except the host horn, which A1 changed. The rules are in [AGENTS.md](../../../AGENTS.md#owner-amendment-2026-12-27-one-surface-speakers).

1. **Host horn.** Pick: `0523bad3409d`, FAV-013 as backup.
2. **Three AGENTS.md rules for one-surface work.** Pick: placement rule does not apply (no gap). Spacing starts at 300 and 250 mm. Loading is read in dB, not as reflection. The old rules stay for separate horns.
3. **GPU: 5 hours maximum for part B.** Pick: yes.
4. **Loading limit of 1 dB.** Pick: yes, as a starting point. You choose again from real horns after B7.
5. **Later, not now:** one impedance sweep of a real compression driver on a tube. It would replace our guessed drivers, and is worth more than any further score theory.

## Checked, assumed, unknown

- **Checked:** kickoff arithmetic, `aperture_blend_mm` never built, `recess.py` and the scoring code read, all nine solve shards replayed on the CPU (32,442 distinct horns), papers listed on page 04.
- **Assumed:** 12PR300, ideal flat driver wavefront, damping factor 0.2 in the box, printer and glue lines good enough to act as one skin.
- **Unknown:** any real measurement. No horn has been printed and measured. No published test of a full blend against a good roundover turned up.
- **Not run when this was written:** no solve, no mesh, no repo tests beyond the document check. What ran since is on the [evidence page](../../evidence/one_surface_2026-12-27/README.md).

## Publication checkpoint

Each part ends the same way: results with a validation label, `CONTINUITY` and `ISSUES` updated in the same commit, push, compare the remote SHA, list any files left dirty. No merge to `main` without its gates.
