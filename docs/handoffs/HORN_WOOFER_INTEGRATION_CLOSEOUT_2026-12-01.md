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

**Lane C — geometry evidence audit**: dispatched; its document
`LANE_C_GEOMETRY_AUDIT.md` answers the centre/axis, piston-sanity, confound and mesh questions. Read
it before quoting any "driver A is better" statement.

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

1. **`score.py::flag_off_axis_cancellation` still has the sign/selection defect.** Lane B may not edit
   production scoring; the exact hunk is in `NOTES_FOR_SENIOR.md`. The study layer uses its own audited
   detector, so the v2 reports are unaffected — but anything reading the production flag is not.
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
5. **The stage argv still has no `candidate_id`/`screen_id`**, so a staged case cannot record the
   screen it came from; the workflow ladder therefore shows `screened: not_recorded` for every real
   case. Traceability is recovered by the packet join, not by the stage command.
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

## 6. Next steps, in order

| # | action | owner | why first |
|---|---|---|---|
| 1 | Fix `score.py::flag_off_axis_cancellation` with Lane B's recorded hunk and re-run its tests | parent | the one place a known-wrong metric still reaches production |
| 2 | Add `candidate_id`/`screen_id` to the stage argv/manifest | parent + owner | makes the workflow ladder honest; no science risk |
| 3 | Real `REAL_DRIVER_INFORMED` record for one 1-inch driver (measured or documented model), then the scenario-sensitivity envelope on that case | owner decision | unlocks absolute SPL and any "is it flat" claim |
| 4 | Installed-horn identity field (design hash/asset id in the BL manifest or `SourceBasis`) | parent | turns the fixed-path demo into a checkable record |
| 5 | One bounded controlled diagnostic: same case, same mesh, frequencies bracketing 632.5/1000/1077/1400 Hz, L0 vs L1, both excitations, both polarities | owner authorization | decides whether the P1 structure is physical or numerical — the audit's open question |
| 6 | GUI: angular view in the crossover page (per-probe curves from the same DSP point) and cross-case curve overlay for compatible v2 studies | GUI agent | the remaining shape-blindness |
| 7 | GUI: LF seat (20–200 Hz) once a validated LF basis exists | GUI agent | the system is two-way; today only one way is visible |
| 8 | Widen the GUI stage form to the full override set (driver mount, port geometry, mesh level) | GUI agent | the backend accepts them; the form does not expose them |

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
