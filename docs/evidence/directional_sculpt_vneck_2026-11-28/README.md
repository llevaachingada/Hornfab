# E6 vertical throat transition

2026-11-28 | HornLab Windows checkout | CPU geometry and a held CUDA screen draft.

The new photo shows a nearly straight exterior neck below the driver and a compact upper throat shadow from the front. The initial interpretation motivated a short near-conical V entry followed by a concentrated shoulder. The owner identified the front feature as an outward relief. The V-neck variants move the inner wall inward relative to E6, so their GPU draft was held before launch.

[Owner photo and actual mesh views](../../../scratch/directional_sculpt_vneck_render_2026-11-28/vneck_owner_reference.png) · [Common-scale mesh views](../../../scratch/directional_sculpt_vneck_render_2026-11-28/vneck_contact_sheet.png) · [H/V sections through the actual meshes](../../../scratch/directional_sculpt_vneck_render_2026-11-28/vneck_throat_sections_final.png)

## Geometry

The 2° vertical cone opens from the existing 36 mm source circle. A quintic shoulder joins the cone and the dense E6 profile with matching value, slope and curvature. The angular blend begins at 67.5° and reaches its full strength at 90°. The original H and diagonal rows through 67.5°, the source ring, the downstream inner grid and both lip return grids match the archived E6 rows exactly. The outer wall is recomputed from the modified meridians. [SciPy polynomial endpoint construction](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.BPoly.from_derivatives.html)

The table reports the analytic maximum tangent angle from the horn axis during the V shoulder, and the maximum section area loss relative to E6 at the same axial depth. The shoulder lengths vary with the neck lengths, so the pilot measures the combined transition.

| Case | Straight V length | Rejoins E6 at | Peak V angle | Max section area loss | Mesh triangles |
|---|---:|---:|---:|---:|---:|
| V14 | 14 mm | 36 mm | 26.87° | 3.21% | 8,058 |
| V21 | 21 mm | 45 mm | 32.25° | 4.50% | 8,080 |
| V26 | 26 mm | 54 mm | 34.72° | 5.36% | 8,057 |

V26 comes closest visually in the driver-up view and makes the shoulder at the front easiest to see. V21 shows the same feature with less area change. The sampled H waist is 11.70 mm radius for all three, and the emitted-grid axial source occlusion remains 8.19%. The area minimum remains at the source. Visual selection and acoustic screening address separate questions.

## Reproduction

```powershell
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'
$env:VECLIB_MAXIMUM_THREADS='1'
$env:HORNLAB_GPU_LOCK='refuse'
.venv/Scripts/python.exe -B tools/geometry/directional_sculpt_vneck.py examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml runs/directional_sculpt_v3_2026-11-28_r2/E6_replay --out runs/directional_sculpt_vneck_2026-11-28
.venv/Scripts/python.exe -B -m pytest -o addopts='' -p no:cacheprovider -q tests/test_directional_sculpt_v2.py tests/test_directional_sculpt_v3.py tests/test_directional_sculpt_v3_fidelity.py tests/test_directional_sculpt_vneck.py
```

```text
..................................                                       [100%]
34 passed in 7.96s
```

The CPU build used the pinned mesher at 8 kHz, EPW 6 and throat scale 0.50 for every case. All three accepted meshes passed the 36 mm source fit and the topology audit. Their source area agreed within 0.00010 mm². The V21 and V26 source cap retessellated from 208 full-cap triangles to 195, so finer meshes are needed before attributing small response differences to the geometry. [Case manifest](../../../runs/directional_sculpt_vneck_2026-11-28/manifest.json) · [Source and topology audit](../../../runs/directional_sculpt_vneck_2026-11-28/source_topology_audit.log)
