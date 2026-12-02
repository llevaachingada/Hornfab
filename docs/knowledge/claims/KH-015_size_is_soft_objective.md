---
id: KH-015
short_title: For new v11+ campaigns product size is a soft objective, not a validity gate
status: supported_with_scope
kind: design_preference
statement: >
  For new v11+ scored searches and screening campaigns, product size enters as a soft penalty with
  an explicit envelope, and a geometry larger than the product box is not thereby invalid; a hard
  size refusal is policy drift unless an owner-approved exception is recorded.
scope:
  conditions: [objective_version_11_or_later, new_scored_search]
  units: mm for envelope; dimensionless utilisation
does_not_apply_when:
  contexts: [retrofitting_historical_recipes, mixing_size_scores_on_resume, hard_refusing_geometry_to_fit_a_product_box]
evidence:
  - relation: supports
    ref: docs/knowledge/SIZE_POLICY.md
    locator: "default for new v11+ scored campaigns; mathematical contract"
    note: "this claim routes to the policy; it does not restate its numbers"
  - relation: supports
    ref: hornlab_search/config.py
    locator: "EnvelopePolicy / envelope_policy (enforce, max_utilization, sanity_max_mm)"
  - relation: supports
    ref: hornlab_search/objective/size_penalty.py
    locator: soft_penalty
  - relation: supports
    ref: hornlab_search/search/campaign_size_policy.py
    locator: "resolved-config validation before queueing"
  - relation: contradicts
    ref: docs/knowledge/claims/KH-001_keele_mouth_heuristic.md
    locator: "historical hard-envelope practice"
    note: "older hard product-box refusal advice is superseded for new campaigns; the heuristic claim itself is unaffected"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/config.py, symbol: "EnvelopePolicy / envelope_policy"}
  - {path: hornlab_search/objective/size_penalty.py, symbol: soft_penalty}
  - {path: hornlab_search/search/campaign_size_policy.py, symbol: "resolved config validation"}
supersedes: []
---

# KH-015: size is a score term, validity is separate

Read `docs/knowledge/SIZE_POLICY.md` for the actual contract; this record exists so a retrieval
query about "too big" or "envelope" lands on the current policy instead of an older dossier that
treated the product box as a physical limit.

Two hard boundaries that survive the policy change:

- physical validity and real resource/safety guards are not softened;
- historical run briefs are never rewritten, and size scores are never mixed on resume.
