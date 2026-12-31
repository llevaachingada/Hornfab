---
id: KH-066
short_title: From a slot up to about 15 mm wide, plain walls at 80 degrees should do as well as rippled plates to 18 kHz
status: insufficient
kind: hypothesis
statement: >
  In a flat model with an even slot wave, plain walls opening to 80 degrees keep up with rippled plates to 18 kHz from a 15 mm slot, to
  about 15 kHz from 20 mm and to about 10 kHz from 30 mm. The slot width, not the plates, decides how much work is left.
scope:
  families: []
  sources: [SRC-SALFORD-1319650]
  mounting: [internal_to_driver_or_lens]
  band_hz: [4000, 20000]
  units: "degrees, -6 dB full beam of the outlet arc in one plane"
  conditions: ["two-dimensional", "ideal, even slot wave", "corner radius 12.5 mm, 25 mm at the 30 mm slot", "outlet arc 80 mm from the apex, no horn behind it"]
does_not_apply_when:
  families: []
  contexts:
    - "coverage well above 80 degrees: Lensguide is shown at up to 180"
    - "a slot wave that is not even"
    - "any claim about a finished horn"
evidence:
  - relation: supports
    ref: "docs/evidence/macdonald_method_checks_2026-12-30/README.md"
    locator: "check 10, results/plate_channel.txt and plate_channel_beam.csv"
    note: "[calculated] 88, 94, 83 degrees at 12.7, 16, 18 kHz from 15 mm; 89, 78, 62 from 20 mm; 56, 46, 43 from 30 mm"
  - relation: supports
    ref: "docs/handoffs/waveshaper_and_plates_2026-12-30/01_WHAT_WAS_TRIED.md"
    locator: "table of front quality, row 'No plates, plain walls'"
    note: "[measured-here, simulation] 3D, 30 mm opening: 55, 45, 31 degrees at 12.7, 16, 18 kHz"
review: {by: parent, on: 2026-12-30, level: checked}
code_anchors: []
supersedes: []
---
To be tested in 3D in step 6 of the [plan](../../handoffs/waveshaper_and_plates_2026-12-30/04_PLAN.md).
