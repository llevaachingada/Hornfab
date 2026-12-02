---
id: KH-023
short_title: BLD pinch continues into the flare as a native R-OSSE formula property; no explicit recovery term
status: supported_with_scope
kind: hypothesis
statement: >
  In the R-OSSE formula with a negative a0 (as in BLD H-plane), the c2 term is negative (c2 =
  2·k·r0·tan(a0) < 0 when a0 < 0), causing y(t) to decrease from the throat before the body
  term c3 dominates and reverses the direction. No separate "recovery" law exists in the R-OSSE
  formula; the constriction and its natural recovery are both intrinsic to the parametric expression.
  No source explicitly states this as a design intent; it is an inference from the formula structure.
scope:
  families: []
  sources: [SRC-BATIK-ROSSE]
  mounting: []
  band_hz: []
  units: "dimensionless (formula parameter)"
  conditions:
    - "R-OSSE rev7 formula with a0 < 0 in one or more meridians"
does_not_apply_when:
  contexts:
    - "OSSE (not R-OSSE) formula — different parametric structure"
    - "local waist constructions that explicitly add a recovery blend (not a native R-OSSE property)"
evidence:
  - relation: supports
    ref: "SRC-BATIK-ROSSE"
    locator: "rev7 PDF formulae: c2 = 2·k·r0·tan(a0); y(t) weighted conic; when a0<0 → c2<0 → y decreasing initially"
    note: "Formula structure inferred; no author statement about design intent found"
  - relation: supports
    ref: "docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/05_SENIOR_PLAN_DIRECTIONAL_CONSTRUCTION_AND_DRIVER_INTERFACE.md"
    locator: "sec. 0 and sec. 2: 'constriction is part of the native profile law'; 'no rejoin to any parent'"
    note: "[inferred] by senior agent from formula structure"
review:
  by: inherited
  on: 2026-12-01
  level: not_independently_checked
code_anchors: []
supersedes: []
---
