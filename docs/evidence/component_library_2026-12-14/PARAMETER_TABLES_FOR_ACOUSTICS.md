# Normalised component parameters for the acoustics lane · 14 December 2026

Answer to `ACOUSTICS.md` §Required inputs (rows 50–52). Machine-readable copies:

- `data/woofer_parameters_2026-12-14.json`
- `data/compression_driver_parameters_2026-12-14.json`

Every figure is a manufacturer-published value from the page named in the record, or explicitly
marked unresolved. Derived values are labelled. Nothing is inferred from a nominal size, a
voice-coil diameter or another model.

## 1. Woofers (8–12 in)

| Driver | Sd cm² | Xmax mm | Xmech | Xdamage (published) | Vas L | Qts (pub.) | Qes (pub.) | Fs Hz | Le mH | Frame Ø | Cutout | Mount depth | Cone depth | Surround h | US price |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---:|
| FaitalPRO 10PR300 | 348 | 4.92 | unresolved | 14 mm | 42.2 | 0.28 | 0.29 | 60.0 | 0.60 | 261 | 232 | 115.3 | unresolved | unresolved | unknown |
| FaitalPRO 10PR320 | 347 | 7.37 | unresolved | 17 mm | 52.7 | 0.29 | 0.31 | 48.0 | 0.57 | 261 | 230 | 110.0 | unresolved | unresolved | unknown |
| FaitalPRO 12PR300 | 533 | 4.92 | unresolved | 14 mm | 92.6 | 0.36 | 0.37 | 50.0 | 0.42 | 315.2 | 283 | 140.6 | unresolved | unresolved | unknown |
| FaitalPRO 12PR320 | 539 | 7.37 | unresolved | 17 mm | 113.3 | 0.37 | 0.39 | 42.0 | 0.67 | 316 | 282 | 135.0 | unresolved | unresolved | unknown |
| FaitalPRO 8PR155 | 217 | 3.57 | unresolved | 10.65 mm | 9.4 | 0.37 | 0.39 | 85.0 | 0.41 | 223.7 | 183 | 98.5 | unresolved | unresolved | unknown |
| PRV Audio 10W650A | 415 | 4.50 | unresolved | not published | 34.04 | 0.46 | 0.47 | 72.31 | 0.79 | 257 | 235 | 110.0 | unresolved | unresolved | 77.91 USD |

Notes that matter for interpretation:

- **Xmech is unresolved for every record.** The FaitalPRO *Xdamage* figure ("maximum excursion before
  permanent damage") is published and is **not** Xmech; it is recorded in the YAML notes.
- **Cone depth and surround height are unresolved for every record.** The system geometry schema has
  no field for them and no datasheet opened this pass publishes them. They are needed for the
  moving-sweep keep-out, so installed-tier placement stays refused.
- **Qts/Qes above are the manufacturer's published values**, not the model's derived ones. For the
  PRV record the production C7 mass convention yields a derived Qts of 0.53 against the published
  0.46 (one-sided vs two-sided air-load convention; see the trade study §4c). FaitalPRO records do
  not carry that conflict.
- **Prices** exist only for the PRV 10W650A ($77.91, Parts Express 294-2725, 2026-12-14) and, for
  reference, the FaitalPRO 10RS430 ($328.00). The four FaitalPRO compact references remain
  `price unknown` with a written reason.
- Nominal impedance is **not** stored for any woofer: C8 publishes Re only, and Re is not the rated
  nominal impedance.

## 2. Compression drivers (published fields only)

| Variant | Exit mm | Angle | Convention | Adaptation throat | Min XO | Slope | Published band | Body Ø×D mm | Bolt pattern | Price |
|---|---:|---|---|---|---:|---|---|---|---|---:|
| HF108-8 | 25.4 | 31 | unknown | conical | 1300 | 12 dB/oct or higher | 1000–20000 | 87×41 | 2×M5 on 76 mm | unknown |
| HF146-16 | 35.6 | 29 | unknown | conical | 900 | 12 dB/oct or higher | 700–18000 | n/p | 4×M6 on 102 mm | unknown |
| HF200-8 | 50.8 | 24 | unknown | conical | 900 | 12 dB/oct or higher | 500–18000 | n/p | 4×M6 on 102 mm | unknown |
| HF1440-8 | 35.8 | — | combined_exit | none | 700 | 12 dB/oct or higher | 500–20000 | n/p | 4×M6 on 102 mm | unknown |
| HMF200-8 | 50.8 | — | combined_exit | none | 450 | 12 dB/oct or higher | 450–9000 | n/p | 4×M6 on 102 mm | unknown |
| DE250-8 | 25.0 | — | unknown | unknown | 1600 | unstated | 1000–18000 | 120×62 | 2×M6 on 76 mm + 3×M6 on 57 mm | 137.46 USD |
| DE160-8 | 25.0 | — | unknown | unknown | 2000 | unstated | 1500–18000 | 102×61 | 2×M6 on 76 mm | 121.20 USD |
| DE10-8 | 25.0 | — | unknown | unknown | 2500 | unstated | 1500–18000 | 90×53 | 2×M5 on 76 mm | 62.10 USD |
| CDX1-1010-8 | 25.0 | — | unknown | unknown | 2200 | 12 dB/oct | 1500–20000 | 90×52.8 | screw, 35 mm thread | 52.50 USD |
| CDX1-1425-8 | 25.0 | — | unknown | unknown | 2500 | 12 dB/oct | 2000–20000 | 90×58 | 2×M6 on 76 mm | unknown |
| D290Py-B-8 | 25.4 | — | unknown | unknown | 1000 | 12 dB/oct | 650–19000 | 120×64 | 2×M6 on 76.2 mm + 3×M6 on 61.1 mm | 69.91 USD |
| D2200Ph-8 | 50.0 | — | unknown | unknown | 800 | 12 dB/oct | 800–9000 | 133×65.5 | 4×M6 on 101.6 mm | 69.91 USD |
| ND1460A-16 | 35.0 | — | unknown | unknown | 800 | 12 dB/oct or higher | 500–20000 | n/p | unpublished | unknown |
| HD1480T-8 | 35.0 | — | unknown | unknown | 800 | 12 dB/oct or higher | 500–20000 | n/p | unpublished | unknown |
| CDX1-1412-8 | 25.0 | — | unknown | unknown | 2000 | 12 dB/oct | 1500–20000 | n/p | 2×M5 on 52 mm | unknown |
| CDX14-3050-8 | 36.0 | — | unknown | unknown | 1000 | 12 dB/oct | 500–18000 | n/p | 4×M6 on 102 mm | unknown |
| CDX20-3000-8 | 50.0 | — | unknown | unknown | 800 | 12 dB/oct | 500–18000 | n/p | 4×M6 on 102 mm | unknown |
| Axi2050-8 | 50.0 | — | unknown | unknown | **null** | — | 300–20000 | n/p | 4×M6 on 102 mm | unknown |
| 2451H-8 / 2451J-16 | 38.0 | — | unknown | none | **null** | 12 dB/octave minimum | 500–20000 | n/p | 4×¼-20 on 114 mm | unknown |
| 4590-8 / 4590-16 | 50.8 | — | unknown | unknown | 300 | — | 300–22000 | n/p | 4×M6 on 101.6 mm | unknown |
| DE1090TN-16 | 36.0 | — | unknown | unknown | 800 | 12 dB/oct or higher | 500–20000 | n/p | 4×M6 on 102 mm | unknown |
| DE1085TN-8 | 50.0 | — | unknown | unknown | 800 | 12 dB/oct or higher | 500–20000 | n/p | 4×M6 on 102 mm | unknown |

`n/p` = body dimensions not published in the catalog record; only the seven records with a
`drivers/market/mechanical_us_2026-12-14.yaml` row carry body Ø×D.

**Three fields remain genuinely unavailable for every compression driver** (and are the honest
answers to the acoustics request):

| Requested | State | What would resolve it |
|---|---|---|
| **Exit angle with its convention** | Five records publish one: HF108 31°, HF146 29°, HF200 24° (all `unknown` convention) and HF1440/HMF200 say "Combined Exit". Nothing may be halved or used as a cone angle | Manufacturer 2-D/3-D drawing of the throat, or a physical measurement of the exit cone |
| **Terminal position / clearance** | Unpublished for all 24 records | Manufacturer drawing, or measurement on the physical part |
| **Diaphragm area (Sd)** | Unpublished for all 24 records (this is exactly the missing P12 `sd_cm2`) | Manufacturer drawing or measurement; without it no absolute driver-loaded level is possible |
| Phase-plug construction | Published only as a name for a few FaitalPRO drivers (annular/radial); behaviour not published | Manufacturer description plus measurement; never inferred from the exit angle |

## 3. What is usable now, and for what

- **Usable now:** exit diameter, mounting pattern, minimum crossover with the manufacturer's slope
  statement, published band, sensitivity *with its condition text*, nominal-vs-actual diameter
  discipline, body size where published, and price where a dated US source exists.
- **Not usable as a driver-specific claim:** any absolute level, any throat construction from an
  exit angle, any phase-plug behaviour, any installed-tier placement or BEM source geometry that
  needs cone depth/surround/sweep, any Xmech-based protection statement.
- **Crossover-frequency caveat:** the published minimum crossover is a manufacturer condition, not a
  measurement on our horn. Treat it as a floor for eligibility, and require installed support
  evidence before using a driver at that frequency.
