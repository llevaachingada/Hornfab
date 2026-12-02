# Lane B API handoff — crossover study v2 metrics (2026-12-01 correction)

Owner: Lane B (`hornlab_search/system/crossover_study.py`, `tests/system/test_crossover_metrics.py`).
The frozen interface (interface freeze 2026-11-30 §C) is unchanged: `CrossoverStudyV1` still has the
same fields and `schema` is still `system.crossover_study_v1`. What moved is the **interpretation** of
the numbers, versioned as `metrics_schema = "crossover_metrics_v2"` and written as a NEW revision file
beside the historic one. No historic report was edited or overwritten.

A GUI must read these keys by name; none of them is re-spelled. If a key is absent from a report, that
report is a **v1** report (`metrics_schema` absent) and the v1 meaning applies.

## 1. Files and identity

| file | meaning |
|---|---|
| `crossover_study_v2_<candidate_id>.json` | v2 report (authoritative, this lane) |
| `crossover_study_v2_<candidate_id>.md` | deterministic v2 markdown, header names the file it supersedes |
| `crossover_study_<candidate_id>.json/.md` | the **historic v1** report; left byte-identical |

Top-level: `schema` (`system.crossover_study_v1`, frozen container), `metrics_schema`
(`crossover_metrics_v2`), `study_revision` (`v2`), `candidate_id`, `plan_id`, `calibration_id`,
`frequencies_hz` (Hz, stored samples only), `observation_labels`, `points[]`, `ranking`, `validity`.
`validity.supersedes` = `{superseded_file, superseded_markdown, historic_file_present,
historic_file_rewritten:false, metrics_schema_from, metrics_schema_to, study_revision, reason}`.

Both v1 and v2 file names match the existing GUI glob `system/crossover_study_*/crossover_study_*.json`;
**distinguish them by `metrics_schema`**, never by the file name.

## 2. Primary vs diagnostic (the one rule to render)

* **PRIMARY = raw.** `metrics.xo_ripple_raw_db` (this point's own `fc/2..2fc` window) and
  `metrics.common_band_ripple_raw_db` (the study's fixed comparison band). Admission, "best point",
  "winner" and every headline number use these.
* **DIAGNOSTIC = masked.** `metrics.xo_ripple_db` (legacy v1 name, same value as
  `metrics.xo_ripple_masked_db`) excludes the bracketed stored-null samples. It is a diagnostic, is
  never an admission criterion, and must never be shown alone. `metrics.xo_ripple.mask_reason`,
  `.masked_hz` and `.kept_hz` say exactly what was removed.
* `metrics.xo_ripple_primary` is the literal string `"raw"`.

Units: dB (relative to the on-axis band maximum of the same point, never absolute SPL); dB/oct for
slopes; Hz for frequencies; ms for delays; `oct` for gaps/offsets; fraction `0..1` for coverage;
degrees for angles; `null` means explicitly undetermined (never zero).

## 3. Point object — the fields a GUI may render

`fc_hz`, `order` (`LR2|LR4|LR8`), `polarity_woofer` (`+1.0|-1.0`), `gain_db_horn`, `relative_delay_ms`,
`point_id` (`xo800|LR4|neg|g-18.00|d+0.000`), `axis_status`, `curves_db_rel`, `metrics`.

`axis_status` vocabulary: `crossover_physics` = `PASS` | `FAIL: vertical/oblique null` | `SCREEN_ONLY`;
`sum_ripple` = `PASS` | `SCREEN` | `REFUSED` (REFUSED when `metrics.admissibility.status == "REFUSED"`,
i.e. the grid cannot carry a ripple statement even if the number looks small).

20-line example (real `case-dedea434`, `xo800|LR4|pos|g-16.00|d+0.000`, abridged to the load-bearing
keys; `…` marks an elided sibling key of an object that is shown in §4):

```json
{"point_id": "xo800|LR4|pos|g-16.00|d+0.000", "fc_hz": 800.0, "order": "LR4", "polarity_woofer": 1.0,
 "gain_db_horn": -16.0, "relative_delay_ms": 0.0,
 "axis_status": {"crossover_physics": "SCREEN_ONLY", "sum_ripple": "REFUSED"},
 "metrics": {"metrics_schema": "crossover_metrics_v2", "xo_band_hz": [565.685424949238, 1131.370849898476],
  "comparison_band_hz": [700.0, 1400.0],
  "xo_ripple_raw_db": 0.7323244054109637, "xo_ripple_db": 0.7323244054109637,
  "xo_ripple_masked_db": 0.7323244054109637, "xo_ripple_primary": "raw", "xo_ripple_null_masked": false,
  "common_band_ripple_raw_db": 6.448818626998925, "common_band_ripple_masked_db": 6.448818626998925,
  "admissibility": {"status": "REFUSED", "tokens": ["XO_WINDOW_OUTSIDE_BAND", "XO_WINDOW_TOO_SPARSE",
    "XO_WINDOW_SKIRT_UNRESOLVED", "XO_WINDOW_NO_SAMPLE_NEAR_FC", "XO_WINDOW_GAP_UNRESOLVED",
    "COMMON_BAND_GAP_UNRESOLVED", "NULL_DETECTOR_SPARSE_IN_WINDOW"], "primary_metric": "xo_ripple.raw_db",
   "masked_is_not_an_admission_criterion": true, "…": "xo_window/common_band/thresholds/claim/…"},
  "directivity_step_abs_db": null, "seat_variation_db": 8.39305415685214,
  "eq_max_boost_db": 1.340026761373931, "eq_max_boost_feasible_db": 1.340026761373931,
  "…": "xo_ripple, common_band_ripple, branch_slopes, acoustic_slopes, directivity, seat_variation,
        coverage_and_cancellation, eq_demand, null_flag, nulls, alignment, headroom_excursion"}}
```

`metrics.xo_ripple` / `metrics.common_band_ripple` (identical shape):
`band_hz`, `meaning`, `raw_db`, `masked_db`, `delta_db`, `n_samples`, `n_kept`, `samples_hz[]`,
`kept_hz[]`, `masked_hz[]`, `mask_reason`, `coverage_fraction`, `max_gap_oct`, `n_below_fc`,
`n_above_fc`, `nearest_sample_oct`, `status` (`OK|UNAVAILABLE`), `primary` (`"raw"`), `masked_role`
(`"diagnostic"`).

## 4. The metric blocks, field by field

`admissibility` — can this point carry a strong claim? `status` (`ADMISSIBLE|REFUSED`), `tokens[]`,
`strong_claim_refused` (bool), `claim` (string or null), `primary_metric`, `thresholds{...}`,
`xo_window{band_hz, n_samples, n_below_fc, n_above_fc, nearest_sample_oct, max_gap_oct,
coverage_fraction, samples_hz[], minimum_samples, minimum_side_samples, near_fc_oct, max_gap_limit_oct,
coverage_definition}`, `common_band{…same…}`, `fc_hz`.

`branch_slopes` — **SIMULATED filtered-branch acoustic slopes** (never a measurement):
`horn_highpass`, `woofer_lowpass`, `sum_tilt_highpass`, `sum_tilt_lowpass` each
`{status: MEASURED|UNAVAILABLE, window_hz, n_samples, slope_db_oct, reason, detail, label:"SIMULATED"}`;
`horn_highpass_db_oct`, `woofer_lowpass_db_oct`, `sum_tilt_highpass_db_oct`, `sum_tilt_lowpass_db_oct`,
`status`, `label:"SIMULATED"`, `is_measurement:false`. A `reason` is one of `SLOPE_WINDOW_EDGE`,
`SLOPE_WINDOW_NULL`, `SLOPE_WINDOW_SPARSE`.

`acoustic_slopes` — legacy **total-response tilt** (v1 numbers, relabelled): same four keys as v1
(`highpass`, `lowpass`, `highpass_db_oct`, `lowpass_db_oct`, `status`, `method`) plus
`meaning:"TOTAL_RESPONSE_TILT"`, `label:"SUM_TILT"`, `superseded_by:"branch_slopes"`. Do not render
`highpass_db_oct` as an acoustic HP slope.

`directivity` — `status` (`MEASURED|UNAVAILABLE`), `method` (`D(theta,f) = 20 log10(|P(theta,f)| /
|P(reference,f)|)`), `reference_label`, `low_window_hz`, `high_window_hz`,
`normalized_transition_db` and `transition_abs_db` (**the v2 directivity step**),
`pooled_low_mean_db`, `pooled_high_mean_db`, `per_direction{label:{low_mean_db,high_mean_db,step_db}}`,
`on_axis_null{detected,threshold_db,frequencies_hz[]}`, `reason` (`DIRECTIVITY_NO_OFF_AXIS_WINDOW` |
`DIRECTIVITY_ON_AXIS_NULL` | `SLOPE_WINDOW_SPARSE`), `detail`, `meaning`.
`metrics.directivity_step_abs_db` = `transition_abs_db` (the Pareto axis).
`metrics.directivity_step_db` + `metrics.directivity_step_legacy_abs_db` +
`metrics.directivity_step_legacy{value_db, meaning:"LEGACY_RAW_DIRECTIONAL_LEVEL_STEP",
superseded_by, why_superseded}` are the **legacy raw-level step**, kept but marked superseded; its
meaning was NOT silently changed.

`seat_variation` — per-frequency spread across the actual probes:
`status`, `worst_db`, `p50_db`, `p90_db`, `p95_db`, `worst_freq_hz`, `worst_angle_deg{low_direction,
high_direction}`, `n_samples`, `directions[]`, `coverage_loss_db`, `worst_coverage_loss_db`, `note`.
`metrics.seat_variation_db` = `worst_db` (the Pareto axis). `coverage_and_cancellation` =
`{coverage_loss{per_direction_db, per_direction_mean_db, worst_db, statistic:"median …",
mean_is_contaminated_by_local_dips:true, meaning, incoherent_reference},
coherent_cancel_worst_db, coherent_cancel_p90_db, incoherent_reference, separation_note, window[]}`.
Coverage loss is the **median** normalized angular level; coherent cancellation is the deficit against
the incoherent channel-power sum (`vertical_cancel_*`). They are separate and must be rendered as such.

`eq_demand` — `status`, `band_hz`, `smoothing_octaves` (1/3), `uncapped_max_boost_db`,
`uncapped_max_cut_db`, `cap_db` (`DspRanges.peq_max_boost_db`), `feasible_max_boost_db` (the capped
one), `residual_after_cap_db` (>= 0), `clipped` (bool), `clipped_frequencies_hz[]`, `method`.
`metrics.eq_max_boost_db` and `eq_max_boost_uncapped_db` are the **uncapped demand** (Pareto axis);
`eq_max_boost_feasible_db` is what the PEQ cap can do; `residual_after_cap_db` exposes the clip.

`null_flag` — the audited detector. `status` (`PASS` | `FAIL: vertical/oblique null` |
`SCREEN_ONLY`), `axis:"crossover_physics"`, `band_hz`, `n_samples`, `threshold_db` (6), `smoothness_db`
(3), `sign_convention` (**positive dB = dip below that direction's own crossover-band mean; worst =
max(dip)**), `reference`, `dips_db{label: positive float}` (mirrored at `dips{}` for v1 readers),
`worst_direction` (the DEEPEST), `worst_dip_db`, `worst_drop_db` (same number, v1 key), `worst_freq_hz`,
`on_axis_ripple_db`, `sparse` (bool), `token` (`NULL_DETECTOR_SPARSE_IN_WINDOW` when sparse),
`proves_absence` (bool; **false** when sparse and **false** on a FAIL), `minimum_samples`, `detail`.
Never render "no null" from `provenance` alone: `proves_absence` is the field.

`alignment` — `crossover_type`, `gain_db_horn`, `gain_db_woofer` (always 0.0), `relative_delay_ms`
(positive = horn delayed), `polarity_woofer`, `delay_phase_deg_per_ms_at_fc`,
`analytic_phase_alignment{status, freq_hz, relative_delay_ms, phase_deg_per_ms, source}` (a seed, not
an optimum).

`nulls[]` — the bracketed stored per-channel nulls: `channel`, `freq_hz`, `bracket_hz[2]`,
`depth_below_band_median_db`, `local_dip_db`, `resolved:false`, `note`.

`headroom_excursion` — `{status:"UNAVAILABLE", token:"HEADROOM_EXCURSION_UNAVAILABLE", reason}`.

`curves_db_rel{label: [float]}` — the combined response per observation direction, dB relative to that
point's on-axis band maximum, on `frequencies_hz` (stored samples only; no interpolation).

## 5. Ranking block — 20-line example

```json
{"metrics_schema": "crossover_metrics_v2",
 "axes": ["xo_ripple_db", "vertical_cancel_p90_db", "seat_variation_db", "eq_max_boost_db",
          "directivity_step_abs_db"],
 "axes_omitted": {}, "axes_missing_counts": {"xo_ripple_db": 186, "vertical_cancel_p90_db": 0,
   "seat_variation_db": 0, "eq_max_boost_db": 0, "directivity_step_abs_db": 558},
 "missing_objective_policy": "a missing required objective marks that POINT incomplete; the axis is dropped only when no point can supply it",
 "completeness": {"assessable_axes": ["…"], "complete_rows": 744, "incomplete_count": 186,
   "incomplete_rows": [{"row_id": "xo700|LR4|pos|g-30.00|d-0.500", "missing_axes": ["xo_ripple_db"]}]},
 "feasible_rows": ["xo800|LR4|pos|g-16.00|d+0.000", "…"], "admissible_rows": [],
 "admissible_winner": null, "best_point": null,
 "best_status": "no point meets the raw-ripple admission cap on a resolved grid; the min-raw-ripple row is still reported in gain_edge",
 "winner": null, "winner_is": "crossover alignment only - never a speaker ranking",
 "winner_status": "no admissible point: no scanned point is both feasible and complete with a raw common-band ripple <= 1 dB on an interior grid (most common refusals: XO_WINDOW_OUTSIDE_BAND x186)",
 "pareto_frontier": ["…"], "pareto_basis": "Pareto over feasible, complete points on the assessable axes only",
 "top_k": ["…"], "top_k_policy": "deliberate-diversity shortlist of at most 5 feasible rows: greedy farthest-point over normalised (fc, order, polarity, gain, delay); a shortlist for inspection, never a ranking",
 "constraints": {"xo_ripple_db_max": 1.0, "xo_ripple_metric": "common_band_ripple_raw_db (RAW; …)",
   "comparison_band_hz": [700.0, 1400.0], "require_crossover_physics": "not FAIL: vertical/oblique null",
   "require_metrics_admissible": "…", "require_interior_gain": "…", "require_interior_delay": "…"},
 "gain_edge": {"metric": "xo_ripple_raw_db", "pinned": false, "token": null, "at_declared_range_edge": false,
   "min_ripple_point_id": "…", "min_ripple_db": 0.7323244054109637, "min_ripple_masked_db": 0.7323244054109637,
   "min_ripple_gain_db_horn": -16.0, "gain_range_db": [-30.0, 0.0], "…": "channel_level_offset_at_that_fc_db/balance_gain_at_that_fc_db/ripple_optimal_gain_at_that_fc_db/why"},
 "delay_edge": {"metric": "xo_ripple_raw_db", "pinned": false, "token": null, "at_scanned_grid_edge": false,
   "at_declared_range_edge": false, "min_ripple_delay_ms": 0.0, "scanned_delay_grid_ms": [-0.5, 0.0, 0.5],
   "declared_delay_range_ms": [-1.5, 1.5], "why": "…"},
 "delay_resolution": {"coarse_delays_ms": [-0.5, 0.0, 0.5], "coarse_step_ms": 0.5, "fine_step_ms": 0.02,
   "phase_deg_per_ms": {"700": 252.0, "800": 288.0}, "coarse_step_phase_deg": {"800": 144.0},
   "argument": "a delay step is a phase step: 0.5 ms at 800 Hz is 144 deg …", "refined": true},
 "delay_refinement": {"status": "MEASURED", "fine_step_ms": 0.02, "half_span_ms": 0.1,
   "candidates": [{"fc_hz": 900.0, "order": "LR4", "polarity_woofer": -1.0, "gain_db_horn": -18.0,
     "coarse_delay_ms": 0.0, "coarse_raw_ripple_db": 0.78, "fine_best_delay_ms": 0.0,
     "fine_raw_ripple_db": 0.78, "improvement_db": 0.0, "refinement_clipped_to_dsp_range": false}]},
 "gain_baseline": {"gain_db_woofer": 0.0, "gain_db_horn_at_reference": 0.0,
   "gain_range_db": [-30.0, 0.0], "definition": "…", "by_fc_balance_gain_db_horn": {"800": -18.6}},
 "directions": {"xo_ripple_db": "-", "…": "-"},
 "identities": {"case_identity": "…", "analysis_id": "…", "calibration_id": "…", "domains": ["…"],
   "orders": ["LR4"], "polarities": [1.0, -1.0], "crossovers_hz": [700.0, 800.0],
   "levels_db": ["…"], "delays_ms": [-0.5, 0.0, 0.5]},
 "report": {"markdown": "…", "json": "…"}, "null_handling": {"…": "…"},
 "system_objective_version": 1, "required_level_offsets": {"…": "…"},
 "display_axes": ["…"]}
```

Ranking rules a GUI must not break: `winner` is non-null **only** when exactly one row is admissible
(feasible, complete, raw ripple inside the cap in BOTH bands, interior gain **and** interior delay on
the scanned grid). `best_point` is the min-raw-ripple admissible point with an interior gain; a
`GAIN_EDGE_PINNED` / `DELAY_EDGE_PINNED` optimum is never a best point claim. `top_k` is a
diversity shortlist, not a ranking. `axes_omitted` means "not assessable anywhere in this study"
(no off-axis window, say) — a per-point gap appears only in `axes_missing_counts` /
`completeness.incomplete_rows`.

## 6. Validity block — the keys that qualify every number

Existing v1 keys are unchanged. New/changed: `metrics_schema`, `study_revision`,
`comparison_band_hz`, `comparison_band_rule`, `admission{primary_metric, masked_role,
xo_ripple_db_max, min_window_samples, min_side_samples, near_fc_oct, max_gap_oct, min_null_samples,
tokens[]}`, `polarity_grid`, `polarity_note`, `order_grid`, `order_grid_source`,
`delay_resolution`, `gain_baseline`, `regression_fixtures`, `supersedes`.

`band_hz` = the declared usable band (calibration validity intersected with stored samples);
`comparison_band_hz` = the FIXED band every candidate crossover is compared on, computed once from the
requested crossover set (`[max(band_lo, min(fc)*2^-0.5), min(band_hi, max(fc)*2^0.5)]`), independent of
each point's own window.

## 7. Tokens (exact strings)

Admissibility refusals: `XO_WINDOW_OUTSIDE_BAND`, `XO_WINDOW_TOO_SPARSE`,
`XO_WINDOW_SKIRT_UNRESOLVED`, `XO_WINDOW_NO_SAMPLE_NEAR_FC`, `XO_WINDOW_GAP_UNRESOLVED`,
`COMMON_BAND_TOO_SPARSE`, `COMMON_BAND_GAP_UNRESOLVED`, `RAW_RIPPLE_UNAVAILABLE`,
`NULL_DETECTOR_SPARSE_IN_WINDOW`.
Refusals/limits elsewhere: `DIRECTIVITY_NO_OFF_AXIS_WINDOW`, `DIRECTIVITY_ON_AXIS_NULL`,
`SLOPE_WINDOW_EDGE`, `SLOPE_WINDOW_NULL`, `SLOPE_WINDOW_SPARSE`, `GAIN_EDGE_PINNED`,
`DELAY_EDGE_PINNED`, `HEADROOM_EXCURSION_UNAVAILABLE`, `NO_SPHERICAL_DOMAIN`.

## 8. What a GUI must not display

* a masked ripple as the headline number, or as the reason a row is admitted;
* `acoustic_slopes.highpass/lowpass` as "acoustic HP/LP" (they are the summed tilt);
* `branch_slopes` without `label:"SIMULATED"`;
* `directivity_step_db` as a directivity measure (legacy raw-level step, superseded);
* "no null" when `null_flag.proves_absence` is false;
* `eq_max_boost_feasible_db` without `residual_after_cap_db`;
* a `winner` when `ranking.winner` is null, or `top_k` as "the best designs";
* any absolute SPL / dB/W / sensitivity number from these fields (they are relative to the point's
  own on-axis band maximum).
