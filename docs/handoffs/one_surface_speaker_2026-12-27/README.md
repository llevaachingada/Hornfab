# Kickoff: one-surface speaker, and a throat-loading score that means something

**New here? Start with the [run sheet of 2026-12-29](../one_surface_gpu_2026-12-29/README.md), then [05 Report](05_REPORT.md). This page is the first kickoff, answered and kept as background.**

Written 2026-12-27 for a senior agent in a new thread. Its job was an exploratory plan only: no building, no solves, no scoring change.

![Today two bodies with a gap, the idea is one continuous zoned surface](one_surface_zones.svg)

**Answered 2026-12-27:** [03 Plan](03_PLAN.md) and [04 Scoring review](04_SCORING_REVIEW.md). Tried the same day: [05 Report](05_REPORT.md). Where they correct this page, they win.

## In one minute

- **The idea (owner):** stop designing a horn, a box and a woofer as a kit of parts. Treat the whole two-way speaker as **one continuous surface**. The horn mouth melts into the cabinet. Zones on that surface have different jobs, and the optimizer may shape all of them together.
- **Why now:** Boundary Lab already solves a speaker this way: outside sound, box air and drivers in one coupled solve. It has no shape optimizer. HornFab has the optimizer, scoring and geometry tools.
- **Throat loading:** the owner suspects the score does not weigh it enough. **Mostly right.** Today's score ignores loading on most horns. Turning the weight up does not fix that, because the number itself is aimed wrong. See [01](01_THROAT_LOADING.md).
- **Both topics are one plan.** The cabinet front changes what the horn mouth radiates into. So loading, pattern and the woofer handover should come from the same whole-speaker solve.

## What the owner said (their direction, not to be re-argued)

1. Get past "kit of parts". Lean into the Boundary Lab way of thinking, even without multiple-entry horns.
2. Imagine horn and cabinet made of the same material, continuous. The mouth surface blends into the outside of the cabinet.
3. Parts of the surface still need their own definitions, so each can be optimized and built correctly.
4. Optimize the geometry of the **entire speaker**, with splines.
5. It stays a **two-way**: one compression driver plus a 12 or 15-inch woofer.
6. Loading should count more. The owner said they are not fully sure of this and asked for proof either way.
7. First an exploratory plan: how we get there and what it should look like.

Standing rules that still apply: one constant angle per plane (H 75-85, V 45-55 degrees), size is a soft cost, no hard loading gate, H and V equally important.

## What we know, in one table

| Topic | Fact | Status |
|---|---|---|
| Boundary Lab, one surface | Joins several meshes into one outside surface ("stitch exterior meshes"). Example `Ath+Mesh_2WayIntegrated`: a waveguide stitched into a cabinet with a woofer | verified in its files |
| Boundary Lab, inside | Box air, cone and motor couple to the outside. The cone's front and back meshes need not match. A port mouth needs a matching, normally flat, opening | verified in its docs |
| Boundary Lab, missing | No optimizer, no spline handles, no shape gradients. No cone breakup, no vibrating panels | verified |
| HornFab today | Horn and box are two closed bodies with a gap. Box air is left out of its own solve. Placement checks assume a box | verified in code |
| Nearest thing we have | `wrap051`, lower horn lip wrapped round a 10-inch. **Best complete speaker so far** (2.03). A first hint that merging helps | measured, simulation |
| Its weak spot | Its parent horn has throat resistance .12 at 830 Hz, a wrapped sister .13. That is about 8 dB of driver output. The speaker score has no loading term | R measured, 8 dB calculated |
| Spline handles | 12 to 15 smooth handles, 27 to 41 solves per horn. FAV-013 went 2.92 to 0.76 | measured, simulation |
| Box air matters | Changes the woofer by up to 14 dB in a bare box | measured, simulation |
| Memory | About 11,000 surface points with box air fills the 8 GB card. 13,570 ran out | measured |
| Published work | One study optimized a cabinet's outside shape with a woofer: under 1 dB variation out to 70 degrees at 2-5 kHz, 98 variables, 4 to 6 days. No whole two-way found | paper read |

## What blending can and cannot do

| Can help | Cannot fix |
|---|---|
| Edge diffraction near crossover. A radius starts to work above about 1/8 wavelength: 54 mm at 800 Hz | Up/down lobing. That comes from driver spacing and crossover |
| Woofer and horn closer together, because no separate lip or gap is needed | Weak loading from a short or fast throat |
| Mouth size: the cabinet can act as the last part of the horn | Bad box volume or port tuning |

**Not proven anywhere we looked:** that a full blend beats a good large roundover. The plan must test that first.

Spacing, simple two-source sum at 800 Hz, equal levels in phase [calculated]:

| Layout | Centre spacing | Level 25 degrees up or down |
|---|---:|---:|
| Today's 10-inch study | 220 mm | -2.2 dB |
| 12-inch, 290 mm tall mouth, edge to edge | about 300 mm | -4.5 dB |
| 15-inch, same mouth | about 340 mm | -6.1 dB |

So merging mouth and woofer surround to win back spacing may be worth more than smooth looks. That is a hypothesis to test. **2026-12-29:** [calculated on solved speakers](../../evidence/vertical_null_2026-12-29/README.md): 180 to 190 mm with a 700 to 750 Hz crossover nearly removes the null, and today's square box stops at 210 to 220 mm with a 12-inch.

## Hard limits the plan must respect

- **One mesh cannot cover the full band on this card.** Estimate for a 500 x 950 x 420 mm half speaker, fine on horn and front, coarse behind: about 4,600 points at 4 kHz, 11,200 at 8 kHz, 24,500 at 12.7 kHz. Plan by bands, or top octave from the horn zone alone. [inferred]
- **Half models only.** Woofer below horn leaves left-right symmetry. HornFab has it. Boundary Lab's own box generator does not.
- **Boundary Lab's box generator makes rectangular boxes.** One surface needs our geometry.
- **No new solver or mesher.** AGENTS.md forbids it. Use the pinned mesher, Boundary Lab's import, or CAD.
- **Never edit installed Boundary Lab, HornLab or BEAT files.**
- **More than 60 solves in one search needs the owner.** One GPU job at a time.
- A Boundary Lab speaker score and a HornFab speaker score are not comparable.

## Doors already in the code (check, then choose)

| Door | Where | Gives | Gap |
|---|---|---|---|
| Horn with enclosure as one body | `mounting: {type: enclosure}`, `hornlab_search/config.py`, `design/families.py` | One closed horn and box today | No woofer. The mouth-to-front blend `aperture_blend_mm` was approved in December and never built |
| CAD to mesh | `tools/cad/`, `hornlab_search/mesh/step_build.py` | Named faces become solver zones | Only used for multicell horns |
| Point grids and handles | `hornlab_search/mesh/grid_build.py`, `record_handles_lip_v1` | Smooth edits of a finished horn, front edge included | Ends at the horn's lip |
| Stitching | Boundary Lab `stitch_exterior_meshes`, our [link](../../guides/BOUNDARY_LAB_LINK.md) | Horn and cabinet meshes welded | The seam needs matching edges |
| Whole-speaker solve and score | `hornlab_search/system/speaker_solve.py`, `system/boundarylab/speaker.py` | Outside pressure per driver, crossover, score | Expects horn plus box |

## Starting hypotheses (attack these)

1. Build the first shapes as **lofted sections**, about 10 to 30 variables. Tune the winner with **smooth handles over the whole surface**, the method that already works on horns.
2. Freeze the throat and horn zone first. Move only transition, woofer area and outer shell between about 300 Hz and 4 kHz, where the cabinet matters and meshes are small.
3. **First experiment, before any optimizer:** same horn, same drivers, four hand-made shapes. Sharp box, large roundover, full blend, blend with the woofer moved closer. If the blend does not win, say so and stop there.
4. Read loading from the whole-speaker solve. Report it in dB of output and cone travel.
5. Gradients (adjoint) stay out for now. Boundary Lab has none, and adding them is a solver project.

## Rules this may bend. Ask the owner, do not decide

| Rule in AGENTS.md | Why it may need an amendment |
|---|---|
| Freestanding horn placement (2026-12-14) | Written for a separate horn. One surface has no gap and no placement |
| Spacing first, 220 mm start (2026-12-15) | Written for a 10-inch at 900-1000 Hz. 12 or 15-inch needs a new start value |
| Throat-loading transition (2026-12-16) | Names a reflection-based score. Evidence now favours a driver-based one |

## What your plan must contain

- [ ] A plain picture of the end product: zones, what each may do, what is fixed, how they join.
- [ ] A zone table: job, frequency range, variables, score terms, build limits.
- [ ] **2 to 3 routes** to one surface, with cost, risk, and what would kill each. Recommend one.
- [ ] Cheap proofs first, on CPU: one watertight half body with named zones and a woofer, quality checked, and one known case reproduced.
- [ ] The four-shape test: shapes, bands, number of solves, and what result means go or stop.
- [ ] How the loading score is tested: options, replay, one matched pair, the owner's exchange rate.
- [ ] A small first GPU budget with stop rules.
- [ ] Which decisions the owner must make, in one short list with your pick.
- [ ] What you checked, what you assumed, and what this kickoff got wrong.

Keep it readable for a construction project manager and speaker builder: conclusion first, short, tables and steps. Label claims measured, calculated, inferred or unknown.

## Questions only the owner can answer

1. 12 or 15-inch first?
2. Crossover target. 700-900 Hz was the last one named.
3. How will it be built: printed, CNC plywood, or something else? Largest outer size?
4. How many degrees of beam wobble is 1 dB of crossover output worth?

Ask these once, together, and only where the answer changes the plan.

## Read in this order

1. [AGENTS.md](../../../AGENTS.md), then [ACTIVE_STATE](../../ACTIVE_STATE.md)
2. [01 Throat loading](01_THROAT_LOADING.md) and [02 One-surface research](02_ONE_SURFACE_RESEARCH.md), with all sources
3. [Spline ledger, L15 to L24](../../evidence/spline_handles_2026-12-26/LEDGER.md)
4. [Boundary Lab guide](../../guides/BOUNDARY_LAB_LINK.md) and [proof E28-E29](../../evidence/boundary_lab_integration_2026-12-25/README.md)
5. [December speaker results](../../evidence/reference_speaker_2026-12-14/QUEUE_REVIEW_2026-12-17.md)
6. [Governing plan, Rev 6.2](../../plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md). It already says whole loudspeaker first
7. [Throat-loading handoff](../THROAT_LOADING_SOFT_OBJECTIVE_SENIOR_HANDOFF_2026-12-16.md) and [throat resonances](../../research/THROAT_RESONANCE_2026-12-24.md)

## Open thread to carry along

The laptop session behind the spline handles could not be opened when this was written. Its record is the ledger. Its last open item: a woofer and cabinet solve for the new FAV-013 (`3c0f5201c601`). That horn has a strongly waisted throat and resistance .43 at 841 Hz. It could be the first horn in the four-shape test.
