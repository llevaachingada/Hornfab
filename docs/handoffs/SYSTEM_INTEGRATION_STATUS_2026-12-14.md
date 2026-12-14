# System integration status - 2026-12-14

**Owner of this file and of Git in this pass:** parent integrator (this session). The plan
(`docs/plan/HORNFAB_INSTALLED_SYSTEM_READINESS_AND_GEOMETRY_2026-12-14.md`, "One parent takes
integration and Git") assigns staging and commits to the parent alone; no other lane stages or
commits here. This is a working status tracker, not an architecture document.

## Writers (counted before allocating work)

| lane | state | files |
|---|---|---|
| parent integrator (this session) | active, writing commits | discovery/preview slices below |
| Campaign S (installed cache) | no live edits since 08:05; **sole installed-system implementation owner** | `search/speaker_fitness.py` (dirty), `tests/test_rev6_speaker_fitness.py` (dirty) |
| Claude / driver exit + 12.7k | no live edits since 12:37; hunks await review | `types.py`, `config.py`, `search/home_fitness.py`, `search/evaluate.py`, exit-study YAMLs, queue nested-lookup hunks |
| placement / surface predicates | no live edits since 08:03; left uncommitted (not required by discovery) | `system/placement/preview.py`, `system/fixed_preview.py`, `tests/system/placement/test_preview.py` |
| Installed science D0/D1 | no live edits since 08:52; not touched | `system/calibration.py`, `system/crossover_study.py` + tests |

Active repository writers this pass: **1** (parent). Two of the three slots are free; no new writer
was allocated. No GPU lock present; no queue launched.

## Discovery integration slices (parent)

Ordered commits (see `git log` after each); every slice is staged by explicit path so unrelated
concurrent edits stay in the working tree.

| # | slice | files | gate |
|---|---|---|---|
| 1 | inventory run aliases (HEAD `data_hw_new.py` calls `run_aliases`) | `system/horn_assets.py`, `tests/system/test_horn_assets.py` | `test_horn_assets`, `test_gui_hw_new` |
| 2 | rectangular enclosure boxes + port model (HEAD `fixed_preview` calls `rectangular_boxes`) | `system/bass_reference.py`, `tests/system/test_rectangular_enclosure.py` | `test_rectangular_enclosure`, `test_bass_reference` |
| 3 | archive cohort + discovery API (includes refusal-vs-drift fix) | `system/portfolio.py`, `tests/system/test_portfolio.py` | `test_portfolio` (19) |
| 4 | fixed-horn preview routes/page + archive discovery page | `gui/server.py`, `gui/static/app.js`, `gui/static/hw_new.js`, `tests/gui_hw_lifecycle.mjs` | `test_gui_hw_new`, `test_gui_hw_lifecycle`, node lifecycle |
| 5 | Pareto oracle, pilot runner, receipts, spec bytes | `tests/system/test_fixed_preview.py`, `tools/system/archive_pilot_2026_12_14.py`, `examples/systems/two_way_80x50_700_research.yaml`, `docs/evidence/archive_pilot_2026-12-14/` | `test_fixed_preview` |
| 6 | isolated UI receipts | `docs/evidence/fixed_preview_ui_2026-12-14/`, `archive_discovery_ui_2026-12-14/`, `fixed_preview_controls_2026-12-14/`, `freestanding_archive_pilot_2026-12-14/`, `docs/evidence/discovery_integration_2026-12-14/` | docs only |
| 7 | handback + this status | `docs/handoffs/SYSTEM_DISCOVERY_HANDBACK_2026-12-14.md`, this file | docs only |

**Not in these commits** (owned by other slices, left intact): `search/speaker_fitness.py`,
`config.py`, `types.py`, `search/home_fitness.py`, `search/evaluate.py`, exit-study and K2 YAMLs,
`queue/rev6_installed.py`, `library_leaders.py`, `system/alignment_study.py`,
`system/calibration.py`, `system/crossover_study.py`, `system/placement/preview.py`,
`system/fixed_preview.py`, `tests/system/placement/test_preview.py`, shared index docs.

## Clean-checkout verification (HEAD + committed slices)

`git archive HEAD` into a temp tree (after commit 5), production `.venv`, real-run fixture
`runs/20261211T014352Z-screen-2709d2` copied from the canonical checkout; the committed root
`conftest.py` installs the hash-locked `tests/fixtures/runs_minimal/` bundle on collection.

- pytest focused set: **173 passed, 3 skipped** (skips are machine-local recorded cases).
- route checks on an isolated server (port 8798):
  - `GET /api/hw/assets` 200, 17 assets with `runs` aliases;
  - `POST /api/hw/fixed-asset` 200 exact row;
  - `POST /api/hw/fixed-preview` 200, 19 drivers;
  - `POST /api/hw/archive-discovery` cohort default 200 with a real refusal
    (`verify-1f727a` has no stored mesh) reported as `counts.refused = 1`;
  - same route with only the real run in `runs/`: 200, 1 observation, 3 groups, 378 pairs,
    93 front rows, 31 assemblies, exact source mapped.

## Gates / current disposition

- Production matrix (retained log): 8,224 passed, 36 skipped, 60 failed, 4 errors; 62 capability
  (Bayesian lane 148/148), 1 cohort-count, 1 live-lock collision.
- Archive receipts: N=12 exact replay (`96fa5cbf...`), N=24 equivalent fronts under one accepted
  observation-digest drift.
- Discovery GUI live check passed at final slice bytes (isolated server; no job POSTs).
- Owner GUI (8765, PID 10592) not restarted; activation needs owner authorization.

## Next actions

1. Assignment 2: S owns installed driver-exit cache identity fix; no alternate-exit installed
   experiment until the verifier reproducer is fixed and tested. S3 smoke `rev6_s3_smoke_2026-12-14d`
   checker PASS (28 installed rows, 11 fresh solves, 28 replay hits); independent B disposition
   requested; next combined speaker segment stays with A/B (no competing queue).
2. Assignment 3: extend the guided Horn + Woofer flow (Preview / Simulate installed / Optimize /
   Compare / Save-Reopen / Export) on recorded results and fixtures; cap stays 24; no new solver.
3. Assignment 4: owner authorization for live GUI restart, then route + full-journey verification
   against PID 10592 replacement.
