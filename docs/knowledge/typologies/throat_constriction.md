# Throat constriction: how to build one, and how not to

- **Status: PROVISIONAL working guide, 2026-12-16.** Owner: do not assume this is fully right. Correct it with solved results and log them in [GEOMETRY_LOG.md](../GEOMETRY_LOG.md).
- Read this before changing any horn throat, "pinch", "waist", "hourglass" or "ridge". Read the log too: most of these shapes have been tried.
- Labels: [measured] from CAD or a solve here; [inferred] reasoning; [owner] direction.

## What a real one looks like

ATH ST260-BLD, 1-inch, 260 x 260 x 108 mm, from its STEP file [measured]. Side walls squeeze in; top and bottom open the whole time.

| Distance from driver, mm | 5 | 10 | 20 | 30 | 40 | 60 |
|---|---|---|---|---|---|---|
| Side half-width | 10.1 | 8.0 | 5.2 | 5.1 | 7.3 | 19.3 |
| 45 degrees | 13.0 | 13.6 | 16.6 | 21.3 | 27.3 | 44.1 |
| Top and bottom half-height | 13.7 | 15.1 | 19.3 | 25.0 | 31.9 | 49.9 |

- Narrowest 4.8 mm at 25 mm; back to the driver radius (12.7) at 52 mm; still hourglass-shaped at 79 mm, the end of the measured range.
- Passage area never falls below 0.97 of the driver exit. Steepest change of wall angle 1.79 degrees per mm.
- It is part of the wall formula itself (signed start angle `8 - 35 cos^4`), not a dent added to a finished horn: KH-020, KH-021, KH-023.

**How it blends into the mouth** [measured from the formula that matches the CAD to 0.17 mm]: the wall never goes straight. Wall angle every 10 mm along the side wall: -28, -22, -12, 3, 19, 29, 36, 41, 45, 48, 52, 55, 59, 64, 70 degrees. It turns fastest at the waist, then keeps opening slowly all the way to the lip. Top and bottom: 8, 18, 26, 31, 36, 39, 42, 46.

On this square, equal-angle body the pinched **sides** end 20 mm further forward (108.5 against 88.9 mm). That is right for equal angles and wrong for a narrower vertical (rule 4).

**It had never been solved here** before 2026-12-16. Configs: `R1_ath_bld`, and `R2_ath_no_pinch` for the same body without the pinch.

## Rules for a correct build

1. Put the constriction in the **wall law of every row**. Never add a dent and then return to the old wall.
2. **Centrelines pinch in, never out** [owner, 2026-12-17]. Looking into the mouth, no wall centreline may form a trench. Two builds are valid: the left and right walls turn in near the driver (ATH, Keele, Altec, Krix), or the top and bottom centreline is pulled in along the horn (owner; best on X08, below). Do not let a signed knob do the reverse.
3. Gradual in, gradual out, blending into the side walls [owner]. Aim for at most about 1.8 degrees per mm. Turn fastest at the waist, then ease off slowly; avoid a throat joined to a straight wall.
4. **Top and bottom walls reach further forward than the sides; corners sweep back** [owner, 2026-12-16]. The vertical angle is the narrower one, so it needs the longer wall. Seen from above, the front edge is furthest forward at the centre and falls back to the corners.
5. Set the waist by its **measured width**, not by a commanded angle (KH-024).
6. Use smooth even functions of azimuth. Mirrored Gaussian bumps leave a crease on the side-wall centre line.
7. **A nearly straight throat section is allowed if a fine frequency sweep shows the beam holds to the top of the band** [owner, 2026-12-29; replaces "no straight cylinder before the pinch" of 2026-12-16]. The usual list has one point between 11.4 and 12.7 kHz. Add about ten from 9.5 kHz up (`tune12.py sweep NAME` of the [two-way handoff](../../handoffs/two_way_six_2026-12-29/README.md), or `solve.screen_grid.freqs_hz`). Holds: tuned W2, 75 to 77 degrees up to 12.7 kHz with 20 mm nearly straight. Does not hold: `w1_2`, 77 degrees at 11.6 kHz and 60 at 12.7 ([ledger L42, L43](../../evidence/field_first_2026-12-29/LEDGER.md)). Watch out near 13.2 mm radius: a second sound pattern starts to travel there at 12.7 kHz (inferred cause).
   A horn that does have a pinch still works best when it starts at the driver face in one curve (N15 to N20).
8. **Fade the constriction out before the left and right edges** [owner, 2026-12-16]. By there the side wall is flat or slightly rounded, with no ridge running out to the lip. Measure the ridge: how far the side-wall centre sticks in from the wall beside it, at 30, 50, 70 and 90 % of the depth. Aim for 2 mm or less.
9. A pinch that fades early makes the side wall open faster afterwards: H grows by about 14 degrees from 3 to 8 kHz [measured, N11, N15-N17]. Narrow the side angle to compensate (5 degrees less gave about 8 degrees less), and check the front edge again, because the side lips then move forward.

## Builds that were wrong, and how to spot them

| Wrong build | Sign | Example |
|---|---|---|
| Local dent on a finished horn | wall returns exactly to the parent | `throat_sculpt_v1`, `sculpted_rosse_dir_v2p_throat_v1` |
| Ellipse squeeze (cos 2 psi) | top and bottom bulge, then stall | `throat_sculpt_v1` P20_h |
| Flare delay or slot | S-bend, a very steep kick | Track C c2: **16.95 degrees per mm** |
| Calling a horn pinched when its walls only open | half-width never below the exit radius | `sculpted_rosse_dir_v2p`: 12.7, 16.2, 29.9 mm at 0, 20, 40 mm |
| Commanded angle reported as the waist | no measured narrowest width | several handoffs |
| Crease from Gaussian lobes | fold along the side-wall centre | first 2026-12-16 options |
| Straight tube, then a pinch (since 2026-12-29 only wrong if the fine sweep fails, rule 7) | side half-width flat for the first 5-20 mm | N04, N05, N13, N14 |
| Ridge running to the side edge | side-wall centre sticks in 10-22 mm near the lip | v25 number 17 |
| **Trenches: centrelines bulging out, plus-shaped sections** | `tools/horn_sections.py` bulge above 10 % | P3 and wide-body searches, 2026-12-16: 43 and 61 % |
| **Corners ahead of the top** | corner reach above top reach | the same: 47 and 149 mm, from a free corner angle down to -24 degrees |
| **Sides longer than top and bottom** | lip depth at 0 degrees > lip depth at 90 degrees | 16 of the 25 "v25" horns |

## Checks before any solve

Report all of these with a top-down render, a front render and a horizontal cut: narrowest half-width and where; steepest degrees per mm; smallest passage area / exit area; lip depth at side, corner and top; mouth size; mesh at the search size **and** at true size.
Start with `tools/horn_sections.py` (front-to-back slices, front edge, trench check). Then `docs/evidence/reference_speaker_2026-12-14/scripts/wall_geo.py` (`check`), limits in its output. Show the owner the renders.

## Knobs that each move one thing

`directional_wall_v1` (research module, in-process only, `docs/evidence/reference_speaker_2026-12-14/scripts/wall_law_family.py`) sets the wall **angle along the wall** and solves the rest, so mouth size, front depth, lead and waist are met exactly.
It fits the BLD side wall to 0.24 mm rms beyond the first 12 mm (`wall_fit_ath.py`); with an even turn instead of the ATH blend, 0.58 mm. Our throat starts at the driver's 2 degrees, the BLD at -28.
Changing one knob leaves the other shape measurements almost alone (`wall_knobs.py`) [measured, geometry only]. What each knob does **acoustically** is being solved: `runs/wall_law_2026-12-16/KNOBS.md`.
The older R-OSSE knobs are coupled: side-wall angle also moves depth, lip and throat. Do not judge a feature from one of those knobs alone.

## Acoustic evidence so far

**For:** on one 36 mm body, horizontal width at 12.7-16 kHz followed the real waist width (KH-024). A later waist was better (KH-042). A pinch raised throat loading at 1-2 kHz (KH-031).

**Waist size and place** [inferred from KH-024, KH-025, KH-042; 36 mm data scaled to 1-inch]: about 17-20 mm wide for 80 degrees in the top octave, about 39 mm from the driver. Narrower than about 18 mm risks the vertical collapse of KH-025, seen with an **early** waist; not tested with a late one.

**Longer throat** [published by the ATH author, not checked here]: a gently opening extension of about 100 mm between a 1-inch driver and a 1.4-inch horn raised throat resistance about ten times near 700 Hz (simulated) and gave a clear measured low-end gain, with **no change in directivity**. High-frequency width is set by the size at the end of the extension. See KH-049.

**Where the wall turns matters as much as how narrow it gets** [calculated, 2026-12-30]: the wave has to be bent where the wall turns, and the path difference it needs there is half width x tan(half angle / 2). So turn early, at the waist [inferred]. Curving the source at the driver does not replace this and narrowed our R5 horn by 14 degrees at 12.7 kHz ([KH-061](../claims/KH-061_convex_exit_front_narrows_in_slow_throat.md), [research](../../research/typologies/lensguide_1p_2026-12-30/README.md)).

**Against:**
- Deep early waist: the vertical beam collapses, then balloons (KH-025, KH-042).
- First seven solved true-pinch 1-inch horns, figures for the first five [measured, 8 solves each, not converged]: horizontal only 57-65 degrees at 12.7 kHz against 69 for our best **unpinched** horn (`88a8041e88b8`); vertical 72-100 degrees at 16 kHz; loading at 900 Hz 0.16-0.28 against 0.26. See KH-047.
- They differ from the unpinched horn in body as well as throat, so this is not yet a fair test of the pinch. `W04_no_pinch` is the matched control.

**Simple release rule** (half angle = wall angle where it equals asin(0.3 wavelength / half-width)): no average error from 6.3 to 16 kHz on 296 solved horns, but about 14 degrees scatter per horn (KH-048). Use it for proportions, never as a result.

**Matched test on a good horn, 2026-12-16** [measured, one solve each, 1-inch]: adding a true native pinch (21, 17 and 13 mm wide) to the proven wide horn left the midband intact, raised loading at 830 Hz from 0.22 to 0.31-0.37, and **did not widen the top octave** (12.7 kHz 62 -> 64 degrees, 16 kHz 52 -> 42). A 30 mm longer throat raised loading to 0.60 with the same angles up to 10 kHz. So far throat length is the better tool for loading, and the pinch has not earned its place for high-frequency width at 1-inch size.

**ATH-style throat on the same horn, 2026-12-16** [measured, one solve each]: starting at the driver face and stretched by 25 mm, loading at 830 Hz rose from 0.22 to 0.60-0.92 with the vertical angle kept. The pinch without the extra length gave only 0.24. 45 mm was resonant. Again no wider top octave (12.7 kHz: 56-67 degrees).

## Which walls to pinch: first matched test, 2026-12-17 [measured, one solve each]

X08, 1-inch, wrapped 60 % round a 10-inch woofer, complete speaker. Lower J and loss are better.

| Change | J | Loss 882 Hz | H wobble | V wobble | H at 6 / 10 / 12.7 kHz | R at 830 Hz |
|---|---:|---:|---:|---:|---|---:|
| none | 2.56 | 1.67 | 5.3 | 7.5 | 73 / 74 / 80 | .12 |
| **top and bottom centreline in, 15 % at mid-depth** | **2.22** | **1.63** | **3.0** | **6.3** | 79 / 77 / 77 | .13 |
| left and right in, 20 % near the throat | 2.95 | 1.69 | 9.4 | 7.5 | 73 / 70 / 67 | .12 |

- The top and bottom pinch fades to nothing at the driver and at the lip, and follows sin^6 of azimuth, so there is no crease.
- It helped directivity and the woofer match. It did **not** add useful loading.
- The side pinch tested is a mild version, not the 18 mm slot of Keele or the ATH waist. This does not show that those are wrong.
- It also suits a horn over a woofer: the lower centreline rises where the woofer sits.

**Patents** (text read 2026-12-17, drawings not): US4308932A, US4187926A and US7044265B2 squeeze left and right and make top and bottom the longer pair (815 against 299 mm in Keele's 80 x 36 example). None claims a loading gain from the squeeze. US7686129B2 (Klipsch) has raised shapes in the corners, not on a centreline.

## Open questions

- Does more than 15 % help, and does it survive on other bodies and the 12-inch speaker?
- Does a longer top and bottom edge help when the horn is not moved forward? The 20 mm lead test (J 2.98) also moved the horn 15 mm forward.

- Does a pinch beat the same horn without one?
- Is a slow opening after the waist what narrows the top octave? (`W06_quick_open`)
- Does the longer top and bottom wall improve vertical hold? (`W07_flat_front` against `W01`, `W08`)
- Does a longer throat add loading without narrowing the beam in our horns? (`W30_long_throat` 25 mm, `W31_longer_throat` 50 mm.) AudioHorn publishes no throat geometry or raw data, so how theirs hold coverage is unknown.

## Scale trap

The generators accept only a 36 mm exit, so 1-inch horns are solved as exact enlargements: real Hz = shown Hz x 1.417, real mm = shown mm x 0.706. A shown floor of 635 Hz is 900 Hz.
