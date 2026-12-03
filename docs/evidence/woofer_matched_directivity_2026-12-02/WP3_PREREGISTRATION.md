# WP3 pre-registration — smallest discriminating installed experiment (proposed, NOT authorized)

Status: **proposal only.** This document grants nothing. No Boundary Lab project was staged, no
mesh compiled, no solve launched, no GPU lane touched, no owner approval is implied. The governing
handoff (`docs/handoffs/HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md` §5 WP3) explicitly says
"no current authorization granted"; this file is the pre-registration that a later GO can point at.

Baseline: HEAD `238f8b9d`, branch `hornfab-all-2026-11-18`. Boundary Lab pinned checkout
`C:/Users/hunte/Github/boundary-lab` at `15f9a89245a9adfec8c2f0006c164953ce381e58`, clean, probed
`BL_CAPABILITY_OK` (9 required files hashed; provider `geometry_providers/vented_enclosure`).

## 1. Questions and falsification

| id | question | falsified if |
|---|---|---|
| **A** | Do cabinet effects materially change the predicted woofer/horn angular match over the crossover? | installed/cabinet-only `E_level` differs from the piston-only screen by less than the declared effect size at every declared `fc`, on both planes |
| **B** | Does `E_slope` predict installed/crossover outcome beyond `E_level`? | the horn pair that wins on `E_level` also wins the installed raw-ripple/lobe outcome in every compared case |
| **C** | Does a smaller vertical aperture or a forward-overhang pose improve the actual listening window without sacrificing loading/HF? | the wider/taller variant is equal or better on listening-window variation at equal loading and HF coverage |

These are hypothesis tests on 2–4 pairings, not a predictive-model training set (handoff §5 WP3).

## 2. What the CPU work already established (do not re-litigate)

1. **The screen cannot see a cabinet.** `system/woofer_seed.py:1379-1382` computes one
   `screen_xo_bands` per driver from the horn fingerprints + analytic piston, *before* any box or
   pose exists. Every box/pose variant therefore shares the same piston mismatch. Question A is a
   direct test of that structural omission, not a refinement of the screen.
2. **The piston is a baseline, not the answer.** 10PR320 at 900 Hz: D30/D45/D60 =
   −0.83/−1.68/−2.57 dB, first −6 dB crossing 1148.9 Hz, 80° full width 1787.3 Hz. 12PR300:
   −1.28/−2.64/−4.07 dB, 926.98 Hz, 1442.1 Hz. Independent recomputation matches the handoff table.
3. **`E_slope` is not predictive on this archive.** WP1: 123 unique dense horns, ρ(`E_level`,
   `E_slope`) median 0.65 but sign-unstable across `fc` on H; under the case's own across-`fc` sigma
   most "reversals" fall inside 1–2σ. Verdict: diagnostic only, no objective. Question B is the only
   way to settle it.
4. **Mesh convergence is frequency-specific.** The only converged point in the recorded C4 ladder is
   1000 Hz (0.085 dB); 1100/1400/1600 Hz spread 1.17/9.04/14.69 dB and are non-monotone
   (`HORN_WOOFER_INTEGRATION_CLOSEOUT_2026-12-01.md:69`). A claim at 1100 Hz requires its own
   L0/L1 control, not an assumption.

## 3. Hard blockers (must be resolved or explicitly proxied before staging)

| id | blocker | evidence | consequence |
|---|---|---|---|
| **B1** | Driver moving profile unknown | `examples/systems/driver_geometry/faitalpro_10pr320.yaml` declares only cutout 230 / frame OD 261 / depth 110 mm; cone depth, surround width, dust cap absent. `system/boundarylab/motor_map.py:355-370` refuses `cone_depth_m`, `surround_width_m`, `cap_diameter_m`, `driver_y_m`; only `driver_diameter_m = 2*sqrt(Sd/pi)` is derived (Sd-equivalent, **not** moving incl. surround). BL's provider `parameters.py:13-27` requires all five. | A real-driver installed claim is impossible. Proxy runs are allowed as declared geometry-hypothesis tests (A/B), never as "driver X is better". Owner calipers/CAD is the unblock. |
| **B2** | No product-proportion cabinet from the current path | `system/bass_reference.py:192` sweeps only Vb/Fb/area; `bassbox.box_dimensions_mm` returns a driver-size square footprint with depth from gross volume. The `external_width/height/depth_mm_range` fields are **not** search variables. | The 500×300 mm product intent cannot be expressed. **The base experiment does not depend on this**: it reuses the existing 420×620×420 compiled box. It blocks only a later product-box question. |
| **B3** | `fits` flags are partly stubs | `bass_reference.py:180-189`: `neck_fits: True` and `driver_rear_depth_fits: True` are literals; only `box_dimensions_mm` rejects a bad depth. | "feasible" in the JSON is not a full mechanical proof. BL's own `validate` is the authority at staging (it enforces wall/port/cone clearance). |
| **B3b** | Port flare is not a resolved value | `bass_reference.py:255` carries `port_nfr = ranges.port_nfr_range[0]` and the module docstring says it is ignored at this tier. | The BL port NFR (0–0.8) must be declared explicitly at staging (provider default 0.12); it is a declared choice, not a derived one. Changing it changes the compiled port geometry, so it belongs in the case identity. |
| **B4** | In-repo BL solve adapter is inert | `system/boundarylab/run.py::solve_project` raises `BlockedByGate` by design. | Stage 1–2 (generate/validate) can be prepared; Stage 4 must be run with BL's own CLI under explicit owner authorization and the GPU lock. |

## 4. Pre-registered cases

### 4.1 Base experiment: one new cabinet-only solve against an existing installed case

**Reuse finding (lane A, `wp0_inventory.json`; verified here).** An installed 10PR320-proxy case
already exists, is `complete`, has both excitations and complex per-frequency fields, and its stored
grid passes the **legacy ±1/3-octave band at 900 Hz** (3 samples: 1000/1050/1100 Hz):

`system_runs/system/hf_assemblies_2026-12-01/20261201T061344Z-assembly-56560-6db07e17`

| declaration | value (from the compiled project) |
|---|---|
| enclosure | 420 × 620 × 420 mm external, wall 18 mm, driver centre Y 179 mm |
| port | area 28.27 cm², length 220 mm, NFR as compiled (BL default flare) |
| transducer | `driver_diameter_mm` 210.2 (**10PR320 Sd-equivalent proxy**), cone depth 40, surround 12, cap 50 — all BL defaults, **not** Faital values |
| motor | BL demo T/S (`bl` 8.0, `mmd` 0.035, `re` 5.8) — **not** the real 10PR320 motor |
| horn | `lecleach_rollback_1in_v6 9e02db06ecc3`, translation (0, 328.674, 40) mm |
| frequencies | 700, 1000, 1050, 1100, 1150, 1250, 1400 Hz (7, complete) |
| observations | H/V 37-point polars at 10°; five 2 m probes |
| excitations | `vented/voltage` and `excitation:horn` (independent) |

There is **no cabinet-only case at 420×620×420** (all three cases at this box have the horn). There is
also **no 10PR320 solve anywhere** and every one of the 29 solved assemblies imports the same horn
`9e02db06ecc3`. Therefore Question A is closed by exactly **one** new physical request:

> **Request 1 — cabinet-only, 10PR320 proxy, box 420×620×420, on the identical stored grid and
> observation set of `6db07e17`**, with the voltage excitation only.

The comparison is then **cabinet-only voltage field vs installed voltage field** from `6db07e17`,
normalised per frequency on the same angles. That isolates the horn's passive scattering/loading of
the woofer and needs no interpolation, no new metric and no horn A. It is a declared **proxy**
comparison (Sd-equivalent radiator, BL default cone/surround/cap, demo motor); it tests a geometry
hypothesis, never "driver X is better".

**Staging check before the solve:** confirm from the compiled projects that the horn in `6db07e17` is
external to the vented cavity (its translation puts it above the 620 mm box) **and** that the
`vented/voltage` excitation treats the horn boundary as passive (zero normal velocity), not as a
second driven source. If it intrudes into the cavity, or if the voltage field already contains a
driven horn, the cabinet-only compile must reproduce that state, or the pair is not controlled and
the request must be re-scoped before spending compute.

**Why one request, not two.** The handoff's step 1 allows two requests "if no exact reuse". An exact
installed reference exists, so buying a second installed solve would add nothing to Question A; it
would only replace the existing horn with horn A. That is the *next* question (B/C), not this one.

### 4.2 Horn A (step 2, deliberately not in the base request)

Horn A is resolved by a pre-declared rule, applied in this order, and the exact identity is recorded
in the staging manifest. It is **not** part of the one-request base experiment; it enters only if
step 1 shows a material cabinet effect or the owner asks for the horn-A chain.

1. the v04/waist candidate previously reported as `fe4c45e1dbcc` **only if** WP0 verifies its
   design → run → `response.npz` → family chain (no nearest-mesh or first-row join);
2. otherwise the archived 10 m horn with the most stored frequencies inside 700–1400 Hz that is not
   a detached-lobe reject and has a closed full-domain mesh;
3. otherwise **stop** — no substitute horn, no newest-mesh fallback (handoff §4).

**WP0 result (lane A, `wp0_inventory.json`, independently re-measured here):** rule 1 is satisfied.
`fe4c45e1dbcc` is a FREEFORM, 10 m, 12-frequency archived horn in
`runs/20261201T065511Z-screen-89f7e9`. Full −6 dB widths, interpolated from the raw cuts:

| f | H full width | V full width | stored `bw_h_deg` / `bw_v_deg` |
|---|---:|---:|---:|
| 827.75 Hz | 94.83° | 109.68° | 95.01° / 109.94° |
| 1065.04 Hz | 77.98° | 85.83° | 78.13° / 85.99° |
| 1370.35 Hz | 65.87° | 69.78° | 66.00° / 69.91° |

The cut decays monotonically with no re-rise at these frequencies, so the recomputed main-lobe width
and the stored `bw_*` agree to 0.2° — N7's two-definition trap is **not** triggered for this horn.
It is a genuine "wide-then-narrowing" candidate (95° at 828 Hz → 66° at 1370 Hz), i.e. a horn that
narrows through the crossover rather than one that is 80° everywhere. That is exactly the case the
hypothesis is about. Its mesh, response and source chain are recorded in the inventory JSON; the
staging manifest must re-verify them, not trust this summary.

**Grid/support consequence (measured).** At 900 Hz this horn has only **2** stored samples inside
the legacy ±1/3-octave band (827.8 and 1065.0 Hz) and only **3** inside ±1/2 octave; it is therefore
**refused by the production screen at 900 Hz** and excluded from WP1's slope cohort (≥5). The fixed
common band 700–1400 Hz holds 3 samples (827.8 / 1065.0 / 1370.3) and is the only band on which an
archive-stage `E_level` for this horn is admissible. **No `E_slope` claim can be made from its stored
grid**; that requires the new dense solve. This is the concrete proof that WP3 is not optional for
this horn.

**Identity caution.** Lane A's inventory §1.4 shows the `fe4c45e1dbcc` design hash has **four
distinct stored contents** (one LF+HF 250–8000 Hz, three HF-only 4000–16000 Hz). The staging
candidate is the LF+HF response `5897797e…`; the widths above were re-measured on the 12-frequency
occurrence in `runs/20261201T065511Z-screen-89f7e9` and agree with the stored `metrics.json` within
0.2°. Staging must pin the exact response sha256, never the design hash alone.

Pose: `AssemblyPose` with the woofer below the horn (`separate_above`), symmetric X, minimum legal
centre separation derived from the real frame OD, forward overhang only if `collision.py` and
`clearance.py` pass with the declared 1 mm minimum gap. For the analytic oracle only:

| driver | min centre separation (300 mm horn + frame + 10 mm gap) | first vertical null at 900 / 1000 / 1100 Hz |
|---|---:|---|
| 10PR320 (frame 261 mm) | 290.5 mm | 41.0° / 36.2° / 32.5° |
| 12PR300 (frame 315.2 mm) | 317.6 mm | 36.9° / 32.7° / 29.4° |

These are equal-point-source oracles with a scalar delay. They are **not** a prediction for shaped
drivers, a finite listener radius, or cabinet diffraction; they exist to catch unit/angle errors.

### 4.3 Observation geometry

**Base experiment (step 1) reuses `6db07e17` exactly**: 700/1000/1050/1100/1150/1250/1400 Hz, H and V
37-point polars at 10°, five 2 m probes, `exp(+iωt)`, 2 m reference. This is deliberate: a common
grid is what makes the comparison admissible without interpolation, and it already passes the legacy
±1/3-octave band at 900 Hz.

**Refinement (step 5, separately approved)** may move to 350–2800 Hz at 1/12 octave (37 nodes) plus
exact 800/900/1000/1100 Hz, and 5° signed cuts to ±90° — but only if the reference and the compared
case are both re-solved on that grid, so the pair stays common. Never interpolate one onto the other.

Across all steps:

* Signed H and V arrays, never collapsed; reference direction physically declared and identical
  across compared cases (the 2026-11-22 installed cases recorded the 2 m cabinet centre 9.33° below
  the horn axis; do not silently reuse that reference).
* Sphere only if the pinned BL supports the required quadrature for this enclosure; otherwise no
  DI/power claim from two cuts.

## 5. Request ladder (sequential; each step gated)

| step | request | count | gate to proceed |
|---|---|---|---|
| 0 | reuse the existing installed `6db07e17` and run WP1/legacy metrics CPU-only on its voltage field as the baseline | 0 new | **done in principle**: the case exists, is complete, has both excitations and 3 samples in the legacy ±1/3 band at 900 Hz. Replay its metrics before spending anything. |
| 1 | **cabinet-only 10PR320 proxy in 420×620×420 on the exact `6db07e17` grid/observations** | **1** | owner GO; the case compiles and BL `validate` passes; proxy declarations recorded (Sd-equivalent 210.2 mm, BL default cone/surround/cap, demo motor). |
| 2 | installed 10PR320 + horn A (`fe4c45e1dbcc`) in the same box/pose, same grid | 1 | step 1 shows a material cabinet effect (§6), or the owner specifically wants the horn-A chain; horn A has never been staged in a box, so this also buys the mesh chain. |
| 3 | alternate horn B differing in width/height in the same box/pose | 1 | step 2 shows the horn effect is distinguishable from the cabinet effect. Lane A's best horn-B candidate is `6d4802e7ac73` (H 107–117° across 782–1351 Hz, 15 in-band nodes, 10 m, 581×366×214 mm). |
| 4 | repeat the pair on 12PR300 (existing 12PR300 installed cases are a different box: 320×360×500) | ≤2 | step 3 merits it |
| 5 | one mesh refinement + one frequency/angular refinement of the reference | 2 | separately approved, with the L0/L1 agreement criterion below |

**Maximum proposed authorization for this round: one base request (step 1).** Everything after
requires a new GO. No request is authorized by this document. This supersedes the earlier two-request
draft in this file: the exact installed reference was found during WP0, so the second installed solve
buys nothing for Question A.

**Optional alternative boxes (not used here).** If the owner rejects the 420×620×420 box, the
feasibility path yields 10PR320 48.3 L / Fb 41.7 Hz / port 138.8 cm² / neck 492.8 mm in
317×317×726.9 mm (+1.18 dB excursion margin, 16.7 m/s port velocity = 98 % of the 17 m/s limit) and
12PR300 in 371×371×529.7 mm (+2.62 dB, 14.5 m/s). Neither has a mesh; either would need its own
staging, and the 10PR320 port has no prototype headroom. They are not part of the base request.

## 6. Pre-declared effect size and decision rules

* **Convergence control.** Before any metric claim at a frequency, an L0/L1 pair must agree within
  **1.0 dB** at that frequency on the declared axis (the existing proposal #5 criterion). 1000 Hz is
  already converged at 0.085 dB in the C4 ladder; 1100/1400/1600 Hz spread 1.17/9.04/14.69 dB and are
  secondary until their own control exists; 700/1050/1150/1250 Hz have **no** recorded convergence
  anchor. The base experiment therefore uses **1000 Hz as the decision frequency** and reports the
  other stored frequencies descriptively. A claim at any other frequency requires its own L0/L1 pair.
* **Material cabinet effect (Question A).** Two quantities are reported separately, on the same
  signed angles and the same stored frequencies:
  `Δ_screen = |E_level(installed) − E_level(piston-only screen)|` (how wrong the existing screen is)
  and `Δ_horn = |E_level(installed) − E_level(cabinet-only)|` (the horn's passive contribution the
  screen omits). **Material** if either exceeds
  `max(1.0 dB, 3 × the measured convergence delta at that frequency)` on any declared plane/`fc`;
  **immaterial** if both are below it everywhere; otherwise **indeterminate** — do not spend step 2.
  `Δ_horn` is the decision quantity for step 2; `Δ_screen` is the quantity the system owner needs.
* **Slope increment (Question B).** Report `E_level`, `E_slope`, raw ripple, null depth/angle and
  the normalized transition on the same signed angles. `E_slope` is credited only if the horn order
  it produces matches the installed raw outcome on **both** compared pairings and survives the
  ±100 Hz band shift by more than the case's own across-band sigma. Otherwise retain as diagnostic.
* **Vertical/overhang (Question C).** Credit only if the listening-window spectral variation
  improves by more than the convergence bound **and** loading onset / HF coverage do not degrade by
  more than the same bound.
* No universal pass threshold is declared; every number is relative to the measured convergence
  delta of that case.

## 7. Explicit stop conditions

Stop and report, do not improvise:

* BL `validate` refuses the assembly (fit, port, cone, wall) → fix the case declaration, not BL.
* The required horn/pose has no verified full-domain mesh → separate case, no fallback mesh.
* The driver geometry stays absent and a real-driver claim is requested → refusal (proxy only).
* Any attempt to compress the 2 m and 10 m cohorts, or to rank raw J across cohorts → refusal.
* A second physical request is attempted without a new GO → refusal.
