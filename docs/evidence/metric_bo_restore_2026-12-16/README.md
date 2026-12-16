# Metric-aware BO restoration — evidence ledger (2026-12-16)

Work order: `docs/handoffs/METRIC_BO_RESTORE_IMPLEMENTATION_2026-12-16.md`.
Status: **HELD release preparation — CPU implementation only, no GPU authorization, no production default change.**

## Baseline (C0)

- HEAD: `8314dca1d840a14efd2f5056816fd3edcd77a79f`, branch `task/rev55-sci-2026-12-11`,
  canonical checkout `C:/Users/hunte/Hrns/hornlab-search`. No new worktree created.
- Assignment source files (`hornlab_search/bo`, `studies`, `search`, `objective`, `metrics`) were
  clean at baseline; other lanes' files (GUI/system/docs) were concurrently dirty and left untouched.
- Queue readout: GPU lock held by a live reference-speaker lane; CPU lane free. No GPU job run.
- Full baseline JSON: [`baseline.json`](baseline.json).

### Baseline tests and exit status

Production `.venv` (HORNLAB_REQUIRE_CAPABILITIES=1, single-thread BLAS caps):

```
$ .venv/Scripts/python.exe -m pytest tests/test_size_penalty.py tests/test_campaign_size_policy.py tests/test_home_fitness.py tests/test_home_fitness_12k7.py tests/test_home_fitness_support.py -q --tb=no -p no:cacheprovider
..........FF.............................................F               [100%]
=========================== short test summary info ===========================
FAILED tests/test_size_penalty.py::test_evaluate_adds_the_cost_after_the_acoustic_objective[60.0-True]
FAILED tests/test_size_penalty.py::test_evaluate_adds_the_cost_after_the_acoustic_objective[2000.0-False]
FAILED tests/test_home_fitness_support.py::test_replay_equality_on_all_saved_cohort_responses
EXIT=1
```

58 tests collected; 55 passed, 3 failed. Both `test_size_penalty` failures share one pre-existing
cause: the `smoke_cfg` fixture has no resolved brief `driver` block (`ConfigError: resolved brief
lacks driver.exit_radius_mm/exit_angle_deg` at `hornlab_search/config.py:2210`), unrelated to size
math. `test_home_fitness_support` asserts `len(_COHORT_RESPONSES) == 127` while the current archive
holds 669 response files. Recorded as baseline failures, not repaired (other owners' code).

Sanctioned `bayes-venv` (PYTHONPATH = canonical source, then bayes site-packages):

```
$ bayes-venv/Scripts/python.exe -m pytest tests/test_bo_metric_acquisition_sign.py tests/test_bo_metric_training.py tests/test_bo_metric_artifact.py tests/test_bo_policy_metric.py tests/test_studies_metric_refit.py tests/test_studies_package_metric_real.py -q --tb=no -p no:cacheprovider
....................................................................     [100%]
EXIT=0
```

68 passed. Interpreter identity: `oc-wt/bo-study/bayes-venv/Scripts/python.exe`, torch 2.14.1+cpu,
botorch 0.18.1, gpytorch 1.15.2, importing `hornlab_search` from the canonical checkout.

## Work-package decision table

| Ticket | Scope | Status | Evidence |
|---|---|---|---|
| C0 | Baseline ledger | PASS (commit `47504cb2`) | this file + `baseline.json` |
| C1 | Measured size-aware composite parity adapter | PASS | `bo/metric_size_parity.py`, `tests/test_bo_metric_size_parity.py`, [`c1_replay_summary.json`](c1_replay_summary.json) |
| C2 | Candidate size authority diagnostics | PASS (parity diagnostics; budget exceeded -> research comparator) | `bo/metric_size_authority.py`, `tests/test_bo_metric_size_authority.py`, [`c2_size_authority_summary.json`](c2_size_authority_summary.json) |
| C3 | Size-aware composite acquisition | PASS | `bo/metric_size_acquisition.py`, `tests/test_bo_metric_size_acquisition.py` |
| C4 | Home fitness composite research adapter | PASS (research-only; no production policy) | `search/home_fitness_composite.py`, `tests/test_home_fitness_composite.py`, `tests/test_home_fitness_composite_model.py` |
| C5 | Supported LF loading label replay and diagnostics | PASS for labels/constraint; LF 700-1000 coverage NOT TESTED | `metrics/loading_labels.py`, `tests/test_loading_labels.py`, [`c5_loading_labels_summary.json`](c5_loading_labels_summary.json) |
| C6 | Fair offline benchmark, held release package | NOT TESTED for pilot (research-only cohorts); code/held package PASS | `bo/metric_benchmark.py`, `bo/metric_held_package.py`, [`c6_benchmark_summary.json`](c6_benchmark_summary.json), [`c6_held_package_summary.json`](c6_held_package_summary.json) |

### C1 — measured row adapter

- Recomputes the frozen six v11 acoustic components with the canonical extractor, checks their sum
  against `terms.total` / `terms.J_acoustic`, recomputes `weight * (max(0,u-1)/tolerance)^2` from the
  recorded solved-mesh `size_feasibility`, and reconciles against the stored evaluator objective with
  `abs 1e-12 + rel 1e-12 * max(1, |J|)`. Unknown size pays the canonical sentinel and is ineligible.
- F/speaker rows, v10 rows, missing/nonfinite terms, stored mismatches and double-counted size are
  refused (never repaired). Verify/cache rows, duplicates and conflicting observations are excluded
  from the new-training counter.
- Archived replay: 30 selected rows (20 inside, 10 outside; `u` range 0.770–1.235), 4,620 ordinary
  v11 size-penalty rows scanned, 1,889 Home/speaker rows refused as `unsupported_score`, all selected
  rows `ok`, source bytes unchanged. Full artifact under `runs/metric_bo_restore_2026-12-16/`
  (SHA-256 in the summary).

### C2 — candidate size authority

- Immutable checksummed table keyed by exact float64 encoding-vector digest + design/mesh identity;
  missing key / NaN vector / unknown cost is `unavailable`, never zero or nearest neighbour; proxy
  authority is labelled and rejected by measured routes.
- Archived paired diagnostic: 44 designs across 38 `directional_throat_v4` runs (only registered
  closed-surface family; all pairs inside the product box, so no near-edge/oversize pair was
  available). Signed errors: W median −0.0096 mm (max 0.046), H median +0.017 mm (max 0.099),
  D median −2.877 mm (max 2.896), utilization median −1.6e-5 (max 7.7e-5), cost error 0 under the
  declared research baseline `{weight: 1.0, tolerance: 0.05}` (those archived briefs had no resolved
  `soft_penalty`). Boundary classification mismatch 0/44.
- Cost: 2.24 s median / 4.00 s max per sampled descriptor; the scan run took 650.7 s > 60 s
  research budget (`max(60 s, 10% expected BEM)`), so the research comparator/escalation path applies
  to a 60-pair shortlist; no exactness claim from the empirical tolerance. Unsupported family
  counts: 10,206 rows had no registered closed-surface provider.

### C3 — size-aware acquisition

- `SizeAwareCompositeObjective` implements `U = -(sum(acoustic samples) + exact size cost)` using the
  immutable table on joint baseline+pending+candidate `X_full` inside qLogNEI; discrete cost is a
  lookup (no gradient optimisation, no silent fallback, table checksum in identity).
- Pinned runtime tests: exact hand-computed ordering, baseline nonzero cost changes acquisition,
  numerical equality with v1 under all-zero costs, equality with a manual GenericMCObjective qLogNEI
  including `X_pending`, q=1 chunk/permutation/tie/seed invariance, `q=2` callable support,
  dtype/shape/missing-key refusals, multi-q reject on malformed shapes, fit/refit/propose round-trip.
- Acquisition score remains qLogNEI (size is never subtracted from a log-acquisition number);
  posterior-mean total and acquisition diagnostic are reported separately.

### C4 — Home fitness composite adapter

- Canonical `fit_A1`, `fit_load * LOAD_WEIGHT (1/3)`, `fit_angle_miss` with size kept separate; raw
  F/cap parity and evaluator F checks; W1/load/size support flags gate training so a missing
  impedance that numerically scores `fit_load=0` or missing size is refused. Cap is applied per MC
  sample (`min(...,500)`), saturation rate reported, capped ties are not re-ranked.
- Research 3-output GP fit on both `home_w1_v1` and `home_w1_12k7_v1`; identity includes fitness id,
  W1 profile hash, H/V bands, load band, source/fidelity/band/config/encoding/size policy/caps.
  Tests cover constant 47 vs 50 equality, 45–55 wandering, asymmetric beams, unsupported HF (no
  extrapolation), score-ID mismatch, F vs J refusal, canonical replay and scalar regression
  (historical `home_w1_fitness` untouched; no production policy registered).

### C5 — loading labels and exploratory constraint

- Solver-free labels on 700–1000 Hz and 900–5600 Hz from stored `z_throat`: counts, endpoints/brackets,
  max log gap, min/log-weighted mean R, RMS/max |X|, signed X range, deficit at 0.2/0.5/0.7, sustained
  onset via existing contract, raw arrays + SHA-256 checksum, negative-R flags (never clipped),
  plane-wave `|Gamma|^2` proxy labelled as not measured reflection. Completeness requires >=3 finite
  in-band samples, both endpoints bracketed, max gap <=0.25 octave; no extrapolation/fill.
- Exploratory constraint `g = floor - min(R)` with BoTorch sign convention (negative feasible) and
  starvation reporting (floor never weakened). Load contribution fractions are reported separately per
  scoring system (v11 J vs Home raw F).
- Archived audit (2 cohorts, 4 sampled rows): `lf_700_1000` **NOT TESTED** — 0 complete rows (2-row
  12-freq and 24-freq grids have <3 finite in-band samples and endpoint/gap failures). Proposed
  verification frequency additions: 700, 800, 900, 1000 Hz (no solve authorized).
- Loading-v1 contract reused (`metrics/loading.py` `plane_wave_mismatch`, `sustained_onset_bounded`,
  `validate_frequency_grid`); no edits to existing loading/reflection modules or thresholds.

### C6 — offline benchmark and held package

- Two archived ordinary-v11 size5 screen cohorts: `next_a` (163 unique rows; 1 cached excluded) and
  `n420_d5f6_v11` (160 unique rows; 12 cached excluded), same brief hash `d5f27c726b67`, different
  bounds/seed, 3 chronological forward slates of 30 holdout rows each with 40/70/100 training rows.
- Methods compared on identical ordered finite slates: scalar total-J GP qLogNEI, acoustic-only
  composite qLogNEI (diagnostic wrong-size objective), size-aware composite qLogNEI, scalar and
  composite posterior mean, random and Sobol. Aggregate metrics in
  [`c6_benchmark_summary.json`](c6_benchmark_summary.json) (best@k, regret@k, top-decile recall,
  Spearman, MAE, latent 90% interval coverage/width, CPU fit/proposal time, saturation/nonfinite
  counts). Holdout size costs nonzero on 3/90 and 21/90 rows; acoustic-only and size-aware aggregate
  rankings coincided on these slates (pipeline parity verified, no size-effect claim).
- Provisional pilot decision: **NOT TESTED** for both cohorts — training rows max 100 < conservative
  150 floor. Rule is implemented in `pilot_decision` with preregistered exact same-fidelity tolerance
  0.0, top-decile regression limit 0.25, CPU overhead bound 4× and HOLD-on-failure behavior.
- Held package: `HELD_FOR_SENIOR_REVIEW`, `execution_authorized=False`, `backend_calls_allowed=0`;
  dry-run reports `backend_calls=0`, `would_execute=False`; `execute_held` refuses before any
  solver/backend. Refit policy preserved at 4 accepted unique screen observations. Resume tests
  cover exact accepted physical ID once, cached/failed/verify exclusion, interruption before/after
  pointer publication, stale code/package checksum, changed fitness/size identity and
  snapshot-bound candidate costs.
- Full package artifact: `runs/metric_bo_restore_2026-12-16/c6_held_package.json` (SHA-256 in summary).

## Commands and focused test results (final state)

Exact commands, terminal output, exit codes, artifact paths and SHA-256 are in
[`test_results.md`](test_results.md): production `.venv` 65 passed (exit 0), sanctioned `bayes-venv`
71 passed (exit 0), archived replay/audit/benchmark commands, plus the C0 baseline failures above.
The full offline suite, `native` and `gpu` categories were not run (concurrent live GPU lane;
dirty other-lane tree). Shared doc registration (`docs/INDEX.md`, `docs/CODE_MAP.md`,
`docs/CONTINUITY.md`, `docs/ISSUES.md`) is pending parent integration because those files carry
concurrent uncommitted changes from other lanes.

## Non-claims and remaining owner decisions

- No production policy was registered; `metric-size5-v1` and
  `home-fitness-composite-research-v1` remain research-only labels in evidence.
- The three existing refusal call sites (`search/campaign_size_policy.py:50-51`,
  `studies/production.py:222-223`, `studies/production.py:377-378`) are unchanged; no production
  defaults, weights, W1 policy, bounds, objective registry, Pareto, speaker_v1 or MEH changed.
- No BEM/GPU solve, no mesher, generator or frozen contract (`docs/plan/01_CONTRACTS.md`) edit.
- A held package is NOT an approval for GPU execution; owner decisions still required for:
  registering any size5 metric policy, exact-mesh shortlist authority/budget, Home composite study
  integration, LF 700–1000 Hz verification solves, exploratory resistance floor calibration, and any
  prospective paired GPU trial (work order §9).
