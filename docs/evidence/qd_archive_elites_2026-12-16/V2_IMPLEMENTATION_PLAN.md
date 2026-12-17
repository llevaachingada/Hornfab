# QD v2 corrective implementation plan (updated)

Status as of 2026-12-16 ET: **implemented and executed CPU-only; G4 owner review/re-audit
pending; GPU verification NOT authorized.** This file updates the implementation plan
alongside `DECISIONS.md` (D-V2 sections), `WORKPACKAGES.md`, and `V2_REPORT.md`.

## Work packages and status

| WP | Scope | Owner | Status | Artifacts |
|---|---|---|---|---|
| QD-V2-0 | Pin expanded census (live.db rev 3491, 40,087 rows), context key, caps, common-band protocol | parent | implemented | `V2_CENSUS.json`, `V2_policy.json`, scratch ledger |
| QD-V2-1 | Acoustic exact raw screen + common-band validation + portfolio evidence columns | parent + acoustic policy | implemented (8 kHz; 16k missing) | `V2_RAW_SCREEN_PARITY.json`, `V2_common_band_validation.json`, replay summary |
| QD-V2-2 | Production geometry reconciliation + production fixtures + real-pair proxy calibration | parent + horn-geometry review | implemented; **G2 provisional** | `qd_geometry.py` v2, `V2_geometry_fixtures.json`, `V2_geometry_real_pairs.json` |
| QD-V2-3 | Mechanism/lineage/behavior hierarchy; soft broad-lineage attention 20/30/40/unrestricted | parent | implemented; structural 42% floor reported | `V2_mechanism_attention_variants.json`, `V2_acoustic_leaderboard.csv` |
| QD-V2-4 | Three portfolios + competitors + rejection ledgers + missing evidence | parent | implemented (26 each) | `V2_portfolio_*.json/.csv`, `V2_nearest_competitors.csv` |
| QD-V2-5 | Sensitivity/consensus 27 variants | parent | implemented | `V2_sensitivity_consensus.json` |
| QD-V2-6 | Regenerate v2 comparison atlas | parent + render check | implemented 78 rows/0 fail | `scratch/qd_archive_2026-12-16_v2/atlas/`, `V2_ATLAS_MANIFEST.json` |
| QD-V2-7 | Priced verification proposal | parent | prepared, NOT AUTHORIZED | `V2_VERIFICATION_PROPOSAL.json`, `VERIFICATION_PROPOSAL.md` |
| QD-V2-8 | Evidence docs, manifest, continuity, scoped commit/push | parent | in progress | this folder, `docs/CONTINUITY.md` |
| QD-V2-9 | Independent re-audit | horn-verifier | pending | requested after evidence/manifest update |

## Next experiments (unchanged owner gate)

Geometry-aware CMA-ME/CMA-MAE and BOP-Elites-inspired acquisition remain as specified in
`QD_ALGORITHM_AND_EXPERIMENT_PLAN.md` and `QD6_EXPERIMENT_MATRIX.json`: matched controls,
family-local emitters, frozen evaluation atlas, equal-cost budgets, cache isolation, explicit
priced batch approval. QD v2 adds the expanded archive census, production geometry fixes and
mechanism-aware portfolio definitions needed before any prospective QD protocol is registered.
No launch is authorized; QD7/BO remains deferred until a separately provisioned Bayesian env
and residual-need evidence exist.
