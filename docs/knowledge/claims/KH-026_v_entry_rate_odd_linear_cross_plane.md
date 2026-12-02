---
id: KH-026
short_title: Changing only the V opening rate near the throat moves H, V and D together, odd and ~linear in dV
status: supported_with_scope
kind: empirical_result
statement: >
  On the v04+waist compact R-OSSE body, a QT-style V-only entry change (dV, z 14-180 mm, H geometry bit-identical)
  changes all three planes: dV -12 widens H/V/D by ~+20 deg at 8-9 kHz and narrows V/D from 11.6 kHz; dV +12 does the
  opposite. The response is odd in dV and close to linear (|dV| 12 ~ 2 x |dV| 6). H and V must be developed together.
scope:
  families: [sculpted_rosse_dir_v2p_entry_v1]
  sources: []
  mounting: [free_standing_rolled_return]
  band_hz: [4000, 16000]
  units: deg
  conditions: ["piston and Psi01 bracket; >= 11.3 kHz sign is phase-dependent up to 12 kHz"]
does_not_apply_when: {families: [], contexts: []}
evidence:
  - relation: supports
    ref: "docs/evidence/hf16k_entry_2026-12-01/README.md"
    locator: "Batch 3 - sign test; compare_entry.txt"
    note: "[measured-here]"
  - relation: supports
    ref: "docs/evidence/hf16k_trackb_screen_2026-12-01/README.md"
    locator: "Finding 4 (dV -6 on the Track B m70 body raises H min 42 -> 48)"
    note: "[measured-here] same sign on a different construction"
review: {by: inherited, on: 2026-12-01, level: not_independently_checked}
code_anchors: [{path: hornlab_search/design/generators/sculpted_rosse_dir_v2p_entry_family.py, symbol: profile}]
supersedes: []
---
