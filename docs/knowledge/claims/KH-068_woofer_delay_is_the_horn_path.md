---
id: KH-068
short_title: With both ways made flat first, the woofer delay that puts a horn and a 12-inch in step equals the path from driver exit to box front, less about 0.03 ms
status: supported_with_scope
kind: empirical_result
statement: >
  In five of our solved horn-over-12-inch speakers, each channel was equalized flat on axis with a minimum-phase filter. One constant woofer
  delay then put both in phase on axis from 600 to 1000 Hz. It was 0.29 to 0.51 ms and 0.022 to 0.040 ms shorter than the distance from the
  driver exit to the front of the box divided by 343 m/s. Moving the horn 60 mm without changing the delay tilts the beam about 10 degrees
  and costs 0.7 dB on axis at a 700 Hz crossover with 330 mm spacing.
scope:
  families: []
  sources: []
  mounting: [free_standing_horn_over_box]
  band_hz: [600, 1000]
  units: "ms, mm, degrees, dB"
  conditions: ["ideal pistons, no real driver", "listening point 10 m away", "12-inch flush in a 420 x 620 x 420 mm box", "Linkwitz-Riley 48 dB per octave for the tilt"]
does_not_apply_when:
  families: []
  contexts:
    - "raw phase of ideal sources without making both ways flat first"
    - "unequal acoustic slopes, which need extra delay"
    - "a real compression driver: add its internal path, measured"
evidence:
  - relation: supports
    ref: "docs/handoffs/waveshaper_and_plates_2026-12-30/data/delay_check.txt"
    locator: "parts 1 and 2"
    note: "[calculated from solved fields of pull request 97]"
  - relation: supports
    ref: "https://purifi-audio.com/blog/tech-notes-1/time-phase-alignment-acoustic-center-lobing-etc-14"
    locator: "The influence of the driver response and its physical offset"
    note: "[published, read 2026-12-31] driver response is minimum phase times travel time"
  - relation: supports
    ref: "https://www.ranecommercial.com/legacy/note160.html"
    locator: "Time or Phase Correction, Figures 6 and 7"
    note: "[published, read 2026-12-31] delay the forward driver, otherwise the lobe tilts toward the lagging one"
  - relation: supports
    ref: "docs/evidence/two_way_workflow_2026-12-31/README.md"
    locator: "Section 3 (Delay reconciliation)"
    note: "[calculated 2026-12-31/2027-01-01] raw speaker_score.phase_delay_tau differs from min-phase EQ'd delay by the un-equalized min-phase tilt (-0.260 ms on Config 4, -0.198 ms on sloop_tw_B1_12p; reconciled residual 0.004-0.006 ms)"
  - relation: supports
    ref: "Linkwitz 1976, Active Crossover Networks for Noncoincident Drivers, JAES v24 n1 pp. 2-8"
    locator: "Sections 4-5, Eqs. (26), (33)-(38), Fig. 9"
    note: "[published, full text read 2027-01-01] zero lobing tilt requires matched total acoustic phase slopes and active arrival-time delay tau = d2 / c on the forward transducer"
review: {by: parent, on: 2027-01-01, level: checked}
code_anchors:
  - {path: docs/handoffs/waveshaper_and_plates_2026-12-30/scripts/delay_check.py, symbol: res}
  - {path: hornlab_search/system/alignment_study.py, symbol: reconcile_delay}
supersedes: []
---
How to use it for a new layout: [two-way page](../../handoffs/waveshaper_and_plates_2026-12-30/07_TWO_WAY.md#delay-follows-the-geometry) and [joint-map delay reconciliation](../../evidence/two_way_workflow_2026-12-31/README.md#3-delay-reconciliation-025-ms-vs-051-ms-solved).
