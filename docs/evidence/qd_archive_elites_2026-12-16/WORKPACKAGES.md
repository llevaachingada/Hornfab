# Work packages and checkpoint table

| WP | Owner | Status 2026-12-16 | Output |
|---|---|---|---|
| QD0 scope/pin/policy | parent | accepted (retrospective) | `policy_v1.json`, `CENSUS.json`, frozen ledger sha `d9150775…fbea3` |
| QD1 acoustic evidence | parent + horn-acoustics review | accepted (8 kHz retrospective; 16 kHz NOT TESTED) | `ACOUSTIC_EVIDENCE_POLICY.md`, raw parity 2,311/2,311 ≤1.4e-14, `raw_replay_parity.json` 27/27 selected + 84 competitors = 111 rows |
| QD2 geometry descriptors/calibration | parent + horn-geometry review | BLOCKED / provisional / opt-in | `GEOMETRY_DESCRIPTOR_POLICY.md`, 17/17 fixtures validate documented calibration implementation, not production `qd_geometry.py`; no human labels; partial-collapse bug fixed + test |
| QD3A pure selection algorithms/tests | parent | implemented + focused tests pass | `qd_acoustics.py`, `qd_geometry.py`, `qd_selection.py`, `qd_portfolio.py`; 29 new tests pass |
| QD3B retrospective atlas integration | parent | implemented | `selection.json/csv`, `nearest_competitors.csv`, `rejected_controls.json`, `benchmark.json`, `lineage_summary.json`, CVT centroids/niche members/fronts |
| QD4 comparison atlas/renders | parent + render/observer review | rendered + visually checked | `scratch/qd_archive_2026-12-16/atlas/` 27 rows, 0 render failures, sheets + overview, selection hash pinned |
| QD5 Explorer optional mode | not started | deferred | no live UI/server change; offline sidecar only |
| QD6 prospective validation / CMA-ME/MAE | horn-optimization plan + parent matrix | prepared, NOT AUTHORIZED | `QD_ALGORITHM_AND_EXPERIMENT_PLAN.md`, `QD6_EXPERIMENT_MATRIX.json` |
| QD7 BO / BOP-Elites | not started | deferred (BoTorch absent from production .venv) | note in QD6 plan |
| G0 identity/scope | parent | PASS after refresh | pinned read-only census, refreshed policy hash, self-describing selection/benchmark, regenerated MANIFEST |
| G1 acoustic | parent + horn-acoustics | PASS (8 kHz); 16 kHz NOT TESTED; loading sparse | raw parity exact ≤1.4e-14, 27/27 selected replay + 84 competitors, controls labeled |
| G2 geometry | parent + horn-geometry | BLOCKED / provisional | fixtures validate documented calibration not production module; selected distinct under both P1; human holdout NOT TESTED |
| G3 algorithms | parent + focused tests | PASS (focused) with mandatory-test gaps | 29 new + 17 existing tests; live-query 2m/source separation, half/full topology, nonmonotonic rollback fixture, render smoke pytest, holdout lineage NOT TESTED |
| G4 delivery | parent + owner + independent audit | BLOCKED pending owner review/re-audit | 27-row readout, atlas, lineage flag; repairs applied; no commit/push by LRTH |

## v2 corrective wave (2026-12-16, owner review response)

| WP | Owner | Status | Output |
|---|---|---|---|
| QD-V2-0 expanded census / contexts / caps | parent + acoustic review | accepted (CPU) | `V2_CENSUS.json`, `V2_policy.json`; rev 3491; 40,087 rows; historical addf 509+42 qualified |
| QD-V2-1 acoustic raw screen / common band / replay | parent | implemented (8 kHz; 16 kHz NOT TESTED) | `V2_RAW_SCREEN_PARITY.json` (2909/2909), `V2_common_band_validation.json` (60/63 ok, ≤2.66e-15), `V2_raw_replay_parity_summary.json` (63/63 selected) |
| QD-V2-2 production geometry reconciliation / calibration | parent + horn-geometry | implemented; G2 BLOCKED/provisional (no human labels) | `qd_geometry.py` v2, `GEOMETRY_CALIBRATION_V2.md`, `V2_geometry_fixtures.json` 17/17, `V2_geometry_real_pairs.json` (1575 pairs, holdout 0 merges/407, 0 splits/44) |
| QD-V2-3 mechanism hierarchy / attention variants | parent | implemented; structural soft-cap floor 42% documented | `V2_mechanism_attention_variants.json`, `V2_acoustic_leaderboard.csv/json` |
| QD-V2-4 three portfolios | parent | implemented (26 each, 4 slots unfilled) | `V2_portfolio_*.json/.csv`, `V2_nearest_competitors.csv`, rejection ledgers in scratch |
| QD-V2-5 sensitivity consensus | parent | implemented | `V2_sensitivity_consensus.json` (27 variants, 697 candidates, 9 consensus, 45 sensitive) |
| QD-V2-6 v2 comparison atlas | parent + render/observer | implemented 78 rows / 0 failures | scratch/v2/atlas; `V2_ATLAS_MANIFEST.json` |
| QD-V2-7 priced verification proposal | parent | prepared; NOT AUTHORIZED | `V2_VERIFICATION_PROPOSAL.json`, `VERIFICATION_PROPOSAL.md` (12 stratified targets + 3 repeatability, 15 solves, 22 freqs, ~9.36 GPU-min lower bound, 0.0254 GB) |
| QD-V2-8 evidence/docs/continuity/manifest/commit | parent | in progress | `V2_REPORT.md`, `V2_RUNLOG.md`, `V2_IMPLEMENTATION_PLAN.md`, `V2_HANDOFF_CONTEXT_2026-12-16.md` |
| QD-V2-9 independent re-audit | horn-verifier | pending | requested after manifest regeneration |
