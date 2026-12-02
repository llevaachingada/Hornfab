# Horn Explorer — ADR and WP0/WP1 delivery (2026-12-01)

**Status (2026-12-02):** v2 shipped CPU-only and uncommitted: full run archive incl. every evaluated
Bayesian study horn, corridor-v2 evidence, preference ranking, GUI. **Section 10 supersedes sections
1-9 where they differ; section 11 adds response-derived features.** Original status: WP0 decided, WP1 vertical slice shipped. Mandate:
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

## 9. WP1.5 hardening and WP2 preflight (2026-12-02, CPU-only, senior-review gate)

Baseline re-checked at `2c6189d9`; HEAD moved during the pass to `511fa22f` through other lanes'
commits (no git mutation by this work). Explorer package and tests remain untracked; the small
Explorer-only edits in `gui/server.py` and `gui/static/explorer.js` were picked up by an integrator
commit and are present at current HEAD. Evidence and raw outputs:
`scratch/2026-12-02_horn_explorer_wp15/`.

### 9.1 Read-only size backfill (Task A)

`hornlab_search/explorer/size_backfill.py` reuses `compare/mshio.py::read_msh`,
`design/size.py::full_bbox_extents_mm` and `mesh/sizing.py::SYMMETRY_PLANE`. Symmetry comes only
from `mesh_meta.json result.symmetry_plane` (cross-checked against recorded quadrants) or the
tier's own `search.ndjson` quadrants; family names and bbox signs are never used. Scope is
from recorded `size_feasibility`/`mounting`, otherwise `unknown` — the recovered numbers are
**mirrored solve-domain extents**, not a manufacturing envelope or product fit. Full-census probe:
**1,839/1,839 unknown replayed rows recovered** in 63.9 s; on 40 rows with real `mesh_meta.json`,
40/40 match with `max_abs_diff_mm 0.0`; 8 independent same-hash rows agree within 0.005 mm.
`build.py` now integrates the result into the derived snapshot only (`dims_source =
mesh_bbox_backfill`, provenance with mesh SHA and symmetry source), never writing source dirs.
Rebuild: generation `20261202T021443Z-064c483314`, 109.78 s, snapshot counter
`{'eligible': 1839, 'ok': 1839, 'unavailable': 0, 'conflict': 0}`.

Original benchmark repeated before/after (`bench_queries.py`, 20 warm reps each):

| query | before eligible/unknown | after eligible/unknown | top result change |
|---|---|---|---|
| W≤500 H≤300 | 1,543 / 1,839 | **1,659 / 0** | unchanged (dcf0a32d8ba5, OSSE, J 5.702) |
| full Home700 | 8,318 / 0 | 8,318 / 0 | unchanged |
| corridor 1–8 kHz, frac≥.9 | 728 / 0 | 728 / 0 | same designs, now with real measured size |
| DI slope, D≤350 | 3,745 / 1,839 | **5,347 / 0** | new osse_rollback backfilled entries enter top 3 |
| Pareto width vs J, D≤300 | 2,994 / 1,839 | **4,356 / 0** | front now led by backfilled osse_rollback rows |
| W≤100 (no match) | 0 / 1,839 | 0 / 0 | unchanged |

### 9.2 Generation pinning and content identity (Task B)

`query.load_snapshot(root, generation=...)` resolves a published generation or raises; no silent
fallback. `gen` is a validated token in the query, and the GUI pins it in the URL for later pages
and detail fetches. Snapshot content identity now includes schema version, metric-digest
convention, ledger/brief/source identities and the **metric bytes per artifact**; a changed
`metrics.json` at the same path changes generation/content identity. Failed builds still leave the
last good `CURRENT` intact. Tests cover refresh between pages, refresh before detail, changed
metric bytes at unchanged path, missing generation, path-escape refusal and failed-build rollback.

### 9.3 Ledger correction prepared, not applied (Task C)

`scratch/.../{proposed_patch.diff,fixtures.md,migration.md,verify_counts.py}` target only
`tools/analysis/v11_evidence_ledger.py`; no ledger or replay file was edited. Measured defect: 27
same-run verify dirs in 9 runs share a hash with `designs/`; 15 replay to `exact_complete` with
different J and a different 29-bin grid. Expected after owner approval: raw=dedup=10,883,
`also_in` 27→0, verify 64→79, E3 2,261→2,276, E4 2,516→2,528. Explorer was made forward-compatible
now: an explicit ledger `artifact`/`tier_dir` wins over path inference and suppresses the
synthesised `tier_collision_not_replayed` placeholder; old ledgers are unchanged. Coordination
question for the ledger owner: land the ledger patch and the rebuild together; keep schema `v1`
with additive fields (recommended).

### 9.4 Corridor evidence counterexamples (Task D)

Six synthetic counterexamples are now regression tests: unequal sampling (sampled compliance 0.75
vs band-weighted >0.999), a 1.81-oct internal gap (gated only by a caller-declared `max_gap_oct`),
duplicate/nonmonotonic grids (`invalid`), missing band endpoints (caller-declared
`require_endpoints`), detached-lobe legacy width kept separate from eligibility, and
missing/NaN/length-mismatched beamwidth (`invalid`). No universal maximum gap and no production
acoustic objective change. Proposed evidence policy is in
`scratch/.../corridor_policy.md`; the open decision is whether `corridor_min_frac` should remain a
sampled-bin gate or gain a separate weighted-band gate.

### 9.5 Full-archive census (Task E)

Read-only `tools/analysis/catalog.py` inventory (final snapshot `02:28:53Z`, `census.md`/
`census.json`): 56,815 committed records (48,745 ok), 1,034 duplicate rows sharing a
`physical_solve_id` (cache/replay links), 55,781 distinct physical solves and 54,879 distinct
`design_hash` (not unique verified horns); 1,389 run dirs / 22 studies / 64,056 design dirs;
23 stored frequency grids, 97 % on 12 or 18 bins; cuts, balloon, DI/bw and `z_throat` on 48,742 of
48,745 ok rows (3 unreadable NPZ), impedance matrices only 73. A deep sample of 221 rows had 221/221
readable NPZ and uniform theta/phi balloon factors, with `balloon_points` disagreeing with stored
n_dirs in 13/221. Existing metric routines can derive full-sphere DI, main-lobe and detached-lobe
flags, loading onset/deficit, CD/LW metrics and legacy `MetricSet` on stored arrays without new BEM
solves; caveats and exact anchors are in `census.md` §9 (balloon grid not persisted; legacy
equal-weight DI is pole-biased; phase arrays absent). Live shards were appended during the census,
so counts drift by 0–3 rows between runs. No new database engine and no raw-response fleet replay.

### 9.6 Tests and stop gate

`.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/test_explorer.py
tests/test_explorer_size_backfill.py tests/test_bo_pareto.py tests/test_v11_evidence_ledger.py
tests/test_gui_elites_catalog.py tests/test_gui_views_elites.py` → **73 passed, exit 0**;
`compileall` exit 0. Full offline suite, browser check and GPU/solver suites were not run. Stop at
this senior-review gate: no preference-ranking system, optimiser integration, ledger rebuild or
git mutation by this work.

## 10. v2: senior gate resolution and WP2/WP3 delivery (2026-12-02)

Mandate: owner handoff revision 4 (Opus continuation). Baseline HEAD `511fa22f`; CPU-only; no
solver, GPU, job, ledger rebuild or git mutation. Evidence:
[horn_explorer_wp2_2026-12-02](../evidence/horn_explorer_wp2_2026-12-02/README.md); scratch
`scratch/2026-12-02_horn_explorer_wp2/`.

### 10.1 Architecture decision (changes section 1)

The **unit of coverage is the stored design occurrence**, not the V11 ledger row:
`hornlab_search/explorer/archive.py` walks every `run.json`+`designs/` tier under `runs/` (depth
<=5; 1,486 tiers, 65,405 occurrences), reading each occurrence's own `metrics.json`, its tier's
`search.ndjson` row and `mesh_meta.json`/`status.json`. Every writer (`search/cma.py`,
`search/cma_me.py`, `bo-study` packages in old and new layout, verification, manual) produces this
shape, so coverage is optimizer-independent by construction. The ledger becomes a **score overlay**
joined only to the artifact it actually replayed (explicit `artifact`, else first existing of
`designs/` then `verify/designs/`, mirroring `replay_run_dir`). Kept: gzip-JSON immutable snapshot,
atomic `CURRENT`, single writer, exhaustive NumPy query. Added: per-grid dense curve arrays
(`.curves.npz`, 22 grids) so corridor evaluation is vectorised; an occurrence cache
(`runs/explorer/archive_cache.json.gz`, keyed by the stat signature of the five evidence files plus
the tier's `search.ndjson` row) so a rebuild re-parses only changed occurrences. No new engine: p95
<= 411 ms on the real fleet without one (evidence README). SQLite/DuckDB remain deferred.

Rejected: `dataset*/` shards as the primary source. They are the solve log but lack artifact
locators and study lineage, and need a recovery-capable store or a new read-only shard reader; run
occurrences carry the derived metrics and every artifact the GUI links to. Dataset-only records
(no run artifact) are the known coverage gap (10.7).

### 10.2 Gate A decisions

1. **P0 checkout completeness.** GUI route and JS are committed; package and tests are not. The
   route imports lazily, so a checkout without the package breaks only `/api/explorer/*`. Not fixed
   here (parent-only git); the exact commit manifest is in `NOTES_FOR_SENIOR.md` (2026-12-02).
2. **P1 tier and identity.** Resolved without the ledger patch: every occurrence is evidenced by
   its own `metrics.json` with its own tier and `physical_id`; the ledger score attaches only to the
   replayed artifact, so a same-run verify sibling is a real observation with its own curves and no
   canonical score (no placeholder, no quarantine). The WP1.5 ledger patch is now optional for
   Explorer correctness; it would add canonical scores to those verify rows.
   **New finding:** `physical_solve_id` (design, mesh, solve hash) does not encode the solver
   library. 2,242 same-id groups had different `metrics.json` bytes; on a 300-group sample 248 had
   identical curves (derived-scalar drift from metric-code versions) and 52 had different curves,
   all 52 coinciding with different `hornlab_beat_bem` and `hornlab_search` SHAs. Rule adopted:
   **one physical response = same `physical_solve_id` AND identical stored curves.** Identical
   curves fold into `dup_of` links (scalar drift flagged `metric_scalars_vary`; representative =
   first key); different curves stay separate observations flagged `physical_id_conflict` with
   `response_variants` and `solver_sha`. Full fleet: 7,541 links, 281 variant groups, 1,966 drift
   groups.
3. **P1 band evidence (corridor-v2).** The support policy covers the whole requested band:
   `edge_gap_oct {lo,hi}` and the largest internal gap are checked against a caller-declared
   `max_gap_oct`. Three numbers are reported: `frac` (sampled bins), `wfrac_observed` (log-f
   trapezoid share of the observed span; the old `weighted_frac`) and `wfrac_band` (compliant
   measure divided by the requested band; unobserved edges count as not demonstrated, a lower bound,
   no interpolation). `corridor_min_frac` stays the labelled sampled-bin gate; the new
   `corridor_min_wfrac` gates `wfrac_band`. No universal gap threshold. The senior counterexample
   now reports `wfrac_band 0.048` and is refused under a 0.2-oct policy.
4. **P1 size basis.** Size sources in order: `mesh_meta.json result.bbox_m`, `search.ndjson bbox_m`
   (equal to mesh_meta on 2,207/2,207 sampled occurrences, max diff 0.0 mm), `mesh.msh` backfill;
   mirror plane only from recorded symmetry (`size_backfill._recorded_symmetry`). Scope only from
   recorded evidence (`status.json size_feasibility`, `mesh_meta.mounting`,
   `mesh_meta.mesher_config.mode == freestanding`), else `unknown`. `size_basis=browse` (default)
   uses any recorded bbox; `size_basis=recorded_scope` puts unknown scope in the unknown bucket. All
   values are labelled mirrored solve-domain extents, never printed shell or product fit.
   `w_min/h_min/d_min` added.
5. **P1 comparability and integrity.** Query schema v2 rejects duplicate scalar fields,
   non-boolean flags, non-integer pages, inverted min/max and unknown methods; `evidence=replayed`
   is replaced by `cohort=v11_ledger`. Content identity binds `BUILD_LOGIC`, so a derivation change
   is a new generation. At most two generations are cached. Exactness is unchanged: exhaustive over
   every eligible observation of the pinned generation.

### 10.3 Gate B: Bayesian coverage

Discovery method = the recorded writer/policy, never a name inferred from a field (KH-040):
`qd.algorithm` -> `cma_me`/`cma_mae`; study package (folder `study-<sha16>` or
`run.json.package_id`) -> `bo_study:<registry policy>`, else `run.json.algorithm`;
`run.json.algorithm` -> `run_algorithm:*`; `mode=verify` -> `verification`; `cma_seed` int ->
`search_cma[_strict]` (`search/cma.py`); else `unknown`. Registries are read with `sqlite3`
`mode=ro`; `StudyStore`/`StudyService` are not used (their `connect` migrates and sets WAL).
Packages run under the GUI runs root, not beside their registry, so attempts join by **package
sha16** across all registries. Result: 1,156 distinct BO observations; 1,167/1,167 successful
attempts linked. Recorded `predicted`/`acquisition` blocks live only in `proposals` (states
`evaluated_linked`, `evaluated_artifact_missing`, `pending`, `refused`, `failed`, `not_measured`)
and the detail view, labelled model output; tests prove they never enter an observation row or the
ordering. Discovery method gives no score advantage; per-method summaries carry a sampling-bias note.

### 10.4 Gate C: ranking and GUI

`rank=pref`: augmented weighted Chebyshev, `R = max_i(w_i d_i) + rho*sum_i(w_i d_i)`,
`d_i = s_i (f_i - r_i)/tau_i`, caller-declared aspiration and tolerance in the criterion's own unit
(never a filter-dependent range), `w_i > 0`, `rho = 0.01` default. Chosen over a weighted sum
because one bad criterion cannot be hidden by many small gains, and over percentile normalisation
because it is stable when the archive changes. Strictly monotone under dominance (property test).
Missing criterion -> unranked, never renormalised. Per-row terms with the binding criterion are
returned. Also: per-method/per-family summaries, zero-match single-constraint relaxations (reported,
never applied), `/api/explorer/manifest` (reproducible export with `metrics_sha256` per row) and
`/api/explorer/proposals`. GUI (`explorer.js`): presets as editable starting points (compact home,
CD 90x50, smooth narrowing, Home700 canonical), preference editor, method/family/cohort/size-basis
filters, compare tray (sessionStorage, <=6) with overlaid curves, proposals panel, manifest download.

### 10.5 Answers to handoff section 10 questions (short)

Existing registry covering most sources: no; the run tree is the only optimizer-independent one and
the study registry covers BO only. `physical_id` stable across exports: not sufficient (solver SHA,
10.2.2). Sufficient statistics vs raw curves: the corridor needs only stored per-bin widths (now
dense arrays); main-lobe width, full-sphere DI and loading need `response.npz` and are not derived
yet. Reference point vs weights: reference point with tolerances is the advanced mode; a single
sort stays the default. Strongest counterexample: the stored width is the legacy outermost -6 dB
crossing, so a detached lobe can pass a corridor; mitigated only by the multi-lobe flag until
main-lobe widths are derived from `response.npz`.

### 10.6 Delegation and resources

All design, code, tests and review by Opus in one session; no subagents (one tightly coupled
surface, where review would have cost more than delegation saved). Avoided: any full-fleet
raw-response replay; the 1,804 s ledger replay was reused. Token/plan usage is not exposed to this
session: unavailable, not estimated.

### 10.7 Remaining work (ordered)

1. Parent integrator: commit the package, tests, ADR, evidence and JS per the NOTES manifest.
2. Derived features from `response.npz` via existing metric code (censored main-lobe width,
   full-sphere DI via `acoustic_v2.balloon_di`, loading onset) into the feature cache; until then
   corridor and DI use the stored legacy values (labelled).
3. Dataset-only records (in `dataset*/` with no run artifact) are not observations yet; add a
   read-only shard reader joined by `physical_solve_id` + response digest.
4. A warm rebuild takes ~107 s even at a 100 % cache hit (JSON cache load/dump dominates); move the
   cache to a binary/columnar form if refresh latency matters.
5. WP4 (optimizer handoff plan export) not started, by design.

## 11. features-v1: response-derived acoustics and owner-delegated decisions (2026-12-02, late)

Owner instruction: "Continue; I trust you to make some of these owner decisions." CPU-only; no
solver, GPU, job or git mutation. Evidence: `docs/evidence/horn_explorer_wp2_2026-12-02/README.md`
section "features-v1". Acoustic grounding: `hornlab-acoustic-grounding` packet (route
`cd_metric_change`; loading concept applicability unknown without a declared family, KH-031 raw vs
detrended Re(Z), KH-016 scope limits) - no new typology law or objective is introduced, only
existing `acoustic_v2` descriptors exposed as read-model features.

### 11.1 Decisions taken under the delegation

1. **Commit: not now.** The integration lane held `CONTINUITY/ISSUES/INDEX/CODE_MAP/NOTES` staged in
   the shared index mid-checkpoint and its log already tracks the Explorer paths; `gui/server.py`
   also carries another lane's uncommitted block. A commit from here would sweep or race that work.
   The manifest (now including `explorer/features.py`) stays with the integrator.
2. **Ledger patch: not applied** (10.2.2: the overlay is joined by the replayed artifact).
3. **Feature source:** `metrics/acoustic_v2.py::analyze_response` per stored `response.npz`, called
   at build time in a 4-process CPU pool, cached per occurrence (`occ["features"]`, schema
   `explorer-features-v1`, method `acoustic_v2.0`). Only representative observations (not folded
   links). Run-folder responses persist `balloon_grid` (300/300 sampled), so no grid inference is
   needed. Fleet: **49,222 / 49,222 ok**, 324 s once; rebuilds reuse the cache (0 recomputed).
4. **Censored main lobe** (no -6 dB crossing inside the cut; stored width is a lower bound): a bin is
   a determinate violation only if the lower bound already exceeds the corridor maximum; otherwise it
   is indeterminate - not demonstrated in every share and excluded from deviation statistics; a row
   whose in-band bins are all indeterminate is unknown. Nothing is imputed.
5. **Detached lobe measure:** `main_lobe.outside_peak_db` includes the lobe skirt just past the
   first crossing (about -7 dB for any clean lobe at 5-degree sampling), so only levels above the
   -6 dB threshold are detached lobes. `outside_peak_db` is clipped at -6 dB ("-6 = none", a
   declared tie) and limits below -6 dB are refused.
6. **Direction-less quantities:** DI mean/slope (legacy and full-sphere) have no inherent better
   direction. Sort shows them ascending, labelled; Pareto refuses them; a preference must declare
   `:target` (two-sided |f-r|/tau), `:lower` or `:higher`. This fixed a real defect: the v2
   "Smooth narrowing" preset ranked DI slope one-sidedly, rewarding a CD horn for being below a
   3 dB/dec narrowing target.
7. **Observation distance and source model:** responses are finite-radius pressures at 2 m
   (26,323), 10 m (22,898) or 8 m (1). WP5 measured >1 degree width change 2 m -> 50 m on all three
   test designs, small against typical corridor tolerances, so cohorts are NOT split by default:
   every query reports the ranked set's distance/source mix and warns when a pattern-based ranking
   mixes distances (or a loading ranking mixes source motions); `distance=` and `source_motion=`
   filter. Impedance convention is identical fleet-wide (`z = Z_specific/(rho c)`, `exp(-i omega t)`).
   `source_motion` absent (12,818) is treated as `normal` **by code history** (config default; WP5
   added `axial` and the meta key together), labelled `inferred_pre_wp5_default`.
8. **Loading onset:** `Re(z_throat)/(rho c)` sustained >= threshold (default 0.7, dwell 2) computed
   row-vectorised with exactly `acoustic_v2._sustained_onset` semantics (300-case oracle test);
   threshold and dwell are query parameters; `not_reached` is excluded, `missing` is unknown.

### 11.2 What the real fleet says

Across 1,465,771 stored H/V width bins: legacy and main-lobe width differ by more than 1 degree in
0.51 %, a detached lobe above -6 dB exists in 0.46 %, and 5.66 % are censored; 3,233 of 113,534
horn-cut curves are affected somewhere. On the 1-8 kHz H60-90/V40-60 corridor (band share >= 0.9)
legacy and main-lobe bases admit the identical 1,053 horns and none has a detached lobe. The
strongest counterexample (section 10.5) is therefore real but rare, and is now caught by
`width_basis=main_lobe` and `max_outside_db=-6`. Derived loading onset matches the stored
`f_load_hz` on the inspected detail (1,763 Hz both).

### 11.3 Remaining work (replaces 10.7 items 2-4)

1. Parent integrator: commit per `NOTES_FOR_SENIOR.md` (Explorer files incl. `features.py`; stage
   only the Explorer hunk of `gui/server.py`).
2. Dataset-only records (no run artifact) are still not observations.
3. Warm rebuild ~147 s at 100 % cache hit and snapshot RSS 447 MB; a binary cache would cut both.
4. Zero-match queries cost up to ~0.5 s because each single-constraint relaxation re-filters.
5. Distance-matched re-solves are the only way to remove the 2 m / 10 m caveat; not authorised here.
6. WP4 (optimizer plan export) still deliberately not started.
