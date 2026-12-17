# Existing component inventory and interface proposal · 14 December 2026

Deliverable 1 of the Components lane. Read-only inspection; no shared file edited.

## 1. Every existing component representation

| # | Location | Schema / loader | Contents | Consumed by |
|---|---|---|---|---|
| 1 | `drivers/catalog/*.yaml` (18 files) | `hornfab_driver_catalog_v1`, `hornlab_search/driver/catalog.py` (`load_driver`, `load_catalog`, `validate_driver_spec`) | Published compression-driver identity, exit interface, P12 model (published/fitted/assumed/unavailable), limits | Report-only driver coupling layer (lane D reads `InterfaceSpec`); tests `tests/test_driver_catalog.py` |
| 2 | `hornlab_search/driver/compression.py` | `CompressionDriver` + `driver_fields()` | P12 lumped driver model (`drive`, `max_spl_db`, complex diagnostics) | `catalog.as_compression_driver`; report tools |
| 3 | `examples/drivers/*.yaml` (20 files) | C8-ish template parsed by `meh.drivers.load_cone` | Loudness-report drivers (`cone` mid, some compression) | `tools/loudness_report.py` |
| 4 | `examples/systems/driver_ts/*.yaml` (19 + 2 new) | C8 cone schema, `meh.drivers.load_cone` | Sourced woofer T/S + basic mounting dims | `system/woofer_seed.load_driver_catalog` → `evaluate_box`, `bass_reference`, `tools/bassbox.py`, discovery/GUI catalog |
| 5 | `examples/systems/driver_geometry/*.yaml` (19 + 2 new) | Additive system geometry schema (`system/drivers.py` helpers) | `measured_by`, `cutout_mm`, `frame_od_mm`, `depth_mm`, `sourced_from` | `woofer_seed` geometry completeness; installed-tier refusal |
| 6 | `hornlab_search/meh/drivers.py` | `ConeDriver` (C8), `CDSource` | SI cone model + driver catalogue loader | `bassbox`, `meh`, `bass_reference` |
| 7 | `tools/bassbox.py` (765 lines) | `Box`, `Cabinet`, `State`, `evaluate`, `max_spl`, `box_dimensions_mm`, `design_*` | Lumped sealed/vented model, DSP block, limits, design search | `bass_reference` loads it **by path** (no second model) |
| 8 | `hornlab_search/system/bass_reference.py` (848 lines) | `feasible_boxes`, `BoxPoint`, `VentedBoxRanges`, port end-condition variants, physical-vs-effective length, displacement models | The enclosure *contract* between search and the box tool | Discovery, seed screen, installed builder |
| 9 | `hornlab_search/system/woofer_seed.py` (1727 lines) | `load_driver_catalog` → `DriverEntry` (file hashes, missing fields), `evaluate_box`, placement, seed screen | Sourced woofer catalog loader + LF screening | Discovery, seed screen |
| 10 | `docs/research/COMPRESSION_DRIVER_LIBRARY_2026-10-28.md` (628 lines) | Free-text research + YAML blocks | Eight budget candidates (PRV D4400Ti, D3500TiH-Nd, Eminence PSD3006-8, Beyma CD14Nd, B&C DE85/DE82, Celestion CDX14-3040, FaitalPRO HF200 …) | **Nothing** (not loaded; `[retail]` prices from 2026-10-28) |
| 11 | `docs/evidence/throat_loading_coupling_2026-11-27/driver_catalog/` | `provenance.csv` (315 rows) + `README.md` | Per-field condition/source/date/grade for the 18 anchors; records the HD1480T crossover conflict and the deliberate nulls | Human review of the catalog |

### Duplicate and partial representations found

- `examples/drivers/faital_8pr155.yaml` and `examples/systems/driver_ts/faitalpro_8pr155.yaml` are the
  same driver. The first is a loudness-report stub that **fails** `load_cone`
  (`missing required key(s) ['p_aes_w', 'cutout_mm', 'depth_mm']`); the second is the complete C8
  record added here. Both point at the same manufacturer page. Deleted/merged: **not** — that is
  another lane's file; the duplication is recorded here and in the record note.
- T/S and geometry are deliberately split (4/5) for the same driver. Not a duplicate.
- The research document's YAML blocks for HF200, DE85, DE82, CP800/Ti, BMS 4592-MID, RCF ND850 and
  Beyma CD14Nd duplicate or extend catalog anchors but are loaded by nothing and carry no
  provenance columns. Treated as leads only.
- No woofer record carries a price, replacement part or body-OD field anywhere in the repository;
  no compression record carries price or body dimensions. These are genuine schema gaps, not
  duplicates.

### Capability gaps confirmed in code

| Gap | Evidence |
|---|---|
| Prices/availability/replacement parts | Absent from both schemas; `_TOP_KEYS`/`_IDENTITY_KEYS` reject them |
| Body OD / depth / terminal clearance | Absent from `hornfab_driver_catalog_v1`; C8 stores only cutout/frame/depth |
| Exit angle convention | Field exists; every added driver has `unknown`; FaitalPRO combined-exit entries are not scalar angles |
| Installed geometry | Every woofer record is missing `cone_depth_mm`, `surround_width_mm`, `dust_cap_diameter_mm`, `mounting_depth_behind_baffle_mm` → `supports_installed_exterior_bem` false for all |
| Measured transfer | No catalog driver has a measured or coupled complex terminal transfer |
| Passive radiator | No model anywhere; `bass_reference` implements vented/sealed only |
| Port noise / compression | Explicitly out of scope in `bass_reference` docstring |
| Default membership | `woofer_seed.DEFAULT_DRIVER_STEMS` is a frozen 4-stem tuple (asserted by `tests/system/test_teninch_catalog_2026_12_01.py`); 15 of the 19 pre-existing woofer records are inert by default |

## 2. Interface proposal (implemented in `hornlab_search/components/`)

One immutable `ComponentRecord` per identity with **separate blocks** — the parent asked for these to
stay distinguishable, and none of them may leak into another:

| Block | Field | Notes |
|---|---|---|
| Identity | `component_id`, `manufacturer`, `model`, `variant`, `impedance_ohm`, `registry` (`production`/`extension`/`system_catalog`) | `identity_key` = SHA-256 of identity + interface + published/fitted/assumed model. **No price, body or alignment data** |
| Mechanical interface | `interface` (`MechanicalInterface`): nominal exit, actual exit diameter, published angle, convention, adaptation throat, mounting, `unresolved[]`, `angle_is_canonical_scalar` | A published angle with an unstated convention is *not* scalar; nothing is halved or doubled |
| Mechanical body | `mechanical` (`MechanicalRecord` companion): body OD, body depth, weight, terminal clearance | Additive companion; null = unpublished |
| Simulation source | `simulation` (`SimulationSource`): kind (`p12_lumped`/`ts_lumped`), published/fitted/assumed, unavailable, complete, model_available + reason | `as_compression_driver()` behaviour is surfaced, not bypassed |
| Calibration completeness | `calibration` (`CalibrationStatus`): measured terminal transfer, coupled network evidence, status, reason | Absent for every shipped record; nothing pretends otherwise |
| Cabinet physical geometry | `cabinet` (`CabinetGeometry`): cutout, frame OD, mounting depth, `complete_for_installed_bem`, missing fields | Feeds `bassbox.box_dimensions_mm` only when published |
| LF alignment | `alignment` (`LowFrequencyAlignment`), only ever set from a production `BoxPoint` | Never invented; `None` means "not resolved" |
| Economics | `economics` (`EconomicsRecord`): USD price, tier, availability, retailer, SKU, source, observation date, evidence grade, replacement part, unverified reason | Dated, evidence-graded, optional |
| Evidence quality | `evidence` (`EvidenceReport`): grade, present/missing/required lists, `completeness` | Deterministic checklist, not a score |

### Registry policy (needs Engineering acknowledgement — request R1)

The production catalog is a frozen 18-anchor snapshot asserted by `tests/test_driver_catalog.py`
(`set(catalog) == EXPECTED_VARIANTS`, `== 18`). New records therefore live in
`drivers/catalog_extensions/` and are parsed by the **same** `load_driver()` and validated by the
same `validate_driver_spec()`. Duplicate variants across roots are refused
(`extension records must not shadow the production catalog`), so there is one registry semantics,
not two. Promoting a record into the default catalog is a parent decision: move the YAML and edit
`EXPECTED_VARIANTS` deliberately.

### Deliberate refusals the interface keeps

- `as_compression_driver()` still raises `DriverModelIncomplete` for every new record and
  `UnsupportedArchitecture` for the BMS coaxial anchors.
- `require_resolved_exit_angle` excludes **all 24** compression records: no record has a published
  half/full convention. That is the honest state, not a filter bug.
- An unknown price is excluded from price ceilings and from the Pareto price axis with a reason; it
  is never treated as zero or as "cheap".
