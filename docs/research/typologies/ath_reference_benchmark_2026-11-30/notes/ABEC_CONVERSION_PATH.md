# ABEC Tritonia-M Rev2 → HornFab conversion path (read-only study)

2026-11-30. No solve run. Source: `reference/ath_benchmark_2026-11-30/FORUM_2026-11-30/extracted/
Tritonia-M-rev2-sample/Tritonia-M-rev2-sample/` (below: `ARCH/`), code: `hornlab-search`.

## 1. Mesh format and the 914-node claim

`ARCH/ABEC_FreeStanding/Tritonia-M-rev2-sample.msh`:
- `$MeshFormat` = `2.2 0 8` → gmsh **ASCII MSH 2.2** (line 2). `mshio.read_msh` accepts exactly this
  (`hornlab_search/compare/mshio.py:47-49`) and parses this file without error.
- `$Nodes` count **914** (line 10), `$Elements` count **1721** (line 927); all 914 nodes are used,
  all 1721 elements are type 2 (3-node triangles), 2 tags per element.
- `$PhysicalNames` (lines 5-7): `2 1 "SD1G0"`, `2 2 "SD1D1001"`.
- Frame/units: mm (`solving.txt:6` `Scale=1mm`), horn axis = +z, throat at z = 0, mouth at
  z ≈ 94.77, quarter domain x ≥ 0, y ≥ 0. bbox 0…177 × 0…165 × −105.23…94.77 mm.
- Triangle counts: tag 1 = **1702** (115 287.56 mm²), tag 2 = **19** (125.40 mm²).
- The **914-node claim is consistent**: the stored file is exactly 914 nodes / 1721 triangles.
  That is the *reduced quarter* mesh, not a full-domain mesh (a 4× count would be ~3656/6884).

## 2. Boundary identity (name vs mesh)

`bem_mesh.geo` shows the enclosure is *in the geometry*, and it is merged into the wall tag:
- `Physical Surface("SD1G0",1)` = surfaces 1–32 **and 34–44** (`bem_mesh.geo:582-585`).
- Surfaces 34–44 are the enclosure box (points 360–380, z = 94.77 / 59.77 / −70.23 / −105.23,
  x = 0/142/177, y = 0/130/165, `EdgeRadius 35` → 94.77−35 = 59.77, −105.23+35 = −70.23,
  177−35 = 142, 165−35 = 130; `bem_mesh.geo:510-580`). Box = 177 × 165 × 200 mm, 35 mm edge rounds,
  quarter.
- `Surface(33)` = the source cap (`bem_mesh.geo:512`), `Physical Surface("SD1D1001",2)={33}`
  (`:587`).
- Planar-face test on the .msh: +X tris 105 / 16 900 mm², +Y 126 / 18 460 mm², ±Z 118 / 20 623 mm² —
  i.e. box `x=177`, `y=165`, `z=94.77`, `z=-105.23` faces are present in the mesh.

So `tag 1 = horn wall + free-standing enclosure box` (one rigid group, not separable by tag);
`tag 2 = throat source cap`. The directory name `ABEC_FreeStanding` and `config.txt:21-34`
`Mesh.Enclosure` do **not** contradict each other: "free standing" *is* the enclosure-box mount, and
the exported solve mesh already contains that box. There is no ABEC-generated "I*" infinite-baffle
surface in the file.

## 3. Source

- Driven group: `solving.txt:16-21` `Elements "SD1D1001"` → `Driving "S1001" DrvGroup=1001`;
  tag **2**, 19 triangles, **area 125.402 mm²** = 1.25402e-4 m².
- The cap is a **quarter spherical patch**, not flat: `Surface(33) In Sphere {359}`,
  centre (0,0,−72.025), radius 73.136 (`bem_mesh.geo:505-512`); nodes z = 0 … 1.111 mm, radius
  ≤ 12.7 mm. Flat-quarter-disc area would be π·12.7²/4 = 126.677 mm² (the faceted cap is 1.0 %
  smaller).
- Drive convention: `observation.txt:1-3` `DrvType=Acceleration; Value=1.0` with a single group
  1001, i.e. **uniform unit normal acceleration over the whole tagged cap**. HornFab's native
  single-tag drive is the same: `beat.py:52` `SOURCE_TAG = 2`, SPL is "absolute dB re 20 µPa for
  unit normal acceleration of tag 2" (`beat.py:10-13,552-553`).
- Equivalence: a single-disc unit-acceleration source on tag 2 **is** the archive's source, provided
  the *same* tag-2 surface is kept (a *flat* 12.7 mm disc would differ by the 1.111 mm cap sagitta
  and 1 % area — do not substitute one).
- Phasor: HornFab = `exp(-i ω t)` (`hornfab_side.py:9-13`). ABEC's sign is not stated in these files;
  treat it as the opposite time convention (`exp(+i ω t)`) and conjugate when comparing complex
  values (the repo's own rule for Boundary Lab, `model.py:5-7`, `hornfab_side.py:42-55`).

## 4. Symmetry

- Archive: `solving.txt:3` `Sym=xy`, `config.txt:38` `Mesh.Quadrants = 1` → mirror about x = 0 and
  y = 0, solve one quarter.
- Mesh: all x, y ≥ 0, and 105 open edges **all on the symmetry planes**
  (`topology.analyze(...,'yz+xz')` → `open_edges=105, open_edges_on_planes=105, nonmanifold=0`).
- HornFab mapping: `sizing.SYMMETRY_PLANE["1"] = "yz+xz"` (`mesh/sizing.py:16`), i.e. mirror x and y —
  **exactly** the archive's `Sym=xy`. Use `quadrants="1"`. `mshio.mirror_to_full` would refuse a
  negative-x/y mesh; this mesh is inside the fundamental domain, so it is consistent.
- `topology.check_surface` on the ×0.001-scaled mesh passes (`check_surface OK`).

## 5. Conversion steps and blockers

(a) **Read**: `mshio.read_msh(ARCH/.../Tritonia-M-rev2-sample.msh)` works as-is (returns mm).
  *Blocker*: `read_msh`/`read_msh_summary` do **not** rescale, and `load_mesh_result` calls
  `_check_bbox` which rejects anything outside 0.02–5.0 m (`mesh/build.py:40-41,310-317`) — 227 mm
  reads as 227 m. Fix without touching code: `xyz_m = mesh.xyz * 0.001` and write a derived file
  with `mshio.write_msh(...)`; or add a `mesh_scale` argument to `load_mesh_result`
  (code change **not made**).

(b) **Pass to `solve_reference`**: `solve_reference(cfg=..., design=..., out_dir=..., freqs_hz=...,
  mesh_path=<scaled .msh>, quadrants="1", backend=..., ...)` (`hornfab_side.py:240-263`). With
  `mesh_path` set, quadrants defaults to `"1234"` — you must pass `quadrants="1"` explicitly
  (`:262`). A suitable single-source `cfg` is still required for `solve_spec`, `refuse_unsupported`
  and `kgrid` (`:255-260`); `design` is only used for hashing/meta. `est_dof` = max(914,
  1721·dof_per_triangle) (`sizing.estimate_dofs`, `:64-69`) — tiny, no `--max-dof` pressure, but see
  the resolution caveat below.

(c) **Grid/observation**: pass the archive frequencies **explicitly** — `reference_freqs(400,16000,
  ppo)` cannot land on 40 (`n = round(5.322·ppo)+1`; ppo 7.5 → 41, `hornfab_side.py:123-135`).
  The 40 values are `np.round(np.geomspace(400,16000,40))` (verified integer-for-integer against
  `polars.txt`, 400, 440, 483, …, 14556, 16000). `distance_m=2.0`. Angular grid: `config.txt:7,13`
  `PolarRange = 0,180,37` = 37 samples of 5° over 0–180; HornFab uses `-90..+90`, odd count,
  `angle_count=37` (`solve/base.py:60-74`) reproduces the same 5° sampling, with ABEC 0–90 ↔
  HornFab 0..+90. Note the shipped `Results/` were truncated at `R_MAX_ANGLE=90` (`param.txt`)
  → only 19 angles (0,5,…,90) in `pmap.txt`/`polars.txt`. Ignore the 19 in the archive and
  compare the 0..+90 half of the 37-point HornFab sweep.
  Normalization: both sides must be renormalised at **10°** (`observation.txt:16`,
  `config.txt:8`), not at 0°; `AbData.normalized()` hard-codes the 0° sample
  (`model.py:106-121`) — a `norm_angle` parameter is a code change (not made).

(d) **Conventions/phasor**: HornFab SPL is already **per unit normal acceleration**, so do *not*
  use `from_response()`/`accel_to_canonical()` for this comparison — that would add +20·log10(ω)
  and a conjugate (`hornfab_side.py:42-60,70-71`). Compare normalised `spl_*_db` to
  `polars.txt`. For loading, `radimp.txt` is `RadImpType=Normalized` (`observation.txt:5-8`);
  HornFab's `z_throat = Z/(ρc)` in `exp(-iωt)`, mass-like Im < 0 (`beat.py:28-31`). The archive's
  Im > 0 at 400 Hz (0.157) ⇒ compare `radimp` to `conj(z_throat)` / `AbData.z_norm`
  (`hornfab_side.py:94-95`), not to `z_throat`. Whether ABEC normalises by ρc or ρc·S is *not*
  proven by the files (open question); the magnitudes (0.157 at ka≈0.09) are consistent with
  Z/(ρc).

**Blockers (in order):** (1) mm→m scaling; (2) `quadrants="1"` must be explicit; (3) no ABEC
Results importer exists anywhere in `hornlab_search/` or `tools/` (grep for `polars_norm|radimp`
finds none) — the reference side must be parsed by a new loader or manually (code change, not
made); (4) 10° normalisation helper; (5) resolution: 1721 triangles is a *sample* mesh; a 16 kHz
BEM parity claim on it is discretisation-limited (compare shape only, and state the mesh).

## 6. Are the archived polars normalised?

Yes. `polars.txt` is **already level in dB normalised at 10°**: 40 frequency blocks × 19 angle
indices, 3 columns `freq level_db angle_index`, and the 10° row (index 2) is exactly **0.000** for
all 40 frequencies. `pmap.txt` holds the same normalised values for 0…90°. `polars_norm.txt` has
an identical angular pattern but a per-frequency offset (+0.044 dB at 10° at 400 Hz, up to
+0.67 dB) — it is normalised to a slightly different per-frequency reference. Neither file is
absolute SPL, so only the *pattern* is comparable to a HornFab absolute solve; normalise both at
10° first. `radimp.txt` is normalised (dimensionless) impedance, not absolute Z.

## 7. Machine-readable summary

```json
{
  "msh": "reference/ath_benchmark_2026-11-30/FORUM_2026-11-30/extracted/Tritonia-M-rev2-sample/Tritonia-M-rev2-sample/ABEC_FreeStanding/Tritonia-M-rev2-sample.msh",
  "msh_sha256": "061392053f0e246ae48db8efcbcb301233d63dabb139542f6031e2d9468980cf",
  "msh_format": "gmsh ASCII 2.2",
  "n_nodes": 914,
  "n_triangles": 1721,
  "tags": {
    "1": {"name": "SD1G0", "count": 1702, "area_mm2": 115287.557, "role": "horn wall + enclosure box (rigid)"},
    "2": {"name": "SD1D1001", "count": 19, "area_mm2": 125.402, "role": "throat source cap (quarter spherical patch, R=73.136 mm)"}
  },
  "source_tag": 2,
  "symmetry": {"archive": "Sym=xy", "quadrants": "1", "symmetry_plane": "yz+xz", "domain": "quarter, x>=0 y>=0"},
  "units": "mm (mesh); HornFab needs m",
  "bbox_mm": [0.0, 0.0, -105.23, 177.0, 165.0, 94.77],
  "freq_grid": {"n": 40, "lo_hz": 400, "hi_hz": 16000, "spacing": "log", "values": "np.round(np.geomspace(400,16000,40))"},
  "distance_m": 2.0,
  "angles": {"config": "0,180,37 (5 deg, 37 pts)", "results_export": "0..90, 19 pts", "hornfab_angle_count": 37},
  "norm_angle_deg": 10
}
```

## 8. Handoff

- **State**: read-only analysis complete; nothing solved, nothing modified.
- **Files touched**: this report only (`docs/research/typologies/ath_reference_benchmark_2026-11-30/
  notes/ABEC_CONVERSION_PATH.md`). Scratch scripts in `%TEMP%/opencode/` (mshstat.py, geo.py,
  topo.py, pol.py).
- **Next step**: when M1 is authorised — `mshio.read_msh` → `xyz*0.001` → `mshio.write_msh` to a
  scratch dir → `load_mesh_result(..., "1")` (dry_run) → `solve_reference(mesh_path=...,
  quadrants="1", freqs_hz=<40 ints>, distance_m=2.0, angle_count=37, backend=...)`.
- **Open questions**: (i) ABEC radimp normalisation (ρc vs ρc·S) — needs one HornFab solve to
  decide; (ii) ABEC time-convention sign (asserted, not documented in the archive); (iii) why
  `polars_norm.txt` differs from `polars.txt` by a frequency-dependent offset; (iv) whether the
  16 kHz end is trustworthy on a 1721-triangle sample mesh.
- **Commands run** (all CPU, no solve): PowerShell `Get-Content/Select-String/Get-FileHash`;
  `.venv/Scripts/python.exe` on the four scratch scripts above; `topology.check_surface` on the
  0.001-scaled arrays.
