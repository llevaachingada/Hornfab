---
id: KH-050
short_title: In 755 solved wide horns, vertical steadiness goes with top and bottom lead and working mouth height, not outer height
status: unreviewed
kind: empirical_result
statement: >
  Across 755 archived ideal-source solves of wide free-standing horns scaled to a 12.7 mm exit radius, a random-forest
  fit (family-grouped validation) attributes 2.3 deg less vertical wobble (2.5-11.3 kHz) to raising the top-and-bottom lead
  over the sides from 0 to 64 mm, and 21 deg tighter vertical width at 2 kHz to raising the working mouth height (wall
  angle 60 deg) from 155 to 216 mm, while outer height adds -0.2 deg. Validation R2 is 0.45 for wobble and 0.81 for 2 kHz.
scope:
  families: [sculpted_rosse_dir_v2p, sculpted_rosse_dir_v2, beak_v1, klangfilm_lame_hv_core]
  sources: []
  mounting: [free_standing_rolled_return]
  band_hz: [900, 11300]
  units: "deg, mm, 1-inch scale"
  conditions: ["association, not a controlled test", "archive biased toward searched families", "no pinched horns"]
does_not_apply_when:
  families: []
  contexts:
    - "horns with a side-wall throat constriction"
    - "outer heights outside about 160-290 mm at 1-inch scale"
evidence:
  - relation: supports
    ref: "docs/evidence/reference_speaker_2026-12-14/scripts/archive_learn.py"
    locator: "printed table, rows V_wobble and V_2k"
    note: "[measured-here] CPU study of stored responses"
  - relation: supports
    ref: "https://patents.google.com/patent/US4308932A/en"
    locator: "description, mouth width relation and the 80 x 36 degree example table"
    note: "[published] separate mouth and wall length per plane; page opened 2026-12-16"
review: {by: inherited, on: 2026-12-16, level: not_independently_checked}
code_anchors:
  - {path: docs/evidence/reference_speaker_2026-12-14/scripts/archive_learn.py, symbol: X}
supersedes: []
---
Direct test queued: W01 against W07 (lead 15 against 0 mm) and the T pairs.
