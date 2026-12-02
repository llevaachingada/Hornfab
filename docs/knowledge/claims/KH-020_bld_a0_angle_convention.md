---
id: KH-020
short_title: BLD a0 is a half-angle; signed per-azimuth expression cos⁴ψ ≡ sin⁴φ; ψ=0 at H
status: supported_with_scope
kind: implementation_behavior
statement: >
  In the R-OSSE formula for BLD, a0 is a half-angle (the PDF quote "value is 7.5°, giving a total
  opening angle of 15°" confirms *0.5); the BLD expression a0(ψ) = 8 − 35·cos⁴(ψ) with ψ=0 at H
  is exactly equivalent to a0(φ) = 8 − 35·sin⁴(φ) with φ=0 at V; a negative value means a
  convergent throat wall; at H (ψ=0) a0 = −27 deg; at V (ψ=90°) a0 = +8 deg; at D (ψ=45°) a0 = −0.75 deg.
scope:
  families: [sculpted_rosse_dir_v2p, rx_inspired_continuous_v1]
  sources: [SRC-BATIK-ROSSE, SRC-BATIK-BLD]
  mounting: [freestanding_shell, enclosure]
  band_hz: [1000, 20000]
  units: "degrees (half-angle)"
  conditions:
    - "R-OSSE rev7 formula with BLD azimuth expression"
    - "ψ=0 convention must be declared in every config"
does_not_apply_when:
  contexts:
    - "scalar (axisymmetric) a0 — does not carry an azimuth expression"
    - "other R-OSSE designs that do not use a cos⁴/sin⁴ azimuth law"
evidence:
  - relation: supports
    ref: "SRC-BATIK-ROSSE"
    locator: "rev7 PDF p.4 and p.10: 'a0: Throat opening angle (*0.5) deg' and 'value is 7.5°, giving a total opening angle of 15°'"
    note: "Full text read this session via jina.ai proxy; confirms half-angle convention"
  - relation: supports
    ref: "docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/05_SENIOR_PLAN_DIRECTIONAL_CONSTRUCTION_AND_DRIVER_INTERFACE.md"
    locator: "sec. 1 table: 'a0 = 8 − 35 cos^4(psi) (psi 0 = H; identical to the owner's 8 − 35 sin^4(phi) with phi from V)'"
    note: "CAD-verified statement from R4_entry build"
  - relation: supports
    ref: "docs/evidence/directional_sculpt_bld_landscape_2026-11-29/README.md"
    locator: "BLD parameter block confirmed R4_entry CAD-verified"
    note: "Independent geometry evaluation with formula: a0(ψ=0)=−27, a0(ψ=90°)=+8 measured-here"
  - relation: supports
    ref: "docs/research/typologies/sculpted_throat_2026-11-25/02_REFERENCE_AND_REPO_AUDIT.md"
    locator: "sec. 2.3: p=0 is +x; pinch at p=90°; recipe reproduces STL wall to 0.082 mm RMS"
    note: "STL frame confirmed: sin⁴ form with p=0 yields a0=+8, p=90 yields a0=−27"
review:
  by: inherited
  on: 2026-12-01
  level: not_independently_checked
code_anchors: []
supersedes: []
---

## Supporting notes

The two formula forms are mathematically equivalent: sin⁴(φ) = cos⁴(90°−φ), so ψ = 90°−φ.
The cos⁴ form is used in `05_SENIOR_PLAN` for consistency with the in-repo convention where
ψ=0 is the converging (H) direction. Any config that uses the sin⁴ form MUST state φ=0 at V.

Diagonal half-angle (ψ=45°): a0 = 8 − 35·(1/√2)⁴ = 8 − 35·0.25 = −0.75 deg. [measured-here]
