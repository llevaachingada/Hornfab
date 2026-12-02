---
id: KH-011
short_title: Coverage angles are total included angles
status: supported_with_scope
kind: implementation_behavior
statement: >
  `target.coverage_h_deg` and `target.coverage_v_deg` are total included angles (>0, required),
  so a request for "80x50" is not a request for +/-80 by +/-50, and the vertical asymmetry pair
  must sum in magnitude to the stated total.
scope:
  conditions: [any_brief]
  units: degrees, total included
does_not_apply_when:
  contexts: [reading_a_coverage_as_a_half_angle, treating_a_coverage_as_a_mouth_dimension]
evidence:
  - relation: supports
    ref: hornlab_search/targets/spec.py
    locator: "coverage_h_deg / coverage_v_deg required non-None, must be >0; _validate_v_asymmetry"
  - relation: supports
    ref: hornlab_search/config.py
    locator: "axisymmetric + unequal coverage refused"
  - relation: qualifies
    ref: docs/knowledge/claims/KH-001_keele_mouth_heuristic.md
    locator: "angle A about 0.9 B in the patent's own convention"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/targets/spec.py, symbol: "coverage_h_deg / coverage_v_deg / _validate_v_asymmetry"}
supersedes: []
---

# KH-011: 80x50 means 80 total, not +/-80

Consequences that have caused real confusion:

- an "80x50" horn does not need a mouth sized for +/-80;
- `coverage_v_up_deg` / `coverage_v_down_deg` must be supplied together and sum in magnitude to
  the vertical total;
- an axisymmetric horn cannot have unequal H and V coverage — that combination is refused;
- the Keele heuristic's own angle symbol follows the patent's convention and must be read there,
  not substituted by a total angle.

Coverage target and achieved beamwidth remain different things (see KH-012 and `coverage_total_angle`).
