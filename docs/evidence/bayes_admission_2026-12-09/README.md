# Bayesian admission for v11 — 2026-12-09 (build-lane work package C)

**Partial.** Registration and identity gaps are closed and proven on two v11 families. Package and
dry run are still refused by a real `bo/` capability gate, which the handoff puts out of scope; the
gate is recorded below with its exact refusal. No GPU, no solve, no git mutation by the worker.

## What changed

| Path | Change |
|---|---|
| `hornlab_search/studies/builders.py` | Registers `iwar_beak_pm5__home900_v11cd`, `klangfilm_pm5__home900_v11cd`, `rolled_pm5__home900_v11cd` against the existing size5 brief. Resolved-brief content hash replaces raw file-byte hashing for admission. `seed_params` is excluded from derived task identity. |
| `tests/test_studies_v11_bayes_admission.py` | New: the two-family chain, the package gate, the three unchanged refusals (99 solves, mixed brief, oversize brief), and the identity boundary. |

`explorer/launchpad.py` needed no change: it already calls `studies.production.objective_admission`.

## Refusal surface (horn page to package)

| Gate | Class | Action |
|---|---|---|
| size5 baseline required for a bayes draft | real owner safety | unchanged; oversize brief test |
| objective version not in {4,7,10,11} | real opt-in | unchanged |
| v11 task absent from `_TASK_REGISTRY` | registration gap | **closed** for the three tasks |
| draft brief copy hashed by raw file bytes | bookkeeping | **closed**: resolved brief payload hash |
| `seed_params` treated as task identity | bookkeeping | **closed**: excluded; the catalog's own `task_identity` (`dataset/catalog_identity.py:162`) is family/brief/brief_hash/target/version only, so a start arm and its parent are one training task |
| config/brief version disagreement, unfreezable v11 policy | real identity safety | unchanged |
| fewer than 100 compatible solves | real owner minimum | unchanged; 99-solve test |
| mixed brief / version / pin cohort | real cohort safety | unchanged; mixed-brief test |
| generated-rows family with no BO closed surface | real `bo/` capability gate | **not closed**; `_load_pool` raises `generated rows family has no BO surface capability`, so package/dry run refuse the typed proposal |

## Proof

Two different generator families, both on the size5 brief, with the canonical dataset counts
(`study_cohort.available`, read-only):

```text
iwar_beak_pm5.yaml -> 300 compatible solves (beak_v1)
klangfilm_pm5.yaml -> 150 compatible solves (klangfilm_lame_hv_core)
rolled_pm5.yaml    -> 114 compatible solves (registered, not the two-family proof)
```

The test fixture uses real configs/briefs and a 100-row fixture dataset (30 replayable records; the
rest are compatible but refused at strict intake because they carry no generator recipe). It drives
Explorer draft -> save -> cohort -> snapshot -> training -> analysis (`bo-physical-metric-v11/1`) and
asserts the proposal **data** gate is `ok`. It does not fake a solver or a candidate pool.

## Commands and output

Interpreter `C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe`, `PYTHONPATH` = this
worktree, from `C:\Users\hunte\Hrns\hornfab-build-lane`:

```text
$ pytest tests/test_studies_v11_bayes_admission.py -o addopts="" -q -p no:cacheprovider
6 passed in 79.74s (0:01:19)

$ pytest tests/test_studies_production_versions.py tests/test_studies_registry_b1.py `
    tests/test_study_builders.py tests/test_studies_package_b2.py tests/test_study_package_gate.py `
    tests/test_bo_prepare_study_cli.py tests/test_study_api_m3.py tests/test_studies_b5_integration.py `
    tests/test_directional_throat_bo_intake.py tests/test_study_gui_production.py `
    -o addopts="" -q -p no:cacheprovider
72 passed, 5 skipped in 13.23s

$ pytest tests/test_replay_v7_study.py tests/test_bo_pareto_production.py `
    tests/test_bo_native_policy_gate.py tests/test_directional_throat_bo_intake.py `
    -o addopts="" -q -p no:cacheprovider
20 passed, 6 skipped in 5.57s

$ pytest tests/test_explorer.py -k "launchpad or draft or bayes or study or lineage or save or lp" `
    -o addopts="" -q -p no:cacheprovider
16 passed, 90 deselected in 1.82s
```

The worker's own runs reported the same counts (6 / 72+5 / 20+6 / 16); both runs are independent
invocations.

## Identity change — owner adjudication 2026-12-09

- Admission hashes the **resolved** brief payload, not the bytes of the file a config points at.
  A launchpad draft writes its own re-serialised brief copy; byte hashing refused that unchanged
  task. Any field that changes the task (target, weights, objective, envelope, driver, grid,
  mounting) still changes the hash.
- Task identity now resolves the `DesignSpace` and removes only the **starting coordinates of
  searched knobs** from the resolved seed. Fixed parameter values (`search: false` pins), the
  normalized bounds, `search.links`, family, generator/shape law, mesh, solve, mounting, grid and
  the brief remain identity. Optimizer treatment (algorithm, budget, RNG seed, restarts, surrogate,
  warm start, gates) is not identity.
- This corrects the earlier over-broad exclusion of the whole `seed_params` and `search` blocks.
  The dataset's catalog `task_identity` also excludes the start point, so a start arm and its
  parent are one training task; but a changed fixed value or a changed link is a different
  feasible space and is refused.
- Tests (`test_task_identity_keeps_the_space_and_drops_only_start_and_treatment`): a
  nondegenerate active-coordinate start inside its own range is the same task; changing budget/RNG
  seed treatment is the same; two different pinned values differ; adding a link and changing its
  scale differ; changing the brief and narrowing a bound differ. The earlier Klangfilm case
  changed a fixed parameter with identical bounds and proved nothing.
- Neither change is a new threshold, objective, or frozen-contract edit.

## 2026-12-10 census qualification (the accepted 100-row cohort is not yet usable)

The handoff asked whether an explicit selection of the accepted 100-row `iwar_beak_pm5` group is
qualified. The answer is **no**:

```text
run 20261126T023830Z-screen-8991b8: 100 rows parent 3ce85c… (allow-listed),
                                    200 rows parent d6fb8c… (never allow-listed),
                                     18 rows with no parent digest (other exclusions)
study_cohort.available = 300; selected group = the 200-row d6fb group; typed refusal.
```

Both digest groups fail the same way at strict intake: the saved recipe re-materialises to a
different **design hash** than the recorded one. Examples:

```text
s0101:r0201 parent 3ce85c…  recorded b0ef6e6d3ba3 -> re-materialised 364907608d2
s0106:r0317 parent d6fb…    recorded 24f2c40a1687 -> re-materialised 364907608d2
```

The same re-materialised hash across the two parent digests is the useful clue: the current
`beak_v1` wrapper geometry is deterministic, but its historical `design_hash` identity is not
reproduced by today's wrapper. This is a wrapper-identity/reconstruction gap, not a digest
allow-list gap; adding `d6fb…` to the allow-list alone will not make the cohort encodable. Do not
force the cohort, lower the 100-row threshold, or replay stored J without a ranked selection.
Qualifying the 100-row group needs a wrapper-level recipe/version identity fix first.

## Still open

- **Package and dry run for every v11 size5 task** stop at `_load_pool`: no registered BO closed
  surface for `beak_v1`, `klangfilm_lame_hv_core` or `rolled_family_rect_bb_v1` (or
  `pool_exhausted`). Closing that is `bo/` work; acceptance #1 stays partial until it lands.
- Three further eligible tasks are not registered: two `fav008_roll_v2_size5_*` (no size5 brief file
  exists) and `favl_pm5_size` (its `osse_rollback` rows cannot be re-encoded by
  `bo.data.build_native_training_set` after a restart).
- CI installs the pinned `gpytorch`; the first CI runs exposed two fixture/compatibility issues that
  are now fixed: the real gate returns `unavailable` / `legal_pool_required` there (not
  `capability_missing`), and identical fixture rows hit `flat_training_response` before the pool
  gate. The fixture now tilts each row's synthetic pattern. Verified in an existing local venv with
  gpytorch 1.15.2 / botorch 0.18.1: 6 passed in 76.53 s; engine-less project venv: 6 passed in
  82.35 s. The final CI run on the fixed head is the remaining confirmation.
- No real solve, no GPU, no dry-run launch; nothing here says Bayesian beats CMA.
