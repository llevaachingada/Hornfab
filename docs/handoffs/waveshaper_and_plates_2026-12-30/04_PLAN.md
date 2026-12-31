# Plan: one loop, two parts, one joint

**PROPOSED 2026-12-30. Waits for the owner's OK.** Built on [MacDonald's dissertation](03_DISSERTATION_FINDINGS.md) and [our rebuild of it](../../evidence/macdonald_method_checks_2026-12-30/README.md).
**Parent integrator:** the agent thread that takes this over. It alone commits and pushes.

![First pass at our size](../../evidence/macdonald_method_checks_2026-12-30/figures/first_pass.png)

## In ten lines

1. **You** say yes to the picture and to the slot: 95 mm tall on a 50 degree arc, at most 15 mm wide.
2. **Waveshaper as a thin sheet.** Smooth shape first, then ripples, by his loop. A few hundred tries.
3. **Repeat the loop** on the best ones until the slot is even within 2 dB and 1 mm.
4. **Real gap in 3D**, 40 or more frequencies. You see a to-scale cut.
5. **The two holes in his work:** the nose from the round driver exit to the ring, and the seam at the top and bottom.
6. **Plates, one channel:** none, smooth, rippled, at 10, 15 and 20 mm slot width. **You decide** if plates stay.
7. **Join** the waveshaper with short 80 x 50 walls, plates only if they earned it.
8. **Horn walls and mouth** around it in the project's own solver, then the 12-inch.
9. **Print the waveshaper alone.** Measure just outside the slot.
10. After 4, 6 and 8 I stop, show pictures and numbers, and wait.

## Decisions for you

| # | Question | My lean | What it costs | What would change it |
|---|---|---|---|---|
| 1 | Slot flat or curved to 50 degrees? | **Curved.** It brings the 50 degrees with it, at every frequency | A little harder to even out: 3.1 against 2.5 dB after one pass | You want a bought flat-slot driver, or an array |
| 2 | Is "no plates" a fair outcome? | **Yes, if the test says so.** Up to about 15 mm of slot, plain walls did as well as rippled plates to 18 kHz in the flat model | Less like Celestion's part. Fewer pieces to print | Step 6 in 3D, or a wish for more than 100 degrees |
| 3 | Driver | 1.4-inch with a round exit, as in the two-way work | Needs the nose of step 5 | A driver with a rectangular exit you can really buy |

## The joint: what the waveshaper must hand over

Each part is designed and tested alone against this drawing. His test: even push in, plain load out, look at the outlet.

| At the slot, 2 to 16 kHz | First pass | Goal | Why this number |
|---|---|---|---|
| Line of the slot | 95 mm on an arc of 109 mm radius | same | 50 degrees up and down |
| Width | 9 mm | 15 or less | Above that the plates have to work |
| Loudest minus quietest spot | 3.1 dB | **2 dB** | He reaches about 3. Edges 3 dB quieter hardly changed our beam |
| Path error along the slot | 1.5 mm | **1 mm** | In our beam test 1.4 mm of bow over the height, with a larger error side to side, cost 7 to 14 degrees up and down at 12.7 to 16 kHz |
| Lowest load at the ring | 0.64 at 10 kHz | 0.75 | One dip from the even ripple spacing |
| Area: driver exit, ring, slot | 1018, 500, 760 mm² | no squeeze below 700 | A tight ring loads and distorts. Judgement, not a source |

## Part A, the waveshaper

The loop sets the ripple heights by itself. The search only turns these knobs:

| Knob | First pass | Try | Trade |
|---|---|---|---|
| Ring diameter | 40 mm | 32 to 60 | Small needs less correction. Large squeezes the driver less and keeps the gap even (60 mm = same strip length all the way) |
| Depth | 85 mm | 65 to 120 | Deeper means gentler ripples, more loss, more length before the horn |
| Smooth shape: belly, wings, start slope | 2, -2.5 mm, 0.22 | free | Shape first. What it cannot do, ripples must |
| Ripples | 5, even | 3 to 7, spacing up to 30 % uneven | Few leave peaks. Many get too short for the gap |
| Gap | 4 mm | 3 to 5.4 | Ripple length should be 5 to 7 times the gap. **The first pass is at 4 times**, so its ripples deliver too little path |
| Extra ripple height | 0 | 0 to 25 % | Pays back the corners that sound cuts |
| Area from ring to slot | gap even | 1.5 to 2.5 times | Loading at 400 to 800 Hz |

**Hard limits:** ripple flank under 45 degrees, inner radius over half the gap, walls 1.5 mm or more.

## Part B, the plates

| Version | Test | It stays if |
|---|---|---|
| None | Slot, corner radius 8 to 30 mm, plain walls | It is the one to beat |
| Smooth plates | Same with 15 to 19 channels | 5 degrees better than none at 12.7 to 16 kHz |
| Rippled | 4 to 6 ripples right after the slot, 2 to 3.5 mm tall | 5 degrees better than smooth ones |

Watch out: in a 50 degree fan the channels widen. Even with 19 of them the gap passes a quarter wavelength 35 mm after the slot, so the ripples have to sit there or the plates must get thicker outward, as Celestion's do.

## Which model when

| Level | Model | Time per try, measured here | Says | Blind to |
|---|---|---|---|---|
| 1 | Steady flow on the sheet | 1 s | Fronts, ripple heights, gap | Waves |
| 2 | Wave on the sheet, [sheet.py](../../evidence/macdonald_method_checks_2026-12-30/scripts/sheet.py) | 3 s for 40 frequencies | Evenness, path error | Gap thickness |
| 3 | 3D gap, [thick_part.py](../../evidence/macdonald_method_checks_2026-12-30/scripts/thick_part.py) | 20 to 40 s for 40 frequencies | The real evenness and load | Driver, horn |
| 4 | Project solver, whole horn | 3 to 50 s per frequency | Beam, load, woofer match | Driver faults, print |

**Repeat on the thin sheet, thicken once at the end.** His advice, or the loop removes its own ripples.
**Search:** a coarse sweep over ring, depth and ripple count, then a local search on the best five. Score = the worse of (dB / 2) and (mm / 1), worst frequency counts.

## Pass and stop

| After step | Go on if | If not |
|---|---|---|
| 3 | 2 dB and 1 mm on the sheet | Deeper part, more ripples, or split the passage in two thinner ones |
| 4 | 3 dB and 1.5 mm with the real gap | Thinner gap, taller ripples, back to 3 |
| 5 | The nose adds under 1 dB to 13 kHz, the seam can be built | Smaller ring at the driver, or a rectangular-exit driver |
| 6 | One version wins by 5 degrees | Take the simpler one |
| 8 | 80 x 50 within 5 degrees from 1.5 to 16 kHz | Walls first, then back to the joint |
| 9 | Measured front within 1 dB of the same part simulated in the open room | Find the cause before printing more |

## Known holes and risks

- [ ] **Nose.** 36 mm is wide for the top octave, the first ring mode sits at 11.6 kHz. His work starts after it.
- [ ] **Seam.** Ripples push the two halves into each other at the top and bottom. Ideas: flatten the ripples there, or a thin bridge of solid core.
- [ ] **Real driver front** above 13 kHz ([KH-017](../../knowledge/claims/KH-017_driver_exit_not_piston_above_transition.md)).
- [ ] **Horn B1 mismatch at 12.7 kHz** in our CPU model, still open. Settle it before step 8 ranks anything.
- [ ] **Mesh route** for a curved slot into the project solver.
- [ ] **Patents.** Live in the US, UK, Japan, China. A patent lawyer before anything is shared as a product or sold.

## Every step ends with

Pictures and numbers in this folder, a line in [CONTINUITY](../../CONTINUITY.md) and [ISSUES](../../ISSUES.md), `tools/agent/docs_health.py --strict` clean, commit, push, remote SHA compared, leftover files listed. No GPU night and no code in `hornlab_search/` without a separate yes.
