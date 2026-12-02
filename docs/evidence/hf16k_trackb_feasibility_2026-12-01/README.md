# Track B feasibility map - native signed-a0 R-OSSE on a v04-analog body (2026-12-01)

Plan: `docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/05_...` sec. 2 "First CPU work" (ii)-(iv), step 7.2.
Tool: `tools/geometry/trackb_feasibility_map.py` (CPU, forward walls only, no mesh; runs in ~3 s). Data: `feasibility_map.json`.

**Construction.** directional-sculpt v2 kernel `forward_row` (pinned-mesher R-OSSE per meridian).
`a0(psi) = 8 - A_pinch * |cos psi|^n`, **psi = 0 is H** (equals the owner's `8 - A sin^n(phi)` with phi from V).
Interface layer = kernel `entry` C2 match (round 36 mm, theta_d 2 deg, length L_i). **Free-area mode only**:
coordinated area does not exist yet (plan step 4). Body is a v2-kernel *analog* of v04 (a: H a_H -> D 28 -> V 20,
monotone fall-off; k 2.48 / 3.5; q 3; R superellipse 287.7 x 221.5) - not the v2p v04 mesh.
Grid: A_pinch 0-35 (step 5), n {2,4,8}, a_H {30,34,37.5}, k {2.48,3.5}, L_i {0,9,18}: 396 cases, 369 built.

## Findings [measured-here, geometry only]
1. **The 80x50 band (realised w/d 0.55-0.95) is reachable in a narrow pinch window, A_pinch ~ 15-30 deg**, with a
   cliff: (a_H 37.5, k 2.48) gives w/d 0.90 / 0.80 / 0.63 / 0.38 at A 20 / 25 / 30 / 35; 30 -> 35 at a_H 30
   gives non-positive radius (27 refusals, all H meridian). dw/dA ~ -0.017 d/deg at A 20 and steepening.
   => search on realised w/d with a bisection inverse onto A_pinch, never on commanded a0.
2. **Depth and position are coupled through a_H and k**: lower a_H deepens and moves the waist downstream
   (A 25: a_H 30 -> w/d 0.63 at z 1.06 d; a_H 37.5 -> 0.80 at 0.60 d); k moves z(w_min) +0.27 d per unit
   at A 20. Recovery to w = d at z 30-97 mm - the pinch develops over 1-2.7 d and never rejoins a parent.
3. **Area**: free mode keeps A_min/A0 = 1.000 (V opening compensates) through A 20; from A 25 a shallow dip
   appears (A_min/A0 0.994-0.996; 0.94 at A 35). L_i 18 removes the A-25 dip.
4. **L_i is inert unless it overlaps the waist, and then it erases it**: at A 10 the waist (z 0.07-0.19 d) sits inside a
   9-18 mm entry and disappears (w/d -> 1.00). Constraint for the family: L_i < z(w_min) - margin; L_i is an area-dip
   fixer, not a directivity knob.
5. **n (azimuth exponent) has zero authority on w/d and z(w_min)** by construction (H meridian sees full A at
   psi 0); it only shapes the diagonal. It is a diagonal-law knob, not a constriction knob.
6. **Diagonal shoulder appears with every pinch** (r(psi) non-monotone between H and V at 21-60 of 60 z stations
   for A >= 10; 0 at A 0): with V narrow (a_V 20) and H pinched, the diagonal becomes the widest meridian near
   the throat. This is the V5g-style shoulder in native form - direct support for testing the section-based
   diagonal law (plan sec. 3) before any acoustic screen. Metric is coarse (13 azimuths, any sign change).

## Seeds proposed for the first Track B screen (step 5), all a_H 37.5, k 2.48, n 4, theta_d 2
| seed | target w/d | A_pinch (approx, to be bisected) | L_i |
|---|---|---|---|
| shallow-long | 0.85 | ~22.5 | 0 |
| medium | 0.70 | ~27.5 | 18 (removes area dip) |
| area-coordinated | 0.70 | needs step-4 coordinated mode | - |
| neutral | 1.00 | 0 | 0 |

Open: the shoulder finding must be resolved (sec. 3 law or accepted with a guard) before seeds are meshed.
