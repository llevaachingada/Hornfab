# Rev 6.2 finalist review (Lane B) - horn-side, speaker promotion pending

Lane B, 2026-12-12. This is the review half of B's build packages (plan §7.4). It states what each
finalist is, what the stored evidence supports, and what is still missing. **No speaker-level winner
exists yet**: Queue 2 is blocked on the S3 smoke, so every "promoted as a speaker" statement here is
provisional and names the installed check that has not run.

Promotion rule being applied (plan §6, line 125): both angle windows valid, worst-plane wobble
**<= 3.0 deg (Home)** or **<= 4.0 deg (Compact)**, and a full-model installed check. W1 terms are the
official Home measurement (profile `816cb3e56efdf5dd`); F is the `home_w1_v1` search fitness and is
never ranked against `J_v11`.

## Home finalists (500 mm class, XO 900)

| rank | design | F | J_v11 | H mean/rms | V mean/rms | worst | W x H x D (mm) | wobble gate (<=3.0) |
|---:|---|---:|---:|---|---|---:|---|---|
| 1 | `e914a2d42736` | 0.5896 | 2.2100 | 76.36 / 1.79 | 50.30 / 1.70 | **1.791** | 465.8 x 311.3 x 286.2 | **PASS** |
| 2 | `0e53d881a4a2` | 0.5997 | 2.2580 | 76.46 / 1.82 | 51.03 / 1.72 | 1.824 | 466.2 x 310.6 x 280.2 | PASS |
| 3 | `2ce83d8cfd0d` | 0.6078 | 2.1678 | 76.80 / 1.84 | 50.24 / 1.77 | 1.842 | 462.6 x 311.7 x 283.5 | PASS |
| 4 | `ad0f100fd1c8` | 0.6079 | 2.1852 | 77.37 / 1.83 | 50.37 / 1.80 | 1.832 | 465.8 x 310.2 x 280.1 | PASS |

Run `runs/20261211T144842Z-screen-f95f7c` (`hyb_ba_fit`, 250 valid, 0 refusals). All four sit inside
the product box (500 x 390 x 300), inside both corridors (H 75-85, V 45-55) and 1.79-1.84 deg from
one constant angle in both planes - this is the only lineage in the campaign that is comfortably
inside every horn-side gate.

**Review.** `e914a2d42736` is the Home finalist: best F (0.5896), best wobble (1.791), H/V means
76.36 / 50.30. Its lead over the other three is inside the 0.11 deg Home "smallest meaningful wobble
change" (plan §6), so the four are one design class, not a ranking; pick the leader for the package
and keep the others as fallbacks. What is **not** established: the installed (speaker) check, the
SYS-18 null count at the crossover, and low-frequency loading (the plan's loading note applies to
`7b8c`/`0523`, not to these). Nothing here is a speaker claim.

## Compact finalists (XO 900, 345/350/260 soft envelope)

| rank | design | F | J_v11 | H mean/rms | V mean/rms | worst | W x H x D (mm) | wobble gate (<=4.0) |
|---:|---|---:|---:|---|---|---:|---|---|
| 1 | `11f1bdb1a69f` | 1.4512 | 4.9987 | 78.99 / 4.27 | **55.07** / 4.25 | 4.275 | 347.9 x 346.3 x 252.3 | **FAIL** (V 0.07 outside corridor too) |
| 2 | `0bd4e9795ca3` | 1.4569 | 4.7148 | 79.66 / 4.35 | 54.54 / 4.17 | 4.352 | 347.5 x 345.7 x 252.6 | **FAIL** |
| 3 | `284dd1a741e9` | 1.6486 | 4.9863 | 77.81 / 5.02 | 54.44 / 4.64 | 5.022 | 346.3 x 279.2 x 213.2 | **FAIL** |

Runs `runs/20261212T033943Z-screen-e1d1be` (CL-1, 200 valid) and `runs/20261212T060645Z-screen-54599b`
(CL-3, 200 valid, 0 refusals).

**Review.** The compact lineage **has no design that passes the 4.0 deg promotion gate**: the best
two are 4.27 and 4.35, and CL-3's shallow-and-wide shape is at 5.02. All three pass the *entry* test
(mean angles inside the speaker gate |H-80|, |V-50| <= 5), which is enough to enter Queue 2 but not
to be promoted. CL-1 is a converged incumbent (last 100 moved F by 0.020 and the worst plane not at
all) and CL-3 is still improving but on a wobblier branch. Consequence: a compact **build package**
cannot be finalised from these three. The compact route needs a new feature (throat/entry/mouth
geometry), not another CMA segment on the same controls, which is what section 4a already directs.

`11f1bdb1a69f` is 0.006 F better than `0bd4e9795ca3` but its V mean (55.07) is 0.07 deg outside the
45-55 corridor; the strictly eligible choice is `0bd4e9795ca3`. Either is an acceptable *candidate*
for a first installed solve; neither is a promotion.

## What this review does not establish

- No installed speaker solve, no `L_spk`, no SYS-18 null count: Queue 2 is blocked on S3, so the
  plan's "lower L_spk by more than the measured error" test has not been applied to any of the seven
  designs above.
- No cabinet, crossover or driver part numbers: those belong to the speaker packages and depend on
  the installed results.
- No replicate solves: every number is one GPU solve. Differences under the plan's 0.11 deg Home
  noise floor are not rankings.

## Build-package status (plan §7.4)

| item | state |
|---|---|
| horn CAD and print split | **drafted** - `build/GEOMETRY_PACKAGES.md` (three designs; CAD route is the existing `export_solid.py`: B-spline inner sheet -> 3 mm offset outer -> 8 mm/118 mm OD driver flange -> quarter/half mirror -> STEP/STL -> sections at `--bed-mm`; split proposal 4 quarters for the compacts, 2 halves for the Home at bed 330; all cuts on the x=0 / y=0 symmetry planes; **the export has not been run**, no STEP/STL exists) |
| cabinet drawing | **open** - needs the installed/speaker result |
| woofer and compression driver part numbers | **open** - the stored mesh has no driver bolt pattern and the export plate has no holes; the campaign box is 12-inch (`12PR300` per the speaker lane's box selector) but the package needs the final BOM |
| crossover starting settings | **open** - XO 900 is the scored crossover; starting filter settings follow the installed curves |
| predicted curves, gaps stated | **drafted** - `build/PREDICTED_CURVES.md` + `build/curves/*.csv` (on-axis relative, H/V -6 dB beamwidth, balloon DI at 24 frequencies for the Home leader and both compact candidates; screen-class only, no crossover/EQ/installed model) |
| step-by-step prototype measurement plan | **drafted** - `build/MEASUREMENT_PLAN.md` (bench sequence, on-axis phase alignment at fc, polar/DI caveats, crossover and null check, repeatability, and what the bench cannot establish) |

Record defects the geometry pass found and did not paper over: the compact realised width is 2.49 /
2.88 mm over the brief's 345 mm inner-mouth soft envelope (still inside the 355.6 mm owner limit);
`mesh_meta.result.n_dof` is null; `record_digest` is `not_recorded`; the mesh sha256 is not recorded;
the Home `run.json` still says `status: running`. All four record fields should be fixed before a
build release; none changes the geometry.

Read `build/GEOMETRY_PACKAGES.md` and `build/MEASUREMENT_PLAN.md` beside this file; they are the two
geometry/bench halves B can complete without Queue 2.
