# Driver catalog index

Schema: `hornfab_driver_catalog_v1`. One YAML per driver/variant; parsed by
`hornlab_search.driver.catalog.load_catalog()`. All values are `published` from the manufacturer
page/PDF named in `identity.source_url`; every null is recorded with `[unresolved]` in
`docs/evidence/throat_loading_coupling_2026-11-27/driver_catalog/provenance.csv`.

The plan says "15 anchors" but its research-annex table has **16 model rows**. Every row is covered.
The JBL `2451H/J` and BMS `4590` rows carry two rated-impedance variants, split into separate
identities, giving **18 YAML entries**.

| Variant | Manufacturer | Model | Imp. | Nominal exit | Actual exit (mm) | Exit convention | Adaptation throat | Min XO (Hz) | Power field (W) | Sensitivity (dB) | Architecture |
|---|---|---|---:|---|---:|---|---|---:|---|---:|---|
| HF1440-8 | FaitalPRO | HF1440 | 8 | 1.4 in | 35.8 | combined_exit | none | 700 | 120 (AES) | 109 | single_diaphragm_annular |
| HF108-8 | FaitalPRO | HF108 | 8 | 1 in | 25.4 | unknown (31°) | conical | 1300 | 60 (AES) | 109 | single_diaphragm_dome |
| HF146-16 | FaitalPRO | HF146 | 16 | 1.4 in | 35.6 | unknown (29°) | conical | 900 | 80 (AES above 0.9 kHz) | 109 | single_diaphragm_dome |
| HF200-8 | FaitalPRO | HF200 | 8 | 2 in | 50.8 | unknown (24°) | conical | 900 | 70 (AES above 0.9 kHz) | 109 | single_diaphragm_dome |
| HMF200-8 | FaitalPRO | HMF200 | 8 | 2 in | 50.8 | combined_exit | none | 450 | 40 (AES) | 108 | single_diaphragm_annular |
| DE250-8 | B&C Speakers | DE250 | 8 | 1 in | 25.0 | unknown | unknown | 1600 | 60 (nominal) | 108.5 | unknown |
| DE1090TN-16 | B&C Speakers | DE1090TN | 16 | 1.4 in | 36.0 | unknown | unknown | 800 | 120 (nominal) | 109 | unknown |
| DE1085TN-8 | B&C Speakers | DE1085TN | 8 | 2 in | 50.0 | unknown | unknown | 800 | 140 (nominal) | 109 | unknown |
| ND1460A-16 | Eighteen Sound | ND1460A | 16 | 1.4 in | 35.0 | unknown | unknown | 800 | 80 (nominal) | 110 | single_diaphragm_dome |
| HD1480T-8 | Eighteen Sound | HD1480T | 8 | 1.4 in | 35.0 | unknown | unknown | 800 (conflict: description says 1.2 kHz) | 100 (nominal) | 109 | single_diaphragm_dome |
| CDX1-1412-8 | Celestion | CDX1-1412 | 8 | 1 in | 25.0 | unknown | unknown | 2000 | 35 (AES) | 106 | unknown |
| CDX14-3050-8 | Celestion | CDX14-3050 | 8 | 1.4 in | 36.0 | unknown | unknown | 1000 | 75 (AES) | 106.5 | unknown |
| CDX20-3000-8 | Celestion | CDX20-3000 | 8 | 2 in | 50.0 | unknown | unknown | 800 | 75 (AES) | 107 | unknown |
| Axi2050-8 | Celestion | Axi2050 | 8 | 2 in | 50.0 | unknown | unknown | **null** (no published min XO) | 150 (AES) | 108 | unknown |
| 4590-8 | BMS Speakers | 4590 | 8 | 2 in | 50.8 | unknown | unknown | 300 | **null** (separate MF/HF) | 118 | coaxial_multiport |
| 4590-16 | BMS Speakers | 4590 | 16 | 2 in | 50.8 | unknown | unknown | 300 | **null** (separate MF/HF) | 118 | coaxial_multiport |
| 2451H-8 | JBL Professional | 2451H/J | 8 | 1.5 in | 38.0 | unknown | none | **null** (PDF has no labelled min XO) | 100 (continuous program) | 111 | unknown |
| 2451J-16 | JBL Professional | 2451H/J | 16 | 1.5 in | 38.0 | unknown | none | **null** (PDF has no labelled min XO) | 100 (continuous program) | 111 | unknown |

Notes:

- `exit_angle_deg` is populated only where the manufacturer prints an angle. FaitalPRO "24°/29°/31°
  Conical" describes the adaptation cone; the half-vs-full convention is not stated, so
  `exit_angle_convention: unknown`.
- `coaxial_multiport` entries refuse scalar coupling via `UnsupportedArchitecture`.
- No `sd_cm2` is published for any anchor; none is inferred from voice-coil diameter. All 18 entries
  therefore have `p12_complete: false` and `as_compression_driver()` raises `DriverModelIncomplete`.
- 8 Ω and 16 Ω variants are separate identities; suffixes agree with `identity.impedance_ohm`.
