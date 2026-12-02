---
id: KH-022
short_title: BLD original throat r0=12.7 mm (1-inch); landscape study rescaled to r0=18 mm
status: supported_with_scope
kind: implementation_behavior
statement: >
  The original ST260-BLD CAD (at-horns.eu/ext/ST260-BLD-*.zip) has throat radius r0=12.7 mm,
  matching a 1-inch (25.4 mm bore diameter) compression driver. The HornLab directional-sculpt
  landscape study (R4_entry, 2026-11-29) rescales the same BLD azimuth law a0(ψ)=8−35·cos⁴(ψ)
  to r0=18 mm (36 mm bore diameter, 1.4-inch driver class) while holding k, q, r, m, b, a fixed.
  Realised waist and area coordinates are reported for r0=18; they do not transfer directly to
  r0=12.7. Pinch RATIO (r_min/r0=0.359) is preserved under rescaling.
scope:
  families: [directional_sculpt_bld_landscape]
  sources: [SRC-BATIK-BLD]
  mounting: [freestanding_shell, enclosure]
  band_hz: []
  units: "mm (throat radius), ratio (r_min/r0)"
  conditions:
    - "BLD formula held fixed; only r0 changes"
does_not_apply_when:
  contexts:
    - "compact 80×50 mm goal — further rescaling or partial BLD law may apply"
evidence:
  - relation: supports
    ref: "docs/research/typologies/sculpted_throat_2026-11-25/02_REFERENCE_AND_REPO_AUDIT.md"
    locator: "sec. 2.1: r0=12.7 mm confirmed from STL circular flange ring at z=0"
    note: "[measured-here]"
  - relation: supports
    ref: "docs/evidence/directional_sculpt_bld_landscape_2026-11-29/README.md"
    locator: "R4_entry r0=18 mm; H waist z=36.9 mm, rH/r0=0.359, orth/waist=4.94"
    note: "[measured-here] landscape rescale; pinch ratio matches 4.80/12.7=0.378 within STL measurement tolerance"
review:
  by: inherited
  on: 2026-12-01
  level: not_independently_checked
code_anchors: []
supersedes: []
---
