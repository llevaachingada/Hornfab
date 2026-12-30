# What thin-channel wave shaping means for our work

2026-12-30. Science and sources: [01_DOSSIER](01_DOSSIER.md). Numbers: [checks](../../../evidence/lensguide_checks_2026-12-30/README.md). Labels as there: **V** source, **M** our solver, **C** calculated here, **I** inferred.

**Nothing here authorizes a solve, a new horn type, a score change or a print. Those wait for the owner.**

## Verdict

- **Worth having as knowledge now.** It explains three things we had measured without a cause.
- **Not needed for 80 x 50 up to 12.7 kHz.** The newest wall-tuning lane already holds 71 to 72 degrees there on a 36 mm exit with walls alone (FAV-013 hand-over horn, score confirmed on the GPU, branch `claude/eloquent-mendel-inyaoo`, PR 97). **M**
- **It earns its place** above 12.7 kHz on 36 mm, on 1.5 and 2 inch exits, at 100 degrees and wider, and for tall slot sources.
- **The best first step is cheap:** one ceiling solve, then a small printed insert. An insert is a palm-sized part, and we have never printed and measured anything.

## Our open problems, one by one

| Problem | What this adds | Strength | What to do with it |
|---|---|---|---|
| **H narrows near 12.7 kHz** ([issue](../../../ISSUES.md), 36 mm family) | At 36 mm and 80 degrees the path debt is 6.6 mm, a quarter wave at 13 kHz. The front does not follow the wall there | **C**, fits our data and Harman's stated limits | Use it to say where trouble starts. Not to rank horns |
| **R5: a curved source made it worse** ([record](../../../evidence/reference_speaker_2026-12-14/DECISION_RECORD.md)) | Confirmed by a second method within 2 degrees. The curve becomes the first ring mode and turns into rim loudness | **M, C** and Harman's own plots | Stop treating a convex driver exit as a likely gain for a slow throat ([KH-061](../../../knowledge/claims/KH-061_convex_exit_front_narrows_in_slow_throat.md)) |
| **Pinches: some help, some do not** ([guide](../../../knowledge/typologies/throat_constriction.md)) | A pinch lowers the debt because the turn happens at a smaller half width. That needs the **turn** to be at the waist | **I**, fits KH-024 and KH-042 | When designing one, check where the wall turns, not only how narrow it gets |
| **Low loading at crossover** | Nothing. Filling the throat with plates left 900 Hz at 0.89 to 1.05 of the old value | **C**, simple model | Keep [KH-049](../../../knowledge/claims/KH-049_throat_extension_loads_without_changing_directivity.md): length does it |
| **Long throat keeps the beam but does not widen it** | A flat front stays flat in a straight tube, so a longer throat costs no angle and wins none | **V, C** | A long throat plus an insert at its end would do both jobs. Untested |
| **"Pick the beam, then draw the wall" fails** (KH-053, PR 97) | Still true for **one open surface**. Thin channels add two quantities per spot, which is what that route lacked | **V, C** | Scope note for that claim when the branch merges ([KH-060](../../../knowledge/claims/KH-060_two_wall_fields_give_1p_in_thin_channels.md)) |
| **Adjoint wall map** (PR 97) | Plates are rigid walls too, so the same two-pressure formula gives the effect of every crest height. The two sides of a plate enter with opposite sign | **I**, follows from KH-052 | The natural way to tune an insert after a path-length first draft |
| **One-surface speaker** (PR 95) | No direct use. An insert sits inside the throat and leaves the outer skin alone | **I** | Leave that plan as it is |
| **Real driver front above 13 kHz** ([KH-017](../../../knowledge/claims/KH-017_driver_exit_not_piston_above_transition.md)) | An insert keeps the front it is given, good or bad | **V** | The largest risk for any gain above 13 kHz. Measure an exit before promising anything there |

## What transfers as a method, even if we never build one

1. **Fix the cause, not the picture.** They correct path and area, two things with a known target at every spot. Beam width is only checked at the end.
2. **Cheap physics inside the loop, full solve outside.** Laplace takes seconds. Our version of the same habit is the wall map: one solve, then all moves for free.
3. **Start from a plain shape and correct it.** Repeat two or three times.
4. **Look at the front inside the horn.** A pressure map across a section at 20, 30 and 40 mm shows at once whether the front has bent. We look at far-field widths and guess the cause.

| Tool | Use for | Do not use for |
|---|---|---|
| Path and area metrics | Closed thin channels: waveshaper, insert, phase plug adapter | Open horns ([KH-010](../../../knowledge/claims/KH-010_thin_channel_not_open_horn.md), [KH-063](../../../knowledge/claims/KH-063_cheap_launch_metrics_do_not_rank_open_horns.md)) |
| Adjoint wall map | Finishing an open horn, later the insert | Finding a new kind of horn |
| Formula search | New shapes | Fine tuning |

## If we want an insert: what it would be

A short part between driver and horn. **Working name `path_equalised_insert`.** Do not call it Lensguide: rule R9, no published name without a matching reference.

Starting numbers for a 36 mm exit and 80 x 50, all **C** or **I**:

| Item | Value | Why |
|---|---|---|
| Length | 20 to 30 mm, the zone where the wall turns | Check 7 |
| Channels | 4, each 7.5 to 8.5 mm clear | Half a wavelength at 20 kHz is 8.6 mm |
| Plates | 3, about 1.2 to 1.5 mm, pointed at both ends | Three blunt 1.5 mm plates would block about 14 % of the exit |
| Extra path at the side walls | 6 to 9 mm for H | Path debt at 20 and 30 mm on the R5 wall |
| Extra path top and bottom | About 4 mm for V, by fanning the plates | `18 x tan(12.5)` |
| Crests | 3 or 4, about 8 mm apart and 3.5 mm tall | Under half a wavelength at 20 kHz. Steep, about 40 degrees, because the part is short |
| Wall loss | 0.1 to 0.2 dB | Check 12 |
| After the insert | Wall nearly straight | Check 8: every degree turned later is lost again |

**The hard spot:** 6 to 9 mm of extra path in so short a part is a stretch near 1.3. A gentle 100 degree horn needs 1.10. It may be simpler to pay half the debt and let the walls do the rest.

## Test ladder

Each step has a stop rule. Steps 1 to 4 need the owner's yes.

**Update 2026-12-30 evening.** Step 1 was run on the CPU, on new straight 80 x 50 walls instead of an existing horn: a perfect front holds 79 to 91 x 44 to 58 degrees from 6 to 18 kHz, the same walls without plates fall to 45 x 36 at 16 kHz. The owner then chose the whole device, waveshaper and plates, over an insert. This ladder is replaced by the [handoff](../../../handoffs/waveshaper_and_plates_2026-12-30/README.md).

| Step | Question | How | Cost | Go on if | Stop if |
|---|---|---|---|---|---|
| **0** | Does the principle hold? | Done, CPU | - | Yes | |
| **1 Ceiling** | Would a **perfect** insert help our real horn? | Take the current best 36 mm horn. Cut it at 20 and at 30 mm. Drive the cut with a cap that fits the wall there. Compare with the whole horn at 8 to 18 kHz | 2 or 3 solves | H at 16 kHz gains 10 degrees or more and V does not get worse by more than 5 | Less than that: file the idea and leave it |
| **2 Draft** | What shape? | Path and area recipe on the real H and V walls, then a check in the 2D model | CPU, minutes | Front even within 2 dB to 16 kHz | Crests steeper than 45 degrees |
| **3 Solve** | Does it work in 3D? | Three arms on one horn: empty, **flat** plates, corrugated plates | 3 full-model solves | Corrugated beats flat plates by 5 degrees or more at 12.7 to 16 kHz | Flat plates do as well: then it was only a grid |
| **4 Print and measure** | Is it real? | Print flat and corrugated inserts, one driver, polar at 8 to 20 kHz, distortion at normal level | Two small prints, a microphone, a turntable | | |

Step 4 may come before step 3. It answers more, and it is the only step that includes a real driver.

### What the code can and cannot do today

| Need | State |
|---|---|
| Curved source with a chosen radius | Exists: `source.cap` in the brief ([grid_build.py](../../../../hornlab_search/mesh/grid_build.py), `source_cap_radius_mm`) |
| Horn cut at a station | `canonical_record_v2` takes stored points as they are ([record_body.py](../../../../hornlab_search/design/generators/record_body.py)). **Not checked:** whether the pinned mesher can close a start ring that is not a flat circle. Our horns are already oval at 20 mm |
| Ring-mode source test | Exists: `solve.source_profile_alpha` |
| Internal plates | Only through CAD and STEP: [multicell.py](../../../../tools/cad/multicell.py) and [step_build.py](../../../../hornlab_search/mesh/step_build.py), plates of 1.5 mm or more |
| Thin gaps on the GPU | Near correction works in the fork, but **without** symmetry, so full models. The first multicell solve was wrong for two reasons, read [its section 3](../MULTICELL_HORN_RESEARCH_2026-10-25.md) first |
| Path and area metrics | Only the check scripts. Not a project module, and hard rule 2 applies |

## Rules for agents

- **Do** state the domain first: thin channel or open horn. Different physics, different numbers.
- **Do** quote the frequency against the first ring mode of the exit (11.6 kHz at 36 mm, 16.5 at 1 inch) when you talk about source shape.
- **Do not** add a stretch, flare or path-debt term to any horn score. Tested, no gain.
- **Do not** expect the vertical beam to be controlled by a flat plate stack.
- **Do not** cite Celestion's claims as results. No data is published.
- **Patents are live** in the US, UK, Japan and China, with Europe about to follow. They cover the design method and parts made with it. Whether a private experiment, open-source code or a product touches them is a question for a patent lawyer. Raise it with the owner before anything is shared or sold.

## Waiting for the owner

Questions 1 and 2 of this page (ceiling test, printed insert) were answered on 2026-12-30: the whole device, not an insert. Open now: the decisions and papers listed in the [handoff](../../../handoffs/waveshaper_and_plates_2026-12-30/README.md).
