# WP3 — ABEC cross-solver validation: executed (M1 + M2)

2026-12-01. The GPU lane freed after `night9` finished; the two admitted Stage A solves were run
with the standard `gpu_lock` and `worker.warm/shutdown` hygiene, no competing job. This note records
the conversion, the execution and the results.

## Results

| Quantity | 400–1 k | 1–8 k | 8–16 k |
|---|---|---|---|
| M1 (archived 914-dof mesh) impedance \|dz\| RMS | 0.0008 | 0.0074 | 0.0068 |
| M1 H polar RMS vs ABEC (dB) | 0.010 | 0.268 | 1.528 |
| M2 (dense 4 526-dof native mesh) H polar RMS vs ABEC (dB) | 0.019 | 0.264 | 1.553 |
| M2−M1 H polar RMS (dB) | 0.016 | 0.047 | 0.382 |

- Impedance: at 400 Hz ours `0.00572+0.15738j` vs ABEC `0.00571+0.15692j` (conjugate convention);
  RMS 0.006, max 0.028 (3.5 % relative) over 400–16 000 Hz.
- The H polar agrees to <0.3 dB up to 8 kHz on the identical coarse mesh; the 8–16 kHz divergence
  (RMS 1.53 dB, max 9.9 dB at 16 kHz) is **not** our mesher's discretisation: our own refinement
  changes the HF polar by only 0.38 dB RMS. It is a solver-formulation / coarse-mesh sensitivity on
  the 914-node mesh, which is not converged at 16 kHz.
- Absolute axis SPL carries a ≈−78.7 dB reference-convention offset; the normalised polar is the
  valid comparison. No DI (no full balloon; the archived DI is not a substitute).
- Runtime: M1 17.7 s (914 dofs), M2 55.6 s (4 526 dofs); VRAM baseline 855–891 MiB, no OOM.

Outputs: `abec/m1_hornfab/`, `abec/m2_hornfab_dense/`, `abec/m1_comparison.{json,png}`,
`abec/m2_comparison.json`, `abec/m2_convergence.png`.

## Archived project facts (verified)

Path: `reference/ath_benchmark_2026-11-30/FORUM_2026-11-30/extracted/Tritonia-M-rev2-sample/Tritonia-M-rev2-sample/`.

- `config.txt` says `Ath version V2025-07` (not 2025-08); it contains `Mesh.Enclosure`.
- `ABEC_FreeStanding/Tritonia-M-rev2-sample.msh`: gmsh ASCII **MSH 2.2**, **914 nodes / 1 721
  triangles**, mm, quarter domain, tag 1 `SD1G0` (1 702 tris, 115 287.56 mm², **horn wall +
  enclosure**), tag 2 `SD1D1001` (19 tris, 125.40 mm², source cap). No `I*` infinite-baffle tag.
- `solving.txt`: `Sym=xy`; `SubDomain=1 ElType=Exterior`; driven `SD1D1001`, `DrvGroup=1001`;
  `f1=400 f2=16000 NumFrequencies=40 Abscissa=log MeshFrequency=1000`.
- `observation.txt`: `DrvType=Acceleration; Value=1.0`; normalised complex radiation impedance;
  H (`Inclination=0`) and V (`Inclination=270`) polars, `PolarRange=0,180,37`, `Distance=2m`,
  `NormalizingAngle=10`.
- `Results/polars.txt` is already normalised at 10° (0.000 at that index for every frequency);
  `polars_norm.txt` differs by a per-frequency offset. Neither is absolute SPL.

The directory name `ABEC_FreeStanding` does **not** mean the geometry lacks an enclosure: the
resolved config and the mesh both contain it. Mounting identity is "free-standing with the author
enclosure", not "bare horn".

## Conversion (done)

`abec/Tritonia-M-rev2-sample_m.msh`: the archived mesh scaled to **metres** and written as MSH 2.2
(`write_msh`), 914 nodes / 1 721 triangles, tags preserved. `abec/m1_plan.json` records the SHA256s,
the 400–16 000 Hz / 40-point log grid, 2 m distance, 37 angles, 10° normalisation, source tag 2,
wall tag 1, `quadrants="1"` (`Sym=xy`) and unit normal acceleration.

Source/phasor note: ABEC drives **unit acceleration**, which is exactly HornFab's native drive. The
`hornfab_side.from_response` conversion to the Boundary-Lab velocity basis (+20·log10(2πf)) must
**not** be applied when comparing to these ABEC acceleration results; compare in the acceleration
basis, and conjugate only for the impedance (`conj(z_throat)`).

## Dry-run admission (done)

```
solve_reference(..., mesh_path=abec/Tritonia-M-rev2-sample_m.msh, quadrants="1",
                freqs_hz=<40-point log grid>, angle_count=37, distance_m=2.0, dry_run=True)
-> est_dof 914, est_solve_minutes 0.024 (estimate only), bbox 0.177 x 0.165 x 0.200 m
```

The 914-node mesh is admitted but is **coarse for a 16 kHz claim**; M2 must refine it.

## Commands to run when the GPU lane is free (coordinated, not by this lane)

```powershell
# 0. confirm idle, do not clear a live lock
.venv\Scripts\python.exe tools/night_status.py --since-hours 6
# 1. M1: same physical mesh, same source/symmetry/frequency/observation
.venv\Scripts\python.exe -m hornlab_search.compare.cli ...   # or the ab-bl wrapper used by the lane
# 2. M2: refine from the authoritative geometry (Ath surface / native build) at two mesh levels
# 3. compare: radimp Re/Im, axis SPL, H/V polars, DI (balloon only), error vs frequency
```

## Experiment M1/M2 definitions

- **M1 (same mesh)**: archived mesh, `quadrants="1"`, 400–16 000 Hz 40-point log grid, unit
  acceleration on `SD1D1001`, H/V 2 m at 37 angles, 10° normalisation. Compare normalised impedance
  Re/Im, normalised H/V polars and axis response to `Results/radimp.txt`, `polars.txt`.
- **M2 (mesh-converged)**: refine from the authoritative geometry at two levels; compare
  (1) original mesh HornFab vs original mesh ABEC, (2) original mesh HornFab vs refined HornFab,
  (3) refined geometry/acoustic convergence. The archived ABEC response is **not** assumed converged.

## Budget (from the owner's WP7)

Stage A: ≤2 new 40-frequency solves (80 frequency solutions), subject to mesh admission. M1 uses one;
the second is reserved for the first refined level. Further refinement falls under Stage C.

## Execution record

The lock was free after `night9_compact_w08_2026-11-30` finished (21:56:02). `hornlab-search gpu-clean`
reported no project Julia/BEAT processes (VRAM 916 MiB desktop baseline). M1 ran in 17.7 s and M2 in
55.6 s under `HORNLAB_GPU_LOCK=refuse`, each with `gpu_lock` and `worker.warm`/`shutdown(verify=True)`;
no competing solve and no lock left behind. Stage B/C remain unrun.
