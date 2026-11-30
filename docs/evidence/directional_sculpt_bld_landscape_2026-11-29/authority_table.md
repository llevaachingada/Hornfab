## Constriction and termination (recomputed from emitted grids)

| case | status | min r/r0 | waist psi (deg) | waist z (mm) | waist z / d | waist chord (mm) | orth. opening at waist (mm) | orth / waist | mouth z spread (mm) | roll-on station z range (mm) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0 | meshed | 0.359 | 0.0 | 36.9 | 1.02 | 12.9 | 63.9 | 4.94 | 27.7 | - |
| L1 | meshed | 0.359 | 0.0 | 37.7 | 1.05 | 12.9 | 65.5 | 5.07 | 67.7 | - |
| L3 | meshed | 0.359 | 0.0 | 38.6 | 1.07 | 12.9 | 57.6 | 4.46 | 3.4 | 204.0 .. 204.0 |
| L4b | meshed | 0.409 | 0.0 | 51.0 | 1.42 | 14.7 | 56.9 | 3.87 | 0.8 | 204.0 .. 204.0 |
| E6_replay | meshed | 0.650 | 0.0 | 31.5 | 0.87 | 23.4 | 49.3 | 2.11 | 1.6 | 204.0 .. 204.0 |
| R4_entry | meshed | 0.359 | 0.0 | 36.9 | 1.02 | 12.9 | 63.9 | 4.94 | 27.7 | - |

## Envelope, area and neck

| case | outer W x H x D (mm) | roll-on aperture W x H (mm) | widest aperture W x H (mm) | area monotone | min A/A0 | min A at z (mm) | hull | neck aspect max (@ z mm) | aspect @ 20/40/60 mm | r_H min/r0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0 | 368.5 x 368.5 x 156.8 | - | 282.8 x 299.1 | NO | 0.968 | 7.4 | 0.875 | 5.273 (43.5) | 2.53/5.18/4.15 | 0.359 |
| L1 | 416.0 x 290.0 x 171.7 | - | 321.5 x 235.4 | NO | 0.968 | 7.4 | 0.875 | 5.358 (44.0) | 2.53/5.24/4.33 | 0.359 |
| L3 | 386.9 x 290.0 x 213.7 | 297.2 x 191.4 | 325.4 x 231.6 | NO | 0.968 | 7.5 | 0.875 | 4.517 (41.6) | 2.47/4.50/3.29 | 0.359 |
| L4b | 390.7 x 290.0 x 209.0 | 307.1 x 215.3 | 331.1 x 231.4 | NO | 0.985 | 8.2 | 0.875 | 3.992 (57.7) | 1.82/3.22/3.98 | 0.409 |
| E6_replay | 411.3 x 292.1 x 209.2 | 328.0 x 228.2 | 346.3 x 234.4 | yes | 1.000 | 0.0 | 0.893 | 2.217 (40.6) | 1.71/2.22/1.91 | 0.650 |
| R4_entry | 368.5 x 368.5 x 156.8 | - | 282.8 x 299.1 | NO | 0.968 | 7.4 | 0.875 | 5.273 (43.5) | 2.53/5.18/4.15 | 0.359 |

## Deviation / authority (threshold 1 mm)

| case | vs | common domain (mm) | max abs delta (mm) | at z / psi | contiguous >= thr in 0.4-0.8 L (mm) | fraction of L | last z/L | max |delta| in 0.4-0.8 L (mm) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0 | R4_entry | 126.1 | 0.00 | 0.0 / 0.0 | 0.0 | 0.00 | - | 0.00 |
| L0 | E6_replay | 126.1 | 88.90 | 126.1 / 90.0 | 50.4 | 0.40 | 1.00 | 40.06 |
| L1 | L0 | 101.0 | 28.26 | 101.0 / 90.0 | 25.2 | 0.25 | 1.00 | 4.50 |
| L1 | E6_replay | 101.0 | 68.42 | 101.0 / 90.0 | 40.5 | 0.40 | 1.00 | 29.82 |
| L3 | L1 (via refused L2) | 101.0 | 71.91 | 101.0 / 90.0 | 40.5 | 0.40 | 1.00 | 30.54 |
| L3 | E6_replay | 204.6 | 54.34 | 204.6 / 31.9 | 82.1 | 0.40 | 1.00 | 42.22 |
| L4b | L3 | 205.1 | 18.29 | 205.1 / 88.1 | 82.1 | 0.40 | 1.00 | 12.01 |
| L4b | E6_replay | 204.6 | 46.40 | 193.6 / 31.9 | 82.1 | 0.40 | 1.00 | 42.92 |

## Feasibility of the (a0, a) pair (rows only, no mesh)

| L4b body variant (rows only, n_phi 7) | min r/r0 | result |
|---|---|---|
| constant a=30 | - | ValueError: row psi 0.0: non-positive radius |
| constant a=32 | - | ValueError: row psi 0.0: non-positive radius |
| constant a=34 | - | ValueError: row psi 0.0: non-positive radius |
| constant a=35 | 0.059 | built |
| constant a=39.5 | 0.359 | built |
| constant a=45 | 0.582 | built |
| RX anchors, pinch amp=35 | - | ValueError: row psi 0.0: non-positive radius |
| RX anchors, pinch amp=30 | 0.144 | built |
| RX anchors, pinch amp=28 | 0.329 | built |
| RX anchors, pinch amp=27 | 0.409 | built |
| RX anchors, pinch amp=26 | 0.480 | built |
| RX anchors, pinch amp=25 | 0.545 | built |
| **constant a floor with the BLD a0 law** | | **a_H >= 34.35 deg** |

## Refusals

- `L2`: refused — ValueError: native return cannot be combined with slot, front_plane or independent return settings
- `L4`: refused — ValueError: row psi 0.0: non-positive radius
