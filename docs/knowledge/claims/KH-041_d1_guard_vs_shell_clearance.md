---
id: KH-041
short_title: On the HF16K body the shell clearance, not the 45-degree D-1 guard, is the binding constraint on diagonal contraction
status: unreviewed
kind: empirical_result
statement: >
  In the v4 downstream construction (a C2 radial window with a cos^p psi diagonal weight on the v2 forward wall), every
  window steep enough to reverse the diagonal wall enough to trip the legacy D-1 guard (ps >= 45 deg) also closes the
  3 mm shell plus 2 mm clearance in the same build. Measured on the p75, p85 and unpinned bodies at wall_thickness 3 mm:
  windows of -19 mm over 32-36 mm build under all three diagonal policies (d1_45, v_protect_675, physical_only) because
  they never reverse; -20 mm over 30 mm fails clearance (7.38 mm < 8.00 mm) under all three; -20 mm over 20 mm trips the
  45 deg guard and then fails clearance under the freer policies (2.37 mm). No buildable geometry distinguishes the three
  policies. D-1 is therefore not the binding constraint on this construction - the shell is.
scope:
  families: [directional_parent_v4]
  sources: []
  mounting: [free_standing_rolled_return]
  band_hz: []
  units: "mm"
  conditions: ["wall 3 mm, clearance requirement 2t + 2 mm, quarter symmetry, r0 18 mm, mouth ~366-384 mm"]
does_not_apply_when:
  families: []
  contexts:
    - "a construction with a locally thinner wall or an outer shell that follows the contraction"
    - "bodies with a substantially larger wall separation (larger mouth or shallower waist)"
evidence:
  - relation: supports
    ref: "docs/evidence/hf16k_wp2_v4_kernel_2026-12-01/README.md"
    locator: "D-1 policy comparison table"
    note: "[measured-here, CPU mesh build]"
review: {by: inherited, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/design/generators/directional_parent_v4_family.py, symbol: guard_error}
  - {path: hornlab_search/design/generators/_directional_sculpt_v4.py, symbol: apply_downstream}
supersedes: []
---
Implication: the D-1 owner question is not answerable by policy alone. Either the shell/clearance construction changes,
or the diagonal-contraction direction is closed for this body regardless of the policy. Recorded so no future pass
reopens the policy flip expecting a different result.
