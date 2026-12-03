# WP1 study protocol — pre-declared before any result (2026-12-02)

This document is written **before** the study is run, so the cohort, weights, bands and
interpretation rules cannot be chosen after seeing the numbers. It implements §5 WP1 of
`docs/handoffs/HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md` and the support census in
`WP0_COHORT_CENSUS.md`. It is a research protocol; it authorises no solve, no staging and no
production objective change.

## 1. Question

Does a woofer-specific angular comparison that adds a **transition-slope** term (`E_slope`) provide
incremental discrimination beyond the existing level-only `E_shape` at a candidate crossover, on the
archive that actually exists? Secondary: do direction weights and H/V separation change the rank?

The answer is **descriptive**. A high correlation is a negative result and will be reported as one.

## 2. Cohorts (declared from the census, not from convenience)

Both cohorts are defined on the stored frequency grid and on the comparability key
`(distance_m, source_motion, spl_level_reference, angle_convention)`; rows without a distance are
their own cohort and are never merged with a measured distance.

| cohort | band rule | minimum support | eligible rows at 900 Hz (census) | use |
|---|---|---|---|---|
| **L (level)** | `fc / 2^(1/3) .. fc * 2^(1/3)` | ≥3 stored frequencies, ≥3 stored directions per plane | 717 | broad level comparison; must reproduce legacy `E_shape` |
| **S (slope)** | `fc / 2^(1/2) .. fc * 2^(1/2)` | ≥5 stored frequencies, ≥3 per local fit, declared max gap | 296 | slope comparison only |

`fc ∈ {800, 900, 1000, 1100} Hz`. Cohorts are ranked separately; no rank is pooled across
`distance_m`, family, or fidelity. R-OSSE/ICW appear only in the 2 m cohort and are labelled.

## 3. Patterns and reference

* Horn pattern: H and V cuts from the stored `response.npz` (`spl_h_db`/`spl_v_db`), normalised to
  the **declared reference direction** at each frequency (the on-axis stored sample, index of exact
  0°; if absent the case is refused). Level-only; no phase claim.
* Woofer reference: analytic piston (`system/piston.py`, `a = sqrt(Sd/pi)`) for 10PR320 (347 cm²)
  and 12PR300 (533 cm²). This is a screen, not an installed woofer.
* The woofer reference is evaluated on **exactly the horn's stored frequencies and angles**; no
  interpolation onto a different grid, no support invented.
* Deep nulls: retained and floored per `piston.REPORT_FLOOR_DB`, with the null mask reported. A row
  whose reference direction is itself a null is refused, not repaired.

## 4. Metrics (from `hornlab_search/system/angular_match.py`)

* `E_level_db` = `sqrt(weighted mean((D_horn - D_woofer)^2))`, direction weights by represented
  angular interval, frequency weights by trapezoid in `log2 f` over the actual stored samples.
* `E_slope_db_per_oct` = `sqrt(weighted mean((s_horn - s_woofer)^2))` with local log-frequency
  slopes fitted per direction on ≥3 supported samples inside the declared span, no interpolation,
  no fit through a floored null; per-fit residual and `n_points` reported.
* Both are computed per plane. H and V are never averaged into one number for ranking.
* `E_level` uniform vs interval-weighted is reported as an A/B of the weighting rule, not as two
  truths.

## 5. Angle sets (all declared now)

| plane | set | rationale |
|---|---|---|
| H | ±30°, ±60° | existing default ±30; ±60 probes the widening transition |
| V | ±15°, ±30°, ±60° | existing default ±15; ±30/±60 probe the vertical aperture question |

Angles are the stored samples inside the set; if a stored grid lacks a required angle the case is
refused for that set (no interpolation). 5° grids are expected; coarser grids are recorded.

## 6. Execution and determinism

1. Read the raw `response.npz` for every eligible occurrence (read-only). Hash every file read.
2. Run the four `fc` values over cohort L and cohort S, both drivers, both planes, both weight rules.
3. If a full pass exceeds 20 minutes, fall back to a deterministic shortlist: sort eligible rows by
   `(family, distance, grid_id, key)` and take every k-th row to 300 rows plus **all 20 dense rows**
   and all rows with a known detached lobe (`cut_out_h/v` present). The shortlist and the exclusion
   count are published; a shortlist is labelled as such.
4. Re-run 10 rows twice and require bit-identical output (determinism check).

## 7. Statistics reported

* Per `(driver, plane, fc, angle set)`: n eligible, n refused with reason, median/percentile
  `E_level`, `E_slope`, top-10 list.
* Rank comparisons **within a cohort**: Spearman ρ and top-10 overlap between
  `E_level` uniform and `E_level` weighted; between `E_level` and `E_level+E_slope` (Pareto front
  size, and the pairs where the slope term reverses the level order at equal level).
* Rank differences are reported per pair, not as a single score. No chosen universal weight.

## 8. Pre-declared interpretation

* **Incremental value (positive):** there exists at least one within-cohort pair with
  `|ΔE_level| < 1.0 dB` and `|ΔE_slope| > 0.5 dB/oct` **and** the slope order is stable across both
  weight rules and both neighbouring `fc`. The pair is named with exact values.
* **No incremental value (negative):** Spearman ρ(`E_level`, `E_slope`) ≥ 0.95 on ≥90% of the
  eligible cohort, or every reversal pair is within support noise. `E_slope` is then retained as a
  diagnostic only.
* **Indeterminate:** support is insufficient (cohort S smaller than 100 at the declared span) or the
  4-fc results disagree in direction. No promotion.
* A negative or indeterminate result is a successful WP1 outcome; it stops WP4's objective work
  before any optimisation is spent.

## 9. Blockers this protocol does not remove

* The archive is uniform-velocity-cap BEM, no enclosure, no viscothermal loss. It cannot answer the
  installed question; only WP3 can.
* `E_slope` on 12–18-bin grids is a coarse finite difference; the dense cohort is 296 rows. The
  protocol therefore never calls a slope rank an archive-wide rank.
* Driver moving-profile geometry (cone depth, surround, cap, moving diameter) is unavailable, so the
  piston remains an Sd-equivalent screen (see WP0 inventory).
