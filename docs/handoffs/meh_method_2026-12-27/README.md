# How SAWMOD, multiple-entry horns and Boundary Lab work: read before designing one

> **2026-12-31: corrected and continued.** The next job is the [research assignment](../meh_research_2026-12-31/README.md). Rule 6 below was too strict, and this page said nothing about vents that open into the horn, which is how JW Sound's JMOD uses the back of its 12-inch woofers: [his designs, one by one](../meh_research_2026-12-31/01_HIS_DESIGNS.md).

2026-12-27. **Status: LIVE, knowledge handoff. No solve or design is authorized here.** Parent integrator: the session that owns the pull
request for `claude/busy-keller-e915ln`. Written after a session got this wrong (see [section 7](#7-what-went-wrong-last-time)).

Labels: **[his]** John White's guide, CAD or whitepaper. **[file]** read from the project file or measured on the mesh. **[solved]** our own simulation,
not a measurement. **[dossier]** from the [mini-MEH dossier](../../research/typologies/MINI_MEH_RESEARCH_2026-10-29.md), with its own labels there. **[calc]** arithmetic. **[inferred]** reasoning.

## 0. The five things to get right

1. **A speaker like this is several connected air spaces, not a box with drivers on it.** Name every space, what opens into it, and which side of which cone it touches, before drawing anything.
2. **In SAWMOD only the two mids enter the horn wall.** The 1-inch driver feeds the throat. The woofers never enter the horn.
3. **SAWMOD is a two-way multiple-entry horn (mid + high) with slot-loaded woofers beside the mouth.** "Ported" means two different things in it. Neither is bass reflex.
4. **Scaling is a throat problem.** Everything shrinks except the 1-inch driver or dome.
5. **A horn driven only from the throat says nothing about the mids.** If the ports are not in the model, there is no multiple-entry result.

## 1. SAWMOD Rev 1.03, space by space

```
 seen from above, right half (left half is a mirror image)

            LISTENER
  ----------------------------------------------- front
   HORN MOUTH  \   | baffle |                  |
               /   |        |   SIDE BAY       =  side slot 40 x 100
      mid port >   |        |   open front     |
   MID ))  -> /    | SEALED ( cone   magnet    =  side slot 130 x 40
             /     | 22 l   (  10"   in bay    |
   1" driver throat| shared |                  |
  -----------------------------------====------- rear
                                   rear slot 40 x 130
```

| Air space | Size | What touches it | How it opens | Type |
|---|---|---|---|---|
| **Horn** | mouth 362 x 218 mm, 115.5 mm long, 25.4 mm throat [his] | 1-inch driver at the throat, two mid ports in the left and right walls | Mouth | Horn |
| **Mid front chamber + port**, one per mid | about 106 cm3, opening about 15 cm2 [file, split at our horn wall] | Front of a 5-inch cone | Into the horn wall | Small chamber + hole = acoustic low-pass |
| **Mid rear chamber** | 0.34 l each [file] | Back of the 5-inch cone | Nowhere. Closed-back driver | Sealed |
| **Shared woofer chamber** | 22 l net [his] | **Cone side** of both 10s, and the outside of the horn module | Nowhere | Sealed |
| **Side bay**, one per woofer | 123 x 267 mm, about 7.8 l net [file] | **Magnet side** of one 10 | Front, 328 cm2, beside the mouth. Two side slots, 90 cm2. One rear slot, 51 cm2 | Slot loading |

Drivers: 2 x 10 in, 2 x 5 in, 1 x 1 in. Crossovers 100, 350, 1600 Hz. Box 664 x 291 x 299 mm [his, CAD]. Picture of the solved model:
[geometry.png](../../evidence/sawmod_rev103_2026-12-27/geometry.png) (green sealed, yellow side bay, blue throat, orange mid chambers).

**Why the woofers are turned around** [his]: the magnets cool in free air, and the horn module can use the space in the sealed chamber. Mids with their
own closed backs are what makes that possible, otherwise the woofers would push the mid cones.

### What the parts do together

| Band | What plays | What sets the result |
|---|---|---|
| 100 to 350 Hz | Two 10s, out of the bays | **Spacing**: the openings are 517 mm apart, half a wave at 332 Hz [calc], so the sides cancel and the horizontal pattern holds lower than the horn could. **Bay tuning**: sealing the side and rear slots, front left open, raised the woofers' on-axis level at 250 Hz from 83.9 to 97.1 dB [solved]. With all open, the front opening gives 83.7 dB on axis at 250 Hz, the side slots 73.5 and the rear slot 72.0, each with its own phase [solved] |
| About 350 Hz | Woofers and mids | They must arrive in phase. Boundary Lab's example polarity cancels here in the Rev 1.03 box (153 to 172 degrees apart) and is reversed in ours [solved]. He measured a side null that appears only when **both** play and says it is not fully explained [his] |
| 350 to 1600 Hz | Mids through the ports, on the horn | Horn walls set the pattern. Chamber + port roll off the top and filter cone distortion |
| About 1600 Hz | Mids and the 1-inch | Port centre 53.5 mm from the throat plane [his], a quarter wave at 1600 Hz [calc] |
| Above 1600 Hz | The 1-inch, past two open holes | The ports narrow the pattern. The horn shape is widened at 3 to 7 kHz to make up for it [his] |

**The "knuckles"** are inward bulges of the left and right walls where the ports sit. They bring the ports close to the centre line without squeezing the whole
cross-section. A plain cone of the same coverage puts the ports further apart [his]. In Ath terms: a superformula guiding curve 55 mm wide at half the length.

**Do not confuse it with** a classic three-way Synergy horn, where the woofers also enter through the horn walls near the mouth.

## 2. How multiple-entry horns work in general

One horn, several drivers entering at different depths, so all bands leave the same mouth as one source. The highest band enters at the throat, lower bands further out.

| # | Rule | Why | Number to use |
|---|---|---|---|
| 1 | **Entry within about a quarter wave of the driver above it, at the crossover** | Closer than that, they add as one source | 1000 Hz 86 mm, 1200 71, 1600 54, 2000 43 [calc] |
| 2 | **The mid must hand over below its own reflection notch** | Its sound also runs back to the closed throat and returns out of phase | The simple c / 4d rule is on the safe side in a cone. **Measure d to the diaphragm, not to the driver flange**: a 35 mm duct in the driver pulls the notch down to about 1.6 to 1.9 kHz [dossier] |
| 3 | **Ports are holes in the treble horn** | Port + chamber act as a side branch and cut a notch in the 1-inch driver | Notch near 1.15 to 1.4 x the port corner. Entries very close to the throat make it deeper: -18 dB at 20 mm, -9 dB at 50 mm in the 1-D study [dossier] |
| 4 | **Chamber + port = low-pass** | Trapped air is the spring, port air is the mass | `f = c/2pi * sqrt(S / (V * L_eff))`. Aim near the crossover. Small chamber good, but watch cone clearance and port air speed |
| 5 | **Port area is a trade, not a rule** | Bigger: less noise and compression. Smaller: less damage to the treble | Search 0.07 to 0.25 x cone area [dossier]. Four JW Sound designs: 0.09 to 0.17 [measured 2026-12-31] |
| 6 | **Seal the back of a cone that shares air with a lower band.** Corrected 2026-12-31 | Otherwise the lower band pushes it. The patent only calls sealed backs "generally preferred" | Mids: own closed back. The lowest cones on the horn may be sealed, vented into the horn (JMOD), vented outside (Solana) or on passive radiators (DH350 horn) |
| 7 | **Mouth size sets the lowest controlled frequency** | A small mouth cannot aim long waves | 300 mm at 90 degrees: about 940 Hz [dossier, Keele estimate, conical horns only] |
| 8 | **Delay and polarity are part of the design** | Entries sit at different depths | Find them from complex pressure, never from level curves alone |
| 9 | **Mids cannot make real bass** | Cone area x stroke | High-pass them. Separate sub or woofers |

Rules 1, 3 and 4 fight each other. That conflict is the whole design job, and it is settled at the throat, first.

## 3. How Boundary Lab describes such a speaker

It solves the inside air (FEM, tetrahedra) and the outside air (BEM, surface triangles) **as one system**, with real drivers in it. Its own words for the parts:

| Boundary Lab | Means | In SAWMOD |
|---|---|---|
| **Region** | One air space | `exterior`, `Waveguide Throat` (includes both mid front chambers and ports), `Side Slot`, `SealedMainChamber` |
| **Boundary** | A surface of one region: `rigid`, `moving` or `interface` | Walls, cones, openings |
| **Interface** | An **opening** joining an inside region to the outside. Not a wall, not a driver | Four: throat to horn mouth part, bay front, side slots, rear slot |
| **Component** | A driver. May move surfaces in **two** regions | `10RS430` moves `LF` in the bay **and** `LF` in the sealed chamber |
| **Excitation port** | One drive input, 2.83 V | One per driver type |
| **Channel** | Filter, delay, level, polarity | Applied **after** the solve, so changing it needs no new solve |

```mermaid
flowchart LR
  HF[1-inch driver] --> T[Throat air + mid chambers and ports]
  MF[Two 5-inch mids<br/>sealed 0.34 l backs, lumped] --> T
  T -- interface --> X[Outside air + outer horn]
  LF[Two 10-inch woofers] -- cone side --> S[Sealed 22 l]
  LF -- magnet side --> B[Side bays]
  B -- front opening --> X
  B -- side slots --> X
  B -- rear slot --> X
```

**This is the point of the tool.** The bay changes how the woofer moves, the port changes the treble, the sealed air loads both 10s. Flat pistons on a plain box throw all of that away.
Use pistons only for a question about box shape, and say so.

### Rules that cost time if missed

- **Openings must match triangle for triangle** on both sides. *Build/Identify Interfaces* or `blab conform-interface` does it. The FEM side wins.
- **Air volumes must be Gmsh 4.1 text** for the solver, although validation accepts others [found 2026-12-27].
- **Two chambers sharing a cone must be cut together** in CAD, or the cone surfaces drift apart [found 2026-12-27].
- **Never count a rear chamber twice**: either meshed, or `lumped_sealed_rear_chamber`, not both.
- **Moving mass is `mmd_kg`** (no air). Datasheet Mms is refused: `Mmd = Mms - 2 * (8/3) * rho * a^3`, a = cone radius.
- **Mesh**: about 8 elements per wave gives 5 % error in cavity frequencies, 17 gives 1 %. At 8 per wave: 27 mm at 1600 Hz, 5 mm at 8 kHz [calc]. Fine in the throat, coarse in the bay.
- **Quarter model** (`xy`) only if shape and drive mirror in both directions. A wall, a tilted hang or one odd slot breaks it.
- **Sign convention**: Boundary Lab uses `exp(+i w t)`, HornFab's horn solver `exp(-i w t)`. Convert once at the border.
- **Not modelled**: passive radiators, passive crossovers, cone breakup, port noise, compression, panel vibration. Loss is one number per air space (0.02 in SAWMOD), so peak heights from narrow slots are rough.

### Commands

```
.venv\Scripts\python.exe tools\cad\sawmod.py all        # his files + the Rev 1.03 project, in third_party\ (never commit)
blab project validate P.blab.json --request r.json --backend beat_cpu --json
blab project solve    P.blab.json --request r.json --backend beat_cpu --output NEW_DIR
blab results inspect  NEW_DIR
blab results query    NEW_DIR acoustic:pressure:horizontal-polar --response channel:MF --view spl
blab results report   NEW_DIR interface-radiation       # how much leaves each opening
```

`r.json` = `{"schema_version": 1, "frequencies_hz": [250, 350, 1600]}`. The Rev 1.03 model takes about 40 s per frequency on 4 processor cores. Add `"retain": ["fem_nodal_pressure"]` to look inside the chambers.
Check `validate --json` for regions, interfaces and drivers **before** every solve. On the owner's PC follow the GPU rules in [AGENTS.md](../../../AGENTS.md).

## 4. The method, in order

| Step | Do | Go on when |
|---|---|---|
| **1. Air map** | Fill in the section 1 table for the new design, and show it to the owner | Every cone side has a named space, every opening a target. Owner agrees it is the right kind of speaker |
| **2. Numbers** | Quarter-wave distances to the diaphragm, port corner, sealed box resonance, mouth size, stroke. Reuse the [1-D scripts](../../research/typologies/mini_meh_2026-10-29/calc/) | Crossover sits below the reflection notch and near the port corner |
| **3. Fit** | Real driver outlines, magnets, terminals, ports, wall thickness in CAD | Nothing touches. Port distance still holds |
| **4. Throat only** | Horn + ports + mid chambers. Drive the 1-inch and the mids **separately** | Treble notch, mid notch and both patterns known. **Fix the throat here**, do not hide it in EQ |
| **5. Woofers only** | Sealed chamber + bays + slots. Test slots open and closed | On-axis peak and side level known |
| **6. Whole speaker** | All regions coupled. One driver group at a time, then summed | Groups add at both crossovers, H and V, not just on axis |
| **7. Crossover** | Delay, polarity, filters on the saved solve | No hole at the crossovers on axis or at 30 and 60 degrees |
| **8. Check the model** | Finer mesh at 3 or 4 key frequencies. Compare with a published measurement | Changes are small against what you claim |
| **9. Room or wall** | Only now add a wall, a stand, a listening position | The free-standing speaker is understood |

Step 0 for a new model builder: rebuild the unchanged SAWMOD with `sawmod.py`, repeat three frequencies of the
[evidence table](../../evidence/sawmod_rev103_2026-12-27/README.md), then change **one** thing.

**HornFab's own route.** `hornlab_search/meh/` and [`docs/meh/`](../../meh/README.md) solve the horn with flush driven patches at the ports and add chambers and drivers as circuits.
Fast, good for searching, two solved examples in [`meh_2026-11-01`](../../evidence/meh_2026-11-01/README.md). It needs flat walls: it cannot put a port on a SAWMOD knuckle, and it has no slot-loaded bay.
**New MEH work was paused by the owner on 2026-11-12. Since 2026-12-31 research is open, design is not.** Ask before starting a search or a solve campaign.

## 5. Making it smaller: what the owner asked for

Request: SAWMOD idea, 6-inch drivers, a dome **or** a 1-inch compression driver under $200, separate sub, home use, light enough to hang on a wall.

**Straight 65 % scale** (10 in to 6.5 in) [calc]:

| | Rev 1.03 | 65 % | Works? |
|---|---|---|---|
| Box | 664 x 291 x 299 mm | 432 x 189 x 194 | **No.** A 187 mm wide 6.5-inch frame does not fit the 165 mm left inside 12 mm panels. Height and depth must grow to about 215 or more |
| Horn mouth | 362 x 218 | 235 x 142 | Yes, pattern control moves up |
| Throat | 25.4 mm | 16.5 mm | **No.** Neither a dome nor a 1-inch driver fits |
| Port to throat | 53.5 mm | 35 mm | Open question with a full-size throat |
| Mids | 5 in | about 3.25 in | Plausible, driver not chosen |
| Crossovers | 350 / 1600 Hz | about 540 / 2460 | Goes with the smaller mids and spacing |
| Sealed air | 22 l | 6 l | Two B&C 6NDL38 in 6 l: about 132 Hz, Q 0.76. Sub near 120 Hz |

**Three honest routes.** Compare them with the owner before any CAD:

| Route | What it is | For | Against |
|---|---|---|---|
| **A. True small SAWMOD** | Three-way: new throat, small ported mids, 6.5s in bays | Keeps his whole idea | Hardest throat, five drivers, three amp channels |
| **B. Two-way MEH** | The 6.5s **are** the ported mids, 1-inch at the throat, sub below | Fewest parts. **JW Sound already built and measured one**: 2 x 6NDL38 + 1-inch B&C DH350, 470 x 260 x 200 mm, 6.75 kg, crossover 1.0 to 1.2 kHz, 106 dB [dossier, [his page](https://www.jwsound.live/designs/dh350based-multiple-entry-horn)] | No bays, no woofer side cancelling, so it is **not** a SAWMOD. His has passive radiators, which Boundary Lab cannot model; with a sub they may not be needed [inferred]. A dome that low is risky, though one published Synergy build crosses a 1-inch dome type at 1.3 kHz [dossier] |
| **C. His module, 6.5s in the bays** | Unchanged printed horn and mids, smaller bays | Throat already proven | Box stays about 600 mm wide |

**Recommendation [inferred]:** start from **B** as the measured baseline, because it is closest to the request (6-inch drivers, a 1-inch, a sub). Do the throat study (step 4) for **A** before promising it.
For a dome, check resonance, diaphragm size and depth first: the quarter-wave distance counts from the dome, and it needs a wider entry than 25 mm.

**On a wall** the rear slot is blocked and the bay mouths sit a full box depth off the wall, so the bays must be solved again. Unknown today. Nobody has modelled bays on a wall here.

## 6. Stop signs

Stop and re-read section 1 if you are about to:

- [ ] Put a woofer on an outside face and call it SAWMOD.
- [ ] Say "ported" without naming which space opens into which.
- [ ] Quote a 350 to 1600 Hz pattern from a model driven at the throat.
- [ ] Swap the horn for a coax because the throat got difficult.
- [ ] Solve with ideal pistons and leave that out of the answer.
- [ ] Optimize for a wall or a room before the speaker works by itself.
- [ ] Rank a horn alone and call it a speaker score.
- [ ] Commit any of John White's CAD, guide or meshes. Personal use only, this repo is public.

## 7. What went wrong last time

A session was asked for the small version above. The throat did not scale, so it dropped the horn, moved the 6.5s to the top and bottom faces, tested flat pistons on a plain box against a wall, and called that SAWMOD's woofer placement. One version drove the horn from the throat across the mid band and did not say the ports were missing. It also had the DH350 design in this repo's dossier and did not bring it up.

**Discard its numbers as evidence about SAWMOD**: room swing 4.4 and 4.8 dB, beam 95 to 127 and 87 to 122 degrees, and the 3D concept "Picture-rail speaker". They were given in chat only, none are in this repo.
Rev 1.03 itself, its model and its evidence folder are not affected.

## 8. Where things are

| Need | Go to |
|---|---|
| Current SAWMOD, sizes, sources | [dossier](../../research/typologies/SAWMOD_REV103_2026-12-27.md) |
| What we solved, and its limits | [evidence](../../evidence/sawmod_rev103_2026-12-27/README.md) |
| Get it on the PC | [plan and PC steps](../sawmod_2026-12-27/README.md) |
| Build code, a worked example of cutting chambers | `tools/cad/sawmod.py` |
| His theory | [whitepaper text](../../research/typologies/sawmod_2026-11-01/SAWMOD_Whitepaper_layout.txt), sections 3 and 5 |
| MEH theory, patents, sizing, 1-D study | [mini-MEH dossier](../../research/typologies/MINI_MEH_RESEARCH_2026-10-29.md), sections 4 to 9 |
| HornFab MEH contracts and code | [`docs/meh/`](../../meh/README.md), `hornlab_search/meh/`, `tools/cad/meh.py` |
| Boundary Lab from HornFab | [link guide](../../guides/BOUNDARY_LAB_LINK.md) |
| Boundary Lab's own rules | In [its repo](https://github.com/JWSound/boundary-lab/tree/5033c9d7c7e3ce043c4af630a890a633dd7b162e/docs): `Physical System Model.md`, `Coupled Solver.md`, `advanced/cli-workflow.md` |

## 9. Open

1. **Owner**: route A, B or C? Research restarted on 2026-12-31, design waits for this answer.
2. Can a 25 mm or larger entry and two ports live within about 35 mm (route A)? Not studied.
3. The side null with woofers and mids together: not explained by him, not studied here.
4. ~~His DH350 page was last read 2026-10-29.~~ Read again 2026-12-31: printable horn and DSP file are public, no terms stated, faults listed ([his designs](../meh_research_2026-12-31/01_HIS_DESIGNS.md#dh350-horn-the-small-one-with-its-faults-listed)).
5. No mesh refinement study of the Rev 1.03 model yet, and no levels or EQ set.

Publication: this file, its register and index lines, the MEH card and both log entries go in one commit on `claude/busy-keller-e915ln`. Push, check the remote SHA, no dirty files left.
