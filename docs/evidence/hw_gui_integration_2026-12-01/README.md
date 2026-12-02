# Horn + woofer GUI integration — 2026-12-01

Frontend integration pass over the existing HornFab Horn + Woofer tab, implementing
`docs/handoffs/HORN_WOOFER_GUI_INTEGRATION_2026-12-01.md` against the backend that the 2026-11-30 /
12-01 sprint landed (`docs/evidence/horn_woofer_system_2026-11-30/README.md`,
`docs/handoffs/HORN_WOOFER_INTERFACE_FREEZE_2026-11-30.md`).

No new framework, no new route, no new chart library, no solver. Every acoustic number on every page
is either copied from a stored artifact or returned by the server; the browser formats and lays out.

## What was actually broken, and what fixed it

The handoff's read-only audit said the crossover workbench was unreachable because nothing could
*choose* a calibration record. That was true, and there was a second defect behind it:

1. **No way to find a record.** `/api/hw/dsp-preview` accepted `payload.calibration` and nothing in
   the GUI ever produced one. Fixed with a store-scoped catalogue
   (`gui/data_hw_calibration.py`) and a `calibration_id` selection path.
2. **A valid record was still refused.** `hw_dsp_preview` validated the *full* solved grid against a
   record whose `validity_band_hz` is narrower, so `validate_calibration` answered
   `CALIBRATION_OUT_OF_BAND` for every real case (the 2026-11-22 cases are solved over 400–2500 Hz;
   their records declare 500–2300 Hz). Verified before the fix:

   ```
   admission {"admitted": false, "reason_code": "CALIBRATION_RECORD_REFUSED",
              "reason": "CalibrationRecord refused: CALIBRATION_OUT_OF_BAND: response frequencies
                         [400.0, 438.4, 480.4, 2500.0] Hz are outside the declared validity band
                         [500, 2300] Hz; no extrapolation is allowed"}
   ```

   Fixed with `data_hw_dsp.band_view(response, band_hz)` — a pure column selection that **drops**
   out-of-band samples (no interpolation, no extrapolation, input untouched), requires at least one
   in-band sample, and returns the dropped frequencies. The preview now narrows *before* validating,
   so per-channel curves, the total and the reported grid stay on one grid, and
   `labels.band_restriction` lists what was dropped. After the fix, same case, same record:

   ```
   admitted=True editable=True total=True freqs=17 channels=2
   band_restriction= dropped [400.0, 438.4, 480.4, 2500.0]
   ```

   It is deliberately **not** `crossover_study.band_slice`: that helper's ≥4-sample floor is a study
   rule, and reusing it would delete the per-channel charts on a sparse case — which an existing test
   pins as required behaviour (`test_a_record_outside_the_validity_band_is_refused_by_lane_a`).

## Work packages

| WP | State | What exists now |
|---|---|---|
| GUI-1 candidate→case traceability | done | Screen row → packet identity (mesh, group, pose) travels into the stage dialog; a case page shows the packet it came from, joined on exact pose geometry id + driver diameter + port area |
| GUI-2 resolved placement | done | Three placement modes (resolved pose / explicit x·y·z / legacy z), pose list filtered to poses resolved against the selected mesh, server placement resolution shown next to the exact command |
| GUI-3 case as workflow hub | done | Eight-rung ladder (saved → screened → plan resolved → staged → validated → solved → calibrated → crossover study) with per-rung evidence and a blocker list; no single green badge |
| GUI-4 calibration selection | done | Record picker scoped to case+domain, admitted/refused with the contract's reason, per-channel basis table, declared assumptions, band-restriction notice, `?cal=<id>` reproducibility |
| GUI-5 DSP workbench | done | Controls unlock only on an admitted record; recompute on commit with a sequence guard; reset to committed defaults; named presets in browser storage |
| GUI-6 study comparison | done | Separate “System design compare” section: report picker, compatibility verdict (band/domain/basis/quality/grid), Pareto scatter + table from the report's own metrics, validity/refusal statements |
| GUI-7 solve request preview | done, still locked | Preset radio list; exact frequency list and count; separate excitation list and count; observations with distance; estimate text **and its source** (recorded run manifests); case key + manifest sha256; GPU and CPU lane occupancy; authorization state (env flag **and** recorded decision 6). The request overlay is shown verbatim and can be copied or downloaded as `<preset>_request.json`. The primary button carries `data-locked="decision-6"`, has **no click handler at all**, and forcing `disabled=false` in the DOM still issues no `POST /api/jobs`. `solve_argv` on the server refuses without the env flag **and** a recorded decision. |

## Files

New (no owner conflict):

- `hornlab_search/gui/data_hw_calibration.py` — store-scoped `CalibrationRecord` catalogue +
  server-side id resolution. Admission is `calibration.validate_calibration`, not this module.
- `hornlab_search/gui/data_hw_assembly.py` — pose catalogue, `StagePlanV1` packets, per-case
  workflow ladder, study-report summaries.
- `hornlab_search/gui/data_hw_study.py` — bounded browser for `system.crossover_study_v1`
  (summary / detail with ≤4 curve points / two-to-four-report compatibility verdict).
- `tools/system/build_calibration_records.py` — writes Lane A records for every solved case into
  `<store>/system/calibrations/`. CPU only, no solver, no case-directory write.
- `tests/system/test_gui_hw_calibration.py`, `test_gui_hw_assembly.py`, `test_gui_hw_study.py`.

Modified:

- `gui/static/hw.js` — placement modes + resolution panel, workflow ladder, packet card, solve-request
  dialog (exact request, lane occupancy, export).
- `gui/static/hw_dsp.js` — calibration picker, presets, reset, sequence guard, `apiGet`.
- `gui/static/hw_screen.js` — packet identity carried into the stage dialog.
- `gui/static/hw_compare.js` — “System design compare” section.
- `gui/server.py` — additive GET branches (`calibrations`, `poses`, `plans`, `steps`, `studies`,
  `study`, `study-compare`, `solve-request`), POST `hw/stage-preview`, `calibration_id` resolution in
  `dsp-preview`. `solve-request` is pure and read-only: it returns the overlay, the case identity and
  the lane occupancy, and starts nothing.
- `gui/data_hw_dsp.py` — `band_view` + narrow-before-validate (cross-lane; see NOTES_FOR_SENIOR).
- `NOTES_FOR_SENIOR.md` — the two cross-lane edits and the open items.

Data (regenerated, not hand-written): `system_runs/system/calibrations/` — **45 records** over 22
solved cases, plus `index.json`. Regenerate with

```powershell
.venv\Scripts\python.exe tools\system\build_calibration_records.py
```

## API ↔ UI map

| UI | Request |
|---|---|
| stage dialog placement list | `GET /api/hw/poses` |
| stage dialog packet identity | `GET /api/hw/plans` |
| stage dialog placement resolution | `POST /api/hw/stage-preview` |
| stage dialog exact command | `POST /api/preview` `{kind:"hw-stage"}` |
| case page workflow ladder + packet | `GET /api/hw/steps?case=` |
| crossover record picker | `GET /api/hw/calibrations?case=` |
| crossover preview / recompute | `POST /api/hw/dsp-preview` `{case, point?, calibration_id?}` |
| compare: report list | `GET /api/hw/studies` |
| compare: compatibility | `GET /api/hw/study-compare?files=` |
| compare: Pareto + curves | `GET /api/hw/study?file=&point=` |
| solve dialog: exact request + lanes | `GET /api/hw/solve-request?preset=&case=` |

## Acceptance matrix

Commands were run in `C:/Users/hunte/Hrns/hornlab-search` with BLAS threads pinned to 1 and
`.venv\Scripts\python.exe`. Browser checks used the Python 3.13 interpreter that carries Playwright
(`C:\Users\hunte\AppData\Local\Programs\Python\Python313\python.exe`), against a local server on
`127.0.0.1:8799` (`-m hornlab_search.gui --port 8799 --no-browser`). No solve was started; the
`beat_cpu` lane was not touched.

| # | Case | Result | Evidence |
|---|---|---|---|
| 1 | Saved horn + 2 driver candidates → screen → row → stage preview keeps candidate/driver/mesh/group; no silent mesh substitution | **PASS** | `GET /api/hw/plans` → 3 packets, `stageable_count=2`, `joined_count=2`; packet 1 ↔ case `…64500-dedea434`, packet 2 ↔ case `…64112-3be60c7e`; packet 3 `stageable=false` with the allow-list reason. Screen `27616eedee09009f` lists 4 drivers / 6 shortlist rows (`screen_detail.png`). |
| 2 | Non-zero X/Y + overhang pose in preview; conflicting translation rejected; legacy Z kept; pose/geometry identity checked | **PASS** | `stage-preview` returns `translation_source=pose`, `translation=(0, 328.674157, 13)`, `pose=…/pose_e103801d9faca608.json`; explicit `dx=3.5` → `translation_source=explicit 3.5,328.674157,13`; pose+conflicting translation → HTTP 400 `pose: conflicts with the explicit translation [5.0, 1.0, 2.0] …`; legacy → `translation_source=legacy 0.0,0.0,13.0`. An illegal/placeholder pose (`geometry_id="ILLEGAL-TEST-ONLY"`) is never offered (`usable=false`, reason recorded). |
| 3 | Completed and refused cases open on reload with provenance; no false success | **PASS** | `case_hub_case1/2/1122.png`; ladder reports `solved 7/7 frequencies, coupled_bem_fem, beat_cpu` and refuses to claim a screen join (`screened: not_recorded` + blocker). |
| 4 | No calibration: per-channel visible, sum/DSP locked; wrong case/solve/domain record rejected; valid record unlocks and bounded DSP submits | **PASS** | Locked page: `crossover_locked.png`, 12 disabled controls. `hw_calibrations` for case 1 admits exactly 1 of 48 stored records and refuses the other 47 with `CALIBRATION_IDENTITY_MISMATCH`/`OUT_OF_BAND`. `resolve_record` for a foreign id → HTTP 400 `calibration af2ea56b340db488 does not apply to …`. Browser drive: select record → 0 disabled, total drawn, `?cal=` in URL, XO 1000→900 recomputed, polarity −1 accepted, reset → 1000/+1 (`crossover_interaction.png`). |
| 5 | DSP edit changes the model but not the physical identity | **PASS** | `calibrated_total.solver_invoked=false`, `basis="common per-input basis produced by apply_calibration"`; case `manifest.json` sha256 `B996BBE8…D4C3` identical before and after the DSP edit. |
| 6 | Compare 2 records with compatible domain/band; mismatched ones refuse visibly; Pareto matches backend; exports carry provenance | **PASS** | `compare_studies_ok.png` (`Compatible: 2 reports share one band, domain set, per-input basis, calibration class and frequency grid`), `compare_studies_refused.png` (band 526.6–2281.1 vs 700–1400 refused with the reason). Pareto table/scatter come from `ranking.pareto_rows`, capped at 200, absent metrics shown as `—`. |
| 7 | Solve request preview works locked; no path launches a solve | **PASS** | `GET /api/hw/solve-request?preset=smoke3&case=…` → `freqs=3 [250, 700, 1100]`, `excitations=2 vented/voltage excitation:horn`, `observations=5`, `estimate=about 12-50 s across 2 recorded runs`, case manifest sha `b996bbe878d92871…`, `authorized=False env_set=False decision_recorded=False`, and the live lane state (`GPU busy: … hf16k_trackC … pid 15560`). Dialog checks: request table + lane section + excitations present, primary `disabled` with `data-locked="decision-6"`; after force-enabling it in the DOM and clicking, **no `POST /api/jobs` was issued** (`solve_request_locked.png`). |
| 8 | All HW routes at 390/768/1440, dark/light; no page overflow; keyboard/aria intact | **PASS** | `tools/gui/browser_check.py` → **0 failing of 30 combinations** (5 routes × 3 widths × 2 themes). Deep-route walk → **0 failing of 21 page loads** (13 routes, deep ones at 1440/768/390), no console errors, no horizontal page scroll. 54 screenshots. Keyboard: opener → `Enter` opens the dialog, focus lands inside, 30 consecutive `Tab`s stay trapped, `Escape` closes and **focus returns to the opener**; `prefers-reduced-motion: reduce` at 390 px leaves the workflow ladder visible and the page unscrolled. |
| 9 | No client science; no out-of-store requests; bounded payloads; stale responses ignored | **PASS** | Client only formats; study detail is bounded (≤4 curve points, ≤24 detail points, ≤200 Pareto rows, ≤4 studies); `dsp-preview`/`study`/`study-compare` are store-scoped with traversal refusal (`test_gui_hw_study.py`); stale preview responses dropped by a sequence counter; no polling after navigation. |
| 10 | End-to-end demo recipe below | **PASS** | This file + `walk_report.json` + `matrix/browser_report.json`. |

## Test evidence

```
.venv\Scripts\python.exe -m pytest tests/system/test_gui_hw_dsp.py tests/system/test_gui_hw_stage.py ^
  tests/system/test_gui_hw_calibration.py tests/system/test_gui_hw_assembly.py ^
  tests/system/test_gui_hw_study.py tests/system/test_calibration.py ^
  tests/system/test_crossover_study.py tests/system/test_gui_hw.py ^
  tests/system/test_gui_hw_screen.py tests/system/test_gui_hw_compare.py -p no:cacheprovider
222 passed in 12.26s
```

```
.venv\Scripts\python.exe -m pytest tests/system/test_gui_hw_dsp.py tests/system/test_gui_hw_stage.py ^
  tests/system/test_gui_hw_calibration.py tests/system/test_gui_hw_assembly.py ^
  tests/system/test_gui_hw_study.py tests/system/test_gui_hw.py ^
  tests/test_gui.py tests/test_gui_lanes.py tests/test_gui_server_warm.py -p no:cacheprovider
178 passed in 12.46s
```

```
.venv\Scripts\python.exe -m pytest tests/system/test_gui_hw.py tests/system/test_gui_hw_new.py ^
  tests/system/test_gui_hw_screen.py tests/system/test_gui_hw_mesh.py ^
  tests/system/test_gui_hw_compare.py tests/system/test_gui_hw_controls.py -p no:cacheprovider
121 passed in 5.23s
```

24 of those are new (`test_gui_hw_calibration.py` 7, `test_gui_hw_assembly.py` 6,
`test_gui_hw_study.py` 11). No existing test was skipped, loosened or removed; the pre-existing
`test_gui_hw_dsp.py` suite (10) still passes unchanged after the `band_view` change.

## Demo recipe

Server: `.venv\Scripts\python.exe -m hornlab_search.gui --port 8799 --no-browser`

1. **Screen → candidate**: `http://127.0.0.1:8799/?theme=dark#/hw/screen/27616eedee09009f` →
   Shortlist tab → pick a row → *Check in Boundary Lab…*. The dialog names the packet, its mesh,
   group and pose; the placement panel shows the server's resolved translation.
2. **Placement**: switch Placement to *Explicit x/y/z* and change x → the exact command and the
   placement line both update; setting a translation that disagrees with the pose is refused with the
   server's message.
3. **Case hub**: `#/hw/case/hf_assemblies_2026-12-01/20261201T054239Z-assembly-64500-dedea434` →
   workflow ladder + the packet this case came from.
4. **Locked crossover**: `#/hw/case/hf_assemblies_2026-12-01/20261201T054733Z-assembly-64112-3be60c7e/crossover`
   → per-channel curves, sum locked, catalogue explains why.
5. **Calibrated crossover**: `#/hw/case/hf_assemblies_2026-12-01/20261201T054239Z-assembly-64500-dedea434/crossover?cal=daab89fe92c07df5`
   → admitted record, band-restriction notice, editable DSP; edit XO/polarity and recompute.
6. **Study compare**: `#/hw/compare?study=system/crossover_study_2026-11-30/crossover_study_case-98b4310e.json&study=system/crossover_study_2026-11-30/crossover_study_case-7dee2536.json`
   → compatibility verdict, side-by-side table, *Pareto & curves · report 1*.
7. **Locked solve**: on a solved case page press *Solve…* → the exact request (frequencies,
   excitations, observations, estimate and its source), the case manifest hash, live GPU/CPU lane
   occupancy and the authorization reason; copy or download `<preset>_request.json`. The button never
   fires — no handler exists — and the server refuses independently.

## Limitations and open items

- **Screen id is not persisted by staging.** The stage argv has no `candidate_id`/`screen_id` field,
  so a staged case cannot record the screen it came from. Traceability is recovered downstream by
  joining the case to a stored `StagePlanV1` packet (exact pose geometry id + driver diameter + port
  area). A case staged without a stored packet stays `screened: not_recorded` — deliberately, rather
  than guessing. Fixing this needs a stage-argv/manifest field (parent/owner decision).
- **Packet 3 is CLI-only by policy**: its mesh is outside the GUI allow-list
  (`<store>/system/ref_case/horn_full/*/mesh.msh`). The pose list reports the exact reason instead of
  offering it.
- **Calibration quality is `APPROXIMATION`** for every record on disk: no compression-driver motor
  model exists for the 1-inch throat, so Lane A's builder labels the transfer honestly. Absolute SPL
  and sensitivity are withheld; only relational crossover conclusions are reportable.
- **No solve was run or authorized** in this pass. The solve dialog now shows and exports the exact
  request, but launching stays structurally impossible from the DOM and is refused server-side. A GPU
  solve (`hf16k_trackC`) belonging to another lane was running throughout; the dialog reported it as
  lane occupancy and nothing here touched it.
- **Not browser-tested**: the stage job actually running (that would stage a new case), keyboard-only
  traversal beyond the `browser_check` first-Tab probe, and reduced-motion behaviour of the new
  panels (they use no animation).
- `p2_illegal_dz000.json` carries stale `legal: true` / `clearance PASS` flags with the placeholder
  `geometry_id: "ILLEGAL-TEST-ONLY"`; the stage backend and the pose catalogue both refuse it for the
  geometry-id reason, but the file itself is misleading — recorded in `NOTES_FOR_SENIOR.md`.

## Artifacts in this directory

- `walk_report.json` + `*.png` — 21 deep page loads (13 routes; deep ones at 1440/768/390 px).
- `matrix/browser_report.json` + `matrix/*.png` — the repo's own `tools/gui/browser_check.py`,
  30 route×width×theme combinations.
- `crossover_interaction.png` — the calibrated workbench after a record apply, an XO edit, a polarity
  flip and a reset.
- `solve_request_locked.png` — the locked solve dialog with the exact request, lane occupancy and the
  authorization reason.
