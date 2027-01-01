# 02 Why the ripples? The owner's two-wave idea, as something to test

2026-12-31. **Status: HYPOTHESIS. Nothing here has been solved.** Part of the [research assignment](README.md).

> Owner, lightly cleaned up: on Solana, "the adjoint shape optimization stuff we worked on recently, where you send a wave out from the horn and one back and then map that to the pressure map to the walls of the horn, is a huge way of understanding the ripple kind of geometry of the SAWMOD and Solana designs. I don't want to treat that as fact, but I also want other agents to understand and consider that and potentially verify and harden it, and integrate it into skills."

**Say it like this until the tests are done:** "The two-wave map *may* explain the ripples." Not "the ripples come from the adjoint". He did not use our method: Solana came from a genetic algorithm, SAWMOD from a formula tuned by hand.

## What the walls really look like

![Sections of both horns behind the ports](figures/ripple_sections.png)

- **Solana 2.0:** at 60 mm from the throat the wall is 37 mm from the axis on the diagonals, 51 mm on the flats and about 60 mm in between [measured]. **The four ports sit on the four diagonal bulges.**
- **SAWMOD:** two bulges, left and right, one mid port on each.
- So in both horns the big bulge is where the port is. That alone already has a plain explanation, see below.

## The idea in plain words

1. **Wave out:** the compression driver plays. Note the pressure on the wall, `p`.
2. **Wave back:** a listener's wave travels into the horn. Note the pressure on the wall, `q`.
3. **Both together** say, for every spot, what a small push of the wall does to the beam. Neither alone does. Method, proof and limits: [ADJOINT_METHOD](../../knowledge/ADJOINT_METHOD.md), [KH-052](../../knowledge/claims/KH-052_wall_sensitivity_from_two_wall_pressures.md).
4. A hole in the wall damages the beam in a certain pattern. If a wall push can produce the opposite change, the map shows where. **A ripple could be that push.**
5. The same two waves should also show where a hole hurts least: the [port map](../shape_tuning_roadmap_2026-12-31/03_MULTIPLE_ENTRY.md#the-port-map). Also not tested yet.

## What we know, for and against

| Fact | Points to |
|---|---|
| He says the knuckles widen 3 to 7 kHz to make up for narrowing by the ports [his paper] | For |
| Solana's algorithm aimed at the beam "while intentionally minimizing harmful diffraction from the bandpass ports" [his page] | For |
| Our solve of the SAWMOD horn **without** ports is 106 to 114 degrees wide at 3.8 to 6.2 kHz. The whole speaker **with** ports: 104 at 4, 97 at 6.3 kHz [[evidence](../../evidence/sawmod_rev103_2026-12-27/README.md)] | For, weakly: two solvers, two mountings |
| He also says the knuckles are there to **bring the ports closer to the centre** [his paper] | **Against, or at least a simpler reason** |
| Solana's shape comes from a formula set to eight lobes [`athscript.cfg`]. The algorithm tuned its numbers. Whether it was free to change the eight is not stated | Against reading too much into the small ripples |
| Our own free wall grew 4 to 6 shallow dips on a horn with **no ports at all** [[findings](../../evidence/field_first_2026-12-29/FINDINGS.md)] | Ripples alone prove nothing about ports |
| His own comparison with and without knuckles has **no ports in it** and calls the two "largely similar" [his paper] | The key comparison is unpublished. We can do it |

## Four explanations that compete

| | Explanation | What you would see |
|---|---|---|
| **A** | **Reach.** The bulge only carries the port toward the centre | Ports open or closed, the bulge does not help the treble. It may even cost some |
| **B** | **Repair.** The ripple undoes what the holes do to the beam. This is the owner's idea | Ripple helps with ports open, and clearly less with ports closed |
| **C** | **Beam tuning.** The ripple helps any square-mouthed horn | Helps the same, ports open or closed |
| **D** | **Leftover.** The formula or the algorithm left it there | Changing it does little |

They can all be partly true: A for the big bulges, B or C for the small ones.

## The tests, cheapest first

Start with **SAWMOD**: our version matches his part to 0.36 mm. **Not** with our old `solana_osse` file, its mouth is 450 mm instead of 353. For Solana use sections measured from his printable part, in a local folder.

| # | Test | Cost | Verdict |
|---|---|---|---|
| **T0** | **Four solves.** Plain horn and SAWMOD horn, each with ports closed and ports open. Same throat, length and mouth. Open ports: real chambers, mids wired to an amplifier at 0 V. 1 to 10 kHz, H, V and 45 degrees | 4 solves | **B** if open ports narrow the plain horn at 3 to 7 kHz and the SAWMOD wall wins back at least half, and wins clearly less with ports closed. Otherwise A, C or D |
| **T1** | **Is the map right with holes in the wall?** Make the map with ports in both waves. Push one smooth patch 0.5 mm, solve, compare | 2 to 3 | Within 5 % up to 8 kHz. Else stop here and fix |
| **T2** | **Does the ripple point where the map points?** Take the step from plain to SAWMOD wall, shrink it to 1 mm, ask the map what it does to the beam. Compare with 200 random ripples of the same size and smoothness, and with the real one turned by half a lobe | 0, uses T1 | The real one beats 95 % of the random ones with ports open |
| **T3** | **Does it grow by itself?** Start from the plain horn, follow the map in steps of 3 mm or less, same shape rules, once with ports open, once closed, from three starts | 15 to 30 | Strong support for B if bulges or folds appear at the ports only when they are open |
| **T4** | Repeat T0 and T2 with Solana's wall | 4 to 6 | Same rule |

**Write the verdict rule down before solving.** Set the target to his pattern, 100 x 70, not our 80 x 50.

### Traps

- **Our formula is for rigid walls.** A port is not rigid. Keep the ports in both solves, and only move the rigid wall around them. Moving the edge of a hole needs its own check.
- **The map is good for 3 to 4 mm** (less near the driver at the top). The SAWMOD bulge is tens of millimetres. So T2 tests the direction only, never the whole step.
- Mesh error can look like a 2 degree gain. Repeat the winner on a finer mesh.
- A ripple also moves loading, print quality and sound between 1 and 3 kHz. Report what gets worse.

## If it holds, if it fails

| Result | Then |
|---|---|
| T0 to T3 support B | Write a `KH` claim with its limits. Add to the `hornlab-meh` skill: "place the ports, then let the two waves shape the wall around them". It becomes step 11 of the [workflow](README.md#draft-workflow-check-it-improve-it) |
| A wins | Bulges are a placement tool. Say so in the card, and use the map only for fine tuning |
| C wins | Useful for all our horns, not only these. Put it in ADJOINT_METHOD |
| D wins, or T1 fails | Record it as a settled negative, so nobody tries again |

**True either way:** the two-wave map is a good tool for tuning the rigid wall of a multiple-entry horn once the ports are in the model. That does not depend on why *his* horns look as they do.
