# 03 Multiple entry: where the ports go, and the chamber behind them

**Answer: one map of the horn shows where a port may sit. Multiple entry is the way to cross at 1000 to 1500 Hz, where a direct woofer sits too far away. That takes small mids and a horn that opens fast. With 8-inch cones, cross at 475 to 700 Hz. Start with the map and its check, both small, and only after the open two-way is running.** 2026-12-31, planning only. Labels as in the [README](README.md).
Read first: the [method page in #96][method], which explains air spaces, rules and Boundary Lab. This page adds the port map, the low crossover and the chamber. New multiple-entry work was paused on 2026-11-12. **Later on 31 December the owner opened research** ([assignment](../meh_research_2026-12-31/README.md)). Design, and the ladder below from stage 3 on, still wait for a yes.

**The no-tuck rule and this page:** a cone under a lip plays into the room past an obstacle. Here the cone plays into a closed chamber and leaves through ports on purpose. My reading is that the rule does not touch it. Owner may correct.

## The port map

Solve the bare horn once: the driver plays (`p` on the wall), then every listener plays (`q_x` on the wall). Then, for a port at wall spot `s`:

| Question | Read this | Plain words | How sure |
|---|---|---|---|
| 1. How would a woofer sound from here? | `q_x(s)` alone | The returned wave at that spot **is** the level, timing and spread of a small flush port there | Reciprocity, standard in vehicle noise work (P) |
| 2. What does the hole do to the treble? | `i w rho Y p(s) q_x(s) / (1 + Y Z)` | Wave out times returned wave. Small product, small harm | Derived here. Same form as published small-patch theory (P), not tested on our horns |
| 3. What does it do to the driver's load? | proportional to `Y p(s)^2` | Quiet spot, small effect | Derived |
| 4. Bigger, smaller, moved? | The same products along the port's edge | Slope per mm, like any other handle | Derived |

`Y` = how much air the port takes per unit of pressure, with chamber, cone and amplifier behind it. `Z` = the port's own air load.

![Three port questions](figures/port_questions.png)

**Limits of the map:** ports small against the wave, or summed over their area. Rigid walls. A deep notch needs the denominator, not only the product. With real woofers, solve the returned wave with every amplifier at zero volts. The final pick is always solved with the ports in.

**What it saves:** our October search moves six shape knobs, and every try is a solve. With the map only the two horn angles still need one. Port place, width, length and slide come from arithmetic (C).

## What the crossover asks of the ports

| | 475 Hz | 600 | 750 | 1000 | 1200 | 1500 | Source |
|---|---:|---:|---:|---:|---:|---:|---|
| Quarter wave, counted from the diaphragm | 181 mm | 143 | 114 | 86 | 71 | 57 | C |
| The same from the horn's start, with 35 mm inside the driver | 146 mm | 108 | 79 | 51 | 36 | 22 | C |
| Largest horn section at the entry (circle one wave round, Synergy patent) | 415 cm2 | 260 | 166 | 94 | 65 | 42 | C from P |
| 8-inch: first sideways chamber mode, over the crossover | **2.6 x** | 2.0 | 1.6 | 1.2 | 1.0 | 0.8 | C |
| 6.5-inch | 3.3 x | 2.6 | 2.1 | **1.6** | 1.3 | 1.0 | C |
| 5-inch | 4.1 x | 3.2 | 2.6 | 1.9 | **1.6** | 1.3 | C |

Keep the mode at 1.5 times the crossover or more, unless two opposite exits cancel it (I). So: 8-inch to about 800 Hz, 6.5-inch to about 1000, 5-inch to about 1300.

- **Further out is kinder to the treble.** Our own 1-D study: a notch of 18 dB with the port 20 mm from the throat, 9 at 50 mm, 2 to 4 from 70 to 125 mm, under 1 at 165 mm (C, October; a plain 90 x 60 cone with a 1-inch driver, so take the trend, not the numbers).
- **The woofer's own limit moves down too.** Its sound runs back to the driver and returns out of phase: first null near 1420 Hz for a port at 95 mm, 1180 Hz at 125 mm, with 35 mm of duct in the driver (C, October). At 475 Hz that leaves more than an octave. At 1000 Hz the ports must sit within about 50 mm of the horn's start.

![Entry zone](figures/entry_zone.png)

The picture compares the two ends for horn B1. At 1000 Hz B1 is the wrong horn, it is still too narrow where the ports must sit.

## Two candidates, to argue about

Working names. Nothing here is solved.

| Part | `MEH-A`, cross at 500 to 700 Hz | `MEH-B`, cross at 1000 to 1200 Hz |
|---|---|---|
| For | A front without a woofer on it, real bass | Your range, smaller horn |
| Horn | B1's wall, 239 mm deep | **New.** It must open fast: at 60 mm B1 has only 33 cm2, a plain 75 x 60 cone from a 1-inch throat has 111 (C) |
| Compression driver | 1.4-inch, good to the crossover | 1-inch |
| Mids or woofers | 2 x 8-inch, one on top, one below. A 10-inch frame is about 260 mm, longer than the horn | 2 x 6.5-inch or 4 x 5-inch, and a separate woofer or sub |
| Ports | Four slots, two per cone, left and right of the middle, 100 to 140 mm from the exit. Above 600 Hz stay under 108 mm | In the corners, 35 to 50 mm from the exit when counted from the diaphragm. JW Sound counted the quarter wave from the exit, 70 to 85 mm, and it worked |
| Port area | 10 % of the cone area, search 7 to 15 %. Air speed 17 m/s at 105 dB and 60 Hz for 2 x 8-inch (C) | The same |
| Behind the cones | Cones of the same band may share a box: JMOD, Solana and the DH350 horn do. Different bands need their own | The same |
| Built examples | **JW Sound JMOD 2.0: two 12-inch crossed at 500 Hz, slots centred 121 mm from the driver exit, backs vented into the horn corners** (P, measured on his CAD) | JW Sound DH350, two 6.5-inch at 1.0 to 1.2 kHz. SAWMOD, two 5-inch at 1.6 kHz, ports 53.5 mm from the throat plane (P) |

**It has to beat the plain speaker:** configurations 6 and 7, crossed at 850 to 900 Hz ([02](02_ONE_SURFACE.md)). If it does not, multiple entry is only a matter of size and looks.

**Before selling one:** Danley's Synergy patent [US8284976][syn] is listed as active to November 2029, Harman's [US7134523][rbi] as expired in 2022 (Google's status, not legal advice).

## The chamber and the canal

What happens in there: the cone squeezes a thin layer of air (a spring), the air slides sideways to an exit, and the plug of air in the canal moves as one mass into the horn. Spring and mass make a corner frequency. Above it the ports go quiet, which is useful, as long as nothing in the chamber rings below it.

| # | Rule | Start value | Why |
|---|---|---|---|
| 1 | **Fill the cone's dish** with a shaped plug | 5 to 10 mm of air plus the cone's travel | Less trapped air, higher corner. Harman's patent names 0.2 to 0.4 inch (P). JW Sound adds "cone filler" step by step (P) |
| 2 | **Two equal exits, opposite each other across the cone, same distance from the throat** | Left and right | The first sideways mode has opposite signs there and cancels itself. One exit off centre wakes it up (I, textbook) |
| 3 | **Corner at least 1.3 x the crossover** | 8-inch, 12 mm of air, 10 %: 756 Hz. With 8 mm: 926 Hz (C) | Room for the crossover slope |
| 4 | **Canal as short as the wall allows** | 12 mm | From the horn's side the canal is a trap for the treble, near `c / 4 L`: 12 mm 7.1 kHz, 30 mm 2.9 kHz (C, rough) |
| 5 | **Round both edges** of every port | 3 to 5 mm | Less air noise (I) |
| 6 | **Foam in the port** if the treble still hears it | 60 to 100 pores per inch | Harman (P). It costs some woofer level |
| 7 | **Tune toward the ideal, not toward loud** | Target = the simple spring-and-mass response, with its travel time | Published compression driver work: the shape tuned for most power kept its resonances, the one tuned to follow the ideal lost them (P) |
| 8 | **Ignore air friction, except in slits** | The rubbing layer is 0.1 mm at 475 Hz (C) | Matters under about 2 mm of gap (I) |

**The same two waves tune it.** Wave out: the cone plays. Wave back: the port plays into the chamber. Their product on the chamber wall says where filler helps and where it hurts. Two practical points from the papers:
- Solve the horn side once and reuse it while only the inside changes. A group at Umeå University did that for a loudspeaker box: every module computed once, only the inside changes in the loop (P).
- Inside a volume mesh, use the volume form of the slope, it is more exact than the surface form (P, abstract).

## The ladder

| Stage | Do | New solves | Go on when | Stop when |
|---|---|---:|---|---|
| **1** | Owner lifts the pause for stages 2 and 3, written into ACTIVE_STATE and AGENTS.md | 0 | A yes | |
| **2** | **Check the map on a horn we know.** October's winner `ed11d2cd3acc` was solved with its port as a source. Make one map with the ports closed and predict that port's sound at every angle, then the treble notch | 1 to 2 | Within 2 % for the port, 1 dB for the notch | Over 5 %: wrong sign, area or unit. Fix before anything else |
| **3** | One map on the candidate's horn. Four pictures of the wall: woofer level, woofer spread, treble harm, timing against the driver | 2 | Owner picks three spots | No spot with treble harm under 3 dB: other horn, or bigger mouth |
| **4** | Flush ports at those three spots, chamber and woofers as a circuit, best filter. Then three wall steps with the ports in place | 3 + 6 | Beats B1 over the 12-inch by more than 0.15 on the same ruler | It does not: write it down and stop |
| **5** | Chamber and canal alone, inside air only. Rules 1 to 7 | Small, inside only | Corner and level within 1 dB of the circuit up to 1.3 x the crossover | A ring below the corner that filler cannot move |
| **6** | Whole speaker coupled in Boundary Lab, one driver group at a time, then summed | 2 to 4 | Agrees with stage 4 within 1 dB | |
| **7** | Print. Measure the compression driver with ports **open and taped**, then the woofers, one channel at a time | | Notch where stage 6 says | |

Before stage 4 look at the October score: `lw_resid` was 7.8 of its 9.5 points. A score that is four fifths one term cannot rank ports.

**A built speaker to test against:** JW Sound's DH350 horn, two 6.5-inch and a 1-inch, crossover 1.0 to 1.2 kHz, taps in the corners at a quarter wave. The builder reports an unexpected second woofer peak and a beam narrower than simulated ([page][dh350], P). The first sideways mode of a 6.5-inch chamber is 1551 Hz (C). That is one candidate for the peak, not a finding.

## Set up the repo so agents get this right

- [x] **Merge #96.** Done. Its method page is the best thing we have on this, and `main` does not have it.
- [x] **Say the status in one place.** Done 31 December, AGENTS and ACTIVE_STATE. The pause is only in an old backlog page and the card. Put it in ACTIVE_STATE, with the date and what is allowed.
- [x] **Rewrite the card** Done 31 December. `docs/knowledge/typologies/meh.md`: air spaces, port map, the two notches, crossover table, stop signs. Today it is four lines.
- [x] **Add a research route** Done 31 December, `multiple_entry_horn`. for multiple entry to `docs/knowledge/research_routes.yaml`. There is none, so agents land on two-way crossover advice.
- [ ] **New claims only after the gates.** "The returned wave is a port map" becomes a `KH` claim after stage 2, not before.
- [ ] (the skill `hornlab-meh` covers the horns, not this) **One skill for the wall map:** how to make it, keep it, read it for walls and for ports, and when it is not valid.
- [ ] **A home for the waves:** local store, checksum list in the repo, mesh hash, sign convention, frequencies.
- [ ] **Family map row** when the first geometry is real. Existing builder `tools/cad/meh.py` needs flat walls. A port in B1's curved wall needs the SAWMOD route (`tools/cad/sawmod.py` in #96).
- [ ] **Keep out of the repo:** other people's CAD, guides and meshes. It is public.

## Stop signs

- [ ] A port drawn before the map was looked at.
- [ ] A crossover near 1 kHz with an 8-inch or larger cone.
- [ ] One exit at the side of a chamber.
- [ ] "Louder" as the goal of a chamber.
- [ ] A treble result without the holes in the model.
- [ ] A multiple-entry score next to a two-way score from another ruler.

[method]: https://github.com/llevaachingada/Hornfab/blob/407c8953f8703dd670965f2f30ab07f39b95bd39/docs/handoffs/meh_method_2026-12-27/README.md
[dh350]: https://www.jwsound.live/designs/dh350based-multiple-entry-horn
[syn]: https://patents.google.com/patent/US8284976B2/en
[rbi]: https://patents.google.com/patent/US7134523B2/en

**Where the numbers come from:** October study in the [mini-MEH dossier](../../research/typologies/MINI_MEH_RESEARCH_2026-10-29.md) (sections 6.2 and 6.3), [October winners](../../evidence/meh_2026-11-01/README.md), [contracts](../../meh/00_MEH_CONTRACTS.md) (C9), [free DSP](https://github.com/llevaachingada/Hornfab/blob/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/free_dsp_2026-12-29/README.md), sums in [desk_numbers.txt](desk_numbers.txt), papers and patents in [04 Sources](04_SOURCES.md).
