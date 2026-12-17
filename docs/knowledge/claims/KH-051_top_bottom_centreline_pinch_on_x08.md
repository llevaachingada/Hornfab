---
id: KH-051
short_title: On one wrapped 1-inch X08 speaker, pinching the top and bottom centreline in beat no pinch and a mild side pinch
status: unreviewed
kind: empirical_result
statement: >
  On the 1-inch X08 horn wrapped 60 percent round a 10-inch woofer at 220 mm spacing, pulling the top and bottom wall
  centreline in by 15 percent of local height at mid-depth lowered the complete-speaker value from 2.56 to 2.22, horizontal
  wobble from 5.3 to 3.0 deg and vertical wobble from 7.5 to 6.3 deg (1.6-12.7 kHz), with throat resistance at 830 Hz nearly
  unchanged (.12 to .13). Pulling the left and right walls in by 20 percent near the throat gave 2.95, 9.4 deg and 7.5 deg.
scope:
  families: [osse_rollback]
  sources: []
  mounting: [installed_freestanding_box]
  band_hz: [300, 12700]
  units: "deg, mm, 1-inch scale; value J of wrap_speakers.py"
  conditions: ["one solve per case", "one body, one woofer, one spacing", "angles from the wrapped horn alone"]
does_not_apply_when:
  families: []
  contexts:
    - "narrow slot throats such as US4308932A or the ATH BLD waist, which were not tested here"
    - "claims of a loading gain"
evidence:
  - relation: supports
    ref: "docs/evidence/reference_speaker_2026-12-14/QUEUE_REVIEW_2026-12-17.md"
    locator: "First results, 00:45: the top and bottom pinch works"
    note: "[measured-here] wrap005 control, wrap007 top and bottom, wrap008 sides"
  - relation: contradicts
    ref: "https://patents.google.com/patent/US4308932A/en"
    locator: "description, gap and the 80 x 36 degree example table"
    note: "[published] squeezes the left and right pair instead; text read 2026-12-17, drawings not"
review: {by: inherited, on: 2026-12-17, level: not_independently_checked}
code_anchors:
  - {path: docs/evidence/reference_speaker_2026-12-14/scripts/wrap_speakers.py, symbol: shape}
supersedes: []
---
Next test: more than 15 percent, the shorter body, and the 12-inch speaker.
