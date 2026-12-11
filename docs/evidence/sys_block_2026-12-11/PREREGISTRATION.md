# PREREGISTRATION — 8-hour two-way system block (frozen 2026-12-11)

Status: **FROZEN before any new field was read or any metric was computed.** This file fixes the
J1–J8 gates, the acceptance/refusal rules and the separate free 10in/12in CPU diagnostic exactly as
`PLAN.md` states them. It may be changed only by a new dated owner amendment that explicitly
supersedes this file; a result computed under a different gate is not a result of this block.

Scope: **research-grade only.** No production promotion, no build recommendation, no admitted
winner, no scalar system J. The block is owner-directed by `PLAN.md` (2026-12-11) and every gate
below is copied from its section 3 unless this file explicitly defines *how* a named gate is measured.
Where `PLAN.md` leaves an operational definition open, the definition is frozen here **before** the
corresponding data are read; it does not widen or relax a PLAN tolerance.

## 0. What is being compared

| Mode | Meaning | Artifact class |
|---|---|---|
| **F** | free-standing horn shell; standalone W1/J | horn solve |
| **M** | mounted free-space assembly (horn + cabinet + cone + port), 10 m | `system_runs/two_way_library/` / leader library |
| **I** | coupled free-space assembly (Boundary Lab), 2 m | BL assembly |
| **Measured** | physical measurement | none exists in this repository |

A standalone J is **never** complete system merit. A system number is traceable only with: system
mode, fidelity level, `system_objective_version`, exact artifact locator, raw-vs-masked status,
calibrated-vs-modelled axes, and an explicit statement of what the data cannot support.

Frozen conventions (from `hornlab_search/system/contracts.py` and PLAN section 2):

1. Time convention `exp(+j omega t)`; pressure in Pa RMS phasors; declared per-input basis.
   Imported HornFab acceleration fields (`exp(-i omega t)`) are converted **once** at the import
   boundary with `hornlab_search.compare.hornfab_side.accel_to_canonical`; the conversion is
   recorded in provenance. The propagation phase is applied **at most once** — all sources in one
   case already share one global observation frame; `system/combine` adds no spatial phase.
2. A magnitude-only asset is level-screen only. `PhaseUnavailable` is raised; it is never laundered
   into `PASS`, and no delay/crossover claim is derived from it.
3. Compare only within one fidelity level and one `system_objective_version` (currently 1). No
   scalar system J; no horn `score_id` reused as a system identity; `SCREEN_ONLY` is
   winner-ineligible.
4. Crossover studies: **raw is primary**, masked is a diagnostic; centres 700/800/900/1000/1200 Hz;
   no interpolation; ≤400 grid points; sparse windows refuse.
5. Placement policy v1: `c_req` 3.0 mm, F1–F4, missing = UNPROVEN; fixed-pose controls are never
   products; phase sign `arg(Q_h conj(Q_w))`, `tau > 0` = horn delayed.

## 1. Frozen J1–J8 gates

Every row below is a gate. The tolerance is the PLAN value; the **measurement definition** is the
operational rule that will be applied. A failure is information, not a reason to widen a tolerance.

| Job | Content | Frozen gate | Refusal / consequence |
|---|---|---|---|
| **J1** | `compare-bl` on `20261201T054239Z-assembly-64500-dedea434` (Boundary Lab assembly vs the library's own mesh/backend path) | Horn channel over 700–1600 Hz, all stored frequencies × all compared angles: median `|Δp|/|p_BL| ≤ 1 %`, max `≤ 2 %`, max phase `|Δφ| ≤ 2°` (phase wrapped to ±180°; median phase reported for information) | Any failure: **stop the block**. J1 makes no acoustic claim; it is an implementation check only. |
| **J2** | Installed solves `LEAD-500` and `LEAD-420` × `10in`/`12in`, horn mesh EPW=8 (four fixed-pose cases) | Identity resolved (see section 2); each case's merged mesh sha, design hash, box parameters and pose record verified; case may be skipped **only** if already solved with the same identity and same declared pose | Identity/mesh/EPW mismatch: **abort that case**, no substitution, no overwrite of a solved case. |
| **J3** | **DEFERRED** — mesh bracket: horn mesh EPW=8 vs EPW=6, same horn, same cabinet, same frame, same grid. The literal PLAN pair (`FAV-011__12in EPW=8` vs `LEAD-500__12in EPW=6`) is a horn-identity confound and neither case exists. | Gate numbers retained for when a valid pair exists: `|Δ E_level| ≤ 0.3 dB`, first-null angle `≤ 2.5°` (one 2.5° grid step), raw ripple `≤ 0.5 dB`. | **Cross-EPW comparisons are REFUSED** until a same-horn EPW=6/EPW=8 pair exists; creating one needs a case-key extension (the current case key `entry_id/box/pose` does not distinguish mesh density). Within-EPW results stand; no pooled EPW=6/EPW=8 comparison. |
| **J4** | Repeat `LEAD-500__12in` in a fresh root, same mesh bytes | `|Δ| ≤ 0.05 dB`, `≤ 0.5°` (same observable and band as the repeated quantity) | Failure: mark repeatability **UNPROVEN**; no cross-run comparison claim. |
| **J5** | Add W1 #2/#3 × 12in EPW=8. Exact runs frozen: **W1-2** = `20261210T071704Z-verify-cde65f` (design `d22f9a6d46cd`, W1 rank 2, 2.21 deg); **W1-3** = `20261210T110453Z-screen-4b1fea` (design `cd7f1fa3199c`, 2.40 deg). Both design dirs verified present. | Exact run identity (run, design hash, recipe hash) and the same identity checks as J2. Hash-only resolution remains **refused** (`d22f9a6d46cd` occurs in three direct runs); use the frozen exact run. | Identity/mesh/EPW mismatch: **abort that case**; never substitute a hash-only candidate. |
| **J6** | Pose sweep on `LEAD-500`: `(0,0)`, `(25,0)`, `(50,0)`, `(100,0)`, `(0,+50)`, `(50,+50)` mm | Each pose is a **declared research offset** added to the horn translation (x right, y up); label `fixed_pose_control`, `pose_research_only=true`, `not_a_product_pose=true`; missing pose record = refuse | Never call a pose a product pose; never compare a pose against an unrecorded pose; no optimizer, no merit function. |
| **J7** | Optional owner-gated 500 mm cabinet for `LEAD-500` | New cabinet identity (new mesh sha + new box record); owner GO required | Not in the base block. Without owner GO: **not run**. |
| **J8** | CPU readout: raw on-axis ripple; vertical cancellation p90; first-null angle vs `asin(c/2df)`; E_level vs piston; 10/12 diagnostic | Every row labelled `fixed_pose_control`, `absolute_spl=false`; report-only, no winner | Any row that cannot be computed from stored complex fields is `REFUSED` with a typed token; never imputed. |

### 1.1 J1 measurement detail (frozen)

The compared quantity is the horn channel's complex pressure at the same frequency/angle samples:
relative magnitude difference in percent `100·|p_a − p_b| / |p_b|`, phase difference
`arg(p_a conj(p_b))` in degrees. "Median" and "max" are over the union of valid stored samples in
700–1600 Hz (no interpolation; samples outside the band are excluded). The magnitude gate uses the
median and the maximum; the single PLAN phase value is applied as the **maximum** `|Δφ|`, with the
median phase reported alongside. A missing complex field is `PHASE_UNAVAILABLE`, not a pass.

### 1.2 J3 measurement detail (frozen; **status DEFERRED**)

**Status: DEFERRED (2026-12-11).** No valid same-horn EPW=6/EPW=8 pair exists in the current case
inventory, and the literal PLAN pair is a horn-identity confound. Cross-EPW comparisons are
**REFUSED** until a same-horn pair exists; constructing one needs a case-key extension, because the
current key (`entry_id`, `box`, `pose`) does not distinguish mesh density. The gate numbers below
are retained for when that pair exists.

A **valid mesh bracket** requires the same horn design hash, same cabinet identity, same observation
frame, same distance and the same frequency/angle grid; only the mesh element-per-wavelength of the
horn differs. `E_level` is the `system/angular_match` level mismatch on on-axis-normalised
magnitude patterns over the stored samples in the declared band (default 700–1600 Hz), H and V
reported separately. "First-null angle" is the first local minimum of the summed vertical magnitude
walking outward from 0° that is at least 6 dB below the on-axis sum and rises by at least 3 dB
within the sampled range, at the stored frequency nearest the requested centre (±1/24 octave; no
interpolation); if no such minimum exists, report `not_resolved` (never an angle). The oracle is
`asin(c/(2 d f))` with `d` = the vertical separation of the horn mouth centre and the cone centre
from the case record; the comparison is reported only when the oracle lies within ±90° and the
stored grid reaches it.

**Literal PLAN pair warning (pre-registered refusal):** PLAN J3 names
`FAV-011__12in EPW=8` vs `LEAD-500__12in EPW=6`. That pair is (a) two different horns and (b) two
cases that do not currently exist. It cannot be a mesh bracket and J3 is **DEFERRED**. If the parent
supplies that literal pair, the result is reported as `REFUSED: HORN_IDENTITY_CONFOUND`, not as a
J3 pass. A valid J3 pair must be the same horn at EPW=6 and EPW=8 (for example `FAV-011__12in`
EPW=6 vs EPW=8, or `LEAD-500__12in` EPW=6 vs EPW=8), and requires a case-key extension to store both
densities as distinct cases. The numeric floors above still apply unchanged when that pair exists.

### 1.3 J8 measurement detail (frozen)

All J8 quantities are computed from the stored complex fields, without interpolation or masking:

- **Raw on-axis ripple**: peak-to-peak of `20 log10 |p_total|` at 0° over the stored samples in
  `[fc/√2, fc√2]`, with `fc` = the declared crossover centre (default 900 Hz). Raw only; a
  null-masked value is not the J8 result.
- **Vertical cancellation p90**: for every stored vertical direction with
  `5° ≤ |elevation| ≤ 35°` and every stored frequency in `[fc/√2, fc√2]`, the energy deficit
  `10 log10(Σ_k |p_k|² / |Σ_k p_k|²)` (cap 120 dB, finite values only); report p90, worst and the
  sample count. This is the existing `crossover_study` definition, not a new metric.
- **First-null angle vs `asin(c/2df)`**: the definition in section 1.2; report requested/evaluated
  frequency, angle, oracle angle, difference in degrees and in 2.5° grid steps.
- **E_level vs piston**: `system/angular_match.level_mismatch(..., a_m=driver_diameter_m/2)` on the
  woofer channel's on-axis-normalised H and V patterns over the stored samples in 700–1600 Hz.
  This is `ANALYTIC_PISTON` reference, not a measured driver model.
- **10/12 diagnostic**: the frozen free diagnostic in section 6 of this file, reported with its own labels
  and never merged into a system merit.

Every J8 row carries `case_class=fixed_pose_control`, `absolute_spl=false`, `raw_primary=true`,
`mode=M`, `fidelity=INSTALLED_EXTERIOR_BEM`, `distance_m=10.0`, `system_objective_version=1`,
`diagnostic_only=true`, `winner=false`.

## 2. J2/J5 identity resolution (frozen)

### 2.1 Exact identity tuple

A case is identified by all of:

```
(run_name, design_hash, leader_id, box, pose_offset_mm, mesh_sha256)
```

`run_name` is an exact directory basename (no glob, no substring); `design_hash` is the exact
12-hex string; `designs/<design_hash>/design.json` must exist and its recorded `design_hash` must
equal the requested value; if the JSON carries `family`/`params`, the reconstructed
`Design(family, params).hash()` must also equal it. The leader run/hash pairs are frozen as:

| Leader | Run (exact) | Design hash |
|---|---|---|
| LEAD-500 | `20261210T081511Z-screen-cb8e6f` | `04d3561b8b20` |
| LEAD-420 | `20261209T204746Z-screen-fad467` | `d5f665f17c37` |

A solved case may be skipped **only** when: `status="solved"`, `fields.npz` exists, the case record's
`leader_run`/`design_hash`/`box`/`box_parameters`/`pose_offset_mm` equal the request, the merged
mesh sha equals `case.json.mesh.sha256`, the mesh sha sidecar (when present) agrees, and the fields'
frequency/angle axes agree with the record. Any disagreement is a refusal, never a silent overwrite.

### 2.2 EPW identity (frozen)

The library's cabinet surfaces were generated at EPW=6. The leader horn meshes are refined at
EPW=8. A leader case is therefore recorded as **mixed-EPW**:

```
horn_epw = 8.0
cabinet_epw = 6.0
elements_per_wavelength = 8.0   # the library's single scalar now names the horn mesh
mixed_epw = true
```

If `cabinet_epw` is absent (for example a case staged by the older
`docs/evidence/campaign_home_2026-12-11/installed_campaign.py`), the adapter may still verify the
cabinet EPW **only** by proving the copied cabinet sha equals the base-library
`cabinets/<box>/exterior.msh` whose base-library case record is EPW=6; otherwise the case is
`REFUSED: EPW_IDENTITY_UNRECORDED`. A case whose `elements_per_wavelength` claims 8.0 for both
surfaces is `REFUSED: EPW_IDENTITY_FALSE`.

### 2.3 Observed ambiguity for J5 (frozen refusal)

Candidate runs are the **direct children of `runs/`** (the canonical run tree). Nested night,
archive and worktree copies are provenance, not candidate runs; the adapter does not scan them.
Under that rule the current checkout gives:

- `d22f9a6d46cd` is genuinely ambiguous across three direct runs:
  `runs/20261209T200205Z-screen-43e8c1`, `runs/20261210T071704Z-verify-cde65f` and
  `runs/20261210T081511Z-screen-cb8e6f`.
- `cd7f1fa3199c` has one direct-run candidate, `runs/20261210T110453Z-screen-4b1fea`; a nested
  provenance copy exists under
  `runs/nights/home_extension_2026-12-09/integrated_refine/b/verify/` and is not a candidate.

The J5 exact runs are now frozen, so J5 does not rely on hash-only resolution:

- **W1-2** = `20261210T071704Z-verify-cde65f`, design `d22f9a6d46cd`, W1 rank 2, 2.21 deg.
  The design dir is verified present. The other two direct runs with the same design hash remain
  provenance/ambiguity evidence and are not used.
- **W1-3** = `20261210T110453Z-screen-4b1fea`, design `cd7f1fa3199c`, 2.40 deg. The design dir is
  verified present; the nested copy is provenance.

J5 command examples (the exact-run option is `--run-name`; the night preflight treats a bare
`--run <value>` argv as a run-directory path and must not see one):

```
python docs/evidence/sys_block_2026-12-11/library_leaders.py additional \
  --entry W1-2 --box 12in --run-name 20261210T071704Z-verify-cde65f
python docs/evidence/sys_block_2026-12-11/library_leaders.py additional \
  --entry W1-3 --box 12in --run-name 20261210T110453Z-screen-4b1fea
```

A bare-hash request for `d22f9a6d46cd` is still **refused**; J5 uses the frozen exact runs. The
adapter's `resolve_design_hash` lists all direct candidates and raises `AmbiguousDesignError` unless
exactly one remains after an exact run hint. This is a pre-registered safety rule, not a failed job.

## 3. J6 pose declaration (frozen)

Pose offsets are `(dx, dy)` in millimetres, added to the nominal horn translation in the cabinet
frame (X right, Y up, Z toward the listener; the cabinet/cone/port positions do not move). The
frozen list is:

```
(0, 0), (25, 0), (50, 0), (100, 0), (0, +50), (50, +50)
```

Every pose record carries `pose_label="fixed_pose_control"`, `pose_research_only=true`,
`not_a_product_pose=true`, `pose_offset_mm`, and `pose_declaration="declared research offset; not a
product pose"`. `(0,0)` is the J2 base case and is skipped when already solved. J6 is a
deterministic sweep, not an optimizer; it has no objective and names no optimum.

## 4. Abort conditions (frozen)

- Free VRAM below **2.5 GB** before a solve: do not start.
- Peak VRAM above **7.0 GB** during a solve: abort.
- **8 h hard stop** from block start; J6 truncates pose-by-pose, never the earlier gates.
- One GPU solve at a time, machine-wide; `HORNLAB_GPU_LOCK=refuse`; never delete a lock; never
  `taskkill /IM julia.exe`.
- Identity, mesh-sha, EPW, pose or field-shape mismatch: abort the case; no substitution and no
  overwrite of a solved artifact.
- J1 gate failure: stop the block. J3 is **DEFERRED**: any cross-EPW comparison is refused until a
  same-horn EPW=6/EPW=8 pair exists; there is no J3 pass/fail before then. J4 failure:
  repeatability UNPROVEN.

## 5. Real result vs proxy (frozen wording)

**Real within the declared fidelity** = same-grid, same-frame, same-recipe complex comparisons with
the J3/J4 floors applied, for example: a W1↔system rank reversal larger than the floors, or a field
null that follows the `asin(c/2df)` oracle within one 2.5° step at `dz=0` and departs at `dz>0`.

**Proxy** = piston `E_shape`, an analytic null table before field confirmation, any single-velocity
sum called a speaker, any masked-only number, any absolute SPL from unit-acceleration fields.

**No genuine optimization is possible in this block**: there is no authorised system objective, no
motor/box termination and no validated merit function. J6 is a deterministic research sweep, not an
optimizer. A standalone J is never complete system merit.

## 6. Separate pre-registered CPU diagnostic: free matched 10in/12in comparison

This diagnostic is **not** a GPU job and does not depend on J1–J8. It uses only the 22 existing
EPW=6 library cases (`system_runs/two_way_library/cases/FAV-*__{10in,12in}/`) and is run **before**
the GPU block. It is a D-20 diagnostic only: matched woofer/cabinet variant comparison, **not a
driver swap**, **not a sensitivity measurement**, **not a winner**.

### 6.1 Data and identity

- 11 FAV horns, each solved in both cabinets. Verify per case: `schema=hornlab-two-way-library-v1`,
  `status="solved"`, `elements_per_wavelength=6.0`, `distance_m=10.0`, `frequencies=51`,
  `mesh.sha256` equals the file sha, `fields.npz` arrays `pressure (51,3,2,73)`,
  `balloon_pressure (51,3,2048)`, `balloon_dirs (2048,3)`.
- "Matched" means: same FAV horn/design hash, same cabinet external dimensions, same horn
  translation and frame origin, same 51-frequency/73-angle grid, same 10 m observation distance.
  Only the cone diameter, `driver_y_m` and the cone cutout differ: 10in `driver_diameter_m =
  0.21019374919894776`, `driver_y_m = 0.179`; 12in `driver_diameter_m = 0.26050655986823856`,
  `driver_y_m = 0.14`. Any pair that fails the matched conditions is `REFUSED`, not compared.
- Fields: cone channel tag 3, H plane index 0, V plane index 1 (solver planes
  `["horizontal","vertical"]`). Convert acceleration→canonical velocity **once** with
  `compare.hornfab_side.accel_to_canonical`. If any field is magnitude-only or has no complex
  phase, the row is `PHASE_UNAVAILABLE` and is not imputed.

### 6.2 Frozen metric definitions and rows

1. **Cone-channel −6 dB width** at requested 700/900/1200 Hz, H and V separately.
   - Evaluate at the stored frequency nearest the request within ±1/24 octave; report both
     `requested_hz` and `evaluated_hz` and `delta_oct`. No interpolation.
   - Pattern: `20 log10 |p_cone(f,evaluated,plane,angle)|` normalised to the stored 0° sample;
     `metrics.acoustic_v2.main_lobe(..., drop_db=6.0)`.
   - Report `width_deg` and `status`; a `censored` width is a sampled-range lower bound, never 180°.
2. **E_level(10in, 12in)**, H and V separately, for the cone channel.
   - On-axis-normalised magnitude `PatternRecord` (via
     `system/compatibility.make_fingerprint` → `system/angular_match.PatternRecord`), band
     `[700, 1600] Hz`, stored samples only, `system/angular_match.level_mismatch` with its default
     log2-frequency trapezoid and angle-interval trapezoid weights, `min_freqs=3`.
   - Report `e_level_db`, `e_level_db2`, `n_freqs`, `n_dirs`, `band_hz`, `null_fraction`,
     `accepted`, `reasons`. `E_level` is **shape-only**: it removes each pattern's own on-axis
     level. The separate `on_axis_level_delta_db` (10in minus 12in at each evaluated frequency) is
     reported but labelled `not_a_sensitivity` because the drive is unit acceleration, not a motor.
   - The horn channel's E_level(10in,12in) is reported as a **control** (same horn, same nominal
     placement; only the cabinet cutout/cone differs). A non-zero control is a confound flag, not a
     correction.
3. **Horn + cone raw sum at a declared cone velocity, LR4 900 Hz.**
   - `system/dsp.filter_bank` with `DspPoint(crossover_type="LR4", xo_hz=900.0,
     gain_db_woofer=0.0, gain_db_horn=0.0, relative_delay_ms=0.0, polarity_woofer=+1.0,
     peq_bands_woofer=())`; `system/combine.combine`.
   - Declared cone velocity: horn input = 1.0 m/s; `v_cone = |p_horn(f_x)| / |p_cone(f_x)|` at the
     stored frequency nearest 900 Hz on axis (±1/24 octave; expected 897.97 Hz). This is a
     **level-match-at-crossover declaration**, not a driver sensitivity and not a real motor.
   - Report `v_cone_mps`, `v_cone_rule="on_axis_level_match_at_xo"`, `evaluated_xo_hz`.
   - **Raw on-axis ripple**: peak-to-peak of `20 log10 |p_total|` at 0° over the stored samples in
     `[900/√2, 900√2]`; raw only, no null mask, sample list reported.
   - **Declared secondary diagnostic**: the same sum with `polarity_woofer=-1.0` (0 ms, 0 dB), also
     raw and unmasked. This is a declared polarity pair, **not** a polarity search or delay
     optimization.
   - **Vertical cancellation p90**: same definition as section 1.3 over the V plane.
   - **Balloon diagnostic**: canonical balloon fields summed with the same DSP/levels; weights from
     the actual `balloon_dirs` by `sin(theta)` solid angle (theta rings derived from the stored
     vectors, **not** equal-area defaults); report total DI-like
     `10 log10(|p_axis|² / mean_sphere |p|²)` at the evaluated 900 Hz and as a band mean. If the
     balloon is absent, this sub-row is `PHASE_UNAVAILABLE`; the cut rows still stand.
4. **Labels on every row** (tables and JSON): `case_class=fixed_pose_control`,
   `absolute_spl=false`, `mode=M`, `fidelity=INSTALLED_EXTERIOR_BEM`, `distance_m=10.0`,
   `system_objective_version=1`, `diagnostic=D-20`, `matched_variant=true`,
   `not_a_driver_swap=true`, `not_a_sensitivity=true`, `not_a_winner=true`, `raw_primary=true`.
   The report is ordered by FAV id only; no metric ranking and no winner.

### 6.3 Frozen refusals

- Missing/renamed case, wrong design hash, mesh-sha mismatch, wrong box/EPW/distance/grid:
  `REFUSED: CASE_IDENTITY`.
- Missing complex field or magnitude-only input: `PHASE_UNAVAILABLE` for that row.
- Sparse/incompatible E_level band (<3 stored samples) or width request with no sample within
  ±1/24 octave: `REFUSED: SPARSE`; never interpolate.
- Balloon missing: `PHASE_UNAVAILABLE` for the balloon sub-row only.
- Any refusal is recorded verbatim in `FREE_MATCHED_10_12.md` and the JSON; it is not dropped.

## 7. Output and evidence rules

All artifacts of this block live under `docs/evidence/sys_block_2026-12-11/`. The free diagnostic
writes `FREE_MATCHED_10_12.md` and `FREE_MATCHED_10_12.json`. The GPU block's later readout writes
J1–J8 evidence files under the same directory. Every quoted number carries its gate/job id, its
labels and its artifact locator. No result may be quoted from a masked-only value, a sparse window,
an absolute-SPL implication, or a single-velocity sum called a speaker.
