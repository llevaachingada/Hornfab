# Archived acoustic field preview (research-only)

Open the generated `scratch/acoustic_field_preview_2026-11-28/rosse_1849/index.html` in a browser. Spatial SPL and instantaneous H/V pressure share the exact same complex samples. The browser phase control is offline, with no new solve. Surface pressure is shown as two static 3D views using complex P1 values evaluated at face centroids.

## Reproduce from the canonical checkout

PowerShell:
```powershell
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:NUMBA_NUM_THREADS='1'
.venv\Scripts\python.exe -u tools/visualizations/acoustic_field_preview.py dataset/traces/031aef8567aa.npz --frequency 1849.28 --samples 51 --out scratch/acoustic_field_preview_2026-11-28/repro
Start-Process (Resolve-Path scratch/acoustic_field_preview_2026-11-28/repro/index.html)
```

Output folder must not already exist. Use the actual saved frequency; do not interpolate. An optional --mesh override is checked against saved node coordinates, face centroids and normals. Original response.npz must be present alongside mesh.msh for parity validation. Band-split or otherwise missing responses refuse rather than infer.

## Evidence, 2026-11-28

- R-OSSE 031aef8567aa, screen, 1849.28 Hz, 51x51 per plane, offset 0.123 mm and 5 mm in-plane exclusion.
- Original observation parity: max relative complex error 5.767262255791842e-06; max dB error above -60 dB 6.557158307884947e-06.
- Plane 0: 2519 valid samples; Plane 1: 2523 valid samples. Total generation 57.49 s including animation/render. CPU potential evaluation fell back to Numba; no GPU solve.
- Five focused offline tests passed; HTML generated, JavaScript syntax passed. Browser interaction not independently exercised.
- Outputs: field_sections.png, pressure_cycle.gif (24 frames), surface_pressure.png, fields.npz, manifest.json, index.html.

## Limits and next integration gate

The prototype is not a production GUI feature. Near-boundary quadrature and 3D clearance have not been validated. Section closure is required for parity masking; no fallback to invented solid geometry. The spatial scale is a shared per-run 50 dB window; surface scale is independent. Absolute levels follow the existing solver normalization, not measured driver output. Symmetry expansion assumes even pressure. One archived design/frequency is demonstrated, not all families or source cases. Surface filtering by physical region, orbit controls, frequency switching, band-split resolver, reusable field cache, and production API/GUI integration remain future work.

No source copying from Boundary Lab, no package changes, no optimization changes, no active job interruptions. Parent integrator should register these new files in INDEX/CODE_MAP if promoting and commit according to repository rules.

## 3D observation-plane revision

Launch from the canonical checkout:

```powershell
.venv\Scripts\python.exe -u tools/visualizations/acoustic_field_3d.py dataset/traces/031aef8567aa.npz --samples 61 --port 8766
```

Open http://127.0.0.1:8766/. The scene uses the original solved mesh and the Three.js r160 version already used by the production GUI. Camera orbit and axial plane angle are independent. The angle slider moves the plane outline while dragging; release requests exact complex pressure at the rotated world points. The plane is 0.123 mm off center to avoid coplanar triangle intersections. No old pressure texture is intentionally rotated into a new result. The 24-entry cache is in memory only. Select actual stored frequencies. Surface mode uses exact saved nodal values with interpolated display colors. The viewer needs the existing Three.js CDN, and the local server binds loopback only.

Evidence: 11 focused offline tests passed. Chromium smoke passed initial 3D scene, 45-degree field rotation, cutaway, instantaneous mode and phase control, surface mode with no page errors. Screenshots are in scratch/acoustic_field_preview_2026-11-28/3d/. At 1849.28 Hz, 0 degrees had 3643 valid samples (99.92 s cold, including parity); 45 degrees had 3637 (10.63 s warm). Polar parity 6.56e-6 dB. The CPU fallback lacks PyOpenCL; live continuous field rotation is not implemented. The current near-wall exclusion is only in-plane, not a validated 3D distance. Production GUI remains unchanged. The earlier browser test's Unicode comparison was not portable through PowerShell; rerun used ASCII status predicates and passed.

## V2 refinement (2026-11-28)

Same launch command and URL. Near-field default, three extent presets, grid selector (41/61/101/151 plus launch grid), normal offset, axial drag handle, locked color scales, smooth complex interpolation and 3 dB bands, animated surface pressure, camera presets and PNG export. The browser masks stale results while the plane moves. Full 3D geometric clearance now uses point-to-triangle distance with a conservative centroid KD-tree candidate search; it is not near-wall quadrature certification.

V2 cache is under scratch/acoustic_field_cache_v2. Identity covers trace/mesh/response SHA-256, evaluator and research source hashes, package versions, and plane geometry/sampling. Atomic JSON writes; 24-entry in-memory LRU. New surface endpoint uses stored nodal data independently of plane evaluation. Cold CPU fallback remains expensive. Serial HTTP server can block requests during evaluation; disconnected browser requests may produce a Windows connection-aborted traceback after data was safely cached. No continuous live-field rotation yet. The preview does not claim validation of all plane angles, offsets or frequencies.

Evidence: 13 focused tests passed. A real 0-degree near-field calculation at 1849.28 Hz produced 3572 valid points from a 61x61 grid, 202.006 s cold while other work was active; saved polar parity 6.56e-6 dB. Separate process reopened the disk cache with evaluator deliberately disabled: 0.001813 s. Memory hit under reported millisecond precision. First browser check timed out at 180 s; retry on cache completed with no page errors, including instantaneous plane mode, cutaway, surface instantaneous mode, 3 dB bands and camera preset. Screenshots: scratch/acoustic_field_preview_2026-11-28/3d_v2/. Direct handle gesture, new-angle V2 scale lock and high-frequency/offset/extent convergence not independently exercised. Last small HTML fixes normalized displayed offset and cleared pending requests while dragging. Production GUI and optimization jobs untouched.

## V3 frequency sweep and GUI styling (2026-11-29)

Launch independently of V2 (port 8766):

```powershell
.venv\Scripts\python.exe -u tools/visualizations/acoustic_field_3d_v3.py dataset/traces/031aef8567aa.npz --samples 61 --port 8767
```

Open http://127.0.0.1:8767/. V3 uses the existing evaluator and cache, with a threaded loopback HTTP server and a single evaluator lock. Metadata, static assets, and stored surface pressure do not wait for a plane calculation. The standard presets retain their original geometry and cache keys; the new wide presets are 1.5x the lateral width, with unchanged axial extent. The default is wide-near. The browser loads the live production GUI app.css, not a copy, plus the same Google fonts. Theme preference is isolated to this preview. The legend is visible in the viewport. No main GUI code was changed.

Select angle, extent, grid, offset and display mode first, then Preload all. Each actual saved frequency is fetched sequentially; completed frames are kept in the browser and persisted by the existing field cache. Stop cancels the browser queue, not a BEM evaluation already in progress. Resume reuses completed work. All frequencies must be available before sweep playback. Plane configuration or switching between plane/surface invalidates the active frame set; switching SPL/instantaneous within a set retains it. Frequency scrubber, loop and ping-pong, 1-12 fps, independent phase animation, common locked scale computed from all frames. No interpolation between solved frequencies. The original physical near-wall numerical limitation remains. Wider planes require more observation samples to maintain wavelength spacing.

Evidence: 15 focused tests pass. Real 12/12 surface preload/playback, locked scale, phase mode, and cached original plane tested in Chromium without page errors. A plane-sweep UI fixture confirmed preload/playback and angle invalidation (fixture pressure is not numerical frequency validation). The real wide-near plane at 1849.28 Hz: 509.7 mm lateral by 385.9 mm axial, 61x61, 3624 valid samples, 29.920 s first evaluation and 0.004 s disk retrieval; saved polar parity 6.56e-6 dB. Screenshots under scratch/acoustic_field_preview_2026-11-28/3d_v3/. CPU Numba cold startup remains workload dependent. No GPU solves, package installation, commits, or changes to production GUI.

Full real spatial sweep follow-up: all 12 archived frequencies from 500 to 5500 Hz were actually evaluated or retrieved from cache at the same 0-degree wide-near plane, 61x61 grid. Playwright reported REAL WIDE SWEEP 12/12 ready, REAL WIDE SWEEP PLAYBACK PASS, SURFACE SWEEP RECHECK 12/12 ready, PAGE ERRORS []. Exit 0, 319.46 s total including cold calculation and browser tests. All twelve real field frames are now persisted to the existing disk cache. Remaining warm frequency evaluations in this run took approximately 16.6-18.4 s each on the loaded laptop. This verifies the real preload/loop pipeline, not convergence at every frequency or a different plane orientation. At 5500 Hz the widened 61x61 grid is below the eight-samples-per-wavelength display target; use 101x101 for finer inspection. V2 and V3 servers remain separate.
