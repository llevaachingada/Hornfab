# Request — compression-driver measurement evidence package (2026-12-15)

From: Components measurement lane (research-only pass)
To: Engineering (integration owner), Acoustics, owner

## State

Research evidence is complete for the acquired sources and is ready for review. No production file,
catalog record, GPU resource or Git state was touched. The component package from 2026-12-14 remains
READY_FOR_INTEGRATION and unchanged.

Root: `docs/research/compression_driver_measurements_2026-12-14/`

## What is delivered

1. `data/ACQUISITION_LEDGER.csv` — 155 attempts (153 stored), URL, HTTP status, SHA-256, category,
   licence note.
2. `MEASUREMENT_CONDITIONS.md` — per-source horn, level, distance, normalisation, calibration and
   comparability rules.
3. `DIGITIZATION_METHOD.md` — method, axis calibration, validation against printed extrema and the
   residual biases that were deliberately not "fixed".
4. `CROSSOVER_FEASIBILITY_MATRIX.md` — 800/900/1000/1200/1500/1600 Hz verdicts.
5. `SOURCE_MODEL_COMPARISON.md` — PWT-vs-horn and lab-vs-manufacturer comparisons.
6. `MECHANICAL_INPUTS.md` — woofer/driver mechanical values and the B&C 8MBX51 resolution.
7. `data/digitized/*.csv` + `*_ledger.json` — Voice Coil DH450-8/5530ND, FaitalPRO HF108/HF1440/
   HF146, Celestion CDX1-1720/1425, PRV D290Py-B.

## Requests

1. **Engineering:** review the package and, if accepted, commit it as research evidence. This lane
   ran no Git command. Suggested commit scope: the research root plus the `COMPONENTS.md` status
   section and this request file.
2. **Engineering/owner (catalog, frozen):** `examples/drivers/bc_8mbx51.yaml` notes say no
   frequency range is published, but the primary page prints 60–4000 Hz; the file also lacks
   `baffle_cutout_mm: 187`, `depth_mm: 93`, `bolt_circle_mm: 210`, `air_volume_dm3: 1.1`,
   `xvar_mm: 8`. Values and the fetch are in `MECHANICAL_INPUTS.md` §3. Do not treat this request
   as permission to edit the frozen file from this lane.
3. **Acoustics:** the Voice Coil DH450-8 (ME10v2 90x60) and 5530ND (LTH102 60x50) curves are the
   only absolute references in the set. The +5.7 dB PWT→horn figure is per-maker and per-horn; do
   not apply it to another horn or another maker. RCF CD350 has no published minimum crossover in
   the acquired text and must stay UNKNOWN in any crossing study.
4. **Optional next step (CPU only):** digitize the RCF CD350 acoustic PDF and the BMS/18 Sound
   datasheet plots. They are acquired and hashed; the work needs an axis-label pass and colour
   tracing, with the same validation discipline. No GPU is needed.

## Evidence limits

- No phase was reconstructed; every CSV is magnitude only.
- No T/S parameters were fitted to a chart.
- No chart was rescaled to a datasheet sensitivity; mismatches are recorded instead.
- No commercial-driver validation claim is made. Every crossover verdict is L1 (published
  magnitude evidence) until a mounted measurement or a BEM solve exists.

## Remaining items from the acoustics request list

Answered in this pass: BMS 5530ND PWT/impedance (Voice Coil, digitized); Celestion CDX1-1720 and
1425 PWT and horn curves (digitized); PRV D290Py-B response and impedance (digitized); RCF CD350
SPL (digitized from the acoustic page; impedance trace withheld because its scale conflicts with
the printed 6.5 Ω minimum); 18 Sound ND1460A and HD1050 datasheets (acquired).

Not yet answered: BMS 5530ND distortion panels (acquired, not digitized); BMS 4550/4552ND printed
curves (datasheets acquired, not digitized); 18 Sound 1090/1095N/ND1TP curves (not acquired as
datasheets; only AudioHorn comparative images); the Celestion reference-horn (H1-9040P) geometry
(the horn model is named but no drawing was acquired); woofer cone depth, surround and Xmech for the
installed-tier woofers (unpublished on the pages checked).

