# Plan: one loop, two parts, one joint

**GO, 2026-12-31: the owner wants the next agent to start optimizing and set it up as a two-way.** They were shown the whole assembly and asked for two changes, both done: horn edge flush with the box, delay that follows the geometry. No answer on record yet to decisions 1 to 3 below. Work with my leans, marked "not confirmed", and show the picture after steps 2, 3 and 6 of the [two-way workflow](07_TWO_WAY.md#workflow), which now leads. This page has the detail for the waveshaper and the plates. Built on [MacDonald's dissertation](03_DISSERTATION_FINDINGS.md), [Celestion's 2023 paper](05_LOOP_PAPER_2023.md) and [our rebuild](../../evidence/macdonald_method_checks_2026-12-30/README.md). To check it: [06_VERIFY_AND_CONTINUE](06_VERIFY_AND_CONTINUE.md).
**Parent integrator:** the agent thread that takes this over. It alone commits and pushes.

![First pass at our size](../../evidence/macdonald_method_checks_2026-12-30/figures/first_pass.png)

## In ten lines

1. Slot: 95 mm tall on a 50 degree arc, at most 15 mm wide (not confirmed). **Load of the whole chain first,** [step 1 there](07_TWO_WAY.md#workflow).
2. **Waveshaper as a thin sheet.** Area law first, driver to mouth, with a one-dimensional model. Then the smooth shape, then ripples. A few hundred tries.
3. **Find the ripple length** that gets the slot even within 2 dB and 1 mm: sweep depth and count, then 5 to 8 rounds of his loop.
4. **Real gap in 3D**, 40 or more frequencies. You see a to-scale cut.
5. **The two holes in his work:** the nose from the round driver exit to the ring, and the seam at the top and bottom.
6. **Plates, one channel:** none, smooth, rippled, at 10, 15 and 20 mm slot width. Judged on **beam and driver load**. **You decide** if plates stay.
7. **Join** the waveshaper with short 80 x 50 walls, plates only if they earned it.
8. **Horn walls and mouth** around it in the project's own solver, then the 12-inch.
9. **Print the waveshaper alone.** Measure just outside the slot.
10. After 4, 6 and 8: stop, show pictures and numbers, wait.

## Decisions for you

| # | Question | My lean | What it costs | What would change it |
|---|---|---|---|---|
| 1 | Slot flat or curved to 50 degrees? | **Curved.** It brings the 50 degrees with it, at every frequency | A little harder to even out: 3.5 against 2.5 dB after one pass | You want a bought flat-slot driver, or an array |
| 2 | Is "no plates" a fair outcome? | **Only if it wins on beam and on driver load.** For the beam, plain walls did as well up to about 15 mm of slot in the flat model | In the 2023 paper a plain cone behind the slot made the load swing from 0.2 to above 2 below 3 kHz. That was 150 degrees, ours should be milder, not tested | Step 6 in 3D, or a wish for more than 100 degrees |
| 3 | Driver | 1.4-inch with a round exit, as in the two-way work | Needs the nose of step 5 | A driver with a rectangular exit you can really buy |

## The joint: what the waveshaper must hand over

Each part is designed and tested alone against this drawing. His test: even push in, plain load out, look at the outlet.

| At the slot, 2 to 16 kHz | First pass | Goal | Why this number |
|---|---|---|---|
| Line of the slot | 95 mm on an arc of 109 mm radius | same | 50 degrees up and down |
| Width | 9 mm | 15 or less | Above that the plates have to work |
| Loudest minus quietest spot | 3.5 dB | **2 dB** | Celestion's optimized one: under 2 to 12 kHz, then one 14 dB peak and 2 to 6 dB to 15. Edges 3 dB quieter hardly changed our beam |
| Path error along the slot | 1.8 mm | **1 mm** | In our beam test 1.4 mm of bow over the height, with a larger error side to side, cost 7 to 14 degrees up and down at 12.7 to 16 kHz |
| Lowest load at the ring | 0.64 at 10 kHz | 0.75 | One dip from the even ripple spacing |
| Area: driver exit, ring, slot | 1018, 500, 760 mm² | no squeeze below 700 | A tight ring loads and distorts. Judgement, not a source |

## Part A, the waveshaper

The loop sets the ripple heights by itself. The search only turns these knobs:

| Knob | First pass | Try | Trade |
|---|---|---|---|
| Ring diameter | 40 mm | 32 to 60 | Small needs less correction. Large squeezes the driver less and keeps the gap even (60 mm = same strip length all the way) |
| Depth | 85 mm | 65 to 175 | Deeper gives room for longer or more ripples. Costs loss and length. Celestion uses 175 for a 225 mm slot |
| Smooth shape: belly, wings, start slope | 2, -2.5 mm, 0.22 | free | Shape first. What it cannot do, ripples must |
| Ripples | 5, even | 3 to 7, spacing up to 30 % uneven | Few leave peaks, many get too short for the gap. **This is the main trade.** On the thin sheet 5 ripples give 2.0 dB and 8 give 0.7, but 8 want a gap under 2 mm |
| Gap | 4 mm | 3 to 5.4 | Ripple length should be 5 to 7 times the gap. **The first pass is at 4 times**, so its ripples deliver too little path |
| Extra ripple height | 0 | 0 to 25 % | Pays back the corners that sound cuts |
| Area from ring to slot | gap even | 1.5 to 2.5 times | Loading at 400 to 800 Hz |

**Hard limits:** ripple flank under 45 degrees, inner radius over half the gap, walls 1.5 mm or more.

## Part B, the plates

| Version | Test | It stays if |
|---|---|---|
| None | Slot, corner radius 8 to 30 mm, plain walls | It is the one to beat |
| Smooth plates | Same with 15 to 19 channels | 5 degrees better than none at 12.7 to 16 kHz, or a clearly smoother load from 500 Hz to 3 kHz |
| Rippled | 4 to 6 ripples right after the slot, 2 to 3.5 mm tall | 5 degrees better than smooth ones, load no worse |

**Every channel 8 mm or less, 5.4 where it is rippled.** Celestion's 16 channels are 14 mm each and hold to 12 to 13 kHz, which is half a wavelength. Taper the plate edges to 1 mm and end them where the area jump does least harm: in the 2023 paper it cost a dip in the load near 600 Hz.

Watch out: in a 50 degree fan the channels widen. Even with 19 of them the gap passes a quarter wavelength 35 mm after the slot, so the ripples have to sit there or the plates must get thicker outward, as Celestion's do.

## Which model when

| Level | Model | Time per try, measured here | Says | Blind to |
|---|---|---|---|---|
| 0 | One-dimensional horn model of the whole chain | under 1 s | Load from 300 Hz to a few kHz, area law. Their full model agreed below 10 kHz | Evenness, beam |
| 1 | Steady flow on the sheet | 1 s | Fronts, ripple heights, gap | Waves |
| 2 | Wave on the sheet, [sheet.py](../../evidence/macdonald_method_checks_2026-12-30/scripts/sheet.py) | 3 s for 40 frequencies | Evenness, path error | Gap thickness |
| 3 | 3D gap, [thick_part.py](../../evidence/macdonald_method_checks_2026-12-30/scripts/thick_part.py) | 20 to 40 s for 40 frequencies | The real evenness and load | Driver, horn |
| 4 | Project solver, whole horn | 3 to 50 s per frequency | Beam, load, woofer match | Driver faults, print |

**Repeat on the thin sheet, thicken once at the end.** Their advice, or the loop removes its own ripples. **Repeating alone did not help our shape:** [4 to 6 ripples stalled after round 2](05_LOOP_PAPER_2023.md#the-loop).
**Frequencies:** 40 to compare shapes, 120 before quoting a worst case.
**Search:** a coarse sweep over ring, depth and ripple count, then a local search on the best five. Score = the worse of (dB / 2) and (mm / 1), worst frequency counts.

## Pass and stop

| After step | Go on if | If not |
|---|---|---|
| 3 | 2 dB and 1 mm on the sheet, ripple length at least 5 gaps | Deeper part, or split the passage in two thinner ones |
| 4 | 3 dB and 1.5 mm with the real gap | Thinner gap, taller ripples, back to 3 |
| 5 | The nose adds under 1 dB to 13 kHz, the seam can be built | Smaller ring at the driver, or a rectangular-exit driver |
| 6 | One version wins by 5 degrees, or on load at equal beam | Take the simpler one |
| 8 | 80 x 50 within 5 degrees from 1.5 to 16 kHz | Walls first, then back to the joint |
| 9 | Measured front within 1 dB of the same part simulated in the open room | Find the cause before printing more |

## Known holes and risks

- [ ] **16 kHz.** Celestion's own optimized simulation stops being steady at 12 to 13 kHz. Ours has to beat that with thinner channels. If it cannot, 80 x 50 to 13 kHz is still the published state of the art.
- [ ] **Nose.** 36 mm is wide for the top octave, the first ring mode sits at 11.6 kHz. The dissertation starts after it. The 2023 device has one, a small cone inside the round entry, undescribed.
- [ ] **Seam.** Ripples push the two halves into each other at the top and bottom. Ideas: flatten the ripples there, or a thin bridge of solid core.
- [ ] **Real driver front** above 13 kHz ([KH-017](../../knowledge/claims/KH-017_driver_exit_not_piston_above_transition.md)).
- [ ] **Horn B1 mismatch at 12.7 kHz** in our CPU model, still open. Settle it before step 8 ranks anything.
- [ ] **Mesh route** for a curved slot into the project solver.
- [ ] **Patents.** Live in the US, UK, Japan, China. A patent lawyer before anything is shared as a product or sold.

## Every step ends with

Pictures and numbers in this folder, a line in [CONTINUITY](../../CONTINUITY.md) and [ISSUES](../../ISSUES.md), `tools/agent/docs_health.py --strict` clean, commit, push, remote SHA compared, leftover files listed. No GPU night and no code in `hornlab_search/` without a separate yes.
