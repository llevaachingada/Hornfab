# How many lines a horn needs for shape handles, and at which angles

**Status: provisional, 2026-12-29.** Read this before you add handles, guide curves or lofted sections to any horn. Angles are measured around the horn axis: 0 = side (H), 90 = top (V). Labels: **M** measured in our stored solves or shapes, **P** published and read, **C** calculated, **I** our inference. First search with it: [ledger L29 on](../../evidence/spline_handles_2026-12-26/LEDGER.md).

A **line** runs along the wall from driver to mouth and carries the handles. How far apart handles sit along it, and how far each may move, is a separate question: [handle scaling](../../evidence/spline_handles_2026-12-26/research/handle_scaling.md).

![The diagonal belongs on the corner](../../evidence/spline_handles_2026-12-26/figures/handle_lines.png)

## Quick answer

| Horn | Lines | Where |
|---|---:|---|
| Same shape all the way round | **1** | anywhere |
| Same goal in H and V (round-square) | **2** | 0 and 45. Here 45 is right, by symmetry |
| Different H and V, left-right and top-bottom alike (most of ours) | **3** | side, **corner**, top |
| The same, when the lines must draw a tight rectangular corner | **5** | side, half way, **corner**, half way, top |
| Top and bottom differ (wraps the woofer, one-surface speaker) | **5** | bottom, lower corner, side, upper corner, top. Each corner has its own angle |
| No symmetry | **8** | all the way round |
| Multicell, multiple-entry | not covered | treat each cell as its own horn first |

```powershell
.venv\Scripts\python.exe tools/handle_lines.py --h 80 --v 50
.venv\Scripts\python.exe tools/handle_lines.py --h 80 --v 50 --mouth 414 280
```

## Where the diagonal goes

1. **No horn yet:** corner of the coverage goal, `tan(corner) = tan(V/2) / tan(H/2)`.
2. **Horn exists:** corner of its mouth, `tan(corner) = mouth height / mouth width`. This wins over 1.
3. **Along the wall:** 45 at the round driver exit, moving smoothly to the corner angle by half the wall length, then constant.

| Goal H x V | 90 x 90 | 60 x 40 | 90 x 60 | 80 x 50 | 90 x 40 |
|---|---:|---:|---:|---:|---:|
| Corner | 45 | 32 | 30 | 29 | 20 |

FAV-013 has an 80 x 50 goal (29) and a 414 x 280 mm mouth (34). Its real corner is at 34 (M). The 45 line ends at 137 of 140 mm height, almost on the top edge.

## Steps

1. Name the symmetry. Take the line count from the table.
2. Get the angles from the calculator. Use the mouth size if the horn exists.
3. For a finished quarter horn use the ready type `record_handles_corner_v1` (three lines, diagonal on the corner). For anything else blend with `tools.handle_lines.weights`. It has no crease at H and V, and a corner of 45 gives the `record_handles_v1` law exactly.
4. **Listen on the same angles.** Add a beam-width cost at every diagonal: `handle_search.py --diag --diag-at CORNER --diag-max 3`. See the trap below.
5. Check the radius (12.7 kHz). Under 23 mm mean radius the diagonal is weak, not useless: drop it there first if solves are tight. Five lines only from 41 mm outward.
6. Count solves before you start: `1 + lines x (places + 2)` just to measure every handle once. Three lines with five places take 22, five lines 36. The cap is 60.
7. Slice it with `tools/horn_sections.py` and look.
8. **Start with 3. Go to 5 only when** the search has stalled, the leftover wobble sits between the lines, and a test nudge on the new lines predicts at least 0.25 degrees less wobble. Add them in the outer half only: with five places that is 8 more handles.

## Traps

- **Moving the 45 point alone does nothing.** Today's three functions (round, oval, square) make exactly the same shapes wherever the middle point sits (C, rank 3 of 3). The blend itself must be stretched so that it peaks at the corner.
- **Use 3 or 5, not 4.** Four evenly spread lines put none on the corner. On a tight corner 4 lines are hardly better than 3, or worse.
- **The score does not hear the diagonal.** `home_w1_12k7_v1` sees H and V only. On the working FAV-013 the beam holds ±2.4 in H and ±2.0 in V but ±5.1 at 40. The search guard sat at 45 and allowed 5, and the horn ended at 4.9 (M).
- **The outer skin folds first at tight corners** when a corner handle near the driver moves out. Use `outer_offset: grid` and check.
- **Do not take the corner from local width and height near a waisted throat.** That gives 30 where the real shape wants 43 (L24 horn, 65 mm deep, M). The rule above starts at 45 for this reason.
- **Decide what the beam should do between H and V.** Our horns make an oval beam: at 35 degrees around the axis they are within 1 to 4 degrees of an oval through their H and V widths (M). A rectangular beam would need its own target. Until the owner asks, ask only for a steady width there.

## Why these numbers

**How well lines describe a rounded rectangle**, worst error in % of half height, 80 x 50 (C):

| Corner | 3 lines, 45 | 3 lines, corner | 4 lines, corner | 5 lines, even | 5 lines, corner |
|---|---:|---:|---:|---:|---:|
| oval (exponent 2) | 4.0 | 0.7 | 0.1 | 0.3 | 0.0 |
| soft (3) | 8.2 | **1.6** | 0.6 | 1.7 | 0.1 |
| tight (4.5) | 17.4 | 6.1 | 5.0 | 1.7 | **1.1** |
| very tight (8) | 27.7 | 12.9 | 13.7 | 4.5 | 4.3 |

So three lines with the diagonal on the corner do the work of five evenly spread ones, up to a soft corner. A handle on a finished horn only adds a change to a corner that is already there, so 3 is the normal case even on tight corners (I).

**On our five handle horns** the rule cuts the average worst slice error from 1.2-5.0 mm (fixed 45) to 0.3-2.7 mm (M, 3 lines).

**What the sound can use.** A pattern with `m` lobes around the axis travels only where `k x radius` exceeds the first zero of `J_m'`. `n` lines carry up to `m = 2(n - 1)`.

| Lines per quarter | Lobes | Needs k x radius | Mean radius at 8 / 12.7 / 16 kHz |
|---:|---:|---:|---:|
| 2 | 2 | 3.05 | 21 / 13 / 10 mm |
| 3 | 4 | 5.32 | 36 / 23 / 18 mm |
| 5 | 8 | 9.65 | 66 / 41 / 33 mm |
| 7 | 12 | 13.88 | 95 / 60 / 47 mm |

Our 72 test solves show the same step (M). Effect of 1 mm of the four-lobe (square) shape against the two-lobe (oval) shape: 0.2 below 2, 0.3 from 2 to 4, 0.65 up to 5.3, then about 1.0 to 1.3 from 5.3 to 12. Six and eight lobes were never solved. This is an upper limit, not a need.

**Listening angle.** On eight solved horns a listener at 35 came within 0.3 degrees of the worst wobble anywhere around the axis. At 45 it missed up to 0.9, with H and V alone up to 4.6 (M).

## Sources

| Source | What it says | Limit |
|---|---|---|
| [Harman US 9,924,249](https://patents.google.com/patent/US9924249B2/en), claims 2 and 9 | Coverage set independently in at least three planes: H, V and one oblique. More planes allowed | No angle for the oblique plane, no upper number, no measurements |
| [Keele US 4,580,655](https://patents.google.com/patent/US4580655A/en) | Walls follow the line of sight from the source to the edge of the target area | For elevation planes. Using it for the diagonal is our step |
| [US 8,548,184](https://patents.google.com/patent/US8548184B2/en), claim 1 | The other way: H and V curves only, a smoothest-surface rule fills the rest | The diagonal is then a by-product |
| [COMSOL pipe acoustics](https://doc.comsol.com/6.4/doc/com.comsol.help.aco/aco_ug_pipe.12.18.html) | Threshold for patterns around a round pipe, 3.05 for two lobes | Straight hard pipe, not a flaring horn. Higher values calculated by us |
| [Bellows and Leishman 2023](https://dael.euracoustics.org/confs/fa2023/data/articles/000427.pdf) | Pattern detail finer than about `k x source radius` does not reach the far field | Musical instruments and voice |
| ATH published 80 x 60 seed ([local copy](../../research/ATH_PUBLISHED_SEEDS_80x60_2026-11-16.md)) | A working design tool shapes the wall angle with high powers of the angle around the axis, so more than an H-V blend | Practice, no reason given |

**No source found gives the angle of the diagonal or the best number of lines for a horn.** The corner rule and the counts are ours.

## Open

- Does the moved diagonal beat 45 in a real search? Same horn, same budget, one search each.
- Do five lines in the outer half pay for their extra solves?
- Lines for multicell and multiple-entry horns.

Log: [spline ledger L28](../../evidence/spline_handles_2026-12-26/LEDGER.md). Tests: `tests/test_handle_lines.py`.
