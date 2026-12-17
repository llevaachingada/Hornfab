# S5 cabinet-width variants — tool half (CPU only)

Status 2026-12-11: **two narrow cabinet surfaces built, cached and audited; one mesh-only half
build proven. No solve has been run, so no acoustic or product claim is made.**

Scope: plan §11 OD-4 — the 14-inch limit is for the **horn**; the cabinet is as narrow as the
woofer allows. This is a variant set (`12in_narrow`, `10in_narrow`), not a size/product-box
policy and not a change to `12in`, `10in`, `HORNLAB_SPEAKER_BOX`, the frequency grid or any scored
path.

Files: `hornlab_search/system/speaker_solve.py` (`BOXES` entries), this evidence directory
(`s5_solve_variant.py`, `s5_scratch/FAV-001__12in_narrow/`). Cached cabinet surfaces are under
`system_runs/two_way_library/cabinets/{12in_narrow,10in_narrow}/exterior.msh`.

## 1. Clearance arithmetic (the number actually justified)

Frame ODs are the driver mounting-flange outside diameters: **315.2 mm** for the 12-inch
(12PR300-class; cutout 283.0 mm, so the frame itself carries `(315.2 − 283.0)/2 = 16.1 mm` of
flange land per side) and **261.0 mm** for the 10-inch (10PR320: cutout 230.0 mm, `15.5 mm` of
flange land per side; `tests/system/test_woofer_seed.py:189` records the 261 mm OD). Wall = 18 mm
each side; height 620 mm and depth 420 mm are unchanged from the base boxes. The width
arithmetic is:

| box | external width | − 2 × wall (18 mm) | = internal width | − frame OD | = total side land | ÷ 2 = land per side | outer margin (frame to outer wall) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `12in_narrow` | 372.0 mm | 36.0 | **336.0 mm** | 315.2 | **20.8 mm** | **10.4 mm** | 28.4 mm |
| `10in_narrow` | 345.0 mm | 36.0 | **309.0 mm** | 261.0 | **48.0 mm** | **24.0 mm** | 42.0 mm |

Written out for the tight case:

```text
12in_narrow: 372.0 - 18.0 - 315.2 - 18.0 = 20.8 mm total -> 10.4 mm per side
10in_narrow: 345.0 - 18.0 - 261.0 - 18.0 = 48.0 mm total -> 24.0 mm per side
```

**10.4 mm per side is the number justified for `12in_narrow`.** This is the full land between the
frame OD and the inner wall; the driver/port surfaces themselves are unchanged (below). The
Boundary Lab 3.0 mm constant (`hornlab_search/system/boundarylab/motor_map.py:101`) is a
*moving-surface* clearance on the Sd-equivalent diameter (radius 130.25 mm for the 12-inch), not
a frame-land rule, so it is not used to inflate the 10.4 mm. No repo constant fixes a minimum
frame land; 10.4 mm is a stated design choice for a normal gasket/rebate land. **If a specific
gasket or rebate needs more than 10.4 mm per side outside the frame OD, 0.372 m is refused and the
box must grow.**

**Inherited vertical caveat (not a width result):** with the 261.0 mm 10-inch frame at the
existing `driver_y = 179 mm` in the 620 mm-high box, the frame top is
`310 − 179 − 130.5 = 0.5 mm` from the top edge. This is unchanged by the width variant and is
outside this task; it must be resolved (height or driver_y) before a 10-inch build. The 12-inch
vertical margin is `310 − 140 − 157.6 = 12.4 mm`; its frame bottom is at `−17.6 mm` and the port
top at `−89 mm`, so driver/port separation is 71.4 mm. Neither width changes height.

The narrow width does **not** alter the driver or port surfaces: triangle areas are identical to
the base box (12-inch driver `0.05737287444083869 m²`, port `0.005992611442200837 m²`; 10-inch
driver `0.039113765108784115 m²`, same port). Only the wall area changes, by the width difference
times the perimeter, which is why the wall tag area drops from 1.3352115783 to 1.2353715783 m²
(12-inch) and 1.3538106538 to 1.1978106538 m² (10-inch).

## 2. Cabinet audit (same table as the S1 12in/10in audit)

Built through the existing Boundary Lab path (`speaker_solve.cabinet_mesh`, CPU only; 24.4 s and
20.4 s). Full → half:

| box | full nodes / tris | half nodes / tris | min triangle quality | area error | free edges | free edge max \|x\| | non-manifold |
|---|---:|---:|---:|---:|---:|---:|---:|
| `12in_narrow` | 8729 / 17454 | **4542 / 8829** | 0.452414 | 0.000410 % | 253 | 0.0 | 0 |
| `10in_narrow` | 8392 / 16780 | **4232 / 8271** | 0.571008 | 0.000334 % | 191 | 0.0 | 0 |

Exact audit lines:

```text
12in_narrow: full 8729 nodes/17454 tris -> half 4542/8829; min_quality=0.452414 area_error_pct=0.000410 free_edges=253 free_max_abs_x=0.0e+00 non_manifold=0 boundary_degree_two=True duplicate_plane_nodes=0 signed_volume=0.048073894
10in_narrow: full 8392 nodes/16780 tris -> half 4232/8271; min_quality=0.571008 area_error_pct=0.000334 free_edges=191 free_max_abs_x=0.0e+00 non_manifold=0 boundary_degree_two=True duplicate_plane_nodes=0 signed_volume=0.044683002
```

`check_half_surface` accepts both: every free edge lies on `x = 0`, boundary nodes form closed
degree-2 loops, there is no non-manifold edge and no duplicate symmetry-plane node, and signed
volume is positive (outward normals). Bboxes confirm the widths: `x ∈ [0, 0.186]` (372 mm) and
`x ∈ [0, 0.1725]` (345 mm). Cabinet half tag counts before the merge remap are
`12in_narrow` `{2: 8074, 3: 557, 4: 198}` and `10in_narrow` `{2: 7671, 3: 402, 4: 198}`;
after the merge remap (wall 2 → 1) the full half build on `12in_narrow` has
`{1: 14944, 2: 36, 3: 557, 4: 198}` (throat 2 is the horn half).

## 3. Mesh-only half build, FAV-001 on `12in_narrow`

`resolve_case(system_runs/two_way_library/cases/FAV-001__12in/case.json, "12in")` →
`build_installed(..., box="12in_narrow", out=docs/evidence/campaign_rev6_2026-12-12/speaker/s5_scratch/FAV-001__12in_narrow,
half=True)`. No `solve_installed` call; no `fields.npz` was written.

```text
design 4140768780f0 box 12in_narrow width_m 0.372
points 8078 triangles 15735 unknowns 8078 quadrants 14 symmetry yz
tags {'1': 14944, '2': 36, '3': 557, '4': 198}
mesh_sha256 44559dd1ebecc6fdcd49ad476ae8bebccd6521fe12bc49665683a5bd7ae303c8
cabinet_audit {'nodes': 4542, 'triangles': 8829, 'min_quality': 0.45241359157280103, 'area_error_pct': 0.00040994508272914937, 'free_edges': 253, 'free_edge_max_abs_x': 0.0, 'non_manifold_edges': 0, 'boundary_node_degree_two': True, 'duplicate_symmetry_nodes': 0, 'signed_volume_m3': 0.0480738939458994}
horn_audit {'nodes': 3536, 'triangles': 6906, 'free_edges': 164, 'free_edge_max_abs_x': 0.0, 'non_manifold_edges': 0, 'boundary_node_degree_two': True}
merged_audit {'nodes': 8078, 'triangles': 15735, 'free_edges': 417, 'free_edge_max_abs_x': 0.0, 'non_manifold_edges': 0, 'boundary_node_degree_two': True}
```

The merged half has 417 free edges = 253 (narrow cabinet) + 164 (horn), all exactly on `x = 0`;
8,078 expected unknowns versus 15,637 for the equivalent full two-component mesh (6,908 horn +
8,729 cabinet nodes), a 1.936× reduction. The horn EPW here is the source config's **6.0**. For
the exact future command below (`--horn-epw 8`, the EPW8 horn / EPW6 cabinet campaign policy) the
same build gives **8,882 points / 17,325 triangles** (horn half 4,340 + cabinet 4,542), so expect
~8,882 unknowns in the queued solves; the EPW6 path proof above is 8,078. Both are half meshes
with quadrants `14` and symmetry `yz`.

## 4. Exact future solve invocation (one fresh process per case)

Helper: `docs/evidence/campaign_rev6_2026-12-12/speaker/s5_solve_variant.py`. It builds the half
model, prints the audit summary, and performs **one** installed solve at the 28-point grid with
the standard observation (10 m, 73 angles, 2048-point balloon, tags 2/3/4, fused CUDA, GMRES
1e-5, `HORNLAB_GPU_LOCK=refuse`). It writes `mesh.msh`, `case.json` and `fields.npz` into
`--out`; it makes no acoustic claim.

`12in_narrow` (FAV-001 example; substitute any S5 design case.json):

```powershell
$env:HORNLAB_GPU_LOCK="refuse"
.venv\Scripts\python.exe docs\evidence\campaign_rev6_2026-12-12\speaker\s5_solve_variant.py `
  --case system_runs\two_way_library\cases\FAV-001__12in\case.json `
  --box 12in_narrow --horn-epw 8 `
  --out system_runs\two_way_library\cases\FAV-001__12in_narrow
```

`10in_narrow`:

```powershell
$env:HORNLAB_GPU_LOCK="refuse"
.venv\Scripts\python.exe docs\evidence\campaign_rev6_2026-12-12\speaker\s5_solve_variant.py `
  --case system_runs\two_way_library\cases\FAV-001__10in\case.json `
  --box 10in_narrow --horn-epw 8 `
  --out system_runs\two_way_library\cases\FAV-001__10in_narrow
```

`--horn-epw 8` is the installed campaign policy; omit it to use the source run's own `mesh.epw`.
`--mesh-only` performs the CPU build/audit without a GPU call. If the output directory already
holds a solved `fields.npz`, the helper skips it. Run the copy of the script inside the runtime
folder when queueing from a detached runtime (the usual §5.1 rule).

## 5. Tests

Command and real tail (the 21 pre-existing tests plus 4 new S5 tests = 25):

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
.venv\Scripts\python.exe -m pytest tests/test_rev6_speaker_solve.py -q -p no:cacheprovider
.........................                                                [100%]
```

New tests: `test_narrow_box_definitions_leave_base_boxes_unchanged` (keys, widths, every
non-width parameter equal to the base, base values pinned), `test_narrow_cabinet_mesh_path_and_half_audit`
(both boxes, exact full/half counts, width, driver/port area invariance, all half-audit
invariants) and `test_build_installed_on_narrow_box_mesh_only` (FAV-001 on `12in_narrow`, 8078/15735,
merged audit, and explicitly no `fields.npz`). The S3 sanity file also passes unchanged:
`tests/test_rev6_speaker_fitness.py` → `.................. [100%]` (18).

## 6. No acoustic claim

**No solve has been run for either variant.** The cabinet surfaces are geometry, the half audits
are mesh integrity, and the mesh-only build proves the path. No SPL, directivity, loading,
crossover, efficiency or "better speaker" claim is made, and none should be inferred from the
narrower baffle until a stored field is scored under the same policy.
