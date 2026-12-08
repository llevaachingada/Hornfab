# Controlled-intervention dataset census (2026-12-03, generation 20261202T041828Z-9eea76d0b9)

Bounded scope: 1143 raw occurrences in 19 runs; the full pinned generation has 65405 raw occurrences. Every funnel level uses the same scope and is not a fleet statement.

Index: `runs/explorer/di/20261202T041828Z-9eea76d0b9/`; manifest digest `e6370d04f2c5b462a2a6fd806a3069ac0ab0911acc10e6b08bbec81ef0fda339`; built 2026-12-03T09:38:33+00:00; wall 39.45 s; RSS 567.8 MB; descriptor cache 1091 hits / 12 computed.

## Funnel

| Level | Count | Definition | Notes |
|---|---|---|---|
| L0 | 1143 | raw occurrences in the pinned generation (bounded scope) |  |
| L1 | 1141 | representative physical responses (bounded scope) | conflicts 3 |
| L2 | 1103 | L1 with usable curves and feature_status == ok (bounded scope) |  |
| L3 | 1103 | L2 partitioned by conv_key x grid (bounded scope) | 7 cohorts |
| L4 | 7305 | candidate pairs by relationship type (bounded scope) | P1 6, P2 0, P3 7299, fidelity_pair 0 |
| L5 | 7305 | L4 pairs passing every recorded compatibility check (bounded scope) | P1 6, P2 0, P3 7299, fidelity_pair 0 |
| L6 | 1 | independent parent groups (parent or run shared = one) (bounded scope) | P1 + P2 causal candidates |

## L2 by family

| family | L2 |
|---|---|
| DIRECTIONAL_SCULPT | 4 |
| FREEFORM | 9 |
| ICW | 787 |
| OSSE | 203 |
| R-OSSE | 99 |
| ath_reference | 1 |

tier: `{"screen": 1100, "verify": 3}`; distance: `{"10.0": 215, "2.0": 888}`; source motion: `{"normal": 1103}`.

## L2 cohorts (conv_key x grid)

| cohort | L2 |
|---|---|
| 04050540f2f7|a0c4b79b3f7a24ff | 7 |
| 04050540f2f7|addf0f077f2f2e8f | 205 |
| 04050540f2f7|f790b6b2c88fe30e | 3 |
| 2669c60ce0aa|a9d3ef710e9d3bc7 | 1 |
| 2669c60ce0aa|addf0f077f2f2e8f | 1 |
| a99e82fbac8e|1babb6e556c33276 | 99 |
| a99e82fbac8e|6a201e3d589a3593 | 787 |

## Exclusions

| reason | count |
|---|---|
| descriptors: error | 5 |
| descriptors: ok | 1097 |
| descriptors: refused | 1 |
| metrics_unreadable | 0 |
| no_metrics_json | 38 |
| p1_refused_or_unresolved: P1 control unresolved: design e32ca4607424 has 0 observations | 1 |
| p1_refused_or_unresolved: P1 manifest ath_native_transfer: no_explicit_control | 1 |
| p1_refused_or_unresolved: P1 manifest directional_campaign_ledger: no_explicit_control | 1 |
| p1_refused_or_unresolved: P1 manifest termination_overlay: no_explicit_control | 1 |
| p2_rejected: brief sha missing/mismatch | 314142 |
| p2_rejected: no unit coordinates | 8 |
| p2_rejected: second knob above 0.1 x dominant | 6700 |
| pairs_outside_scope | 217 |
| solve_failed_or_refused | 0 |
| tier_collision_not_replayed | 0 |

## DI6 planning thresholds (predeclared, owner-revisable)

- Forward model: >= 300 L2 responses from >= 10 runs and >= 2 campaigns in one cohort. Not met (largest scoped cohort has 787 L2).
- Delta model: >= 20 independent L6 parent groups of P1/P2 pairs. Not met (L6 = 1).
- Decision: `publish_census_keep_case_based_advisor`. Below both thresholds the census is the result and the deterministic case-based advisor stays. A pass would only allow an attempt; it proves nothing.

## Pilot coverage (advisor abstention proxy)

```json
{
  "advisor_abstention": {
    "reason": "the case-based advisor's abstention is measured by the diagnosis + recommendation path on a goal, which the census does not run; the precedent-coverage proxy above is what this build can state",
    "status": "not_computed"
  },
  "n_descriptor_error_or_absent": 2,
  "n_descriptor_ok": 11,
  "n_descriptor_refused": 1,
  "n_in_scope": 14,
  "n_out_of_scope": 0,
  "n_pilots": 14,
  "n_with_any_precedent": 11,
  "rows": [
    {
      "descriptor_status": "ok",
      "family": "FREEFORM",
      "has_any_precedent": true,
      "in_scope": true,
      "key": "runs/20261120T185832Z-verify-e5de4a/designs/4140768780f0"
    },
    {
      "descriptor_status": "ok",
      "family": "OSSE",
      "has_any_precedent": true,
      "in_scope": true,
      "key": "runs/20261120T185416Z-verify-9d392f/designs/e85cdd7c61f6"
    },
    {
      "descriptor_status": "ok",
      "family": "OSSE",
      "has_any_precedent": true,
      "in_scope": true,
      "key": "runs/20261120T185520Z-verify-fec2a6/designs/68001408e339"
    },
    {
      "descriptor_status": "ok",
      "family": "OSSE",
      "has_any_precedent": true,
      "in_scope": true,
      "key": "runs/20261124T084536Z-screen-2d02b3/designs/ec561c920d47"
    },
    {
      "descriptor_status": "ok",
      "family": "OSSE",
      "has_any_precedent": true,
      "in_scope": true,
      "key": "runs/20261124T035657Z-screen-11ff99/designs/622f8752ace7"
    },
    {
      "descriptor_status": "ok",
      "family": "OSSE",
      "has_any_precedent": true,
      "in_scope": true,
      "key": "r
```

## Conclusion

The scoped archive supports context and precedent retrieval (7299 P3 neighbours, 6 P1 controlled arms from the HF16K WP3 manifest) but not a learned forward or delta model. No P2 same-search pairs survived the dominance and brief-identity rules in this scope (6700 rejected for a second knob above 0.1x the dominant step, 314142 for a missing/mismatched brief sha). A full-fleet index over brief-complete sweeps is the data that would change this.
