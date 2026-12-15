# Integration instructions Ãƒâ€šÃ‚Â· 14 December 2026

Deliverable 5. Everything here is additive and read-only. Engineering is the sole integrator and Git
writer; nothing in this lane committed, dispatched, installed or restarted anything.

## 1. What the parent gets

```python
from hornlab_search.components import (
    load_component_library,      # 24 compression drivers (18 production + 6 extension) + 6 woofers
    load_compression_library,    # compression drivers only
    load_woofer_library,         # production C8 system catalog + 2 compact candidates
    filter_components, FilterSpec, Objective, pareto_front,
    spec_for_size, compare_compact,
)
```

`ComponentRecord` blocks (identity, interface, cabinet, simulation, calibration, alignment, economics,
mechanical, evidence) are described in `INVENTORY_AND_INTERFACE.md` Ãƒâ€šÃ‚Â§2. The properties the parent is
most likely to bind to the existing discovery architecture:

| Property | Meaning | Typical use |
|---|---|---|
| `record.component_id` | Stable id (variant for CDs, driver stem for woofers) | Join key in discovery/GUI |
| `record.interface.actual_exit_diameter_mm` | Published actual exit, never a nominal inch class | Throat/interface matching |
| `record.interface.angle_is_canonical_scalar` | False unless half/full is published | Refuse throat construction from an unlabelled angle |
| `record.min_crossover_hz` | Published minimum crossover or `None` | Capability filter / warning |
| `record.cabinet.complete_for_installed_bem` | Installed-tier geometry complete | Refuse installed claims |
| `record.evidence.completeness` / `.missing` | Deterministic checklist | Evidence filter and UI "unknowns" list |
| `record.price_usd` / `.price_tier` / `.availability` | Dated economics | Price filters; never an acoustic input |
| `record.identity_key` | Hash over identity + interface + published model only | Cache/identity binding that survives price edits |

## 2. CLI (read-only; writes only with `--out`)

```powershell
.venv\Scripts\python.exe -B -m hornlab_search.components library --kind woofer
.venv\Scripts\python.exe -B -m hornlab_search.components select --kinds compression_driver `
    --max-price 125 --max-xo 1500 --pareto price_usd:min min_crossover_hz:min sensitivity_db:max
.venv\Scripts\python.exe -B -m hornlab_search.components enclosure --driver prv_10w650a --size 10in
.venv\Scripts\python.exe -B -m hornlab_search.components enclosure --driver faitalpro_10pr320 `
    --size 10in --out docs/evidence/component_library_2026-12-14/studies/faitalpro_10pr320__10in.json
```

Observed, 2026-12-14: `library --kind woofer` prints the six woofer rows
(`data/woofer_table.txt`); `select --kinds compression_driver --max-price 75` selects four records
and reports every exclusion with a reason, including `price unknown` (`data/under_75_pareto.json`);
the enclosure command prints the vented/sealed counts, refusals and the max-headroom / flattest rows.

## 3. Tests Engineering should run before integration

```powershell
$env:OMP_NUM_THREADS='1'; $env:OPENBLAS_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'; $env:VECLIB_MAXIMUM_THREADS='1'; $env:HORNLAB_GPU_LOCK='refuse'
.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/components
```

Receipt (`data/pytest_components_receipt.txt`): `53 passed`; JUnit
`errors=0 failures=0 skipped=0 tests=53`.

The change also re-ran the suites that could be affected by new catalog **files** (they are inert but
share directories):

```powershell
.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q tests/test_driver_catalog.py `
  tests/system/test_bass_reference.py tests/system/test_woofer_seed.py tests/test_bassbox.py `
  tests/system/test_teninch_catalog_2026_12_01.py
```

Observed: `149 passed in 82.25s` (`data/pytest_catalog_adjacent_receipt.txt`, JUnit
`data/pytest_catalog_adjacent.xml`). `tests/test_driver_catalog.py` still asserts the production
catalog is exactly the 18 anchors, and `DEFAULT_DRIVER_STEMS` is still the frozen 4-stem tuple.

## 4. Shared documentation lines (Engineering owns these files)

`docs/INDEX.md` ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â add under the evidence/research section:

```text
- [component library + compact enclosure evidence, 2026-12-14](evidence/component_library_2026-12-14/README.md) - read-only joined component records, affordable compression-driver additions, bounded compact NET-volume trade study
```

`docs/CODE_MAP.md` ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â add under the package map:

```text
hornlab_search/components/  read-only component library: companions.py (economics/mechanics schemas), library.py (joined records), selection.py (deterministic filters + Pareto), enclosure.py (bounded compact LF comparison), __main__.py (CLI). Never imported by the search/solver path.
```

## 5. Promotion path for extension records (parent decision, request R1)

The production catalog is a frozen 18-anchor snapshot; `tests/test_driver_catalog.py` asserts
`set(catalog) == EXPECTED_VARIANTS` and `len == 18`. If Engineering wants a new record inside
`drivers/catalog/`:

1. move `drivers/catalog_extensions/<file>.yaml` ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â„¢ `drivers/catalog/<file>.yaml`;
2. add the variant to `EXPECTED_VARIANTS` and the count assertion in `tests/test_driver_catalog.py`
   (deliberate edit, not a weakening);
3. re-run that suite plus `tests/components`.

`load_compression_library` refuses a variant that exists in both roots, so a half-finished move is
caught rather than silently shadowed.

## 6. Explicit non-goals for integration

- Do **not** import `hornlab_search.components` from the search, solver, scoring, campaign, GUI
  evaluation or installed-session path. It is a selection/reporting surface and must stay off the
  hot path.
- Do **not** add `docs/evidence/component_library_2026-12-14/studies/*.json` to any scoring or
  archive input.
- Do **not** treat the shortlist, prices or enclosure rows as product decisions; the claim gates in
  `docs/plan/HORNFAB_INSTALLED_SYSTEM_READINESS_AND_GEOMETRY_2026-12-14.md` Ãƒâ€šÃ‚Â§2 still apply.
- Do **not** edit `drivers/catalog/` (the 18 anchors) as part of integration; extension records are
  separate by design.


