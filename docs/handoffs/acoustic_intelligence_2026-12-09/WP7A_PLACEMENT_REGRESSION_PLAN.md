# WP7a: Geometry-first horn/woofer placement and its release-blocking regression (design only)

Checkout `C:/Users/hunte/Hrns/hornlab-search`, branch `hornfab-all-2026-11-18`, HEAD `23ccca8b`, 2026-12-09.
Read-only. No repository file was edited, no GPU job ran, nothing was committed. Everything below
was checked on CPU with `.venv\Scripts\python.exe`, five thread caps set to 1 and `HORNLAB_GPU_LOCK=refuse`.

Commands run (all CPU, read-only):
- `hornfab_placement_regression_oracle.py --self-test`: `ORACLE SELF-TEST PASS: 7 fixtures, 12 output mutations rejected; NOT production coverage.` Oracle sha256 `d8e6cffa7443252c7d34ab81e01ad191a4bbf0f3b56541f3c81d57962a3c3863`.
- Focused baseline of `tests/system/test_{assembly_pose,stage_plan,woofer_seed,crossover_study,clearance,crossover_metrics}.py`: `129 passed, 4 skipped in 4.96s`. All 4 skips are historical replay tests in `test_clearance.py:187,216`. They look for a mesh under a deleted worktree, `C:\Users\hunte\Hrns\hornlab-woofer-system-wt\...`.
- Two new probes, described in §1: a check that the "exact" clearance code really is exact, and a check of the phase seed's sign.

---

## 1. Verified root-cause table

Verdicts: **C** = confirmed, **C+** = confirmed and worse than the dossier says, **R** = refuted or corrected, **NEW** = not in the dossier.

| # | Dossier claim (§9.1.2) / finding | Live anchor | Verdict and evidence |
|---|---|---|---|
| 1 | Depth offsets are positive only | `hornlab_search/system/woofer_seed.py:88` `DEFAULT_DZ_OFFSETS_MM=(0.0,25.0,50.0)`; `:1280` default param; `:1488` loop | **C+**. The CLI (`:1696-1743`) has **no `--dz-offsets` flag at all**, so no CLI or GUI user can reach a rearward dz. |
| 2 | `envelope_above` is the default in the screen, the CLI and the GUI | `woofer_seed.py:435`, `:1289`, `:1722`; `hornlab_search/gui/data_hw_new.py:512-583` (argv has no policy, `--full-domain-provenance` or dz) | **C**. `tools/system/gui_system_job.py:71-72` passes the argv straight to `woofer_seed.main`. |
| 3 | `mounting_distance_mm` is the absolute horn y | `woofer_seed.py:1542` `"mounting_distance_mm": float(dy_min)`, minimised at `:100` | **C**. `dy_min` is the horn translation in a frame centred on the cabinet (`cab_bbox` y∈[-h/2,h/2], `:497-500`). The woofer is at `panel_fit["driver_y_m"]`, so spacing would be `dy_min − 1000·driver_y_m`, and that is never computed. The axis also ignores delay and phase. |
| 4 | The demo moving diameter is used | `woofer_seed.py:1034` calls `bl_panel_fit_separation(point)` with default `BL_DEMO_DRIVER_MOVING_DIAMETER_M=0.200` (`:775`); `_max_legal_panel_y` `:913-919` | **C+**, quantified. For the 620 mm, 18 mm-wall spec cabinet (`examples/systems/two_way_80x50_700_research.yaml:30`), the screen puts the woofer at y=189 mm. A real 12PR300 frame (OD 315.2) then reaches y=346.6 mm, which is **36.6 mm above the cabinet top**. A real 260.5 mm Sd circle reaches 319.25 mm, past the inner wall at 292. That frame AABB (`:527-541`) is then forced into the horn clearance test. `tests/system/test_stage_plan.py:426-433` documents the same defect for the 10-inch driver. |
| 5 | AABB / vertex conservatism | `placement_legality` `:422-545`; `assembly_pose.min_legal_dy_mm` `assembly_pose.py:226-248` | **C**. (a) Under `envelope_above` an AABB overlap is a hard collision (`:520`), so legal overhangs are rejected. (b) `min_legal_dy_mm` uses vertices only, so a triangle can cross under the top edge between vertices. It also has no rear bound: points behind z=−depth still count. (c) The woofer frame is a square AABB, not a cylinder (`:538`, `assembly_pose.py:363-364`), and there is no cone keep-out or excursion. (d) In the seated-overhang screen, the screen labels the pose PASS with `requires_exact_clearance=True` (`:1575`) and `support="seated_on_cabinet_top"` for every accepted row (`:1568`). |
| 6 | The "exact triangle check" is exact | `boundarylab/collision.py:24-34` (docstring claim), `:362-418` | **R, and serious (NEW)**. The check measures **only the 3 triangle edges against the box**. It misses a box vertex or box edge that comes closest to, or passes through, the inside of a triangle face. Repro: a single triangle pierced along its interior by the cabinet's top-front edge (corner-to-plane distance 0) reports `min_distance_m=0.115`, `intersecting=False`, status **PASS**. On the real dedea434 horn (5950 triangles, max edge 10.7 mm, max inradius 2.6 mm), sampling inside each triangle at 3 mm gives: **dz=0: reported 3.000, true ≤2.725; dz=−50: 3.000 vs ≤2.746; dz=−100: 3.585 vs ≤3.156**. A/B/X (max edges 18.6–21.1 mm, 12-inch frame at y=140): **7 of the 9 "feasible" dossier points violate 3 mm**, for example B dz=−50 reported 3.044, true ≤2.101 mm, and A dz=−100 reported 3.800, true ≤2.629. The clearance columns in dossier §9.1.1 and §9.1.2 are therefore overstated. The spacings are reproduced exactly (A 220.05/202.21/194.00, B 228.30/203.12/194.00, X 231.17/206.99/193.99). |
| 7 | `_support` semantics | `assembly_pose.py:272-280` | **C+**. "Seated" means any vertex with z≤0, \|x\|≤w/2 and **y≥h/2, with no upper bound and no rear bound**. A horn floating 100 mm above the top is "seated". The derived pose deliberately leaves a 3 mm **air gap** (`min_legal_dy_mm` returns `h/2+gap−min y`), so even a "seated" pose has no contact. There is no attachment, no centre-of-mass/stability check and no driver-body support. |
| 8 | Exact check raises instead of refining | `assembly_pose.py:407-417` raises `PlacementIllegal` | **C**. There is no bisection toward the legal frontier. |
| 9 | Second placement authority in two_way_library | `tools/system/two_way_library.py:30` `GAP_M=0.020`; `:173` `shift=[0, top+GAP−min y, −max z]`; `:178` fixed `driver_y_m`; `:41-43` | **C**. Plus (NEW) these fields come from the **native solver in exp(−iωt), unit acceleration** (`:186-224`, `hornlab_search/solve/phasor.py:3,15`). The BL route is exp(+iωt). The six live cases give A 346.86/307.86, B 360.27/321.27, X 366.71/327.71, with dz −269.61/−270.27/−212.00. All are `built`. `installed.py:12-88` adds nothing to placement and calls `lib.build`. |
| 10 | Per-channel phase normalisation | `docs/evidence/home_next_2026-12-09/readout.py:88-89` `horn/horn[:,1,zero]`, `cone/cone[:,1,zero]` | **C**. Also: nearest bin (`:94`), no port, analog ideal LR4 (`:95-96`), and spacing taken as signed `frame_origin−cone_center` (`:109`). |
| 11 | `_phase_alignment_seed` divides by the requested fc | `system/crossover_study.py:1421-1444` | **C+ (sign defect, NEW)**. It uses `delta = arg(woofer) − arg(horn)` and `delay = delta/(2π·fc)`. Under the system convention (`contracts.py:67` exp(+jωt); `dsp.py:6-8,22-23`, where a delay is exp(−j2πfτ) and **positive delays the horn**), a horn 0.5 ms late needs `relative_delay_ms=−0.5`, as the module's own fixture and test confirm (`crossover_study.py:4343-4349`, `tests/system/test_crossover_study.py:172`). Seed output on that fixture: **fc 700 → +0.4866, 850 → +0.5045, 900 → +0.5145, 1000 → −0.5000, 1100 → −0.4183**. The sign is opposite to the `DspPoint` field it sits beside (`:2109-2117`). There is a 2.8% scale error from using fc instead of the stored f (681.3 Hz), and it wraps at half a period (1 kHz). |
| 12 | `_refine_delay` is a local diagnostic | `crossover_study.py:1447-1520` | **C**. It minimises on-axis ripple of the sum (a different quantity from phase alignment), at a 0.02 ms step within ±0.10 ms, and is clipped to the DSP range. |
| 13 | Single-pose serialisation, manual legacy routes | `system/reference.py:508-509` `pick("translation_mm", …, (0,0,0))`; `system/cli.py:378-379` default `(0,0,0)`; `boundarylab/assemble.py:164-166` offsets default 0; `gui/data_hw_stage.py:250,654-695` explicit dx/dy/dz and legacy `translation_z_mm` | **C**. A silent zero-translation fallback is still possible when neither a pose nor a translation is given. |
| 14 | NEW: identity misses woofer and driver | `assembly_pose.py:389-397` `geometry_payload` = layout, translation, horn sha, design hash, cabinet sha (w,h,d), clearance | The **woofer y, driver frame and clearance method are not in `geometry_id`**. Two poses that differ only in woofer height share one id. |
| 15 | NEW: other authorities | `tools/system/pose.py:40-70` (manual dz/dy CLI over `resolve_pose`); `system/quick_two_way.py:218-252` (spacing heuristic `(mouth_h+frame_od)/2`); `system_runs/stage_plans_2026-11-30/build_packets.py:86-128,249-269` (hard-coded 328.674157/13/40, gitignored); `tools/system/assembly_render.py:51,184` | All must be labelled `fixed_pose_control`, `research_manual` or `proxy`. |
| 16 | NEW: dominance defaults | `system/score.py:167-189` `directions.get(key,"+")`; `woofer_seed._nondominated` `:1218-1236` | An axis with no declared direction is **maximised** silently. A row with a missing or NaN axis is "unorderable", so it can never be dominated and **always survives the front**. A missing-delay row would therefore always be kept. |
| 17 | NEW: tests cannot see the real-mesh regressions | `tests/system/test_assembly_pose.py:25,180,194`, `test_stage_plan.py:37-39,167,184,402,441` use `skipif(not on disk)`; `.gitignore:46` ignores `system_runs/` | In CI, **every real-mesh test, including the dedea434 historical reproduction, is SKIPPED**. Locally, `test_clearance.py` real cases skip (stale worktree path). |
| 18 | NEW: the gate routing misses system tests | `tools/agent/test_runner.py:399-400` maps `hornlab_search/system/` to target `gui`, and `:93-101` globs only `tests/system/test_gui_*.py` | Editing `woofer_seed.py`, `assembly_pose.py` or `crossover_study.py` in `--mapped` mode **never runs** `test_assembly_pose`, `test_woofer_seed` or `test_crossover_study`. |
| 19 | NEW: CI never runs on branch pushes | `.github/workflows/ci.yml:7-12` (only PR and `main` push) | Pushes to `hornfab-all-*` are gated only by `tools/agent/git_gate.py`, which runs no tests (`:44-111`). |

---

## 2. One canonical placement contract

### 2.1 Variables (cabinet frame from `assembly_pose.py:19-21`: X right, Y up, Z toward the listener, baffle z=0, body z<0)
- `dz` is the signed horn rigid translation in z. Bounds come from geometry, not from a grid default:
  - `dz_min = −(D_cab − z_rear_extent − m_rear)`, where `z_rear_extent` includes the compression driver and adaptor length.
  - `dz_max = P_fwd − z_mouth_max`, where `P_fwd` is the owner's allowed forward projection of the mouth plane.
- `dy` is the horn translation. **Horn axis reference** `y_h = dy + a_y`, with `a_y` the throat-axis y in the local mesh. It is 0 for HornLab meshes ("axis on x=y=0", `assembly_pose.py:398`).
- `y_w` is the woofer cone centre on the baffle, a decision variable. It is bounded by the real cutout and frame OD, the wall, the port separation and brace rules. Use the same arithmetic as `_panel_fit_geometry` (`woofer_seed.py:844-911`) but with **driver-specific diameters**, never the demo value.
- `dx` is 0 by default. A non-zero dx, tilt or lateral offset needs a separate approved design intent.
- Derived values: `s_y = |y_h − y_w|`, `s_x`, `mouth_z = dz + z_max`, `mouth_plane_vs_baffle_mm`, `rear_z`, and the Euclidean throat–cone distance (proxy only).

### 2.2 Feasibility predicates (all hard; each one yields PASS / VIOLATION / UNPROVEN plus a witness)
- **F1 exact solid clearance** at ≥ `c_req`, using a new `exact_triangle_box_v2` in `boundarylab/collision.py`. It keeps v1 for replay and adds three closest-feature classes to v1's edge-vs-box term:
  - box vertex vs triangle (point–triangle distance);
  - box edge vs triangle (segment–triangle, including the crossing-the-interior test, which gives 0);
  - the existing triangle edge vs box.

  This covers all vertex–face, face–vertex and edge–edge pairs of two convex polytopes. The solids are:
  - the cabinet, checked against the compiled `exterior.msh` when given, so roundovers count, or the declared box otherwise;
  - the woofer frame as a **cylinder** (a polygonal prism with a declared circumscribed tolerance), the motor body behind the baffle, and the grille or ring ahead of the baffle;
  - the compression-driver body and adaptor as a cylinder behind the throat, from driver geometry;
  - any bracket or cradle solid the support model declares.

  If a dimension is unknown, record `geometry_proxy`, which is not product-eligible.
- **F2 obstruction keep-outs**:
  - The cone radiation keep-out is a cylinder of radius `r_frame + m_cone`, from z=0 to `z_cone_keep`.
  - The port mouth has its own keep-out.
  - The horn aperture keep-out: no solid inside the swept mouth aperture between the mouth plane and `z_mouth_keep`.

  The keep-out sizes are **policy parameters with owner sign-off (OPEN)**, never constants invented in code.
- **F3 support**, one of:
  - `seated_contact`: a declared cradle or spacer solid fills the clearance gap. The contact patch is in z∈[−D_cab, 0] and within the walls. Static stability: horn plus compression-driver centre of mass (from a mass/geometry record) projects inside the contact polygon with margin.
  - `bracket_modeled`: the bracket solid is in F1.
  - `support_unverified`: data are missing. This is research only.
  - `unmodeled_cantilever`: historical label, research only.

  Only `seated_contact` and `bracket_modeled` are product-eligible. The current `_support` is kept unchanged as `support_label_v1`, for replay only.
- **F4 driver safety envelope**: excursion clearance, i.e. cone peak excursion plus surround height against the horn's lower surface. Unknown means UNPROVEN.

### 2.3 Deterministic coarse-to-fine feasible frontier (CPU, geometry only, no BEM per trial)
For each woofer height `y_w` in a grid over its legal interval (endpoints included, step Δy_w, default 5 mm), and for each signed `dz` in the coarse grid `[dz_min, dz_max]` (step Δz_c, default 10 mm, endpoints included):

1. **Bracket dy.** The lower bound `dy_lo` is the analytic vertex bound minus `max_inradius`, or the lowest dy at which some obstacle is crossed. The upper bound is `dy_hi = top + c_req − min_y(horn)`. Every obstacle is at or below that, so F1 holds at `dy_hi`; the code asserts this.
2. **Bisect on F1∧F2** to `tol_dy = 0.01 mm`, giving `dy_min(dz, y_w)`. Bisection is valid only if F1∧F2 is monotone in dy. That holds when every obstacle lies below the horn's lower surface in the region in question. The code **asserts it**: if any obstacle exists above `dy_lo + min_y`, it switches to a 0.25 mm scan plus local bisection. It then samples dy_min+{0.1,0.5,1,5} mm to confirm feasibility stays true, and records `monotone_check`.
3. **Evaluate F3 and F4** at dy_min. If the support model needs contact and `dy_min` exceeds the contact height, it records the needed spacer thickness. It never moves the horn silently.
4. **Refine in dz.** Build the event set E, the distinct dz values where a horn vertex z crosses `c_req` or where the rear extent crosses `−D_cab`. Within each adjacent coarse pair:
   - If the feasibility status changes, bisect the boundary to 0.5 mm.
   - If `s_y(dz)` has a slope sign change or a kink, evaluate at E-points inside the bracket (thinned to 0.5 mm) and run golden-section search on each smooth piece.

   This finds every viable interval the vertex-event structure allows. Tests compare it with a dense 1 mm reference scan.
5. **Keep an infeasible ledger.** Every rejected (dz, y_w) records its reason, witness points and distance. Nothing is dropped silently.

The output is the frontier `{(dz, y_w) → dy_min, s_y, clearance witness, support status, keep-out status}`, plus a geometry-only candidate list. Pareto pruning in geometry (s_y against |dz| and projection) is **not** allowed before phase: depth is the delay lever. Down-sample at most to K poses per y_w, chosen by s_y quantiles plus all event kinks, and record the down-sampling.

### 2.4 Output record `placement_candidate_v1` (one row per pose)
- **Identity:** `pose_id`, `placement_policy_id`, `placement_policy_digest`, and the geometry method ids (`exact_triangle_box_v2`, `support_model_id`).
- **Inputs (digests):** `horn_mesh_sha256`, `horn_design_hash`, `cabinet_sha256` (plus the compiled-exterior sha if used), `driver_geometry_digest` (frame, cutout, depth, Sd, excursion), `compression_driver_digest`, `support_geometry_digest`.
- **Pose:** dx, dy, dz, y_w, `translation_mm`, `transform_m`, `s_y_mm`, `s_x_mm`, `mouth_z_mm`, `rear_z_mm`, `projection_mm`.
- **Geometry evidence:** `clearance{status, min_mm, witness_horn, witness_obstacle, obstacle_id}` per solid; `keepouts{...}`; `support{model, status, contact_patch, spacer_mm, com_margin_mm}`; `monotone_check`; `frontier_refinement{bracket, iterations}`.
- **Phase block (§3):** `phase_status`, `tau_required_ms`, `polarity`, `tau_ci_ms`, `ambiguity_set_ms`, `residual_deg_rms`, `pure_delay_residual_deg`, `group_delay_spread_ms`, `delayed_channel`, `added_delay_ms`, `common_latency_ms`, `support_band_hz`, `n_supported`, `time_convention`, `observation_set_id`, `filter_bank_id`, `source_scenario`.
- **Acoustic block:** gate results with values and ε margins, `cohort_id`.
- **Status:** `placement_status ∈ {optimized_v1, fixed_pose_control, research_manual, proxy_only, refused}`, with `refusal_reasons[]`.

### 2.5 Identity and versioning
- The new kind is `horn_cabinet_pose_v2`, with domain `system.assembly_pose_v2`. Its geometry id **includes y_w, the driver-geometry digest, the support digest and the clearance method**.
- v1 `AssemblyPose` and `geometry_id` stay byte-identical, so historical ids such as `e103801d9faca608` and the packet ids remain reproducible.
- `placement_policy_id = "geometry_first_placement_v1"`. Its digest covers c_req, keep-outs, support model, grids and tolerances, delay method id, weights, ε margins and the tie-break. Changing any of these produces a new id. No historical record is rewritten.
- The woofer-seed screen gets a new schema version, and its numeric axis `mounting_distance_mm` is replaced by `vertical_spacing_mm` plus the phase block. The old policies stay runnable under `placement_status="fixed_pose_control"`.

---

## 3. Delay and phase method

### 3.1 Sign-convention audit (file evidence)
| Layer | Convention | Anchor |
|---|---|---|
| System contract | exp(+jωt) | `system/contracts.py:67` `TIME_CONVENTION="exp(+jomega_t)"` |
| DSP | delay = exp(−j2πfτ); positive delays **horn**; polarity on woofer | `system/dsp.py:6-8,22-24` |
| BL import | +iωt native; legacy −iωt conjugated once | `boundarylab/bl_results.py:30-40,990-995,1103-1104,1149` |
| HornFab native solver | exp(−iωt), unit **acceleration** | `solve/phasor.py:3,15`; `solve/beat.py:29`; `compare/model.py:7`; `compare/hornfab_side.py:11,43` |
| two_way_library fields | native (−iωt, acceleration) | `tools/system/two_way_library.py:186-224` (`drive=... unit axial ACCELERATION`) |
| Combine | no propagation phase added (phase-once) | `system/combine.py:12-19` |
| Seed | arg(w)−arg(h) divided by fc means **opposite** sign to DspPoint | `crossover_study.py:1435-1437` (row 11) |

**Contract.** The estimator accepts only channels that carry `time_convention == exp(+jomega_t)` and the same `SourceBasis`, meaning the same origin, distance and frame, checked with `compatible_for_sum_with`. Native fields are conjugated once at import, with a record, and the acceleration-to-velocity factor `−iω` is applied consistently to **both** channels or to neither. A missing convention means refusal.

**Definition.** `φ(f) = arg(Q_h conj(Q_w))`, where `Q_i = B_i·T_i·F_i` is built with the fixed baseline realizable filter bank and contains **no** alignment delay. `τ_required` is the horn delay that minimises the residual `r(f) = wrap(φ + arg p − 2πfτ)`. τ>0 means the horn leads and needs delay. This matches `DspPoint.relative_delay_ms` and the oracle.

### 3.2 Estimator (primary: wrap-safe grid search; secondary: unwrapped regression as a cross-check)
- **Band and weights.** Use the supported overlap band `[fc/2^½, fc·2^½]`, or the declared XO band, on the stored dense grid. Weight `w_k = Δlog f_k · m_k`, where `m_k = min(|Q_h|,|Q_w|)/max(|Q_h|,|Q_w|)` is the branch overlap. A sample is masked out (counted as unsupported) when either branch is more than 30 dB below its band peak. A policy parameter sets that threshold. The **sum** is never masked.
- **Grid search.** Search `τ ∈ [τ_lo, τ_hi]`, the intersection of the DSP range (`contracts.py:445`, ±1.5 ms) and the physical bound `±(|Δpath_max|/c + 0.2 ms)`. The step is `δτ ≤ 1/(72·f_hi)` (5° at the top of the band). Search both polarities p∈{+1,−1}. The cost is `J(τ,p) = Σ w_k (1 − cos r_k)`, which is wrap-free. Refine the best point by golden-section search to 1 µs.
- **Ambiguity.** Report every local minimum with `J ≤ J_min·(1+η) + η_abs` as the `ambiguity_set_ms`. If more than one survives, or a minimum lies on a bound, set `phase_status = "ambiguous"`. That status is not admissible for "verified low-DSP".
- **Cross-check regression.** Unwrap φ only if `max Δf_k < 1/(2·(τ_hi−τ_lo))`, then do a weighted linear fit `φ ≈ φ0 + 2πfτ`. Report `τ_reg` and `φ0`. `|τ_reg−τ_grid| > δτ_tol` means a flag. If `φ0` is not near 0 or π, or `pure_delay_residual_deg` > η_disp, set `non_pure_delay`: τ is then a best fit, not an alignment. Also report `group_delay_spread_ms = range(−dφ/dω)`.
- **Resolution.** `σ_τ ≈ σ_φ /(2π·f_rms·√N_eff)` from the residual, and the curvature confidence interval from J. Report `tau_resolution_ms = max(grid step, σ_τ)`.
- **Support refusal** (`phase_unsupported`). Refuse when:
  - either channel is not complex;
  - the basis or calibration is incompatible;
  - fewer than `N_min` (proposed 8) supported samples are in the band;
  - the band does not straddle fc;
  - the sampling is too sparse for uniqueness (`Δf_max > 1/(τ_hi−τ_lo)`);
  - the convention is unknown.

  Missing evidence **never becomes τ=0**. Unsupported rows are excluded from the Pareto front, not merely unorderable (fixes row 16).
- **Causal implementation.** If τ>0, delay the horn by τ. If τ<0, delay the **woofer** by |τ| (and never "advance the horn"). Report `delayed_channel`, `added_delay_ms`, and `common_latency_ms` (filter group delay plus the alignment delay, separately).
- **Observation set.** Fit at the predeclared listening window: on-axis and ±5/10/15/20 V, ±10/20/30 H, at a common origin and several distances. The required τ is the weighted median, and the spread is reported. A pose whose τ varies across the window by more than ε_τ carries that spread into selection.
- **Physical scale.** 0.1 ms ≈ 34.3 mm ≈ 32.4° at 900 Hz. This is a pilot resolution scale, not a tolerance.

### 3.3 Geometry-only fallback
With no complex fields, `phase_status="phase_unsupported"`. `tau_proxy_ms` is the geometric path difference from declared reference points (throat-axis point and cone centre) to the listening point, divided by c. It is labelled `proxy`, and its ranking is allowed only within one proxy cohort: same horn mesh, driver geometry, cabinet and observation. The output is `proxy_only` with a refusal of "verified low-DSP". It is never a final product winner.

---

## 4. Selection

**Stage A: admission (hard, in order, every reason recorded).**
- G0: identity and digests complete, convention known, cohort id.
- G1: F1 exact clearance v2 PASS.
- G2: F2 keep-outs PASS.
- G3: F3 support product-eligible.
- G4: driver safety PASS.
- G5: phase supported and not ambiguous. Proxy-only rows go to a separate proxy report.

**Stage B: acoustic quality gates, predeclared, using the fixed baseline DSP bank for every pose.** The quantities:
- raw unmasked crossover ripple (KH-038: raw is primary);
- listening-window deviation;
- worst null depth in the ±V window;
- H/V level mismatch;
- headroom and EQ boost.

Each must satisfy `Q ≤ Q_best_in_cohort + ε_Q`. ε_Q is the **fidelity margin**, calibrated from same-case mesh-refinement and near-gap convergence (dossier §9.1.3 D). Until calibrated it is OPEN, and there is no product selection. Absolute gates (for example a null-depth cap) apply too.

**Stage C: ε-Pareto** over `(s_y, |τ_required|, residual_deg_rms, correction_burden)`. Correction burden means EQ boost dB plus extra filter sections. Projection and support margin can be added as owner-approved axes. The dominance rule: a dominates b if a ≤ b + ε_axis on every axis and a < b − ε_axis on at least one. ε_s = max(0.5 mm, the geometry tolerance), ε_τ = max(tau_resolution, 0.01 ms), ε_r and ε_b come from the fidelity study. Every axis declares its direction explicitly, and a missing direction is an error (fixes `score.py:186`). The front is kept whole, with at least two alternatives when they exist.

**Stage D: explicit owner tie-break** (a policy field). Proposed default, lexicographic:
1. smaller |τ| bin (ε_τ);
2. smaller s_y bin (ε_s);
3. lower residual;
4. lower forward projection;
5. `pose_id`, for a deterministic final tie-break.

**No hard-coded dz=0 or min |dz|.** The result names the `selected_pose_id` and the whole `pareto_ids`. With no admissible pose the result is `refused`, with the alternatives listed.

**Why scalarization alone is rejected:**
- A weighted sum reaches only convex-hull points, so P04-type trade-off poses can be unreachable.
- It needs unapproved weights and units (mm against ms against dB).
- A zero weight makes the mutant "ignore delay" indistinguishable from a legal configuration, so the invariant becomes a soft knob.
- It can trade a failed acoustic gate for low delay.
- A Chebyshev scalarization fixes convexity but still hides policy in weights.

Scalar penalties are allowed **only** inside an outer explorer (CMA/BO/QD) as guidance. The raw vector is kept, and Stages A–D re-run independently.

---

## 5. Single production entrypoint

**Owner module:** `hornlab_search/system/placement/`, owned by the system lane:
- `contract.py`: records, `placement_policy_id`, digest, `PlacementNotOptimized`;
- `frontier.py`: §2.3;
- `phase.py`: §3;
- `select.py`: §4;
- `admission.py`: `require_optimized(record)`;
- `entry.py`: `optimize_placement(PlacementRequest) -> PlacementResult`;
- `__main__.py`.

Exact-v2 clearance lives in `boundarylab/collision.py`, owned by the boundarylab lane, as an additive function. CLI: `hornlab-search system placement ...` through `system/cli.py`.

**Routing:**
| Entrypoint | Change |
|---|---|
| `woofer_seed.run_seed_screen` / CLI (`:1270`, `:1696`) | New `placement_policy="geometry_first_v1"` calls `frontier` once per (box, driver, y_w). Geometry does not depend on XO. The old policies remain as `fixed_pose_control`. Add the CLI flag. The default switches only after owner approval. |
| GUI `data_hw_new.screen_argv` (`:512-583`) | Emits `--placement-policy geometry_first_v1 --full-domain-provenance …`. Legacy policies only with an explicit `research_mode`. |
| `stage_plan.StagePlanV1` | Unchanged for replay. New `StagePlanV2` requires `placement_result_id`, a v2 pose, and `require_optimized` or an explicit `placement_status`. |
| `build_packets.py` (gitignored) | Its outputs are treated as `fixed_pose_control`, because no `placement_result_id` means a control. |
| `reference.py:508-509`, `cli.py:378-379`, `assemble.py:164-166`, `gui/data_hw_stage.py:654-695`, `tools/system/pose.py` | Product mode needs a pose record. Any manual or zero translation becomes `research_manual`, with the silent `(0,0,0)` removed for product mode. |
| `two_way_library.build`, `installed.py` | Case records are left unchanged. Admission derives `fixed_pose_control` (policy `fixed_rim_gap_20mm_mouth_flush_v0`) from the missing `placement_result_id`. A new opt-in `--pose-from <placement_result>` routes through `entry`. |
| `readout.crossover`, `crossover_study._phase_alignment_seed`, `quick_two_way` spacing | Diagnostic or proxy only. Admission asserts selection never calls them. |

**Runtime admission:** `require_optimized()` is called by StagePlanV2, by any "optimized" or "promoted" report or label, and by the GUI badge. It checks, and raises `PlacementNotOptimized` otherwise:
- that `placement_result_id` exists and its record is on disk;
- that the policy id is in the allow list;
- that the horn, cabinet, driver and support digests and y_w all match;
- that `selected_pose_id ∈ pareto_ids`.

---

## 6. Regression matrix, mutation harness and CI

### 6.1 Matrix
Fixture types: **S** = synthetic offline CPU (in code), **M** = stored mesh vendored into `tests/system/fixtures/placement/` (npz points and triangles with a sha pin; owner approval for about 3 MB), **N** = native (not a gate). The new gate files live under `tests/system/placement/`.

| ID | Test file :: node | Fixture | Kills |
|---|---|---|---|
| P01 | `test_contract_e2e.py::test_origin_translation_metamorphic` | S | absolute-y spacing |
| P02 | `::test_closer_dominates_equal_delay` | S | ignore spacing |
| P03 | `::test_less_delay_dominates_any_signed_depth` | S | ignore delay; min \|dz\|; flush preference |
| P04 | `::test_tradeoff_both_retained_dominated_refused` | S | scalar weights; select dominated |
| P05 | `test_frontier.py::test_signed_dz_visits_rearward_optimum` + `test_frontier_matches_dense_scan` | S+M | dz≥0 clamp; coarse grid skipping an interval |
| P06 | `test_exact_clearance_v2.py::{test_2p9_vs_3p0, test_aabb_overlap_disjoint, test_vertex_only_miss, test_box_edge_through_triangle_interior}` | S | v1 edge-only; AABB substitution |
| P07 | `test_support.py::{test_cantilever_refused, test_seated_label_gap_refused, test_contact_cradle_admitted, test_cone_port_mouth_keepout}` | S | support gate removed |
| P08 | `test_phase.py::{test_pure_delay_pm0p2_both_polarities, test_common_phase_cancels, test_zero_delay, test_no_double_propagation}` | S | sign flip; per-channel normalisation |
| P09 | `test_phase.py::{test_no_phase, test_sparse, test_masked_null, test_zero_branch, test_unknown_calibration}` | S | missing evidence treated as zero |
| P10 | `test_contract_e2e.py::test_acoustic_gate_beats_geometry` | S | ignore acoustic gate |
| P11 | `test_pose_provenance.py::test_pose_digest_chain_seed_to_gui_mesh` | S (fake BL manifest) | second translation; legacy fallback |
| P12 | `test_historical_controls.py::{test_dedea434_replay_v1_ids, test_abx_flush_controls_labeled, test_rearward_frontier_not_excluded}` | M | rewriting history; false AABB |
| P13 | `test_mutation_matrix.py::test_every_mutant_killed` | S+M | (meta) |
| P14 | `test_identity.py::{test_policy_change_changes_id, test_v1_ids_unchanged, test_cohort_refuses_cross_compare}` | S | identity drift |
| P15 | `test_exact_clearance_v2.py::test_dedea434_dz0_true_gap_below_3mm` | M | v1 false PASS (2.725 < 3.000) |
| P16 | `test_phase.py::test_delay_beyond_half_period_and_alias_ambiguity` (τ=0.9 ms over 700–1250 Hz dense: correct; decimated: `ambiguous`) | S | single-bin seed; unwrap-free regression |
| P17 | `test_phase.py::test_dispersive_allpass_not_pure_delay` | S | treating residual as zero |
| P18 | `test_contract_e2e.py::test_forward_optimum_selected` (dz=+25 best) | S | hard-coded rearward bias |
| P19 | `test_select.py::test_epsilon_near_tie` (200/0.30 vs 200.4/0.05, ε_s=0.5 mm: B ε-dominates; with ε_s=0 both stay) | S | strict-float dominance; oversized ε |
| P20 | `test_phase.py::test_negative_tau_delays_woofer_common_latency` | S | non-causal horn advance |
| P21 | `test_contract_e2e.py::test_absolute_y_reversal` (horn 400/woofer 250 against horn 350/woofer 100) | S | absolute-y ranking |
| P22 | `test_select.py::test_order_invariance_determinism` | S | iteration-order winner |
| P23 | `test_phase.py::test_native_vs_bl_convention_equal_tau` | S | missing conjugation; acceleration on one channel |
| P24 | `test_contract_e2e.py::test_seed_and_readout_never_called` (monkeypatch to raise) | S | legacy seed or readout in selection |
| P25 | `test_frontier.py::test_real_frame_not_demo_diameter` (12PR300 at 620/18 must not place the frame 36.6 mm over the top) | S | demo diameter |
| P26 | `test_support.py::test_floating_and_behind_cabinet_not_seated` | S | `_support` v1 semantics |
| P27 | `test_identity.py::test_woofer_y_changes_v2_id` | S | geometry_id omitting y_w |
| P28 | `test_gate_meta.py::test_required_nodeids_listed_and_collected` | S | silent deselect |
| P29 | `test_select.py::test_missing_axis_direction_refused` | S | default "+" direction |
| P30 | `test_select.py::test_unsupported_rows_not_on_front` | S | unorderable survivor |

Existing tests are kept unchanged. That includes `test_stage_plan.py::test_plan_reproduces_the_recorded_november_pose_on_the_d_cabinet` (historical) and `test_assembly_pose.py` cantilever legality. They are made CI-visible by switching their mesh source to the vendored fixture, which needs owner approval, and the skip then becomes a hard failure if the fixture is missing.

### 6.2 Oracle review and extension
Gaps in the supplied oracle:
1. It takes clearance, support and acoustic flags as **inputs**, so geometry and acoustic gates are untested. P06, P07, P10 and P15 must compute them.
2. There is no reversal case for absolute y (P21). Its `spacing` case varies only the woofer, with the horn y constant.
3. There is no wrap, alias or sparse case (P16, P09).
4. There is no dispersive case (P17).
5. There is no forward-optimum case (P18).
6. There is no ε or near-tie case (P19).
7. There is no causal, latency or `delayed_channel` field (P20).
8. Selection only needs to be a subset of the front: there is no tie-break policy id or determinism check (P22).
9. The output schema has no `placement_policy_id`, fixture digest or oracle-version echo.
10. Its output mutations edit the result JSON, not the production code, so they cannot show that production kills those mutants.
11. The delay tolerance of 0.005 ms is fixed and does not scale with the stated resolution. Keep it as a fixture tolerance and also require `tau_ci_ms` ≤ 0.01.

**Vendoring:**
- Copy the file byte-for-byte to `tests/system/oracles/placement_oracle_v1.py`. Add `tests/system/oracles/placement_oracle_v2.py`, which keeps v1's CASES unchanged and adds `forward_optimum`, `absolute_y_reversal`, `wrap_0p9ms`, `sparse_alias`, `dispersive_allpass`, `near_tie`, `negative_tau_causal`, `permuted_order`, plus output fields `placement_policy_id`, `delayed_channel`, `common_latency_ms` and `phase_status`.
- `tests/system/oracles/SHA256SUMS` pins both files. `test_gate_meta.py` asserts the v1 copy equals the dossier hash `d8e6cffa…3863`.
- **Not circular:** an AST test asserts that the oracle imports only the standard library (no `hornlab_search`, no numpy), and that `hornlab_search/**` never imports `tests.*`. The adapter (`tests/system/placement/adapter.py`) passes only `fixtures()` inputs into `entry.optimize_placement` and serialises the real output. Expected values exist only as literals in the oracle.
- Changing the oracle needs a new version file and owner sign-off. It is never edited in place.

### 6.3 Mutation harness (`test_mutation_matrix.py`)
Seams are ordinary module attributes in the production package, patched with `monkeypatch.setattr` while the real `optimize_placement` runs end-to-end on the oracle fixtures. Each mutant must make at least one of three checks fail: `oracle.check(output)`, a P-test assertion, or `require_optimized`.

| Mutant | Seam |
|---|---|
| M01 ignore spacing | `select.AXES` minus `s_y` |
| M02 ignore delay | `select.AXES` minus `tau` |
| M03 dz≥0 | `frontier.dz_bounds` → max(0, lo) |
| M04 coarse only | `frontier.refine=lambda *a: a[0]` |
| M05 v1 collision | `frontier.clearance_fn = collision.v1` |
| M06 AABB-PASS | `frontier.clearance_fn = aabb_only` |
| M07 drop support | `admission.SUPPORT_OK` += `unmodeled_cantilever` |
| M08 missing delay as zero | `phase.estimate` returns 0 when refused |
| M09 per-channel normalise | `phase._prepare` divides each by its on-axis value |
| M10 seed sign | `phase.estimate = legacy_seed` |
| M11 sign flip | `phase.SIGN = −1` |
| M12 no polarity search | `phase.POLARITIES=(1,)` |
| M13 single bin | `phase.band_mask` → nearest fc |
| M14 absolute y | `contract.spacing = lambda yh, yw: yh` |
| M15 demo diameter | `frontier.woofer_diameter = demo` |
| M16 scalar sum | `select.rank = weighted_sum(w=1)` |
| M17 strict ε=0 | `select.EPS = 0` |
| M18 direction default "+" | `select.DIRECTIONS.pop("tau")` |
| M19 GUI-only transform | `entry.emit_pose` drops `transform_m` |
| M20 no admission | `admission.require_optimized = noop` |
| M21 rearward bias | `select.tiebreak` prefers min dz |
| M22 woofer advanced | `phase.CAUSAL=False` |

The report goes to `runs/junit/placement_mutation_matrix.json` (gitignored) as a mutant × killing-test matrix, and the test fails on any survivor. Pinned mutant count: 22 (a new mutant means a new pin).

### 6.4 CI and gate wiring
- **Marker.** Register `placement_gate` in `pyproject.toml` (`:65-70`). In `tests/conftest.py`, a `pytest_runtest_makereport` hook turns skip, xfail or xpass into **failure** for `placement_gate` tests. Missing implementation therefore shows as red ImportError, not skip. The gate must not use `importorskip`.
- **Required node ids.** `tests/system/placement/REQUIRED_NODEIDS.txt` lists P01–P30 node ids. The new `tools/agent/check_required_nodes.py --junit X --required Y` fails if any listed node is missing, skipped, xfailed or errored, or if the pinned count differs.
- **`ci.yml`:** add a step **"Placement release gate"** before the full suite:
  ```
  python -m pytest tests/system/placement -m placement_gate -p no:cacheprovider --junitxml=reports/placement.xml
  python tools/agent/check_required_nodes.py --junit reports/placement.xml --required tests/system/placement/REQUIRED_NODEIDS.txt
  ```
  Also in `ci.yml`: the main step's `-m "not ... native"` still collects these tests, because they carry no native marker. Add `hornfab-all-**` to `on.push.branches` (owner decision: CI minutes).
- **`test_runner.py`:** add target `system` (`tests/system/test_*.py`) and target `placement` (`tests/system/placement/test_*.py`). Map `hornlab_search/system/` → `system`, not `gui` (fixes row 18). Map the placement-owned paths (`system/placement/`, `boundarylab/collision.py`, `woofer_seed.py`, `assembly_pose.py`, `stage_plan.py`, `crossover_study.py`, `tests/system/oracles/`) → `placement`, plus run the required-node check.
- **`git_gate.py` pre-push:** if the pushed range touches the placement-owned paths, run the `placement` target (about 10 s on CPU) and the node check, and block on failure. That covers branch pushes CI never sees.
- **Red-before / green-after:**
  1. **Commit A** (tests only) adds the oracles, adapter, P-tests, mutation matrix and required ids. Locally the gate is RED with an ImportError on `hornlab_search.system.placement` for every node (paste the junit counters); the PR shows red CI.
  2. **Commit B**: exact-v2 clearance, so P06 and P15 go green.
  3. **Commit C**: frontier and support.
  4. **Commit D**: phase.
  5. **Commit E**: select, entry and admission.
  6. **Commit F**: route the entrypoints, GUI and stage plan v2.
  7. **Commit G**: CI, test_runner and git_gate wiring.

  The final green run carries pinned counts and 22/22 mutants killed. Main never receives the red commit; squash or merge only after green. Every pushed commit updates CONTINUITY and ISSUES.

---

## 7. Work-package DAG, ownership, approvals, risks, open items

| WP | Output | Owner (files) | Depends |
|---|---|---|---|
| 7a-0 | Owner rule text in AGENTS.md: "placement: signed depth plus spacing; delay by placement first; dominated-in-both never wins; missing phase ≠ 0; fixed poses are controls" | parent/owner (`AGENTS.md`, `docs/knowledge/` policy card) | owner approval |
| 7a-1 | Tests-first (Commit A) | system-test lane (`tests/system/placement/**`, `tests/system/oracles/**`, `tests/system/fixtures/placement/**`) | 7a-0 |
| 7a-2 | `exact_triangle_box_v2` | boundarylab lane (`hornlab_search/system/boundarylab/collision.py`, additive) | 7a-1 |
| 7a-3 | frontier, support, keep-outs | system lane (`hornlab_search/system/placement/{contract,frontier}.py`) | 7a-2, driver geometry D1 |
| 7a-4 | phase estimator | DSP/measurement lane (`placement/phase.py`); coordinate with WP DSP owner | 7a-1 |
| 7a-5 | select, admission, entry | system lane | 7a-3, 7a-4, ε calibration |
| 7a-6 | routing (woofer_seed, GUI argv, StagePlanV2, reference/cli/assemble/stage GUI, two_way_library opt-in) | system lane + GUI lane (`gui/data_hw_new.py`, `data_hw_stage.py`) | 7a-5 |
| 7a-7 | CI, test_runner, git_gate, conftest hook | parent integrator (`.github/workflows/ci.yml`, `tools/agent/*`, `tests/conftest.py`, `pyproject.toml`) | 7a-1 |
| 7a-8 | CPU baseline frontier report for dedea434 and A/B/X (geometry only, exact-v2) | system lane, `docs/evidence/placement_frontier_<date>/` | 7a-3 |
| 7a-9 | Controlled GPU plan (pose-only changes, same mesh, observation, source and filters; near-gap convergence) | night-queue owner | 7a-8, owner budget; **not** dispatched by WP7a |

**Owner approvals needed:**
- the AGENTS.md rule;
- the keep-out sizes and forward projection `P_fwd`;
- the support model (cradle/spacer allowed? mass data source);
- the ε margins and tie-break order;
- vendoring about 3 MB of mesh fixtures;
- CI on `hornfab-all-*` pushes;
- switching the woofer-seed default policy;
- any GPU validation batch;
- the fate of the six staged A/B/X flush jobs. They stay controls; do not dispatch them as optimized.

**Risks:**
- Exact-v2 will **shrink** previously "legal" frontiers. Dossier tables and possibly `test_stage_plan`'s recorded 10.440 and 37.121 mm values were computed with v1, so keep v1 for replay and report both.
- Monotonicity in dy can fail for future top-mounted obstacles. It is asserted, with a scan fallback.
- Dense complex fields exist only for some cases (dedea434 has 7 frequencies across 700–1400 Hz, which is sparse). Most real cases will return `phase_unsupported` or `ambiguous` until new solves. Expected outcome: refusal, not a winner.
- Driver geometry for cone, excursion and compression-driver body is missing, so support and keep-outs stay `UNPROVEN` (owner D1).
- Near-gap BEM convergence at 3 mm may force a larger `c_req`.
- The `score.dominates` change is shared code. Keep it as a placement-local dominance function instead of editing `score.py`.

**OPEN:**
- ε_Q, ε_r and ε_b calibration (needs a same-case refinement study);
- keep-out geometry;
- support and mass model;
- listening-window weights for τ;
- whether `y_w` is optimised jointly or fixed at a frame-aware maximum per cabinet (propose joint with a grid);
- whether two_way_library is retired or kept as a control generator.

The frontier, delay and quality claims for any specific horn are **not established** by this assignment.
