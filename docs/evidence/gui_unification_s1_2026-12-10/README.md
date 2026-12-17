# HornFab GUI unification — Stage 1 receipt (Trustworthy Studies)

Status: **IMPLEMENTED, uncommitted, awaiting parent integration and owner acceptance.**
Date: 2026-12-10 EST / 2026-12-11 UTC.
Baseline: `be6b5eb4`, branch `task/closeout-scorer-queue-2026-12-10`, dirty concurrent work.
Scope: Stage 1 only. No optimizer maths, score identity, package/DB schema, queue, lock or GPU
change. No commit, push, merge or GUI restart was performed by this pass.

## 1. Independent reproduction (read-only)

All numbers below were reproduced from the current tree with direct `sqlite3` `mode=ro` reads and
`PRAGMA query_only=on`; no `StudyService`, `StudyIndex._service`, job bridge or reconcile path was
used for the census.

| Finding | Reproduced result | Evidence |
|---|---|---|
| List truncation | **56 discovered roots, 59 study rows, 50 returned, 9 omitted** (15.3%). Primary `runs/studies` empty at census time. | `scratch`-free census script run 2026-12-10 23:43 ET; omitted IDs below. |
| Omitted rows | `night31_2026-11-17/{t_klame_turbo100,t_klame_turbo_cpu,t_trit_scalar100,turbo_trit80,turbo_trit80_rc2}`, `v11_bo_day_planning/{fold_metric_service_05q6fqg4,fold_metric_service_2x45dvv7,fold_metric_service_thl19c64,metric_canary_rehearsal}/registry` | Census output. |
| Duplicate study identity | `e62d9f3b1b264b0589d2b2ce6cc4ba60` exists in `runs/v11_bo_day_planning/fold_metric_service_2x45dvv7/registry` and `.../metric_canary_rehearsal/registry`. A second duplicate pair exists: `ae98a68d35ea4626acbb00072abcc5f2` in `runs/metric_bo_canary_2026-11-23/registry_v3` and `registry_v3_diagcopy`. | Census output; `StudyIndex.resolve` already raises `Conflict` without a root. |
| Stale recorded running | Three `packages` rows are `status='running', active=1`; their `workers/<package>/process.json` PIDs are **36932, 22416, 15952**, and all three PIDs are absent. Worker records were written 2026-11-16/18. | `home18_a_2026-11-16/turbo_ath14_s83001`, `night31_2026-11-17/t_ath14_scalar100`, `night31_2026-11-17/t_ath14_turbo100`. |
| Detail has no status | `StudyService.get_study` returns only `id,parent_id,revision,event_seq,spec,spec_hash`; `studies.js` defaulted absent status to `draft`; `study_results.js` polled only when `state.study.status` was `running/queued`, so it never polled the real API shape. | Source inspection + the new JS harness uses the real shape. |
| GET-side effects | `StudyService.__init__` → `StudyStore` creates `artifacts/`, opens WAL and migrates; `/api/status` previously built a service per queue step; `GET /api/studies/{id}/jobs` and phase panels call `_study_cpu_bridge(reconcile=primary)` which can mark CPU jobs `unknown`. | Source inspection; new monitor paths avoid all of these. |

## 2. Stage 1 implementation

New backend module `hornlab_search/gui/study_monitor.py` (read-only):

- Discovery reuses the existing `StudyIndex` root list (cached, TTL, explicit `?refresh=1`) but **never**
  constructs a `StudyService`. Each registry is opened with `sqlite3` `mode=ro` + `query_only=on`.
- Per-root bounded SQL projections: studies/revisions, packages, attempt aggregates, best
  `canonical_replay.j` per package/kind, observation counts, latest decision, launches and artifact
  kinds. No per-row observation request and no full artifact/geometry load.
- State is derived from recorded evidence only: package active/status, launch status, worker
  `process.json` PID probe, terminal stop reason. `active=1` alone is never "executing"; a missing
  PID is `stale_running`; a PID-only live worker is `executing` **with `identity="pid_only"`** and no
  creation identity claim.
- Counters are explicit: attempts, calls by kind, cheap refusals, solver/infrastructure failures,
  unknown/reserved, unique physical observations, best screen/verify J with objective version and
  metric id. No ETA, no invented budget, no cross-study ranking.
- No timestamps are invented: `registry_mtime_utc` and `worker_record_mtime_utc` are labelled;
  `last_activity_utc`/`completed_utc` stay `null` with `last_activity_source="unknown"` because the
  current schema records no event timestamps.
- Pagination: `limit` 1..200, offset `cursor`, `next_cursor`, `total`, `snapshot` hash, per-root
  `read_ok/error/schema_version/study_count`, `partial` and `coverage`. Rows are ordered active
  evidence first, then stable `(root_label, id)`.
- A root read failure is reported and does not hide other roots.

Server (`hornlab_search/gui/server.py`):

- New read-only routes `GET /api/studies/monitor` and `GET /api/studies/{id}/monitor?root=`.
  The legacy `GET /api/studies` 1..50 contract is unchanged, and the legacy `GET /api/studies/{id}`
  record is unchanged.
- `/api/status` queue-step annotation now reads the named registry through the monitor instead of
  constructing `StudyService`; it adds `study_root` and only attaches `study_id` when the registry
  has exactly one study. A multi-study registry gets `study_link_note` instead of a newest-row guess.

Frontend:

- `studies.js`: the Studies list is now a Runs-style table (name/root, task/optimizer, phase/status,
  calls/planned, best screen/verify J, worker, last activity, Results link), with freshness/snapshot,
  total/coverage, root errors, state/root/search filters, manual refresh, 10 s single-flight metadata
  polling, bounded backoff, visibility pause, preserved scroll/filters, new-record notice and
  root-qualified links. The old per-row observation N+1 load is removed; counts come from the
  monitor projection. The legacy draft form is retained but labelled, with Launch/Explorer links.
  A 404/405 from an older Python server falls back to the legacy list with an explicit notice.
- `study_results.js` and `studies.js` detail: metadata polls use `getStudyMonitor` (falling back to
  `getStudy` on 404/405), show worker/package freshness and a stale-worker/terminal notice, and only
  refresh the heavy tab on a status/revision change. A recorded `stale_running` study does **not**
  drive observation re-fetches. Best screen/verify J falls back to the registry attempt journal when
  no results artifact exists, labelled as such.
- `app.js`: monitor API adapters; Runs page side call uses the monitor and root-qualified study links.

No new database, dependency, schema, optimizer, score or launch action was added. No optimizer
mathematics changed.

## 3. Acceptance gates

| Gate | Result | Evidence |
|---|---|---|
| >50 studies across >56 roots, primary empty/non-empty | **PASS** | Real 59/56 and synthetic 60/3; `tests/test_gui_study_monitor.py`. |
| Recent/active rows not hidden by truncation | **PASS** | All pages union 59/59; active-first ordering; screenshot. |
| Root read error does not hide other rows | **PASS** | Corrupt-registry fixture; `partial=true`, other 60 rows returned. |
| Duplicate same ID, distinct status and route | **PASS** | Two roots returned; detail without root raises `Conflict`; root-qualified links. |
| Stale/reused/missing/live PID | **PASS** for stale/missing/live (injected probe). Denied PID remains `unconfirmed` by the shared probe (not separately simulated). | `test_worker_truth_is_never_inferred_from_the_active_bit`. |
| Terminal reasons distinct | **PASS** | `pool_exhausted` fixture; raw reason preserved; no success inference. |
| No exact queue link | **PASS** | Multi-study registry: no `study_id`, explicit `study_link_note`; single-study registry: exact ID + root. |
| Draft → queued → running → complete without reload | **PARTIAL** | Metadata poll and stale→terminal repaint are exercised in `gui_study_monitor_lifecycle.mjs`; a real live study transition was not run (campaign safety). |
| Filter/selection while data arrives | **PASS** | List filter preserved across refresh; existing selection-memory tests pass. |
| Slow response, route away, late response | **PASS** | Existing slow-panel/generation tests plus single-flight monitor. |
| Error/backoff | **PARTIAL** | Code path implemented (exponential backoff, last-good snapshot); no deterministic timer assertion. |
| Revision unchanged vs new data | **PASS** | Detail returns revision/event_seq/snapshot; poll compares before redraw. |
| Absent/zero/unknown counts | **PASS** | Draft 0 calls, missing worker, null best J shown as unknown/—. |
| No DB/artifact/job mutation for new monitor GETs | **PASS (fixture)** | Byte/dir digest equality in rollback-journal fixture. Real WAL reads use `mode=ro`; SQLite may refresh `-shm`/`-wal` sidecars (reader mechanics); DB/artifact bytes are not written and no job bridge/reconcile runs. |
| 59/59 real rows visible via pages | **PASS** | 50 + 9; screenshot `after_studies_desktop_light.png`. |
| No false live state for the old three | **PASS** | All three show `worker missing`, `not_found`, PID, "recorded running; worker PID … not found"; detail notice. |
| Real user can open a study and monitor from the existing page | **PASS** | `after_study_results_stale_worker.png`. |
| Warm list P95 ≤ 1 s, payload ≤ 128 KiB, no >10% status regression | **PASS** | Warm monitor page P95 **270.5 ms** (10 samples, 81,299 B); detail 13.2 ms / 3,596 B. `/api/status` p95 760 ms vs 712 ms legacy (+6.8%). `/api/runs` p95 4,110 ms vs 4,650 ms legacy. |

## 4. Tests run

Interpreter: `C:/Users/hunte/Hrns/hornlab-search/.venv/Scripts/python.exe`.
Environment: `OMP/OPENBLAS/MKL/NUMEXPR/VECLIB_MAXIMUM_THREADS=1`, `HORNLAB_GPU_LOCK=refuse`,
`-p no:cacheprovider`. No GPU, mesh, native or live-index work.

| Command | Result |
|---|---|
| `pytest tests/test_gui_study_monitor.py tests/test_gui_study_monitor_http.py tests/test_gui_study_monitor_lifecycle.py tests/test_gui_studies_module.py tests/test_gui_bo_module.py tests/test_gui_study_index.py tests/test_gui_studies_api.py tests/test_gui_study_results_lifecycle.py tests/test_gui_study_lifecycle.py -q` | **19 passed** |
| `pytest tests/test_gui_studies_qa_fixes.py tests/test_gui_study_queue.py tests/test_gui_study_adapters.py tests/test_gui_study_solves_view.py tests/test_gui_server_warm.py tests/test_gui_run_identity.py tests/test_gui_shell_ux.py tests/test_gui_bo_views.py tests/test_gui_score_breakdown.py tests/test_gui_chart_standards.py tests/test_gui_favorites.py tests/test_gui_verify_contract.py -q` | **84 passed** |
| `pytest tests/test_gui_study_designs_resolver.py -q` | **19 passed** |
| `pytest tests/test_study_gui_production.py -q` | **9 passed** |
| `pytest tests/test_study_gui_metric.py -q` | **11 failed, capability gap**: `ModuleNotFoundError: No module named 'gpytorch'` in the production `.venv`. These are the documented reduced-capability BO lane, not new failures from this change. `bayes-venv` was not used without approval. |
| `node tests/gui_study_results_lifecycle.mjs` | `study results lifecycle ok` |
| `node tests/gui_study_lifecycle.mjs hornlab_search/gui/static/studies.js hornlab_search/gui/static/app.js` | `study lifecycle ok` |
| `node tests/gui_study_monitor_lifecycle.mjs` | `study monitor lifecycle ok` |

New tests:

- `tests/test_gui_study_monitor.py` — census/pagination, worker truth, duplicate roots, root errors,
  byte/dir no-mutation, API routes and queue annotation.
- `tests/test_gui_study_monitor_http.py` — real private loopback HTTP, payload bound, legacy list
  contract, no fixture mutation.
- `tests/test_gui_study_monitor_lifecycle.py` + `tests/gui_study_monitor_lifecycle.mjs` — paginated
  monitor list, root links, filter preservation, manual refresh, metadata poll, stale-worker no
  observation re-fetch, terminal repaint.

## 5. Screenshots

| File | What it shows |
|---|---|
| `shots/before_studies_desktop.png` | True pre-change bundle (`git show HEAD` static files, live API on 8765): flat list, every row "draft", 50 rows, no status/freshness/refresh. |
| `shots/after_studies_desktop_light.png` | New table: 59/59 across 56 registries, snapshot time, filters, status/calls/best J/worker/activity, root-qualified links. |
| `shots/after_studies_desktop_dark.png` | Same at 1600×1000, dark theme. |
| `shots/after_studies_mobile_light.png` | 390×844 card layout; no page-level horizontal overflow. |
| `shots/after_study_results_stale_worker.png` | Existing Results route for the stale `t_ath14_turbo100`: "recorded running / worker not found", PID 15952, package id, registry snapshot, 30/100 screen calls, 29/31 unique physical. |
| `shots/live_server_new_static_fallback.png` | Compatibility proof: new static served by the still-running old Python process falls back to the legacy 50-row list with an explicit notice instead of blanking. |

Screenshots were captured at 1440×900 (before) and 1600×1000 (after desktop) / 390×844 (mobile)
with Edge headless against a private loopback server on port 8799 (new Python) or an 8798 static
copy (before). The live 8765 server was never restarted or killed.

## 6. Side-effect and safety accounting

- New monitor routes never call `StudyService`, `StudyIndex._service`, `_study_cpu_bridge`,
  `reconcile_production`, `production.reconcile_production` or any launcher.
- Fixture no-mutation test switches registries to rollback-journal mode and asserts identical
  file set + SHA-256 for every DB/artifact and no new directories.
- Real WAL registries are opened `mode=ro`/`query_only=on`; SQLite may create/refresh `-shm`/`-wal`
  sidecars. No `studies.sqlite3` or `artifacts/` byte is written. This is the documented "account for
  WAL reader mechanics" caveat.
- The live GPU campaign, `.gpu.lock`, `.cpu.lane.lock`, queue files and run artifacts were not
  touched. The running GUI process (PID 26996) and explorer live server were not restarted.
- Concurrent dirty files (e.g. `explorer/live.py`, `bo/metric_identity.py`, closeout docs) were not
  edited; this pass owns only the GUI monitor files and new tests.

## 7. Known limitations / open issues

1. **Restart required for live monitor**: the running GUI on 8765 still serves the old Python API.
   The new static bundle falls back to the legacy 50-row list with a notice; the owner/parent must
   restart the GUI (never done by this pass) to get `/api/studies/monitor`. The static assets are
   already updated on disk, so the fallback is intentional and tested.
2. `last_activity_utc` and `completed_utc` are unknown by schema; only labelled mtimes are shown.
   Do not present them as activity.
3. PID-only liveness: no creation identity is recorded by `ProductionJournal.claim`, so a live PID is
   reported as unconfirmed identity, never as proof of the exact worker.
4. `denied` PID is folded into the shared `_pid_alive` result (exists/not ours); not separately
   simulated. It is never reported terminal.
5. Real draft→queued→running→complete was not exercised on a live study because the campaign is
   active; the metadata transition logic is fixture-tested.
6. Legacy phase/`jobs` GETs still use the existing mutation-capable CPU bridge/reconcile. This pass
   did not remove that authority; the new monitor routes avoid it. Document remaining legacy
   behavior; do not claim every GET is pure.
7. Root discovery remains the depth-limited `StudyIndex` cache (10 s TTL). A registry outside the
   depth/skip rules is not discovered; explicit `study_roots` still works.
8. The 11 `test_study_gui_metric.py` failures are the documented `.venv` no-BoTorch capability lane;
   run them in the sanctioned `bayes-venv` only with approval.

## 8. Rollback

Revert (or exclude from integration) these changed files and delete the new monitor/test/docs files:

- Modified: `hornlab_search/gui/server.py`, `hornlab_search/gui/study_index.py`,
  `hornlab_search/gui/static/app.js`, `studies.js`, `study_results.js`, `app.css`.
- New: `hornlab_search/gui/study_monitor.py`, `tests/test_gui_study_monitor*.py`,
  `tests/gui_study_monitor_lifecycle.mjs`, this evidence directory.
- No database, artifact, run, lock or queue rollback is needed; the monitor is read-only and the
  legacy routes are unchanged. After rollback the live server keeps serving the old static/API
  bundle.

## 9. Stage 2 assessment

Stage 2 remains **worthwhile but not automatic**. The monitor supplies the missing canonical
identity/state foundation: root-qualified study keys, package/worker lifecycle, recorded J and
freshness without mutating registries. That makes a single Runs row per proven package feasible
without a new DB. However, the closeout deferral and live campaign still apply; Stage 2 should start
only after the owner accepts this Stage 1 receipt and the parent confirms the queue/runtime lane is
safe. The highest-value Stage 2 slice is the existing BO mirror + package identity join (S2.1), not a
page rewrite. Do not start Stage 2 in this pass.
