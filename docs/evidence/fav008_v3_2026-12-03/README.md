# FAV008 roll v3 low-side arm — predeclaration | 2026-12-03

Status: **predeclared before any result was read**. Arm launched 02:25 local in
`runs/nights/fav008_v3_2026-12-03.yaml` (job `fav008_v3_low_side`, budget 60 valid, screen).
This document fixes the hypothesis, the physical/geometric checks and the pass/fail reading *before*
the search output existed.

## Why this arm exists (empirical)

The six-hour night (`docs/evidence/sixh_night_2026-12-02/README.md`) widened the FAV008 entry/exit
fraction caps (v2) and improved J 4.5536 → 3.6176 under brief `a674ef42…`. The widened box, saturating
at 3.6176, then stopped on the **low** side: `3/6 of the top 6 sit at the low limit of g_rho_v_mm
[12, 28]`, and `g_join_h_mm` [165, 215] sat at 0.20–0.36 of its box. The entry/exit caps are no longer
binding (top-6 at 0.64–0.86).

## What the knobs physically are (checked, not assumed)

- `g_rho_v_mm` is the **mouth-side V rim rollover (return) radius**: `_fav008_roll_v1.py:40` blends
  `rho = rhoH·cos²φ + rhoV·sin²φ`, `:44` hands it to `rounded_return` at the mouth. It is *not* a
  throat dimension — the throat is the fixed r=18 mm source with a 2° exit (`:31,34`), and "entry" in
  the family KNOBS names the *fraction* knob `g_v_entry_frac`, not this radius.
- `g_join_h_mm` is the H-plane join depth. A scan 150→130 mm moved the binding clearance by 0.002 mm
  (inert); the binding pair is the V roll's own two legs.

## Geometric admissibility (measured by `horn-geometry`, CPU, no solve)

| corner | verdict | evidence |
|---|---|---|
| rho_v 6.0 ∩ join_h 150.0, joins 245/230, v2 seed entries | **SEARCH-DOMAIN-ONLY**, not degenerate | clearance 8.760 mm, outer shell radius at the V roll = 3.000 mm, depth 254.97 mm, mouth 499.98x389.99 |
| all four low corners + entry/exit/v_angle at box extremes | SEARCH-DOMAIN-ONLY | worst gap 8.525 mm; 240/240 uniform box draws feasible |
| join_h 150.0 at rho_v 12.0 | SEARCH-DOMAIN-ONLY | clearance 11.716 mm, identical to the v2 floor |
| rho_v ≤ 3.0 | **kernel refused** `sampled offset cell is degenerate or inverted` | floor scan 7.0/6.0/5.0/4.0/3.5 OK, 3.0 refused |

Binding guard is the shared rows self-approach rule `2t + 2 = 8.000 mm`
(`grid.py:680-695`, `SELF_APPROACH_MARGIN_MM=2.0`), not a FAV008/acoustic law. The v3 box leaves a
tight tail (8/240 draws below 9 mm, min 8.539 mm), which `resample_strict` must absorb. Seed meshes at
5536 DOF, 500 x 390 x 287 mm, round source coupling confirmed by `tools/shape_check.py`.

No documented physical floor exists for a V-plane return radius at a 36 mm throat (KH-033 has no
acoustic authority; the FAV008 README states the probe implements no prescribed lip radius). The
RX return-radius anchors (20-50 mm) are RX-specific hypotheses and were **not** transferred.

## Acoustic hypothesis and the predeclared falsifier

`horn-acoustics` reads the mechanism as: reducing rho_v steepens the V body (V join radius rises
≈175→185 mm at fixed V depth, ~3° more average slope), which should **widen** V coverage at
1.3-2.5 kHz. V is already outside the corridor on the wide side (62/59 deg at 1.37/1.76 kHz against
45-55). No new notch mechanism is expected from a single smooth wall; the tighter lip may add minor
≥5 kHz roughness.

Therefore the arm is a **falsifier, not a likely winner**: the prediction is that a J improvement, if
it appears, is bought through the strict `constancy` term flattening a wrong-but-stable V spread, not
through corridor fit.

**Promotion is refused unless all of these hold for the best design** (each measured on the arm's own
18-frequency screen grid, `di_source: balloon`):

1. V -6 dB width at 1.37 / 1.76 / 2.27 kHz is **not wider** than the v2 best (58 / 56 / 56 deg) and
   ideally inside the 45-55 corridor;
2. `cov_profile` does not improve while `constancy` improves — i.e. the corridor term itself must
   carry the gain, not the shape-constancy term;
3. `di_roughness` at the 4.26 / 5.0 / 6.3 / 8.0 kHz rows is not worse than the v2 best;
4. on-axis level and `load` stay within the v2 band (the throat is untouched, so a large load move is
   itself a red flag);
5. the 6 mm lip resolves at the solved mesh resolution (DOF and bbox reported, no negative
   self-approach margin), and the design is still inside the 500x390x300 product box.

If (1) or (2) fails, the result is recorded as **negative evidence for the Design Intelligence
ledger**: "the objective's low-side rho_v pressure is a constancy trade, not a coverage mechanism",
and no winner is claimed.

## Arm identity

| item | value |
|---|---|
| night file | `runs/nights/fav008_v3_2026-12-03.yaml` |
| queue log | `runs/nights/queue_fav008_v3_2026-12-03.log` |
| config | `examples/typologies/fav008_compact_xo1000_2026-11-29/fav008_roll_v3_size5_low_2026-12-03.yaml` |
| generator | `fav008_roll_v3` (KIND `fav008_roll_v3`, schema `fav008-roll-v3`, own digest `63e62cdc…`; v1 `9094e3db…`, v2 `3afbe434…` unchanged; kernel `_fav008_roll_v1.py` untouched) |
| bounds changed | rho_v [6, 28], join_h [150, 215]; entry/exit caps stay at v2's .62/.62/.55 |
| seed | cont2 best (`h_entry .5129884072, h_exit .4966890179, v_entry .4643300846, rho_v 13.2034, join_h 173.0386, join_v 264.7018, join_d 262.2290, v_angle 49.4880`) |
| brief | size5 copy `a674ef42…` (admission `02ccd4ce…`), same identity as the v2 night |
| search | CMA, budget 60 valid, max_attempts 240, sigma0 0.10, popsize 10, seed 91356, `resample_strict` |
| watchdog | no_gain 0, stall 0, refusal 0.60, min_attempts 50, bound-pin detection ON (a pin at rho_v 6 is itself the finding) |

Parity: at shared knobs v1 = v2 = v3 record digest `512e7153e61576d3…`, arrays bit-identical; v3
refuses rho_v 5.9 / join_h 149.9 and v2 still refuses rho_v 11.9. Focused tests 16 passed; shape_check
and `campaign_size_policy` re-run by the parent before launch (exit 0).

## Result

Arm `fav008_v3_low_side`: **60/60 valid, 2566 s, exit ok, no gain — best = seed 3.61756.**
Run dir `runs/20261203T072517Z-screen-f1d4f4`, best design `a0f7d9b5b0a4` (n=0, the seed).

The decisive observation is not the flat J but **where the optimizer went**: with the wall opened to
6 mm, the top-6 designs sit at `g_rho_v_mm` **13.20, 13.18, 15.16, 15.87, 14.30, 13.94** — i.e. none
below 13.2 mm, exactly where the v2 plateau already was. The second continuation's watchdog pin
(3/6 of the top 6 at the old 12 mm wall) did **not** replicate as a direction of travel when the wall
moved: it was a 6-sample artefact, not a binding physical or objective optimum. J decomposition of the
best design: constancy 1.149, distd 0.421, flat 0.401, di_roughness 0.392, rip 0.318, diag 0.276,
flat_cv 0.231, cov_profile 0.044, dislope 0.043, load 0.000, size_penalty 0.0 (utilization 1.0,
bbox 500 x 390 x 284 mm).

Predeclared criteria, read against the v3 seed / v2 first-arm best:

| criterion | measured | verdict |
|---|---|---|
| V width at 1.37 / 1.76 / 2.27 kHz not wider than v2 best (58/56/57) | 58/55/57 (seed), 58/56/57 (v2 best) | pass, but *unexercised*: no design moved to the low radius, so the V-widening mechanism was never tested by a changed design |
| cov_profile must carry the gain, not constancy | cov_profile 0.044 (unchanged); no gain at all | not applicable — no gain |
| di_roughness at 4.26-8 kHz not worse | 0.392 (vs 0.392 v2 best) | unchanged |
| on-axis / load within the v2 band | load 0.000, throat untouched | pass |
| 6 mm lip resolves, in-box | seed 5536 DOF, 500x390x284 mm; kernel corner probes mesh at 5585/5913 DOF | pass for the seed; no design at 6 mm was ever produced to test |

**Reading:** the low-side extension is a *null result* for the mechanism and a *useful* one for the
search: the v2/cont plateau is a real local optimum, not a wall artefact, and the previous "binding
low wall" signal was sampling noise. The acoustics caution was directionally right but never had to
fire, because the objective did not prefer the tighter rim.

**Ledger entry (negative):** opening the FAV008 mouth-side V rim radius from [12, 28] to [6, 28] does
not move the optimum (60 valid, sigma 0.10, seed at the v2 plateau); designs at 6-12 mm are geometrically
admissible but acoustically unattractive under this brief. No winner claimed; no print candidate added.

**Cost:** 2566 s, 60 valid, 0 refusals recorded, 5536-5841 DOF, VRAM within the night's band. Kernel
floor `rho_v > 3.0` (refused at 3.0) means any future arm should not go below 6 without re-measuring
the shell (3 mm wall, outer bead radius = rho_v - t).

