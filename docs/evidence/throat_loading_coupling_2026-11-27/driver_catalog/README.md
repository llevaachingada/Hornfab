# WP2 — verified driver/exit registry (2026-11-27)

Evidence for `docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md` WP2. The machine-readable catalog is
`drivers/catalog/*.yaml` (schema `hornfab_driver_catalog_v1`), loaded by
`hornlab_search/driver/catalog.py`. Per-field provenance is in `provenance.csv` (315 rows) with the
exact column set: `driver, variant, field, value, condition, source_url, retrieved_utc,
evidence_grade`.

**Every value is `published` from a manufacturer page/PDF opened on 2026-11-27. No parameter was
inferred from another driver, a nominal inch class, or a voice-coil diameter. Missing values are null
and are listed as `[unresolved]` in `provenance.csv`.**

## Count discrepancy (recorded, not resolved against the plan)

- The plan text says "All 15 anchors" (WP2 goal and acceptance).
- The plan's research-annex table has **16 model rows**.
- This registry covers **all 16 rows**.
- The JBL `2451H/J` row (8 Ω H / 16 Ω J) and the BMS `4590` row (`8 or 16 Ohm`) each carry two rated
  impedances. Per the WP2 instruction ("8 Ω and 16 Ω variants are separate identities"), both rows
  are split into two identities.
- Result: **18 YAML entries / 18 tested anchors** from 16 model rows. The "15" is a plan count
  inconsistency; no row was dropped to force 15.

## Primary sources opened

| Driver | Source opened | Result |
|---|---|---|
| FaitalPRO HF1440 | `faitalpro.com/.../index.php?id=502020185` | Opened; full spec table. |
| FaitalPRO HF108 | `faitalpro.com/.../index.php?id=502010170` | Opened; full spec table. |
| FaitalPRO HF146-16 | `faitalpro.com/.../index.php?id=502020174` | Opened; full spec table. |
| FaitalPRO HF200 | `faitalpro.com/.../index.php?id=502030150` | Opened; full spec table. |
| FaitalPRO HMF200 | `faitalpro.com/.../?id=502030090` | Opened; full spec table. |
| B&C DE250 | `bcspeakers.com/en/products/hf-driver/1/8/DE250` | Opened; static spec table. |
| B&C DE1090TN-16 | `bcspeakers.com/en/products/hf-driver/1.4/16/DE1090TN` | Opened; spec table recovered from the page's embedded product JSON (`formattedSpecs`). |
| B&C DE1085TN-8 | `bcspeakers.com/en/products/hf-driver/2/8/DE1085TN` | Opened; spec table recovered from embedded product JSON. The page embeds both 8 Ω and 16 Ω variants; the 8 Ω block matching the URL was used. |
| 18 Sound ND1460A-16 | `eighteensound.it/.../nd1460a%2016ohm` + datasheet PDF | Plan `.com` host failed; the `.it` manufacturer mirror was opened. PDF text extracted with `pdftotext`. |
| 18 Sound HD1480T-8 | `eighteensound.it/.../HD1480T` + datasheet PDF | Plan `.com` host failed; `.it` mirror opened. PDF text extracted with `pdftotext`. |
| Celestion CDX1-1412 | `celestion.com/product/cdx1-1412/` | Opened; full spec + mounting. |
| Celestion CDX14-3050 | `celestion.com/product/cdx14-3050/` | Opened; full spec + mounting. |
| Celestion CDX20-3000 | `celestion.com/product/cdx20-3000/` | Opened; full spec + mounting. |
| Celestion Axi2050 | `celestion.com/product/axi2050/` | Opened; full spec + mounting. |
| BMS 4590 | `bmsspeakers.com/product/2-coaxial-compression-driver/` | Opened; full spec + mounting. |
| JBL 2451H/J | `adn.harmanpro.com/.../2451_original.pdf` (landing page also opened) | PDF parsed with `pdftotext`; see below. |

The 18 Sound `.com` URLs named in plan §11 returned fetch failures; the `.it` manufacturer domain is
the same site and served the pages and datasheet PDFs used here. This substitution is recorded in
each 18 Sound YAML `source_revision` and in `provenance.csv`.

## JBL 2451H/J PDF parse

`2451_original.pdf` was downloaded (235,945 bytes) and parsed with Poppler `pdftotext -layout`
(exit 0). The extracted text states:

- `Throat Diameter: 38 mm (1 1/2 in)` (the glyph for ½ extracted as a replacement sequence; the
  landing-page subtitle independently says `38 mm (1.5 in) exit`). The catalog uses **38.0 mm**, not
  a silently assumed value and not `1.5 in × 25.4 = 38.1 mm`.
- `Nominal Impedance: 2451H 8 ohms / 2451J 16 ohms`.
- `DC Resistance: 4.3 ohms (H), 8.5 (J) ± 10% @ 25 C` and `Bl Factor: 12.7 (H) T m / 18 (J) Tm`.
- `Frequency Range: 500 Hz or higher, 12 dB/octave minimum`. There is **no separately labelled
  recommended minimum crossover frequency**; the catalog therefore sets `min_crossover_hz: null`
  with the exact PDF wording in `min_crossover_condition`. The 500 Hz range edge is not silently
  promoted to a minimum-crossover value.
- `100 W continuous program above 500 Hz; 150 W continuous program above 1 kHz` (program, not AES).
- `111 dB SPL, 1 W @ 1 m on-axis on horn with Q = 6.3, averaged in the 2 kHz octave band` and
  `118 dB SPL, 1 mW on plane wave tube`.
- `Four 1/4-20 threaded holes, 90° apart on 114 mm (4.5 in) diameter`.

## Deliberate nulls / unresolved fields

- **Axi2050 `min_crossover_hz` is null.** The manufacturer publishes frequency range `300 – 20,000
  Hz` and no recommended minimum crossover. The range is *not* used as a minimum crossover. See
  `limits.min_crossover_condition` and `provenance.csv`.
- **JBL `min_crossover_hz` is null** (see PDF parse above).
- **HD1480T conflict is recorded, not silently resolved.** The specification table says
  `Recommended Crossover 0.8 kHz`; the manufacturer description says the diaphragm
  "lowers the minimum crossover point value at **1,2kHz**". The catalog stores the table value
  (800 Hz) in `min_crossover_hz` and records both statements verbatim in `min_crossover_condition`
  and `notes`. It does not choose 1.2 kHz over 800 Hz or vice versa.
- **HD1480T exit diameter**: the product page and the current datasheet PDF both give **35 mm**. The
  plan annex's alternative "35.5 mm (PDF)" was not reproduced by the opened primary source; no
  35.5 mm value is stored.
- **Mounting for ND1460A-16 and HD1480T is `unpublished`**: neither the product page nor the datasheet
  lists a mounting-hole pattern.
- **ND1460A-16 sensitivity condition** is the manufacturer's verbatim note: "Applied RMS Voltage is
  set to 2.83 V for 8 ohms Nominal Impedance." The 16 Ω page reprints the 8 Ω note; the exact text is
  retained and no 16 Ω voltage is inferred.
- **BMS `power_aes_w` is null**: the coaxial driver has separate MF (150 W AES above 400 Hz) and HF
  (80 W AES) ratings; a single scalar AES rating would be false. Both are in `power_condition`.
- **No `sd_cm2` for any anchor**; none is inferred from voice-coil diameter. All 18 entries are
  `p12_complete: false` and `as_compression_driver()` raises `DriverModelIncomplete`.
- **Exit-angle convention** is `unknown` where the manufacturer prints a conical angle (FaitalPRO
  24°/29°/31°) without saying half or full; `combined_exit` marks a published "Combined Exit"
  statement.
- **B&C DE250** publishes no Re, no exit angle, and no adaptation throat; those stay null/unknown.
  Its `min_crossover_filter` is null because only "Recommended Crossover 1.6 kHz" is stated.

## 8 Ω / 16 Ω isolation

`HF1440-8`, `HF108-8`, `HF200-8`, `HMF200-8`, `DE250-8`, `DE1085TN-8`, `HD1480T-8`,
`CDX1-1412-8`, `CDX14-3050-8`, `CDX20-3000-8`, `Axi2050-8`, `4590-8`, `2451H-8` are 8 Ω.
`HF146-16`, `DE1090TN-16`, `ND1460A-16`, `4590-16`, `2451J-16` are 16 Ω. Each is a distinct
`identity.variant`; no data is averaged or copied across an impedance boundary. JBL H/J and BMS 8/16
are the plan-required splits.

## Coaxial/multiport refusal

`4590-8` and `4590-16` have `architecture: coaxial_multiport` (separate MF/HF diaphragms, internal
6,300 Hz crossover). `as_compression_driver()` raises `UnsupportedArchitecture`; scalar coupling is
never attempted. `cache_reusable()` also refuses scalar reuse for these.

## Validation

Run from `C:/Users/hunte/Hrns/hornlab-search` with BLAS thread env vars set to 1:

```powershell
.venv\Scripts\python.exe -m compileall -q hornlab_search/driver/catalog.py tests/test_driver_catalog.py
.venv\Scripts\python.exe -m pytest tests/test_driver_catalog.py -q -p no:cacheprovider
```

Result: `compileall` exit 0; `45 passed in 0.37s` (the repo `addopts` plus `-q` hides the count line,
so the explicit summary was captured with `-o addopts=""`; same test set, no test changes). All 18
YAML files load and every expected variant is present.
