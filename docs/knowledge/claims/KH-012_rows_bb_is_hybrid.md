---
id: KH-012
short_title: rows_bb is a CD hybrid on top of a rows parent, not the parent typology
status: supported_with_scope
kind: implementation_behavior
statement: >
  `rows_bb_v1` applies the CD-backbone blend to a rows-parent recipe; it is a hybrid whose
  behaviour is dominated by the parent law below the blend window, and results from it may not be
  reported as results of the parent typology.
scope:
  families: [rows_bb_v1]
  units: dimensionless blend plus parent dimensions
  conditions: [parent in the documented rows-parent set, quarter_symmetric]
does_not_apply_when:
  contexts: [attributing_a_hybrid_gain_to_the_parent_family, mixing_hybrid_and_parent_J_in_one_ranking]
evidence:
  - relation: supports
    ref: hornlab_search/design/generators/cd_backbone_rows_family.py
    locator: "rows_bb_v1 KIND, permitted rows parents, labelled CD hybrid"
  - relation: qualifies
    ref: docs/knowledge/FAMILY_LAWS.md
    locator: "rows_bb labelled a CD hybrid and never the parent typology"
  - relation: supports
    ref: hornlab_search/design/generators/family_registry.py
    locator: "_base / _added dispatch lists"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/design/generators/cd_backbone_rows_family.py, symbol: "rows_bb_v1 / permitted parents"}
supersedes: []
---

# KH-012: the parent is still there

The blend is applied over a rows parent (`lecleach`, `lecleach_ar`, `iwata_ar`,
`salmon_elliptical`, `lecleach_mod`, `toroidal_rollback`). Below the blend window the parent law
governs the wall, so an improvement measured on a hybrid cannot be transferred to the parent as a
free gain, and the two cannot share a ranking because they are different constructions with their
own score identities.
