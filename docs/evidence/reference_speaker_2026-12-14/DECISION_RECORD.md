# HornFab compact two-way: acoustic decision record

**Version 8, 15 December 2026, 22:27 ET (X04 and X08 solved at 220 mm; best overall crossover).** Section A10 is current, then A9, A8, A7, A6, A5, A4, then A3 and A2; they override later sections where they differ. Snapshots: [v7](DECISION_RECORD_v7_2026-12-15T0917.md), [v6](DECISION_RECORD_v6_2026-12-15T0100.md), [v5](DECISION_RECORD_v5_2026-12-14T2359.md), [v4.1](DECISION_RECORD_v4.1_2026-12-14T2235.md), [v4](DECISION_RECORD_v4_2026-12-14T2200.md).

- **Coordination:** `docs/coordination/installed_system/ACOUSTICS.md`
- **Requests:** `docs/coordination/installed_system/REQUESTS/ACOUSTICS_*.md`

**Goal:** a compact, affordable active two-way for home stereo, with DSP and an external subwoofer around 80 Hz. The HF1440, Crowe-X and the 420 x 620 x 420 mm 12-inch box are methodological references, not product choices.

**Labels**

| Label | Meaning |
|---|---|
| [solved] | Stored BEM fields |
| [estimate] | Solved field translated, with its validation |
| [similarity] | Solved horn read at another scale |
| [lumped] | Lumped box model |
| [archive] | Statistics over stored solves |
| [maker] | Manufacturer page |
| [assumed] | Assumption |

## A12. 16 December, 14:43 ET. Align the rear of the rollback and screen the actual asymmetric horn

Owner revision supersedes A11 tip-flush placement. Hold 220 mm for the 10-inch box. Cut the lower edge on axis and at 45 and 80 mm lateral offset. Check the whole return against the baffle before selecting projection. Keep the same horn for the pose comparison. No single universal offset.

- [Section data](data/rollback_sections.json) and figures/section_*.png cover P3, T10, L15 and L16. Natural P3 needs +12 mm at centre and +23 across the central 160 mm. The older T10, L15 and L16 natural controls need +30, +34 and +33 respectively across that strip. Retain their historical spacings only for replay. Flattening the front changes the working walls.
- [CMA seed](figures/section_P3_CMA_seed.png) versus [aligned return](figures/section_P3_aligned.png). b092a5fb77f2 shifts the lower rolled arcs as units to place their rear at the baffle at +17 mm. The transition changes late flare. The seed needs +23 mm. Cabinet meshes closed, sampled gap 7.39 mm aligned. Neither sealed, clearance-certified nor installed-solved. The cabinet cone tag reaches 105.1 mm radius, distinct from the 117.1 mm sweep proxy and 130.5 frame. No physical driver assumption. Independent fairing remains open because canonical half records regenerate the exterior. [DTU study](https://backend.orbit.dtu.dk/ws/portalfiles/portal/296069309/SMO_Manuscript_PRA_accepted_final_edit.pdf#page=22) supports testing diffraction, with no validation of this scallop.
- [CPU geometry](data/nest21.csv). The old curl cut indexed minimum y, the last point on all three hosts. Three nominal cuts duplicated their parents byte for byte at mesh level. Exclude *_curl. Start at maximum z instead. Shortening the remaining lower arc by 35% gave the first sampled proud fit at 80 vs 90 mm P1, 40 vs 50 P3, 90 unchanged N19. Grid starts at 40 in 10 mm steps. Projected overlap is diagnostic. Earlier deep P1 saddle refused 6.648 mm vs 8 mm shell guard. P3 saddle reduces centre drop 91.45 to 73.58 mm, working height 141.54 to 132.32. Upper compensation recovers only 1.33 mm of that proxy. No acoustic inference.
- [HF replay](data/replay_signed_hf.csv) and [fixed DSP](data/xo220/replay_x08_fixed.json). X08 E1 first-connected H 74.57 RMS 3.21 and V 52.60 RMS 1.91 deg across seven native 8-16 kHz bins, 68.03 x 49.67 at 16. X09 a40 H 71.55 RMS 5.20, V 48.75 RMS 2.89, mirrored V. At 220/+70 the same E1 filters give X08/E1 nominal raw worst within 20 degrees -5.24/-5.10 dB and 25-point worst -6.45/-6.00. Outside to 90 degrees -28.65/-31.25. Actual crossings 851/882 Hz. Filter gain 6.06 dB, ideal axial acceleration, 10 m, origins differ by 1.56 mm, no full-band or hardware claim. Reuse as LF comparison only.
- [Recovered variants](data/recovered_variants.json). Four completed 19/20 jobs recovered offline, 48/48 slope rows eligible under historic selection. Missing a_h was a logging assumption. Historical P includes the untrimmed twin. Never promote from P or feed defaults for missing targets into a new search. Earlier pull_batch.log shows 13 installed GPU-busy refusals and 13 standalone exit 3.
- Only live addition is runs/nights/p3_saddle21_20261216.yaml. P3 true-size half, 100 valid CMA budget then three one-shot controls, automatic release of the v25 pause. runs/20261216T194100Z-screen-fafb6c. EPW6, 25.4 mm, 2 degree auto cap, 10 m, yz only. Valid 21-point support to exactly 12699 Hz. home_p3_saddle_12699_w10_v1 uses R3 v60 with the 10-inch mismatch and exact endpoint, H 1500+ and V 2000+. Separate HF hold remains unsupported. No cross-score ranking. Seed ca9bd6251c35 H 77.34 RMS 9.12 V 63.57 RMS 12.68, min Re z 0.358 over the configured load band. Confirm high band, signed vertical, actual pose and combined field separately. No changes to shared production code.

## A11. The proven wide horn becomes the base (2026-12-16 12:48 ET)

- **Base:** `088231143735` at 1-inch size, 322 x 211 mm. H 75-78 from 1.5 to 10 kHz, V 48-52 from 3 to 10 kHz. Weak: top octave (H 62 at 12.7, 52 at 16 kHz) and loading (Re z 0.22 at 830 Hz).
- **Ten knobs** instead of 21 (`docs/knowledge/typologies/lean_parameters.md`). Size and shape wishes are score costs, not refusals.
- 30 mm longer throat: loading 0.60, angles kept to 10 kHz. Pinch: no wider top octave. Front edge squeezed to the owner's shape: H 92-138 degrees at 3-6 kHz.
- Fitted horns sit flush in a pocket in the box (`scripts/recess.py`).
- **Not started:** ten-knob optimizer run; fitted horn from the proven body.

## A10. Corrected pinch horns: top and bottom lead, one knob per property (2026-12-16 10:35 ET)

- **Owner correction:** 16 of the 25 v25 horns have the sides reaching further forward than top and bottom. That is backwards for a vertical angle narrower than the horizontal one. Their queue keeps running, as the owner asked.
- **New wall law** `directional_wall_v1` (`scripts/wall_law_family.py`, in-process research module; no production file changed): 18 free knobs at first (20 after the revision), each a measurable property. Lead, waist, mouth size and depth are met exactly. 0 of 150 first-generation horns refused; 13 of 150 over the whole box, all by the new "sides must not lead" rule.
- **Set:** W01-W25 (`scripts/wall_variants.py`, `figures/w25_symmetric.png`, `w25_asymmetric.png`). W04 (no pinch) and W07 (no lead) are controls.
- **Queue:** `scripts/wall_night.py`, `runs/wall_law_2026-12-16/`. It waits for the v25 run and the full-model checks. Then: every design once; each knob nudged alone (`KNOBS.md`); woofer-fitted speakers; CMA for 80 x 60 and 80 x 50 to convergence; best horns as speakers. Rehearsed with fake solves; not yet run on the GPU. Deadline 19 Dec 12:00.
- **Revised 10:50 ET, before any solve** (owner pointed to the ATH formulas; research pass done): ATH-type blend into the mouth, waist 17 mm instead of 12, turn rate capped as a knob, faster early top and bottom, throat length 0-45 mm. Now 20 knobs and 31 designs, with the real ATH BLD and its no-pinch twin solved first. Reasons and expectations: `docs/knowledge/GEOMETRY_LOG.md`.
- **Owner, 10:54 ET:** low confidence in this set (too alike, unlike our best horns). One solve per design only; the knob test and optimizer stages described above are switched off (`SINGLE` in `wall_night.py`).
- **Evidence so far is against the pinch:** horns 01-05 hold 57-65 degrees at 12.7 kHz; the unpinched `88a8041e88b8` holds 69. Not a matched comparison (KH-047).
- Guide: `docs/knowledge/typologies/throat_constriction.md`. Log: `docs/knowledge/GEOMETRY_LOG.md`.

## A9. 16 December, 09:44 ET: positions solved; 25 true-pinch variants queued

**Positions** [solved, half model], 10-inch, tolerance-mean L at about 867 / 918 / 980 / 1078 / 1176 Hz (`runs/pinched_cma_2026-12-16/positions.ndjson`):

| Speaker | 850 | 900 | 1000 | 1100 | 1200 target |
|---|---|---|---|---|---|
| X08 full pull-up, 220 mm | **1.47** | **1.68** | 1.94 | 3.13 | none |
| `88a8041e88b8`, 220 mm | 1.74 | 1.74 | 1.76 | **1.80** | 3.58 |
| `112940720ff8`, 205 mm | 1.64 | 1.69 | **1.72** | 1.81 | **2.38** |

The small 60 deg horns beat X08 from 980 Hz up on the 10-inch. The 12-inch is weaker above 900 Hz (2.4-2.5 at 980). Moving the horn 20 mm further forward was worse for all three horns (by 0.04-0.14 at 980 Hz). 205, 220 and 235 mm are close; 1176 Hz is usable only at 205 mm (2.4-2.5). 16 of 16 position solves finished at 09:48. Full-model BEM of the two best is queued after the variants (`scripts/full_confirm.py`).

**Owner, 09:25:** rectangular or superellipse mouths, corners pulled away, pinch running further into the sides, some lower edges shaped round the 10- or 12-inch; 25 variants, 5-10 optimizer solves each.

**Construction** (`scripts/native_pinch.py`, `variant_geo.py`, `variants25.py`): everything is in the native wall law. Corner sweep and ridge length use the smooth even anchor law (a first version with corner lobes left a crease on the centre line and was dropped). Pinch strength is solved for a target throat width, mouth radii for a target size. All 25 build; crease ratio 0.32-0.39 (1/3 = smooth).

| Variant | Size mm | Narrowest width mm, at | Steepest deg/mm (real part 1.8) | Forward mm |
|---|---|---|---|---|
| 01_real_throat | 264 x 222 x 121 | 10 at 27 | 1.42 |  |
| 02_medium_throat | 263 x 222 x 122 | 14 at 25 | 1.25 |  |
| 03_gentle_throat | 264 x 222 x 140 | 17 at 28 | 0.89 |  |
| 04_fast_top_bottom | 263 x 224 x 119 | 11 at 26 | 1.48 |  |
| 05_corners_far_back | 268 x 222 x 128 | 12 at 28 | 1.21 |  |
| 06_crisp_rectangle | 268 x 218 x 127 | 12 at 28 | 1.20 |  |
| 07_soft_superellipse | 263 x 224 x 126 | 12 at 28 | 1.20 |  |
| 08_flat_front | 272 x 220 x 142 | 12 at 32 | 1.02 |  |
| 09_ridge_to_mouth | 268 x 222 x 144 | 13 at 32 | 0.98 |  |
| 10_ridge_flat_front | 275 x 220 x 165 | 13 at 35 | 0.85 |  |
| 11_broad_ridge | 268 x 222 x 143 | 14 at 31 | 0.98 |  |
| 12_broad_ridge_flat | 275 x 220 x 150 | 16 at 28 | 0.93 |  |
| 13_best60_body | 248 x 226 x 126 | 13 at 25 | 1.35 |  |
| 14_best50_body | 266 x 231 x 138 | 13 at 24 | 1.47 |  |
| 15_fav013_body | 329 x 220 x 141 | 12 at 26 | 1.41 |  |
| 16_fav011_pinch | 263 x 243 x 136 | 12 at 29 | 1.14 |  |
| 17_fav010_rollback | 272 x 229 x 124 | 13 at 27 | 1.21 |  |
| 18_asym10_best60 | 248 x 226 x 126 | 13 at 25 | 1.35 | 80 |
| 19_asym10_real_throat | 268 x 228 x 123 | 10 at 27 | 1.39 | 80 |
| 20_asym10_flat_ridge | 275 x 226 x 159 | 13 at 34 | 0.90 | 65 |
| 21_asym10_fav013 | 329 x 228 x 141 | 12 at 26 | 1.41 | 85 |
| 22_asym10_gentle | 265 x 240 x 141 | 16 at 28 | 0.94 | 85 |
| 23_asym12_best60 | 255 x 232 x 130 | 13 at 25 | 1.34 | 75 |
| 24_asym12_wide | 335 x 236 x 141 | 12 at 25 | 1.42 | 85 |
| 25_asym12_ridge | 286 x 235 x 153 | 13 at 32 | 0.99 | 95 |

**Queue** (`scripts/variants_night.py`, `runs/variants25_2026-12-16/`): 17 symmetric horns, seed + 7 solves, 3 knobs, to 16 kHz; 8 woofer-fitted horns, seed + 5 complete-speaker solves, knobs pinch, top/bottom angle, spacing; then the best 5 symmetric ones as speakers with both woofers.

**Limits:** one CMA generation each, so this ranks starting shapes; it does not converge them. The horn-alone pattern above the installed solve's range comes from the untrimmed twin; a trimmed finalist needs its own 16 kHz solve.

## A8. 16 December, 08:57 ET: the true throat constriction, measured

**Correction to A7:** the `sculpted_rosse_dir_v2p` horns called "pinched" have **no constriction**. Their side walls only open (half-width 12.7, 16.2, 29.9 mm at 0, 20, 40 mm, real 1-inch size).

**Reference measured** from `ST260-BLD-v1.step` (`scripts/throat_compare.py`): side half-width 12.7 -> 4.8 mm at 25 mm, back to 12.7 at 52 mm; top and bottom open at once; passage area never under 0.97 of the exit; steepest wall-angle change 1.8 deg/mm.

**Why earlier recreations were wrong** (from the repo record): a local dent added to a finished horn that returns to it; an ellipse that bulges top and bottom, then stalls; an outward V channel, which carries an 8.5 kHz neck mode; and a flare delay, which makes an S-bend (16.9 deg/mm in Track C c2). The constriction belongs in the wall law: a negative side-wall start angle in the R-OSSE formula (KH-021, KH-023).

**Track C at 1-inch scale** [similarity]: H 78 deg at 12.7 kHz and 68-71 at 16 kHz, but V is uneven (RMS 11 deg). Hand-set shapes, never optimised.

**Options without the delay** (`scripts/pinch_options.py`, `geometry_pinch/options.json`, `figures/pinch_options_*.png`), geometry only, **awaiting owner approval, nothing solved:**

| Option | Side half-width min | Steepest deg/mm | Size mm |
|---|---|---|---|
| A, closest to the real part | 5.2 at 27 | 1.43 | 248 x 228 x 119 |
| B, long and gradual | 7.3 at 33 | 0.83 | 254 x 226 x 149 |
| C, soft | 8.9 at 32 | 0.69 | 254 x 226 x 158 |
| D, rectangular mouth | 5.2 at 30 | 1.16 | 265 x 210 x 142 |

## A7. 16 December, 03:03 ET: pinched-throat horns replace Crowe-X as the search start

**Owner, 02:43 and 02:51:** score mouth height toward the woofer and horizontal match to the woofer as soft penalties; try 60 deg vertical; improve throat loading, for example with pinched throats.

**Clearance.** Horn centre to woofer frame: 89.5 mm (10-inch, 220 mm spacing, frame radius 130.5) and 92.4 mm (12-inch, 250 mm, 157.6). X08 reaches 153 mm below its centre. Same horn, 10-inch, 220 mm [solved]: J 2.56 untrimmed, 2.18 at 30 % pull, 1.96 at full pull (the lip cut also differs).

**Woofer reference** (`data/handoff/woofer_h_ref.npz`): installed horizontal curves vary 0.1-0.3 dB rms between horns; 10- and 12-inch differ by 1.0 dB, so one mean reference serves both.

**Score `home_handoff_12k7_r3v50` / `r3v60`** (`scripts/handoff_cma.py`): H constant from 1500 Hz, V from 2000 Hz; + rms(horn - woofer)/2 dB over 800-1500 Hz, 20-60 deg; + soft size cost, height free to 200 mm; throat-load deficit at 2/3 (was 1/3); guard against a ringing neck. V onset moved from 1600 to 2000 Hz because a 200-230 mm mouth cannot hold 50-60 deg lower. Weights are choices [assumed]; check them against the installed speaker.

**Archive at 1-inch scale** [similarity], `data/handoff/scaled_replay.csv`, top of band about 11.3 kHz:

| Horn | Score v50 / v60 arm | Size mm | H / V mean (RMS) | H at 900 | Mismatch dB | Re z 830 / 1000 / 1200 / 1500 |
|---|---|---|---|---|---|---|
| X08 [solved at size] | - | 481 x 305 | 78 (2.3) / 55 (4.3) | 75 | about 4.2-4.5 | .12 / .21 / .31 / .50 |
| `dfd40d0bea35` | 2.66 | 305 x 226 | 82 (2.5) / 54 (3.1) | 107 | 1.6 | .20 / .32 / .55 / 1.02 |
| `14ee2e80052b` | 2.68 (v60) | 282 x 228 | 80 (2.6) / 56 (3.2) | 109 | 1.6 | .19 / .30 / .48 / 1.00 |

Loading is better above 1 kHz but still weak at 830 Hz for both. `klangfilm_lame_hv_core` holds Re z above 0.5 at this scale, with angle RMS near 9 deg.

**Method.** The generator accepts only a 36 mm exit, so CMA solves the exact enlargement; each checked horn is rebuilt and solved at true 1-inch size to 12.7 kHz before the box and woofer are added. **Running:** `scripts/cma_night.py`, `runs/pinched_cma_2026-12-16/`, arms P50 and P60 in turns, 11 knobs each. The X10 search was stopped after its first chunk; its horns are kept.

### A7.1 First complete speakers, 04:42 ET [solved at true 1-inch size, half model]

Tolerance-mean L, lower is better, +-20 deg dip held near 6 dB (`scripts/higher_xo.py`, `data/handoff/higher_xo.csv`). Actual crossings differ by up to 4 % in the first two columns.

| Speaker | 833-867 | 882-918 | 980 | 1078 Hz |
|---|---|---|---|---|
| X08, full pull-up, 10-inch | **1.47** | **1.68** | 1.94 | 3.13 |
| `9f2a3abf1a1b` (266 x 232 mm), 10-inch | 1.88 | 1.87 | **1.93** | **2.06** |
| same, 12-inch | 1.76 | 1.80 | 2.34 | no valid setting |

- X08 is still better below about 900 Hz, they tie at 980, and the pinched horn is better at 1078. Its Re z is about .43 at 1065 Hz against .25.
- One horn at one position (105 mm forward). The 4.0 to 1.0 dB better woofer match did **not** lower L below 1 kHz, so the weight of that term is not supported yet.
- The speaker J (2.70 against 1.96) is not a fair comparison: its pattern penalty still judges V from 1600 Hz, which costs this horn 0.82 against 0.31.
- At true size H narrows to 65 deg and V to 43 deg at 12.7 kHz. Top-octave hold needs more weight.
- The searches run under a logged size-policy exception (owner request 02:43, soft mouth-height penalty).

## A6. 16 December, 02:38 ET: the horn target was wrong below 1.5 kHz; real CMA started

**Width mismatch at the crossover** [solved, installed X08 at 220/+70 and the 12-inch equivalent], -6 dB horizontal:

| Hz | X08 | 10-inch | 12-inch |
|---|---|---|---|
| 898 | 77 | 173 | 141 |
| 1068 | 73 | 144 | 114 |
| 1345 | 77 | 97 | 91 |
| 1510 | 84 | 90 | 78 |

`home_w1_12k7_v1` holds one H angle from 900 Hz, so it penalises widening. The owner asked (02:04) for H to be free below about 1.2-1.5 kHz. New research target `home_handoff_12k7_r1` (`scripts/handoff_cma.py`, own process only): H constant from 1500 Hz, plus a mild cost when H is narrower than a floor rising from 75 deg at 1500 Hz to 110 deg at 900 Hz. **The floor and its weight are design choices [assumed], not yet validated against the installed speaker.** Replay of 38 stored horns (`data/handoff/replay.csv`): none holds about 80 x 50 and opens toward 900 Hz.

**Search audit** (35 searches with 15+ rows since 8 December, `runs/analysis/search_history.json`): best found in the last quarter of the run in 24; median 7 evaluations per knob, against the repo's 25 (compare) and 100 (converge). 12C/10C: 31 of 79 and 46 of 114 rows got a flat 1000 and gave CMA nothing to learn from. Crowe-X had 30 evaluations; X08 had none (every knob pinned).

**Running:** `scripts/cma_night.py`, 11 knobs, sigma 0.12, 40/40 sampled shapes legal; X10 (X08 seed), then X11 (430 x 295 mm compact seed). At least 275 horns, stop when the best gains under 1 % in 110, cap 1100. Each new best is solved installed on the 10-inch (half model). The random-mutation `speaker_loop` is stopped; its 8 speakers are kept. Best of them: X08 with full pull-up, J 1.96.

**Correction to A5:** the hourglass horns score well installed, but their standalone angle is poor (RMS 13 deg H and V for the strong one, 9 for the medium one). They are not finalists.

## A5. 16 December, 00:55 ET: asymmetric horn at +70; hourglass mouths

| X08 at 220/+70, tolerance-mean `L_spk` | 784 | 833 | 882 | 980 Hz |
|---|---|---|---|---|
| symmetric | 1.67 | 1.89 | 2.11 | 2.73 |
| E1_D80 | 1.51 | 1.72 | **1.90** | 2.37 |
| D60_F3 | 1.49 | 1.73 | **1.90** | **2.36** |
| F_dav-5 | **1.46** | **1.58** | 1.95 | 2.36 |


- **The gains add, partly.** At 882 Hz: symmetric +80 2.48, +70 2.11, +70 with the reshaped lip **1.90**. Every asymmetric arm at +70 beats both the symmetric horn and the normal position at every crossover shown.
- E1_D80 is the same horn with the last part of the lower curl removed (`figures/section_asym_hourglass.png`, `figures/render_speakers_asym_hourglass.png`).
- **Hourglass mouths exist in the archive:** of 54,596 distinct meshes, 577 are pinched more than 10 % at the centre line (`data/hourglass/`). Closest compact match `96fbce12e4f8` (444 x 280 mm, 246 at the centre,
  36 mm exit, 80 x 54, RMS 5.9 / 6.0). X08 becomes one through `g_sf_amt`: 0.40 gives 258 mm at the centre and 311 at the corners, against 305.
- Treble and hourglass solves are running (`REQUESTS/ACOUSTICS_2026-12-16T0053_owner_run_batch_p70_and_hourglass.md`).

## A4. Current position (23:38 ET): closer horn and asymmetric lip

Same method and limits as A3. Tolerance-mean `L_spk`, lower is better.

| X08 on `10in_28L` | 784 | 833 | 882 | 980 Hz |
|---|---|---|---|---|
| Normal position | **1.52** | 1.88 | 2.36 | none found |
| 220 mm, +70, symmetric | 1.67 | 1.89 | 2.11 | 2.73 |
| 220 mm, +80, symmetric (neutral half) | 1.89 | 2.07 | 2.48 | 3.23 |
| 220 mm, +80, **E1_D80** (reshaped lip) | 1.74 | 1.98 | **2.07** | 2.49 |
| 220 mm, +80, E1_D40 | 1.89 | 1.99 | 2.35 | 2.76 |
| 220 mm, +80, F_dav-5 (shallower lower half) | 1.59 | 1.88 | 2.22 | 3.08 |
| 220 mm, +80, D60_F3 (both) | 1.73 | **1.82** | 2.18 | **2.46** |

- **X08 at 220/+70 replaces 220/+80 as the symmetric lead.** It passes every strict gate at 833 and 882 Hz. Closer is better at every crossover (+70, +80, +90). Box clearance is 11 mm.
- **The normal position wins only below about 830 Hz;** at 833 it ties with +70. This answers A3.3 item 3.
- **The asymmetric lower lip works.** E1_D80 gains 0.42 at 882 Hz and 0.74 at 980 Hz over the neutral at +80. The predictions of ≤ 0.2, and of no normal-position setting at 882 Hz, both failed.
- **Unproven:** no asymmetric arm is solved above 4 kHz, and lip plus +70 has not been solved together. Both are requested (`REQUESTS/ACOUSTICS_2026-12-15T2338_asymmetric_X08_works_next_solves.md`).
- **Owner direction, 23:34 ET:** the 5° mean-angle limit is an ideal and must not stop exploration (`REQUESTS/ACOUSTICS_2026-12-15T2337_OWNER_angle_gate_report_only.md`).
- Data `data/xo220/` (`x08_nominal`, `x08_poses`, `asym_x08`, `reseed_controls`); figure `figures/asym_x08_882.png`.

## A3. Current position (v8, 22:27 ET): best overall speaker at 220 mm

Owner direction, 15 December: optimise for the best overall speaker, not strict adherence to gates. All [solved, 51 pt, ideal source]. Box `10in_28L`, 10PR320. Scripts `xo220.py` (gates),
`overall220.py`, `best220.py`, `final220*.py`; data `data/xo220/`; figure `figures/xo220_overall.png`. The fast score equals `speaker_score._evaluate_point` to 1e-6, and the gate engine equals
`robust_v2_gated` and the senior replay.

### A3.1 X04 against X08, same gates, filters and tolerance (matched LR8, best of LR2/4/8)
Margin in dB, worst of 25 points; positive passes. Own measurement window / one common window (601-1414 Hz).

| Filter corner | X04 | X08 | Actual crossing X04 / X08 | Phase at crossing X04 / X08 |
|---|---|---|---|---|
| 850 Hz | +0.56 / +0.31 | **+0.91 / +0.64** | 831 / 843 Hz | 13° / 18° |
| 875 | +0.38 / -0.05 | **+0.63 / +0.35** | 846 / 858 | 14° / 19° |
| 900 | -0.19 / -0.44 | **+0.22 / +0.07** | 862 / 876 | 13° / 20° |
| 925 | -0.70 / - | +0.00 / - | 886 / 901 | 12° / 21° |
| 950 | -1.05 / -1.28 | -0.21 / -0.40 | 904 / 909 | 10° / 22° |
| 1000 | -2.15 / -2.37 | -0.96 / -0.91 | 949 / 947 | 7° / 19° |

Nominal seated loss / ripple / drop at 900 Hz: X04 1.64 / 2.75 / 5.07, X08 1.42 / 2.29 / 4.69. Limiting directions are +20° and -20° at 848-1008 Hz, nearly balanced. Seated loss is worst at -10°.
X08's 900 Hz pass survives the common window; X04's 875 Hz pass does not. X08 also has the better 16 kHz pattern (68.3 x 49.6 against 62.3 x 40.6).

### A3.2 Best overall crossover, equal budget for every speaker
Independent horn and woofer corners and slopes, delay, gain and polarity. Loss = `L_spk` averaged over the 25 tolerance points with the EQ frozen; **lower is better**. The ±20° dip re on-axis at the same
frequency is held ≤ 6 dB over tolerance, and incoherent settings (seated loss > 6 dB) are removed. "-" = none found.

| Speaker | 784 Hz | 833 | 882 | 980 |
|---|---|---|---|---|
| **X08, 220/+80** | 1.90 | **2.08** | **2.49** | **3.23** |
| X04, 220/+80 | 2.12 | 2.53 | 2.88 | 3.53 |
| X04, 220/+120 | 2.96 | 3.15 | 3.33 | 4.32 |
| X04, normal position (322 mm) | **1.69** | 2.09 | - | - |
| dd78 on the same box (R6) | 1.85 | 2.28 | 2.65 | - |
| dd78, large 10-inch box | 1.88 | 2.35 | 2.61 | - |
| 7432, 12-inch, R1 pose | 2.21 | 2.53 | 3.66 | - |
| *X04 220/+80 with an undisturbed woofer (ceiling, not a design)* | *1.53* | *1.63* | *1.89* | *2.13* |

- **Almost every winner uses a gentle horn filter (LR2) and a steep woofer filter (LR8).** Matched LR8 at a similar crossing costs X08 about 0.9-1.3.
- **X08 at 833 Hz passes all the existing gates as written** (1.51 / 2.35 / 5.86 against 3 / 3 / 6). At 882 Hz it misses the drop limit by 0.19 dB before EQ.
- **Why the strict choice scores worse:** it leaves a step of about 5 dB in the in-room response near 800 Hz, because the disturbed woofer beams downward just below the crossover.
- **Woofer disturbance** re the normal position, 700-1200 Hz, ±20° V: X04 5.0 dB rms, X08 4.1, X04 at +120 5.8. X04 loses 4-6 dB on axis and up to 8.7 dB at +20°; X08 loses about 4 dB on axis.
- Driver travel stays small in this ideal model (≤ 0.14 mm peak at 100 dB, 1 m; assumed 16 cm² diaphragm). Distortion and output at 830-900 Hz are not modelled.

### A3.3 Decisions
1. **X08 replaces X04 as the one-inch lead.** X04 is kept as the matched parent for mechanism tests.
2. Working crossover: horn LR2 with woofer LR8, actual crossing 830-880 Hz. 1000 Hz is not attractive at this pose for any horn tested.
3. **Open question: is overhang worth it?** At ≤ 833 Hz X04 is better in the normal position. X08 has not been solved there, so it is the first requested solve.
4. E1_D80 against neutral X04 is specified and second. Its expected gain is small, because it moves the lower edge only 1.5 mm. F_dav-5 (12.6 mm) is better aimed at the shadow.

### A3.4 Predictions scored
A2.3 said X04 would be robust at 900 Hz at both poses. **It is not.** The woofer change was 5.0 dB (+80) and 5.8 dB (+120), not the 3 dB carried over from R1. Horn fields can be translated;
woofer fields under a horn cannot be transferred between poses either.

### A3.5 Limits
`L_spk` covers 300 Hz-8 kHz with ideal drivers, uses the standalone horn above 4 kHz and is not a listening-test rating. Ranking by it alone is unsafe: without a dip limit and a fixed crossing it chose
600-700 Hz crossovers and hid 10-40 dB nulls (`score_only_*_REJECTED.csv`). Global optimality is not claimed; the X08 settings repeat within 0.001 over three seeds.

## A2. Position at 09:17 ET (v7)

Robust = all 25 delay/gain points (±0.05 ms, ±0.5 dB) keep the ±20° vertical drop ≤ 6 dB, seated ≥ -3 dB and ripple ≤ 3 dB, with support. Numbers are the worst corner in dB; "-" = no
robust setting. Refined search (0.01 ms / 0.25 dB). Ideal source throughout: no driver response, distortion or unit spread.

### A2.1 Demonstrated: installed [solved, 51 pt]
| Case | Spacing | 800 | 850 | 900 | 1000 Hz |
|---|---|---|---|---|---|
| 12-inch, 7432, flush control | 368 mm | - | - | - | - |
| 12-inch, 7432, **R1 pose** (+80 mm forward) | 265 mm | 4.63 | 5.42 | - | - |
| 10-inch, dd78, 420 x 620 x 420 control | 303 mm | 5.02 | 5.40 | - | - |
| 10-inch, dd78, **R6** 300 x 470 x 320, 29.74 L | 313 mm | 5.63 | - | - | - |

- **R1: the pose helps, the estimator fails for overhang.** The frozen estimate had 900 Hz robust (5.13 dB); solved, it is not. The translated horn field was right (0.32 dB / 2.0° over
  ±20° V, 700-1200 Hz). The woofer field changed 3.01 dB rms against a 1 dB limit. Swapping fields one at a time (`scripts/r1_decompose.py`) puts the whole miss on the woofer.
- **Rule:** horn fields may be translated. Once the horn overhangs the woofer, the woofer field must be solved.
- **R6: the compact box works, narrowly.** The frozen prediction held (800 Hz 5.7 ± 0.5 dB, 850 not robust), but the coarse grid finds no robust row and only refinement does. Flush estimates
  on this box read 0.24 dB low.
- Data: `data/r1_verification/`, `data/r6/`, `data/x04_r1/refined_robust.csv`.

### A2.2 Demonstrated: one-inch horns [solved, standalone]
| 25.4 mm exit | V throat `g_k_v` | H mean (RMS) | V mean (RMS) | 16 kHz H x V | Re z 900 / 1200 Hz |
|---|---|---|---|---|---|
| 310ddd | 1 | 75.5 (1.5) | 56.3 (1.7) | **69.3 x 55.8** | 0.16 / 0.30 |
| X04 | 3 | 76.9 (1.5) | 55.0 (3.0) | 62.3 x 40.6 | 0.21 / 0.42 |
| X06 | 3, H wall 42° | 84.7 (1.7) | 56.9 (3.4) | not solved | 0.18 / 0.36 |

H over 1.2-12.7 kHz, V over 2-12.7 kHz. Figure: `figures/onein_throat_trade.png`.
- **The slow V throat costs 16 kHz in both planes.** The frozen predictions for X04 band B and for the X06 means failed. X04 is no longer the HF lead; the fast throat (`g_k_v` 1) is.
- Mean coverage is about 2.0 x wall angle in both planes on these bodies, so 80 x 50 needs about 39.6° H and 25° V.
- **Next horn, X08** (481 x 305 x 193 mm, not solved): fast throat, those angles, shorter body.

### A2.3 Predicted, frozen before the solve: 220 mm spacing on the R6 box (owner's starting point)
| X04, 220 mm | 800 | 900 | 1000 Hz |
|---|---|---|---|
| woofer field unchanged, +80 / +120 | 3.45 / 3.44 | 4.04 / 4.03 | 4.94 / 4.87 |
| woofer changed as in R1, +80 / +120 | 4.22 / 4.39 | 5.49 / 5.50 | - / - |

900 Hz should be robust either way. 1000 Hz is undecided and depends on woofer scattering. `data/pose220/bounds_frozen_2026-12-15T0916.csv`, sha256 `726e0a8e…8072`.

### A2.4 Overnight 12C / 10C searches [28-pt screen, not pooled with A2.1]
The top three solved rows of each have no robust setting at 800, 850 or 900 Hz (`data/queue2/robust_12C_10C.csv`). They are not product candidates at the flush pose.

### A2.5 Proposed and uncertain
- Queued by Engineering: X04 control, 220 mm / +80, 220 mm / +120. Requested: X08 standalone with HF bands, then installed at 220 mm if it passes
  (`REQUESTS/ACOUSTICS_2026-12-15T0916_…`).
- Asymmetric arms are deferred until the symmetric comparison shows what still binds. E1_D80 is next if woofer scattering blocks 1000 Hz.
- **Correction:** this lane told the owner that no asymmetric horn had been solved. The Salmon saddle `2df56fcb6bcb` (run `20261025T061256Z-screen-3644f6`) is one: 1.495 dB up/down difference at
  ±30°, 962 Hz, standalone. No asymmetric horn has been solved with a woofer.
- **Hardware unknowns:** a real 1-inch driver at 900-1000 Hz into this low loading; driver body, flange and lead clearance under overhang; woofer excursion clearance.

## A1. The one-inch aperture is the primary HF lead (v6) — demonstrated [solved, ideal source] unless labelled

Figure: `figures/aperture_matched_polars.png`. Data: `data/hf_results/` (`aperture_matched.*`, `hf_new_*`), `data/r5/`. Identity checked per observation:
run, design hash, exit (brief), cache key, n_dof, band status (`hf_new_status.csv`). The same design hash `2e92fec2ee09` carries the 36 mm S00/S01/S10/S11
and the 25.4 mm runs; the exit is in each run's brief.

**1. Matched exit-radius experiment** (same Crowe-X knobs, 2 deg start, near-flat auto caps 516 / 364 mm; only the exit radius and the OS r0 it implies differ):

| Exit | H / V at 12.7 kHz | H / V at 16 kHz | H / V at 18 kHz | DI 8 → 16 kHz | Re z 900 / 1200 Hz | midband 900 Hz-8 kHz |
|---|---|---|---|---|---|---|
| 36 mm (S00 + 7432 F1 bands) | 62.7 / 58.7 | 43.3 / 44.6 | 38.4 / 39.1 | 12.0 → 16.1 dB | 0.36 / 0.62 | reference |
| **25.4 mm (310ddd + band B)** | **74.9 / 56.3** | **69.3 / 55.8** | **64.4 / 58.2** | **11.6 → 12.6 dB** | 0.16 / 0.30 | widths within 1-3 deg |

The advantage survives the matched comparison in full (+26 deg H, +11 deg V at 16 kHz). No axial dip (≤ 0.5 dB), so the width is not produced by an on-axis
null; DI stays flat to 18 kHz (constant directivity in power, not only in two planes). Edge levels and full maps in the figure. The cost is loading below
about 2 kHz (Re z roughly halved).

**2. Actual 1" geometry vs similarity.** X04 (= 310ddd + `g_k_v` 3) and X05 (`g_k` 2, `g_k_v` 4, `g_a_h` 42) are actual 25.4 mm geometries; S1 `ddef` and
S2 `4f95` are 36 mm solves read at f / 0.706 (similarity). Similarity matched its frozen predictions for `4f95` (H 75.7 / V 42.3 at 12.7 kHz-equivalent)
but **collapses V to 35 deg at 16 kHz-equivalent**; the actual 1" Crowe-X holds V 56. The S3 "scaled 4f95" row is therefore superseded by the actual 1"
Crowe-X line.

**3. Within-body levers on the 1" exit [solved pairs]:** `g_k_v` 1 → 3 narrows V at 12.7 kHz 56.3 → 49.8 deg and raises Re z 0.16/0.30 → 0.21/0.42 with H
unchanged (X04 vs 310ddd). Slowing the H throat (`g_k` 2, X05) raises loading further (0.23/0.49) but costs H at 12.7 kHz (72 vs 75.8). So: keep the H
throat fast, use the V throat law to trade V width against loading, and set the H plateau with `g_a_h`.

**4. R5 (36 mm, 2 x 2) [solved]:** at 12.7 kHz the steep exit wall widens (+9 H / +7 V) and the strongly curved cap narrows (-14 / -11); they cancelled under
`cap: auto`. Below 6 kHz the corners agree to 0.00 deg. Source curvature is therefore a first-order HF variable for 36 mm drivers and a real-driver
measurement question; at 25.4 mm the cap sag is smaller and the effect should be smaller (not measured).

**5. 36 mm archive [solved]:** R7 (`f9e06f122c15`, `c9c87b86c8b7`, `b8675f98dee6`) 42.6-43.0 x 41.6-41.8 at 16 kHz; calibration 5 ok (beak 42.7 x 45.8,
v2f 41.1 x 40.6, wall control 41.2 x 40.4, rolled 36.3 x 36.7, klangfilm 29.7 x 30.3), 4 unresolved (3 DOF-cap refusals, 1 record refusal). The early-V-opening
beak gains about 4 deg V but nothing in H: V opening is a V lever, not the H lever. Every 36 mm family is now measured at 30-46 deg at 16 kHz.

**6. Smallest route to about 80 x 50 through 16 kHz (1" architecture):**
- Base: 310ddd / X04 already give H ≈ 75 plateau and 69-75 at 12.7-16 kHz, V 50-56.
- **Next arms (requested, `REQUESTS/ACOUSTICS_2026-12-15T0055_…`):** band B for X04 (does the loading-improved variant keep 16 kHz?), then **X06 = X04 +
  `g_a_h` 42** (mouth 560 x 322 mm, 6.7 k dofs) aiming H 78-81 / V 50-53 with H/V 72-76 / 46-50 at 16 kHz [prediction].
- Loading: with Re z ≈ 0.21 at 900 Hz the low end of the band depends on the driver (Components request `…T0050…`); realistic crossover for the 1" route
  is 900-1200 Hz subject to the installed result below.
- Not pursued now: steeper exit angle at 25.4 mm (would cost loading; H already holds), tranche 2 at 36 mm (deferred).

**8. One-inch installed shortlist — SUPERSEDED by A2 (R1 falsified the overhang rows, which assumed an unchanged woofer field; the 1000 Hz claim and the solve request are withdrawn; kept as history)**
(`scripts/onein_installed_estimate.py`, `data/hf_results/onein_installed_estimate.*`). Worst-corner SYS-18 drop at 25 tolerance points (support gate v2), blank = not robust:

| Woofer, pose | Horn | 800 | 900 | 1000 Hz |
|---|---|---|---|---|
| 10" (10PR320), R1-like (-103, +80) | 1" 310ddd / X05 / 36 mm 7432 | 3.25 / 3.31 / 3.19 | 4.45 / 4.46 / 4.21 | **5.55 / 5.61 / 5.28** |
| 12" (12PR300), R1 | same | 4.38 / 4.40 / 4.10 | 5.51 / 5.67 / 5.13 | - |
| 10", flush, pocket -30 mm | same | 5.16 / 5.09 / 5.08 | - | - |
| 12", flush -30 mm | same | 5.93 / 5.93 / 5.58 | X05 only (5.87) | - |

Findings: (a) **the exit barely changes installed interference** (1" within 0.1-0.35 dB of 36 mm at every pose): the aperture costs loading, not integration;
(b) **the Crowe-X body overhanging a 10" at the R1-like pose is the first configuration estimated robust at 1000 Hz**, which is where the affordable 1" drivers
are rated; (c) the 12" is robust to 900 Hz at R1. Overhang is the lever: forward + lower beats lowering alone.

**One-inch installed shortlist (prediction, owner chooses):**
1. **10PR320 + 1" Crowe-X (X04 now, X06 if it passes) at an R1-like overhang pose**, crossover 900-1000 Hz LR4, affordable 1" driver (D290Py-B / 5530ND / DH450 /
   BMS 4550 subject to Components' low-band data). Horn 509 (X04) or 560 (X06) x 322 x 214 mm.
2. 12PR300 + the same horn at R1, 800-900 Hz; more headroom, larger box.
3. Fallback: 10" + pocketed top at flush, 800 Hz only.

**Smallest decision-making solve:** X04 on the 10PR320 at the R1-like pose (-103, +80) in a box with ≥ 10 mm frame land (the R6 box, or the 420 x 620 x 420
control with the woofer lowered 10 mm), 51-point grid, 25.4 mm exit keyed in the identity, cone-zone gate per adjudication A (the 10" moving cone top sits about 14 mm
closer to the lip than the 12"'s, so the lip clearance must be re-measured on the mesh). Before it: R1 (36 mm, 12") validates the overhang
estimator; since the field is nearly exit-independent, a passing R1 transfers to the 1" horn. **Falsifier:** solved 10" worst corner at 1000 Hz > 6 dB.

**7. Asymmetric mechanisms, kept distinct (geometry delivered; acoustics unsolved):**

| Mechanism | Arrays / spec | Isolates | Spacing effect [derived] |
|---|---|---|---|
| Neutral half span (oracle) | `geometry_e1/` (7432), `geometry_e1_1in/` (X04) | route parity | 0 |
| E1 lower lip curl | both bodies | shadowing at fixed pose | ~0 frontal; lip 21 mm farther from cone |
| F lower-half flare (a_v -5) | both bodies | internal V asymmetry | 7432: +8.6 mm lowering (body-bound), -17.6 mm extent; X04: -12 mm more extent |
| T lower-lip timing (±15 mm) | both bodies | vertical exit timing | none |
| R6b pocketed cabinet top | request `…T2359…` | cabinet-side spacing | 30 mm → 900 Hz robust on 10" [estimate] |
| G exterior-only relief (conforming underside / chin) | **capability question**: the half-span route uses the offset shell; G needs an explicit outer surface | exterior diffraction vs internal flare | depends on the fairing |

**Which two after R1:** if R1 shows woofer-field change > 1 dB (shadowing), **E1_D80** and **G** (both attack shadowing / diffraction at the same pose);
otherwise **F_dav-5 on the 1" body at its lower legal pose** and **R6b** (both attack spacing, which dominates robustness: 10 mm ≈ 0.3 dB). In either case
compare matched DSP first, then the equal-budget robust refit, with the signed vertical diagnostics (`scripts/signed_v.py`: upper/lower edges, lobe
tilt, ±10-40 deg levels, horn-woofer relative phase) and floor/ceiling groups.

## A0. Night session results (v5): demonstrated, predicted, proposed

Labels: **[solved]** stored BEM fields; **[screen]** 28-frequency installed search grid; **[derived]** arithmetic on stored data; **[prediction]** frozen before a solve;
**[proposal]** a request, not run. Hardware uncertainty (real driver phase, unit spread, mechanical clearances) is unmeasured throughout.

### A0.1 Installed (12-inch control box) — R1 and R6 status superseded by A2.1
- **Queue 2 [screen, 28 pt, rev6d cache]:** all 68 rows pick 800 Hz LR2; L_spk 2.56-2.71; one tight lineage (v2p FAV-010, 453-474 mm wide).
  Robust search (support gate v2 at every tested point) on the top 12: **10 robust at 800 Hz (all LR4, worst corner 5.7-6.0 dB), none at ≥ 850 Hz.**
  The screen's LR2 picks are not tolerance-robust; at a robust setting L_spk rises from about 2.56 to about 2.9. Leaders `9b473a72c747` (466 mm) and
  `058aa1746879` are interchangeable at system level; one 51-point verification of `9b473a72c747` would represent the lineage (smallest useful request,
  priced at ≈ 8 GPU-min, not filed while R1/R6 are pending). Kept separate from the 51-point cohort (§1.2).
- **Signed vertical diagnostics [solved, 7432 control]:** through 750-1270 Hz the 12-inch woofer's vertical beam is 107-128 deg and the horn's 76-121 deg,
  both steered 3-9 deg downward. The vertical plane is roughly matched at the crossover; the mismatch is horizontal (horn ≈ 80, woofer ≈ 115 deg).
  `scripts/signed_v.py`, `data/signed_v_7432_12in_control.txt`.
- **R1:** cone-zone gate adjudicated **A** by this lane (moving cone+surround clear by 12.5 mm, frame by 12.1 mm; the 1.83 mm reading is the static margin annulus, front-view shadowing not penetration); Engineering accepted it (D-ENG-14) and queued R1 from runtime rev6h. Not yet delivered. Verifier `scripts/r1_verify.py` is ready and refuses to run if the frozen prediction's digest changes; `predict_pose.py` now
  writes re-runs to a separate file. Mechanical clearances the runner does not test remain **UNRESOLVED** in any R1 claim.
- **R6 [proposal, amended 23:50]:** woofer 141 mm below the top for a buildable ≥ 10 mm frame land, so R6 = box size + 10 mm spacing; the spacing part is estimated on CPU (`scripts/r6_spacing_estimate.py`): **+10 mm costs ≈ 0.3 dB at the 800 Hz worst corner and loses robustness at 850 Hz** [estimate]. Every 10 mm of spacing matters at the robust edge, which is why the spacing levers (R1 pose, lower flare, cabinet pocket) rank above further midrange constancy. Originally: matched pair, only the cabinet changes (dd78 / 10PR320, 420 x 620 x 420 vs 300 x 470 x 320, identical horn pose relative to top and
  baffle), same DSP first then robust refit; frozen prediction ±0.5 dB at the worst corner (`REQUESTS/…T2310…`).

### A0.2 Woofer-conditioned asymmetric geometry [derived from the production generator; acoustics not yet solved]
Explicit half-span arrays for the 7432 body (`geometry_e1/`): neutral N (oracle: equals the stored quarter and its mirror to 4e-13 mm), lower-lip wrap E1
(D 40/80/120), lower-half flare F (a_v ±5 deg), lower-lip timing T (±15 mm); upper half byte-identical in every arm; wall 3.0 mm; generator self-approach
check passed. **Findings:** lip shortening alone barely changes the frontal lower extent (-0.9 mm at D = 80) but moves the lip's rear reach 21 mm away
from the baffle at the R1 pose (less cone shadowing, less overhang). **The lower-half flare is the extent lever:** a_v -5 deg removes 17.6 mm of lower
extent. At R1 the binding spacing limits are the horn body and driver behind the baffle over the cabinet top, so a sloped or pocketed cabinet top is
a cost-free lever for the product box. Ranked matrix A-G with falsifiers in `geometry_e1/README.md`; requests R4-C (CPU mesh parity), R4-F1
(standalone F, ≈ 1-2 GPU-min), R4-F2 (installed F, ≈ 8 GPU-min, conditional), E1 only if R1 shows woofer-field change > 1 dB.

### A0.3 HF16K science [solved archive + derived]
- **Pinned inventory:** full.csv sha `b41f5e9e8281372d` plus a direct scan of analysis, hf-research and runtime roots: 2,544 HF observations, 610 hashes,
  **97 with native 16 kHz**. R7 corrected to three designs (`cc281ea5e199` already has A10 EPW8 bands).
- **What sets 16 kHz width (99 designs):** every v2p, Crowe-X and rolled design is 36-44 deg at 16 kHz (the owner's 41-43 deg observation holds there).
  The exception is `directional_parent_v1/v4` (December throat bank): 52-57 deg at 16 kHz and 74-83 deg H at 12.7 kHz, with a slow 2 deg H start, early
  V opening (11-14 deg) and an H waist near z = 40 mm; compact (366 x 330 x 181 mm) but midband V RMS ≈ 9.7 deg. Across designs, V width at 16 kHz tracks
  the V wall angle at 20 mm (Spearman +0.77). Cross-family correlation only.
- **All HF runs wait on Engineering integrating `tools/hf` into the canonical tree (D-ENG-12); order after that: R7 → aperture test → calibration → k_v pair → tranche 2.**
- **Calibration cohort [proposal]:** 9 designs, one per mechanism, none with any stored response above 8 kHz, manifest in F1's schema, frozen predictions
  and a falsifier (`REQUESTS/…T2300…`). Exact duplicate found and excluded (`dac2ade0096d` = `20247d07ab7e`).
- **Smallest matched mechanism test [proposal]:** `g_k_v` 0.5 / 1.5 on the S00 body changes only the V throat law (H byte-identical), shape-checked
  (6.4-6.7 k dofs). Prediction V ≈ 66 / 48 deg (kv 0.5) at 12.7 / 16 kHz; falsifier: within-body slope < 0.2 deg per deg (`REQUESTS/…T2317…`).
- **Sparse-grid calibration [derived, 72 dense records]:** two- or three-point HF screens hide > 5 deg vertical collapses in 17-25 of 72 designs; the 7-point ext
  A+B set hides 12 of 72 (H: 2). Bands A+B are the minimum screen and every finalist needs a dense confirmation.
- **Full diverse selection [proposal]:** pool 8,318 → 582 preselected → geometry descriptors → 48 by within-family farthest-first → curated to 28 across 15 groups
  and 27 runs (no run > 4 %), none with stored HF; tranche 1 = calibration 9 + the 1" aperture test, tranche 2 = 18 (`REQUESTS/…T2345…`,
  `data/hf16k/final_selection_v1.*`, gallery `final_selection_v1_gallery.png`). Every considered row has a reason in `ledger_all.csv`.
- **Horizontal is the universal 16 kHz deficit:** across 50 designs with a plateau, H at 16 kHz falls 28-43 deg below its own plateau in every family, while
  `directional_parent` holds V. The 1" exit (aperture) is the leading H hypothesis; the single stored 25.4 mm design gets a band-B test.

### A0.4 Drivers (Components evidence consumed) — `DRIVER_ADJUDICATION.md`
Tolerance-robust installed crossovers exist only at 800-850 Hz at today's spacings, so two consistent routes remain:
**Route L** (1.4" HF1440 / ND1460A class at 800-850 Hz; consistent with every solved result; inherits the 36 mm HF narrowing) and **Route H**
(affordable 1" D290Py-B / 5530ND / DH450 at 1.0-1.2 kHz; better HF width from the smaller exit, ≈ 5 dB less diaphragm displacement than at 900 Hz on a
1" Crowe-X body [derived]; **requires geometry that makes 1.0-1.2 kHz robust, not yet shown**). BMS 4550 is the only 1" rated at 800 Hz and has no
independent data: the highest-value data gap (request to Components `…T2313…`).

**Spacing sweep [estimate] (`DRIVER_ADJUDICATION.md` §6):** lowering the horn (cabinet pocket assumed) makes 900 Hz tolerance-robust on the 10" from
about 30 mm lower, but 1.0-1.1 kHz never becomes robust even 60 mm lower on 10" or 12". The affordable 1" route therefore lands at **900 Hz on a 10"
with a pocketed top** (D290Py-B is rated 900 Hz at ≥ 18 dB/oct) or at 1.2-1.6 kHz on an 8".

### A0.5 Updated complete-speaker recommendation (owner chooses; nothing here selects)
| Row | Complete speaker | Status after tonight | Next decisive evidence |
|---|---|---|---|
| **S1** | 10" (10PR320) + `dd78` 452 mm, Route L, 800-850 LR4 | Best installed evidence; HF fails 12.7 kHz (H 50 deg) | R6 (product box), HF mechanism transfer |
| **S2** | 12" + v2p wide lineage (`9b473a72c747` / `e914`), Route L, 800 LR4 | Robust at 800 across the lineage (Queue 2 10/12; cohort); HF fails (lineage) | k_v / R5 mechanism, then a v2p HF repair |
| **S3** | 10" + 1" scaled `4f95` (400 mm), Route H | Only arm with HF hold to 12.7 kHz (similarity); loading low | R2 Stage A; geometry for robust 1.0-1.2 kHz |
| **S4** | 10" + `f9e06f122c15` (400 mm) | Clean midband; `c9c87b86` alternate shows deep 40-80 deg V notches | R7 (3 designs) |
| **S5** | 8" + `b8675f98dee6` (348 mm), Route H at 1.2-1.6 kHz | Blocked: 8PR155 record incomplete | Components item 5; then one 8" installed case |
| **S6 (new, research seed)** | `directional_parent_v4` family (366 x 330 x 181 mm) | Only family holding 52-57 deg at 16 kHz; midband V poor | LF screen of `28751f8797e2`; combine its throat with a v2p / Crowe-X midbody |


**Woofer size implications (the large 420 x 620 x 420 control box is kept separate from product boxes):**

| | 8-inch | 10-inch | 12-inch |
|---|---|---|---|
| Product box (bass reflex, sub at 80 Hz) | ~15-20 L [assumed] | ~28-35 L (R6 tests 300 x 470 x 320) | ~40-45 L |
| Headroom 80-100 Hz, 1 m half space [lumped, natural response] | not modelled (record incomplete) | 112-122 dB displacement-limited | 112-122 dB |
| Tolerance-robust crossover found [solved / screen] | none (no case) | 800 Hz 6/8, 850 Hz 4/8 cases (cohort) | 800 Hz 10/25 cohort, 10/12 Queue 2; 850-950 rare (LR8) |
| Natural route | H (1" at 1.2-1.6 kHz) | L now; H if spacing falls | L |
| Woofer price evidence [Components] | 8PR155 not verified | PRV 10W650A US$77.91; 10PR320 8-ohm not verified | not in the economics file |
| Sub handoff (section 5.1) | box F3 likely above 80 Hz: needs EQ / complementary targets | stacked sum: worst dip ≤ 1.9 dB for natural F3 ≤ 80 Hz (delay and polarity only) | easiest |

**Seeds for later integrated optimisation (no new fitness id):** `7432736f593c` (+ `g_k_v`), `9d499c9cbb71`, `28751f8797e2`, `8c7c56b6a5fb`,
`9b473a72c747`, `dd78be3866b6`, `2c313fc0707c` (pending calibration), `4f9521493af3` (1" route), `e3225da2241d` (installed 900 Hz leader).

## A. Shortlist of complete speakers worth building, and the smallest experiments that separate them

Every row is a complete active two-way with DSP and an external subwoofer handed off near 80 Hz. Sizes are assembled envelopes [estimate: horn on a bass-reflex box, horn width governs]. Acoustic quality is reported apart from size. Nothing here is a product selection; the owner chooses.

| Id | Concept | Woofer / box | Horn (W x H x D mm) | HF driver | Woofer-horn crossover [solved/estimate] | Assembled W x H x D | Evidence | Main open risk |
|---|---|---|---|---|---|---|---|---|
| **S1** | Ten, proven installed | 10-inch, ~28-35 L reflex | `dd78be3866b6` 452 x 304 x 261; 2.45 / 2.13 deg | 1.4-inch class, 36 mm exit (driver open) | **800 LR4 and 850 LR4 robust, support-gated** (worst corner 5.05 / 5.40 dB) | ~452 x 775 x 320 | Best installed 10-inch evidence | **Fails the 12.7 kHz gate** on its stored HF bands (legacy source): H 72 / 55 / 50 deg at 8 / 10 / 12.7 kHz, V 46 / 39 / 49 (v4 said unsolved; corrected) |
| **S2** | Twelve, widest steadiness | 12-inch, ~40-45 L reflex | `e914a2d42736` 466 x 311 x 286 or `cc281ea5e199` 457 wide; 1.8 deg | 1.4-inch class | 800 LR4 robust (e914, 5.75 dB) | ~466 x 870 x 400 | Installed 12-inch; best standalone constancy; most headroom | **Fails 8-12.7 kHz** (H 48 deg at 12.7 kHz): needs the exit/source answer (R5) |
| **S3** | Compact one-inch | 10-inch, ~28 L reflex | `4f95` scaled, 400 x 308 x 286 [similarity]; 3.4 / 3.1 deg | 1-inch: PRV D290Py-B (US$70 [Components]), BMS 4550 / 4552ND | ~900-1000 Hz, not yet installed | ~400 x 780 x 320 | Only arm that holds 76-81 deg to 12.7 kHz | Throat loading low at 900 Hz (Re z 0.25); 1-inch distortion at 900 Hz (R2 + measured data) |
| **S4** | Compact steady | 10-inch, ~28 L reflex | `f9e06f122c15` 400 x 324 x 255 (2.8 deg) or `c9c87b86c8b7` 368 wide (4.1 / 3.2 deg) | 1.4-inch class | not installed | ~400 x 795 x 320 | Standalone only. 2.8-4 deg is inside the "potentially excellent" range (section 2.4) | No HF or installed data (R7, R6) |
| **S5** | Eight, high crossover | 8-inch, ~15-20 L reflex | ≤14 in: `b8675f98dee6` 348 x 344 x 253 (4.2 / 4.0 deg) | 1-inch rated 1.3-2.5 kHz minimum (wider, cheaper choice) | ~1.2-1.6 kHz, where an 8-inch's width approaches the horn's | ~350 x 700 x 280 | None beyond horn level | 8-inch records incomplete; no matched horn at the higher crossover |
| Ref | Measurement rig, not a product | 12-inch, 420 x 620 x 420 | `7432736f593c` Crowe-X 511 wide, R1 pose | HF1440-class (not assumed to be a 2 deg driver) | R1 estimate: robust 800 LR2 | rig | R1 frozen prediction | R1 solve pending |

**Experiments that separate them** (listed by cost; the run order is Engineering's recorded sequence R1 → R5 → R2 → R7 → R6, about 38 GPU-min, subject to readiness). Widths in inches: S1 17.8, S2 18.0-18.3, S3 15.75, S4 14.5-15.75, S5 13.7. Size bands are for reporting, not quotas.

| Experiment | Separates | Cost |
|---|---|---|
| **R7** one-band HF pass (8-12.7 kHz) for `f9e06f12`, `c9c87b86`, `b8675f98`, `cc281ea5` (`dd78` dropped: already solved, see S1) | S4 / S5 / S2-alt against the 12.7 kHz owner gate (spot checks, not 16 kHz coverage) | ~3-4 GPU-min |
| **R5** source 2 x 2 at 36 mm (on `7432`, not on S2's horn) | Mechanism: whether HF width is set by the exit wall (geometry) or the source wavefront. Local evidence; it does not by itself show S2 fixed | ~4 GPU-min |
| **R2** Stage A | Whether S3 is real at 900-1000 Hz (loading, width) | ≤15 GPU-min, approved, held |
| **R6** compact 28 L 10-inch installed control | S1 and S4 in their real box, instead of the 420 x 620 x 420 rig | ~8 GPU-min, needs the builder's box |
| **R1** placement validation | Whether CPU translation screening can be trusted for overhang placement of any shortlist horn | ~8 GPU-min |
| Public PWT data + fixture (section 3.5) | Which affordable driver for S1-S4 | No GPU; Components data, then a print |

**Plots:** `figures/shortlist_directivity.png` (normalised H and V maps 250 Hz-18 kHz with the -6 dB half-angle, owner targets dashed; stored HF bands joined where they exist; script `scripts/shortlist_plots.py`).

What the plots show:
- **Every stored horn with HF data narrows above about 8 kHz.** S1 (`dd78`) and S2 (`e914`, verify grid to 16 kHz) fall to roughly 44-50 deg H by 12.7 kHz; S3's parent at its stored scale holds 80 deg to about 8 kHz and falls to 51 by 12.7 kHz (the one-inch variant holds longer only by similarity scaling); the reference `7432` holds best (H 63, V 59 at 12.7 kHz). The top octave is the common, unsolved problem of the whole shortlist, which is why R5 (mechanism) and the driver work outrank more midrange search.
- **Midrange plateaus are clean on all eight** from about 1 kHz (H) and 1.6-2 kHz (V) to 8 kHz.
- **S4-alt (`c9c87b86`) and S5 (`b8675f98`) show deep off-axis vertical notches at 40-80 deg, 2.5-6 kHz**, outside the beamwidth but inside the ceiling and floor reflection angles. Inspect before promoting them; S4 (`f9e06f12`) shows much less.

**My reading today, not a selection:** S1 remains the most evidenced complete speaker in the midrange and crossover, and now carries a known top-octave narrowing like the others. S2 buys headroom and the steadiest midrange. S3 is the one route with any evidence of holding angle to 12.7 kHz, and that evidence is a similarity scaling (R2 decides it). S4 is the compact option, with `f9e06f12` cleaner than `c9c87b86`. S5 is the most compact and stays a CPU counterfactual until the 8-inch records exist. The shared HF narrowing makes the source and exit mechanism (R5, section 3) the highest-value acoustic question.

## 0b. What changed in version 4 (owner direction, 21:38 ET)

1. **Shortlist first** (section A).
2. **Robust crossover search finished and support-gated** (section 1.2): 16 / 5 / 2 / 1 of 33 cases are robust at 800 / 850 / 900 / 950 Hz; the corrected gate (`installed_support_gate_v2`) keeps all 24 case-frequency pairs (17 cases) as supported passes. Flush spacing is not hopeless at 800 Hz, as v3 implied.
3. **Directivity returns** (section 2.4, corrected in v4.1): with the listening window computed per frequency, ER DI and SP DI ripple medians are typically 0.1-0.2 dB per bin and do not improve below 5 deg. Off-axis coloration and abruptness grow modestly with RMS. Smooth 3-5 deg horns stay potentially excellent, judged on their plots. The v4 scoring proposal is withdrawn.
4. **Subwoofer handoff** modelled as a complex sum (section 5.1). A box whose natural F3 is above 80 Hz is not rejected.
5. **Driver modelling ladder** from plane-wave-tube data to two-port load correction (section 3.5).
6. **Stale statements corrected:** v2's "8-inch rejected" and "≥ 340 mm mouth height" are struck in section 0; section 4.2 is no longer conditional on R1.

## 0a. What changed in version 3 (independent review and owner size addendum)

**Size is a preference, not a gate.** This record no longer uses any dimension to exclude a horn, woofer or architecture. Width bands below are for reporting only.

Withdrawn or corrected from v2:

| v2 claim | Status in v3 | Why |
|---|---|---|
| "Stored horns need ≥ 338 mm height at 1.6 kHz" used as a sizing rule | **Withdrawn as a rule** | The script pooled frequency rows, used H angles for both planes, did not test sustained band constancy or loading, and a 5th percentile of a selected sample is not a minimum. Replaced by a horn-level size view (section 2.1). The 541 / 398 mm·kHz figures remain loose priors only |
| 8-inch rejected | **Withdrawn** | Not tested. Kept as a CPU counterfactual (section 2.3) |
| Ranked 10-inch shortlist with a 440 x 340 horn as default | **Replaced by a size portfolio** | The owner decides product size from evidence |
| Robust selection: 6/33 at 800 Hz, 0 at 900 | **Superseded by robust v2 (section 1.2)** | v1 used a cancellation prefilter that could discard valid settings, a coarse tolerance check, gain only ±2 dB, and nominal-only seat/ripple checks |
| `compact_boxes.py` "with the 80 Hz high-pass" | **Corrected** | The high-pass was never applied; the numbers are natural responses. The 80 Hz handoff is an acoustic sum (D-ENG-02) and is not modelled here |
| Source caps differ in area "by under 1 %" | **Corrected** | 1.6 %. Normalise volume velocity in the comparison |
| E1 conditional on R1 shadowing | **Withdrawn** | R4 (half-span route and neutral control) proceeds independently. R1 only informs which same-pose arm is worth solving |
| Protection "≥ 0.7 x rated minimum, never below the maker figure" | **Corrected** | Contradictory. Use the maker's load and slope conditions, the measured impedance, a limiter, and a stepped level test. 47 uF is an RC estimate at nominal 8 ohm; 10 W is not a safety guarantee |

## 0. What changed in version 2

1. **Crossover passes are knife-edge (section 1.2).** The guarded rule's nominal optimum fails in almost every case when the delay moves by 0.05 ms. A pass/fail count without a tolerance check is not a design result. *(v4: a robust setting chosen for tolerance exists in 16 of 33 cases at 800 Hz; see 1.2.)*
2. ~~Horn height is set by where vertical control must start... stored horns need a mouth of about 340 mm or more.~~ **Withdrawn in v3 (section 0a): not a minimum.**
3. ~~Product shortlist: 10-inch first... The 8-inch is rejected under the current brief.~~ **Withdrawn: replaced by the portfolio (section 2.3) and the shortlist (section A); the 8-inch stays open.**
4. **Source experiment (section 3):** a 2 x 2 at 36 mm that separates wall start angle from source curvature. It needs 2 new solves; the other 2 corners are already solved.
5. **Asymmetric geometry (section 4):** trimming the lower-lip curl buys modest packaging, and only with overhang. The first controlled experiment is tied to the R1 shadowing result. Explicit half-span geometry needs an Engineering route.

## 1. Installed evaluation: R1 and evaluator rules

### 1.1 R1 placement solve: status

Requested in `REQUESTS/ACOUSTICS_2026-12-14T2045_R1-R3_placement_stageA.md`. **Solved 15 December; verdict in A2.1.** The prediction stays frozen: `data/pose_prediction_frozen.csv`, sha256 `eeb348d0e25b645c11fb7881e3b35c86f1c01ea7692229fbecf8ab333293a37b`. Pose, clearances and decision thresholds are in v1 section 5.

When the fields arrive I will report, in this order:

1. **Same DSP before and after:** fixed 900 Hz and the control's frozen-constrained setting applied to the posed fields.
2. **Equal-budget refits:** the same grid and the same four rules on both, plus the robust rule from 1.2.
3. **Signed responses:** vertical cuts ±10/20/30/40/60 deg and horizontal ±30/60 deg; worst supported nulls; raw cancellation; on-axis ±1/2 octave.
4. **Window and reflections:** listening-window mean and spread, and the reflection-region floor.
5. **Horn:** H and V widths, and throat loading. Re z must be unchanged, or the pose has altered the source.
6. **Shadowing:** woofer field change, posed against control, rms over ±20 deg at 700-1200 Hz. Over 1 dB means the horn shadows or scatters the woofer.
7. **Prediction error:** horn-field rms against the estimate, and SYS-18 drop against the frozen prediction.

It cannot separate height from depth. The model decomposition stays labelled as model.

### 1.2 Crossover selection: reconciled and stress-tested

All rows use the same 33 solved cases, 51 frequencies, angles and delay grid (±0.65 ms in 0.05 ms steps). Gains -2/0/+2 dB; slopes LR2/LR4/LR8. Data: `data/reconcile_4rules.txt`, `data/guarded.txt`, `data/robustness_official.txt`, `data/robust_select.txt`.

| Rule | 800 Hz pass | 900 Hz pass | 1000 Hz pass |
|---|---|---|---|
| Fixed in-phase (historical) | 2 | 1 | 0 |
| Frozen constrained, lowest L_spk (the old "1/37") | 22 | 1 | 0 |
| Window-first (the "12/33") | 30 | 12 | 0 |
| Guarded: pass ±20 deg, then lowest L_spk | 31 | 19 | 2 |
| Guarded, still passing with delay ±0.05 ms | **1** | **0** | - |
| Guarded, still passing with horn gain ±0.5 dB | 18 | 7 | - |
| **Robust v1** (cancellation prefilter, gain ±2) | 6 | 0 | 0 |
| *R1 pose estimate (7432, 103 mm lower, 80 mm forward), robust v1* | *pass, LR2, L_spk 2.35, worst corner 5.9 dB* | *pass, LR8 only, worst 5.4 dB* | *fail (best worst corner 6.7 dB)* |

**Robust v2, final (v4)** [`scripts/robust_v2.py`, `data/robust_v2.txt|csv`, per-case grids `data/robust_v2_grid/`]. No prefilter. Exhaustive grid per case: fc 800-1200 Hz in 50 Hz steps, LR2/LR4/LR8, horn gain -4..+4 dB in 1 dB steps, delay ±0.65 ms in 0.05 ms steps about the phase-delay estimate. Every setting passing seated ≥ -3 dB, ripple ≤ 3 dB and official SYS-18 (±20 deg) is re-tested at 25 tolerance points (delay ±0.05 ms x gain ±0.5 dB, all gates at every point), then refined at 0.01 ms / 0.25 dB.

| fc (Hz) | 800 | 850 | 900 | 950 | 1000 | 1050 | 1100-1200 |
|---|---|---|---|---|---|---|---|
| Cases with any nominal pass | 32 | 32 | 28 | 8 | 3 | 2 | 0 |
| **Robust cases (of 33)** | **16** | **5** | **2** | **1** | 0 | 0 | 0 |
| 10-inch / 12-inch robust | 6 of 8 / 10 of 25 | 4 / 1 | 0 / 2 | 0 / 1 | - | - | - |
| Slopes of robust picks | 14 LR4, 2 LR8 | 1 LR4, 4 LR8 | 2 LR8 | 1 LR8 | - | - | - |
| Median worst-corner SYS-18 drop | 5.75 dB | 5.40 | 5.10 | 5.38 | - | - | - |
| Median L_spk of picks | 3.12 | 3.42 | 4.07 | 4.13 | - | - | - |
| Picks at the ±4 dB gain edge | 1 | 0 | 1 | 1 | - | - | - |

**Support-gate reconciliation** [`scripts/robust_v2_gated.py`, `data/robust_v2_gated.txt|csv`]. robust_v2 accepted on the raw SYS-18 status. Engineering's corrected gate (`installed_support_gate_v2`, wired in `alignment_study.sys18_with_gate`) was applied to every nominal row and every tolerance point of the 24 robust case-frequency pairs (17 cases), with the same refinement. Because the gate can only demote, checking these pairs is sufficient for the robust count. **Result: 24 of 24 pairs remain PASS with support `SUPPORTED`; none of the 502 nominal rows belonging to those pairs was demoted.** The other cases' nominal rows were not gated. The robust table therefore stands as **coverage-qualified supported passes**: no dip found in the sampled band and directions, not proof about unsampled ones. Under the v1 gate policy none could pass (the defect reported in `REQUESTS/ACOUSTICS_2026-12-14T2140_support_gate_never_passes.md`). Selected delays are now stored in the gated CSV. The 25 points sample a tested range (±0.05 ms, ±0.5 dB); they are not continuous proof, and real hardware uncertainty (driver phase, acoustic centres, unit spread) is larger and unmeasured.

Reading: the margin is thin everywhere (median worst corner 5.1-5.8 dB against a 6 dB limit). Above 850 Hz robustness depends on LR8 in 4 of 4 cases and on gains up to +4.5 dB. The 10-inch cases are robust more often at 800-850 Hz (10 of 16 case-frequency pairs from 8 cases) than the 12-inch ones (11 of 50 pairs from 25 cases), consistent with the 10-inch's wider vertical pattern at crossover. These are **mathematical optimisation results on ideal-source fields**, not hardware readiness (section 5).

Stress tests of the guarded rule:
- **Sparse angles:** choosing on 5 deg vertical samples instead of 2.5 deg changed nothing at 800 or 900 Hz.
- **Held-out frequencies:** choosing on half the frequencies then judging on all kept 24 of 31 passes at 800 Hz and 16 of 19 at 900 Hz, so frequency sampling carries some overfit.
- **Tolerance:** the decisive weakness. The guarded optimum sits at a median 5.8 dB against the 6 dB limit, and 0.05 ms is about 16 deg of phase at 900 Hz. Real drivers, DSP and the acoustic centres won't hold it.

Conclusions:
1. **The 1 / 12 / 19 differences come from the selection rule, not the data.**
2. **An honest installed verdict must be tolerance-robust.** Required margin: delay ±0.05 ms, gain ±0.5 dB [assumed: within what two measured prototypes typically differ by]. Report the worst case across that band.
3. **LR8 dependence:** at 900 Hz, 11 of the 19 guarded passes need LR8. Without LR8, 8 pass.
4. **Search boundaries:** most guarded picks sit at the +2 dB gain edge: 23 of 31 at 800 Hz and 13 of 19 at 900 Hz. The optimum is not bracketed. Widen gain to ±4 dB before calling a case infeasible or optimal.
5. **Idealised source:** cases differ in horn and pose but share an ideal uniform cap. A real driver's phase can shift the acoustic centre by tens of microseconds [assumed; to measure], about the same as the tolerance that breaks passes. So measured driver phase is needed before any pass becomes a hardware claim.
6. **Robust selection:** ~~v1: 6 of 33 at 800 Hz, none at 900~~ (prefilter artefact). **v2 (gated): 16 of 33 at 800 Hz, 5 at 850, 2 at 900, 1 at 950, none at 1000 Hz or above.** The frozen R1 pose estimate passes robustly at 800 Hz with LR2, and R1 tests whether lowering widens that.
7. **Support gate:** v1 could not return PASS (reported). Engineering's v2 policy reports coverage-qualified passes; applied above with no demotions.
8. **The deeper cause is geometric.** At 344-368 mm centre spacing a ±20 deg vertical window near 900 Hz sits close to the first interference null whatever the DSP, which is why robustness collapses above 850 Hz. Lower spacing (pose or smaller vertical extent) is the lever for crossing higher; R1 tests it.

### 1.3 Acceptance criteria for Engineering, claim by claim

| Claim | Requires |
|---|---|
| "Installed result reproduces" | Same mesh sha, grid id (51-point for reference work), frame origin, source basis and drive units. Rebuilt control sha must match the stored one |
| "Placement improves the window" | Both arms solved. Same-DSP comparison plus equal-budget refit. Improvement still present at the worst tolerance corner. Woofer-field change reported. No attribution to one coordinate if two moved |
| "Crossover setting passes" | Official SYS-18 at ±20 deg on a real filtered sum with the support gate, at all 25 tolerance points (±0.05 ms x ±0.5 dB, 5 x 5). Seated ≥ -3 dB, ripple ≤ 3 dB. LR order stated. Margin to 6 dB reported |
| "Translation estimate is good enough to preselect" | On solved pairs: horn-field rms ≤ 1 dB / 10 deg, SYS-18 drop error ≤ 1.5 dB, woofer-field change ≤ 1 dB. Separately for flush and overhanging poses |
| "Geometry change helps" | Same pose and DSP first, then equal-budget refit. Neutral control solved on the same route. Packaging gain reported separately |
| "Driver X works" | Measured complex response and impedance on the fixture (section 3.4), at the chosen crossover and above |
| Never acceptable | Free-delay L_spk as a selection. A historical fitted delay exported as a DSP setting. Absence of support read as PASS. Ranking across different grids, distances or source bases |

## 2. Size and system portfolio

### 2.1 Size against acoustic quality [archive, horn level; `data/size_portfolio.txt`, `data/size_pareto.csv`]

**Method:**
- **Unit:** one physical horn, identified by design hash and its stored solved size. Verify tier is preferred, then the denser grid.
- **Population:** 69,853 responses; 48,186 valid under W1 Home; **10,145 unique horns** with stored mesh size. The 34,420 hashes without stored size are not in this view, a real gap.
- **Acoustic-only metrics, no size term:** angle-window miss, worst-plane W1 RMS (900 Hz-8 kHz H, 1.6-8 kHz V), minimum Re z from 900 Hz to 5.6 kHz.

**Best result inside both angle windows, by width limit:**

| Width ≤ | Best worst-plane RMS | Horns in window | With min Re z ≥ 0.5 |
|---|---|---|---|
| 330 mm | 6.81 deg | 7 | 6.81 |
| 355.6 mm (14 in) | 4.19 | 221 | 4.19 |
| 381 mm (15 in) | 4.05 | 288 | 4.05 |
| 406 mm (16 in) | 2.77 | 514 | 2.77 |
| 432 mm | 2.33 | 988 | 2.33 |
| 457 mm (18 in) | 1.88 | 1,411 | 1.88 |
| 508 mm | 1.79 | 2,214 | 1.79 |

**Within one family** (`sculpted_rosse_dir_v2p`, 1,351 in-window horns), best RMS by band:

| ≤14 in | 14-15 in | 15-16 in | 16-18 in | >18 in |
|---|---|---|---|---|
| 4.19 | 4.05 | 2.77 | 1.85 | 1.79 |

The trend is not only a family mix.

**What the data say:**
1. **From 14 to 18 inches, extra width buys a lot of steadiness below 8 kHz** (4.2 to 1.9 deg). Past about 18 inches it buys almost nothing (1.9 to 1.8).
2. **Among these leaders, width came without extra height** (304-356 mm tall, 214-286 mm deep). That is an observation on this set, not a rule: heights still differ by 50 mm, mounting constraints differ, and a search coupling width and height may trade them.
3. **None of this sees 8-12.7 kHz.** The wide December horns that lead this table failed their HF check (`e914`: H 70 / 53 / 48 and V 46 / 37 / 44 deg at 8 / 10 / 12.7 kHz; all 21 of the 13 December cohort failed). Above 8 kHz the exit and source matter more than width (section 3).

**Caveats:**
- **Search effort and bounds differ by size.** The searches capped at 400-420 mm wide pushed against that cap, 56-71 % of their top designs (`data/size_audit.txt`), so the compact bands may be under-explored, not inherently worse.
- **Grid mixing:** 18-, 24- and 29-point grids are mixed. On the 18-point grid alone the ranking is noisier.
- **Standalone only:** no installed result enters this table.

### 2.2 Size restrictions found in the search machinery [`data/size_audit.txt`]

| Mechanism | Finding | Recommendation |
|---|---|---|
| Soft size penalty (size5) | Nonzero in 82 of 300 top-decile rows; median **2.5 %** of the objective when nonzero. It shapes rankings mildly and does not dominate | Keep. Always report acoustic-only rank beside it |
| **Hard search-knob bounds on width/height/aperture** | In 8 of 43 run-knob pairs, at least half of the top-decile designs sit at a size bound. Width-capped runs (`n400_*`, `n420_*`) pile against their **upper** width bound. Queue 2 (`spk12h_7b8c`, `spk12l_0523`) bounds width to 430-500 and height to 250-340 mm inside a soft envelope that would allow 650 x 507 | **This is the real restriction.** New discovery campaigns should set knob bounds from physical and solver limits, not product preference, and let size5 express the preference. Do not edit live or historical runs |
| `max_utilization` 1.3 and `sanity_max_mm` 1200 | Resolved candidate ceiling, not met by top rows (max utilisation 1.08) | Keep: a computational and sanity limit |
| DOF caps | Solver resource limit | Keep; report as computational, not product |

No hard product-size refusal survives in my analysis code. The surviving hard limits I know of are physical validity, clearance, DOF caps, the 1200 mm sanity limit and some generators' fixed source exits (for example `sculpted_rosse_family.py` accepts only 36 mm / 2 deg).

### 2.3 Portfolio (diverse options; the owner chooses) [`data/portfolio_candidates.txt`]

| Size class | Horn | W x H x D mm | H mean / RMS | V mean / RMS | Min Re z | HF to 12.7 kHz | Installed evidence |
|---|---|---|---|---|---|---|---|
| ≤14 in | `b8675f98dee6` (verify) | 348 x 344 x 253 | 79.6 / 4.21 | 54.7 / 4.01 | 0.90 | not solved | none |
| ≤14 in | `9dbd798a252a` | 350 x 348 x 261 | 78.8 / 4.19 | 53.9 / 4.17 | 0.65 | not solved | none |
| 14-15 in | `c9c87b86c8b7` | 368 x 339 x 274 | 79.3 / 4.05 | 51.9 / 3.15 | 0.72 | not solved | none |
| 15-16 in | `f9e06f122c15` (verify) | 400 x 324 x 255 | 77.8 / 2.77 | 54.3 / 2.73 | 0.90 | not solved | none |
| 16-18 in | `cc281ea5e199` | 457 x 311 x 282 | 76.1 / 1.84 | 50.4 / 1.85 | 0.89 | not solved | none |
| 16-18 in | `4086770a3c43` (verify) | 457 x 314 x 279 | 76.8 / 1.87 | 50.8 / 1.89 | 0.91 | failed (13 Dec cohort, 21/21) | 12-inch |
| >18 in | `e914a2d42736` | 466 x 311 x 286 | 76.4 / 1.79 | 50.3 / 1.70 | 0.88 | fails (H 48, V 44 at 12.7k) | 12-inch |
| ~18 in | `dd78be3866b6` | 452 x 304 x 261 | 80.4 / 2.45 | 52.0 / 2.13 | 0.69 | not joined | 10-inch (best L_spk 2.55) |
| >18 in | `7432736f593c` Crowe-X | 511 x 356 x 214 | 74.3 / 2.41 | 55.2 / 1.81 | 0.36 | best 36 mm: H 6.2 / V 2.0 deg dev., H 63 at 12.7k | 12-inch (R1 parent) |
| 1-inch | `4f95` scaled [similarity] | 400 x 308 x 286 | 79.9 / 3.39 | 50.7 / 3.13 | 0.25 at 900 | holds 76-81 to 12.7k | none |

**Woofers and boxes, kept open:** 8-, 10- and 12-inch all remain candidates. With an 80 Hz subwoofer every modelled 10- and 12-inch driver reaches 112-122 dB displacement-limited at 80-100 Hz, 1 m half space, in 25-45 L (natural response, lumped model; `data/compact_boxes.txt`). The 8-inch needs complete records (Components). Its value is a higher, directivity-matched crossover (about 1.1-1.7 kHz, cf. JBL 708P), which can be tested on CPU against stored fields once a matched horn exists.

**Next portfolio evidence I need (request R7):**
1. A one-band HF pass (8-12.7 kHz) for the four compact-to-18 inch leaders without HF data (about 35 s each; `dd78` already has stored bands).
2. Matched installed cases for two or three size classes, decided after R1.

### 2.4 How much beamwidth constancy is worth (corrected in v4.1) [archive; `scripts/directivity_returns.py` v2, `data/directivity_returns_v2.txt|csv`]

**Correction.** v4's version of this section was wrong. Its script averaged the listening window over frequency (one number, not a curve), so its "ER-DI ripple" was really detrended early-reflection level, and its rear-wall group was non-standard. Its A/B compared W1 RMS with a proxy, not production fitness. Both are withdrawn and kept only for audit in `superseded/`. The v4 audibility comparison with a 0.5 dB broadband level JND is withdrawn: that JND is not a threshold for detrended off-axis spectral ripple. The scoring proposal and its fitness-id request are withdrawn (owner, 22:07 ET); no scoring work is open.

**Corrected method.** Same 989 horns (54 runs, 24-point grids, inside both angle windows, horn only, ideal source). Per frequency, CTA-2034-A curves: listening window (0, H ±10/20/30, V ±10), early reflections (floor, ceiling, front, side and rear groups, rear = H ±90 plus 180 deg from the stored full-sphere balloon), sound power (sin-theta weighted stored balloon; the grid size is read from each file, e.g. 16 x 32 or 23 x 45 directions). ER DI = LW - ER, SP DI = LW - SP. Each over 900 Hz-8 kHz: tilt (dB/oct), ripple (RMS after a quadratic trend in log f) and peak residual. A built-in self-test applies a random frequency-dependent gain to every direction and confirms all DI curves are unchanged; every curve finite; no beamwidth censored at 90 deg.

| W1 worst RMS | n | ER DI ripple / peak (dB) | SP DI ripple / peak | LW vs on-axis ripple | Off-axis coloration (dB) | Max step (deg / third oct) | Pinch 90th pct (deg) |
|---|---|---|---|---|---|---|---|
| ≤ 2 deg | 81 | 0.21 / 0.40 | 0.14 / 0.29 | 0.14 | 0.36 | 8.7 | 3.2 |
| 2-3 | 160 | 0.19 / 0.39 | 0.14 / 0.30 | 0.13 | 0.35 | 9.7 | 3.6 |
| 3-4 | 160 | 0.14 / 0.30 | 0.14 / 0.31 | 0.18 | 0.45 | 13.8 | 5.7 |
| 4-5 | 160 | 0.13 / 0.26 | 0.13 / 0.32 | 0.16 | 0.46 | 16.4 | 5.7 |
| 5-6 | 141 | 0.15 / 0.29 | 0.14 / 0.31 | 0.22 | 0.46 | 15.9 | 5.0 |
| 6-8 | 127 | 0.11 / 0.23 | 0.12 / 0.29 | 0.26 | 0.52 | 17.2 | 5.5 |

**What the corrected data say (horn level, 24-point grids):**
1. **Directivity-index fine structure does not improve with lower RMS.** ER DI and SP DI ripple medians are typically 0.1-0.2 dB per bin (90th percentiles up to about 0.2); ER DI ripple is, if anything, slightly larger for the steadiest horns (Spearman with W1 RMS -0.60 over 0-8 deg). The smooth DI tilt (about 0.5-0.7 dB/oct) is similar across bins. On this evidence, standalone constancy below about 5 deg does not buy smoother reflected or total sound at this resolution.
2. **What does grow with RMS** is off-axis coloration (0.35 → 0.45 dB median from ≤ 3 to 3-5 deg), listening-window-versus-axis ripple (0.13 → 0.17), and abruptness: largest step 9-10 → 14-16 deg per third octave, 90th-percentile pinch 3.6 → 5.7 deg. These are localised features to inspect on plots, not a case for lower RMS as such.
3. **Owner conclusion stands, on corrected grounds:** smooth 3-5 deg horns are potentially excellent, judged on their plots for steps, pinches and off-axis coloration. They are not proven inaudible and 3 deg is not a cutoff.
4. **Installed system:** horn W1 RMS shows no consistent relation to robust crossover outcome over the 27 matched installed cases (unchanged from v4). Effort belongs on installed and HF mechanisms rather than further standalone wobble.

**Limits:** 24-point grids and a quadratic detrend can hide narrow resonances; ideal source; horn without cabinet (so rear and side groups are horn-only); medians hide localised defects. These are proxies for installed acoustics, not verified installed results. Analysis stops here as a closeout.

## 3. High-frequency source

### 3.1 What the 2, 7 and 14.5 deg runs actually changed

With `source.cap: auto` the cap radius is r0 / sin(a0). So the exit angle changes three things at once.

**1. Wall start.** H radius at 5 / 10 / 20 / 40 mm from the throat:

| a0 | H radius (mm) |
|---|---|
| 2 deg | 18.6 / 19.9 / 24.4 / 37.0 |
| 14.5 deg | 19.6 / 21.9 / 27.5 / 41.1 |

**2. Source curvature.** Cap radius and sagitta:

| a0 | Cap radius | Sagitta |
|---|---|---|
| 2 deg | 516 mm | 0.31 mm |
| 7 deg | 148 mm | 1.10 mm |
| 14.5 deg | 72 mm | 2.29 mm |

**3. Throat loading** [proxy; solved values agree]: 0.30 to 0.26 at 900 Hz, 0.64 to 0.47 at 1.2 kHz.

Solved results at 36 mm (H at 10 / 12.7 kHz; Re z at 900 Hz):

| a0 | H at 10 / 12.7 kHz | Re z 900 Hz |
|---|---|---|
| 2 deg | 69 / 63 | 0.36 |
| 7 deg | 69 / 59 | 0.33 |
| 14.5 deg | 69 / 58 | 0.30 |

At 25.4 mm, 2 and 7 deg differ by 1 deg or less.

**Why the wider angle hurt:**
- **Loading:** the wall opens sooner, so area grows faster and resistance falls. Expected.
- **12.7 kHz:** the loss appears only above about 11 kHz, near the 36 mm cap's first radial mode (about 11.6 kHz), so it may come from the source, not the wall.
- **"Exit angle" conventions:** the generator angle is a wall half-angle. Maker "exit angles" may be included angles, or may describe an adaptation throat. HF146's published 29 deg with a conical adaptation is an example.

**Never call a driver "2 deg".** The HF1440 maker states a "combined exit" (phase plug ends at the exit, no adaptation throat) and no angle.

**Driver interface classes** (Components' table, `docs/evidence/component_library_2026-12-14/PARAMETER_TABLES_FOR_ACOUSTICS.md`):

| Class | Drivers | What the 2 x 2 says about them |
|---|---|---|
| Combined exit (no adaptation throat) | FaitalPRO HF1440, HMF200 | Wavefront at the exit unknown; bracketed by the cap levels |
| Conical adaptation with a published angle | HF146 29 deg, HF108 31 deg, HF200 24 deg (convention unstated) | If included angles, the half-angles are 14.5 / 15.5 / 12 deg. HF146 at 14.5 deg is exactly the 2 x 2's wide arm, and its 900 Hz minimum crossover suits 800-1000 Hz work |
| Undeclared construction | most 1-inch drivers | Fixture measurement needed |

**Affordable 1-inch drivers rated near 1 kHz are rare** [maker]:

| Driver | Minimum crossover | Price |
|---|---|---|
| BMS 4550 | 800 Hz | - |
| BMS 4552ND | 1 kHz | - |
| PRV D290Py-B | 1 kHz | about 70 USD |
| DE10, DE160, DE250, CDX1-1010, CDX1-1425 | 1.6-2.5 kHz | - |
| HF108 | 1.3 kHz | - |

A 1-inch two-way near 900 Hz therefore has three candidate drivers. A 1-inch driver with a 1.3-2.5 kHz minimum pairs naturally with an 8-inch woofer crossing higher, which is another reason the 8-inch arm stays open.

### 3.2 Smallest controlled experiment (2 new solves)

36 mm exit, `7432` body. Configs: `configs/source_2x2/`; all four mesh (6,513-6,833 dofs).

| Arm | Wall start | Cap radius | Mesh spec | Status |
|---|---|---|---|---|
| S00 | 2 deg | auto 516 mm | `7403f9476bab` | solved: run `e27674`, byte-identical spec |
| S11 | 14.5 deg | auto 72 mm | `647b23969800` | solved: run `64a9fb`, byte-identical spec |
| **S01** | 2 deg | **72 mm** | `53ce53fff20d` | new |
| **S10** | 14.5 deg | **516 mm** | `3a7756c22359` | new |

Predictions, written before any solve:
- **If the wall dominates HF:** S01 ≈ S00 (H 63 deg at 12.7 kHz) and S10 ≈ S11 (58 deg).
- **If curvature dominates:** they swap.
- **Loading** should follow the wall mainly. The 72 mm cap has about 1.6 % more surface than the 516 mm cap, so normalise source volume velocity before comparing levels or impedance.
- **Analysis:** report the wall effect as the mean of (S10-S00, S11-S01), the cap effect as the mean of (S01-S00, S11-S10), and the interaction as S11-S10-S01+S00, for H and V widths at 8, 10, 12.7 and 16 kHz, complex Re z, and on-axis phase. One parent and two levels: a local result, not a general law.

**Decision it makes:** whether HF work goes into throat and wall matching (geometry) or needs a measured driver wavefront (source). A curvature-dominated result means no ideal-cap HF ranking above about 10 kHz should be trusted until drivers are measured.

**Cost:** about 100 s each, 2 solves. Prerequisite: S10 uses a non-legacy exit angle, so it needs the reviewed `MeshSpec.driver_exit` in the runtime. S01 has a distinct cap key and is safe either way.

**Diagnostic, not abort:** if S01 differs from S00 below 8 kHz by more than 1 deg, check the source mesh before interpreting. It may also be a real cap effect. Rigid 36 mm duct cut-on is about 5.6 kHz for the first non-axisymmetric mode and 11.6 kHz for the first radial one; the horn is not a uniform duct.

### 3.3 What needs what

| Question | Needs |
|---|---|
| Wall start vs curvature | 2 BEM solves (3.2) |
| Non-uniform phase-plug velocity, higher-order exit modes | An extended source basis (several drive patterns on the source patch; Engineering capability, not built). Defer until 3.4 says it matters |
| Which real driver suits a horn | Measured complex response on the fixture (3.4) |
| 1-inch vs 1.4-inch horn performance | Stage A (approved, held) + fixture |
| Effect of an adaptation throat (conical vs combined exit) | CPU geometry: an adapter section prepended to the wall; then 1 solve per adapter once 3.2 shows the wall matters |

### 3.4 Interchangeable-driver measurement fixture

**Concept:**
- One printed axisymmetric OS probe horn: 80 deg included, 160 mm long, mouth about 260 mm.
- Driver adapters: 25.4 mm and 36 mm, flush, with a smooth 2 deg start.
- The probe mounts in a 500 x 500 mm baffle on a turntable.

**Measure for each driver:**
- Gated polars every 5 deg, 1-20 kHz, horizontal and vertical.
- Impedance.
- Distortion at 95 dB / 1 m.

**Model:** BEM-solve the same probe with a bank of source models: cap radius flat, 516, 148, 72 and 40 mm. About 6 small solves.

The best-fitting cap describes each driver's effective wavefront; residuals show what an ideal cap misses. This turns "is HF1440 2 deg?" into a measurement.

**Cost:** printing plus a few hours of measuring. Drivers to borrow or buy (owner decision): one 1.4-inch (HF1440 class) and one 1-inch (BMS 4550 or 4552ND).

### 3.5 From plane-wave-tube data to a virtual horn: a modelling ladder

**What Cinanni (COMSOL 2015, [paper](https://www.speakerlab.it/resources/Horn_Driver_Matrix_Paper.pdf)) actually does:** the driver's measured absolute plane-wave-tube SPL sets the amplitude of an incident plane wave at the FEA throat; the horn simulation's throat-to-far-field transfer then gives the horn-driver on-axis SPL. It is a scalar, magnitude-only, on-axis method. Reported agreement is good from 1 to 15 kHz for four driver/horn examples; above about 15 kHz the simulation reads higher than measurement. Off-axis prediction is stated as future work. It is not a two-port: it does not model that the horn throat impedance differs from the tube's ρc/S, so source-load interaction, wavefront curvature and higher-order modes are outside it.

**Ladder for HornFab (each rung testable; none promotes inferred data to validation):**

| Rung | Model | Needs | Valid where |
|---|---|---|---|
| L0 | Ideal cap (today) | nothing | Ranking geometry under one source assumption |
| L1 | Scalar: H(f) = P_PWT(f) x T_BEM(f), T_BEM = far field per unit throat volume velocity x S/ρc | PWT magnitude, tube diameter, mic position, calibration | Where the horn throat impedance is close to ρc/S (well above horn cut-off) |
| L2 | Two-port load correction: U_horn / U_PWT = (Z_s + ρc/S) / (Z_s + Z_t) | Z_t: the BEM throat impedance, stored in every `response.npz` as `z_throat`. Its stored convention: e^(-iωt), specific impedance normalised by ρc, mass-like loading has Im < 0; the source is unit normal acceleration on the source tag. Z_s: driver acoustic source impedance at fixed voltage from two-port parameters (Behler / Makarski two-port, AES e-library 12202, the stronger foundation; Makarski's electrical-only identification; Voishvillo 2010) | Near the crossover, where Re z is low (S3: 0.25 at 900 Hz) and the correction is largest |
| L3 | Spatial source: curvature and exit modes | Extended source basis (Engineering) plus fixture polars (3.4) | Above about 5.6 kHz at a 36 mm exit (first non-axisymmetric duct mode) |

**Order of work** (follows the Components note, scalar first): L1 on Celestion CDX1-1720 / 1425 published PWT plus named-horn plots, only if the reference horn geometry and normalisation are known; BMS 5530ND's independent two-sample PWT, loaded/unloaded impedance and distortion data as the first L2 candidate. Before any L2 number: convert the stored specific impedance to the reference plane and area used by the driver data, normalise the complex source consistently, check against independent known loads, and use fixed-voltage source impedance. The higher-order-mode paper (AES e-library 12845) supports plane-wave adequacy only conditionally. No hardware safety claim follows from ideal BEM. Magnitude-only published plots give no measured phase; any minimum-phase reconstruction is labelled [inferred].

**What decides between drivers for the shortlist** (crossover choice is not the maker's minimum): distortion at the crossover at 95-100 dB / 1 m, power compression, the loaded throat impedance at the crossover, the EQ needed for a flat listening window, phase and tolerance behaviour of the summed response, and cost.

## 4. Woofer-conditioned horn geometry

### 4.1 Which limitations matter

From the placement study on the 12-inch box, real horn mesh, HF1440 body, 10 mm clearance:
- **Flush:** the horn's lower half-height and the cabinet top bind (spacing 358 mm). Only a smaller lower extent or overhang goes lower.
- **Overhang:** a cliff at about 65-70 mm forward, once the lower lip leaves the woofer's cone zone. Spacing drops from 343 to 272 mm.
- **Further forward:** about 120 mm forward the driver body above the cabinet top binds (243 mm).

Trimming only the lower lip curl [outline model, within 2 mm of the real mesh for the control; `data/lower_lip_packaging.txt`]:

| Lower wrap reduction | Spacing at 0 / 40 / 60 / 70 mm forward |
|---|---|
| 0 deg | 359 / 357 / 345 / 338 |
| 80 deg | 357 / 344 / **281** / 273 |
| 120 deg | 350 / 336 / 281 / 273 |

The lip trim moves the cliff about 10 mm earlier (from about 70 to about 60 mm forward). Flush it gains only 2-9 mm.

### 4.2 First controlled asymmetric experiment: E1 (route independent of R1)

**Hypothesis:** if R1 shows the overhanging lower lip shadows or scatters the woofer, a shorter lower lip curl reduces that at the same pose without changing the horn above about 8 kHz.

| Item | Specification |
|---|---|
| Parent | `7432736f593c` (recipe run `optimizer_benchmark_home_goal_2026-12-08/crowe_x/rep2_turbo`) |
| Construction | wrap(phi) = wrap0 - D x ((-sin phi)+)^3, lower half only. Smooth (C2) across the horizontal plane; x-mirror kept; inner wall upstream of the lip untouched. Bounded D in {0, 80} deg |
| Neutral control | D = 0 on the same half-span route. It must reproduce the parent's quarter solve within solver noise (the route's oracle) |
| Comparison | E1 (D = 80) against control at the R1 pose (same DSP, then equal-budget refit). Then E1 at its lower legal pose (60 mm forward, about 281 mm spacing) as a separate packaging arm |
| Checks | Shape check; 3 mm minimum wall; lip apex clearance; no self-intersection; print support of the shortened lower lip |
| Expected | Woofer-field change against the bare cabinet reduced. Horn H and V within 1 deg above 2 kHz. Possible small upward lobe tilt at 1-3 kHz from the asymmetric mouth |
| Adverse | Lower-half reflection off the shortened lip may raise ripple at 2-5 kHz. V asymmetry may steer the lobe |
| Cost | 2-3 installed solves, about 7-8 min each. Needs Engineering's half-span route (request R4) |
| Stop | Geometry route first, independent of R1: the half-span neutral control must match the parent quarter solve. R1 then ranks which same-pose arm to solve first: shell-only trim, lower-flare relief, vertical timing, tilted mouth, or baffle scallop, each a separate hypothesis. Existing half spans in `grid.py` and `rolled_family_rect_v2.py` may already serve as the route |

No installed geometry *search* until R1, the robust evaluator and one paired E1 comparison all agree. Preparing the neutral half-span control (R4) proceeds now, independent of R1. Priority is installed improvement, not further standalone wobble reduction (section 2.4, finding 5).

## 5. DSP and physical validation

**Two separate transitions:**
- **Subwoofer to main, about 80 Hz:** LR4 acoustic high-pass on the main, set by room and subwoofer placement.
- **Woofer to horn, 800-1000 Hz:** set by the robust rule (1.2).
- Never optimise them together on one score.

**Free variables within limits:**

| Variable | Range |
|---|---|
| Crossover | 800-1000 Hz |
| Acoustic slope | LR2 / LR4. LR8 only if robust |
| Polarity | fixed per slope |
| Horn gain | ±4 dB |
| Delay | ±0.65 ms in 0.05 ms steps |
| EQ | at most 3 PEQ per way below 6 dB boost |

**Robustness first:** choose the setting with the best worst-case over delay ±0.05 ms and gain ±0.5 dB, not the best nominal.

### 5.1 Subwoofer handoff at 80 Hz: complex summation [analytic model; `scripts/sub_handoff.py`, `data/sub_handoff.txt`]

Model: main low end = vented box as a 4th-order Butterworth high-pass at its natural F3 (model class, not a driver); subwoofer sealed, 2nd-order at 28 Hz; LR4 at 80 Hz on both; best sub delay and polarity searched; deviation of the sum from flat, 40-200 Hz.

- **Filter delay:** the LR4 80 Hz low-pass group delay is 5.627 ms at DC (analytically 2√2 / (2π·80)), 6.6 ms at 40 Hz. This matches the owner's independent 5.625 ms. Components' 7.3-9.0 ms are enclosure plus filter and should not be compared with the filter alone.

| Main box natural F3 | Stacked (box x LR4 HP): sum RMS / worst dip | Acoustic LR4 target (electrical = LR4 / box): sum RMS / dip / EQ boost |
|---|---|---|
| 40 Hz | 0.38 / -1.0 dB | 0.32 / -1.05 / 0 dB |
| 60 Hz | 0.62 / -1.4 | 0.32 / -1.05 / 0 |
| 80 Hz | 1.17 / -1.9 | 0.32 / -1.05 / 0 |
| 90 Hz | 1.50 / -2.5 | 0.32 / -1.05 / 4.1 |
| 100 Hz | 1.89 / -3.3 | 0.32 / -1.05 / 7.7 |
| 110 Hz | 2.33 / -4.1 | 0.32 / -1.05 / 11.0 |

**Findings (corrected in v4.1):** a box with natural F3 above 80 Hz is not disqualified, but it is not free. With delay and polarity alone, the stacked sum reaches -2.5 dB worst dip at F3 90 Hz and 1.89 dB RMS / -3.3 dB dip at 100 Hz, so it needs EQ there. Shaping the main to an acoustic LR4 leaves 0.32 dB RMS / -1.05 dB from the modelled sub's own roll-off; a flat sum needs complementary acoustic targets on both branches. The boost column is the peak over 20-400 Hz (the table header range applies to the sum only). 7.7 and 11 dB mean 2.43x and 3.55x drive voltage, about 5.9x and 12.6x power at fixed impedance: not automatically available. That electrical filter also levels at (F3/80)^4 below the box, so a vented main needs a subsonic high-pass below port tuning. The right next step is to optimise the actual box and port with the sub's complex transfer, PEQ and high-pass, against excursion, port velocity, thermal limits and gain/delay across seats, and to check other handoff frequencies if the room or box warrants (80 Hz stays nominal). The 5.627 ms is the LR4 filter's DC group delay, not total system latency.

### 5.2 Mathematical optimisation versus hardware readiness

| Layer | Status today |
|---|---|
| Robust crossover on ideal-source installed BEM | Done for 33 cases (1.2) |
| Real driver response and load (L1/L2, 3.5) | Not started; needs data |
| Distortion, compression, headroom at the chosen crossover | Not modelled; needs maker-independent measurements |
| EQ burden for a flat listening window | Computable once a driver response exists |
| Tolerance across two built units | Assumed ±0.05 ms / ±0.5 dB; to be measured on the rig |

A crossover setting is hardware-ready only when all rows are filled. The maker's minimum crossover frequency is a protection limit, not a sound-quality recommendation.

**Compression-driver protection:**
- Acoustic high-pass at or above the maker's stated minimum crossover, with at least the maker's stated slope on the stated load. A different horn is a different load, so verify by measurement.
- A protection capacitor only if its effect is measured with the real impedance and included in the phase model (47 uF at nominal 8 ohm is an RC estimate near 420 Hz).
- A limiter and amplifier gain set from a stepped level and distortion test, not a fixed wattage.

**First prototype:** the v1 adjustable rig stays the measurement reference, because it reproduces solved fields: 12-inch box, 7432 horn, sled with 0-160 mm forward and 0-140 mm height, replaceable woofer insert. Changes for the compact goal:
- **10-inch insert:** a 10-inch insert plus a 30-35 L volume filler, so the same rig tests rank 1.
- **Horn fixture:** the driver probe fixture (3.4) runs before any product horn print.
- **Product box:** the first compact product box, about 300 x 470 x 320 mm at 28 L, is built only after the rig measurements and R1.

**Measurement plan** (detail in v1 section 8):
1. Impedance of each driver.
2. Timed individual complex responses: gated, one microphone position, same loopback reference.
3. Summed responses at ±10 / 20 / 30 / 40 deg vertical and ±30 / 60 deg horizontal.
4. Polars every 5 deg; distortion; reseat repeatability.
5. Model residuals: measured against solved or estimated for the same pose and DSP.
6. **Stereo matching:** ±0.5 dB on axis 200 Hz-10 kHz and ±1 dB at ±30 deg horizontal, before the second unit is accepted.

## 6. Next experiments, ranked by how much they change what we build

| Rank | Experiment | Decides | Cost | Status |
|---|---|---|---|---|
| 1 | R1 placement solve (7432 12-inch) | Whether CPU translation screening is trustworthy for overhang placement | ~8 GPU-min | Requested; prediction frozen |
| 2 | R5 source 2 x 2 (S01, S10) on `7432` | Mechanism: exit wall versus source wavefront at HF (local evidence for S2, not proof) | ~4 GPU-min | Requested |
| 3 | R2 Stage A (S1, S2, X04, X05) | Whether S3 (one-inch) is real | ≤ 15 GPU-min | Approved, held |
| 4 | R7 one-band HF pass, four leaders | S4 / S5 / S2-alt against the 12.7 kHz gate | ~3-4 GPU-min | Requested; exact runtime and evidence checks first |
| 5 | R6 compact 28 L 10-inch installed control | S1 / S4 in their real box | ~8 GPU-min | Needs the builder's box (Engineering) |
| 6 | R4 half-span route + neutral control (D = 0) | Enables woofer-conditioned geometry | Engineering route, then 1 solve | Prepare now, independent of R1 |
| 7 | Driver data: public PWT / impedance / distortion (Components), then the fixture | Driver choice for every shortlist row | No GPU | Components acquiring |
| - | R8 size-diverse discovery | Kept as a proposal. Reassess after R7, R5 and R6; not a multi-hour search to fill width bins | - | Deferred |

## 7. Open items held by others

| Owner | Item |
|---|---|
| Engineering | R1; Stage A runtime; R5; R7 runtime and evidence checks; R6 28 L 10-inch box in the installed builder; R4 half-span route; reference plane/area and complex source normalisation for L2 (the stored `z_throat` convention is now read from response metadata) |
| Components | Public PWT, impedance and distortion data (BMS 5530ND, Celestion CDX1-1720 / 1425, RCF CD350, 18Sound 1090, PRV D290Py-B); cone depth, surround, Xmech, exit-angle convention and terminal position; `bc_8mbx51.yaml` lacks `p_aes_w`, `cutout_mm` and `depth` |
| Owner | Vertical control onset (1.6 or 2 kHz); fixture drivers (no purchase implied) |
