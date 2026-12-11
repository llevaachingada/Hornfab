# Placement geometry frontier — dedea434 and Home A/B (2026-12-10)

Phase 4.5 (WP7a 7a-8): **CPU-only, geometry-only** baseline frontier for the dedea434 horn
and the two Home compact designs. No BEM, no solver, no mesh generation, no GPU. The
runbook's Phase 4 is CPU; the live campaign's GPU lane was never touched.

Produced by [`frontier.py`](frontier.py) (this directory) using the vendored fixtures
`tests/system/fixtures/placement/` (D-06, owner-approved ~1.3 MB) and the committed
12PR300 geometry record. Raw rows: [`frontier.json`](frontier.json) (203,545 bytes).

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
.venv\Scripts\python.exe docs/evidence/placement_frontier_2026-12-10/frontier.py
# wrote docs/evidence/placement_frontier_2026-12-10/frontier.json
# dedea434 v1 10.6 s / v2 58.3 s; HOME-A v1 18.4 s / v2 75.4 s; HOME-B v1 15.5 s / v2 63.3 s (43 rows each)
```

## Inputs (all declared, no invented values)

| Item | Value | Source |
|---|---|---|
| Cabinet | 420 × 620 × 420 mm, wall 18 mm | recorded `assembly_1` stage plan (dedea434) and `two_way_library` 12in cabinet |
| Woofer | FaitalPRO 12PR300, frame OD 315.2 mm, cutout 283 mm, depth 140.6 mm, Xmax 4.92 mm | `examples/systems/driver_geometry/faitalpro_12pr300.yaml` + `driver_ts` |
| Woofer centre `y_w` | 140.0 mm (legal max 149.4 mm) | WP7a dossier A/B/X reference (12-inch frame at y=140) |
| Policy | `geometry_first_placement_v1`, c_req 3.0 mm, P_fwd 0 mm, digest `228a98ed82ca9e4a` | close-out D-06 |
| Compression driver / motor / surround / mass | **absent** | owner D1; F1 records `geometry_proxy`, F2–F4 are UNPROVEN |
| Horns | dedea434 `mesh.msh` (byte copy, sha256 `9b4057c2…`), Home A/B npz (points/triangles, source sha in `MANIFEST.json`) | `tests/system/fixtures/placement/` |

## 1. Dossier replay (WP7a root-cause row 6)

Home A/B at the dossier depths, `y_w` 140 mm, cabinet-only. `dy` is the analytic vertex
bound (`assembly_pose.min_legal_dy_mm`, c_req = 3 mm). The v1 values reproduce the
published clearance columns; v2 is the exact additive distance.

| Design | dz (mm) | dy (mm) | s_y (mm) | v1 clearance (mm) | v2 clearance (mm) | v2 − v1 (mm) |
|---|---:|---:|---:|---:|---:|---:|
| HOME-A | −100 | 360.046 | 220.046 | 3.8003 | **2.6257** | −1.1747 |
| HOME-A | −50 | 342.205 | 202.205 | 3.7568 | **3.4730** | −0.2839 |
| HOME-A | 0 | 333.998 | 193.998 | 3.0000 | **2.9381** | −0.0619 |
| HOME-B | −100 | 368.302 | 228.302 | 3.6507 | **2.5128** | −1.1379 |
| HOME-B | −50 | 343.120 | 203.120 | 3.0442 | **2.0996** | −0.9447 |
| HOME-B | 0 | 333.998 | 193.998 | 3.0000 | **2.9414** | −0.0586 |

Reproduction check against the controlling design (`WP7A_PLACEMENT_REGRESSION_PLAN.md`
root-cause row 6): spacings A 220.046/202.205/193.998 vs 220.05/202.21/194.00; B
228.302/203.120/193.998 vs 228.30/203.12/194.00; clearances A 3.8003/3.7568/3.0000
vs 3.8/3.757/3.0; B 3.6507/3.0442/3.0000 vs 3.651/3.044/3.0. The v2 values match the
published *upper* bounds (A dz −100 ≤ 2.629 → 2.6257; B dz −50 ≤ 2.101 → 2.0996).

**All six A/B dossier poses are below c_req = 3.0 mm under the exact v2.** The dossier's
"7 of 9" came from a 3 mm interior sampling of A/B/X; every sampled value is an upper
bound on the exact minimum, so an exact check can only move a pose downward. The ninth
pose (X) is not vendored here; the task scopes the fixtures to dedea434 + Home A/B.

Second v1 defect found while implementing v2: `_closest_segment_segment` returns the
second witness point as `p2 + d2 * s` (segment 1's parameter applied to segment 2)
instead of `t`, so the v1 edge-to-edge term can also overstate a gap. v1 is frozen for
replay; v2 carries the corrected helper (`_closest_segment_segment_v2`) in its own edge
term. This is why v1 reports 3.000 mm on a pose whose true gap is 2.725 mm (the WP7a
repro) even before the missing face-pair classes are added.

## 2. Geometry frontier (v1 vs v2, cabinet only, y_w = 140 mm)

Every 10 mm of signed depth from the cabinet rear bound (dz = −417 mm) to dz = 0 (mouth
139.87 / 269.61 / 270.27 mm forward of the baffle). 43 rows per design; ledger 0. This is
the **geometry-only** frontier (WP7a 7a-8); the forward poses are fixed-pose controls
under policy v1 (P_fwd = 0), not product-admissible poses.

| Design | dz | v1 dy | v1 clr | v2 dy | v2 clr | Δdy | v2 s_y |
|---|---:|---:|---:|---:|---:|---:|---:|
| dedea434 | −417 | 429.673 | 3.0000 | 429.673 | 3.0000 | 0.0000 | 289.673 |
| dedea434 | −267 | 429.673 | 3.0000 | 429.673 | 3.0000 | 0.0000 | 289.673 |
| dedea434 | −167 | 429.673 | 3.0000 | 429.673 | 3.0000 | 0.0000 | 289.673 |
| dedea434 | −117 | 375.411 | 3.0403 | 375.568 | 3.0004 | 0.1574 | 235.568 |
| dedea434 | −67 | 343.686 | 3.0040 | 344.290 | 3.0021 | 0.6040 | 204.290 |
| dedea434 | 0 | 328.674 | 3.0000 | 328.952 | 3.0012 | 0.2782 | 188.952 |
| HOME-A | −417 | 469.861 | 3.0000 | 469.861 | 3.0000 | 0.0000 | 329.861 |
| HOME-A | −267 | 469.861 | 3.0000 | 469.861 | 3.0000 | 0.0000 | 329.861 |
| HOME-A | −167 | 400.257 | 3.0003 | 400.353 | 3.0027 | 0.0967 | 260.353 |
| HOME-A | −117 | 367.517 | 3.0057 | 369.043 | 3.0025 | 1.5263 | 229.043 |
| HOME-A | −67 | 346.668 | 3.0000 | 346.933 | 3.0062 | 0.2650 | 206.933 |
| HOME-A | 0 | 333.998 | 3.0000 | 334.067 | 3.0066 | 0.0685 | 194.067 |
| HOME-B | −417 | 483.275 | 3.0000 | 483.275 | 3.0000 | 0.0000 | 343.275 |
| HOME-B | −267 | 483.275 | 3.0000 | 483.275 | 3.0000 | 0.0000 | 343.275 |
| HOME-B | −167 | 483.275 | 3.0000 | 483.275 | 3.0000 | 0.0000 | 343.275 |
| HOME-B | −117 | 380.202 | 3.0052 | 380.228 | 3.0045 | 0.0259 | 240.228 |
| HOME-B | −67 | 350.246 | 3.0059 | 351.006 | 3.0040 | 0.7601 | 211.006 |
| HOME-B | 0 | 333.998 | 3.0000 | 334.064 | 3.0071 | 0.0657 | 194.064 |

`clr` is the cabinet's exact min distance at the row's `dy_min`.

Summary (43 rows per design):

| Design | rows where v2 dy > v1 dy | max Δdy (mm) | at dz (mm) | min s_y v1 | min s_y v2 |
|---|---:|---:|---:|---:|---:|
| dedea434 | 14 | 1.145 | −127 | 188.674 | 188.952 |
| HOME-A | 22 | 2.605 | −137 | 193.998 | 194.067 |
| HOME-B | 17 | 2.244 | −137 | 193.998 | 194.064 |

The shrink is concentrated where the mouth lip is just off the cabinet top (dz −137…−117
for Home A/B, −127 for dedea434): the v1 vertex/edge scan overstates the gap by up to
2.6 mm there. At the rearward rows (mouth far behind) the binding feature is a horn
vertex, so v1 and v2 agree exactly.

## 3. Policy-v1 frontier (P_fwd = 0, mouth flush or recessed)

`dz ≤ −z_max` (dedea434 −139.874, HOME-A −269.610, HOME-B −270.274), dz down to −417 mm,
10 mm grid, cabinet only.

| Design | dz bounds (mm) | rows | dy v1 | dy v2 | s_y | clearance |
|---|---|---:|---:|---:|---:|---|
| dedea434 | −417 … −139.874 | 29 | 429.673 flat | 429.673 flat | 289.673 | 3.000 |
| HOME-A | −417 … −269.610 | 16 | 469.861 flat | 469.861 flat | 329.861 | 3.000 |
| HOME-B | −417 … −270.274 | 16 | 483.275 flat | 483.275 flat | 343.275 | 3.000 |

**Finding.** Under policy v1 every horn vertex is behind the baffle, so the analytic
vertex bound is the global minimum-y vertex and `dy_min` is flat in `dz`; v1 and v2 are
identical for these designs at `y_w = 140 mm`. The exact-v2 shrink does not change the
policy-admissible frontier here; it changes the **forward/fixed-pose geometry** (section
1) and the near-top rows of the geometry-only frontier (section 2). Reporting that is
the point: a v2 "shrink" cannot be claimed where the binding feature is a vertex.

## 4. Frame-inclusive v2 rows (declared frame prism, selected depths)

`include_frame=True` adds the woofer frame as a circumscribed 32-gon prism (frame OD
315.2 mm, depth 140.6 mm, sagitta 0.34 mm). Cabinet-only rows still present; F2–F4 are
UNPROVEN because surround height, driver mass and compression-driver geometry are absent
(owner D1). The candidates are labelled `refused`; this is not product admission.

| Design | dz | dy | s_y | cabinet | frame | F1 | F2/F3/F4 | status |
|---|---:|---:|---:|---:|---:|---|---|---|
| dedea434 | −417 | 429.673 | 289.673 | 3.000 | 50.000 | PASS | UNPROVEN | refused |
| dedea434 | −200 | 429.673 | 289.673 | 3.000 | 16.344 | PASS | UNPROVEN | refused |
| dedea434 | −100 | 361.031 | 221.031 | 3.000 | 12.990 | PASS | UNPROVEN | refused |
| dedea434 | 0 | 328.952 | 188.952 | 3.001 | 15.353 | PASS | UNPROVEN | refused |
| HOME-A | −417 | 469.861 | 329.861 | 3.000 | 12.833 | PASS | UNPROVEN | refused |
| HOME-A | −200 | 431.943 | 291.943 | 5.792 | 9.399 | PASS | UNPROVEN | refused |
| HOME-A | −100 | 360.465 | 220.465 | 3.003 | 14.195 | PASS | UNPROVEN | refused |
| HOME-A | 0 | 334.067 | 194.067 | 3.007 | 3.000 | PASS | UNPROVEN | refused |

One HOME-A row (dz = −300) is in the ledger: the whole-horn bracket is not feasible with
the frame prism at that depth; it is kept, not dropped.

## What this evidence cannot support

- **No acoustic claim.** Geometry only; no BEM, polar, crossover, phase or delay number.
  The spacing is `|y_h − y_w|`, a geometric proxy, not a phase centre; `d/λ` at 900 Hz is
  a pilot scale, not a prediction of the null (WP7a section 3.2 / R-13).
- **No product admission.** F2 (cone keep-out height, front-port rule), F3 (support/COM)
  and F4 (excursion) are UNPROVEN on the real designs; the candidates are `refused`. The
  frame is a solid circumscribed prism, not the real frame ring (the cutout is not
  subtracted) and the motor / compression-driver / adaptor are not modelled.
- **No 3 mm convergence claim.** c_req = 3.0 mm is the D-06 policy value; near-gap BEM
  convergence may force a larger value (WP7a risk list, OPEN).
- **One `y_w` slice.** The report fixes `y_w = 140 mm` to compare with the dossier; the
  full `(dz, y_w)` frontier is computed by the code but not reported here.
- **No X design.** The fixtures are dedea434 + Home A/B (task scope); X is not vendored.
- **The policy-v1 flatness is a property of P_fwd = 0**, not a claim that every depth is
  acoustically equivalent.

## Test evidence for this phase

```text
# focused Phase 4 suite (placement + the vendored-clearance file)
.venv\Scripts\python.exe -m pytest tests/system/placement tests/system/test_clearance.py -p no:cacheprovider --tb=no -q --junitxml=runs/junit/placement_phase4_2026-12-10.xml
EXIT=0
junit: 62 tests, 0 failures, 0 errors, 0 skipped, 87.734 s

# adjacent owners of the two touched production modules
.venv\Scripts\python.exe -m pytest tests/system/test_assembly_pose.py tests/system/test_crossover_study.py tests/system/test_crossover_metrics.py tests/system/test_dsp_complex.py tests/system/test_placement_oracle.py -p no:cacheprovider --tb=short -q --junitxml=runs/junit/placement_adjacent_2026-12-10.xml
EXIT=0
junit: 97 tests, 0 failures, 0 errors, 0 skipped, 6.032 s

# mutation harness (inside the focused suite)
runs/junit/placement_mutation_matrix.json: {"mutants": 8, "survivors": [], "killed": 8}
```

The phase-seed sign test was written first and failed with the old seed: three failures,
e.g. `assert 0.15000000000000002 == -0.15 ± 1.0e-09` and
`assert 0.5285714285714288 == -0.5285714285714286 ± 1.0e-09`; after the one-line sign fix
the file is 5 passed. The clearance v2 tests were written before the implementation and
failed on the missing functions (14 failed, 1 skipped on the first run); after v2 they
pass (30 tests in the two clearance files).

## Files

Production:
- `hornlab_search/system/boundarylab/collision.py` — additive `triangle_surface_box_distance_v2`,
  `exact_triangle_box_v2` and the corrected segment helper; v1 byte-identical.
- `hornlab_search/system/placement/{__init__,contract,feasibility,frontier}.py` — new.
- `hornlab_search/system/crossover_study.py` — `_phase_alignment_seed` sign only.

Tests / fixtures:
- `tests/system/placement/{test_exact_clearance_v2,test_feasibility,test_frontier,test_policy_record,test_phase_seed_sign,test_mutation_matrix}.py`
- `tests/system/placement/placement_fixtures.py`
- `tests/system/fixtures/placement/` (dedea434 mesh + assembly spec, two BL exteriors +
  specs, Home A/B npz, 12in cabinet npz, `MANIFEST.json`; 1,317,870 bytes)
- `tests/system/test_clearance.py` — vendored-fixture source only; the two
  `gitignored run dir not on disk` skips are **removed** (a missing fixture is now an
  assertion failure, not a skip).
