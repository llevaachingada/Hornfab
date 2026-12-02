# Horn Explorer — ADR and WP0/WP1 delivery (2026-12-01)

**Status:** WP0 decided, WP1 vertical slice shipped (CPU-only, uncommitted). Mandate:
`HornFab_Horn_Explorer_Opus_Handoff_Cost_Aware_v3.md` (owner download). Preflight packet:
`scratch/2026-12-01_horn_explorer_preflight/` and [preflight README](../evidence/horn_explorer_preflight_2026-12-02/README.md).
Baseline: HEAD `cebf605`, branch `hornfab-all-2026-11-18`, ~340 dirty paths owned by other lanes.

## 1. Decision

A **derived, immutable, rebuildable snapshot + in-memory exhaustive query**, inside the existing GUI.

* `hornlab_search/explorer/build.py` reads the V11 common evidence ledger
  (`runs/ledgers/v11_common_2026-11-30/ledger.jsonl`, already CPU-replayed by
  `tools/analysis/v11_evidence_ledger.py`) plus each observation's own `metrics.json`, and publishes
  `runs/explorer/snapshot-<generation>.json.gz` atomically (temp file → `os.replace` → `CURRENT`
  pointer; `build.lock` O_EXCL single writer). Sources are only read. Build: 13 s for 10,883
  observations (the ledger replay itself took 1,804 s and is **not** repeated).
* `hornlab_search/explorer/query.py`: one normalised, validated query (unknown fields, NaN/Inf,
  inverted bounds, out-of-range values → HTTP 400, never coerced); three-valued hard filters with a
  separate `unknown` bucket; coverage corridor on the stored grid only; exhaustive sort with a stable
  artifact-path tiebreak; 2-axis Pareto skyline computed after filtering; filter funnel and per-reason
  counts; pagination over a pinned generation.
* GUI: `#/explorer?<query>` (`gui/static/explorer.js`), `/api/explorer/{meta,query,obs}` in
  `gui/server.py`. The URL carries the whole query (refresh/back restore it); stale responses are
  dropped by a request generation counter; detail is lazy.
* CLI: `python -m hornlab_search.explorer {build,status,query,detail}`.

### Alternatives considered

| Option | Verdict |
|---|---|
| Extend Elites | Rejected as the engine: gate-audit CSVs only (`gui/data.py::_gate_audit_paths`). Elites stays as the curated view. |
| SQLite read model | Deferred, not rejected. At 10.9k rows the numeric scan is 5–13 ms in NumPy; SQLite adds a schema and WAL lifecycle without a measured need. Revisit when the full 56k-row fleet with curves is ingested (WP2) if load time or memory says so. |
| DuckDB/Parquet | Rejected for now: new dependency, no measured need. |
| Vector DB / embeddings / surrogate | Rejected: numeric eligibility and exact ranking need no approximate search. |
| Reuse `bo/pareto.py::nondominated` directly | Used as the **test oracle**; it is O(n²). Production uses an O(n log n) 2-D sweep (`skyline_2d`) proven equal to it on 50 random tie-heavy cases. |

## 2. Why the ledger is the first cohort

It is the only source where physical compatibility (8 reference setup keys), actual mesh dimensions,
fidelity, exact replay status under one canonical score contract and two size-aware variants already
exist per observation. The dataset indexes (54,923 + 1,887 rows) carry only 12 keys (no mesh/solve
hash, dimensions or brief identity), so a full-fleet ingest needs per-record reads — WP2.

## 3. Defect found: the ledger silently drops same-run verify observations

`process_run` enumerates both `designs/<h>` and `verify/designs/<h>`, but replays each through
`replay_run_dir(run, h)`, which always reads `designs/<h>` first. For a verify directory whose hash
also exists in `designs/` of the same run, the "verify" row therefore receives the **screen**
replay (same `physical_id`) and `dedupe` folds it into `also_in`. Measured on the current ledger:
**27 rows** (15 replayed, 12 not) have such a sibling; those verify observations are absent from the
ledger. (Preflight counted 94 such run dirs fleet-wide; most are pre-V11 and outside the ledger.)

Explorer handling: each ledger row's `artifact` is the directory that was actually replayed (first
existing of the two — matches `replay_run_dir`). Each colliding verify directory becomes its own
observation with its own `metrics.json` digest and `exclusion = tier_collision_not_replayed`; it is
never pooled with the screen row and never shown as scored. Fix belongs to the ledger owner: replay
the verify directory explicitly (e.g. `replay_run_dir(run / "verify", h, config_path=run / "config.yaml")`),
then rebuild the snapshot. Not changed here (`tools/analysis/v11_evidence_ledger.py` and
`objective/replay.py` are other lanes' files).

## 4. Semantics that matter

* **Size** is the mesh bounding box mirrored by its symmetry plane (`dims_source`), never the brief
  envelope. 1,839 replayed rows (22 %; 1,556 of them `osse_rollback`) lack `mesh_meta.json`, so their
  size is **unknown** and they are listed under *unknown*, not assumed to fit. Their `mesh.msh` exists,
  so a read-only extent backfill is possible (WP2).
* **Coverage** uses the stored legacy width (outermost −6 dB crossing, `metrics/polar.py::beamwidth_deg`).
  A detached lobe can make it look ideal, so `n_multilobe_h/v` is shown and filterable. Main-lobe width
  (`metrics/acoustic_v2.py::main_lobe`) needs `response.npz` and is WP2.
* **Corridor**: e(f)=max(L−b, 0, b−U) per stored bin in the band; reported as fraction passing, worst
  deviation and log-frequency trapezoid-weighted mean. A grid that does not span the band, or <3 bins,
  is `insufficient_support` (unknown). No interpolation, no extrapolation.
* **Scores**: "Home700 V11 canonical J" is the ledger's CPU replay under one canonical brief
  (`exact_complete` only), comparable across rows in this cohort. Native stored J is shown with a
  "not comparable across briefs" label and is never a default sort.
* **Exactness**: every ranking is exhaustive over all eligible rows of the pinned generation; no
  shortlist, no early termination.

## 5. Measured (warm, this machine, gen `20261202T014235Z-d007f021d1`)

Cold snapshot load 0.35 s. 20 warm repetitions each (`scratch/…/wp1_bench.txt`):

| Query | Eligible / total | Unknown | p50 | p95 | Top result (artifact hash, family, value, W×H×D) |
|---|---|---|---|---|---|
| W≤500, H≤300, sort canonical J | 1,543 / 10,883 | 1,839 | 5.1 ms | 6.5 ms | dcf0a32d8ba5 OSSE 5.702, 452×294×304 |
| Full Home700 cohort | 8,318 | 0 | 8.4 ms | 10.8 ms | ec561c920d47 OSSE 3.097, 708×475×408 |
| Corridor H60–90 V40–60, 1–8 kHz, ≥0.9 pass | 728 | 0 | 297 ms | 319 ms | bd2a34657a6b osse_rollback, worst 0°, size unknown |
| D≤350, sort DI slope ascending | 3,745 | 1,839 | 6.3 ms | 7.2 ms | 669bbd0d3a59 OSSE 1.485 dB/dec |
| Pareto width vs canonical J, D≤300 | 2,994 (18 on front) | 1,839 | 11.0 ms | 13.0 ms | 6961e3251fc8 OSSE 4.324, 400×366×294 |
| W≤100 (no match) | 0 | 1,839 | 4.6 ms | 5.1 ms | funnel explains removal |

The corridor path is a per-row Python loop; grouping rows by frequency-grid digest and vectorising is
the obvious speed-up if sliders are added. "DI slope ascending" is a constant-directivity proxy, **not**
a smooth-narrowing profile — that needs an aspiration DI slope and is not implemented.

## 6. Tests

`tests/test_explorer.py` (21 tests, synthetic `tmp_path` fixtures, no solver): sources byte-identical
after build; atomic publish and lock refusal; screen/verify collision kept apart with different digests;
unknown dims → unknown; actual width 700 excluded under W≤500; stable ties and disjoint complete paging;
corridor on stored grid only and insufficient support; multi-lobe filter; Pareto after filtering keeps
a compact tied design; skyline = `bo.pareto.nondominated` oracle; 10 validation refusals; explained
empty result; subprocess proof that the query path imports no `solve`, `mesh`, `dataset.store`,
`objective`, `juliacall` or `bempp` module. Run with neighbouring suites:

```text
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/test_explorer.py tests/test_bo_pareto.py tests/test_v11_evidence_ledger.py tests/test_gui_elites_catalog.py tests/test_gui_views_elites.py
..................................................                       [100%]   (50 passed)
```

Browser (gui-check server, port 8811): compact + Pareto query, corridor query with detail panel and
corridor overlay, and a refused invalid query rendered as "Query refused: 400 h_lo > h_hi"; no console
errors. Full offline suite not run.

## 7. Not done / next (in order)

1. Ledger owner: replay same-run verify directories explicitly (section 3), rebuild snapshot.
2. Read-only size backfill from `mesh.msh` for the 1,839 unknown-size rows (needs the recorded
   symmetry/quadrants; reuse `design/size.py::full_bbox_extents_mm`).
3. WP2: full-fleet occurrence ingest from `dataset*/index.jsonl` + run/study roots via
   `tools/analysis/catalog.py` (never `DatasetStore`), main-lobe width/DI/loading from `response.npz`
   via existing metric routines, physical-response dedup with conflict reporting, incremental refresh.
4. Preference/reference-point ranking (augmented Chebyshev with declared tolerances), relaxation
   suggestions for zero matches, family-balanced gallery, geometry thumbnails, compare tray, export
   manifest (WP3). Optimiser handoff (WP4) only after that.

## 8. Resource and delegation ledger

* Preflight: done separately by the owner's local DeepSeek/OpenCode agent (read-only packet in
  `scratch/`). It read an earlier handoff file because v3 did not exist yet; its evidence was
  re-checked here against HEAD `cebf605` (anchors, counts, ledger collision) and is consistent.
* WP0/WP1: implemented by Opus 5.5 directly in one session; no subagents (the slice was small and
  tightly coupled, so delegation would have cost more review than it saved). No GPU, no solve, no
  job, no git mutation, no full-fleet replay (avoided: one 1,804 s ledger replay per query/build).
* Token/plan usage: not exposed to this session — unavailable, not estimated.
