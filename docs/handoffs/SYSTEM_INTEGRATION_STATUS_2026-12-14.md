# System integration status - 2026-12-14

**Owner of this file and of Git in this pass:** parent integrator (this session). The plan
(`docs/plan/HORNFAB_INSTALLED_SYSTEM_READINESS_AND_GEOMETRY_2026-12-14.md`, "One parent takes
integration and Git") assigns staging and commits to the parent alone. This is a working status
tracker, not an architecture document.

## Git state

- Branch `task/rev55-sci-2026-12-11`; HEAD **`cf12ede2`** (discovery docs/evidence commit on top of
  `934d4b70`, `349c74f2`, `afc6e975`).
- Between 17:01 and 17:05 another integrator session landed six unrelated commits
  (`c6e60863`, `6b34a07a`, `2209ee71`, `0f752a74`, `e174bb6e`, `7254b896`) while this session was
  verifying its candidate tree. `2209ee71` included discovery prerequisites
  (`horn_assets.py` `run_aliases`, `bass_reference.py` `rectangular_boxes`,
  `placement/preview.py`, `tests/system/test_rectangular_enclosure.py`, the
  `test_horn_assets.py` alias test, `tests/system/placement/test_preview.py`). Nothing was
  reverted; the discovery slice was committed after it by explicit path.
- From `afc6e975` onward only this session staged/committed. No other session has staged files
  now; the index was empty before each discovery commit.

## Writers (counted before allocating work)

| lane | state | files |
|---|---|---|
| parent integrator (this session) | active; Git owner | discovery commits + docs above |
| Campaign S (installed cache/path) | **active since 17:04**; sole installed-system implementation owner | `search/speaker_fitness.py` (modified 17:09), `system/speaker_solve.py` (17:04), `tests/test_rev6_speaker_solve.py`, untracked `system/installed_session.py`, `system/support_gate.py` |
| Claude / driver exit + 12.7k | idle since 12:37; hunks await review | `types.py`, `config.py`, `search/home_fitness.py`, `search/evaluate.py`, `tests/test_driver_exit_cache_identity.py`, `tests/test_home_fitness_12k7.py` |
| placement surface predicates | idle; `placement/preview.py` + test already in `2209ee71`; `fixed_preview.py` dirty not required by discovery | `system/fixed_preview.py` |
| Installed science D0/D1 | idle; committed in `2209ee71` | `system/calibration.py`, `system/crossover_study.py` |

Active repository writers this pass: **2** (parent + Campaign S); one of three slots free. No GPU
lock is held; no queue was launched by this session.

## Discovery integration (parent)

| commit | scope | gate |
|---|---|---|
| prerequisite `2209ee71` | `run_aliases` + `rectangular_boxes` + placement predicates (another integrator's mixed batch) | clean checkout below |
| `afc6e975` | `portfolio.py` cohort/discovery API, bounds, shared deadline, refusal-vs-drift fix; `test_portfolio.py` | 19 tests |
| `349c74f2` | `server.py` fixed-preview + archive routes, `app.js` route, `hw_new.js` views, `gui_hw_lifecycle.mjs` | Python + node lifecycle |
| `934d4b70` | oracle test in `test_fixed_preview.py`, pilot runner, pinned receipts, spec comment bytes | `test_fixed_preview` |
| `cf12ede2` | fixed-preview + archive-discovery isolated UI receipts | live isolated server (earlier) |
| pending docs | `docs/evidence/discovery_integration_2026-12-14/`, this status, handback addendum | clean-tree evidence |

**Clean-checkout verification at `cf12ede2`** (`git archive HEAD` + real-run fixture
`runs/20261211T014352Z-screen-2709d2`): focused 13-module gate **188 passed, 3 skipped**; node
lifecycle exit 0; isolated routes: `GET /api/hw/assets` 200 (17 assets), `POST /api/hw/fixed-asset`
200, `POST /api/hw/fixed-preview` 200 (19 drivers), `POST /api/hw/archive-discovery` cohort 200 with
an honest refusal on the mesh-less fixture run and 200 (1 observation / 3 groups / 378 pairs /
93 front rows / 31 assemblies / exact source) with only the real run. Details:
`docs/evidence/discovery_integration_2026-12-14/README.md`.

**Outstanding limitations:** observation digests include the resolved absolute run path, so the
archive receipts replay identically only from the canonical checkout path; explicit-observation
discovery returns digest prefixes, not source names; saved user specs are not selectable on
Discover; owner GUI not restarted.

## Other assignments

- **Installed system delivery (assignment 2).** Sole implementation owner: Campaign S (plan row
  "Installed D0/D1 and parent" and owner-priority dispatch). Independent verifier proved the
  driver-exit installed-cache collision (`speaker_identity`/`speaker_case_dir`/`_cache_is_current`/
  `verified_cache_request` omit the brief exit; temporary-fixture reproducer in
  `docs/evidence/system_integration_verification_2026-12-14/README.md` §D). No alternate-exit
  installed experiment until S's fix is landed and tested. S3 smoke attempt d
  (`runs/nights/rev6_s3_smoke_2026-12-14d_runner_stdout.log`): `SMOKE CHECK: PASS`, checker exit 0,
  28 solved installed rows, 3 gate refusals, 11 fresh solves + 28 replay hits on the replay run.
  Independent B disposition requested; next combined speaker segment stays with A/B; no competing
  queue created here.
- **Operator workflow (assignment 3).** Current GUI supports fixed-horn preview, Discover and the
  screen launcher; the owner-priority coherent Preview / Simulate installed / Optimize / Compare /
  Save-reopen / Export flow on recorded data is **not yet connected**. Cap stays 24; no second
  solver or optimizer.
- **Release (assignment 4).** Owner GUI (8765, PID 10592) still serves the old routes (404 on
  `/api/hw/fixed-preview` and `/api/hw/archive-discovery`). Restart is blocked on explicit owner
  authorization; post-restart route and full-journey verification is the next release gate.

## Next actions

1. Parent: commit this status/evidence docs update only (no code).
2. Campaign S: land exit-bound cache identity fix + regression test in
   `tests/test_rev6_speaker_fitness.py`; B verifies; A runs the next authorized combined segment.
3. Parent/UI owner: connect the guided workflow on recorded results/fixtures (no new solver, mock
   vs installed clearly separated); ask owner for GUI restart authorization.
