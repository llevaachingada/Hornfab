# Commit plan: directional-sculpt lane (orchestrator = integrator)

## General rules
- **Branch:** `hornfab-all-2026-11-18`. Commit locally. Push only if the owner's kickoff line says `PUSH: allowed`.
  Every pushed commit must carry `docs/CONTINUITY.md` and `docs/ISSUES.md` (repo push rule); do that in every commit anyway.
- **Explicit paths only.** Before each commit run `git status --short` and stage only the paths listed for that checkpoint.
  Leave other lanes' files untouched, unstaged and uncommitted: GUI (`hornlab_search/gui/*`), `hornlab_search/system/*`, `tests/system/*`, `examples/typologies/{cd_v11_completion,compact400,favL,priority10,round2}_*`, `README.md`, `NOTES_FOR_SENIOR.md`, `docs/favorites/*`, `docs/guides/BETA_QUICKSTART.md`, `examples/score_identities.yaml`, `tools/analysis/specs/*`, `tools/system/*`, `tests/test_gui_globe_full.py`.
- **No large binaries:** never stage `*.mp4`, and never stage `*.npz` > 1 MB under `docs/evidence/`. The file `docs/evidence/directional_sculpt_photo_screen_2026-11-28/field_planes/field_planes.npz` (2.3 MB) and the `videos/` folder stay local. Mention them in the README as "local only". PNGs ≤ 3 MB are fine.
- **Before every commit**, run the scoped tests (below) with `.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q` and quote the summary line in the commit body. **During a live night, run only offline tests** (no solver/GPU tests).
- **Two known failures predate this lane:** `tests/test_design_generated.py::test_failure_marker_*`. They fail on the pre-refactor code too. Note them in ISSUES; do not fix them in this lane.
- **Commit message:** conventional prefix, a body with what/why plus the evidence paths, then the attribution line from the session system prompt.

## Scoped test set (T)

```
tests/test_family_registry_and_directional_throat.py tests/test_directional_sculpt_throat_bank.py
tests/test_directional_sculpt_v2.py tests/test_directional_sculpt_v3.py tests/test_directional_sculpt_v3_fidelity.py
tests/test_directional_sculpt_relief.py tests/test_directional_sculpt_photo_throat.py tests/test_directional_sculpt_vneck.py
tests/test_directional_report.py tests/test_metrics_loading.py tests/test_metrics_reflection.py tests/test_throat_sculpt_geometry.py
tests/test_cd_backbone_digest_pin.py tests/test_cd_backbone_geometry.py tests/test_design_generators_grid_rows.py
tests/test_mesh_build_grid_rows.py tests/test_sculpted_rosse_generator.py tests/test_studies_registry_b1.py
tests/test_studies_production_versions.py tests/test_design_generated_recipe.py
```

## C0 — DONE 2026-11-29 01:52 by the planning session and pushed (owner-authorized): `6245bd82` (C0a), `bc70ecbe` (C0b), `8b04a443` (C0c). Kept for reference.

### C0a `feat(generators): family registry, rows_bb_v1 replay allow-list, directional_throat_v1 family`

```
hornlab_search/design/generators/family_registry.py
hornlab_search/design/generators/grid.py
hornlab_search/mesh/build.py
hornlab_search/design/generated.py
hornlab_search/design/generators/cd_backbone_rows_family.py
hornlab_search/design/generators/rows_bb_v1_replay_allowlist.json
hornlab_search/design/generators/_directional_sculpt_v2.py
hornlab_search/design/generators/_directional_sculpt_v3.py
hornlab_search/design/generators/_directional_throat_v1.py
hornlab_search/design/generators/directional_throat_family.py
hornlab_search/studies/builders.py
tools/geometry/rows_bb_replay_parity.py
docs/evidence/rows_bb_replay_2026-11-29/
tests/test_family_registry_and_directional_throat.py
```

- **Check first** that `git diff hornlab_search/design/generators/grid.py hornlab_search/mesh/build.py hornlab_search/design/generated.py hornlab_search/studies/builders.py` shows ONLY the registry swaps and the task registration. If any other hunk appears (another lane), STOP AND ASK.
- Body: owner decision "registry + replay allow-list"; parity 195/195; the two pre-existing failures.

### C0b `feat(directional-sculpt): lane tools, metrics report, CMA bridge, tests`

```
hornlab_search/metrics/directional_report.py
tools/analysis/directional_*.py
tools/analysis/field_trace_validation.py
tools/geometry/directional_*.py
tools/geometry/solve_directional_*.py
tools/night_queue/mirror_directional_screens.py
tests/test_directional_*.py
examples/typologies/directional_sculpt_v2_2026-11-28/
examples/typologies/directional_sculpt_v3_2026-11-28/
examples/typologies/directional_sculpt_throat_bank_2026-11-29/
examples/typologies/directional_throat_2026-11-29/
docs/queue/directional_sculpt_relief_screen_2026-11-28.yaml
docs/queue/directional_sculpt_vneck_screen_2026-11-28.yaml
```

### C0c `docs(directional-sculpt): RX research, program plan, runbook, card, evidence, skill, handoffs`

```
docs/research/typologies/rx_freestanding_2026-11-28/
docs/plan/DIRECTIONAL_SCULPT_PROGRAM_PLAN_2026-11-29.md
docs/plan/HF_SCREEN_10K_PROPOSAL_2026-11-28.md
docs/knowledge/typologies/directional_sculpt_rx.md
docs/knowledge/README.md
docs/INDEX.md
docs/CODE_MAP.md
.claude/skills/hornlab-directional-sculpt/
docs/handoffs/directional_sculpt_2026-11-29/
docs/evidence/directional_sculpt_v2_2026-11-28/
docs/evidence/directional_sculpt_v3_2026-11-28/
docs/evidence/directional_sculpt_relief_2026-11-28/
docs/evidence/directional_sculpt_vneck_2026-11-28/
docs/evidence/directional_sculpt_photo_screen_2026-11-28/   (minus videos/ and field_planes.npz)
docs/evidence/directional_sculpt_ledger/
docs/evidence/cd_backbone_geometry_check_2026-11-28/
docs/evidence/throat_sculpt_anatomy_2026-11-28/
docs/CONTINUITY.md
docs/ISSUES.md
```

- **INDEX / CODE_MAP / knowledge README:** stage only this lane's hunks (`git add -p`). They were clean at session start, so the whole file diff should be ours; verify that.
- **CONTINUITY entry:** the registered family, CMA campaign A started, wave-1 result (the V channel carries the 8.5 kHz node), the rows_bb_v1 restore, open owner decisions (10 kHz screen, 16 kHz tier).
- **ISSUES:**
  - the 2 pre-existing failures;
  - `rows_bb_v1` digest coupling (now handled by the allow-list; re-run the parity tool after grid.py edits);
  - the CMA production mesh has no 0.5× throat refinement (EPW 8 is used instead).

## Later checkpoints (one commit each, same rules, the T tests plus the WP's own tests)

| Id | When | Paths |
|---|---|---|
| C1 | After every completed wave or tranche gate | `docs/evidence/directional_sculpt_throat_bank_<date>_<wave>/` (new README + gate tables), the card's wave-log line, the ledger files, the runbook §1 state block, any new wave YAML in `examples/typologies/directional_sculpt_throat_bank_2026-11-29/`. Message: `docs(directional-sculpt): wave <k> gates — <one-line verdict>` |
| C2 | After each accepted sub-agent work package | Exactly the files listed in that WP's "Deliverables". Message per WP. |
| C3 | After BO preflight / study creation | Study package manifest paths (if any are repo-tracked), the runbook §13 status block and CONTINUITY. |
| C4 | End of each day | CONTINUITY/ISSUES day summary, runbook §1 refreshed. Push here only if `PUSH: allowed`. |
