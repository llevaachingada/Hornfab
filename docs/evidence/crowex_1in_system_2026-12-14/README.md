# From 1-inch horn to complete speaker: Stage A packet and installation study

14 December 2026, 17:10 ET. CPU only. **Stage A has not run.** No queue entry, shared-code, scoring or commit. Follows [the loading study](../crowex_1in_loading_2026-12-14/README.md).

## 1. Decisions

1. **Stage A is ready but held.** The driver-exit cache fix passes its tests, but it is uncommitted, has no recorded code review, and is absent from runtimes rev6a, rev6b and rev6c (section 2).
2. **Run X04, not `e_cx25_hv3` as well.** They are distinct shapes but nearly the same experiment (section 3).
3. **Horn position matters more than horn choice for the vertical null.** On this box, moving the horn forward and down helps more than any swap between these horns at the same position rule.
4. **Keep 900 Hz.** 1.0-1.2 kHz becomes plausible only at about 220-250 mm spacing. No solved case reaches that.
5. **Correction to my previous report.** "One of 37 passes at 900 Hz" came from choosing each alignment for L_spk. Choosing it for the vertical window gives **12 of 33** at 900 Hz [solved fields]. The rule, not only the hardware, caused most 900 Hz failures. At 1 kHz and above it is still zero.

## 2. Stage A packet for Campaign A

| Condition | Status |
|---|---|
| Fix present in main working tree | Yes, uncommitted (`types.py`, `config.py`) |
| Tested | Yes: passes here, and in the [independent lane's](../system_integration_verification_2026-12-14/README.md) 39-test run |
| Reviewed | **No code-review sign-off found.** `config.py` has also changed since that lane hashed it (`14ecc99e...` then, `1c450616...` now), so the reviewer should use current bytes |
| In the executing runtime | **No** in rev6a/b/c; yes only if A runs from the main checkout |

S1 and S2 use the legacy 36 mm / 2 deg exit, so the bug cannot affect them. I still hold them, because the approval covers all four jobs. X04 and X05 do depend on the fix.

The same verification found the **installed** cache still ignores the exit. That does not block Stage A. It blocks any installed 1-inch case.

Template: [`stage_a/stage_a_night.yaml.template`](stage_a/stage_a_night.yaml.template). The scheduler's dry run passes. It is ordered so the costliest job is last and drops off first at the 15-minute ceiling.

| Job | Design / mesh identity | Dofs | Solve cost |
|---|---|---|---|
| S1 `ddef` HF band A | `ddef6e303c05` | 7,092 | about 35 s or less (a 10,766-dof band took 34 s) |
| X04 | `40a696512195` / `43f1cf673681` | 6,080 | about 100 s |
| X05 | `1ee25749aa88` / `43f1cf673681` | 6,179 | about 100 s |
| S2 `4f95` dense, EPW 8, 28 points | `4f9521493af3` / `0ccf40832001` | 14,915 | **230-260 s, up from my 200 s guess** (stored 15.5-16.4k-dof solves took 8.1-9.2 s per frequency) |

Total about 8 minutes of solving plus start-up, still under the ceiling. S1 samples 1-inch frequencies 11.3, 12.7, 14.3, 16.0 and 18.0 kHz.

**Predictions recorded before solving** (at 1-inch scale; my judgement from the loading study)

| Job | H mean / at 12.7k | V mean / at 12.7k | Re z 1.2 kHz | Would change my mind |
|---|---|---|---|---|
| S1 | - / 70 +/-6 | - / 45 +/-4 | - | Over 6 deg from its steady angle: `ddef` loses the lead |
| S2 | 80 +/-1 / 76 +/-2 | 51 +/-1 / 42 +/-3 | .50 +/-.03 | Wobble moves over 0.5 deg: similarity rows need re-solving |
| X04 | 75 +/-1 / 74 +/-3 | 53 +/-2 / 52 +/-3 | .41 +/-.08 | V stays over 55 |
| X05 | 73 +/-4 / 67 +/-4 | 50 +/-3 / 49 +/-4 | .46 +/-.08 | Under .45, or H under 70 at 12.7k: stop 1-inch Crowe-X |

## 3. X04 against `e_cx25_hv3`

Same body, solve settings, and horizontal and vertical walls. They differ only between the axes: X04 blends k linearly, the other geometrically (at 45 deg, 2.0 against 1.73).

| | Result |
|---|---|
| Largest wall difference | 2.7 mm at 40 deg azimuth, near the mouth; 1.0 mm at 40 mm depth |
| Section area | X04 is 1-4 % smaller |
| Re z at 1.2 kHz [proxy] | .43 against .41 |
| Outer size | identical, 509 x 322 |

The 0.02 loading gap is below the proxy's 0.08 error. One solve answers the shared question. Run the second only if X04 shows a diagonal coverage fault.

## 4. What fits on your box

Both stored "10-inch" and "12-inch" cases use the same 420 x 620 x 420 mm cabinet. Only the woofer size and height differ. Values are lowest legal centre spacing with 10 mm clearance, on real horn meshes plus a compression-driver cylinder. The flush rule reproduces the solved `7432` spacing (368 mm) once its 20 mm gap is used.

| Horn | 12 in: flush / 60 / 80 mm forward | 10 in: flush / 60 / 80 mm forward |
|---|---|---|
| `7432` 36 mm | 358 / 337 / 265* | 319 / 310 / 236* |
| 1-inch Crowe-X | 357 / 338 / 264* | 318 / 312 / 234* |
| `4f95` at 1 in | 334 / 334 / 332 | 295 / 295 / 293 |
| `ddef` at 1 in | 300 / 253 / 242 | 261 / **220** / 206 |

`*` the horn covers 10-16 % of the cone in front view.

- **Lower, forward pose:** `ddef` 60 mm forward gains 41 mm on the 10-inch layout without covering the cone.
- **Hard floor:** about 202 mm (10 in) or 242 mm (12 in), set by the compression driver body sitting above the cabinet top. The 85 mm BMS 4552ND would lower it by 19 mm against the 123 mm 4550.
- **Reduced mouth height:** gains half the height removed, so 30 mm off the mouth buys 15 mm.
- **Underside sculpting:** most useful flush, where up to 59 mm stands between `ddef` and the floor. At 60 mm forward only 18 mm is left, so try the pose before changing the horn.
- **Rollback and exterior blending:** keep the rollback continuous. Only its lower outer shell competes with the cabinet, so any sculpting should stay outside the inner wall.

Assumed: frame radii, 15 mm forward allowance for cone travel, and a 125 x 60 mm body for the 36 mm driver. Support, bolts and rear wiring are not designed.

## 5. Crossover from 800 to 1200 Hz

**Method [screening estimate].** A solved woofer field plus a standalone horn field moved to the new position. This is **not** an installed 1-inch solve. It ignores woofer shadowing and the new horn's effect on the woofer.

**Check on solved cases.** Moving a standalone horn to its solved position matches the installed horn field within 0.25 dB and 1.7 deg (median of 33). With another horn's woofer field, scatter in the vertical dip is 0.3-0.8 dB and the pass/fail verdict agrees in 126 of 134 checks; the misses all sit near the 6 dB limit. Checks cover flush poses and one raised pose only, so forward poses are extrapolation.

Worst vertical dip within +/-20 deg, dB (limit 6), alignment chosen for that window:

| Horn, box, pose | Spacing | 800 | 900 | 1000 | 1100 | 1200 |
|---|---|---|---|---|---|---|
| `7432`, 12 in, as solved | 368 | 5.0 | 8.2 | 9.7 | 11.3 | none |
| `7432`, 10 in, flush | 329 | 4.5 | 6.1 | 7.4 | 10.1 | 12.6 |
| `4f95`, 10 in, flush | 305 | 4.5 | 5.8 | 6.7 | 8.5 | 10.9 |
| `ddef`, 12 in, flush | 310 | 4.3 | 6.2 | 7.2 | 7.7 | 10.2 |
| `ddef`, 10 in, flush | 271 | 3.9 | 5.2 | 5.7 | 7.1 | 7.8 |
| `ddef`, 10 in, 60 mm forward | 220 | 3.0 | 4.0 | 5.0 | 5.0 | 4.8 |
| `7432`, 10 in, 80 mm forward* | 236 | 2.9 | 3.5 | 4.1 | 5.0 | 6.6 |

![crossover and pose](figures/crossover_and_pose.png)

- **Wide angles still cancel.** Beyond +/-30 deg the estimate shows 15-39 dB of cancellation in these rows. The reflected sound is not fixed.
- **There is a price.** On solved cases the window-first choice costs about 0.7 L_spk at 800 Hz, 0.5 at 900 and 0.2 at 1000. It almost always picks the steepest filter (LR8), which rings longer. That trade needs your ears.
- **The same acoustic system can span 800-1200 Hz only in the forward pose**, subject to the driver limits below.

## 6. Compression driver limits

| | BMS 4550 | BMS 4552ND |
|---|---|---|
| Maker's crossover | 800 Hz | 1000 Hz |
| AES power | 80 W | 80 W |
| Body | 123 x 52 mm | 85 x 36 mm |
| Not on the sheet | exit angle, filter slope, diaphragm area, travel limit | same |

- **4550** is the only one of the two usable at 900 Hz on the maker's figure. **4552ND** fits 1000 Hz and up, and packs tighter.
- Estimated peak travel for 100 dB at 1 m, horn alone, at 900 / 1000 / 1200 Hz: `ddef` about 51 / 35 / 21 um; 1-inch Crowe-X 56 / 44 / 30. Area is **assumed** from the 44 mm coil. At crossover the horn carries half the summed pressure, which halves these.
- No travel limit is published, so this ranks horns; it does not clear a driver. Measure impedance, distortion and response on the printed throat first.
- Re z rises from .19 at 900 Hz to .59 at 1200 for `ddef`, then to about 1.5 near 2.5 kHz. That is a broad hump, about 1.7 dB above a plane-wave tube at its peak. It is not the narrow neck resonance found in the rejected OSSE horns.

## 7. Ranked shortlist for installed comparison

| Rank | Setup | Why | Blocked by |
|---|---|---|---|
| 1 | Existing `7432` or `dd78`, 10-inch layout, lowered and forward | Tests the position effect with a real, unscaled horn and a legacy exit | Support for a non-flush pose (Campaign S) |
| 2 | `ddef` at 1 inch, 10-inch layout, flush then 60 mm forward | Best compact spacing and loading | S1; scaled geometry; installed cache fix |
| 3 | `4f95` at 1 inch, same layout | Coverage and loading control; prices depth | S2; same two items |
| 4 | Best 1-inch Crowe-X (X04 or X05) | Mechanism arm; no spacing advantage | Stage A; installed cache fix |

Stronger-loading 36 mm horns stay as alternatives, but the ones checked lose horizontal angle above 8 kHz.

## 8. Smallest experiment that could change the design

**One installed solve: `7432` on the 10-inch layout, 80 mm forward, 236 mm spacing.** Not approved and not queued. About 7-8 minutes (stored comparable solves: 415 and 469 s).

- It covers 16 % of the cone, so it is the hard case for the shadowing this estimate ignores.
- **If the vertical dip at 900 Hz is 4.5 dB or less** (estimate 3.5), position becomes the main design lever and the mount should be built around a lowered, forward horn.
- **If it is over 6 dB**, stay flush and put the effort into a smaller mouth.
- It needs no 1-inch geometry, scaling or exit fix.

## 9. Not verified

Stage A results; any installed 1-inch case; any forward pose; woofer shadowing; real driver output; L_spk for the estimated rows.

Scripts: `compare_k_laws.py`, `poses.py`, `estimate.py`, `validate_estimate.py` (part A; part B is superseded by `crossover_map.py`), `crossover_map.py`, `null_focused.py`, `write_stage_a.py`, `figure.py`. Run from the repo root with `.venv\Scripts\python.exe`.
