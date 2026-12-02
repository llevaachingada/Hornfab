# Horn + woofer closeout — scientific correction and design-first GUI, 2026-12-01

Supersedes the favourable interpretation of `docs/evidence/horn_woofer_system_2026-11-30/README.md`
and the surface-report approach of `docs/handoffs/HORN_WOOFER_GUI_INTEGRATION_2026-12-01.md`.
Companion documents: `HORN_WOOFER_SCIENTIFIC_CORRECTION_2026-12-01.md` (backend spec),
`HORN_WOOFER_GUI_CORRECTION_2026-12-01.md` (GUI spec). Historical evidence is preserved; every
correction is additive.

Commits: `b9d5861e` (workbench), `cebf605b` (design workspace), plus this closeout's commit. All on
`hornfab-all-2026-11-18`, pushed.

## 1. What the correction changed, numerically

The v1 reports were not wrong about the physics they computed; they were wrong about which number was
the result, and two metric functions measured the wrong thing. Every figure below is from
`system_runs/system/crossover_study_2026-11-30/crossover_study_v2_*.json`.

| quantity | v1 report | v2 (corrected) | why it matters |
|---|---|---|---|
| P1 `xo800\|LR4\|pos\|g-21\|d-0.5` ripple | **0.376672 dB** (masked) | **raw 21.763746 dB**, masked 0.376672 | The headline number was the null-excluded diagnostic. 8 samples, 5 kept; 577.1/632.5/693.1 Hz removed. |
| P3 `xo800\|LR4\|pos\|g-18\|d-0.5` ripple | 0.419827 dB | **raw 14.261579 dB**, masked 0.419827 | Same error, second case. |
| dedea434 `xo800\|LR4\|pos\|g-16\|d0` | 0.732324 dB, "best point" | **raw 0.732324 but REFUSED** | 4 samples, coverage 0.138, no sample at XO, nearest 0.193 oct. Tokens: `XO_WINDOW_OUTSIDE_BAND, XO_WINDOW_TOO_SPARSE, XO_WINDOW_SKIRT_UNRESOLVED, XO_WINDOW_NO_SAMPLE_NEAR_FC, XO_WINDOW_GAP_UNRESOLVED, COMMON_BAND_GAP_UNRESOLVED, NULL_DETECTOR_SPARSE_IN_WINDOW`. |
| "acoustic" LP slope | +2.398 / +4.348 dB/oct | **woofer branch −22.7468 / −22.944 dB/oct**, sum tilt +2.3985 / +4.348 kept and relabelled | The old field was the summed-response tilt, not the filtered branch. |
| directivity step | 1.680 dB (raw levels) | **normalized −6.333 dB**; legacy value retained and marked superseded | The old step conflated spectral tilt with directivity. |
| seat variation | 7.913 dB (mean of means) | **worst 14.793 dB**, p50/p90/p95 + worst angle/frequency | Mean-of-means hid frequency-local cancellation. |
| EQ demand | clipped at cap | **uncapped 3.988 / feasible 3.0 / residual 0.988** | A clipped demand looked satisfiable. |
| null detector | `proves_absence` implied | worst direction = deepest dip; **`proves_absence: false`** on PASS and on sparse | Sign/selection defect fixed in the study layer. |
| admissibility | one row "admissible" (README) | **`admissible_rows: []`, `winner: null`, `best_point: null`** on all three cases | No case currently supports a winner claim. |

Determinism: two consecutive regenerations are byte-identical (`3B2C85…`, `8ABE9B…`, `B6545F…`).
The v1 files were not rewritten (`historic_file_rewritten: false`).

## 2. What landed in the backend

**Lane A — calibration scenarios** (`system/calibration.py`, additive; legacy payloads and record ids
unchanged — `bb27f1ffcc8193c9` still reproduces):
`CALIBRATION_SCENARIOS` = `RAW`, `GEOMETRY_NORMALIZED`, `SYNTHETIC_DRIVER_SCENARIO`,
`REAL_DRIVER_INFORMED`, `MEASURED_VALIDATED`; `ScenarioSpec` carrying `spl_policy`,
`allows_absolute_spl`, `must_not_display`; `scenario_sensitivity` (bounded gain/phase envelope, with
per-band spread); `installed_asset_identity` / `require_installed_asset_matches` with tokens
`CALIBRATION_INSTALLED_ASSET_MISMATCH` and `_UNVERIFIED`. 46 tests pass. GUI contract:
`docs/evidence/horn_woofer_correction_2026-12-01/API_lane_a.md`.

**Lane B — metrics v2** (`system/crossover_study.py`): raw primary / masked diagnostic split with the
exact masked list and coverage; admissibility with named tokens; `branch_slopes` separate from
`acoustic_slopes` (relabelled `TOTAL_RESPONSE_TILT`, `superseded_by`); normalized `D(θ,f)` directivity;
per-frequency `seat_variation` with worst angle; `eq_demand` uncapped/feasible/residual; audited null
detector (`proves_absence`); completeness-aware ranking with no winner when none; boundary flags on
both gain and delay; `delay_resolution` (0.5 ms @ 800 Hz = 144°) plus a bounded 0.02 ms diagnostic
refinement. 71 tests pass. GUI contract: `API_lane_b.md`.

**Lane C — geometry evidence audit** (`docs/evidence/horn_woofer_correction_2026-12-01/LANE_C_GEOMETRY_AUDIT.md`)
is the authority on what the stored geometry does and does not prove. Headlines:

- Packets 1 and 2 are faithfully staged **as intent**: `dedea434`/`64112` join packet 1/2 on horn mesh
  sha `9b4057c2…9815d`, `pose.geometry_id`, driver diameter/y, cabinet and port — **except mesh class**
  (L0 `0.03/0.009` delivered vs L1 `0.021/0.0063` declared) and, for packet 2, a 0.086 L net-volume
  difference. **No solved case carries a `candidate_id`/`plan_id`**; the join is values-only. Packet 3
  was never staged and its own screen refused it.
- `pose.clearance_mm` is the **required 3 mm floor, not the achieved gap** (achieved 10.44 / 37.12 /
  10.74 mm in `clearance.min_distance_m`). The GUI now labels them separately; the field name is a
  live consumer trap (recorded in `NOTES_FOR_SENIOR.md`).
- **The "driver A/B" is not a driver comparison.** Both solved cases use BL's default motor
  (`bl 8.0 / cms 4e-4 / le 5e-4 / mmd 0.035 / re 5.8 / rms 1.5`); the T/S never reaches BEM/FEM. They
  differ in moving area (1.5424×), vertical placement (+81 mm) and depth (+27 mm).
- **The 2 m reference is the cabinet centreline, not an acoustic axis**: 9.33° below the horn axis,
  6.09°/7.23° below the pair midpoint, and the sources arrive −0.368/−0.384 ms apart — more than one
  0.5 ms grid step, which is why a reported optimum is pinned at the scanned edge.
- Only **1000 Hz** of the C4 mesh ladder is converged (0.085 dB); 1100/1400/1600 spread 1.17/9.04/14.69
  dB and are non-monotone. There is no mesh control on the 86 L / 260.5 mm intent at all, so
  `dedea434`'s 1400 Hz feature is uninterpreted while its 1000 Hz dip is not (adjacent class).
- New from saved fields: the **port mouth radiates at 1400 Hz** in both builds, so no 1400 Hz
  explanation may omit the port; the 1000 Hz dip is not the port.
- Supported: "this installed assembly, at this pose/cabinet/port/mesh, produces this field", within
  each case's own grid, with L/R symmetry ≤0.01 dB and rebuild repeatability ≤0.036 dB / ≤0.53°.
  Not supported: any driver ranking, any symmetric-directivity reading of the 5-probe set, "2 m on
  axis" as a listening-axis claim, 0.5 ms time alignment, a piston model of the installed system,
  `D(θ)` at an on-axis-notched frequency, multi-horn optimisation.

## 3. What landed in the GUI

- **`#/hw` is a designs table** (`gui/data_hw_design.py`): 74 installed/staged designs with plain
  titles from the recorded mesh and driver YAML, variant from the resolved pose, actual solved band
  and sample count, artifact state, calibration scenario, per-row blocker and next action. 34 solved,
  4 analysed, 41 blocked. The seven-tick story and the "33 full solves" headline are gone.
- **No guessed identity.** A case that never recorded a driver says `model not recorded`; the
  area-equivalent diameter match is offered as a labelled suggestion (`Le Cleac'h … + Ø 260.5 mm
  driver`), never as the model.
- **Charts fit the solved band by default.** The 3-sample 700–1400 Hz case no longer plots on a
  20 Hz–1.75 kHz axis; `Full range` is an opt-in that keeps and explains the not-solved tint. Verified
  in the browser: xlim 625–1568 Hz (3 samples) vs 357–2800 Hz (21 samples), 6 sample markers.
- **Raw is visible.** The case header states the scenario (`RAW — mixed per-input basis` or the
  calibrated scenario) with one line saying what the numbers are and are not.
- **Crossover opens on inspection, not on a refusal.** Branch curves and a mode line come first; the
  record picker and DSP controls follow. A locked case is still inspectable.
- **Study comparison renders v2**: one row per case with the v2 revision taking precedence (v1 listed
  as superseded, kept on disk), and a "Corrected metrics (v2)" panel showing raw vs masked, window
  coverage, branch slopes vs sum tilt, normalized directivity vs legacy, seat variation, EQ
  uncapped/feasible/residual, admissibility tokens and `proves_absence`.
- **Scenario vocabulary comes from the backend**, not from a GUI table: the designs payload carries
  `calibration.scenario_spec(...)` descriptors, so labels and `must_not_display` cannot drift.

Browser evidence: 22/22 page loads (13 routes, deep ones at 1440/768/390), no console errors, no
horizontal page scroll; screenshots in `docs/evidence/hw_gui_correction_2026-12-01/`.
Tests: **254 passed** across the 12 HW/system files.

## 4. What is still wrong, honestly

1. **FIXED 2026-12-02 (parent) — `score.py::flag_off_axis_cancellation` sign/selection defect.**
   Lane B's recorded hunk could not be applied verbatim: its per-direction band-mean
   renormalisation contradicts the function's documented on-axis-relative semantics and would fail
   the existing SYS-18 tests (a band 12 dB below the on-axis level is a dip relative to on-axis,
   not to itself). The production contract is kept and the audited defect is fixed in that
   convention: per-direction drops are clamped at 0 dB (`max(0, on_level - min)`), so a direction
   ABOVE the on-axis mean can never be reported as a negative "drop" nor out-rank a real dip;
   `worst_direction` is null unless a positive drop exists; a crossover band with fewer than five
   stored samples returns `SCREEN_ONLY` (`NULL_DETECTOR_SPARSE_IN_WINDOW`, `proves_absence: false`);
   every result states `drop_convention`. Lane B's study layer keeps its own audited detector, so
   the v2 reports are unchanged. Regression tests: a coverage gain must not become a negative drop,
   the deepest direction must win, a 2-sample window must refuse the claim.
   Evidence: `.venv\Scripts\python.exe -m pytest tests/system/test_score.py tests/system/test_combine.py -p no:cacheprovider`
   -> `28 passed in 0.27s`, exit 0; full `tests/system` -> exit 0.
   Residual (unchanged, pre-existing): `render_report` still counts `SCREEN_ONLY` as winner-eligible,
   so a sparse-window row can be a sole winner; making SCREEN_ONLY ineligible is an owner/contract
   decision, not part of this fix.
2. **The library default grid is still polarity `+1` only and 3 delay steps.** The reporter scans both
   polarities and reports `delay_resolution`, but the library default could not change without editing
   an existing test that asserts 465 points. Do not read a v2 `best_point` as "the alignment".
3. **No `REAL_DRIVER_INFORMED` or `MEASURED_VALIDATED` record exists.** The scenarios are implemented
   and tested on synthetic fixtures; every real record is `SYNTHETIC_DRIVER_SCENARIO` (quality
   `APPROXIMATION`). Absolute SPL and sensitivity remain withheld.
4. **Installed-asset identity cannot be proven yet.** BL's manifest carries mesh paths and the source
   group but no horn design hash or asset id, and `SourceBasis` has no horn-identity field, so a
   production check must pass `StagePlanV1`'s linkage. Until then the demo builder's fixed path stays
   a labelled synthetic scenario.
5. **FIXED 2026-12-02 (parent, backend) — stage trace ids.** `reference prepare` now accepts
   `--candidate-id` / `--screen-id`, both stage adapters record them in the case manifest's `spec`
   copy only (BL's `adapter_spec.json` and argv stay clean), and the GUI `hw-stage` argv forwards
   them when the launch payload carries them (blank = not recorded, control characters refused).
   A case staged with ids now shows `screened: done` with real evidence instead of
   `not_recorded`. Remaining half (GUI agent): expose the two fields in the stage form and pass the
   originating screen id from "Use in system"; until then a direct CLI/API launch can record them
   but the form does not collect them.
6. **Packet 3 remains CLI-only** (mesh outside the GUI allow-list), and `p2_illegal_dz000.json` still
   carries stale `legal: true` flags.
7. **No LF path in the GUI.** 20–200 Hz, excursion and port behaviour remain unexposed.
8. **The GUI still has no angular view in the crossover page** (single default probe) and study
   curves are not overlaid between cases — the v2 metrics are shown, the shapes are not.

## 5. Lessons

- **A passing suite proves the code does what the tests say, not that the number is the right
  number.** 670 green tests coexisted with a headline that reported a null-excluded diagnostic as the
  result. The regression fixtures that matter are the *pairs*: raw **and** masked, branch **and** sum.
- **"Unreachable" hid a second bug.** The documented defect was "no way to select a record". Behind it,
  the preview validated the full grid against a narrower band, so even a supplied record was refused.
  Fixing the first alone would have looked like success with the feature still dead.
- **Ownership boundaries are load-bearing.** Two incidents this pass: a pathspec commit swept another
  lane's `server.py` hunks (caught by checking that the committed file still imports — a committed
  tree referencing an untracked module would not boot), and a doc prepend corrupted a BOM because the
  file was written through a non-UTF-8 path. Verify the artifact, not the intent.
- **Evidence files drift faster than code.** A stored pose's `legal: true` was stale; a README claimed
  one admissible row while the JSON said none. Read the JSON, and label stored flags as "recorded at
  write time".
- **Naming is a scientific act.** Calling the summed tilt "acoustic slope" and the masked ripple
  "ripple" were the two changes that most improved the UI, and neither required new compute.
- **Bound the render before adding fields.** v2 reports are 15 MB; the browser serves summaries, a
  bounded Pareto table and at most four curve sets. Without that, the page is unusable regardless of
  correctness.
- **A stored field can mean the opposite of its name.** `pose.clearance_mm` is the *required* 3 mm
  floor, not the achieved gap (`clearance.min_distance_m`). It had already been rendered as "exact
  clearance" in this GUI for a day. Any new field gets its meaning checked against the computation
  that wrote it before a page renders it.

## 6. Next steps, in order

| # | action | owner | why first |
|---|---|---|---|
| 1 | ~~Fix `score.py::flag_off_axis_cancellation`~~ -> DONE 2026-12-02 (clamped on-axis-relative drops + sparse refusal; 28 passed) | parent | the one place a known-wrong metric still reaches production |
| 2 | ~~Add `candidate_id`/`screen_id` to the stage argv/manifest~~ -> DONE 2026-12-02 backend (`--candidate-id`/`--screen-id`, manifest `spec`, GUI argv); form fields remain in row 8 | parent + owner | makes the workflow ladder honest; no science risk |
| 3 | Real `REAL_DRIVER_INFORMED` record for one 1-inch driver (measured or documented model), then the scenario-sensitivity envelope on that case | owner decision | unlocks absolute SPL and any "is it flat" claim |
| 4 | Installed-horn identity field (design hash/asset id in the BL manifest or `SourceBasis`) | parent | turns the fixed-path demo into a checkable record |
| 5 | One bounded controlled diagnostic: reproduce `dedea434`'s intent at **L1**, 1250-1600 Hz, same 5 probes, both excitations (~8 min at 84 s/f), with a pre-declared **|Δ| <= 1.0 dB** convergence criterion | owner authorization | Lane C's proposal; the only test that decides whether the 1400 Hz feature is physical or numerical |
| 6 | GUI: angular view in the crossover page (per-probe curves from the same DSP point) and cross-case curve overlay for compatible v2 studies | GUI agent | the remaining shape-blindness |
| 7 | GUI: LF seat (20–200 Hz) once a validated LF basis exists | GUI agent | the system is two-way; today only one way is visible |
| 8 | Widen the GUI stage form to the full override set (driver mount, port geometry, mesh level) and expose the `candidate_id`/`screen_id` trace fields | GUI agent | the backend accepts them; the form does not expose them |

## 7. Demo

```
.venv\Scripts\python.exe -m hornlab_search.gui --port 8799 --no-browser
```

1. `#/hw` — designs table; filter "12PR300"; open the `seated overhang` design.
2. Case page — plain title, variant, `RAW` scenario line, response tab fitted to 700–1400 Hz; toggle
   *Full range* to see the unsolved tint.
3. `#/hw/case/<case>/crossover` — branch curves first, mode line, then the record picker and DSP.
4. `#/hw/compare?study=system/crossover_study_2026-11-30/crossover_study_v2_case-98b4310e.json&study=…v2_case-7dee2536.json`
   — compatibility verdict, then *Pareto & curves · report 1* for the corrected metrics panel.
