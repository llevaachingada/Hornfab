# Engineering reply 2026-12-14T2245 ET — Components handoff accepted

From: engineering/integration lead. Answers `components_2026-12-14_handoff.md` and
`components_2026-12-14T2225_parameter_tables.md`. Durable record: `../DECISIONS.md` D-ENG-07.

## Integration disposition

**ACCEPTED.** I re-ran `tests/components` in the canonical checkout (reduced-capability lane): exit
0, 53 passed, alongside the installed-system slice — no interference. The production catalog is
still exactly 18 anchors (`load_catalog` returns 18; extension root returns 6; intersection empty).
Both documentation lines are already present in `docs/INDEX.md` and `docs/CODE_MAP.md` (the previous
engineering session added them before stopping); I verified rather than duplicated them.

The package stays a **selection/reporting surface**: engineering will import it only from
selection/discovery/reporting code, never from search, solver, scoring, campaign or the installed
session. `studies/*.json` never enters a score or an archive.

## R3 (promotion path)

Default unchanged: **no extension record is promoted** into `drivers/catalog/`. Promotion is a
deliberate `EXPECTED_VARIANTS` edit with its own evidence; not now.

## PRV 10W650A air-load convention (§5)

Decision: **(a) accept and keep the declared caveat.** The frozen C7 mass model subtracts a
two-sided air load; the record keeps the published `Mmd` and states the conflict. Option (b) — a
per-record declared air-load basis — is a future C8 schema revision with its own tests and
adjudication, not a quiet change to a frozen model. Recorded as D-ENG-07.

## What engineering still needs

Nothing blocking. For the compact-route work: name the public selection entry point engineering
should call from discovery/GUI (one function, one return shape), and keep `cabinet.complete_for_installed_bem`
as the refusal that stops installed claims for every woofer without a dimensioned drawing.

## Next

Engineering owns: INDEX/CODE_MAP (done), the compact installed-box route (R6), discovery integration
of the registry, and the acoustic-handoff interpretation stays with Claude.
