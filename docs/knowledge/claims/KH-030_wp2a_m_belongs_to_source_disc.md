---
id: KH-030
short_title: The WP2a equal-volume normalisation m belongs to the 36 mm source disc, and alpha=+1 is a stress test (a01 ~ 0.70)
status: unreviewed
kind: empirical_result
statement: >
  For the r0 = 18 mm (36 mm) source disc, the equal-volume normalisation of the WP16 J0 exit profile is
  m = 0.4324 in every mesh tested: v04+waist EPW8 (13 523 dofs) and the Track C body c5_p65h25 (10 632 dofs), where a
  simultaneous alpha +1 / alpha -1 pair re-fits m = 0.432403 (p5-p95 0.43232-0.43248, median |Im m| 1.2e-5,
  n = 17 195) and predicts alpha -1 from alpha +1 to within 0.00045 dB (H) / 0.00034 dB (V). Because the zero-mean
  part is 69.67 % Psi01, alpha = +1 drives a Psi01 participation of a01 ~ 0.70: it is a 3.5x stress test, not the
  standard bracket. The standard bracket is a01 = 0.2 evaluated at four phases (0/90/180/270), with 0.5 and 1.0 as
  stress tests.
scope:
  families: [rx_inspired_continuous_v1, directional_parent_v1]
  sources: []
  mounting: [free_standing_rolled_return]
  band_hz: [4000, 16000]
  units: "dimensionless m; a01 re the plane mode (Makarski normalisation)"
  conditions: ["36 mm round source, r0 18 mm, quarter symmetry, equal volume velocity"]
does_not_apply_when:
  families: []
  contexts:
    - "a different source radius: m must be re-fitted or recomputed for the new disc"
    - "a measured driver wavefront: use the measured excitation instead of this bracket"
evidence:
  - relation: supports
    ref: "docs/evidence/hf16k_wp0_bracket_2026-12-01/README.md"
    locator: "sec. 2 normalisation; wp2a_trackC_p65h25.json"
    note: "[measured-here] m re-fit and linearity check on the Track C mesh"
  - relation: supports
    ref: "docs/evidence/hf16k_src_2026-12-01/README.md"
    locator: "Method and linearity check (v04 fit 0.43241)"
    note: "[measured-here] original WP2a fit"
review: {by: inherited, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: docs/evidence/hf16k_src_2026-12-01/analyze_wp2a.py, symbol: main}
supersedes: []
---
Consequence: every >= 11.6 kHz statement must quote the a01 and the phase, not "alpha +1". The corrected Track C
numbers are in the WP0 evidence: at a01 = 0.2 the 12.7-16 kHz H band moves +/-10 deg, while at a01 = 1.0 it spans
27-92 deg with the on-axis level down 15 dB - the latter is a failure scenario, not a design uncertainty.
