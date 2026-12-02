---
id: KH-029
short_title: V-slowing authority is body-dependent - it helps an unpinched throat and hurts a natively pinched one
status: unreviewed
kind: heuristic
statement: >
  Slowing the V start angle (signed a0 anchors, dV < 0) is not a portable knob. On the unpinched v04+waist body a near-throat
  slowdown (z 14-90 mm) is the cleanest HF lever found: 8-12.7 kHz H corridor miss 7.5/5.7/4.7 deg at dV -6/-9/-12, V held
  flat (spread 8.7 deg) and only a 1.0 dB on-axis dip. On the natively pinched Track C body (pinch w/d 0.75, H flare-onset
  delay 25 mm) the same dV -8 breaks the 8-12.7 kHz band (H miss 1.3 -> 6.2 deg, H spread 49.6) and the top band (H min
  52.6 -> 41.9 deg) while lengthening the horn 178.4 -> 192.6 mm. On the Track B deep pinch (w/d 0.55) dV -8 only trims band
  averages (8-12.7 H miss 13.7 -> 12.6, 12.7-16 H min 54.5 -> 62.9) and does not touch the 9.5-12 kHz event.
scope:
  families: [rx_inspired_continuous_v1, directional_parent_v1]
  sources: []
  mounting: [free_standing_rolled_return]
  band_hz: [4000, 16000]
  units: "deg"
  conditions: ["36 mm throat; dV -6 to -12 deg; V slowdown applied near the throat"]
does_not_apply_when:
  families: []
  contexts:
    - "V rate changed together with H (dH = dV): the H gain vanishes, it is a plane-asymmetry effect"
    - "bodies without a native waist: only the v04+waist case is measured positive"
evidence:
  - relation: supports
    ref: "docs/evidence/hf16k_trackA_2026-12-01/README.md"
    locator: "rows 14-16 of the 07 handoff table; dose and support arms"
    note: "[measured-here] positive case"
  - relation: contradicts
    ref: "docs/evidence/hf16k_trackC_2026-12-01/README.md"
    locator: "round b2 finding 3 (c5_p75h25_vm8)"
    note: "[measured-here] negative case on a pinched body"
  - relation: supports
    ref: "docs/evidence/hf16k_trackb_screen_2026-12-01/README.md"
    locator: "screen 2 finding 1 (d55_vm8)"
    note: "[measured-here] neutral case at a deep pinch"
review: {by: inherited, on: 2026-12-01, level: not_independently_checked}
code_anchors: [{path: tools/geometry/trackb_configs.py, symbol: with_pinch}]
supersedes: []
---
Refines KH-026 (V-rate authority is odd and ~linear in dV, cross-plane) by bounding where it can be used: pick the
body first, then the V rate. The dV knob also changes realised depth (178.4 -> 192.6 mm at dV -8 on the Track C body),
so an A/B on dV alone must hold the depth or report it.
