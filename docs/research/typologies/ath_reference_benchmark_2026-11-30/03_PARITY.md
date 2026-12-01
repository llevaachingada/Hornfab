# WP1b — parity with the pinned mesher

2026-11-30. Pinned `hornlab-waveguide-mesher` 0.2.4 @ `55da4f46`, gmsh 4.15.2, CPU only.
Metric: matched-scale section radii at 36 azimuths (0–175° in 5° steps) and fixed z stations,
plus a symmetric wall-vertex distance. No fitting, no deformation, no tolerance weakening.

## Tritonia — our importer reproduces Ath's OSSE surface

Config: `TRITONIA_2021/derived/tritonia_2026_syntax.ath` (author parameters, 2026 block syntax).
Both sides built at the same declared mesh resolution. Reports:
`TRITONIA_2021/parity/tritonia_parity_default.json`, `…_dense.json`.

Default resolution (Ath NA 80 / 26 rings / 5 mm throat / 10 mm mouth):

```
     z  rH_ath  rH_nat  rV_ath  rV_nat  rD_ath  rD_nat   dmax   drms   dmean
   1.0  18.101  18.177  17.980  18.096  18.037  18.201  0.174  0.099   0.080
   2.0  18.248  18.354  18.128  18.318  18.223  18.476  0.253  0.143   0.127
   3.0  18.414  18.530  18.306  18.541  18.445  18.683  0.275  0.156   0.134
   5.0  18.901  18.894  18.811  18.986  19.124  19.137  0.200  0.091   0.062
  10.0  20.754  20.721  20.838  20.886  21.751  21.813  0.138  0.062   0.007
  20.0  26.354  26.338  26.626  26.605  29.709  29.684  0.191  0.087  -0.038
  40.0  41.605  41.602  42.299  42.241  50.349  50.337  0.179  0.066  -0.025
  80.0  81.138  81.111  82.137  82.144 103.575 103.623  0.212  0.060  -0.034
 120.0 143.959 144.003 145.018 145.075 185.385 185.437  0.438  0.116   0.044
```

Dense resolution (Ath NA 240 / 78 rings / 1.5 mm throat / 3 mm mouth; native 113 504 triangles):

```
     z  rH_ath  rH_nat  rV_ath  rV_nat  rD_ath  rD_nat   dmax   drms   dmean
   1.0  18.096  18.105  18.094  18.090  18.094  18.122  0.031  0.015   0.013
   2.0  18.234  18.243  18.230  18.239  18.273  18.288  0.023  0.011   0.009
   3.0  18.412  18.412  18.413  18.427  18.514  18.513  0.017  0.009   0.006
   5.0  18.893  18.899  18.908  18.909  19.191  19.201  0.018  0.007   0.003
  10.0  20.715  20.717  20.784  20.784  21.821  21.819  0.017  0.008  -0.004
  20.0  26.325  26.325  26.544  26.544  29.776  29.774  0.018  0.009  -0.005
  40.0  41.586  41.587  42.129  42.132  50.518  50.530  0.030  0.009   0.002
  80.0  81.088  81.090  82.073  82.070 103.636 103.661  0.058  0.016   0.004
 120.0 143.944 143.949 144.950 144.949 185.295 185.305  0.036  0.009   0.004
```

Mouth envelope, dense: Ath 422.06 × 364.06 mm vs native 422.06 × 364.08 mm (Δ ≤ 0.02 mm).
Source cap: Ath tag area 1 018.5 mm² vs π·18² = 1 017.9 mm².
Symmetric wall-vertex distance, dense: native→Ath RMS 0.92 / max 2.35 mm; Ath→native RMS 0.94 /
max 2.10 mm — these are half-edge triangulation differences between two independent
triangulations, not surface displacement.

Interpretation, stated conservatively:

- The default-resolution difference (RMS 0.06–0.16 mm, max up to 0.44 mm) **shrinks by roughly an
  order of magnitude** when only the sampling is refined on both sides. It is discretisation of
  the two independent meshes, not a geometry defect.
- At converged sampling the wall matches to **RMS ≤ 0.016 mm, max ≤ 0.058 mm**, including the
  throat (z = 1–5 mm) and the 45° diagonal. That passes the study's proposed gates (source and
  aperture within 0.25 mm; wall RMS ≤ 0.2 mm, max ≤ 0.5 mm; near-throat max ≤ 0.15 mm) with room.
- The azimuth-dependent `a`, `n` and `s` laws, the 135 mm length, the automatic source cap and the
  `Morph` target/fixed/rate/corner all reproduce together. This is a real parity result, not a
  parse success.

## ATH CORE — not representable (adapter gap, preserved as authoritative)

`CORE_2026/scripts/core_block_01.ath` is refused in a chain; each step isolates one missing
mechanism (`CORE_2026/derived/` holds the stepwise variants):

| Step | Importer result | Meaning |
|---|---|---|
| author script | `Mesh.RearShape = 3 is not supported; only the full rear (1) is implemented` | rear-shell construction absent |
| rear 3 → 1 | `NAC` unsupported (refused, not dropped) | mesh-only diagonal index has no equivalent; not silently ignorable by policy |
| rear removed, roundover present | `Mesh.Roundover … the mouth roundover is not implemented` | rolled/round mouth termination absent |
| rear + roundover + NAC removed | loads, then `invalid parameter expression … unknown function 'sf'` | superformula wall-angle law cannot be evaluated |

Consequences, in the plan's terms:

- CORE's **acoustic geometry** cannot be produced by our stack today. Ath remains the only
  authoritative source; we must not approximate it and label the result CORE.
- The gap is **not** "azimuth-dependent parameters" as a class: `a`, `n`, `s` as expressions of `p`
  already work (Tritonia proves it). The missing vocabulary is specifically:
  1. the `sf(...)` superformula call inside a parameter expression (an approximation by cos/sin
     terms is *possible in principle* and must be validated numerically before any claim);
  2. `Mesh.Roundover` (mouth lip return) and `Mesh.RearShape = 3` (free-standing rear shell);
  3. `NAC` handling — the importer's policy of refusing rather than dropping mesh-only keys blocks
     otherwise-valid scripts; this is a usability gap, not a surface gap.
- The same refusal set applies to the CORE enclosure script (`Mesh.Enclosure` members with
  `EdgeType`/`EdgeRadius`, plus roundover/rear).

## Conventions found (must be stated in every future comparison)

- Ath: throat plane at z = 0, +z toward the mouth; quarter symmetry mirrors x and y.
- HornFab meshes: mouth plane at z = 0, throat at z = −L. `surface_compare.py` decides the
  orientation from the drawn radii (narrow end = throat) and aligns to the Ath frame; it never
  assumes a sign.
- Ath's physical-tag numbering is **not stable**: at default resolution the whole wall is
  `SD1G0`, at dense resolution it splits into `SD1G0` + `SD2G0` because `SubdomainSlices` divides
  the surface. A comparison that hardcodes tag 1 reports false cavities. Select the union of
  `SD*G*` surfaces and exclude `SD*D*` (source cap) and `I*` (infinite baffle).
- Ath's `bem_mesh.geo` numbers are millimetres; the HornFab `.msh` is metres.

## What this does and does not establish

- Establishes: our importer's OSSE implementation is geometry-exact against Ath 2026 for a
  published ATH design, including its azimuth laws and morph.
- Does **not** establish: that the 4.9 Tritonia surface is byte-identical to the 2026 mapping
  (Ath 4.9 is unavailable); nor anything about CORE's acoustic behaviour; nor any J ordering.
