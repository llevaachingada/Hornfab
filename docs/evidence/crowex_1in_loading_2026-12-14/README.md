# 1-inch exit: can it regain loading without losing coverage?

14 December 2026. CPU only: stored responses, generator geometry and meshes. No solve, queue, shared-code or scoring change.
Labels: **[solved]** stored BEM; **[similarity]** stored BEM read at another scale (exact physics, see 2); **[proxy]** CPU estimate; **[maker]** manufacturer sheet; **[assumed]**.

## 1. Answer

- **Yes from about 1.1-1.2 kHz; not smoothly at 900 Hz.** Among horns near 80 x 50 with wobble at most 5 deg, the best smooth throat resistance at 900 Hz is about 0.35. Four older OSSE horns exceed 0.5 there, but through a neck resonance (section 3).
- **Crowe-X is not the best body for it.** R-OSSE bodies at 1-inch scale reach 0.50-0.59 at 1.2 kHz, against 0.30 for the 1-inch Crowe-X, in a smaller mouth.
- **A higher crossover costs vertical coverage at today's spacing.** Going from 800 to 1000 Hz removes every constrained null-test pass. Only a lower horn on a shorter box buys that back.
- **Lead to test first:** `ddef6e303c05` at 1-inch scale, 369 x 240 x 199 mm. It is shallow, low and loads to 0.59 at 1.2 kHz. Its 11.3-12.7 kHz band is unsolved.

| Horn (all [solved] or [similarity]) | Size mm | H mean / wobble | H wobble from 1.2k | V mean / wobble | Re z 900 / 1000 / 1200 | Top |
|---|---|---|---|---|---|---|
| Crowe-X 36 mm control | 511x356x214 | 73.6 / 3.11 | 3.25 | 55.4 / 1.81 | .36 / .45 / .62 | 12.7k |
| Crowe-X 25.4 mm control | 509x354x214 | 75.3 / 1.92 | 1.72 | 56.7 / 1.93 | .16 / .21 / .30 | 12.7k |
| `4f9521493af3` at 25.4 mm | 400x308x286 | 79.9 / 3.39 | 2.32 | 50.7 / 3.13 | .25 / .34 / .50 | 12.7k |
| `884b10da3d16` at 25.4 mm | 400x332x315 | 78.4 / 4.21 | 3.15 | 50.1 / 2.41 | .30 / .40 / .59 | 12.7k |
| `ddef6e303c05` at 25.4 mm | 369x240x199 | 77.1 / 4.20 | 3.51 | 54.7 / 4.21 | .19 / .33 / .59 | **11.3k only** |

None meets 3 deg in both planes. `4f95` is closest (3.39 / 3.13); most of its H wobble is widening to 91 deg at 900 Hz, and V falls to 42 deg at 12.7 kHz.
![coverage](figures/coverage_loading.png)

## 2. Method that made this cheap: acoustic similarity

For a rigid, lossless horn, shrinking every length by s and raising every frequency by 1/s gives the same field shape and the same normalised impedance. So a stored 36 mm horn, shrunk by 0.7056, **is** a 25.4 mm horn. Of 69,853 stored responses, 45,985 had a readable exit radius and 32,001 cover 900 Hz to at least 11 kHz at 1-inch scale (one superseded cache-contaminated row dropped).

Limits:
- Everything shrinks, including the wall (3 to 2.1 mm) and size. It cannot show a 1-inch exit on an unshrunk body.
- `4f95` and `884b` join two meshes at 8 kHz source frequency and use coarse low bands (18 points). Treat wobble differences under about 0.3 deg as unresolved.
- The source is still an ideal uniform cap. Air losses and real phase plugs are absent.
- 23,868 responses had no readable exit radius and were not searched.

## 3. Why exit size matters

**What moves with the exit.** The wall is an OS curve with scale `k * r0`, so changing the exit changes the source *and* the near-throat wall. Beyond about 80 mm the two bodies differ by about 2 mm or less.

| Crowe-X, H plane | radius at 10 / 20 / 40 / 80 mm | slope at 5 / 10 / 20 / 40 mm |
|---|---|---|
| 36 mm | 19.9 / 24.4 / 37.0 / 67.5 | 11 / 19 / 28 / 35 deg |
| 25.4 mm | 15.2 / 20.6 / 34.5 / 66.0 | 15 / 23 / 32 / 37 deg |

The factorial therefore cannot separate source from wall. `X02` and `X03` complete the 2 x 2 using the existing `k` knob (`k*r0` = 18 with a 12.7 source, and the reverse).

**Loading [proxy].** At 1.2 kHz: 36 mm .64; 1-inch source with 36 mm wall slopes .39; plain 1-inch .32. About three quarters of the loss comes from the smaller opening and one quarter from the faster wall. Recovering wall shape alone cannot restore it.

**What weak loading means.** Re z is relative to each throat's own area. For equal SPL the 1-inch Crowe-X needs only about 6 % more volume velocity at 900 Hz than the 36 mm one. The penalty is diaphragm travel: about 3 times more (56 against 18 um peak for 100 dB at 1 m, DI 9 dB) if a 44 mm piston replaces a 75 mm piston **[assumed areas]**. A 0.5 gate alone does not compare different drivers fairly; displacement and distortion should sit beside it.

**Coverage.** Slowing the throat to regain loading also beams the top octave. Stored k sweep at 18 mm / 8 kHz, which equals 11.3 kHz at 1 inch: k 1/2/3/4 gives H 69/61/55/52. Slowing only V (`k_V` 3) kept H at 70 and moved V from 57 to 51 ([source](../../research/favorites_2026-11-20/THROAT_LOADING_LEVERS.md)). That is the most promising Crowe-X change because V is also what needs narrowing.

**The resonant exception.** `c3c1e9bb6bb9`, `5fe4e1d2043f`, `633fd6ee2f61` and `922e3376d3bf` read 2.1-3.1 at 900 Hz [similarity]. The two I opened have a narrow neck about 68 mm long at 1-inch scale. Re z swings from 3.2-3.3 near 910 Hz to 0.6 near 1.5 kHz (about 7 dB), on a coarse grid where one point carries the peak. Wobble is 3.7-4.7 deg. The project already rejected tuning a throat resonance to pass the load term (stored energy, same source as above), so these are not proposed. They do show that a pass/fail at 0.5 can be met by a resonance.

**Exit angle.** 2 to 7 deg at 25.4 mm changed H by 0.2 deg and Re z(1.2k) from .30 to .28 [solved]. Minor, but untested with a slower throat (`X07`).

## 4. Crowe-X variants

All eight mesh at 4,866-6,765 dofs (cap 24,000), couple round and fit the exploration envelope. Re z is **[proxy]**; its archive error is sd .05 at 900 Hz, .09 at 1000 and .08 at 1200 (500 horns, no fitting).

| Id | Change | Size mm | Re z 900 / 1000 / 1200 |
|---|---|---|---|
| X00, X01 | 36 and 25.4 mm controls (reuse stored solves) | 511x356x214, 509x354x214 | .30/.44/.64, .14/.20/.32 |
| X02 | 1-inch source, 36 mm wall slopes | 500x347x214 | .15 / .23 / .39 |
| X03 | 36 mm source, 1-inch wall slopes | 520x364x214 | .27 / .38 / .53 |
| X04 | `k_V` 3 | 509x322x214 | .16 / .25 / .43 |
| X05 | `k_H` 2, `k_V` 4, H 42 deg | 537x309x214 | .17 / .27 / .48 |
| X06 | L 185 mm, `k_V` 3 | 453x286x188 | .17 / .20 / .41 |
| X07 | X04 at 7 deg | 512x332x214 | .15 / .23 / .37 |
| R01, R02 | R-OSSE rectangle, same body, 36 and 25.4 mm | 500x360x234, 500x360x236 | not estimated |

- X05 exceeds 500 mm wide, so it is a bracket, not a candidate.
- Archive support [similarity]: Crowe-X `7f8f6b53cf36` (k 2.29) reaches .48 at 1.2 kHz with V 54.4 / 1.24, but is 597 mm wide and H is 74.3 / 4.43, falling to 69 at 11.3 kHz.
- I also trained a coverage emulator on 3,439 solves. Cross-validated error is 1.5-3.5 deg, but these 1-inch shapes lie outside its data and it missed the control's H wobble (3.4 against 1.5). It is **not** used to rank variants.

![sections](figures/sections.png)
![renders](figures/renders.png)

## 5. Crossover against vertical interference

37 stored EPW8 installed cases with existing (mostly 36 mm) horns, constrained alignment (seated at least -3 dB, on-axis ripple at most 3 dB) [solved fields, CPU recombination]:

| Crossover | Cases with a valid alignment | Median L_spk | Median worst cancellation in +/-20 deg | Null-test PASS |
|---|---|---|---|---|
| 800 Hz | 35 | 2.70 | -5.4 dB | 24 |
| 900 Hz | 37 | 2.80 | -7.2 dB | 1 |
| 1000 Hz | 37 | 3.03 | -8.8 dB | 0 |
| 1100 Hz | 36 | 3.27 | -10.3 dB | 0 |
| 1200 Hz | 22 | 3.57 | -11.8 dB | 0 |

**Correction, 17:10 ET.** These PASS counts use the alignment with the lowest L_spk. Choosing the alignment for the +/-20 deg window instead gives 30 / 12 / 0 / 0 / 0 passes of 33 cases at 800 / 900 / 1000 / 1100 / 1200 Hz, at some L_spk cost. See the [installation study](../crowex_1in_system_2026-12-14/README.md).

With fixed delay, 35 of 37 cases at 1200 Hz read `SCREEN_ONLY`. That means on-axis ripple broke 3 dB; it is not a pass.

Two equal sources aligned on axis give `20 log10 |cos(pi d sin20 f / c)|`, which tracks these medians at 1000-1200 Hz but is 1.5-2.5 dB optimistic at 800-900 Hz. Keeping it above -6 dB needs spacing of at most 371 mm at 900 Hz, 334 at 1000 and 279 at 1200. Applied to spacing = 190 mm + half the horn height (12-inch box), or 39 mm less (10-inch) **[estimate]**:

| Horn | Spacing 12 / 10 in | 900 Hz | 1000 Hz | 1200 Hz |
|---|---|---|---|---|
| 1-inch Crowe-X | 367 / 328 | -5.8 / -4.4 | -7.8 / -5.7 | -14.4 / -9.6 |
| scaled `4f95` | 344 / 305 | -5.0 / -3.7 | -6.5 / -4.8 | -11.2 / -7.7 |
| scaled `ddef` | 310 / 271 | -3.9 / -2.8 | -5.0 / -3.6 | -8.1 / **-5.6** |

Do not choose 1.2 kHz because loading improves. It is credible only for a horn about 240 mm high on the 10-inch box, and only just. **1000-1100 Hz is the better study point; 900 Hz stays the control.** Depth matters too: earlier work found about +0.09 L_spk per 10 mm of throat-to-cone offset, so `4f95` (286 mm) may lose installed what it gains alone. The existing `7432` installed score does not transfer to any changed exit.

## 6. Real 1-inch drivers

| Driver | Maker facts |
|---|---|
| [BMS 4550](https://bmsspeakers.com/wp-content/uploads/2021/12/bms_4550_t.data_.pdf) | 25.4 mm throat, 800 Hz recommended crossover, 80 W AES, 44.4 mm coil |
| [BMS 4552ND](https://bmsspeakers.com/wp-content/uploads/2021/12/bms_4552nd_t_data.pdf) | 25.4 mm, 1000 Hz, 80 W AES, 44.4 mm coil |
| [18 Sound ND1060](https://www.eighteensound.it/en/products/hf-driver/1-0/8/ND1060.pdf) | 25 mm, 1.6 kHz at 12 dB/oct or steeper, 40 W, 44 mm coil |

- A 900-1200 Hz crossover is unusual for 1-inch drivers; many are rated 1.6 kHz or higher. The two BMS models are the only ones found here rated at or below 1 kHz.
- These three sheets state no exit angle. They also give no diaphragm area or excursion limit. The BMS sheets state no filter slope with the crossover figure. Ask the maker, or measure the part.
- The BEM conclusions assume a uniform cap. A real annular diaphragm and phase plug can change the top octave, so a measured driver on a printed throat is needed before a build decision.

## 7. Proposed solves (Campaign A owns dispatch)

[`data/staged_proposal.csv`](data/staged_proposal.csv): 12 jobs, about 20 GPU-minutes. The factorial arms ran about 100 s apart (start to start) and an HF pass about 55 s; S2 and X06 are estimates.

| Stage | Jobs | Stop | Continue |
|---|---|---|---|
| A (4, ~8 min) | S1, S2, X05, X04 | Drop `ddef` if H or V at 11.3-12.7 kHz is over 6 deg from its steady angle. Stop 1-inch Crowe-X if X05 is under .45 at 1.2 kHz or H at 12.7 kHz is under 70 | Either body survives |
| B (4, ~7 min) | X02, X03, R01, R02 | If R02 does not hold better above 8 kHz than R01, limit the exit claim to Crowe-X | Exit effect repeats |
| C (4, ~6 min) | X06, X07, N1, N2 | No candidate meets promotion | Promote at most two |

**Promotion to an installed comparison (research proposal):** H 75-85 and V 45-55 through 12.7 kHz; wobble at most 3 deg per plane preferred, with H also reported from the crossover up; HF deviation at most 6 deg (provisional); Re z at least .5 at 1.2 kHz and at least .33 at 1.0 kHz; depth at most 220 mm, or an explicit depth penalty. 16 kHz reported only.

**Installed comparisons afterwards:** (1) matched pair, scaled `ddef` against `7432` on the 10-inch box, at 900, 1000 and 1100 Hz; (2) scaled `4f95` on the same box, to price depth. Score cancellation at +/-10 and +/-20 deg beside L_spk, since L_spk does not see loading.

## 8. Excluded results and reproduction

Excluded: `20261214T173611Z-screen-b2e150`, `20261214T173647Z-screen-bccf9f`, `20261214T173717Z-screen-6d66af` (driver cache collision) and the three historical contaminated runs `03ede0`, `335571`, `5f5b94`. Clean factorial runs: `12ddf7`, `400f12`, `e27674`, `2dcacc`, `64a9fb`, `310ddd`.

Scripts run with `.venv\Scripts\python.exe` from the repo root: `similarity_scan.py` (first argument `runs/analysis/crowex_1in_2026-12-14/sim1in.csv`), `similarity_pareto.py`, `scaled_hf.py`, `mechanism_and_drive.py`, `calibrate.py`, `xo_sweep.py`, `write_configs.py`, `figures.py`. `explore.py`, whose random scan was stopped unfinished, and `quick.py` are the rejected emulator route.
