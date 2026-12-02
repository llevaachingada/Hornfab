---
id: KH-032
short_title: beak_v1 is a lip re-offset applied after a CD-backbone parent resolves, with the parent inside the digest
status: supported_with_scope
kind: implementation_behavior
statement: >
  `beak_v1` (`rim_beak_family.py`) is a mouth-lip re-offset applied AFTER a parent CD-backbone design has
  been resolved: `PARENT_TYPES` is exactly (`rows_bb_v1`, `rolled_family_rect_bb_v1`)
  (rim_beak_family.py:29-30), the parent's saved recipe is carried verbatim under `rows.parent_rows`
  (:82-84), the parent type names are hashed into `implementation_digest()` (:47), so a saved beak
  design's identity covers its parent, and with every beak amplitude zero `resolve_grid` returns the
  parent's resolved result object unchanged (:121-122).
scope:
  families: [beak_v1, rows_bb_v1, rolled_family_rect_bb_v1]
  body: "any resolved rows_bb_v1 or rolled_family_rect_bb_v1 design (the parent is carried in the recipe)"
  sources: [geometry_wall_blend]
  mounting: [free_standing]
  band_hz: []
  units: "mm (rb_h / rb_v / rb_d lip offsets), dimensionless rb_start_frac"
  conditions:
    - "quarter span only: row 0 = H, last = V (rim_beak_family.py:77-78)"
    - "every solve in this repository is a freestanding model, not a baffled one (kernel docstring :3-4)"
    - "this claim is about geometry/identity plumbing; it carries no acoustic result"
does_not_apply_when:
  families: [rolled_family_rect_term_v1, klangfilm_lame_hv_core, canonical_record_v2]
  contexts:
    - "saying a beak amplitude sets, guarantees or measures a coverage angle"
    - "quoting a beak-cohort screen J as the acoustic effect of the beak"
    - "reading the cd_backbone_2026-11-25 results.json numbers as beak results (they are the parents)"
    - "claiming the absence of any beak solve (solved beak screens do exist; see below)"
evidence:
  - relation: supports
    ref: hornlab_search/design/generators/rim_beak_family.py
    locator: ":26-30 KIND/SCHEMA/PARENT_TYPES; :41-48 implementation_digest hashes the adapter + kernel + 'parents=...'; :73-84 rows.parent_rows carried verbatim; :121-122 neutral returns the parent object"
    note: "parent identity is part of the beak design's hash; neutral is bit-for-bit the parent"
  - relation: supports
    ref: docs/knowledge/typologies/rim_beak.md
    locator: ":9-11 rigid late-body/lip motion; :27 parent list; :79-80 'beak_v1;parents=rows_bb_v1,rolled_family_rect_bb_v1' in the digest"
    note: "local typology card agrees with the code reading"
  - relation: supports
    ref: docs/evidence/cd_backbone_2026-11-25/results.json
    locator: "#/rolled/runs/control and #/lame/runs/control (parent bodies only)"
    note: "the solved CD-backbone bodies are the beak's PARENTS; this evidence is about them, not about a beak"
  - relation: qualifies
    ref: docs/evidence/cd_bo_cohort_2026-11-25/PREDECLARED.md
    locator: "Addendum 2026-11-25T17:55Z, 'beak mouths' table and 'Predictions'; build_configs.py:54 BEAK marker used only by lcl_beak_cohort (:69-70) and iwar_beak_cohort (:71-72)"
    note: "the two campaigns that wrap rows_bb_v1 in kind beak_v1 were predeclared as CMA runs; the rolled_beak cohorts change g_depth_h_ratio on the rolled family and klangfilm_core_beak_cohort uses the K-core's own beak knobs, so neither is this kind"
  - relation: qualifies
    ref: runs/nights/cd_bo_cohort_2026-11-25/summary.jsonl
    locator: "ids lcl_beak_v3, iwar_beak_v3, lcl_beak_cohort, iwar_beak_cohort (and the non-beak_v1 rolled_beak_cohort_s1/s2, klangfilm_core_beak_cohort)"
    note: "[measured-here, unanalysed] cohort-level rows with best_J values only; no pass-rule verdict"
  - relation: qualifies
    ref: runs/20261125T222703Z-screen-1d95db/search.ndjson
    locator: "104 rows, family FREEFORM, rows.type = beak_v1 over rows_bb_v1 over iwata_ar, objective_version 11; 103 rows carry a nonzero g_rb_* amplitude"
    note: "[measured-here, unanalysed] beak amplitudes WERE solved; there is no verify run, no analysis artifact and no results.json for this cohort"
  - relation: contradicts
    ref: docs/knowledge/typologies/rim_beak.md
    locator: ":95 'No BEM has been run for beak_v1'"
    note: "the card statement is stale against the solved beak screens above; the card was not edited in this pass"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/design/generators/rim_beak_family.py, symbol: "KIND / PARENT_TYPES / implementation_digest / resolve_grid (neutral)"}
  - {path: hornlab_search/design/generators/_rim_beak_v1.py, symbol: "RB_KEYS / apply_to_inner / is_neutral"}
  - {path: hornlab_search/design/generators/family_registry.py, symbol: "grid_families (rim_beak_family is dispatched)"}
supersedes: []
---

# KH-032: `beak_v1` is a lip edit over a resolved parent

`beak_v1` does not own a construction law. It resolves its parent (`rows_bb_v1` or
`rolled_family_rect_bb_v1`) through that parent's own module, then moves the late body and the
whole lip/return/rim axially by `rb_h` / `rb_v` / `rb_d` with a gate start at `rb_start_frac`. The
parent's block is re-solved inside this adapter, so knobs of the parent and knobs of the beak are
split by prefix (`g_rb_*` vs everything else, `rim_beak_family.py:54-55`).

## What is decidable from code

- **Parent set is closed**: exactly `rows_bb_v1` and `rolled_family_rect_bb_v1` (`:29-30`, enforced
  at `:80-81`). Any other `rows.type` under `parent_rows` raises.
- **Identity covers the parent**: `implementation_digest()` hashes `rim_beak_family.py`,
  `_rim_beak_v1.py`, then the literal string `beak_v1;parents=rows_bb_v1,rolled_family_rect_bb_v1`
  (`:47`); the saved `rows.parent_rows` block is deep-copied verbatim into the parent spec
  (`:73-84`) and then resolved through the parent's own module (`:120`), so the parent's schema,
  digest and knobs are re-checked by the parent itself. Re-labelling a beak as its parent, or
  swapping a parent underneath a saved recipe, breaks the hash.
- **Neutral is the parent**: all amplitudes zero returns the parent's result object (`:121-122`), so
  a controlled A/B against "no beak" is the same mesh, not a re-derived one.
- **Quarter span only** (`:77-78`); a half or full span recipe is refused.

## What this claim must not be read as

**No acoustic law is claimed.** The parent bodies are solved (`docs/evidence/cd_backbone_2026-11-25/`,
KH-016), and that evidence is evidence about the *parents*.

Beak-specific solves do exist in this checkout and this note records them so nobody repeats the
mistake of asserting that none does. Two `beak_v1` campaigns were predeclared
(`docs/evidence/cd_bo_cohort_2026-11-25/PREDECLARED.md`, addendum 2026-11-25T17:55Z:
`lcl_beak_cohort`, `iwar_beak_cohort`, both wrapped by the `BEAK` marker in `build_configs.py:54`,
`:69-72`), and `runs/20261125T222703Z-screen-1d95db/` is a 104-row v11 screen whose `rows.type` is
`beak_v1` over `rows_bb_v1` over `iwata_ar`, 103 of those rows with a nonzero `g_rb_*` amplitude.
**What does not exist** is any analysed result for them: no verify run, no six-rule pass/fail
verdict, no `results.json`, and the typology card still states that no BEM has been run
(`rim_beak.md:95`).

Two other cohorts in the same predeclaration are **not** this kind and must not be counted as beak
evidence: `rolled_beak_cohort_s1/_s2` change `g_depth_h_ratio` on the rolled family (no rim-beak
overlay), and `klangfilm_core_beak_cohort` uses the Klangfilm core's own beak knobs. Their results
are not results about `beak_v1`.

A screen J from such a cohort is therefore *not* the acoustic effect of a beak: the cohorts carry no
matched neutral arm in the recorded summary, and the screen identity (v11, brief, mesh, parent) is
not compared against a beak-free control in any evidence file.

So: geometry plumbing and identity, decidable; acoustic behaviour, **open**.

## Forbidden inferences

- "raising `rb_v` widens V" — no dose experiment has been analysed; the cohort predicted a
  `rb_v - rb_h` median, and the prediction is not an outcome.
- "the beak cohort's best J beats the parent cohort" — different campaigns, and the predeclared rule
  is promotion by the six CD rules on verify, never by J.
- "the cd_backbone results.json numbers are beak results" — those runs have no beak.
