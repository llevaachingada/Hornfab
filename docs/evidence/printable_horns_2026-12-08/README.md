# Printable favourite horns — 2026-12-08 (build lane A)

The owner's favourite horns exported as printable solids: every favourite either has a
complete STEP + binary STL part (with a driver flange and a 250 mm-bed section set) or a
specific, recorded reason why not. Machine-readable results are in
[`summary.json`](summary.json); every exported part's files are in this folder.

**Not claimed:** that a printed horn measures like the simulation. The claim is narrower and
checked here: the printed inner surface is the surface the solver actually meshed.

## Result

| Fav | Hash | Export | valid / watertight | min wall mm | volume L | bbox x*y*z mm | inner dev p95 / max mm | sections | flange |
|---|---|---|---|---:|---:|---|---|---:|---|
| FAV-001 | 4140768780f0 | yes | yes / yes | 2.35 | 1.02 | 587 x 450 x 269 | 0.026 / 0.051 | 12 | FaitalPRO HF1440: 4 x M6 on 102 mm PCD, bore 36.0 mm |
| FAV-002 | 7d60f705c030 | yes | yes / yes | 2.53 | 0.96 | 537 x 454 x 255 | 0.025 / 0.046 | 12 | plate 118 mm OD, no bolt holes (brief names no driver) |
| FAV-003 | c6f0d22ff2b0 | yes | yes / yes | 2.50 | 0.90 | 493 x 430 x 267 | 0.026 / 0.051 | 8 | FaitalPRO HF1440: 4 x M6 on 102 mm PCD, bore 36.0 mm |
| FAV-004 | d5667867185e | yes | yes / yes | 2.48 | 0.90 | 492 x 442 x 264 | 0.023 / 0.044 | 8 | plate 118 mm OD, no bolt holes (brief names no driver) |
| FAV-005 | bd66cfff0b40 | yes | yes / yes | 2.36 | 1.02 | 548 x 455 x 272 | 0.028 / 0.056 | 12 | plate 118 mm OD, no bolt holes (brief names no driver) |
| FAV-006 | aa8c16949362 | yes | yes / yes | 2.13 | 1.12 | 598 x 413 x 257 | 0.012 / 0.050 | 8 | FaitalPRO HF1440: 4 x M6 on 102 mm PCD, bore 36.0 mm |
| FAV-007 | ce14b43d58c8 | yes | yes / yes | - | 1.23 | 389 x 352 x 301 | 0.011 / 0.039 | 8 | none (formula path) |
| FAV-008 | 6a04b927cdaa | yes | yes / yes | 2.07 | 1.17 | 575 x 443 x 400 | 0.011 / 0.036 | 12 | FaitalPRO HF1440: 4 x M6 on 102 mm PCD, bore 36.0 mm |
| FAV-009 | ade407ab4ebf | yes | yes / yes | 2.77 | 0.54 | 449 x 319 x 221 | 0.023 / 0.081 | 4 | FaitalPRO HF1440: 4 x M6 on 102 mm PCD, bore 36.0 mm |
| FAV-010 | 29362ea758c4 | yes | yes / yes | 2.18 | 1.13 | 567 x 436 x 422 | 0.010 / 0.035 | 12 | FaitalPRO HF1440: 4 x M6 on 102 mm PCD, bore 36.0 mm |
| FAV-011 | 359540d37d77 | yes | yes / yes | 2.51 | 0.56 | 371 x 344 x 240 | 0.006 / 0.027 | 4 | FaitalPRO HF1440: 4 x M6 on 102 mm PCD, bore 36.0 mm |
| **HOME500** | **521ba24f0c73** | yes | yes / yes | 2.35 | 0.92 | 500 x 390 x 294 | 0.009 / 0.041 | 12 | plate 118 mm OD, no bolt holes (brief names no driver) |

`HOME500` is the requested `521ba24f0c73` (500 x 390 x 289 mm per the home-goal note; the
exported bbox includes the rear flange and is 500 x 390 x 294 mm). All 11 favourites export:
ten as new GRID solids and FAV-007 through the existing formula path. Every exported solid is
valid, one closed solid, non-self-intersecting, and has an open throat; every inner-surface
deviation is inside the 0.2 mm p95 / 0.5 mm max target (the method floor is the 0.02 mm
tessellation, not a tolerance widening).

## How to reproduce

```powershell
$env:PYTHONPATH="C:\Users\hunte\Hrns\hornfab-build-lane"
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"
$env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
C:/Users/hunte/Hrns/hornlab-search/.venv/Scripts/python.exe `
  tools/cad/printable_horns_2026-12-08.py
```

Resume a subset with `--ids FAV-008,FAV-009` (merged into the existing `summary.json`). The
CLI route is the same code:

```powershell
hornlab-search export-step --run <run> --top 1 --out <dir> [--wall-mm 5] [--bed-mm 250]
```

`--bed-mm 0` disables sectioning. The formula path (`mesh/build.py::export_step`) is
untouched: `git diff hornlab_search/mesh/build.py` is empty and the only CLI change is the
`is_grid_design(design)` branch above the unchanged formula call.

Focused tests: `python -m pytest tests/ -q -k "export or step or cad" -p no:cacheprovider`
(no skips added; `tests/test_export_solid.py` holds the new tests).

## How the solid is built

The generator's saved recipe (knobs + `n_phi`/`n_s` + rows type) is re-evaluated with the run's
embedded brief exactly as `mesh/build.py` does it. No file under `design/generators/` is
edited, so every saved design hash and implementation digest is untouched.

* **Inner sheet** — one interpolating tensor-product cubic B-spline through the generator's
  points, built with the mesher's own pinned surface fit
  (`hornlab_mesher.builders._occ.interpolating_surface_poles`). This is the surface the
  solver meshed, not a chordal approximation of it.
* **Outer sheet** — `grid.grid_outer_points(inner, wall_mm)`, the generator's own explicit
  shell. The inner sheet is never moved when the wall is thickened.
* **Throat and mouth** — ruled annular faces between the inner and outer boundary rings. The
  bore is open; nothing caps it.
* **Reduced models** — the quarter/half/half_xz grid is closed with its symmetry-plane cut
  faces and mirrored about the grid meta's own `row_span` planes, then fused. Full-span grids
  are refused with a reason (no reduced cut planes to close on; no favourite uses one).
* **Flange** — a flat plate behind the throat plane, centre bore equal to the larger of the
  horn throat radius and the catalog driver exit radius, bolt holes from the catalog. The
  driver face is recessed 0.1 mm behind the throat plane (gasket recess); at exactly the
  throat plane OCC left a self-intersecting sliver on FAV-003 (measured, then fixed).

## Measurements and method

* **Valid / watertight** — OCC `BRepCheck` validity, exactly one solid, `is_manifold`, and a
  wall shell sewn with zero free and zero multiple edges (the exporter refuses otherwise).
* **Volume, bbox, self-intersection** — `Solid.volume`, `BoundBox`, and
  `BOPAlgo_ArgumentAnalyzer` with `SelfInterMode` on the finished part.
* **Minimum wall** — the two exported sheets are tessellated at 0.05 mm; every generator grid
  point is measured to the opposite sheet (exact point-to-triangle) and the smallest 50 are
  re-measured against the full tessellation. This is an upper bound on the true minimum
  distance between the sheets. It is reported, not compared to a target: the generator's 3 mm
  is an in-plane meridian offset, so the true minimum is below 3 mm at some stations.
* **Inner-surface deviation** — the solved `mesh.msh` bounds the whole freestanding horn solid
  (inner wall, outer wall, mouth annulus, rear, and the physical-tag-2 source cap). The mesh is
  segmented into smooth patches at its sharp OCC seams; the inner wall is the patch closest to
  the exported inner sheet (the choice does not depend on the distance being small). Every
  vertex of that patch is measured to a 0.02 mm tessellation of the exported inner sheet with
  exact point-to-triangle distance. The tessellation deflection is the method floor; it is far
  below the 0.2 mm target. Numbers are reported as measured: the target is 95 % within 0.2 mm
  and maximum 0.5 mm, and it was not adjusted.
* **Sections** — equal bins per axis, each at most 250 mm, cut with OCC booleans. Each section
  is a closed solid with flat mating faces (butt-glued). Section volumes sum to the part volume
  to within the boolean tolerance (reported as `section_volume_fraction`).

## Driver flange sourcing

The brief names the driver (`hf1440` in its name); the entry in `drivers/catalog/` supplies
the exit diameter and the mounting pattern. FaitalPRO HF1440: 35.8 mm exit, 4 x M6 on 102 mm PCD;
M6 clearance holes are 6.6 mm (ISO 273 medium). The 2-inch study briefs explicitly say no
specific 2-inch driver was chosen, so those horns export a flange plate **without bolt holes**
and the reason is in the table and `summary.json`. A horn whose brief names no driver (the
compact-500 FAV-008 derivative included) also gets the no-holes plate.

The flange plate's own thickness (8 mm) and rim (8 mm beyond the bolt circle) are the only
two flange numbers that are a design choice rather than a catalog value; they are constants in
`hornlab_search/mesh/export_solid.py`.

## Thicker wall (plan item 3)

`--wall-mm` regenerates **only** the outer sheet; the inner surface and the solved-inner
deviation are unchanged. FAV-001 at 5.0 mm exports as a valid, watertight,
non-self-intersecting solid with the same inner surface (the inner sheet is not regenerated,
so the inner-surface deviation is the 3 mm FAV-001 row) and a measured minimum wall of
3.90 mm. The nominal 5 mm is still reduced at the mouth rim by the in-plane offset, exactly as
at 3 mm.

## Limits

* The 3 mm wall is a solver value; the measured minimum wall is below it (table). A structural
  choice needs a thicker `--wall-mm` and its own check.
* Sections are glued butt joints, not bolted joints; no bolt holes cross the section faces.
* FAV-007 is an OSSE (formula) design. Its existing export path is unchanged and the table row
  records its STEP/STL and sections; its wall thickness and flange were not re-derived here.
* The printed part's acoustic performance is not claimed to match the BEM result.

## What is committed vs regenerated (orchestrator note)

All 124 STL files (14.1 MB) and the HOME500 `521ba24f0c73` top-level STEP (14.3 MB) are committed,
so a printer can use every exported horn without running the tool. The remaining STEP files are
**214 MB of B-rep** and are deliberately left out of git: regenerate any of them with the same
command in `tools/cad/printable_horns_2026-12-08.py` (12 horns take about two minutes total), or
`export-step --run <run> --top 1 --out <dir> [--wall-mm N] [--bed-mm N]` for one horn. Keeping
~230 MB of generated CAD in the repository is exactly what the cleanup plan asks not to add.
