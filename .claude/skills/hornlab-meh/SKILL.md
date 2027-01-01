---
name: hornlab-meh
description: Use for anything about multiple-entry horns (MEH, Synergy, Unity, co-entrant, shared aperture) and JW Sound designs (SAWMOD, Solana, JMOD, DH350 horn) - explaining, researching, modelling in Boundary Lab, placing ports, front chambers, what the back of the mids or woofers plays into (sealed, vented into the horn, vented outside, passive radiator, side bays), woofers beside a horn, rippled or knuckled horn walls, scaling one down. Forces an air map and an understanding check before any design, and keeps the two-wave (adjoint) explanation of ripples marked as a hypothesis until its tests pass. Not for an ordinary two-way with the woofer on the front of the box (hornlab-system-integration).
---

# Multiple-entry horns

**Status lives in `docs/ACTIVE_STATE.md`. On 2026-12-31: research and learning solves of existing horns are open, designing a new one is not. The owner picks the route first.**

A session once had the files and a working model and still delivered a coax in a box. The steps below exist because of that.

## 1. Read, in this order

1. `docs/handoffs/meh_research_2026-12-31/01_HIS_DESIGNS.md`: four JW Sound designs, where the front and back of every cone goes, measured holes.
2. `docs/handoffs/meh_method_2026-12-27/README.md`: SAWMOD space by space, rules, Boundary Lab terms and traps.
3. `docs/handoffs/meh_research_2026-12-31/README.md`: the open research assignment, the understanding check, the draft workflow.
4. Ripples or bulges in the wall: `02_RIPPLES_AND_TWO_WAVES.md` in the same folder.

Explaining one thing to the owner needs 1 and 2. Any modelling or design needs all four.

## 2. Air map before anything else

Write this table and show it to the owner. **No CAD, solve, name or picture of a new design before it is agreed.**

| Air space | Litres or size | Which side of which cone touches it | Every opening, and into what | Sealed, filter, vent, bay |
|---|---|---|---|---|

- Every cone appears **twice**: front and back.
- "Ported" alone is not an answer. Name the space and the hole.
- A compression driver is closed at its back. "Rear side of the drivers" means the cones.

## 3. Things that are not rules

| Do not say | Because |
|---|---|
| "Every back must be sealed" | Synergy patent: "generally preferred". JMOD vents the 12s into the horn corners, Solana vents outside, the DH350 horn uses passive radiators. Mids that share air with woofers do need their own closed back |
| "SAWMOD's woofers are in the horn" | They sit beside it. Cone side in a sealed 22 l box, magnet side into side bays that open beside the mouth |
| "Ports are 25 % (or 7 %) of the cone" | Four of his designs: 9 to 17 % (KH-069). A search range, not a law |
| "The crossover is 195 Hz" | That is JMOD's electrical filter. The acoustic crossover is 500 Hz |
| "The ripples come from the adjoint" | **Hypothesis of the owner, not tested.** Solana came from a genetic algorithm, SAWMOD from a formula. In both, the big bulges carry the ports |

## 4. Order of work

Job, air map, crossovers and entry distance from the highest down, mouth and angles, chamber and back volumes, fit, 1-inch past open holes, mids through the holes, woofers with their back path, all together, DSP, fine wall shape, finer mesh, print and measure. Table with tools and costs: the assignment, "Draft workflow".

- **DSP is free on a saved solve.** Give every shape its best DSP before comparing.
- **Drive each group separately**, then add complex pressure.
- **HornFab searches, Boundary Lab judges.** `hornlab_search/meh/` keeps chambers as circuits and needs flat walls. Side bays and knuckles exist only in Boundary Lab (`tools/cad/sawmod.py`).
- Never add a multiple-entry score to a ranking of ordinary two-ways.

## 5. The two waves (adjoint) on a multiple-entry horn

- **Supported:** for rigid walls, wave out times wave back shows what each spot does to the beam, steps up to 3 to 4 mm (KH-052, `docs/knowledge/ADJOINT_METHOD.md`).
- **Not tested:** that it works with open holes in the wall, that it tells where a hole hurts least, that it explains his ripples.
- Consider it, and run tests T0 to T3 of the hypothesis page before using it as an argument. Keep the ports in both waves, amplifiers at 0 V. Move only rigid wall.
- When a test passes or fails, change this section, the card and the hypothesis page in the same commit.

## 6. Before you claim anything

- Predict, commit the prediction, then solve. Explain every miss.
- Say which holes, chambers and drivers were in the model.
- Name what was pistons, what was real drivers, what was measured by him.
- No CAD, mesh or guide of his in this public repo. Numbers measured from his parts are fine.

With it: `hornlab-typology-research` for sources, `hornlab-acoustic-integrity` for numbers, `hornlab-gpu-job` on the owner's PC.
