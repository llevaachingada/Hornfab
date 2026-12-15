# Handoff: Components Ã¢â€ â€™ Engineering (2026-12-14 21:20 -05:00)

State: **READY_FOR_INTEGRATION**. All work is additive; no tracked file was modified, so there is
nothing to merge Ã¢â‚¬â€ only new paths to review and (optionally) document.

## 1. What to review (new paths only; no tracked file was modified)

```
hornlab_search/components/{__init__,__main__,companions,library,selection,enclosure}.py
tests/components/{test_companions,test_library,test_selection,test_enclosure,test_cli}.py
drivers/catalog_extensions/{prv_d290pyb_8,prv_d2200ph_8,bc_de10_8,bc_de160_8,celestion_cdx1_1010_8,celestion_cdx1_1425_8}.yaml
drivers/market/{economics_us_2026-12-14,mechanical_us_2026-12-14}.yaml
examples/systems/driver_ts/{faitalpro_8pr155,prv_10w650a}.yaml
examples/systems/driver_geometry/{faitalpro_8pr155,prv_10w650a}.yaml
docs/evidence/component_library_2026-12-14/**            (README + 4 reports + INTEGRATION + data/ + studies/)
docs/coordination/installed_system/COMPONENTS.md
docs/coordination/installed_system/REQUESTS/components_2026-12-14_initial.md
docs/coordination/installed_system/REQUESTS/components_2026-12-14_handoff.md
docs/coordination/installed_system/REQUESTS/components_2026-12-14T2225_parameter_tables.md
```

## 2. Exact validation commands and observed results

```powershell
cd C:/Users/hunte/Hrns/hornlab-search
$env:OMP_NUM_THREADS='1'; $env:OPENBLAS_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'; $env:VECLIB_MAXIMUM_THREADS='1'; $env:HORNLAB_GPU_LOCK='refuse'
.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/components
```

```text
...................................................                      [100%]
53 passed
```

JUnit: `errors="0" failures="0" skipped="0" tests="53"` (saved).

```powershell
.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_driver_catalog.py `
  tests/system/test_bass_reference.py tests/system/test_woofer_seed.py `
  tests/test_bassbox.py tests/system/test_teninch_catalog_2026_12_01.py
```

```text
........................................................................ [ 48%]
........................................................................ [ 96%]
.....                                                                    [100%]
149 passed in 82.25s (0:01:22)
```

```powershell
.venv\Scripts\python.exe -B -m compileall -q hornlab_search/components tests/components
# exit 0
```

## 3. Decisions requested

- **R1 (already requested 20:52):** extension-root policy acknowledged? The production catalog is
  still exactly 18 anchors and `tests/test_driver_catalog.py` is untouched. Promotion of an
  extension record is one `Move-Item` + a deliberate `EXPECTED_VARIANTS` edit by Engineering.
- **R2:** confirm the exploration bands (8 in 7Ã¢â‚¬â€œ16 L, 10 in 12Ã¢â‚¬â€œ25 L, 12 in 18Ã¢â‚¬â€œ35 L), tuning 35Ã¢â‚¬â€œ80 Hz
  and the 400 Ãƒâ€” 450 Ãƒâ€” 500 mm external envelope used for refusal counting. These are declared
  exploration limits, not product laws.
- **R3:** add the two documentation lines from `INTEGRATION.md` Ã‚Â§4 to `docs/INDEX.md` and
  `docs/CODE_MAP.md` Ã¢â‚¬â€ Components did not edit those shared files.

## 4. Integration cautions

- Do **not** import `hornlab_search.components` from search / solver / scoring / campaign / GUI /
  installed-session paths. It is a selection and reporting surface only.
- Do **not** feed `studies/*.json` into any score or archive.
- Do **not** treat prices, shortlist entries or LF rows as product approvals; installed plan Ã‚Â§2 claim
  gates still apply.
- The two new `examples/systems` records are **inert by default**: `DEFAULT_DRIVER_STEMS` is
  unchanged and still asserted by `tests/system/test_teninch_catalog_2026_12_01.py`. Using them
  requires passing them as stems (Components does this in `load_woofer_library`).

## 5. Where the science lives

- `docs/evidence/component_library_2026-12-14/INVENTORY_AND_INTERFACE.md` Ã¢â‚¬â€ what existed, what was
  duplicated, what the schema cannot express, and the interface.
- `.../AFFORDABLE_COMPRESSION_DRIVER_SHORTLIST.md` Ã¢â‚¬â€ priced shortlist, the six verified records with
  every unknown named, and the leads that were **not** catalogued with the reason.
- `.../COMPACT_ENCLOSURE_TRADE_STUDY.md` Ã¢â‚¬â€ bassbox default audit, method, per-volume tables,
  operating scenarios, explicit non-claims.
- `.../INTEGRATION.md` Ã¢â‚¬â€ API, CLI, tests, doc lines, promotion path, non-goals.


