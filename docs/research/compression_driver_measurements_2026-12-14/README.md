# Compression driver measurements — first research pass, 2026-12-14

Scope: compact active two-way mains, external sub near 80 Hz, 1/1.4 inch priority, real driver behavior without procurement. No new physical solves, GPU, installations, production changes or Git mutations. Research-only; previous component package stays READY_FOR_INTEGRATION.

## Decisions for review
1. Adopt a measured-magnitude scalar adapter as the first *research* experiment, not as a real complex source. Celestion CDX1-1720 and 1425 provide paired PWT/90×40 horn response and impedance plots; neither is a low-crossover winner (1500 and 2500 Hz minimum respectively, 12 dB/oct).
2. B&C DH450-8 and BMS 5530ND-8 are strong independent reference drivers: Voice Coil Test Bench offers loaded/unloaded impedance magnitude, absolute SPL, angular cuts, fixed-level distortion and pair variation. DH450 has different phase-plug architecture and ATH comparisons; prioritize both.
3. PRV D290Py-B-8 is the strongest budget investigation in the existing $70 class, not a confirmed 900 Hz driver. An independent DIY PWT/multiple-horn claim exists; original linked post could not be opened. Reacquire fixture and original measurement conditions before fitting. D2200Ph is a limited-band control only.
4. HF1440 remains the important 1.4-inch reference, not a default product winner. AudioHorn measured relative response, matched-output distortion and polar data; HF1440 sample selection is explicitly best-of-samples. 18Sound 1460/1480N and 1090/1095N/ND1TP deserve follow-up; RCF CD350 is a lower-cost candidate with same-fixture comparative evidence.
5. A scalar transfer cannot change normalized polar shape. Modal source uncertainty must be handled separately, particularly in the existing HF narrowing study.

## Evidence status
Initial broad inventory: 35 distinct models (including controls and discovery leads), not 35 fully measured or eligible models. Detailed priority group in MEASUREMENT_COVERAGE.md. See source manifest for primary/independent studies and unresolved access. No original machine-readable complex pressure, impedance or two-port files confirmed downloaded; no hashes of source bytes, extracted curves or commercial fit claimed. Public plots are locators, not data files. No blanket redistribution permission found. No source is marked exhausted under the ten-consecutive-unproductive-source rule; this is a bounded initial pass, not worldwide completion.

Internal evidence read: AGENTS.md; coordination ENGINEERING/ACOUSTICS/COMPONENTS/DECISIONS; initial sections of compression driver library, acoustic integrity plan, WP2/3 coupling release, KH-017, component shortlist, HF narrowing and senior adjudication; acoustic-grounding/research-routing/evidence skills; opening contracts and code of driver/catalog.py, compression.py, coupling.py, system/calibration.py. Full implementation and catalog variant-by-variant execution not performed. Existing component summary reports 18 production + 6 extensions; WP2 release records all original 18 P12-incomplete. Do not reclassify from this report.

Files: DRIVER_MEASUREMENT_INVENTORY.csv, SOURCE_MANIFEST.csv, MEASUREMENT_COVERAGE.md, CROSSOVER_QUALITY.md, SOURCE_MODEL_METHODS.md, EXIT_GEOMETRY.md, AFFORDABLE_SHORTLIST.md, VALIDATION_CASES.md, INTEGRATION_REQUEST.md. No empty data/scripts directories. Research source access checked Dec 14; original bytes and permissions not retained.

## Second pass 2026-12-15 — acquired bytes and digitized curves

The first pass recorded public plots as locators. This pass downloaded the underlying assets and
extracted the curves, with hashes and calibration recorded. CPU/public research only; still no GPU,
production edits, purchases or Git mutations.

Acquired (155 HTTP attempts, 153 stored; see `data/ACQUISITION_LEDGER.csv`):

- Voice Coil / audioXpress: 24 figures and photos for the B&C DH450-8 and BMS 5530ND Test Bench
  articles, including SPL, loaded/unloaded impedance and distortion panels.
- FaitalPRO: curve sheets and drawings for HF108, HF1440, HF146 and the 8PR155, 10PR300, 10PR320,
  12PR300, 12PR320 woofers, plus the woofer product pages for the mechanical values.
- PRV D290Py-B: response, impedance, dimensions and spec sheets.
- BMS 5530ND, 4550, 4552ND datasheets; 18 Sound HD1050 and ND1460A datasheets; RCF CD350 datasheet
  and acoustic-measurement PDF; Celestion CDX1-1720 and CDX1-1425 PWT and horn curves.
- AudioHorn 1"/1.4" comparative plots and ATH Gen2 measurement images (relative only).

Digitized into `data/digitized/` with per-file ledgers:

- Voice Coil: DH450-8 and 5530ND on-axis SPL, plus loaded and free-air impedance magnitude. The
  extraction is validated against the printed impedance extrema (7.06 Ω at 4.73 kHz; 8.36 Ω at
  8.7 kHz) — see `DIGITIZATION_METHOD.md`.
- FaitalPRO HF108, HF1440, HF146: SPL and impedance from the vector sheets.
- Celestion CDX1-1720 and CDX1-1425: PWT and horn SPL plus impedance.
- PRV D290Py-B: SPL and impedance; the printed axis ladders were confirmed by an independent
  vision pass after a first 10 dB-ladder hypothesis was rejected.
- RCF CD350 acoustic page: SPL digitized from the vector page; the impedance trace is withheld
  because it maps to 2.4–27 Ω against a printed 6.5 Ω minimum (unresolved).

New documents: `MEASUREMENT_CONDITIONS.md`, `DIGITIZATION_METHOD.md`,
`CROSSOVER_FEASIBILITY_MATRIX.md`, `SOURCE_MODEL_COMPARISON.md`, `MECHANICAL_INPUTS.md`.

Headline findings:

- The lowest-rated drivers here are the Faital HF1440 (700 Hz, 1.4"), BMS 4550 (800 Hz, 1") and
  18 Sound ND1460A (800 Hz, 1.4"); the 1 kHz group is BMS 5530ND, BMS 4552ND, PRV D290Py-B and
  B&C DH450-8. The Celestion CDX1-1425 (2500 Hz) is excluded from an 800–1600 Hz band.
- Same-driver Celestion PWT vs horn pairs agree on about +5.7 dB of horn loading for both drivers;
  that is a per-maker, per-horn figure, not a universal scalar.
- RCF CD350 has no published minimum crossover in the acquired text; it stays UNKNOWN.
- No phase was reconstructed and no T/S set was fitted to a chart.

Not digitized yet: BMS 5530ND/4550/4552ND datasheet plots and 18 Sound HD1050/ND1460A plots. They
are acquired and hashed; the Voice Coil copies are the primary evidence for the two drivers that
have them. The RCF CD350 acoustic page is digitized for SPL only; its impedance trace is withheld
pending a scale/identity resolution.

