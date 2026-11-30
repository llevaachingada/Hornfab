# Work packages for sub-agents (CPU only; at most 3 at a time; files disjoint within a round)

The orchestrator assigns a sub-agent with: "Read `docs/handoffs/directional_sculpt_2026-11-29/WP<n>_*.md` and do it."

## Rules every sub-agent must follow
- **No GPU** (no solves, no nights, no `hornlab-search search/run`). Mesh building on CPU is fine.
- **No git**, not even `git add`. The orchestrator commits.
- Touch only the files the WP lists under Deliverables; anything else needs the orchestrator's OK.
- Interpreter: `.venv\Scripts\python.exe`. BoTorch work: `..\oc-wt\bo-study\bayes-venv\Scripts\python.exe`.
- Tests: `-p no:cacheprovider`. While a night is live, offline tests only.
- Finish with:
  - a short report: what changed, the test summary line, open risks;
  - the exact GPU request, if any (a night YAML path written with `directional_wave_queue`, or a bank path).

## Rounds

| Round | WPs (parallel) | Why this order |
|---|---|---|
| 1 | **WP2** multi-parent infrastructure, **WP6** BO-bridge readiness, **WP3** BLD-landscape parents | WP2 unblocks parents; WP6 finds BO integration refusals early (on smoke/tranche rows); WP3 is YAML + report only |
| 2 | **WP4** mechanism vocabulary (new kind v2), **WP1** ledger v2 + evidence, **WP5** space-filling + 16 kHz tier prep | WP4 edits the bank builder after WP2; WP1 needs CMA rows and parent rows |
| 3 | **WP7** pause button (search + night + GUI), only once the GUI lane's uncommitted files are committed; plus re-runs of any bounced WP | WP7 touches shared production files (cma.py, the night runner, GUI) |

## File ownership map

| WP | Owns (may edit) | Must not touch |
|---|---|---|
| WP2 | `tools/geometry/directional_sculpt_throat_bank.py`, `solve_directional_bank.py`, `solve_directional_vneck_screen.py` (default behaviour byte-identical), `directional_wave_queue.py`, `directional_wave_next.py`, `tools/analysis/directional_wave_gate.py` (the TH constants stay), new `tests/test_directional_multiparent.py`, new `examples/typologies/directional_parents_2026-11-29/` | kernels, family files, registry |
| WP3 | new `examples/typologies/directional_sculpt_bld_landscape_2026-11-29/`, new `tools/geometry/directional_bld_landscape_report.py`, new `docs/evidence/directional_sculpt_bld_landscape_2026-11-29/` | the v2/v3 kernels (use them as they are) |
| WP6 | new `docs/evidence/directional_throat_bo_readiness_2026-11-29/`, new `tests/test_directional_throat_bo_intake.py` | `hornlab_search/bo/*`, `hornlab_search/studies/*` (report needed changes; do not make them) |
| WP4 | new `hornlab_search/design/generators/_directional_throat_v2.py`, new `directional_throat_v2_family.py`, `family_registry.py` (`_added()` only, one line), `directional_sculpt_throat_bank.py` (`kernel:` option), new `tests/test_directional_throat_v2.py` | `_directional_throat_v1.py`, `directional_throat_family.py` (frozen: CMA rows depend on them) |
| WP1 | `tools/analysis/directional_ledger.py`, new `tests/test_directional_ledger.py`, `docs/evidence/directional_sculpt_ledger/`, new `docs/evidence/directional_sculpt_throat_bank_2026-11-29_wave1/README.md` | gate thresholds |
| WP7 | `hornlab_search/search/cma.py` (pause check), `tools/run_campaign_night.py` (exit 76 = paused), `hornlab_search/gui/server.py` + `static/*` (Pause/Resume buttons), new `tests/test_search_pause.py`, the night-queue skill section | anything another lane holds uncommitted |
| WP5 | new `tools/geometry/directional_wave_sobol.py`, new `tests/test_directional_wave_sobol.py`, new `docs/plan/HF16K_TIER_PROPOSAL_2026-11-29.md` | mesher, DOF caps |
