# System integration status - 2026-12-14

> **Finished, kept as history.** State of one day. Status checked 2026-12-26: [register](README.md).

**Owner of this file and of Git in this pass:** parent integrator (this session). The plan
(`docs/plan/HORNFAB_INSTALLED_SYSTEM_READINESS_AND_GEOMETRY_2026-12-14.md`, "One parent takes
integration and Git") assigns staging and commits to the parent alone. This is a working status
tracker, not an architecture document.

## Git state

- Branch `task/rev55-sci-2026-12-11`; HEAD **`7d54d3c3`** (consumer workflow commit) on
  `5f4b05fa` (docs), `cf12ede2`, `934d4b70`, `349c74f2`, `afc6e975`.
- Between 17:01 and 17:05 another integrator session landed six unrelated commits
  (`c6e60863`, `6b34a07a`, `2209ee71`, `0f752a74`, `e174bb6e`, `7254b896`) while this session was
  verifying its candidate tree. `2209ee71` included discovery prerequisites
  (`horn_assets.py` `run_aliases`, `bass_reference.py` `rectangular_boxes`,
  `placement/preview.py`, `tests/system/test_rectangular_enclosure.py`, the
  `test_horn_assets.py` alias test, `tests/system/placement/test_preview.py`). Nothing was
  reverted; the discovery slice was committed after it by explicit path.
- From `afc6e975` onward only this session staged/committed. No other session has staged files
  now; the index was empty before each commit.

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
| `5f4b05fa` | clean-checkout evidence, this status, handback addendum | docs |
| `7d54d3c3` | saved user specs selectable in Discover and loadable in guided step 3; Discover rows link to guided setup; honest step-4 Preview/Screen boundary + Cases/Compare/Readiness links; `GET /api/hw/spec` | 85 Python tests + node lifecycle |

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

- **Installed system delivery (assignment 2).** Sole implementation owner: **Campaign S** (plan
  row "Installed D0/D1 and parent" and owner-priority dispatch). Independent verifier proved the
  driver-exit installed-cache collision (`speaker_identity`/`speaker_case_dir`/`_cache_is_current`/
  `verified_cache_request` omit the brief exit; temporary-fixture reproducer in
  `docs/evidence/system_integration_verification_2026-12-14/README.md` §D). S is actively
  rewriting `speaker_fitness.py`/`speaker_solve.py` with a physical-identity candidate that
  includes `driver_exit` (uncommitted, not in any run yet). No alternate-exit installed
  experiment until S's fix passes the §D reproducer and a regression test and is committed.
- **Independent B disposition on S3 attempt d** (`horn-verifier`, read-only, 2026-12-14):
  - **PASS** first run 31 rows = 28 solved + 3 angle-gate refusals; 28 solved = 17 installed
    cache hits + 11 fresh installed solves. Seed `7b8c0a55d1f3` `speaker_value` 3.2490 /
    `l_spk` 2.9251; best row 28 `2cb3cdb3e841` 3.0732 / 2.6908; row 18 `dd78be3866b6` `l_spk`
    2.6895.
  - **PASS** 28/28 replay cache hits directly compared (same solve seconds, fields, case dirs;
    0 re-solved; identity triple `(spk_smoke_10_speaker_v1, 1af7d82d93bf, 121201)` matches).
  - **NOT TESTED**: v1d kill/resume (attempt d had no snapshot/kill/resume; v1c's historical
    kill/resume is not transferable).
  - **GAPS**: `smoke_check.py`'s own replay proof covers only 11/28 (it records only first-run
    `speaker_cache == solved` rows); main/replay `lib_shas.hornlab_search` differ
    (`080be154` vs `0897394f`) so A's exact-runtime check is not met by those bytes; the checker
    does not bind `lib_shas`.
  - **Accounting nit (non-blocking)**: `speaker_invalid: 3` and `speaker_failed 3 of 11 attempts`
    (replay `3 of 0`) count the 3 `angle_gate_failed` refusals; checker row handling is fixed.
  - **BLOCKED/OPEN**: alternate-driver-exit separation; §D reproducer still fails on the
    committed code and must be re-run on S's candidate.
  - **Next authorized combined speaker segment**: the fixed-box **SPK-12H** lineage segment
    (seed `7b8c0a55d1f3`, 12-inch) through Campaign A, gated on A's exact-runtime check and B's
    scope signature; no launch was made here and no competing queue exists.
- **Operator workflow (assignment 3).** Guided `#/hw/new` (4 steps: horn → drivers → box/targets
  → Preview/Screen) now connects Discover rows to the same horn, loads saved user specs
  (`GET /api/hw/spec`, `Load into form`), and names the boundary: Preview and CPU Screen only;
  installed simulation is not exposed here, recorded installed cases/compare/readiness are
  read-only views. Optimize/Compare/Export remain the existing separate pages (screen launcher,
  `#/hw/compare`, case export endpoints). Not yet a single end-to-end page; cap stays 24.
- **Release (assignment 4).** Owner GUI (8765, PID 10592) still serves the old routes (404 on
  `/api/hw/fixed-preview` and `/api/hw/archive-discovery`). Restart is blocked on explicit owner
  authorization; post-restart route and full-journey verification is the next release gate.

## Next actions

1. Parent: commit the status/B-disposition docs update only (no code).
2. Campaign S: finish/land the exit-bound cache identity fix + regression test in
   `tests/test_rev6_speaker_fitness.py`; re-run the §D reproducer on the candidate; B verifies;
   A checks exact runtime and runs the next authorized SPK-12H segment. S/B also own the
   kill/resume and checker-coverage/accounting gaps named above.
3. Parent: ask owner for GUI restart authorization; on approval restart PID 10592 and verify the
   real routes and complete journey.
