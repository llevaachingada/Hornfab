---
name: hornlab-acoustic-integrity
description: Check the acoustic integrity of a HornFab observation before trusting a metric, J or design claim — source model, units/sign/normalisation, mesher vs generator geometry, angular sampling, distance, censored/missing values, impedance/loading/reflection interpretation, and frequency vs mesh convergence. Use when a number is being read, compared or promoted. No universal thresholds and no new objective.
---

# Acoustic integrity

Every metric is a number attached to a model. Before you compare, promote or quote it,
establish what physical object produced it. This skill audits the observation; it never
invents a threshold, a weight, a term or a solver route.

## 1. Source model

- Was the solve driven by an **ideal throat** (unit normal velocity / pressure source) or a
  driver-informed model? An ideal source cannot establish real-driver output, nonlinearity,
  compression or thermal behaviour.
- Record the source basis and the throat/location it drives. `hornlab_search/types.py`
  (`MeshSpec`) plus the case's stored run metadata (`source_motion`, `quadrants`, `mesh_scale`
  are captured together — see `hornlab_search/solve/beat.py`, `hornlab_search/solve/bempp.py`)
  are the authority, not prose.
- A paired-driver claim needs the driver model from `docs/guides/DRIVER_MODEL.md`, and it is
  report-only: it changes no J, brief, config or solve.

## 2. Units, sign and normalisation

- Confirm the quantity is dBA, dBA/2, absolute p, or a normalised polar — and what it was
  normalised to (on-axis, reference pressure, 1 m, 1 m/s, 2.83 V RMS). Mixed input references
  are a real failure mode: `hornlab_search/system/reference.py` states the woofer channel is
  normalised per 2.83 V RMS while the horn channel is per 1 m/s normal velocity. Never subtract
  or blend those without an explicit conversion.
- Watch `mesh_scale` (mesher writes metres; `hornlab_search/mesh/build.py` asserts bbox 0.02–5.0 m), mm/m
  confusion, and the sign/phase convention of complex pressure and of phase-centre offsets.
- `metrics.yaml` is linkage only. Defaults, weights, tolerances and bands live in
  `docs/knowledge/SCORING_REFERENCE.md` and the code under `hornlab_search/objective/` and
  `hornlab_search/metrics/`. If the two disagree, code + SCORING_REFERENCE wins; report the doc drift.

## 3. Geometry provenance: mesher vs generator

The generated/commanded geometry, the meshed surface and the solver-bound mesh are three
different objects. Check commanded vs realised throat, mouth, wall law and symmetry (quadrants
vs symmetry flag must derive from one source). A generator law that never reached the mesh is
not evidence of the shape; a meshed shape with altered mouth is not evidence of the law.

## 4. Sampling, distance and censoring

- Angular sampling: balloon vs cuts. `MetricSet.di_source` must be `"balloon"` or
  `"cuts_estimate"`; a `cuts_estimate` DI is a screen estimate and no checkpoint passes on it.
  `hornlab_search/system/balloon_metrics.py` and the DIR/DI sections of SCORING_REFERENCE define
  what the grid can support. Sparse or truncated grids are admission evidence, not noise.
- Distance/far-field: state the reference distance; a finite-distance or installed measurement
  is not a free-field polar. Loudspeaker-derived and ideal-source patterns are separate classes.
- Censored/missing values: clipping, absent bands, holes in a polar, `-1.0` sentinels, NaN term
  fills and evaluator fallbacks are *missing data*, not zeros and not good scores.
  `hornlab_search/objective/replay.py` (`exact_complete` vs `partial_unsupported`,
  `STATUS_PARTIAL_UNSUPPORTED`) and `NAN_TERM_FILL` in `hornlab_search/objective/terms.py` are the mechanisms;
  a partial row may be diagnosed, never ranked beside complete rows, and never filled synthetically.

## 5. Impedance, loading and reflection

- Loading/Re(Z) results are a mechanism measurement, not an acceptance verdict. Lowest J does
  not imply an accepted loading design, and a loading gate is a policy choice, not a universal
  physical requirement (see the `loading_and_impedance` concept and its forbidden equivalences
  in `docs/knowledge/vocabulary.yaml`).
- Do not equate loading onset, coverage onset, crossover frequency or flare cutoff. They are
  four different frequencies with four different causes.
- An internal-reflection diagnostic (`internal_reflection_diagnostic` concept, WP6 R0 in
  `docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md`) reports a signature; it does not by itself
  prove the physical mechanism.

## 6. Frequency vs mesh convergence

Treat these as independent axes, never one "converged" flag: mesh density/EPW and local
curvature; frequency density; boundary-condition and source model; observation sampling.
`MeshSpec.epw` yields derived `f_valid_p95_hz` / `f_valid_max_edge_hz` = C/(epw*edge)
(`hornlab_search/compare/export_for_bl.py:66-67`,
`docs/knowledge/claims/KH-014_mesh_epw_declarative.md`) — a mesh *statement*, not an
accuracy guarantee; `element count == accuracy` is a forbidden equivalence. Denser frequencies
at fixed mesh and finer mesh at fixed frequencies are different experiments and can reverse a
screen-vs-verify ranking.

## 7. Reporting

For each claim, return: what was measured vs derived vs inferred; the source model, band and
sampling actually used; the supported band and its confidence limits; what the observation
cannot support (untested extrapolation); and the exact artifact locator you read. No universal
numerical thresholds and no new objective are added here. Current acoustic-integrity state comes
from `docs/START_HERE.md` / `docs/INDEX.md`, `docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md` and
`docs/evidence/throat_loading_coupling_2026-11-27/README.md` — check live status, not this text.
