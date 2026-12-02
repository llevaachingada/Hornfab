---
id: KH-042
short_title: At fixed realised waist depth, waist position dominates the 8-16 kHz outcome on the HF16K body
status: unreviewed
kind: empirical_result
statement: >
  On the Track C/E body at realised w/d 0.60, moving the waist from z 55.75 mm to z 39.0 mm (same depth, same pinch,
  slot 25 -> 10) costs the 8-12.7 kHz band H corridor miss 0.0 -> 5.7 deg and V miss 1.9 -> 7.2 deg (Hmin 70.5 -> 53.9),
  and the 12.7-16 kHz H miss 13.7 -> 18.6 deg (Hmin 51.8 -> 36.6), with axis ripple 0.61 -> 0.99 dB and DI step 3.20 ->
  3.74 dB. The late waist is therefore the mechanism behind the Track C lead, not a side effect of another knob.
scope:
  families: [directional_parent_v1, directional_parent_v4]
  sources: []
  mounting: [free_standing_rolled_return]
  band_hz: [4000, 16000]
  units: "deg, mm"
  conditions: ["w/d 0.60, slot depth 10 vs 25 mm, passage 63 mm, r0 18 mm, quarter symmetry"]
does_not_apply_when:
  families: []
  contexts:
    - "a body without a near-d downstream passage (the position knob is the slot/onset delay there)"
    - ">= 11.6 kHz claims without the Psi01 bracket pair"
evidence:
  - relation: supports
    ref: "docs/evidence/hf16k_wp3_v4_2026-12-01/README.md"
    locator: "Results table, ctl vs pos_early"
    note: "[measured-here]"
review: {by: inherited, on: 2026-12-02, level: not_independently_checked}
code_anchors:
  - {path: tools/geometry/trackb_configs.py, symbol: with_pinch}
supersedes: []
---
This is the first same-depth position comparison in the program (earlier position evidence confounded depth, D-1 and the
slot). It upgrades the position reading in KH-025 from "consistent" to measured: the cross-plane structure appears when
the waist is upstream, and disappears when it sits at z ~55 mm.
