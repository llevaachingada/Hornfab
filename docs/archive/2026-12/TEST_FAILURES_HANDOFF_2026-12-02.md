# Test-failure handoff for a senior agent — 2026-12-02

**Status:** CLOSED 2026-12-09 — retained as historical triage. All 73 IDs were removed by the
2026-12-02/09 remediation; the surviving release posture (P0 generator-digest revert, capability
lanes, interpreter limits) is in
[`docs/handoffs/TEST_INFRA_OWNER_DECISIONS_2026-12-09.md`](../../handoffs/TEST_INFRA_OWNER_DECISIONS_2026-12-09.md).
Original status line follows: READ-ONLY HANDOFF. No fix had been applied at the time of writing.
**Evidence:** `runs/junit/final_2026-12-02.xml` (6928 cases, 73 bad, 39 skipped, 6816 passed,
wall 503.9 s at `-n 6` with caps), `runs/junit/final_2026-12-02.log`. Serial reproduction:
`runs/junit/failure_traces.txt`; extraction script `runs/junit/failure_detail.py`.

## 0. What is established

- The 73 failures are **not** caused by the 2026-12-01/02 test-infrastructure work. The baseline
  JUnit (`runs/junit/baseline_2026-12-01.xml`, taken before those edits) had **76** bad cases;
  the final has **73**. Set comparison: **0 new failing test IDs, 3 resolved**.
- All 20 non-BoTorch failures were re-run serially with the pinned interpreter and thread caps and
  reproduced identically (`runs/junit/failure_traces.txt`, exit 1).
- Nothing was skipped, xfailed, weakened or tolerance-adjusted to obtain these counts.
- Do NOT treat this as a green-suite task. Several groups are contract or safety invariants; they
  need an owner decision, not a pin update.

## 1. Group A — optional BoTorch/gpytorch engine unavailable (62 tests, ~85%)

**Symptom:** `hornlab_search.studies.schema.Unavailable: metric model fit refused:
capability_missing: optional BoTorch engine is unavailable: ModuleNotFoundError: No module named
'gpytorch'` (50 tests); `AssertionError: capability_missing` in four `test_bo_metric_constraints`
module-fixture setups; `metric_engine_unavailable` in `test_bo_policy_metric`; and results with
`status='unavailable'` / `reason='all_arms_failed'` / `'model_unavailable'` in
`test_bo_physical_composite` (2) and `test_bo_metric_diagnostics` (5).

**Affected modules:** `tests/test_study_gui_metric.py` (11), `tests/test_studies_package_metric_real.py`
(11), `tests/test_studies_cli_metric_canary.py` (9), `tests/test_studies_metric_offline_package.py`
(7), `tests/test_studies_metric.py` (6), `tests/test_studies_metric_recovery.py` (5),
`tests/test_studies_metric_offline_service.py` (1), `tests/test_bo_metric_constraints.py` (4 setup),
`tests/test_bo_policy_metric.py` (1), `tests/test_bo_physical_composite.py` (2),
`tests/test_bo_metric_diagnostics.py` (5).

**Why:** the tests build a real metric model (`fit_metric_model`) as part of setup. This `.venv`
has no `botorch`/`gpytorch`; the production code correctly returns an `unavailable` capability
result instead of crashing, but the tests assert `status == 'ok'`. This is an environment/coverage
gap, not a code regression. The 2026-11-13 audit already identified "18 `requires_botorch` tests
never run in CI" as an open coverage hole.

**Decision needed:** (a) add an approved optional `[bayes]` dependency set and CI job so these run
for real, or (b) explicitly document the gap in CONTINUITY/ISSUES. **Do not** install dependencies
without owner approval, and **do not** add skips/xfails or rewrite the assertions to accept
`unavailable` — that would remove the capability check the tests are protecting.

## 2. Group B — objective-version / manifest pin drift (3 tests, contract)

- `tests/test_objective_v8.py::test_v8_is_registered_nowhere_and_never_changes_a_default` —
  `SUPPORTED_OBJECTIVE_VERSIONS` now contains one more item, `11`, than the pinned
  `(1,2,3,4,5,6,7,9,10)`.
- `tests/test_objective_v8.py::test_v8_key_set_is_v4_minus_load_plus_the_extras` — extra key
  `'oa_excess_raw'` in `V8_ALL_KEYS`.
- `tests/test_dataset_manifest.py::test_manifest_census_groups_and_provenance` — manifest
  `objective_versions` contains extra `'11'`.

**Why:** a v11 objective/keyset was added since these pins were written; the tests deliberately
assert that v8 registration does not change defaults. `01_CONTRACTS.md` is frozen.

**Decision needed:** owner confirms whether v11 registration and the new key are a sanctioned
contract change. If yes, update the pins in the same commit as the contract amendment and record
the provenance; if no, the introducing lane must revert. Do not "just make the assert pass".

## 3. Group C — example/queue data drift (2 tests)

- `tests/test_targets.py::test_from_dict_round_trips_example_targets[score_identities.yaml]` —
  `KeyError: 'target'` while round-tripping `examples/score_identities.yaml` (file was touched by
  an integration lane; see 2026-12-02 CONTINUITY entry about the duplicate `source:` key).
- `tests/test_queue_fable_scout40.py::test_scout40_jobs_are_budgeted_and_grouped` — expects 18
  jobs, the committed queue now has 24 (new scout40 jobs added by another lane).

**Why:** committed example/queue data changed shape or grew, and the tests pin the old contents.
**Decision needed:** owning lane decides whether the YAML or the pin is wrong. Update the pin with
a dated provenance note if the data change was authorised; otherwise revert the data. Do not
delete the test.

## 4. Group D — geometry/envelope and generated-history behaviour (3 tests, scientific)

- `tests/test_design_generated.py::test_failure_marker_replays_without_counting` and
  `::test_failure_marker_is_ignored_after_a_library_change` — expected error prefix
  `invalid_geometry`, got `invalid_envelope: generator: GeneratorError: ... mouth 800 x 800 mm,
  depth 180.0 mm exceeds the production envelope 360 x 360 x 220 mm` (design hash `c19f76856dd0`).
- `tests/test_tools_search_preflight.py::test_generated_history_fallback_reads_grid_knobs:433` —
  `assert history is not None`; the generated-history fallback failed to recover knobs.

**Why:** the first two sit exactly at the boundary of the 2026-11-30 product-size policy owner
amendment: product-box fit must be a soft objective, not a geometry-validity refusal, while real
physical/resource guards must stay. It is not yet established whether the 360×360×220 mm
`production envelope` here is a legitimate physical guard or the forbidden hard product-box
clamp. The third likely reflects a persisted generated-design format change from the new family
work.

**Decision needed:** senior review with `hornlab-acoustic-grounding` and the size-policy contract
before touching anything. Do not widen the assertion or relabel the error just to get green.

## 5. Group E — safety guard (1 test, highest priority)

`tests/test_b8_lanes_bounded_gui.py::test_study_modules_have_no_host_cleanup_or_process_kill_paths` —
`study path can touch hosts/processes: [('hornlab_search/gui/study_jobs.py', 'subprocess.Popen')]`.
A new GUI study-jobs module introduced a real process launcher in a module the guard classifies as
study code. This guard protects against the documented host-kill failure mode. **Do not** add the
path to an allowlist or weaken the guard. Either move the launcher out of the study path or get an
explicit owner ruling that this Popen is an authorised GUI job launch, with a narrow, reviewed
exception and a test that still proves no host cleanup/kill.

## 6. Group F — size-policy gate in night dry-run (1 test)

`tests/test_search_zero_dimensions.py::test_night_dry_run_passes_free_search_resume_and_unloadable:117`
— `ConfigError: bad.yaml: missing required key 'mesh'`, raised from
`tools/run_campaign_night.py:637 check_size_admission` via `load_config`. The deliberately
unloadable config now trips the newly added size-admission check before the "job unloadable →
free-dimension check skipped" path the test asserts.

**Decision needed:** owning night-runner lane should make the admission gate skip unloadable
configs using the same refusal path as the rest of `run_night`, or update the test's expected
mechanism if the new behaviour is intended. Preserve the test's intent (unloadable jobs must not
block the dry run).

## 7. Group G — cache-producer inventory (1 test)

`tests/test_cache_producer_audit.py::test_caller_coverage_includes_real_call_sites` — the audit
does not know producer `('hornlab_search/search/evaluate.py', '_compute')`. `AGENTS.md` records
that this same file was missed before because of a UTF-8 BOM. Confirm whether `_compute` is a real
cache producer; if so, register it in the audit inventory with its call sites, not by removing the
assertion.

## 8. Suggested work order

1. **E (safety)** and **B (frozen contract)** — owner decisions first; they can invalidate other work.
2. **D (scientific envelope)** — senior acoustic review; do not let a speed-focused lane decide.
3. **A (optional deps)** — largest count; once the owner chooses `[bayes]` CI vs documented gap,
   the fix is mechanical but must be approved. This is the only group likely to make the suite green.
4. **F, G** — small owning-lane fixes.
5. **C** — data/pin reconciliation.

## 9. Verification gate for whoever takes this

Run with the pinned interpreter, five thread caps, and no xdist:

```
.venv\Scripts\python.exe -m pytest -m "not slow and not gpu and not crosscheck and not native" `
  -p no:cacheprovider -q --junitxml=runs/junit/<new>.xml
```

Acceptance: compare bad-test ID sets against `runs/junit/final_2026-12-02.xml`; report
**new/removed IDs**, passed/failed/skipped counts and wall time. Any removed failure must name the
file:line change that fixed its root cause. No skip, xfail, tolerance widening or assertion
deletion is acceptable as a fix, and no GPU campaign or production acoustic objective may change.
The parent integrator owns all git mutations.
