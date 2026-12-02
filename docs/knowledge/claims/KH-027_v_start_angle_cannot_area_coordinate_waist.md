---
id: KH-027
short_title: A scalar V start angle cannot keep section area at a deep native H waist
status: supported_with_scope
kind: implementation_behavior
statement: >
  In the directional-sculpt v2 kernel, raising only the V-anchor of a0 cannot restore the section area lost at a
  realised w/d 0.70 H waist: at the waist station (z 23.5 mm) A/A_unpinched rises 0.666 -> 0.822 for dV 0 -> +30 deg,
  and larger dV makes the V meridian turn back (refused by owner rule D-1). An area-preserving constriction needs a
  V term acting downstream of the throat (new kernel term), not a start-angle change.
scope:
  families: [rx_inspired_continuous_v1]
  sources: []
  mounting: []
  band_hz: []
  units: "area ratio"
  conditions: ["a_V 25, k 2.5, q 3, n 4 pinch, 36 mm throat"]
does_not_apply_when: {families: [], contexts: ["shallow pinches w/d >= 0.85 (no meaningful area loss)"]}
evidence:
  - relation: supports
    ref: "docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/05_SENIOR_PLAN_DIRECTIONAL_CONSTRUCTION_AND_DRIVER_INTERFACE.md"
    locator: "sec. 8 table row 'scalar V a0 cannot preserve area'"
    note: "[measured-here] CPU geometry"
review: {by: inherited, on: 2026-12-01, level: not_independently_checked}
code_anchors: [{path: tools/geometry/trackb_configs.py, symbol: main (coordinated branch)}]
supersedes: []
---
