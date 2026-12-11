# S.3 - full offline suite (Phase S gate, D-21 G-S3)

Step:      S.3 full offline suite / D-21 (G-S3)
Interpreter: `C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe` (Python 3.12.10)
Imported checkout: canonical `C:/Users/hunte/Hrns/hornlab-search`
HEAD / dirty: `03a1992f` / `.opencode/oh-my-opencode-slim.json` (owner, untracked changes not staged) and this evidence directory
Started/ended: 2026-12-11T00:06Z / 2026-12-11T00:16Z (2026-12-10 19:06-19:16 ET)
Thread caps: OMP/OPENBLAS/MKL/NUMEXPR/VECLIB = 1
Command: `.venv\Scripts\python.exe tools/agent/test_runner.py --full --junit runs\junit\closeout_S3_full.xml`
JUnit: `runs/junit/closeout_S3_full.xml` (7542 cases)

## Output (real bytes, tail of the run)

```text
=========================== short test summary info ===========================
SKIPPED [1] tests\test_bo_diagnostics.py:7: could not import 'botorch': No module named 'botorch'
[... 40 skip lines total, all capability/native-gate classes ...]
ERROR tests/test_bo_metric_constraints.py::test_build_requires_the_constraint_output_and_an_objective
ERROR tests/test_bo_metric_constraints.py::test_constrained_acquisition_and_infeasible_mask
ERROR tests/test_bo_metric_constraints.py::test_no_feasible_candidate_is_refused
ERROR tests/test_bo_metric_constraints.py::test_nonfinite_candidates_and_missing_model_are_unavailable
[... 58 FAILED lines, all pre-existing BoTorch/gpytorch capability failures ...]
FAILED tests/test_studies_metric_offline_service.py::test_offline_provenance_reaches_the_proposal_and_blocks_synthetic_packaging
58 failed, 7440 passed, 40 skipped, 4 warnings, 4 errors in 574.44s (0:09:34)
cwd: C:\Users\hunte\Hrns\hornlab-search
command: C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe -m pytest -m "not slow and not gpu and not crosscheck and not native" -n 6 --dist loadscope -p no:cacheprovider --durations=25 --junitxml=C:\Users\hunte\Hrns\hornlab-search\runs\junit\closeout_S3_full.xml

test_runner: pytest exit 1; wall 575.9 s
junit: 7542 cases, 62 failed/errored, 40 skipped, 2737.0 s summed test time (xdist inflates this)
```

## Comparison with `runs/junit/baseline_2026-12-01.xml` (ID-level, `pytest::internal` excluded)

```text
baseline cases 6899 now cases 7542
baseline fail/err 75 now fail/err 62
NEW failures 0
no-longer-failing 13
skips baseline 39 now 40 new skips 1
  NEWSKIP tests.test_two_way_library::test_benchmark_arms_spend_the_same_budget_and_improve[turbo]
           ["could not import 'botorch': No module named 'botorch'"]
```

- **0 new failures.** The 62 failing/errored cases are all in the baseline's 75: the BoTorch /
  `gpytorch` capability group in the production lane (D-04 assigns them to the `bayes-venv` lane,
  Phase 2.4).
- 13 baseline failures now pass (v8 registration/keys, targets round-trip, dataset manifest, GUI
  wire checks, design failure-marker replay, search preflight grid knobs, night dry-run resume).
- The one new skip is a `botorch` capability skip inside a parametrized two-way-library test; it is
  capability-class, not a weakened assertion, and must pass in the bayes lane (or stay
  capability-classified) for the Phase 2.5 union-coverage verdict.
- Phase S touched `search/home_fitness.py`, `config.py`, `search/evaluate.py`; none of the failing
  IDs is in those modules or in any test of them (`tests/test_home_fitness.py` passed inside the run).

Result: **G-S3 (full offline suite before merge) PASS at the 0-new-failures requirement.**
S.4/S.5 remain GPU jobs of the next queue (07), not this phase.
