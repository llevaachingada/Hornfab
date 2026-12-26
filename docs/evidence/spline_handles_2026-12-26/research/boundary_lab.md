# boundary_lab (agent report, 2026-12-26, read-only)

Agent output, saved as received. Corrections are in check_repo.md and check_sources.md; they win.

## Summary

Boundary Lab ships no optimizer, no loft or spline editor, no control-point handles and no shape gradients. Searching its own code on all 6 published branches returned zero hits. The GA, topology-optimization and lofted-waveguide work is only talked about publicly. One trace exists: on 2026-12-23 the author added `geometry_providers/ath_optimizer/` to .gitignore, so a private Ath optimizer plugin probably exists. There is nothing to copy.

It ships three useful things: a geometry plugin API (in-memory mesh in, solve and results out, and written with optimizers in mind), .msh import, and Ath. Our HornFab plugin already turns searched knobs into sliders in its window, so new handle knobs should appear there without Boundary Lab changes (inferred, not run).

Our pinned mesher does have a spline-handle horn family, FREEFORM: H and V profile anchors with tangents, plus cross-section stations. It is close to what the author describes, and we already searched it (`freeform_sculpt`, 11 knobs). It cannot hold the example horn. That horn rolls back at the lip, and its cross-section is pinched at the diagonals. FREEFORM requires increasing z, superellipse exponent 2 or more, and convex sections. Measured misfit is about 8 mm rms and 25 mm max, even with 14 anchors per plane.

The reusable entry is the mesher's point-grid builder, which record_body already uses. It accepts any smooth grid, passes a spline surface through it, and our STEP export uses the same fit.

From this lane, your leading candidate holds: exact host grid plus a smooth low-dimensional displacement. Rebuilding the host from a few lofted sections would lose the exact zero-edit control.

## Report

## 1. What was checked

- `C:/Users/hunte/Github/boundary-lab-hornfab` at 5033c9d (v0.5.1, BEAT Engine 0.15.0). This equals public `main` on 2026-12-26 (GitHub API).
- `C:/Users/hunte/Github/boundary-lab` at 15f9a89 (2026-11-02), an older clone.
- `beat-engine-gpu-test` is empty.
- The running GUI was not touched.

## 2. Shipped versus only talked about

| Feature | In shipped code? | Evidence |
|---|---|---|
| Loft, NURBS, B-spline, Bezier geometry | **No** | `git grep` over src, docs, scripts, geometry_providers on 6 remote branches: 0 files. The only `Spline` hits are a display line (`src/blab/ui/balloon.py:807`) and Ath's own `.geo` output |
| Shape handles | **No** | The gizmos and radar control belong to observation planes, not geometry |
| GA, CMA, BO, topology, evolutionary | **No** | Same grep: 0 files. The only optimizer call fits a superellipse exponent to a *beam contour* (`src/blab/ui/balloon.py:33,1286`) |
| Shape gradient or adjoint | **No** | "Adjoint" hits are the BEM adjoint double-layer operator. `pressure_gradient_v1` is the field gradient for particle velocity. ChainRules/Enzyme appear only as optional extensions in Julia manifests |
| Goal, score, ranking, design archive | **No** | `02_WHAT_EACH_TOOL_HAS.md` section B; an outside review agrees (github.com/timini/horn-simulation/issues/78) |
| Ear-canal or organic waveguide | **No mention** | grep over code, docs and examples: 0 |
| Waveguide generator | **Ath only** (external exe) | `src/blab/ath.py`, `src/blab/generators/ath.py` |
| Parametric box | Yes | `geometry_providers/vented_enclosure`: Gmsh OCC boxes and revolved lines/arcs. Its README says the iterative SPL/volume optimizer is not implemented |

**Signs of private optimizer work**
- Commit ce4ce18 (2026-12-23, "Add generator plugin to .gitignore") ignores `geometry_providers/ath_optimizer/`; 05b797a tidies the line (`.gitignore:329`). [measured] A private plugin that optimizes Ath parameters is the natural reading. [inferred]
- The plugin doc tells providers to move expensive optimization to a worker, and to use `result(job_id)` to match an optimizer evaluation to its request (`docs/advanced/geometry-provider-api.md:557,674`).
- BEAT Engine's public WorkerCleanup doc says its `cuda_reuse` policy is meant for rapid successive solves such as optimizers.

**Public talk**
- The Salford webinar page (25 Nov 2026) bio says recent work uses topology optimization and evolutionary algorithms on GPU. It links a talk and a separate Q&A video. [published, page read] https://acoustics.salford.ac.uk/2026/11/19/webinar-25-11-26-accelerating-iterative-loudspeaker-design-with-boundary-lab/
- Search summaries say the Solana waveguide came from a genetic algorithm driving Ath, and that Solana 2.0 took 5 days, 12 runs and about 4,400 profiles, with a 0-100 directivity score as fitness. [published, **search summary only**; diyAudio returned 403, so the posts were not opened]
- If right, his *documented* GA searched Ath formula knobs. The lofted ear-canal design would be a separate, later method. [inferred]
- The Q&A video page gave no transcript, so I could not confirm the loft statement at source.

## 3. Geometry into Boundary Lab

- **Input:** triangle meshes with named physical groups. Either an imported `.msh`, or in-memory `MeshData` (points, triangles, tags). BEM needs linear triangles. There is no CAD surface format; CAD entity tags are outside the contract.
- **Projects:** `.blab.json` (schema 10) or a portable `.blab` package. In-memory meshes are embedded in the project.
- **Plugin route:** a folder with `provider.json`, a backend, and an optional Qt editor. The host offers `generate`, `solve`, `result` and `subscribe`.
- **Limits for a search loop:** one active solve plus one pending, GUI-hosted, frequencies owned by the host. Good for hand-dragging handles, poor for overnight batches.

| CAD source | Route |
|---|---|
| Gmsh OCC lofts | `addThruSections` or `addBSplineSurface`, mesh, `.msh` or `MeshData` |
| build123d / CadQuery / Onshape | STEP, Gmsh import, name faces, `.msh`. build123d 0.13.0 is in our .venv; CadQuery is not |
| Fusion | Author's add-in `fusiontomsh` exports visible bodies straight to `.msh` |
| STEP inside Boundary Lab | PR #56 (STEP to mesh assembly) was **closed unmerged** 2026-11-24; its author says it stays a separate plugin for now |

Topology changes between candidates (face splits, tag changes) are the usual risk of CAD lofts in a loop. A fixed point grid avoids it. [inferred]

**Licences**
- Boundary Lab and BEAT Engine: GPL-3.0.
- Our mesher: AGPL-3.0-or-later.
- `fusiontomsh`: CC BY-NC 4.0.
- Ath: described as free for non-commercial use (`docs/macos-ath-setup.md:16`).
- Exchanging files between separate processes creates no combined work, per our earlier review (`docs/research/boundary_lab_0.5/bl_inventory.md` section 9; not legal advice).

## 4. Our bridge already carries handles

`hornlab_search/system/boundarylab/link.py:213-238` builds one slider per searched knob, and first checks that the sliders reproduce the exact horn. The panel draws whatever it is given (`geometry_providers/hornfab/panel/editor.py:143-163`). New spline-displacement knobs on a frozen host should therefore show up as sliders with no Boundary Lab change. [inferred; not run, and I did not confirm a `canonical_record_v2` horn passes the bridge]

## 5. hornlab_mesher: loft and spline entries (0.2.4, commit 55da4f46)

**A. FREEFORM (`freeform.py`, 2,063 lines): a true spline-handle horn**
- H and V profiles through 2-64 anchors `[z, r, angle]`, with tangent speed solved automatically.
- Cross-section stations (circle, ellipse, superellipse, rounded rectangle) blended with a smootherstep.
- Guards for overshoot, convexity, curvature and inflection.
- Already wired up here: `examples/freeform_sculpt.yaml` (11 knobs), `examples/freeform_hv.yaml` (3 knobs).

**What it did for us** (old objective, 90x90 target, so J is not comparable to the Home brief)
- 60 evaluations: J 30.95 to 24.21 (-21.8%), 0 failures (`runs/20261022T141729Z-screen-babb6b`).
- 400 new evaluations: 30.95 to 16.79 (-45.7%), 1 failure (`runs/20261022T142919Z-screen-1db72d`).
- `freeform_hv`, 3 mouth-angle/exponent knobs, 722 evaluations: only -8.3%. Movable wall anchors mattered far more. (`docs/evidence/HANDOFF_6b.md:59-108`)
- Three anchor radii ended pinned at their boxes, because the boxes were kept disjoint to force a growing radius.
- 25 seeds at 151 rows each: median best J 18.59, spread 4.78, or 25.7% of the median (`docs/evidence/DAY_2026-11-12_ANALYSIS_PARTIAL.md`). Spline handles from a generic start are strongly seed-dependent, which supports starting from a converged horn. [inferred]

**Why it cannot carry the example horn** [measured, CPU readout of 633722def7dc]
- Every ray rolls back: z peaks at station 76-82 of 96, then retreats up to 23.1 mm. FREEFORM requires strictly increasing z.
- Sections are pinched at the diagonals. At z = 155 mm: H 166.3, V 77.2, 45-degree radius 75.1 mm, where an ellipse gives 99.0. The outline is non-convex at z = 80, 120 and 155 mm. FREEFORM rejects non-convex outlines and exponents outside [2, 16].
- Best free superellipse per section still misses by up to 11.9 mm, with best-fit exponents of 1.29-2.0.

FREEFORM fit up to z = 159 mm (the rollback and the deeper diagonal are excluded):

| Anchors per plane (with tangents) | H rms / max mm | V rms / max mm | Whole body rms / max mm |
|---|---|---|---|
| 5 | 0.73 / 2.42 | 0.24 / 0.78 | 8.0 / 25.4 |
| 8 | 0.23 / 0.87 | 0.04 / 0.17 | 8.0 / 25.4 |
| 14 | 0.04 / 0.18 | 0.01 / 0.05 | 8.0 / 25.4 |

These anchors were read off the host, not least-squares fitted, so the H/V numbers are upper bounds. About 8 handles describe each principal profile well; the *azimuth* description fails. A displacement field needs a diagonal mode, not only H and V. [inferred]

**B. `PointGridHornGeometry` + `build_mesh_with_info`: the entry to reuse**
- Takes any (n_phi, n_s+1, 3) grid in mm, plus an outer shell.
- Default surface fit for non-FREEFORM grids is `interpolate`: the surface passes through the grid points. FREEFORM is forced to `approximate`, which biases the surface inward (`geometry.py:233-296`). Small handle moves are therefore represented more faithfully on this route.
- Already used by `hornlab_search/mesh/grid_build.py:264` and so by `record_body`.
- `hornlab_search/mesh/export_solid.py:129-175` uses the same interpolating poles for STEP.
- The example horn meshed this way in 1.6 s with 8,730 triangles (its `mesh_meta.json`).

**C. Smaller pieces**
- `grid_resample.py`: periodic-cubic azimuth and cubic arc-length resampling onto a fixed topology. Useful for comparing horns point to point.
- `addThruSections` calls: ruled enclosure sections and a freestanding-shell helper, not a general loft API.
- build123d ruled lofts in `tools/cad/*.py`: vanes, multicell and plug horns. `mesh/step_build.py` is tied to the multicell recipe.

## 6. Consequences for the architecture

1. **Keep the leading candidate.** Nothing in Boundary Lab replaces or improves on it.
2. **Do not convert the converged horn to lofts or FREEFORM.** The conversion error (mm) is as large as the edits under study (3 mm).
3. **Borrow the idea, not code:** few handles, smooth interpolation between them, optimizer moves the handles.
4. **Borrow FREEFORM's guards:** overshoot, curvature and inflection checks. Make convexity *relative to the host*, as `record_body.apply_knobs` does for its structure checks, because this host is non-convex by design.
5. **Avoid disjoint anchor boxes.** They pinned the earlier search. Displacement amplitudes around zero avoid this.
6. **Run the search in our own batch pipeline**; use Boundary Lab for looking and hand-dragging.
7. FREEFORM remains an option for a *new* spline-born horn, but only a convex one without a rolled lip.

Helper scripts (temp only): `C:/Users/hunte/AppData/Local/Temp/claude/s/828795270808/scratchpad/ff_fit.py` and `sec.py`.

## Key claims

- (measured) Boundary Lab's published code has no optimizer, loft/spline/NURBS geometry, shape handles or shape gradients.
  - git grep in C:/Users/hunte/Github/boundary-lab-hornfab over src, docs, scripts, geometry_providers on 6 origin branches: 0 files for CMA/GA/topology/evolutionary/loft/B-spline/NURBS/Bezier/shape derivative. Only optimizer call is src/blab/ui/balloon.py:1286, fitting a superellipse exponent to a beam contour
- (inferred) The author probably has a private Ath optimizer plugin that is not shipped.
  - .gitignore:329 'geometry_providers/ath_optimizer/', added in commit ce4ce18 (2026-12-23) and tidied in 05b797a; no such folder in either local clone. The ignore line is measured, the plugin's existence and function are inferred
- (published) The author publicly says his recent work uses topology optimization and evolutionary algorithms on GPU, but this is a bio statement, not a shipped feature.
  - https://acoustics.salford.ac.uk/2026/11/19/webinar-25-11-26-accelerating-iterative-loudspeaker-design-with-boundary-lab/ (page read through a fetch summary)
- (measured) The mesher's FREEFORM family is already a spline-handle horn: H/V profile anchors with tangents plus blended cross-section stations.
  - .venv/Lib/site-packages/hornlab_mesher/freeform.py:1-25, 135-200, 530-594, 1762-1931; used by examples/freeform_sculpt.yaml (11 knobs)
- (measured) FREEFORM cannot represent the example horn: it rolls back up to 23.1 mm in z and has non-convex, diagonal-pinched sections; misfit is about 8 mm rms and 25.4 mm max even with 14 anchors per plane.
  - CPU readout of runs/20261210T152135Z-screen-619e73/designs/633722def7dc/design.json, fitted up to z=159 mm with anchors read off the host (not least-squares). At z=155 mm the 45-degree radius is 75.1 mm versus 99.0 for an ellipse. Guards: freeform.py:587-590 (increasing z), :968 (exponent 2-16), convexity check in build_freeform_geometry
- (measured) The reusable surface entry is PointGridHornGeometry plus build_mesh_with_info: it accepts any smooth grid and by default interpolates it, while FREEFORM is forced to an approximate fit that biases the surface inward.
  - hornlab_mesher/geometry.py:214-296; hornlab_search/mesh/grid_build.py:264; the same poles feed STEP export in hornlab_search/mesh/export_solid.py:129-175. The example horn meshed in 1.6 s with 8,730 triangles (its mesh_meta.json)
- (measured) In our own earlier searches, freeing wall anchors beat moving only mouth angles and exponent: -45.7% J with 11 knobs and 400 new evaluations versus -8.3% with 3 knobs and 722 evaluations.
  - docs/evidence/HANDOFF_6b.md:59-108, runs/20261022T142919Z-screen-1db72d. Old objective and a 90x90 target, so not comparable to the Home brief
- (inferred) Spline-anchor search from a generic start depends strongly on the seed (spread 25.7% of median best J), which favours starting from a converged horn.
  - docs/evidence/DAY_2026-11-12_ANALYSIS_PARTIAL.md, 'Seed variance': 25 seeds, 151 rows each, median 18.59, spread 4.78. The spread is measured; the benefit of a warm start is inferred
- (inferred) About 8 anchors with tangents describe each principal profile of the example horn to 0.23 mm rms (H) and 0.04 mm rms (V) up to z=159 mm, so the hard part is azimuth: a displacement field needs a diagonal mode, not only H and V.
  - Same CPU readout (scratchpad ff_fit.py). Fit numbers are measured and exclude the rolled lip; the diagonal-mode conclusion is inferred
- (inferred) New handle knobs on a frozen host should appear as sliders in the Boundary Lab window without changing Boundary Lab.
  - hornlab_search/system/boundarylab/link.py:213-238 makes one slider per searched knob; geometry_providers/hornfab/panel/editor.py:143-163 draws them. Not run, and a canonical_record_v2 horn was not tested through the bridge
- (published) Boundary Lab's plugin API can drive generate-solve-read loops but is GUI-hosted, with one active and one pending solve and host-owned frequencies, so batch search belongs in our own pipeline.
  - docs/advanced/geometry-provider-api.md, 'Host services' and 'Requests and scheduling' sections. The limits are documented; the recommendation is inferred
- (published) CAD can feed Boundary Lab only as a tagged mesh; built-in STEP import was proposed and closed unmerged.
  - PR https://github.com/JWSound/boundary-lab/pull/56 closed 2026-11-24; MeshData contract in docs/advanced/geometry-provider-api.md, 'In-memory geometry'; Fusion exporter https://github.com/JWSound/fusiontomsh (CC BY-NC 4.0)

## Gaps

- The Q&A video (youtu.be/KI4gmCmdKXo) returned no transcript, title or description. The ear-canal, lofted-sections and 'topology optimization is hard in a throat' statements are therefore unconfirmed at source in this lane.
- diyAudio returned 403 for the Solana and Boundary Lab threads. The GA details (Ath-driven, 12 runs, about 4,400 profiles, 5 days, 0-100 score) come only from search summaries.
- The contents of the author's ath_optimizer plugin are unknown. A disk-wide search for a copy was started but not confirmed complete; a search of C:/Users/hunte/Github found none.
- Unmerged fork pull requests (#90, #95, #96, #57) were seen by title only; their code was not searched for optimizer features.
- BEAT Engine was searched in the installed 0.15.0 wheel and by GitHub code search, not through its full commit history.
- The FREEFORM misfit used anchors read off the host, not a least-squares fit, and stopped at z=159 mm where the shallowest ray turns back. A true best fit would be somewhat lower, but the non-convex sections and the rollback stay outside the family's rules.
- Not run: a spline displacement field on the host, a canonical_record_v2 horn through the Boundary Lab bridge, or any solve.
- The freeform_sculpt results use an old objective and a 90x90 target. They show how handles behave in search, not how this horn would improve.
- Licence notes come from licence files and the earlier repo review; this is not legal advice.
