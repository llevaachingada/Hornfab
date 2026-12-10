# Explorer live index (WP2), 2026-12-08

Derived SQLite index over every stored design folder under `runs/`. Read-only on sources; the only
writes are `runs/explorer/live.db`, `live.lock` and the existing `runs/explorer` snapshot files
when `seal` runs. Nothing here is a solver, mesher or objective change.

## What was measured

Machine: the owner's workstation, while the `audit_library_2026-12-08` GPU queue was running
(other processes competing). CPU-only; no GPU solve started for this work.

| Measurement | Value | Command |
|---|---|---|
| First full sweep, 1,545 tiers / 65,955 folders | **381 s** (per-folder parse + upsert) | `python -m hornlab_search.explorer live --once` |
| State totals after that sweep | 33,862 scorable, 15,966 band_short, 7,470 duplicate, 8,447 refused/failed, 210 pending, 0 no_metrics | `... live --status` |
| Materialise a query view from the database | **5.1-7.9 s** for 65,955 observations | `live.snapshot(root)` |
| Owner query (`w_max=500 sort=home_fit_deg one_per=kind`) | 3.1 s live vs 2.4-3.3 s published snapshot | `.live-dev/compare.py` (dev script, not committed) |
| Same query under three concurrent workers + the GPU night | 8.2-8.4 s live (load-dependent, same code path) | served from `generation=live-18` via the GUI on port 8831 |
| Live observations vs published generation | 65,955 live vs 65,891 published | same run |
| Key coverage against the published generation | **0 missing, 64 new** | `.live-dev/coverage.py` |
| Routine folder sweep (1,547 tiers, 209 pending folders re-checked) | **12.5 s** (discover 2.4, tiers 6.3, fold+digest 2.6) | `.live-dev/sweeps.py` |
| Active sweep (211 tiers touched in 30 min) | **2.9 s** | same |

The 64 extra rows are the `di7_first_pairs` / DI solves that finished after the published generation
was built, which is the point of the index. Every key in the published generation is present in the
live index, so switching the page to live rows cannot hide a horn.

Sweep cost was measured three times and two real defects were found by profiling rather than guessed
at: PyYAML was parsing all 1,547 tier configs before the reuse check (270 s of a 300 s sweep), and a
leftover unconditional design listing plus a full `studies.sqlite3` glob ran on every cheap sweep
(326-560 s). After the fixes the same sweep is 12.5 s; the numbers above are after the fixes.


The 64 extra rows are solves that finished after the published generation was built, which is the
point of the index.

## States, with reasons

Every folder is in exactly one state; the counts sum to the folder total (65,955). The reason
strings come from the recorder, not from a new judgement:

- `refused` — `status.json ok=false` whose error starts with `invalid_geometry`, `invalid_envelope`,
  `mesh_too_large`, `invalid_params`, `refused` or `cheap_refusal` (e.g. "beak setback folds the lip
  back", "outside the brief envelope (height 481 > 480.0 mm)", "exceeds the dof cap 3000").
- `failed` — `status.json ok=false` for a solve/worker failure (`solve_failed`, `exception`), or a
  `search.ndjson` failure with no status file.
- `pending` — no `metrics.json` while the tier's `run.json` says running/queued; re-checked every
  sweep. 210 folders at the time of measurement (the queue was live).
- `no_metrics` — no `metrics.json` and no recorded failure.
- `band_short` — stored grid has no bin at or below 900 Hz or none at or above 7.5 kHz, so it cannot
  answer the 700 Hz-8 kHz goal. Mirrors `query.Snapshot._home_goal`'s coverage test exactly.
- `duplicate` — same `physical_solve_id` **and** identical stored curves as a lexicographically
  earlier key, exactly as `build.py` folds them. Same id with different curves stays separate and
  every member is flagged `response_conflict` (shown, never resolved by picking one).
- `scorable` — everything the goal band needs is present.

Note: the Dec 8 audit's table said "no metrics stored 8,640" and "solve failed or refused 4". This
index splits that 8,640 into provenance-rich buckets (mostly `refused`, with the recorder's own
message) plus live `pending`; it does not change any stored data. The audit table was a coarser
bucketing, not a different library.

## Tests

`tests/test_explorer_live.py` (8 tests) covers: state partition and reasons, pending→scorable
transition, duplicate folding and response-conflict flagging, one-writer OS lock with concurrent
readers, **twenty simulated kills at different batch points all rebuilding to exactly the clean
content**, revision stability and new-since counts, brief identity from `config.yaml` (R8), and a
query served from the live state that ranks a constant beam above a wandering one.

## Not measured

- The per-sweep costs at the "active" (10 s) level while a solve is writing; the plan's
  `04_live_cost.py` measured the components, this build only exercises them together.- Whether the in-GUI status strip and accounting table render correctly at 390 px (the card
  visuals are a separate work package).
- Sealing: implemented as the proven `build.build()` plus a recorded revision, not yet exercised
  while a DI experiment runs.
