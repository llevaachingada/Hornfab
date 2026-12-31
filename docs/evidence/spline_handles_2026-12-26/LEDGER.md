# Evidence ledger: spline handles

Append only, newest **last**. Correct an old entry with a new dated line. Numbers need a path. Format: what, why, how, result, verdict, next.

## L1 - 2026-12-26 13:20-13:46 - Audit and research
- **Why:** owner asked if finished horns should be tuned with spline handles, as the Boundary Lab author described.
- **How:** 8 read-only agents and 2 checkers. The owner found that too many; later steps are done inline.
- **Result:** [FINDINGS.md](FINDINGS.md). 73 claims confirmed, 18 corrected, 2 not checkable.
- **Verdict:** worth one controlled test. Start from the parent `04d3561b8b20`, not `633722def7dc`, and judge to 12.7 kHz.

## L2 - 2026-12-26 13:35 - Do small edits add up? (stored solves, no GPU)
- **Why:** if yes, a model needs about one solve per handle, not 25.
- **How:** `scripts/linearity_beamwidth.py`, `scripts/linearity_pressure.py` on `docs/evidence/fold_study_2026-12-10/audit.json`.
- **Result:** H + V bumps add up within 5-7 % at 3 mm on 5 horns. A complex-pressure model from 3 solves ranks the rest at 0.94-0.98 to 6 mm, wobble error 0.08-0.16 deg.
- **Verdict:** use a linear pressure model, not CMA. Valid to 8 kHz only.

## L3 - 2026-12-26 13:44 - Handle geometry prototype (CPU)
- **How:** `scripts/handles_proto.py`, 5 x 3 handles on the parent.
- **Result:** zero is bit-identical. The owner's +3 mm bump is matched to 0.11 mm rms, 0.46 mm at worst. 300 of 300 random settings to +-8 mm pass the fold checks. Not meshed yet.
- **Verdict:** build it, with 12 handles moved closer to the driver, where high frequencies react most.
- **Next:** PLAN step 2.

## L4 - 2026-12-26 14:05 - Handle family built (CPU)
- **What:** `record_handles_v1` in `hornlab_search/design/generators/record_handles_family.py`, registered; tests `tests/test_record_handles_family.py`.
- **How:** `scripts/make_config.py` freezes the parent (inner and outer walls identical, difference 0.0). The mesh policy then sets a 5 mm wall and `rear_res_factor` 3. Config `configs/h12_04d3.yaml`.
- **Result:** 28 family and registry tests and the family-map tests pass. Meshes at 5213 dofs, 479 x 317 x 277 mm, driver ring round.
- **Note:** wall 5 mm differs from the stored 3 mm solves. Compare only with solve 0 of the new run.

## L5 - 2026-12-26 14:10 - 50-solve run `h12_04d3` started
- **Command:** `.venv\Scripts\python.exe docs\evidence\spline_handles_2026-12-26\scripts\handle_search.py docs\evidence\spline_handles_2026-12-26\configs\h12_04d3.yaml --name h12_04d3 --solves 50`
- **Where:** `runs/spline_handles_2026-12-26/h12_04d3/ledger.jsonl` (one line per solve). The same command resumes it.
- **Expected before the run:** H at 10-12.7 kHz rises from 48-55 deg; 80 deg is not expected on a 36 mm exit.

## L6 - 2026-12-26 14:30 - Result: 12 handles on `04d3561b8b20` WORKED (provisional)
- **Run:** `runs/spline_handles_2026-12-26/h12_04d3`, 27 solves (13 to build the model, 14 steps). It stopped by itself: predicted gain under 0.01. 23 of the 50 solves were not needed.
- **Dense check:** 55 frequencies (1/12 octave), mesh 8 elements per wavelength instead of 6. Host `runs/20261226T192321Z-screen-8f1c17`, best `runs/20261226T191903Z-screen-96d9e5`.

| `home_w1_12k7_v1` | search grid | dense check | H | V | H at 8 / 9 / 10 / 11.3 / 12.7 kHz | V at the same |
|---|---:|---:|---|---|---|---|
| host | 2.621 | 2.606 | 74.1 +-8.28 | 48.4 +-5.25 | 73 65 55 51 48 | 47 42 36 37 42 |
| best | 0.842 | **0.804** | 76.8 +-2.35 | 48.6 +-2.43 | 79 82 75 74 65 | 48 47 45 51 52 |

- For scale: the best 36 mm horn found by the audit on this score is 1.476 (`20261214T174608Z-screen-e27674`; 28 points, 3 mm wall).
- **Handles, mm:** H -6.0 -1.0 +2.1 +4.0 | 45 deg +4.4 +6.0 +0.3 -3.1 | V -4.6 -5.3 +4.3 +5.6 (driver to mouth). `g_h1` and `g_d2` sit at the +-6 limit.
- **What the shape did:** top and bottom stay at the driver height (radius 18.7-19.3 mm) from 20 to 40 mm, then open at about 32 deg. The sides open later, the 45 degree walls earlier. No place is narrower than the driver.
- **Not a trick of the score:** no on-axis dip (loudest off-axis point 0.2 dB over axis); 45 degree width equal or better; directivity index 11.6-14.2 dB against 11.6-15.7.
- **Costs:** 8 kHz score 0.685 -> 0.760. Lowest Re z 0.8-5.6 kHz 0.62 -> 0.53. On-axis level at 10-12.7 kHz about 2 dB lower for the same diaphragm speed (wider beam).
- **Shape rules:** the host already fails them (corners 48 mm ahead of the top, 24 % centre bulge). Best: corners unchanged, bulge 30 % at the top and bottom, 10 % at the side. Not fixed here because the lip is locked.
- **My forecast** was H above 55 deg at 10-12.7 kHz and not 80 at the top: right. The audit's forecast that local edits cannot help this horn was wrong; it came from single bumps judged to 8 kHz.
- **Model quality:** first step predicted 1.53, solved 1.40; later steps within 0.18, most within 0.05. The linear pressure model works to 12.7 kHz with 2-6 mm steps.
- **Not proven:** a real driver. The source is a flat 36 mm cap. At 12.7 kHz the result depends on the source model (FINDINGS). No print, no measurement.
- **Figures:** `figures/h12_04d3_beamwidth.png`, `h12_04d3_field_dense.png`, `h12_04d3_sections.png`. Scripts: `read_search.py`, `dense_config.py`, `field_check.py`.
- **Next:** L7 control, then L8 X08 (PLAN steps 7 and 8).

## L7 - 2026-12-26 14:28 - Control started: formula knobs, same optimizer
- **Why:** to learn whether the handles or only the better optimizer made the gain.
- **What:** `configs/ctl_04d3.yaml`: the parent's 11 formula knobs and ranges from `20261211T002017Z-screen-ad8ae2`, same score, frequencies, 50-solve limit. One step unit = 1/12 of a knob's range, the same as 1 mm for a handle. Wall 3 mm (the family allows no other), rear factor 3.
- **Read with:** `read_search.py ctl_04d3`. Compare each run with its own host.

## L8 - 2026-12-26 14:30 - X08 queued behind the control
- **What:** `configs/h12_x08.yaml`, host `570524569ede`, 25.4 mm exit, 12 handles, 50-solve limit. Inner and outer walls exact, meshes at 4433 dofs, wall 5 mm.
- **Expected before the run:** it already holds H to 12.7 kHz, so the gain should come from V wobble (4.8 deg).
- **Resume:** `handle_search.py configs/h12_x08.yaml --name h12_x08 --solves 50`.

## L9 - 2026-12-26 14:45 - Control, first half: formula knobs reach 1.81
- **Run:** `runs/spline_handles_2026-12-26/ctl_04d3`, 15 solves. Host 2.627 -> best 1.813. H 74.1 +-8.34 -> 74.4 +-5.37, V 48.4 +-5.33 -> 51.9 +-5.32. H at 10 / 12.7 kHz 55 / 48 -> 64 / 52. 8 kHz score 0.685 -> 1.361 (worse).
- **Why it is not a fair end:** 5 of 11 knobs stopped at a range limit (side and top lip radius, height, `k`, `q`), and `handle_search.py` stopped without measuring its model again, which PLAN asks for.
- **Fix 1:** the script now re-measures the Jacobian once at the best horn when it stalls, if the budget allows. Old ledgers replay as before.
- **Fix 2:** `configs/ctl2_04d3.yaml` starts at the best of the first half, with wider ranges (37 of 40 random shapes build), 35 solves. Control total: 50.
- **Same chance for the handles:** `h12_04d3` resumes from 27 to 50 solves.
- **Queue, in this order:** `h12_x08` (running), `ctl2_04d3` 35, `h12_04d3` to 50, `h12_x08` to 50. To resume any: `handle_search.py configs/NAME.yaml --name NAME --solves N`.

## L10 - 2026-12-26 14:50 - Result so far: 12 handles on X08 WORKED (provisional, no dense check yet)
- **Run:** `runs/spline_handles_2026-12-26/h12_x08`, 17 solves (old stop rule; it resumes to 50 after `ctl2_04d3` and `h12_04d3`).

| `home_w1_12k7_v1` | score | H | V | H at 8 / 9 / 10 / 11.3 / 12.7 kHz | V at the same | lowest Re z 0.8-5.6 kHz |
|---|---:|---|---|---|---|---:|
| X08 `570524569ede`, 5 mm wall | 1.814 | 77.6 +-2.93 | 55.4 +-4.31 | 75 76 76 77 78 | 53 54 54 55 54 | 0.12 |
| best, solve 16 | **1.408** | 76.5 +-2.11 | 55.9 +-2.72 | 74 74 75 77 78 | 55 55 55 55 55 | 0.11 |

- **Forecast** was: gain from V wobble. Right: V 4.3 -> 2.7, H 2.9 -> 2.1.
- **Not solved:** weak loading. It costs 0.48 of the 1.41 and did not move. These handles cannot lengthen the throat. V mean 55.9 is 0.9 over the 45-55 window.
- **Handle order:** `keys.json` in each run folder gives the order of `x` in the ledger. Runs differ: `h12_04d3` is H, 45, V; the later ones are 45, H, V.
- **Script change at 14:44:** the key order is now stored, because a resumed `h12_04d3` would have mixed its handles. All 12 of its probe rows rebuild their hashes. No result above is affected.

## L11 - 2026-12-26 15:30 - Control finished: the handles did the work, not only the optimizer
- **Same start (`04d3561b8b20`), same optimizer, same score and frequencies:**

| | solves | score | H | V | H at 8 / 9 / 10 / 11.3 / 12.7 kHz | 8 kHz score | lowest Re z |
|---|---:|---:|---|---|---|---:|---:|
| parent | - | 2.62 | 74.1 +-8.33 | 48.3 +-5.32 | 73 65 55 52 48 | 0.685 | 0.62 |
| 11 formula knobs (`ctl_04d3` 15 + `ctl2_04d3` 27) | 42 | 1.276 | 74.7 +-3.81 | 53.4 +-3.80 | 75 74 71 70 57 | 1.018 | 0.35 |
| 12 handles (`h12_04d3`) | 39 | **0.842** | 76.9 +-2.54 | 48.6 +-2.50 | 80 82 75 74 66 | 0.760 | 0.53 |

- **Both converged:** each stalled with predicted gain under 0.01. The handles also stalled after the model was measured again (solves 27-38 brought nothing better).
- **Two lessons:** (1) the handles win by 0.43. (2) The optimizer matters too: with it the old formula knobs halved the parent's score in 42 solves.
- **Limits of this comparison:** one horn, one start. The formula run ended with `k`, `q` and the top lip radius on their widened limits, so a wider box may still help it. It has a 3 mm wall, the handles 5 mm; the two parents differ by 0.006.
- **Where predictions failed:** formula knobs missed by up to 0.39 at 4.4 units (solve 15). Handles never missed by more than 0.18.

## L12 - 2026-12-26 15:32 - X08: no more gain, but the winner breaks a shape rule
- `h12_x08` went on to 29 solves with a new model: still 1.408 (solve 16).
- **Shape:** X08 itself has no warning. Solve 16 bulges out 13 % at the top and bottom centre, 66 mm deep (limit 10 %). Solve 14 scores 1.432 and has 9.4 %. The rule costs little.
- **Change:** `handle_search.py --bulge 8` adds the bulge above 8 % to the score as a cost, never as a refusal. Run `h12_x08_shape` is a copy of the 29 solves that goes on to 50 with it.
- **Lesson:** put the shape rule in from the first solve next time.

## L13 - 2026-12-26 15:40 - X08 dense check: the score win hides a worse 45-degree direction
- **Dense check** (55 frequencies, 8 elements per wavelength): host 1.797 `runs/20261226T202752Z-screen-6807b1`, best 1.380 `runs/20261226T202508Z-screen-8e1ca6`. H 77.6 +-2.97 -> 76.4 +-2.16, V 55.4 +-4.24 -> 55.9 +-2.61. The gain in H and V is real.
- **But:** 45 degree beam width 62-72 deg before, **57-76 deg** after (1.6-12.7 kHz). Directivity index dips to 10.9 dB at 6.3 kHz (host 12.4).
- **Verdict:** L10's "worked" is too strong. Solve 16 is not a better horn. `home_w1_12k7_v1` sees only the H and V cuts, and 45-degree handles can pay for them.
- **Not so on the first horn:** its 45-degree wobble fell from 8.0 to 6.7 deg (dense: 7.7 -> 6.5).
- **Change:** `handle_search.py --diag` adds (45-degree wobble above the host's own) / 3 to the score as a cost. This is our guard, not part of the official score. Table of 45-degree wobble by solve: X08 0:2.5 13:4.2 14:4.5 15:6.8 16:6.1.
- **Rule from now on:** run every handle search with `--bulge 8 --diag`, and run `field_check.py` on every winner.
- **Running:** `handle_search.py configs/h12_x08.yaml --name h12_x08_guard --solves 50 --bulge 8 --diag`, a copy of the 29 solves plus 21 more.

## L14 - 2026-12-26 15:45 - X08 with both guards: a real, smaller gain
- **Run:** `h12_x08_guard`, solve 32, `89f4dcb394fb`. 33 solves in total, stalled by itself, 17 of 50 unused.
- **Dense check** (55 frequencies, 8 elements per wavelength), host `20261226T202752Z-screen-6807b1`, best `20261226T203709Z-screen-76872f`:

| | score | H | V | 45 deg width 1.6-12.7 kHz | directivity index | shape check |
|---|---:|---|---|---|---|---|
| X08 | 1.797 | 77.6 +-2.97 | 55.4 +-4.24 | 62-72 | 11.3-12.5 above 1.7 kHz | OK |
| without guards, solve 16 | 1.380 | 76.4 +-2.16 | 55.9 +-2.61 | 57-76 | 10.9-12.5 | 13 % bulge |
| **with guards, solve 32** | **1.433** | 77.1 +-2.41 | 56.0 +-2.72 | 61-71 | 11.5-12.3 | **OK** |

- **Handles, mm (driver to mouth):** H +1.1 -0.3 +1.8 -3.3 | 45 deg -0.1 -0.3 -0.8 +4.0 | V +1.1 +0.6 +2.4 +6.0 (limit).
- **Verdict:** the guards cost 0.05 and removed both faults. This is the X08 version to use.
- **Not solved:** loading (Re z 0.08 at the low end, load cost 0.48 of 1.43) and V mean 56.0, 1 deg over the window.
- **Predictions** were within 0.01 in all four guarded steps.

## L15 - 2026-12-26 15:50 - State and next step
- **Answer to the owner's question so far:** yes. On two horns of different types, 12 handles improved a converged horn in about 30 solves, with the same mesh and frequencies for host and result. On the first horn they beat the formula knobs 0.84 to 1.28 with the same optimizer.
- **Open for both:** simulation with a flat source; no print, no measurement, no speaker solve.
- **Open for the first horn:** it ran before the guards existed. 45 degrees improved anyway, but its centre bulge grew from 24 to 30 % and its corners are 48 mm ahead of the top, as in its parent. It is proof of the method, not a horn to build.
- **Raw data:** `data/*.jsonl` (every solve) and `data/*.keys.json` (order of `x`). The `runs/` folders are not in git.
- **Next, recommended, needs the owner's word:** put handles on `wrap051`, the leading complete speaker (X08 wrapped round the woofer). It needs a half-model version of `record_handles_v1` (top and bottom handles separate) and the speaker score. First cheap test: carry the X08 handles above onto the wrapped horn and solve it once.
- **Other choices:** the beak horn (PLAN step 8); a lip handle and a throat-length handle, which are what loading and the corner rule need.

## L16 - 2026-12-26 16:12 - X08 closed for now; loading left open
- **X08 result stands as in L14:** score 1.797 -> 1.433 on the dense check, solve 32 `89f4dcb394fb`, design folder `runs/20261226T203709Z-screen-76872f/designs/6edf790504c8`. 45 degrees and the shape check are as good as the parent's.
- **Still open:** weak loading. Throat resistance of that horn: 0.12 at 841 Hz, 0.21 at 1 kHz, 0.36 at 1.26 kHz; it passes 0.5 only from about 1.5 kHz.
- **Owner, 16:10:** log X08 and go on to the next horn. A throat-length handle was started and stopped before any file was written or solve run.
- **Design notes, if it is taken up again (not built, not tested):** new type `record_handles_v2`, because `record_handles_v1` is tied to its digest. One knob `g_len` in mm that stretches z near the driver: full rate to 20 mm depth, faded out by 80 mm, everything beyond moves forward as a whole. Each cross-section keeps its shape. Scan the length first (0, 15, 25, 35 mm), because loading is not linear in length.
- **Known from earlier horns** (`docs/knowledge/typologies/throat_constriction.md`): 25 mm more length raised throat resistance at 830 Hz from 0.22 to 0.60-0.92; 45 mm was resonant. Stretch the curve from the driver face; never put a tube in front.

## L17 - 2026-12-26 16:20 - Beak horn `867787ea0441` staged, 12 handles, both guards from the first solve
- **Why this horn:** third family (rim beak, 36 mm exit). Simple 6 mm edits already took its 8 kHz score from 2.05 to 1.75, so handles that find nothing here would mean the method is broken.
- **Command:** `handle_search.py configs/h12_beak.yaml --name h12_beak --solves 50 --bulge 8 --diag`. Wall 5 mm, rear mesh 3x, shell mode `grid`, the 12.7 kHz brief.
- **Checked first:** the rebuilt surface has the same outer size as the mesh solved on 2026-12-09, to 0.1 mm. No shape warning (bulge 6 %).
- **The refusal on the beak card (D-03, `closeout_2026-12-10/beak_identity.md`)** covers taking old beak recipes into the training archive. Nothing is taken in here: the points are frozen under a new identity and the host is solved again as its own control.
- **Weak spot of the test:** the host has 15 x 33 points, 8-15 mm apart along the wall, so the first handle rests on 11 points.
- **Forecast:** 12.7 kHz score falls by 0.5 or more; H at 12.7 kHz stays under 75 deg, as on the other 36 mm horn.

## L18 - 2026-12-26 16:45 - Beak: large score gain, still not a good horn
- **Runs:** `h12_beak` 30 solves with +-6 mm (5.343 -> 2.188, 6 of 12 handles at the limit), then `h12_beak8`, a copy with +-8 mm: 1.988 at solve 31 `4b011b73782a`. 32 solves in total, none failed, stalled by itself.
- **Dense check** (55 frequencies, 8 elements per wavelength), host `20261226T213310Z-screen-df2564`, best `20261226T213521Z-screen-7ddaf8`:

| | score | H | V | H at 8 / 9 / 10 / 11.3 / 12.7 kHz | V at the same | 45 deg at the same |
|---|---:|---|---|---|---|---|
| beak | 5.395 | 69.4 +-9.20 | 50.7 +-5.70 | 64 58 50 46 50 | 53 49 44 37 45 | 54 50 44 37 42 |
| 12 handles | **1.955** | 74.2 +-5.79 | 54.7 +-5.14 | 75 74 66 63 57 | 60 65 60 53 44 | 48 47 43 43 55 |

- **Forecast** (L17) held: down by 3.4; H at 12.7 kHz stays under 75.
- **What the shape did:** the top and bottom centre moved in by up to 28 % of the section height at 60-86 mm depth, 45 degrees moved out. The round sections became waisted. Inward is allowed by the throat rules; `horn_sections.py` gives no warning.
- **Not good enough:** H wobble 5.8, V 5.1, H mean under 75. The 45 degree beam is 43-50 deg from 7 to 11 kHz while H is 63-78 and V 53-65: a cross-shaped pattern. The parent was as uneven at 45 degrees (8.3 against 8.5), so `--diag` saw nothing worse.
- **Lessons:** (1) the method works on a third family. (2) It repairs a horn, it does not replace a good start: end scores 0.80 and 1.43 from good parents, 1.95 from this one. (3) Handles at the 8 mm hard limit mean the parent needs a different body. (4) `--diag` compares with the parent only, so a parent that is bad at 45 degrees gets no push to improve. It needs an absolute target as well.
- **Verdict:** proof only. Do not continue with this parent.

## L19 - 2026-12-26 16:55 - FAV-013 `e914a2d42736` staged; two guard changes
- **Why this horn:** owner's star, 2026-12-14: "we gotta work on the high frequency directivity here". Same formula family as the first horn, 36 mm exit.
- **Shape of the parent:** centre bulge 34 % top and bottom, 14 % side; corners 73 mm ahead of the top. Handles cannot move the lip, so the corners stay.
- **Guard change 1:** `--bulge 8` now means 8 %, or the parent's own bulge at that place if larger. A flat 8 % would have forced a redesign of this horn. No effect on X08 or the beak, whose parents are under 8 %.
- **Guard change 2:** new `--diag-max 5`: 45-degree wobble above min(parent, 5 deg) costs 1/3 per degree. Fixes lesson 4 of L18. Guarded totals of this run therefore do not compare with earlier ones; the plain score `F` does.
- **Command:** `handle_search.py configs/h12_fav13.yaml --name h12_fav13 --solves 50 --bulge 8 --diag --diag-max 5`.
- **Forecast:** the first horn of this family went 2.61 -> 0.80; expect about 1.0 here, H at 12.7 kHz under 70 deg.

## L20 - 2026-12-26 17:25 - FAV-013: WORKED in H, V and 45 degrees
- **Run:** `h12_fav13`, 31 solves, none failed, stalled by itself. Best is solve 30 `422a395ea8d7` (solve 21 has 1.049 against 1.052 but loses on the guards).
- **Dense check** (55 frequencies, 8 elements per wavelength), host `20261226T221254Z-screen-d1586c`, best `20261226T221732Z-screen-e5b395/designs/45a24bd0599a`:

| | score | H | V | H at 8 / 9 / 10 / 11.3 / 12.7 kHz | V at the same | 45 deg, 1.6-12.7 kHz |
|---|---:|---|---|---|---|---|
| FAV-013 | 2.924 | 72.8 +-8.39 | 48.1 +-4.54 | 70 62 53 50 47 | 46 41 36 39 44 | 58.8 +-8.2 |
| 12 handles | **1.030** | 74.6 +-2.95 | 48.1 +-3.09 | 79 79 70 71 60 | 48 49 49 55 54 | 58.7 +-5.0 |

- **Handles, mm (driver to mouth):** H -1.6 +2.6 +3.4 +1.8 | 45 deg +3.6 +6.0 +1.4 +6.0 | V -3.6 +0.7 +6.0 +2.9. Three at the 6 mm limit.
- **Forecast** (L19: about 1.0, H at 12.7 kHz under 70): right.
- **Costs:** 8 kHz score 0.585 -> 0.786 (search grid). Lowest throat resistance 0.8-5.6 kHz 0.63 -> 0.48. V narrows to 43-45 deg at 2.2-3.6 kHz (parent 48-51).
- **Still wrong:** H mean 74.6 is 0.4 under the window, H at 12.7 kHz is 60. Corners 73 mm ahead of the top (handles leave the lip alone), centre bulge 34 -> 32 %.
- **Guards:** `--diag-max 5` was reached exactly (5.0) and the score still ended where the first horn's family suggested. Keep it.

## L21 - 2026-12-26 17:30 - State after four horns

| horn | family | exit | dense score before -> after | keep? |
|---|---|---:|---|---|
| `04d3561b8b20` | sculpted R-OSSE | 36 mm | 2.61 -> 0.80 | proof; corners and bulge break the shape rules; ran without guards |
| X08 `570524569ede` | OS-SE rollback | 25.4 mm | 1.80 -> 1.43 | yes, shape check OK; loading weak |
| beak `867787ea0441` | rim beak | 36 mm | 5.40 -> 1.95 | no |
| FAV-013 `e914a2d42736` | sculpted R-OSSE | 36 mm | 2.92 -> 1.03 | acoustically yes; corners and bulge break the shape rules |

- **Pattern:** every horn improved in 27-33 solves. What is left is what wall handles cannot reach: the lip (corners) and the throat length (loading).
- **All 36 mm horns** still narrow in H at 12.7 kHz (57-65 deg). X08 with its 25.4 mm exit holds 78.
- **Next, needs the owner's word:** a lip handle that brings the corners back, tried on FAV-013. The roll `b2d354d3d0f6` is the last horn on the PLAN list and can run at any time.

## L22 - 2026-12-26 20:15 - Front-edge handles built (`record_handles_lip_v1`), FAV-013 search started
- **Why:** the owner's shape rule (top and bottom lead, corners back) is broken by FAV-013 by 73 mm, and wall handles cannot reach the lip. The owner said go on 2026-12-26.
- **What:** three more knobs `g_lh`, `g_ld`, `g_lv`, mm along the horn axis, + = forward. Each meridian is stretched or shortened in depth only: same width at every point, driver ring and entry angle fixed, the lip roll moves as one piece. The twelve wall handles then act on the moved wall. Wall limit raised to +-12 mm, front edge +-120 mm.
- **New module, not an edit:** `record_handles_family.py` is bound by digest to the saved recipes of L1-L21. The name `record_handles_v2` from L16 stays free for the throat-length idea.
- **Finding, geometry only:** the trench and the corners are one fault. At a given depth the corners were narrow because they were still on their way forward. With `g_ld` = -73 on solve 30 of L20 the edge is top 210, corner 210, side 163 mm, the centre bulge falls from 32 % to 6 %, and `tools/horn_sections.py` gives no warning. Figure `figures/h15_seed_sections.png`.
- **Checked:** zero = host bit for bit; without front-edge movement equal to `record_handles_v1`; 50 random shapes over the search range, 46 valid (4 folded shells at the full range, 0 of 25 at a third of it).
- **Search:** `handle_search.py configs/h15_fav13.yaml --name h15_fav13 --solves 50 --probe 1.25 --bulge 8 --lead 2 --diag --diag-max 5`. New `--lead 2`: corners or sides more than 2 mm ahead of the top cost score. The seed is the horn above, so the search starts from a legal shape; "host" in this run means that seed, not FAV-013.
- **Forecast (before any result):** the seed scores much worse than 1.03, above 2.5, because the 45-degree wall opens by about 8 deg. The search ends between 1.2 and 1.8. The 45-degree beam gets wider than 59 deg.

## L23 - 2026-12-26 20:20 - FAV-013 front-edge search, interim (6 of at most 50 solves, still running)
- **Seed** (corners back 73 mm, wall handles of L20 solve 30) `b45d86f43609`: score 3.366 on the search grid, against 1.052 for the same wall handles with the corners forward. H 81.7 +-8.7, V 57.9 +-5.1. So the shape fix alone costs about 2.3; the L22 forecast for the seed (above 2.5) held.
- **First probes** (+2.1 mm outward, one knob at a time): `g_d1` 3.135, `g_d2` 3.123, `g_d3` 3.341, `g_d4` 3.723, `g_h1` 3.148.
- No conclusion yet. The final result, raw solves and dense check follow in a later entry.

## L24 - 2026-12-26 21:10 - FAV-013 with front-edge handles: WORKED, shape rules met, best score of the lane
- **Run:** `h15_fav13`, 41 solves, none failed, stalled by itself. 3.366 (seed) -> 0.762, solve 40 `3c0f5201c601`. The first model step alone gave 2.80 -> 1.21.
- **Dense check** (55 frequencies, 8 elements per wavelength), `runs/20261227T020256Z-screen-a3004d/designs/e3f715270e27`; the first two rows are the solves of L20 on the same grid:

| | score | H | V | H at 8 / 9 / 10 / 11.3 / 12.7 kHz | V at the same | 45 deg, 1.6-12.7 kHz | min Re z 0.8-5.6 kHz |
|---|---:|---|---|---|---|---|---:|
| FAV-013 | 2.924 | 72.8 +-8.39 | 48.1 +-4.54 | 70 62 53 50 47 | 46 41 36 39 44 | 58.8 +-8.2 | 0.69 |
| 12 handles (L20) | 1.030 | 74.6 +-2.95 | 48.1 +-3.09 | 79 79 70 71 60 | 48 49 49 55 54 | 58.7 +-5.0 | 0.52 |
| 15 handles | **0.762** | 76.6 +-2.25 | 53.4 +-2.30 | 78 79 77 78 66 | 52 50 52 57 54 | 60.1 +-5.0 | 0.43 |

- **Shape:** edge top 229, corner 231, side 187 mm. No warning from `tools/horn_sections.py`. The horn is 19 mm deeper at the top, 24 mm at the sides, 52 mm shorter at the corners.
- **Handles, mm:** front edge H +24.0, 45 deg -52.6, V +18.7 | H -4.6 0.0 +3.5 -2.3 | 45 deg +7.5 +9.9 +7.3 +5.9 | V -4.1 -6.9 +4.7 -0.6. `g_lh` (24) and `g_d2` (10) sit at their search limits, so there may be more to gain.
- **Forecast** (L22: 1.2 to 1.8) was wrong on the good side. The search did not have to choose between shape and sound here.
- **Costs and open points:** throat resistance at 841 Hz keeps falling, 0.69 -> 0.52 -> 0.43. The 8 kHz score is 0.700 against 0.549 for FAV-013. H at 12.7 kHz is 66, still under 75. The 45-degree beam is 53-54 deg at 2.8-3.6 kHz and 67 at 5.7-7 kHz. At 12.7 kHz the level is up to 0.8 dB above the axis within 20 deg.
- **Look at it:** the sections 37-65 mm from the driver are strongly waisted (top and bottom centre up to 38 % inside the ellipse). Allowed by the pinch-in rule; whether it can be built and looks right is the owner's call. Figures `h15_fav13_sections.png`, `h15_fav13_field_dense.png`.
- **Not proven:** simulation with a flat source. No real driver wavefront, no woofer or cabinet.

## L25 - 2026-12-27 02:50 - FAV-013 again with more room (`h15_fav13_wide`), search started
- **Why:** the owner asked for wider limits; `g_lh` (24 mm) and `g_d2` (10 mm) ended at their limits in L24.
- **How:** solve 40 of L24 (`3c0f5201c601`) is frozen as the new host, all handles back to zero, same ranges around it (wall +-10, front edge +-24 mm). Total reach is now 48 mm for `g_lh` and 20 mm for `g_d2`, without touching the digest-bound family and its 12 mm limit. New script `scripts/rebase_config.py`; the horn surface is identical.
- **Finding, geometry only:** the shell, not the setting, would have stopped `g_d2`. With `outer_offset: normal` the outside skin folds at the narrow corners when `g_d1`, `g_d2`, `g_v1` or `g_v2` move out by 1 to 2.5 mm. 23 of 40 random shapes were valid. With the other supported mode, `grid`, 40 of 40 are valid and no skin cell is inverted; the wall is locally thinner, 4.2 mm on the new host and 3.6 mm with `g_d2` at +10. This run uses `grid`, so solve 0 also measures what the skin change alone does (L24: 0.762).
- **Search:** `handle_search.py configs/h15_fav13_wide.yaml --name h15_fav13_wide --solves 50 --probe 1.0 --bulge 8 --lead 2 --diag --diag-max 5`.
- **Forecast (before any result):** solve 0 within 0.03 of 0.762. The search ends between 0.60 and 0.70, with H at 12.7 kHz nearer 70. Throat resistance at 841 Hz does not recover, because the score does not ask for it above 0.5 and starts at 900 Hz (`docs/handoffs/one_surface_speaker_2026-12-27/01_THROAT_LOADING.md`).

## L26 - 2026-12-27 03:05 - FAV-013 with more room: small gain, the old limits were not what held it back
- **Run:** `h15_fav13_wide`, 33 solves, none failed, stalled by itself after measuring all 15 handles again around the best horn (predicted gain left 0.006). 0.764 -> 0.708, solve 17 `91af8ae87ac7`. Solve 0 against 0.762 in L24: the change of outside skin does nothing.
- **Dense check** (55 frequencies, 8 elements per wavelength), `runs/20261227T080129Z-screen-1c07a1/designs/a1d37fc94cdd`; the first row is the dense solve of L24 (skin `normal`):

| | score | H | V | H at 8 / 9 / 10 / 11.3 / 12.7 kHz | V at the same | 45 deg, 1.6-12.7 kHz | min Re z 0.8-5.6 kHz | 8 kHz score |
|---|---:|---|---|---|---|---|---:|---:|
| L24 | 0.762 | 76.6 +-2.25 | 53.4 +-2.30 | 78 79 77 78 66 | 52 50 52 57 54 | 60.1 +-5.0 | 0.43 | 0.700 |
| more room | **0.706** | 74.8 +-2.12 | 53.7 +-2.09 | 76 77 77 77 65 | 53 51 52 57 53 | 59.2 +-5.0 | 0.44 | 0.662 |

- **Handles, mm from the L24 horn:** `g_lh` +8.9, `g_v4` -3.5, `g_v2` -1.6, `g_d3` +1.2, `g_ld` +1.0, `g_d4` +1.0, `g_d2` +0.7, the rest under 1. Nothing is near a limit.
- **Shape:** edge top 230, corner 232, side 196 mm. `tools/horn_sections.py` warns: corners 2 mm ahead of the top (the `--lead 2` guard sits exactly there). The top and bottom centre pinch is stronger, 44 % against 39 % at 65-68 mm from the driver.
- **Verdict:** a tie in practice. Wobble gets 0.1 to 0.2 deg better, H mean drops just under the 75 deg the owner asks for, the pinch grows. H at 12.7 kHz, the 45-degree beam and the loading do not move. Keep the L24 horn as the working one unless the owner prefers this one.
- **Forecast** (L25: 0.60 to 0.70, 12.7 kHz nearer 70) was too optimistic. Skin and loading forecasts held.
- **Learned:** these 15 handles are used up on this horn. H at 12.7 kHz (65-66) needs something they do not reach: the driver ring, exit size and entry angle are fixed, and none of them was tested here. Do not widen the limits again.
- **Figures:** `h15_fav13_wide_sections.png`, `h15_fav13_wide_field_dense.png` (host = L24 horn).
- **Not proven:** simulation with a flat source. No real driver wavefront, no woofer or cabinet.

## L27 - 2026-12-29 00:30 - Handle limits and spacing by distance from the driver: researched and drawn, not built, no solve
- **Why:** the owner asked that the movement limit grow with the distance from the centre of the driver exit, and that handles sit closer together near the driver.
- **How:** `scripts/handle_layout.py` (CPU only) on the L24 horn, the 72 stored one-handle test solves, and papers. Full note with sources: [research/handle_scaling.md](research/handle_scaling.md).
- **Limits, the owner is right:** the effect of 1 mm falls as distance to the power 0.82 +- 0.03. With today's equal +-10 mm the strongest handle does 3.7 to 4.9 times as much as the weakest; with limits proportional to distance 1.8 to 2.5 times.
- **Spacing, already graded:** about 1.5 x per step (51, 80, 121, 174 mm on the side wall). But no handle sits nearer than 47 mm to the driver, and the outer 105 to 115 mm has none of its own. The remaining H error sits at those two ends: 53 to 55 % at 10-12.7 kHz, 15 to 28 % at 0.9-1.6 kHz.
- **Proposal:** limit +-10 % of the distance, first nudge a third of that. Five places per wall at about 37, 58, 91, 136, 190 mm, plus the mouth edge moving forward / back and, new, in / out. 21 handles.
- **Checked:** 40 of 40 random shapes build at +-10 %, 36 of 40 at +-15 %. Zero = host exactly.
- **Sources:** the principle is supported (relative steps in ducts, scaling by measured effect, spacing growing with distance in wide-band antennas). No paper found gives a millimetre rule for loudspeaker horns; the 10 % and 1.5 are ours.
- **Expect:** the new places may help. The new limits alone probably not, because L26 ended with no handle near a limit. From a raw horn use +-15 %: the L24 horn needed 12 and 15 % on two 45-degree handles.
- **Next, needs the owner's word:** a new module (the two existing ones are bound to saved recipes) and one search on the L24 horn, at most 60 solves.

## L28 - 2026-12-29 01:30 - How many lines, and where the diagonal goes: guide and calculator, no solve
- **Why:** the owner asked how many lines a horn needs, and said the diagonal should not sit at 45 degrees but follow the H and V goals. Right on both counts.
- **Result:** [guide](../../knowledge/typologies/handle_lines_guide.md) for every horn type, calculator `tools/handle_lines.py`, picture `figures/handle_lines.png`.
- **Correction to L27:** its pictures called the 45 line the corner wall. It is not. On the L24 horn the corner is at 34 degrees, and the 45 line ends at 137 of 140 mm height, almost on the top edge. Pictures redrawn, diagonal now on the corner. 40 of 40 random shapes build at +-10 %, 35 of 40 at +-15 %.
- **Rule:** diagonal at 45 at the driver, at the corner of the mouth (or of the coverage goal, 29 degrees for 80 x 50) from half the wall on. Three lines for our usual horns, five when top and bottom differ or the lines must draw a tight corner, never four.
- **Trap for the next module:** moving the middle point inside today's round / oval / square law changes nothing. The blend has to be stretched. `tools.handle_lines.weights` does it, and gives today's law exactly at 45.
- **Found on the way:** the L24 beam holds +-2.4 deg in H and +-2.0 in V but +-5.1 at 40 degrees around the axis. The guard listened at 45 and allowed 5; the horn used all of it.
- **How:** existing solves and shapes only (72 test nudges, 8 dense or search-grid balloons, 5 frozen horns). Beam numbers per angle in `data/beam_by_angle_L24.json`.
- **Next, needs the owner's word:** the new module from L27 with this diagonal, listening at the corner angle with a limit below 5 degrees.

## L29 - 2026-12-29 02:00 - Corner handles built (`record_handles_corner_v1`), FAV-013 search started
- **Why:** the owner said build it and run one search on FAV-013 (after L27 and L28).
- **What:** new module `record_handles_corner_family.py`, 21 handles: five places x side / corner / top, mouth edge forward / back and, new, in / out. Diagonal at 45 at the driver, on the corner (34.1 deg here) from half the wall on. Limits +-10 % of the distance to the driver. The two older modules are untouched, their digests are pinned in a test.
- **Correction to L27 and its pictures:** the older handles are named in mm, but their bump peaks at 0.64 to 0.66 of the value. "+-10 mm" moved the wall about 6.6 mm. In the new type 1 mm is 1 mm. So the best horn needed about 10 % and 8 % of the distance on its two strongest handles, not 15 and 12, and +-10 % is not tight.
- **Search:** `handle_search.py configs/c21_fav13.yaml --name c21_fav13 --solves 50 --bulge 8 --lead 2 --diag --diag-at 34.12 --diag-max 3`. Host = L24 horn `3c0f5201c601`. New option `--diag-at`: the guard listens at the corner, and its limit is 3 deg instead of 5. Score identity `home_w1_12k7_v1`, as before.
- **Checked first:** zero = host exactly, 30 of 30 random shapes build at the full limits, mesh 4740 dofs, no shape warning on the host. Host wobble at the corner angle 5.04 deg, so it starts with a guard cost of 0.68 on top of 0.764.
- **Forecast (before any result):** solve 0 within 0.01 of 0.764. Corner wobble falls to 3.0-3.6 deg. The plain score ends between 0.70 and 0.85, because it has to pay for that. H at 12.7 kHz 66 -> 68 to 72. Loading at 841 Hz stays near 0.44.
