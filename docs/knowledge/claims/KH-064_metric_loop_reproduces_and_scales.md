---
id: KH-064
short_title: MacDonald's one-solve correction of path and gap comes out again in an independent rebuild and takes a ring-to-slot part from 16 dB to about 3 dB of unevenness
status: supported_with_scope
kind: empirical_result
statement: >
  One Laplace solve on the middle surface of a thin passage gives both corrections, ripple height from the front spacing and gap from
  the strip width. Applied once, it cuts the level range over the outlet on four published shapes from 17 to 36 dB down to 0.7
  to 3.7 dB between 2 and 20 kHz, and on a 95 mm curved-slot waveshaper of our size from 10.7 to 3.5 dB up to 16 kHz with a 4 mm gap.
scope:
  families: []
  sources: [SRC-SALFORD-1319650, SRC-AES-22300, SRC-GP-US11626098B2]
  mounting: [internal_to_driver_or_lens]
  band_hz: [2000, 20000]
  units: "dB, loudest minus quietest point over the outlet"
  conditions: ["even push at the inlet", "plain rho-c load at the outlet", "lossless, rigid", "one pass, nothing iterated", "gap 1 to 5.4 mm"]
does_not_apply_when:
  families: []
  contexts:
    - "an open horn wall (KH-010)"
    - "the cone from a round driver exit to the ring, or a wave that arrives uneven"
    - "the beam of a finished horn: only the outlet of the part was judged"
evidence:
  - relation: supports
    ref: "SRC-SALFORD-1319650"
    locator: "sections 6 and 7, Figures 79, 88, 90, 100"
    note: "[published, full text read] simulations with PAFEC, no part built or measured"
  - relation: supports
    ref: "docs/evidence/macdonald_method_checks_2026-12-30/README.md"
    locator: "checks 1, 2, 5 and 6"
    note: "[calculated] own code on scikit-fem. Median difference to his charts 0.1 to 1.0 dB over twelve curves; his ring-to-slot part 3.7 dB at worst in 3D"
  - relation: supports
    ref: "SRC-AES-22300"
    locator: "pages 3 to 7, Figures 4, 6 and 12"
    note: "[published, full text read] the same correction repeated: about 8 rounds on a wave-shaper and on a horn. Simulation, same group"
  - relation: qualifies
    ref: "docs/evidence/macdonald_method_checks_2026-12-30/README.md"
    locator: "check 11"
    note: "[calculated] repeating helps on the published bend and stalls after round 2 on our shape"
review: {by: parent, on: 2026-12-31, level: checked}
code_anchors: []
supersedes: []
---
Two traps when rebuilding it: his formula for stretch is the reciprocal of what his charts show, and the gap correction must come from the
sheet **before** rippling. Both in the [findings](../../handoffs/waveshaper_and_plates_2026-12-30/03_DISSERTATION_FINDINGS.md#where-his-text-formula-and-charts-disagree).
