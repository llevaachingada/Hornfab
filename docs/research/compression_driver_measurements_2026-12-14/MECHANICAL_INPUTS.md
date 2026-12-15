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

## 2. Compression drivers (published dimensions)

| Driver | Exit | OD x depth (mm) | Mounting |
|---|---|---|---|
| BMS 5530ND | 25.4 mm | 72 x 35 | 3x M5, 120°, 57.15 mm PCD |
| BMS 4550 | 25.4 mm | 123 x 52 | 2x M6, 180°, 76.2 mm |
| BMS 4552ND | 25.4 mm | not captured | not captured |
| PRV D290Py-B | 25.4 mm | 120 x 64 | 2/3 bolts M6, 76.2 / 61.1 mm |
| Celestion CDX1-1720 | 25.4 mm | 88.5 x 55 | 4x M6, 76 mm PCD |
| Celestion CDX1-1425 | 25.4 mm | 90 x 58 | 2x M6, 76 mm PCD |
| RCF CD350 | 25 mm | 102 x 50 | 4x M6 at 90° |
| Faital HF108 | 25.4 mm | 87 x 41 | not captured |
| Faital HF1440 | 35.8 mm | not captured | not captured |
| Faital HF146 | 35.6 mm | not captured | not captured |
| 18 Sound HD1050 | 25.4 mm | not captured | not captured |
| 18 Sound ND1460A | 35.6 mm (1.4") | not captured | not captured |

The "not captured" cells are honest gaps: the datasheet text acquired for those models prints the
throat but not the flange drawing values, and no number was invented.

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

- Flange drawings for BMS 4552ND, Faital HF1440/HF146/HF108, 18 Sound HD1050/ND1460A: needed for
  bolt pattern and rear clearance.
- Rear chamber / magnet clearance of every driver, if a rear volume is to be modelled.
- The intended horn's throat adapter geometry and the actual horn cutoff, which decide whether a
  1.4" driver is used at its exit or through a 1" adapter (an adapter changes both the acoustic
  load and the mounting depth).
- Prices. Not acquired; affordability is the owner's list, not a measured property.
