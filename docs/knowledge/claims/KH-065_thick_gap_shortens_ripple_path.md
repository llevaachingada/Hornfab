---
id: KH-065
short_title: A ripple in a gap of real thickness adds less path than its centre line shows, about 1 - 2.2 (gap / ripple length)^2 of it
status: supported_with_scope
kind: empirical_result
statement: >
  Sound cuts the corners of a rippled passage. At low frequency three sine ripples deliver about 1 - 2.2 (gap / ripple length)^2 of the
  extra path drawn on their centre line: 95 % at 7 times the gap, 91 % at 5 times, 85 % below 4 times. Above a quarter wavelength of
  gap the share changes with frequency and can pass 100 %.
scope:
  families: []
  sources: []
  mounting: [internal_to_driver_or_lens]
  band_hz: [2000, 20000]
  units: "share of the added path"
  conditions: ["two-dimensional cut", "sine ripples, path 1.18 to 1.2 times the length", "gap 1 to 8 mm, ripple 14 to 65 mm", "lossless"]
does_not_apply_when:
  families: []
  contexts:
    - "ripples whose inner wall folds over itself (centre-line radius under half the gap)"
    - "path ratios near 1.05: the loss is a little larger, about 2.6 instead of 2.2"
evidence:
  - relation: supports
    ref: "docs/evidence/macdonald_method_checks_2026-12-30/README.md"
    locator: "check 4, results/thick_ripple.txt"
    note: "[calculated] 13 cuts, six frequencies"
  - relation: qualifies
    ref: "SRC-SALFORD-1319650"
    locator: "sections 7.2 and 7.4.2 to 7.4.3, Figures 68, 71, 81 to 84"
    note: "[published] thicker gaps and shorter ripples are worse; judged by level only, the lost path is not named"
review: {by: parent, on: 2026-12-30, level: checked}
code_anchors: []
supersedes: []
---
Use it to size: ripple length at least 5 to 7 times the gap, gap up to a quarter wavelength at the top frequency (5.4 mm at 16 kHz), and
ripples a little taller than the thin-sheet answer.
