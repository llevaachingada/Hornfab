---
id: KH-017
short_title: Driver exit is HOM-dominated above transition frequency; piston BEM model unreliable there
status: supported_with_scope
kind: empirical_result
statement: >
  Above a driver-specific transition frequency (measured 10–16 kHz for 2-inch drivers, ~13–14 kHz
  for the two 1.4-inch drivers in Makarski's development case), the exit velocity profile is 
  dominated by higher-order modes (HOM), and a uniform-piston BEM source does not predict real 
  directivity in that band.
scope:
  families: []
  sources: [assumed_ideal_piston_source_36mm_2A]
  mounting: [free_standing, quarter_model]
  band_hz: [10000, 16000]
  units: "degrees; frequency in Hz; modal power relative to plane mode"
  conditions:
    - "measured at real 2-inch and 1.4-inch compression-driver exits, smooth horn loads"
    - "transition frequency is a physical property of the driver, not the horn"
    - "above transition, source modeling must account for modal content to match measured directivity"
does_not_apply_when:
  contexts:
    - assuming a uniform piston is correct below transition (use case-by-case measured profile)
    - claiming BEM piston-model beamwidth above transition is a verified product property
    - treating transition frequency as invariant across driver models
evidence:
  - relation: supports
    ref: SRC-MAKARSKI-61507
    locator: "pp. 35, 40, 119 Fig 8.8, 121"
    note: "Measured modal participation at driver exit; transition frequency 13–14 kHz for two 1.4-inch drivers; statement 'it is not useful to optimize the directivity above the transition frequency with respect to the fundamental mode directivity' (p. 121)"
  - relation: supports
    ref: SRC-AES-12743
    locator: "Fig 2, 3, 5"
    note: "Scanned p/v profiles of 2-inch driver exits at 5/10/15 kHz; outer ring anti-phase motion at HF"
  - relation: supports
    ref: SRC-AES-12845
    locator: "sec 3.3, conclusion"
    note: "Modal decomposition of driver exit; evidence that piston assumption fails at HF"
review: {by: inherited, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/design/generators/sculpted_rosse_family.py, symbol: "_source"}
supersedes: []
---

# KH-017: Piston BEM source is unreliable above driver transition frequency

**Context:** A measured compression-driver exit is not a uniform piston at HF. Each driver transitions
at a characteristic frequency above which higher-order modes (HOM) dominate the exit profile. BEM 
simulations using an assumed uniform-piston source above that transition predict directivity that 
does not match real measurements.

## Measured transition frequencies

| Driver size | Measured transition range | Source |
|---|---|---|
| 2-inch (B&C 750-8, BMS 4592, EV DH1A) | 10–16 kHz | AES 6097 Fig 2–5; Makarski thesis Fig 3.11–3.14 |
| 1.4-inch (Makarski development cases A/B) | ~13–14 kHz | Makarski thesis p. 119, Fig 8.8 |

## What actually happens at the exit

Below transition: outer and inner dome motion remain nearly in-phase; measured profile approximates a 
uniform piston.

Above transition: outer ring vibrates in anti-phase with inner dome, or is stationary. The modal 
energy shifts to higher radial and azimuthal modes. No simple axisymmetric piston can represent this.

## Consequence for HornFab simulations

1. **12–16 kHz beamwidth results using an assumed piston source are piston-model properties**, not 
   verified product properties of a real 1.4-inch driver or horn.
2. **Source sensitivity must be tested separately** (see KH-018) with modal decomposition—piston plus 
   complex amplitude and phase for the (0,1) radial mode—to bound the range of realistic directivity.
3. **WP7 (product handoff) must report results as a piston-model band and a modal-sensitivity band**, 
   clearly separated.

## Common incorrect transfer

WRONG: "Our 16 kHz beamwidth is 39 degrees, so the horn will deliver 39 degrees in the product."

CORRECT: Under an assumed uniform-piston source model, the simulated beamwidth is 39 degrees. A 
real 1.4-inch driver's true exit profile above ~14 kHz is unknown (measured only for 2-inch and 
one development case); the real on-axis and off-axis directivity will differ. Report the piston-model 
value, disclose the transition frequency above which it becomes unreliable, and test source sensitivity 
with modal components per KH-018 before releasing a product specification.

## References

- Behler & Makarski (2004): Scanned velocity and pressure profiles at multiple 2-inch driver exits
- Makarski (2004, 2006): Modal basis decomposition method and measured transition frequency table
- Patent and product development implications: `docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/01_RESEARCH_RECONCILIATION.md` sec. 2
