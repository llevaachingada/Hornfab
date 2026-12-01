# WP5 — mechanism attribution (geometry only)

2026-12-01. Every arm is an Ath V2025-08 run of an authenticated author script with one named
change (ATH_DERIVED). Numbers from `reference/ath_benchmark_2026-11-30/replication_2026-12-01/mechanism_geometry.json`
(full-360 robust sections; first inner-wall hit; mm). No acoustic claim is made here.

## X — angular slot (`Slot.Length = 20·sin(p)^4`)

| z (mm) | A orig | A slot0 | rV orig | rV slot0 | rH orig | rH slot0 |
|---|---|---|---|---|---|---|
| 1 | 1009.5 | 1011.1 | 18.00 | 18.02 | 18.00 | 18.00 |
| 5 | 1018.5 | 1043.5 | 18.00 | 18.30 | 18.08 | 18.08 |
| 10 | 1058.3 | 1146.6 | 18.00 | 19.17 | 18.32 | 18.32 |
| 20 | 1297.0 | 1566.8 | 18.04 | 22.27 | 19.36 | 19.36 |
| 40 | 2617.8 | 3357.4 | 22.34 | 31.91 | 24.08 | 24.08 |
| 70 | 7803.0 | 9654.4 | 38.11 | 51.05 | 40.02 | 40.02 |

Mouth (device log): orig 400 × **272** mm; slot-disabled 400 × **316** mm.

- The slot is **azimuth-localised to V** (`sin(p)^4` peaks at 90°, zero at 0°). H is unchanged to
  0.01 mm at every station; V is smaller with the slot at every z and the mouth is 44 mm narrower.
- No section area decreases in either arm: the slot is a **delayed / persistently narrower V
  expansion**, not a radial contraction that pinches the passage. The effect does not wash out by
  the mouth (272 vs 316 mm), so it is not a pure throat delay either.
- The difference is not a meshing artefact: it is present at z=1 (0.02 mm) and grows monotonically
  to z=70 (12.9 mm in rV), i.e. a real change of the V profile law.

## S and F — integrated throat extension (`s1`/`s2`)

| Arm | Device length | Mouth (device log) | A at z=40 mm² | A at z=70 mm² |
|---|---|---|---|---|
| S orig (s1 0.8, s2 0.06) | 96.66 | 201.6 × 174.7 | 1 532 | — |
| S noext (s1=s2=0) | 64.80 | 201.6 × 174.7 | 7 198 | — |
| F orig (a0 1, s1 0.7, s2 0.06) | 193.07 | 420 × 362 | 1 095 | 3 179 |
| F noext (a0 1, s1=s2=0) | 135.00 | 420 × 362 | 5 822 | 18 106 |
| F same-angle (a0 10, s1 0.7, s2 0.06) | 193.07 | 422 × 364 | 1 264 | 3 542 |
| F strong (a0 10, s1 1.44, s2 0.34) | 262.80 | 422 × 364 | 522 | 582 |

- The extension changes **length and throat-region area development**, not the mouth: S keeps its
  201.6 × 174.7 mm mouth with and without the extension; F keeps 420 × 362 mm. At z=40 mm the
  no-extension arm is 4.7× (S) / 5.3× (F) the area of the extended arm.
- The source-angle change alone (F a0 1→10) is small: mouth 420×362 → 422×364, same 193.07 mm
  length, and only a modest area change at z=40 (1 095 → 1 264 mm²). **The extension, not the angle,
  is the dominant length/area mechanism.**
- The strong extension (s1 1.44, s2 0.34) holds the throat near the source area far longer: at
  z=70 mm the section is 582 mm² (vs 3 542 mm² for the same-angle moderate extension), and adds
  69.7 mm of length.

## What this establishes and what it does not

- Establishes, geometrically: the X slot is a V-plane narrowing/delay; the S/F extension is a
  throat-region area delay with a length increase and an unchanged mouth; the source-angle change is
  a minor control.
- Does **not** establish any acoustic effect (loading, Re/Im impedance, HF narrowing, pattern
  inversion). Those need the admitted solves; the GPU was occupied (see the ABEC plan note).
- The F mouth envelope measured from the tagged wall is contaminated by the enclosure surfaces
  (the Ath run merges them into `SD1G0`); use the device-log mouth, not the atlas envelope, for F.
