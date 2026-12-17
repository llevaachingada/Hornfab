# HornFab compact two-way: acoustic decision record

**Version 2, 14 December 2026, 21:15 ET.** Acoustics lead (Claude). CPU work only: no solve, queue, Git, purchase or fabrication. Version 1 is kept as [DECISION_RECORD_v1_2026-12-14T2045.md](DECISION_RECORD_v1_2026-12-14T2045.md).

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

## 0. What changed in version 2

1. **Crossover passes are knife-edge (section 1.2).** On 33 solved cases, a guarded rule that passes the ±20 deg null test at 800 or 900 Hz fails in almost every case when the delay moves by only 0.05 ms. A pass/fail count without a tolerance check is not a design result.
2. **Horn height is set by where vertical control must start, not by the woofer (section 2.1).** To hold 50 deg vertically from 1.6 kHz, stored horns need a mouth of about 340 mm or more. Woofer size changes the spacing much less.
3. **Product shortlist (section 2):** 10-inch first, 12-inch for low-crossover robustness, 1-inch horn as the HF-extension variant. The 8-inch is rejected under the current brief.
4. **Source experiment (section 3):** a 2 x 2 at 36 mm that separates wall start angle from source curvature. It needs 2 new solves; the other 2 corners are already solved.
5. **Asymmetric geometry (section 4):** trimming the lower-lip curl buys modest packaging, and only with overhang. The first controlled experiment is tied to the R1 shadowing result. Explicit half-span geometry needs an Engineering route.

## 1. Installed evaluation: R1 and evaluator rules

### 1.1 R1 placement solve: status

Requested in `REQUESTS/ACOUSTICS_2026-12-14T2045_R1-R3_placement_stageA.md`. **Not solved yet.** The GPU is running Queue 2. The prediction stays frozen: `data/pose_prediction_frozen.csv`, sha256 `eeb348d0e25b645c11fb7881e3b35c86f1c01ea7692229fbecf8ab333293a37b`. Pose, clearances and decision thresholds are in v1 section 5.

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
| **Robust: pass at all 9 tolerance corners, then lowest L_spk** | **6** (all LR4, median L_spk 3.19) | **0** | **0** |
| *R1 pose estimate (7432, 103 mm lower, 80 mm forward), robust* | *pass, LR2, L_spk 2.35, worst corner 5.9 dB* | *pass, LR8 only, worst 5.4 dB* | *fail (best worst corner 6.7 dB)* |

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
6. **Robust selection** (`data/robust_select.txt`): at today's flush spacings no case passes robustly at 900 Hz, and 6 of 33 do at 800 Hz. The median best worst-corner drop is 6.2 dB at 800 Hz and 8.0 dB at 900 Hz. The frozen R1 pose estimate passes robustly at 800 Hz with LR2. If R1 confirms it, lowering is the only robust route found so far.
7. **Support gate as wired** cannot return PASS: the detector never reports `proves_absence`. Sent to Engineering (`REQUESTS/ACOUSTICS_2026-12-14T2140_support_gate_never_passes.md`).
8. **The deeper cause is geometric.** At 344-368 mm centre spacing, any ±20 deg vertical window at 900 Hz sits near the first interference null whatever the DSP. Lower spacing (pose or smaller vertical extent) is the only robust lever. This is why R1 matters.

### 1.3 Acceptance criteria for Engineering, claim by claim

| Claim | Requires |
|---|---|
| "Installed result reproduces" | Same mesh sha, grid id (51-point for reference work), frame origin, source basis and drive units. Rebuilt control sha must match the stored one |
| "Placement improves the window" | Both arms solved. Same-DSP comparison plus equal-budget refit. Improvement still present at the worst tolerance corner. Woofer-field change reported. No attribution to one coordinate if two moved |
| "Crossover setting passes" | Official SYS-18 at ±20 deg on a real filtered sum with the support gate, at all 9 tolerance corners. Seated ≥ -3 dB, ripple ≤ 3 dB. LR order stated. Margin to 6 dB reported |
| "Translation estimate is good enough to preselect" | On solved pairs: horn-field rms ≤ 1 dB / 10 deg, SYS-18 drop error ≤ 1.5 dB, woofer-field change ≤ 1 dB. Separately for flush and overhanging poses |
| "Geometry change helps" | Same pose and DSP first, then equal-budget refit. Neutral control solved on the same route. Packaging gain reported separately |
| "Driver X works" | Measured complex response and impedance on the fixture (section 3.4), at the chosen crossover and above |
| Never acceptable | Free-delay L_spk as a selection. A historical fitted delay exported as a DSP setting. Absence of support read as PASS. Ranking across different grids, distances or source bases |

## 2. Compact system shortlist

### 2.1 What sets the size [archive, 10,202 stored horns]

Size x frequency (mm x kHz) needed to hold the angle, 5th percentile (`data/mouth_size_law.txt`):

| Requirement | Needs |
|---|---|
| V ≤ 55 deg | mouth height × f ≥ 541, so **338 mm at 1.6 kHz**, 271 mm at 2 kHz |
| H ≤ 85 deg | mouth width × f ≥ 398, so **442 mm at 900 Hz**, 398 mm at 1 kHz, 332 mm at 1.2 kHz |

Stacked spacing ≈ woofer frame radius + 22 mm (land and gap) + horn half-height. The ±20 deg two-source limit is about 371 mm at 900 Hz, 334 at 1000 and 278 at 1200.

| Woofer | Flush spacing with a 338 mm horn | Fits 900 Hz | Fits 1000 Hz | Fits 1200 Hz |
|---|---|---|---|---|
| 12-inch (frame 315) | ~349 | yes | no | no |
| 10-inch (frame 261) | ~322 | yes | marginal | no |
| 8-inch (frame ~230 [assumed]) | ~306 | yes | yes | no |

**Consequence:** with vertical control from 1.6 kHz, no woofer allows a crossover above about 1 kHz without overhang. Woofer choice then turns on headroom, box size and directivity match, not spacing. Relaxing vertical control to start at 2 kHz would allow about a 270 mm horn and about 50 mm closer spacing.

**Owner decision:** keep vertical control from 1.6 kHz (current brief) or move it to about 2 kHz (smaller, closer)? I recommend keeping 1.6 kHz for the first prototype and testing the 2 kHz variant only as a compact-geometry arm.

### 2.2 Woofers with an 80 Hz subwoofer [lumped; `data/compact_boxes.txt`, `data/woofer_headroom.txt`]

| Woofer | Vented box for flat 80-200 Hz | Max SPL 80 / 100 Hz, 1 m half space | Sealed alternative |
|---|---|---|---|
| FaitalPRO 10PR320 | 25-35 L, fb ~70 Hz | 113 / 119 dB | 18-25 L, -6 dB at 80 Hz (EQ-able) |
| 18 Sound 10NW650 | 25-35 L, fb ~71 Hz | 113 / 119 dB | similar |
| FaitalPRO 12PR300 | 45 L, fb ~67 Hz | 118 / 122 dB | 35-45 L |
| B&C 12NDL88 | 25-35 L, fb ~73 Hz | 116 / 122 dB | 25 L |
| B&C 8MBX51 | not modelled (catalogue file incomplete) | displacement limit 107 / 111 dB | - |

These ceilings already exceed home needs. About 105 dB peaks at 1 m per speaker is plenty at 3 m. With the 80 Hz high-pass, any of these works in 25-35 L, far smaller than the research box. Sealed is the credible alternative for transient behaviour and group delay; a vented box tuned near 70 Hz sits just under the subwoofer transition. Choose by measured group delay and port noise, not by a model.

### 2.3 Ranked architectures

| Rank | Architecture | Components where evidence permits | Main risk |
|---|---|---|---|
| **1** | **10-inch + 1.4-inch horn, 900 Hz** | 10PR320 (alternative 10NW650) in 28 L vented, fb ~70 Hz. 1.4-inch driver of the HF1440 class (alternatives B&C DE1090TN, 18 Sound ND1460A; Components to confirm). Horn about 440 W x 340 H x 210 D, 80 x 50 from 900 Hz. Box about 300 W x 470 H x 320 D | Robust vertical pass needs lowering by pose |
| **2** | **10-inch + 1-inch horn, 900-1000 Hz** | Same box. BMS 4550 (800 Hz rated) or 4552ND (1 kHz rated). 1-inch horn about 400-440 W x 340 H | Low-frequency limit and travel of 1-inch drivers unknown |
| **3** | **12-inch + 1.4-inch horn, 800 Hz** | 12NDL88 for headroom or 12PR300, in 30-45 L. Same horn class | Biggest. Best low-crossover pass rate before tolerance |

Why each:
- **1:** best compact installed evidence so far (`dd78`, 10-inch, L_spk 2.55), adequate headroom, and a 1.4-inch driver comfortable at 900 Hz. HF above 8 kHz remains the weakness of 36 mm horns (`7432` H 63 deg at 12.7 kHz [solved]).
- **2:** holds horizontal angle to 12.7 kHz [similarity] and fits the same box. It promotes once Stage A and a driver measurement exist.
- **3:** 31 of 33 guarded passes at 800 Hz, and the best woofer and horn directivity match near 1-1.5 kHz. Not compact.

Rejected neighbours:

| Option | Why rejected |
|---|---|
| 8-inch | Fits spacing at 1 kHz, but at 900-1000 Hz an 8-inch is much wider than an 80 deg horn (a large power-response step) and has the least headroom. Matching its directivity needs 1.5 kHz or more, which a 338 mm horn cannot reach in spacing. Revisit only if vertical control moves to about 2 kHz |
| 240 mm-tall compact horn (`ddef` class) | Misses V ≤ 55 deg below about 2 kHz [similarity] |
| 15-inch | Not compact; no benefit with a subwoofer |
| HF1440 as a "2 deg" product choice | Its exit field is unknown (section 3) |

**What I need from Components (via Engineering):** see `ACOUSTICS.md`, required inputs. Mainly:
- 8- to 10-inch woofers with cone depth and surround height.
- 1-inch and 1.4-inch drivers with published exit construction and price.
- Measured or published impedance curves.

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
- **Loading** should follow the wall only (the cap changes area by under 1 %).

**Decision it makes:** whether HF work goes into throat and wall matching (geometry) or needs a measured driver wavefront (source). A curvature-dominated result means no ideal-cap HF ranking above about 10 kHz should be trusted until drivers are measured.

**Cost:** about 100 s each, 2 solves. Prerequisite: S10 uses a non-legacy exit angle, so it needs the reviewed `MeshSpec.driver_exit` in the runtime. S01 has a distinct cap key and is safe either way.

**Abort:** if S01 does not reproduce S00 below 8 kHz within 1 deg (the cap should not matter there), stop and inspect source meshing.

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

### 4.2 First controlled asymmetric experiment: E1, conditional on R1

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
| Stop | If R1 shows woofer-field change ≤ 1 dB, E1 is not worth running. The overhang is then acoustically benign; spend effort on the pose and the 1.6/2 kHz height question instead |

No installed geometry search until R1, the robust evaluator and one paired E1 comparison all agree.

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

**Compression-driver protection:**
- DSP high-pass at least 0.7 x the driver's rated minimum crossover, never below the maker's figure.
- A series capacitor near 0.45 x fc; at 8 ohm, 47 uF ≈ 420 Hz. Include it in the phase model.
- Amplifier gain set for at most about 10 W on the horn channel.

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

## 6. Next experiments, ranked by how much they can change what we build

| Rank | Experiment | Decides | Cost | Status |
|---|---|---|---|---|
| 1 | R1 placement solve (7432 12-inch) | Whether overhang lowering is the design lever; whether translation screening is trustworthy for overhang | ~8 GPU-min | Requested |
| 2 | Source 2 x 2 (S01, S10) | Whether HF work is geometry or source | ~4 GPU-min | Requested now (R5) |
| 3 | Stage A (S1, S2, X04, X05) | Whether the 1-inch arm is real | ≤ 15 GPU-min | Approved, held |
| 4 | Driver probe fixture | Real wavefronts and protection | Print + measuring | Owner decision |
| 5 | Compact 10-inch installed control (matched pair for rank 1) | Rank-1 installed truth | ~8 GPU-min | After R1. Needs a 28 L box in the installed builder (Engineering) |
| 6 | E1 asymmetric lower lip | Whether woofer-conditioned geometry helps | 2-3 installed solves | Conditional on R1 shadowing |

## 7. Open items held by others

| Owner | Item |
|---|---|
| Engineering | R1; Stage A runtime; half-span explicit-geometry route (R4); 28 L 10-inch box in the installed builder (R6); support gate on the filtered sum |
| Components | Woofer and compression-driver fields listed in `ACOUSTICS.md`. The `bc_8mbx51.yaml` record lacks `p_aes_w`, `cutout_mm` and `depth` |
| Owner | Vertical control onset (1.6 or 2 kHz); whether to acquire two drivers for the fixture |
