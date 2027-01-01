---
name: hornlab-system-integration
description: Route a HornFab two-way system question — crossover, driver model, woofer directivity, cabinet/port, phase/filters/spacing, installed vs free-standing, raw vs masked — and refuse claims the stored data cannot support. Use when a standalone horn score, driver spec or matching-name brief is being promoted to system merit. No blanket minimum crossover and no production promotion of an uncalibrated model.
---

# System integration

A horn's standalone J is not a speaker. Before a system claim, name the system mode
(free-standing two-way, installed, MEH: use `hornlab-meh` first), the fidelity level, and the artifact that carries
the claim.

## 1. Read the contract, not the prose

`hornlab_search/system/contracts.py` header is the frozen convention set for this package:

- time convention `exp(+j omega t)`; imported isolated-horn fields must be converted at the
  import boundary (unit normal acceleration, `exp(-j omega t)` → velocity-normalised) and the
  conversion recorded in provenance (`hornlab_search/compare/hornfab_side.py` direction);
- quantity pressure, Pa, RMS phasors; a complex field is per input unit as declared in
  `SourceBasis.per_input` (`"V_rms"` vs `"normal_velocity_mps"`) — the woofer/horn reference
  mismatch in `hornlab_search/system/reference.py` is the classic trap;
- a coherent multi-source combination requires equal time convention, quantity, per-input
  normalisation **and** a declared observation frame, and the propagation phase factor is
  applied at most once;
- **phase honesty**: a magnitude-only asset may enter level-only screening only. It can never
  enter phase-sensitive combination, delay optimisation or a claimed acoustic crossover — the
  code raises `PhaseUnavailable` instead of imputing phase. `StatusToken` records
  `SCREEN_ONLY` / `REFUSED` / `PHASE_UNAVAILABLE`; do not launder those into `PASS`;
- fidelity labels: numbers are comparable only within one declared fidelity level **and** one
  `system_objective_version`; an existing horn `physical_solve_id` / `score_id` is never reused
  as a system identity.

## 2. Crossover and directivity

**Does the score fit the horn's job? (owner, 2026-12-29)** Consider it before ranking, tuning or queueing, and ask the owner when unsure. A horn over a woofer should match that woofer's spread near the crossover, H and V; `home_w1_12k7_v1` marks that down. Table: `docs/knowledge/SCORING_REFERENCE.md`, "Which score fits the job?".

- Route the question through `docs/knowledge/research_routes.yaml` IDs
  `system_crossover_phase_centre`, `driver_nonlinear_and_hom_limits`,
  `measurement_claim_and_standards` when applicable, then verify locally
  (see `hornlab-research-routing`).
- The existing evaluator is `hornlab_search/system/compatibility.py::shape_mismatch` and
  `::screen_xo_bands`. It is a level-only, weighted angular mismatch with fixed defaults and a
  heuristic pass level — preserve its recorded result and identity; do not retune it into a new
  threshold inside a task.
- Never derive a minimum crossover frequency from a driver datasheet spec alone. Crossover is a
  joint property of horn loading, driver excursion/compression, directivity overlap, spacing and
  filter phase. State which of those is actually bounded by data.
- Woofer directivity is usually a seeded ideal piston (`hornlab_search/system/woofer_seed.py`) evaluated before
  box/pose iteration: it is a proxy, not a measured cabinet radiation source. Do not present a
  piston mismatch as an installed result.

## 3. Cabinet, port, spacing, installation

- `hornlab_search/system/bass_reference.py::feasible_boxes` samples Vb/Fb/area and takes cabinet proportions
  from `tools/bassbox.py`; external bounds are not general search variables. Box feasibility,
  physical clearance, support and driver protection are separate axes from acoustic merit.
- `hornlab_search/system/assembly_pose.py` and `hornlab_search/system/combine.py` own placement/combination; phase-centre,
  source-position and observation-frame disagreements are contract errors, not adjustable knobs.
- Free-standing, baffle-mounted and installed (in-room) responses are different claims. Never
  transfer a free-standing polar to an installed claim, or an ideal-source pattern to a real
  driver, without saying so.

## 4. Raw vs masked

Crossover sums are reported twice: raw and null-masked. The masked value is a diagnostic; the
raw null is the phenomenon being measured (`hornlab_search/system/crossover_study.py` header and its recorded
raw/masked pairs, e.g. `xo_ripple_raw_db` acceptance numbers). Report which one you quote, and
never let a masked improvement stand in for a real crossover.

## 5. Driver models

`docs/guides/DRIVER_MODEL.md` is report-only. A T/S motor may be real while the acoustic
radiator is still a proxy: `motor_map.geometry_overrides` derives driver diameter from Sd and
explicitly refuses missing cone depth/surround/cap. Do not promote an Sd-equivalent diameter as
real CAD, and do not promote an uncalibrated driver/acoustic model into production scoring.

## 6. Traceability and sparse support

Verify trace joins on the physical manifest, not on a `candidate_id`. SYS-18 clamp/sparse
support correction and stage candidate/screen trace IDs landed earlier — check the live state in
`docs/handoffs/HORN_WOOFER_INTEGRATION_CLOSEOUT_2026-12-01.md`,
`docs/handoffs/HORN_WOOFER_SYSTEM_ARCHITECTURE_IMPLEMENTATION_2026-12-01.md` and
`docs/handoffs/HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md`. That last document is a
**plan (documentation-only, revision 2), not authorization and not a solved result** — verify
its status before citing it as current capability. Sparse-support refusals and empty admissible
rows are evidence, not an obstacle to route around.

## Complete-speaker search (owner, 2026-12-17)

For the reference two-way, search the complete speaker, not the horn alone. Runner: `docs/evidence/reference_speaker_2026-12-14/scripts/wrap_speakers.py`
(X08 wrapped round a 10- or 12-inch woofer; installed 28-point solve, the same wrapped horn alone to 12.7 kHz, then delay, gain, slope and polarity per crossover).
`full_band.py` beside it solves one speaker as a single model from 200 Hz to 8 kHz, with the box front refined for 8 kHz.
Use the **wrapped** horn's own response above 4 kHz, never its symmetric parent: a full wrap changes H by up to 9 degrees there (13 near 1.8 kHz).

## 7. Reporting

Return: system mode, fidelity level, `system_objective_version`, exact artifact locator, whether
the number is raw or masked, which axes are calibrated vs modelled, and what the data cannot
support. A standalone J is never complete system merit; existing system skills and lanes keep
their own authority, and this skill authorizes no solve, DSP or production objective change.

## 8. Component assembly preview (2026-12-16 closeout)

- Use `hornlab_search.system.component_assembly` (shared CPU service) through
  `preview_for_case`/`preview_for_draft` and CLI `component-inventory`, `assembly-preview`,
  `assembly-fit`. GUI uses the same service.
- Exact cabinet identity requires box/`box_parameters`, cabinet mesh sha or canonical recipe,
  source channel tags/motion, prescribed-unit-axial-acceleration termination and verified field
  bytes; a missing case driver is never a wildcard; `independent_cabinet_field` and source role
  must be true. Manifest-only availability is not eligibility.
- Frequency interpolation is bounded (0.5 oct) and never qualifies native support: interpolated
  preview curves are diagnostic only; installed metrics/gate/tolerance and fit are unavailable
  (`REFUSED_NATIVE_SUPPORT`). Do not rank candidates, run optimizers or claim a pass badge on an
  approximate preview. One matching cabinet solve does not establish predictive accuracy.
- The installed coupled BEM remains the verified reference. Promotion is the existing reviewed
  `installed-plan` + explicit single `installed-bem` solve, preserving the draft and pinned A.
- Matched validation evidence and corrected BL/Deploy/BEAT claims/licensing:
  `docs/evidence/component_assembly_2026-12-16/README.md` and `SUPERSEDING_NOTE_2026-12-16.md`.
