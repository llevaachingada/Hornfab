# HornFab reference speaker: acoustic decision record

**Version 1, 14 December 2026, 20:45 ET.** Acoustics and prototype lead (Claude). CPU work only. No solve, queue, Git, purchase or fabrication.

Labels:
- **[solved]** stored BEM fields
- **[estimate]** a solved field moved by translation, with its validation stated
- **[similarity]** a solved horn read at another scale
- **[maker]** manufacturer page
- **[assumed]**

Engineering's actions are in [REQUEST_TO_ENGINEERING.md](REQUEST_TO_ENGINEERING.md). Earlier evidence:
- [1-inch loading study](../crowex_1in_loading_2026-12-14/README.md)
- [installation study](../crowex_1in_system_2026-12-14/README.md)
- [HF narrowing designs](../hf_narrowing_candidate_designs_2026-12-14/README.md)
- [installed integration](../installed_integration_2026-12-14/README.md)

## 1. Recommended reference system

**One adjustable 12-inch reference speaker**, built to be measured, not as a final product:

| Part | Choice | Why |
|---|---|---|
| Horn | `7432736f593c`, 36 mm exit, printed | The only horn with a solved 51-frequency installed control. Best stored installed score (L_spk 2.41) |
| Compression driver | FaitalPRO HF1440 | Matches the 36 mm exit the horn was solved with. Rated from 700 Hz at 12 dB/oct or steeper [maker] |
| Woofer | FaitalPRO 12PR300 | The solved control's woofer. Suits about 70 L net vented [lumped model] |
| Cabinet | 420 W x 620 H x 420 D mm, unchanged | Same box as the solved fields, so simulation and measurement compare directly |
| Horn mount | Adjustable sled on the cabinet top | Nominal pose (solved) and the proposed lower, forward pose (section 5) on one box |
| Crossover | **900 Hz control; 800 Hz leading research setting** | Section 3 |
| Electronics | Active: one amplifier channel per driver, DSP crossover, delay and EQ | No passive network |

This is a reference to measure. It is not the product.

## 2. Strongest alternative

**A compact 1-inch horn on a 10-inch woofer in a smaller box.** Shrunk `ddef6e303c05` is 369 x 240 x 199 mm. BMS 4550 or 4552ND driver; FaitalPRO 10PR320 in about 40 L.

- **Why it may win:** smallest spacing, lowest vertical dip at 1.0-1.2 kHz [estimate], horizontal angle held to 11.3 kHz [similarity].
- **Why it is not the reference:** no installed solve, no solved coverage above 11.3 kHz, no matched 10-inch control, and the driver's real output and travel are unknown.
- **What it waits for:** Stage A (S1, S2), then a 10-inch control.

The 1-inch Crowe-X (X04 / X05) stays a mechanism experiment. It has no spacing advantage.

## 3. Current evidence

### 3.1 Crossover selection on 33 solved installed cases

Same cases, 51 frequencies, angles, delay grid (±0.65 ms in 0.05 ms steps), gains (-2, 0, +2 dB) and slopes (LR2, LR4, LR8) for every rule. PASS is the SYS-18 null test over ±20 deg vertical, 6 dB limit.

| Rule | 800 Hz | 900 Hz | 1000 Hz | Median L_spk at 900 | Slopes at 900 |
|---|---|---|---|---|---|
| Fixed, historical in-phase delay | 2 | 1 | 0 | 3.05 | - |
| Frozen constrained, lowest L_spk | 22 | **1** | 0 | 2.81 | mostly LR2 |
| Window-first, deepest-protected ±20 deg | 30 | **12** | 0 | 3.33 | LR8 32 / 33 |
| **Guarded: pass ±20 deg, then lowest L_spk** | **31** | **19** | 2 | 3.17 | 11 LR8, 6 LR4, 2 LR2 |
| Guarded, LR8 not allowed | 31 | 8 | 1 | 3.00 | - |
| Free, diagnostic bound only | 0 | 0 | 0 | 2.38 | ripple fails in 26 |

How the two old counts relate:
- **1/37** was the frozen-constrained rule on 37 cases. The 4 extra cases came from a second folder.
- **12/33** was the window-first rule. On the same 33 cases, frozen-constrained gives 1/33 at 900 Hz.
- **The rule caused the difference, not the case set.**
- Window-first maximises the cancellation floor. Guarded tests the null threshold directly, which is why it passes more.

What this means:
- **800 Hz is the strongest crossover for these 36 mm horns at today's spacing.** 31 of 33 pass, almost all with LR2 or LR4, at a median L_spk of 2.71 (no worse than the frozen rule).
- **900 Hz stays the control.** Passing it mostly needs LR8, and the score cost is about 0.36.
- **1000 Hz and above fail at current spacings.**
- **Not yet scored:** the 4 cases left out above, and the support gate (`installed_support_gate_v1`).

**Proposed selection rule (research, not adopted):**
1. Seated window at least -3 dB.
2. On-axis ripple at most 3 dB.
3. SYS-18 within ±20 deg at most 6 dB.
4. Then lowest L_spk.
5. Prefer LR4 unless LR8 is needed to pass. If nothing passes, report the best attempt as FAIL.

Report beside it: wider-angle cancellation (±30-60 deg), reflection floor, filter order and the driver's protection margin. Never choose a free delay on L_spk alone. No setting here goes into hardware DSP: phases and levels come from ideal-drive BEM.

### 3.2 Horn and woofer spread [solved installed fields]

| -6 dB width H x V | 800 Hz | 900 Hz | 1000 Hz | 1200 Hz | 1500 Hz |
|---|---|---|---|---|---|
| 12-inch woofer | 120 x 132 | 115 x 132 | 105 x 122 | 115 x 125 | 85 x 80 |
| `7432` horn | 85 x 122 | 80 x 108 | 75 x 98 | 80 x 82 | 85 x 72 |
| 10-inch woofer | 125 x 138 | 110 x 142 | 110 x 138 | 140 x 135 | 110 x 112 |

The 12-inch woofer matches the horn's spread only near 1.5 kHz. That argues for a higher crossover, while vertical interference argues for a lower one. The horn is 35 deg narrower horizontally at 900 Hz. Expect a power-response step at crossover, and measure it.

### 3.3 Position

On the 12-inch box, moving the horn lower and forward is predicted to cut the 900 Hz vertical dip more than any horn swap [estimate; section 5]. On the 10-inch layout the compact `ddef` reaches 220 mm spacing at 60 mm forward without covering the cone ([installation study](../crowex_1in_system_2026-12-14/README.md) section 4).

### 3.4 One-inch evidence

- [similarity] Shrunk `4f95` and `884b` hold 78-80 deg H to 12.7 kHz, with Re z 0.50-0.59 at 1.2 kHz.
- Stage A (S1, S2, X04, X05) is approved but held for the reviewed runtime exit fix. **None of it is solved yet.**

### 3.5 Woofer boxes [lumped model, natural vented response, 2.83 V]

| Woofer | Net volume | F3 | Max SPL at 40 / 63 Hz, 1 m half space | Limit |
|---|---|---|---|---|
| 12PR300 | 70 L, fb 54 Hz, port 117 cm2 | 62 Hz | 102 / 117 dB | travel |
| 12PR300 | 85 L, fb 52 Hz | 56 Hz | 104 / 117 dB | travel |
| 10PR320 | 40 L, fb 54 Hz, port 76 cm2 | 59 Hz | 102 / 114 dB | port |
| 10PR320 | 55 L, fb 55 Hz | 54 Hz | 101 / 113 dB | travel |

Sensitivity is about 99 dB (12-inch) and 96 dB (10-inch) against 109 dB for the HF1440 on its maker's horn. The horn channel will be padded, leaving plenty of headroom.

**Challenge to the current cabinet:**
- The "10-inch" solved cases reuse the 12-inch box. That is about twice the 10PR320's natural volume, so a 10-inch product needs its own narrower box.
- The solved cabinet's port is 28 cm2, too small for real use. Its BEM port tag is excluded from the score, so it does not affect the 900 Hz results.

## 4. Physical uncertainties and missing component data

| Item | Status | Needed for |
|---|---|---|
| HF1440 terminal position and rear wiring room | Not stated (Faston terminals) [maker]. Technical drawing PDF not yet read | Sled clearance |
| HF1440 exit angle and phase-plug field | "Combined exit", angle not given [maker] | Any HF claim above 8 kHz |
| BMS 4550 / 4552ND exit angle, diaphragm area, travel limit, filter slope | Not on sheets [maker] | 1-inch alternative |
| 12PR300 cone depth, surround height, dust cap | Not printed [maker]; Xmax 4.92 mm, Xdamage 14 mm are | Forward-pose cone clearance; I used 20 mm [assumed] |
| Real driver transfer (phase plug, diaphragm modes, compression chamber) | Ideal uniform-cap BEM only | DSP settings, top octave |
| Printed horn wall stiffness, damping and seams | Unknown | Measurement agreement |
| Horn cantilever support and vibration | Not modelled | Forward pose |
| Room and stand height | Not set | Listening-window choice |

## 5. Next minimal experiment: one matched placement solve

**Same assembly as the solved control:** `7432736f593c__12in`, full model, horn EPW 8, 51 frequencies, frame origin frozen at nominal (y 508.18 mm).

**Coordinates** (case frame, mm; x lateral, y up, z forward; baffle z = 0; cabinet top y = 310; cone centre y = 140):

| | Throat z | Mouth front z | Horn axis y | Centre spacing | `pose_offset_mm` for `build_installed` |
|---|---|---|---|---|---|
| Control (solved) | -211.13 | 0.00 | 508.18 | 368.2 | (0, 0, 0) |
| **Proposed** | **-131.13** | **+80.00** | **405.18** | **265.2** | **(0, -103.0, +80.0)** |

The installed builder's offsets move the throat (tag 2). Its "seated" fixture puts the throat at the baffle and the mouth 211 mm forward, which is a different intervention.

**Clearances** [real horn mesh; HF1440 124 x 75 mm [maker] plus 30 mm terminals and cable [assumed]]:
- Horn above the cabinet top: 10.6 mm.
- Driver body above the cabinet top: 33.2 mm, room for a 5-25 mm cradle.
- Horn lip in front of the cone: at least 30 mm (20 mm cone-travel allowance [assumed] plus 10).
- Horn covers about 10 % of the cone in front view.

Support: the driver sits in a cradle on the sled. The horn cantilevers about 80 mm past the front edge. A printed horn of about 1.3 kg [assumed] needs a rib from the driver flange to the sled. The cradle and rib are outside the acoustic model.

**Why this pose and not another:**
- Mouth 60 mm forward only reaches 343 mm (its lower lip falls inside the cone zone).
- At 70 mm forward the lip clears the cone and the horn can drop to 272 mm.
- 80 mm gives margin.
- At 120 mm forward, the driver body sits 10.7 mm above the cabinet top, too little for a cradle.

The installed lane's seated fixture is not credible:
- It puts the throat at the baffle with the axis at 334 mm.
- A 124 mm driver behind that throat would extend about 38 mm below the cabinet top, inside the box.
- Its clearance check did not include the driver (`frame_checked=False`).

**Frozen prediction.** Written before any solve; data `data/pose_prediction_frozen.csv`, sha256 `eeb348d0e25b645c11fb7881e3b35c86f1c01ea7692229fbecf8ab333293a37b`. The prediction is solved control plus (estimated pose minus estimated control).

| SYS-18 worst drop within ±20 deg, 900 Hz | Solved control | Predicted pose | Height only [model] | Depth only [model] |
|---|---|---|---|---|
| Fixed in-phase | 10.9 | 5.5 | 7.5 | 11.6 |
| Frozen constrained | 10.0 | 6.5 | 7.0 | 9.1 |
| Window-first | 7.6 | 3.6 | 4.5 | 7.3 |

At 800 / 1000 / 1100 Hz the window-first prediction is 3.5 / 5.5 / 6.8 dB. Frozen-constrained L_spk at 900 Hz is predicted to change by about +0.03.

The model gives most of the change to lowering. Moving forward alone slightly worsens the window. **This decomposition is the model's, not a measurement.** The solve changes both at once, so it cannot attribute the change to height alone.

**Estimate's track record:**
- **Field accuracy:** a standalone field moved to a solved flush pose matches within 0.25 dB and 1.7 deg (median of 33).
- **Null-test verdict:** on another horn's woofer field, the pass/fail verdict agreed in 126 of 134 checks.
- **Not covered:** no forward pose, and no horn in front of the cone. This solve tests exactly that.

**Usefulness test for the estimate** (decide after the solve; record both):
- **Field moved correctly:** posed horn field against the estimated one, median rms within 1 dB and 10 deg over ±20 deg at 500-2000 Hz.
- **Dip predicted correctly:** window-first SYS-18 drop at 900 Hz within ±1.5 dB of 3.6.
- **Woofer field undisturbed:** solved posed woofer field against the control's, rms within 1 dB over ±20 deg at 700-1200 Hz. A larger change means the horn is shadowing the cone.

If the first two hold, translation stays a screening tool for overhanging poses. If the woofer field moves, a donor woofer field must not be used for any overhanging pose.

**Decision this solve makes:**
- **Window-first drop at 900 Hz of 4.5 dB or less:** build the sled around lowered, forward poses and test 800-900 Hz on hardware.
- **Over 6 dB:** keep the horn at the baffle and put the effort into a lower-profile horn.
- **In between:** solve one height-only pose (if mechanically legal) before deciding.

**Cost:** one full-model solve. Stored comparable full solves took 414.5 s (15,542 dofs) and 469.4 s.

## 6. Conditions for selecting the prototype hardware

Buy and build the reference only when all hold:

1. **Placement solve done and compared** with the prediction above. The sled range then covers whichever pose wins.
2. **HF1440 mechanical drawing read:** terminal position, and bolt circle 102 mm with 4x M6 [maker], confirmed.
3. **Exit adapter decided:** the horn's printed throat face matches the 35.8 mm exit [maker]. No step larger than 0.5 mm.
4. **Protection plan:** a DSP high-pass at the chosen crossover, plus a 47 uF series capacitor (about 420 Hz with the 8 ohm driver). That capacitor goes into the crossover phase model before any alignment.
5. **Amplifier gain set** so the horn channel cannot exceed about 10 W at full DSP output [assumed target, far under the 120 W AES rating].
6. **Woofer box at 70-85 L net** with a port of at least 100 cm2; port placement tested front against rear.

For the 1-inch alternative, also:
7. **Stage A:** S1 holds `ddef` H within 6 deg of its steady angle to 12.7 kHz.
8. **A matched 10-inch control** has been solved.
9. **The BMS maker answers or a bench test** gives travel and response at 800-1000 Hz.

## 7. Preliminary cabinet and mounting concept

![concept](figures/reference_concept.png)

**Cabinet** (one design for the reference; product boxes come later):
- **Shell:** 420 W x 620 H x 420 D external, 18 mm birch plywood. Front baffle doubled to 36 mm.
- **Woofer insert:** a 36 mm replaceable panel, about 360 x 360 mm (12-inch: 283 mm cutout, 298.5 mm bolt circle; 10-inch: 230 mm cutout, 246 mm bolt circle [maker]). Woofer centre 140 mm above cabinet centre for the 12-inch, as solved.
- **Lower insert:** holds the port and test terminals, so port position can change.
- **Bracing:** one horizontal shelf brace at about y -60 mm with an 80 mm hole, and one front-to-back window brace. Lining on the side walls and top only, so the volume stays known.
- **Net volume:** about 75-80 L after drivers, port and braces. A 10-inch insert also needs a volume filler block (about 30-40 L) to land near 40-45 L.
- **Terminals:** separate per driver, plus a bypass link for measuring each alone.

**Horn sled:**
- **Rails:** two 20 x 20 mm aluminium rails on the cabinet top, M6 inserts, carrying a 12 mm plywood carriage.
- **Forward adjustment:** mouth 0-160 mm ahead of the baffle, in 10 mm detents.
- **Vertical adjustment:** stacked 5 mm spacers under the driver cradle, 0-140 mm (control axis 508 mm, proposed 405 mm).
- **Driver cradle:** printed or plywood saddle on the carriage, with the driver bolted to the horn's throat flange through a printed adapter (HF1440 4x M6 on 102 mm; BMS 2x M6 or 2x M5 on 76.2 mm [maker]).
- **Horn:** printed in sections with a printed flange and a rib to the carriage. Optional thin front strut for the forward pose, removable to test whether it matters.

**Repeatable reference positions:**
- Dowel holes at every detent, and a printed gauge for horn axis height.
- Measurement datum: the baffle plane, cabinet centreline, and a marked point at the horn axis height.

**Stereo:** the second unit copies the first only after section 8 passes, using drilling templates made from the first.

**Underside sculpting and exterior rollback:**
- **Worth doing only for the flush 1-inch `ddef` on the 10-inch layout**, where up to 59 mm lies between horn and floor.
- **Not needed for the 12-inch reference:** at the proposed pose the horn's lower lip sits ahead of the cabinet. The binding limit is the cone zone, then the driver body.
- **Keep the inner wall untouched.** Shape only the outer shell, so the acoustics stay comparable.

## 8. Measurement and acceptance for one prototype, before the stereo pair

Setup: outdoors or a large room with gating; a calibrated microphone at 2 m; a turntable with 5 deg steps; one height for the horn axis; separate drive per driver through the DSP.

| Test | Pass |
|---|---|
| Woofer and horn impedance, each alone | Box tuning within ±3 Hz of design. No unexplained resonance between 500 Hz and 5 kHz |
| Horn H and V -6 dB widths, 1-12.7 kHz, gated | Within ±5 deg of solved standalone/installed widths, 1-8 kHz. 8-12.7 kHz reported |
| Woofer H/V, 500-2000 Hz | Within ±10 deg of the installed BEM woofer field |
| Acoustic offset between the drivers, from impulses | Within 0.1 ms of the geometric throat-to-cone offset after the driver's own delay is measured, or the difference is explained |
| Summed response at chosen setting, ±20 deg vertical | Worst dip within 2 dB of the solved or estimated prediction for that pose and setting |
| Distortion, each driver, 90 dB at 1 m, crossover ±1 octave | Horn H2 and H3 below 1 % above 1.2 x crossover. Woofer H3 below 1 % at 800 Hz |
| Repeatability: remove and reseat the horn sled | Summed on-axis within ±0.3 dB, and the ±20 deg dip within ±0.5 dB |
| Pose comparison on hardware | Nominal against proposed pose at 800 and 900 Hz, same DSP; sign of the change matches the solved comparison |

Only after this passes: build the second unit, then confirm it matches the first within ±0.5 dB, 200 Hz-10 kHz on axis, and ±1 dB at ±30 deg horizontal.

## 9. Open items held by others

- **Engineering:** reviewed driver-exit identity in the runtime, for Stage A and for any 1-inch installed case.
- **Engineering:** full-grid binding for the placement solve, and the 4 cases left out of section 3.1.
- **Engineering:** the support gate wired to the filtered sum.

Changes from my earlier reports:
- 900 Hz passes: 1 of 37 under the score-first rule; 12 of 33 window-first; 19 of 33 guarded.
- The 10-inch woofer belongs in a smaller box than the shared research cabinet.
