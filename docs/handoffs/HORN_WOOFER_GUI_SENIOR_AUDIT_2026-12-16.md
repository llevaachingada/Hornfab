# Horn + Woofer GUI — Senior Audit & Code Map (2026-12-16)

**Status: AUDIT ONLY.** Read-only inventory of the combined horn + woofer /
horn–speaker–cabinet portion of the HornFab GUI, written so a senior agent can
plan improve / expand / recompile work **without re-researching the current
state**. No GUI code was changed for this document. It grants no solve, DSP or
launch authorization.

| Field | Value |
|---|---|
| Date / HEAD | 2026-12-16 @ `abd5bfc0` (branch `task/rev55-sci-2026-12-11`) |
| Scope | `#/hw*` routes (9 views, 13 routes), their backend `data_hw*` / `data_installed*` modules, the `hornlab_search/system/` package they call, job workers, disk stores, and every seam to/from the pure-horn GUI (Runs, Run detail, Elites, Explorer, Overview, DI/Bayes) |
| How to use | §1 architecture → §3 per-view control+chart ledger → §4 press-order workflows → §6 cross-app seams → §8 gates → §10 judgement/plan. Appendices are the ingestible indexes (files, endpoints, tokens). |
| Related | GUI-wide audit delivered in chat 2026-12-15/16 · closeout `HORN_WOOFER_INTEGRATION_CLOSEOUT_2026-12-01.md` (0.377 dB headline was null-masked; raw 21.76 dB) · `INSTALLED_SPEAKER_GUI_IMPLEMENTATION_2026-12-15.md` (installed workspace build) · `docs/knowledge/SCORING_REFERENCE.md` |

> **System-mode caution (binding for any plan drawn from this map).** A horn’s
> standalone J is not system merit. Every number in this portion carries a mode
> (free-standing two-way / installed / MEH), a fidelity level and a
> `system_objective_version`; numbers compare only inside one fidelity +
> version. Magnitude-only assets are `SCREEN_ONLY` and must never enter
> phase-sensitive combination, delay optimisation or a claimed crossover
> (`PhaseUnavailable` is raised instead of imputing phase — do not launder it
> into PASS). Crossover sums are reported **raw and null-masked**; masked is a
> diagnostic, the raw null is the phenomenon. Woofer directivity in screening
> is a seeded ideal piston (`system/woofer_seed.py`), not a measured cabinet
> source. See `hornlab-system-integration` skill and
> `hornlab_search/system/contracts.py` header (time convention
> `exp(+jωt)`, Pa/RMS phasors, per-input normalisation, propagation phase
> applied at most once).

---

## 1. Architecture map

### 1.1 Layers

```
Browser (SPA, hash routes, app.js router)
  static/hw.js · hw_new.js · hw_quick.js · hw_screen.js · hw_compare.js
  static/hw_dsp.js · hw_installed.js (+hw_installed_visuals.js) · hw3d.js
        │  GET/POST JSON only (POST must be application/json; Host checked)
        ▼
gui/server.py  App.get / App.post  (dispatch by path head; _hw() for /api/hw/*)
        │
        ├── gui/data_hw*.py        read models + validators (no I/O beyond reads,
        │                          except spec-save / pose materialisation / plan records)
        ├── gui/data_installed*.py installed library/geometry/replay/plan
        ├── gui/jobs.py JobManager allow-listed job kinds → subprocess argv
        │      ├── tools/system/gui_system_job.py      (hw-screen/stage/validate/solve)
        │      └── tools/system/gui_installed_job.py   (hw-installed-build / installed-bem)
        ▼
hornlab_search/system/  (37 modules: contracts, drivers, woofer_seed, assembly_pose,
                         combine, dsp, calibration, speaker_solve, installed_session, …)
hornlab_search/search/speaker_fitness.py · speaker_solve path for installed cases
        │
        ▼
Disk: system_runs/ (speakers) · runs/ (horn runs — read across) · examples/ (specs, drivers)
```

The GUI server **never solves in-process**. Every launch is a subprocess with
validated argv; logs land in `runs/gui_jobs/<id>.log`.

### 1.2 Storage roots (measured 2026-12-16)

| Root | Contents | Census |
|---|---|---|
| `system_runs/system/<exp>/<case>/` | Boundary Lab case dirs: `manifest.json`, `run/` results | **114 manifests** |
| `system_runs/<campaign>/cases/*/case/` | Installed cases (each `case.json` carries `physical_identity`) | **158 `case.json` total** under `system_runs/` |
| `system_runs/screens/<study>/woofer_seed.json` | Screen outputs | 1 study dir on disk (`system_evidence_2026-11-19`) |
| `system_runs/system/calibrations/index.json` | CalibrationRecord catalogue | present |
| `system_runs/system/stage_poses/*.json` | Content-addressed pose files (written by stage-preview/job, never by GET) | present |
| `runs/gui_installed/` | Installed GUI records: `reviews/` only today (6 files); **no `receipts/`, `approvals/`, `cases/`, `pairs/` yet** | receipts/pairs appear on first real dispatch/save |
| `runs/` | Pure-horn run folders — read across by HW (assets inventory, quick check, installed builder clone/run+design) | ~1,900 runs |
| `examples/systems/` | Committed spec `two_way_80x50_700_research.yaml` (the crossover workbench’s committed defaults), `driver_ts/`, `driver_geometry/`, `driver_measurements/` | catalogue inputs |
| `examples/systems/user/` | **Does not exist yet** — the wizard’s spec-save target (`POST /api/hw/spec/save`); zero user specs saved so far | code path live, store empty |
| `docs/research/system_woofer_2026-11-18/readiness.yaml` | Risk register R1–R17 + owner decisions 1–6 (all **open**) | gates §8 |

Store root is injectable: `server.py:82-83` (`system_runs`, override `HORNLAB_SYSTEM_STORE`).

### 1.3 Identity tokens (the crux — four disjoint families)

| Token | Shape | Where minted | Rule |
|---|---|---|---|
| Horn `design_hash` | 6–40 lowercase hex | horn search (run row) | Shared seam into HW: wizard assets, quick check, installed builder all key on it. Never recomputed in HW. |
| BL case key | `<experiment>/<case>` two segments (`data_hw.py:47-55`) | staging job (`bl_gui_*` experiments) | Routes `#/hw/case/<exp>/<case>`; URL-encoded via `encKey`. |
| Screen `study_id` | 16 lowercase hex | `woofer_seed` screen job | **Unrelated** to Bayes study uuids and to installed identities. Route `#/hw/screen/<id>`. |
| Installed `physical_identity` | sha string in `case.json` | installed builder/session | Library refs are opaque `ir1.<base64url>` encodings of (dir, fingerprints) — containment-checked on decode. **≠ Explorer `physical_id` ≠ horn `asset_id`; never recompute one from another.** |
| Spec path | `examples/systems/user/<name>.yaml` | wizard save (parser round-trip first) | Quick launch consumes committed + saved specs only. |
| Pose file | content-addressed name in `stage_poses/` | stage-preview / stage job | Identity-bound; a pose posted for preview may materialise the file. |

### 1.4 Backend GUI modules (public surface)

| Module | Lines | Public functions (the API the server calls) |
|---|---:|---|
| `gui/data_hw.py` | 1,394 | `hw_cases, hw_case, hw_basis, hw_mesh, hw_readiness, hw_overview, hw_control_summary` (last two: **no JS caller — dead endpoints**, §7) |
| `gui/data_hw_design.py` | 408 | `hw_designs` (Designs table composer), `horn_name, driver_name, possible_models, backend_scenarios` |
| `gui/data_hw_new.py` | 640 | `hw_assets, hw_drivers, hw_spec_defaults, hw_specs, load_spec, validate_spec, save_spec, screen_argv` |
| `gui/data_hw_screen.py` | 412 | `hw_screens, hw_screen, panel_fit` |
| `gui/data_hw_stage.py` | 1,434 | `stage_options, stage_preview, stage_argv, validate_argv, solve_argv, solve_presets, solve_request, build_request, write_solve_request, authorization_state` (largest HW module; owns all solve gating) |
| `gui/data_hw_assembly.py` | 856 | `hw_poses, hw_stage_plans, hw_case_steps, cached_study_json` |
| `gui/data_hw_compare.py` | 540 | `hw_compare, hw_compare_matrix, relative_delta_percent` |
| `gui/data_hw_study.py` | 469 | `hw_studies, hw_study_detail, hw_study_compare` |
| `gui/data_hw_dsp.py` | 466 | `hw_dsp_preview, band_view` |
| `gui/data_hw_calibration.py` | 317 | `hw_calibrations, resolve_record` |
| `gui/data_hw_quick.py` | 142 | `hw_quick, hw_quick_options` |
| `gui/data_installed.py` | 135 | `installed_selection, installed_case, installed_compare` (legacy surface; still routed) |
| `gui/data_installed_library.py` | 622 | `installed_library, installed_detail, installed_pairs, installed_pair_get, installed_pair_save, scan_case_rows, encode_ref/decode_ref/resolve_ref` |
| `gui/data_installed_geometry.py` | 246 | `installed_geometry` (placed meshes by role, x=0 section, dimensions, clearance witnesses) |
| `gui/data_installed_replay.py` | 99 | `installed_replay, installed_fit` (CPU; pure) |
| `gui/data_installed_plan.py` | 461 | `installed_plan, load_review, validate_review, stamp_job, stamp_approval, installed_receipt, installed_build_argv, installed_bem_argv, reviews_dir, case_out_dir, approval_path` |

Routing: `server.py:_hw()` (GET, `server.py:726-947`) and the `head == "hw"`
POST block (`server.py:1067-1128`). Full endpoint index: Appendix B.

### 1.5 `hornlab_search/system/` package (what the GUI ultimately calls)

37 modules. Grouped by role for the senior planner:

| Group | Modules | Role in GUI flows |
|---|---|---|
| Contracts & provenance | `contracts.py, provenance.py, reference.py` | Time/quantity/per-input conventions; source-basis conversion at import boundary; the woofer/horn reference mismatch lives here |
| Horn import | `horn_import.py, horn_assets.py, horn_full_domain.py` | `horn_assets.inventory_runs()` — reads pure-horn `runs/` into `HornAsset` rows (wizard step 1); source-basis derivation (per-input, distance, origin, angular frame) |
| Drivers & box | `drivers.py, piston.py, bass_reference.py` | Driver catalogue/TS, ideal-piston woofer, `feasible_boxes` (Vb/Fb sampling; external bounds not search vars) |
| Screening | `woofer_seed.py, compatibility.py, angular_match.py, funnel.py, portfolio.py, fixed_preview.py` | Screen job (`woofer_seed.main`), level-only mismatch (`shape_mismatch`, `screen_xo_bands` — preserved result, do not retune), archive discovery, fixed-asset preview |
| Assembly & staging | `assembly_pose.py, stage_plan.py` | Pose resolution (placement policies `geometry_first_placement_v1` legacy flush vs `…_freestanding_v1`), StagePlanV1 packets |
| Combination & DSP | `combine.py, dsp.py, calibration.py, alignment_study.py, alignment_refinement.py` | Coherent multi-source sum (equal convention/quantity/normalisation/frame required; phase factor once), analog-prototype filter bank (decision 4: no biquads yet), CalibrationRecord admission |
| Crossover studies | `crossover_study.py, screen_calibration.py` | Stored study reports compared on `#/hw/compare` (“System design compare”); raw + null-masked pairs |
| Scoring | `score.py, speaker_score.py, balloon_metrics.py` | System objective versions; balloon DI/power metrics |
| Installed session | `installed_session.py, installed_replay.py, speaker_solve.py` | `select_assembly`, stored-field verification (`fields_case_record`), CPU replay (conjugate-once `exp(-iωt)→exp(+jωt)`, named-channel delay), the one GPU solve path |
| Reference solve CLI | `cli.py, support_gate.py` | `reference prepare|validate|solve|report` behind `gui_system_job.py`; support/clearance gate |
| Misc | `optimize.py, installed_work_audit.py, preview_identity.py, __init__.py` | — |

### 1.6 Job kinds (the only ways HW work executes)

| Kind | Worker entry | GPU? | Writes | Gate |
|---|---|---|---|---|
| `hw-screen` | `gui_system_job.py screen` → `woofer_seed.main` | No (`beat_cpu` only, enforced `data_hw_new.py:559`) | `system_runs/screens/<study>/woofer_seed.json` | Full spec/asset/driver validation in `screen_argv` |
| `hw-stage` | `… stage` → `system.cli reference prepare` | No | `<store>/system/<exp>/<case>/` (+ `stage_poses/`) | Mesh allow-list, bounded translation ≤2000 mm, safe ids (`data_hw_stage.py:78-114`) |
| `hw-validate` | `… validate` → `reference validate` | No | Case validate output | Case must resolve inside store |
| `hw-solve` | `… solve` → writes `<case>/<preset>_request.json` (job, never server) then `reference solve --backend beat_cpu` | **No — CPU despite the name** (bridge forces `beat_cpu`, `gui_system_job.py:57`) | Request JSON + BL results | **Decision 6**: refuses unless `HORNLAB_GUI_ALLOW_BL_SOLVE=1` **and** recorded decision-6 answer **and** `authorized_by` (`data_hw_stage.py:798-873`). Dead today. |
| `hw-installed-build` | `gui_installed_job.py build` | No | Review `job_id` stamp; case under `runs/gui_installed/cases/…` | Reviewed plan digest re-validated at launch **and** again at `POST /api/jobs` (`server.py:1192-1204`) |
| `installed-bem` | `gui_installed_job.py solve` | **Yes** (child sets `HORNLAB_GPU_LOCK=refuse`, `jobs.py:569-573`; name deliberately avoids `hw-` prefix) | Approval record + receipt | GPU-busy hard refusal (never queued), review digest, **decision 6**, approval-once (`data_installed_plan.py:392-401`). Dead today. |

Cross-cutting: one `hw-*` system job at a time + live CPU-lane holder refusal
(`jobs.py:466-483`); plain `POST /api/jobs` re-validates installed reviews
before spawn; running `installed-bem` cannot be cancelled from Jobs by design
(`jobs.py:680-685` — “Stop watching” in the workspace; solve continues to its
receipt). Preview == launch everywhere: `POST /api/preview` runs the same
`build_argv` validation and prints the exact command that will execute.

---

## 2. Route & navigation ledger

Nav (`index.html:53-60`, group “Horn + woofer”): Overview, Quick two-way,
New system, Installed, Screens, Cases, Readiness.

| Route | Nav? | View fn | Notes |
|---|---|---|---|
| `#/hw` | ✓ “Overview” | `viewHwOverview` (`hw.js:417`) | Actually a **Designs table** (see §3.1 drift note) |
| `#/hw/quick` | ✓ | `viewHwQuick` (`hw_quick.js:84`) | |
| `#/hw/new` | ✓ “New system” | `viewHwNew` (`hw_new.js:502`) | 4-step wizard |
| `#/hw/launch` | ✗ hidden | `viewHwLaunch` (`hw_new.js:1941`) | Mode tab inside wizard file; nav highlights “New system” |
| `#/hw/discover` | ✗ hidden | `viewHwDiscover` (`hw_new.js:2458`) | Mode tab; read-only cohort discovery |
| `#/hw/installed` | ✓ | `viewInstalled` (`hw_installed.js:123`) | A/B slots workspace |
| `#/hw/screens` | ✓ | `viewHwScreens` (`hw_screen.js:355`) | |
| `#/hw/screen/<16hex>` | ✗ hidden | `viewHwScreen` (`hw_screen.js:476`) | 4 tabs |
| `#/hw/cases` | ✓ | `viewHwCases` (`hw.js:224`) | BL-staged case ledger |
| `#/hw/case/<exp>/<case>` | ✗ hidden | `viewHwCase` (`hw.js:1724`) | Tabs Overview/3D/Response/Directivity |
| `#/hw/case/<exp>/<case>/crossover` | ✗ hidden | `viewHwDsp` (`hw_dsp.js:283`) | DSP workbench |
| `#/hw/compare` | ✗ hidden | `viewHwCompare` (`hw_compare.js:295`) | Nav highlights “Cases” |
| `#/hw/readiness` | ✓ | `viewHwReadiness` (`hw.js:2472`) | Decisions/risks board |

Router table `app.js:333-348`; nav-active mapping `app.js:417-424`.

---

## 3. Per-view inventory — controls, charts, backend

Effect tags: **R** read-only · **W** writes repo state · **L** launches job.

### 3.1 `#/hw` — Designs (nav label “Overview”)

- **Controls:** text filter `#hwp-q`, state filter select (all/solved/analysed/blocked),
  ★ Favorites toggle, per-row **Open / Crossover / Compare / Open in Installed**,
  toolbar links to Quick / Installed library / New combination / New system / Screens / Readiness (`hw.js:476-569`).
- **Charts:** none. Per-row cabinet schematic (`figSvg`, `hw.js:442`) + KPI pills.
- **API:** `GET /api/hw/designs` → `data_hw_design.hw_designs` (composes `hw_cases` +
  stage plans + driver catalogue + `calibrations/index.json` + study reports; 20 s TTL cache);
  `GET /api/favorites`.
- **Effect:** R. Disk: `system_runs/system/<exp>/<case>/` manifests.
- ⚠ **Drift:** header comments (`hw.js:5,414`) still describe KPIs/seven-step story/next-step
  fed by `GET /api/hw/overview`. That view no longer exists; `/api/hw/overview` is served
  (`server.py:783`) but **called by no JS** (covered only by `tests/system/test_gui_hw.py:378`).

### 3.2 `#/hw/quick` — Quick two-way check

- **Controls:** horn / woofer / compression driver / box / net volume / tuning / port area /
  crossover / minimum loading; **Check** submit (`hw_quick.js:108`); per-woofer **Use**;
  **Download result (JSON)**. Vented-only rows hidden for sealed box.
- **Charts (bespoke `chartSvg`, imports no `charts.js`):** “Beam width at −6 dB”
  (log Hz 20–2500, 0–180°, dashed XO line; horn H/V + woofer curves) and
  “Bass level at 1 m, half space” (dB SPL, rated vs max). No hover/zoom.
- **API:** `GET /api/hw/quick-options`, `GET /api/hw/quick?all=1&…` →
  `data_hw_quick` → `system.quick_two_way` + `driver.catalog` + `meh.drivers` + favorites.
  Horn resolution (`_find`, `data_hw_quick.py:36-49`): exact Explorer snapshot key, or
  design-hash prefix ≥8 chars with verify-tier-wins tie-break.
- **Effect:** R, CPU. **Writes nothing** — the only HW surface that leaves no artifact.

### 3.3 `#/hw/new` wizard · `#/hw/launch` · `#/hw/discover` (`hw_new.js`, 2,735 lines)

- **Controls (wizard):** 4-step stepper — **1 Horn** (asset cards radio;
  `Load all saved horns (slower)` widens 40→200) → **2 Woofer drivers** (checkboxes) →
  **3 Box limits & targets** (full spec editor + name, `Save as…` with replace-confirm) →
  **4 Review & screen** (live `POST /api/preview` command text, driver preview cards,
  **Launch screen**). Step gates in §4.1. `spec/save` writes `examples/systems/user/<name>.yaml`
  after parser round-trip; screenability gate = vented + round port (checked server-side,
  surfaced to user late in step 4).
- **Quick launch:** saved-spec picker (committed example + valid user specs; invalid listed
  unselectable) + asset select + drivers + preview/launch. **No spec editor.**
  ⚠ `viewHwLaunch` is a **verbatim fork** of wizard steps 1/2/4 (same five fetches, same
  gates, same job post duplicated at `hw_new.js:1941-2400` vs `:502-1900`) — two maintenance
  copies of one flow.
- **Discover:** cohort-size picker (8/12/24), read-only deterministic archive table
  (`POST /api/hw/archive-discovery` → `system.portfolio`); row click deep-links into the
  wizard at step 2 (`#/hw/new?run=&design=&step=2`).
- **Charts:** none anywhere in the file (stepper chips, `<pre>` command, HTML cards/tables).
- **Effect:** R + W (spec save) + L (`hw-screen`, CPU). Fixed-horn preview endpoint
  (`POST /api/hw/fixed-asset|fixed-preview` → `system.fixed_preview`) is pure.

### 3.4 `#/hw/screens` + `#/hw/screen/<id>`

- **Controls:** list (row click → detail); detail tabs **Shortlist / Trade-offs / Rejected /
  Panel fit**; shortlist column chooser (`?cols=`), sortable headers, radio Pick;
  **Check in Boundary Lab…** (enabled only when picked row carries a `box`).
- **Charts:** Trade-offs scatter (shared `charts.js chart()`; axes = match error H/V dB²,
  F3 Hz, port velocity ×limit, excursion margin dB, footprint m², mounting distance mm —
  `AXIS_META hw_screen.js:116`; X/Y selects, click-dot select, deterministic jitter,
  ResizeObserver redraw). Panel-fit tab: bespoke front-baffle SVG (`drawBaffle`) with
  row picker, demo-vs-real transducer toggle, height/port-area sliders (200 ms debounce →
  `POST /api/hw/panel-fit` pure geometry fit).
- **API:** `GET /api/hw/screens|screen/<id>|plans`; `POST /api/hw/stage-preview` via dialog.
- **Backend:** `data_hw_screen` (study JSON read verbatim; `pareto_ids` recomputed in Python).
- **Effect:** R → stage (CPU job via shared dialog).

### 3.5 `#/hw/cases` — BL case ledger

- **Controls:** filter chips (all/solved/staged/refused vocab), **Show superseded / empty**,
  grouped rows with per-row links (case, compare, readiness).
- **Charts:** none (KPIs only).
- **API:** `GET /api/hw/cases` → `data_hw.hw_cases` (manifest integrity-checked reads;
  registry `docs/research/system_woofer_2026-11-18/readiness.yaml`).
- **Effect:** R. Declared-but-absent rows are surfaced (`declared_missing`), not hidden.

### 3.6 `#/hw/case/<exp>/<case>` — case page (tabs Overview / 3D / Response / Directivity)

- **Controls:** probe select, phase wrapped/unwrapped toggle, Fit-solved-band/Full-range,
  **Edit design / Stage variant…**, **Validate**, **Prepare simulation…**, Crossover link,
  Compare tab-link. URL carries `?probe=&phase=`.
- **Charts:**
  - *Overview:* bespoke dual-elevation SVG (`drawGeometry`, front x–y + side z–y, shared
    scale, mm dimensions, 100 mm bars, area-equivalent driver/port circles).
  - *3D:* `hw3d.js mountHw3D` (three.js) from `GET /api/hw/mesh?part=box|horn`; Iso/Front/
    Side/Top, Reset fit, cabinet opacity (Opaque/85/45/15%), Horn on/off, driver/port role
    toggles, mesh-net style. Fallback = the elevation drawing.
  - *Response:* per-excitation SPL `chart()` (ylab “dB SPL per 2.83 V | per 1 m/s”) +
    phase chart (wrapped ±180° or unwrapped), not-solved band tint.
  - *Directivity:* `polarMap()` level re own 0°, ±90°, H=300, dB legend.
- **API:** `GET /api/hw/case|steps|basis|mesh|poses|solve-presets|authorization|solve-request|request-builder`;
  `POST /api/hw/stage-preview`.
- **Effect:** R + L(CPU `hw-stage`, `hw-validate`). **Solve button permanently rendered
  disabled** (`data-locked="decision-6"`, `hw.js:1281`); typing the unlock word only
  changes a message — no client enable path exists.

### 3.7 `#/hw/case/…/crossover` — DSP workbench (`hw_dsp.js`)

- **Controls:** crossover type, XO Hz, per-channel gains, relative delay, polarity,
  ≤2 PEQ bands, phase wrapped/unwrapped, **Scenario** (CalibrationRecord) select,
  calibration-record select, probe-cut frequency, preset Apply/Save/Delete/
  **Reset to committed defaults**, data-quality table, verdicts table.
- **Charts:** per-channel filtered SPL + phase (wrapped/unwrapped); **Combined level/phase
  only when `calibrated_total` exists**; H/V cuts (dB re own 0°, −6 dB line).
- **API:** `POST /api/hw/dsp-preview` (sole data source) → `data_hw_dsp.hw_dsp_preview`
  (filter bank + `validate_dsp_point`); `GET /api/hw/calibrations?case=` →
  `data_hw_calibration` (server resolves record by id; client-built records never reach the sum).
- **Effect:** CPU recompute, no job. **Every control disabled unless a validated
  CalibrationRecord is admitted** (`hw_dsp.js:464,481` — “Locked: no validated
  CalibrationRecord.”) — decision 3 open. Presets are `localStorage` only: GUI state
  outside the store’s provenance (§7).

### 3.8 `#/hw/compare` (hidden route)

- **Controls:** mode switch **A/B vs 2×2 matrix**; five canned pair chips; free A/B case
  pickers; **⇄ Swap A and B**; plus a second embedded block, **System design compare**
  (multi-select 2–4 crossover-study reports → **Compare selected** → Pareto scatter +
  per-point metrics).
- **Charts:** per probe×excitation ratio `|B_a/B_b|` (dB) and Δphase (wrapped) line charts;
  study Pareto scatter (bespoke SVG; axes xo_ripple_db, null-masked ripple,
  vertical_cancel p90/worst, seat_variation_db, eq_max_boost_db, directivity_step_abs_db);
  2×2 matrix as HTML grid with closing-edge link.
- **API:** `GET /api/hw/compare?a=&b=`, `/compare-matrix?keys=`, `/cases`, `/basis/<a>`
  (**frequency grid borrowed from basis — compare payload carries no `frequencies_hz`**,
  `hw_compare.js:13-17`), `/studies`, `/study-compare`, `/study`.
- **Effect:** R. ⚠ The five default pairs + matrix are **hard-coded 2026-11-18…20 case
  dirs** (`hw_compare.js:106-132`); present today, undiscoverable, will refuse silently if pruned.

### 3.9 `#/hw/installed` — solved-speaker workspace (newest surface)

- **Controls:** toolbar **Open solved speakers** (library: search/state/box/grid filters,
  cursor paging, **More (N speakers)**) and **New combination** (builder: Source =
  Clone A / Clone B / Exact run+design; cabinet, model full/half, grid; placement radios
  **Spacing-first 220 mm/+80 default** vs Historical flush; **Review solve plan** →
  **Prepare geometry (CPU)** / **Run one installed BEM solve**, each behind
  preview→confirm). Slots A/B each carry a DSP rail: type, XO (700–1300 Hz), gains,
  delay (0–1.5 ms, named channel), polarity, ≤2 PEQ bands, **Align phase at crossover**,
  **Check tolerances**, **Find better settings** (bounded fit → Apply candidate/Dismiss),
  Revert/Reset; pair bar: Swap, Duplicate as B, Copy filters A→B, Link filters, Undo.
  **Save comparison** (title input), **Export settings (.json)**, **Export plot (.png)**;
  legacy “Technical details” disclosure (raw case-path open, strict compare form,
  pre-manifest control). Library auto-collapses on pick; DSP rail is sticky.
- **Charts:** linked role-coloured 3-D per slot (`hw_installed_visuals.mountInstalled3D`;
  camera mirrored A↔B; union size widens shared scale, centre is always own assembly);
  dimensioned x=0 section SVG (`sectionSvg`: spacing/projection/cabinet-top/baffle dims,
  clearance witnesses, Horn/Woofer/Cabinet labels); chart tabs **Combined level**
  (dB re on-axis @XO sample), **Vertical window** (dB re own on-axis mean, −6 dB line,
  nominal + worst-case envelopes), **Phase & cancellation** (woofer−horn phase deg +
  cancellation dB, −3 dB line); shared frequency cursor slider + arrow keys.
- **API:** GET `installed-library|installed-detail|installed-geometry|installed-pairs|
  installed-pair|installed-receipt|installed-selection|installed-case|installed-compare`;
  POST `installed-replay|installed-fit|installed-pairs/save|installed-plan`;
  jobs `hw-installed-build` (CPU) / `installed-bem` (GPU) via `/api/preview` + `/api/jobs`.
- **Backend:** `data_installed_library` (metadata scan of 4 roots: `system_runs/<campaign>/cases`,
  `speaker_cases/`, `runs/speaker_cases/`, `runs/gui_installed/cases/`; opaque refs;
  solved-first ranking + duplicate grouping client-side), `data_installed_geometry`,
  `data_installed_replay` → `system/installed_replay`, `data_installed_plan` (review records
  under `runs/gui_installed/reviews/`, reuse matching, identity adoption, approval-once,
  receipts).
- **Effect:** R + W (pair saves, review/approval/receipt records) + L. Replay is CPU-only
  research-normalised (explicitly **not calibrated SPL**). Known live defect: several new
  E1 explicit-geometry cases read “solved” in metadata but fail `fields_case_record`
  verification on open (`REFUSED_STORAGE`) — correct refusal, producer/reader mismatch in
  the Engineering lane; `_r2`/`D60_F3_r2` rows for the same horn verify and open.
  ⚠ One legacy button hard-codes a case path and renders “Unexpected ok” on success
  (`hw_installed.js:1417-1422`).

### 3.10 `#/hw/readiness`

- **Controls:** none (pure board). KPIs + decisions table + risk register (level pills,
  evidence text). `GET /api/hw/readiness` → `data_hw.hw_readiness` over `readiness.yaml`
  + live case counts. Effect: R. This page is the in-GUI home of §8’s gates.

---

## 4. Button press order — the four happy paths

Enforcement key: **[gate]** = code blocks progress · [implied] = layout-suggested only.

### 4.1 New system wizard → screen → Boundary Lab → stage → validate → (locked solve)

1. **New system…** (Designs toolbar) → `#/hw/new`. Step 1: pick horn asset card
   (or arrive via `?design=&run=` deep link → `POST /api/hw/fixed-asset`).
   **[gate]** Next needs a *screenable* asset (`MAGNITUDE_ONLY|EXACT_COMPLEX`).
2. **Next: woofer drivers →** **[gate]** ≥1 driver checkbox.
3. **Next: box limits and targets →** spec editor; every edit auto-fires
   `POST /api/hw/spec/validate` (250 ms debounce). **[gate]** Next needs `validation.ok`
   + screenable horn + `vented` + round port.
4. Name + **Save as…** → `POST /api/hw/spec/save` (collision → replace confirm);
   sets `specPath`, without which preview returns null. **[gate]**
5. **Next: review the screen →** → `POST /api/preview {kind:"hw-screen"}` (exact command).
   **[gate]** **Launch screen** disabled while reasons outstanding / preview not ok /
   an `hw-*` job running.
6. **Launch screen** → `POST /api/jobs{hw-screen}` → poll `/api/job/:id` (2 s) →
   **Open screen <id> →** (parsed from job log `study_id`).
7. Screen detail: **Pick** a shortlist row → **Check in Boundary Lab…**
   **[gate]** enabled only when the row has a `box`.
8. Stage dialog: mesh/group/placement/experiment/box controls → auto
   `POST /api/preview` + `POST /api/hw/stage-preview`. **[gate]** **Stage + validate**
   disabled until a server command exists and placement has no error.
9. **Stage + validate** → `POST /api/jobs{hw-stage}` (validation runs inside the job) →
   clearance verdict → **Open the new case →**.
10. Case page: **Validate** **[gate: rendered only when `state==="staged"`]** →
    `POST /api/jobs{hw-validate}` (note: **no preview step**, unlike stage).
11. **Prepare simulation…** → presets/authorization/request-builder fetch → **Solve**
    rendered **disabled, `data-locked="decision-6"`**; typing the unlock word changes a
    message only. End of the line until §8 decision 6 is recorded.

[Implied] The wizard stepper itself can jump to any step (`hw_new.js:836-844`, no
disabled state) — order is enforced by each step’s own button gate, not the stepper.
`Review all drivers with current spec →` is an intentional gated shortcut to step 4.

### 4.2 Quick launch from saved spec (`#/hw/launch`)

Mode switch **Quick launch — from a saved spec** → pick spec (committed/saved valid only)
→ horn select (**Load all saved horns (slower)** if URL names an unloaded asset) →
driver checkbox(es) → any change auto-previews (250 ms) → **[gate] Launch screen**
needs spec + loaded screenable asset + ≥1 driver + `preview.ok` + no running job →
`POST /api/jobs{hw-screen}` → **Open screen <id> →**.

### 4.3 Case page variants

**Edit design / Stage variant…** opens the same stage dialog pre-seeded from the case
(source, box, offsets, pose/group ids, design hash) → §4.1 steps 8–9.
**Validate** as §4.1 step 10. **Crossover** → DSP workbench: any field change auto-posts
`dsp-preview` (or explicit **Recompute (CPU only)**); scenario/record changes re-post with
the current point. **[gate]** whole form disabled without an admitted CalibrationRecord.

### 4.4 Installed workspace

1. **Open solved speakers** → filters + **Search** → library rows.
2. Row **Pin as A** / **Compare as B** → detail + section + full geometry load →
   automatic replay preview; library collapses. **[gate]** none — any row may be pinned;
   verification happens on open (refusal shown honestly).
3. DSP rail edits (220 ms debounce) → replay preview; **Check tolerances** → check-mode
   verdicts; **Align phase at crossover** → bounded align; **Find better settings** →
   `installed-fit` candidate → **Apply candidate / Dismiss**.
4. **New combination** → Source (Clone A/B disabled while slot empty **[gate]**, or Exact
   run+design) → cabinet/model/grid → placement radios (spacing-first 220/+80 default).
5. **Review solve plan** → `POST /api/hw/installed-plan` → review record (identity, pose,
   clearance/support, cost, reuse candidates with **Open existing result** links).
   **[gate]** refusal clears the review id — no launch controls render.
6. Conditional: **Prepare geometry (CPU)** only if `needs_build`; **Run one installed
   BEM solve** only if `!exact_hit`; on exact hit the page states opening needs no solve.
   [Implied] Prepare→BEM order is **not client-enforced** — both render from one review;
   only the server refuses a premature solve.
7. Either → `confirmAndLaunch`: **preview first** (`POST /api/preview` with `review_id`) →
   renders exact command + **Confirm — …** / **Not now** → `POST /api/jobs`.
   Server-side approval-once enforced; second approval refused with explanation.
8. Poll job + receipt (2 s); **Stop watching** (solve continues); on receipt →
   **Open result / compare with A**.
9. Independently: title + **Save comparison** → `POST /installed-pairs/save` (identity-bound
   slots, atomic replace, revision check); saved pair reopens both slots with saved DSP.
   [Implied] Save is enabled with no A slot and silently returns.

---

## 5. End-to-end user workflows (story level)

**A. Pure horn → loudspeaker (the intended funnel).** Run a horn search → Run detail or
Elites or Explorer → *Use in system / Try with a woofer* (§6) → wizard/quick with that horn
preselected → screen (CPU) → stage in Boundary Lab (CPU) → case DSP (locked sum until
decision 3) → solve (locked until decision 6) — *or* Installed: pin solved speakers →
DSP replay/fit (works today, CPU) → new combination → plan review → build (CPU, works) →
one BEM solve (locked until decision 6). **Today the funnel walks to the locked doors;
everything before them works.**

**B. Woofer-first.** New system wizard with a non-screenable horn stops at step 1 with the
reason; box-top driven by `feasible_boxes`/panel-fit; shortlist trade-offs are the first
real decision surface (Pareto scatter + rejection ledger).

**C. Case-centric (returning user).** Designs table (`#/hw`) → case → Response/Directivity
bases → Crossover workbench (read-only until calibration admitted) → Compare. This is the
“ledger” personality of the GUI: evidence first, actions gated.

**D. Verification of a screened pair.** Screen detail Panel-fit tab (pure geometry) →
Check in Boundary Lab → stage+validate verdict is the first physical-clearance evidence;
acoustic shadowing remains a diagnostic with no hard % limit (owner amendment 2026-12-14 —
2-D overlap is not a collision; only finite 3-D penetration / clearance < `c_req` refuses).

---

## 6. Cross-app connectivity (pure-horn ⇄ horn+woofer)

### 6.1 Seams that exist (verified in code)

| Direction | Seam | Mechanism |
|---|---|---|
| Run detail → HW | **Use in system →** (`app.js:6506`, only when `best_hash`) | `#/hw/new?design=<best_hash>&run=<id>`; wizard resolves exact asset by hash+run (`fixed-asset`) |
| Elites → HW | Card **Use in system →** (`app.js:6016`) | Same `#/hw/new?design=&run=` deep link |
| Explorer horn → HW | **Try with a woofer →** (`explorer.js:1571`) | `#/hw/quick?horn=<explorer key>`; backend `_find` accepts exact snapshot key **or** ≥8-char design-hash prefix, verify-tier wins (`data_hw_quick.py:36-49`) |
| Overview → HW | KPI **Open decisions → readiness** (`overview.js:352`) | `#/hw/readiness` |
| HW picker ← runs | Wizard step-1 assets | `system.horn_assets.inventory_runs()` streams `runs/*/designs/<hash>` into `HornAsset` rows (source basis derived per asset: per-input normalisation, distance, origin, time convention) |
| Installed builder ← runs | Source = Exact run+design | `installed_selection(run, design, box, model, pose)` → `installed_session.select_assembly` (read-only resolution; never builds/solves) |
| HW Designs → Installed | Row **Open in Installed** (`hw.js:487`) | `#/hw/installed?mode=library&horn=<design match>` |
| HW internal | Screens→stage dialog; wizard→screen detail (`Open screen <id>` from job log); discover→wizard step 2; case→crossover/compare; compare matrix→pair links | All hash links / shared dialog (`openHwStageDialog`) |
| Favorites | Starred runs/designs surface in Designs table, Quick check, Acoustic Fields | `docs/favorites/FAVORITES.yaml` (append-only; un-star = retire) |

### 6.2 Seams that do **not** exist (one-way doors & missing links)

- **No HW view links back** to `#/run/…`, Explorer, Elites or Campaigns (grep: zero
  `#/run/` / `#/explorer` hrefs in `hw*.js`). Provenance is visible as text (run ids,
  hashes) but not navigable HW → horn. A senior plan should treat “case page shows its
  source run/design as links” as new work, not a fix.
- **DI has no HW seam at all.** DI navigation is Explorer-internal; it cannot name a
  cabinet, model, grid, placement or DSP point, and its plan arms produce unbuilt child
  hashes `resolve_case` cannot resolve. The honest DI→HW path today is:
  DI experiment-save → Explorer launchpad search job → new run → *Use in system*.
  (Earlier options A–D assessed: link-outs → spec mapping → candidate-to-plan → verdicts-
  as-evidence; verdicts must not become DI evidence without schema bump + calibration labelling.)
- **Installed ids never join to Bayes/Explorer.** `physical_identity`, Explorer
  `physical_id` and horn `asset_id` are independent digests by contract; HW screens’
  16-hex `study_id` collides in name only with Bayes studies.
- **Screens/studies naming collision:** “study” = HW screen (16-hex), HW crossover-study
  reports (files under store), and Bayes registry rows — three objects, one word (§7).
- **No HW→horn-search feedback:** a staged case’s horn cannot be sent back into
  Compose/Launch/Sandbox with preselection; horn identity enters HW only as a finished
  design hash.

---

## 7. Duplication, drift & dead surfaces (senior attention list)

1. **Three case libraries, three state vocabularies.** `#/hw` Designs (composed view),
   `#/hw/cases` (BL ledger: staged/solved/refused), Installed library
   (solved/build_only/needs_attention). Overlapping cases, different names/tokens.
2. **Two DSP surfaces.** Crossover workbench (`hw_dsp_preview`: CalibrationRecord admission,
   committed-spec defaults, localStorage presets) vs Installed rail (`installed-replay`:
   verified-field admission, URL-carried points, pair saves). Same fields, different
   admission rules, no shared point model.
3. **Three compares.** Case A/B + 2×2 matrix; embedded System-design (study) compare;
   Installed strict matched A/B + saved pairs. Three identity families.
4. **Three spec surfaces.** Wizard editor (only writer), Quick-launch picker (no editor),
   Installed builder draft (different object: box/model/grid/placement, not the spec schema).
5. **Dead/drifted surfaces:** `/api/hw/overview` + `hw_control_summary` (no JS caller);
   `/api/hw/installed-selection` (comment-only caller); `#/hw` header comments describing a
   removed overview story; hard-coded compare pairs (`hw_compare.js:106-132`); hard-coded
   installed test path with inverted ok-logic (`hw_installed.js:1417`); `data_hw_design`
   swallows driver-catalogue failures (`except Exception: catalogue = []`) — silent degrade.
6. **Two 3-D builders** (`hw3d.js` case meshes vs `hw_installed_visuals.js` installed
   payloads) on shared `view3d.js` primitives; role/colour/camera logic duplicated.
   `hw_quick.js` carries a third, bespoke chart engine whose `chartSvg` export is imported
   by nobody; `drawChart`/`paddedRange` re-declared per HW file instead of shared.
7. **Tab mechanics inconsistent:** case/screen tabs are route links (full re-render);
   installed chart tabs and compare modes are in-page buttons (state preserved).
8. **`viewHwLaunch` verbatim fork** of the wizard (§3.3) — highest-risk duplication to retire.

---

## 8. Gates & owner decisions (why two buttons are dead)

`readiness.yaml:44-49` — **decisions 1–6 all `status: open`** (verified 2026-12-16):

| # | Question (short) | Blocks in GUI |
|---|---|---|
| 1 | Demo transducer shape for v0, or procure maker CAD (12PR300)? | Real driver shape: panel-fit “real” mode, real-shape staging |
| 2 | Taller fronts allowed + re-screen, or keep 371 mm? | Taller-front re-screen |
| 3 | Channel-calibration policy (recommendation: explicit CalibrationRecords) | **Crossover system sum** — workbench locked (§3.7) |
| 4 | Analog DSP prototypes vs digital biquads now? | Biquad realisation (PEQ here is analog-prototype) |
| 5 | Far-field/observation standard declaration | Declared listening-window curves (2 m cuts ≠ DI/power) |
| 6 | BL solve authorization: typed record vs free-form token? | **Both solves**: `hw-solve` (button disabled) and `installed-bem` (always refuses). Recommendation on file: typed record (who/why/scope) into case manifest. |

Consequences to design around: the Installed builder’s **Run one installed BEM solve**
is rendered as a primary action yet can never succeed today — refusal appears only after
Preview. Any recompilation must either record decision 6 or render locked actions with
gate + next step inline (ideally both: gate-aware affordance now, unlock on recording).

Other hard rules already encoded: spacing-first placement for new freestanding designs
(vertical axis spacing set from crossover/listening window first — 220 mm start for the
10PR320 900–1000 Hz study — then fore–aft; 2-D overlap is not a collision); one constant
beam angle per horn (owner rule, affects what “screenable/good” means upstream);
`HORNLAB_GPU_LOCK=refuse` for unattended/measurement jobs; never delete `runs/.gpu.lock`.

---

## 9. What is solid — protect during any recompile

- **Preview == launch** (same `build_argv` validation, exact command shown) on every job kind.
- **Installed review discipline:** digest-bound plan → explicit confirm → worker receipt;
  stored-reuse short-circuit (exact verified hit ⇒ no solve, button absent); approval-once.
- **Honest refusals:** unverified stored cases refuse on open; `SCREEN_ONLY`/`PHASE_UNAVAILABLE`
  tokens are never laundered into PASS; merged rankings across identities are refused in UI.
- **Lane discipline:** one system job at a time; CPU-lane lock respected read-only; GPU lock
  machine-wide; `installed-bem` child re-acquires with `refuse`.
- **Performance:** disk-backed run-summary cache + TTL caches (restart: `list_runs` 149 s → 1.0 s);
  single-flight GETs.
- **Tests:** 17 HW/installed GUI test files (`tests/system/test_gui_hw*.py`,
  `test_gui_installed*.py`, `tests/test_gui_hw_lifecycle.py`) + node lifecycle harnesses
  (`tests/gui_hw_lifecycle.mjs` etc.). Backend behaviour is heavily pinned; frontend
  coverage is harness-level, not real-browser (browser verification remains owner-eyeball).

---

## 10. Senior judgement — keep / merge / kill, and a sequenced plan

**Verdict:** the loudspeaker portion is *two half-products* (Boundary-Lab case ledger +
Installed workspace) plus three feeders (Quick, Wizard, Screens), sharing a backend but not
a case model, DSP model, compare model or vocabulary. The backend (`system/` + `data_hw*`)
is sound and identity-honest; recompilation should be **navigation + object-model
unification in the frontend/read-models**, not a scoring or solver rewrite.

| Surface | Judgement |
|---|---|
| Designs `#/hw` | **Keep as the one front door**, rename honestly (nav “Overview” → “Designs” or rebuild the promised overview). Absorb Cases as a filter/view of the same scan. |
| Cases ledger | **Merge** into Designs (same rows, state filter). Retire separate vocabulary; map BL states onto the unified state pills. |
| Quick two-way | **Keep** — cheapest honest entry; fold its bespoke charts onto `charts.js`. Decide artifact policy (today: writes nothing). |
| Wizard + Quick launch | **Merge to one** (kill the fork); one spec editor reused by both modes. |
| Screens | **Keep** (only woofer-selection decision surface). Rename “study_id” in UI copy to avoid Bayes collision. |
| Case page + Crossover | **Keep as one case page** with DSP as a tab (not a separate route family); presets must move from localStorage into store records with provenance. |
| Compare (×3) | **Merge to one compare** with modes (case-pair / matrix / study-set / installed-pair); delete hard-coded pairs, seed from case library. |
| Installed workspace | **Keep — it is the best-built surface** (sticky rail, linked 3-D, review→receipt). Make it the template for DSP/compare UX elsewhere; fix the hard-coded legacy button; ellipsize library rows already done. |
| Readiness | **Keep, demote** to a checklist strip on Designs/case pages + keep the board. Its decisions gate §8 and belong next to the locked buttons. |
| Dead endpoints | **Delete or wire:** `/api/hw/overview`, `hw_control_summary`, comment-only `installed-selection` caller. |

**Sequenced plan (for the senior agent to cost/own):**

- **Phase 0 — decisions:** record decision 6 (unblocks both solves; typed-record form
  already recommended in `readiness.yaml`) and decision 3 (unblocks DSP sums), or formally
  defer with gate-aware locked-button rendering. Nothing below makes the locked doors work.
- **Phase 1 — honesty & seams (small):** source-run links HW→horn (§6.2); gate-aware locked
  buttons (reason + decision link inline); remove hard-coded paths/pairs; catalogue-failure
  surfaced in Designs; preset provenance decision (store records vs explicit local-only label).
- **Phase 2 — one loudspeaker IA:** Designs front door (Cases as view), one wizard,
  one compare, case page with DSP tab, Installed unchanged as compare-mode template,
  Readiness as checklist. Target nav: Loudspeaker group 7 → 4 entries.
- **Phase 3 — object unification:** one case scan/read-model feeding Designs/Cases/Installed
  library with unified state vocabulary (`solved / build-only / needs-attention` + BL staging
  substates); one DSP point model (admission badge differs: CalibrationRecord vs verified
  field); DI link-out seam (carry `{run, design_hash}` into wizard/installed builder —
  plan review remains the sole entry to any solve).

**Explicit non-goals:** do not route `installed-bem` through StudyService (second GPU
ledger); do not merge DSP admission rules to simplify controls; do not promote
`SCREEN_ONLY`/piston-proxy numbers into system claims; do not recompute cross-family
digests; do not touch frozen contracts (`01_CONTRACTS.md`) or objective identities.

---

## Appendix A — File inventory

Static (lines): `hw.js` 2,559 · `hw_new.js` 2,735 · `hw_screen.js` 1,705 ·
`hw_installed.js` 1,488 · `hw_compare.js` 1,307 · `hw_dsp.js` 1,192 · `hw3d.js` 835 ·
`hw_installed_visuals.js` 227 · `hw_quick.js` 138. Shared: `charts.js`, `view3d.js`,
`glossary.js`, `paramtips.js`. Backend: see §1.4. Workers: `tools/system/gui_system_job.py`
(90 lines), `tools/system/gui_installed_job.py` (168 lines).

## Appendix B — Endpoint index (`/api/hw/*`)

GET: `cases, case/<k>, basis/<k>, mesh/<k>, screens, screen/<id>, plans, poses, steps,
studies, study, study-compare, compare, compare-matrix, assets, drivers, specs, spec,
spec-defaults, quick, quick-options, calibrations, designs, overview (dead), readiness,
stage-options, solve-presets, solve-request, authorization, request-builder,
installed-selection, installed-case, installed-compare, installed-library,
installed-detail, installed-geometry, installed-pairs, installed-pair, installed-receipt`.
POST: `panel-fit, spec/validate, spec/save, fixed-asset, fixed-preview,
archive-discovery, dsp-preview, stage-preview, installed-replay, installed-fit,
installed-plan, installed-pairs/save` + `/api/jobs` kinds §1.6.

## Appendix C — State vocabularies (as rendered today)

BL cases: `staged / solved / refused` (+ superseded/empty flags). Designs filter:
all/solved/analysed/blocked. Installed library: `solved / build_only / needs_attention`
(+ `attention_reason` text; metadata “solved” ≠ byte-verified — §3.9). Screen rows:
kept (Pareto) / shortlist / rejected-by-stage. System tokens (backend):
`SCREEN_ONLY / REFUSED / PHASE_UNAVAILABLE` (`StatusToken`).
