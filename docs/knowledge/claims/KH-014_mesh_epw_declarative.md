---
id: KH-014
short_title: mesh.epw is a declarative density budget; the derived f_valid is not an accuracy proof
status: supported_with_scope
kind: implementation_behavior
statement: >
  `mesh.epw` states a mesh density budget and the code derives a valid-frequency ceiling from it
  as C/(epw * edge_length); an element count or a nominal epw therefore does not establish
  accuracy, and the derived ceiling is a mesh statement rather than evidence that the solve
  converges.
scope:
  conditions: [any_bem_solve]
  units: elements per wavelength; Hz for the derived ceiling
does_not_apply_when:
  contexts: [reporting_element_count_as_accuracy, assuming_epw_equals_measured_edge_length, claiming_a_universal_epw_rule]
evidence:
  - relation: supports
    ref: hornlab_search/types.py
    locator: MeshSpec.epw
  - relation: supports
    ref: hornlab_search/compare/export_for_bl.py
    locator: "f_valid_p95 / f_valid_max = C/(epw*edge)"
  - relation: supports
    ref: AGENTS.md
    locator: "the three silent killers: wrong mesh_scale, symmetry disagreement, cuts DI"
  - relation: qualifies
    ref: docs/knowledge/research_routes.yaml
    locator: "route bem_validity"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/types.py, symbol: MeshSpec.epw}
  - {path: hornlab_search/compare/export_for_bl.py, symbol: "f_valid_p95 / f_valid_max"}
  - {path: hornlab_search/mesh/build.py, symbol: "bbox assertion (mesh_scale guard)"}
supersedes: []
---

# KH-014: mesh density is a budget, not a certificate

The failure this guards against is the project's own named silent killer: BEM returns a smooth,
plausible, wrong answer instead of crashing.

Practical rules that follow:

- report the mesh-derived `f_valid`, not the nominal `epw`, when stating a frequency limit;
- measure the mesh against the **actual** inner surface, not the generator's intended points;
- a result that changes with mesh density is a mesh observation until proven otherwise;
- declare `di_source`; a cuts estimate is never real DI.

No universal "EPW 6 is safe" rule follows from any of this, and none may be imported from a
literature value without checking this repo's pinned discretisation.
