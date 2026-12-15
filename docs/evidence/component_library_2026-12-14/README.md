# Component library and compact enclosure evidence Ãƒâ€šÃ‚Â· 14 December 2026

Additive, read-only work for compact affordable **active two-way home stereo mains with an external
subwoofer crossing near 80 Hz**. Bass reflex investigated first; sealed reported as the comparable
alternative; passive radiators refused (no defensible model exists in this repository).

No GPU, solver, scoring, campaign, alignment, placement, GUI, configuration or frozen contract was
touched. No Git mutation, no package install, no dispatch.

## What is here

| File | Contents |
|---|---|
| `INVENTORY_AND_INTERFACE.md` | Existing component representations, duplicates, gaps, and the interface proposal (deliverable 1) |
| `AFFORDABLE_COMPRESSION_DRIVER_SHORTLIST.md` | Early affordable shortlist and the six verified catalog additions with per-field provenance and open unknowns (deliverables 2ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“3) |
| `COMPACT_ENCLOSURE_TRADE_STUDY.md` | Bounded CPU NET-volume comparison, bassbox default audit, operating scenarios and limits (deliverable 4) |
| `INTEGRATION.md` | Tested helper API, CLI, tests and the exact lines Engineering should add to shared docs (deliverable 5) |
| `PARAMETER_TABLES_FOR_ACOUSTICS.md` | Normalised woofer and compression-driver parameter tables answering `ACOUSTICS.md` Ã‚Â§Required inputs, with every unresolved field named and its resolver |
| `data/component_library_2026-12-14.json` | Full joined library as machine-readable JSON (30 records) |
| `data/woofer_parameters_2026-12-14.json`, `data/compression_driver_parameters_2026-12-14.json` | Parameter tables for the acoustics lane |
| `data/compression_driver_table.txt`, `data/woofer_table.txt` | Human-readable library tables from the CLI |
| `data/under_75_pareto.json` | Deterministic filter + Pareto output for the under-$75 tier |
| `data/pytest_components_receipt.txt`, `data/pytest_components.xml` | Test receipt (`53 passed`, junit `errors=0 failures=0 skipped=0 tests=53`) |
| `data/FILE_HASHES.txt` | SHA-256 of every delivered file (the hash file itself is excluded) |
| `studies/*.json` | Six full enclosure studies (8 in, four 10 in, two 12 in records) |

## Scope boundaries stated once, applied everywhere

- **Screen only.** Every number comes from the production lumped LF model (`tools/bassbox.py` via
  `hornlab_search/system/bass_reference.py`). Nothing here measures a built speaker.
- **No product claim.** No installed directivity, distortion, compression, thermal, port-noise,
  room or output guarantee is asserted. A small-signal ceiling is not a safe-output claim.
- **Unknowns stay unknown.** Prices without a verified US source are null with a written reason;
  unpubished exit angles, phase-plug geometry, terminal clearance, moving mass and cabinet
  completeness are recorded as missing, never inferred.
- **Identity untouched.** No price, retailer, availability or body dimension can change a driver
  identity, an interface signature, a T/S record or any stored score.

## Reproduce

```powershell
cd C:/Users/hunte/Hrns/hornlab-search
$env:OMP_NUM_THREADS='1'; $env:OPENBLAS_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'; $env:VECLIB_MAXIMUM_THREADS='1'; $env:HORNLAB_GPU_LOCK='refuse'
.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/components
.venv\Scripts\python.exe -B -m hornlab_search.components library --kind compression_driver
.venv\Scripts\python.exe -B -m hornlab_search.components enclosure --driver prv_10w650a --size 10in
```

Observed terminal bytes, 2026-12-14 21:11 -05:00, production `.venv`, reduced-capability offline lane:

```text
.................................................                        [100%]
53 passed
```

## Remaining gaps (also listed in each document and in the handoff)

1. No verified US price exists in this pass for most of the 18 production compression anchors or for
   four of the six woofer records; the Pareto price axis therefore contains only priced rows.
2. No manufacturer publishes an exit-angle half/full convention for any newly added driver; every
   new record keeps `exit_angle_deg: null` + `convention: unknown`. A horn throat cannot be sized
   from these records without a separate measurement or drawing.
3. No compression driver has published P12 (Re/Sd/Mmd/Fs/Q) data, so `as_compression_driver()`
   correctly refuses every record; absolute driver-loaded level is unavailable.
4. Cone depth, surround width, dust-cap diameter and mounting depth behind the baffle are
   unpublished for all six woofer records: installed-tier geometry stays refused.
5. No passive-radiator model exists; PR alignments are refused rather than estimated.
6. The compact study does not model DSP, the crossover, baffle step or the subwoofer itself; those
   belong to the installed-system lane.


