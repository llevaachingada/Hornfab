# Assignment: understand multiple-entry horns before anyone designs one

**For the next agent. Research first, no new design.** Written 2026-12-31. Status: LIVE. Parent integrator: whoever takes this over writes the name here, commits, pushes, compares the remote SHA and lists leftovers.

## What the owner wants

Dictated, lightly cleaned up:

> "The next agent needs to do a serious research pass and understanding of multiple entry horns, especially those made by JW Sound, and understand how they work and how this all goes together to be solved in Boundary Lab."

> "The handoff should make sure that the next agent actually researches and understands [...] the workflow for and design around placing ports, combining the woofers with the compression driver, how the rear side of [the drivers] for low frequencies [is] used alongside a cabinet enclosure to also be ported into the multiple entry horn, [...] the general design constraints, how these different systems work with each other, how they can be solved and optimized in Boundary Lab, and [...] what to design in what order."

> "Make sure you include information about the SAWMOD design as well." And on the ripples of Solana and SAWMOD: consider and test the two-wave method, "I don't want to treat that as fact."

**Why this exists:** a session on 27 December was asked for a small SAWMOD and delivered a coax in a box. It had the files and a working model and still did not understand how the parts share the air ([what went wrong](../meh_method_2026-12-27/README.md#7-what-went-wrong-last-time)).

## What is allowed

| | |
|---|---|
| **Yes** | Reading, measuring published parts in a scratch folder, air maps, desk sums, **small learning solves of horns that already exist** (SAWMOD, Boundary Lab's examples), tests T0 to T4 on the ripples |
| **Not yet** | A new speaker: no new geometry, search or campaign. The owner has not picked [route A, B or C](../meh_method_2026-12-27/README.md#5-making-it-smaller-what-the-owner-asked-for) |
| **How sure** | New multiple-entry work was paused on 2026-11-12. This reads the owner's words of 31 December as: research is on, design waits. On the owner's PC ask before using the graphics card, and keep it under 30 solves |

## Read in this order

- [ ] 1. [How his designs work, one by one](01_HIS_DESIGNS.md): where the front and the back of every cone goes
- [ ] 2. [Method handoff](../meh_method_2026-12-27/README.md): SAWMOD space by space, rules, Boundary Lab's words for it, traps
- [ ] 3. [Ripples and the two waves](02_RIPPLES_AND_TWO_WAVES.md): the owner's hypothesis and its tests
- [ ] 4. [Sources](03_SOURCES.md), then the originals: JMOD plans, Solana guide, SAWMOD paper, Waslo, both patents
- [ ] 5. [October dossier](../../research/typologies/MINI_MEH_RESEARCH_2026-10-29.md), sections 4 to 8, with its 1-D study
- [ ] 6. [Ports, chamber and canal](../shape_tuning_roadmap_2026-12-31/03_MULTIPLE_ENTRY.md) and [adjoint method](../../knowledge/ADJOINT_METHOD.md)
- [ ] 7. Boundary Lab's own `docs/Physical System Model.md` and `docs/Coupled Solver.md`, and its project `Multi_region_SAWMOD`

Skills: `hornlab-meh`, then `hornlab-typology-research`, `hornlab-acoustic-grounding`. Ask the owner early for the [blocked pages](03_SOURCES.md#blocked-for-agents-the-owner-can-open-these-in-a-browser), Hinson's document first.

## Six questions to answer

Each answer: plain words, a source or a solve, how sure, and what would prove it wrong.

| # | Question | Start from | Still open |
|---|---|---|---|
| **1** | **Ports.** What sets distance, area, shape, number and place of the entry holes? What does each cost the treble? | 9 to 17 % of the cone, near a quarter wave, in corners or on bulges | Why JMOD gets away with 0.18 of a wave. One big hole or two small. Air speed: Solana 1.0 chuffed |
| **2** | **Cones with the compression driver.** How do they add up through the crossover? | Delay and polarity from complex pressure. Front chamber + hole filters the top | Why his filters are steep. What 1.3 ms of group delay costs. Whether Danley's gentle slopes still fit DSP |
| **3** | **The back of the cones.** Sealed, vented into the horn, vented outside, passive radiator, side bay, folded path: when is which right? | [Six ways](01_HIS_DESIGNS.md#the-part-everybody-misses-where-the-back-of-the-cone-goes) | What vents in the horn corners do to the treble, and whether box echoes leak out through them. Does the horn shift the tuning? |
| **4** | **Woofers beside the horn.** What do SAWMOD's bays and slots do that woofers in the horn cannot? | Spacing holds the pattern lower than the mouth | The side null that appears only when woofers and mids play together. He does not explain it |
| **5** | **Ripples and bulges.** Reach, repair, beam tuning or leftover? | [Hypothesis page](02_RIPPLES_AND_TWO_WAVES.md) | Everything. T0 is four solves |
| **6** | **Order of work.** What to fix first, what stays free to the end, what needs a new solve? | The draft below | Where the loop sits that saves the most solves |

## Deliverables

- [ ] **1. Air maps** of at least six designs, four by JW Sound and two by others, in the format of the [method page](../meh_method_2026-12-27/README.md#1-sawmod-rev-103-space-by-space), with a simple drawing each. Check the four given here against the originals, do not copy them.
- [ ] **2. A constraint sheet**, one page: every limit, its formula, which other limit it fights, which one wins.
- [ ] **3. The understanding check** below, filled in.
- [ ] **4. Tests T0 to T2** on the ripples, with a verdict. T3 and T4 only if T0 speaks for it.
- [ ] **5. The workflow**, corrected by what was learned, with cost per step and the files that do it.
- [ ] **6. Into the repo:** correct the [family card](../../knowledge/typologies/meh.md), the skill `hornlab-meh`, the method page. New claims only with evidence.
- [ ] **7. A page for the owner:** pictures first, which route to take and why. **Then stop and ask.**

## The understanding check

### Part A: explain it back

No answer may just cite this folder.

1. Draw where air can move in JMOD, Solana, DH350 and SAWMOD. Mark both sides of every cone.
2. Why can SAWMOD's woofers face the "wrong" way round?
3. Why do the mids in SAWMOD need closed backs, and the 12s in JMOD not?
4. What stops a 12-inch from being crossed at 1200 Hz, and a 1-inch from 500?
5. A hole is moved toward the throat. Name two things that get better and two that get worse.
6. What does the compression driver "see" when it passes an entry hole, and at which frequency does it hurt most?

### Part B: predict, then solve

**Write the prediction and the reason into the file, commit, then solve.** On the Rev 1.03 model (`tools/cad/sawmod.py`), about 40 s per frequency on four cores. Say per item: up or down, how many dB, at which frequency.

| # | Change | Watch |
|---|---|---|
| 1 | Close the two mid holes with a rigid wall, play only the 1-inch | Level and H width, 1 to 10 kHz |
| 2 | Cut the mids' rear volume from 0.34 to 0.15 l | Mid level, 250 to 1600 Hz |
| 3 | Make the front chamber of each mid 50 % bigger, hole unchanged | Top end of the mids |
| 4 | Close only the rear slot of each side bay | Woofers, front and rear, 100 to 400 Hz |
| 5 | Turn the polarity of the mids | On axis and at 60 degrees, around 350 and 1600 Hz |
| 6 | Move the two mid holes 15 mm toward the mouth | Mid response near its notch, 1-inch response at the holes |

**Pass:** direction right on five of six, size within a factor of two on four, and every miss explained. **Not passed: read again, do not design.** A wrong prediction that gets explained is worth more than a right one copied.

### The owner's quick test

Five questions to put to any agent. Two bad answers: stop it.

| Ask | Good answer | Bad answer |
|---|---|---|
| "Where does the back of the woofer go?" | Names the space and the hole, for this design | "It's ported" |
| "Is SAWMOD's woofer in the horn?" | No. Magnet side into a side bay, out beside the mouth | "Yes, through the ports" |
| "What decides where the mid ports go?" | Quarter wave at the crossover, against damage to the treble | "Where the driver fits" |
| "How was the 350 to 1600 Hz pattern solved?" | Mids driven through their chambers and holes | Horn driven from the throat |
| "Where do the ripples come from?" | Not proven. Four explanations, here is the test | "From the adjoint" |

## Draft workflow, check it, improve it

Put together from four published ways of working: Unity patent (highest crossover first, work outward), Waslo (size from pattern, then one driver group at a time), DH350 (horn first, then woofers in Hornresp, then CAD), JMOD and SAWMOD (spacing from the crossover, horn shaped around the holes). **[inferred], not tried as a whole.**

| # | Step | Decide | Tool | New solve if it changes? |
|---|---|---|---|---|
| 1 | **Job** | Room, level, lowest note, sub, size, pattern | Talk to the owner | Everything |
| 2 | **Air map** | Which cones enter the horn, which sit beside it, **where every back goes** | Paper | Everything |
| 3 | **Crossovers and entry distance, from the top down** | Highest crossover -> quarter wave -> distance of those holes -> next one out | Desk sums | Ports |
| 4 | **Mouth and angles** | Pattern and how low it holds. If the mouth is too small: cones beside it, like SAWMOD | Desk sums | Horn |
| 5 | **Front chamber, hole, back volume, vent** | Filter above the crossover, tuning at the bottom, stroke, air speed | Hornresp or our [1-D scripts](../../research/typologies/mini_meh_2026-10-29/calc/) | No, fast sums |
| 6 | **Does it fit?** | Frames, magnets, holes, wall. Back to 2 or 3 if not | CAD | |
| 7 | **Horn with holes, 1-inch only** | Width and notch, holes open and closed | Boundary Lab, throat air + horn | Horn, holes |
| 8 | **Mids through their holes** | Level, notch, pattern, one group at a time | The same solve, other driver | Holes, chamber |
| 9 | **Woofers with their back path** | Front and back as one: vent, bay or slots, with the horn attached | Boundary Lab, box air added | Box, vent, slots |
| 10 | **All together, then DSP** | Delay, polarity, slopes, level on and off axis | Channels, saved solve | **No. Free** |
| 11 | **Fine shape of the rigid wall** | Small moves around fixed holes | Two-wave map, steps of 3 mm | One map per step |
| 12 | **Check** | Finer mesh. Print. Measure the 1-inch with holes open and taped, then one channel at a time | Microphone | |

**How to optimize without drowning in solves**

| Layer | Turns | Costs |
|---|---|---|
| Innermost | Delay, level, slopes, polarity, EQ | Nothing, on the saved solve |
| Middle | Driver choice, chamber and back volumes | Nothing if kept as circuits (HornFab's route), a new solve if meshed (Boundary Lab) |
| Outer | Hole distance and size, horn angles, vent place | One solve each. HornFab's `meh` search does this for flat walls |
| Last | Fine wall shape | The two-wave map, if it proves itself |

- **HornFab searches, Boundary Lab checks.** HornFab keeps chambers and drivers as circuits, so a try is fast. Boundary Lab meshes the real air and couples everything, so it is the judge. SAWMOD's side bays only exist in Boundary Lab today.
- Boundary Lab has no optimizer of its own in the version we use (5033c9d). White reports 15,000 waveguide shapes in five hours with its engine and has not published how.
- Always find the best DSP for each shape before comparing shapes.
- **Never rank by the horn alone.** Every group, then the sum, H and V, off axis too.

## Stop signs

- [ ] A design, name or picture before the air map is agreed.
- [ ] "Ported" without the space and the hole.
- [ ] "Seal every back" or "vent every box" as a rule. Ask what the back is for.
- [ ] A mid-band result from a horn driven at the throat.
- [ ] Flat pistons without saying so.
- [ ] His electrical filter settings quoted as crossovers.
- [ ] The ripple idea written as a fact.
- [ ] His CAD, guide or meshes in this public repo.

## Start prompt

```
Read docs/handoffs/meh_research_2026-12-31/README.md completely and follow it.
Use the skill hornlab-meh. This is research and understanding, not design.
First: ask me for the blocked pages you need most. Then air maps, constraint sheet,
understanding check with predictions committed before solving, ripple tests T0 to T2,
corrected workflow. Show me pictures first. Do not design a speaker until I pick a route.
```
