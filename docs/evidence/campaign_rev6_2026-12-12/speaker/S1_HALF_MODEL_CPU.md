# S1 — installed half-model solve: CPU acceptance and GPU handoff

Status 2026-12-11: **S1 CPU work complete; GPU accuracy comparison NOT RUN** (no GPU slot booked
yet). This file records the evidence for acceptance items (a) and (b), the exact (c) invocation,
and the physical limits of the half model.

Work order: Rev 6.2 §6.S row S1 (`docs/plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md`
lines 185-197), pinned decisions 1-9 from the parent.

## Files

| File | Role |
|---|---|
| `hornlab_search/system/speaker_solve.py` | **new**: full/half build, merge, halve, mirrors, grids, `build_installed`, resolver, `solve_installed` |
| `tools/system/two_way_library.py` | facade: imports the algorithms; keeps the CLI and the mutable `LIBRARY`/`EPW`/`favorites` handles |
| `tools/system/speaker_solve_parity.py` | **new**: one-fresh-process-per-case CPU identity + audit + ONE GPU solve + stored-full comparison |
| `tests/test_rev6_speaker_solve.py` | **new**: 21 tests (CPU + native mesher); output below |
| `docs/evidence/campaign_rev6_2026-12-12/speaker/s1_cpu_audit.py` | **new**: CPU evidence script reproduced below |

Read (bounded): plan §3.1/§6.S/§9; `tools/system/two_way_library.py` (all 268 lines);
`docs/evidence/queue_audit_2026-12-11/review_scripts/halve_cabinet_prototype.py`;
`hornlab_search/mesh/sizing.py` lines 1-40; `hornlab_search/solve/beat.py` lines 1-70 and 720-789;
`hornlab_search/types.py` MeshResult/SolveSpec/ObservationSpec; `horn_full_domain.discover_asset`;
`config.load_config`/`mesh_spec`; the stored case records and fields listed below.

## Pinned decisions as implemented

1. Half quadrants **`"14"`**, symmetry **`"yz"`**, both from
   `hornlab_search.mesh.sizing.SYMMETRY_PLANE` (`speaker_solve.HALF_QUADRANTS` /
   `HALF_SYMMETRY_PLANE`; a module-load guard refuses a different mapping).
2. Horn half = the stored quarter mesh (`quadrants="1"`, same `mesh_spec("screen", cfg)` route,
   `epw=cfg.mesh.epw`, `f_max_hz=4000`) mirrored in **y only** (`mirror_y`, one-axis
   `mirror_axis`). `mirror_quarter` is untouched and still the full-model path.
3. Cabinet half = the prototype's `halve(points, tris, tags, snap_m=0.004)` copied into
   `speaker_solve.py`; the prototype file is not modified. Audit numbers rechecked below.
4. Merge order/tags/shift as today: cabinet wall 2 -> 1, driver 3, port 4, horn throat 2; horn
   centred on top, front edge at `z = 0`, `GAP_M = 0.020`.
5. `installed_frequencies()` = 28 points (list below); `frequencies()` (51-point stored grid) is
   unchanged and still used by the stored full-model path.
6. Observation identical to the stored solves: 10 m, 73 angles, 2048-point balloon, tags
   `[2, 3, 4]`, `cuda_fused`, `gmres_tol=1e-5`, GPU lock policy `refuse`.
7. `build_installed(design, cfg, box, out_dir, *, half=True)` accepts any `Design`+`Config`;
   `resolve_case` accepts a FAVORITES id, `(run_dir, design_hash)`, a stored `case.json`, or an
   unambiguous bare 12-hex hash. Non-zero `pose_offset_mm` is refused (the builder implements
   only the centred pose).
8. `solve_installed(..., backend=None, manage_worker=True)` keeps the fresh-process path
   (`install_handlers` -> `get_backend` -> `warm` -> solve -> `detach`) as the default; a search
   process can pass an already-warm backend and `manage_worker=False`.
9. Full-model bytes unchanged: both stored cases rebuild to the stored `mesh.msh` sha256 exactly.

## (a) Full-model hash parity — PASS

Command (real output from `s1_cpu_audit.py`; work dir
`C:\Users\hunte\AppData\Local\Temp\s1_cpu_audit_lc6gu4e0`).  The LEAD-500 rebuild uses that
case's recorded `cabinet_mesh_path` (the EPW 6 campaign copy); the FAV-001 record has no cabinet
path, so the library EPW 6 cabinet is used:

```text
FAV-001__12in: resolved 20261120T084006Z-screen-fc4e18/4140768780f0 epw=6
  full rebuild: points=16214 triangles=32420 sha=cd0c0867ef594ee8912cb0f884ddbaf1434ba3bc046c392b6170f83157c4abce stored_sha=cd0c0867ef594ee8912cb0f884ddbaf1434ba3bc046c392b6170f83157c4abce MATCH=True
LEAD-500__12in: resolved 20261210T081511Z-screen-cb8e6f/04d3561b8b20 epw=8
  full rebuild: points=15770 triangles=31532 sha=2eb5f2e6f447183c4d3fc526bf4eedc57c977ad6027d3dc23213097bcaa423b8 stored_sha=2eb5f2e6f447183c4d3fc526bf4eedc57c977ad6027d3dc23213097bcaa423b8 MATCH=True
```

Independent facade check (the exact `installed_campaign.py` flow: mutable `LIBRARY`, `EPW=8` for
the horn, monkeypatched `favorites`; output from the probe):

```text
facade EPW8 build 2eb5f2e6f447183c4d3fc526bf4eedc57c977ad6027d3dc23213097bcaa423b8
stored EPW8 case   2eb5f2e6f447183c4d3fc526bf4eedc57c977ad6027d3dc23213097bcaa423b8
MATCH True
```

The in-suite gates are
`test_full_model_rebuild_reproduces_stored_mesh_sha[FAV-001__12in]`,
`...[LEAD-500__12in]`, `test_tool_build_path_still_writes_stored_bytes`, and
`test_tool_epw8_staging_flow_matches_stored_leader` (all PASS).

## (b) Half-mesh audit — PASS

Cabinet halving (the prototype's recorded quantities, rechecked):

```text
cabinet 12in: full 9306 nodes/18608 tris -> half 4709/9223; min_quality=0.442735 area_error_pct=0.000381 free_edges=193 free_max_abs_x=0.0e+00 non_manifold=0 boundary_degree_two=True duplicate_plane_nodes=0 signed_volume=0.054323494
cabinet 10in: full 9345 nodes/18686 tris -> half 4733/9268; min_quality=0.442735 area_error_pct=0.000297 free_edges=196 free_max_abs_x=0.0e+00 non_manifold=0 boundary_degree_two=True duplicate_plane_nodes=0 signed_volume=0.054448002
```

This reproduces the prototype's 4709/9306 and 4733/9345 nodes, 0.44 minimum quality, < 0.001 %
area error, every free edge on `x = 0`, and no non-manifold edge. The merged half model
additionally passes `check_half_surface` as a whole (two disconnected components, free edges
164 + 193 = 357 for FAV-001; 152 + 193 = 345 for LEAD-500; all `|x| = 0`).

Model sizes and expected unknowns:

| Case | policy | full nodes / tris | half nodes / tris | expected unknowns | dof reduction |
|---|---|---:|---:|---:|---:|
| FAV-001__12in | horn EPW 6 / cabinet EPW 6 | 16214 / 32420 | 8245 / 16129 | 16214 -> 8245 | 1.967x |
| FAV-001__10in | horn EPW 6 / cabinet EPW 6 | 16253 / 32498 | 8269 / 16174 | 16253 -> 8269 | 1.966x |
| LEAD-500__12in | horn EPW 8 / cabinet EPW 6 | 15770 / 31532 | 8017 / 15685 | 15770 -> 8017 | 1.967x |

Full half-model lines from the audit:

```text
FAV-001__12in: resolved 20261120T084006Z-screen-fc4e18/4140768780f0 epw=6
  half: points=8245 (full 16214, ratio 1.967x) triangles=16129 (full 32420, ratio 2.010x) quadrants=14 symmetry=yz
  half tags {'1': 15338, '2': 36, '3': 557, '4': 198}
  half horn audit: nodes=3536 tris=6906 free_edges=164 free_max_abs_x=0.0e+00 non_manifold=0 boundary_degree_two=True min_quality=0.132278 signed_volume=0.000520567
  half cabinet audit: nodes=4709 tris=9223 min_quality=0.442735 area_error_pct=0.000381 free_edges=193 free_max_abs_x=0.0e+00 non_manifold=0 boundary_degree_two=True duplicate_plane_nodes=0 signed_volume=0.054323494
  expected unknowns before/after: 16214 -> 8245 (dof reduction 1.967x)
LEAD-500__12in: resolved 20261210T081511Z-screen-cb8e6f/04d3561b8b20 epw=8
  half: points=8017 (full 15770, ratio 1.967x) triangles=15685 (full 31532, ratio 2.010x) quadrants=14 symmetry=yz
  half tags {'1': 14878, '2': 52, '3': 557, '4': 198}
  half horn audit: nodes=3308 tris=6462 free_edges=152 free_max_abs_x=0.0e+00 non_manifold=0 boundary_degree_two=True min_quality=0.158446 signed_volume=0.000351042
  half cabinet audit: nodes=4709 tris=9223 min_quality=0.442735 area_error_pct=0.000381 free_edges=193 free_max_abs_x=0.0e+00 non_manifold=0 boundary_degree_two=True duplicate_plane_nodes=0 signed_volume=0.054323494
  expected unknowns before/after: 15770 -> 8017 (dof reduction 1.967x)
FAV-001__10in: half points=8269 triangles=16174 cabinet nodes=4733 tris=9268 area_error_pct=0.000297 free_max_abs_x=0.0e+00 non_manifold=0
```

Note: the **horn** half's minimum triangle quality (0.132 / 0.158) is inherited unchanged from
the stored full horn mesh; it is not the cabinet's 0.44 and is not a defect introduced by the
y-mirror. The 0.44 figure is the cabinet audit only.

## Frequency grid (pinned decision 5) — 28 points

```text
installed_frequencies count=28
[300.0, 400.0, 500.0, 600.0, 635.678, 673.477, 713.524, 755.953, 800.904, 848.528, 898.984, 952.441, 1009.076, 1069.078, 1132.649, 1200.0, 1271.356, 1346.954, 1427.049, 1511.905, 1600.0, 2000.0, 2244.924, 2519.842, 2828.427, 3174.802, 3563.595, 4000.0]
```

Construction: 300/400/500 exact; 1/12-octave anchored at 600 Hz through 1511.905 Hz plus the
1600 Hz endpoint inclusive (18 points); 1/6-octave 2000-4000 Hz inclusive (7 points). The stored
full grid remains 51 points, last 4031.747 Hz.

## (c) GPU accuracy comparison — script ready, NOT RUN

One GPU solve per case, one fresh process per case, from the main checkout:

```powershell
$env:HORNLAB_GPU_LOCK="refuse"
.venv\Scripts\python.exe tools/system/speaker_solve_parity.py run --case FAV-001__12in
.venv\Scripts\python.exe tools/system/speaker_solve_parity.py run --case LEAD-500__12in
```

Each process: resolves the case, rebuilds and checks the FULL-model sha (CPU), audits the half
mesh, performs **one** GPU solve of the half model at `installed_frequencies()`, compares against
the stored full solve, and writes
`docs/evidence/campaign_rev6_2026-12-12/speaker/parity/<case>.json`.

Acceptance thresholds (the pinned S1 values, not data-derived): on-axis <= 0.3 dB, RMS within
+-60 deg <= 0.5 dB, -6 dB beamwidth <= 1.5 deg, per driver and plane, over 300-4000 Hz. The
summary also reports the same maxima excluding 300 Hz because the stored full grid is
third-octave between 251.984 and 317.48 Hz (the one interpolation-risk point); 400 and 1600 Hz are
exact stored-grid hits.

Expected GPU cost (**inferred**, not measured): the stored full solves took 435.1 s / 391.3 s for
51 frequencies at ~16k dofs. The half models are ~8.2k / 8.0k dofs and 28 frequencies; the script
reports the measured seconds, dof ratio and full/half time ratio. Do not quote a time until it
runs.

## Physical soundness of the half model

Supported: the 12in/10in library cabinet is mirror-symmetric about `x = 0` (driver and port are
offset in **y only**), the horn is centred (`x = 0`), and the observation frame origin lies on
`x = 0`. The installed solver maps `symmetry_plane="yz"` to BEAT's `x` mirror and requires the
positive-x fundamental domain (`hornlab_beat_bem/config.py:104`, `:686-696`; Julia
`validate_symmetry_fundamental_domain!` rejects `x < -tol`). Source-tag areas are doubled by the
solver for `x` symmetry (`hornlab_beat_bem/sweep.py:55`, `:307-310`), so `tag_areas_m2` is a
full-domain area; the mesh tag triangle counts are half, as expected.

Not sound / refused:
- Any non-zero `pose_offset_mm` (all `pose_x*` research cases) is refused by `resolve_case`; a
  left-right half cannot represent a horn translated off the symmetry plane, and the builder
  implements only the centred pose. A posed case needs the full model or a declared symmetry.
- A future cabinet whose driver, port or walls are not symmetric about `x = 0` would make this
  half model physically wrong even if `halve` still produces a clean open surface. The audit
  checks the cut, not the generator's symmetry; that assumption is stated, not proven by the
  solve.
- The model still contains no air inside the box, no cone breakup, no surround and no
  compression driver; a half-model match to the full BEM field is not a measurement claim.

## Tests

Exact command (thread caps from `AGENTS.md`):

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
.venv\Scripts\python.exe -m pytest tests/test_rev6_speaker_solve.py -q -p no:cacheprovider
```

Real output:

```text
.....................                                                    [100%]
```

21 tests: 16 CPU-only (grid, y-only mirror, synthetic cube halving, real cabinet audit,
quadrants/flag guard, resolver incl. ambiguity and posed-case refusal, interface defaults, tool
facade delegation, parity comparison on synthetic data, and the (c) comparison pipeline fed back
the real stored field as an exact self-match) and 5 native mesher gates (two full-model
sha rebuilds, tool build, EPW8 staging flow, half counts for both boxes). No skips on this
checkout; `native` is applied by `tests/conftest.py` from `requires_mesher`, never a manual skip.

## Remaining gaps

- (c) has not run: no GPU slot; accuracy and seconds are unmeasured.
- The GPU run must use the main checkout (`C:/Users/hunte/Hrns/hornlab-search`) so the summary
  lands in the evidence tree; a detached runtime copy would put it inside the runtime.
- Full-model identity was tested at 12in (both mesh policies) and half counts at 12in + 10in for
  FAV-001; the acceptance pins one stored case per mesh policy (both 12in), so no 10in LEAD
  rebuild was required.
- The half model's `source_motion="axial"` and per-unit-acceleration basis are inherited from
  the stored full path; no new acoustic claim is made here.
