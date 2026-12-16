---
id: KH-048
short_title: The wall-angle release rule has little average error above 6 kHz but about 14 deg scatter per horn
status: unreviewed
kind: empirical_result
statement: >
  Take the half beam angle as the wall angle at the half-width w where wall angle = asin(0.30 lambda / w), after the
  narrowest point. On 296 solved free-standing horns at 1-inch scale the mean horizontal error is -1 to +2 deg from 6.3 to
  12.7 kHz and -3 deg at 16 kHz, with 7-14 deg standard deviation and correlation 0.64 at 6.3 kHz, 0.04 at 10 kHz,
  0.61 at 12.7 kHz and 0.53 at 16 kHz. Vertical at 16 kHz is not predicted (correlation 0.17, error -19 deg).
scope:
  families: [directional_parent_v1, sculpted_rosse_dir_v2p]
  sources: []
  mounting: [free_standing_rolled_return]
  band_hz: [4000, 16000]
  units: "deg, real 1-inch frequencies"
  conditions: ["ideal piston source", "213 of 296 horns come from two searches and stop at 12.7 kHz; 79 have 12.7-16 kHz data"]
does_not_apply_when:
  families: []
  contexts:
    - "ranking single horns or replacing a solve"
evidence:
  - relation: supports
    ref: "docs/evidence/reference_speaker_2026-12-14/scripts/shape_rule.py"
    locator: "main, c = 0.3"
    note: "[measured-here] pool in data/shape_study/pool.npz"
review: {by: inherited, on: 2026-12-16, level: not_independently_checked}
code_anchors:
  - {path: docs/evidence/reference_speaker_2026-12-14/scripts/shape_rule.py, symbol: release}
supersedes: []
---
Useful for choosing proportions before a solve. The scatter is as large as the differences we care about.
