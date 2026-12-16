# Work packages and checkpoint table

| WP | Owner | Status 2026-12-16 | Output |
|---|---|---|---|
| QD0 scope/pin/policy | parent | in_progress | `policy_v1.json`, `CENSUS.json`, frozen ledger |
| QD1 acoustic evidence | parent + horn-acoustics review | in_progress | `ACOUSTIC_EVIDENCE_POLICY.md`, screening columns, raw replay parity |
| QD2 geometry descriptors/calibration | parent + horn-geometry review | in_progress | `GEOMETRY_DESCRIPTOR_POLICY.md`, descriptor ledger, distance policies |
| QD3A pure selection algorithms/tests | parent (+ independent test lane) | not_started | `hornlab_search/design_intelligence/qd_portfolio.py`, focused tests |
| QD3B retrospective atlas integration | parent | not_started | `selection.json/csv`, `nearest_competitors.csv`, `rejected_controls.json`, `benchmark.json` |
| QD4 comparison atlas/renders | parent + render check | not_started | `scratch/qd_archive_2026-12-16/atlas/` sheets + manifest |
| QD5 Explorer optional mode | not started | blocked_on_QD4 | plan only |
| QD6 prospective validation / CMA-ME/MAE | horn-optimization plan | blocked_on_owner_approval | `QD_ALGORITHM_AND_EXPERIMENT_PLAN.md` |
| QD7 BO / BOP-Elites | not started | deferred | research note in QD6 plan |
| G0 identity/scope | parent | pending | signed policy + census digest |
| G1 acoustic | parent + horn-acoustics | pending | parity + known-failure labels |
| G2 geometry | parent + horn-geometry | pending | hard-negative + provisional calibration report |
| G3 algorithms | parent + independent test lane | pending | determinism + baseline + ledger parity |
| G4 delivery | parent + horn-verifier | pending | portfolio, sheets, audit |
