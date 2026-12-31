---
id: KH-062
short_title: To hold the top octave, a curved front has to be delivered where the wall has nearly finished turning, not at the driver
status: insufficient
kind: hypothesis
statement: >
  On the R5 side wall (36 mm exit, 2 degree start), a perfect front that fits the wall holds the full wall angle to 14 kHz if it is
  delivered 20 mm into the horn and to 18 kHz at 30 mm, while delivery at 0 or 10 mm leaves about 60 degrees at 12.7 kHz.
scope:
  families: []
  sources: []
  mounting: []
  band_hz: [8000, 18000]
  units: "mm from the driver, degrees"
  conditions: ["one wall shape, spun into a round horn", "ideal, evenly loud front", "no mouth, no lip"]
does_not_apply_when:
  families: []
  contexts:
    - "horns that keep turning after the hand-over: every later degree is lost again (check 8)"
    - "any claim about a built insert: this is a ceiling"
evidence:
  - relation: supports
    ref: "docs/evidence/lensguide_checks_2026-12-30/README.md"
    locator: "checks 7 and 8"
    note: "[calculated] 62 and 58 degrees at 0 and 10 mm, 80 at 20 and 30 mm, at 12.7 kHz"
review: {by: parent, on: 2026-12-30, level: checked}
code_anchors: []
supersedes: []
---
Not tested in 3D. The test is step 1 of the [ladder](../../research/typologies/lensguide_1p_2026-12-30/02_REPO_INTEGRATION.md#test-ladder) and waits for the owner.
