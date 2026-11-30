# WP6 — Metric-BO bridge readiness for `directional_throat_v1` (CPU only; no git, no GPU; read-only on BO/study code)

**Read first:**
- runbook §12–§13 (`docs/research/typologies/rx_freestanding_2026-11-28/06_ORCHESTRATOR_RUNBOOK.md`);
- `docs/guides/BAYESIAN_STUDIES_RUNBOOK.md`;
- the metric-BO summary in `docs/CODE_MAP.md` (search "Metric-aware BO");
- `docs/research/metric_bo_2026-11-22/12_HANDOFF_2026-11-24.md`.

**Goal.** Find every integration refusal NOW, on the existing CMA rows (smoke run `runs/20261129T061809Z-screen-47791b` plus tranche-1 runs as they appear), so the BO study is ready when the cohort reaches 100 rows. Owner intent: "set up our solves on CMA so that the Bayesian optimization stuff will run after we have a sufficient amount of CMA solves".

## Tasks
1. **Knob recovery.**
   - Check `hornlab_search.design.generated.GeneratedSpace(...).knobs_for(design)` on saved `directional_throat_v1` designs: rebuild the Design from `runs/<run>/designs/<hash>/design.json` and the run's config.
   - Check that `metric_intake` can rebuild historical generated designs of this family from their provenance recipes.
   - Put this in `tests/test_directional_throat_bo_intake.py`, skipping when the runs are absent.
2. **Cohort.** Run `tools/analysis/study_cohort.py` (read its `--help`) for task `dt_A_honly__home700_v11cd` over the `dt_A_honly_s*` runs. Report the usable rows, every exclusion reason and the grouping.
3. **Preflight.** With the bayes-venv interpreter, run `tools/bo_compare/preflight_arms.py` the way its docstring and `docs/queue/BO_VS_CMA_PLAN_2026-11-15.md` describe, for an arm on this task with `--min-rows 100`.
   - **Expected now:** refused for too few rows. That is fine.
   - Record ANY other refusal verbatim: encoding, identity, metric policy, objective version, generator, bounds, budget profile.
4. **Encoding.** Check whether `bo/encoding.py` (active projection, d=13 historical) and `metric_identity.py` accept a 3-dimensional `g_dst_*` space; read the code paths, do not edit them. Then dry-run `prepare_study.py --task dt_A_honly__home700_v11cd --policy scalar --min-rows 1` into a scratch `--root` (study root under `scratch/`), so the full pipeline is exercised on the few rows that exist.
   - **This study must NOT be launched.** Delete nothing.
5. Write `docs/evidence/directional_throat_bo_readiness_2026-11-29/README.md`. It contains:
   - each step's command;
   - its exact output (byte-accurate quotes per the `hornlab-evidence` skill);
   - a readiness verdict;
   - for each blocker, the minimal change needed in `hornlab_search/bo` or `studies`. **Propose it, do not implement it**: the orchestrator asks the owner.

## Deliverables
- The files listed under WP6.
- The verdict: READY at 100 rows / BLOCKED (with the list).
- The command block the orchestrator will run at ≥ 100 rows.
