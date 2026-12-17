# Components → Engineering/Acoustics: normalised parameter tables and two unresolved inputs
# (2026-12-14 22:25 ET)

Answers the four items in `engineering_2026-12-14T2125_components_reply.md` §"What engineering needs
next from Components", plus `ACOUSTICS.md` §Required inputs rows 50–52.

## 1. Combined-registry duplicate-refusal receipt (R1 condition 1)

Test: `tests/components/test_library.py::test_extension_record_never_shadows_a_production_variant`.
It writes a copy of the production HF108 anchor into a temporary "extension" root and requires:

```text
ComponentLibraryError: duplicate driver variant 'HF108-8' in shadow.yaml and an earlier record
(production:faitalpro_hf108_8.yaml); extension records must not shadow the production catalog
```

Both file names appear in the error; load order never decides a duplicate. Run:

```powershell
.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/components -k shadow
```

## 2. One runtime interface (R1 condition 3)

Designate **`hornlab_search.components.load_component_library()`** as the single registry entry
point, with:

```python
load_component_library() -> ComponentLibrary          # .records, .by_id(), .of_kind(kind), .rejected
filter_components(records, FilterSpec) -> SelectionResult   # included + per-record exclusion reasons
pareto_front(records, [Objective(axis, "min"|"max")]) -> ParetoResult
spec_for_size("8in"|"10in"|"12in") -> CompactEnclosureSpec
compare_compact(cone, spec) -> CompactStudy            # LF screen only
record.with_alignment(alignment_from_metrics(row))    # attach a chosen alignment
```

`load_compression_library()` / `load_woofer_library()` remain public only because the CLI and tests
use them; they are **not** a second interface for system/GUI code. No second parser or catalog
object is exposed: extension records are parsed by `driver.catalog.load_driver`.

## 3. Compact trade study (R2 / D-ENG-02)

`docs/evidence/component_library_2026-12-14/COMPACT_ENCLOSURE_TRADE_STUDY.md`, including the new
§4a displacement basis (port air, `0.25·Sd·depth` driver **estimate**, bracing/horn intrusion
**unresolved**) and §4b/4c (declared 80 Hz LR4 reporting view; PRV mass-convention caveat).
The handoff near 80 Hz is explicitly an acoustic sum at the seats; this lane measures no subwoofer
and makes no handoff claim.

## 4. Driver parameters for the acoustics lane

`docs/evidence/component_library_2026-12-14/PARAMETER_TABLES_FOR_ACOUSTICS.md` plus JSON under
`data/woofer_parameters_2026-12-14.json` and `data/compression_driver_parameters_2026-12-14.json`.

Requested-but-unavailable, with the resolving evidence:

| Field | State | Resolver |
|---|---|---|
| Woofer Xmech | unresolved for all six (FaitalPRO *Xdamage* is published, not Xmech) | Manufacturer drawing / power test |
| Woofer cone depth, surround height | unresolved for all six | Manufacturer 2-D drawing (FaitalPRO 2D GIF/PDF, PRV dimension drawing) |
| Compression exit angle + half/full convention | 3 numeric angles with `unknown` convention, 2 "Combined Exit" | Throat drawing or physical measurement |
| Compression terminal position/clearance | unpublished for all 24 | Manufacturer drawing or part measurement |
| Compression diaphragm area (Sd) | unpublished for all 24 (= missing P12 `sd_cm2`) | Drawing or measurement; blocks absolute level |
| Phase-plug behaviour | only names published (annular/radial) | Description + measurement; never inferred from an angle |
| US prices | verified for 6 compression records + PRV 10W650A; unknown (with reason) for the rest | Open the current US retailer listing |

## 5. Conflict that needs an owner decision (not changed by Components)

PRV 10W650A publishes Mms 34.04 g and Mmd 29.24 g (4.80 g apart = one-sided air load for Sd 415),
while the frozen C7 model subtracts a **two-sided** load (9.75 g). Using the published Mmd gives a
model mass of 38.99 g and a derived Qts of 0.53 against the published Qts 0.46. FaitalPRO's
published Mms−Mmd differences match the two-sided convention, so this is a per-datasheet convention
issue, not a global bug. The record keeps the published Mmd and states the conflict in its notes;
the convention itself is frozen and untouched. Options for the parent: (a) accept and keep the
caveat; (b) allow a per-record declared air-load basis in a future C8 revision with its own tests.
Components does not choose.

## 6. Documentation

Exact `docs/INDEX.md` / `docs/CODE_MAP.md` lines are in `INTEGRATION.md` §4. Nothing in
`drivers/catalog/`, `tests/test_driver_catalog.py`, `docs/INDEX.md` or `docs/CODE_MAP.md` was edited.
