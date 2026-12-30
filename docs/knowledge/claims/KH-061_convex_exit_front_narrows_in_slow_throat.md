---
id: KH-061
short_title: A convex wave front at a 36 mm driver exit narrows the beam by 10 to 14 degrees just above the first ring mode
status: supported_with_scope
kind: empirical_result
statement: >
  With a uniform source at a 36 mm exit, curving the front toward the mouth by 2.3 mm narrows the -6 dB beam by 10 to 14 degrees at
  12.7 kHz, in H and V, with both wall starts tried (2 and 14.5 degrees). Up to 10 kHz it widens the beam by 4 degrees at most. The
  change begins near the first ring mode of the exit (11.6 kHz). From 14 to 16 kHz it is 6 degrees or less and can go either way.
scope:
  families: []
  sources: [SRC-HARMAN-US20260149917A1]
  mounting: [free_standing, baffled]
  band_hz: [8000, 16000]
  units: "degrees, -6 dB full beam"
  conditions: ["ideal uniform source", "one horn body, two wall starts", "14 to 16 kHz only from the round-horn model"]
does_not_apply_when:
  families: []
  contexts:
    - "an exit that opens straight into a wide cone or baffle: there a convex front is wider"
    - "a front carried in thin channels to where the wall has nearly finished turning (KH-062)"
    - "a measured driver front"
evidence:
  - relation: supports
    ref: "docs/evidence/reference_speaker_2026-12-14/data/r5/r5_effects.csv"
    locator: "row f = 12699.2, columns S00_H to S11_H"
    note: "[measured-here, simulation] 62.7 to 48.4 degrees with a 2 degree wall, 71.7 to 57.8 with 14.5"
  - relation: supports
    ref: "docs/evidence/lensguide_checks_2026-12-30/README.md"
    locator: "checks 5 and 6"
    note: "[calculated] independent round-horn model: 62.9 to 48.7 and 71.0 to 59.9 degrees. A delay pattern behaves like a curved cap. A 38 mm exponential horn with 5 mm: wider at 11 and 12 kHz, narrower from 13 to 16"
  - relation: qualifies
    ref: "SRC-HARMAN-US20260149917A1"
    locator: "Figs. 4 and 8, text on the 38 mm exponential horn"
    note: "[published] the text claims a clear improvement. The plots show better far off-axis levels toward 20 kHz but a narrower -6 dB beam at about 10.5 to 14 kHz"
review: {by: parent, on: 2026-12-30, level: checked}
code_anchors:
  - {path: hornlab_search/mesh/grid_build.py, symbol: source_cap_radius_mm}
supersedes: []
---
Likely cause [inferred]: the curve is carried by the first ring mode, which travels at another speed than the flat part. After about 20 mm the
curve has become extra level at the rim. It fits that nothing happens below that mode. Either way, R5 was physics, not a sign mistake.
