# Focused test results — final state (2026-12-16)

Environment caps for both runs: `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`,
`MKL_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`, `VECLIB_MAXIMUM_THREADS=1`,
`HORNLAB_REQUIRE_CAPABILITIES=1`.

## Production `.venv` — C1/C2/C5/C6-CPU (exit 0)

Command:

```
.venv/Scripts/python.exe -m pytest tests/test_bo_metric_size_parity.py tests/test_bo_metric_size_authority.py tests/test_bo_metric_benchmark.py tests/test_bo_metric_held_package.py tests/test_loading_labels.py tests/test_home_fitness_composite.py -q --tb=short -p no:cacheprovider
```

Terminal output (65 tests, 0 failed):

```
.................................................................        [100%]
VENV_EXIT=0
```

## Sanctioned `bayes-venv` — C3/C4/C6-model + existing metric regression (exit 0)

Interpreter: `C:/Users/hunte/Hrns/oc-wt/bo-study/bayes-venv/Scripts/python.exe`,
`PYTHONPATH=C:/Users/hunte/Hrns/hornlab-search;C:/Users/hunte/Hrns/oc-wt/bo-study/bayes-venv/Lib/site-packages`
(canonical checkout first; torch 2.14.1+cpu, botorch 0.18.1, gpytorch 1.15.2).

Command:

```
bayes-venv/Scripts/python.exe -m pytest tests/test_bo_metric_size_acquisition.py tests/test_home_fitness_composite_model.py tests/test_bo_metric_benchmark_torch.py tests/test_bo_metric_acquisition_sign.py tests/test_bo_metric_artifact.py tests/test_bo_policy_metric.py tests/test_studies_metric_refit.py tests/test_studies_package_metric_real.py -q --tb=short -p no:cacheprovider
```

Terminal output (71 tests, 0 failed):

```
.......................................................................  [100%]
BAYES_EXIT=0
```

## Archived CPU replay/audit commands (all exit 0)

```
.venv/Scripts/python.exe tools/analysis/metric_bo_size_parity_replay.py --runs-dir runs --out runs/metric_bo_restore_2026-12-16/c1_replay.json --max-runs 900 --want 30 --want-outside 10
.venv/Scripts/python.exe tools/analysis/loading_label_audit.py --runs-dir runs --out runs/metric_bo_restore_2026-12-16/c5_loading_labels.json --max-runs 120 --cohorts 2
.venv/Scripts/python.exe tools/analysis/metric_bo_held_export.py --run runs/20261210T081511Z-screen-cb8e6f --out runs/metric_bo_restore_2026-12-16/c6_held_package.json --summary docs/evidence/metric_bo_restore_2026-12-16/c6_held_package_summary.json --max-candidates 40
```

Benchmark (exit 0 after composite artifact J-column fix):

```
bayes-venv/Scripts/python.exe tools/analysis/metric_bo_benchmark.py --cohort "next_a=runs/20261210T081511Z-screen-cb8e6f" --cohort "n420_d5f6_v11=runs/20261211T011003Z-screen-24eb2d" --out runs/metric_bo_restore_2026-12-16/benchmark.json --slate-size 30 --min-train 40 --n-slates 3
```

The C2 paired-size audit command (`tools/analysis/metric_bo_size_authority_audit.py --runs-dir runs --out runs/metric_bo_restore_2026-12-16/c2_size_authority.json --max-pairs 60 --max-runs 2000`)
completed with 44 pairs; its scan took 650.7 s (over the 60 s shortlist research budget), recorded
in `c2_size_authority_summary.json`.

## Baseline focused tests (recorded C0, not repaired)

```
.venv/Scripts/python.exe -m pytest tests/test_size_penalty.py tests/test_campaign_size_policy.py tests/test_home_fitness.py tests/test_home_fitness_12k7.py tests/test_home_fitness_support.py -q --tb=no -p no:cacheprovider
..........FF.............................................F               [100%]
EXIT=1
```

58 tests: 55 passed, 3 pre-existing baseline failures (2 missing-brief smoke fixture in
`test_size_penalty.py`; 1 cohort response count 669 vs 127 in `test_home_fitness_support.py`).

The full offline suite, `native` and `gpu` categories were not run (concurrent live GPU lane and
dirty other-lane tree).

## Artifact paths and SHA-256

| Artifact | Path | SHA-256 |
|---|---|---|
| C1 replay full | `runs/metric_bo_restore_2026-12-16/c1_replay.json` | in `c1_replay_summary.json` |
| C2 paired audit full | `runs/metric_bo_restore_2026-12-16/c2_size_authority.json` | in `c2_size_authority_summary.json` |
| C5 loading audit full | `runs/metric_bo_restore_2026-12-16/c5_loading_labels.json` | in `c5_loading_labels_summary.json` |
| C6 benchmark full | `runs/metric_bo_restore_2026-12-16/benchmark.json` | in `c6_benchmark_summary.json` |
| C6 held package full | `runs/metric_bo_restore_2026-12-16/c6_held_package.json` | `ecf866b2454f18f59cfc1984c4e2c597871655f38caf91fdda8ae3d462a3c2a2` |
| Focused venv log | `runs/metric_bo_restore_2026-12-16/final_venv_tests.txt` | local log |
| Focused bayes log | `runs/metric_bo_restore_2026-12-16/final_bayes_tests.txt` | local log |

Shared doc registration (`docs/INDEX.md`, `docs/CODE_MAP.md`, `docs/CONTINUITY.md`,
`docs/ISSUES.md`) is deliberately pending parent integration because those files carry concurrent
uncommitted changes from other lanes.
