# E6 throat relief correction

The driver-up photo shows the outside of a nearly straight neck. The dark area above the opening in the front-facing photo is consistent with a localized recess in the top wall and its counterpart in the bottom wall. The freestanding horn’s bright opening looks rounder than in the orange-frame reference. Neither photo fixes the inner depth or radius. This comparison treats the upper and lower recesses and the left and right pinch as independent.

The earlier V14/V21/V26 experiment kept a near-conical V entry by drawing the inner wall toward the bore. The corrected cases move the inner wall **outward** in the two V sectors, with smooth rounded boundaries and a circular source ring. They hold the outer V shell, the E6 mouth return and the 45° diagonal. The peak V relief is at z = 17.5 mm with nominal axial support from 4.5 to 30.5 mm. The dimensions are test values and the recess is part of the bore surface.

| Case | Peak V relief | H waist radius | Mesh triangles |
|---|---:|---:|---:|
| E6 replay | 0 mm | 11.70 mm | 8,068 |
| V_scoop_1 | 1.0 mm | 11.70 mm | 8,076 |
| V_scoop_1p6 | 1.6 mm | 11.70 mm | 8,088 |
| V_scoop_1p6_H_soft | 1.6 mm | 13.67 mm | 7,846 |

All three variants used the pinned mesher at the same nominal 8 kHz, EPW 6 and 0.50 throat scale. The inner and outer source rings and mouth return are exactly preserved in the grids. The soft-H case lifts the inward wall locally and offsets its H exterior from the new H profile. The V shell is held to make the recess a change in interior shape and local wall thickness.

The independent 17-meridian mesh audit found minimum sampled shell gaps of 2.031, 1.444 and 1.445 mm. All occurred on V, with zero crossings on the sampled cuts and a passing round source and topology check in each mesh. E6 measured 2.685 mm under the same sampling. The deeper scoops need a full shell check for a fabrication decision. The GPU draft for the inward-neck variants stayed staged and no acoustic runs launched. [Mesh section audit](../../../runs/directional_sculpt_relief_2026-11-28/sectional_comparison.log)

## Reproduce

```powershell
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:HORNLAB_GPU_LOCK='refuse'
.venv/Scripts/python.exe -B tools/geometry/directional_sculpt_relief.py examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml runs/directional_sculpt_v3_2026-11-28_r2/E6_replay --out runs/directional_sculpt_relief_2026-11-28
```

The selected relief, neck, v3 and fidelity tests passed.

```text
.....................                                                    [100%]
21 passed in 5.59s
```

[Photo and corrected mesh comparisons](../../../scratch/directional_sculpt_relief_render_2026-11-28/vneck_owner_reference.png) · [Cases and measured geometry](../../../runs/directional_sculpt_relief_2026-11-28/manifest.json) · [Held inward-neck experiment](../directional_sculpt_vneck_2026-11-28/README.md)
