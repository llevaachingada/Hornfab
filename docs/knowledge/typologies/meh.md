# Multiple-entry horns (MEH)

**Principle:** several drivers feed one horn through separate openings, so all bands leave the same mouth as one source. The highest band enters at the throat, lower bands further out. Other names: Unity, Synergy, co-entrant, shared aperture.

**Status 2026-12-31:** research is open, a new design waits for the owner's pick of route. [Assignment](../../handoffs/meh_research_2026-12-31/README.md), skill `hornlab-meh`. No map row of its own in the code beyond HornFab's flat-wall builder.

## Read first

| Need | Page |
|---|---|
| Where the front and back of every cone goes, four JW Sound designs | [his designs](../../handoffs/meh_research_2026-12-31/01_HIS_DESIGNS.md) |
| SAWMOD space by space, Boundary Lab's words, traps | [method](../../handoffs/meh_method_2026-12-27/README.md) |
| Theory, 1-D study, drivers | [October dossier](../../research/typologies/MINI_MEH_RESEARCH_2026-10-29.md) |
| Port map, chamber and canal, proposal | [roadmap page](../../handoffs/shape_tuning_roadmap_2026-12-31/03_MULTIPLE_ENTRY.md) |
| Ripples and the two waves, hypothesis | [ripples](../../handoffs/meh_research_2026-12-31/02_RIPPLES_AND_TWO_WAVES.md) |

## Limits that fight each other

| Limit | Start value | Fights with |
|---|---|---|
| Entry hole near a quarter wave of its crossover, counted to the diaphragm | 1000 Hz 86 mm, 1200 71, 1600 54 | Damage to the treble, which is worst close to the throat |
| Cone hands over below its own reflection notch | Measure to the diaphragm | Crossover the 1-inch can stand |
| Horn section at the entry no larger than a circle one wave round | 500 Hz 375 cm2, 1000 Hz 94 | Wide angles |
| Front chamber + hole filters above the crossover | Corner 1 to 1.3 x the crossover | Cone clearance, air speed in the hole |
| Hole area | 9 to 17 % of the cone in four built designs ([KH-069](../claims/KH-069_four_meh_builds_hole_area_and_back_path.md)) | Chuffing against treble damage |
| Mouth size sets the lowest controlled note | Estimate for plain cones only, no universal law | Box size. Way out: cones beside the horn, spaced to cancel sideways (SAWMOD) |

## The back of the cones: choose, do not assume

| Way | Built example | Price |
|---|---|---|
| Sealed, one box per band | SAWMOD and CoSyne mids | Volume |
| Shared box, vent outside | Solana 2.0, rear port | Free air behind it |
| Shared box, vents into the horn | JMOD 2.0, four corner vents, 70 Hz | More holes in the horn |
| Passive radiators | DH350 horn | Distortion, not in Boundary Lab |
| Cone reversed, magnet side into a side bay | SAWMOD woofers | Wide box, tuning by slots |

Mids that share air with woofers need their own closed back.

## Wrong assumptions that cost us time

- A horn solved from the throat alone says nothing about mids or woofers.
- SAWMOD's woofers are not in the horn.
- An electrical filter setting is not the crossover.
- "His ripples come from the adjoint" is **not shown**. In Solana and SAWMOD the large bulges carry the ports toward the centre, which is a simpler reason.
- No universal Keele or constant-directivity target is implied. Size does not remove low-frequency limits.

**Judge the whole coupled system:** each group alone and summed, H and V, through both crossovers, holes in the model.

**Sources:** [SAWMOD Rev 1.03](../../research/typologies/SAWMOD_REV103_2026-12-27.md), [Solana 2.0](../../research/typologies/SOLANA_WAVEGUIDE_2026-11-01.md), [older SAWMOD study, guessed sizes](../../research/typologies/SAWMOD_CONTROL_WAVEGUIDE_2026-11-01.md), [all sources read](../../handoffs/meh_research_2026-12-31/03_SOURCES.md). HornFab code: [`docs/meh/`](../../meh/README.md).
