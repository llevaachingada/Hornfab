# WP1c — matched-scale geometry atlas

Figure: `figures/atlas.png` (matplotlib, same scale in mm; panel B true aspect).
Table: `figures/atlas_table.json`. Tool: `tools/ath_benchmark/atlas.py`.

## Cases

| Label | Identity | Source |
|---|---|---|
| `core` | `ATH_ORIG` | Ath V2026-09a run of the author script, wall+shell surfaces |
| `tritonia_ath` | `ATH_DERIVED` | Ath 2026 run of the author parameters in block syntax, dense |
| `tritonia_native` | `RECON` | pinned mesher build of the same parameters (parity case) |

## Readout

| Case | L (horn) | aperture r_H × r_V | r_H/r_V at mouth | throat r_H × r_V |
|---|---|---|---|---|
| Tritonia, Ath | 135.0 | 211.03 × 182.03 mm | 1.159 | 18.21 × 18.20 |
| Tritonia, native | 135.0 | 211.04 × 182.04 mm | 1.159 | 18.00 × 17.96 |
| ATH CORE, Ath | 352.63 realised (260 nominal) | ~295.5 × 203.5 mm (mouth plane) | 1.452 | 25.0 nominal |

Differences between the two Tritonia rows are ≤0.02 mm in both axes (bounding box); the curves
overlap in the figure. That is the same result as the sectional parity table, shown geometrically.

## ATH CORE's printed dimensions are not its aperture

Ath prints `Device width x height = 635.82 x 437.70 mm, Device length = 352.63 mm` for the
free-standing CORE script. The length is the horn **after** the `s1/s2` throat stretch (our own
build reproduces 352.6 mm with the author's `s1/s2`, and 260.0 mm with `s1 = s2 = 0`). The width
and height are the widest envelope, which includes the 42 mm mouth roundover; at the mouth plane
the envelope measures ≈591 × 407 mm. Quoting 636 × 438 as the CORE aperture overstates it by
about 8 % in width and 7 % in height, and would mis-size any matched comparison.

Because CORE's tag set mixes horn wall, roundover and shell in one physical surface, the atlas
plots its **device envelope** (max |x|, |y| in a thin slab) and labels it as such. It is not a
horn contour plot and must not be read as one.

## What the figure shows

- Panel A: envelope radius along z/L. Tritonia's Ath and native curves are indistinguishable.
- Panel B: wall vertices at z/L = 2, 10, 30, 60, 90, 99 %. The rounded-rectangle morph and its
  progress are visible; Tritonia's Ath/native point sets overlap.
- Panel C: envelope area normalised by the throat envelope. Monotone expansion for Tritonia;
  CORE shows the shell's step.
- Panel D: envelope aspect r_H/r_V. Tritonia stays ~1.16 from mid-horn to the mouth, i.e. the
  morph reaches its aspect early and then scales; that is a property of `Morph.FixedPart = 0`
  with `Rate = 3`.

## Limits

- Ath's surface is sampled at the mesh resolution of the run; the atlas inherits that sampling.
  The dense runs were used for Tritonia; CORE is default-resolution only.
- The atlas does not normalise by mouth area between cases: different throats (18 vs 25 mm) and
  different mounts make area ratios case-local. Panel C divides by each case's own throat.
- No claim is made about acoustic equivalence from geometric similarity. Two surfaces can agree
  to 0.01 mm and differ in termination; that is exactly why roundover/rear are listed as gaps.
