# Woofer-conditioned asymmetric geometry: explicit R4 / E1 / F / T arrays (CPU, 2026-12-14)

Generator: `scripts/e1_geometry.py` (deterministic; re-running reproduces the digests below). Report: `geometry_report.json`. Figure: `e1_arms_R1pose.png`.
Parent `7432736f593c` (osse_rollback, Crowe-X benchmark, 36 mm / 2 deg exit, quarter n_phi 25 x n_s 40). All arrays come from the production
`grid.rows_grid_points` route with `span: half`, n_phi 49 (phi -90..+90 about +x, step 3.75 deg = the quarter's step), outer shell from
`grid.grid_outer_points(inner, 3.0, half=True)` including its self-approach check (passed for every arm).

**Frame (mm):** generator local. z axial, throat plane z = 0, +z toward the listener; x lateral (+x = phi 0, H axis); y vertical (+y up = phi +90).
Install pose is applied by the installed builder (nominal translation (0, 508.184, -211.127); R1 offset (0, -103, +80)).
**Files:** `7432_<arm>.npz` with `inner` (49 x 41 x 3), `outer` (49 x 41 x 3), `phi_deg`, `frame`, `wall_thickness_mm`.
**Lower-half override (all arms):** one scalar knob per meridian, weight w(phi) = max(0, -sin phi)^3 (zero value, slope and curvature at phi = 0, so C2 across
the horizontal plane; upper half byte-identical to neutral, checked: max difference 0.0 mm for every arm).

| Arm | Lower-half change | inner sha256 | outer y min (local) | lower lip rear reach at R1 pose | what it isolates |
|---|---|---|---|---|---|
| N | none (D = 0) | `5bd14f4e…7c4a1` | -174.9 | +44.8 mm in front of baffle | Route oracle |
| E1_D40 | wrap0 - 40 w | `93b480ed…805b` | -175.1 | +54.2 | Lip curl only |
| **E1_D80** | wrap0 - 80 w (157.1 → 77.1 deg on axis) | `8189f98a…82a4` | -174.0 | **+66.1** | Lip curl only |
| E1_D120 | wrap0 - 120 w | `fec4043f…faf90` | -167.5 | +75.0 | Lip curl only |
| **F_dav-5** | a_v - 5 w (27.6 → 22.6 deg on lower axis) | `5e2db138…b9fa3` | **-157.4** | see figure | Internal flare asymmetry |
| F_dav+5 | a_v + 5 w | `3408163c…0b682` | -196.5 | | Control of sign |
| T_beakv-15 | lower V lip set back 15 mm (smootherstep from 70 % arc) | `d4ac418d…87521` | -175.0 | | Vertical exit timing (≈ -44 µs) |
| T_beakv+15 | lower V lip forward 15 mm | `4d6761b5…553ac` | -174.9 | | Timing sign control |

Full digests are in `geometry_report.json`.

**Oracle (geometry level):** N's upper quarter equals the parent quarter record to 3.1e-13 mm and its lower quarter equals the mirrored quarter to 4.0e-13 mm.
So the neutral half span is the stored geometry. If the mesher's half route yields the same surface mesh as the installed builder's mirrored quarter,
no GPU oracle solve is needed (Engineering's oracle: H/V widths to 0.1 deg and Re z to 0.005 then follow by construction).

## What the geometry already shows (no acoustics yet)
1. **Lip shortening alone does not shrink the frontal vertical extent.** At D = 80 the lower outer extent moves by 0.9 mm; at D = 120 by 7.5 mm.
   The 157 deg curl already turns past vertical, so the lowest point is set by the flare, not the curl. What D changes is how far the lip curls **back**:
   at the R1 pose the lower lip's rear reach moves from 44.8 to 66.1 mm in front of the baffle (D = 80). That is 21 mm more clearance in front of the cone
   (less shadowing; less overhang needed for the same clearance), not lower woofer spacing.
2. **The internal flare is the extent lever.** Lower-half V coverage -5 deg removes 17.6 mm of lower extent with the upper half untouched.
   Expected acoustic cost: the lower -6 dB edge narrows about 2-3 deg and the main lobe tips up about 1-2 deg near the V onset; whether that helps the crossover
   region depends on the woofer's vertical phase, which only an installed solve answers.
3. **Where spacing is really bound:** at R1 the binding limits are the horn body and driver behind the baffle above the cabinet top (10.6 / 33.2 mm),
   not the lip. A sloped or pocketed cabinet top is a cabinet-side lever that costs no acoustics; it belongs in the compact-box design (R6 successor).

## Legal-placement arithmetic at the R1 pose (outer arrays, installed frame; array-based, not the mesher's clearance check)
| Arm | lowest horn outer point behind the baffle | clearance to cabinet top (310) | frontal lowest point | extra lowering vs N where the body binds |
|---|---|---|---|---|
| N | 327.5 | 17.5 | 230.2 | 0 |
| E1_D80 | 326.7 | 16.7 | 231.2 | -0.9 |
| **F_dav-5** | 336.1 | 26.1 | 247.8 | **+8.6 mm** |
| F_dav+5 | 314.4 | 4.4 | 208.7 | -13.2 |
| T_beakv-15 | 325.6 | 15.6 | 230.2 | -1.9 |

So the lower-half flare buys 8.6 mm of woofer spacing by itself (about 2.5 %), and 17.6 mm less front-view overlap with the cone. It becomes a large lever
only together with a pocketed or sloped cabinet top, which removes the behind-baffle body limit; the next limit is then lip-to-cone clearance in front of
the baffle, where E1 helps. (Engineering's runner measured 13.14 mm policy clearance on the real posed mesh at R1; the array figure 17.5 mm excludes the
driver body and flange, so the mesh check governs.)

## Experiment matrix (A-G), ranked by information x installed value

| Rank | Arm | Pose | Reuses | Decides | Cost | Condition |
|---|---|---|---|---|---|---|
| - | A original, nominal pose | stored | stored 12-inch control (mesh `b00ad0d549ba538c`) | baseline | 0 | have |
| - | B original, lowered + forward | R1 | queued | placement lever; translation estimate | queued | R1 |
| 1 | C neutral half span (N) | R1 | B | route oracle | **CPU mesh parity**; 1 solve only if meshes differ | now, independent of R1 |
| 2 | F_dav-5 standalone (half span, horn only) | free-standing | parent standalone solve | V asymmetry, lobe tilt, loading | ~1-2 GPU-min | after C |
| 3 | F_dav-5 installed | R1 (same DSP, then equal-budget robust refit) | B as its pair | whether flare asymmetry helps the installed crossover | ~8 GPU-min | after 2, if lobe tilt ≤ 2 deg and H/V within 1 deg above 2 kHz |
| 4 | F_dav-5 at its lower legal pose | R1 lowered by the extent gain where the lower half binds | arm 3 | packaging value of the flare | ~8 GPU-min | after 3 |
| 5 | D = E1_D80 installed | R1 | B | lip shadowing | ~8 GPU-min | **only if R1 shows woofer-field change > 1 dB rms (±20 deg, 700-1200 Hz)** |
| 6 | T_beakv±15 installed | R1 | B | lower-half timing vs crossover null | 2 x ~8 GPU-min | after 3, if the crossover null is the binding installed metric |
| 7 | G exterior-only relief / conforming underside | R1 | B | exterior diffraction vs internal flare | needs an explicit outer-surface input (not an offset) | capability question to Engineering; not requested yet |

**Falsifiers and minimum evidence (installed, same DSP first, then robust refit):**
- An arm is worthwhile only if, at the worst of the 25 tolerance points, the SYS-18 drop improves by ≥ 0.5 dB **or** the robust crossover range extends
  by ≥ 50 Hz, with horn H and V within 1 deg of the parent above 2 kHz, Re z 900-1200 Hz within 0.05, and the seated window unchanged within 0.5 dB.
- F is falsified if the installed result is unchanged within 0.3 dB at the same pose; then its only value is packaging (arm 4).
- E1 is falsified if R1 shows no shadowing (woofer field change ≤ 1 dB); then arm 5 is not run.
- No single crossover frequency establishes success: report 800-1000 Hz.
