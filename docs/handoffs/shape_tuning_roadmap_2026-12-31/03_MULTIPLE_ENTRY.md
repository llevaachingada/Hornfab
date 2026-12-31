# 03 Multiple entry: where the ports go, and the chamber behind them

**Answer: one map of the horn shows where a port may sit. A crossover of 475 to 600 Hz makes room for it. Start with the map and its check, both small, and only after the open two-way is running.** 2026-12-31, planning only. Labels as in the [README](README.md).
Read first: the [method page in #96][method], which explains air spaces, rules and Boundary Lab. This page adds the port map, the low crossover and the chamber. New multiple-entry work is **paused** since 2026-11-12, so nothing here starts without the owner's yes.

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

## Why the low crossover changes everything

| | 475 Hz | 600 Hz | 1000 Hz | Source |
|---|---:|---:|---:|---|
| Quarter wave, counted from the diaphragm. Take off the driver's own length, about 35 mm | 181 mm | 143 | 86 | C |
| Largest horn section at the entry (circle one wave round, Synergy patent) | 415 cm2 | 260 | 94 | C from P |
| B1 reaches that section at | 170 mm | 144 | 95 | C |
| 8-inch: first sideways chamber mode, over the crossover | **2.6 x** | 2.0 | 1.2 | C |
| 10-inch: the same | 2.0 x | 1.6 | **0.96** | C |

- **Further out is kinder to the treble.** Our own 1-D study: a notch of 18 dB with the port 20 mm from the throat, 9 at 50 mm, 2 to 4 from 70 to 125 mm, under 1 at 165 mm (C, October; a plain 90 x 60 cone with a 1-inch driver, so take the trend, not the numbers).
- **The woofer's own limit moves down too.** Its sound runs back to the driver and returns out of phase: first null near 1420 Hz for a port at 95 mm, 1180 Hz at 125 mm, with 35 mm of duct in the driver (C, October). At a 475 Hz crossover that leaves more than an octave.

![Entry zone](figures/entry_zone.png)

## First candidate, to argue about

Working name `MEH-A`. Nothing here is solved.

| Part | Start value | Why |
|---|---|---|
| Horn | B1's wall | Best beam we have, 239 mm deep |
| Compression driver | Same 1.4-inch coaxial as the two-way | One purchase, two speakers |
| Woofers | 2 x 8-inch, one on top, one below | A 10-inch frame is about 260 mm, longer than the horn. Its chamber mode also sits lower |
| Ports | Four slots, two per woofer, left and right of the middle, 100 to 140 mm from the exit | Inside the quarter wave at 475 Hz. At 600 Hz stay under 108 mm. Symmetric up and down |
| Port area | 10 % of the cone area, search 7 to 15 % | Air speed 17 m/s at 105 dB and 60 Hz for 2 x 8-inch (C) |
| Crossover | 450 to 600 Hz | Table above |
| Behind the cones | One sealed or ported box each | Otherwise they push each other |

**It has to beat the plain speaker:** B1 over a 12-inch, 2.42 on the dense grid, deepest interference 9 dB at 60 degrees below the axis (M). If it does not, multiple entry is only a matter of size and looks.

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
| **3** | One map on B1. Four pictures of the wall: woofer level, woofer spread, treble harm, timing against the driver | 2 | Owner picks three spots | No spot with treble harm under 3 dB: other horn, or bigger mouth |
| **4** | Flush ports at those three spots, chamber and woofers as a circuit, best filter. Then three wall steps with the ports in place | 3 + 6 | Beats B1 over the 12-inch by more than 0.15 on the same ruler | It does not: write it down and stop |
| **5** | Chamber and canal alone, inside air only. Rules 1 to 7 | Small, inside only | Corner and level within 1 dB of the circuit up to 1.3 x the crossover | A ring below the corner that filler cannot move |
| **6** | Whole speaker coupled in Boundary Lab, one driver group at a time, then summed | 2 to 4 | Agrees with stage 4 within 1 dB | |
| **7** | Print. Measure the compression driver with ports **open and taped**, then the woofers, one channel at a time | | Notch where stage 6 says | |

Before stage 4 look at the October score: `lw_resid` was 7.8 of its 9.5 points. A score that is four fifths one term cannot rank ports.

**A built speaker to test against:** JW Sound's DH350 horn, two 6.5-inch and a 1-inch, crossover 1.0 to 1.2 kHz, taps in the corners at a quarter wave. The builder reports an unexpected second woofer peak and a beam narrower than simulated ([page][dh350], P). The first sideways mode of a 6.5-inch chamber is 1551 Hz (C). That is one candidate for the peak, not a finding.

## Set up the repo so agents get this right

- [ ] **Merge #96.** Its method page is the best thing we have on this, and `main` does not have it.
- [ ] **Say the status in one place.** The pause is only in an old backlog page and the card. Put it in ACTIVE_STATE, with the date and what is allowed.
- [ ] **Rewrite the card** `docs/knowledge/typologies/meh.md`: air spaces, port map, the two notches, crossover table, stop signs. Today it is four lines.
- [ ] **Add a research route** for multiple entry to `docs/knowledge/research_routes.yaml`. There is none, so agents land on two-way crossover advice.
- [ ] **New claims only after the gates.** "The returned wave is a port map" becomes a `KH` claim after stage 2, not before.
- [ ] **One skill for the wall map:** how to make it, keep it, read it for walls and for ports, and when it is not valid.
- [ ] **A home for the waves:** local store, checksum list in the repo, mesh hash, sign convention, frequencies.
- [ ] **Family map row** when the first geometry is real. Existing builder `tools/cad/meh.py` needs flat walls. A port in B1's curved wall needs the SAWMOD route (`tools/cad/sawmod.py` in #96).
- [ ] **Keep out of the repo:** other people's CAD, guides and meshes. It is public.

## Stop signs

- [ ] A port drawn before the map was looked at.
- [ ] A crossover near 1 kHz with a 10-inch or larger woofer.
- [ ] One exit at the side of a chamber.
- [ ] "Louder" as the goal of a chamber.
- [ ] A treble result without the holes in the model.
- [ ] A multiple-entry score next to a two-way score from another ruler.

[method]: https://github.com/llevaachingada/Hornfab/blob/407c8953f8703dd670965f2f30ab07f39b95bd39/docs/handoffs/meh_method_2026-12-27/README.md
[dh350]: https://www.jwsound.live/designs/dh350based-multiple-entry-horn
[syn]: https://patents.google.com/patent/US8284976B2/en
[rbi]: https://patents.google.com/patent/US7134523B2/en

**Where the numbers come from:** October study in the [mini-MEH dossier](../../research/typologies/MINI_MEH_RESEARCH_2026-10-29.md) (sections 6.2 and 6.3), [October winners](../../evidence/meh_2026-11-01/README.md), [contracts](../../meh/00_MEH_CONTRACTS.md) (C9), [free DSP](https://github.com/llevaachingada/Hornfab/blob/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/free_dsp_2026-12-29/README.md), sums in [desk_numbers.txt](desk_numbers.txt), papers and patents in [04 Sources](04_SOURCES.md).
