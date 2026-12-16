# Components lane status

- **Last updated:** 2026-12-15 (X08 875/900 Hz LR8 driver check added; component package unchanged)
- **Committed:** `1e79ffcc` on `task/rev55-sci-2026-12-11`, pushed to origin (Components paths + docs only; no shared-code hunk, no evidence from another lane).
- **Current state:** READY_FOR_INTEGRATION (component package, unchanged)
- **Measurement lane (2026-12-15):** EVIDENCE_READY — research-only acquisition and digitization;
  no production file, catalog, GPU or Git change.

## Measurement evidence pass 2026-12-15

Root: `docs/research/compression_driver_measurements_2026-12-14/` (committed `60726356`).

Delivered:

- `data/ACQUISITION_LEDGER.csv` — 155 acquisition attempts (153 stored) with URL, HTTP status,
  SHA-256, category and a "private reference copy only" licence note.
- `MEASUREMENT_CONDITIONS.md` — horn, level, distance, calibration and comparability for every
  source; the four acoustic loads (PWT, WGP14-25, 90x60, 60x50) are kept separate.
- `DIGITIZATION_METHOD.md` + per-source ledgers — method, axis calibration and validation. Voice
  Coil impedance reproduces the printed extrema (6.99 vs 7.06 Ω at 4.73 kHz; 8.16–8.23 vs 8.36 Ω
  at 8.7 kHz). The PRV axis ladders were confirmed by an independent vision pass.
- `CROSSOVER_FEASIBILITY_MATRIX.md` — 800/900/1000/1200/1500/1600 Hz verdicts from published
  minimum crossovers; lowest-rated here are Faital HF1440 (700 Hz), BMS 4550 (800 Hz) and 18 Sound
  ND1460A (800 Hz); RCF CD350 stays UNKNOWN.
- `SOURCE_MODEL_COMPARISON.md` — same-driver PWT vs horn adds ~+5.7 dB for both Celestion drivers;
  Voice Coil 5530ND is 3.5 dB below the maker's 90x75 claim on a 60x50 horn. No universal scalar.
- `MECHANICAL_INPUTS.md` — Faital woofer bolt circles/cutouts/depths/NET volumes verified from the
  product pages; B&C 8MBX51 gaps resolved from the primary page.

Digitized CSVs in `data/digitized/`: Voice Coil DH450-8 and 5530ND SPL + loaded/free impedance;
FaitalPRO HF108, HF1440, HF146 SPL + impedance; Celestion CDX1-1720 and 1425 PWT/horn SPL +
impedance; PRV D290Py-B SPL + impedance; RCF CD350 SPL (impedance withheld — the trace maps to
2.4–27 Ω against the printed 6.5 Ω minimum).

Not done: BMS and 18 Sound datasheet chart panels, and the Voice Coil distortion panels, are
acquired and hashed but not digitized. RCF CD350 SPL is digitized; its impedance trace is withheld
(scale conflict above). No phase was reconstructed; no T/S fit; no price re-verification. Request
with details: `REQUESTS/components_2026-12-15_measurement_evidence.md`. Evidence package committed
and pushed as `60726356` (`docs/CONTINUITY.md`/`ISSUES.md`/`INDEX.md` updated in the same commit).

## X08 driver check — 875/900 Hz at LR8 (senior handoff 2026-12-15T21:18)

Scope: existing 25.4 mm evidence only; no purchase, no new acquisition, no catalog change. The
proposed acoustic slope in the senior replay is **LR8** (48 dB/oct). That is steeper than every
maker slope printed below (12–18 dB/oct), so a maker minimum written "@12 dB/oct" is conservative
in thermal terms at LR8 — but the driver must still deliver at 875–900 Hz, where its horn-loaded
response is already falling. The senior replay's horn gains (+3.71 dB at 875 Hz, +3.92 dB at
900 Hz) are normalized ideal-source branch gains; for a real driver they stack on top of the
driver's own low-band deficit, which is the headroom test below. Axis: horn axis 79 mm above the
cabinet top, +80 mm foremost projection (freestanding; front-projection overlap with the cabinet
is not penetration).

| Candidate (25.4 mm unless noted) | Published minimum (slope) | SPL at 875 / 900 Hz (load, normalisation) | Deficit vs 2–4 kHz mean | Loaded Z at 875–900 | Power / sensitivity | Mounting (OD × depth, pattern) | 875 Hz | 900 Hz |
|---|---|---|---|---|---|---|---|---|
| **BMS 4550** | **800 Hz (slope not printed)** | not digitized — datasheet plots acquired, not extracted | unknown | not digitized | 80 W AES / 450 W peak; 113 dB (1 W/1 m, CD 90/75) | 123 × 52 mm; 2×M6 180° on 76.2 mm; 2.25 kg | CONDITIONAL | CONDITIONAL |
| PRV D290Py-B | 1000 Hz @12; **900 Hz @18** | 104.4 / 104.6 dB (WGP14-25, 2.83 V/1 m) | −4.8 / −4.5 dB | ~10 Ω (benign) | 90 W nom. / 180 W prog.; 109 dB | 120 × 64 mm; 2/3×M6 on 76.2/61.1 mm | UNSUPPORTED (below 900 floor) | PLAUSIBLE |
| BMS 5530ND | 1000 Hz (slope n/p) | 104.2 / 104.7 dB (LTH102 60×50, 2.83 V/1 m, Voice Coil) | −7.2 / −6.7 dB | 10.1–10.5 Ω (benign) | 80 W AES / 450 W peak; 113 dB on 90×75 | 72 × 35 mm; 3×M5 120° on 57.15 mm | EXPLORATORY (below rating) | EXPLORATORY (below rating) |
| B&C DH450-8 | 1000 Hz, 2nd order+ | 100.5 / 101.3 dB (ME10v2 90×60, cutoff 1500 Hz, 2.83 V/1 m) | −9.0 / −8.2 dB | 23.5 / 20.8 Ω (near-vertical segment) | 80 W cont.; 109 dB | compact (see MECHANICAL_INPUTS.md) | UNSUPPORTED on ME10v2 evidence | UNSUPPORTED on ME10v2 evidence |
| RCF CD350 | not published (range floor 1200 Hz) | 106.5 / 107.1 dB (load not printed, 1 W/1 m axis) | −1.2 dB | withheld (scale conflict) | 50 W AES; 108 dB | 102 × 50 mm; 4×M6 90°; **25 mm exit** | UNSUPPORTED | UNSUPPORTED |
| Excluded: Faital HF108 (1300), 18 Sound HD1050 (1400 @12), Celestion CDX1-1720 (1500 @12), CDX1-1425 (2500 @12) | — | — | — | — | — | — | NO | NO |

Headroom (deficit + senior normalized gain, i.e. drive above the driver's own passband needed at
the crossover point): PRV ≈ 8.5 dB at 875 / 8.4 dB at 900; 5530ND ≈ 10.9 / 10.6 dB; DH450-8 ≈
12.7 / 12.1 dB plus its impedance spike; BMS 4550 unknown. No candidate has a digitized
max-output or distortion curve at 875–900 Hz at the required level — the Voice Coil distortion
panels exist only at 104 dB/1 m and are not digitized — so every verdict here is L1 magnitude
evidence, not mounted validation.

Mounting at 79 mm axis height: flange radius 61.5 mm (4550), 60 mm (D290Py-B), 36 mm (5530ND)
all stay above the cabinet-top plane in front projection, and at +80 mm foremost projection none
penetrates the cabinet. The real interface is the X08 throat flange: the three patterns above
(2×M6 180°, 2/3×M6, 3×M5 120°) differ, so at most one bolts on directly; the X08 pattern and any
adapter are **unknown** in the evidence on file. Rearward depth (52 / 64 / 35 mm) and terminal
clearance are likewise unrecorded against the X08 throat position. The BMS 4550 is also the
heaviest (2.25 kg).

**Strongest practical candidate: BMS 4550** — the only 25.4 mm driver here whose maker
recommends 800 Hz, i.e. rated above both target frequencies, with 80 W AES / 450 W peak and
113 dB sensitivity for headroom. PRV D290Py-B is the measured-evidence fallback at 900 Hz only
(printed 900 Hz @18 dB/oct; LR8 is steeper; smallest measured deficit; benign impedance).

Explicit unsupported points: BMS 4550 output and impedance **at 875–900 Hz** (rating only, no
extracted curve); PRV at 875 Hz (below its printed floor); 5530ND and DH450-8 at both frequencies
(below their 1000 Hz ratings, large measured deficits); RCF CD350 at both (no published minimum,
withheld impedance, 25 mm vs 25.4 mm exit mismatch).

Remaining uncertainties: X08 throat flange pattern/adapter and rear clearance; X08's own acoustic
cutoff/loading at 875–900 (every deficit above is on a different horn); digitizing the already
acquired BMS 4550 datasheet plots (CD 90/75 SPL, in-tube impedance) would close the cheapest gap
and needs no new acquisition.

- **Assignment:** Temporary HornFab component-library and compact enclosure implementation lead
  (component catalog records, component-specific research evidence, isolated component adapters,
  compact enclosure CPU comparison helpers, dedicated tests). Supports compact affordable active
  two-way home stereo mains with an external subwoofer near 80 Hz. Bass reflex first. No HF1440
  product assumption.

## Deliverables (all completed)

1. Inventory and interface proposal â€” `docs/evidence/component_library_2026-12-14/INVENTORY_AND_INTERFACE.md`
2. Early affordable compression-driver shortlist â€” `.../AFFORDABLE_COMPRESSION_DRIVER_SHORTLIST.md`
3. Verified incremental catalog additions â€” six YAML records under `drivers/catalog_extensions/`
4. Compact woofer/cabinet trade study â€” `.../COMPACT_ENCLOSURE_TRADE_STUDY.md` + `studies/*.json`
5. Tested CPU selection helpers + integration instructions â€” `.../INTEGRATION.md`
6. File list, receipts and gaps â€” `.../README.md` + this file
7. Normalised parameter tables for the acoustics lane â€” `.../PARAMETER_TABLES_FOR_ACOUSTICS.md`
   (+ `.../data/woofer_parameters_2026-12-14.json`, `.../data/compression_driver_parameters_2026-12-14.json`)

## Files owned and created (all additive; nothing tracked was modified)

```
hornlab_search/components/__init__.py
hornlab_search/components/__main__.py
hornlab_search/components/companions.py
hornlab_search/components/library.py
hornlab_search/components/selection.py
hornlab_search/components/enclosure.py
tests/components/test_companions.py
tests/components/test_library.py
tests/components/test_selection.py
tests/components/test_enclosure.py
tests/components/test_cli.py
drivers/catalog_extensions/  (bc_de10_8, bc_de160_8, celestion_cdx1_1010_8,
                              celestion_cdx1_1425_8, prv_d2200ph_8, prv_d290pyb_8)
drivers/market/economics_us_2026-12-14.yaml
drivers/market/mechanical_us_2026-12-14.yaml
examples/systems/driver_ts/{faitalpro_8pr155,prv_10w650a}.yaml
examples/systems/driver_geometry/{faitalpro_8pr155,prv_10w650a}.yaml
docs/evidence/component_library_2026-12-14/**  (README, 4 reports, INTEGRATION, data/, studies/)
docs/coordination/installed_system/COMPONENTS.md
docs/coordination/installed_system/REQUESTS/components_*.md  (initial, handoff, parameter tables)
```

Not written: `drivers/catalog/` (18 anchors), `tests/test_driver_catalog.py`, any
`hornlab_search/driver|system|meh/*`, `tools/bassbox.py`, `system/woofer_seed.py`, GUI, config,
campaign, scoring, installed solver, `docs/INDEX.md`, `docs/CODE_MAP.md`.

## Test receipts (production `.venv`, reduced-capability offline lane, no GPU)

- `tests/components`: **53 passed**; JUnit `errors=0 failures=0 skipped=0 tests=53`
  â†’ `docs/evidence/component_library_2026-12-14/data/pytest_components_receipt.txt|.xml`
- Catalog-adjacent suites (`test_driver_catalog`, `test_bass_reference`, `test_woofer_seed`,
  `test_bassbox`, `test_teninch_catalog_2026_12_01`): **149 passed in 82.25s**
  â†’ `.../data/pytest_catalog_adjacent_receipt.txt|.xml`
- `python -m compileall hornlab_search/components tests/components`: exit 0.

## Key results the parent needs

- Production catalog still exactly 18 anchors; `DEFAULT_DRIVER_STEMS` still the frozen 4-stem tuple;
  new records parse through the same schema/validator in an additive extension root with
  cross-root duplicate refusal.
- 6 affordable compression drivers added with dated US prices (or a written unknown): D290Py-B-8,
  D2200Ph-8, DE10-8, DE160-8, CDX1-1010-8, CDX1-1425-8. None has a published exit-angle convention,
  P12 parameters, phase-plug description or terminal clearance â€” all recorded as unknown.
- 2 compact woofer records added (FaitalPRO 8PR155 complete; PRV 10W650A complete with price);
  installed-tier geometry still refused for every woofer (cone depth/surround/dust cap/mounting
  depth unpublished).
- Bounded enclosure comparison: 8 in 7â€“16 L, 10 in 12â€“25 L, 12 in 18â€“35 L; tuning 35â€“80 Hz; port
  30â€“90 cmÂ²; 18 mm walls; declared 400Ã—450Ã—500 mm exploration envelope. Reference alignments:
  10PR320 20â€“25 L / Fb 50â€“65 Hz and 12PR320 29â€“35 L / Fb 50 Hz; budget alternative PRV 10W650A
  20â€“25 L / Fb 57.5 Hz. Small boxes tuned near 80 Hz cannot cross at 80 Hz.

## Current blockers

None for this lane.

## Required inputs / decisions from other lanes

- **Engineering:** R1 accepted (D-ENG-01) and R2 accepted as exploratory (D-ENG-02) â€” answered in
  `REQUESTS/engineering_2026-12-14T2125_components_reply.md`. Still open for Engineering: add the two
  documentation lines in `INTEGRATION.md` Â§4, and decide whether any extension record should ever be
  promoted (default answer: no).
- **Acoustics:** parameter tables delivered in `PARAMETER_TABLES_FOR_ACOUSTICS.md` (answer to
  `ACOUSTICS.md` rows 50â€“52). The blocking unknowns are exit-angle convention, phase-plug
  construction, terminal position, diaphragm area (CD Sd), woofer Xmech, cone depth/surround height
  â€” each needs a manufacturer drawing or a measurement, which is a purchase/measurement decision, not
  a code change.
- **Open decision (parent):** PRV 10W650A publishes a one-sided air-load convention while the frozen
  C7 model subtracts a two-sided load; derived Qts 0.53 vs published 0.46. Recorded, not "fixed".
  Options in `REQUESTS/components_2026-12-14T2225_parameter_tables.md` Â§5.

## Next independently executable work (not started; needs parent scope)

1. Second compression-driver batch: 18 Sound HD1050 spec PDF, FaitalPRO HF104/HF106, Beyma CD14Nd,
   Dayton/Peerless 1 in drivers (manufacturer datasheets only; prices must be re-verified).
2. A 12-inch budget woofer record (Dayton DS315-8 T/S verified; cutout/depth unpublished â†’
   blocked on a dimensioned drawing).
3. Passive-radiator model: requires a defensible loss/inertance model decision before any estimate.
4. Port-noise/compression screen: needs a model decision, not a default.


## Independent measurement research assignment — 2026-12-14
Previous implementation status remains **READY_FOR_INTEGRATION**. Separate research status: ACTIVE. Owner scope: public compression-driver measurement acquisition, CPU-only evidence and model-method review; no purchases, Git, GPU or production edits. Exclusive root: `docs/research/compression_driver_measurements_2026-12-14/`. Early request published: `REQUESTS/components_2026-12-14_compression_measurements_initial.md`.

### Measurement research readout — 2026-12-14
Research status: **INITIAL_PASS_DELIVERED / ACQUISITION_INCOMPLETE**. Previous implementation state unchanged: **READY_FOR_INTEGRATION**. Ten research files in `docs/research/compression_driver_measurements_2026-12-14/`: 35-model discovery inventory and 38-source manifest with explicit access/evidence levels; candidate methods, crossover and source geometry, shortlist and validation protocol. See `REQUESTS/components_2026-12-14_compression_measurements_readout.md`. No original complex data, source byte hashes, chart digitization or commercial validation acquired; no production edits, installations, GPU, purchases or Git mutations. Remaining raw-data acquisition, exact reference geometry, multi-level output and broader international searches unresolved. No model declared exhausted.
