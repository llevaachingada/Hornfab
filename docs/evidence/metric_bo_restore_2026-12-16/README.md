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
| C0 | Baseline ledger | PASS | this file + `baseline.json` |
| C1 | Measured size-aware composite parity adapter | see commit log | `tests/test_bo_metric_size_parity.py` |
| C2 | Candidate size authority diagnostics | see commit log | `tests/test_bo_metric_size_authority.py` |
| C3 | Size-aware composite acquisition | see commit log | `tests/test_bo_metric_size_acquisition.py` |
| C4 | Home fitness composite research adapter | see commit log | `tests/test_home_fitness_composite.py` |
| C5 | Supported LF loading label replay | see commit log | `tests/test_loading_labels.py` |
| C6 | Fair offline benchmark + held release package | see commit log | `docs/evidence/metric_bo_restore_2026-12-16/benchmark.json` |

## Non-claims

- No production policy was registered; `metric-size5-v1` and
  `home-fitness-composite-research-v1` remain research-only labels in evidence.
- The three existing refusal call sites (`search/campaign_size_policy.py:50-51`,
  `studies/production.py:222-223`, `studies/production.py:377-378`) are unchanged.
- No BEM/GPU solve, no mesher, generator or frozen contract (`docs/plan/01_CONTRACTS.md`) edit.
- A held package is NOT an approval for GPU execution; see the work order §9.
