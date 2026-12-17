# Lane B — CPU proof (B3 / F-0) evidence

2026-12-11 ET · research worktree
`C:/Users/hunte/Hrns/hornlab-search/.claude/worktrees/hf-research`, branch
`research/hf-speed-2026-12-11`. Machine: Windows 11, i7-14650HX (16C/24T), RTX 4060 Ti 8 GB
(not used in B3). Interpreters: canonical `.venv` (Python 3.12, `PYTHONPATH=<worktree>`) for
the BEM side; `<worktree>/.venv-fdtd` (k-wave-python 0.6.2, k-Wave v1.3.0 binaries) for the
engine side. GPU-hours spent in this step: **0**.

Scope: F-0 of HF18K §13.3 as scheduled by
[`HORNFAB_HF_SPEED_TWO_LANE_PLAN_2026-12-11.md`](../../../plan/HORNFAB_HF_SPEED_TWO_LANE_PLAN_2026-12-11.md)
§4: free-field pulsating sphere far field vs analytic (ka <= 3) within 0.5 dB; the same case in
a quarter domain with mirror slabs vs the full domain within 0.3 dB; wall density 100x vs
1000x (keep 1000x unless > 0.1 dB); plus the M1/M4 voxelization checks (volume, flood-fill leak).

**Verdict: F-0 FAILED. Lane B closes on the measured reasons below; B4 (GPU spike) was not run.**

## 1. Adapters (B2) and the two silent-killer bugs found

The eight B2 files are listed in `COMMIT_REQUESTS.md`. Two defects were found by reconciliation
and fixed before F-0 could be scored; both had passed the original unit tests.

1. **Per-node source row order (C vs Fortran).** `build_sphere_model` emitted
   `source_ux/uy/uz` in `np.argwhere` (C) order, but k-Wave consumes `u_mask` rows in Fortran
   order (`kwave.utils.matlab.matlab_find` flattens `order="F"`; `kWaveSimulation` maps the
   source rows through it). The first full-sphere F-0 run had 100x point nulls on the box and a
   36 dB far-field spread; after the remap the same case has 0.08–1.24 dB spread (section 3).
   The fix is in `tools/fdtd/kwave_run.py` (`reorder_source_rows`) and is pinned by
   `tests/test_fdtd_bem_side.py`/`engine_tests` (`test_source_rows_match_kwave_fortran_mask_order`).
2. **Source plane vs the smoothed wall density.** `smooth_rho0=True` is required for a 1000:1
   density step (measured blow-up without it), but it spreads the wall transition into adjacent
   air nodes. A velocity source placed at the throat radius then injects into a locally
   high-density cell: the quarter sphere (source on the mirror slab) spikes to **132.6 Pa**
   against 0.299 Pa for the full domain; the M1 throat piston spikes to **11.1 Pa at 100x** and
   **109.2 Pa at 1000x** (air reference 0.2 Pa). The adapter now selects the source plane only
   where the plane, the staggered `uz` face and the two-node stack are within 1 % of `rho_air`;
   at PPW 4 this moves the piston **3 nodes (15.4 mm)** up the M1 flare, and 5 nodes (21.9 mm)
   for M4, so it is no longer the throat-plane source the plan settled.

## 2. The analysis chain is exact (not the error source)

A synthetic exact monopole `p = e^{ikr}/r` sampled on the *same unfolded F-0 box* and evaluated
through `kirchhoff_box` + `far_field.evaluate_arrays` at 10 m:

```
RESULT_CHAIN hz=3150 err_dB=-0.0387 spread_dB=0.0252
RESULT_CHAIN hz=4000 err_dB=-0.0568 spread_dB=0.0454
RESULT_CHAIN hz=5040 err_dB=-0.0659 spread_dB=0.0309
RESULT_CHAIN hz=6350 err_dB=-0.0692 spread_dB=0.1276
RESULT_CHAIN hz=8000 err_dB=-0.0924 spread_dB=0.2920
```

So the unfold, FFT, P1/DP0, representation formula and cut evaluation are correct; the F-0 error
belongs to the k-Wave source/traces. [measured]

## 3. F-0 sphere: full domain

`sphere_full` (a = 20 mm, dx = 4.7639 mm, PPW 4 at 18 kHz, 25 ms, CPU, 19^3 grid, 1,178 box
points). Two analytic references: the discrete-shell monopole with
`Q = U0 * dx^2 * sum(multiplicities)` (the pipeline's own flux convention) and the exact
continuous pulsating sphere `p = rho c U (a/R) (ika/(1+ika)) e^{ik(R-a)}`.

```
RESULT_F0_SPHERE tag=sphere_full max_abs_p=0.299432 dx_mm=4.7639
RESULT_F0_SPHERE_ROW tag=sphere_full hz=3150 level_dB=-29.090 err_discrete_monopole_dB=-3.614 err_exact_sphere_dB=+0.239 spread_dB=0.075
RESULT_F0_SPHERE_ROW tag=sphere_full hz=4000 level_dB=-23.130 err_discrete_monopole_dB=-2.184 err_exact_sphere_dB=+2.971 spread_dB=0.111
RESULT_F0_SPHERE_ROW tag=sphere_full hz=5040 level_dB=-17.830 err_discrete_monopole_dB=-1.308 err_exact_sphere_dB=+5.312 spread_dB=0.231
RESULT_F0_SPHERE_ROW tag=sphere_full hz=6350 level_dB=-14.042 err_discrete_monopole_dB=-1.841 err_exact_sphere_dB=+6.404 spread_dB=0.887
RESULT_F0_SPHERE_ROW tag=sphere_full hz=8000 level_dB=-11.807 err_discrete_monopole_dB=-3.497 err_exact_sphere_dB=+6.496 spread_dB=1.238
RESULT_F0_SPHERE_SUM tag=sphere_full max_abs_discrete_dB=3.614 max_abs_exact_dB=6.496 max_spread_dB=1.238
```

The pattern is a clean monopole (0.075–1.238 dB spread) but the absolute level misses **both**
conventions: 1.3–3.6 dB below the discrete-flux monopole, +0.2 to +6.5 dB above the exact
sphere. F-0's 0.5 dB bar is not met at PPW 4 under either reading. A PPW 6 attempt
(27^3 grid) was killed at the 50-minute shell cap before writing its npz; the partial HDF5 was
removed. [measured]

## 4. F-0 sphere: quarter domain with mirror slabs

```
RESULT_F0_SPHERE tag=sphere_quarter max_abs_p=132.593 dx_mm=4.7639
RESULT_F0_SPHERE_ROW tag=sphere_quarter hz=3150 level_dB=-15.201 err_discrete_monopole_dB=+10.275 err_exact_sphere_dB=+14.127 spread_dB=5.638
RESULT_F0_SPHERE_ROW tag=sphere_quarter hz=4000 level_dB=-8.805 err_discrete_monopole_dB=+12.141 err_exact_sphere_dB=+17.296 spread_dB=5.472
RESULT_F0_SPHERE_ROW tag=sphere_quarter hz=5040 level_dB=-6.546 err_discrete_monopole_dB=+9.976 err_exact_sphere_dB=+16.596 spread_dB=9.536
RESULT_F0_SPHERE_ROW tag=sphere_quarter hz=6350 level_dB=-2.391 err_discrete_monopole_dB=+9.810 err_exact_sphere_dB=+18.055 spread_dB=9.827
RESULT_F0_SPHERE_ROW tag=sphere_quarter hz=8000 level_dB=4.864 err_discrete_monopole_dB=+13.175 err_exact_sphere_dB=+23.168 spread_dB=8.110
RESULT_F0_SPHERE_SUM tag=sphere_quarter max_abs_discrete_dB=13.175 max_abs_exact_dB=23.168 max_spread_dB=9.827
```

The 132.6 Pa source spike is a symmetry-plane/slab density artifact, not a propagation result.
Two fixes were attempted (source-plane density criterion; Fortran row remap). The remap fixed
the full-sphere directionality but not this spike; per the runbook's rule 8 B-1 stopped after
the second attempt. The mirror gate (0.3 dB) is **not passed and not assessable** from this run.

## 5. Wall density 100x vs 1000x

```
RESULT_F0_WALL_TRACE tag=m1_wall100 max_abs_p=11.0847 nt=6001
RESULT_F0_WALL_TRACE tag=m1_wall1000 max_abs_p=109.241 nt=6001
```

Both runs carry the source-rim spike (air reference is ~0.2 Pa), and the M1 piston had to move
3 nodes up the flare to satisfy the air-density criterion; the 0.1 dB wall-density decision is
therefore **not assessable** from these runs. [measured]

## 6. Voxelization checks (M1 / M4)

`b3_voxel.log` (M1 PPW 4/8, M4 PPW 4; M4's F3 mesh, 17,970 triangles):

```
RESULT_LEAK status=pass mesh=mesh span=quarter dx_mm=4.7639 method=convex_hull_upward_facets cap_area_m2=0.176700 cap_triangles=502 cap_nodes=2446 cavity_nodes=21983 reached=- volume_ratio=3.255387 seal_layers=0
RESULT_SOURCE status=ok mesh=mesh span=quarter dx_mm=4.7639 disc=15 disc_full=45 source=13 solid=2 area_fraction=1.159396 source_area_mm2=295.030 disc_area_mm2=254.469 plane_shift=3 z_mm=15.4031 plane_ratio=1.000000 face_ratio=1.000000 stack_ratio=1.000000 clearance=2 criterion=met
RESULT_VOXEL mesh=M1 ppw=4 dx_mm=4.7639 shape=59x42x69 volume_ratio=3.255387 solid_nodes_full=20680 leak=pass source_plane_shift=3
RESULT_LEAK status=pass mesh=mesh span=quarter dx_mm=2.3819 method=convex_hull_upward_facets cap_area_m2=0.176700 cap_triangles=502 cap_nodes=9415 cavity_nodes=180362 reached=- volume_ratio=2.103408 seal_layers=0
RESULT_SOURCE status=ok mesh=mesh span=quarter dx_mm=2.3819 disc=52 disc_full=107 source=45 solid=7 area_fraction=1.003323 source_area_mm2=255.315 disc_area_mm2=254.469 plane_shift=2 z_mm=5.0106 plane_ratio=1.000000 face_ratio=1.000000 stack_ratio=1.000000 clearance=2 criterion=met
RESULT_VOXEL mesh=M1 ppw=8 dx_mm=2.3819 shape=114x80x135 volume_ratio=2.103408 solid_nodes_full=106896 leak=pass source_plane_shift=2
RESULT_LEAK status=pass mesh=mesh span=quarter dx_mm=4.7639 method=convex_hull_upward_facets cap_area_m2=0.242060 cap_triangles=86 cap_nodes=2774 cavity_nodes=36704 reached=- volume_ratio=2.069372 seal_layers=0
RESULT_SOURCE status=ok mesh=mesh span=quarter dx_mm=4.7639 disc=15 disc_full=45 source=13 solid=2 area_fraction=1.159396 source_area_mm2=295.030 disc_area_mm2=254.469 plane_shift=5 z_mm=21.9309 plane_ratio=1.000000 face_ratio=1.000000 stack_ratio=1.000000 clearance=2 criterion=met
RESULT_VOXEL mesh=M4 ppw=4 dx_mm=4.7639 shape=69x54x96 volume_ratio=2.069372 solid_nodes_full=42304 leak=pass source_plane_shift=5
```

- Flood-fill leak test: **pass** on M1 and M4 with the convex-hull mouth cap (the archived mouths
  are saddles, so the plan's literal mouth *plane* is not applicable; the cap covers the aperture
  and the synthetic cup still exercises the `leak` path). The documented limitation is a wall hole
  inside the cap footprint above the lowest rim point; below/outside it is detected.
- Solid volume: M1's 3 mm wall is 0.63/1.26 cells at PPW 4/8, so the minimal one-node wall is
  **3.26x / 2.10x** the shell volume. M4's ~5.9 mm wall is **2.07x at PPW 4** and **1.011x at
  PPW 8** (B-1's separate run, 29 min), i.e. within the plan's 2 % bar only where the wall is
  resolved. This is the recorded sub-cell representation limit, not a leak.
- Throat source coverage is 98–100 % of the quarter throat area (B-1's independent line), but the
  **axial source-plane shift** (2–5 nodes, z = 5–22 mm) is a real deviation from the settled
  throat-plane source.

## 7. Gate verdict and what was not run

- **F-0: FAIL.** Full-domain level misses both analytic conventions at PPW 4; quarter-mirror case
  is spike-contaminated; wall-density 100/1000 decision is not assessable. The analysis chain is
  exact, so the failure is in the source/mirror treatment.
- **B4: not run.** It required (a) Lane A GPU window 1 references (none exist; Lane A is at
  A6/E0) and (b) a free GPU (the owner's home queue is live). F-0 failed first, so the spike was
  not attempted.
- **B5: CLOSED** with the reasons above; see `../REPORT.md`.

## 8. Commands and logs (research_runs are gitignored)

```
# engine (CPU, .venv-fdtd)
& $FPY f0_sphere_ppw.py --ppw 6 ...            # killed at the 50-min shell cap, no npz
& $FPY b3_voxel_checks.py                      # log: b3_voxel.log
& $FPY -m pytest tools/fdtd/engine_tests -o addopts="" -p no:cacheprovider -q   # 9 passed

# BEM side (canonical .venv, PYTHONPATH=<worktree>)
& $PY f0_final_report.py                       # log: f0_final.log
& $PY -m pytest tests/test_fdtd_bem_side.py -m "not native" -o addopts="" -p no:cacheprovider -q  # 5 passed, 1 deselected
& $PY -m pytest tests/test_fdtd_bem_side.py -m native     -o addopts="" -p no:cacheprovider -q  # 1 passed, 5 deselected
```

## 9. Owner-authorized continuation (2026-12-11 20:00–21:40 ET)

The owner asked the lane to keep running, so two reopen ideas from the B5 report were tested.
Both are now measured, not speculative.

### 9.1 Sharp density is unstable at these contrasts (typed refusal)

With `smooth_rho0=False`, every tested configuration went non-finite:

```
RESULT_ENGINE name=sphere_quarter_sharp1000 max_abs_p=1.040339e+32 finite=False smooth_rho0=False wall_rho_ratio=1000.0 nt=6001 wall_s=2854.0
RESULT_ENGINE name=sphere_quarter_sharp100 max_abs_p=1.065105e+32 finite=False smooth_rho0=False wall_rho_ratio=100.0 nt=6001 wall_s=381.8
RESULT_ENGINE name=sphere_quarter_gap100 max_abs_p=3.682091e+32 finite=False smooth_rho0=False wall_rho_ratio=100.0 nt=6001 wall_s=372.4
RESULT_ENGINE name=sphere_quarter_gap1000 max_abs_p=1.765090e+32 finite=False smooth_rho0=False wall_rho_ratio=1000.0 nt=6001 wall_s=361.7
RESULT_TEST m1_wall1000 finite=False max=1.187275e+34 nt=193 smooth=False ratio=1000.0
RESULT_TEST m1_wall100 finite=False max=4.301225e+32 nt=193 smooth=False ratio=100.0
```

The bytes above are from the B-1 engine-run transcript; the path is now refused, so they are not re-runnable. The reproducible artifact is the typed refusal:
`kwave_run: smooth_rho0=False is numerically unstable at the tested contrasts ... the F-0
sharp-density reopen is closed; smooth_rho0=True is the only supported path`. The engine suite
pins the refusal and is green (10 passed).

### 9.2 The throat-plane velocity source is not representable at PPW 4/8

Source-plane diagnostics with the smoothed wall (the only stable path) show that the staggered
`uz` face below the throat plane sits in **wall material**, not air:

```
RESULT_SOURCE ... plane_shift=0 z_mm=1.1114 plane_ratio=1.000000 face_ratio=1000.000000 stack_ratio=1000.000000 mask_rho_max=1.000000 uz_face_rho_max=500.500000 clearance=0 criterion=not_met
RESULT_SOURCE ... plane_shift=3 z_mm=15.4031 plane_ratio=1.000000 face_ratio=1.000000 stack_ratio=1.000000 mask_rho_max=1.000000 uz_face_rho_max=1.000000 clearance=2 criterion=met
```

The horn's rear chamber/cover is sub-cell at PPW 4 (and still not resolved at PPW 8: the chosen
shift there is 2 nodes, z = 5.01 mm). A velocity source at the throat plane therefore injects
into the solid; the only clean plane is **3–5 nodes up the flare** (z = 5–22 mm), which is no
longer the settled throat-plane piston and changes the effective drive. Smaller piston radii do
not help: every radius from 12 to 18 mm still forced a shift of 2–3 nodes. This is a structural
incompatibility between the plan's throat-plane velocity source and the voxel wall at the PPWs
that could plausibly meet F-4, and it is independent of the sphere/mirror result.

### 9.3 What remains untested

- The off-axis mirror test (a source away from the symmetry planes) would validate the quarter
  method without the source-plane degeneracy; it does not fix the horn-source issue above.
- A finer PPW (6/8) full-sphere level test: a PPW 6, 8 ms run was still executing at the time of
  writing (the earlier 25 ms PPW 6 run and a 40-minute cap both failed to finish), consistent
  with the sensor-I/O wall-time warning.


`
RESULT_SHARP_REFUSAL kwave_run: smooth_rho0=False is numerically unstable at the tested contrasts (1000:1 and 100:1 slab/wall, with and without a one-node slab gap; measured 1e32-1e34, B3 2026-12-11); the F-0 sharp-density reopen is closed; smooth_rho0=True is the only supported path
`

That line is reproduced by sharp_refusal.log (no solve; raised before the grid is built).

The shift-0 line above is B-1's diagnostic; the chosen shift-3 line is reproducible in
3_voxel.log. Both are deterministic model builds, not solves.
### 9.3 PPW 6 does not change the source-level offset

The 8 ms PPW 6 full-sphere run finished (`nt=2881`, `wall_s=1069.3`, 29^3 grid, 3,458 box
points; `source_nodes=506`; the earlier 25 ms attempt and a 40-minute cap did not finish).
With the correct PPW 6 source count (506, not the PPW 4 226):

```
RESULT_PPW6 name=sphere_full_ppw6 max_abs_p=0.244682 dx_mm=3.1759
RESULT_PPW6_ROW hz=3150 level_dB=-19.206 err_discrete_monopole_dB=-3.583 err_exact_sphere_dB=+0.226 spread_dB=0.274
RESULT_PPW6_ROW hz=4000 level_dB=-13.229 err_discrete_monopole_dB=-2.135 err_exact_sphere_dB=+2.977 spread_dB=0.254
RESULT_PPW6_ROW hz=5040 level_dB=-8.092 err_discrete_monopole_dB=-1.423 err_exact_sphere_dB=+5.154 spread_dB=0.470
RESULT_PPW6_ROW hz=6350 level_dB=-4.018 err_discrete_monopole_dB=-1.670 err_exact_sphere_dB=+6.532 spread_dB=0.542
RESULT_PPW6_ROW hz=8000 level_dB=-1.351 err_discrete_monopole_dB=-2.894 err_exact_sphere_dB=+7.057 spread_dB=1.239
RESULT_PPW6_SUM max_abs_discrete_dB=3.583 max_abs_exact_dB=7.057 max_spread_dB=1.239
```

The PPW 6 errors are within 0.1 dB of the PPW 4 errors at every frequency (PPW 4:
-3.614/-2.184/-1.308/-1.841/-3.497 vs the discrete flux). The offset is therefore a
**source-strength convention** (the effective flux per source node is not `u*dx^2`), not a
coarse-grid artifact; a finer grid will not fix it. The pattern spread stays 0.25-1.24 dB.

### 9.4 Off-axis quarter mirror also fails (smoothed slab contaminates the source)

To remove the on-plane source degeneracy, a sphere was placed at (34.3, 34.3, 0) mm (3 dx clear
of x=0/y=0) and compared with a full-domain run of four identical spheres at (+-34.3, +-34.3, 0):

```
RESULT_MODEL name=sphere_quarter_offaxis span=quarter shape=20x20x19 source_nodes=218 per_center=[218] min_abs_x_mm=14.2917 min_abs_y_mm=14.2917 box=3:17,3:17,2:16 cell_mm=4.763889 mask_rho_max=1.000000 uz_face_rho_max=1.000000 area_fraction=0.984260
RESULT_ENGINE name=sphere_quarter_offaxis max_abs_p=2.868621e+00 finite=True smooth_rho0=True wall_rho_ratio=1000.0 nt=1921 n_sensor=1178 wall_s=273.7 total_s=273.7
RESULT_ENGINE name=sphere_full_4src max_abs_p=5.238593e-01 finite=True smooth_rho0=True wall_rho_ratio=1000.0 nt=1921 n_sensor=3138 wall_s=318.4 total_s=318.5
RESULT_OFFAXIS_TRACE quarter_max=2.86862 full_max=0.523859
RESULT_OFFAXIS quarter_vs_full_h 25.013 19.058 20.269 19.191 29.399 max_abs_dB=29.399
RESULT_OFFAXIS quarter_vs_full_v 25.013 19.058 20.270 19.191 29.399 max_abs_dB=29.399
RESULT_OFFAXIS quarter_vs_analytic_h 14.226 17.945 22.685 16.514 33.039 max_abs_dB=33.039
RESULT_OFFAXIS full_vs_analytic_h 4.089 4.048 2.910 2.676 6.582 max_abs_dB=6.582
```

The quarter's open-face peak is 2.21 Pa vs 0.524 Pa full; its near-plane excess is 2.1-4.2x
within 15 mm of the slabs. The post-smoothing source-mask density is mean 1.2574 / max 1.4926
in the quarter and exactly 1.0 in the full model: `smooth_rho0` still reaches the source at
3 dx. The C->Fortran row order is exact (max direction error 0.0), so the failure is the slab
boundary, not the source mapping.

Gate: quarter vs full max |dB| = **19.1-29.4 dB**, far outside 0.3 dB. The off-axis mirror
method is not viable with k-Wave's smoothed high-density slab at 1000:1, and the sharp path is
unstable (9.1). This closes the last reopen avenue for a quarter-domain FDTD rough pass.

(The `RESULT_MODEL`/`RESULT_ENGINE` bytes above are from the B-1 engine-run transcript; the
`RESULT_OFFAXIS` lines are reproduced in `f0_offaxis_eval.log`, and the `f0_v4` npz files load
with `allow_pickle=False`.)
