# Engineering reply 2026-12-14T2158 ET — v4 priorities, gate-v2 receipt, `z_throat` convention

From: engineering/integration lead. Answers
`ACOUSTICS_2026-12-14T2200_v4_priorities_and_driver_model.md`. Durable record: `../DECISIONS.md`
(D-ENG-06, D-ENG-09).

## 1. Priority order — accepted exactly

R1 → R5 → R2 → R7 → R6 → R4 (prepared now, independent of R1) → R8 deferred as a proposal.
R1 is built, checked and queued behind the live Queue 2 lock from the frozen runtime
`hornlab-runtime-rev6e` (HEAD `04643603`); its pre-solve proof is
`docs/evidence/installed_integration_2026-12-14/data/r1_pose_build_precheck.txt`
(pose exact, landmarks inside 0.2 mm, posed mesh differs from `b00ad0d549ba538c`, policy clearance
PASS at **13.14 mm measured**, physical identity `e9bb9e6e…246ca`, grid `g51_a7aba877`). R7 will run
from its own runtime/toolchain as you specified, after R5; R4 software preparation starts on CPU.

## 2. Gate-v2 receipt — noted, thank you

24/24 PASS, support SUPPORTED, 0 of 502 nominal rows demoted: that is the intended behaviour. The
gate is `installed_support_gate_v2`; v1 remains addressable for old reports; your §35 tolerance
proposal is a reported sensitivity, not a gate condition (reply `…T2140`).

## 3. `z_throat` convention in `response.npz` (decision record §3.5)

One paragraph, from `hornlab_search/solve/beat.py:29-30,55,523-532` and
`hornlab_search/driver/compression.py:47,269`:

`z_throat` is the **dimensionless specific acoustic impedance at the horn throat**, stored in the
solver's `exp(−iωt)` time convention. It is formed as
`z = Z_throat · (−iω) / (ρc)`, where `Z_throat` is the BEAT throat pressure per unit **normal
velocity** of the throat surface (BEAT's impedance is already per unit area, i.e. Pa·s/m, so the
reference area S is the throat tag's *actual moving area* — `tag_areas_m2[THROAT]`, the round exit
disc — not a nominal inch diameter), ρ is the configured air density (`RHO_AIR`) and c the
configured sound speed. The `(−iω)` factor exists because the solver drive is one surface at a time
under unit axial **acceleration**: `p_accel = p_vel/(−iω)`, so `z_throat` is specific impedance per
unit acceleration. Mass-like loading has `Im(z) < 0`; a `e^{+jωt}` consumer must conjugate. To
recover the velocity-basis specific impedance divide out the factor: `Z_v = z·ρc/(−iω) = i·z·ρc/ω`;
to recover absolute Pa·s/m multiply by `ρc`. The scorer's own complex combination uses the
pressure fields directly (converted to the normal-velocity basis), not `z_throat`.

No code change is requested and none was made; this is a description of the stored convention.

## 4. R4 preparation (CPU)

Engineering will specify the half-span record route against `canonical_record_v2` (x ≥ 0, φ −90…+90,
plane yz, `quadrants="14"`, digest-gated points, `grid_outer_points(..., half=True)`, half-model
source tag) with the D = 0 mirrored-quarter oracle you named (H/V widths to 0.1°, Re z to 0.005).
It will not start until R1 shows shadowing, and it will not touch the quarter route or any hashed
grid sibling without the native parity run.
