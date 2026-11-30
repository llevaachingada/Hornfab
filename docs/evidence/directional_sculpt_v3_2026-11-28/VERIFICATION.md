# Independent geometry verification

2026-11-28 | Canonical Windows checkout | CPU-only audit of archived grids and solver-bound triangles, the new control meshes and the local ST260-BLD reference.

## Classified meridians

The audit reads the physical wall and source tags from the saved meshes. Because the wall tag combines the inner wall, outer wall, rim and rear closure, it classifies wall-cut segments by proximity to all four emitted-grid references and reports near ties. Exact cuts include the symmetry-plane edges. At each cut it measures normal distance in both directions between sampled curves, and signed radial difference at equal axial positions. It distinguishes the original core join from the maximum-depth aperture. The continuous native reference has no independently joined return. The raw results contain per-angle summaries, signed axial/angle maps, section clearance, area completeness and waist results.

Dense recipe replay is gated on the original v2 digest. V3 uses its saved dense forward profiles at coincident azimuths. The audit measures the analytic and triangulated curves supported by those inputs. The archived meshes lack the intermediate fitted B-spline, so they cannot identify how much error came from fitting versus triangulation. Section distances, classification-based clearance and edge topology leave full-surface intersections, fitted normals, principal curvature and minimum 3D shell clearance open. A geometry check does not establish solver or acoustic convergence.

### Reproduce the checkpoint

Run in the canonical checkout with the task’s NumPy/BLAS thread caps. These output identities must be new. Omit or adjust the archival half-model invocation if that local scratch bank is unavailable.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$audit = 'tools/geometry/directional_sculpt_v3_fidelity.py'
$out = 'runs/directional_sculpt_v3_fidelity_2026-11-28'
.venv/Scripts/python.exe -B $audit runs/directional_sculpt_v2_2026-11-28 --only E6 RX4 RX5 E5 RX7 RX8 RX9 R0 R1 R2 R3 R4 R5 RX28_E6 --angles 17 --out "$out/archived.json"
.venv/Scripts/python.exe -B $audit runs/directional_sculpt_v2_2026-11-28 --only E6 --angles 49 --step-mm .175 --out "$out/archived_e6_refined.json"
.venv/Scripts/python.exe -B $audit runs/directional_sculpt_v3_2026-11-28_r1 --only E6_replay E6_short E6_no_lobes E6_no_pinch R4_entry R5_entry RX12_diag_only RX12_slot_only RX2_q_only --angles 17 --out "$out/controls_r1.json"
.venv/Scripts/python.exe -B $audit scratch/ds2_hf_half_16000 --only E6 RX6 R4 --angles 17 --out "$out/half_16khz.json"
.venv/Scripts/python.exe -B tools/geometry/directional_sculpt_v3_bld_reference.py --out "$out/bld_full_depth.json"
.venv/Scripts/python.exe -B -m pytest -o addopts='' tests/test_directional_sculpt_v3_fidelity.py -q -p no:cacheprovider
```

### Mesh findings

Measured terminal excerpts from `archived.log`, `archived_e6_refined.log` and `controls_r1.log`. Blank lines and nonquoted cases are elided. A printed `nan` for the return denotes an unavailable independent core/return join for a native or historical route.

```text
E6: forward grid->mesh max 0.4099 mm; near 4d 0.1957 mm; return 0.5204 mm; waist mesh 11.7140 vs grid 11.7018 mm; source fit True; topology {'boundary_edges': 320, 'boundary_edges_off_symmetry': 0, 'orientation_conflicts': 0, 'non_manifold_edges': 0, 'degenerate_triangles': 0}
RX4: forward grid->mesh max 0.3704 mm; near 4d 0.1318 mm; return 0.4729 mm; waist mesh 16.2013 vs grid 16.2017 mm; source fit True; topology {'boundary_edges': 252, 'boundary_edges_off_symmetry': 0, 'orientation_conflicts': 0, 'non_manifold_edges': 0, 'degenerate_triangles': 0}
RX5: forward grid->mesh max 0.2980 mm; near 4d 0.1353 mm; return 0.4021 mm; waist mesh 16.2013 vs grid 16.2010 mm; source fit True; topology {'boundary_edges': 253, 'boundary_edges_off_symmetry': 0, 'orientation_conflicts': 0, 'non_manifold_edges': 0, 'degenerate_triangles': 0}
E6: forward grid->mesh max 0.4858 mm; near 4d 0.4822 mm; return 0.5204 mm; waist mesh 11.7140 vs grid 11.7018 mm; source fit True; topology {'boundary_edges': 320, 'boundary_edges_off_symmetry': 0, 'orientation_conflicts': 0, 'non_manifold_edges': 0, 'degenerate_triangles': 0}
E6_short: forward grid->mesh max 0.2995 mm; near 4d 0.1975 mm; return 0.6813 mm; waist mesh 11.7024 vs grid 11.7018 mm; source fit True; topology {'boundary_edges': 303, 'boundary_edges_off_symmetry': 0, 'orientation_conflicts': 0, 'non_manifold_edges': 0, 'degenerate_triangles': 0}
R4_entry: forward grid->mesh max 0.6082 mm; near 4d 0.6082 mm; return nan mm; waist mesh 6.4925 vs grid 6.4655 mm; source fit True; topology {'boundary_edges': 301, 'boundary_edges_off_symmetry': 0, 'orientation_conflicts': 0, 'non_manifold_edges': 0, 'degenerate_triangles': 0}
R5_entry: forward grid->mesh max 0.6556 mm; near 4d 0.6556 mm; return nan mm; waist mesh 6.4731 vs grid 6.4655 mm; source fit True; topology {'boundary_edges': 247, 'boundary_edges_off_symmetry': 0, 'orientation_conflicts': 0, 'non_manifold_edges': 0, 'degenerate_triangles': 0}
```

The E6 near-wall maximum rose with angular refinement and localized at 1.875° and 80.4095 mm depth. The H cut moved by as much as 0.3352 mm when retaken on the raw 0.25 mm parallel offset and projected into the central plane, before any offset compensation. Classified cut clearance in E6 fell from 2.6853 to 2.5287 mm as more meridians were sampled. The dense replay at the saved join found maximum one-sided differences of 0.05021° and 0.007847 mm⁻¹ in tangent and signed curvature. These measurements leave a G2 claim unsupported.

Source tag 2 satisfies the existing driver diameter/roundness check in the audited meshes. E6’s cap triangles span 0 to approximately 0.314 mm in axial depth with positive axial normals. Treat the source as the actual fitted cap surface in diagnostics, including any difference from the nominal driver plane. No quadrature check was run. R4_entry achieved throat scale 0.50. R5_entry’s scale 0.50 was refused by the pinned x=0 symmetry-plane guard and it meshed at 0.75. The pair needs common realized fidelity for acoustic attribution.

### Core parity

Measured common core hashes from `core_hashes.log`. Each hash covers all emitted inner rows from the source through the recorded join, inclusive. The final column is actual outer width and height in mm.

```text
RX4 140 f07a990f118f797b3bc6c3a31f2045adbd7d747a9c1f3fe8a433cf0b6ccb2a58 [412.37, 290.14]
RX7 140 f07a990f118f797b3bc6c3a31f2045adbd7d747a9c1f3fe8a433cf0b6ccb2a58 [387.98, 275.86]
RX8 140 f07a990f118f797b3bc6c3a31f2045adbd7d747a9c1f3fe8a433cf0b6ccb2a58 [440.38, 305.67]
RX9 140 f07a990f118f797b3bc6c3a31f2045adbd7d747a9c1f3fe8a433cf0b6ccb2a58 [343.61, 242.23]
E5 140 5d1eeaf49869b1fa99ae1eda006b5a447c32d66370940506e9153223ea6076b6 [410.55, 290.0]
E6 140 a3319ddc9e7f954741b05e4f95f4cee63b8246aba0e0157874f1efe10ec97390 [411.25, 292.08]
```

RX4/RX7/RX8/RX9 are a fixed-inner-core series with different envelopes. E5 and E6 have different resolved forward cores. Use E6_short as the new frozen-core contrast and verify its realized mesh separately.

### Edge resolution and the archived half-model

From `half_16khz.log`. These cases share the nominal 16 kHz, EPW 6 label. Geometry files and meshes were checked without rebuilding or solving them.

```text
E6: forward grid->mesh max 0.7872 mm; near 4d 0.7872 mm; return 0.1282 mm; waist mesh 11.8094 vs grid 11.7018 mm; source fit True; topology {'boundary_edges': 463, 'boundary_edges_off_symmetry': 0, 'orientation_conflicts': 0, 'non_manifold_edges': 0, 'degenerate_triangles': 0}
RX6: forward grid->mesh max 0.1633 mm; near 4d 0.1633 mm; return 0.1208 mm; waist mesh 11.7146 vs grid 11.7010 mm; source fit True; topology {'boundary_edges': 460, 'boundary_edges_off_symmetry': 0, 'orientation_conflicts': 0, 'non_manifold_edges': 0, 'degenerate_triangles': 0}
R4: forward grid->mesh max 0.9912 mm; near 4d 0.9912 mm; return nan mm; waist mesh 6.4970 vs grid 6.4655 mm; source fit True; topology {'boundary_edges': 509, 'boundary_edges_off_symmetry': 0, 'orientation_conflicts': 0, 'non_manifold_edges': 0, 'degenerate_triangles': 0}
```

The largest E6 half-model near-wall error is on H at z = 50.1572 mm. E6 accepted scale 1.0 after scale 0.60 and 0.75 exceeded the configured DOF cap. The archived half-model R4 has the unadapted entry. The E6 quarter mesh’s near-waist chord divided by the local longest edge is 7.1237. Its longest classified core wall edge is 8.9677 mm, corresponding to a wavelength-to-edge-length ratio of 2.3905 at 16 kHz. The 16 kHz half-mesh core wall longest edge is 4.8739 mm, giving 4.3984 by the same calculation, while the selected waist region gives 8.0978. These ratios describe spatial sampling. Qualification still requires matched frequency samples, quadrature and mesh convergence plus symmetry parity.

## Local ST260-BLD reference

The native R2 replay compared first radial hits in the archived STL-derived transverse sections at every available quarter azimuth and shared forward depth through 70 mm. The updated tool adds new cuts on the verified original STL from 70.25 mm through the available branch near the aperture. The separate returned-curve test used exact meridian cuts and measured proximity to the nearest CAD surface. The STL has no labels distinguishing the inner and outer return surfaces. The STL remains local under the published non-commercial-use description. [Reference audit and access terms](../../research/typologies/sculpted_throat_2026-11-25/02_REFERENCE_AND_REPO_AUDIT.md)

Measured terminal output from `bld.log`.

```text
CAD axial max 108.3402 mm
0 deg: aperture z 88.9576..108.5213 mm, full shared forward RMS 0.0744 max 0.3923 mm, z > 50 mm RMS 0.0571, max 0.2211 mm, n=11102
{'0.0': 0.2635, '45.0': 0.268, '90.0': 0.3155}
90 deg: aperture z 88.9576..108.5213 mm, full shared forward RMS 13.9018 max 33.3780 mm, z > 50 mm RMS 20.0143, max 33.3780 mm, n=11102
{'0.0': 19.8384, '45.0': 0.268, '90.0': 14.9661}
```

The full-depth extension below shows higher near-aperture error than the 70 mm archive and 52 missing STL rays for nominal depths within the aligned model. The target count excludes stations beyond each model meridian’s own maximum depth. The RMS and maximum use signed radius at the same axial depth, which is sensitive to a shift in axial peak. The driver-matched R4_entry and R5_entry cases are geometric adaptations.

```text
New STL ray sections [70.25, 108.33024810791015]
0 deg: aperture z 88.9576..108.5213 mm, full shared forward RMS 0.1421 max 2.1695 mm, z > 50 mm RMS 0.1782, max 2.1695 mm, n=20443
extension: RMS 0.1939, max 2.1695 mm, n=9341; last matched z [88.75, 108.33024810791015]; missing CAD rays 52
```

[Full-depth result](../../../runs/directional_sculpt_v3_fidelity_2026-11-28/bld_full_depth.json)

## Independent-return continuity trial

The 9-cut audit of the separate smooth-seam trial found a 0.4857 mm forward maximum and a 0.5855 mm return maximum. It measured an 11.7145 mm mesh waist versus 11.7018 mm from the grid and passed the source-fit test. The E6 archive used up to 49 cuts, so the trials need the same angular sampling for a comparison of maxima. [Trial audit](../../../runs/directional_sculpt_v3_fidelity_2026-11-28/continuous_return_trial.json)

## Test verification

Measured terminal output from `tests_report.log`.

```text
....                                                                     [100%]
4 passed in 0.48s
```
