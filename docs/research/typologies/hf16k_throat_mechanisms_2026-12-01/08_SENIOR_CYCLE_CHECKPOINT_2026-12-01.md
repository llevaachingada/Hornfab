# 08 - HF16K senior cycle checkpoint, 2026-12-01 late (SUPERSEDES 07 as current state)

Senior direction received 2026-12-01 (decisions D-1, Q2, Q3 below, quoted). This file records what was measured in
response, the realised geometry, the uncertainty, the remaining blockers and the recommended next small experiment.
`07_HANDOFF_2026-12-01_PM.md` remains the results table and command reference; the governing plan is still
`05_SENIOR_PLAN_...md` sec. 8.

## 0. Senior decisions applied

- **D-1**: build a new experimental family with controlled diagonal contraction; compare (a) existing D-1, (b) a 67.5 deg
  V-side protection policy, (c) physical-validity-only exploration. Historical family behaviour untouched. **Not yet
  implemented** (WP2, next).
- **Q2**: versioned downstream V-plane / area / aspect construction; free, partial and full area compensation; area
  preservation is not universally optimal. **Approved, not yet implemented** (WP2, next).
- **Q3**: p65 and p60 are **provisional research finalists**. H improvement through 10.7 kHz is established under the
  tested ideal-source conditions; V and spectral trade-offs remain; upper band is source-dependent and unvalidated.
  **Recorded here and in `ACTIVE_STATE`.**

## 1. WP status

| WP | state | evidence |
|---|---|---|
| WP0 evidence correct + replay | **done** (one invalid bracket found and corrected) | `docs/evidence/hf16k_wp0_bracket_2026-12-01/` |
| WP1 loading consequences | **first pass done** | `docs/evidence/hf16k_wp1_loading_2026-12-01/` |
| WP2 geometric freedom (kernel + family) | **implemented** (v4 kernel + registered family, parity tested) | `docs/evidence/hf16k_wp2_v4_kernel_2026-12-01/` |
| WP3 bounded solves | **done** (7 arms, night `hf16k_wp3_b1_2026-12-01`) | `docs/evidence/hf16k_wp3_v4_2026-12-01/` |
| WP4 realistic HF source | **radial basis derived and verified**; angular modes blocked by the axisymmetric source | `docs/evidence/hf16k_wp4_radial_basis_2026-12-02/` |
| WP5 optimization | **blocked** (needs WP2-WP4 authority) | - |

## 2. WP0 - the bracket is now real (and one previous claim was invalid)

Identity audit: neutral, p65 and p60h25 alpha pairs are node-identical (10974 / 10632 / 10717 dofs, same mesh, same
grid, same angles). **The c2 "bracket" was not**: its alpha arm was an independent builder rebuild (10580 vs 10586
nodes), so that pair was never a valid node-wise superposition - row 25 of 07 is corrected.

Normalisation re-fitted on the Track C mesh: **m = 0.432403** (p5-p95 0.43232-0.43248, median |Im m| 1.2e-5,
n = 17195); predicted alpha -1 error 0.00045 dB (H) / 0.00034 dB (V). m is a property of the 36 mm source disc.

Standard bracket (a01 = 0.2, four phases) versus the earlier alpha = +1 stress (~a01 0.70):

| arm | 4-8 kHz H (piston -> a01 0.2) | 8-10.7 kHz H | 12.7-16 kHz H | 12.7-16 H at a01 1.0 |
|---|---|---|---|---|
| neutral | 66.8-79.3 -> 66.8-79.3 | 51.5-65.3 -> 48.8-65.4 | 41.3-50.7 -> 38.5-59.7 | 27.8-87.1 |
| p60h25 | 66.3-84.7 -> 66.2-84.7 | 78.9-85.8 -> **78.5-86.9** | 51.8-59.6 -> 43.0-64.3 | 26.8-93.1 |
| p65 | 68.5-84.8 -> **68.4-85.1** | 78.8-85.3 -> **78.3-86.1** | 53.2-58.0 -> **44.1-63.9** | 27.4-92.3 |

**Corrected reading:** 4-10.7 kHz is bracket-insensitive (< 1.1 deg) for both finalists - that is the established claim.
12.7-16 kHz carries **+/-10 deg at the standard bracket**, not the 18 deg drop the alpha +1 stress implied (that stress
remains useful as a 3x-participation scenario).

## 3. WP1 - loading consequences (bracket driver, ratios only)

At 1-2 kHz the pinch raises the normalised radiation resistance **0.86 -> 1.55 (+2.5 dB)**: +2.4 dB output at equal
voltage and 1.1 dB less drive for the same SPL. That is a **benefit**, not a failure. Its cost is a **~3.3 dB tilt
between 1-2 and 2-4 kHz** (Re(Z) 1.07 -> 0.90 above), detrended Re(Z) ripple 0.04 -> 0.21, and **-16 deg** transfer
phase in 1-2 kHz. At 4-8 kHz nothing changes. At 8-12.7 kHz Re(Z) is unchanged (1.017 -> 1.009) while equal-voltage
output drops 2.6 dB: that band's change is **not loading** and cannot be recovered by driver matching.
Absolute SPL/efficiency are not calibrated (bracket Sd 10 cm^2 = no compression, unknown xmax/power).

## 4. Realised geometry (constant-z descriptors, builder `*.geometry.json`)

| arm | w/d | waist z mm | passage mm | V/H aspect | A_pinch deg | depth mm | mouth W x H mm |
|---|---|---|---|---|---|---|---|
| neutral `tb1_n` | 1.00 | 0 | - | 1.00 | 0 | 178.4 | 383.7 x 330.3 |
| c2 `c2_p75h25` | 0.75 | 54.5 | 60.8 | 2.44 | 30.1 | 178.4 | 368.8 x 330.3 |
| **p65 `c5_p65h25`** | **0.65** | **55.5** | 62.3 | 2.85 | 32.7 | 178.4 | 367.0 x 330.3 |
| **p60 `c6_p60h25`** | **0.60** | **55.75** | 63.0 | 3.10 | 33.9 | 178.4 | 366.1 x 330.3 |
| p55h10 | 0.55 | 39.75 | 59.3 | 2.79 | 34.3 | 178.4 | 365.8 x 330.3 |
| Track B d55 (rejected) | 0.55 | 28.25 | 57.3 | 2.43 | 33.8 | 178.4 | 366.1 x 330.3 |

All inside 400 x 340 x 300. The finalists sit in a narrow band: w/d 0.60-0.65, waist z 55-56, passage 62-63 mm.
Depth and area compensation are **not independently exposed** by the current kernel - that is WP2's job.

## 5. Uncertainty and blockers

1. **Source model**: above ~11 kHz +/-10 deg (a01 = 0.2) rising to +/-(25-60) deg at a01 = 1.0. All >= 11.6 kHz claims
   are bracket pairs, never single runs.
2. **Driver model**: WP1 uses [inferred] parameters; absolutes uncalibrated. One measured complex impedance would
   replace the bracket.
3. **D-1 as it stands caps three strong knobs**: w/d 0.55 + delay >= 15 mm refused (reverse V-side flare);
   w/d 0.65 + delay 30/35 mm and 0.60 + 35 mm refused (grid self-approach). The approved new family must lift these
   without relaxing physical validity.
4. **Kernel gaps**: realised waist depth, position, passage length and downstream V expansion are coupled through
   `--wd`, `--k`, `--slot-h/--slot-rec`; only w/d and slot depth are close to independent today.
5. **c2 is cross-mesh** relative to its alpha arm; do not use that pair for superposition.
6. **No full 3-D clearance** claim for any arm; sectional checks only.

## 6. WP2 - implemented

New **versioned kernel** `_directional_sculpt_v4.py` (v2 imported and untouched; every v2 parent digest stays valid) and
a registered family **`directional_parent_v4`** (`directional_parent_v4_family.py`, appended to
`family_registry._added()` and the four pinned lists). Neutral parity is exact: identical rows to v2 and identical
inner/outer points to the v1 family (tests), and a fresh solve of the p60 body through v4 reproduces every compare-tool
band metric of the v2 run (4-16 missH 2.5, missV 1.8; 8-12.7 0.0/1.9; 12.7-16 13.7/0.8; DI 12.80/15.38).

Knobs: downstream V amplitude, H (diagonal) amplitude, window centre/width, angular split exponent, and area
compensation `cv` resolved through a bracketed quadratic inverse map (`AreaTargetUnreachable` when the target is outside
the declared interval; the realised constant-z section is verified after the Newton refinement). Diagonals:
`d1_45`, `v_protect_675`, `physical_only`, recorded in the recipe and the implementation digest.

**D-1 result (build-time, no solve):** every diagonal contraction steep enough to trip the 45 deg guard is also refused
by the 3 mm shell + 2 mm clearance under the freer policies; every window that clears the mesh never trips the guard. So
the three policies accept exactly the same buildable set on this construction, and D-1 is **not** the binding
constraint - the shell is (KH-041). A policy comparison needs a construction change (locally thinner wall or an outer
shell that follows the contraction), not a config flip.

## 7. WP3 - pre-registration (8-12 geometries, after WP2)

Hypotheses, separated by design so attribution is possible:

- **H1 position**: at fixed realised w/d and passage length, moving the waist from z 28 to z 56 removes the 9.5-12 kHz
  cross-plane event without losing the 12.7-16 kHz H gain. Arms: `pos_early`, `pos_late` (2).
- **H2 area compensation**: partial (`c_v 0.5`) and full (`c_v 1.0`) compensation recover the 1-2 kHz resistance
  benefit without the 2-4 kHz tilt. Arms: `ac50`, `ac100` (2).
- **H3 D-1 policy**: at the same realised depth (w/d 0.55, which is refused today), `d1_45` (refusal control),
  `v_protect_675`, `physical_only` (3; the first may be a recorded refusal, which is itself the comparison).
- **controls**: neutral `tb1_n` and p65 (reused solves, no new GPU).
- **optional if budget allows**: `v_expand` (downstream V term at fixed area compensation) (1).

Total new solves: 5-8 at ~2.5 min each plus one alpha +1 per surviving arm (bracket, ~2.5 min each). Frequencies
identical to the existing 4-16 kHz grid; dense 300-8000 only for the survivor. Mesh-convergence and frequency-density
checks are separate from acoustic comparison; narrow features get adaptive refinement only where the existing evidence
names them (9.5-12 kHz, 6-7 kHz V dip).

## 7b. WP3 outcome (measured)

| arm | 4-16 missH / missV | 8-12.7 (Hmin) | 12.7-16 (Hmin) |
|---|---|---|---|
| **control p60** | **2.5 / 1.8** | **0.0 (70.5)** | **13.7 (51.8)** |
| pos_early | 5.0 / 2.5 | 5.7 (53.9) | 18.6 (36.6) |
| v2 | 2.7 / 2.2 | 0.0 (72.8) | 13.0 (53.8) |
| v4 | 3.0 / 3.9 | 0.3 (73.8) | 12.9 (53.7) |
| v6 | 4.0 / 5.9 | 1.7 (73.0) | 13.6 (52.0) |
| v4 cv0.5 | 3.2 / 3.2 | 0.0 (72.4) | 13.3 (53.7) |
| v4 cv1.0 | 3.3 / 3.2 | 0.0 (72.0) | 13.1 (53.9) |

1. **Position dominates at fixed depth** (KH-042): an early waist costs 5.7 deg of 8-12.7 kHz H and 5 deg of the top band.
2. **The downstream V lever trades V for H** (KH-043): +2/+4/+6 mm widens H but degrades V monotonically; area
   compensation recovers V (cv 1.0 gives the best 8-12.7 V miss, 0.5) but not the corridor.
3. **No WP3 arm beats the control**; p65/p60 remain the provisional finalists. The window is best used at low dose for
   the top band, not as an H-widening device.

## 7c. WP4 radial basis (derived)

- Hard-wall duct: `J0(j r/R)`, `J0'(j)=0` -> j = 3.831706 for (0,1); **cut-on 11 620.7 Hz at R = 18 mm** - the program's
  ">= 11.6 kHz" rule is now derived, not empirical. (0,2) cuts on at 21.28 kHz, outside the band.
- The WP16 drive puts **94.76 %** of its zero-mean energy into (0,1) and 3.98 % into (0,2); its plane coefficient is
  `1 + m` with **m = 2 J1(2.405)/2.405 = 0.431755**, matching the fitted 0.432403 to 0.15 %. A wider radial bracket is
  inert in 4-16 kHz.
- Angular (2,1) is symmetry-allowed (9.26 kHz) but the pinned solver's source is axisymmetric -> **blocker** for angular
  modes without a fork change; nothing fabricated.
- Local section cut-ons: the waist is a plane-selective filter (V ~6-8 kHz, H ~18-21 kHz); the mouth supports everything.
  This is consistent with V-side cross-plane events but does **not** explain the stronger early-waist structure
  (higher cut-ons, worse result) - the downstream flare is implicated. Open.

## 8. Recommendation

Do **not** run a broad sweep. Build WP2 (kernel + family), pass the parity/round-trip/shape tests, then run the 8-arm
WP3 registration above in one night. The single most valuable measurement to add outside geometry is one real driver's
complex impedance on p65 and neutral, which would retire the WP1 bracket and make the 1-2 kHz trade a measured fact.

## 9. Process notes
- GPU lane: one solve at a time; nights `hf16k_wp0_b1` (2 jobs) and `hf16k_wp1_c2dense` (1 job) completed clean;
  the HF950 lane's CMA held the lock 19:28-19:55 and was waited for, never interrupted.
- Tooling: `tools/analysis/hf16k_compare.py` is now metric_version 2 (band completeness/censoring, interior-only
  axdip with a window ladder, raw vs detrended Re(Z), missing-data semantics, grid-intersection deltas); 8 tests.
- Nothing committed. The integrator should fold this file, the two evidence folders and the claim additions into the
  next commit together with CONTINUITY/ISSUES.
