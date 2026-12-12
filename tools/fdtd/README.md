# tools/fdtd â€” Lane B k-Wave PSTD spike (HF speed research, 2026-12-11)

Capped spike from `docs/plan/HORNFAB_HF_SPEED_TWO_LANE_PLAN_2026-12-11.md` Â§4.  k-Wave
solves, `trimesh` voxelizes, `hornlab_bempp_bem` computes the far field.  Nothing here
writes a wave-update kernel, a mesher, a gmsh writer or a Green's function.

Two interpreters are used and the data crosses between them as `.npz` files under
`research_runs/hf_speed_2026-12-11/laneB/`:

| Side | Interpreter | Modules |
|---|---|---|
| Engine | `<worktree>/.venv-fdtd/Scripts/python.exe` | `voxelize.py`, `kwave_run.py`, `engine_tests/` |
| BEM | `C:/Users/hunte/Hrns/hornlab-search/.venv/Scripts/python.exe` with `PYTHONPATH=<worktree>` | `kirchhoff_box.py`, `far_field.py`, `to_response.py` |

## Commands

```powershell
$C   = "C:\Users\hunte\Hrns\hornlab-search"
$W   = "$C\.claude\worktrees\hf-research"
$PY  = "$C\.venv\Scripts\python.exe"
$FPY = "$W\.venv-fdtd\Scripts\python.exe"
Set-Location $W
$env:PYTHONPATH = $W

# 1. voxelize (engine side); PPW is points per wavelength at 18 kHz
& $FPY tools\fdtd\voxelize.py --mesh <mesh.msh> --ppw 8 --fmax 18000 --seed 0 `
    --span quarter --out research_runs\hf_speed_2026-12-11\laneB\m1_ppw8_voxel.npz

# 2. k-Wave (engine side); the GPU path takes the canonical lock via research_env.gpu_job
& $FPY tools\fdtd\kwave_run.py --mesh <mesh.msh> --ppw 8 --fmax 18000 --seed 0 `
    --device cpu --out research_runs\hf_speed_2026-12-11\laneB\m1_ppw8_run.npz `
    --data-dir research_runs\hf_speed_2026-12-11\laneB\h5

# 3. unfold + FFT to P1/DP0 (BEM side, pure numpy)
& $PY tools\fdtd\kirchhoff_box.py --run ...\m1_ppw8_run.npz `
    --freqs-hz 8000,8979.7,10079.37,11313.71,12699.21,14254.38,16000,17959.39 `
    --out ...\m1_ppw8_box.npz

# 4. far field at 10 m (BEM side, bempp)
& $PY tools\fdtd\far_field.py --box ...\m1_ppw8_box.npz --distance-m 10 --angle-count 73 `
    --out ...\m1_ppw8_farfield.npz

# 5. Response-shaped cuts + hf_report + per-frequency width deltas
& $PY tools\fdtd\to_response.py --far-field ...\m1_ppw8_farfield.npz `
    --legacy <run>\designs\<hash>\response.npz `
    --reference <laneA>\hf_ext\trial\A\response.npz `
    --reference <laneA>\hf_ext\trial\B\response.npz `
    --epw-a 6 --epw-b 4 --fidelity fdtd_kwave_ppw8 `
    --out ...\m1_ppw8_report.json
```

`--span full` runs a full-domain model with no mirror slabs (the F-0 mirror proof uses it;
there is no unfolding in that mode).

## Conventions (settled by plan Â§4)

* **Medium**: `c = 343 m/s` everywhere; `rho = rho_air` in air, `rho_air * wall_rho_ratio`
  (default 1000) in the wall.  `BonA=None` â†’ the linear k-Wave equations.
* **Density smoothing is required**: a 1000:1 density step is numerically unstable with
  the k-space correction (measured 2026-12-11: `1e33` blow-up without `smooth_rho0`,
  finite with it).  `kwave_run` always sets `smooth_rho0=True`; the asymptotic contrast is
  unchanged.  F-0's 100x vs 1000x comparison must use the same setting.
* **Symmetry**: quarter domain; three rigid nodes (slab density) *behind* each symmetry
  plane (`x < 0`, `y < 0`), so the slab cannot narrow the acoustic cavity.  The physical
  quarter domain is `x >= 0, y >= 0`.  PML only on the four open faces in the sense that
  the two mirror faces are shielded by the slab; k-Wave's `pml_size` is per axis and
  `pml_inside=False` (PML outside the user grid).
* **Source**: `source.u_mask` on the throat-plane air nodes inside the throat radius,
  normal (`uz`) velocity, Gaussian-modulated sine with the amplitude spectrum -20 dB at
  20 kHz relative to its own peak (`f0 = 10 kHz`, `sigma = sqrt(ln 10)/(pi sqrt 2 (f20-f0))`,
  amplitude `1e-3 m/s`).  The source plane is shifted upward (0..6 nodes) until the plane,
  the staggered `uz` face below it and the two-node stack below are within 1 % of
  `rho_air`; the shift, z and the three measured ratios are recorded in `source_info`
  (`source_plane_shift`, `max_density_*_ratio`, `criterion_met`).  Absolute level is
  arbitrary (an ideal piston); directivity and widths are normalised.  Throat impedance is
  out of scope.
* **Recording**: six Kirchhoff faces two nodes inside the open edges plus the two mirror
  planes; `p` and the three velocity components.  The velocity is recorded as
  `u_non_staggered` (k-Wave's interpolated velocity on the pressure nodes): the raw
  staggered component sits half a cell off the face, a 45Â° phase error in `dp/dn` at PPW 4.
* **Grid**: CFL 0.3, 25 ms record, one random sub-cell translation per run.  The
  translation is **axial only** (recorded as `offset_m` with `x = y = 0`): a sub-cell
  `x`/`y` translation would move the horn's symmetry cut off the mirrored grid plane and
  the native quarter model cannot represent it.
* **FFT**: the solver's complex amplitudes multiply `e^{-i omega t}`.  A real trace is
  `Re{P e^{-i omega t}}`; `fourier_coefficient` projects with `e^{+i omega t}` (the
  `e^{-i omega t}` projection would return `P*`).  A synthetic monopole test pins the sign.
* **DP0**: `dp/dn = i omega rho (u . n)` with the outward normal, per triangle (mean of the
  three vertex velocities).  No hand-written Green's function.
* **Far field**: `hornlab_bempp_bem.evaluate_exterior_from_traces` at 10 m on
  `arc_angles_deg(73)`; H `(R sin a, 0, R cos a)`, V `(0, R sin a, R cos a)`, +a toward
  +X/+Y, axis +Z (the `01_CONTRACTS.md` Â§3 convention).
* **Widths**: the primary per-frequency delta is the **connected first-crossing** width
  (`pattern_quality.connected_main_lobe`, the `home_measurement` kernel); the legacy
  **outermost** width (`legacy_outermost_width`) is a separately labelled diagnostic.
  They are never conflated.

## Pulsating sphere (F-0/F-1)

`voxelize.build_sphere_model(radius_m, dx, span='full'|'quarter')` reuses the same
grid/box/run plumbing and returns a model dict accepted by `kwave_run.run_case`:

```powershell
& $FPY -c "import sys; sys.path.insert(0, 'tools/fdtd'); import voxelize, kwave_run; m = voxelize.build_sphere_model(0.020, 4.7639e-3, span='quarter'); print(voxelize.sphere_result_line(m)); out = kwave_run.run_case(m, device='cpu', record_seconds=60*0.3*4.7639e-3/343, pml_size=6, data_path='<scratch>', tag='sphere')"
```

The source is the node shell `abs(r - R) <= 0.5 dx` with a per-node radial unit
`source_ux/uy/uz` of shape `(n, 1)`; `run_case` multiplies them by the Gaussian waveform
into `(n, Nt)` arrays and raises if kSource rejects the shapes.  The existing
throat-piston path is unchanged (a uniform `(1, Nt)` `uz` row).

The **discrete-shell monopole flux** is

```
Q = U0 * dx**2 * sum(source_multiplicities)
```

with multiplicity 1 on `x=0`/`y=0` and 2 off each plane (product over x and y).  This is
what the F-0 harness compares against; the continuous `4 pi R**2` formula is context only.
The grid keeps `z_c = 0.25 dx` and a 0.25 dx axial node phase so the full source area is
within 10 % of `4 pi R**2` at `R = 4.2 dx`; the quarter's raw `n dx**2` area overcounts the
symmetry-plane boundary cells (measured 1.282 of `pi R**2`), while the unfolded
multiplicity area reconstructs the full sphere (1.020).  `z_c` and the phase are recorded
in `source_info`.

## Limits and measured caveats

1. **Thin walls are thickened.**  The archived wall is 3 mm; at PPW 4â€“8 the cell is
   2.4â€“4.8 mm.  The voxelizer guarantees at least one solid node across every wall
   (surface voxelization of the wall + source-disc surface); at a sub-cell wall the band
   is ~2 nodes across.  Walls thicker than ~1.5 cells use the center-sampled mesh
   interior.  The recorded solid volume therefore differs from the mesh volume at
   sub-cell walls: M1 measured **full-equivalent voxel/mesh = 3.26 at PPW 4 and 2.10 at
   PPW 8** (the quarter mask is multiplied by 4 before the ratio; the wall is 0.63/1.26
   cells thick).  The plan's 2 % volume bar is a unit-test bar on a resolved (8-cell)
   thick wall and is met there (the volume check samples voxel centres; the k-Wave density
   mask samples nodes, whose boundary-layer accounting differs); it is not a claim about a
   3 mm wall at 4.8 mm cells.
2. **The mouth is sealed by the convex hull's upward facets, not a constant plane.**  The
   archived FREEFORM mouth is a saddle (top-decile rim z span 22.7 mm at PPW 8; the x=0
   and y=0 rim heights differ by ~100 mm), so a plane block cannot seal it.  `build_model`
   voxelizes the convex-hull facets whose normal has a positive z component
   (`hull_mouth_cap`, one node thick; `normal_z_min=0`) and adds that band to the
   leak-test solid.  Measured: M1 PPW 4/8 and M4 PPW 8 all return `pass` with
   `reached_faces=[]` (cap areas 0.1767, 0.1767, 0.2421 mÂ²).  A stricter z threshold was
   measured to leak: the low mouth side stayed open.  **Limitation:** a wall hole *inside
   the cap's footprint above the lowest rim point* cannot be distinguished from the
   legitimate mouth opening; a hole below/outside the footprint is detected (the synthetic
   holed cup returns `leak`).  The constant-plane `leak_test` remains as a
   planar-design alternative and reports `not_assessable` rather than inventing a plane.
3. **Seal layers grow outward only.**  With `wall_seal_layers > 0` the solid is dilated
   only into nodes that are **not** adjacent to the cavity air (the cavity fill from the
   cap-based flood test is the reference).  Measured on M1 PPW 8: layer 1 adds 24,349
   nodes, layer 2 another 24,062; the cavity node count is unchanged (180,362) and the
   leak stays `pass`.  The default 0 leaves the solid unchanged.
4. **Source accounting is over the same quarter region.**  `source_info["disc_nodes"]` is
   the quarter-disc node count (52 at M1 PPW 8), `disc_nodes_full` is the raw full plane
   (107), `solid_nodes_on_plane` is `disc - source` (7), and `source_area_fraction` is
   `source_nodes dxÂ² / (pi RÂ²/4)`.  Measured M1: 249.6 mmÂ² of 254.5 mmÂ² at PPW 4
   (0.9810) and 255.3 mmÂ² of 254.5 mmÂ² at PPW 8 (1.0033).  M4 PPW 8: 52 source nodes on a
   52-node quarter disc (0 solid, area fraction 1.1594 â€” the disc's boundary nodes are
   included in the node count) at a one-node shifted source plane.
5. **Density contrast and stability.**  1000:1 is stable only with `smooth_rho0=True`
   (measured).  100:1 is stable either way; F-0 must compare the two with the same
   smoothing.
6. **Sub-cell translation is axial.**  See above; F-3's "grid offset" varies the axial
   alignment only in the quarter model.
7. **Velocity source, not a diaphragm.**  The velocity source replaces the source disc;
   the air is continuous through the throat plane, so the back radiation is part of the
   field.  The leak test caps the throat with the source-disc band (the physical
   diaphragm); the simulation does not.
8. **Absolute SPL is arbitrary** (piston velocity amplitude); `hf_report` uses widths and
   the on-axis relative level.
9. **The FDTD venv has no PyYAML**, so `tools/hf/research_env.write_provenance` is not
   importable there.  `kwave_run` writes the same `hf_research_provenance_v1` schema
   locally (engine versions, k-Wave binary hashes, git HEAD/dirty diff) and says so in the
   payload.  The GPU lock still goes through `research_env.gpu_job` (which imports cleanly).
10. **M4 PPW 8 uses the centre-sampled interior** (mean wall 5.9 mm, 2.5 cells) and its
    `trimesh.contains` pass takes ~29 min on this machine; M1 PPW 4/8 takes 2.5/16.7 s.
    The containment test is chunked (ray x triangle memory guard); the M4 mesh previously
    exhausted memory unchunked.
11. **Open: the symmetry-plane source spike.**  The source nodes on `x=0`/`y=0` are
    adjacent to the 1000:1 mirror slab; `smooth_rho0` spreads that transition into the
    adjacent air, so a source node on the plane injects into a locally high-density cell
    even when the staggered `uz` face below the *axial* plane is air.  Measured at
    25 ms with `a=20 mm`, `dx=4.7639 mm`: full sphere `max|p|=0.299 Pa`; quarter sphere
    `132.6 Pa`; M1 wall 100 `11.08 Pa`; M1 wall 1000 `109.24 Pa` (source-plane shift 3,
    `plane/face/stack ratios = 1.000`).  The z-plane shift cannot move the source off the
    symmetry plane.  Options are a full-domain run (no slab), omitting the
    symmetry-plane source nodes (changes `source_area`/multiplicities), or a different
    mirror/source treatment; this is an owner/orchestrator decision, not a silent adapter
    change.  The 2026-12-11 off-axis follow-up below moves the source off the plane and
    measures the residual slab/smoothing coupling.

## Sharp-density experiment (2026-12-11 CPU; F-0 not assessable)

`run_case`/`build_and_run` accept the `smooth_rho0` keyword (CLI `--no-smooth-rho0`; default
True, recorded in the payload with `wall_rho_ratio`), but `smooth_rho0=False` is a
**typed refusal**, not a solve: it raises `kwave_run.SHARP_RHO0_REFUSAL` before the grid is
built (the `--no-smooth-rho0` CLI path fails with the same message).  The source
diagnostics report max/mean `rho/rho_air` over the source mask and the staggered `uz`
face layer, pre-smoothing.

Measured, 25 ms unless noted:

| case | smoothing | slab/wall | max\|p\| | finite |
|---|---|---|---|---|
| full sphere | off | none | not run (no slab) | - |
| quarter sphere | off | 1000 | 1.04e32 | no |
| quarter sphere | off | 100 | 1.07e32 | no |
| quarter sphere + 1-node slab gap | off | 100 | 3.68e32 | no |
| quarter sphere + 1-node slab gap | off | 1000 | 1.77e32 | no |
| quarter sphere | on | 1000 | 132.6 | yes (source spike) |
| M1 wall 1000 | off | 1000 | 1.19e34 (193 steps) | no |
| M1 wall 100 | off | 100 | 4.30e32 (193 steps) | no |
| M1 wall 1000 | on | 1000 | 109.24 | yes (source spike) |
| M1 wall 100 | on | 100 | 11.08 | yes (source spike) |

The sharp-density path is unstable for both the 1000:1 and 100:1 slab/wall, with and
without a one-node slab gap (`smooth_rho0=False`); the k-Wave k-space correction requires
the smoothing at these contrasts.  The smoothed path is stable but leaves the
symmetry-plane source spike.  `test_sharp_slab_quarter_sphere_refused` pins the typed
refusal (building the sharp model is fine; `run_case(..., smooth_rho0=False)` raises), and
passes; the earlier finite-run expectation is the measured closed state, not skipped.
The source plane cannot return
to the throat (shift 0) under the air-density criterion: at shift 0 the staggered face and
two-node stack are the wall value (1000x; uz-face 500.5x) while the source mask itself is
air; the chosen shift is 3 (z 15.4031 mm).

## Off-axis quarter mirror and 4-source cluster (2026-12-11 CPU)

`build_sphere_model(..., center=(x, y, z))` places a whole shell at an explicit centre;
`center=None` is the original centred model byte for byte.  For `span="quarter"` every
centre must satisfy `cx - radius > 1.5 dx` and `cy - radius > 1.5 dx` (a `ValueError`
otherwise), so no shell node sits on `x=0`/`y=0`.  The quarter model then contains the
whole sphere; the mirror planes unfold the *field* (four image copies), not the source
mask.  `build_sphere_cluster_model(..., centers, span=...)` is the union of identical
shells at disjoint centres (`|c_a - c_b| > 2 radius + dx`), one source mask, per-node
radial directions from each own centre; the model dict carries `source_centers_m`,
`source_center_count` and `source_nodes_per_center`.

PPW 4 (`dx=4.763889 mm`), `a=20 mm`, centres `(±34.3, ±34.3, 0) mm`, 8 ms, 8 threads,
`smooth_rho0=True`, `pml_size=10`, wall 1000:

| case | span | source nodes | min abs x, y | max\|p\| | open-face max | wall_s |
|---|---|---|---|---|---|---|
| one sphere at `(+34.3, +34.3, 0)` | quarter | 218 | 14.2917 mm | 2.8686 Pa | 2.2108 Pa | 273.7 |
| four spheres | full | 872 (4 x 218) | 14.2917 mm | 0.5239 Pa | 0.5239 Pa | 318.4 |

Both runs are finite (no `1e32` blow-up), but the quarter peak is **not** the expected
0.1-0.5 Pa and is 4.2x the full model at the same unfolded point `(0, 0, -32.156 mm)`.
The global quarter peak (2.8686 Pa) is on the `x=0`/`y=0` mirror corner at
`z=-3.573 mm` and `t=0.358 ms`; the unfolding drops that mirror-face value.  The
open-face peak (2.2108 Pa) is on the `z0` face at the same mirror corner and at the same
time as the full peak (0.263 ms).  The post-smoothing `rho/rho_air` over the quarter
source mask is **measured** as max 1.493, mean 1.257 (the full model is uniformly 1.0);
the pre-smoothing diagnostic is 1.0 and is not sufficient to certify source isolation.
At 3 dx from the slab the smoothed density is already about 1.32 and it oscillates before
settling.  Across the quarter open faces the quarter/full peak ratio is about 1.2-1.4
away from the mirror planes (15-30 mm and > 30 mm), consistent with that density
increase, and 2.1-4.2 within 15 mm of the planes, where the box also meets the smoothed
slab/PML corner.  The near-plane excess is larger than the density factor alone and is
**not decomposed**; the off-axis position removes the on-plane source spike but not the
slab/smoothing coupling.  The orchestrator's quarter-unfolded vs full 4-source far-field
gate is the arbiter; do not read the finite quarter run as a passed F-0.

The npz writer now serialises `None`/dict metadata (`mesh_path`, `source_component_shapes`)
so `np.load(..., allow_pickle=False)` and `kirchhoff_box.load_run_npz` work for sphere
models; the new files also carry the pre- and post-smoothing source-density ratios and
`source_centers_m`/`source_nodes_per_center`.  Saved runs:
`research_runs/hf_speed_2026-12-11/laneB/f0_v4/sphere_quarter_offaxis.npz` and
`.../f0_v4/sphere_full_4src.npz`.

## Tests


```powershell
# BEM side, canonical .venv + PYTHONPATH=worktree
& $PY -m pytest tests\test_fdtd_bem_side.py -m "not native" -o addopts="" -p no:cacheprovider -q
& $PY -m pytest tests\test_fdtd_bem_side.py -m native     -o addopts="" -p no:cacheprovider -q

# Engine side, .venv-fdtd only; outside `tests/`, so the canonical suite never collects it
& $FPY -m pytest tools\fdtd\engine_tests -o addopts="" -p no:cacheprovider -q
```

`tests/test_fdtd_bem_side.py` imports `hornlab_bempp_bem` and `far_field` only inside the
`native` test; the non-native tests are pure numpy/scipy.  `engine_tests/` imports
k-wave/trimesh and is deliberately outside the canonical `testpaths`.

