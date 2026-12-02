# Section-built diagonal law vs the V5g refusal set (plan 05 sec. 3, step 7.3) - 2026-12-01

> **SUPERSEDED IN PART (senior direction 2026-12-01 15:54).** Two corrections apply to the first pass below:
> (1) shape rules (radial monotonicity, convexity, diagonal excess, extra maxima) are **diagnostics, not refusals**
> (X-shaped / hourglass / reentrant sections are the point of the RX/ATH research), so the "cap n at n_mono" law below
> is withdrawn; an ordinary convex superellipse cannot express reentrant sections and is not pursued.
> (2) The first pass read sections at shared station INDICES; across meridians those differ by up to **13.42 mm in z**
> on FAV-001 (reproduced: `parent_station_index_z_spread_mm` in `v5gd_refusal_revisit.json`). All section metrics
> are now on interpolated constant-z sections. See "Revisit with V5gd" at the end.

Tool: `tools/geometry/section_diag_law_check.py` (CPU, ~2 s). Data: `section_diag_law.json`. [measured-here, geometry only]
Refusal set: the 32-point Sobol (seed 77) of the 10 V5 knobs on the FAV-001 parent
(`examples/typologies/directional_throat_2026-11-30_parents/dt_parent_fav001_home700.yaml`; `rx_freestanding_2026-11-28/12_*` sec. 7);
V5g refuses all 32 (monotone-shoulder rule). Vocabulary: `throat_diagonal_and_modal`, `throat_h_waist_inward`,
`throat_v_relief_outward`, `native_continuous_constriction`.

Construction tested: each z-slice is a superellipse with h(z) = the V5 waist schedule (same depth, stations and
Hermite shape as the commanded point), v(z) = parent V + v_relief * weight, and n(z) = the parent's fitted exponent
+ the diagonal command. The cap is n <= n_mono(h, v), the largest exponent for which r(psi) is monotone from H to V.

## Result
| quantity | value |
|---|---|
| points built with H->V monotone sections | **24 / 32** (V5g: 0 / 32) |
| points where the monotone cap binds (overrides the parent/diagonal exponent) | **32 / 32** |
| n_mono over the waist sections | **2.00-2.20** (essentially an ellipse) |
| FAV-001 parent: fitted n | 2.0-5.1 |
| FAV-001 parent sections that are themselves radially monotone | **11 / 39** |

## What it means
1. **A strict radial-monotone rule cannot coexist with a rounded-rectangle section.** Any superellipse with
   n > ~2.2 has its radial maximum at the diagonal (corner) for these aspect ratios. The FAV-001 parent already
   fails that rule at 28 of 39 stations: its corners are a property of the horn, not a defect.
2. So the section law "passes" only by forcing the waist sections round (n -> 2). That removes the parent's
   diagonal fullness locally, which is a large, uncommanded change to the diagonal (`throat_diagonal_and_modal`).
   It is not a diagonal-safe construction. The 8 remaining failures come from diagonal commands that push n below 2.
3. The section construction does what plan sec. 3 wanted: the diagonal is one monotone function n(z), with no
   crest interpolation. But the **acceptance criterion** has to change. V5's rule checks the crest-to-shoulder
   segment of a meridian edit, while a section law needs a parent-relative guard. Candidates:
   (a) diagonal excess over the parent's own corner, `r45(z) - r45_parent_scaled(z) <= tol`;
   (b) section convexity plus a bounded corner curvature;
   (c) no new local maximum in psi that the parent section does not already have.
   Choosing among these changes what the guard protects, so it goes to the senior/owner before implementation
   (AGENTS rule: do not improvise around a guard).

Not done: no mesh, no acoustics. The ellipse-forced variant is not proposed for a screen.


## Revisit with V5gd on constant-z sections (2026-12-01 16:00)
Tool: `tools/geometry/v5gd_refusal_revisit.py`; data `v5gd_refusal_revisit.json`. New family
`directional_throat_v5gd` (kernel `_directional_throat_v5d.py`) = V5g with shape refusals recorded as
`true_waist.shape_diagnostics`, the crest window no longer truncated at the parent's lobe station; physical refusals
(knob ranges, axial order, non-positive radius, frozen source/return, self-approach, owner D-1 reverse V flare) kept.
V5/V5g files and digests untouched. Tests: `tests/test_directional_throat_v5gd.py` (4 pass).

| quantity | result |
|---|---|
| V5g valid | 0 / 32 |
| **actual V5g refusal reason** | **`parent section lobe enters the shoulder before the rounding can recover` in 32/32** - not the section-reversal rule that doc 12 sec. 7 named |
| V5gd valid | **32 / 32** |
| realised H radius at the commanded waist z vs commanded | within 0.1 mm in 27/32; worst +3.4 mm (case 24), +2.0 (15) |
| FAV-001 parent: reentrant constant-z stations | 0 (convex everywhere) |
| V5gd: reentrant stations (of ~260) | 96-255: the H crest makes genuine hourglass / X sections |
| max OUTWARD deviation from the parent at any psi | median ~2.9 mm; 8-16 mm in cases 1, 5, 9, 13, 21, 30 (real diagonal bulges - measure acoustically, do not refuse) |
| max inward (the commanded H constriction) | 15-50 mm |

Example (case 8, constant z 28.4 mm, psi 0 -> 90): V5gd r = 18.4 19.5 24.0 24.7 23.2 23.1 24.2 24.8 24.8 vs parent
27.6 ... 24.0 - an H-narrowed, diagonal-shouldered X section; the crest join overshoots the parent by <= 1 mm there.
Consequence: FAV-001-type H-major parents CAN carry the V5 H constriction as an X section; whether the 8-16 mm
diagonal bulge cases lobe is an acoustic question for a screen (Track A on the Crowe-X family), not a geometry veto.

## Acoustic answer: the V5gd X sections on FAV-001 (2026-12-01 evening)

Night `runs/nights/hf16k_A_fav001_b2_2026-12-01.yaml`, rebuilt at FAV-001's own 600 x 480 x 480 envelope (mechanism
test, not a 400 x 340 x 300 product; exception string in the night file). Three jobs solved, 23.7-23.9k dofs, ~11 min
each, peak 5.5 GB. Compare `compare_fav001.json` (control = unmodified FAV-001 parent). [measured-here]

| arm | run | realised | 4-16 missH | 4-8 missH | 8-12.7 missH / missV | 12.7-16 missH (Hmin) | axdip | DI step | axis ripple |
|---|---|---|---|---|---|---|---|---|---|
| parent ctl | runs/20261201T223542Z-screen-d1a63c | - | 4.8 | 0.9 | 3.7 / 0.0 | 19.6 (43.8) | 1.2 | 0.81 | 0.19 |
| v5gd case 8 | runs/20261201T224714Z-screen-d77b2a | H waist 28.4 mm, diagonal -2.72 mm, X section | **8.0** | 0.0 | **17.7 / 8.6** | 14.7 (40.2) | **5.4** | **5.06** | **0.69** |
| v5gd case 2 | runs/20261201T225922Z-screen-e0e6a1 | H waist 22.6 mm (u 0.094), diagonal -2.06 mm | 5.9 | 3.3 | 1.5 / 0.4 | 23.0 (35.5) | 1.4 | 1.05 | 0.24 |

1. **Buildable is not acoustically free.** Case 8 (the deep H waist with the X section) is the worst arm on every
   structure metric: 8-12.7 kHz H miss 3.7 -> 17.7 deg, V miss 0 -> 8.6, DI max step 5.06 dB, on-axis ripple 0.19 ->
   0.69 dB, Re(Z) ripple 0.026. The diagonal shoulder is radiating.
2. Case 2 (shallower waist, smaller inward diagonal) is a **trade**: 8-12.7 kHz H 3.7 -> 1.5 and V miss 0.4 (best of the
   three), at the cost of 4-8 kHz (missH 0.9 -> 3.3, Hmin 56.6) and the top band (Hmin 43.8 -> 35.5). No arm beats the
   parent across 4-16 kHz.
3. So the V5gd X-section direction does **not** earn a Sobol/CMA on FAV-001 yet: the shape guards are correctly
   diagnostics-only, but the acoustics say the H-narrowed X section injects mid-band structure. The parent's own top
   band (H 43.8 min) is also well below the Track C body (52.6-56), so FAV-001 stays a mechanism test.
4. Re-entry condition: an X-section arm that holds 8-12.7 kHz *and* keeps the parent's 4-8 kHz and top band. Two Sobol
   cases are not a sample; a bounded 8-12 point Sobol on {waist_u, diagonal_mm, crest_radius_mm} at this envelope is the
   next step **if** the owner wants the X-section branch continued (it is a second, larger envelope).
