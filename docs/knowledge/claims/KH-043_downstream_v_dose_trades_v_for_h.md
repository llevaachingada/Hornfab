---
id: KH-043
short_title: Downstream V expansion trades V control for H width on a 60 percent waist; area compensation recovers V but not the corridor
status: unreviewed
kind: empirical_result
statement: >
  On the Track C/E body (native pinch w/d 0.60 at z 55.75, slot 25, passage 63 mm), a downstream V-plane window
  (C2 radial window at z 90 +/- 20 mm, sin^2 psi weight) has a monotone dose response that trades the wrong way for an
  80x50 corridor: +2/+4/+6 mm widens 8-12.7 kHz H (min 70.5 -> 72.8 -> 73.8 deg) and trims 12.7-16 kHz (H miss 13.7 ->
  12.9) but widens V (8-12.7 V miss 1.9 -> 1.4 -> 4.1 -> 6.8; 4-8 V miss 2.0 -> 2.9 -> 4.6 -> 6.6) and the 4-16 corridor
  miss degenerates 2.5 -> 2.7 -> 3.0 -> 4.0 deg. Area compensation at the window centre (cv 0.5 / 1.0, H contraction
  solved exactly) recovers V (8-12.7 V miss -> 1.5 / 0.5, better than the unpinned 1.9) while holding H (min 72.4 /
  72.0) and 4-16 H miss at 3.2-3.3, but not the H-plane corridor of the control (2.5). No dose beats the unpinned
  control on the combined corridor.
scope:
  families: [directional_parent_v4]
  sources: []
  mounting: [free_standing_rolled_return]
  band_hz: [4000, 16000]
  units: "mm, deg"
  conditions: ["36 mm source; window centre z 90, width 40, exponent 2; wall 3 mm; quarter symmetry"]
does_not_apply_when:
  families: []
  contexts:
    - "a different window position or width (the dose response is tied to z 90 / w 40)"
    - ">= 11.6 kHz claims without the bracket pair; these arms are piston-only"
evidence:
  - relation: supports
    ref: "docs/evidence/hf16k_wp3_v4_2026-12-01/README.md"
    locator: "Results table, v2/v4/v6/v4_cv50/v4_cv100"
    note: "[measured-here]"
review: {by: inherited, on: 2026-12-02, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/design/generators/_directional_sculpt_v4.py, symbol: solve_h_amp}
supersedes: []
---
Direction for the next experiment: use the window for the top band at low dose (v2 trims 12.7-16 with the least V
damage) rather than as an H-widening device, and do not raise the dose past +4 mm. The compensation machinery is
validated (realised section ratio exact) and can hold V while a different objective is pursued.
