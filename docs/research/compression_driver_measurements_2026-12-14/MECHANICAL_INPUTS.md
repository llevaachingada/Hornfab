# Mechanical and woofer inputs

Purpose: collect the mechanical numbers a cabinet/mounting model needs, from primary pages only,
and list what is still missing. No catalog file was edited. The verification fetches are stored in
`sources/faital_mechanical_verified.json`.

## 1. FaitalPRO woofers (primary product pages, fetched 2026-12-15)

| Driver | OD (mm) | Bolt circle (mm) | Baffle cutout (mm) | Depth (mm) | NET air volume (dm³) | Xmax (mm) | Xdamage (mm) | Published range |
|---|---|---|---|---|---|---|---|---|
| 8PR155 | 223.7 / 207.9 | 210 | 183 | 98.5 | 1.06 | 3.57 | 10.65 | 80–6300 Hz |
| 10PR300 | 261 | 246 | 232 | 115.3 | 1.30 | 4.92 | 14 | 60–5000 Hz |
| 10PR320 | 261 | 246 | 230 | 110.0 | 1.30 | 7.37 | 17 | 50–4000 Hz |
| 12PR300 | 315.2 | 298.5 | 283 | 140.6 | 1.90 | 4.92 | 14 | 50–5000 Hz |
| 12PR320 | 316 | 298.5 | 282 | 135.0 | 1.90 | 7.37 | 17 | 45–5000 Hz |

Notes:

- The NET air volume is the volume the driver itself displaces inside the box; the cabinet model
  must subtract it from the gross volume.
- The 8PR155 has an ovalised flange (223.7 / 207.9 mm), so the cutout is the number to use.
- The 10PR320/12PR320 pair has the longer throw (Xmax 7.37, Xdamage 17 mm) and the lower published
  range, at the same NET volume as the 300 versions.
- Primary PDF CAD drawings (re-verified 2027-01-01) also give front flange+gasket thickness and mounting slots:
  - `10PR320`: flange+gasket **12.0 mm**, **4x slots 6×8 mm at 90°** on 246 mm PCD (clocking 45° removes any bolt/washer from 12 o'clock beneath a close horn lip).
  - `12PR300`: flange+gasket **12.1 mm**, **8x slots 7.4×9.5 mm at 45°** on 298.5 mm PCD.
  - `12PR320`: flange+gasket **12.0 mm**, **8x slots 7.4×9.5 mm at 45°** on 298.5 mm PCD.

## 2. Compression drivers (published dimensions)

| Driver | Exit | OD x depth (mm) | Mounting | Published min XO & notes (primary PDFs, 2027-01-01) |
|---|---|---|---|---|
| BMS 5530ND | 25.4 mm | 72 x 35 | 3x M5, 120°, 57.15 mm PCD | — |
| BMS 4550 | 25.4 mm | 123 x 52 | 2x M6, 180°, 76.2 mm PCD | **800 Hz** (slope not printed); 80 W AES, 44.4 mm VC; impedance $f_s$ peak **~650–680 Hz (~24 Ω)**, 10 W HD rises sharply < 800 Hz |
| BMS 4552ND | 25.4 mm | **85 (±0.1) x 36** | **2x M5 (2021 catalog p. 53) / Two M6 (legacy BMS sheet)**, 180°, 76.2 mm PCD | **1000 Hz** (slope not printed); 80 W AES, 0.83 kg; impedance $f_s$ peak **~780 Hz**, 10 W HD rises sharply < 1000 Hz |
| PRV D290Py-B | 25.4 mm | 120 x 64 | 2/3 bolts M6, 76.2 / 61.1 mm | — |
| Celestion CDX1-1720 | 25.4 mm | 88.5 x 55 | 4x M6, 76 mm PCD | — |
| Celestion CDX1-1425 | 25.4 mm | 90 x 58 | 2x M6, 76 mm PCD | — |
| RCF CD350 | 25 mm | 102 x 50 | 4x M6 at 90° | — |
| Faital HF108 | 25.4 mm | 87 x 41 | not captured | — |
| Faital HF1440 | 35.8 mm | **124 x 75** | **4x M6 at 90°, 102 mm PCD** | **700 Hz @ ≥12 dB/oct** (Footnote 3); 0.55 dm³ net air vol, 86 mm VC, 3.6 mm winding in 4.0 mm gap (±0.20 mm); Footnote 5: zero adaptation throat |
| Faital HF146 | 35.6 mm | not captured | not captured | — |
| 18 Sound HD1050 | 25.4 mm | not captured | not captured | — |
| 18 Sound ND1460A | 35.6 mm (1.4") | not captured | not captured | — |

The remaining "not captured" cells are honest gaps: the datasheet text acquired for those models prints the
throat but not the flange drawing values, and no number was invented. Neither BMS 4550/4552ND nor FaitalPRO
HF1440 prints internal acoustic path length from mounting flange to diaphragm (bounded geometrically by total
driver depth `< 52 mm` / `< 36 mm`, and for HF1440 Footnote 5 states the exit coincides with the end of the
phase plug with no adaptation throat, leaving only the radial phase-plug channel length inside the 75 mm body).

## 3. B&C 8MBX51 (stand-in driver) — resolved from the primary page

The existing `examples/drivers/bc_8mbx51.yaml` is frozen and was not edited. A fetch of
`https://www.bcspeakers.com/en/products/lf-driver/8-0/8/8MBX51` returns all of the following:

| Field | Printed value | In the yaml today |
|---|---|---|
| Nominal diameter | 200 mm (8") | — |
| Nominal impedance | 8 Ω | 8 ✓ |
| Minimum impedance | 5.9 Ω | — |
| Nominal power (AES) | 200 W | 200 ✓ |
| Continuous power | 400 W | noted ✓ |
| Sensitivity | 96.5 dB | 96.5 ✓ |
| Frequency range | 60 Hz–4000 Hz | the yaml note says "no frequency range published" — **stale** |
| Voice coil | 51 mm (2"), aluminium | — |
| Bolt circle | 210 mm | **missing** |
| Baffle cutout | 187 mm | **missing** |
| Depth | 93 mm | **missing** |
| Flange/gasket | 9 mm | — |
| Air volume occupied | 1.1 dm³ | **missing** |
| Re / Le | 4.9 Ω / 0.4 mH | ✓ |
| Fs / Qms / Qes / Qts | 60 Hz / 5.6 / 0.31 / 0.29 | ✓ |
| Vas / Sd | 23 dm³ / 220 cm² | — |
| Xmax / Xvar | 6 mm / 8 mm | 6 ✓ (Xvar not in the yaml) |
| Mms / Bl | 20 g / 11.4 Tm | 20 / 11.4 ✓ |
| EBP | 194 Hz | — |

Requested catalog change (owner/Engineering only): add `baffle_cutout_mm: 187`, `depth_mm: 93`,
`bolt_circle_mm: 210`, `air_volume_dm3: 1.1`, `xvar_mm: 8`, `frequency_range_hz: [60, 4000]`, and
correct the note that claims no frequency range is published. The frozen file is not edited here.

## 4. Still missing for a full mechanical model

- Flange drawings for Faital HF146/HF108 and 18 Sound HD1050/ND1460A (`BMS 4552ND` and `Faital HF1440`
  were resolved from primary PDFs on 2027-01-01; verify physical M5 vs M6 thread on `BMS 4552ND` due to
  2021 catalog vs legacy sheet discrepancy).
- Internal acoustic path length (flange to diaphragm through phase plug, typically ~15–35 mm / 0.04–0.10 ms)
  is not printed on BMS or FaitalPRO external CAD sheets and must be measured by impulse/phase test on the
  physical driver + horn.
- Rear chamber / magnet clearance of every driver, if a rear volume is to be modelled (`HF1440` publishes
  `0.55 dm³` net displaced volume).
- The intended horn's throat adapter geometry and the actual horn cutoff, which decide whether a
  1.4" driver is used at its exit or through a 1" adapter (an adapter changes both the acoustic
  load and the mounting depth).
- Prices. Not acquired; affordability is the owner's list, not a measured property.
