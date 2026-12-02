# HF16K symmetry-plane mesh failures (Track B screen 2) - 2026-12-01

Three of the six `hf16k_trackb_b2_2026-12-01` configs never reached the solver. This records the bytes, which knob sets
are affected, what was checked, and the rule that follows. No solve was re-run for this note (CPU mesh only).
[measured-here, geometry only]

## Exact bytes (`runs/nights/hf16k_trackb_b2_2026-12-01_runner_stdout.log`)

```
run FAILED: invalid_geometry: mesh build failed: 1 non-sliver triangle(s) lie entirely in the y=0 symmetry plane;
the geometry is defective (output: C:\Users\hunte\Hrns\hornlab-search\runs\20261201T220833Z-screen-df428b)
[hf16k_trackb__tb2_d55_vm8_p3__s0] exit=1 evals=1 best_J=n/a status=failed note=exit code 1; peak 1073 MiB
```
```
run FAILED: invalid_geometry: mesh build failed: 1 non-sliver triangle(s) lie entirely in the y=0 symmetry plane;
the geometry is defective (output: C:\Users\hunte\Hrns\hornlab-search\runs\20261201T220912Z-screen-662408)
[hf16k_trackb__tb2_d55_k35__s0] exit=1 ... peak 1073 MiB
```
```
run FAILED: invalid_geometry: mesh build failed: 2 non-sliver triangle(s) lie entirely in the y=0 symmetry plane;
the geometry is defective (output: C:\Users\hunte\Hrns\hornlab-search\runs\20261201T220951Z-screen-d9f549)
[hf16k_trackb__tb2_d55_p8__s0] exit=1 ... peak 1073 MiB
```

Peak 1073 MiB = mesh only, no solve. A dry-run of the night did **not** catch it; the real run fails ~20 s after start.

## Affected knob sets (all on the d55 body, realised w/d 0.55)

| arm | generator difference vs d55 | realised | result |
|---|---|---|---|
| d55_vm8_p3 | a0 pinch pow 3 **and** dV -8 (realised dV -14) | waist z 28.25, aspect 2.04 | mesh failure (1 triangle) |
| d55_k35 | kernel `k` 3.5 | waist z 33.75, aspect 2.53 | mesh failure (1 triangle) |
| d55_p8 | a0 pinch `pow` 8 | waist z 28.25, radius min 9.9 mm | mesh failure (2 triangles) |
| d55_p3 (built) | pinch pow 3 only | waist z 28.25 | solved |
| d55 (screen 1, built) | pinch pow 4 | waist z 28.25 | solved |
| d55_vm8 (built) | dV -8 only | waist z 28.25 | solved |

So `pow` 3 alone and `dV` -8 alone build, but their **combination** does not; `k` 3.5 alone breaks it; `pow` 8 alone
breaks it. It is not one knob with one threshold.

## What was checked

1. **CPU reproduction**: `tools/shape_check.py` on `hf16k_trackb__tb2_d55_p8__s0` returns
   `NO ... MESH FAILED: GeometryInvalidError: mesh build failed: 2 non-sliver triangle(s) lie entirely in the y=0
   symmetry plane` - the same defect, without the GPU. The guard is therefore usable before queueing.
2. **Constant-z sections** (49 meridians, the builder's own `sections()` path, z 0-150 mm): every arm has positive radii
   (min 9.9 mm at the waist) and a finite spacing between the first two meridian rows in y (0.325-0.327 mm), so no row
   collapses onto the H plane in the *forward* wall. The forward sections do not expose the defect.
3. **One positive lead**: the `k35` sections have a genuine H-meridian dimple, `min(r(psi<20 deg) - r(0)) = -0.85 mm`,
   i.e. the wall widens before it narrows going away from the H plane. `p8` and the building `p3` do not show it (their
   outer meridians end before z 150 mm, so the probe is NaN there).
4. The model is a **mirrored quarter** (`quadrants: '1'`, snap axes x and y), so the flagged patch is on the mirrored
   boundary; the return/rolled region (z > 150 mm, not covered by the constant-z probe) is the remaining candidate.

## Conclusion

- The defect is real geometry, reproducible on the CPU, and specific to the near-H wall at steep a0 gradients
  (`pow` 8, `k` 3.5) or their combination. The exact station is **not** localised by the section probe; localising it
  needs a mesher-level triangle dump (not done, and not needed for the decision below).
- **Practical rule (now in the 07 handoff pitfalls)**: run `tools/shape_check.py` on every new HF16K config before
  queueing. A night dry-run validates paths and size policy only, and the envelope check happens after meshing.
- The three arms are **abandoned, not repaired**. Raising `a0c` (the usual D-1 workaround) changes the geometry and
  would confound the very question they were queued for (n, k), and Track B's depth axis is already exhausted; the
  position question moved to Track C, where the same mechanism builds cleanly and shows no event
  (`docs/evidence/hf16k_trackC_2026-12-01/`).
- If the n / k axes are ever revisited: build them as a pair (n with k fixed at 2.5, k with n at 4) at `a0c` 12-14,
  shape-check each, and label the start-angle confound.
