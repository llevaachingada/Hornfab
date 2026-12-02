---
id: KH-040
short_title: cma_seed is a deterministic seed-pack proposal policy, not CMA-ES, and the trust-region symbol is not EGO
status: supported_with_scope
kind: implementation_behavior
statement: >
  `cma_seed` is a proposal policy that selects deterministically from a caller-supplied CMA archive
  seed list with no score math (`bo/policy.py:9`, `:1083-1097`) - it is neither CMA-ES optimisation
  nor EGO - and the trust-region selector in `bo/turbo.py` is the label
  `SELECTION_TRUST_REGION = "trust_region_acquisition"` (`:58`, used at `:414`), a selection reason
  string rather than an EGO implementation; no EGO symbol exists in this repository.
scope:
  families: []
  sources: []
  mounting: []
  band_hz: []
  units: "n/a (proposal-policy identity)"
  conditions:
    - "PROPOSAL_POLICIES is the closed six-item policy list (scalar, pareto, cma_seed, exploration, turbo, metric_composite_v1), bo/policy.py:55-56"
    - "the strict CMA reference implementation elsewhere in the tree is a separate identity (search/cma.py STRICT_PROTOCOL = 'strict-cma-v1', :72) and is not what cma_seed proposes with"
does_not_apply_when:
  families: []
  contexts:
    - "describing a run as CMA-ES because its policy was cma_seed"
    - "describing a turbo run as EGO, Bayesian optimisation with an EGO surrogate, or qLogNEI-plus-EGO"
    - "citing a symbol name as an implementation (the label is the implementation's output, not a paper's method)"
    - "treating a numerical J improvement as a listening result"
evidence:
  - relation: supports
    ref: hornlab_search/bo/policy.py
    locator: ":9 'cma_seed -- an explicit, caller-supplied CMA archive seed pack; no score math'; :45 POLICY_CMA_SEED; :55-56 PROPOSAL_POLICIES (six items); :72 'cma_seed/exploration are explicitly non-BO'; :1083-1097 deterministic selection, selection_reason 'cma_archive_seed'"
    note: "the policy's own docstring and dispatch say what it is and is not"
  - relation: supports
    ref: hornlab_search/bo/turbo.py
    locator: ":58 SELECTION_TRUST_REGION = 'trust_region_acquisition'; :414 selection_reason=SELECTION_TRUST_REGION"
    note: "a label emitted by a selector; nothing in the module implements an EGO acquisition/GP trust-region loop under that name"
  - relation: supports
    ref: hornlab_search/search/cma.py
    locator: ":72 STRICT_PROTOCOL = 'strict-cma-v1'; :113 returned as the protocol"
    note: "CMA-ES exists in this tree as its own protocol identity; it is not cma_seed"
  - relation: supports
    ref: docs/knowledge/research_routes.yaml
    locator: "route optimizer_claim: required_evidence 'the actual proposal policy from code (cma_seed is not BO)'; forbidden_equivalences 'cma_seed policy == CMA-ES optimisation', 'trust-region acquisition == EGO (no EGO symbol exists here)'"
    note: "the route already carries both bans; this claim names the code behind them"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/bo/policy.py, symbol: "PROPOSAL_POLICIES / POLICY_CMA_SEED / _seed_table dispatch"}
  - {path: hornlab_search/bo/turbo.py, symbol: "SELECTION_TRUST_REGION"}
  - {path: hornlab_search/search/cma.py, symbol: "STRICT_PROTOCOL"}
supersedes: []
---

# KH-040: name the policy, not the paper

## Evidence class

[code-verified] in this pass. No experiment is claimed; the proposition is about what the named
code paths do and what a symbol name may be reported as.

## Two swaps that must not happen

**1. `cma_seed` is not CMA-ES.** The policy exists so that a caller can hand in an already-produced
CMA archive as a seed pack. It selects from that list deterministically, carries no score math, and
`bo/policy.py:72` groups it with `exploration` as "explicitly non-BO". The proposal reason it
reports is `cma_archive_seed` (`:1092`). A run whose policy was `cma_seed` therefore says nothing
about CMA-ES as an optimiser; the CMA-ES identity in this tree is `search/cma.py` with
`STRICT_PROTOCOL = "strict-cma-v1"`, which is a different module with a different protocol string.

**2. A trust-region label is not EGO.** `bo/turbo.py` emits
`SELECTION_TRUST_REGION = "trust_region_acquisition"` as its `selection_reason`. EGO is a specific
method (a GP surrogate with an expected-improvement-style acquisition, refit inside a trust region).
The presence of the words "trust region" and "acquisition" in a reason string does not make the
implementation EGO, and **no EGO symbol exists here** — so a claim of the form "we ran EGO" has no
referent in this repository at all.

## Why this matters for a comparison

Both swaps change the *identity* of a result. If two runs are described as "CMA-ES vs EGO" but the
policies were `cma_seed` and `turbo`, then nothing in the comparison is what the description says,
and no external paper's result can be attached to either arm. The legal description is the policy
name plus the score identity (version, brief, mesh, source) and the local matched evidence — the
`optimizer_claim` route's required-evidence list.

## Forbidden inferences

- `cma_seed` policy == CMA-ES optimisation.
- trust-region acquisition == EGO; "EGO" as an existing implementation.
- a policy name == a published method's implementation.
- numerical improvement == listening result.
- pooling runs that differ in score, mesh or solve identity to "compare optimisers".
