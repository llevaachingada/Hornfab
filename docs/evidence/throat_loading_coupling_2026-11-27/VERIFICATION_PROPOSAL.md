# WP5 verification proposal — acoustic-integrity follow-up

**Status: proposal only. This document does not authorize a solve, a queue, a measurement or a
campaign.** Each section below states a proposed test, its diagnostic target and the explicit
owner gate that must open before it is run. It is a planning artefact for
`docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md` WP5; it is not evidence that anything was run.

The R0 retrospective in `reflection_r0/` is the only product of this lane. Everything here is a
proposal for later, separately authorized work.

## 1. Archived cases (no new solve)

The candidate pool is drawn from stored runs, before any new metric ranking is inspected:

- Gate A reference trio: `fold_warm` (`00826f071b24`), `ext_throat` (`a23763f1c6fc`) and
  `R-OSSE` (`fd45d3b5e62f`), as recorded in
  `docs/evidence/xo_loading_gateA_2026-11-19/gate_a/summary.json`.
- FAV-001 (`4140768780f0`) and the stored FAV / matched-family variants listed in
  `reflection_r0/summary.json` (`favL1__2in_single`, `favL1__kv3_single`,
  `favL1__2in_kv2_single`, `favL__2in_home`, `favL__2in_c500`, `favL__2in_c500_open115`).
- The bb_h sweep manifest, plan section 2.4 (16 jobs, control through `h065_th025_epw9`).
- Any additional matched family only if its stored run directory and response already exist under
  `runs/`; otherwise it is `[unresolved]` and is not fabricated.

**Candidate-selection-before-ranking rule.** Candidates are selected first, from the archived
set, to span the gate margins (near-threshold, safely-passing and failing cases) and the design
families. Only after the candidate list is frozen may new metric rankings be computed. A metric
must not choose its own validation cases.

## 2. Proposed frequency grids

All grids are exact requested frequencies; no interpolation at solve time.

| Grid | Range | Step | Points | Purpose |
|---|---|---|---:|---|
| Dense LF | 450–1800 Hz | 1/24 octave | 49 | resolve the LFP bracket and near-threshold R |
| Dense LF extension | 250–1800 Hz | 1/24 octave | 70 | only if the 450 Hz LFP bracket is missing |
| Linear LF pilot | 250–2500 Hz | 25 Hz | 91 | linear-frequency pilot for the exit study |
| Broadband | 250–12000 Hz | 25 Hz | 471 | selected cases only |

The 1/24-octave grid is 49 points because `log2(1800/450) * 24 = 48` intervals. The extension to
250 Hz is authorized only by the stated bracket condition, and is not a default; it adds
`ceil(24 * log2(450/250)) = 21` points below 450 Hz, for 70 total.

## 3. Fixed controls

- **Frequency tests:** one mesh per design, fixed for every frequency in the grid.
- **Mesh tests:** exact frequencies held fixed while the mesh is refined.
- **Backend checks:** same medium, same source basis, same angular/frame convention, same
  reference plane. A backend change is not mixed with a mesh or frequency change.
- Power factor and phasor basis are recorded per result; peak and RMS are never mixed silently.

## 4. Diagnostic targets

These are acceptance targets for the proposed work, not claims about current data:

| Diagnostic | Target |
|---|---|
| R difference near a threshold | ≤ 0.02 in `Re(z)` |
| LFP bracket | ≤ 1/24 octave, with a stable onset across the bracket |
| Velocity–power change near XO | ≤ 0.25 dB |
| Energy balance | ≤ 5 % relative error, only where the field is adequately radiating |

Targets are tightened only from measured convergence, never silently and never to make a case
pass.

## 5. Solve-count proposal (not authorization)

| Work | Cases |
|---|---:|
| Dense LF: 3 designs × 49 frequencies | 147 frequency cases |
| Linear LF pilot: 2 designs × 91 bins | 182 frequency cases |
| Broadband: selected cases × 471 bins | 471–942 frequency cases |

These counts are a budget estimate. Actual throughput must be benchmarked on the current backend
before any queue is built; the estimate does not reserve GPU time.

## 6. Exit-geometry study

Four matched geometries with the same envelope, mouth, depth and mounting where possible, an
explicit entrance change and C1/C2 transitions:

| Nominal class | Actual entrance diameter |
|---|---:|
| 1 inch | 25.4 mm |
| 1.4 inch | 35.56 mm |
| 1.5 inch | 38.1 mm |
| 2 inch | 50.8 mm |

The study prioritizes the 1.4-inch and 2-inch entrances for the 700 Hz band. For the proposal,
only a CPU reduced-order model is permitted; BEM verification is a later, separately authorized
step. The plan must print and measure both the winner and the runner-up, because a single winner
does not establish a geometry effect.

## 7. Measurement plan (proposal only; no compliance claim)

- Impedance tube at the **actual** reference plane of the candidate, not a nominal port plane.
- Schurer comparison for the two-port / calibration treatment.
- Makarski two-port method for the source-port characterization.
- ISO 10534-2 as a *method reference* only.
- IEC 60268-21/22 and AES75 as *guidance* only.
- No standards-compliance claim is made by this proposal or by any R0 output.

## 8. Stop conditions

A proposed run does not start until:

- the owner explicitly authorizes compute;
- one GPU solve at a time is enforced machine-wide;
- no active job is interrupted;
- WP0–WP2 are validated before any large campaign;
- the candidate list was frozen before ranking was inspected.

If any condition fails, the work stops and reports; it is not improvised.
