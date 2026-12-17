# QD archive elite selection — implementation report and owner readout

Dated 2026-12-16 (ET). Parent: LRTH senior orchestrator. Status: **CPU-only retrospective
implementation executed; G0-G3 evidence present, G4 pending independent audit/owner review;
no GPU solve authorized or launched; no production objective/queue/solver change.**

## 1. What was implemented (reproducible, read-only sidecar)

New additive modules (no existing production API modified):

- `hornlab_search/design_intelligence/qd_acoustics.py` — exact indexed W1 reconstruction
  (matching `metrics.home_measurement` support/interpolation/weights), HF band summaries at
  actual bins, sparse loading, complex raw `z_throat` and raw replay via `measure_home`.
- `hornlab_search/design_intelligence/qd_geometry.py` — realized geometry descriptors from
  `geometry.record.record_for_design` (no meshing/Jacobians), fixed-z forward-branch profiles,
  calibrated group distances P0/P1/P2, acoustic-veto predicate, frozen 10-feature CVT projection.
- `hornlab_search/design_intelligence/qd_selection.py` — categorical acoustic qualification,
  preference keys, epsilon-Pareto axes, deterministic CVT, quality-constrained greedy max-min,
  anchors, baselines, sensitivity, Jaccard/evaluation.
- `hornlab_search/design_intelligence/qd_portfolio.py` — pinned read-only SQLite census, raw
  exact screen, descriptor extraction, selection/benchmark/manifest CLI.
- `tests/test_di_qd_portfolio.py` — 22 focused tests (all pass; see RUNLOG).
- Renderer scripts under `scratch/qd_archive_2026-12-16/atlas/` using existing
  `tools/render/render_views.py` and `hornlab_plots._heatmap`; actual meshes and raw responses.

CLI: `.venv\Scripts\python.exe -m hornlab_search.design_intelligence.qd_portfolio --root .
--out scratch/qd_archive_2026-12-16 {census|raw-screen|descriptors --workers 2|select|replay}`.
No subcommand was added to the existing DI `__main__.py`; old behavior untouched.

## 2. Pinned census and evidence policy

- Source: `runs/explorer/live.db` opened `mode=ro` in one consistent transaction; **revision
  3210**, content_sha `cd7ce98a061dc810439591134c0d38ff178c79cc8171527c607673677e2e9e14`,
  captured 2026-12-16. Frozen export: `scratch/qd_archive_2026-12-16/census_ledger.jsonl.gz`
  (7,198 rows, ledger sha256 `d9150775…fbea3`, row-digest `51e0178c…fdd32`). Downstream steps
  read only this export; no shared index/CURRENT was rebuilt or modified.
- Contexts are never pooled across grid, exit radius, distance, conv key or profile. Primary:
  36 mm exit (radius 18), 80x50, 10 m, screen grid `500093b8cb6508f2`, freestanding,
  conv `04050540f2f7`: 5,216 context rows, 4,838 clean scorable (matches acoustic audit).
- Separate strata: 25.4 mm/80x50 grids `526f5533`, `3d4a51e9`, `1a42500e`; 36 mm/80x60 grid
  `8886144e`; grids `110dc229`/`856d4e51`/`e2bc1241` are research-only
  (`scale_relabel_unverified`, caps 0); 2-inch control cap 0; other grids not selected.
- Quarantine: six cache-collision runs are excluded by policy (`03ede0`, `335571`, `5f5b94`,
  `b2e150`, `bccf9f`, `6d66af`). **Zero rows from them occur in the frozen primary cohort**, so
  no quarantine rows exist to retain as controls here; the policy predicate is covered by unit
  tests. This is stated explicitly so the absence is not mistaken for retention.
- Known controls not promoted: `e914a2d42736` (16 kHz verify H≈42.6°), `024a01a2a8da`
  (scaled-1-inch/cap identity unresolved), `570524569ede` (X08 low Re 0.12–0.16 control).
- Acoustic floor follows the independent acoustic audit: clean identity, complete valid W1
  (`HOME_POLICY_V1`, first connected crossing), H 75–85 / V 45–55, no in-band multilobe island,
  finite loading support. **No hard 5° RMS gate** (owner 2026-12-14 amendment); 5° is reported
  as a soft review flag and used only as the declared portfolio quality envelope (below).
- Raw exact screen: 2,311 acoustic-qualified rows measured from `response.npz` with
  `measure_home`; indexed reconstruction vs raw replay **2,311/2,311 match, worst
  |Δmean|, |Δrms| ≤ 1.4e-14 (0.0 at 4 decimal places)** (`RAW_SCREEN_PARITY.json`).
- Loading is **sparse screening only**: 700–1000 Hz has 2 stored bins for all 27 selected
  (2,308/2,311 rows have 2 bins; 3 have 1). Dense loading/resonance conclusions are NOT
  established; they require the priced QD6 dense 700–1100 Hz batch.

## 3. Geometry calibration (QD2, blocked / provisional / opt-in)

Full details: `GEOMETRY_DESCRIPTOR_POLICY.md`. The documented `P1` (`qd-geom-P1-v1`) uses
scale 20/20/20 mm; throat 3 mm/6° at z=5..70 mm forward branch; body 7 mm/0.12 shape; rim
7 mm/6°; symmetry/asym group; `Dg = max(group normalized residuals)`; P0 conservative, P2
loose sensitivity. **17/17 hard-negative fixtures pass, but those fixtures validate the
documented calibration implementation in `scratch/qd_archive_2026-12-16/geometry_policy_notes/
calibrate_pairs.py`, not the production `qd_geometry.py` used for selection.** Production
`qd_geometry.py` implements the same group/tolerance structure but lacks span/source-exit hard
identity, full asym measurement, terminal-rim scale semantics and strict forward-prefix
rollback handling; the documented policy states these limitations. Independent recheck:
documented P1 on the 27 selected records gives min pairwise 1.994 and 0 pairs ≤1.0; production
P1 gives min pairwise 1.933 and 0 pairs ≤1.0, so the selected 27 remain distinct under both,
but the pool/rejection decisions are not validated under the documented implementation.
Data-derived near pairs: 276 pairs; P0=2, P1=29, P2=69; P1-near acoustic-veto disagreements
0/29 — homogeneous cohort, **inconclusive**, not a false-merge rate. No human
redundant/distinct labels exist; geometry proximity remains opt-in/provisional and no
exhaustive-distinctness or metric claim is made. Production `_relation` was repaired after
audit so partial/non-comparable geometry (including identical supported groups) can never be
collapsed; regression test added. Selected rows were verified `quarter=true`,
`source_auto_angle_deg=2.0`, `throat_radius_mm=18.0` in `mesh_meta` (quarter assumption valid
for the selected set). Record-v2 is quarter-only for half/full-span shapes; half/symmetric
area/aspect descriptors are known wrong and those rows are not compared as equivalent.

## 4. Selection rule (frozen policy `qd-portfolio-policy-2026-12-16-v1`)

- Qualified representative = acoustic floor + valid geometry descriptor + CVT projection;
  duplicate design_hash / exact record observations collapse to one representative, with
  duplicates retained in the ledger/rejected controls (no duplicate vote).
- Admissible for the displayed portfolio = worst-plane RMS within `best_pool +
  regret_band (1.0°)` **and** within the declared 5.0° portfolio quality envelope, or an
  epsilon-Pareto extreme inside that envelope. Anchors (quality, loading-deficit/reactance,
  compact, HF) are taken only from this admissible set; a poor candidate is never rescued by a
  niche. Loading preference is a deficit from the 0.5 diagnostic reference plus lower |Im|
  tie-break — it never rewards arbitrarily high Re resonance.
- Greedy deterministic quality-constrained maximal-minimum geometry distance (`P1`); direct
  representative-to-member redundancy predicate (`Dg <= 1.0` and no acoustic veto), no
  single-linkage chaining. Stable tie order `(preference, design_hash, key, run)`.
- Every excluded ledger row is in `rejected_controls.json` with a typed reason; every selected
  row has nearest geometric and nearest quality excluded competitors (`nearest_competitors.csv`).

## 5. Actual result: 27 selected (fewer than 30; no weak fill)

**25 primary 36 mm/80x50 + 2 36 mm/80x60 (research V 55–65 view)**; 3 allocated slots
(25.4 mm/80x50 g526f 2, g3d4a 1) remain unfilled because their best qualified candidates are
outside the 5° soft envelope (best worst-plane RMS ≈10.4° and 14.0°) or refused config
(fitness `home_handoff_12k7_r1` not in this checkout's allowlist). Zero 16 kHz-verified
designs were selected: the archive has only one native 36 mm/80x50 16 kHz row and it is a known
H collapse; all 27 are explicitly **provisional_8k** (`max stored 8000 Hz`), never labeled HF-verified.

Selected 36 mm/80x50 primary set (25): median worst-plane RMS **2.70°**, best **1.82°**, worst
**4.65°** (all H/V means inside 75–85 / 45–55), width median 450 mm (range 350–510),
loading 700–1000 Hz min Re median 0.56 (range 0.27–0.78), median pairwise geometry distance
5.17, minimum nearest-selected distance 1.93 (>1.0 threshold, **0 redundant pairs**). Note the
loading anchor is chosen by deficit/lower-|Im|, not by highest Re; the max-Re design in the
admissible pool is not automatically preferred.
The 2 80x60 research-view rows are 36 mm native grid `8886144e` (worst RMS 3.17/3.44°).
Full table: `selection.csv`; exact provenance/niches/metrics: `selection.json`.

Raw replay: **27/27 selected ok**, **111 replay rows** (27 selected + 84 unique listed
nearest competitors; every competitor row in `nearest_competitors.csv` is replayed), all raw
W1 parities match indexed ≤1.4e-14; all selected backend `beat_cuda`, quarter mesh, 18 mm
throat radius, source_auto_angle 2.0°; 27/27 actual meshes rendered (`render_manifest.json`,
0 failures). Loading values are 2-bin sparse screening (see §2).

Niche artifacts (primary cohort): CVT-60 centroids `centroids_k60.npy` + metadata digest
`f30d5ea6…a7fad` (matches `selection.json`), `niche_members.jsonl.gz` for **2,200
representatives** (2,207 pool items after 7 exact design/record collapses), and bounded
per-niche fronts `niche_fronts.json` (60 cells occupied, display cap 5 is presentation only;
full backing lists retained).

### Benchmark (primary cohort, same pool/equal cap 25)

| View | median worst RMS | redundant pairs | min pairwise Dg | CVT-60 coverage |
|---|---|---|---|---|
| **Selected greedy max-min (P1)** | **2.70°** | **0** | **1.93** | 19/60 |
| raw top-25 quality | 1.88° | 231 | 0.21 | 4/60 |
| one per run | 2.23° | 17 | 0.26 | 13/60 |
| CVT-60 elite | 2.24° | 11 | 0.25 | 25/60 |
| score-ordered suppression | 2.14° | 0 | 0.72 | 12/60 |
| dimension-only suppression | 3.08° | 0 | 1.56 | 24/60 |

Sensitivity vs primary (`benchmark.json`): Jaccard 0.25 (P0), 0.35 (P2), 0.09 (regret 0.5°),
0.06 (regret 2.0°), 0.22 (loading-first), 0.22 (compact-first). The selection is deliberately
policy-dependent; we report the sensitivity rather than claiming one uniquely "best" 25.
Rejection reasons across all 7,171 non-selected ledger rows (an exclusive first-reason tally;
rows can carry several reasons): exact `mean_h_outside_window;mean_v_outside_window` 1,243;
`mean_h_outside_window` 1,319; `mean_v_outside_window` 956 (3,518 exclusive mean-window rows;
3,560 rows carry any mean-window reason); quality regret band 1,058; research-only grids 682;
budget limit 550; duplicate/state 405 (418 including state variants); redundant with selected
328; quality envelope 296; geometry errors/refusals 44; response conflict 29; other typed
reasons (HF severe, multilobe, exact duplicate, missing response/mesh, etc.) make up the rest.

### Lineage concentration — explicit owner decision flag

Using `mesh_meta.grid.meta.parent_id/construction_label`, the selected primary set contains
**24/27 FAV-010 construction relatives** (sculpted-rosse v2p/wall/v2f), 1 fav008-roll-v4,
1 fav008-roll-v2, 1 hypothesis hybrid. After deduplicating design/record mirrors, the
qualified primary representative pool has **367 non-FAV-010 representatives, 209 within the
5° envelope, best worst-plane RMS 2.309°** (370 raw rows including mirrors; the raw-row
2.14° exemplar was an exact geometry mirror and is not an independent design). A soft
broad-lineage attention (e.g. ≤20% presentation preference) is therefore feasible but was
**not** applied because the handoff makes it opt-in on owner request and says actual
geometry/quality override. Geometry distance P1 (>1.93 between every selected pair) calls
these distinct shapes, but if the owner wants construction-family breadth this concentration
should be revisited as an explicit presentation preference (tradeoff: slightly higher wobble /
different geometry).

## 6. Comparison atlas (QD4)

Consumes `selection.json`; no hand list or new geometry/solve. High-resolution sheets:
`scratch/qd_archive_2026-12-16/atlas/qd_portfolio_01..03_10horns.png` (4940x8151, 5.1–7.1 MB),
`qd_portfolio_01..06_5horns.png` (4940x4303, 1.6–3.7 MB), `qd_portfolio_01..06_5horns.jpg`
(3600x3136, 517–696 KB each, all <735 KB), `00_overview.png`; per-row lossless `*/_iso.png`,
`_front.png`, `_sections.npz`; hashes in `atlas/ATLAS_MANIFEST.json`, whose
`selection_sha256` now pins the actual `selection.json` bytes (not the policy hash).
Each row shows 3D actual mesh, front view, H/V true center sections with throat inset,
H/V raw-cut directivity (shared -6 dB contour kernel, actual bin markers, gray >8 kHz
unsupported), raw complex z_throat with 700–1100 zoom, and evidence text (exit, tier, source,
W1 means/RMS, HF availability, solve-domain bbox, niche, nearest competitor, native objective
identity, SHA). Independent visual inspection confirmed the footer/metadata overlap was fixed
and sheets are phone-readable for titles/panels; per-row metadata is small (full detail is in
selection.json/csv). Old `scratch/portfolio30_2026-12-16` was left untouched as rejected baseline.

## 7. G gates, limitations and next recommended batch

Repairs from the first independent audit (2026-12-16): refreshed CENSUS policy hash to
`6b5ab955…1b4b5` from the frozen ledger (canonical policy hash; `policy_v1.json` file sha
`ecdd593c…` is distinct and documented); added census metadata to `selection.json` and
`benchmark.json`; fixed `_relation` partial-geometry collapse and added regression test;
replayed all listed nearest competitors (111 rows); recomputed niche counts (2,200 reps);
corrected lineage mirror-inflated numbers; fixed ATLAS_MANIFEST selection pin; added focused
tests for mirrors/controls/symmetry/epsilon/loading/high-Re. Evidence MANIFEST is regenerated
after final text edits.

- **G0 pass** (after refresh/regeneration): pinned read-only census revision 3210, policy hash
  `6b5ab955…1b4b5`, frozen export digests; `selection.json`/`benchmark.json` self-describe the
  census revision/content/ledger hashes. Cache-collision predicate is unit-tested; zero
  quarantine rows exist in the frozen primary cohort (none retained as controls).
- **G1 pass (retrospective, 8 kHz; 16 kHz NOT TESTED)**: 2,311/2,311 indexed-vs-raw W1 parity
  ≤1.4e-14; raw replay 27/27 selected + 84 unique listed competitors (111 rows); known HF
  and unresolved-scale/loading controls labeled; missingness typed; loading is sparse 2-bin
  screening only. 16 kHz evidence remains absent from the qualified archive.
- **G2 BLOCKED / provisional**: 17/17 fixtures validate the documented calibration
  implementation, not production `qd_geometry.py`; no human pair labels; quarter-only record
  and missing span/asym enforcement; P1 not claimed a metric. Selected 27 are non-redundant
  under both production P1 (min 1.933) and documented P1 (min 1.994), but pool decisions are
  not validated under the documented policy.
- **G3 pass (focused) with mandatory-test gaps**: 29 new tests + 17 existing DI/geometry tests
  pass; deterministic shuffle, no duplicate vote, mirrors, response conflict, known controls,
  scaled-1in control, symmetry mismatch, exact-record symmetry guard, A-B-C non-chaining,
  partial geometry safe, envelope/no-weak-fill, baselines, CVT hash, loading/high-Re,
  manifest canonical hash. Mandatory tests still NOT TESTED as pytest: live-query separation
  for 2 m vs 10 m and same-hash different source/fidelity (policy/filter predicates tested
  only), half/full topology record handling, nonmonotonic rollback geometry fixture, render
  smoke in pytest (render/observer/manifest-link checked manually), holdout lineage; full-
  suite claim is not made.
- **G4 BLOCKED pending owner/re-audit**: 27-row readout, atlas and nearest competitors exist
  and repair issues were addressed, but owner review of tradeoffs/lineage/80x60 research view
  and a re-audit remain; no publication/commit by LRTH.
- **Next (QD6, not authorized)**: priced bounded verification batch for the top ~5 primary
  candidates + 2 alternates: native-source/mesh preflight, dense 700–1100 Hz loading, 12.7/16 kHz
  extension or >16 kHz diagnostic, EPW/mesh convergence, repeatability, and installed
  complex-field case with specified woofer/crossover/pose. Prospective geometry-aware CMA-ME /
  CMA-MAE controls and budget formula are in `QD_ALGORITHM_AND_EXPERIMENT_PLAN.md` and
  `QD6_EXPERIMENT_MATRIX.json`; they require G4 acceptance and explicit GPU/owner approval.
- **No BO/BOP-Elites launch**: BoTorch is absent from the production `.venv`; a separate
  `bayes-venv` harness and separate owner approval are prerequisites (QD7).
