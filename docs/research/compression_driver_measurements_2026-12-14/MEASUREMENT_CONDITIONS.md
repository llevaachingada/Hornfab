# Measurement conditions for the acquired compression-driver evidence

Status: working record for the 2026-12-14 components measurement lane. Every number used in the
shortlist and crossover matrix must be traceable to one row here. Unknown stays unknown; nothing in
this file upgrades a magnitude-only chart into complex data.

Evidence classes used in the data:

- `independent_lab_measurement` — third-party laboratory test with a printed method (Voice Coil
  Test Bench).
- `manufacturer_datasheet` — curves printed by the maker; the acoustic load is usually named but
  the full test method is not.
- `independent_comparative_measurement` — enthusiast/independent web measurements intended for
  relative comparison, not absolute calibration.
- `digitized_plot` / `digitized_plot_vector` — our pixel/vector extraction of the above; the
  uncertainty column is the reading bound, not the measurement uncertainty of the original test.

## 1. Voice Coil Test Bench (independent laboratory)

Article: Vance Dickason, Voice Coil Test Bench, B&C DH450-8 (2024-11) and BMS 5530ND (2020-02),
audioXpress. Figures cached under `sources/cache/audioxpress_bcdh450/` and
`sources/cache/audioxpress_bms5530nd/`.

| Item | B&C DH450-8 | BMS 5530ND |
|---|---|---|
| Horn / load | ME10v2, 90° x 60°, cutoff 1500 Hz | LTH102, 60° x 50° |
| SPL drive / distance | 2 V at 0.5 m, normalised to 2.83 V / 1 m | 2 V at 0.5 m, normalised to 2.83 V / 1 m |
| SPL plot axes | 60–120 dB, 500 Hz–10 kHz (Fig. 4) | 60–120 dB, 500 Hz–20 kHz (Fig. 2) |
| Distortion | 104 dB / 1 m at 1.8 V, mic 10 cm (Fig. 9) | 104 dB / 1 m at 1.26 V, mic 10 cm (Fig. 8) |
| Impedance | LMS, solid black on horn, dashed blue free-air, 10 Hz–40 kHz (Fig. 3) | LMS, solid black on horn, dashed blue free-air, 10 Hz–20 kHz (Fig. 1) |
| Printed extrema | Re 5.71 Ω; loaded min 7.06 Ω at 4.73 kHz | Re 6.18 Ω; loaded min 8.36 Ω at 8.7 kHz |
| Unit-to-unit check | two samples within 0.25 dB | two samples within 0.25 dB |
| Datasheet sensitivity | 109 dB at 2.83 V / 1 m | 117 dB PWT / 1 mW; 113 dB on 90x75 horn |
| Minimum crossover | 1 kHz (2nd order and above) | 1 kHz recommended |

Digitized files: `data/digitized/bcdh450_voicecoil_onaxis_fr.csv`,
`bms5530nd_voicecoil_onaxis_fr.csv`, `bcdh450_voicecoil_impedance_loaded_or_solid.csv`,
`bcdh450_voicecoil_impedance_free_or_blue.csv`, and the two 5530ND equivalents. Validation of the
impedance extraction against the printed extrema is in `DIGITIZATION_METHOD.md` §3.

Caveats:

- The published SPL curves are on different horns (90x60 vs 60x50), so their absolute levels are
  not a driver A/B. The 90x60 horn has the lower cutoff; the 60x50 horn trades pattern for reach.
- The impedance "free-air" trace is without horn but with the driver in free air; it is not a
  Thiele-Small fit and must not be converted into one.

## 2. Manufacturer datasheet curves

### FaitalPRO (HF108, HF1440, HF146)

Curve sheets `HF108_curves_8.pdf`, `HF1440_curves_8.pdf`, `HF146_curves_16.pdf`; vector graphics.
Axis extremes are identical on all three sheets: x 200 Hz–20 kHz, SPL 20–120 dB, Z 0–150 Ω. The
blue curve is the only plotted data trace.

- Load/horn for the printed curves: **not stated** on the sheet.
- Level: not stated. The sensitivity line in the datasheet text is a separate 1 W / 1 m figure
  (HF108 109 dB, HF1440 and HF146 in the same family).
- Consequence: these curves are magnitude evidence for shape and for the impedance minimum; they
  are not absolute SPL references and must not be mixed with the Voice Coil levels without a
  stated normalisation.

Digitized: `hf108_fr_digitized.csv`, `hf108_z_digitized.csv`, `hf1440_*`, `hf146_*`.

### PRV Audio D290Py-B

- SPL sheet title: "Frequency Response Measured at 2.83 V/1m". Axis 50–120 dB (printed labels
  120/106/92/78/64/50), 200 Hz–20 kHz.
- Impedance sheet title: "Impedance Curve — on WGP14-25 S". Axis 0–25 Ω, 5 Hz–20 kHz.
- Load for SPL is not printed on that sheet but is almost certainly the same WGP14-25 waveguide;
  record it as "2.83 V/1 m, waveguide WGP14-25, load inferred from the companion impedance sheet".
- Datasheet text: 1" (25.4 mm) exit, 90 W nominal / 180 W program, 109 dB, 650 Hz–19 kHz,
  min crossover 1 kHz at 12 dB/oct (900 Hz at 18 dB/oct), 1.75" CCAW, polyimide, Ø120 x 64 mm,
  2/3 bolts M6 on 76.2 / 61.1 mm.

Digitized: `prv_d290pyb_fr.csv`, `prv_d290pyb_z.csv`.

### Celestion CDX1-1720 and CDX1-1425

Two published sheets per driver: a PWT ("Plane Wave Tube") curve and a horn curve. Both are
1000x414 px, frame x 20 Hz–20 kHz, SPL left axis 50–120 dB, impedance right axis 0–70 Ω, two red
traces (upper SPL, lower impedance).

- CDX1-1720: 50 W AES, 107 dB, 800 Hz–20 kHz, min crossover 1500 Hz at 12 dB/oct, 4x M6 on 76 mm
  PCD, Ø88.5 x 55 mm, 0.65 kg, repair kit T5555, horn H1-9040P.
- CDX1-1425: 25 W AES, 108 dB, 2000 Hz–20 kHz, min crossover 2500 Hz at 12 dB/oct, 2x M6 on 76 mm
  PCD, Ø90 x 58 mm, 0.39 kg, repair kit T5503.
- PWT is "1 W / 1 m typical horn 2π" per the Celestion page. The 1425 PWT sheet prints its SPL
  axis 40 dB above the other three sheets (90–160 dB); the offset is recorded, not removed.
- The horn model used for the horn sheets is **not printed**.

Digitized: `celestion_cdx1_1720_pwt_{spl,z}.csv`, `celestion_cdx1_1720_horn_{spl,z}.csv`, and the
1425 equivalents. The 1425 PWT absolute level must not be compared with horn SPL.

### BMS (5530ND, 4550, 4552ND)

Datasheet PDFs. 5530ND: PWT 117 dB at 1 mW, 113 dB on a 90x75 horn, 80 W AES / 450 W peak,
500 Hz–20 kHz, recommended crossover 1 kHz, 25.4 mm throat, 44.4 mm coil, 2.2 T, Ø72 x 35 mm,
0.673 kg, 3x M5 120° on 57.15 mm PCD. 4550: 113 dB 1 W / 1 m on the CD 90/75 horn, 118 dB PWT at
1 mW, 80 W AES, 800 Hz crossover, 500 Hz–20 kHz, 44.4 mm coil, 2.0 T, Ø123 x 52 mm, 2.25 kg.
4552ND: 113 dB, 80 W AES, 1 kHz crossover, 500 Hz–20 kHz, 25.4 mm throat, 44.4 mm coil.

The printed BMS plots show horn SPL plus 2nd/3rd harmonic raised 10 dB at 10 W / 1 m, a horn
impedance plot and an in-tube 1 W impedance plot. The 5530ND horn plot is the one reproduced by
Voice Coil; treat the Voice Coil copy as the primary independent evidence and the BMS sheet as the
manufacturer's own.

### 18 Sound (HD1050, ND1460A)

HD1050: 107 dB, 50 W AES above 1.6 kHz, 44.4 mm coil, 25.4 mm exit, frequency range 1600 Hz–20 kHz,
recommended crossover 1400 Hz at 12 dB/oct, DC resistance 5.3 Ω, minimum impedance 7 Ω at 4 kHz.
Measured with 1 W input on rated impedance at 1 m on axis from the mouth of the XT1086 horn.
ND1460A: 110 dB, 80 W AES above 1.2 kHz (160 W program), 75 mm coil, 35.5 mm exit, frequency range
500 Hz–20 kHz, recommended crossover above 800 Hz at 12 dB/oct, DC resistance 6.2 Ω, minimum
impedance 8 Ω at 3.5 kHz. Measured with 1 W input on rated impedance at 1 m on axis from the mouth
of the XT1464 horn. Both datasheets carry FR and impedance charts on page 2 (charts not yet
digitized).

Update note (2026-12-15): the first pass recorded these two as "min xo n/p" because the spec table
had not been read to the note column. The conditions above are printed and now recorded; the
crossover matrix uses the 12 dB/oct figures.

### RCF CD350

Datasheet text: 25 mm exit, 8 Ω, 50 W AES / 100 W program, 108 dB, 1.2–20 kHz, 44 mm coil, 1.6 T,
2-slot phase plug, Bl 6.70, Ø102 x 50 mm, 4x M6 at 90°, 76° and 85° nominal patterns, 1.23 kg,
minimum impedance 6.50 Ω. The separate acoustic-measurement PDF (`cd350_profile_251526.pdf`) is
vector graphics with no extractable axis text. Its SPL curve is digitized (`rcf_cd350_spl.csv`,
1 W/1 m axis, load not printed). Its second trace is withheld: on the printed 0–80 Ω axis it maps
to 2.4–27 Ω, which contradicts the 6.50 Ω minimum, so the impedance stays UNKNOWN.

## 3. Independent comparative measurements

### AudioHorn 1" / 1.4" comparison pages

- 95 dB / 1 m reference, microphone at 31.5 cm, response equalised flat before display.
- X33 and X34 horns; per-driver SPL, H2/H3 and sonogram/polar images.
- Absolute level is uncalibrated after the EQ flattening; use for relative shape, harmonic ratios
  and directivity comparisons only.
- Sample-to-sample differences are visible between pages.

### ATH Gen2 measurement images

Relative frequency-response plots, uncalibrated SPL; use for shape comparison only.

## 4. Comparison rules (enforced in the matrix)

1. Compare SPL only within the same source, load and normalisation. PWT, small waveguide, 90x60
   horn and 60x50 horn are four different acoustic loads.
2. Compare impedance magnitude only as magnitude; no phase is reconstructed and no T/S set is
   derived from a chart.
3. A minimum-crossover figure is a manufacturer recommendation tied to a stated slope; it is not a
   proof that the driver is usable at that frequency on a different horn.
4. Any "candidate combination" claim in `CROSSOVER_FEASIBILITY_MATRIX.md` is L1 (plausible on
   published magnitude evidence) until a mounted measurement or a BEM solve exists.
