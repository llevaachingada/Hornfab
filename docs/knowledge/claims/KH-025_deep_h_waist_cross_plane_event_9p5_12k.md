---
id: KH-025
short_title: A deep H waist with a V-wide section produces a 9.5-12 kHz cross-plane event (V collapse then balloon)
status: unreviewed
kind: hypothesis
statement: >
  On the Track B body, a native H waist with realised w/d <= 0.70 and V/H aspect 1.8-2.4 at the waist produces a
  narrow-band event at 9.5-12 kHz: V -6 dB width collapses (~29 deg at 10 kHz for w/d 0.55) then balloons (~88 deg at
  12 kHz), on-axis drops up to 2.6 dB, DI dips 3.5 dB and throat Re(Z) dips to ~0.87. The event onset is geometric
  (moves <= 3.5 deg under the Psi01 bracket) and moves down in frequency when V is opened. Hypothesis: a transverse
  (V-direction) mode of the V-wide waist section - the same family as the 8.48 kHz neck mode in the directional lane.
scope:
  families: [rx_inspired_continuous_v1]
  sources: []
  mounting: [free_standing_rolled_return]
  band_hz: [9500, 12700]
  units: "deg, dB"
  conditions: ["36 mm throat; waist z 23-28 mm; V opening at waist 46-56 mm"]
does_not_apply_when:
  families: []
  contexts: ["w/d >= 0.85 (event not seen)"]
evidence:
  - relation: supports
    ref: "docs/evidence/hf16k_trackb_screen_2026-12-01/README.md"
    locator: "Finding 2; per-frequency tables d55, m70coord, m70vm6"
    note: "[measured-here]"
review: {by: inherited, on: 2026-12-01, level: not_independently_checked}
code_anchors: [{path: tools/analysis/hf16k_compare.py, symbol: per_freq}]
supersedes: []
---
Test in flight: `runs/nights/hf16k_trackb_b2_2026-12-01.yaml` (aspect via dV, azimuth exponent n, waist position via k).
Confirm with a field plot (`tools/analysis/directional_field_planes.py`) before upgrading the status.

**Dated result (2026-12-01 evening).** The b2 screen did not confirm the aspect/exponent reading: V/H aspect 2.43 -> 2.04
(dV -8) and n 3 do not remove the event (d55_vm8 still V 28.9 deg at 10.1 kHz, 86.2 at 12 kHz, axis 4.5 -> -0.9 dB,
Re(Z) 0.87 at 12.7 kHz), and lowering realised w/d to 0.45 *raises* the waist aspect to 3.31 because only H contracts.
The **position** axis is still untested (its arm died at mesh build); the strongest contrast on record is Track C c2 -
a similar pinch placed at z 54.5 mm inside a 61 mm near-d passage - which shows no event. Status stays `unreviewed`;
the mechanism is still `hypothesis`. Evidence: `docs/evidence/hf16k_trackb_screen_2026-12-01/README.md` (screen 2),
`docs/evidence/hf16k_trackC_2026-12-01/README.md`.
