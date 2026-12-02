---
id: KH-028
short_title: Entry-tangent widening measured with a flat source cap is a wavefront-mismatch artefact
status: unreviewed
kind: empirical_result
statement: >
  An apparent constant-directivity gain from an entry tangent (wall and throat angle held continuous) measured with a
  flat piston cap is not a geometry effect. With the cap curvature matched to the entry cone (radius = 18 / sin theta_d
  mm, the ATH spherical-waveformer analogue) the widening bump and the on-axis dip disappear. On the HF16K Track B body
  with theta_d 22 deg: 11.3 kHz H/V/D45 83.7/76.7/79.7 deg with a flat cap (axis -2.8 dB, DI 9.46, DI step 1.71 dB)
  becomes 58.0/55.6/57.5 deg with the matched cap (axis +1.9 dB, DI 13.52, step 0.27 dB); t22 matched (8-12.7 kHz H miss
  10.1 deg) is then no better than t15 matched (13.9). A flat cap injects its own ripple even at 15 deg (axdip 2.1 -> 0.5,
  DI step 1.03 -> 0.36 dB with the matched cap).
scope:
  families: [rx_inspired_continuous_v1]
  sources: []
  mounting: [free_standing_rolled_return]
  band_hz: [8000, 12700]
  units: "deg, dB"
  conditions: ["entry tangent 15-22 deg held continuous with the wall; cap held fixed at one geometry per pair"]
does_not_apply_when:
  families: []
  contexts:
    - "no entry tangent (theta_d ~ 2 deg): the cap sag is then < 0.4 mm and the pairing cannot separate"
    - "a source model with a verified driver exit wavefront (use that instead of either cap)"
evidence:
  - relation: supports
    ref: "docs/evidence/hf16k_trackD_2026-12-01/README.md"
    locator: "F2 section; compare_f2_t22.json, compare_f2_t15.json"
    note: "[measured-here]"
  - relation: contradicts
    ref: "docs/evidence/hf16k_trackD_2026-12-01/README.md"
    locator: "F1 section (the flat-cap reading this supersedes)"
    note: "[measured-here] F1's t22/t29 '8-12.7 kHz gain' is withdrawn"
review: {by: inherited, on: 2026-12-01, level: not_independently_checked}
code_anchors: [{path: tools/analysis/hf16k_compare.py, symbol: per_freq}]
supersedes: []
---
Consequence for the program: entry tangent is not a CD lever (`hf16k_throat_mechanisms_2026-12-01/07_HANDOFF` row 26),
and any future entry-angle or throat-angle claim must state which cap it was measured with. The Psi01 bracket
(KH-017/KH-018) remains the separate source-uncertainty axis; a matched cap does not replace it.
