# 01 How John White's multiple-entry horns work, design by design

2026-12-31. Facts for the [research assignment](README.md). Labels: **[his]** his plans, guide, paper or page. **[measured]** taken from his printable parts or CAD with [this script](scripts/measure_parts.py), [output](measured.txt). His files are not committed. **[picture]** read from a picture on his site. **[calc]** arithmetic. **[inferred]** reasoning.
Starting point, not the end: the next agent checks these and adds designs by others.

## The part everybody misses: where the back of the cone goes

![Six ways to use the back of a cone](figures/back_of_the_cone.png)

**"Ported" can mean four different things. Always name the space and the hole.**

| Word people use | What it really is | Example |
|---|---|---|
| Bandpass port, tap, entry | Cone **front** -> small chamber -> hole in the horn wall near the throat | All of them |
| Reflex port into the horn | Cone **back** -> box -> hole in the horn wall further out | JMOD |
| Reflex port outside | Cone **back** -> box -> hole in the cabinet | Solana |
| Slot or bay | Cone side that faces an open-ended space beside the horn | SAWMOD woofers |

A compression driver is different: its back is closed by its own cover. Nothing of it is ported in any design read so far. When the owner says "the rear side of the drivers", read it as **the cones**.

## Side by side

| | **DH350 horn** | **JMOD 2.0** | **Solana 2.0** | **SAWMOD 1.03** |
|---|---|---|---|---|
| Ways | 2 | 3, mid and high are one coaxial driver | 2 | 3 |
| Throat | 1-inch B&C DH350 | 1.4-inch coaxial B&C DCX464 | 1-inch B&C DH450 | 1-inch |
| Cones on the horn | 2 x 6.5 | 2 x 12 | 4 x 6.5 | 2 x 5 |
| Cones beside the horn | none | none | none | **2 x 10** |
| Crossovers, acoustic [his] | 1000 to 1200 Hz | 500 and 4000 Hz | 1200 Hz | 350 and 1600 Hz |
| Entry holes | 2 funnels per cone, in the corners | 2 teardrop slots per cone, in the corners | 1 per cone, on a diagonal bulge | 1 per cone, on a side bulge |
| Hole area per cone [measured] | 22 cm2, **17 %** of the cone | 75 cm2, **14 %** | 12 cm2, **9 %** | about 15 cm2, **15 %** |
| Hole centre from the throat plane [measured] | about 75 mm | 121 mm | about 83 mm | 53.5 mm [his] |
| Quarter wave at the crossover [calc] | 71 to 86 mm | 172 mm | 71 mm | 54 mm |
| Front chamber | Left open for "cone filler" [his] | Cone recess milled in the back of the wall [his] | 53 cm3, by the part's file name | about 106 cm3 [measured] |
| **Back of the cones** | Shared closed box, about 15 l, two passive radiators [his] | Shared box, tuned to 70 Hz, **four vents in the horn corners** [his, measured] | Shared box, about 25 l, tuned to 70 Hz, **one port in the rear panel**, also the handle [his] | Mids: own 0.34 l, sealed. Woofers: see below |
| Pattern [his] | 75 x 60, narrower than planned | 90 x 60, held to 320 / 500 Hz | 90 x 90 | 100 x 70, H to about 300 Hz |
| Box | 470 x 260 x 200 mm | 750 x 470 x 420 mm | 410 x 410 x 340 mm | 664 x 291 x 299 mm |
| Sub needed from | 60 Hz, 80 for level | 80 Hz | 100 Hz | 100 Hz |
| How the shape was found [his] | Ath, then Hornresp | AKABAK and Ath | Genetic algorithm, 4,400 shapes | Ath by hand, AKABAK to check |

**What repeats [inferred from four designs]:**
1. Holes are 9 to 17 % of cone area. Forum rules say 7 %, 12 % and 25 %. His own built ones sit in the middle.
2. Hole centre sits near a quarter wave of the crossover: 0.25 of a wave for SAWMOD, 0.22 to 0.26 for the DH350 horn, 0.29 for Solana. JMOD is the odd one at 0.18. Its mid diaphragm sits deep inside the driver, which may be the missing length. Not checked.
3. Holes go where the treble notices them least: corners, or bulges that reach toward the centre.
4. No two of them treat the back of the cones the same way. **It is a design choice, not a rule.** The Synergy patent calls separate sealed backs "generally preferred" and the Unity patent does not mention the back at all.

## JMOD: both sides of the woofer use the horn

- Front: two slots, 77 to 157 mm from the driver exit, 37.6 cm2 each [measured].
- Back: one box for both 12s, no divider in the CAD. Four corner vents, 177 to 245 mm from the driver exit, 21 cm2 each, 84 cm2 together [measured]. The vents keep the same cross-section from inside to outside [his].
- He says both kinds of hole were shaped "to reduce interruptions to the compression driver wavefront" [his].
- **Worked check [calc]:** box air about 84 to 88 l from the CAD, vents 84 cm2, air plug 56 to 84 mm long with its ends. That gives **59 to 72 Hz. He publishes 70.** So simple sums are good enough to start a vented multiple-entry box.
- A 195 Hz electrical filter gives the 500 Hz acoustic crossover [his]. Chamber and horn do the rest. **Never copy an electrical setting and call it the crossover.**
- This is a built, measured horn with 12-inch cones crossed at 500 Hz.

## Solana: small box, vent outside, ripples

- He calls it "effectively a 6th order bandpass": front chamber and hole on one side, tuned box on the other [his].
- Lengthen the port for 50 Hz and it plays lower, at lower level [his].
- 2.0 was redesigned for better pattern and "less chuffing" at the entry holes [his]. So air speed in the holes was a real problem.
- The wall has eight lobes, and the four strongest bulges carry the ports: [02](02_RIPPLES_AND_TWO_WAVES.md).
- Rev 2.0 replaces the older web page. 45 Hz to 17 kHz and 109 / 120 dB there belong to 1.0. An older render shows the port on the side.

## DH350 horn: the small one, with its faults listed

- Two 6.5s and a 1-inch in 15 litres. Closest to what the owner asked for at home.
- His own list of faults [his]: an unexpected second peak in the woofers, pattern narrower than planned, passive radiators touch the woofer magnets and add distortion, 1.3 ms group delay at 1200 Hz from steep filters, top end breaks up near 16 kHz, box should be 25 % larger.
- Boundary Lab cannot model passive radiators yet. With a sub, a plain sealed box may do [inferred].
- His DSP file is in the download (SigmaStudio). It holds an inverted tweeter block and a delay block. Values not read.

## SAWMOD: the exception

Full table of its air spaces: [method handoff](../meh_method_2026-12-27/README.md#1-sawmod-rev-103-space-by-space). In short:

| Part | What happens | Why [his] |
|---|---|---|
| 1-inch and two 5s | A real two-way multiple-entry horn, 350 Hz up | One source through the crossover at 1600 Hz |
| Bulges ("knuckles") | Carry the mid holes toward the centre, and widen the pattern at 3 to 7 kHz where the holes narrow it | A plain cone would put the holes further apart |
| Two 10s, **turned round** | Cone side plays into one sealed 22 l box. **Magnet side plays into the side bays and out beside the mouth** | Magnets cool in free air, and the horn module uses the same box |
| Side bays | Louder between 150 and 400 Hz, and they shape the pattern | Found partly by cutting holes in a prototype |
| Distance between the two bays | 517 mm, half a wave at 332 Hz: the sides cancel | Holds the pattern below what the horn's mouth could |
| Side and rear slots | A trade between forward level and side cancelling | "Not fully characterized" in his words |

So SAWMOD splits the job: **the horn aims the mids and highs, the spacing of two slots aims the upper bass.** JMOD needs a 750 mm wide horn to reach 320 Hz, SAWMOD gets to about 300 Hz with a 362 mm mouth. A builder says the same: not a true multiple-entry horn in the bass, more like "a slot subwoofer but higher up".

Our own solves of it: [evidence](../../evidence/sawmod_rev103_2026-12-27/README.md).

## Concepts on his archive page [picture]

| Concept | Worth a look because |
|---|---|
| ParaMEH v2, v4 | Back of the woofers goes round a folded path and out through rows of slots near the horn's mouth |
| MEH 2x12 | Earlier JMOD: printed reflex ports from the box into the top and bottom walls |
| Genetic Top v3, v4 | Rippled horn in the middle, two woofers in angled bays above and below. Looks like an ancestor of both Solana and SAWMOD |

## Others, to widen the view

| Design | Back of the cones | Status |
|---|---|---|
| Bill Waslo, CoSyne | Mids: stuffed tubes, one each. Woofers: open into the ported box the horn sits in | Read in full |
| Danley SH and SM series | Not stated in patents or product pages read | Open |
| Scott Hinson | JMOD is adapted from it. A search excerpt says its vents are at the back | **Not readable by us** |
| Renkus-Heinz CoEntrant, US 5,526,456 | One plug joins a cone and a compression driver. Same idea, other name | Not read |
| Klipsch K-402-MEH (Chris A) | Two 15s, sealed, by search excerpt | Not readable by us |
