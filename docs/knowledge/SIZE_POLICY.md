# Product size policy (owner amendment 2026-11-30)

CURRENT. AGENTS.md controls precedence. This document describes the existing
size5 scoring and new launch admission guard; it is not a new acoustic objective.

## Default for new v11+ scored campaigns

Use the existing product dimensions appropriate to the driver/brief. Explicitly
declare:

```yaml
envelope:
  max_mouth_w_mm: 600  # example only
  max_mouth_h_mm: 480
  max_depth_mm: 480
  enforce: false
  max_utilization: 1.30
  sanity_max_mm: 1200
  soft_penalty: {weight: 1.0, tolerance: 0.05}
```

Product fit is a reporting/promotion gate, not a validity gate. Candidate limits
are min(product dimensions * 1.30, 1200 mm). Actual DOF, topology, source coupling,
resource and numerical constraints still apply. The 130% ceiling and weight are
the established baseline, not a proven optimal physical limit. An alternative
requires an owner-approved recorded reason; don't invent approval. Never alter
historical configurations in place. New score/brief/bounds identities are separate.

## Mathematical contract

Minimize J_total = J_acoustic + w * (max(0,u-1)/t)^2, where u is max(W/W0,H/H0,D/D0)
measured from the solved mesh with declared symmetry restored. Size5 adds 0, 1, 4,
16, 36 J for 0%, 5%, 10%, 20%, 30% overshoot. Unknown dimensions are not free.
No reward for shrinking already compliant designs. Keep measured W/H/D,
size_feasibility, J_acoustic, size_penalty, size_utilization and total J separately.
The solver bounding box is not authoritative CAD/print fit; mounting and flange
dimensions need separate authority. A candidate ceiling is not a measured VRAM limit.
Do not conflate invalid_geometry, invalid_envelope and resource failure.

## Enforcement and review

- New stock CLI search and screen run: central campaign_size_policy.require_new_campaign
  validates the resolved config before solving. It prints actual policy and a
  composite admission identity that includes soft penalty, plus the resolved brief
  fingerprint. CLI --size-policy-exception "owner-approved specific reason" permits
  a nonbaseline experiment. No global environment bypass. Legacy objective versions
  retain their previous admission semantics; dry-run, historical verify and read
  operations are not new scored campaigns. Resumes retain their saved size policy,
  including weight/tolerance, even with --allow-config-change.
- Individual CPU-only preflight: .venv/Scripts/python.exe -m hornlab_search.search.campaign_size_policy --config PATH (optional --brief and --optimizer).
- Stock night runner: validate via tools/run_campaign_night.py --night PATH --dry-run;
  recheck each unstarted job before hygiene. Structured search jobs use
  size_policy_exception; explicit command argv passes --size-policy-exception.
  Arbitrary custom wrappers are not automatically recognized. Authors must call
  the shared validator on new scored launches. Historical fixed-response studies
  may legitimately have different policies. GUI run/search inherits the CLI gate;
  the API can forward size_policy_exception; do not silently override via UI.
- Metric-composite/Pareto BO: size5 production admission is refused until explicit
  versioned acoustic+size parity is implemented. This is a safety block, not the
  complete size-aware BO implementation. Scalar BO size5 requires a verified total-J
  cohort and proposal/finalist parity; no cross-identity pooling without replay.
- Do not edit generator-local constraints into a product-box check. Test a valid
  inside design, valid oversized design through dispatch/mesh/evaluator (mock solver
  in CI), a candidate-ceiling exceedance, true invalid geometry and resource failure.
  Retain digest-bound historical recipes and add a new family version if needed.
- If the name of a brief and the embedded envelope disagree, the resolved envelope
  wins; do not trust a name or description. Run policy preflight before GPU.
- Actual manufacturing fit remains separate from solver mesh bounds; retain the
  earlier size-aware evidence and outstanding calibration, replay, policy-aware
  findings and family coverage work.

See objective/size_penalty.py, config.envelope_policy, design/size.py,
search/evaluate.py, objective/replay.py, search/campaign_size_policy.py and
docs/evidence/size_aware_2026-11-24/HANDOFF.md.
