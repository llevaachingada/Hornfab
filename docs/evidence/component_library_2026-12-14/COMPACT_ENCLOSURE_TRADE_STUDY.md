# Compact woofer and enclosure trade study · 14 December 2026

Deliverable 4 of the Components lane. Bounded **CPU-only** comparison of exploratory NET volumes for
active two-way mains supported by an external subwoofer near 80 Hz. Bass reflex first, sealed as the
comparable alternative, passive radiators refused.

Everything below is the production lumped model (`tools/bassbox.py`, loaded by path through
`hornlab_search/system/bass_reference.py`). No solver, mesh, measurement or room model is involved.

## 1. The existing infrasonic / deep-bass defaults were inspected and NOT reused

`tools/bassbox.py` is a **subwoofer** design tool. Its own defaults, read from the file on
2026-12-14:

| Constant | Value | What it is for |
|---|---|---|
| `HP_HZ` | 15 Hz | infrasonic LR4 high-pass inside the DSP block |
| `TARGET_40_DB` | 112 dB @ 40 Hz | subwoofer output target (1 m, half space) |
| `TARGET_BAND_DB` | 118 dB over 63–120 Hz | subwoofer output target |
| `FLAT_BAND_HZ` | 30–120 Hz, ±2 dB | subwoofer flatness target after DSP |
| `design_vented` | Vb = 0.30–1.60 × Vas, Fb 24–40 Hz, slot port 22–60 mm | smallest subwoofer box meeting those targets |
| `Q_LEAK`, `Q_PORT`, `N_END` | 7, 10, 2 | box/port losses, two radiating mouths (free-standing) |
| `PORT_AIR_MPS_MAX` | 17 m/s | C11 practitioner port-velocity limit |

**Why none of it is applied here.** An 80 Hz-crossed main does not need a 24–40 Hz alignment, a
112 dB @ 40 Hz target, a 15 Hz high-pass, or a slot port on the floor. Reusing them would silently
score every compact box as "too small / no low bass". This study therefore passes its own explicit
ranges to the same functions and reports a different band; the defaults are left untouched in
`tools/bassbox.py` for the subwoofer work they were written for.

## 2. Method (exactly what was run)

| Item | Value |
|---|---|
| Driver model | Production C8 T/S via `meh.drivers.load_cone` (published values only) |
| Box model | `bass_reference.feasible_boxes` (vented) and `bassbox.Box("sealed")` |
| NET volume bands | 8 in: **7–16 L**; 10 in: **12–25 L**; 12 in: **18–35 L** (owner brief, 2026-12-14) |
| Vented grid | 7 net volumes × 7 tunings × 5 port areas (deterministic geometric grid inside `feasible_boxes`) |
| Tuning band | **35–80 Hz**. The upper bound is below the ~80 Hz system crossover on purpose; the study does not claim port output above the crossover |
| Port | round, area 30–90 cm², end-condition model `both_flanged` (2 × 0.85·r_eq), production neck/rear-depth rules (neck ≥ 20 mm, neck ≤ internal depth − 60 mm, internal depth ≥ cone depth + 20 mm) |
| Walls | 18 mm |
| Reporting high-pass | Declared Linkwitz-Riley 4th order at **80 Hz**, applied to the linear per-volt state so magnitude, excursion, port velocity and phase stay consistent. It is a reporting view only: no crossover to the horn, no EQ and no subwoofer sum are modelled |
| External envelope (exploration screen) | 400 × 450 × 500 mm W×H×D. Candidates outside it are refused and counted; this is an exploration envelope, not a product law |
| Drive | 2.83 V rms, 1 m, half space (the box tool's own convention); per-driver limits from Xmax, P_AES and 17 m/s port velocity |
| Bands reported | analysis 60–150 Hz, flatness 80–150 Hz, integration point 80 Hz |
| DSP | **not modelled and not applied** |

Grid truncation is visible: tunings that hit the 80 Hz bound are recorded as such, and the NET
volumes 7.0 L and 8.5 L for the 8-inch driver produced no feasible vented candidate at all
(port-neck / rear-clearance rules).

## 3. Results — vented, per NET volume (best-headroom point at each volume)

`corner` is the −3 dB point relative to the 80–150 Hz mean (this study's reporting convention, not
bassbox's own 63–120 Hz `_f3_hz`). `ceiling` is the minimum small-signal maximum SPL over 60–150 Hz
and `lim` names what binds it. `xmax%` and `port v` are at 2.83 V; `GD` is group delay at 80 Hz.

### 8 inch — FaitalPRO 8PR155 (Fs 85 Hz, Xmax 3.57 mm, 200 W AES) — 45 feasible vented points

| NET L | Fb Hz | ext W×H×D mm | flatness 80–150 dB | corner Hz | ceiling dB | lim | xmax % | port v m/s | GD ms | neck mm | gross L |
|---:|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| 10.0 | 72.5 | 280×280×219 | 3.11 | 72.1 | 99.3 | port | 13.1 | 3.57 | 5.92 | 118 | 10.9 |
| 11.5 | 65.0 | 280×280×245 | 2.92 | 66.4 | 101.2 | port | 10.9 | 3.49 | 4.84 | 131 | 12.4 |
| 13.0 | 65.0 | 280×280×278 | 2.49 | 63.9 | 104.7 | port | 11.2 | 2.50 | 5.00 | 180 | 14.3 |
| 14.5 | 50.0 | 280×280×299 | 3.70 | 65.9 | 105.6 | xmax | 13.2 | 2.03 | 2.96 | 194 | 15.6 |
| 16.0 | 65.0 | 280×280×346 | 1.84 | 60.9 | 108.1 | xmax | 11.7 | 1.68 | 5.22 | 248 | 18.4 |
| sealed 10.6 | — | 280×280×223 | 6.16 | 82.6 | 97.5 | xmax | 16.2 | — | 1.76 | — | 10.6 |

### 10 inch — PRV Audio 10W650A (Fs 72 Hz, Xmax 4.5 mm, 325 W) — 109 feasible points

| NET L | Fb Hz | ext W×H×D mm | flatness | corner | ceiling | lim | xmax % | port v | GD | neck | gross |
|---:|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| 12.0 | 80.0 | 313×313×214 | 9.63 | 91.3 | 101.1 | port | 6.6 | 2.26 | 3.19 | 110 | 13.6 |
| 16.3 | 72.5 | 313×313×281 | 7.28 | 87.2 | 107.2 | port | 6.3 | 1.49 | 3.80 | 177 | 18.8 |
| 20.7 | 57.5 | 313×313×344 | 5.47 | 82.3 | 111.2 | port | 7.6 | 1.17 | 3.62 | 244 | 23.6 |
| 25.0 | 57.5 | 313×313×404 | 4.44 | 78.7 | 112.8 | port | 8.0 | 1.13 | 3.94 | 233 | 28.2 |
| sealed 17.3 | — | 313×313×277 | 6.97 | 85.9 | 105.2 | xmax | 9.5 | — | 2.25 | — | 17.3 |

### 10 inch — FaitalPRO 10PR300 (Fs 60 Hz, Xmax 4.92 mm, 300 W) — 104 feasible points

| NET L | Fb Hz | ext W×H×D mm | flatness | corner | ceiling | lim | xmax % | port v | GD | neck | gross |
|---:|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| 12.0 | 80.0 | 317×317×207 | 6.83 | 85.5 | 101.1 | port | 8.0 | 2.49 | 4.42 | 110 | 13.5 |
| 16.3 | 80.0 | 317×317×274 | 5.14 | 81.7 | 106.4 | xmax | 9.3 | 1.46 | 5.49 | 166 | 18.8 |
| 18.5 | 65.0 | 317×317×302 | 3.94 | 74.7 | 109.1 | port | 7.0 | 1.61 | 4.54 | 203 | 21.0 |
| 22.8 | 57.5 | 317×317×368 | 3.45 | 69.1 | 112.8 | port | 8.0 | 1.25 | 3.85 | 264 | 26.2 |
| 25.0 | 57.5 | 317×317×392 | 3.16 | 66.6 | 112.8 | port | 8.2 | 1.33 | 3.90 | 233 | 28.1 |
| sealed 17.3 | — | 317×317×268 | 6.12 | 82.3 | 104.4 | xmax | 11.1 | — | 1.71 | — | 17.3 |

### 10 inch — FaitalPRO 10PR320 (Fs 48 Hz, Xmax 7.37 mm, 300 W) — 104 feasible points

| NET L | Fb Hz | ext W×H×D mm | flatness | corner | ceiling | lim | xmax % | port v | GD | neck | gross |
|---:|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| 12.0 | 80.0 | 317×317×206 | 6.98 | 86.6 | 101.1 | port | 5.1 | 2.38 | 4.37 | 110 | 13.5 |
| 16.3 | 80.0 | 317×317×274 | 5.05 | 82.7 | 107.1 | port | 6.0 | 1.40 | 5.46 | 166 | 18.8 |
| 20.7 | 65.0 | 317×317×334 | 2.73 | 72.3 | 110.7 | port | 5.1 | 1.42 | 5.24 | 216 | 23.6 |
| 22.8 | 57.5 | 317×317×367 | 2.59 | 68.0 | 112.8 | port | 5.6 | 1.26 | 4.37 | 264 | 26.2 |
| 25.0 | 50.0 | 317×317×391 | 2.82 | 65.9 | 113.4 | p_aes | 6.3 | 1.17 | 3.52 | 275 | 28.0 |
| sealed 17.3 | — | 317×317×267 | 5.26 | 80.0 | 107.9 | xmax | 7.9 | — | 2.05 | — | 17.3 |

### 12 inch — FaitalPRO 12PR300 (Fs 50 Hz, Xmax 4.92 mm, 300 W) — 134 feasible points

| NET L | Fb Hz | ext W×H×D mm | flatness | corner | ceiling | lim | xmax % | port v | GD | neck | gross |
|---:|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| 18.0 | 80.0 | 371×371×220 | 9.41 | 91.1 | 105.5 | port | 5.7 | 1.65 | 3.22 | 111 | 20.7 |
| 23.7 | 65.0 | 371×371×278 | 6.31 | 85.1 | 110.7 | port | 6.2 | 1.29 | 3.73 | 177 | 27.1 |
| 29.3 | 50.0 | 371×371×329 | 4.68 | 79.8 | 113.2 | p_aes | 7.6 | 1.13 | 3.51 | 222 | 32.9 |
| 35.0 | 50.0 | 371×371×381 | 3.80 | 76.1 | 114.3 | p_aes | 8.1 | 1.08 | 3.70 | 216 | 38.8 |
| sealed 25.1 | — | 371×371×276 | 5.93 | 83.2 | 108.1 | xmax | 9.7 | — | 2.33 | — | 25.1 |

### 12 inch — FaitalPRO 12PR320 (Fs 42 Hz, Xmax 7.37 mm, 300 W) — 133 feasible points

| NET L | Fb Hz | ext W×H×D mm | flatness | corner | ceiling | lim | xmax % | port v | GD | neck | gross |
|---:|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| 18.0 | 80.0 | 372×372×219 | 9.73 | 92.0 | 105.5 | port | 3.6 | 1.57 | 3.14 | 111 | 20.7 |
| 23.7 | 65.0 | 372×372×276 | 5.98 | 85.2 | 110.7 | port | 4.3 | 1.25 | 3.93 | 177 | 27.1 |
| 29.3 | 50.0 | 372×372×327 | 3.88 | 78.5 | 113.2 | p_aes | 5.3 | 1.14 | 3.97 | 222 | 32.8 |
| 35.0 | 50.0 | 372×372×379 | 2.91 | 74.5 | 114.4 | p_aes | 5.6 | 1.09 | 4.21 | 216 | 38.8 |
| sealed 25.1 | — | 372×372×274 | 5.03 | 81.2 | 111.3 | p_aes | 6.8 | — | 2.75 | — | 25.1 |

Full rows (every tuning and area, with port velocity, boost need, low-band offset, voltage ceiling,
tuning uncertainty across end-condition variants and assumptions) are in `studies/*.json`.

## 4. What the numbers say, and what they do not

**Reading them.**

1. **Natural flatness is not a merit ranking.** No crossover and no baffle step is modelled, so a
   4–9 dB "flatness" figure mostly encodes the driver's own rising response above Fs plus the
   box/port shape. It is reported because the parent asked for response around 60–150 Hz, not
   because a flatter natural curve wins a speaker.
2. **The corner tells you whether the box can cross at 80 Hz.** With Fb at the 80 Hz grid bound, the
   −3 dB corner sits at 85–92 Hz: those small boxes cannot support an 80 Hz crossover without the
   subwoofer overlapping well above 80 Hz, or without EQ the study does not model.
3. **The port is usually the first ceiling**, not excursion: at 2.83 V the port velocity is
   1–3.6 m/s, but the 17 m/s ceiling binds at ~99–113 dB in the smallest boxes. Excursion only binds
   in the larger/lo-tuned boxes and on the sealed alternatives.
4. **Group delay is small in absolute terms** (3–6 ms at 80 Hz, spread ≤ 5 ms across 60–150 Hz).
   That is a property of these alignments; it is not an integration verdict — the crossover and the
   subwoofer's own delay still decide the sum.
5. **Every net volume costs a much larger external box.** 16 L net becomes 18.4 L gross and a
   280 × 280 × 346 mm shell at 18 mm walls; 35 L net becomes 38.8 L and 372 × 372 × 379 mm. Wall
   thickness, port tube displacement and the model's own `0.25·Sd·depth` driver estimate are already
   inside the reported gross volume; published driver displacement is unavailable for all six
   records.
6. **8 inch at 7 L is infeasible**, not merely poor: no vented candidate survived the port-neck and
   rear-clearance rules. The practical 8-inch band in this model starts at ~10 L.

**What is not established.**

- No installed/baffle/room loading, no directivity, no distortion, no compression, no thermal drift,
  no port-noise spectrum, no measurement of any kind.
- The `ceiling` column is a **small-signal lumped limit**, not a guaranteed or measured output.
- DSP is not modelled: the recursive `boost_need_db` and `low_band_offset_db` fields describe how far
  the natural curve sits from its 80–150 Hz mean. A flat programme assumes an active crossover and
  EQ with real headroom; that cost is the installed lane's to price.
- The 80 Hz tuning bound truncates the small-box optimum; a lower-crossover design (or an 80 Hz
  subwoofer crossover at all) is a system decision, not this study's.

## 4a. Displacement basis actually used (per Engineering D-ENG-02)

| Item | How it enters the reported numbers | Status |
|---|---|---|
| Port air displacement | `port_throat_area_cm2 × physical neck` (production `straight_neck_air_v1`), reported per row as `port_displacement_l` and inside gross volume | Reported |
| Driver displacement | Production model's `0.25 × Sd × mounting depth` estimate, reported per row as `driver_displacement_estimate_l` | **Estimate, not a published figure** |
| Bracing / internal structure | Not modelled | **Unresolved** |
| Horn intrusion into the cabinet | Not modelled (no horn geometry is bound to this study) | **Unresolved** |
| Wall volume | 18 mm walls are added to the internal dimensions to give external size | Declared assumption |
| Published occupied volume | Published only for FaitalPRO 8PR155 (1.06 L net air volume, in the record notes); not used, because the production model has no field for it | Unresolved for five of six records |

Net volume is therefore the model's acoustic NET volume; the gross figure adds only the port air and
the `0.25·Sd·depth` estimate. A build subtracts bracing, the horn body and any published driver
volume on top of that.

## 4b. The declared 80 Hz high-pass view (reporting only)

Every row also carries a Linkwitz-Riley 4th-order high-pass at 80 Hz applied to the linear per-volt
state, so level, excursion, port velocity and phase use one filter. The filter's magnitude at 80 Hz
is exactly −6.0206 dB and at 60 Hz −12.39 dB; the unit test pins both.

| Driver | Box | hp SPL @80 dB | Δ @80 dB | Δ @60 dB | hp xmax % | hp port v m/s | hp GD @80 ms |
|---|---|---:|---:|---:|---:|---:|---:|
| FaitalPRO 8PR155 | 16.0 L / Fb 50 | 83.0 | −6.02 | −12.38 | 8.68 | 0.53 | 8.58 |
| PRV 10W650A | 25.0 L / Fb 35 | 85.4 | −6.02 | −12.38 | 6.43 | 0.35 | 8.46 |
| FaitalPRO 10PR300 | 25.0 L / Fb 35 | 84.8 | −6.02 | −12.38 | 5.95 | 0.32 | 7.78 |
| FaitalPRO 10PR320 | 25.0 L / Fb 35 | 85.2 | −6.02 | −12.38 | 4.04 | 0.34 | 8.13 |
| FaitalPRO 12PR300 | 35.0 L / Fb 35 | 88.0 | −6.02 | −12.38 | 5.81 | 0.47 | 8.55 |
| FaitalPRO 12PR320 | 35.0 L / Fb 35 | 88.5 | −6.02 | −12.38 | 3.94 | 0.49 | 9.02 |
| sealed alternatives (mid volume) | — | 79.4–86.7 | −6.02 | −12.38 | 3.97–8.70 | — | 7.34–8.38 |

Three consequences, stated without a crossover claim:

1. The "flatness 80–150" of the high-passed view (8.5–12 dB) is **mostly the declared crossover
   rolloff**, not a defect: a 4th-order high-pass at 80 Hz is already several dB down at 100 Hz.
   Judge the passband on 100–150 Hz; that is what the row's flat-band fields show after the filter.
2. The high-pass adds **7.3–9.0 ms of group delay at 80 Hz**. That is a real integration input: the
   subwoofer side has to be delayed/advanced relative to it, and the *summed complex response* at
   the seats decides whether the handoff works (Engineering D-ENG-02 §2). This study measures
   neither the subwoofer nor the sum.
3. Excursion and port velocity fall by roughly a factor of 1.4–2 below 150 Hz compared with the
   unfiltered 2.83 V numbers, so an 80 Hz-crossed main is excursion-safer than the raw column
   suggests. It still says nothing about real output or thermal behaviour.

## 4c. Driver-mass convention conflict that affects the PRV rows

The PRV 10W650A page publishes Mms 34.04 g and Mmd 29.24 g (4.80 g apart, matching a **one-sided**
air load for Sd 415 cm²), while the frozen C7 model subtracts a **two-sided** load (9.75 g). With
the published Mmd the model mass is 38.99 g and the derived Qts is 0.53, against the published
Qts 0.46. The record is kept as published (no invented Mmd, no silent convention switch); the PRV
rows are therefore more model-sensitive than the FaitalPRO rows and are quoted as provisional.
FaitalPRO's own Mms−Mmd differences match the two-sided convention (8PR155: 3.6 g vs 3.67 g model;
10PR320: 7.3 g vs 7.43 g), so those records do not carry this caveat. Flagged to Engineering in
`REQUESTS/components_2026-12-14T2225_parameter_tables.md`.

## 5. Operating scenarios (target listening levels unresolved)

Contract-style screening arithmetic only: the ceiling is at 1 m half space, so add
`20·log10(distance)` for a rough on-axis distance allowance and subtract nothing for room gain. Do
not treat the result as a measurement.

| Scenario | Assumed peak at the seat | 1 m-equivalent ceiling needed at 2.5 m | Candidates that clear it in this study (reported per-volume best rows only) |
|---|---|---|---|
| A. Desktop / nearfield | 95 dB | ≈ 103 dB | 8PR155 ≥ 13 L; 10W650A ≥ 14.2 L; 10PR300 ≥ 14.2 L; 10PR320 ≥ 14.2 L; 12PR300/12PR320 ≥ 18 L |
| B. Small living room | 100 dB | ≈ 108 dB | 8PR155 at 16 L only; 10W650A ≥ 18.5 L; 10PR300 ≥ 18.5 L; 10PR320 ≥ 18.5 L; 12PR300/12PR320 ≥ 23.7 L |
| C. Demanding / large room | 105 dB | ≈ 113 dB | 10PR320 at 25 L (113.4 dB); 12PR300 ≥ 29.3 L; 12PR320 ≥ 29.3 L. 10PR300 tops out at 112.8 dB in this grid and does **not** clear the screen; 8 in and the PRV 10 in do not either |

The 12-inch 18–23 L points, the 10-inch 12 L points and the 8-inch 10 L points are **not**
80 Hz-crossover alignments by these numbers: their corner is at or above 85 Hz, so the subwoofer
would have to hand over higher than the intended 80 Hz.

## 6. Provisional recommendation to the acoustics and engineering lanes

- Treat **10PR320 (20–25 L, Fb ≈ 50–65 Hz)** and **12PR320 (29–35 L, Fb ≈ 50 Hz)** as the two
  reference compact reflex alignments: lowest corner for their band, lowest excursion use, and a
  ceiling that clears scenario B. Both already exist in the production catalog.
- Treat **PRV 10W650A (20–25 L, Fb ≈ 57.5 Hz)** as the lower-cost 10-inch alternative: it is cheaper
  ($77.91 vs an unverified FaitalPRO price) and models within ~1 dB of 10PR300 on ceiling, with a
  corner about 8 Hz higher.
- **8PR155 in 13–16 L** is the smallest credible option (280 × 280 × 278–346 mm), but its ceiling and
  13 % excursion use at 2.83 V make it a nearfield/small-room candidate only.
- **Sealed** is the honest fallback everywhere: 5–7 dB natural tilt over 80–150 Hz and ~3–7 dB less
  ceiling, but 30–40 % less depth and no port to mis-tune. It is reported, not recommended over
  reflex.
- **Passive radiators are refused**, not estimated.

These are alignment-level statements about a lumped model. They do not pick a product, a crossover
frequency, a DSP profile or a driver, and they say nothing about how any of these boxes sounds.
