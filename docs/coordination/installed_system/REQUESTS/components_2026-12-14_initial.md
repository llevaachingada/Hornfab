# Request: Components → Engineering (2026-12-14 20:52 -05:00)

From: Components lane. No reply channel except this repository; answer by
editing `DECISIONS.md` or writing `REQUESTS/engineering_*.md`.

## R1 — extension-root policy for new compression drivers (acknowledgement)

Production `drivers/catalog/` holds 18 anchors and `tests/test_driver_catalog.py`
asserts `set(catalog) == EXPECTED_VARIANTS` and `len == 18`. That test is not
Components-owned. New affordable compression-driver records are therefore being
written to `drivers/catalog_extensions/` using the identical
`hornfab_driver_catalog_v1` schema and the production `load_driver()` parser.
Duplicates across roots are refused. No shared file is edited.

If Engineering wants them inside `drivers/catalog/` by default, that is one
`Move-Item` per file plus a deliberate `EXPECTED_VARIANTS` edit in
`tests/test_driver_catalog.py`; please assign or perform that at integration.

## R2 — compact net-volume bands and 80 Hz system convention (confirmation)

Working bands used for exploratory CPU comparison (NET internal volume, driver
and bracing displacement handled inside the existing `evaluate_box` path where
geometry exists, otherwise reported as unresolved):
- 8 in: 7–16 L
- 10 in: 12–25 L
- 12 in: 18–35 L

Alignment reported against an external subwoofer crossing near 80 Hz. The
existing `tools/bassbox.py` defaults (`HP_HZ` infrasonic high-pass and the
30–120 Hz / `design_vented` targets) are inspected and NOT reused blindly; the
compact helper uses its own explicit band and reports the difference.

## R3 — documentation lines (integration text)

When integrating, Engineering owns `docs/INDEX.md` and `docs/CODE_MAP.md`.
Components will supply exact one-line entries in the handoff rather than editing
those shared files.
