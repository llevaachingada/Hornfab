# Evidence ledger: wave first, wall second

Append only, newest **last**. Correct an old entry with a new dated line. Numbers need a path. Everything here is simulation on round (axisymmetric) horns in an endless flat baffle with a flat 36 mm driver disc, unless an entry says otherwise.

## L1 - 2026-12-29 00:05 ET - Repo check
- **Found:** gradients were deferred on 2026-12-11 (`docs/plan/HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md`, C4 and 13.5) because they "need BEAT shape derivatives with singular terms, fixed-topology morphing in every generator, a smooth W1 surrogate". Since 2026-12-26 the handle family has a fixed point grid and `handle_search.py` works on a linear pressure model. So two of the three reasons are gone.
- **Found:** "Monge-Ampere freeform wall" is an old open idea (`docs/plan/12_RESEARCH_BASIS.md` section 9, bet B3). Never tried.
- **Landing place for a new shape:** a point grid in `canonical_record_v2`, then handles (`record_handles_v1`, `record_handles_lip_v1`). End scores follow the start: 0.80 and 1.43 from good parents, 1.95 from a poor one (spline ledger L18). New starts are what is missing.

## L2 - 2026-12-29 00:08 ET - Outside research
- One agent, web only: [research/outside_report.md](research/outside_report.md). The parent's own search added objective-first photonics, seismic wavefield reconstruction and the adjoint formula papers.

## L3 - 2026-12-29 00:10 ET - Test solver for round horns
- **What:** NGSolve finite elements inside, exact outgoing spherical waves outside. `scripts/axi2.py`.
- **Checked:** against a mesh 7 times finer: beam width within 0.2 deg at 12.7 kHz and 0.01 deg below, throat impedance within 0.004, radiated power equals input power to 4 digits (`scripts/t2.py`). About 0.4 s per horn for 13 frequencies with the wall map.
- **Mistakes on the way:** two integration rules did not follow the element edges. Results changed with the mesh until fixed. No number from before the fix is used.

## L4 - 2026-12-29 00:11 ET - The wall map from two waves is exact
- **How:** `scripts/t3.py`. Smooth bump of 0.2 mm on a flared wall, real re-solve against the prediction from outgoing wave x returned wave.
- **Result:** 0.01 % error at 1 and 4 kHz, 0.2 to 0.3 % at 12.7 kHz, for bumps away from the driver edge. Throat impedance map equally good. Bumps that move the driver edge itself are outside the formula (3 to 19 %).
- Whole chain, seven wall knobs to dB at ten angles: 0.1 to 1 % on most knobs; worst 14 % for the length of a cone (`scripts/t6b.py`).

## L5 - 2026-12-29 00:12 ET - E1, the literal idea: fails, as the owner expected
- **How:** `scripts/e1.py`. 80 deg beam from outgoing waves, energy line from the 40 deg edge, leak through it.
- **Result:** 3 to 8 % beyond 100 mm at 12.7 kHz, 29 % at 25 mm; 20 to 50 % everywhere at 1 and 2 kHz. Table in FINDINGS.
- **Verdict:** use the picture for the outer horn at high frequency only.

## L6 - 2026-12-29 00:14 ET - E2, wave and wall together, one frequency: works
- **How:** `scripts/wavefit.py`, `t5.py`. Sum of simple spherical waves, 7 wall numbers, no solver, about 5 s. On a fixed wall the wave sum matches the solver within 0.02 dB to 8 kHz and 0.3 dB at 12.7 kHz (`t4b.py`).

| Frequency | start | after the fit, checked by the solver | leak left |
|---|---:|---:|---:|
| 1.5 kHz | 93 deg | 79 deg | 1.7 % |
| 4 kHz | 56 | 78 | 1.8 % |
| 8 kHz | 49 | 63 | 5.9 % |
| 12.7 kHz | 43 | 70 | 4.8 % |

Target 80 deg. The two upper runs stopped early; not tuned further.

## L7 - 2026-12-29 00:15 ET - E3, one wall for seven frequencies by the wave fit
- **How:** `scripts/t7a.py`, 1.3 to 12.7 kHz, four textbook starts, about 45 s each. Checked at sixth octaves from 1.6 kHz.

| Start | before | after | H at 12.7 kHz |
|---|---|---|---:|
| cone | 74 +-20.8 | 77 +-7.3 | 65 |
| hyperbola | 68 +-13.1 | 77 +-8.0 | 65 |
| exponential | 68 +-24.4 | 72 +-11.4 | 61 |
| pinched | 71 +-17.9 | 73 +-24.8 | 20 |

- **Verdict:** a useful rough start in three of four cases, worse in one. Not a finished horn.

## L8 - 2026-12-29 00:16 ET - Send the wave back: two families, the start decides
- **How:** `scripts/land.py`, 9 wall angles plus length, least squares with the wall map, target 80 deg, 11 frequencies from 1.26 kHz, mouth at most 340 mm. Checked at sixth octaves from 1.6 kHz.

| Start | solves | end | at 12.7 kHz | narrowest |
|---|---:|---|---:|---:|
| cone | 22 | 78.8 +-4.0 | 72 | 36 mm |
| hyperbola | 17 | 78.6 +-3.8 | 72 | 36 |
| exponential | 23 | **79.0 +-3.0** | **80** | 32.5 |
| pinched | 15 | **79.2 +-2.8** | **80** | 28.2 |
| wave fit from cone | 11 | 78.7 +-3.9 | 72 | 36 |
| wave fit from hyperbola | 13 | 78.6 +-3.8 | 72 | 36 |
| wave fit from exponential | 16 | 78.7 +-3.8 | 72 | 36 |
| wave fit from pinched | 29 | **79.2 +-3.0** | **80** | 28.2 |

- **Verdict:** two end families only: without a waist (72 deg at 12.7 kHz) and with a mild waist (80 deg). The wave fit saved about half the solves from the cone, a quarter from the hyperbola, and none from the pinched start. It found no third family.
- **Against it:** one waisted result has almost no throat loading at the low end (0.07 and 0.00). The score did not ask for loading. The exponential one keeps 0.65.
- First five random starts: four land in the same two families, one gets stuck in a small mouth (cost 28 against 5.5 and 7.0).

## Next (as of 2026-12-29 00:20 ET)
1. Random starts for 80 and 50 deg are running (`land.py`).
2. Read the downloaded papers at the source: objective-first, wavefield reconstruction, adjoint BEM formula, flow-line patent.
3. **The test that decides option B:** the same wall map on a real 3D horn of ours (FAV-013 grid from `configs/h12_fav13.yaml`) with the pinned Bempp check solver on CPU, against real handle moves.
4. Then options, costs, gates and the runbook.

## L9 - 2026-12-29 00:25 ET - Random starts correct L8: more than two families
- **How:** `scripts/land.py`, 23 of 28 random starts finished so far, same score. Raw table `data/land_80_random_partial.txt`.
- **Result:** 13 of 23 end at cost 5.5 to 5.9 with 76 to 80 deg at 12.7 kHz, but in several shapes: depth 128 to 187 mm, narrowest 18 to 34 mm, throat resistance floor 0.24 to 0.71. Four end in the family without a waist (7.0). Two deep ones at 7.3 and 8.6. Four get stuck with a small mouth (28 to 56).
- **Best so far:** `random13`, 79.8 +-2.3, 80 at 12.7 kHz, depth 128 mm, narrowest 34 mm.
- **Correction to L8:** "two end families only" was wrong. Eight starts were too few to see the rest.
- **Meaning:** shapes with the same beam differ a lot in depth, waist and loading. Loading has to be in the score, or it is left to luck.

## L10 - 2026-12-29 00:50 ET - Round tests closed: final counts, and a correction to L9
- **Correction to L9:** its counts were wrong. Of the 23 starts seen then, 12 (not 13) ended at 5.5 to 5.9 and 5 (not 4) in the family without a waist.
- **Final, 28 random starts for 80 deg** (`data/land_80_random.txt`): 13 end at 5.50 to 5.91 (76 to 80 deg at 12.7 kHz), two at 6.2 and 6.4, seven without a waist at 7.02 to 7.04 (72 deg), two deep ones at 7.25 and 8.61, four stuck with a small mouth.
- **50 deg target** (`data/land_50_named.txt`, `land_50_random.txt`, 24 starts, mouth at most 380 mm): 17 starts end at the same cost (88.9 to 89.9) with the same beam, 44 +-6 deg: 34 deg at 3 to 3.6 kHz, 48 at 12.7 kHz. Two more end within 2 % of it, five end worse.
- **Why:** I asked for 50 deg from 1.26 kHz, but a flat 380 mm mouth can hold 50 deg only from about 1.5 kHz (C). The fit trades the middle for the low end. The 50 deg runs say nothing about the method; they say the target must respect the mouth size.

## L11 - 2026-12-29 00:52 ET - 3D: the wall map holds on FAV-013
- **Horn:** the FAV-013 grid from `spline_handles_2026-12-26/configs/h12_fav13.yaml`, project mesher, quarter model, 6 elements per wavelength.
- **How:** `scripts/three_d/solve3.py` uses the pinned Bempp check solver's own operators with one more right-hand side: a point source at the listening position. 14 returned waves cost under 0.1 s after the one solve.
- **Checks:** same answer as the package's own solve within 0.004 %. Driver-to-listener against listener-to-driver: 0.1 % at 1 kHz, 1 to 3 % of the loudest angle at the top.
- **Speed:** a scratch assembly (`fast3.py`, CPU, not project code) replaces the slow part. Against the pinned solver at its finest setting it is within 0.04 dB; the default setting itself is 0.1 to 0.2 dB off, because the wall is only 5 mm thick (`data/fast_vs_bempp.txt`).
- **Map against really moved walls** (inner wall and outer shell together, same mesh, solved again): 0.5 to 0.8 % at 1 kHz, 1 to 6 % at 4 kHz.
- **Problem found:** at 8 kHz the plain map was 7 to 9 % off for strong handles and up to 40 % for weak ones. Cause: at 6 elements per wavelength the solver's corner values overshoot by about (k h)^2/16 and slopes are too coarse.
- **Fix:** `map2.py`, `map3.py`: average the overshoot away, smooth the slopes around each corner, use a curved field on each triangle. No extra solve. Miss at 6 kHz 15.4 -> 1.1 % and 4.0 -> 0.8 %; at 8 kHz 6.6 -> 2.0 % and 8.3 -> 1.1 %.

## L12 - 2026-12-29 00:55 ET - Blind test against the archive: one solve predicts 12 GPU probes
- **Test:** `h12_fav13` spent 12 GPU solves on +2 mm handle probes. Predict all 12 scores from one CPU solve of the host on the other solver (`testA.py`, `data/blind_test_12_handles.txt`).
- **Result:** correlation 0.999, slope 0.98, typical miss 0.012 where the probes changed the score by 0.27. With the plain map 0.989, 0.90 and 0.047.
- **First optimizer step of the archive** (handles to 4 mm): solved change -1.375, predicted -1.305. Later steps (to 6 mm): about 88 % of the real change.
- **Host score:** 2.784 here against 2.924 in the archive. Two solvers, two meshes. Changes agree far better than absolute values.
- **Verdict:** the probing solves are not needed. Option B works on a real 80 x 50 horn of ours.
- **Later the same night, with the sharper map** (`data/map_vs_moved_wall_4k.txt`, `_8k.txt`): miss 0.3 to 0.7 % at 4 kHz and 1.1 to 2.4 % at 8 kHz for five wall movements.

## L13 - 2026-12-29 01:00 ET - First free-wall step on FAV-013: 2.78 -> 0.63 in one step (real solve)
- **What:** 50 smooth handles (10 places along the wall x 5 around it) instead of 12, wall movement limited to about 3 mm, front edge fixed. The step is computed from the one base solve (`step.py`), then the new wall is meshed again by the project's mesher and solved (`sweep3.py`).
- **Result** (score `home_w1_12k7_v1`, 23 frequencies, Bempp operators on CPU):

| Horn | solves used | score | H | V | H at 8 / 9 / 10 / 11.3 / 12.7 kHz | lowest Re z, 0.8-5.6 kHz |
|---|---:|---:|---|---|---|---:|
| FAV-013 | 1 | 2.784 | 73.0 +-8.18 | 48.2 +-4.41 | 71 63 53 51 48 | 0.63 |
| predicted | | 0.578 | 75.3 +-1.53 | 48.4 +-1.80 | | 0.53 |
| **`ff1`, solved** | 2 | **0.628** | 75.3 +-1.92 | 48.7 +-1.77 | 76 78 73 74 66 | 0.53 |

- **For scale:** the archived 12-handle search on the same horn (GPU, `h12_fav13`) went 2.924 -> 1.549 after 14 solves and stopped at 1.049 after 31. The two solvers differ by 0.14 on the host, so compare the drops, not the last digit.
- **Not fair in one point:** 50 handles against 12. That is the point of the method: a handle costs nothing.
- **Against it:** the horn keeps FAV-013's front edge (corners 73 mm ahead) and trench (36 %), which break the owner's shape rules. Next run starts from the working horn that meets them.
- Not yet checked between the 23 frequencies.
- **12.7 kHz, finished 01:02 ET** (`data/map_vs_moved_wall_12k7.txt`): plain map 24 to 67 % off, sharper map 3.2 to 5.3 %. So at the very top the map is a good compass, not a ruler: always solve the new horn again.

## L14 - 2026-12-29 01:05 ET - The working horn (spline ledger L24): 0.755 -> 0.523 in one step (real solve)
- **Start:** `w24`, the project's best FAV-013 (`h15_fav13`, solve 40, archive score 0.762 after 41 GPU solves). Rebuilt from its stored handles (`scripts/three_d/w24.py`), solved here: 0.755. The archive called its 15 handles used up on this horn: 33 more solves with wider limits gave 0.71 (spline ledger L26).
- **Step:** 60 wall fields and 3 front-edge fields, at most 3 mm (4.5 mm where two add up), owner's shape rules in the fit (`scripts/three_d/step4.py`). Loading asked up to 0.7 from 826 Hz.

| Horn | score | H | V | H at 8 / 9 / 10 / 11.3 / 12.7 kHz | lowest Re z (at 826 Hz) | 45 deg wobble | corner ahead of top | worst bulge |
|---|---:|---|---|---|---:|---:|---:|---:|
| `w24` solved | 0.755 | 76.9 +-2.27 | 53.6 +-2.25 | 79 80 78 78 67 | 0.39 | 4.8 | 2.0 mm | 0 % |
| `w25` predicted | 0.526 | 76.4 +-1.53 | 53.5 +-1.59 | 77 77 76 79 70 | 0.45 | 5.4 | 1.6 | 1 % |
| **`w25` solved** | **0.523** | 76.4 +-1.50 | 53.6 +-1.59 | 77 77 76 79 70 | **0.46** | **5.4** | 1.6 | 1 % |

- **Verdict:** beam steadier and loading up at the same time, with two solves. The prediction was right to 0.003.
- **Miss:** the 45 degree wobble is 5.4, over the owner's limit of 5. The guard in the fit was too soft. Next step uses a firm one.
- Not yet: check between the 23 frequencies, GPU solver, woofer, box, real driver.

## L15 - 2026-12-29 01:12 ET - Why the old search got stuck: too few handles, not too little room
- **Test** (`scripts/three_d/count.py`, `data/handle_count_w24.txt`): the one solve of the working horn, the same rules, one step of at most 3 mm, only the number of handles changes. Predictions, not solves.

| Wall handles (+ 3 at the front edge) | places x around | predicted score |
|---:|---|---:|
| 12 | 4 x 3 | 0.692 |
| 18 | 6 x 3 | 0.670 |
| 24 | 8 x 3 | 0.621 |
| 30 | 6 x 5 | 0.563 |
| 40 | 8 x 5 | 0.513 |
| 60 | 12 x 5 | 0.491 |
| 80 | 16 x 5 | 0.466 |
| 120 | 20 x 6 | 0.444 |

- **Fits the archive:** with 15 handles and wider limits the GPU search found 0.71 in 33 solves (spline ledger L26). The map says 0.69 from one.
- **More functions around the horn help more than more places along it:** 18 -> 30 handles by going from 3 to 5 around gives -0.107, 18 -> 24 by adding places gives -0.049.
- **For the handle guide on main** (`docs/knowledge/typologies/handle_lines_guide.md`): its rule "start with 3 lines, go to 5 only when stalled" saves solves. With the wall map there are no solves to save, so start with 5.
- Gains flatten after about 60. More handles also make finer ripples, which are harder to build.

## L16 - 2026-12-29 01:13 ET - Working horn, second step: 0.441, loading back over 0.5, all shape rules met (real solve)
- **Step from `w25`:** same 63 fields, firm guard on the 45 degree wobble, loading asked up to 0.7 from 826 Hz with medium weight. Third solve on this horn.

| Horn | score | H | V | H at 8 / 9 / 10 / 11.3 / 12.7 kHz | lowest Re z (at 826 Hz) | 45 deg | 35 deg | corner ahead of top | worst bulge |
|---|---:|---|---|---|---:|---:|---:|---:|---:|
| `w24`, start | 0.755 | 76.9 +-2.27 | 53.6 +-2.25 | 79 80 78 78 67 | 0.39 | +-4.8 | | 2.0 mm | 0 % |
| `w25` | 0.523 | 76.4 +-1.50 | 53.6 +-1.59 | 77 77 76 79 70 | 0.46 | +-5.4 | | 1.6 | 1 % |
| `w26` predicted | 0.454 | 76.5 +-1.27 | 53.9 +-1.39 | 77 77 76 79 72 | 0.51 | +-4.6 | | 1.4 | 2 % |
| **`w26` solved** | **0.441** | 76.5 +-1.20 | 53.9 +-1.36 | 76 77 76 79 72 | **0.52** | **+-4.6** | +-4.7 | 1.4 | 2 % |

- 35 degrees around the axis is the horn's real corner direction (new handle guide on main), so it is listened to from now on. It costs no extra solve.
- **The price of loading**, read from the solve of `w25` (predictions, `trade2.py`):

| Lowest Re z at 826 Hz | 0.43 | 0.51 | 0.58 | 0.60 |
|---|---:|---:|---:|---:|
| score | 0.430 | 0.454 | 0.521 | 0.570 |
| H / V wobble | 1.11 / 1.34 | 1.27 / 1.39 | 1.58 / 1.50 | 1.76 / 1.54 |

- **Running:** dense check of `w26` (22 frequencies between the search points, 8 elements per wavelength above 9.1 kHz, 12 directions around the axis).

## L17 - 2026-12-29 01:18 ET - The strong waist is not needed (predictions from the solve of `w26`)
- **Why:** the waist near the driver (top and bottom centre, 66 mm from the driver) was 39 % in L24, 44 % in the archive's L26 and 47 % in `w26`. The owner has not said yes to it (ACTIVE_STATE, question 1).
- **Test:** the same next step with a limit on the waist (`step4.py --pinch`).

| Waist limit asked | waist reached | predicted score | H at 12.7 kHz | lowest Re z |
|---:|---:|---:|---:|---:|
| none | 51 % | 0.424 | 74 | 0.58 |
| 40 % | 40 % | 0.420 | 74 | 0.58 |
| 30 % | 30 % | 0.418 | 74 | 0.57 |
| **20 %** | **22 %** | **0.415** | 74 | 0.56 |
| 10 % | 16 % | 0.447 | 73 | 0.55 |
| 0 % | 15 % | 0.617 | 72 | 0.56 |

- **Verdict:** down to about 20 % the waist costs nothing. It was a side effect of having few handles. The 20 % version is `w27`, being solved for real now.
- `ff_w26.yaml` passes the project's dry run, size policy, shape check and section check (no warning).

## L18 - 2026-12-29 01:20 ET - Textbook start: one good step, one bad step
- **Start `os1`:** in no archive. Side and top walls are hyperbolas with 40 and 25 degree ends (the flow lines of a round disc, the oblate spheroidal waveguide), roll of 60 mm at the mouth, 466 x 311 mm, 181 mm deep, flush front edge (`start3d.py`).

| Horn | score | predicted | H | V | H at 8 / 10 / 12.7 kHz | lowest Re z |
|---|---:|---:|---|---|---|---:|
| `os1` | 6.457 | | 72.6 +-5.7 | 53.3 +-20.3 | 69 66 56 | 0.36 |
| `os2`, moves to 8 mm | 2.714 | 2.429 | 76.6 +-3.2 | 56.3 +-8.8 | 78 76 67 | 0.39 |
| `os3`, moves to 6 mm on top | **3.733** | 1.966 | 75.7 +-7.8 | 58.5 +-8.5 | 78 81 **40** | 0.47 |

- **What went wrong in `os3`:** the beam at 12.7 kHz fell to 40 degrees, predicted 75. Two causes: 6 mm is nearly a quarter of a wavelength at 12.7 kHz (27 mm), and to save time only 2 frequencies above 8 kHz were solved.
- **Rule from now on:** all 23 frequencies in every step. Move limit 2.5 mm near the driver, growing with distance (6 % of it), as the new handle-scaling note on main proposes. A step that comes out worse is rejected.
- **What the step was trying to do:** V is 77 degrees at 1.8 kHz. The fit answers by pulling the top edge forward, from 183 to 205 mm. The working horn has 229. The method finds the same cure by itself.

## L19 - 2026-12-29 01:23 ET - Fine check of `w26`: the gain is real between the search points
- **How:** 22 frequencies halfway between the 23 search points, the top four again with 8 instead of 6 elements per wavelength, 12 directions around the axis (`dense4.py`, `denseread.py`, `data/dense_w26.txt`).

| `w26` | score | H | V | lowest Re z |
|---|---:|---|---|---:|
| 23 search points | 0.441 | 76.5 +-1.20 | 53.9 +-1.36 | 0.52 |
| all 45 points | **0.432** | 76.4 +-1.14 | 53.8 +-1.35 | 0.52 |

- **Mesh:** H at 12.7 kHz 72.2 with 6 and 71.9 with 8 elements per wavelength. Same within 0.4 degrees at all four.
- **Weak spot:** the diagonal. Around the axis, 1.6 kHz up: 0: +-1.3, 20: +-3.7, 30: +-4.8, 35: +-5.1, **40: +-5.3**, 45: +-5.2, 60: +-4.5, 90: +-1.5. The limit of 5 holds on the search points only (4.6). L24 has +-5.1 at 40, so it is no worse than before, but not fixed.

## L20 - 2026-12-29 01:28 ET - `w27` solved: 0.424. And a correction: its waist is NOT half as strong
- **`w27` solved:** 0.424 (predicted 0.415), H 76.4 +-1.07, V 53.9 +-1.33, 72 at 12.7 kHz, lowest Re z 0.56, 45 degrees +-4.6, 35 degrees +-4.6, corner 1.0 mm ahead, no warning.
- **CORRECTION of L17:** the project's bulge number fell from 47 to 22 %, and I read that as half the waist. It is not. That number compares the centre with an ellipse through the wall beside it, and that wall moved in too. The dent itself, measured as greatest height minus centre height of the slice (`dents.py`):

| | L24 (`w24`) | `w26` | `w27` |
|---|---:|---:|---:|
| deepest dent at the top centre | 6.3 mm | 9.5 mm | 7.6 mm |
| centre height / greatest height, 66 mm from the driver | 0.80 | 0.69 | 0.75 |

- So L17's table shows only that a *wider, flatter* pinch is free. The question had to be asked again with the dent in mm.
- **Asked again** (`step4.py --dent`, predictions from the solve of `w27`):

| Wish | predicted score | dent | diagonal wobble 45 / 35 | H / V wobble | H at 12.7 kHz | lowest Re z |
|---|---:|---:|---:|---|---:|---:|
| none new, dent at most 6 | 0.377 | 6.3 mm | 4.5 / 4.6 | 0.92 / 1.20 | 74 | 0.58 |
| dent 3 | 0.421 | 3.5 | 4.3 / 4.6 | 1.11 / 1.31 | 73 | 0.55 |
| dent 3, diagonal 3 | 0.417 | 3.6 | 3.0 / 3.0 | 1.18 / 1.27 | 73 | 0.54 |
| **dent 3, diagonal 2** | **0.429** | 3.7 | **2.0 / 2.0** | 1.27 / 1.29 | 72 | 0.54 |
| dent 2, diagonal 2.5 | 0.446 | 2.8 | 2.5 / 2.5 | 1.34 / 1.33 | 71 | 0.54 |

- **Reading:** a smoother throat and a diagonal as steady as H and V cost almost nothing. Nobody had asked for them, because every wish used to cost solves.
- The version with dent 3 and diagonal 2 is `w28`, being solved now.

## L21 - 2026-12-29 01:32 ET - `w28` solved: the diagonal is as steady as H and V, but the dent rule had a hole
- **Solved:** score 0.471 (predicted 0.429). H 76.3 +-1.42, V 53.9 +-1.37, 74 at 12.7 kHz, lowest Re z 0.54, corner 1.1 mm ahead.
- **Diagonal: +-4.8 (L24) to +-1.9 at 45 and at 35 degrees.** This part came out as predicted.
- **Miss:** H at 11.3 kHz is 80 instead of 79 and 74 at 10 kHz, which costs 0.04.
- **Hole in my rule:** I limited the dent at the top and side centre. It went to 3.2 mm there, but the pinch moved to 60 degrees, 7.9 mm deep. L24 has 6.3 mm in one place.
- **New rule** (`step4.py --hull`): stretch a string around every slice; no point of the wall may lie more than a set distance inside it, at any angle.

| From the solve of `w28`, predicted | score | deepest dent anywhere | diagonal 45 / 35 | H / V wobble | H at 12.7 kHz | lowest Re z |
|---|---:|---:|---:|---|---:|---:|
| 4 mm asked | 0.396 | 4.7 mm | 2.1 / 2.5 | 1.18 / 1.19 | 72 | 0.54 |
| **2 mm asked** | **0.429** | **3.0 mm** | 2.0 / 2.5 | 1.31 / 1.23 | 71 | 0.51 |

- The second line is `w29`, being solved now. If it holds, it is the horn to hand over: half the dents of L24, everywhere, for no loss.
- **Lesson:** a free wall finds every hole in a rule. Write shape rules for the whole surface, not for two centrelines. This also holds for the project's own bulge check.

## L22 - 2026-12-29 01:37 ET - Textbook start, corrected step: 2.66 -> 1.89 (real solve)
- **`os2` again with all 23 frequencies:** 2.663 (2.714 on 12 frequencies).
- **`os4`, the step taken again from `os2` with the rule of L18** (2.5 mm near the driver, up to 10 % of the distance farther out, all frequencies): **1.885**, predicted 1.775. H 77.0 +-2.2, V 56.2 +-6.0, 72 at 12.7 kHz, 45 degrees +-4.2, corner 1 mm ahead, lowest Re z 0.37. `os3` (3.73) stays rejected.
- **What is left:** V between 1.6 and 2.3 kHz (70 degrees at 1.8 kHz) and loading. Next step predicted 1.29 (`os5`, queued).
- **For scale:** the poor parent of the archive ended at 1.95 after a full handle search (spline ledger L18).

## L23 - 2026-12-29 01:41 ET - Hand-over horn (`w29`) solved: 0.439, steady diagonal, dents half as deep but more of them
- **Solved:** score 0.439 (predicted 0.429). H 76.5 +-1.34, V 53.4 +-1.26, 71 at 12.7 kHz. H at 8 / 9 / 10 / 11.3 / 12.7 kHz: 76, 78, 75, 79, 71. V there: 53, 55, 53, 54, 53.
- **Around the axis:** 45 degrees +-1.9, 35 degrees +-2.5 (working horn +-4.8 at 45).
- **Loading:** lowest Re z 0.51 at 826 Hz (0.39 before). **Side effect:** the hump at 1.4 to 1.6 kHz grows from 1.7 to 1.95. From 2 to 3.5 kHz it comes closer to 1 (1.28 against 1.50 at 2 kHz).
- **Shape:** 466 x 311 x 244 mm outside, corner 1.1 mm ahead of the top, centre bulge at most 5 %, no shape warning.
- **Correction to L21,** which said "half the dents, everywhere". Measured on all slices (`ripples.py`, `bends.py`):

| Slice, mm from the driver | 38 | 50 | 58 | 66 | 74 | 82 | 94 | 108 | 122 | 136 | 150 | 165 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Before, deepest dent (mm) / dips around the slice | 2.7 / 4 | 5.3 / 4 | 6.2 / 4 | 6.3 / 4 | 5.5 / 4 | 4.2 / 2 | 2.4 / 2 | 1.9 / 2 | 2.4 / 4 | 3.5 / 4 | 4.5 / 4 | 5.1 / 2 |
| After | 0.7 / 4 | 2.2 / 4 | 2.4 / 4 | 2.5 / 4 | 2.7 / 4 | 3.0 / 4 | 2.8 / 4 | 1.8 / 6 | 1.3 / 6 | 2.1 / 6 | 2.6 / 6 | 1.3 / 4 |

- **In words:** the pinch near the driver is half as deep. From 80 to 150 mm there are more, shallower dips, and at 150 mm a soft hump in the middle of the top. It is not an oval horn.
- **Bends along the wall** are about as before: tightest 24 mm (26 before), top line 46 mm (65 before), front edge 12 mm (12 before).
- **Config:** `configs/ff_w29.yaml` and `ff_w29_dense.yaml`. Dry run 10,506 triangles, 5,414 dofs. Dense 17,229 triangles, 8,812 dofs, 55 frequencies. Size policy, shape check and section check pass.
- **Next if the look bothers the owner:** a rule on the number of dips, or fewer fields around the horn. Price unknown.

*(Number L24 is left out on purpose. "L24" is the nickname of the working horn, from the spline ledger.)*

## L25 - 2026-12-29 01:47 ET - Textbook start: 6.46 to 1.33, and it holds 77 degrees at 12.7 kHz
- **Chain:** `os1` 6.457, `os2` 2.663, `os3` 3.733 (rejected), `os4` 1.885, **`os5` 1.333** (predicted 1.289). Five solves, one of them thrown away.
- **`os5`:** H 76.7 +-2.05, V 55.0 +-4.49, 77 at 12.7 kHz, 45 degrees +-3.6, 35 degrees +-3.5, lowest Re z 0.36, deepest dent 6.7 mm (at 175 mm), corner 1 mm ahead.
- **What is left:** V is 80 at 1.55 kHz and 65 at 1.76 kHz (hand-over horn: 61 and 54, same mouth, so there is room), and loading below 1 kHz.
- **Next step predicted 1.135.** Not taken. The question "does it work from a start that is not ours" is answered.
- **For scale:** the original FAV-013 scores 2.78, the poor archive parent ended at 1.95 after a full handle search.

## L26 - 2026-12-29 01:47 ET - Independent check of the hand-over horn: agrees within 0.4 degrees up to 4.8 kHz
- **How:** the project's own `run` command on `configs/ff_w29.yaml`, only the frequency list and the solver changed (pinned Bempp instead of the GPU). Its own mesher, its own mesh (2,444 triangles for the quarter), nothing from my scratch code. Solve time 218 s for 4 frequencies.

| Hz | H project / mine | V project / mine | throat z project / mine |
|---:|---|---|---|
| 826 | 81.9 / 81.9 | 106.4 / 106.3 | 0.507-1.199j / 0.513-1.208j |
| 2,000 | 77.1 / 77.0 | 53.1 / 53.0 | 1.275+0.144j / 1.277+0.152j |
| 3,311 | 76.5 / 76.7 | 53.2 / 53.1 | 1.046+0.142j / 1.038+0.149j |
| 4,832 | 75.5 / 75.9 | 52.2 / 52.5 | 0.924+0.032j / 0.915+0.018j |

- **So** the config file, the wall in it, the mesh and the solver chain are right. The loading gain is confirmed (0.51 at 826 Hz).
- **Limit:** same solver library underneath (Bempp kernels), so this checks my assembly, mesh and reading, not the physics model. The GPU solver is the second opinion.
- **An earlier try** on `w28` with the full 12.7 kHz mesh (42,000 triangles) got through none of its frequencies in 13 minutes and was stopped.

- **Second run, 6.2 and 8 kHz:** H 75.9 / 76.2 and 75.3 / 76.4, V 52.7 / 52.5 and 52.3 / 52.8, throat resistance within 0.004. So 0.4 degrees or better up to 6.2 kHz and 1.1 at 8 kHz ([numbers](data/independent_check_w29.txt)).

## L27 - 2026-12-29 01:58 ET - Fine check of the hand-over horn: PASS, 0.439 on all 45 frequencies
- **How:** as in L19 (`dense4.py`, `denseread.py`, [numbers](data/dense_w29.txt)).

| | score | H | V | lowest Re z |
|---|---:|---|---|---:|
| 23 search points | 0.439 | 76.5 +-1.34 | 53.4 +-1.26 | 0.51 |
| all 45 points | **0.439** | 76.3 +-1.33 | 53.3 +-1.29 | 0.51 |

- **Finer mesh** (8 instead of 6 elements per wavelength): at most 0.7 degrees different, at 12.7 kHz (70.4 against 71.1).
- **Nothing hides between the points:** worst new point is 72 at 12 kHz in H and 58 at 1.65 kHz in V.
- **Around the axis, 1.6 kHz up:**

| Degrees from horizontal | 0 | 10 | 20 | 30 | 35 | 40 | 45 | 50 | 60 | 70 | 80 | 90 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Wobble | 1.9 | 3.0 | **4.0** | 3.3 | 2.7 | 2.3 | 2.1 | 2.3 | 3.0 | 2.6 | 1.7 | 1.4 |

- **The wobble moved to where I did not listen.** I asked for steady beams at 35 and 45 degrees, so the worst direction is now 20. It is inside the limit of 5, and better than the working horn (5.1 at 40, spline ledger L28). Same lesson as L21: cover the whole circle. Extra directions cost nothing.
- **Where this lane stops:** the method question is answered. Next is the GPU (plan, stage 0).

## L28 - 2026-12-29 02:53 ET - Stage 0 on the owner's GPU: PASS
- **Before starting:** `runs/.gpu.lock` held by dead PID 36520 (`handle_search c21_fav13`, 01:43:14); `Get-Process -Id 36520` returned nothing and no Julia/BEAT host was alive, so no GPU job was running. `hornlab-search gpu-clean` reported `no project Julia/BEAT processes found`, VRAM baseline 1516 MiB. `HORNLAB_GPU_LOCK=refuse` on both solves. Branch `claude/eloquent-mendel-inyaoo` fetched (`6c2fb2df`) and checked out.
- **Commands and real output:**

```text
.venv\Scripts\hornlab-search.exe run --config docs\evidence\field_first_2026-12-29\configs\ff_w29.yaml --mode screen
  terms (raw): cov=0  rip=0.2573  di=0  dislope=0.4944  flat=0.7902  load=0.3238  penalty=0  total J=0.454298  n_nan=0  DI source=balloon
run OK: seed J=0.454298, 5409 dofs, solve 46.2 s; output C:\Users\hunte\Hrns\hornlab-search\runs\20261229T074646Z-screen-d111b8

.venv\Scripts\hornlab-search.exe run --config docs\evidence\field_first_2026-12-29\configs\ff_w29_dense.yaml --mode screen
  terms (raw): cov=0  rip=0.2547  di=0  dislope=0.5017  flat=0.737  load=0.147  penalty=0  total J=0.46316  n_nan=0  DI source=balloon
run OK: seed J=0.46316, 8804 dofs, solve 216.1 s; output C:\Users\hunte\Hrns\hornlab-search\runs\20261229T074801Z-screen-5d7849
```

- **Reading:** score is `home_w1_12k7_v1` `fit_raw` (the lane's score, not `J_v11`); H and V are `w1_*_mean_deg +- w1_*_rms_deg`; 45 degrees is the −6 dB full width on the interpolated balloon 45° azimuth, mean +- sd over 1.6–12.8 kHz (`field_check.py` cut); lowest throat resistance is `min(Re z_throat)` over 800–5600 Hz (this ledger's band). Both new solves share design hash `5e0c072158b8`.

| Horn | points / dofs | score | H | V | 45 deg | lowest Re z (800–5600 Hz) |
|---|---:|---:|---|---|---|---:|
| Working horn `L24`, dense `e3f715270e27` | 55 / 10101 | 0.762 | 76.6 +-2.25 | 53.4 +-2.30 | 60.1 +-5.0 | 0.43 at 841 Hz |
| `ff_w29`, GPU screen | 28 / 5409 | **0.454** | 76.3 +-1.40 | 53.3 +-1.26 | 60.5 +-1.9 | 0.52 at 826 Hz |
| **`ff_w29_dense`, GPU fine** | **55 / 8804** | **0.463** | **76.2 +-1.42** | **53.3 +-1.31** | **60.7 +-1.9** | **0.56 at 841 Hz** |

- **Against the stage-0 gate in PLAN.md:** score 0.463 is 0.024 from the scratch fine check 0.439 (limit 0.15), clearly better than L24's 0.762, and the 45° wobble 1.9 is under 3. **PASS.** Loading also improved from 0.43 to 0.56; the low-frequency reflection is lower (`|reflection|` mean 0.20 against 0.22 in `field_check.py`). On `field_check.py`'s wider band (700–13000 Hz) the lowest Re z is 0.26 for `ff_w29_dense` and 0.22 for L24, both at 707 Hz.
- **`field_check.py` comparison** (`runs\stage0_field_check.log`, host = L24 dense, best = `ff_w29_dense`): H mean/sd 76.4/2.4 -> 75.9/1.6, V 53.3/2.2 -> 53.1/1.1, 45° 60.1/5.0 -> 60.7/1.9; 12.7 kHz H 66 -> 70, 45° 54 -> 57; DI stays 11–13 dB. The diagonal wobble improvement seen on the scratch solver holds on the GPU.
- **After:** `hornlab-search gpu-clean` killed 2 project Julia/BEAT hosts, VRAM 1538 MiB (baseline 1516 MiB), no `runs/.gpu.lock` left. Peak VRAM during the solves was not sampled.

# Second horn: the wrapped speaker horn (owner, 2026-12-29: "Start wrap051")

## L29 - 2026-12-29 02:18 ET - The horn rebuilt as a half model, and my solvers checked against the archive and the GPU
- **Which horn:** `wrap051` itself exists only on the owner's PC (`runs/wrap_speakers_2026-12-17/`). The PC did not offer its folder to this session. Rebuilt instead, from the recipe in `wrap_speakers.py`: its **parent**, X08 body, lower lip wrapped 60 % round the 10-inch woofer, top and bottom centreline pinched 15 %, spacing 220 mm. 475 x 290 x 188 mm, 70 mm in front of the box (`wrap051`: 466 x 293 x 186).
- **Why a half model:** top and bottom differ, so only left and right mirror each other.

| Check | This session, CPU | Archive or GPU |
|---|---|---|
| Parent, H mean and wobble from 1.6 kHz | 80.3 +-2.9 | 80 +-3.0 |
| Parent, V mean and wobble | 55.1 +-6.3 | 55 +-6.3 |
| Parent, throat resistance near 830 Hz | 0.13 | 0.13 |
| Parent, home score | 2.42 | not stored (`wrap051` 2.43) |
| **Complete speaker** `40a696512195` with the 10-inch box, same mesh, 504 / 898 / 2,016 / 4,032 Hz | horn within 0.15 dB, woofer within 0.55 dB, everywhere down to 20 dB below the peak; phase within 0.5 degrees | GPU solver, test fixture |
| Speaker score chain (`final220.py`), same speaker at 850 and 900 Hz | 2.530773 and 2.877947 | 2.530773 and 2.877947 |

- **The fourth row is new and matters beyond this horn:** it is the first direct comparison of my CPU solver with the GPU solver on one identical mesh.
- **What the speaker score is made of** (`wrap051`, 2.03): crossover loss 1.64, beam penalty 0.40. Loading is not in it. V too wide (56, limit 53) and too unsteady (5.0, limit 2.5) is the whole beam penalty.
- **Complete speaker with the parent, solved here on CPU: J 2.205,** losses 1.434 / 1.634 / 2.013 at 833 / 882 / 980 Hz. Archive, GPU, 2026-12-17: 2.22 and 1.44 / 1.63 / 2.01. So the whole chain (horn, box, woofer, crossover search, score) reproduces December.
- **Does the box bend the horn's beam?** Little: 0 to 4 degrees above 1.5 kHz, up to 8 degrees in V at 1.2 kHz.

## L30 - 2026-12-29 05:05 ET - What one solve of the wrapped horn says (predictions), and two routes
- **New tools** (scratch, `scripts/wrap/`): half model with one mirror plane, 126 wall fields plus 5 front-edge fields (top and bottom free of each other), 13 listening directions, woofer and box clearance inside the fit, exact slopes, so a what-if takes seconds. The wall map also covers the **woofer's** sound and the complete-speaker score with its crossover refit.
- **Side to side is easy:** +-2.9 to about +-0.5 in one step.
- **Up and down is held by the height:** half of the leftover wobble sits at 1.76 and 2 kHz. A 290 mm mouth can hold 50 degrees only from about 1.7 kHz.
- **The crossover loss barely reacts to the horn wall:** 1.45 / 1.65 / 2.02 to about 1.36 / 1.62 / 1.94 for moves of a few millimetres.
- **Speaker score, one step, predicted: 2.21 to 1.82** (`wrap051`: 2.03). Most of it comes from the beam.
- **Loading cannot be found in this body.** One step can gain at most 0.05 (0.13 to 0.17), at a price in beam. A 1-inch exit in a 190 mm deep horn is short.
- **So two routes:** A, same length, beam and speaker first. B, a longer throat: the first 120 mm pulled apart by 40 mm, every slice keeps its shape, mouth and place on the box stay, only the driver moves back above the box.
- **B, first solve: throat resistance at 826 Hz 0.375 instead of 0.127.**

## L31 - 2026-12-29 05:10 ET - A longer throat: what it buys, what it costs, and that the wall can pay it back
- **Solved, throat 40 mm longer, nothing else changed:** resistance at 826 / 900 / 1,200 Hz 0.37 / 0.55 / 0.96, before 0.13 / 0.16 / 0.35. No sharp peak (highest 1.28). The beam below 2 kHz does not change by more than 1 degree.
- **Price, solved:** the top octave closes. H at 10 / 11.3 / 12.7 kHz 55 / 54 / 52, before 77 / 77 / 78. V 42 / 40 / 40, before 50 / 50 / 49. Home score 4.75.
- **Where to put the extra length does not matter for the price** (from the parent's stored wall map, per extra mm):

| Zone that is stretched, mm from the driver | R at 826 Hz | H at 12.7 kHz | V at 12.7 kHz |
|---|---:|---:|---:|
| 0 to 15 | +0.0021 | -0.55 | -0.20 |
| 0 to 40 | +0.0023 | -0.64 | +0.25 |
| 0 to 80 | +0.0027 | -0.69 | -0.15 |
| 0 to 120 | +0.0027 | -0.60 | -0.22 |

- **But the free wall can pay it back** (one step from the long throat, predicted): home score 1.03, H 75.9 +-1.0, V 54.0 +-3.4, resistance 0.37. The same length as today only reaches 1.66 with 0.12.
- **So loading and beam are not enemies here.** Length gives the loading, the wall gives the beam. A search with few handles would have seen only the price.
- **Rule fixed on the way:** the dent rule bends on big moves (it promised 4 mm and drew 6.6). It is now measured again on the moved wall, three rounds per step.

## L32 - 2026-12-29 05:15 ET - Long throat, first wall step solved: home score 4.75 to 1.43, loading 0.37
- **Real solve, 23 frequencies** (predicted 1.03): H 76.9 +-2.7, V 55.3 +-4.1, resistance at 826 Hz 0.37 (predicted 0.37), highest 1.66. H at 8 / 9 / 10 / 11.3 / 12.7 kHz 73, 75, 79, 85, 63. V has one bump, 65 at 7 kHz.
- **The start had 52 to 58 degrees up there.** One step with moves up to 11 mm brought it back. The miss against the prediction sits at 7, 11.3 and 12.7 kHz, where big moves are no longer small against the wavelength.
- **Against the parent of `wrap051`:** home score 2.42 to 1.43, resistance 0.13 to 0.37, 37 mm deeper behind the mouth, same mouth, same place.
- **Next step, predicted, moves of 1 to 1.5 mm:** 0.99. Price of extra wishes on this horn: loading hump at most 1.5 instead of 1.9 costs 0.04, every direction around the axis within 3.4 degrees instead of 4.5 costs 0.02, dents 2.5 mm nothing.

## L33 - 2026-12-29 05:40 ET - Setback and cause: the speaker score punishes a well-loaded horn
- **Long throat after step 1, as a complete speaker: 2.638** (losses 2.06 / 2.22 / 2.86), parent 2.205. The beam penalty fell from 0.58 to 0.35, the crossover loss rose by 0.6 to 0.8.
- **Why** (`scripts/wrap/why.py`): the score drives the horn with an ideal driver (constant acceleration) and allows **one shared EQ of at most +-6 dB** for the whole speaker (`speaker_score.py`, `equalise_curves`). On axis the parent stays within +4 / -4 dB from 800 Hz to 9 kHz. The loaded horn runs from +4.6 dB at 1.1 kHz to -6.6 dB at 9 kHz. That tilt is the gain we want: at the same diaphragm motion the long throat is louder by 4.4 dB at 800 Hz, 5.2 at 850, 6.0 at 900, 7.1 at 1.0 to 1.1 kHz, 5.2 at 1.5 kHz, and equal above 2 kHz. For the same loudness the diaphragm moves about half as far at the crossover. The EQ hits its limit above 7 kHz and the rest counts as ripple and tilt. The crossover search also runs into its gain limit of 10 dB.
- **Test** (`spk_eq.py`): same code, same limits, but the horn channel first gets its own EQ, flat on axis, minimum phase, as in any active speaker. The decision record of 2026-12-14 allows EQ per way.

| Complete speaker | archive score | with the horn channel flat |
|---|---:|---:|
| Parent of `wrap051` | 2.205 | 2.301 |
| Long throat, step 1 | 2.638 | 2.301 |

- **So more than half of the penalty is the rule, not the horn.** The other part is real: this horn still had beam bumps at 7, 11 and 12.7 kHz.
- **What it means for the archive:** the 60 speakers of December were ranked with a hidden cost on throat loading. The issue "the speaker score has no loading term" is worse than written. No scoring was changed here.
- **Decision:** solve both routes to the end. A: short horn, archive score. B: long throat, horn channel flat.

| Next steps, predicted | archive score | horn channel flat | resistance at 826 Hz | V wobble |
|---|---:|---:|---:|---:|
| A, short horn (`a1`) | **1.82** | 1.97 | 0.12 | 4.2 |
| B, long throat (`b2`) | 2.24 | **1.98** | **0.38** | 3.5 |

## L34 - 2026-12-29 05:39 ET - Long throat, second step solved: home score 1.085, predicted 1.075
- **Real solve:** H 75.9 +-1.7, V 54.2 +-3.5, resistance at 826 Hz 0.38, highest 1.61. H 75 to 79 from 1.2 to 11.3 kHz, 66 at 12.7. V 51 to 54 from 2.3 kHz up. Every direction around the axis within +-3.4 degrees. Largest move of the step 2.4 mm.
- **What is left:** 76 % of the V wobble comes from 1.76 kHz alone (64 degrees; a 290 mm mouth). 47 % of the H wobble comes from 12.7 kHz.
- **More height by the wall fields does not help** (allowing the top edge 8 or 16 mm changes nothing, the fields fade out before the lip). A taller mouth would need its own start, like the longer throat.
- **Step 3 is queued automatically** with a little more weight on V: predicted home score about 0.90, V +-2.8.

## L35 - 2026-12-29 06:01 ET - The whole-speaker map predicts a real speaker solve
- **Long throat, step 2, as a complete speaker:** with the horn channel flat **1.967** (losses 1.52 / 1.70 / 2.34). Predicted from the map of step 1, crossover refit included: 1.978 (1.53 / 1.72 / 2.36). Parent the same way: 2.301. Archive score 2.455 (2.00 / 2.20 / 2.80), predicted 2.49.
- **So the returned wave also works for the woofer and the crossover**, not only for a horn alone: 28 frequencies, 2,194 listening points, 131 wall movements, one factorization per frequency.
- **Short horn, step 1 solved:** home score 1.806 (predicted 1.702), H 77.5 +-1.5, V 54.7 +-4.4, resistance 0.12. Its second step and its speaker score are running.
- **Slip in my queue:** the second scoring ran before the first had finished and failed; step 3 waited 7 minutes for nothing. Order fixed.

## L36 - 2026-12-29 06:45 ET - Long throat finished after three steps; the short horn beats `wrap051` by December's own score
- **Long throat, step 3 (`b3`), horn alone:** home score 0.983. H 76.2 +-1.2, V 54.1 +-3.2 (52 to 55 from 2 kHz up), 70 at 12.7 kHz, resistance at 826 Hz 0.39, every direction around the axis within +-3.4.
- **Fine check, 45 frequencies: PASS.** Home score 0.954, H 70 to 79 from 1.6 kHz, V 52 to 55 from 2 kHz, highest resistance 1.62.
- **As a complete speaker:** horn channel flat **1.915** (losses 1.52 / 1.69 / 2.34, predicted 1.927), parent 2.301. December score 2.479 for the reason in L33.
- **Short horn, step 1 (`a1`), complete speaker: December score 1.879** (losses 1.42 / 1.60 / 1.98). `wrap051` 2.03, parent 2.205. Horn channel flat 2.111.
- **Waves:** three smooth steps add up. The top centre line lies up to 0.76 mm off its own 60 mm curve, the bottom 0.64, the parent 0.1. Ironing them out completely would cost the beam (home score above 1.4, predicted), halving them costs nothing. A last polishing step (`b4`) is queued: predicted home score 0.98, waves 0.50 and 0.37 mm.
- **GPU files:** `configs/wr_long_throat.yaml` and `_dense.yaml` (now step 3). Dry run 21,599 triangles, 10,950 unknowns, size, sections and shape check pass, no warning.

## L37 - 2026-12-29 07:10 ET - Short horn, second step: 1.796 by December's score. The polished long throat is a trade, not a gain
- **Short horn, step 2 (`a2`), complete speaker: December score 1.796** (losses 1.40 / 1.56 / 1.92, beam penalty 0.23; predicted 1.809). `wrap051` 2.03. Horn channel flat 1.981.
- **Horn alone:** home score 1.599, H 76.6 +-0.8, V 54.6 +-3.8, 78 at 12.7 kHz, resistance 0.12, every direction within +-3.5. **Fine check, 45 frequencies: PASS,** 1.567, H 75 to 79 from 1.6 kHz.
- **Polished long throat (`b4`), horn alone:** waves 0.76 to 0.50 mm at the top and 0.64 to 0.37 at the bottom, but home score 1.030 instead of 0.983 (predicted 0.980), V 48 instead of 53 at 12.7 kHz. Its speaker solve was stopped. Step 3 (`b3`) stays the hand-over horn, `b4` is kept as the smoother alternative.
- **Predictions against solves, complete speaker:** 1.978 / 1.967, 1.927 / 1.915, 1.809 / 1.796 for steps up to 3 mm. 1.818 / 1.879 for the short horn's first step of 7 mm.
- **PC script:** checks the real clearances instead of the 5 mm grid of the December pose rule. Long throat 18.3 mm to the box and 43.6 mm in front of the cone, short horn 12.7 and 34.4 (limits 11.5 and 31.5).
- **Slip:** my job queue reached its two-hour limit and was stopped once; one job was lost and restarted.
- **Finer mesh at 12.7 kHz, long throat** (7 instead of 6 elements per wavelength): H 69.9 against 69.8, V 53.5 against 53.5.

## L38 - 2026-12-29 09:45 ET - 23 GPU runs prepared, and a way to build the wall map on the GPU without touching the solver
- **Owner:** design more runs for the local GPU, with a handoff and a pull request. [Handoff](../../handoffs/gpu_runs_2026-12-29/README.md). Nothing in it has run on a GPU yet.
- **Wall map without a new source type:** the solver already returns wall pressure and drives any tagged surface. A 20 mm pulsating ball at 10 m gives the same wall pressure pattern as a point source (difference 0.01 % at 2 kHz, 0.27 % at 6.2 kHz). Its strength cancels out.
- **Whole route tested with the CPU solver in place of the GPU,** long throat, 9 listening directions, 131 wall movements: level slopes within 0.5 % of the known map at 900 Hz, 2.3 and 4.8 kHz; 2.0 % at 10 kHz.
- **New horns, predicted from the maps, not solved.** Long throat: home score 0.87 with a steadier vertical, resistance 0.48 when loading is asked for, 1.88 as a speaker with the horn on its own EQ. Short horn: December score 1.73. FAV-013: resistance 0.62 at home score 0.48, or home score 0.37 for beam only.
- **Limit:** single precision on the GPU and its near-field rule are the open risk of the pilot. That is what it tests.

## L39 - 2026-12-29 12:28 ET - GPU batch finished: 23 of 23 solved, every prediction holds, the wall map runs on this PC
- **Run:** owner's PC, 10:44 to 12:28 ET, 103 minutes, no failure. VRAM before each job 1435 to 1604 MiB, highest peak 2923 MiB. [Table](../../handoffs/gpu_runs_2026-12-29/results/RESULTS.md).
- **Gate:** long throat December score 2.498 / own EQ 1.919 / resistance 0.402 (expected 2.48 / 1.92 / 0.39). Short horn 1.806 / 1.992 / 0.122 (1.80 / 1.98 / 0.12). PASS.
- **Predictions from the wall map, not solved before:** horn alone within 0.05 of the home score on all nine, resistance within 0.03. Complete speaker on its own EQ within 0.05 on all five. One wall step of up to 3 mm can be trusted without a solve in between.
- **`map_pilot`: PASS.** 11 solves in 1031 s. Against the CPU map 1.0 % below 2.5 kHz, 3.2 % to 7 kHz, 4.0 % from 8 kHz, loading 3.1 %. No solver change needed.
- **Throat length, wall not refitted:** 15 mm shorter / as is / 15 longer / 30 longer gives resistance at 826 Hz 0.23 / 0.40 / 0.88 / 2.40, highest value 1.44 / 1.60 / 2.00 / 3.03. The longest one rings near 900 Hz, do not read 2.40 as good loading. H wobble 2.3 / 1.3 / 2.1 / 3.7.
- **Mouth 15 and 30 mm higher:** no gain in loading (0.41, 0.42), V 57 and 59 instead of 54, more wobble.
- **Place on the box:** nothing beats 220 mm spacing by more than 0.05 (own EQ 1.918 to 2.138). 15 mm further forward is worst.
- **Which score:** all of these horns were shaped for one H angle from 900 Hz. Against their own 10-inch they are about 4 dB too narrow from 800 to 1500 Hz, H and V ([match table](../../handoffs/two_way_six_2026-12-29/data/match.md)). They confirm the method, not the target.
- `wrap051.json` and `wrap051.done.json` are now in `data/`.

## L40 - 2026-12-29 12:55 ET - Correction to my own rule: extra throat length does not always cost the top octave
- **What I expected** in the batch handoff (from L31): a longer throat narrows H by about 0.6 degrees per mm at 12.7 kHz.
- **What the GPU says** (L39 runs `len_`): H at 12.7 kHz 67 / 69 / 71 / 68 degrees for 15 mm shorter / as is / 15 longer / 30 longer. No such loss. The price is elsewhere: mean H 77.9 / 76.2 / 74.5 / 72.8 and wobble 2.3 / 1.3 / 2.1 / 3.7.
- **Reading:** the 0.6 came from one step, parent horn to 40 mm longer, before any refit. Do not use it as a rule. KH-049 and the geometry log carry the correction.
- **Lead:** 15 mm more length plus a wall refit. Resistance 0.88 at 826 Hz is the best loading of this horn without the ringing of 30 mm (predicted from nothing, solved once).

## L41 - 2026-12-29 14:24 ET - Wall map aimed at the 12-inch: works on W1 with small steps, fails with a 3 mm step
- **New target and script:** `two_way_match_r1`, the 12-inch from 800 to 1500 Hz in H and V, one steady angle above, loading ([tune12.py](../../handoffs/two_way_six_2026-12-29/scripts/tune12.py)). 36 listening points up to 60 degrees and on four diagonals. Predictions are scored by the same code as solves.
- **Map of W1 on the GPU:** 37 solves, 845 s, 4,832 unknowns. Levels read from the returned wave agree with the normal solve within 0.07 to 0.18 dB rms.
- **Failed, my mistake:** first step with `mm=3, reg=.15`. Predicted 2.399, solved **3.801** (start 2.915). Exact to 7 kHz, wrong from 10 kHz: H at 12.7 kHz 52 instead of 80. The wall moved up to 3.7 mm where a wave is 27 mm long, and the smoothness rule was too loose. The complete speaker of this version was solved too and is of no use.
- **Works:** 0.5 mm near the driver, predicted 2.537, solved **2.540**. 1 mm, predicted 2.522, solved **2.522**. Smoothness back at 0.5. The first half millimetre brings three quarters of the gain.
- **What changed on W1 (0.5 mm):** H 78.2 +-2.21 (was 2.86), V 55.7 +-2.94 (3.70), 77 x 53 degrees at 12.7 kHz (73 x 49). Loading and the match with the woofer unchanged (0.27, 0.38 / 1.46 dB).
- **The match up and down does not move with the wall:** all of it is near 900 Hz, where a 218 mm high mouth lets go of the beam.
- **Throat longer, wall not refitted:** 15 mm gives resistance 0.43 at 830 Hz, highest value 2.1 near 1.4 kHz, H 71 at 12.7 kHz, score 2.580. 25 mm gives 0.62, highest 2.4, H 61, score 3.538. 35 mm gives 0.93, H 54, score 4.890.
- **Rule for one-inch horns:** 1 mm near the driver is the largest step tested that holds to 12.7 kHz. The older "3 to 4 mm" was learned with 1.5 mm near the driver and more only further out.

## L42 - 2026-12-29 14:53 ET - A longer throat on a one-inch horn: 12.7 kHz sits on an edge, so check half the step too
- **W1 with 15 mm more throat, wall step of 1 mm** (`w1_2`, solved as complete speaker and alone): predicted 2.113, solved **2.386**. Right within 0.2 dB up to 11.3 kHz. At 12.7 kHz the change had the wrong sign: H 60 instead of 77.
- **Half of the same step** (`w1_2h`): predicted 2.254, solved **2.281**. Better than the full step. So the map is right and the horn is strongly non-linear there.
- **Fine sweep of `w1_2`:** H 77 up to 11.6 kHz, then 74 / 72 / 70 / 68 / 65 / 63 / 60 at 11.9 / 12.1 / 12.25 / 12.4 / 12.5 / 12.6 / 12.7 kHz. A real, steady closing, not one bad point. The usual list has a single point between 11.4 and 12.7 kHz.
- **Likely reason (inferred):** at 12.7 kHz a two-lobed pattern starts to travel in a round passage of 13.2 mm radius (formula 3.054 c / 2 pi f). The stretch pulled mostly at the driver and left a tube of 12.7 to 13.3 mm over the first 20 mm. That also breaks the owner's rule: one gradual throat curve, never a tube.
- **Even stretch instead** (15 mm over the first 110 mm, `w1aU15`): no closing at the top, but the whole beam gets narrower: H 72.5, score 3.210. 22 mm: 4.291. In between (`w1aM15`, pull falls off faster): 2.748.
- **Best start for the next map:** `w1_2h`. Resistance 0.42 at 830 Hz, H 76.4 +-2.91, V 55.4 +-2.86, 71 x 53 at 12.7 kHz, steady in the fine sweep. The short-throat `w1_a` stays 77 to 79 all the way up, with resistance 0.27.
- **Working rule:** after every wall step solve the horn alone at half and at full step, keep the better one. Two solves, about 40 s each.

## L43 - 2026-12-29 16:12 ET - W1, W2 and W3 tuned toward the 12-inch and solved as complete speakers
- **Same routine for all three:** wall map (37 solves, 13 to 21 minutes), one step of 1 mm near the driver, solve half and full step. Every prediction within 0.05.

| Horn | Version | Match score before / predicted / solved | H, V wobble | At 12.7 kHz | Resistance at 830 Hz | Loss, own EQ |
|---|---|---|---|---|---|---|
| **W2** | `w2_1` | 2.74 / 1.92 / **1.96** | 1.5, 2.6 (was 2.3, 3.8) | 75 x 54 (70 x 48) | 0.43 (0.28) | 1.57 (1.54) |
| W1 | `w1_3h` | 2.92 / 2.16 / **2.17** | 2.4, 2.8 (2.9, 3.7) | 73 x 53 (73 x 49) | 0.41 (0.26) | 1.48 (1.46) |
| W3 | `w3_2` | 4.26 / 2.58 / **2.63** | 2.5, 2.7 (7.5, 6.9) | 67 x 51 (52 x 39) | 0.39 (0.38) | 1.53 (1.51) |

- **W2's front edge first:** corners back 10 mm, top and bottom forward 8 mm, outer 60 % of the wall only (`edge`). Score 2.739 to 2.721, so the 18 mm lead of the corners bought nothing.
- **Then 15 mm more throat,** W1 and W2 only. The wall step wins back what that costs at the top. The full step of W1 scores 2.123 but puts the corners 2 mm ahead of the bottom, so the half step is kept.
- **Pinch in the throat:** W3's first step narrowed the top of the throat from 18.3 to 17.5 mm (`w3_1`). New rule in the chooser (`wpinch`), same map, no loss: `w3_2`.
- **Fine sweep, 10 more frequencies from 9.5 to 12.6 kHz:** W2 75 to 77 degrees, W1 73 to 76, no hole. W3 has a narrow wide spot, 85 degrees at 9.5 kHz, and closes from 76 to 67 above 11 kHz.
- **Finer mesh, W2 alone (9 instead of 6 elements per wave length):** every width within 1 degree. W1 and W3 were not checked this way.
- **Not solved by tuning:** up and down every horn still misses its own woofer in the box by 2.9 to 3.1 dB, all of it below 1 kHz. Side to side 0.4 to 0.5 dB (W1, W2) and 1.4 dB (W3).
- **Crossover:** 830 to 880 Hz as before. At 980 Hz the longer throats lose more than before (3.2 and 3.6 against 2.5, December's way).
- **For the owner's eye:** W1 and W2 now have a nearly straight throat for 20 mm (13 mm before), and W2 has two soft folds in the lower half. Neither trips a rule.
- **Effort:** 23 shapes solved (W1 14, W2 6, W3 3) plus five wall maps. One map of W2 was stopped after three surfaces because its throat was about to change; it was made again later.

## L44 - 2026-12-29 17:30 ET - The up-and-down null: new crossover search, W3 solved closer, a low horn proposed
- **Search with the window at 40 degrees and on-axis limits** ([crossover40.py](../../handoffs/two_way_six_2026-12-29/scripts/crossover40.py), 832 searches, CPU): hole in the map W1 7.6 to 2.0 %, W2 9.6 to 2.0 %, W3 7.9 to 5.3 %. The null stays deep (-36 dB) but is narrow.
- **My first version of that search was wrong:** it moved the null onto the axis and called it a pass, with 20 dB of on-axis ripple. Dips are read relative to the axis, so the axis needs its own limit.
- **Solved:** W3 with the 12-inch at 220 mm and the 10-inch at 190 mm. The [null page](../vertical_null_2026-12-29/README.md) was right inside 40 degrees (-6.3 against -6.6, -2.8 against -4.2 at 750 Hz) and wrong inside 60 (-33 and -46 against -13 and -11).
- **Side effect:** a mouth that hangs over the cone makes the woofer wider: match side to side 1.4 to 2.5 dB, with the 10-inch 3.4.
- **Estimating a new speaker from a horn solved alone:** needs the horn's place relative to the microphone centre (offset fitted on five speakers, right within 20 mm). Even then it is too kind by 3 to 4 dB for W3 and useless for W1 and W2. Order only.
- **Archive:** five clean low horns, 339 to 384 mm wide and 185 to 208 mm high, fit 185 to 195 mm from a 12-inch on today's box. [Proposal](../../handoffs/low_wide_horn_2026-12-29/README.md).
- **Throat rule replaced by the owner:** a nearly straight section is allowed if a fine sweep shows the beam holds to the top of the band.

## L45 - 2026-12-29 18:30 ET - I compared everything at the wrong crossover. With the DSP free, B1 and the long throat win
- **Owner, 17:42 ET:** crossover, slopes and EQ are easily changed, geometry and woofer are the hard facts, optimize it all together.
- **Free search over 41 speakers and places** ([page](../free_dsp_2026-12-29/README.md)): best crossover 380 to 640 Hz for all of them. Score of B1 with the 12-inch 2.2 at 400 to 450 Hz, 4.4 at 833 Hz. W2 2.8 at 600 Hz, 3.3 at 833.
- **The null, the 185 mm spacing and the need for a horn that opens like a 12-inch were consequences of 833 Hz.** B1, left out in the morning, is a finalist.
- **Position hardly matters then:** 2.13 to 2.20 from 250 to 340 mm.
- **What decides now:** the compression driver. Coaxial 1.4-inch drivers are rated from 300 Hz, the HF1440 from 700 Hz.
- **Mistake on the way:** the first score measured interference from 480 Hz only. Fixed to 300 Hz, the order stayed.
- **Lesson:** never compare hardware at a fixed crossover. `home_w1_12k7_v1` was not a wrong score after all for a horn that crosses at 450 Hz: B1 has the best one.
