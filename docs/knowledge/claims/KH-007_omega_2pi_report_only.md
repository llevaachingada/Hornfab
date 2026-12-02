---
id: KH-007
short_title: cd_omega_2pi is report-only and its -1.0 is a sentinel, not a measurement
status: supported_with_scope
kind: implementation_behavior
statement: >
  The forward-region solid-angle term is computed and reported but never enters the weighted sum,
  and an unavailable value is marked with a sentinel of -1.0 rather than being approximately
  estimated.
scope:
  conditions: [objective_version_11]
  sources: [SRC-SRIDHAR-1017743JAES20190022]
  units: dimensionless, ratio to 2*pi
does_not_apply_when:
  contexts: [treating_-1_as_a_physical_solid_angle, describing_it_as_a_weighted_objective_term]
evidence:
  - relation: supports
    ref: hornlab_search/metrics/cd.py
    locator: "cd_omega_2pi / _omega_forward_region, sentinel handling"
    note: "sentinel and grid-consistency check are explicit in code"
  - relation: supports
    ref: hornlab_search/objective/scalar_v11.py
    locator: "report-only wiring of the cd block"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/metrics/cd.py, symbol: "cd_omega_2pi / _omega_forward_region"}
  - {path: hornlab_search/objective/scalar_v11.py, symbol: "cd report block"}
supersedes: []
---

# KH-007: a sentinel is not a number to plot

`-1.0` means "this grid does not describe the balloon". Plotting it as a real solid angle of
`-1` (or silently dropping the row) both misreport the run. The correct report is "unavailable,
because the balloon grid did not match".

This term does not move J. A change in it is not an improvement, and a search cannot be steered
by it.
