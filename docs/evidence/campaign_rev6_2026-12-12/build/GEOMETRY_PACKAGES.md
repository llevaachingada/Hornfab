# Rev 6.2 build package — horn CAD / print split (Lane B)

**Status: draft geometry section, 2026-12-12.** This file describes the horn parts of the Rev 6.2
build package for the three current finalists: two compact candidates and the Home leader. It is a
prototype description, not a product claim, and it defines no new shape: every dimension below is
the stored design re-read, and every CAD step reuses the existing generator and printable-solid
exporter. No acoustic threshold, objective, scorer, solver or GPU route is changed here.

**What this file does not establish.** No installed (speaker) result exists for any of the three.
The compact lineage does not pass the campaign's 4.0 deg wobble gate (best two 4.275 / 4.352 deg
**[measured: status.json/FINALIST_REVIEW]**), so the compact half of this package is a geometry draft
for a candidate, not a build release. The Home leader passes the horn-side 3.0 deg gate
(1.791 deg **[measured: status.json/FINALIST_REVIEW]**) but has no installed check. "Best strict" in
the parent handoff means the compact design that is strictly eligible on the V 45-55 corridor, not a
separate design class (see §9).

**Out of scope:** DI B (role brief 04), crossover, cabinet, woofer/driver selection, acoustic
verdicts, and any STEP/CAD export not produced by the existing `export-step` route.

## 0. How the numbers are labelled

| label | meaning |
|---|---|
| **[measured: file]** | read from a stored file; the file is named in the row or table |
| **[measured: mesh]** | computed from the stored `mesh.msh`; a measurement of the stored artefact, not a new solve |
| **[measured: grid]** | computed by re-running the saved generator recipe on CPU (no mesh, no solve) |
| **[measured: code]** | a constant or behaviour read from the current checkout |
| **[inferred]** | a conclusion that follows from measured values but is not itself a stored field |
| **[estimate]** | a first-order engineering number or a design proposal, not a measurement |

All mm values are millimetres. The solver mesh is stored in **metres** on disk; the mm figures are
the same geometry multiplied by 1000. The `.msh` bbox guard is 0.02-5.0 m (`mesh/build.py`) and all
three meshes are 0.25-0.29 m deep **[measured: code]**.

---

## 1. Common geometry, authority and the two rear ends

### 1.1 Family, generator and fixed block

All three records are the same generator family and differ only in the saved knobs and the brief.

| field | value | label |
|---|---|---|
| family | `FREEFORM` | **[measured: design.json]** |
| generator | `grid` (rows block) | **[measured: design.json]** |
| rows type / schema | `sculpted_rosse_dir_v2p` / `sculpted-rosse-dir-v2p` | **[measured: design.json]** |
| parent id | `FAV-010` | **[measured: design.json]** |
| fixed block | `n_phi 49`, `n_s 96`, `span quarter`, `size_policy report_only`, `wall_thickness_mm 3.0` | **[measured: design.json]** |
| source cap | `point_grid_resolved`, radius `515.7667502611888`, angle `2.0`, shape `1`, curvature `0` | **[measured: design.json]** |
| driver | radius `18.0`, angle `2.0`, cap `auto` | **[measured: design.json]** |
| implementation sha256 | `880554ca5e61415e680d88221e7ef81b4df536d74842556674500e879e1a24a0` | **[measured: design.json]** |
| record digest | `source: not_recorded`, `value: null` | **[measured: design.json]** |

The family checks the fixed block (`sculpted_rosse_dir_v2p_family.py:57-58`) and calls the result a
HornFab hypothesis, not a published geometry, with one round entrance collar and a returned lip
(`docs/knowledge/typologies/sculpted_rosse_crowe.md`) **[measured: code/doc]**. The saved recipe
carries only the 13 `g_*` knobs plus the fixed rows block; no optional throat/morph key is present
**[measured: design.json]**, the `derived` block is empty in all three **[measured: design.json]**,
so there is no inactive-mode knob whose neutral value has to be argued for these three.

### 1.2 Units, symmetry and solver binding

- The `.msh` is metres on disk; `mesh_meta.quality.vertex_units` is `"m"` **[measured: mesh_meta]**.
- The design span is `quarter`; each mesh carries `quadrants: "1"` and
  `symmetry_plane: "yz+xz"`, and the quarter bbox starts at x=0, y=0 **[measured: mesh_meta]**. The
  three fields agree, so the quadrants-vs-symmetry guard (silent killer #2) passes **[inferred from
  the stored flags]**.
- The full horn is the quarter mirrored about x=0 (YZ) and y=0 (XZ) and fused. The printable
  exporter does exactly this (`export_solid.py::mirror_to_full`, `Plane.YZ` + `Plane.XZ`)
  **[measured: code]**.
- The solver mesh is a closed acoustic shell: inner wall, 3 mm offset outer wall, a solid rear cap at
  z=-3 mm, and a mouth rim; the only open edges are the two symmetry cuts **[measured: mesh]**.
- The printable exporter does **not** read the `.msh` wall. It rebuilds the inner sheet as an
  interpolating tensor-product cubic B-spline through the generator's own points, using the mesher's
  pinned surface fit, and the outer sheet from `grid.grid_outer_points(inner, 3.0)`; the throat and
  mouth are ruled annular faces, the bore is open, and a rear driver flange plate is fused
  **[measured: code]**.

**Consequence:** the solved horn and the printed horn share the inner surface and the wall, but they
have different rear ends. The `.msh` closes the throat with a 3 mm acoustic cap; the printed solid
opens the throat and adds an 8 mm flange plate. Do not quote the `.msh` cap as a printed feature.

### 1.3 The printable-solid route is the CAD authority

- Library: `hornlab_search/mesh/export_solid.py` (build lane A, 2026-12-08). The evidence precedent is
  `docs/evidence/printable_horns_2026-12-08/` (11 favourites exported; all valid/watertight; inner
  deviation p95 0.006-0.028 mm, max 0.027-0.081 mm) **[measured: code/README]**.
- CLI: `.venv\Scripts\hornlab-search.exe export-step --run <run> --top <N> --bed-mm <mm> --out <dir>`.
  `--top` selects the run's distinct successful designs **by objective**, so `--top 2` on the compact
  run exports both compacts and `--top 1` on the Home run exports the Home leader **[measured: code]**.
- The exporter writes one full-model STEP + binary STL and one STEP + STL per section; sections are
  closed solids with flat mating faces. It refuses a full-span grid and a shell with free/multiple
  edges; the report records validity, watertightness and self-intersection for the exported solid
  **[measured: code]**.
- **The sections are butt-glued.** No dowels, keys or bolt holes cross the section faces
  **[measured: README]**. Registration is therefore a CAD task, not something the current export
  supplies (§7, §Known gaps).
- Flange constants: `FLANGE_THICKNESS_MM 8.0`, `FLANGE_RIM_MARGIN_MM 8.0`,
  `FLANGE_FRONT_RECESS_MM 0.1`, `DEFAULT_FLANGE_PCD_MM 102.0`, `DEFAULT_WALL_MM 3.0`,
  `DEFAULT_BED_MM 250.0`. A brief that names no driver gets a plate of outer radius
  `102/2 + 8 = 59 mm` (118 mm OD), centre bore radius equal to the throat radius (18 mm; Ø36 mm),
  and **no bolt holes**, with the reason recorded **[measured: code]**.
- The driver face sits 0.1 mm behind the throat plane (gasket recess); at exactly z=0 OCC left a
  self-intersecting sliver on one earlier horn **[measured: README]**.

### 1.4 The mouth is a returned lip: there is no flat mouth face

The family law is "one forward branch and a returning lip"
(`_sculpted_rosse_v1.py:128-138`, `sculpted_rosse_crowe.md`) **[measured: code/doc]**, and the
mesher's mouth-clearance guard explicitly handles a rollback **[measured: code]**. The measured
consequence is common to all three:

| design | widest-ring z range (per-azimuth max radius) | terminal-ring z range | forward-most point (lip apex) | lip apex minus widest ring at the same azimuth |
|---|---:|---:|---:|---:|
| A `11f1bdb1a69f` | 96.2 … 204.2 mm **[measured: mesh]** | 95.11 … 204.33 mm **[measured: grid]** | z 249.33 at (111.37, 132.96) **[measured: mesh]** | ≈ 45 mm **[inferred]** |
| B `0bd4e9795ca3` | 98.4 … 210.9 mm **[measured: mesh]** | 98.43 … 206.73 mm **[measured: grid]** | z 249.57 at (106.85, 137.43) **[measured: mesh]** | ≈ 39 mm **[inferred]** |
| C `e914a2d42736` | 148.6 … 263.6 mm **[measured: mesh]** | 148.60 … 258.41 mm **[measured: grid]** | z 283.22 at (134.34, 135.17) **[measured: mesh]** | ≈ 20 mm **[inferred]** |

The widest ring is the mouth fold; the returned lip is the skirt that continues forward of it. The
mouth opening is a 3D rim, not a plane, and the printed envelope's depth is not a mouth plane.

**CAD rule for all three:** do not trim the returned lip to create a flat face. That removes acoustic
geometry and is a shape change, not a cleanup. A flat baffle cannot seal directly to this rim; the
mounting interface must be a spacer that follows the rim, or a rear-mounted flange (§7)
**[inferred]**.

---

## 2. Design A — `11f1bdb1a69f` (compact, best F)

### 2.1 Identity

| field | value | label |
|---|---|---|
| design hash | `11f1bdb1a69f` | **[measured: design.json]** |
| run | `…\hornlab-runtime-rev6b\runs\20261212T033943Z-screen-e1d1be` (`cl1_ffef`, screen, 200 valid) | **[measured: run.json]** |
| run status | finished, stop `budget`, 2026-12-12T03:40:12Z → 05:28:20Z | **[measured: run.json]** |
| score context (not a CAD input) | F `1.45115`, J_v11 `4.99871`; W1 H `78.987` / `4.275`, V `55.068` / `4.251`, worst `4.275` | **[measured: status.json]** |
| design dir | `…\runs\20261212T033943Z-screen-e1d1be\designs\11f1bdb1a69f` | **[measured: path]** |
| brief | `compact355_80x50_xo900_c12_v1` | **[measured: design.json]** |
| brief short hash | `578fc8ff901f` | **[measured: design.json]** |
| brief content hash | `890c15e6ddda11bbf06d3b21959862b864ed0ead0557f3a8dec724243fb0dd3a` (`brief-content-v1`) | **[measured: provenance.json]** |
| brief file sha256 | `5eff423e67b909e8483165029e72b5d8adf1c6634f60961f9b5ccacb858b4b48` | **[measured: provenance.json; recomputed on the file, same]** |
| config sha | `3de63ae9fd57` | **[measured: run.json/provenance.json]** |
| family digest | `880554ca…` = the design's `implementation_sha256` | **[measured: provenance.json/design.json]** |
| generators tree sha256 | `5aad3f0d6224ce5764141b29a807dd3a820939332aff83b344f84e17603f0c8c` | **[measured: provenance.json]** |
| git head at start | `e8f56a140df71ecafa950fe3ebfea2217b17521b`, clean | **[measured: provenance.json]** |
| mesh spec hash | `33915b7b4afc` | **[measured: status.json]** |
| mesh file sha256 | `f1c15b5a3497dd277d9eb28294624279dfc24bc922464f10169921a2447b72e8` | **[measured: mesh]** — **not recorded** in the JSON; computed from the stored file |
| stored `result.path` | `…\hornlab-search\runs\20261212T033943Z-screen-e1d1be\designs\11f1bdb1a69f\mesh.msh` (byte-identical copy; see §9) | **[measured: mesh_meta; duplicate hash compared in §9]** |

### 2.2 Stored `mesh_meta.json` values

| key | value | label |
|---|---|---|
| `mouth_w_mm` × `mouth_h_mm` | `347.87821780190006` × `346.2549012083` | **[measured: mesh_meta]** |
| `x_span_mm` | `249.5376902279048` | **[measured: mesh_meta]** |
| `throat_radius_mm` | `18.0` | **[measured: mesh_meta]** |
| `sampled_clearance_mm` | `12.193281021022429` (the generator's `_check_surface` sampled clearance; not the wall) | **[measured: mesh_meta]** |
| symmetry | `quarter: true`, `row_span: quarter` | **[measured: mesh_meta]** |
| wall thickness | `wall_thickness_mm: 3.0` (also in the spec, recipe_meta and `outerWallClearance`) | **[measured: mesh_meta/design.json]** |
| bbox | `[0, 0, -0.003, 0.17393910890095002, 0.17312745060415, 0.24932819569917042]` m | **[measured: mesh_meta]** |
| triangles / nodes | `7729` / `3976` | **[measured: mesh_meta]** |
| dof | `result.n_dof: null`; `status.size_feasibility.n_dof: 3976` (= node count); screen cap 24000 | **[measured: mesh_meta/status.json/config.yaml]** |
| quadrants / symmetry plane | `"1"` / `"yz+xz"` | **[measured: mesh_meta]** |
| resolution | mouth `5.359375`, rear `8.0390625`, throat `2.6796875` mm | **[measured: mesh_meta]** |
| terminal rim projection | `347.87821780190006` × `346.2549012083` mm | **[measured: mesh_meta]** |
| surface area | `0.10402309884404554` m² (quarter) | **[measured: mesh_meta]** |
| tags | `SD1G0`: 7634 tris, `SD1D1001`: 95 tris | **[measured: mesh_meta]** |
| rear res factor | `1.5` | **[measured: mesh_meta]** |
| outer-wall clearance | cap active; `cappedSizeAtMinRadiusMm 6.523043889630107`; fraction 0.35; `minOuterCurvatureRadiusMm 8.439825443831971`; rear res `8.0390625`; overshoot 1.25; wall 3.0 | **[measured: mesh_meta]** |
| mesh quality | chord deviation max `1.6438761439585143` mm, p99 `1.0251290907892412`, median `0.042215621327970965`, 0 of 11483 edges above the 3 mm threshold; min angle `15.08644611507642` deg, median `56.32977911422801`, 0 slivers of 7729 | **[measured: mesh_meta]** |

### 2.3 Commanded vs realised vs solver-bound

| quantity | commanded (recipe/brief) | realised (generator grid) | solver-bound (mesh) |
|---|---|---|---|
| mouth width | `g_width_mm 347.8782178019` **[measured: design.json]** | `347.8782178019` **[measured: grid]** | `347.87821780190006` **[measured: mesh_meta]** |
| mouth height | `g_height_mm 346.2549012083` **[measured: design.json]** | `346.2549012083` **[measured: grid]** | `346.2549012083` **[measured: mesh_meta]** |
| axial span | no direct depth key; `g_tmax 0.9770332426`, `finish_start 0.76` **[measured: design.json]** | `x_span_mm 249.5376902279048` **[measured: grid]** | inner apex z `249.433`; bbox depth `252.328` (adds the 3 mm rear cap) **[measured: mesh]** |
| throat radius | `18.0` **[measured: design.json]** | `18.0` **[measured: grid]** | `18.0` on the z=0 ring (12 nodes, all r=18.0) **[measured: mesh]** |
| exit angle | `2.0` deg **[measured: design.json]** | first stations: r 18.000 → 18.0766 → 18.1530 at z 0 → 2.194 → 4.382 mm, slope `2.00` deg **[measured: mesh_meta]** | same wall; source cap `source_auto_angle_deg 2.0` **[measured: mesh_meta]** |
| wall | `3.0` **[measured: design.json]** | outer sheet offset 3.0 **[measured: grid]** | `wallThicknessMm 3.0` **[measured: mesh_meta]** |
| symmetry | `quarter` **[measured: design.json]** | `quarter`, 49 × 97 **[measured: grid]** | `quadrants "1"`, `yz+xz` **[measured: mesh_meta]** |
| units | mm | mm | metres on disk **[measured: mesh_meta]** |

The commanded mouth W/H are exact in the generator and in the terminal-rim projection; the depth is
emergent (the axial span comes from the meridian law, not from a depth knob). The mesh apex
`249.328` sits `0.105` mm inside the generator's inner max `249.433` because of mesh sampling, and
the stored `x_span_mm 249.5377` is the ptp of the inner+outer grid, which includes the outer sheet's
`-0.105` mm rear start **[inferred from the measured values]**.

### 2.4 Outer envelope, wall and throat

- **Printed horn-only envelope (mesh bbox, full horn): `347.878 × 346.255 × 252.328` mm**
  **[measured: mesh_meta]**. W and H are the mouth fold's projection. The 3 mm shell does not add to
  them because the offset at the returned lip is axial/inward: the regenerated outer grid's x max is
  `171.052` mm, inside the inner grid's `173.939` mm **[measured: grid]**. The depth is the forward
  apex (z=249.328) minus the rear cap (z=-3) **[measured: mesh]**.
- **With the exporter's rear driver flange** (8 mm plate, front at z=-0.1, back at z=-8.1), the
  printed envelope becomes **≈ 347.878 × 346.255 × 257.5 mm** **[estimate]**; the exporter's own
  bbox will be 0.1 mm different because it uses the generator apex, not the mesh apex.
- **Wall: 3.0 mm nominal** **[measured: mesh_meta/design.json]**. It is the generator's in-plane
  offset. The true minimum wall is below 3 mm at the folded lip; the exporter's `min_wall_mm` for
  this design has **not** been measured (Known gaps). On the 2026-12-08 cohort the exporter measured
  2.07-2.77 mm on comparable 3 mm shells **[measured: other cohort, not this design]**.
- **Throat coupling: 18.0 mm exit radius, 2.0 deg exit angle** **[measured: design.json]**,
  confirmed by the z=0 ring at r=18.0 and the first-station slope of 2.00 deg **[measured: mesh]**.
  The source tag `SD1D1001` is a 95-triangle disk at z 0-0.314 mm, area 2.54 cm² **[measured: mesh]**.
- **The mesh's rear cap** is 24 flat triangles at z=-3 mm, 342.4 mm² (a quarter disk of r≈20.9);
  it is the acoustic closure, not a printed feature **[measured: mesh]**.

### 2.5 CAD approach — parts, splits, registration

**Full-horn construction.** Rebuild the saved recipe with the run's embedded brief, not the `.msh`.
The exporter:
1. regenerates the 49 × 97 quarter grid from `design.params["grid"]` + `cfg.brief` **[measured: code]**;
2. fits the inner sheet through those points (the surface the solver meshed) and builds the outer
   sheet from `grid_outer_points(inner, 3.0)` **[measured: code]**;
3. closes the quarter with its two symmetry cut faces, mirrors it about YZ and XZ, and fuses
   **[measured: code]**;
4. fuses the 8 mm rear driver flange (118 mm OD, 18 mm-radius / Ø36 mm bore, no bolt holes)
   **[measured: code]**;
5. exports the full STEP/STL and splits it into closed sections with
   `plan_section_planes(bbox, bed_mm)` and `split_into_sections` **[measured: code]**.

**Parts and split planes for a 350 × 350 × 350 mm printer** **[estimate/assumption]**.

| item | value | label |
|---|---|---|
| whole part, with flange | `347.878 × 346.255 × 257.5` mm | **[estimate]** |
| whole part vs 350 bed | fits with 2.1 mm in X and 3.7 mm in Y total — no room for a brim/skirt; **not a safe single-piece print** | **[inferred from measured/estimated dims]** |
| recommended `--bed-mm` | `330` | **[estimate]** |
| sections produced | 4 quarters | **[measured: code plan]** |
| section cells | `173.939 × 173.127 × 257.428` mm (x/y/z) | **[measured: code plan]** |
| cut planes | x=0 and y=0 (the generator's symmetry planes; equal bins land exactly on them because the part is symmetric) | **[measured: code plan + mesh_meta]** |
| why these planes | the mesh is already quarter; the cut faces are the generator's own symmetry planes, planar by construction; no freeform trimming; the acoustic surface is not cut at an arbitrary station; 4 sections leave >150 mm in X/Y and ~93 mm in Z | **[inferred from the stored geometry]** |

**Registration (to be added; the current export has none).** The exporter's sections are butt-glued
with no dowels, keys or holes **[measured: README]**. For this package:

- **Joining flange (proposal):** `4 mm` thick × `12 mm` wide, in each symmetry plane, on the
  **outer** side of the wall only, with Ø3 mm dowels and M3 screws at 60-80 mm pitch. Two mating
  flanges butt at the symmetry plane and clamp the 3 mm wall. **Thickness 4 mm, width 12 mm**
  **[estimate/design proposal]**. It must not protrude into the mouth aperture and must be trimmed
  where it meets the 118 mm driver flange.
- **Rear joint:** the driver flange's cut faces are `59 × 8` mm rectangles; a 3 mm × 20 mm splice
  plate across each rear cut (screwed into both flange halves) is the simplest rear registration
  **[estimate/design proposal]**.
- **Alternative:** a printed assembly cradle/jig and a butt epoxy joint, with no part modification.
  This is the lowest-risk first build because it keeps the exterior clean; it is weaker than a
  clamped flange **[estimate/design proposal]**.

The 3 mm wall is too thin for internal dowels/keys (an internal flange would intrude on the acoustic
surface), which is why the joining flange is external **[inferred]**.

### 2.6 Print orientation, support and mass

- **Assumed printer: 350 × 350 × 350 mm** **[estimate/assumption]**. The whole part is inside it but
  only by 2.1 mm total in X; the Home part (Design C) exceeds it in X and must be split.
- **Recommended orientation: axis vertical, rear flange on the bed, mouth up.** Height 257.5 mm
  **[estimate]**. The inner surface is the top/inside of an upward-opening funnel, so it is
  support-free; the outer surface is the underside above ~45 deg and takes the support; the returned
  lip is the top overhang **[inferred from the grid/mesh]**.
- **Why not mouth-down:** it puts the inner acoustic surface on the underside and would require
  support inside the horn. **Why not on the cut face:** the wall's cut face is only a 3 mm-wide
  ribbon (plus the flange rectangle), so the first layer is narrow and the part still needs a cradle
  **[inferred]**.
- **Stability:** the quarter shell centroid is at `(81.52, 84.00, 157.49)` mm, radial `117.05` mm
  **[measured: mesh]**; the flange quarter is only r=59 mm. The part is top-heavy: a printed
  base/cradle ring around the flange is required, plus an 8-10 mm brim **[inferred/estimate]**.
- **Support at the mouth lip:** support only on the outer skin behind the lip; do not put support on
  the aperture edge or on the inner surface. Use a 0.2-0.3 mm support interface/gap
  **[estimate/print practice]**.
- **Support at the throat:** the 18 mm-radius (Ø36 mm) bore is a vertical through-hole in the
  flange, so it needs no support; if the slicer bridges the bore, plug it or leave the first-layer
  hole open **[inferred from the open-throat export]**.
- **Mass (first order, excluding supports, split flanges, adhesive and fasteners):**

| component | volume | label |
|---|---:|---|
| mesh shell (quarter × 4, divergence theorem) | `625.4` cm³ | **[measured: mesh]** |
| + driver flange plate (118 mm OD, 18 mm-radius bore, 8 mm thick) | `+79.3` cm³ | **[measured: geometry; exporter constants]** |
| − mesh rear cap inside the bore (r<18, 3 mm) | `-3.1` cm³ | **[measured: mesh]** |
| − flange/cap overlap | `-1.0` cm³ | **[estimate]** |
| **printed part, estimate** | **≈ 701 cm³** | **[estimate]** |
| PETG at 1.27 g/cm³ | **≈ 890 g** | **[estimate]** |
| PLA at 1.24 g/cm³ | ≈ 869 g | **[estimate]** |

A 3 mm wall is about 7 perimeters at a 0.4 mm nozzle **[estimate/print practice]**, so the shell is
effectively solid; no infill reduction is assumed. The estimate excludes supports, the joining
flanges (~10-20 % more if the 4 × 12 mm flanges above are used) and the fasteners.

### 2.7 What is not in the mesh — to be added

Same list as §7. For this design specifically:

- **Driver bolt pattern:** absent; the brief names no driver, so the exporter's 118 mm plate has no
  holes **[measured: code]**. **To be added.**
- **Mounting/baffle flange:** absent from the mesh and from the export; the rear plate is a driver
  flange, not a cabinet interface **[measured: code]**. **To be added.**
- **Rear chamber interface:** absent; the mesh has a 3 mm closed cap and the export opens an
  18 mm-radius (Ø36 mm) bore with an 8 mm plate **[measured: mesh/code]**. **To be added if a rear
  chamber is used.**
- **Baffle blend:** `mounting.aperture_blend_mm` is not in the brief, so the default 0 applies; no
  mouth-to-baffle blend exists **[measured: config.yaml]**. **To be added only by owner decision**
  (a shape change).
- **Split registration:** absent; butt-glued sections only **[measured: README]**. **To be added.**

### 2.8 Repro for this design

The exact commands are in §8; the design dir is
`C:\Users\hunte\Hrns\hornlab-runtime-rev6b\runs\20261212T033943Z-screen-e1d1be\designs\11f1bdb1a69f`
and the run dir is its parent-parent.

---

## 3. Design B — `0bd4e9795ca3` (compact, strictly eligible)

### 3.1 Identity

| field | value | label |
|---|---|---|
| design hash | `0bd4e9795ca3` | **[measured: design.json]** |
| run | same compact run `20261212T033943Z-screen-e1d1be` (`cl1_ffef`, screen, 200 valid) | **[measured: run.json]** |
| score context (not a CAD input) | F `1.45687`, J_v11 `4.71475`; W1 H `79.660` / `4.352`, V `54.542` / `4.175`, worst `4.352` | **[measured: status.json]** |
| design dir | `…\runs\20261212T033943Z-screen-e1d1be\designs\0bd4e9795ca3` | **[measured: path]** |
| brief / short hash / content hash | `compact355_80x50_xo900_c12_v1` / `578fc8ff901f` / `890c15e6…` (same as A) | **[measured: design.json/provenance.json]** |
| config sha / family digest | `3de63ae9fd57` / `880554ca…` | **[measured: run.json/provenance.json]** |
| mesh spec hash | `33915b7b4afc` | **[measured: status.json]** |
| mesh file sha256 | `b4707452a6392a776798fb21e3a0404be011a1d9f17e9bebb5e2daa193d0089a` | **[measured: mesh]** — not recorded; computed |
| parent handoff label | "strictly eligible choice" (FINALIST_REVIEW) because A's V mean is 0.07 deg outside 45-55 | **[measured: FINALIST_REVIEW/status.json]** |

### 3.2 Stored `mesh_meta.json` values

| key | value | label |
|---|---|---|
| `mouth_w_mm` × `mouth_h_mm` | `347.4850993218` × `345.7391090636` | **[measured: mesh_meta]** |
| `x_span_mm` | `249.5674496008427` | **[measured: mesh_meta]** |
| `throat_radius_mm` | `18.0` | **[measured: mesh_meta]** |
| `sampled_clearance_mm` | `12.247890352381342` | **[measured: mesh_meta]** |
| symmetry / wall | `quarter: true`, `row_span: quarter` / `3.0` | **[measured: mesh_meta]** |
| bbox | `[0, 0, -0.003, 0.17374254966090003, 0.1728695545318, 0.2495711735320951]` m | **[measured: mesh_meta]** |
| triangles / nodes / dof | `7546` / `3885` / `3885` (status; `result.n_dof` null) | **[measured: mesh_meta/status.json]** |
| quadrants / symmetry plane | `"1"` / `"yz+xz"` | **[measured: mesh_meta]** |
| resolution | same as A (`5.359375` / `8.0390625` / `2.6796875`) | **[measured: mesh_meta]** |
| terminal rim projection | `347.4850993218` × `345.7391090636` | **[measured: mesh_meta]** |
| surface area / tags | `0.1021805799900097` m²; `SD1G0` 7451, `SD1D1001` 95 | **[measured: mesh_meta]** |
| outer-wall clearance | cap active; capped size `6.7683759408730015`; min curvature `9.046375163130298`; fraction 0.35; rear res `8.0390625`; overshoot 1.25; wall 3.0 | **[measured: mesh_meta]** |
| mesh quality | chord max `1.7604604676725173`, p99 `1.0417256839977775`, median `0.03868092414017346`, 0/11208 above 3 mm; min angle `15.051741073342907`, median `56.496191332286585`, 0 slivers | **[measured: mesh_meta]** |

### 3.3 Commanded vs realised vs solver-bound

| quantity | commanded | realised (generator) | solver-bound |
|---|---|---|---|
| mouth width | `g_width_mm 347.4850993218` **[measured: design.json]** | `347.4850993218` **[measured: grid]** | `347.4850993218` **[measured: mesh_meta]** |
| mouth height | `g_height_mm 345.7391090636` **[measured: design.json]** | `345.7391090636` **[measured: grid]** | `345.7391090636` **[measured: mesh_meta]** |
| axial span | `g_tmax 0.9770332426`, `finish_start 0.76` **[measured: design.json]** | `x_span 249.5674496008427` **[measured: grid]** | inner apex `249.463`; bbox depth `252.571` **[measured: mesh]** |
| throat / angle | `18.0` / `2.0` **[measured: design.json]** | `18.0` / `2.00` deg first stations **[measured: mesh_meta]** | z=0 ring r=18.0 **[measured: mesh]** |
| wall / symmetry | `3.0` **[measured: design.json]** / `quarter` **[measured: design.json]** | `3.0` **[measured: grid]** / `quarter` **[measured: grid]** | `3.0` **[measured: mesh_meta]** / `quadrants "1"`, `yz+xz` **[measured: mesh_meta]** |

### 3.4 Outer envelope, wall and throat

- **Printed horn-only envelope: `347.485 × 345.739 × 252.571` mm** **[measured: mesh_meta]**; with
  the 8 mm driver flange **≈ 347.485 × 345.739 × 257.7 mm** **[estimate]**.
- **Wall 3.0 mm nominal** **[measured: mesh_meta]**; true minimum not measured for this design
  (Known gaps; 2.07-2.77 mm on the 2026-12-08 cohort **[measured: other cohort, not this design]**).
- **Throat 18.0 mm / 2.0 deg** **[measured: design.json]**, z=0 ring r=18.0 and first-station slope
  2.00 deg **[measured: mesh]**.
- The 118 mm driver plate, 18 mm-radius (Ø36 mm) bore and no bolt holes are the same exporter
  default **[measured: code]**.

### 3.5 CAD approach — parts, splits, registration

- Full-horn construction is identical to Design A (§2.5): regenerate the recipe, fit the inner
  sheet, offset the outer sheet 3.0 mm, mirror the quarter to full, fuse the 8 mm flange, export.
- **At `--bed-mm 330`: 4 quarters, cells `173.743 × 172.870 × 257.671` mm**, cuts at x=0 and y=0
  **[measured: code plan]**. The whole part `347.485 × 345.739 × 257.7` fits a 350 bed only with
  ~2.5 mm in X and ~4.3 mm in Y, which is not a safe single-piece print **[inferred]**.
- **Registration:** the same proposed 4 mm × 12 mm external joining flange per symmetry plane, Ø3
  dowels and M3 at 60-80 mm pitch; a 3 mm × 20 mm rear splice plate; or a jig-only butt joint
  **[estimate/design proposal]**. The current export is butt-glued only **[measured: README]**.

### 3.6 Print orientation, support and mass

- Same orientation as A: axis vertical, flange on the bed, mouth up; height 257.7 mm
  **[estimate]**; the inner surface is support-free; support only on the outer skin and the returned
  lip; the 18 mm-radius (Ø36 mm) throat bore is a vertical hole (no support) **[inferred]**.
- The quarter shell centroid is `(80.93, 83.71, 159.14)` mm, radial `116.44` mm **[measured: mesh]**,
  well outside the r=59 flange quarter: a cradle/base ring is required **[inferred]**.
- **Mass:** mesh shell `614.3` cm³ **[measured: mesh]** + flange `79.3` cm³ − rear cap `3.1` cm³
  − overlap `1.0` cm³ ≈ **690 cm³** **[estimate]** → **≈ 876 g PETG** at 1.27 g/cm³, ≈ 855 g PLA at
  1.24 g/cm³ **[estimate]**. Excludes supports, joining flanges and fasteners.

### 3.7 What is not in the mesh — to be added

Same as §7 and §2.7: driver bolt pattern, mounting/baffle flange, rear chamber interface, baffle
blend (`mounting.aperture_blend_mm` absent, default 0 **[measured: config.yaml]**), split
registration. **All to be added**, none present in the mesh or in the current export.

### 3.8 Repro

Same commands as §8; design dir
`C:\Users\hunte\Hrns\hornlab-runtime-rev6b\runs\20261212T033943Z-screen-e1d1be\designs\0bd4e9795ca3`.

---

## 4. Design C — `e914a2d42736` (Home leader)

### 4.1 Identity

| field | value | label |
|---|---|---|
| design hash | `e914a2d42736` | **[measured: design.json]** |
| run | `C:\Users\hunte\Hrns\hornlab-search\runs\20261211T144842Z-screen-f95f7c` (`hyb_ba_fit`, screen) | **[measured: run.json]** |
| run command | `hornlab-search search --resume runs/20261211T144842Z-screen-f95f7c --budget 315 --mode screen` | **[measured: run.json]** |
| run status | `run.json`: status `running`, stop `budget`, created 2026-12-11T14:49:03Z, finished_utc 16:04:06Z; `best.json` written 2026-12-12T03:12:25Z (see §9) | **[measured: run.json/best.json]** |
| score context (not a CAD input) | F `0.58960`, J_v11 `2.21002`; W1 H `76.360` / `1.791`, V `50.296` / `1.700`, worst `1.791` | **[measured: status.json]** |
| design dir | `…\runs\20261211T144842Z-screen-f95f7c\designs\e914a2d42736` | **[measured: path]** |
| brief | `home_two_way_80x50_xo900_w500_steady` | **[measured: design.json]** |
| brief short hash | `c6a7b59f4f44` | **[measured: design.json]** |
| brief content hash | `d5f27c726b673de975ec5814267ef50daa047d8612b6462e23b2b63d7e1129b3` | **[measured: provenance.json]** |
| brief file sha256 | `f289e93c4d5e76ea83392139f59f8918678195aeb0e2ae61bd2e0de570d8850b` | **[measured: provenance.json; recomputed, same]** |
| config sha | `c7a5854295c4` | **[measured: run.json/provenance.json]** |
| family digest | `880554ca…` = `implementation_sha256` | **[measured: provenance.json/design.json]** |
| generators tree sha256 | `8071c18a295701cd740739d302790743c2cc54e2de73977e7acd5c6ccafd0004` (start) / `5aad3f0d…` (resume) | **[measured: provenance.json]** |
| git head at start | `f28a69daa06ae8d9719c9dc42459ad3438af43e7`, branch `task/closeout-scorer-queue-2026-12-10`, dirty (GUI files listed) | **[measured: provenance.json]** |
| mesh spec hash | `33915b7b4afc` | **[measured: status.json]** |
| mesh file sha256 | `a74573b0f120d39c3e68bdfad76e25ef03a0815c127116193544effa7457b1d8` | **[measured: mesh]** — not recorded; computed |

### 4.2 Stored `mesh_meta.json` values

| key | value | label |
|---|---|---|
| `mouth_w_mm` × `mouth_h_mm` | `465.84352450920005` × `311.27540651080017` | **[measured: mesh_meta]** |
| `x_span_mm` | `283.3689376274089` | **[measured: mesh_meta]** |
| `throat_radius_mm` | `18.0` | **[measured: mesh_meta]** |
| `sampled_clearance_mm` | `11.839651246980317` | **[measured: mesh_meta]** |
| symmetry / wall | `quarter: true`, `row_span: quarter` / `3.0` | **[measured: mesh_meta]** |
| bbox | `[0, 0, -0.003, 0.2329217622546, 0.1556377032554001, 0.28322366755918066]` m | **[measured: mesh_meta]** |
| triangles / nodes / dof | `8949` / `4601` / `4601` (status; `result.n_dof` null) | **[measured: mesh_meta/status.json]** |
| quadrants / symmetry plane | `"1"` / `"yz+xz"` | **[measured: mesh_meta]** |
| resolution | mouth `5.359375`, rear `8.0390625`, throat `2.6796875` | **[measured: mesh_meta]** |
| terminal rim projection | `465.84352450920005` × `311.27540651080017` | **[measured: mesh_meta]** |
| surface area / tags | `0.11827816530059966` m²; `SD1G0` 8854, `SD1D1001` 95 | **[measured: mesh_meta]** |
| outer-wall clearance | cap active; capped size `6.599308782064829`; min curvature `8.625981473407363`; fraction 0.35; rear res `8.0390625`; overshoot 1.25; wall 3.0 | **[measured: mesh_meta]** |
| mesh quality | chord max `1.7357715680493206`, p99 `1.0253678216658149`, median `0.026942978316010398`, 0/13298 above 3 mm; min angle `15.075440740913034`, median `57.10305826456142`, 0 slivers | **[measured: mesh_meta]** |

### 4.3 Commanded vs realised vs solver-bound

| quantity | commanded | realised (generator) | solver-bound |
|---|---|---|---|
| mouth width | `g_width_mm 465.8435245092` **[measured: design.json]** | `465.8435245092` **[measured: grid]** | `465.84352450920005` **[measured: mesh_meta]** |
| mouth height | `g_height_mm 311.2754065108` **[measured: design.json]** | `311.2754065108` **[measured: grid]** | `311.27540651080017` **[measured: mesh_meta]** |
| axial span | `g_tmax 0.9770332426`, `finish_start 0.76` **[measured: design.json]** | `x_span 283.3689376274089` **[measured: grid]** | inner apex `283.264`; bbox depth `286.224` **[measured: mesh]** |
| throat / angle | `18.0` / `2.0` **[measured: design.json]** | `18.0` / `2.00` deg first stations **[measured: mesh_meta]** | z=0 ring r=18.0 **[measured: mesh]** |
| wall / symmetry | `3.0` **[measured: design.json]** / `quarter` **[measured: design.json]** | `3.0` **[measured: grid]** / `quarter` **[measured: grid]** | `3.0` **[measured: mesh_meta]** / `quadrants "1"`, `yz+xz` **[measured: mesh_meta]** |

### 4.4 Outer envelope, wall and throat

- **Brief envelope: `500 × 390 × 300` mm** (`max_mouth_w_mm` / `max_mouth_h_mm` / `max_depth_mm`)
  **[measured: config.yaml/brief]**. The realised horn is **`465.844 × 311.275 × 286.224` mm**
  **[measured: mesh_meta]**; with the 8 mm driver flange **≈ 465.844 × 311.275 × 291.3 mm**
  **[estimate]**.
- Margins to the brief: width `-34.156`, height `-78.725`, depth `-13.776` mm; `size_utilization`
  `0.9540788918639356`, `product_fit: inside` **[inferred from the measured dims; status.json has
  the fractional margins]**.
- **Wall 3.0 mm nominal** **[measured: mesh_meta]**; true minimum not measured for this design.
- **Throat 18.0 mm / 2.0 deg** **[measured: design.json]**, z=0 ring r=18.0 and first-station slope
  2.00 deg **[measured: mesh]**.

### 4.5 CAD approach — parts, splits, registration

- **At `--bed-mm 330`: 2 halves, cells `232.922 × 311.275 × 291.324` mm**, cut at x=0 only (the
  Home's y extent 311.275 < 330, so no y cut) **[measured: code plan]**. The full part is 465.844 mm
  wide and **exceeds the 350 mm bed in X**, so a split is mandatory **[measured: mesh_meta]**.
- The x=0 cut is the H symmetry plane; the two halves are mirror images. The cut face is planar by
  construction, the acoustic surface is untouched, and each half fits with ~39 mm in Y and ~59 mm in
  Z **[inferred from the plan]**.
- **Registration:** the same proposed 4 mm × 12 mm external joining flange along the x=0 cut, Ø3
  dowels and M3 at 60-80 mm pitch; the 3 mm × 20 mm rear splice plate across the 59 × 8 mm flange
  halves; or a jig-only butt joint **[estimate/design proposal]**. The current export is butt-glued
  only **[measured: README]**.
- The 8 mm driver flange is 118 mm OD, 18 mm-radius bore, no holes **[measured: code]**.

### 4.6 Print orientation, support and mass

- **Recommended orientation: axis vertical, rear flange on the bed, mouth up**; height 291.3 mm
  **[estimate]**; the inner surface is support-free; the outer skin and the returned lip take the
  support; the 18 mm-radius (Ø36 mm) throat bore is a vertical hole (no support) **[inferred]**.
- **Stability:** the half's shell centroid is at `(103.41, 0, 183.35)` mm (the quarter centroid
  `(103.41, 74.14, 183.35)` mirrored in y) **[measured: mesh]**, and the half flange is only r=59 mm,
  so the part is top-heavy: a cradle/base ring and a brim are required **[inferred]**.
- **Mass:** mesh shell `709.9` cm³ **[measured: mesh]** + flange `79.3` cm³ − rear cap `3.1` cm³
  − overlap `1.0` cm³ ≈ **785 cm³** **[estimate]** → **≈ 997 g PETG** at 1.27 g/cm³, ≈ 974 g PLA at
  1.24 g/cm³ **[estimate]**. Excludes supports, joining flanges and fasteners.

### 4.7 What is not in the mesh — to be added

Same as §7 and §2.7: driver bolt pattern, mounting/baffle flange, rear chamber interface, baffle
blend (`mounting.aperture_blend_mm` absent), split registration. **All to be added.** The Home's
mouth is the shallowest returned lip of the three (≈20 mm forward of the widest ring at the apex
azimuth) but it is still not a flat face, so a flat baffle still needs a spacer or a rear mount
**[inferred from the measured z values]**.

### 4.8 Repro

Same commands as §8; design dir
`C:\Users\hunte\Hrns\hornlab-search\runs\20261211T144842Z-screen-f95f7c\designs\e914a2d42736`.

---

## 5. Cross-design print plan (assumed 350 × 350 × 350 mm **[estimate/assumption]**)

| design | horn W×H×D (mm) | with 8 mm flange (mm) | vs 350 bed | `--bed-mm 330` result | section cell (mm) **[measured: code plan]** |
|---|---|---|---|---|---|
| A `11f1bdb1a69f` | 347.878 × 346.255 × 252.328 **[measured: mesh_meta]** | ≈347.878 × 346.255 × 257.5 **[estimate]** | fits, but only ~2.1 / 3.7 mm total in X/Y; **not a safe single piece** | 4 quarters, cuts at x=0, y=0 **[measured: code]** | 173.939 × 173.127 × 257.428 |
| B `0bd4e9795ca3` | 347.485 × 345.739 × 252.571 **[measured: mesh_meta]** | ≈347.485 × 345.739 × 257.7 **[estimate]** | fits, ~2.5 / 4.3 mm total; **not a safe single piece** | 4 quarters, cuts at x=0, y=0 **[measured: code]** | 173.743 × 172.870 × 257.671 |
| C `e914a2d42736` | 465.844 × 311.275 × 286.224 **[measured: mesh_meta]** | ≈465.844 × 311.275 × 291.3 **[estimate]** | **exceeds 350 in X**; split mandatory | 2 halves, cut at x=0 **[measured: code]** | 232.922 × 311.275 × 291.324 |

`--bed-mm 330` is a **self-imposed** section size, not the physical bed: it leaves ~20 mm
**[estimate]** for a brim/skirt and first-layer tolerance, and it makes the equal-bin split land on
the symmetry planes. At `--bed-mm 350` the compact exports as **one** piece (347.9 × 346.3 × 257.5),
which "fits" the cube but leaves no room for a brim; do not treat that as printable. The default
`--bed-mm 250` gives 8 sections for the compact because it adds a horizontal cut at z≈120.6 mm,
which is **not** a symmetry plane; use 330 instead **[measured: code plan]**.

---

## 6. Mass estimates (common table)

| design | mesh shell (cm³) | + flange (cm³) | − rear cap (cm³) | − overlap (cm³) | printed part (cm³) | PETG 1.27 (g) | PLA 1.24 (g) |
|---|---:|---:|---:|---:|---:|---:|---:|
| A `11f1bdb1a69f` | 625.4 **[measured: mesh]** | +79.3 **[measured: geometry]** | −3.1 **[measured: mesh]** | −1.0 **[estimate]** | ≈701 **[estimate]** | ≈890 **[estimate]** | ≈869 **[estimate]** |
| B `0bd4e9795ca3` | 614.3 **[measured: mesh]** | +79.3 **[measured: geometry]** | −3.1 **[measured: mesh]** | −1.0 **[estimate]** | ≈690 **[estimate]** | ≈876 **[estimate]** | ≈855 **[estimate]** |
| C `e914a2d42736` | 709.9 **[measured: mesh]** | +79.3 **[measured: geometry]** | −3.1 **[measured: mesh]** | −1.0 **[estimate]** | ≈785 **[estimate]** | ≈997 **[estimate]** | ≈974 **[estimate]** |

These are **estimates, not measurements**: they exclude supports, the proposed joining flanges,
adhesive, fasteners and any printer shrink compensation. The mesh-shell volume is the solid wall
between the inner and outer sheets (divergence theorem on the stored closed shell); the flange volume
is `π(59²−18²)·8`; the rear cap is the 3 mm acoustic closure that the printed export replaces with an
open 18 mm-radius (Ø36 mm) bore.

---

## 7. What is not in the mesh and must be added in CAD

| item | `mesh.msh` | `export_solid.py` | action |
|---|---|---|---|
| driver aperture | closed by a 3 mm rear cap at z=-3 **[measured: mesh]** | open 18 mm-radius (Ø36 mm) bore through the flange **[measured: code]** | keep the export's open bore; match the driver's actual exit |
| driver bolt pattern | absent | **absent** — brief names no driver; plate 118 mm OD, no holes **[measured: code]** | **to be added** (model/PCD/thread/gasket) |
| mounting / baffle flange | absent | absent (the rear plate is a driver flange) | **to be added** |
| rear chamber interface | absent | absent | **to be added if a rear chamber is used** |
| mouth-to-baffle blend | absent | absent (`mounting.aperture_blend_mm` default 0) | **to be added only by owner decision** (shape change) |
| split registration | absent | absent (butt-glued sections) | **to be added** (flange or jig) |
| gasket / fasteners / terminals | absent | absent | **to be added** |
| paint / finish / printer compensation | absent | absent | **to be added** |
| cabinet / crossover / driver BOM | absent | absent | out of this file's scope (speaker package) |

The mouth is a **returned lip** in all three (z ranges in §1.4). A flat baffle with a mouth cut-out
is a legitimate early mock-up only if it stands off with a gasket/spacer or the horn is mounted by
its rear flange; it is not a sealing interface to the printed rim **[inferred]**.

---

## 8. Exact repro commands and absolute paths

Run from `C:\Users\hunte\Hrns\hornlab-search`. The interpreter is the project `.venv`
(Python 3.12.10) **[measured: provenance/toolchain]**.

### 8.1 Paths

```text
compact run:   C:\Users\hunte\Hrns\hornlab-runtime-rev6b\runs\20261212T033943Z-screen-e1d1be
  config:      ...\config.yaml
  provenance:  ...\provenance.json
  design A:    ...\designs\11f1bdb1a69f   (design.json, mesh.msh, mesh_meta.json, metrics.json, status.json)
  design B:    ...\designs\0bd4e9795ca3
  duplicate:   C:\Users\hunte\Hrns\hornlab-search\runs\20261212T033943Z-screen-e1d1be  (byte-identical mesh; §9)
home run:      C:\Users\hunte\Hrns\hornlab-search\runs\20261211T144842Z-screen-f95f7c
  config:      ...\config.yaml
  provenance:  ...\provenance.json
  design C:    ...\designs\e914a2d42736
briefs:
  C:\Users\hunte\Hrns\hornlab-search\examples\briefs\compact355_2026-12-12\compact355_80x50_xo900_c12_v1.yaml
  C:\Users\hunte\Hrns\hornlab-search\examples\briefs\home_two_way_2026-12-08\home_two_way_80x50_xo900_w500_steady.yaml
```

### 8.2 Identity, `mesh_meta` and `status.json`

```powershell
$PY = "C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe"
$dirs = @(
  "C:\Users\hunte\Hrns\hornlab-runtime-rev6b\runs\20261212T033943Z-screen-e1d1be\designs\11f1bdb1a69f",
  "C:\Users\hunte\Hrns\hornlab-runtime-rev6b\runs\20261212T033943Z-screen-e1d1be\designs\0bd4e9795ca3",
  "C:\Users\hunte\Hrns\hornlab-search\runs\20261211T144842Z-screen-f95f7c\designs\e914a2d42736"
)
foreach ($d in $dirs) {
  & $PY -c "import json,pathlib,sys; p=pathlib.Path(sys.argv[1]); j=json.loads((p/'design.json').read_text()); m=json.loads((p/'mesh_meta.json').read_text()); print(p.name, j['design_hash'], j['generator']['brief'], j['generator']['brief_hash']); print(' meta', {k:m['grid']['meta'][k] for k in ('mouth_w_mm','mouth_h_mm','x_span_mm','throat_radius_mm','sampled_clearance_mm','quarter','row_span')}); print(' bbox', m['result']['bbox_m'], 'n_dof', m['result']['n_dof'], 'nodes', m['summary']['n_nodes'], m['result']['quadrants'], m['result']['symmetry_plane'])" $d
}
foreach ($d in $dirs) {
  & $PY -c "import json,pathlib,sys; s=json.loads((pathlib.Path(sys.argv[1])/'status.json').read_text()); t=s['terms']; f=s['size_feasibility']; print(pathlib.Path(sys.argv[1]).name, 'F', t['fit_raw'], 'J', t['J_v11'], 'w1H', t['w1_h_mean_deg'], t['w1_h_rms_deg'], 'w1V', t['w1_v_mean_deg'], t['w1_v_rms_deg'], 'WHD', f['width_mm'], f['height_mm'], f['depth_mm'], 'util', f['max_utilization'], 'n_dof', f['n_dof'])" $d
}
```

### 8.3 Mesh bbox, shell volume, lip apex, sha256

```powershell
$PY = "C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe"
$dirs = @(
  "C:\Users\hunte\Hrns\hornlab-runtime-rev6b\runs\20261212T033943Z-screen-e1d1be\designs\11f1bdb1a69f",
  "C:\Users\hunte\Hrns\hornlab-runtime-rev6b\runs\20261212T033943Z-screen-e1d1be\designs\0bd4e9795ca3",
  "C:\Users\hunte\Hrns\hornlab-search\runs\20261211T144842Z-screen-f95f7c\designs\e914a2d42736"
)
foreach ($d in $dirs) {
  & $PY -c "import hashlib,pathlib,numpy as np,sys; from hornlab_search.mesh.build import read_msh_summary; p=pathlib.Path(sys.argv[1])/'mesh.msh'; s,xyz,tri=read_msh_summary(p, return_arrays=True); q=xyz[tri]; V=abs((q[:,0]*np.cross(q[:,1],q[:,2])).sum()/6.0); print(pathlib.Path(sys.argv[1]).name, hashlib.sha256(p.read_bytes()).hexdigest()); print('  bbox', s['bbox_m'], 'fullV_cm3', round(V*4*1e6,1), 'apex', np.round(xyz[np.argmax(xyz[:,2])]*1e3,2), 'tris', s['n_triangles'], 'nodes', s['n_nodes'])" $d
}
```

### 8.4 Section plan (pure function; no files written)

```powershell
$PY = "C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe"
$dirs = @(
  "C:\Users\hunte\Hrns\hornlab-runtime-rev6b\runs\20261212T033943Z-screen-e1d1be\designs\11f1bdb1a69f",
  "C:\Users\hunte\Hrns\hornlab-runtime-rev6b\runs\20261212T033943Z-screen-e1d1be\designs\0bd4e9795ca3",
  "C:\Users\hunte\Hrns\hornlab-search\runs\20261211T144842Z-screen-f95f7c\designs\e914a2d42736"
)
foreach ($d in $dirs) {
  & $PY -c "import json,pathlib,sys; from types import SimpleNamespace; from hornlab_search.mesh.export_solid import plan_section_planes; m=json.loads((pathlib.Path(sys.argv[1])/'mesh_meta.json').read_text()); b=m['result']['bbox_m']; W=2*b[3]*1e3; H=2*b[4]*1e3; Z=b[5]*1e3+8.1; bx=SimpleNamespace(min=SimpleNamespace(X=-W/2,Y=-H/2,Z=-8.1), size=SimpleNamespace(X=W,Y=H,Z=Z)); print(pathlib.Path(sys.argv[1]).name, 'W/H/D mm', round(W,3), round(H,3), round(b[5]*1e3-b[2]*1e3,3), 'export Z', round(Z,3)); print('  bed330', plan_section_planes(bx,330.0)); print('  bed350', plan_section_planes(bx,350.0))" $d
}
```

### 8.5 Generator grid / terminal ring (CPU regeneration, no mesh)

```powershell
$PY = "C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe"
$pairs = @(
  @("C:\Users\hunte\Hrns\hornlab-runtime-rev6b\runs\20261212T033943Z-screen-e1d1be","11f1bdb1a69f"),
  @("C:\Users\hunte\Hrns\hornlab-runtime-rev6b\runs\20261212T033943Z-screen-e1d1be","0bd4e9795ca3"),
  @("C:\Users\hunte\Hrns\hornlab-search\runs\20261211T144842Z-screen-f95f7c","e914a2d42736")
)
foreach ($p in $pairs) {
  & $PY -c "import json,sys; from pathlib import Path; from hornlab_search.config import load_config; from hornlab_search.types import Design; from hornlab_search.mesh.export_solid import regenerate_grid, outer_grid, grid_span; run=Path(sys.argv[1]); h=sys.argv[2]; d=json.loads((run/'designs'/h/'design.json').read_text()); cfg=load_config(run/'config.yaml'); inner,meta=regenerate_grid(Design(d['family'],d['params']),cfg); span,half,half_xz,closed=grid_span(meta); outer=outer_grid(inner,3.0,span=span,half=half,half_xz=half_xz,closed=closed); print(h, inner.shape, 'inner z',round(inner[:,:,2].min(),3),round(inner[:,:,2].max(),3),'outer z',round(outer[:,:,2].min(),3),round(outer[:,:,2].max(),3),'terminal',round(inner[:,-1,2].min(),2),round(inner[:,-1,2].max(),2))" $p[0] $p[1]
}
```

### 8.6 Brief hashes

```powershell
$PY = "C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe"
& $PY -c "import hashlib,pathlib; ps=[r'examples\briefs\compact355_2026-12-12\compact355_80x50_xo900_c12_v1.yaml', r'examples\briefs\home_two_way_2026-12-08\home_two_way_80x50_xo900_w500_steady.yaml']; [print(p, hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()) for p in ps]"
```

### 8.7 CAD export (not run for this draft; writes files)

```powershell
$EXE = "C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\hornlab-search.exe"
# compact run: --top 2 exports rank1 11f1bdb1a69f and rank2 0bd4e9795ca3
& $EXE export-step --run "C:\Users\hunte\Hrns\hornlab-runtime-rev6b\runs\20261212T033943Z-screen-e1d1be" --top 2 --bed-mm 330 --out "<OUT>\compact"
# home run: --top 1 exports rank1 e914a2d42736
& $EXE export-step --run "C:\Users\hunte\Hrns\hornlab-search\runs\20261211T144842Z-screen-f95f7c" --top 1 --bed-mm 330 --out "<OUT>\home"
```

**Not run here** because it writes STEP/STL files and this draft is read-only: no `min_wall_mm`, no
inner-surface deviation, no `open_throat_mm` and no section validity/volume report exist yet for
these three. That is a Known gap, not a pass.

### 8.8 Observed output of §8.2 and §8.3 (2026-12-12)

```text
11f1bdb1a69f F 1.4511504736531138 J 4.998712783674369 w1H 78.98675623630677 4.2748214358425525 w1V 55.06784919694876 4.25080827798692 WHD 347.87821780190006 346.2549012083 252.3281956991704 util 1.0083426602953625 n_dof 3976
0bd4e9795ca3 F 1.456871849053076 J 4.71475479227853 w1H 79.65958286924649 4.3522851576451185 w1V 54.54248967812693 4.1747055200489545 WHD 347.4850993218001 345.7391090636 252.57117353209506 util 1.0072031864400002 n_dof 3885
e914a2d42736 F 0.5895967549759342 J 2.2100193183944414 w1H 76.3601292913376 1.7913577769110924 w1V 50.296157480716516 1.6998897378660702 WHD 465.84352450920005 311.2754065108002 286.2236675591807 util 0.9540788918639356 n_dof 4601
```

```text
11f1bdb1a69f f1c15b5a3497dd277d9eb28294624279dfc24bc922464f10169921a2447b72e8
  bbox (0.0, 0.0, -0.0030000000000000022, 0.17393910890095002, 0.17312745060415, 0.24932819569917042) fullV_cm3 625.4 apex [111.37 132.96 249.33] tris 7729 nodes 3976
0bd4e9795ca3 b4707452a6392a776798fb21e3a0404be011a1d9f17e9bebb5e2daa193d0089a
  bbox (0.0, 0.0, -0.003000000000000001, 0.17374254966090003, 0.1728695545318, 0.2495711735320951) fullV_cm3 614.3 apex [106.85 137.43 249.57] tris 7546 nodes 3885
e914a2d42736 a74573b0f120d39c3e68bdfad76e25ef03a0815c127116193544effa7457b1d8
  bbox (0.0, 0.0, -0.003000000000000001, 0.2329217622546, 0.1556377032554001, 0.28322366755918066) fullV_cm3 709.9 apex [134.34 135.17 283.22] tris 8949 nodes 4601
```

---

## 9. Record notes and contradictions checked

1. **Home depth: the task prompt's 274 mm is not in the stored record.** The Home brief says
   `max_depth_mm: 300.0` **[measured: config.yaml/brief]**, and the realised depth is
   `286.2236675591807` mm **[measured: status.json]**. The brief, config, design and status records
   read here contain no 274. This package uses 300 (brief) and 286.224 (realised). The 500 × 390
   figures in the parent prompt are the brief envelope; the realised horn is 465.844 × 311.275 mm.
2. **Compact width is over the brief.** Realised 347.878 / 347.485 mm vs the brief's
   `max_mouth_w_mm 345.0` = +2.878 / +2.485 mm (+0.83 % / +0.72 %), `product_fit: outside`
   **[measured: mesh_meta/status.json/config.yaml]**. It is inside the run's `g_width` bound of
   `355.6` mm and inside the soft policy (`enforce: false`, `max_utilization: 1.3`,
   `candidate_limits_mm [448.5, 455.0, 338.0]`) **[measured: config.yaml/run.json]**. This is a
   soft size outcome, not a geometry refusal.
3. **"Best strict" is a selection label, not a stored flag.** `run.json` `strict` is the CMA
   protocol (`strict-cma-v1`) **[measured: run.json]**. `FINALIST_REVIEW.md` names
   `0bd4e9795ca3` the strictly eligible choice because `11f1bdb1a69f`'s V mean is 55.07 deg, 0.07
   deg outside the 45-55 corridor **[measured: FINALIST_REVIEW/status.json]**.
4. **The compact run exists twice, byte-identically.** `mesh_meta.result.path` points at
   `hornlab-search\runs\…`, while this package's design dirs are under `hornlab-runtime-rev6b\runs\…`.
   Both copies exist and the mesh sha256 matches **[measured: mesh]**. Use the runtime path named in
   the task; the other is a duplicate, not a different solve.
5. **`mesh_meta.result.n_dof` is null** for all three; `status.json` reports `n_dof` = node count
   (3976 / 3885 / 4601) **[measured: mesh_meta/status.json]**. Use the status value; do not read the
   null as "no dofs".
6. **`record_digest` is `not_recorded`** in every design.json **[measured: design.json]**. The
   implementation sha256 is recorded and equals the provenance family digest; the saved recipe
   identity is the design hash.
7. **The mesh file sha256 is not recorded** in design.json, mesh_meta.json or status.json. The
   values in this file are computed from the stored files and are reproducible with §8.3.
8. **The Home run's `run.json` says `status: running`** even though it has `finished_utc`
   `2026-12-11T16:04:06Z`, `stop_reason: budget` and a later `best.json`
   (`2026-12-12T03:12:25Z`) **[measured: run.json/best.json]**. The design record itself is
   `ok: true` and fully scored; this is a run-log state inconsistency, not a geometry gap.
9. **The Home start was dirty** (`git_head f28a69da…`, 12 modified GUI/tooling paths)
   **[measured: provenance.json]**. The geometry digest is recorded and identical to the clean
   compact run's family digest `880554ca…` **[measured: provenance.json]**.
10. **No neutral/replay parity record is stored with these three designs.** The exporter regenerates
    the saved recipe with the run's embedded brief; if a different brief is substituted, the geometry
    changes **[measured: code]**. Use each design's own run config.

---

## Known gaps

What a CAD operator still needs before a printable prototype. Numbers here repeat values labelled
earlier in this file; the section that carries the label and source is named where it matters.

1. **Compression driver identity and interface.** No driver model is named in either brief. Needed:
   exit diameter confirmation, bolt circle / hole count / thread, gasket, fastener length, and
   whether an adaptor is allowed. The current export is a 118 mm OD plate with an 18 mm-radius
   (Ø36 mm) bore and **no bolt holes**; the driver interface is **to be added**.
2. **Mounting/baffle interface.** No cabinet or baffle drawing exists. The mouth is a returned lip
   in all three (widest-ring z 96-204 / 98-211 / 149-264 mm; lip apex 249.3 / 249.6 / 283.2 mm), so
   a flat baffle cannot seal to it without a spacer/gasket or a rear-mounted flange. The interface is
   **to be added**.
3. **The printable export has not been run for these three.** Needed: STEP/STL, exporter
   `min_wall_mm`, inner-surface deviation p95/max, `open_throat_mm`, section validity/volume report,
   and the exported bbox (the estimates here are mesh+constant, not the tool's own report). Run §8.7.
4. **Printed minimum wall and lip-edge thickness.** The nominal 3.0 mm is an in-plane offset; the
   true minimum is below it at the returned lip. On the 2026-12-08 cohort the exporter measured
   2.07-2.77 mm; these three are unmeasured. A lip fillet would change the acoustic edge and needs an
   owner decision, not a silent CAD cleanup.
5. **Split registration.** The exporter's sections are butt-glued with flat faces and no dowels,
   keys or holes. Needed: a chosen scheme (the proposed 4 mm × 12 mm external joining flange + Ø3
   dowels + M3, or a printed cradle/jig), with drawings and a glue procedure. **To be added.**
6. **Print trial.** No slicer-verified orientation, support or first-article exists. The recommended
   start is axis-vertical, rear flange on the bed, mouth up, with a brim and a base/cradle ring
   (the quarter shell centroid is at radial 117 / 116 / 127 mm, and the Home half's centroid is
   103.4 mm from its cut plane — all outside the r=59 flange), and support only on the outer skin
   and returned lip. Verify with a test section before printing a full horn.
7. **Material and print profile.** PETG 1.27 g/cm³ is assumed only for the mass estimate; no
   nozzle/perimeter/infill/shrinkage spec exists. The mass excludes supports, joining flanges,
   adhesive and fasteners.
8. **Rear chamber.** No volume, interface or gasket is defined. The mesh has a 3 mm closed acoustic
   cap; the export opens an 18 mm-radius (Ø36 mm) bore and adds an 8 mm plate. A rear chamber is
   **to be added** if the design uses one.
9. **Mouth-to-baffle blend.** `mounting.aperture_blend_mm` is absent from both briefs (default 0).
   Adding a blend is a shape change and needs an owner decision and a re-check, not a CAD default.
10. **Envelope sign-off.** The compact width (347.878 / 347.485 mm) exceeds the brief's 345.0 mm by
    2.878 / 2.485 mm (inside the 355.6 mm bound). The owner/selection must accept the prototype
    envelope; the compact candidates also fail the 4.0 deg wobble gate and are not promotion-eligible.
11. **Record fields to close.** `mesh_meta.result.n_dof` is null (use the status node count);
    `record_digest` is `not_recorded`; the mesh sha256 is not recorded (the values here are computed);
    the Home `run.json` still says `status: running`. None of these changes the geometry, but all
    four should be fixed in the record before a build release.
12. **Not established.** No installed speaker solve, no acoustic verdict, no claim that the printed
    horn measures like the BEM result. This file is the horn CAD/print-split draft only.
