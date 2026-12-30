---
id: KH-063
short_title: Neither path debt nor a round-horn launch model ranks our open horns better than the simple release rule
status: supported_with_scope
kind: empirical_result
statement: >
  Against stored 3D widths, a beam rule based on the path difference between centre and wall is no better than the release rule of
  KH-048 on 1,095 horns, and a one-plane round-horn wave model has a correlation of -0.28 for the horizontal beam at 12.7 kHz on 79
  strongly shaped 1-inch-scale horns.
scope:
  families: [directional_parent_v1, sculpted_rosse_dir_v2p]
  sources: []
  mounting: [free_standing_rolled_return]
  band_hz: [6300, 16000]
  units: "degrees, correlation"
  conditions: ["ideal piston source", "stored pools of 296 and 799 horns; 12.7 to 16 kHz data on 79 and 29 of them"]
does_not_apply_when:
  families: []
  contexts:
    - "sizing a thin-channel part, where path debt is the design quantity"
    - "a nearly round throat: the round model matched the R5 horn within about 2 degrees"
evidence:
  - relation: supports
    ref: "docs/evidence/lensguide_checks_2026-12-30/README.md"
    locator: "checks 10 and 11"
    note: "[calculated against stored solves]"
review: {by: parent, on: 2026-12-30, level: checked}
code_anchors: []
supersedes: []
---
A negative result, kept so nobody spends time on it again. It is one more case of [KH-010](KH-010_thin_channel_not_open_horn.md).
