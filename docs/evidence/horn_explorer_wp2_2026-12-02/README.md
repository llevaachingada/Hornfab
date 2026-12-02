# Horn Explorer v2 — full archive, Bayesian coverage, preference ranking (2026-12-02)

**Status: implemented and tested CPU-only. No solver, mesher, GPU, job, campaign, ledger rebuild or
git mutation.** Mandate: owner's Horn Explorer handoff revision 4 (Opus continuation after WP1.5).
Decisions: [ADR §10](../../plan/HORN_EXPLORER_ADR_2026-12-01.md#10-v2-senior-gate-resolution-and-wp2wp3-delivery-2026-12-02).

Baseline: HEAD `511fa22f3d7601437f00941af976beeaf77eca74`, branch `hornfab-all-2026-11-18`. Explorer
package and tests are still untracked (see the integrator manifest in `NOTES_FOR_SENIOR.md`).

## Published generation

```text
generation 20261202T031641Z-6d6d60a493   (runs/explorer/, gitignored)
observations 65,405 occurrences / 1,486 run tiers   proposals 1,212   build 106.75 s (warm scan cache)
first (cold-cache) scan 186.8 s for 65,405 occurrences
size: recorded bbox 59,282 | mesh.msh backfill 15 | unavailable 6,108
dedup: 5,403 multi-occurrence physical ids -> 7,541 identical-response links folded,
       281 response-variant groups (same hashes, different curves), 1,966 metric-scalar-drift groups
ledger rows overlaid 10,856 (by actually replayed artifact), ledger orphans 0
```

## Coverage by recorded discovery method (`coverage.json`)

`obs` = rankable observations (one per physical response); `links` = identical responses folded;
`excl` = no/unreadable metrics or failed solve. Different denominators; do not add them.

```text
method                           occ    obs   links  excl  verify  ledgerJ  study-linked
bo_study:bo                       21     19       0     2       0        0        0
bo_study:pareto                  128     64      64     0      12        0       64
bo_study:scalar                 1360    650     650    60      68        0      650
bo_study:turbo                   854    423     423     8      36        0      423
cma_me                          5279   3897      16  1366       0        0        0
run_algorithm:fixed_candidate      7      7       0     0       7        0        0
run_algorithm:matched_screen      15     11       0     4       0        0        0
search_cma                     48074  35783    6312  5979       0     2710        0
search_cma_strict               9445   8174      50  1221       0     5448        0
study:unknown                     53     26      25     2      16        0       20
unknown                           25     25       0     0       0        0        0
verification                     144    143       1     0     144       63        0
```

Bayesian studies: 2,363 occurrences -> **1,156 distinct measured BO observations** in the ranking
pool. 40 registries read via `mode=ro` (byte/mtime unchanged); **1,167/1,167 successful attempts
link to their measured observation**; 31 refused, 12 failed, 2 pending remain proposals only. Each
BO evaluation was stored twice (the `runs/study-<sha16>/` package folder and the older
`runs/<ts>-<policy>-<sha6>/` run folder); identical curves fold to one observation with a link.

## Real-fleet benchmark (`bench.json`, 20 warm reps, one process, thread caps 1)

Cold snapshot load 1.16 s; RSS after load 328 MB.

```text
query                                   p50 ms  p95 ms  eligible  ranked  top-3 design hashes
compact W<=500 H<=300, canonical J        26.8    28.4    11013    1628  dcf0a32d8ba5 54e67aa49f10 b55603f48bb9
compact + D<=350, preference/corridor     45.2    47.7     5764    5764  6e0313d0a1ec 6d61a1a2f36a 2360cac3d7f6
Home700 V11 ledger cohort, canonical J    94.5    98.4     8221    8221  ec561c920d47 622f8752ace7 86144f4da13c
corridor 1-8 kHz H60-90 V40-60, wfrac>=.9 88.5    96.9     1053    1053  02283e214be8 0e0795eeca64 1370d6cd69f1
smooth-narrowing preference              197.4   222.4    33301   33286  01f4562e93fc fed761193da7 fed761193da7
BO-only compact preference                87.6    95.7       47      47  905e9bac3fa9 7f2b9fce6214 37bcebc07c4c
Pareto width vs corridor dev, D<=300     199.4   410.7    19051   19051  5f4759368784 2f89d79a6cb3 8c26cadd918c
W<=100                                    52.0    58.5       17      17  7b9bb8400aa0 b4ea17cd76d0 d9be0e70bdba
```

Exactness cross-check against WP1/WP1.5 (independent earlier result): with `dedup=false` the compact
query returns **1,659 eligible and the identical top 3** (`dcf0a32d8ba5` 5.7025, `54e67aa49f10`
5.8746, `b55603f48bb9` 6.1028) and the ledger cohort returns exactly **8,318**. With the default
`dedup=true` identical responses fold to 1,628 / 8,221. The repeated `fed761193da7` rows are two
occurrences without a recorded mesh/solve hash, so they cannot be proven identical and are not folded.
The W<=100 rows are real stored degenerate geometries (n_dof 96–900); they stay visible and
`w_min/h_min/d_min` lets a user exclude them explicitly.

## Senior counterexample (Gate A.3), reproduced and fixed

```text
corridor_eval([900,3800,4000,4200,8500],[70]*5, band 1000-8000, H 60-90)
before: ok, frac=weighted_frac=1.0                          (4.8 % of the band observed)
after : ok, frac 1.0, wfrac_observed 1.0, wfrac_band 0.0481, edge_gap_oct lo 1.926 hi 0.930
        with max_gap_oct=0.2 -> insufficient_support "largest unsupported log-frequency interval
        1.926 oct (edges 1.926/0.930, internal 0.074) > declared 0.2 oct"
```

## Tests

```text
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/test_explorer.py tests/test_explorer_size_backfill.py tests/test_bo_pareto.py tests/test_v11_evidence_ledger.py tests/test_gui_elites_catalog.py tests/test_gui_views_elites.py --junitxml=...
junit: tests 108, failures 0, errors 0, skipped 0
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/test_gui.py tests/test_gui_empty_checkout.py tests/test_gui_discovery.py -m "not slow and not gpu" --junitxml=...
junit: tests 54, failures 0, errors 0, skipped 0
compileall hornlab_search/explorer tests/test_explorer.py -> exit 0
```

Not run: the full offline suite, GPU/solver/mesher suites, the slow bridge-preview tests.

## Browser (gui-check server, port 8811, generation `20261202T030831Z-2d0ea5c7c5`)

`01_compact_pref_query.jpg`: compact preference query, 5,912 eligible of 65,405, 187 ms, 26-point
Pareto front after filters, CMA and BO rows in one exact ranking. `02_bo_detail.jpg`: a
`bo_study:scalar` horn's own curves with the corridor, recorded freestanding scope, solver SHA, the
folded package-folder duplicate and the study attempt with its model prediction labelled *not
measured*. `03_zero_match_relaxations.jpg`: W<=20 returns nothing and explains which single
constraint would admit how many (nothing widened). Also exercised: compare tray (3 horns overlaid),
proposals panel (1,167 / 31 / 12 / 2), manifest export (200), refusals (400 inverted corridor,
duplicate field, bad boolean, unknown method `EGO`; 404 for a vanished generation). No console errors.


## features-v1: response-derived acoustics (2026-12-02, late)

Generation `20261202T041828Z-9eea76d0b9`. Decisions: ADR section 11. Raw numbers:
`bench_features.json` (this folder).

```text
features: 49,222 representative responses, status ok 49,222, first derivation 324.24 s (4 CPU workers),
          rebuild 146.66 s with 49,222 cached / 0 recomputed; snapshot load 1.69 s, RSS 447 MB
conventions (ranked distance/source key): 10 m normal 22,898 | 2 m normal 13,455 | 2 m source_motion
          absent (inferred normal) 12,818 | 2 m axial 50 | 8 m normal 1; impedance convention identical
fleet bins 1,465,771: legacy vs main-lobe >1 deg 0.51 % | detached lobe > -6 dB 0.46 % | censored 5.66 %
corridor 1-8 kHz H60-90 V40-60, band share >= 0.9: legacy 1,053 = main-lobe 1,053, 0 with detached lobe
```

```text
query (15 warm reps)                               p50 ms  p95 ms  eligible  ranked
compact pref, main lobe, 2 m (zero match + relax)   479.5   483.8         0       0
compact pref, main lobe, 10 m (zero match + relax)  486.6   495.1         0       0
smooth narrowing, DI slope target 3 dB/dec, 2 m     224.7   227.5     26323   10457
CD, DI slope target 0 + DI mean target 10, 2 m      225.8   227.2     26323   10472
loading first, onset <= 700 Hz, normal source       161.7   163.0      9972    9972
corridor main lobe, all distances (warning case)    114.1   116.1      1053    1053
```

Tests: `tests/test_explorer.py tests/test_explorer_size_backfill.py tests/test_bo_pareto.py
tests/test_v11_evidence_ledger.py tests/test_gui_elites_catalog.py tests/test_gui_views_elites.py
tests/test_gui.py tests/test_gui_empty_checkout.py tests/test_gui_discovery.py -m "not slow and not gpu"`
junit **169 tests, 0 failures, 0 errors, 0 skipped**. New cases use format-true `response.npz`
fixtures written by `solve/cache.py::save_response`: detached lobe (legacy passes, main lobe fails,
-6 dB lobe limit excludes), censored determinate vs indeterminate, loading onset vs the
`acoustic_v2._sustained_onset` oracle (300 random cases), two-sided target mode, Pareto refusal for
direction-less axes, mixed-distance warning and filter, inferred source-motion label, fake response
-> `unreadable` (never zeros).

Browser (gui-check, port 8811): `04_compact_mainlobe_detail.jpg` - Compact-home preset now on
main-lobe width with the -6 dB lobe limit (5,754 eligible, 172 ms, mixed-distance warning shown);
detail shows the main-lobe overlay, full-sphere DI and Re(z)/(rho c) with the 0.7 reference, and a
derived loading onset of 1,763 Hz equal to the horn's stored `f_load_hz`. Smooth-narrowing,
Loading-first and CD presets were exercised without refusals or console errors.

## 3D preview in the detail view (2026-12-02)

`GET /api/explorer/mesh?key=&gen=` resolves only keys published in the pinned generation
(`query.mesh_locator`, path kept inside `runs/`, stored `mesh.msh` required) and returns the existing
read-only `gui/data.py::mesh_surface_at` payload decimated to at most 6,000 triangles; the GUI feeds it
to the run pages' own `view3d.js::init3d`, lazily on opening a horn, disposing the previous scene.
Measured: reader p50 0.04 s / max 0.09 s at 4,000 tris (~100 kB); click-to-canvas 0.58 s in the
browser; screen, verify (27-203 ms) and Bayesian study-package horns (5,618 tris) all preview; rapid
switching through 5 horns leaves one live canvas; unknown/escaping keys -> 404.
`05_detail_3d_preview.jpg`. Tests: Explorer + GUI suites junit 124 / 0 / 0 / 0.

## Pipeline P0-P2: links, Horn page, launchpad (2026-12-02)

Plan and status: `docs/plan/HORN_EXPLORER_PIPELINE_PLAN_2026-12-02.md` section 6.

```text
links (real snapshot, real resolver): own run 49,202 | mirror 0 | none 20 (metric_bo_canary, 5 levels deep)
horn page: click-to-fully-loaded 0.43 s (3D + isobars + parameters); design payload 0.07 s
launchpad drafts on real horns: OSSE CMA horn 7c052c039612 -> 4/4 checks, 9 searched knobs;
  Bayesian horn 29ebfa225ea2 -> 4/4 checks, 6 searched knobs, r0_mm/a0_deg frozen at the horn's
  own values (the study varied them although the run snapshot lists them frozen)
browser: Prepare 3.1 s on a cold server (imports), edit a_deg 55-65 + Re-check round-trips into
  the YAML, Save -> examples/explorer/gcurve__osse_b1w_v4__from_7c052c039612.yaml + lineage,
  preview "hornlab-search search --config ... --budget 120"; Verify preview
  "hornlab-search verify --run ... --designs 7c052c039612". Launch NOT pressed; the saved test
  setup was deleted afterwards.
tests: Explorer + neighbours + GUI suites junit 176 / 0 / 0 / 0
```

Screenshots: `06_horn_page_top.jpg`, `07_horn_page_isobars.jpg`, `08_launchpad_saved_preview.jpg`.

## P4 plain-language pass (2026-12-02)

```text
fresh server: first /api/explorer/meta 11.4 s -> 0.98 s after background snapshot warm-up
guided start -> cards: 0.32 s to 50 cards; every visible thumbnail painted (0 "no stored mesh")
keyboard: Tab to a card + Enter opens its Horn page; Table/Pictures toggle keeps the query
phone (375 px): results/questions above the expert form, scrollWidth == innerWidth (no overflow)
bug found and fixed: UI-only URL fields (view, horn) were sent to the strict query API -> 400
tests: junit 176 / 0 / 0 / 0
```

Screenshots: `09_guided_start.jpg`, `10_picture_cards.jpg`, `11_guided_phone.jpg`.

## P3 explore / Bayesian hand-offs (2026-12-02)

```text
launchpad sweep (135 real horns, 8 per method x family group, 15 s): pass = bo_study OSSE, cma_me
  FREEFORM/OSSE, search_cma FREEFORM(7/8)/ICW/OSSE/R-OSSE, search_cma_strict OSSE, study OSSE, unknown OSSE,
  verification OSSE(7/8)/R-OSSE; refused with plain reasons = directional sculpt, ATH reference,
  fixed-candidate lanes (config cannot drive a search), frozen single-config verify runs (nothing
  varies), generator horns without recorded knobs / not rebuildable exactly (launchpad_sweep.json)
real study builder: _read_task(spec.task) -> examples/explorer/<name>__bayes.yaml + .brief.yaml, v4
drafts after the server's start-up minute: 0.09-0.24 s; first draft right after a restart 11 s
  (was 22 s before pre-importing the generator stack in the warm-up thread)
browser: all four buttons; Explore draft algorithm cma_me; Bayes draft 6/6 checks with policy picker
  and no budget; special-purpose horn shows the plain refusal; Save/Launch/Create-study NOT pressed
tests: junit 182 / 0 / 0 / 0
```
