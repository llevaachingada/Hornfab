---
id: KH-013
short_title: Dome, compression driver and "bullet" radiators are distinct, and linear BEM cannot prove maximum output
status: supported_with_scope
kind: physical_principle
statement: >
  A direct-radiating dome, a compression driver with phase plug and front cavity, and an
  annular/ring radiator are different sources with different boundary conditions; a linear
  boundary-element model of any of them establishes a linear small-signal field, and cannot
  establish nonlinear maximum output or a compression limit.
scope:
  sources: [SRC-HAYAKAWA-4979, SRC-US-8094854B2, SRC-AES-22841]
  mounting: [free_standing, baffled]
  conditions: [radiator_architecture_known]
does_not_apply_when:
  contexts: [substituting_a_dome_for_a_compression_driver, claiming_a_maximum_output_from_a_linear_solve, asserting_a_bullet_tweeter_model_that_does_not_exist_here]
evidence:
  - relation: supports
    ref: hornlab_search/driver/catalog.py
    locator: "ARCHITECTURES taxonomy (dome / annular / coaxial_multiport / unknown)"
  - relation: supports
    ref: hornlab_search/driver/compression.py
    locator: "compression driver with phase plug and front cavity"
  - relation: qualifies
    ref: docs/knowledge/research_routes.yaml
    locator: "route dome_bullet_tweeter, coverage: uncovered"
  - relation: contradicts
    ref: docs/handoffs/RESEARCH_BASIS_SOURCE_RECOVERY_2026-11-30.md
    locator: "bullet/super-tweeter prior source list not recovered"
    note: "the earlier research list for this topic was not recovered, so no inherited claim may be reused"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/driver/catalog.py, symbol: ARCHITECTURES}
  - {path: hornlab_search/driver/compression.py, symbol: "phase_plug_model"}
supersedes: []
---

# KH-013: name the radiator before modelling it

There is **no** `bullet` architecture, symbol or local source in this checkout. A request for a
bullet or super tweeter therefore has no grounded model here and must be reported as a gap with
search terms, not answered with a generic dome or compression-driver model.

Two boundaries that hold regardless of source quality:

- a laser/linear BEM field is a small-signal statement — no maximum-output claim follows;
- a patent number is scoped to its disclosed construction; it is not a universal dome rule.

Phase centre and vertical lobing at a crossover are system geometry questions, separate from the
radiator taxonomy, and require their own spatial-crossover evidence.
