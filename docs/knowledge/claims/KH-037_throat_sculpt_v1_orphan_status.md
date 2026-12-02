---
id: KH-037
short_title: throat_sculpt_v1 is implemented but dispatches nowhere; its live successors are the sculpted/directional throat families
status: supported_with_scope
kind: implementation_behavior
statement: >
  `throat_sculpt_v1` is implemented but not dispatchable: `throat_sculpt_family.py` declares
  `KIND = "throat_sculpt_v1"` (:33) over parent rows type `osse_rollback` (:35), yet no module tuple in
  `family_registry.py` (`_base` :16-21, `_added` :26-27, and the per-pass lists :32-49) imports it, so no
  config can resolve this kind; the same research line is live in the registered successors
  `sculpted_rosse_throat_v1` and `directional_throat_v1..v5`. The family is recorded here as an orphan,
  and this claim neither resurrects nor registers it.
scope:
  families: [throat_sculpt_v1, sculpted_rosse_throat_v1, directional_throat_v1, directional_throat_v5]
  body: "any osse_rollback parent recipe handed to the throat-sculpt kernel (none can be dispatched today)"
  sources: [orphaned_adapter]
  mounting: [free_standing]
  band_hz: []
  units: "dimensionless (ts amplitudes, area preservation), mm (core step)"
  conditions:
    - "the module's own digest exists, so the code is a versioned adapter rather than dead scratch (:22-31)"
    - "quarter span only, per its docstring (:17)"
does_not_apply_when:
  families: [sculpted_rosse_meridians_v1, directional_sculpt_bld_landscape]
  contexts:
    - "using throat_sculpt_v1 in a config, a campaign or a bounds file (it cannot resolve)"
    - "registering it to make a saved recipe run again without an owner decision"
    - "any acoustic claim about the sculpt"
    - "treating the sculpted/directional successors as the same law"
evidence:
  - relation: supports
    ref: hornlab_search/design/generators/throat_sculpt_family.py
    locator: ":1-18 docstring (LABELED HYPOTHESIS; parent osse_rollback; neutral; quarter span); :33-38 KIND / SCHEMA / PARENT_TYPES / TS_KNOB_KEYS"
    note: "an adapter exists and is documented, with its own identity"
  - relation: supports
    ref: hornlab_search/design/generators/family_registry.py
    locator: ":16-21 _base import + tuple; :26-27 _added import + tuple; :32-49 per-pass lists"
    note: "no dispatch list names throat_sculpt_family; a KIND that is not in a list cannot be selected"
  - relation: supports
    ref: hornlab_search/research/literature.py
    locator: ":3973-3974 'a third is implemented but dispatched nowhere (throat_sculpt_v1); the first two are reported under dispatch and the third under orphans'; :4014-4027 the orphans list is built and reported"
    note: "the retrieval layer already reports the orphan class explicitly, not as an accidental omission"
  - relation: supports
    ref: docs/knowledge/research_routes.yaml
    locator: "family_coverage: family throat_sculpt_v1, status anchored_but_orphaned, 'Recorded, not resurrected'"
    note: "the routing layer already carries the status and the successor list"
  - relation: qualifies
    ref: docs/knowledge/typologies/throat_sculpt.md
    locator: "typology card for the sculpt line"
    note: "the line has a card and a 2026-11-25 source check, so this is an orphan with provenance, not a stray file"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/design/generators/throat_sculpt_family.py, symbol: "KIND / SCHEMA / PARENT_TYPES / implementation_digest"}
  - {path: hornlab_search/design/generators/family_registry.py, symbol: "grid_families / mesh_build_families / generated_space_families / _added"}
  - {path: hornlab_search/research/literature.py, symbol: "coverage (orphans)"}
supersedes: []
---

# KH-037: `throat_sculpt_v1` is an orphan, recorded and not resurrected

The sculpted-throat research line produced an adapter with its own schema, digest and kernel, and
that adapter is **not reachable**. This claim exists so that the next agent finds the status instead
of either "discovering" a dead module or quietly re-registering it.

## What is decidable from code

- `throat_sculpt_family.KIND == "throat_sculpt_v1"`, schema `throat-sculpt-family-v1`
  (`throat_sculpt_family.py:33-34`), parent type `osse_rollback` (`:35`), quarter span only (`:17`).
- The module is imported by **nothing** in `family_registry.py`: the base tuple (`:19-21`), the
  appended tuple (`:27`) and the three per-pass lists (`:35-37`, `:43`, `:48-49`) name
  `rim_beak_family`, `rolled_terminal_family`, `klangfilm_lame_hv_core_family`,
  `sculpted_rosse_family`, `record_body`, `crowe_hv_area_aspect_v1` and the directional/sculpted
  successors — not `throat_sculpt_family`.
- `literature coverage` therefore classifies it as an **orphan**, separately from families that are
  dispatched by name (`record_body`, `crowe_hv_area_aspect_v1`) - `literature.py:3973-3974` and `:4014-4027`.
- `research_routes.yaml` records `status: anchored_but_orphaned` with the successor list.

## Successors, not synonyms

The registered families that continue this line are `sculpted_rosse_throat_v1` and
`directional_throat_v1` … `directional_throat_v5` (plus their dir/v2p variants), all listed in
`family_registry._added()` and anchored by the `rx_elongated_throat_hv` route. They are **different
adapters with different parents** — `throat_sculpt_v1` deforms the forward core of an
`osse_rollback` rows parent, while the directional families own their own throat law. A result on one
of them is not a result on the orphan, and vice versa.

## Why registration is not the fix here

Registering an undispensed `KIND` would change which recipes resolve and would make old saved
geometry appear under a family that was never validated as a campaign target. That is an owner and
integration decision, not a knowledge-layer edit: nothing in `metrics.yaml`, `research_routes.yaml`
or this claim grants it. **Nothing was registered or resurrected in this pass.**

## Forbidden inferences

- "the family exists, so it can be run" — it cannot be dispatched.
- "the sculpted/directional successors are the same law under a new name" — different parents,
  different kernels, different digests.
- "the orphan has no evidence" — it has a typology card and a source check; what it lacks is
  dispatch and acoustic verification.
