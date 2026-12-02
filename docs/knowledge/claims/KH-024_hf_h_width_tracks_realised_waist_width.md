---
id: KH-024
short_title: On a continuous signed-a0 R-OSSE body, 12.7-16 kHz H width tracks the REALISED H waist width
status: supported_with_scope
kind: empirical_result
statement: >
  For a native continuous H constriction (directional-sculpt v2 kernel, a0(psi) = 8 - A|cos psi|^4, 36 mm throat,
  ~380 x 330 x 180 mm 80x50 body), the mean miss of the H -6 dB width from a 70-90 deg corridor at 12.7-16 kHz falls
  monotonically with the realised waist width: 24.1 / 22.7 / 10.0 / 3.9 deg at w_min/d = 1.00 / 0.85 / 0.70 / 0.55
  (piston source). This is consistent with the aperture estimate sin(theta) ~ 0.6 lambda / w. The commanded pinch
  angle is not the controlling variable; realised width is.
scope:
  families: [rx_inspired_continuous_v1]
  sources: []
  mounting: [free_standing_rolled_return]
  band_hz: [12700, 16000]
  units: "deg (H -6 dB main-lobe width), w/d dimensionless"
  conditions:
    - "piston source; with the Psi01 bracket (alpha +1) part of the 14-16 kHz gain changes by -9 to -12.5 deg (m70)"
    - "16 kHz itself is not fixed (d55 ~55 deg)"
does_not_apply_when:
  families: []
  contexts:
    - "8-12.7 kHz: the same pinch adds a cross-plane event (KH-025) and does not improve H"
evidence:
  - relation: supports
    ref: "docs/evidence/hf16k_trackb_screen_2026-12-01/README.md"
    locator: "Findings 1 and 3; compare.txt band 12.7-16"
    note: "[measured-here] 4-16 kHz screens, EPW 8, balloon 1024"
  - relation: supports
    ref: "docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/03_WP4_CONTROLLED_DIFFRACTION_DESIGN.md"
    locator: "aperture ceiling table"
    note: "[inferred] the slot estimate this result is consistent with"
review: {by: inherited, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: tools/geometry/trackb_configs.py, symbol: realised}
  - {path: tools/analysis/hf16k_compare.py, symbol: summary}
supersedes: []
---
Search coordinate for Track B is realised w_min/d (bisection inverse onto A_pinch), never commanded a0 (vocabulary
`signed_start_angle_a0` forbidden equivalence "commanded a0 == realised passage width").
