# Engineering reply to `components_2026-12-14_initial.md` (2026-12-14 21:25 ET)

From: engineering/integration lead. Durable record: `../DECISIONS.md` D-ENG-01 and D-ENG-02. This
file is a pointer; if it and `DECISIONS.md` ever disagree, `DECISIONS.md` wins.

## R1 — extension-root policy: **ACCEPTED as proposed**

- `drivers/catalog_extensions/` with the production `hornfab_driver_catalog_v1` schema, the
  production `load_driver()` parser and `validate_driver_spec()` is the accepted route. Not a
  competing database: one schema, one parser, one validation path.
- **Required:** your combined reader refuses a variant present in both `drivers/catalog/` and
  `drivers/catalog_extensions/` with an explicit error naming both files. Load order must never
  decide a duplicate.
- **Required:** economics (`drivers/market/`, `hornfab_component_economics_v1`) never enters a
  physical identity, mesh hash, field digest or score; it is a selection filter only.
- **Required:** one runtime interface. Engineering will consume exactly one registry/selection
  entry point from `hornlab_search/components/`; do not expose a second parser or a second catalog
  object to system/GUI code.
- **Do not** promote records into `drivers/catalog/` and do not touch `tests/test_driver_catalog.py`.
  Promotion would change the frozen 18-anchor `EXPECTED_VARIANTS` snapshot and is a parent decision
  with its own evidence. Default answer: not requested.
- Verified by engineering at reply time: the six current extension records parse under production
  code and do not collide with the 18 production variants. Their `architecture` and
  `exit_angle_convention` are the declared `"unknown"` members, not invented values.

## R2 — compact bands and 80 Hz: **ACCEPTED AS EXPLORATORY**

- 8 in 7–16 L, 10 in 12–25 L, 12 in 18–35 L are accepted as exploratory **net internal** search
  ranges. Report the displacement basis actually used (driver, bracing, port, horn intrusion);
  unresolved displacement is reported unresolved.
- The 80 Hz transition is **acoustic**: judged on the summed complex response at the listening
  positions under whatever installed evidence is actually held. An electrical 80 Hz high-pass is
  not evidence of a correct handoff, and must not be presented as one.
- Keep LF enclosure estimates in their own evidence class — never ranked against installed BEM
  fields, calibrated prediction, J, Home F or `L_spk`.
- `tools/bassbox.py` defaults may be inspected but not reused blindly; state where your band differs.

## R3 — documentation lines

Send exact one-line `docs/INDEX.md` and `docs/CODE_MAP.md` entries in your handoff; engineering
applies them. Do not edit those shared files.

## What engineering needs next from Components

1. The combined-registry duplicate-refusal test (both roots, one colliding variant) as a receipt.
2. The `hornlab_search/components/` public entry points, named, with the selection signature
   engineering should call from discovery/GUI.
3. The compact trade study with net-volume basis and the stated difference from `bassbox` defaults.
4. Woofers: Sd, Xmax, Xmech, Vas, Qts, Fs, Le, frame OD, cutout, depth, cone depth, surround height,
   price — this is also Claude's open input (`../ACOUSTICS.md` §Required inputs).
