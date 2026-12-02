---
id: KH-018
short_title: Round 36 mm exit cuts on (0,1) mode at 11.62 kHz; only plane+radial modes matter for horn design
status: supported_with_scope
kind: physical_principle
statement: >
  For a round 36 mm exit (r0 = 18 mm, c = 343 m/s), the only axisymmetric duct mode that cuts on 
  below 16 kHz is (0,1) at 11.62 kHz. Angular modes (1,0) through (3,0) cut on between 5.58 and 
  12.74 kHz but are asymmetric and rotation-dependent. Per Makarski (p. 51), only plane-wave and 
  radial (0,n) modes matter for horn-geometry development; the source-sensitivity bracket must 
  therefore be piston + complex amplitude and phase for (0,1) on the unchanged source surface, 
  one extra RHS per frequency, quarter-symmetric domain.
scope:
  families: []
  sources: [assumed_ideal_piston_source_36mm_2A]
  mounting: [free_standing, quarter_model]
  band_hz: [4000, 16000]
  units: "frequency in Hz; mode cutoff; coupling factor Lambda_mn (dimensionless); power P' in dB relative to plane mode"
  geometry: "round circular exit, 36 mm diameter, 18 mm radius"
  acoustic_parameters: "c = 343 m/s (20°C standard)"
  mesh: "quarter-symmetric hard-walled duct modal basis; J_m(kappa_mn r)"
  conditions:
    - "hard-walled circular duct assumption; Psi_mn = cos/sin(m phi) J_m(kappa_mn r)"
    - "each mode solved independently as RHS superposition; eq. 6188:65-66, thesis eq. 8.1"
    - "angular modes produce asymmetric patterns; measured driver rotation variance (thesis p. 50)"
    - "Lambda values verified against AES 12845 Table 3: (0.162, 0.119, 0.068, 0.046) ✓"
does_not_apply_when:
  geometries: [rectangular, elliptical, non_circular, slot_fed]
  contexts:
    - treating angular modes (1,0) or higher as equivalent to radial modes for horn geometry
    - assuming all modes below 16 kHz are equally important for horn optimization
    - half-model or full-model mesh without quarter-symmetry accommodations
evidence:
  - relation: supports
    ref: SRC-AES-12845
    locator: "Table 3; Lambda values and f_cut computations"
    note: "Tabulated cutoff frequencies and power factors; λ_01 = 0.162 (piston plane mode), λ_10 = 0.119, λ_20 = 0.068, λ_30 = 0.046"
  - relation: supports
    ref: SRC-MAKARSKI-61507
    locator: "p. 51"
    note: "Only plane and radial (0,n) modes matter for horn-geometry development; angular modes are rotation-dependent and rarely useful"
  - relation: qualifies
    ref: docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/01_RESEARCH_RECONCILIATION.md
    locator: "sec 2a table"
    note: "Complete cutoff and power table for 36 mm exit; quarter-symmetric (0,1) mode and symmetry classification per plane"
review: {by: inherited, on: 2026-12-01, level: not_independently_checked}
code_anchors: []
supersedes: []
---

# KH-018: Modal bracket for round 36 mm exit: (0,1) at 11.62 kHz is the only axisymmetric mode in band

**Context:** When testing source sensitivity for a 1.4-inch driver exiting a round 36 mm throat, 
the physically grounded modal decomposition is **piston + (0,1) mode only**. The (0,1) mode 
(first radial mode, axisymmetric) cuts on at 11.62 kHz and carries increasing power through 16 kHz. 
Angular modes are present below 16 kHz but are rotation-dependent and do not drive horn-geometry 
optimization per established practice.

## Modal cutoff and power table (HornFab 36 mm round exit)

**Computation:** r₀ = 18 mm, c = 343 m/s, kappa_mn from J_m zeros. Lambda = coupling power factor 
per AES 6188 eq. 63. P' = sqrt(1 − (f_c/f)²) × Lambda = maximum power of a mode at equal amplitude, 
relative to plane mode.

| Mode (m,n) | κr₀ | f_cut (kHz) | Lambda | P' at 12.7 kHz (dB) | P' at 16 kHz (dB) | Symmetry | Use in horn design? |
|---|---:|---:|---:|---:|---:|---|---|
| (0,0) [plane] | 0 | 0 | 1.0 | 0.0 | 0.0 | plane-wave | **YES (piston base)** |
| **(0,1)** | 3.832 | **11.62** | **0.162** | **−11.8** | **−9.5** | **axisymmetric, quarter-symmetric** | **YES (source sensitivity bracket)** |
| (1,0) | 1.841 | 5.58 | 0.119 | −9.7 | −9.5 | angular; cos(φ); needs half/full domain | No (rotation-dependent) |
| (2,0) | 3.054 | 9.26 | 0.068 | −13.3 | −12.6 | angular; cos(2φ); quarter-compatible | No (measured role negligible) |
| (3,0) | 4.201 | 12.74 | 0.046 | — | −15.5 | angular | No |
| (4,0), (1,1) | 5.32 / 5.33 | 16.1 / 16.2 | — | — | — | above band | — |
| (0,2) | 7.016 | 21.3 | 0.090 | — | — | axisymmetric | No (above band) |

**Key fact:** At 12.7 and 16 kHz, the (0,1) mode power P' is −11.8 dB and −9.5 dB respectively—not 
negligible, but properly accounted for only via superposition of the two modes (piston + (0,1)), 
each with its own complex amplitude and phase.

## Why only plane + (0,1)?

1. **Below 11.62 kHz:** piston mode dominates; (0,1) is evanescent.
2. **11.62–16 kHz:** both are propagating. Angular modes (1,0) onwards cut on at 5.58 kHz and 
   carry measurable power, but Makarski (p. 51) establishes that only radial modes matter for 
   horn-geometry optimization. Angular modes require a full 3-D mesh (or half-model) and are 
   sensitive to driver rotation, making them unsuitable as a primary design variable.
3. **(0,1) is the first and only necessary radial mode in the band.**

## Implementation for source sensitivity (WP2)

**Current:** One BEM solve with an assumed uniform-piston source, yielding piston-model directivity.

**Enhanced bracket:** Two RHS per frequency:
- RHS₁: uniform piston (velocity 1.0 everywhere on source surface)  
- RHS₂: (0,1) modal profile (velocity proportional to J₀(κ₀₁ r), zero at axis, reversed sign at outer ring)

Superpose results with real or measured complex amplitude ratio a₀₁(f) and phase shift.

**Domain:** Quarter-symmetric (axisymmetry + symmetry plane in H and V) on the unchanged throat / 
mouth geometry. One additional solve at each frequency.

## Consequence: source-sensitivity band vs. piston-model band

- **Piston-model band (10–11.6 kHz):** single RHS, piston. Reliable to design.
- **Modal-sensitivity band (11.6–16 kHz):** two RHS, piston + (0,1). Results bracket the range of 
  realistic directivity given unknown HF1440 exit profile.

## References

- AES 6188 (Makarski 2004): Modal basis theory, Lambda table, equation 63
- RWTH 61507 dissertation (Makarski 2006): p. 51 (mode classification), Fig 8.8–8.14 (measured 
  directivity under modal superposition)
- Numerical check: `docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/01_RESEARCH_RECONCILIATION.md` 
  sec. 2a—Lambda and f_cut computed from first principles and verified against published table
