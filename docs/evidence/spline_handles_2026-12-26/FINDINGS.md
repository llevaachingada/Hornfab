# Findings before the build (2026-12-26)

Labels: **M** measured in our data, **P** published, **I** inferred. Full text and locators: [research/](research/).

## What the Boundary Lab author said
- He does **not** use topology optimization for his ear-canal waveguide. It gave jagged shapes and was hard to control in a throat. He used lofted sections whose guide lines have handles, and the optimizer moves the handles. (Owner's transcript excerpt.)
- The talk: University of Salford webinar, John White, 25 Nov 2026, youtu.be/nOJUxqNPIAQ; Q&A youtu.be/KI4gmCmdKXo. No transcript could be opened, so handle count, optimizer and solve count are unknown.
- He builds the whole shape from lofts. We put handles on a finished horn. That is a related idea, not the same one.
- Boundary Lab ships no optimizer, loft editor, handles or shape gradients. Nothing to copy. (M, all 6 public branches searched)

## Words
- **Parametric:** a formula or handles with a few numbers. Superformula, R-OSSE and handles are all this.
- **Topology optimization:** material may appear anywhere. We do not do this and should not start.

## What we already had
- `canonical_record_v2` (`design/generators/record_body.py`) freezes any solved horn as a point grid. Zero edit is bit-identical. It has only vertical-timing and lip knobs. (M)
- `sculpted_rosse_dir_v2p_wall_v1` (G4) put 8 wall bumps on this same parent but searched 13 body knobs with them and stopped at 27 of 260 solves. No verdict. (M)
- Native FREEFORM is a spline-anchor horn, but it cannot hold this horn: no rolled lip, no pinched diagonal; misfit 8 mm rms. (M)

## The horn
| | parent `04d3561b8b20` | child `633722def7dc` (owner's example) |
|---|---|---|
| J v11 (8 kHz) | 1.989 | 1.953 |
| `home_w1_v1` (8 kHz) | 0.685 | 0.714 (worse) |
| Worst-plane wobble | 2.14 deg | 2.31 deg (worse) |
| H at 8 / 10 / 12.7 kHz | 73 / 55 / 48 deg | not solved |
| `home_w1_12k7_v1` | about 2.61 | not solved |

So we start from the parent. Its problem is above 8 kHz; below 8 kHz it is close to its limit.

## Small edits are predictable (M, no solver used)
From the 100 stored fold-study solves (5 horns, 8 kHz):
- 3 mm moves the beam width 1.1-1.5 deg rms. H and V edits add up within 5-7 % at 3 mm, 11-15 % at 6 mm.
- A model of the **complex pressure**, built from 3 solves, ranked the other 11-15 solves at Spearman 0.90-0.99. Wobble error about 0.1-0.15 deg to 6 mm.
- +3 and -3 mm are not mirror images: 15-28 % difference. 12 mm is outside the useful range.
- Never tested above 8 kHz before this lane.

Why it matters: a score is one number per solve, the pressure is thousands. A linear pressure model needs about one solve per handle. CMA needs about 25 solves per knob.

## Where a millimetre buys most (M)
- H throat wall, 14-50 mm from the driver: about 2 deg of H per mm at 5-8 kHz; inward widens.
- V wall 14-90 mm: about 1.6-2.1 deg of **H** per mm at 8-10 kHz. Opening V narrows H.
- Mid wall: 0.6-1.0 deg/mm at 2.5-4.5 kHz.
- Lip: no win found.

## Limits and noise
- 36 mm exit: a bare 36 mm piston is only 64 deg wide at 12.7 kHz (M, computed). No 36 mm horn here holds 75 deg there; the best is 72, and it depends on the source model. **Holding 80 deg to 12.7 kHz may need a 1-inch exit.** X08 (25.4 mm) already holds 75-79.
- Re-solve noise about 0. Mesh 0.12 deg or less. Frequency grid about 0.1 deg. Below **0.11 deg** a change is noise; claim a win at **0.25 deg** or more.
- Same horn, same solver, but wall 3 to 5 mm changes the solved body: always re-solve the host as control.

## Published practice (P)
- Smooth displacement on a finished baseline is standard in aerospace. Raw point moves give ragged shapes.
- Horn papers without gradients used 2-4 shape numbers. Placement mattered more than count.
- No opened paper shows local spline handles improving an already converged horn. This is our experiment.
- Optimizers exploit gaps between sampled frequencies. Always confirm on a denser grid.
- Trust-region linear models with Broyden updates: about 4-6 solves per variable on antennas. The step to horns is our inference.
