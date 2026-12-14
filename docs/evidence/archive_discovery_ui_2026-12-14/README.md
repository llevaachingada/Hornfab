# Archive discovery - isolated read-only UI receipt (2026-12-14)

Receipt for the new `#/hw/discover` page: a deterministic cohort of saved horns, scored against the
committed screening spec, with the exact sources of every observation and every front row.

## Method

- Server: canonical checkout, isolated port **8799**, PID **23004**
  (`python -c "from hornlab_search.gui.server import main; ... ['--port','8799','--no-browser','--root','.']"`).
  The owner's server on 8765 was not touched.
- Browser: Edge (headless) through Playwright; **real HTTP, no route interception**.
- Route: `POST /api/hw/archive-discovery` with `{"n": 8, "spec": <committed spec>}`; the page was
  opened at `#/hw/discover`, the 8-horn cohort selected, and "Run discovery" clicked once per width.
- Every POST the page made was recorded; `#/api/jobs` was watched explicitly.

## Result (measured)

| width | observations | rendered report rows | discovery POSTs | `/api/jobs` POSTs | other writes | overflow | page errors |
|---|---|---|---|---|---|---|---|
| 390 | 8 | 623 | 1 | **0** | none | none | none |
| 768 | 8 | 623 | 1 | **0** | none | none | none |
| 1440 | 8 | 623 | 1 | **0** | none | none | none |

Server-side refusals measured on the earlier isolated process (status only): `n=25` → 400,
`n=0` → 400, missing spec → 400; the current public bounds are pinned by
`test_discovery_bounds_its_public_request_inputs`. The node lifecycle harness additionally covers
`n=12`/`n=24`, the error banner, and cancel discarding a late payload
(`tests/gui_hw_lifecycle.mjs`, `node` exit 0).

The captured response body also pins exact-source completeness: `sources` has exactly
`counts.observations` entries (8), all 7 distinct front observations resolve to a
`run`/`design`/`asset_id`, and the rendered front table names the first front row's
`run/design` rather than a bare digest. The request echo is `n=8`, `limit=8`, `batch_size=3`,
`budget_s=120`, `scan_limit=200` — i.e. the public bounds of the current API, not an unbounded
scan.

`summary.json` is the harness output verbatim (taken at the discovery-slice UI bytes
`hw_new.js` `a6cfc51e...`, 2026-12-14 14:33); `discover-*.png` are the full-page screenshots;
`live_check.cjs` is the exact script (its Playwright import path is machine-local).

## Contract this receipt pins

- **One bounded CPU call per run**: `portfolio.archive_discovery` selects the cohort with
  `select_cohort` (policy `archive_cohort_v1`: round-robin over `(family, brief)`, asset-id order,
  one occurrence per `design_hash`, no RNG), then calls `preview_archive` with the freestanding
  profile, `limit=8`, `batch_size=3`, the **remaining** share of one 120 s cooperative deadline,
  and a process-wide single-flight lock.
- **Bounded public inputs**: a discovery request accepts only `n` 1–24, `limit` 1–64, `batch_size`
  1–24, `budget_s` 5–900 and `scan_limit` 1–2000. Inventory selection is charged to the same
  deadline, so a large window cannot hide before the timer starts. The library keeps
  `select_cohort(scan_limit=None)` for explicit internal research.
- **Fail closed on a changed occurrence**: the observation digest selected during cohort
  discovery must equal the digest actually evaluated; a rewritten `response.npz`/run metadata, a
  selected row that became unreadable, or a collapsed duplicate aborts the request instead of
  reporting a different input set.
- **No dispatch and no writes**: the response is a compact report (cohort + group fronts + refusals
  + timings). Evidence payloads are never returned; no job, file, solver, GPU or stage call.
- **Exact sources**: every observation carries `run`/`design`/`asset_id`/`observation_digest`;
  every front row carries its `placement` (assembly hash) and observation digest; refusals are
  listed, never dropped.
- **Honest axes**: worst-plane dB², vertical spacing mm, F3 Hz, footprint mm² are screening numbers
  within one group key; the page repeats that in its notes.

## What it does not establish

- No acoustic result, ranking, preference or installed authorization. Nothing here is a buildable
  pose; support/excursion remain UNPROVEN.
- The cohort is a function of the current inventory window (newest 200 runs by default; a request
  may widen it only to 2000). `inventory_sha256` and `policy_sha256` are shown so a later run can
  tell whether it saw the same population.
- Cancellation is **client-side**: the page aborts its fetch and discards a late payload; the
  server completes its bounded CPU call. No job or write results from an aborted request.
- Saved user specs became selectable in the follow-up commit `7d54d3c3` (saved-spec selector,
  `GET /api/hw/spec`); this browser receipt predates that and used the committed example spec. The
  follow-up is covered by node lifecycle and clean-tree HTTP checks and needs the post-restart
  live browser check.
- No live restart of the owner's GUI. Activation is a restart of PID 10592 (owner decision).
