# Evidence ledger: wave first, wall second

Append only, newest **last**. Correct an old entry with a new dated line. Numbers need a path. Everything here is simulation on round (axisymmetric) horns in an endless flat baffle with a flat 36 mm driver disc, unless an entry says otherwise.

## L1 - 2026-12-29 00:05 ET - Repo check
- **Found:** gradients were deferred on 2026-12-11 (`docs/plan/HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md`, C4 and 13.5) because they "need BEAT shape derivatives with singular terms, fixed-topology morphing in every generator, a smooth W1 surrogate". Since 2026-12-26 the handle family has a fixed point grid and `handle_search.py` works on a linear pressure model. So two of the three reasons are gone.
- **Found:** "Monge-Ampere freeform wall" is an old open idea (`docs/plan/12_RESEARCH_BASIS.md` section 9, bet B3). Never tried.
- **Landing place for a new shape:** a point grid in `canonical_record_v2`, then handles (`record_handles_v1`, `record_handles_lip_v1`). End scores follow the start: 0.80 and 1.43 from good parents, 1.95 from a poor one (spline ledger L18). New starts are what is missing.

## L2 - 2026-12-29 00:08 ET - Outside research
- One Sonnet agent, web only: [research/outside_report.md](research/outside_report.md). The parent's own search added objective-first photonics, seismic wavefield reconstruction and the adjoint formula papers.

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
