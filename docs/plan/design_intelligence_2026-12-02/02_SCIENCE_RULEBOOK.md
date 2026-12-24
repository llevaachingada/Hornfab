# 02 - Science rulebook (`di-rules-v1`)

This is the scientific judgement that the orchestrator and coding agents **apply, not re-derive**. If a case
is not covered here, the answer is `unsupported` or `incomplete` with a reason, and a NOTES entry, never an
improvised rule. Changing a rule bumps `RULEBOOK_VERSION`.

Before editing this file or extending a rule: read `docs/knowledge/README.md`, the family card for the
affected family, `docs/knowledge/FAMILY_LAWS.md`, and run the `hornlab-acoustic-grounding` check. A rule
that encodes a new acoustic priority requires `hornlab-typology-research` first.

## 0. Four kinds of statement (never mix them)

| Kind | Example | Where it may appear | Label in GUI |
|---|---|---|---|
| **Observation** (evaluated BEM result) | "V main-lobe width 38.2 deg at 6.3 kHz, target 40-60 deg" | Finding `bins`, `measure` | "Observed (simulation)" |
| **Proposed mechanism** | "Waist position may control HF V width" | `hypotheses` | "Possible cause (hypothesis)" |
| **Prediction** (model or analogy) | "A +1.5 deg wall angle should widen V" | `expected`, DI6 overlays | "Expectation, not a result" |
| **Physical measurement** | none in the archive today | never inferred | "Measured (lab)" |

The archive is uniform-velocity-cap BEM of a rigid horn with no enclosure and no viscothermal loss, observed at a
finite radius (2 m, 10 m or 8 m). Every number is a simulation of that model.

## 1. Diagnostic rules

Common inputs: the pinned row's stored arrays from `Snapshot.curve(i)`:
`freqs_hz, bw_h_deg, bw_v_deg, di_db, main_lobe_{h,v}_deg, main_lobe_{h,v}_censored, di_fullsphere_db,
re_z_throat, outside_peak_{h,v}_db` (absent arrays are `None`). The goal's band, corridor per plane per
frequency and onsets come from the GoalRef (01 section 4.2).

### R-SUPPORT (always first)

- Call `explorer.query.band_support(freqs, q)` with `q` carrying the goal band and `max_gap_oct`.
  Default policy `max_gap_oct = 0.5` (screen grids step about 0.31-0.37 octave, so a 0.25 default would refuse
  every screen horn; ADR 10.2.3 says there is no universal threshold, so the value is recorded in every result
  and the explicit goal form may change it).
- Unsupported band -> every coverage rule is `unsupported` with reason `band_support_failed` and the
  numbers `edge_gap_oct`, `max_internal_gap_oct`. Do not interpolate, extrapolate or join gaps.
- Fewer than 6 stored in-band bins -> caveat `SPARSE_GRID` (findings may still be reported).

### R-COV (coverage, per plane)

1. **Width basis.** `main_lobe` when `feature_status == "ok"` and the main-lobe array exists; otherwise `legacy`
   with caveat `LEGACY_WIDTH_ONLY` ("outermost -6 dB crossing; a detached lobe can look like width").
   Coverage is TOTAL included angle (KH-011).
2. **Corridor per bin.** For v9+ historical goals, the `profile` arrays from `scoring_view` interpolated in
   log10(f) exactly as `targets.profile.profile_value` does (no extrapolation; hold end anchors). For selection or
   explicit goals, the flat corridor `[h_lo, h_hi]` and `[v_lo, v_hi]`. For pre-v9 target-mode goals see 01
   section 4.2 (`target_plus_tolerance` or `unknown`). Bins below the plane's onset frequency are
   `not_applicable` for historical goals (the scorer masks or treats them one-sided there).
3. **Bin state.** `pass` if lo <= w <= hi. `fail_narrow` if w < lo. `fail_wide` if w > hi. A censored main lobe
   (`*_censored == 1`) is a lower bound: `fail_wide` only if the lower bound already exceeds hi, otherwise
   `indeterminate` (ADR 11.1.4). Missing value -> `missing`.
4. **Episodes.** Group consecutive bins with the same fail direction. One `indeterminate` bin may sit inside an
   episode; two consecutive break it. An episode with >= 2 fail bins is a finding with status `observed`.
   A single isolated fail bin goes to `isolated_bins` on an `incomplete` finding ("one stored frequency; not
   enough support to call a band").
5. **Position.** `band_bottom` if the episode contains the lowest applicable bin, `band_top` if it contains the
   highest, `whole_band` if both, else `interior`.
6. **Codes.** `COV_H_NARROW`, `COV_H_WIDE`, `COV_V_NARROW`, `COV_V_WIDE`. Measure: worst and mean deviation in
   degrees from the nearer corridor edge, `n_bins`, `n_indeterminate`, octave span.
7. **No-violation result.** If every applicable bin passes, emit one `not_observed` finding per plane carrying the
   checked band and support numbers. Never a "good coverage" message.
8. **Intentionally non-CD horns.** If the goal's coverage mode is not a corridor or target for a plane (for
   example a directional-sculpt or narrowing brief without that plane's target), the plane is `not_applicable`.
   Never impose CD on a non-CD horn (AGENTS, knowledge README).

### R-LOBE (detached lobes)

- `outside_peak_{h,v}_db > -6.0` at an applicable bin -> `LOBE_DETACHED_H` or `_V`, status `observed`, with the
  bins and peak levels. The clip at -6 dB is a declared tie (ADR 11.1.5): -6 means none.
- Balloon side lobes: if the occurrence has a balloon grid and `lobe_out`/`islands` arrays are available through
  the response (not in `curve()` today; DI0 verifies), `islands > 0` with level above -6 dB -> `BALLOON_SIDE_LOBE`.
  Otherwise the rule is `skipped` with reason `no_balloon_arrays`.

### R-BASIS (method divergence)

- Where both bases exist: |legacy - main lobe| > 1.0 deg at an applicable bin -> `WIDTH_BASIS_DIVERGENCE`
  (status `observed`, kind `method_note`). Tells the user that older reports and J values computed on the legacy
  basis overstate width there. It is not a geometry deficiency and never drives an intervention.

### R-DI (directivity index)

- Only when the goal carries a DI slope target (`di_slope_target`) **and** a tolerance, or a DI roughness tolerance.
  Otherwise `not_applicable` (v9+ objectives are DI-level-blind by design: adjudication section 5).
- Slope: least-squares slope of `di_db` (label "archived DI, equal-weight") against log10(f) over applicable
  finite bins, >= 3 bins else `incomplete`. If `di_fullsphere_db` also exists, report it separately labelled
  "Explorer DI (area-weighted)"; never substitute one for the other.
- Roughness: population std of DI minus its linear log-f fit, exactly the v9 formula
  (`objective/scalar_v9.py::_di_roughness`, around lines 525-548). If the universal-scoring R3 exposure exists, call
  that function instead (single source). `_di_roughness` takes a metrics object and a score mask and returns **0.0
  when fewer than two samples exist** (a scoring convention). DI therefore checks for >= 3 finite in-band bins first
  and reports `incomplete` otherwise, so that 0.0 never appears as a measured roughness. If the helper cannot be
  called on stored arrays, Agent A re-expresses the same formula for arrays and adds an equality test against
  `_di_roughness` on a constructed metrics object.
- `di_source == "cuts_estimate"` -> caveat `DI_CUTS_ESTIMATE` and DI findings `incomplete` (AGENTS silent killer 3).
- Codes `DI_SLOPE_OFF_TARGET`, `DI_ROUGHNESS_OVER_TOL`.

### R-LOAD (throat loading)

- Needs `re_z_throat` and a threshold: historical `z_min` (when the brief's objective uses the `load` term) or the
  explicit `load_threshold`. Otherwise `not_applicable`.
- `metrics.loading.integrated_deficit(freqs, re_z, lo, hi, r_min)` -> deficit and coverage. Any supported bin
  below `r_min` -> `LOAD_DEFICIT` `observed` with the deficit integral, the share of band below and the worst bin.
- Onset: `metrics.loading.sustained_onset_bounded(...)` with the max gap derived from the grid
  (1.5 x median delta-log2 f, adjudication N5), recorded in the result. `LOAD_ONSET_LATE` exists **only** for an
  explicit goal with `load_onset_max`; no registered objective term prices onset, so historical goals never emit it.
- Re(z) is `Z_specific/(rho c)` with `exp(-i omega t)` fleet-wide (ADR 11.1.7); still compare `conv_key` and refuse
  across conventions.

### R-RIPPLE (impedance ripple)

- `metrics.loading.ripple_flags(freqs, re_z)` -> `REZ_RIPPLE` `observed` (symptom). Mechanism candidates must
  include termination reflection **as a hypothesis only**, with the note "a reflection proxy is not localisation or
  proof" (spec section 3.D).
- Clarified 2026-12-24 (01 section 4.3 applied, the rule itself is unchanged): `ripple_flags` can flag a sample only if
  its nearer neighbour is within 0.1 octave; it now returns those samples as `testable_hz`. `not_observed` names their
  span in `band_hz` and their number in `measure.n_checked`. With none of them in the band the finding is `unsupported`,
  `missing: ["grid_too_coarse_for_ripple"]`, with the closest spacing in `measure.point_gap_oct`. Before this date such
  a sweep was reported `not_observed` over the whole goal band, although nothing in it could have shown a ripple.

### R-SIZE (size is a trade-off, not a defect)

- If the size block reports utilisation > 1.0 against the goal's envelope: `SIZE_OVER_ENVELOPE`, kind `tradeoff`.
  Never a refusal, never a geometry recommendation by itself (SIZE_POLICY.md). Report "mirrored solve-domain
  extents, not product fit" (ADR 10.2.4).

### Caveats (attached to the report, not findings)

| Code | Trigger | Text intent |
|---|---|---|
| `FIDELITY_SCREEN_ONLY` | tier `screen` | coarser solve; HF findings need a verify-fidelity repeat |
| `SPARSE_GRID` | < 6 in-band bins | conclusions are coarse |
| `LEGACY_WIDTH_ONLY` | no main-lobe array | width may include detached lobes |
| `FINITE_RADIUS` | always | finite-radius pressure at X m; not far-field validated |
| `SOURCE_MODE_LIMIT` | finding band reaches >= 0.9 x f_c | above the (0,1) radial cut-on of the ideal axisymmetric source the excitation, not the horn, may dominate (KH-044); f_c = 3.8317 c / (2 pi a) with a the source radius; 11 620.7 Hz for a = 18 mm |
| `SOURCE_RADIUS_UNKNOWN` | band_hi > 10 kHz and no recorded source radius | same caution, radius unknown |
| `DI_CUTS_ESTIMATE` | di_source is cuts_estimate | DI is an estimate from cuts |
| `PHYSICAL_ID_CONFLICT` | row flagged | same physical id, different curves: solver versions differ |
| `FOLDED_MIRROR` | resolved_from set | this is a copy of another solve |
| `NO_RESPONSE` | `has_response` false | only stored scalars |

### Report status

- `refused`: invalid input only (never for missing data).
- `insufficient_evidence`: goal unresolved, or no rule could run.
- `findings_present`: at least one `observed` or `conflict` finding (method notes and trade-offs do not count).
- `no_supported_findings`: rules ran, nothing observed. The GUI must show `checks_run / checks_possible` and
  the skipped rules beside this status.

## 2. Mechanism table (`mechanisms.py`, `di-rules-v1`)

Candidate links below are **to be verified by Agent A**: open each claim or card, confirm the scope fields, then
keep or drop the link. A link that does not survive verification is removed, not softened. Every hypothesis list
also carries `MECH_UNKNOWN`; HF findings on a screen-tier horn also carry `MECH_NUMERICAL_DISCRETIZATION`.

| Mechanism id | Physical idea (one line) | Typical symptoms | Families where it plausibly applies | Geometry roles | Candidate supporting evidence | Candidate contrary or limiting evidence |
|---|---|---|---|---|---|---|
| `MECH_WALL_ANGLE_PLANE` | the wall angle in a plane sets the nominal coverage once the horn controls the pattern | `COV_*_NARROW` or `_WIDE` interior or band_top, whole_band | OSSE, R-OSSE, biradial, FREEFORM grid, CD backbone | `wall_angle_h`, `wall_angle_v`, `wall_angle_diag` | family cards osse_ath, biradial; KH-006 | KH-009 (cross-plane coupling) |
| `MECH_MOUTH_APERTURE` | mouth dimension against wavelength sets where pattern control begins in that plane | `COV_*_WIDE` band_bottom; `COV_*_NARROW` interior just above onset | biradial; OSSE/R-OSSE with care | `mouth_width`, `mouth_height`, `depth`, `wall_angle_*` | biradial card | **KH-001 (Keele is a scoped Bi-Radial heuristic, not a universal limit)**, KH-015 (size is soft) |
| `MECH_THROAT_ENTRY` | entry angle and throat rounding govern HF pattern and the throat-to-flare transition | `COV_*_NARROW` band_top; interior waist | OSSE, R-OSSE, ATH, FREEFORM | `throat_entry_angle`, `throat_radius`, `flare_shape` | osse_ath card; FAMILY_LAWS section 4 (OSSE throat-coupling locks) | KH-028 (flat-cap entry artefact) |
| `MECH_TERMINATION` | mouth termination, rollback and lip curvature control mouth diffraction | `LOBE_DETACHED_*`, `REZ_RIPPLE`, interior waist | OSSE rollback, R-OSSE, ATH, rolled, rim beak | `termination_rollback`, `lip_radius`, `beak_projection` | osse_ath, experimental_morphs cards; KH-032, KH-036 | **termination overlay negative control** (`docs/evidence/termination_overlay_2026-11-20/README.md`): edits there changed the outer shell and source patch, Gate B held |
| `MECH_WAIST_POSITION` | position of a throat waist along the axis dominates its effect at fixed depth | `COV_H_*` band_top, HF | directional throat V4/V5, directional sculpt | `waist_position` | KH-042, KH-024 | KH-043 (V-for-H trade) |
| `MECH_WAIST_WIDTH` | realised waist width sets HF H width | `COV_H_WIDE` or `_NARROW` band_top | directional throat, pinch hosts | `waist_depth_h`, `waist_depth_v` | KH-024, KH-009 | KH-016 (widening has a loading trade) |
| `MECH_DOWNSTREAM_V_DOSE` | downstream V timing trades V for H | `COV_V_*` band_top, `COV_H_*` coupled | directional throat V5 | `v_timing`, `waist_depth_v` | KH-043, KH-026, KH-029 | KH-027 |
| `MECH_CROSS_PLANE_EVENT` | modal or cross-plane events create narrow-band width excursions | single-octave interior episodes 9-12 kHz | directional throat, deep H waists | `waist_depth_h`, `section_shape` | KH-025, KH-026 | - |
| `MECH_SOURCE_MODAL_LIMIT` | above the (0,1) cut-on the ideal axisymmetric source dominates the HF field | any finding >= 0.9 f_c | all with an axisymmetric uniform cap | none (setup, not geometry) | KH-044, KH-018, KH-017 | - |
| `MECH_FLARE_LOADING` | early flare rate and mouth area set the throat-loading onset; a pinch trades 1-2 kHz loading for a 2-4 kHz tilt | `LOAD_DEFICIT`, `LOAD_ONSET_LATE` | all horns with stored Re(z) | `flare_shape`, `throat_radius`, `depth`, `waist_depth_*` | KH-031, KH-016 | KH-031's own scope (pinch hosts only) |
| `MECH_MOUNTING` | freestanding versus baffled mounting changes edge diffraction and LF pattern | `COV_*_WIDE` band_bottom, `LOBE_DETACHED_*` | all | none (setup) | KH-039 (infinite-baffle cap defect), KH-013 | - |
| `MECH_NUMERICAL_DISCRETIZATION` | mesh element size limits HF accuracy at screen fidelity | any HF finding, screen tier | all | none (verify first) | KH-014 (declarative EPW) | verify-tier agreement in fidelity pairs |
| `MECH_UNKNOWN` | none of the above has applicable evidence | any | all | none | - | - |

Rules for hypotheses:

- A mechanism appears only if its typical symptom matches the finding code and position.
- `applicability` is computed per evidence item (section 3) and the hypothesis takes the best item's value.
- A mechanism with no surviving evidence item is shown only if it is `MECH_NUMERICAL_DISCRETIZATION`,
  `MECH_SOURCE_MODAL_LIMIT` (when the caveat fired) or `MECH_UNKNOWN`. Everything else is omitted (abstain).
- Never rank hypotheses by likelihood. Order: applies, then unknown, then does_not_apply (collapsed). Inside a
  group, by number of reviewed supporting items, then id.

## 3. Evidence retrieval and applicability (Agent A)

Retrieval is a **union**, never an exclusive router (the structured layer lost the blind benchmark: recall@5
7/51 versus 27/51 for whole-file lexical search):

1. **Exact ids** from the mechanism table, read with `research.literature.load_claims(root)` (version = sha256 of
   the claim file bytes, locator = path plus line of the proposition).
2. **Research packet** from `research.literature.query(text, root=..., family=..., metric=...)` with a fixed
   template per finding code, for example `"horn {family} {plane} beamwidth too narrow {band_lo}-{band_hi} Hz"`.
   Keep its claims, sources, passages, `contrary`, applicability tri-state and `readiness`. Cache by
   `(text, family, metric, index digest)`.
3. **Lexical passages**: the packet's passage hits (BM25). Keep at most 5, each with locator and excerpt <= 240 chars.
4. **Negative experiments** from Agent B's precedent set: items with direction `away_from_target` or
   `inconclusive` become `experiment` evidence with stance `contradicts` or `context`.
5. **Family card and law anchors**: a static map family -> card path and FAMILY_LAWS section.

Applicability of one item (tri-state):

- `does_not_apply` if the item's declared scope names a family, mounting or source different from the horn's
  and does not include it.
- `applies` only if family (or typology), mounting and source scope all match and the item's band overlaps the
  finding band by at least half of the finding band's octave span.
- `unknown` otherwise (missing scope fields count as unknown). Never upgrade unknown to applies.
- `review` is copied from the claim (`status: unreviewed` stays unreviewed).
- No confidence percentage anywhere. Full-text availability is never inferred from citation metadata.

Benchmark before any reliability claim: the parent writes 20 fresh cases from the DI0 pilot findings into
`scratch/di_retrieval_blind_<date>/cases.yaml` (required ids, forbidden ids) **before** Agent A's retrieval code
exists, and does not show them to Agent A. After DI1, run once. Predeclared floor: required-id recall@5 >= 0.80
and zero forbidden-id leaks. Below the floor, the GUI labels evidence "advisory: retrieval not validated" and the
result is reported as is (the burned 38-case set stays a regression set only).

## 4. Operators, knob roles and geometric authority (Agent B)

**Operator** = a registered, versioned way to change one existing horn. Initial catalog (`op-v1`):

| Operator kind | Id pattern | Route in DI3 | Route in DI4/DI5 | Source of truth |
|---|---|---|---|---|
| Single registered knob | `knob:<param>` | plan only | `changed_child_run` if the family adapter rebuilds exactly | run `config.yaml` bounds + `design.params` catalog |
| Record-space edit (U3 freedoms) | `edit:vertical_timing`, `edit:termination_split`, `edit:section_steering`, `edit:diagonal_pull`, `edit:vertical_beak` | plan only, labelled preview-only | `changed_child_preview_only` (never solved through a generic shell; termination overlay negative control) | `geometry/edits.py` |
| Cross-family seed | `xfam:<target_family>` | plan only | preview via `geometry.translate.match_descriptors`, residual shown | `geometry/translate.py` |
| Two-parent hybrid | `s8:<parent_a>+<parent_b>` | plan only, emits an S8 spec JSON | offline `tools/analysis/hypothesis_cards.py` | S8 six roles |

Knob roles (vocabulary `di-knob-roles-v1`): `throat_entry_angle, throat_radius, wall_angle_h, wall_angle_v,
wall_angle_diag, depth, mouth_width, mouth_height, flare_shape, termination_rollback, lip_radius,
waist_position, waist_depth_h, waist_depth_v, v_timing, beak_projection, section_shape, source_cap, scale,
unknown`.

Role table procedure: for each generator or family with archived rows, list its searched knobs from the run
configs and the catalog. Assign a role only when the catalog `label` or `summary`, or the generator module
docstring, states it. Otherwise `unknown`. Never infer a role from the knob name alone. The table is
`operators.KNOB_ROLES[(family_or_generator, knob)]`, reviewed by the parent against the family card. A knob with
role `unknown` can appear only in the "other knobs with geometric authority" list, never as the fix for a mechanism.

Geometric authority at the parent point (not acoustic sensitivity):

- `geometry.sensitivity.jacobian(space, cfg, x0)` with `x0` the parent's unit coordinates in its own run's box.
- Column RMS in mm per full knob range: `< INACTIVE_MM (0.05)` -> `inactive` (omit and say why); `< WEAK_MM (1.0)`
  -> `weak`; else `active`. If the record refuses (`RecordRefusal`): `refused` with the reason code.
- `geometry.sensitivity.feasible_steps(space, cfg, x0)` gives the largest legal unit step per direction. Size is
  soft for new campaigns: the envelope check in that function is a legacy hard box; report its result as a
  note, and use the size5 policy (DI5 runs `campaign_size_policy`) for admission.

Dose rule (default, owner-revisable): target a realised RMS wall displacement of 3 mm. Unit step
`s = 3 / rms_mm_per_unit`, clipped to `[0.02, min(feasible step, 0.25)]`, converted to knob units, rounded to 4
significant figures. Rationale: at 6-8 elements per wavelength an 8 kHz element is about 5-7 mm; changes well below
1 mm mostly re-tessellate, while 3 mm is a local, acoustically non-trivial step. Doses are `-s, +s` (two-sided,
because no intervention sign is universal). Use a one-sided ladder `+s, +2s` only when at least two P1 or P2
precedents in the same family agree on the sign and none contradicts.

## 5. Precedent grades and relationships (Agent B)

| Grade | Relationship | Definition | Causal reading allowed |
|---|---|---|---|
| **P1** | `controlled_arm` | from a reviewed experiment manifest with a matched control: same source, mounting, mesh policy, grid, brief; the manifest names the arm roles | yes, for that host and setup only |
| **P2** | `quasi_controlled_pair` | two complete observations from the **same run tier**, same brief sha, grid id and `conv_key`; in the run's own unit coordinates the dominant knob moved >= 0.02 and every other knob <= 0.1 x that step | direction only, labelled observational |
| **P3** | `observational_neighbor` | same family, same `conv_key` and grid, shared-descriptor distance small (B reports the distance; no fixed cut) | no; context only |
| **P4** | `cross_family_analogy` | different family, shared descriptors close, translation residual reported | no; analogy only |

Not precedents for interventions: `same_physical_response` (a mirror), `response_variant` (solver change),
`fidelity_pair` (same geometry, different fidelity; these feed the numerical-noise view), `search_descendant`,
`warm_start_descendant`, `study_member` (multi-knob, history only). Consecutive optimiser samples are never causal.

Outcome direction for a pair, on the finding's plane and band (provisional resolution floors, recorded with each
result): widths 1.0 deg, DI 0.25 dB, loading deficit 0.02. `toward_target` if the mean distance to the corridor
shrinks by more than the floor and no bin gets worse by more than the floor; `away_from_target` if the reverse;
`mixed` if both happen; `inconclusive` if the change is below the floor.

Seed sources for P1 manifests (read the artifacts, never prose alone): directional campaign ledger
(`python -m tools.analysis.dt_campaign_ledger` outputs in `docs/evidence/directional_campaign_2026-11-30/`), the
HF16K WP3 seven-arm night (KH-042/043 and the HF16K handoff results table), the termination overlay controls
(negative), CD backbone neutral controls, the ATH native-transfer negative example, and favourite-horn paired
studies. Each manifest needs explicit control identity; if a manifest lacks it, the pairs are P2 at best.

## 6. Investigation ranking and experiment design (Agent A)

Investigation types, in the order they are considered:

1. `verify_first`: the horn is screen tier and any `observed` finding lies in the top third of the band in octaves,
   or `MECH_NUMERICAL_DISCRETIZATION` is the only hypothesis with evidence. Action: the existing Verify flow.
2. `collect_data`: a finding is `incomplete` or `unsupported` because of missing arrays, sparse grid or censoring.
   Action text names exactly what is missing (for example "full-sphere balloon at verify fidelity").
   Clarified 2026-12-24: `grid_too_coarse_for_ripple` stays on its finding and creates no item here. It is true of every
   search grid, and a finer sweep of 32 horns moved their throat load by 0.9 dB at most
   ([evidence](../../research/THROAT_RESONANCE_2026-12-24.md)).
3. `registered_knob`, `record_edit_preview`, `cross_family_seed`, `two_parent_hybrid`: only for `observed` findings
   whose hypotheses include a mechanism with `applies` or `unknown` evidence and a geometry role that some operator
   with authority `active` or `conditional` carries.
4. `no_supported_action`: nothing qualifies. Say why in one sentence.

Ranking key for geometry investigations (lexicographic, shown to the user, no scalar):

1. Evidence: best supporting item `applies+reviewed` (3) > `applies+unreviewed` (2) > `unknown` (1).
2. Best precedent grade: P1 > P2 > P3 > P4 > none.
3. Authority: active > conditional > weak.
4. Route: `changed_child_run` > `exact_parent_refine` > `changed_child_preview_only` > `s8_hybrid_card`.
5. Fewer contrary items first.
6. Lower cost class.

Show at most 3 geometry investigations, plus any `verify_first` and `collect_data` items.

Experiment plan defaults (`plan.py`):

- Arms: `baseline_stored` (no solve), `same_route_control` (solve only when the evaluation route differs from the
  stored one, for example a new mesh policy), two treatment doses, optional `remesh_noise` at 0.05 x s when there is
  no mesh-calibration evidence for the family (for example `runs/dt_A4_calib_2026-11-30/README.md` style
  EPW evidence). At most 5 solved arms per plan in DI3-DI5.
- Held constant: source, mounting, mesh policy, frequency grid, brief, objective version, observation distance,
  solver SHA. Any arm that changes the source patch or a non-target shell region is a confound and is labelled.
- Primary measurement: the finding's metric, plane and band. Adverse metrics (always listed): the other plane in
  the same band, both planes one octave below, `LOAD_DEFICIT` in the lowest octave if Re(z) exists, detached lobes.
- Acceptance margin: `max(2 x noise_floor, resolution floor of section 5)`; `noise_floor` from calibration
  evidence or the remesh arm; unknown until measured, and the plan says so.
- Fidelity: screen for all arms; verify only control and the best arm, as a separate approval.
- Budget: number of solves and, when timing records exist, the median screen solve time of that family from
  `run.json`/`search.ndjson` times the arms; otherwise `unknown`.
- Pre-registration: hypothesis, predicted direction or `unknown_sign`, falsifier, stopping rule ("stop after the
  arms in this plan; no adaptive additions without a new plan digest").

## 7. Census and ML gates (Agent B, DI2 census; DI6 conditional)

Census funnel (report every level with counts, per family, and the exclusion reasons):

| Level | Definition |
|---|---|
| L0 | raw occurrences in the pinned generation |
| L1 | representative physical responses (one per `physical_solve_id` + identical curves; conflicts counted apart) |
| L2 | L1 with usable curves and `feature_status == ok` |
| L3 | L2 partitioned by comparability cohort: `conv_key` x grid id (and objective version only when labels are J) |
| L4 | candidate pairs by relationship type (P1, P2, P3, fidelity pairs) |
| L5 | L4 pairs passing all compatibility checks |
| L6 | independent parent groups (unique parent response; pairs sharing a parent or a run count once per group) |

Breakdowns: family x operator role x source motion x distance x tier. Also report how often the case-based advisor
abstains on the pilot set.

Predeclared planning thresholds for DI6 (owner-revisable; a pass only allows an attempt, it proves nothing):

- Forward model (geometry descriptors + setup -> per-band widths) may be attempted in a cohort with >= 300 L2
  responses from >= 10 independent runs and >= 2 campaigns.
- Delta model for one operator role may be attempted with >= 20 independent L6 parent groups of P1 or P2 pairs.
- Below both: publish the census as the result and keep the deterministic case-based advisor (spec section 7.1).

DI6 protocol if attempted: grouped splits by run and lineage, physical-response duplicates kept together,
whole-family holdout for any transfer claim; frozen data, feature, model and split manifests before evaluation;
baselines no-change, nearest precedent and family mean; models CPU kNN, ridge, gradient-boosted trees, GP; per-band
MAE, sign accuracy, interval coverage and width, false-actionable-advice rate, worst-group error, abstention rate.
Thresholds come from the measured numerical noise and the resolution floors, written down before the held-out set
is opened. Model output stays advisory and is withheld outside the validated domain.

## 8. Pilot horns and gold fixtures

Pilot set (12-20 real archived horns, chosen in DI0 step 0.7 from the pinned generation; never invented ids).
Record each choice as `{category, key, query_used, why}` in `pilot_set.json`; a category with no instance is
recorded as `not_found` with the query used.

| # | Category | Known starting points (verify they are in the generation) |
|---|---|---|
| 1 | Owner favourite, CD v11, verify tier | FAV-001 Crowe-X `4140768780f0`, `runs/20261120T185832Z-verify-e5de4a` |
| 2 | Native OSSE, termination-overlay host | `e85cdd7c61f6` (`runs/20261120T185416Z-verify-9d392f`) |
| 3 | Fold-warm OSSE (known geometry mismatch) | `68001408e339` (`runs/20261120T185520Z-verify-fec2a6`) |
| 4 | Legacy-only OSSE screen, 18 freqs, no lineage | `ec561c920d47`, `622f8752ace7`, `86144f4da13c` (spec section 1) |
| 5 | Directional throat parent and its WP3 arms (positive and negative) | p60 control and KH-042/043 arms from the HF16K handoff tables |
| 6 | Intentionally non-CD (directional sculpt or coverage-only narrowing brief) | query `family=DIRECTIONAL_SCULPT` or a v1/v3 brief run |
| 7 | Screen/verify same design hash | any of the 94 collision runs (ADR) |
| 8 | 2 m cohort R-OSSE | query `family=R-OSSE&distance=2` (exact family code from `/meta`) |
| 9 | 2 m cohort ICW | as above |
| 10 | Bayesian study horn | `method=bo_study:*` |
| 11 | Unsupported host (CAD multicell or ported) | expect `RecordRefusal` `cad_body` or `has_ports` |
| 12 | Detached lobe present | `no_multilobe=false` plus `max_outside_db` above -6 |
| 13 | Censored main lobe dominating | rows with many censored bins |
| 14 | Loading not reached in band | `loading_onset` status `not_reached` |
| 15 | ATH reference horn | `family=ath_reference` |
| 16 | Explorer-launchpad descendant | any run whose `config_path` is under `examples/explorer/`; else `not_found` |

Gold synthetic fixtures (unit tests; built with tmp runs like `tests/test_explorer.py::repo`):

| Fixture | Expected |
|---|---|
| CD horn, V too narrow in two adjacent bins 6.3-8 kHz | one `COV_V_NARROW` `observed`, position `band_top` or `interior` per bins |
| same but one bin only | `incomplete` with `isolated_bins` |
| censored lower bound inside corridor | `indeterminate` bins; no `observed` |
| censored lower bound above corridor max | `COV_*_WIDE` `observed` |
| non-CD goal (no V target) | V `not_applicable`; report never says healthy |
| sparse grid with 0.6-octave internal gap, policy 0.5 | coverage `unsupported`, numbers reported |
| goal 2 m, horn 10 m (selection with `distance` filter) | refusal to compare loading across `conv_key`; coverage allowed with `FINITE_RADIUS` |
| legacy-only row | `LEGACY_WIDTH_ONLY` caveat, legacy basis used |
| no `re_z` | `R-LOAD` skipped `no_re_z` |
| `outside_peak = -6.0` exactly | no lobe finding (declared tie) |
| `outside_peak = -4.0` in band | `LOBE_DETACHED_*` `observed` |
| DI cuts estimate | DI `incomplete`, caveat present |
| goal unresolved (config missing) | report `insufficient_evidence` |
| folded mirror key | resolves to representative, `FOLDED_MIRROR` caveat |
