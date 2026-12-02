---
id: KH-004
short_title: bb_h is a geometry blend amplitude, not a coverage target
status: supported_with_scope
kind: implementation_behavior
statement: >
  `bb_h`/`bb_v` set the azimuthal blend weight lambda(psi) = bb_h*cos^2(psi) + bb_v*sin^2(psi)
  that moves the wall toward the CD-backbone wall angle; they are dimensionless geometry mix
  amplitudes, and changing one does not by itself set, guarantee or measure a coverage angle.
scope:
  families: [rolled_family_rect_bb_v1, klangfilm_lame_hv_bb_v1, rows_bb_v1]
  sources: [geometric_wall_blend]
  mounting: [free_standing]
  units: dimensionless, [0, 1]
  conditions: [parent rows present, quarter-symmetric recipe]
does_not_apply_when:
  families: [lecleach_swept_hv, sculpted_rosse_meridians_v1, directional_throat_v5]
  contexts: [claiming_a_coverage_angle_change_without_a_solve, claiming_an_hf_only_effect]
evidence:
  - relation: supports
    ref: hornlab_search/design/generators/_cd_backbone_v1.py
    locator: "lambda(psi) definition, BB_KNOB_KEYS, MAX_BODY_SUM"
    note: "blend law and its bounds are explicit in code"
  - relation: qualifies
    ref: docs/knowledge/FAMILY_LAWS.md
    locator: "bb_v dossier range 0-0.5 vs the code bound of 1.0"
    note: "the dossier range is narrower than the implemented bound; the dossier is not the schema"
  - relation: qualifies
    ref: docs/knowledge/claims/KH-016_bb_h_hf_widening_loading_trade.md
    locator: "predeclared dose experiment on the rolled body"
    note: "on one solved body raising g_bb_h did widen H at 8 kHz, at a measured loading cost; that empirical result is a consequence of the geometry change, not a coverage setting (KH-016)"
  - relation: contradicts
    ref: docs/research/typologies/rx_freestanding_2026-11-28/15_PROPOSAL_ONSET_AWARE_CD_TERMS.md
    locator: "onset-aware CD term proposal"
    note: "proposes coupling geometry change to an onset term; that proposal is not implemented and does not make bb_h a coverage knob"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/design/generators/_cd_backbone_v1.py, symbol: "lambda / BB_KNOB_KEYS / MAX_BODY_SUM"}
  - {path: hornlab_search/design/generators/cd_backbone_family.py, symbol: KIND}
supersedes: []
---

# KH-004: `bb_h` is a blend amplitude

The blend is a wall-angle mix, so an increase in `bb_h` changes the *geometry* in the H
azimuth. Whether the resulting HF horizontal pattern is wider, narrower, or unchanged is an
empirical question about a specific geometry, brief and mesh, and must be answered from that
family's own measured evidence.

## Common incorrect transfer

WRONG: "raise `bb_h` to get 90 degrees of H coverage."

CORRECT: raising `bb_h` mixes more CD-backbone wall angle into the H azimuth. Coverage is a
consequence to be measured, not a setting. `coverage_h_deg` (KH-011) is the target and it is a
total included angle.

## Limits

A local predeclared experiment does link `bb_h` to HF horizontal coverage, but only as an empirical result on
one solved rolled body: raising `g_bb_h` widened H at 8 kHz (54.8 deg control to 65.7 deg at 0.50 and 77.9 deg
at 1.00), at a measured throat-loading cost. See **KH-016**; the route is
`bb_h_hf_horizontal` (`coverage: covered` for that empirical sub-question, not for a general law). That result
is a consequence of the geometry change measured under one brief, mesh and objective identity — it does not
make `bb_h` a coverage setting. A lowest-J trial is still not an accepted design: loading can fail while J
improves, and J is non-monotone on this axis.
