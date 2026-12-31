---
id: KH-053
short_title: Choosing the beam first and drawing the wall where no air crosses does not give a horn
status: supported_with_scope
kind: physical_principle
statement: >
  A chosen constant-width beam traced back toward the driver has in general no surface that a rigid wall could follow, because
  both the phase and the amplitude of the wave must have zero slope across the wall, and the amplitude of a beam that fades
  toward its edge does not. The same surface would also have to serve every frequency.
scope:
  families: []
  sources: []
  mounting: [free_standing]
  band_hz: [1000, 12700]
  units: "share of local air speed crossing the wall"
  conditions: ["80 degree beam", "round and 3D reasoning, leak numbers from one round case"]
does_not_apply_when:
  families: []
  contexts:
    - "flat, cylindrical and spherical waves: tubes, wedges and cones keep one rigid wall at all frequencies"
    - "the outer horn near the top of the band, where the leak falls to 3 to 8 %"
    - "a joint fit that allows an error in both beam and wall (works as a rough start, scratch tests only)"
    - "thin channels between two walls, where one-parameter waves can be built: KH-060. This claim is about one open surface"
evidence:
  - relation: supports
    ref: "docs/evidence/field_first_2026-12-29/LEDGER.md"
    locator: "L5"
    note: "[calculated] 20 to 50 % of the air speed crosses the wall at 1 and 2 kHz, 29 % at 25 mm and 3 to 8 % beyond 100 mm at 12.7 kHz"
  - relation: supports
    ref: "SRC-PUTLAND-AES-6999"
    locator: "abstract"
    note: "[published, abstract only] only plane, cylindrical and spherical one-parameter waves"
  - relation: supports
    ref: "SRC-LU-12072499"
    locator: "introduction and method"
    note: "[published] photonics met the same obstacle and relaxed the physics instead"
review: {by: parent, on: 2026-12-29, level: checked}
code_anchors: []
supersedes: []
---
Settled for the literal idea. What works is sending the beam back into an existing horn: [KH-052](KH-052_wall_sensitivity_from_two_wall_pressures.md).
