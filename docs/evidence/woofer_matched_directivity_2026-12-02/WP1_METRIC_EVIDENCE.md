# WP1 metric evidence — angular-match research overlay

Date: 2026-12-02 · Lane C (acoustic math, replayable oracles, adversarial tests) ·
HEAD `238f8b9d` · branch `hornfab-all-2026-11-18`

Binding plan: `docs/handoffs/HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md` §2, §3 and
the §5 WP1 gate. This is a **research overlay**, not a production objective, not a new objective
metric version, and not a scoring threshold. No archive ranking claim is made here. No solver,
GPU, mesher, Boundary Lab or queue work was performed; CPU-only, read-only copy of other lanes'
uncommitted paths (never touched).

## Files delivered (owned by this lane)

| Path | Role |
|---|---|
| `hornlab_search/system/angular_match.py` | Research overlay: record, `E_level`, `E_slope`, main-lobe transition, overlap weight, guards, one-case report |
| `tests/system/test_angular_match.py` | Analytic oracles first, then adversarial tests |
| `docs/evidence/woofer_matched_directivity_2026-12-02/WP1_METRIC_EVIDENCE.md` | This evidence |
| `docs/evidence/woofer_matched_directivity_2026-12-02/wp1_oracle.json` | Computed oracle numbers + tolerance rationale |

## Reuse declaration (no re-derivation)

- **Analytic reference:** `hornlab_search/system/piston.py` (`relative_report`, `relative_level_db`).
  The overlay never writes a second piston formula or a phase model.
- **Beamwidth / DI conventions:** `hornlab_search/metrics/acoustic_v2.py` `main_lobe` is used
  directly for the per-frequency −6 dB width. `sphere_weights` / `balloon_di` are untouched and
  remain the only full-sphere DI path; this overlay deliberately reports **cut** main-lobe width
  and never calls an H/V cut a CTA-compliant spin or a balloon DI.
- **Band selection / legacy identity:** `hornlab_search/system/compatibility.py`
  (`select_overlap_band`, `ShapeMismatch`, `HornFingerprint`) is reused unchanged. The overlay
  adds a record wrapper; it does not edit `compatibility.py`.
- **Coherent sum:** **not implemented.** No `combine.py` / `phasor.py` helper was genuinely
  needed for a magnitude-only level/slope/width overlay, so none was added. The two-source
  interference oracle is therefore tested independently as a closed form (see below).

## What the overlay computes

### `PatternRecord` (frozen, no phase claim)

Fields: `plane`, `freqs_hz`, `angles_deg`, `levels_db` (relative to the **declared**
`reference`, finite floor applied), `null_mask` (separate, honest), `reference`,
`reference_status` (`declared | null | absent | unreliable`), `source`, `fidelity`, `asset_id`,
`floor_db`, explicit `support` / `unknown` tuples, and `phase_claim` (must remain `False`).
`summary()`/`to_dict()` expose the ledger; `from_fingerprint()` wraps an existing
`HornFingerprint` without re-normalising. Missing/null/absent references are typed refusals
(`REFERENCE_ABSENT`, `REFERENCE_NULL`, …), never silent re-normalisation.

### `E_level`

`E_level = sqrt( weighted mean( (D_a − D_b)^2 ) )` in dB² (never dB-power averaging).
Default weights are **log2-frequency trapezoid vertex weights** and **angle-interval trapezoid
vertex weights in degrees**; both rules are recorded (`freq_weight_rule`, `dir_weight_rule`,
weight sums). Caller-supplied weights override the rule and are labelled `caller_supplied`.

**Legacy parity:** with the same fingerprint, band, uniform `freq_weights`/`dir_weights` and
piston radius, `E_level²` is **bit-identical** to `compatibility.ShapeMismatch.e_shape_db2` and
`E_level == math.sqrt(e_shape_db2)` exactly. Proven in
`test_e_level_is_bit_identical_to_legacy_shape_mismatch` (exact `==`, not `approx`).

### `E_slope`

`E_slope = sqrt( weighted mean( (s_a − s_b)^2 ) )` [dB/oct], where `s_i = dD_i/dlog2(f)` is a
local least-squares fit inside a declared `f_span_hz` on **actually-supported** stored samples
only: finite, non-null, `>= 3` points, and every consecutive log2 gap `<= 0.35 oct` (declared
constant, overridable). No interpolation; nulls and gaps break the fit. Each result reports
`fit_residual_db`, `n_points`, `n_angles`, per-angle refusals, and a typed reason such as
`INSUFFICIENT_SLOPE_SUPPORT`, `MAX_GAP_EXCEEDED`, `GRID_NOT_MONOTONE`.

### Main-lobe onset/transition

Per frequency, `acoustic_v2.main_lobe` gives the first −6 dB width. A censored side is reported
as the sampled range-edge **lower bound** with `status == "censored"` and
`censored_is_not_180deg = True`; it is never promoted to 180°. The log-frequency width slope is
fitted only inside one contiguous `valid` run (no censored/null sample, no gap above the
declared maximum), with `fit_residual_deg`, `n_points`, `onset_hz`, and descriptive
`monotonicity` / `curvature`. Insufficient support is a typed refusal
(`INSUFFICIENT_MAIN_LOBE_SUPPORT`).

### Overlap weight

`w = 4ab/(a+b)^2` from branch levels in dB (`a = 10^(a_db/20)`), for a declared fixed filter
reference. `w = 0` whenever either branch is unsupported/non-finite/non-positive. Every result
carries both branch levels, both support flags, the requested vs evaluated band,
`band_matches_requested`, `starved_branch` and flags (`BRANCH_STARVED_*`,
`EVALUATED_BAND_DIFFERS_FROM_REQUESTED`). A starved branch cannot be hidden, and the band check
compares the requested band to the evaluated band.

### One-case report

`case_report(...)` serialises level/slope/main-lobe/optional-overlap, support/unknown, content
identity and explicit `no_phase_claim`, `no_ranking_claim`, `no_production_objective`. Tested
with `json.dumps(..., allow_nan=False)`.

## Analytic oracle (computed; also in `wp1_oracle.json`)

`c = 343 m/s`, `a = sqrt(Sd/pi)`, rigid infinite-baffle piston `D = 2 J1(x)/x`,
`x = k a sin(theta)`. First −6 dB crossing at `x0 = 2.2117854450525645`.

| Driver | Sd cm² | a m | D30 @900 | D45 @900 | D60 @900 | first −6 Hz | 80° width Hz |
|---|---:|---:|---:|---:|---:|---:|---:|
| 10PR320 | 347 | 0.105096875 | −0.82805 | −1.68420 | −2.57150 | 1148.86 | 1787.31 |
| 12PR300 | 533 | 0.130253280 | −1.28329 | −2.63672 | −4.07295 | 926.98 | 1442.12 |

Handoff §2.1 table: −0.83/−1.68/−2.57 and −1.28/−2.64/−4.07; 1151/1790 and 928/1444 Hz.

**Tolerance rationale.** The dB entries are quoted to 0.01 dB, so `abs = 0.01` is exact
rounding head-room and no looser. The frequency landmarks imply `x ≈ 2.215` while the exact
first crossing is `x = 2.211785` (0.15 % in x); `rel = 0.5 %` covers that table rounding only.
The 80° landmark is the same `x0` at `theta = 40°`. `piston.first_minus6db_angle` is also
checked at those frequencies against 90° (abs 0.5°) and 40° (abs 0.2°), both below one step of
its 9001-point dense search.

### Two-source interference (independent closed form; no coherent-sum helper exists)

`|cos(pi d sin(theta)/lambda)|`, `lambda = 343/900 = 381.111 mm`; first null
`theta = asin(lambda/(2d))`:

| d | computed null | handoff |
|---:|---:|---:|
| 250 mm | 49.660° | 49.7° |
| 300 mm | 39.434° | 39.4° |
| 350 mm | 32.987° | 33.0° |

Tolerance `abs = 0.1°` is the handoff's own quoting precision. This is an analytic oracle only;
it is not a prediction for shaped drivers, finite listener distance or near-field scattering.

## Incremental information carried by `E_slope` beyond `E_level` (synthetic)

`test_constant_offset_has_zero_slope_and_nonzero_slope_is_seen` constructs two cases on the same
grid:

- **Constant 3 dB offset:** `E_level = 3.000 dB`, `E_slope = 0.000 dB/oct` exactly. `E_slope`
  correctly adds nothing; the level error is the whole story.
- **Zero-mean offset with 2 dB/oct slope difference:** mean offset is exactly 0 dB, `E_level > 0`
  (the slope is visible as level spread across the band) and `E_slope = 2.000 dB/oct`. Thus
  `E_slope` carries a distinct, nonzero signal that a mean/offset metric alone does not name.

This is a synthetic demonstration of metric behaviour only. It is **not** evidence that
`E_slope` predicts installed-system rank. No archive ranking, no winner selection and no
universal weight/objective is claimed; per §5 WP1 those remain hypotheses for later paired data.

## Test command, environment, exit code and real output

Thread-cap environment (CPU-only; no GPU/BEM/mesher/Boundary Lab):

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
```

Command:

```powershell
.venv\Scripts\python.exe -m pytest tests/system/test_angular_match.py -v -p no:cacheprovider
```

Exit code: **0**. Pasted terminal tail:

```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.1.1, pluggy-1.6.0
rootdir: C:\Users\hunte\Hrns\hornlab-search
configfile: pyproject.toml
plugins: anyio-4.16.0, platformdirs-4.13.5, timeout-2.4.0, xdist-3.8.0
timeout: 900.0s
timeout method: thread
timeout func_only: False
collected 17 items

tests\system\test_angular_match.py .................                     [100%]

============================= 17 passed in 0.73s ==============================
```

Regression check of the reused legacy modules (unchanged by this lane), same thread caps:

```powershell
.venv\Scripts\python.exe -m pytest tests/system/test_compatibility.py tests/system/test_piston.py tests/system/test_balloon_metrics.py -q -p no:cacheprovider
```

Pasted tail:

```text
..................................                                       [100%]
34 passed in 0.74s
```

Exit code: **0**.

## Adversarial coverage (all assertions kept, none skipped or loosened)

| Requirement | Test |
|---|---|
| Exact piston table values for 10PR320 / 12PR300 at 900 Hz, 30/45/60° | `test_piston_900hz_table_within_two_decimal_rounding` |
| First −6 dB crossing and 80° width vs handoff | `test_piston_minus6_landmarks_match_handoff_table` |
| Redundant raw null floored with mask retained | `test_piston_record_keeps_raw_null_as_floor_and_mask` |
| `E_level` bit parity with legacy `e_shape_db2` | `test_e_level_is_bit_identical_to_legacy_shape_mismatch` |
| Equal main-lobe width, different side lobe | `test_equal_width_different_lobe_is_detected_by_level_not_width` |
| Constant offset (zero slope) vs zero offset (nonzero slope) | `test_constant_offset_has_zero_slope_and_nonzero_slope_is_seen` |
| Identical inputs → exactly 0 | `test_identical_inputs_are_exactly_zero` |
| Nonuniform log-grid trapezoid weighting | `test_nonuniform_log_frequency_trapezoid_weighting` |
| Missing / absent / null reference refusal | `test_absent_and_null_reference_are_typed_refusals` |
| Censored −6 crossing is a lower bound, not 180° | `test_censored_minus6_is_a_lower_bound_not_180deg` |
| Unsupported frequency band → typed refusal | `test_unsupported_frequency_band_is_a_typed_refusal` |
| Swapped plane and half-angle bug detection | `test_plane_swap_and_half_angle_bug_are_detected` |
| Duplicated/folded bytes and same-path/different-bytes identity | `test_identity_is_content_addressed_not_path_or_mtime` |
| Two-source interference oracle (independent closed form) | `test_two_source_interference_oracle_is_independent` |
| Overlap support, branch levels, starved-branch and band check | `test_overlap_weight_support_branch_and_band_gaming_check` |
| Contiguous supported main-lobe fit + residual | `test_main_lobe_transition_fits_supported_piston_band` |
| One-case JSON report, no-NaN, no-phase/no-ranking flags | `test_case_report_is_json_safe_and_flags_no_ranking` |

## Guard rails stated explicitly

- **No phase claim:** magnitude-only input carries `phase_claim=False`; there is no assumed
  acoustic centre and no phase factor twice.
- **No production objective:** `METHOD_VERSION = angular_match.research_overlay.1`; nothing in
  `objective/versions.py` or `01_CONTRACTS.md` was changed.
- **No threshold and no ranking:** no winner is selected and no archive/cohort ranking is made.
  Cross-cohort comparisons (distance/source/fidelity/grid) are out of scope.
- **No source edit:** `compatibility.py`, `piston.py`, `crossover_study.py` and the frozen
  `docs/plan/01_CONTRACTS.md` were read only; the 47 uncommitted paths of other lanes were not
  edited or reverted, and no git mutation was performed.
