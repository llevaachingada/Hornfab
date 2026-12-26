# Installed speakers in HornFab · architecture and implementation handoff

> **Finished, kept as history.** Now the Crossover tuner and Solved speakers pages. Status checked 2026-12-26: [register](README.md).

15 December 2026 · canonical checkout `C:/Users/hunte/Hrns/hornlab-search` · reviewed at `f69a3b8c` with live uncommitted spacing work. This is the implementation brief for the existing Horn + woofer GUI. It extends the [session contract](INSTALLED_SESSION_INTERFACE_2026-12-14.md), [readiness plan](../plan/HORNFAB_INSTALLED_SYSTEM_READINESS_AND_GEOMETRY_2026-12-14.md) and [owner placement rules](../../AGENTS.md). No new product shell, master plan, acoustic objective or scheduler.

**Owner outcome.** Choose two real speakers by name, inspect what was simulated, move a delay control and immediately see how the response changes, then change the physical assembly and deliberately request a new solve. Return the next morning to the result, settings and comparison. No terminal, pasted folders, YAML editing or need to remember hashes.

**Delivery order.** Ship a usable stored-case viewer and DSP audition first. Concurrently prepare physical selection and build. Connect deliberate single-job dispatch after the parent integrates those pieces. Finish with one end-to-end operator walkthrough. All numbered prompts in §9 are individually copyable. Each prompt relies on this document in the same checkout. The parent owns Git, integration, live service and GPU release. Implementing the launch path does not itself authorize consuming the live GPU or disturbing a campaign.

## 1. The experience to implement

Keep `#/hw/installed` as the canonical workspace. In the existing Horn + woofer landing page put **Open solved speakers** and **New combination** together. Add **Open in Installed** to compatible design, result and completed job rows. Standalone horn actions start a draft using its exact occurrence. Unsupported project types stay in their current views with a reason. Parse old links and preserve the old inspection/refusal details under **Technical details**. A user following an old link must not need to use the new library first.

### First use

1. **Open solved speakers** opens a compact searchable list. No empty path form. Show horn name or family and short design id, woofer and cabinet, spacing, projection, grid, result state and date. Prefer the most recent verified result or restore the last selected case. Never automatically claim the first directory is valid. Show candidates promptly while checking selected rows. Filter by solved/build only/needs attention, driver, box, horn, spacing and grid. Distinguish different observations of the same hash. Keep rejected or historic rows findable.
2. **Pin as A** freezes the case and its current DSP. **Compare with B** opens a second independently selected case. **Duplicate as B** uses the identical field with its own filter controls, the fastest way to understand a delay change. **Swap**, **Reset B**, **Copy filters A → B**, **Link filters** and **Undo** act on explicit targets. Show exactly what “same filters” includes. Do not copy pose, calibrated drive or normalization factors across sources by accident.
3. **New combination** or **Change geometry** forks a draft, with the prior solved result pinned as A. A BEM result never visually follows an unsolved moved horn. Show the draft geometry and the action needed to obtain fields. Restore the original pose to recover its verified results immediately.
4. **Review solve** shows a single summary of the differences, cost if known and reuse status. **Run one installed BEM solve** is the explicit GPU action. While running, keep A usable. Leaving the page does not cancel the job. Once verified, offer **Open result** or **Compare with A**, preserving current work. Never switch an active tuning session underneath the user.

### Desktop layout, adapted to the existing visual language

```text
Horn + woofer  /  Installed             Saved speakers    New combination    Jobs (1)
A  X04 · 10PR320 · 220 / +80       B  X08 · 10PR320 · 220 / +80       Swap   Save comparison
Side by side · different horns      51 frequencies · simulated sources       Details
┌─────────────────────────────┬─────────────────────────────┬───────────────────────┐
│ A    linked 3D view         │ B    same camera and scale  │ Editing B   Link A+B  │
│      or center section      │      dimensions and gap     │ Crossover     900 Hz  │
│      220 mm, +80 mm         │      220 mm, +80 mm         │ LR8    Gain    +2 dB  │
├─────────────────────────────┴─────────────────────────────┤ Delay woofer   29 µs  │
│ Combined level  /  Vertical window  /  Phase  /  Map      │ Polarity    EQ    ↺   │
│ Linked axes, signed cursor, measured samples, limit       │ Check tolerances      │
│ A ·····   B ━━━    hover or arrow keys for angle and Hz   │ Find better settings  │
├───────────────────────────────────────────────────────────┴───────────────────────┤
│ Worst angle and frequency · margin · nominal vs 25 settings · model limitations    │
└───────────────────────────────────────────────────────────────────────────────────┘
```

Illustrative layout only. Adapt existing type, spacing, tooltips, color tokens and light/dark themes. No giant status cards ahead of the plots. Keep the active case, pending edits and solve state visible. At narrower widths switch between A/B with a persistent shared plotted comparison and collapsible controls. Give the graph full width on demand. Fit 1366×768 without hiding the primary controls, test 1024 and 390 px. Preserve camera, panel, scroll and focus during updates. Use actual labels and numbers, not color alone. Every slider has a typed value with units, keyboard adjustments, reset, bounds and validation. Announce settled status, not every drag event. Follow [W3C slider guidance](https://www.w3.org/WAI/ARIA/apg/patterns/slider/) and [status message guidance](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html).

### Visual references and evidence

These are rendered from installed meshes and the stored fields. Use them to verify the live, data-driven view. Never ship these pictures as a fallback for a different case.

![Four actual assemblies and side sections](installed_speaker_gui_2026-12-15/fit.png)

![Vertical listening window with worst perturbations](installed_speaker_gui_2026-12-15/angles.png)

**One result in ordinary language.** “B stays within the vertical limit. Its lowest sampled point is 5.78 dB below the reference at −20°, 951 Hz. The smallest margin across all three checks is 0.22 dB.” Say which tolerance setting produced the limit. Show the limiting metric, its value, limit and headroom. An overall failure can come from ripple even if the vertical plot passes. Positive is headroom. Reserve “validated speaker” for actual supporting evidence.

## 2. Live architecture and decisions

All package paths below are relative to `hornlab_search/` unless prefixed by `tools/`, `tests/`, `runs/` or `system_runs/`. Inspect current symbols, not historical line numbers.

| Existing seam | Keep and extend | Important boundary |
|---|---|---|
| `gui/static/app.js`, `hw.js`, `hw_installed.js::viewInstalled` | Existing route, hash parameters, shell, lifecycle and links. Make viewInstalled the small coordinator and split new views into sibling modules. | Preserve `case,run,design,box,model,dx,dy,dz,open,a,b,mode` links. The current placeholder has no curve endpoint. |
| `gui/server.py::App._hw, App.post`, `gui/data_installed.py` | Existing selection, case and compare readers, typed refusals and host/Origin/JSON guard. | Old raw-path arguments are a compatibility concern. Resolve through an allowed-root adapter. No raw paths on new write or worker surfaces. |
| `gui/data_hw_design.py`, `data_hw_new.py`, `static/hw_new.js` | Display names, actual occurrence chooser, asset selection, preview and established control patterns. | Legacy experiment/case RunStore keys are not installed physical field identities. |
| `gui/static/hw3d.js::mountHw3D`, `view3d.js`, `charts.js`, `hw_compare.js`, `hw_dsp.js` | Add a payload provider with current default preserved. Share camera/role/material/disposal and chart primitives. | Existing mesh endpoint assumes separate box/horn parts. Existing DSP endpoint handles different reference units and its calibration gate must stay intact. |
| `system/installed_session.py`, `system/speaker_solve.py`, `search/speaker_fitness.py` | One selection, physical identity, builder, retained cases, typed failure, locked solve and verified reopen. | Use the public session for new work. A read or slider never calls auto. A valid field may have no score. |
| `system/speaker_score.py`, `system/alignment_study.py`, `system/dsp.py` | Installed component extraction, observation support, DSP bank, raw diagnostics, matched comparison. | Guard the historical sign convention. Keep the new physical-delay preview isolated from frozen scoring. |
| `gui/jobs.py::JobManager`, `tools/system/gui_system_job.py`, `gui/study_verify_exec.py` | Existing subprocess/log/status plumbing. Borrow the isolated worker and lock discipline. | Today's `hw-solve` is a CPU reference workflow using beat_cpu. Do not repurpose it. The generic GPU cancel path can invoke gpu-clean. Exclude this new job from that behavior. |

**Tested on disk.** `data_installed.installed_case` returned ok for all four rows, all with `score_present=False`. `alignment_study.validate_comparable` accepted nominal vs +80 and +80 vs +120. It correctly refused X04 vs X08 for different designs, frame origins and topology. The two horns' stored frame y origins are 415.919 and 407.709 mm, despite both posed axes being 314 mm. Preserve that distinction.

| Directory under system_runs/campaign_home_2026-12-11_epw8/cases/ (append /case) | Physical id prefix | 900 Hz margin, dB |
|---|---|---:|
| 40a696512195__10in_28L__control_nominal | 3df315a92d14 | −0.761 |
| 40a696512195__10in_28L__spacing220_p80 | e980b2832663 | −0.193 |
| 40a696512195__10in_28L__spacing220_p120 | 9f35cb20962b | −1.350 |
| 570524569ede__10in_28L__spacing220_p80 | d3f60ab13142 | +0.222 |

These are locally refined settings, not a promise that every optimizer returns the same point. Use the supplied [reference settings](installed_speaker_gui_2026-12-15/settings.json) to **replay** the exact settings before testing search. No production code should read these examples. CPU evidence scripts under `runs/analysis/senior_alignment_2026-12-15/` are local and ignored. Look at `plotfit.py`, `dsp_replay.py`, `fit.py` for test logic only. Avoid importing ad hoc scripts in the GUI.

## 3. State, identity and API contract

The parent should freeze these names in one small contract fixture before parallel work. Suggested module names are flexible. Do not invent an alternative solver-input hash.

- **Physical draft** contains an exact run/design occurrence, observed brief/exit and mesh recipe, a supported box/woofer pairing, model, named grid and placement. **Verified case** holds actual manifest, mesh and field digests. **DSP variant** binds a verified case and evaluation policy to an independently editable filter point. **Comparison** references A, B, their variants, relationship and viewing options. **Job** references one immutable reviewed draft. One selected B edit never mutates A.
- Keep one small browser controller with `slots.A/B, activeSlot, draft, comparisonMode, revisionBySlot, pendingBySlot, jobId`. Each slot holds `caseRef, verifiedIdentity, point, lastAppliedPoint, lastResult, status`. Keep large mesh objects outside serializable state. Distinguish dirty geometry, dirty DSP, pending tolerance evaluation and verified results. Derived output is current only when case identity, field digest, DSP digest, policy and revision match.
- Use opaque stable server-resolved references. Index bounded known campaign `cases/<id>/case`, direct `cases/<id>`, and configured `speaker_cases/<physical_identity>/<design_hash>` cache roots from `speaker_case_dir`. Dedup display by validated identity and field hash while retaining all occurrences. Keep conflicting hashes visible. Handle historical records separately. Start with metadata only and incrementally page results. No recursive archive scan, opening every NPZ, or meshing on page load. Explicit rescan, visible partial coverage and missing-root state. Use configured root paths and allow the canonical Windows junction by resolving the root itself first. Reject arbitrary drive/UNC paths, traversal, nested symlink escapes, ambiguous hashes and untrusted argv.
- Store named DSP variants and A/B selections independently from solver artifacts. A versioned JSON record under a dedicated GUI user-data folder, keyed by generated id with atomic replace and revision checks, is sufficient. Record complete physical and field identities, original occurrence, filter values, gain convention, policy version, title and timestamps. No NPZ, raw path or authorization in URLs or browser storage. Save / Save as / Revert, restore on reload, identify unavailable or changed fields and require explicit rebind. Export a settings JSON and plot PNG with case/grid/units, diagnostic status and research label. An export is not a device preset.

### Proposed calls in the existing App

Keep the three installed GETs working. All names in this table are proposed additions. Reuse the current JSON error conventions. A GET has no build, solve or dispatch effects. Serve compact typed JSON and finite numbers. Include units and explicit unavailable reasons instead of NaN, zero substitution or blank plots.

| Method and route | Request → response |
|---|---|
| GET /api/hw/installed-library | cursor, query and filters → rows + next_cursor + scan coverage. Each row includes ref, label, horn, driver, box, model, grid, spacing, projection if known, date and discovery status. |
| GET /api/hw/installed-detail | ref → server validation, identity, basis, signed axes, placement witnesses, model assumptions, capabilities, available fitting ranges, defaults and provenance. No silent repair. |
| GET /api/hw/installed-geometry | ref or verified build id, part/detail → scale in mm, role-aware geometry, bounds, axis and reference markers, center-section polylines, clearances, source digest. Lazy load by selected slot. |
| POST /api/hw/installed-replay | verified ref + expected physical and field digests, revision, point, detail=preview/check → component and sum series, diagnostic and support records, limits and actual sampled values. Pure CPU. |
| POST /api/hw/installed-fit | same binding + explicit bounded ranges, budget and objective version → candidate, before/after, evaluated count and completion status. Use an existing bounded CPU worker for a slow fit. Do not auto-apply. |
| GET /api/hw/installed-pairs and POST /api/hw/installed-pairs/save | list/read and explicit named save, including A-only. Separate from physical cache. |
| POST /api/hw/installed-plan | typed assembly draft → resolved selection/geometry summary, required preparation, exact reuse candidates, missing data or refusal and review digest. A pure plan cannot produce missing mesh evidence. |
| POST /api/preview and /api/jobs | allowlisted kind + reviewed arguments → exact command/resource preview and explicit build or solve job. Check launch authority on the jobs route itself. |
| GET /api/jobs and /api/job/<id> | extend existing job view with safe stage, attempt id, result ref, timestamps and typed failure. Recover by id after reload. |

Sample replay body after resolution. Use full hashes in real requests. The point uses a positive magnitude and named physical channel. Internally represent zero consistently.

```json
{
  "ref": "server-issued-case-ref",
  "expected": {"physical_identity": "full-sha256", "fields_sha256": "full-sha256"},
  "revision": 17,
  "detail": "check",
  "point": {
    "xo_hz": 900, "slope": "LR8", "delay_channel": "woofer", "delay_ms": 0.029290764829034182,
    "horn_gain_db": 2.25, "woofer_polarity": 1, "woofer_peq": [],
    "normalization": "relative_at_nearest_xo_sample"
  }
}
```

Echo ref, revision, identity, point and policy digest. Return `freqs_hz, angles_deg, normalization_sample_hz, level_reference, series, vertical, metrics, tolerance, support, warnings`. Use array dimensions explicitly, for example `vertical.level_db[f_index][angle_index]`. Per metric return value, unit, limit, margin, reference, support, worst frequency/angle and perturbation where applicable. Give a precise refusal code, short operator message and one remedy. Preserve the detailed error in diagnostics. Never send private file contents in errors.

## 4. Geometry and comparison

**One coordinate system.** Read the placed `mesh.msh` with `speaker_solve.read_mesh`. Convert metres to millimetres once on the server. Never translate that mesh again. Retain cabinet and observation origins separately. Right/left is x, up is +y, forward toward the listener is +z. Derive the horn axis from the actual throat ring and woofer center from the verified assembly. Cross-check landmarks against source tags. Use signed extrema of the complete placed exterior, including asymmetric lower profiles. For a reduced mesh use the declared symmetry and existing mirror utilities once for display, distinguish reflected geometry and never reflect a genuinely different lower half. Keep original data for dimensions and predicates.

**Rendering.** Inject an installed part provider into the existing 3D viewer or extract its scene creation into a shared helper. Use the actual triangle role map. A case may have a single merged mesh with shared wall tags. Separate connected components anchored by declared source tags when unambiguous. Unknown surfaces stay neutral. Provide isometric, front, side, top, section, ghost cabinet, mesh overlay, reset fit and linked cameras. Shared orthographic scale uses union bounds and cabinet datum, never independent auto-fit when comparing size. A/B camera linking must not feed back recursively. Keep original world coordinates on the server and adjust the camera, not saved vertices.

**Section.** Clip the installed triangles at x=0 using a tolerance and deduplicate coplanar edges. Return tagged polylines as a lightweight SVG-ready fallback for WebGL loss. Draw the woofer and throat axes, actual cabinet top, baffle plane, center spacing, signed forward projection, lower lip relative to top, and true box clearance status. A minimum may lie outside the section. Show its value with “off section” unless a witness actually lies on this cut. Label lower bounds as ≥, keep box-gap, moving sweep, driver body and support independent. An unknown frame or mounting bracket stays unverified. Never draw an assumed driver as solid hardware. Inspectable optional envelopes must be dashed and explicitly modeled. Front-view overlap alone cannot fail the assembly.

**Comparison policy**

| Situation | Available | Withhold |
|---|---|---|
| One field, two DSP variants | Synchronized curves, signed changes, exact same-sample differences, A/B reset | New physical claims |
| Same horn with different placements | Existing strict `installed_session.compare_alignment` and `alignment_study.validate_comparable` when accepted, plus manual replays | Deltas if any required identity or support differs |
| Different horns, boxes, grids, frame origins or incompatible strict check | Side-by-side geometry and independent per-case readings. Link camera and cursor, expose different sample positions and align axes where valid. Display the specific mismatch. | Strict matched delta, automatic winner, sample interpolation presented as evidence, arbitrary coherent cross-case sums |
| Built only, missing, corrupt or historical | Verified geometry when available, explicit reason and remedy, historical import path with its own labels | Acoustic actions until supported. No re-solve from a failed read |

A pinned baseline stays visible during selection changes. If the new B request fails, never relabel the old B curve. Keep errors local. On route change abort listeners, requests and polling, release geometries, materials, textures, renderers and observers through the existing `_dispose3d` mechanism. Degrade to sections and tables when WebGL is unavailable.

## 5. CPU-only DSP contract

Create a small independently tested adapter such as `system/installed_replay.py`. Keep it free of GUI dependencies and worker creation. Reuse the field validator and installed parts of `speaker_score._load_case` and `_validate_installed` behind a narrow function. `_prepare_case` also resolves a standalone HF response. Do not require that artifact merely to use an installed field. Native installed support is defined by the actual arrays. Standalone HF, if shown, has its own legend, provenance and seam. Do not extend the installed map or its conclusions beyond its solved bandwidth.

**Prepare once.** Verify schema, physical identity and bytes with `fields_case_record`. Load only trusted arrays with the existing safe reader. Require source definition, basis, units, time convention, motion, source tags, actual signed angles and observations including distance/frame, full frequency vector and producer provenance. Reject incomplete or nonfinite fields. Get the actual horn and woofer columns via the validated tag mapping. Keep the port response distinct. Use the recorded drive relation if available. For the X04/X08 comparison replay use the existing two-branch H + W research mode. Do not silently add an independently excited port at unity, infer a vent transfer or claim calibrated bass. Keep the older `data_hw_dsp.py` mixed-reference calibration requirement untouched.

**Delay convention, blocking correctness item.** Adopt one internal physical convention for the new preview. `system/contracts.py` and `dsp.filter_bank` use exp(+jωt). The reviewed installed producer stores exp(−iωt). After checking its provenance, conjugate the complete complex pressure field once, including any components used in balloons. Other producers need an explicit compatible path. No geometry-based phase translation on a field already solved at its pose. Multiplication by a positive delay applies exp(−jωτ) to the named branch. Explain this as **Delay woofer** or **Delay horn** with positive ms and an optional µs readout. Physical relative research delay is not a calibrated device command.

Reference algorithm for these ideal unit-drive cases, using the selected on-axis observation. Wrap existing APIs rather than changing historical conventions.

```python
# Pseudocode after validation and conversion to the common +jwt convention.
# H0 and W0 have shape [frequency, observation]. No filter has been applied.
lh, sample_hz = speaker_score._level_at_fc(H0, f, fc, on_axis)
lw, _ = speaker_score._level_at_fc(W0, f, fc, on_axis)
# Explicit gain, polarity and validated woofer PEQ live in point exactly once.
bank = dsp.filter_bank(replace(point, relative_delay_ms=0.0), f)
H = H0 * lh * bank["horn"][:, None]
W = W0 * lw * bank["woofer"][:, None]
delay = np.exp(-2j * np.pi * f * delay_ms * 1e-3)[:, None]
if delay_channel == "woofer":
    W = W * delay
else:
    H = H * delay
total = H + W
```

A positive historical stored research delay in `alignment_study` corresponds to delaying the woofer physically for the corrected LR pair. A positive `DspPoint.relative_delay_ms` in the ordinary filter bank delays the horn. Map explicitly, never apply both. `alignment_study._branches` on raw stored fields is a legacy comparison path, not the new PEQ implementation. Agreement of magnitude for like LR slopes cannot validate a PEQ sign. Test a synthetic known time offset, reversed polarity and a complex PEQ case against direct complex arithmetic. Keep phase at nulls unavailable. Use `propagation_sign_check` as a diagnostic. Magnitude-only data cannot enter coherent sum or delay fit.

**Manual controls.** Crossover Hz, LR2/4/8 as supported, horn trim in dB, physical delay channel and amount, recommended polarity per `speaker_score.WOOFER_POLARITY` with an explicit override indicator, bypassable woofer PEQ rows (frequency, gain, Q) from supported DSP capabilities. Use server validation of finite values and ranges. No silent clipping or filter reset. Expose **Bypass EQ**, **Align phase at crossover**, **Check tolerances**, **Find better settings**, **Apply candidate** and **Revert**. A linked edit incompatible with B prompts to unlink; never silently coerce. The normalized mode re-levels at the nearest native fc sample and states that on screen. Display requested frequency, nearest sample and actual acoustic branch crossing(s) separately, or “no crossing in supported band.” A fixed-reference replay freezes previously selected factors within the same basis. Do not present normalized comparisons as measured SPL, efficiency, wattage or driver safety.

**Outputs.** Show total, filtered horn, filtered woofer, wrapped relative phase, signed vertical and horizontal cuts, cancellation, raw worst angle/frequency, raw and support-qualified verdicts. For the vertical plot offer a selected-frequency cut, a lower envelope and a frequency × signed-angle map. Default to the lower envelope in the reference image. Preserve signed angles, show ±20° guides and mark sampled points. The −6 dB line here is the vertical-drop test and does not mean a −6 dB directivity width. Distinguish same-frequency on-axis normalization for beamwidth from the crossover-band mean used below. Keep raw dips visible. Provide a table alternative. A shared cursor selects the nearest native frequency in each plot with its label. Smoothing is visual only.

**Accurate verification.** Evaluate nominal first. Reuse the existing seated indices, cancellation, `on_axis_ripple_db` and `sys18_with_gate` with the new complex total. Keep actual frequency support, raw and gated outcomes and reason. For each of the 25 points use the Cartesian product of offsets [−0.05, −0.025, 0, +0.025, +0.05] ms and [−0.5, −0.25, 0, +0.25, +0.5] dB. Perturb a signed relative delay so crossing zero switches the physical channel. Never clamp tolerance corners to zero. A delay or gain beyond supported limits gets an explicit out-of-range diagnostic.

- Seated loss is the negative minimum of 20 log10(|H+W|/(|H|+|W|)) using the established seated zone and overlap band. Limit 3 dB. On-axis ripple is peak-to-peak over the existing half-octave-each-side band. Limit 3 dB.
- Within ±20° use the established detector. For the displayed envelope, subtract each perturbation's own on-axis mean in dB over the same band, then take the minimum over native frequencies at each signed angle. Plot nominal and the lowest across perturbations. Keep witnesses. Confirm its extrema match the detector where defined. A missing drop when another test fails is unavailable, never zero.
- Overall margin is the minimum headroom across applicable limits and perturbations, including 6 dB vertical drop. Require support and the gated verdict. Display nominal and robust results separately. Missing support cannot become a pass. If any other required metric is unavailable keep the numeric parts and mark overall undetermined or known failed as applicable. Do not conflate these checks with canonical score, physical build clearance or hardware safety. If showing `L_spk`, include seated loss, ripple, admissible count and legacy notes. Never promote the free bound as an operating setting.

**Search and responsiveness.** Give a fast nominal update at rest or on a short trailing debounce during drags. On release recompute full resolution and 25 points, or use explicit Check on slow machines. Hide stale pass badges immediately. Use per-slot monotonically increasing revisions, field and point digests and [AbortController](https://developer.mozilla.org/en-US/docs/Web/API/AbortController/abort). Aborting a browser response alone does not stop server work. Coalesce superseded requests, bound CPU concurrency, retain only latest preview. Cache verified, read-only arrays per process keyed by physical identity, field hash and producer, with byte/entry limits, change detection and revalidation before bind, save or reuse. No full archive hash per slider tick. Measure cold open and warm p50/p95 separately. Suggested warm UX targets are 150 ms to nominal redraw and 1 s to settled diagnostics on the owner machine. Show progress and leave the old point identified if slower.

For **Find better settings**, first evaluate the current point as the incumbent. Try supported slopes, the nearest on-axis phase-aligned delay and the existing bounded coarse search, then refine near the best settings. Include 850/875/900/1000 Hz when supported in this study. Use local steps down to 0.00125 ms and 0.025 dB where relevant. Return the best verified point seen, manual and suggested settings side by side, residual phase, real bounds, support and budget. Compare identical DSP and equal-budget refits separately. Do not hide a close miss or treat an incomplete search as impossibility. Highlight changed band-edge samples when small fc changes flip the verdict. This is a CPU operation only. No optimizer campaign, solver, score rewrite or new objective.

## 6. From an existing horn to a new physical field

**Controls.** Start from an exact saved horn (including favorite or nested run), or clone an installed case. Show the resolved occurrence, true exit, source model, cabinet dimensions, net volume when recorded, woofer location, port and fidelity. List supported combinations from `speaker_solve.BOXES` and verified providers. Lock coupled box/woofer properties when the builder does not support an independent override. Never accept an arbitrary catalog label in place of changed mesh or source data. For the reference pair show “10PR320 · 300 × 470 × 320 mm · 29.74 L net” and the internal `10in_28L` key in details. The simulated compression source is idealized.

**Placement.** Offer spacing-first and explicit historical flush. For the present 10PR320 brief, start at 220 mm vertical axis spacing and +80 mm forward. Label the latter “frontmost horn surface ahead of baffle.” Other briefs use their supplied targets or user values. Show paired sliders and typed mm, limits and resulting clearances. Preserve the throat axis on asymmetric horns. Check the live working tree for `search/speaker_fitness.spacing_pose_offset_mm` and `spacing_pose_offset_from_mesh` before coding. These were concurrent edits during review. Coordinate with Engineering and use their accepted transform. Do not implement offset subtraction in JS. Use solver-resolution geometry and the right symmetry. The invariant in mm is

```
horn_axis_y = woofer_axis_y + requested_spacing
translation_y = horn_axis_y - local_throat_axis_y
translation_z = requested_projection - max(local_horn_z)
```

Pass either the verified absolute pose or the existing additive offset to `select_assembly`, never both. The old route's dy and dz are absolute assembly translations. The additive offset is relative to the design's own nominal pose. Read `speaker_solve.pose_offset_from_assembly` and `nominal_translation_m`. A missing value must not turn into a different pose. Round display labels only.

Use existing `system/placement/preview.py`, `frontier.py`, `assembly_pose.py` and exact checks. **Find fit** searches allowed fore–aft travel at fixed spacing first. Preserve all viable positions. Refine the boundary, explain any limiting solid and minimum increase, let the user accept changes. Unknown support is separate from a collision. Never silently switch to flush. Use declared policy, applicable driver and study allowances. The X04 research study used 10 mm box clearance and the 30 mm forward woofer envelope. Never generalize those to every cabinet. Read real frame/cone radii and avoid reusing the 12-inch HF1440 body proxy. Unknown hardware support must remain visible. Allow only the level of research solve actually admitted by existing policy.

**Preparation.** Offer **Prepare geometry · CPU** when an authoritative mesh is missing. Resolve `speaker_solve.resolve_case` from the approved occurrence, build the nominal horn in an isolated CPU job if needed, then select with the resulting full mesh and prepare the requested pose through `run_installed_session(mode="build")`. Use `tools/analysis/oneinch_installed_pair.py` as an example of obtaining the horn mesh and checking the pose. Do not call its multi-case loop or generate a nominal acoustic solve. A GUI build is a single-target input preparation. Preserve the stable mesh path used by the verified pose. Never generate a different temporary path on each reuse attempt. Reuse an existing validated case's own recorded source path when reopening. Never bypass a path mismatch by deleting the field from identity.

**Review.** Show physical changes, actual named grid (28-point search or 51-point full), model symmetry, mesh resolution, DOFs if measured, signed geometry, graph coverage and warnings. New single comparisons default to full where supported. Keep existing grid when cloning until explicitly changed. Cost estimate comes from comparable observations and must have a source or read “Unknown.” No progress percentage derived from wall time. Reuse input manifests and field digests. Missing solver input → Prepare geometry. Exact verified hit → Open existing result. Verified build without matching fields → Review solve. Different source/pose/grid → new identity and fresh storage. Conflicting bytes → explain and preserve. A filters-only edit must leave the solve action unnecessary.

## 7. Single-job launch and recovery

**Use JobManager.** Keep the legacy `hw-solve` reference CPU job as-is. Proposed kinds are `hw-installed-build` (CPU) and `installed-bem` (GPU). The distinct GPU name deliberately avoids `_is_hw` prefix categorization. Register explicit allowlisted builders, entry point and command preview for the new kinds. For example, use one thin `tools/system/gui_installed_job.py` for both. In `JobManager._entry_for` route the CPU kind before the general hw prefix. Check `server.py` preview special-case and the actual spawn path, persistence and status UI. Do not allow commands, user-selected executables or output paths from the browser.

1. **Plan** binds typed inputs, exact occurrence and source digest, physical manifest, grid, pose, policy, mesh path and content, numerical settings, expected revisions and cost summary. If CPU prep is needed, re-plan from the actual build. Use server-held immutable review records with a unique id and digest. Keep those outside the solver artifacts. Use a stable, contained case location derived from validated identity. `run_installed_session` expects the parent of `case/`. For a cache layout without that suffix, validate through `fields_case_record` and open directly. Never blindly append another case directory.
2. **Confirm** under current operator authority. Show **Run one installed BEM solve** only for the reviewed single case, with effective resource, warnings and current availability. Require an explicit user action. Bind that action to the reviewed digest, present operator approval and an idempotency key in server state. Persist a real approval record for the worker's `authorized_by`. A nonempty client string or approval invented by the agent is insufficient. Recheck at the jobs endpoint so direct requests cannot bypass review. Keep existing host/origin and size checks. No launch on GET, URL restoration, favorite selection, slider movement, page load or automatic retry.
3. **Reserve once** under a process-safe per-identity claim before spawning. Match repeated requests to the existing job/result, including double click, two tabs, dropped response and GUI restart. Revalidate source, plan, selection and hashes before dispatch and again inside the child. On changed inputs return “Assembly changed. Review again.” On a new verified hit return reused without a solver. Preserve partial/failed artifacts and use a fresh contained attempt for explicit recovery. An unresolved active attempt blocks duplicate work until reconciled.
4. **Execute** with `JobManager` allowlisted argv and normal interpreter, in a child process outside the HTTP handler. Pass only the review/attempt identifier and verb. Reuse `gui/study_verify_exec.py` isolation pattern. Remove inherited `HORNLAB_GPU_LOCK_OWNER`, set `HORNLAB_GPU_LOCK=refuse`, use the configured canonical runs root. `system/speaker_solve.solve_installed` owns the actual GPU lock. Do not acquire a second outer solve lock. Never bypass existing FIFO continuations, active Engineering campaigns or external holders. If busy, keep the reviewed draft and offer refresh/review when available. Current JobManager queues only search continuations. Do not claim a BEM request is queued unless it really is. No new persistent scheduler.
5. **Run once.** Reconstruct the exact selection from the reviewed request. Use the same source, out_dir, model, mesh, grid and numerical policy. Build worker uses only build. Explicitly approved solver worker invokes `run_installed_session(..., mode="auto", authorized_by=accepted_record)` once. Never pass a label that defaults grid or translates the pose twice. Check status, read back the manifest and mesh landmarks, validate fields against the reviewed identity, not simply the case's own manifest. Invalid output or worker refusal returns nonzero. A success receipt exists only after validation. Include job id, plan id, physical id, timing, reused/solved state and result ref. Write atomically. Do not treat an exit code or membership in a done list as proof.
6. **Watch.** Use existing job list and detail polling with bounded backoff. Show Preparing geometry → Ready for review → Starting → Solving → Checking saved fields → Ready. Distinguish Reused, Busy, Refused, Failed, Interrupted and Unknown. Use actual backend events for frequency count only when available. Always show elapsed time and last message, with log tail and job id under Details. Persist review-to-job mapping and attempt receipt outside the limited job history. After reload reconcile outputs and live ownership. `_load_past` currently maps running jobs to “ended (GUI restarted)” and retains limited history. Do not translate that into proof of termination or permission to relaunch.
7. **Cancellation.** Leaving the page or cancelling a CPU preview cannot stop a GPU run. Exclude the new job from generic broad cleanup and external-stop actions, including global Jobs. Use a safe handle scoped only to this job if the existing worker supports it. Otherwise provide **Stop watching** and explain the solve continues. Do not implement cancellation by killing shared workers, calling gpu-clean or clearing a lock. For an interrupted attempt check ownership and saved bytes before offering an explicit recovery.

## 8. Integration checks and definition of done

Keep tests small and in the same PR as the behavior. Reuse `tests/system/test_gui_installed.py`, `test_installed_session.py`, `test_installed_session_lifecycle.py`, `test_alignment_study.py`, `test_gui_hw_mesh_roles.py`, `test_gui_hw_dsp.py`, `test_gui_hw_stage.py` and `tests/gui_hw_lifecycle.mjs`. Preserve the calibration, identity and old-route tests. Use small synthetic complex fixtures for CI. Test new endpoints through App as well as service calls. No real GPU in offline tests.

| Journey | Evidence required |
|---|---|
| Library → X04 +80 → X08 +80 | Both open without a score or a solve. Same screen scale. X04 lip about 82 mm below top and gap 12.6 mm. X08 about 74 and 16.0 mm. Different-horn relationship shown. Strict matched comparison still refuses. X04 +80 and +120 permit matched comparison. |
| Duplicate → tune → save → reopen | Change delay, polarity, gain, crossover and PEQ, observe phase and sum, check tolerances, restore. Solver, mesher, job submission patched to fail if called. Original artifacts hash unchanged. Late response after swap cannot repaint. Saved settings return exactly. |
| Acoustic anchors | Replay the supplied fixed points. X08 at 900 has about 2.188 dB seated loss, 2.778 ripple and 5.777 drop at −20° / 951.366 Hz. X04 +80 has 6.192 drop at +20° / 847.57 Hz. Verify limit witnesses and physical delay signs. Exact fixture checks use repository tolerances. Display rounding never changes a verdict. |
| Physical edit and reuse | Change projection, invalidate B, preserve A, validate preview, switch back and reopen verified hit. Test missing source, collision, stale digests, unsupported grid, unverified role, reduced mesh, old cache and root escape. |
| Deliberate dispatch | Fake executor covers build, explicit confirm, busy holder, duplicate, all plan drift, spawn failure, ambiguous restart, failed exit, success with missing fields, corrupt result, verified success and reopen. Check log and status in the existing Jobs view. |
| Browser and real release | Parent uses the existing browser harness or approved local browser on an isolated test port/store. Exercise keyboard, resize, route disposal, refresh and command preview. Capture actual screenshots, console errors and request counts. A real new solve needs an authorized missing case in the normal serial lane. Reuse for verification otherwise. State precisely if live dispatch remains untested. |

Suggested focused entry from the canonical checkout. Include new test modules as added. Some local receipts require real artifacts. Distinguish missing evidence, native deselection and actual passes.

```powershell
.venv/Scripts/python.exe -m pytest -q tests/system/test_gui_installed.py tests/system/test_installed_session.py tests/system/test_installed_session_lifecycle.py tests/system/test_alignment_study.py
.venv/Scripts/python.exe -m pytest -q tests/system/test_gui_hw_dsp.py tests/system/test_gui_hw_stage.py tests/system/test_gui_hw_mesh_roles.py tests/test_gui_hw_lifecycle.py
```

**Handoff back to the owner.** Report the exact route and first clicks, one actual pair, old and new DSP results, CPU latency, no-solve proof, job lifecycle proof, which tests actually ran, unverified conditions and any remaining live restart requirement. Deliver a working journey, not an inventory of modules.

## 9. Copyable assignments

Use one parent and at most two concurrent implementation writers within the existing three-writer limit, counting other active project writers. Run sequentially when necessary. Each block is self-contained with this document. The parent alone edits shared route registries and integration files. The numbered order is a delivery sequence, not six simultaneous agents.

### Parent · start here

```text
Model: GPT-5.4-mini high for orchestration. Escalate only unresolved source-convention or launch-authority issues to senior review.
Work in C:/Users/hunte/Hrns/hornlab-search. Read AGENTS.md and docs/handoffs/INSTALLED_SPEAKER_GUI_IMPLEMENTATION_2026-12-15.md in full. Implement that handoff in the existing Horn + woofer GUI. You own integration, shared gui/server.py, jobs.py, static/app.js and hw.js, production wiring, Git and the existing GPU lane. Check live branch, work in progress, current spacing helpers and active jobs. Preserve other agents' files. No worktree, competing scheduler, new framework or automatic live solve.

Freeze one JSON example for each §3 seam. Assign A and B in parallel when writer slots allow. Integrate them into App and protect the old readers. Assign C and D in parallel against those contracts. Integrate their first working browser journey. Run E with F in parallel using one shared request/result fixture. Retain the parent-only jobs.py changes for E. Perform G. If operating solo, execute A through G in that order. Do not stop after planning. Use existing templates, GUI conventions and the supplied real-case acceptance table. Require each slice to report paths, commands, actual output, boundaries and one reproducible user journey. No generic verification program. Keep offline tests GPU-free. Obtain a genuine approved review before a live missing-case solve. No restart of the owner's running GUI or interruption of active workloads as a side effect.
```

### A · verified library, geometry payload and saved comparisons

```text
Model: GPT-5.4-mini medium. Backend reader owner.
Use C:/Users/hunte/Hrns/hornlab-search. Read AGENTS.md and docs/handoffs/INSTALLED_SPEAKER_GUI_IMPLEMENTATION_2026-12-15.md §§1–4, 8. Implement library, detail, geometry and named comparison storage in gui/data_installed.py and narrowly scoped sibling Python modules under hornlab_search. Own corresponding new reader tests. Parent registers App routes. Do not edit the shared router, solver, objective, jobs, CLI or browser modules.

Start from data_installed.installed_case, fields_case_record, speaker_case_dir and the existing system store. Page metadata from known roots. Verify selected cases, allow missing score, preserve historical restrictions and exact occurrence. Enforce path containment on old and new access. Decode merged mesh roles and signed dimensions once, return section polylines and Three-compatible geometry in mm. Add atomic versioned user saves, stale detection and explicit unavailable reasons. Keep independent side-by-side available after matched refusal. Return handler signatures and a real X04/X08 fixture to parent. Exercise traversal, junctions, missing/changed fields, wrong tags, selection ambiguity, missing score, stale saves and zero-solve assertions. No campaign, GPU or Git work.
```

### B · installed acoustic replay and fit

```text
Model: GPT-5.4-mini high. Acoustic backend owner.
Use C:/Users/hunte/Hrns/hornlab-search. Read AGENTS.md, the system-integration skill and docs/handoffs/INSTALLED_SPEAKER_GUI_IMPLEMENTATION_2026-12-15.md §§2–5, 8. Own new hornlab_search/system/installed_replay.py, gui/data_installed_replay.py and new CPU tests. Parent wires routes. Use A's verified case contract, with injected fixtures until ready. Do not modify frozen score or existing reference calibration paths. No jobs, GPU, Git or raw-script imports.

Implement explicit producer-to-physical complex conversion, correct polarity and delay direction, level policy, LR controls, validated PEQ, exact channel sum, diagnostic arrays, nominal and 25-point outcomes, signed lower envelope and bounded local refinement. Show supported evidence and truthful failure reasons. Do not require standalone HF to use installed fields. Test known delay and nontrivial PEQ numerically, sample support, stale fields, zero solver calls and every supplied settings.json point when available. Include a warm CPU timing and typed payload examples. Return the exact channel conventions, reference replay verdicts and unverified assumptions.
```

### C · workspace, controls and comparison journey

```text
Model: GPT-5.4-mini high. Frontend workflow owner.
Use C:/Users/hunte/Hrns/hornlab-search. Read AGENTS.md and docs/handoffs/INSTALLED_SPEAKER_GUI_IMPLEMENTATION_2026-12-15.md §§1–5, 8. Own hornlab_search/gui/static/hw_installed.js, installed workspace styling, library and DSP-control sibling modules and new frontend tests. Parent owns app.js and hw.js. D owns visual components. Consume A and B through agreed endpoints. No backend, Git or GPU work.

Replace the path-first default with Open solved speakers and New combination. Keep existing deep links, refusal details and working inspection. Implement A/B pin, duplicate, swap, independent/linked filters, reset/undo, named save, reload and stale cases. Use real branch controls with units, actual sample labels, preview/check/fit states, proposal acceptance, research warnings and exports. Give D stable hosts and callbacks. Expose a draft/solve host for F. Preserve focus and camera, abort stale requests, suppress out-of-order results and dispose on navigation. No client acoustic formulas. Demonstrate X04/X08 and same-field duplicate workflows at desktop and narrow widths, keyboard use and a stale-response test. Return parent entry-link requirements.
```

### D · linked geometry and acoustic charts

```text
Model: GPT-5.4-mini high. Visual component owner.
Use C:/Users/hunte/Hrns/hornlab-search. Read AGENTS.md and docs/handoffs/INSTALLED_SPEAKER_GUI_IMPLEMENTATION_2026-12-15.md §§1–5, 8 and inspect both linked reference images. Own gui/static/hw3d.js additive provider seam and new installed visual modules under hornlab_search, with separate tests. Do not edit C's workspace, app.js, existing server or calibration. No Git or solve.

Reuse mountHw3D, view3d and charts primitives. Provide mount/update/dispose callbacks to C. Draw verified mesh roles with union scale, linked orbit, front/side/top, real center cut, explicit signed dimensions and measured vs lower-bound gap. Preserve the legacy viewer. Add linked signed angles, native-sample hover, frequency cuts/map, branches, sum, phase, cancellation and nominal vs perturbation envelope. Retain clear geometry if acoustics unavailable. Mark comparability, axes and worst sampled point. Test route disposal over ten cycles, fallback without WebGL, resized panels and no chart carryover when switching cases. Return actual screenshots or the parent browser steps if no browser access.
```

### E · preparation and installed worker

```text
Model: GPT-5.4-mini high. Worker implementation with parent review of dispatch.
Use C:/Users/hunte/Hrns/hornlab-search. Read AGENTS.md and docs/handoffs/INSTALLED_SPEAKER_GUI_IMPLEMENTATION_2026-12-15.md §§2–4, 6–8. Own new gui/data_installed_plan.py and installed request/worker helpers under hornlab_search, tools/system/gui_installed_job.py and focused fake-executor tests. Parent owns server.py, jobs.py and integration. Coordinate the shared plan fixture with F. Do not edit concurrent search code or schedule live work.

Resolve exact occurrence, supported box, declared geometry and placement using current accepted helpers. Implement pure planning, explicit CPU build, checked stable storage and reviewed one-solve child via installed_session. Verify grants and idempotency across tabs/restart, refuse changed requests and never overwrite conflicted artifacts. Return exact job adapter code requirements to parent for hw-installed-build and installed-bem. Require GPU refuse policy, cleared inherited owner, existing lock and no generic cleanup. Provide structured phase receipts, errors and verified result references. Test launch races, replay hit, missing approval, busy, stale, interrupted and bad-success cases. No real solver, GUI restart, Git or campaign work.
```

### F · new assembly, review and job monitor

```text
Model: GPT-5.4-mini medium. Build and solve UX owner.
Use C:/Users/hunte/Hrns/hornlab-search. Read AGENTS.md and docs/handoffs/INSTALLED_SPEAKER_GUI_IMPLEMENTATION_2026-12-15.md §§1–4, 6–8. Own new gui/static/hw_installed_build.js and job view helpers under hornlab_search and focused frontend tests. Use C's host, D's viewer and E's request fixture. Parent wires global routes. No shared backend edits, Git, live jobs or restart.

Build Clone / New combination → exact horn and cabinet → spacing and projection → preview → CPU preparation → verified reuse or explicit one-job review → monitor → Open result / Compare with A. Keep A live, label draft geometry immediately and invalidate stale review. Show launch cost/support, job phase and last message. Distinguish busy, running elsewhere, unknown, failed validation, reuse and success. Do not cancel on navigation. Test rapid edits, failed preview, double click, refresh, server restart and completed case reopening. Prove that no solve request is sent without explicit confirmation.
```

### G · parent acceptance and release

```text
Model: GPT-5.4-mini high. Parent integrator.
Use C:/Users/hunte/Hrns/hornlab-search. Read AGENTS.md and docs/handoffs/INSTALLED_SPEAKER_GUI_IMPLEMENTATION_2026-12-15.md §§7–8 and inspect the actual diff. Complete shared App registrations and existing Jobs integration. Confirm no raw command/approval bypass, cleanup side effect or silent second launch. Exercise the actual browser journey on an isolated test instance with representative records and a fake worker. Run focused checks and confirm old paths and legacy reference workflows survive. Use real approved solved cases read-only to check display fidelity and settings replay. Never burn GPU time to re-create a stored result. Verify a genuinely new solve only under existing live approval. Record any outstanding live verification explicitly. Update existing Engineering notes and operator help, return screenshots, exact click path, tests, limitations and scoped Git state. Keep other writers' changes out of publication.
```
