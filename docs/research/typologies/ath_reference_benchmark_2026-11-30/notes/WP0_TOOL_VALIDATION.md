# WP0 — corrected parity tooling and its validation

2026-12-01. CPU only. Files: `tools/ath_benchmark/surface_compare.py` (rewritten),
`tools/ath_benchmark/geom_metrics.py` (new), `tests/test_ath_surface_compare.py` (new, 14 tests).
Old evidence under `reference/ath_benchmark_2026-11-30/TRITONIA_2021/parity/` is preserved
unchanged; the corrected re-runs live under `reference/ath_benchmark_2026-11-30/replication_2026-12-01/parity/`.

## Defects found and fixed

| # | Defect in the first tool | Fix |
|---|---|---|
| 1 | `PHIS = 0..175°`, so `r_v = ra[-1]` was the **175°** radius, not 90°; diagonals used `len//4` | explicit angle lookup `radii_at_angles(r, phis, deg)` with period 2π; H=0, V=90, diagonals by value |
| 2 | Throat inferred from the smallest **end-plane bounding radius** | source-cap **rim plane**: centroid + winding normal of the `SD*D*` cap; never an end-plane radius |
| 3 | Negative-z branch used the wrong translation; deep enclosures flipped the mesh | transform is `(xyz − rim_centroid) @ Rᵀ` with `R·n = +z`; no branch on radii |
| 4 | Nearest-**vertex** distances reported as surface error | true point-to-**triangle** distance (Ericson), bidirectional, vertex-incidence KD-tree |
| 5 | Wall chosen as "largest non-baffle surface" | explicit `SD*G*` name rule or explicit tags; refuses on no match; never "largest" |
| 6 | Strict `d.max>0 & d.min<0` dropped vertex/coplanar cuts | `section_segments_robust` includes vertices and coplanar edges |
| 7 | Only the first radial hit; rollbacks/exterior shells invisible | `ray_hits` records every intersection; multi-hit and missing-ray counts are reported |
| 8 | Half-plane samples turned into a full ring by assumption | full 360° by default; closed area from the full polar curve; missing rays ⇒ `area=null`, not a guessed ring |
| 9 | No separation of wall / lip / rear / enclosure / source | per-tag distances and a union report; source cap handled separately |
| 10 | Point cloud stats crashed on empty sets (enclosed geometries) | guarded; empty/missing evidence is reported, never dropped |

## Validation against the known-good Tritonia dense pair

The corrected tool re-measures the existing Tritonia 2021 dense pair
(`TRITONIA_2021/ath_runs/tritonia_2026_syntax_dense/surface.npz` vs
`TRITONIA_2021/mesher/tritonia_dense.msh`). It reproduces the old per-station radii exactly
(rH at z=1: **18.096 / 18.105 mm**, the old table's values) and reports:

```
ath_to_native   rms 0.0065  p95 0.0127  max 0.0607 mm   coverage(0.1 mm) 1.0000
native_to_ath   rms 0.0095  p95 0.0193  max 0.0701 mm   coverage(0.1 mm) 1.0000
worst station   drmax 0.108  drrms 0.0215 mm
```

The old tool reported RMS 0.016 mm because it sampled 36 azimuths (5° step, half plane). The
corrected full-360/0.5° sampling gives RMS 0.0065 mm and max 0.06 mm — the same geometry, more
complete sampling. The source-cap rim-plane origin is what makes the z stations line up with the
old table; using the cap **centroid** (spherical cap sagitta ≈0.76 mm on Tritonia) shifted z by
≈0.3 mm and produced a spurious 0.07 mm radius offset.

## Regression fixtures (all pass)

`pytest tests/test_ath_surface_compare.py` → 14 passed. Covers: explicit H/V/diagonal lookup and
the old index bug; vertex-ring and coplanar-edge sections; point-to-triangle vs nearest-vertex;
identical-cone zero distance; translated, reversed-axis, deep-enclosure and rolled-lip/dual-shell
frames; an end-to-end CLI parity on identical geometry; and missing rays reported rather than
dropped.

## Limits

- The distance is exact for the given triangulation; two independent meshes still differ by their
  tessellation. Dense runs are required before a parity claim at the 0.15 mm near-throat gate.
- The frame assumes the source cap is a boundary surface whose winding normal points into the horn
  (true for every case here). A mesh with inverted source winding would need a manual flip.
- Full-360 sampling on a quarter-mirrored Ath surface tests the mirror, not an asymmetric geometry;
  asymmetric references must be generated full-domain (see A01).
