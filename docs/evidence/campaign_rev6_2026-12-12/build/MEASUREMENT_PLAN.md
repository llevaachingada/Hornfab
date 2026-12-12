# Rev 6.2 first-prototype measurement plan (build package, plan section 7.4)

Lane B, 2026-12-12. This is the bench half of the section 7.4 build package: a step-by-step
measurement plan for the **first prototype** of one Home candidate and one Compact candidate. It
sets no new acoustic threshold, no acceptance limit, no objective and no score. It is a prototype
plan, not a product claim; the plan itself says a package is "a prototype to build and measure, not
a finished product claim" (`docs/plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md`
section 7.4).

The plan is written to be executable with ordinary gear: a measurement microphone and stand, a
two-channel audio interface (or a USB mic for magnitude-only work), room-measurement software that
can do log sweeps and impulse-response gating, a two-in/four-out DSP with LR2/LR4 filters,
per-channel delay, polarity and parametric EQ, two amplifier channels, a multimeter, a laser
distance meter, an angle jig or turntable, and a thermometer/hygrometer. A microphone calibrator
and an impedance jig (DATS/Woofer Tester or a resistor-and-interface rig) are useful but not
assumed; their absence changes what can be claimed, not the sequence.

## Status, candidates and what already exists

No speaker-level winner exists yet. Queue 2 is blocked on S3 (`queue/STATUS_A.md`; `speaker/STATUS_S.md`),
so neither finalist has an installed solve, an `L_spk`, an installed `fc`/slope/delay choice, or a
SYS-18 crossover-null count. The stored `system_runs/` cases are proxy cases (LEAD-500, FAV-*,
HOME-*), not these designs. The only stored predictions for the finalists are the standalone horn
`solve` files. The in-loop `speaker_solve` cache layout (`<run_dir>/speaker/<design_hash>/`) exists
in the smoke attempts (for example `runs/smoke_speaker_v1b/...`); those smoke runs are invalid under
S3, contain no finalist, and are not a prediction.

| role | design | horn-side status | stored prediction in the checkout | source |
|---|---|---|---|---|
| Home | `e914a2d42736` | F 0.5896, H 76.36 / 1.79 deg rms, V 50.30 / 1.70 deg rms, worst 1.791 deg; passes the <= 3.0 deg Home **wobble** gate, but has no installed check; 465.8 x 311.3 x 286.2 mm | `runs/20261211T144842Z-screen-f95f7c/designs/e914a2d42736/{design.json,metrics.json,response.npz}` | `build/FINALIST_REVIEW.md`; run files |
| Compact | `0bd4e9795ca3` | F 1.4569, H 79.66 / 4.35 deg rms, V 54.54 / 4.17 deg rms, worst 4.352 deg; **fails** the <= 4.0 deg Compact promotion gate; 347.5 x 345.7 x 252.6 mm | `runs/20261212T033943Z-screen-e1d1be/designs/0bd4e9795ca3/{design.json,metrics.json,response.npz}` | `build/FINALIST_REVIEW.md`; run files |
| Compact alternate | `11f1bdb1a69f` | F 1.4512 (F-best), H 78.99 / 4.27 deg rms, V **55.07** / 4.25 deg rms, worst 4.275 deg; V mean 0.07 deg outside the 45-55 corridor; **fails** the <= 4.0 deg gate | same CL-1 run, `.../designs/11f1bdb1a69f/...` | `build/FINALIST_REVIEW.md` |

`0bd4e9795ca3` is the strictly eligible compact candidate; `11f1bdb1a69f` is the F-best alternate.
Neither is a promotion. The compact build package **cannot be finalised** from CL-1/CL-3 on the
current evidence: the best compact designs are 4.27 and 4.35 deg worst-plane, and CL-3 is 5.02 deg
(`build/FINALIST_REVIEW.md`). Building `0bd4e9795ca3` is a measurement decision, not a promotion.

The candidate briefs are not interchangeable. The campaign Home brief content hash is
`d5f27c726b673de9` for
`examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml`; the compact
brief content hash is `890c15e6ddda11bb` for
`examples/briefs/compact355_2026-12-12/compact355_80x50_xo900_c12_v1.yaml`. Do **not** use
`examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml`
(content hash `752322463e35`); plan section 3.4 explicitly says the Home brief `d5f27c726b67`
must never be mixed with `752322463e35` or `7d952879710c`. The finalist run's resolved brief is
`d5f27...` with `target.band_lo_hz: 350.0` and `band_hi_hz: 8000.0`
(`runs/20261211T144842Z-screen-f95f7c/run.json`, `config.brief`).

Three hashes appear around the Home brief and must not be conflated: the YAML file's SHA-256
prefix `f289e93c4d5e76ea` (what `science/STATUS_B.md` calls "content sha16"), the
`brief_content_hash` `d5f27c726b673de9` computed from the resolved brief (the campaign identity
used in plan section 3.4), and the design's `design.json.generator.brief_hash` `c6a7b59f4f44`.
The first is a file digest, the second is the resolved-content identity, and the third is the
design's stored brief handle. Record all three rather than treating one as another. The Compact
design's stored handle is `578fc8ff901f`; its resolved brief content hash is `890c15e6ddda11bb`.

**No number in this plan is a bench acceptance limit.** The only numeric gates named are existing
campaign rules and limits cited for comparison (the search promotion gates, the owner's 355.6 mm
shell limit, the `home_w1_v1` 0.5 load threshold and the SYS-18 reporting detector); they are not
new and are not applied to the prototype here. Measurement settings (1 m, 2.5 or 5 deg, 1/24 octave)
are resolution choices, not pass/fail.

## 0. Four different objects, and the bands that apply

The same word "response" means four different things in this campaign. Do not move a number from
one row to another without saying so.

| object | what it is | grid / reference | stored in the checkout |
|---|---|---|---|
| standalone horn BEM | free-standing horn, ideal source at the throat, no cabinet or woofer | 24 frequencies 250-8000 Hz, 73 cut angles at 2.5 deg, 1035 balloon directions; absolute dB re 20 uPa per unit normal acceleration at 10 m; `source_motion` normal; `metrics.json on_axis_db` is a relative curve | `runs/<run>/designs/<hash>/{metrics.json,response.npz}` for each finalist |
| installed speaker BEM | horn + cabinet + woofer + port, driven one surface at a time, unit normal acceleration; the score sums tags 2 (horn), 3 (woofer), 4 (port, excluded above 300 Hz) | 51 frequencies 40-4032 Hz plus a standalone-horn splice above 4031.747 Hz, 73 cut angles, 2048 balloon directions, `distance_m: 10.0` | `system_runs/<cohort>/cases/<case>/{case.json,fields.npz}`; **proxy cases only, not the finalists** |
| bench measurement (this plan) | real drivers in the built prototype, gated free field or a labelled ground plane | 20 Hz-20 kHz sweep; report 300 Hz-10 kHz; 1 m nominal; unknown absolute calibration unless a calibrator is used | not yet measured |
| production unit | a manufactured, repeatable product | none | none |

Band map. The campaign's horn briefs score **350-8000 Hz**; the W1 constancy windows are narrower;
the speaker score is a different band again.

| use | band | source |
|---|---|---|
| Home and Compact brief `target.band_lo_hz` / `band_hi_hz` | 350-8000 Hz | `examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml`; `examples/briefs/compact355_2026-12-12/compact355_80x50_xo900_c12_v1.yaml` |
| W1 constancy, H plane | 900-8000 Hz | plan section 3.4; `hornlab_search/search/home_fitness.py` header |
| W1 constancy, V plane | 1600-8000 Hz | same |
| `L_spk` | 300-8000 Hz | `hornlab_search/system/speaker_score.py`, `SCORE_BAND_HZ` |
| `L_spk` installed-only report | 300-4000 Hz | `speaker_score.py`, `INSTALLED_REPORT_BAND_HZ` |
| load band (`home_w1_v1` and score diagnostics) | 900-5600 Hz | `hornlab_search/search/home_fitness.py`, `LOAD_BAND_HZ`; score `diagnostics.loading.load_band_hz` |
| this bench plan reports | 300-10000 Hz | task requirement; measure 20-20000 Hz to get the impulse response |
| stored installed solve stops | 4031.747 Hz | `speaker_score.py` header; above that the score splices the standalone horn |

The brief's `f0_hz: 900.0` is the crossover/loading target, not proof of an acoustic crossover and
not the same quantity as the selected S2 `fc` (`docs/knowledge/research_routes.yaml`,
`system_crossover_phase_centre`, forbidden equivalences: "f0_hz == the crossover frequency",
"an electrical crossover slope == the acoustic crossover"). The S2 score searches `fc` in
{800, 900, 1000, 1100, 1200} Hz and slopes LR2/LR4/LR8, with 700 Hz report-only
(`speaker_score.py`, `XO_FREQS_HZ`, `REPORT_ONLY_XO_HZ`, `CROSSOVER_TYPES`). For the first
prototype the starting point is **900 Hz LR2** because both briefs target XO 900; when comparing to
a stored case, use that case's recorded `choice.xo_hz` and `choice.crossover_type`, not the brief's
`f0_hz`.

Reference distance and normalisation. The stored installed cases declare `distance_m: 10.0`
(`system_runs/campaign_home_2026-12-11_epw8/cases/LEAD-500__12in/case.json`). The bench is at
1.0 m nominal. Absolute levels are therefore not comparable. The speaker score normalises each
driver by its own on-axis **magnitude at `fc`**, preserves phase, and then applies the crossover
(`speaker_score.py` header, "Channel and port decisions"). The bench must do the same: compare each
driver after its own `fc` normalisation; never compare horn and woofer absolute sensitivities, and
never compare a 1 m bench SPL to the stored 10 m unit-acceleration curves.

## 1. Bench sequence at a glance

| phase | action | output | proves | cannot prove |
|---|---|---|---|---|
| 0 | inspect and document the build | serials, dimensions, photos, deviations | the measured object is the intended build | acoustic performance |
| 1 | room, mic geometry, chain, gate | `session.json`, geometry sketch, gate length | geometry and chain are known and repeatable | anechoic conditions, far field at 300 Hz |
| 2 | terminal impedance sweeps | horn and woofer impedance CSV | driver health, gross horn loading, feature frequencies | the BEM `z_throat` equality, power handling, thermal compression |
| 3 | on-axis per path, then `fc` phase alignment | raw complex on-axis files, delay/cycle record | the physical delay and polarity at `fc`; on-axis shape of this unit | S2's exact model delay, `L_spk`, absolute sensitivity |
| 4 | H/V polar cuts | angle-frequency-level table, beamwidths, cut-DI estimate | plane directivity and one-angle behaviour of this unit | balloon DI, rear/side/diagonal energy |
| 5 | crossover per path, sum, polarity, SYS-18 scan | summed on-axis and vertical cuts, polarity proof, null record | the built crossover sums and where the first nulls are | the model's `L_spk` and null count, that EQ fixes an off-axis null |
| 6 | two on-axis repeats, one polar repeat | repeat files and difference table | session repeatability | unit-to-unit or production repeatability; no tolerance until repeats exist |
| 7 | compare with stored predictions and hand back | `comparison.json`, one-page summary | what the measurement did and did not reproduce | that the model is validated or the speaker is good |

Run Phases 0-7 **once for each candidate you build**. The phases are shared; the candidate table
above gives the values that change (design hash, dims, cabinet state, promotion status). Do not run
the Home and Compact units as one data set: different horn, different driver class, different
cabinet.

## 2. Phase 0 - inspect and document the build

1. **Record identity before touching anything.** Candidate role, design hash, run path, resolved
   brief content hash, horn print ID, cabinet/mock-up ID, compression-driver model and serial,
   woofer model and serial, and the person/date. A serial number is data; "unknown" is an allowed
   value and must be written as such.
2. **Check the horn coupling plane.** The brief's ideal source is an 18.0 mm exit radius at 2.0 deg
   (`examples/briefs/home_two_way_2026-12-08/...yaml`, `driver.exit_radius_mm` / `exit_angle_deg`;
   the compact brief is a byte copy except for the envelope). Measure the printed throat and the
   actual driver exit. The prediction belongs to the brief's source, not to any driver that bolts
   on; record any adapter, gasket or mismatch. The DRIVER_MODEL guide's owner rule is that horns are
   printed without a separate throat adapter and only the coupling plane must be round at the
   driver exit (`docs/guides/DRIVER_MODEL.md`, "Throat rule"). An adapter is a build change; do not
   hide it.
3. **Check the mouth and the shell.** Measure the printed mouth width, height and depth and compare
   to the stored design: Home 465.8 x 311.3 x 286.2 mm; Compact 347.5 x 345.7 x 252.6 mm
   (`build/FINALIST_REVIEW.md`; `design.json`). For the Compact, the brief's mouth maximum is
   345.0 mm and the owner's outer-shell limit is 355.6 mm; `0bd4e9795ca3` is 347.5 mm wide, so
   measure the actual outer shell. If the outer shell exceeds the owner's 355.6 mm limit, do not
   call the unit the Compact package. For the Home, the stored library cabinet is 420 mm wide but
   the horn is 465.8 mm wide; the intended cabinet drawing is still open, so a 420 mm library
   cabinet is not automatically the product baffle.
4. **Mount the compression driver** with the intended gasket and fasteners. Do not add a throat
   adapter that is not in the CAD; if one is unavoidable, measure it and label the result "with
   adapter".
5. **Decide the cabinet state.** Three valid cases:
   - **Intended cabinet exists:** mount the horn in the intended baffle and the woofer in the
     intended box. This is the only case that can be compared to an installed prediction, and only
     if the cabinet, woofer, port and horn position match the stored case.
   - **No cabinet yet:** measure the horn free-standing on a stand. This compares only to the
     standalone horn `metrics.json` / `response.npz`; it is not a speaker measurement and Phase 5
     is not run.
   - **Temporary baffle or mock-up:** a flat baffle at least as large as the mouth, with the mouth
     cut-out, is a legitimate early check, but it is a **mock-up**, not the product cabinet. Record
     the baffle size, edge treatment and horn overhang; do not compare it to the stored installed
     case as if it were the product.
6. **Woofer and port.** If Phase 5 will run, record the woofer model, the box net volume, port
   dimensions, stuffing and driver position. The campaign's library box is 420 x 620 x 420 mm
   (`speaker_solve.py`, `BOXES["12in"]`; base `_BOX`), and the S5 narrow variants are 372 mm
   (`12in_narrow`) and 345 mm (`10in_narrow`) wide (`speaker/S5_cabinet_width_variants.md`). These
   are model boxes, not a final cabinet drawing. A different box changes the low-frequency load and
   the baffle step; label it.
7. **Warm up and safety.** Warm the electronics, check for rattles and leaks, use hearing
   protection, and set a limiter or fuse for the compression driver. Record the amplifier and any
   limiter. This plan does not set an SPL limit; use a level with adequate signal-to-noise and no
   audible strain, and record it.

**Proves:** the measured object is the intended build, with its serials and deviations recorded.
**Cannot prove:** that it sounds or measures like the model; a print or a driver can differ from
the CAD and the ideal source.

## 3. Phase 1 - room, geometry, instrumentation and gate

### 3.1 Free-field or ground plane: choose and say why

Use **free-field gated** as the primary measurement. The product is a free-standing home
loudspeaker, and the stored installed BEM is an exterior free-field solve at 10 m
(`system_runs/.../case.json`, `distance_m: 10.0`; `fields.npz` balloon). A ground-plane measurement
imposes a half-space boundary the product does not have and changes the vertical polars; it is a
different acoustic object.

Use a **ground-plane** measurement only as a separate low-frequency check if the room gate cannot
reach 300 Hz. Put the cabinet on a hard floor, put the microphone on the floor (or very near it),
measure the half-space response, and label every such file `ground_plane_half_space`. Do not mix
ground-plane and free-field curves in one polar or one DI calculation.

### 3.2 Room and treatment

Use the largest quiet room available. Put the prototype at least 1 m from walls, ceiling and large
objects; remove or move symmetric clutter; put absorption behind the microphone and on the floor
between the speaker and microphone if available. Do not apply room EQ. Record the room, the
speaker-to-wall distances, the microphone position and the treatment. A "quiet room" is not an
anechoic chamber; the gate and the low-frequency limit are part of the result.

### 3.3 Distance and height

- Set the microphone **1.0 m** from the horn mouth centre on the intended listening axis
  (horizontal 0 deg, vertical 0 deg). Measure with a laser or a taut string; record the actual
  distance.
- Set the mouth centre at the intended listening height. A normal seated ear height is about
  1.0-1.2 m; the exact value is the owner's placement choice, not an acoustic target. Record it.
- For the Home horn (465.8 mm wide), 1 m is about 2.1 mouth widths. This is a practical bench
  distance, not a far-field guarantee; at 300 Hz the wavelength is about 1.14 m, so the mouth is
  not small compared with the wavelength. Repeat the on-axis sweep at 2.0 m if the room allows; if
  the two distances disagree materially, report both and do not call the 1 m result far-field.
- For the Compact horn (347.5 mm wide), the same 1 m distance applies; the same distance caveat is
  smaller but not absent.

### 3.4 Rotation axis

Rotate the prototype about the **horn mouth centre**, not about the cabinet centre and not about
the woofer. The stored cut convention is the mouth-centre frame: `case.json` has
`frame_origin_m` and `horn_translation_m`, and the score's `driver_spacing_mm` note says the horn
mouth centre is `horn_translation (x, y)` with the mouth plane at `z=0`
(`speaker_score.py`, `_driver_spacing_mm`). A rotation axis offset from the mouth centre changes the
microphone distance with angle; either put the mouth centre on the axis or measure the runout and
correct/report it.

For a horizontal cut, rotate about the vertical axis through the mouth centre. For a vertical cut,
rotate about the horizontal axis through the mouth centre. If the jig cannot do both, use a
turntable for H and a tilting bracket for V, and record the geometry.

### 3.5 Gate and lowest usable frequency

Measure the impulse response first. Find the first reflection (the first arrival after the direct
sound that is not the direct path) and set the gate to end before it. Record:

- the gate length in ms,
- the first-reflection delay and path difference,
- the resulting lowest usable frequency `f_low = 1 / T_gate` (report the number; do not treat it
  as a standard's limit),
- whether the gate is the same for every angle and every repeat.

If the gate cannot reach 300 Hz, say so. Do not present a 300 Hz curve as free-field when the gate
ends above it. Use the impedance sweep (Phase 2) for the loading question and, if needed, a
separate ground-plane measurement for the low-frequency trend. The measurement cannot prove
directivity below the gate.

### 3.6 Temperature and humidity

Record dry-bulb temperature and relative humidity at the microphone at the start and end of the
session. For the record, the speed of sound is about `c = 331.3 + 0.606 T` m/s; a 1 m path changes
by about 0.03 ms over a 5 degC change, which is a few degrees of phase at 900 Hz. Measure the
`fc` alignment at the temperature you will use, and repeat the alignment if the room changes
materially during the session. Record the change; do not silently temperature-correct the data.

### 3.7 Chain, calibration and phase reference

- Use one microphone and one interface channel for every acoustic measurement. Record the
  microphone model, serial, calibration file and calibration date (or "none").
- Use a loopback channel or a two-channel measurement to establish the interface/microphone
  latency. Record the loopback delay. If the two driver paths use different amplifiers or DSP
  channels, measure each channel's latency and correct it before computing a phase difference.
- Without a microphone calibrator, the microphone dB is relative, not absolute SPL. With a
  calibrator, the microphone SPL is absolute, but the speaker's sensitivity still needs the
  terminal voltage and the distance; the stored curves are per unit acceleration at 10 m, so even a
  calibrated 1 m SPL is not the same quantity. Record which case applies.
- Use the same drive level for the horn and woofer when comparing phase; if the compression driver
  is much more sensitive, attenuate it in the DSP/amplifier and record the gain. Do not change the
  level between the two paths without recording it.

### 3.8 Drive level and a gross-linearity check

Choose a level with good signal-to-noise and no audible strain. Record the RMS voltage at the
driver terminals (or the DSP output) and the microphone SPL (relative or absolute, as above).
Repeat the on-axis sweep once at about 10 dB lower and record the difference. This is a **gross
linearity check**, not a thermal-compression test; a short sweep cannot establish power
compression.

### 3.9 File setup

Create one directory per candidate (layout in Phase 7). Write `session.json` before the first
measurement. Never overwrite a raw file; write derived curves and smoothed versions to separate
files with the smoothing and gate in the name.

**Proves:** the geometry, chain, gate and temperature are known and recorded; the session is
repeatable enough to start. **Cannot prove:** anechoic conditions, absolute sensitivity, or
free-field directivity at 300 Hz.

## 4. Phase 2 - impedance and loading

### 4.1 Horn/driver terminal impedance

Measure the compression driver's **terminal** impedance on the horn, driver mounted, no crossover,
from 20 Hz to 20 kHz (or the widest band the rig supports). Use a DATS/Woofer Tester or a
resistor-and-interface rig; record the method. Save frequency, `|Z|`, `Re(Z)`, `Im(Z)` and phase.
This is an electrical terminal measurement; it is not the BEM `z_throat`.

Measure the same driver on a plain test horn or free air only if you want a loading comparison;
record which. A comparison of free-air vs horn-loaded terminal impedance can show the horn's
loading in the driver's impedance curve, but it is still not a direct `z_throat` measurement.

### 4.2 Woofer impedance

If Phase 5 will run, measure the woofer free-air and in the intended box (or mock-up). Record
frequency, `|Z|`, `Re`, `Im`, phase, the box, the port and the temperature. The campaign's woofer
model is an idealised piston/box (`speaker_solve.py`, `BOXES`; `system_runs` cases); a real
woofer's `Fs`, `Q` and impedance are not in the stored prediction. Do not compare the measured
woofer impedance to a stored curve as if it were the model; use it to document the actual build.

### 4.3 What to compare with the predicted `z_throat` / load deficit

The campaign's `home_w1_v1` load deficit is defined over **900-5600 Hz** as
`d = max(0, 0.5 - Re z_throat)` and `LOAD = (0.6*rms(d) + 0.4*max(d)) / 0.15`
(`hornlab_search/search/home_fitness.py`, `load_deficit`). The score reports the same load band in
`diagnostics.loading.load_band_hz`, plus `re_z_07fc` and `fit_min_re_z`. The stored standalone
`metrics.json` has `z_throat_real`; the complex `z_throat` is in `response.npz`.

Stored standalone values for the candidates (24-point grid, 250-8000 Hz; source:
`runs/.../designs/<hash>/metrics.json` and `response.npz`):

| candidate | `z_throat_real` minimum in 900-5600 Hz | at | campaign load deficit | note |
|---|---:|---:|---:|---|
| Home `e914a2d42736` | 0.8755 | 900 Hz | 0.0 | well above the 0.5 threshold on the standalone grid |
| Compact `0bd4e9795ca3` | 0.6213 | 900 Hz | 0.0 | above 0.5, closest at 900 Hz |
| Compact alternate `11f1bdb1a69f` | 0.6092 | 900 Hz | 0.0 | above 0.5, closest at 900 Hz |
| Compact `284dd1a741e9` (not the selected candidate) | 0.5231 | 900 Hz | 0.0 | only 0.023 above the threshold; shows how close the compact branch is |

These are **standalone BEM predictions**, not measured terminal impedance and not installed
predictions. The installed case's `diagnostics.loading` has `re_z_07fc_standalone` and
`re_z_07fc_installed`; no such installed case exists for either finalist. Do not claim the
installed load from the standalone number.

How to compare honestly:

1. Plot the measured terminal `|Z|` and phase, and mark the 900 Hz and 5600 Hz band edges.
2. Plot the stored `z_throat_real` (real part) on its own normalised axis; do not convert ohms to
   the model's units. The BEM `z_throat` is an acoustic throat impedance (real part used by the
   fitness); the terminal impedance includes the driver's `Re`, inductance and motional impedance.
   There is no driver electrical model in this campaign, so an absolute equality is not available.
3. Compare **feature frequencies and relative shape**: the frequency of the terminal-impedance
   minimum/maximum, the width of the loaded region, and whether the 900-5600 Hz band shows the same
   trend. Record a qualitative match/mismatch; do not invent a correlation or a new metric.
4. If the measured impedance has a strong resonance or a notch that the model does not, record it.
   It is a build/driver fact, not a score change.
5. Do not equate loading onset with the crossover, `f0`, or coverage onset. The route
   `system_crossover_phase_centre` and `hornlab-acoustic-integrity` both forbid that equivalence.

**Proves:** the driver is electrically healthy, the horn is loading it, and the measured feature
frequencies can be compared with the predicted trend. **Cannot prove:** that the BEM `z_throat` is
correct, absolute acoustic loading, power handling, or thermal compression.

## 5. Phase 3 - on-axis response and the `fc` phase alignment

### 5.1 Measure each path separately, without the crossover

With the crossover bypassed (or with the other driver muted at the amplifier), measure:

- horn path: compression driver on the horn, on-axis at 1.0 m, 20 Hz-20 kHz log sweep;
- woofer path: woofer in the intended box/mock-up, on-axis at the same microphone position,
  same sweep.

Use the same microphone, channel, distance, gate and drive level for both. Save the complex
response (magnitude and phase) and coherence; do not save only the smoothed magnitude. Keep the raw
impulse response or the raw complex transfer function so the phase can be recomputed.

### 5.2 The exact `fc` alignment that S2 uses

The score's v2 rule is in `hornlab_search/system/speaker_score.py` (header, "Delay rule"; function
`phase_delay_tau`): there is no free delay; the horn delay is the on-axis in-phase cycle at `fc`
nearest the group-delay difference fitted over 600-1600 Hz. Reproduce it on the bench in this
order:

1. Let `H(f)` and `W(f)` be the complex on-axis pressures of the horn and woofer measured
   separately at the same microphone position and distance, through the same chain. Correct the
   common loopback/interface latency; if the two paths use different channels, correct each
   channel's latency first.
2. Compute `phi(f) = unwrap(arg(W(f)) - arg(H(f)))` on the measured frequency grid inside
   **600-1600 Hz**. `phi` is the woofers-minus-horn phase; when the woofer is later than the horn,
   `phi` falls with frequency (a negative slope). The next step turns that slope into a positive
   horn delay.
3. Fit `phi(f)` with a least-squares line in frequency. The fitted group-delay difference is
   `tau_fit = -slope / (2*pi)` seconds. Positive `tau_fit` means the woofer is later, so the horn
   must be delayed.
4. At the chosen `fc` (start at 900 Hz), evaluate `phi(fc)`. If the sweep has no sample exactly at
   `fc`, interpolate the measured phase and record the interpolation; the score uses the nearest
   installed sample and records `phase_sample_hz`.
5. The on-axis in-phase candidates are `tau_n = n/fc - phi(fc)/(2*pi*fc)` for integer `n` (the
   `1/fc` cycle ambiguity). Choose the `n` whose `tau_n` is nearest `tau_fit`; that is the score's
   rule.
6. Apply `tau_n` to the **horn** channel (positive = horn later; the system contract's
   `DspPoint.relative_delay_ms` is defined as the horn delay relative to the woofer,
   `hornlab_search/system/contracts.py`). If your DSP only exposes a woofer delay, do not invent a
   negative delay: add a common delay to both channels and set the horn's relative delay, or use a
   horn-channel delay. Record `fc`, `phi(fc)`, `tau_fit`, `n`, `tau_n`, the fit band,
   `phase_sample_hz` and the DSP delay setting.
7. Verify with the crossover engaged: at `fc`, the two paths' phase traces should coincide modulo
   360 deg, and the summed on-axis response should not be a deep null. If it is a null, check the
   polarity, the channel latency, the driver wiring and the delay sign; do not "fix" it by moving
   the microphone or by EQ before the cause is known.
8. **Keep this delay fixed for every other measurement.** Do not re-optimise the delay on each
   polar or each repeat. If you change `fc` or the slope, recompute the alignment from the raw
   responses for the new `fc`; do not carry a delay from another `fc`.

What this is not: it is not a "phase centre" coordinate, and it is not the free-delay diagnostic.
The score's `best_free_delay` (`-2..+2 ms`, 0.05 ms) is report-only and never enters `L_spk`
(`speaker_score.py` header). You may measure it as a diagnostic, but the comparison setting is the
in-phase rule. Do not quote a phase-centre distance from the driver mounting plane; the score's
`driver_spacing_mm` is geometric and says the acoustic phase centre is not modelled
(`speaker_score.py`, `_driver_spacing_mm`).

Worked stored example, only to show the arithmetic (this is the LEAD-500 library proxy, not the
finalist): at 800 Hz the stored installed case has `phi_at_fc_rad = -2.665131`,
`tau = 0.530211 ms`, `tau_fit = 0.942500 ms`, `cycle_n = 0`; at 900 Hz it has
`phi_at_fc_rad = -3.276411`, `sample_hz = 897.97`, `tau = 0.579397 ms`, `cycle_n = 0`
(`speaker/cases_v2/EPW8__system_runs__campaign_home_2026-12-11_epw8__cases__LEAD-500__12in.json`,
`diagnostics.delay_rule`). The bench values will differ because the bench includes the real drivers
and chain; choose the cycle from the bench `tau_fit`, not from the stored `cycle_n`.

### 5.3 Polarity check at the crossover

The score's verified polarity rule is: **LR2 uses woofer polarity -1; LR4 and LR8 use +1**
(`speaker_score.py`, `WOOFER_POLARITY`). For the starting 900 Hz LR2:

1. Set the DSP to LR2 at 900 Hz, delay from 5.2, woofer polarity inverted (-1).
2. Measure each path with the crossover engaged (horn high-pass only, woofer low-pass only), then
   the sum. The unused driver must be muted at the amplifier, not merely turned down.
3. Overlay the two path phases at `fc`; they should align. Then check the sum at `fc`; it should be
   a proper LR2 sum, not a cancellation.
4. Reverse the woofer polarity and repeat the sum. Record the reversed result. Restore the correct
   polarity. The correct polarity is the one that sums; do not choose it by ear alone, and record
   both files.
5. If a null remains with the correct polarity, return to 5.2: the delay, the channel latency or
   the driver wiring is wrong. Do not move to EQ yet.

### 5.4 Record the on-axis response

Save the raw on-axis curve for the horn, woofer and sum at the same microphone position. Report
300 Hz-10 kHz; measure 20 Hz-20 kHz. Use 1/24 octave or finer for the reported curve; keep the raw
unsmoothed data. If you display a smoothed curve, record the smoothing fraction and window.

Comparison with the stored standalone `metrics.json`: the stored `on_axis_db` is a 24-point
relative curve (250-8000 Hz) for the ideal source; the bench curve is a real driver at 1 m. Remove
one constant offset (for example, set each curve to 0 dB at 900 Hz) and compare **shape and feature
frequencies**, not absolute level. State that the comparison is descriptive; it does not validate
the BEM or produce an `L_spk`.

**Proves:** the physical delay and polarity at `fc` for this unit; the on-axis shape of the built
prototype; whether the driver/horn assembly is grossly as designed. **Cannot prove:** that the S2
model delay is correct for this unit, `L_spk`, absolute sensitivity, or the driver's
power/compression behaviour.

## 6. Phase 4 - polar cuts and cut-derived DI

### 6.1 Angles and grid

Measure horizontal and vertical cuts over -90 to +90 deg. Use **2.5 deg** steps where the jig
allows; **5 deg** is the minimum. The stored cut grid is 73 points at 2.5 deg
(`response.npz`, `h_angles_deg` / `v_angles_deg`; `fields.npz`, `angles_deg`), and the installed
beamwidth kernel uses a 73-angle cut (`speaker_score.py`, `installed_beamwidth.kernel`). A 5 deg
grid still hits the score's required angles (multiples of 5 or 10) but loses the 2.5 deg
resolution; record which grid you used.

The cuts must include at least:

- horizontal: 0, +/-10, +/-20, +/-30, +/-40, +/-50, +/-60, +/-70, +/-80, +/-90 deg (the score's
  listening window, front, side and early-reflection front/side use these);
- vertical: 0, +/-10, +/-20, +/-25, +/-30, +/-40, +/-50, +/-60 deg (the score's listening window,
  floor/ceiling early reflections and SYS-18's -40/-10/+10/+40);
- if the cut is only 5 deg, the 2.5 deg positions are not available; do not fabricate them.

The score's rear early-reflection group uses |H| 90-180 deg from the 3-D balloon
(`speaker_score.py`, `curves_from_total`, `rear`). A two-cut bench measurement does not have the
rear hemisphere; do not compute the score's early reflections or sound power from H/V cuts alone.

### 6.2 Measurement

Keep the microphone fixed; rotate the prototype about the mouth centre (Phase 1). Measure one
frequency sweep per angle at the same drive level and gate. Save a long table with at least
`angle_deg, freq_hz, spl_db`; keep the raw complex data if the software provides it. Record the
rotation direction and the sign convention (the stored convention is ascending -90..+90 deg;
+angle = +X on horizontal, +Y on vertical, `case.json`, `solver_meta.angle_convention`).

### 6.3 Beamwidth and one-angle report

Compute the -6 dB beamwidth per plane and frequency using the repository's canonical kernel
(`hornlab_search/metrics/polar.py::beamwidth_deg`, first connected -6 dB width) or the installed
case's kernel (first/outermost -6 dB, 73-angle cut). State which kernel and smoothing you used. If
a plane has no -6 dB crossing in the measured range, record it as **censored**; do not invent a
finite width. Report the beamwidth versus frequency and the mean/RMS about the horn's own angle;
this is the descriptive form of the owner's "one constant angle" rule. A bench W1 computed this way
is a bench estimate, not the stored W1 (the stored W1 uses the model's 73-angle cuts and the
`HOME_POLICY_V1` windows H 900-8000 / V 1600-8000).

### 6.4 DI from cuts - and the warning

If you need a DI number from the cuts, use the repository's sanctioned cut estimate
(`hornlab_search/metrics/di.py::di_from_cuts`):

```
Omega = 4 * arcsin( sin(bw_h/2) * sin(bw_v/2) )
DI    = 10 * log10( 4*pi / Omega )
```

with the -6 dB widths `bw_h`, `bw_v` in degrees (saturated widths are clamped as the function
documents). This assumes a **separable rectangular pattern**; it is wrong for lobed or
diagonal-misbehaving patterns, and it is only an estimate. Label it `cuts_estimate`. In the
repository's vocabulary, `MetricSet.di_source` must be `"cuts_estimate"` when this is used, and no
checkpoint passes on `cuts_estimate`.

The stored `metrics.json` for the candidates says `di_source: "balloon"` and the stored `di_db` is
a 3-D balloon DI (Home `di_mean_db` 11.017; Compact `0bd4e9795ca3` 10.435). The speaker score's
sound power is a 3-D balloon integral with `sin(theta)` weights, not a two-cut estimate
(`speaker_score.py` header, "Curves"). A cut-derived DI is **not** a balloon DI: do not compare it
numerically to `metrics.json di_db`, do not write it as `di_source: balloon`, and do not use it to
claim the score's sound power or early-reflection terms. Report the measured cut levels and
beamwidths; if you also report a cut-DI, put it in a separate column with the assumption stated.

**Proves:** the horizontal/vertical directivity and one-angle behaviour of the built unit in the
measured planes; whether the beam holds its angle or wobbles. **Cannot prove:** full-sphere DI,
rear/side energy, diagonal behaviour, the balloon sound power, or the score's DI.

## 7. Phase 5 - crossover, polarity, summed response and SYS-18

Phase 5 requires the intended cabinet/woofer (or a clearly labelled mock-up). If only the horn is
built, skip Phase 5 and say so in the report; do not measure a "crossover" with no woofer.

### 7.1 Starting settings

- Crossover: **900 Hz LR2** (both briefs target XO 900; `target.f0_hz: 900.0` in the Home and
  Compact briefs). The S2 score's `fc` set is 800-1200 Hz; 900 is the starting point, not a claim
  that 900 is the acoustic optimum for this unit.
- Delay: the value from Phase 3, fixed. Do not re-optimise per measurement.
- Polarity: woofer -1 for LR2; +1 for LR4/LR8 (`speaker_score.py`, `WOOFER_POLARITY`).
- Gains: after each driver is normalised to its own on-axis magnitude at `fc`, the relative gain is
  0 dB for each path; if you use a different gain, record it. Do not compare the two drivers'
  absolute sensitivities.
- EQ: none for the first raw measurement. The score's `L_spk` applies one common EQ after the
  crossover; the raw null must be measured before that EQ. Record the EQ separately when you add it.

### 7.2 Measure each path, then the sum

1. Horn path only (high-pass engaged, woofer muted): on-axis and the vertical angles needed for
   SYS-18.
2. Woofer path only (low-pass engaged, horn muted): the same angles.
3. Summed system: both paths driven, same microphone position, same level, no EQ.
4. Save raw and, separately, any smoothed display curve. Do not let smoothing hide a narrow null.

### 7.3 Phase/polarity proof

Repeat the polarity check of 5.3 on the built system: correct polarity sums at `fc`; reversed
polarity cancels. Save both sums. A single on-axis sweep is not enough; check the vertical angles
where the crossover lobing lives.

### 7.4 SYS-18 pre-EQ null scan

The campaign's SYS-18 detector is a **magnitude-only** report over the crossover band
`fc * 2**(+/-0.5)` octave, using the on-axis response and four vertical directions:
`v_m40` (-40 deg), `v_m10` (-10 deg), `v_p10` (+10 deg), `v_p40` (+40 deg)
(`speaker_score.py`, `_installed_system_facts`; `hornlab_search/system/score.py`,
`flag_off_axis_cancellation`). Its definitions:

- `drop_db` for a direction = that direction's crossover-band minimum below the on-axis band mean,
  clamped at 0 dB;
- `FAIL` if the on-axis band ripple is <= 3 dB and any direction's drop is > 6 dB;
- `SCREEN_ONLY` if there are fewer than 5 stored samples in the band, or the on-axis ripple is
  > 3 dB; `SCREEN_ONLY` proves neither presence nor absence and is never a pass;
- `PASS` only if the on-axis is smooth and no direction drops more than 6 dB;
- `proves_absence: false` is recorded because the detector is magnitude-only and a sparse window
  cannot exclude a narrow null.

These 6 dB / 3 dB / 5-sample values are the **existing reporting convention**, not a new bench
acceptance limit. The campaign's stored result at the v2 selected points is **42 FAIL / 7
SCREEN_ONLY / 0 PASS of 49 independent cases** (EPW6 17/5, EPW8 25/2; the repeat is excluded)
(`science/S2_REVIEW.md` section 3; `speaker/S2_readout_v2.md`). The v1 readout is superseded; do not
reuse its counts or its selected points. A measured null is therefore expected, not surprising. The
recorded SYS-18 residual is that `render_report` counts `SCREEN_ONLY` as winner-eligible
(`speaker/S2_readout.md`); this plan does not use SYS-18 as a winner gate and does not treat
`SCREEN_ONLY` as a pass.

For a single prototype, record the **count of FAIL directions and SCREEN_ONLY directions at each
position** in the SYS-18 table. That is the prototype's local null count; it is not the campaign's
49-case count and must not be compared to 42/7 as if they were the same statistic.

How to run the bench version:

1. Measure the summed system with **no EQ** on-axis and at V -40, -10, +10, +40 deg, with at least
   1/24-octave resolution (finer around `fc` is better). Keep the raw data; do not smooth before
   the detector.
2. Compute the band `fc * 2**(-0.5)` to `fc * 2**(+0.5)`, the on-axis band mean and ripple, and each
   direction's band minimum. Record the drop, the direction, the band, the on-axis ripple and a
   status using the definitions above. Save the table and the numbers.
3. Repeat at a second distance (2.0 m if possible) and/or after moving the speaker a small amount.
   A null that moves with the room is a room/measurement artefact; a null that stays with the
   speaker at both positions is a candidate speaker/crossover null. Do not claim which without the
   repeat.
4. If a null is present, diagnose in this order: polarity, delay/cycle, driver wiring, crossover
   slope, then EQ. Record each change and remeasure. A common EQ that flattens the on-axis curve
   does not by itself prove the off-axis null is gone; remeasure the off-axis after EQ. `L_spk`
   alone must never promote a speaker (`speaker_score.py` header; `science/S2_REVIEW.md` section
   3). Do not accept a null silently and do not mask it in the report.

### 7.5 What a pre-EQ crossover null means

A pre-EQ null means a deep magnitude null in that direction and band before EQ. It is consistent
with the two paths cancelling, but the detector is magnitude-only: it does not prove whether the
cause is phase, polarity, driver directivity, a cabinet/baffle reflection, or the room. It is a
phenomenon to locate and explain, not a number to hide. The campaign's own evidence says a null may
only be ruled out in the same case, mesh, observation and source basis with stored points either
side (`docs/knowledge/claims/KH-038_crossover_raw_vs_masked_and_same_case_null.md`;
`docs/knowledge/research_routes.yaml`,
`system_crossover_phase_centre`), and a different case or position cannot prove this one is clean.
A raw null is primary; a masked or EQ-smoothed value is a diagnostic (`KH-038`;
`hornlab-system-integration` section 4).

**Proves:** the built crossover sums with the intended polarity/delay; the raw on-axis and vertical
behaviour around `fc`; where the first nulls are. **Cannot prove:** the model's `L_spk` or SYS-18
count, that the null is only a crossover effect (the room is still in the measurement), or that EQ
fixes an off-axis null.

## 8. Phase 6 - repeatability

1. **Two repeats of the on-axis sweep.** Re-measure the full on-axis sweep twice, preferably after
   removing and replacing the microphone and/or the speaker, so the repeat includes setup
   variation. Save both raw files.
2. **One repeat of a single polar cut.** Choose one cut (for example H 0 deg or V +10 deg), rotate
   the speaker away and back, and re-measure. Save it.
3. **Report the differences; do not set a tolerance in advance.** No repeatability tolerance can be
   quoted until the first two repeats exist. The campaign's 0.11 deg Home "smallest meaningful
   wobble change" is a search/model noise floor, not a bench measurement tolerance
   (plan section 3.4); the Compact value is not measured. Do not reuse 0.11 deg as a bench
   acceptance number.
4. If the repeats disagree, first check the gate, the temperature, the microphone position, the
   rotation runout and the drive level. Record the cause. A repeat that disagrees is information,
   not a failure to hide.

**Proves:** the repeatability of this bench and this session. **Cannot prove:** unit-to-unit
variation, production tolerances, or long-term stability.

## 9. Phase 7 - compare with stored predictions and hand back

### 9.1 File layout

Use one root per session, for example `measurements/rev6_first_prototype/` (the owner chooses the
root; the repository layout is not required). Never overwrite a raw file.

```
rev6_first_prototype/
  session.json                      # global room, chain, date, operator
  home_e914a2d42736/
    candidate.json                  # design, brief, print, driver serials, dimensions
    geometry.csv                    # measured mouth/throat/baffle/cabinet, distances
    photos/
    impedance/
      horn_terminal.csv             # freq_hz, z_abs_ohm, z_re_ohm, z_im_ohm, z_phase_deg
      woofer_freeair.csv
      woofer_inbox.csv
    on_axis/
      horn_raw.csv                  # freq_hz, spl_db, phase_deg, coherence
      woofer_raw.csv
      summed_raw.csv
      horn_raw_repeat1.csv
      horn_raw_repeat2.csv
    polar/
      h_angles.csv                  # angle_deg, freq_hz, spl_db (long format)
      v_angles.csv
      h_000_repeat.csv
    crossover/
      hp_only.csv
      lp_only.csv
      summed_raw.csv
      summed_reverse_polarity.csv
      sys18.csv                     # direction, freq_hz, spl_db, drop_db, status
    comparison.json
  compact_0bd4e9795ca3/
    ... same structure ...
```

### 9.2 `session.json` metadata

At minimum:

- `schema`: a local string such as `rev6-first-prototype-measurement-v1`;
- `date_utc`, `operator`, `candidate_role`, `design_hash`, `run_path`, `brief_content_hash`;
- room description, dimensions, speaker-to-wall distances, treatment;
- `temperature_C`, `humidity_pct`, `pressure_kpa` (or null), measured at start and end;
- `mic_model`, `mic_serial`, `cal_file`, `cal_date`, `interface`, `interface_serial`,
  `loopback_delay_ms`;
- `mic_distance_m` (actual), `mic_height_m`, `rotation_axis` (mouth centre), `rotation_runout_mm`;
- `gate_ms`, `first_reflection_ms`, `lowest_usable_hz`, `smoothing_fraction`;
- `drive_signal`, `drive_level_v_rms`, `drive_level_db_spl` (relative or absolute as applicable),
  `repeat_level_delta_db`;
- `dsp_model`, `dsp_preset`, `amp_model`, `amp_serial`;
- `crossover_fc_hz`, `crossover_slope`, `polarity_woofer`, `delay_ms`, `delay_rule`,
  `phase_sample_hz`, `tau_fit_ms`, `cycle_n`;
- `notes` (leaks, adapter, baffle, overhang, anything that changes the object).

### 9.3 CSV columns

- on-axis: `freq_hz, spl_db, phase_deg, coherence` (add `harmonic2_db`, `harmonic3_db` only if the
  software provides them; they are not required for this plan);
- polar: `angle_deg, freq_hz, spl_db` in long format, one row per angle/frequency;
- impedance: `freq_hz, z_abs_ohm, z_re_ohm, z_im_ohm, z_phase_deg`;
- SYS-18: `direction, fc_hz, band_lo_hz, band_hi_hz, freq_hz, spl_db, drop_db, status`;
- repeats: same columns as the original, with the repeat number in the filename.

### 9.4 `comparison.json` - the exact fields to compare with stored predictions

Record these stored fields for the candidate, and the bench counterpart. If an installed case does
not exist, write `"installed_case": null` and say why; do not fill it with a proxy case.

| stored field | where it lives | bench counterpart |
|---|---|---|
| `design_hash`, `case`/`cohort`, `score_id` | S2 case JSON; run `design.json` | candidate hash and role |
| `choice.xo_hz`, `choice.crossover_type`, `choice.polarity_woofer`, `choice.relative_delay_ms`, `choice.delay_rule`, `choice.phase_sample_hz`, `choice.tau_cycle_n`, `choice.tau_fit_ms` | S2 case JSON `choice`; score diagnostics `delay_rule` | DSP settings and the Phase 3 record. The score stores the slope as `crossover_type` (LR2/LR4/LR8), not as a dB/octave number. |
| `l_spk`, `terms.nbd_on`, `terms.nbd_pir`, `terms.r_pir`, `terms.eq_gain_db`, `terms.l_spk_installed_only`, `terms.n_bands` | S2 case JSON `terms` | not computable from cuts; record the raw curves and state that `L_spk` is not reproduced |
| `curves.on_axis`, `curves.listening_window`, `curves.early_reflections`, `curves.sound_power`, `curves.in_room` | S2 case JSON `curves` | measured on-axis and cut table; early reflections/sound power need rear/balloon data not measured here |
| `diagnostics.crossover_dips.status`, `worst_drop_db`, `worst_direction`, `on_axis_ripple_db`, `dips`, `proves_absence` | S2 case JSON `diagnostics.crossover_dips` | Phase 5 SYS-18 table; status per the existing detector, plus the second-distance repeat |
| `diagnostics.loading.fit_min_re_z`, `re_z_07fc`, `re_z_07fc_standalone`, `re_z_07fc_installed`, `load_band_hz` | S2 case JSON `diagnostics.loading`; standalone `metrics.json z_throat_real` | Phase 2 terminal impedance feature table; do not equate to the BEM value |
| `diagnostics.f_fitness`, `diagnostics.w1.*`, `diagnostics.size`, `diagnostics.driver_spacing_mm` | S2 case JSON `diagnostics`; `FINALIST_REVIEW.md` | horn-side record; do not recompute `F` from the bench |
| `signature.fields_mtime_ns`, `signature.fields_size`, `signature.score_id`, `signature.module_sha` | S2 case JSON `signature` | record the stored file identity if comparing; the bench file has its own trace ID |
| installed `mesh.sha256`, `distance_m`, `frame_origin_m`, `horn_translation_m`, `cone_center_m`; `diagnostics.installed_epw` | `system_runs/.../case.json` for the first five; S2 case JSON `diagnostics.installed_epw` | measured geometry and mic distance; installed case null for the finalists |

For the finalists, the only stored fields that exist are the standalone `metrics.json` /
`response.npz` (24 frequencies, 73 angles, `z_throat`, `on_axis_db`, `di_db`, `di_source:
"balloon"`). Record those with their file paths and hashes. Do not write an `L_spk`, an installed
`fc`, or a SYS-18 count for a candidate that has no installed case.

### 9.5 One-page summary per candidate

Write a short `README.md` with:

- what was built, with serials and any deviation from the CAD;
- the measurement conditions (room, distance, gate, temperature, level);
- what was measured (impedance, on-axis, polars, crossover);
- what the measurement **proves** and what it **cannot prove** (use the phase tables above);
- the comparison with the stored standalone `metrics.json`, explicitly labelled descriptive;
- the installed-case status (`not available in the checkout` for both finalists until Queue 2
  produces one);
- any null, repeat difference or anomaly, stated plainly.

**Proves:** what was measured, under which conditions, and how it compares descriptively with the
stored standalone prediction. **Cannot prove:** that the model is validated, that the unit is a
speaker-level winner, or that another unit, room or build will repeat it.

## 10. What the measurement cannot establish

- **Absolute sensitivity without calibration.** Without a microphone calibrator, the microphone
  dB is relative. Even with a calibrator, a 1 m SPL is not the stored 10 m per-unit-acceleration
  curve, and the speaker's sensitivity needs the terminal voltage and distance. Do not quote an
  absolute sensitivity from an uncalibrated bench.
- **Directivity below the gating limit.** The gate sets the lowest usable frequency; below it the
  measurement is room-dominated. A ground-plane half-space measurement is a different object. Do
  not claim free-field directivity at 300 Hz from a short gate.
- **Thermal compression.** A short sweep at two levels checks gross linearity only. This plan does
  not establish power compression, long-term thermal behaviour, maximum SPL, or driver protection.
- **Anything about the production unit.** One prototype, one driver pair, one room, one build. No
  unit-to-unit variation, production tolerance, reliability, lifetime or safety claim.
- **The score's `L_spk` or the campaign's SYS-18 count.** `L_spk` needs the stored installed
  complex fields, a 3-D balloon, the common EQ and the model's driver normalisation; the bench
  cannot reproduce it. SYS-18 is a magnitude-only report; the bench can locate nulls, not prove
  their absence. The 42 FAIL / 7 SCREEN_ONLY / 49-case count is a property of the stored model
  cases, not of this prototype.
- **A speaker-level promotion.** The Home candidate is a horn-side finalist; the Compact candidate
  fails the <= 4.0 deg promotion gate. The F values (0.5896 and 1.4569) are horn-only
  `home_w1_v1` fitnesses, never speaker merit and never rankable against `J_v11`
  (`science/STATUS_B.md`; `build/FINALIST_REVIEW.md`).
- **A standard measurement or compliance.** The plan is not an AES56, CTA-2034 or IEC 60268
  measurement; the repository holds those standards only at metadata level and claims no normative
  text (`docs/knowledge/research_routes.yaml`, `measurement_claim_and_standards`). Beamwidth,
  smoothing and DI source are stated so the number is not mistaken for a standard's result.
- **A woofer directivity match.** The woofer-match `E_slope` is not established and WP4 is blocked
  (`docs/evidence/woofer_matched_directivity_2026-12-02/08_SENIOR_ADJUDICATION.md`). The bench can
  measure the actual vertical polars and the crossover sum, but not claim a matched-directivity
  design from them.

## Known gaps

- **No installed case for either finalist.** Queue 2 is blocked on S3, so there is no predicted
  system curve, no `L_spk`, no selected `fc`/slope/delay, and no SYS-18 count for
  `e914a2d42736` or `0bd4e9795ca3`. The stored `system_runs/` cases are proxies. The first
  prototype's system comparison therefore cannot be completed until an installed case exists.
- **The Home cabinet drawing is open at the time of this plan.** The horn is 465.8 mm wide and the
  stored library cabinet is 420 mm wide; the intended baffle/cabinet and the woofer position are
  not in the checkout. A free-standing horn measurement is valid only for the standalone horn
  prediction; a mock-up baffle is not the product cabinet.
- **The Compact package cannot be finalised from CL-1/CL-3.** The best compact candidates fail the
  <= 4.0 deg promotion gate (4.275 and 4.352 deg), and `0bd4e9795ca3` is 347.5 mm wide against the
  brief's 345 mm mouth limit. Check the printed outer shell against the owner's 355.6 mm limit
  before calling it the Compact package.
- **No measured driver data.** The campaign's compression-driver/woofer models are idealised; the
  stored `z_throat`, `on_axis_db` and `di_db` are model outputs for the brief's 18 mm / 2 deg
  source, not the actual drivers. The woofer/cabinet BOM and the final crossover starting settings
  are still open.
- **No repeatability tolerance.** The first two repeats do not exist yet. No bench tolerance can be
  quoted until they do; the 0.11 deg Home search noise floor is not a measurement tolerance.
- **No low-frequency anechoic data.** A normal room gate cannot prove 300 Hz free-field
  directivity; the impedance sweep and a separate ground-plane check are the only low-frequency
  evidence in this plan.
- **No thermal, distortion, maximum-SPL or production evidence.** One prototype and short sweeps
  cannot establish power compression, distortion limits, long-term reliability or production
  tolerances.
- **The exact score comparison is not available from the bench.** The stored `L_spk` uses a 3-D
  balloon, a common EQ, ideal crossover filters and unit-acceleration fields at 10 m; the bench
  measures a real driver in a room. The comparison in this plan is descriptive (shape, feature
  frequencies, polarity, null locations), not a score reproduction.
- **SYS-18 remains a report, not a solved gate.** The campaign's 42 FAIL / 7 SCREEN_ONLY / 0 PASS
  of 49 cases and the `render_report` `SCREEN_ONLY` eligibility residual are unchanged. A clean
  bench result at one position would not close them, and a measured null would not by itself
  invalidate the design.

Until those gaps close, the first prototype is a measurement object, not a product claim.
