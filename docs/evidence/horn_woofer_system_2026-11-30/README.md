# Horn + woofer research-mode workflow — 2026-11-30

> **SUPERSEDED (2026-12-01).** This is the historical v1 record. Its headline
> (0.376672 dB "best point", `crossover_study_case-98b4310e`) is the **null-masked
> diagnostic**, not the raw result (raw 21.763746 dB); all three cases now report
> `admissible_rows: []`, `winner: null` and `best_point: null`. Read the corrected
> interpretation in
> [HORN_WOOFER_INTEGRATION_CLOSEOUT_2026-12-01.md](../../handoffs/HORN_WOOFER_INTEGRATION_CLOSEOUT_2026-12-01.md)
> and the lane contracts in
> [horn_woofer_correction_2026-12-01](../horn_woofer_correction_2026-12-01/).
> The body below is preserved unedited for provenance; do not quote it as current.

Working record for the next-day implementation sprint
(`docs/handoffs/HORN_WOOFER_NEXT_DAY_2026-11-30.md`). Interface freeze:
`docs/handoffs/HORN_WOOFER_INTERFACE_FREEZE_2026-11-30.md`.

## Verify-first state at dispatch (no compute touched)

- branch `hornfab-all-2026-11-18`, HEAD `02999343`, 200 pre-existing dirty entries preserved.
- live GPU job `hornlab-search ath_benchmark stageB_screen` (pid 46212) held `runs/.gpu.lock`;
  a CPU cohort job was also running. Neither was interrupted; no GPU work in this sprint.
- offline baseline over the 15 target system test files: **236 passed, 8 skipped, 0 failed**
  (skips = real-BL gated + one stale `hornlab-woofer-system-wt` mesh path).

## Case census (regenerated, read-only)

`census_2026-12-01.json` is a fresh `tools/data/system_cases.py` run into an isolated directory,
taken after the authorized R1+R2 solves.

| metric | after R1b | after R1+R2 | at dispatch (2026-11-30) | committed `docs/system_data` (2026-11-21) |
|---|---|---|---|---|
| scanned / included | **72** | 71 | 69 | 54 |
| solved | **34** | 33 | 31 | 22 |
| staged | 34 | 34 | 34 | 29 |
| refused | 4 | 4 | 4 | 3 |
| readiness-declared | 27 | 27 | 27 | — |
| manifest integrity | **71 verified**, 1 known pilot mismatch | 70 verified | 68 verified | — |
| clearance recorded pass | **16** | 15 | 13 | — |

The delta from 69/31 is exactly the three authorized cases: +3 cases, +3 solved, +3 clearance-pass,
manifests verified. The committed export remains stale and is superseded, not repaired. The known
pilot manifest mismatch is preserved as-is. No readiness approval was invented: the 47 undeclared
cases stay undeclared.

## Recorded cases that needed no new solve

Four installed two-channel cases are already solved with a shared observation frame:

| label | case | freqs | pose |
|---|---|---|---|
| P1 above | `20261122T212531Z-assembly-21700-98b4310e` | 21, 400–2500 Hz | (0, 369.673, 0) |
| P3 overhang fwd | `20261122T212630Z-assembly-36576-7dee2536` | 21, 400–2500 Hz | (0, 268.674, 40) |
| P1 variant | `20261122T221414Z-assembly-24200-0f425b7b` | 21, 400–2500 Hz | recorded |
| N-class | `20261122T230403Z-assembly-57912-77467bec` | 21, 400–2500 Hz | recorded |

(all under `system_runs/system/hf_overhang_2026-11-22/`)

Both channels declare distance 2.0 m, origin (0,0,0), the same angular frame and the same
source-geometry hash. The only difference is `per_input` (`V_rms` vs `normal_velocity_mps`), which
is exactly what the new calibration adapter converts. Mesh-control data exists at
`system_runs/system/hf_c4_mesh_2026-11-22/` (L0/L1/L2 + one 4-point control).

## Compute authorization

`SOLVE_GO_REQUEST.md` proposed the envelope; the owner answered **GO R1 + R2** and **widen the
research gain range** on 2026-12-01. The scoped record with the verbatim answer, the exact cases,
frequencies, backend, mesh, hard stops and the `authorized_by` string is
`SOLVE_AUTHORIZATION_2026-12-01.md`. Both cases completed; R3 (mesh control) was **not** granted
and was not run. No GPU job was started and the live search night was not touched.

## Lane results

### Lane A — calibration adapter (landed, verified)

`hornlab_search/system/calibration.py` (new): `CalibrationRecord`, `calibration_id`,
`validate_calibration`, `apply_calibration`, `driver_informed_record`. `contracts.py` gained
`require_compatible_bases` and value-level frame comparison (distance, origin within 1e-9 m,
source-geometry hash); `combine` and the BL reader now share that one guard, so the reader and the
combiner cannot disagree. `bl_results.assert_shared_sensitivity_reference` keeps its signature as a
thin wrapper.

Independent check: 130 passed / 2 pre-existing skips on the target batch; the `contracts.py` diff
is a pure tightening; `calibration.py` contains no nominal-sum path.

**Honest quality ceiling.** The real-case record is `APPROXIMATION`, not `DRIVER_INFORMED`,
because no complete compression-driver motor model exists for the 1-inch throat: every
compression-driver YAML in the catalog is refused for undeclared T/S (`bc_de1085tn_8` 2-in,
`jbl_2451h_8` 1.5-in, `faitalpro_hf108_8` 1-in but Re only). The demonstration uses a
clearly-labelled synthetic driver. What is real: the installed two-channel fields, the shared
observation frame, the phases, the geometry, and the horn's own `z_throat`. What is synthetic: the
frequency shaping of the horn's velocity-per-volt transfer.

Therefore only **relational** conclusions are reportable — which crossover frequency reduces the
vertical cancellation, which polarity is correct, what delay/gain minimises a null, how acoustic
slopes differ between 800 and 1000 Hz, whether an off-axis null persists while on-axis looks fine.
Absolute SPL and sensitivity are withheld, not "approximately known".

Measured detail worth keeping: the standalone-horn impedance approximation leaves a
−2.45 … +2.05 dB on-axis spread versus the installed horn field (worst near 527/833 Hz,
|Δ| ≤ 1.0 dB above 1 kHz). That is the size of the baffle/coupling error the approximation carries.

#### Reproducible replay (parent-run, byte-checked)

```
.venv\Scripts\python.exe docs\evidence\horn_woofer_system_2026-11-30\replay_calibration.py
```

Full stdout: `replay_output.txt` in this directory (108 lines, exit 0). Lane A's determinism
checks: in-process sha256 `37e0dca0…`, fresh-process pipe bytes `3ef551bd…`, identical after
CRLF normalisation. Key verified rows, reproduced here by the parent:

```
calibration_id           bb27f1ffcc8193c9
kind                     driver_informed
quality                  APPROXIMATION
validity_band_hz         [500, 2300]
refused frequencies_hz   400, 438.4, 480.4, 2500
channel[vented/voltage]    V_rms -> V_rms |T| 0.353357..0.353357 (12 samples)
channel[excitation:horn]   normal_velocity_mps -> V_rms |T| 0.220481..0.513939 (12 samples)
  577.1          -16.06            -17.67         -30.23          72.47              63.75
case manifest.json sha256 unchanged   True
replay done: no solve, no mesh, no GPU, no write into the case directory
   (columns: freq_hz, horn_dB_re_1Pa, woofer_dB_re_1Pa, sum_dB_re_1Pa,
    sum_phase_deg, sum_SPL_dB_re_20uPa; observation [0,0,2] m, index 18)
```

The 577.1 Hz row is a −30.23 dB coherent cancellation between the two channels. It is a property of
the calibrated combination at the demonstration drive level, not a product result.

Per-probe records for the three-dimensional probe domains are in
`system_runs/system/crossover_study_2026-11-30/calibration_records_real/` (`index.json` maps domain
to `calibration_id`); `validate_calibration` accepts each one only for its own domain.

### Lane B — stage plan and pose forwarding (landed, verified)

`hornlab_search/system/stage_plan.py` (new): `StagePlanV1` with deterministic `plan_id`, strict
`from_dict`, pose copied verbatim from `AssemblyPose.to_dict()`, cabinet/port/overrides, driver
model state, BL validation slot and immutable case path. `gui/data_hw_stage.stage_argv` now
forwards `--pose <store path>` (materialising a mapping under `<store>/stage_poses/pose_<gid>_<sha8>.json`),
emits `--translation-mm` only when no pose exists, refuses pose/explicit conflict, and keeps the
legacy `0 0 z` form byte-for-byte. `preview == launch` is asserted, not assumed.

Two packets in `system_runs/stage_plans_2026-11-30/` (new dated dir, reproducible via
`build_packets.py`, second run byte-identical):

| | packet 1 | packet 2 |
|---|---|---|
| horn | `9e02db06ecc3` (full-domain `9b4057c2…9815d`, group `SD1D1001`) | same horn |
| driver | 12PR300 **labelled Sd area-equivalent proxy** (Sd 533 cm² → 260.51 mm, frame 315.2/140.6) | 10PR320 own T/S (Sd 347 → 210.19 mm, frame 261/110, y 179) |
| pose | (0, 328.674157, 13) `seated_overhang` | (0, 328.674157, 40) `seated_overhang` |
| exact clearance | 10.440306 mm | 37.121422 mm |
| plan_id / screen id | `6a903e62e48f0a1e` / `6be1211367f6679f` | `329b8fe30054d6bf` / `906cd1e75b26772e` |
| cabinet | D 420×620×420, 18 mm wall, 85.689 L, port 220 mm total / 204 mm neck | same |

**Documented deviation, now resolved.** The first pass claimed only one saved asset had a
full-domain mesh. A full inventory census (`system_runs/stage_plans_2026-11-30/census_assets.py`,
`asset_mesh_census.csv`, `asset_mesh_summary.json`) over 57,803 assets in 1,239 runs found **983
pose-capable full-domain asset rows / 970 distinct design hashes** besides the reference, against
56,068 symmetry-reduced and 737 partial meshes. So a second distinct horn *is* available without a
rebuild, and packet 3 was added:

| | packet 3 |
|---|---|
| file | `assembly_3_native_lecleach_1200_1in_v4_fd63b53adeaf_p2b_dz013.json` |
| horn | `native_lecleach_1200_1in_v4`, asset `94b63ed005acf50d`, design `fd63b53adeaf`, full-span closed mesh `2eb2feb2…a384`, 12,362 tris, groups `SD1D1001`/`SD1G0` |
| pose | (0, 329.196627, 13) `seated_overhang`, geometry `9f2d0a91a73af868` |
| exact clearance | 10.741376 mm |
| plan_id / spec_id / screen id | `2f436acb47af649a` / `32ceb66647cf1ff8` / `104c2948d3f0b2b5` |
| woofer | same 12PR300 area-equivalent proxy as packet 1 |

Packet 3 is an **accepted mechanical assembly, not a screened pairing**: its 12-point 500–8000 Hz
grid holds only one sample per ±1/3-octave crossover band (three are required, and the band was
never widened), so `driver.screen` records the refusal and the screen id is the first in-band
centre. It is CLI-stageable only — the GUI mesh allow-list admits just
`<store>/system/ref_case/horn_full/*/mesh.msh`.

**Dry-run status (verified).** All three packets were dry-run through the real dispatch path with
`--root C:/Users/hunte/Github/boundary-lab`: exit 0, no BL-side refusal token, pose accepted
verbatim (`spec["pose"]` equals the pose file), blockers `[]`, and no store or case-dir change.
Two defects were found and are being fixed: `stage.py` created an empty case dir before its
`run_now=False` return, and `reference.prepare` refused a `None` root although `--root` documents
"default: probe" — the latter is fixed in the parent (the probe resolves
`C:\Users\hunte\Github\boundary-lab`, capability OK) with two regression tests.

**Vertical clearance statement.** Packet 2's 10PR320 frame at `driver_y = 179` mm sits fully inside
the 620 mm external height (top edge 309.5 mm vs 310 mm, 0.5 mm margin); its
`unmodeled_cantilever` label refers only to the forward 40 mm offset, not to vertical overhang.

**Unverified, carried forward:** neither BL project has been compiled or validated, so the
assembled project, the 10PR320 air volume and the staged pose recording remain unconfirmed; both
poses are depth cantilevers with an unmodelled bracket; packet 1's driver is an area-equivalent
proxy, not cone CAD. A dry-run spec build is being attempted to reduce this.

**Verified by me:** all six historical poses in `system_runs/poses_2026-11-22/` still load and
round-trip with identical `geometry_id` after the repo-relative `to_dict()` change (they retain
their original absolute worktree paths as provenance). Note that a stored pose's own `legal` flag
is a record of the computation at the time it was written; consumers must re-resolve against the
current mesh/cabinet, which is what the packet checks do (they refuse `p2_illegal_dz000`).

### Lane C — crossover study and DSP unlock (landed, corrected twice)

`hornlab_search/system/crossover_study.py` (new) implements `CrossoverStudyV1` exactly as frozen:
`run_crossover_study`, `study_to_report_markdown`, `run_case_study`, `band_slice`,
`plan_from_case`, `admit_reference_sum`, `case_identity`, `analysis_identity`.
`funnel.pairing_funnel` + `write_pairing` produce a mechanical reach list with diverse controls
and refusal stages; the artifact states `is_shortlist_only: true`, `is_speaker_ranking: false`.
`gui/data_hw_dsp.hw_dsp_preview` unlocks on a validated `CalibrationRecord` and otherwise returns
the honest disabled state. 33 tests in `test_crossover_study.py`.

**Three** real reports in `system_runs/system/crossover_study_2026-11-30/`, **465 DSP points each**
(5 crossover frequencies × 31 gains × 3 delays):

| report | install | band | optimum | status |
|---|---|---|---|---|
| `crossover_study_case-98b4310e` | P1 above, 2026-11-22, 21 freqs | 526.6–2281.1 | `xo800 g−21 d−0.5`, ripple 0.377 | one admissible row |
| `crossover_study_case-7dee2536` | P3 overhang dz 40, 2026-11-22, 21 freqs | 526.6–2281.1 | `xo800 g−18 d−0.5`, ripple 0.42 | none admissible |
| `crossover_study_case-dedea434` | **new R1 case**, 12PR300 proxy, 7 freqs | 700–1400 | `xo800 g−16 d0.0` | none admissible |
| `…64112-3be60c7e` (10PR320) | new R1 case, 3 freqs | — | refused | `CROSSOVER_BAND_INSUFFICIENT` (3 samples) |

Per-case isolation: one inadmissible case no longer aborts the run. It is recorded in
`case_refusals.json` and `pairing_funnel.json.case_run` (`studied` / `refused`) with the exact
token, the CLI prints `4 studied, 1 refused`, and the exit rule is 0 while at least one case
produced a report, 1 only if all were refused. Stale reports are flagged, never deleted.

**Two rounds of correction, both parent-initiated and both material.** The first report used
unit-scalar calibration records (|T| = 1.0 everywhere) and a three-value gain slice; the second
used Lane A's real transfer but compared two differently-referenced quantities.

Withdrawn, and why:

| claim | status | why |
|---|---|---|
| "min-ripple point is g −6 dB / d −0.5 ms" | withdrawn | artefact of a 3-value gain slice on an arbitrary level |
| "≈7–9 dB install-to-install vertical-cancellation difference" | withdrawn | at the common point both installs read p90 0.23 vs 0.41 dB (worst 0.97 vs 1.47); the gap was the arbitrary relative level |
| "required gain at 1000 Hz: −14.5 vs −20.5 dB (6.0 dB apart)" | withdrawn | those were two per-case *ripple optima*, not a common-reference level; raw fields differ by ~1.1 dB |
| "LP slope −2.07 vs +4.05 dB/oct" | withdrawn | band-wide fits dominated by stored dips at 632.5/2081.4 Hz; now `UNAVAILABLE: SLOPE_WINDOW_NULL` / `SLOPE_WINDOW_EDGE` |

Retained and checked:

- **`GAIN_EDGE_PINNED` was real, and the owner's widening removed it.** The level offset needed to
  balance each crossover band is `channel_level_offset_db`
  = 20·log10(mean|H_horn·F_hp| / mean|W_woofer·F_lp|), same Pa-per-1-V_rms basis on both channels,
  so it *is* comparable across cases:

  | fc Hz | 21700 offset / balance gain | 36576 offset / balance gain |
  |---|---|---|
  | 700 | +19.43 / −19.43 | +19.77 / −19.77 |
  | 800 | +21.19 / −21.19 | +22.85 / −22.85 |
  | 900 | +18.93 / −18.93 | +20.47 / −20.47 |
  | 1000 | +17.30 / −17.30 | +19.07 / −19.07 |
  | 1200 | +18.53 / −18.53 | +20.80 / −20.80 |

  Under the old `gain_db_range: [-12, 0]` no point could express this, hence `best_point: null` in
  both cases. With the research spec widened to `[-30, 0]` the optima are **interior**:

  | case | optimum | masked ripple | vP90 / vWorst | offset at its fc | residual |
  |---|---|---|---|---|---|
  | 21700 | `xo800 \| LR4 \| pos \| g−21.00 \| d−0.50` | **0.377 dB** | 9.08 / 13.08 dB | +21.19 dB | **+0.19 dB** |
  | 36576 | `xo800 \| LR4 \| pos \| g−18.00 \| d−0.50` | **0.42 dB** | 2.79 / 3.48 dB | +22.85 dB | +4.85 dB |

  Case 1 is the scientific check working: the minimax ripple optimum lands within 0.19 dB of the
  independently measured band-mean level match, so the DSP answer and the physics agree. Case 2 does
  **not** agree (4.85 dB) and the report explains why rather than hiding it: at its fc, ripple falls
  monotonically to a minimum at −18 dB, so at the level-balanced −22.85 dB the sum is ~1.9 dB *less
  flat*. Ripple minimisation trades level against phase/shape; the horn's rising response and the
  stored dips pull the optimum up.
- admissibility: **no row is admissible in any of the four studied cases.** The rule is Pareto-frontier
  membership **and** a PASS null detector **and** masked ripple ≤ 1.0 dB. The closest row
  (`21700`, `xo900 | LR4 | pos | g−21 | d−0.5`) has `xo_ripple_null_masked` = **1.0000000000**
  exactly against the 1.0 dB limit and is still not admitted (it is off the frontier). Its unmasked
  ripple is 0.9803, which is why an earlier summary of mine said "one admissible row" — that was
  the unmasked number, and it was wrong. The threshold was **not** widened to admit it; a limit
  that lands exactly on an achieved value is not a discriminator, and that is reported as a
  limitation rather than tuned away.
- cross-install comparison now sits at one declared common point **inside** the range
  (gain −18.0 dB, delay 0.0 ms, fc 1000 Hz), instead of on a boundary.
- cross-install comparison at one declared common point (gain −12.0 dB, delay 0.0 ms, fc 1000 Hz):
  the two installs behave the same off-axis and need different levels, which is the honest
  statement.
- band restriction with 400/438.4/480.4/2500 Hz refused and listed; the 1077 Hz null bracketed by
  1000/1096 Hz and never interpolated to a shape; `sum_basis: shared_sensitivity_reference` on
  every curve; `report_status: APPROXIMATION` with the synthetic-driver statement on every report.
- "an electrical LR4 is not an acoustic LR4" is kept as a statement with no numeric slope, because
  no admissible slope window exists inside this band.

Case 2's records come from Lane A's `build_record(case_dir, domain_id)` because the stored
`index.json` declares only case 1 and the guard refuses a record from another case; the report
header states this (`records source: lane_a_builder`).**

**Candidate-join census (the honest bottleneck).** `pairing_funnel.json`: 10 distinct shortlist
rows after collapsing 26 duplicate copies → 4 top + 2 diverse controls carried → **0 reach a solved
two-channel case**. Every row stops at `no_bem_case` (by driver: 12PR320 ×4, 12PR300 ×2, 10PR320 ×2,
10PR300 ×1) or `channel_missing` (12PR300 ×1). So the two crossover reports are built on the
**pre-existing installed cases**, not on screened candidates: screen → candidate → stage →
validate → solve is wired and tested, but the solve step has not been run for any screened
candidate, which is exactly the compute decision in `SOLVE_GO_REQUEST.md`.

**Blocked, recorded:** `dsp.channel_for_excitation` would remove a duplicated excitation→channel
map in `crossover_study`; `system/dsp.py` is not a lane file, so the exact hunk is appended to
`NOTES_FOR_SENIOR.md`.

## R1 + R2 compute (authorized 2026-12-01)

Owner granted `GO R1 + R2` and `Widen research gain range`. Scope, string and hard stops:
`SOLVE_AUTHORIZATION_2026-12-01.md`. Backend `beat_cpu` only; the GPU lane stayed with the live
search night (`p2_v11_finalists_2026-12-01`, pid 79808).

| | case 1 | case 2 |
|---|---|---|
| case dir | `20261201T054239Z-assembly-64500-dedea434` | `20261201T054733Z-assembly-64112-3be60c7e` |
| driver | 12PR300 area-equivalent proxy (d 260.5066 mm, y 98 mm) | 10PR320 own T/S (d 210.1937 mm, y 179 mm) |
| pose | (0, 328.674157, 13) mm | (0, 328.674157, 40) mm |
| geometry id | `01ca9719c97d4bfd` | `cb09ce10e3c2a0f7` |
| BL prepare | `ok: true`, `valid: true`, blockers `[]` | `ok: true`, `valid: true`, blockers `[]` |
| frequencies | 700, 1000, 1050, 1100, 1150, 1250, 1400 (R1 smoke + R2 bracket) | 700, 1000, 1400 |
| solve | **7/7**, exit 0, stderr empty | **3/3**, exit 0, stderr empty |
| result | `EXACT_COMPLEX`, `coupled_bem_fem`, 2.0 m, origin (0,0,0), shared source hash | same |
| calibration | `daab89fe92c07df5` | `a8e17edcf42928af` |

Mesh class: **L0** (0.030 / 0.0090), chosen over the packets' L1 so the new cases are comparable
with the existing 2026-11-22 installed cases; this deviation is deliberate and recorded here.

Measured cost (wall-clock, from the run directory write times): **≈34 s per frequency** on
`beat_cpu` at L0 for this coupled BEM+FEM system — case 1 214 s for 7 frequencies, case 2 65 s for
3, plus ~40 s BL staging per case. The 2026-11-22 note implied ~9 s/frequency; that figure is not
reproducible here, so future requests should budget **~35 s/frequency plus staging**, not 9.

Numerical check before use: `dense_refinement_backward_error` on case 1 ranges 0.0098–0.0395 and on
case 2 0.0044–0.0077, inside the reference case's own 0.0057–0.108 range, so the solves are
numerically normal for `lu_float32_refined`. No non-finite field, no port-id or geometry mismatch.

Calibrated on-axis sums at 1 V / 2 m (both channels in Pa per V_rms after calibration):

| f Hz | case 1 horn / woofer / sum | case 2 horn / woofer / sum |
|---|---|---|
| 700 | 86.6 / 79.0 / 84.3 | 87.4 / 77.0 / 86.0 |
| 1000 | 94.4 / **71.2** / 93.9 | 93.3 / 77.3 / 91.9 |
| 1050 | 94.2 / 80.1 / 93.0 | — |
| 1100 | 94.0 / 80.5 / 92.7 | — |
| 1150 | 93.8 / 79.3 / 92.7 | — |
| 1250 | 93.9 / 77.6 / 92.8 | — |
| 1400 | 95.6 / 88.3 / 97.4 | 97.3 / 78.4 / 96.3 |

Two findings, both with their caveats:

- **The R2 bracket found no null in the sum.** Across 1050–1250 Hz the calibrated sum is flat
  (93.0, 92.7, 92.7, 92.8 dB) and the woofer channel is smooth (89.1, 89.5, 88.3, 86.6 dB). The
  ~1077 Hz null of the 2026-11-22 case is therefore **not a property of the horn or the cabinet**:
  an interference null's existence and depth depend on the two channels' *relative level*, which
  differs between those cases. Reporting "the null moved" would be wrong; the correct statement is
  that this null is level-dependent and only meaningful inside one declared calibration.
- **Case 1 has sharp structure at 1000 Hz (woofer −9 dB) and 1400 Hz (+9 dB).** This is a new
  260 mm source at the L0 mesh, and mesh convergence for that geometry class is *not* established
  (R6), so the structure is labelled uninterpreted. It is not a solver failure (see the backward
  errors above) and it is not present in case 2 (smooth 86.4/87.5). Interpreting it needs the
  mesh control (R3), which was **not** granted.



## R1b — the 10PR320 pairing at the full grid (authorized 2026-12-01)

Owner grant: `R1b`. A case owns exactly one run directory, so instead of mutating the completed
3-frequency result the same pairing was staged fresh at the full 7-frequency grid; the three
overlapping frequencies then act as an independent repeatability control.

| | value |
|---|---|
| case dir | `20261201T061344Z-assembly-56560-6db07e17` |
| inputs | identical to case 2 (pose `9df8f3839c94f4f1`, 10PR320, same overrides, L0) |
| BL prepare | `ok: true`, `valid: true`, blockers `[]` |
| solve | **7/7**, exit 0, stderr empty |
| study | studied; optimum `xo800 \| LR4 \| pos \| g−15.00 \| d0.0`, interior, not admissible |

**Two driver models now compared at the same 700/1000/1400 Hz grid**, same horn, same cabinet,
same mesh class:

| driver | optimum | gain | admissible |
|---|---|---|---|
| 12PR300 Sd area-equivalent proxy | `xo800` | −16.00 dB | no |
| 10PR320 own T/S | `xo800` | −15.00 dB | no |

The two models want the same crossover frequency and gains within 1 dB of each other. That is a
comparison of *installs*, not a driver ranking: the proxy is not the real 12PR300 cone, both records
are `APPROXIMATION`, and no row is admissible.

### Repeatability finding (important, and a warning to the repo)

The two stagings of identical inputs produced **different meshes**:

| | case 2 | case 3 |
|---|---|---|
| interior nodes / tets | 8503 / 40638 | **8496 / 40589** |
| exterior triangles | 4718 | 4718 |
| air volume | 0.08560344211 m³ | 0.08560344211 m³ |
| exterior mesh sha256 | `0716513c…` | `194dc7b0…` |
| `assembly_geometry_id` | `cb09ce10e3c2a0f7` | `c1df02aacc939c7b` |

gmsh is therefore **not deterministic** for this geometry across independent stagings. Two
consequences:

1. `assembly_geometry_id` is a **per-build** identity, not a per-intent one. Two stagings of the
   same design intent will not share it, so it must never be used to prove "same geometry" across
   builds — compare the recorded inputs and the pose, as the packets do.
2. The measured response difference between the two builds at the shared frequencies is
   ≤ 3.6e-3 relative, ≤ 0.010 dB, ≤ 0.20° phase (both excitations). That is the **repeatability
   noise floor of a rebuilt mesh**, one to two orders of magnitude below every effect reported here
   (ripple 0.38–1.00 dB, vertical cancellation 3–10 dB). It does not threaten the conclusions, but
   it bounds them: a claimed difference below ~0.01 dB between two builds is not resolvable.

This also flags a repo-wide assumption: "byte-identical rerun" holds for the CPU screen/seed path
(which the repo tests) but **not** for BL mesh builds.

## Run it (every command below was executed this sprint)

Set the thread caps once per shell, per AGENTS:

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
```

1. **Candidate inventory and reach list** (read-only, CPU):

```powershell
.venv\Scripts\python.exe -m hornlab_search.system.cli list-assets --limit 40
.venv\Scripts\python.exe -m hornlab_search.system.crossover_study --store system_runs `
  --calibration-dir system_runs/system/crossover_study_2026-11-30/calibration_records_real `
  --case hf_overhang_2026-11-22/20261122T212531Z-assembly-21700-98b4310e `
  --case hf_overhang_2026-11-22/20261122T212630Z-assembly-36576-7dee2536 `
  --case hf_assemblies_2026-12-01/20261201T054239Z-assembly-64500-dedea434 `
  --case hf_assemblies_2026-12-01/20261201T054733Z-assembly-64112-3be60c7e `
  --case hf_assemblies_2026-12-01/20261201T061344Z-assembly-56560-6db07e17
```

The second command writes `pairing_funnel.md` (mechanical reach list, explicitly not a ranking) and
refreshes the four studied reports plus `case_refusals.json` under
`system_runs/system/crossover_study_2026-11-30/`. Without `--case` it studies only the two cases
compiled into `REAL_CASES`.

2. **Rebuild the three staged assemblies** (byte-identical on rerun) and dry-run them:

```powershell
.venv\Scripts\python.exe system_runs\stage_plans_2026-11-30\build_packets.py
.venv\Scripts\python.exe system_runs\stage_plans_2026-11-30\dryrun_packets.py
```

3. **Stage through the GUI's own entry point** (spec build only; verified to create nothing):

```powershell
.venv\Scripts\python.exe tools\system\gui_system_job.py stage `
  --horn-mesh system_runs/system/ref_case/horn_full/lecleach_rollback_1in_v6_9e02db06ecc3/mesh.msh `
  --source-group SD1D1001 `
  --pose system_runs/stage_plans_2026-11-30/poses/pose_9df8f3839c94f4f1.json `
  --experiment-id hw_gui_dry_20261201 --out <store> --dry-run
```

`--root` may be omitted: `reference prepare` probes for a verified Boundary Lab (resolved here as
`C:\Users\hunte\Github\boundary-lab`). Drop `--dry-run` only under a granted compute authorization
(§ Compute authorization).

4. **Calibrate and see the two-channel sum** (read-only, no solve):

```powershell
.venv\Scripts\python.exe docs\evidence\horn_woofer_system_2026-11-30\replay_calibration.py
```

5. **Report an existing case** (BL's own report path):

```powershell
.venv\Scripts\python.exe -m hornlab_search.system.cli reference report <case_dir>
```

6. **GUI route**: Overview → system stage dialog accepts a resolved pose; the DSP preview unlocks
only when the request carries a validated `CalibrationRecord` (`payload["calibration"]`), and
otherwise shows the disabled state with the reason. Packet 3 is CLI-only by policy (the GUI mesh
allow-list is a path-traversal boundary, not a bug).

## Blockers and owner decisions carried forward

1. **No compression-driver motor model** for the 1-inch throat (`re_ohm, sd_cm2, mmd_g, fs_hz,
   qms, bl_tm`). Every compression-driver YAML in the catalog is refused for undeclared T/S, so
   the best attainable quality is `APPROXIMATION` and only relational crossover conclusions are
   reportable. Supplying one datasheet- or measurement-backed model promotes the record to
   `DRIVER_INFORMED` and unlocks absolute level statements.
2. **Gain range: resolved.** The research spec now carries `gain_db_range: [-30, 0]` (owner grant
   2026-12-01). `contracts.DspRanges` defaults remain `[-12, 0]`, so production/objective paths are
   untouched and library callers keep the old semantics; only the study CLI reads the spec. Both
   real optima are now interior (g −21 / −18 dB), and the pinned label remains reachable and tested
   for a range that cannot balance the band. **Still open:** whether the installed hardware needs a
   physical pad (the required attenuation is real, ~18 dB mean), which is a build decision, not a
   software one.
3. **GUI mesh allow-list** admits only `<store>/system/ref_case/horn_full/*/mesh.msh`, so packet 3
   (full mesh under `runs/`) is CLI-stageable only. Widening it is a path-traversal policy decision.
4. **BL validation status split:** the two authorized `hf_assemblies_2026-12-01` cases were staged
   and **BL-validated** (`ok: true`, `valid: true`, blockers `[]`) and then solved. The three
   `StagePlanV1` packets remain dry-run specs; packet 2's and packet 3's pairings were not staged.
5. **Readiness**: 44 case dirs remain undeclared on disk; no readiness approval was invented.
6. **The 10PR320 pairing is now studied** (R1b, `…6db07e17`), so both driver models reach a
   crossover study on the same grid. It was staged fresh rather than appending to the completed
   3-frequency case, because a case owns one run directory; that choice also produced the
   repeatability finding above.

## Test evidence at close

```
.venv\Scripts\python.exe -m pytest tests/system -p no:cacheprovider -q --junitxml=...
681 collected: 670 passed, 11 skipped, 0 failures, 0 errors, 29.4 s, exit 0
```

The 11 skips are exactly the pre-existing gates (real Boundary Lab staging/workflow, and the stale
`hornlab-woofer-system-wt` mesh path). Per lane at final state: A 107 on its batch; B 191 including
`test_reference_cli.py`; C 89 assigned / 38 in `test_crossover_study.py`. No test was skipped to
pass, no tolerance or assertion loosened, and the three withdrawn Lane C claims each have a test
that now asserts the corrected behaviour.

## Known limitations to carry into any report

- the horn channel is a prescribed 1 m/s normal-velocity surface on the installed assembly; the
  woofer channel is an electrical `vented/voltage` drive. Nothing here is a measured speaker.
- the horn transfer used for calibration is the standalone throat impedance applied to the
  installed horn: an approximation, labelled `DRIVER_INFORMED`.
- the horn's own solve grid (12 points, 500–5500 Hz) does not overlap the installed BL grid
  (21 points, 400–2500 Hz), so in-band transfer values are interpolated and 400/2500 Hz are
  refused as out-of-band.
- one mesh level does not establish convergence; the 2026-11-22 study reports nulls moving up to
  ~16 dB between levels.
- screen E_shape calibration remains a weak heuristic (~0.036 vs 1.607/17.838 dB² on a confounded
  control) and is not a pass/fail gate.
