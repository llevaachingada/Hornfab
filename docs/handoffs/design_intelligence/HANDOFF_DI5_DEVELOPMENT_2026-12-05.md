# DI5 development continuation — 2026-12-05

> **Superseded 2026-12-08** by [COLLABORATOR_HANDOFF_2026-12-08.md](../COLLABORATOR_HANDOFF_2026-12-08.md). Kept as background.

Owner direction: prioritize functional GUI/UX and continue Astra slice 7 development without converting the failed G3 release gate into a pass. Original release restrictions remain: no GPU/mesh/solve/jobs, production restart, index refresh, or push while baseline is red.

## Implemented
- `hornlab_search/explorer/experiment_setup.py`: canonical server re-admission of plans, exact archived parent and preview child seed identities, copied size5 brief, unique scratch, loader/size/brief checks, ordered byte approval digest; private publication via exclusive same-volume hard links, sidecar first and manifest last; caught-failure cleanup only owned files; read-only incomplete-set inventory.
- `hornlab_search/explorer/launchpad.py`: build/save wrappers, v2 lineage completeness and refusal to silently use a controlled arm as a Bayesian study. Existing Refine path unchanged.
- `tests/test_di5_experiment_setup.py`: ordered approval, same-plan concurrency, adjacent plans, rollback, incomplete/tampered sets, traversal, approval/route gate, actual subprocess death, recovery inventory.
- HTTP save and GUI save remain disabled: no accepted runnable DI4 route or fresh authority. No v2 index controlled-arm promotion. The optional remesh-noise arm refuses because its precise config route is not validated.

## Raw evidence
Scratch: `scratch/di_wave1_f5eb2a254360428aaa2c46005b80328c/`.
- `di5_tests.xml`, `di5_tests.log`, `di5_tests_exit.txt`: 174 tests, 0 failed, 0 errors, 0 skips before recovery additions.
- `di5_recovery.xml`, `di5_recovery.log`: nine focused transaction/recovery tests pass including process exit 73 after first exclusive sidecar link.
- `di5_materialization.log`, `di5_materialization.json`: historical plan refused by current authority: stale_plan / unknown_investigation. Internal scratch-only materialization (not admitted, not saved) of control 4140768780f0, treatment fc9b00ca7879 (-1 mm), treatment be940e018fce (+1 mm). All three configs load, exact hash, size policy, brief round-trip. Both treatments warn upstream_change_for_local_operator; ready_to_save false. Copied size5 changes historical scoring comparability.
- `preview_third.log`: third archived horn 68001408e339 neutral exact, L_mm -1 -> 349ad865ebfb, RMS 0.526286 mm, throat movement 0, no warnings. Prior tiny positive dose refused inert; not erased. Three archived hosts now have non-inert API examples, only one real browser geometry pilot verified previously.
- `editor_smoke.log`: previous editor browser verified exact download/digest, refusal and unchanged jobs before source edits. Current authority cannot regenerate old investigations after source edits.
- Production listener still PID 47964 on 127.0.0.1:8765. No production deployment or new published arm configs.

## Next implementation and acceptance
1. Preserve source-specific authority checks; a new explicit bounded index-refresh authorization is required after source work settles. Do not weaken the package identity check or treat old plans as current.
2. Finish DI4 warnings/preview-only contract and three browser pilots; validated warning-free changed-child-run route before enabling any runnable DI5 save. Independent record edits and cross-family transfers remain preview-only. No silent acoustic claims.
3. Define remesh-noise arm route before supporting it. No automatic causal claims. Finish controlled-arm index linkage and GUI build/save handoff, including stale digest/refusal/incomplete state, once authority and route are accepted. Run final narrow tests, then separately authorized per-arm CLI dry-runs: cli._dry_run actually builds a temporary mesh, prohibited under current operating rules.
4. DI6 remains ineligible on current evidence (zero compatible independent parent groups). Continue development of discovery surfaces without claiming predictive models.
5. Release G3 remains HOLD; no commits/push/restart/index rebuild in this increment.
