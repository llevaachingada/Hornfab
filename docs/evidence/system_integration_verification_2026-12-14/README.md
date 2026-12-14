# Independent CPU integration and regression verification — 2026-12-14

Bounded read-only audit for the parent integrator. Canonical checkout
`C:\Users\hunte\Hrns\hornlab-search`, branch `task/rev55-sci-2026-12-11`, HEAD `0897394f`
(working tree still contains other lanes' dirty changes). No production edits, staging,
commits, pushes, package installs, GPU runs, native runs, worktrees, or live cache writes
were made. The only file written is this report.

## A. Environment verification (Task A)

Commands run from the canonical checkout:

```powershell
$py = '.venv\Scripts\python.exe'
$b  = 'C:\Users\hunte\Hrns\oc-wt\bo-study\bayes-venv\Scripts\python.exe'
& $py -c "import sys, hornlab_search; ..."
& $b  -c "import sys, hornlab_search; ..."
```

| | Production | Sanctioned Bayesian |
|---|---|---|
| interpreter | `C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe` | `C:\Users\hunte\Hrns\oc-wt\bo-study\bayes-venv\Scripts\python.exe` |
| Python | 3.12.10 (MSC v.1943 64 bit) | 3.12.10 (MSC v.1943 64 bit) |
| imported `hornlab_search` | `C:\Users\hunte\Hrns\hornlab-search\hornlab_search\__init__.py` | `C:\Users\hunte\Hrns\hornlab-search\hornlab_search\__init__.py` |
| numpy / scipy | 2.5.4 / 1.18.1 | 2.5.4 / 1.18.1 |
| torch | 2.14.1 (`torch.__version__` 2.14.1+cpu) | 2.14.1+cpu |
| botorch / gpytorch / linear_operator | **missing** / **missing** / **missing** | 0.18.1 / 1.15.2 / 0.6.1 |
| cma | 4.5.0 | 4.5.0 |
| numba / llvmlite / ribs | 0.68.0 / 0.50.0 / 0.12.0 | missing / missing / missing |
| pytest | 9.1.1 | 9.2.0 |

Both interpreters import the canonical checkout. The Bayesian interpreter was run by absolute
path from the canonical checkout without inspecting or changing `oc-wt` source.

## B. Regression classification (Task B)

### Receipts and exact failure IDs

No full-matrix JUnit/log receipt for the handback counts `8225 passed, 36 skipped, 61 failed,
3 errors` is retained in the tree: `runs/junit/` has no file newer than
`placement_mutation_matrix.json` (2026-12-14 13:38) and contains no `8219`/`8225` matrix.
The retained historical receipt `docs/archive/2026-12/TEST_FAILURES_HANDOFF_2026-12-02.md`
lists the same 62-test BoTorch/gpytorch capability group by module; `docs/evidence/closeout_2026-12-10/S3_full_suite.md`
is an older run. Exact node IDs below were therefore re-derived with focused production runs
on the affected modules, then re-run in the sanctioned Bayesian lane.

Environment used for every test command (five caps, one CPU worker, no `-n`, no `-m gpu`/native):

```powershell
$env:OMP_NUM_THREADS='1'; $env:OPENBLAS_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'; $env:VECLIB_MAXIMUM_THREADS='1'
$env:HORNLAB_GPU_LOCK='refuse'; $env:HORNLAB_BL_REAL_TESTS='0'
# production classification
.venv\Scripts\python.exe -B -m pytest -o addopts="" -p no:cacheprovider -q --tb=line `
  -m "not slow and not gpu and not crosscheck and not native" <18 affected modules>
# sanctioned Bayesian verification (HORNLAB_REQUIRE_CAPABILITIES=1)
& 'C:\Users\hunte\Hrns\oc-wt\bo-study\bayes-venv\Scripts\python.exe' -B -m pytest `
  -o addopts="" -p no:cacheprovider -q --tb=short -m "not slow and not gpu and not crosscheck and not native" `
  tests/test_bo_metric_constraints.py tests/test_bo_policy_metric.py tests/test_study_gui_metric.py `
  tests/test_studies_cli_metric_canary.py tests/test_studies_metric.py `
  tests/test_studies_metric_offline_package.py tests/test_studies_metric_offline_service.py `
  tests/test_studies_metric_recovery.py tests/test_studies_package_metric_real.py `
  tests/test_studies_metric_lineage.py tests/test_studies_metric_refit.py tests/test_studies_metric_worker.py `
  tests/test_bo_diagnostics.py tests/test_bo_metric_model.py tests/test_bo_metric_propose.py `
  tests/test_bo_metric_acquisition_sign.py tests/test_bo_metric_diagnostics.py tests/test_bo_physical_composite.py
```

Measured counts (the 18 modules are the 11 affected modules plus 7 modules whose
`pytest.importorskip("gpytorch"/"botorch")` is a module-level skip in production):

| Lane | passed | failed | errors | skipped | exit |
|---|---:|---:|---:|---:|---:|
| Production `.venv`, 18 affected modules (96 collected) | 27 | 58 | 4 | 7 | 1 |
| Sanctioned `bayes-venv`, same 18 modules (`HORNLAB_REQUIRE_CAPABILITIES=1`) | **148** | **0** | **0** | **0** | **0** |

Output tail of the Bayesian run: `148 passed, 361 warnings in 70.42s (0:01:10)`.
The 59 tests hidden behind production's 7 module-level skips all ran and passed in the Bayesian
lane. The 11 modules with the 62 capability failures/errors are:
`test_study_gui_metric` (11), `test_studies_package_metric_real` (11),
`test_studies_cli_metric_canary` (9), `test_studies_metric_offline_package` (7),
`test_studies_metric` (6), `test_studies_metric_recovery` (5),
`test_bo_metric_diagnostics` (5), `test_bo_metric_constraints` (4 errors),
`test_bo_physical_composite` (2), `test_bo_policy_metric` (1),
`test_studies_metric_offline_service` (1). Every production failure trace is a missing
Bayesian capability (`ModuleNotFoundError: No module named 'gpytorch'` / `'botorch'`,
`capability_missing`, `metric_engine_unavailable`, `all_arms_failed`, `model_unavailable`).

Production skip placeholders (7 items, 59 tests when unskipped):
`tests/test_studies_metric_lineage.py:16`, `tests/test_studies_metric_refit.py:22`,
`tests/test_studies_metric_worker.py:26`, `tests/test_bo_diagnostics.py:7`,
`tests/test_bo_metric_model.py:21`, `tests/test_bo_metric_propose.py:19`,
`tests/test_bo_metric_acquisition_sign.py:18`.

Exact production failing/error IDs (`58 FAILED + 4 ERROR = 62`):

```text
ERROR tests/test_bo_metric_constraints.py::test_build_requires_the_constraint_output_and_an_objective
ERROR tests/test_bo_metric_constraints.py::test_constrained_acquisition_and_infeasible_mask
ERROR tests/test_bo_metric_constraints.py::test_no_feasible_candidate_is_refused
ERROR tests/test_bo_metric_constraints.py::test_nonfinite_candidates_and_missing_model_are_unavailable
FAILED tests/test_bo_policy_metric.py::test_fit_and_propose_metric_returns_tagged_predictions
FAILED tests/test_study_gui_metric.py::test_gui_prepare_held_package_shows_identity_and_refuses_launch
FAILED tests/test_study_gui_metric.py::test_gui_panel_offers_the_opt_in_metric_package_before_any_package
FAILED tests/test_study_gui_metric.py::test_production_launch_delegates_to_the_cli_release_gate
FAILED tests/test_study_gui_metric.py::test_gui_approved_package_still_needs_parent_release_then_delegates
FAILED tests/test_study_gui_metric.py::test_gui_metric_prepare_refusals_are_typed_and_zero_call[missing]
FAILED tests/test_study_gui_metric.py::test_gui_metric_prepare_refusals_are_typed_and_zero_call[bad_schema]
FAILED tests/test_study_gui_metric.py::test_gui_metric_prepare_refusals_are_typed_and_zero_call[missing_budget]
FAILED tests/test_study_gui_metric.py::test_gui_metric_prepare_refuses_fall_through_scalar_policy
FAILED tests/test_study_gui_metric.py::test_synthetic_and_offline_packages_can_never_authorize_a_solver
FAILED tests/test_study_gui_metric.py::test_synthetic_package_panel_never_enables_a_live_solve
FAILED tests/test_study_gui_metric.py::test_stale_revision_disables_and_refuses_launch
FAILED tests/test_studies_cli_metric_canary.py::test_cli_prepare_then_dry_run_is_zero_backend
FAILED tests/test_studies_cli_metric_canary.py::test_cli_repeat_prepare_is_idempotent
FAILED tests/test_studies_cli_metric_canary.py::test_cli_prepare_refusals_are_typed[missing]
FAILED tests/test_studies_cli_metric_canary.py::test_cli_prepare_refusals_are_typed[artifact]
FAILED tests/test_studies_cli_metric_canary.py::test_cli_prepare_refusals_are_typed[adaptive]
FAILED tests/test_studies_cli_metric_canary.py::test_cli_prepare_refusals_are_typed[lane]
FAILED tests/test_studies_cli_metric_canary.py::test_cli_prepare_refusals_are_typed[deadline]
FAILED tests/test_studies_cli_metric_canary.py::test_cli_offline_and_synthetic_packages_cannot_execute
FAILED tests/test_studies_cli_metric_canary.py::test_cli_held_record_blocks_execute_then_release_delegates
FAILED tests/test_studies_metric.py::test_builder_stage_attaches_training_model_pool_proposal_and_package
FAILED tests/test_studies_metric.py::test_metric_bindings_refuse_tampered_checksum
FAILED tests/test_studies_metric.py::test_build_metric_proposal_is_idempotent_and_deterministic
FAILED tests/test_studies_metric.py::test_execution_gate_refuses_real_solver
FAILED tests/test_studies_metric.py::test_synthetic_study_never_reaches_solver_mesh_or_pipeline
FAILED tests/test_studies_metric.py::test_synthetic_adaptive_run_three_proposals
FAILED tests/test_studies_metric_offline_package.py::test_offline_shape_hash_and_execution_gate
FAILED tests/test_studies_metric_offline_package.py::test_offline_malformed_blocks_refuse_even_with_new_package_hash[mode]
FAILED tests/test_studies_metric_offline_package.py::test_offline_malformed_blocks_refuse_even_with_new_package_hash[allowed]
FAILED tests/test_studies_metric_offline_package.py::test_offline_malformed_blocks_refuse_even_with_new_package_hash[manifest]
FAILED tests/test_studies_metric_offline_package.py::test_offline_malformed_blocks_refuse_even_with_new_package_hash[policy]
FAILED tests/test_studies_metric_offline_package.py::test_offline_malformed_blocks_refuse_even_with_new_package_hash[pins]
FAILED tests/test_studies_metric_offline_package.py::test_synthetic_artifact_cannot_be_relabelled_offline
FAILED tests/test_studies_metric_offline_service.py::test_offline_provenance_reaches_the_proposal_and_blocks_synthetic_packaging
FAILED tests/test_studies_metric_recovery.py::test_unknown_attempt_blocks_resume_and_evaluates_nothing
FAILED tests/test_studies_metric_recovery.py::test_pending_proposal_is_evaluated_and_never_silently_reselected
FAILED tests/test_studies_metric_recovery.py::test_rerun_after_limit_stop_evaluates_nothing_twice
FAILED tests/test_studies_metric_recovery.py::test_resumed_study_makes_the_same_next_proposal_as_an_uninterrupted_run
FAILED tests/test_studies_metric_recovery.py::test_gate_and_existing_policies_are_unchanged
FAILED tests/test_studies_package_metric_real.py::test_real_metric_package_roundtrip_and_plan
FAILED tests/test_studies_package_metric_real.py::test_tampered_training_artifact_is_refused
FAILED tests/test_studies_package_metric_real.py::test_stale_absent_revision_and_missing_study
FAILED tests/test_studies_package_metric_real.py::test_changed_config_brief_and_budget_profile_are_refused
FAILED tests/test_studies_package_metric_real.py::test_wrong_policy_and_mixed_provenance_are_refused
FAILED tests/test_studies_package_metric_real.py::test_missing_or_mismatched_approvals_are_refused
FAILED tests/test_studies_package_metric_real.py::test_adaptive_profile_requires_an_accepted_canary
FAILED tests/test_studies_package_metric_real.py::test_lane_and_deadline_refusals
FAILED tests/test_studies_package_metric_real.py::test_forged_real_package_deadline_and_lane_fail_closed
FAILED tests/test_studies_package_metric_real.py::test_duplicate_prepare_is_idempotent_or_refused
FAILED tests/test_studies_package_metric_real.py::test_dependency_pins_accept_archived_git_shas_and_refuse_unknown
FAILED tests/test_bo_metric_diagnostics.py::test_comparison_runs_all_four_arms_and_records_actual_outcome
FAILED tests/test_bo_metric_diagnostics.py::test_comparison_is_deterministic_for_a_fixed_seed
FAILED tests/test_bo_metric_diagnostics.py::test_optional_lmc_arm_runs_on_one_landscape
FAILED tests/test_bo_metric_diagnostics.py::test_optional_lmc_arm_is_deterministic_for_a_fixed_seed
FAILED tests/test_bo_metric_diagnostics.py::test_optional_lmc_failure_is_tagged_and_never_crashes
FAILED tests/test_bo_physical_composite.py::test_physical_fit_is_research_only_and_tagged
FAILED tests/test_bo_physical_composite.py::test_nonlinear_transform_is_evaluated_on_samples
```

### Classification

| Category | Result |
|---|---|
| Genuine code regressions | **0 found** in the affected 18-module set; all 148 tests pass in the Bayesian lane and every production failure is capability-gated. The 4 new Claude tests also passed 39/39 in production (`1.33s`) and 39/39 in bayes (`1.10s`). |
| Missing production capabilities | 62 production bad outcomes (58 failed + 4 errors) in 11 modules, plus 7 module-level skips. Production lacks `botorch`, `gpytorch`, `linear_operator`; no marker/assertion/capability-policy change is justified. |
| Tests passing in sanctioned Bayesian lane | 148 passed, 0 failed, 0 errors, 0 skipped across the same 18 modules (`HORNLAB_REQUIRE_CAPABILITIES=1`). |
| Data-dependent failures | Reproduced `tests/test_home_fitness_support.py::test_replay_equality_on_all_saved_cohort_responses`: `assert 669 == 127` (local gitignored `runs/` has 669 response files in the 6 cohort runs). Not a code regression; same as handback §6. |
| GPU-lock policy sensitivity | Handback cited `tests/test_search_cli.py:55` returning 3 under `HORNLAB_GPU_LOCK=refuse`. Current rerun of `tests/test_search_cli.py` gives `15 passed, 1 deselected` both with `HORNLAB_GPU_LOCK=refuse` and with it unset; `runs/.gpu.lock` is absent. Classify as operational lock-state sensitivity, not reproducible now. |
| Missing dependencies or fixtures | Production interpreters lack Bayesian packages; modules with no module-level `importorskip` fail with capability errors, those with one skip. No missing test fixture in the targeted modules; absent untracked YAML prerequisites matter for Claude's new tests (Section C). |

Reconciles to the handback's 64 bad outcomes as 62 capability + 1 data-dependent + 1 lock-state;
our measured failed/error split is 58 failed + 4 errors (+ those 2 failures = 60 failed + 4 errors)
rather than the handback's 61 failed + 3 errors, and the handback's 3 capability skips is
7 module-level skips in this tree — the full-matrix receipt needed to resolve that split was not
retained. The handback's total counts are therefore not independently byte-verified, only
reconstructed.

## C. Clean-checkout readiness (Task C)

Current tree verification of Claude's four tests:

```powershell
.venv\Scripts\python.exe -B -m pytest -o addopts="" -p no:cacheprovider -q `
  -m "not slow and not gpu and not crosscheck and not native" `
  tests/test_driver_exit_cache_identity.py tests/test_home_fitness_12k7.py `
  tests/test_rev6_installed_nested_run.py tests/system/test_alignment_study.py
# 39 passed in 1.33s
```

All 39 also pass under the Bayesian interpreter (`39 passed in 1.10s`).

### Exact file dependencies for Claude's changes

| Change / test | Required files and dirty status |
|---|---|
| Driver-exit cache identity (`tests/test_driver_exit_cache_identity.py`, untracked, sha16 `7f2e90053e389e4f`) | Modified `hornlab_search/config.py` (`_brief_driver_exit`, `mesh_spec`; sha16 `14ecc99e0a99ec03`) and `hornlab_search/types.py` (`MeshSpec.driver_exit`; `b51ba35dec039da2`). **Untracked YAML prerequisites:** 5 typology configs in `examples/typologies/home_hf12k7_2026-12-14/exit_study/crowex_{r12p7_a2,r12p7_a7,r18_a2,r18_a7,r18_a14p5}.yaml` and the 5 briefs they reference in `examples/briefs/home_goal_2026-12-08/exit_study/home_hf12k7_exit_{r12p7_a2,r12p7_a7,r18_a2,r18_a7,r18_a14p5}.yaml`. Those YAMLs use `search.fitness: home_w1_12k7_v1`, so the `config.py` fitness allowlist hunk is also required to load them. |
| HF 12.7 kHz fitness (`tests/test_home_fitness_12k7.py`, untracked, `3c93f4a0ee0e3d5e`) | Modified `hornlab_search/search/home_fitness.py` (`09957a5ecacc6dbc`), modified `hornlab_search/config.py` fitness allowlist, modified `hornlab_search/search/evaluate.py` (`5b76e82cc7917679`, passes `fitness_id` into `home_w1_fitness`) for the evaluator wiring. Existing tracked helpers `tests/test_home_fitness.py::_resp`, `tests/test_rev6_runtime_fitness.py::_config_with`, `examples/typologies/home_next_2026-12-09/a.yaml` and its tracked brief are present. No new fixtures. |
| Nested run lookup (`tests/test_rev6_installed_nested_run.py`, untracked, `00a6200b6134a64b`) | Two **dirty tracked** files: `docs/evidence/campaign_rev6_2026-12-12/queue/rev6_installed.py` (`5c34d2d929c9186c`, `run_hint_under_runs`, `allow_nested=True`) and `docs/evidence/sys_block_2026-12-11/library_leaders.py` (`a225e1eb4eba140b`, `allow_nested` refusal logic). These are not in the discovery handback's proposed commit file list and must be carried with the test. |
| Alignment sidecar (`tests/system/test_alignment_study.py`, untracked, `3933b387300aa540`) | Untracked `hornlab_search/system/alignment_study.py` (`62d2db2b27d7d761`). Imports tracked, unmodified `system/dsp.py`, `system/speaker_score.py`, `system/score.py`; no fixture files. |
| K2 drafted config (not read by the four tests) | Untracked `examples/typologies/home_hf12k7_2026-12-14/crowex_hf12k7_7432.yaml` (`8c6ef79b899746ae`) and brief `examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_hf12k7_2026-12-14.yaml` (`6ea943661ae9d263`); required for the K2 config to load (it uses the same 36 mm exit and `home_w1_12k7_v1`). |

Untracked exit-study hashes (sha256 first 16): typology `crowex_r12p7_a2 15104a95d9403297`,
`crowex_r12p7_a7 821d8f0b99f47523`, `crowex_r18_a14p5 fa5c651410c7b581`,
`crowex_r18_a2 75121046e28bbbba`, `crowex_r18_a7 805f1427d39e1638`; briefs
`r12p7_a2 95017349945d1634`, `r12p7_a7 bd9b1a7cf5265f13`,
`r18_a14p5 b5c9b9bb03d88b7c`, `r18_a2 513f804a8db17a37`, `r18_a7 d225724dbdf726f3` (full 64-hex
from `Get-FileHash SHA256`; prefixes above are unambiguous in this tree).

### Discovery commits and earlier dirty prerequisites

The discovery handback §8 commit list is **not self-contained** on a clean checkout at HEAD.
Static inspection found these missing prerequisite hunks / files:

1. **`hornlab_search/system/horn_assets.py`** (`550c97eeb690be04`) adds
   `InventoryResult.run_aliases`. Committed HEAD `hornlab_search/gui/data_hw_new.py:233`
   already dereferences `result.run_aliases.get(...)`, so HEAD's GUI asset path fails with
   `AttributeError` without this dirty hunk. New test
   `tests/system/test_horn_assets.py::test_duplicate_physical_solve_preserves_gui_run_aliases`
   (dirty tracked, `7916d331f96a1c66`) is also not in the §8 list but pins this dependency.
   This hunk is required by discovery commit 3 (`test_gui_hw_new`, node lifecycle, live UI).
2. **`hornlab_search/system/bass_reference.py`** (`1a27ce40595d7067`) defines
   `rectangular_boxes`. Committed HEAD `hornlab_search/system/fixed_preview.py:154` already calls
   `bass.rectangular_boxes(...)`; without this dirty hunk every real fixed/archive preview fails
   with `AttributeError`. Required by commit 1 (pilot), commit 2/tests
   (`tests/system/test_fixed_preview.py` real preview), and the fixed-horn GUI route.
3. **`hornlab_search/system/placement/preview.py`** (`79b894a8da5b85d3`) adds
   `SURFACE_PREDICATES`, `split_predicates`, `surface_pose_predicates`, `worst_preview_status`
   and the surface-aware `panel_pose`/`inspect_frontier` paths. Dirty
   `hornlab_search/system/fixed_preview.py` (`90ced196c97745d6`) imports `SURFACE_PREDICATES`
   from it, and dirty `tests/system/placement/test_preview.py` (`3b565755cb9f42e7`) exercises the
   new predicates. If the dirty `fixed_preview.py` hunk (predicate wiring/`predicate_run`) is
   integrated, this hunk is a hard prerequisite; do not cherry-pick `fixed_preview.py` alone.
4. **`tests/system/test_fixed_preview.py`** (`af0ee1ca581e86fa`) contains the new
   `test_archive_front_matches_bruteforce_over_every_group_candidate` oracle and
   `tests/system/placement/test_preview.py` contains the new surface-predicate tests; both are
   dirty tracked and absent from §8's file list.
5. **`examples/systems/two_way_80x50_700_research.yaml`** (dirty tracked, `afd1c19921a89097`) is
   a 4-line comment-only change about freestanding placement. It is the committed spec copied by
   the discovery tests and hashed by preview receipts, so keep it with the release bytes rather
   than dropping it silently.
6. Discovery commit 3 (`gui/server.py` +11 lines `9b8298ff0d3f8848`, `app.js`
   `0873e7c56242b171`, `hw_new.js` `a6cfc51e36d749a5`, `tests/gui_hw_lifecycle.mjs`) also needs
   dirty `hornlab_search/system/portfolio.py` (`c1b3b564afcc0685`) from commit 2 for
   `/api/hw/archive-discovery`; `tests/system/test_gui_hw_new.py` is tracked unchanged and uses
   `examples/systems/driver_ts/faitalpro_10pr320.yaml` + spec, both tracked, plus the
   `horn_assets.run_aliases` hunk above. No missing Python import was found in any of the four
   new tests; `tests.test_home_fitness` / `tests.test_rev6_runtime_fitness` import fine from the
   repo root namespace package (verified by the 39 passing run).

## D. Installed cache reproducer (Task D)

Inspected `hornlab_search/search/speaker_fitness.py` functions at their current definitions:
`speaker_identity` (`:288`), `speaker_case_dir` (`:302`), `_cache_is_current` (`:330`),
`verified_cache_request` (`:408`), `verified_cache_decision` (`:444`), `speaker_terms_for`
(`:638`).

**Finding (yes):** changing driver exit radius or angle while retaining the same horn design
can reuse an incompatible installed result.

- `speaker_identity(box, model)` hashes only `cache_schema, score_id, grid_id, box, model`;
  no driver exit. `speaker_case_dir` therefore maps both exits to the same
  `speaker_cases/<identity>/<design_hash>` directory.
- `_cache_is_current` compares the stored record against only `cache_schema, score_id,
  design_hash, box, n_frequencies, grid_id, model, mesh_sha256`. Its `mesh_sha256` is the hash of
  the **stored** `mesh.msh`, not of the mesh that the current cfg/driver exit would build, so a
  stored case from exit A passes for exit B without rebuilding. `case.json` checks only that
  `solver_meta.angle_convention` names both planes.
- `speaker_terms_for` calls `speaker_case_dir` and `_cache_is_current` without ever reading the
  brief driver exit, so it reports `speaker_cache="hit"` and rescales/serves exit A's fields.
- `verified_cache_request` also omits driver exit (only design/box/model/score/grid), and
  `VERIFIED_CACHE_INPUT_KEYS` has no exit key; if a caller's `physical_inputs` declaration does
  not include exit, the verified route inherits the same collision (the inspector binds declared
  physical inputs and stored bytes, not the brief exit).

### Smallest reproducible counterexample (temporary fixture, no solve, no live cache)

Run from the canonical checkout with production `.venv`; the only files written are in a
`tempfile.TemporaryDirectory()`:

```powershell
@'
import hashlib, json, tempfile
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from hornlab_search.search import speaker_fitness as sf
from hornlab_search.system.speaker_solve import installed_frequencies, installed_grid_id

design_hash = "abcdef123456"
with tempfile.TemporaryDirectory() as td:
    root = Path(td); cache_root = root / "cache"
    case_dir = sf.speaker_case_dir(cache_root, design_hash, box="12in", model="half")
    case_dir.mkdir(parents=True)
    (case_dir / "fields.npz").write_bytes(b"fake fields")
    (case_dir / "mesh.msh").write_bytes(b"synthetic stored mesh")
    (case_dir / "case.json").write_text(json.dumps({
        "solver_meta": {"angle_convention": "horizontal x, vertical y"}}), encoding="utf-8")
    score_id = sf.SCORE_ID
    (case_dir / "score.json").write_text(json.dumps({
        "cache_schema": sf.CACHE_SCHEMA, "score_id": score_id,
        "design_hash": design_hash, "box": "12in",
        "n_frequencies": int(installed_frequencies().size),
        "grid_id": installed_grid_id(), "model": "half", "score_frequencies": 28,
        "mesh_sha256": hashlib.sha256((case_dir / "mesh.msh").read_bytes()).hexdigest(),
        "seconds": 1.0, "dofs": 100, "l_spk": 2.5, "terms": {"score_id": score_id},
    }), encoding="utf-8")
    fake_score = SimpleNamespace(
        terms={"score_id": score_id, "l_spk_installed_only": 2.6}, l_spk=2.5,
        choice=SimpleNamespace(xo_hz=900.0, crossover_type="LR4",
                               relative_delay_ms=0.0, polarity_woofer=1.0),
        freqs_hz=np.zeros(28))
    calls = []
    sf._score_stored = lambda case_dir, design_dir: fake_score
    sf._solve_and_store = lambda *a, **k: (calls.append(1), (_ for _ in ()).throw(
        AssertionError("solve called")))[1]
    def cfg(r, a):
        return SimpleNamespace(
            brief={"target": {"coverage_h_deg": 80.0, "coverage_v_deg": 50.0},
                   "driver": {"exit_radius_mm": r, "exit_angle_deg": a}}, search=None)
    design = SimpleNamespace(hash=lambda: design_hash)
    exits = [(18.0, 2.0), (12.7, 2.0), (12.7, 7.0)]
    print("identity same:", len({sf.speaker_identity("12in", "half") for _ in exits}) == 1)
    print("request same:", len({json.dumps(sf.verified_cache_request(design_hash, "12in", "half"),
                                             sort_keys=True) for _ in exits}) == 1)
    for r, a in exits:
        value, terms = sf.speaker_terms_for(
            design, cfg(r, a), run_dir=root / "run",
            design_dir=root / "designs" / design_hash, backend=None,
            f_value=0.5, f_terms={"w1_h_mean_deg": 80.0, "w1_v_mean_deg": 50.0},
            cache_dir=cache_root)
        print((r, a), terms.get("speaker_cache"), terms.get("speaker_status"),
              terms.get("speaker_l_spk"), round(value, 6))
    print("solve calls:", len(calls))
'@ | .venv\Scripts\python.exe -B -
```

Observed output:

```text
identity same: True
request same: True
(18.0, 2.0) hit solved 2.5 2.74967
(12.7, 2.0) hit solved 2.5 2.74967
(12.7, 7.0) hit solved 2.5 2.74967
solve calls: 0
```

(The rewritten `score.json` above stays inside the temporary directory; no live cache or solve was
touched.)

### Recommended ownership / test location

- **Campaign S** owns `hornlab_search/search/speaker_fitness.py` and `tests/test_rev6_speaker_fitness.py`.
  Add the regression in `tests/test_rev6_speaker_fitness.py` beside the existing
  `stored_speaker_case` cache tests (`test_a_cached_case_is_rescored_and_never_resolved`,
  `test_the_case_dir_ends_with_the_design_hash`, `test_a_changed_identity_or_stored_record_resolves_again`)
  and in the verified-cache block beside `test_verified_cache_blocks_a_changed_request`. The test
  should reuse the `stored_speaker_case`-style fixture and assert that two `speaker_terms_for`
  configs with the same design/box/model but different brief driver exits resolve to different
  identities/requests/case dirs (or at minimum, that the second exit is not a cache hit).
- Correction direction (not implemented here): fold normalized `(exit_radius_mm, exit_angle_deg)`
  into `speaker_identity`, `speaker_case_dir`, `verified_cache_request`, the stored
  `score.json` record and `_cache_is_current`; thread the resolved cfg/brief exit through
  `speaker_terms_for` and `verified_cache_decision`; preserve the legacy `(18.0, 2.0)` identity
  or explicitly version/invalidate pre-existing cache records. Do not write a production fix in
  this verification lane.

## Blockers / next actions

1. **Parent / Campaign S:** treat the driver-exit installed-cache collision as a release blocker
   for any installed solve on a nonlegacy exit; `speaker_identity`/`speaker_case_dir`/
   `_cache_is_current`/`verified_cache_request` all need the fix and a real test in
   `tests/test_rev6_speaker_fitness.py`.
2. **Parent integration:** diagnose why the full-matrix failed/error split (61/3) differs from
   the focused split (60 failed/4 errors including data/lock) and retain one raw full-matrix
   JUnit/log receipt next time; do not claim full-suite PASS from this report (only the 18
   affected offline modules and 4 new Claude modules were exercised).
3. **Parent integration:** include the missing dirty prerequisites listed in Section C when
   packaging discovery/Claude commits: `horn_assets.py` (`run_aliases`), `bass_reference.py`
   (`rectangular_boxes`), `placement/preview.py` (surface predicates), the dirty discovery tests
   (`test_fixed_preview.py`, `test_horn_assets.py`, `placement/test_preview.py`), the modified
   spec comment, and the untracked exit-study/K2 YAML trees. Do not stage them in this lane.
4. **No production dependency change recommended:** do not install BoTorch into production
   `.venv`; the sanctioned `bayes-venv` lane passed 148/148 affected tests with the project
   thread caps.
5. **Data-dependent and lock-sensitive outliers** (`test_home_fitness_support.py:384`,
   `test_search_cli.py:55`) are local-state/operational, not code regressions; reconcile or
   quarantine their test fixtures without weakening assertions.

## Evidence inventory

- `runs/junit/`: no retained full-matrix receipt for 2026-12-14; historical receipts checked:
  `docs/archive/2026-12/TEST_FAILURES_HANDOFF_2026-12-02.md` (62-test Group A),
  `docs/evidence/closeout_2026-12-10/S3_full_suite.md`.
- Focused production commands and outputs: reproduced above (counts and exact IDs).
- Sanctioned Bayesian command: reproduced above; `148 passed, 361 warnings in 70.42s`.
- Claude four-test run: production `39 passed in 1.33s`; bayes `39 passed in 1.10s`.
- Temporary reproducer output: reproduced above (`identity same: True`, `request same: True`,
  three `hit solved 2.5`, `solve calls: 0`).
