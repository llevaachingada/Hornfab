---
id: KH-005
short_title: The listening-window term needs a balloon and degrades to a labelled fallback
status: supported_with_scope
kind: implementation_behavior
statement: >
  `cd_lw_db` is computed from a balloon over a defined H/V window with power weighting and a
  log-frequency band mean; with only H/V cuts it returns a cuts-based fallback that carries a
  status label, and that fallback is not a balloon-measured listening window.
scope:
  families: [any_horn_with_a_solved_balloon]
  sources: [SRC-SRIDHAR-1017743JAES20190022]
  units: dB
  conditions: [objective_version_11, at_least_two_in_band_samples]
does_not_apply_when:
  contexts: [presenting_a_cuts_fallback_as_a_balloon_result, claiming_a_flatness_term]
evidence:
  - relation: supports
    ref: hornlab_search/metrics/cd.py
    locator: "listening_window_metrics / _window_lw / cuts_fallback status"
    note: "the fallback and its status string are explicit"
  - relation: qualifies
    ref: docs/research/cd_metrics_2026-11-20/V11_CD_MATRIX.md
    locator: "v11 CD matrix"
    note: "the only local worked reference for these five metrics"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/metrics/cd.py, symbol: "listening_window_metrics / _window_lw"}
  - {path: hornlab_search/objective/scalar_v11.py, symbol: "v11 cd block"}
supersedes: []
---

# KH-005: the balloon requirement is part of the claim

Two failure modes follow directly from the implementation:

1. fewer than two in-band samples gives `nan`, not zero;
2. no balloon gives a cuts estimate with an explicit status.

Any comparison that mixes a balloon value with a cuts value is not a comparison. Report the
status with the number.

## Common incorrect transfer

WRONG: "`cd_lw` improved from 1.9 to 1.1 dB, so the horn is better."

CORRECT: only if both values share one complete score identity **and** both are balloon-derived.
State the status, the band and the window with the number.
